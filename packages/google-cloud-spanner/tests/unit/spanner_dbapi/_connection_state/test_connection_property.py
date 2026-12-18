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

"""Unit tests for PropertyAlias, ConnectionProperty, and ConnectionPropertyValue."""

from dataclasses import FrozenInstanceError
from decimal import Decimal
from enum import Enum, IntEnum
from fractions import Fraction
from typing import Any, Optional

import pytest

from google.cloud.spanner_dbapi._connection_state import (
    ConnectionProperty,
    ConnectionPropertyValue,
    PropertyAlias,
    PropertyContext,
    sanitize_property_conversion_error,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from tests.unit.spanner_dbapi._connection_state._helpers import (
    _convert_non_negative_int,
    _convert_string,
)


class TestPropertyAlias:
    def test_valid_alias_normalizes_case_and_whitespace(self) -> None:
        alias = PropertyAlias(
            name="  Request_Timeout  ",
            target="  STATEMENT_TIMEOUT  ",
            read_only=True,
        )
        assert alias.name == "request_timeout"
        assert alias.target == "statement_timeout"
        assert alias.read_only is True

    def test_valid_alias_targeting_extension_key(self) -> None:
        alias = PropertyAlias(name="legacy_opt", target="Spanner.My_Option")
        assert alias.name == "legacy_opt"
        assert alias.target == "spanner.my_option"
        assert alias.read_only is False

        spaced_alias = PropertyAlias(
            name="spaced_opt", target="  Spanner . My_Option  "
        )
        assert spaced_alias.target == "spanner.my_option"

    @pytest.mark.parametrize(
        ("name", "target", "expected_match"),
        [
            ("", "target", "alias name must be a non-empty string"),
            ("   ", "target", "alias name must be a non-empty string"),
            ("ext.name", "target", "cannot contain '.'"),
            ("name", "", "alias target must be a non-empty string"),
            ("name", "   ", "alias target must be a non-empty string"),
            ("name", "a.b.c", "is not a valid key"),
            ("name", ".target", "is not a valid key"),
            ("name", "target.", "is not a valid key"),
            ("name", "spanner.   ", "is not a valid key"),
            ("name", "   .option", "is not a valid key"),
            ("mode", "mode", 'alias "mode" cannot target itself'),
            ("  Mode ", " MODE ", 'alias "mode" cannot target itself'),
        ],
    )
    def test_invalid_alias_raises_value_error(
        self, name: str, target: str, expected_match: str
    ) -> None:
        with pytest.raises(ValueError, match=expected_match):
            PropertyAlias(name=name, target=target)

    def test_invalid_alias_argument_types_raise_type_error(self) -> None:
        with pytest.raises(TypeError, match="alias name must be a string"):
            PropertyAlias(name=123, target="target")  # type: ignore[arg-type]
        with pytest.raises(TypeError, match="alias target must be a string"):
            PropertyAlias(name="alias", target=123)  # type: ignore[arg-type]

    def test_property_alias_is_frozen(self) -> None:
        alias = PropertyAlias(name="timeout", target="statement_timeout")
        with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
            alias.target = "other"  # type: ignore[misc]


class TestConnectionProperty:
    def test_create_key_normalization_and_validation(self) -> None:
        assert ConnectionProperty.create_key(None, "my_property") == "my_property"
        assert ConnectionProperty.create_key("", "My_Property") == "my_property"
        assert (
            ConnectionProperty.create_key("MY_EXTENSION", "MY_PROPERTY")
            == "my_extension.my_property"
        )
        assert ConnectionProperty.create_key("  Ext  ", "  Name  ") == "ext.name"

        with pytest.raises(
            ValueError, match="property name must be a non-empty string"
        ):
            ConnectionProperty.create_key("my_extension", "")
        with pytest.raises(
            ValueError, match="property name must be a non-empty string"
        ):
            ConnectionProperty.create_key("my_extension", "   ")
        with pytest.raises(ValueError, match=r"cannot contain '\.'"):
            ConnectionProperty.create_key(None, "a.b")
        with pytest.raises(ValueError, match=r"cannot contain '\.'"):
            ConnectionProperty.create_key("a.b", "c")
        with pytest.raises(
            ValueError, match="property extension must be a non-empty string"
        ):
            ConnectionProperty.create_key("   ", "name")

    def test_create_property_normalizes_fields_and_invariants(self) -> None:
        connection_property = ConnectionProperty(
            name="  MY_PROP  ",
            extension="  MY_EXT  ",
            description="Test property.",
            default_value="initial",
            valid_values=("initial", "other"),
            null_allowed=False,
            context=PropertyContext.USER,
            converter=_convert_string,
        )
        assert connection_property.name == "my_prop"
        assert connection_property.extension == "my_ext"
        assert connection_property.key == "my_ext.my_prop"
        assert connection_property.has_extension is True
        assert str(connection_property) == "my_ext.my_prop"
        assert "my_ext.my_prop" in repr(connection_property)
        assert "initial" in repr(connection_property)

        no_extension_property = ConnectionProperty(
            name="plain",
            extension="",
            description="Plain property.",
            default_value=False,
        )
        assert no_extension_property.extension is None
        assert no_extension_property.has_extension is False
        assert no_extension_property.key == "plain"

        with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
            connection_property.default_value = "mutated"  # type: ignore[misc]

    def test_sensitive_property_repr_redacts_default_value(self) -> None:
        secret_property = ConnectionProperty(
            name="password",
            description="Connection password.",
            default_value="super_secret_default",
            context=PropertyContext.STARTUP,
            sensitive=True,
        )
        rendered = repr(secret_property)
        assert "<REDACTED>" in rendered
        assert "super_secret_default" not in rendered

    def test_equality_and_hashing_depend_only_on_normalized_key(self) -> None:
        property_one = ConnectionProperty(
            name="my_property",
            description="First description.",
            default_value="value_one",
            context=PropertyContext.STARTUP,
        )
        property_two = ConnectionProperty(
            name="MY_PROPERTY",
            description="Second description.",
            default_value="value_two",
            context=PropertyContext.USER,
        )
        extension_property_one = ConnectionProperty(
            name="my_property",
            extension="my_extension",
            description="Third description.",
            default_value="value_three",
        )
        extension_property_two = ConnectionProperty(
            name="MY_PROPERTY",
            extension="MY_EXTENSION",
            description="Fourth description.",
            default_value="value_four",
        )
        other_property = ConnectionProperty(
            name="other_property",
            description="Fifth description.",
            default_value="value_five",
        )

        assert property_one == property_two
        assert hash(property_one) == hash(property_two)
        assert extension_property_one == extension_property_two
        assert hash(extension_property_one) == hash(extension_property_two)
        assert property_one != extension_property_one
        assert property_one != other_property
        assert property_one != "my_property"
        assert len({property_one, property_two, extension_property_one}) == 2

    @pytest.mark.parametrize(
        ("kwargs", "expected_error", "match_pattern"),
        [
            (
                {
                    "name": "non_null",
                    "description": "Non-null property.",
                    "default_value": None,
                    "null_allowed": False,
                },
                ValueError,
                "default_value cannot be None when null_allowed is False",
            ),
            (
                {"name": "prop", "description": "   ", "default_value": "x"},
                ValueError,
                "property description must be a non-empty string",
            ),
            (
                {"name": "prop", "description": 123, "default_value": "x"},
                TypeError,
                "property description must be a string",
            ),
            (
                {
                    "name": "prop",
                    "extension": "ext",
                    "description": "Invalid internal.",
                    "default_value": "x",
                    "internal": True,
                },
                ValueError,
                "internal connection property cannot have an extension",
            ),
            (
                {
                    "name": "prop",
                    "description": "Empty valid values.",
                    "default_value": "x",
                    "valid_values": (),
                },
                ValueError,
                "valid_values must be None or non-empty",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid default.",
                    "default_value": "c",
                    "valid_values": ("a", "b"),
                },
                ValueError,
                "default_value is not valid",
            ),
            (
                {
                    "name": "prop",
                    "description": "Validator rejects default.",
                    "default_value": -1,
                    "validator": lambda candidate: candidate >= 0,
                },
                ValueError,
                "default_value is not valid",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid context.",
                    "default_value": "x",
                    "context": "USER",
                },
                TypeError,
                "property context must be a PropertyContext",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid converter.",
                    "default_value": "x",
                    "converter": "not_callable",
                },
                TypeError,
                "property converter must be callable",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid initial value converter.",
                    "default_value": "x",
                    "initial_value_converter": "not_callable",
                },
                TypeError,
                "property initial_value_converter must be callable",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid validator.",
                    "default_value": "x",
                    "validator": "not_callable",
                },
                TypeError,
                "property validator must be callable",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid value_type non-type.",
                    "default_value": "a",
                    "value_type": "str",
                },
                TypeError,
                "value_type must be None, a type, or a tuple of types",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid value_type empty tuple.",
                    "default_value": "a",
                    "value_type": (),
                },
                ValueError,
                "value_type must be None, a type, or a non-empty tuple of types",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid value_type tuple member.",
                    "default_value": "a",
                    "value_type": (str, "int"),
                },
                TypeError,
                "value_type must be None, a type, or a tuple of types",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid value_type NoneType.",
                    "default_value": None,
                    "null_allowed": True,
                    "value_type": type(None),
                },
                ValueError,
                "Use null_allowed=True instead of NoneType in value_type",
            ),
            (
                {
                    "name": "prop",
                    "description": "Invalid value_type tuple with NoneType.",
                    "default_value": "a",
                    "value_type": (str, type(None)),
                },
                ValueError,
                "Use null_allowed=True instead of NoneType in value_type",
            ),
            (
                {
                    "name": "prop",
                    "description": "Default mismatches value_type.",
                    "default_value": "not_an_int",
                    "value_type": int,
                },
                ValueError,
                "default_value is not valid",
            ),
            (
                {
                    "name": "prop",
                    "description": "valid_values mismatches value_type.",
                    "default_value": 1,
                    "value_type": int,
                    "valid_values": (1, True),
                },
                ValueError,
                'valid_values entry does not match value_type for connection property "prop"',
            ),
            *[
                (
                    {
                        "name": "prop",
                        "description": "Invalid sequence valid values.",
                        "default_value": "a",
                        "valid_values": invalid_sequence,
                    },
                    TypeError,
                    "valid_values must be a sequence or None",
                )
                for invalid_sequence in (
                    "ab",
                    b"ab",
                    bytearray(b"ab"),
                    memoryview(b"ab"),
                )
            ],
        ],
    )
    def test_constructor_validation_errors(
        self,
        kwargs: dict[str, Any],
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        with pytest.raises(expected_error, match=match_pattern):
            ConnectionProperty(**kwargs)

    def test_value_type_enforces_runtime_types_without_bool_or_enum_cross_matching(
        self,
    ) -> None:
        class SampleIntEnum(IntEnum):
            LOW = 1
            HIGH = 2

        class OtherIntEnum(IntEnum):
            OTHER = 1

        int_property = ConnectionProperty(
            name="max_retries",
            description="Integer count.",
            default_value=3,
            value_type=int,
        )
        assert int_property.value_type == (int,)
        assert int_property.is_valid_value(0) is True
        assert int_property.is_valid_value(True) is False
        assert int_property.is_valid_value(SampleIntEnum.LOW) is False
        assert int_property.is_valid_value(3.0) is False
        assert int_property.is_valid_value("3") is False
        assert int_property.is_valid_value(None) is False

        number_property = ConnectionProperty(
            name="timeout",
            description="Numeric timeout.",
            default_value=None,
            value_type=(int, float),
            null_allowed=True,
            validator=lambda candidate: candidate >= 0,
        )
        assert number_property.is_valid_value(None) is True
        assert number_property.is_valid_value(5) is True
        assert number_property.is_valid_value(2.5) is True
        assert number_property.is_valid_value(True) is False
        assert number_property.is_valid_value(SampleIntEnum.LOW) is False
        # Wrong runtime type is rejected before validator runs (no TypeError).
        assert number_property.is_valid_value("5s") is False
        assert number_property.is_valid_value(-1) is False

        bool_property = ConnectionProperty(
            name="autocommit",
            description="Autocommit flag.",
            default_value=False,
            value_type=bool,
        )
        assert bool_property.is_valid_value(True) is True
        assert bool_property.is_valid_value(1) is False

        enum_property = ConnectionProperty(
            name="level",
            description="Enum level.",
            default_value=SampleIntEnum.LOW,
            value_type=SampleIntEnum,
        )
        assert enum_property.is_valid_value(SampleIntEnum.HIGH) is True
        assert enum_property.is_valid_value(OtherIntEnum.OTHER) is False
        assert enum_property.is_valid_value(1) is False

        any_enum_property = ConnectionProperty(
            name="any_enum",
            description="Any Enum.",
            default_value=SampleIntEnum.LOW,
            value_type=Enum,
        )
        assert any_enum_property.is_valid_value(OtherIntEnum.OTHER) is True
        assert any_enum_property.is_valid_value(1) is False

        nullable_with_valid_values = ConnectionProperty(
            name="optional_tag",
            description="Optional constrained tag.",
            default_value=None,
            value_type=str,
            valid_values=(None, "fast", "slow"),
            null_allowed=True,
        )
        assert nullable_with_valid_values.is_valid_value(None) is True
        assert nullable_with_valid_values.is_valid_value("fast") is True
        assert nullable_with_valid_values.is_valid_value(123) is False

        internal_typed = ConnectionProperty.create_internal(
            name="_internal_tag",
            default_value=None,
            value_type=str,
        )
        assert internal_typed.is_valid_value(None) is True
        assert internal_typed.is_valid_value("tag") is True
        assert internal_typed.is_valid_value(123) is False

    def test_mixed_enum_and_primitive_value_type_rejects_unrelated_enums(self) -> None:
        class SampleIntEnum(IntEnum):
            LOW = 1
            HIGH = 2

        class OtherIntEnum(IntEnum):
            OTHER = 1

        class SampleStrEnum(str, Enum):
            FAST = "fast"

        class OtherStrEnum(str, Enum):
            OTHER = "fast"

        mixed_int_property = ConnectionProperty(
            name="level_or_int",
            description="Enum level or integer.",
            default_value=SampleIntEnum.LOW,
            value_type=(SampleIntEnum, int),
        )
        assert mixed_int_property.is_valid_value(SampleIntEnum.HIGH) is True
        assert mixed_int_property.is_valid_value(5) is True
        assert mixed_int_property.is_valid_value(OtherIntEnum.OTHER) is False
        assert mixed_int_property.is_valid_value(True) is False

        with pytest.raises(
            ValueError,
            match=r'valid_values entry does not match value_type for connection property "level_or_int"\.',
        ):
            ConnectionProperty(
                name="level_or_int",
                description="Enum level or integer.",
                default_value=SampleIntEnum.LOW,
                value_type=(SampleIntEnum, int),
                valid_values=(SampleIntEnum.LOW, OtherIntEnum.OTHER),
            )

        mixed_str_property = ConnectionProperty(
            name="mode_or_str",
            description="String enum or string.",
            default_value=SampleStrEnum.FAST,
            value_type=(SampleStrEnum, str),
        )
        assert mixed_str_property.is_valid_value(SampleStrEnum.FAST) is True
        assert mixed_str_property.is_valid_value("custom") is True
        assert mixed_str_property.is_valid_value(OtherStrEnum.OTHER) is False

        with pytest.raises(
            ValueError,
            match=r'valid_values entry does not match value_type for connection property "mode_or_str"\.',
        ):
            ConnectionProperty(
                name="mode_or_str",
                description="String enum or string.",
                default_value=SampleStrEnum.FAST,
                value_type=(SampleStrEnum, str),
                valid_values=(SampleStrEnum.FAST, OtherStrEnum.OTHER),
            )

    def test_valid_values_requires_exact_runtime_type(self) -> None:
        class FirstIntEnum(IntEnum):
            ALPHA = 0
            BETA = 1

        class SecondIntEnum(IntEnum):
            OTHER_ZERO = 0
            OTHER_ONE = 1

        cases: list[tuple[Any, list[Any], list[Any], list[Any]]] = [
            (False, [True, False], [True, False], [1, 0, FirstIntEnum.BETA]),
            (
                0,
                [0, 1, 2],
                [0, 1],
                [
                    False,
                    True,
                    1.0,
                    FirstIntEnum.BETA,
                    Decimal(1),
                    Fraction(1, 1),
                    complex(1, 0),
                ],
            ),
            (
                FirstIntEnum.ALPHA,
                [FirstIntEnum.ALPHA, FirstIntEnum.BETA],
                [FirstIntEnum.ALPHA, FirstIntEnum.BETA],
                [SecondIntEnum.OTHER_ONE, 1, 1.0, True],
            ),
            (
                1.0,
                [1.0, 2.5],
                [1.0, 2.5],
                [
                    1,
                    True,
                    FirstIntEnum.BETA,
                    Decimal("1.0"),
                    Fraction(1, 1),
                    complex(1.0, 0.0),
                ],
            ),
            (b"ok", [b"ok"], [b"ok"], [bytearray(b"ok"), memoryview(b"ok")]),
        ]
        for default_value, valid_values, accepted, rejected in cases:
            connection_property = ConnectionProperty(
                name="typed_prop",
                description="Typed property.",
                default_value=default_value,
                valid_values=valid_values,
            )
            assert isinstance(connection_property.valid_values, tuple)
            for candidate in accepted:
                assert connection_property.is_valid_value(candidate) is True
            for candidate in rejected:
                assert connection_property.is_valid_value(candidate) is False

    def test_valid_values_defensively_copies_mutable_sequence(self) -> None:
        mutable_values = ["a", "b"]
        list_property = ConnectionProperty(
            name="from_list",
            description="From list.",
            default_value="a",
            valid_values=mutable_values,
        )
        mutable_values.append("c")
        assert list_property.valid_values == ("a", "b")
        assert list_property.is_valid_value("c") is False

    def test_nullable_property_with_valid_values_and_validator(self) -> None:
        nullable_property: ConnectionProperty[Optional[int]] = ConnectionProperty(
            name="timeout",
            description="Optional timeout.",
            default_value=None,
            valid_values=(1, 5, 10),
            null_allowed=True,
            validator=lambda candidate: isinstance(candidate, int) and candidate > 0,
        )
        assert nullable_property.is_valid_value(None) is True
        assert nullable_property.is_valid_value(5) is True
        assert nullable_property.is_valid_value(2) is False
        assert nullable_property.is_valid_value(True) is False

    def test_convert_parses_and_validates_non_sensitive_values(self) -> None:
        int_property = ConnectionProperty(
            name="max_retries",
            description="Retry count.",
            default_value=3,
            converter=_convert_non_negative_int,
            validator=lambda candidate: candidate <= 10,
        )
        assert int_property.convert("5") == 5

        with pytest.raises(TypeError, match="String value expected"):
            int_property.convert(5)  # type: ignore[arg-type]
        with pytest.raises(
            ProgrammingError,
            match='Invalid value for connection property "max_retries": must be non-negative: -1',
        ) as conversion_error:
            int_property.convert("-1")
        assert isinstance(conversion_error.value.__cause__, ValueError)
        with pytest.raises(
            ProgrammingError,
            match='Invalid value 20 for connection property "max_retries"',
        ):
            int_property.convert("20")

        restricted_string = ConnectionProperty(
            name="mode",
            description="Mode.",
            default_value="fast",
            valid_values=("fast", "slow"),
            converter=_convert_string,
        )
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid value 'exact=5s' for connection property \"mode\"\.",
        ):
            restricted_string.convert("exact=5s")

        no_converter_property = ConnectionProperty(
            name="raw_only",
            description="No converter.",
            default_value=1,
        )
        with pytest.raises(
            ProgrammingError, match="does not support string conversion"
        ):
            no_converter_property.convert("1")
        with pytest.raises(
            ProgrammingError, match="does not support string conversion"
        ):
            no_converter_property.convert_initial_value("1")

    def test_convert_initial_value_defaults_to_converter_and_supports_override(
        self,
    ) -> None:
        default_converter_property = ConnectionProperty(
            name="retries",
            description="Retry count.",
            default_value=3,
            converter=_convert_non_negative_int,
            validator=lambda candidate: candidate <= 10,
        )
        assert default_converter_property.convert_initial_value("5") == 5
        with pytest.raises(
            ProgrammingError,
            match='Invalid value 20 for connection property "retries"',
        ):
            default_converter_property.convert_initial_value("20")

        def parse_prefixed_int(raw_value: str) -> int:
            if not raw_value.startswith("v="):
                raise ValueError(f"missing prefix: {raw_value}")
            return _convert_non_negative_int(raw_value[2:])

        overridden_property = ConnectionProperty(
            name="custom_count",
            description="Count with distinct startup parser.",
            default_value=0,
            converter=_convert_non_negative_int,
            initial_value_converter=parse_prefixed_int,
            validator=lambda candidate: candidate <= 10,
        )
        assert overridden_property.convert("7") == 7
        assert overridden_property.convert_initial_value("v=7") == 7
        with pytest.raises(
            ProgrammingError,
            match='Invalid value for connection property "custom_count": missing prefix: 7',
        ) as conversion_error:
            overridden_property.convert_initial_value("7")
        assert isinstance(conversion_error.value.__cause__, ValueError)
        with pytest.raises(
            ProgrammingError,
            match='Invalid value 12 for connection property "custom_count"',
        ):
            overridden_property.convert_initial_value("v=12")
        with pytest.raises(TypeError, match="String value expected"):
            overridden_property.convert_initial_value(7)  # type: ignore[arg-type]

        initial_only_property = ConnectionProperty(
            name="startup_only_parse",
            description="Supports only startup string parsing.",
            default_value=0,
            initial_value_converter=parse_prefixed_int,
        )
        assert initial_only_property.convert_initial_value("v=4") == 4
        with pytest.raises(
            ProgrammingError, match="does not support string conversion"
        ):
            initial_only_property.convert("v=4")

        sensitive_initial_property = ConnectionProperty(
            name="secret_startup",
            description="Sensitive startup property.",
            default_value="",
            sensitive=True,
            initial_value_converter=lambda raw_value: (_ for _ in ()).throw(
                ValueError(f"bad secret {raw_value}")
            ),
        )
        with pytest.raises(
            ProgrammingError,
            match=r'^Invalid value for connection property "secret_startup"\.$',
        ) as sensitive_error:
            sensitive_initial_property.convert_initial_value("top_secret_value")
        assert "top_secret_value" not in str(sensitive_error.value)
        assert sensitive_error.value.__cause__ is None
        assert sensitive_error.value.__context__ is None

    @pytest.mark.parametrize(
        ("property_kwargs", "raw_input", "secret_fragment"),
        [
            (
                {
                    "name": "api_token",
                    "default_value": None,
                    "null_allowed": True,
                    "converter": lambda raw_value: (_ for _ in ()).throw(
                        ValueError(f"bad token {raw_value}")
                    ),
                },
                "my_super_secret_token",
                "my_super_secret_token",
            ),
            (
                {
                    "name": "restricted_secret",
                    "default_value": "allowed",
                    "valid_values": ("allowed",),
                    "converter": _convert_string,
                },
                "leaked_secret_value",
                "leaked_secret_value",
            ),
            (
                {
                    "name": "secret_prog_error",
                    "default_value": "",
                    "converter": lambda raw_value: (_ for _ in ()).throw(
                        ProgrammingError(f"leaked_secret {raw_value}")
                    ),
                },
                "plain_secret_token",
                "leaked_secret",
            ),
            (
                {
                    "name": "secret_validator_error",
                    "default_value": "ok",
                    "converter": _convert_string,
                    "validator": lambda candidate: (
                        True
                        if candidate == "ok"
                        else (_ for _ in ()).throw(
                            ValueError(f"bad validator secret {candidate}")
                        )
                    ),
                },
                "validator_secret_123",
                "bad validator secret",
            ),
        ],
    )
    def test_convert_redacts_errors_for_sensitive_properties(
        self,
        property_kwargs: dict[str, Any],
        raw_input: str,
        secret_fragment: str,
    ) -> None:
        secret_property = ConnectionProperty(
            description="Sensitive property.",
            sensitive=True,
            **property_kwargs,
        )
        with pytest.raises(
            ProgrammingError,
            match=rf'^Invalid value for connection property "{secret_property.key}"\.$',
        ) as exception_info:
            secret_property.convert(raw_input)
        assert secret_fragment not in str(exception_info.value)
        assert raw_input not in str(exception_info.value)
        assert exception_info.value.__cause__ is None
        assert exception_info.value.__context__ is None

    def test_validate_value_redacts_validator_exception_only_for_sensitive_property(
        self,
    ) -> None:
        def raising_validator(candidate: str) -> bool:
            if candidate == "ok":
                return True
            raise ValueError(f"leaked secret {candidate}")

        sensitive_property = ConnectionProperty(
            name="api_key",
            description="Sensitive key.",
            default_value="ok",
            sensitive=True,
            validator=raising_validator,
        )
        with pytest.raises(
            ProgrammingError,
            match=r'^Invalid value for connection property "api_key"\.$',
        ) as exception_info:
            sensitive_property.validate_value("sk-live-secret")
        assert "sk-live-secret" not in str(exception_info.value)
        assert exception_info.value.__cause__ is None
        assert exception_info.value.__context__ is None

        non_sensitive_property = ConnectionProperty(
            name="public_key",
            description="Non-sensitive key.",
            default_value="ok",
            sensitive=False,
            validator=raising_validator,
        )
        with pytest.raises(ValueError, match="leaked secret bad-public"):
            non_sensitive_property.validate_value("bad-public")

    def test_convert_when_converter_returns_none(self) -> None:
        nullable_none_converter: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="nullable_none_return",
            description="Nullable converter returning None.",
            default_value=None,
            null_allowed=True,
            converter=lambda _raw_value: None,
        )
        assert nullable_none_converter.convert("anything") is None

        non_null_none_converter = ConnectionProperty(
            name="non_null_none_return",
            description="Non-null converter returning None.",
            default_value="fallback",
            null_allowed=False,
            converter=lambda _raw_value: None,  # type: ignore[arg-type,return-value]
        )
        with pytest.raises(
            ProgrammingError,
            match='Invalid value None for connection property "non_null_none_return"',
        ):
            non_null_none_converter.convert("anything")

    def test_sanitize_property_conversion_error_behavior(self) -> None:
        original = ProgrammingError("custom parse error")
        assert sanitize_property_conversion_error("prop", original) is original

        redacted = sanitize_property_conversion_error("prop", original, sensitive=True)
        assert redacted is not original
        assert "custom parse error" not in str(redacted)
        assert str(redacted) == 'Invalid value for connection property "prop".'

        wrapped = sanitize_property_conversion_error("prop", ValueError("bad integer"))
        assert str(wrapped) == (
            'Invalid value for connection property "prop": bad integer'
        )
        assert PropertyContext.USER != 1
        assert PropertyContext.STARTUP != 0

    def test_create_internal_helper(self) -> None:
        internal_property = ConnectionProperty.create_internal("  Active_Tag  ", None)
        assert internal_property.internal is True
        assert internal_property.key == "active_tag"
        assert internal_property.name == "active_tag"
        assert internal_property.extension is None
        assert internal_property.null_allowed is True
        assert internal_property.default_value is None
        assert internal_property.has_default_value is True
        assert internal_property.context is PropertyContext.USER
        assert internal_property.converter is None
        assert internal_property.initial_value_converter is None

        with pytest.raises(ValueError, match=r"cannot contain '\.'"):
            ConnectionProperty.create_internal("spanner.internal_tag", None)
        with pytest.raises(
            ValueError, match="property name must be a non-empty string"
        ):
            ConnectionProperty.create_internal("   ", None)

        nullable_non_none = ConnectionProperty.create_internal(
            "optional_internal", "default_text", null_allowed=True
        )
        assert nullable_non_none.null_allowed is True
        assert nullable_non_none.is_valid_value(None) is True

        with pytest.raises(
            ValueError, match="default_value cannot be None when null_allowed is False"
        ):
            ConnectionProperty.create_internal(
                "invalid_internal", None, null_allowed=False
            )


