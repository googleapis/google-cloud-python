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

import contextlib
import re
from collections.abc import Callable, Iterator
from typing import Any
from unittest import mock

from google.api_core import gapic_v1
from google.api_core.exceptions import (
    Aborted,
    InternalServerError,
    InvalidArgument,
    RetryError,
    ServiceUnavailable,
)
from google.api_core.retry import (
    AsyncRetry,
    Retry,
    if_exception_type,
    retry_unary,
    retry_unary_async,
)
from google.protobuf.timestamp_pb2 import Timestamp
from google.rpc import code_pb2

from google.cloud.spanner_v1 import (
    CommitRequest,
    CommitResponse,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    RollbackRequest,
)
from google.cloud.spanner_v1._async.database_sessions_manager import (
    TransactionType as AsyncTransactionType,
)
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from google.cloud.spanner_v1.types import MultiplexedSessionPrecommitToken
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
    add_update_count,
    internal_server_error_status,
    invalid_argument_status,
    resource_exhausted_status,
    unavailable_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer

DML_SQL = "UPDATE Singers SET FirstName = 'Marc' WHERE SingerId = 1"


class TestTransactionUnaryRetry(_UnaryRetryAssertionsMixin, MockServerTestBase):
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

    @contextlib.contextmanager
    def _checkout_transaction(self) -> Iterator[Any]:
        session = self.database._sessions_manager.get_session(
            TransactionType.READ_WRITE
        )
        try:
            yield session.transaction()
        finally:
            self.database._sessions_manager.put_session(session)

    def _run_dml_transient_retry_check(
        self,
        *,
        method_name: str,
        method_suffix: str,
        request_type: type,
        run_statement: Callable[..., None],
        assert_sql: Callable[[Any], None],
    ) -> None:
        add_update_count(DML_SQL, 1)
        add_error(method_name, unavailable_status())
        add_error(method_name, resource_exhausted_status())
        add_error(method_name, internal_server_error_status("RST_STREAM"))

        with (
            _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            # First statement uses inline-begin (seqno=0).
            run_statement(transaction)
            transaction_id = transaction._transaction_id
            self.assertIsNotNone(transaction_id)
            self.assertFalse(transaction._lock.locked())

            self._assert_gapic_backoff_delays(sleep_mock)
            inline_requests = self._requests_of_type(request_type)
            self.assertEqual(len(inline_requests), 4)
            for request in inline_requests:
                assert_sql(request)
                self.assertEqual(request.seqno, 0)
                self.assertTrue(
                    type(request.transaction).pb(request.transaction).HasField("begin")
                )
            inline_segments = self._assert_same_request_incrementing_attempts(
                self.database, method_suffix, expected_attempts=4
            )
            self.assertEqual(
                self._timeouts_for_method(method_suffix), [30.0, 25.0, 20.0, 15.0]
            )

            # Second statement on the already-begun transaction keeps seqno=1 and transaction.id.
            sleep_mock.reset_mock()
            requests_before = len(inline_requests)
            segments_before = len(inline_segments)
            timeouts_before = len(self._timeouts_for_method(method_suffix))
            add_error(method_name, unavailable_status())
            add_error(method_name, internal_server_error_status("RST_STREAM"))

            run_statement(transaction)

            self._assert_gapic_backoff_delays(sleep_mock, expected_count=2)
            followup_requests = self._requests_of_type(request_type)[requests_before:]
            self.assertEqual(len(followup_requests), 3)
            for request in followup_requests:
                assert_sql(request)
                self.assertEqual(request.seqno, 1)
                self.assertEqual(request.transaction.id, transaction_id)
            followup_segments = self._assert_same_request_incrementing_attempts(
                self.database,
                method_suffix,
                expected_attempts=3,
                start_index=segments_before,
            )
            self.assertGreater(followup_segments[0][4], inline_segments[0][4])
            self.assertEqual(
                self._timeouts_for_method(method_suffix)[timeouts_before:],
                [30.0, 25.0, 20.0],
            )

    def _run_dml_retry_disabled_and_non_retryable_check(
        self,
        *,
        method_name: str,
        method_suffix: str,
        run_statement: Callable[..., None],
        permanent_error_message: str,
    ) -> None:
        add_update_count(DML_SQL, 1)

        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()

            for disabled_retry in (None, False):
                with self.subTest(retry=disabled_retry):
                    count_before = len(self._segments_for_method(method_suffix))
                    add_error(method_name, unavailable_status())
                    with self.assertRaisesRegex(
                        ServiceUnavailable, "Service unavailable"
                    ) as raised_context:
                        run_statement(transaction, retry=disabled_retry)
                    self._assert_single_failed_attempt(
                        self.database,
                        method_suffix,
                        count_before,
                        raised_context.exception,
                        sleep_mock,
                    )

            for label, error_status, exception_type, pattern in (
                (
                    "non_retryable_internal",
                    internal_server_error_status(permanent_error_message),
                    InternalServerError,
                    permanent_error_message,
                ),
                ("aborted", aborted_status(), Aborted, "Transaction was aborted"),
            ):
                with self.subTest(case=label):
                    count_before = len(self._segments_for_method(method_suffix))
                    add_error(method_name, error_status)
                    with self.assertRaisesRegex(
                        exception_type, pattern
                    ) as raised_context:
                        run_statement(transaction)
                    self._assert_single_failed_attempt(
                        self.database,
                        method_suffix,
                        count_before,
                        raised_context.exception,
                        sleep_mock,
                    )

    def _run_dml_custom_retry_and_timeout_check(
        self,
        *,
        method_name: str,
        method_suffix: str,
        run_statement: Callable[..., None],
    ) -> None:
        add_update_count(DML_SQL, 1)
        custom_retry = Retry(
            predicate=if_exception_type(InvalidArgument), initial=0.01, maximum=0.01
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=2.0) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()

            # Custom predicate retries InvalidArgument and shrinks explicit timeout.
            add_error(method_name, invalid_argument_status())
            run_statement(transaction, retry=custom_retry, timeout=5.0)
            sleep_mock.assert_called_once()
            self._assert_same_request_incrementing_attempts(
                self.database, method_suffix, expected_attempts=2
            )
            self.assertEqual(self._timeouts_for_method(method_suffix), [5.0, 3.0])

            # Custom predicate does NOT silently inherit default transient retries.
            sleep_mock.reset_mock()
            for error_status, exception_type, pattern in (
                (unavailable_status(), ServiceUnavailable, "Service unavailable"),
                (
                    internal_server_error_status("RST_STREAM"),
                    InternalServerError,
                    "RST_STREAM",
                ),
            ):
                count_before = len(self._segments_for_method(method_suffix))
                add_error(method_name, error_status)
                with self.assertRaisesRegex(exception_type, pattern) as raised_context:
                    run_statement(transaction, retry=custom_retry)
                self._assert_single_failed_attempt(
                    self.database,
                    method_suffix,
                    count_before,
                    raised_context.exception,
                    sleep_mock,
                )

            # timeout=None and timeout=False send no gRPC deadline.
            for disabled_timeout in (None, False):
                with self.subTest(timeout=disabled_timeout):
                    count_before = len(self._timeouts_for_method(method_suffix))
                    run_statement(transaction, timeout=disabled_timeout)
                    self.assertEqual(
                        self._timeouts_for_method(method_suffix)[count_before:], [None]
                    )

    def _run_execute_update(self, transaction: Any, **kwargs: Any) -> None:
        self.assertEqual(transaction.execute_update(DML_SQL, **kwargs), 1)

    def _run_batch_update(self, transaction: Any, **kwargs: Any) -> None:
        status, row_counts = transaction.batch_update([DML_SQL], **kwargs)
        self.assertEqual(status.code, code_pb2.OK)
        self.assertEqual(row_counts, [1])

    def test_execute_update_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        self._run_dml_transient_retry_check(
            method_name=SpannerServicer.ExecuteSql.__name__,
            method_suffix="/ExecuteSql",
            request_type=ExecuteSqlRequest,
            run_statement=self._run_execute_update,
            assert_sql=lambda request: self.assertEqual(request.sql, DML_SQL),
        )

    def test_execute_update_respects_retry_disabled_and_non_retryable_errors(
        self,
    ) -> None:
        self._run_dml_retry_disabled_and_non_retryable_check(
            method_name=SpannerServicer.ExecuteSql.__name__,
            method_suffix="/ExecuteSql",
            run_statement=self._run_execute_update,
            permanent_error_message="permanent failure",
        )

    def test_execute_update_respects_custom_retry_and_timeout_overrides(self) -> None:
        self._run_dml_custom_retry_and_timeout_check(
            method_name=SpannerServicer.ExecuteSql.__name__,
            method_suffix="/ExecuteSql",
            run_statement=self._run_execute_update,
        )

    def test_batch_update_retries_transient_errors_and_shrinks_timeout(self) -> None:
        self._run_dml_transient_retry_check(
            method_name=SpannerServicer.ExecuteBatchDml.__name__,
            method_suffix="/ExecuteBatchDml",
            request_type=ExecuteBatchDmlRequest,
            run_statement=self._run_batch_update,
            assert_sql=lambda request: self.assertEqual(
                [statement.sql for statement in request.statements], [DML_SQL]
            ),
        )

    def test_batch_update_respects_retry_disabled_and_non_retryable_errors(
        self,
    ) -> None:
        self._run_dml_retry_disabled_and_non_retryable_check(
            method_name=SpannerServicer.ExecuteBatchDml.__name__,
            method_suffix="/ExecuteBatchDml",
            run_statement=self._run_batch_update,
            permanent_error_message="permanent batch failure",
        )

    def test_batch_update_respects_custom_retry_and_timeout_overrides(self) -> None:
        self._run_dml_custom_retry_and_timeout_check(
            method_name=SpannerServicer.ExecuteBatchDml.__name__,
            method_suffix="/ExecuteBatchDml",
            run_statement=self._run_batch_update,
        )

    def test_rollback_retries_transient_errors_and_shrinks_timeout(self) -> None:
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())
        add_error(SpannerServicer.Rollback.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.Rollback.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction_id = transaction.begin()
            transaction.rollback()
            self.assertTrue(transaction.rolled_back)

        self._assert_gapic_backoff_delays(sleep_mock)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 4)
        for request in rollback_requests:
            self.assertEqual(request.transaction_id, transaction_id)
        self._assert_same_request_incrementing_attempts(
            self.database, "/Rollback", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/Rollback"), [30.0, 25.0, 20.0, 15.0]
        )

    def test_rollback_non_retryable_error_does_not_retry(self) -> None:
        add_error(
            SpannerServicer.Rollback.__name__,
            internal_server_error_status("permanent rollback failure"),
        )

        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            with self.assertRaisesRegex(
                InternalServerError, "permanent rollback failure"
            ) as raised_context:
                transaction.rollback()
            self.assertFalse(transaction.rolled_back)

        self._assert_single_failed_attempt(
            self.database, "/Rollback", 0, raised_context.exception, sleep_mock
        )

    def test_commit_retries_transient_errors_and_shrinks_timeout(self) -> None:
        initial_precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"initial-token", seq_num=1
        )
        add_error(SpannerServicer.Commit.__name__, unavailable_status())
        add_error(SpannerServicer.Commit.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000000))
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction_id = transaction.begin()
            transaction._precommit_token = initial_precommit_token
            is_multiplexed = getattr(transaction._session, "is_multiplexed", False)
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )
            commit_timestamp = transaction.commit()
            self.assertIsNotNone(commit_timestamp)
            self.assertEqual(transaction.committed, commit_timestamp)

        self._assert_gapic_backoff_delays(sleep_mock)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 4)
        for request in commit_requests:
            self.assertEqual(request.transaction_id, transaction_id)
            self.assertEqual(len(request.mutations), 1)
            if is_multiplexed:
                self.assertEqual(request.precommit_token, initial_precommit_token)
        self._assert_same_request_incrementing_attempts(
            self.database, "/Commit", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/Commit"), [3600.0, 3595.0, 3590.0, 3585.0]
        )

    def test_commit_non_retryable_and_aborted_errors_do_not_retry(self) -> None:
        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            for label, error_status, exception_type, pattern in (
                (
                    "non_retryable_internal",
                    internal_server_error_status("permanent commit failure"),
                    InternalServerError,
                    "permanent commit failure",
                ),
                ("aborted", aborted_status(), Aborted, "Transaction was aborted"),
            ):
                with self.subTest(case=label):
                    count_before = len(self._segments_for_method("/Commit"))
                    add_error(SpannerServicer.Commit.__name__, error_status)
                    with self.assertRaisesRegex(
                        exception_type, pattern
                    ) as raised_context:
                        transaction.commit()
                    self.assertIsNone(transaction.committed)
                    self._assert_single_failed_attempt(
                        self.database,
                        "/Commit",
                        count_before,
                        raised_context.exception,
                        sleep_mock,
                    )

    def test_commit_precommit_token_followup_retries_transient_errors(
        self,
    ) -> None:
        precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-retry", seq_num=1
        )
        # Initial commit retries a transient error, then receives a precommit token.
        # The follow-up commit retries transient transport errors with a fresh request ID.
        self.spanner_service.add_commit_response(unavailable_status())
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=precommit_token)
        )
        self.spanner_service.add_commit_response(unavailable_status())
        self.spanner_service.add_commit_response(
            internal_server_error_status("RST_STREAM")
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000001))
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=5.0) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )
            commit_timestamp = transaction.commit()
            self.assertIsNotNone(commit_timestamp)
            self.assertEqual(transaction.committed, commit_timestamp)

        self.assertEqual(sleep_mock.call_count, 3)
        self._assert_gapic_backoff_delays(sleep_mock, expected_count=1, start_index=0)
        self._assert_gapic_backoff_delays(sleep_mock, expected_count=2, start_index=1)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 5)
        for initial_request in commit_requests[:2]:
            self.assertEqual(len(initial_request.mutations), 1)
        for followup_request in commit_requests[2:]:
            self.assertEqual(len(followup_request.mutations), 0)
            self.assertEqual(followup_request.precommit_token, precommit_token)

        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 5)
        self.assertEqual(segments[0][4], segments[1][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 2])
        self.assertGreater(segments[2][4], segments[1][4])
        self.assertEqual(segments[2][4], segments[3][4])
        self.assertEqual(segments[3][4], segments[4][4])
        self.assertEqual([segments[2][5], segments[3][5], segments[4][5]], [1, 2, 3])
        self.assertEqual(
            self._timeouts_for_method("/Commit"),
            [3600.0, 3595.0, 3600.0, 3595.0, 3590.0],
        )

    def test_commit_precommit_token_followup_aborted_propagates(self) -> None:
        first_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-1", seq_num=1
        )
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=first_token)
        )
        self.spanner_service.add_commit_response(aborted_status())
        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )
            with self.assertRaisesRegex(
                Aborted, "Transaction was aborted"
            ) as raised_context:
                transaction.commit()
            self.assertIsNone(transaction.committed)

        sleep_mock.assert_not_called()
        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 2)
        self.assertGreater(segments[1][4], segments[0][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 1])
        self.assertEqual(
            raised_context.exception.request_id, self._format_segment(segments[1])
        )

    def test_commit_precommit_token_does_not_loop_twice(self) -> None:
        first_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-1", seq_num=1
        )
        second_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-2", seq_num=2
        )
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=first_token)
        )
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=second_token)
        )
        with (
            _patch_sync_retry_sleep() as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )
            transaction.commit()

        sleep_mock.assert_not_called()
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 2)
        self.assertEqual(len(commit_requests[0].mutations), 1)
        self.assertEqual(len(commit_requests[1].mutations), 0)
        self.assertEqual(commit_requests[1].precommit_token, first_token)
        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 2)
        self.assertGreater(segments[1][4], segments[0][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 1])

    def test_run_in_transaction_retries_unary_errors_without_replaying_callback(
        self,
    ) -> None:
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        callback_attempts = 0

        def unit_of_work(transaction: Any) -> int:
            nonlocal callback_attempts
            callback_attempts += 1
            return transaction.execute_update(DML_SQL)

        with _patch_sync_retry_sleep() as sleep_mock:
            row_count = self.database.run_in_transaction(unit_of_work)

        self.assertEqual(row_count, 1)
        # Transient ExecuteSql + Commit errors retry in-place; only Aborted replays.
        self.assertEqual(callback_attempts, 2)
        self.assertEqual(sleep_mock.call_count, 2)

        sql_segments = self._segments_for_method("/ExecuteSql")
        self.assertEqual(len(sql_segments), 3)
        self.assertEqual(sql_segments[0][4], sql_segments[1][4])
        self.assertEqual([sql_segments[0][5], sql_segments[1][5]], [1, 2])
        self.assertGreater(sql_segments[2][4], sql_segments[1][4])
        self.assertEqual(sql_segments[2][5], 1)

        commit_segments = self._segments_for_method("/Commit")
        self.assertEqual(len(commit_segments), 3)
        self.assertEqual(commit_segments[0][4], commit_segments[1][4])
        self.assertEqual([commit_segments[0][5], commit_segments[1][5]], [1, 2])
        self.assertGreater(commit_segments[2][4], commit_segments[1][4])
        self.assertEqual(commit_segments[2][5], 1)

    def _assert_execute_update_timeout_exhaustion(
        self,
        *,
        expected_timeout_seconds: float,
        expected_wire_timeouts: list[float | None],
        clock_step_seconds: float,
        retry: Any = gapic_v1.method.DEFAULT,
        timeout: Any = None,
    ) -> None:
        for _ in range(len(expected_wire_timeouts)):
            add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        kwargs: dict[str, Any] = {"timeout": timeout}
        if retry is not gapic_v1.method.DEFAULT:
            kwargs["retry"] = retry
        timeout_pattern = re.escape(
            f"Timeout of {expected_timeout_seconds:0.1f}s exceeded"
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=clock_step_seconds),
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            segments_before = len(self._segments_for_method("/ExecuteSql"))
            timeouts_before = len(self._timeouts_for_method("/ExecuteSql"))
            with self.assertRaisesRegex(RetryError, timeout_pattern) as raised_context:
                transaction.execute_update(DML_SQL, **kwargs)

        segments = self._assert_same_request_incrementing_attempts(
            self.database,
            "/ExecuteSql",
            expected_attempts=len(expected_wire_timeouts),
            start_index=segments_before,
        )
        self.assertEqual(
            self._timeouts_for_method("/ExecuteSql")[timeouts_before:],
            expected_wire_timeouts,
        )
        self.assertIsInstance(raised_context.exception.cause, ServiceUnavailable)
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[-1]),
        )

    def test_execute_update_explicit_shorter_timeout_caps_default_retry(self) -> None:
        self._assert_execute_update_timeout_exhaustion(
            expected_timeout_seconds=10.0,
            expected_wire_timeouts=[10.0, 4.0],
            clock_step_seconds=6.0,
            timeout=10.0,
        )

    def test_execute_update_explicit_longer_timeout_extends_default_retry(self) -> None:
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())

        with (
            _patch_sync_retry_sleep(clock_step_seconds=35.0) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            row_count = transaction.execute_update(DML_SQL, timeout=120.0)

        self.assertEqual(row_count, 1)
        self.assertEqual(sleep_mock.call_count, 2)
        self._assert_same_request_incrementing_attempts(
            self.database, "/ExecuteSql", expected_attempts=3
        )
        self.assertEqual(self._timeouts_for_method("/ExecuteSql"), [120.0, 85.0, 50.0])

    def test_execute_update_explicit_longer_retry_not_cut_short_by_default_timeout(
        self,
    ) -> None:
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        long_retry = Retry(
            predicate=if_exception_type(ServiceUnavailable),
            initial=0.25,
            maximum=1.0,
            timeout=300.0,
        )

        with (
            _patch_sync_retry_sleep(clock_step_seconds=35.0) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            row_count = transaction.execute_update(DML_SQL, retry=long_retry)

        self.assertEqual(row_count, 1)
        self.assertEqual(sleep_mock.call_count, 2)
        self._assert_same_request_incrementing_attempts(
            self.database, "/ExecuteSql", expected_attempts=3
        )
        self.assertEqual(self._timeouts_for_method("/ExecuteSql"), [30.0, 30.0, 30.0])
        self.assertEqual(long_retry.timeout, 300.0)

    def test_execute_update_explicit_timeout_caps_explicit_longer_and_unbounded_retry(
        self,
    ) -> None:
        for retry_timeout in (300.0, None):
            with self.subTest(retry_timeout=retry_timeout):
                custom_retry = Retry(
                    predicate=if_exception_type(ServiceUnavailable),
                    initial=0.25,
                    maximum=1.0,
                    timeout=retry_timeout,
                )
                self._assert_execute_update_timeout_exhaustion(
                    expected_timeout_seconds=10.0,
                    expected_wire_timeouts=[10.0, 4.0],
                    clock_step_seconds=6.0,
                    retry=custom_retry,
                    timeout=10.0,
                )
                self.assertEqual(custom_retry.timeout, retry_timeout)

    def test_execute_update_explicit_timeout_fails_fast_when_explicit_retry_backoff_exceeds_budget(
        self,
    ) -> None:
        for retry_timeout in (300.0, None):
            with self.subTest(retry_timeout=retry_timeout):
                add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
                custom_retry = Retry(
                    predicate=if_exception_type(ServiceUnavailable),
                    initial=0.25,
                    maximum=1.0,
                    timeout=retry_timeout,
                )
                with (
                    _patch_sync_retry_sleep() as sleep_mock,
                    mock.patch.object(
                        retry_unary,
                        "exponential_sleep_generator",
                        return_value=iter([15.0]),
                    ),
                    self._checkout_transaction() as transaction,
                ):
                    transaction.begin()
                    segments_before = len(self._segments_for_method("/ExecuteSql"))
                    timeouts_before = len(self._timeouts_for_method("/ExecuteSql"))
                    with self.assertRaisesRegex(
                        RetryError, re.escape("Timeout of 10.0s exceeded")
                    ) as raised_context:
                        transaction.execute_update(
                            DML_SQL, retry=custom_retry, timeout=10.0
                        )

                sleep_mock.assert_not_called()
                segments = self._assert_same_request_incrementing_attempts(
                    self.database,
                    "/ExecuteSql",
                    expected_attempts=1,
                    start_index=segments_before,
                )
                self.assertEqual(
                    self._timeouts_for_method("/ExecuteSql")[timeouts_before:],
                    [10.0],
                )
                self.assertIsInstance(
                    raised_context.exception.cause, ServiceUnavailable
                )
                self.assertEqual(
                    raised_context.exception.cause.request_id,
                    self._format_segment(segments[0]),
                )
                self.assertEqual(custom_retry.timeout, retry_timeout)

    def test_execute_update_tighter_explicit_retry_stops_before_explicit_timeout(
        self,
    ) -> None:
        custom_retry = Retry(
            predicate=if_exception_type(ServiceUnavailable),
            initial=0.25,
            maximum=1.0,
            timeout=5.0,
        )
        self._assert_execute_update_timeout_exhaustion(
            expected_timeout_seconds=5.0,
            expected_wire_timeouts=[60.0, 54.5],
            clock_step_seconds=5.5,
            retry=custom_retry,
            timeout=60.0,
        )

    def test_execute_update_sub_second_remaining_timeout_does_not_reset(self) -> None:
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())

        with (
            self._floor_forwarded_timeout(30.0),
            _patch_sync_retry_sleep(clock_step_seconds=9.5) as sleep_mock,
            self._checkout_transaction() as transaction,
        ):
            transaction.begin()
            row_count = transaction.execute_update(DML_SQL, timeout=10.0)

        self.assertEqual(row_count, 1)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(self._timeouts_for_method("/ExecuteSql"), [10.0, 0.5])


class TestTransactionUnaryRetryAsync(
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

    @contextlib.asynccontextmanager
    async def _checkout_transaction(self, database: Any) -> Any:
        session = await database._sessions_manager.get_session(
            AsyncTransactionType.READ_WRITE
        )
        try:
            yield session.transaction()
        finally:
            await database._sessions_manager.put_session(session)

    async def _run_async_dml_transient_retry_check(
        self,
        *,
        method_name: str,
        method_suffix: str,
        request_type: type,
        run_statement: Callable[..., Any],
        assert_sql: Callable[[Any], None],
    ) -> None:
        add_update_count(DML_SQL, 1)
        add_error(method_name, unavailable_status())
        add_error(method_name, resource_exhausted_status())
        add_error(method_name, internal_server_error_status("RST_STREAM"))

        database = await self.get_database()
        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await run_statement(transaction)
                transaction_id = transaction._transaction_id
                self.assertIsNotNone(transaction_id)
                self.assertFalse(transaction._lock.locked())

                self._assert_gapic_backoff_delays(sleep_mock)
                inline_requests = self._requests_of_type(request_type)
                self.assertEqual(len(inline_requests), 4)
                for request in inline_requests:
                    assert_sql(request)
                    self.assertEqual(request.seqno, 0)
                    self.assertTrue(
                        type(request.transaction)
                        .pb(request.transaction)
                        .HasField("begin")
                    )
                inline_segments = self._assert_same_request_incrementing_attempts(
                    database, method_suffix, expected_attempts=4
                )
                self.assertEqual(
                    self._timeouts_for_method(method_suffix), [30.0, 25.0, 20.0, 15.0]
                )

                sleep_mock.reset_mock()
                requests_before = len(inline_requests)
                segments_before = len(inline_segments)
                timeouts_before = len(self._timeouts_for_method(method_suffix))
                add_error(method_name, unavailable_status())
                add_error(method_name, internal_server_error_status("RST_STREAM"))

                await run_statement(transaction)

                self._assert_gapic_backoff_delays(sleep_mock, expected_count=2)
                followup_requests = self._requests_of_type(request_type)[
                    requests_before:
                ]
                self.assertEqual(len(followup_requests), 3)
                for request in followup_requests:
                    assert_sql(request)
                    self.assertEqual(request.seqno, 1)
                    self.assertEqual(request.transaction.id, transaction_id)
                followup_segments = self._assert_same_request_incrementing_attempts(
                    database,
                    method_suffix,
                    expected_attempts=3,
                    start_index=segments_before,
                )
                self.assertGreater(followup_segments[0][4], inline_segments[0][4])
                self.assertEqual(
                    self._timeouts_for_method(method_suffix)[timeouts_before:],
                    [30.0, 25.0, 20.0],
                )

    async def _run_async_dml_retry_disabled_and_non_retryable_check(
        self,
        *,
        method_name: str,
        method_suffix: str,
        run_statement: Callable[..., Any],
        permanent_error_message: str,
    ) -> None:
        add_update_count(DML_SQL, 1)
        database = await self.get_database()

        with _patch_async_retry_sleep() as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()

                for disabled_retry in (None, False):
                    with self.subTest(retry=disabled_retry):
                        count_before = len(self._segments_for_method(method_suffix))
                        add_error(method_name, unavailable_status())
                        with self.assertRaisesRegex(
                            ServiceUnavailable, "Service unavailable"
                        ) as raised_context:
                            await run_statement(transaction, retry=disabled_retry)
                        self._assert_single_failed_attempt(
                            database,
                            method_suffix,
                            count_before,
                            raised_context.exception,
                            sleep_mock,
                        )

                for label, error_status, exception_type, pattern in (
                    (
                        "non_retryable_internal",
                        internal_server_error_status(permanent_error_message),
                        InternalServerError,
                        permanent_error_message,
                    ),
                    ("aborted", aborted_status(), Aborted, "Transaction was aborted"),
                ):
                    with self.subTest(case=label):
                        count_before = len(self._segments_for_method(method_suffix))
                        add_error(method_name, error_status)
                        with self.assertRaisesRegex(
                            exception_type, pattern
                        ) as raised_context:
                            await run_statement(transaction)
                        self._assert_single_failed_attempt(
                            database,
                            method_suffix,
                            count_before,
                            raised_context.exception,
                            sleep_mock,
                        )

    async def _run_async_dml_custom_retry_and_timeout_check(
        self,
        *,
        method_name: str,
        method_suffix: str,
        run_statement: Callable[..., Any],
    ) -> None:
        add_update_count(DML_SQL, 1)
        custom_retry = AsyncRetry(
            predicate=if_exception_type(InvalidArgument), initial=0.01, maximum=0.01
        )
        database = await self.get_database()

        with _patch_async_retry_sleep(clock_step_seconds=2.0) as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()

                add_error(method_name, invalid_argument_status())
                await run_statement(transaction, retry=custom_retry, timeout=5.0)
                sleep_mock.assert_called_once()
                self._assert_same_request_incrementing_attempts(
                    database, method_suffix, expected_attempts=2
                )
                self.assertEqual(self._timeouts_for_method(method_suffix), [5.0, 3.0])

                sleep_mock.reset_mock()
                for error_status, exception_type, pattern in (
                    (unavailable_status(), ServiceUnavailable, "Service unavailable"),
                    (
                        internal_server_error_status("RST_STREAM"),
                        InternalServerError,
                        "RST_STREAM",
                    ),
                ):
                    count_before = len(self._segments_for_method(method_suffix))
                    add_error(method_name, error_status)
                    with self.assertRaisesRegex(
                        exception_type, pattern
                    ) as raised_context:
                        await run_statement(transaction, retry=custom_retry)
                    self._assert_single_failed_attempt(
                        database,
                        method_suffix,
                        count_before,
                        raised_context.exception,
                        sleep_mock,
                    )

                for disabled_timeout in (None, False):
                    with self.subTest(timeout=disabled_timeout):
                        count_before = len(self._timeouts_for_method(method_suffix))
                        await run_statement(transaction, timeout=disabled_timeout)
                        self.assertEqual(
                            self._timeouts_for_method(method_suffix)[count_before:],
                            [None],
                        )

    async def _run_async_execute_update(self, transaction: Any, **kwargs: Any) -> None:
        self.assertEqual(await transaction.execute_update(DML_SQL, **kwargs), 1)

    async def _run_async_batch_update(self, transaction: Any, **kwargs: Any) -> None:
        status, row_counts = await transaction.batch_update([DML_SQL], **kwargs)
        self.assertEqual(status.code, code_pb2.OK)
        self.assertEqual(row_counts, [1])

    async def test_async_execute_update_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        await self._run_async_dml_transient_retry_check(
            method_name=SpannerServicer.ExecuteSql.__name__,
            method_suffix="/ExecuteSql",
            request_type=ExecuteSqlRequest,
            run_statement=self._run_async_execute_update,
            assert_sql=lambda request: self.assertEqual(request.sql, DML_SQL),
        )

    async def test_async_execute_update_respects_retry_disabled_and_non_retryable_errors(
        self,
    ) -> None:
        await self._run_async_dml_retry_disabled_and_non_retryable_check(
            method_name=SpannerServicer.ExecuteSql.__name__,
            method_suffix="/ExecuteSql",
            run_statement=self._run_async_execute_update,
            permanent_error_message="permanent failure",
        )

    async def test_async_execute_update_respects_custom_retry_and_timeout_overrides(
        self,
    ) -> None:
        await self._run_async_dml_custom_retry_and_timeout_check(
            method_name=SpannerServicer.ExecuteSql.__name__,
            method_suffix="/ExecuteSql",
            run_statement=self._run_async_execute_update,
        )

    async def test_async_batch_update_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        await self._run_async_dml_transient_retry_check(
            method_name=SpannerServicer.ExecuteBatchDml.__name__,
            method_suffix="/ExecuteBatchDml",
            request_type=ExecuteBatchDmlRequest,
            run_statement=self._run_async_batch_update,
            assert_sql=lambda request: self.assertEqual(
                [statement.sql for statement in request.statements], [DML_SQL]
            ),
        )

    async def test_async_batch_update_respects_retry_disabled_and_non_retryable_errors(
        self,
    ) -> None:
        await self._run_async_dml_retry_disabled_and_non_retryable_check(
            method_name=SpannerServicer.ExecuteBatchDml.__name__,
            method_suffix="/ExecuteBatchDml",
            run_statement=self._run_async_batch_update,
            permanent_error_message="permanent batch failure",
        )

    async def test_async_batch_update_respects_custom_retry_and_timeout_overrides(
        self,
    ) -> None:
        await self._run_async_dml_custom_retry_and_timeout_check(
            method_name=SpannerServicer.ExecuteBatchDml.__name__,
            method_suffix="/ExecuteBatchDml",
            run_statement=self._run_async_batch_update,
        )

    async def test_async_rollback_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        add_error(SpannerServicer.Rollback.__name__, unavailable_status())
        add_error(SpannerServicer.Rollback.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.Rollback.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        database = await self.get_database()
        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                transaction_id = await transaction.begin()
                await transaction.rollback()
                self.assertTrue(transaction.rolled_back)

        self._assert_gapic_backoff_delays(sleep_mock)
        rollback_requests = self._requests_of_type(RollbackRequest)
        self.assertEqual(len(rollback_requests), 4)
        for request in rollback_requests:
            self.assertEqual(request.transaction_id, transaction_id)
        self._assert_same_request_incrementing_attempts(
            database, "/Rollback", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/Rollback"), [30.0, 25.0, 20.0, 15.0]
        )

    async def test_async_rollback_non_retryable_error_does_not_retry(self) -> None:
        add_error(
            SpannerServicer.Rollback.__name__,
            internal_server_error_status("permanent rollback failure"),
        )
        database = await self.get_database()

        with _patch_async_retry_sleep() as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                with self.assertRaisesRegex(
                    InternalServerError, "permanent rollback failure"
                ) as raised_context:
                    await transaction.rollback()
                self.assertFalse(transaction.rolled_back)

        self._assert_single_failed_attempt(
            database, "/Rollback", 0, raised_context.exception, sleep_mock
        )

    async def test_async_commit_retries_transient_errors_and_shrinks_timeout(
        self,
    ) -> None:
        initial_precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"initial-token", seq_num=1
        )
        add_error(SpannerServicer.Commit.__name__, unavailable_status())
        add_error(SpannerServicer.Commit.__name__, resource_exhausted_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000000))
        )

        database = await self.get_database()
        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                transaction_id = await transaction.begin()
                transaction._precommit_token = initial_precommit_token
                is_multiplexed = getattr(transaction._session, "is_multiplexed", False)
                transaction.insert(
                    table="Singers",
                    columns=("SingerId", "FirstName"),
                    values=[(1, "Marc")],
                )
                commit_timestamp = await transaction.commit()
                self.assertIsNotNone(commit_timestamp)
                self.assertEqual(transaction.committed, commit_timestamp)

        self._assert_gapic_backoff_delays(sleep_mock)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 4)
        for request in commit_requests:
            self.assertEqual(request.transaction_id, transaction_id)
            self.assertEqual(len(request.mutations), 1)
            if is_multiplexed:
                self.assertEqual(request.precommit_token, initial_precommit_token)
        self._assert_same_request_incrementing_attempts(
            database, "/Commit", expected_attempts=4
        )
        self.assertEqual(
            self._timeouts_for_method("/Commit"), [3600.0, 3595.0, 3590.0, 3585.0]
        )

    async def test_async_commit_non_retryable_and_aborted_errors_do_not_retry(
        self,
    ) -> None:
        database = await self.get_database()

        with _patch_async_retry_sleep() as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                for label, error_status, exception_type, pattern in (
                    (
                        "non_retryable_internal",
                        internal_server_error_status("permanent commit failure"),
                        InternalServerError,
                        "permanent commit failure",
                    ),
                    ("aborted", aborted_status(), Aborted, "Transaction was aborted"),
                ):
                    with self.subTest(case=label):
                        count_before = len(self._segments_for_method("/Commit"))
                        add_error(SpannerServicer.Commit.__name__, error_status)
                        with self.assertRaisesRegex(
                            exception_type, pattern
                        ) as raised_context:
                            await transaction.commit()
                        self.assertIsNone(transaction.committed)
                        self._assert_single_failed_attempt(
                            database,
                            "/Commit",
                            count_before,
                            raised_context.exception,
                            sleep_mock,
                        )

    async def test_async_commit_precommit_token_followup_retries_transient_errors(
        self,
    ) -> None:
        precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-retry", seq_num=1
        )
        self.spanner_service.add_commit_response(unavailable_status())
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=precommit_token)
        )
        self.spanner_service.add_commit_response(unavailable_status())
        self.spanner_service.add_commit_response(
            internal_server_error_status("RST_STREAM")
        )
        self.spanner_service.add_commit_response(
            CommitResponse(commit_timestamp=Timestamp(seconds=1700000001))
        )
        database = await self.get_database()

        with _patch_async_retry_sleep(clock_step_seconds=5.0) as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                transaction.insert(
                    table="Singers",
                    columns=("SingerId", "FirstName"),
                    values=[(1, "Marc")],
                )
                commit_timestamp = await transaction.commit()
                self.assertIsNotNone(commit_timestamp)
                self.assertEqual(transaction.committed, commit_timestamp)

        self.assertEqual(sleep_mock.call_count, 3)
        self._assert_gapic_backoff_delays(sleep_mock, expected_count=1, start_index=0)
        self._assert_gapic_backoff_delays(sleep_mock, expected_count=2, start_index=1)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 5)
        for initial_request in commit_requests[:2]:
            self.assertEqual(len(initial_request.mutations), 1)
        for followup_request in commit_requests[2:]:
            self.assertEqual(len(followup_request.mutations), 0)
            self.assertEqual(followup_request.precommit_token, precommit_token)

        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 5)
        self.assertEqual(segments[0][4], segments[1][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 2])
        self.assertGreater(segments[2][4], segments[1][4])
        self.assertEqual(segments[2][4], segments[3][4])
        self.assertEqual(segments[3][4], segments[4][4])
        self.assertEqual([segments[2][5], segments[3][5], segments[4][5]], [1, 2, 3])
        self.assertEqual(
            self._timeouts_for_method("/Commit"),
            [3600.0, 3595.0, 3600.0, 3595.0, 3590.0],
        )

    async def test_async_commit_precommit_token_followup_aborted_propagates(
        self,
    ) -> None:
        first_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-1", seq_num=1
        )
        database = await self.get_database()
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=first_token)
        )
        self.spanner_service.add_commit_response(aborted_status())
        with _patch_async_retry_sleep() as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                transaction.insert(
                    table="Singers",
                    columns=("SingerId", "FirstName"),
                    values=[(1, "Marc")],
                )
                with self.assertRaisesRegex(
                    Aborted, "Transaction was aborted"
                ) as raised_context:
                    await transaction.commit()
                self.assertIsNone(transaction.committed)

        sleep_mock.assert_not_called()
        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 2)
        self.assertGreater(segments[1][4], segments[0][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 1])
        self.assertEqual(
            raised_context.exception.request_id, self._format_segment(segments[1])
        )

    async def test_async_commit_precommit_token_does_not_loop_twice(self) -> None:
        first_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-1", seq_num=1
        )
        second_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token-2", seq_num=2
        )
        database = await self.get_database()
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=first_token)
        )
        self.spanner_service.add_commit_response(
            CommitResponse(precommit_token=second_token)
        )
        with _patch_async_retry_sleep() as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                transaction.insert(
                    table="Singers",
                    columns=("SingerId", "FirstName"),
                    values=[(1, "Marc")],
                )
                await transaction.commit()

        sleep_mock.assert_not_called()
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(commit_requests), 2)
        self.assertEqual(len(commit_requests[0].mutations), 1)
        self.assertEqual(len(commit_requests[1].mutations), 0)
        self.assertEqual(commit_requests[1].precommit_token, first_token)
        segments = self._segments_for_method("/Commit")
        self.assertEqual(len(segments), 2)
        self.assertGreater(segments[1][4], segments[0][4])
        self.assertEqual([segments[0][5], segments[1][5]], [1, 1])

    async def test_async_run_in_transaction_retries_unary_errors_without_replaying_callback(
        self,
    ) -> None:
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(
            SpannerServicer.Commit.__name__,
            internal_server_error_status("RST_STREAM"),
        )
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        database = await self.get_database()

        callback_attempts = 0

        async def unit_of_work(transaction: Any) -> int:
            nonlocal callback_attempts
            callback_attempts += 1
            return await transaction.execute_update(DML_SQL)

        with _patch_async_retry_sleep() as sleep_mock:
            row_count = await database.run_in_transaction(unit_of_work)

        self.assertEqual(row_count, 1)
        self.assertEqual(callback_attempts, 2)
        self.assertEqual(sleep_mock.call_count, 2)

        sql_segments = self._segments_for_method("/ExecuteSql")
        self.assertEqual(len(sql_segments), 3)
        self.assertEqual(sql_segments[0][4], sql_segments[1][4])
        self.assertEqual([sql_segments[0][5], sql_segments[1][5]], [1, 2])
        self.assertGreater(sql_segments[2][4], sql_segments[1][4])
        self.assertEqual(sql_segments[2][5], 1)

        commit_segments = self._segments_for_method("/Commit")
        self.assertEqual(len(commit_segments), 3)
        self.assertEqual(commit_segments[0][4], commit_segments[1][4])
        self.assertEqual([commit_segments[0][5], commit_segments[1][5]], [1, 2])
        self.assertGreater(commit_segments[2][4], commit_segments[1][4])
        self.assertEqual(commit_segments[2][5], 1)

    async def _assert_async_execute_update_timeout_exhaustion(
        self,
        *,
        expected_timeout_seconds: float,
        expected_wire_timeouts: list[float | None],
        clock_step_seconds: float,
        retry: Any = gapic_v1.method.DEFAULT,
        timeout: Any = None,
    ) -> None:
        database = await self.get_database()
        for _ in range(len(expected_wire_timeouts)):
            add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        kwargs: dict[str, Any] = {"timeout": timeout}
        if retry is not gapic_v1.method.DEFAULT:
            kwargs["retry"] = retry
        timeout_pattern = re.escape(
            f"Timeout of {expected_timeout_seconds:0.1f}s exceeded"
        )

        with _patch_async_retry_sleep(clock_step_seconds=clock_step_seconds):
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                segments_before = len(self._segments_for_method("/ExecuteSql"))
                timeouts_before = len(self._timeouts_for_method("/ExecuteSql"))
                with self.assertRaisesRegex(
                    RetryError, timeout_pattern
                ) as raised_context:
                    await transaction.execute_update(DML_SQL, **kwargs)

        segments = self._assert_same_request_incrementing_attempts(
            database,
            "/ExecuteSql",
            expected_attempts=len(expected_wire_timeouts),
            start_index=segments_before,
        )
        self.assertEqual(
            self._timeouts_for_method("/ExecuteSql")[timeouts_before:],
            expected_wire_timeouts,
        )
        self.assertIsInstance(raised_context.exception.cause, ServiceUnavailable)
        self.assertEqual(
            raised_context.exception.cause.request_id,
            self._format_segment(segments[-1]),
        )

    async def test_async_execute_update_explicit_shorter_timeout_caps_default_retry(
        self,
    ) -> None:
        await self._assert_async_execute_update_timeout_exhaustion(
            expected_timeout_seconds=10.0,
            expected_wire_timeouts=[10.0, 4.0],
            clock_step_seconds=6.0,
            timeout=10.0,
        )

    async def test_async_execute_update_explicit_longer_timeout_extends_default_retry(
        self,
    ) -> None:
        database = await self.get_database()
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())

        with _patch_async_retry_sleep(clock_step_seconds=35.0) as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                row_count = await transaction.execute_update(DML_SQL, timeout=120.0)

        self.assertEqual(row_count, 1)
        self.assertEqual(sleep_mock.call_count, 2)
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=3
        )
        self.assertEqual(self._timeouts_for_method("/ExecuteSql"), [120.0, 85.0, 50.0])

    async def test_async_execute_update_explicit_longer_retry_not_cut_short_by_default_timeout(
        self,
    ) -> None:
        database = await self.get_database()
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
        long_retry = AsyncRetry(
            predicate=if_exception_type(ServiceUnavailable),
            initial=0.25,
            maximum=1.0,
            timeout=300.0,
        )

        with _patch_async_retry_sleep(clock_step_seconds=35.0) as sleep_mock:
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                row_count = await transaction.execute_update(DML_SQL, retry=long_retry)

        self.assertEqual(row_count, 1)
        self.assertEqual(sleep_mock.call_count, 2)
        self._assert_same_request_incrementing_attempts(
            database, "/ExecuteSql", expected_attempts=3
        )
        self.assertEqual(self._timeouts_for_method("/ExecuteSql"), [30.0, 30.0, 30.0])
        self.assertEqual(long_retry.timeout, 300.0)

    async def test_async_execute_update_explicit_timeout_caps_explicit_longer_and_unbounded_retry(
        self,
    ) -> None:
        for retry_timeout in (300.0, None):
            with self.subTest(retry_timeout=retry_timeout):
                custom_retry = AsyncRetry(
                    predicate=if_exception_type(ServiceUnavailable),
                    initial=0.25,
                    maximum=1.0,
                    timeout=retry_timeout,
                )
                await self._assert_async_execute_update_timeout_exhaustion(
                    expected_timeout_seconds=10.0,
                    expected_wire_timeouts=[10.0, 4.0],
                    clock_step_seconds=6.0,
                    retry=custom_retry,
                    timeout=10.0,
                )
                self.assertEqual(custom_retry.timeout, retry_timeout)

    async def test_async_execute_update_explicit_timeout_fails_fast_when_explicit_retry_backoff_exceeds_budget(
        self,
    ) -> None:
        database = await self.get_database()
        for retry_timeout in (300.0, None):
            with self.subTest(retry_timeout=retry_timeout):
                add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())
                custom_retry = AsyncRetry(
                    predicate=if_exception_type(ServiceUnavailable),
                    initial=0.25,
                    maximum=1.0,
                    timeout=retry_timeout,
                )
                with (
                    _patch_async_retry_sleep() as sleep_mock,
                    mock.patch.object(
                        retry_unary_async,
                        "exponential_sleep_generator",
                        return_value=iter([15.0]),
                    ),
                ):
                    async with self._checkout_transaction(database) as transaction:
                        await transaction.begin()
                        segments_before = len(self._segments_for_method("/ExecuteSql"))
                        timeouts_before = len(self._timeouts_for_method("/ExecuteSql"))
                        with self.assertRaisesRegex(
                            RetryError, re.escape("Timeout of 10.0s exceeded")
                        ) as raised_context:
                            await transaction.execute_update(
                                DML_SQL, retry=custom_retry, timeout=10.0
                            )

                sleep_mock.assert_not_called()
                segments = self._assert_same_request_incrementing_attempts(
                    database,
                    "/ExecuteSql",
                    expected_attempts=1,
                    start_index=segments_before,
                )
                self.assertEqual(
                    self._timeouts_for_method("/ExecuteSql")[timeouts_before:],
                    [10.0],
                )
                self.assertIsInstance(
                    raised_context.exception.cause, ServiceUnavailable
                )
                self.assertEqual(
                    raised_context.exception.cause.request_id,
                    self._format_segment(segments[0]),
                )
                self.assertEqual(custom_retry.timeout, retry_timeout)

    async def test_async_execute_update_tighter_explicit_retry_stops_before_explicit_timeout(
        self,
    ) -> None:
        custom_retry = AsyncRetry(
            predicate=if_exception_type(ServiceUnavailable),
            initial=0.25,
            maximum=1.0,
            timeout=5.0,
        )
        await self._assert_async_execute_update_timeout_exhaustion(
            expected_timeout_seconds=5.0,
            expected_wire_timeouts=[60.0, 54.5],
            clock_step_seconds=5.5,
            retry=custom_retry,
            timeout=60.0,
        )

    async def test_async_execute_update_sub_second_remaining_timeout_does_not_reset(
        self,
    ) -> None:
        database = await self.get_database()
        add_update_count(DML_SQL, 1)
        add_error(SpannerServicer.ExecuteSql.__name__, unavailable_status())

        with (
            self._floor_forwarded_timeout(30.0),
            _patch_async_retry_sleep(clock_step_seconds=9.5) as sleep_mock,
        ):
            async with self._checkout_transaction(database) as transaction:
                await transaction.begin()
                row_count = await transaction.execute_update(DML_SQL, timeout=10.0)

        self.assertEqual(row_count, 1)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(self._timeouts_for_method("/ExecuteSql"), [10.0, 0.5])
