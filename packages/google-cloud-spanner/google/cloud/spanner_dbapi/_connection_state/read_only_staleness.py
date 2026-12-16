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

"""Internal immutable ``ReadOnlyStaleness`` value object and SQL parser.

This module is private to ``google.cloud.spanner_dbapi`` and is not part of the
public API.
"""

import datetime
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Union

# Both DatetimeWithNanoseconds classes are accepted on input; parsed timestamps
# return proto.datetime_helpers.DatetimeWithNanoseconds because it matches
# Transaction.read_timestamp/CommitResponse.commit_timestamp, preserves
# sub-microsecond precision in proto-plus messages, and avoids google.api_core's
# uninitialized _nanosecond slot on .replace() (Python < 3.13) and zeroed
# .nanosecond on .astimezone() / timedelta arithmetic.
from google.api_core.datetime_helpers import (
    DatetimeWithNanoseconds as ApiCoreDatetimeWithNanoseconds,
)
from google.protobuf import duration_pb2, timestamp_pb2
from proto.datetime_helpers import DatetimeWithNanoseconds

from google.cloud.spanner_dbapi._connection_state.value_converters import (
    _MAX_DURATION_NANOS,
    _NANOS_PER_MICROSECOND,
    _NANOS_PER_MILLISECOND,
    _NANOS_PER_SECOND,
    _invalid_value_error,
    _parse_duration_nanos,
    _require_string,
    _split_ascii_whitespace,
)

_MAX_NANOSECOND = 999_999_999

# Protobuf google.protobuf.Timestamp valid UTC range:
# 0001-01-01T00:00:00Z through 9999-12-31T23:59:59.999999999Z.
_MIN_TIMESTAMP_SECONDS = -62_135_596_800
_MAX_TIMESTAMP_SECONDS = 253_402_300_799
_UTC_EPOCH = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
_ONE_MICROSECOND = datetime.timedelta(microseconds=1)

# RFC 3339 date-time length bounds:
# Minimum: "2018-03-01T10:11:12Z" (20 chars)
# Maximum: "2018-03-01T10:11:12.123456789+02:00" (35 chars)
_MIN_RFC3339_LENGTH = 20
_MAX_RFC3339_LENGTH = 35
_RFC3339_DATETIME_PREFIX_LENGTH = 19

_STALENESS_DICT_ERROR = (
    "Expected one of the following staleness options: "
    "read_timestamp, min_read_timestamp, max_staleness, exact_staleness."
)
_EXPECTED_STALENESS_FORMAT = (
    "STRONG, READ_TIMESTAMP <timestamp>, MIN_READ_TIMESTAMP <timestamp>, "
    "EXACT_STALENESS <duration>, or MAX_STALENESS <duration>"
)
_PROTO_SECONDS_NANOS_KEYS = frozenset(("seconds", "nanos"))


class ReadOnlyStalenessMode(Enum):
    """Timestamp bound mode for read-only transactions and single-use queries."""

    STRONG = "STRONG"
    READ_TIMESTAMP = "READ_TIMESTAMP"
    MIN_READ_TIMESTAMP = "MIN_READ_TIMESTAMP"
    EXACT_STALENESS = "EXACT_STALENESS"
    MAX_STALENESS = "MAX_STALENESS"


_TIMESTAMP_MODES = frozenset(
    (
        ReadOnlyStalenessMode.READ_TIMESTAMP,
        ReadOnlyStalenessMode.MIN_READ_TIMESTAMP,
    )
)
_DURATION_MODES = frozenset(
    (
        ReadOnlyStalenessMode.EXACT_STALENESS,
        ReadOnlyStalenessMode.MAX_STALENESS,
    )
)
_MODE_OPTION_KEYS: dict[ReadOnlyStalenessMode, str] = {
    mode: mode.value.lower() for mode in (*_TIMESTAMP_MODES, *_DURATION_MODES)
}
_OPTION_KEY_MODES: dict[str, ReadOnlyStalenessMode] = {
    option_key: mode for mode, option_key in _MODE_OPTION_KEYS.items()
}


