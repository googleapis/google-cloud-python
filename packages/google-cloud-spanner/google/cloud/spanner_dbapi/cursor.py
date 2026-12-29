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

"""Database cursor for Google Cloud Spanner DB API."""

from collections import namedtuple
from dataclasses import replace
from itertools import islice
from typing import Any, List, Optional, Sequence

import sqlparse
from google.api_core.exceptions import Aborted

from google.cloud import spanner_v1 as spanner
from google.cloud.spanner_dbapi import (
    _helpers,
    batch_dml_executor,
    client_side_statement_executor,
    parse_utils,
)
from google.cloud.spanner_dbapi._helpers import CODE_TO_DISPLAY_SIZE, ColumnInfo
from google.cloud.spanner_dbapi.batch_dml_executor import BatchMode
from google.cloud.spanner_dbapi.checksum import ChecksumIterator
from google.cloud.spanner_dbapi.exceptions import (
    _TRANSLATABLE_API_ERRORS,
    InterfaceError,
    ProgrammingError,
    _translate_api_error,
)
from google.cloud.spanner_dbapi.parse_utils import get_param_types
from google.cloud.spanner_dbapi.parsed_statement import (
    AutocommitDmlMode,
    ParsedStatement,
    Statement,
    StatementType,
)
from google.cloud.spanner_dbapi.utils import (
    BufferedIterator,
    PeekIterator,
    StreamedManyResultSets,
    _close_iterator,
)
from google.cloud.spanner_v1 import RequestOptions
from google.cloud.spanner_v1.merged_result_set import MergedResultSet

ColumnDetails = namedtuple("column_details", ["null_ok", "spanner_type"])


class _TranslatingIterator:
    """Iterator wrapper that translates Spanner API errors to DB-API errors.

    Binds to the underlying result iterator active when ``iter(cursor)``
    was called so re-executing on the cursor does not silently redirect a
    held iterator to a new result set.
    """

    __slots__ = ("_iterator",)

    def __init__(self, iterator: Any) -> None:
        self._iterator = iterator

    def __iter__(self) -> "_TranslatingIterator":
        return self

    def __next__(self) -> Any:
        try:
            return next(self._iterator)
        except _TRANSLATABLE_API_ERRORS as error:
            raise _translate_api_error(error) from error

    def close(self) -> None:
        _close_iterator(self._iterator)


def _ensure_where_clause(parsed_statement: ParsedStatement) -> ParsedStatement:
    """Ensure a dummy WHERE clause is present on UPDATE/DELETE statements.

    TODO: Remove this once we no longer automatically add a dummy WHERE clause
          to DML statements.
    """
    if parsed_statement.statement_type == StatementType.UPDATE:
        sql = parse_utils.ensure_where_clause(parsed_statement.statement.sql)
        if sql != parsed_statement.statement.sql:
            return replace(
                parsed_statement,
                statement=replace(parsed_statement.statement, sql=sql),
            )
    return parsed_statement


def check_not_closed(function):
    """`Cursor` class methods decorator.

    Raise an exception if the cursor is closed, or not bound to a
    connection, or the parent connection is closed.

    :raises: :class:`InterfaceError` if this cursor is closed.
    :raises: :class:`ProgrammingError` if this cursor is not bound to a connection.
    """

    def wrapper(cursor, *args, **kwargs):
        if not cursor.connection:
            raise ProgrammingError("Cursor is not connected to the database")

        if cursor.is_closed:
            raise InterfaceError("Cursor and/or connection is already closed.")

        return function(cursor, *args, **kwargs)

    return wrapper


