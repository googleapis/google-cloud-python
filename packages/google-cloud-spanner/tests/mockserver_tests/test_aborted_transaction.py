# Copyright 2024 Google LLC All rights reserved.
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
from unittest import mock

from google.api_core import exceptions
from google.protobuf import any_pb2
from google.protobuf.duration_pb2 import Duration
from google.rpc import code_pb2, status_pb2
from google.rpc.error_details_pb2 import RetryInfo
from grpc_status._common import code_to_grpc_status_code
from grpc_status.rpc_status import _Status
from test_utils import retry

from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    KeySet,
    ReadRequest,
    TypeCode,
)
from google.cloud.spanner_v1._async.transaction import Transaction as AsyncTransaction
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from google.cloud.spanner_v1.transaction import Transaction
from tests._helpers import is_multiplexed_enabled
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    aborted_status,
    add_error,
    add_execute_streaming_sql_error,
    add_single_result,
    add_streaming_read_error,
    add_update_count,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


def _is_aborted_error(exc):
    """Check if exception is Aborted."""
    return isinstance(exc, exceptions.Aborted)


# Retry on Aborted exceptions
retry_maybe_aborted_txn = retry.RetryErrors(
    exceptions.Aborted,
    error_predicate=_is_aborted_error,
    max_tries=5,
    delay=0,
    backoff=1,
)


def _aborted_status_with_details_retry_info(nanos: int) -> _Status:
    retry_info = RetryInfo(retry_delay=Duration(seconds=0, nanos=nanos))
    packed_detail = any_pb2.Any()
    packed_detail.Pack(retry_info)
    error = status_pb2.Status(
        code=code_pb2.ABORTED,
        message="Transaction was aborted.",
        details=[packed_detail],
    )
    return _Status(
        code=code_to_grpc_status_code(error.code),
        details=error.message,
        trailing_metadata=(("grpc-status-details-bin", error.SerializeToString()),),
    )


