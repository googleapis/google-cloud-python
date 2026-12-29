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

"""Unit tests for DB-API connection state string value converters."""

import datetime
from collections.abc import Callable
from enum import Enum
from typing import Any

import pytest

from google.cloud.spanner_dbapi._connection_state.value_converters import (
    convert_autocommit_dml_mode,
    convert_bool,
    convert_duration_seconds,
    convert_int,
    convert_isolation_level,
    convert_pg_bool,
    convert_rpc_priority,
    convert_string,
    create_enum_converter,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import AutocommitDmlMode
from google.cloud.spanner_v1.types.spanner import RequestOptions
from google.cloud.spanner_v1.types.transaction import TransactionOptions

_LONG_GARBAGE = "a" * 50_000
_LONG_DIGITS = "9" * 50_000
_DISALLOWED_CONTROL_WHITESPACE = ("\v", "\f", "\x1c", "\x1d", "\x1e", "\x1f")


class _EmptyEnum(Enum):
    """Empty enum for verifying ``create_enum_converter`` rejects empty enums."""


class _SingleMemberEnum(Enum):
    """Single-member enum for verifying ``create_enum_converter`` formatting."""

    ONLY_MODE = "ONLY"


class _SampleEnum(Enum):
    """Minimal enum for testing the generic ``create_enum_converter`` factory."""

    MODE_ALPHA = "ALPHA"
    MODE_BETA_TEST = "BETA_TEST"


class _MixedCaseEnum(Enum):
    """Mixed-case enum for verifying case-insensitive lookup normalization."""

    mode_Alpha = "ALPHA"
    Mode_Beta_Test = "BETA_TEST"


class _PrefixEqualsNameEnum(Enum):
    """Enum containing a member matching ``strip_prefix`` and a non-prefixed member."""

    MODE = "MODE"
    MODE_EXTRA = "EXTRA"
    OTHER_OPTION = "OTHER"


class _UnderscoreOnlyEnum(Enum):
    """Enum containing an underscore-only member name for compact-key checks."""

    _ = "UNDERSCORE"
    VALUE = "VALUE"


class _CompactCollisionEnum(Enum):
    """Enum whose members collide when underscores are stripped."""

    FOO_BAR = "A"
    FOOBAR = "B"


class _PrefixCollisionEnum(Enum):
    """Enum whose members collide when a prefix is stripped."""

    MODE_A = "A"
    A = "B"


class _CaseCollisionEnum(Enum):
    """Enum whose members collide under case-insensitive normalization."""

    foo = "A"
    FOO = "B"


class _AliasEnum(Enum):
    """Enum containing an alias member to verify canonical-only lookup."""

    PRIMARY = "A"
    PRIMARY_ALIAS = PRIMARY
    SECONDARY = "B"


class TestLinearTimeGuarantees:
    @pytest.mark.parametrize(
        ("converter", "raw_value", "match_pattern"),
        [
            pytest.param(
                convert_bool,
                _LONG_GARBAGE,
                "Invalid boolean value",
                id="bool",
            ),
            pytest.param(
                convert_pg_bool,
                _LONG_GARBAGE,
                "Invalid boolean value",
                id="pg_bool",
            ),
            pytest.param(
                convert_int,
                _LONG_DIGITS,
                "Invalid integer value",
                id="int",
            ),
            pytest.param(
                convert_duration_seconds,
                _LONG_DIGITS + "s",
                "Invalid duration value",
                id="duration_seconds",
            ),
        ],
    )
    def test_long_malformed_inputs_fail_cleanly_and_truncate_error_preview(
        self,
        converter: Callable[[str], Any],
        raw_value: str,
        match_pattern: str,
    ) -> None:
        with pytest.raises(ProgrammingError, match=match_pattern) as exception_info:
            converter(raw_value)
        message = str(exception_info.value)
        assert "truncated" in message
        assert len(message) < 300

    def test_large_whitespace_input_handled_cleanly(self) -> None:
        assert (
            convert_isolation_level("REPEATABLE" + (" " * 200_000) + "READ")
            is TransactionOptions.IsolationLevel.REPEATABLE_READ
        )
        with pytest.raises(ProgrammingError, match="Invalid isolation level value"):
            convert_isolation_level(" " * 200_000)

    def test_error_preview_truncation_boundary(self) -> None:
        exact_limit = "x" * 128
        with pytest.raises(
            ProgrammingError, match="Invalid boolean value"
        ) as exact_exception_info:
            convert_bool(exact_limit)
        assert repr(exact_limit) in str(exact_exception_info.value)
        assert "truncated" not in str(exact_exception_info.value)

        over_limit = "x" * 129
        with pytest.raises(
            ProgrammingError, match="Invalid boolean value"
        ) as overflow_exception_info:
            convert_bool(over_limit)
        assert "truncated, 129 chars" in str(overflow_exception_info.value)


class TestConvertBool:
    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("true", True),
            ("TRUE", True),
            ("True", True),
            ("  tRuE \t ", True),
            ("false", False),
            ("FALSE", False),
            ("False", False),
            ("  fAlSe \r\n ", False),
        ],
    )
    def test_valid_booleans(self, raw_value: str, expected: bool) -> None:
        result = convert_bool(raw_value)
        assert result is expected

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "1",
            "0",
            "t",
            "T",
            "f",
            "F",
            "y",
            "n",
            "yes",
            "YES",
            "no",
            "NO",
            "on",
            "ON",
            "off",
            "OFF",
            "2",
            "-1",
            "tru",
            "fals",
            "invalid",
            "null",
            "default",
            "'true'",
            "true;",
            "true\x00",
            "true\u00a0",
            "\u00a0true",
            "fal\u017fe",
            "\u0131",
            "\u212a",
            "١",
            "１",
            *(f"{control}true{control}" for control in _DISALLOWED_CONTROL_WHITESPACE),
        ],
    )
    def test_invalid_booleans(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError, match=r"Invalid boolean value: .*Expected TRUE or FALSE\."
        ):
            convert_bool(raw_value)

    @pytest.mark.parametrize("bad_input", [True, False, 1, 0, None, ["true"]])
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError, match="Expected a string value for boolean conversion"
        ):
            convert_bool(bad_input)


