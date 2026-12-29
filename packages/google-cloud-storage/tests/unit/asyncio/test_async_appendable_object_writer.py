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

import asyncio
import contextlib
import io
import time
import unittest.mock as mock
from unittest.mock import AsyncMock, MagicMock

import pytest
from google.api_core import exceptions
from google.api_core.retry_async import AsyncRetry
from google.rpc import status_pb2

from google.cloud._storage_v2.types import storage as storage_type
from google.cloud._storage_v2.types.storage import BidiWriteObjectRedirectedError
from google.cloud.storage import Blob, Bucket
from google.cloud.storage.asyncio.async_appendable_object_writer import (
    _DEFAULT_FLUSH_INTERVAL_BYTES,
    _MAX_CHUNK_SIZE_BYTES,
    AsyncAppendableObjectWriter,
    Preconditions,
    _is_write_retryable,
)

# Constants
BUCKET = "test-bucket"
OBJECT = "test-object"
GENERATION = 123
WRITE_HANDLE = b"test-write-handle"
PERSISTED_SIZE = 456
EIGHT_MIB = 8 * 1024 * 1024
MIB = 1024 * 1024
DATA_LESS_THAN_FLUSH_INTERVAL = (
    b"test-data"  # 9 bytes, less than default flush interval
)


_FAST_WRITE_RETRY = AsyncRetry(
    predicate=_is_write_retryable, initial=0.0, maximum=0.0, timeout=5.0
)


class TestIsWriteRetryable:
    """Exhaustive tests for retry predicate logic."""

    # TODO: remove `mock_appendable_writer` param.
    def test_standard_transient_errors(self, mock_appendable_writer):
        for exc in [
            exceptions.InternalServerError("500"),
            exceptions.ServiceUnavailable("503"),
            exceptions.DeadlineExceeded("timeout"),
            exceptions.TooManyRequests("429"),
        ]:
            assert _is_write_retryable(exc)

    def test_aborted_with_redirect_proto(self, mock_appendable_writer):
        # Direct redirect error wrapped in Aborted
        redirect = BidiWriteObjectRedirectedError(routing_token="token")
        exc = exceptions.Aborted("aborted", errors=[redirect])
        assert _is_write_retryable(exc)

    def test_aborted_with_trailers(self, mock_appendable_writer):
        # Setup Status with Redirect Detail
        status = status_pb2.Status()
        detail = status.details.add()
        detail.type_url = (
            "type.googleapis.com/google.storage.v2.BidiWriteObjectRedirectedError"
        )

        # Mock error with trailing_metadata method
        mock_grpc_error = MagicMock()
        mock_grpc_error.trailing_metadata.return_value = [
            ("grpc-status-details-bin", status.SerializeToString())
        ]

        # Aborted wraps the grpc error
        exc = exceptions.Aborted("aborted", errors=[mock_grpc_error])
        assert _is_write_retryable(exc)

    def test_aborted_without_metadata(self, mock_appendable_writer):
        mock_grpc_error = MagicMock()
        mock_grpc_error.trailing_metadata.return_value = []
        exc = exceptions.Aborted("bare aborted", errors=[mock_grpc_error])
        assert not _is_write_retryable(exc)

    def test_non_retryable_errors(self, mock_appendable_writer):
        assert not _is_write_retryable(exceptions.BadRequest("400"))
        assert not _is_write_retryable(exceptions.NotFound("404"))


@pytest.fixture
def mock_appendable_writer():
    """Fixture to provide a mock AsyncAppendableObjectWriter setup."""
    mock_client = mock.MagicMock()
    mock_client.grpc_client = mock.AsyncMock()
    # Internal stream class patch
    stream_patcher = mock.patch(
        "google.cloud.storage.asyncio.async_appendable_object_writer._AsyncWriteObjectStream"
    )
    mock_stream_cls = stream_patcher.start()
    mock_stream = mock_stream_cls.return_value

    # Configure all async methods explicitly
    mock_stream.open = AsyncMock()
    mock_stream.close = AsyncMock()
    mock_stream.send = AsyncMock()
    mock_stream.recv = AsyncMock()

    # Default mock properties
    mock_stream.is_stream_open = False
    mock_stream.persisted_size = 0
    mock_stream.generation_number = GENERATION
    mock_stream.write_handle = WRITE_HANDLE
    mock_stream.storage_class = None

    def _create_stream(*args, **kwargs):
        mock_stream.storage_class = kwargs.get("storage_class")
        return mock_stream

    mock_stream_cls.side_effect = _create_stream

    yield {
        "mock_client": mock_client,
        "mock_stream": mock_stream,
        "mock_stream_cls": mock_stream_cls,
    }

    stream_patcher.stop()


def _make_grpc_client():
    """Returns a client whose transport resolves `bidi_write_object`.

    Use it with a patched `AsyncBidiRpc` to inspect the requests sent on open.
    """
    mock_client = mock.MagicMock()
    transport = mock_client.grpc_client._client._transport
    transport.bidi_write_object = mock.sentinel.bidi_write_object
    transport._wrapped_methods = {
        mock.sentinel.bidi_write_object: mock.sentinel.wrapped_bidi_write_object
    }
    return mock_client


