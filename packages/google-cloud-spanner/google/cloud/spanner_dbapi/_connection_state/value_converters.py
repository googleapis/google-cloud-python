# Copyright 2026 Google LLC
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

"""Internal string value converters for Spanner DB-API connection properties.

This module is private to ``google.cloud.spanner_dbapi`` and is not part of the
public API. Every string parser uses explicit linear-time character checks
rather than regular expressions. Only ASCII spaces, tabs, carriage returns, and
newlines (``" \\t\\n\\r"``) are treated as whitespace; Python's ``str.split()``
also treats ``\\v``, ``\\f``, ``\\x1c``-``\\x1f``, and Unicode spaces as
whitespace, so those are rejected explicitly for strict SQL tokenization.

All converters expect unquoted strings (SQL quote stripping belongs in the
statement parser), raise :class:`TypeError` for non-``str`` inputs, and raise
:class:`~google.cloud.spanner_dbapi.exceptions.ProgrammingError` for invalid or
out-of-range values.
"""

from collections.abc import Callable
from enum import Enum
from typing import Any, Optional, TypeVar

from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import AutocommitDmlMode
from google.cloud.spanner_v1.types.spanner import RequestOptions
from google.cloud.spanner_v1.types.transaction import TransactionOptions

_NANOS_PER_MICROSECOND = 1_000
_NANOS_PER_MILLISECOND = 1_000_000
_NANOS_PER_SECOND = 1_000_000_000

# Signed 64-bit integer limits matching Spanner INT64.
_MIN_INT64 = -(1 << 63)
_MAX_INT64 = (1 << 63) - 1
# Upper digit bound checked before calling int() to avoid quadratic BigInt
# parsing and Python 3.11+ int_max_str_digits errors on oversized inputs.
_MAX_INT64_DIGITS = 19

# Protobuf google.protobuf.Duration non-negative whole-second maximum
# (~10,000 years).
_MAX_DURATION_SECONDS = 315_576_000_000
_MAX_DURATION_NANOS = _MAX_DURATION_SECONDS * _NANOS_PER_SECOND
_MAX_DURATION_NANOS_DIGITS = len(str(_MAX_DURATION_NANOS))

_ASCII_WHITESPACE = " \t\n\r"
_DISALLOWED_ASCII_WHITESPACE = ("\v", "\f", "\x1c", "\x1d", "\x1e", "\x1f")
_MAX_ERROR_VALUE_LENGTH = 128

_EXPECTED_UNIT_DURATION_FORMAT = "a non-negative duration with unit s, ms, us, or ns"
_EXPECTED_BARE_OR_UNIT_DURATION_FORMAT = (
    "a non-negative duration with unit s, ms, us, or ns (or bare milliseconds)"
)

_BOOL_VALUES: dict[str, bool] = {
    "true": True,
    "false": False,
}

# PostgreSQL boolean literals and all unambiguous prefixes matching
# PostgreSQL's parse_bool_with_len ("o" is excluded because it is ambiguous
# between "on" and "off").
_PG_BOOL_VALUES: dict[str, bool] = {
    "true": True,
    "tru": True,
    "tr": True,
    "t": True,
    "yes": True,
    "ye": True,
    "y": True,
    "on": True,
    "1": True,
    "false": False,
    "fals": False,
    "fal": False,
    "fa": False,
    "f": False,
    "no": False,
    "n": False,
    "off": False,
    "of": False,
    "0": False,
}

_EnumType = TypeVar("_EnumType", bound=Enum)


def _require_string(raw_value: Any, *, value_label: str) -> str:
    """Ensure ``raw_value`` is a ``str``, raising :class:`TypeError` otherwise."""
    if not isinstance(raw_value, str):
        raise TypeError(f"Expected a string value for {value_label} conversion.")
    return raw_value


def _split_ascii_whitespace(raw_value: str) -> Optional[list[str]]:
    """Split an ASCII string on spaces, tabs, carriage returns, and newlines only.

    Returns ``None`` if ``raw_value`` contains non-ASCII characters or
    disallowed ASCII whitespace control characters (``\\v``, ``\\f``,
    ``\\x1c``-``\\x1f``).
    """
    if not raw_value.isascii():
        return None
    for character in _DISALLOWED_ASCII_WHITESPACE:
        if character in raw_value:
            return None
    return raw_value.split()


