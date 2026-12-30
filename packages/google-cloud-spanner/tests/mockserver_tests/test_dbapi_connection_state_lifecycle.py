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

"""End-to-end MockServer tests for DB-API ConnectionState lifecycle wiring."""

import gzip
import os
import re
from contextlib import contextmanager
from unittest import mock

from google.api_core.exceptions import (
    DeadlineExceeded,
    InternalServerError,
    InvalidArgument,
)

from google.cloud.spanner_admin_database_v1.types import UpdateDatabaseDdlRequest
from google.cloud.spanner_dbapi import _helpers
from google.cloud.spanner_dbapi._connection_state import ConnectionStateType
from google.cloud.spanner_dbapi._connection_state.connection_properties import (
    AUTO_PARTITION_MODE,
    DATA_BOOST_ENABLED,
    STATEMENT_TAG,
    create_initial_connection_state,
)
from google.cloud.spanner_dbapi.checksum import RETRY_ABORTED_ERROR
from google.cloud.spanner_dbapi.connection import Connection
from google.cloud.spanner_dbapi.exceptions import (
    OperationalError,
    ProgrammingError,
    RetryAborted,
)
from google.cloud.spanner_dbapi.parse_utils import classify_statement
from google.cloud.spanner_dbapi.parsed_statement import Statement
from google.cloud.spanner_v1 import (
    CommitRequest,
    ExecuteBatchDmlRequest,
    ExecuteSqlRequest,
    PartitionQueryRequest,
    TypeCode,
)
from google.cloud.spanner_v1.types import spanner as spanner_types
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    aborted_status,
    add_error,
    add_execute_streaming_sql_error,
    add_multi_column_result,
    add_select1_result,
    add_single_result,
    add_update_count,
    deadline_exceeded_status,
    internal_server_error_status,
    invalid_argument_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer

_DDL_SQL = "CREATE TABLE Singers (SingerId INT64 NOT NULL) PRIMARY KEY (SingerId)"
_INSERT_SQL = "insert into singers (id, name) values (1, 'Alice')"
_UPDATE_SQL = "update singers set name = 'Updated' where id = 1"
_SELECT_SQL = "select name from singers where id = 1"
_PARAM_SELECT_SQL = "select @a0"
_PARTITION_SQL = "SELECT name FROM users WHERE active = true"


def _stage_transactional_and_local_properties(connection: Connection) -> None:
    connection._set_property(DATA_BOOST_ENABLED, True)
    connection._connection_state.set_local_value(
        AUTO_PARTITION_MODE, True, in_transaction=True
    )