class TestConvertPgBool:
    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("true", True),
            ("TRUE", True),
            ("True", True),
            ("  tRuE \t ", True),
            ("tru", True),
            ("TrU", True),
            ("tr", True),
            ("t", True),
            ("T", True),
            ("  t  ", True),
            ("1", True),
            ("yes", True),
            ("YES", True),
            ("YeS", True),
            ("ye", True),
            ("Ye", True),
            ("y", True),
            ("Y", True),
            ("on", True),
            ("ON", True),
            ("On", True),
            ("false", False),
            ("FALSE", False),
            ("False", False),
            ("  fAlSe \r\n ", False),
            ("fals", False),
            ("FaLs", False),
            ("fal", False),
            ("fa", False),
            ("f", False),
            ("F", False),
            ("0", False),
            ("  0  ", False),
            ("no", False),
            ("NO", False),
            ("nO", False),
            ("n", False),
            ("N", False),
            ("off", False),
            ("OFF", False),
            ("oFf", False),
            ("of", False),
            ("Of", False),
        ],
    )
    def test_valid_pg_booleans(self, raw_value: str, expected: bool) -> None:
        result = convert_pg_bool(raw_value)
        assert result is expected

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "o",
            "O",
            "truee",
            "falsee",
            "yess",
            "noo",
            "onn",
            "offf",
            "10",
            "00",
            "2",
            "-1",
            "invalid",
            "null",
            "default",
            "'true'",
            "true;",
            "on\u00a0",
            "\u00a0on",
            "fal\u017fe",
            "ye\u017f",
            "\u212a",
            "١",
            "１",
            *(f"{control}on{control}" for control in _DISALLOWED_CONTROL_WHITESPACE),
        ],
    )
    def test_invalid_pg_booleans(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid boolean value: .*Expected a PostgreSQL boolean value",
        ):
            convert_pg_bool(raw_value)

    @pytest.mark.parametrize("bad_input", [True, False, 1, 0, None, ["on"]])
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError, match="Expected a string value for boolean conversion"
        ):
            convert_pg_bool(bad_input)


