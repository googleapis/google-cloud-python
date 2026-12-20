# Copyright 2023 Google LLC All rights reserved.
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
from __future__ import annotations

import sys
import time
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, TypeVar

from google.api_core.exceptions import Aborted

from google.cloud.spanner_dbapi.checksum import (
    RETRY_ABORTED_ERROR,
    ChecksumIterator,
    ResultsChecksum,
    _compare_checksums,
    _errors_equal_for_retry,
)
from google.cloud.spanner_dbapi.exceptions import RetryAborted
from google.cloud.spanner_v1._helpers import (
    _MAX_RETRY_DELAY_SECS,
    _get_retry_delay,
    _validate_default_retry_delay,
)

# TODO(#19143): Decouple TransactionRetryHelper from Cursor internals to remove
# the circular TYPE_CHECKING dependency.
if TYPE_CHECKING:
    from google.cloud.spanner_dbapi import Connection, Cursor

MAX_INTERNAL_RETRIES = 50
_ResultT = TypeVar("_ResultT")


class TransactionRetryHelper:
    def __init__(self, connection: Connection):
        """Helper class used in retrying the transaction when aborted This will
        maintain all the statements executed on original transaction and replay
        them again in the retried transaction.

        :type connection: :class:`~google.cloud.spanner_dbapi.connection.Connection`
        :param connection: A DB-API connection to Google Cloud Spanner.
        """

        self._connection = connection
        # list of all statements in the same order as executed in original
        # transaction along with their results
        self._statement_result_details_list: List[StatementDetails] = []
        # Map of last StatementDetails that was added to a particular cursor
        self._last_statement_details_per_cursor: Dict[Cursor, StatementDetails] = {}
        # 1-1 map from original cursor object on which transaction ran to the
        # new cursor object used in the retry
        self._cursor_map: Dict[Cursor, Cursor] = {}
        self._retry_attempts: int = 0

    def _set_connection_for_retry(self) -> Optional[bytes]:
        return self._connection._reset_for_retry()

    def reset(self):
        """
        Resets the state of the class when the ongoing transaction is committed
        or aborted
        """
        self._statement_result_details_list = []
        self._last_statement_details_per_cursor = {}
        self._cursor_map = {}
        self._retry_attempts = 0

    def add_fetch_statement_for_retry(
        self, cursor, result_rows, exception, is_fetch_all
    ):
        """
        StatementDetails to be added to _statement_result_details_list whenever fetchone, fetchmany or
        fetchall method is called on the cursor.
        If fetchone is consecutively called n times then it is stored as fetchmany with size as n.
        Same for fetchmany, so consecutive fetchone and fetchmany statements are stored as one
        fetchmany statement in _statement_result_details_list with size param appropriately set

        :param cursor: original Cursor object on which statement executed in the transaction
        :param result_rows: All the rows from the resultSet from fetch statement execution
        :param exception: Not none in case non-aborted exception is thrown on the original
        statement execution
        :param is_fetch_all: True in case of fetchall statement execution
        """
        if not self._connection._client_transaction_started:
            return

        last_statement_result_details = self._last_statement_details_per_cursor.get(
            cursor
        )
        if (
            last_statement_result_details is not None
            and last_statement_result_details.statement_type
            == CursorStatementType.FETCH_MANY
        ):
            if exception is not None:
                last_statement_result_details.result_type = ResultType.EXCEPTION
                last_statement_result_details.result_details = exception
            else:
                for row in result_rows:
                    last_statement_result_details.result_details.consume_result(row)
                last_statement_result_details.size += len(result_rows)
        else:
            result_details = _get_statement_result_checksum(result_rows)
            if is_fetch_all:
                statement_type = CursorStatementType.FETCH_ALL
                size = None
            else:
                statement_type = CursorStatementType.FETCH_MANY
                size = len(result_rows)

            last_statement_result_details = FetchStatement(
                cursor=cursor,
                statement_type=statement_type,
                result_type=ResultType.CHECKSUM,
                result_details=result_details,
                size=size,
            )
            self._last_statement_details_per_cursor[cursor] = (
                last_statement_result_details
            )
            self._statement_result_details_list.append(last_statement_result_details)

    def add_execute_statement_for_retry(
        self, cursor, sql, args, exception, is_execute_many
    ):
        """
        StatementDetails to be added to _statement_result_details_list whenever execute or
        executemany method is called on the cursor.

        :param cursor: original Cursor object on which statement executed in the transaction
        :param sql: Input param of the execute/executemany method
        :param args: Input param of the execute/executemany method
        :param exception: Not none in case non-aborted exception is thrown on the original
        statement execution
        :param is_execute_many: True in case of executemany statement execution
        """
        if not self._connection._client_transaction_started:
            return
        statement_type = CursorStatementType.EXECUTE
        if is_execute_many:
            statement_type = CursorStatementType.EXECUTE_MANY

        result_type = ResultType.NONE
        result_details = None
        if exception is not None:
            result_type = ResultType.EXCEPTION
            result_details = exception
        elif cursor._batch_dml_rows_count is not None:
            result_type = ResultType.BATCH_DML_ROWS_COUNT
            result_details = cursor._batch_dml_rows_count
        elif cursor._row_count is not None:
            result_type = ResultType.ROW_COUNT
            result_details = cursor.rowcount

        last_statement_result_details = ExecuteStatement(
            cursor=cursor,
            statement_type=statement_type,
            sql=sql,
            args=args,
            result_type=result_type,
            result_details=result_details,
        )
        self._last_statement_details_per_cursor[cursor] = last_statement_result_details
        self._statement_result_details_list.append(last_statement_result_details)

    def add_checksum_iterator_for_retry(
        self, cursor: Cursor, checksum_iterator: ChecksumIterator
    ) -> None:
        """Register a ChecksumIterator for replay verification on abort.

        Args:
            cursor (Cursor): Original Cursor object on which the query executed.
            checksum_iterator (ChecksumIterator): ChecksumIterator wrapping the
                query result iterator.
        """
        if not self._connection._client_transaction_started:
            return
        statement_details = ChecksumStatement(
            statement_type=CursorStatementType.CHECKSUM_ITERATOR,
            cursor=cursor,
            result_type=ResultType.CHECKSUM,
            result_details=checksum_iterator,
        )
        self._last_statement_details_per_cursor[cursor] = statement_details
        self._statement_result_details_list.append(statement_details)

    def has_recorded_cursor(self, cursor: Cursor) -> bool:
        """Return whether ``cursor`` has statements recorded in this transaction."""
        return cursor in self._last_statement_details_per_cursor

    def _unbegun_active_transaction(self) -> Optional[Any]:
        if not getattr(self._connection, "_spanner_transaction_started", False):
            return None
        transaction = getattr(self._connection, "_transaction", None)
        if transaction is None or transaction._transaction_id:
            return None
        return transaction

    def _run_with_inline_begin_fallback(
        self, operation: Callable[[], _ResultT]
    ) -> _ResultT:
        try:
            return operation()
        except Aborted:
            raise
        except Exception:
            transaction = self._unbegun_active_transaction()
            if transaction is None:
                raise
            transaction._reset_and_begin()
            if not transaction._transaction_id:
                raise
        return operation()

    def run_with_retry(
        self,
        operation: Callable[[], _ResultT],
        *,
        in_retry_mode: bool = False,
    ) -> _ResultT:
        """Run a read-write transaction operation with inline-begin fallback and
        Aborted retry handling.

        If ``operation`` fails with a non-``Aborted`` error before inline-begin
        has obtained a transaction ID, this executes an explicit
        ``BeginTransaction`` RPC (at most once per transaction attempt) and
        re-runs ``operation``. If ``operation`` or the explicit
        ``BeginTransaction`` raises ``Aborted``, this either re-raises (when
        ``in_retry_mode`` is True) or invokes :meth:`retry_transaction` before
        re-running ``operation``.
        """
        while True:
            try:
                return self._run_with_inline_begin_fallback(operation)
            except Aborted as exception:
                if in_retry_mode:
                    raise
                self.retry_transaction(aborted_exception=exception)

    def retry_transaction(
        self,
        default_retry_delay: Optional[float] = None,
        aborted_exception: Optional[Aborted] = None,
    ) -> None:
        """Retry the aborted transaction.

        All the statements executed in the original transaction
        will be re-executed in new one. Results checksums of the
        original statements and the retried ones will be compared.

        :type default_retry_delay: Optional[float]
        :param default_retry_delay: Optional fallback backoff delay in seconds when
            the server does not provide a valid ``RetryInfo`` duration.

        :type aborted_exception: Optional[Aborted]
        :param aborted_exception: The ``Aborted`` exception that triggered this
            retry, if any. When supplied, its ``RetryInfo`` (or fallback backoff)
            is honored before replaying statements.

        :raises: :class:`google.cloud.spanner_dbapi.exceptions.RetryAborted`
            If results checksum of the retried statement is
            not equal to the checksum of the original one.
        :raises: :class:`google.api_core.exceptions.Aborted`
            If internal retry attempts are exhausted.
        """
        _validate_default_retry_delay(default_retry_delay)
        current_aborted = aborted_exception
        while True:
            if self._retry_attempts >= MAX_INTERNAL_RETRIES:
                terminal_error = self._resolve_terminal_aborted(current_aborted)
                self._connection._mark_transaction_aborted(terminal_error)
                raise terminal_error
            if current_aborted is not None:
                self._sleep_before_retry(current_aborted, default_retry_delay)
            self._retry_attempts += 1
            try:
                previous_transaction_id = self._set_connection_for_retry()
                if previous_transaction_id:
                    # Create the retry transaction object upfront with the aborted
                    # transaction ID so the first replayed (or retried) statement
                    # sends it with its inline BeginTransaction.
                    self._connection._transaction_checkout(
                        previous_transaction_id=previous_transaction_id
                    )
                self._replay_statements()
                return
            except Aborted as exception:
                current_aborted = exception
            except Exception as exception:
                self._connection._mark_transaction_aborted(exception, rollback=True)
                raise

    def _resolve_terminal_aborted(
        self, aborted_exception: Optional[Aborted] = None
    ) -> Aborted:
        if aborted_exception is not None:
            return aborted_exception
        active_exception = sys.exc_info()[1]
        if isinstance(active_exception, Aborted):
            return active_exception
        return Aborted("Internal transaction retry maximum exceeded.")

    def _sleep_before_retry(
        self,
        exception: Aborted,
        default_retry_delay: Optional[float],
    ) -> None:
        delay = _get_retry_delay(
            exception,
            self._retry_attempts + 1,
            default_retry_delay=default_retry_delay,
        )
        # DB-API retries have no overall transaction deadline, so cap even
        # server-supplied RetryInfo and default_retry_delay durations.
        delay = min(delay, _MAX_RETRY_DELAY_SECS)
        if delay > 0:
            time.sleep(delay)

    def _replay_statements(self) -> None:
        for statement_result_details in self._statement_result_details_list:
            cursor = self._get_or_create_retry_cursor(statement_result_details.cursor)
            with self._connection._connection_state.statement_scope(inherit=False):
                _replay_statement(statement_result_details, cursor)

    def _get_or_create_retry_cursor(self, original_cursor: Cursor) -> Cursor:
        cursor = self._cursor_map.get(original_cursor)
        if cursor is not None:
            return cursor
        cursor = self._connection.cursor()
        cursor._in_retry_mode = True
        cursor._timeout = getattr(original_cursor, "_timeout", None)
        self._cursor_map[original_cursor] = cursor
        return cursor


