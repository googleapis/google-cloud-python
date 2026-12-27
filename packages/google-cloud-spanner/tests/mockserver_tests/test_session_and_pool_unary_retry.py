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

from google.api_core.exceptions import (
    InternalServerError,
    InvalidArgument,
    RetryError,
    ServiceUnavailable,
)
from google.rpc import code_pb2

from google.cloud.spanner_v1 import (
    BatchCreateSessionsRequest,
    BeginTransactionRequest,
    CommitRequest,
    CreateSessionRequest,
    DeleteSessionRequest,
    ExecuteSqlRequest,
    FixedSizePool,
    GetSessionRequest,
    PingingPool,
    RollbackRequest,
)
from google.cloud.spanner_v1._async.pool import (
    FixedSizePool as AsyncFixedSizePool,
)
from google.cloud.spanner_v1._async.pool import (
    PingingPool as AsyncPingingPool,
)
from google.cloud.spanner_v1._async.session import Session as AsyncSession
from google.cloud.spanner_v1.session import Session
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
    _make_status,
    aborted_status,
    add_error,
    add_select1_result,
    add_update_count,
    internal_server_error_status,
    invalid_argument_status,
    resource_exhausted_status,
    unavailable_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer

UPDATE_SQL = "UPDATE Singers SET FirstName = 'Marc' WHERE SingerId = 1"


def _not_found_status() -> Any:
    return _make_status(code_pb2.NOT_FOUND, "Session not found.")