class TestAsyncAppendableObjectWriter:
    def _make_one(self, mock_client, **kwargs):
        return AsyncAppendableObjectWriter(mock_client, BUCKET, OBJECT, **kwargs)

    # -------------------------------------------------------------------------
    # Initialization & Configuration Tests
    # -------------------------------------------------------------------------

    def test_init_defaults(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        assert writer.bucket_name == BUCKET
        assert writer.object_name == OBJECT
        assert writer.persisted_size is None
        assert writer.bytes_appended_since_last_flush == 0
        assert writer.flush_interval == _DEFAULT_FLUSH_INTERVAL_BYTES
        assert writer.storage_class is None

    @pytest.mark.asyncio
    @pytest.mark.parametrize("storage_class", ["STANDARD", "RAPID"])
    async def test_init_with_storage_class(self, mock_appendable_writer, storage_class):
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            storage_class=storage_class,
        )
        assert writer.storage_class == storage_class

        mock_appendable_writer["mock_stream"].generation_number = 456
        mock_appendable_writer["mock_stream"].write_handle = b"new-h"
        mock_appendable_writer["mock_stream"].persisted_size = 0

        await writer.open()

        assert writer._is_stream_open
        mock_stream_cls = mock_appendable_writer["mock_stream_cls"]
        mock_stream_cls.assert_called_once_with(
            client=mock_appendable_writer["mock_client"].grpc_client,
            bucket_name=BUCKET,
            object_name=OBJECT,
            blob=None,
            generation_number=None,
            write_handle=None,
            routing_token=None,
            storage_class=storage_class,
            preconditions=None,
        )
        assert writer.write_obj_stream.storage_class == storage_class

    def test_init_with_writer_options(self, mock_appendable_writer):
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": EIGHT_MIB},
        )
        assert writer.flush_interval == EIGHT_MIB

    def test_init_validation_chunk_size_raises(self, mock_appendable_writer):
        with pytest.raises(exceptions.OutOfRange):
            self._make_one(
                mock_appendable_writer["mock_client"],
                writer_options={"FLUSH_INTERVAL_BYTES": _MAX_CHUNK_SIZE_BYTES - 1},
            )

    def test_init_validation_multiple_raises(self, mock_appendable_writer):
        with pytest.raises(exceptions.OutOfRange):
            self._make_one(
                mock_appendable_writer["mock_client"],
                writer_options={"FLUSH_INTERVAL_BYTES": _MAX_CHUNK_SIZE_BYTES + 1},
            )

    def test_init_raises_if_crc32c_missing(self, mock_appendable_writer):
        with mock.patch(
            "google.cloud.storage.asyncio._utils.google_crc32c"
        ) as mock_crc:
            mock_crc.implementation = "python"
            with pytest.raises(exceptions.FailedPrecondition):
                self._make_one(mock_appendable_writer["mock_client"])

    def test_from_blob(self, mock_appendable_writer):
        mock_blob = mock.Mock(spec=Blob)
        mock_blob.name = OBJECT
        mock_blob.bucket.name = BUCKET
        mock_blob.generation = GENERATION
        mock_blob.storage_class = "RAPID"

        writer = AsyncAppendableObjectWriter.from_blob(
            mock_appendable_writer["mock_client"],
            mock_blob,
            writer_options={"FLUSH_INTERVAL_BYTES": EIGHT_MIB},
        )

        assert writer.bucket_name == BUCKET
        assert writer.object_name == OBJECT
        assert writer.generation == GENERATION
        assert writer.flush_interval == EIGHT_MIB
        assert writer.blob == mock_blob
        assert writer.storage_class == "RAPID"

    @pytest.mark.parametrize("storage_class", ["STANDARD", "RAPID", None])
    def test_from_blob_storage_class(self, mock_appendable_writer, storage_class):
        mock_blob = mock.Mock(spec=Blob)
        mock_blob.name = OBJECT
        mock_blob.bucket.name = BUCKET
        mock_blob.generation = GENERATION
        mock_blob.storage_class = storage_class

        writer = AsyncAppendableObjectWriter.from_blob(
            mock_appendable_writer["mock_client"],
            mock_blob,
        )

        assert writer.storage_class == storage_class

    @pytest.mark.asyncio
    @pytest.mark.parametrize("storage_class", ["STANDARD", "RAPID"])
    async def test_from_blob_open_passes_storage_class(
        self, mock_appendable_writer, storage_class
    ):
        mock_blob = mock.Mock(spec=Blob)
        mock_blob.name = OBJECT
        mock_blob.bucket.name = BUCKET
        mock_blob.generation = GENERATION
        mock_blob.storage_class = storage_class

        writer = AsyncAppendableObjectWriter.from_blob(
            mock_appendable_writer["mock_client"],
            mock_blob,
        )
        mock_appendable_writer["mock_stream"].generation_number = 456
        mock_appendable_writer["mock_stream"].write_handle = b"new-h"
        mock_appendable_writer["mock_stream"].persisted_size = 0

        await writer.open()

        assert writer._is_stream_open
        mock_stream_cls = mock_appendable_writer["mock_stream_cls"]
        mock_stream_cls.assert_called_once_with(
            client=mock_appendable_writer["mock_client"].grpc_client,
            bucket_name=BUCKET,
            object_name=OBJECT,
            blob=mock_blob,
            generation_number=GENERATION,
            write_handle=None,
            routing_token=None,
            storage_class=storage_class,
            preconditions=None,
        )
        assert writer.write_obj_stream.storage_class == storage_class

    @pytest.mark.parametrize(
        "kwargs, error, match",
        [
            (
                {"preconditions": {"if_generation_match": 0}},
                TypeError,
                "must be an instance of Preconditions",
            ),
            (
                {
                    "generation": 0,
                    "preconditions": Preconditions(if_generation_match=456),
                },
                ValueError,
                "require generation=None",
            ),
            (
                {
                    "generation": GENERATION,
                    "preconditions": Preconditions(if_generation_not_match=456),
                },
                ValueError,
                "require generation=None",
            ),
            (
                {
                    "write_handle": WRITE_HANDLE,
                    "preconditions": Preconditions(if_metageneration_match=1),
                },
                ValueError,
                "write_handle",
            ),
            (
                {
                    "write_handle": WRITE_HANDLE,
                    "preconditions": Preconditions(if_metageneration_not_match=1),
                },
                ValueError,
                "write_handle",
            ),
        ],
    )
    def test_init_rejects_invalid_preconditions(
        self, mock_appendable_writer, kwargs, error, match
    ):
        with pytest.raises(error, match=match):
            self._make_one(mock_appendable_writer["mock_client"], **kwargs)

    @pytest.mark.parametrize(
        "kwargs, match",
        [
            # blob.generation is used unless `generation` overrides it.
            (
                {"preconditions": Preconditions(if_generation_match=456)},
                "require generation=None",
            ),
            (
                {
                    "write_handle": WRITE_HANDLE,
                    "preconditions": Preconditions(if_metageneration_match=1),
                },
                "write_handle",
            ),
        ],
    )
    def test_from_blob_rejects_invalid_preconditions(
        self, mock_appendable_writer, kwargs, match
    ):
        mock_blob = mock.Mock(spec=Blob)
        mock_blob.name = OBJECT
        mock_blob.bucket.name = BUCKET
        mock_blob.generation = GENERATION
        mock_blob.storage_class = None

        with pytest.raises(ValueError, match=match):
            AsyncAppendableObjectWriter.from_blob(
                mock_appendable_writer["mock_client"], mock_blob, **kwargs
            )

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "preconditions, field, value",
        [
            (
                Preconditions(if_generation_match=GENERATION),
                "if_generation_match",
                GENERATION,
            ),
            (Preconditions(if_metageneration_match=4), "if_metageneration_match", 4),
        ],
    )
    async def test_from_blob_generation_none_overwrites_fetched_blob(
        self, preconditions, field, value
    ):
        kms_key = "projects/p/locations/l/keyRings/r/cryptoKeys/k"
        # A Blob fetched from GCS carries its generation, metadata and, for CMEK
        # objects, the key version used to encrypt it.
        blob = Blob(OBJECT, bucket=Bucket(client=None, name=BUCKET))
        blob._set_properties(
            {
                "name": OBJECT,
                "generation": str(GENERATION),
                "metageneration": "4",
                "contentType": "text/plain",
                "metadata": {"k": "v"},
                "kmsKeyName": f"{kms_key}/cryptoKeyVersions/1",
            }
        )
        writer = AsyncAppendableObjectWriter.from_blob(
            _make_grpc_client(), blob, generation=None, preconditions=preconditions
        )
        open_resp = storage_type.BidiWriteObjectResponse(
            resource=storage_type.Object(generation=456, size=0),
            write_handle=storage_type.BidiWriteHandle(handle=b"wh"),
        )

        with mock.patch(
            "google.cloud.storage.asyncio.async_write_object_stream.AsyncBidiRpc"
        ) as mock_rpc_cls:
            mock_rpc_cls.return_value.open = AsyncMock()
            mock_rpc_cls.return_value.recv = AsyncMock(return_value=open_resp)
            await writer.open()

        request = mock_rpc_cls.call_args.kwargs["initial_request"]
        assert "append_object_spec" not in request
        spec = request.write_object_spec
        assert getattr(spec, field) == value
        assert spec.resource.content_type == "text/plain"
        assert dict(spec.resource.metadata) == {"k": "v"}
        # GCS rejects a key version when creating an object.
        assert spec.resource.kms_key == kms_key

    # -------------------------------------------------------------------------
    # Stream Lifecycle Tests
    # -------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_state_lookup(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        mock_appendable_writer[
            "mock_stream"
        ].recv.return_value = storage_type.BidiWriteObjectResponse(persisted_size=100)

        size = await writer.state_lookup()

        mock_appendable_writer["mock_stream"].send.assert_awaited_once()
        assert size == 100
        assert writer.persisted_size == 100

    @pytest.mark.asyncio
    async def test_open_success(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_appendable_writer["mock_stream"].generation_number = 456
        mock_appendable_writer["mock_stream"].write_handle = b"new-h"
        mock_appendable_writer["mock_stream"].persisted_size = 0

        await writer.open()

        assert writer._is_stream_open
        assert writer.generation == 456
        assert writer.write_handle == b"new-h"
        mock_appendable_writer["mock_stream"].open.assert_awaited_once()
        mock_stream_cls = mock_appendable_writer["mock_stream_cls"]
        assert mock_stream_cls.call_args.kwargs["storage_class"] is None
        assert writer.write_obj_stream.storage_class is None

    @pytest.mark.asyncio
    async def test_open_failed_precondition_not_retried(self, mock_appendable_writer):
        preconditions = Preconditions(if_generation_match=123)
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            preconditions=preconditions,
        )
        mock_appendable_writer[
            "mock_stream"
        ].open.side_effect = exceptions.FailedPrecondition("precondition failed")

        with pytest.raises(exceptions.FailedPrecondition):
            await writer.open()

        mock_appendable_writer["mock_stream"].open.assert_awaited_once()
        assert not writer.is_stream_open

    @pytest.mark.asyncio
    async def test_open_redirect_without_generation_preserves_preconditions(self):
        preconditions = Preconditions(
            if_generation_match=123, if_metageneration_match=2
        )
        writer = self._make_one(_make_grpc_client(), preconditions=preconditions)

        redirect = BidiWriteObjectRedirectedError(routing_token="rt-1")
        redirect_exc = exceptions.Aborted("redirect", errors=[redirect])
        open_resp = storage_type.BidiWriteObjectResponse(
            resource=storage_type.Object(generation=888, size=0),
            write_handle=storage_type.BidiWriteHandle(handle=b"wh-1"),
        )

        with mock.patch(
            "google.cloud.storage.asyncio.async_write_object_stream.AsyncBidiRpc"
        ) as mock_rpc_cls:
            rpc_1 = mock.MagicMock()
            rpc_1.open = AsyncMock(side_effect=redirect_exc)
            rpc_2 = mock.MagicMock()
            rpc_2.open = AsyncMock()
            rpc_2.recv = AsyncMock(return_value=open_resp)
            mock_rpc_cls.side_effect = [rpc_1, rpc_2]

            await writer.open()

        assert mock_rpc_cls.call_count == 2
        for call in mock_rpc_cls.call_args_list:
            spec = call.kwargs["initial_request"].write_object_spec
            assert spec.appendable
            assert "if_generation_match" in spec
            assert spec.if_generation_match == 123
            assert "if_metageneration_match" in spec
            assert spec.if_metageneration_match == 2

        second_meta = dict(mock_rpc_cls.call_args_list[1].kwargs["metadata"])
        assert "routing_token=rt-1" in second_meta["x-goog-request-params"]
        assert writer.generation == 888

    @pytest.mark.asyncio
    async def test_open_redirect_with_generation_switches_to_append_spec(self):
        preconditions = Preconditions(
            if_generation_match=123, if_metageneration_match=2
        )
        writer = self._make_one(_make_grpc_client(), preconditions=preconditions)

        redirect = BidiWriteObjectRedirectedError(
            routing_token="rt-2",
            write_handle=storage_type.BidiWriteHandle(handle=b"wh-2"),
            generation=777,
        )
        redirect_exc = exceptions.Aborted("redirect", errors=[redirect])
        open_resp = storage_type.BidiWriteObjectResponse(
            persisted_size=0,
            write_handle=storage_type.BidiWriteHandle(handle=b"wh-2"),
        )

        with mock.patch(
            "google.cloud.storage.asyncio.async_write_object_stream.AsyncBidiRpc"
        ) as mock_rpc_cls:
            rpc_1 = mock.MagicMock()
            rpc_1.open = AsyncMock(side_effect=redirect_exc)
            rpc_2 = mock.MagicMock()
            rpc_2.open = AsyncMock()
            rpc_2.recv = AsyncMock(return_value=open_resp)
            mock_rpc_cls.side_effect = [rpc_1, rpc_2]

            await writer.open()

        assert mock_rpc_cls.call_count == 2
        first_req = mock_rpc_cls.call_args_list[0].kwargs["initial_request"]
        assert "write_object_spec" in first_req
        assert "if_generation_match" in first_req.write_object_spec
        assert first_req.write_object_spec.if_generation_match == 123

        second_req = mock_rpc_cls.call_args_list[1].kwargs["initial_request"]
        assert "append_object_spec" in second_req
        assert second_req.append_object_spec.generation == 777
        assert second_req.append_object_spec.routing_token == "rt-2"
        # The metageneration precondition described the replaced object, not
        # the generation created by this writer.
        assert "if_metageneration_match" not in second_req.append_object_spec
        assert writer.generation == 777

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "generation, preconditions, resent",
        [
            # The writer created the generation, so the precondition described
            # the replaced object (the new generation starts at metageneration 1).
            (
                None,
                Preconditions(if_generation_match=0, if_metageneration_match=1),
                False,
            ),
            # The caller opened an existing generation, which it still describes.
            (GENERATION, Preconditions(if_metageneration_match=1), True),
        ],
    )
    async def test_reopen_resends_metageneration_only_in_append_mode(
        self, generation, preconditions, resent
    ):
        writer = self._make_one(
            _make_grpc_client(), generation=generation, preconditions=preconditions
        )
        open_resp = storage_type.BidiWriteObjectResponse(
            resource=storage_type.Object(generation=GENERATION, size=0),
            write_handle=storage_type.BidiWriteHandle(handle=b"wh"),
        )

        with mock.patch(
            "google.cloud.storage.asyncio.async_write_object_stream.AsyncBidiRpc"
        ) as mock_rpc_cls:
            mock_rpc_cls.return_value.open = AsyncMock()
            mock_rpc_cls.return_value.recv = AsyncMock(return_value=open_resp)
            await writer.open()
            # Simulate reconnect re-opening the writer
            writer.write_obj_stream._is_stream_open = False
            writer._is_stream_open = False
            await writer.open()

        assert mock_rpc_cls.call_count == 2
        reopen_req = mock_rpc_cls.call_args_list[1].kwargs["initial_request"]
        assert reopen_req.append_object_spec.generation == GENERATION
        assert ("if_metageneration_match" in reopen_req.append_object_spec) == resent

    def test_on_open_error_redirection(self, mock_appendable_writer):
        """Verify redirect info is extracted from helper."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        redirect = BidiWriteObjectRedirectedError(
            routing_token="rt1",
            write_handle=storage_type.BidiWriteHandle(handle=b"h1"),
            generation=777,
        )

        with mock.patch(
            "google.cloud.storage.asyncio.async_appendable_object_writer._extract_bidi_writes_redirect_proto",
            return_value=redirect,
        ):
            writer._on_open_error(exceptions.Aborted("redirect"))

        assert writer._routing_token == "rt1"
        assert writer.write_handle.handle == b"h1"
        assert writer.generation == 777

    @pytest.mark.asyncio
    async def test_open_closes_existing_stream(self, mock_appendable_writer):
        """Verify proper cleanup of existing stream on re-open."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        # We simulate a state where write_obj_stream exists but we are opening (e.g. retry or stale)
        writer._is_stream_open = False
        # Set an existing stream
        old_stream = mock.AsyncMock()
        old_stream.is_stream_open = True
        writer.write_obj_stream = old_stream

        # Mock the creation of NEW stream to avoid overwriting our old_stream reference too early if we needed it,
        # but here we just want to verify old_stream.close() is called.

        # Act
        await writer.open()

        # Assert
        old_stream.close.assert_awaited_once()
        assert writer.write_obj_stream != old_stream
        assert writer._is_stream_open

    @pytest.mark.asyncio
    async def test_open_logs_warning_on_close_error(self, mock_appendable_writer):
        """Verify logging when closing existing stream fails."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        old_stream = mock.AsyncMock()
        old_stream.is_stream_open = True
        old_stream.close.side_effect = ValueError("close failed")
        writer.write_obj_stream = old_stream
        writer._is_stream_open = False

        with mock.patch(
            "google.cloud.storage.asyncio.async_appendable_object_writer.logger"
        ) as mock_logger:
            await writer.open()

            mock_logger.warning.assert_called_once()
            args, _ = mock_logger.warning.call_args
            assert "Error closing previous write stream" in args[0]
            assert "close failed" in args[0]

    # -------------------------------------------------------------------------
    # Append Tests
    # -------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_append_data_less_than_flush_interval(self, mock_appendable_writer):
        """Verify append orchestrates manager and drives the internal generator."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.persisted_size = 0
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]
        writer.write_obj_stream.send = AsyncMock()

        data_len = len(DATA_LESS_THAN_FLUSH_INTERVAL)
        await writer.append(DATA_LESS_THAN_FLUSH_INTERVAL)

        assert writer.offset == data_len
        assert writer.bytes_appended_since_last_flush == data_len

    @pytest.mark.asyncio
    async def test_append_with_checksum_disabled(self, mock_appendable_writer):
        """Verify append propagates enable_checksum=False to the _WriteState."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.persisted_size = 0
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]
        writer.write_obj_stream.send = AsyncMock()

        with mock.patch(
            "google.cloud.storage.asyncio.async_appendable_object_writer._BidiStreamRetryManager"
        ) as MockManager:
            mock_execute = AsyncMock()
            MockManager.return_value.execute = mock_execute

            await writer.append(DATA_LESS_THAN_FLUSH_INTERVAL, enable_checksum=False)

            # Check that execute was called with a state dictionary containing write_state having enable_checksum=False
            mock_execute.assert_called_once()
            state_arg = mock_execute.call_args[0][0]
            assert "write_state" in state_arg
            assert state_arg["write_state"].enable_checksum is False

    @pytest.mark.parametrize(
        "data_len",
        [
            _DEFAULT_FLUSH_INTERVAL_BYTES - 1,
            _DEFAULT_FLUSH_INTERVAL_BYTES,
            _DEFAULT_FLUSH_INTERVAL_BYTES + 1,
        ],
    )
    @pytest.mark.asyncio
    async def test_append(self, data_len, mock_appendable_writer):
        """Verify append orchestrates manager and drives the internal generator."""
        # Arrange
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.persisted_size = 0
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]
        writer.write_obj_stream.send = AsyncMock()

        # if data > flush interval then we expect 1 flush & 1 state_lookup going through
        # which means we will do 1 recv() call.
        writer.write_obj_stream.recv = AsyncMock(
            return_value=storage_type.BidiWriteObjectResponse(
                persisted_size=_DEFAULT_FLUSH_INTERVAL_BYTES
            )
        )
        data = b"a" * data_len

        # Act
        await writer.append(data)

        # Assert
        expected_recv_count = data_len // _DEFAULT_FLUSH_INTERVAL_BYTES
        assert writer.offset == data_len
        assert (
            writer.bytes_appended_since_last_flush
            == data_len % _DEFAULT_FLUSH_INTERVAL_BYTES
        )
        assert (
            writer.persisted_size == expected_recv_count * _DEFAULT_FLUSH_INTERVAL_BYTES
        )
        assert writer.write_obj_stream.send.await_count == -(
            -data_len // _MAX_CHUNK_SIZE_BYTES
        )  # Ceiling division for number of chunks
        assert (
            writer.write_obj_stream.recv.await_count == expected_recv_count
        )  # Expect 1 recv per flush interval

    @pytest.mark.asyncio
    async def test_append_recovery_reopens_stream(self, mock_appendable_writer):
        """Verifies re-opening logic on retry."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"], write_handle=b"h1"
        )
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]
        # Setup mock to allow close() call
        mock_appendable_writer["mock_stream"].is_stream_open = True

        async def mock_open(retry_policy=None, metadata=None):
            writer.write_obj_stream = mock_appendable_writer["mock_stream"]
            writer._is_stream_open = True
            writer.persisted_size = 5
            writer.write_handle = b"h_recovered"

        with mock.patch.object(
            writer, "_open_stream", side_effect=mock_open
        ) as mock_writer_open:
            with mock.patch(
                "google.cloud.storage.asyncio.async_appendable_object_writer._BidiStreamRetryManager"
            ) as MockManager:

                async def mock_execute(state, policy):
                    factory = MockManager.call_args[0][1]
                    # Simulate Attempt 1 fail
                    gen1 = factory([], state)
                    try:
                        await gen1.__anext__()
                    except Exception:
                        pass
                    # Simulate Attempt 2
                    gen2 = factory([], state)
                    mock_appendable_writer["mock_stream"].recv.return_value = None
                    async for _ in gen2:
                        pass

                MockManager.return_value.execute.side_effect = mock_execute
                await writer.append(b"0123456789")

                # mock_appendable_writer["mock_stream"].close.assert_awaited() # Removed because open() is mocked
                mock_writer_open.assert_awaited()
                assert writer.persisted_size == 5

    @staticmethod
    def _attach_in_memory_server(mock_stream, fail_at_offset, failure):
        """Configures mock_stream as an in-memory appendable object that fails once."""
        server_bytes = bytearray()
        persisted_bytes = 0
        failed_once = False
        finished = False
        open_metadata = []

        async def fake_open(metadata=None):
            open_metadata.append(metadata)
            mock_stream.is_stream_open = True
            mock_stream.generation_number = GENERATION
            mock_stream.write_handle = WRITE_HANDLE
            mock_stream.persisted_size = persisted_bytes
            del server_bytes[persisted_bytes:]

        async def fake_send(request):
            nonlocal persisted_bytes, failed_once, finished
            chunk_content = request.checksummed_data.content
            if chunk_content:
                if not failed_once and request.write_offset >= fail_at_offset:
                    failed_once = True
                    # The broken stream can't be closed gracefully.
                    mock_stream.is_stream_open = False
                    raise failure
                assert request.write_offset == len(server_bytes)
                server_bytes.extend(chunk_content)
            if request.flush or request.finish_write:
                persisted_bytes = len(server_bytes)
            finished = finished or request.finish_write

        async def fake_recv():
            if finished:
                return storage_type.BidiWriteObjectResponse(
                    resource=storage_type.Object(size=persisted_bytes)
                )
            return storage_type.BidiWriteObjectResponse(
                persisted_size=persisted_bytes,
                write_handle=storage_type.BidiWriteHandle(handle=WRITE_HANDLE),
            )

        async def fake_close():
            # A graceful close persists everything sent on the stream.
            nonlocal persisted_bytes
            persisted_bytes = len(server_bytes)
            mock_stream.is_stream_open = False

        mock_stream.open.side_effect = fake_open
        mock_stream.send.side_effect = fake_send
        mock_stream.recv.side_effect = fake_recv
        mock_stream.close.side_effect = fake_close
        mock_stream.socket_like_rpc.close = AsyncMock()
        return server_bytes, open_metadata

    @staticmethod
    def _payload(segments):
        """Builds bytes from (byte, length) segments, so slice mix-ups show up."""
        return b"".join(byte * length for byte, length in segments)

    @pytest.mark.parametrize(
        "flush_interval, first_segments, second_segments, fail_at_offset, failure, "
        "expected_routing_token, expected_persisted_size, expected_since_last_flush",
        [
            # persisted_size > len(second_payload): must not seek past buffer EOF.
            pytest.param(
                _MAX_CHUNK_SIZE_BYTES,
                [(b"A", 2 * _MAX_CHUNK_SIZE_BYTES)],
                [(b"B", _MAX_CHUNK_SIZE_BYTES), (b"C", 512)],
                3 * _MAX_CHUNK_SIZE_BYTES,
                exceptions.ServiceUnavailable("transient 503"),
                None,
                3 * _MAX_CHUNK_SIZE_BYTES,
                512,
                id="persisted-past-buffer-end",
            ),
            # initial_offset < persisted_size < len(second_payload): seek relative to initial_offset.
            pytest.param(
                _MAX_CHUNK_SIZE_BYTES,
                [(b"0", _MAX_CHUNK_SIZE_BYTES)],
                [
                    (b"1", _MAX_CHUNK_SIZE_BYTES),
                    (b"2", _MAX_CHUNK_SIZE_BYTES),
                    (b"3", _MAX_CHUNK_SIZE_BYTES),
                ],
                2 * _MAX_CHUNK_SIZE_BYTES,
                exceptions.ServiceUnavailable("transient 503"),
                None,
                4 * _MAX_CHUNK_SIZE_BYTES,
                0,
                id="persisted-inside-buffer",
            ),
            # Redirect error during second append: forwards routing_token and preserves offset.
            pytest.param(
                _MAX_CHUNK_SIZE_BYTES,
                [(b"M", _MAX_CHUNK_SIZE_BYTES)],
                [(b"N", 4096)],
                _MAX_CHUNK_SIZE_BYTES,
                exceptions.Aborted(
                    "redirect",
                    errors=[
                        BidiWriteObjectRedirectedError(
                            routing_token="redirect-token-2",
                            write_handle=storage_type.BidiWriteHandle(
                                handle=b"redirected-handle"
                            ),
                        )
                    ],
                ),
                "redirect-token-2",
                _MAX_CHUNK_SIZE_BYTES,
                4096,
                id="redirect",
            ),
            # Payloads not aligned to flush_interval (gcsfs put_file shape): the
            # first append leaves 1 MiB unflushed, the retry starts mid-buffer
            # after the flush at 9 MiB.
            pytest.param(
                4 * MIB,
                [(b"P", 4 * MIB), (b"O", 1 * MIB)],
                [(b"Q", 2 * MIB), (b"R", 2 * MIB), (b"S", 1 * MIB)],
                9 * MIB,
                exceptions.ServiceUnavailable("transient 503"),
                None,
                9 * MIB,
                1 * MIB,
                id="unaligned-to-flush-interval",
            ),
        ],
    )
    @pytest.mark.asyncio
    async def test_append_multi_call_retry_preserves_alignment(
        self,
        mock_appendable_writer,
        flush_interval,
        first_segments,
        second_segments,
        fail_at_offset,
        failure,
        expected_routing_token,
        expected_persisted_size,
        expected_since_last_flush,
    ):
        """Verify retries on subsequent append calls preserve byte alignment."""
        from google.api_core.retry_async import AsyncRetry

        first_payload = self._payload(first_segments)
        second_payload = self._payload(second_segments)
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": flush_interval},
        )
        server_bytes, open_metadata = self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"], fail_at_offset, failure
        )
        fast_retry = AsyncRetry(
            predicate=_is_write_retryable, initial=0.0, maximum=0.0, multiplier=1.0
        )

        await writer.open(retry_policy=fast_retry)
        await writer.append(first_payload, retry_policy=fast_retry)
        await writer.append(
            second_payload,
            retry_policy=fast_retry,
            metadata=[("x-custom-header", "1")],
        )

        expected_payload = first_payload + second_payload
        assert bytes(server_bytes) == expected_payload
        assert writer.offset == len(expected_payload)
        assert writer.persisted_size == expected_persisted_size
        assert writer.bytes_appended_since_last_flush == expected_since_last_flush
        if expected_routing_token:
            assert (
                "x-goog-request-params",
                f"routing_token={expected_routing_token}",
            ) in (open_metadata[-1] or [])

    @staticmethod
    def _fast_retry():
        from google.api_core.retry_async import AsyncRetry

        return AsyncRetry(
            predicate=_is_write_retryable, initial=0.0, maximum=0.0, multiplier=1.0
        )

    @pytest.mark.parametrize(
        "flush_interval, payload_segments, fail_at_offset",
        [
            # Unflushed 1 MiB from the first append is lost when the stream
            # resets at 6 MiB, before the next flush at 9 MiB.
            pytest.param(
                4 * MIB,
                [[(b"P", 5 * MIB)], [(b"Q", 5 * MIB)]],
                6 * MIB,
                id="2x5MiB-reset-at-6MiB",
            ),
            # 1 MiB appends: the reset at 5 MiB loses the 5th append.
            pytest.param(
                4 * MIB,
                [[(bytes([65 + i]), MIB)] for i in range(10)],
                5 * MIB,
                id="10x1MiB-reset-at-5MiB",
            ),
            # Many small appends share one flush window (gcsfs ZonalFile.write).
            pytest.param(
                _MAX_CHUNK_SIZE_BYTES,
                [[(bytes([i % 251]), 64 * 1024)] for i in range(100)],
                3 * MIB,
                id="100x64KiB-reset-at-3MiB",
            ),
        ],
    )
    @pytest.mark.asyncio
    async def test_append_multi_call_replays_lost_tail_from_prior_appends(
        self, mock_appendable_writer, flush_interval, payload_segments, fail_at_offset
    ):
        """Verify a reset that drops unflushed bytes of earlier calls recovers."""
        payloads = [self._payload(segments) for segments in payload_segments]
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": flush_interval},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        server_bytes, _ = self._attach_in_memory_server(
            mock_stream,
            fail_at_offset,
            exceptions.ServiceUnavailable("stream reset"),
        )

        await writer.open(retry_policy=self._fast_retry())
        for payload in payloads:
            await writer.append(payload, retry_policy=self._fast_retry())
            assert (writer._tail_offset + len(writer._tail)) == writer.offset
            assert len(writer._tail) < flush_interval

        expected_payload = b"".join(payloads)
        assert bytes(server_bytes) == expected_payload
        assert writer.offset == len(expected_payload)
        assert mock_stream.open.await_count == 2

    @pytest.mark.asyncio
    async def test_append_replays_copy_when_caller_reuses_buffer(
        self, mock_appendable_writer
    ):
        """Verify the tail is a copy and the caller's buffer is released."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        server_bytes, _ = self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            MIB,
            exceptions.ServiceUnavailable("stream reset"),
        )
        await writer.open(retry_policy=self._fast_retry())

        reused_buffer = bytearray(b"a" * MIB)
        await writer.append(reused_buffer, retry_policy=self._fast_retry())
        # Resizing raises BufferError if append() still exports the buffer.
        reused_buffer.extend(b"z")
        reused_buffer[:MIB] = b"z" * MIB
        await writer.append(b"b" * MIB, retry_policy=self._fast_retry())

        assert bytes(server_bytes) == b"a" * MIB + b"b" * MIB

    @pytest.mark.asyncio
    async def test_append_raises_data_loss_when_server_lost_bytes_before_tail(
        self, mock_appendable_writer
    ):
        """Verify DataLoss when the server reports less than the tail start."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        mock_stream.persisted_size = 100

        # Track the stream's open state, so only an explicit close closes it.
        async def stream_open(*args, **kwargs):
            mock_stream.is_stream_open = True

        async def stream_close():
            mock_stream.is_stream_open = False

        mock_stream.open.side_effect = stream_open
        mock_stream.close.side_effect = stream_close

        await writer.open()
        await writer.append(b"x" * 10)
        assert (writer._tail_offset, len(writer._tail)) == (100, 10)

        mock_stream.persisted_size = 50
        mock_stream.send.side_effect = exceptions.ServiceUnavailable("stream reset")
        with pytest.raises(exceptions.DataLoss, match="Expected persisted_size >= 100"):
            await writer.append(b"y" * 10, retry_policy=self._fast_retry())

        # The retry's open() closes the first stream, and the DataLoss path
        # closes the reopened one, so a later close(finalize_on_close=True)
        # raises instead of finalizing the truncated object.
        assert mock_stream.close.await_count == 2
        assert not mock_stream.is_stream_open
        assert not writer.is_stream_open
        with pytest.raises(ValueError, match="Stream is not open"):
            await writer.close(finalize_on_close=True)

    @pytest.mark.asyncio
    async def test_flush_and_state_lookup_trim_tail(self, mock_appendable_writer):
        """Verify the tail shrinks only when the server confirms persistence."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            100 * MIB,
            exceptions.ServiceUnavailable("unused"),
        )
        await writer.open()

        await writer.append(b"a" * MIB)
        assert (writer._tail_offset, len(writer._tail)) == (0, MIB)

        # simple_flush() gets no confirmation, so the tail is kept.
        await writer.simple_flush()
        assert len(writer._tail) == MIB
        # state_lookup() reports the persisted size and trims the tail.
        await writer.state_lookup()
        assert (writer._tail_offset, len(writer._tail)) == (MIB, 0)

        await writer.append(b"b" * MIB)
        assert (writer._tail_offset, len(writer._tail)) == (MIB, MIB)
        await writer.flush()
        assert (writer._tail_offset, len(writer._tail)) == (2 * MIB, 0)

    @pytest.mark.asyncio
    async def test_state_lookup_inside_tail_trims_confirmed_bytes(
        self, mock_appendable_writer
    ):
        """Verify a confirmation inside the tail drops only the confirmed bytes."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            100 * MIB,
            exceptions.ServiceUnavailable("unused"),
        )
        await writer.open()

        await writer.append(b"a" * MIB)
        # The fake server persists 1 MiB here, but the writer isn't told.
        await writer.simple_flush()
        await writer.append(b"b" * MIB)
        await writer.append(b"c" * MIB)
        assert (writer._tail_offset, len(writer._tail)) == (0, 3 * MIB)

        await writer.state_lookup()
        assert (writer._tail_offset, len(writer._tail)) == (MIB, 2 * MIB)

    @pytest.mark.asyncio
    async def test_append_caps_tail_at_twice_flush_interval(
        self, mock_appendable_writer
    ):
        """Verify the oldest tail bytes are dropped past 2 * flush_interval."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": _MAX_CHUNK_SIZE_BYTES},
        )
        self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            100 * MIB,
            exceptions.ServiceUnavailable("unused"),
        )
        await writer.open()

        # simple_flush() resets the flush counter without a confirmation, so
        # the tail grows past flush_interval.
        for payload_size in [MIB // 2, 3 * MIB // 2, 3 * MIB // 2, 3 * MIB // 2]:
            await writer.append(b"t" * payload_size)
            await writer.simple_flush()

        # 5 MiB of tail exceeds the 4 MiB cap, so the oldest 1 MiB is dropped.
        assert writer._tail_offset == MIB
        assert len(writer._tail) == 2 * _MAX_CHUNK_SIZE_BYTES
        assert (writer._tail_offset + len(writer._tail)) == writer.offset

    @pytest.mark.parametrize("finalize_on_close", [False, True])
    @pytest.mark.asyncio
    async def test_close_replays_lost_tail_after_reconnect(
        self, mock_appendable_writer, finalize_on_close
    ):
        """Verify close() and finalize() resend lost tail bytes, then close."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        server_bytes, _ = self._attach_in_memory_server(
            mock_stream, 100 * MIB, exceptions.ServiceUnavailable("unused")
        )
        await writer.open()
        # 3 MiB unflushed tail: the replay spans two 2 MiB chunks.
        await writer.append(b"c" * (7 * MIB))
        assert (writer._tail_offset, len(writer._tail)) == (4 * MIB, 3 * MIB)

        stream_reset = exceptions.ServiceUnavailable("stream reset")
        if finalize_on_close:
            server_send = mock_stream.send.side_effect
            finish_write_attempts = []

            async def fail_first_finish_write(request):
                if request.finish_write:
                    finish_write_attempts.append(request)
                    if len(finish_write_attempts) == 1:
                        mock_stream.is_stream_open = False
                        raise stream_reset
                await server_send(request)

            mock_stream.send.side_effect = fail_first_finish_write
        else:
            server_close = mock_stream.close.side_effect
            close_attempts = []

            async def fail_first_close():
                close_attempts.append(None)
                if len(close_attempts) == 1:
                    mock_stream.is_stream_open = False
                    raise stream_reset
                await server_close()

            mock_stream.close.side_effect = fail_first_close

        result = await writer.close(
            finalize_on_close=finalize_on_close, retry_policy=self._fast_retry()
        )

        assert bytes(server_bytes) == b"c" * (7 * MIB)
        assert mock_stream.open.await_count == 2
        assert len(writer._tail) == 0
        if finalize_on_close:
            assert len(finish_write_attempts) == 2
            assert result.size == 7 * MIB
            assert writer.persisted_size == 7 * MIB
        else:
            # close() returns the last confirmed size (see its docstring).
            assert result == 4 * MIB

    @pytest.mark.parametrize("next_step", ["finalize", "retry-append"])
    @pytest.mark.asyncio
    async def test_failed_append_after_reopen_recovers_on_next_call(
        self, mock_appendable_writer, next_step
    ):
        """Verify a failed append after a mid-retry reopen can't truncate the object."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        server_bytes, _ = self._attach_in_memory_server(
            mock_stream, 6 * MIB, exceptions.ServiceUnavailable("stream reset")
        )
        server_send = mock_stream.send.side_effect
        fail_after_reopen = [True]

        async def send(request):
            # The retry reopens the stream, then fails for good.
            if (
                mock_stream.open.await_count == 2
                and fail_after_reopen[0]
                and request.checksummed_data.content
            ):
                fail_after_reopen[0] = False
                # The stream is still open, so the writer must cancel it.
                raise exceptions.BadRequest("fails after reopen")
            await server_send(request)

        mock_stream.send.side_effect = send
        first = self._payload([(b"A", 4 * MIB), (b"a", MIB)])
        second = self._payload([(b"B", 3 * MIB), (b"b", 2 * MIB)])

        await writer.open()
        await writer.append(first, retry_policy=self._fast_retry())
        with pytest.raises(exceptions.BadRequest):
            await writer.append(second, retry_policy=self._fast_retry())

        # The writer forgets the stream and goes back to the acknowledged size.
        assert writer.offset == len(first)
        assert writer.write_obj_stream is None
        assert writer.is_stream_open
        mock_stream.socket_like_rpc.close.assert_awaited_once()

        expected = first
        if next_step == "retry-append":
            await writer.append(second, retry_policy=self._fast_retry())
            expected = first + second
        result = await writer.close(
            finalize_on_close=True, retry_policy=self._fast_retry()
        )

        assert bytes(server_bytes) == expected
        assert result.size == len(expected)

    @pytest.mark.asyncio
    async def test_failed_append_partly_persisted_raises_data_loss_on_next_call(
        self, mock_appendable_writer
    ):
        """Verify the next call fails if the server kept part of a failed append."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": _MAX_CHUNK_SIZE_BYTES},
        )
        self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            3 * MIB,
            exceptions.BadRequest("fails after a flush"),
        )
        await writer.open()
        await writer.append(b"a" * MIB)
        # The flush at 3 MiB persists part of this call before it fails.
        with pytest.raises(exceptions.BadRequest):
            await writer.append(b"b" * (4 * MIB))
        assert writer.offset == MIB

        with pytest.raises(exceptions.DataLoss, match="more than the 1048576 bytes"):
            await writer.append(b"c" * MIB)
        assert not writer.is_stream_open
        with pytest.raises(ValueError, match="Stream is not open"):
            await writer.close(finalize_on_close=True)

    @pytest.mark.asyncio
    async def test_flush_inside_failed_append_trims_earlier_tail(
        self, mock_appendable_writer
    ):
        """Verify a flush confirmed inside a failed append trims the earlier tail."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        self._attach_in_memory_server(
            mock_stream, 9 * MIB, exceptions.BadRequest("fails after a flush")
        )
        await writer.open()
        await writer.append(b"a" * (5 * MIB), retry_policy=self._fast_retry())
        assert (writer._tail_offset, len(writer._tail)) == (4 * MIB, MIB)

        # The flush inside this call confirms the earlier 1 MiB tail, then the
        # call fails after it.
        with pytest.raises(exceptions.BadRequest):
            await writer.append(b"b" * (5 * MIB), retry_policy=self._fast_retry())
        assert len(writer._tail) == 0

        # Nothing is left to replay, so close() neither reopens nor raises
        # DataLoss over the original error.
        await writer.close(retry_policy=self._fast_retry())
        assert mock_stream.open.await_count == 1
        assert not writer.is_stream_open

    @pytest.mark.asyncio
    async def test_append_reopen_uses_caller_retry_policy(self, mock_appendable_writer):
        """Verify append()'s reopen keeps the caller's deadline and on_error."""
        from google.api_core.retry_async import AsyncRetry

        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            _MAX_CHUNK_SIZE_BYTES,
            exceptions.ServiceUnavailable("stream reset"),
        )
        await writer.open()
        open_policies = []
        original_open_stream = writer._open_stream

        async def recording_open_stream(retry_policy=None, metadata=None):
            open_policies.append(retry_policy)
            await original_open_stream(retry_policy=retry_policy, metadata=metadata)

        writer._open_stream = recording_open_stream
        errors = []

        def on_error(exc):
            errors.append(exc)

        caller_policy = AsyncRetry(
            predicate=_is_write_retryable,
            initial=0.0,
            maximum=0.0,
            multiplier=1.0,
            timeout=5.0,
            on_error=on_error,
        )

        # The second chunk fails, so append() reopens the stream once.
        await writer.append(
            b"c" * (2 * _MAX_CHUNK_SIZE_BYTES), retry_policy=caller_policy
        )

        [reopen_policy] = open_policies
        assert 0 < reopen_policy.timeout <= 5.0
        assert reopen_policy._predicate is _is_write_retryable
        reopen_error = exceptions.ServiceUnavailable("reopen retry")
        reopen_policy._on_error(reopen_error)
        assert errors[-1] is reopen_error

    async def _dropped_writer(self, mock_appendable_writer, first):
        """Returns a writer whose append() after `first` failed and dropped the stream."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        server_bytes, _ = self._attach_in_memory_server(
            mock_stream, len(first), exceptions.BadRequest("append fails")
        )
        await writer.open()
        await writer.append(first, retry_policy=self._fast_retry())
        with pytest.raises(exceptions.BadRequest):
            await writer.append(b"B" * MIB, retry_policy=self._fast_retry())
        assert writer.write_obj_stream is None
        assert writer.is_stream_open
        assert writer.offset == len(first)
        return writer, mock_stream, server_bytes

    @staticmethod
    def _fail_next_data_send(mock_stream, failure):
        """Makes the next send that carries data raise `failure` once."""
        server_send = mock_stream.send.side_effect
        pending = [failure]

        async def send(request):
            if pending and request.checksummed_data.content:
                mock_stream.is_stream_open = False
                raise pending.pop()
            await server_send(request)

        mock_stream.send.side_effect = send

    @pytest.mark.parametrize("next_step", ["finalize", "retry-append"])
    @pytest.mark.parametrize(
        "replay_failure",
        [exceptions.BadRequest("replay fails"), asyncio.CancelledError()],
        ids=["error", "cancelled"],
    )
    @pytest.mark.asyncio
    async def test_failed_replay_keeps_acknowledged_offset(
        self, mock_appendable_writer, replay_failure, next_step
    ):
        """Verify a failed or cancelled replay can't lower the acknowledged offset."""
        first = self._payload([(b"A", 4 * MIB), (b"a", MIB)])
        writer, mock_stream, server_bytes = await self._dropped_writer(
            mock_appendable_writer, first
        )
        second = self._payload([(b"C", 3 * MIB), (b"c", 2 * MIB)])
        self._fail_next_data_send(mock_stream, replay_failure)

        # Reconnects, then the 1 MiB tail replay fails.
        with pytest.raises(type(replay_failure)):
            await writer.append(second, retry_policy=self._fast_retry())

        assert writer.offset == len(first)
        assert writer.write_obj_stream is None
        assert writer.is_stream_open

        expected = first
        if next_step == "retry-append":
            await writer.append(second, retry_policy=self._fast_retry())
            expected = first + second
        result = await writer.close(
            finalize_on_close=True, retry_policy=self._fast_retry()
        )

        assert bytes(server_bytes) == expected
        assert result.size == len(expected)

    @pytest.mark.asyncio
    async def test_failed_reconnect_open_keeps_writer_dropped(
        self, mock_appendable_writer
    ):
        """Verify a failed reopen leaves the writer dropped, not closed."""
        first = self._payload([(b"A", 4 * MIB), (b"a", MIB)])
        writer, mock_stream, server_bytes = await self._dropped_writer(
            mock_appendable_writer, first
        )
        server_open = mock_stream.open.side_effect
        open_failures = [exceptions.BadRequest("open fails")]

        async def open_stream(*args, **kwargs):
            if open_failures:
                raise open_failures.pop()
            await server_open(*args, **kwargs)

        mock_stream.open.side_effect = open_stream

        with pytest.raises(exceptions.BadRequest, match="open fails"):
            await writer.flush()

        assert writer.offset == len(first)
        assert writer.write_obj_stream is None
        assert writer.is_stream_open
        result = await writer.close(
            finalize_on_close=True, retry_policy=self._fast_retry()
        )
        assert bytes(server_bytes) == first
        assert result.size == len(first)

    @staticmethod
    def _fail_next_flush(mock_stream, failure, fail_on, times=1):
        """Makes the next `times` flushes or state lookups fail on `send` or `recv`.

        Like a real transport error, the stream still reports itself open, so
        the writer must cancel it. The next open keeps only flushed bytes.
        Returns the flush and state lookup requests the server received.
        """
        server_send = mock_stream.send.side_effect
        server_recv = mock_stream.recv.side_effect
        failures_left = [times]
        received = []

        async def send(request):
            is_flush_request = (
                request.flush or request.state_lookup
            ) and not request.checksummed_data.content
            if is_flush_request and fail_on == "send" and failures_left[0] > 0:
                failures_left[0] -= 1
                raise failure
            if is_flush_request:
                received.append(request)
            await server_send(request)

        async def recv():
            if fail_on == "recv" and failures_left[0] > 0:
                failures_left[0] -= 1
                raise failure
            return await server_recv()

        mock_stream.send.side_effect = send
        mock_stream.recv.side_effect = recv
        return received

    async def _writer_with_unflushed_tail(self, mock_appendable_writer):
        """Returns a writer that appended 5 MiB, of which the last 1 MiB is unflushed."""
        payload = self._payload([(b"A", 4 * MIB), (b"a", MIB)])
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        server_bytes, _ = self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            100 * MIB,
            exceptions.ServiceUnavailable("unused"),
        )
        await writer.open()
        await writer.append(payload, retry_policy=self._fast_retry())
        assert (writer._tail_offset, len(writer._tail)) == (4 * MIB, MIB)
        return writer, server_bytes, payload

    @pytest.mark.parametrize(
        "method, fail_on, expected_result, expected_received",
        [
            ("flush", "send", 5 * MIB, 1),
            ("flush", "recv", 5 * MIB, 2),
            ("state_lookup", "send", 4 * MIB, 1),
            ("state_lookup", "recv", 4 * MIB, 2),
            ("simple_flush", "send", None, 1),
        ],
    )
    @pytest.mark.asyncio
    @mock.patch("asyncio.sleep", new_callable=AsyncMock)
    async def test_flush_retries_on_new_stream(
        self,
        _mock_sleep,
        mock_appendable_writer,
        method,
        fail_on,
        expected_result,
        expected_received,
    ):
        """Verify a 503 during a flush cancels the stream, reconnects, and retries.

        Only a flush that failed on recv was persisted first. Otherwise the
        server drops the unflushed 1 MiB on reconnect, so it is resent.
        """
        writer, server_bytes, payload = await self._writer_with_unflushed_tail(
            mock_appendable_writer
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        received = self._fail_next_flush(
            mock_stream, exceptions.ServiceUnavailable("flush 503"), fail_on
        )
        recv_count = mock_stream.recv.await_count

        result = await getattr(writer, method)()

        assert result == expected_result
        # The retried request reached the server.
        assert len(received) == expected_received
        if method == "simple_flush":
            assert mock_stream.recv.await_count == recv_count
        assert mock_stream.socket_like_rpc.close.await_count == 1
        assert mock_stream.open.await_count == 2
        assert writer.offset == len(payload)
        assert bytes(server_bytes) == payload

    @pytest.mark.parametrize(
        "failure",
        [exceptions.BadRequest("flush fails"), asyncio.CancelledError()],
        ids=["error", "cancelled"],
    )
    @pytest.mark.asyncio
    async def test_failed_flush_keeps_writer_dropped_at_acknowledged_offset(
        self, mock_appendable_writer, failure
    ):
        """Verify a flush that can't be retried leaves the writer to reconnect later."""
        writer, server_bytes, payload = await self._writer_with_unflushed_tail(
            mock_appendable_writer
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        self._fail_next_flush(mock_stream, failure, "send")

        with pytest.raises(type(failure)):
            await writer.flush()

        assert mock_stream.socket_like_rpc.close.await_count == 1
        assert writer.write_obj_stream is None
        assert writer.is_stream_open
        assert writer.offset == len(payload)
        result = await writer.close(
            finalize_on_close=True, retry_policy=self._fast_retry()
        )
        assert bytes(server_bytes) == payload
        assert result.size == len(payload)

    @pytest.mark.parametrize("failure_kind", ["503", "redirect"])
    @pytest.mark.asyncio
    @mock.patch("asyncio.sleep", new_callable=AsyncMock)
    async def test_flush_gives_up_within_caller_timeout(
        self, _mock_sleep, mock_appendable_writer, failure_kind
    ):
        """Verify a persistent failure ends in RetryError within the caller's timeout.

        The writer stays dropped for the next call, without a stale routing token.
        """
        writer, _, payload = await self._writer_with_unflushed_tail(
            mock_appendable_writer
        )
        failure = (
            exceptions.ServiceUnavailable("flush 503")
            if failure_kind == "503"
            else self._redirect("tok-flush")
        )
        self._fail_next_flush(
            mock_appendable_writer["mock_stream"], failure, "send", times=float("inf")
        )
        retry_policy = AsyncRetry(
            predicate=_is_write_retryable,
            initial=0.0,
            maximum=0.0,
            multiplier=1.0,
            timeout=0.05,
        )

        with pytest.raises(exceptions.RetryError):
            await writer.flush(retry_policy=retry_policy)

        assert writer._routing_token is None
        assert writer.write_obj_stream is None
        assert writer.is_stream_open
        assert writer.offset == len(payload)

    @pytest.mark.asyncio
    @mock.patch("asyncio.sleep", new_callable=AsyncMock)
    async def test_flush_redirect_reopens_with_routing_token(
        self, _mock_sleep, mock_appendable_writer
    ):
        """Verify a redirect during a flush reopens with the redirect's routing token."""
        writer, server_bytes, payload = await self._writer_with_unflushed_tail(
            mock_appendable_writer
        )
        self._fail_next_flush(
            mock_appendable_writer["mock_stream"], self._redirect("tok-flush"), "send"
        )

        assert await writer.flush() == len(payload)

        reopen_kwargs = mock_appendable_writer["mock_stream_cls"].call_args.kwargs
        assert reopen_kwargs["routing_token"] == "tok-flush"
        assert writer._routing_token is None
        assert bytes(server_bytes) == payload

    @pytest.mark.parametrize("close_method", ["close", "finalize"])
    @pytest.mark.asyncio
    async def test_writer_closed_during_flush_backoff_stays_closed(
        self, mock_appendable_writer, close_method
    ):
        """Verify a close() or finalize() while a flush waits to retry is kept."""
        writer, server_bytes, payload = await self._writer_with_unflushed_tail(
            mock_appendable_writer
        )
        self._fail_next_flush(
            mock_appendable_writer["mock_stream"],
            exceptions.ServiceUnavailable("flush 503"),
            "send",
        )

        async def close_during_backoff(_delay):
            await getattr(writer, close_method)()

        with mock.patch("asyncio.sleep", new=close_during_backoff):
            with pytest.raises(ValueError, match="closed while waiting to retry"):
                await writer.flush()

        assert not writer.is_stream_open
        assert bytes(server_bytes) == payload

    @pytest.mark.asyncio
    async def test_flush_failing_after_close_keeps_writer_closed(
        self, mock_appendable_writer
    ):
        """Verify a flush that fails after close() finished doesn't reopen."""
        writer, _, _ = await self._writer_with_unflushed_tail(mock_appendable_writer)
        mock_stream = mock_appendable_writer["mock_stream"]
        server_recv = mock_stream.recv.side_effect
        recv_started = asyncio.Event()
        fail_recv = asyncio.Event()

        async def blocked_recv():
            recv_started.set()
            await fail_recv.wait()
            raise exceptions.ServiceUnavailable("flush 503")

        mock_stream.recv.side_effect = blocked_recv
        flush_task = asyncio.create_task(writer.flush(retry_policy=self._fast_retry()))
        await recv_started.wait()
        mock_stream.recv.side_effect = server_recv
        await writer.close()
        assert not writer.is_stream_open

        fail_recv.set()
        with pytest.raises(ValueError, match="closed while waiting to retry"):
            await flush_task

        assert not writer.is_stream_open
        assert mock_stream.open.await_count == 1

    @pytest.mark.asyncio
    async def test_flush_reconnect_uses_the_remaining_caller_timeout(
        self, mock_appendable_writer
    ):
        """Verify the reconnect in a flush retry gets only the time left."""
        writer, server_bytes, payload = await self._writer_with_unflushed_tail(
            mock_appendable_writer
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        self._fail_next_flush(
            mock_stream, exceptions.ServiceUnavailable("flush 503"), "send"
        )
        failing_send = mock_stream.send.side_effect

        async def slow_send(request):
            if (
                request.flush or request.state_lookup
            ) and not request.checksummed_data.content:
                await asyncio.sleep(0.2)
            await failing_send(request)

        mock_stream.send.side_effect = slow_send
        original_open_stream = writer._open_stream
        reopen_timeouts = []

        async def recording_open_stream(*args, **kwargs):
            reopen_timeouts.append(kwargs["retry_policy"].timeout)
            await original_open_stream(*args, **kwargs)

        writer._open_stream = recording_open_stream
        retry_policy = AsyncRetry(
            predicate=_is_write_retryable,
            initial=0.0,
            maximum=0.0,
            multiplier=1.0,
            timeout=5.0,
        )

        assert await writer.flush(retry_policy=retry_policy) == len(payload)

        [reopen_timeout] = reopen_timeouts
        assert reopen_timeout <= 4.85
        assert bytes(server_bytes) == payload

    @pytest.mark.asyncio
    @mock.patch("asyncio.sleep", new_callable=AsyncMock)
    async def test_flush_raises_data_loss_when_tail_cannot_cover_reset(
        self, _mock_sleep, mock_appendable_writer
    ):
        """Verify DataLoss, without retrying, when the server lost untracked bytes."""
        writer, _, payload = await self._writer_with_unflushed_tail(
            mock_appendable_writer
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        # As if the tail cap had already dropped the unflushed bytes.
        writer._trim_tail(len(payload))
        self._fail_next_flush(
            mock_stream, exceptions.ServiceUnavailable("flush 503"), "send"
        )

        with pytest.raises(exceptions.DataLoss, match="Expected offset"):
            await writer.flush()

        assert mock_stream.open.await_count == 2
        assert not writer.is_stream_open

    @pytest.mark.asyncio
    async def test_finalize_retries_redirect_during_replay_with_caller_policy(
        self, mock_appendable_writer
    ):
        """Verify a redirect during the replay is retried with a public AsyncRetry."""
        from google.api_core.retry_async import AsyncRetry

        first = self._payload([(b"A", 4 * MIB), (b"a", MIB)])
        writer, mock_stream, server_bytes = await self._dropped_writer(
            mock_appendable_writer, first
        )
        redirect = exceptions.Aborted(
            "redirect",
            errors=[BidiWriteObjectRedirectedError(routing_token="replay-token")],
        )
        self._fail_next_data_send(mock_stream, redirect)
        # The default predicate (if_transient_error) doesn't retry Aborted.
        caller_policy = AsyncRetry(
            initial=0.0, maximum=0.0, multiplier=1.0, timeout=5.0
        )

        result = await writer.close(finalize_on_close=True, retry_policy=caller_policy)

        assert bytes(server_bytes) == first
        assert result.size == len(first)

    @pytest.mark.parametrize(
        "first, expected_opens",
        [
            # 4 MiB is confirmed by the flush, so nothing is left to replay.
            (b"A" * (4 * MIB), 1),
            # 1 MiB is unconfirmed, so close() reconnects and replays it.
            (b"A" * (4 * MIB) + b"a" * MIB, 2),
        ],
        ids=["empty-tail", "pending-tail"],
    )
    @pytest.mark.asyncio
    async def test_close_after_failed_append_reconnects_only_to_replay(
        self, mock_appendable_writer, first, expected_opens
    ):
        """Verify close() without finalize doesn't reopen a stream it has no use for."""
        writer, mock_stream, server_bytes = await self._dropped_writer(
            mock_appendable_writer, first
        )

        result = await writer.close(retry_policy=self._fast_retry())

        assert mock_stream.open.await_count == expected_opens
        assert not writer.is_stream_open
        assert bytes(server_bytes) == first
        assert result == 4 * MIB

    @pytest.mark.parametrize(
        "method, span_name",
        [
            ("state_lookup", "stateLookup"),
            ("simple_flush", "simpleFlush"),
            ("flush", "flush"),
        ],
    )
    @pytest.mark.asyncio
    async def test_reconnect_after_failed_append_runs_inside_the_call_span(
        self, mock_appendable_writer, method, span_name
    ):
        """Verify the replay after a reconnect is a child span of the public call."""
        first = self._payload([(b"A", 4 * MIB), (b"a", MIB)])
        writer, _, _ = await self._dropped_writer(mock_appendable_writer, first)
        spans = []
        depth = [0]

        @contextlib.asynccontextmanager
        async def recording_span(name, attributes=None):
            spans.append((name.rsplit(".", 1)[-1], depth[0]))
            depth[0] += 1
            try:
                yield
            finally:
                depth[0] -= 1

        writer._trace_span = recording_span

        await getattr(writer, method)()

        assert spans[0] == (span_name, 0)
        assert ("append", 1) in spans
        assert all(span_depth >= 1 for _, span_depth in spans[1:])

    @pytest.mark.asyncio
    async def test_close_passes_remaining_retry_policy_to_replay(
        self, mock_appendable_writer
    ):
        """Verify the close() replay keeps the caller's deadline and on_error."""
        from google.api_core.retry_async import AsyncRetry

        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        self._attach_in_memory_server(
            mock_stream, 100 * MIB, exceptions.ServiceUnavailable("unused")
        )
        await writer.open()
        await writer.append(b"c" * (7 * MIB))

        server_close = mock_stream.close.side_effect
        close_attempts = []

        async def fail_first_close():
            close_attempts.append(None)
            if len(close_attempts) == 1:
                mock_stream.is_stream_open = False
                raise exceptions.ServiceUnavailable("stream reset")
            await server_close()

        mock_stream.close.side_effect = fail_first_close
        replay_policies = []
        original_append = writer.append

        async def recording_append(data, retry_policy=None, **kwargs):
            replay_policies.append(retry_policy)
            await original_append(data, retry_policy=retry_policy, **kwargs)

        writer.append = recording_append
        errors = []

        def on_error(exc):
            errors.append(exc)

        caller_policy = AsyncRetry(
            predicate=_is_write_retryable,
            initial=0.0,
            maximum=0.0,
            multiplier=1.0,
            timeout=5.0,
            on_error=on_error,
        )

        await writer.close(retry_policy=caller_policy)

        [replay_policy] = replay_policies
        assert 0 < replay_policy.timeout <= 5.0
        # The replay retries what the rest of close() retries, and still
        # reports errors to the caller's on_error.
        assert replay_policy._predicate is _is_write_retryable
        assert len(errors) == 1
        replay_error = exceptions.ServiceUnavailable("replay retry")
        replay_policy._on_error(replay_error)
        assert errors[-1] is replay_error

    def test_remaining_retry_policy_retries_redirects(self, mock_appendable_writer):
        """Verify the remaining policy uses the writer predicate and the deadline."""
        from google.api_core.retry_async import AsyncRetry

        writer = self._make_one(mock_appendable_writer["mock_client"])
        # The public default predicate doesn't retry redirects (Aborted).
        caller_policy = AsyncRetry(timeout=5.0)

        without_deadline = writer._remaining_retry_policy(caller_policy, None)
        with_deadline = writer._remaining_retry_policy(
            caller_policy, time.monotonic() + 3.0
        )
        default_policy = writer._remaining_retry_policy(None, None)

        for policy in (without_deadline, with_deadline, default_policy):
            assert policy._predicate is _is_write_retryable
        assert 0 < with_deadline.timeout <= 3.0

    @pytest.mark.asyncio
    async def test_cancelled_close_leaves_writer_closed(self, mock_appendable_writer):
        """Verify a cancelled close() marks the writer closed so it can reopen."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        await writer.open()
        mock_stream.is_stream_open = True
        # A cancelled gRPC call raises CancelledError on every later operation.
        mock_stream.close.side_effect = asyncio.CancelledError()

        with pytest.raises(asyncio.CancelledError):
            await writer.close()

        assert not writer.is_stream_open
        assert writer.write_obj_stream is None
        with pytest.raises(ValueError, match="Stream is not open"):
            await writer.close()
        mock_stream.close.side_effect = None
        await writer.open()
        assert writer.is_stream_open

    @pytest.mark.asyncio
    async def test_cancelled_finalize_leaves_writer_closed(
        self, mock_appendable_writer
    ):
        """Verify a cancelled close(finalize_on_close=True) marks the writer closed."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        await writer.open()
        mock_stream.is_stream_open = True
        # Cancelled while waiting for the finalize response, and the cancelled
        # gRPC call raises CancelledError on the cleanup close too.
        mock_stream.recv.side_effect = asyncio.CancelledError()
        mock_stream.close.side_effect = asyncio.CancelledError()

        with pytest.raises(asyncio.CancelledError):
            await writer.close(finalize_on_close=True)

        assert not writer.is_stream_open
        assert writer.offset is None
        assert writer.write_obj_stream is None
        mock_stream.recv.side_effect = None
        mock_stream.close.side_effect = None
        await writer.open()
        assert writer.is_stream_open

    @pytest.mark.asyncio
    async def test_close_after_cancelled_append_leaves_writer_closed(
        self, mock_appendable_writer
    ):
        """Verify close() after a cancelled append() marks the writer closed."""
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        await writer.open()
        mock_stream.is_stream_open = True
        mock_stream.send.side_effect = asyncio.CancelledError()
        mock_stream.close.side_effect = asyncio.CancelledError()

        with pytest.raises(asyncio.CancelledError):
            await writer.append(b"cancelled-append")
        # The cancelled append dropped the stream and left nothing to replay,
        # so close() marks the writer closed without touching the stream.
        await writer.close()

        assert not writer.is_stream_open
        assert writer.write_obj_stream is None
        mock_stream.close.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_append_from_file_multi_block_retry_preserves_data(
        self, mock_appendable_writer
    ):
        """Verify append_from_file preserves all blocks across a mid-transfer retry."""
        from google.api_core.retry_async import AsyncRetry

        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": _MAX_CHUNK_SIZE_BYTES},
        )
        server_bytes, _ = self._attach_in_memory_server(
            mock_appendable_writer["mock_stream"],
            _MAX_CHUNK_SIZE_BYTES,
            exceptions.ServiceUnavailable("transient 503 on block 2"),
        )
        await writer.open()

        full_file_bytes = (
            b"X" * _MAX_CHUNK_SIZE_BYTES + b"Y" * _MAX_CHUNK_SIZE_BYTES + b"Z" * 1024
        )
        with mock.patch(
            "google.cloud.storage.asyncio.async_appendable_object_writer.AsyncRetry",
            side_effect=lambda **kwargs: AsyncRetry(
                predicate=kwargs["predicate"],
                on_error=kwargs.get("on_error"),
                initial=0.0,
                maximum=0.0,
                multiplier=1.0,
            ),
        ):
            await writer.append_from_file(
                io.BytesIO(full_file_bytes), block_size=_MAX_CHUNK_SIZE_BYTES
            )

        assert bytes(server_bytes) == full_file_bytes
        assert writer.offset == len(full_file_bytes)

    @pytest.mark.asyncio
    async def test_append_unimplemented_string_raises(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        with pytest.raises(NotImplementedError):
            await writer.append_from_string("test")

    # -------------------------------------------------------------------------
    # Flush, Close, Finalize
    # -------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_flush_resets_counters(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]
        writer.bytes_appended_since_last_flush = 100

        mock_appendable_writer[
            "mock_stream"
        ].recv.return_value = storage_type.BidiWriteObjectResponse(persisted_size=200)

        await writer.flush()

        assert writer.bytes_appended_since_last_flush == 0
        assert writer.persisted_size == 200

    @pytest.mark.asyncio
    async def test_simple_flush(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]
        writer.bytes_appended_since_last_flush = 50

        await writer.simple_flush()

        mock_appendable_writer["mock_stream"].send.assert_awaited_with(
            storage_type.BidiWriteObjectRequest(flush=True)
        )
        assert writer.bytes_appended_since_last_flush == 0

    @pytest.mark.asyncio
    async def test_close_without_finalize(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]
        writer.persisted_size = 50

        size = await writer.close()

        mock_appendable_writer["mock_stream"].close.assert_awaited()
        assert not writer._is_stream_open
        assert size == 50

    @pytest.mark.asyncio
    async def test_finalize_lifecycle(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        resource = storage_type.Object(size=999)
        mock_appendable_writer[
            "mock_stream"
        ].recv.return_value = storage_type.BidiWriteObjectResponse(resource=resource)

        res = await writer.finalize()

        assert res == resource
        assert writer.persisted_size == 999
        mock_appendable_writer["mock_stream"].send.assert_awaited_with(
            storage_type.BidiWriteObjectRequest(finish_write=True)
        )
        mock_appendable_writer["mock_stream"].close.assert_awaited()
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_close_with_finalize_on_close(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.finalize = AsyncMock()

        await writer.close(finalize_on_close=True)
        writer.finalize.assert_awaited_once()

    # -------------------------------------------------------------------------
    # Helper Tests
    # -------------------------------------------------------------------------

    @pytest.mark.asyncio
    async def test_append_from_file(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.append = AsyncMock()

        fp = io.BytesIO(b"a" * 12)
        await writer.append_from_file(fp, block_size=4)

        assert writer.append.await_count == 3

    @pytest.mark.asyncio
    async def test_methods_require_open_stream_raises(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        methods = [
            writer.append(b"data"),
            writer.flush(),
            writer.simple_flush(),
            writer.close(),
            writer.finalize(),
            writer.state_lookup(),
        ]
        for coro in methods:
            with pytest.raises(ValueError, match="Stream is not open"):
                await coro

    @pytest.mark.asyncio
    async def test_finalize_with_checksum(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        resource = storage_type.Object(size=999)
        mock_appendable_writer[
            "mock_stream"
        ].recv.return_value = storage_type.BidiWriteObjectResponse(resource=resource)

        checksum = 12345678
        res = await writer.finalize(full_object_checksum=checksum)

        assert res == resource
        assert writer.persisted_size == 999
        mock_appendable_writer["mock_stream"].send.assert_awaited_with(
            storage_type.BidiWriteObjectRequest(
                finish_write=True,
                object_checksums=storage_type.ObjectChecksums(crc32c=checksum),
            )
        )
        mock_appendable_writer["mock_stream"].close.assert_awaited()
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_close_with_checksum_and_finalize(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.finalize = AsyncMock()

        checksum = 12345678
        await writer.close(finalize_on_close=True, full_object_checksum=checksum)
        writer.finalize.assert_awaited_once_with(
            full_object_checksum=checksum, retry_policy=None
        )

    @pytest.mark.asyncio
    async def test_close_with_checksum_without_finalize_raises(
        self, mock_appendable_writer
    ):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True

        checksum = 12345678
        with pytest.raises(
            ValueError,
            match="full_object_checksum can only be provided when finalize_on_close is True",
        ):
            await writer.close(finalize_on_close=False, full_object_checksum=checksum)

    @pytest.mark.asyncio
    async def test_finalize_invalid_checksum_type(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        with pytest.raises(TypeError, match="full_object_checksum must be an integer"):
            await writer.finalize(full_object_checksum="not-an-int")

        with pytest.raises(TypeError, match="full_object_checksum must be an integer"):
            await writer.finalize(full_object_checksum=True)

    @pytest.mark.asyncio
    async def test_finalize_invalid_checksum_range(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        # negative
        with pytest.raises(
            ValueError, match="full_object_checksum must be a 32-bit unsigned integer"
        ):
            await writer.finalize(full_object_checksum=-1)

        # overflow
        with pytest.raises(
            ValueError, match="full_object_checksum must be a 32-bit unsigned integer"
        ):
            await writer.finalize(full_object_checksum=0x100000000)

    @pytest.mark.asyncio
    async def test_finalize_mismatch_closes_stream(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        # Mock recv to raise an exception (like server rejecting checksum mismatch)
        from google.api_core.exceptions import InvalidArgument

        mock_appendable_writer["mock_stream"].recv.side_effect = InvalidArgument(
            "checksum mismatch"
        )

        with pytest.raises(InvalidArgument):
            await writer.finalize(full_object_checksum=12345)

        # Assert stream was closed and local state reset despite exception
        mock_appendable_writer["mock_stream"].close.assert_awaited()
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_finalize_retry_on_transient_error(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        resource = storage_type.Object(size=999)
        mock_appendable_writer["mock_stream"].recv.side_effect = [
            exceptions.InternalServerError("500 Transient Error"),
            storage_type.BidiWriteObjectResponse(resource=resource),
        ]

        res = await writer.finalize()

        assert res == resource
        assert writer.persisted_size == 999
        assert mock_appendable_writer["mock_stream"].send.await_count == 2
        assert mock_appendable_writer["mock_stream"].recv.await_count == 2
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_finalize_custom_retry_policy(self, mock_appendable_writer):
        from google.api_core.retry_async import AsyncRetry

        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        custom_policy = AsyncRetry(
            predicate=lambda exc: isinstance(exc, exceptions.InternalServerError)
        )
        resource = storage_type.Object(size=999)
        mock_appendable_writer[
            "mock_stream"
        ].recv.return_value = storage_type.BidiWriteObjectResponse(resource=resource)

        res = await writer.finalize(retry_policy=custom_policy)

        assert res == resource
        assert writer.persisted_size == 999
        assert mock_appendable_writer["mock_stream"].send.await_count == 1
        assert mock_appendable_writer["mock_stream"].recv.await_count == 1
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_close_with_finalize_and_custom_retry_policy(
        self, mock_appendable_writer
    ):
        from google.api_core.retry_async import AsyncRetry

        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        custom_policy = AsyncRetry(
            predicate=lambda exc: isinstance(exc, exceptions.InternalServerError)
        )
        resource = storage_type.Object(size=999)
        mock_appendable_writer[
            "mock_stream"
        ].recv.return_value = storage_type.BidiWriteObjectResponse(resource=resource)

        res = await writer.close(finalize_on_close=True, retry_policy=custom_policy)

        assert res == resource
        assert writer.persisted_size == 999
        assert mock_appendable_writer["mock_stream"].send.await_count == 1
        assert mock_appendable_writer["mock_stream"].recv.await_count == 1
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_close_retry_on_transient_error(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        resource = storage_type.Object(size=999)
        mock_appendable_writer["mock_stream"].recv.side_effect = [
            exceptions.InternalServerError("500 Transient Error"),
            storage_type.BidiWriteObjectResponse(resource=resource),
        ]

        res = await writer.close(finalize_on_close=True)

        assert res == resource
        assert writer.persisted_size == 999
        assert mock_appendable_writer["mock_stream"].send.await_count == 2
        assert mock_appendable_writer["mock_stream"].recv.await_count == 2
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_finalize_retry_on_redirect_error(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        redirect = BidiWriteObjectRedirectedError(
            routing_token="rt1",
            write_handle=storage_type.BidiWriteHandle(handle=b"h1"),
        )
        exc = exceptions.Aborted("aborted", errors=[redirect])

        resource = storage_type.Object(size=999)
        mock_appendable_writer["mock_stream"].recv.side_effect = [
            exc,
            storage_type.BidiWriteObjectResponse(resource=resource),
        ]

        seen_tokens = []
        writer._open_stream = mock.AsyncMock(
            side_effect=lambda *a, **kw: seen_tokens.append(writer._routing_token)
        )

        res = await writer.finalize()

        assert res == resource
        assert writer.persisted_size == 999
        assert mock_appendable_writer["mock_stream"].send.await_count == 2
        assert mock_appendable_writer["mock_stream"].recv.await_count == 2
        assert seen_tokens == ["rt1"]
        assert writer._routing_token is None
        assert writer.write_handle.handle == b"h1"
        writer._open_stream.assert_awaited_once()
        assert not writer._is_stream_open

    @pytest.mark.asyncio
    async def test_close_retry_on_redirect_error(self, mock_appendable_writer):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        writer._is_stream_open = True
        writer.write_obj_stream = mock_appendable_writer["mock_stream"]

        redirect = BidiWriteObjectRedirectedError(
            routing_token="rt2",
            write_handle=storage_type.BidiWriteHandle(handle=b"h2"),
        )
        exc = exceptions.Aborted("aborted", errors=[redirect])

        mock_appendable_writer["mock_stream"].close.side_effect = [
            exc,
            None,
        ]

        seen_tokens = []
        writer._open_stream = mock.AsyncMock(
            side_effect=lambda *a, **kw: seen_tokens.append(writer._routing_token)
        )
        writer.persisted_size = 999

        res = await writer.close()

        assert res == 999
        assert mock_appendable_writer["mock_stream"].close.await_count == 2
        assert seen_tokens == ["rt2"]
        assert writer._routing_token is None
        assert writer.write_handle.handle == b"h2"
        writer._open_stream.assert_awaited_once()
        assert not writer._is_stream_open

    _OPEN_METADATA = [("x-open", "1")]
    _DROP = exceptions.ServiceUnavailable("drop")

    @staticmethod
    def _with_routing_token(token: str):
        return [("x-open", "1"), ("x-goog-request-params", f"routing_token={token}")]

    @staticmethod
    def _redirect(token: str) -> exceptions.Aborted:
        err = BidiWriteObjectRedirectedError(routing_token=token)
        return exceptions.Aborted("redirect", errors=[err])

    @staticmethod
    def _open_metadata_calls(stream):
        return [call.kwargs["metadata"] for call in stream.open.call_args_list]

    @pytest.mark.asyncio
    @mock.patch("asyncio.sleep", new_callable=AsyncMock)
    async def test_append_reconnect_preserves_open_metadata_and_clears_routing_token(
        self, _mock_sleep, mock_appendable_writer
    ):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        mock_stream_cls = mock_appendable_writer["mock_stream_cls"]
        open_metadata = list(self._OPEN_METADATA)
        await writer.open(metadata=open_metadata)
        open_metadata.append(("x-mutated", "bad"))
        mock_stream.open.side_effect = [self._DROP, None, None]
        mock_stream.send.side_effect = [self._redirect("tok-1"), self._DROP, None]

        await writer.append(b"hello", retry_policy=_FAST_WRITE_RETRY)

        tok_metadata = self._with_routing_token("tok-1")
        assert self._open_metadata_calls(mock_stream) == [
            self._OPEN_METADATA,
            tok_metadata,
            tok_metadata,
            self._OPEN_METADATA,
        ]
        routing_tokens = [
            call.kwargs["routing_token"] for call in mock_stream_cls.call_args_list
        ]
        assert routing_tokens == [None, "tok-1", "tok-1", None]
        assert writer._routing_token is None

    @pytest.mark.parametrize(
        "followup_metadata",
        [
            pytest.param(None, id="none"),
            pytest.param([], id="empty-list"),
        ],
    )
    @pytest.mark.asyncio
    async def test_append_per_call_metadata_not_persisted(
        self, followup_metadata, mock_appendable_writer
    ):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        await writer.open(metadata=self._OPEN_METADATA)
        mock_stream.send.side_effect = [
            self._DROP,
            None,
            self._DROP,
            None,
        ]

        await writer.append(
            b"aa", retry_policy=_FAST_WRITE_RETRY, metadata=[("x-call", "2")]
        )
        mock_stream.persisted_size = 2
        await writer.append(
            b"bb", retry_policy=_FAST_WRITE_RETRY, metadata=followup_metadata
        )

        assert self._open_metadata_calls(mock_stream) == [
            self._OPEN_METADATA,
            [*self._OPEN_METADATA, ("x-call", "2")],
            self._OPEN_METADATA,
        ]
        assert writer._metadata == self._OPEN_METADATA

    @pytest.mark.parametrize(
        "method_name,stream_attr,final_response",
        [
            pytest.param("close", "close", None, id="close"),
            pytest.param(
                "finalize",
                "recv",
                storage_type.BidiWriteObjectResponse(),
                id="finalize",
            ),
        ],
    )
    @pytest.mark.asyncio
    async def test_close_and_finalize_reconnect_preserve_open_metadata(
        self, method_name, stream_attr, final_response, mock_appendable_writer
    ):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        await writer.open(metadata=self._OPEN_METADATA)
        getattr(mock_stream, stream_attr).side_effect = [
            self._redirect("tok-end"),
            self._DROP,
            final_response,
        ]

        await getattr(writer, method_name)(retry_policy=_FAST_WRITE_RETRY)

        assert self._open_metadata_calls(mock_stream) == [
            self._OPEN_METADATA,
            self._with_routing_token("tok-end"),
            self._OPEN_METADATA,
        ]
        assert writer._metadata is None
        assert writer._routing_token is None

    @pytest.mark.parametrize(
        "method_name,stream_attr",
        [
            pytest.param("close", "close", id="close"),
            pytest.param("finalize", "recv", id="finalize"),
        ],
    )
    @pytest.mark.asyncio
    @mock.patch("asyncio.sleep", side_effect=RuntimeError("sleep-abort"))
    async def test_close_and_finalize_clear_state_on_redirect_abort(
        self, _mock_sleep, method_name, stream_attr, mock_appendable_writer
    ):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        await writer.open(metadata=self._OPEN_METADATA)
        getattr(mock_stream, stream_attr).side_effect = self._redirect("tok-end")

        with pytest.raises(RuntimeError, match="sleep-abort"):
            await getattr(writer, method_name)(retry_policy=_FAST_WRITE_RETRY)

        assert writer._metadata is None
        assert writer._routing_token is None

    @pytest.mark.asyncio
    async def test_open_error_does_not_leak_metadata_or_routing_token(
        self, mock_appendable_writer
    ):
        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        mock_stream_cls = mock_appendable_writer["mock_stream_cls"]
        mock_stream.open.side_effect = [
            self._redirect("tok-fail"),
            exceptions.PermissionDenied("denied"),
            None,
        ]

        with pytest.raises(exceptions.PermissionDenied):
            await writer.open(retry_policy=_FAST_WRITE_RETRY, metadata=[("x-bad", "1")])

        assert writer._metadata is None
        assert writer._routing_token is None

        await writer.open(retry_policy=_FAST_WRITE_RETRY)

        assert self._open_metadata_calls(mock_stream)[-1] is None
        assert mock_stream_cls.call_args.kwargs["routing_token"] is None

    @pytest.mark.parametrize("finalize_on_close", [False, True])
    @pytest.mark.asyncio
    async def test_close_reconnect_offset_mismatch_raises_data_loss_without_retry(
        self, mock_appendable_writer, finalize_on_close
    ):
        """Verify close() and finalize() fail fast when a reconnect lost bytes."""
        from google.api_core.retry_async import AsyncRetry

        writer = self._make_one(mock_appendable_writer["mock_client"])
        mock_stream = mock_appendable_writer["mock_stream"]
        writer._is_stream_open = True
        writer.write_obj_stream = mock_stream
        mock_stream.is_stream_open = True
        writer.offset = 18 * MIB

        transient = exceptions.ServiceUnavailable("stream reset")
        if finalize_on_close:
            mock_stream.recv.side_effect = transient
        else:
            mock_stream.close.side_effect = transient

        async def reopen_with_lost_tail(*args, **kwargs):
            writer._is_stream_open = True
            writer.persisted_size = 16 * MIB
            writer.offset = 16 * MIB

        writer._open_stream = mock.AsyncMock(side_effect=reopen_with_lost_tail)
        fast_retry = AsyncRetry(
            predicate=_is_write_retryable, initial=0.0, maximum=0.0, multiplier=1.0
        )

        with pytest.raises(
            exceptions.DataLoss,
            match=f"Expected offset {18 * MIB}, got {16 * MIB}",
        ):
            await writer.close(
                finalize_on_close=finalize_on_close, retry_policy=fast_retry
            )

        writer._open_stream.assert_awaited_once()
        assert not writer._is_stream_open
        # The stream reopened by the retry is closed again, not leaked.
        assert mock_stream.close.await_count == (1 if finalize_on_close else 2)

    @pytest.mark.parametrize("next_call", ["flush", "append", "append-replay-fails"])
    @pytest.mark.asyncio
    async def test_reconnect_after_failed_append_keeps_open_metadata(
        self, mock_appendable_writer, next_call
    ):
        """Verify the reconnect after a failed append() resends open-time metadata.

        A reconnect inside append() also sends that call's metadata, including
        a second reconnect when resending the lost tail fails.
        """
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        server_bytes, _ = self._attach_in_memory_server(
            mock_stream, MIB, exceptions.BadRequest("append fails")
        )
        await writer.open(metadata=list(self._OPEN_METADATA))
        await writer.append(b"A" * MIB, retry_policy=self._fast_retry())
        with pytest.raises(exceptions.BadRequest):
            await writer.append(b"B" * MIB, retry_policy=self._fast_retry())

        if next_call == "flush":
            await writer.flush()
            reopen_metadata = self._OPEN_METADATA
            expected = b"A" * MIB
        else:
            if next_call == "append-replay-fails":
                self._fail_next_data_send(
                    mock_stream, exceptions.ServiceUnavailable("replay reset")
                )
            await writer.append(
                b"C" * MIB,
                retry_policy=self._fast_retry(),
                metadata=[("x-call", "2")],
            )
            await writer.flush()
            reopen_metadata = [*self._OPEN_METADATA, ("x-call", "2")]
            expected = b"A" * MIB + b"C" * MIB

        reopens = 2 if next_call == "append-replay-fails" else 1
        assert self._open_metadata_calls(mock_stream) == [
            self._OPEN_METADATA,
            *[reopen_metadata] * reopens,
        ]
        assert writer._metadata == self._OPEN_METADATA
        assert bytes(server_bytes) == expected

    @pytest.mark.asyncio
    async def test_close_after_failed_append_without_tail_clears_open_state(
        self, mock_appendable_writer
    ):
        """Verify close() that skips the reconnect still clears open-time state."""
        writer = self._make_one(
            mock_appendable_writer["mock_client"],
            writer_options={"FLUSH_INTERVAL_BYTES": 4 * MIB},
        )
        mock_stream = mock_appendable_writer["mock_stream"]
        self._attach_in_memory_server(
            mock_stream, 4 * MIB, exceptions.BadRequest("append fails")
        )
        await writer.open(metadata=list(self._OPEN_METADATA))
        await writer.append(b"A" * 4 * MIB, retry_policy=self._fast_retry())
        with pytest.raises(exceptions.BadRequest):
            await writer.append(b"B" * MIB, retry_policy=self._fast_retry())
        assert not writer._tail

        await writer.close()

        assert mock_stream.open.await_count == 1
        assert not writer.is_stream_open
        assert writer._metadata is None

    @pytest.mark.asyncio
    async def test_append_reconnect_shares_the_call_timeout(
        self, mock_appendable_writer
    ):
        """Verify the reopen, replay and resend in one append() share its timeout."""
        from google.cloud.storage.asyncio.retry.bidi_stream_retry_manager import (
            _BidiStreamRetryManager,
        )

        first = self._payload([(b"A", 4 * MIB), (b"a", MIB)])
        writer, _, server_bytes = await self._dropped_writer(
            mock_appendable_writer, first
        )
        original_open_stream = writer._open_stream
        reopen_timeouts = []

        async def slow_open_stream(*args, **kwargs):
            reopen_timeouts.append(kwargs["retry_policy"].timeout)
            await asyncio.sleep(0.2)
            await original_open_stream(*args, **kwargs)

        writer._open_stream = slow_open_stream
        original_execute = _BidiStreamRetryManager.execute
        execute_timeouts = []

        async def recording_execute(manager, state, retry_policy):
            execute_timeouts.append(retry_policy.timeout)
            return await original_execute(manager, state, retry_policy)

        caller_policy = AsyncRetry(
            predicate=_is_write_retryable,
            initial=0.0,
            maximum=0.0,
            multiplier=1.0,
            timeout=5.0,
        )
        with mock.patch.object(_BidiStreamRetryManager, "execute", recording_execute):
            await writer.append(b"C" * MIB, retry_policy=caller_policy)

        [reopen_timeout] = reopen_timeouts
        assert reopen_timeout < 5.0
        # One for the replay, one for the new bytes, both after the slow reopen.
        assert len(execute_timeouts) == 2
        assert all(timeout <= 4.85 for timeout in execute_timeouts)
        assert bytes(server_bytes) == first + b"C" * MIB