class Cursor(object):
    """Database cursor to manage the context of a fetch operation.

    :type connection: :class:`~google.cloud.spanner_dbapi.connection.Connection`
    :param connection: A DB-API connection to Google Cloud Spanner.
    """

    def __init__(self, connection):
        self._itr = None
        self._result_set = None
        self._row_count = None
        self.lastrowid = None
        self.connection = connection
        self.transaction_helper = self.connection._transaction_helper
        self._is_closed = False
        # the number of rows to fetch at a time with fetchmany()
        self.arraysize = 1
        self._parsed_statement: ParsedStatement = None
        self._in_retry_mode = False
        self._batch_dml_rows_count = None
        self._request_tag = None
        self._timeout = None

    @property
    def timeout(self):
        """The timeout (in seconds) that will be applied to statements on this
        cursor. Defaults to the connection's timeout if not set on the cursor.

        Returns:
            Optional[float]: The timeout (in seconds) for statements on this
                 cursor.
        """
        return (
            self._timeout
            if self._timeout is not None
            else getattr(self.connection, "timeout", None)
        )

    @timeout.setter
    def timeout(self, value):
        """Sets the timeout (in seconds) for statements on this cursor.

        Args:
            value (Optional[float]): The timeout (in seconds) for statements.
        """
        self._timeout = value

    @property
    def request_tag(self):
        """The request tag that will be applied to the next statement on this
        cursor. This property is automatically cleared when a statement is
        executed.

        Returns:
            str: The request tag that will be applied to the next statement on
                 this cursor.
        """
        return self._request_tag

    @request_tag.setter
    def request_tag(self, value):
        """Sets the request tag for the next statement on this cursor. This
        property is automatically cleared when a statement is executed.

        Args:
            value (str): The request tag for the statement.
        """
        self._request_tag = value

    @property
    def request_options(self):
        options = self.connection.request_options
        if self._request_tag:
            if not options:
                options = RequestOptions()
            options.request_tag = self._request_tag
            self._request_tag = None
        return options

    @property
    def is_closed(self):
        """The cursor close indicator.

        :rtype: bool
        :returns: True if the cursor or the parent connection is closed,
                  otherwise False.
        """
        return self._is_closed or self.connection.is_closed

    def _result_fields(self):
        metadata = getattr(self._result_set, "metadata", None)
        if (
            not metadata
            or metadata.row_type is None
            or metadata.row_type.fields is None
            or len(metadata.row_type.fields) == 0
        ):
            return None
        return metadata.row_type.fields

    @property
    def description(self):
        """
        Read-only attribute containing the result columns description
        of a form:

        -   ``name``
        -   ``type_code``
        -   ``display_size``
        -   ``internal_size``
        -   ``precision``
        -   ``scale``
        -   ``null_ok``

        :rtype: tuple
        :returns: The result columns' description.
        """
        fields = self._result_fields()
        if fields is None:
            return

        columns = []
        for field in fields:
            columns.append(
                ColumnInfo(
                    name=field.name,
                    type_code=field.type_.code,
                    # Size of the SQL type of the column.
                    display_size=CODE_TO_DISPLAY_SIZE.get(field.type_.code),
                    # Client perceived size of the column.
                    internal_size=field._pb.ByteSize(),
                )
            )
        return tuple(columns)

    @property
    def rowcount(self):
        """The number of rows updated by the last INSERT, UPDATE, DELETE request's `execute()` call.
        For SELECT requests the rowcount returns -1.

        :rtype: int
        :returns: The number of rows updated by the last INSERT, UPDATE, DELETE request's .execute*() call.
        """

        if self._row_count is not None or self._result_set is None:
            return self._row_count

        stats = getattr(self._result_set, "stats", None)
        if stats is not None and "row_count_exact" in stats:
            return stats.row_count_exact

        return -1

    @check_not_closed
    def callproc(self, procname, args=None):
        """A no-op, raising an error if the cursor or connection is closed."""
        pass

    @check_not_closed
    def nextset(self):
        """A no-op, raising an error if the cursor or connection is closed."""
        pass

    @check_not_closed
    def setinputsizes(self, sizes):
        """A no-op, raising an error if the cursor or connection is closed."""
        pass

    @check_not_closed
    def setoutputsize(self, size, column=None):
        """A no-op, raising an error if the cursor or connection is closed."""
        pass

    def close(self) -> None:
        """Closes this cursor and releases any open result stream."""
        self._is_closed = True
        _close_iterator(self._itr)
        self._itr = None

    def _do_execute_update_in_autocommit(self, transaction, sql, params):
        """This function should only be used in autocommit mode."""
        self.connection._transaction = transaction
        self.connection._snapshot = None
        kwargs = {
            "params": params,
            "param_types": get_param_types(params),
            "last_statement": True,
        }
        if self.timeout is not None:
            kwargs["timeout"] = self.timeout
        self._result_set = transaction.execute_sql(
            sql,
            **kwargs,
        )
        self._itr = BufferedIterator(self._result_set)
        self._row_count = None

    def _batch_DDLs(self, sql):
        """
        Check that the given operation contains only DDL
        statements and batch them into an internal list.

        :type sql: str
        :param sql: A SQL query statement.

        :raises: :class:`ValueError` in case not a DDL statement
                 present in the operation.
        """
        statements = []
        for ddl in sqlparse.split(sql):
            if ddl:
                ddl = ddl.rstrip(";")
                if (
                    parse_utils.classify_statement(ddl).statement_type
                    != StatementType.DDL
                ):
                    raise ValueError("Only DDL statements may be batched.")

                statements.append(ddl)

        # Only queue DDL statements if they are all correctly classified.
        self.connection._ddl_statements.extend(statements)

    def _reset(self, close_iterator: bool = True) -> None:
        if self.connection.database is None:
            raise ValueError("Database needs to be passed for this operation")
        if close_iterator:
            _close_iterator(self._itr)
        self._itr = None
        self._result_set = None
        self._row_count = None
        self._batch_dml_rows_count = None
        self._parsed_statement = None

    @check_not_closed
    def execute(self, sql, args=None):
        self._execute(sql, args, False)

    def _execute(self, sql, args=None, call_from_execute_many=False):
        """Prepares and executes a Spanner database operation.

        :type sql: str
        :param sql: A SQL query statement.

        :type args: list
        :param args: Additional parameters to supplement the SQL query.
        """
        self._reset(close_iterator=not call_from_execute_many)
        exception = None
        wrap_result_iterator = False
        # Snapshot before running the statement because RUN BATCH and ABORT BATCH
        # end the DDL batch before the finally block runs, and we must not record
        # them for transaction retry.
        is_in_ddl_batch = self.connection._batch_mode is BatchMode.DDL
        try:
            self._parsed_statement = parse_utils.classify_statement(
                sql, None if is_in_ddl_batch else args
            )
            if self._parsed_statement is None:
                raise ProgrammingError("Invalid Statement.")

            if self._parsed_statement.statement_type == StatementType.CLIENT_SIDE:
                self._result_set = client_side_statement_executor.execute(
                    self, self._parsed_statement
                )
                if self._result_set is not None:
                    if isinstance(
                        self._result_set, StreamedManyResultSets
                    ) or isinstance(self._result_set, MergedResultSet):
                        self._itr = self._result_set
                    else:
                        self._itr = PeekIterator(self._result_set)
            elif self.connection._batch_mode == BatchMode.DML:
                self._parsed_statement = _ensure_where_clause(self._parsed_statement)
                self.connection.execute_batch_dml_statement(self._parsed_statement)
            elif is_in_ddl_batch:
                if args:
                    raise ProgrammingError(
                        "Query parameters are not allowed in batch DDL mode."
                    )
                self.connection._execute_batch_ddl_statement(sql)
            elif (
                self._parsed_statement.statement_type == StatementType.DDL
                and not self.connection.read_only
            ):
                self._batch_DDLs(sql)
                if not self.connection._client_transaction_started:
                    self.connection.run_prior_DDL_statements()
            else:
                with self.connection._connection_state.statement_scope():
                    wrap_result_iterator = self._execute_statement(
                        sql, args, call_from_execute_many
                    )

        except _TRANSLATABLE_API_ERRORS as error:
            exception = _translate_api_error(error)
            raise exception from error
        except Exception as error:
            exception = error
            raise

        finally:
            if (
                not call_from_execute_many
                and not is_in_ddl_batch
                and self._should_record_execute_for_retry(exception)
            ):
                self._record_for_retry(
                    sql,
                    args,
                    exception,
                    is_execute_many=False,
                    wrap_result_iterator=wrap_result_iterator,
                )
            if self.connection._client_transaction_started is False:
                self.connection._spanner_transaction_started = False

    def _execute_statement(
        self, sql: str, args: Any, call_from_execute_many: bool = False
    ) -> bool:
        """Execute a non-buffered statement against Spanner within a statement scope.

        Returns whether the resulting iterator should be wrapped in a
        ``ChecksumIterator`` when recorded for read-write transaction retry.
        """
        if (
            self._parsed_statement.statement_type == StatementType.QUERY
            and self.connection.auto_partition_mode
        ):
            self._handle_auto_partition_query(sql, args or None)
        elif self.connection.read_only or (
            not self.connection._client_transaction_started
            and self._parsed_statement.statement_type == StatementType.QUERY
        ):
            self._handle_DQL(sql, args or None)
        elif (
            not self.connection._client_transaction_started
            and self.connection.autocommit_dml_mode
            is AutocommitDmlMode.PARTITIONED_NON_ATOMIC
        ):
            self._row_count = self.connection.database.execute_partitioned_dml(
                self._parsed_statement.statement.sql,
                params=self._parsed_statement.statement.params,
                param_types=self._parsed_statement.statement.param_types,
                request_options=self.request_options,
            )
            self._result_set = None
        else:
            self._execute_in_rw_transaction(call_from_execute_many)
            return (
                self._parsed_statement.statement_type
                not in (StatementType.INSERT, StatementType.UPDATE)
                or self._result_fields() is not None
            )
        return False

    def _should_record_execute_for_retry(self, exception: Optional[Exception]) -> bool:
        """Return whether the current execute() call should be recorded for retry."""
        if self._in_retry_mode:
            return False
        if self._parsed_statement is None:
            return True
        if self._parsed_statement.statement_type == StatementType.DDL:
            return False
        if (
            self._parsed_statement.statement_type == StatementType.CLIENT_SIDE
            and self._parsed_statement.client_side_statement_type is not None
        ):
            # Transaction boundary statements (such as BEGIN, COMMIT, ROLLBACK)
            # alter client-side transaction lifecycle state rather than a single
            # Spanner attempt; COMMIT/ROLLBACK also reset retry state on failure.
            statement_type = self._parsed_statement.client_side_statement_type
            if exception is None:
                return statement_type.should_record_success_for_retry
            return statement_type.should_record_failure_for_retry
        return True

    def _execute_in_rw_transaction(self, call_from_execute_many: bool = False) -> None:
        # For every other operation, we've got to ensure that
        # any prior DDL statements were run.
        self.connection.run_prior_DDL_statements()
        self._parsed_statement = _ensure_where_clause(self._parsed_statement)
        statement = self._parsed_statement.statement
        if self.connection._client_transaction_started:
            # Capture one-shot cursor/connection request options once so tags
            # and priorities survive inline-begin fallback and Aborted retries.
            request_options = self.request_options

            def _run_statement():
                result_set = self.connection.run_statement(
                    statement, request_options, self.timeout
                )
                return result_set, PeekIterator(result_set)

            self._result_set, self._itr = self.transaction_helper.run_with_retry(
                _run_statement,
                in_retry_mode=self._in_retry_mode or call_from_execute_many,
            )
        else:
            self.connection.database.run_in_transaction(
                self._do_execute_update_in_autocommit,
                statement.sql,
                statement.params or None,
            )

    def _execute_many_queries(
        self, operation: str, seq_of_params: Sequence[Any]
    ) -> StreamedManyResultSets:
        def _run_queries() -> StreamedManyResultSets:
            many_result_set = StreamedManyResultSets()
            try:
                for params in seq_of_params:
                    self._execute(operation, params, True)
                    many_result_set.add_iter(self._itr)
                return many_result_set
            except BaseException:
                many_result_set.close()
                raise

        if not self._is_in_rw_transaction():
            return _run_queries()
        while True:
            try:
                return _run_queries()
            except Aborted as aborted_exception:
                self.transaction_helper.retry_transaction(
                    aborted_exception=aborted_exception
                )

    @check_not_closed
    def executemany(self, operation, seq_of_params):
        """Execute the given SQL with every parameters set
        from the given sequence of parameters.

        :type operation: str
        :param operation: SQL code to execute.

        :type seq_of_params: list
        :param seq_of_params: Sequence of additional parameters to run
                              the query with.
        """
        self._reset()
        if not isinstance(seq_of_params, tuple):
            seq_of_params = list(seq_of_params)
        exception = None
        wrap_result_iterator = False
        try:
            self._parsed_statement = parse_utils.classify_statement(operation)
            if self._parsed_statement.statement_type == StatementType.DDL:
                raise ProgrammingError(
                    "Executing DDL statements with executemany() method is not allowed."
                )

            if self._parsed_statement.statement_type == StatementType.CLIENT_SIDE:
                raise ProgrammingError(
                    "Executing the following operation: "
                    + operation
                    + ", with executemany() method is not allowed."
                )

            if self.connection._batch_mode is BatchMode.DDL:
                raise ProgrammingError(
                    "Only DDL statements are allowed in batch DDL mode."
                )

            with self.connection._connection_state.statement_scope():
                self._parsed_statement = _ensure_where_clause(self._parsed_statement)
                sql = self._parsed_statement.statement.sql

                # For every operation, we've got to ensure that any prior DDL
                # statements were run.
                self.connection.run_prior_DDL_statements()
                statement_type = self._parsed_statement.statement_type
                # Treat UNKNOWN statements as if they are DML and let the server
                # determine what is wrong with it. In read-only mode, they are
                # executed one by one in a read-only transaction instead.
                if statement_type in (StatementType.INSERT, StatementType.UPDATE) or (
                    statement_type == StatementType.UNKNOWN
                    and not self.connection.read_only
                ):
                    statements = []
                    for params in seq_of_params:
                        statement_sql, params = (
                            parse_utils.sql_pyformat_args_to_spanner(sql, params)
                        )
                        statements.append(
                            Statement(statement_sql, params, get_param_types(params))
                        )
                    many_result_set = batch_dml_executor.run_batch_dml(self, statements)
                else:
                    many_result_set = self._execute_many_queries(
                        operation, seq_of_params
                    )
                    wrap_result_iterator = True

                self._result_set = many_result_set
                self._itr = many_result_set
        except _TRANSLATABLE_API_ERRORS as error:
            exception = _translate_api_error(error)
            raise exception from error
        except Exception as error:
            exception = error
            raise
        finally:
            if not self._in_retry_mode:
                self._record_for_retry(
                    operation,
                    seq_of_params,
                    exception,
                    is_execute_many=True,
                    wrap_result_iterator=wrap_result_iterator,
                )
            if self.connection._client_transaction_started is False:
                self.connection._spanner_transaction_started = False

    @check_not_closed
    def fetchone(self) -> Any:
        """Fetch the next row of a query result set, returning a single
        sequence, or None when no more data is available."""
        if self._itr is None:
            raise ProgrammingError("no results to return")
        try:
            return next(self._itr)
        except StopIteration:
            return None
        except _TRANSLATABLE_API_ERRORS as error:
            raise _translate_api_error(error) from error

    @check_not_closed
    def fetchall(self) -> List[Any]:
        """Fetch all (remaining) rows of a query result, returning them as
        a sequence of sequences.
        """
        if self._itr is None:
            raise ProgrammingError("no results to return")
        try:
            return list(self._itr)
        except _TRANSLATABLE_API_ERRORS as error:
            raise _translate_api_error(error) from error

    @check_not_closed
    def fetchmany(self, size: Optional[int] = None) -> List[Any]:
        """Fetch the next set of rows of a query result, returning a sequence
        of sequences. An empty sequence is returned when no more rows are available.

        :type size: int
        :param size: (Optional) The maximum number of results to fetch.

        :raises ProgrammingError:
            if the previous call to .execute*() did not produce any result set
            or if no call was issued yet.
        """
        if self._itr is None:
            raise ProgrammingError("no results to return")
        if size is None:
            size = self.arraysize
        try:
            return list(islice(self._itr, max(size, 0)))
        except _TRANSLATABLE_API_ERRORS as error:
            raise _translate_api_error(error) from error

    def _is_in_rw_transaction(self) -> bool:
        """Return whether the cursor is in a retryable read-write transaction."""
        # TODO(#19111): Check an explicit transaction mode/type property on
        # Connection instead of inferring it from connection.read_only and
        # _client_transaction_started.
        return (
            not self.connection.read_only
            and self.connection._client_transaction_started
            and not self._in_retry_mode
        )

    def _record_for_retry(
        self,
        sql: str,
        args: Any,
        exception: Optional[Exception],
        *,
        is_execute_many: bool,
        wrap_result_iterator: bool,
    ) -> None:
        self.transaction_helper.add_execute_statement_for_retry(
            self, sql, args, exception, is_execute_many
        )
        if exception is None and wrap_result_iterator and self._is_in_rw_transaction():
            self._itr = ChecksumIterator(
                self._itr,
                retry_callback=self.transaction_helper._retry_on_abort,
            )
            self.transaction_helper.add_checksum_iterator_for_retry(self, self._itr)

    def _handle_DQL_with_snapshot(self, snapshot, sql, params):
        kwargs = {"request_options": self.request_options}
        if self.timeout is not None:
            kwargs["timeout"] = self.timeout
        self._result_set = snapshot.execute_sql(
            sql,
            params,
            get_param_types(params),
            **kwargs,
        )
        # Read the first element so that the StreamedResultSet can
        # return the metadata after a DQL statement.
        self._itr = PeekIterator(self._result_set)
        # Unfortunately, Spanner doesn't seem to send back
        # information about the number of rows available.
        self._row_count = None
        if self._result_set.metadata.transaction.read_timestamp is not None:
            snapshot._transaction_read_timestamp = (
                self._result_set.metadata.transaction.read_timestamp
            )

    def _handle_DQL(self, sql, params):
        if self.connection.database is None:
            raise ValueError("Database needs to be passed for this operation")
        sql, params = parse_utils.sql_pyformat_args_to_spanner(sql, params)
        if self.connection.read_only and self.connection._client_transaction_started:
            # initiate or use the existing multi-use snapshot
            self._handle_DQL_with_snapshot(
                self.connection.snapshot_checkout(), sql, params
            )
        else:
            # execute with single-use snapshot
            with self.connection.database.snapshot(
                **self.connection.staleness
            ) as snapshot:
                self.connection._snapshot = snapshot
                self.connection._transaction = None
                self._handle_DQL_with_snapshot(snapshot, sql, params)

    def _handle_auto_partition_query(self, sql, params):
        if self.connection.database is None:
            raise ValueError("Database needs to be passed for this operation")
        if (
            not self.connection.read_only
            and self.connection._client_transaction_started
        ):
            raise ProgrammingError(
                "Partitioned query is not supported, because the connection is in a read/write transaction."
            )
        sql, params = parse_utils.sql_pyformat_args_to_spanner(sql, params)
        batch_snapshot = self.connection.database.batch_snapshot()
        self._result_set = batch_snapshot.run_partitioned_query(
            sql,
            params=params,
            param_types=get_param_types(params),
            data_boost_enabled=self.connection.data_boost_enabled,
        )
        self._itr = self._result_set
        self._row_count = None

    def __enter__(self):
        return self

    def __exit__(self, etype, value, traceback):
        self.close()

    @check_not_closed
    def __next__(self) -> Any:
        if self._itr is None:
            raise ProgrammingError("no results to return")
        try:
            return next(self._itr)
        except _TRANSLATABLE_API_ERRORS as error:
            raise _translate_api_error(error) from error

    @check_not_closed
    def __iter__(self) -> _TranslatingIterator:
        if self._itr is None:
            raise ProgrammingError("no results to return")
        return _TranslatingIterator(self._itr)

    def list_tables(self, schema_name="", include_views=True):
        """List the tables of the linked Database.

        :rtype: list
        :returns: The list of tables within the Database.
        """
        with self.connection._connection_state.statement_scope(inherit=False):
            return self.run_sql_in_snapshot(
                sql=_helpers.SQL_LIST_TABLES_AND_VIEWS
                if include_views
                else _helpers.SQL_LIST_TABLES,
                params={"table_schema": schema_name},
                param_types={"table_schema": spanner.param_types.STRING},
            )

    def run_sql_in_snapshot(self, sql, params=None, param_types=None):
        # Some SQL e.g. for INFORMATION_SCHEMA cannot be run in read-write transactions
        # hence this method exists to circumvent that limit.
        if self.connection.database is None:
            raise ValueError("Database needs to be passed for this operation")
        self.connection._ensure_not_in_ddl_batch("Executing queries")
        with self.connection._connection_state.statement_scope():
            self.connection.run_prior_DDL_statements()

            kwargs = {}
            if self.timeout is not None:
                kwargs["timeout"] = self.timeout

            with self.connection.database.snapshot() as snapshot:
                return list(snapshot.execute_sql(sql, params, param_types, **kwargs))

    def get_table_column_schema(self, table_name, schema_name=""):
        with self.connection._connection_state.statement_scope(inherit=False):
            rows = self.run_sql_in_snapshot(
                sql=_helpers.SQL_GET_TABLE_COLUMN_SCHEMA,
                params={"schema_name": schema_name, "table_name": table_name},
                param_types={
                    "schema_name": spanner.param_types.STRING,
                    "table_name": spanner.param_types.STRING,
                },
            )

        column_details = {}
        for column_name, is_nullable, spanner_type in rows:
            column_details[column_name] = ColumnDetails(
                null_ok=is_nullable == "YES", spanner_type=spanner_type
            )
        return column_details
