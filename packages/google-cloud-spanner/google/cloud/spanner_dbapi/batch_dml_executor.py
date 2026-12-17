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

from enum import Enum
from typing import TYPE_CHECKING, Any, List

from google.api_core.exceptions import Aborted
from google.protobuf import any_pb2
from google.protobuf.message import DecodeError
from google.rpc.code_pb2 import ABORTED, OK
from google.rpc.error_details_pb2 import RetryInfo

from google.cloud.spanner_dbapi.parsed_statement import (
    ParsedStatement,
    Statement,
    StatementType,
)
from google.cloud.spanner_dbapi.utils import StreamedManyResultSets

if TYPE_CHECKING:
    from google.cloud.spanner_dbapi.cursor import Cursor


class BatchDmlExecutor:
    """Executor that is used when a DML batch is started. These batches only
    accept DML statements. All DML statements are buffered locally and sent to
    Spanner when runBatch() is called.

    :type "Cursor": :class:`~google.cloud.spanner_dbapi.cursor.Cursor`
    :param cursor:
    """

    def __init__(self, cursor: "Cursor"):
        self._cursor = cursor
        self._connection = cursor.connection
        self._statements: List[Statement] = []

    def execute_statement(self, parsed_statement: ParsedStatement):
        """Executes the statement when dml batch is active by buffering the
        statement in-memory.

        :type parsed_statement: ParsedStatement
        :param parsed_statement: parsed statement containing sql query and query
         params
        """
        from google.cloud.spanner_dbapi import ProgrammingError

        # Note: Let the server handle it if the client-side parser did not
        # recognize the type of statement.
        if (
            parsed_statement.statement_type != StatementType.UPDATE
            and parsed_statement.statement_type != StatementType.INSERT
            and parsed_statement.statement_type != StatementType.UNKNOWN
        ):
            raise ProgrammingError("Only DML statements are allowed in batch DML mode.")
        self._statements.append(parsed_statement.statement)

    def run_batch_dml(self):
        """Executes all the buffered statements on the active dml batch by
        making a call to Spanner.
        """
        return run_batch_dml(self._cursor, self._statements)


def run_batch_dml(cursor: "Cursor", statements: List[Statement]):
    """Executes all the dml statements by making a batch call to Spanner.

    :type cursor: Cursor
    :param cursor: Database Cursor object

    :type statements: List[Statement]
    :param statements: list of statements to execute in batch

    :raises: :class:`ProgrammingError`: if the connection is in read-only mode.
    """
    from google.cloud.spanner_dbapi import OperationalError, ProgrammingError

    connection = cursor.connection
    if connection.read_only:
        raise ProgrammingError(
            "Cannot execute DML statements when the connection is in read-only mode"
        )
    many_result_set = StreamedManyResultSets()
    if not statements:
        return many_result_set
    statements_tuple = []
    for statement in statements:
        statements_tuple.append(statement.get_tuple())
    if not connection._client_transaction_started:
        res = connection.database.run_in_transaction(
            _do_batch_update_autocommit,
            statements_tuple,
            timeout=cursor.timeout,
        )
        many_result_set.add_iter(res)
        cursor._row_count = sum([max(val, 0) for val in res])
    else:
        retry_count = 0
        while True:
            transaction = None
            try:
                transaction = connection.transaction_checkout()
                kwargs = {}
                if cursor.timeout is not None:
                    kwargs["timeout"] = cursor.timeout
                status, res = transaction.batch_update(statements_tuple, **kwargs)
                if status.code == ABORTED:
                    raise _aborted_from_status(status)
                elif status.code != OK:
                    if not transaction._transaction_id:
                        # This should normally not happen,
                        # but we safeguard against it just to be sure.
                        if retry_count > 0:
                            raise OperationalError(status.message)
                        retry_count += 1
                        transaction._reset_and_begin()
                        continue
                    raise OperationalError(status.message)

                cursor._batch_dml_rows_count = res
                many_result_set.add_iter(res)
                cursor._row_count = sum([max(val, 0) for val in res])
                return many_result_set
            except Aborted as exception:
                # We are raising it so it could be handled in transaction_helper.py and is retried
                if cursor._in_retry_mode:
                    raise
                else:
                    connection._transaction_helper.retry_transaction(
                        aborted_exception=exception
                    )
            except Exception as ex:
                if transaction is not None and not transaction._transaction_id:
                    transaction._reset_and_begin()
                    continue
                raise ex


def _aborted_from_status(status: Any) -> Aborted:
    details: List[RetryInfo] = []
    for detail in status.details:
        if isinstance(detail, any_pb2.Any) and detail.Is(RetryInfo.DESCRIPTOR):
            retry_info = RetryInfo()
            try:
                detail.Unpack(retry_info)
            except DecodeError:
                continue
            details.append(retry_info)
    return Aborted(status.message, details=details)


def _do_batch_update_autocommit(transaction, statements, timeout=None):
    from google.cloud.spanner_dbapi import OperationalError

    kwargs = {"last_statement": True}
    if timeout is not None:
        kwargs["timeout"] = timeout

    status, res = transaction.batch_update(statements, **kwargs)
    if status.code == ABORTED:
        raise _aborted_from_status(status)
    elif status.code != OK:
        raise OperationalError(status.message)
    return res


class BatchMode(Enum):
    DML = 1
    DDL = 2
    NONE = 3
