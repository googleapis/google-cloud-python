# Copyright 2026 Google LLC All rights reserved.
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


import re
import threading

from google.api_core.exceptions import DeadlineExceeded

from google.cloud.spanner_dbapi.connection import Connection
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import (
    ClientSideStatementType,
    ParsedStatement,
    Statement,
    StatementType,
)
from google.cloud.spanner_v1 import PartitionQueryRequest, TypeCode
from google.cloud.spanner_v1.types import spanner as spanner_types
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_execute_streaming_sql_error,
    add_single_result,
    deadline_exceeded_status,
)


class TestDbapiPartitionQuery(MockServerTestBase):
    def test_partition_query_and_run_partition(self):
        sql = "SELECT name FROM users WHERE active = true"

        # 1. Set up mock results for PartitionQuery RPC in the mock servicer
        partition_response = spanner_types.PartitionResponse()
        partition_response.partitions.extend(
            [
                spanner_types.Partition(partition_token=b"mock-token-1"),
                spanner_types.Partition(partition_token=b"mock-token-2"),
            ]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)

        # 2. Set up mock results for ExecuteSql when executing the partitions
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",), ("Bob",)])

        # 3. Connect via DB-API and mark connection as read-only (required for partitioning)
        connection = Connection(self.instance, self.database)
        connection.read_only = True

        parsed = ParsedStatement(
            statement_type=StatementType.CLIENT_SIDE,
            statement=Statement(sql),
            client_side_statement_type=ClientSideStatementType.PARTITION_QUERY,
            client_side_statement_params=["SELECT name FROM users WHERE active = true"],
        )

        # Generate serialized token strings (Base64 + GZip JSON)
        partition_ids = connection.partition_query(parsed)
        self.assertEqual(2, len(partition_ids))

        # 4. Reconstruct & Execute the partitions by deserializing their tokens
        all_names = []
        for token in partition_ids:
            result_stream = connection.run_partition(token)
            for row in result_stream:
                all_names.append(row[0])

        # Verify results are successfully round-tripped and parsed
        self.assertIn("Alice", all_names)
        self.assertIn("Bob", all_names)

    def test_partition_query_with_complex_parameters(self):
        import datetime
        import decimal

        sql = "SELECT name FROM users WHERE active = @active AND salary > @salary AND signup_time = @signup_time"

        # Set up complex parameter values (bool, Decimal, datetime)
        params = {
            "active": True,
            "salary": decimal.Decimal("75000.50"),
            "signup_time": datetime.datetime(
                2026, 5, 10, 12, 34, 56, tzinfo=datetime.timezone.utc
            ),
        }
        from google.cloud.spanner_v1 import Type

        param_types = {
            "active": Type(code=TypeCode.BOOL),
            "salary": Type(code=TypeCode.NUMERIC),
            "signup_time": Type(code=TypeCode.TIMESTAMP),
        }

        # 1. Mock results for the partition generation RPC
        partition_response = spanner_types.PartitionResponse()
        partition_response.partitions.extend(
            [spanner_types.Partition(partition_token=b"complex-mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)

        # 2. Mock results for execution of partition streaming SQL
        add_single_result(sql, "name", TypeCode.STRING, [("Charlie",)])

        # 3. Establish Connection
        connection = Connection(self.instance, self.database)
        connection.read_only = True

        parsed = ParsedStatement(
            statement_type=StatementType.CLIENT_SIDE,
            statement=Statement(sql, params=params, param_types=param_types),
            client_side_statement_type=ClientSideStatementType.PARTITION_QUERY,
            client_side_statement_params=[sql],
        )

        # Execute partition generation - this serializes query parameters!
        partition_ids = connection.partition_query(parsed)
        self.assertEqual(1, len(partition_ids))

        # 4. Reconstruct and run the partition E2E
        all_names = []
        for token in partition_ids:
            result_stream = connection.run_partition(token)
            for row in result_stream:
                all_names.append(row[0])

        self.assertEqual(["Charlie"], all_names)

    @staticmethod
    def _make_partition_query_statement(sql: str) -> ParsedStatement:
        return ParsedStatement(
            statement_type=StatementType.CLIENT_SIDE,
            statement=Statement(sql),
            client_side_statement_type=ClientSideStatementType.PARTITION_QUERY,
            client_side_statement_params=[sql],
        )

    def _assert_partition_query_rejected(
        self, *, autocommit: bool, mark_begin: bool
    ) -> None:
        parsed_statement = self._make_partition_query_statement(
            "SELECT name FROM users WHERE active = true"
        )
        expected_error = re.escape(
            "Partitioned query is not supported, because the connection is in a read/write transaction."
        )
        connection = Connection(self.instance, self.database, read_only=False)
        try:
            connection.autocommit = autocommit
            if mark_begin:
                connection.begin()
            self.spanner_service.clear_requests()
            with self.assertRaisesRegex(ProgrammingError, expected_error):
                connection.partition_query(parsed_statement)
            self.assertEqual(self.spanner_service.requests, [])
        finally:
            connection.close()

    def test_partition_query_rejected_in_implicit_read_write_transaction(self) -> None:
        self._assert_partition_query_rejected(autocommit=False, mark_begin=False)

    def test_partition_query_rejected_in_explicit_read_write_transaction(self) -> None:
        self._assert_partition_query_rejected(autocommit=True, mark_begin=True)

    def test_partition_query_allowed_in_read_write_autocommit(self) -> None:
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"rw-autocommit-token")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Dana",)])
        parsed_statement = self._make_partition_query_statement(sql)

        connection = Connection(self.instance, self.database, read_only=False)
        try:
            connection.autocommit = True
            self.spanner_service.clear_requests()
            partition_ids = connection.partition_query(parsed_statement)
            self.assertEqual(len(partition_ids), 1)
            partition_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, PartitionQueryRequest)
            ]
            self.assertEqual(len(partition_requests), 1)
            self.assertEqual(partition_requests[0].sql, sql)
            rows = list(connection.run_partition(partition_ids[0]))
            self.assertEqual(rows, [["Dana"]])
        finally:
            connection.close()

    def _call_with_timeout(self, func, timeout: float = 5.0):
        outcome = {}

        def _runner() -> None:
            try:
                outcome["value"] = func()
            except BaseException as error:
                outcome["error"] = error

        worker = threading.Thread(target=_runner, daemon=True)
        worker.start()
        worker.join(timeout=timeout)
        if worker.is_alive():
            self.fail(f"Timed out after {timeout}s waiting for call to complete")
        if "error" in outcome:
            raise outcome["error"]
        return outcome.get("value")

    def test_auto_partition_query_fetchmany_loop_and_repeated_fetches_after_eof(
        self,
    ) -> None:
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[
                spanner_types.Partition(partition_token=b"mock-token-1"),
                spanner_types.Partition(partition_token=b"mock-token-2"),
            ]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",), ("Bob",)])

        connection = Connection(
            self.instance, self.database, read_only=True, auto_partition_mode=True
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                fetched_batches = []
                fetched_rows = []
                while batch := self._call_with_timeout(lambda: cursor.fetchmany(3)):
                    fetched_batches.append(batch)
                    fetched_rows.extend(batch)

                self.assertEqual([len(batch) for batch in fetched_batches], [3, 1])
                self.assertEqual(
                    sorted(fetched_rows),
                    [["Alice"], ["Alice"], ["Bob"], ["Bob"]],
                )
                self.assertEqual(
                    self._call_with_timeout(lambda: cursor.fetchmany(3)), []
                )
                self.assertIsNone(self._call_with_timeout(cursor.fetchone))
                self.assertIsNone(self._call_with_timeout(cursor.fetchone))
                self.assertEqual(self._call_with_timeout(cursor.fetchall), [])
        finally:
            connection.close()

    def test_run_partitioned_query_repeated_fetches_after_eof(self) -> None:
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",)])

        connection = Connection(self.instance, self.database, read_only=True)
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"RUN PARTITIONED QUERY {sql}")
                self.assertEqual(self._call_with_timeout(cursor.fetchone), ["Alice"])
                self.assertIsNone(self._call_with_timeout(cursor.fetchone))
                self.assertIsNone(self._call_with_timeout(cursor.fetchone))
                self.assertEqual(self._call_with_timeout(cursor.fetchall), [])
                self.assertEqual(
                    self._call_with_timeout(lambda: cursor.fetchmany(2)), []
                )
        finally:
            connection.close()

        batch_snapshot = self.database.batch_snapshot()
        try:
            result_set = batch_snapshot.run_partitioned_query(sql)
            self.assertEqual(
                self._call_with_timeout(lambda: list(result_set)), [["Alice"]]
            )
            self.assertEqual(self._call_with_timeout(lambda: list(result_set)), [])
            with self.assertRaises(StopIteration):
                self._call_with_timeout(lambda: next(result_set))
        finally:
            batch_snapshot.close()

    def test_partitioned_query_empty_partitions(self) -> None:
        sql = "SELECT name FROM users WHERE active = false"
        partition_response = spanner_types.PartitionResponse(partitions=[])
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)

        connection = Connection(
            self.instance, self.database, read_only=True, auto_partition_mode=True
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                self.assertIsNone(self._call_with_timeout(lambda: cursor.description))
                self.assertEqual(self._call_with_timeout(cursor.fetchall), [])
                self.assertIsNone(self._call_with_timeout(cursor.fetchone))
                self.assertEqual(
                    self._call_with_timeout(lambda: cursor.fetchmany(5)), []
                )
        finally:
            connection.close()

        batch_snapshot = self.database.batch_snapshot()
        try:
            result_set = batch_snapshot.run_partitioned_query(sql)
            self.assertIsNone(self._call_with_timeout(lambda: result_set.metadata))
            self.assertEqual(self._call_with_timeout(lambda: list(result_set)), [])
            self.assertEqual(self._call_with_timeout(lambda: list(result_set)), [])
        finally:
            batch_snapshot.close()

    def test_auto_partition_query_error_is_sticky_on_repeated_fetches(self) -> None:
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",)])
        add_execute_streaming_sql_error(sql, 0, deadline_exceeded_status())

        connection = Connection(
            self.instance, self.database, read_only=True, auto_partition_mode=True
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                with self.assertRaises(DeadlineExceeded):
                    self._call_with_timeout(cursor.fetchall)
                with self.assertRaises(DeadlineExceeded):
                    self._call_with_timeout(cursor.fetchone)
                with self.assertRaises(DeadlineExceeded):
                    self._call_with_timeout(cursor.fetchall)
        finally:
            connection.close()