class TestConvertInt:
    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("0", 0),
            ("+0", 0),
            ("-0", 0),
            ("42", 42),
            ("+42", 42),
            ("-42", -42),
            ("  12345  ", 12345),
            ("\r\n\t12345\t", 12345),
            ("0000000000000000000042", 42),
            ("0" * 5000 + "42", 42),
            ("+0000000000000000000042", 42),
            ("-0000000000000000000042", -42),
            ("0000000000000000000000", 0),
            ("9223372036854775807", (1 << 63) - 1),
            ("+9223372036854775807", (1 << 63) - 1),
            ("-9223372036854775808", -(1 << 63)),
            ("-000000000000000000009223372036854775808", -(1 << 63)),
        ],
    )
    def test_valid_integers(self, raw_value: str, expected: int) -> None:
        result = convert_int(raw_value)
        assert type(result) is int
        assert result == expected

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "+",
            "-",
            "+ 1",
            "- 1",
            "++1",
            "--1",
            "1_000",
            "1.0",
            "1e3",
            "0x10",
            "abc",
            "42\u00a0",
            "\u00a042",
            "١٢٣",
            "１２３",
            "9223372036854775808",
            "-9223372036854775809",
            "10000000000000000000",
            "-10000000000000000000",
            *(f"{control}42{control}" for control in _DISALLOWED_CONTROL_WHITESPACE),
        ],
    )
    def test_invalid_and_overflow_integers(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid integer value: .*Expected a signed 64-bit integer\.",
        ):
            convert_int(raw_value)

    @pytest.mark.parametrize("bad_input", [42, True, 3.14, None])
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError, match="Expected a string value for integer conversion"
        ):
            convert_int(bad_input)


class TestConvertDurationSeconds:
    @pytest.mark.parametrize(
        ("raw_value", "expected_seconds"),
        [
            ("0s", 0.0),
            ("0ms", 0.0),
            ("0us", 0.0),
            ("0ns", 0.0),
            ("0", 0.0),
            ("0000000000000000000000000s", 0.0),
            ("10s", 10.0),
            ("10S", 10.0),
            ("0010s", 10.0),
            ("00000000000000000000010s", 10.0),
            ("0" * 5000 + "5s", 5.0),
            ("  500ms  ", 0.5),
            ("500MS", 0.5),
            ("250us", 0.00025),
            ("250Us", 0.00025),
            ("1ns", 1e-9),
            ("500ns", 5e-7),
            ("2000NS", 2e-6),
            ("1500", 1.5),
            ("9223372036854775807ns", 9_223_372_036_854_775_807 / 1_000_000_000),
            ("9223372036854775808ns", 9_223_372_036_854_775_808 / 1_000_000_000),
            ("315576000000s", 315_576_000_000.0),
            ("315576000000000ms", 315_576_000_000.0),
            ("315576000000000", 315_576_000_000.0),
            ("315576000000000000us", 315_576_000_000.0),
            ("315576000000000000000ns", 315_576_000_000.0),
        ],
    )
    def test_valid_durations(self, raw_value: str, expected_seconds: float) -> None:
        result = convert_duration_seconds(raw_value)
        assert type(result) is float
        assert result == expected_seconds

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "s",
            "ms",
            "us",
            "ns",
            "-1s",
            "+1s",
            "-0s",
            "+0s",
            "-500",
            "+500",
            "10s\x00",
            "1.5s",
            "10 s",
            "1_0s",
            "10m",
            "1h",
            "1d",
            "10ss",
            "10sms",
            "null",
            "default",
            "10s\u00a0",
            "\u00a010s",
            "١٠s",
            *(f"{control}10s{control}" for control in _DISALLOWED_CONTROL_WHITESPACE),
        ],
    )
    def test_invalid_durations(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid duration value: .*\(or bare milliseconds\)\.",
        ) as exception_info:
            convert_duration_seconds(raw_value)
        assert repr(raw_value) in str(exception_info.value)

    @pytest.mark.parametrize(
        "raw_value",
        [
            "315576000001s",
            "315576000000001ms",
            "315576000000001",
            "315576000000000001us",
            "315576000000000000001ns",
            "1000000000000000000000ns",
        ],
    )
    def test_duration_bounds_rejected(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError, match="within supported Spanner bounds"
        ) as exception_info:
            convert_duration_seconds(raw_value)
        assert repr(raw_value) in str(exception_info.value)

    @pytest.mark.parametrize(
        "bad_input", [10, 10.0, datetime.timedelta(seconds=1), None]
    )
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError, match="Expected a string value for duration conversion"
        ):
            convert_duration_seconds(bad_input)

    @pytest.mark.parametrize(
        ("raw_value", "expected_seconds"),
        [
            ("0s", 0.0),
            ("0ms", 0.0),
            ("10s", 10.0),
            ("  500ms  ", 0.5),
            ("250us", 0.00025),
            ("1ns", 1e-9),
        ],
    )
    def test_valid_durations_requiring_unit(
        self, raw_value: str, expected_seconds: float
    ) -> None:
        result = convert_duration_seconds(raw_value, allow_bare_millis=False)
        assert type(result) is float
        assert result == expected_seconds

    @pytest.mark.parametrize("raw_value", ["0", "30", "1500", "315576000000"])
    def test_rejects_bare_numbers_when_unit_required(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=(
                r"Invalid duration value: .*"
                r"Expected a non-negative duration with unit s, ms, us, or ns\."
            ),
        ) as exception_info:
            convert_duration_seconds(raw_value, allow_bare_millis=False)
        assert repr(raw_value) in str(exception_info.value)

    @pytest.mark.parametrize("bad_flag", [1, 0, "false", None])
    def test_rejects_non_bool_allow_bare_millis(self, bad_flag: Any) -> None:
        with pytest.raises(TypeError, match="allow_bare_millis must be a bool"):
            convert_duration_seconds("10s", allow_bare_millis=bad_flag)  # type: ignore[arg-type]


