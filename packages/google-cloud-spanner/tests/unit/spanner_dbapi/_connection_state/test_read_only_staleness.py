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

"""Unit tests for ReadOnlyStaleness value object and SQL staleness parser."""

import copy
import datetime
import pickle
import time
from collections.abc import Callable, Mapping
from dataclasses import FrozenInstanceError
from types import MappingProxyType
from typing import Any, Optional

import pytest
from google.api_core.datetime_helpers import (
    DatetimeWithNanoseconds as ApiCoreDatetimeWithNanoseconds,
)
from google.protobuf import duration_pb2, timestamp_pb2
from proto.datetime_helpers import (
    DatetimeWithNanoseconds as ProtoDatetimeWithNanoseconds,
)

from google.cloud.spanner_dbapi._connection_state.read_only_staleness import (
    ReadOnlyStaleness,
    ReadOnlyStalenessMode,
    _has_rfc3339_datetime_shape,
    _normalize_rfc3339_timezone,
    _parse_rfc3339_fraction,
    _parse_rfc3339_timestamp,
    convert_read_only_staleness,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_v1.snapshot import Snapshot
from google.cloud.spanner_v1.types.transaction import TransactionOptions

_DISALLOWED_CONTROL_WHITESPACE = ("\v", "\f", "\x1c", "\x1d", "\x1e", "\x1f")


class _NaiveTzInfo(datetime.tzinfo):
    """A tzinfo subclass whose utcoffset returns None (treated as naive)."""

    def utcoffset(self, date_time: Optional[datetime.datetime]) -> None:
        return None


class _DstFoldTzInfo(datetime.tzinfo):
    """Hermetic PEP 495 timezone modeling a fall-back transition (+02:00 -> +01:00)."""

    def utcoffset(self, date_time: Optional[datetime.datetime]) -> datetime.timedelta:
        if date_time is not None and date_time.fold:
            return datetime.timedelta(hours=1)
        return datetime.timedelta(hours=2)


class _OverflowNanosecondProtoDatetime(ProtoDatetimeWithNanoseconds):
    """Subclass returning an out-of-range nanosecond value for bounds testing."""

    @property
    def nanosecond(self) -> int:
        return 1_000_000_000


class _PandasLikeNanosecondDatetime(datetime.datetime):
    """Datetime subclass mimicking pandas.Timestamp's 0-999 nanosecond remainder."""

    nanosecond: int = 0

    def __new__(
        cls,
        year: int,
        month: int,
        day: int,
        hour: int = 0,
        minute: int = 0,
        second: int = 0,
        microsecond: int = 0,
        tzinfo: Optional[datetime.tzinfo] = None,
        *,
        nanosecond: int = 0,
    ) -> "_PandasLikeNanosecondDatetime":
        instance = super().__new__(
            cls, year, month, day, hour, minute, second, microsecond, tzinfo=tzinfo
        )
        instance.nanosecond = nanosecond
        return instance


class _StubSession:
    """Minimal session stub for verifying Snapshot transaction options."""

    def __init__(self) -> None:
        self._database = None


class TestLinearTimeGuarantees:
    @pytest.mark.parametrize(
        "raw_value",
        [
            pytest.param("READ_TIMESTAMP " + ("a" * 50_000), id="long_timestamp"),
            pytest.param("EXACT_STALENESS " + ("9" * 50_000) + "s", id="long_duration"),
        ],
    )
    def test_long_malformed_input_fails_cleanly_and_truncates_error(
        self, raw_value: str
    ) -> None:
        with pytest.raises(
            ProgrammingError, match="Invalid read-only staleness"
        ) as exception_info:
            convert_read_only_staleness(raw_value)
        message = str(exception_info.value)
        assert "truncated" in message
        assert len(message) < 300

    def test_large_whitespace_input_handled_cleanly(self) -> None:
        staleness = convert_read_only_staleness(
            "EXACT_STALENESS" + (" " * 200_000) + "10s"
        )
        assert staleness == ReadOnlyStaleness.of_exact_staleness(
            datetime.timedelta(seconds=10)
        )
        with pytest.raises(ProgrammingError, match="Invalid read-only staleness value"):
            convert_read_only_staleness(" " * 200_000)


class TestRfc3339Helpers:
    @pytest.mark.parametrize(
        ("raw_timestamp", "expected"),
        [
            ("2018-03-01T10:11:12Z", True),
            ("2018-03-01t10:11:12z", True),
            ("2018-03-01T10:11:12.123456789+02:00", True),
            ("2018-03-01T10:11:12", False),
            ("2018-03-01T10:11:12.123456789+02:000", False),
            ("2018/03-01T10:11:12Z", False),
            ("2018-03/01T10:11:12Z", False),
            ("2018-W09-4T10:11:12Z", False),
            ("2018-03-01X10:11:12Z", False),
            ("2018-03-01 10:11:12Z", False),
            ("2018-03-01T10-11:12Z", False),
            ("2018-03-01T10:11-12Z", False),
            ("2018-03-01T101112.0Z", False),
            ("2018-03-01T24:00:00Z", False),
            ("2018-03-01T10:11:12.١Z", False),
            ("2018-03-01T10:11:12+٠٢:٠٠", False),
        ],
    )
    def test_has_rfc3339_datetime_shape(
        self, raw_timestamp: str, expected: bool
    ) -> None:
        assert _has_rfc3339_datetime_shape(raw_timestamp) is expected

    @pytest.mark.parametrize(
        ("raw_timestamp", "expected_nanos", "expected_end"),
        [
            ("2018-03-01T10:11:12Z", 0, 19),
            ("2018-03-01T10:11:12.5Z", 500_000_000, 21),
            ("2018-03-01T10:11:12.123456789+02:00", 123_456_789, 29),
        ],
    )
    def test_parse_rfc3339_fraction_valid(
        self, raw_timestamp: str, expected_nanos: int, expected_end: int
    ) -> None:
        assert _parse_rfc3339_fraction(raw_timestamp, 19) == (
            expected_nanos,
            expected_end,
        )

    @pytest.mark.parametrize(
        "raw_timestamp",
        [
            "2018-03-01T10:11:12.Z",
            "2018-03-01T10:11:12.1234567890Z",
        ],
    )
    def test_parse_rfc3339_fraction_invalid(self, raw_timestamp: str) -> None:
        with pytest.raises(ValueError, match="Invalid RFC 3339 fractional seconds"):
            _parse_rfc3339_fraction(raw_timestamp, 19)

    @pytest.mark.parametrize(
        ("timezone_part", "expected"),
        [
            ("Z", "+00:00"),
            ("z", "+00:00"),
            ("+00:00", "+00:00"),
            ("-00:00", "-00:00"),
            ("+02:30", "+02:30"),
            ("-05:45", "-05:45"),
            ("+23:59", "+23:59"),
            ("-23:59", "-23:59"),
        ],
    )
    def test_normalize_rfc3339_timezone_valid(
        self, timezone_part: str, expected: str
    ) -> None:
        assert _normalize_rfc3339_timezone(timezone_part) == expected

    @pytest.mark.parametrize(
        ("timezone_part", "match_pattern"),
        [
            ("", "Invalid RFC 3339 timezone suffix"),
            ("+02:0", "Invalid RFC 3339 timezone suffix"),
            ("+02:000", "Invalid RFC 3339 timezone suffix"),
            ("+0200", "Invalid RFC 3339 timezone suffix"),
            ("+02:00:00", "Invalid RFC 3339 timezone suffix"),
            ("*02:00", "Invalid RFC 3339 timezone suffix"),
            (",12345", "Invalid RFC 3339 timezone suffix"),
            ("+02-00", "Invalid RFC 3339 timezone suffix"),
            ("+ab:00", "Invalid RFC 3339 timezone suffix"),
            ("+a2:00", "Invalid RFC 3339 timezone suffix"),
            ("+2a:00", "Invalid RFC 3339 timezone suffix"),
            ("+02:ab", "Invalid RFC 3339 timezone suffix"),
            ("+02:a0", "Invalid RFC 3339 timezone suffix"),
            ("+02:0a", "Invalid RFC 3339 timezone suffix"),
            ("+ 2:00", "Invalid RFC 3339 timezone suffix"),
            ("+02: 0", "Invalid RFC 3339 timezone suffix"),
            ("+24:00", "RFC 3339 timezone offset out of range"),
            ("-24:00", "RFC 3339 timezone offset out of range"),
            ("+00:60", "RFC 3339 timezone offset out of range"),
            ("+01:60", "RFC 3339 timezone offset out of range"),
            ("-01:60", "RFC 3339 timezone offset out of range"),
        ],
    )
    def test_normalize_rfc3339_timezone_invalid(
        self, timezone_part: str, match_pattern: str
    ) -> None:
        with pytest.raises(ValueError, match=match_pattern):
            _normalize_rfc3339_timezone(timezone_part)

    @pytest.mark.parametrize(
        "raw_timestamp",
        [
            "2018-03-01T10:11:12.١Z",
            "2018-03-01T10:11:12+٠٢:٠٠",
        ],
    )
    def test_parse_rfc3339_timestamp_rejects_non_ascii_directly(
        self, raw_timestamp: str
    ) -> None:
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid read-only staleness value: .*Expected an RFC 3339 timestamp\.",
        ):
            _parse_rfc3339_timestamp(
                raw_timestamp,
                full_raw_value=f"READ_TIMESTAMP {raw_timestamp}",
            )


