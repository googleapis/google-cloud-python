# Copyright 2025 Google LLC All rights reserved.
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

import warnings
from typing import Any, Optional
from unittest import mock

from google.api_core.exceptions import InternalServerError

from google.cloud.spanner_dbapi import Connection
from google.cloud.spanner_dbapi.exceptions import OperationalError, RetryAborted
from google.cloud.spanner_dbapi.transaction_helper import RETRY_ABORTED_ERROR
from google.cloud.spanner_v1 import (
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    FixedSizePool,
    RollbackRequest,
    TransactionOptions,
    TypeCode,
)
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_single_result,
    add_update_count,
    internal_server_error_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


def _which_oneof(message: Any, oneof_group: str) -> Optional[str]:
    return type(message).pb(message).WhichOneof(oneof_group)


class TestDbapiAutoCommit(MockServerTestBase):
    def setUp(self):
        super().setUp()
        add_single_result(
            "select name from singers", "name", TypeCode.STRING, [("Some Singer",)]
        )
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 1)
        add_update_count("insert into singers (id, name) values (2, 'Other Singer')", 1)

    def tearDown(self):
        self.spanner_service.mock_spanner._errors_list = {}
        super().tearDown()

    def test_select_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("select name from singers")
            result_list = cursor.fetchall()
            for _ in result_list:
                pass
        requests = list(
            filter(
                lambda msg: isinstance(msg, ExecuteSqlRequest),
                self.spanner_service.requests,
            )
        )
        self.assertEqual(1, len(requests))
        self.assertFalse(requests[0].last_statement, requests[0])
        self.assertIsNotNone(requests[0].transaction, requests[0])
        self.assertIsNotNone(requests[0].transaction.single_use, requests[0])
        self.assertTrue(requests[0].transaction.single_use.read_only, requests[0])

    def test_dml_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
            self.assertEqual(1, cursor.rowcount)
        requests = list(
            filter(
                lambda msg: isinstance(msg, ExecuteSqlRequest),
                self.spanner_service.requests,
            )
        )
        self.assertEqual(1, len(requests))
        self.assertTrue(requests[0].last_statement, requests[0])
        commit_requests = list(
            filter(
                lambda msg: isinstance(msg, CommitRequest),
                self.spanner_service.requests,
            )
        )
        self.assertEqual(1, len(commit_requests))

    def test_executemany_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.executemany(
                "insert into singers (id, name) values (1, 'Some Singer')", [(), ()]
            )
            self.assertEqual(2, cursor.rowcount)
        requests = list(
            filter(
                lambda msg: isinstance(msg, ExecuteBatchDmlRequest),
                self.spanner_service.requests,
            )
        )
        self.assertEqual(1, len(requests))
        self.assertTrue(requests[0].last_statements, requests[0])
        commit_requests = list(
            filter(
                lambda msg: isinstance(msg, CommitRequest),
                self.spanner_service.requests,
            )
        )
        self.assertEqual(1, len(commit_requests))

    def test_batch_dml_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("start batch dml")
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
            cursor.execute("run batch")
            self.assertEqual(2, cursor.rowcount)
        requests = list(
            filter(
                lambda msg: isinstance(msg, ExecuteBatchDmlRequest),
                self.spanner_service.requests,
            )
        )
        self.assertEqual(1, len(requests))
        self.assertTrue(requests[0].last_statements, requests[0])
        commit_requests = list(
            filter(
                lambda msg: isinstance(msg, CommitRequest),
                self.spanner_service.requests,
            )
        )
        self.assertEqual(1, len(commit_requests))

    def _assert_autocommit_begin_commit_aborted_retries_atomically(
        self, use_sql_begin: bool
    ):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                if use_sql_begin:
                    cursor.execute("begin isolation level repeatable read")
                else:
                    connection.begin(
                        isolation_level=TransactionOptions.IsolationLevel.REPEATABLE_READ
                    )
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")
                connection.commit()

            self.assertEqual(caught_warnings, [])
            self.assertFalse(connection._transaction_begin_marked)

            execute_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests), 4)
            self.assertTrue(
                all(not request.last_statement for request in execute_requests)
            )
            self.assertEqual(
                execute_requests[0].transaction.begin.isolation_level,
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            )
            self.assertEqual(
                execute_requests[2].transaction.begin.isolation_level,
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            )

            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 2)
        finally:
            connection.close()

    def test_autocommit_begin_commit_aborted_retries_atomically(self):
        self._assert_autocommit_begin_commit_aborted_retries_atomically(
            use_sql_begin=False
        )

    def test_autocommit_begin_dml_aborted_preserves_rollback(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__, aborted_status()
                )
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )

            self.assertTrue(connection._transaction_begin_marked)
            self.assertTrue(connection._client_transaction_started)

            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")
                connection.rollback()

            self.assertEqual(caught_warnings, [])
            self.assertFalse(connection._transaction_begin_marked)

            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(commit_requests, [])

            rollback_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, RollbackRequest)
            ]
            self.assertEqual(len(rollback_requests), 1)
        finally:
            connection.close()

    def test_autocommit_sql_begin_commit_aborted_retries_atomically(self):
        self._assert_autocommit_begin_commit_aborted_retries_atomically(
            use_sql_begin=True
        )

    def test_autocommit_begin_first_statement_aborted_retries_atomically(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            add_error(SpannerServicer.ExecuteStreamingSql.__name__, aborted_status())
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")
                connection.commit()

            self.assertEqual(caught_warnings, [])
            self.assertFalse(connection._transaction_begin_marked)

            execute_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests), 2)
            self.assertTrue(
                all(not request.last_statement for request in execute_requests)
            )
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 1)
        finally:
            connection.close()

    def test_autocommit_begin_select_and_dml_aborted_retries_in_rw_transaction(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute("select name from singers")
                rows = cursor.fetchall()
                self.assertEqual(rows, [("Some Singer",)])

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")
                connection.commit()

            self.assertEqual(caught_warnings, [])
            self.assertFalse(connection._transaction_begin_marked)

            execute_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests), 4)
            select_requests = [
                request
                for request in execute_requests
                if request.sql == "select name from singers"
            ]
            self.assertEqual(len(select_requests), 2)
            # Both the initial query and the retry replay must run inside the RW transaction.
            self.assertTrue(
                all("id" in request.transaction for request in select_requests)
            )
            self.assertTrue(
                all(not request.last_statement for request in execute_requests)
            )
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 2)
        finally:
            connection.close()

    def test_autocommit_begin_executemany_aborted_retries_atomically(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            add_error(SpannerServicer.ExecuteBatchDml.__name__, aborted_status())
            with connection.cursor() as cursor:
                cursor.executemany(
                    "insert into singers (id, name) values (1, 'Some Singer')", [(), ()]
                )
                self.assertEqual(cursor.rowcount, 2)

            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")
                connection.commit()

            self.assertEqual(caught_warnings, [])
            batch_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteBatchDmlRequest)
            ]
            self.assertEqual(len(batch_requests), 2)
            self.assertTrue(
                all(not request.last_statements for request in batch_requests)
            )
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 1)
        finally:
            connection.close()

    def test_autocommit_begin_batch_dml_and_abort_batch_retry_atomically(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute("start batch dml")
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute("abort batch")
                cursor.execute("start batch dml")
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )
                cursor.execute("run batch")
                self.assertEqual(cursor.rowcount, 2)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            connection.commit()

            batch_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteBatchDmlRequest)
            ]
            self.assertEqual(len(batch_requests), 2)
            self.assertTrue(
                all(not request.last_statements for request in batch_requests)
            )
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 2)
        finally:
            connection.close()

    def test_autocommit_begin_commit_retry_mismatch_raises_without_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute("select name from singers")
                self.assertEqual(cursor.fetchall(), [("Some Singer",)])

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            # Change query result on replay so retry detects concurrent modification.
            add_single_result(
                "select name from singers", "name", TypeCode.STRING, [("Changed",)]
            )

            with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                connection.commit()

            self.assertFalse(connection._transaction_begin_marked)
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            # Only the aborted Commit was attempted; the mismatching replay did not autocommit.
            self.assertEqual(len(commit_requests), 1)
        finally:
            connection.close()

    def test_autocommit_begin_post_commit_reverts_to_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                connection.commit()

                self.assertFalse(connection._transaction_begin_marked)
                # Subsequent statement after commit must run in autocommit mode again.
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )

                # And a new explicit begin() must succeed.
                connection.begin()
                self.assertTrue(connection._transaction_begin_marked)
                connection.rollback()

            execute_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(len(execute_requests), 3)
            self.assertFalse(execute_requests[0].last_statement)
            self.assertFalse(execute_requests[1].last_statement)
            self.assertTrue(execute_requests[2].last_statement)
        finally:
            connection.close()

    def test_autocommit_false_sql_commit_and_rollback_across_transactions(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute("commit")

                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute("rollback")

                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                add_error(
                    SpannerServicer.Commit.__name__,
                    internal_server_error_status("commit failed"),
                )
                with self.assertRaises(OperationalError) as exc_context:
                    cursor.execute("commit")
                self.assertIn("commit failed", str(exc_context.exception.__cause__))

                # Next transaction must not replay any of the prior COMMIT/ROLLBACK statements.
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                connection.commit()

            execute_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            # 3 inserts in prior txns + 1 insert in final txn + 1 replayed insert on abort = 5.
            self.assertEqual(len(execute_requests), 5)
        finally:
            connection.close()

    def test_autocommit_begin_client_side_show_and_set_retry_atomically(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute("set data_boost_enabled = true")
                cursor.execute("show variable data_boost_enabled")
                self.assertEqual(cursor.fetchall(), [(True,)])
                # Flip back to false before aborting so replay MUST re-run the first
                # SET to satisfy the [(True,)] checksum above.
                cursor.execute("set data_boost_enabled = false")
                cursor.execute("show variable data_boost_enabled")
                self.assertEqual(cursor.fetchall(), [(False,)])
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            connection.commit()

            self.assertFalse(connection.data_boost_enabled)
            self.assertFalse(connection._transaction_begin_marked)
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 2)
        finally:
            connection.close()

    def test_autocommit_sql_begin_sql_commit_and_rollback_aborted_atomically(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("begin")
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                # Two consecutive Commit aborts verify multi-attempt retry preservation.
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                with warnings.catch_warnings(record=True) as caught_warnings:
                    warnings.simplefilter("always")
                    cursor.execute("commit")
                self.assertEqual(caught_warnings, [])
                self.assertFalse(connection._transaction_begin_marked)

                # Subsequent DML runs in autocommit mode again.
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )

                # A second SQL BEGIN + DML abort + SQL ROLLBACK must roll back atomically
                # without replaying the earlier COMMIT.
                cursor.execute("begin")
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__, aborted_status()
                )
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )
                cursor.execute("rollback")
                self.assertFalse(connection._transaction_begin_marked)

            execute_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            # 3 attempts for first txn + 1 autocommit + 4 for second txn (2 initial, 2 retry) = 8.
            self.assertEqual(len(execute_requests), 8)
            self.assertTrue(execute_requests[3].last_statement)
            self.assertFalse(execute_requests[4].last_statement)

            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            # 3 commits for first txn (2 aborted + 1 ok) + 1 autocommit = 4; 0 for rolled-back txn.
            self.assertEqual(len(commit_requests), 4)
            rollback_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, RollbackRequest)
            ]
            self.assertEqual(len(rollback_requests), 1)
        finally:
            connection.close()

    def test_autocommit_begin_run_batch_aborted_directly_retries_atomically(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute("start batch dml")
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )
                add_error(SpannerServicer.ExecuteBatchDml.__name__, aborted_status())
                cursor.execute("run batch")
                self.assertEqual(cursor.rowcount, 2)

            self.assertTrue(connection._transaction_begin_marked)
            connection.commit()
            self.assertFalse(connection._transaction_begin_marked)

            batch_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteBatchDmlRequest)
            ]
            self.assertEqual(len(batch_requests), 2)
            self.assertTrue(
                all(not request.last_statements for request in batch_requests)
            )
            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 1)
        finally:
            connection.close()

    def test_autocommit_false_sql_commit_retry_aborted_does_not_leak(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        try:
            with connection.cursor() as cursor:
                cursor.execute("select name from singers")
                self.assertEqual(cursor.fetchall(), [("Some Singer",)])

                add_error(SpannerServicer.Commit.__name__, aborted_status())
                add_single_result(
                    "select name from singers", "name", TypeCode.STRING, [("Changed",)]
                )
                with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                    cursor.execute("commit")

                # Next transaction must not replay the failed COMMIT.
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                connection.commit()

            insert_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
                and request.sql.startswith("insert")
            ]
            self.assertEqual(len(insert_requests), 2)
        finally:
            connection.close()

    def test_autocommit_begin_fetchone_and_fetchmany_commit_aborted(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.begin()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                cursor.execute("select name from singers")
                self.assertEqual(cursor.fetchone(), ("Some Singer",))
                self.assertEqual(cursor.fetchmany(2), [])

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            connection.commit()
            self.assertFalse(connection._transaction_begin_marked)

            commit_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, CommitRequest)
            ]
            self.assertEqual(len(commit_requests), 2)
        finally:
            connection.close()

    def test_autocommit_begin_regular_pool_releases_session_after_retry(self):
        pool = FixedSizePool(size=1)
        database = self.instance.database(self.database.database_id, pool=pool)
        with (
            mock.patch.object(
                database._sessions_manager, "_use_multiplexed", return_value=False
            ),
            mock.patch.object(
                database._sessions_manager,
                "put_session",
                wraps=database._sessions_manager.put_session,
            ) as mock_put_session,
        ):
            connection = Connection(self.instance, database)
            connection.autocommit = True
            try:
                self.assertEqual(pool._sessions.qsize(), 1)
                connection.begin()
                with connection.cursor() as cursor:
                    cursor.execute(
                        "insert into singers (id, name) values (1, 'Some Singer')"
                    )
                self.assertEqual(pool._sessions.qsize(), 0)
                self.assertIsNotNone(connection._session)
                self.assertFalse(connection._session.is_multiplexed)

                add_error(SpannerServicer.Commit.__name__, aborted_status())
                connection.commit()

                self.assertIsNone(connection._session)
                self.assertEqual(pool._sessions.qsize(), 1)
                mock_put_session.assert_called_once()
            finally:
                connection.close()

    def _requests_of_type(self, request_type: type) -> list[Any]:
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    def test_autocommit_enable_with_active_dml_commits_and_uses_single_use(
        self,
    ) -> None:
        connection = Connection(self.instance, self.database)
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                self.assertEqual(cursor.rowcount, 1)

            connection.autocommit = True
            self.assertIs(connection.autocommit, True)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute("select name from singers")
                self.assertEqual(cursor.fetchall(), [("Some Singer",)])

            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            self.assertEqual(
                _which_oneof(execute_requests[0].transaction, "selector"), "single_use"
            )
            self.assertEqual(
                _which_oneof(execute_requests[0].transaction.single_use, "mode"),
                "read_only",
            )
        finally:
            connection.close()

    def test_autocommit_enable_with_buffered_ddl_flushes_update(self) -> None:
        ddl_statement = "CREATE TABLE Singers (SingerId INT64) PRIMARY KEY (SingerId)"
        connection = Connection(self.instance, self.database)
        try:
            with connection.cursor() as cursor:
                cursor.execute(ddl_statement)
            self.assertEqual(self.database_admin_service.requests, [])

            connection.autocommit = True

            self.assertIs(connection.autocommit, True)
            self.assertEqual(self._requests_of_type(CommitRequest), [])
            self.assertEqual(len(self.database_admin_service.requests), 1)
            self.assertEqual(
                self.database_admin_service.requests[0].statements, [ddl_statement]
            )
        finally:
            connection.close()

    def test_autocommit_enable_commit_error_preserves_false(self) -> None:
        connection = Connection(self.instance, self.database)
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )

            add_error(
                SpannerServicer.Commit.__name__,
                internal_server_error_status("commit failed"),
            )
            with self.assertRaisesRegex(InternalServerError, "commit failed"):
                connection.autocommit = True

            self.assertIs(connection.autocommit, False)
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )
            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            self.assertEqual(
                _which_oneof(execute_requests[0].transaction, "selector"), "begin"
            )
            self.assertEqual(self._requests_of_type(CommitRequest), [])
        finally:
            connection.close()

    def test_autocommit_enable_while_idle_emits_no_rpcs(self) -> None:
        connection = Connection(self.instance, self.database)
        try:
            self.spanner_service.clear_requests()
            connection.autocommit = True
            self.assertIs(connection.autocommit, True)
            self.assertEqual(self.spanner_service.requests, [])
        finally:
            connection.close()

    def test_autocommit_reassign_true_during_explicit_begin_does_not_commit(
        self,
    ) -> None:
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            connection.begin()
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
            connection.autocommit = True
            self.assertEqual(self._requests_of_type(CommitRequest), [])
            connection.commit()
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)
        finally:
            connection.close()

    def test_autocommit_disable_returns_to_inline_begin_transaction(self) -> None:
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        try:
            self.spanner_service.clear_requests()
            connection.autocommit = False
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )
            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            self.assertEqual(
                _which_oneof(execute_requests[0].transaction, "selector"), "begin"
            )
            self.assertEqual(self._requests_of_type(CommitRequest), [])
            connection.commit()
            self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)
        finally:
            connection.close()
