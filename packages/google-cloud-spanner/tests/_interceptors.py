# Copyright 2026 Google LLC All rights reserved.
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

"""Test-only gRPC client interceptors and channel attachment helpers.

Used by mock server and system tests to inspect request headers, count RPCs,
or inject aborts on Spanner client channels.
"""

import threading
from collections import defaultdict
from collections.abc import Iterable
from typing import Any

import grpc
from google.api_core.exceptions import Aborted
from grpc_interceptor import ClientInterceptor

from google.cloud.spanner_v1.request_id_header import (
    REQ_ID_HEADER_KEY as X_GOOG_REQUEST_ID,
)
from google.cloud.spanner_v1.request_id_header import parse_request_id
from google.cloud.spanner_v1.services.spanner.client import SpannerClient
from google.cloud.spanner_v1.services.spanner.transports.grpc import (
    SpannerGrpcTransport,
)

# All four gRPC client interceptor base classes (unary-unary, unary-stream,
# stream-unary, stream-stream). Python 3.10+ supports `|` union types in
# runtime isinstance() checks (PEP 604), so each alias serves for both static
# type hints and upfront validation.
SyncClientInterceptor = (
    grpc.UnaryUnaryClientInterceptor
    | grpc.UnaryStreamClientInterceptor
    | grpc.StreamUnaryClientInterceptor
    | grpc.StreamStreamClientInterceptor
)

AsyncClientInterceptor = (
    grpc.aio.UnaryUnaryClientInterceptor
    | grpc.aio.UnaryStreamClientInterceptor
    | grpc.aio.StreamUnaryClientInterceptor
    | grpc.aio.StreamStreamClientInterceptor
)


def _normalize_method_name(method: str | bytes) -> str:
    """Decode gRPC method names from bytes to str when needed."""
    if isinstance(method, bytes):
        return method.decode("utf-8")
    return method


def _extract_request_id_from_metadata(method: str | bytes, metadata: Any) -> str:
    """Extract and validate a single x-goog-spanner-request-id metadata header."""
    x_goog_request_id = None
    for key, value in metadata or ():
        decoded_key = key.decode("utf-8") if isinstance(key, bytes) else key
        if decoded_key == X_GOOG_REQUEST_ID:
            # Scan all entries instead of breaking on the first match so
            # accidental duplicate headers (for example during retries) fail
            # loudly instead of being silently ignored.
            if x_goog_request_id is not None:
                normalized_method = _normalize_method_name(method)
                raise ValueError(
                    f"Duplicate {X_GOOG_REQUEST_ID} header in {normalized_method}"
                )
            x_goog_request_id = (
                value.decode("utf-8") if isinstance(value, bytes) else value
            )

    if not x_goog_request_id:
        normalized_method = _normalize_method_name(method)
        raise ValueError(f"Missing {X_GOOG_REQUEST_ID} header in {normalized_method}")

    return x_goog_request_id


def _extract_request_id(client_call_details: Any) -> str:
    """Extract the x-goog-spanner-request-id header from client call details."""
    return _extract_request_id_from_metadata(
        client_call_details.method, client_call_details.metadata
    )


def attach_sync_interceptors(
    database: Any, interceptors: Iterable[SyncClientInterceptor]
) -> None:
    """Wrap a sync Database's gRPC channel with the provided interceptors.

    Must be called during test setup before binding session pools or issuing
    concurrent RPCs. On standard Cloud Spanner connections (non-emulator and
    non-omni), Database.spanner_api already attaches MetricsInterceptor
    automatically, so callers should only pass MetricsInterceptor for emulator,
    mock server, or omni transports to avoid recording duplicate metrics.
    """
    interceptor_tuple = tuple(interceptors)
    if not interceptor_tuple:
        return
    for interceptor in interceptor_tuple:
        if not isinstance(interceptor, SyncClientInterceptor):
            raise TypeError(
                f"Unsupported sync interceptor: {type(interceptor).__name__}"
            )
    # Reuse the channel built by Database.spanner_api so emulator, omni, and
    # mTLS/credential configuration stays in one place rather than being
    # duplicated here.
    base_api = database.spanner_api
    base_transport = base_api.transport
    intercepted_channel = grpc.intercept_channel(
        base_transport.grpc_channel, *interceptor_tuple
    )
    client = database._instance._client
    # SpannerClient raises ValueError if client_options carries credentials_file,
    # api_key, or scopes when a custom transport is passed, and only forwards
    # client_info when it creates the transport itself. Forward host and
    # client_info through SpannerGrpcTransport instead.
    transport_kwargs = {
        "channel": intercepted_channel,
        "host": base_transport.host,
    }
    if client._client_info is not None:
        transport_kwargs["client_info"] = client._client_info
    transport = SpannerGrpcTransport(**transport_kwargs)
    database._spanner_api = SpannerClient(transport=transport)


def attach_async_interceptors(
    database: Any, interceptors: Iterable[AsyncClientInterceptor]
) -> None:
    """Attach async interceptors to an async Database's channel.

    Must be called during test setup before binding session pools or issuing
    concurrent RPCs. Unlike grpc.intercept_channel for sync channels, grpc.aio
    has no channel-wrapping helper: passing interceptors through Channel.__init__
    runs an if/elif chain that registers each interceptor only for its first
    matching base class (such as UnaryUnaryClientInterceptor), causing streaming
    RPCs on multi-interface interceptors like XGoogRequestIDHeaderAsyncInterceptor
    to skip interception. Appending directly to every matching _*_interceptors
    list ensures all implemented RPC types are intercepted.
    """
    interceptor_tuple = tuple(interceptors)
    if not interceptor_tuple:
        return
    for interceptor in interceptor_tuple:
        if not isinstance(interceptor, AsyncClientInterceptor):
            raise TypeError(
                f"Unsupported async interceptor: {type(interceptor).__name__}"
            )
    channel = database.spanner_api.transport.grpc_channel
    interface_lists = (
        (grpc.aio.UnaryUnaryClientInterceptor, channel._unary_unary_interceptors),
        (grpc.aio.UnaryStreamClientInterceptor, channel._unary_stream_interceptors),
        (grpc.aio.StreamUnaryClientInterceptor, channel._stream_unary_interceptors),
        (grpc.aio.StreamStreamClientInterceptor, channel._stream_stream_interceptors),
    )
    for interceptor in interceptor_tuple:
        for interface, target_list in interface_lists:
            if isinstance(interceptor, interface):
                target_list.append(interceptor)