class TestReadOnlyStalenessSqlConversion:
    @pytest.mark.parametrize("raw_value", ["STRONG", "strong", "  Strong \t\r\n "])
    def test_strong(self, raw_value: str) -> None:
        staleness = convert_read_only_staleness(raw_value)
        assert staleness is ReadOnlyStaleness.strong()
        assert staleness.mode is ReadOnlyStalenessMode.STRONG
        assert staleness.is_strong is True
        assert staleness.timestamp is None
        assert staleness.staleness_nanos is None
        assert staleness.staleness_duration is None
        assert staleness.to_dict() == {}
        assert staleness.to_snapshot_kwargs() == {}
        assert staleness.to_sql_string() == "STRONG"
        assert str(staleness) == "STRONG"

    @pytest.mark.parametrize(
        ("raw_value", "expected_mode", "expected_nanos", "expected_sql"),
        [
            (
                "EXACT_STALENESS 0s",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                0,
                "EXACT_STALENESS 0s",
            ),
            (
                "exact_staleness   10s",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                10_000_000_000,
                "EXACT_STALENESS 10s",
            ),
            (
                "EXACT_STALENESS\t1000ms",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                1_000_000_000,
                "EXACT_STALENESS 1s",
            ),
            (
                "EXACT_STALENESS 1001ms",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                1_001_000_000,
                "EXACT_STALENESS 1001ms",
            ),
            (
                "MAX_STALENESS 1000ns",
                ReadOnlyStalenessMode.MAX_STALENESS,
                1_000,
                "MAX_STALENESS 1us",
            ),
            (
                "max_staleness 100000ns",
                ReadOnlyStalenessMode.MAX_STALENESS,
                100_000,
                "MAX_STALENESS 100us",
            ),
            (
                "MAX_STALENESS 10ns",
                ReadOnlyStalenessMode.MAX_STALENESS,
                10,
                "MAX_STALENESS 10ns",
            ),
            (
                "MAX_STALENESS 999999NS",
                ReadOnlyStalenessMode.MAX_STALENESS,
                999_999,
                "MAX_STALENESS 999999ns",
            ),
            (
                "MAX_STALENESS 1000000000ns",
                ReadOnlyStalenessMode.MAX_STALENESS,
                1_000_000_000,
                "MAX_STALENESS 1s",
            ),
            (
                "EXACT_STALENESS 1000000001ns",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                1_000_000_001,
                "EXACT_STALENESS 1000000001ns",
            ),
            (
                "EXACT_STALENESS 1000001us",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                1_000_001_000,
                "EXACT_STALENESS 1000001us",
            ),
            (
                "EXACT_STALENESS 250US",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                250_000,
                "EXACT_STALENESS 250us",
            ),
            (
                "EXACT_STALENESS\r\n10s",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                10_000_000_000,
                "EXACT_STALENESS 10s",
            ),
            (
                "EXACT_STALENESS 0000000000000000000010s",
                ReadOnlyStalenessMode.EXACT_STALENESS,
                10_000_000_000,
                "EXACT_STALENESS 10s",
            ),
            (
                "MAX_STALENESS 9223372036854775807ns",
                ReadOnlyStalenessMode.MAX_STALENESS,
                9_223_372_036_854_775_807,
                "MAX_STALENESS 9223372036854775807ns",
            ),
            (
                "MAX_STALENESS 9223372036854775808ns",
                ReadOnlyStalenessMode.MAX_STALENESS,
                9_223_372_036_854_775_808,
                "MAX_STALENESS 9223372036854775808ns",
            ),
            (
                "MAX_STALENESS 315575999999999999999ns",
                ReadOnlyStalenessMode.MAX_STALENESS,
                315_575_999_999_999_999_999,
                "MAX_STALENESS 315575999999999999999ns",
            ),
            (
                "MAX_STALENESS 315576000000s",
                ReadOnlyStalenessMode.MAX_STALENESS,
                315_576_000_000_000_000_000,
                "MAX_STALENESS 315576000000s",
            ),
        ],
    )
    def test_duration_modes_and_canonical_formatting(
        self,
        raw_value: str,
        expected_mode: ReadOnlyStalenessMode,
        expected_nanos: int,
        expected_sql: str,
    ) -> None:
        staleness = convert_read_only_staleness(raw_value)
        assert staleness.mode is expected_mode
        assert staleness.is_strong is False
        assert staleness.timestamp is None
        assert staleness.staleness_nanos == expected_nanos
        assert staleness.to_sql_string() == expected_sql
        assert convert_read_only_staleness(staleness.to_sql_string()) == staleness

    @pytest.mark.parametrize(
        ("rfc3339_text", "expected_seconds", "expected_nanos", "expected_canonical"),
        [
            (
                "2018-03-01T10:11:12.999Z",
                1519899072,
                999_000_000,
                "2018-03-01T10:11:12.999Z",
            ),
            (
                "2018-10-28T02:00:00+02:00",
                1540684800,
                0,
                "2018-10-28T00:00:00Z",
            ),
            (
                "2018-10-28T03:00:00+01:00",
                1540692000,
                0,
                "2018-10-28T02:00:00Z",
            ),
            (
                "2018-01-01T00:00:00.000000001Z",
                1514764800,
                1,
                "2018-01-01T00:00:00.000000001Z",
            ),
            (
                "2018-10-28T02:00:00Z",
                1540692000,
                0,
                "2018-10-28T02:00:00Z",
            ),
            (
                "2018-12-31T23:59:59.999999999Z",
                1546300799,
                999_999_999,
                "2018-12-31T23:59:59.999999999Z",
            ),
            (
                "2018-03-01T10:11:12.9999Z",
                1519899072,
                999_900_000,
                "2018-03-01T10:11:12.9999Z",
            ),
            (
                "2018-03-01T10:11:12.000000001Z",
                1519899072,
                1,
                "2018-03-01T10:11:12.000000001Z",
            ),
            (
                "2018-03-01T10:11:12.100000000Z",
                1519899072,
                100_000_000,
                "2018-03-01T10:11:12.1Z",
            ),
            (
                "2018-03-01T10:11:12.100000001Z",
                1519899072,
                100_000_001,
                "2018-03-01T10:11:12.100000001Z",
            ),
            (
                "2018-03-01T10:11:12-10:00",
                1519935072,
                0,
                "2018-03-01T20:11:12Z",
            ),
            (
                "2018-03-01T10:11:12.999999999Z",
                1519899072,
                999_999_999,
                "2018-03-01T10:11:12.999999999Z",
            ),
            (
                "2018-03-01T10:11:12-12:00",
                1519942272,
                0,
                "2018-03-01T22:11:12Z",
            ),
            (
                "2018-03-01T10:11:12.123456789Z",
                1519899072,
                123_456_789,
                "2018-03-01T10:11:12.123456789Z",
            ),
            (
                "2018-03-01T10:11:12.0Z",
                1519899072,
                0,
                "2018-03-01T10:11:12Z",
            ),
            (
                "2018-03-01T10:11:12.000000000Z",
                1519899072,
                0,
                "2018-03-01T10:11:12Z",
            ),
            (
                "2018-03-01T10:11:12.5Z",
                1519899072,
                500_000_000,
                "2018-03-01T10:11:12.5Z",
            ),
            (
                "2018-03-01t10:11:12.1000z",
                1519899072,
                100_000_000,
                "2018-03-01T10:11:12.1Z",
            ),
            (
                "2018-03-01T10:11:12z",
                1519899072,
                0,
                "2018-03-01T10:11:12Z",
            ),
            (
                "2018-03-01t10:11:12+02:00",
                1519891872,
                0,
                "2018-03-01T08:11:12Z",
            ),
            (
                "2018-03-01T10:11:12.123456789+02:00",
                1519891872,
                123_456_789,
                "2018-03-01T08:11:12.123456789Z",
            ),
            (
                "2018-03-01T10:11:12.123456789+23:59",
                1519812732,
                123_456_789,
                "2018-02-28T10:12:12.123456789Z",
            ),
            (
                "2018-03-01T10:11:12.123456789-23:59",
                1519985412,
                123_456_789,
                "2018-03-02T10:10:12.123456789Z",
            ),
            (
                "2018-03-01T10:11:12+00:00",
                1519899072,
                0,
                "2018-03-01T10:11:12Z",
            ),
            (
                "2018-03-01T10:11:12-00:00",
                1519899072,
                0,
                "2018-03-01T10:11:12Z",
            ),
            (
                "2020-02-29T12:30:45Z",
                1582979445,
                0,
                "2020-02-29T12:30:45Z",
            ),
            (
                "0001-01-01T01:00:00+01:00",
                -62_135_596_800,
                0,
                "0001-01-01T00:00:00Z",
            ),
            (
                "9999-12-31T22:59:59.999999999-01:00",
                253_402_300_799,
                999_999_999,
                "9999-12-31T23:59:59.999999999Z",
            ),
        ],
    )
    @pytest.mark.parametrize(
        ("keyword", "expected_mode"),
        [
            ("READ_TIMESTAMP", ReadOnlyStalenessMode.READ_TIMESTAMP),
            ("min_read_timestamp", ReadOnlyStalenessMode.MIN_READ_TIMESTAMP),
        ],
    )
    def test_timestamp_modes_rfc3339(
        self,
        keyword: str,
        expected_mode: ReadOnlyStalenessMode,
        rfc3339_text: str,
        expected_seconds: int,
        expected_nanos: int,
        expected_canonical: str,
    ) -> None:
        staleness = convert_read_only_staleness(f"  {keyword}   {rfc3339_text}  ")
        assert staleness.mode is expected_mode
        assert staleness.timestamp is not None
        assert staleness.staleness_nanos is None

        expected_option_key = (
            "read_timestamp"
            if expected_mode is ReadOnlyStalenessMode.READ_TIMESTAMP
            else "min_read_timestamp"
        )
        assert staleness.to_snapshot_kwargs() == {
            expected_option_key: timestamp_pb2.Timestamp(
                seconds=expected_seconds, nanos=expected_nanos
            )
        }
        assert (
            staleness.to_sql_string() == f"{expected_mode.value} {expected_canonical}"
        )
        assert convert_read_only_staleness(staleness.to_sql_string()) == staleness

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "STRONG 10s",
            "UNKNOWN_MODE 10s",
            "EXACT_STALENESS",
            "MAX_STALENESS",
            "READ_TIMESTAMP",
            "MIN_READ_TIMESTAMP",
            "EXACT_STALENESS 10 s",
            "EXACT_STALENESS 10s extra",
            "READ_TIMESTAMP 2018-03-01 10:11:12Z",
            "READ_TIMESTAMP 2018-03-01T10:11:12Z extra",
            "STRONG\x00",
            "STRONG\u00a0",
            "\u00a0STRONG",
            *(
                f"{control}STRONG{control}"
                for control in _DISALLOWED_CONTROL_WHITESPACE
            ),
            *(
                f"EXACT_STALENESS{control}10s"
                for control in _DISALLOWED_CONTROL_WHITESPACE
            ),
            "EXACT_STALENESS ١٠s",
        ],
    )
    def test_invalid_mode_and_syntax(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError, match="Invalid read-only staleness value"
        ) as exception_info:
            convert_read_only_staleness(raw_value)
        assert repr(raw_value) in str(exception_info.value)

    @pytest.mark.parametrize(
        "raw_value",
        [
            "EXACT_STALENESS 10",
            "MAX_STALENESS 10",
            "EXACT_STALENESS -5s",
            "EXACT_STALENESS -0s",
            "MAX_STALENESS +0s",
            "MAX_STALENESS 5m",
            "EXACT_STALENESS 315576000001s",
            "MAX_STALENESS 315576000000000000001ns",
        ],
    )
    def test_invalid_duration_arguments(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError, match="Invalid read-only staleness value"
        ) as exception_info:
            convert_read_only_staleness(raw_value)
        message = str(exception_info.value)
        assert repr(raw_value) in message
        assert "bare milliseconds" not in message

    @pytest.mark.parametrize(
        "raw_value",
        [
            "READ_TIMESTAMP 2018-03-01",
            "READ_TIMESTAMP 2018-03-01T10:11:12",
            "READ_TIMESTAMP 2018-03-01X10:11:12Z",
            "READ_TIMESTAMP 2018-03-01_10:11:12Z",
            "READ_TIMESTAMP 2018/03/01T10:11:12Z",
            "READ_TIMESTAMP 2018/03-01T10:11:12Z",
            "READ_TIMESTAMP 2018-03/01T10:11:12Z",
            "READ_TIMESTAMP 2018-W09-4T10:11:12Z",
            "READ_TIMESTAMP 2018-03-01T10-11-12Z",
            "READ_TIMESTAMP 2018-03-01T10-11:12Z",
            "READ_TIMESTAMP 2018-03-01T10:11-12Z",
            "READ_TIMESTAMP 2018-03-01T101112.0Z",
            "READ_TIMESTAMP 2018-03-01T10:11:12,12345",
            "READ_TIMESTAMP 2018-03-01T10:11:12,5Z",
            "READ_TIMESTAMP abcd-03-01T10:11:12Z",
            "READ_TIMESTAMP 2018-ab-01T10:11:12Z",
            "READ_TIMESTAMP 2018-03-abT10:11:12Z",
            "READ_TIMESTAMP 2018-03-01Tab:11:12Z",
            "READ_TIMESTAMP 2018-03-01T10:ab:12Z",
            "READ_TIMESTAMP 2018-03-01T10:11:abZ",
            "READ_TIMESTAMP 2018-03-01T10:11:12.",
            "READ_TIMESTAMP 2018-03-01T10:11:12.Z",
            "READ_TIMESTAMP 2018-03-01T10:11:12.1234567890Z",
            "READ_TIMESTAMP 2018-03-01T10:11:12.123",
            "READ_TIMESTAMP 2018-03-01T10:11:12+24:00",
            "READ_TIMESTAMP 2018-03-01T10:11:12-24:00",
            "READ_TIMESTAMP 2018-03-01T10:11:12+00:60",
            "READ_TIMESTAMP 2018-03-01T10:11:12+01:60",
            "READ_TIMESTAMP 2018-03-01T10:11:12-01:60",
            "READ_TIMESTAMP 2018-03-01T10:11:12+0100",
            "READ_TIMESTAMP 2018-03-01T10:11:12+02:0",
            "READ_TIMESTAMP 2018-03-01T10:11:12+02:000",
            "READ_TIMESTAMP 2018-03-01T10:11:12+02:00:00",
            "READ_TIMESTAMP 2018-03-01T10:11:12*02:00",
            "READ_TIMESTAMP 2018-03-01T10:11:12+02-00",
            "READ_TIMESTAMP 2018-03-01T10:11:12+ab:00",
            "READ_TIMESTAMP 2018-03-01T10:11:12+02:ab",
            "READ_TIMESTAMP 2018-03-01T10:11:12UTC",
            "READ_TIMESTAMP 2018-02-29T10:11:12Z",
            "READ_TIMESTAMP 2018-13-01T10:11:12Z",
            "READ_TIMESTAMP 2018-03-01T24:00:00Z",
            "READ_TIMESTAMP 2018-03-01T10:11:60Z",
            "READ_TIMESTAMP 0000-01-01T00:00:00Z",
            "READ_TIMESTAMP 0001-01-01T00:00:00+00:01",
            "READ_TIMESTAMP 0001-01-01T00:00:00+02:00",
            "READ_TIMESTAMP 9999-12-31T23:59:59-00:01",
            "READ_TIMESTAMP 9999-12-31T23:00:00-02:00",
            "MIN_READ_TIMESTAMP 2018-03-01T10:11:12.123456789+02:00extra",
        ],
    )
    def test_invalid_timestamp_arguments(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid read-only staleness value: .*Expected an RFC 3339 timestamp\.",
        ) as exception_info:
            convert_read_only_staleness(raw_value)
        assert repr(raw_value) in str(exception_info.value)

    @pytest.mark.parametrize(
        "bad_input",
        [
            {"max_staleness": datetime.timedelta(seconds=5)},
            None,
            123,
            ReadOnlyStaleness.strong(),
        ],
    )
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError,
            match="Expected a string value for read-only staleness conversion",
        ):
            convert_read_only_staleness(bad_input)


