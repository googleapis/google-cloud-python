# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import contextlib
import io
import logging
import time
from dataclasses import dataclass
from io import BufferedReader
from typing import Dict, List, Optional, Tuple, Union

from google.api_core import exceptions
from google.api_core.retry_async import AsyncRetry
from google.rpc import status_pb2

from google.cloud import _storage_v2
from google.cloud._storage_v2.types import BidiWriteObjectRedirectedError
from google.cloud._storage_v2.types.storage import BidiWriteObjectRequest
from google.cloud.storage import Blob
from google.cloud.storage.asyncio.async_grpc_client import (
    AsyncGrpcClient,
)
from google.cloud.storage.asyncio.async_write_object_stream import (
    _AsyncWriteObjectStream,
)
from google.cloud.storage.asyncio.retry._helpers import (
    _extract_bidi_writes_redirect_proto,
)
from google.cloud.storage.asyncio.retry.bidi_stream_retry_manager import (
    _BidiStreamRetryManager,
)
from google.cloud.storage.asyncio.retry.writes_resumption_strategy import (
    _WriteResumptionStrategy,
    _WriteState,
)

from . import _utils

_MAX_CHUNK_SIZE_BYTES = 2 * 1024 * 1024  # 2 MiB
_DEFAULT_FLUSH_INTERVAL_BYTES = 16 * 1024 * 1024  # 16 MiB
_BIDI_WRITE_REDIRECTED_TYPE_URL = (
    "type.googleapis.com/google.storage.v2.BidiWriteObjectRedirectedError"
)
_marker = object()
logger = logging.getLogger(__name__)


def _is_write_retryable(exc):
    """Predicate to determine if a write operation should be retried."""

    if isinstance(
        exc,
        (
            exceptions.InternalServerError,
            exceptions.ServiceUnavailable,
            exceptions.DeadlineExceeded,
            exceptions.TooManyRequests,
            BidiWriteObjectRedirectedError,
        ),
    ):
        logger.warning(f"Retryable write exception encountered: {exc}")
        return True

    grpc_error = None
    if isinstance(exc, exceptions.Aborted) and exc.errors:
        grpc_error = exc.errors[0]
        if isinstance(grpc_error, BidiWriteObjectRedirectedError):
            return True

        trailers = grpc_error.trailing_metadata()
        if not trailers:
            return False

        status_details_bin = None
        for key, value in trailers:
            if key == "grpc-status-details-bin":
                status_details_bin = value
                break

        if status_details_bin:
            status_proto = status_pb2.Status()
            try:
                status_proto.ParseFromString(status_details_bin)
                for detail in status_proto.details:
                    if detail.type_url == _BIDI_WRITE_REDIRECTED_TYPE_URL:
                        return True
            except Exception:
                logger.error(
                    "Error unpacking redirect details from gRPC error. Exception: ",
                    {exc},
                )
                return False
    return False


@dataclass(frozen=True)
class Preconditions:
    """Preconditions for :class:`AsyncAppendableObjectWriter` operations.

    Generation preconditions (``if_generation_match``,
    ``if_generation_not_match``) apply only when creating or overwriting an
    object (``WriteObjectSpec``). Metageneration preconditions
    (``if_metageneration_match``, ``if_metageneration_not_match``) apply to both
    creating/overwriting (``WriteObjectSpec``) and appending to an existing
    appendable object (``AppendObjectSpec``). GCS only checks metageneration
    preconditions when no ``write_handle`` is sent, so they cannot be combined
    with ``write_handle``.

    :type if_generation_match: Optional[int]
    :param if_generation_match: (Optional) Makes the operation conditional on
        whether the object's current generation matches the given value. Setting
        to ``0`` makes the operation succeed only if there are no live versions
        of the object.

    :type if_generation_not_match: Optional[int]
    :param if_generation_not_match: (Optional) Makes the operation conditional
        on whether the object's current generation does not match the given
        value. If no live object exists, the precondition fails.

    :type if_metageneration_match: Optional[int]
    :param if_metageneration_match: (Optional) Makes the operation conditional
        on whether the object's current metageneration matches the given value.

    :type if_metageneration_not_match: Optional[int]
    :param if_metageneration_not_match: (Optional) Makes the operation
        conditional on whether the object's current metageneration does not
        match the given value.
    """

    if_generation_match: Optional[int] = None
    if_generation_not_match: Optional[int] = None
    if_metageneration_match: Optional[int] = None
    if_metageneration_not_match: Optional[int] = None


