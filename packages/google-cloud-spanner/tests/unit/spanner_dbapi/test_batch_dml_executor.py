# Copyright 2023 Google LLC All rights reserved.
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

import unittest
from unittest import mock

from google.api_core.exceptions import (
    Aborted,
    AlreadyExists,
    DeadlineExceeded,
    FailedPrecondition,
    InternalServerError,
    InvalidArgument,
    NotFound,
    OutOfRange,
    PermissionDenied,
    Unknown,
)
from google.protobuf import any_pb2
from google.protobuf.duration_pb2 import Duration
from google.rpc import code_pb2, status_pb2
from google.rpc.error_details_pb2 import ErrorInfo, RetryInfo

from google.cloud.spanner_dbapi import (
    IntegrityError,
    OperationalError,
    ProgrammingError,
)
from google.cloud.spanner_dbapi.batch_dml_executor import (
    BatchDmlExecutor,
    _execute_batch_update,
    run_batch_dml,
)
from google.cloud.spanner_dbapi.parsed_statement import (
    ParsedStatement,
    Statement,
    StatementType,
)


def _pack_detail(message):
    packed = any_pb2.Any()
    packed.Pack(message)
    return packed


class TestBatchDmlExecutor(unittest.TestCase):
    @mock.patch("google.cloud.spanner_dbapi.cursor.Cursor")
    def setUp(self, mock_cursor):
        self._under_test = BatchDmlExecutor(mock_cursor)

    def test_execute_statement_non_dml_statement_type(self):
        parsed_statement = ParsedStatement(StatementType.QUERY, Statement("sql"))

        with self.assertRaises(ProgrammingError):
            self._under_test.execute_statement(parsed_statement)

    def test_execute_statement_insert_statement_type(self):
        statement = Statement("sql")

        self._under_test.execute_statement(
            ParsedStatement(StatementType.INSERT, statement)
        )

        self.assertEqual(self._under_test._statements, [statement])

    def test_execute_statement_update_statement_type(self):
        statement = Statement("sql")

        self._under_test.execute_statement(
            ParsedStatement(StatementType.UPDATE, statement)
        )

        self.assertEqual(self._under_test._statements, [statement])


class TestExecuteBatchUpdate(unittest.TestCase):
    def test_execute_batch_update_returns_row_counts_on_ok(self):
        transaction = mock.Mock()
        transaction.batch_update.return_value = (
            status_pb2.Status(code=code_pb2.OK),
            [1, 2],
        )

        row_counts = _execute_batch_update(
            transaction,
            [("INSERT INTO t (c) VALUES (1)", {}, {})],
            timeout=5.0,
            last_statement=True,
        )

        self.assertEqual(row_counts, [1, 2])
        transaction.batch_update.assert_called_once_with(
            [("INSERT INTO t (c) VALUES (1)", {}, {})],
            last_statement=True,
            timeout=5.0,
        )

    def test_execute_batch_update_raises_raw_aborted_with_retry_info(self):
        retry_info = RetryInfo(retry_delay=Duration(seconds=1))
        status = status_pb2.Status(
            code=code_pb2.ABORTED,
            message="transaction aborted",
            details=[_pack_detail(retry_info)],
        )
        transaction = mock.Mock()
        transaction.batch_update.return_value = (status, [])

        with self.assertRaises(Aborted) as raised:
            _execute_batch_update(transaction, ["INSERT INTO t (c) VALUES (1)"])

        self.assertEqual(raised.exception.details, [retry_info])

    def test_execute_batch_update_maps_status_codes_to_dbapi_errors_with_error_info(
        self,
    ):
        cases = (
            (code_pb2.ALREADY_EXISTS, IntegrityError, AlreadyExists, "DUP_KEY"),
            (
                code_pb2.FAILED_PRECONDITION,
                IntegrityError,
                FailedPrecondition,
                "PRECONDITION_FAILED",
            ),
            (code_pb2.OUT_OF_RANGE, IntegrityError, OutOfRange, "VALUE_OUT_OF_RANGE"),
            (code_pb2.INVALID_ARGUMENT, ProgrammingError, InvalidArgument, "BAD_SQL"),
            (
                code_pb2.INTERNAL,
                OperationalError,
                InternalServerError,
                "INTERNAL_ERROR",
            ),
            (code_pb2.NOT_FOUND, OperationalError, NotFound, "TABLE_NOT_FOUND"),
            (
                code_pb2.PERMISSION_DENIED,
                OperationalError,
                PermissionDenied,
                "ACCESS_DENIED",
            ),
            (code_pb2.UNKNOWN, OperationalError, Unknown, "UNKNOWN_CAUSE"),
            (
                code_pb2.DEADLINE_EXCEEDED,
                OperationalError,
                DeadlineExceeded,
                "TIMEOUT",
            ),
        )
        for grpc_code, expected_dbapi_error, expected_cause, reason in cases:
            with self.subTest(grpc_code=grpc_code):
                error_info = ErrorInfo(
                    reason=reason,
                    domain="spanner.googleapis.com",
                    metadata={"statement_index": "0"},
                )
                status = status_pb2.Status(
                    code=grpc_code,
                    message=f"failed with {reason}",
                    details=[_pack_detail(error_info)],
                )
                transaction = mock.Mock()
                transaction.batch_update.return_value = (status, [])

                with self.assertRaises(expected_dbapi_error) as raised:
                    _execute_batch_update(transaction, ["INSERT INTO t (c) VALUES (1)"])

                error = raised.exception
                self.assertIn(f"failed with {reason}", str(error))
                self.assertEqual(str(error), str(error.__cause__))
                self.assertIsInstance(error.__cause__, expected_cause)
                self.assertEqual(error.reason, reason)
                self.assertEqual(error.domain, "spanner.googleapis.com")
                self.assertEqual(error.metadata, {"statement_index": "0"})
                self.assertEqual(error.details, [error_info])


