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

"""DB-API Connection for the Google Cloud Spanner."""

import copy
import functools
import logging
import warnings
import weakref
from typing import Any, Callable, Dict, Optional, Tuple, TypeVar, Union

from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import Aborted
from google.api_core.gapic_v1.client_info import ClientInfo
from google.auth.credentials import AnonymousCredentials, Credentials

from google.cloud import spanner_v1 as spanner
from google.cloud.spanner_dbapi import partition_helper
from google.cloud.spanner_dbapi._batch_ddl_executor import _BatchDdlExecutor
from google.cloud.spanner_dbapi._client_cache import (
    _DEFAULT_CLIENT_CACHE,
    _build_client_key,
    _close_client_resources,
)
from google.cloud.spanner_dbapi._connection_state import (
    ConnectionProperty,
    ConnectionState,
    ConnectionStateType,
)
from google.cloud.spanner_dbapi._connection_state.connection_properties import (
    create_initial_connection_state,
)
from google.cloud.spanner_dbapi.batch_dml_executor import BatchDmlExecutor, BatchMode
from google.cloud.spanner_dbapi.checksum import RETRY_ABORTED_ERROR
from google.cloud.spanner_dbapi.cursor import Cursor
from google.cloud.spanner_dbapi.exceptions import (
    InterfaceError,
    OperationalError,
    ProgrammingError,
    RetryAborted,
)
from google.cloud.spanner_dbapi.parsed_statement import (
    AutocommitDmlMode,
    ParsedStatement,
    Statement,
)
from google.cloud.spanner_dbapi.partition_helper import PartitionId
from google.cloud.spanner_dbapi.transaction_helper import TransactionRetryHelper
from google.cloud.spanner_dbapi.version import DEFAULT_USER_AGENT, PY_VERSION
from google.cloud.spanner_v1 import RequestOptions, TransactionOptions
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from google.cloud.spanner_v1.snapshot import Snapshot

_LOGGER = logging.getLogger(__name__)
_PropertyValueT = TypeVar("_PropertyValueT")

CLIENT_TRANSACTION_NOT_STARTED_WARNING = (
    "This method is non-operational as a transaction has not been started."
)
_ABORTED_TRANSACTION_ERROR = (
    "This transaction has already been aborted. "
    "Rollback this transaction to start a new one."
)


