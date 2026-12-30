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
import unittest
from unittest import mock

import grpc
from google.api_core.exceptions import (
    Aborted,
    InternalServerError,
    InvalidArgument,
    PermissionDenied,
    Unknown,
    from_grpc_error,
)

from google.cloud.spanner_dbapi.batch_dml_executor import BatchMode
from google.cloud.spanner_dbapi.checksum import (
    RETRY_ABORTED_ERROR,
    ChecksumIterator,
)
from google.cloud.spanner_dbapi.exceptions import (
    OperationalError,
    ProgrammingError,
    RetryAborted,
)
from google.cloud.spanner_dbapi.parsed_statement import ParsedStatement, StatementType
from google.cloud.spanner_dbapi.transaction_helper import (
    ChecksumStatement,
    CursorStatementType,
    ExecuteStatement,
    ResultType,
    TransactionRetryHelper,
)
from google.cloud.spanner_dbapi.utils import PeekIterator
from google.cloud.spanner_v1 import (
    PartialResultSet,
    ResultSetMetadata,
    StructType,
    TransactionOptions,
    Type,
    TypeCode,
)
from google.cloud.spanner_v1._helpers import _MAX_RETRY_DELAY_SECS, _make_value_pb
from google.cloud.spanner_v1.exceptions import wrap_with_request_id
from google.cloud.spanner_v1.streamed import StreamedResultSet
from tests._builders import build_connection

SQL = "SELECT 1"
ARGS = []


class _CloseableRowIterator:
    def __init__(self, rows, error=None):
        self._iterator = iter(rows)
        self._error = error
        self.close_count = 0

    def __iter__(self):
        return self

    def __next__(self):
        try:
            return next(self._iterator)
        except StopIteration:
            if self._error is not None:
                raise self._error
            raise

    def close(self):
        self.close_count += 1


def _make_streamed_peek_iterator(chunks, trailing_error=None):
    metadata = ResultSetMetadata(
        row_type=StructType(
            fields=[StructType.Field(name="id", type_=Type(code=TypeCode.INT64))]
        )
    )

    def response_stream():
        for index, values in enumerate(chunks):
            partial_result_set = PartialResultSet(
                metadata=metadata if index == 0 else None,
                last=trailing_error is None and index == len(chunks) - 1,
            )
            for value in values:
                partial_result_set.values.append(_make_value_pb(value))
            yield partial_result_set
        if trailing_error is not None:
            raise trailing_error

    result_set = StreamedResultSet(response_stream())
    return result_set, PeekIterator(result_set)