def _format_error_value(raw_value: str) -> str:
    """Format ``raw_value`` for error messages, truncating oversized inputs."""
    if len(raw_value) > _MAX_ERROR_VALUE_LENGTH:
        preview = raw_value[:_MAX_ERROR_VALUE_LENGTH]
        return f"{preview!r}... (truncated, {len(raw_value)} chars)"
    return repr(raw_value)


def _invalid_value_error(
    value_label: str,
    raw_value: str,
    *,
    expected: str,
) -> ProgrammingError:
    """Build a :class:`ProgrammingError` describing an invalid string value."""
    formatted_value = _format_error_value(raw_value)
    return ProgrammingError(
        f"Invalid {value_label} value: {formatted_value}. Expected {expected}."
    )


def _build_enum_lookup(
    enum_type: type[_EnumType],
    *,
    strip_prefix: Optional[str],
    allow_compact: bool,
) -> dict[str, _EnumType]:
    """Build a case-insensitive uppercase lookup table from ``enum_type`` members.

    Deriving lookups from the enum definitions keeps converters synchronized
    with protobuf and DB-API enum additions without maintaining duplicate
    member lists. Raises :class:`ValueError` if distinct members normalize to
    the same key.

    Args:
        enum_type: :class:`enum.Enum` subclass whose canonical members populate
            the lookup table.
        strip_prefix: Optional case-insensitive prefix (for example,
            ``"PRIORITY_"``) that, when matched, also registers each member
            under its unprefixed name (for example, ``"HIGH"``).
        allow_compact: When ``True``, also registers underscore-free forms of
            each lookup key so compact spellings such as ``"RepeatableRead"``
            or ``"PartitionedNonAtomic"`` match ``REPEATABLE_READ`` and
            ``PARTITIONED_NON_ATOMIC``.
    """
    normalized_prefix = strip_prefix.upper() if strip_prefix else None
    lookup: dict[str, _EnumType] = {}
    for member in enum_type:
        upper_name = member.name.upper()
        candidates = [upper_name]
        if normalized_prefix and upper_name.startswith(normalized_prefix):
            candidates.append(upper_name[len(normalized_prefix) :])
        if allow_compact:
            candidates.extend(name.replace("_", "") for name in list(candidates))
        for key in candidates:
            if not key:
                continue
            existing = lookup.get(key)
            if existing is not None and existing is not member:
                raise ValueError(
                    f"Duplicate enum lookup key {key!r} for "
                    f"{existing.name} and {member.name}."
                )
            lookup[key] = member
    return lookup


def _format_enum_names(enum_type: type[Enum]) -> str:
    """Format the member names of ``enum_type`` for validation error messages."""
    names = [member.name for member in enum_type]
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} or {names[1]}"
    return f"{', '.join(names[:-1])}, or {names[-1]}"


def create_enum_converter(
    enum_type: type[_EnumType],
    *,
    value_label: str,
    strip_prefix: Optional[str] = None,
    allow_compact: bool = False,
    normalize_whitespace: bool = False,
) -> Callable[[str], _EnumType]:
    """Return a string converter derived dynamically from ``enum_type`` members.

    Only canonical enum members (from iterating ``enum_type``) are indexed;
    enum aliases are ignored.

    Args:
        enum_type: Non-empty :class:`enum.Enum` subclass to parse into.
        value_label: Human-readable value name used in error messages.
        strip_prefix: Optional case-insensitive member-name prefix to accept
            in unprefixed form as well (for example, ``"PRIORITY_"``).
        allow_compact: When ``True``, also accept forms with underscores
            removed (for example, ``"RepeatableRead"``).
        normalize_whitespace: When ``True``, collapse ASCII whitespace between
            tokens into underscores (for example, ``"REPEATABLE READ"``).

    Raises:
        TypeError: If any factory argument has the wrong type.
        ValueError: If ``enum_type`` has no members, ``value_label`` is blank,
            or distinct members normalize to the same lookup key.
    """
    if not (isinstance(enum_type, type) and issubclass(enum_type, Enum)):
        raise TypeError("enum_type must be an Enum subclass.")
    if len(enum_type) == 0:
        raise ValueError("enum_type must define at least one member.")
    if not isinstance(value_label, str):
        raise TypeError("value_label must be a string.")
    normalized_label = value_label.strip()
    if not normalized_label:
        raise ValueError("value_label must be a non-empty string.")
    if strip_prefix is not None and not isinstance(strip_prefix, str):
        raise TypeError("strip_prefix must be a string or None.")
    if not isinstance(allow_compact, bool):
        raise TypeError("allow_compact must be a bool.")
    if not isinstance(normalize_whitespace, bool):
        raise TypeError("normalize_whitespace must be a bool.")

    expected = _format_enum_names(enum_type)
    lookup = _build_enum_lookup(
        enum_type,
        strip_prefix=strip_prefix,
        allow_compact=allow_compact,
    )

    def _convert_enum(raw_value: str) -> _EnumType:
        checked_value = _require_string(raw_value, value_label=normalized_label)
        if normalize_whitespace:
            parts = _split_ascii_whitespace(checked_value)
            normalized = "_".join(parts).upper() if parts is not None else None
        elif checked_value.isascii():
            normalized = checked_value.strip(_ASCII_WHITESPACE).upper()
        else:
            normalized = None
        if normalized is not None:
            member = lookup.get(normalized)
            if member is not None:
                return member
        raise _invalid_value_error(normalized_label, checked_value, expected=expected)

    return _convert_enum


