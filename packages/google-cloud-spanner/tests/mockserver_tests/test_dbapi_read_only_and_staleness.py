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

"""Mock server tests for DB-API read-only mode and read staleness options."""

import datetime
import re
from typing import Any, Optional

from google.protobuf.duration_pb2 import Duration
from google.protobuf.timestamp_pb2 import Timestamp

from google.cloud.spanner_dbapi import Connection
from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    ExecuteSqlRequest,
    FixedSizePool,
    TypeCode,
)
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_single_result,
    add_update_count,
)

_UNSET: Any = object()
_READ_ONLY_ACTIVE_TRANSACTION_ERROR = re.escape(
    "Connection read/write mode can't be changed while a transaction is in progress. "
    "Commit or rollback the current transaction and try again."
)
_STALENESS_ACTIVE_TRANSACTION_ERROR = re.escape(
    "`staleness` option can't be changed while a transaction is in progress. "
    "Commit or rollback the current transaction and try again."
)
_STALENESS_TIMESTAMP = datetime.datetime(
    2025, 1, 15, 8, 30, 45, tzinfo=datetime.timezone.utc
)
_STALENESS_DURATION = datetime.timedelta(seconds=20)


def _make_timestamp_pb(value: datetime.datetime) -> Timestamp:
    timestamp_pb = Timestamp()
    timestamp_pb.FromDatetime(value)
    return timestamp_pb


def _make_duration_pb(value: datetime.timedelta) -> Duration:
    duration_pb = Duration()
    duration_pb.FromTimedelta(value)
    return duration_pb


def _which_oneof(message: Any, oneof_group: str) -> Optional[str]:
    return type(message).pb(message).WhichOneof(oneof_group)