class TestSessionAndPoolUnaryRetry(_UnaryRetryAssertionsMixin, MockServerTestBase):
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

    def test_session_create_retries_transient_errors_and_shrinks_timeout(self) -> None:
        database = self.database
        start_segments = len(self._segments_for_method("/CreateSession"))
        start_timeouts = len(self._timeouts_for_method("/CreateSession"))
        start_requests = len(self._requests_of_type(CreateSessionRequest))

        add_error(SpannerServicer.CreateSession.__name__, unavailable_status())
        add_error(SpannerServicer.CreateSession.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        session = database.session()
        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            session.create()

        self.assertIsNotNone(session.session_id)
        self.assertTrue(session.is_multiplexed)
        self._assert_gapic_backoff_delays(sleep_mock)
        create_requests = self._requests_of_type(CreateSessionRequest)[start_requests:]
        self.assertEqual(len(create_requests), 4)
        for request in create_requests:
            self.assertTrue(request.session.multiplexed)
        self._assert_same_request_incrementing_attempts(
            database,
            "/CreateSession",
            expected_attempts=4,
            start_index=start_segments,
        )
        self.assertEqual(
            self._timeouts_for_method("/CreateSession")[start_timeouts:],
            [30.0, 25.0, 20.0, 15.0],
        )

    def test_session_create_non_retryable_error_does_not_retry(self) -> None:
        database = self.database
        start_segments = len(self._segments_for_method("/CreateSession"))

        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("permanent create session failure"),
        )

        session = database.session()
        with _patch_sync_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(
                InternalServerError, "permanent create session failure"
            ) as raised_context:
                session.create()

        self.assertIsNone(session.session_id)
        self._assert_single_failed_attempt(
            database,
            "/CreateSession",
            start_segments,
            raised_context.exception,
            sleep_mock,
        )

    def test_session_create_retry_exhaustion_raises_retry_error(self) -> None:
        database = self.database
        start_segments = len(self._segments_for_method("/CreateSession"))

        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        session = database.session()
        with (
            _patch_sync_retry_sleep(monotonic_step_seconds=31.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 30\.0s exceeded"
            ) as raised_context,
        ):
            session.create()

        self.assertIsNone(session.session_id)
        self.assertEqual(sleep_mock.call_count, 1)
        segments = self._assert_same_request_incrementing_attempts(
            database,
            "/CreateSession",
            expected_attempts=2,
            start_index=start_segments,
        )
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    def test_session_exists_retries_transient_errors_and_returns_true(self) -> None:
        database = self.database
        session = database.session()
        session.create()

        add_error(SpannerServicer.GetSession.__name__, unavailable_status())
        add_error(SpannerServicer.GetSession.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.GetSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            exists = session.exists()

        self.assertTrue(exists)
        self._assert_gapic_backoff_delays(sleep_mock)
        get_requests = self._requests_of_type(GetSessionRequest)
        self.assertEqual(len(get_requests), 4)
        for request in get_requests:
            self.assertEqual(request.name, session.name)
        self._assert_same_request_incrementing_attempts(
            database, "/GetSession", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/GetSession"), [30.0, 25.0, 20.0, 15.0]
        )

    def test_session_exists_retries_then_returns_false_on_not_found(self) -> None:
        database = self.database
        session = database.session()
        session.create()

        add_error(
            SpannerServicer.GetSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(SpannerServicer.GetSession.__name__, _not_found_status())

        with _patch_sync_retry_sleep() as sleep_mock:
            exists = session.exists()

        self.assertFalse(exists)
        self.assertEqual(sleep_mock.call_count, 1)
        self._assert_same_request_incrementing_attempts(
            database, "/GetSession", expected_attempts=2
        )

    def test_session_delete_retries_transient_errors_and_shrinks_timeout(self) -> None:
        database = self.database
        # Use a regular session because Session.delete() is a no-op for
        # multiplexed sessions.
        session = Session(database)
        session.create()

        add_error(SpannerServicer.DeleteSession.__name__, unavailable_status())
        add_error(SpannerServicer.DeleteSession.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.DeleteSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            session.delete()

        self._assert_gapic_backoff_delays(sleep_mock)
        delete_requests = self._requests_of_type(DeleteSessionRequest)
        self.assertEqual(len(delete_requests), 4)
        for request in delete_requests:
            self.assertEqual(request.name, session.name)
        self._assert_same_request_incrementing_attempts(
            database, "/DeleteSession", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/DeleteSession"), [30.0, 25.0, 20.0, 15.0]
        )

    def test_session_ping_retries_transient_errors_and_shrinks_timeout(self) -> None:
        add_select1_result()
        database = self.database
        session = database.session()
        session.create()

        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.ExecuteSql.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            session.ping()

        self._assert_gapic_backoff_delays(sleep_mock)
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 4)
        for request in execute_requests:
            self.assertEqual(request.session, session.name)
            self.assertEqual(request.sql, "SELECT 1")
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/ExecuteSql"), [30.0, 25.0, 20.0, 15.0]
        )

    def test_fixed_size_pool_retries_batch_create_sessions_transient_errors(
        self,
    ) -> None:
        add_error(SpannerServicer.BatchCreateSessions.__name__, unavailable_status())
        add_error(
            SpannerServicer.BatchCreateSessions.__name__, resource_exhausted_status()
        )
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        pool = FixedSizePool(size=1)
        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            database = self.create_database(
                pool=pool,
                interceptors=[self._x_goog_request_id_interceptor],
            )

        self.assertEqual(pool._sessions.qsize(), 1)
        self._assert_gapic_backoff_delays(sleep_mock)
        batch_create_requests = self._requests_of_type(BatchCreateSessionsRequest)
        self.assertEqual(len(batch_create_requests), 4)
        for request in batch_create_requests:
            self.assertEqual(request.session_count, 1)
        self._assert_same_request_incrementing_attempts(
            database, "/BatchCreateSessions", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/BatchCreateSessions"),
            [60.0, 55.0, 50.0, 45.0],
        )

    def test_fixed_size_pool_batch_create_sessions_retry_exhaustion_raises_retry_error(
        self,
    ) -> None:
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            _patch_sync_retry_sleep(monotonic_step_seconds=61.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 60\.0s exceeded"
            ) as raised_context,
        ):
            self.create_database(
                pool=FixedSizePool(size=1),
                interceptors=[self._x_goog_request_id_interceptor],
            )

        database = self._databases_to_close[-1]
        self.assertEqual(sleep_mock.call_count, 1)
        segments = self._assert_same_request_incrementing_attempts(
            database, "/BatchCreateSessions", expected_attempts=2
        )
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    def test_pinging_pool_retries_batch_create_sessions_transient_errors(self) -> None:
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            database = self.create_database(
                pool=PingingPool(size=1),
                interceptors=[self._x_goog_request_id_interceptor],
            )

        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(self._requests_of_type(BatchCreateSessionsRequest)), 2)
        self._assert_same_request_incrementing_attempts(
            database, "/BatchCreateSessions", expected_attempts=2
        )
        self.assertEqual(
            self._timeouts_for_method("/BatchCreateSessions"), [60.0, 55.0]
        )

    def test_run_in_transaction_callback_retry_exhaustion_rolls_back_best_effort(
        self,
    ) -> None:
        database = self.database
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())

        begun_transaction_ids: list[bytes] = []

        def unit_of_work(transaction: Any) -> None:
            begun_transaction_ids.append(transaction.begin())
            transaction.execute_update(UPDATE_SQL)

        with (
            _patch_sync_retry_sleep(
                clock_step_seconds=5.0, monotonic_step_seconds=31.0
            ) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 30\.0s exceeded"
            ) as raised_context,
        ):
            database.run_in_transaction(unit_of_work)

        self.assertEqual(sleep_mock.call_count, 2)
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 1)
        self.assertEqual(len(begun_transaction_ids), 1)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 2)
        for rollback_request in rollback_requests:
            self.assertEqual(rollback_request.session, begin_requests[0].session)
            self.assertEqual(rollback_request.transaction_id, begun_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0, 5.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])
        segments = self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=2
        )
        self.assertIsInstance(raised_context.exception.cause, ServiceUnavailable)
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    def test_run_in_transaction_callback_rpc_error_rolls_back_best_effort(
        self,
    ) -> None:
        database = self.database
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())

        begun_transaction_ids: list[bytes] = []

        def unit_of_work(transaction: Any) -> None:
            begun_transaction_ids.append(transaction.begin())
            transaction.execute_update(UPDATE_SQL)

        with (
            _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            self.assertRaisesRegex(
                InvalidArgument, "Invalid argument"
            ) as raised_context,
        ):
            database.run_in_transaction(unit_of_work)

        self.assertEqual(sleep_mock.call_count, 1)
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 1)
        self.assertEqual(len(begun_transaction_ids), 1)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 2)
        for rollback_request in rollback_requests:
            self.assertEqual(rollback_request.session, begin_requests[0].session)
            self.assertEqual(rollback_request.transaction_id, begun_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0, 5.0])
        execute_segments = self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=1
        )
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(execute_segments[0]),
        )
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    def test_run_in_transaction_callback_error_swallows_rollback_failure_and_recovers(
        self,
    ) -> None:
        database = self.database
        add_error(
            SpannerServicer.Rollback.__name__,
            internal_server_error_status("permanent rollback failure"),
        )

        begun_transaction_ids: list[bytes] = []

        def unit_of_work(transaction: Any) -> None:
            begun_transaction_ids.append(transaction.begin())
            raise ValueError("application failure")

        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(ValueError, "application failure"),
        ):
            database.run_in_transaction(unit_of_work)

        sleep_mock.assert_not_called()
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 1)
        self.assertEqual(len(begun_transaction_ids), 1)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 1)
        self.assertEqual(rollback_requests[0].session, begin_requests[0].session)
        self.assertEqual(rollback_requests[0].transaction_id, begun_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=1
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

        # Confirm the database recovers cleanly for a subsequent transaction.
        add_update_count(UPDATE_SQL, 1)
        row_count = database.run_in_transaction(
            lambda transaction: transaction.execute_update(UPDATE_SQL)
        )
        self.assertEqual(row_count, 1)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_run_in_transaction_callback_inline_begin_error_skips_rollback_rpc(
        self,
    ) -> None:
        database = self.database
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())

        def unit_of_work(transaction: Any) -> None:
            transaction.execute_update(UPDATE_SQL)

        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(
                InvalidArgument, "Invalid argument"
            ) as raised_context,
        ):
            database.run_in_transaction(unit_of_work)

        sleep_mock.assert_not_called()
        self.assertEqual(self._requests_of_type(BeginTransactionRequest), [])
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 1)
        self.assertTrue(
            type(execute_requests[0].transaction)
            .pb(execute_requests[0].transaction)
            .HasField("begin")
        )
        execute_segments = self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=1
        )
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(execute_segments[0]),
        )
        self.assertEqual(self._requests_of_type(RollbackRequest), [])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    def test_run_in_transaction_callback_inline_begin_then_second_statement_error_rolls_back(
        self,
    ) -> None:
        database = self.database
        add_select1_result()
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())

        inline_transaction_ids: list[bytes] = []

        def unit_of_work(transaction: Any) -> None:
            rows = list(transaction.execute_sql("SELECT 1"))
            self.assertEqual(rows, [[1]])
            inline_transaction_ids.append(transaction._transaction_id)
            transaction.execute_update(UPDATE_SQL)

        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(InvalidArgument, "Invalid argument"),
        ):
            database.run_in_transaction(unit_of_work)

        sleep_mock.assert_not_called()
        self.assertEqual(self._requests_of_type(BeginTransactionRequest), [])
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 2)
        self.assertTrue(
            type(execute_requests[0].transaction)
            .pb(execute_requests[0].transaction)
            .HasField("begin")
        )
        self.assertEqual(len(inline_transaction_ids), 1)
        self.assertEqual(execute_requests[1].transaction.id, inline_transaction_ids[0])
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 1)
        self.assertEqual(rollback_requests[0].session, execute_requests[0].session)
        self.assertEqual(rollback_requests[0].transaction_id, inline_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=1
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    def test_run_in_transaction_callback_failure_after_aborted_retry_rolls_back_latest_transaction(
        self,
    ) -> None:
        database = self.database
        add_select1_result()
        add_error(SpannerServicer.ExecuteSql.__name__, aborted_status())
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())

        seen_transaction_ids: list[bytes] = []

        def unit_of_work(transaction: Any) -> None:
            rows = list(transaction.execute_sql("SELECT 1"))
            self.assertEqual(rows, [[1]])
            seen_transaction_ids.append(transaction._transaction_id)
            transaction.execute_update(UPDATE_SQL)

        with self.assertRaisesRegex(InvalidArgument, "Invalid argument"):
            database.run_in_transaction(unit_of_work)

        self.assertEqual(len(seen_transaction_ids), 2)
        self.assertNotEqual(seen_transaction_ids[0], seen_transaction_ids[1])
        self.assertEqual(self._requests_of_type(BeginTransactionRequest), [])
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 4)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 1)
        self.assertEqual(rollback_requests[0].session, execute_requests[-1].session)
        self.assertEqual(rollback_requests[0].transaction_id, seen_transaction_ids[1])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=1
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    def test_run_in_transaction_commit_retry_exhaustion_raises_retry_error(
        self,
    ) -> None:
        database = self.database
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        callback_calls = 0

        def unit_of_work(transaction: Any) -> None:
            nonlocal callback_calls
            callback_calls += 1
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )

        with (
            _patch_sync_retry_sleep(monotonic_step_seconds=3601.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 3600\.0s exceeded"
            ) as raised_context,
        ):
            database.run_in_transaction(unit_of_work)

        self.assertEqual(callback_calls, 1)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(self._requests_of_type(RollbackRequest), [])
        segments = self._assert_same_request_incrementing_attempts(
            database, "/Commit", expected_attempts=2
        )
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )


