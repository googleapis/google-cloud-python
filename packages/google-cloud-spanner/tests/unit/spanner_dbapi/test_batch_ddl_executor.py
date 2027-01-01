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

import unittest
from unittest import mock

from google.api_core.exceptions import (
    AlreadyExists,
    FailedPrecondition,
    InternalServerError,
    InvalidArgument,
    OutOfRange,
    PermissionDenied,
)
from google.rpc.error_details_pb2 import ErrorInfo

from google.cloud.spanner_dbapi._batch_ddl_executor import _BatchDdlExecutor
from google.cloud.spanner_dbapi.exceptions import (
    IntegrityError,
    OperationalError,
    ProgrammingError,
)


class Test_BatchDdlExecutor(unittest.TestCase):
    def _make_connection(self, *, read_only: bool = False, has_database: bool = True):
        connection = mock.Mock()
        connection.read_only = read_only
        connection.database = mock.MagicMock() if has_database else None
        return connection

    def test_execute_statement_splits_strips_trailing_semicolons_and_preserves_hints(
        self,
    ):
        connection = self._make_connection()
        executor = _BatchDdlExecutor(connection)

        executor.execute_statement(
            "CREATE TABLE t1 (id INT64) PRIMARY KEY (id); ; "
            "CREATE VIEW v SQL SECURITY INVOKER AS /*@ force_index=idx */ SELECT id FROM t1; "
            "-- trailing comment"
        )
        executor.execute_statement(
            "-- leading comment\nCREATE INDEX idx_t1 ON t1 (id) /* inline */; "
            "/* trailing block */"
        )
        executor.run_batch_ddl()

        connection.database.update_ddl.assert_called_once_with(
            [
                "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)",
                "CREATE VIEW v SQL SECURITY INVOKER AS /*@ force_index=idx */ SELECT id FROM t1",
                "-- leading comment\nCREATE INDEX idx_t1 ON t1 (id) /* inline */",
            ]
        )
        connection.database.update_ddl.return_value.result.assert_called_once_with()

    def test_execute_statement_rejects_invalid_and_preserves_existing_statements(self):
        connection = self._make_connection()
        executor = _BatchDdlExecutor(connection)
        existing = "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        executor.execute_statement(existing)

        for invalid_sql in (
            123,
            "",
            "   ;  ",
            "-- only a comment",
            "/* only a block comment */",
            "SELECT 1",
            "CREATE TABLE t2 (id INT64) PRIMARY KEY (id); SELECT 1",
            "CREATED TABLE t2 (id INT64) PRIMARY KEY (id)",
            "ALTERNATIVE foo",
            "CREATE_FOO bar",
        ):
            with self.subTest(invalid_sql=invalid_sql):
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Only DDL statements are allowed in batch DDL mode",
                ):
                    executor.execute_statement(invalid_sql)

        executor.run_batch_ddl()
        connection.database.update_ddl.assert_called_once_with([existing])

    def test_execute_statement_accepts_standalone_analyze(self):
        connection = self._make_connection()
        executor = _BatchDdlExecutor(connection)

        executor.execute_statement("ANALYZE;")
        executor.run_batch_ddl()

        connection.database.update_ddl.assert_called_once_with(["ANALYZE"])
        connection.database.update_ddl.return_value.result.assert_called_once_with()

    def test_run_batch_ddl_empty_is_noop(self):
        connection = self._make_connection()
        executor = _BatchDdlExecutor(connection)

        executor.run_batch_ddl()

        connection.database.update_ddl.assert_not_called()

    def test_run_batch_ddl_clears_buffered_statements_after_execution(self):
        connection = self._make_connection()
        executor = _BatchDdlExecutor(connection)
        ddl_statement = "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        executor.execute_statement(ddl_statement)

        executor.run_batch_ddl()
        executor.run_batch_ddl()

        connection.database.update_ddl.assert_called_once_with([ddl_statement])
        connection.database.update_ddl.return_value.result.assert_called_once_with()

    def test_run_batch_ddl_rejects_read_only(self):
        ddl_statement = "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        read_only_connection = self._make_connection(read_only=True)
        executor = _BatchDdlExecutor(read_only_connection)
        executor.execute_statement(ddl_statement)

        with self.assertRaisesRegex(
            ProgrammingError,
            "Cannot execute DDL statements when the connection is in read-only mode",
        ):
            executor.run_batch_ddl()

        read_only_connection.database.update_ddl.assert_not_called()

    def test_run_batch_ddl_rejects_missing_database(self):
        ddl_statement = "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        no_database_connection = self._make_connection(has_database=False)
        executor = _BatchDdlExecutor(no_database_connection)
        executor.execute_statement(ddl_statement)

        with self.assertRaisesRegex(
            ValueError, "Database needs to be passed for this operation"
        ):
            executor.run_batch_ddl()

    def test_run_batch_ddl_translates_api_errors_and_preserves_cause(self):
        ddl_statement = "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        error_info = ErrorInfo(
            reason="ConstraintError",
            domain="spanner.googleapis.com",
            metadata={"constraint": "check_positive"},
        )
        error_cases = [
            (AlreadyExists("Duplicate table"), IntegrityError, "Duplicate table"),
            (
                FailedPrecondition(
                    "Check failed", details=[error_info], error_info=error_info
                ),
                IntegrityError,
                "Check failed.*ConstraintError",
            ),
            (OutOfRange("Size too large"), IntegrityError, "Size too large"),
            (InvalidArgument("Bad DDL syntax"), ProgrammingError, "Bad DDL syntax"),
            (InternalServerError("Backend boom"), OperationalError, "Backend boom"),
        ]
        for api_error, expected_exception, expected_pattern in error_cases:
            with self.subTest(error=type(api_error).__name__):
                connection = self._make_connection()
                connection.database.update_ddl.return_value.result.side_effect = (
                    api_error
                )
                executor = _BatchDdlExecutor(connection)
                executor.execute_statement(ddl_statement)

                with self.assertRaisesRegex(
                    expected_exception, expected_pattern
                ) as raised:
                    executor.run_batch_ddl()

                self.assertIs(raised.exception.__cause__, api_error)
                if api_error.details:
                    self.assertEqual(raised.exception.reason, "ConstraintError")
                    self.assertEqual(raised.exception.domain, "spanner.googleapis.com")
                    self.assertEqual(
                        raised.exception.metadata, {"constraint": "check_positive"}
                    )
                    self.assertEqual(raised.exception.details, [error_info])
                # A second run is a no-op because buffered statements were cleared.
                executor.run_batch_ddl()
                connection.database.update_ddl.assert_called_once()

    def test_run_batch_ddl_propagates_non_translatable_api_errors(self):
        ddl_statement = "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        connection = self._make_connection()
        connection.database.update_ddl.side_effect = PermissionDenied("Access denied")
        executor = _BatchDdlExecutor(connection)
        executor.execute_statement(ddl_statement)

        with self.assertRaisesRegex(PermissionDenied, "Access denied"):
            executor.run_batch_ddl()

        # Buffered statements are cleared even on failure.
        connection.database.update_ddl.side_effect = None
        executor.run_batch_ddl()
        connection.database.update_ddl.assert_called_once()
