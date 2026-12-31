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

"SQL parsing and classification utils."

import datetime
import decimal
import re
import warnings

import sqlparse

from google.cloud import spanner_v1 as spanner
from google.cloud.spanner_v1 import JsonObject

from . import client_side_statement_parser
from .exceptions import Error
from .parsed_statement import ParsedStatement, Statement, StatementType
from .types import DateStr, TimestampStr

# Note: This mapping deliberately does not contain a value for float.
# The reason for that is that it is better to just let Spanner determine
# the parameter type instead of specifying one explicitly. The reason for
# this is that if the client specifies FLOAT64, and the actual column that
# the parameter is used for is of type FLOAT32, then Spanner will return an
# error. If however the client does not specify a type, then Spanner will
# automatically choose the appropriate type based on the column where the
# value will be inserted/updated or that it will be compared with.
TYPES_MAP = {
    bool: spanner.param_types.BOOL,
    bytes: spanner.param_types.BYTES,
    str: spanner.param_types.STRING,
    int: spanner.param_types.INT64,
    datetime.datetime: spanner.param_types.TIMESTAMP,
    datetime.date: spanner.param_types.DATE,
    DateStr: spanner.param_types.DATE,
    TimestampStr: spanner.param_types.TIMESTAMP,
    decimal.Decimal: spanner.param_types.NUMERIC,
    JsonObject: spanner.param_types.JSON,
}

# Note: SPANNER_RESERVED_KEYWORDS is retained for backwards compatibility with
# downstream packages (e.g. sqlalchemy-spanner). The Spanner DB-API driver quotes
# identifiers unconditionally and does not use this list internally.
SPANNER_RESERVED_KEYWORDS = {
    "ALL",
    "AND",
    "ANY",
    "ARRAY",
    "AS",
    "ASC",
    "ASSERT_ROWS_MODIFIED",
    "AT",
    "BETWEEN",
    "BY",
    "CASE",
    "CAST",
    "COLLATE",
    "CONTAINS",
    "CREATE",
    "CROSS",
    "CUBE",
    "CURRENT",
    "DEFAULT",
    "DEFINE",
    "DESC",
    "DISTINCT",
    "DROP",
    "ELSE",
    "END",
    "ENUM",
    "ESCAPE",
    "EXCEPT",
    "EXCLUDE",
    "EXISTS",
    "EXTRACT",
    "FALSE",
    "FETCH",
    "FOLLOWING",
    "FOR",
    "FROM",
    "FULL",
    "GRAPH_TABLE",
    "GROUP",
    "GROUPING",
    "GROUPS",
    "HASH",
    "HAVING",
    "IF",
    "IGNORE",
    "IN",
    "INNER",
    "INTERSECT",
    "INTERVAL",
    "INTO",
    "IS",
    "JOIN",
    "LATERAL",
    "LEFT",
    "LIKE",
    "LIMIT",
    "LOOKUP",
    "MERGE",
    "NATURAL",
    "NEW",
    "NO",
    "NOT",
    "NULL",
    "NULLS",
    "OF",
    "ON",
    "OR",
    "ORDER",
    "OUTER",
    "OVER",
    "PARTITION",
    "PRECEDING",
    "PROTO",
    "QUALIFY",
    "RANGE",
    "RECURSIVE",
    "RESPECT",
    "RIGHT",
    "ROLLUP",
    "ROWS",
    "SELECT",
    "SET",
    "SOME",
    "STRUCT",
    "TABLESAMPLE",
    "THEN",
    "TO",
    "TREAT",
    "TRUE",
    "UNBOUNDED",
    "UNION",
    "UNNEST",
    "USING",
    "WHEN",
    "WHERE",
    "WINDOW",
    "WITH",
    "WITHIN",
}

STMT_DDL = "DDL"
STMT_NON_UPDATING = "NON_UPDATING"
STMT_UPDATING = "UPDATING"
STMT_INSERT = "INSERT"

# Heuristic for identifying statements that don't need to be run as updates.
RE_NON_UPDATE = re.compile(r"^[\s(]*(SELECT|GRAPH|FROM)\b", re.IGNORECASE)

RE_WITH = re.compile(r"^[\s(]*(WITH)\b", re.IGNORECASE)

# DDL statements follow
# https://cloud.google.com/spanner/docs/data-definition-language
RE_DDL = re.compile(
    r"^\s*(CREATE|ALTER|DROP|GRANT|REVOKE|RENAME|ANALYZE)", re.IGNORECASE | re.DOTALL
)

RE_IS_INSERT = re.compile(r"^\s*(INSERT\s+)", re.IGNORECASE | re.DOTALL)
RE_IS_UPDATE = re.compile(r"^\s*(UPDATE\s+)", re.IGNORECASE | re.DOTALL)
RE_IS_DELETE = re.compile(r"^\s*(DELETE\s+)", re.IGNORECASE | re.DOTALL)