class TestReadOnlyStalenessValueSemantics:
    def test_is_immutable(self) -> None:
        staleness = ReadOnlyStaleness.strong()
        with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
            staleness.mode = ReadOnlyStalenessMode.MAX_STALENESS  # type: ignore[misc]

    def test_repr_excludes_internal_fields(self) -> None:
        rendered = repr(ReadOnlyStaleness.strong())
        assert "_timestamp_seconds" not in rendered
        assert "_timestamp_nanosecond" not in rendered

    @pytest.mark.parametrize(
        ("left", "right"),
        [
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    datetime.datetime(
                        2021, 9, 21, 10, 0, 0, tzinfo=datetime.timezone.utc
                    )
                ),
                ReadOnlyStaleness.of_min_read_timestamp(
                    datetime.datetime(
                        2021, 9, 21, 10, 0, 0, tzinfo=datetime.timezone.utc
                    )
                ),
                id="read_timestamp_vs_min_read_timestamp",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(seconds=5)),
                ReadOnlyStaleness.of_max_staleness(datetime.timedelta(seconds=5)),
                id="exact_staleness_vs_max_staleness",
            ),
            pytest.param(
                ReadOnlyStaleness.strong(),
                ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(0)),
                id="strong_vs_zero_exact_staleness",
            ),
            pytest.param(
                ReadOnlyStaleness.strong(),
                "STRONG",
                id="staleness_vs_string",
            ),
        ],
    )
    def test_cross_mode_inequality(self, left: ReadOnlyStaleness, right: Any) -> None:
        assert left != right

    def test_nanosecond_equality_and_hashing(self) -> None:
        first = convert_read_only_staleness(
            "READ_TIMESTAMP 2018-03-01T10:11:12.000000001Z"
        )
        second = convert_read_only_staleness(
            "READ_TIMESTAMP 2018-03-01T10:11:12.000000002Z"
        )
        same_as_first = convert_read_only_staleness(
            "READ_TIMESTAMP 2018-03-01T10:11:12.000000001Z"
        )
        assert first != second
        assert first == same_as_first
        assert hash(first) == hash(same_as_first)
        assert len({first, second, same_as_first}) == 2

    def test_equivalent_utc_offsets_compare_equal_and_share_hash(self) -> None:
        with_offset = ReadOnlyStaleness.of_read_timestamp(
            datetime.datetime(
                2018,
                10,
                28,
                2,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(hours=2)),
            )
        )
        utc_bound = convert_read_only_staleness("READ_TIMESTAMP 2018-10-28T00:00:00Z")
        assert with_offset == utc_bound
        assert hash(with_offset) == hash(utc_bound)
        assert with_offset.to_sql_string() == "READ_TIMESTAMP 2018-10-28T00:00:00Z"

    @pytest.mark.parametrize(
        ("timestamp", "expected_seconds", "expected_nanos", "expected_sql"),
        [
            pytest.param(
                datetime.datetime(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    500,
                    tzinfo=datetime.timezone(
                        datetime.timedelta(hours=1, microseconds=500)
                    ),
                ),
                1632214800,
                0,
                "READ_TIMESTAMP 2021-09-21T09:00:00Z",
                id="subsecond_offset_cancels_microseconds",
            ),
            pytest.param(
                ApiCoreDatetimeWithNanoseconds(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    nanosecond=500_007,
                    tzinfo=datetime.timezone(
                        datetime.timedelta(hours=1, microseconds=500)
                    ),
                ),
                1632214800,
                7,
                "READ_TIMESTAMP 2021-09-21T09:00:00.000000007Z",
                id="subsecond_offset_preserves_submicro_nanos",
            ),
            pytest.param(
                ApiCoreDatetimeWithNanoseconds(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    nanosecond=500_123,
                    tzinfo=datetime.timezone(
                        datetime.timedelta(hours=1, microseconds=999)
                    ),
                ),
                1632214799,
                999_501_123,
                "READ_TIMESTAMP 2021-09-21T08:59:59.999501123Z",
                id="subsecond_offset_borrows_across_second_boundary",
            ),
        ],
    )
    def test_subsecond_timezone_offset_normalizes_utc_nanoseconds(
        self,
        timestamp: datetime.datetime,
        expected_seconds: int,
        expected_nanos: int,
        expected_sql: str,
    ) -> None:
        staleness = ReadOnlyStaleness.of_read_timestamp(timestamp)
        assert staleness.to_sql_string() == expected_sql
        assert staleness.to_snapshot_kwargs() == {
            "read_timestamp": timestamp_pb2.Timestamp(
                seconds=expected_seconds, nanos=expected_nanos
            )
        }
        equivalent_utc = convert_read_only_staleness(expected_sql)
        assert staleness == equivalent_utc
        assert hash(staleness) == hash(equivalent_utc)

    def test_dst_ambiguous_folds_round_trip_and_compare_canonically(
        self,
    ) -> None:
        dst_timezone = _DstFoldTzInfo()
        fold_zero = datetime.datetime(
            2023, 10, 29, 2, 30, 0, fold=0, tzinfo=dst_timezone
        )
        fold_one = datetime.datetime(
            2023, 10, 29, 2, 30, 0, fold=1, tzinfo=dst_timezone
        )

        staleness_fold_zero = ReadOnlyStaleness.of_read_timestamp(fold_zero)
        staleness_fold_one = ReadOnlyStaleness.of_read_timestamp(fold_one)
        utc_fold_zero = convert_read_only_staleness(staleness_fold_zero.to_sql_string())
        utc_fold_one = convert_read_only_staleness(staleness_fold_one.to_sql_string())

        assert (
            staleness_fold_zero.to_sql_string() == "READ_TIMESTAMP 2023-10-29T00:30:00Z"
        )
        assert (
            staleness_fold_one.to_sql_string() == "READ_TIMESTAMP 2023-10-29T01:30:00Z"
        )
        assert staleness_fold_zero != staleness_fold_one
        assert staleness_fold_zero == utc_fold_zero
        assert hash(staleness_fold_zero) == hash(utc_fold_zero)
        assert staleness_fold_one == utc_fold_one
        assert hash(staleness_fold_one) == hash(utc_fold_one)

    def test_naive_datetime_preserved_and_compares_equal_to_utc(self) -> None:
        naive_timestamp = datetime.datetime(2021, 9, 21, 10, 0, 0)
        utc_timestamp = datetime.datetime(
            2021, 9, 21, 10, 0, 0, tzinfo=datetime.timezone.utc
        )
        later_timestamp = datetime.datetime(
            2021, 9, 21, 10, 0, 1, tzinfo=datetime.timezone.utc
        )
        naive_staleness = ReadOnlyStaleness.of_read_timestamp(naive_timestamp)
        utc_staleness = ReadOnlyStaleness.of_read_timestamp(utc_timestamp)
        later_staleness = ReadOnlyStaleness.of_read_timestamp(later_timestamp)

        assert naive_staleness == utc_staleness
        assert hash(naive_staleness) == hash(utc_staleness)
        assert naive_staleness != later_staleness
        assert naive_staleness.to_dict() == {"read_timestamp": naive_timestamp}
        assert naive_staleness.to_snapshot_kwargs() == {
            "read_timestamp": timestamp_pb2.Timestamp(seconds=1632218400, nanos=0)
        }
        assert naive_staleness.to_sql_string() == "READ_TIMESTAMP 2021-09-21T10:00:00Z"
        assert (
            convert_read_only_staleness(naive_staleness.to_sql_string())
            == naive_staleness
        )
        assert (
            naive_staleness.to_snapshot_kwargs() == utc_staleness.to_snapshot_kwargs()
        )

    def test_naive_custom_tzinfo_treated_as_utc(self) -> None:
        timestamp = datetime.datetime(2021, 9, 21, 10, 0, 0, tzinfo=_NaiveTzInfo())
        staleness = ReadOnlyStaleness.of_read_timestamp(timestamp)
        assert staleness.to_sql_string() == "READ_TIMESTAMP 2021-09-21T10:00:00Z"
        assert staleness.to_snapshot_kwargs() == {
            "read_timestamp": timestamp_pb2.Timestamp(seconds=1632218400, nanos=0)
        }

    @pytest.mark.skipif(not hasattr(time, "tzset"), reason="time.tzset requires POSIX")
    def test_naive_datetimes_treated_as_utc_under_non_utc_host_timezone(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("TZ", "America/New_York")
        time.tzset()
        try:
            plain_naive = datetime.datetime(2021, 9, 21, 10, 0, 0)
            custom_naive = datetime.datetime(
                2021, 9, 21, 10, 0, 0, tzinfo=_NaiveTzInfo()
            )
            for timestamp in (plain_naive, custom_naive):
                staleness = ReadOnlyStaleness.of_read_timestamp(timestamp)
                assert (
                    staleness.to_sql_string() == "READ_TIMESTAMP 2021-09-21T10:00:00Z"
                )
                assert staleness.to_snapshot_kwargs() == {
                    "read_timestamp": timestamp_pb2.Timestamp(
                        seconds=1632218400, nanos=0
                    )
                }
        finally:
            monkeypatch.undo()
            time.tzset()

    @pytest.mark.parametrize(
        ("factory", "timestamp", "expected_dict_key", "expected_sql", "expected_nanos"),
        [
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                datetime.datetime(
                    2021, 9, 21, 10, 0, 0, 123456, tzinfo=datetime.timezone.utc
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00.123456Z",
                123_456_000,
                id="plain_datetime_with_microseconds",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ApiCoreDatetimeWithNanoseconds(
                    2018,
                    3,
                    1,
                    10,
                    11,
                    12,
                    nanosecond=123_456_789,
                    tzinfo=datetime.timezone.utc,
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z",
                123_456_789,
                id="api_core_submicrosecond",
            ),
            pytest.param(
                ReadOnlyStaleness.of_min_read_timestamp,
                ApiCoreDatetimeWithNanoseconds(
                    2018,
                    3,
                    1,
                    10,
                    11,
                    12,
                    nanosecond=123_456_000,
                    tzinfo=datetime.timezone.utc,
                ),
                "min_read_timestamp",
                "MIN_READ_TIMESTAMP 2018-03-01T10:11:12.123456Z",
                123_456_000,
                id="api_core_microsecond_aligned",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ApiCoreDatetimeWithNanoseconds(
                    2021, 9, 21, 10, 0, 0, 123456, tzinfo=datetime.timezone.utc
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00.123456Z",
                123_456_000,
                id="api_core_constructed_with_microsecond_only",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ApiCoreDatetimeWithNanoseconds(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    nanosecond=123_456_789,
                    tzinfo=datetime.timezone.utc,
                )
                + datetime.timedelta(seconds=1),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:01.123456Z",
                123_456_000,
                id="api_core_after_timedelta_addition",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ApiCoreDatetimeWithNanoseconds(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    nanosecond=123_456_789,
                    tzinfo=datetime.timezone(datetime.timedelta(hours=2)),
                ).astimezone(datetime.timezone.utc),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T08:00:00.123456Z",
                123_456_000,
                id="api_core_after_astimezone",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ApiCoreDatetimeWithNanoseconds(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    nanosecond=123_456_789,
                    tzinfo=datetime.timezone.utc,
                ).replace(microsecond=500),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00.0005Z",
                500_000,
                id="api_core_after_replace_microsecond",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                datetime.datetime.__new__(
                    ApiCoreDatetimeWithNanoseconds,
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    500,
                    tzinfo=datetime.timezone.utc,
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00.0005Z",
                500_000,
                id="api_core_uninitialized_nanosecond_slot",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ProtoDatetimeWithNanoseconds(
                    2018,
                    3,
                    1,
                    10,
                    11,
                    12,
                    nanosecond=123_456_789,
                    tzinfo=datetime.timezone.utc,
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z",
                123_456_789,
                id="proto_datetime_with_nanoseconds",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ProtoDatetimeWithNanoseconds(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    nanosecond=0,
                    tzinfo=datetime.timezone.utc,
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00Z",
                0,
                id="proto_zero_nanosecond",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                ProtoDatetimeWithNanoseconds(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    nanosecond=999_999_999,
                    tzinfo=datetime.timezone.utc,
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00.999999999Z",
                999_999_999,
                id="proto_max_nanosecond",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                _PandasLikeNanosecondDatetime(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    microsecond=123456,
                    tzinfo=datetime.timezone.utc,
                    nanosecond=789,
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00.123456Z",
                123_456_000,
                id="pandas_like_nanosecond_uses_microsecond_precision",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                _PandasLikeNanosecondDatetime(
                    2021,
                    9,
                    21,
                    10,
                    0,
                    0,
                    microsecond=1,
                    tzinfo=datetime.timezone.utc,
                    nanosecond=0,
                ),
                "read_timestamp",
                "READ_TIMESTAMP 2021-09-21T10:00:00.000001Z",
                1_000,
                id="pandas_like_zero_nanosecond_uses_microsecond_precision",
            ),
        ],
    )
    def test_timestamp_identity_and_nanoseconds_preserved(
        self,
        factory: Callable[[datetime.datetime], ReadOnlyStaleness],
        timestamp: datetime.datetime,
        expected_dict_key: str,
        expected_sql: str,
        expected_nanos: int,
    ) -> None:
        staleness = factory(timestamp)
        assert staleness.timestamp is timestamp
        assert staleness.to_dict() == {expected_dict_key: timestamp}
        assert staleness.to_sql_string() == expected_sql

        snapshot_kwargs = staleness.to_snapshot_kwargs()
        assert snapshot_kwargs[expected_dict_key].nanos == expected_nanos

    def test_api_core_datetime_now_supported(self) -> None:
        now_timestamp = ApiCoreDatetimeWithNanoseconds.now(datetime.timezone.utc)
        staleness = ReadOnlyStaleness.of_read_timestamp(now_timestamp)
        assert staleness.timestamp is now_timestamp
        snapshot_kwargs = staleness.to_snapshot_kwargs()
        assert (
            snapshot_kwargs["read_timestamp"].nanos == now_timestamp.microsecond * 1_000
        )


class TestReadOnlyStalenessFactories:
    @pytest.mark.parametrize(
        ("factory", "timestamp_pb", "expected_key", "expected_sql"),
        [
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                timestamp_pb2.Timestamp(seconds=1519899072, nanos=123_456_789),
                "read_timestamp",
                "READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z",
                id="read_timestamp_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_min_read_timestamp,
                timestamp_pb2.Timestamp(seconds=1519899072, nanos=123_456_789),
                "min_read_timestamp",
                "MIN_READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z",
                id="min_read_timestamp_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                timestamp_pb2.Timestamp(seconds=-1, nanos=500_000_000),
                "read_timestamp",
                "READ_TIMESTAMP 1969-12-31T23:59:59.5Z",
                id="pre_epoch_fractional",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                timestamp_pb2.Timestamp(seconds=-62_135_596_800, nanos=0),
                "read_timestamp",
                "READ_TIMESTAMP 0001-01-01T00:00:00Z",
                id="min_protobuf_timestamp",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp,
                timestamp_pb2.Timestamp(seconds=253_402_300_799, nanos=999_999_999),
                "read_timestamp",
                "READ_TIMESTAMP 9999-12-31T23:59:59.999999999Z",
                id="max_protobuf_timestamp",
            ),
        ],
    )
    def test_timestamp_factories_from_protobuf_timestamp(
        self,
        factory: Callable[[timestamp_pb2.Timestamp], ReadOnlyStaleness],
        timestamp_pb: timestamp_pb2.Timestamp,
        expected_key: str,
        expected_sql: str,
    ) -> None:
        staleness = factory(timestamp_pb)
        assert staleness.to_sql_string() == expected_sql
        assert isinstance(staleness.timestamp, ProtoDatetimeWithNanoseconds)
        assert staleness.timestamp.nanosecond == timestamp_pb.nanos
        assert staleness.to_snapshot_kwargs() == {expected_key: timestamp_pb}

    @pytest.mark.parametrize(
        ("factory", "duration_pb", "expected_nanos", "expected_sql"),
        [
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness,
                duration_pb2.Duration(seconds=2, nanos=15),
                2_000_000_015,
                "EXACT_STALENESS 2000000015ns",
                id="exact_with_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness,
                duration_pb2.Duration(seconds=2, nanos=15),
                2_000_000_015,
                "MAX_STALENESS 2000000015ns",
                id="max_with_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness,
                duration_pb2.Duration(seconds=1, nanos=0),
                1_000_000_000,
                "EXACT_STALENESS 1s",
                id="zero_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness,
                duration_pb2.Duration(seconds=0, nanos=999_999_999),
                999_999_999,
                "MAX_STALENESS 999999999ns",
                id="max_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness,
                duration_pb2.Duration(seconds=9_223_372_036, nanos=854_775_808),
                9_223_372_036_854_775_808,
                "MAX_STALENESS 9223372036854775808ns",
                id="above_int64_max_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness,
                duration_pb2.Duration(seconds=315_575_999_999, nanos=999_999_999),
                315_575_999_999_999_999_999,
                "MAX_STALENESS 315575999999999999999ns",
                id="max_nanos_below_limit",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness,
                duration_pb2.Duration(seconds=315_576_000_000, nanos=0),
                315_576_000_000_000_000_000,
                "EXACT_STALENESS 315576000000s",
                id="max_supported_duration",
            ),
        ],
    )
    def test_duration_factories_from_protobuf_duration(
        self,
        factory: Callable[[duration_pb2.Duration], ReadOnlyStaleness],
        duration_pb: duration_pb2.Duration,
        expected_nanos: int,
        expected_sql: str,
    ) -> None:
        staleness = factory(duration_pb)
        assert staleness.staleness_nanos == expected_nanos
        assert staleness.staleness_duration == duration_pb
        assert staleness.staleness_duration is not duration_pb
        assert staleness.to_sql_string() == expected_sql
        assert convert_read_only_staleness(staleness.to_sql_string()) == staleness

    @pytest.mark.parametrize(
        ("factory", "duration", "expected_nanos", "expected_dict_key"),
        [
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness,
                datetime.timedelta(seconds=1),
                1_000_000_000,
                "exact_staleness",
                id="exact_1s",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness,
                datetime.timedelta(milliseconds=250),
                250_000_000,
                "max_staleness",
                id="max_250ms",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness,
                datetime.timedelta(days=1, seconds=5, microseconds=250),
                (86_405 * 1_000_000 + 250) * 1_000,
                "exact_staleness",
                id="multi_day",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness,
                datetime.timedelta(microseconds=9_223_372_036_854_775),
                9_223_372_036_854_775_000,
                "exact_staleness",
                id="large_microseconds_exact_integer_division",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness,
                datetime.timedelta(seconds=315_576_000_000),
                315_576_000_000_000_000_000,
                "max_staleness",
                id="max_supported_timedelta",
            ),
        ],
    )
    def test_duration_factories_from_timedelta(
        self,
        factory: Callable[[datetime.timedelta], ReadOnlyStaleness],
        duration: datetime.timedelta,
        expected_nanos: int,
        expected_dict_key: str,
    ) -> None:
        staleness = factory(duration)
        assert staleness.staleness_nanos == expected_nanos
        assert staleness.to_dict() == {expected_dict_key: duration}

    def test_mutating_caller_owned_inputs_does_not_affect_instance(self) -> None:
        input_timestamp = timestamp_pb2.Timestamp(seconds=1519899072, nanos=5)
        timestamp_staleness = ReadOnlyStaleness.of_read_timestamp(input_timestamp)
        input_timestamp.seconds = 0
        input_timestamp.nanos = 0
        assert (
            timestamp_staleness.to_sql_string()
            == "READ_TIMESTAMP 2018-03-01T10:11:12.000000005Z"
        )

        input_duration = duration_pb2.Duration(seconds=10, nanos=3)
        duration_staleness = ReadOnlyStaleness.of_exact_staleness(input_duration)
        input_duration.seconds = 999
        input_duration.nanos = 999
        assert duration_staleness.staleness_nanos == 10_000_000_003

        input_dict: dict[str, Any] = {"max_staleness": {"seconds": 15}}
        dict_staleness = ReadOnlyStaleness.from_dict(input_dict)
        input_dict["max_staleness"]["seconds"] = 999
        input_dict["extra"] = 1
        assert dict_staleness.staleness_nanos == 15_000_000_000

    def test_constructor_accepts_max_supported_staleness_nanos(self) -> None:
        staleness = ReadOnlyStaleness(
            mode=ReadOnlyStalenessMode.MAX_STALENESS,
            staleness_nanos=315_576_000_000_000_000_000,
        )
        assert staleness == ReadOnlyStaleness.of_max_staleness(
            datetime.timedelta(seconds=315_576_000_000)
        )

    @pytest.mark.parametrize(
        ("factory", "bad_input", "expected_error", "match_pattern"),
        [
            (
                ReadOnlyStaleness.of_read_timestamp,
                None,
                TypeError,
                "timestamp must be a datetime or google.protobuf.Timestamp",
            ),
            (
                ReadOnlyStaleness.of_min_read_timestamp,
                None,
                TypeError,
                "timestamp must be a datetime or google.protobuf.Timestamp",
            ),
            (
                ReadOnlyStaleness.of_exact_staleness,
                None,
                TypeError,
                "duration must be a timedelta or google.protobuf.Duration",
            ),
            (
                ReadOnlyStaleness.of_max_staleness,
                None,
                TypeError,
                "duration must be a timedelta or google.protobuf.Duration",
            ),
            (
                ReadOnlyStaleness.of_read_timestamp,
                "2021-01-01T00:00:00Z",
                TypeError,
                "timestamp must be a datetime or google.protobuf.Timestamp",
            ),
            (
                ReadOnlyStaleness.of_min_read_timestamp,
                datetime.date(2021, 1, 1),
                TypeError,
                "timestamp must be a datetime or google.protobuf.Timestamp",
            ),
            (
                ReadOnlyStaleness.of_exact_staleness,
                10,
                TypeError,
                "duration must be a timedelta or google.protobuf.Duration",
            ),
            (
                ReadOnlyStaleness.of_max_staleness,
                "10s",
                TypeError,
                "duration must be a timedelta or google.protobuf.Duration",
            ),
            (
                ReadOnlyStaleness.of_read_timestamp,
                {"seconds": 1},
                TypeError,
                "timestamp must be a datetime or google.protobuf.Timestamp",
            ),
            (
                ReadOnlyStaleness.of_exact_staleness,
                {"seconds": 1},
                TypeError,
                "duration must be a timedelta or google.protobuf.Duration",
            ),
            (
                ReadOnlyStaleness.of_exact_staleness,
                datetime.timedelta(seconds=-1),
                ValueError,
                "Staleness duration cannot be negative",
            ),
            (
                ReadOnlyStaleness.of_max_staleness,
                datetime.timedelta(microseconds=-1),
                ValueError,
                "Staleness duration cannot be negative",
            ),
            (
                ReadOnlyStaleness.of_exact_staleness,
                duration_pb2.Duration(seconds=-1),
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                ReadOnlyStaleness.of_max_staleness,
                duration_pb2.Duration(seconds=0, nanos=-1),
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                ReadOnlyStaleness.of_exact_staleness,
                duration_pb2.Duration(seconds=1, nanos=-1),
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                ReadOnlyStaleness.of_read_timestamp,
                timestamp_pb2.Timestamp(seconds=253_402_300_800),
                ValueError,
                "Timestamp seconds are outside the supported range",
            ),
            (
                ReadOnlyStaleness.of_min_read_timestamp,
                timestamp_pb2.Timestamp(seconds=-62_135_596_801),
                ValueError,
                "Timestamp seconds are outside the supported range",
            ),
            (
                ReadOnlyStaleness.of_read_timestamp,
                timestamp_pb2.Timestamp(seconds=0, nanos=-1),
                ValueError,
                "Timestamp nanos must be between 0 and 999999999",
            ),
            (
                ReadOnlyStaleness.of_min_read_timestamp,
                timestamp_pb2.Timestamp(seconds=0, nanos=1_000_000_000),
                ValueError,
                "Timestamp nanos must be between 0 and 999999999",
            ),
            (
                ReadOnlyStaleness.of_max_staleness,
                duration_pb2.Duration(seconds=0, nanos=1_000_000_000),
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                ReadOnlyStaleness.of_exact_staleness,
                duration_pb2.Duration(seconds=315_576_000_000, nanos=1),
                ValueError,
                "exceeds the maximum supported duration",
            ),
        ],
    )
    def test_factory_validation(
        self,
        factory: Any,
        bad_input: Any,
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        with pytest.raises(expected_error, match=match_pattern):
            factory(bad_input)

    @pytest.mark.parametrize(
        "datetime_cls",
        [
            pytest.param(ProtoDatetimeWithNanoseconds, id="proto"),
            pytest.param(ApiCoreDatetimeWithNanoseconds, id="api_core"),
        ],
    )
    @pytest.mark.parametrize(
        ("bad_nanosecond", "extra_kwargs", "expected_error", "match_pattern"),
        [
            (
                -1,
                {},
                ValueError,
                "Timestamp nanosecond must be between 0 and 999999999",
            ),
            (
                -5000,
                {},
                ValueError,
                "Timestamp nanosecond must be between 0 and 999999999",
            ),
            (
                -1,
                {"microsecond": 123},
                ValueError,
                "Timestamp nanosecond must be between 0 and 999999999",
            ),
            (True, {}, TypeError, '"nanosecond" must be an integer'),
            (-0.5, {}, TypeError, '"nanosecond" must be an integer'),
            (
                TransactionOptions.IsolationLevel.SERIALIZABLE,
                {},
                TypeError,
                '"nanosecond" must be an integer',
            ),
        ],
    )
    def test_rejects_invalid_nanosecond_on_google_datetime_types(
        self,
        datetime_cls: Any,
        bad_nanosecond: Any,
        extra_kwargs: dict[str, Any],
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        timestamp = datetime_cls(
            2021,
            9,
            21,
            10,
            0,
            0,
            tzinfo=datetime.timezone.utc,
            nanosecond=bad_nanosecond,
            **extra_kwargs,
        )
        with pytest.raises(expected_error, match=match_pattern):
            ReadOnlyStaleness.of_read_timestamp(timestamp)

    def test_rejects_overflow_nanosecond_on_google_datetime_types(self) -> None:
        subclass_timestamp = _OverflowNanosecondProtoDatetime(
            2021, 9, 21, 10, 0, 0, tzinfo=datetime.timezone.utc
        )
        with pytest.raises(
            ValueError, match="Timestamp nanosecond must be between 0 and 999999999"
        ):
            ReadOnlyStaleness.of_read_timestamp(subclass_timestamp)

        mutated_api_core = ApiCoreDatetimeWithNanoseconds(
            2021, 9, 21, 10, 0, 0, tzinfo=datetime.timezone.utc
        )
        mutated_api_core._nanosecond = 1_000_000_005
        with pytest.raises(
            ValueError, match="Timestamp nanosecond must be between 0 and 999999999"
        ):
            ReadOnlyStaleness.of_read_timestamp(mutated_api_core)

    @pytest.mark.parametrize(
        ("kwargs", "expected_error", "match_pattern"),
        [
            (
                {"mode": "STRONG"},
                TypeError,
                "mode must be a ReadOnlyStalenessMode",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.STRONG,
                    "timestamp": datetime.datetime(2021, 1, 1),
                },
                ValueError,
                "STRONG staleness cannot specify a timestamp or staleness duration",
            ),
            (
                {"mode": ReadOnlyStalenessMode.STRONG, "staleness_nanos": 0},
                ValueError,
                "STRONG staleness cannot specify a timestamp or staleness duration",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.READ_TIMESTAMP,
                    "timestamp": datetime.datetime(2021, 1, 1),
                    "staleness_nanos": 0,
                },
                ValueError,
                "READ_TIMESTAMP cannot specify staleness_nanos",
            ),
            (
                {"mode": ReadOnlyStalenessMode.MIN_READ_TIMESTAMP},
                ValueError,
                "MIN_READ_TIMESTAMP requires a timestamp",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.READ_TIMESTAMP,
                    "timestamp": "not a datetime",
                },
                TypeError,
                "timestamp must be a datetime instance",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.READ_TIMESTAMP,
                    "timestamp": datetime.datetime(
                        1,
                        1,
                        1,
                        0,
                        0,
                        0,
                        tzinfo=datetime.timezone(datetime.timedelta(hours=1)),
                    ),
                },
                ValueError,
                "Timestamp is outside the supported UTC range",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.READ_TIMESTAMP,
                    "timestamp": datetime.datetime(
                        9999,
                        12,
                        31,
                        23,
                        0,
                        0,
                        tzinfo=datetime.timezone(datetime.timedelta(hours=-5)),
                    ),
                },
                ValueError,
                "Timestamp is outside the supported UTC range",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.EXACT_STALENESS,
                    "timestamp": datetime.datetime(2021, 1, 1),
                    "staleness_nanos": 100,
                },
                ValueError,
                "EXACT_STALENESS cannot specify a timestamp",
            ),
            (
                {"mode": ReadOnlyStalenessMode.MAX_STALENESS},
                ValueError,
                "MAX_STALENESS requires staleness_nanos",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.EXACT_STALENESS,
                    "staleness_nanos": True,
                },
                TypeError,
                '"staleness_nanos" must be an integer',
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.EXACT_STALENESS,
                    "staleness_nanos": TransactionOptions.IsolationLevel.SERIALIZABLE,
                },
                TypeError,
                '"staleness_nanos" must be an integer',
            ),
            (
                {"mode": ReadOnlyStalenessMode.EXACT_STALENESS, "staleness_nanos": -1},
                ValueError,
                "Staleness duration cannot be negative",
            ),
            (
                {
                    "mode": ReadOnlyStalenessMode.MAX_STALENESS,
                    "staleness_nanos": 315_576_000_000 * 1_000_000_000 + 1,
                },
                ValueError,
                "Staleness duration exceeds the maximum supported duration",
            ),
        ],
    )
    def test_constructor_invariants(
        self,
        kwargs: dict[str, Any],
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        with pytest.raises(expected_error, match=match_pattern):
            ReadOnlyStaleness(**kwargs)


class TestReadOnlyStalenessFromDict:
    @pytest.mark.parametrize(
        ("staleness_dict", "expected"),
        [
            (None, ReadOnlyStaleness.strong()),
            (
                {"read_timestamp": datetime.datetime(2021, 9, 21)},
                ReadOnlyStaleness.of_read_timestamp(datetime.datetime(2021, 9, 21)),
            ),
            (
                {
                    "min_read_timestamp": timestamp_pb2.Timestamp(
                        seconds=1733328910, nanos=5
                    )
                },
                ReadOnlyStaleness.of_min_read_timestamp(
                    timestamp_pb2.Timestamp(seconds=1733328910, nanos=5)
                ),
            ),
            (
                {"read_timestamp": {"seconds": 1733328910}},
                ReadOnlyStaleness.of_read_timestamp(
                    timestamp_pb2.Timestamp(seconds=1733328910)
                ),
            ),
            (
                {"min_read_timestamp": {"seconds": 1733328910, "nanos": 42}},
                ReadOnlyStaleness.of_min_read_timestamp(
                    timestamp_pb2.Timestamp(seconds=1733328910, nanos=42)
                ),
            ),
            (
                {"read_timestamp": {"seconds": 0}},
                ReadOnlyStaleness.of_read_timestamp(
                    timestamp_pb2.Timestamp(seconds=0, nanos=0)
                ),
            ),
            (
                {"read_timestamp": {"seconds": -1}},
                ReadOnlyStaleness.of_read_timestamp(
                    timestamp_pb2.Timestamp(seconds=-1)
                ),
            ),
            (
                {"read_timestamp": {"nanos": 500}},
                ReadOnlyStaleness.of_read_timestamp(
                    timestamp_pb2.Timestamp(seconds=0, nanos=500)
                ),
            ),
            (
                {"exact_staleness": datetime.timedelta(seconds=1)},
                ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(seconds=1)),
            ),
            (
                {"max_staleness": {"seconds": 15}},
                ReadOnlyStaleness.of_max_staleness(datetime.timedelta(seconds=15)),
            ),
            (
                {"exact_staleness": {"nanos": 500}},
                ReadOnlyStaleness.of_exact_staleness(
                    duration_pb2.Duration(seconds=0, nanos=500)
                ),
            ),
            (
                {"max_staleness": {"seconds": 0}},
                ReadOnlyStaleness.of_max_staleness(datetime.timedelta(0)),
            ),
            (
                {"max_staleness": {"nanos": 0}},
                ReadOnlyStaleness.of_max_staleness(datetime.timedelta(0)),
            ),
            (
                {"max_staleness": {"seconds": 0, "nanos": 999_999_999}},
                ReadOnlyStaleness.of_max_staleness(
                    duration_pb2.Duration(seconds=0, nanos=999_999_999)
                ),
            ),
            (
                {"max_staleness": {"seconds": 315_576_000_000, "nanos": 0}},
                ReadOnlyStaleness.of_max_staleness(
                    duration_pb2.Duration(seconds=315_576_000_000, nanos=0)
                ),
            ),
            (
                {"max_staleness": duration_pb2.Duration(seconds=3, nanos=7)},
                ReadOnlyStaleness.of_max_staleness(
                    duration_pb2.Duration(seconds=3, nanos=7)
                ),
            ),
            (
                MappingProxyType({"max_staleness": datetime.timedelta(seconds=5)}),
                ReadOnlyStaleness.of_max_staleness(datetime.timedelta(seconds=5)),
            ),
        ],
    )
    def test_from_dict_valid(
        self, staleness_dict: Optional[Mapping[str, Any]], expected: ReadOnlyStaleness
    ) -> None:
        assert ReadOnlyStaleness.from_dict(staleness_dict) == expected

    @pytest.mark.parametrize(
        ("staleness_input", "expected_error", "match_pattern"),
        [
            ("STRONG", TypeError, "staleness must be None or a mapping"),
            (123, TypeError, "staleness must be None or a mapping"),
            ({123: 4}, TypeError, "staleness mapping keys must be strings"),
            ({}, ValueError, "Expected one of the following staleness options"),
            (
                {"something": 4},
                ValueError,
                "Expected one of the following staleness options",
            ),
            (
                {"strong": True},
                ValueError,
                "Expected one of the following staleness options",
            ),
            (
                {
                    "read_timestamp": datetime.datetime(2021, 9, 21),
                    "max_staleness": datetime.timedelta(seconds=1),
                },
                ValueError,
                "Expected one of the following staleness options",
            ),
            (
                {"read_timestamp": datetime.datetime(2021, 9, 21), "extra": 1},
                ValueError,
                "Expected one of the following staleness options",
            ),
            (
                {"read_timestamp": None},
                TypeError,
                'Staleness option "read_timestamp" must be a datetime',
            ),
            (
                {"max_staleness": None},
                TypeError,
                'Staleness option "max_staleness" must be a timedelta',
            ),
            (
                {"read_timestamp": datetime.date(2021, 9, 21)},
                TypeError,
                'Staleness option "read_timestamp" must be a datetime',
            ),
            (
                {"read_timestamp": 123},
                TypeError,
                'Staleness option "read_timestamp" must be a datetime',
            ),
            (
                {"max_staleness": "15s"},
                TypeError,
                'Staleness option "max_staleness" must be a timedelta',
            ),
            (
                {"exact_staleness": True},
                TypeError,
                'Staleness option "exact_staleness" must be a timedelta',
            ),
            (
                {"read_timestamp": {}},
                ValueError,
                'read_timestamp mapping must specify "seconds" and/or "nanos"',
            ),
            (
                {"max_staleness": {}},
                ValueError,
                'max_staleness mapping must specify "seconds" and/or "nanos"',
            ),
            (
                {"max_staleness": {1: 15}},
                TypeError,
                "max_staleness mapping keys must be strings",
            ),
            (
                {"max_staleness": {"minutes": 1}},
                ValueError,
                "Unsupported key 'minutes' in max_staleness mapping",
            ),
            (
                {"max_staleness": {"seconds": True}},
                TypeError,
                '"seconds" must be an integer',
            ),
            (
                {
                    "max_staleness": {
                        "seconds": TransactionOptions.IsolationLevel.SERIALIZABLE
                    }
                },
                TypeError,
                '"seconds" must be an integer',
            ),
            (
                {"max_staleness": {"nanos": "5"}},
                TypeError,
                '"nanos" must be an integer',
            ),
            (
                {
                    "max_staleness": {
                        "nanos": TransactionOptions.IsolationLevel.SERIALIZABLE
                    }
                },
                TypeError,
                '"nanos" must be an integer',
            ),
            (
                {"max_staleness": {"seconds": -1}},
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                {"max_staleness": {"nanos": -1}},
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                {"max_staleness": {"seconds": 1, "nanos": -1}},
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                {"max_staleness": {"nanos": 1_000_000_000}},
                ValueError,
                "non-negative seconds and nanos",
            ),
            (
                {"max_staleness": {"seconds": 315_576_000_001}},
                ValueError,
                "exceeds the maximum supported duration",
            ),
            (
                {"max_staleness": {"seconds": 315_576_000_000, "nanos": 1}},
                ValueError,
                "exceeds the maximum supported duration",
            ),
            (
                {"exact_staleness": datetime.timedelta(seconds=-1)},
                ValueError,
                "Staleness duration cannot be negative",
            ),
            (
                {"exact_staleness": datetime.timedelta(microseconds=-1)},
                ValueError,
                "Staleness duration cannot be negative",
            ),
            (
                {"exact_staleness": datetime.timedelta(days=4_000_000)},
                ValueError,
                "exceeds the maximum supported duration",
            ),
            (
                {
                    "exact_staleness": datetime.timedelta(
                        seconds=315_576_000_000, microseconds=1
                    )
                },
                ValueError,
                "exceeds the maximum supported duration",
            ),
            (
                {"read_timestamp": {"seconds": 253_402_300_800}},
                ValueError,
                "Timestamp seconds are outside the supported range",
            ),
            (
                {"read_timestamp": {"seconds": -62_135_596_801}},
                ValueError,
                "Timestamp seconds are outside the supported range",
            ),
            (
                {"read_timestamp": {"seconds": 0, "nanos": -1}},
                ValueError,
                "Timestamp nanos must be between 0 and 999999999",
            ),
            (
                {"read_timestamp": {"seconds": 0, "nanos": 1_000_000_000}},
                ValueError,
                "Timestamp nanos must be between 0 and 999999999",
            ),
        ],
    )
    def test_from_dict_invalid(
        self,
        staleness_input: Any,
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        with pytest.raises(expected_error, match=match_pattern):
            ReadOnlyStaleness.from_dict(staleness_input)


class TestReadOnlyStalenessSerialization:
    @pytest.mark.parametrize(
        ("staleness", "expected_dict", "expected_snapshot_kwargs"),
        [
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(0)),
                {"exact_staleness": datetime.timedelta(0)},
                {"exact_staleness": duration_pb2.Duration(seconds=0, nanos=0)},
                id="zero_exact_staleness",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness(datetime.timedelta(0)),
                {"max_staleness": datetime.timedelta(0)},
                {"max_staleness": duration_pb2.Duration(seconds=0, nanos=0)},
                id="zero_max_staleness",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness(
                    duration_pb2.Duration(seconds=0, nanos=10)
                ),
                {"exact_staleness": duration_pb2.Duration(seconds=0, nanos=10)},
                {"exact_staleness": duration_pb2.Duration(seconds=0, nanos=10)},
                id="submicro_exact_staleness",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness(
                    duration_pb2.Duration(seconds=0, nanos=10)
                ),
                {"max_staleness": duration_pb2.Duration(seconds=0, nanos=10)},
                {"max_staleness": duration_pb2.Duration(seconds=0, nanos=10)},
                id="submicro_max_staleness",
            ),
        ],
    )
    def test_zero_and_nanosecond_duration_to_dict_and_snapshot_kwargs(
        self,
        staleness: ReadOnlyStaleness,
        expected_dict: dict[str, Any],
        expected_snapshot_kwargs: dict[str, Any],
    ) -> None:
        assert staleness.to_dict() == expected_dict
        assert staleness.to_snapshot_kwargs() == expected_snapshot_kwargs

    def test_to_dict_returns_fresh_copy(self) -> None:
        staleness = ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(seconds=1))
        returned_dict = staleness.to_dict()
        returned_dict["extra"] = 1
        assert staleness.to_dict() == {"exact_staleness": datetime.timedelta(seconds=1)}

    def test_staleness_duration_returns_fresh_copy(self) -> None:
        staleness = ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(seconds=1))
        returned_duration = staleness.staleness_duration
        assert returned_duration is not None
        returned_duration.seconds = 999
        assert staleness.staleness_duration == duration_pb2.Duration(seconds=1)

    def test_to_dict_and_to_snapshot_kwargs_return_isolated_protobuf_copies(
        self,
    ) -> None:
        duration_staleness = ReadOnlyStaleness.of_max_staleness(
            duration_pb2.Duration(seconds=2, nanos=15)
        )
        returned_dict_duration = duration_staleness.to_dict()["max_staleness"]
        returned_dict_duration.seconds = 999
        returned_dict_duration.nanos = 999
        assert duration_staleness.to_dict() == {
            "max_staleness": duration_pb2.Duration(seconds=2, nanos=15)
        }

        returned_snapshot_duration = duration_staleness.to_snapshot_kwargs()[
            "max_staleness"
        ]
        returned_snapshot_duration.seconds = 888
        assert duration_staleness.to_snapshot_kwargs() == {
            "max_staleness": duration_pb2.Duration(seconds=2, nanos=15)
        }

        timestamp_staleness = convert_read_only_staleness(
            "READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z"
        )
        returned_snapshot_timestamp = timestamp_staleness.to_snapshot_kwargs()[
            "read_timestamp"
        ]
        returned_snapshot_timestamp.seconds = 0
        returned_snapshot_timestamp.nanos = 0
        assert timestamp_staleness.to_snapshot_kwargs() == {
            "read_timestamp": timestamp_pb2.Timestamp(
                seconds=1519899072, nanos=123_456_789
            )
        }

    @pytest.mark.parametrize(
        "staleness",
        [
            pytest.param(
                convert_read_only_staleness(
                    "READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z"
                ),
                id="read_timestamp",
            ),
            pytest.param(
                convert_read_only_staleness(
                    "MIN_READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z"
                ),
                id="min_read_timestamp",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(seconds=5)),
                id="exact_staleness_timedelta",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness(
                    duration_pb2.Duration(seconds=2, nanos=15)
                ),
                id="exact_staleness_submicro",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness(datetime.timedelta(0)),
                id="max_staleness_zero",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness(
                    duration_pb2.Duration(seconds=0, nanos=10)
                ),
                id="max_staleness_submicro",
            ),
        ],
    )
    def test_from_dict_round_trip_for_non_strong_modes(
        self, staleness: ReadOnlyStaleness
    ) -> None:
        assert ReadOnlyStaleness.from_dict(staleness.to_dict()) == staleness

    def test_strong_to_dict_empty_mapping_rejected_by_from_dict(self) -> None:
        with pytest.raises(
            ValueError, match="Expected one of the following staleness options"
        ):
            ReadOnlyStaleness.from_dict(ReadOnlyStaleness.strong().to_dict())

    @pytest.mark.parametrize(
        ("staleness", "expected_timestamp_nanosecond"),
        [
            pytest.param(ReadOnlyStaleness.strong(), None, id="strong"),
            pytest.param(
                convert_read_only_staleness(
                    "READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z"
                ),
                123_456_789,
                id="proto_read_timestamp_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2018,
                        3,
                        1,
                        12,
                        11,
                        12,
                        nanosecond=123_456_789,
                        tzinfo=datetime.timezone(datetime.timedelta(hours=2)),
                    )
                ),
                123_456_789,
                id="api_core_offset_submicrosecond",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2018,
                        3,
                        1,
                        10,
                        11,
                        12,
                        nanosecond=123_456_000,
                        tzinfo=datetime.timezone.utc,
                    )
                ),
                123_456_000,
                id="api_core_microsecond_aligned",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2023,
                        10,
                        29,
                        2,
                        30,
                        0,
                        nanosecond=123_456_789,
                        tzinfo=_DstFoldTzInfo(),
                        fold=1,
                    )
                ),
                123_456_789,
                id="api_core_dst_fold_one",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2021,
                        9,
                        21,
                        10,
                        0,
                        0,
                        nanosecond=500_007,
                        tzinfo=datetime.timezone(
                            datetime.timedelta(hours=1, microseconds=500)
                        ),
                    )
                ),
                500_007,
                id="api_core_subsecond_offset",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    datetime.datetime(
                        2021, 9, 21, 10, 0, 0, 123456, tzinfo=datetime.timezone.utc
                    )
                ),
                None,
                id="plain_datetime",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ProtoDatetimeWithNanoseconds(
                        2018, 3, 1, 10, 11, 12, nanosecond=123_456_789
                    )
                ),
                123_456_789,
                id="proto_naive_submicrosecond",
            ),
            pytest.param(
                ReadOnlyStaleness.of_min_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2018,
                        3,
                        1,
                        10,
                        11,
                        12,
                        nanosecond=500,
                        tzinfo=datetime.timezone.utc,
                    )
                ),
                500,
                id="api_core_min_read_submicrosecond_only",
            ),
            pytest.param(
                ReadOnlyStaleness.of_exact_staleness(
                    duration_pb2.Duration(seconds=2, nanos=15)
                ),
                None,
                id="exact_staleness_nanos",
            ),
            pytest.param(
                ReadOnlyStaleness.of_max_staleness(
                    duration_pb2.Duration(seconds=3, nanos=42)
                ),
                None,
                id="max_staleness_nanos",
            ),
        ],
    )
    def test_copy_deepcopy_and_pickle_round_trip(
        self,
        staleness: ReadOnlyStaleness,
        expected_timestamp_nanosecond: Optional[int],
    ) -> None:
        for round_tripped in (
            copy.copy(staleness),
            copy.deepcopy(staleness),
            pickle.loads(pickle.dumps(staleness, protocol=pickle.HIGHEST_PROTOCOL)),
        ):
            assert round_tripped == staleness
            assert hash(round_tripped) == hash(staleness)
            assert round_tripped.to_sql_string() == staleness.to_sql_string()
            assert round_tripped.to_snapshot_kwargs() == staleness.to_snapshot_kwargs()
            if staleness.is_strong:
                assert round_tripped is ReadOnlyStaleness.strong()
                assert round_tripped.to_dict() == {}
            else:
                assert ReadOnlyStaleness.from_dict(round_tripped.to_dict()) == staleness
            if staleness.timestamp is not None:
                assert round_tripped.timestamp is not None
                assert type(round_tripped.timestamp) is type(staleness.timestamp)
                assert round_tripped.timestamp.fold == staleness.timestamp.fold
                assert (
                    round_tripped.timestamp.utcoffset()
                    == staleness.timestamp.utcoffset()
                )
            if expected_timestamp_nanosecond is not None:
                assert (
                    getattr(round_tripped.timestamp, "nanosecond", None)
                    == expected_timestamp_nanosecond
                )

    @pytest.mark.parametrize(
        ("staleness", "expected_oneof", "expected_read_only"),
        [
            pytest.param(
                ReadOnlyStaleness.strong(),
                "strong",
                TransactionOptions.ReadOnly(strong=True, return_read_timestamp=True),
                id="strong",
            ),
            pytest.param(
                convert_read_only_staleness("READ_TIMESTAMP 1970-01-01T00:00:00Z"),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(seconds=0, nanos=0),
                    return_read_timestamp=True,
                ),
                id="read_timestamp_epoch_zero",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        1969,
                        12,
                        31,
                        23,
                        59,
                        59,
                        nanosecond=1,
                        tzinfo=datetime.timezone.utc,
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(seconds=-1, nanos=1),
                    return_read_timestamp=True,
                ),
                id="pre_epoch_api_core_submicrosecond",
            ),
            pytest.param(
                convert_read_only_staleness(
                    "READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z"
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(
                        seconds=1519899072, nanos=123_456_789
                    ),
                    return_read_timestamp=True,
                ),
                id="read_timestamp_nanos",
            ),
            pytest.param(
                convert_read_only_staleness(
                    "MIN_READ_TIMESTAMP 2018-03-01T10:11:12.123456789Z"
                ),
                "min_read_timestamp",
                TransactionOptions.ReadOnly(
                    min_read_timestamp=timestamp_pb2.Timestamp(
                        seconds=1519899072, nanos=123_456_789
                    ),
                    return_read_timestamp=True,
                ),
                id="min_read_timestamp_nanos",
            ),
            pytest.param(
                convert_read_only_staleness("READ_TIMESTAMP 1969-12-31T23:59:59.5Z"),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(
                        seconds=-1, nanos=500_000_000
                    ),
                    return_read_timestamp=True,
                ),
                id="read_timestamp_pre_epoch_fractional",
            ),
            pytest.param(
                convert_read_only_staleness(
                    "MIN_READ_TIMESTAMP 9999-12-31T23:59:59.999999999Z"
                ),
                "min_read_timestamp",
                TransactionOptions.ReadOnly(
                    min_read_timestamp=timestamp_pb2.Timestamp(
                        seconds=253_402_300_799, nanos=999_999_999
                    ),
                    return_read_timestamp=True,
                ),
                id="min_read_timestamp_max_year_9999",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    datetime.datetime(2021, 9, 21, 10, 0, 0)
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(seconds=1632218400, nanos=0),
                    return_read_timestamp=True,
                ),
                id="naive_plain_datetime",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(datetime.datetime(1, 1, 1, 0, 0)),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(
                        seconds=-62_135_596_800, nanos=0
                    ),
                    return_read_timestamp=True,
                ),
                id="naive_min_year_0001",
            ),
            pytest.param(
                ReadOnlyStaleness.of_min_read_timestamp(
                    datetime.datetime(9999, 12, 31, 23, 59, 59)
                ),
                "min_read_timestamp",
                TransactionOptions.ReadOnly(
                    min_read_timestamp=timestamp_pb2.Timestamp(
                        seconds=253_402_300_799, nanos=0
                    ),
                    return_read_timestamp=True,
                ),
                id="naive_max_year_9999",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    datetime.datetime(2021, 9, 21, 10, 0, 0, tzinfo=_NaiveTzInfo())
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(seconds=1632218400, nanos=0),
                    return_read_timestamp=True,
                ),
                id="custom_naive_tzinfo",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    datetime.datetime(
                        2023, 10, 29, 2, 30, 0, fold=0, tzinfo=_DstFoldTzInfo()
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(seconds=1698539400, nanos=0),
                    return_read_timestamp=True,
                ),
                id="dst_fold_zero",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    datetime.datetime(
                        2023, 10, 29, 2, 30, 0, fold=1, tzinfo=_DstFoldTzInfo()
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(seconds=1698543000, nanos=0),
                    return_read_timestamp=True,
                ),
                id="dst_fold_one",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    _PandasLikeNanosecondDatetime(
                        2021,
                        9,
                        21,
                        10,
                        0,
                        0,
                        microsecond=123456,
                        tzinfo=datetime.timezone.utc,
                        nanosecond=789,
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(
                        seconds=1632218400, nanos=123_456_000
                    ),
                    return_read_timestamp=True,
                ),
                id="pandas_like_nanosecond_datetime",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2021, 9, 21, 10, 0, 0, nanosecond=123_456_000
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(
                        seconds=1632218400, nanos=123_456_000
                    ),
                    return_read_timestamp=True,
                ),
                id="naive_api_core_microsecond_aligned",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2021, 9, 21, 10, 0, 0, nanosecond=123_456_001
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(
                        seconds=1632218400, nanos=123_456_001
                    ),
                    return_read_timestamp=True,
                ),
                id="naive_api_core_submicrosecond",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    ApiCoreDatetimeWithNanoseconds(
                        2021, 9, 21, 10, 0, 0, 123456, tzinfo=datetime.timezone.utc
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(
                        seconds=1632218400, nanos=123_456_000
                    ),
                    return_read_timestamp=True,
                ),
                id="api_core_microsecond_only_constructor",
            ),
            pytest.param(
                ReadOnlyStaleness.of_read_timestamp(
                    datetime.datetime(
                        2021,
                        9,
                        21,
                        10,
                        0,
                        0,
                        500,
                        tzinfo=datetime.timezone(
                            datetime.timedelta(hours=1, microseconds=500)
                        ),
                    )
                ),
                "read_timestamp",
                TransactionOptions.ReadOnly(
                    read_timestamp=timestamp_pb2.Timestamp(seconds=1632214800, nanos=0),
                    return_read_timestamp=True,
                ),
                id="subsecond_offset_datetime",
            ),
            pytest.param(
                convert_read_only_staleness("EXACT_STALENESS 0s"),
                "exact_staleness",
                TransactionOptions.ReadOnly(
                    exact_staleness=duration_pb2.Duration(seconds=0, nanos=0),
                    return_read_timestamp=True,
                ),
                id="exact_staleness_zero",
            ),
            pytest.param(
                convert_read_only_staleness("EXACT_STALENESS 15s"),
                "exact_staleness",
                TransactionOptions.ReadOnly(
                    exact_staleness=duration_pb2.Duration(seconds=15, nanos=0),
                    return_read_timestamp=True,
                ),
                id="exact_staleness_15s",
            ),
            pytest.param(
                convert_read_only_staleness("MAX_STALENESS 10ns"),
                "max_staleness",
                TransactionOptions.ReadOnly(
                    max_staleness=duration_pb2.Duration(seconds=0, nanos=10),
                    return_read_timestamp=True,
                ),
                id="max_staleness_10ns",
            ),
            pytest.param(
                convert_read_only_staleness("MAX_STALENESS 0s"),
                "max_staleness",
                TransactionOptions.ReadOnly(
                    max_staleness=duration_pb2.Duration(seconds=0, nanos=0),
                    return_read_timestamp=True,
                ),
                id="max_staleness_zero",
            ),
        ],
    )
    def test_snapshot_transaction_options_integration(
        self,
        staleness: ReadOnlyStaleness,
        expected_oneof: str,
        expected_read_only: TransactionOptions.ReadOnly,
    ) -> None:
        session = _StubSession()
        snapshot = Snapshot(session, **staleness.to_snapshot_kwargs())
        snapshot_options = snapshot._build_transaction_options_pb()
        expected_pb = type(expected_read_only).pb(expected_read_only)
        snapshot_read_only_pb = type(snapshot_options).pb(snapshot_options).read_only
        wire_round_trip = TransactionOptions.deserialize(
            TransactionOptions.serialize(snapshot_options)
        )
        assert snapshot_read_only_pb.WhichOneof("timestamp_bound") == expected_oneof
        assert snapshot_read_only_pb == expected_pb
        assert type(wire_round_trip).pb(wire_round_trip).read_only == expected_pb

    @pytest.mark.parametrize(
        ("staleness", "expected_oneof"),
        [
            pytest.param(ReadOnlyStaleness.strong(), "strong", id="strong"),
            pytest.param(
                convert_read_only_staleness("READ_TIMESTAMP 2018-03-01T10:11:12Z"),
                "read_timestamp",
                id="read_timestamp",
            ),
            pytest.param(
                convert_read_only_staleness("EXACT_STALENESS 10s"),
                "exact_staleness",
                id="exact_staleness",
            ),
        ],
    )
    def test_snapshot_multi_use_supported_modes(
        self, staleness: ReadOnlyStaleness, expected_oneof: str
    ) -> None:
        snapshot = Snapshot(
            _StubSession(), multi_use=True, **staleness.to_snapshot_kwargs()
        )
        options = snapshot._build_transaction_options_pb()
        read_only_pb = type(options).pb(options).read_only
        assert read_only_pb.WhichOneof("timestamp_bound") == expected_oneof

    @pytest.mark.parametrize(
        "staleness",
        [
            pytest.param(
                convert_read_only_staleness("MIN_READ_TIMESTAMP 2018-03-01T10:11:12Z"),
                id="min_read_timestamp",
            ),
            pytest.param(
                convert_read_only_staleness("MAX_STALENESS 10s"),
                id="max_staleness",
            ),
        ],
    )
    def test_snapshot_multi_use_rejects_min_read_and_max_staleness(
        self, staleness: ReadOnlyStaleness
    ) -> None:
        with pytest.raises(ValueError, match="multi_use"):
            Snapshot(_StubSession(), multi_use=True, **staleness.to_snapshot_kwargs())
