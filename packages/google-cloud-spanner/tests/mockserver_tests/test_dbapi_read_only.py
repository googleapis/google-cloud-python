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

from types import SimpleNamespace
from unittest import mock

from google.api_core.exceptions import DeadlineExceeded

from google.cloud.spanner_dbapi import Connection, transaction_helper
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    TypeCode,
)
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_select1_result,
    add_single_result,
    add_update_count,
    deadline_exceeded_status,
    invalid_argument_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer

HINTED_SELECT = (
    "@{USE_ADDITIONAL_PARALLELISM=TRUE} select name from singers where id = %s"
)
HINTED_DELETE = "@{LOCK_SCANNED_RANGES=exclusive} delete from singers where id = %s"
DML_STATEMENTS = (
    ("insert into singers (id, name) values (%s, %s)", [(1, "a"), (2, "b")]),
    ("update singers set name = %s where id = %s", [("a", 1), ("b", 2)]),
    ("delete from singers where id = %s", [(1,), (2,)]),
    ("delete from singers where id = %s", []),
)


class TestDbapiReadOnly(MockServerTestBase):
    def setUp(self):
        super().setUp()
        add_select1_result()
        add_single_result(
            HINTED_SELECT.replace("%s", "@a0"),
            "name",
            TypeCode.STRING,
            [("Some Singer",)],
        )
        add_update_count(HINTED_DELETE.replace("%s", "@a0"), 1)
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 1)

    def tearDown(self):
        self.spanner_service.mock_spanner._errors_list = {}
        super().tearDown()

    def _requests(self, request_type):
        return [r for r in self.spanner_service.requests if isinstance(r, request_type)]

    def _assert_no_write_requests(self):
        self.assertEqual([], self._requests(ExecuteBatchDmlRequest))
        self.assertEqual([], self._requests(CommitRequest))

    def test_executemany_dml_read_only_sends_no_requests(self):
        for sql, args in DML_STATEMENTS:
            for autocommit in (True, False):
                with self.subTest(sql=sql, args=args, autocommit=autocommit):
                    self.spanner_service.clear_requests()
                    connection = Connection(self.instance, self.database)
                    connection.autocommit = autocommit
                    connection.read_only = True
                    with connection.cursor() as cursor:
                        with self.assertRaisesRegex(ProgrammingError, "read-only mode"):
                            cursor.executemany(sql, args)
                    if not autocommit:
                        connection.commit()

                    self._assert_no_write_requests()
                    self.assertEqual([], self._requests(BeginTransactionRequest))
                    self.assertEqual([], self._requests(ExecuteSqlRequest))

    def test_executemany_hinted_select_read_only_autocommit(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.read_only = True
        with connection.cursor() as cursor:
            cursor.executemany(HINTED_SELECT, [(1,), (2,)])
            rows = cursor.fetchall()

        self.assertEqual([("Some Singer",), ("Some Singer",)], rows)
        requests = self._requests(ExecuteSqlRequest)
        self.assertEqual(2, len(requests))
        for request in requests:
            self.assertTrue(request.transaction.single_use.read_only, request)
        self._assert_no_write_requests()

    def test_executemany_hinted_select_read_only_transaction(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        connection.read_only = True
        with connection.cursor() as cursor:
            cursor.executemany(HINTED_SELECT, [(1,), (2,)])
            rows = cursor.fetchall()
        connection.commit()

        self.assertEqual([("Some Singer",), ("Some Singer",)], rows)
        self.assert_requests_sequence(
            self.spanner_service.requests,
            [BeginTransactionRequest, ExecuteSqlRequest, ExecuteSqlRequest],
            TransactionType.READ_ONLY,
        )
        begin_request = self._requests(BeginTransactionRequest)[0]
        self.assertTrue(begin_request.options.read_only, begin_request)

    def test_executemany_hinted_dml_read_only_rejected_by_spanner(self):
        add_error(
            SpannerServicer.ExecuteStreamingSql.__name__, invalid_argument_status()
        )
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        connection.read_only = True
        with connection.cursor() as cursor:
            with self.assertRaises(ProgrammingError):
                cursor.executemany(HINTED_DELETE, [(1,), (2,)])

        requests = self._requests(ExecuteSqlRequest)
        self.assertEqual(1, len(requests))
        self.assertTrue(requests[0].transaction.single_use.read_only, requests[0])
        self._assert_no_write_requests()

    def test_executemany_hinted_dml_not_read_only_uses_batch_dml(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.executemany(HINTED_DELETE, [(1,), (2,)])
            self.assertEqual(2, cursor.rowcount)

        requests = self._requests(ExecuteBatchDmlRequest)
        self.assertEqual(1, len(requests))
        self.assertEqual(2, len(requests[0].statements))
        self.assertEqual(1, len(self._requests(CommitRequest)))
        self.assertEqual([], self._requests(ExecuteSqlRequest))

    def test_run_batch_read_only_set_after_start(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("start batch dml")
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
            connection.read_only = True
            with self.assertRaisesRegex(ProgrammingError, "read-only mode"):
                cursor.execute("run batch")
            self._assert_no_write_requests()

            cursor.execute("select 1")
            self.assertEqual([(1,)], cursor.fetchall())

        requests = self._requests(ExecuteSqlRequest)
        self.assertEqual(1, len(requests))
        self.assertTrue(requests[0].transaction.single_use.read_only, requests[0])
        self._assert_no_write_requests()

    def test_read_only_transaction_usable_after_rejected_executemany(self):
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        connection.read_only = True
        with connection.cursor() as cursor:
            with self.assertRaisesRegex(ProgrammingError, "read-only mode"):
                cursor.executemany(
                    "insert into singers (id, name) values (%s, %s)", [(1, "a")]
                )
            cursor.execute("select 1")
            self.assertEqual([(1,)], cursor.fetchall())
        connection.commit()

        self.assert_requests_sequence(
            self.spanner_service.requests,
            [BeginTransactionRequest, ExecuteSqlRequest],
            TransactionType.READ_ONLY,
        )

    def test_read_only_transaction_does_not_record_statements_in_retry_helper(self):
        for autocommit in (False, True):
            with self.subTest(autocommit=autocommit):
                self.spanner_service.clear_requests()
                connection = Connection(self.instance, self.database)
                connection.autocommit = autocommit
                connection.read_only = True
                try:
                    if autocommit:
                        connection.begin()
                    with connection.cursor() as cursor:
                        cursor.execute("select 1")
                        self.assertEqual([(1,)], cursor.fetchall())
                        cursor.executemany(HINTED_SELECT, [(1,), (2,)])
                        self.assertEqual(
                            [("Some Singer",), ("Some Singer",)], cursor.fetchall()
                        )
                        self.assertEqual(
                            [],
                            connection._transaction_helper._statement_result_details_list,
                        )
                    connection.commit()
                    self.assert_requests_sequence(
                        self.spanner_service.requests,
                        [
                            BeginTransactionRequest,
                            ExecuteSqlRequest,
                            ExecuteSqlRequest,
                            ExecuteSqlRequest,
                        ],
                        TransactionType.READ_ONLY,
                    )
                finally:
                    connection.close()

    def test_switch_to_read_write_after_failed_read_only_begin_retries_cleanly(self):
        insert_sql = "insert into singers (id, name) values (1, 'Some Singer')"
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        connection.read_only = True
        try:
            add_error(
                SpannerServicer.BeginTransaction.__name__, deadline_exceeded_status()
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded."):
                    cursor.execute("select 1")

                self.assertFalse(connection._spanner_transaction_started)
                self.assertEqual(
                    [],
                    connection._transaction_helper._statement_result_details_list,
                )

                # Switch to read-write mode without calling rollback(), run a
                # write, and force an Aborted error on commit().
                connection.read_only = False
                cursor.execute(insert_sql)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            sleep_mock = mock.Mock()
            with mock.patch.object(
                transaction_helper,
                "time",
                SimpleNamespace(sleep=sleep_mock),
            ):
                connection.commit()

            sleep_mock.assert_called_once()
            begin_requests = self._requests(BeginTransactionRequest)
            self.assertEqual(1, len(begin_requests))
            self.assertTrue(begin_requests[0].options.read_only)
            execute_sql_requests = self._requests(ExecuteSqlRequest)
            self.assertEqual(
                [request.sql for request in execute_sql_requests],
                [insert_sql, insert_sql],
            )
            self.assertEqual(2, len(self._requests(CommitRequest)))
        finally:
            connection.close()

    def test_switch_to_read_write_after_rejected_read_only_executemany_retries_cleanly(
        self,
    ):
        insert_sql = "insert into singers (id, name) values (1, 'Some Singer')"
        connection = Connection(self.instance, self.database)
        connection.autocommit = False
        connection.read_only = True
        try:
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(ProgrammingError, "read-only mode"):
                    cursor.executemany(
                        "insert into singers (id, name) values (%s, %s)", [(1, "a")]
                    )
                self.assertEqual(
                    [],
                    connection._transaction_helper._statement_result_details_list,
                )

                connection.read_only = False
                cursor.execute(insert_sql)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            sleep_mock = mock.Mock()
            with mock.patch.object(
                transaction_helper,
                "time",
                SimpleNamespace(sleep=sleep_mock),
            ):
                connection.commit()

            sleep_mock.assert_called_once()
            self.assertEqual([], self._requests(BeginTransactionRequest))
            self.assertEqual([], self._requests(ExecuteBatchDmlRequest))
            self.assertEqual(
                [request.sql for request in self._requests(ExecuteSqlRequest)],
                [insert_sql, insert_sql],
            )
            self.assertEqual(2, len(self._requests(CommitRequest)))
        finally:
            connection.close()