class TestSessionAndPoolUnaryRetryAsync(
    _UnaryRetryAssertionsMixin, AsyncMockServerTestBase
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

    async def test_session_create_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        database = await self.get_database()
        start_segments = len(self._segments_for_method("/CreateSession"))
        start_timeouts = len(self._timeouts_for_method("/CreateSession"))
        start_requests = len(self._requests_of_type(CreateSessionRequest))

        add_error(SpannerServicer.CreateSession.__name__, unavailable_status())
        add_error(SpannerServicer.CreateSession.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        session = database.session()
        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            await session.create()

        self.assertIsNotNone(session.session_id)
        self.assertTrue(session.is_multiplexed)
        self._assert_gapic_backoff_delays(sleep_mock)
        create_requests = self._requests_of_type(CreateSessionRequest)[start_requests:]
        self.assertEqual(len(create_requests), 4)
        for request in create_requests:
            self.assertTrue(request.session.multiplexed)
        self._assert_same_request_incrementing_attempts(
            database,
            "/CreateSession",
            expected_attempts=4,
            start_index=start_segments,
        )
        self.assertEqual(
            self._timeouts_for_method("/CreateSession")[start_timeouts:],
            [30.0, 25.0, 20.0, 15.0],
        )

    async def test_session_create_non_retryable_error_does_not_retry(self) -> None:
        database = await self.get_database()
        start_segments = len(self._segments_for_method("/CreateSession"))

        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("permanent create session failure"),
        )

        session = database.session()
        with _patch_async_retry_sleep() as sleep_mock:
            with self.assertRaisesRegex(
                InternalServerError, "permanent create session failure"
            ) as raised_context:
                await session.create()

        self.assertIsNone(session.session_id)
        self._assert_single_failed_attempt(
            database,
            "/CreateSession",
            start_segments,
            raised_context.exception,
            sleep_mock,
        )

    async def test_session_create_retry_exhaustion_raises_retry_error(self) -> None:
        database = await self.get_database()
        start_segments = len(self._segments_for_method("/CreateSession"))

        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.CreateSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        session = database.session()
        with (
            _patch_async_retry_sleep(monotonic_step_seconds=31.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 30\.0s exceeded"
            ) as raised_context,
        ):
            await session.create()

        self.assertIsNone(session.session_id)
        self.assertEqual(sleep_mock.call_count, 1)
        segments = self._assert_same_request_incrementing_attempts(
            database,
            "/CreateSession",
            expected_attempts=2,
            start_index=start_segments,
        )
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    async def test_session_exists_retries_transient_errors_and_returns_true(
        self,
    ) -> None:
        database = await self.get_database()
        session = database.session()
        await session.create()

        add_error(SpannerServicer.GetSession.__name__, unavailable_status())
        add_error(SpannerServicer.GetSession.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.GetSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            exists = await session.exists()

        self.assertTrue(exists)
        self._assert_gapic_backoff_delays(sleep_mock)
        get_requests = self._requests_of_type(GetSessionRequest)
        self.assertEqual(len(get_requests), 4)
        for request in get_requests:
            self.assertEqual(request.name, session.name)
        self._assert_same_request_incrementing_attempts(
            database, "/GetSession", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/GetSession"), [30.0, 25.0, 20.0, 15.0]
        )

    async def test_session_exists_retries_then_returns_false_on_not_found(self) -> None:
        database = await self.get_database()
        session = database.session()
        await session.create()

        add_error(
            SpannerServicer.GetSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(SpannerServicer.GetSession.__name__, _not_found_status())

        with _patch_async_retry_sleep() as sleep_mock:
            exists = await session.exists()

        self.assertFalse(exists)
        self.assertEqual(sleep_mock.call_count, 1)
        self._assert_same_request_incrementing_attempts(
            database, "/GetSession", expected_attempts=2
        )

    async def test_session_delete_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        database = await self.get_database()
        # Use a regular session because Session.delete() is a no-op for
        # multiplexed sessions.
        session = AsyncSession(database)
        await session.create()

        add_error(SpannerServicer.DeleteSession.__name__, unavailable_status())
        add_error(SpannerServicer.DeleteSession.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.DeleteSession.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            await session.delete()

        self._assert_gapic_backoff_delays(sleep_mock)
        delete_requests = self._requests_of_type(DeleteSessionRequest)
        self.assertEqual(len(delete_requests), 4)
        for request in delete_requests:
            self.assertEqual(request.name, session.name)
        self._assert_same_request_incrementing_attempts(
            database, "/DeleteSession", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/DeleteSession"), [30.0, 25.0, 20.0, 15.0]
        )

    async def test_session_ping_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        add_select1_result()
        database = await self.get_database()
        session = database.session()
        await session.create()

        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.ExecuteSql.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            await session.ping()

        self._assert_gapic_backoff_delays(sleep_mock)
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 4)
        for request in execute_requests:
            self.assertEqual(request.session, session.name)
            self.assertEqual(request.sql, "SELECT 1")
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/ExecuteSql"), [30.0, 25.0, 20.0, 15.0]
        )

    async def test_fixed_size_pool_retries_batch_create_sessions_transient_errors(
        self,
    ) -> None:
        add_error(SpannerServicer.BatchCreateSessions.__name__, unavailable_status())
        add_error(
            SpannerServicer.BatchCreateSessions.__name__, resource_exhausted_status()
        )
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        pool = AsyncFixedSizePool(size=1)
        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            database = await self.create_database(
                pool=pool,
                interceptors=[self._x_goog_request_id_interceptor],
            )

        self.assertEqual(pool._sessions.qsize(), 1)
        self._assert_gapic_backoff_delays(sleep_mock)
        batch_create_requests = self._requests_of_type(BatchCreateSessionsRequest)
        self.assertEqual(len(batch_create_requests), 4)
        for request in batch_create_requests:
            self.assertEqual(request.session_count, 1)
        self._assert_same_request_incrementing_attempts(
            database, "/BatchCreateSessions", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/BatchCreateSessions"),
            [60.0, 55.0, 50.0, 45.0],
        )

    async def test_fixed_size_pool_batch_create_sessions_retry_exhaustion_raises_retry_error(
        self,
    ) -> None:
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            _patch_async_retry_sleep(monotonic_step_seconds=61.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 60\.0s exceeded"
            ) as raised_context,
        ):
            await self.create_database(
                pool=AsyncFixedSizePool(size=1),
                interceptors=[self._x_goog_request_id_interceptor],
            )

        database = self._databases_to_close[-1]
        self.assertEqual(sleep_mock.call_count, 1)
        segments = self._assert_same_request_incrementing_attempts(
            database, "/BatchCreateSessions", expected_attempts=2
        )
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    async def test_pinging_pool_retries_batch_create_sessions_transient_errors(
        self,
    ) -> None:
        add_error(
            SpannerServicer.BatchCreateSessions.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            database = await self.create_database(
                pool=AsyncPingingPool(size=1),
                interceptors=[self._x_goog_request_id_interceptor],
            )

        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(self._requests_of_type(BatchCreateSessionsRequest)), 2)
        self._assert_same_request_incrementing_attempts(
            database, "/BatchCreateSessions", expected_attempts=2
        )
        self.assertEqual(
            self._timeouts_for_method("/BatchCreateSessions"), [60.0, 55.0]
        )

    async def test_run_in_transaction_callback_retry_exhaustion_rolls_back_best_effort(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())

        begun_transaction_ids: list[bytes] = []

        async def unit_of_work(transaction: Any) -> None:
            begun_transaction_ids.append(await transaction.begin())
            await transaction.execute_update(UPDATE_SQL)

        with (
            _patch_async_retry_sleep(
                clock_step_seconds=5.0, monotonic_step_seconds=31.0
            ) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 30\.0s exceeded"
            ) as raised_context,
        ):
            await database.run_in_transaction(unit_of_work)

        self.assertEqual(sleep_mock.call_count, 2)
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 1)
        self.assertEqual(len(begun_transaction_ids), 1)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 2)
        for rollback_request in rollback_requests:
            self.assertEqual(rollback_request.session, begin_requests[0].session)
            self.assertEqual(rollback_request.transaction_id, begun_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0, 5.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])
        segments = self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=2
        )
        self.assertIsInstance(raised_context.exception.cause, ServiceUnavailable)
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )

    async def test_run_in_transaction_callback_rpc_error_rolls_back_best_effort(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())

        begun_transaction_ids: list[bytes] = []

        async def unit_of_work(transaction: Any) -> None:
            begun_transaction_ids.append(await transaction.begin())
            await transaction.execute_update(UPDATE_SQL)

        with (
            _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            self.assertRaisesRegex(
                InvalidArgument, "Invalid argument"
            ) as raised_context,
        ):
            await database.run_in_transaction(unit_of_work)

        self.assertEqual(sleep_mock.call_count, 1)
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 1)
        self.assertEqual(len(begun_transaction_ids), 1)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 2)
        for rollback_request in rollback_requests:
            self.assertEqual(rollback_request.session, begin_requests[0].session)
            self.assertEqual(rollback_request.transaction_id, begun_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=2
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0, 5.0])
        execute_segments = self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=1
        )
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(execute_segments[0]),
        )
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    async def test_run_in_transaction_callback_error_swallows_rollback_failure_and_recovers(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(
            SpannerServicer.Rollback.__name__,
            internal_server_error_status("permanent rollback failure"),
        )

        begun_transaction_ids: list[bytes] = []

        async def unit_of_work(transaction: Any) -> None:
            begun_transaction_ids.append(await transaction.begin())
            raise ValueError("application failure")

        with (
            _patch_async_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(ValueError, "application failure"),
        ):
            await database.run_in_transaction(unit_of_work)

        sleep_mock.assert_not_called()
        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 1)
        self.assertEqual(len(begun_transaction_ids), 1)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 1)
        self.assertEqual(rollback_requests[0].session, begin_requests[0].session)
        self.assertEqual(rollback_requests[0].transaction_id, begun_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=1
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

        # Confirm the database recovers cleanly for a subsequent transaction.
        add_update_count(UPDATE_SQL, 1)

        async def followup_unit_of_work(transaction: Any) -> int:
            return await transaction.execute_update(UPDATE_SQL)

        row_count = await database.run_in_transaction(followup_unit_of_work)
        self.assertEqual(row_count, 1)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    async def test_run_in_transaction_callback_inline_begin_error_skips_rollback_rpc(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())

        async def unit_of_work(transaction: Any) -> None:
            await transaction.execute_update(UPDATE_SQL)

        with (
            _patch_async_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(
                InvalidArgument, "Invalid argument"
            ) as raised_context,
        ):
            await database.run_in_transaction(unit_of_work)

        sleep_mock.assert_not_called()
        self.assertEqual(self._requests_of_type(BeginTransactionRequest), [])
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 1)
        self.assertTrue(
            type(execute_requests[0].transaction)
            .pb(execute_requests[0].transaction)
            .HasField("begin")
        )
        execute_segments = self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=1
        )
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(execute_segments[0]),
        )
        self.assertEqual(self._requests_of_type(RollbackRequest), [])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    async def test_run_in_transaction_callback_inline_begin_then_second_statement_error_rolls_back(
        self,
    ) -> None:
        database = await self.get_database()
        add_select1_result()
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())

        inline_transaction_ids: list[bytes] = []

        async def unit_of_work(transaction: Any) -> None:
            results = await transaction.execute_sql("SELECT 1")
            rows = [row async for row in results]
            self.assertEqual(rows, [[1]])
            inline_transaction_ids.append(transaction._transaction_id)
            await transaction.execute_update(UPDATE_SQL)

        with (
            _patch_async_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(InvalidArgument, "Invalid argument"),
        ):
            await database.run_in_transaction(unit_of_work)

        sleep_mock.assert_not_called()
        self.assertEqual(self._requests_of_type(BeginTransactionRequest), [])
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 2)
        self.assertTrue(
            type(execute_requests[0].transaction)
            .pb(execute_requests[0].transaction)
            .HasField("begin")
        )
        self.assertEqual(len(inline_transaction_ids), 1)
        self.assertEqual(execute_requests[1].transaction.id, inline_transaction_ids[0])
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 1)
        self.assertEqual(rollback_requests[0].session, execute_requests[0].session)
        self.assertEqual(rollback_requests[0].transaction_id, inline_transaction_ids[0])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=1
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    async def test_run_in_transaction_callback_failure_after_aborted_retry_rolls_back_latest_transaction(
        self,
    ) -> None:
        database = await self.get_database()
        add_select1_result()
        add_error(SpannerServicer.ExecuteSql.__name__, aborted_status())
        add_error(SpannerServicer.ExecuteSql.__name__, invalid_argument_status())

        seen_transaction_ids: list[bytes] = []

        async def unit_of_work(transaction: Any) -> None:
            results = await transaction.execute_sql("SELECT 1")
            rows = [row async for row in results]
            self.assertEqual(rows, [[1]])
            seen_transaction_ids.append(transaction._transaction_id)
            await transaction.execute_update(UPDATE_SQL)

        with self.assertRaisesRegex(InvalidArgument, "Invalid argument"):
            await database.run_in_transaction(unit_of_work)

        self.assertEqual(len(seen_transaction_ids), 2)
        self.assertNotEqual(seen_transaction_ids[0], seen_transaction_ids[1])
        self.assertEqual(self._requests_of_type(BeginTransactionRequest), [])
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 4)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 1)
        self.assertEqual(rollback_requests[0].session, execute_requests[-1].session)
        self.assertEqual(rollback_requests[0].transaction_id, seen_transaction_ids[1])
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=1
        )
        self.assertEqual(self._timeouts_for_method("/Rollback"), [10.0])
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    async def test_run_in_transaction_commit_retry_exhaustion_raises_retry_error(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        callback_calls = 0

        async def unit_of_work(transaction: Any) -> None:
            nonlocal callback_calls
            callback_calls += 1
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )

        with (
            _patch_async_retry_sleep(monotonic_step_seconds=3601.0) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, r"(?:Deadline|Timeout) of 3600\.0s exceeded"
            ) as raised_context,
        ):
            await database.run_in_transaction(unit_of_work)

        self.assertEqual(callback_calls, 1)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(self._requests_of_type(RollbackRequest), [])
        segments = self._assert_same_request_incrementing_attempts(
            database, "/Commit", expected_attempts=2
        )
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[1]),
        )