RE_INSERT = re.compile(
    # Only match the `INSERT INTO <table_name> (columns...)
    # otherwise the rest of the statement could be a complex
    # operation.
    r"^\s*INSERT(?:\s+INTO)?\s+(?P<table_name>[^\s\(\)]+)\s*\((?P<columns>[^\(\)]+)\)",
    re.IGNORECASE | re.DOTALL,
)
"""Deprecated: Use the RE_IS_INSERT, RE_IS_UPDATE, and RE_IS_DELETE regexes"""

RE_VALUES_TILL_END = re.compile(r"VALUES\s*\(.+$", re.IGNORECASE | re.DOTALL)

RE_VALUES_PYFORMAT = re.compile(
    # To match: (%s, %s,....%s)
    r"(\(\s*%s[^\(\)]+\))",
    re.DOTALL,
)

RE_PYFORMAT = re.compile(r"(%s|%\([^\(\)]+\)s)+", re.DOTALL)


def classify_stmt(query):
    """Determine SQL query type.
    :type query: str
    :param query: A SQL query.
    :rtype: str
    :returns: The query type name.
    """
    warnings.warn(
        "This method is deprecated. Use _classify_stmt method", DeprecationWarning
    )

    # sqlparse will strip Cloud Spanner comments,
    # still, special commenting styles, like
    # PostgreSQL dollar quoted comments are not
    # supported and will not be stripped.
    query = sqlparse.format(query, strip_comments=True).strip()

    if RE_DDL.match(query):
        return STMT_DDL

    if RE_IS_INSERT.match(query):
        return STMT_INSERT

    if RE_NON_UPDATE.match(query) or RE_WITH.match(query):
        # As of 13-March-2020, Cloud Spanner only supports WITH for DQL
        # statements and doesn't yet support WITH for DML statements.
        return STMT_NON_UPDATING

    return STMT_UPDATING


def classify_statement(query, args=None):
    """Determine SQL query type.

    It is an internal method that can make backwards-incompatible changes.

    :type query: str
    :param query: A SQL query.

    :rtype: ParsedStatement
    :returns: parsed statement attributes.
    """
    # Check for RUN PARTITION command to avoid sqlparse processing it.
    # sqlparse fails with "Maximum grouping depth exceeded" on long partition IDs.
    if re.match(r"^\s*RUN\s+PARTITION\s+.+", query, re.IGNORECASE):
        return client_side_statement_parser.parse_stmt(query.strip())

    # sqlparse will strip Cloud Spanner comments,
    # still, special commenting styles, like
    # PostgreSQL dollar quoted comments are not
    # supported and will not be stripped.
    query = sqlparse.format(query, strip_comments=True).strip()
    if query == "":
        return None
    parsed_statement: ParsedStatement = client_side_statement_parser.parse_stmt(query)
    if parsed_statement is not None:
        return parsed_statement
    query, args = sql_pyformat_args_to_spanner(query, args or None)
    statement = Statement(
        query,
        args,
        get_param_types(args or None),
    )
    statement_type = _get_statement_type(query)
    return ParsedStatement(statement_type, statement)


def _skip_leading_statement_hint(query: str) -> int:
    """Return the end offset past a single leading GoogleSQL ``@{...}`` hint.

    This is an intentionally limited stop-gap until statement classification is
    replaced by a full SQL tokenizer. It skips a single leading ``@{...}``
    block (supporting simple single-, double-, and backtick-quoted values with
    backslash escapes; not triple-quoted literals containing an embedded quote
    before ``}``), returning the index right after ``}``, ``0`` if no hint is
    present, or ``len(query)`` if ``@{`` is unclosed. Callers use the offset for
    classification and ``ensure_where_clause()`` checks while leaving the SQL
    sent to Spanner unchanged. It does not handle dialect-specific comment
    hints (which ``classify_statement()`` strips via ``sqlparse``).
    """
    index = 0
    length = len(query)
    while index < length and query[index].isspace():
        index += 1
    if index >= length or query[index] != "@":
        return 0
    index += 1
    while index < length and query[index].isspace():
        index += 1
    if index >= length or query[index] != "{":
        return 0

    index += 1
    quote_character = None
    while index < length:
        character = query[index]
        if quote_character is not None:
            if character == "\\":
                index += 2
                continue
            if character == quote_character:
                quote_character = None
        elif character in ("'", '"', "`"):
            quote_character = character
        elif character == "}":
            return index + 1
        index += 1

    # An unclosed @{... consumes the remainder of the statement.
    return length


def _get_statement_type(query: str) -> StatementType:
    if RE_DDL.match(query):
        return StatementType.DDL
    hint_end = _skip_leading_statement_hint(query)
    statement = query[hint_end:] if hint_end else query
    if RE_IS_INSERT.match(statement):
        return StatementType.INSERT
    if RE_NON_UPDATE.match(statement) or RE_WITH.match(statement):
        # As of 13-March-2020, Cloud Spanner only supports WITH for DQL
        # statements and doesn't yet support WITH for DML statements.
        return StatementType.QUERY

    if RE_IS_UPDATE.match(statement) or RE_IS_DELETE.match(statement):
        return StatementType.UPDATE

    return StatementType.UNKNOWN


