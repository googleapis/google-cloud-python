# Copyright 2021 Google LLC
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
import base64
import collections.abc
import functools
import re
import string
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple, Union

import sqlalchemy
from google.api_core.client_options import ClientOptions
from google.auth.credentials import AnonymousCredentials
from google.cloud.spanner_v1 import Client, TransactionOptions, param_types
from google.cloud.spanner_v1.data_types import JsonObject
from sqlalchemy import ForeignKeyConstraint, PickleType, TypeDecorator, types
from sqlalchemy.engine.base import Engine
from sqlalchemy.engine.default import DefaultDialect, DefaultExecutionContext
from sqlalchemy.event import listens_for
from sqlalchemy.exc import NoSuchTableError
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import Pool
from sqlalchemy.sql import elements, expression
from sqlalchemy.sql.compiler import (
    RESERVED_WORDS,
    DDLCompiler,
    GenericTypeCompiler,
    IdentifierPreparer,
    SQLCompiler,
    selectable,
)
from sqlalchemy.sql.operators import json_path_getitem_op

from google.cloud import spanner_dbapi
from google.cloud.sqlalchemy_spanner import version as sqlalchemy_spanner_version
from google.cloud.sqlalchemy_spanner._opentelemetry_tracing import (
    record_query_parameters,
    trace_call,
)

# Defensively decouple the Alembic import so the Spanner dialect does not
# hard-depend on Alembic at runtime. A database dialect does not inherently
# require a schema migration tool, and consumers using only SQLAlchemy Core
# or ORM (or managing DDL outside of Alembic) can still import and use the
# dialect even if Alembic is omitted or unavailable in the environment
# (see #18584).
try:
    from alembic.ddl.base import (
        ColumnNullable,
        ColumnType,
        alter_column,
        alter_table,
        format_server_default,
        format_type,
    )

    HAS_ALEMBIC_INSTALLED = True
except ImportError:
    HAS_ALEMBIC_INSTALLED = False

USING_SQLACLCHEMY_20 = False
if sqlalchemy.__version__.split(".")[0] == "2":
    USING_SQLACLCHEMY_20 = True

if USING_SQLACLCHEMY_20:
    from sqlalchemy.engine.reflection import ObjectKind


_INITIAL_READ_ONLY_KEY = "_sqlalchemy_spanner_initial_read_only"


def _unwrap_spanner_connection(
    dbapi_connection: Any,
) -> Optional[spanner_dbapi.Connection]:
    """Return the underlying ``spanner_dbapi.Connection``, if any."""
    if isinstance(dbapi_connection, spanner_dbapi.Connection):
        return dbapi_connection
    if hasattr(dbapi_connection, "dbapi_connection"):
        dbapi_connection = dbapi_connection.dbapi_connection
    elif hasattr(dbapi_connection, "connection"):
        dbapi_connection = dbapi_connection.connection
    if isinstance(dbapi_connection, spanner_dbapi.Connection):
        return dbapi_connection
    return None


# Stop-gap in the dialect layer until spanner_dbapi.Connection owns its initial
# connection state and provides a reset() method.
@listens_for(Pool, "checkout")
def _record_initial_connection_state(
    dbapi_connection: Any,
    connection_record: Any = None,
    connection_proxy: Any = None,
) -> None:
    """Record a pooled Spanner connection's initial read-only mode on first checkout."""
    spanner_connection = _unwrap_spanner_connection(dbapi_connection)
    if spanner_connection is None:
        return
    record_info = getattr(connection_record, "info", None)
    if isinstance(record_info, dict) and _INITIAL_READ_ONLY_KEY not in record_info:
        record_info[_INITIAL_READ_ONLY_KEY] = bool(spanner_connection.read_only)


@listens_for(Pool, "reset")
def reset_connection(
    dbapi_conn: Any,
    connection_record: Any,
    reset_state: Any = None,
) -> None:
    """An event of returning a connection back to a pool."""
    spanner_connection = _unwrap_spanner_connection(dbapi_conn)
    if spanner_connection is not None:
        if spanner_connection._spanner_transaction_started:
            spanner_connection.rollback()

        spanner_connection.staleness = None
        record_info = getattr(connection_record, "info", None)
        if isinstance(record_info, dict) and _INITIAL_READ_ONLY_KEY in record_info:
            spanner_connection.read_only = bool(record_info[_INITIAL_READ_ONLY_KEY])


# TODO(https://github.com/googleapis/google-cloud-python/issues/19209): Move the
# GoogleSQL identifier escaping, unquoted-identifier check, and backslash-escape
# decoding helpers below into google.cloud.spanner_dbapi (once
# sqlalchemy-spanner can depend on a release that includes them) so
# spanner_dbapi, sqlalchemy-spanner, and django-google-spanner share a single
# implementation.

# GoogleSQL rejects raw newlines and unescaped ASCII control characters
# (0x00-0x1F and 0x7F) inside quoted strings and identifiers.
# Write them using equivalent GoogleSQL escape sequences (\n, \r, \t, or \u00xx)
# so Spanner decodes them back to the original characters.
_CONTROL_CHAR_ESCAPE_MAP = {
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
    **{
        chr(codepoint): f"\\u{codepoint:04x}"
        for codepoint in (*range(0x00, 0x20), 0x7F)
        if chr(codepoint) not in ("\n", "\r", "\t")
    },
}

_SPANNER_STRING_ESCAPE_TABLE = str.maketrans(
    {
        "\\": "\\\\",
        '"': '\\"',
        "'": "\\'",
        **_CONTROL_CHAR_ESCAPE_MAP,
    }
)

# Escape backticks as \u0060 instead of \` because spanner_dbapi currently uses
# sqlparse to split DDLs and strip comments, and sqlparse treats \` inside a
# backtick-quoted identifier as the closing backtick. GoogleSQL decodes \u0060
# to a literal backtick just like \`.
# TODO(https://github.com/googleapis/google-cloud-python/issues/19209): Switch
# backtick escaping to \` once spanner_dbapi uses a lexical parser that
# understands GoogleSQL backslash escapes.
_SPANNER_IDENTIFIER_ESCAPE_TABLE = str.maketrans(
    {
        "\\": "\\\\",
        "`": "\\u0060",
        **_CONTROL_CHAR_ESCAPE_MAP,
    }
)

# Single-character GoogleSQL backslash escapes decoded during identifier unescaping.
_GOOGLESQL_SINGLE_CHAR_UNESCAPE_TABLE = {
    "a": "\a",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "\\": "\\",
    "?": "?",
    '"': '"',
    "'": "'",
    "`": "`",
}

# Expected hex digit counts for GoogleSQL numeric escapes (\xHH, \uHHHH, \UHHHHHHHH).
_HEX_ESCAPE_DIGIT_COUNTS = {"x": 2, "X": 2, "u": 4, "U": 8}

# GoogleSQL unquoted identifiers must start with an ASCII letter or '_' and
# continue with ASCII letters, digits, or '_'.
_UNQUOTED_IDENTIFIER_FIRST_CHARS = frozenset(string.ascii_letters + "_")
_UNQUOTED_IDENTIFIER_CHARS = frozenset(string.ascii_letters + string.digits + "_")
_OCTAL_DIGITS = frozenset("01234567")
_HEX_DIGITS = frozenset(string.hexdigits)


def _is_valid_unquoted_identifier(value: str) -> bool:
    """Return True if value can be used unquoted in GoogleSQL.

    Unquoted GoogleSQL identifiers must start with an ASCII letter or ``_``
    and contain only ASCII letters, digits, or ``_``.

    Example:
        ``"col_1"`` returns ``True``; ``"1col"`` and ``"col-1"`` return
        ``False``.
    """
    return (
        bool(value)
        and value[0] in _UNQUOTED_IDENTIFIER_FIRST_CHARS
        and all(character in _UNQUOTED_IDENTIFIER_CHARS for character in value[1:])
    )


def _decode_octal_escape(value: str, escape_start_index: int) -> tuple[str, int]:
    r"""Decode a 3-digit GoogleSQL octal escape (\ooo) for bytes 0x00-0xFF.

    Starts at the first octal digit (after ``\``) and returns
    ``(decoded_character, next_index)``, where ``next_index`` points just past
    the 3 octal digits.

    Example:
        Decoding ``r"a\101b"`` from ``escape_start_index=2`` returns
        ``("A", 5)``.
    """
    end_index = escape_start_index + 3
    octal_digits = value[escape_start_index:end_index]
    if len(octal_digits) < 3 or not all(
        digit in _OCTAL_DIGITS for digit in octal_digits
    ):
        raise ValueError(
            f"Invalid octal escape sequence in identifier: \\{octal_digits}"
        )
    octal_value = int(octal_digits, 8)
    if octal_value > 0xFF:
        raise ValueError(
            f"Invalid octal escape sequence in identifier: \\{octal_digits}"
        )
    return chr(octal_value), end_index


def _decode_hex_escape(
    value: str, escape_start_index: int, digit_count: int
) -> tuple[str, int]:
    r"""Decode a GoogleSQL hex or Unicode escape (\xHH, \uHHHH, \UHHHHHHHH).

    Starts at the escape prefix character (``x``, ``X``, ``u``, or ``U``) and
    returns ``(decoded_character, next_index)``, where ``next_index`` points
    just past the hex digits.

    Example:
        Decoding ``r"\u0060z"`` with ``escape_start_index=1, digit_count=4``
        returns ``("`", 6)``.
    """
    escape_character = value[escape_start_index]
    digits_start_index = escape_start_index + 1
    end_index = digits_start_index + digit_count
    hex_digits = value[digits_start_index:end_index]
    if len(hex_digits) < digit_count or not all(
        digit in _HEX_DIGITS for digit in hex_digits
    ):
        raise ValueError(
            f"Invalid \\{escape_character} escape sequence in identifier: "
            f"\\{escape_character}{hex_digits}"
        )
    codepoint = int(hex_digits, 16)
    # UTF-16 surrogates (U+D800-U+DFFF) and values above U+10FFFF are invalid
    # Unicode scalar values in GoogleSQL \u/\U escapes.
    if escape_character in ("u", "U") and (
        0xD800 <= codepoint <= 0xDFFF or codepoint > 0x10FFFF
    ):
        raise ValueError(f"Invalid Unicode codepoint in identifier: U+{codepoint:04X}")
    return chr(codepoint), end_index


def _decode_googlesql_escape(value: str, backslash_index: int) -> tuple[str, int]:
    r"""Decode one GoogleSQL backslash escape sequence at ``backslash_index``.

    Returns ``(decoded_character, next_index)``, where ``next_index`` is the
    first index after the escape sequence.

    Example:
        Decoding ``r"a\nb"`` from ``backslash_index=1`` returns ``("\n", 3)``.
    """
    escape_start_index = backslash_index + 1
    if escape_start_index >= len(value):
        raise ValueError(f"Unterminated escape sequence in identifier: {value!r}")

    escape_character = value[escape_start_index]

    # 1. Single-character escape (e.g. \n, \\, \`, \").
    single_character = _GOOGLESQL_SINGLE_CHAR_UNESCAPE_TABLE.get(escape_character)
    if single_character is not None:
        return single_character, escape_start_index + 1

    # 2. Fixed 3-digit octal escape (\ooo, restricted to single-byte 0x00-0xFF).
    if escape_character in _OCTAL_DIGITS:
        return _decode_octal_escape(value, escape_start_index)

    # 3. Fixed-width hexadecimal or Unicode escape (\xHH, \uHHHH, \UHHHHHHHH).
    digit_count = _HEX_ESCAPE_DIGIT_COUNTS.get(escape_character)
    if digit_count is not None:
        return _decode_hex_escape(value, escape_start_index, digit_count)

    raise ValueError(f"Invalid escape sequence in identifier: \\{escape_character}")