class TestAbortedTransaction(MockServerTestBase):
    def test_run_in_transaction_commit_aborted(self):
        # Add an Aborted error for the Commit method on the mock server.
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        # Run a transaction. The Commit method will return Aborted the first
        # time that the transaction tries to commit. It will then be retried
        # and succeed.
        self.database.run_in_transaction(_insert_mutations)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [
                BeginTransactionRequest,
                CommitRequest,
                BeginTransactionRequest,
                CommitRequest,
            ],
            TransactionType.READ_WRITE,
        )

    def test_run_in_transaction_update_aborted(self):
        add_update_count("update my_table set my_col=1 where id=2", 1)
        add_error(SpannerServicer.ExecuteSql.__name__, aborted_status())
        self.database.run_in_transaction(_execute_update)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_run_in_transaction_query_aborted(self):
        add_single_result(
            "select value from my_table where id=1",
            "value",
            TypeCode.STRING,
            "my-value",
        )
        add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
        self.database.run_in_transaction(_execute_query)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_run_in_transaction_query_mid_stream_aborted(self):
        # Verify mid-stream Aborted on ExecuteStreamingSql triggers full transaction
        # retry after yielding partial rows from the first attempt.
        sql = "select value from my_table where id=1"
        add_single_result(
            sql,
            "value",
            TypeCode.STRING,
            [("row1",), ("row2",)],
        )
        add_execute_streaming_sql_error(sql, 1, aborted_status())

        observed_attempts = []
        partial_rows_seen = []

        def _query_tracking_partials(transaction: Transaction):
            attempt_rows = []
            for row in transaction.execute_sql(sql):
                attempt_rows.append(row)
                partial_rows_seen.append(row)
            observed_attempts.append(attempt_rows)
            return attempt_rows

        result = self.database.run_in_transaction(_query_tracking_partials)
        self.assertEqual([["row1"], ["row2"]], result)
        self.assertEqual([[["row1"], ["row2"]]], observed_attempts)
        self.assertEqual([["row1"], ["row1"], ["row2"]], partial_rows_seen)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_run_in_transaction_streaming_read_mid_stream_aborted(self):
        # Verify mid-stream Aborted on StreamingRead triggers full transaction retry
        # after yielding partial rows from the first attempt.
        add_single_result(
            "SELECT value FROM my_table",
            "value",
            TypeCode.STRING,
            [("row1",), ("row2",)],
        )
        add_streaming_read_error("my_table", ["value"], 1, aborted_status())

        partial_rows_seen = []

        def _read_tracking_partials(transaction: Transaction):
            attempt_rows = []
            for row in transaction.read(
                table="my_table",
                columns=["value"],
                keyset=KeySet(all_=True),
            ):
                attempt_rows.append(row)
                partial_rows_seen.append(row)
            return attempt_rows

        result = self.database.run_in_transaction(_read_tracking_partials)
        self.assertEqual([["row1"], ["row2"]], result)
        self.assertEqual([["row1"], ["row1"], ["row2"]], partial_rows_seen)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ReadRequest, ReadRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_run_in_transaction_batch_dml_aborted(self):
        add_update_count("update my_table set my_col=1 where id=1", 1)
        add_update_count("update my_table set my_col=1 where id=2", 1)
        add_error(SpannerServicer.ExecuteBatchDml.__name__, aborted_status())
        self.database.run_in_transaction(_execute_batch_dml)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteBatchDmlRequest, ExecuteBatchDmlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_batch_commit_aborted(self):
        # Add an Aborted error for the Commit method on the mock server.
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        with self.database.batch() as batch:
            batch.insert(
                table="Singers",
                columns=("SingerId", "FirstName", "LastName"),
                values=[
                    (1, "Marc", "Richards"),
                    (2, "Catalina", "Smith"),
                    (3, "Alice", "Trentor"),
                    (4, "Lea", "Martin"),
                    (5, "David", "Lomond"),
                ],
            )
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [CommitRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_retry_helper(self):
        # Add an Aborted error for the Commit method on the mock server.
        # The error is popped after the first use, so the retry will succeed.
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        @retry_maybe_aborted_txn
        def do_commit():
            session = self.database.session()
            session.create()
            transaction = session.transaction()
            transaction.begin()
            transaction.insert("my_table", ["col1, col2"], [{"col1": 1, "col2": "One"}])
            transaction.commit()

        do_commit()

    def test_run_in_transaction_aborted_honors_grpc_status_details_retry_info(self):
        add_error(
            SpannerServicer.Commit.__name__,
            _aborted_status_with_details_retry_info(nanos=60_000_000),
        )
        with mock.patch("google.cloud.spanner_v1._helpers.time.sleep") as sleep_mock:
            self.database.run_in_transaction(_insert_mutations)
        sleep_mock.assert_called_once_with(0.06)

    def test_run_in_transaction_preserves_previous_transaction_id_on_pre_begin_abort(
        self,
    ):
        sql = "update my_table set my_col=1 where id=2"
        add_update_count(sql, 1)
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        attempts = 0

        def _execute_update_with_pre_begin_abort(transaction: Transaction):
            nonlocal attempts
            attempts += 1
            if attempts == 2:
                add_error(SpannerServicer.ExecuteSql.__name__, aborted_status())
            transaction.execute_update(sql)

        self.database.run_in_transaction(_execute_update_with_pre_begin_abort)
        self.assertEqual(attempts, 4)

        commit_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, CommitRequest)
        ]
        execute_sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        self.assertEqual(len(commit_requests), 3)
        self.assertEqual(len(execute_sql_requests), 4)

        previous_ids = [
            request.transaction.begin.read_write.multiplexed_session_previous_transaction_id
            for request in execute_sql_requests
        ]
        if is_multiplexed_enabled(TransactionType.READ_WRITE):
            self.assertEqual(
                previous_ids,
                [
                    b"",
                    commit_requests[0].transaction_id,
                    commit_requests[0].transaction_id,
                    commit_requests[1].transaction_id,
                ],
            )
        else:
            self.assertEqual(previous_ids, [b"", b"", b"", b""])