def _require_strict_int(value: Any, *, field_name: str) -> int:
    """Require a plain ``int``, rejecting ``bool`` and ``Enum`` subclasses.

    Protobuf enum values inherit from ``IntEnum`` (and therefore ``int``);
    rejecting ``Enum`` prevents enum members from being silently coerced into
    timestamp or duration counts.
    """
    if isinstance(value, (bool, Enum)) or not isinstance(value, int):
        raise TypeError(f'"{field_name}" must be an integer.')
    return value


def _format_duration_nanos(total_nanos: int) -> str:
    """Format a non-negative nanosecond duration using the coarsest lossless unit."""
    if total_nanos % _NANOS_PER_SECOND == 0:
        return f"{total_nanos // _NANOS_PER_SECOND}s"
    if total_nanos % _NANOS_PER_MILLISECOND == 0:
        return f"{total_nanos // _NANOS_PER_MILLISECOND}ms"
    if total_nanos % _NANOS_PER_MICROSECOND == 0:
        return f"{total_nanos // _NANOS_PER_MICROSECOND}us"
    return f"{total_nanos}ns"


def _is_timezone_aware(timestamp: datetime.datetime) -> bool:
    """Return True if ``timestamp`` has a concrete UTC offset."""
    return (
        timestamp.tzinfo is not None
        and timestamp.tzinfo.utcoffset(timestamp) is not None
    )


def _to_utc_datetime(timestamp: datetime.datetime) -> datetime.datetime:
    """Normalize ``timestamp`` to UTC, treating naive timestamps as UTC."""
    if _is_timezone_aware(timestamp):
        return timestamp.astimezone(datetime.timezone.utc)
    return timestamp.replace(tzinfo=datetime.timezone.utc)


def _has_rfc3339_datetime_shape(raw_timestamp: str) -> bool:
    """Reject non-RFC-3339 ISO 8601 forms and guarantee safe fixed-offset slicing.

    Newer Python versions' ``datetime.fromisoformat`` accepts ISO week dates,
    basic time formats, and ``24:00:00`` midnight rollovers. Validating ASCII
    encoding, length bounds (20-35), date/time punctuation, and ``hour != 24``
    upfront rejects those forms in linear time before fraction/timezone
    validation and ``fromisoformat``.
    """
    length = len(raw_timestamp)
    return (
        raw_timestamp.isascii()
        and _MIN_RFC3339_LENGTH <= length <= _MAX_RFC3339_LENGTH
        and raw_timestamp[4] == "-"
        and raw_timestamp[7] == "-"
        and raw_timestamp[10] in ("T", "t")
        and raw_timestamp[13] == ":"
        and raw_timestamp[16] == ":"
        # RFC 3339 hours are 00-23; reject ISO 8601 midnight rollover "24:00:00".
        and raw_timestamp[11:13] != "24"
    )


def _parse_rfc3339_fraction(raw_timestamp: str, start_index: int) -> tuple[int, int]:
    """Parse an optional ``.f{1,9}`` fraction into ``(nanosecond, end_index)``."""
    if raw_timestamp[start_index] != ".":
        return 0, start_index
    fraction_start = start_index + 1
    end_index = fraction_start
    while end_index < len(raw_timestamp) and raw_timestamp[end_index].isdigit():
        end_index += 1
    fraction = raw_timestamp[fraction_start:end_index]
    if not fraction or len(fraction) > 9:
        raise ValueError("Invalid RFC 3339 fractional seconds.")
    return int(fraction.ljust(9, "0")), end_index


def _normalize_rfc3339_timezone(timezone_part: str) -> str:
    """Validate an RFC 3339 timezone (``Z``/``z`` or ``[+-]HH:MM``)."""
    if timezone_part in ("Z", "z"):
        return "+00:00"
    if (
        len(timezone_part) != 6
        or timezone_part[0] not in ("+", "-")
        or timezone_part[3] != ":"
        or not timezone_part[1:3].isdigit()
        or not timezone_part[4:].isdigit()
    ):
        raise ValueError("Invalid RFC 3339 timezone suffix.")
    if int(timezone_part[1:3]) > 23 or int(timezone_part[4:]) > 59:
        raise ValueError("RFC 3339 timezone offset out of range.")
    return timezone_part