def _escape_json_path_key(key: Any) -> str:
    r"""Escape a JSON member key for use inside double-quoted GoogleSQL JSONPath.

    GoogleSQL double-quoted JSONPath keys (``."..."``) unescape ``\"`` to
    ``"``, while keeping backslashes before any other character literal. As a
    result, any run of backslashes immediately before a ``"`` or at the end of
    the key (directly preceding the closing ``"``) must be doubled so it does
    not escape the quote delimiter, while backslashes before other characters
    are kept as-is.
    """
    raw_key = str(key)
    if "\\" not in raw_key:
        return raw_key.replace('"', '\\"')
    if '"' not in raw_key and not raw_key.endswith("\\"):
        return raw_key
    # Splitting on `"` puts every backslash run that precedes `"` or end-of-string
    # at the end of a part, avoiding regex lookahead backtracking.
    parts = raw_key.split('"')
    for index, part in enumerate(parts):
        if part.endswith("\\"):
            stripped_length = len(part.rstrip("\\"))
            parts[index] = part + part[stripped_length:]
    return '\\"'.join(parts)


def _escape_spanner_string_literal(value, dialect=None):
    """Escape a string value as a double-quoted GoogleSQL string literal."""
    escaped = str(value).translate(_SPANNER_STRING_ESCAPE_TABLE)
    if dialect is not None and dialect.identifier_preparer._double_percents:
        escaped = escaped.replace("%", "%%")
    return f'"{escaped}"'


# Characters that cannot safely use SQLAlchemy's default single-quoted literal
# processor ('...'). In GoogleSQL, backslashes act as escape characters inside
# single-quoted strings—for example, "\' OR 1=1 --" would escape the closing
# quote—and multiline or quoted values need raw triple quotes or explicit
# double-quoted escaping.
_STRING_CHARS_REQUIRING_SPANNER_QUOTING = ("\\", "'", '"', "\n", "\t", "\r")


def _has_control_characters_disallowed_in_raw_string(value: str) -> bool:
    r'''Return True if value has ASCII control chars unsafe in r"""...""".

    Unlike standard double-quoted GoogleSQL strings (which reject all raw
    ASCII control characters ``0x00``–``0x1F`` and ``0x7F``), raw triple-quoted
    strings (``r"""..."""``) preserve literal newlines (``\n``, ``0x0A``) and
    tabs (``\t``, ``0x09``). All other control characters—such as NUL
    (``\x00``), carriage return (``\r``, ``0x0D``, which line-ending
    normalization can alter), and DEL (``\x7f``)—must be escaped inside a
    double-quoted literal instead.

    Example:
        ``"a\nb\tc"`` returns ``False``; ``"a\x00b"`` and ``"a\rb"`` return
        ``True``.
    '''
    return any(
        # Check C0 control characters (0x00..0x1F) excluding \n and \t, plus DEL (0x7F).
        (ord(character) < 0x20 and character not in ("\n", "\t"))
        or ord(character) == 0x7F
        for character in value
    )


def _render_special_spanner_string_literal(value: str, dialect: Any) -> Optional[str]:
    r'''Render a string with special characters as a safe GoogleSQL literal.

    SQLAlchemy's default string literal processor wraps values in single quotes
    and only escapes ``'`` as ``''``. Because GoogleSQL treats ``\`` as an
    escape prefix inside ``'...'``, values containing backslashes, quotes, or
    control characters must be formatted differently:

    * Prefer a raw triple-quoted string when safe, doubling ``%`` to ``%%`` if
      pyformat parameter escaping is enabled.
    * Fall back to a double-quoted escaped string when ``value`` contains
      disallowed control characters, embeds ``"""``, or ends with ``"`` or
      ``\``.

    Returns ``None`` for plain strings without special characters so the caller
    can delegate to SQLAlchemy's standard single-quoted literal processor.

    Example:
        ``r"\' OR 1=1 --"`` -> ``r"""\' OR 1=1 --"""``;
        ``"has\x00null"`` -> ``"has\u0000null"``;
        ``"plain"`` -> ``None``.
    '''
    has_disallowed_control_characters = (
        _has_control_characters_disallowed_in_raw_string(value)
    )
    needs_special_quoting = has_disallowed_control_characters or any(
        character in value for character in _STRING_CHARS_REQUIRING_SPANNER_QUOTING
    )
    if not needs_special_quoting:
        return None

    # Raw triple-quoted strings cannot safely contain '"""', end with '"' or
    # '\' (which interferes with the closing '"""' delimiter), or preserve ASCII
    # control characters other than '\n' and '\t'.
    if (
        has_disallowed_control_characters
        or '"""' in value
        or value.endswith('"')
        or value.endswith("\\")
    ):
        return _escape_spanner_string_literal(value, dialect)

    if dialect.identifier_preparer._double_percents:
        value = value.replace("%", "%%")
    return f'r"""{value}"""'


def _unwrap_sqlalchemy_type(type_: Any, dialect: Any) -> Any:
    """Unwrap TypeDecorator and Variant wrappers to the core SQLAlchemy type.

    Example:
        A ``TypeDecorator`` wrapping ``LargeBinary`` or
        ``String().with_variant(LargeBinary(), "spanner+spanner")`` unwraps to
        ``SpannerLargeBinary`` (a ``types._Binary`` subclass).
    """
    resolved_type = type_.dialect_impl(dialect)
    while isinstance(resolved_type, TypeDecorator):
        resolved_type = resolved_type.impl_instance.dialect_impl(dialect)
    return resolved_type


def _is_json_path_sequence(value):
    """Return True if value is a sequence of JSON path steps (not str/bytes)."""
    return not isinstance(value, (str, bytes, bytearray)) and isinstance(
        value, collections.abc.Sequence
    )


def _format_json_path_step(elem):
    """Format a single JSONPath member key or integer array index step."""
    if isinstance(elem, int) and not isinstance(elem, bool):
        return "[%s]" % elem
    return '."%s"' % _escape_json_path_key(elem)


class _FormatTypeMixin:
    def _format_value(self, value):
        if _is_json_path_sequence(value):
            return "$%s" % "".join(_format_json_path_step(elem) for elem in value)
        return "$%s" % _format_json_path_step(value)

    def bind_processor(self, dialect):
        super_proc = self.string_bind_processor(dialect)

        def process(value):
            if value is None:
                return None
            formatted = self._format_value(value)
            if super_proc:
                formatted = super_proc(formatted)
            return formatted

        return process

    def literal_processor(self, dialect):
        def process(value):
            if value is None:
                return "NULL"
            formatted = self._format_value(value)
            return _escape_spanner_string_literal(formatted, dialect)

        return process


class SpannerJSONIndexType(_FormatTypeMixin, types.JSON.JSONIndexType):
    """Format a JSON index for Spanner JSON_VALUE path."""


class SpannerJSONPathType(_FormatTypeMixin, types.JSON.JSONPathType):
    """Format a JSON path sequence for Spanner JSON_VALUE path."""


# Precomputed 256-entry lookup table mapping each byte (0x00..0xFF) to its
# safe representation inside a double-quoted GoogleSQL BYTES literal (b"...").
#
# Printable ASCII bytes (0x20 ' ' through 0x7E '~') are emitted literally,
# except for four characters that are hex-escaped as \xHH:
#   - 0x22 ('"') : closing delimiter of b"..." (e.g. b'a"b' -> b"a\x22b");
#                  using \x22 instead of \" also ensures DDL splitters like
#                  sqlparse never mistake an escaped quote for the end of b"..."
#   - 0x5C ('\\'): GoogleSQL escape prefix (e.g. b"a\\b" -> b"a\x5cb")
#   - 0x27 ("'") : escaped defensively so payloads like b"\\' OR 1=1 --"
#                  render as b"\x5c\x27 OR 1=1 --" with no raw quotes
#   - 0x25 ('%') : escaped as \x25 so literals like b"%s" render as b"\x25s"
#                  and cannot be mistaken for pyformat placeholders by
#                  spanner_dbapi
#
# Non-printable control bytes (0x00..0x1F, 0x7F) and non-ASCII bytes
# (0x80..0xFF) are always emitted as \xHH hex escapes rather than raw bytes
# (e.g. b"\n" -> b"\x0a", bytes([0, 255]) -> b"\x00\xff").
_SPANNER_BYTES_ESCAPE_TABLE = tuple(
    chr(byte)
    if (0x20 <= byte <= 0x7E and byte not in (ord('"'), ord("%"), ord("'"), ord("\\")))
    else f"\\x{byte:02x}"
    for byte in range(256)
)


def _escape_spanner_bytes_literal(value: Union[bytes, bytearray, memoryview]) -> str:
    r"""Escape a bytes-like value as a double-quoted GoogleSQL BYTES literal.

    Example:
        ``rb"\' OR 1=1 --"`` becomes ``b"\x5c\x27 OR 1=1 --"`` and
        ``b"\n%s"`` becomes ``b"\x0a\x25s"``.
    """
    if not isinstance(value, (bytes, bytearray, memoryview)):
        raise TypeError(
            f"Expected bytes-like object for binary literal, got {type(value).__name__}"
        )
    if isinstance(value, memoryview):
        # Flatten multi-dimensional or non-byte-typed memoryviews (such as
        # memoryview(b"abcd").cast("I")) into raw byte values before indexing.
        value = value.tobytes()
    escaped = "".join(_SPANNER_BYTES_ESCAPE_TABLE[byte] for byte in value)
    return f'b"{escaped}"'


class _SpannerBytesLiteralMixin:
    """Mixin overriding literal_processor to render GoogleSQL b"..." literals.

    SQLAlchemy's default binary literal processor decodes bytes as UTF-8 and
    wraps them in single quotes, which fails on non-UTF-8 bytes and allows
    backslash-quote SQL injection in GoogleSQL. Attaching this mixin via
    SpannerDialect.colspecs ensures LargeBinary, BINARY, VARBINARY, BLOB
    (a LargeBinary subclass), ARRAY(LargeBinary), TypeDecorator wrappers, and
    Variant types all format BYTES literals consistently.
    """

    def literal_processor(self, dialect: Any) -> Callable[[Any], str]:
        """Return a processor that formats bytes-like values as b"..."."""

        def process(value: Any) -> str:
            if value is None:
                return "NULL"
            return _escape_spanner_bytes_literal(value)

        return process


class SpannerLargeBinary(_SpannerBytesLiteralMixin, types.LargeBinary):
    """GoogleSQL BYTES literal support for SQLAlchemy LargeBinary."""


class SpannerBINARY(_SpannerBytesLiteralMixin, types.BINARY):
    """GoogleSQL BYTES literal support for SQLAlchemy BINARY."""


class SpannerVARBINARY(_SpannerBytesLiteralMixin, types.VARBINARY):
    """GoogleSQL BYTES literal support for SQLAlchemy VARBINARY."""


# PickleType that can be used with Spanner.
# Binary values are automatically encoded/decoded to/from base64.
# Usage:
# class User(Base):
#     __tablename__ = 'users'
#
#     user_id = Column(Integer, primary_key=True)
#     username = Column(String(50), nullable=False)
#     preferences = Column(PickleType(impl=SpannerPickleType))
class SpannerPickleType(TypeDecorator):
    impl = PickleType

    def bind_processor(self, dialect):
        def process(value):
            if value is None:
                return None
            return base64.standard_b64encode(value)

        return process

    def result_processor(self, dialect, coltype):
        def process(value):
            if value is None:
                return None
            return base64.standard_b64decode(value)

        return process


