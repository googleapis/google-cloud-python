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

from typing import Any
from unittest import mock

from google.api_core.exceptions import (
    InternalServerError,
    ResourceExhausted,
    RetryError,
    ServiceUnavailable,
)
from google.protobuf.timestamp_pb2 import Timestamp

from google.cloud.spanner_v1 import (
    BatchWriteRequest,
    BeginTransactionRequest,
    CommitRequest,
    CommitResponse,
    ExecuteSqlRequest,
    PartialResultSet,
    ResultSetStats,
)
from google.cloud.spanner_v1.request_id_header import REQ_RAND_PROCESS_ID
from tests.mockserver_tests._unary_retry_helpers import (
    _patch_async_retry_sleep,
    _patch_sync_retry_sleep,
    _TimeoutRecordingRequestIDAsyncInterceptor,
    _TimeoutRecordingRequestIDInterceptor,
    _UnaryRetryAssertionsMixin,
)
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    aborted_status,
    add_error,
    add_execute_streaming_sql_results,
    internal_server_error_status,
    resource_exhausted_status,
    unavailable_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer

PDML_SQL = "DELETE FROM Singers WHERE Active = false"


def _add_pdml_result(row_count: int = 7) -> None:
    add_execute_streaming_sql_results(
        PDML_SQL,
        [
            PartialResultSet(
                stats=ResultSetStats(row_count_lower_bound=row_count),
                last=True,
            )
        ],
    )


def _add_single_singer(target: Any) -> None:
    target.insert(
        table="Singers",
        columns=("SingerId", "FirstName"),
        values=[(1, "Marc")],
    )


class _BatchAndPdmlAssertionsMixin(_UnaryRetryAssertionsMixin):
    """Shared assertions for Batch, MutationGroups, and partitioned DML tests."""

    def _assert_single_batch_write_attempt(
        self, database: Any, sleep_mock: mock.Mock
    ) -> tuple[int, int, int, int, int, int]:
        sleep_mock.assert_not_called()
        self.assertEqual(len(self._requests_of_type(BatchWriteRequest)), 1)
        segments = self._stream_segments_for_method("/BatchWrite")
        self.assertEqual(len(segments), 1)
        self.assertEqual(
            segments[0][:4],
            (1, REQ_RAND_PROCESS_ID, database._nth_client_id, database._channel_id),
        )
        self.assertEqual(segments[0][5], 1)
        return segments[0]


