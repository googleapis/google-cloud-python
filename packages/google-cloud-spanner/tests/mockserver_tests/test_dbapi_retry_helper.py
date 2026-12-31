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

"""End-to-end mockserver tests for DB-API transaction retry error handling."""

import gc
import weakref
from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

from google.api_core.exceptions import (
    Aborted,
    FailedPrecondition,
    InternalServerError,
)
from google.protobuf import any_pb2
from google.protobuf.duration_pb2 import Duration
from google.rpc import code_pb2, status_pb2
from google.rpc.error_details_pb2 import RetryInfo
from grpc_status._common import code_to_grpc_status_code
from grpc_status.rpc_status import _Status

from google.cloud.spanner_dbapi import Connection, transaction_helper
from google.cloud.spanner_dbapi.checksum import RETRY_ABORTED_ERROR
from google.cloud.spanner_dbapi.exceptions import (
    InterfaceError,
    OperationalError,
    ProgrammingError,
    RetryAborted,
)
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    PartialResultSet,
    ResultSetMetadata,
    ResultSetStats,
    RollbackRequest,
    StructType,
    Type,
    TypeCode,
)
from google.cloud.spanner_v1._helpers import _MAX_RETRY_DELAY_SECS, _make_value_pb
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from tests._helpers import is_multiplexed_enabled
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_execute_streaming_sql_error,
    add_execute_streaming_sql_results,
    add_single_result,
    add_update_count,
)
from tests.mockserver_tests.mock_spanner import (
    PartialResultSetConfig,
    SpannerServicer,
)

_BATCH_INSERT_SQL = "insert into singers (id, name) values (1, 'Some Singer')"
_UPDATE_SQL = "update singers set name = 'Updated' where id = 1"
_SELECT_SQL = "select name from singers where id = 1"


def _aborted_status_with_retry_info(
    seconds: int = 0,
    nanos: int = 0,
    *,
    use_status_details: bool = False,
) -> _Status:
    retry_info = RetryInfo(retry_delay=Duration(seconds=seconds, nanos=nanos))
    if use_status_details:
        packed_detail = any_pb2.Any()
        packed_detail.Pack(retry_info)
        error = status_pb2.Status(
            code=code_pb2.ABORTED,
            message="Transaction was aborted.",
            details=[packed_detail],
        )
        trailing_metadata = (("grpc-status-details-bin", error.SerializeToString()),)
    else:
        error = status_pb2.Status(
            code=code_pb2.ABORTED,
            message="Transaction was aborted.",
        )
        trailing_metadata = (
            ("grpc-status-details-bin", error.SerializeToString()),
            ("google.rpc.retryinfo-bin", retry_info.SerializeToString()),
        )
    return _Status(
        code=code_to_grpc_status_code(error.code),
        details=error.message,
        trailing_metadata=trailing_metadata,
    )


def _rpc_status(code: code_pb2.Code, message: str) -> _Status:
    error = status_pb2.Status(code=code, message=message)
    return _Status(
        code=code_to_grpc_status_code(error.code),
        details=error.message,
        trailing_metadata=(("grpc-status-details-bin", error.SerializeToString()),),
    )