class TestTransactionHelper(unittest.TestCase):
    @mock.patch("google.cloud.spanner_dbapi.cursor.Cursor")
    @mock.patch("google.cloud.spanner_dbapi.connection.Connection")
    def setUp(self, mock_connection, mock_cursor):
        mock_connection._reset_for_retry.return_value = None
        self._under_test = TransactionRetryHelper(mock_connection)
        self._mock_cursor = mock_cursor

    def test_retry_transaction_execute(self):
        """
        Test retrying a transaction with an execute statement works.
        """
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()

        self._under_test.retry_transaction()

        run_mock.assert_called_with(SQL, ARGS)

    def test_retry_transaction_dml_execute(self):
        """
        Test retrying a transaction with an execute DML statement works.
        """
        update_count = 3
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.ROW_COUNT,
            result_details=update_count,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor = mock.Mock()
        run_mock().rowcount = update_count

        self._under_test.retry_transaction()

        run_mock().execute.assert_called_with(SQL, ARGS)

    def test_retry_transaction_dml_execute_exception(self):
        """
        Test retrying a transaction with an execute DML statement with different
        row update count than original throws RetryAborted exception.
        """
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.ROW_COUNT,
            result_details=2,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor = mock.Mock()
        retry_iterator = _CloseableRowIterator([(1,)])
        run_mock()._itr = retry_iterator
        run_mock().rowcount = 3

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            self._under_test.retry_transaction()

        run_mock().execute.assert_called_with(SQL, ARGS)
        self.assertEqual(retry_iterator.close_count, 1)
        self.assertIsNone(run_mock()._itr)

    def test_retry_transaction_execute_many(self):
        """
        Test retrying a transaction with an executemany on Query statement works.
        """
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE_MANY,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().executemany = mock.Mock()

        self._under_test.retry_transaction()

        run_mock.assert_called_with(SQL, ARGS)

    def test_retry_transaction_dml_execute_many(self):
        """
        Test retrying a transaction with an executemany on DML statement works.
        """
        update_count = 3
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE_MANY,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.ROW_COUNT,
            result_details=update_count,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor = mock.Mock()
        run_mock().rowcount = update_count

        self._under_test.retry_transaction()

        run_mock().executemany.assert_called_with(SQL, ARGS)

    def test_retry_transaction_dml_executemany_exception(self):
        """
        Test retrying a transaction with an executemany DML statement with different
        row update count than original throws RetryAborted exception.
        """
        rows_inserted = [3, 4]
        self._mock_cursor._batch_dml_rows_count = rows_inserted
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE_MANY,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.BATCH_DML_ROWS_COUNT,
            result_details=rows_inserted,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor = mock.Mock()
        run_mock()._batch_dml_rows_count = [4, 3]

        with self.assertRaises(RetryAborted):
            self._under_test.retry_transaction()

        run_mock().executemany.assert_called_with(SQL, ARGS)

    def test_retry_transaction_same_exception(self):
        """
        Test retrying a transaction with statement throwing same exception in
        retry works.
        """
        exception = Exception("Test")
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.EXCEPTION,
            result_details=exception,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = exception

        self._under_test.retry_transaction()

        run_mock.assert_called_with(SQL, ARGS)

    def test_retry_transaction_different_exception(self):
        """
        Test retrying a transaction with statement throwing different exception
        in retry results in RetryAborted exception.
        """
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.EXCEPTION,
            result_details=Exception("Test"),
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = Exception("Test2")

        with self.assertRaises(RetryAborted):
            self._under_test.retry_transaction()

        run_mock.assert_called_with(SQL, ARGS)

    def test_retry_transaction_aborted_retry(self):
        """
        Check that in case of a retried transaction aborted,
        it will be retried once again.
        """
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        metadata_mock = mock.Mock()
        metadata_mock.trailing_metadata.return_value = {}
        run_mock.side_effect = [
            Aborted("Aborted", errors=[metadata_mock]),
            None,
        ]

        self._under_test.retry_transaction(default_retry_delay=0)

        run_mock.assert_has_calls(
            (
                mock.call(SQL, ARGS),
                mock.call(SQL, ARGS),
            )
        )

    def test_add_execute_statement_for_retry(self):
        """
        Test add_execute_statement_for_retry method works
        """
        self._mock_cursor._parsed_statement = ParsedStatement(
            statement_type=StatementType.INSERT, statement=None
        )

        sql = "INSERT INTO Table"
        rows_inserted = 3
        self._mock_cursor.rowcount = rows_inserted
        self._mock_cursor._batch_dml_rows_count = None
        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, sql, [], None, False
        )

        expected_statement_result_details = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=sql,
            args=[],
            result_type=ResultType.ROW_COUNT,
            result_details=rows_inserted,
        )
        self.assertEqual(
            self._under_test._statement_result_details_list,
            [expected_statement_result_details],
        )

    def test_add_execute_statement_for_retry_with_exception(self):
        """
        Test add_execute_statement_for_retry method with exception
        """
        self._mock_cursor._parsed_statement = ParsedStatement(
            statement_type=StatementType.INSERT, statement=None
        )
        self._mock_cursor.rowcount = -1

        sql = "INSERT INTO Table"
        exception = Exception("Test")
        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, sql, [], exception, False
        )

        expected_statement_result_details = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=sql,
            args=[],
            result_type=ResultType.EXCEPTION,
            result_details=exception,
        )
        self.assertEqual(
            self._under_test._statement_result_details_list,
            [expected_statement_result_details],
        )

    def test_add_execute_statement_for_retry_query_statement(self):
        """
        Test add_execute_statement_for_retry method works for non DML statement
        """
        self._mock_cursor._parsed_statement = ParsedStatement(
            statement_type=StatementType.QUERY, statement=None
        )
        self._mock_cursor._row_count = None
        self._mock_cursor._batch_dml_rows_count = None

        sql = "SELECT 1"
        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, sql, [], None, False
        )

        expected_statement_result_details = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=sql,
            args=[],
            result_type=ResultType.NONE,
            result_details=None,
        )
        self.assertEqual(
            self._under_test._statement_result_details_list,
            [expected_statement_result_details],
        )

    def test_add_execute_many_statement_for_retry(self):
        """
        Test add_execute_statement_for_retry method works for executemany
        """
        self._mock_cursor._parsed_statement = ParsedStatement(
            statement_type=StatementType.INSERT, statement=None
        )

        sql = "INSERT INTO Table"
        rows_inserted = [3, 4]
        self._mock_cursor._batch_dml_rows_count = rows_inserted
        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, sql, [], None, True
        )

        expected_statement_result_details = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE_MANY,
            cursor=self._mock_cursor,
            sql=sql,
            args=[],
            result_type=ResultType.BATCH_DML_ROWS_COUNT,
            result_details=rows_inserted,
        )
        self.assertEqual(
            self._under_test._statement_result_details_list,
            [expected_statement_result_details],
        )

    def test_set_connection_for_retry_preserves_transaction_begin_marked(self) -> None:
        """Verify _set_connection_for_retry preserves begin and isolation level state."""
        connection = build_connection()
        connection.autocommit = True
        connection.isolation_level = TransactionOptions.IsolationLevel.SERIALIZABLE
        mock_session = mock.MagicMock()
        mock_session.transaction.side_effect = mock.MagicMock
        connection._session_checkout = mock.MagicMock(return_value=mock_session)

        connection.begin(
            isolation_level=TransactionOptions.IsolationLevel.REPEATABLE_READ
        )
        first_transaction = connection.transaction_checkout()
        self.assertEqual(
            first_transaction.isolation_level,
            TransactionOptions.IsolationLevel.REPEATABLE_READ,
        )
        connection.start_batch_dml(connection.cursor())

        connection._transaction_helper._set_connection_for_retry()

        self.assertFalse(connection._spanner_transaction_started)
        self.assertTrue(connection._transaction_begin_marked)
        self.assertEqual(connection._batch_mode, BatchMode.NONE)

        retried_transaction = connection.transaction_checkout()
        self.assertIsNot(retried_transaction, first_transaction)
        self.assertEqual(
            retried_transaction.isolation_level,
            TransactionOptions.IsolationLevel.REPEATABLE_READ,
        )
        self.assertEqual(
            connection.isolation_level,
            TransactionOptions.IsolationLevel.SERIALIZABLE,
        )

    def test_add_checksum_iterator_for_retry_when_not_in_transaction(self):
        self._under_test._connection._client_transaction_started = False
        checksum_iterator = ChecksumIterator(iter([(1,)]))

        self._under_test.add_checksum_iterator_for_retry(
            self._mock_cursor, checksum_iterator
        )

        self.assertEqual(self._under_test._statement_result_details_list, [])

    def test_add_checksum_iterator_for_retry_registers_statement(self):
        self._under_test._connection._client_transaction_started = True
        checksum_iterator = ChecksumIterator(iter([(1,)]))

        self._under_test.add_checksum_iterator_for_retry(
            self._mock_cursor, checksum_iterator
        )

        expected_statement = ChecksumStatement(
            statement_type=CursorStatementType.CHECKSUM_ITERATOR,
            cursor=self._mock_cursor,
            result_type=ResultType.CHECKSUM,
            result_details=checksum_iterator,
        )
        self.assertEqual(
            self._under_test._statement_result_details_list,
            [expected_statement],
        )

    def test_reset_detaches_registered_checksum_iterators(self):
        self._under_test._connection._client_transaction_started = True
        retry_callback = mock.Mock()
        aborted_error = Aborted("post-reset abort")

        def aborting_stream():
            yield (1,)
            raise aborted_error

        checksum_iterator = ChecksumIterator(
            aborting_stream(), retry_callback=retry_callback
        )
        self.assertEqual(next(checksum_iterator), (1,))

        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, SQL, ARGS, None, False
        )
        self._under_test.add_checksum_iterator_for_retry(
            self._mock_cursor, checksum_iterator
        )

        self._under_test.reset()
        self.assertEqual(self._under_test._statement_result_details_list, [])

        with self.assertRaises(Aborted) as raised:
            next(checksum_iterator)
        self.assertIs(raised.exception, aborted_error)
        retry_callback.assert_not_called()

    def test_retry_transaction_checksum_iterator_success_and_result_set_swap(self):
        checksum_iterator = ChecksumIterator(iter([(1,), (2,), (3,)]))
        self.assertEqual(next(checksum_iterator), (1,))

        original_result_set = mock.Mock()
        retried_result_set = mock.Mock()
        self._mock_cursor._itr = checksum_iterator
        self._mock_cursor._result_set = original_result_set

        retried_cursor = mock.Mock()
        retried_cursor._itr = iter([(1,), (2,), (3,)])
        retried_cursor._result_set = retried_result_set
        self._under_test._connection.cursor.return_value = retried_cursor

        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        checksum_statement = ChecksumStatement(
            statement_type=CursorStatementType.CHECKSUM_ITERATOR,
            cursor=self._mock_cursor,
            result_type=ResultType.CHECKSUM,
            result_details=checksum_iterator,
        )
        self._under_test._statement_result_details_list.extend(
            [execute_statement, checksum_statement]
        )

        self._under_test.retry_transaction()

        retried_cursor.execute.assert_called_once_with(SQL, ARGS)
        self.assertIs(self._mock_cursor._result_set, retried_result_set)
        self.assertEqual(list(checksum_iterator), [(2,), (3,)])

    def test_retry_transaction_stale_partial_checksum_iterator_preserves_result_set(
        self,
    ):
        partial_iterator = ChecksumIterator(iter([(1,), (2,)]))
        self.assertEqual(next(partial_iterator), (1,))

        current_result_set = mock.Mock()
        self._mock_cursor._itr = mock.Mock()  # Moved on to a newer statement.
        self._mock_cursor._result_set = current_result_set

        retried_cursor = mock.Mock()
        retried_cursor._itr = iter([(1,), (2,)])
        retried_cursor._result_set = mock.Mock()
        self._under_test._connection.cursor.return_value = retried_cursor

        self._under_test._statement_result_details_list.append(
            ChecksumStatement(
                statement_type=CursorStatementType.CHECKSUM_ITERATOR,
                cursor=self._mock_cursor,
                result_type=ResultType.CHECKSUM,
                result_details=partial_iterator,
            )
        )

        self._under_test.retry_transaction()

        self.assertIs(self._mock_cursor._result_set, current_result_set)
        self.assertEqual(list(partial_iterator), [(2,)])

    def test_retry_transaction_stale_eof_checksum_iterator_closes_retried_iterator(
        self,
    ):
        eof_iterator = ChecksumIterator(iter([(1,)]))
        self.assertEqual(list(eof_iterator), [(1,)])

        current_result_set = mock.Mock()
        self._mock_cursor._itr = mock.Mock()
        self._mock_cursor._result_set = current_result_set

        retried_iterator = _CloseableRowIterator([(1,)])
        retried_eof_cursor = mock.Mock()
        retried_eof_cursor._itr = retried_iterator
        retried_eof_cursor._result_set = mock.Mock()
        self._under_test._connection.cursor.return_value = retried_eof_cursor

        self._under_test._statement_result_details_list.append(
            ChecksumStatement(
                statement_type=CursorStatementType.CHECKSUM_ITERATOR,
                cursor=self._mock_cursor,
                result_type=ResultType.CHECKSUM,
                result_details=eof_iterator,
            )
        )

        self._under_test.retry_transaction()

        self.assertEqual(retried_iterator.close_count, 1)
        self.assertIs(self._mock_cursor._result_set, current_result_set)

    def test_mark_aborted_marks_registered_iterators_and_closes_streams(self):
        self._under_test._connection._client_transaction_started = True
        active_cursor = mock.Mock()
        moved_on_cursor = mock.Mock()

        active_result_set, active_peek = _make_streamed_peek_iterator([[1], [2]])
        stale_result_set, stale_peek = _make_streamed_peek_iterator([[10], [20]])
        active_iterator = ChecksumIterator(active_peek)
        active_cursor._itr = active_iterator
        stale_iterator = ChecksumIterator(stale_peek)
        moved_on_cursor._itr = mock.Mock()

        self._under_test.add_execute_statement_for_retry(
            active_cursor, SQL, ARGS, None, False
        )
        self._under_test.add_checksum_iterator_for_retry(active_cursor, active_iterator)
        self._under_test.add_checksum_iterator_for_retry(
            moved_on_cursor, stale_iterator
        )

        self.assertFalse(active_result_set._closed)
        self.assertFalse(stale_result_set._closed)

        terminal_error = OperationalError("Transaction already aborted")
        self._under_test.mark_aborted(terminal_error)

        self.assertTrue(active_result_set._closed)
        self.assertTrue(stale_result_set._closed)
        with self.assertRaises(OperationalError) as raised_active:
            next(active_iterator)
        self.assertIs(raised_active.exception, terminal_error)
        with self.assertRaises(OperationalError) as raised_stale:
            next(stale_iterator)
        self.assertIs(raised_stale.exception, terminal_error)

    def test_retry_transaction_checksum_iterator_mismatch_raises_retry_aborted(self):
        checksum_iterator = ChecksumIterator(iter([(1,)]))
        self.assertEqual(list(checksum_iterator), [(1,)])

        # Concurrent insert past EOF at row 2.
        retried_iterator = _CloseableRowIterator([(1,), (2,), (3,)])
        retried_cursor = mock.Mock()
        retried_cursor._itr = retried_iterator
        self._under_test._connection.cursor.return_value = retried_cursor

        checksum_statement = ChecksumStatement(
            statement_type=CursorStatementType.CHECKSUM_ITERATOR,
            cursor=self._mock_cursor,
            result_type=ResultType.CHECKSUM,
            result_details=checksum_iterator,
        )
        self._under_test._statement_result_details_list.append(checksum_statement)

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            self._under_test.retry_transaction()

        self.assertEqual(retried_iterator.close_count, 1)

    def test_retry_transaction_checksum_iterator_aborted_retries_again(self):
        checksum_iterator = ChecksumIterator(iter([(1,), (2,)]))
        self.assertEqual(next(checksum_iterator), (1,))

        def failing_then_succeeding():
            if retried_cursor.execute.call_count == 1:
                raise Aborted("mid-stream abort")
            yield (1,)
            yield (2,)

        retried_cursor = mock.Mock()
        retried_cursor._itr = None

        def assign_itr(*_args, **_kwargs):
            retried_cursor._itr = failing_then_succeeding()

        retried_cursor.execute.side_effect = assign_itr
        self._under_test._connection.cursor.return_value = retried_cursor

        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        checksum_statement = ChecksumStatement(
            statement_type=CursorStatementType.CHECKSUM_ITERATOR,
            cursor=self._mock_cursor,
            result_type=ResultType.CHECKSUM,
            result_details=checksum_iterator,
        )
        self._under_test._statement_result_details_list.extend(
            [execute_statement, checksum_statement]
        )

        self._under_test.retry_transaction(default_retry_delay=0)

        self.assertEqual(retried_cursor.execute.call_count, 2)
        self.assertEqual(list(checksum_iterator), [(2,)])

    def test_retry_transaction_unexpected_exception_on_non_exception_statement(self):
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        unexpected_error = InternalServerError("unexpected failure")
        run_mock.side_effect = unexpected_error

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR) as context:
            self._under_test.retry_transaction()

        self.assertIs(context.exception.__cause__, unexpected_error)

    def test_retry_transaction_unexpected_exception_on_checksum_iterator_statement(
        self,
    ):
        checksum_iterator = ChecksumIterator(iter([("a",)]))
        self.assertEqual(list(checksum_iterator), [("a",)])

        unexpected_error = InternalServerError("unexpected mid-stream failure")
        failing_iterator = _CloseableRowIterator([], error=unexpected_error)

        retried_cursor = mock.Mock()
        retried_cursor._itr = failing_iterator
        self._under_test._connection.cursor.return_value = retried_cursor

        checksum_statement = ChecksumStatement(
            statement_type=CursorStatementType.CHECKSUM_ITERATOR,
            cursor=self._mock_cursor,
            result_type=ResultType.CHECKSUM,
            result_details=checksum_iterator,
        )
        self._under_test._statement_result_details_list.append(checksum_statement)

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR) as context:
            self._under_test.retry_transaction()

        self.assertIs(context.exception.__cause__, unexpected_error)
        self.assertEqual(failing_iterator.close_count, 1)

    def test_retry_transaction_same_grpc_error_different_wrapper_details(self):
        original_cause = InternalServerError("same error")
        original_error = OperationalError(["detail-1"])
        original_error.__cause__ = original_cause

        retried_cause = InternalServerError("same error")
        retried_error = OperationalError(["detail-2"])
        retried_error.__cause__ = retried_cause

        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.EXCEPTION,
            result_details=original_error,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = retried_error

        self._under_test.retry_transaction()

        run_mock.assert_called_once_with(SQL, ARGS)

    def test_retry_transaction_same_grpc_code_different_message_raises(self):
        original_cause = InternalServerError("first message")
        original_error = OperationalError([])
        original_error.__cause__ = original_cause

        retried_cause = InternalServerError("second message")
        retried_error = OperationalError([])
        retried_error.__cause__ = retried_cause

        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.EXCEPTION,
            result_details=original_error,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = retried_error

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            self._under_test.retry_transaction()

    def test_retry_transaction_unknown_grpc_error_different_args_raises(self):
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.EXCEPTION,
            result_details=Unknown("first"),
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = Unknown("second")

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            self._under_test.retry_transaction()

    def test_retry_transaction_aborted_without_errors_list_and_max_retries(self):
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = Aborted("no errors list")

        with mock.patch(
            "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES", 2
        ):
            with self.assertRaisesRegex(Aborted, "no errors list"):
                self._under_test.retry_transaction(default_retry_delay=0)

        self.assertEqual(run_mock.call_count, 2)

    def test_retry_transaction_exception_statement_succeeds_raises_retry_aborted(self):
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.EXCEPTION,
            result_details=InternalServerError("initial failure"),
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        retried_cursor = self._under_test._connection.cursor()
        run_mock = retried_cursor.execute = mock.Mock()
        run_mock.return_value = None
        retried_itr_closed = False

        def unexpected_success_stream():
            nonlocal retried_itr_closed
            try:
                yield (1,)
                yield (2,)
            finally:
                retried_itr_closed = True

        retried_itr = unexpected_success_stream()
        next(retried_itr)
        retried_cursor._itr = retried_itr

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            self._under_test.retry_transaction()

        run_mock.assert_called_once_with(SQL, ARGS)
        self.assertTrue(retried_itr_closed)

    def test_retry_transaction_sleeps_with_retry_delay_on_aborted(self):
        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.NONE,
            result_details=None,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = [Aborted("transient"), None]

        with mock.patch(
            "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
        ) as sleep_mock:
            self._under_test.retry_transaction(default_retry_delay=0.25)

        sleep_mock.assert_called_once_with(0.25)
        self.assertEqual(run_mock.call_count, 2)

    def test_retry_transaction_multi_cursor_streamed_result_set_and_peek_iterator(
        self,
    ):
        # Cursor 1: DML statement + query consumed to EOF.
        cursor1 = mock.Mock()
        result_set_1, peek_iterator_1 = _make_streamed_peek_iterator([[1], [2]])
        cursor1._result_set = result_set_1
        first_checksum_iterator = ChecksumIterator(peek_iterator_1)
        cursor1._itr = first_checksum_iterator
        self.assertEqual(list(first_checksum_iterator), [(1,), (2,)])

        # Cursor 2: partially consumed query (1 of 3 rows consumed).
        cursor2 = mock.Mock()
        result_set_2, peek_iterator_2 = _make_streamed_peek_iterator([[10], [20, 30]])
        cursor2._result_set = result_set_2
        second_checksum_iterator = ChecksumIterator(peek_iterator_2)
        cursor2._itr = second_checksum_iterator
        self.assertEqual(next(second_checksum_iterator), (10,))

        # Cursor 3: query hitting mid-stream error on row 2.
        cursor3 = mock.Mock()
        result_set_3, peek_iterator_3 = _make_streamed_peek_iterator(
            [[100]], trailing_error=InternalServerError("mid-stream boom")
        )
        cursor3._result_set = result_set_3
        third_checksum_iterator = ChecksumIterator(peek_iterator_3)
        cursor3._itr = third_checksum_iterator
        self.assertEqual(next(third_checksum_iterator), (100,))
        with self.assertRaisesRegex(InternalServerError, "mid-stream boom"):
            next(third_checksum_iterator)

        # Prepare retried cursors corresponding 1-to-1 with original cursors.
        retried_cursor1 = mock.Mock()
        retried_cursor2 = mock.Mock()
        retried_cursor3 = mock.Mock()
        self._under_test._connection.cursor.side_effect = [
            retried_cursor1,
            retried_cursor2,
            retried_cursor3,
        ]

        retried_result_set_1, first_retried_peek = _make_streamed_peek_iterator(
            [[1], [2]]
        )
        retried_result_set_2, second_retried_peek = _make_streamed_peek_iterator(
            [[10], [20, 30]]
        )
        retried_result_set_3, third_retried_peek = _make_streamed_peek_iterator(
            [[100]], trailing_error=InternalServerError("mid-stream boom")
        )

        def exec_cursor1(sql, _args):
            if sql.startswith("UPDATE"):
                retried_cursor1.rowcount = 4
                retried_cursor1._batch_dml_rows_count = None
            else:
                retried_cursor1._result_set = retried_result_set_1
                retried_cursor1._itr = first_retried_peek

        def exec_cursor2(_sql, _args):
            retried_cursor2._result_set = retried_result_set_2
            retried_cursor2._itr = second_retried_peek

        def exec_cursor3(_sql, _args):
            retried_cursor3._result_set = retried_result_set_3
            retried_cursor3._itr = third_retried_peek

        retried_cursor1.execute.side_effect = exec_cursor1
        retried_cursor2.execute.side_effect = exec_cursor2
        retried_cursor3.execute.side_effect = exec_cursor3

        self._under_test._statement_result_details_list.extend(
            [
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=cursor1,
                    sql="UPDATE T SET X = 1",
                    args=None,
                    result_type=ResultType.ROW_COUNT,
                    result_details=4,
                ),
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=cursor1,
                    sql="SELECT id FROM T1",
                    args=None,
                    result_type=ResultType.NONE,
                    result_details=None,
                ),
                ChecksumStatement(
                    statement_type=CursorStatementType.CHECKSUM_ITERATOR,
                    cursor=cursor1,
                    result_type=ResultType.CHECKSUM,
                    result_details=first_checksum_iterator,
                ),
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=cursor2,
                    sql="SELECT id FROM T2",
                    args=None,
                    result_type=ResultType.NONE,
                    result_details=None,
                ),
                ChecksumStatement(
                    statement_type=CursorStatementType.CHECKSUM_ITERATOR,
                    cursor=cursor2,
                    result_type=ResultType.CHECKSUM,
                    result_details=second_checksum_iterator,
                ),
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=cursor3,
                    sql="SELECT id FROM T3",
                    args=None,
                    result_type=ResultType.NONE,
                    result_details=None,
                ),
                ChecksumStatement(
                    statement_type=CursorStatementType.CHECKSUM_ITERATOR,
                    cursor=cursor3,
                    result_type=ResultType.CHECKSUM,
                    result_details=third_checksum_iterator,
                ),
            ]
        )

        self._under_test.retry_transaction()

        # Cursor 1 (EOF) and Cursor 3 (mid-stream error) close their retried
        # result sets and retain their original result set metadata; Cursor 2
        # closes its superseded stream and continues reading from the retried one.
        self.assertIs(cursor1._result_set, result_set_1)
        self.assertTrue(retried_result_set_1._closed)
        self.assertIs(cursor2._result_set, retried_result_set_2)
        self.assertTrue(result_set_2._closed)
        self.assertFalse(retried_result_set_2._closed)
        self.assertIs(cursor3._result_set, result_set_3)
        self.assertTrue(retried_result_set_3._closed)
        # Cursor 2 seamlessly yields remaining rows from the retried StreamedResultSet.
        self.assertEqual(list(second_checksum_iterator), [(20,), (30,)])
        self.assertTrue(retried_result_set_2._closed)

    def test_retry_transaction_closed_checksum_iterator_does_not_overwrite_result_set(
        self,
    ):
        checksum_iterator = ChecksumIterator(iter([(1,), (2,)]))
        self.assertEqual(next(checksum_iterator), (1,))
        checksum_iterator.close()

        original_result_set = mock.Mock()
        self._mock_cursor._itr = checksum_iterator
        self._mock_cursor._result_set = original_result_set

        retried_iterator = _CloseableRowIterator([(1,), (2,)])
        retried_cursor = mock.Mock()
        retried_cursor._itr = retried_iterator
        retried_cursor._result_set = mock.Mock()
        self._under_test._connection.cursor.return_value = retried_cursor

        checksum_statement = ChecksumStatement(
            statement_type=CursorStatementType.CHECKSUM_ITERATOR,
            cursor=self._mock_cursor,
            result_type=ResultType.CHECKSUM,
            result_details=checksum_iterator,
        )
        self._under_test._statement_result_details_list.append(checksum_statement)

        self._under_test.retry_transaction()

        self.assertIs(self._mock_cursor._result_set, original_result_set)
        self.assertEqual(retried_iterator.close_count, 1)

    def test_checksum_iterator_retry_callback_invokes_retry_transaction_and_resumes(
        self,
    ):
        self._under_test._connection._client_transaction_started = True

        def failing_stream():
            yield (1,)
            raise Aborted("mid-stream abort")

        checksum_iterator = ChecksumIterator(
            failing_stream(),
            retry_callback=lambda aborted_exception: self._under_test.retry_transaction(
                default_retry_delay=0,
                aborted_exception=aborted_exception,
            ),
        )
        self._mock_cursor._itr = checksum_iterator
        self._mock_cursor._result_set = mock.Mock()
        self._mock_cursor._batch_dml_rows_count = None
        self._mock_cursor._row_count = None

        retried_result_set = mock.Mock()
        retried_cursor = mock.Mock()
        retried_cursor.execute.side_effect = lambda _sql, _args: setattr(
            retried_cursor, "_itr", iter([(1,), (2,), (3,)])
        )
        retried_cursor._result_set = retried_result_set
        self._under_test._connection.cursor.return_value = retried_cursor

        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, SQL, ARGS, None, False
        )
        self._under_test.add_checksum_iterator_for_retry(
            self._mock_cursor, checksum_iterator
        )

        self.assertEqual(list(checksum_iterator), [(1,), (2,), (3,)])
        retried_cursor.execute.assert_called_once_with(SQL, ARGS)
        self.assertIs(self._mock_cursor._result_set, retried_result_set)

    def test_retry_transaction_with_request_id_augmented_grpc_errors(self):
        class StubRpcError(grpc.RpcError):
            def __init__(self, status_code, details_message):
                super().__init__()
                self._status_code = status_code
                self._details_message = details_message

            def code(self):
                return self._status_code

            def details(self):
                return self._details_message

            def trailing_metadata(self):
                return ()

        original_cause = wrap_with_request_id(
            from_grpc_error(
                StubRpcError(grpc.StatusCode.INVALID_ARGUMENT, "Division by zero")
            ),
            "1.1.1.1.1",
        )
        original_error = ProgrammingError(original_cause.details)
        original_error.__cause__ = original_cause

        retried_cause = wrap_with_request_id(
            from_grpc_error(
                StubRpcError(grpc.StatusCode.INVALID_ARGUMENT, "Division by zero")
            ),
            "1.1.1.1.2",
        )
        retried_error = ProgrammingError(retried_cause.details)
        retried_error.__cause__ = retried_cause

        execute_statement = ExecuteStatement(
            statement_type=CursorStatementType.EXECUTE,
            cursor=self._mock_cursor,
            sql=SQL,
            args=ARGS,
            result_type=ResultType.EXCEPTION,
            result_details=original_error,
        )
        self._under_test._statement_result_details_list.append(execute_statement)
        run_mock = self._under_test._connection.cursor().execute = mock.Mock()
        run_mock.side_effect = retried_error

        self._under_test.retry_transaction()

        run_mock.assert_called_once_with(SQL, ARGS)

    def test_checksum_iterator_repeated_abort_on_row_k_respects_max_retries(self):
        self._under_test._connection._client_transaction_started = True

        def stream_aborting_on_row_2():
            yield (1,)
            raise Aborted("row 2 aborted")

        checksum_iterator = ChecksumIterator(
            stream_aborting_on_row_2(),
            retry_callback=lambda aborted_exception: self._under_test.retry_transaction(
                default_retry_delay=0,
                aborted_exception=aborted_exception,
            ),
        )
        self._mock_cursor._itr = checksum_iterator
        self._mock_cursor._result_set = mock.Mock()
        self._mock_cursor._batch_dml_rows_count = None
        self._mock_cursor._row_count = None

        retried_cursor = mock.Mock()
        retried_cursor.execute.side_effect = lambda _sql, _args: setattr(
            retried_cursor, "_itr", stream_aborting_on_row_2()
        )
        self._under_test._connection.cursor.return_value = retried_cursor

        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, SQL, ARGS, None, False
        )
        self._under_test.add_checksum_iterator_for_retry(
            self._mock_cursor, checksum_iterator
        )

        self.assertEqual(next(checksum_iterator), (1,))
        with mock.patch(
            "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES", 2
        ):
            with self.assertRaisesRegex(Aborted, "row 2 aborted"):
                next(checksum_iterator)

        self.assertEqual(retried_cursor.execute.call_count, 2)

        # Calling retry_transaction directly after exhaustion also raises without replaying.
        with mock.patch(
            "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES", 2
        ):
            with self.assertRaisesRegex(
                Aborted, "Internal transaction retry maximum exceeded."
            ):
                self._under_test.retry_transaction(default_retry_delay=0)

        self.assertEqual(retried_cursor.execute.call_count, 2)

        # reset() clears _retry_attempts for the next transaction.
        self._under_test.reset()
        self.assertEqual(self._under_test._retry_attempts, 0)

    def test_retry_transaction_closes_attempt_1_swapped_iterator_on_second_attempt(
        self,
    ):
        self._under_test._connection._client_transaction_started = True
        original_iterator = _CloseableRowIterator([(1,), (2,)])
        attempt_1_iterator = _CloseableRowIterator([(1,), (2,)])
        attempt_2_iterator = _CloseableRowIterator([(1,), (2,)])

        checksum_iterator = ChecksumIterator(original_iterator)
        self._mock_cursor._itr = checksum_iterator
        self._mock_cursor._batch_dml_rows_count = None
        self._mock_cursor._row_count = None
        self.assertEqual(next(checksum_iterator), (1,))

        retried_cursor = mock.Mock()
        self._under_test._connection.cursor.return_value = retried_cursor
        replay_iterators = iter([attempt_1_iterator, attempt_2_iterator])
        dml_attempt = [0]

        def execute_side_effect(sql, _args):
            if sql.startswith("SELECT"):
                retried_cursor._itr = next(replay_iterators)
            else:
                dml_attempt[0] += 1
                if dml_attempt[0] == 1:
                    raise Aborted("abort on second statement")
                retried_cursor.rowcount = 1
                retried_cursor._batch_dml_rows_count = None

        retried_cursor.execute.side_effect = execute_side_effect

        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, "SELECT id FROM T", None, None, False
        )
        self._under_test.add_checksum_iterator_for_retry(
            self._mock_cursor, checksum_iterator
        )
        self._mock_cursor._row_count = 1
        self._mock_cursor.rowcount = 1
        self._under_test.add_execute_statement_for_retry(
            self._mock_cursor, "UPDATE T SET x = 1", None, None, False
        )

        self._under_test.retry_transaction(default_retry_delay=0)

        self.assertEqual(original_iterator.close_count, 1)
        self.assertEqual(attempt_1_iterator.close_count, 1)
        self.assertEqual(attempt_2_iterator.close_count, 0)
        self.assertIs(checksum_iterator.iterator, attempt_2_iterator)
        self.assertEqual(list(checksum_iterator), [(2,)])

    def test_retry_transaction_skips_sleep_when_default_retry_delay_is_zero(self):
        with mock.patch(
            "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
        ) as sleep_mock:
            self._under_test.retry_transaction(
                default_retry_delay=0.0,
                aborted_exception=Aborted("plain abort"),
            )
        sleep_mock.assert_not_called()

    def test_retry_transaction_caps_oversized_default_retry_delay(self):
        with mock.patch(
            "google.cloud.spanner_dbapi.transaction_helper.time.sleep"
        ) as sleep_mock:
            self._under_test.retry_transaction(
                default_retry_delay=999.0,
                aborted_exception=Aborted("plain abort"),
            )
        sleep_mock.assert_called_once_with(_MAX_RETRY_DELAY_SECS)

    def test_retry_transaction_validates_default_retry_delay_upfront(self):
        for aborted_exception in (None, Aborted("initial abort")):
            with self.subTest(has_aborted=aborted_exception is not None):
                with self.assertRaisesRegex(
                    ValueError,
                    "default_retry_delay must be a non-negative finite number",
                ):
                    self._under_test.retry_transaction(
                        default_retry_delay=-1.0,
                        aborted_exception=aborted_exception,
                    )
                self._under_test._connection._reset_for_retry.assert_not_called()
                self._under_test._connection._mark_transaction_aborted.assert_not_called()
                self._under_test._connection._rollback_uncommitted_transaction.assert_not_called()

    def test_retry_transaction_raises_when_transaction_already_aborted(self):
        connection = build_connection()
        connection.autocommit = False
        connection._mark_transaction_aborted(RetryAborted(RETRY_ABORTED_ERROR))

        with mock.patch.object(connection, "_reset_for_retry") as reset_mock:
            with self.assertRaisesRegex(
                OperationalError,
                "This transaction has already been aborted. "
                "Rollback this transaction to start a new one.",
            ):
                connection._transaction_helper.retry_transaction(
                    aborted_exception=Aborted("late abort")
                )

        reset_mock.assert_not_called()

    def test_run_with_retry_returns_operation_result_on_success(self):
        result = self._under_test.run_with_retry(lambda: "ok")
        self.assertEqual(result, "ok")

    def test_run_with_retry_retries_on_aborted(self):
        aborted_error = Aborted("aborted")
        operation = mock.Mock(side_effect=[aborted_error, "ok"])

        with mock.patch.object(self._under_test, "retry_transaction") as retry_mock:
            result = self._under_test.run_with_retry(operation)

        self.assertEqual(result, "ok")
        retry_mock.assert_called_once_with(aborted_exception=aborted_error)
        self.assertEqual(operation.call_count, 2)

    def test_run_with_retry_reraises_aborted_in_retry_mode(self):
        aborted_error = Aborted("aborted during replay")
        operation = mock.Mock(side_effect=aborted_error)

        with mock.patch.object(self._under_test, "retry_transaction") as retry_mock:
            with self.assertRaises(Aborted) as raised:
                self._under_test.run_with_retry(operation, in_retry_mode=True)

        self.assertIs(raised.exception, aborted_error)
        retry_mock.assert_not_called()

    def test_run_with_retry_inline_begin_fallback_succeeds_on_retry(self):
        transaction = mock.Mock()
        transaction._transaction_id = None

        def reset_and_begin():
            transaction._transaction_id = b"tx-1"

        transaction._reset_and_begin.side_effect = reset_and_begin
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = transaction

        operation = mock.Mock(
            side_effect=[InvalidArgument("inline begin failed"), "ok"]
        )

        with mock.patch.object(self._under_test, "retry_transaction") as retry_mock:
            result = self._under_test.run_with_retry(operation)

        self.assertEqual(result, "ok")
        transaction._reset_and_begin.assert_called_once_with()
        retry_mock.assert_not_called()
        self.assertEqual(operation.call_count, 2)

    def test_run_with_retry_inline_begin_fallback_propagates_retry_non_aborted_error(
        self,
    ):
        transaction = mock.Mock()
        transaction._transaction_id = None

        def reset_and_begin():
            transaction._transaction_id = b"tx-1"

        transaction._reset_and_begin.side_effect = reset_and_begin
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = transaction

        second_error = InvalidArgument("still invalid")
        operation = mock.Mock(
            side_effect=[InvalidArgument("inline begin failed"), second_error]
        )

        with mock.patch.object(self._under_test, "retry_transaction") as retry_mock:
            with self.assertRaisesRegex(InvalidArgument, "still invalid") as raised:
                self._under_test.run_with_retry(operation)

        self.assertIs(raised.exception, second_error)
        transaction._reset_and_begin.assert_called_once_with()
        retry_mock.assert_not_called()
        self.assertEqual(operation.call_count, 2)

    def test_run_with_retry_inline_begin_fallback_aborted_retries_and_resets_guard(
        self,
    ):
        aborted_error = Aborted("begin aborted")
        first_transaction = mock.Mock()
        first_transaction._transaction_id = None
        first_transaction._reset_and_begin.side_effect = aborted_error

        second_transaction = mock.Mock()
        second_transaction._transaction_id = None

        def begin_second():
            second_transaction._transaction_id = b"tx-2"

        second_transaction._reset_and_begin.side_effect = begin_second
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = first_transaction

        def retry_side_effect(*, aborted_exception=None):
            self.assertIs(aborted_exception, aborted_error)
            self._under_test._connection._transaction = second_transaction

        def operation():
            if self._under_test._connection._transaction._transaction_id is None:
                raise InvalidArgument("inline begin failed")
            return "ok"

        with mock.patch.object(
            self._under_test, "retry_transaction", side_effect=retry_side_effect
        ) as retry_mock:
            result = self._under_test.run_with_retry(operation)

        self.assertEqual(result, "ok")
        first_transaction._reset_and_begin.assert_called_once_with()
        second_transaction._reset_and_begin.assert_called_once_with()
        retry_mock.assert_called_once_with(aborted_exception=aborted_error)

    def test_run_with_retry_inline_begin_fallback_aborted_reraises_in_retry_mode(self):
        aborted_error = Aborted("begin aborted during replay")
        transaction = mock.Mock()
        transaction._transaction_id = None
        transaction._reset_and_begin.side_effect = aborted_error
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = transaction

        operation = mock.Mock(side_effect=InvalidArgument("inline begin failed"))

        with mock.patch.object(self._under_test, "retry_transaction") as retry_mock:
            with self.assertRaises(Aborted) as raised:
                self._under_test.run_with_retry(operation, in_retry_mode=True)

        self.assertIs(raised.exception, aborted_error)
        transaction._reset_and_begin.assert_called_once_with()
        retry_mock.assert_not_called()
        operation.assert_called_once_with()

    def test_run_with_retry_inline_begin_fallback_non_aborted_error_propagates_once(
        self,
    ):
        permission_error = PermissionDenied("begin denied")
        transaction = mock.Mock()
        transaction._transaction_id = None
        transaction._reset_and_begin.side_effect = permission_error
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = transaction

        operation = mock.Mock(side_effect=InvalidArgument("inline begin failed"))

        with mock.patch.object(self._under_test, "retry_transaction") as retry_mock:
            with self.assertRaises(PermissionDenied) as raised:
                self._under_test.run_with_retry(operation)

        self.assertIs(raised.exception, permission_error)
        transaction._reset_and_begin.assert_called_once_with()
        retry_mock.assert_not_called()
        operation.assert_called_once_with()

    def test_run_with_retry_inline_begin_fallback_reraises_when_transaction_id_missing(
        self,
    ):
        transaction = mock.Mock()
        transaction._transaction_id = None
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = transaction

        operation = mock.Mock(side_effect=InvalidArgument("invalid SQL"))

        with self.assertRaisesRegex(InvalidArgument, "invalid SQL"):
            self._under_test.run_with_retry(operation)

        transaction._reset_and_begin.assert_called_once_with()
        operation.assert_called_once_with()

    def test_run_with_retry_skips_inline_begin_fallback_when_transaction_id_present(
        self,
    ):
        transaction = mock.Mock()
        transaction._transaction_id = b"tx-1"
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = transaction

        operation = mock.Mock(side_effect=InvalidArgument("invalid SQL"))

        with self.assertRaisesRegex(InvalidArgument, "invalid SQL"):
            self._under_test.run_with_retry(operation)

        transaction._reset_and_begin.assert_not_called()
        operation.assert_called_once_with()

    def test_run_with_retry_skips_inline_begin_fallback_when_transaction_not_started(
        self,
    ):
        stale_transaction = mock.Mock()
        stale_transaction._transaction_id = None
        self._under_test._connection._spanner_transaction_started = False
        self._under_test._connection._transaction = stale_transaction

        operation = mock.Mock(side_effect=InvalidArgument("operation failed"))

        with self.assertRaisesRegex(InvalidArgument, "operation failed"):
            self._under_test.run_with_retry(operation)

        stale_transaction._reset_and_begin.assert_not_called()
        operation.assert_called_once_with()

    def test_run_with_retry_skips_inline_begin_fallback_when_transaction_missing(self):
        self._under_test._connection._spanner_transaction_started = True
        self._under_test._connection._transaction = None

        operation = mock.Mock(side_effect=InvalidArgument("operation failed"))

        with self.assertRaisesRegex(InvalidArgument, "operation failed"):
            self._under_test.run_with_retry(operation)

        operation.assert_called_once_with()

    def test_retry_transaction_exhausted_reuses_active_aborted_exception(self):
        self._under_test._retry_attempts = 1
        active_aborted = Aborted("active abort from exc_info")

        with mock.patch(
            "google.cloud.spanner_dbapi.transaction_helper.MAX_INTERNAL_RETRIES", 1
        ):
            try:
                raise active_aborted
            except Aborted:
                with self.assertRaises(Aborted) as raised:
                    self._under_test.retry_transaction()

        self.assertIs(raised.exception, active_aborted)

    def test_handle_statement_rejects_unknown_statement_type(self):
        from google.cloud.spanner_dbapi.transaction_helper import (
            StatementDetails,
            _handle_statement,
        )

        invalid_statement = StatementDetails(
            statement_type="UNEXPECTED",
            cursor=self._mock_cursor,
            result_type=ResultType.NONE,
            result_details=None,
        )

        with self.assertRaisesRegex(ValueError, "Unsupported cursor statement type"):
            _handle_statement(invalid_statement, self._mock_cursor)

    def test_replay_statements_closes_retry_iterators_on_failure(self):
        first_cursor = mock.Mock()
        first_iterator = _CloseableRowIterator([(1,)])
        second_cursor = mock.Mock()
        second_iterator = _CloseableRowIterator([])

        def assign_first(*_args, **_kwargs):
            retry_cursor_1._itr = first_iterator

        def fail_second_rowcount(*_args, **_kwargs):
            retry_cursor_2._itr = second_iterator
            retry_cursor_2.rowcount = 5

        retry_cursor_1 = mock.Mock()
        retry_cursor_1._itr = None
        retry_cursor_1.execute.side_effect = assign_first
        retry_cursor_2 = mock.Mock()
        retry_cursor_2._itr = None
        retry_cursor_2.execute.side_effect = fail_second_rowcount

        self._under_test._connection.cursor.side_effect = [
            retry_cursor_1,
            retry_cursor_2,
        ]
        self._under_test._statement_result_details_list.extend(
            [
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=first_cursor,
                    sql="SELECT 1",
                    args=None,
                    result_type=ResultType.NONE,
                    result_details=None,
                ),
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=second_cursor,
                    sql="UPDATE singers SET name = 'a' WHERE id = 1",
                    args=None,
                    result_type=ResultType.ROW_COUNT,
                    result_details=2,
                ),
            ]
        )

        with self.assertRaisesRegex(RetryAborted, RETRY_ABORTED_ERROR):
            self._under_test._replay_statements()

        self.assertEqual(first_iterator.close_count, 1)
        self.assertEqual(second_iterator.close_count, 1)
        self.assertIsNone(retry_cursor_1._itr)
        self.assertIsNone(retry_cursor_2._itr)

    def test_replay_statements_closes_unhanded_off_iterators_on_success(self):
        first_cursor = mock.Mock()
        unhanded_iterator = _CloseableRowIterator([(1,)])
        second_cursor = mock.Mock()
        original_iterator = _CloseableRowIterator([(1,), (2,)])
        checksum_iterator = ChecksumIterator(original_iterator)
        self.assertEqual(next(checksum_iterator), (1,))
        second_cursor._itr = checksum_iterator
        handed_off_iterator = _CloseableRowIterator([(1,), (2,)])

        def assign_first(*_args, **_kwargs):
            retry_cursor_1._itr = unhanded_iterator

        def assign_second(*_args, **_kwargs):
            retry_cursor_2._itr = handed_off_iterator

        retry_cursor_1 = mock.Mock()
        retry_cursor_1._itr = None
        retry_cursor_1.execute.side_effect = assign_first
        retry_cursor_2 = mock.Mock()
        retry_cursor_2._itr = None
        retry_cursor_2.execute.side_effect = assign_second

        self._under_test._connection.cursor.side_effect = [
            retry_cursor_1,
            retry_cursor_2,
        ]
        self._under_test._statement_result_details_list.extend(
            [
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=first_cursor,
                    sql="SELECT 1",
                    args=None,
                    result_type=ResultType.NONE,
                    result_details=None,
                ),
                ExecuteStatement(
                    statement_type=CursorStatementType.EXECUTE,
                    cursor=second_cursor,
                    sql="SELECT 2",
                    args=None,
                    result_type=ResultType.NONE,
                    result_details=None,
                ),
                ChecksumStatement(
                    statement_type=CursorStatementType.CHECKSUM_ITERATOR,
                    cursor=second_cursor,
                    result_type=ResultType.CHECKSUM,
                    result_details=checksum_iterator,
                ),
            ]
        )

        self._under_test._replay_statements()

        self.assertEqual(unhanded_iterator.close_count, 1)
        self.assertIsNone(retry_cursor_1._itr)
        self.assertEqual(handed_off_iterator.close_count, 0)
        self.assertIsNone(retry_cursor_2._itr)
        self.assertEqual(next(checksum_iterator), (2,))