class TestDbapiReadOnlyAndStaleness(MockServerTestBase):
    def setUp(self) -> None:
        super().setUp()
        add_single_result(
            "select name from singers", "name", TypeCode.STRING, [("Some Singer",)]
        )
        add_update_count("insert into singers (id, name) values (1, 'Some Singer')", 1)
        add_update_count("insert into singers (id, name) values (2, 'Other Singer')", 1)

    def _requests_of_type(self, request_type: type) -> list[Any]:
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    def _assert_read_only_change_rejected(
        self, connection: Connection, target_value: bool
    ) -> None:
        original_value = connection.read_only
        request_count_before = len(self.spanner_service.requests)
        with self.assertRaisesRegex(ValueError, _READ_ONLY_ACTIVE_TRANSACTION_ERROR):
            connection.read_only = target_value
        self.assertIs(connection.read_only, original_value)
        connection.read_only = original_value
        self.assertEqual(len(self.spanner_service.requests), request_count_before)

    def _assert_read_staleness_wire_option(
        self,
        *,
        read_only: bool,
        autocommit: bool,
        initial_staleness: Any,
        staleness_value: Any,
        expected_field: str,
        expected_value: Any,
    ) -> None:
        database = self.create_database(pool=FixedSizePool(size=1))
        connection = Connection(self.instance, database, read_only=read_only)
        connection.autocommit = autocommit
        try:
            if initial_staleness is not _UNSET:
                connection.staleness = initial_staleness
            self.spanner_service.clear_requests()
            if staleness_value is not _UNSET:
                connection.staleness = staleness_value
            with connection.cursor() as cursor:
                cursor.execute("select name from singers")
                self.assertEqual(cursor.fetchall(), [("Some Singer",)])

            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            transaction = execute_requests[0].transaction
            if autocommit:
                self.assertEqual(_which_oneof(transaction, "selector"), "single_use")
                self.assertEqual(
                    _which_oneof(transaction.single_use, "mode"), "read_only"
                )
                read_only_options = transaction.single_use.read_only
            else:
                self.assertEqual(_which_oneof(transaction, "selector"), "id")
                begin_requests = self._requests_of_type(BeginTransactionRequest)
                self.assertEqual(len(begin_requests), 1)
                self.assertEqual(
                    _which_oneof(begin_requests[0].options, "mode"), "read_only"
                )
                read_only_options = begin_requests[0].options.read_only
                connection.commit()

            read_only_pb = type(read_only_options).pb(read_only_options)
            self.assertEqual(read_only_pb.WhichOneof("timestamp_bound"), expected_field)
            self.assertEqual(getattr(read_only_pb, expected_field), expected_value)
        finally:
            connection.close()

    def test_read_only_mode_guard_and_wire_transactions(self) -> None:
        connection = Connection(self.instance, self.database)
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (1, 'Some Singer')"
                )
            self._assert_read_only_change_rejected(connection, target_value=True)
            connection.rollback()

            self.spanner_service.clear_requests()
            connection.read_only = True
            with connection.cursor() as cursor:
                cursor.execute("select name from singers")
                self.assertEqual(cursor.fetchall(), [("Some Singer",)])
            begin_requests = self._requests_of_type(BeginTransactionRequest)
            self.assertEqual(len(begin_requests), 1)
            self.assertEqual(
                _which_oneof(begin_requests[0].options, "mode"), "read_only"
            )
            self._assert_read_only_change_rejected(connection, target_value=False)
            connection.commit()

            self.spanner_service.clear_requests()
            connection.read_only = False
            with connection.cursor() as cursor:
                cursor.execute(
                    "insert into singers (id, name) values (2, 'Other Singer')"
                )
            execute_requests = self._requests_of_type(ExecuteSqlRequest)
            self.assertEqual(len(execute_requests), 1)
            self.assertEqual(
                _which_oneof(execute_requests[0].transaction, "selector"), "begin"
            )
            self.assertEqual(
                _which_oneof(execute_requests[0].transaction.begin, "mode"),
                "read_write",
            )
            connection.commit()
        finally:
            connection.close()

    def test_staleness_single_use_autocommit_wire_options(self) -> None:
        expected_timestamp = _make_timestamp_pb(_STALENESS_TIMESTAMP)
        expected_duration = _make_duration_pb(_STALENESS_DURATION)
        cases = [
            ("default_strong", _UNSET, _UNSET, "strong", True),
            ("assign_none_when_unset", _UNSET, None, "strong", True),
            (
                "read_timestamp",
                _UNSET,
                {"read_timestamp": _STALENESS_TIMESTAMP},
                "read_timestamp",
                expected_timestamp,
            ),
            (
                "min_read_timestamp",
                _UNSET,
                {"min_read_timestamp": _STALENESS_TIMESTAMP},
                "min_read_timestamp",
                expected_timestamp,
            ),
            (
                "max_staleness",
                _UNSET,
                {"max_staleness": _STALENESS_DURATION},
                "max_staleness",
                expected_duration,
            ),
            (
                "exact_staleness",
                _UNSET,
                {"exact_staleness": _STALENESS_DURATION},
                "exact_staleness",
                expected_duration,
            ),
            (
                "reset_to_strong",
                {"read_timestamp": _STALENESS_TIMESTAMP},
                None,
                "strong",
                True,
            ),
        ]
        for read_only in (False, True):
            for (
                label,
                initial_staleness,
                staleness_value,
                expected_field,
                expected_value,
            ) in cases:
                with self.subTest(read_only=read_only, label=label):
                    self._assert_read_staleness_wire_option(
                        read_only=read_only,
                        autocommit=True,
                        initial_staleness=initial_staleness,
                        staleness_value=staleness_value,
                        expected_field=expected_field,
                        expected_value=expected_value,
                    )

    def test_staleness_multi_use_read_only_wire_options(self) -> None:
        expected_timestamp = _make_timestamp_pb(_STALENESS_TIMESTAMP)
        expected_duration = _make_duration_pb(_STALENESS_DURATION)
        cases = [
            ("default_strong", _UNSET, _UNSET, "strong", True),
            ("assign_none_when_unset", _UNSET, None, "strong", True),
            (
                "read_timestamp",
                _UNSET,
                {"read_timestamp": _STALENESS_TIMESTAMP},
                "read_timestamp",
                expected_timestamp,
            ),
            (
                "exact_staleness",
                _UNSET,
                {"exact_staleness": _STALENESS_DURATION},
                "exact_staleness",
                expected_duration,
            ),
            (
                "reset_to_strong",
                {"read_timestamp": _STALENESS_TIMESTAMP},
                None,
                "strong",
                True,
            ),
        ]
        for (
            label,
            initial_staleness,
            staleness_value,
            expected_field,
            expected_value,
        ) in cases:
            with self.subTest(label=label):
                self._assert_read_staleness_wire_option(
                    read_only=True,
                    autocommit=False,
                    initial_staleness=initial_staleness,
                    staleness_value=staleness_value,
                    expected_field=expected_field,
                    expected_value=expected_value,
                )

    def test_staleness_multi_use_read_only_mid_transaction_guard(self) -> None:
        cases = [
            (
                "unset_to_value_then_commit",
                _UNSET,
                {"exact_staleness": _STALENESS_DURATION},
                "commit",
            ),
            (
                "value_to_none_then_rollback",
                {"read_timestamp": _STALENESS_TIMESTAMP},
                None,
                "rollback",
            ),
        ]
        for label, initial_staleness, updated_staleness, finish_method in cases:
            with self.subTest(label=label):
                database = self.create_database(pool=FixedSizePool(size=1))
                connection = Connection(self.instance, database, read_only=True)
                same_value = (
                    None if initial_staleness is _UNSET else dict(initial_staleness)
                )
                if initial_staleness is not _UNSET:
                    connection.staleness = initial_staleness
                try:
                    with connection.cursor() as cursor:
                        cursor.execute("select name from singers")
                        self.assertEqual(cursor.fetchall(), [("Some Singer",)])

                    request_count_before = len(self.spanner_service.requests)
                    with self.assertRaisesRegex(
                        ValueError, _STALENESS_ACTIVE_TRANSACTION_ERROR
                    ):
                        connection.staleness = updated_staleness
                    self.assertEqual(connection.staleness, same_value or {})

                    # Re-assigning an equal staleness value is a no-op with no RPCs.
                    connection.staleness = same_value
                    self.assertEqual(connection.staleness, same_value or {})
                    self.assertEqual(
                        len(self.spanner_service.requests), request_count_before
                    )

                    getattr(connection, finish_method)()
                    connection.staleness = updated_staleness
                    self.assertEqual(connection.staleness, updated_staleness or {})
                finally:
                    connection.close()