def _replay_statement(
    statement_result_details: StatementDetails, cursor: Cursor
) -> None:
    try:
        _handle_statement(statement_result_details, cursor)
    except (Aborted, RetryAborted):
        raise
    except Exception as exception:
        if (
            statement_result_details.result_type != ResultType.EXCEPTION
            or not _errors_equal_for_retry(
                statement_result_details.result_details, exception
            )
        ):
            raise RetryAborted(RETRY_ABORTED_ERROR, exception) from exception


def _handle_statement(
    statement_result_details: StatementDetails, cursor: Cursor
) -> None:
    statement_type = statement_result_details.statement_type
    if _is_execute_type_statement(statement_type):
        if statement_type == CursorStatementType.EXECUTE:
            cursor.execute(statement_result_details.sql, statement_result_details.args)
            if (
                statement_result_details.result_type == ResultType.ROW_COUNT
                and statement_result_details.result_details != cursor.rowcount
            ):
                raise RetryAborted(RETRY_ABORTED_ERROR)
        else:
            cursor.executemany(
                statement_result_details.sql, statement_result_details.args
            )
        if (
            statement_result_details.result_type == ResultType.BATCH_DML_ROWS_COUNT
            and statement_result_details.result_details != cursor._batch_dml_rows_count
        ):
            raise RetryAborted(RETRY_ABORTED_ERROR)
    elif statement_type == CursorStatementType.CHECKSUM_ITERATOR:
        checksum_iterator = statement_result_details.result_details
        checksum_iterator.retry(cursor._itr)
        original_cursor = statement_result_details.cursor
        if (
            original_cursor is not None
            and not checksum_iterator.is_closed
            and getattr(original_cursor, "_itr", None) is checksum_iterator
            and hasattr(cursor, "_result_set")
        ):
            original_cursor._result_set = cursor._result_set
        return
    else:
        # Legacy FetchStatement path (FETCH_ALL / FETCH_MANY), kept until
        # Cursor switches all fetch operations over to ChecksumIterator in
        # a follow-up pull request.
        if statement_type == CursorStatementType.FETCH_ALL:
            res = cursor.fetchall()
        else:
            res = cursor.fetchmany(statement_result_details.size)
        checksum = _get_statement_result_checksum(res)
        _compare_checksums(checksum, statement_result_details.result_details)
    if statement_result_details.result_type == ResultType.EXCEPTION:
        raise RetryAborted(RETRY_ABORTED_ERROR)


