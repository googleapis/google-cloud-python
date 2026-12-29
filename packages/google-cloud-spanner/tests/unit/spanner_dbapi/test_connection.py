# Copyright 2020 Google LLC All rights reserved.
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

"""Cloud Spanner DB-API Connection class unit tests."""

import datetime
import os
import re
import sys
import unittest
import warnings
from collections.abc import Sequence
from typing import Optional

import mock
import pytest
from google.api_core.exceptions import Aborted
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_admin_database_v1 import DatabaseDialect
from google.cloud.spanner_dbapi import Connection
from google.cloud.spanner_dbapi._connection_state import (
    ConnectionState,
    ConnectionStateType,
)
from google.cloud.spanner_dbapi._connection_state.connection_properties import (
    AUTO_PARTITION_MODE,
    DATA_BOOST_ENABLED,
    STATEMENT_TAG,
    create_initial_connection_state,
)
from google.cloud.spanner_dbapi.batch_dml_executor import BatchMode
from google.cloud.spanner_dbapi.checksum import RETRY_ABORTED_ERROR
from google.cloud.spanner_dbapi.connection import CLIENT_TRANSACTION_NOT_STARTED_WARNING
from google.cloud.spanner_dbapi.exceptions import (
    InterfaceError,
    OperationalError,
    ProgrammingError,
    RetryAborted,
)
from google.cloud.spanner_dbapi.parsed_statement import (
    AutocommitDmlMode,
    ClientSideStatementType,
    ParsedStatement,
    Statement,
    StatementType,
)
from google.cloud.spanner_v1 import TransactionOptions
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from tests._builders import (
    build_connection,
    build_scoped_credentials,
    build_session,
)

PROJECT = "test-project"
INSTANCE = "test-instance"
DATABASE = "test-database"
USER_AGENT = "user-agent"


