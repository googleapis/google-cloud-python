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

from contextlib import contextmanager

from google.api_core.exceptions import (
    FailedPrecondition,
    InvalidArgument,
    PermissionDenied,
)
from google.rpc import code_pb2, status_pb2

from google.cloud.spanner_dbapi.connection import Connection
from google.cloud.spanner_dbapi.exceptions import (
    IntegrityError,
    ProgrammingError,
)
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    RollbackRequest,
)
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    _make_status,
    aborted_status,
    add_error,
    add_select1_result,
    add_update_count,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


class TestDbapiDdl(MockServerTestBase):
    def test_ddl_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        ddl_statement = (
            "CREATE TABLE Singers ("
            "SingerId INT64 NOT NULL, "
            "Name STRING(1024)"
            ") PRIMARY KEY (SingerId)"
        )

        try:
            with connection.cursor() as cursor:
                cursor.execute(ddl_statement)

            self.assertEqual(1, len(self.database_admin_service.requests))
            request = self.database_admin_service.requests[0]
            self.assertEqual(self.database.name, request.database)
            self.assertEqual([ddl_statement], request.statements)
        finally:
            connection.close()

    def test_ddl_buffered_until_commit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        ddl_statement = (
            "CREATE TABLE Singers ("
            "SingerId INT64 NOT NULL, "
            "Name STRING(1024)"
            ") PRIMARY KEY (SingerId)"
        )

        try:
            with connection.cursor() as cursor:
                cursor.execute(ddl_statement)

            self.assertEqual(0, len(self.database_admin_service.requests))
            connection.commit()

            self.assertEqual(1, len(self.database_admin_service.requests))
            request = self.database_admin_service.requests[0]
            self.assertEqual(self.database.name, request.database)
            self.assertEqual([ddl_statement], request.statements)
        finally:
            connection.close()

    def test_ddl_multiple_statements_buffered_until_commit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        statement1 = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        statement2 = "CREATE TABLE Table2 (Id INT64) PRIMARY KEY (Id)"

        try:
            with connection.cursor() as cursor:
                cursor.execute(statement1)
                cursor.execute(statement2)

            self.assertEqual(0, len(self.database_admin_service.requests))
            connection.commit()

            self.assertEqual(1, len(self.database_admin_service.requests))
            request = self.database_admin_service.requests[0]
            self.assertEqual(self.database.name, request.database)
            self.assertEqual([statement1, statement2], request.statements)
        finally:
            connection.close()

    def test_ddl_semicolon_separated_statements_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        statement1 = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        statement2 = "CREATE TABLE Table2 (Id INT64) PRIMARY KEY (Id)"

        try:
            with connection.cursor() as cursor:
                cursor.execute(f"{statement1}; {statement2}")

            self.assertEqual(1, len(self.database_admin_service.requests))
            request = self.database_admin_service.requests[0]
            self.assertEqual(self.database.name, request.database)
            self.assertEqual([statement1, statement2], request.statements)
        finally:
            connection.close()

    def test_ddl_flushed_before_subsequent_execute(self):
        dml_statement = "INSERT INTO Singers (SingerId, Name) VALUES (1, 'first-name')"
        add_update_count(dml_statement, 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        ddl_statement = (
            "CREATE TABLE Singers ("
            "SingerId INT64 NOT NULL, "
            "Name STRING(1024)"
            ") PRIMARY KEY (SingerId)"
        )

        try:
            with connection.cursor() as cursor:
                cursor.execute(ddl_statement)
                self.assertEqual(0, len(self.database_admin_service.requests))

                cursor.execute(dml_statement)
                self.assertEqual(1, len(self.database_admin_service.requests))
                request = self.database_admin_service.requests[0]
                self.assertEqual(self.database.name, request.database)
                self.assertEqual([ddl_statement], request.statements)
                self.assertEqual(1, cursor.rowcount)

            execute_requests = [
                req
                for req in self.spanner_service.requests
                if isinstance(req, ExecuteSqlRequest)
            ]
            self.assertEqual(1, len(execute_requests))
            self.assertEqual(dml_statement, execute_requests[0].sql)

            connection.commit()
            self.assertEqual(1, len(self.database_admin_service.requests))
        finally:
            connection.close()

    def test_ddl_flushed_before_subsequent_executemany(self):
        dml_statement = "INSERT INTO Singers (SingerId, Name) VALUES (1, 'first-name')"
        add_update_count(dml_statement, 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        ddl_statement = (
            "CREATE TABLE Singers ("
            "SingerId INT64 NOT NULL, "
            "Name STRING(1024)"
            ") PRIMARY KEY (SingerId)"
        )

        try:
            with connection.cursor() as cursor:
                cursor.execute(ddl_statement)
                self.assertEqual(0, len(self.database_admin_service.requests))

                cursor.executemany(dml_statement, [()])
                self.assertEqual(1, len(self.database_admin_service.requests))
                request = self.database_admin_service.requests[0]
                self.assertEqual(self.database.name, request.database)
                self.assertEqual([ddl_statement], request.statements)
                self.assertEqual(1, cursor.rowcount)

            batch_requests = [
                req
                for req in self.spanner_service.requests
                if isinstance(req, ExecuteBatchDmlRequest)
            ]
            self.assertEqual(1, len(batch_requests))
            self.assertEqual(dml_statement, batch_requests[0].statements[0].sql)

            connection.commit()
            self.assertEqual(1, len(self.database_admin_service.requests))
        finally:
            connection.close()

    def test_ddl_flushed_before_subsequent_query(self):
        add_select1_result()

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        ddl_statement = (
            "CREATE TABLE Singers ("
            "SingerId INT64 NOT NULL, "
            "Name STRING(1024)"
            ") PRIMARY KEY (SingerId)"
        )

        try:
            with connection.cursor() as cursor:
                cursor.execute(ddl_statement)
                self.assertEqual(0, len(self.database_admin_service.requests))

                cursor.execute("SELECT 1")
                self.assertEqual(1, len(self.database_admin_service.requests))
                request = self.database_admin_service.requests[0]
                self.assertEqual(self.database.name, request.database)
                self.assertEqual([ddl_statement], request.statements)

            connection.commit()
            self.assertEqual(1, len(self.database_admin_service.requests))
        finally:
            connection.close()

    def test_ddl_uncommitted_on_close(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        ddl_statement = (
            "CREATE TABLE Singers ("
            "SingerId INT64 NOT NULL, "
            "Name STRING(1024)"
            ") PRIMARY KEY (SingerId)"
        )

        with connection.cursor() as cursor:
            cursor.execute(ddl_statement)

        connection.close()
        self.assertEqual(0, len(self.database_admin_service.requests))

    def test_ddl_executemany_rejected_client_side(self):
        connection = Connection(self.instance, self.database)
        ddl_statement = "CREATE TABLE Singers (SingerId INT64) PRIMARY KEY (SingerId)"

        try:
            for autocommit in (False, True):
                connection.autocommit = autocommit
                with connection.cursor() as cursor:
                    with self.assertRaises(ProgrammingError):
                        cursor.executemany(ddl_statement, [])

                self.assertEqual(0, len(self.database_admin_service.requests))
        finally:
            connection.close()

    @contextmanager
    def _open_connection(self, *, autocommit: bool = True):
        connection = Connection(self.instance, self.database)
        connection.autocommit = autocommit
        try:
            yield connection
        finally:
            connection.close()

    def _assert_batch_ddl_sql(self, *, autocommit: bool) -> None:
        statement1 = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        statement2 = "CREATE TABLE Table2 (Id INT64) PRIMARY KEY (Id)"

        with self._open_connection(autocommit=autocommit) as connection:
            self.assertFalse(connection.is_ddl_batch_active)
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DDL")
                self.assertTrue(connection.is_ddl_batch_active)
                self.assertEqual(connection.autocommit, autocommit)

                cursor.execute(statement1)
                cursor.execute(statement2)
                self.assertEqual(0, len(self.database_admin_service.requests))

                cursor.execute("RUN BATCH")
                self.assertFalse(connection.is_ddl_batch_active)
                self.assertEqual(connection.autocommit, autocommit)
                self.assertIsNone(cursor.rowcount)

        self.assertEqual(1, len(self.database_admin_service.requests))
        request = self.database_admin_service.requests[0]
        self.assertEqual(self.database.name, request.database)
        self.assertEqual([statement1, statement2], list(request.statements))
        self.assertFalse(
            any(
                isinstance(
                    request,
                    (BeginTransactionRequest, CommitRequest, RollbackRequest),
                )
                for request in self.spanner_service.requests
            )
        )

    def test_batch_ddl_sql_autocommit(self):
        self._assert_batch_ddl_sql(autocommit=True)

    def test_batch_ddl_sql_non_autocommit(self):
        self._assert_batch_ddl_sql(autocommit=False)

    def test_batch_ddl_programmatic_api_across_cursors(self):
        statement1 = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        statement2 = "CREATE INDEX Table1Idx ON Table1 (Id)"

        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            connection.start_batch_ddl()
            self.assertTrue(connection.is_ddl_batch_active)

            with connection.cursor() as first_cursor:
                first_cursor.execute(statement1)
            with connection.cursor() as second_cursor:
                second_cursor.execute(statement2)

            self.assertEqual(0, len(self.database_admin_service.requests))
            result = connection.run_batch()
            self.assertIsNone(result)
            self.assertFalse(connection.is_ddl_batch_active)

            self.assertEqual(1, len(self.database_admin_service.requests))
            self.assertEqual(
                [statement1, statement2],
                list(self.database_admin_service.requests[0].statements),
            )
        finally:
            connection.close()

    def test_batch_ddl_semicolon_separated_and_preserves_hints(self):
        statement1 = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        statement2 = (
            "CREATE VIEW Table1View SQL SECURITY INVOKER AS "
            "/*@ force_index=Table1Idx */ SELECT Id FROM Table1"
        )
        statement3 = "CREATE INDEX Table1Idx ON Table1 (Id)"

        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("  start   batch   ddl  ")
                cursor.execute(f"{statement1}; {statement2};")
                cursor.execute(f"{statement3}; -- trailing comment")
                cursor.execute("run batch")

            self.assertFalse(connection.is_ddl_batch_active)
            self.assertEqual(1, len(self.database_admin_service.requests))
            self.assertEqual(
                [statement1, statement2, statement3],
                list(self.database_admin_service.requests[0].statements),
            )
        finally:
            connection.close()

    def test_batch_ddl_empty_batch_sends_no_rpc(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DDL")
                self.assertTrue(connection.is_ddl_batch_active)
                cursor.execute("RUN BATCH")
                self.assertFalse(connection.is_ddl_batch_active)

            connection.start_batch_ddl()
            self.assertTrue(connection.is_ddl_batch_active)
            self.assertIsNone(connection.run_batch())
            self.assertFalse(connection.is_ddl_batch_active)

            self.assertEqual(0, len(self.database_admin_service.requests))
        finally:
            connection.close()

    def test_batch_ddl_abort_discards_statements_and_allows_subsequent_batch(self):
        aborted_statement = "CREATE TABLE AbortedTable (Id INT64) PRIMARY KEY (Id)"
        committed_statement = "CREATE TABLE KeptTable (Id INT64) PRIMARY KEY (Id)"

        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DDL")
                cursor.execute(aborted_statement)
                cursor.execute("ABORT BATCH")
                self.assertFalse(connection.is_ddl_batch_active)
                self.assertEqual(0, len(self.database_admin_service.requests))

                cursor.execute("START BATCH DDL")
                cursor.execute(committed_statement)
                cursor.execute("RUN BATCH")

            self.assertFalse(connection.is_ddl_batch_active)
            self.assertEqual(1, len(self.database_admin_service.requests))
            self.assertEqual(
                [committed_statement],
                list(self.database_admin_service.requests[0].statements),
            )
        finally:
            connection.close()

    def test_batch_ddl_close_discards_buffered_statements(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("START BATCH DDL")
            cursor.execute("CREATE TABLE Discarded (Id INT64) PRIMARY KEY (Id)")
            self.assertTrue(connection.is_ddl_batch_active)

        connection.close()
        self.assertFalse(connection.is_ddl_batch_active)
        self.assertEqual(0, len(self.database_admin_service.requests))

    def test_batch_ddl_rejects_disallowed_operations_and_preserves_batch(self):
        add_select1_result()
        ddl_statement = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"

        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DDL")
                cursor.execute(ddl_statement)

                disallowed_statements = [
                    ("SELECT 1", "Only DDL statements are allowed in batch DDL mode"),
                    (
                        "INSERT INTO Table1 (Id) VALUES (1)",
                        "Only DDL statements are allowed in batch DDL mode",
                    ),
                    (
                        "UPDATE Table1 SET Id = 2 WHERE Id = 1",
                        "Only DDL statements are allowed in batch DDL mode",
                    ),
                    (
                        "CREATE TABLE Table2 (Id INT64) PRIMARY KEY (Id); SELECT 1",
                        "Only DDL statements are allowed in batch DDL mode",
                    ),
                    (
                        "START BATCH DDL",
                        "Cannot start a DDL batch when a batch is already active",
                    ),
                    (
                        "START BATCH DML",
                        "Cannot start a DML batch when a batch is already active",
                    ),
                    (
                        "BEGIN",
                        "Beginning a new transaction is not allowed while a DDL batch is active",
                    ),
                    ("COMMIT", "Commit is not allowed while a DDL batch is active"),
                    ("ROLLBACK", "Rollback is not allowed while a DDL batch is active"),
                    (
                        "PARTITION SELECT 1",
                        "Partitioned query is not allowed while a DDL batch is active",
                    ),
                    (
                        "RUN PARTITIONED QUERY SELECT 1",
                        "Partitioned query is not allowed while a DDL batch is active",
                    ),
                    (
                        "RUN PARTITION some-partition-id",
                        "Running a partition is not allowed while a DDL batch is active",
                    ),
                    (
                        "SET AUTOCOMMIT_DML_MODE = PARTITIONED_NON_ATOMIC",
                        "Cannot set autocommit DML mode while in a batch",
                    ),
                ]
                for statement, expected_message in disallowed_statements:
                    with self.subTest(statement=statement):
                        with self.assertRaisesRegex(ProgrammingError, expected_message):
                            cursor.execute(statement)

                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Only DDL statements are allowed in batch DDL mode",
                ):
                    cursor.executemany("INSERT INTO Table1 (Id) VALUES (%s)", [(1,)])

                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Executing queries is not allowed while a DDL batch is active",
                ):
                    cursor.run_sql_in_snapshot("SELECT 1")

                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Setting autocommit is not allowed while a DDL batch is active",
                ):
                    connection.autocommit = False

                self.assertTrue(connection.is_ddl_batch_active)
                self.assertEqual(0, len(self.database_admin_service.requests))

                cursor.execute("RUN BATCH")

            self.assertFalse(connection.is_ddl_batch_active)
            self.assertEqual(1, len(self.database_admin_service.requests))
            self.assertEqual(
                [ddl_statement],
                list(self.database_admin_service.requests[0].statements),
            )
        finally:
            connection.close()

    def _assert_batch_ddl_server_error(
        self,
        connection: Connection,
        *,
        use_sql_run: bool,
        error_layer: str,
        grpc_code: int,
        error_message: str,
        expected_exception,
        expected_cause,
    ) -> None:
        ddl_statement = "CREATE TABLE BadTable (Id INT64) PRIMARY KEY (Id)"
        self.database_admin_service.clear_requests()
        if error_layer == "lro":
            self.database_admin_service.add_operation_error(
                status_pb2.Status(code=grpc_code, message=error_message)
            )
        else:
            self.database_admin_service.add_error(
                _make_status(grpc_code, error_message)
            )

        with connection.cursor() as cursor:
            cursor.execute("START BATCH DDL")
            cursor.execute(ddl_statement)
            with self.assertRaisesRegex(expected_exception, error_message) as raised:
                if use_sql_run:
                    cursor.execute("RUN BATCH")
                else:
                    connection.run_batch()

        if expected_cause is not None:
            self.assertIsInstance(raised.exception.__cause__, expected_cause)
        self.assertFalse(connection.is_ddl_batch_active)
        self.assertTrue(connection.autocommit)

    def test_batch_ddl_server_error_translation_and_cleanup(self):
        recovery_statement = "CREATE TABLE GoodTable (Id INT64) PRIMARY KEY (Id)"
        # Exercise a translatable RPC error, a translatable LRO operation error,
        # and a non-translatable RPC error end-to-end.
        cases = [
            (
                "rpc",
                code_pb2.INVALID_ARGUMENT,
                "Invalid DDL syntax",
                ProgrammingError,
                InvalidArgument,
            ),
            (
                "lro",
                code_pb2.FAILED_PRECONDITION,
                "Duplicate column name",
                IntegrityError,
                FailedPrecondition,
            ),
            (
                "rpc",
                code_pb2.PERMISSION_DENIED,
                "Missing updateDdl permission",
                PermissionDenied,
                None,
            ),
        ]

        with self._open_connection(autocommit=True) as connection:
            for use_sql_run in (True, False):
                for (
                    error_layer,
                    grpc_code,
                    error_message,
                    expected_exception,
                    expected_cause,
                ) in cases:
                    with self.subTest(
                        use_sql_run=use_sql_run,
                        error_layer=error_layer,
                        expected_exception=expected_exception.__name__,
                    ):
                        self._assert_batch_ddl_server_error(
                            connection,
                            use_sql_run=use_sql_run,
                            error_layer=error_layer,
                            grpc_code=grpc_code,
                            error_message=error_message,
                            expected_exception=expected_exception,
                            expected_cause=expected_cause,
                        )

            # Verify a subsequent DDL batch runs cleanly with no leftover statements.
            self.database_admin_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DDL")
                cursor.execute(recovery_statement)
                cursor.execute("RUN BATCH")

            self.assertEqual(1, len(self.database_admin_service.requests))
            self.assertEqual(
                [recovery_statement],
                list(self.database_admin_service.requests[0].statements),
            )

    def test_batch_ddl_interleaved_with_transactions_and_aborted_retry(self):
        ddl_statement = "CREATE TABLE Singers (SingerId INT64) PRIMARY KEY (SingerId)"
        second_ddl = "CREATE INDEX SingersIdx ON Singers (SingerId)"
        insert_sql = "INSERT INTO Singers (SingerId) VALUES (1)"
        add_update_count(insert_sql, 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DDL")
                cursor.execute(ddl_statement)
                # Verify a rejected statement during DDL batch is not recorded
                # for subsequent read-write transaction retries.
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Only DDL statements are allowed in batch DDL mode",
                ):
                    cursor.execute(insert_sql)
                cursor.execute("RUN BATCH")

                # Now run a read-write transaction whose Commit aborts once.
                cursor.execute(insert_sql)
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Cannot start a DDL batch while a transaction is active",
                ):
                    cursor.execute("START BATCH DDL")

                add_error(SpannerServicer.Commit.__name__, aborted_status())
                connection.commit()

                # After commit, a new DDL batch is allowed.
                cursor.execute("START BATCH DDL")
                cursor.execute(second_ddl)
                cursor.execute("RUN BATCH")

            # DDL batch must never be replayed during the read-write retry.
            self.assertEqual(2, len(self.database_admin_service.requests))
            self.assertEqual(
                [ddl_statement],
                list(self.database_admin_service.requests[0].statements),
            )
            self.assertEqual(
                [second_ddl],
                list(self.database_admin_service.requests[1].statements),
            )
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(2, len(commit_requests))
        finally:
            connection.close()

    def test_failed_start_batch_ddl_not_replayed_on_subsequent_aborted_retry(self):
        insert_sql = "INSERT INTO Singers (SingerId) VALUES (1)"
        add_update_count(insert_sql, 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            connection.read_only = True
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Cannot start a DDL batch when the connection is in read-only mode",
                ):
                    cursor.execute("START BATCH DDL")

                connection.read_only = False
                cursor.execute(insert_sql)
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                connection.commit()

            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(2, len(commit_requests))
            self.assertFalse(connection.is_ddl_batch_active)
        finally:
            connection.close()

    def test_fetch_during_ddl_batch_does_not_leak_into_retry_helper(self):
        ddl_statement = "CREATE TABLE Singers (SingerId INT64) PRIMARY KEY (SingerId)"
        insert_sql = "INSERT INTO Singers (SingerId) VALUES (1)"
        add_update_count(insert_sql, 1)

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                # Record a pre-transaction parse error on this cursor so it is
                # registered in TransactionRetryHelper before the DDL batch.
                with self.assertRaisesRegex(ProgrammingError, "Invalid Statement"):
                    cursor.execute("")

                cursor.execute("START BATCH DDL")
                cursor.execute(ddl_statement)
                cursor.execute("SHOW VARIABLE DATA_BOOST_ENABLED")
                self.assertEqual(cursor.fetchone(), (False,))
                cursor.execute("RUN BATCH")

                cursor.execute(insert_sql)
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                connection.commit()

            self.assertEqual(1, len(self.database_admin_service.requests))
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(2, len(commit_requests))
            self.assertFalse(connection.is_ddl_batch_active)
        finally:
            connection.close()

    def test_batch_ddl_rejected_after_explicit_begin_until_commit_or_rollback(self):
        ddl_statement = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        for end_statement in ("COMMIT", "ROLLBACK"):
            with self.subTest(end_statement=end_statement):
                self.database_admin_service.clear_requests()
                with (
                    self._open_connection(autocommit=True) as connection,
                    connection.cursor() as cursor,
                ):
                    cursor.execute("BEGIN")
                    with self.assertRaisesRegex(
                        ProgrammingError,
                        "Cannot start a DDL batch when a transaction has begun",
                    ):
                        cursor.execute("START BATCH DDL")
                    cursor.execute(end_statement)

                    cursor.execute("START BATCH DDL")
                    cursor.execute(ddl_statement)
                    cursor.execute("RUN BATCH")

                self.assertEqual(1, len(self.database_admin_service.requests))
                self.assertEqual(
                    [ddl_statement],
                    list(self.database_admin_service.requests[0].statements),
                )

    def test_batch_ddl_read_only_rejected_at_start_and_mid_batch(self):
        ddl_statement = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            connection.read_only = True
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Cannot start a DDL batch when the connection is in read-only mode",
                ):
                    cursor.execute("START BATCH DDL")
            self.assertFalse(connection.is_ddl_batch_active)

            connection.read_only = False
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DDL")
                cursor.execute(ddl_statement)
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Setting read_only is not allowed while a DDL batch is active",
                ):
                    connection.read_only = True
                self.assertFalse(connection.read_only)
                self.assertTrue(connection.is_ddl_batch_active)
                cursor.execute("RUN BATCH")

            self.assertFalse(connection.is_ddl_batch_active)
            self.assertEqual(1, len(self.database_admin_service.requests))
            self.assertEqual(
                [ddl_statement],
                list(self.database_admin_service.requests[0].statements),
            )
        finally:
            connection.close()

    def test_batch_ddl_context_manager_exception_aborts_without_warning(self):
        ddl_statement = "CREATE TABLE Table1 (Id INT64) PRIMARY KEY (Id)"
        connection = Connection(self.instance, self.database)
        connection.autocommit = True

        with self.assertNoLogs(
            "google.cloud.spanner_dbapi.connection", level="WARNING"
        ):
            with self.assertRaisesRegex(RuntimeError, "abort context"):
                with connection:
                    with connection.cursor() as cursor:
                        cursor.execute("START BATCH DDL")
                        cursor.execute(ddl_statement)
                    raise RuntimeError("abort context")

        self.assertTrue(connection.is_closed)
        self.assertFalse(connection.is_ddl_batch_active)
        self.assertEqual(0, len(self.database_admin_service.requests))

    def test_batch_ddl_flushes_prior_non_autocommit_ddl_independently(self):
        legacy_ddl = "CREATE TABLE LegacyTable (Id INT64) PRIMARY KEY (Id)"
        batch_ddl = "CREATE TABLE BatchTable (Id INT64) PRIMARY KEY (Id)"

        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.execute(legacy_ddl)
                self.assertEqual(0, len(self.database_admin_service.requests))

                cursor.execute("START BATCH DDL")
                self.assertEqual(1, len(self.database_admin_service.requests))
                self.assertEqual(
                    [legacy_ddl],
                    list(self.database_admin_service.requests[0].statements),
                )

                cursor.execute(batch_ddl)
                cursor.execute("ABORT BATCH")

            self.assertFalse(connection.is_ddl_batch_active)
            self.assertEqual(1, len(self.database_admin_service.requests))
        finally:
            connection.close()

    def test_start_batch_ddl_does_not_activate_batch_when_prior_ddl_flush_fails(self):
        invalid_ddl = "CREATE TABLE BadTable (Id BADTYPE) PRIMARY KEY (Id)"
        self.database_admin_service.add_error(
            _make_status(code_pb2.INVALID_ARGUMENT, "Bad prior DDL")
        )

        with self._open_connection(autocommit=False) as connection:
            with connection.cursor() as cursor:
                cursor.execute(invalid_ddl)

            with self.assertRaisesRegex(InvalidArgument, "Bad prior DDL"):
                connection.start_batch_ddl()

            self.assertFalse(connection.is_ddl_batch_active)
            self.assertIsNone(connection._batch_ddl_executor)
            self.assertEqual([], connection._ddl_statements)

        self.assertEqual(1, len(self.database_admin_service.requests))
        self.assertEqual(
            [invalid_ddl],
            list(self.database_admin_service.requests[0].statements),
        )