def _check_not_in_ddl_batch(
    operation: str,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """``Connection`` method decorator that rejects calls during a DDL batch."""

    def decorator(function: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(function)
        def wrapper(connection, *args, **kwargs):
            connection._ensure_not_in_ddl_batch(operation)
            return function(connection, *args, **kwargs)

        return wrapper

    return decorator


def check_not_closed(function):
    """`Connection` class methods decorator.

    Raise an exception if the connection is closed.

    :raises: :class:`InterfaceError` if the connection is closed.
    """

    def wrapper(connection, *args, **kwargs):
        if connection.is_closed:
            raise InterfaceError("Connection is already closed")

        return function(connection, *args, **kwargs)

    return wrapper


class Connection:
    """Representation of a DB-API connection to a Cloud Spanner database.

    You most likely don't need to instantiate `Connection` objects
    directly, use the `connect` module function instead.

    :type instance: :class:`~google.cloud.spanner_v1.instance.Instance`
    :param instance: Cloud Spanner instance to connect to.

    :type database: :class:`~google.cloud.spanner_v1.database.Database`
    :param database: The database to which the connection is linked.

    :type read_only: bool
    :param read_only:
        Flag to indicate that the connection may only execute queries and no update or DDL statements.
        If True, the connection will use a single use read-only transaction with strong timestamp
        bound for each new statement, and will immediately see any changes that have been committed by
        any other transaction.
        If autocommit is false, the connection will automatically start a new multi use read-only transaction
        with strong timestamp bound when the first statement is executed. This read-only transaction will be
        used for all subsequent statements until either commit() or rollback() is called on the connection. The
        read-only transaction will read from a consistent snapshot of the database at the time that the
        transaction started. This means that the transaction will not see any changes that have been
        committed by other transactions since the start of the read-only transaction. Commit or rolling back
        the read-only transaction is semantically the same, and only indicates that the read-only transaction
        should end a that a new one should be started when the next statement is executed.

    :type data_boost_enabled: bool
    :param data_boost_enabled: (Optional) Whether to enable DataBoost for
        partitioned queries executed via this connection. Defaults to False.
        Note that DataBoost is only supported for partitioned query execution.

    :type auto_partition_mode: bool
    :param auto_partition_mode: (Optional) Whether to enable auto partition mode
        for queries executed via this connection. When True, queries on read-only
        or autocommit connections are automatically partitioned and executed in parallel.
        Defaults to False.

    :type timeout: Optional[float]
    :param timeout: (Optional) The amount of time, in seconds, to wait
                    for requests to complete.

    **kwargs: Initial value for connection variables.
    """

    def __init__(
        self,
        instance,
        database=None,
        read_only=False,
        data_boost_enabled=False,
        auto_partition_mode=False,
        timeout=None,
        **kwargs,
    ):
        self._instance = instance
        self._database = database
        self._ddl_statements = []

        self._transaction = None
        self._session = None
        self._snapshot = None

        self.is_closed = False
        self._autocommit = False
        # indicator to know if the session pool used by
        # this connection should be cleared on the
        # connection close
        self._own_pool = True
        self._own_client = False
        self._cache_finalizer: Optional[weakref.finalize] = None
        self._read_only = read_only
        self._data_boost_enabled = bool(data_boost_enabled)
        self._auto_partition_mode = bool(auto_partition_mode)
        self._staleness = None
        self.request_priority = None
        self.timeout = timeout
        self._transaction_begin_marked = False
        self._transaction_isolation_level = None
        # whether transaction started at Spanner. This means that we had
        # made at least one call to Spanner.
        self._spanner_transaction_started = False
        self._aborted_transaction_error: Optional[Exception] = None
        self._batch_mode = BatchMode.NONE
        self._batch_dml_executor: Optional[BatchDmlExecutor] = None
        self._batch_ddl_executor: Optional[_BatchDdlExecutor] = None
        self._transaction_helper = TransactionRetryHelper(self)
        self._autocommit_dml_mode: AutocommitDmlMode = AutocommitDmlMode.TRANSACTIONAL
        self._connection_variables = kwargs
        self._connection_state: ConnectionState = create_initial_connection_state(
            default_type=ConnectionStateType.NON_TRANSACTIONAL
        )

    @property
    def data_boost_enabled(self):
        """Flag: whether DataBoost is enabled for partitioned queries on this connection.

        Note that DataBoost is only supported for partitioned query execution.

        Returns:
            bool: True if DataBoost is enabled, False otherwise.
        """
        return self._data_boost_enabled

    @data_boost_enabled.setter
    def data_boost_enabled(self, value):
        """Change the DataBoost enablement state for partitioned queries on this connection.

        :type value: bool
        :param value: New data_boost_enabled state.
        """
        self._data_boost_enabled = bool(value)

    @property
    def auto_partition_mode(self):
        """Flag: whether auto partition mode is enabled for queries on this connection.

        When enabled, standard queries executed on read-only or autocommit connections
        are automatically partitioned and executed in parallel via run_partitioned_query.

        Returns:
            bool: True if auto partition mode is enabled, False otherwise.
        """
        return self._auto_partition_mode

    @auto_partition_mode.setter
    def auto_partition_mode(self, value):
        """Change the auto partition mode enablement state for this connection.

        :type value: bool
        :param value: New auto_partition_mode state.
        """
        self._auto_partition_mode = bool(value)

    @property
    def spanner_client(self):
        """Client for interacting with Cloud Spanner API. This property exposes
        the spanner client so that underlying methods can be accessed.
        """
        return self._instance._client

    @property
    def current_schema(self):
        """schema name for this connection.

        :rtype: str
        :returns: the current default schema of this connection. Currently, this
         is always "" for GoogleSQL and "public" for PostgreSQL databases.
        """
        if self.database is None:
            raise ValueError("database property not set on the connection")
        return self.database.default_schema_name

    def _ensure_not_in_ddl_batch(self, operation: str) -> None:
        """Raise ``ProgrammingError`` if an explicit DDL batch is active."""
        if self._batch_mode is BatchMode.DDL:
            raise ProgrammingError(
                f"{operation} is not allowed while a DDL batch is active."
            )

    def _clear_batch_state(self) -> None:
        """Reset active batch mode and release any batch executor."""
        self._batch_mode = BatchMode.NONE
        self._batch_dml_executor = None
        self._batch_ddl_executor = None

    @property
    def is_ddl_batch_active(self) -> bool:
        """Whether an explicit DDL batch is currently active on this connection."""
        return self._batch_mode is BatchMode.DDL

    @property
    def is_dml_batch_active(self) -> bool:
        """Whether an explicit DML batch is currently active on this connection."""
        return self._batch_mode is BatchMode.DML

    @property
    def autocommit(self):
        """Autocommit mode flag for this connection.

        :rtype: bool
        :returns: Autocommit mode flag value.
        """
        return self._autocommit

    @autocommit.setter
    @_check_not_in_ddl_batch("Setting autocommit")
    def autocommit(self, value):
        """Change this connection autocommit mode. Setting this value to True
        while a transaction is active will commit the current transaction.

        :type value: bool
        :param value: New autocommit mode state.
        """
        if (
            value
            and not self._autocommit
            and (
                self._spanner_transaction_started
                or self._ddl_statements
                or self._aborted_transaction_error is not None
                or (
                    not self._transaction_begin_marked
                    and self._connection_state.has_transactional_changes()
                )
            )
        ):
            self.commit()

        self._autocommit = value

    @property
    def database(self):
        """Database to which this connection relates.

        :rtype: :class:`~google.cloud.spanner_v1.database.Database`
        :returns: The related database object.
        """
        return self._database

    @property
    def autocommit_dml_mode(self):
        """Modes for executing DML statements in autocommit mode for this connection.

        The DML autocommit modes are:
        1) TRANSACTIONAL - DML statements are executed as single read-write transaction.
        After successful execution, the DML statement is guaranteed to have been applied
        exactly once to the database.

        2) PARTITIONED_NON_ATOMIC - DML statements are executed as partitioned DML transactions.
        If an error occurs during the execution of the DML statement, it is possible that the
        statement has been applied to some but not all of the rows specified in the statement.

        :rtype: :class:`~google.cloud.spanner_dbapi.parsed_statement.AutocommitDmlMode`
        """
        return self._autocommit_dml_mode

    @property
    def inside_transaction(self):
        warnings.warn(
            "This method is deprecated. Use _spanner_transaction_started field",
            DeprecationWarning,
        )
        return (
            self._transaction
            and not self._transaction.committed
            and not self._transaction.rolled_back
        )

    @property
    def _client_transaction_started(self):
        """Flag: whether transaction started at client side.

        Returns:
            bool: True if transaction started, False otherwise.
        """
        return (
            (not self._autocommit) or self._transaction_begin_marked
        ) and self._batch_mode is not BatchMode.DDL

    @property
    def _is_in_transaction(self) -> bool:
        """Whether a client transaction is active for ConnectionState scoping."""
        return self._client_transaction_started

    def _get_property(
        self, connection_property: ConnectionProperty[_PropertyValueT]
    ) -> _PropertyValueT:
        """Read the active value of ``connection_property`` from ConnectionState."""
        return self._connection_state.get_value(connection_property)

    def _set_property(
        self,
        connection_property: ConnectionProperty[_PropertyValueT],
        value: _PropertyValueT,
    ) -> None:
        """Write ``value`` for ``connection_property`` using the active transaction scope."""
        self._connection_state.set_value(
            connection_property,
            value,
            in_transaction=self._is_in_transaction,
        )

    @property
    def _ignore_transaction_warnings(self):
        return self._connection_variables.get("ignore_transaction_warnings", False)

    @property
    def instance(self):
        """Instance to which this connection relates.

        :rtype: :class:`~google.cloud.spanner_v1.instance.Instance`
        :returns: The related instance object.
        """
        return self._instance

    @property
    def read_only(self):
        """Flag: the connection can be used only for database reads.

        Returns:
            bool:
                True if the connection may only be used for database reads.
        """
        return self._read_only

    @read_only.setter
    @_check_not_in_ddl_batch("Setting read_only")
    def read_only(self, value):
        """`read_only` flag setter.

        Args:
            value (bool): True for ReadOnly mode, False for ReadWrite.
        """
        if self._read_only != value and self._spanner_transaction_started:
            raise ValueError(
                "Connection read/write mode can't be changed while a transaction is in progress. "
                "Commit or rollback the current transaction and try again."
            )
        self._read_only = value

    @property
    def request_options(self):
        """Options for the next SQL operations.

        Returns:
            google.cloud.spanner_v1.RequestOptions:
                Request options.
        """
        if self.request_priority is None:
            return

        req_opts = RequestOptions(priority=self.request_priority)
        self.request_priority = None
        return req_opts

    @property
    def transaction_tag(self):
        """The transaction tag that will be applied to the next read/write
        transaction on this `Connection`. This property is automatically cleared
        when a new transaction is started.

        Returns:
            str: The transaction tag that will be applied to the next read/write transaction.
        """
        return self._connection_variables.get("transaction_tag", None)

    @transaction_tag.setter
    def transaction_tag(self, value):
        """Sets the transaction tag for the next read/write transaction on this
        `Connection`. This property is automatically cleared when a new transaction
        is started.

        Args:
            value (str): The transaction tag for the next read/write transaction.
        """
        self._connection_variables["transaction_tag"] = value

    @property
    def isolation_level(self):
        """The default isolation level that is used for all read/write
        transactions on this `Connection`.

        Returns:
            google.cloud.spanner_v1.types.TransactionOptions.IsolationLevel:
            The isolation level that is used for read/write transactions on
            this `Connection`.
        """
        return self._connection_variables.get(
            "isolation_level",
            TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
        )

    @isolation_level.setter
    def isolation_level(self, value: TransactionOptions.IsolationLevel):
        """Sets the isolation level that is used for all read/write
        transactions on this `Connection`.

        Args:
            value (google.cloud.spanner_v1.types.TransactionOptions.IsolationLevel):
            The isolation level for all read/write transactions on this
            `Connection`.
        """
        self._connection_variables["isolation_level"] = value

    @property
    def staleness(self):
        """Current read staleness option value of this `Connection`.

        Returns:
            dict: Staleness type and value.
        """
        return self._staleness or {}

    @staleness.setter
    def staleness(self, value):
        """Read staleness option setter.

        Args:
            value (dict): Staleness type and value.
        """
        if self._spanner_transaction_started and value != self._staleness:
            raise ValueError(
                "`staleness` option can't be changed while a transaction is in progress. "
                "Commit or rollback the current transaction and try again."
            )

        possible_opts = (
            "read_timestamp",
            "min_read_timestamp",
            "max_staleness",
            "exact_staleness",
        )
        if value is not None and sum([opt in value for opt in possible_opts]) != 1:
            raise ValueError(
                "Expected one of the following staleness options: "
                "read_timestamp, min_read_timestamp, max_staleness, exact_staleness."
            )

        self._staleness = value

    def _session_checkout(self):
        """Get a Cloud Spanner session from the pool.

        If there is already a session associated with
        this connection, it'll be used instead.

        :rtype: :class:`google.cloud.spanner_v1.session.Session`
        :returns: Cloud Spanner session object ready to use.
        """
        if self.database is None:
            raise ValueError("Database needs to be passed for this operation")

        if not self._session:
            transaction_type = (
                TransactionType.READ_ONLY
                if self.read_only
                else TransactionType.READ_WRITE
            )
            self._session = self.database._sessions_manager.get_session(
                transaction_type
            )

        return self._session

    def _release_session(self):
        """Release the currently used Spanner session.

        The session will be returned into the sessions pool.
        """
        if self._session is None:
            return

        if self.database is None:
            raise ValueError("Database needs to be passed for this operation")

        self.database._sessions_manager.put_session(self._session)
        self._session = None

    @_check_not_in_ddl_batch("Transaction checkout")
    def transaction_checkout(self):
        """Get a Cloud Spanner transaction.

        Begin a new transaction, if there is no transaction in
        this connection yet. Return the started one otherwise.

        This method is a no-op if the connection is in autocommit mode and no
        explicit transaction has been started.

        The transaction is returned without calling ``begin()``. The
        underlying ``Transaction.execute_sql`` and ``execute_update``
        methods detect ``_transaction_id is None`` and use *inline begin*
        — piggybacking a ``BeginTransaction`` on the first RPC via
        ``TransactionSelector(begin=...)``. This eliminates a separate
        ``BeginTransaction`` RPC round-trip per transaction.

        :rtype: :class:`google.cloud.spanner_v1.transaction.Transaction`
        :returns: A Cloud Spanner transaction object, ready to use.
        """
        return self._transaction_checkout()

    def _transaction_checkout(
        self, previous_transaction_id: Optional[bytes] = None
    ) -> Optional[spanner.transaction.Transaction]:
        """Get or start the active Cloud Spanner read-write transaction.

        When ``previous_transaction_id`` is supplied by retry logic on a
        multiplexed session, attaches it to the newly created transaction so
        Spanner preserves lock priority.
        """
        if not self.read_only and self._client_transaction_started:
            self._raise_if_transaction_aborted()
            if not self._spanner_transaction_started:
                session = self._session_checkout()
                if previous_transaction_id:
                    self._transaction = session.transaction(
                        _previous_transaction_id=previous_transaction_id
                    )
                else:
                    self._transaction = session.transaction()
                self._transaction.transaction_tag = self.transaction_tag
                if self._transaction_isolation_level:
                    self._transaction.isolation_level = (
                        self._transaction_isolation_level
                    )
                else:
                    self._transaction.isolation_level = self.isolation_level
                self.transaction_tag = None
                self._snapshot = None
                self._spanner_transaction_started = True

            return self._transaction

    @_check_not_in_ddl_batch("Snapshot checkout")
    def snapshot_checkout(self):
        """Get a Cloud Spanner snapshot.

        Initiate a new multi-use snapshot, if there is no snapshot in
        this connection yet. Return the existing one otherwise.

        :rtype: :class:`google.cloud.spanner_v1.snapshot.Snapshot`
        :returns: A Cloud Spanner snapshot object, ready to use.
        """
        if self.read_only and self._client_transaction_started:
            if not self._spanner_transaction_started:
                self._snapshot = Snapshot(
                    self._session_checkout(), multi_use=True, **self.staleness
                )
                self._transaction = None
                self._snapshot.begin()
                self._spanner_transaction_started = True

            return self._snapshot

    def _release_cache_lease(self) -> None:
        finalizer = self._cache_finalizer
        if finalizer is not None:
            self._cache_finalizer = None
            finalizer()

    def close(self):
        """Closes this connection.

        The connection will be unusable from this point forward. If the
        connection has an active transaction, it will be rolled back.
        """
        if self.is_closed:
            return
        try:
            if self._spanner_transaction_started and not self._read_only:
                self._transaction.rollback()
        finally:
            self.is_closed = True
            self._transaction_helper.reset()
            self._ddl_statements = []
            self._clear_batch_state()
            self._aborted_transaction_error = None
            self._spanner_transaction_started = False
            self._transaction = None
            self._connection_state.rollback()
            try:
                if self._own_pool and self.database:
                    self.database._sessions_manager._pool.clear()
            finally:
                self._release_cache_lease()
                if self._own_client:
                    _close_client_resources(self.spanner_client, self.database)

    @check_not_closed
    @_check_not_in_ddl_batch("Beginning a new transaction")
    def begin(self, isolation_level=None):
        """
        Marks the transaction as started.

        :raises: :class:`InterfaceError`: if this connection is closed.
        :raises: :class:`OperationalError`: if there is an existing transaction
        that has been started
        """
        if self._transaction_begin_marked:
            raise OperationalError("A transaction has already started")
        if self._spanner_transaction_started:
            raise OperationalError(
                "Beginning a new transaction is not allowed when a transaction "
                "is already running"
            )
        self._transaction_begin_marked = True
        self._transaction_isolation_level = isolation_level

    @_check_not_in_ddl_batch("Commit")
    def commit(self) -> None:
        """Commits any pending transaction to the database.
        This is a no-op if there is no active client transaction.
        """
        if self.database is None:
            raise ValueError("Database needs to be passed for this operation")
        if not self._client_transaction_started:
            if not self._ignore_transaction_warnings:
                warnings.warn(
                    CLIENT_TRANSACTION_NOT_STARTED_WARNING, UserWarning, stacklevel=2
                )
            return
        self._raise_if_transaction_aborted()

        committed = False
        try:
            # Flush buffered DDL statements once outside the transaction retry
            # loop. Spanner DDL executes outside read-write transactions and
            # does not return retryable transaction Aborted errors, so any
            # failure (including an unexpected Aborted) must propagate directly
            # rather than entering transaction retry after DDL is cleared.
            try:
                with self._connection_state.statement_scope(inherit=False):
                    self.run_prior_DDL_statements()
            except Exception:
                self._rollback_uncommitted_transaction()
                raise
            if (
                self._spanner_transaction_started
                and not self._read_only
                and self._transaction is not None
            ):
                self._commit_with_retry()
            committed = True
        finally:
            if committed:
                self._connection_state.commit()
            else:
                self._connection_state.rollback()
            self._reset_post_commit_or_rollback()

    def _commit_with_retry(self) -> None:
        """Commit the active read-write transaction, replaying it on abort.

        If ``Commit`` returns ``Aborted``, ``retry_transaction()`` sleeps for
        the backoff delay, starts a fresh Spanner transaction, and replays all
        statements recorded earlier in the transaction before this loop calls
        ``commit()`` again on the new transaction.
        """
        while True:
            try:
                self._transaction.commit()
                return
            except Aborted as exception:
                self._transaction_helper.retry_transaction(aborted_exception=exception)
                # After an abort, statement replay must have started a new
                # Spanner transaction before we try to commit it.
                if self._transaction is None or not self._transaction._transaction_id:
                    self._transaction = None
                    raise RetryAborted(RETRY_ABORTED_ERROR)

    def _raise_if_transaction_aborted(self) -> None:
        """Raise OperationalError if the current client transaction aborted."""
        if self._aborted_transaction_error is not None:
            raise OperationalError(
                _ABORTED_TRANSACTION_ERROR
            ) from self._aborted_transaction_error

    def _mark_transaction_aborted(
        self, exception: Exception, *, rollback: bool = False
    ) -> None:
        """Record an unrecoverable abort until rollback() ends the transaction."""
        if rollback:
            self._rollback_uncommitted_transaction()
        else:
            self._spanner_transaction_started = False
            self._transaction = None
        self._clear_batch_state()
        if self._client_transaction_started and not self._read_only:
            self._aborted_transaction_error = exception
            aborted_error = OperationalError(_ABORTED_TRANSACTION_ERROR)
            aborted_error.__cause__ = exception
            self._transaction_helper.mark_aborted(aborted_error)

    def _rollback_uncommitted_transaction(self) -> None:
        """Best-effort rollback of an active uncommitted backend transaction."""
        if (
            not self._spanner_transaction_started
            or self._read_only
            or self._transaction is None
        ):
            return
        try:
            self._transaction.rollback()
        except Exception:
            pass
        finally:
            self._spanner_transaction_started = False
            self._transaction = None

    @_check_not_in_ddl_batch("Rollback")
    def rollback(self):
        """Rolls back any pending transaction.
        This is a no-op if there is no active client transaction.
        """
        if not self._client_transaction_started:
            if not self._ignore_transaction_warnings:
                warnings.warn(
                    CLIENT_TRANSACTION_NOT_STARTED_WARNING, UserWarning, stacklevel=2
                )
            return
        try:
            if self._spanner_transaction_started and not self._read_only:
                self._transaction.rollback()
        finally:
            self._connection_state.rollback()
            self._reset_post_commit_or_rollback()

    def _reset_for_retry(self) -> Optional[bytes]:
        """Reset Spanner-side transaction and batch state before a retry attempt.

        Client-side transaction state (such as whether ``begin()`` was called)
        remains active across retry attempts. Returns the aborted transaction's
        ID (or carried-over retry transaction ID) so the retry checkout can
        forward it on multiplexed sessions to retain lock priority.
        """
        previous_transaction_id: Optional[bytes] = None
        if (
            self._spanner_transaction_started
            and not self._read_only
            and self._transaction is not None
        ):
            # TODO(#19451): Replace private-attribute inspection once DB-API
            # manages retryable transactions through a dedicated transaction
            # lifecycle object (or an internal reset helper on Transaction).
            #
            # Use the aborted transaction's own ID if Spanner assigned one;
            # otherwise keep the ID carried into this retry in case the retry
            # aborted before BeginTransaction returned a new ID.
            previous_transaction_id = (
                self._transaction._transaction_id
                or self._transaction._multiplexed_session_previous_transaction_id
                or None
            )
        self._spanner_transaction_started = False
        self._clear_batch_state()
        self._transaction = None
        return previous_transaction_id

    def _reset_post_commit_or_rollback(self) -> None:
        self._release_session()
        self._transaction_helper.reset()
        self._transaction_begin_marked = False
        self._transaction_isolation_level = None
        self._spanner_transaction_started = False
        self._aborted_transaction_error = None
        self._ddl_statements = []

    @check_not_closed
    def cursor(self):
        """Factory to create a DB API Cursor."""
        return Cursor(self)

    @check_not_closed
    def run_prior_DDL_statements(self):
        if self.database is None:
            raise ValueError("Database needs to be passed for this operation")
        if self._ddl_statements:
            ddl_statements = self._ddl_statements
            self._ddl_statements = []

            with self._connection_state.statement_scope():
                return self.database.update_ddl(ddl_statements).result()

    def run_statement(
        self,
        statement: Statement,
        request_options: RequestOptions = None,
        timeout: Optional[float] = None,
    ):
        """Run single SQL statement in begun transaction.

        This method is never used in autocommit mode. In
        !autocommit mode however it remembers every executed
        SQL statement with its parameters.

        :type statement: :class:`Statement`
        :param statement: SQL statement to execute.

        :type retried: bool
        :param retried: (Optional) Retry the SQL statement if statement
                        execution failed. Defaults to false.

        :type request_options: :class:`RequestOptions`
        :param request_options: Request options to use for this statement.

        :type timeout: Optional[float]
        :param timeout: (Optional) The amount of time, in seconds, to wait
                        for the request to complete. Defaults to the
                        connection's timeout if None; when the connection's
                        timeout is set, passing None will use the connection's
                        timeout rather than the underlying RPC default timeout.

        :rtype: :class:`google.cloud.spanner_v1.streamed.StreamedResultSet`,
                :class:`google.cloud.spanner_dbapi.checksum.ResultsChecksum`
        :returns: Streamed result set of the statement and a
                  checksum of this statement results.
        """
        with self._connection_state.statement_scope():
            transaction = self.transaction_checkout()
            kwargs = {
                "param_types": statement.param_types,
                "request_options": request_options or self.request_options,
            }
            effective_timeout = timeout if timeout is not None else self.timeout
            if effective_timeout is not None:
                kwargs["timeout"] = effective_timeout

            return transaction.execute_sql(
                statement.sql,
                statement.params,
                **kwargs,
            )

    @check_not_closed
    def validate(self):
        """
        Execute a minimal request to check if the connection
        is valid and the related database is reachable.

        Raise an exception in case if the connection is closed,
        invalid, target database is not found, or the request result
        is incorrect.

        :raises: :class:`InterfaceError`: if this connection is closed.
        :raises: :class:`OperationalError`: if the request result is incorrect.
        :raises: :class:`google.cloud.exceptions.NotFound`: if the linked instance
                  or database doesn't exist.
        """
        if self.database is None:
            raise ValueError("Database needs to be passed for this operation")
        with self._connection_state.statement_scope(inherit=False):
            kwargs = {}
            if self.timeout is not None:
                kwargs["timeout"] = self.timeout
            with self.database.snapshot() as snapshot:
                result = list(snapshot.execute_sql("SELECT 1", **kwargs))
                if result != [[1]]:
                    raise OperationalError(
                        "The checking query (SELECT 1) returned an unexpected result: %s. "
                        "Expected: [[1]]" % result
                    )

    @check_not_closed
    def start_batch_dml(self, cursor):
        if self._batch_mode is not BatchMode.NONE:
            raise ProgrammingError(
                "Cannot start a DML batch when a batch is already active"
            )
        if self.read_only:
            raise ProgrammingError(
                "Cannot start a DML batch when the connection is in read-only mode"
            )
        self._batch_mode = BatchMode.DML
        self._batch_dml_executor = BatchDmlExecutor(cursor)

    @check_not_closed
    def execute_batch_dml_statement(self, parsed_statement: ParsedStatement):
        if self._batch_mode is not BatchMode.DML:
            raise ProgrammingError(
                "Cannot execute statement when the BatchMode is not DML"
            )
        self._batch_dml_executor.execute_statement(parsed_statement)

    @check_not_closed
    def start_batch_ddl(self) -> None:
        """Start an explicit DDL batch on this connection.

        Subsequent DDL statements executed on cursors of this connection are
        buffered locally until :meth:`run_batch` submits them together in a
        single ``UpdateDatabaseDdl`` request or :meth:`abort_batch` discards
        them. Any previously buffered non-autocommit DDL statements are flushed
        immediately via :meth:`run_prior_DDL_statements` before the new DDL
        batch starts, so they are executed in order and are not discarded if
        this batch is later aborted.

        While the DDL batch is active (until :meth:`run_batch`,
        :meth:`abort_batch`, or :meth:`close` is called), statements other than
        DDL and simple ``SET``/``SHOW`` statements are rejected with
        :class:`ProgrammingError`, as are query parameters, transaction
        operations, partitioned queries, nested batches, and changes to
        ``autocommit`` or ``read_only``. Rejected operations do not discard the
        active batch.

        :raises: :class:`InterfaceError` if the connection is closed.
        :raises: :class:`ValueError` if no database is configured on the
            connection.
        :raises: :class:`ProgrammingError` if a batch is already active, the
            connection is read-only, or a transaction is active or begun.
        """
        if self.database is None:
            raise ValueError("Database needs to be passed for this operation")
        if self._batch_mode is not BatchMode.NONE:
            raise ProgrammingError(
                "Cannot start a DDL batch when a batch is already active"
            )
        if self.read_only:
            raise ProgrammingError(
                "Cannot start a DDL batch when the connection is in read-only mode"
            )
        if self._transaction_begin_marked:
            raise ProgrammingError(
                "Cannot start a DDL batch when a transaction has begun"
            )
        if (
            self._spanner_transaction_started
            or self._aborted_transaction_error is not None
            or self._connection_state.has_transactional_changes()
        ):
            raise ProgrammingError(
                "Cannot start a DDL batch while a transaction is active"
            )
        # Flush any previously queued non-autocommit DDL statements in order
        # before opening a separate explicit DDL batch.
        with self._connection_state.statement_scope(inherit=False):
            self.run_prior_DDL_statements()
        self._batch_mode = BatchMode.DDL
        self._batch_ddl_executor = _BatchDdlExecutor(self)

    @check_not_closed
    def _execute_batch_ddl_statement(self, sql: str) -> None:
        """Validate and buffer one or more DDL statements into the active DDL batch.

        :type sql: str
        :param sql: One or more semicolon-separated DDL statements.

        :raises: :class:`InterfaceError` if the connection is closed.
        :raises: :class:`ProgrammingError` if no DDL batch is active or any
            statement in ``sql`` is not a DDL statement.
        """
        if self._batch_mode is not BatchMode.DDL:
            raise ProgrammingError(
                "Cannot execute statement when the BatchMode is not DDL"
            )
        self._batch_ddl_executor.execute_statement(sql)

    @check_not_closed
    def run_batch(self):
        if self._batch_mode is BatchMode.NONE:
            raise ProgrammingError("Cannot run a batch when the BatchMode is not set")
        with self._connection_state.statement_scope():
            result = None
            try:
                if self._batch_mode is BatchMode.DML:
                    result = self._batch_dml_executor.run_batch_dml()
                else:
                    self._batch_ddl_executor.run_batch_ddl()
            finally:
                self._clear_batch_state()
            return result

    @check_not_closed
    def abort_batch(self):
        if self._batch_mode is BatchMode.NONE:
            raise ProgrammingError("Cannot abort a batch when the BatchMode is not set")
        self._clear_batch_state()

    @check_not_closed
    @_check_not_in_ddl_batch("Partitioned query")
    def partition_query(
        self,
        parsed_statement: ParsedStatement,
        query_options=None,
        data_boost_enabled=None,
    ):
        """Partition a read-only query so each partition can be executed independently.

        Returns a list of string-encoded partition IDs that can be passed to
        :meth:`run_partition` (or ``RUN PARTITION <id>``) on this connection or
        another connection targeting the same database.

        Each encoded partition ID is a base64-encoded, gzip-compressed JSON
        payload containing the ``BatchTransactionId`` (``session_id``,
        ``transaction_id``, ``read_timestamp``), the Spanner partition token,
        the SQL query, query parameters (when present), and execution options
        (such as ``data_boost_enabled``, ``directed_read_options``, and
        ``query_options``). It is neither encrypted nor signed, and it is tied
        to the lifetime of the underlying session and read-only snapshot (bounded
        by Spanner version retention). Share encoded partition IDs only with
        trusted workers over trusted channels.

        :type parsed_statement: :class:`~google.cloud.spanner_dbapi.parsed_statement.ParsedStatement`
        :param parsed_statement: Parsed ``PARTITION <sql>`` statement.

        :type query_options: dict or :class:`~google.cloud.spanner_v1.types.ExecuteSqlRequest.QueryOptions`
        :param query_options: (Optional) Query optimizer options.

        :type data_boost_enabled: Optional[bool]
        :param data_boost_enabled: (Optional) Whether to enable Data Boost.
            Defaults to :attr:`data_boost_enabled`.

        :rtype: list[str]
        :returns: Encoded partition IDs for use with :meth:`run_partition`.

        :raises: :class:`~google.cloud.spanner_dbapi.exceptions.ProgrammingError`
            if the connection is currently in a read/write transaction.
        """
        statement = parsed_statement.statement
        partitioned_query = parsed_statement.client_side_statement_params[0]
        self._partitioned_query_validation(partitioned_query, statement)

        with self._connection_state.statement_scope():
            if data_boost_enabled is None:
                data_boost_enabled = self.data_boost_enabled

            batch_snapshot = self._database.batch_snapshot()
            partition_ids = []
            partitions = list(
                batch_snapshot.generate_query_batches(
                    partitioned_query,
                    statement.params,
                    statement.param_types,
                    query_options=query_options,
                    data_boost_enabled=data_boost_enabled,
                )
            )

            batch_transaction_id = batch_snapshot.get_batch_transaction_id()
            for partition in partitions:
                partition_ids.append(
                    partition_helper.encode_to_string(batch_transaction_id, partition)
                )
            return partition_ids

    @check_not_closed
    @_check_not_in_ddl_batch("Running a partition")
    def run_partition(self, encoded_partition_id):
        """Execute a single partition produced by :meth:`partition_query`.

        Decodes ``encoded_partition_id`` (from :meth:`partition_query` or
        ``RUN PARTITION <id>``) and executes the contained query descriptor in an
        independent :class:`~google.cloud.spanner_v1.database.BatchSnapshot`
        against this connection's database. It does not join the connection's
        active transaction.

        The encoded partition ID contains plaintext query, parameter, and
        session details and is neither encrypted nor signed. Only accept
        encoded partition IDs from trusted producers over trusted channels.

        :type encoded_partition_id: str
        :param encoded_partition_id: Encoded partition ID returned by
            :meth:`partition_query` or ``PARTITION <sql>``.

        :rtype: :class:`~google.cloud.spanner_v1.streamed.StreamedResultSet`
        :returns: Result set for the executed partition.
        """
        partition_id: PartitionId = partition_helper.decode_from_string(
            encoded_partition_id
        )
        batch_transaction_id = partition_id.batch_transaction_id
        with self._connection_state.statement_scope():
            batch_snapshot = self._database.batch_snapshot(
                read_timestamp=batch_transaction_id.read_timestamp,
                session_id=batch_transaction_id.session_id,
                transaction_id=batch_transaction_id.transaction_id,
            )
            return batch_snapshot.process(partition_id.partition_result)

    @check_not_closed
    @_check_not_in_ddl_batch("Partitioned query")
    def run_partitioned_query(
        self,
        parsed_statement: ParsedStatement,
    ):
        statement = parsed_statement.statement
        partitioned_query = parsed_statement.client_side_statement_params[0]
        self._partitioned_query_validation(partitioned_query, statement)
        with self._connection_state.statement_scope():
            batch_snapshot = self._database.batch_snapshot()
            return batch_snapshot.run_partitioned_query(
                partitioned_query,
                statement.params,
                statement.param_types,
                data_boost_enabled=self.data_boost_enabled,
            )

    @check_not_closed
    def _set_autocommit_dml_mode(
        self,
        parsed_statement: ParsedStatement,
    ):
        autocommit_dml_mode_str = parsed_statement.client_side_statement_params[0]
        autocommit_dml_mode = AutocommitDmlMode[autocommit_dml_mode_str.upper()]
        self.set_autocommit_dml_mode(autocommit_dml_mode)

    def set_autocommit_dml_mode(
        self,
        autocommit_dml_mode,
    ):
        """
        Sets the mode for executing DML statements in autocommit mode for this connection.
        This mode is only used when the connection is in autocommit mode, and may only
        be set while the transaction is in autocommit mode and not in a temporary transaction.
        """

        if self._client_transaction_started is True:
            raise ProgrammingError(
                "Cannot set autocommit DML mode while not in autocommit mode or while a transaction is active."
            )
        if self.read_only is True:
            raise ProgrammingError(
                "Cannot set autocommit DML mode for a read-only connection."
            )
        if self._batch_mode is not BatchMode.NONE:
            raise ProgrammingError("Cannot set autocommit DML mode while in a batch.")
        self._autocommit_dml_mode = autocommit_dml_mode

    def _partitioned_query_validation(self, partitioned_query, statement):
        if self.read_only is not True and self._client_transaction_started is True:
            raise ProgrammingError(
                "Partitioned query is not supported, because the connection is in a read/write transaction."
            )

    def __enter__(self):
        return self

    def __exit__(self, etype, value, traceback):
        try:
            if etype is not None:
                if self.is_ddl_batch_active:
                    self.abort_batch()
                else:
                    try:
                        self.rollback()
                    except Exception as exception:
                        _LOGGER.warning(
                            "Failed to roll back transaction on context exit: %s",
                            exception,
                        )
            else:
                self.commit()
        finally:
            self.close()


def _resolve_omni_client_options(client_options, experimental_host):
    """Resolve the Omni host endpoint and shallow-copy client options.

    Expects ``client_options`` to be ``None``, a :class:`ClientOptions`
    instance, or a :class:`dict` (validated by :func:`connect`), resolves the
    target endpoint (preferring ``experimental_host`` over ``client_options``),
    and returns a shallow copy with ``api_endpoint`` populated so caller-owned
    inputs are never mutated.

    :type client_options: Optional[Union[:class:`ClientOptions`, dict]]
    :param client_options: Caller-supplied client options, if any.

    :type experimental_host: Optional[str]
    :param experimental_host: Deprecated explicit Omni host endpoint override.

    :rtype: Tuple[str, Union[:class:`ClientOptions`, dict]]
    :returns: ``(host_endpoint, resolved_client_options)`` pair.

    :raises ValueError: If no host endpoint can be determined.
    """
    host_endpoint = experimental_host
    if not host_endpoint and client_options is not None:
        if isinstance(client_options, ClientOptions):
            host_endpoint = client_options.api_endpoint
        else:
            host_endpoint = client_options.get("api_endpoint")

    if not host_endpoint:
        raise ValueError("Host must be set for connecting to Spanner Omni instances")

    # Shallow-copy caller options before setting api_endpoint so reusing the
    # same options object across calls leaves no residue.
    if client_options is None:
        resolved_options = ClientOptions(api_endpoint=host_endpoint)
    elif isinstance(client_options, dict):
        resolved_options = client_options.copy()
        resolved_options["api_endpoint"] = host_endpoint
    else:
        resolved_options = copy.copy(client_options)
        resolved_options.api_endpoint = host_endpoint

    return host_endpoint, resolved_options


def _resolve_omni_credentials(
    *,
    username: Optional[str],
    password: Optional[str],
    target: str,
    use_plain_text: bool,
    ca_certificate: Optional[str],
    client_certificate: Optional[str],
    client_key: Optional[str],
) -> Credentials:
    """Build Omni credentials from username/password, or AnonymousCredentials."""
    has_username = username is not None
    has_password = password is not None
    if has_username != has_password:
        raise ValueError(
            "Both username and password must be specified for Omni authentication"
        )
    if has_username and has_password:
        from google.cloud.spanner_v1.omni.credentials import SpannerOmniCredentials

        return SpannerOmniCredentials(
            username=username,
            password=password,
            target=target,
            use_plain_text=use_plain_text,
            ca_certificate=ca_certificate,
            client_certificate=client_certificate,
            client_key=client_key,
        )
    return AnonymousCredentials()


def _build_client_kwargs(
    *,
    project: Optional[str],
    credentials: Optional[Union[Credentials, str]],
    user_agent: Optional[str],
    route_to_leader_enabled: bool,
    client_options: Optional[Union[ClientOptions, Dict[str, Any]]],
    experimental_host: Optional[str],
    instance_type: Optional[str],
    use_plain_text: bool,
    ca_certificate: Optional[str],
    client_certificate: Optional[str],
    client_key: Optional[str],
    username: Optional[str],
    password: Optional[str],
) -> Tuple[Dict[str, Any], Optional[str]]:
    """Build ``(client_kwargs, service_account_json_path)`` for Client creation.

    All keyword arguments forwarded to ``spanner.Client(...)`` or
    ``spanner.Client.from_service_account_json(...)`` live in the returned
    ``client_kwargs`` dict so the cache key builder stays in sync.
    """
    client_info = ClientInfo(
        user_agent=user_agent or DEFAULT_USER_AGENT,
        python_version=PY_VERSION,
        client_library_version=spanner.__version__,
    )
    if isinstance(credentials, str):
        client_kwargs: Dict[str, Any] = {
            "project": project,
            "client_info": client_info,
            "route_to_leader_enabled": route_to_leader_enabled,
            "client_options": client_options,
        }
        return client_kwargs, credentials

    resolved_client_options = client_options
    resolved_project = project
    resolved_instance_type = instance_type
    resolved_credentials: Optional[Credentials] = credentials

    if experimental_host is not None:
        warnings.warn(
            "experimental_host is deprecated. Please use client_options with api_endpoint instead, along with instance_type='omni'.",
            DeprecationWarning,
            stacklevel=3,
        )
        resolved_instance_type = "omni"

    if resolved_instance_type is not None:
        resolved_instance_type = resolved_instance_type.lower()
        if resolved_instance_type not in ("cloud", "omni"):
            raise ValueError("instance_type must be one of 'cloud' or 'omni'")

    if resolved_instance_type == "omni":
        omni_host_endpoint, resolved_client_options = _resolve_omni_client_options(
            client_options, experimental_host
        )
        resolved_project = "default"
        resolved_credentials = _resolve_omni_credentials(
            username=username,
            password=password,
            target=omni_host_endpoint,
            use_plain_text=use_plain_text,
            ca_certificate=ca_certificate,
            client_certificate=client_certificate,
            client_key=client_key,
        )

    client_kwargs = {
        "project": resolved_project,
        "credentials": resolved_credentials,
        "client_info": client_info,
        "route_to_leader_enabled": route_to_leader_enabled,
        "client_options": resolved_client_options,
        "use_plain_text": use_plain_text,
        "ca_certificate": ca_certificate,
        "client_certificate": client_certificate,
        "client_key": client_key,
        "instance_type": resolved_instance_type,
    }
    return client_kwargs, None


def _create_client(
    client_kwargs: Dict[str, Any],
    service_account_json_path: Optional[str],
) -> spanner.Client:
    """Instantiate a Spanner Client from ``client_kwargs``."""
    if service_account_json_path is not None:
        return spanner.Client.from_service_account_json(
            service_account_json_path, **client_kwargs
        )
    return spanner.Client(**client_kwargs)


def connect(
    instance_id,
    database_id=None,
    project=None,
    credentials=None,
    pool=None,
    user_agent=None,
    client=None,
    route_to_leader_enabled=True,
    database_role=None,
    experimental_host=None,
    use_plain_text=False,
    ca_certificate=None,
    client_certificate=None,
    client_key=None,
    instance_type=None,
    data_boost_enabled=False,
    auto_partition_mode=False,
    username=None,
    password=None,
    timeout=None,
    client_options=None,
    **kwargs,
):
    """Creates a connection to a Google Cloud Spanner database.

    :type timeout: float
    :param timeout: (Optional) The amount of time, in seconds, to wait
                    for requests to complete.

    :type instance_id: str
    :param instance_id: The ID of the instance to connect to.

    :type database_id: str
    :param database_id: (Optional) The ID of the database to connect to.

    :type project: str
    :param project: (Optional) The ID of the project which owns the
                    instances, tables and data. If not provided, will
                    attempt to determine from the environment.

    :type credentials: Union[:class:`~google.auth.credentials.Credentials`, str]
    :param credentials: (Optional) The authorization credentials to attach to
                        requests. These credentials identify this application
                        to the service. These credentials may be specified as
                        a file path indicating where to retrieve the service
                        account JSON for the credentials to connect to
                        Cloud Spanner. If none are specified, the client will
                        attempt to ascertain the credentials from the
                        environment.

    :type pool: Concrete subclass of
                :class:`~google.cloud.spanner_v1.pool.AbstractSessionPool`.
    :param pool: (Optional). Session pool to be used by database.

    :type user_agent: str
    :param user_agent: (Optional) User agent to be used with this connection's
                       requests.

    :type client: Concrete subclass of
                  :class:`~google.cloud.spanner_v1.Client`.
    :param client: (Optional) Custom user provided Client Object

    :type route_to_leader_enabled: boolean
    :param route_to_leader_enabled:
        (Optional) Default True. Set route_to_leader_enabled as False to
        disable leader aware routing. Disabling leader aware routing would
        route all requests in RW/PDML transactions to the closest region.

    :type database_role: str
    :param database_role: (Optional) The database role to connect as when using
        fine-grained access controls.

    :type data_boost_enabled: bool
    :param data_boost_enabled: (Optional) Whether to enable DataBoost for
        partitioned queries executed via this connection. Defaults to False.
        Note that DataBoost is only supported for partitioned query execution.

    :type auto_partition_mode: bool
    :param auto_partition_mode: (Optional) Whether to enable auto partition mode
        for queries executed via this connection. When True, queries on read-only
        or autocommit connections are automatically partitioned and executed in parallel.
        Defaults to False.

    :type experimental_host: str
    :param experimental_host: (Deprecated) Use `client_options` with `api_endpoint` and `instance_type="omni"` instead.

    :type instance_type: str
    :param instance_type: (Optional) The type of Spanner instance to connect to.
        Supported values are `"cloud"` or `"omni"`. Connecting to Spanner Omni requires setting instance_type=`"omni"`.

    :type use_plain_text: bool
    :param use_plain_text: (Optional) Whether to use plain text for the connection.
        This is intended only for Spanner Omni endpoints.
        If not set, the default behavior is to use TLS.

    :type ca_certificate: str
    :param ca_certificate: (Optional) The path to the CA certificate file used for TLS connection.
        This is intended only for Spanner Omni endpoints.
        This is mandatory if Spanner Omni requires a TLS connection.
    :type client_certificate: str
    :param client_certificate: (Optional) The path to the client certificate file used for mTLS connection.
        This is intended only for Spanner Omni endpoints.
        This is mandatory if Spanner Omni requires an mTLS connection.
    :type client_key: str
    :param client_key: (Optional) The path to the client key file used for mTLS connection.
        This is intended only for Spanner Omni endpoints.
        This is mandatory if Spanner Omni requires an mTLS connection.
    :type username: str
    :param username: (Optional) Username for Spanner Omni authentication.
    :type password: str
    :param password: (Optional) Password for Spanner Omni authentication.

    :type client_options: :class:`~google.api_core.client_options.ClientOptions`
                          or :class:`dict`
    :param client_options: (Optional) Client options used to set user options
                           on the client, such as ``api_endpoint`` or
                           ``universe_domain``. Cannot be specified when a
                           custom ``client`` is provided.

    **kwargs: Initial value for connection variables.

    .. note::

        **Option precedence and interactions:**

        - ``credentials`` as a file path (``str``) takes precedence over
          ``experimental_host``, ``instance_type``, and the Omni auth/TLS
          options, connecting via :meth:`Client.from_service_account_json`.
        - ``SPANNER_EMULATOR_HOST`` (environment variable) overrides
          ``credentials`` (unless passed as a ``str`` file path, which is
          still loaded before the override) and ``api_endpoint`` to connect
          to the Spanner emulator using anonymous credentials. Note that
          ``instance_type="omni"`` still validates that an endpoint is set
          and overrides ``project`` to ``"default"`` before
          ``SPANNER_EMULATOR_HOST`` takes effect.
        - ``experimental_host`` (deprecated) forces ``instance_type="omni"``
          (overriding any ``instance_type`` value) and overrides
          ``client_options.api_endpoint``.
        - ``instance_type="omni"`` (when ``credentials`` is not a ``str``)
          overrides ``project`` (to ``"default"``) and ``credentials``
          (using ``SpannerOmniCredentials`` when both ``username`` and
          ``password`` are provided, or ``AnonymousCredentials`` otherwise).
        - ``use_plain_text``, ``ca_certificate``, ``client_certificate``,
          ``client_key``, ``username``, and ``password`` apply only when
          ``instance_type="omni"`` (and ``credentials`` is not a ``str``),
          and are silently ignored otherwise.
        - Providing both a custom ``client`` and non-``None``
          ``client_options`` raises :class:`ValueError` (other client-creation
          options are ignored when a custom ``client`` is provided).

    .. note::

        **Client and Database caching:**

        Connections using multiplexed sessions share cached
        :class:`~google.cloud.spanner_v1.client.Client` and
        :class:`~google.cloud.spanner_v1.database.Database` handles when:

        - ``client``, ``pool``, and ``logger`` are not specified.
        - ``credentials`` is ``None`` (ADC), a service-account JSON file path,
          or ``AnonymousCredentials``.
        - No Omni TLS certificates or ``username``/``password`` are set.
        - ``client_options`` is ``None`` or sets only ``api_endpoint``,
          ``universe_domain``, or ``quota_project_id``.

        Other options bypass the cache; future versions may cache additional
        options. Cached clients and databases stay warm while in use and are
        reused when you reconnect with the same configuration. Idle handles
        (those with no open connections) are closed after 5 minutes of
        inactivity during subsequent cached ``connect()`` calls, unless you
        reconnect to that same handle first. If the cache is full (up to 16
        clients or 64 databases by default), new connections are created
        without caching and close their client and database when closed. Any
        remaining cached handles are closed when the process exits.

        **When using cached connections:**

        - Do not mutate or close ``connection.spanner_client``,
          ``connection.instance``, or ``connection.database`` on cached
          connections. Do not continue using those handles after closing a
          connection: cached handles may be evicted and closed when idle, and
          uncached connections created without a custom ``client`` or ``pool``
          close them on ``close()``. Pass a custom ``client`` if you need a
          private handle.
        - Call :func:`~google.cloud.spanner_dbapi.close_client_cache` (after
          closing open connections) if you overwrite a credentials file
          in-place, drop and recreate a database with the same name, restart
          the Spanner emulator, or want to release cached resources early.
        - Changing process environment variables or the working directory
          starts a new cache entry rather than reusing a client built under
          the previous environment or directory.
        - Cached handles are dropped automatically in forked child processes
          so subsequent ``connect()`` calls create fresh clients.
        - Avoid passing a unique ``user_agent`` per request, since each
          distinct value creates a separate cached client and can fill the
          cache.

    :rtype: :class:`google.cloud.spanner_dbapi.connection.Connection`
    :returns: Connection object associated with the given Google Cloud Spanner
              resource.
    """
    if client_options is not None and not isinstance(
        client_options, (ClientOptions, dict)
    ):
        raise TypeError("client_options must be a ClientOptions instance or dict")

    # All kwargs forwarded to instance.database(...) must live in this dict so
    # the cache key builder stays in sync with database creation.
    database_kwargs = {
        "pool": pool,
        "database_role": database_role,
        "logger": kwargs.pop("logger", None),
    }
    own_pool = pool is None
    # Keep handles open when a caller-provided pool is bound so callers can
    # still call pool.clear() after closing the connection.
    own_client = client is None and pool is None
    cache_lease = None
    instance = None
    database = None

    if client is None:
        client_kwargs, service_account_json_path = _build_client_kwargs(
            project=project,
            credentials=credentials,
            user_agent=user_agent,
            route_to_leader_enabled=route_to_leader_enabled,
            client_options=client_options,
            experimental_host=experimental_host,
            instance_type=instance_type,
            use_plain_text=use_plain_text,
            ca_certificate=ca_certificate,
            client_certificate=client_certificate,
            client_key=client_key,
            username=username,
            password=password,
        )
        client_cache_key = _build_client_key(
            client_class=spanner.Client,
            instance_id=instance_id,
            database_id=database_id,
            client_kwargs=client_kwargs,
            database_kwargs=database_kwargs,
            service_account_json_path=service_account_json_path,
        )
        if client_cache_key is not None:

            def _create_cached_client() -> spanner.Client:
                kwargs_for_client = client_kwargs
                if client_kwargs["client_options"] is not None:
                    kwargs_for_client = {
                        **client_kwargs,
                        "client_options": (
                            client_cache_key.client_options.to_client_options()
                        ),
                    }
                return _create_client(kwargs_for_client, service_account_json_path)

            cache_lease = _DEFAULT_CLIENT_CACHE.acquire(
                client_key=client_cache_key,
                client_creator=_create_cached_client,
                instance_id=instance_id,
                database_id=database_id,
                database_kwargs=database_kwargs,
            )

        if cache_lease is not None:
            instance = cache_lease.instance
            database = cache_lease.database
            own_pool = False
            own_client = False
        else:
            client = _create_client(client_kwargs, service_account_json_path)
    else:
        if project is not None and client.project != project:
            raise ValueError("project in url does not match client object project")
        if client_options is not None:
            # Fail closed so custom client_options (e.g. universe_domain or
            # api_endpoint) are never silently ignored when reusing a client.
            raise ValueError(
                "client_options cannot be specified when a custom client is provided"
            )

    try:
        if instance is None:
            instance = client.instance(instance_id)
            if database_id:
                database = instance.database(database_id, **database_kwargs)

        conn = Connection(
            instance,
            database,
            data_boost_enabled=data_boost_enabled,
            auto_partition_mode=auto_partition_mode,
            timeout=timeout,
            **kwargs,
        )
        if not own_pool:
            conn._own_pool = False
        if cache_lease is not None:
            finalizer = weakref.finalize(conn, cache_lease.release)
            finalizer.atexit = False
            conn._cache_finalizer = finalizer
        elif own_client:
            conn._own_client = True
    except BaseException:
        if cache_lease is not None:
            cache_lease.release()
        elif own_client:
            _close_client_resources(client, database)
        raise

    return conn
