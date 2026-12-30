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

"""End-to-end mockserver tests for Batch DML status and RPC error mapping."""

from contextlib import contextmanager
from types import SimpleNamespace
from unittest import mock

from google.api_core.exceptions import (
    AlreadyExists,
    InternalServerError,
    InvalidArgument,
    NotFound,
    PermissionDenied,
)
from google.protobuf import any_pb2
from google.protobuf.duration_pb2 import Duration
from google.rpc import code_pb2, status_pb2
from google.rpc.error_details_pb2 import ErrorInfo, RetryInfo
from grpc_status._common import code_to_grpc_status_code
from grpc_status.rpc_status import _Status

from google.cloud.spanner_dbapi import Connection, transaction_helper
from google.cloud.spanner_dbapi.batch_dml_executor import BatchMode
from google.cloud.spanner_dbapi.exceptions import (
    IntegrityError,
    OperationalError,
    ProgrammingError,
    RetryAborted,
)
from google.cloud.spanner_v1 import (
    CommitRequest,
    ExecuteBatchDmlRequest,
    RollbackRequest,
)
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_update_count,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer

_BATCH_INSERT_SQL = "INSERT INTO singers (id, name) VALUES (%s, %s)"
_BATCH_INSERT_PARAM_SQL = "INSERT INTO singers (id, name) VALUES (@a0, @a1)"
_FOLLOWUP_INSERT_SQL = "INSERT INTO singers (id, name) VALUES (3, 'Third Singer')"


def _pack_detail(message) -> any_pb2.Any:
    packed = any_pb2.Any()
    packed.Pack(message)
    return packed


def _make_batch_status(
    grpc_code: int,
    message: str,
    *,
    error_info: ErrorInfo = None,
    retry_info: RetryInfo = None,
) -> status_pb2.Status:
    details = []
    if retry_info is not None:
        details.append(_pack_detail(retry_info))
    if error_info is not None:
        details.append(_pack_detail(error_info))
    return status_pb2.Status(code=grpc_code, message=message, details=details)


def _make_rpc_error_status(
    grpc_code: int,
    message: str,
    *,
    error_info: ErrorInfo = None,
) -> _Status:
    details = [_pack_detail(error_info)] if error_info is not None else []
    error_status = status_pb2.Status(code=grpc_code, message=message, details=details)
    return _Status(
        code=code_to_grpc_status_code(error_status.code),
        details=error_status.message,
        trailing_metadata=(
            ("grpc-status-details-bin", error_status.SerializeToString()),
        ),
    )