def _utc_datetime_with_nanos(
    utc_datetime: datetime.datetime, nanosecond: int
) -> DatetimeWithNanoseconds:
    """Build a UTC ``DatetimeWithNanoseconds`` from a UTC datetime and nanoseconds."""
    return DatetimeWithNanoseconds(
        utc_datetime.year,
        utc_datetime.month,
        utc_datetime.day,
        utc_datetime.hour,
        utc_datetime.minute,
        utc_datetime.second,
        nanosecond=nanosecond,
        tzinfo=datetime.timezone.utc,
    )


def _parse_rfc3339_timestamp(
    raw_timestamp: str, *, full_raw_value: str
) -> DatetimeWithNanoseconds:
    """Parse an RFC 3339 timestamp with nanosecond precision into UTC.

    Python's ``datetime.fromisoformat`` does not preserve nanoseconds (and on
    Python 3.10 rejects ``Z`` and non-3/6-digit fractions while later versions
    accept non-RFC-3339 ISO 8601 week dates, ``24:00:00``, and ``+01:60``
    offsets). This parser validates the RFC 3339 structure and delegates
    calendar and offset parsing to ``datetime.fromisoformat``.
    """
    if not _has_rfc3339_datetime_shape(raw_timestamp):
        raise _invalid_value_error(
            "read-only staleness",
            full_raw_value,
            expected="an RFC 3339 timestamp",
        )

    try:
        nanosecond, timezone_start = _parse_rfc3339_fraction(
            raw_timestamp, _RFC3339_DATETIME_PREFIX_LENGTH
        )
        normalized_timezone = _normalize_rfc3339_timezone(
            raw_timestamp[timezone_start:]
        )
        iso_timestamp = (
            f"{raw_timestamp[:10]}T{raw_timestamp[11:19]}{normalized_timezone}"
        )
        utc_datetime = datetime.datetime.fromisoformat(iso_timestamp).astimezone(
            datetime.timezone.utc
        )
    except (ValueError, OverflowError):
        raise _invalid_value_error(
            "read-only staleness",
            full_raw_value,
            expected="an RFC 3339 timestamp",
        ) from None

    return _utc_datetime_with_nanos(utc_datetime, nanosecond)


def _format_rfc3339_timestamp(seconds: int, nanosecond: int) -> str:
    """Format UTC ``(seconds, nanosecond)`` as a canonical RFC 3339 string."""
    utc_datetime = _UTC_EPOCH + datetime.timedelta(seconds=seconds)
    base_timestamp = utc_datetime.replace(tzinfo=None).isoformat(timespec="seconds")
    if nanosecond == 0:
        return f"{base_timestamp}Z"
    fraction = f"{nanosecond:09d}".rstrip("0")
    return f"{base_timestamp}.{fraction}Z"


def _seconds_and_nanos_to_datetime(seconds: int, nanos: int) -> DatetimeWithNanoseconds:
    """Convert protobuf ``(seconds, nanos)`` to UTC ``DatetimeWithNanoseconds``."""
    if seconds < _MIN_TIMESTAMP_SECONDS or seconds > _MAX_TIMESTAMP_SECONDS:
        raise ValueError(
            "Timestamp seconds are outside the supported range "
            "(0001-01-01T00:00:00Z to 9999-12-31T23:59:59Z)."
        )
    if nanos < 0 or nanos > _MAX_NANOSECOND:
        raise ValueError("Timestamp nanos must be between 0 and 999999999.")
    # Pure integer arithmetic from the UTC epoch avoids float64 rounding and
    # works identically for pre-1970 timestamps on all platforms.
    utc_datetime = _UTC_EPOCH + datetime.timedelta(seconds=seconds)
    return _utc_datetime_with_nanos(utc_datetime, nanos)