def sql_pyformat_args_to_spanner(sql, params):
    """
    Transform pyformat set SQL to named arguments for Cloud Spanner.
    It will also unescape previously escaped format specifiers
    like %%s to %s.
    For example:
        SQL:      'SELECT * from t where f1=%s, f2=%s, f3=%s'
        Params:   ('a', 23, '888***')
    becomes:
        SQL:      'SELECT * from t where f1=@a0, f2=@a1, f3=@a2'
        Params:   {'a0': 'a', 'a1': 23, 'a2': '888***'}

    OR
        SQL:      'SELECT * from t where f1=%(f1)s, f2=%(f2)s, f3=%(f3)s'
        Params:   {'f1': 'a', 'f2': 23, 'f3': '888***', 'extra': 'aye')
    becomes:
        SQL:      'SELECT * from t where f1=@a0, f2=@a1, f3=@a2'
        Params:   {'a0': 'a', 'a1': 23, 'a2': '888***'}

    :type sql: str
    :param sql: A SQL request.

    :type params: list
    :param params: A list of parameters.

    :rtype: tuple(str, dict)
    :returns: A tuple of the sanitized SQL and a dictionary of the named
              arguments.
    """
    if not params:
        return sql.replace("%%", "%"), None

    found_pyformat_placeholders = RE_PYFORMAT.findall(sql)
    params_is_dict = isinstance(params, dict)

    if params_is_dict:
        if not found_pyformat_placeholders:
            return sql.replace("%%", "%"), params
    else:
        n_params = len(params) if params else 0
        n_matches = len(found_pyformat_placeholders)
        if n_matches != n_params:
            raise Error(
                "pyformat_args mismatch\ngot %d args from %s\n"
                "want %d args in %s"
                % (n_matches, found_pyformat_placeholders, n_params, params)
            )

    named_args = {}
    # We've now got for example:
    # Case a) Params is a non-dict
    #   SQL:      'SELECT * from t where f1=%s, f2=%s, f3=%s'
    #   Params:   ('a', 23, '888***')
    # Case b) Params is a dict and the matches are %(value)s'
    for i, pyfmt in enumerate(found_pyformat_placeholders):
        key = "a%d" % i
        sql = sql.replace(pyfmt, "@" + key, 1)
        if params_is_dict:
            # The '%(key)s' case, so interpolate it.
            resolved_value = pyfmt % params
            named_args[key] = resolved_value
        else:
            named_args[key] = params[i]

    return sql.replace("%%", "%"), named_args


def get_param_types(params):
    """Determine Cloud Spanner types for the given parameters.

    :type params: dict
    :param params: Parameters requiring to find Cloud Spanner types.

    :rtype: dict
    :returns: The types index for the given parameters.
    """
    if params is None:
        return

    param_types = {}

    for key, value in params.items():
        type_ = type(value)
        if type_ in TYPES_MAP:
            param_types[key] = TYPES_MAP[type_]

    return param_types


def ensure_where_clause(sql: str) -> str:
    """
    Cloud Spanner requires a WHERE clause on UPDATE and DELETE statements.
    Add a dummy WHERE clause if not detected.

    :type sql: str
    :param sql: SQL code to check.
    """
    # Skip legacy dummy WHERE 1=1 injection for hint-prefixed DML.
    if _skip_leading_statement_hint(sql):
        return sql

    if any(isinstance(token, sqlparse.sql.Where) for token in sqlparse.parse(sql)[0]):
        return sql

    return sql + " WHERE 1=1"


_QUOTED_IDENTIFIER_RE = re.compile(r"\A`(\\.|[^`\\])*`\Z", re.DOTALL)
_QUALIFIED_PART_RE = re.compile(r"`(?:\\.|[^`\\])*`|[^.]+")
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")


def escape_name(name: str) -> str:
    """Apply GoogleSQL backticks to the identifier and escape embedded delimiters.

    :type name: str
    :param name: Identifier name to escape.

    :rtype: str
    :returns: Escaped and quoted identifier.
    :raises TypeError: if the name is not a string.
    :raises ValueError: if the name contains ASCII control characters or is
        an invalid qualified identifier.
    """
    if not isinstance(name, str):
        raise TypeError(f"Identifier must be a string, got {type(name).__name__}")
    if not name:
        return name

    if _CONTROL_CHAR_RE.search(name):
        raise ValueError(f"Invalid identifier: {name!r}")

    if _QUOTED_IDENTIFIER_RE.match(name):
        return name

    if "." in name:
        parts = _QUALIFIED_PART_RE.findall(name)
        if not parts or ".".join(parts) != name:
            raise ValueError(f"Invalid qualified identifier: {name!r}")
        return ".".join(escape_name(part) for part in parts)

    escaped = name.replace("\\", "\\\\").replace("`", "\\`")
    return f"`{escaped}`"
