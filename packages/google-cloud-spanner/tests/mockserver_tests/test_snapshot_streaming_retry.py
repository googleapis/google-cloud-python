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

import asyncio
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from typing import Any, Optional
from unittest import mock

import grpc
from google.api_core import datetime_helpers
from google.api_core.exceptions import (
    Aborted,
    DeadlineExceeded,
    InternalServerError,
    InvalidArgument,
    ResourceExhausted,
    RetryError,
    ServiceUnavailable,
)
from google.api_core.retry import AsyncRetry, Retry
from google.api_core.timeout import ConstantTimeout, ExponentialTimeout
from google.protobuf import any_pb2
from google.protobuf.duration_pb2 import Duration
from google.rpc import code_pb2, status_pb2
from google.rpc.error_details_pb2 import RetryInfo
from grpc_status._common import code_to_grpc_status_code
from grpc_status.rpc_status import _Status

from google.cloud.spanner_v1 import (
    CommitRequest,
    ExecuteSqlRequest,
    KeySet,
    PartialResultSet,
    ReadRequest,
    ResultSetMetadata,
    ResultSetStats,
    StructType,
    Type,
    TypeCode,
)
from google.cloud.spanner_v1 import _retry as sync_retry_module
from google.cloud.spanner_v1._async import _retry as async_retry_module
from google.cloud.spanner_v1._helpers import _make_value_pb
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from google.cloud.spanner_v1.request_id_header import REQ_RAND_PROCESS_ID
from google.cloud.spanner_v1.snapshot import _MAX_BUFFERED_CHUNKS
from google.cloud.spanner_v1.types import MultiplexedSessionPrecommitToken
from tests._helpers import is_multiplexed_enabled
from tests._interceptors import (
    XGoogRequestIDHeaderAsyncInterceptor,
    XGoogRequestIDHeaderInterceptor,
)
from tests.mockserver_tests._unary_retry_helpers import _FROZEN_DATETIME_MODULE
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    _make_partial_result_sets,
    _make_status,
    aborted_status,
    add_error,
    add_execute_streaming_sql_error,
    add_execute_streaming_sql_results,
    add_multi_column_result,
    add_select1_result,
    add_streaming_read_error,
    deadline_exceeded_status,
    internal_server_error_status,
    invalid_argument_status,
)
from tests.mockserver_tests.mock_spanner import PartialResultSetConfig, SpannerServicer


def _unavailable_without_retry_info_status() -> _Status:
    return _make_status(
        code_pb2.UNAVAILABLE, "Service unavailable.", with_retry_info=False
    )


def _resource_exhausted_without_retry_info_status() -> _Status:
    return _make_status(code_pb2.RESOURCE_EXHAUSTED, "Row exceeds 100 MiB.")


def _resource_exhausted_status() -> _Status:
    return _status_with_structured_retry_info(
        code_pb2.RESOURCE_EXHAUSTED,
        "Resource exhausted.",
        seconds=0,
        nanos=100_000_000,
    )


def _status_with_structured_retry_info(
    code: int, message: str, seconds: int, nanos: int = 0
) -> _Status:
    retry_info_any = any_pb2.Any()
    retry_info_any.Pack(RetryInfo(retry_delay=Duration(seconds=seconds, nanos=nanos)))
    error = status_pb2.Status(code=code, message=message, details=[retry_info_any])
    return _Status(
        code=code_to_grpc_status_code(error.code),
        details=error.message,
        trailing_metadata=(("grpc-status-details-bin", error.SerializeToString()),),
    )


def _status_with_metadata_retry_info(
    code: int, message: str, seconds: int, nanos: int = 0
) -> _Status:
    error = status_pb2.Status(code=code, message=message)
    retry_info = RetryInfo(retry_delay=Duration(seconds=seconds, nanos=nanos))
    return _Status(
        code=code_to_grpc_status_code(error.code),
        details=error.message,
        trailing_metadata=(
            ("grpc-status-details-bin", error.SerializeToString()),
            ("google.rpc.retryinfo-bin", retry_info.SerializeToString()),
        ),
    )


def _status_with_malformed_retry_info(code: int, message: str) -> _Status:
    error = status_pb2.Status(code=code, message=message)
    return _Status(
        code=code_to_grpc_status_code(error.code),
        details=error.message,
        trailing_metadata=(
            ("grpc-status-details-bin", error.SerializeToString()),
            ("google.rpc.retryinfo-bin", b"\xff\xff\xff"),
        ),
    )


def _make_chunked_array_partials() -> list[PartialResultSet]:
    metadata = ResultSetMetadata(
        row_type=StructType(
            fields=[
                StructType.Field(name="id", type_=Type(code=TypeCode.INT64)),
                StructType.Field(
                    name="tags",
                    type_=Type(
                        code=TypeCode.ARRAY,
                        array_element_type=Type(code=TypeCode.STRING),
                    ),
                ),
            ]
        )
    )
    first = PartialResultSet(
        metadata=metadata,
        chunked_value=True,
        resume_token=b"tok-arr-1",
    )
    first.values.append(_make_value_pb("1"))
    first.values.append(_make_value_pb(["tag1", "tag2-"]))

    second = PartialResultSet(chunked_value=True)
    second.values.append(_make_value_pb(["part", "tag3"]))

    third = PartialResultSet(last=True)
    third.values.append(_make_value_pb(["-end", "tag4"]))

    return [first, second, third]


class _BaseStreamCallDetailsInterceptor:
    """Records wire timeout and metadata for unary-stream Spanner RPCs."""

    def __init__(self) -> None:
        self._calls: list[tuple[str, Optional[float], dict[str, str]]] = []
        self._lock = threading.Lock()

    def _record(self, client_call_details: Any) -> None:
        method = client_call_details.method
        if isinstance(method, bytes):
            method = method.decode("utf-8")
        metadata_map: dict[str, str] = {}
        for key, value in client_call_details.metadata or ():
            decoded_key = key.decode("utf-8") if isinstance(key, bytes) else key
            decoded_value = value.decode("utf-8") if isinstance(value, bytes) else value
            metadata_map[decoded_key] = decoded_value
        with self._lock:
            self._calls.append((method, client_call_details.timeout, metadata_map))

    def calls_for_method(
        self, method_suffix: str
    ) -> list[tuple[Optional[float], dict[str, str]]]:
        with self._lock:
            return [
                (timeout, metadata)
                for method, timeout, metadata in self._calls
                if method.endswith(method_suffix)
            ]