class TestConvertString:
    @pytest.mark.parametrize("raw_value", ["", "   ", "hello", "tag=1&b=2", "utf8-✓"])
    def test_returns_string_unchanged(self, raw_value: str) -> None:
        assert convert_string(raw_value) == raw_value

    @pytest.mark.parametrize("bad_input", [None, 123, b"bytes", True])
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError, match="Expected a string value for string conversion"
        ):
            convert_string(bad_input)


class TestCreateEnumConverter:
    def test_builds_converter_for_custom_enum(self) -> None:
        converter = create_enum_converter(
            _SampleEnum,
            value_label="  sample mode  ",
            strip_prefix="MODE_",
            allow_compact=True,
            normalize_whitespace=True,
        )
        assert converter("MODE_ALPHA") is _SampleEnum.MODE_ALPHA
        assert converter("alpha") is _SampleEnum.MODE_ALPHA
        assert converter("mode beta test") is _SampleEnum.MODE_BETA_TEST
        assert converter("ModeBetaTest") is _SampleEnum.MODE_BETA_TEST
        assert converter("beta test") is _SampleEnum.MODE_BETA_TEST
        assert converter("BetaTest") is _SampleEnum.MODE_BETA_TEST
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid sample mode value: 'bad'\. Expected MODE_ALPHA or MODE_BETA_TEST\.",
        ):
            converter("bad")

    def test_supports_mixed_case_enum_members_and_prefix(self) -> None:
        converter = create_enum_converter(
            _MixedCaseEnum,
            value_label="mixed mode",
            strip_prefix="mode_",
            allow_compact=True,
            normalize_whitespace=True,
        )
        assert converter("mode_Alpha") is _MixedCaseEnum.mode_Alpha
        assert converter("MODE_ALPHA") is _MixedCaseEnum.mode_Alpha
        assert converter("alpha") is _MixedCaseEnum.mode_Alpha
        assert converter("mode beta test") is _MixedCaseEnum.Mode_Beta_Test
        assert converter("BetaTest") is _MixedCaseEnum.Mode_Beta_Test
        assert converter("MODEBETATEST") is _MixedCaseEnum.Mode_Beta_Test
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid mixed mode value: 'bad'\. Expected mode_Alpha or Mode_Beta_Test\.",
        ):
            converter("bad")

    def test_single_member_enum_formatting(self) -> None:
        converter = create_enum_converter(
            _SingleMemberEnum, value_label="single mode", strip_prefix=""
        )
        assert converter("only_mode") is _SingleMemberEnum.ONLY_MODE
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid single mode value: 'bad'\. Expected ONLY_MODE\.",
        ):
            converter("bad")

    @pytest.mark.parametrize(
        ("enum_type", "strip_prefix", "allow_compact", "valid_input", "expected"),
        [
            pytest.param(
                _PrefixEqualsNameEnum,
                "MODE",
                False,
                "mode",
                _PrefixEqualsNameEnum.MODE,
                id="strip_prefix_equals_member_name",
            ),
            pytest.param(
                _UnderscoreOnlyEnum,
                None,
                True,
                "_",
                _UnderscoreOnlyEnum._,
                id="compact_strips_underscore_only_member",
            ),
        ],
    )
    def test_skips_empty_derived_keys(
        self,
        enum_type: type[Enum],
        strip_prefix: Any,
        allow_compact: bool,
        valid_input: str,
        expected: Enum,
    ) -> None:
        converter = create_enum_converter(
            enum_type,
            value_label="edge mode",
            strip_prefix=strip_prefix,
            allow_compact=allow_compact,
        )
        assert converter(valid_input) is expected
        with pytest.raises(ProgrammingError, match="Invalid edge mode value"):
            converter("")
        with pytest.raises(ProgrammingError, match="Invalid edge mode value"):
            converter("   ")
        # Non-prefixed member names longer than strip_prefix must not be sliced.
        with pytest.raises(ProgrammingError, match="Invalid edge mode value"):
            converter("R_OPTION")

    @pytest.mark.parametrize(
        ("enum_type", "strip_prefix", "allow_compact", "expected_key"),
        [
            pytest.param(
                _CompactCollisionEnum,
                None,
                True,
                "FOOBAR",
                id="compact_collision",
            ),
            pytest.param(
                _PrefixCollisionEnum,
                "MODE_",
                False,
                "A",
                id="prefix_collision",
            ),
            pytest.param(
                _CaseCollisionEnum,
                None,
                False,
                "FOO",
                id="case_collision",
            ),
        ],
    )
    def test_rejects_ambiguous_key_collisions(
        self,
        enum_type: type[Enum],
        strip_prefix: Any,
        allow_compact: bool,
        expected_key: str,
    ) -> None:
        with pytest.raises(
            ValueError, match=rf"Duplicate enum lookup key '{expected_key}'"
        ):
            create_enum_converter(
                enum_type,
                value_label="collision mode",
                strip_prefix=strip_prefix,
                allow_compact=allow_compact,
            )

    @pytest.mark.parametrize(
        ("kwargs", "expected_error", "match_pattern"),
        [
            (
                {"enum_type": _EmptyEnum, "value_label": "empty mode"},
                ValueError,
                "enum_type must define at least one member",
            ),
            (
                {"enum_type": "not_an_enum", "value_label": "bad enum"},
                TypeError,
                "enum_type must be an Enum subclass",
            ),
            (
                {"enum_type": int, "value_label": "bad enum"},
                TypeError,
                "enum_type must be an Enum subclass",
            ),
            (
                {"enum_type": _SampleEnum.MODE_ALPHA, "value_label": "bad enum"},
                TypeError,
                "enum_type must be an Enum subclass",
            ),
            (
                {"enum_type": _SampleEnum, "value_label": 123},
                TypeError,
                "value_label must be a string",
            ),
            (
                {"enum_type": _SampleEnum, "value_label": ""},
                ValueError,
                "value_label must be a non-empty string",
            ),
            (
                {"enum_type": _SampleEnum, "value_label": "   "},
                ValueError,
                "value_label must be a non-empty string",
            ),
            (
                {
                    "enum_type": _SampleEnum,
                    "value_label": "sample",
                    "strip_prefix": 123,
                },
                TypeError,
                "strip_prefix must be a string or None",
            ),
            (
                {
                    "enum_type": _SampleEnum,
                    "value_label": "sample",
                    "allow_compact": "false",
                },
                TypeError,
                "allow_compact must be a bool",
            ),
            (
                {
                    "enum_type": _SampleEnum,
                    "value_label": "sample",
                    "normalize_whitespace": 1,
                },
                TypeError,
                "normalize_whitespace must be a bool",
            ),
        ],
    )
    def test_validates_factory_arguments(
        self,
        kwargs: dict[str, Any],
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        with pytest.raises(expected_error, match=match_pattern):
            create_enum_converter(**kwargs)

    def test_enum_with_alias_uses_canonical_members_only(self) -> None:
        converter = create_enum_converter(_AliasEnum, value_label="alias mode")
        assert converter("primary") is _AliasEnum.PRIMARY
        assert converter("secondary") is _AliasEnum.SECONDARY
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid alias mode value: 'PRIMARY_ALIAS'\. Expected PRIMARY or SECONDARY\.",
        ):
            converter("PRIMARY_ALIAS")

    def test_normalize_whitespace_without_allow_compact(self) -> None:
        converter = create_enum_converter(
            _SampleEnum,
            value_label="spaced mode",
            strip_prefix="MODE_",
            allow_compact=False,
            normalize_whitespace=True,
        )
        assert converter("mode beta test") is _SampleEnum.MODE_BETA_TEST
        assert converter("  beta   test  ") is _SampleEnum.MODE_BETA_TEST
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid spaced mode value: 'ModeBetaTest'\. Expected MODE_ALPHA or MODE_BETA_TEST\.",
        ):
            converter("ModeBetaTest")
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid spaced mode value: 'BetaTest'\. Expected MODE_ALPHA or MODE_BETA_TEST\.",
        ):
            converter("BetaTest")