class TestDbapiBatchDml(MockServerTestBase):
    def setUp(self):
        super().setUp()
        add_update_count(_BATCH_INSERT_PARAM_SQL, 1)
        add_update_count(_FOLLOWUP_INSERT_SQL, 1)

    def _open_connection(self, *, autocommit: bool = False) -> Connection:
        connection = Connection(self.instance, self.database)
        connection.autocommit = autocommit
        return connection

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

    def _execute_batch(self, connection: Connection, entry_point: str) -> None:
        with connection.cursor() as cursor:
            if entry_point == "executemany":
                cursor.executemany(
                    _BATCH_INSERT_SQL,
                    [(1, "Singer 1"), (2, "Singer 2")],
                )
            elif entry_point == "sql_run_batch":
                cursor.execute("START BATCH DML")
                cursor.execute(_FOLLOWUP_INSERT_SQL)
                cursor.execute("RUN BATCH")
            elif entry_point == "connection_run_batch":
                cursor.execute("START BATCH DML")
                cursor.execute(_FOLLOWUP_INSERT_SQL)
                connection.run_batch()
            else:
                raise ValueError(f"Unexpected entry point: {entry_point}")

    def test_batch_dml_status_maps_to_dbapi_errors_with_error_info(self):
        executemany_cases = (
            (code_pb2.ALREADY_EXISTS, IntegrityError, AlreadyExists, "DUP_KEY"),
            (code_pb2.INVALID_ARGUMENT, ProgrammingError, InvalidArgument, "BAD_SQL"),
            (
                code_pb2.INTERNAL,
                OperationalError,
                InternalServerError,
                "INTERNAL_ERROR",
            ),
            (code_pb2.NOT_FOUND, OperationalError, NotFound, "TABLE_NOT_FOUND"),
        )
        scenarios = [
            (entry_point, autocommit, case)
            for autocommit in (True, False)
            for entry_point in ("executemany",)
            for case in executemany_cases
        ] + [
            (entry_point, True, case)
            for entry_point in ("sql_run_batch", "connection_run_batch")
            for case in executemany_cases[:2]
        ]

        for entry_point, autocommit, (
            grpc_code,
            expected_error,
            expected_cause,
            reason,
        ) in scenarios:
            with self.subTest(
                entry_point=entry_point, autocommit=autocommit, grpc_code=grpc_code
            ):
                self.spanner_service.clear_results()
                self.spanner_service.clear_requests()
                add_update_count(_BATCH_INSERT_PARAM_SQL, 1)
                add_update_count(_FOLLOWUP_INSERT_SQL, 1)

                error_info = ErrorInfo(
                    reason=reason,
                    domain="spanner.googleapis.com",
                    metadata={"statement_index": "0"},
                )
                error_message = f"Batch failed: {reason}"
                self.spanner_service.add_batch_dml_response_status(
                    _make_batch_status(grpc_code, error_message, error_info=error_info)
                )

                connection = self._open_connection(autocommit=autocommit)
                try:
                    with self.assertRaises(expected_error) as raised:
                        self._execute_batch(connection, entry_point)
                    self.assertIs(connection._batch_mode, BatchMode.NONE)
                finally:
                    connection.close()

                error = raised.exception
                self.assertIn(error_message, str(error))
                self.assertEqual(str(error), str(error.__cause__))
                self.assertIsInstance(error.__cause__, expected_cause)
                self.assertEqual(error.reason, reason)
                self.assertEqual(error.domain, "spanner.googleapis.com")
                self.assertEqual(error.metadata, {"statement_index": "0"})
                self.assertEqual(error.details, [error_info])
                if autocommit:
                    self.assertEqual(len(self._requests_of_type(RollbackRequest)), 1)
                    self.assertEqual(len(self._requests_of_type(CommitRequest)), 0)

    def test_batch_dml_rpc_error_translates_across_entry_points(self):
        entry_points = ("executemany", "sql_run_batch", "connection_run_batch")
        for autocommit in (True, False):
            for entry_point in entry_points:
                with self.subTest(autocommit=autocommit, entry_point=entry_point):
                    self.spanner_service.clear_results()
                    self.spanner_service.clear_requests()
                    add_update_count(_BATCH_INSERT_PARAM_SQL, 1)
                    add_update_count(_FOLLOWUP_INSERT_SQL, 1)

                    error_info = ErrorInfo(
                        reason="DUP_KEY",
                        domain="spanner.googleapis.com",
                        metadata={"table": "singers"},
                    )
                    rpc_error = _make_rpc_error_status(
                        code_pb2.ALREADY_EXISTS,
                        "Duplicate primary key on RPC",
                        error_info=error_info,
                    )

                    connection = self._open_connection(autocommit=autocommit)
                    try:
                        if not autocommit:
                            with connection.cursor() as cursor:
                                cursor.execute(_FOLLOWUP_INSERT_SQL)
                        add_error(SpannerServicer.ExecuteBatchDml.__name__, rpc_error)
                        with self.assertRaises(IntegrityError) as raised:
                            self._execute_batch(connection, entry_point)
                        self.assertIs(connection._batch_mode, BatchMode.NONE)
                    finally:
                        connection.close()

                    error = raised.exception
                    self.assertIn("Duplicate primary key on RPC", str(error))
                    self.assertEqual(str(error), str(error.__cause__))
                    self.assertIsInstance(error.__cause__, AlreadyExists)
                    self.assertEqual(error.reason, "DUP_KEY")
                    self.assertEqual(error.domain, "spanner.googleapis.com")
                    self.assertEqual(error.metadata, {"table": "singers"})
                    self.assertEqual(error.details, [error_info])

    def test_batch_dml_deferred_commit_error_translates_across_entry_points(self):
        entry_points = ("executemany", "sql_run_batch", "connection_run_batch")
        for entry_point in entry_points:
            with self.subTest(entry_point=entry_point):
                self.spanner_service.clear_results()
                self.spanner_service.clear_requests()
                add_update_count(_BATCH_INSERT_PARAM_SQL, 1)
                add_update_count(_FOLLOWUP_INSERT_SQL, 1)

                error_info = ErrorInfo(
                    reason="UNIQUE_VIOLATION",
                    domain="spanner.googleapis.com",
                    metadata={"index": "singers_pk"},
                )
                add_error(
                    SpannerServicer.Commit.__name__,
                    _make_rpc_error_status(
                        code_pb2.ALREADY_EXISTS,
                        "Deferred duplicate key on commit",
                        error_info=error_info,
                    ),
                )

                connection = self._open_connection(autocommit=True)
                try:
                    with self.assertRaises(IntegrityError) as raised:
                        self._execute_batch(connection, entry_point)
                    self.assertIs(connection._batch_mode, BatchMode.NONE)
                finally:
                    connection.close()

                error = raised.exception
                self.assertIn("Deferred duplicate key on commit", str(error))
                self.assertEqual(str(error), str(error.__cause__))
                self.assertIsInstance(error.__cause__, AlreadyExists)
                self.assertEqual(error.reason, "UNIQUE_VIOLATION")
                self.assertEqual(error.domain, "spanner.googleapis.com")
                self.assertEqual(error.metadata, {"index": "singers_pk"})
                self.assertEqual(error.details, [error_info])
                self.assertEqual(len(self._requests_of_type(ExecuteBatchDmlRequest)), 1)
                self.assertEqual(len(self._requests_of_type(CommitRequest)), 1)

    def test_batch_dml_non_translatable_rpc_error_propagates_raw(self):
        entry_points = ("executemany", "sql_run_batch", "connection_run_batch")
        for entry_point in entry_points:
            with self.subTest(entry_point=entry_point):
                self.spanner_service.clear_results()
                self.spanner_service.clear_requests()
                add_update_count(_BATCH_INSERT_PARAM_SQL, 1)
                add_update_count(_FOLLOWUP_INSERT_SQL, 1)

                add_error(
                    SpannerServicer.ExecuteBatchDml.__name__,
                    _make_rpc_error_status(
                        code_pb2.PERMISSION_DENIED, "Permission denied on batch DML"
                    ),
                )

                connection = self._open_connection(autocommit=True)
                try:
                    with self.assertRaises(PermissionDenied) as raised:
                        self._execute_batch(connection, entry_point)
                    self.assertIs(connection._batch_mode, BatchMode.NONE)
                finally:
                    connection.close()

                self.assertIn("Permission denied on batch DML", str(raised.exception))

    def test_executemany_rowcount_mismatch_on_replay_raises_retry_aborted(self):
        connection = self._open_connection(autocommit=False)
        try:
            with self._patch_retry_sleep():
                with connection.cursor() as cursor:
                    cursor.executemany(
                        _BATCH_INSERT_SQL,
                        [(1, "Singer 1"), (2, "Singer 2")],
                    )
                    self.assertEqual(cursor.rowcount, 2)

                add_update_count(_BATCH_INSERT_PARAM_SQL, 2)
                add_error(SpannerServicer.Commit.__name__, aborted_status())
                with self.assertRaises(RetryAborted):
                    connection.commit()
        finally:
            connection.close()

    def test_executemany_caught_status_error_replays_and_commits_on_abort(self):
        error_info = ErrorInfo(reason="DUP_KEY", domain="spanner.googleapis.com")
        duplicate_status = _make_batch_status(
            code_pb2.ALREADY_EXISTS,
            "Duplicate primary key",
            error_info=error_info,
        )
        self.spanner_service.add_batch_dml_response_status(duplicate_status)
        self.spanner_service.add_batch_dml_response_status(duplicate_status)
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        connection = self._open_connection(autocommit=False)
        try:
            with self._patch_retry_sleep():
                with connection.cursor() as cursor:
                    with self.assertRaises(IntegrityError) as raised:
                        cursor.executemany(
                            _BATCH_INSERT_SQL,
                            [(1, "Singer 1"), (2, "Singer 2")],
                        )
                    self.assertIsInstance(raised.exception.__cause__, AlreadyExists)
                    cursor.execute(_FOLLOWUP_INSERT_SQL)
                connection.commit()
        finally:
            connection.close()

        self.assertEqual(len(self._requests_of_type(ExecuteBatchDmlRequest)), 2)
        self.assertEqual(len(self._requests_of_type(CommitRequest)), 2)

    def test_executemany_caught_status_error_raises_retry_aborted_when_status_code_changes(
        self,
    ):
        self.spanner_service.add_batch_dml_response_status(
            _make_batch_status(code_pb2.ALREADY_EXISTS, "same message")
        )
        self.spanner_service.add_batch_dml_response_status(
            _make_batch_status(code_pb2.INVALID_ARGUMENT, "same message")
        )
        add_error(SpannerServicer.Commit.__name__, aborted_status())

        connection = self._open_connection(autocommit=False)
        try:
            with self._patch_retry_sleep():
                with connection.cursor() as cursor:
                    with self.assertRaises(IntegrityError):
                        cursor.executemany(
                            _BATCH_INSERT_SQL,
                            [(1, "Singer 1"), (2, "Singer 2")],
                        )
                    cursor.execute(_FOLLOWUP_INSERT_SQL)
                with self.assertRaises(RetryAborted):
                    connection.commit()
        finally:
            connection.close()

    def test_executemany_aborted_status_with_retry_info_and_error_info_retries(self):
        retry_info = RetryInfo(retry_delay=Duration(seconds=0, nanos=20_000_000))
        error_info = ErrorInfo(
            reason="TXN_ABORTED",
            domain="spanner.googleapis.com",
        )
        self.spanner_service.add_batch_dml_response_status(
            _make_batch_status(
                code_pb2.ABORTED,
                "Transaction aborted in batch",
                error_info=error_info,
                retry_info=retry_info,
            )
        )

        connection = self._open_connection(autocommit=False)
        try:
            with self._patch_retry_sleep() as sleep_mock:
                with connection.cursor() as cursor:
                    cursor.executemany(
                        _BATCH_INSERT_SQL,
                        [(1, "Singer 1"), (2, "Singer 2")],
                    )
                    self.assertEqual(cursor.rowcount, 2)
                connection.commit()
        finally:
            connection.close()

        sleep_mock.assert_called_once_with(0.02)
        self.assertEqual(len(self._requests_of_type(ExecuteBatchDmlRequest)), 2)