class _StreamCallDetailsInterceptor(
    _BaseStreamCallDetailsInterceptor, grpc.UnaryStreamClientInterceptor
):
    def intercept_unary_stream(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record(client_call_details)
        return continuation(client_call_details, request)


class _StreamCallDetailsAsyncInterceptor(
    _BaseStreamCallDetailsInterceptor, grpc.aio.UnaryStreamClientInterceptor
):
    async def intercept_unary_stream(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record(client_call_details)
        return await continuation(client_call_details, request)


class _SnapshotStreamingRetryAssertionsMixin:
    """Shared wire request-ID and call-detail assertions for streaming RPC retries."""

    def _stream_segments_for_method(
        self, method_suffix: str
    ) -> list[tuple[int, str, int, int, int, int]]:
        return [
            segment[1]
            for segment in self._x_goog_request_id_interceptor.stream_request_ids
            if segment[0].endswith(method_suffix)
        ]

    @staticmethod
    def _format_segment(segment: tuple[int, str, int, int, int, int]) -> str:
        return ".".join(str(part) for part in segment)

    def _assert_same_request_incrementing_attempts(
        self,
        database: Any,
        method_suffix: str,
        expected_attempts: int,
        start_index: int = 0,
    ) -> list[tuple[int, str, int, int, int, int]]:
        segments = self._stream_segments_for_method(method_suffix)[start_index:]
        self.assertEqual(len(segments), expected_attempts)
        nth_request = segments[0][4]
        expected_segments = [
            (
                1,
                REQ_RAND_PROCESS_ID,
                database._nth_client_id,
                database._channel_id,
                nth_request,
                attempt_number,
            )
            for attempt_number in range(1, expected_attempts + 1)
        ]
        self.assertEqual(segments, expected_segments)
        return segments

    def _assert_gapic_backoff_delays(
        self,
        sleep_mock: mock.Mock,
        expected_count: int = 3,
        server_delays: Optional[dict[int, float]] = None,
    ) -> None:
        self.assertEqual(sleep_mock.call_count, expected_count)
        expected_server_delays = server_delays or {}
        backoff_index = 0
        for call_index, call_entry in enumerate(sleep_mock.call_args_list):
            sleep_seconds = call_entry.args[0]
            if call_index in expected_server_delays:
                self.assertEqual(sleep_seconds, expected_server_delays[call_index])
            else:
                max_expected_delay = min(32.0, 0.25 * (1.3**backoff_index))
                self.assertGreaterEqual(sleep_seconds, 0.0)
                self.assertLessEqual(sleep_seconds, max_expected_delay + 1e-9)
                backoff_index += 1

    def _assert_shrinking_wire_timeouts(
        self,
        method_suffix: str,
        expected_initial_timeout: float,
        expected_attempts: int,
        start_index: int = 0,
    ) -> None:
        calls = self._stream_call_details_interceptor.calls_for_method(method_suffix)[
            start_index:
        ]
        self.assertEqual(len(calls), expected_attempts)
        self.assertEqual(calls[0][0], expected_initial_timeout)
        previous_timeout = expected_initial_timeout
        for attempt_timeout, _ in calls[1:]:
            self.assertIsNotNone(attempt_timeout)
            self.assertGreater(attempt_timeout, 0.0)
            self.assertLess(attempt_timeout, expected_initial_timeout)
            self.assertLessEqual(attempt_timeout, previous_timeout)
            previous_timeout = attempt_timeout


class TestSnapshotStreamingRetry(
    _SnapshotStreamingRetryAssertionsMixin, MockServerTestBase
):
    def setUp(self) -> None:
        super().setUp()
        self._x_goog_request_id_interceptor = XGoogRequestIDHeaderInterceptor()
        self._stream_call_details_interceptor = _StreamCallDetailsInterceptor()

    @property
    def database(self) -> Any:
        if self._database is None:
            self._database = self.create_database(
                interceptors=[
                    self._x_goog_request_id_interceptor,
                    self._stream_call_details_interceptor,
                ]
            )
        return self._database

    def test_execute_sql_retries_transient_errors_and_increments_attempt(self) -> None:
        add_select1_result()
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, _resource_exhausted_status()
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot() as snapshot,
        ):
            rows = list(snapshot.execute_sql("select 1"))

        self.assertEqual(rows, [[1]])
        self._assert_gapic_backoff_delays(
            sleep_mock, expected_count=3, server_delays={1: 0.1}
        )
        self._assert_same_request_incrementing_attempts(
            self.database, "/ExecuteStreamingSql", expected_attempts=4
        )
        self._assert_shrinking_wire_timeouts(
            "/ExecuteStreamingSql",
            expected_initial_timeout=3600.0,
            expected_attempts=4,
        )

    def test_read_retries_transient_errors_and_increments_attempt(self) -> None:
        add_multi_column_result(
            "SELECT id, name FROM singers",
            [("id", TypeCode.INT64), ("name", TypeCode.STRING)],
            [("1", "Alice")],
        )
        add_error(
            SpannerServicer.StreamingRead.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(SpannerServicer.StreamingRead.__name__, _resource_exhausted_status())
        add_error(
            SpannerServicer.StreamingRead.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot() as snapshot,
        ):
            rows = list(
                snapshot.read(
                    table="singers",
                    columns=["id", "name"],
                    keyset=KeySet(all_=True),
                )
            )

        self.assertEqual(rows, [[1, "Alice"]])
        self._assert_gapic_backoff_delays(
            sleep_mock, expected_count=3, server_delays={1: 0.1}
        )
        self._assert_same_request_incrementing_attempts(
            self.database, "/StreamingRead", expected_attempts=4
        )
        self._assert_shrinking_wire_timeouts(
            "/StreamingRead",
            expected_initial_timeout=3600.0,
            expected_attempts=4,
        )

    def test_mid_stream_resume_execute_sql_and_read(self) -> None:
        sql = "select id, payload from midstream_retry_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id, payload FROM midstream_singers",
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            for error_label, status in (
                ("unavailable", _unavailable_without_retry_info_status()),
                ("resource_exhausted", _resource_exhausted_status()),
                ("rst_stream", internal_server_error_status("RST_STREAM")),
            ):
                with self.subTest(method="execute_sql", error=error_label):
                    sleep_mock.reset_mock()
                    self.spanner_service.clear_requests()
                    start_index = len(
                        self._stream_segments_for_method("/ExecuteStreamingSql")
                    )
                    add_execute_streaming_sql_error(sql, 3, status)
                    rows = list(snapshot.execute_sql(sql))
                    self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                    expected_server_delays = (
                        {0: 0.1} if error_label == "resource_exhausted" else None
                    )
                    self._assert_gapic_backoff_delays(
                        sleep_mock,
                        expected_count=1,
                        server_delays=expected_server_delays,
                    )
                    self._assert_same_request_incrementing_attempts(
                        self.database,
                        "/ExecuteStreamingSql",
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    sql_requests = [
                        request
                        for request in self.spanner_service.requests
                        if isinstance(request, ExecuteSqlRequest)
                    ]
                    self.assertEqual(len(sql_requests), 2)
                    self.assertEqual(sql_requests[0].resume_token, b"")
                    self.assertNotEqual(sql_requests[1].resume_token, b"")

                with self.subTest(method="read", error=error_label):
                    sleep_mock.reset_mock()
                    self.spanner_service.clear_requests()
                    start_index = len(
                        self._stream_segments_for_method("/StreamingRead")
                    )
                    add_streaming_read_error(
                        "midstream_singers", ["id", "payload"], 3, status
                    )
                    rows = list(
                        snapshot.read(
                            table="midstream_singers",
                            columns=["id", "payload"],
                            keyset=KeySet(all_=True),
                        )
                    )
                    self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                    expected_server_delays = (
                        {0: 0.1} if error_label == "resource_exhausted" else None
                    )
                    self._assert_gapic_backoff_delays(
                        sleep_mock,
                        expected_count=1,
                        server_delays=expected_server_delays,
                    )
                    self._assert_same_request_incrementing_attempts(
                        self.database,
                        "/StreamingRead",
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    read_requests = [
                        request
                        for request in self.spanner_service.requests
                        if isinstance(request, ReadRequest)
                    ]
                    self.assertEqual(len(read_requests), 2)
                    self.assertEqual(read_requests[0].resume_token, b"")
                    self.assertNotEqual(read_requests[1].resume_token, b"")

    def test_execute_sql_and_read_retry_disabled_and_non_retryable_errors(self) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            # retry=None and retry=False disable retries on ServiceUnavailable.
            for retry_sentinel in (None, False):
                for method_name, rpc_name, suffix in (
                    (
                        "execute_sql",
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        "/ExecuteStreamingSql",
                    ),
                    (
                        "read",
                        SpannerServicer.StreamingRead.__name__,
                        "/StreamingRead",
                    ),
                ):
                    with self.subTest(method=method_name, retry=retry_sentinel):
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(rpc_name, _unavailable_without_retry_info_status())
                        with self.assertRaises(ServiceUnavailable) as raised_context:
                            self._run_streaming_call(
                                snapshot, method_name, retry=retry_sentinel
                            )
                        segments = self._stream_segments_for_method(suffix)[
                            start_index:
                        ]
                        self.assertEqual(len(segments), 1)
                        self.assertEqual(segments[0][5], 1)
                        self.assertEqual(
                            raised_context.exception.request_id,
                            self._format_segment(segments[0]),
                        )

            # Non-retryable errors fail immediately with request_id on both RPCs.
            non_retryable_cases = (
                ("invalid_argument", invalid_argument_status(), InvalidArgument),
                ("deadline_exceeded", deadline_exceeded_status(), DeadlineExceeded),
                ("aborted", aborted_status(), Aborted),
                (
                    "permanent_internal",
                    internal_server_error_status("permanent failure"),
                    InternalServerError,
                ),
                (
                    "resource_exhausted_without_retry_info",
                    _resource_exhausted_without_retry_info_status(),
                    ResourceExhausted,
                ),
                (
                    "resource_exhausted_zero_retry_info",
                    _status_with_structured_retry_info(
                        code_pb2.RESOURCE_EXHAUSTED, "zero delay", seconds=0
                    ),
                    ResourceExhausted,
                ),
            )
            for method_name, rpc_name, suffix in (
                (
                    "execute_sql",
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    "/ExecuteStreamingSql",
                ),
                ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
            ):
                for label, status, expected_exception in non_retryable_cases:
                    with self.subTest(method=method_name, error=label):
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(rpc_name, status)
                        with self.assertRaises(expected_exception) as raised_context:
                            self._run_streaming_call(snapshot, method_name)
                        segments = self._stream_segments_for_method(suffix)[
                            start_index:
                        ]
                        self.assertEqual(len(segments), 1)
                        self.assertEqual(segments[0][5], 1)
                        self.assertEqual(
                            raised_context.exception.request_id,
                            self._format_segment(segments[0]),
                        )

        sleep_mock.assert_not_called()

    def test_transient_then_non_retryable_and_mid_stream_non_retryable(self) -> None:
        sql = "select id, payload from mixed_error_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id, payload FROM mixed_singers",
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            # Transient error on attempt 1 -> non-retryable InvalidArgument on attempt 2.
            for method_name, rpc_name, suffix in (
                (
                    "execute_sql",
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    "/ExecuteStreamingSql",
                ),
                ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
            ):
                with self.subTest(case="mixed_sequence", method=method_name):
                    sleep_mock.reset_mock()
                    start_index = len(self._stream_segments_for_method(suffix))
                    add_error(rpc_name, _unavailable_without_retry_info_status())
                    add_error(rpc_name, invalid_argument_status())
                    with self.assertRaises(InvalidArgument) as raised_context:
                        self._run_streaming_call(
                            snapshot,
                            method_name,
                            sql=sql,
                            table="mixed_singers",
                            columns=["id", "payload"],
                        )
                    segments = self._assert_same_request_incrementing_attempts(
                        self.database,
                        suffix,
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
                    self.assertEqual(
                        raised_context.exception.request_id,
                        self._format_segment(segments[1]),
                    )

            # Mid-stream non-retryable InternalServerError stops on attempt 1.
            sleep_mock.reset_mock()
            start_index = len(self._stream_segments_for_method("/ExecuteStreamingSql"))
            add_execute_streaming_sql_error(
                sql, 3, internal_server_error_status("mid-stream permanent bug")
            )
            with self.assertRaisesRegex(
                InternalServerError, "mid-stream permanent bug"
            ) as raised_context:
                list(snapshot.execute_sql(sql))
            segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                start_index:
            ]
            self.assertEqual(len(segments), 1)
            self.assertEqual(segments[0][5], 1)
            self.assertEqual(
                raised_context.exception.request_id,
                self._format_segment(segments[0]),
            )
            sleep_mock.assert_not_called()

    def _run_streaming_call(
        self,
        snapshot: Any,
        method_name: str,
        *,
        sql: str = "select 1",
        table: str = "singers",
        columns: Optional[list[str]] = None,
        **kwargs: Any,
    ) -> list[Any]:
        if method_name == "execute_sql":
            return list(snapshot.execute_sql(sql, **kwargs))
        return list(
            snapshot.read(
                table=table,
                columns=columns or ["id"],
                keyset=KeySet(all_=True),
                **kwargs,
            )
        )

    def test_timeout_exhaustion_and_mid_stream_deadline_on_wire(self) -> None:
        add_select1_result()
        sql_multi = "select id, payload from timeout_midstream_docs"
        add_multi_column_result(
            sql_multi,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )

        with self.database.snapshot(multi_use=True) as snapshot:
            snapshot.begin()
            # (a) Explicit timeout=10.0 exhaustion with shrinking wire timeouts.
            for method_name, rpc_name, suffix in (
                (
                    "execute_sql",
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    "/ExecuteStreamingSql",
                ),
                ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
            ):
                with self.subTest(case="explicit_timeout_10", method=method_name):
                    add_error(rpc_name, _unavailable_without_retry_info_status())
                    add_error(rpc_name, _unavailable_without_retry_info_status())
                    start_index = len(self._stream_segments_for_method(suffix))
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(suffix)
                    )

                    with (
                        mock.patch(
                            "google.cloud.spanner_v1._retry.exponential_sleep_generator",
                            return_value=iter([0.0, 20.0]),
                        ),
                        mock.patch(
                            "google.cloud.spanner_v1._retry._sleep"
                        ) as sleep_mock,
                        self.assertRaisesRegex(
                            RetryError, r"Timeout of 10\.0s exceeded"
                        ) as raised_context,
                    ):
                        self._run_streaming_call(snapshot, method_name, timeout=10.0)

                    segments = self._assert_same_request_incrementing_attempts(
                        self.database,
                        suffix,
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    self._assert_shrinking_wire_timeouts(
                        suffix,
                        expected_initial_timeout=10.0,
                        expected_attempts=2,
                        start_index=calls_start,
                    )
                    sleep_mock.assert_called_once_with(0.0)
                    expected_final_id = self._format_segment(segments[-1])
                    self.assertIsInstance(
                        raised_context.exception.cause, ServiceUnavailable
                    )
                    self.assertEqual(
                        raised_context.exception.cause.request_id, expected_final_id
                    )
                    self.assertIn(expected_final_id, str(raised_context.exception))

            # (b) Mid-stream timeout exhaustion sends resume_token then raises RetryError.
            with self.subTest(case="mid_stream_timeout_exhaustion"):
                self.spanner_service.clear_requests()
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_execute_streaming_sql_error(
                    sql_multi, 3, _unavailable_without_retry_info_status()
                )
                add_execute_streaming_sql_error(
                    sql_multi, 0, _unavailable_without_retry_info_status()
                )
                with (
                    mock.patch(
                        "google.cloud.spanner_v1._retry.exponential_sleep_generator",
                        return_value=iter([0.0, 20.0]),
                    ),
                    mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
                    self.assertRaisesRegex(
                        RetryError, r"Timeout of 10\.0s exceeded"
                    ) as raised_context,
                ):
                    list(snapshot.execute_sql(sql_multi, timeout=10.0))

                segments = self._assert_same_request_incrementing_attempts(
                    self.database,
                    "/ExecuteStreamingSql",
                    expected_attempts=2,
                    start_index=start_index,
                )
                sql_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, ExecuteSqlRequest)
                ]
                self.assertEqual(len(sql_requests), 2)
                self.assertEqual(sql_requests[0].resume_token, b"")
                self.assertNotEqual(sql_requests[1].resume_token, b"")
                sleep_mock.assert_called_once_with(0.0)
                self.assertEqual(
                    raised_context.exception.cause.request_id,
                    self._format_segment(segments[-1]),
                )

    def test_retry_timeout_caps_and_timeout_decorators_on_wire(self) -> None:
        add_select1_result()
        with self.database.snapshot(multi_use=True) as snapshot:
            snapshot.begin()
            # (a) Retry(timeout=5.0) caps default 3600s, timeout=30.0, and timeout=None.
            for label, call_timeout_arg, expected_wire_timeout in (
                ("caps_default_3600", None, 3600.0),
                ("caps_explicit_30", 30.0, 30.0),
                ("enforces_when_timeout_none", "NONE", None),
            ):
                with self.subTest(case=label):
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _unavailable_without_retry_info_status(),
                    )
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _unavailable_without_retry_info_status(),
                    )
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(
                            "/ExecuteStreamingSql"
                        )
                    )
                    capped_retry = Retry(
                        predicate=lambda exception: isinstance(
                            exception, ServiceUnavailable
                        ),
                        timeout=5.0,
                    )
                    with (
                        mock.patch(
                            "google.cloud.spanner_v1._retry.exponential_sleep_generator",
                            return_value=iter([0.0, 10.0]),
                        ),
                        mock.patch("google.cloud.spanner_v1._retry._sleep"),
                        self.assertRaisesRegex(
                            RetryError, r"Timeout of 5\.0s exceeded"
                        ),
                    ):
                        if call_timeout_arg is None:
                            list(snapshot.execute_sql("select 1", retry=capped_retry))
                        elif call_timeout_arg == "NONE":
                            list(
                                snapshot.execute_sql(
                                    "select 1", retry=capped_retry, timeout=None
                                )
                            )
                        else:
                            list(
                                snapshot.execute_sql(
                                    "select 1",
                                    retry=capped_retry,
                                    timeout=call_timeout_arg,
                                )
                            )

                    calls = self._stream_call_details_interceptor.calls_for_method(
                        "/ExecuteStreamingSql"
                    )[calls_start:]
                    self.assertEqual(len(calls), 2)
                    if expected_wire_timeout is None:
                        self.assertEqual([call[0] for call in calls], [None, None])
                    else:
                        self.assertEqual(calls[0][0], expected_wire_timeout)

            # (d) timeout=None and timeout=False override GAPIC's 3600s on the wire.
            for sentinel in (None, False):
                with self.subTest(case="disable_timeout", timeout=sentinel):
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(
                            "/ExecuteStreamingSql"
                        )
                    )
                    rows = list(snapshot.execute_sql("select 1", timeout=sentinel))
                    self.assertEqual(rows, [[1]])
                    calls = self._stream_call_details_interceptor.calls_for_method(
                        "/ExecuteStreamingSql"
                    )[calls_start:]
                    self.assertEqual([call[0] for call in calls], [None])

            # (e) ExponentialTimeout and ConstantTimeout wire timeouts across retries.
            for label, timeout_decorator, expected_wire_timeouts in (
                (
                    "exponential",
                    ExponentialTimeout(
                        initial=2.0, maximum=10.0, multiplier=2.0, deadline=30.0
                    ),
                    [2.0, 4.0],
                ),
                ("constant", ConstantTimeout(timeout=5.0), [5.0, 5.0]),
            ):
                with self.subTest(case=label):
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _unavailable_without_retry_info_status(),
                    )
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(
                            "/ExecuteStreamingSql"
                        )
                    )
                    with mock.patch("google.cloud.spanner_v1._retry._sleep"):
                        rows = list(
                            snapshot.execute_sql("select 1", timeout=timeout_decorator)
                        )
                    self.assertEqual(rows, [[1]])
                    calls = self._stream_call_details_interceptor.calls_for_method(
                        "/ExecuteStreamingSql"
                    )[calls_start:]
                    self.assertEqual(
                        [call[0] for call in calls], expected_wire_timeouts
                    )

    def test_custom_retry_policy_on_wire(self) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            for method_name, rpc_name, suffix in (
                (
                    "execute_sql",
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    "/ExecuteStreamingSql",
                ),
                ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
            ):
                with self.subTest(case="custom_matches_deadline", method=method_name):
                    sleep_mock.reset_mock()
                    observed_errors: list[Exception] = []
                    custom_retry = Retry(
                        predicate=lambda exception: isinstance(
                            exception, DeadlineExceeded
                        ),
                        initial=0.1,
                        maximum=1.0,
                        multiplier=2.0,
                        timeout=10.0,
                        on_error=observed_errors.append,
                    )
                    start_index = len(self._stream_segments_for_method(suffix))
                    add_error(rpc_name, deadline_exceeded_status())
                    rows = self._run_streaming_call(
                        snapshot, method_name, retry=custom_retry
                    )

                    self.assertEqual(rows, [[1]])
                    sleep_mock.assert_called_once()
                    self.assertEqual(len(observed_errors), 1)
                    self.assertIsInstance(observed_errors[0], DeadlineExceeded)
                    segments = self._assert_same_request_incrementing_attempts(
                        self.database,
                        suffix,
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    self.assertEqual(
                        observed_errors[0].request_id, self._format_segment(segments[0])
                    )

                # Custom predicate excluding ServiceUnavailable does not retry it.
                with self.subTest(
                    case="custom_excludes_unavailable", method=method_name
                ):
                    sleep_mock.reset_mock()
                    start_index = len(self._stream_segments_for_method(suffix))
                    add_error(rpc_name, _unavailable_without_retry_info_status())
                    with self.assertRaises(ServiceUnavailable) as raised_context:
                        self._run_streaming_call(
                            snapshot, method_name, retry=custom_retry
                        )
                    segments = self._stream_segments_for_method(suffix)[start_index:]
                    self.assertEqual(len(segments), 1)
                    self.assertEqual(
                        raised_context.exception.request_id,
                        self._format_segment(segments[0]),
                    )
                    sleep_mock.assert_not_called()

    def test_read_write_transaction_pre_begin_transient_retry(self) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(SpannerServicer.StreamingRead.__name__, _resource_exhausted_status())

        def run_transaction(transaction: Any) -> tuple[list[Any], list[Any]]:
            sql_rows = list(transaction.execute_sql("select 1"))
            read_rows = list(
                transaction.read(
                    table="singers",
                    columns=["id"],
                    keyset=KeySet(all_=True),
                )
            )
            return sql_rows, read_rows

        self.spanner_service.clear_requests()
        with mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock:
            sql_rows, read_rows = self.database.run_in_transaction(
                run_transaction, transaction_tag="rw-pre-begin"
            )

        self.assertEqual(sql_rows, [[1]])
        self.assertEqual(read_rows, [[1]])
        self.assertEqual(sleep_mock.call_count, 2)
        self._assert_same_request_incrementing_attempts(
            self.database, "/ExecuteStreamingSql", expected_attempts=2
        )
        self._assert_same_request_incrementing_attempts(
            self.database, "/StreamingRead", expected_attempts=2
        )

        # Both pre-begin attempts must keep inline-begin selector, tag, and leader routing.
        sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        self.assertEqual(len(sql_requests), 2)
        for request in sql_requests:
            self.assertEqual(
                type(request.transaction)
                .pb(request.transaction)
                .WhichOneof("selector"),
                "begin",
            )
            self.assertEqual(request.request_options.transaction_tag, "rw-pre-begin")
        sql_calls = self._stream_call_details_interceptor.calls_for_method(
            "/ExecuteStreamingSql"
        )
        self.assertEqual(
            [
                metadata.get("x-goog-spanner-route-to-leader")
                for _, metadata in sql_calls
            ],
            ["true", "true"],
        )

        # Follow-up StreamingRead retries reuse the established transaction ID.
        read_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ReadRequest)
        ]
        commit_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, CommitRequest)
        ]
        self.assertEqual(len(read_requests), 2)
        self.assertEqual(len(commit_requests), 1)
        for request in read_requests:
            self.assertEqual(
                type(request.transaction)
                .pb(request.transaction)
                .WhichOneof("selector"),
                "id",
            )
            self.assertEqual(request.transaction.id, commit_requests[0].transaction_id)
            self.assertEqual(request.request_options.transaction_tag, "rw-pre-begin")
        read_calls = self._stream_call_details_interceptor.calls_for_method(
            "/StreamingRead"
        )
        self.assertEqual(
            [
                metadata.get("x-goog-spanner-route-to-leader")
                for _, metadata in read_calls
            ],
            ["true", "true"],
        )

    def test_read_write_transaction_mid_stream_transient_retry(self) -> None:
        sql = "select id, payload from rw_midstream_docs"
        partials = _make_partial_result_sets(
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [
                {"values": ["1", "hello world"], "resume_token": b"tok-rw-1"},
                {"values": ["2", "abcdef"], "last": True},
            ],
        )
        partials[0].precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"precommit-1", seq_num=1
        )
        partials[1].precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"precommit-2", seq_num=2
        )
        add_execute_streaming_sql_results(sql, partials)
        add_execute_streaming_sql_error(sql, 1, _resource_exhausted_status())

        def run_transaction(transaction: Any) -> list[Any]:
            return list(transaction.execute_sql(sql))

        self.spanner_service.clear_requests()
        with mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock:
            rows = self.database.run_in_transaction(
                run_transaction, transaction_tag="rw-mid-stream"
            )

        self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
        sleep_mock.assert_called_once_with(0.1)
        self._assert_same_request_incrementing_attempts(
            self.database, "/ExecuteStreamingSql", expected_attempts=2
        )

        # Attempt 1 begins inline; attempt 2 resumes with transaction.id + resume_token.
        sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        commit_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, CommitRequest)
        ]
        self.assertEqual(len(sql_requests), 2)
        self.assertEqual(len(commit_requests), 1)
        self.assertEqual(
            type(sql_requests[0].transaction)
            .pb(sql_requests[0].transaction)
            .WhichOneof("selector"),
            "begin",
        )
        self.assertEqual(sql_requests[0].resume_token, b"")
        self.assertEqual(
            type(sql_requests[1].transaction)
            .pb(sql_requests[1].transaction)
            .WhichOneof("selector"),
            "id",
        )
        self.assertEqual(
            sql_requests[1].transaction.id, commit_requests[0].transaction_id
        )
        self.assertEqual(sql_requests[1].resume_token, b"tok-rw-1")
        if is_multiplexed_enabled(TransactionType.READ_WRITE):
            self.assertEqual(
                commit_requests[0].precommit_token.precommit_token, b"precommit-2"
            )
            self.assertEqual(commit_requests[0].precommit_token.seq_num, 2)
        for request in sql_requests:
            self.assertEqual(request.request_options.transaction_tag, "rw-mid-stream")
        sql_calls = self._stream_call_details_interceptor.calls_for_method(
            "/ExecuteStreamingSql"
        )
        self.assertEqual(
            [
                metadata.get("x-goog-spanner-route-to-leader")
                for _, metadata in sql_calls
            ],
            ["true", "true"],
        )

    def test_read_write_transaction_aborted_propagates_to_run_in_transaction(
        self,
    ) -> None:
        add_select1_result()
        add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())

        def run_transaction(transaction: Any) -> list[Any]:
            return list(transaction.execute_sql("select 1"))

        with mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock:
            rows = self.database.run_in_transaction(run_transaction)

        self.assertEqual(rows, [[1]])
        # Aborted is NOT retried inside streaming retry; run_in_transaction starts a
        # brand-new logical request with a higher nth_request and attempt=1.
        sleep_mock.assert_not_called()
        segments = self._stream_segments_for_method("/ExecuteStreamingSql")
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0][5], 1)
        self.assertEqual(segments[1][5], 1)
        self.assertGreater(segments[1][4], segments[0][4])

    def test_mid_stream_chunked_value_hold_back_and_chunked_array_retry(self) -> None:
        sql_string = "select id, text from chunked_holdback_str"
        string_partials = _make_partial_result_sets(
            [("id", TypeCode.INT64), ("text", TypeCode.STRING)],
            [
                {
                    "values": ["1", "hel"],
                    "chunked_value": True,
                    "resume_token": b"tok-str-1",
                },
                {"values": ["lo "], "chunked_value": True},
                {"values": ["world"], "last": True},
            ],
        )
        add_execute_streaming_sql_results(sql_string, string_partials)

        sql_array = "select id, tags from chunked_holdback_arr"
        add_execute_streaming_sql_results(sql_array, _make_chunked_array_partials())

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            # (a) 3-chunk string: chunk 0 has resume_token (flushed into _pending_chunk),
            # chunk 1 has no token (held back in item_buffer), then UNAVAILABLE hits.
            with self.subTest(case="chunked_string_hold_back"):
                self.spanner_service.clear_requests()
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_execute_streaming_sql_error(
                    sql_string, 2, _unavailable_without_retry_info_status()
                )
                rows = list(snapshot.execute_sql(sql_string))
                self.assertEqual(rows, [[1, "hello world"]])
                self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
                self._assert_same_request_incrementing_attempts(
                    self.database,
                    "/ExecuteStreamingSql",
                    expected_attempts=2,
                    start_index=start_index,
                )
                sql_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, ExecuteSqlRequest)
                ]
                self.assertEqual(
                    [request.resume_token for request in sql_requests],
                    [b"", b"tok-str-1"],
                )

            # (b) 3-chunk ARRAY<STRING> with resume_token + held-back chunk + retry.
            with self.subTest(case="chunked_array_hold_back"):
                sleep_mock.reset_mock()
                self.spanner_service.clear_requests()
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_execute_streaming_sql_error(
                    sql_array, 2, _resource_exhausted_status()
                )
                rows = list(snapshot.execute_sql(sql_array))
                self.assertEqual(rows, [[1, ["tag1", "tag2-part", "tag3-end", "tag4"]]])
                sleep_mock.assert_called_once_with(0.1)
                self._assert_same_request_incrementing_attempts(
                    self.database,
                    "/ExecuteStreamingSql",
                    expected_attempts=2,
                    start_index=start_index,
                )
                sql_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, ExecuteSqlRequest)
                ]
                self.assertEqual(
                    [request.resume_token for request in sql_requests],
                    [b"", b"tok-arr-1"],
                )

    def test_mid_stream_buffer_overflow_after_token_and_during_chunked_value(
        self,
    ) -> None:
        # (a) Receive resume_token on chunk 0, then 513 tokenless chunks exceed buffer limit.
        sql_after_token = "select id from buffer_overflow_after_token"
        after_token_specs = [{"values": ["0"], "resume_token": b"tok-0"}]
        after_token_specs.extend(
            {"values": [str(index)]} for index in range(1, _MAX_BUFFERED_CHUNKS + 2)
        )
        add_execute_streaming_sql_results(
            sql_after_token,
            _make_partial_result_sets([("id", TypeCode.INT64)], after_token_specs),
        )

        # (b) 513 tokenless chunked_value=True partials exceed buffer limit mid-value.
        sql_mid_chunk = "select id, payload from buffer_overflow_mid_chunked"
        mid_chunk_specs = [{"values": ["1", "a"], "chunked_value": True}]
        mid_chunk_specs.extend(
            {"values": ["a"], "chunked_value": True}
            for _ in range(_MAX_BUFFERED_CHUNKS)
        )
        add_execute_streaming_sql_results(
            sql_mid_chunk,
            _make_partial_result_sets(
                [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
                mid_chunk_specs,
            ),
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            with self.subTest(case="overflow_after_initial_token"):
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_execute_streaming_sql_error(
                    sql_after_token,
                    _MAX_BUFFERED_CHUNKS + 2,
                    _unavailable_without_retry_info_status(),
                )
                collected_rows: list[Any] = []
                with self.assertRaises(ServiceUnavailable) as raised_context:
                    for row in snapshot.execute_sql(sql_after_token):
                        collected_rows.append(row)
                self.assertEqual(
                    collected_rows,
                    [[index] for index in range(_MAX_BUFFERED_CHUNKS + 2)],
                )
                segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                    start_index:
                ]
                self.assertEqual(len(segments), 1)
                self.assertEqual(segments[0][5], 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(segments[0]),
                )

            with self.subTest(case="overflow_during_chunked_value"):
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_execute_streaming_sql_error(
                    sql_mid_chunk,
                    _MAX_BUFFERED_CHUNKS + 1,
                    _unavailable_without_retry_info_status(),
                )
                with self.assertRaises(ServiceUnavailable) as raised_context:
                    list(snapshot.execute_sql(sql_mid_chunk))
                segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                    start_index:
                ]
                self.assertEqual(len(segments), 1)
                self.assertEqual(segments[0][5], 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(segments[0]),
                )

        sleep_mock.assert_not_called()

    def test_mid_stream_failure_followed_by_reconnect_handshake_failure_recovers(
        self,
    ) -> None:
        sql = "select id, payload from reconnect_failure_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id, payload FROM reconnect_singers",
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            with self.subTest(method="execute_sql"):
                self.spanner_service.clear_requests()
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                # Attempt 1 fails mid-stream after emitting resume_token;
                # Attempt 2 fails immediately on reconnect handshake;
                # Attempt 3 succeeds using the preserved resume_token.
                add_execute_streaming_sql_error(
                    sql, 3, _unavailable_without_retry_info_status()
                )
                add_execute_streaming_sql_error(sql, 0, _resource_exhausted_status())
                rows = list(snapshot.execute_sql(sql))
                self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                self._assert_gapic_backoff_delays(
                    sleep_mock, expected_count=2, server_delays={1: 0.1}
                )
                self._assert_same_request_incrementing_attempts(
                    self.database,
                    "/ExecuteStreamingSql",
                    expected_attempts=3,
                    start_index=start_index,
                )
                sql_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, ExecuteSqlRequest)
                ]
                self.assertEqual(len(sql_requests), 3)
                self.assertEqual(sql_requests[0].resume_token, b"")
                self.assertNotEqual(sql_requests[1].resume_token, b"")
                self.assertEqual(
                    sql_requests[1].resume_token, sql_requests[2].resume_token
                )

            with self.subTest(method="read"):
                sleep_mock.reset_mock()
                self.spanner_service.clear_requests()
                start_index = len(self._stream_segments_for_method("/StreamingRead"))
                add_streaming_read_error(
                    "reconnect_singers",
                    ["id", "payload"],
                    3,
                    _unavailable_without_retry_info_status(),
                )
                add_streaming_read_error(
                    "reconnect_singers",
                    ["id", "payload"],
                    0,
                    _resource_exhausted_status(),
                )
                rows = list(
                    snapshot.read(
                        table="reconnect_singers",
                        columns=["id", "payload"],
                        keyset=KeySet(all_=True),
                    )
                )
                self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                self._assert_gapic_backoff_delays(
                    sleep_mock, expected_count=2, server_delays={1: 0.1}
                )
                self._assert_same_request_incrementing_attempts(
                    self.database,
                    "/StreamingRead",
                    expected_attempts=3,
                    start_index=start_index,
                )
                read_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, ReadRequest)
                ]
                self.assertEqual(len(read_requests), 3)
                self.assertEqual(read_requests[0].resume_token, b"")
                self.assertNotEqual(read_requests[1].resume_token, b"")
                self.assertEqual(
                    read_requests[1].resume_token, read_requests[2].resume_token
                )

    def test_server_retry_info_honored_and_exceeds_timeout(self) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            for method_name, rpc_name, suffix in (
                (
                    "execute_sql",
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    "/ExecuteStreamingSql",
                ),
                ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
            ):
                # (a) Structured grpc-status-details-bin RetryInfo (2.5s) is honored.
                with self.subTest(case="structured_retry_info", method=method_name):
                    sleep_mock.reset_mock()
                    start_index = len(self._stream_segments_for_method(suffix))
                    add_error(
                        rpc_name,
                        _status_with_structured_retry_info(
                            code_pb2.RESOURCE_EXHAUSTED,
                            "overloaded",
                            seconds=2,
                            nanos=500_000_000,
                        ),
                    )
                    rows = self._run_streaming_call(snapshot, method_name)
                    self.assertEqual(rows, [[1]])
                    sleep_mock.assert_called_once_with(2.5)
                    self._assert_same_request_incrementing_attempts(
                        self.database,
                        suffix,
                        expected_attempts=2,
                        start_index=start_index,
                    )

                # (b) Legacy google.rpc.retryinfo-bin metadata RetryInfo (1.25s) is honored.
                with self.subTest(case="metadata_retry_info", method=method_name):
                    sleep_mock.reset_mock()
                    start_index = len(self._stream_segments_for_method(suffix))
                    add_error(
                        rpc_name,
                        _status_with_metadata_retry_info(
                            code_pb2.UNAVAILABLE,
                            "unavailable with retry info",
                            seconds=1,
                            nanos=250_000_000,
                        ),
                    )
                    rows = self._run_streaming_call(snapshot, method_name)
                    self.assertEqual(rows, [[1]])
                    sleep_mock.assert_called_once_with(1.25)
                    self._assert_same_request_incrementing_attempts(
                        self.database,
                        suffix,
                        expected_attempts=2,
                        start_index=start_index,
                    )

                # (c) RetryInfo delay exceeding timeout fails fast with RetryError and 0 sleeps.
                with self.subTest(
                    case="retry_info_exceeds_timeout", method=method_name
                ):
                    sleep_mock.reset_mock()
                    start_index = len(self._stream_segments_for_method(suffix))
                    add_error(
                        rpc_name,
                        _status_with_structured_retry_info(
                            code_pb2.RESOURCE_EXHAUSTED,
                            "wait too long",
                            seconds=15,
                        ),
                    )
                    with self.assertRaisesRegex(
                        RetryError, r"Timeout of 10\.0s exceeded"
                    ) as raised_context:
                        self._run_streaming_call(snapshot, method_name, timeout=10.0)
                    sleep_mock.assert_not_called()
                    segments = self._stream_segments_for_method(suffix)[start_index:]
                    self.assertEqual(len(segments), 1)
                    self.assertEqual(
                        raised_context.exception.cause.request_id,
                        self._format_segment(segments[0]),
                    )

    def test_server_retry_info_fallbacks_capping_and_non_retryable(self) -> None:
        add_select1_result()
        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            # (a) Malformed, negative, or zero RetryInfo falls back cleanly to backoff.
            for label, bad_status in (
                (
                    "malformed_bytes",
                    _status_with_malformed_retry_info(
                        code_pb2.UNAVAILABLE, "malformed retry info"
                    ),
                ),
                (
                    "negative_duration",
                    _status_with_structured_retry_info(
                        code_pb2.UNAVAILABLE, "negative retry info", seconds=-5
                    ),
                ),
                (
                    "zero_duration",
                    _status_with_structured_retry_info(
                        code_pb2.UNAVAILABLE, "zero retry info", seconds=0
                    ),
                ),
            ):
                with self.subTest(case=label):
                    sleep_mock.reset_mock()
                    add_error(SpannerServicer.ExecuteStreamingSql.__name__, bad_status)
                    rows = list(snapshot.execute_sql("select 1"))
                    self.assertEqual(rows, [[1]])
                    self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)

            # (e) Huge RetryInfo is clamped to max backoff (32.0s) before deadline check:
            # sleeps 32.0s when timeout=60.0s, and fails fast when timeout=20.0s.
            with self.subTest(case="retry_info_capped_at_maximum_within_timeout"):
                sleep_mock.reset_mock()
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    _status_with_structured_retry_info(
                        code_pb2.RESOURCE_EXHAUSTED,
                        "long server delay",
                        seconds=120,
                    ),
                )
                rows = list(snapshot.execute_sql("select 1", timeout=60.0))
                self.assertEqual(rows, [[1]])
                sleep_mock.assert_called_once_with(32.0)

            with self.subTest(case="retry_info_capped_delay_exceeds_short_timeout"):
                sleep_mock.reset_mock()
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    _status_with_structured_retry_info(
                        code_pb2.RESOURCE_EXHAUSTED,
                        "long server delay",
                        seconds=120,
                    ),
                )
                with self.assertRaisesRegex(RetryError, r"Timeout of 20\.0s exceeded"):
                    list(snapshot.execute_sql("select 1", timeout=20.0))
                sleep_mock.assert_not_called()

            # (f) Non-retryable Aborted carrying RetryInfo still propagates immediately.
            with self.subTest(case="non_retryable_with_retry_info"):
                sleep_mock.reset_mock()
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    _status_with_structured_retry_info(
                        code_pb2.ABORTED, "aborted with retry info", seconds=1
                    ),
                )
                with self.assertRaises(Aborted) as raised_context:
                    list(snapshot.execute_sql("select 1"))
                sleep_mock.assert_not_called()
                segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                    start_index:
                ]
                self.assertEqual(len(segments), 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(segments[0]),
                )

    def test_early_consumer_break_and_one_failure_after_retry_stops_stream(
        self,
    ) -> None:
        sql = "select id, payload from early_close_after_retry_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "row-one"), ("2", "row-two"), ("3", "row-three")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_select1_result()

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            # Trigger a mid-stream retry before row 2, then break out early
            # before row 3 and close the active resumed stream cleanly.
            add_execute_streaming_sql_error(
                sql, 2, _unavailable_without_retry_info_status()
            )
            result_set = snapshot.execute_sql(sql)
            collected: list[Any] = []
            for row in result_set:
                collected.append(row)
                if len(collected) == 2:
                    break
            result_set._close()
            self.assertEqual(collected, [[1, "row-one"], [2, "row-two"]])
            self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)

            # one() raises ValueError on multi-row result after a retry and
            # leaves the snapshot usable for a follow-up query.
            sleep_mock.reset_mock()
            add_execute_streaming_sql_error(
                sql, 2, _unavailable_without_retry_info_status()
            )
            with self.assertRaisesRegex(ValueError, "Expected one result; got more"):
                snapshot.execute_sql(sql).one()
            self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
            self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])

    def test_retry_error_escapes_run_in_transaction_and_reuses_session(self) -> None:
        add_select1_result()
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )

        def run_transaction(transaction: Any) -> list[Any]:
            return list(transaction.execute_sql("select 1", timeout=10.0))

        with (
            mock.patch(
                "google.cloud.spanner_v1._retry.exponential_sleep_generator",
                return_value=iter([0.0, 20.0]),
            ),
            mock.patch("google.cloud.spanner_v1._retry._sleep"),
            self.assertRaisesRegex(RetryError, r"Timeout of 10\.0s exceeded"),
        ):
            self.database.run_in_transaction(run_transaction)

        # Follow-up read-write transaction succeeds cleanly on the same database.
        rows = self.database.run_in_transaction(run_transaction)
        self.assertEqual(rows, [[1]])

    def test_concurrent_queries_sharing_retry_policy_remain_isolated(self) -> None:
        sql_a = "select id from concurrent_shared_a"
        sql_b = "select id from concurrent_shared_b"
        add_multi_column_result(sql_a, [("id", TypeCode.INT64)], [("101",)])
        add_multi_column_result(sql_b, [("id", TypeCode.INT64)], [("202",)])
        add_execute_streaming_sql_error(
            sql_a, 0, _unavailable_without_retry_info_status()
        )
        add_execute_streaming_sql_error(
            sql_b, 0, _unavailable_without_retry_info_status()
        )

        shared_retry = Retry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.1,
            maximum=1.0,
            multiplier=2.0,
            timeout=30.0,
        )
        sleep_barrier = threading.Barrier(2, timeout=5.0)

        def synchronized_sleep(seconds: float) -> None:
            del seconds
            sleep_barrier.wait()

        with (
            mock.patch(
                "google.cloud.spanner_v1._retry._sleep",
                side_effect=synchronized_sleep,
            ) as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
            ThreadPoolExecutor(max_workers=2) as executor,
        ):
            snapshot.begin()
            future_a = executor.submit(
                lambda: list(snapshot.execute_sql(sql_a, retry=shared_retry))
            )
            future_b = executor.submit(
                lambda: list(snapshot.execute_sql(sql_b, retry=shared_retry))
            )
            try:
                self.assertEqual(future_a.result(timeout=5.0), [[101]])
                self.assertEqual(future_b.result(timeout=5.0), [[202]])
            except (FuturesTimeoutError, threading.BrokenBarrierError) as exception:
                self.fail(
                    f"Concurrent streaming queries timed out (DEADLOCK): {exception}"
                )
        self.assertEqual(sleep_mock.call_count, 2)

    def test_execute_partitioned_dml_mid_stream_retry_and_shrinking_timeout(
        self,
    ) -> None:
        pdml_sql = "DELETE FROM singers WHERE active = false"
        add_execute_streaming_sql_results(
            pdml_sql,
            [
                PartialResultSet(resume_token=b"pdml-tok-1"),
                PartialResultSet(
                    stats=ResultSetStats(row_count_lower_bound=42), last=True
                ),
            ],
        )
        add_execute_streaming_sql_error(
            pdml_sql, 1, _unavailable_without_retry_info_status()
        )

        with mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock:
            row_count = self.database.execute_partitioned_dml(pdml_sql)

        self.assertEqual(row_count, 42)
        self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
        self._assert_same_request_incrementing_attempts(
            self.database, "/ExecuteStreamingSql", expected_attempts=2
        )
        self._assert_shrinking_wire_timeouts(
            "/ExecuteStreamingSql",
            expected_initial_timeout=3600.0,
            expected_attempts=2,
        )
        sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        self.assertEqual(
            [request.resume_token for request in sql_requests], [b"", b"pdml-tok-1"]
        )

    def test_execute_sql_explicit_longer_retry_not_cut_short_by_default_timeout(
        self,
    ) -> None:
        add_select1_result()
        for _ in range(3):
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _unavailable_without_retry_info_status(),
            )
        current_time = [100.0]

        def advance_clock(_seconds: float) -> None:
            current_time[0] += 2000.0

        long_retry = Retry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.25,
            maximum=1.0,
            timeout=7200.0,
        )
        with (
            mock.patch.object(
                sync_retry_module, "_sleep", side_effect=advance_clock
            ) as sleep_mock,
            mock.patch.object(
                sync_retry_module,
                "time",
                mock.Mock(wraps=time, monotonic=lambda: current_time[0]),
            ),
            mock.patch.object(datetime_helpers, "datetime", _FROZEN_DATETIME_MODULE),
            self.database.snapshot() as snapshot,
        ):
            rows = list(snapshot.execute_sql("select 1", retry=long_retry))

        self.assertEqual(rows, [[1]])
        self.assertEqual(sleep_mock.call_count, 3)
        calls = self._stream_call_details_interceptor.calls_for_method(
            "/ExecuteStreamingSql"
        )
        self.assertEqual(
            [call_timeout for call_timeout, _ in calls],
            [3600.0, 3600.0, 3600.0, 3600.0],
        )
        self.assertEqual(long_retry.timeout, 7200.0)