def _seconds_and_nanos_to_duration_nanos(seconds: int, nanos: int) -> int:
    """Validate protobuf Duration ``(seconds, nanos)`` and convert to nanoseconds."""
    if seconds < 0 or nanos < 0 or nanos > _MAX_NANOSECOND:
        raise ValueError(
            "Staleness duration must have non-negative seconds and nanos in "
            "[0, 999999999]."
        )
    return seconds * _NANOS_PER_SECOND + nanos


def _parse_proto_seconds_nanos_mapping(
    raw_mapping: Mapping[Any, Any], *, value_label: str
) -> tuple[int, int]:
    """Validate a protobuf-style ``{"seconds": ..., "nanos": ...}`` mapping."""
    if not raw_mapping:
        raise ValueError(
            f'{value_label} mapping must specify "seconds" and/or "nanos".'
        )
    for key in raw_mapping:
        if not isinstance(key, str):
            raise TypeError(f"{value_label} mapping keys must be strings.")
        if key not in _PROTO_SECONDS_NANOS_KEYS:
            raise ValueError(f"Unsupported key {key!r} in {value_label} mapping.")

    seconds = _require_strict_int(raw_mapping.get("seconds", 0), field_name="seconds")
    nanos = _require_strict_int(raw_mapping.get("nanos", 0), field_name="nanos")
    return seconds, nanos


def _coerce_timestamp_value(
    value: Union[datetime.datetime, timestamp_pb2.Timestamp],
) -> datetime.datetime:
    """Coerce a Python datetime or protobuf Timestamp into a datetime."""
    if isinstance(value, datetime.datetime):
        return value
    if isinstance(value, timestamp_pb2.Timestamp):
        return _seconds_and_nanos_to_datetime(value.seconds, value.nanos)
    raise TypeError("timestamp must be a datetime or google.protobuf.Timestamp.")


def _coerce_timestamp(value: Any, *, option_name: str) -> datetime.datetime:
    """Coerce a Python datetime, protobuf Timestamp, or proto-dict into a datetime."""
    if isinstance(value, (datetime.datetime, timestamp_pb2.Timestamp)):
        return _coerce_timestamp_value(value)
    if isinstance(value, Mapping):
        seconds, nanos = _parse_proto_seconds_nanos_mapping(
            value, value_label=option_name
        )
        return _seconds_and_nanos_to_datetime(seconds, nanos)
    raise TypeError(
        f'Staleness option "{option_name}" must be a datetime, '
        "google.protobuf.Timestamp, or seconds/nanos mapping."
    )