class TestBatchAndPdmlUnaryRetry(_BatchAndPdmlAssertionsMixin, MockServerTestBase):
    def setUp(self) -> None:
        super().setUp()
        self._x_goog_request_id_interceptor = _TimeoutRecordingRequestIDInterceptor()

    @property
    def database(self) -> Any:
        if self._database is None:
            self._database = self.create_database(
                interceptors=[self._x_goog_request_id_interceptor]
            )
        return self._database

    def _run_batch_write_error_case(
        self,
        status: Any,
        expected_exception: type[Exception],
        expected_message: str,
    ) -> None:
        add_error(SpannerServicer.BatchWrite.__name__, status)
        with _patch_sync_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(
                expected_exception, expected_message
            ) as raised_context:
                with self.database.mutation_groups() as groups:
                    _add_single_singer(groups.group())
                    groups.batch_write()
        self.assertFalse(groups.committed)
        segment = self._assert_single_batch_write_attempt(self.database, sleep_mock)
        self.assertEqual(
            raised_context.exception.request_id, self._format_segment(segment)
        )

    def test_batch_commit_retries_transient_errors_and_shrinks_timeout(self) -> None:
        add_error(SpannerServicer.Commit.__name__, unavailable_status())
        add_error(SpannerServicer.Commit.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000000))
        )

        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            with self.database.batch() as batch:
                _add_single_singer(batch)

        self.assertIsNotNone(batch.committed)
        self._assert_gapic_backoff_delays(sleep_mock)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 4)
        for request in commit_requests:
            self.assertEqual(len(request.mutations), 1)
            self.assertTrue(
                type(request).pb(request).HasField("single_use_transaction")
            )
        self._assert_same_request_incrementing_attempts(
            self.database, "/Commit", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/Commit"), [3600.0, 3595.0, 3590.0, 3585.0]
        )

    def test_batch_commit_non_retryable_error_does_not_retry(self) -> None:
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("permanent batch commit failure"),
        )

        with _patch_sync_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(
                InternalServerError, "permanent batch commit failure"
            ) as raised_context:
                with self.database.batch() as batch:
                    _add_single_singer(batch)

        self.assertIsNone(batch.committed)
        self._assert_single_failed_attempt(
            self.database, "/Commit", 0, raised_context.exception, sleep_mock
        )

    def test_batch_commit_aborted_allocates_new_request_after_transient_retry(
        self,
    ) -> None:
        add_error(SpannerServicer.Commit.__name__, unavailable_status())
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000000))
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            mock.patch(
                "google.cloud.spanner_v1._helpers._delay_until_retry",
                return_value=None,
            ) as aborted_delay_mock,
        ):
            with self.database.batch() as batch:
                _add_single_singer(batch)

        self.assertIsNotNone(batch.committed)
        self.assertEqual(sleep_mock.call_count, 2)
        self.assertEqual(aborted_delay_mock.call_count, 1)
        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 4)
        self.assertEqual(segments[0][4], segments[1][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 2])
        self.assertGreater(segments[2][4], segments[1][4])
        self.assertEqual(segments[2][4], segments[3][4])
        self.assertEqual([segments[2][5], segments[3][5]], [1, 2])
        self.assertEqual(
            aborted_delay_mock.call_args.args[0].request_id,
            self._format_segment(segments[1]),
        )
        self.assertEqual(
            self._timeouts_for_method("/Commit"), [3600.0, 3595.0, 3600.0, 3595.0]
        )

    def test_batch_commit_retry_exhaustion_raises_retry_error(self) -> None:
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=1801.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 3600\.0s exceeded"
            ) as raised_context,
        ):
            with self.database.batch() as batch:
                _add_single_singer(batch)

        self.assertIsNone(batch.committed)
        self.assertEqual(sleep_mock.call_count, 2)
        segments = self._assert_same_request_incrementing_attempts(
            self.database, "/Commit", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/Commit"), [3600.0, 1799.0])
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    def test_execute_partitioned_dml_retries_begin_transient_errors(self) -> None:
        _add_pdml_result(row_count=7)
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(
            SpannerServicer.BeginTransaction.__name__, resource_exhausted_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            row_count = self.database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(row_count, 7)
        self._assert_gapic_backoff_delays(sleep_mock)
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 4)
        for request in begin_requests:
            self.assertTrue(
                type(request.options).pb(request.options).HasField("partitioned_dml")
            )
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 1)
        self._assert_same_request_incrementing_attempts(
            self.database, "/BeginTransaction", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/BeginTransaction"), [30.0, 25.0, 20.0, 15.0]
        )

    def test_execute_partitioned_dml_begin_non_retryable_does_not_retry(self) -> None:
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("permanent begin failure"),
        )

        with _patch_sync_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(
                InternalServerError, "permanent begin failure"
            ) as raised_context:
                self.database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(self._requests_of_type(ExecuteSqlRequest), [])
        self._assert_single_failed_attempt(
            self.database, "/BeginTransaction", 0, raised_context.exception, sleep_mock
        )

    def test_execute_partitioned_dml_begin_aborted_allocates_new_request(self) -> None:
        _add_pdml_result(row_count=7)
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(SpannerServicer.BeginTransaction.__name__, aborted_status())

        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            row_count = self.database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(row_count, 7)
        self.assertEqual(sleep_mock.call_count, 2)
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 1)
        segments = self._segments_for_method("/BeginTransaction")
        self.assertEqual(len(segments), 3)
        self.assertEqual(segments[0][4], segments[1][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 2])
        self.assertGreater(segments[2][4], segments[1][4])
        self.assertEqual(segments[2][5], 1)
        self.assertEqual(
            self._timeouts_for_method("/BeginTransaction"), [30.0, 25.0, 30.0]
        )

    def test_execute_partitioned_dml_begin_retry_exhaustion_raises_retry_error(
        self,
    ) -> None:
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())

        with (
            _patch_sync_retry_sleep(clock_step_seconds=16.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 30\.0s exceeded"
            ) as raised_context,
        ):
            self.database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(sleep_mock.call_count, 2)
        self.assertEqual(self._requests_of_type(ExecuteSqlRequest), [])
        segments = self._assert_same_request_incrementing_attempts(
            self.database, "/BeginTransaction", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/BeginTransaction"), [30.0, 14.0])
        self.assertIsInstance(raised_context.exception.cause, ServiceUnavailable)
        self.assertIn("Service unavailable.", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    def test_batch_write_succeeds_with_attempt_one(self) -> None:
        with _patch_sync_retry_sleep() as sleep_mock:
            with self.database.mutation_groups() as groups:
                _add_single_singer(groups.group())
                responses = list(groups.batch_write())

        self.assertTrue(groups.committed)
        self.assertEqual(len(responses), 2)
        self._assert_single_batch_write_attempt(self.database, sleep_mock)

    def test_batch_write_does_not_retry_internal_error(self) -> None:
        self._run_batch_write_error_case(
            internal_server_error_status("RST_STREAM"),
            InternalServerError,
            r"RST_STREAM",
        )

    def test_batch_write_does_not_retry_unavailable(self) -> None:
        self._run_batch_write_error_case(
            unavailable_status(), ServiceUnavailable, r"Service unavailable\."
        )

    def test_batch_write_does_not_retry_resource_exhausted(self) -> None:
        self._run_batch_write_error_case(
            resource_exhausted_status(), ResourceExhausted, r"Resource exhausted\."
        )


class TestBatchAndPdmlUnaryRetryAsync(
    _BatchAndPdmlAssertionsMixin, AsyncMockServerTestBase
):
    async def asyncSetUp(self) -> None:
        await super().asyncSetUp()
        self._x_goog_request_id_interceptor = (
            _TimeoutRecordingRequestIDAsyncInterceptor()
        )

    async def get_database(self) -> Any:
        if self._database is None:
            self._database = await self.create_database(
                interceptors=[self._x_goog_request_id_interceptor]
            )
        return self._database

    async def _run_batch_write_error_case(
        self,
        status: Any,
        expected_exception: type[Exception],
        expected_message: str,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.BatchWrite.__name__, status)
        # Unlike sync, async does not prefetch the first message, so the abort
        # surfaces while iterating after batch_write returns (without request_id
        # augmentation). Eager async open-time errors are covered in unit tests.
        with _patch_async_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(expected_exception, expected_message):
                async with database.mutation_groups() as groups:
                    _add_single_singer(groups.group())
                    responses = await groups.batch_write()
                    _ = [response async for response in responses]
        self._assert_single_batch_write_attempt(database, sleep_mock)

    async def test_batch_commit_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.Commit.__name__, unavailable_status())
        add_error(SpannerServicer.Commit.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000000))
        )

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            async with database.batch() as batch:
                _add_single_singer(batch)

        self.assertIsNotNone(batch.committed)
        self._assert_gapic_backoff_delays(sleep_mock)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 4)
        for request in commit_requests:
            self.assertEqual(len(request.mutations), 1)
            self.assertTrue(
                type(request).pb(request).HasField("single_use_transaction")
            )
        self._assert_same_request_incrementing_attempts(
            database, "/Commit", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/Commit"), [3600.0, 3595.0, 3590.0, 3585.0]
        )

    async def test_batch_commit_non_retryable_error_does_not_retry(self) -> None:
        database = await self.get_database()
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("permanent batch commit failure"),
        )

        with _patch_async_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(
                InternalServerError, "permanent batch commit failure"
            ) as raised_context:
                async with database.batch() as batch:
                    _add_single_singer(batch)

        self.assertIsNone(batch.committed)
        self._assert_single_failed_attempt(
            database, "/Commit", 0, raised_context.exception, sleep_mock
        )

    async def test_batch_commit_aborted_allocates_new_request_after_transient_retry(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.Commit.__name__, unavailable_status())
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000000))
        )

        with (
            _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            mock.patch(
                "google.cloud.spanner_v1._async._helpers._delay_until_retry",
                new_callable=mock.AsyncMock,
                return_value=None,
            ) as aborted_delay_mock,
        ):
            async with database.batch() as batch:
                _add_single_singer(batch)

        self.assertIsNotNone(batch.committed)
        self.assertEqual(sleep_mock.call_count, 2)
        self.assertEqual(aborted_delay_mock.call_count, 1)
        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 4)
        self.assertEqual(segments[0][4], segments[1][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 2])
        self.assertGreater(segments[2][4], segments[1][4])
        self.assertEqual(segments[2][4], segments[3][4])
        self.assertEqual([segments[2][5], segments[3][5]], [1, 2])
        self.assertEqual(
            aborted_delay_mock.call_args.args[0].request_id,
            self._format_segment(segments[1]),
        )
        self.assertEqual(
            self._timeouts_for_method("/Commit"), [3600.0, 3595.0, 3600.0, 3595.0]
        )

    async def test_batch_commit_retry_exhaustion_raises_retry_error(self) -> None:
        database = await self.get_database()
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            _patch_async_retry_sleep(clock_step_seconds=1801.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 3600\.0s exceeded"
            ) as raised_context,
        ):
            async with database.batch() as batch:
                _add_single_singer(batch)

        self.assertIsNone(batch.committed)
        self.assertEqual(sleep_mock.call_count, 2)
        segments = self._assert_same_request_incrementing_attempts(
            database, "/Commit", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/Commit"), [3600.0, 1799.0])
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    async def test_execute_partitioned_dml_retries_begin_transient_errors(self) -> None:
        database = await self.get_database()
        _add_pdml_result(row_count=7)
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(
            SpannerServicer.BeginTransaction.__name__, resource_exhausted_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            row_count = await database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(row_count, 7)
        self._assert_gapic_backoff_delays(sleep_mock)
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 4)
        for request in begin_requests:
            self.assertTrue(
                type(request.options).pb(request.options).HasField("partitioned_dml")
            )
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 1)
        self._assert_same_request_incrementing_attempts(
            database, "/BeginTransaction", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/BeginTransaction"), [30.0, 25.0, 20.0, 15.0]
        )

    async def test_execute_partitioned_dml_begin_non_retryable_does_not_retry(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("permanent begin failure"),
        )

        with _patch_async_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(
                InternalServerError, "permanent begin failure"
            ) as raised_context:
                await database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(self._requests_of_type(ExecuteSqlRequest), [])
        self._assert_single_failed_attempt(
            database, "/BeginTransaction", 0, raised_context.exception, sleep_mock
        )

    async def test_execute_partitioned_dml_begin_aborted_allocates_new_request(
        self,
    ) -> None:
        database = await self.get_database()
        _add_pdml_result(row_count=7)
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(SpannerServicer.BeginTransaction.__name__, aborted_status())

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            row_count = await database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(row_count, 7)
        self.assertEqual(sleep_mock.call_count, 2)
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 1)
        segments = self._segments_for_method("/BeginTransaction")
        self.assertEqual(len(segments), 3)
        self.assertEqual(segments[0][4], segments[1][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 2])
        self.assertGreater(segments[2][4], segments[1][4])
        self.assertEqual(segments[2][5], 1)
        self.assertEqual(
            self._timeouts_for_method("/BeginTransaction"), [30.0, 25.0, 30.0]
        )

    async def test_execute_partitioned_dml_begin_retry_exhaustion_raises_retry_error(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())

        with (
            _patch_async_retry_sleep(clock_step_seconds=16.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 30\.0s exceeded"
            ) as raised_context,
        ):
            await database.execute_partitioned_dml(PDML_SQL)

        self.assertEqual(sleep_mock.call_count, 2)
        self.assertEqual(self._requests_of_type(ExecuteSqlRequest), [])
        segments = self._assert_same_request_incrementing_attempts(
            database, "/BeginTransaction", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/BeginTransaction"), [30.0, 14.0])
        self.assertIsInstance(raised_context.exception.cause, ServiceUnavailable)
        self.assertIn("Service unavailable.", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    async def test_batch_write_succeeds_with_attempt_one(self) -> None:
        database = await self.get_database()
        with _patch_async_retry_sleep() as sleep_mock:
            async with database.mutation_groups() as groups:
                _add_single_singer(groups.group())
                stream = await groups.batch_write()
                responses = [response async for response in stream]

        self.assertTrue(groups.committed)
        self.assertEqual(len(responses), 2)
        self._assert_single_batch_write_attempt(database, sleep_mock)

    async def test_batch_write_does_not_retry_internal_error(self) -> None:
        await self._run_batch_write_error_case(
            internal_server_error_status("RST_STREAM"),
            InternalServerError,
            r"RST_STREAM",
        )

    async def test_batch_write_does_not_retry_unavailable(self) -> None:
        await self._run_batch_write_error_case(
            unavailable_status(), ServiceUnavailable, r"Service unavailable\."
        )

    async def test_batch_write_does_not_retry_resource_exhausted(self) -> None:
        await self._run_batch_write_error_case(
            resource_exhausted_status(), ResourceExhausted, r"Resource exhausted\."
        )
