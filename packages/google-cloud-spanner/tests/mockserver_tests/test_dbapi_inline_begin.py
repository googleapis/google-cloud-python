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

"""Tests that the DBAPI uses inline begin for read-write transactions.

After removing the explicit ``Transaction.begin()`` call from
``Connection.transaction_checkout()``, the DBAPI should piggyback
``BeginTransaction`` on the first ``ExecuteSql`` / ``ExecuteUpdate`` request
via ``TransactionSelector(begin=...)``, eliminating one gRPC round-trip
per transaction.

Read-only transactions are unaffected — they still use an explicit
``BeginTransaction`` RPC via ``snapshot_checkout()``.
"""

from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

from google.api_core.exceptions import InvalidArgument, PermissionDenied
from google.protobuf import any_pb2
from google.protobuf.duration_pb2 import Duration
from google.rpc import code_pb2, status_pb2
from google.rpc.error_details_pb2 import RetryInfo
from grpc_status._common import code_to_grpc_status_code
from grpc_status.rpc_status import _Status

from google.cloud.spanner_dbapi import Connection, transaction_helper
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    RequestOptions,
    RollbackRequest,
    TypeCode,
)
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from tests._helpers import is_multiplexed_enabled
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_single_result,
    add_update_count,
    invalid_argument_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


def _aborted_status_with_retry_info(nanos: int) -> _Status:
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


def _permission_denied_status(message: str = "Permission denied.") -> _Status:
    error = status_pb2.Status(code=code_pb2.PERMISSION_DENIED, message=message)
    return _Status(
        code=code_to_grpc_status_code(error.code),
        details=error.message,
        trailing_metadata=(("grpc-status-details-bin", error.SerializeToString()),),
    )