# Spanner-to-SQLAlchemy types map
_type_map = {
    "BOOL": types.Boolean,
    "BYTES": types.LargeBinary,
    "DATE": types.DATE,
    "DATETIME": types.DATETIME,
    "FLOAT32": types.REAL,
    "FLOAT64": types.Float,
    "INT64": types.BIGINT,
    "NUMERIC": types.NUMERIC(precision=38, scale=9),
    "STRING": types.String,
    "TIME": types.TIME,
    "TIMESTAMP": types.TIMESTAMP,
    "ARRAY": types.ARRAY,
    "JSON": types.JSON,
    "TOKENLIST": types.String,
}

if hasattr(types, "UUID"):
    _type_map["UUID"] = types.UUID


_type_map_inv = {
    types.Boolean: "BOOL",
    types.BINARY: "BYTES(MAX)",
    types.LargeBinary: "BYTES(MAX)",
    types.DATE: "DATE",
    types.DATETIME: "DATETIME",
    types.REAL: "FLOAT32",
    types.Float: "FLOAT64",
    types.BIGINT: "INT64",
    types.DECIMAL: "NUMERIC",
    types.String: "STRING",
    types.TIME: "TIME",
    types.TIMESTAMP: "TIMESTAMP",
    types.Integer: "INT64",
    types.NullType: "INT64",
}

if hasattr(types, "UUID"):
    _type_map_inv[types.UUID] = "UUID"

if hasattr(types, "Uuid"):
    _type_map_inv[types.Uuid] = "UUID"

_compound_keywords = {
    selectable.CompoundSelect.UNION: "UNION DISTINCT",
    selectable.CompoundSelect.UNION_ALL: "UNION ALL",
    selectable.CompoundSelect.EXCEPT: "EXCEPT DISTINCT",
    selectable.CompoundSelect.EXCEPT_ALL: "EXCEPT ALL",
    selectable.CompoundSelect.INTERSECT: "INTERSECT DISTINCT",
    selectable.CompoundSelect.INTERSECT_ALL: "INTERSECT ALL",
}

#: Maximum allowable character/byte length for Cloud Spanner STRING(MAX) and
#: BYTES(MAX) DDL data types (2.5 MiB = 2,621,440 bytes).
MAX_SIZE = 2621440
_max_size = MAX_SIZE


def int_from_size(size_str):
    """Convert a string column length to an integer value.

    Args:
        size_str (str): The column length or the 'MAX' keyword.

    Returns:
        int: The column length value.
    """
    return MAX_SIZE if size_str == "MAX" else int(size_str)


def engine_to_connection(function):
    """
    Decorator to initiate a connection to a
    database in case of an engine-related use.
    """

    @functools.wraps(function)
    def wrapper(self, connection, *args, **kwargs):
        """
        Args:
            connection (Union[
                sqlalchemy.engine.base.Connection,
                sqlalchemy.engine.Engine
            ]):
                SQLAlchemy connection or engine object.
        """
        if isinstance(connection, Engine):
            opened_connection = connection.connect()
            try:
                return function(self, opened_connection, *args, **kwargs)
            finally:
                opened_connection.close()

        return function(self, connection, *args, **kwargs)

    return wrapper


class SpannerExecutionContext(DefaultExecutionContext):
    def pre_exec(self):
        """
        Apply execution options to the DB API connection before
        executing the next SQL operation.
        """
        super(SpannerExecutionContext, self).pre_exec()

        read_only = self.execution_options.get("read_only")
        if read_only is not None:
            self._dbapi_connection.connection.read_only = read_only

        staleness = self.execution_options.get("staleness")
        if staleness is not None:
            self._dbapi_connection.connection.staleness = staleness

        priority = self.execution_options.get("request_priority")
        if priority is not None:
            self._dbapi_connection.connection.request_priority = priority

        transaction_tag = self.execution_options.get("transaction_tag")
        if transaction_tag:
            self._dbapi_connection.connection.transaction_tag = transaction_tag

        request_tag = self.execution_options.get("request_tag")
        if request_tag:
            self.cursor.request_tag = request_tag

        timeout = self.execution_options.get("timeout")
        if timeout is not None:
            self.cursor.timeout = timeout

        ignore_transaction_warnings = self.execution_options.get(
            "ignore_transaction_warnings"
        )
        if ignore_transaction_warnings is not None:
            conn = self._dbapi_connection.connection
            if conn is not None and hasattr(conn, "_connection_variables"):
                conn._connection_variables["ignore_transaction_warnings"] = (
                    ignore_transaction_warnings
                )

    def fire_sequence(self, seq, type_):
        """Builds a statement for fetching next value of the sequence."""
        return self._execute_scalar(
            (
                "SELECT GET_NEXT_SEQUENCE_VALUE(SEQUENCE %s)"
                % self.identifier_preparer.format_sequence(seq)
            ),
            type_,
        )


class SpannerIdentifierPreparer(IdentifierPreparer):
    """Identifiers compiler.

    In Cloud Spanner backticks "`" are used for identifier quoting, and
    GoogleSQL backslash escape sequences are used inside backticks.
    """

    reserved_words = RESERVED_WORDS.copy()
    reserved_words.update(spanner_dbapi.parse_utils.SPANNER_RESERVED_KEYWORDS)
    reserved_words_lc = set(map(str.lower, reserved_words))

    def __init__(self, dialect):
        super(SpannerIdentifierPreparer, self).__init__(
            dialect, initial_quote="`", final_quote="`", escape_quote="\\"
        )

    @staticmethod
    def _validate_identifier(value: str) -> str:
        """Ensure value is a str (unwrapping subclasses like quoted_name)."""
        if not isinstance(value, str):
            raise TypeError(f"Identifier must be a string, got {type(value).__name__}")
        return value if type(value) is str else str(value)

    def _escape_identifier(self, value: str) -> str:
        r"""Escape an identifier's contents for use inside backticks.

        Replaces backslashes, backticks, and control characters with GoogleSQL
        escape sequences (and doubles ``%`` when required by paramstyle).

        Example:
            ``r"a`b\c"`` becomes ``r"a\u0060b\\c"``.
        """
        identifier = self._validate_identifier(value)
        escaped = identifier.translate(_SPANNER_IDENTIFIER_ESCAPE_TABLE)
        # Under format/pyformat paramstyle, spanner_dbapi expects literal '%'
        # characters in SQL templates to be doubled as '%%'.
        if self._double_percents:
            escaped = escaped.replace("%", "%%")
        return escaped

    # TODO(https://github.com/googleapis/google-cloud-python/issues/19209): Move
    # the GoogleSQL identifier unescaping and qualified-segment scanning logic
    # (_unescape_identifier, _read_quoted_identifier, _read_unquoted_identifier,
    # and unformat_identifiers) to google.cloud.spanner_dbapi alongside the
    # GoogleSQL escape helpers.
    def _unescape_identifier(self, value: str) -> str:
        r"""Decode GoogleSQL backslash escapes inside a quoted identifier body.

        Example:
            ``r"a\u0060b\\c"`` becomes ``r"a`b\c"``.
        """
        identifier = self._validate_identifier(value)
        if "\\" not in identifier:
            return identifier

        unescaped_parts: list[str] = []
        index = 0
        length = len(identifier)
        while index < length:
            backslash_index = identifier.find("\\", index)
            if backslash_index == -1:
                unescaped_parts.append(identifier[index:])
                break
            if backslash_index > index:
                unescaped_parts.append(identifier[index:backslash_index])
            decoded_character, index = _decode_googlesql_escape(
                identifier, backslash_index
            )
            unescaped_parts.append(decoded_character)
        return "".join(unescaped_parts)

    def _read_quoted_identifier(
        self, qualified_identifiers: str, opening_backtick_index: int
    ) -> tuple[str, int]:
        r"""Read and unescape one backtick-quoted segment in a qualified name.

        Starts at ``opening_backtick_index`` and returns
        ``(unescaped_segment, next_index)``, where ``next_index`` is the
        position of the following ``.`` separator or the end of the string.

        Example:
            Reading from index 0 of ``r"`a\`b`.c"`` returns ``("a`b", 6)``,
            where index 6 is the ``.`` before ``"c"``.
        """
        content_start_index = opening_backtick_index + 1
        current_index = content_start_index
        length = len(qualified_identifiers)
        while current_index < length:
            character = qualified_identifiers[current_index]
            if character == "\\":
                if current_index + 1 >= length:
                    raise ValueError(
                        f"Unterminated escape sequence in identifier: "
                        f"{qualified_identifiers!r}"
                    )
                # Advance past both '\' and the escaped character so \` or \\ does
                # not prematurely terminate the quoted identifier.
                current_index += 2
            elif character == "`":
                unescaped_segment = self._unescape_identifier(
                    qualified_identifiers[content_start_index:current_index]
                )
                end_index = current_index + 1
                # A closing backtick must be followed by '.' or end of string.
                if end_index < length and qualified_identifiers[end_index] != ".":
                    raise ValueError(
                        "Unexpected character after quoted identifier: "
                        f"{qualified_identifiers!r}"
                    )
                return unescaped_segment, end_index
            else:
                current_index += 1
        raise ValueError(f"Unterminated quoted identifier: {qualified_identifiers!r}")

    @staticmethod
    def _read_unquoted_identifier(
        qualified_identifiers: str, start_index: int
    ) -> tuple[str, int]:
        """Read and validate one unquoted segment in a qualified name.

        Starts at ``start_index`` and returns ``(segment, next_index)``, where
        ``next_index`` is the position of the following ``.`` separator or the
        end of the string.

        Example:
            Reading from index 0 of ``"schema.table"`` returns
            ``("schema", 6)``, where index 6 is the ``.`` before ``"table"``.
        """
        dot_index = qualified_identifiers.find(".", start_index)
        end_index = len(qualified_identifiers) if dot_index == -1 else dot_index
        segment = qualified_identifiers[start_index:end_index]
        if not _is_valid_unquoted_identifier(segment):
            raise ValueError(
                f"Invalid unquoted identifier segment: {qualified_identifiers!r}"
            )
        return segment, end_index

    def unformat_identifiers(self, identifiers: str) -> list[str]:
        r"""Split a dot-qualified SQL identifier into unescaped segments.

        Example:
            ``r"`my.schema`.`a\u0060b`.col"`` returns
            ``["my.schema", "a`b", "col"]``.
        """
        qualified_identifiers = self._validate_identifier(identifiers)
        if not qualified_identifiers:
            return []

        segments: list[str] = []
        position = 0
        length = len(qualified_identifiers)
        while position < length:
            if qualified_identifiers[position] == "`":
                segment, position = self._read_quoted_identifier(
                    qualified_identifiers, position
                )
            else:
                segment, position = self._read_unquoted_identifier(
                    qualified_identifiers, position
                )
            segments.append(segment)

            if position < length:
                # Consume the '.' separator and reject a dangling trailing dot.
                position += 1
                if position == length:
                    raise ValueError(
                        f"Trailing dot in qualified identifier: {identifiers!r}"
                    )
        return segments

    def format_collation(
        self, collation_name: str, collation_schema: str | None = None
    ) -> str:
        """Format a collation name, keeping Spanner's '"unicode"' literal unquoted.

        Example:
            ``format_collation('"unicode"')`` returns ``'"unicode"'``.
        """
        validated_name = self._validate_identifier(collation_name)
        if validated_name.lower() == '"unicode"':
            formatted_name = validated_name
        else:
            # Call super() with a single argument because SQLAlchemy < 2.1
            # does not accept a collation_schema parameter.
            formatted_name = super(SpannerIdentifierPreparer, self).format_collation(
                validated_name
            )
        if collation_schema is not None:
            return f"{self.quote_schema(collation_schema)}.{formatted_name}"
        return formatted_name

    def _requires_quotes(self, value: str) -> bool:
        """Return True if value needs backtick quoting as a SQL identifier.

        Quotes empty names, reserved keywords, identifiers containing invalid
        unquoted characters, and mixed/upper-case names.

        Example:
            ``"users"`` returns ``False``; ``"Users"``, ``"select"``, and
            ``"a`b"`` return ``True``.
        """
        identifier = self._validate_identifier(value)
        if not identifier:
            return True
        lowercase_identifier = identifier.lower()

        # Quote reserved keywords, identifiers with non-GoogleSQL characters, and
        # mixed/upper-case names (matching SQLAlchemy's case-preserving convention).
        return (
            lowercase_identifier in self.reserved_words_lc
            or not _is_valid_unquoted_identifier(identifier)
            or (lowercase_identifier != identifier)
        )

    def _requires_quotes_illegal_chars(self, value: str) -> bool:
        """Return True if value cannot be written unquoted (ignoring case/keywords).

        Used by SQLAlchemy when quoting function names (``sa.func``) so only
        syntax-breaking names are wrapped in backticks.

        Example:
            ``"MyCustomFn"`` returns ``False``; ``"1fn"`` and ``"fn`name"`` return
            ``True``.
        """
        return not _is_valid_unquoted_identifier(self._validate_identifier(value))


