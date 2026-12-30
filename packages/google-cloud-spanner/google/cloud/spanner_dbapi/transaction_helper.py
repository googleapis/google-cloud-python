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
    _errors_equal_for_retry,
)
from google.cloud.spanner_dbapi.exceptions import RetryAborted
from google.cloud.spanner_dbapi.utils import _close_iterator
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
        self._retry_attempts: int = 0

    def _set_connection_for_retry(self) -> Optional[bytes]:
        return self._connection._reset_for_retry()

    def mark_aborted(self, error: Exception) -> None:
        """Mark all registered ChecksumIterators as permanently aborted."""
        for statement_result_details in self._statement_result_details_list:
            if isinstance(statement_result_details, ChecksumStatement):
                statement_result_details.result_details.mark_aborted(error)

    def reset(self) -> None:
        """
        Resets the state of the class when the ongoing transaction is committed
        or aborted
        """
        for statement_result_details in self._statement_result_details_list:
            if isinstance(statement_result_details, ChecksumStatement):
                statement_result_details.result_details.detach_retry()
        self._statement_result_details_list = []
        self._retry_attempts = 0

    def _retry_on_abort(self, aborted_exception: Aborted) -> None:
        self.retry_transaction(aborted_exception=aborted_exception)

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
        self._statement_result_details_list.append(statement_details)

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

        :raises: :class:`google.cloud.spanner_dbapi.exceptions.OperationalError`
            If the current transaction has already been aborted.
        :raises: :class:`google.cloud.spanner_dbapi.exceptions.RetryAborted`
            If results checksum of the retried statement is
            not equal to the checksum of the original one.
        :raises: :class:`google.api_core.exceptions.Aborted`
            If internal retry attempts are exhausted.
        """
        _validate_default_retry_delay(default_retry_delay)
        self._connection._raise_if_transaction_aborted()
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
        cursor_map: Dict[Cursor, Cursor] = {}
        try:
            for statement_result_details in self._statement_result_details_list:
                cursor = self._get_or_create_retry_cursor(
                    statement_result_details.cursor, cursor_map
                )
                with self._connection._connection_state.statement_scope(inherit=False):
                    _replay_statement(statement_result_details, cursor)
        finally:
            for retry_cursor in cursor_map.values():
                _close_iterator(retry_cursor._itr)
                retry_cursor._itr = None

    def _get_or_create_retry_cursor(
        self, original_cursor: Cursor, cursor_map: Dict[Cursor, Cursor]
    ) -> Cursor:
        cursor = cursor_map.get(original_cursor)
        if cursor is not None:
            return cursor
        cursor = self._connection.cursor()
        cursor._in_retry_mode = True
        cursor._timeout = original_cursor._timeout
        cursor_map[original_cursor] = cursor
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


def _replay_checksum_iterator(
    checksum_iterator: ChecksumIterator,
    original_cursor: Cursor,
    retried_cursor: Cursor,
) -> None:
    retried_iterator = retried_cursor._itr
    retried_cursor._itr = None
    checksum_iterator.retry(retried_iterator)

    if (
        not checksum_iterator.is_closed
        and not checksum_iterator.eof_reached
        and checksum_iterator.error is None
        and original_cursor._itr is checksum_iterator
    ):
        original_cursor._result_set = retried_cursor._result_set


def _handle_statement(
    statement_result_details: StatementDetails, cursor: Cursor
) -> None:
    statement_type = statement_result_details.statement_type
    if statement_type == CursorStatementType.CHECKSUM_ITERATOR:
        _replay_checksum_iterator(
            statement_result_details.result_details,
            statement_result_details.cursor,
            cursor,
        )
        return

    if statement_type == CursorStatementType.EXECUTE:
        cursor.execute(statement_result_details.sql, statement_result_details.args)
        if (
            statement_result_details.result_type == ResultType.ROW_COUNT
            and statement_result_details.result_details != cursor.rowcount
        ):
            raise RetryAborted(RETRY_ABORTED_ERROR)
    elif statement_type == CursorStatementType.EXECUTE_MANY:
        cursor.executemany(statement_result_details.sql, statement_result_details.args)
    else:
        raise ValueError(f"Unsupported cursor statement type: {statement_type}")
    if (
        statement_result_details.result_type == ResultType.BATCH_DML_ROWS_COUNT
        and statement_result_details.result_details != cursor._batch_dml_rows_count
    ):
        raise RetryAborted(RETRY_ABORTED_ERROR)
    if statement_result_details.result_type == ResultType.EXCEPTION:
        raise RetryAborted(RETRY_ABORTED_ERROR)


class CursorStatementType(Enum):
    EXECUTE = 1
    EXECUTE_MANY = 2
    CHECKSUM_ITERATOR = 3


class ResultType(Enum):
    # ChecksumIterator tracking results for a query in a read-write transaction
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
class ChecksumStatement(StatementDetails):
    pass