def convert_bool(raw_value: str) -> bool:
    """Convert a GoogleSQL boolean string (``TRUE``/``FALSE``) into a ``bool``."""
    checked_value = _require_string(raw_value, value_label="boolean")
    if checked_value.isascii():
        result = _BOOL_VALUES.get(checked_value.strip(_ASCII_WHITESPACE).lower())
        if result is not None:
            return result
    raise _invalid_value_error(
        "boolean",
        checked_value,
        expected="TRUE or FALSE",
    )


def convert_pg_bool(raw_value: str) -> bool:
    """Convert a PostgreSQL boolean string into a ``bool``.

    Accepts ``true``, ``false``, ``yes``, ``no``, ``on``, ``off``, ``1``, ``0``,
    and all unambiguous PostgreSQL prefixes (``t``, ``tr``, ``tru``, ``f``,
    ``fa``, ``fal``, ``fals``, ``y``, ``ye``, ``n``, ``of``), case-insensitively.
    """
    checked_value = _require_string(raw_value, value_label="boolean")
    if checked_value.isascii():
        result = _PG_BOOL_VALUES.get(checked_value.strip(_ASCII_WHITESPACE).lower())
        if result is not None:
            return result
    raise _invalid_value_error(
        "boolean",
        checked_value,
        expected=(
            "a PostgreSQL boolean value "
            "(true/false, on/off, yes/no, t/f, y/n, 1/0, or a unique prefix)"
        ),
    )


def _try_parse_int64(checked_value: str) -> Optional[int]:
    """Parse a base-10 ASCII signed 64-bit integer string, or return ``None``."""
    if not checked_value.isascii():
        return None
    stripped = checked_value.strip(_ASCII_WHITESPACE)
    if not stripped:
        return None
    is_negative = stripped[0] == "-"
    digits = stripped[1:] if stripped[0] in ("+", "-") else stripped
    if not digits.isdigit():
        return None
    significant = digits.lstrip("0") or "0"
    if len(significant) > _MAX_INT64_DIGITS:
        return None
    parsed = -int(significant) if is_negative else int(significant)
    if parsed < _MIN_INT64 or parsed > _MAX_INT64:
        return None
    return parsed


def convert_int(raw_value: str) -> int:
    """Convert a base-10 ASCII signed 64-bit integer string into an ``int``."""
    checked_value = _require_string(raw_value, value_label="integer")
    parsed = _try_parse_int64(checked_value)
    if parsed is None:
        raise _invalid_value_error(
            "integer", checked_value, expected="a signed 64-bit integer"
        )
    return parsed