class TestConvertAutocommitDmlMode:
    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("TRANSACTIONAL", AutocommitDmlMode.TRANSACTIONAL),
            ("transactional", AutocommitDmlMode.TRANSACTIONAL),
            ("  Transactional  ", AutocommitDmlMode.TRANSACTIONAL),
            ("PARTITIONED_NON_ATOMIC", AutocommitDmlMode.PARTITIONED_NON_ATOMIC),
            ("partitioned_non_atomic", AutocommitDmlMode.PARTITIONED_NON_ATOMIC),
            ("PartitionedNonAtomic", AutocommitDmlMode.PARTITIONED_NON_ATOMIC),
            ("  partitionednonatomic ", AutocommitDmlMode.PARTITIONED_NON_ATOMIC),
        ],
    )
    def test_valid_modes(self, raw_value: str, expected: AutocommitDmlMode) -> None:
        assert convert_autocommit_dml_mode(raw_value) is expected

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "UNKNOWN",
            "t_r_a_n_s_a_c_t_i_o_n_a_l",
            "partitioned non atomic",
            "partitioned__non__atomic",
            "1",
            "TRANSACTIONAL\u00a0",
            "tran\u017factional",
            "part\u0131tioned_non_atomic",
            *(
                f"{control}TRANSACTIONAL{control}"
                for control in _DISALLOWED_CONTROL_WHITESPACE
            ),
        ],
    )
    def test_invalid_modes(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=(
                r"Invalid autocommit DML mode value: .*"
                r"Expected TRANSACTIONAL or PARTITIONED_NON_ATOMIC\."
            ),
        ):
            convert_autocommit_dml_mode(raw_value)

    @pytest.mark.parametrize("member", list(AutocommitDmlMode))
    def test_accepts_every_enum_member_dynamically(
        self, member: AutocommitDmlMode
    ) -> None:
        assert convert_autocommit_dml_mode(member.name) is member
        assert convert_autocommit_dml_mode(member.name.lower()) is member

    @pytest.mark.parametrize(
        "bad_input", [AutocommitDmlMode.TRANSACTIONAL, 1, None, True]
    )
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError,
            match="Expected a string value for autocommit DML mode conversion",
        ):
            convert_autocommit_dml_mode(bad_input)