class TestDbapiConnectionStateLifecycle(MockServerTestBase):
    """End-to-end lifecycle tests using the default multiplexed session path."""

    def setUp(self):
        super().setUp()
        add_select1_result()
        add_update_count(_INSERT_SQL, 1)
        add_update_count(_UPDATE_SQL, 1)
        add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Alice",), ("Bob",)])
        add_single_result(_PARAM_SELECT_SQL, "col", TypeCode.INT64, [("1",)])

    def _new_connection(
        self,
        *,
        transactional: bool = False,
        autocommit: bool = False,
        read_only: bool = False,
        with_database: bool = True,
    ) -> Connection:
        database = self.database if with_database else None
        connection = Connection(self.instance, database, read_only=read_only)
        if transactional:
            connection._connection_state = create_initial_connection_state(
                default_type=ConnectionStateType.TRANSACTIONAL
            )
        connection.autocommit = autocommit
        return connection

    @contextmanager
    def _open_connection(
        self,
        *,
        transactional: bool = False,
        autocommit: bool = False,
        read_only: bool = False,
        with_database: bool = True,
    ):
        connection = self._new_connection(
            transactional=transactional,
            autocommit=autocommit,
            read_only=read_only,
            with_database=with_database,
        )
        try:
            yield connection
        finally:
            connection.close()

    @contextmanager
    def _observe_requests(self, servicer, request_types, callback):
        class _ObservingRequestList(list):
            def append(self, request):
                if isinstance(request, request_types):
                    callback(request)
                super().append(request)

        original_requests = servicer._requests
        observed_list = _ObservingRequestList(original_requests)
        servicer._requests = observed_list
        try:
            yield
        finally:
            original_requests[:] = observed_list
            servicer._requests = original_requests

    def _register_partition_fixture(self) -> None:
        partition_response = spanner_types.PartitionResponse()
        partition_response.partitions.extend(
            [spanner_types.Partition(partition_token=b"partition-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(
            _PARTITION_SQL, partition_response
        )
        add_single_result(_PARTITION_SQL, "name", TypeCode.STRING, [("Alice",)])

    def test_commit_read_write_transaction_promotes_staged_and_clears_local(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.commit()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_sql_commit_promotes_staged_and_preserves_statement_scope(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                connection._connection_state.set_statement_scoped_value(
                    STATEMENT_TAG, "preserved-tag"
                )
                cursor.execute("COMMIT")

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))
            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

    def test_commit_read_only_transaction_promotes_staged_and_clears_local(self):
        with self._open_connection(transactional=True, read_only=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            connection.commit()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_commit_empty_transaction_promotes_staged_and_clears_local(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            connection.commit()

            self.assertEqual(
                [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, CommitRequest)
                ],
                [],
            )
            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_commit_non_retryable_error_rolls_back_staged_and_local(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            add_error(SpannerServicer.Commit.__name__, deadline_exceeded_status())

            with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded."):
                connection.commit()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_commit_ddl_failure_rolls_back_staged_and_local(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
            self.database_admin_service.add_error(invalid_argument_status())

            with self.assertRaisesRegex(InvalidArgument, "Invalid argument."):
                connection.commit()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_commit_aborted_retry_preserves_staged_and_local_until_final_commit(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            add_error(SpannerServicer.Commit.__name__, aborted_status())

            observed_states = []

            def _record_state(request):
                label = "commit" if isinstance(request, CommitRequest) else "execute"
                observed_states.append(
                    (
                        label,
                        connection._connection_state.has_transactional_changes(),
                        connection._get_property(DATA_BOOST_ENABLED),
                        connection._get_property(AUTO_PARTITION_MODE),
                    )
                )

            with self._observe_requests(
                self.spanner_service,
                (ExecuteSqlRequest, CommitRequest),
                _record_state,
            ):
                connection.commit()

            self.assertEqual(
                observed_states,
                [
                    ("commit", True, True, True),
                    ("execute", True, True, True),
                    ("commit", True, True, True),
                ],
            )
            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_commit_retry_aborted_rolls_back_staged_and_local(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.executemany(_INSERT_SQL, [()])
                cursor.execute(_UPDATE_SQL)

            add_error(SpannerServicer.Commit.__name__, aborted_status())
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                internal_server_error_status("unexpected replay failure"),
            )

            with self.assertRaisesRegex(RetryAborted, re.escape(RETRY_ABORTED_ERROR)):
                connection.commit()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_commit_on_already_aborted_transaction_keeps_state_until_rollback(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchall(), [("Alice",), ("Bob",)])

                add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Changed",)])
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    aborted_status(),
                )
                with self.assertRaisesRegex(
                    RetryAborted, re.escape(RETRY_ABORTED_ERROR)
                ):
                    cursor.execute(_UPDATE_SQL)

            with self.assertRaisesRegex(
                OperationalError,
                "This transaction has already been aborted.",
            ):
                connection.commit()

            self.assertTrue(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertTrue(connection._get_property(AUTO_PARTITION_MODE))

            connection.rollback()
            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_rollback_read_write_transaction_discards_staged_and_local(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            connection.rollback()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_rollback_read_only_transaction_discards_staged_and_local(self):
        with self._open_connection(transactional=True, read_only=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            connection.rollback()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_rollback_empty_transaction_discards_staged_and_local(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            connection.rollback()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_rollback_discards_staged_properties_when_backend_rollback_fails(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            add_error(
                SpannerServicer.Rollback.__name__,
                internal_server_error_status("rollback failed"),
            )

            with self.assertRaisesRegex(InternalServerError, "rollback failed"):
                connection.rollback()

            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_close_discards_staged_and_local_properties(self):
        connection = self._new_connection(transactional=True)
        try:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
        finally:
            connection.close()

        self.assertTrue(connection.is_closed)
        self.assertFalse(connection._connection_state.has_transactional_changes())
        self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
        self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_close_discards_staged_properties_when_backend_rollback_fails(self):
        connection = self._new_connection(transactional=True)
        _stage_transactional_and_local_properties(connection)
        with connection.cursor() as cursor:
            cursor.execute(_UPDATE_SQL)
        add_error(
            SpannerServicer.Rollback.__name__,
            internal_server_error_status("close rollback failed"),
        )

        with self.assertRaisesRegex(InternalServerError, "close rollback failed"):
            connection.close()

        self.assertTrue(connection.is_closed)
        self.assertFalse(connection._connection_state.has_transactional_changes())
        self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
        self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_context_manager_normal_exit_commits_staged_properties(self):
        connection = self._new_connection(transactional=True)
        with connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)

        self.assertTrue(connection.is_closed)
        self.assertFalse(connection._connection_state.has_transactional_changes())
        self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
        self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_context_manager_exception_rolls_back_staged_properties(self):
        connection = self._new_connection(transactional=True)
        with self.assertRaisesRegex(RuntimeError, "application failure"):
            with connection:
                _stage_transactional_and_local_properties(connection)
                with connection.cursor() as cursor:
                    cursor.execute(_UPDATE_SQL)
                raise RuntimeError("application failure")

        self.assertTrue(connection.is_closed)
        self.assertFalse(connection._connection_state.has_transactional_changes())
        self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
        self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_autocommit_true_commits_staged_and_local_properties_without_begin(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)

            connection.autocommit = True

            self.assertTrue(connection.autocommit)
            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_autocommit_true_preserves_staged_properties_during_explicit_begin(self):
        with self._open_connection(transactional=True) as connection:
            connection.begin()
            _stage_transactional_and_local_properties(connection)

            connection.autocommit = True

            self.assertTrue(connection.autocommit)
            self.assertTrue(connection._is_in_transaction)
            self.assertTrue(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertTrue(connection._get_property(AUTO_PARTITION_MODE))

            connection.rollback()
            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def _assert_execute_adopts_and_clears_statement_scope(
        self, *, autocommit: bool, sql: str, servicer, request_type, tag: str
    ) -> None:
        with self._open_connection(autocommit=autocommit) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(STATEMENT_TAG, tag)
            with self._observe_requests(
                servicer,
                request_type,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    cursor.execute(sql)

            self.assertEqual(observed_tags, [tag])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_execute_autocommit_query_adopts_and_clears_statement_scope(self):
        self._assert_execute_adopts_and_clears_statement_scope(
            autocommit=True,
            sql="SELECT 1",
            servicer=self.spanner_service,
            request_type=ExecuteSqlRequest,
            tag="query-tag",
        )

    def test_execute_rw_dml_adopts_and_clears_statement_scope(self):
        self._assert_execute_adopts_and_clears_statement_scope(
            autocommit=False,
            sql=_UPDATE_SQL,
            servicer=self.spanner_service,
            request_type=ExecuteSqlRequest,
            tag="dml-tag",
        )

    def test_execute_autocommit_ddl_adopts_and_clears_statement_scope(self):
        self._assert_execute_adopts_and_clears_statement_scope(
            autocommit=True,
            sql=_DDL_SQL,
            servicer=self.database_admin_service,
            request_type=UpdateDatabaseDdlRequest,
            tag="ddl-tag",
        )

    def test_execute_autocommit_ddl_clears_statement_scope_on_server_error(self):
        with self._open_connection(autocommit=True) as connection:
            self.database_admin_service.add_error(invalid_argument_status())
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-ddl-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaises(ProgrammingError) as raised:
                    cursor.execute(_DDL_SQL)

            self.assertIsInstance(raised.exception.__cause__, InvalidArgument)
            self.assertIn("Invalid argument.", str(raised.exception.__cause__))
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_execute_autocommit_mixed_ddl_and_dml_preserves_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(
                    ValueError, "Only DDL statements may be batched."
                ):
                    cursor.execute(f"{_DDL_SQL}; {_INSERT_SQL}")

            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

    def test_run_prior_ddl_statements_adopts_and_clears_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            observed_tags = []
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "prior-ddl-tag"
            )
            with self._observe_requests(
                self.database_admin_service,
                UpdateDatabaseDdlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                connection.run_prior_DDL_statements()

            self.assertEqual(observed_tags, ["prior-ddl-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_prior_ddl_statements_empty_preserves_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            requests_before = len(self.database_admin_service._requests)
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            connection.run_prior_DDL_statements()

            self.assertEqual(
                self.database_admin_service._requests[requests_before:], []
            )
            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

    def test_run_prior_ddl_statements_inside_query_keeps_outer_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            observed_ddl_tags = []
            observed_sql_tags = []
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
                connection._connection_state.set_statement_scoped_value(
                    STATEMENT_TAG, "outer-tag"
                )
                with (
                    self._observe_requests(
                        self.database_admin_service,
                        UpdateDatabaseDdlRequest,
                        lambda _request: observed_ddl_tags.append(
                            connection._get_property(STATEMENT_TAG)
                        ),
                    ),
                    self._observe_requests(
                        self.spanner_service,
                        ExecuteSqlRequest,
                        lambda _request: observed_sql_tags.append(
                            connection._get_property(STATEMENT_TAG)
                        ),
                    ),
                ):
                    cursor.execute(_SELECT_SQL)
                    self.assertEqual(cursor.fetchall(), [("Alice",), ("Bob",)])

            self.assertEqual(observed_ddl_tags, ["outer-tag"])
            self.assertEqual(observed_sql_tags, ["outer-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_commit_isolates_prior_ddl_flush_from_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            observed_tags = []
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with self._observe_requests(
                self.database_admin_service,
                UpdateDatabaseDdlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                connection.commit()

            self.assertEqual(observed_tags, [None])
            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_start_batch_ddl_isolates_prior_ddl_flush_from_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            observed_tags = []
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with self._observe_requests(
                self.database_admin_service,
                UpdateDatabaseDdlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                connection.start_batch_ddl()

            self.assertTrue(connection.is_ddl_batch_active)
            self.assertEqual(observed_tags, [None])
            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_execute_read_only_ddl_routes_to_dql_and_clears_statement_scope(self):
        with self._open_connection(read_only=True, autocommit=False) as connection:
            observed_tags = []
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "ro-ddl-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteSqlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    with self.assertRaises(ProgrammingError) as raised:
                        cursor.execute(_DDL_SQL)

            self.assertIsInstance(raised.exception.__cause__, InvalidArgument)
            self.assertEqual(connection._ddl_statements, [])
            self.assertEqual(observed_tags, ["ro-ddl-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_statement_adopts_and_clears_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            observed_tags = []
            transaction = connection.transaction_checkout()
            original_execute_sql = transaction.execute_sql

            def _record_and_execute_sql(*args, **kwargs):
                observed_tags.append(connection._get_property(STATEMENT_TAG))
                return original_execute_sql(*args, **kwargs)

            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "direct-tag"
            )
            with mock.patch.object(
                transaction, "execute_sql", side_effect=_record_and_execute_sql
            ):
                result_stream = connection.run_statement(Statement("SELECT 1"))

            self.assertEqual(observed_tags, ["direct-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))
            self.assertEqual(list(result_stream), [[1]])

    def test_run_statement_clears_statement_scope_on_error(self):
        with self._open_connection(with_database=False) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-direct-tag"
            )
            with self.assertRaisesRegex(
                ValueError, "Database needs to be passed for this operation"
            ):
                connection.run_statement(Statement("SELECT 1"))

            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_statement_clears_statement_scope_on_execute_error(self):
        with self._open_connection(autocommit=False) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-execute-tag"
            )
            with self.assertRaisesRegex(ValueError, "Unknown type:"):
                connection.run_statement(Statement(_PARAM_SELECT_SQL, {"a0": object()}))

            self.assertIsNotNone(connection._transaction)
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_validate_isolates_and_preserves_user_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteSqlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                connection.validate()

            self.assertEqual(observed_tags, [None])
            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_validate_preserves_user_statement_scope_on_error(self):
        with self._open_connection(autocommit=True) as connection:
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with self.assertRaisesRegex(InvalidArgument, "Invalid argument."):
                connection.validate()

            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_execute_clears_statement_scope_on_server_error(self):
        with self._open_connection(autocommit=True) as connection:
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaises(ProgrammingError) as raised:
                    cursor.execute("SELECT 1")

            self.assertIsInstance(raised.exception.__cause__, InvalidArgument)
            self.assertIn("Invalid argument.", str(raised.exception.__cause__))
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_client_side_statements_preserve_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with connection.cursor() as cursor:
                for sql in (
                    "SET DATA_BOOST_ENABLED = TRUE",
                    "SHOW VARIABLE DATA_BOOST_ENABLED",
                    "BEGIN",
                    "START BATCH DML",
                    "ABORT BATCH",
                    "ROLLBACK",
                ):
                    cursor.execute(sql)
                    self.assertEqual(
                        connection._get_property(STATEMENT_TAG), "preserved-tag", sql
                    )

    def test_buffered_ddl_and_dml_preserve_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
                self.assertEqual(
                    connection._get_property(STATEMENT_TAG), "preserved-tag"
                )
                cursor.execute("START BATCH DML")
                cursor.execute(_INSERT_SQL)
                self.assertEqual(
                    connection._get_property(STATEMENT_TAG), "preserved-tag"
                )

    def test_run_batch_via_sql_adopts_and_clears_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DML")
                cursor.execute(_INSERT_SQL)
                connection._connection_state.set_statement_scoped_value(
                    STATEMENT_TAG, "batch-tag"
                )
                with self._observe_requests(
                    self.spanner_service,
                    ExecuteBatchDmlRequest,
                    lambda _request: observed_tags.append(
                        connection._get_property(STATEMENT_TAG)
                    ),
                ):
                    cursor.execute("RUN BATCH")

            self.assertEqual(observed_tags, ["batch-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_batch_programmatic_adopts_and_clears_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DML")
                cursor.execute(_INSERT_SQL)
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "batch-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteBatchDmlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                connection.run_batch()

            self.assertEqual(observed_tags, ["batch-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_batch_without_active_batch_preserves_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with self.assertRaisesRegex(
                ProgrammingError, "Cannot run a batch when the BatchMode is not set"
            ):
                connection.run_batch()
            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

    def test_run_batch_clears_statement_scope_on_server_error(self):
        with self._open_connection(autocommit=True) as connection:
            with connection.cursor() as cursor:
                cursor.execute("START BATCH DML")
                cursor.execute(_INSERT_SQL)
            add_error(
                SpannerServicer.ExecuteBatchDml.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-batch-tag"
            )
            with self.assertRaisesRegex(
                ProgrammingError, "Invalid argument."
            ) as raised:
                connection.run_batch()

            self.assertIsInstance(raised.exception.__cause__, InvalidArgument)

            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_start_batch_ddl_rejects_pending_transactional_and_local_changes(self):
        cases = (
            (
                "transactional",
                True,
                DATA_BOOST_ENABLED,
                lambda connection: connection._set_property(DATA_BOOST_ENABLED, True),
            ),
            (
                "local",
                False,
                AUTO_PARTITION_MODE,
                lambda connection: connection._connection_state.set_local_value(
                    AUTO_PARTITION_MODE, True, in_transaction=True
                ),
            ),
        )
        for case_name, transactional, connection_property, stage_change in cases:
            with self.subTest(case=case_name):
                with self._open_connection(
                    transactional=transactional, autocommit=False
                ) as connection:
                    with connection.cursor() as cursor:
                        cursor.execute(_DDL_SQL)
                    stage_change(connection)
                    requests_before = len(self.database_admin_service._requests)

                    with self.assertRaisesRegex(
                        ProgrammingError,
                        "Cannot start a DDL batch while a transaction is active",
                    ):
                        connection.start_batch_ddl()

                    self.assertFalse(connection.is_ddl_batch_active)
                    self.assertEqual(
                        self.database_admin_service._requests[requests_before:], []
                    )
                    self.assertEqual(connection._ddl_statements, [_DDL_SQL])
                    self.assertTrue(connection._get_property(connection_property))

                    connection.rollback()
                    self.assertFalse(connection._get_property(connection_property))
                    connection.start_batch_ddl()
                    self.assertTrue(connection.is_ddl_batch_active)

    def test_start_batch_ddl_allows_non_transactional_change_and_statement_override(
        self,
    ):
        with self._open_connection(transactional=False, autocommit=False) as connection:
            connection._set_property(DATA_BOOST_ENABLED, True)
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            connection.start_batch_ddl()

            self.assertTrue(connection.is_ddl_batch_active)
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

    def test_run_batch_ddl_adopts_and_clears_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            connection.start_batch_ddl()
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "ddl-batch-tag"
            )
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
            self.assertEqual(connection._get_property(STATEMENT_TAG), "ddl-batch-tag")

            with self._observe_requests(
                self.database_admin_service,
                UpdateDatabaseDdlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                connection.run_batch()

            self.assertEqual(observed_tags, ["ddl-batch-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_batch_ddl_clears_statement_scope_on_server_error(self):
        with self._open_connection(autocommit=True) as connection:
            connection.start_batch_ddl()
            with connection.cursor() as cursor:
                cursor.execute(_DDL_SQL)
            self.database_admin_service.add_error(invalid_argument_status())
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-ddl-batch-tag"
            )
            with self.assertRaisesRegex(
                ProgrammingError, "Invalid argument."
            ) as raised:
                connection.run_batch()

            self.assertIsInstance(raised.exception.__cause__, InvalidArgument)
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_ddl_batch_rejected_executemany_and_snapshot_preserve_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            connection.start_batch_ddl()
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(
                    ProgrammingError,
                    r"Only DDL statements are allowed in batch DDL mode\.",
                ):
                    cursor.executemany("SELECT %s", [(1,)])
                self.assertEqual(
                    connection._get_property(STATEMENT_TAG), "preserved-tag"
                )

                with self.assertRaisesRegex(
                    ProgrammingError,
                    r"Executing queries is not allowed while a DDL batch is active\.",
                ):
                    cursor.run_sql_in_snapshot("SELECT 1")
                self.assertEqual(
                    connection._get_property(STATEMENT_TAG), "preserved-tag"
                )

    def test_partition_query_adopts_and_clears_statement_scope(self):
        self._register_partition_fixture()
        with self._open_connection(read_only=True, autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "partition-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                PartitionQueryRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                partition_ids = connection.partition_query(
                    classify_statement(f"PARTITION {_PARTITION_SQL}")
                )

            self.assertEqual(len(partition_ids), 1)
            self.assertEqual(observed_tags, ["partition-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_partition_clears_statement_scope_and_streams_rows(self):
        self._register_partition_fixture()
        with self._open_connection(read_only=True, autocommit=True) as connection:
            partition_ids = connection.partition_query(
                classify_statement(f"PARTITION {_PARTITION_SQL}")
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "run-partition-tag"
            )
            result_stream = connection.run_partition(partition_ids[0])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))
            self.assertEqual(list(result_stream), [["Alice"]])

    def test_run_partitioned_query_adopts_and_clears_statement_scope(self):
        self._register_partition_fixture()
        with self._open_connection(read_only=True, autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "run-partitioned-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                PartitionQueryRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                merged = connection.run_partitioned_query(
                    classify_statement(f"RUN PARTITIONED QUERY {_PARTITION_SQL}")
                )
                self.assertEqual(list(merged), [["Alice"]])

            self.assertEqual(observed_tags, ["run-partitioned-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_execute_auto_partition_query_adopts_and_clears_statement_scope(self):
        self._register_partition_fixture()
        with self._open_connection(read_only=True, autocommit=True) as connection:
            connection.auto_partition_mode = True
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "auto-partition-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                PartitionQueryRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    cursor.execute(_PARTITION_SQL)
                    self.assertEqual(cursor.fetchall(), [["Alice"]])

            self.assertEqual(observed_tags, ["auto-partition-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_partition_precondition_failures_preserve_statement_scope(self):
        with self._open_connection(autocommit=False) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with self.assertRaisesRegex(
                ProgrammingError, "Partitioned query is not supported"
            ):
                connection.partition_query(
                    classify_statement(f"PARTITION {_PARTITION_SQL}")
                )
            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

            with self.assertRaisesRegex(
                ProgrammingError, "Partitioned query is not supported"
            ):
                connection.run_partitioned_query(
                    classify_statement(f"RUN PARTITIONED QUERY {_PARTITION_SQL}")
                )
            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

            with self.assertRaisesRegex(gzip.BadGzipFile, "Not a gzipped file"):
                connection.run_partition("AAAA")
            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

    def test_executemany_dml_batch_adopts_and_clears_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "batch-dml-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteBatchDmlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    cursor.executemany(_INSERT_SQL, [(), ()])

            self.assertEqual(observed_tags, ["batch-dml-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_executemany_dml_batch_clears_statement_scope_on_server_error(self):
        with self._open_connection(autocommit=True) as connection:
            add_error(
                SpannerServicer.ExecuteBatchDml.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-executemany-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaises(ProgrammingError) as raised:
                    cursor.executemany(_INSERT_SQL, [(), ()])

            self.assertIsInstance(raised.exception.__cause__, InvalidArgument)
            self.assertIn("Invalid argument.", str(raised.exception.__cause__))
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_executemany_query_preserves_statement_scope_across_iterations(self):
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "query-many-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteSqlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    cursor.executemany("SELECT %s", [(1,), (2,)])

            self.assertEqual(observed_tags, ["query-many-tag", "query-many-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_executemany_rejected_statements_preserve_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(
                    ProgrammingError,
                    r"Executing DDL statements with executemany\(\) method is not allowed.",
                ):
                    cursor.executemany(_DDL_SQL, [()])
                self.assertEqual(
                    connection._get_property(STATEMENT_TAG), "preserved-tag"
                )

                with self.assertRaisesRegex(
                    ProgrammingError,
                    r"with executemany\(\) method is not allowed.",
                ):
                    cursor.executemany("SHOW VARIABLE DATA_BOOST_ENABLED", [()])
                self.assertEqual(
                    connection._get_property(STATEMENT_TAG), "preserved-tag"
                )

    def test_run_sql_in_snapshot_adopts_and_clears_statement_scope(self):
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "snapshot-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteSqlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    rows = cursor.run_sql_in_snapshot("SELECT 1")

            self.assertEqual(rows, [[1]])
            self.assertEqual(observed_tags, ["snapshot-tag"])
            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_sql_in_snapshot_clears_statement_scope_on_server_error(self):
        with self._open_connection(autocommit=True) as connection:
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "failing-snapshot-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(InvalidArgument, "Invalid argument."):
                    cursor.run_sql_in_snapshot("SELECT 1")

            self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_sql_in_snapshot_without_database_preserves_statement_scope(self):
        with self._open_connection(with_database=False) as connection:
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "preserved-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(
                    ValueError, "Database needs to be passed for this operation"
                ):
                    cursor.run_sql_in_snapshot("SELECT 1")

            self.assertEqual(connection._get_property(STATEMENT_TAG), "preserved-tag")

    def test_list_tables_isolates_and_preserves_user_statement_scope(self):
        add_single_result(
            _helpers.SQL_LIST_TABLES_AND_VIEWS,
            "table_name",
            TypeCode.STRING,
            [("Singers",)],
        )
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteSqlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    self.assertEqual(cursor.list_tables(), [["Singers"]])

            self.assertEqual(observed_tags, [None])
            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_list_tables_preserves_user_statement_scope_on_error(self):
        with self._open_connection(autocommit=True) as connection:
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(InvalidArgument, "Invalid argument."):
                    cursor.list_tables()

            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_get_table_column_schema_isolates_and_preserves_user_statement_scope(self):
        add_multi_column_result(
            _helpers.SQL_GET_TABLE_COLUMN_SCHEMA,
            [
                ("column_name", TypeCode.STRING),
                ("is_nullable", TypeCode.STRING),
                ("spanner_type", TypeCode.STRING),
            ],
            [("SingerId", "NO", "INT64")],
        )
        with self._open_connection(autocommit=True) as connection:
            observed_tags = []
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with self._observe_requests(
                self.spanner_service,
                ExecuteSqlRequest,
                lambda _request: observed_tags.append(
                    connection._get_property(STATEMENT_TAG)
                ),
            ):
                with connection.cursor() as cursor:
                    schema = cursor.get_table_column_schema("Singers")
                    self.assertIn("SingerId", schema)

            self.assertEqual(observed_tags, [None])
            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_get_table_column_schema_preserves_user_statement_scope_on_error(self):
        with self._open_connection(autocommit=True) as connection:
            add_error(
                SpannerServicer.ExecuteStreamingSql.__name__,
                invalid_argument_status(),
            )
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "user-tag"
            )
            with connection.cursor() as cursor:
                with self.assertRaisesRegex(InvalidArgument, "Invalid argument."):
                    cursor.get_table_column_schema("Singers")

            self.assertEqual(connection._get_property(STATEMENT_TAG), "user-tag")

    def test_execute_aborted_retry_isolates_replay_and_restores_caller_scope(self):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            observed_executions = []

            with self._observe_requests(
                self.spanner_service,
                ExecuteSqlRequest,
                lambda request: observed_executions.append(
                    (
                        request.sql,
                        connection._get_property(STATEMENT_TAG),
                        connection._get_property(DATA_BOOST_ENABLED),
                        connection._get_property(AUTO_PARTITION_MODE),
                    )
                ),
            ):
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])

                    add_error(
                        SpannerServicer.ExecuteStreamingSql.__name__,
                        aborted_status(),
                    )
                    connection._connection_state.set_statement_scoped_value(
                        STATEMENT_TAG, "update-tag"
                    )
                    cursor.execute(_UPDATE_SQL)
                    self.assertIsNone(connection._get_property(STATEMENT_TAG))
            connection.commit()

            self.assertEqual(
                observed_executions,
                [
                    ("SELECT 1", None, True, True),
                    (_UPDATE_SQL, "update-tag", True, True),
                    ("SELECT 1", None, True, True),
                    (_UPDATE_SQL, "update-tag", True, True),
                ],
            )
            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_fetchall_aborted_retry_isolates_replay_and_preserves_caller_and_tx_state(
        self,
    ):
        with self._open_connection(transactional=True) as connection:
            _stage_transactional_and_local_properties(connection)
            observed_during_fetchall = []

            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
                add_execute_streaming_sql_error(_SELECT_SQL, 1, aborted_status())
                cursor.execute(_SELECT_SQL)

                connection._connection_state.set_statement_scoped_value(
                    STATEMENT_TAG, "caller-tag"
                )
                with self._observe_requests(
                    self.spanner_service,
                    ExecuteSqlRequest,
                    lambda request: observed_during_fetchall.append(
                        (
                            request.sql,
                            connection._get_property(STATEMENT_TAG),
                            connection._get_property(DATA_BOOST_ENABLED),
                            connection._get_property(AUTO_PARTITION_MODE),
                        )
                    ),
                ):
                    self.assertEqual(cursor.fetchall(), [("Alice",), ("Bob",)])

                self.assertEqual(connection._get_property(STATEMENT_TAG), "caller-tag")
            connection.commit()

            self.assertEqual(
                observed_during_fetchall,
                [
                    (_UPDATE_SQL, None, True, True),
                    (_SELECT_SQL, None, True, True),
                ],
            )
            self.assertFalse(connection._connection_state.has_transactional_changes())
            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_replay_error_restores_caller_statement_scope(self):
        with self._open_connection(transactional=True) as connection:
            with connection.cursor() as cursor:
                cursor.execute(_SELECT_SQL)
                self.assertEqual(cursor.fetchall(), [("Alice",), ("Bob",)])

                add_single_result(_SELECT_SQL, "name", TypeCode.STRING, [("Changed",)])
                add_error(
                    SpannerServicer.ExecuteStreamingSql.__name__,
                    aborted_status(),
                )
                with connection._connection_state.statement_scope(
                    {STATEMENT_TAG: "caller-tag"}
                ):
                    with self.assertRaisesRegex(
                        RetryAborted, re.escape(RETRY_ABORTED_ERROR)
                    ):
                        cursor.execute(_UPDATE_SQL)
                    self.assertEqual(
                        connection._get_property(STATEMENT_TAG), "caller-tag"
                    )


# Regular session pools are deprecated and will be removed soon. Keep these
# smoke tests separate from TestDbapiConnectionStateLifecycle so they can be
# deleted cleanly.
class TestDbapiConnectionStateRegularSessions(MockServerTestBase):
    """Minimal smoke tests for ConnectionState lifecycle on deprecated regular sessions."""

    _REGULAR_SESSION_ENV = {
        "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS": "false",
        "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS_FOR_RW": "false",
        "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS_PARTITIONED_OPS": "false",
    }

    @contextmanager
    def _open_regular_session_connection(self):
        add_update_count(_UPDATE_SQL, 1)
        with mock.patch.dict(os.environ, self._REGULAR_SESSION_ENV):
            connection = Connection(self.instance, self.database)
            connection._connection_state = create_initial_connection_state(
                default_type=ConnectionStateType.TRANSACTIONAL
            )
            try:
                yield connection
            finally:
                connection.close()

    def test_commit_with_regular_session_pool(self):
        with self._open_regular_session_connection() as connection:
            _stage_transactional_and_local_properties(connection)
            connection._connection_state.set_statement_scoped_value(
                STATEMENT_TAG, "regular-tag"
            )
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            self.assertIsNotNone(connection._session)
            self.assertFalse(connection._session.is_multiplexed)
            self.assertIsNone(connection._get_property(STATEMENT_TAG))
            connection.commit()

            self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_rollback_with_regular_session_pool(self):
        with self._open_regular_session_connection() as connection:
            _stage_transactional_and_local_properties(connection)
            with connection.cursor() as cursor:
                cursor.execute(_UPDATE_SQL)
            self.assertIsNotNone(connection._session)
            self.assertFalse(connection._session.is_multiplexed)
            connection.rollback()

            self.assertFalse(connection._get_property(DATA_BOOST_ENABLED))
            self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))