def _coerce_duration_value(
    value: Union[datetime.timedelta, duration_pb2.Duration],
) -> int:
    """Coerce a timedelta or protobuf Duration into nanoseconds."""
    if isinstance(value, datetime.timedelta):
        return (value // _ONE_MICROSECOND) * _NANOS_PER_MICROSECOND
    if isinstance(value, duration_pb2.Duration):
        return _seconds_and_nanos_to_duration_nanos(value.seconds, value.nanos)
    raise TypeError("duration must be a timedelta or google.protobuf.Duration.")


def _coerce_duration_nanos(value: Any, *, option_name: str) -> int:
    """Coerce a timedelta, protobuf Duration, or proto-dict into nanoseconds."""
    if isinstance(value, (datetime.timedelta, duration_pb2.Duration)):
        return _coerce_duration_value(value)
    if isinstance(value, Mapping):
        seconds, nanos = _parse_proto_seconds_nanos_mapping(
            value, value_label=option_name
        )
        return _seconds_and_nanos_to_duration_nanos(seconds, nanos)
    raise TypeError(
        f'Staleness option "{option_name}" must be a timedelta, '
        "google.protobuf.Duration, or seconds/nanos mapping."
    )


def _extract_submicrosecond_nanos(timestamp: datetime.datetime) -> int:
    """Return the sub-microsecond nanosecond remainder (0-999) for Google datetimes.

    - **Nanosecond-aware types**: Only ``proto.datetime_helpers`` and
      ``google.api_core.datetime_helpers`` ``DatetimeWithNanoseconds`` expose
      ``.nanosecond`` as full nanoseconds of the second.
    - **Uninitialized slots**: ``getattr`` guards against unset ``_nanosecond``
      slots produced by ``google.api_core`` ``.replace()`` on Python < 3.13.
    - **Bounds & type checks**: Rejects non-integer, ``bool``, ``IntEnum``, or
      out-of-range values because both constructors skip validation for
      non-positive/boolean/``IntEnum`` inputs and ``_nanosecond`` is writable.
    - **Other subclasses**: Types such as ``pandas.Timestamp`` (whose
      ``.nanosecond`` is a 0-999 remainder) use standard ``microsecond``
      precision and return ``0``.
    """
    if isinstance(timestamp, (DatetimeWithNanoseconds, ApiCoreDatetimeWithNanoseconds)):
        nanosecond = getattr(timestamp, "nanosecond", None)
        if nanosecond is not None:
            checked_nanos = _require_strict_int(nanosecond, field_name="nanosecond")
            if checked_nanos < 0 or checked_nanos > _MAX_NANOSECOND:
                raise ValueError(
                    "Timestamp nanosecond must be between 0 and 999999999."
                )
            return checked_nanos % _NANOS_PER_MICROSECOND
    return 0


@dataclass(frozen=True, slots=True)
class ReadOnlyStaleness:
    """Immutable, hashable timestamp bound for Spanner read-only operations.

    Represents one of the five Spanner read-only timestamp bound modes:
    ``STRONG``, ``READ_TIMESTAMP``, ``MIN_READ_TIMESTAMP``,
    ``EXACT_STALENESS``, or ``MAX_STALENESS``. Stores nanosecond precision
    losslessly for both timestamps and durations while supporting SQL string
    round-trip parsing/formatting, legacy DB-API ``Connection.staleness``
    mapping conversion (``None`` maps to ``STRONG`` and ``to_dict()`` returns
    ``{}`` for ``STRONG``), and outbound conversion to ``Snapshot`` keyword
    arguments. Timezone-naive :class:`datetime.datetime` values are interpreted
    as UTC. Equality and hashing compare canonical UTC instants while
    ``to_dict()`` preserves the caller's original :class:`datetime.datetime`
    object.
    """

    mode: ReadOnlyStalenessMode
    # Excluded from comparison/hashing so equality reflects Spanner's canonical
    # UTC timestamp bound (including DST-ambiguous folds and naive UTC
    # datetimes) while ``to_dict()`` preserves the caller's datetime object.
    timestamp: Optional[datetime.datetime] = field(default=None, compare=False)
    staleness_nanos: Optional[int] = None
    # Precomputed UTC seconds and nanoseconds avoid repeated UTC conversions on
    # the hot query path, preserve sub-microsecond nanoseconds for equality and
    # hashing, and handle sub-second timezone offsets and naive datetimes
    # consistently as UTC.
    _timestamp_seconds: int = field(init=False, repr=False)
    _timestamp_nanosecond: int = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.mode, ReadOnlyStalenessMode):
            raise TypeError("mode must be a ReadOnlyStalenessMode.")

        utc_seconds = 0
        utc_nanosecond = 0
        if self.mode is ReadOnlyStalenessMode.STRONG:
            self._validate_strong()
        elif self.mode in _TIMESTAMP_MODES:
            utc_seconds, utc_nanosecond = self._validate_timestamp()
        else:
            self._validate_duration()
        object.__setattr__(self, "_timestamp_seconds", utc_seconds)
        object.__setattr__(self, "_timestamp_nanosecond", utc_nanosecond)

    def _validate_strong(self) -> None:
        """Enforce invariants for ``STRONG`` staleness."""
        if self.timestamp is not None or self.staleness_nanos is not None:
            raise ValueError(
                "STRONG staleness cannot specify a timestamp or staleness duration."
            )

    def _validate_timestamp(self) -> tuple[int, int]:
        """Enforce invariants and compute canonical UTC ``(seconds, nanosecond)``."""
        if self.staleness_nanos is not None:
            raise ValueError(f"{self.mode.value} cannot specify staleness_nanos.")
        if self.timestamp is None:
            raise ValueError(f"{self.mode.value} requires a timestamp.")
        if not isinstance(self.timestamp, datetime.datetime):
            raise TypeError("timestamp must be a datetime instance.")

        submicrosecond_nanos = _extract_submicrosecond_nanos(self.timestamp)
        try:
            utc_datetime = _to_utc_datetime(self.timestamp)
        except OverflowError:
            raise ValueError("Timestamp is outside the supported UTC range.") from None

        delta = utc_datetime - _UTC_EPOCH
        utc_seconds = delta.days * 86_400 + delta.seconds
        # Python timezone offsets have at most microsecond resolution, so the
        # sub-microsecond nanosecond remainder is invariant under UTC conversion.
        utc_nanosecond = (
            utc_datetime.microsecond * _NANOS_PER_MICROSECOND + submicrosecond_nanos
        )
        return utc_seconds, utc_nanosecond

    def _validate_duration(self) -> None:
        """Enforce invariants for duration-based staleness modes."""
        if self.timestamp is not None:
            raise ValueError(f"{self.mode.value} cannot specify a timestamp.")
        if self.staleness_nanos is None:
            raise ValueError(f"{self.mode.value} requires staleness_nanos.")

        checked_nanos = _require_strict_int(
            self.staleness_nanos, field_name="staleness_nanos"
        )
        if checked_nanos < 0:
            raise ValueError("Staleness duration cannot be negative.")
        if checked_nanos > _MAX_DURATION_NANOS:
            raise ValueError(
                "Staleness duration exceeds the maximum supported duration."
            )

    @staticmethod
    def strong() -> "ReadOnlyStaleness":
        """Return the singleton ``STRONG`` staleness bound."""
        return _STRONG_STALENESS

    @classmethod
    def of_read_timestamp(
        cls,
        timestamp: Union[datetime.datetime, timestamp_pb2.Timestamp],
    ) -> "ReadOnlyStaleness":
        """Create a ``READ_TIMESTAMP`` bound (naive datetimes default to UTC)."""
        return cls(
            mode=ReadOnlyStalenessMode.READ_TIMESTAMP,
            timestamp=_coerce_timestamp_value(timestamp),
        )

    @classmethod
    def of_min_read_timestamp(
        cls,
        timestamp: Union[datetime.datetime, timestamp_pb2.Timestamp],
    ) -> "ReadOnlyStaleness":
        """Create a ``MIN_READ_TIMESTAMP`` bound (naive datetimes default to UTC)."""
        return cls(
            mode=ReadOnlyStalenessMode.MIN_READ_TIMESTAMP,
            timestamp=_coerce_timestamp_value(timestamp),
        )

    @classmethod
    def of_exact_staleness(
        cls,
        duration: Union[datetime.timedelta, duration_pb2.Duration],
    ) -> "ReadOnlyStaleness":
        """Create an ``EXACT_STALENESS`` bound."""
        return cls(
            mode=ReadOnlyStalenessMode.EXACT_STALENESS,
            staleness_nanos=_coerce_duration_value(duration),
        )

    @classmethod
    def of_max_staleness(
        cls,
        duration: Union[datetime.timedelta, duration_pb2.Duration],
    ) -> "ReadOnlyStaleness":
        """Create a ``MAX_STALENESS`` bound."""
        return cls(
            mode=ReadOnlyStalenessMode.MAX_STALENESS,
            staleness_nanos=_coerce_duration_value(duration),
        )

    @classmethod
    def from_dict(cls, staleness: Optional[Mapping[str, Any]]) -> "ReadOnlyStaleness":
        """Validate and convert a legacy DB-API ``Connection.staleness`` mapping.

        ``None`` maps to :meth:`strong`. Non-``None`` mappings must contain
        exactly one key from ``("read_timestamp", "min_read_timestamp",
        "max_staleness", "exact_staleness")`` and no unknown keys. Timestamp
        values accept :class:`datetime.datetime`,
        :class:`google.protobuf.timestamp_pb2.Timestamp`, or a
        ``{"seconds", "nanos"}`` mapping; duration values accept
        :class:`datetime.timedelta`,
        :class:`google.protobuf.duration_pb2.Duration`, or a
        ``{"seconds", "nanos"}`` mapping.
        """
        if staleness is None:
            return cls.strong()
        if not isinstance(staleness, Mapping):
            raise TypeError("staleness must be None or a mapping.")
        if len(staleness) != 1:
            raise ValueError(_STALENESS_DICT_ERROR)

        option_name, option_value = next(iter(staleness.items()))
        if not isinstance(option_name, str):
            raise TypeError("staleness mapping keys must be strings.")
        mode = _OPTION_KEY_MODES.get(option_name)
        if mode is None:
            raise ValueError(_STALENESS_DICT_ERROR)
        if mode in _TIMESTAMP_MODES:
            return cls(
                mode=mode,
                timestamp=_coerce_timestamp(option_value, option_name=option_name),
            )
        return cls(
            mode=mode,
            staleness_nanos=_coerce_duration_nanos(
                option_value, option_name=option_name
            ),
        )

    @property
    def is_strong(self) -> bool:
        """Return ``True`` when the mode is :attr:`ReadOnlyStalenessMode.STRONG`."""
        return self.mode is ReadOnlyStalenessMode.STRONG

    @property
    def staleness_duration(self) -> Optional[duration_pb2.Duration]:
        """Return a fresh protobuf ``Duration`` for duration modes, or ``None``."""
        if self.staleness_nanos is None:
            return None
        seconds, nanos = divmod(self.staleness_nanos, _NANOS_PER_SECOND)
        return duration_pb2.Duration(seconds=seconds, nanos=nanos)

    def _timestamp_pb(self) -> timestamp_pb2.Timestamp:
        """Return a fresh protobuf ``Timestamp`` from precomputed UTC fields."""
        return timestamp_pb2.Timestamp(
            seconds=self._timestamp_seconds, nanos=self._timestamp_nanosecond
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a fresh legacy ``Connection.staleness`` dictionary representation.

        Returns ``{}`` for ``STRONG``. Protobuf and ``{"seconds", "nanos"}``
        mapping inputs normalize to :class:`datetime.datetime` for timestamps
        and :class:`datetime.timedelta` for microsecond-aligned durations (or a
        :class:`google.protobuf.duration_pb2.Duration` when sub-microsecond
        nanoseconds are present).
        """
        if self.mode is ReadOnlyStalenessMode.STRONG:
            return {}
        option_key = _MODE_OPTION_KEYS[self.mode]
        if self.staleness_nanos is not None:
            if self.staleness_nanos % _NANOS_PER_MICROSECOND == 0:
                return {
                    option_key: datetime.timedelta(
                        microseconds=self.staleness_nanos // _NANOS_PER_MICROSECOND
                    )
                }
            return {option_key: self.staleness_duration}
        return {option_key: self.timestamp}

    def to_snapshot_kwargs(self) -> dict[str, Any]:
        """Return keyword arguments for ``Snapshot(...)`` / ``database.snapshot(...)``.

        Emits protobuf ``Timestamp`` and ``Duration`` messages so ``Snapshot``
        preserves nanosecond precision, treats naive datetimes consistently as
        UTC, preserves zero-duration staleness (rather than falling back to
        ``STRONG`` when ``bool(timedelta(0))`` is ``False``), and keeps exact
        bounds across years 0001-9999.
        """
        if self.mode is ReadOnlyStalenessMode.STRONG:
            return {}
        option_key = _MODE_OPTION_KEYS[self.mode]
        if self.staleness_nanos is not None:
            return {option_key: self.staleness_duration}
        return {option_key: self._timestamp_pb()}

    def to_sql_string(self) -> str:
        """Format this staleness bound using Spanner's canonical SQL string syntax."""
        if self.mode is ReadOnlyStalenessMode.STRONG:
            return "STRONG"
        if self.staleness_nanos is not None:
            return f"{self.mode.value} {_format_duration_nanos(self.staleness_nanos)}"
        formatted_timestamp = _format_rfc3339_timestamp(
            self._timestamp_seconds, self._timestamp_nanosecond
        )
        return f"{self.mode.value} {formatted_timestamp}"

    def __reduce__(self) -> tuple[Any, ...]:
        return (
            _reconstruct_staleness,
            (
                self.mode,
                self.timestamp,
                self.staleness_nanos,
                self._timestamp_nanosecond % _NANOS_PER_MICROSECOND,
            ),
        )

    def __str__(self) -> str:
        return self.to_sql_string()


def _reconstruct_staleness(
    mode: ReadOnlyStalenessMode,
    timestamp: Optional[datetime.datetime],
    staleness_nanos: Optional[int],
    submicrosecond_nanos: int,
) -> ReadOnlyStaleness:
    """Reconstruct ``ReadOnlyStaleness`` on copy/unpickle without losing nanoseconds.

    Neither ``proto.datetime_helpers.DatetimeWithNanoseconds`` nor
    ``google.api_core.datetime_helpers.DatetimeWithNanoseconds`` overrides
    ``datetime.__reduce__``, so standard copy/pickle drops ``_nanosecond``.
    """
    if mode is ReadOnlyStalenessMode.STRONG:
        return _STRONG_STALENESS
    if isinstance(timestamp, (DatetimeWithNanoseconds, ApiCoreDatetimeWithNanoseconds)):
        timestamp = type(timestamp)(
            timestamp.year,
            timestamp.month,
            timestamp.day,
            timestamp.hour,
            timestamp.minute,
            timestamp.second,
            nanosecond=(
                timestamp.microsecond * _NANOS_PER_MICROSECOND + submicrosecond_nanos
            ),
            tzinfo=timestamp.tzinfo,
            fold=timestamp.fold,
        )
    return ReadOnlyStaleness(
        mode=mode, timestamp=timestamp, staleness_nanos=staleness_nanos
    )


_STRONG_STALENESS = ReadOnlyStaleness(mode=ReadOnlyStalenessMode.STRONG)


def convert_read_only_staleness(raw_value: str) -> ReadOnlyStaleness:
    """Parse a SQL ``READ_ONLY_STALENESS`` string into a :class:`ReadOnlyStaleness`.

    Supported forms (case-insensitive):
    - ``STRONG``
    - ``EXACT_STALENESS <n>(s|ms|us|ns)``
    - ``MAX_STALENESS <n>(s|ms|us|ns)``
    - ``READ_TIMESTAMP <rfc3339>``
    - ``MIN_READ_TIMESTAMP <rfc3339>``
    """
    checked_value = _require_string(raw_value, value_label="read-only staleness")
    parts = _split_ascii_whitespace(checked_value)
    if not parts:
        raise _invalid_value_error(
            "read-only staleness",
            checked_value,
            expected=_EXPECTED_STALENESS_FORMAT,
        )

    mode = ReadOnlyStalenessMode.__members__.get(parts[0].upper())
    if mode is None:
        raise _invalid_value_error(
            "read-only staleness",
            checked_value,
            expected=_EXPECTED_STALENESS_FORMAT,
        )
    if mode is ReadOnlyStalenessMode.STRONG:
        if len(parts) != 1:
            raise _invalid_value_error(
                "read-only staleness",
                checked_value,
                expected="STRONG with no additional arguments",
            )
        return ReadOnlyStaleness.strong()

    if len(parts) != 2:
        raise _invalid_value_error(
            "read-only staleness",
            checked_value,
            expected=_EXPECTED_STALENESS_FORMAT,
        )

    argument = parts[1]
    if mode in _DURATION_MODES:
        nanos = _parse_duration_nanos(
            argument,
            allow_bare_millis=False,
            value_label="read-only staleness",
            error_raw_value=checked_value,
        )
        return ReadOnlyStaleness(mode=mode, staleness_nanos=nanos)
    parsed_timestamp = _parse_rfc3339_timestamp(argument, full_raw_value=checked_value)
    return ReadOnlyStaleness(mode=mode, timestamp=parsed_timestamp)


__all__ = [
    "ReadOnlyStaleness",
    "ReadOnlyStalenessMode",
    "convert_read_only_staleness",
]
