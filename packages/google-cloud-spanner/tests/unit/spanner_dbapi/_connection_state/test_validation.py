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

"""Unit tests for defensive input validation and edge cases."""

from collections.abc import Callable
from typing import Any, Optional

import pytest

from google.cloud.spanner_dbapi._connection_state import (
    ConnectionProperty,
    ConnectionPropertyValue,
    ConnectionState,
    ConnectionStateType,
    PropertyAlias,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from tests.unit.spanner_dbapi._connection_state._helpers import _convert_string


def _sample_property() -> ConnectionProperty[str]:
    return ConnectionProperty(
        name="my_property",
        description="Test property.",
        default_value="a",
        converter=_convert_string,
    )


class TestConstructorValidation:
    @pytest.mark.parametrize(
        ("kwargs", "expected_error", "match_pattern"),
        [
            (
                {"properties": [_sample_property()]},
                TypeError,
                "properties must be a mapping",
            ),
            ({"initial_values": []}, TypeError, "initial_values must be a mapping"),
            (
                {"default_type": "TRANSACTIONAL"},
                TypeError,
                "default_type must be a ConnectionStateType",
            ),
            (
                {"default_type": ConnectionStateType.DEFAULT},
                ValueError,
                "default_type must be TRANSACTIONAL or NON_TRANSACTIONAL",
            ),
            ({"aliases": [("a", "b")]}, TypeError, "aliases must be a mapping"),
        ],
    )
    def test_rejects_invalid_container_and_default_type(
        self,
        kwargs: dict[str, Any],
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        with pytest.raises(expected_error, match=match_pattern):
            ConnectionState(**kwargs)

    def test_rejects_invalid_properties_and_initial_value_entries(self) -> None:
        my_property = _sample_property()

        with pytest.raises(ValueError, match="does not match ConnectionProperty key"):
            ConnectionState(properties={"wrong_key": my_property})
        with pytest.raises(TypeError, match="must be a ConnectionProperty"):
            ConnectionState(properties={"my_property": "not_a_property"})  # type: ignore[dict-item]
        with pytest.raises(TypeError, match="properties keys must be strings"):
            ConnectionState(properties={123: my_property})  # type: ignore[dict-item]
        with pytest.raises(TypeError, match="properties keys must be strings"):
            ConnectionState(properties={123: "not_a_property"})  # type: ignore[dict-item]

        with pytest.raises(ValueError, match="does not match property key"):
            ConnectionState(
                properties={my_property.key: my_property},
                initial_values={
                    "wrong_key": ConnectionPropertyValue.of(my_property, "b")
                },
            )
        with pytest.raises(
            ProgrammingError, match='Unrecognized configuration property "my_property"'
        ):
            ConnectionState(
                properties={},
                initial_values={
                    my_property.key: ConnectionPropertyValue.of(my_property, "b")
                },
            )
        with pytest.raises(TypeError, match="must be a ConnectionPropertyValue"):
            ConnectionState(
                properties={my_property.key: my_property},
                initial_values={my_property.key: "not_a_value"},  # type: ignore[dict-item]
            )
        with pytest.raises(TypeError, match="initial_values keys must be strings"):
            ConnectionState(
                properties={my_property.key: my_property},
                initial_values={123: ConnectionPropertyValue.of(my_property, "b")},  # type: ignore[dict-item]
            )
        with pytest.raises(TypeError, match="initial_values keys must be strings"):
            ConnectionState(
                properties={my_property.key: my_property},
                initial_values={123: "not_a_value"},  # type: ignore[dict-item]
            )

    @pytest.mark.parametrize(
        ("aliases", "expected_error", "match_pattern"),
        [
            ({"bad": 123}, TypeError, "Invalid alias definition"),
            ({"bad": ("my_property",)}, TypeError, "Invalid alias definition"),
            (
                {"bad": ("my_property", True, False)},
                TypeError,
                "Invalid alias definition",
            ),
            ({"bad": (123, True)}, TypeError, "Invalid alias definition"),
            ({"bad": ("my_property", 1)}, TypeError, "Invalid alias definition"),
            (
                {"wrong": PropertyAlias(name="actual", target="my_property")},
                ValueError,
                "does not match alias name",
            ),
            ({123: "my_property"}, TypeError, "Alias names must be strings"),
            ({"bad_target": ""}, ValueError, "alias target must be a non-empty string"),
        ],
    )
    def test_rejects_invalid_aliases(
        self,
        aliases: dict[Any, Any],
        expected_error: type[Exception],
        match_pattern: str,
    ) -> None:
        with pytest.raises(expected_error, match=match_pattern):
            ConnectionState(aliases=aliases)

    def test_rejects_duplicate_case_variant_keys_and_alias_collisions(self) -> None:
        my_property = _sample_property()
        other_same_key = ConnectionProperty(
            name="MY_PROPERTY", description="Duplicate definition.", default_value="b"
        )
        other_property = ConnectionProperty(
            name="other_property", description="Other property.", default_value="b"
        )

        with pytest.raises(
            ValueError, match='Duplicate connection property "my_property"'
        ):
            ConnectionState(
                properties={"my_property": my_property, "MY_PROPERTY": other_same_key}
            )
        with pytest.raises(
            ValueError,
            match='Duplicate initial value for connection property "my_property"',
        ):
            ConnectionState(
                properties={my_property.key: my_property},
                initial_values={
                    "my_property": ConnectionPropertyValue.of(my_property, "a"),
                    "MY_PROPERTY": ConnectionPropertyValue.of(my_property, "b"),
                },
            )
        with pytest.raises(
            ValueError, match='Duplicate connection property alias "my_alias"'
        ):
            ConnectionState(
                properties={my_property.key: my_property},
                aliases={"my_alias": "my_property", "MY_ALIAS": "my_property"},
            )
        with pytest.raises(
            ValueError,
            match='Alias "my_property" collides with registered connection property "my_property"',
        ):
            ConnectionState(
                properties={
                    my_property.key: my_property,
                    other_property.key: other_property,
                },
                aliases={"MY_PROPERTY": "other_property"},
            )

    def test_skips_none_entries(self) -> None:
        my_property = _sample_property()
        state = ConnectionState(
            properties={"none_prop": None, my_property.key: my_property},  # type: ignore[dict-item]
            initial_values={"none_init": None},  # type: ignore[dict-item]
            aliases={"none_alias": None},  # type: ignore[dict-item]
        )
        assert state.get_value(my_property) == "a"
        with pytest.raises(
            ProgrammingError, match='Unrecognized configuration property "none_prop"'
        ):
            state.get_property_value_by_name(None, "none_prop")
        with pytest.raises(
            ProgrammingError, match='Unrecognized configuration property "none_alias"'
        ):
            state.get_property_value_by_name(None, "none_alias")

    def test_normalizes_whitespace_and_case_for_mapping_keys(self) -> None:
        my_property = ConnectionProperty(
            name="my_prop",
            description="Normalized mapping test.",
            default_value="default_v",
            converter=_convert_string,
        )
        state = ConnectionState(
            properties={"  MY_PROP  ": my_property},
            initial_values={
                "  My_Prop ": ConnectionPropertyValue.of(my_property, "startup_v")
            },
            aliases={"  MY_ALIAS ": "  MY_PROP "},
        )
        assert state.get_value(my_property) == "startup_v"
        assert state.get_property_value_by_name(None, "my_prop").value == "startup_v"
        assert state.get_property_value_by_name(None, "my_alias").value == "startup_v"
        state.set_string_value(
            None,
            "my_alias",
            "updated_v",
            in_transaction=False,
        )
        assert state.get_value(my_property) == "updated_v"


class TestMethodArgumentValidation:
    @pytest.mark.parametrize(
        "invoke",
        [
            lambda state: state.get_value("my_property"),
            lambda state: state.try_get_value("my_property"),
            lambda state: state.set_value("my_property", "b", in_transaction=False),
            lambda state: state.set_internal_value(
                "my_property", "b", in_transaction=False
            ),
            lambda state: state.set_internal_default_value(
                "my_property", in_transaction=False
            ),
        ],
    )
    def test_typed_methods_reject_non_property_argument(
        self, invoke: Callable[[ConnectionState], Any]
    ) -> None:
        my_property = _sample_property()
        state = ConnectionState(properties={my_property.key: my_property})
        with pytest.raises(
            TypeError, match="connection_property must be a ConnectionProperty"
        ):
            invoke(state)

    def test_typed_getters_reject_unknown_property(self) -> None:
        my_property = _sample_property()
        unknown_property = ConnectionProperty(
            name="unknown_property",
            description="Unregistered property.",
            default_value="a",
        )
        state = ConnectionState(properties={my_property.key: my_property})

        with pytest.raises(
            ProgrammingError,
            match='Unrecognized configuration property "unknown_property"',
        ):
            state.get_value(unknown_property)
        with pytest.raises(
            ProgrammingError,
            match='Unrecognized configuration property "unknown_property"',
        ):
            state.get_property_value(unknown_property)

    @pytest.mark.parametrize(
        "invoke",
        [
            lambda state: state.set_string_value(
                None,
                "my_property",
                123,
                in_transaction=False,
            ),
            lambda state: state.set_local_string_value(
                None, "my_property", 123, in_transaction=True
            ),
            lambda state: state.set_statement_scoped_string_value(
                None, "my_property", 123
            ),
        ],
    )
    def test_string_setters_reject_non_str_value(
        self, invoke: Callable[[ConnectionState], Any]
    ) -> None:
        my_property = _sample_property()
        state = ConnectionState(properties={my_property.key: my_property})
        with pytest.raises(TypeError, match="Property string value must be a str"):
            invoke(state)

    def test_lookup_and_alias_methods_reject_invalid_identifiers(self) -> None:
        my_property = _sample_property()
        state = ConnectionState(properties={my_property.key: my_property})

        with pytest.raises(
            ProgrammingError, match="property name must be a non-empty string"
        ):
            state.find_property(None, "")
        with pytest.raises(TypeError, match="property name must be a string"):
            state.find_property(None, 123)  # type: ignore[arg-type]
        with pytest.raises(
            TypeError, match="property extension must be None or a string"
        ):
            state.find_property(123, "my_property")  # type: ignore[arg-type]
        with pytest.raises(
            ProgrammingError,
            match='Unrecognized configuration property "unknown_property"',
        ):
            state.find_property(None, "unknown_property")
        with pytest.raises(ValueError, match="alias name must be a non-empty string"):
            state.add_alias("", "my_property")
        with pytest.raises(
            ValueError,
            match='Alias "my_property" collides with registered connection property "my_property"',
        ):
            state.add_alias("MY_PROPERTY", "other_property")

    @pytest.mark.parametrize(
        ("dotted_extension", "dotted_name"),
        [
            ("my_ext1.my_ext2", "my_prop"),
            ("my_ext1", "my_ext2.my_prop"),
            (None, "my_ext1.my_ext2.my_prop"),
        ],
    )
    def test_string_apis_reject_embedded_dots(
        self, dotted_extension: Optional[str], dotted_name: str
    ) -> None:
        my_property = _sample_property()
        state = ConnectionState(properties={my_property.key: my_property})

        with pytest.raises(ProgrammingError, match=r"cannot contain '\.'"):
            state.set_string_value(
                dotted_extension,
                dotted_name,
                "bla",
                in_transaction=False,
            )
        with pytest.raises(ProgrammingError, match=r"cannot contain '\.'"):
            state.find_property(dotted_extension, dotted_name)

    @pytest.mark.parametrize(
        "invoke",
        [
            lambda state, prop: state.set_internal_value(prop, "b"),  # type: ignore[call-arg]
            lambda state, prop: state.set_internal_default_value(prop),  # type: ignore[call-arg]
            lambda state, prop: state.set_local_value(prop, "b"),  # type: ignore[call-arg]
            lambda state, prop: state.set_local_default_value(prop),  # type: ignore[call-arg]
            lambda state, prop: state.reset_local_value(prop),  # type: ignore[call-arg]
            lambda state, _prop: state.set_local_string_value(None, "my_property", "b"),  # type: ignore[call-arg]
        ],
    )
    def test_local_and_internal_methods_require_in_transaction(
        self, invoke: Callable[[ConnectionState, ConnectionProperty[str]], Any]
    ) -> None:
        my_property = _sample_property()
        state = ConnectionState(properties={my_property.key: my_property})
        with pytest.raises(TypeError, match="in_transaction"):
            invoke(state, my_property)


class TestPropertyAndValueEdgeCases:
    def test_buggy_validator_exceptions_propagate(self) -> None:
        def failing_validator(candidate: Any) -> bool:
            if candidate == "type_err":
                raise TypeError("bad type")
            if candidate == "val_err":
                raise ValueError("bad value")
            return True

        validated_property = ConnectionProperty(
            name="validated",
            description="Validated property.",
            default_value="ok",
            validator=failing_validator,
        )
        with pytest.raises(TypeError, match="bad type"):
            validated_property.is_valid_value("type_err")
        with pytest.raises(ValueError, match="bad value"):
            validated_property.is_valid_value("val_err")

    def test_non_sensitive_converter_programming_error_is_preserved(self) -> None:
        direct_error = ProgrammingError("direct parser error")
        direct_error_property = ConnectionProperty(
            name="direct",
            description="Direct error property.",
            default_value="ok",
            converter=lambda _raw: (_ for _ in ()).throw(direct_error),
        )
        with pytest.raises(
            ProgrammingError, match="direct parser error"
        ) as exception_info:
            direct_error_property.convert("bad")
        assert exception_info.value is direct_error

    def test_create_initial_value_validation_and_unset_defaults(self) -> None:
        unset_default_property = ConnectionProperty(
            name="unset_default",
            description="Unset default property.",
            default_value="fallback",
            has_default_value=False,
            valid_values=("valid_one", "valid_two"),
        )
        other_property = ConnectionProperty(
            name="other", description="Other property.", default_value="x"
        )

        with pytest.raises(TypeError, match="must be a ConnectionPropertyValue"):
            unset_default_property.create_initial_value("bad")  # type: ignore[arg-type]
        with pytest.raises(ValueError, match='does not match "unset_default"'):
            unset_default_property.create_initial_value(
                ConnectionPropertyValue.of(other_property, "x")  # type: ignore[arg-type]
            )
        default_entry = unset_default_property.create_default_value()
        copied_initial = unset_default_property.create_initial_value(default_entry)
        assert copied_initial.has_value is False
        assert copied_initial.has_reset_value is False

        removed_entry = ConnectionPropertyValue(
            property=other_property,
            reset_value="x",
            has_reset_value=True,
            value="x",
            has_value=True,
            removed=True,
        )
        with pytest.raises(ValueError, match="cannot be marked as removed"):
            other_property.create_initial_value(removed_entry)

        invalid_none_entry = ConnectionPropertyValue(
            property=other_property,
            reset_value=None,  # type: ignore[arg-type]
            has_reset_value=False,
            value=None,  # type: ignore[arg-type]
            has_value=False,
        )
        with pytest.raises(
            ProgrammingError, match='Invalid value None for connection property "other"'
        ):
            other_property.create_initial_value(invalid_none_entry)

        invalid_placeholder_entry = ConnectionPropertyValue(
            property=unset_default_property,
            reset_value="fallback",
            has_reset_value=False,
            value="not_the_default",
            has_value=False,
        )
        with pytest.raises(
            ProgrammingError,
            match="Invalid value 'not_the_default' for connection property \"unset_default\"",
        ):
            unset_default_property.create_initial_value(invalid_placeholder_entry)

        invalid_reset_value_entry = ConnectionPropertyValue(
            property=unset_default_property,
            reset_value="invalid_reset",
            has_reset_value=True,
            value="valid_one",
            has_value=True,
        )
        with pytest.raises(
            ProgrammingError,
            match="Invalid value 'invalid_reset' for connection property \"unset_default\"",
        ):
            unset_default_property.create_initial_value(invalid_reset_value_entry)

    def test_create_initial_value_clears_remove_at_reset(self) -> None:
        other_property = ConnectionProperty(
            name="other", description="Other property.", default_value="x"
        )
        ephemeral_source = ConnectionPropertyValue(
            property=other_property,
            reset_value="startup_x",
            has_reset_value=True,
            value="startup_x",
            has_value=True,
            remove_at_reset=True,
        )
        startup_entry = other_property.create_initial_value(ephemeral_source)
        assert startup_entry.remove_at_reset is False

        state = ConnectionState(
            properties={other_property.key: other_property},
            initial_values={other_property.key: ephemeral_source},
        )
        state.set_value(
            other_property,
            "runtime_x",
            in_transaction=False,
        )
        state.reset()
        assert state.get_value(other_property) == "startup_x"

    def test_forged_initial_value_is_validated_and_rebound_to_registered_property(
        self,
    ) -> None:
        registered_bounded = ConnectionProperty(
            name="bounded_startup",
            description="Bounded sensitive property.",
            default_value="safe_a",
            valid_values=("safe_a", "safe_b"),
            read_only=True,
            sensitive=True,
        )
        forged_unbounded = ConnectionProperty(
            name="bounded_startup",
            description="Forged unbounded property.",
            default_value="safe_a",
            read_only=False,
            sensitive=False,
        )
        with pytest.raises(
            ProgrammingError,
            match=r'^Invalid value for connection property "bounded_startup"\.$',
        ):
            ConnectionState(
                properties={registered_bounded.key: registered_bounded},
                initial_values={
                    registered_bounded.key: ConnectionPropertyValue.of(
                        forged_unbounded, "illegal_value"
                    )
                },
            )
        rebound_state = ConnectionState(
            properties={registered_bounded.key: registered_bounded},
            initial_values={
                registered_bounded.key: ConnectionPropertyValue.of(
                    forged_unbounded, "safe_b"
                )
            },
        )
        rebound_entry = rebound_state.get_property_value(registered_bounded)
        assert rebound_entry.property is registered_bounded
        assert rebound_entry.value == "safe_b"