class TestDbapiInlineBegin(MockServerTestBase):
    def setUp(self):
        super().setUp()
        add_single_result(
            "select name from singers", "name", TypeCode.STRING, [("Some Singer",)]
        )
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 1)

    def test_read_write_inline_begin(self):
        """Comprehensive check for a single-statement read-write transaction.

        Verifies:
        - No BeginTransactionRequest is sent
        - The ExecuteSqlRequest uses TransactionSelector(begin=ReadWrite(...))
        - The request sequence is [ExecuteSqlRequest, CommitRequest]
        - The query returns correct data
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            cursor.execute("select name from singers")
            rows = cursor.fetchall()
        connection.commit()

        self.assertEqual(
            [("Some Singer",)],
            rows,
            "Query should return the mocked result set",
        )

        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            0,
            len(begin_requests),
            "Read-write DBAPI transactions should not send "
            "a separate BeginTransactionRequest",
        )

        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertGreaterEqual(len(sql_requests), 1)
        first_sql = sql_requests[0]
        self.assertTrue(
            first_sql.transaction.begin.read_write
            == first_sql.transaction.begin.read_write,
        )
        self.assertIn(
            "read_write",
            first_sql.transaction.begin,
            "First ExecuteSqlRequest should use inline begin with "
            "TransactionSelector(begin=ReadWrite(...))",
        )

        self.assert_requests_sequence(
            self.spanner_service.requests,
            [ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_read_write_dml_request_sequence(self):
        """DML write via DBAPI: ExecuteSql + Commit (no BeginTransaction)."""
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
        connection.commit()

        self.assert_requests_sequence(
            self.spanner_service.requests,
            [ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

    def test_read_then_write_full_lifecycle(self):
        """Read + write in same transaction: verifies the complete inline begin lifecycle.

        Checks:
        - First ExecuteSqlRequest uses TransactionSelector(begin=ReadWrite(...))
        - Second ExecuteSqlRequest uses TransactionSelector(id=<txn_id>)
        - CommitRequest uses the same transaction_id as the second statement
        - Query returns correct data
        - Request sequence is [ExecuteSql, ExecuteSql, Commit]
        """
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            cursor.execute("select name from singers")
            rows = cursor.fetchall()
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
        connection.commit()

        self.assertEqual(
            [("Some Singer",)],
            rows,
            "Query should return the mocked result set",
        )

        self.assert_requests_sequence(
            self.spanner_service.requests,
            [ExecuteSqlRequest, ExecuteSqlRequest, CommitRequest],
            TransactionType.READ_WRITE,
        )

        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(2, len(sql_requests))

        first = sql_requests[0]
        self.assertIn(
            "read_write",
            first.transaction.begin,
            "First statement should use inline begin",
        )

        second = sql_requests[1]
        self.assertNotEqual(
            b"",
            second.transaction.id,
            "Second statement should use TransactionSelector(id=...) "
            "with the transaction_id returned from inline begin",
        )

        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(1, len(commit_requests))
        self.assertEqual(
            second.transaction.id,
            commit_requests[0].transaction_id,
            "CommitRequest must reference the same transaction_id "
            "that the second ExecuteSqlRequest used",
        )

    def test_read_only_still_uses_explicit_begin(self):
        """Read-only transactions should still use explicit BeginTransaction."""
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        connection.read_only = True
        with connection.cursor() as cursor:
            cursor.execute("select name from singers")
            rows = cursor.fetchall()
        connection.commit()

        self.assertEqual(
            [("Some Singer",)],
            rows,
            "Read-only query should return the mocked result set",
        )

        self.assert_requests_sequence(
            self.spanner_service.requests,
            [BeginTransactionRequest, ExecuteSqlRequest],
            TransactionType.READ_ONLY,
        )

    def test_rollback_after_inline_begin(self):
        """Rollback after DML sends RollbackRequest with the correct transaction_id."""
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
        connection.rollback()

        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            0,
            len(begin_requests),
            "Rollback path should not use BeginTransactionRequest",
        )

        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(1, len(sql_requests))

        rollback_requests = [
            r for r in self.spanner_service.requests if isinstance(r, RollbackRequest)
        ]
        self.assertEqual(
            1,
            len(rollback_requests),
            "A RollbackRequest should be sent after DML + rollback",
        )

        txn_id_from_inline_begin = sql_requests[0].transaction.begin
        self.assertIn(
            "read_write",
            txn_id_from_inline_begin,
            "DML should have used inline begin",
        )

        self.assertNotEqual(
            b"",
            rollback_requests[0].transaction_id,
            "RollbackRequest must carry the transaction_id obtained via inline begin",
        )

    def test_inline_begin_with_abort_retry(self):
        """Transaction retry after abort should work with inline begin.

        The DBAPI replays recorded statements on abort. With inline begin,
        the retried ExecuteSqlRequest should again use inline begin.
        """
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
        connection.commit()

        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            0,
            len(begin_requests),
            "Retried transaction should also use inline begin, "
            "not explicit BeginTransactionRequest",
        )

        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(
            2, len(sql_requests), "Expected 2 ExecuteSqlRequests: original + retry"
        )
        for i, req in enumerate(sql_requests):
            self.assertIn(
                "read_write",
                req.transaction.begin,
                f"ExecuteSqlRequest[{i}] should use inline begin",
            )

        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            2,
            len(commit_requests),
            "Expected 2 CommitRequests: the aborted original + the successful retry",
        )
        for i, cr in enumerate(commit_requests):
            self.assertNotEqual(
                b"",
                cr.transaction_id,
                f"CommitRequest[{i}] must carry a transaction_id from inline begin",
            )

    def test_dml_fails_retry_succeeds_continues_transaction(self):
        """If the first statement (inline begin) fails with a non-abort error,
        it does not return a transaction ID. The driver should immediately
        execute an explicit BeginTransaction RPC and retry the first statement.
        The second statement should then use the transaction ID returned by the
        explicit BeginTransaction RPC.
        """
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_update_count(
            "insert into singers (id, name) values (2, 'Invalid Singer')", 0
        )
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 0)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            # First statement attempt 1 fails (inline begin), attempt 2 (retry) succeeds.
            # We no longer expect an exception since retry succeeds.
            cursor.execute(
                "insert into singers (id, name) values (2, 'Invalid Singer')"
            )

            # Application continues transaction with a second statement.
            # This should still be part of the same transaction (or rather,
            # Spanner DBAPI must use the valid transaction ID acquired during
            # the retry of the first statement).
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")

        connection.commit()

        # Check that we eventually sent a CommitRequest
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            1,
            len(commit_requests),
            "A CommitRequest should be sent for the transaction",
        )

        # Check ExecuteSqlRequests
        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(
            3,
            len(sql_requests),
            "Expected three ExecuteSqlRequests (first failed, first retry succeeded, second succeeded)",
        )

        # Verify transaction states
        first = sql_requests[0]
        self.assertIn(
            "read_write",
            first.transaction.begin,
            "First failed statement should have used inline begin",
        )

        second = sql_requests[1]
        self.assertEqual(
            first.sql,
            second.sql,
            "Second statement should be a retry of the first statement",
        )
        self.assertNotEqual(
            b"",
            second.transaction.id,
            "Second statement (retry) should use TransactionSelector(id=...) from an explicit BeginTransaction",
        )

        third = sql_requests[2]
        self.assertNotEqual(
            first.sql, third.sql, "Third statement should be the new statement"
        )
        self.assertEqual(
            second.transaction.id,
            third.transaction.id,
            "Third statement should use the same explicit transaction as the retry",
        )
        # Verify that a BeginTransactionRequest was sent.
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            1, len(begin_requests), "Expected exactly 1 BeginTransactionRequest"
        )

    def test_query_fails_retry_succeeds_continues_transaction(self):
        """If the first statement (inline begin) is a query and it fails with a non-abort error,
        it does not return a transaction ID. The driver should immediately
        execute an explicit BeginTransaction RPC and retry the query.
        The second statement should then use the transaction ID returned by the
        explicit BeginTransaction RPC.
        """
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_single_result(
            "select name from singers", "name", TypeCode.STRING, [("Some Singer",)]
        )
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            # First statement attempt 1 fails (inline begin), attempt 2 (retry) succeeds.
            # We no longer expect an exception since retry succeeds.
            cursor.execute("select name from singers")
            rows = cursor.fetchall()
            self.assertEqual([("Some Singer",)], rows)

            # Application continues transaction
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")

        connection.commit()

        # Check that we eventually sent a CommitRequest
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            1,
            len(commit_requests),
            "A CommitRequest should be sent for the transaction",
        )

        # Verify that a BeginTransactionRequest was sent.
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            1, len(begin_requests), "Expected exactly 1 BeginTransactionRequest"
        )

        # Check ExecuteStreamingSqlRequests
        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(3, len(sql_requests), "Expected exactly 3 ExecuteSqlRequests")

    def test_executemany_fails_retry_succeeds_continues_transaction(self):
        """If the first statement (inline begin) is an executemany (Batch DML) and it fails with a non-abort error,
        it does not return a transaction ID. The driver should immediately
        execute an explicit BeginTransaction RPC and retry the executemany.
        The second statement should then use the transaction ID returned by the
        explicit BeginTransaction RPC.
        """
        add_error(SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status())
        add_update_count("insert into singers (id, name) values (@a0, @a1)", 1)
        add_update_count("insert into singers (id, name) values (3, 'Third Singer')", 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            cursor.executemany(
                "insert into singers (id, name) values (%s, %s)",
                [(1, "Some Singer"), (2, "Another Singer")],
            )

            cursor.execute("insert into singers (id, name) values (3, 'Third Singer')")

        connection.commit()

        # Check that we eventually sent a CommitRequest
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            1,
            len(commit_requests),
            "A CommitRequest should be sent for the transaction",
        )

        # Verify that a BeginTransactionRequest was sent.
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            1, len(begin_requests), "Expected exactly 1 BeginTransactionRequest"
        )

        # Check ExecuteBatchDmlRequests
        batch_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, ExecuteBatchDmlRequest)
        ]
        self.assertEqual(
            2, len(batch_requests), "Expected exactly 2 ExecuteBatchDmlRequests"
        )

        # Check ExecuteSqlRequests (the second statement)
        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(1, len(sql_requests), "Expected exactly 1 ExecuteSqlRequests")

    def test_executemany_fails_with_status_continues_transaction(self):
        """Batch DML fails by returning a non-OK status in the response,
        but the response still includes a transaction ID from inline begin.
        No explicit BeginTransaction is necessary. The second statement
        should use the transaction ID returned by the ExecuteBatchDml response.
        """
        self.spanner_service.add_batch_dml_response_status(
            status_pb2.Status(
                code=code_pb2.INVALID_ARGUMENT, message="Invalid argument."
            )
        )
        add_update_count("insert into singers (id, name) values (@a0, @a1)", 1)
        add_update_count("insert into singers (id, name) values (3, 'Third Singer')", 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            try:
                cursor.executemany(
                    "insert into singers (id, name) values (%s, %s)",
                    [(1, "Some Singer"), (2, "Another Singer")],
                )
                self.fail("Expected ProgrammingError")
            except ProgrammingError as error:
                self.assertIsInstance(error.__cause__, InvalidArgument)

            cursor.execute("insert into singers (id, name) values (3, 'Third Singer')")

        connection.commit()

        # Check that we eventually sent a CommitRequest
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            1,
            len(commit_requests),
            "A CommitRequest should be sent for the transaction",
        )

        # Verify that NO BeginTransactionRequest was sent.
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            0, len(begin_requests), "Expected exactly 0 BeginTransactionRequests"
        )

        # Check ExecuteBatchDmlRequests
        batch_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, ExecuteBatchDmlRequest)
        ]
        self.assertEqual(
            1, len(batch_requests), "Expected exactly 1 ExecuteBatchDmlRequest"
        )

        # Check ExecuteSqlRequests (the second statement)
        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(1, len(sql_requests), "Expected exactly 1 ExecuteSqlRequest")

        batch_req = batch_requests[0]
        self.assertIn(
            "read_write",
            batch_req.transaction.begin,
            "First statement should have used inline begin",
        )

        sql_req = sql_requests[0]
        self.assertNotEqual(
            b"",
            sql_req.transaction.id,
            "Second statement should use TransactionSelector(id=...) returned from ExecuteBatchDml inline begin",
        )
        self.assertEqual(
            sql_req.transaction.id,
            commit_requests[0].transaction_id,
            "Commit request should use the same explicit transaction as the second statement",
        )

    def test_executemany_fails_with_status_no_transaction_id_retries_and_continues_transaction(
        self,
    ):
        """Batch DML fails by returning a non-OK status in the response,
        and without a transaction ID.
        The driver should immediately execute an explicit BeginTransaction RPC
        and retry the ExecuteBatchDml.
        The second statement should use the transaction ID returned by the explicit BeginTransaction.
        """
        self.spanner_service.add_batch_dml_response_status(
            status_pb2.Status(
                code=code_pb2.INVALID_ARGUMENT, message="Invalid argument."
            ),
            include_transaction_id=False,
        )
        add_update_count("insert into singers (id, name) values (@a0, @a1)", 1)
        add_update_count("insert into singers (id, name) values (3, 'Third Singer')", 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            # First attempt fails with INVALID_ARGUMENT but NO transaction ID.
            # Driver catches this, starts explicit transaction, and retries.
            # Retry succeeds. No exception is raised.
            cursor.executemany(
                "insert into singers (id, name) values (%s, %s)",
                [(1, "Some Singer"), (2, "Another Singer")],
            )

            cursor.execute("insert into singers (id, name) values (3, 'Third Singer')")

        connection.commit()

        # Check requests
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(1, len(commit_requests))

        # We expect an explicit BeginTransactionRequest because the first response had no transaction_id
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(1, len(begin_requests))

        batch_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, ExecuteBatchDmlRequest)
        ]
        self.assertEqual(2, len(batch_requests))

        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(1, len(sql_requests))

        first_batch = batch_requests[0]
        self.assertIn("read_write", first_batch.transaction.begin)

        second_batch = batch_requests[1]
        self.assertNotEqual(b"", second_batch.transaction.id)

        sql_req = sql_requests[0]
        self.assertEqual(second_batch.transaction.id, sql_req.transaction.id)
        self.assertEqual(second_batch.transaction.id, commit_requests[0].transaction_id)

    def test_executemany_fails_retry_fails_continues_transaction(self):
        """If the first statement (inline begin) is an executemany (Batch DML) and it fails with a non-abort error,
        it does not return a transaction ID. The driver should immediately
        execute an explicit BeginTransaction RPC and retry the executemany.
        If the immediate retry ALSO fails, the exception is propagated to the user.
        If the application catches this exception and continues, the second statement
        should still use the transaction ID returned by the explicit BeginTransaction.
        """
        add_error(SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status())
        add_error(SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status())
        add_update_count("insert into singers (id, name) values (3, 'Third Singer')", 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            try:
                cursor.executemany(
                    "insert into singers (id, name) values (%s, %s)",
                    [(1, "Some Singer"), (2, "Another Singer")],
                )
                self.fail("Expected InvalidArgument")
            except ProgrammingError:
                # Expect error (e.g., INVALID_ARGUMENT because of invalid syntax)
                pass

            cursor.execute("insert into singers (id, name) values (3, 'Third Singer')")

        connection.commit()

        # Check that we eventually sent a CommitRequest
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            1,
            len(commit_requests),
            "A CommitRequest should be sent for the transaction",
        )

        # Verify that a BeginTransactionRequest was sent.
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            1, len(begin_requests), "Expected exactly 1 BeginTransactionRequest"
        )

        # Check ExecuteBatchDmlRequests
        batch_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, ExecuteBatchDmlRequest)
        ]
        self.assertEqual(
            2, len(batch_requests), "Expected exactly 2 ExecuteBatchDmlRequests"
        )

        first_batch = batch_requests[0]
        self.assertIn(
            "read_write",
            first_batch.transaction.begin,
            "First failed statement should have used inline begin",
        )

        second_batch = batch_requests[1]
        self.assertEqual(
            first_batch.statements,
            second_batch.statements,
            "Second statement should be a retry of the first statement",
        )
        self.assertNotEqual(
            b"",
            second_batch.transaction.id,
            "Second statement (retry) should use TransactionSelector(id=...) from an explicit BeginTransaction",
        )

        # Check ExecuteSqlRequests (the second statement)
        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(1, len(sql_requests), "Expected exactly 1 ExecuteSqlRequests")

        sql_req = sql_requests[0]
        self.assertEqual(
            second_batch.transaction.id,
            sql_req.transaction.id,
            "Third statement should use the same explicit transaction as the retry",
        )

    def test_dml_fails_retry_fails_continues_transaction(self):
        """If the first statement (inline begin) fails with a non-abort error,
        it does not return a transaction ID. The driver should immediately
        execute an explicit BeginTransaction RPC and retry the first statement.
        If the immediate retry ALSO fails, the exception is propagated to the user.
        If the application catches this exception and continues, the second statement
        should still use the transaction ID returned by the explicit BeginTransaction.
        """
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            try:
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Invalid Singer')"
                )
                self.fail("Expected ProgrammingError")
            except ProgrammingError:
                # Expect error (e.g., INVALID_ARGUMENT because of invalid syntax)
                pass

            # Application catches the error from the failed retry and continues.
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")

        connection.commit()

        # Check that we eventually sent a CommitRequest
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            1,
            len(commit_requests),
            "A CommitRequest should be sent for the transaction",
        )

        # Verify that a BeginTransactionRequest was sent.
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            1, len(begin_requests), "Expected exactly 1 BeginTransactionRequest"
        )

        # Check ExecuteSqlRequests
        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(3, len(sql_requests), "Expected exactly 3 ExecuteSqlRequests")

    def test_query_fails_retry_fails_continues_transaction(self):
        """If the first statement (inline begin) is a query and it fails with a non-abort error,
        it does not return a transaction ID. The driver should immediately
        execute an explicit BeginTransaction RPC and retry the query.
        If the immediate retry ALSO fails, the exception is propagated to the user.
        If the application catches this exception and continues, the second statement
        should still use the transaction ID returned by the explicit BeginTransaction.
        """
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        with connection.cursor() as cursor:
            try:
                cursor.execute("select name from invalid_singers")
                cursor.fetchall()
                self.fail("Expected ProgrammingError")
            except ProgrammingError:
                # Expect error (e.g., INVALID_ARGUMENT because of invalid syntax)
                pass

            # Application catches the error from the failed retry and continues.
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")

        connection.commit()

        # Check that we eventually sent a CommitRequest
        commit_requests = [
            r for r in self.spanner_service.requests if isinstance(r, CommitRequest)
        ]
        self.assertEqual(
            1,
            len(commit_requests),
            "A CommitRequest should be sent for the transaction",
        )

        # Verify that a BeginTransactionRequest was sent.
        begin_requests = [
            r
            for r in self.spanner_service.requests
            if isinstance(r, BeginTransactionRequest)
        ]
        self.assertEqual(
            1, len(begin_requests), "Expected exactly 1 BeginTransactionRequest"
        )

        # Check ExecuteSqlRequests
        sql_requests = [
            r for r in self.spanner_service.requests if isinstance(r, ExecuteSqlRequest)
        ]
        self.assertEqual(3, len(sql_requests), "Expected exactly 3 ExecuteSqlRequests")

        first = sql_requests[0]
        self.assertIn(
            "read_write",
            first.transaction.begin,
            "First failed statement should have used inline begin",
        )

        second = sql_requests[1]
        self.assertEqual(
            first.sql,
            second.sql,
            "Second statement should be a retry of the first statement",
        )
        self.assertNotEqual(
            b"",
            second.transaction.id,
            "Second statement (retry) should use TransactionSelector(id=...) from an explicit BeginTransaction",
        )

        third = sql_requests[2]
        self.assertNotEqual(
            first.sql, third.sql, "Third statement should be the new statement"
        )
        self.assertEqual(
            second.transaction.id,
            third.transaction.id,
            "Third statement should use the same explicit transaction as the retry",
        )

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
        expected = (
            expected_multiplexed_ids
            if is_multiplexed_enabled(TransactionType.READ_WRITE)
            else [b""] * len(expected_multiplexed_ids)
        )
        self.assertEqual(self._previous_transaction_ids(), expected)

    def test_dml_inline_begin_fallback_aborted_retries_with_retry_info(self):
        """Aborted from explicit BeginTransaction fallback retries DML with RetryInfo."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            _aborted_status_with_retry_info(20_000_000),
        )

        with self._open_connection() as connection:
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "insert into singers (id, name) values (1, 'Some Singer')"
                    )
                    self.assertEqual(cursor.rowcount, 1)
            connection.commit()

        sleep_mock.assert_called_once_with(0.02)
        sql_requests = self._requests_of_type(ExecuteSqlRequest)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(sql_requests), 2)
        self.assertIn("read_write", sql_requests[0].transaction.begin)
        self.assertIn("read_write", sql_requests[1].transaction.begin)
        self.assertEqual(len(commit_requests), 1)
        self.assertNotEqual(commit_requests[0].transaction_id, b"")
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_query_inline_begin_fallback_aborted_retries_and_returns_rows(self):
        """Aborted from explicit BeginTransaction fallback retries a query cleanly."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            _aborted_status_with_retry_info(15_000_000),
        )

        with self._open_connection() as connection:
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.execute("select name from singers")
                    rows = cursor.fetchall()
            connection.commit()

        self.assertEqual(rows, [("Some Singer",)])
        sleep_mock.assert_called_once_with(0.015)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 2)
        self.assertEqual(len(commit_requests), 1)
        self.assertNotEqual(commit_requests[0].transaction_id, b"")
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_dml_inline_begin_fallback_non_aborted_error_propagates_without_retry(self):
        """Non-Aborted error from explicit BeginTransaction fallback propagates once."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            _permission_denied_status("begin denied"),
        )

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(PermissionDenied, "begin denied"):
                    cursor.execute(
                        "insert into singers (id, name) values (1, 'Some Singer')"
                    )

        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 1)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_executemany_grpc_error_inline_begin_fallback_aborted_retries_with_retry_info(
        self,
    ):
        """Aborted from explicit BeginTransaction fallback retries Batch DML with RetryInfo."""
        add_error(SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status())
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            _aborted_status_with_retry_info(25_000_000),
        )
        add_update_count("insert into singers (id, name) values (@a0, @a1)", 1)

        with self._open_connection() as connection:
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.executemany(
                        "insert into singers (id, name) values (%s, %s)",
                        [(1, "Some Singer"), (2, "Another Singer")],
                    )
                    self.assertEqual(cursor.rowcount, 2)
            connection.commit()

        sleep_mock.assert_called_once_with(0.025)
        batch_requests = self._requests_of_type(ExecuteBatchDmlRequest)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(batch_requests), 2)
        self.assertIn("read_write", batch_requests[0].transaction.begin)
        self.assertIn("read_write", batch_requests[1].transaction.begin)
        self.assertEqual(len(commit_requests), 1)
        self.assertNotEqual(commit_requests[0].transaction_id, b"")
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_executemany_status_no_transaction_id_fallback_aborted_retries_and_resets_attempt(
        self,
    ):
        """Non-OK Batch DML status without transaction ID retries after BeginTransaction Aborted."""
        invalid_status = status_pb2.Status(
            code=code_pb2.INVALID_ARGUMENT, message="Invalid argument."
        )
        self.spanner_service.add_batch_dml_response_status(
            invalid_status, include_transaction_id=False
        )
        self.spanner_service.add_batch_dml_response_status(
            invalid_status, include_transaction_id=False
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            _aborted_status_with_retry_info(30_000_000),
        )
        add_update_count("insert into singers (id, name) values (@a0, @a1)", 1)

        with self._open_connection() as connection:
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.executemany(
                        "insert into singers (id, name) values (%s, %s)",
                        [(1, "Some Singer"), (2, "Another Singer")],
                    )
                    self.assertEqual(cursor.rowcount, 2)
            connection.commit()

        sleep_mock.assert_called_once_with(0.03)
        batch_requests = self._requests_of_type(ExecuteBatchDmlRequest)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 2)
        self.assertEqual(len(batch_requests), 3)
        self.assertIn("read_write", batch_requests[0].transaction.begin)
        self.assertIn("read_write", batch_requests[1].transaction.begin)
        self.assertNotEqual(batch_requests[2].transaction.id, b"")
        self.assertEqual(len(commit_requests), 1)
        self.assertEqual(
            batch_requests[2].transaction.id, commit_requests[0].transaction_id
        )
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_executemany_status_no_transaction_id_fallback_non_aborted_error_not_retried_twice(
        self,
    ):
        """Non-Aborted error from Batch DML status fallback propagates without a second BeginTransaction."""
        self.spanner_service.add_batch_dml_response_status(
            status_pb2.Status(
                code=code_pb2.INVALID_ARGUMENT, message="Invalid argument."
            ),
            include_transaction_id=False,
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            _permission_denied_status("begin denied"),
        )

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(PermissionDenied, "begin denied"):
                    cursor.executemany(
                        "insert into singers (id, name) values (%s, %s)",
                        [(1, "Some Singer"), (2, "Another Singer")],
                    )

        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(self._requests_of_type(ExecuteBatchDmlRequest)), 1)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_inline_begin_fallback_succeeds_then_aborted_propagates_previous_transaction_id(
        self,
    ):
        """Explicit BeginTransaction fallback followed by Aborted resets fallback guard and keeps previous_transaction_id."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _aborted_status_with_retry_info(20_000_000),
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )

        with self._open_connection() as connection:
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "insert into singers (id, name) values (1, 'Some Singer')"
                    )
                    self.assertEqual(cursor.rowcount, 1)
            connection.commit()

        sleep_mock.assert_called_once_with(0.02)
        sql_requests = self._requests_of_type(ExecuteSqlRequest)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 2)
        self.assertEqual(len(sql_requests), 4)
        self.assertEqual(len(commit_requests), 1)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

        aborted_transaction_id = sql_requests[1].transaction.id
        self.assertNotEqual(aborted_transaction_id, b"")
        self.assertNotEqual(commit_requests[0].transaction_id, b"")
        self.assertNotEqual(commit_requests[0].transaction_id, aborted_transaction_id)
        self._assert_previous_transaction_ids(
            [b"", b"", aborted_transaction_id, aborted_transaction_id]
        )

    def test_start_batch_dml_run_batch_inline_begin_fallback_aborted_replays_and_commits(
        self,
    ):
        """START BATCH DML + RUN BATCH replays recorded batch setup when fallback BeginTransaction aborts."""
        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DML")
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                add_error(
                    SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status()
                )
                add_error(
                    SpannerServicer.BeginTransaction.__name__,
                    _aborted_status_with_retry_info(25_000_000),
                )
                with self._patch_retry_sleep() as sleep_mock:
                    cursor.execute("RUN BATCH")
                self.assertEqual(cursor.rowcount, 1)
            connection.commit()

        sleep_mock.assert_called_once_with(0.025)
        batch_requests = self._requests_of_type(ExecuteBatchDmlRequest)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(batch_requests), 2)
        self.assertEqual(len(commit_requests), 1)
        self.assertNotEqual(commit_requests[0].transaction_id, b"")
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_replay_inline_begin_fallback_aborted_preserves_previous_transaction_id(
        self,
    ):
        """Aborted during replay's inline-begin fallback honors RetryInfo and preserves previous_transaction_id."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                with self.assertRaises(ProgrammingError) as raised:
                    cursor.execute(
                        "insert into singers (id, name) values (2, 'Invalid Singer')"
                    )
                self.assertIsInstance(raised.exception.__cause__, InvalidArgument)
                self.assertIn("Invalid argument.", str(raised.exception.__cause__))
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )

            add_error(
                SpannerServicer.Commit.__name__,
                _aborted_status_with_retry_info(10_000_000),
            )
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
            )
            add_error(
                SpannerServicer.BeginTransaction.__name__,
                _aborted_status_with_retry_info(40_000_000),
            )
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
            )
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
            )

            with self._patch_retry_sleep() as sleep_mock:
                connection.commit()

        self.assertEqual(
            sleep_mock.call_args_list,
            [mock.call(0.01), mock.call(0.04)],
        )
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 3)
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 7)
        self.assertEqual(len(commit_requests), 2)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

        first_transaction_id = commit_requests[0].transaction_id
        self.assertNotEqual(first_transaction_id, b"")
        self._assert_previous_transaction_ids([b"", b""] + [first_transaction_id] * 4)

    def test_batch_dml_replay_inline_begin_fallback_aborted_preserves_previous_transaction_id(
        self,
    ):
        """Aborted during Batch DML replay's inline-begin fallback honors RetryInfo and keeps previous_transaction_id."""
        add_error(SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status())
        add_error(SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status())

        with self._open_connection() as connection:
            with connection.cursor() as cursor:
                with self.assertRaises(ProgrammingError) as raised:
                    cursor.executemany(
                        "insert into singers (id, name) values (%s, %s)",
                        [(1, "Some Singer"), (2, "Another Singer")],
                    )
                self.assertIsInstance(raised.exception.__cause__, InvalidArgument)
                self.assertIn("Invalid argument.", str(raised.exception.__cause__))
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )

            add_error(
                SpannerServicer.Commit.__name__,
                _aborted_status_with_retry_info(10_000_000),
            )
            add_error(
                SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status()
            )
            add_error(
                SpannerServicer.BeginTransaction.__name__,
                _aborted_status_with_retry_info(35_000_000),
            )
            add_error(
                SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status()
            )
            add_error(
                SpannerServicer.ExecuteBatchDml.__name__, invalid_argument_status()
            )

            with self._patch_retry_sleep() as sleep_mock:
                connection.commit()

        self.assertEqual(
            sleep_mock.call_args_list,
            [mock.call(0.01), mock.call(0.035)],
        )
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 3)
        self.assertEqual(len(self._requests_of_type(ExecuteBatchDmlRequest)), 5)
        self.assertEqual(len(self._requests_of_type(ExecuteSqlRequest)), 2)
        self.assertEqual(len(commit_requests), 2)
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

        first_transaction_id = commit_requests[0].transaction_id
        self.assertNotEqual(first_transaction_id, b"")
        self._assert_previous_transaction_ids([b"", b""] + [first_transaction_id] * 4)

    def test_first_statement_inline_begin_aborted_skips_explicit_begin_and_retries(
        self,
    ):
        """Direct Aborted on an inline-begin first statement retries inline without BeginTransaction."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__,
            _aborted_status_with_retry_info(15_000_000),
        )

        with self._open_connection() as connection:
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "insert into singers (id, name) values (1, 'Some Singer')"
                    )
                    self.assertEqual(cursor.rowcount, 1)
            connection.commit()

        sleep_mock.assert_called_once_with(0.015)
        sql_requests = self._requests_of_type(ExecuteSqlRequest)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 0)
        self.assertEqual(len(sql_requests), 2)
        self.assertIn("read_write", sql_requests[0].transaction.begin)
        self.assertIn("read_write", sql_requests[1].transaction.begin)
        self.assertEqual(len(commit_requests), 1)
        self.assertNotEqual(commit_requests[0].transaction_id, b"")
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)

    def test_request_tag_and_priority_preserved_across_inline_begin_fallback_retry(
        self,
    ):
        """One-shot request_tag and request_priority survive inline-begin fallback retry."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )

        with self._open_connection() as connection:
            connection.request_priority = RequestOptions.Priority.PRIORITY_LOW
            with connection.cursor() as cursor:
                cursor.request_tag = "retry_tag"
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                self.assertIsNone(cursor.request_tag)
                self.assertIsNone(connection.request_priority)
                self.assertEqual(cursor.rowcount, 1)
            connection.commit()

        sql_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(sql_requests), 2)
        for request in sql_requests:
            self.assertEqual(request.request_options.request_tag, "retry_tag")
            self.assertEqual(
                request.request_options.priority, RequestOptions.Priority.PRIORITY_LOW
            )

    def test_request_tag_and_priority_preserved_across_aborted_fallback_retry(
        self,
    ):
        """One-shot request_tag and request_priority survive fallback Aborted retries."""
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            _aborted_status_with_retry_info(15_000_000),
        )

        with self._open_connection() as connection:
            connection.request_priority = RequestOptions.Priority.PRIORITY_LOW
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.request_tag = "retry_tag"
                    cursor.execute(
                        "insert into singers (id, name) values (1, 'Some Singer')"
                    )
                    self.assertIsNone(cursor.request_tag)
                    self.assertIsNone(connection.request_priority)
                    self.assertEqual(cursor.rowcount, 1)
            connection.commit()

        sleep_mock.assert_called_once_with(0.015)
        sql_requests = self._requests_of_type(ExecuteSqlRequest)
        commit_requests = self._requests_of_type(CommitRequest)
        self.assertEqual(len(self._requests_of_type(BeginTransactionRequest)), 1)
        self.assertEqual(len(sql_requests), 2)
        self.assertEqual(len(commit_requests), 1)
        self.assertNotEqual(commit_requests[0].transaction_id, b"")
        self.assertEqual(len(self._requests_of_type(RollbackRequest)), 0)
        for request in sql_requests:
            self.assertEqual(request.request_options.request_tag, "retry_tag")
            self.assertEqual(
                request.request_options.priority, RequestOptions.Priority.PRIORITY_LOW
            )

    def test_executemany_dml_returns_iterable_row_counts(self):
        """Batch DML returns an iterable result set of row counts in both autocommit modes."""
        add_update_count("insert into singers (id, name) values (@a0, @a1)", 1)

        for autocommit in (True, False):
            with self.subTest(autocommit=autocommit):
                connection = Connection(self.instance, self.database)
                connection.autocommit = autocommit
                try:
                    with connection.cursor() as cursor:
                        cursor.executemany(
                            "insert into singers (id, name) values (%s, %s)",
                            [(1, "Some Singer"), (2, "Another Singer")],
                        )
                        self.assertEqual(cursor.rowcount, 2)
                        self.assertEqual(cursor.fetchall(), [1, 1])
                    if not autocommit:
                        connection.commit()
                finally:
                    connection.close()