class SpannerSQLCompiler(SQLCompiler):
    """Spanner SQL statements compiler."""

    compound_keywords = _compound_keywords

    def __init__(self, *args, **kwargs):
        self.tablealiases = {}
        super().__init__(*args, **kwargs)

    def _ensure_where_clause(self, statement):
        where_criteria = getattr(statement, "_where_criteria", None)
        where_clause = getattr(statement, "whereclause", None)
        has_where = bool(where_criteria) or (where_clause is not None)
        if not has_where:
            return statement.where(expression.literal_column("1=1"))
        return statement

    def visit_delete(self, delete_stmt, **kw):
        """Compile a DELETE statement.

        Cloud Spanner requires a WHERE clause for all DELETE statements.
        For SQLAlchemy Core/ORM AST delete statements (e.g. sa.delete(table)),
        automatically inject 'WHERE 1=1' if no WHERE criteria were supplied.
        """
        delete_stmt = self._ensure_where_clause(delete_stmt)
        return super().visit_delete(delete_stmt, **kw)

    def visit_update(self, update_stmt, **kw):
        """Compile an UPDATE statement.

        Cloud Spanner requires a WHERE clause for all UPDATE statements.
        For SQLAlchemy Core/ORM AST update statements (e.g. sa.update(table)),
        automatically inject 'WHERE 1=1' if no WHERE criteria were supplied.
        """
        update_stmt = self._ensure_where_clause(update_stmt)
        return super().visit_update(update_stmt, **kw)

    def get_from_hint_text(self, _, text):
        """Return a hint text.

        Overriden to avoid adding square brackets to the hint text.

        Args:
            text (str): The hint text.
        """
        return text

    def visit_now_func(self, func, **kwargs):
        return "current_timestamp"

    def visit_empty_set_expr(self, type_, **kw):
        """Return an empty set expression of the given type.

        Args:
            type_ (sqlalchemy.sql.sqltypes.SchemaType):
                A SQLAlchemy data type.

        Returns:
            str: A query to select an empty set of the given type.
        """
        return "SELECT CAST(1 AS {}) FROM (SELECT 1) WHERE 1 != 1".format(
            _type_map_inv[type(type_[0])]
        )

    def visit_like_op_binary(self, binary, operator, **kw):
        """Build a LIKE clause."""
        if binary.modifiers.get("escape", None):
            raise NotImplementedError("ESCAPE keyword is not supported by Spanner")

        # TODO: use ternary here, not "and"/ "or"
        return "%s LIKE %s" % (
            binary.left._compiler_dispatch(self, **kw),
            binary.right._compiler_dispatch(self, **kw),
        )

    def _json_value_binary(self, binary, eager_grouping=False, **kw):
        """Build a parameterized or safely escaped JSON_VALUE() function call."""
        left_text = self.process(binary.left, eager_grouping=eager_grouping, **kw)
        right = binary.right

        if isinstance(right, elements.BindParameter):
            if not isinstance(
                right.type, (types.JSON.JSONIndexType, types.JSON.JSONPathType)
            ):
                right = right._clone(maintain_key=True)
                right.type = (
                    SpannerJSONPathType()
                    if getattr(binary, "operator", None) is json_path_getitem_op
                    else SpannerJSONIndexType()
                )
            right_text = self.process(right, eager_grouping=eager_grouping, **kw)
        elif isinstance(right, elements.ClauseElement):
            right_text = self.process(right, eager_grouping=eager_grouping, **kw)
        else:
            raw_value = getattr(right, "value", right)
            right_text = SpannerJSONIndexType().literal_processor(self.dialect)(
                raw_value
            )

        return "JSON_VALUE(%s, %s)" % (left_text, right_text)

    def visit_json_getitem_op_binary(self, binary, operator, **kw):
        """Build a JSON_VALUE() function call for single-key JSON indexing."""
        return self._json_value_binary(binary, **kw)

    def visit_json_path_getitem_op_binary(self, binary, operator, **kw):
        """Build a JSON_VALUE() function call."""
        return self._json_value_binary(binary, **kw)

    def render_literal_value(self, value, type_):
        """Render the value of a bind parameter as a GoogleSQL literal.

        This is used when SQLAlchemy embeds literal values directly into SQL
        (for example with ``literal_binds=True``, ``literal_execute=True``,
        column ``DEFAULT`` clauses, or ``Computed`` columns).
        """
        if value is None and not type_.should_evaluate_none:
            # issue #10535 - handle NULL in the compiler without placing
            # this onto each type, except for "evaluate None" types
            # (e.g. JSON)
            return self.process(elements.Null._instance())

        # Resolve TypeDecorator and Variant wrappers to the underlying Spanner
        # type so we know whether a Python str belongs to a string column or
        # will be converted by a wrapper (for example, a TypeDecorator over
        # LargeBinary that accepts str inputs and encodes them in bind_param).
        underlying_type = _unwrap_sqlalchemy_type(type_, self.dialect)

        # Only apply GoogleSQL string-literal escaping to genuine string types.
        # Binary and JSON path types have dedicated literal processors (such as
        # b"..." or JSONPath formatting) and must pass through below.
        if isinstance(value, str) and not isinstance(
            underlying_type,
            (types._Binary, types.JSON.JSONIndexType, types.JSON.JSONPathType),
        ):
            rendered_string = _render_special_spanner_string_literal(
                value, self.dialect
            )
            if rendered_string is not None:
                return rendered_string

        processor = type_._cached_literal_processor(self.dialect)
        if processor:
            return processor(value)
        raise NotImplementedError("Don't know how to literal-quote value %r" % value)

    def limit_clause(self, select, **kw):
        """Build LIMIT-OFFSET clause.

        Spanner doesn't support using OFFSET without a LIMIT
        clause. It also doesn't support negative LIMITs, while
        SQLAlchemy support both.

        The method builds LIMIT-OFFSET clauses as usual, with
        only difference: when OFFSET is used without an explicit
        LIMIT, the dialect compiles a statement with a LIMIT
        set to the biggest integer value.

        Args:
            (sqlalchemy.sql.selectable.Select): Select clause object.

        Returns:
            str: LIMIT-OFFSET clause.
        """
        text = ""
        if select._limit_clause is not None:
            text += "\n LIMIT " + self.process(select._limit_clause, **kw)
        if select._offset_clause is not None:
            if select._limit_clause is None:
                text += f"\n LIMIT {9223372036854775807 - select._offset}"
            text += " OFFSET " + self.process(select._offset_clause, **kw)
        return text

    def returning_clause(self, stmt, returning_cols, **kw):
        # Set the spanner_is_returning flag which is passed to visit_column.
        columns = [
            self._label_select_column(
                None, c, True, False, {"spanner_is_returning": True}
            )
            for c in expression._select_iterables(
                filter(
                    lambda col: (
                        not (getattr(col, "dialect_options", None) or {})
                        .get("spanner", {})
                        .get("exclude_from_returning", False)
                    ),
                    returning_cols,
                )
            )
        ]

        return "THEN RETURN " + ", ".join(columns)

    def visit_sequence(self, seq, **kw):
        """Builds a statement for fetching next value of the sequence."""
        return " GET_NEXT_SEQUENCE_VALUE(SEQUENCE %s)" % self.preparer.format_sequence(
            seq
        )

    def visit_table(self, table, spanner_aliased=False, iscrud=False, **kwargs):
        """Produces the table name.

        Schema names are not allowed in Spanner SELECT statements. We
        need to avoid generating SQL like

        SELECT schema.tbl.id
        FROM schema.tbl

        To do so, we alias the table in order to produce SQL like:

        SELECT tbl_1.id, tbl_1.col
        FROM schema.tbl AS tbl_1

        And do similar for UPDATE and DELETE statements.

        This closely mirrors the mssql dialect which also avoids
        schema-qualified columns in SELECTs, although the behaviour is
        currently behind a deprecated 'legacy_schema_aliasing' flag.
        """
        if spanner_aliased is table or self.isinsert:
            return super().visit_table(table, **kwargs)

        # Add an alias for schema-qualified tables.
        # Tables in the default schema are not aliased and follow the
        # standard SQLAlchemy code path.
        alias = self._schema_aliased_table(table)
        if alias is not None:
            return self.process(alias, spanner_aliased=table, **kwargs)
        else:
            return super().visit_table(table, **kwargs)

    def visit_alias(self, alias, **kw):
        """Produces alias statements."""
        # translate for schema-qualified table aliases
        kw["spanner_aliased"] = alias.element
        return super().visit_alias(alias, **kw)

    def visit_column(
        self, column, add_to_result_map=None, spanner_is_returning=False, **kw
    ):
        """Produces column expressions.

        In tandem with visit_table, replaces schema-qualified column
        names with column names qualified against an alias.
        """
        if column.table is not None and not self.isinsert or self.is_subquery():
            # translate for schema-qualified table aliases
            t = self._schema_aliased_table(column.table)
            if t is not None:
                converted = elements._corresponding_column_or_error(t, column)
                if add_to_result_map is not None:
                    add_to_result_map(
                        column.name,
                        column.name,
                        (column, column.name, column.key),
                        column.type,
                    )

                return super().visit_column(converted, **kw)
        if spanner_is_returning:
            # Set include_table=False because although table names are
            # allowed in RETURNING clauses, schema names are not.  We
            # can't use the same aliasing trick above that we use with
            # other statements, because INSERT statements don't result
            # in visit_table calls and INSERT table names can't be
            # aliased.  Statements like:
            #
            # INSERT INTO table (id, name)
            # SELECT id, name FROM another_table
            # THEN RETURN another_table.id
            #
            # aren't legal, so the columns remain unambiguous when not
            # qualified by table name.
            kw["include_table"] = False

        return super().visit_column(column, add_to_result_map=add_to_result_map, **kw)

    def _schema_aliased_table(self, table):
        """Creates an alias for the table if it is schema-qualified.

        If the table is schema-qualified, returns an alias for the
        table and caches the alias for future references to the
        table. If the table is not schema-qualified, returns None.
        """
        if getattr(table, "schema", None) is not None:
            if table not in self.tablealiases:
                self.tablealiases[table] = table.alias()
            return self.tablealiases[table]
        else:
            return None