class MethodCountInterceptor(ClientInterceptor):
    """Test interceptor that counts the number of times a method is called."""

    def __init__(self) -> None:
        self._counts: defaultdict[str, int] = defaultdict(int)
        self._lock = threading.Lock()

    @property
    def counts(self) -> dict[str, int]:
        """Return a thread-safe snapshot of recorded RPC method counts."""
        with self._lock:
            return dict(self._counts)

    def intercept(
        self, method: Any, request_or_iterator: Any, call_details: Any
    ) -> Any:
        """Count number of times a method is being called."""
        normalized_method = _normalize_method_name(call_details.method)
        with self._lock:
            self._counts[normalized_method] += 1
        return method(request_or_iterator, call_details)

    def reset(self) -> None:
        with self._lock:
            self._counts.clear()


class MethodAbortInterceptor(ClientInterceptor):
    """Test interceptor that throws Aborted exception for a specific method."""

    def __init__(self) -> None:
        self._method_to_abort: str | None = None
        self._count = 0
        self._max_raise_count = 1
        self._connection: Any = None
        self._lock = threading.Lock()

    def intercept(
        self, method: Any, request_or_iterator: Any, call_details: Any
    ) -> Any:
        should_abort = False
        transaction_to_rollback = None
        with self._lock:
            if (
                self._method_to_abort is not None
                and self._count < self._max_raise_count
                and _normalize_method_name(call_details.method) == self._method_to_abort
            ):
                self._count += 1
                should_abort = True
                if self._connection is not None:
                    transaction_to_rollback = self._connection._transaction
        if should_abort:
            # Roll back outside self._lock because rollback() issues a Rollback RPC
            # through this interceptor.
            if transaction_to_rollback is not None:
                transaction_to_rollback.rollback()
            raise Aborted("Thrown from ClientInterceptor for testing")
        return method(request_or_iterator, call_details)

    def set_method_to_abort(
        self,
        method_to_abort: str | bytes | None,
        connection: Any = None,
        max_raise_count: int = 1,
    ) -> None:
        normalized_method = (
            _normalize_method_name(method_to_abort)
            if method_to_abort is not None
            else None
        )
        with self._lock:
            self._method_to_abort = normalized_method
            self._count = 0
            self._max_raise_count = max_raise_count
            self._connection = connection

    def reset(self) -> None:
        """Reset the interceptor to the original state."""
        with self._lock:
            self._method_to_abort = None
            self._count = 0
            self._max_raise_count = 1
            self._connection = None


class _BaseXGoogRequestIDHeaderInterceptor:
    """Shared state and recording helpers for request-ID test interceptors."""

    def __init__(self) -> None:
        self._unary_request_segments: list[tuple[str, Any]] = []
        self._stream_request_segments: list[tuple[str, Any]] = []
        self._lock = threading.Lock()

    def _record_segment(
        self, method: str | bytes, x_goog_request_id: str, streaming: bool
    ) -> None:
        normalized_method = _normalize_method_name(method)
        parsed_request_id = parse_request_id(x_goog_request_id)
        target_segments = (
            self._stream_request_segments if streaming else self._unary_request_segments
        )
        with self._lock:
            target_segments.append((normalized_method, parsed_request_id))

    def _record_call(self, client_call_details: Any, *, streaming: bool) -> None:
        x_goog_request_id = _extract_request_id(client_call_details)
        self._record_segment(
            client_call_details.method, x_goog_request_id, streaming=streaming
        )

    @property
    def unary_request_ids(self) -> list[tuple[str, Any]]:
        with self._lock:
            return list(self._unary_request_segments)

    @property
    def stream_request_ids(self) -> list[tuple[str, Any]]:
        with self._lock:
            return list(self._stream_request_segments)

    def reset(self) -> None:
        with self._lock:
            self._stream_request_segments.clear()
            self._unary_request_segments.clear()


class XGoogRequestIDHeaderInterceptor(
    _BaseXGoogRequestIDHeaderInterceptor,
    grpc.UnaryUnaryClientInterceptor,
    grpc.UnaryStreamClientInterceptor,
):
    """Sync test interceptor that records x-goog-spanner-request-id headers."""

    def intercept_unary_unary(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record_call(client_call_details, streaming=False)
        return continuation(client_call_details, request)

    def intercept_unary_stream(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record_call(client_call_details, streaming=True)
        return continuation(client_call_details, request)


class XGoogRequestIDHeaderAsyncInterceptor(
    _BaseXGoogRequestIDHeaderInterceptor,
    grpc.aio.UnaryUnaryClientInterceptor,
    grpc.aio.UnaryStreamClientInterceptor,
):
    """Async test interceptor that records x-goog-spanner-request-id headers."""

    async def intercept_unary_unary(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record_call(client_call_details, streaming=False)
        return await continuation(client_call_details, request)

    async def intercept_unary_stream(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record_call(client_call_details, streaming=True)
        return await continuation(client_call_details, request)
