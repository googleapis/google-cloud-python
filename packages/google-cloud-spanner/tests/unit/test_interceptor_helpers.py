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

"""Unit tests for the test harness helpers in tests._interceptors.

Covers method counting, abort injection, request-ID header parsing and
recording, channel attachment validation, and thread safety using
lightweight in-memory doubles.
"""

import asyncio
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest import mock

import grpc
from google.api_core.exceptions import Aborted
from google.api_core.gapic_v1.client_info import ClientInfo

from tests._interceptors import (
    X_GOOG_REQUEST_ID,
    MethodAbortInterceptor,
    MethodCountInterceptor,
    XGoogRequestIDHeaderAsyncInterceptor,
    XGoogRequestIDHeaderInterceptor,
    _extract_request_id,
    attach_async_interceptors,
    attach_sync_interceptors,
)


class TestInterceptorsHelper(unittest.TestCase):
    def test_method_count_interceptor_counts_and_resets(self):
        interceptor = MethodCountInterceptor()
        str_details = SimpleNamespace(method="/google.spanner.v1.Spanner/Commit")
        bytes_details = SimpleNamespace(method=b"/google.spanner.v1.Spanner/Commit")
        method = mock.Mock(return_value="ok")

        result = interceptor.intercept(method, "req", str_details)
        bytes_result = interceptor.intercept(method, "req", bytes_details)

        self.assertEqual(result, "ok")
        self.assertEqual(bytes_result, "ok")
        method.assert_has_calls(
            [
                mock.call("req", str_details),
                mock.call("req", bytes_details),
            ]
        )
        counts_snapshot = interceptor.counts
        self.assertEqual(counts_snapshot, {"/google.spanner.v1.Spanner/Commit": 2})
        counts_snapshot["/google.spanner.v1.Spanner/Commit"] = 999
        self.assertEqual(interceptor.counts["/google.spanner.v1.Spanner/Commit"], 2)

        failing_method = mock.Mock(side_effect=RuntimeError("rpc failed"))
        with self.assertRaisesRegex(RuntimeError, "rpc failed"):
            interceptor.intercept(failing_method, "req", str_details)
        self.assertEqual(interceptor.counts["/google.spanner.v1.Spanner/Commit"], 3)

        interceptor.reset()
        self.assertEqual(interceptor.counts, {})
        self.assertEqual(interceptor._counts, {})

    def test_method_abort_interceptor_aborts_fallthrough_and_reset(self):
        interceptor = MethodAbortInterceptor()
        target_method = "/google.spanner.v1.Spanner/Commit"
        other_method = "/google.spanner.v1.Spanner/ExecuteSql"
        target_details = SimpleNamespace(method=target_method)
        bytes_target_details = SimpleNamespace(method=target_method.encode("utf-8"))
        other_details = SimpleNamespace(method=other_method)
        method = mock.Mock(return_value="ok")

        # Unarmed / None method_to_abort falls through cleanly.
        self.assertEqual(interceptor.intercept(method, "req", target_details), "ok")
        interceptor.set_method_to_abort(None)
        self.assertIsNone(interceptor._method_to_abort)
        self.assertEqual(interceptor.intercept(method, "req", target_details), "ok")
        method.reset_mock()

        # max_raise_count=0 never aborts and does not touch active transactions.
        zero_abort_connection = SimpleNamespace(_transaction=mock.Mock())
        interceptor.set_method_to_abort(
            target_method, connection=zero_abort_connection, max_raise_count=0
        )
        self.assertEqual(interceptor.intercept(method, "req", target_details), "ok")
        zero_abort_connection._transaction.rollback.assert_not_called()
        method.reset_mock()

        # Non-matching method falls through without rolling back active transaction.
        connection = SimpleNamespace(_transaction=mock.Mock())
        interceptor.set_method_to_abort(
            target_method, connection=connection, max_raise_count=1
        )
        self.assertEqual(interceptor.intercept(method, "req", other_details), "ok")
        method.assert_called_once_with("req", other_details)
        connection._transaction.rollback.assert_not_called()
        method.reset_mock()

        # Matching method (str target vs bytes call_details) aborts up to max_raise_count.
        with self.assertRaisesRegex(
            Aborted, "Thrown from ClientInterceptor for testing"
        ):
            interceptor.intercept(method, "req", bytes_target_details)
        connection._transaction.rollback.assert_called_once_with()
        self.assertEqual(interceptor.intercept(method, "req", target_details), "ok")
        method.assert_called_once_with("req", target_details)
        method.reset_mock()

        # Bytes target with max_raise_count=2 aborts twice, then falls through.
        interceptor.set_method_to_abort(
            target_method.encode("utf-8"), connection=None, max_raise_count=2
        )
        for _ in range(2):
            with self.assertRaisesRegex(
                Aborted, "Thrown from ClientInterceptor for testing"
            ):
                interceptor.intercept(method, "req", target_details)
        self.assertEqual(interceptor.intercept(method, "req", target_details), "ok")
        method.assert_called_once_with("req", target_details)
        method.reset_mock()

        # Re-entrant Rollback RPC during rollback() must not deadlock on self._lock.
        rollback_details = SimpleNamespace(method="/google.spanner.v1.Spanner/Rollback")
        reentrant_connection = SimpleNamespace(
            _transaction=SimpleNamespace(
                rollback=lambda: interceptor.intercept(method, "req", rollback_details)
            )
        )
        interceptor.set_method_to_abort(
            target_method, connection=reentrant_connection, max_raise_count=1
        )
        with self.assertRaisesRegex(
            Aborted, "Thrown from ClientInterceptor for testing"
        ):
            interceptor.intercept(method, "req", target_details)
        method.assert_called_once_with("req", rollback_details)
        method.reset_mock()

        interceptor.set_method_to_abort(
            target_method,
            connection=SimpleNamespace(_transaction=None),
            max_raise_count=2,
        )
        with self.assertRaisesRegex(
            Aborted, "Thrown from ClientInterceptor for testing"
        ):
            interceptor.intercept(method, "req", target_details)

        interceptor.reset()
        self.assertEqual(interceptor._max_raise_count, 1)
        self.assertEqual(interceptor.intercept(method, "req", target_details), "ok")
        method.assert_called_once_with("req", target_details)

    def test_extract_request_id_handles_str_bytes_and_missing_header(self):
        details_with_bytes = SimpleNamespace(
            method=b"/google.spanner.v1.Spanner/ExecuteSql",
            metadata=[
                (b"x-other-header", b"ignored"),
                (X_GOOG_REQUEST_ID.encode("utf-8"), b"1.abc.1.1.1.1"),
            ],
        )
        self.assertEqual(_extract_request_id(details_with_bytes), "1.abc.1.1.1.1")

        details_with_mixed = SimpleNamespace(
            method="/google.spanner.v1.Spanner/ExecuteSql",
            metadata=[
                (X_GOOG_REQUEST_ID, b"1.mixed.2.1.1.1"),
            ],
        )
        self.assertEqual(_extract_request_id(details_with_mixed), "1.mixed.2.1.1.1")

        details_with_str = SimpleNamespace(
            method="/google.spanner.v1.Spanner/ExecuteSql",
            metadata=[
                ("x-other-header", "ignored"),
                (X_GOOG_REQUEST_ID, "1.def.2.1.1.1"),
            ],
        )
        self.assertEqual(_extract_request_id(details_with_str), "1.def.2.1.1.1")

        details_with_duplicate = SimpleNamespace(
            method=b"/google.spanner.v1.Spanner/ExecuteSql",
            metadata=[
                (X_GOOG_REQUEST_ID, "1.def.2.1.1.1"),
                (X_GOOG_REQUEST_ID.encode("utf-8"), b"1.def.2.1.1.2"),
            ],
        )
        with self.assertRaisesRegex(
            ValueError,
            f"Duplicate {X_GOOG_REQUEST_ID} header in /google.spanner.v1.Spanner/ExecuteSql",
        ):
            _extract_request_id(details_with_duplicate)

        for method_name in (
            "/google.spanner.v1.Spanner/ExecuteSql",
            b"/google.spanner.v1.Spanner/ExecuteSql",
        ):
            for metadata in (
                None,
                [],
                [(X_GOOG_REQUEST_ID, "")],
                [(X_GOOG_REQUEST_ID.encode("utf-8"), b"")],
            ):
                details_missing = SimpleNamespace(
                    method=method_name,
                    metadata=metadata,
                )
                with self.assertRaisesRegex(
                    ValueError,
                    f"Missing {X_GOOG_REQUEST_ID} header in /google.spanner.v1.Spanner/ExecuteSql",
                ):
                    _extract_request_id(details_missing)

    def test_sync_and_async_request_id_interceptors_direct(self):
        unary_details = SimpleNamespace(
            method="/google.spanner.v1.Spanner/Commit",
            metadata=[(X_GOOG_REQUEST_ID, "1.0123456789abcdef.1.2.3.4")],
        )
        stream_details = SimpleNamespace(
            method=b"/google.spanner.v1.Spanner/ExecuteStreamingSql",
            metadata=[
                (X_GOOG_REQUEST_ID.encode("utf-8"), b"1.0123456789abcdef.1.5.6.1")
            ],
        )
        missing_details = SimpleNamespace(
            method="/google.spanner.v1.Spanner/Commit",
            metadata=[],
        )
        malformed_details = SimpleNamespace(
            method="/google.spanner.v1.Spanner/Commit",
            metadata=[(X_GOOG_REQUEST_ID, "not-a-request-id")],
        )

        sync_interceptor = XGoogRequestIDHeaderInterceptor()
        sync_continuation = mock.Mock(return_value="ok")
        self.assertEqual(
            sync_interceptor.intercept_unary_unary(
                sync_continuation, unary_details, "req"
            ),
            "ok",
        )
        self.assertEqual(
            sync_interceptor.intercept_unary_stream(
                sync_continuation, stream_details, "req"
            ),
            "ok",
        )
        unary_copy = sync_interceptor.unary_request_ids
        stream_copy = sync_interceptor.stream_request_ids
        self.assertEqual(
            unary_copy,
            [
                (
                    "/google.spanner.v1.Spanner/Commit",
                    (1, "0123456789abcdef", 1, 2, 3, 4),
                )
            ],
        )
        self.assertEqual(
            stream_copy,
            [
                (
                    "/google.spanner.v1.Spanner/ExecuteStreamingSql",
                    (1, "0123456789abcdef", 1, 5, 6, 1),
                )
            ],
        )
        # Returned lists must be defensive copies.
        unary_copy.clear()
        stream_copy.clear()
        self.assertEqual(len(sync_interceptor.unary_request_ids), 1)
        self.assertEqual(len(sync_interceptor.stream_request_ids), 1)

        sync_continuation.reset_mock()
        for bad_details, expected_regex in (
            (missing_details, X_GOOG_REQUEST_ID),
            (malformed_details, "Invalid request ID format"),
        ):
            with self.assertRaisesRegex(ValueError, expected_regex):
                sync_interceptor.intercept_unary_unary(
                    sync_continuation, bad_details, "req"
                )
            with self.assertRaisesRegex(ValueError, expected_regex):
                sync_interceptor.intercept_unary_stream(
                    sync_continuation, bad_details, "req"
                )
        sync_continuation.assert_not_called()

        sync_interceptor.reset()
        self.assertEqual(sync_interceptor.unary_request_ids, [])
        self.assertEqual(sync_interceptor.stream_request_ids, [])

        async def run_async_checks():
            async_interceptor = XGoogRequestIDHeaderAsyncInterceptor()
            async_continuation = mock.AsyncMock(return_value="async-ok")
            self.assertEqual(
                await async_interceptor.intercept_unary_unary(
                    async_continuation, unary_details, "req"
                ),
                "async-ok",
            )
            self.assertEqual(
                await async_interceptor.intercept_unary_stream(
                    async_continuation, stream_details, "req"
                ),
                "async-ok",
            )
            async_unary_copy = async_interceptor.unary_request_ids
            async_stream_copy = async_interceptor.stream_request_ids
            self.assertEqual(
                async_unary_copy,
                [
                    (
                        "/google.spanner.v1.Spanner/Commit",
                        (1, "0123456789abcdef", 1, 2, 3, 4),
                    )
                ],
            )
            self.assertEqual(
                async_stream_copy,
                [
                    (
                        "/google.spanner.v1.Spanner/ExecuteStreamingSql",
                        (1, "0123456789abcdef", 1, 5, 6, 1),
                    )
                ],
            )
            async_unary_copy.clear()
            async_stream_copy.clear()
            self.assertEqual(len(async_interceptor.unary_request_ids), 1)
            self.assertEqual(len(async_interceptor.stream_request_ids), 1)

            async_continuation.reset_mock()
            for bad_details, expected_regex in (
                (missing_details, X_GOOG_REQUEST_ID),
                (malformed_details, "Invalid request ID format"),
            ):
                with self.assertRaisesRegex(ValueError, expected_regex):
                    await async_interceptor.intercept_unary_unary(
                        async_continuation, bad_details, "req"
                    )
                with self.assertRaisesRegex(ValueError, expected_regex):
                    await async_interceptor.intercept_unary_stream(
                        async_continuation, bad_details, "req"
                    )
            async_continuation.assert_not_called()

            async_interceptor.reset()
            self.assertEqual(async_interceptor.unary_request_ids, [])
            self.assertEqual(async_interceptor.stream_request_ids, [])

        asyncio.run(run_async_checks())

    def test_attach_sync_interceptors_preserves_host_and_optional_client_info(self):
        client_info = ClientInfo(client_library_version="1.2.3")
        base_channel = mock.Mock(spec=grpc.Channel)
        base_transport = SimpleNamespace(
            grpc_channel=base_channel,
            host="localhost:1234",
        )
        base_api = SimpleNamespace(transport=base_transport)
        database = SimpleNamespace(
            spanner_api=base_api,
            _spanner_api=base_api,
            _instance=SimpleNamespace(
                _client=SimpleNamespace(_client_info=client_info)
            ),
        )
        interceptor = XGoogRequestIDHeaderInterceptor()
        intercepted_channel = mock.Mock(spec=grpc.Channel)

        with (
            mock.patch(
                "tests._interceptors.grpc.intercept_channel",
                return_value=intercepted_channel,
            ) as mock_intercept,
            mock.patch("tests._interceptors.SpannerGrpcTransport") as mock_transport,
            mock.patch("tests._interceptors.SpannerClient") as mock_client,
        ):
            attach_sync_interceptors(database, [])
            attach_sync_interceptors(database, iter(()))
            mock_intercept.assert_not_called()

            attach_sync_interceptors(database, iter([interceptor]))

            mock_intercept.assert_called_once_with(base_channel, interceptor)
            mock_transport.assert_called_once_with(
                channel=intercepted_channel,
                host="localhost:1234",
                client_info=client_info,
            )
            mock_client.assert_called_once_with(transport=mock_transport.return_value)
            self.assertIs(database._spanner_api, mock_client.return_value)

            # client_info=None omits client_info from SpannerGrpcTransport kwargs.
            mock_intercept.reset_mock()
            mock_transport.reset_mock()
            mock_client.reset_mock()
            database._instance._client._client_info = None
            attach_sync_interceptors(database, [interceptor])
            mock_transport.assert_called_once_with(
                channel=intercepted_channel,
                host="localhost:1234",
            )
            mock_client.assert_called_once_with(transport=mock_transport.return_value)

    def test_attach_async_interceptors_all_interfaces_and_invalid_type(self):
        channel = SimpleNamespace(
            _unary_unary_interceptors=[],
            _unary_stream_interceptors=[],
            _stream_unary_interceptors=[],
            _stream_stream_interceptors=[],
        )
        database = SimpleNamespace(
            spanner_api=SimpleNamespace(transport=SimpleNamespace(grpc_channel=channel))
        )

        class _AllInterfacesInterceptor(
            grpc.aio.UnaryUnaryClientInterceptor,
            grpc.aio.UnaryStreamClientInterceptor,
            grpc.aio.StreamUnaryClientInterceptor,
            grpc.aio.StreamStreamClientInterceptor,
        ):
            async def intercept_unary_unary(
                self, continuation, client_call_details, request
            ):
                return await continuation(client_call_details, request)

            async def intercept_unary_stream(
                self, continuation, client_call_details, request
            ):
                return await continuation(client_call_details, request)

            async def intercept_stream_unary(
                self, continuation, client_call_details, request_iterator
            ):
                return await continuation(client_call_details, request_iterator)

            async def intercept_stream_stream(
                self, continuation, client_call_details, request_iterator
            ):
                return await continuation(client_call_details, request_iterator)

        interceptor = _AllInterfacesInterceptor()
        attach_async_interceptors(database, [])
        attach_async_interceptors(database, iter(()))
        self.assertEqual(channel._unary_unary_interceptors, [])

        attach_async_interceptors(database, iter([interceptor]))
        self.assertEqual(channel._unary_unary_interceptors, [interceptor])
        self.assertEqual(channel._unary_stream_interceptors, [interceptor])
        self.assertEqual(channel._stream_unary_interceptors, [interceptor])
        self.assertEqual(channel._stream_stream_interceptors, [interceptor])

        with self.assertRaisesRegex(
            TypeError, "Unsupported async interceptor: XGoogRequestIDHeaderInterceptor"
        ):
            attach_async_interceptors(
                database, [interceptor, XGoogRequestIDHeaderInterceptor()]
            )
        self.assertEqual(channel._unary_unary_interceptors, [interceptor])
        self.assertEqual(channel._unary_stream_interceptors, [interceptor])
        self.assertEqual(channel._stream_unary_interceptors, [interceptor])
        self.assertEqual(channel._stream_stream_interceptors, [interceptor])

    def test_attach_interceptors_validates_before_touching_spanner_api(self):
        class _FailOnAccessDatabase:
            @property
            def spanner_api(self):
                raise AssertionError(
                    "spanner_api must not be accessed before validation"
                )

        database = _FailOnAccessDatabase()
        with self.assertRaisesRegex(TypeError, "Unsupported sync interceptor: object"):
            attach_sync_interceptors(database, [MethodCountInterceptor(), object()])
        with self.assertRaisesRegex(
            TypeError, "Unsupported async interceptor: MethodCountInterceptor"
        ):
            attach_async_interceptors(
                database,
                [XGoogRequestIDHeaderAsyncInterceptor(), MethodCountInterceptor()],
            )

    def test_interceptors_thread_safety(self):
        count_interceptor = MethodCountInterceptor()
        abort_interceptor = MethodAbortInterceptor()
        request_id_interceptor = XGoogRequestIDHeaderInterceptor()

        call_details = SimpleNamespace(
            method="/google.spanner.v1.Spanner/Commit",
            metadata=[(X_GOOG_REQUEST_ID, "1.0123456789abcdef.1.1.1.1")],
        )
        abort_interceptor.set_method_to_abort(
            "/google.spanner.v1.Spanner/Commit", max_raise_count=10
        )

        def worker(worker_index: int) -> int:
            aborts = 0
            for iteration in range(25):
                count_interceptor.intercept(lambda req, det: "ok", "req", call_details)
                _ = count_interceptor.counts
                request_id_interceptor.intercept_unary_unary(
                    lambda det, req: "ok", call_details, "req"
                )
                _ = request_id_interceptor.unary_request_ids
                try:
                    abort_interceptor.intercept(
                        lambda req, det: "ok", "req", call_details
                    )
                except Aborted:
                    aborts += 1
                if worker_index == 0 and iteration == 12:
                    request_id_interceptor.reset()
            return aborts

        with ThreadPoolExecutor(max_workers=4) as executor:
            total_aborts = sum(executor.map(worker, range(4)))

        self.assertEqual(
            count_interceptor.counts["/google.spanner.v1.Spanner/Commit"], 100
        )
        self.assertEqual(total_aborts, 10)