class SpannerDDLCompiler(DDLCompiler):
    """Spanner DDL statements compiler."""

    def get_column_specification(self, column, **kwargs):
        """Build new column specifications.

        Overridden to move the NOT NULL statement to front
        of a computed column expression definitions.
        """
        colspec = (
            self.preparer.format_column(column)
            + " "
            + self.dialect.type_compiler.process(column.type, type_expression=column)
        )
        if not column.nullable:
            colspec += " NOT NULL"

        has_identity = (
            hasattr(column, "identity")
            and column.identity is not None
            and self.dialect.supports_identity_columns
        )
        default = self.get_column_default_string(column)

        if (
            column.primary_key
            and column is column.table._autoincrement_column
            and not has_identity
            and default is None
        ):
            if (
                hasattr(self.dialect, "use_auto_increment")
                and self.dialect.use_auto_increment
            ):
                colspec += " AUTO_INCREMENT"
            else:
                sequence_kind = getattr(
                    self.dialect, "default_sequence_kind", "BIT_REVERSED_POSITIVE"
                )
                colspec += " GENERATED BY DEFAULT AS IDENTITY (%s)" % sequence_kind
        elif has_identity:
            colspec += " " + self.process(column.identity)
        elif default is not None:
            colspec += f" DEFAULT {default}"
        elif hasattr(column, "computed") and column.computed is not None:
            colspec += " " + self.process(column.computed)

        if column.dialect_options.get("spanner", {}).get(
            "allow_commit_timestamp", False
        ):
            colspec += " OPTIONS (allow_commit_timestamp=true)"

        return colspec

    def get_column_default_string(self, column):
        default = super().get_column_default_string(column)
        if default is not None:
            return f"({default})"

        return default

    def visit_computed_column(self, generated, **kw):
        """Computed column operator."""
        text = "AS (%s) STORED" % self.sql_compiler.process(
            generated.sqltext, include_table=False, literal_binds=True
        )
        return text

    def visit_drop_table(self, drop_table, **kw):
        """
        Cloud Spanner doesn't drop tables which have indexes
        or foreign key constraints. This method builds several DDL
        statements separated by semicolons to drop the indexes and
        foreign keys constraints of the table before the DROP TABLE
        statement.

        Args:
            (sqlalchemy.schema.DropTable): DROP TABLE statement object.

        Returns:
            str:
                DDL statements separated by semicolons, which will
                sequentially drop indexes, foreign keys constraints
                and then the table itself.
        """
        constrs = ""
        for cons in drop_table.element.constraints:
            if isinstance(cons, ForeignKeyConstraint) and cons.name:
                effective_schema = self.preparer.schema_for_object(drop_table.element)
                if effective_schema:
                    table = (
                        f"{self.preparer.quote_schema(effective_schema)}"
                        "."
                        f"{self.preparer.quote(drop_table.element.name)}"
                    )
                else:
                    table = self.preparer.quote(drop_table.element.name)
                constrs += "ALTER TABLE {table} DROP CONSTRAINT {constr};".format(
                    table=table,
                    constr=self.preparer.quote(cons.name),
                )

        indexes = ""
        for index in drop_table.element.indexes:
            indexes += "DROP INDEX {};".format(self.preparer.quote(index.name))

        return indexes + constrs + super().visit_drop_table(drop_table)

    def visit_primary_key_constraint(self, constraint, **kw):
        """Build primary key definition.

        Primary key in Spanner is defined outside of a table columns definition, see:
        https://cloud.google.com/spanner/docs/getting-started/python#create_a_database

        The method returns None to omit primary key in a table columns definition.
        """
        return None

    def visit_unique_constraint(self, constraint, **kw):
        """Unique constraints in Spanner are defined with indexes:
        https://cloud.google.com/spanner/docs/secondary-indexes#unique-indexes

        The method throws an exception to notify user that in
        Spanner unique constraints are done with unique indexes.
        """
        raise spanner_dbapi.exceptions.ProgrammingError(
            "Spanner doesn't support direct UNIQUE constraints creation. "
            "Create UNIQUE indexes instead."
        )

    def visit_foreign_key_constraint(self, constraint, **kw):
        text = super().visit_foreign_key_constraint(constraint, **kw)
        if constraint.dialect_options.get("spanner", {}).get("not_enforced", False):
            text += " NOT ENFORCED"
        return text

    def post_create_table(self, table: sqlalchemy.Table) -> str:
        """Build statements to be executed after CREATE TABLE.

        Includes "primary key" and "interleaved table" statements generation.

        Args:
            table (sqlalchemy.schema.Table): Table to create.

        Returns:
            str: primary key difinition to add to the table CREATE request.
        """
        primary_key_columns = [
            self.preparer.quote(column.name) for column in table.primary_key.columns
        ]
        post_cmds = f" PRIMARY KEY ({', '.join(primary_key_columns)})"

        if "TEMPORARY" in table._prefixes:
            raise NotImplementedError("Temporary tables are not supported.")

        interleave_in = table.kwargs.get("spanner_interleave_in")
        if interleave_in is None:
            parent_table = None
        elif isinstance(interleave_in, sqlalchemy.Table):
            parent_table = self.preparer.format_table(interleave_in)
        elif isinstance(interleave_in, str):
            parent_table = self.preparer.quote(interleave_in) if interleave_in else None
        else:
            raise TypeError(
                "spanner_interleave_in must be a string or Table, "
                f"got {type(interleave_in).__name__}"
            )

        if parent_table is not None:
            post_cmds += f",\nINTERLEAVE IN PARENT {parent_table}"

            if table.kwargs.get("spanner_interleave_on_delete_cascade"):
                post_cmds += " ON DELETE CASCADE"

        return post_cmds

    def visit_create_index(
        self, create, include_schema=True, include_table_schema=True, **kw
    ):
        text = super().visit_create_index(
            create, include_schema, include_table_schema, **kw
        )
        index = create.element
        if "spanner" in index.dialect_options:
            options = index.dialect_options["spanner"]
            if "storing" in options:
                storing = options["storing"]
                storing_columns = [
                    index.table.c[col] if isinstance(col, str) else col
                    for col in storing
                ]
                text += " STORING (%s)" % ", ".join(
                    [self.preparer.quote(c.name) for c in storing_columns]
                )

            interleave_in = options.get("interleave_in")
            if interleave_in is not None:
                text += f", INTERLEAVE IN {self.preparer.quote(interleave_in)}"

            if options.get("null_filtered", False):
                text = re.sub(
                    r"(^\s*CREATE\s+(?:UNIQUE\s+)?)INDEX",
                    r"\1NULL_FILTERED INDEX",
                    text,
                    flags=re.IGNORECASE,
                )

        return text

    def get_identity_options(self, identity_options):
        text = ["bit_reversed_positive"]
        if identity_options.start is not None:
            text.append("start counter with %d" % identity_options.start)
        return " ".join(text)

    def get_sequence_options(self, identity_options):
        text = ["sequence_kind = 'bit_reversed_positive'"]
        if identity_options.start is not None:
            text.append("start_with_counter = %d" % identity_options.start)
        return ", ".join(text)

    def visit_create_sequence(self, create, prefix=None, **kw):
        """Builds a ``CREATE SEQUENCE`` statement for the sequence."""
        text = "CREATE SEQUENCE %s" % self.preparer.format_sequence(create.element)
        options = self.get_sequence_options(create.element)
        if options:
            text += " OPTIONS (" + options + ")"
        return text

    def visit_drop_sequence(self, drop, **kw):
        """Builds a ``DROP SEQUENCE`` statement for the sequence."""
        return "DROP SEQUENCE %s" % self.preparer.format_sequence(drop.element)


class SpannerTypeCompiler(GenericTypeCompiler):
    """Spanner types compiler.

    Maps SQLAlchemy types to Spanner data types.
    """

    def visit_uuid(self, type_, **kw):
        if not type_.native_uuid or not self.dialect.supports_native_uuid:
            return self.visit_CHAR(types.CHAR(36), **kw)
        else:
            return self.visit_UUID(type_, **kw)

    def visit_INTEGER(self, type_, **kw):
        return "INT64"

    def visit_DOUBLE(self, type_, **kw):
        return "FLOAT64"

    def visit_FLOAT(self, type_, **kw):
        # Note: This was added before Spanner supported FLOAT32.
        # Changing this now to generate a FLOAT32 would be a breaking change.
        # Users therefore have to use REAL to generate a FLOAT32 column.
        return "FLOAT64"

    def visit_REAL(self, type_, **kw):
        return "FLOAT32"

    def visit_TEXT(self, type_, **kw):
        return "STRING({})".format(type_.length or "MAX")

    def visit_ARRAY(self, type_, **kw):
        return "ARRAY<{}>".format(self.process(type_.item_type, **kw))

    def visit_BINARY(self, type_, **kw):  # pragma: no cover
        """
        The BINARY type is superseded by large_binary in
        newer versions of SQLAlchemy (>1.4).
        """
        return "BYTES({})".format(type_.length or "MAX")

    def visit_large_binary(self, type_, **kw):  # pragma: no cover
        return "BYTES({})".format(type_.length or "MAX")

    def visit_DECIMAL(self, type_, **kw):
        return "NUMERIC"

    def visit_VARCHAR(self, type_, **kw):
        return "STRING({})".format(type_.length or "MAX")

    def visit_CHAR(self, type_, **kw):
        return "STRING({})".format(type_.length or "MAX")

    def visit_BOOLEAN(self, type_, **kw):
        return "BOOL"

    def visit_DATETIME(self, type_, **kw):
        return "TIMESTAMP"

    def visit_NUMERIC(self, type_, **kw):
        return "NUMERIC"

    def visit_BIGINT(self, type_, **kw):
        return "INT64"

    def visit_JSON(self, type_, **kw):
        return "JSON"