class AsyncAppendableObjectWriter:
    """Class for appending data to a GCS Appendable Object asynchronously."""

    def __init__(
        self,
        client: AsyncGrpcClient,
        bucket_name: str,
        object_name: str,
        generation: Optional[int] = None,
        write_handle: Optional[_storage_v2.BidiWriteHandle] = None,
        writer_options: Optional[dict] = None,
        storage_class: Optional[str] = None,
        preconditions: Optional[Preconditions] = None,
    ):
        """
        Class for appending data to a GCS Appendable Object.

        Example usage:

        ```

        from google.cloud.storage.asyncio.async_grpc_client import AsyncGrpcClient
        from google.cloud.storage.asyncio.async_appendable_object_writer import AsyncAppendableObjectWriter
        import asyncio

        client = AsyncGrpcClient()
        bucket_name = "my-bucket"
        object_name = "my-appendable-object"

        # instantiate the writer
        writer = AsyncAppendableObjectWriter(client, bucket_name, object_name)
        # open the writer, (underlying gRPC bidi-stream will be opened)
        await writer.open()

        # append data, it can be called multiple times.
        await writer.append(b"hello world")
        await writer.append(b"some more data")

        # optionally flush data to persist.
        await writer.flush()

        # close the gRPC stream.
        # Please note closing the program will also close the stream,
        # however it's recommended to close the stream if no more data to append
        # to clean up gRPC connection (which means CPU/memory/network resources)
        await writer.close()
        ```

        :type client: :class:`~google.cloud.storage.asyncio.async_grpc_client.AsyncGrpcClient`
        :param client: async grpc client to use for making API requests.

        :type bucket_name: str
        :param bucket_name: The name of the GCS bucket containing the object.

        :type object_name: str
        :param object_name: The name of the GCS Appendable Object to be written.

        :type generation: Optional[int]
        :param generation: (Optional) If present, creates writer for that
            specific revision of that object. Use this to append data to an
            existing Appendable Object.

            Setting to ``0`` makes the `writer.open()` succeed only if
            object doesn't exist in the bucket (useful for not accidentally
            overwriting existing objects).

            Warning: If `None` and no generation precondition is set in
            `preconditions`, a new object is created. If an object with the
            same name already exists, it will be overwritten the moment
            `writer.open()` is called.

        :type write_handle: _storage_v2.BidiWriteHandle
        :param write_handle: (Optional) An handle for writing the object.
            If provided, opening the bidi-gRPC connection will be faster.

        :type writer_options: dict
        :param writer_options: (Optional) A dictionary of writer options.
            Supported options:
            - "FLUSH_INTERVAL_BYTES": int
                The number of bytes to append before "persisting" data in GCS
                servers. Default is `_DEFAULT_FLUSH_INTERVAL_BYTES`.
                Must be a multiple of `_MAX_CHUNK_SIZE_BYTES`.
        :type storage_class: Optional[str]
        :param storage_class: (Optional) Storage class of the object bytes.
            If specified, it overrides the bucket's `storage_class`. If not, object storage class
            will be the same as bucket's storage_class.

        :type preconditions: Optional[:class:`Preconditions`]
        :param preconditions: (Optional) Preconditions for the write operation.
            Generation preconditions (``if_generation_match``,
            ``if_generation_not_match``) require ``generation`` to be ``None``.
            Metageneration preconditions (``if_metageneration_match``,
            ``if_metageneration_not_match``) apply to the existing object: the
            one being overwritten, or the one being appended to when
            ``generation > 0``. They cannot be combined with ``write_handle``,
            because GCS only checks them when ``write_handle`` is empty. A
            mismatch raises :class:`google.api_core.exceptions.FailedPrecondition`
            from ``open()``. Preconditions are not re-sent when the writer
            reconnects to a generation it created.

        :raises TypeError: If ``preconditions`` is not a :class:`Preconditions`
            instance.
        :raises ValueError: If ``generation`` is set together with a generation
            precondition, or ``write_handle`` together with a metageneration
            precondition, in ``preconditions``.
        """
        _utils.raise_if_no_fast_crc32c()
        if preconditions is not None and not isinstance(preconditions, Preconditions):
            raise TypeError("preconditions must be an instance of Preconditions")
        if (
            generation is not None
            and preconditions is not None
            and (
                preconditions.if_generation_match is not None
                or preconditions.if_generation_not_match is not None
            )
        ):
            raise ValueError(
                "if_generation_match/if_generation_not_match require generation=None; "
                "generation=0 already means if_generation_match=0 and generation > 0 "
                "appends to an existing object. To overwrite using a fetched Blob, "
                "pass generation=None to from_blob."
            )
        if (
            write_handle
            and preconditions is not None
            and (
                preconditions.if_metageneration_match is not None
                or preconditions.if_metageneration_not_match is not None
            )
        ):
            raise ValueError(
                "if_metageneration_match/if_metageneration_not_match cannot be "
                "combined with write_handle: GCS only checks metageneration "
                "preconditions when write_handle is empty."
            )
        self.client = client
        self.bucket_name = bucket_name
        self.object_name = object_name
        self.write_handle = write_handle
        self.generation = generation
        self.storage_class = storage_class
        self.preconditions = preconditions
        # Set once this writer creates a new generation; `preconditions` then no
        # longer apply to the object being reconnected to.
        self._created_generation = False

        self.write_obj_stream: Optional[_AsyncWriteObjectStream] = None
        self._is_stream_open: bool = False
        # `offset` is the latest size of the object without staleless.
        self.offset: Optional[int] = None
        # `persisted_size` is the total_bytes persisted in the GCS server.
        # Please note: `offset` and `persisted_size` are same when the stream is
        # opened.
        self.persisted_size: Optional[int] = None
        if writer_options is None:
            writer_options = {}
        self.flush_interval = writer_options.get(
            "FLUSH_INTERVAL_BYTES", _DEFAULT_FLUSH_INTERVAL_BYTES
        )
        if self.flush_interval < _MAX_CHUNK_SIZE_BYTES:
            raise exceptions.OutOfRange(
                f"flush_interval must be >= {_MAX_CHUNK_SIZE_BYTES} , but provided {self.flush_interval}"
            )
        if self.flush_interval % _MAX_CHUNK_SIZE_BYTES != 0:
            raise exceptions.OutOfRange(
                f"flush_interval must be a multiple of {_MAX_CHUNK_SIZE_BYTES}, but provided {self.flush_interval}"
            )
        self.bytes_appended_since_last_flush = 0
        # Bytes sent since the last server-confirmed persisted offset,
        # starting at `_tail_offset`. They are replayed if the stream breaks
        # and the server drops unflushed bytes from earlier calls.
        self._tail = bytearray()
        self._tail_offset = 0
        self._routing_token: Optional[str] = None
        self._metadata: Optional[List[Tuple[str, str]]] = None
        self.object_resource: Optional[_storage_v2.Object] = None
        self._flush_count = 0
        self.blob: Optional[Blob] = None

    def _trace_span(
        self,
        name: str,
        attributes: Optional[Dict[str, Union[str, int]]] = None,
    ):
        """Creates a T2 OpenTelemetry span only for top-level public API calls."""
        return _utils.create_top_level_trace_span(
            self,
            self.client,
            self.bucket_name,
            name,
            attributes=attributes,
        )

    @classmethod
    def from_blob(
        cls,
        client: AsyncGrpcClient,
        blob: Blob,
        write_handle: Optional[_storage_v2.BidiWriteHandle] = None,
        writer_options: Optional[dict] = None,
        preconditions: Optional[Preconditions] = None,
        generation=_marker,
    ) -> "AsyncAppendableObjectWriter":
        """Creates an AsyncAppendableObjectWriter from an existing Blob object.

        This factory method extracts the bucket and object names directly from
        the provided blob instance.

        .. code-block:: python

            from google.cloud.storage.bucket import Bucket
            from google.cloud.storage.blob import Blob

            bucket = Bucket(client, name="my-bucket")
            blob = Blob(name="my-object.txt", bucket=bucket)

            writer = AsyncAppendableObjectWriter.from_blob(
                client=client,
                blob=blob
            )

        :type client: :class:`~google.cloud.storage.client.AsyncGrpcClient`
        :param client: The async gRPC client to use for write operations.

        :type blob: :class:`~google.cloud.storage.blob.Blob`
        :param blob: The blob instance providing the target path.

        :type write_handle: :class:`~google.storage.v2.BidiWriteHandle`
        :param write_handle: (Optional) An existing BidiWriteHandle to resume a session.

        :type writer_options: dict
        :param writer_options: (Optional) Configuration settings for the underlying
            appendable writer.

        :type preconditions: Optional[:class:`Preconditions`]
        :param preconditions: (Optional) Preconditions for the write operation.
            Generation preconditions require ``generation`` to be ``None``.
            Warning: a Blob fetched from GCS has ``blob.generation`` set, so
            unless ``generation=None`` is passed the writer appends to that
            generation, including when only metageneration preconditions are
            given.

        :type generation: Optional[int]
        :param generation: (Optional) Overrides ``blob.generation``, which is
            used by default. Pass ``None`` to overwrite the object using a
            fetched Blob, for example with
            ``Preconditions(if_generation_match=blob.generation)``.

        :rtype: :class:`AsyncAppendableObjectWriter`
        :returns: An initialized writer instance.
        :raises ValueError: If ``generation`` (``blob.generation`` by default)
            is set together with a generation precondition, or
            ``write_handle`` together with a metageneration precondition, in
            ``preconditions``.
        """
        instance = cls(
            client=client,
            bucket_name=blob.bucket.name,
            object_name=blob.name,
            generation=blob.generation if generation is _marker else generation,
            write_handle=write_handle,
            writer_options=writer_options,
            storage_class=blob.storage_class,
            preconditions=preconditions,
        )
        instance.blob = blob
        return instance

    async def state_lookup(self, retry_policy: Optional[AsyncRetry] = None) -> int:
        """Returns the persisted_size

        If an earlier ``append()`` failed, this first reconnects and resends
        the appended bytes the server dropped. Transient errors are retried
        the same way on a new stream.

        :type retry_policy: :class:`~google.api_core.retry_async.AsyncRetry`
        :param retry_policy: (Optional) The retry policy to use for the operation.

        :rtype: int
        :returns: persisted size.

        :raises ValueError: If the stream is not open (i.e., `open()` has not
            been called).
        :raises google.api_core.exceptions.DataLoss: If that reconnect reveals
            the server lost bytes the writer no longer holds, or persisted part
            of the failed ``append()``. The writer is closed.
        """
        if not self._is_stream_open:
            raise ValueError("Stream is not open. Call open() before state_lookup().")

        async with self._trace_span("Storage.AsyncAppendableObjectWriter.stateLookup"):
            response = await self._send_with_reconnect(
                _storage_v2.BidiWriteObjectRequest(
                    state_lookup=True,
                ),
                retry_policy,
            )
            self.persisted_size = response.persisted_size
            self._trim_tail(self.persisted_size)
            return self.persisted_size

    def _on_open_error(self, exc):
        """Extracts routing token and write handle on redirect error during open."""
        redirect_proto = _extract_bidi_writes_redirect_proto(exc)
        if redirect_proto:
            if redirect_proto.routing_token:
                self._routing_token = redirect_proto.routing_token
            if redirect_proto.write_handle:
                self.write_handle = redirect_proto.write_handle
            if redirect_proto.generation:
                if not self.generation:
                    # The redirected create already produced this generation.
                    self._created_generation = True
                self.generation = redirect_proto.generation

    async def _abort_stream(self) -> None:
        """Best-effort close of the current stream, then marks the writer closed.

        The writer is marked closed before the close is awaited, so a cancelled
        close can't leave it open. A cancelled close also leaves the gRPC call
        unusable, so the stream is dropped and the cancellation is re-raised.
        """
        self._is_stream_open = False
        self._metadata = None
        self._routing_token = None
        stream = self.write_obj_stream
        if stream is None or not stream.is_stream_open:
            return
        try:
            await stream.close()
        except Exception as e:
            logger.debug(f"Closing the write stream resulted in: {e}")
        except BaseException:
            self.write_obj_stream = None
            raise

    def _trim_tail(self, confirmed_offset: Optional[int]) -> None:
        """Drops tail bytes before `confirmed_offset`, which the server persisted."""
        bytes_to_drop = (confirmed_offset or 0) - self._tail_offset
        if bytes_to_drop > 0:
            del self._tail[:bytes_to_drop]
            self._tail_offset = confirmed_offset

    def _record_tail(self, data: bytes, data_offset: int, confirmed_offset: int):
        """Keeps the part of `data` the server has not confirmed as persisted."""
        if self._tail_offset + len(self._tail) != data_offset:
            self._tail.clear()
            self._tail_offset = data_offset
        self._trim_tail(confirmed_offset)
        keep_from = self._tail_offset + len(self._tail) - data_offset
        self._tail += memoryview(data).cast("B")[keep_from:]
        # Normally less than flush_interval. Cap it in case confirmations lag.
        self._trim_tail(self._tail_offset + len(self._tail) - 2 * self.flush_interval)

    async def _rewind_into_tail(self, write_state: _WriteState, data: bytes) -> None:
        """Prepends the tail to the buffer after a reconnect lost earlier bytes.

        Called when the server's persisted size is before the start of the
        current buffer. Raises DataLoss if the tail does not cover the gap.
        """
        tail_precedes_buffer = (
            self._tail_offset + len(self._tail) == write_state.initial_offset
        )
        earliest_held = (
            self._tail_offset if tail_precedes_buffer else write_state.initial_offset
        )
        if (self.persisted_size or 0) < earliest_held:
            # Close the reopened stream so a later close() can't finalize the
            # truncated object.
            await self._abort_stream()
            raise exceptions.DataLoss(
                f"Unrecoverable data loss during reconnect. "
                f"Expected persisted_size >= {earliest_held}, "
                f"got {self.persisted_size}."
            )
        write_state.user_buffer = io.BytesIO(b"".join([self._tail, data]))
        write_state.initial_offset = self._tail_offset

    async def _replay_lost_tail(
        self,
        expected_offset: Optional[int],
        retry_policy: Optional[AsyncRetry] = None,
        metadata: Optional[List[Tuple[str, str]]] = None,
    ) -> None:
        """After a reconnect, resends tail bytes the server lost.

        Raises DataLoss if the server lost bytes the tail no longer holds.
        """
        if (
            self.offset is not None
            and expected_offset == self._tail_offset + len(self._tail)
            and self._tail_offset <= self.offset < expected_offset
        ):
            lost_bytes = bytes(self._tail[self.offset - self._tail_offset :])
            self.bytes_appended_since_last_flush = 0
            await self.append(lost_bytes, retry_policy=retry_policy, metadata=metadata)
        self._raise_if_offset_lost(expected_offset)

    def _remaining_retry_policy(
        self, retry_policy: Optional[AsyncRetry], deadline_at: Optional[float]
    ) -> AsyncRetry:
        """The merged retry policy, limited to the time left before deadline_at.

        Like ``_merge_retry_policy()``, it retries redirects and other
        resumable errors, so the reopen and tail replay in ``close()`` and
        ``finalize()`` retry the same errors as the rest of the call.
        """
        merged = self._merge_retry_policy(retry_policy)
        if deadline_at is None:
            return merged
        return merged.with_timeout(max(0.0, deadline_at - time.monotonic()))

    async def _drop_stream_after_failed_append(self, start_offset: int) -> None:
        """Forgets the stream after a call failed, so the next call reconnects.

        Bytes before `start_offset` were acknowledged by earlier appends, and
        the tail still holds the unpersisted ones. The stream is cancelled
        rather than closed, so the server doesn't persist half of this call.
        """
        self.offset = start_offset
        self.bytes_appended_since_last_flush = 0
        stream, self.write_obj_stream = self.write_obj_stream, None
        self._is_stream_open = True
        if stream is not None and stream.is_stream_open:
            with contextlib.suppress(Exception):
                await stream.socket_like_rpc.close()

    async def _reconnect_if_dropped(
        self,
        retry_policy: Optional[AsyncRetry] = None,
        metadata: Optional[List[Tuple[str, str]]] = None,
    ) -> None:
        """Reopens the stream dropped by a failed append() and replays the tail.

        The reopen and the replay share `retry_policy`'s timeout. `metadata` is
        sent on the reopen after the open-time metadata.

        Raises DataLoss, and closes the writer, if the server lost bytes the
        tail no longer holds, or persisted part of the failed append().
        """
        if self.write_obj_stream is not None or not self._is_stream_open:
            return
        expected_offset = self.offset
        self._is_stream_open = False
        deadline_at = (
            time.monotonic() + retry_policy.timeout
            if retry_policy is not None and retry_policy.timeout is not None
            else None
        )

        def remaining_retry_policy():
            if deadline_at is None:
                return retry_policy
            return retry_policy.with_timeout(max(0.0, deadline_at - time.monotonic()))

        try:
            await self._open_stream(
                retry_policy=remaining_retry_policy(),
                metadata=[*(self._metadata or []), *(metadata or [])],
            )
            if (self.persisted_size or 0) > (expected_offset or 0):
                raise exceptions.DataLoss(
                    f"The server persisted {self.persisted_size} bytes, more than "
                    f"the {expected_offset} bytes acknowledged before append() "
                    f"failed."
                )
            await self._replay_lost_tail(
                expected_offset, remaining_retry_policy(), metadata
            )
        except exceptions.DataLoss:
            await self._abort_stream()
            raise
        except BaseException:
            # Stay dropped at the acknowledged offset, so the next call
            # reconnects and replays the tail again instead of continuing from
            # the lower offset a failed replay left behind.
            await self._drop_stream_after_failed_append(expected_offset)
            raise

    async def _send_with_reconnect(
        self,
        request: BidiWriteObjectRequest,
        retry_policy: Optional[AsyncRetry] = None,
    ) -> Optional[_storage_v2.BidiWriteObjectResponse]:
        """Sends `request`, and returns its response if it is a state lookup.

        Transient errors are retried on a new stream. A failed attempt drops
        the stream at the acknowledged offset, so the retry, or the next call
        once retries run out, reconnects and resends the unflushed tail first.
        """
        caller_retry_policy = retry_policy
        retry_policy = self._merge_retry_policy(retry_policy)
        deadline_at = (
            time.monotonic() + retry_policy.timeout
            if retry_policy.timeout is not None
            else None
        )

        async def _attempt():
            if not self._is_stream_open:
                raise ValueError("Stream was closed while waiting to retry.")
            await self._reconnect_if_dropped(
                self._remaining_retry_policy(caller_retry_policy, deadline_at)
            )
            acknowledged_offset = self.offset
            try:
                await self.write_obj_stream.send(request)
                if request.state_lookup:
                    return await self.write_obj_stream.recv()
            except BaseException:
                if self._is_stream_open:
                    await self._drop_stream_after_failed_append(acknowledged_offset)
                raise

        try:
            return await retry_policy(_attempt)()
        finally:
            # A redirect whose retry never reopened must not route later opens.
            self._routing_token = None

    def _raise_if_offset_lost(self, expected_offset: Optional[int]) -> None:
        """Raises DataLoss if a reconnect reports fewer bytes than were sent.

        ``DataLoss`` is not retryable, so ``close()`` and ``finalize()`` fail
        fast instead of reopening the stream until the retry deadline.
        """
        if (
            self.offset is not None
            and expected_offset is not None
            and self.offset != expected_offset
        ):
            raise exceptions.DataLoss(
                f"Unrecoverable data loss during reconnect. "
                f"Expected offset {expected_offset}, got {self.offset}."
            )

    def _merge_retry_policy(
        self, retry_policy: Optional[AsyncRetry] = None
    ) -> AsyncRetry:
        if retry_policy is None:
            return AsyncRetry(
                predicate=_is_write_retryable, on_error=self._on_open_error
            )
        else:
            original_on_error = retry_policy._on_error

            def combined_on_error(exc):
                self._on_open_error(exc)
                if original_on_error:
                    original_on_error(exc)

            return AsyncRetry(
                predicate=_is_write_retryable,
                initial=retry_policy._initial,
                maximum=retry_policy._maximum,
                multiplier=retry_policy._multiplier,
                deadline=retry_policy._deadline,
                on_error=combined_on_error,
            )

    async def _open_stream(
        self,
        retry_policy: Optional[AsyncRetry] = None,
        metadata: Optional[List[Tuple[str, str]]] = None,
    ) -> None:
        """Opens the underlying bidi-gRPC stream for initial open or reconnect."""
        open_metadata = list(metadata) if metadata else None
        retry_policy = self._merge_retry_policy(retry_policy)

        async def _do_open():
            current_metadata = list(open_metadata) if open_metadata else []
            creating = not self.generation

            # Cleanup stream from previous failed attempt, if any.
            if self.write_obj_stream:
                if self.write_obj_stream.is_stream_open:
                    try:
                        await self.write_obj_stream.close()
                    except Exception as e:
                        logger.warning(
                            f"Error closing previous write stream during open retry. Got exception: {e}"
                        )
                self.write_obj_stream = None
                self._is_stream_open = False

            self.write_obj_stream = _AsyncWriteObjectStream(
                client=self.client.grpc_client,
                bucket_name=self.bucket_name,
                object_name=self.object_name,
                blob=self.blob,
                generation_number=self.generation,
                write_handle=self.write_handle,
                routing_token=self._routing_token,
                storage_class=self.storage_class,
                preconditions=(
                    None if self._created_generation else self.preconditions
                ),
            )

            if self._routing_token:
                current_metadata.append(
                    (
                        "x-goog-request-params",
                        f"routing_token={self._routing_token}",
                    )
                )

            await self.write_obj_stream.open(
                metadata=current_metadata if current_metadata else None
            )

            if self.write_obj_stream.generation_number:
                if creating:
                    self._created_generation = True
                self.generation = self.write_obj_stream.generation_number
            if self.write_obj_stream.write_handle:
                self.write_handle = self.write_obj_stream.write_handle
            if self.write_obj_stream.persisted_size is not None:
                self.persisted_size = self.write_obj_stream.persisted_size
                # set offset while opening
                self.offset = self.persisted_size

            self._is_stream_open = True
            self._routing_token = None

        try:
            await retry_policy(_do_open)()
        finally:
            self._routing_token = None

    async def open(
        self,
        retry_policy: Optional[AsyncRetry] = None,
        metadata: Optional[List[Tuple[str, str]]] = None,
    ) -> None:
        """Opens the underlying bidi-gRPC stream.

        :type retry_policy: :class:`~google.api_core.retry_async.AsyncRetry`
        :param retry_policy: (Optional) The retry policy to use for the ``open``
            operation.

        :type metadata: List[Tuple[str, str]]
        :param metadata: (Optional) The metadata to be sent with the ``open`` request.
            A shallow copy is stored on success and reused across internal stream
            reconnects during ``append()``, ``close()``, and ``finalize()``.

        :raises ValueError: If the stream is already open.
        :raises google.api_core.exceptions.FailedPrecondition: If a precondition
            in ``preconditions`` (or ``generation=0``) is not met.

        """
        if self._is_stream_open:
            raise ValueError("Underlying bidi-gRPC stream is already open")

        async with self._trace_span("Storage.AsyncAppendableObjectWriter.open"):
            open_metadata = list(metadata) if metadata else None
            await self._open_stream(retry_policy=retry_policy, metadata=open_metadata)
            self._metadata = open_metadata

    async def append(
        self,
        data: bytes,
        retry_policy: Optional[AsyncRetry] = None,
        metadata: Optional[List[Tuple[str, str]]] = None,
        enable_checksum: bool = True,
    ) -> None:
        """Appends data to the Appendable object with automatic retries.

        calling `self.append` will append bytes at the end of the current size
        ie. `self.offset` bytes relative to the begining of the object.

        This method sends the provided `data` to the GCS server in chunks and
        requests persistence (``flush=True``) each time ``flush_interval``
        bytes have been sent since the last flush. Bytes after the last
        ``flush_interval`` boundary are only guaranteed durable after
        ``flush()`` or ``close()``. The writer keeps those bytes and resends
        them if the stream breaks and the server dropped them.

        :type data: bytes
        :param data: The bytes to append to the object.

        :type retry_policy: :class:`~google.api_core.retry_async.AsyncRetry`
        :param retry_policy: (Optional) The retry policy to use for the operation.

        :type metadata: List[Tuple[str, str]]
        :param metadata: (Optional) Additional metadata to append to the stored
            open-time metadata if this call reconnects the stream on retry or
            redirect. Does not mutate the stored open-time metadata.

        :type enable_checksum: bool
        :param enable_checksum: (Optional) If True, calculates and checks checksums for each chunk. Defaults to True.

        :raises ValueError: If the stream is not open.
        :raises google.api_core.exceptions.DataLoss: If reconnecting after a
            stream failure reveals that the server lost bytes the writer no
            longer holds.
        """
        if not self._is_stream_open:
            raise ValueError("Stream is not open. Call open() before append().")
        if not data:
            logger.debug("No data provided to append; returning without action.")
            return

        async with self._trace_span(
            "Storage.AsyncAppendableObjectWriter.append",
            attributes={"gcp.storage.payload.size_bytes": len(data)},
        ):
            if retry_policy is None:
                retry_policy = AsyncRetry(predicate=_is_write_retryable)
            deadline_at = (
                time.monotonic() + retry_policy.timeout
                if retry_policy.timeout is not None
                else None
            )

            await self._reconnect_if_dropped(retry_policy, metadata)
            strategy = _WriteResumptionStrategy()
            start_offset = self.offset or 0
            buffer = io.BytesIO(data)
            attempt_count = 0

            def send_and_recv_generator(
                requests: List[BidiWriteObjectRequest],
                state: Dict[str, _WriteState],
                metadata: Optional[List[Tuple[str, str]]] = None,
            ):
                async def generator():
                    nonlocal attempt_count
                    nonlocal requests
                    attempt_count += 1
                    resp = None
                    write_state = state["write_state"]
                    # If this is a retry or redirect, we must re-open the stream
                    if attempt_count > 1 or write_state.routing_token:
                        logger.info(
                            f"Re-opening the stream with attempt_count: {attempt_count}"
                        )

                        base = list(self._metadata or [])
                        if metadata:
                            base.extend(metadata)
                        reconnect_metadata = base or None
                        if write_state.routing_token:
                            self._routing_token = write_state.routing_token

                        self._is_stream_open = False
                        # Reopen within this call's remaining time, reporting
                        # errors to the caller's on_error.
                        await self._open_stream(
                            retry_policy=self._remaining_retry_policy(
                                retry_policy, deadline_at
                            ),
                            metadata=reconnect_metadata,
                        )
                        self.bytes_appended_since_last_flush = 0

                        if (self.persisted_size or 0) < write_state.initial_offset:
                            await self._rewind_into_tail(write_state, data)

                        write_state.persisted_size = self.persisted_size
                        write_state.write_handle = self.write_handle
                        write_state.routing_token = None
                        write_state.reset_to_persisted()

                        requests = strategy.generate_requests(state)

                    for chunk_req in requests:
                        await self.write_obj_stream.send(chunk_req)
                        if chunk_req.flush:
                            self._flush_count += 1

                        resp = None
                        if chunk_req.state_lookup:
                            # TODO: if there's error, it'll raise error
                            # and will be handled by `recover_state_on_failure`
                            resp = await self.write_obj_stream.recv()

                        if resp:
                            if resp.persisted_size is not None:
                                self.persisted_size = resp.persisted_size
                                state[
                                    "write_state"
                                ].persisted_size = resp.persisted_size
                                self.offset = self.persisted_size
                                # Earlier appends' tail bytes are confirmed now,
                                # even if this call fails later.
                                self._trim_tail(self.persisted_size)
                            if resp.write_handle:
                                self.write_handle = resp.write_handle
                                state["write_state"].write_handle = resp.write_handle

                        yield resp

                return generator()

            # State initialization
            write_state = _WriteState(
                _MAX_CHUNK_SIZE_BYTES,
                buffer,
                self.flush_interval,
                enable_checksum=enable_checksum,
                initial_offset=start_offset,
            )
            write_state.write_handle = self.write_handle
            write_state.persisted_size = self.persisted_size
            write_state.bytes_since_last_flush = self.bytes_appended_since_last_flush

            retry_manager = _BidiStreamRetryManager(
                strategy,
                lambda r, s: send_and_recv_generator(r, s, metadata),
            )
            try:
                if deadline_at is not None:
                    # The reconnect above used part of this call's time.
                    retry_policy = retry_policy.with_timeout(
                        max(0.0, deadline_at - time.monotonic())
                    )
                await retry_manager.execute({"write_state": write_state}, retry_policy)
            except exceptions.DataLoss:
                raise
            except BaseException:
                # A retry may have reopened the stream and moved self.offset.
                await self._drop_stream_after_failed_append(start_offset)
                raise

            # Sync local markers
            self.bytes_appended_since_last_flush = write_state.bytes_since_last_flush
            self.offset = write_state.bytes_sent
            self._record_tail(data, start_offset, write_state.persisted_size or 0)

    async def simple_flush(self, retry_policy: Optional[AsyncRetry] = None) -> None:
        """Flushes the data to the server.
        Please note: Unlike `flush` it does not do `state_lookup`

        Transient errors are retried on a new stream after resending the
        appended bytes the server dropped. The server doesn't confirm this
        flush, so a stream that breaks after the request is sent is only
        noticed by the next call.

        :type retry_policy: :class:`~google.api_core.retry_async.AsyncRetry`
        :param retry_policy: (Optional) The retry policy to use for the operation.

        :rtype: None

        :raises ValueError: If the stream is not open (i.e., `open()` has not
            been called).
        :raises google.api_core.exceptions.DataLoss: If reconnecting after a
            stream failure reveals that the server lost appended bytes.
        """
        if not self._is_stream_open:
            raise ValueError("Stream is not open. Call open() before simple_flush().")

        async with self._trace_span("Storage.AsyncAppendableObjectWriter.simpleFlush"):
            await self._send_with_reconnect(
                _storage_v2.BidiWriteObjectRequest(
                    flush=True,
                ),
                retry_policy,
            )
            self.bytes_appended_since_last_flush = 0

    async def flush(self, retry_policy: Optional[AsyncRetry] = None) -> int:
        """Flushes the data to the server.

        Transient errors are retried on a new stream after resending the
        appended bytes the server dropped.

        :type retry_policy: :class:`~google.api_core.retry_async.AsyncRetry`
        :param retry_policy: (Optional) The retry policy to use for the operation.

        :rtype: int
        :returns: The persisted size after flush.

        :raises ValueError: If the stream is not open (i.e., `open()` has not
            been called).
        :raises google.api_core.exceptions.DataLoss: If reconnecting after a
            stream failure reveals that the server lost appended bytes.
        """
        if not self._is_stream_open:
            raise ValueError("Stream is not open. Call open() before flush().")

        async with self._trace_span("Storage.AsyncAppendableObjectWriter.flush"):
            response = await self._send_with_reconnect(
                _storage_v2.BidiWriteObjectRequest(
                    flush=True,
                    state_lookup=True,
                ),
                retry_policy,
            )
            self.persisted_size = response.persisted_size
            self.offset = self.persisted_size
            self.bytes_appended_since_last_flush = 0
            self._trim_tail(self.persisted_size)
            return self.persisted_size

    async def close(
        self,
        finalize_on_close=False,
        full_object_checksum: Optional[int] = None,
        retry_policy: Optional[AsyncRetry] = None,
    ) -> Union[int, _storage_v2.Object]:
        """Closes the underlying bidi-gRPC stream.

        If an earlier ``append()`` failed, this first reconnects and resends
        the appended bytes the server dropped. With ``finalize_on_close=False``
        and nothing left to resend, it marks the writer closed without
        reconnecting.

        :type finalize_on_close: bool
        :param finalize_on_close: Finalizes the Appendable Object. No more data
          can be appended.
        :type full_object_checksum: int
        :param full_object_checksum: (Optional) This should be the CRC32C checksum of
            the entire contents of the object as a 32-bit integer.
            Used only when finalize_on_close is True.

            It can be obtained by running:

            .. code-block:: python

                import google_crc32c

                data = b"Hello, world!"
                crc32c_int = google_crc32c.value(data)
                print(crc32c_int)

        :type retry_policy: :class:`~google.api_core.retry_async.AsyncRetry`
        :param retry_policy: (Optional) The retry policy to use for the operation.

        :rtype: Union[int, _storage_v2.Object]
        :returns: By default, ``self.persisted_size``. This is the size the
            server last confirmed as persisted, from the most recent
            ``flush()``, ``state_lookup()`` or flush inside ``append()``.
            Closing persists any bytes appended after that, but this value is
            not refreshed, so it can be smaller than the object size by up to
            ``flush_interval`` bytes. For the exact size, call ``flush()``
            before ``close()``, or use ``self.offset``. If
            ``finalize_on_close=True`` is passed, returns the finalized object
            resource, whose ``size`` is exact.

        :raises ValueError: If the stream is not open (i.e., `open()` has not
            been called).
        :raises ValueError: If full_object_checksum is provided but
            finalize_on_close is False.
        :raises google.api_core.exceptions.InvalidArgument: If the provided
            full_object_checksum does not match the checksum computed by the
            server.
        :raises google.api_core.exceptions.DataLoss: If reconnecting after a
            stream failure reveals that the server lost appended bytes.

        """
        if not self._is_stream_open:
            raise ValueError("Stream is not open. Call open() before close().")

        if full_object_checksum is not None and not finalize_on_close:
            raise ValueError(
                "full_object_checksum can only be provided when finalize_on_close is True."
            )

        async with self._trace_span("Storage.AsyncAppendableObjectWriter.close"):
            if finalize_on_close:
                return await self.finalize(
                    full_object_checksum=full_object_checksum,
                    retry_policy=retry_policy,
                )

            caller_retry_policy = retry_policy
            retry_policy = self._merge_retry_policy(retry_policy)
            deadline_at = (
                time.monotonic() + retry_policy.timeout
                if retry_policy.timeout is not None
                else None
            )

            def remaining_retry_policy():
                return self._remaining_retry_policy(caller_retry_policy, deadline_at)

            if self.write_obj_stream is None and not self._tail:
                # A failed append() dropped the stream and left nothing to
                # replay, so don't open a new stream just to close it.
                await self._abort_stream()
                return self.persisted_size

            attempt_count = 0
            expected_offset = self.offset

            async def _do_close():
                nonlocal attempt_count
                attempt_count += 1

                if self.write_obj_stream is None:
                    # Dropped by a failed append() or reconnect.
                    await self._reconnect_if_dropped(remaining_retry_policy())
                elif attempt_count > 1:
                    logger.info(
                        f"Re-opening the stream for close retry attempt: {attempt_count}"
                    )
                    self._is_stream_open = False
                    await self._open_stream(
                        retry_policy=remaining_retry_policy(), metadata=self._metadata
                    )
                    await self._replay_lost_tail(
                        expected_offset, remaining_retry_policy()
                    )

                await self.write_obj_stream.close()
                return self.persisted_size

            try:
                return await retry_policy(_do_close)()
            finally:
                # Closes a stream reopened by a retry that then failed.
                self._tail.clear()
                await self._abort_stream()

    async def finalize(
        self,
        full_object_checksum: Optional[int] = None,
        retry_policy: Optional[AsyncRetry] = None,
    ) -> _storage_v2.Object:
        """Finalizes the Appendable Object.

        Note: Once finalized no more data can be appended.
        This method is different from `close`. if `.close()` is called data may
        still be appended to object at a later point in time by opening with
        generation number.
        (i.e. `open(..., generation=<object_generation_number>)`.
        However if `.finalize()` is called no more data can be appended to the
        object.

        :type full_object_checksum: int
        :param full_object_checksum: (Optional) This should be the CRC32C checksum of
            the entire contents of the object as a 32-bit integer.

            It can be obtained by running:

            .. code-block:: python

                import google_crc32c

                data = b"Hello, world!"
                crc32c_int = google_crc32c.value(data)
                print(crc32c_int)

        :type retry_policy: :class:`~google.api_core.retry_async.AsyncRetry`
        :param retry_policy: (Optional) The retry policy to use for the operation.

        rtype: google.cloud.storage_v2.types.Object
        returns: The finalized object resource.

        :raises ValueError: If the stream is not open (i.e., `open()` has not
            been called).
        :raises google.api_core.exceptions.InvalidArgument: If the provided
            full_object_checksum does not match the checksum computed by the
            server.
        :raises google.api_core.exceptions.DataLoss: If reconnecting after a
            stream failure reveals that the server lost appended bytes.
        """
        if not self._is_stream_open:
            raise ValueError("Stream is not open. Call open() before finalize().")

        if full_object_checksum is None:
            finalize_req = _storage_v2.BidiWriteObjectRequest(finish_write=True)
        elif isinstance(full_object_checksum, bool) or not isinstance(
            full_object_checksum, int
        ):
            raise TypeError("full_object_checksum must be an integer.")
        elif not (0 <= full_object_checksum <= 0xFFFFFFFF):
            raise ValueError("full_object_checksum must be a 32-bit unsigned integer.")
        else:
            finalize_req = _storage_v2.BidiWriteObjectRequest(
                finish_write=True,
                object_checksums=_storage_v2.ObjectChecksums(
                    crc32c=full_object_checksum
                ),
            )

        async with self._trace_span("Storage.AsyncAppendableObjectWriter.finalize"):
            caller_retry_policy = retry_policy
            retry_policy = self._merge_retry_policy(retry_policy)
            deadline_at = (
                time.monotonic() + retry_policy.timeout
                if retry_policy.timeout is not None
                else None
            )

            def remaining_retry_policy():
                return self._remaining_retry_policy(caller_retry_policy, deadline_at)

            attempt_count = 0
            expected_offset = self.offset

            async def _do_finalize():
                nonlocal attempt_count
                attempt_count += 1

                if self.write_obj_stream is None:
                    # Dropped by a failed append() or reconnect.
                    await self._reconnect_if_dropped(remaining_retry_policy())
                elif attempt_count > 1:
                    logger.info(
                        f"Re-opening the stream for finalize retry attempt: {attempt_count}"
                    )
                    self._is_stream_open = False
                    await self._open_stream(
                        retry_policy=remaining_retry_policy(), metadata=self._metadata
                    )
                    await self._replay_lost_tail(
                        expected_offset, remaining_retry_policy()
                    )

                await self.write_obj_stream.send(finalize_req)
                response = await self.write_obj_stream.recv()
                self.object_resource = response.resource
                self.persisted_size = self.object_resource.size
                return self.object_resource

            try:
                return await retry_policy(_do_finalize)()
            finally:
                # Clear the writer state before awaiting the stream close, so a
                # cancelled finalize can't leave the writer marked open.
                self._is_stream_open = False
                self.offset = None
                self._tail.clear()
                self._metadata = None
                self._routing_token = None
                if self.write_obj_stream:
                    try:
                        await self.write_obj_stream.close()
                    except Exception as e:
                        logger.debug(
                            f"Stream close during finalize cleanup resulted in: {e}"
                        )
                    except BaseException:
                        # A cancelled close leaves the gRPC call unusable.
                        self.write_obj_stream = None
                        raise

    @property
    def is_stream_open(self) -> bool:
        return self._is_stream_open

    # helper methods.
    async def append_from_string(self, data: str):
        """
        str data will be encoded to bytes using utf-8 encoding calling

        self.append(data.encode("utf-8"))
        """
        raise NotImplementedError("append_from_string is not implemented yet.")

    async def append_from_stream(self, stream_obj):
        """
        At a time read a chunk of data (16MiB) from `stream_obj`
        and call self.append(chunk)
        """
        raise NotImplementedError("append_from_stream is not implemented yet.")

    async def append_from_file(
        self, file_obj: BufferedReader, block_size: int = _DEFAULT_FLUSH_INTERVAL_BYTES
    ):
        """
        Appends data to an Appendable Object using file_handle which is opened
        for reading in binary mode.

        :type file_obj: file
        :param file_obj: A file handle opened in binary mode for reading.

        """
        async with self._trace_span(
            "Storage.AsyncAppendableObjectWriter.appendFromFile"
        ):
            while block := file_obj.read(block_size):
                await self.append(block)