def _parse_duration_nanos(
    raw_value: str,
    *,
    allow_bare_millis: bool,
    value_label: str = "duration",
    error_raw_value: Optional[str] = None,
) -> int:
    """Parse a non-negative Spanner duration token into integer nanoseconds.

    Supported units are ``s``, ``ms``, ``us``, and ``ns`` (case-insensitive)
    prefixed by ASCII digits. When ``allow_bare_millis`` is ``True``, a bare
    integer without a unit is interpreted as milliseconds.

    Supported range: ``0`` through ``315,576,000,000`` seconds (10,000 years,
    the non-negative ``google.protobuf.Duration`` whole-second maximum) across
    all units.
    """
    checked_value = _require_string(raw_value, value_label=value_label)
    display_value = checked_value if error_raw_value is None else error_raw_value
    expected_format = (
        _EXPECTED_BARE_OR_UNIT_DURATION_FORMAT
        if allow_bare_millis
        else _EXPECTED_UNIT_DURATION_FORMAT
    )
    if not checked_value.isascii():
        raise _invalid_value_error(value_label, display_value, expected=expected_format)
    stripped = checked_value.strip(_ASCII_WHITESPACE)
    if not stripped:
        raise _invalid_value_error(value_label, display_value, expected=expected_format)

    lowered = stripped.lower()
    if lowered.endswith("ms"):
        digits = lowered[:-2]
        multiplier = _NANOS_PER_MILLISECOND
    elif lowered.endswith("us"):
        digits = lowered[:-2]
        multiplier = _NANOS_PER_MICROSECOND
    elif lowered.endswith("ns"):
        digits = lowered[:-2]
        multiplier = 1
    elif lowered.endswith("s"):
        digits = lowered[:-1]
        multiplier = _NANOS_PER_SECOND
    elif allow_bare_millis:
        digits = lowered
        multiplier = _NANOS_PER_MILLISECOND
    else:
        raise _invalid_value_error(value_label, display_value, expected=expected_format)

    if not digits.isdigit():
        raise _invalid_value_error(value_label, display_value, expected=expected_format)

    significant = digits.lstrip("0") or "0"
    if len(significant) > _MAX_DURATION_NANOS_DIGITS:
        raise _invalid_value_error(
            value_label,
            display_value,
            expected="a duration within supported Spanner bounds",
        )

    total_nanos = int(significant) * multiplier
    if total_nanos > _MAX_DURATION_NANOS:
        raise _invalid_value_error(
            value_label,
            display_value,
            expected="a duration within supported Spanner bounds",
        )
    return total_nanos


def convert_duration_seconds(
    raw_value: str, *, allow_bare_millis: bool = True
) -> float:
    """Convert a non-negative Spanner duration string to floating-point seconds.

    Accepts ``s``, ``ms``, ``us``, and ``ns`` suffixes up to
    ``315,576,000,000`` seconds (the non-negative
    ``google.protobuf.Duration`` whole-second maximum). When
    ``allow_bare_millis`` is ``True`` (default), unitless integer values (such
    as ``"1500"``) are interpreted as milliseconds; when ``False``, an explicit
    unit suffix is required. Returns a ``float`` in seconds (subject to
    IEEE-754 float64 precision for very large nanosecond values).

    Raises:
        TypeError: If ``raw_value`` is not a ``str`` or ``allow_bare_millis``
            is not a ``bool``.
        ProgrammingError: If ``raw_value`` is malformed or exceeds Spanner
            duration bounds.
    """
    if not isinstance(allow_bare_millis, bool):
        raise TypeError("allow_bare_millis must be a bool.")
    total_nanos = _parse_duration_nanos(raw_value, allow_bare_millis=allow_bare_millis)
    return total_nanos / _NANOS_PER_SECOND


def convert_string(raw_value: str) -> str:
    """Validate that ``raw_value`` is a ``str`` and return it unchanged."""
    return _require_string(raw_value, value_label="string")


convert_autocommit_dml_mode = create_enum_converter(
    AutocommitDmlMode,
    value_label="autocommit DML mode",
    allow_compact=True,
)
convert_isolation_level = create_enum_converter(
    TransactionOptions.IsolationLevel,
    value_label="isolation level",
    strip_prefix="ISOLATION_LEVEL_",
    allow_compact=True,
    normalize_whitespace=True,
)
convert_rpc_priority = create_enum_converter(
    RequestOptions.Priority,
    value_label="RPC priority",
    strip_prefix="PRIORITY_",
)


__all__ = [
    "convert_autocommit_dml_mode",
    "convert_bool",
    "convert_duration_seconds",
    "convert_int",
    "convert_isolation_level",
    "convert_pg_bool",
    "convert_rpc_priority",
    "convert_string",
    "create_enum_converter",
]