class SpannerDialect(DefaultDialect):
    """Cloud Spanner dialect.

    Represents an API layer to control Cloud Spanner database with SQLAlchemy API.
    """

    name = "spanner+spanner"
    driver = "spanner"
    positional = False
    paramstyle = "format"
    encoding = "utf-8"
    max_identifier_length = 256
    max_size = MAX_SIZE
    _default_isolation_level = "SERIALIZABLE"

    execute_sequence_format = list

    supports_alter = True
    supports_sane_rowcount = False
    supports_sane_multi_rowcount = False
    supports_default_values = False
    supports_sequences = True
    sequences_optional = False
    supports_identity_columns = True
    supports_native_boolean = True
    supports_native_decimal = True
    supports_native_uuid = False
    supports_statement_cache = True
    # Spanner uses protos for enums. Creating a column like
    # Column("an_enum", Enum("A", "B", "C")) will result in a String
    # column. Setting supports_native_enum to False allows SQLAlchemy
    # to generate check constraints to enforce the enum values if the
    # create_constraint=True flag is passed to the Enum constructor.
    supports_native_enum = False

    postfetch_lastrowid = False
    insert_returning = True
    update_returning = True
    delete_returning = True
    supports_multivalues_insert = True
    use_insertmanyvalues = True

    ddl_compiler = SpannerDDLCompiler
    preparer = SpannerIdentifierPreparer
    statement_compiler = SpannerSQLCompiler
    type_compiler = SpannerTypeCompiler
    execution_ctx_cls = SpannerExecutionContext
    _json_serializer = JsonObject
    _json_deserializer = JsonObject
    colspecs = {
        types.JSON.JSONIndexType: SpannerJSONIndexType,
        types.JSON.JSONPathType: SpannerJSONPathType,
        # Override binary types (and subclasses such as BLOB via LargeBinary)
        # so SQL literal rendering produces GoogleSQL b"..." literals instead
        # of SQLAlchemy's single-quoted UTF-8 fallback.
        types.LargeBinary: SpannerLargeBinary,
        types.BINARY: SpannerBINARY,
        types.VARBINARY: SpannerVARBINARY,
    }

    @classmethod
    def dbapi(cls):
        """A pointer to the Cloud Spanner DB API package.

        Used to initiate connections to the Cloud Spanner databases.
        """
        return spanner_dbapi

    @classmethod
    def import_dbapi(cls):
        """A pointer to the Cloud Spanner DB API package.

        Used to initiate connections to the Cloud Spanner databases.
        """
        return spanner_dbapi

    @property
    def default_isolation_level(self):
        """Default isolation level name.

        Returns:
            str: default isolation level.
        """
        return self._default_isolation_level

    @default_isolation_level.setter
    def default_isolation_level(self, value):
        self._default_isolation_level = value

    def _check_unicode_returns(self, connection, additional_tests=None):
        """Ensure requests are returning Unicode responses."""
        return True

    def _get_default_schema_name(self, _):
        """Get default Cloud Spanner schema name.

        Returns:
            str: Schema name.
        """
        return ""

    def _get_table_type_query(self, kind, append_query):
        """
        Generates WHERE condition for Kind of Object.
        Spanner supports Table and View.
        """
        if not USING_SQLACLCHEMY_20:
            return ""

        kind = ObjectKind.TABLE if kind is None else kind
        if kind == ObjectKind.MATERIALIZED_VIEW:
            raise NotImplementedError("Spanner does not support MATERIALIZED VIEWS")
        switch_case = {
            ObjectKind.ANY: ["BASE TABLE", "VIEW"],
            ObjectKind.TABLE: ["BASE TABLE"],
            ObjectKind.VIEW: ["VIEW"],
            ObjectKind.ANY_VIEW: ["VIEW"],
        }

        table_type_query = ""
        for table_type in switch_case[kind]:
            query = f"t.table_type = '{table_type}'"
            if table_type_query != "":
                table_type_query = table_type_query + " OR " + query
            else:
                table_type_query = query

        table_type_query = "(" + table_type_query + ") "
        if append_query:
            table_type_query = table_type_query + " AND "
        return table_type_query

    @staticmethod
    def _normalize_name_param(name: Optional[str]) -> Optional[str]:
        """Convert SQLAlchemy ``str`` subclasses (e.g. ``quoted_name``) to ``str``.

        Unwrapping ``str`` subclasses avoids custom string proxy objects in
        Spanner bind parameters while preserving ``None`` (bound as ``NULL``).

        Example:
            ``_normalize_name_param(quoted_name("users", True))`` -> ``"users"``
            ``_normalize_name_param(None)`` -> ``None``
        """
        return str(name) if isinstance(name, str) else name

    @classmethod
    def _normalize_schema_param(cls, schema: Optional[str]) -> str:
        """Normalize an optional schema name to Spanner's string representation.

        Cloud Spanner's ``INFORMATION_SCHEMA`` stores the default schema as ``""``
        rather than ``NULL``, so both ``None`` and ``""`` map to ``""``.

        Example:
            ``_normalize_schema_param(None)`` -> ``""``
            ``_normalize_schema_param("my_schema")`` -> ``"my_schema"``
        """
        if not schema:
            return ""
        normalized = cls._normalize_name_param(schema)
        return "" if normalized is None else normalized

    def _get_table_filter_query(
        self,
        filter_names: Optional[Iterable[str]],
        info_schema_table: str,
        append_query: bool = False,
    ) -> str:
        """Generate a parameterized ``IN UNNEST`` predicate for ``filter_names``.

        Example:
            ``_get_table_filter_query(["users"], "col", append_query=True)`` ->
            ``"(col.table_name IN UNNEST(@table_names))  AND "``
            ``_get_table_filter_query(None, "col", append_query=True)`` -> ``""``
        """
        table_filter_query = ""
        if filter_names is not None:
            table_filter_query = (
                f"({info_schema_table}.table_name IN UNNEST(@table_names)) "
            )
            if append_query:
                table_filter_query = table_filter_query + " AND "

        return table_filter_query

    def _prepare_multi_reflection_filters(
        self,
        schema: Optional[str],
        filter_names: Optional[Iterable[str]],
        info_schema_table: str,
        kind: Optional["ObjectKind"],
    ) -> Optional[Tuple[str, str, Dict[str, Any], Dict[str, Any]]]:
        """Build parameterized WHERE clauses and bind parameters for ``get_multi_*``.

        Returns ``None`` when ``filter_names`` is an empty non-``None``
        collection so callers can return ``{}`` without issuing a query.

        Example:
            ``_prepare_multi_reflection_filters("s", ["users"], "col", None)``
            returns ``(table_filter_query, table_type_query, params, param_types)``
            where ``params={"table_schema": "s", "table_names": ["users"]}``.
        """
        table_type_query = self._get_table_type_query(kind, True)
        params: Dict[str, Any] = {"table_schema": self._normalize_schema_param(schema)}
        query_param_types: Dict[str, Any] = {"table_schema": param_types.STRING}

        if filter_names is not None:
            filter_name_list = [
                self._normalize_name_param(name) for name in filter_names
            ]
            if not filter_name_list:
                return None
            params["table_names"] = filter_name_list
            query_param_types["table_names"] = param_types.Array(param_types.STRING)

        table_filter_query = self._get_table_filter_query(
            filter_names, info_schema_table, True
        )
        return table_filter_query, table_type_query, params, query_param_types

    def _query_schema_object_names(
        self, connection: Any, sql: str, schema: Optional[str]
    ) -> List[str]:
        """Run a single-column ``information_schema`` query filtered by schema.

        Example:
            Used by ``get_table_names``, ``get_view_names``, and
            ``get_sequence_names`` to return matching names such as
            ``["singers", "albums"]``.
        """
        params = {"table_schema": self._normalize_schema_param(schema)}
        query_param_types = {"table_schema": param_types.STRING}
        with connection.connection.database.snapshot() as snapshot:
            rows = list(
                snapshot.execute_sql(sql, params=params, param_types=query_param_types)
            )
        return [row[0] for row in rows]

    def _record_exists_for_schema(
        self,
        connection: Any,
        sql: str,
        schema: Optional[str],
        name_param: str,
        name_value: Optional[str],
    ) -> bool:
        """Run a parameterized existence check and drain the result stream.

        Materializes the ``LIMIT 1`` result via ``list(...)`` rather than
        returning inside a loop so the underlying gRPC stream reaches EOF.

        Example:
            Used by ``has_table`` (``name_param="table_name"``) and
            ``has_sequence`` (``name_param="sequence_name"``).
        """
        params = {
            "table_schema": self._normalize_schema_param(schema),
            name_param: self._normalize_name_param(name_value),
        }
        query_param_types = {
            "table_schema": param_types.STRING,
            name_param: param_types.STRING,
        }
        with connection.connection.database.snapshot() as snapshot:
            rows = list(
                snapshot.execute_sql(sql, params=params, param_types=query_param_types)
            )
        return bool(rows)

    def create_connect_args(self, url):
        """Parse connection args from the given URL.

        The method prepares args suitable to send to the DB API `connect()` function.

        The given URL follows the style:
        `spanner:///projects/{project-id}/instances/{instance-id}/databases/{database-id}`
        or `spanner:///projects/{project-id}/instances/{instance-id}`. For the latter,
        database operations will be not be possible and if required a new engine with
        database-id set will need to be created.
        """
        match = re.match(
            (
                r"^projects/(?P<project>.+?)/instances/"
                "(?P<instance>.+?)(/databases/(?P<database>.+)|$)"
            ),
            url.database,
        )
        dist_version = sqlalchemy_spanner_version.__version__
        options = {"user_agent": f"gl-sqlalchemy-spanner/{dist_version}"}
        connect_opts = url.translate_connect_args()
        if (
            "host" in connect_opts
            and "port" in connect_opts
            and "password" in connect_opts
        ):
            # Create a test client that connects to a local Spanner (mock) server.
            if (
                connect_opts["host"] == "localhost"
                and connect_opts["password"] == "AnonymousCredentials"
            ):
                client = Client(
                    project=match.group("project"),
                    credentials=AnonymousCredentials(),
                    client_options=ClientOptions(
                        api_endpoint=f"{connect_opts['host']}:{connect_opts['port']}",
                    ),
                )
                options["client"] = client
        return (
            [match.group("instance"), match.group("database"), match.group("project")],
            options,
        )

    @engine_to_connection
    def get_view_names(self, connection, schema=None, **kw):
        """
        Gets a list of view names.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            schema (str): Optional. Schema name

        Returns:
            list: List of view names.
        """
        sql = """
            SELECT table_name
            FROM information_schema.views
            WHERE TABLE_SCHEMA = @table_schema
            """
        return self._query_schema_object_names(connection, sql, schema)

    @engine_to_connection
    def get_sequence_names(self, connection, schema=None, **kw):
        """
        Return a list of all sequence names available in the database.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            schema (str): Optional. Schema name

        Returns:
            list: List of sequence names.
        """
        sql = """
            SELECT name
            FROM information_schema.sequences
            WHERE SCHEMA = @table_schema
            """
        return self._query_schema_object_names(connection, sql, schema)

    @engine_to_connection
    def get_view_definition(self, connection, view_name, schema=None, **kw):
        """
        Gets definition of a particular view.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            view_name (str): Name of the view.
            schema (str): Optional. Schema name

        Returns:
            str: Definition of view.
        """
        sql = """
            SELECT view_definition
            FROM information_schema.views
            WHERE TABLE_SCHEMA = @table_schema AND TABLE_NAME = @view_name
            """
        params = {
            "table_schema": self._normalize_schema_param(schema),
            "view_name": self._normalize_name_param(view_name),
        }
        query_param_types = {
            "table_schema": param_types.STRING,
            "view_name": param_types.STRING,
        }

        with connection.connection.database.snapshot() as snap:
            rows = list(
                snap.execute_sql(sql, params=params, param_types=query_param_types)
            )
            if rows == []:
                raise NoSuchTableError(f"{schema if schema else ''}.{view_name}")
            result = rows[0][0]

        return result

    @engine_to_connection
    def get_multi_columns(
        self, connection, schema=None, filter_names=None, scope=None, kind=None, **kw
    ):
        """
        Return information about columns in all objects in the given
        schema.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            schema (str): Optional. Schema name
            filter_names (Sequence[str]): Optional. Optionally return information
                only for the objects listed here.
            scope (sqlalchemy.engine.reflection.ObjectScope): Optional. Specifies
                if columns of default, temporary or any tables
                should be reflected. Spanner does not support temporary.
            kind (sqlalchemy.engine.reflection.ObjectKind): Optional. Specifies the
                type of objects to reflect.

        Returns:
            dictionary: a dictionary where the keys are two-tuple schema,table-name
                and the values are list of dictionaries, each representing the
                definition of a database column.
                The schema is ``None`` if no schema is provided.
        """
        filters = self._prepare_multi_reflection_filters(
            schema, filter_names, "col", kind
        )
        if filters is None:
            return {}
        table_filter_query, table_type_query, params, query_param_types = filters

        sql = """
            SELECT col.table_schema, col.table_name, col.column_name,
                col.spanner_type, col.is_nullable, col.generation_expression,
                col.column_default
            FROM information_schema.columns as col
            JOIN information_schema.tables AS t
                USING (TABLE_CATALOG, TABLE_SCHEMA, TABLE_NAME)
            WHERE
                {table_filter_query}
                {table_type_query}
                col.table_schema = @table_schema AND
                col.table_catalog = ''
            ORDER BY
                col.table_catalog,
                col.table_schema,
                col.table_name,
                col.ordinal_position
        """.format(
            table_filter_query=table_filter_query,
            table_type_query=table_type_query,
        )
        with connection.connection.database.snapshot() as snap:
            columns = list(
                snap.execute_sql(sql, params=params, param_types=query_param_types)
            )
            result_dict = {}

            for col in columns:
                column_info = {
                    "name": col[2],
                    "type": self._designate_type(col[3]),
                    "nullable": col[4] == "YES",
                    "default": col[6] if col[6] is not None else None,
                }

                if col[5] is not None:
                    column_info["computed"] = {
                        "persisted": True,
                        "sqltext": col[5],
                    }
                col[0] = col[0] or None
                table_info = result_dict.get((col[0], col[1]), [])
                table_info.append(column_info)
                result_dict[(col[0], col[1])] = table_info

        return result_dict

    @engine_to_connection
    def get_columns(self, connection, table_name, schema=None, **kw):
        """Get the table columns description.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            table_name (str): Name of the table to introspect.
            schema (str): Optional. Schema name

        Returns:
            list: The table every column dict-like description.
        """
        kind = None if not USING_SQLACLCHEMY_20 else ObjectKind.ANY
        dict = self.get_multi_columns(
            connection, schema=schema, filter_names=[table_name], kind=kind
        )
        schema = schema or None
        return dict.get((schema, table_name), [])

    def _designate_type(self, str_repr):
        """
        Designate an SQLAlchemy data type from a Spanner
        string representation.

        Args:
            str_repr (str): String representation of a type.

        Returns:
            An SQLAlchemy data type.
        """
        if str_repr.startswith("STRING"):
            end = str_repr.index(")")
            size = int_from_size(str_repr[7:end])
            return _type_map["STRING"](length=size)
        # add test creating a table with bytes
        elif str_repr.startswith("BYTES"):
            end = str_repr.index(")")
            size = int_from_size(str_repr[6:end])
            return _type_map["BYTES"](length=size)
        elif str_repr.startswith("ARRAY"):
            inner_type_str = str_repr[6:-1]
            inner_type = self._designate_type(inner_type_str)
            return _type_map["ARRAY"](inner_type)
        else:
            return _type_map[str_repr]

    @engine_to_connection
    def get_multi_indexes(
        self, connection, schema=None, filter_names=None, scope=None, kind=None, **kw
    ):
        """
        Return information about indexes in all objects
        in the given schema.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            schema (str): Optional. Schema name.
            filter_names (Sequence[str]): Optional. Optionally return information
                only for the objects listed here.
            scope (sqlalchemy.engine.reflection.ObjectScope): Optional. Specifies
                if columns of default, temporary or any tables
                should be reflected. Spanner does not support temporary.
            kind (sqlalchemy.engine.reflection.ObjectKind): Optional. Specifies the
                type of objects to reflect.

        Returns:
            dictionary: a dictionary where the keys are two-tuple schema,table-name
                and the values are list of dictionaries, each representing the
                definition of an index.
                The schema is ``None`` if no schema is provided.
        """
        filters = self._prepare_multi_reflection_filters(
            schema, filter_names, "i", kind
        )
        if filters is None:
            return {}
        table_filter_query, table_type_query, params, query_param_types = filters

        sql = """
            SELECT
               i.table_schema,
               i.table_name,
               i.index_name,
               ARRAY(
                   SELECT ic.column_name
                   FROM information_schema.index_columns ic
                   WHERE ic.index_name = i.index_name
                   AND ic.table_catalog = i.table_catalog
                   AND ic.table_schema = i.table_schema
                   AND ic.table_name = i.table_name
                   AND ic.column_ordering is not null
                   ORDER BY ic.ordinal_position
               ) as columns,
               i.is_unique,
               ARRAY(
                   SELECT ic.column_ordering
                   FROM information_schema.index_columns ic
                   WHERE ic.index_name = i.index_name
                   AND ic.table_catalog = i.table_catalog
                   AND ic.table_schema = i.table_schema
                   AND ic.table_name = i.table_name
                   AND ic.column_ordering is not null
                   ORDER BY ic.ordinal_position
               ) as column_orderings,
               ARRAY(
                   SELECT storing.column_name
                   FROM information_schema.index_columns storing
                   WHERE storing.index_name = i.index_name
                   AND storing.table_catalog = i.table_catalog
                   AND storing.table_schema = i.table_schema
                   AND storing.table_name = i.table_name
                   AND storing.column_ordering is null
                   ORDER BY storing.ordinal_position
               ) as storing_columns,
            FROM information_schema.indexes as i
            JOIN information_schema.tables AS t
                ON  i.table_catalog = t.table_catalog
                AND i.table_schema = t.table_schema
                AND i.table_name = t.table_name
            WHERE
                {table_filter_query}
                {table_type_query}
                i.table_schema = @table_schema AND
                i.index_type != 'PRIMARY_KEY'
                AND i.index_type != 'SEARCH'
                AND i.spanner_is_managed = FALSE
            GROUP BY i.table_catalog, i.table_schema, i.table_name,
                     i.index_name, i.is_unique
            ORDER BY i.index_name
        """.format(
            table_filter_query=table_filter_query,
            table_type_query=table_type_query,
        )

        with connection.connection.database.snapshot() as snap:
            rows = list(
                snap.execute_sql(sql, params=params, param_types=query_param_types)
            )
            result_dict = {}

            for row in rows:
                dialect_options = {}
                include_columns = row[6]
                if include_columns:
                    dialect_options["spanner_storing"] = include_columns
                index_info = {
                    "name": row[2],
                    "column_names": row[3],
                    "unique": row[4],
                    "column_sorting": {
                        col: order.lower()
                        for col, order in zip(row[3], row[5] or [])
                        if order
                    },
                    "include_columns": include_columns if include_columns else [],
                    "dialect_options": dialect_options,
                }
                row[0] = row[0] or None
                table_info = result_dict.get((row[0], row[1]), [])
                table_info.append(index_info)
                result_dict[(row[0], row[1])] = table_info

        return result_dict

    @engine_to_connection
    def get_indexes(self, connection, table_name, schema=None, **kw):
        """Get the table indexes.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            table_name (str): Name of the table to introspect.
            schema (str): Optional. Schema name

        Returns:
            list: List with indexes description.
        """
        kind = None if not USING_SQLACLCHEMY_20 else ObjectKind.ANY
        dict = self.get_multi_indexes(
            connection, schema=schema, filter_names=[table_name], kind=kind
        )
        schema = schema or None
        return dict.get((schema, table_name), [])

    @engine_to_connection
    def get_multi_pk_constraint(
        self, connection, schema=None, filter_names=None, scope=None, kind=None, **kw
    ):
        """
        Return information about primary key constraints in
        all tables in the given schema.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            schema (str): Optional. Schema name
            filter_names (Sequence[str]): Optional. Optionally return information
                only for the objects listed here.
            scope (sqlalchemy.engine.reflection.ObjectScope): Optional. Specifies
                if columns of default, temporary or any tables
                should be reflected. Spanner does not support temporary.
            kind (sqlalchemy.engine.reflection.ObjectKind): Optional. Specifies the
                type of objects to reflect.

        Returns:
            dictionary: a dictionary where the keys are two-tuple schema,table-name
                and the values are list of dictionaries, each representing the
                definition of a primary key constraint.
                The schema is ``None`` if no schema is provided.
        """
        filters = self._prepare_multi_reflection_filters(
            schema, filter_names, "tc", kind
        )
        if filters is None:
            return {}
        table_filter_query, table_type_query, params, query_param_types = filters

        sql = """
            SELECT tc.table_schema, tc.table_name, kcu.column_name, tc.constraint_name
            FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS AS tc
            JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE AS kcu
                USING (TABLE_CATALOG, TABLE_SCHEMA, CONSTRAINT_NAME)
            JOIN information_schema.tables AS t
                ON  tc.TABLE_CATALOG = t.TABLE_CATALOG
                AND tc.TABLE_SCHEMA = t.TABLE_SCHEMA
                AND tc.TABLE_NAME = t.TABLE_NAME
            WHERE {table_filter_query} {table_type_query}
            tc.table_schema = @table_schema AND tc.CONSTRAINT_TYPE = "PRIMARY KEY"
            ORDER BY tc.table_catalog ASC, tc.table_schema ASC,
                     tc.table_name ASC, kcu.ordinal_position ASC
        """.format(
            table_filter_query=table_filter_query,
            table_type_query=table_type_query,
        )

        with connection.connection.database.snapshot() as snap:
            rows = list(
                snap.execute_sql(sql, params=params, param_types=query_param_types)
            )
            result_dict = {}

            for row in rows:
                row[0] = row[0] or None
                key = (row[0], row[1])
                if key not in result_dict:
                    result_dict[key] = {"name": row[3], "constrained_columns": []}
                result_dict[key]["constrained_columns"].append(row[2])

        return result_dict

    @engine_to_connection
    def get_pk_constraint(self, connection, table_name, schema=None, **kw):
        """Get the table primary key constraint.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            table_name (str): Name of the table to introspect.
            schema (str): Optional. Schema name

        Returns:
            dict: Dict with the primary key constraint description.
        """
        kind = None if not USING_SQLACLCHEMY_20 else ObjectKind.ANY
        dict = self.get_multi_pk_constraint(
            connection, schema=schema, filter_names=[table_name], kind=kind
        )
        schema = schema or None
        return dict.get((schema, table_name), [])

    @engine_to_connection
    def get_schema_names(self, connection, **kw):
        """Get all the schemas in the database.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.

        Returns:
            list: Schema names.
        """
        schemas = []
        with connection.connection.database.snapshot() as snap:
            rows = snap.execute_sql(
                "SELECT schema_name FROM information_schema.schemata"
            )

            for row in rows:
                schemas.append(row[0])

        return schemas

    @engine_to_connection
    def get_multi_foreign_keys(
        self, connection, schema=None, filter_names=None, scope=None, kind=None, **kw
    ):
        """
        Return information about foreign_keys in all tables
        in the given schema.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            schema (str): Optional. Schema name
            filter_names (Sequence[str]): Optional. Optionally return information
                only for the objects listed here.
            scope (sqlalchemy.engine.reflection.ObjectScope): Optional. Specifies
                if columns of default, temporary or any tables
                should be reflected. Spanner does not support temporary.
            kind (sqlalchemy.engine.reflection.ObjectKind): Optional. Specifies the
                type of objects to reflect.

        Returns:
            dictionary: a dictionary where the keys are two-tuple schema,table-name
                and the values are list of dictionaries, each representing
                a foreign key definition.
                The schema is ``None`` if no schema is provided.
        """
        filters = self._prepare_multi_reflection_filters(
            schema, filter_names, "tc", kind
        )
        if filters is None:
            return {}
        table_filter_query, table_type_query, params, query_param_types = filters

        sql = """
        SELECT
            tc.table_schema,
            tc.table_name,
            tc.constraint_name,
            tc_uq.table_name,
            tc_uq.table_schema,
            -- Find the corresponding pairs of columns for the foreign key constraint
            -- and its related unique constraint.
            ARRAY(
                SELECT (kcu.column_name, kcu_uq.column_name)
                FROM information_schema.key_column_usage AS kcu
                JOIN information_schema.key_column_usage AS kcu_uq
                    ON kcu_uq.constraint_catalog = rc.unique_constraint_catalog
                    AND kcu_uq.constraint_schema = rc.unique_constraint_schema
                    AND kcu_uq.constraint_name = rc.unique_constraint_name
                    AND kcu_uq.ordinal_position = kcu.ordinal_position
                WHERE
                    kcu.constraint_catalog = tc.constraint_catalog
                    AND kcu.constraint_schema = tc.constraint_schema
                    AND kcu.constraint_name = tc.constraint_name
                ORDER BY kcu.ordinal_position
            )
            FROM information_schema.table_constraints AS tc
            -- Join the foreign key constraint for the referring table.
            JOIN information_schema.referential_constraints AS rc
                ON rc.constraint_catalog = tc.constraint_catalog
                AND rc.constraint_schema = tc.constraint_schema
                AND rc.constraint_name = tc.constraint_name
            -- Join the corresponding unique constraint on the referenced table.
            JOIN information_schema.table_constraints AS tc_uq
                ON tc_uq.constraint_catalog = rc.unique_constraint_catalog
                AND tc_uq.constraint_schema = rc.unique_constraint_schema
                AND tc_uq.constraint_name = rc.unique_constraint_name
            -- Join in the tables view so WHERE filters can reference fields in it.
            JOIN information_schema.tables AS t
                ON t.table_catalog = tc.table_catalog
                AND t.table_schema = tc.table_schema
                AND t.table_name = tc.table_name
            WHERE
                {table_filter_query}
                {table_type_query}
                tc.table_schema = @table_schema AND
                tc.constraint_type = "FOREIGN KEY"
            """.format(
            table_filter_query=table_filter_query,
            table_type_query=table_type_query,
        )

        with connection.connection.database.snapshot() as snap:
            rows = list(
                snap.execute_sql(sql, params=params, param_types=query_param_types)
            )
            result_dict = {}

            for row in rows:
                row[0] = row[0] or None
                table_info = result_dict.get((row[0], row[1]), [])

                constrained_columns, referred_columns = zip(*row[5])
                fk_info = {
                    "name": row[2],
                    "referred_table": row[3],
                    "referred_schema": row[4] or None,
                    "referred_columns": list(referred_columns),
                    "constrained_columns": list(constrained_columns),
                }

                table_info.append(fk_info)
                result_dict[(row[0], row[1])] = table_info

        return result_dict

    @engine_to_connection
    def get_foreign_keys(self, connection, table_name, schema=None, **kw):
        """Get the table foreign key constraints.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            table_name (str): Name of the table to introspect.
            schema (str): Optional. Schema name

        Returns:
            list: Dicts, each of which describes a foreign key constraint.
        """
        kind = None if not USING_SQLACLCHEMY_20 else ObjectKind.ANY
        dict = self.get_multi_foreign_keys(
            connection, schema=schema, filter_names=[table_name], kind=kind
        )
        schema = schema or None
        return dict.get((schema, table_name), [])

    @engine_to_connection
    def get_table_names(self, connection, schema=None, **kw):
        """Get all the tables from the given schema.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            schema (str): Optional. Schema name.

        Returns:
            list: Names of the tables within the given schema.
        """
        sql = """
SELECT table_name
FROM information_schema.tables
WHERE table_type = 'BASE TABLE' AND table_schema = @table_schema
"""
        return self._query_schema_object_names(connection, sql, schema)

    @engine_to_connection
    def get_unique_constraints(self, connection, table_name, schema=None, **kw):
        """Get the table unique constraints.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            table_name (str): Name of the table to introspect.
            schema (str): Optional. Schema name

        Returns:
            dict: Dict with the unique constraints' descriptions.
        """
        sql = """
SELECT ccu.CONSTRAINT_NAME, ccu.COLUMN_NAME
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS AS tc
JOIN INFORMATION_SCHEMA.CONSTRAINT_COLUMN_USAGE AS ccu
    USING (TABLE_CATALOG, TABLE_SCHEMA, CONSTRAINT_NAME)
WHERE
    tc.TABLE_NAME = @table_name
    AND tc.TABLE_SCHEMA = @table_schema
    AND tc.CONSTRAINT_TYPE = "UNIQUE"
    AND tc.CONSTRAINT_NAME IS NOT NULL
"""
        params = {
            "table_schema": self._normalize_schema_param(schema),
            "table_name": self._normalize_name_param(table_name),
        }
        query_param_types = {
            "table_schema": param_types.STRING,
            "table_name": param_types.STRING,
        }

        cols = []
        with connection.connection.database.snapshot() as snapshot:
            rows = list(
                snapshot.execute_sql(sql, params=params, param_types=query_param_types)
            )

            for row in rows:
                cols.append({"name": row[0], "column_names": [row[1]]})

        return cols

    @engine_to_connection
    def has_table(self, connection, table_name, schema=None, **kw):
        """Check if the given table exists.

        The method is used by SQLAlchemy introspection systems.

        Args:
            connection (sqlalchemy.engine.base.Connection):
                SQLAlchemy connection or engine object.
            table_name (str): Name of the table to introspect.
            schema (str): Optional. Schema name.

        Returns:
            bool: True, if the given table exists, False otherwise.
        """
        sql = """
SELECT true
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = @table_schema AND TABLE_NAME = @table_name
LIMIT 1
"""
        return self._record_exists_for_schema(
            connection, sql, schema, "table_name", table_name
        )

    @engine_to_connection
    def has_sequence(self, connection, sequence_name, schema=None, **kw):
        """Check the existence of a particular sequence in the database.

        Given a :class:`_engine.Connection` object and a string
        `sequence_name`, return True if the given sequence exists in
        the database, False otherwise.
        """
        sql = """
SELECT true
FROM INFORMATION_SCHEMA.SEQUENCES
WHERE NAME = @sequence_name
AND SCHEMA = @table_schema
LIMIT 1
"""
        return self._record_exists_for_schema(
            connection, sql, schema, "sequence_name", sequence_name
        )

    def set_isolation_level(self, conn_proxy, level):
        """Set the connection isolation level.

        Args:
            conn_proxy (
                Union[
                    sqlalchemy.pool._ConnectionFairy,
                    spanner_dbapi.connection.Connection,
                ]
            ):
                Database connection proxy object or the connection itself.
            level (string): Isolation level.
        """
        if isinstance(conn_proxy, spanner_dbapi.Connection):
            conn = conn_proxy
        else:
            conn = conn_proxy.connection

        if level == "AUTOCOMMIT":
            conn.autocommit = True
        else:
            if isinstance(level, str):
                level = self._string_to_isolation_level(level)
            conn.isolation_level = level
            conn.autocommit = False

    def get_isolation_level(self, conn_proxy):
        """Get the connection isolation level.

        Args:
            conn_proxy (
                Union[
                    sqlalchemy.pool._ConnectionFairy,
                    spanner_dbapi.connection.Connection,
                ]
            ):
                Database connection proxy object or the connection itself.

        Returns:
            str: the connection isolation level.
        """
        if isinstance(conn_proxy, spanner_dbapi.Connection):
            conn = conn_proxy
        else:
            conn = conn_proxy.connection

        if conn.autocommit:
            return "AUTOCOMMIT"

        level = conn.isolation_level
        if level == TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED:
            level = TransactionOptions.IsolationLevel.SERIALIZABLE
        if isinstance(level, TransactionOptions.IsolationLevel):
            level = self._isolation_level_to_string(level)

        return level

    def _string_to_isolation_level(self, name):
        try:
            # SQLAlchemy guarantees that the isolation level string will:
            # 1. Be all upper case.
            # 2. Contain spaces instead of underscores.
            # We change the spaces into underscores to get the enum value.
            return TransactionOptions.IsolationLevel[name.replace(" ", "_")]
        except KeyError:
            raise ValueError("Invalid isolation level name '%s'" % name)

    def _isolation_level_to_string(self, level):
        # SQLAlchemy expects isolation level names to contain spaces,
        # and not underscores, so we remove those before returning.
        return level.name.replace("_", " ")

    def do_rollback(self, dbapi_connection):
        """
        To prevent rollback exception, don't rollback
        committed/rolled back transactions.
        """
        if not isinstance(dbapi_connection, spanner_dbapi.Connection):
            dbapi_connection = dbapi_connection.connection

        if dbapi_connection._transaction and (
            dbapi_connection._transaction.rolled_back
            or dbapi_connection._transaction.committed
        ):
            pass
        else:
            trace_attributes = {
                "db.instance": dbapi_connection.database.name
                if dbapi_connection.database
                else ""
            }
            with trace_call("SpannerSqlAlchemy.Rollback", trace_attributes):
                dbapi_connection.rollback()

    def do_commit(self, dbapi_connection):
        trace_attributes = {
            "db.instance": dbapi_connection.database.name
            if dbapi_connection.database
            else ""
        }
        with trace_call("SpannerSqlAlchemy.Commit", trace_attributes):
            dbapi_connection.commit()

    def do_close(self, dbapi_connection):
        trace_attributes = {
            "db.instance": dbapi_connection.database.name
            if dbapi_connection.database
            else ""
        }
        with trace_call("SpannerSqlAlchemy.Close", trace_attributes):
            dbapi_connection.close()

    def do_executemany(self, cursor, statement, parameters, context=None):
        trace_attributes = {
            "db.statement": statement,
            "db.instance": cursor.connection.database.name,
        }
        with trace_call("SpannerSqlAlchemy.ExecuteMany", trace_attributes) as span:
            record_query_parameters(span, parameters, executemany=True, context=context)
            cursor.executemany(statement, parameters)

    def do_execute(self, cursor, statement, parameters, context=None):
        trace_attributes = {
            "db.statement": statement,
            "db.instance": cursor.connection.database.name,
        }
        with trace_call("SpannerSqlAlchemy.Execute", trace_attributes) as span:
            record_query_parameters(span, parameters, context=context)
            cursor.execute(statement, parameters)

    def do_execute_no_params(self, cursor, statement, context=None):
        trace_attributes = {
            "db.statement": statement,
            "db.instance": cursor.connection.database.name,
        }
        with trace_call("SpannerSqlAlchemy.ExecuteNoParams", trace_attributes):
            cursor.execute(statement)