class TestAbortedTransactionAsync(AsyncMockServerTestBase):
    async def test_async_run_in_transaction_commit_aborted(self):
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        database = await self.get_database()
        await database.run_in_transaction(_async_insert_mutations)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [
                BeginTransactionRequest,
                CommitRequest,
                BeginTransactionRequest,
                CommitRequest,
            ],
            TransactionType.READ_WRITE,
        )

    async def test_async_run_in_transaction_update_aborted(self):
        add_update_count("update my_table set my_col=1 where id=2", 1)
        add_error(SpannerServicer.ExecuteSql.__name__, aborted_status())
        database = await self.get_database()
        await database.run_in_transaction(_async_execute_update)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    async def test_async_run_in_transaction_query_aborted(self):
        add_single_result(
            "select value from my_table where id=1",
            "value",
            TypeCode.STRING,
            "my-value",
        )
        add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
        database = await self.get_database()
        await database.run_in_transaction(_async_execute_query)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    async def test_async_run_in_transaction_query_mid_stream_aborted(self):
        sql = "select value from my_table where id=1"
        add_single_result(
            sql,
            "value",
            TypeCode.STRING,
            [("row1",), ("row2",)],
        )
        add_execute_streaming_sql_error(sql, 1, aborted_status())

        observed_attempts = []
        partial_rows_seen = []

        async def _query_tracking_partials(transaction: AsyncTransaction):
            attempt_rows = []
            async for row in await transaction.execute_sql(sql):
                attempt_rows.append(row)
                partial_rows_seen.append(row)
            observed_attempts.append(attempt_rows)
            return attempt_rows

        database = await self.get_database()
        result = await database.run_in_transaction(_query_tracking_partials)
        self.assertEqual([["row1"], ["row2"]], result)
        self.assertEqual([[["row1"], ["row2"]]], observed_attempts)
        self.assertEqual([["row1"], ["row1"], ["row2"]], partial_rows_seen)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    async def test_async_run_in_transaction_streaming_read_mid_stream_aborted(self):
        add_single_result(
            "SELECT value FROM my_table",
            "value",
            TypeCode.STRING,
            [("row1",), ("row2",)],
        )
        add_streaming_read_error("my_table", ["value"], 1, aborted_status())

        partial_rows_seen = []

        async def _read_tracking_partials(transaction: AsyncTransaction):
            attempt_rows = []
            async for row in await transaction.read(
                table="my_table",
                columns=["value"],
                keyset=KeySet(all_=True),
            ):
                attempt_rows.append(row)
                partial_rows_seen.append(row)
            return attempt_rows

        database = await self.get_database()
        result = await database.run_in_transaction(_read_tracking_partials)
        self.assertEqual([["row1"], ["row2"]], result)
        self.assertEqual([["row1"], ["row1"], ["row2"]], partial_rows_seen)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ReadRequest, ReadRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    async def test_async_run_in_transaction_batch_dml_aborted(self):
        add_update_count("update my_table set my_col=1 where id=1", 1)
        add_update_count("update my_table set my_col=1 where id=2", 1)
        add_error(SpannerServicer.ExecuteBatchDml.__name__, aborted_status())
        database = await self.get_database()
        await database.run_in_transaction(_async_execute_batch_dml)
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteBatchDmlRequest, ExecuteBatchDmlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    async def test_async_batch_commit_aborted(self):
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        database = await self.get_database()
        async with database.batch() as batch:
            batch.insert(
                table="Singers",
                columns=("SingerId", "FirstName", "LastName"),
                values=[
                    (1, "Marc", "Richards"),
                    (2, "Catalina", "Smith"),
                    (3, "Alice", "Trentor"),
                    (4, "Lea", "Martin"),
                    (5, "David", "Lomond"),
                ],
            )
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [CommitRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    async def test_async_run_in_transaction_aborted_honors_grpc_status_details_retry_info(
        self,
    ):
        add_error(
            SpannerServicer.Commit.__name__,
            _aborted_status_with_details_retry_info(nanos=60_000_000),
        )
        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            await database.run_in_transaction(_async_insert_mutations)
        sleep_mock.assert_awaited_once_with(0.06)

    async def test_async_run_in_transaction_preserves_previous_transaction_id_on_pre_begin_abort(
        self,
    ):
        sql = "update my_table set my_col=1 where id=2"
        add_update_count(sql, 1)
        add_error(SpannerServicer.Commit.__name__, aborted_status())
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        attempts = 0

        async def _async_execute_update_with_pre_begin_abort(
            transaction: AsyncTransaction,
        ):
            nonlocal attempts
            attempts += 1
            if attempts == 2:
                add_error(SpannerServicer.ExecuteSql.__name__, aborted_status())
            await transaction.execute_update(sql)

        database = await self.get_database()
        await database.run_in_transaction(_async_execute_update_with_pre_begin_abort)
        self.assertEqual(attempts, 4)

        commit_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, CommitRequest)
        ]
        execute_sql_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, ExecuteSqlRequest)
        ]
        self.assertEqual(len(commit_requests), 3)
        self.assertEqual(len(execute_sql_requests), 4)

        previous_ids = [
            request.transaction.begin.read_write.multiplexed_session_previous_transaction_id
            for request in execute_sql_requests
        ]
        if is_multiplexed_enabled(TransactionType.READ_WRITE):
            self.assertEqual(
                previous_ids,
                [
                    b"",
                    commit_requests[0].transaction_id,
                    commit_requests[0].transaction_id,
                    commit_requests[1].transaction_id,
                ],
            )
        else:
            self.assertEqual(previous_ids, [b"", b"", b"", b""])


def _insert_mutations(transaction: Transaction):
    transaction.insert("my_table", ["col1", "col2"], ["value1", "value2"])


def _execute_update(transaction: Transaction):
    transaction.execute_update("update my_table set my_col=1 where id=2")


def _execute_query(transaction: Transaction):
    rows = transaction.execute_sql("select value from my_table where id=1")
    for _ in rows:
        pass


def _execute_batch_dml(transaction: Transaction):
    transaction.batch_update(
        [
            "update my_table set my_col=1 where id=1",
            "update my_table set my_col=1 where id=2",
        ]
    )


async def _async_insert_mutations(transaction: AsyncTransaction):
    transaction.insert("my_table", ["col1", "col2"], ["value1", "value2"])


async def _async_execute_update(transaction: AsyncTransaction):
    await transaction.execute_update("update my_table set my_col=1 where id=2")


async def _async_execute_query(transaction: AsyncTransaction):
    rows = await transaction.execute_sql("select value from my_table where id=1")
    async for _ in rows:
        pass


async def _async_execute_batch_dml(transaction: AsyncTransaction):
    await transaction.batch_update(
        [
            "update my_table set my_col=1 where id=1",
            "update my_table set my_col=1 where id=2",
        ]
    )