class TestConvertIsolationLevel:
    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            (
                "ISOLATION_LEVEL_UNSPECIFIED",
                TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            ),
            (
                "isolation_level_unspecified",
                TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            ),
            (
                "isolation level unspecified",
                TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            ),
            (
                "ISOLATIONLEVELUNSPECIFIED",
                TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            ),
            (
                "unspecified",
                TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
            ),
            ("SERIALIZABLE", TransactionOptions.IsolationLevel.SERIALIZABLE),
            ("  serializable  ", TransactionOptions.IsolationLevel.SERIALIZABLE),
            ("REPEATABLE_READ", TransactionOptions.IsolationLevel.REPEATABLE_READ),
            ("repeatable read", TransactionOptions.IsolationLevel.REPEATABLE_READ),
            (
                "  Repeatable   \t\r\n  Read  ",
                TransactionOptions.IsolationLevel.REPEATABLE_READ,
            ),
            ("RepeatableRead", TransactionOptions.IsolationLevel.REPEATABLE_READ),
        ],
    )
    def test_valid_isolation_levels(
        self, raw_value: str, expected: TransactionOptions.IsolationLevel
    ) -> None:
        assert convert_isolation_level(raw_value) is expected

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "READ_COMMITTED",
            "READ COMMITTED",
            "READ_UNCOMMITTED",
            "SNAPSHOT",
            "DEFAULT",
            "INVALID",
            "repeatable__read",
            "1",
            "SERIALIZABLE\u00a0",
            "\u017ferializable",
            "ser\u0131alizable",
            *(
                f"{control}SERIALIZABLE{control}"
                for control in _DISALLOWED_CONTROL_WHITESPACE
            ),
            *(f"REPEATABLE{control}READ" for control in _DISALLOWED_CONTROL_WHITESPACE),
        ],
    )
    def test_invalid_isolation_levels(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=(
                r"Invalid isolation level value: .*"
                r"Expected ISOLATION_LEVEL_UNSPECIFIED, SERIALIZABLE, or REPEATABLE_READ\."
            ),
        ):
            convert_isolation_level(raw_value)

    @pytest.mark.parametrize("member", list(TransactionOptions.IsolationLevel))
    def test_accepts_every_enum_member_dynamically(
        self, member: TransactionOptions.IsolationLevel
    ) -> None:
        assert convert_isolation_level(member.name) is member
        assert convert_isolation_level(member.name.lower()) is member

    @pytest.mark.parametrize(
        "bad_input",
        [TransactionOptions.IsolationLevel.SERIALIZABLE, 1, None, True],
    )
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError, match="Expected a string value for isolation level conversion"
        ):
            convert_isolation_level(bad_input)