# Cloud Spanner requires ALTER TABLE ... ALTER COLUMN statements to specify the
# complete column definition (type, nullability, and default expression), whereas
# Alembic's default DDL compiler emits partial clauses (e.g., only SET NOT NULL
# or TYPE). Because the @compiles decorators reference Alembic's ColumnNullable
# and ColumnType classes at module import time, we only register these overrides
# when Alembic is available in the environment.
if HAS_ALEMBIC_INSTALLED:
    # Alembic ALTER operation override
    @compiles(ColumnNullable, "spanner+spanner")
    def visit_column_nullable(
        element: "ColumnNullable", compiler: "SpannerDDLCompiler", **kw
    ) -> str:
        return _format_alter_column(
            compiler,
            element.table_name,
            element.schema,
            element.column_name,
            element.existing_type,
            element.nullable,
            element.existing_server_default,
        )

    # Alembic ALTER operation override
    @compiles(ColumnType, "spanner+spanner")
    def visit_column_type(
        element: "ColumnType", compiler: "SpannerDDLCompiler", **kw
    ) -> str:
        return _format_alter_column(
            compiler,
            element.table_name,
            element.schema,
            element.column_name,
            element.type_,
            element.existing_nullable,
            element.existing_server_default,
        )

    def _format_alter_column(
        compiler, table_name, schema, column_name, type_, nullable, server_default
    ):
        # Older versions of SQLAlchemy pass in a boolean to indicate whether there
        # is an existing DEFAULT constraint, instead of the actual DEFAULT constraint
        # expression. In those cases, we do not want to explicitly include the DEFAULT
        # constraint in the expression that is generated here.
        if isinstance(server_default, bool):
            server_default = None
        return "%s %s %s%s%s" % (
            alter_table(compiler, table_name, schema),
            alter_column(compiler, column_name),
            format_type(compiler, type_),
            "" if nullable else " NOT NULL",
            (
                ""
                if server_default is None
                else f" DEFAULT {format_server_default(compiler, server_default)}"
            ),
        )
