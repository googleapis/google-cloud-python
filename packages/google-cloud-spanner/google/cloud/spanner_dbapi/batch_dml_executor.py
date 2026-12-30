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
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from google.api_core.exceptions import Aborted
from google.rpc.code_pb2 import OK

from google.cloud.spanner_dbapi.exceptions import (
    _TRANSLATABLE_API_ERRORS,
    ProgrammingError,
    _translate_api_error,
)
from google.cloud.spanner_dbapi.parsed_statement import (
    ParsedStatement,
    Statement,
    StatementType,
)
from google.cloud.spanner_dbapi.utils import StreamedManyResultSets
from google.cloud.spanner_v1._helpers import _api_error_from_status

if TYPE_CHECKING:
    from google.cloud.spanner_dbapi.cursor import Cursor


class BatchDmlExecutor:
    """Executor that is used when a DML batch is started. These batches only
    accept DML statements. All DML statements are buffered locally and sent to
    Spanner when runBatch() is called.

    :type "Cursor": :class:`~google.cloud.spanner_dbapi.cursor.Cursor`
    :param cursor:
    """

    def __init__(self, cursor: Cursor):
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


def run_batch_dml(
    cursor: Cursor, statements: List[Statement]
) -> StreamedManyResultSets:
    """Executes all the dml statements by making a batch call to Spanner.

    :type cursor: Cursor
    :param cursor: Database Cursor object

    :type statements: List[Statement]
    :param statements: list of statements to execute in batch

    :raises: :class:`ProgrammingError`: if the connection is in read-only mode.
    """
    connection = cursor.connection
    if connection.read_only:
        raise ProgrammingError(
            "Cannot execute DML statements when the connection is in read-only mode"
        )
    many_result_set = StreamedManyResultSets()
    if not statements:
        return many_result_set
    statements_tuple = [statement.get_tuple() for statement in statements]
    try:
        if not connection._client_transaction_started:
            row_counts = connection.database.run_in_transaction(
                _execute_batch_update,
                statements_tuple,
                timeout=cursor.timeout,
                last_statement=True,
            )
        else:
            row_counts = connection._transaction_helper.run_with_retry(
                lambda: _execute_batch_update(
                    connection.transaction_checkout(),
                    statements_tuple,
                    timeout=cursor.timeout,
                ),
                in_retry_mode=cursor._in_retry_mode,
            )
            cursor._batch_dml_rows_count = row_counts
    # Translate ExecuteBatchDml RPC and deferred Commit errors here; non-OK
    # response statuses are already translated inside _execute_batch_update.
    except _TRANSLATABLE_API_ERRORS as error:
        raise _translate_api_error(error) from error
    many_result_set.add_iter(iter(row_counts))
    cursor._row_count = sum(max(count, 0) for count in row_counts)
    return many_result_set


def _execute_batch_update(
    transaction: Any,
    statements: List[Any],
    timeout: Optional[float] = None,
    last_statement: bool = False,
) -> List[int]:
    kwargs: Dict[str, Any] = {}
    if last_statement:
        kwargs["last_statement"] = True
    if timeout is not None:
        kwargs["timeout"] = timeout

    status, row_counts = transaction.batch_update(statements, **kwargs)
    if status.code != OK:
        api_error = _api_error_from_status(status)
        if isinstance(api_error, Aborted):
            raise api_error
        # Keep Aborted raw so transaction retry loops can handle it. Translate
        # all other non-OK batch statuses here (including codes outside
        # _TRANSLATABLE_API_ERRORS, which fall back to OperationalError)
        # rather than letting run_batch_dml's narrower RPC handler catch them.
        raise _translate_api_error(api_error) from api_error
    return row_counts


class BatchMode(Enum):
    DML = 1
    DDL = 2
    NONE = 3