class TestConvertRpcPriority:
    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("PRIORITY_UNSPECIFIED", RequestOptions.Priority.PRIORITY_UNSPECIFIED),
            ("unspecified", RequestOptions.Priority.PRIORITY_UNSPECIFIED),
            ("PRIORITY_LOW", RequestOptions.Priority.PRIORITY_LOW),
            ("low", RequestOptions.Priority.PRIORITY_LOW),
            ("PRIORITY_MEDIUM", RequestOptions.Priority.PRIORITY_MEDIUM),
            ("  Medium  ", RequestOptions.Priority.PRIORITY_MEDIUM),
            ("PRIORITY_HIGH", RequestOptions.Priority.PRIORITY_HIGH),
            ("HIGH", RequestOptions.Priority.PRIORITY_HIGH),
        ],
    )
    def test_valid_rpc_priorities(
        self, raw_value: str, expected: RequestOptions.Priority
    ) -> None:
        assert convert_rpc_priority(raw_value) is expected

    @pytest.mark.parametrize(
        "raw_value",
        [
            "",
            "   ",
            "CRITICAL",
            "PRIORITY_CRITICAL",
            "PRIORITYUNSPECIFIED",
            "PRIORITYLOW",
            "PRIORITYMEDIUM",
            "PRIORITYHIGH",
            "0",
            "1",
            "2",
            "3",
            "null",
            "HIGH\u00a0",
            "h\u0131gh",
            "un\u017fpecified",
            *(f"{control}HIGH{control}" for control in _DISALLOWED_CONTROL_WHITESPACE),
        ],
    )
    def test_invalid_rpc_priorities(self, raw_value: str) -> None:
        with pytest.raises(
            ProgrammingError,
            match=(
                r"Invalid RPC priority value: .*"
                r"Expected PRIORITY_UNSPECIFIED, PRIORITY_LOW, PRIORITY_MEDIUM, or PRIORITY_HIGH\."
            ),
        ):
            convert_rpc_priority(raw_value)

    @pytest.mark.parametrize("member", list(RequestOptions.Priority))
    def test_accepts_every_enum_member_dynamically(
        self, member: RequestOptions.Priority
    ) -> None:
        assert convert_rpc_priority(member.name) is member
        assert convert_rpc_priority(member.name.lower()) is member

    @pytest.mark.parametrize(
        "bad_input", [RequestOptions.Priority.PRIORITY_HIGH, 1, None, True]
    )
    def test_rejects_non_string(self, bad_input: Any) -> None:
        with pytest.raises(
            TypeError, match="Expected a string value for RPC priority conversion"
        ):
            convert_rpc_priority(bad_input)