class TestDbapiRetryHelper(MockServerTestBase):
    def setUp(self):
        super().setUp()
        add_update_count(_BATCH_INSERT_SQL, 1)
        add_update_count(_UPDATE_SQL, 1)

    def tearDown(self):
        self.spanner_service.mock_spanner._errors_list = {}
        super().tearDown()

    @contextmanager
    def _open_connection(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            yield connection
        finally:
            connection.close()

    @contextmanager
    def _patch_retry_sleep(self):
        sleep_mock = mock.Mock()
        with mock.patch.object(
            transaction_helper, "time", SimpleNamespace(sleep=sleep_mock)
        ):
            yield sleep_mock

    def _requests_of_type(self, request_type):
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    def _previous_transaction_ids(self):
        previous_ids = []
        for request in self.spanner_service.requests:
            if isinstance(request, BeginTransactionRequest):
                previous_ids.append(
                    request.options.read_write.multiplexed_session_previous_transaction_id
                )
            elif (
                isinstance(request, (ExecuteSqlRequest, ExecuteBatchDmlRequest))
                and "begin" in request.transaction
            ):
                previous_ids.append(
                    request.transaction.begin.read_write.multiplexed_session_previous_transaction_id
                )
        return previous_ids

    def _assert_previous_transaction_ids(self, expected_multiplexed_ids):
        if is_multiplexed_enabled(TransactionType.READ_WRITE):
            self.assertEqual(self._previous_transaction_ids(), expected_multiplexed_ids)
        else:
            self.assertEqual(
                self._previous_transaction_ids(),
                [b""] * len(expected_multiplexed_ids),
            )

    def test_previously_succeeding_statement_fails_on_retry_raises_retry_aborted(self):
        """Verifies that if a statement succeeds on the initial attempt, commit
        is aborted, and replaying that statement during retry fails with a
        non-Aborted error, commit raises RetryAborted.
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.executemany(_BATCH_INSERT_SQL, [()])
                cursor.execute(_UPDATE_SQL)
                self.assertEqual(cursor.rowcount, 1)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _rpc_status(code_pb2.INTERNAL, "unexpected replay failure"),
            )

            with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                connection.commit()
        finally:
            connection.close()

    def test_matching_grpc_error_with_different_request_ids_commits_on_retry(self):
        """Verifies retry when the application catches a failed statement and
        continues the transaction. When commit later aborts and the transaction
        is replayed, the client attaches a new request_id to each RPC, so retry
        must compare the underlying gRPC status code and message while ignoring
        request_id.
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.executemany(_BATCH_INSERT_SQL, [()])

                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    _rpc_status(code_pb2.INVALID_ARGUMENT, "Division by zero"),
                )
                with self.assertRaises(ProgrammingError) as first_failure:
                    cursor.execute(_UPDATE_SQL)
                first_request_id = getattr(
                    first_failure.exception.__cause__, "request_id", None
                )
                self.assertIsNotNone(first_request_id)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _rpc_status(code_pb2.INVALID_ARGUMENT, "Division by zero"),
            )
            connection.commit()

            execute_sql_requests = [
                request
                for request in self.spanner_service.requests
                if type(request).__name__ == "ExecuteSqlRequest"
            ]
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if type(request).__name__ == "CommitRequest"
            ]
            self.assertEqual(len(execute_sql_requests), 2)
            self.assertEqual(len(commit_requests), 2)
        finally:
            connection.close()

    def test_different_grpc_message_on_retry_raises_retry_aborted(self):
        """Verifies retry when the application catches a failed statement, commit
        later aborts, and replaying that statement fails with the same gRPC
        status code but a different error message. Because the error message
        changed, commit must raise RetryAborted.
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.executemany(_BATCH_INSERT_SQL, [()])

                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    _rpc_status(code_pb2.INVALID_ARGUMENT, "Division by zero"),
                )
                with self.assertRaises(ProgrammingError):
                    cursor.execute(_UPDATE_SQL)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _rpc_status(code_pb2.INVALID_ARGUMENT, "Out of range"),
            )
            with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                connection.commit()
        finally:
            connection.close()

    def test_max_internal_retries_exceeded_raises_aborted(self):
        """Verifies that when Aborted errors occur repeatedly within a single
        transaction and exceed MAX_INTERNAL_RETRIES, the client stops retrying
        and raises Aborted to the caller.
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.executemany(_BATCH_INSERT_SQL, [()])
                cursor.execute(_UPDATE_SQL)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())

            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES", 2
            ):
                with self.assertRaises(Aborted):
                    connection.commit()
        finally:
            connection.close()

    def test_commit_repeated_aborts_retry_iteratively_and_honor_retry_info(self):
        """Verifies repeated Commit Aborted errors retry iteratively, honor each
        Commit RetryInfo delay before replaying statements, and propagate
        previous_transaction_id on multiplexed sessions.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Updated",)])

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                self.assertEqual(cursor.rowcount, 1)
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchall(), [("Updated",)])

            for nanos in (10_000_000, 20_000_000, 30_000_000):
                add_error(
                    SpannerServicer.Commit.__name__,
                    _aborted_status_with_retry_info(nanos=nanos),
                )

            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as sleep_mock:
                connection.commit()

            self.assertEqual(
                sleep_mock.call_args_list,
                [mock.call(0.01), mock.call(0.02), mock.call(0.03)],
            )
            commit_requests = self._requests_of_type(CommitRequest)
            self.assertEqual(len(commit_requests), 4)
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 8)

            self._assert_previous_transaction_ids(
                [b""] + [request.transaction_id for request in commit_requests[:-1]]
            )

    def test_commit_buffered_ddl_flushed_only_once_across_commit_aborts(self):
        """Verifies buffered DDL statements execute once outside the Commit
        retry loop even when Commit aborts multiple times.
        """
        ddl_statement = (
            "CREATE TABLE singers (id INT64, name STRING(1024)) PRIMARY KEY (id)"
        )

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                # Execute DDL after DML so it stays buffered until commit().
                cursor.execute(ddl_statement)

            self.assertEqual(len(self.database_admin_service.requests), 0)
            for _ in range(2):
                add_error(SpannerServicer.Commit.__name__, aborted_status())

            with mock.patch("google.cloud.spanner_dbapi.transaction_helper.time.sleep"):
                connection.commit()

            self.assertEqual(len(self.database_admin_service.requests), 1)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 3)

    def test_commit_repeated_aborts_exceeding_max_retries_raises_aborted(self):
        """Verifies repeated Commit Aborted errors stop at MAX_INTERNAL_RETRIES
        without sleeping after the final abort, without issuing redundant
        rollbacks, and leave the connection clean for subsequent transactions.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                self.assertEqual(cursor.rowcount, 1)

            for nanos in (10_000_000, 20_000_000, 30_000_000, 40_000_000):
                add_error(
                    SpannerServicer.Commit.__name__,
                    _aborted_status_with_retry_info(nanos=nanos),
                )

            with (
                mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES",
                    3,
                ),
                mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                ) as sleep_mock,
            ):
                with self.assertRaisesRegex(Aborted, "Transaction was aborted."):
                    connection.commit()

            self.assertEqual(
                sleep_mock.call_args_list,
                [mock.call(0.01), mock.call(0.02), mock.call(0.03)],
            )
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 4)
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

            # Connection state was reset cleanly so a new transaction succeeds
            # without leaking previous_transaction_id from the aborted transaction.
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.commit()
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 5)
            self.assertEqual(self._previous_transaction_ids()[-1], b"")

    def test_commit_non_aborted_error_propagates_without_retry_or_rollback(self):
        """Verifies definitive non-Aborted Commit failures propagate directly
        without retrying or issuing a redundant Rollback RPC.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)

            add_error(
                SpannerServicer.Commit.__name__,
                _rpc_status(code_pb2.FAILED_PRECONDITION, "commit rejected"),
            )

            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as sleep_mock:
                with self.assertRaisesRegex(FailedPrecondition, "commit rejected"):
                    connection.commit()

            sleep_mock.assert_not_called()
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_commit_aborted_caps_oversized_retry_info_at_max_delay(self):
        """Verifies DB-API caps oversized server-supplied RetryInfo durations
        at the maximum retry delay.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)

            add_error(
                SpannerServicer.Commit.__name__,
                _aborted_status_with_retry_info(seconds=3600, use_status_details=True),
            )

            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as sleep_mock:
                connection.commit()

            sleep_mock.assert_called_once_with(_MAX_RETRY_DELAY_SECS)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)

    def test_commit_aborted_without_retry_info_uses_exponential_backoff(self):
        """Verifies Commit Aborted errors without RetryInfo fall back to
        exponential backoff across successive attempts.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)

            for _ in range(3):
                add_error(
                    SpannerServicer.Commit.__name__,
                    _rpc_status(code_pb2.ABORTED, "Transaction was aborted."),
                )

            with (
                mock.patch(
                    "google.cloud.spanner_v1._helpers.random.random", return_value=1.0
                ),
                mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                ) as sleep_mock,
            ):
                connection.commit()

            delays = [call.args[0] for call in sleep_mock.call_args_list]
            self.assertEqual(len(delays), 3)
            self.assertAlmostEqual(delays[0], 0.02)
            self.assertAlmostEqual(delays[1], 0.02 * 1.3)
            self.assertAlmostEqual(delays[2], 0.02 * (1.3**2))
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 4)

    def test_commit_mid_replay_abort_preserves_previous_transaction_id(self):
        """Verifies a pre-begin Aborted during statement replay honors the
        replay RetryInfo delay, does not roll back, and preserves the original
        aborted transaction ID on the next attempt.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)

            add_error(
                SpannerServicer.Commit.__name__,
                _aborted_status_with_retry_info(
                    nanos=20_000_000, use_status_details=True
                ),
            )
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _aborted_status_with_retry_info(
                    nanos=40_000_000, use_status_details=True
                ),
            )

            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as sleep_mock:
                connection.commit()

            self.assertEqual(
                sleep_mock.call_args_list,
                [mock.call(0.02), mock.call(0.04)],
            )
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)
            commit_requests = self._requests_of_type(CommitRequest)
            self.assertEqual(len(commit_requests), 2)
            first_transaction_id = commit_requests[0].transaction_id
            self.assertTrue(first_transaction_id)
            self._assert_previous_transaction_ids(
                [b"", first_transaction_id, first_transaction_id]
            )

    def _first_existing_transaction_id(self) -> bytes:
        transaction_id = next(
            request.transaction.id
            for request in self.spanner_service.requests
            if isinstance(request, (ExecuteSqlRequest, ExecuteBatchDmlRequest))
            and "id" in request.transaction
        )
        self.assertTrue(transaction_id)
        return transaction_id

    def test_execute_aborted_honors_retry_info_and_previous_transaction_id(self):
        """Verifies Aborted during cursor.execute() honors RetryInfo, replays
        the transaction with previous_transaction_id, and commits.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    _aborted_status_with_retry_info(
                        nanos=15_000_000, use_status_details=True
                    ),
                )
                with mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                ) as sleep_mock:
                    cursor.execute(_UPDATE_SQL)
            connection.commit()

            sleep_mock.assert_called_once_with(0.015)
            self._assert_previous_transaction_ids(
                [b"", self._first_existing_transaction_id()]
            )

    def test_fetchall_aborted_honors_retry_info_and_previous_transaction_id(self):
        """Verifies mid-stream Aborted during cursor.fetchall() honors
        RetryInfo, replays the transaction with previous_transaction_id, and
        commits.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                add_execute_streaming_sql_error(
                    _SELECT_SQL,
                    1,
                    _aborted_status_with_retry_info(
                        nanos=25_000_000, use_status_details=True
                    ),
                )
                cursor.execute(_SELECT_SQL)
                with mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                ) as sleep_mock:
                    self.assertEqual(cursor.fetchall(), [("Row1",), ("Row2",)])
            connection.commit()

            sleep_mock.assert_called_once_with(0.025)
            self._assert_previous_transaction_ids(
                [b"", self._first_existing_transaction_id()]
            )

    def test_batch_dml_grpc_aborted_honors_retry_info_and_previous_transaction_id(self):
        """Verifies gRPC-level Aborted during cursor.executemany() honors
        RetryInfo, replays the transaction with previous_transaction_id, and
        commits.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                add_error(
                    SpannerServicer.ExecuteBatchDml.__name__,
                    _aborted_status_with_retry_info(
                        nanos=35_000_000, use_status_details=True
                    ),
                )
                with mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                ) as sleep_mock:
                    cursor.executemany(_BATCH_INSERT_SQL, [()])
            connection.commit()

            sleep_mock.assert_called_once_with(0.035)
            self._assert_previous_transaction_ids(
                [b"", self._first_existing_transaction_id()]
            )

    def test_batch_dml_aborted_during_replay_retries_and_commits(self):
        """Verifies an in-payload Batch DML Aborted raised during statement
        replay propagates back to retry_transaction() and recovers cleanly.
        """
        packed_detail = any_pb2.Any()
        packed_detail.Pack(RetryInfo(retry_delay=Duration(seconds=0, nanos=30_000_000)))
        aborted_rpc_status = status_pb2.Status(
            code=code_pb2.ABORTED,
            message="Batch DML aborted during replay",
            details=[packed_detail],
        )

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.executemany(_BATCH_INSERT_SQL, [()])

            add_error(
                SpannerServicer.Commit.__name__,
                _aborted_status_with_retry_info(
                    nanos=10_000_000, use_status_details=True
                ),
            )
            self.spanner_service.add_batch_dml_response_status(aborted_rpc_status)

            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as sleep_mock:
                connection.commit()

            self.assertEqual(
                sleep_mock.call_args_list,
                [mock.call(0.01), mock.call(0.03)],
            )
            self.assertEqual(len(self._requests_of_type(ExecuteBatchDmlRequest)), 3)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)

    def test_autocommit_batch_dml_in_payload_aborted_honors_retry_info(self):
        """Verifies autocommit Batch DML returning an in-payload ABORTED status
        with packed RetryInfo honors the delay and retries via run_in_transaction.
        """
        packed_detail = any_pb2.Any()
        packed_detail.Pack(RetryInfo(retry_delay=Duration(seconds=0, nanos=55_000_000)))
        aborted_rpc_status = status_pb2.Status(
            code=code_pb2.ABORTED,
            message="Autocommit Batch DML aborted",
            details=[packed_detail],
        )

        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            self.spanner_service.add_batch_dml_response_status(aborted_rpc_status)
            with mock.patch(
                "google.cloud.spanner_v1._helpers.time.sleep"
            ) as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.executemany(_BATCH_INSERT_SQL, [()])
        finally:
            connection.close()

        sleep_mock.assert_called_once_with(0.055)
        self.assertEqual(len(self._requests_of_type(ExecuteBatchDmlRequest)), 2)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_commit_retry_aborted_rolls_back_replayed_transaction(self):
        """Verifies that if replay starts a new Spanner transaction and then
        raises RetryAborted, commit() rolls back the newly started transaction
        so server-side locks are released immediately.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.executemany(_BATCH_INSERT_SQL, [()])
                cursor.execute(_UPDATE_SQL)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _rpc_status(code_pb2.INTERNAL, "unexpected replay failure"),
            )

            with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                connection.commit()

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_batch_dml_in_payload_aborted_honors_retry_info_and_previous_transaction_id(
        self,
    ):
        """Verifies ExecuteBatchDml returning gRPC OK with an in-payload
        ABORTED status carrying packed RetryInfo honors the delay, replays the
        transaction with previous_transaction_id, and commits successfully.
        """
        packed_detail = any_pb2.Any()
        packed_detail.Pack(RetryInfo(retry_delay=Duration(seconds=0, nanos=45_000_000)))
        aborted_rpc_status = status_pb2.Status(
            code=code_pb2.ABORTED,
            message="Batch DML payload aborted",
            details=[packed_detail],
        )

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                self.spanner_service.add_batch_dml_response_status(aborted_rpc_status)
                with mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                ) as sleep_mock:
                    cursor.executemany(_BATCH_INSERT_SQL, [()])
            connection.commit()

            sleep_mock.assert_called_once_with(0.045)
            batch_dml_requests = self._requests_of_type(ExecuteBatchDmlRequest)
            self.assertEqual(len(batch_dml_requests), 2)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

            first_transaction_id = batch_dml_requests[0].transaction.id
            self.assertTrue(first_transaction_id)
            self._assert_previous_transaction_ids([b"", first_transaction_id])

    def test_batch_dml_first_statement_preserves_previous_id_across_pre_begin_abort(
        self,
    ):
        """Verifies a first-statement Batch DML that aborts after beginning a
        transaction and then aborts pre-begin on the retry preserves the
        original transaction ID across consecutive retry_transaction() calls.
        """
        aborted_rpc_status = status_pb2.Status(
            code=code_pb2.ABORTED,
            message="Batch DML payload aborted",
        )
        with self._open_connection() as connection:
            self.spanner_service.add_batch_dml_response_status(
                aborted_rpc_status, include_transaction_id=True
            )
            self.spanner_service.add_batch_dml_response_status(
                aborted_rpc_status, include_transaction_id=False
            )
            with mock.patch("google.cloud.spanner_dbapi.transaction_helper.time.sleep"):
                with connection.cursor() as cursor:
                    cursor.executemany(_BATCH_INSERT_SQL, [()])
            connection.commit()

            batch_dml_requests = self._requests_of_type(ExecuteBatchDmlRequest)
            self.assertEqual(len(batch_dml_requests), 3)
            commit_requests = self._requests_of_type(CommitRequest)
            self.assertEqual(len(commit_requests), 1)

            previous_ids = self._previous_transaction_ids()
            self.assertEqual(len(previous_ids), 3)
            self.assertEqual(previous_ids[0], b"")
            if is_multiplexed_enabled(TransactionType.READ_WRITE):
                self.assertTrue(previous_ids[1])
                self.assertEqual(previous_ids[2], previous_ids[1])
                self.assertNotEqual(previous_ids[1], commit_requests[0].transaction_id)
            else:
                self.assertEqual(previous_ids, [b"", b"", b""])

    def test_stale_cursor_abort_after_commit_does_not_leak_previous_transaction_id(
        self,
    ):
        """Verifies a mid-stream Aborted from a stale cursor after commit does
        not capture the committed transaction ID, sleep, or start a retry
        transaction.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())

        with self._open_connection() as connection:
            stale_cursor = connection.cursor()
            stale_cursor.execute(_SELECT_SQL)
            connection.commit()

            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as sleep_mock:
                with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                    stale_cursor.fetchall()
            sleep_mock.assert_not_called()
            self.assertFalse(connection._spanner_transaction_started)

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.commit()
            self.assertEqual(self._previous_transaction_ids(), [b""])

    def test_stale_cursor_abort_leaves_active_transaction_intact(self):
        """Verifies a mid-stream Aborted from a stale cursor belonging to a
        prior transaction propagates without sleeping, rolling back, or
        polluting the current healthy transaction.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())

        with self._open_connection() as connection:
            stale_cursor = connection.cursor()
            stale_cursor.execute(_SELECT_SQL)
            connection.commit()

            with connection.cursor() as active_cursor:
                active_cursor.execute(_UPDATE_SQL)

            self.spanner_service.clear_requests()
            with mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as sleep_mock:
                with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                    stale_cursor.fetchall()
            sleep_mock.assert_not_called()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 0)
            self.assertTrue(connection._spanner_transaction_started)

            # Force a commit abort on the active transaction to also prove
            # stale_cursor's failed fetch was not recorded into its replay log.
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with mock.patch("google.cloud.spanner_dbapi.transaction_helper.time.sleep"):
                connection.commit()
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 1)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)

    def test_transaction_after_rollback_does_not_leak_previous_transaction_id(self):
        """Verifies a transaction started after rollback does not carry the
        rolled-back transaction's ID.
        """
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.rollback()

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.commit()
            self.assertEqual(self._previous_transaction_ids(), [b""])

    def test_exhausted_execute_retry_requires_rollback_before_new_work(self):
        """Verifies exhausting MAX_INTERNAL_RETRIES mid-transaction marks the
        transaction aborted so follow-up statements, batch DML, commit(), and
        autocommit=True fail with OperationalError until rollback() is called.
        """
        aborted_message = (
            "This transaction has already been aborted. "
            "Rollback this transaction to start a new one."
        )
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__, aborted_status()
                )
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__, aborted_status()
                )
                with (
                    mock.patch(
                        "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES",
                        1,
                    ),
                    mock.patch(
                        "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                    ),
                ):
                    with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                        cursor.execute(_UPDATE_SQL)
            self.assertFalse(connection._spanner_transaction_started)
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(OperationalError, aborted_message):
                    cursor.execute(_UPDATE_SQL)
                with self.assertRaisesRegex(OperationalError, aborted_message):
                    cursor.executemany(_BATCH_INSERT_SQL, [()])
            with self.assertRaisesRegex(OperationalError, aborted_message):
                connection.commit()
            with self.assertRaisesRegex(OperationalError, aborted_message):
                connection.autocommit = True
            self.assertFalse(connection.autocommit)
            self.assertEqual(self.spanner_service.requests, [])

            connection.rollback()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.commit()
            self.assertEqual(self._previous_transaction_ids(), [b""])

    def test_replay_retry_aborted_mid_transaction_requires_rollback_before_new_work(
        self,
    ):
        """Verifies a mid-transaction RetryAborted rolls back the replayed
        backend transaction and blocks follow-up statements and commit() until
        rollback() is called.
        """
        aborted_message = (
            "This transaction has already been aborted. "
            "Rollback this transaction to start a new one."
        )
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",)])

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchall(), [("Row1",)])

                add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row2",)])
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__, aborted_status()
                )
                with mock.patch(
                    "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                ):
                    with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                        cursor.execute(_UPDATE_SQL)

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)
            self.assertFalse(connection._spanner_transaction_started)

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(OperationalError, aborted_message):
                    cursor.execute(_UPDATE_SQL)
            with self.assertRaisesRegex(OperationalError, aborted_message):
                connection.commit()
            self.assertEqual(self.spanner_service.requests, [])

            connection.rollback()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.commit()
            self.assertEqual(self._previous_transaction_ids(), [b""])

    def test_commit_ddl_failure_rolls_back_active_rw_transaction(self):
        """Verifies a failing buffered DDL update during commit() rolls back
        the active read-write transaction without sending Commit.
        """
        ddl_statement = "CREATE TABLE Singers (Id INT64) PRIMARY KEY (Id)"
        self.database_admin_service.add_error(
            _rpc_status(code_pb2.FAILED_PRECONDITION, "DDL update failed")
        )

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                cursor.execute(ddl_statement)

            with self.assertRaisesRegex(FailedPrecondition, "DDL update failed"):
                connection.commit()

            self.assertEqual(len(self.database_admin_service.requests), 1)
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 0)

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.commit()
            self.assertEqual(self._previous_transaction_ids(), [b""])

    def test_context_manager_propagates_aborted_and_closes_connection_on_exhausted_retry(
        self,
    ):
        """Verifies an Aborted escaping a ``with connection:`` block is not
        masked by OperationalError in __exit__ and still closes the connection
        and releases the session.
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False

        with (
            mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES",
                1,
            ),
            mock.patch("google.cloud.spanner_dbapi.transaction_helper.time.sleep"),
        ):
            with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                with connection:
                    with connection.cursor() as cursor:
                        cursor.execute(_UPDATE_SQL)
                        add_error(
                            SpannerServicer.ExecuteStreamingSql.__name__,
                            aborted_status(),
                        )
                        add_error(
                            SpannerServicer.ExecuteStreamingSql.__name__,
                            aborted_status(),
                        )
                        cursor.execute(_UPDATE_SQL)

        self.assertTrue(connection.is_closed)
        self.assertIsNone(connection._session)
        self.assertIsNone(connection._aborted_transaction_error)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 0)

    def test_context_manager_normal_exit_after_caught_abort_raises_and_closes(self):
        """Verifies exiting ``with connection:`` normally after swallowing an
        unrecoverable abort raises OperationalError from commit() instead of
        silently succeeding, while still closing the connection.
        """
        aborted_message = (
            "This transaction has already been aborted. "
            "Rollback this transaction to start a new one."
        )
        connection = Connection(self.instance, self.database)
        connection.autocommit = False

        with (
            mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES",
                1,
            ),
            mock.patch("google.cloud.spanner_dbapi.transaction_helper.time.sleep"),
        ):
            with self.assertRaisesRegex(OperationalError, aborted_message):
                with connection:
                    with connection.cursor() as cursor:
                        cursor.execute(_UPDATE_SQL)
                        add_error(
                            SpannerServicer.ExecuteStreamingSql.__name__,
                            aborted_status(),
                        )
                        add_error(
                            SpannerServicer.ExecuteStreamingSql.__name__,
                            aborted_status(),
                        )
                        try:
                            cursor.execute(_UPDATE_SQL)
                        except Aborted:
                            pass

        self.assertTrue(connection.is_closed)
        self.assertIsNone(connection._aborted_transaction_error)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 0)

    def test_context_manager_rolls_back_and_closes_on_non_abort_exception(self):
        """Verifies a non-abort exception escaping ``with connection:`` rolls
        back the active transaction instead of committing partial work, and
        closes the connection.
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False

        with self.assertRaisesRegex(ValueError, "application failure"):
            with connection:
                with connection.cursor() as cursor:
                    cursor.execute(_UPDATE_SQL)
                raise ValueError("application failure")

        self.assertTrue(connection.is_closed)
        self.assertIsNone(connection._session)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 0)

    def test_context_manager_preserves_original_exception_when_rollback_fails(self):
        """Verifies a secondary rollback failure in ``Connection.__exit__`` is
        logged and does not mask the original exception escaping the block.
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        add_error(
            SpannerServicer.Rollback.__name__,
            _rpc_status(code_pb2.INTERNAL, "rollback failed"),
        )

        with self.assertLogs(
            "google.cloud.spanner_dbapi.connection", level="WARNING"
        ) as captured_logs:
            with self.assertRaisesRegex(ValueError, "application failure"):
                with connection:
                    with connection.cursor() as cursor:
                        cursor.execute(_UPDATE_SQL)
                    raise ValueError("application failure")

        self.assertTrue(
            any(
                "Failed to roll back transaction" in msg for msg in captured_logs.output
            )
        )
        self.assertTrue(connection.is_closed)
        self.assertIsNone(connection._session)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 0)

    def test_cursor_iteration_midstream_aborted_retries_and_preserves_order(self):
        """Verifies mid-stream Aborted during ``for row in cursor:`` honors
        RetryInfo, replays with previous_transaction_id, yields each row once,
        preserves cursor.description, and commits cleanly.
        """
        add_single_result(
            _SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",), ("Row3",)]
        )
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                add_execute_streaming_sql_error(
                    _SELECT_SQL,
                    1,
                    _aborted_status_with_retry_info(
                        nanos=25_000_000, use_status_details=True
                    ),
                )
                cursor.execute(_SELECT_SQL)
                with self._patch_retry_sleep() as sleep_mock:
                    rows = [row for row in cursor]
                self.assertEqual(rows, [("Row1",), ("Row2",), ("Row3",)])
                self.assertEqual(
                    [column.name for column in cursor.description], ["name"]
                )
            connection.commit()

            sleep_mock.assert_called_once_with(0.025)
            self._assert_previous_transaction_ids(
                [b"", self._first_existing_transaction_id()]
            )

    def test_cursor_next_midstream_aborted_retries_and_resumes(self):
        """Verifies mid-stream Aborted during ``next(cursor)`` transparently
        retries and yields the remaining rows without duplicates.
        """
        add_single_result(
            _SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",), ("Row3",)]
        )
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                add_execute_streaming_sql_error(
                    _SELECT_SQL,
                    1,
                    _aborted_status_with_retry_info(
                        nanos=20_000_000, use_status_details=True
                    ),
                )
                cursor.execute(_SELECT_SQL)
                self.assertEqual(next(cursor), ("Row1",))
                with self._patch_retry_sleep() as sleep_mock:
                    self.assertEqual(next(cursor), ("Row2",))
                self.assertEqual(next(cursor), ("Row3",))
                with self.assertRaises(StopIteration):
                    next(cursor)
            connection.commit()

            sleep_mock.assert_called_once_with(0.02)
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 2)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_cursor_iteration_midstream_aborted_detects_concurrent_modification(self):
        """Verifies concurrent modification of already-yielded rows detected
        during mid-stream Aborted retry raises RetryAborted and rolls back the
        replayed transaction.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchone(), ("Row1",))

                # Mutate the already-observed row before consuming row 2.
                add_single_result(
                    _SELECT_SQL, "name", TypeCode.STRING, [("ChangedRow1",), ("Row2",)]
                )
                with self._patch_retry_sleep():
                    with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                        next(cursor)

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)
            self.assertFalse(connection._spanner_transaction_started)
            with self.assertRaisesRegex(
                OperationalError,
                "This transaction has already been aborted. "
                "Rollback this transaction to start a new one.",
            ):
                connection.commit()

    def test_eof_concurrent_insert_detected_on_commit_abort(self):
        """Verifies a new row inserted past EOF is detected when commit()
        aborts and replays the transaction.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(list(cursor), [("Row1",)])

            add_single_result(
                _SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)]
            )
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_midstream_non_aborted_error_matching_replay_commits(self):
        """Verifies a caught mid-stream non-Aborted error replays and commits
        when both the yielded prefix and the error match on commit() abort.
        """
        boom_status = _rpc_status(code_pb2.INTERNAL, "mid-stream boom")
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        add_execute_streaming_sql_error(_SELECT_SQL, 1, boom_status)
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchone(), ("Row1",))
                with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
                    cursor.fetchone()

            add_execute_streaming_sql_error(_SELECT_SQL, 1, boom_status)
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                connection.commit()
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)

    def test_midstream_non_aborted_error_changed_prefix_raises_retry_aborted(self):
        """Verifies a caught mid-stream non-Aborted error raises RetryAborted
        when a previously yielded row changed before commit() abort.
        """
        boom_status = _rpc_status(code_pb2.INTERNAL, "mid-stream boom")
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        add_execute_streaming_sql_error(_SELECT_SQL, 1, boom_status)
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchone(), ("Row1",))
                with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
                    cursor.fetchone()

            add_single_result(
                _SELECT_SQL, "name", TypeCode.STRING, [("ChangedRow1",), ("Row2",)]
            )
            add_execute_streaming_sql_error(_SELECT_SQL, 1, boom_status)
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_midstream_non_aborted_error_disappearing_on_replay_raises_retry_aborted(
        self,
    ):
        """Verifies a caught mid-stream non-Aborted error raises RetryAborted
        when the error does not reproduce during commit() replay.
        """
        boom_status = _rpc_status(code_pb2.INTERNAL, "mid-stream boom")
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        add_execute_streaming_sql_error(_SELECT_SQL, 1, boom_status)
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchone(), ("Row1",))
                with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
                    cursor.fetchone()

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_executemany_select_midstream_aborted_retries_and_commits(self):
        """Verifies mid-stream Aborted while iterating ``executemany("SELECT ...")``
        honors RetryInfo, replays list and generator parameter batches with
        previous_transaction_id, and yields all rows without duplicates.
        """
        param_sql = "select name from singers where id = @a0"
        for params_kind in ("list", "generator"):
            with self.subTest(params_kind=params_kind):
                self.spanner_service.clear_requests()
                add_single_result(
                    param_sql, "name", TypeCode.STRING, [("Row1",), ("Row2",)]
                )
                params = (
                    [(1,), (2,)]
                    if params_kind == "list"
                    else ((item,) for item in (1, 2))
                )
                with self._open_connection() as connection:
                    with connection.cursor() as cursor:
                        cursor.execute(_UPDATE_SQL)
                        add_execute_streaming_sql_error(
                            param_sql,
                            1,
                            _aborted_status_with_retry_info(
                                nanos=30_000_000, use_status_details=True
                            ),
                        )
                        cursor.executemany(
                            "select name from singers where id = %s", params
                        )
                        with self._patch_retry_sleep() as sleep_mock:
                            rows = list(cursor)
                        self.assertEqual(
                            rows, [("Row1",), ("Row2",), ("Row1",), ("Row2",)]
                        )
                    connection.commit()

                    sleep_mock.assert_called_once_with(0.03)
                    self._assert_previous_transaction_ids(
                        [b"", self._first_existing_transaction_id()]
                    )

    def test_unconsumed_query_resumes_on_retried_transaction_after_later_abort(self):
        """Verifies a query executed before a later statement aborts has its
        underlying stream swapped to the retried transaction before rows are
        fetched.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            cursor1 = connection.cursor()
            cursor2 = connection.cursor()
            cursor1.execute(_SELECT_SQL)

            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                _aborted_status_with_retry_info(
                    nanos=15_000_000, use_status_details=True
                ),
            )
            with self._patch_retry_sleep() as sleep_mock:
                cursor2.execute(_UPDATE_SQL)

            self.assertEqual(cursor1.fetchall(), [("Row1",), ("Row2",)])
            connection.commit()

            sleep_mock.assert_called_once_with(0.015)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_aborted_transaction_cursor_does_not_revive_transaction_on_late_abort(
        self,
    ):
        """Verifies a cursor from a transaction already marked aborted cannot
        start a new retry transaction when a late mid-stream Aborted occurs.
        """
        aborted_message = (
            "This transaction has already been aborted. "
            "Rollback this transaction to start a new one."
        )
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            cursor1 = connection.cursor()
            cursor2 = connection.cursor()
            add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())
            cursor1.execute(_SELECT_SQL)
            self.assertEqual(cursor1.fetchone(), ("Row1",))

            cursor2.execute(_SELECT_SQL)
            self.assertEqual(cursor2.fetchall(), [("Row1",), ("Row2",)])

            # Trigger an unrecoverable RetryAborted on cursor2.
            add_single_result(
                _SELECT_SQL, "name", TypeCode.STRING, [("ChangedRow1",), ("Row2",)]
            )
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    cursor2.execute(_UPDATE_SQL)

            self.spanner_service.clear_requests()
            with self._patch_retry_sleep() as sleep_mock:
                with self.assertRaisesRegex(OperationalError, aborted_message):
                    cursor1.fetchone()
            sleep_mock.assert_not_called()
            self.assertEqual(self.spanner_service.requests, [])

    def test_stale_cursor_after_close_does_not_retry(self):
        """Verifies a mid-stream Aborted on a detached iterator after
        connection.close() propagates directly without sleeping or retrying.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        cursor = connection.cursor()
        cursor.execute(_SELECT_SQL)
        result_iterator = iter(cursor)
        connection.close()

        self.spanner_service.clear_requests()
        with self._patch_retry_sleep() as sleep_mock:
            self.assertEqual(next(result_iterator), ("Row1",))
            with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                next(result_iterator)
            with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                next(result_iterator)
        sleep_mock.assert_not_called()
        self.assertEqual(self.spanner_service.requests, [])

    def test_second_fetch_after_retry_aborted_raises_instead_of_returning_eof(self):
        """Verifies repeated fetches after RetryAborted keep raising
        OperationalError rather than silently returning EOF, and rollback()
        recovers the connection for a new transaction.
        """
        aborted_message = (
            "This transaction has already been aborted. "
            "Rollback this transaction to start a new one."
        )
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            cursor = connection.cursor()
            add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())
            cursor.execute(_SELECT_SQL)
            self.assertEqual(cursor.fetchone(), ("Row1",))

            add_single_result(
                _SELECT_SQL, "name", TypeCode.STRING, [("ChangedRow1",), ("Row2",)]
            )
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    cursor.fetchone()

            self.spanner_service.clear_requests()
            with self.assertRaisesRegex(OperationalError, aborted_message):
                cursor.fetchone()
            with self.assertRaisesRegex(OperationalError, aborted_message):
                next(cursor)
            self.assertEqual(self.spanner_service.requests, [])

            connection.rollback()
            with connection.cursor() as fresh_cursor:
                fresh_cursor.execute(_SELECT_SQL)
                self.assertEqual(fresh_cursor.fetchall(), [("ChangedRow1",), ("Row2",)])
            connection.commit()

    def test_buffered_rows_on_other_cursor_blocked_after_transaction_aborted(self):
        """Verifies a cursor with buffered rows raises OperationalError once
        another cursor marks the transaction aborted, even after rollback().
        """
        aborted_message = (
            "This transaction has already been aborted. "
            "Rollback this transaction to start a new one."
        )
        # Put both rows in a single chunk so Row2 is buffered in memory on cursor1.
        add_single_result(
            _SELECT_SQL,
            "name",
            TypeCode.STRING,
            [("Row1",), ("Row2",)],
            chunk_config=PartialResultSetConfig(max_values_per_chunk=2),
        )
        with self._open_connection() as connection:
            cursor1 = connection.cursor()
            cursor2 = connection.cursor()
            cursor1.execute(_SELECT_SQL)
            self.assertEqual(cursor1.fetchone(), ("Row1",))

            cursor2.execute(_SELECT_SQL)
            self.assertEqual(cursor2.fetchall(), [("Row1",), ("Row2",)])

            # Mutate the query result and trigger RetryAborted via cursor2.
            add_single_result(
                _SELECT_SQL,
                "name",
                TypeCode.STRING,
                [("ChangedRow1",), ("Row2",)],
                chunk_config=PartialResultSetConfig(max_values_per_chunk=2),
            )
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    cursor2.execute(_UPDATE_SQL)

            self.spanner_service.clear_requests()
            with self.assertRaisesRegex(OperationalError, aborted_message):
                cursor1.fetchone()
            self.assertEqual(self.spanner_service.requests, [])

            connection.rollback()
            with self.assertRaisesRegex(OperationalError, aborted_message):
                cursor1.fetchone()

    def test_unseen_concurrent_insert_before_eof_commits(self):
        """Verifies a concurrent insert beyond the caller's read position
        (before EOF is observed) succeeds on retry and yields the new row.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            cursor1 = connection.cursor()
            cursor2 = connection.cursor()
            cursor1.execute(_SELECT_SQL)
            self.assertEqual(cursor1.fetchone(), ("Row1",))
            self.assertEqual(cursor1.fetchone(), ("Row2",))

            add_single_result(
                _SELECT_SQL,
                "name",
                TypeCode.STRING,
                [("Row1",), ("Row2",), ("Row3",)],
            )
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
            with self._patch_retry_sleep():
                cursor2.execute(_UPDATE_SQL)

            self.assertEqual(cursor1.fetchone(), ("Row3",))
            self.assertIsNone(cursor1.fetchone())
            connection.commit()

    def test_unconsumed_empty_table_concurrent_insert_commits(self):
        """Verifies an unconsumed query on an empty table (0 rows read, EOF not
        observed) succeeds on retry when a row is concurrently inserted.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [])
        with self._open_connection() as connection:
            cursor1 = connection.cursor()
            cursor2 = connection.cursor()
            cursor1.execute(_SELECT_SQL)

            add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",)])
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
            with self._patch_retry_sleep():
                cursor2.execute(_UPDATE_SQL)

            self.assertEqual(cursor1.fetchall(), [("Row1",)])
            connection.commit()

    def test_empty_table_observed_eof_concurrent_insert_raises_retry_aborted(self):
        """Verifies observing EOF on an empty table via fetchone() -> None
        raises RetryAborted when a row is concurrently inserted before commit().
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertIsNone(cursor.fetchone())

            add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",)])
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()

    def test_fetchmany_early_eof_concurrent_insert_raises_retry_aborted(self):
        """Verifies fetchmany(N) hitting early EOF on a shorter result set
        raises RetryAborted when a row is concurrently inserted before commit().
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchmany(5), [("Row1",), ("Row2",)])

            add_single_result(
                _SELECT_SQL,
                "name",
                TypeCode.STRING,
                [("Row1",), ("Row2",), ("Row3",)],
            )
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()

    def test_concurrent_delete_detected_on_commit_abort(self):
        """Verifies fewer rows returned on replay (concurrent delete) raises
        RetryAborted and rolls back the replayed transaction.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchall(), [("Row1",), ("Row2",)])

            add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",)])
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_nested_abort_during_midstream_replay_recovers(self):
        """Verifies a mid-stream Aborted occurring during statement replay
        restarts the retry loop with RetryInfo backoff and succeeds.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchall(), [("Row1",), ("Row2",)])

            add_error(
                SpannerServicer.Commit.__name__,
                _aborted_status_with_retry_info(
                    nanos=15_000_000, use_status_details=True
                ),
            )
            add_execute_streaming_sql_error(
                _SELECT_SQL,
                1,
                _aborted_status_with_retry_info(
                    nanos=25_000_000, use_status_details=True
                ),
            )
            with self._patch_retry_sleep() as sleep_mock:
                connection.commit()

            self.assertEqual(
                sleep_mock.call_args_list,
                [mock.call(0.015), mock.call(0.025)],
            )
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 3)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)

    def test_query_error_during_midstream_replay_raises_retry_aborted(self):
        """Verifies a non-Aborted error during replay of a partially consumed
        query raises RetryAborted and rolls back the replayed transaction.
        """
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchone(), ("Row1",))

                # Table dropped concurrently before replay executes: fail both
                # the inline-begin attempt and the explicit-begin fallback.
                not_found_status = _rpc_status(code_pb2.NOT_FOUND, "Table not found")
                add_execute_streaming_sql_error(_SELECT_SQL, 0, not_found_status)
                add_execute_streaming_sql_error(_SELECT_SQL, 0, not_found_status)
                with self._patch_retry_sleep():
                    with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                        cursor.fetchone()

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_midstream_error_during_checksum_replay_raises_retry_aborted(self):
        """Verifies a mid-stream non-Aborted error while re-reading yielded rows
        during replay raises RetryAborted and rolls back the retry transaction.
        """
        add_single_result(
            _SELECT_SQL,
            "name",
            TypeCode.STRING,
            [("Row1",), ("Row2",), ("Row3",)],
        )
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                add_execute_streaming_sql_error(_SELECT_SQL, 2, aborted_status())
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchone(), ("Row1",))
                self.assertEqual(cursor.fetchone(), ("Row2",))

                # Replay succeeds on chunk 0 (inline-begin) and fails on chunk 1
                # while ChecksumIterator.retry() re-reads yielded rows.
                add_execute_streaming_sql_error(
                    _SELECT_SQL,
                    1,
                    _rpc_status(code_pb2.DATA_LOSS, "Corrupt block"),
                )
                with self._patch_retry_sleep():
                    with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                        cursor.fetchone()

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_dml_with_then_return_midstream_aborted_retries_and_commits(self):
        """Verifies DML with THEN RETURN wraps results in ChecksumIterator,
        retries mid-stream Aborted transparently, captures row_count_exact from
        the replacement stream, and closes all streams.
        """
        insert_returning_sql = (
            "insert into singers (id, name) values (1, 'Row1') then return name"
        )
        self._add_dml_returning_result(
            insert_returning_sql,
            "name",
            [[("Row1",)], [("Row2",)]],
            row_count_exact=2,
        )
        add_execute_streaming_sql_error(
            insert_returning_sql,
            1,
            _aborted_status_with_retry_info(nanos=20_000_000, use_status_details=True),
        )
        with self._open_connection() as connection:
            with self._track_run_statement_streams(connection) as streams:
                with connection.cursor() as cursor:
                    cursor.execute(insert_returning_sql)
                    self.assertEqual(cursor.rowcount, -1)
                    self._add_dml_returning_result(
                        insert_returning_sql,
                        "name",
                        [[("Row1",), ("Row2",)]],
                        row_count_exact=2,
                    )
                    with self._patch_retry_sleep() as sleep_mock:
                        self.assertEqual(cursor.fetchall(), [("Row1",), ("Row2",)])
                    self.assertEqual(cursor.rowcount, 2)
                connection.commit()

            sleep_mock.assert_called_once_with(0.02)
            self.assertEqual(len(streams), 2)
            self.assertTrue(all(stream._closed for stream in streams))
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 2)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_dml_with_then_return_concurrent_modification_raises_retry_aborted(self):
        """Verifies a concurrent modification to THEN RETURN DML rows raises
        RetryAborted and rolls back on commit() abort.
        """
        insert_returning_sql = (
            "insert into singers (id, name) values (1, 'Row1') then return name"
        )
        add_single_result(
            insert_returning_sql, "name", TypeCode.STRING, [("Row1",), ("Row2",)]
        )
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(insert_returning_sql)
                self.assertEqual(cursor.fetchall(), [("Row1",), ("Row2",)])

            add_single_result(
                insert_returning_sql,
                "name",
                TypeCode.STRING,
                [("ChangedRow1",), ("Row2",)],
            )
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def _add_dml_returning_result(
        self,
        sql: str,
        column_name: str,
        chunks: list[list[tuple[str]]],
        row_count_exact: int,
    ) -> None:
        metadata = ResultSetMetadata(
            row_type=StructType(
                fields=[
                    StructType.Field(name=column_name, type_=Type(code=TypeCode.STRING))
                ]
            )
        )
        chunk_list = chunks or [[]]
        partials = []
        for index, chunk_rows in enumerate(chunk_list):
            is_first = index == 0
            is_last = index == len(chunk_list) - 1
            partial = PartialResultSet(
                metadata=metadata if is_first else None,
                stats=(
                    ResultSetStats(row_count_exact=row_count_exact) if is_last else None
                ),
                resume_token=f"{index + 1}".encode("utf-8") if not is_last else b"",
                last=is_last,
            )
            partial.values.extend(
                [_make_value_pb(value) for row in chunk_rows for value in row]
            )
            partials.append(partial)
        add_execute_streaming_sql_results(sql, partials)

    @contextmanager
    def _track_run_statement_streams(self, connection):
        observed_streams = []
        original_run_statement = connection.run_statement

        def tracked_run_statement(*args, **kwargs):
            result_set = original_run_statement(*args, **kwargs)
            observed_streams.append(result_set)
            return result_set

        with mock.patch.object(
            connection, "run_statement", side_effect=tracked_run_statement
        ):
            yield observed_streams

    def test_dml_then_return_rowcount_mismatch_raises_retry_aborted(self):
        """Verifies THEN RETURN DML enforces rowcount parity across unread,
        partial, multi-chunk, chunk-split, and hint-prefixed Aborted retries.
        """
        update_returning_sql = (
            "update singers set name = 'Updated' where id < 100 then return name"
        )
        insert_returning_sql = (
            "insert into singers (id, name) values (1, 'Row1') then return name"
        )
        hinted_returning_sql = (
            "@{LOCK_SCANNED_RANGES=exclusive} " + update_returning_sql
        )
        cases = (
            (
                "unread_1chunk_2_to_3",
                update_returning_sql,
                [[("Row1",), ("Row2",)]],
                2,
                0,
                [[("Row1",), ("Row2",), ("Row3",)]],
                3,
            ),
            (
                "unread_0_to_1",
                update_returning_sql,
                [],
                0,
                0,
                [[("Row1",)]],
                1,
            ),
            (
                "unread_1_to_0",
                insert_returning_sql,
                [[("Row1",)]],
                1,
                0,
                [],
                0,
            ),
            (
                "fetched_all_without_eof_1_to_2",
                update_returning_sql,
                [[("Row1",)]],
                1,
                1,
                [[("Row1",), ("Row2",)]],
                2,
            ),
            (
                "multi_chunk_after_final_chunk_3_to_4",
                update_returning_sql,
                [[("Row1",)], [("Row2",), ("Row3",)]],
                3,
                2,
                [[("Row1",)], [("Row2",), ("Row3",), ("Row4",)]],
                4,
            ),
            (
                "single_chunk_partial_splits_into_2_chunks_fails_safe",
                update_returning_sql,
                [[("Row1",), ("Row2",)]],
                2,
                1,
                [[("Row1",)], [("Row2",)]],
                2,
            ),
            (
                "hint_prefixed_unread_1_to_2",
                hinted_returning_sql,
                [[("Row1",)]],
                1,
                0,
                [[("Row1",), ("Row2",)]],
                2,
            ),
        )
        for (
            scenario,
            sql,
            initial_chunks,
            initial_count,
            fetch_count,
            retry_chunks,
            retry_count,
        ) in cases:
            with self.subTest(scenario=scenario):
                self.spanner_service.clear_requests()
                self.spanner_service.clear_results()
                self._add_dml_returning_result(
                    sql, "name", initial_chunks, initial_count
                )
                with self._open_connection() as connection:
                    with self._track_run_statement_streams(connection) as streams:
                        cursor = connection.cursor()
                        try:
                            cursor.execute(sql)
                            fetched = [cursor.fetchone() for _ in range(fetch_count)]
                            expected_rows = [
                                row for chunk in initial_chunks for row in chunk
                            ][:fetch_count]
                            self.assertEqual(fetched, expected_rows)
                            self.assertEqual(cursor.rowcount, initial_count)

                            self._add_dml_returning_result(
                                sql, "name", retry_chunks, retry_count
                            )
                            add_error(SpannerServicer.Commit.__name__, aborted_status())
                            with self._patch_retry_sleep() as sleep_mock:
                                with self.assertRaisesRegex(
                                    RetryAborted, RETRY_ABORTED_ERROR
                                ):
                                    connection.commit()

                            self.assertEqual(len(streams), 2)
                            self.assertTrue(all(stream._closed for stream in streams))
                            with self.assertRaisesRegex(
                                OperationalError, "already been aborted"
                            ):
                                cursor.fetchone()
                        finally:
                            cursor.close()

                sleep_mock.assert_called_once()
                self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 2)
                self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)
                self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_dml_then_return_matching_rowcount_and_chunking_changes_commit(self):
        """Verifies THEN RETURN DML commits when row counts match (including 0),
        on 2-chunk -> 1-chunk partial fetches, and on full fetches across server
        chunking changes.
        """
        update_returning_sql = (
            "update singers set name = 'Updated' where id < 100 then return name"
        )
        cases = (
            ("unread_0_to_0", [], 0, "none", 0, [], 0),
            (
                "unread_2_to_2",
                [[("Row1",), ("Row2",)]],
                2,
                "none",
                2,
                [[("Row1",), ("Row2",)]],
                2,
            ),
            (
                "partial_fetch_2_to_2_open_cursor",
                [[("Row1",), ("Row2",)]],
                2,
                "one_keep_open",
                2,
                [[("Row1",), ("Row2",)]],
                2,
            ),
            (
                "partial_fetch_2chunk_to_1chunk",
                [[("Row1",)], [("Row2",)]],
                2,
                "one",
                -1,
                [[("Row1",), ("Row2",)]],
                2,
            ),
            (
                "fetchall_1chunk_to_2chunk",
                [[("Row1",), ("Row2",)]],
                2,
                "all",
                2,
                [[("Row1",)], [("Row2",)]],
                2,
            ),
            (
                "fetchall_2chunk_to_1chunk",
                [[("Row1",)], [("Row2",)]],
                2,
                "all",
                2,
                [[("Row1",), ("Row2",)]],
                2,
            ),
            (
                "fetchall_trailing_empty_stats_chunk",
                [[("Row1",), ("Row2",)]],
                2,
                "all",
                2,
                [[("Row1",), ("Row2",)], []],
                2,
            ),
        )
        for (
            scenario,
            initial_chunks,
            initial_count,
            fetch_mode,
            expected_rowcount,
            retry_chunks,
            retry_count,
        ) in cases:
            with self.subTest(scenario=scenario):
                self.spanner_service.clear_requests()
                self.spanner_service.clear_results()
                self._add_dml_returning_result(
                    update_returning_sql, "name", initial_chunks, initial_count
                )
                with self._open_connection() as connection:
                    with self._track_run_statement_streams(connection) as streams:
                        cursor = connection.cursor()
                        try:
                            cursor.execute(update_returning_sql)
                            if fetch_mode in ("one", "one_keep_open"):
                                self.assertEqual(cursor.fetchone(), ("Row1",))
                            elif fetch_mode == "all":
                                self.assertEqual(
                                    cursor.fetchall(), [("Row1",), ("Row2",)]
                                )
                            self.assertEqual(cursor.rowcount, expected_rowcount)
                            if fetch_mode != "one_keep_open":
                                cursor.close()

                            self._add_dml_returning_result(
                                update_returning_sql,
                                "name",
                                retry_chunks,
                                retry_count,
                            )
                            add_error(SpannerServicer.Commit.__name__, aborted_status())
                            with self._patch_retry_sleep() as sleep_mock:
                                connection.commit()

                            self.assertEqual(len(streams), 2)
                            if fetch_mode == "one_keep_open":
                                self.assertTrue(streams[0]._closed)
                                self.assertFalse(streams[1]._closed)
                            else:
                                self.assertTrue(
                                    all(stream._closed for stream in streams)
                                )
                        finally:
                            cursor.close()

                        self.assertTrue(all(stream._closed for stream in streams))

                sleep_mock.assert_called_once()
                self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 2)
                self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)
                self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_dml_then_return_mid_transaction_retry_captures_late_stats_and_verifies_commit(
        self,
    ):
        """Verifies a mid-transaction retry before the final chunk arrives swaps
        in the replacement stream so later rows capture stats and catch commit drift.
        """
        update_returning_sql = (
            "update singers set name = 'Updated' where id < 100 then return name"
        )
        self._add_dml_returning_result(
            update_returning_sql,
            "name",
            [[("Row1",)], [("Row2",)]],
            row_count_exact=2,
        )
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Singer",)])

        with self._open_connection() as connection:
            with self._track_run_statement_streams(connection) as streams:
                cursor1 = connection.cursor()
                cursor2 = connection.cursor()
                try:
                    cursor1.execute(update_returning_sql)
                    self.assertEqual(cursor1.fetchone(), ("Row1",))
                    self.assertEqual(cursor1.rowcount, -1)

                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__, aborted_status()
                    )
                    with self._patch_retry_sleep() as sleep_mock:
                        cursor2.execute(_SELECT_SQL)
                    sleep_mock.assert_called_once()

                    # Attempt 2 resumed the second chunk and captured row_count_exact=2.
                    self.assertEqual(cursor1.fetchone(), ("Row2",))
                    self.assertEqual(cursor1.rowcount, 2)

                    self._add_dml_returning_result(
                        update_returning_sql,
                        "name",
                        [[("Row1",), ("Row2",), ("Row3",)]],
                        row_count_exact=3,
                    )
                    add_error(SpannerServicer.Commit.__name__, aborted_status())
                    with self._patch_retry_sleep() as commit_sleep_mock:
                        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                            connection.commit()

                    self.assertEqual(len(streams), 5)
                    self.assertTrue(all(stream._closed for stream in streams))
                finally:
                    cursor1.close()
                    cursor2.close()

        commit_sleep_mock.assert_called_once()
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 5)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_dml_then_return_reexecute_releases_streams_and_enforces_rowcount(
        self,
    ):
        """Verifies re-executing a cursor releases StreamedResultSet instances
        while preserving snapshotted row_count_exact to catch commit drift.
        """
        update_returning_sql = (
            "update singers set name = 'Updated' where id < 100 then return name"
        )
        scenarios = (
            (
                "unread_single_chunk",
                [[("Row1",)]],
                1,
                0,
                [[("Row1",), ("Row2",)]],
                2,
            ),
            (
                "partial_multi_chunk",
                [[("Row1",)], [("Row2",), ("Row3",)]],
                3,
                2,
                [[("Row1",)], [("Row2",), ("Row3",), ("Row4",)]],
                4,
            ),
        )
        for (
            scenario,
            initial_chunks,
            initial_count,
            fetch_count,
            retry_chunks,
            retry_count,
        ) in scenarios:
            with self.subTest(scenario=scenario):
                self.spanner_service.clear_requests()
                self.spanner_service.clear_results()
                self._add_dml_returning_result(
                    update_returning_sql,
                    "name",
                    initial_chunks,
                    row_count_exact=initial_count,
                )
                add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Other",)])
                with self._open_connection() as connection:
                    stream_refs = []
                    original_run_statement = connection.run_statement

                    def observe_run_statement(*args, **kwargs):
                        result_set = original_run_statement(*args, **kwargs)
                        stream_refs.append(weakref.ref(result_set))
                        return result_set

                    with mock.patch.object(
                        connection, "run_statement", side_effect=observe_run_statement
                    ):
                        with connection.cursor() as cursor:
                            cursor.execute(update_returning_sql)
                            fetched = [cursor.fetchone() for _ in range(fetch_count)]
                            expected_rows = [
                                row for chunk in initial_chunks for row in chunk
                            ][:fetch_count]
                            self.assertEqual(fetched, expected_rows)
                            self.assertEqual(cursor.rowcount, initial_count)

                            # Re-executing closes ChecksumIterator/PeekIterator and
                            # replaces cursor._result_set; TransactionRetryHelper must
                            # not keep the first StreamedResultSet alive.
                            cursor.execute(_SELECT_SQL)
                            gc.collect()
                            self.assertEqual(len(stream_refs), 2)
                            self.assertIsNone(stream_refs[0]())

                        second_stream = stream_refs[1]()
                        self.assertIsNotNone(second_stream)
                        self.assertTrue(second_stream._closed)
                        del second_stream

                        self._add_dml_returning_result(
                            update_returning_sql,
                            "name",
                            retry_chunks,
                            row_count_exact=retry_count,
                        )
                        add_error(SpannerServicer.Commit.__name__, aborted_status())
                        with self._patch_retry_sleep() as sleep_mock:
                            with self.assertRaisesRegex(
                                RetryAborted, RETRY_ABORTED_ERROR
                            ):
                                connection.commit()

                    gc.collect()
                    self.assertEqual(len(stream_refs), 3)
                    self.assertIsNone(stream_refs[2]())

                sleep_mock.assert_called_once()
                self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 3)
                self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)
                self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_reused_cursor_preserves_prior_query_checksum_on_abort(self):
        """Verifies reusing a cursor for a second query still enforces the
        checksum of the first query when a subsequent commit() aborts.
        """
        second_select_sql = "select name from singers where id = 2"
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        add_single_result(second_select_sql, "name", TypeCode.STRING, [("Other",)])

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchone(), ("Row1",))

                cursor.execute(second_select_sql)
                self.assertEqual(cursor.fetchall(), [("Other",)])

            add_single_result(
                _SELECT_SQL, "name", TypeCode.STRING, [("ChangedRow1",), ("Row2",)]
            )
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()

            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_executemany_select_midstream_concurrent_modification_raises_retry_aborted(
        self,
    ):
        """Verifies executemany("SELECT ...") raises RetryAborted when a
        previously yielded row changes before a mid-stream Aborted retry.
        """
        param_sql = "select name from singers where id = @a0"
        select_with_placeholder = "select name from singers where id = %s"

        add_single_result(param_sql, "name", TypeCode.STRING, [("Row1",), ("Row2",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                add_execute_streaming_sql_error(param_sql, 1, aborted_status())
                cursor.executemany(select_with_placeholder, [(1,), (2,)])
                self.assertEqual(cursor.fetchone(), ("Row1",))

                add_single_result(
                    param_sql, "name", TypeCode.STRING, [("ChangedRow1",), ("Row2",)]
                )
                with self._patch_retry_sleep():
                    with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                        cursor.fetchone()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_executemany_select_eof_concurrent_insert_raises_retry_aborted(self):
        """Verifies executemany("SELECT ...") raises RetryAborted on commit()
        abort when a row is concurrently inserted past observed EOF.
        """
        param_sql = "select name from singers where id = @a0"
        select_with_placeholder = "select name from singers where id = %s"

        add_single_result(param_sql, "name", TypeCode.STRING, [("Row1",)])
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.executemany(select_with_placeholder, [(1,), (2,)])
                self.assertEqual(cursor.fetchall(), [("Row1",), ("Row1",)])

            add_single_result(
                param_sql, "name", TypeCode.STRING, [("Row1",), ("Row2",)]
            )
            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with self._patch_retry_sleep():
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    connection.commit()
            self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)

    def test_fetchmany_midstream_aborted_retries_across_sizes(self):
        """Verifies mid-stream Aborted during fetchmany(N) transparently retries
        for batch sizes smaller than, equal to, and larger than the result set.
        """
        rows = [("Row1",), ("Row2",), ("Row3",)]
        for batch_size, expected_batches in (
            (1, [[("Row1",)], [("Row2",)], [("Row3",)], []]),
            (3, [rows, []]),
            (5, [rows, []]),
        ):
            with self.subTest(batch_size=batch_size):
                self.spanner_service.clear_requests()
                add_single_result(_SELECT_SQL, "name", TypeCode.STRING, rows)
                with self._open_connection() as connection:
                    with connection.cursor() as cursor:
                        add_execute_streaming_sql_error(
                            _SELECT_SQL,
                            1,
                            _aborted_status_with_retry_info(
                                nanos=10_000_000, use_status_details=True
                            ),
                        )
                        cursor.execute(_SELECT_SQL)
                        batches = []
                        with self._patch_retry_sleep() as sleep_mock:
                            for _ in range(len(expected_batches)):
                                batches.append(cursor.fetchmany(batch_size))
                        self.assertEqual(batches, expected_batches)
                    connection.commit()

                    sleep_mock.assert_called_once_with(0.01)
                    self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 2)
                    self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_interleaved_cursors_both_resume_after_midstream_aborted(self):
        """Verifies two partially read cursors both seamlessly resume their
        remaining rows after a mid-stream Aborted on the second cursor.
        """
        second_select_sql = "select name from singers where id = 2"
        add_single_result(
            _SELECT_SQL, "name", TypeCode.STRING, [("A1",), ("A2",), ("A3",)]
        )
        add_single_result(
            second_select_sql, "name", TypeCode.STRING, [("B1",), ("B2",), ("B3",)]
        )
        with self._open_connection() as connection:
            cursor1 = connection.cursor()
            cursor2 = connection.cursor()
            cursor1.execute(_SELECT_SQL)
            self.assertEqual(cursor1.fetchone(), ("A1",))

            add_execute_streaming_sql_error(
                second_select_sql,
                1,
                _aborted_status_with_retry_info(
                    nanos=20_000_000, use_status_details=True
                ),
            )
            cursor2.execute(second_select_sql)
            self.assertEqual(cursor2.fetchone(), ("B1",))

            with self._patch_retry_sleep() as sleep_mock:
                self.assertEqual(cursor2.fetchone(), ("B2",))

            self.assertEqual(cursor1.fetchall(), [("A2",), ("A3",)])
            self.assertEqual(cursor2.fetchall(), [("B3",)])
            connection.commit()

            sleep_mock.assert_called_once_with(0.02)
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 4)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_stale_cursor_after_rollback_and_autocommit_does_not_retry(self):
        """Verifies rollback() and enabling autocommit both detach stale
        ChecksumIterator callbacks so subsequent mid-stream Aborted errors
        propagate directly and stick on repeated reads.
        """
        for transition in ("rollback", "autocommit"):
            with self.subTest(transition=transition):
                self.spanner_service.clear_requests()
                add_single_result(
                    _SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)]
                )
                add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())

                with self._open_connection() as connection:
                    stale_cursor = connection.cursor()
                    stale_cursor.execute(_SELECT_SQL)
                    if transition == "rollback":
                        connection.rollback()
                    else:
                        connection.autocommit = True

                    self.spanner_service.clear_requests()
                    with self._patch_retry_sleep() as sleep_mock:
                        self.assertEqual(stale_cursor.fetchone(), ("Row1",))
                        with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                            stale_cursor.fetchone()
                        with self.assertRaisesRegex(Aborted, "Transaction was aborted"):
                            stale_cursor.fetchone()
                    sleep_mock.assert_not_called()
                    self.assertEqual(self.spanner_service.requests, [])

    def test_reexecuted_and_closed_cursors_release_streams_immediately_and_on_retry(
        self,
    ):
        """Verifies re-executing or closing a cursor immediately closes its
        StreamedResultSet (no stream accumulation across a transaction), keeps
        cursor description readable after close, and closes replacement streams
        created during replay while still enforcing checksum parity.
        """
        add_single_result(
            _SELECT_SQL,
            "name",
            TypeCode.STRING,
            [("Row1",), ("Row2",), ("Row3",)],
        )
        with self._open_connection() as connection:
            result_set_refs = []
            original_run_statement = connection.run_statement

            def observe_run_statement(*args, **kwargs):
                result_set = original_run_statement(*args, **kwargs)
                result_set_refs.append(weakref.ref(result_set))
                return result_set

            def live_stream_closed_flags():
                return [
                    stream._closed
                    for ref in result_set_refs
                    if (stream := ref()) is not None
                ]

            with mock.patch.object(
                connection, "run_statement", side_effect=observe_run_statement
            ):
                with connection.cursor() as cursor:
                    for _ in range(5):
                        cursor.execute(_SELECT_SQL)
                        self.assertEqual(cursor.fetchone(), ("Row1",))
                        self.assertEqual(live_stream_closed_flags(), [False])

                # Cursor.close() closed the final stream before commit while
                # preserving cursor description metadata.
                self.assertEqual(live_stream_closed_flags(), [True])
                self.assertIsNotNone(cursor.description)

                # Abort on commit: all 5 queries replay, verify checksums, and
                # close and release their replacement streams immediately.
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                with self._patch_retry_sleep():
                    connection.commit()

                self.assertEqual(len(result_set_refs), 10)
                self.assertEqual(live_stream_closed_flags(), [True])
                self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 10)
                self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)

    def test_executemany_select_aborted_on_second_query_execute_closes_first_and_retries(
        self,
    ):
        """Verifies Aborted during execute of the second executemany("SELECT ...")
        query closes the first query's open stream, honors RetryInfo backoff,
        and retries the full batch cleanly.
        """
        param_sql = "select name from singers where id = @a0"
        rows = [("Row1",), ("Row2",), ("Row3",)]
        add_single_result(param_sql, "name", TypeCode.STRING, rows)

        with self._open_connection() as connection:
            first_stream_ref = None
            first_stream_was_open_before_second_query = False
            call_count = 0
            original_run_statement = connection.run_statement

            def observe_run_statement(*args, **kwargs):
                nonlocal call_count, first_stream_ref
                nonlocal first_stream_was_open_before_second_query
                call_count += 1
                if call_count == 2:
                    first_stream = first_stream_ref()
                    first_stream_was_open_before_second_query = (
                        first_stream is not None and not first_stream._closed
                    )
                    del first_stream
                    add_execute_streaming_sql_error(
                        param_sql,
                        0,
                        _aborted_status_with_retry_info(
                            nanos=25_000_000, use_status_details=True
                        ),
                    )
                result_set = original_run_statement(*args, **kwargs)
                if call_count == 1:
                    first_stream_ref = weakref.ref(result_set)
                return result_set

            with mock.patch.object(
                connection, "run_statement", side_effect=observe_run_statement
            ):
                with connection.cursor() as cursor:
                    with self._patch_retry_sleep() as sleep_mock:
                        cursor.executemany(
                            "select name from singers where id = %s",
                            [(1,), (2,)],
                        )
                    # First attempt's stream was open before query #2 ran, then
                    # closed and released when query #2 aborted.
                    self.assertTrue(first_stream_was_open_before_second_query)
                    self.assertIsNotNone(first_stream_ref)
                    self.assertIsNone(first_stream_ref())
                    self.assertEqual(cursor.fetchall(), rows + rows)
            connection.commit()

            sleep_mock.assert_called_once_with(0.025)
            self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 4)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_read_only_and_autocommit_queries_do_not_retry_midstream_aborted(self):
        """Verifies autocommit and read-only transaction queries do not wrap
        in ChecksumIterator or retry mid-stream Aborted, and close held
        iterators with InterfaceError on cursor.close().
        """
        for mode, autocommit, read_only in (
            ("autocommit", True, False),
            ("read_only", False, True),
        ):
            with self.subTest(mode=mode):
                self.spanner_service.clear_requests()
                add_single_result(
                    _SELECT_SQL, "name", TypeCode.STRING, [("Row1",), ("Row2",)]
                )
                add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())

                connection = Connection(self.instance, self.database)
                connection.autocommit = autocommit
                connection.read_only = read_only
                try:
                    with connection.cursor() as cursor:
                        cursor.execute(_SELECT_SQL)
                        held_iterator = iter(cursor)
                        with self._patch_retry_sleep() as sleep_mock:
                            self.assertEqual(cursor.fetchone(), ("Row1",))
                            with self.assertRaisesRegex(
                                Aborted, "Transaction was aborted"
                            ):
                                cursor.fetchone()
                        sleep_mock.assert_not_called()
                    with self.assertRaisesRegex(InterfaceError, "already closed"):
                        next(held_iterator)
                finally:
                    connection.close()

                self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 1)