class TestConnectionPropertyValue:
    def test_of_immutability_and_repr(self) -> None:
        connection_property = ConnectionProperty(
            name="mode",
            description="Mode property.",
            default_value="a",
            valid_values=("a", "b"),
        )
        value_cell = ConnectionPropertyValue.of(connection_property, "b")
        assert value_cell.property is connection_property
        assert value_cell.value == "b"
        assert value_cell.reset_value == "b"
        assert value_cell.has_value is True
        assert value_cell.has_reset_value is True
        assert value_cell.remove_at_reset is False
        assert value_cell.removed is False
        assert repr(value_cell) == (
            "ConnectionPropertyValue(property='mode', reset_value='b', "
            "has_reset_value=True, value='b', has_value=True, "
            "remove_at_reset=False, removed=False)"
        )

        removable_cell = ConnectionPropertyValue(
            property=connection_property,
            reset_value="b",
            has_reset_value=True,
            value="b",
            has_value=True,
            remove_at_reset=True,
            removed=True,
        )
        assert repr(removable_cell) == (
            "ConnectionPropertyValue(property='mode', reset_value='b', "
            "has_reset_value=True, value='b', has_value=True, "
            "remove_at_reset=True, removed=True)"
        )

        # Frozen dataclass prevents both attribute assignment and deletion.
        for field_name, replacement_value in (
            ("property", "corrupted"),
            ("reset_value", "a"),
            ("has_reset_value", False),
            ("value", "a"),
            ("has_value", False),
            ("remove_at_reset", True),
            ("removed", True),
        ):
            with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
                setattr(value_cell, field_name, replacement_value)
            with pytest.raises(FrozenInstanceError, match="cannot delete field"):
                delattr(value_cell, field_name)

        with pytest.raises(ProgrammingError, match="Invalid value 'c'"):
            ConnectionPropertyValue.of(connection_property, "c")

        with pytest.raises(
            TypeError, match="connection_property must be a ConnectionProperty"
        ):
            ConnectionPropertyValue.of("not_a_property", "a")  # type: ignore[arg-type]

    def test_sensitive_value_repr_redacts_secrets(self) -> None:
        secret_property = ConnectionProperty(
            name="credentials",
            description="Credentials.",
            default_value="",
            context=PropertyContext.STARTUP,
            sensitive=True,
        )
        cell = ConnectionPropertyValue.of(secret_property, "PRIVATE_KEY_MATERIAL")
        rendered = repr(cell)
        assert "reset_value=<REDACTED>" in rendered
        assert "value=<REDACTED>" in rendered
        assert "PRIVATE_KEY_MATERIAL" not in rendered

    def test_equality_and_hashing(self) -> None:
        property_one = ConnectionProperty(
            name="mode", description="Mode.", default_value="a"
        )
        property_two = ConnectionProperty(
            name="other_mode", description="Other mode.", default_value="a"
        )
        cell_a = ConnectionPropertyValue.of(property_one, "x")
        cell_a_duplicate = ConnectionPropertyValue.of(property_one, "x")
        cell_b = ConnectionPropertyValue.of(property_one, "y")
        cell_other_property = ConnectionPropertyValue.of(property_two, "x")

        assert cell_a == cell_a_duplicate
        assert hash(cell_a) == hash(cell_a_duplicate)
        assert cell_a != cell_b
        assert cell_a != cell_other_property
        assert len({cell_a, cell_a_duplicate, cell_b, cell_other_property}) == 3
