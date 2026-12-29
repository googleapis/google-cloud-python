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

"""Internal executor for explicit DB-API DDL batches."""

from __future__ import annotations

from typing import TYPE_CHECKING, List

import sqlparse

from google.cloud.spanner_dbapi import parse_utils
from google.cloud.spanner_dbapi.exceptions import (
    _TRANSLATABLE_API_ERRORS,
    ProgrammingError,
    _translate_api_error,
)
from google.cloud.spanner_dbapi.parsed_statement import StatementType

if TYPE_CHECKING:  # pragma: NO COVER
    from google.cloud.spanner_dbapi.connection import Connection


def _is_whitespace_or_comment(token: sqlparse.sql.Token) -> bool:
    return token.is_whitespace or token.ttype in sqlparse.tokens.Comment


def _strip_trailing_semicolons(
    tokens: List[sqlparse.sql.Token],
) -> List[sqlparse.sql.Token]:
    """Drop trailing semicolons and any whitespace or comments after them."""
    end = len(tokens)
    while end > 0:
        index = end - 1
        while index >= 0 and _is_whitespace_or_comment(tokens[index]):
            index -= 1
        if (
            index >= 0
            and tokens[index].ttype is sqlparse.tokens.Punctuation
            and tokens[index].value == ";"
        ):
            end = index
        else:
            break
    return tokens[:end]


def _parse_ddl_batch_statements(sql: str) -> List[str]:
    """Split and validate one or more DDL statements for a DDL batch.

    Preserves inline comments and query hints (such as ``/*@ ... */`` inside
    view definitions) while stripping trailing semicolons.
    """
    if not isinstance(sql, str):
        raise ProgrammingError("Only DDL statements are allowed in batch DDL mode.")

    statements: List[str] = []
    for parsed in sqlparse.parse(sql):
        tokens = _strip_trailing_semicolons(list(parsed.flatten()))
        first_code_token = next(
            (token for token in tokens if not _is_whitespace_or_comment(token)),
            None,
        )
        if first_code_token is None:
            continue
        if parse_utils._get_statement_type(first_code_token.value) != StatementType.DDL:
            raise ProgrammingError("Only DDL statements are allowed in batch DDL mode.")
        statements.append("".join(token.value for token in tokens).strip())

    if not statements:
        raise ProgrammingError("Only DDL statements are allowed in batch DDL mode.")

    return statements


class _BatchDdlExecutor:
    """Internal executor used when an explicit DDL batch is active.

    Accepts only DDL statements, buffering them locally and submitting them
    together in a single ``UpdateDatabaseDdl`` request when
    :meth:`run_batch_ddl` is called.
    """

    def __init__(self, connection: Connection) -> None:
        self._connection = connection
        self._statements: List[str] = []

    def execute_statement(self, sql: str) -> None:
        """Validate and buffer one or more DDL statements in memory.

        :type sql: str
        :param sql: One or more semicolon-separated DDL statements.

        :raises: :class:`ProgrammingError` if ``sql`` is empty or contains any
            non-DDL statement.
        """
        statements = _parse_ddl_batch_statements(sql)
        self._statements.extend(statements)

    def run_batch_ddl(self) -> None:
        """Execute all buffered DDL statements in a single Spanner DDL batch.

        :raises: :class:`ProgrammingError` if the connection is read-only or if
            the server rejects the DDL with ``InvalidArgument``.
        :raises: :class:`ValueError` if no database is configured on the
            connection.
        :raises: :class:`IntegrityError` on ``AlreadyExists``,
            ``FailedPrecondition``, or ``OutOfRange`` errors.
        :raises: :class:`OperationalError` on ``InternalServerError`` errors.
        """
        if self._connection.read_only:
            raise ProgrammingError(
                "Cannot execute DDL statements when the connection is in read-only mode"
            )
        if self._connection.database is None:
            raise ValueError("Database needs to be passed for this operation")
        if not self._statements:
            return
        ddl_statements = self._statements
        self._statements = []
        try:
            self._connection.database.update_ddl(ddl_statements).result()
        except _TRANSLATABLE_API_ERRORS as error:
            translated = _translate_api_error(error)
            raise translated from error