def _is_execute_type_statement(statement_type):
    return statement_type in (
        CursorStatementType.EXECUTE,
        CursorStatementType.EXECUTE_MANY,
    )


def _get_statement_result_checksum(res_iter):
    retried_checksum = ResultsChecksum()
    for res in res_iter:
        retried_checksum.consume_result(res)
    return retried_checksum


class CursorStatementType(Enum):
    EXECUTE = 1
    EXECUTE_MANY = 2
    FETCH_ONE = 3
    FETCH_ALL = 4
    FETCH_MANY = 5
    CHECKSUM_ITERATOR = 6


class ResultType(Enum):
    # checksum of ResultSet in case of fetch call on query statement
    CHECKSUM = 1
    # None in case of execute call on query statement
    NONE = 2
    # Exception details in case of any statement execution throws exception
    EXCEPTION = 3
    # Total rows updated in case of execute call on DML statement
    ROW_COUNT = 4
    # Total rows updated in case of Batch DML statement execution
    BATCH_DML_ROWS_COUNT = 5


@dataclass
class StatementDetails:
    statement_type: CursorStatementType
    # The cursor object on which this statement was executed
    cursor: Cursor
    result_type: ResultType
    result_details: Any


@dataclass
class ExecuteStatement(StatementDetails):
    sql: str
    args: Any = None


@dataclass
class FetchStatement(StatementDetails):
    size: int = None


@dataclass
class ChecksumStatement(StatementDetails):
    pass