class TestSnapshotStreamingRetryAsync(
    _SnapshotStreamingRetryAssertionsMixin, AsyncMockServerTestBase
):
    async def asyncSetUp(self) -> None:
        await super().asyncSetUp()
        self._x_goog_request_id_interceptor = XGoogRequestIDHeaderAsyncInterceptor()
        self._stream_call_details_interceptor = _StreamCallDetailsAsyncInterceptor()

    async def get_database(self) -> Any:
        if self._database is None:
            self._database = await self.create_database(
                interceptors=[
                    self._x_goog_request_id_interceptor,
                    self._stream_call_details_interceptor,
                ]
            )
        return self._database

    async def test_async_execute_sql_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        add_select1_result()
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, _resource_exhausted_status()
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot() as snapshot:
                results = await snapshot.execute_sql("select 1")
                rows = [row async for row in results]

        self.assertEqual(rows, [[1]])
        self._assert_gapic_backoff_delays(
            sleep_mock, expected_count=3, server_delays={1: 0.1}
        )
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteStreamingSql", expected_attempts=4
        )
        self._assert_shrinking_wire_timeouts(
            "/ExecuteStreamingSql",
            expected_initial_timeout=3600.0,
            expected_attempts=4,
        )

    async def test_async_read_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        add_multi_column_result(
            "SELECT id, name FROM singers",
            [("id", TypeCode.INT64), ("name", TypeCode.STRING)],
            [("1", "Alice")],
        )
        add_error(
            SpannerServicer.StreamingRead.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(SpannerServicer.StreamingRead.__name__, _resource_exhausted_status())
        add_error(
            SpannerServicer.StreamingRead.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot() as snapshot:
                results = await snapshot.read(
                    table="singers",
                    columns=["id", "name"],
                    keyset=KeySet(all_=True),
                )
                rows = [row async for row in results]

        self.assertEqual(rows, [[1, "Alice"]])
        self._assert_gapic_backoff_delays(
            sleep_mock, expected_count=3, server_delays={1: 0.1}
        )
        self._assert_same_request_incrementing_attempts(
            database, "/StreamingRead", expected_attempts=4
        )
        self._assert_shrinking_wire_timeouts(
            "/StreamingRead",
            expected_initial_timeout=3600.0,
            expected_attempts=4,
        )

    async def test_async_mid_stream_resume_execute_sql_and_read(self) -> None:
        sql = "select id, payload from async_midstream_retry_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id, payload FROM async_midstream_singers",
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                for error_label, status in (
                    ("unavailable", _unavailable_without_retry_info_status()),
                    ("resource_exhausted", _resource_exhausted_status()),
                    ("rst_stream", internal_server_error_status("RST_STREAM")),
                ):
                    with self.subTest(method="execute_sql", error=error_label):
                        sleep_mock.reset_mock()
                        self.spanner_service.clear_requests()
                        start_index = len(
                            self._stream_segments_for_method("/ExecuteStreamingSql")
                        )
                        add_execute_streaming_sql_error(sql, 3, status)
                        results = await snapshot.execute_sql(sql)
                        rows = [row async for row in results]
                        self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                        expected_server_delays = (
                            {0: 0.1} if error_label == "resource_exhausted" else None
                        )
                        self._assert_gapic_backoff_delays(
                            sleep_mock,
                            expected_count=1,
                            server_delays=expected_server_delays,
                        )
                        self._assert_same_request_incrementing_attempts(
                            database,
                            "/ExecuteStreamingSql",
                            expected_attempts=2,
                            start_index=start_index,
                        )
                        sql_requests = [
                            request
                            for request in self.spanner_service.requests
                            if isinstance(request, ExecuteSqlRequest)
                        ]
                        self.assertEqual(len(sql_requests), 2)
                        self.assertEqual(sql_requests[0].resume_token, b"")
                        self.assertNotEqual(sql_requests[1].resume_token, b"")

                    with self.subTest(method="read", error=error_label):
                        sleep_mock.reset_mock()
                        self.spanner_service.clear_requests()
                        start_index = len(
                            self._stream_segments_for_method("/StreamingRead")
                        )
                        add_streaming_read_error(
                            "async_midstream_singers", ["id", "payload"], 3, status
                        )
                        results = await snapshot.read(
                            table="async_midstream_singers",
                            columns=["id", "payload"],
                            keyset=KeySet(all_=True),
                        )
                        rows = [row async for row in results]
                        self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                        expected_server_delays = (
                            {0: 0.1} if error_label == "resource_exhausted" else None
                        )
                        self._assert_gapic_backoff_delays(
                            sleep_mock,
                            expected_count=1,
                            server_delays=expected_server_delays,
                        )
                        self._assert_same_request_incrementing_attempts(
                            database,
                            "/StreamingRead",
                            expected_attempts=2,
                            start_index=start_index,
                        )
                        read_requests = [
                            request
                            for request in self.spanner_service.requests
                            if isinstance(request, ReadRequest)
                        ]
                        self.assertEqual(len(read_requests), 2)
                        self.assertEqual(read_requests[0].resume_token, b"")
                        self.assertNotEqual(read_requests[1].resume_token, b"")

    async def test_async_execute_sql_and_read_retry_disabled_and_non_retryable_errors(
        self,
    ) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                for retry_sentinel in (None, False):
                    for method_name, rpc_name, suffix in (
                        (
                            "execute_sql",
                            SpannerServicer.ExecuteStreamingSql.__name__,
                            "/ExecuteStreamingSql",
                        ),
                        (
                            "read",
                            SpannerServicer.StreamingRead.__name__,
                            "/StreamingRead",
                        ),
                    ):
                        with self.subTest(method=method_name, retry=retry_sentinel):
                            start_index = len(self._stream_segments_for_method(suffix))
                            add_error(
                                rpc_name, _unavailable_without_retry_info_status()
                            )
                            with self.assertRaises(
                                ServiceUnavailable
                            ) as raised_context:
                                await self._run_streaming_call(
                                    snapshot, method_name, retry=retry_sentinel
                                )
                            segments = self._stream_segments_for_method(suffix)[
                                start_index:
                            ]
                            self.assertEqual(len(segments), 1)
                            self.assertEqual(segments[0][5], 1)
                            self.assertEqual(
                                raised_context.exception.request_id,
                                self._format_segment(segments[0]),
                            )

                non_retryable_cases = (
                    ("invalid_argument", invalid_argument_status(), InvalidArgument),
                    (
                        "deadline_exceeded",
                        deadline_exceeded_status(),
                        DeadlineExceeded,
                    ),
                    ("aborted", aborted_status(), Aborted),
                    (
                        "permanent_internal",
                        internal_server_error_status("permanent failure"),
                        InternalServerError,
                    ),
                    (
                        "resource_exhausted_without_retry_info",
                        _resource_exhausted_without_retry_info_status(),
                        ResourceExhausted,
                    ),
                    (
                        "resource_exhausted_zero_retry_info",
                        _status_with_structured_retry_info(
                            code_pb2.RESOURCE_EXHAUSTED, "zero delay", seconds=0
                        ),
                        ResourceExhausted,
                    ),
                )
                for method_name, rpc_name, suffix in (
                    (
                        "execute_sql",
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        "/ExecuteStreamingSql",
                    ),
                    ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
                ):
                    for label, status, expected_exception in non_retryable_cases:
                        with self.subTest(method=method_name, error=label):
                            start_index = len(self._stream_segments_for_method(suffix))
                            add_error(rpc_name, status)
                            with self.assertRaises(
                                expected_exception
                            ) as raised_context:
                                await self._run_streaming_call(snapshot, method_name)
                            segments = self._stream_segments_for_method(suffix)[
                                start_index:
                            ]
                            self.assertEqual(len(segments), 1)
                            self.assertEqual(segments[0][5], 1)
                            self.assertEqual(
                                raised_context.exception.request_id,
                                self._format_segment(segments[0]),
                            )

        sleep_mock.assert_not_called()

    async def test_async_transient_then_non_retryable_and_mid_stream_non_retryable(
        self,
    ) -> None:
        sql = "select id, payload from async_mixed_error_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id, payload FROM async_mixed_singers",
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                for method_name, rpc_name, suffix in (
                    (
                        "execute_sql",
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        "/ExecuteStreamingSql",
                    ),
                    ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
                ):
                    with self.subTest(case="mixed_sequence", method=method_name):
                        sleep_mock.reset_mock()
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(rpc_name, _unavailable_without_retry_info_status())
                        add_error(rpc_name, invalid_argument_status())
                        with self.assertRaises(InvalidArgument) as raised_context:
                            await self._run_streaming_call(
                                snapshot,
                                method_name,
                                sql=sql,
                                table="async_mixed_singers",
                                columns=["id", "payload"],
                            )
                        segments = self._assert_same_request_incrementing_attempts(
                            database,
                            suffix,
                            expected_attempts=2,
                            start_index=start_index,
                        )
                        self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
                        self.assertEqual(
                            raised_context.exception.request_id,
                            self._format_segment(segments[1]),
                        )

                sleep_mock.reset_mock()
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_execute_streaming_sql_error(
                    sql, 3, internal_server_error_status("mid-stream permanent bug")
                )
                with self.assertRaisesRegex(
                    InternalServerError, "mid-stream permanent bug"
                ) as raised_context:
                    results = await snapshot.execute_sql(sql)
                    _ = [row async for row in results]
                segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                    start_index:
                ]
                self.assertEqual(len(segments), 1)
                self.assertEqual(segments[0][5], 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(segments[0]),
                )
                sleep_mock.assert_not_called()

    async def _run_streaming_call(
        self,
        snapshot: Any,
        method_name: str,
        *,
        sql: str = "select 1",
        table: str = "singers",
        columns: Optional[list[str]] = None,
        **kwargs: Any,
    ) -> list[Any]:
        if method_name == "execute_sql":
            results = await snapshot.execute_sql(sql, **kwargs)
        else:
            results = await snapshot.read(
                table=table,
                columns=columns or ["id"],
                keyset=KeySet(all_=True),
                **kwargs,
            )
        return [row async for row in results]

    async def test_async_timeout_exhaustion_and_mid_stream_deadline_on_wire(
        self,
    ) -> None:
        add_select1_result()
        sql_multi = "select id, payload from async_timeout_midstream_docs"
        add_multi_column_result(
            sql_multi,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )
        database = await self.get_database()

        async with database.snapshot(multi_use=True) as snapshot:
            await snapshot.begin()
            for method_name, rpc_name, suffix in (
                (
                    "execute_sql",
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    "/ExecuteStreamingSql",
                ),
                ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
            ):
                with self.subTest(case="explicit_timeout_10", method=method_name):
                    add_error(rpc_name, _unavailable_without_retry_info_status())
                    add_error(rpc_name, _unavailable_without_retry_info_status())
                    start_index = len(self._stream_segments_for_method(suffix))
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(suffix)
                    )

                    with (
                        mock.patch(
                            "google.cloud.spanner_v1._async._retry.exponential_sleep_generator",
                            return_value=iter([0.0, 20.0]),
                        ),
                        mock.patch(
                            "google.cloud.spanner_v1._async._retry._sleep",
                            new_callable=mock.AsyncMock,
                        ) as sleep_mock,
                        self.assertRaisesRegex(
                            RetryError, r"Timeout of 10\.0s exceeded"
                        ) as raised_context,
                    ):
                        await self._run_streaming_call(
                            snapshot, method_name, timeout=10.0
                        )

                    segments = self._assert_same_request_incrementing_attempts(
                        database,
                        suffix,
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    self._assert_shrinking_wire_timeouts(
                        suffix,
                        expected_initial_timeout=10.0,
                        expected_attempts=2,
                        start_index=calls_start,
                    )
                    sleep_mock.assert_called_once_with(0.0)
                    expected_final_id = self._format_segment(segments[-1])
                    self.assertIsInstance(
                        raised_context.exception.cause, ServiceUnavailable
                    )
                    self.assertEqual(
                        raised_context.exception.cause.request_id, expected_final_id
                    )
                    self.assertIn(expected_final_id, str(raised_context.exception))

            with self.subTest(case="mid_stream_timeout_exhaustion"):
                self.spanner_service.clear_requests()
                start_index = len(
                    self._stream_segments_for_method("/ExecuteStreamingSql")
                )
                add_execute_streaming_sql_error(
                    sql_multi, 3, _unavailable_without_retry_info_status()
                )
                add_execute_streaming_sql_error(
                    sql_multi, 0, _unavailable_without_retry_info_status()
                )
                with (
                    mock.patch(
                        "google.cloud.spanner_v1._async._retry.exponential_sleep_generator",
                        return_value=iter([0.0, 20.0]),
                    ),
                    mock.patch(
                        "google.cloud.spanner_v1._async._retry._sleep",
                        new_callable=mock.AsyncMock,
                    ) as sleep_mock,
                    self.assertRaisesRegex(
                        RetryError, r"Timeout of 10\.0s exceeded"
                    ) as raised_context,
                ):
                    results = await snapshot.execute_sql(sql_multi, timeout=10.0)
                    _ = [row async for row in results]

                segments = self._assert_same_request_incrementing_attempts(
                    database,
                    "/ExecuteStreamingSql",
                    expected_attempts=2,
                    start_index=start_index,
                )
                sql_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, ExecuteSqlRequest)
                ]
                self.assertEqual(len(sql_requests), 2)
                self.assertEqual(sql_requests[0].resume_token, b"")
                self.assertNotEqual(sql_requests[1].resume_token, b"")
                sleep_mock.assert_called_once_with(0.0)
                self.assertEqual(
                    raised_context.exception.cause.request_id,
                    self._format_segment(segments[-1]),
                )

    async def test_async_retry_timeout_caps_and_timeout_decorators_on_wire(
        self,
    ) -> None:
        add_select1_result()
        database = await self.get_database()
        async with database.snapshot(multi_use=True) as snapshot:
            await snapshot.begin()
            for label, call_timeout_arg, expected_wire_timeout in (
                ("caps_default_3600", None, 3600.0),
                ("caps_explicit_30", 30.0, 30.0),
                ("enforces_when_timeout_none", "NONE", None),
            ):
                with self.subTest(case=label):
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _unavailable_without_retry_info_status(),
                    )
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _unavailable_without_retry_info_status(),
                    )
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(
                            "/ExecuteStreamingSql"
                        )
                    )
                    capped_retry = AsyncRetry(
                        predicate=lambda exception: isinstance(
                            exception, ServiceUnavailable
                        ),
                        timeout=5.0,
                    )
                    with (
                        mock.patch(
                            "google.cloud.spanner_v1._async._retry.exponential_sleep_generator",
                            return_value=iter([0.0, 10.0]),
                        ),
                        mock.patch(
                            "google.cloud.spanner_v1._async._retry._sleep",
                            new_callable=mock.AsyncMock,
                        ),
                        self.assertRaisesRegex(
                            RetryError, r"Timeout of 5\.0s exceeded"
                        ),
                    ):
                        if call_timeout_arg is None:
                            results = await snapshot.execute_sql(
                                "select 1", retry=capped_retry
                            )
                        elif call_timeout_arg == "NONE":
                            results = await snapshot.execute_sql(
                                "select 1", retry=capped_retry, timeout=None
                            )
                        else:
                            results = await snapshot.execute_sql(
                                "select 1",
                                retry=capped_retry,
                                timeout=call_timeout_arg,
                            )
                        _ = [row async for row in results]

                    calls = self._stream_call_details_interceptor.calls_for_method(
                        "/ExecuteStreamingSql"
                    )[calls_start:]
                    self.assertEqual(len(calls), 2)
                    if expected_wire_timeout is None:
                        self.assertEqual([call[0] for call in calls], [None, None])
                    else:
                        self.assertEqual(calls[0][0], expected_wire_timeout)

            for sentinel in (None, False):
                with self.subTest(case="disable_timeout", timeout=sentinel):
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(
                            "/ExecuteStreamingSql"
                        )
                    )
                    results = await snapshot.execute_sql("select 1", timeout=sentinel)
                    rows = [row async for row in results]
                    self.assertEqual(rows, [[1]])
                    calls = self._stream_call_details_interceptor.calls_for_method(
                        "/ExecuteStreamingSql"
                    )[calls_start:]
                    self.assertEqual([call[0] for call in calls], [None])

            for label, timeout_decorator, expected_wire_timeouts in (
                (
                    "exponential",
                    ExponentialTimeout(
                        initial=2.0, maximum=10.0, multiplier=2.0, deadline=30.0
                    ),
                    [2.0, 4.0],
                ),
                ("constant", ConstantTimeout(timeout=5.0), [5.0, 5.0]),
            ):
                with self.subTest(case=label):
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _unavailable_without_retry_info_status(),
                    )
                    calls_start = len(
                        self._stream_call_details_interceptor.calls_for_method(
                            "/ExecuteStreamingSql"
                        )
                    )
                    with mock.patch(
                        "google.cloud.spanner_v1._async._retry._sleep",
                        new_callable=mock.AsyncMock,
                    ):
                        results = await snapshot.execute_sql(
                            "select 1", timeout=timeout_decorator
                        )
                        rows = [row async for row in results]
                    self.assertEqual(rows, [[1]])
                    calls = self._stream_call_details_interceptor.calls_for_method(
                        "/ExecuteStreamingSql"
                    )[calls_start:]
                    self.assertEqual(
                        [call[0] for call in calls], expected_wire_timeouts
                    )

    async def test_async_custom_retry_policy_on_wire(self) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                for method_name, rpc_name, suffix in (
                    (
                        "execute_sql",
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        "/ExecuteStreamingSql",
                    ),
                    ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
                ):
                    with self.subTest(
                        case="custom_matches_deadline", method=method_name
                    ):
                        sleep_mock.reset_mock()
                        observed_errors: list[Exception] = []
                        custom_retry = AsyncRetry(
                            predicate=lambda exception: isinstance(
                                exception, DeadlineExceeded
                            ),
                            initial=0.1,
                            maximum=1.0,
                            multiplier=2.0,
                            timeout=10.0,
                            on_error=observed_errors.append,
                        )
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(rpc_name, deadline_exceeded_status())
                        rows = await self._run_streaming_call(
                            snapshot, method_name, retry=custom_retry
                        )

                        self.assertEqual(rows, [[1]])
                        sleep_mock.assert_called_once()
                        self.assertEqual(len(observed_errors), 1)
                        self.assertIsInstance(observed_errors[0], DeadlineExceeded)
                        segments = self._assert_same_request_incrementing_attempts(
                            database,
                            suffix,
                            expected_attempts=2,
                            start_index=start_index,
                        )
                        self.assertEqual(
                            observed_errors[0].request_id,
                            self._format_segment(segments[0]),
                        )

                    with self.subTest(
                        case="custom_excludes_unavailable", method=method_name
                    ):
                        sleep_mock.reset_mock()
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(rpc_name, _unavailable_without_retry_info_status())
                        with self.assertRaises(ServiceUnavailable) as raised_context:
                            await self._run_streaming_call(
                                snapshot, method_name, retry=custom_retry
                            )
                        segments = self._stream_segments_for_method(suffix)[
                            start_index:
                        ]
                        self.assertEqual(len(segments), 1)
                        self.assertEqual(
                            raised_context.exception.request_id,
                            self._format_segment(segments[0]),
                        )
                        sleep_mock.assert_not_called()

    async def test_async_read_write_transaction_pre_begin_transient_retry(
        self,
    ) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(SpannerServicer.StreamingRead.__name__, _resource_exhausted_status())

        async def run_transaction(transaction: Any) -> tuple[list[Any], list[Any]]:
            sql_results = await transaction.execute_sql("select 1")
            sql_rows = [row async for row in sql_results]
            read_results = await transaction.read(
                table="singers",
                columns=["id"],
                keyset=KeySet(all_=True),
            )
            read_rows = [row async for row in read_results]
            return sql_rows, read_rows

        database = await self.get_database()
        self.spanner_service.clear_requests()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            sql_rows, read_rows = await database.run_in_transaction(
                run_transaction, transaction_tag="rw-pre-begin"
            )

        self.assertEqual(sql_rows, [[1]])
        self.assertEqual(read_rows, [[1]])
        self.assertEqual(sleep_mock.call_count, 2)
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteStreamingSql", expected_attempts=2
        )
        self._assert_same_request_incrementing_attempts(
            database, "/StreamingRead", expected_attempts=2
        )

        sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        self.assertEqual(len(sql_requests), 2)
        for request in sql_requests:
            self.assertEqual(
                type(request.transaction)
                .pb(request.transaction)
                .WhichOneof("selector"),
                "begin",
            )
            self.assertEqual(request.request_options.transaction_tag, "rw-pre-begin")
        sql_calls = self._stream_call_details_interceptor.calls_for_method(
            "/ExecuteStreamingSql"
        )
        self.assertEqual(
            [
                metadata.get("x-goog-spanner-route-to-leader")
                for _, metadata in sql_calls
            ],
            ["true", "true"],
        )

        read_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ReadRequest)
        ]
        commit_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, CommitRequest)
        ]
        self.assertEqual(len(read_requests), 2)
        self.assertEqual(len(commit_requests), 1)
        for request in read_requests:
            self.assertEqual(
                type(request.transaction)
                .pb(request.transaction)
                .WhichOneof("selector"),
                "id",
            )
            self.assertEqual(request.transaction.id, commit_requests[0].transaction_id)
            self.assertEqual(request.request_options.transaction_tag, "rw-pre-begin")
        read_calls = self._stream_call_details_interceptor.calls_for_method(
            "/StreamingRead"
        )
        self.assertEqual(
            [
                metadata.get("x-goog-spanner-route-to-leader")
                for _, metadata in read_calls
            ],
            ["true", "true"],
        )

    async def test_async_read_write_transaction_mid_stream_transient_retry(
        self,
    ) -> None:
        sql = "select id, payload from async_rw_midstream_docs"
        partials = _make_partial_result_sets(
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [
                {"values": ["1", "hello world"], "resume_token": b"tok-rw-1"},
                {"values": ["2", "abcdef"], "last": True},
            ],
        )
        partials[0].precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"precommit-1", seq_num=1
        )
        partials[1].precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"precommit-2", seq_num=2
        )
        add_execute_streaming_sql_results(sql, partials)
        add_execute_streaming_sql_error(sql, 1, _resource_exhausted_status())

        async def run_transaction(transaction: Any) -> list[Any]:
            results = await transaction.execute_sql(sql)
            return [row async for row in results]

        database = await self.get_database()
        self.spanner_service.clear_requests()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            rows = await database.run_in_transaction(
                run_transaction, transaction_tag="rw-mid-stream"
            )

        self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
        sleep_mock.assert_called_once_with(0.1)
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteStreamingSql", expected_attempts=2
        )

        sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        commit_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, CommitRequest)
        ]
        self.assertEqual(len(sql_requests), 2)
        self.assertEqual(len(commit_requests), 1)
        self.assertEqual(
            type(sql_requests[0].transaction)
            .pb(sql_requests[0].transaction)
            .WhichOneof("selector"),
            "begin",
        )
        self.assertEqual(sql_requests[0].resume_token, b"")
        self.assertEqual(
            type(sql_requests[1].transaction)
            .pb(sql_requests[1].transaction)
            .WhichOneof("selector"),
            "id",
        )
        self.assertEqual(
            sql_requests[1].transaction.id, commit_requests[0].transaction_id
        )
        self.assertEqual(sql_requests[1].resume_token, b"tok-rw-1")
        if is_multiplexed_enabled(TransactionType.READ_WRITE):
            self.assertEqual(
                commit_requests[0].precommit_token.precommit_token, b"precommit-2"
            )
            self.assertEqual(commit_requests[0].precommit_token.seq_num, 2)
        for request in sql_requests:
            self.assertEqual(request.request_options.transaction_tag, "rw-mid-stream")
        sql_calls = self._stream_call_details_interceptor.calls_for_method(
            "/ExecuteStreamingSql"
        )
        self.assertEqual(
            [
                metadata.get("x-goog-spanner-route-to-leader")
                for _, metadata in sql_calls
            ],
            ["true", "true"],
        )

    async def test_async_read_write_transaction_aborted_propagates_to_run_in_transaction(
        self,
    ) -> None:
        add_select1_result()
        add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())

        async def run_transaction(transaction: Any) -> list[Any]:
            results = await transaction.execute_sql("select 1")
            return [row async for row in results]

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            rows = await database.run_in_transaction(run_transaction)

        self.assertEqual(rows, [[1]])
        sleep_mock.assert_not_called()
        segments = self._stream_segments_for_method("/ExecuteStreamingSql")
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0][5], 1)
        self.assertEqual(segments[1][5], 1)
        self.assertGreater(segments[1][4], segments[0][4])

    async def test_async_mid_stream_chunked_value_hold_back_and_chunked_array_retry(
        self,
    ) -> None:
        sql_string = "select id, text from async_chunked_holdback_str"
        string_partials = _make_partial_result_sets(
            [("id", TypeCode.INT64), ("text", TypeCode.STRING)],
            [
                {
                    "values": ["1", "hel"],
                    "chunked_value": True,
                    "resume_token": b"tok-str-1",
                },
                {"values": ["lo "], "chunked_value": True},
                {"values": ["world"], "last": True},
            ],
        )
        add_execute_streaming_sql_results(sql_string, string_partials)

        sql_array = "select id, tags from async_chunked_holdback_arr"
        add_execute_streaming_sql_results(sql_array, _make_chunked_array_partials())

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                with self.subTest(case="chunked_string_hold_back"):
                    self.spanner_service.clear_requests()
                    start_index = len(
                        self._stream_segments_for_method("/ExecuteStreamingSql")
                    )
                    add_execute_streaming_sql_error(
                        sql_string, 2, _unavailable_without_retry_info_status()
                    )
                    results = await snapshot.execute_sql(sql_string)
                    rows = [row async for row in results]
                    self.assertEqual(rows, [[1, "hello world"]])
                    self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
                    self._assert_same_request_incrementing_attempts(
                        database,
                        "/ExecuteStreamingSql",
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    sql_requests = [
                        request
                        for request in self.spanner_service.requests
                        if isinstance(request, ExecuteSqlRequest)
                    ]
                    self.assertEqual(
                        [request.resume_token for request in sql_requests],
                        [b"", b"tok-str-1"],
                    )

                with self.subTest(case="chunked_array_hold_back"):
                    sleep_mock.reset_mock()
                    self.spanner_service.clear_requests()
                    start_index = len(
                        self._stream_segments_for_method("/ExecuteStreamingSql")
                    )
                    add_execute_streaming_sql_error(
                        sql_array, 2, _resource_exhausted_status()
                    )
                    results = await snapshot.execute_sql(sql_array)
                    rows = [row async for row in results]
                    self.assertEqual(
                        rows, [[1, ["tag1", "tag2-part", "tag3-end", "tag4"]]]
                    )
                    sleep_mock.assert_called_once_with(0.1)
                    self._assert_same_request_incrementing_attempts(
                        database,
                        "/ExecuteStreamingSql",
                        expected_attempts=2,
                        start_index=start_index,
                    )
                    sql_requests = [
                        request
                        for request in self.spanner_service.requests
                        if isinstance(request, ExecuteSqlRequest)
                    ]
                    self.assertEqual(
                        [request.resume_token for request in sql_requests],
                        [b"", b"tok-arr-1"],
                    )

    async def test_async_mid_stream_buffer_overflow_after_token_and_during_chunked_value(
        self,
    ) -> None:
        sql_after_token = "select id from async_buffer_overflow_after_token"
        after_token_specs = [{"values": ["0"], "resume_token": b"tok-0"}]
        after_token_specs.extend(
            {"values": [str(index)]} for index in range(1, _MAX_BUFFERED_CHUNKS + 2)
        )
        add_execute_streaming_sql_results(
            sql_after_token,
            _make_partial_result_sets([("id", TypeCode.INT64)], after_token_specs),
        )

        sql_mid_chunk = "select id, payload from async_buffer_overflow_mid_chunked"
        mid_chunk_specs = [{"values": ["1", "a"], "chunked_value": True}]
        mid_chunk_specs.extend(
            {"values": ["a"], "chunked_value": True}
            for _ in range(_MAX_BUFFERED_CHUNKS)
        )
        add_execute_streaming_sql_results(
            sql_mid_chunk,
            _make_partial_result_sets(
                [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
                mid_chunk_specs,
            ),
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                with self.subTest(case="overflow_after_initial_token"):
                    start_index = len(
                        self._stream_segments_for_method("/ExecuteStreamingSql")
                    )
                    add_execute_streaming_sql_error(
                        sql_after_token,
                        _MAX_BUFFERED_CHUNKS + 2,
                        _unavailable_without_retry_info_status(),
                    )
                    collected_rows: list[Any] = []
                    with self.assertRaises(ServiceUnavailable) as raised_context:
                        results = await snapshot.execute_sql(sql_after_token)
                        async for row in results:
                            collected_rows.append(row)
                    self.assertEqual(
                        collected_rows,
                        [[index] for index in range(_MAX_BUFFERED_CHUNKS + 2)],
                    )
                    segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                        start_index:
                    ]
                    self.assertEqual(len(segments), 1)
                    self.assertEqual(segments[0][5], 1)
                    self.assertEqual(
                        raised_context.exception.request_id,
                        self._format_segment(segments[0]),
                    )

                with self.subTest(case="overflow_during_chunked_value"):
                    start_index = len(
                        self._stream_segments_for_method("/ExecuteStreamingSql")
                    )
                    add_execute_streaming_sql_error(
                        sql_mid_chunk,
                        _MAX_BUFFERED_CHUNKS + 1,
                        _unavailable_without_retry_info_status(),
                    )
                    with self.assertRaises(ServiceUnavailable) as raised_context:
                        results = await snapshot.execute_sql(sql_mid_chunk)
                        _ = [row async for row in results]
                    segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                        start_index:
                    ]
                    self.assertEqual(len(segments), 1)
                    self.assertEqual(segments[0][5], 1)
                    self.assertEqual(
                        raised_context.exception.request_id,
                        self._format_segment(segments[0]),
                    )

        sleep_mock.assert_not_called()

    async def test_async_mid_stream_failure_followed_by_reconnect_handshake_failure_recovers(
        self,
    ) -> None:
        sql = "select id, payload from async_reconnect_failure_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_multi_column_result(
            "SELECT id, payload FROM async_reconnect_singers",
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "hello world"), ("2", "abcdef")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                with self.subTest(method="execute_sql"):
                    self.spanner_service.clear_requests()
                    start_index = len(
                        self._stream_segments_for_method("/ExecuteStreamingSql")
                    )
                    add_execute_streaming_sql_error(
                        sql, 3, _unavailable_without_retry_info_status()
                    )
                    add_execute_streaming_sql_error(
                        sql, 0, _resource_exhausted_status()
                    )
                    results = await snapshot.execute_sql(sql)
                    rows = [row async for row in results]
                    self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                    self._assert_gapic_backoff_delays(
                        sleep_mock, expected_count=2, server_delays={1: 0.1}
                    )
                    self._assert_same_request_incrementing_attempts(
                        database,
                        "/ExecuteStreamingSql",
                        expected_attempts=3,
                        start_index=start_index,
                    )
                    sql_requests = [
                        request
                        for request in self.spanner_service.requests
                        if isinstance(request, ExecuteSqlRequest)
                    ]
                    self.assertEqual(len(sql_requests), 3)
                    self.assertEqual(sql_requests[0].resume_token, b"")
                    self.assertNotEqual(sql_requests[1].resume_token, b"")
                    self.assertEqual(
                        sql_requests[1].resume_token, sql_requests[2].resume_token
                    )

                with self.subTest(method="read"):
                    sleep_mock.reset_mock()
                    self.spanner_service.clear_requests()
                    start_index = len(
                        self._stream_segments_for_method("/StreamingRead")
                    )
                    add_streaming_read_error(
                        "async_reconnect_singers",
                        ["id", "payload"],
                        3,
                        _unavailable_without_retry_info_status(),
                    )
                    add_streaming_read_error(
                        "async_reconnect_singers",
                        ["id", "payload"],
                        0,
                        _resource_exhausted_status(),
                    )
                    results = await snapshot.read(
                        table="async_reconnect_singers",
                        columns=["id", "payload"],
                        keyset=KeySet(all_=True),
                    )
                    rows = [row async for row in results]
                    self.assertEqual(rows, [[1, "hello world"], [2, "abcdef"]])
                    self._assert_gapic_backoff_delays(
                        sleep_mock, expected_count=2, server_delays={1: 0.1}
                    )
                    self._assert_same_request_incrementing_attempts(
                        database,
                        "/StreamingRead",
                        expected_attempts=3,
                        start_index=start_index,
                    )
                    read_requests = [
                        request
                        for request in self.spanner_service.requests
                        if isinstance(request, ReadRequest)
                    ]
                    self.assertEqual(len(read_requests), 3)
                    self.assertEqual(read_requests[0].resume_token, b"")
                    self.assertNotEqual(read_requests[1].resume_token, b"")
                    self.assertEqual(
                        read_requests[1].resume_token, read_requests[2].resume_token
                    )

    async def test_async_server_retry_info_honored_and_exceeds_timeout(
        self,
    ) -> None:
        add_select1_result()
        add_multi_column_result(
            "SELECT id FROM singers",
            [("id", TypeCode.INT64)],
            [("1",)],
        )

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                for method_name, rpc_name, suffix in (
                    (
                        "execute_sql",
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        "/ExecuteStreamingSql",
                    ),
                    ("read", SpannerServicer.StreamingRead.__name__, "/StreamingRead"),
                ):
                    with self.subTest(case="structured_retry_info", method=method_name):
                        sleep_mock.reset_mock()
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(
                            rpc_name,
                            _status_with_structured_retry_info(
                                code_pb2.RESOURCE_EXHAUSTED,
                                "overloaded",
                                seconds=2,
                                nanos=500_000_000,
                            ),
                        )
                        rows = await self._run_streaming_call(snapshot, method_name)
                        self.assertEqual(rows, [[1]])
                        sleep_mock.assert_called_once_with(2.5)
                        self._assert_same_request_incrementing_attempts(
                            database,
                            suffix,
                            expected_attempts=2,
                            start_index=start_index,
                        )

                    with self.subTest(case="metadata_retry_info", method=method_name):
                        sleep_mock.reset_mock()
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(
                            rpc_name,
                            _status_with_metadata_retry_info(
                                code_pb2.UNAVAILABLE,
                                "unavailable with retry info",
                                seconds=1,
                                nanos=250_000_000,
                            ),
                        )
                        rows = await self._run_streaming_call(snapshot, method_name)
                        self.assertEqual(rows, [[1]])
                        sleep_mock.assert_called_once_with(1.25)
                        self._assert_same_request_incrementing_attempts(
                            database,
                            suffix,
                            expected_attempts=2,
                            start_index=start_index,
                        )

                    with self.subTest(
                        case="retry_info_exceeds_timeout", method=method_name
                    ):
                        sleep_mock.reset_mock()
                        start_index = len(self._stream_segments_for_method(suffix))
                        add_error(
                            rpc_name,
                            _status_with_structured_retry_info(
                                code_pb2.RESOURCE_EXHAUSTED,
                                "wait too long",
                                seconds=15,
                            ),
                        )
                        with self.assertRaisesRegex(
                            RetryError, r"Timeout of 10\.0s exceeded"
                        ) as raised_context:
                            await self._run_streaming_call(
                                snapshot, method_name, timeout=10.0
                            )
                        sleep_mock.assert_not_called()
                        segments = self._stream_segments_for_method(suffix)[
                            start_index:
                        ]
                        self.assertEqual(len(segments), 1)
                        self.assertEqual(
                            raised_context.exception.cause.request_id,
                            self._format_segment(segments[0]),
                        )

    async def test_async_server_retry_info_fallbacks_capping_and_non_retryable(
        self,
    ) -> None:
        add_select1_result()
        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                for label, bad_status in (
                    (
                        "malformed_bytes",
                        _status_with_malformed_retry_info(
                            code_pb2.UNAVAILABLE, "malformed retry info"
                        ),
                    ),
                    (
                        "negative_duration",
                        _status_with_structured_retry_info(
                            code_pb2.UNAVAILABLE, "negative retry info", seconds=-5
                        ),
                    ),
                    (
                        "zero_duration",
                        _status_with_structured_retry_info(
                            code_pb2.UNAVAILABLE, "zero retry info", seconds=0
                        ),
                    ),
                ):
                    with self.subTest(case=label):
                        sleep_mock.reset_mock()
                        add_error(
                            SpannerServicer.ExecuteStreamingSql.__name__, bad_status
                        )
                        results = await snapshot.execute_sql("select 1")
                        rows = [row async for row in results]
                        self.assertEqual(rows, [[1]])
                        self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)

                with self.subTest(case="retry_info_capped_at_maximum_within_timeout"):
                    sleep_mock.reset_mock()
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _status_with_structured_retry_info(
                            code_pb2.RESOURCE_EXHAUSTED,
                            "long server delay",
                            seconds=120,
                        ),
                    )
                    results = await snapshot.execute_sql("select 1", timeout=60.0)
                    rows = [row async for row in results]
                    self.assertEqual(rows, [[1]])
                    sleep_mock.assert_called_once_with(32.0)

                with self.subTest(case="retry_info_capped_delay_exceeds_short_timeout"):
                    sleep_mock.reset_mock()
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _status_with_structured_retry_info(
                            code_pb2.RESOURCE_EXHAUSTED,
                            "long server delay",
                            seconds=120,
                        ),
                    )
                    with self.assertRaisesRegex(
                        RetryError, r"Timeout of 20\.0s exceeded"
                    ):
                        results = await snapshot.execute_sql("select 1", timeout=20.0)
                        _ = [row async for row in results]
                    sleep_mock.assert_not_called()

                with self.subTest(case="non_retryable_with_retry_info"):
                    sleep_mock.reset_mock()
                    start_index = len(
                        self._stream_segments_for_method("/ExecuteStreamingSql")
                    )
                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        _status_with_structured_retry_info(
                            code_pb2.ABORTED, "aborted with retry info", seconds=1
                        ),
                    )
                    with self.assertRaises(Aborted) as raised_context:
                        results = await snapshot.execute_sql("select 1")
                        _ = [row async for row in results]
                    sleep_mock.assert_not_called()
                    segments = self._stream_segments_for_method("/ExecuteStreamingSql")[
                        start_index:
                    ]
                    self.assertEqual(len(segments), 1)
                    self.assertEqual(
                        raised_context.exception.request_id,
                        self._format_segment(segments[0]),
                    )

    async def test_async_early_consumer_break_and_one_failure_after_retry_stops_stream(
        self,
    ) -> None:
        sql = "select id, payload from async_early_close_after_retry_docs"
        add_multi_column_result(
            sql,
            [("id", TypeCode.INT64), ("payload", TypeCode.STRING)],
            [("1", "row-one"), ("2", "row-two"), ("3", "row-three")],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        add_select1_result()

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                add_execute_streaming_sql_error(
                    sql, 2, _unavailable_without_retry_info_status()
                )
                result_set = await snapshot.execute_sql(sql)
                collected: list[Any] = []
                async for row in result_set:
                    collected.append(row)
                    if len(collected) == 2:
                        break
                await result_set._close()
                self.assertEqual(collected, [[1, "row-one"], [2, "row-two"]])
                self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)

                sleep_mock.reset_mock()
                add_execute_streaming_sql_error(
                    sql, 2, _unavailable_without_retry_info_status()
                )
                with self.assertRaisesRegex(
                    ValueError, "Expected one result; got more"
                ):
                    result_set = await snapshot.execute_sql(sql)
                    await result_set.one()
                self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
                self.assertEqual(
                    await self._run_streaming_call(snapshot, "execute_sql"), [[1]]
                )

    async def test_async_retry_error_escapes_run_in_transaction_and_reuses_session(
        self,
    ) -> None:
        add_select1_result()
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _unavailable_without_retry_info_status(),
        )
        database = await self.get_database()

        async def run_transaction(transaction: Any) -> list[Any]:
            results = await transaction.execute_sql("select 1", timeout=10.0)
            return [row async for row in results]

        with (
            mock.patch(
                "google.cloud.spanner_v1._async._retry.exponential_sleep_generator",
                return_value=iter([0.0, 20.0]),
            ),
            mock.patch(
                "google.cloud.spanner_v1._async._retry._sleep",
                new_callable=mock.AsyncMock,
            ),
            self.assertRaisesRegex(RetryError, r"Timeout of 10\.0s exceeded"),
        ):
            await database.run_in_transaction(run_transaction)

        rows = await database.run_in_transaction(run_transaction)
        self.assertEqual(rows, [[1]])

    async def test_async_concurrent_queries_sharing_retry_policy_remain_isolated(
        self,
    ) -> None:
        sql_a = "select id from async_concurrent_shared_a"
        sql_b = "select id from async_concurrent_shared_b"
        add_multi_column_result(sql_a, [("id", TypeCode.INT64)], [("101",)])
        add_multi_column_result(sql_b, [("id", TypeCode.INT64)], [("202",)])
        add_execute_streaming_sql_error(
            sql_a, 0, _unavailable_without_retry_info_status()
        )
        add_execute_streaming_sql_error(
            sql_b, 0, _unavailable_without_retry_info_status()
        )

        shared_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.1,
            maximum=1.0,
            multiplier=2.0,
            timeout=30.0,
        )
        sleep_arrived = 0
        both_sleeping = asyncio.Event()

        async def synchronized_async_sleep(seconds: float) -> None:
            nonlocal sleep_arrived
            del seconds
            sleep_arrived += 1
            if sleep_arrived == 2:
                both_sleeping.set()
            await asyncio.wait_for(both_sleeping.wait(), timeout=5.0)

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
            side_effect=synchronized_async_sleep,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()

                async def run_query(sql: str) -> list[Any]:
                    results = await snapshot.execute_sql(sql, retry=shared_retry)
                    return [row async for row in results]

                try:
                    rows_a, rows_b = await asyncio.wait_for(
                        asyncio.gather(run_query(sql_a), run_query(sql_b)),
                        timeout=10.0,
                    )
                except asyncio.TimeoutError as exception:
                    self.fail(
                        "Concurrent async streaming queries timed out (DEADLOCK): "
                        f"{exception}"
                    )
                self.assertEqual(rows_a, [[101]])
                self.assertEqual(rows_b, [[202]])
        self.assertEqual(sleep_mock.call_count, 2)

    async def test_async_execute_partitioned_dml_mid_stream_retry_and_shrinking_timeout(
        self,
    ) -> None:
        pdml_sql = "DELETE FROM async_singers WHERE active = false"
        add_execute_streaming_sql_results(
            pdml_sql,
            [
                PartialResultSet(resume_token=b"async-pdml-tok-1"),
                PartialResultSet(
                    stats=ResultSetStats(row_count_lower_bound=42), last=True
                ),
            ],
        )
        add_execute_streaming_sql_error(
            pdml_sql, 1, _unavailable_without_retry_info_status()
        )
        database = await self.get_database()

        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            row_count = await database.execute_partitioned_dml(pdml_sql)

        self.assertEqual(row_count, 42)
        self._assert_gapic_backoff_delays(sleep_mock, expected_count=1)
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteStreamingSql", expected_attempts=2
        )
        self._assert_shrinking_wire_timeouts(
            "/ExecuteStreamingSql",
            expected_initial_timeout=3600.0,
            expected_attempts=2,
        )
        sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        self.assertEqual(
            [request.resume_token for request in sql_requests],
            [b"", b"async-pdml-tok-1"],
        )

    async def test_async_execute_sql_explicit_longer_retry_not_cut_short_by_default_timeout(
        self,
    ) -> None:
        add_select1_result()
        for _ in range(3):
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _unavailable_without_retry_info_status(),
            )
        current_time = [100.0]

        async def advance_clock(_seconds: float) -> None:
            current_time[0] += 2000.0

        long_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.25,
            maximum=1.0,
            timeout=7200.0,
        )
        database = await self.get_database()
        with (
            mock.patch.object(
                async_retry_module,
                "_sleep",
                new_callable=mock.AsyncMock,
                side_effect=advance_clock,
            ) as sleep_mock,
            mock.patch.object(
                async_retry_module,
                "time",
                mock.Mock(wraps=time, monotonic=lambda: current_time[0]),
            ),
            mock.patch.object(datetime_helpers, "datetime", _FROZEN_DATETIME_MODULE),
        ):
            async with database.snapshot() as snapshot:
                results = await snapshot.execute_sql("select 1", retry=long_retry)
                rows = [row async for row in results]

        self.assertEqual(rows, [[1]])
        self.assertEqual(sleep_mock.call_count, 3)
        calls = self._stream_call_details_interceptor.calls_for_method(
            "/ExecuteStreamingSql"
        )
        self.assertEqual(
            [call_timeout for call_timeout, _ in calls],
            [3600.0, 3600.0, 3600.0, 3600.0],
        )
        self.assertEqual(long_retry.timeout, 7200.0)
