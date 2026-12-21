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

from typing import Any

from google.api_core.exceptions import Unknown

from google.cloud.spanner_dbapi import Connection
from google.cloud.spanner_v1 import (
    CommitRequest,
    ExecuteSqlRequest,
    RollbackRequest,
    TransactionOptions,
)
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_update_count,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


def _get_first_execute_sql_request(requests):
    """Return the first ExecuteSqlRequest from the captured requests."""
    return next(req for req in requests if isinstance(req, ExecuteSqlRequest))


class TestDbapiIsolationLevel(MockServerTestBase):
    _INSERT_SQL = "insert into singers (id, name) values (1, 'Some Singer')"

    def setUp(self):
        super().setUp()
        add_update_count(self._INSERT_SQL, 1)

    def test_isolation_level_default(self):
        connection = Connection(self.instance, self.database)
        with connection.cursor() as cursor:
            cursor.execute("insert into singers (id, name) values (1, 'Some Singer')")
            self.assertEqual(1, cursor.rowcount)
        connection.commit()
        sql_request = _get_first_execute_sql_request(self.spanner_service.requests)
        self.assertEqual(
            sql_request.transaction.begin.isolation_level,
            TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
        )

    def test_custom_isolation_level(self):
        connection = Connection(self.instance, self.database)
        for level in [
            TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            TransactionOptions.IsolationLevel.REPEATABLE_READ,
            TransactionOptions.IsolationLevel.SERIALIZABLE,
        ]:
            connection.isolation_level = level
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                self.assertEqual(1, cursor.rowcount)
            connection.commit()
            sql_request = _get_first_execute_sql_request(self.spanner_service.requests)
            self.assertEqual(sql_request.transaction.begin.isolation_level, level)
            MockServerTestBase.spanner_service.clear_requests()

    def test_isolation_level_in_connection_kwargs(self):
        for level in [
            TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            TransactionOptions.IsolationLevel.REPEATABLE_READ,
            TransactionOptions.IsolationLevel.SERIALIZABLE,
        ]:
            connection = Connection(self.instance, self.database, isolation_level=level)
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                self.assertEqual(1, cursor.rowcount)
            connection.commit()
            sql_request = _get_first_execute_sql_request(self.spanner_service.requests)
            self.assertEqual(sql_request.transaction.begin.isolation_level, level)
            MockServerTestBase.spanner_service.clear_requests()

    def test_transaction_isolation_level(self):
        connection = Connection(self.instance, self.database)
        for level in [
            TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            TransactionOptions.IsolationLevel.REPEATABLE_READ,
            TransactionOptions.IsolationLevel.SERIALIZABLE,
        ]:
            connection.begin(isolation_level=level)
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                self.assertEqual(1, cursor.rowcount)
            connection.commit()
            sql_request = _get_first_execute_sql_request(self.spanner_service.requests)
            self.assertEqual(sql_request.transaction.begin.isolation_level, level)
            MockServerTestBase.spanner_service.clear_requests()

    def test_begin_isolation_level(self):
        connection = Connection(self.instance, self.database)
        for level in [
            TransactionOptions.IsolationLevel.REPEATABLE_READ,
            TransactionOptions.IsolationLevel.SERIALIZABLE,
        ]:
            isolation_level_name = level.name.replace("_", " ")
            with connection.cursor() as cursor:
                cursor.execute(f"begin isolation level {isolation_level_name}")
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
                self.assertEqual(1, cursor.rowcount)
            connection.commit()
            sql_request = _get_first_execute_sql_request(self.spanner_service.requests)
            self.assertEqual(sql_request.transaction.begin.isolation_level, level)
            MockServerTestBase.spanner_service.clear_requests()

    def test_begin_invalid_isolation_level(self):
        connection = Connection(self.instance, self.database)
        with connection.cursor() as cursor:
            # The Unknown exception has request_id attribute added
            with self.assertRaises(Unknown):
                cursor.execute("begin isolation level does_not_exist")

    def _requests_of_type(self, request_type: type) -> list[Any]:
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    def _assert_override_reverts_to_default(
        self,
        *,
        finish_method: str,
        expected_finish_request_type: type,
        expected_attempts: int,
        abort_first_commit: bool = False,
    ) -> None:
        connection = Connection(self.instance, self.database)
        connection.isolation_level = TransactionOptions.IsolationLevel.SERIALIZABLE
        try:
            self.spanner_service.clear_requests()
            connection.begin(
                isolation_level=TransactionOptions.IsolationLevel.REPEATABLE_READ
            )
            with connection.cursor() as cursor:
                cursor.execute(self._INSERT_SQL)
                self.assertEqual(cursor.rowcount, 1)

            if abort_first_commit:
                add_error(SpannerServicer.Commit.__name__, aborted_status())
            getattr(connection, finish_method)()

            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            finish_requests = self._requests_of_type(expected_finish_request_type)
            self.assertEqual(len(execute_requests), expected_attempts)
            self.assertEqual(len(finish_requests), expected_attempts)
            for request in execute_requests:
                self.assertEqual(
                    request.transaction.begin.isolation_level,
                    TransactionOptions.IsolationLevel.REPEATABLE_READ,
                )
            self.assertEqual(
                connection.isolation_level,
                TransactionOptions.IsolationLevel.SERIALIZABLE,
            )

            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute(self._INSERT_SQL)
                self.assertEqual(cursor.rowcount, 1)
            connection.commit()

            subsequent_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(subsequent_requests), 1)
            self.assertEqual(
                subsequent_requests[0].transaction.begin.isolation_level,
                TransactionOptions.IsolationLevel.SERIALIZABLE,
            )
        finally:
            connection.close()

    def test_begin_isolation_level_preserved_across_aborted_commit_retry(self) -> None:
        self._assert_override_reverts_to_default(
            finish_method="commit",
            expected_finish_request_type=CommitRequest,
            expected_attempts=2,
            abort_first_commit=True,
        )

    def test_begin_isolation_level_cleared_after_rollback(self) -> None:
        self._assert_override_reverts_to_default(
            finish_method="rollback",
            expected_finish_request_type=RollbackRequest,
            expected_attempts=1,
        )
