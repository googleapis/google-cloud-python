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
from typing import Any, Iterator, Optional

from google.cloud.spanner_dbapi import Connection
from google.cloud.spanner_dbapi.checksum import ChecksumIterator
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import AutocommitDmlMode
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    PartitionQueryRequest,
    TypeCode,
)
from google.cloud.spanner_v1.types import spanner as spanner_types
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_single_result,
    add_update_count,
)


def _which_oneof(message: Any, oneof_group: str) -> Optional[str]:
    return type(message).pb(message).WhichOneof(oneof_group)


class TestDbapiStatementHints(MockServerTestBase):
    def _requests_of_type(self, request_type: type[Any]) -> list[Any]:
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    @contextmanager
    def _open_connection(self, *, autocommit: bool = False) -> Iterator[Connection]:
        database = self.create_database()
        connection = Connection(self.instance, database)
        connection.autocommit = autocommit
        try:
            yield connection
        finally:
            connection.close()

    def test_hint_prefixed_select_autocommit_uses_single_use_read_only_snapshot(
        self,
    ) -> None:
        hinted_select_sql = "@{FORCE_INDEX=idx_singers} select name from singers"
        add_single_result(
            hinted_select_sql, "name", TypeCode.STRING, [("Some Singer",)]
        )
        for dml_mode in ("TRANSACTIONAL", "PARTITIONED_NON_ATOMIC"):
            with self.subTest(dml_mode=dml_mode):
                self.spanner_service.clear_requests()
                with self._open_connection(autocommit=True) as connection:
                    with connection.cursor() as cursor:
                        cursor.execute(f"SET AUTOCOMMIT_DML_MODE = {dml_mode}")
                        cursor.execute(hinted_select_sql)
                        self.assertEqual(cursor.fetchall(), [("Some Singer",)])

                requests = self._requests_of_type(ExecuteSqlRequest)
                self.assertEqual(len(requests), 1)
                self.assertEqual(requests[0].sql, hinted_select_sql)
                self.assertFalse(requests[0].last_statement)
                self.assertEqual(
                    _which_oneof(requests[0].transaction, "selector"), "single_use"
                )
                self.assertTrue(requests[0].transaction.single_use.read_only)
                self.assertEqual(self._requests_of_type(BeginTransactionRequest), [])
                self.assertEqual(self._requests_of_type(CommitRequest), [])

    def test_hint_prefixed_dml_partitioned_non_atomic_uses_pdml(self) -> None:
        hinted_dml_sql = "@{SELECT=1} update singers set name = 'Updated' where id > 0"
        add_update_count(
            hinted_dml_sql, 3, dml_mode=AutocommitDmlMode.PARTITIONED_NON_ATOMIC
        )

        with self._open_connection(autocommit=True) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SET AUTOCOMMIT_DML_MODE = PARTITIONED_NON_ATOMIC")
                cursor.execute(hinted_dml_sql)
                self.assertEqual(cursor.rowcount, 3)

        begin_requests = self._requests_of_type(BeginTransactionRequest)
        self.assertEqual(len(begin_requests), 1)
        self.assertEqual(
            _which_oneof(begin_requests[0].options, "mode"), "partitioned_dml"
        )
        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 1)
        self.assertEqual(execute_requests[0].sql, hinted_dml_sql)
        self.assertEqual(self._requests_of_type(CommitRequest), [])

    def test_hint_prefixed_executemany_select_runs_queries_not_batch_dml(
        self,
    ) -> None:
        hinted_select_sql = (
            "@{FORCE_INDEX=idx_singers} select name from singers where id = %s"
        )
        expected_sql = (
            "@{FORCE_INDEX=idx_singers} select name from singers where id = @a0"
        )
        add_single_result(expected_sql, "name", TypeCode.STRING, [("Some Singer",)])
        for autocommit in (True, False):
            with self.subTest(autocommit=autocommit):
                self.spanner_service.clear_requests()
                with self._open_connection(autocommit=autocommit) as connection:
                    with connection.cursor() as cursor:
                        cursor.executemany(hinted_select_sql, [(1,), (2,)])
                        self.assertEqual(
                            cursor.fetchall(), [("Some Singer",), ("Some Singer",)]
                        )
                    if not autocommit:
                        connection.commit()

                execute_requests = self._requests_of_type(ExecuteSqlRequest)
                self.assertEqual(len(execute_requests), 2)
                for request, expected_param in zip(execute_requests, ("1", "2")):
                    self.assertEqual(request.sql, expected_sql)
                    self.assertEqual(request.params["a0"], expected_param)
                    if autocommit:
                        self.assertEqual(
                            _which_oneof(request.transaction, "selector"), "single_use"
                        )
                        self.assertTrue(request.transaction.single_use.read_only)
                self.assertEqual(self._requests_of_type(ExecuteBatchDmlRequest), [])
                expected_commits = 0 if autocommit else 1
                self.assertEqual(
                    len(self._requests_of_type(CommitRequest)), expected_commits
                )

    def test_hint_prefixed_plain_dml_autocommit(self) -> None:
        hinted_dml_sql = "@{SELECT=1} update singers set name = 'Updated' where id = 1"
        add_update_count(hinted_dml_sql, 1)

        with self._open_connection(autocommit=True) as connection:
            with connection.cursor() as cursor:
                cursor.execute(hinted_dml_sql)
                self.assertEqual(cursor.rowcount, 1)

        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 1)
        self.assertEqual(execute_requests[0].sql, hinted_dml_sql)
        self.assertTrue(execute_requests[0].last_statement)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_hint_prefixed_plain_dml_read_write_transaction_skips_checksum_and_dummy_where(
        self,
    ) -> None:
        # Execute without a WHERE clause to verify both that plain hinted DML
        # skips ChecksumIterator and that ensure_where_clause does not inject WHERE 1=1.
        hinted_delete_sql = "@{LOCK_SCANNED_RANGES=exclusive} delete from singers"
        add_update_count(hinted_delete_sql, 1)

        with self._open_connection(autocommit=False) as connection:
            with connection.cursor() as cursor:
                cursor.execute(hinted_delete_sql)
                self.assertNotIsInstance(cursor._itr, ChecksumIterator)
                self.assertEqual(cursor.rowcount, 1)
            connection.commit()

        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 1)
        self.assertEqual(execute_requests[0].sql, hinted_delete_sql)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_hint_prefixed_dml_then_return_read_write_transaction(self) -> None:
        hinted_returning_sql = (
            "@{LOCK_SCANNED_RANGES=exclusive} "
            "update singers set name = 'Updated' where id = 1 then return name"
        )
        add_single_result(hinted_returning_sql, "name", TypeCode.STRING, [("Updated",)])

        with self._open_connection(autocommit=False) as connection:
            with connection.cursor() as cursor:
                cursor.execute(hinted_returning_sql)
                self.assertIsInstance(cursor._itr, ChecksumIterator)
                self.assertEqual(cursor.fetchall(), [("Updated",)])
            connection.commit()

        execute_requests = self._requests_of_type(ExecuteSqlRequest)
        self.assertEqual(len(execute_requests), 1)
        self.assertEqual(execute_requests[0].sql, hinted_returning_sql)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_hint_prefixed_select_rejected_in_batch_dml_mode(self) -> None:
        with self._open_connection(autocommit=False) as connection:
            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DML")
                with self.assertRaisesRegex(
                    ProgrammingError,
                    "Only DML statements are allowed in batch DML mode.",
                ):
                    cursor.execute(
                        "@{FORCE_INDEX=idx_singers} select name from singers"
                    )
            self.assertEqual(self.spanner_service.requests, [])

    def test_hint_prefixed_dml_accepted_in_batch_dml_mode_without_dummy_where(
        self,
    ) -> None:
        hinted_insert_sql = (
            "@{LOCK_SCANNED_RANGES=exclusive} "
            "insert into singers (id, name) values (1, 'Inserted')"
        )
        hinted_update_sql = (
            "@{SELECT=1} update singers set name = 'Updated' where id = 1"
        )
        hinted_delete_sql = "@{LOCK_SCANNED_RANGES=exclusive} delete from singers"
        add_update_count(hinted_insert_sql, 1)
        add_update_count(hinted_update_sql, 1)
        add_update_count(hinted_delete_sql, 1)

        with self._open_connection(autocommit=False) as connection:
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DML")
                cursor.execute(hinted_insert_sql)
                cursor.execute(hinted_update_sql)
                cursor.execute(hinted_delete_sql)
                cursor.execute("RUN BATCH")
                self.assertEqual(cursor.rowcount, 3)
            connection.commit()

        batch_requests = self._requests_of_type(ExecuteBatchDmlRequest)
        self.assertEqual(len(batch_requests), 1)
        self.assertEqual(
            [statement.sql for statement in batch_requests[0].statements],
            [hinted_insert_sql, hinted_update_sql, hinted_delete_sql],
        )
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_auto_partition_mode_hint_prefixed_select_uses_partitioned_query(
        self,
    ) -> None:
        hinted_sql = (
            "@{FORCE_INDEX=idx_singers} SELECT name FROM users WHERE active = true"
        )
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"hinted-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(
            hinted_sql, partition_response
        )
        add_single_result(hinted_sql, "name", TypeCode.STRING, [("Alice",), ("Bob",)])

        with self._open_connection(autocommit=True) as connection:
            connection.auto_partition_mode = True
            self.spanner_service.clear_requests()
            with connection.cursor() as cursor:
                cursor.execute(hinted_sql)
                self.assertEqual(cursor.fetchall(), [["Alice"], ["Bob"]])

            partition_requests = self._requests_of_type(PartitionQueryRequest)
            self.assertEqual(len(partition_requests), 1)
            self.assertEqual(partition_requests[0].sql, hinted_sql)