class TestConnection(unittest.TestCase):
    _DDL_STATEMENT = "CREATE TABLE t (id INT64) PRIMARY KEY (id)"
    _UTC_TIMESTAMP = datetime.datetime(
        2021, 9, 20, 12, 30, tzinfo=datetime.timezone.utc
    )
    _SECOND_UTC_TIMESTAMP = datetime.datetime(
        2021, 9, 22, 0, 0, tzinfo=datetime.timezone.utc
    )
    _STALENESS_DURATION = datetime.timedelta(seconds=15)
    _READ_ONLY_ACTIVE_TRANSACTION_ERROR = re.escape(
        "Connection read/write mode can't be changed while a transaction is in progress. "
        "Commit or rollback the current transaction and try again."
    )
    _STALENESS_INVALID_ERROR = re.escape(
        "Expected one of the following staleness options: "
        "read_timestamp, min_read_timestamp, max_staleness, exact_staleness."
    )
    _STALENESS_ACTIVE_TRANSACTION_ERROR = re.escape(
        "`staleness` option can't be changed while a transaction is in progress. "
        "Commit or rollback the current transaction and try again."
    )

    def setUp(self):
        from google.cloud.spanner_dbapi import close_client_cache

        self.addCleanup(close_client_cache)
        self._under_test = self._make_connection()

    def _get_client_info(self):
        from google.api_core.gapic_v1.client_info import ClientInfo

        return ClientInfo(user_agent=USER_AGENT)

    def _make_connection(
        self, database_dialect=DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED, **kwargs
    ):
        from google.cloud.spanner_v1.client import Client
        from google.cloud.spanner_v1.instance import Instance

        # We don't need a real Client object to test the constructor
        client = Client(
            project="test",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": "none"},
        )
        instance = Instance(INSTANCE, client=client)
        database = instance.database(DATABASE, database_dialect=database_dialect)
        return Connection(instance, database, **kwargs)

    @staticmethod
    def _make_set_autocommit_dml_mode_statement(mode_name: str) -> ParsedStatement:
        """Build a parsed client-side SET AUTOCOMMIT_DML_MODE statement."""
        return ParsedStatement(
            StatementType.CLIENT_SIDE,
            Statement(f"SET AUTOCOMMIT_DML_MODE = '{mode_name}'"),
            ClientSideStatementType.SET_AUTOCOMMIT_DML_MODE,
            [mode_name],
        )

    def _assert_autocommit_transition(
        self,
        mock_commit: mock.MagicMock,
        *,
        initial: bool,
        target: bool,
        mark_begin: bool = False,
        transaction_started: bool = False,
        ddl_statements: Sequence[str] = (),
        expect_commit: bool = False,
    ) -> None:
        mock_commit.reset_mock()
        connection = self._make_connection()
        if initial:
            connection.autocommit = True
        if mark_begin:
            connection.begin()
        connection._spanner_transaction_started = transaction_started
        connection._ddl_statements = list(ddl_statements)

        connection.autocommit = target

        if expect_commit:
            mock_commit.assert_called_once_with()
        else:
            mock_commit.assert_not_called()
        self.assertIs(connection.autocommit, target)

    def _assert_read_only_active_transaction_guard(
        self, connection: Connection, *, initial: bool
    ) -> None:
        toggled = not initial
        self.assertIs(connection.read_only, initial)
        connection._spanner_transaction_started = True
        with self.assertRaisesRegex(
            ValueError, self._READ_ONLY_ACTIVE_TRANSACTION_ERROR
        ):
            connection.read_only = toggled
        self.assertIs(connection.read_only, initial)

        # Setting read_only to its existing value while active is a no-op.
        connection.read_only = initial
        self.assertIs(connection.read_only, initial)

        connection._spanner_transaction_started = False
        connection.read_only = toggled
        self.assertIs(connection.read_only, toggled)

    def _assert_checkout_inactive(
        self,
        method_name: str,
        cases: Sequence[tuple[str, bool, bool, bool]],
    ) -> None:
        for label, read_only, autocommit, mark_begin in cases:
            with self.subTest(label=label):
                connection = self._make_connection(read_only=read_only)
                connection.autocommit = autocommit
                if mark_begin:
                    connection.begin()
                session_checkout = mock.MagicMock()
                connection._session_checkout = session_checkout

                self.assertIsNone(getattr(connection, method_name)())
                session_checkout.assert_not_called()

    def _assert_autocommit_transaction_warning(
        self,
        mock_warn: mock.MagicMock,
        *,
        method_name: str,
        ignore_warnings: Optional[bool] = None,
        mark_begin: bool = False,
        expect_warning: bool,
    ) -> None:
        mock_warn.reset_mock()
        kwargs = (
            {}
            if ignore_warnings is None
            else {"ignore_transaction_warnings": ignore_warnings}
        )
        connection = self._make_connection(**kwargs)
        connection.autocommit = True
        if mark_begin:
            connection.begin()

        getattr(connection, method_name)()

        if expect_warning:
            mock_warn.assert_called_once_with(
                CLIENT_TRANSACTION_NOT_STARTED_WARNING,
                UserWarning,
                stacklevel=2,
            )
        else:
            mock_warn.assert_not_called()

    def _assert_set_autocommit_dml_mode_rejected(
        self,
        expected_exception: type[Exception],
        expected_message: str,
    ) -> None:
        with self.assertRaisesRegex(expected_exception, re.escape(expected_message)):
            self._under_test.set_autocommit_dml_mode(
                AutocommitDmlMode.PARTITIONED_NON_ATOMIC
            )

        self.assertEqual(
            self._under_test.autocommit_dml_mode, AutocommitDmlMode.TRANSACTIONAL
        )

    @mock.patch("google.cloud.spanner_dbapi.connection.Connection.commit")
    def test_autocommit_setter_transaction_not_started(
        self, mock_commit: mock.MagicMock
    ) -> None:
        connection = self._make_connection()
        self.assertFalse(connection.autocommit)

        connection.autocommit = True

        mock_commit.assert_not_called()
        self.assertTrue(connection.autocommit)

        connection.autocommit = False
        mock_commit.assert_not_called()
        self.assertFalse(connection.autocommit)

    @mock.patch("google.cloud.spanner_dbapi.connection.Connection.commit")
    def test_autocommit_setter_transaction_started(
        self, mock_commit: mock.MagicMock
    ) -> None:
        self._assert_autocommit_transition(
            mock_commit,
            initial=False,
            target=True,
            transaction_started=True,
            expect_commit=True,
        )

    @mock.patch("google.cloud.spanner_dbapi.connection.Connection.commit")
    def test_autocommit_setter_with_pending_ddl_statements(
        self, mock_commit: mock.MagicMock
    ) -> None:
        self._assert_autocommit_transition(
            mock_commit,
            initial=False,
            target=True,
            ddl_statements=(self._DDL_STATEMENT,),
            expect_commit=True,
        )

    @mock.patch("google.cloud.spanner_dbapi.connection.Connection.commit")
    def test_autocommit_setter_transition_matrix(
        self, mock_commit: mock.MagicMock
    ) -> None:
        pending_ddl = (self._DDL_STATEMENT,)
        scenarios = [
            ("false_to_true_txn_and_ddl", False, True, False, True, pending_ddl, True),
            ("false_to_true_begin_only", False, True, True, False, (), False),
            ("false_to_false_started_txn", False, False, False, True, (), False),
            (
                "false_to_false_pending_ddl",
                False,
                False,
                False,
                False,
                pending_ddl,
                False,
            ),
            ("true_to_true_started_txn", True, True, True, True, (), False),
            ("true_to_true_pending_ddl", True, True, True, False, pending_ddl, False),
            ("true_to_false_started_txn", True, False, True, True, (), False),
            ("true_to_false_pending_ddl", True, False, True, False, pending_ddl, False),
        ]
        for (
            label,
            initial,
            target,
            mark_begin,
            transaction_started,
            ddl_statements,
            expect_commit,
        ) in scenarios:
            with self.subTest(label=label):
                self._assert_autocommit_transition(
                    mock_commit,
                    initial=initial,
                    target=target,
                    mark_begin=mark_begin,
                    transaction_started=transaction_started,
                    ddl_statements=ddl_statements,
                    expect_commit=expect_commit,
                )

    @mock.patch("google.cloud.spanner_dbapi.connection.Connection.commit")
    def test_autocommit_setter_commit_failure_preserves_false(
        self, mock_commit: mock.MagicMock
    ) -> None:
        mock_commit.side_effect = OperationalError("commit failed")
        scenarios = [
            ("started_transaction", True, ()),
            ("pending_ddl", False, (self._DDL_STATEMENT,)),
        ]
        for label, transaction_started, ddl_statements in scenarios:
            with self.subTest(label=label):
                mock_commit.reset_mock()
                connection = self._make_connection()
                connection._spanner_transaction_started = transaction_started
                connection._ddl_statements = list(ddl_statements)

                with self.assertRaisesRegex(OperationalError, "^commit failed$"):
                    connection.autocommit = True

                mock_commit.assert_called_once_with()
                self.assertFalse(connection.autocommit)

    def test_property_database(self):
        from google.cloud.spanner_v1.database import Database

        connection = self._make_connection()
        self.assertIsInstance(connection.database, Database)
        self.assertEqual(connection.database, connection._database)

    def test_property_instance(self):
        from google.cloud.spanner_v1.instance import Instance

        connection = self._make_connection()
        self.assertIsInstance(connection.instance, Instance)
        self.assertEqual(connection.instance, connection._instance)

    def test_property_current_schema_google_sql_dialect(self):
        from google.cloud.spanner_v1.database import Database

        connection = self._make_connection(
            database_dialect=DatabaseDialect.GOOGLE_STANDARD_SQL
        )
        self.assertIsInstance(connection.database, Database)
        self.assertEqual(connection.current_schema, "")

    def test_property_current_schema_postgres_sql_dialect(self):
        from google.cloud.spanner_v1.database import Database

        connection = self._make_connection(database_dialect=DatabaseDialect.POSTGRESQL)
        self.assertIsInstance(connection.database, Database)
        self.assertEqual(connection.current_schema, "public")

    def test_read_only_connection(self) -> None:
        connection = self._make_connection(read_only=True)
        self._assert_read_only_active_transaction_guard(connection, initial=True)

    def test_read_only_default_and_read_write_transitions(self) -> None:
        default_connection = self._make_connection()
        self.assertIs(default_connection.read_only, False)

        connection = self._make_connection(read_only=False)
        self.assertIs(connection.read_only, False)

        # Changing read_only is permitted after begin() until a Spanner RPC starts.
        connection.begin()
        connection.read_only = True
        self.assertIs(connection.read_only, True)
        connection.read_only = False

        self._assert_read_only_active_transaction_guard(connection, initial=False)

    def test_property_data_boost_enabled(self):
        connection = self._make_connection()
        self.assertFalse(connection.data_boost_enabled)

        connection.data_boost_enabled = True
        self.assertTrue(connection.data_boost_enabled)

        connection.data_boost_enabled = False
        self.assertFalse(connection.data_boost_enabled)

    def test_property_auto_partition_mode(self):
        connection = self._make_connection()
        self.assertFalse(connection.auto_partition_mode)

        connection.auto_partition_mode = True
        self.assertTrue(connection.auto_partition_mode)

        connection.auto_partition_mode = False
        self.assertFalse(connection.auto_partition_mode)

    def test__session_checkout_read_only(self):
        connection = build_connection(read_only=True)
        database = connection._database
        sessions_manager = database._sessions_manager

        expected_session = build_session(database=database)
        sessions_manager.get_session = mock.MagicMock(return_value=expected_session)

        actual_session = connection._session_checkout()

        self.assertEqual(actual_session, expected_session)
        sessions_manager.get_session.assert_called_once_with(TransactionType.READ_ONLY)

    def test__session_checkout_read_write(self):
        connection = build_connection(read_only=False)
        database = connection._database
        sessions_manager = database._sessions_manager

        expected_session = build_session(database=database)
        sessions_manager.get_session = mock.MagicMock(return_value=expected_session)

        actual_session = connection._session_checkout()

        self.assertEqual(actual_session, expected_session)
        sessions_manager.get_session.assert_called_once_with(TransactionType.READ_WRITE)

    def test_session_checkout_database_error(self):
        connection = Connection(INSTANCE)

        with pytest.raises(ValueError):
            connection._session_checkout()

    def test__release_session(self):
        connection = build_connection()
        sessions_manager = connection._database._sessions_manager

        session = connection._session = build_session(database=connection._database)
        put_session = sessions_manager.put_session = mock.MagicMock()

        connection._release_session()

        put_session.assert_called_once_with(session)

    def test_release_session_database_error(self):
        connection = Connection(INSTANCE)
        connection._session = "session"
        with pytest.raises(ValueError):
            connection._release_session()

    def test_transaction_checkout(self) -> None:
        connection = self._make_connection()
        mock_checkout = mock.MagicMock(autospec=True)
        connection._session_checkout = mock_checkout

        connection.transaction_checkout()

        mock_checkout.assert_called_once_with()

        mock_transaction = mock.MagicMock()
        connection._transaction = mock_transaction
        connection._spanner_transaction_started = True

        self.assertEqual(connection.transaction_checkout(), mock_transaction)

        connection._spanner_transaction_started = False
        connection.autocommit = True
        self.assertIsNone(connection.transaction_checkout())
        mock_checkout.assert_called_once_with()

        # Without an explicit begin(), autocommit returns None even if a transaction
        # flag is set.
        connection._spanner_transaction_started = True
        self.assertIsNone(connection.transaction_checkout())
        mock_checkout.assert_called_once_with()

    def test_transaction_checkout_mode_matrix(self) -> None:
        active_cases = [
            ("read_write_non_autocommit_no_begin", False, False),
            ("read_write_non_autocommit_with_begin", False, True),
            ("read_write_autocommit_with_begin", True, True),
        ]
        for label, autocommit, mark_begin in active_cases:
            with self.subTest(label=label):
                connection = self._make_connection(read_only=False)
                connection.autocommit = autocommit
                if mark_begin:
                    connection.begin()
                mock_session = mock.MagicMock()
                expected_transaction = mock.MagicMock()
                mock_session.transaction.return_value = expected_transaction
                session_checkout = mock.MagicMock(return_value=mock_session)
                connection._session_checkout = session_checkout

                self.assertIs(connection.transaction_checkout(), expected_transaction)
                self.assertIs(connection.transaction_checkout(), expected_transaction)
                session_checkout.assert_called_once_with()
                mock_session.transaction.assert_called_once_with()

        self._assert_checkout_inactive(
            "transaction_checkout",
            [
                ("read_only_non_autocommit", True, False, False),
                ("read_only_non_autocommit_with_begin", True, False, True),
                ("read_only_autocommit_no_begin", True, True, False),
                ("read_only_autocommit_with_begin", True, True, True),
                ("read_write_autocommit_no_begin", False, True, False),
            ],
        )

    def test_snapshot_checkout_mode_matrix(self) -> None:
        active_cases = [
            ("read_only_non_autocommit_no_begin", False, False),
            ("read_only_non_autocommit_with_begin", False, True),
            ("read_only_autocommit_with_begin", True, True),
        ]
        for label, autocommit, mark_begin in active_cases:
            with self.subTest(label=label):
                connection = self._make_connection(read_only=True)
                connection.autocommit = autocommit
                if mark_begin:
                    connection.begin()
                mock_session = mock.MagicMock()
                session_checkout = mock.MagicMock(return_value=mock_session)
                connection._session_checkout = session_checkout

                with mock.patch(
                    "google.cloud.spanner_dbapi.connection.Snapshot"
                ) as mock_snapshot_class:
                    first_snapshot = connection.snapshot_checkout()
                    second_snapshot = connection.snapshot_checkout()

                self.assertIs(first_snapshot, mock_snapshot_class.return_value)
                self.assertIs(second_snapshot, first_snapshot)
                session_checkout.assert_called_once_with()
                mock_snapshot_class.assert_called_once_with(
                    mock_session, multi_use=True
                )
                first_snapshot.begin.assert_called_once_with()

        self._assert_checkout_inactive(
            "snapshot_checkout",
            [
                ("read_write_non_autocommit", False, False, False),
                ("read_write_non_autocommit_with_begin", False, False, True),
                ("read_write_autocommit_no_begin", False, True, False),
                ("read_write_autocommit_with_begin", False, True, True),
                ("read_only_autocommit_no_begin", True, True, False),
            ],
        )

    def test_transaction_checkout_does_not_call_begin(self):
        """transaction_checkout must not call Transaction.begin().

        The transaction should be returned with _transaction_id=None so that
        execute_sql/execute_update can use inline begin via
        TransactionSelector(begin=...), eliminating a separate
        BeginTransaction RPC.
        """
        connection = Connection(INSTANCE, DATABASE)
        mock_session = mock.MagicMock()
        mock_transaction = mock.MagicMock()
        mock_session.transaction.return_value = mock_transaction
        connection._session_checkout = mock.MagicMock(return_value=mock_session)

        txn = connection.transaction_checkout()

        self.assertEqual(txn, mock_transaction)
        self.assertTrue(connection._spanner_transaction_started)
        mock_transaction.begin.assert_not_called()

    def test_snapshot_checkout(self):
        connection = build_connection(read_only=True)
        connection.autocommit = False

        session_checkout = mock.Mock(wraps=connection._session_checkout)
        release_session = mock.Mock(wraps=connection._release_session)
        connection._session_checkout = session_checkout
        connection._release_session = release_session

        snapshot = connection.snapshot_checkout()
        session_checkout.assert_called_once()

        self.assertEqual(snapshot, connection.snapshot_checkout())

        connection.commit()
        self.assertIsNotNone(connection._snapshot)
        release_session.assert_called_once()

        connection.snapshot_checkout()
        self.assertIsNotNone(connection._snapshot)

        connection.rollback()
        self.assertIsNotNone(connection._snapshot)
        self.assertEqual(release_session.call_count, 2)

        connection.autocommit = True
        self.assertIsNone(connection.snapshot_checkout())

    def test_close(self):
        from google.cloud.spanner_dbapi import InterfaceError, connect

        connection = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": "none"},
        )

        self.assertFalse(connection.is_closed)
        self.assertFalse(connection._own_pool)

        with mock.patch.object(
            connection.database._sessions_manager._pool, "clear"
        ) as mock_pool_clear:
            connection.close()
        mock_pool_clear.assert_not_called()

        self.assertTrue(connection.is_closed)

        with self.assertRaisesRegex(InterfaceError, "Connection is already closed"):
            connection.cursor()

        # Closing an already-closed connection is a no-op.
        connection.close()

        transaction_connection = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": "none"},
        )
        mock_transaction = mock.MagicMock()
        transaction_connection._transaction = mock_transaction
        transaction_connection._spanner_transaction_started = True

        from google.cloud.spanner_dbapi.checksum import ChecksumIterator

        mock_rollback = mock.MagicMock()
        mock_transaction.rollback = mock_rollback

        checksum_iterator = ChecksumIterator(iter([(1,)]), retry_callback=mock.Mock())
        transaction_connection._transaction_helper.add_checksum_iterator_for_retry(
            mock.Mock(), checksum_iterator
        )

        transaction_connection.close()

        mock_rollback.assert_called_once_with()
        self.assertEqual(
            transaction_connection._transaction_helper._statement_result_details_list,
            [],
        )
        self.assertIsNone(checksum_iterator._retry_callback)
        self.assertTrue(transaction_connection.is_closed)

        uncached_connection = connect(
            "test-instance",
            "test-database",
            client=self._under_test.spanner_client,
        )
        self.assertTrue(uncached_connection._own_pool)
        with mock.patch.object(
            uncached_connection.database._sessions_manager._pool, "clear"
        ) as mock_uncached_clear:
            uncached_connection.close()
        mock_uncached_clear.assert_called_once_with()
        self.assertTrue(uncached_connection.is_closed)

    def test_mark_transaction_aborted_marks_registered_checksum_iterators(self):
        from google.cloud.spanner_dbapi.checksum import ChecksumIterator

        closed = False

        def row_stream():
            nonlocal closed
            try:
                yield (1,)
                yield (2,)
            finally:
                closed = True

        stream = row_stream()
        checksum_iterator = ChecksumIterator(stream, retry_callback=mock.Mock())
        self.assertEqual(next(checksum_iterator), (1,))

        self._under_test._transaction_helper.add_checksum_iterator_for_retry(
            mock.Mock(), checksum_iterator
        )
        cause = RetryAborted("concurrent modification")
        self._under_test._mark_transaction_aborted(cause)

        self.assertTrue(closed)
        with self.assertRaises(OperationalError) as raised:
            next(checksum_iterator)
        self.assertIs(raised.exception.__cause__, cause)

    @mock.patch.object(warnings, "warn")
    def test_commit_with_spanner_transaction_not_started(self, mock_warn):
        self._under_test._spanner_transaction_started = False

        with mock.patch(
            "google.cloud.spanner_dbapi.connection.Connection._release_session"
        ) as mock_release:
            self._under_test.commit()

        mock_release.assert_called()

    def test_commit(self):
        self._under_test._transaction = mock_transaction = mock.MagicMock()
        self._under_test._spanner_transaction_started = True
        mock_transaction.commit = mock_commit = mock.MagicMock()
        transaction_helper = self._under_test._transaction_helper
        transaction_helper._statement_result_details_list = [{}, {}]

        with mock.patch(
            "google.cloud.spanner_dbapi.connection.Connection._release_session"
        ) as mock_release:
            self._under_test.commit()

        mock_commit.assert_called_once_with()
        mock_release.assert_called_once_with()
        self.assertEqual(len(transaction_helper._statement_result_details_list), 0)

    def test_commit_with_failing_ddl_resets_connection(self):
        connection = self._under_test
        connection._spanner_transaction_started = True
        connection._ddl_statements = ["CREATE TABLE t (id INT64) PRIMARY KEY (id)"]
        connection.database.update_ddl = mock.MagicMock(
            side_effect=Exception("DDL execution failed")
        )

        with mock.patch.object(
            connection, "_reset_post_commit_or_rollback"
        ) as mock_reset:
            with pytest.raises(Exception, match="DDL execution failed"):
                connection.commit()

        mock_reset.assert_called_once()

    def test_commit_ddl_aborted_propagates_without_retry(self):
        """Defensive hardening: Spanner DDL does not normally return Aborted,
        but if one is raised during DDL flushing, commit() must propagate it
        directly without retrying, without committing an active RW transaction,
        and with best-effort rollback of any active RW transaction.
        """
        for has_active_transaction, rollback_fails in (
            (False, False),
            (True, False),
            (True, True),
        ):
            with self.subTest(
                has_active_transaction=has_active_transaction,
                rollback_fails=rollback_fails,
            ):
                connection = self._make_connection()
                mock_transaction = mock.MagicMock()
                if rollback_fails:
                    mock_transaction.rollback.side_effect = RuntimeError(
                        "rollback failed"
                    )
                if has_active_transaction:
                    connection._spanner_transaction_started = True
                    connection._transaction = mock_transaction
                connection._ddl_statements = [
                    "CREATE TABLE t (id INT64) PRIMARY KEY (id)"
                ]
                connection.database.update_ddl = mock.MagicMock(
                    side_effect=Aborted("Concurrent DDL update")
                )

                with (
                    mock.patch.object(
                        connection._transaction_helper, "retry_transaction"
                    ) as mock_retry,
                    mock.patch.object(
                        connection,
                        "_reset_post_commit_or_rollback",
                        wraps=connection._reset_post_commit_or_rollback,
                    ) as mock_reset,
                ):
                    with self.assertRaisesRegex(Aborted, "Concurrent DDL update"):
                        connection.commit()

                mock_retry.assert_not_called()
                mock_reset.assert_called_once_with()
                self.assertEqual(connection._ddl_statements, [])
                if has_active_transaction:
                    mock_transaction.commit.assert_not_called()
                    mock_transaction.rollback.assert_called_once_with()

    def test_commit_aborted_retries_iteratively_past_recursion_limit(self):
        total_aborts = sys.getrecursionlimit() + 100
        connection = self._make_connection()
        connection._spanner_transaction_started = True
        commit_calls = 0

        def make_transaction(transaction_id: bytes) -> mock.MagicMock:
            transaction = mock.MagicMock()
            transaction._transaction_id = transaction_id
            transaction._multiplexed_session_previous_transaction_id = None

            def fake_commit() -> None:
                nonlocal commit_calls
                commit_calls += 1
                if commit_calls <= total_aborts:
                    raise Aborted(f"commit aborted #{commit_calls}")

            transaction.commit.side_effect = fake_commit
            return transaction

        connection._transaction = make_transaction(b"tx-0")
        mock_session = mock.MagicMock()
        mock_session.transaction.side_effect = lambda **_kwargs: make_transaction(b"")
        connection._session_checkout = mock.MagicMock(return_value=mock_session)

        def fake_replay() -> None:
            connection._transaction = make_transaction(f"tx-{commit_calls}".encode())
            connection._spanner_transaction_started = True

        with (
            mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES",
                total_aborts + 5,
            ),
            mock.patch(
                "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
            ) as mock_sleep,
            mock.patch.object(
                connection._transaction_helper,
                "_replay_statements",
                side_effect=fake_replay,
            ),
            mock.patch.object(
                connection,
                "run_prior_DDL_statements",
                wraps=connection.run_prior_DDL_statements,
            ) as mock_ddl,
            mock.patch.object(
                connection,
                "_reset_post_commit_or_rollback",
                wraps=connection._reset_post_commit_or_rollback,
            ) as mock_reset,
        ):
            connection.commit()

        self.assertEqual(commit_calls, total_aborts + 1)
        self.assertEqual(mock_sleep.call_count, total_aborts)
        mock_ddl.assert_called_once_with()
        mock_reset.assert_called_once_with()

    def test_commit_aborted_when_replay_does_not_restart_transaction_raises_retry_aborted(
        self,
    ):
        cases = [
            ("not_started", None, None),
            ("unbegun_retry_transaction", b"tx-1", None),
            ("empty_retry_transaction_id", b"tx-1", b""),
        ]
        for (
            case_name,
            aborted_transaction_id,
            retry_transaction_id,
        ) in cases:
            with self.subTest(case=case_name):
                connection = self._make_connection()
                connection._spanner_transaction_started = True
                mock_transaction = mock.MagicMock()
                mock_transaction._transaction_id = aborted_transaction_id
                mock_transaction._multiplexed_session_previous_transaction_id = None
                mock_transaction.commit.side_effect = Aborted("commit aborted")
                connection._transaction = mock_transaction

                unbegun_retry_transaction = mock.MagicMock()
                unbegun_retry_transaction._transaction_id = retry_transaction_id
                mock_session = mock.MagicMock()
                mock_session.is_multiplexed = True
                mock_session.transaction.return_value = unbegun_retry_transaction
                connection._session_checkout = mock.MagicMock(return_value=mock_session)

                with (
                    mock.patch(
                        "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
                    ) as mock_sleep,
                    mock.patch.object(
                        connection._transaction_helper,
                        "_replay_statements",
                    ),
                    mock.patch.object(
                        connection,
                        "_reset_post_commit_or_rollback",
                        wraps=connection._reset_post_commit_or_rollback,
                    ) as mock_reset,
                ):
                    with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
                        connection.commit()

                mock_transaction.commit.assert_called_once_with()
                unbegun_retry_transaction.commit.assert_not_called()
                mock_sleep.assert_called_once()
                mock_reset.assert_called_once_with()

    def test_rollback_uncommitted_transaction_guards(self):
        cases = [
            ("not_started", False, False, True, False),
            ("read_only", True, True, True, False),
            ("no_transaction", True, False, False, False),
            ("active_rw", True, False, True, True),
        ]
        for (
            case_name,
            started,
            read_only,
            has_transaction,
            should_rollback,
        ) in cases:
            with self.subTest(case=case_name):
                connection = self._make_connection()
                connection._spanner_transaction_started = started
                connection._read_only = read_only
                mock_transaction = mock.MagicMock() if has_transaction else None
                connection._transaction = mock_transaction

                connection._rollback_uncommitted_transaction()

                if should_rollback:
                    mock_transaction.rollback.assert_called_once_with()
                    self.assertFalse(connection._spanner_transaction_started)
                    self.assertIsNone(connection._transaction)
                else:
                    if mock_transaction is not None:
                        mock_transaction.rollback.assert_not_called()
                    self.assertEqual(connection._spanner_transaction_started, started)

    def test_transaction_checkout_never_passes_previous_transaction_id(self):
        for is_multiplexed in (True, False):
            with self.subTest(is_multiplexed=is_multiplexed):
                connection = self._make_connection()
                mock_session = mock.MagicMock()
                mock_session.is_multiplexed = is_multiplexed
                mock_transaction = mock.MagicMock()
                mock_session.transaction.return_value = mock_transaction
                connection._session_checkout = mock.MagicMock(return_value=mock_session)

                transaction = connection.transaction_checkout()

                self.assertIs(transaction, mock_transaction)
                mock_session.transaction.assert_called_once_with()

    def test_internal_transaction_checkout_previous_transaction_id_matrix(self):
        cases = [
            (b"tx-prev", {"_previous_transaction_id": b"tx-prev"}),
            (b"", {}),
            (None, {}),
        ]
        for previous_id, expected_kwargs in cases:
            with self.subTest(previous_id=previous_id):
                connection = self._make_connection()
                mock_session = mock.MagicMock()
                mock_transaction = mock.MagicMock()
                mock_session.transaction.return_value = mock_transaction
                connection._session_checkout = mock.MagicMock(return_value=mock_session)

                transaction = connection._transaction_checkout(
                    previous_transaction_id=previous_id
                )

                self.assertIs(transaction, mock_transaction)
                mock_session.transaction.assert_called_once_with(**expected_kwargs)

    def test_reset_for_retry_returns_transaction_id_and_preserves_client_state(self):
        connection = self._make_connection()
        connection._spanner_transaction_started = True
        connection._transaction_begin_marked = True
        connection._transaction_isolation_level = (
            TransactionOptions.IsolationLevel.REPEATABLE_READ
        )
        connection._batch_mode = BatchMode.DML
        connection._transaction = mock.Mock(
            _transaction_id=b"tx-1",
            _multiplexed_session_previous_transaction_id=b"tx-0",
        )

        previous_transaction_id = connection._reset_for_retry()

        self.assertEqual(previous_transaction_id, b"tx-1")
        self.assertIsNone(connection._transaction)
        self.assertFalse(connection._spanner_transaction_started)
        self.assertTrue(connection._transaction_begin_marked)
        self.assertEqual(
            connection._transaction_isolation_level,
            TransactionOptions.IsolationLevel.REPEATABLE_READ,
        )
        self.assertEqual(connection._batch_mode, BatchMode.NONE)

    def test_reset_for_retry_falls_back_to_carried_over_previous_transaction_id(self):
        connection = self._make_connection()
        connection._spanner_transaction_started = True
        connection._transaction = mock.Mock(
            _transaction_id=None,
            _multiplexed_session_previous_transaction_id=b"tx-prev",
        )

        previous_transaction_id = connection._reset_for_retry()

        self.assertEqual(previous_transaction_id, b"tx-prev")
        self.assertIsNone(connection._transaction)

    def test_reset_for_retry_returns_none_for_missing_or_empty_transaction_ids(self):
        cases = [
            ("no_transaction", None),
            (
                "none_ids",
                mock.Mock(
                    _transaction_id=None,
                    _multiplexed_session_previous_transaction_id=None,
                ),
            ),
            (
                "empty_bytes",
                mock.Mock(
                    _transaction_id=b"",
                    _multiplexed_session_previous_transaction_id=b"",
                ),
            ),
        ]
        for case_name, transaction in cases:
            with self.subTest(case=case_name):
                connection = self._make_connection()
                connection._spanner_transaction_started = True
                connection._transaction = transaction
                self.assertIsNone(connection._reset_for_retry())
                self.assertIsNone(connection._transaction)

    def test_reset_for_retry_ignores_inactive_or_read_only_transaction(self):
        cases = [
            ("not_started", False, False),
            ("read_only", True, True),
        ]
        for case_name, started, read_only in cases:
            with self.subTest(case=case_name):
                connection = self._make_connection()
                connection._spanner_transaction_started = started
                connection._read_only = read_only
                connection._transaction = mock.Mock(
                    _transaction_id=b"tx-stale",
                    _multiplexed_session_previous_transaction_id=b"tx-prev",
                )

                self.assertIsNone(connection._reset_for_retry())
                self.assertFalse(connection._spanner_transaction_started)
                self.assertIsNone(connection._transaction)

    def test_mark_transaction_aborted_only_persists_error_in_rw_transaction(self):
        cases = [
            ("active_rw", False, False, True),
            ("autocommit", True, False, False),
            ("read_only", False, True, False),
        ]
        for case_name, autocommit, read_only, expects_error in cases:
            with self.subTest(case=case_name):
                connection = self._make_connection()
                connection._autocommit = autocommit
                connection._read_only = read_only
                connection._spanner_transaction_started = True
                connection._transaction = mock.MagicMock()
                error = Aborted("aborted")

                connection._mark_transaction_aborted(error)

                self.assertFalse(connection._spanner_transaction_started)
                self.assertIsNone(connection._transaction)
                if expects_error:
                    self.assertIs(connection._aborted_transaction_error, error)
                else:
                    self.assertIsNone(connection._aborted_transaction_error)

    @mock.patch("google.cloud.spanner_dbapi.connection.warnings.warn")
    def test_commit_in_autocommit_mode(self, mock_warn: mock.MagicMock) -> None:
        self._assert_autocommit_transaction_warning(
            mock_warn, method_name="commit", expect_warning=True
        )

    @mock.patch("google.cloud.spanner_dbapi.connection.warnings.warn")
    def test_commit_in_autocommit_mode_with_ignore_warnings(
        self, mock_warn: mock.MagicMock
    ) -> None:
        self._assert_autocommit_transaction_warning(
            mock_warn,
            method_name="commit",
            ignore_warnings=True,
            expect_warning=False,
        )

    def test_commit_database_error(self):
        from google.cloud.spanner_dbapi import Connection

        connection = Connection(INSTANCE)

        with pytest.raises(ValueError):
            connection.commit()

    @mock.patch.object(warnings, "warn")
    def test_rollback_spanner_transaction_not_started(self, mock_warn):
        self._under_test._spanner_transaction_started = False

        with mock.patch(
            "google.cloud.spanner_dbapi.connection.Connection._release_session"
        ) as mock_release:
            self._under_test.rollback()

        mock_release.assert_called()

    @mock.patch.object(warnings, "warn")
    def test_rollback(self, mock_warn):
        mock_transaction = mock.MagicMock()
        self._under_test._spanner_transaction_started = True
        self._under_test._transaction = mock_transaction
        mock_rollback = mock.MagicMock()
        mock_transaction.rollback = mock_rollback
        transaction_helper = self._under_test._transaction_helper
        transaction_helper._statement_result_details_list = [{}, {}]
        self._under_test._ddl_statements = [
            "CREATE TABLE t (id INT64) PRIMARY KEY (id)"
        ]
        with mock.patch(
            "google.cloud.spanner_dbapi.connection.Connection._release_session"
        ) as mock_release:
            self._under_test.rollback()

        self.assertEqual(len(transaction_helper._statement_result_details_list), 0)
        self.assertEqual(self._under_test._ddl_statements, [])
        mock_rollback.assert_called_once_with()
        mock_release.assert_called_once_with()

    @mock.patch("google.cloud.spanner_dbapi.connection.warnings.warn")
    def test_rollback_in_autocommit_mode(self, mock_warn: mock.MagicMock) -> None:
        self._assert_autocommit_transaction_warning(
            mock_warn, method_name="rollback", expect_warning=True
        )

    @mock.patch("google.cloud.spanner_dbapi.connection.warnings.warn")
    def test_commit_and_rollback_in_autocommit_mode_warning_matrix(
        self, mock_warn: mock.MagicMock
    ) -> None:
        cases = [
            ("commit_ignore_false", "commit", False, False, True),
            ("rollback_ignore_false", "rollback", False, False, True),
            ("rollback_ignore_true", "rollback", True, False, False),
            ("commit_explicit_begin", "commit", False, True, False),
            ("rollback_explicit_begin", "rollback", False, True, False),
        ]
        for label, method_name, ignore_warnings, mark_begin, expect_warning in cases:
            with self.subTest(label=label):
                self._assert_autocommit_transaction_warning(
                    mock_warn,
                    method_name=method_name,
                    ignore_warnings=ignore_warnings,
                    mark_begin=mark_begin,
                    expect_warning=expect_warning,
                )

    def test_start_batch_dml_batch_mode_active(self):
        self._under_test._batch_mode = BatchMode.DML
        cursor = self._under_test.cursor()

        with self.assertRaises(ProgrammingError):
            self._under_test.start_batch_dml(cursor)

    def test_start_batch_dml_connection_read_only(self):
        self._under_test.read_only = True
        cursor = self._under_test.cursor()

        with self.assertRaises(ProgrammingError):
            self._under_test.start_batch_dml(cursor)

    def test_start_batch_dml(self):
        cursor = self._under_test.cursor()

        self._under_test.start_batch_dml(cursor)

        self.assertEqual(self._under_test._batch_mode, BatchMode.DML)

    def test_execute_batch_dml_batch_mode_inactive(self):
        self._under_test._batch_mode = BatchMode.NONE

        with self.assertRaises(ProgrammingError):
            self._under_test.execute_batch_dml_statement(
                ParsedStatement(StatementType.UPDATE, Statement("sql"))
            )

    @mock.patch(
        "google.cloud.spanner_dbapi.batch_dml_executor.BatchDmlExecutor", autospec=True
    )
    def test_execute_batch_dml(self, mock_batch_dml_executor):
        self._under_test._batch_mode = BatchMode.DML
        self._under_test._batch_dml_executor = mock_batch_dml_executor

        parsed_statement = ParsedStatement(StatementType.UPDATE, Statement("sql"))
        self._under_test.execute_batch_dml_statement(parsed_statement)

        mock_batch_dml_executor.execute_statement.assert_called_once_with(
            parsed_statement
        )

    @mock.patch(
        "google.cloud.spanner_dbapi.batch_dml_executor.BatchDmlExecutor", autospec=True
    )
    def test_run_batch_batch_mode_inactive(self, mock_batch_dml_executor):
        self._under_test._batch_mode = BatchMode.NONE
        self._under_test._batch_dml_executor = mock_batch_dml_executor

        with self.assertRaises(ProgrammingError):
            self._under_test.run_batch()

    @mock.patch(
        "google.cloud.spanner_dbapi.batch_dml_executor.BatchDmlExecutor", autospec=True
    )
    def test_run_batch(self, mock_batch_dml_executor):
        self._under_test._batch_mode = BatchMode.DML
        self._under_test._batch_dml_executor = mock_batch_dml_executor

        self._under_test.run_batch()

        mock_batch_dml_executor.run_batch_dml.assert_called_once_with()
        self.assertEqual(self._under_test._batch_mode, BatchMode.NONE)
        self.assertEqual(self._under_test._batch_dml_executor, None)

    def test_run_batch_read_only_set_after_start(self):
        for autocommit in (True, False):
            with self.subTest(autocommit=autocommit):
                connection = self._make_connection()
                connection.autocommit = autocommit
                connection.transaction_checkout = mock.Mock()
                cursor = connection.cursor()
                connection.start_batch_dml(cursor)
                connection.execute_batch_dml_statement(
                    ParsedStatement(
                        StatementType.INSERT, Statement("INSERT INTO t (c) VALUES (1)")
                    )
                )
                connection.read_only = True

                with mock.patch.object(
                    connection.database, "run_in_transaction"
                ) as run_in_transaction:
                    with self.assertRaisesRegex(ProgrammingError, "read-only mode"):
                        connection.run_batch()

                run_in_transaction.assert_not_called()
                connection.transaction_checkout.assert_not_called()
                self.assertEqual(connection._batch_mode, BatchMode.NONE)
                self.assertIsNone(connection._batch_dml_executor)

    @mock.patch(
        "google.cloud.spanner_dbapi.batch_dml_executor.BatchDmlExecutor", autospec=True
    )
    def test_abort_batch_batch_mode_inactive(self, mock_batch_dml_executor):
        self._under_test._batch_mode = BatchMode.NONE
        self._under_test._batch_dml_executor = mock_batch_dml_executor

        with self.assertRaises(ProgrammingError):
            self._under_test.abort_batch()

    @mock.patch(
        "google.cloud.spanner_dbapi.batch_dml_executor.BatchDmlExecutor", autospec=True
    )
    def test_abort_dml_batch(self, mock_batch_dml_executor):
        self._under_test._batch_mode = BatchMode.DML
        self._under_test._batch_dml_executor = mock_batch_dml_executor

        self._under_test.abort_batch()

        self.assertEqual(self._under_test._batch_mode, BatchMode.NONE)
        self.assertEqual(self._under_test._batch_dml_executor, None)

    def test_start_batch_ddl_rejects_closed_connection(self):
        connection = self._make_connection()
        connection.close()
        with self.assertRaisesRegex(InterfaceError, "Connection is already closed"):
            connection.start_batch_ddl()

    def test_start_batch_ddl_rejects_missing_database(self):
        no_database_connection = Connection(mock.MagicMock(), database=None)
        with self.assertRaisesRegex(
            ValueError, "Database needs to be passed for this operation"
        ):
            no_database_connection.start_batch_ddl()

    def test_start_batch_ddl_rejects_when_batch_already_active(self):
        ddl_connection = self._make_connection()
        ddl_connection.start_batch_ddl()
        with self.assertRaisesRegex(
            ProgrammingError,
            "Cannot start a DDL batch when a batch is already active",
        ):
            ddl_connection.start_batch_ddl()

        dml_connection = self._make_connection()
        dml_connection.start_batch_dml(dml_connection.cursor())
        with self.assertRaisesRegex(
            ProgrammingError,
            "Cannot start a DDL batch when a batch is already active",
        ):
            dml_connection.start_batch_ddl()

    def test_start_batch_ddl_rejects_read_only_connection(self):
        read_only_connection = self._make_connection()
        read_only_connection.read_only = True
        with self.assertRaisesRegex(
            ProgrammingError,
            "Cannot start a DDL batch when the connection is in read-only mode",
        ):
            read_only_connection.start_batch_ddl()

    def test_start_batch_ddl_rejects_begun_or_active_transaction(self):
        begun_connection = self._make_connection()
        begun_connection.begin()
        with self.assertRaisesRegex(
            ProgrammingError,
            "Cannot start a DDL batch when a transaction has begun",
        ):
            begun_connection.start_batch_ddl()

        started_transaction_connection = self._make_connection()
        started_transaction_connection._spanner_transaction_started = True
        with self.assertRaisesRegex(
            ProgrammingError,
            "Cannot start a DDL batch while a transaction is active",
        ):
            started_transaction_connection.start_batch_ddl()

        aborted_transaction_connection = self._make_connection()
        aborted_transaction_connection._mark_transaction_aborted(
            RuntimeError("aborted")
        )
        with self.assertRaisesRegex(
            ProgrammingError,
            "Cannot start a DDL batch while a transaction is active",
        ):
            aborted_transaction_connection.start_batch_ddl()

    def test_execute_batch_ddl_statement_requires_ddl_batch(self):
        connection = self._make_connection()
        with self.assertRaisesRegex(
            ProgrammingError, "Cannot execute statement when the BatchMode is not DDL"
        ):
            connection._execute_batch_ddl_statement(
                "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
            )

    def test_ddl_batch_run_and_abort_lifecycle(self):
        connection = self._make_connection()
        self.assertFalse(connection.is_ddl_batch_active)
        self.assertFalse(connection.is_dml_batch_active)

        connection.start_batch_ddl()
        self.assertTrue(connection.is_ddl_batch_active)
        self.assertFalse(connection.is_dml_batch_active)

        connection._execute_batch_ddl_statement(
            "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        )

        with mock.patch.object(connection.database, "update_ddl") as mock_update_ddl:
            connection.abort_batch()
            self.assertFalse(connection.is_ddl_batch_active)
            self.assertIsNone(connection._batch_ddl_executor)
            mock_update_ddl.assert_not_called()

            connection.start_batch_ddl()
            connection._execute_batch_ddl_statement(
                "CREATE TABLE t2 (id INT64) PRIMARY KEY (id)"
            )
            self.assertIsNone(connection.run_batch())
            self.assertFalse(connection.is_ddl_batch_active)
            self.assertIsNone(connection._batch_ddl_executor)
            mock_update_ddl.assert_called_once_with(
                ["CREATE TABLE t2 (id INT64) PRIMARY KEY (id)"]
            )
            mock_update_ddl.return_value.result.assert_called_once_with()

    def test_close_clears_active_ddl_batch(self):
        connection = self._make_connection()
        connection.start_batch_ddl()
        connection._execute_batch_ddl_statement(
            "CREATE TABLE t3 (id INT64) PRIMARY KEY (id)"
        )
        connection.close()
        self.assertFalse(connection.is_ddl_batch_active)
        self.assertIsNone(connection._batch_ddl_executor)

    def test_is_dml_batch_active_property(self):
        dml_connection = self._make_connection()
        dml_connection.start_batch_dml(dml_connection.cursor())
        self.assertTrue(dml_connection.is_dml_batch_active)
        self.assertFalse(dml_connection.is_ddl_batch_active)
        dml_connection.abort_batch()
        self.assertFalse(dml_connection.is_dml_batch_active)

    def test_ddl_batch_blocks_autocommit_and_read_only_setters(self):
        connection = self._make_connection()
        connection.autocommit = True
        connection.start_batch_ddl()

        for target in (True, False):
            with self.assertRaisesRegex(
                ProgrammingError,
                "Setting autocommit is not allowed while a DDL batch is active",
            ):
                connection.autocommit = target
            with self.assertRaisesRegex(
                ProgrammingError,
                "Setting read_only is not allowed while a DDL batch is active",
            ):
                connection.read_only = target
        self.assertTrue(connection.autocommit)
        self.assertFalse(connection.read_only)
        self.assertTrue(connection.is_ddl_batch_active)

    def test_ddl_batch_blocks_transaction_operations(self):
        connection = self._make_connection()
        connection.start_batch_ddl()

        self.assertFalse(connection._client_transaction_started)

        with self.assertRaisesRegex(
            ProgrammingError,
            "Beginning a new transaction is not allowed while a DDL batch is active",
        ):
            connection.begin()

        with self.assertRaisesRegex(
            ProgrammingError,
            "Transaction checkout is not allowed while a DDL batch is active",
        ):
            connection.transaction_checkout()

        with self.assertRaisesRegex(
            ProgrammingError,
            "Snapshot checkout is not allowed while a DDL batch is active",
        ):
            connection.snapshot_checkout()

        with self.assertRaisesRegex(
            ProgrammingError,
            "Transaction checkout is not allowed while a DDL batch is active",
        ):
            connection.run_statement(Statement("SELECT 1"))

        with self.assertRaisesRegex(
            ProgrammingError, "Commit is not allowed while a DDL batch is active"
        ):
            connection.commit()

        with self.assertRaisesRegex(
            ProgrammingError, "Rollback is not allowed while a DDL batch is active"
        ):
            connection.rollback()

        self.assertTrue(connection.is_ddl_batch_active)

    def test_ddl_batch_blocks_partition_operations(self):
        connection = self._make_connection()
        connection.start_batch_ddl()

        partition_parsed = ParsedStatement(
            StatementType.CLIENT_SIDE,
            Statement("PARTITION SELECT 1"),
            client_side_statement_params=["SELECT 1"],
        )
        with self.assertRaisesRegex(
            ProgrammingError,
            "Partitioned query is not allowed while a DDL batch is active",
        ):
            connection.partition_query(partition_parsed)

        with self.assertRaisesRegex(
            ProgrammingError,
            "Partitioned query is not allowed while a DDL batch is active",
        ):
            connection.run_partitioned_query(partition_parsed)

        with self.assertRaisesRegex(
            ProgrammingError,
            "Running a partition is not allowed while a DDL batch is active",
        ):
            connection.run_partition("encoded-partition-id")

        self.assertTrue(connection.is_ddl_batch_active)

    def test_context_exit_aborts_active_ddl_batch_on_exception(self):
        connection = self._make_connection()
        with self.assertRaisesRegex(RuntimeError, "boom"):
            with connection:
                connection.start_batch_ddl()
                connection._execute_batch_ddl_statement(
                    "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
                )
                raise RuntimeError("boom")

        self.assertTrue(connection.is_closed)
        self.assertFalse(connection.is_ddl_batch_active)
        self.assertIsNone(connection._batch_ddl_executor)

    def test_context_exit_rejects_active_ddl_batch_without_exception(self):
        connection = self._make_connection()
        with self.assertRaisesRegex(
            ProgrammingError, "Commit is not allowed while a DDL batch is active"
        ):
            with connection:
                connection.start_batch_ddl()

        self.assertTrue(connection.is_closed)
        self.assertFalse(connection.is_ddl_batch_active)

    def test_mark_transaction_aborted_and_reset_for_retry_clear_batch_executors(self):
        aborted_dml_connection = self._make_connection()
        aborted_dml_connection.start_batch_dml(aborted_dml_connection.cursor())
        aborted_dml_connection._mark_transaction_aborted(RuntimeError("aborted"))
        self.assertFalse(aborted_dml_connection.is_dml_batch_active)
        self.assertIsNone(aborted_dml_connection._batch_dml_executor)
        self.assertIsNone(aborted_dml_connection._batch_ddl_executor)

        retried_dml_connection = self._make_connection()
        retried_dml_connection.start_batch_dml(retried_dml_connection.cursor())
        retried_dml_connection._reset_for_retry()
        self.assertFalse(retried_dml_connection.is_dml_batch_active)
        self.assertIsNone(retried_dml_connection._batch_dml_executor)
        self.assertIsNone(retried_dml_connection._batch_ddl_executor)

    def test_run_batch_ddl_failure_clears_batch_state(self):
        from google.api_core.exceptions import InvalidArgument

        connection = self._make_connection()
        connection.start_batch_ddl()
        connection._execute_batch_ddl_statement(
            "CREATE TABLE t1 (id INT64) PRIMARY KEY (id)"
        )

        with mock.patch.object(
            connection.database,
            "update_ddl",
            side_effect=InvalidArgument("Bad DDL syntax"),
        ):
            with self.assertRaisesRegex(ProgrammingError, "Bad DDL syntax"):
                connection.run_batch()

        self.assertFalse(connection.is_ddl_batch_active)
        self.assertIsNone(connection._batch_ddl_executor)

    def test_set_autocommit_dml_mode_with_autocommit_false(self) -> None:
        self.assertEqual(
            self._under_test.autocommit_dml_mode, AutocommitDmlMode.TRANSACTIONAL
        )
        self._under_test.autocommit = False
        self._assert_set_autocommit_dml_mode_rejected(
            ProgrammingError,
            "Cannot set autocommit DML mode while not in autocommit mode "
            "or while a transaction is active.",
        )

    def test_set_autocommit_dml_mode_with_explicit_begin_in_autocommit(self) -> None:
        self._under_test.autocommit = True
        self._under_test.begin()
        self._assert_set_autocommit_dml_mode_rejected(
            ProgrammingError,
            "Cannot set autocommit DML mode while not in autocommit mode "
            "or while a transaction is active.",
        )

    def test_set_autocommit_dml_mode_with_readonly(self) -> None:
        self._under_test.autocommit = True
        self._under_test.read_only = True
        self._assert_set_autocommit_dml_mode_rejected(
            ProgrammingError,
            "Cannot set autocommit DML mode for a read-only connection.",
        )

    def test_set_autocommit_dml_mode_with_batch_mode(self) -> None:
        self._under_test.autocommit = True
        self._under_test.start_batch_dml(self._under_test.cursor())
        self._assert_set_autocommit_dml_mode_rejected(
            ProgrammingError,
            "Cannot set autocommit DML mode while in a batch.",
        )

    def test_set_autocommit_dml_mode_when_closed(self) -> None:
        self._under_test.autocommit = True
        self._under_test.close()
        parsed_statement = self._make_set_autocommit_dml_mode_statement(
            "PARTITIONED_NON_ATOMIC"
        )
        with self.assertRaisesRegex(InterfaceError, "^Connection is already closed$"):
            self._under_test._set_autocommit_dml_mode(parsed_statement)

        self.assertEqual(
            self._under_test.autocommit_dml_mode, AutocommitDmlMode.TRANSACTIONAL
        )

    def test_set_autocommit_dml_mode(self) -> None:
        self.assertEqual(
            self._under_test.autocommit_dml_mode, AutocommitDmlMode.TRANSACTIONAL
        )
        self._under_test.autocommit = True

        self._under_test._set_autocommit_dml_mode(
            self._make_set_autocommit_dml_mode_statement("partitioned_non_atomic")
        )
        self.assertEqual(
            self._under_test.autocommit_dml_mode,
            AutocommitDmlMode.PARTITIONED_NON_ATOMIC,
        )

        self._under_test._set_autocommit_dml_mode(
            self._make_set_autocommit_dml_mode_statement("TRANSACTIONAL")
        )
        self.assertEqual(
            self._under_test.autocommit_dml_mode,
            AutocommitDmlMode.TRANSACTIONAL,
        )

        self._under_test.set_autocommit_dml_mode(
            AutocommitDmlMode.PARTITIONED_NON_ATOMIC
        )
        self.assertEqual(
            self._under_test.autocommit_dml_mode,
            AutocommitDmlMode.PARTITIONED_NON_ATOMIC,
        )

    @mock.patch("google.cloud.spanner_v1.database.Database", autospec=True)
    def test_run_prior_DDL_statements(self, mock_database):
        from google.cloud.spanner_dbapi import Connection, InterfaceError

        connection = Connection(INSTANCE, mock_database)

        connection.run_prior_DDL_statements()
        mock_database.update_ddl.assert_not_called()

        ddl = ["ddl"]
        connection._ddl_statements = ddl

        connection.run_prior_DDL_statements()
        mock_database.update_ddl.assert_called_once_with(ddl)

        connection.is_closed = True

        with self.assertRaises(InterfaceError):
            connection.run_prior_DDL_statements()

    def test_run_prior_DDL_statements_database_error(self):
        from google.cloud.spanner_dbapi import Connection

        connection = Connection(INSTANCE)
        with pytest.raises(ValueError):
            connection.run_prior_DDL_statements()

    def test_as_context_manager(self):
        connection = self._make_connection()
        with connection as conn:
            self.assertEqual(conn, connection)

        self.assertTrue(connection.is_closed)

    def test_begin_cursor_closed(self):
        self._under_test.close()

        with self.assertRaises(InterfaceError):
            self._under_test.begin()

        self.assertEqual(self._under_test._transaction_begin_marked, False)

    def test_begin_transaction_begin_marked(self):
        self._under_test._transaction_begin_marked = True

        with self.assertRaises(OperationalError):
            self._under_test.begin()

    def test_begin_transaction_started(self):
        self._under_test._spanner_transaction_started = True

        with self.assertRaises(OperationalError):
            self._under_test.begin()

        self.assertEqual(self._under_test._transaction_begin_marked, False)

    def test_begin(self):
        self._under_test.begin()

        self.assertEqual(self._under_test._transaction_begin_marked, True)

    def test_validate_ok(self):
        connection = self._make_connection()

        # mock snapshot context manager
        snapshot_obj = mock.Mock()
        snapshot_obj.execute_sql = mock.Mock(return_value=[[1]])

        snapshot_ctx = mock.Mock()
        snapshot_ctx.__enter__ = mock.Mock(return_value=snapshot_obj)
        snapshot_ctx.__exit__ = exit_ctx_func
        snapshot_method = mock.Mock(return_value=snapshot_ctx)

        connection.database.snapshot = snapshot_method

        connection.validate()
        snapshot_obj.execute_sql.assert_called_once_with("SELECT 1")

    def test_validate_fail(self):
        from google.cloud.spanner_dbapi.exceptions import OperationalError

        connection = self._make_connection()

        # mock snapshot context manager
        snapshot_obj = mock.Mock()
        snapshot_obj.execute_sql = mock.Mock(return_value=[[3]])

        snapshot_ctx = mock.Mock()
        snapshot_ctx.__enter__ = mock.Mock(return_value=snapshot_obj)
        snapshot_ctx.__exit__ = exit_ctx_func
        snapshot_method = mock.Mock(return_value=snapshot_ctx)

        connection.database.snapshot = snapshot_method

        with self.assertRaises(OperationalError):
            connection.validate()

        snapshot_obj.execute_sql.assert_called_once_with("SELECT 1")

    def test_validate_error(self):
        from google.cloud.exceptions import NotFound

        connection = self._make_connection()

        # mock snapshot context manager
        snapshot_obj = mock.Mock()
        snapshot_obj.execute_sql = mock.Mock(side_effect=NotFound("Not found"))

        snapshot_ctx = mock.Mock()
        snapshot_ctx.__enter__ = mock.Mock(return_value=snapshot_obj)
        snapshot_ctx.__exit__ = exit_ctx_func
        snapshot_method = mock.Mock(return_value=snapshot_ctx)

        connection.database.snapshot = snapshot_method

        with self.assertRaises(NotFound):
            connection.validate()

        snapshot_obj.execute_sql.assert_called_once_with("SELECT 1")

    def test_validate_database_error(self):
        from google.cloud.spanner_dbapi import Connection

        connection = Connection(INSTANCE)

        with pytest.raises(ValueError):
            connection.validate()

    def test_validate_closed(self):
        from google.cloud.spanner_dbapi.exceptions import InterfaceError

        connection = self._make_connection()
        connection.close()

        with self.assertRaises(InterfaceError):
            connection.validate()

    def test_staleness_default_valid_options_and_reset(self) -> None:
        """Check default staleness, all four valid timestamp bounds, and reset to None."""
        valid_options = [
            {"read_timestamp": self._UTC_TIMESTAMP},
            {"min_read_timestamp": self._UTC_TIMESTAMP},
            {"max_staleness": self._STALENESS_DURATION},
            {"exact_staleness": self._STALENESS_DURATION},
        ]
        for staleness_option in valid_options:
            with self.subTest(staleness_option=staleness_option):
                connection = self._make_connection()
                self.assertEqual(connection.staleness, {})
                connection.staleness = staleness_option
                self.assertEqual(connection.staleness, staleness_option)
                connection.staleness = None
                self.assertEqual(connection.staleness, {})

    def test_staleness_invalid_value(self) -> None:
        """Check that `staleness` accepts only a single recognized timestamp bound."""
        initial_staleness = {"read_timestamp": self._UTC_TIMESTAMP}
        invalid_options = [
            ("unknown_key", {"something": 4}),
            ("empty_dict", {}),
            (
                "multiple_valid_keys",
                {
                    "read_timestamp": self._UTC_TIMESTAMP,
                    "max_staleness": self._STALENESS_DURATION,
                },
            ),
        ]
        for label, invalid_option in invalid_options:
            with self.subTest(label=label):
                connection = self._make_connection()
                connection.staleness = initial_staleness
                with self.assertRaisesRegex(ValueError, self._STALENESS_INVALID_ERROR):
                    connection.staleness = invalid_option
                self.assertEqual(connection.staleness, initial_staleness)

    def test_staleness_inside_transaction(self) -> None:
        """Check that `staleness` cannot change while a transaction is in progress."""
        initial_staleness = {"read_timestamp": self._UTC_TIMESTAMP}
        rejected_updates = [
            ("unset_to_value", None, initial_staleness, {}),
            (
                "different_value_same_key",
                initial_staleness,
                {"read_timestamp": self._SECOND_UTC_TIMESTAMP},
                initial_staleness,
            ),
            (
                "different_key",
                initial_staleness,
                {"exact_staleness": self._STALENESS_DURATION},
                initial_staleness,
            ),
            ("clear_to_none", initial_staleness, None, initial_staleness),
        ]
        for (
            label,
            initial_value,
            candidate_value,
            expected_remaining,
        ) in rejected_updates:
            with self.subTest(label=label):
                connection = self._make_connection()
                if initial_value is not None:
                    connection.staleness = initial_value
                connection._spanner_transaction_started = True

                with self.assertRaisesRegex(
                    ValueError, self._STALENESS_ACTIVE_TRANSACTION_ERROR
                ):
                    connection.staleness = candidate_value
                self.assertEqual(connection.staleness, expected_remaining)

        connection = self._make_connection()
        connection._spanner_transaction_started = True
        # Assigning None while already unset is a no-op.
        connection.staleness = None
        self.assertEqual(connection.staleness, {})

        connection._spanner_transaction_started = False
        connection.staleness = {"exact_staleness": self._STALENESS_DURATION}
        self.assertEqual(
            connection.staleness, {"exact_staleness": self._STALENESS_DURATION}
        )
        connection.staleness = None
        self.assertEqual(connection.staleness, {})

    def test_staleness_inside_transaction_same_value(self):
        """
        Verify that setting `staleness` to the same value in a transaction is allowed.
        """
        connection = self._make_connection()
        connection.staleness = {"read_timestamp": datetime.datetime(2021, 9, 21)}
        connection._spanner_transaction_started = True
        connection._transaction = mock.Mock()

        connection.staleness = {"read_timestamp": datetime.datetime(2021, 9, 21)}
        self.assertEqual(
            connection.staleness, {"read_timestamp": datetime.datetime(2021, 9, 21)}
        )

    def test_staleness_multi_use(self):
        """
        Check that `staleness` option is correctly
        sent to the `Snapshot()` constructor.

        READ_ONLY, NOT AUTOCOMMIT
        """
        timestamp = datetime.datetime(2021, 9, 20)

        connection = self._make_connection()
        connection._session = "session"
        connection.read_only = True
        connection.staleness = {"read_timestamp": timestamp}

        with mock.patch(
            "google.cloud.spanner_dbapi.connection.Snapshot"
        ) as snapshot_mock:
            connection.snapshot_checkout()

        snapshot_mock.assert_called_with(
            "session", multi_use=True, read_timestamp=timestamp
        )

    @mock.patch("google.cloud.spanner_dbapi.cursor.PeekIterator")
    def test_staleness_single_use_autocommit(self, MockedPeekIterator):
        """
        Check that `staleness` option is correctly
        sent to the snapshot context manager.

        NOT READ_ONLY, AUTOCOMMIT
        """
        timestamp = datetime.datetime(2021, 9, 20)

        connection = self._make_connection()
        connection._session_checkout = mock.MagicMock(autospec=True)

        connection.autocommit = True
        connection.staleness = {"read_timestamp": timestamp}

        # mock snapshot context manager
        snapshot_obj = mock.Mock()
        _result_set = mock.Mock()
        snapshot_obj.execute_sql.return_value = _result_set
        _result_set.stats = None

        snapshot_ctx = mock.Mock()
        snapshot_ctx.__enter__ = mock.Mock(return_value=snapshot_obj)
        snapshot_ctx.__exit__ = exit_ctx_func
        snapshot_method = mock.Mock(return_value=snapshot_ctx)

        connection.database.snapshot = snapshot_method

        cursor = connection.cursor()
        cursor.execute("SELECT 1")

        connection.database.snapshot.assert_called_with(read_timestamp=timestamp)

    @mock.patch("google.cloud.spanner_dbapi.cursor.PeekIterator")
    def test_staleness_single_use_readonly_autocommit(self, MockedPeekIterator):
        """
        Check that `staleness` option is correctly sent to the
        snapshot context manager while in `autocommit` mode.

        READ_ONLY, AUTOCOMMIT
        """
        timestamp = datetime.datetime(2021, 9, 20)

        connection = self._make_connection()
        connection.autocommit = True
        connection.read_only = True
        connection._session_checkout = mock.MagicMock(autospec=True)

        connection.staleness = {"read_timestamp": timestamp}

        # mock snapshot context manager
        snapshot_obj = mock.Mock()
        _result_set = mock.Mock()
        _result_set.stats = None

        snapshot_obj.execute_sql.return_value = _result_set

        snapshot_ctx = mock.Mock()
        snapshot_ctx.__enter__ = mock.Mock(return_value=snapshot_obj)
        snapshot_ctx.__exit__ = exit_ctx_func
        snapshot_method = mock.Mock(return_value=snapshot_ctx)

        connection.database.snapshot = snapshot_method

        cursor = connection.cursor()
        cursor.execute("SELECT 1")

        connection.database.snapshot.assert_called_with(read_timestamp=timestamp)

    def test_request_priority(self):
        from google.cloud.spanner_dbapi.parsed_statement import Statement
        from google.cloud.spanner_v1 import RequestOptions

        sql = "SELECT 1"
        params = []
        param_types = {}
        priority = 2

        connection = self._make_connection()
        connection._spanner_transaction_started = True
        connection._transaction = mock.Mock()
        connection._transaction.execute_sql = mock.Mock()

        connection.request_priority = priority

        req_opts = RequestOptions(priority=priority)

        connection.run_statement(Statement(sql, params, param_types))

        connection._transaction.execute_sql.assert_called_with(
            sql, params, param_types=param_types, request_options=req_opts
        )
        assert connection.request_priority is None

        # check that priority is applied for only one request
        connection.run_statement(Statement(sql, params, param_types))

        connection._transaction.execute_sql.assert_called_with(
            sql, params, param_types=param_types, request_options=None
        )

    def test_custom_client_connection(self):
        from google.cloud.spanner_dbapi import connect

        client = _Client()
        connection = connect("test-instance", "test-database", client=client)
        self.assertTrue(connection.instance._client == client)

    def test_custom_database_role(self):
        from google.cloud.spanner_dbapi import connect

        role = "some_role"
        connection = connect(
            "test-instance",
            "test-database",
            project="test-project",
            database_role=role,
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": "none"},
        )
        self.assertEqual(connection.database.database_role, role)

    def test_invalid_custom_client_connection(self):
        from google.cloud.spanner_dbapi import connect

        client = _Client()
        with pytest.raises(ValueError):
            connect(
                "test-instance",
                "test-database",
                project="invalid_project",
                client=client,
            )

    def test_connection_wo_database(self):
        from google.cloud.spanner_dbapi import connect

        connection = connect(
            "test-instance",
            credentials=AnonymousCredentials(),
            project="test-project",
            client_options={"api_endpoint": "none"},
        )
        self.assertTrue(connection.database is None)

    def test_connect_w_instance_type_omni(self):
        from google.cloud.spanner_dbapi import connect
        from google.cloud.spanner_v1.client import InstanceType

        connection = connect(
            "test-instance",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": "omni-host:15000"},
            instance_type=InstanceType.OMNI,
        )
        self.assertEqual(connection.spanner_client.project, "default")
        self.assertEqual(connection.spanner_client.instance_type, InstanceType.OMNI)
        self.assertEqual(connection.spanner_client._host, "omni-host:15000")

    def test_connect_w_instance_type_omni_no_host_raises_error(self):
        from google.cloud.spanner_dbapi import connect
        from google.cloud.spanner_v1.client import InstanceType

        with self.assertRaises(ValueError) as ctx:
            connect(
                "test-instance",
                credentials=AnonymousCredentials(),
                instance_type=InstanceType.OMNI,
            )
        self.assertIn(
            "Host must be set for connecting to Spanner Omni instances",
            str(ctx.exception),
        )

    def test_connect_w_invalid_instance_type_raises_error(self):
        from google.cloud.spanner_dbapi import connect

        with self.assertRaises(ValueError) as ctx:
            connect(
                "test-instance",
                credentials=AnonymousCredentials(),
                instance_type="invalid-type",
            )
        self.assertIn(
            "instance_type must be one of 'cloud' or 'omni'", str(ctx.exception)
        )

    def test_connect_non_omni_client_options_end_to_end(self):
        from google.api_core.client_options import ClientOptions

        from google.cloud.spanner_dbapi import connect

        credentials = build_scoped_credentials()
        env_patch = {"SPANNER_DISABLE_BUILTIN_METRICS": "true"}

        with mock.patch.dict(os.environ, env_patch, clear=False):
            os.environ.pop("SPANNER_EMULATOR_HOST", None)

            conn_universe = connect(
                "test-instance",
                project="test-project",
                credentials=credentials,
                client_options=ClientOptions(universe_domain="custom-universe.test"),
            )
            self.assertEqual(
                conn_universe.spanner_client._client_options.universe_domain,
                "custom-universe.test",
            )
            self.assertEqual(
                conn_universe.spanner_client._host, "spanner.googleapis.com"
            )
            self.assertNotIn("client_options", conn_universe._connection_variables)

            conn_endpoint = connect(
                "test-instance",
                project="test-project",
                credentials=credentials,
                client_options={
                    "universe_domain": "custom-universe.test",
                    "api_endpoint": "spanner.custom-universe.test:443",
                },
            )
            self.assertEqual(
                conn_endpoint.spanner_client._client_options.universe_domain,
                "custom-universe.test",
            )
            self.assertEqual(
                conn_endpoint.spanner_client._host,
                "spanner.custom-universe.test:443",
            )
            self.assertNotIn("client_options", conn_endpoint._connection_variables)

            with self.assertRaisesRegex(ValueError, r"does not accept.*unknown_option"):
                connect(
                    "test-instance",
                    project="test-project",
                    credentials=credentials,
                    client_options={"unknown_option": "value"},
                )

    def test_partition_query_data_boost_enabled(self):
        from google.cloud.spanner_dbapi.parse_utils import classify_statement

        connection = self._make_connection(read_only=True, data_boost_enabled=True)
        batch_snapshot = mock.MagicMock()
        batch_snapshot.generate_query_batches.return_value = []
        batch_snapshot.get_batch_transaction_id.return_value = mock.MagicMock(
            transaction_id=b"tx", session_id="sess", read_timestamp=None
        )
        connection.database.batch_snapshot = mock.MagicMock(return_value=batch_snapshot)

        parsed_stmt = classify_statement("PARTITION SELECT 1")
        res = connection.partition_query(parsed_stmt)
        self.assertEqual(res, [])
        batch_snapshot.generate_query_batches.assert_called_once_with(
            "SELECT 1",
            None,
            None,
            query_options=None,
            data_boost_enabled=True,
        )

    def test_run_partitioned_query_data_boost_enabled(self):
        from google.cloud.spanner_dbapi.parse_utils import classify_statement

        connection = self._make_connection(read_only=True, data_boost_enabled=True)
        batch_snapshot = mock.MagicMock()
        batch_snapshot.run_partitioned_query.return_value = "merged_result_set"
        connection.database.batch_snapshot = mock.MagicMock(return_value=batch_snapshot)

        parsed_stmt = classify_statement("RUN PARTITIONED QUERY SELECT 1")
        res = connection.run_partitioned_query(parsed_stmt)
        self.assertEqual(res, "merged_result_set")
        batch_snapshot.run_partitioned_query.assert_called_once_with(
            "SELECT 1",
            None,
            None,
            data_boost_enabled=True,
        )


class TestConnectionStateLifecycle(unittest.TestCase):
    """Focused unit tests for internal ConnectionState wiring on Connection."""

    @staticmethod
    def _make_stub_connection(*, with_database: bool = True) -> Connection:
        instance = _Client().instance(INSTANCE)
        database = instance.database(DATABASE) if with_database else None
        return Connection(instance, database)

    @staticmethod
    def _make_transactional_connection() -> Connection:
        connection = TestConnectionStateLifecycle._make_stub_connection()
        connection._connection_state = create_initial_connection_state(
            default_type=ConnectionStateType.TRANSACTIONAL
        )
        return connection

    def test_initializes_internal_non_transactional_connection_state(self):
        for with_database in (True, False):
            with self.subTest(with_database=with_database):
                connection = self._make_stub_connection(with_database=with_database)
                self.assertIsInstance(connection._connection_state, ConnectionState)
                self.assertIs(
                    connection._connection_state.state_type,
                    ConnectionStateType.NON_TRANSACTIONAL,
                )

    def test_is_in_transaction_tracks_autocommit_begin_and_batch_mode(self):
        cases = (
            ("implicit_transaction", False, False, BatchMode.NONE, True),
            ("autocommit_idle", True, False, BatchMode.NONE, False),
            ("autocommit_explicit_begin", True, True, BatchMode.NONE, True),
            ("implicit_tx_dml_batch", False, False, BatchMode.DML, True),
            ("autocommit_dml_batch", True, False, BatchMode.DML, False),
            ("implicit_tx_ddl_batch", False, False, BatchMode.DDL, False),
            ("explicit_begin_ddl_batch", True, True, BatchMode.DDL, False),
        )
        for label, autocommit, explicit_begin, batch_mode, expected in cases:
            with self.subTest(case=label):
                connection = self._make_stub_connection()
                connection.autocommit = autocommit
                if explicit_begin:
                    connection.begin()
                connection._batch_mode = batch_mode
                self.assertIs(connection._is_in_transaction, expected)

    def test_set_property_stages_transactional_changes_when_in_transaction(self):
        connection = self._make_transactional_connection()

        connection._set_property(DATA_BOOST_ENABLED, True)

        self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
        self.assertTrue(connection._connection_state.has_transactional_changes())
        committed_values = connection._connection_state.get_all_values(
            include_uncommitted=False
        )
        self.assertFalse(committed_values[DATA_BOOST_ENABLED.key].value)

    def test_set_property_writes_committed_state_when_autocommit_enabled(self):
        connection = self._make_transactional_connection()
        connection.autocommit = True

        connection._set_property(AUTO_PARTITION_MODE, True)

        self.assertTrue(connection._get_property(AUTO_PARTITION_MODE))
        self.assertFalse(connection._connection_state.has_transactional_changes())
        committed_values = connection._connection_state.get_all_values(
            include_uncommitted=False
        )
        self.assertTrue(committed_values[AUTO_PARTITION_MODE.key].value)

    def test_set_property_writes_committed_state_when_in_ddl_batch(self):
        connection = self._make_transactional_connection()
        connection._batch_mode = BatchMode.DDL

        connection._set_property(DATA_BOOST_ENABLED, True)

        self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
        self.assertFalse(connection._connection_state.has_transactional_changes())
        committed_values = connection._connection_state.get_all_values(
            include_uncommitted=False
        )
        self.assertTrue(committed_values[DATA_BOOST_ENABLED.key].value)

    def test_autocommit_true_commits_staged_and_local_properties(self):
        connection = self._make_transactional_connection()
        connection._set_property(DATA_BOOST_ENABLED, True)
        connection._connection_state.set_local_value(
            AUTO_PARTITION_MODE, True, in_transaction=True
        )

        connection.autocommit = True

        self.assertTrue(connection.autocommit)
        self.assertFalse(connection._connection_state.has_transactional_changes())
        self.assertTrue(connection._get_property(DATA_BOOST_ENABLED))
        self.assertFalse(connection._get_property(AUTO_PARTITION_MODE))

    def test_autocommit_true_skips_commit_when_explicit_begin_is_active(self):
        connection = self._make_transactional_connection()
        connection.begin()
        connection._set_property(DATA_BOOST_ENABLED, True)

        connection.autocommit = True

        self.assertTrue(connection.autocommit)
        self.assertTrue(connection._is_in_transaction)
        self.assertTrue(connection._connection_state.has_transactional_changes())

    def test_run_statement_preserves_enclosing_statement_scope(self):
        connection = self._make_stub_connection()
        observed_tags = []
        transaction = mock.Mock()
        transaction.execute_sql.side_effect = lambda *args, **kwargs: (
            observed_tags.append(connection._get_property(STATEMENT_TAG))
        )
        connection._transaction = transaction
        connection._spanner_transaction_started = True

        with connection._connection_state.statement_scope({STATEMENT_TAG: "outer-tag"}):
            connection.run_statement(Statement("SELECT 1"))
            self.assertEqual(connection._get_property(STATEMENT_TAG), "outer-tag")

        self.assertEqual(observed_tags, ["outer-tag"])
        self.assertIsNone(connection._get_property(STATEMENT_TAG))

    def test_run_partition_adopts_and_clears_statement_scope(self):
        from google.cloud.spanner_dbapi import partition_helper
        from google.cloud.spanner_v1 import BatchTransactionId

        connection = self._make_stub_connection()
        observed_tags = []
        batch_snapshot = mock.MagicMock()
        batch_snapshot.process.side_effect = lambda _partition: (
            observed_tags.append(connection._get_property(STATEMENT_TAG)) or "rows"
        )
        connection._database.batch_snapshot = mock.Mock(return_value=batch_snapshot)
        encoded_partition = partition_helper.encode_to_string(
            BatchTransactionId(
                transaction_id=b"tx", session_id="session", read_timestamp=None
            ),
            {"partition": b"token"},
        )
        connection._connection_state.set_statement_scoped_value(
            STATEMENT_TAG, "run-partition-tag"
        )

        self.assertEqual(connection.run_partition(encoded_partition), "rows")
        self.assertEqual(observed_tags, ["run-partition-tag"])
        self.assertIsNone(connection._get_property(STATEMENT_TAG))


def exit_ctx_func(self, exc_type, exc_value, traceback):
    """Context __exit__ method mock."""
    pass


class _Client(object):
    def __init__(self, project="project_id"):
        self.project = project
        self.project_name = "projects/" + self.project
        self._client_context = None

    def instance(self, instance_id="instance_id"):
        return _Instance(name=instance_id, client=self)


class _Instance(object):
    def __init__(self, name="instance_id", client=None, experimental_host=None):
        self.name = name
        self._client = client
        self.experimental_host = experimental_host

    def database(
        self,
        database_id="database_id",
        pool=None,
        database_dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
        database_role=None,
        logger=None,
    ):
        return _Database(database_id, pool, database_dialect, database_role, logger)


class _Database(object):
    def __init__(
        self,
        database_id="database_id",
        pool=None,
        database_dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
        database_role=None,
        logger=None,
    ):
        self.name = database_id
        self.pool = pool
        self.database_dialect = database_dialect
        self.database_role = database_role
        self.logger = logger