class TestRunBatchDml(unittest.TestCase):
    def _make_cursor(self, read_only, autocommit=True):
        cursor = mock.Mock()
        cursor.connection.read_only = read_only
        cursor.connection._client_transaction_started = not autocommit
        return cursor

    def test_run_batch_dml_read_only(self):
        for statements in ([Statement("INSERT INTO t (c) VALUES (1)")], []):
            for autocommit in (True, False):
                with self.subTest(statements=statements, autocommit=autocommit):
                    cursor = self._make_cursor(read_only=True, autocommit=autocommit)

                    with self.assertRaisesRegex(ProgrammingError, "read-only mode"):
                        run_batch_dml(cursor, statements)

                    cursor.connection.database.run_in_transaction.assert_not_called()
                    cursor.connection.transaction_checkout.assert_not_called()

    def test_run_batch_dml_empty_statements(self):
        cursor = self._make_cursor(read_only=False)

        result = run_batch_dml(cursor, [])

        self.assertEqual([], list(result))
        cursor.connection.database.run_in_transaction.assert_not_called()
        cursor.connection.transaction_checkout.assert_not_called()

    def test_run_batch_dml_translates_rpc_and_commit_errors(self):
        statements = [Statement("INSERT INTO t (c) VALUES (1)")]
        cases = (
            (AlreadyExists("duplicate key"), IntegrityError),
            (InvalidArgument("bad syntax"), ProgrammingError),
        )
        for api_error, expected_error in cases:
            for autocommit in (True, False):
                with self.subTest(
                    error=type(api_error).__name__, autocommit=autocommit
                ):
                    cursor = self._make_cursor(read_only=False, autocommit=autocommit)
                    if autocommit:
                        cursor.connection.database.run_in_transaction.side_effect = (
                            api_error
                        )
                    else:
                        cursor.connection._transaction_helper.run_with_retry.side_effect = api_error

                    with self.assertRaises(expected_error) as raised:
                        run_batch_dml(cursor, statements)

                    self.assertIs(raised.exception.__cause__, api_error)
                    self.assertEqual(str(raised.exception), str(api_error))

    def test_run_batch_dml_propagates_non_translatable_rpc_error(self):
        statements = [Statement("INSERT INTO t (c) VALUES (1)")]
        for autocommit in (True, False):
            with self.subTest(autocommit=autocommit):
                api_error = PermissionDenied("access denied")
                cursor = self._make_cursor(read_only=False, autocommit=autocommit)
                if autocommit:
                    cursor.connection.database.run_in_transaction.side_effect = (
                        api_error
                    )
                else:
                    cursor.connection._transaction_helper.run_with_retry.side_effect = (
                        api_error
                    )

                with self.assertRaises(PermissionDenied) as raised:
                    run_batch_dml(cursor, statements)

                self.assertIs(raised.exception, api_error)
