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

"""Unit tests for custom extension properties, target resolution, and reset semantics."""

from collections.abc import Callable
from typing import Any, Optional

import pytest

from google.cloud.spanner_dbapi._connection_state import (
    ConnectionProperty,
    ConnectionPropertyValue,
    ConnectionState,
    ConnectionStateType,
    PropertyContext,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from tests.unit.spanner_dbapi._connection_state._helpers import (
    STATE_TYPES,
    _convert_non_negative_int,
    _convert_string,
    _CustomOverridesMapping,
    _make_state,
)


class TestDynamicExtensionPropertiesAndReset:
    def test_direct_write_clears_single_staged_entry(self) -> None:
        autocommit_property = ConnectionProperty(
            name="autocommit",
            description="Autocommit flag.",
            default_value=False,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={autocommit_property.key: autocommit_property},
        )
        state.set_value(
            autocommit_property,
            False,
            in_transaction=True,
        )
        assert state.has_transactional_changes() is True
        state.set_value(
            autocommit_property,
            True,
            in_transaction=False,
        )
        assert state.get_value(autocommit_property) is True
        assert state.has_transactional_changes() is False
        state.commit()
        assert state.get_value(autocommit_property) is True

    def test_direct_write_preserves_unrelated_staged_entries(self) -> None:
        autocommit_property = ConnectionProperty(
            name="autocommit",
            description="Autocommit flag.",
            default_value=False,
        )
        other_property = ConnectionProperty(
            name="other_option",
            description="Other option.",
            default_value="initial",
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                autocommit_property.key: autocommit_property,
                other_property.key: other_property,
            },
        )
        state.set_value(autocommit_property, False, in_transaction=True)
        state.set_value(other_property, "staged_other", in_transaction=True)
        state.set_value(autocommit_property, True, in_transaction=False)
        assert state.get_value(autocommit_property) is True
        assert state.get_value(other_property) == "staged_other"
        assert state.has_transactional_changes() is True
        state.commit()
        assert state.get_value(autocommit_property) is True
        assert state.get_value(other_property) == "staged_other"

    def test_direct_internal_write_supersedes_staged_entry(self) -> None:
        read_only_runtime: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="commit_timestamp",
            description="Commit timestamp.",
            default_value=None,
            null_allowed=True,
            read_only=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={read_only_runtime.key: read_only_runtime},
        )
        state.set_internal_value(
            read_only_runtime, "2026-01-01T00:00:00Z", in_transaction=True
        )
        state.set_internal_value(
            read_only_runtime, "2026-06-01T00:00:00Z", in_transaction=False
        )
        assert state.get_value(read_only_runtime) == "2026-06-01T00:00:00Z"
        assert state.has_transactional_changes() is False
        state.commit()
        assert state.get_value(read_only_runtime) == "2026-06-01T00:00:00Z"

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_reset_clears_dynamic_extension_set_only_via_set_local(
        self, state_type: ConnectionStateType
    ) -> None:
        state = _make_state(state_type)

        # Single local-only dynamic extension property cleared by RESET.
        state.set_local_string_value("custom", "foo", "local_a", in_transaction=True)
        assert state.get_property_value_by_name("custom", "foo").value == "local_a"
        state.reset_string_value("custom", "foo", in_transaction=True)
        assert state.has_transactional_changes() is False
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.foo"'
        ):
            state.get_property_value_by_name("custom", "foo")

        # Resetting a second time fails as unrecognized.
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.foo"'
        ):
            state.reset_string_value("custom", "foo", in_transaction=True)

        # SET ... = DEFAULT also clears a local-only dynamic property while keeping sibling local keys.
        state.set_local_string_value("custom", "foo", "local_a", in_transaction=True)
        state.set_local_string_value("custom", "bar", "local_b", in_transaction=True)
        state.set_string_value(
            "custom",
            "foo",
            "DEFAULT",
            in_transaction=True,
        )
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.foo"'
        ):
            state.get_property_value_by_name("custom", "foo")
        assert state.get_property_value_by_name("custom", "bar").value == "local_b"

        # Already-tombstoned local dynamic property fails RESET as unrecognized.
        bar_property = state.find_property("custom", "bar")
        state.reset_local_value(bar_property, in_transaction=True)
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.bar"'
        ):
            state.reset_string_value("custom", "bar", in_transaction=True)

    @pytest.mark.parametrize(
        "scenario",
        [
            "tx_and_local",
            "tx_only",
            "local_removal_over_tx",
            "tx_removal_over_connection_with_local",
        ],
    )
    def test_direct_reset_clears_shadowing_transaction_and_local_dynamic_entries(
        self, scenario: str
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)

        if scenario == "tx_and_local":
            state.set_string_value(
                "custom",
                "opt",
                "tx_val",
                in_transaction=True,
            )
            state.set_local_string_value(
                "custom", "opt", "local_val", in_transaction=True
            )
        elif scenario == "tx_only":
            state.set_string_value(
                "custom",
                "opt",
                "tx_val",
                in_transaction=True,
            )
        elif scenario == "local_removal_over_tx":
            state.set_string_value(
                "custom",
                "opt",
                "tx_val",
                in_transaction=True,
            )
            state.reset_local_value(
                state.find_property("custom", "opt"), in_transaction=True
            )
        else:
            state.set_string_value(
                "custom",
                "opt",
                "connection_val",
                in_transaction=False,
            )
            state.reset_string_value("custom", "opt", in_transaction=True)
            state.set_local_string_value(
                "custom", "opt", "local_val", in_transaction=True
            )

        option_property = state.find_property("custom", "opt")
        state.reset_value(option_property, in_transaction=False)
        assert state.has_transactional_changes() is False
        state.commit()
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.opt"'
        ):
            state.get_property_value_by_name("custom", "opt")

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_local_and_statement_tombstones_for_dynamic_extension(
        self, state_type: ConnectionStateType
    ) -> None:
        state = _make_state(state_type)
        state.set_string_value(
            "custom",
            "ephemeral",
            "session_value",
            in_transaction=False,
        )
        dynamic_property = state.find_property("custom", "ephemeral")

        # Statement-scoped reset hides dynamic extension property until cleared.
        state.reset_statement_scoped_value(dynamic_property)
        assert state.try_get_value(dynamic_property) is None
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.ephemeral"',
        ):
            state.get_value(dynamic_property)
        # find_property on a removed dynamic extension still yields a string-typed definition.
        removed_definition = state.find_property("custom", "ephemeral")
        assert removed_definition.key == "custom.ephemeral"
        assert removed_definition.has_default_value is False
        assert removed_definition.value_type == (str,)
        with pytest.raises(
            ProgrammingError,
            match=r'Invalid value 123 for connection property "custom\.ephemeral"',
        ):
            state.set_value(
                removed_definition,
                123,
                in_transaction=False,
            )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.ephemeral"',
        ):
            state.get_property_value_by_name("custom", "ephemeral")
        state.clear_statement_scoped_values()
        assert (
            state.get_property_value_by_name("custom", "ephemeral").value
            == "session_value"
        )

        # Local reset hides dynamic extension property until transaction ends.
        state.reset_local_value(dynamic_property, in_transaction=True)
        assert state.try_get_value(dynamic_property) is None
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.ephemeral"',
        ):
            state.get_value(dynamic_property)
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.ephemeral"',
        ):
            state.get_property_value_by_name("custom", "ephemeral")
        state.commit()
        assert (
            state.get_property_value_by_name("custom", "ephemeral").value
            == "session_value"
        )

        state.reset_local_value(dynamic_property, in_transaction=True)
        assert state.try_get_value(dynamic_property) is None
        state.rollback()
        assert (
            state.get_property_value_by_name("custom", "ephemeral").value
            == "session_value"
        )

    def test_alias_targeting_dynamic_extension_property(self) -> None:
        state = ConnectionState(aliases={"legacy_option": "custom.dynamic_option"})

        # Unset target fails SHOW and RESET.
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.dynamic_option"',
        ):
            state.get_property_value_by_name(None, "legacy_option")
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.dynamic_option"',
        ):
            state.reset_string_value(
                None,
                "legacy_option",
                in_transaction=False,
            )

        # Setting through alias dynamically creates the extension property.
        state.set_string_value(
            None,
            "legacy_option",
            "alias_value",
            in_transaction=False,
        )
        assert (
            state.get_property_value_by_name(None, "legacy_option").value
            == "alias_value"
        )
        assert (
            state.get_property_value_by_name("custom", "dynamic_option").value
            == "alias_value"
        )

        # Resetting through alias removes it, and re-setting recreates it.
        state.reset_string_value(
            None,
            "legacy_option",
            in_transaction=False,
        )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.dynamic_option"',
        ):
            state.get_property_value_by_name(None, "legacy_option")
        state.set_string_value(
            None,
            "legacy_option",
            "recreated_value",
            in_transaction=False,
        )
        assert (
            state.get_property_value_by_name("custom", "dynamic_option").value
            == "recreated_value"
        )

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_dynamic_extension_lifecycle_commit_rollback_and_reset(
        self, state_type: ConnectionStateType
    ) -> None:
        state = _make_state(state_type)

        # Unset dynamic extension property fails lookup and reset.
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.foo"'
        ):
            state.get_property_value_by_name("custom", "foo")
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.foo"'
        ):
            state.reset_string_value("custom", "foo", in_transaction=False)

        # Set dynamic extension property outside transaction.
        state.set_string_value(
            "custom",
            "foo",
            "initial_val",
            in_transaction=False,
        )
        assert state.get_property_value_by_name("custom", "foo").value == "initial_val"

        # SET custom.foo = NULL sets default (None) without removing property.
        state.set_string_value(
            "custom",
            "foo",
            "NULL",
            in_transaction=False,
        )
        null_cell = state.get_property_value_by_name("custom", "foo")
        assert null_cell.value is None
        assert null_cell.has_value is False
        assert null_cell.removed is False
        dynamic_property = state.find_property("custom", "foo")
        property_value = state.get_property_value(dynamic_property)
        assert property_value.has_value is False
        assert property_value.removed is False

        # Restore value, then reset inside transaction and test rollback vs commit.
        state.set_string_value(
            "custom",
            "foo",
            "before_tx",
            in_transaction=False,
        )
        state.reset_string_value("custom", "foo", in_transaction=True)
        # During transaction, property is hidden as removed.
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "custom\.foo"'
        ):
            state.get_property_value_by_name("custom", "foo")
        assert state.try_get_value(dynamic_property) is None

        state.rollback()
        if state_type is ConnectionStateType.TRANSACTIONAL:
            assert (
                state.get_property_value_by_name("custom", "foo").value == "before_tx"
            )
            # Now reset in transaction and commit -> permanently removed.
            state.reset_string_value("custom", "foo", in_transaction=True)
            state.commit()
            with pytest.raises(
                ProgrammingError,
                match=r'Unrecognized configuration property "custom\.foo"',
            ):
                state.get_property_value_by_name("custom", "foo")
            assert "custom.foo" not in state.get_all_values()
        else:
            # In non-transactional mode, reset already deleted it immediately.
            with pytest.raises(
                ProgrammingError,
                match=r'Unrecognized configuration property "custom\.foo"',
            ):
                state.get_property_value_by_name("custom", "foo")
            assert "custom.foo" not in state.get_all_values()

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_reset_restores_initial_values_preserves_startup_and_removes_dynamic(
        self, state_type: ConnectionStateType
    ) -> None:
        startup_property = ConnectionProperty(
            name="startup_prop",
            description="Startup property.",
            default_value="startup_default",
            context=PropertyContext.STARTUP,
        )
        user_property = ConnectionProperty(
            name="user_prop",
            description="User property.",
            default_value="user_default",
        )
        read_only_runtime: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="commit_timestamp",
            description="Last commit timestamp.",
            default_value=None,
            has_default_value=False,
            null_allowed=True,
            context=PropertyContext.USER,
            read_only=True,
        )
        startup_extension: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="boot_opt",
            extension="custom",
            description="Startup extension.",
            default_value=None,
            null_allowed=True,
            converter=_convert_string,
        )
        state = _make_state(
            state_type,
            properties={
                startup_property.key: startup_property,
                user_property.key: user_property,
                read_only_runtime.key: read_only_runtime,
            },
            initial_values={
                startup_property.key: ConnectionPropertyValue.of(
                    startup_property, "startup_initial"
                ),
                user_property.key: ConnectionPropertyValue.of(
                    user_property, "user_initial"
                ),
                startup_extension.key: ConnectionPropertyValue.of(
                    startup_extension, "ext_initial"
                ),
            },
        )

        state.set_value(user_property, "user_modified", in_transaction=True)
        state.set_local_value(user_property, "user_local", in_transaction=True)
        state.set_statement_scoped_value(user_property, "user_statement")
        state.set_internal_value(
            read_only_runtime, "2026-01-01T00:00:00Z", in_transaction=False
        )
        state.set_string_value(
            "custom", "boot_opt", "ext_modified", in_transaction=False
        )
        state.set_string_value(
            "custom", "dynamic_opt", "ephemeral", in_transaction=False
        )

        # reset() preserves STARTUP property, resets USER + read-only runtime + startup ext,
        # removes dynamic extension property, clears all transient layers.
        assert state.get_property_value(read_only_runtime).has_value is True
        state.reset()
        assert state.has_transactional_changes() is False
        assert state.get_value(startup_property) == "startup_initial"
        assert state.get_value(user_property) == "user_initial"
        reset_runtime_entry = state.get_property_value(read_only_runtime)
        assert reset_runtime_entry.value is None
        assert reset_runtime_entry.has_value is False
        assert state.get_property_value_by_name("custom", "boot_opt").value == (
            "ext_initial"
        )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.dynamic_opt"',
        ):
            state.get_property_value_by_name("custom", "dynamic_opt")

        # Subsequent commit/rollback after mid-transaction reset stays clean.
        state.commit()
        state.rollback()
        assert state.get_value(user_property) == "user_initial"
        assert state.get_property_value(read_only_runtime).has_value is False

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_reset_preserves_sensitive_and_resets_internal_properties(
        self, state_type: ConnectionStateType
    ) -> None:
        startup_sensitive = ConnectionProperty(
            name="password",
            description="Startup sensitive password.",
            default_value="default_pw",
            context=PropertyContext.STARTUP,
            sensitive=True,
        )
        user_sensitive = ConnectionProperty(
            name="api_token",
            description="User-context sensitive token.",
            default_value="default_token",
            context=PropertyContext.USER,
            sensitive=True,
        )
        registered_internal = ConnectionProperty.create_internal(
            "_registered_internal", "internal_default"
        )
        unregistered_internal = ConnectionProperty.create_internal(
            "_unregistered_internal", "unreg_default"
        )
        state = _make_state(
            state_type,
            properties={
                startup_sensitive.key: startup_sensitive,
                user_sensitive.key: user_sensitive,
                registered_internal.key: registered_internal,
            },
            initial_values={
                startup_sensitive.key: ConnectionPropertyValue.of(
                    startup_sensitive, "boot_pw"
                ),
                user_sensitive.key: ConnectionPropertyValue.of(
                    user_sensitive, "boot_token"
                ),
                registered_internal.key: ConnectionPropertyValue.of(
                    registered_internal, "internal_startup"
                ),
            },
        )
        state.set_value(registered_internal, "runtime_internal", in_transaction=False)
        state.set_value(unregistered_internal, "runtime_unreg", in_transaction=False)

        # reset() preserves sensitive properties regardless of context and resets internal properties.
        state.reset()
        assert state.get_value(startup_sensitive) == "boot_pw"
        assert state.get_value(user_sensitive) == "boot_token"
        assert state.get_value(registered_internal) == "internal_startup"
        assert state.get_value(unregistered_internal) == "unreg_default"

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_registered_extension_property_preserves_validation_and_survives_reset(
        self, state_type: ConnectionStateType
    ) -> None:
        registered_extension = ConnectionProperty(
            name="mode",
            extension="spanner",
            description="Registered Spanner extension mode.",
            default_value="fast",
            valid_values=("fast", "safe"),
            converter=_convert_string,
        )
        state = _make_state(
            state_type,
            properties={registered_extension.key: registered_extension},
            initial_values={
                registered_extension.key: ConnectionPropertyValue.of(
                    registered_extension, "safe"
                )
            },
        )
        assert state.get_property_value_by_name("spanner", "mode").value == "safe"
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid value 'invalid' for connection property \"spanner\.mode\"",
        ):
            state.set_string_value(
                "spanner",
                "mode",
                "invalid",
                in_transaction=False,
            )

        state.set_string_value(
            "spanner",
            "mode",
            "fast",
            in_transaction=False,
        )
        assert state.get_value(registered_extension) == "fast"
        state.reset_string_value("spanner", "mode", in_transaction=False)
        assert state.get_value(registered_extension) == "safe"

        state.set_value(
            registered_extension,
            "fast",
            in_transaction=False,
        )
        state.reset()
        assert state.get_value(registered_extension) == "safe"
        assert "spanner.mode" in state.get_all_values()

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_dynamic_extension_reset_and_resurrected_in_same_transaction(
        self, state_type: ConnectionStateType
    ) -> None:
        state = _make_state(state_type)
        state.set_string_value(
            "custom",
            "resurrect",
            "initial_val",
            in_transaction=False,
        )
        state.reset_string_value("custom", "resurrect", in_transaction=True)
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.resurrect"',
        ):
            state.get_property_value_by_name("custom", "resurrect")

        state.set_string_value(
            "custom",
            "resurrect",
            "NULL",
            in_transaction=True,
        )
        assert state.get_property_value_by_name("custom", "resurrect").value is None
        state.rollback()
        if state_type is ConnectionStateType.TRANSACTIONAL:
            assert (
                state.get_property_value_by_name("custom", "resurrect").value
                == "initial_val"
            )
            state.reset_string_value("custom", "resurrect", in_transaction=True)
            state.set_string_value(
                "custom",
                "resurrect",
                "reborn",
                in_transaction=True,
            )
            state.commit()
            assert (
                state.get_property_value_by_name("custom", "resurrect").value
                == "reborn"
            )
        else:
            assert state.get_property_value_by_name("custom", "resurrect").value is None

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_transaction_only_dynamic_extension_with_local_override_commit_and_rollback(
        self, state_type: ConnectionStateType
    ) -> None:
        state = _make_state(state_type)
        state.set_string_value(
            "custom",
            "tx_only",
            "tx_created",
            in_transaction=True,
        )
        state.set_local_string_value(
            "custom", "tx_only", "local_override", in_transaction=True
        )
        assert (
            state.get_property_value_by_name("custom", "tx_only").value
            == "local_override"
        )
        transaction_only_property = state.find_property("custom", "tx_only")
        state.reset_local_value(transaction_only_property, in_transaction=True)
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.tx_only"',
        ):
            state.get_property_value_by_name("custom", "tx_only")
        state.commit()
        assert (
            state.get_property_value_by_name("custom", "tx_only").value == "tx_created"
        )

        state.set_string_value(
            "custom",
            "tx_rolled_back",
            "tx_value",
            in_transaction=True,
        )
        state.set_local_string_value(
            "custom", "tx_rolled_back", "local_value", in_transaction=True
        )
        state.rollback()
        if state_type is ConnectionStateType.TRANSACTIONAL:
            with pytest.raises(
                ProgrammingError,
                match=r'Unrecognized configuration property "custom\.tx_rolled_back"',
            ):
                state.get_property_value_by_name("custom", "tx_rolled_back")
        else:
            assert (
                state.get_property_value_by_name("custom", "tx_rolled_back").value
                == "tx_value"
            )

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_unset_dynamic_extension_local_and_statement_null_vs_default(
        self, state_type: ConnectionStateType
    ) -> None:
        state = _make_state(state_type)
        state.set_local_string_value(
            "custom", "local_null", "NULL", in_transaction=True
        )
        assert state.get_property_value_by_name("custom", "local_null").value is None
        state.set_statement_scoped_string_value("custom", "stmt_null", "NULL")
        assert state.get_property_value_by_name("custom", "stmt_null").value is None
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.never_set"',
        ):
            state.set_local_string_value(
                "custom", "never_set", "DEFAULT", in_transaction=True
            )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.never_set"',
        ):
            state.set_statement_scoped_string_value("custom", "never_set", "DEFAULT")


class TestTargetResolution:
    def test_string_writes_resolve_definitions_from_target_scope_layers(self) -> None:
        typed_extension = ConnectionProperty(
            name="limit",
            extension="custom",
            description="Typed integer extension.",
            default_value=0,
            valid_values=(0, 1, 2, 3),
            converter=_convert_non_negative_int,
        )
        unconstrained_typed_extension = ConnectionProperty(
            name="count",
            extension="custom",
            description="Unconstrained typed integer extension.",
            default_value=0,
            converter=_convert_non_negative_int,
        )
        state = _make_state(ConnectionStateType.TRANSACTIONAL)

        state.set_value(typed_extension, 1, in_transaction=False)
        state.set_value(
            unconstrained_typed_extension,
            1,
            in_transaction=False,
        )

        # Local removal marker must not corrupt session set_string_value.
        state.reset_local_value(typed_extension, in_transaction=True)
        state.reset_local_value(unconstrained_typed_extension, in_transaction=True)
        state.set_string_value(
            "custom",
            "limit",
            "2",
            in_transaction=True,
        )
        state.set_string_value(
            "custom",
            "count",
            "3",
            in_transaction=True,
        )
        assert state.get_value(typed_extension) == 2
        assert type(state.get_value(typed_extension)) is int
        assert state.get_value(unconstrained_typed_extension) == 3
        assert type(state.get_value(unconstrained_typed_extension)) is int

        # Statement-scoped removal marker must not break set_local_string_value.
        state.reset_statement_scoped_value(typed_extension)
        state.set_local_string_value("custom", "limit", "3", in_transaction=True)
        state.clear_statement_scoped_values()
        assert state.get_value(typed_extension) == 3
        assert type(state.get_value(typed_extension)) is int

        # Higher-layer differently-typed extension does not shadow lower-layer write.
        shadowing_statement_property = ConnectionProperty(
            name="count",
            extension="custom",
            description="Statement-scoped string extension.",
            default_value="init",
            converter=_convert_string,
        )
        state.set_statement_scoped_value(shadowing_statement_property, "shadow")
        state.set_local_string_value("custom", "count", "12", in_transaction=True)
        state.clear_statement_scoped_values()
        assert state.get_value(unconstrained_typed_extension) == 12
        assert type(state.get_value(unconstrained_typed_extension)) is int

    @pytest.mark.parametrize(
        ("invoke", "expected_pattern"),
        [
            (
                lambda state, props: state.set_value(
                    props["forged_read_only"],
                    "mutated",
                    in_transaction=True,
                ),
                r'Connection property "runtime_status" is read-only',
            ),
            (
                lambda state, props: state.set_value(
                    props["forged_startup"],
                    "mutated",
                    in_transaction=True,
                ),
                r"has context STARTUP and cannot be modified after initialization",
            ),
            (
                lambda state, props: state.set_value(
                    props["forged_sensitive"],
                    "mutated",
                    in_transaction=True,
                ),
                r'Cannot modify sensitive connection property "api_token"',
            ),
            (
                lambda state, props: state.set_value(
                    props["unregistered"],
                    "mutated",
                    in_transaction=True,
                ),
                r'Unrecognized configuration property "nonexistent_setting"',
            ),
            (
                lambda state, props: state.set_default_value(
                    props["forged_read_only"],
                    in_transaction=True,
                ),
                r'Connection property "runtime_status" is read-only',
            ),
            (
                lambda state, props: state.set_default_value(
                    props["unregistered"],
                    in_transaction=False,
                ),
                r'Unrecognized configuration property "nonexistent_setting"',
            ),
            (
                lambda state, props: state.reset_value(
                    props["forged_read_only"],
                    in_transaction=True,
                ),
                r'Connection property "runtime_status" is read-only',
            ),
            (
                lambda state, props: state.reset_value(
                    props["unregistered"],
                    in_transaction=True,
                ),
                r'Unrecognized configuration property "nonexistent_setting"',
            ),
            (
                lambda state, props: state.reset_value(
                    props["unregistered"],
                    in_transaction=False,
                ),
                r'Unrecognized configuration property "nonexistent_setting"',
            ),
            (
                lambda state, props: state.set_internal_value(
                    props["forged_sensitive"], "mutated", in_transaction=True
                ),
                r'Cannot modify sensitive connection property "api_token"',
            ),
            (
                lambda state, props: state.set_internal_value(
                    props["forged_startup"], "mutated", in_transaction=True
                ),
                r"has context STARTUP and cannot be modified after initialization",
            ),
            (
                lambda state, props: state.set_internal_value(
                    props["unregistered"], "mutated", in_transaction=True
                ),
                r'Unrecognized configuration property "nonexistent_setting"',
            ),
        ],
    )
    def test_typed_writes_reject_invalid_targets_before_validator(
        self,
        invoke: Callable[[ConnectionState, dict[str, ConnectionProperty[str]]], Any],
        expected_pattern: str,
    ) -> None:
        validator_calls = 0

        def counting_validator(candidate: str) -> bool:
            nonlocal validator_calls
            validator_calls += 1
            return bool(candidate)

        read_only_property = ConnectionProperty(
            name="runtime_status",
            description="Read-only runtime status.",
            default_value="ready",
            read_only=True,
            validator=counting_validator,
        )
        startup_property = ConnectionProperty(
            name="startup_mode",
            description="Startup-only mode.",
            default_value="default",
            context=PropertyContext.STARTUP,
            validator=counting_validator,
        )
        sensitive_property = ConnectionProperty(
            name="api_token",
            description="Sensitive token.",
            default_value="initial",
            sensitive=True,
            validator=counting_validator,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                read_only_property.key: read_only_property,
                startup_property.key: startup_property,
                sensitive_property.key: sensitive_property,
            },
        )
        targets = {
            "forged_read_only": ConnectionProperty(
                name="runtime_status",
                description="Forged writable status.",
                default_value="ready",
                validator=counting_validator,
            ),
            "forged_startup": ConnectionProperty(
                name="startup_mode",
                description="Forged user-context mode.",
                default_value="default",
                context=PropertyContext.USER,
                validator=counting_validator,
            ),
            "forged_sensitive": ConnectionProperty(
                name="api_token",
                description="Forged non-sensitive token.",
                default_value="initial",
                validator=counting_validator,
            ),
            "unregistered": ConnectionProperty(
                name="nonexistent_setting",
                description="Unregistered non-extension property.",
                default_value="default",
                validator=counting_validator,
            ),
        }
        validator_calls = 0

        with pytest.raises(ProgrammingError, match=expected_pattern):
            invoke(state, targets)
        assert validator_calls == 0

    def test_transactional_reset_of_ephemeral_local_and_unregistered_internal(
        self,
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)

        ephemeral_extension = ConnectionProperty(
            name="ephemeral_local",
            extension="custom",
            description="Ephemeral extension.",
            default_value="default",
        )
        state.set_local_value(ephemeral_extension, "local_only", in_transaction=True)
        state.reset_value(ephemeral_extension, in_transaction=True)
        assert state.try_get_value(ephemeral_extension) is None
        assert state.has_transactional_changes() is False

        unregistered_internal = ConnectionProperty(
            name="lazy_internal_state",
            description="Unregistered internal property.",
            default_value="baseline",
            internal=True,
        )
        state.reset_value(unregistered_internal, in_transaction=True)
        assert state.get_value(unregistered_internal) == "baseline"

        state.set_local_string_value(
            "custom", "local_string_ephemeral", "active", in_transaction=True
        )
        state.reset_string_value(
            "custom",
            "local_string_ephemeral",
            in_transaction=True,
        )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.local_string_ephemeral"',
        ):
            state.get_property_value_by_name("custom", "local_string_ephemeral")

    @pytest.mark.parametrize(
        ("invoke", "expected_pattern"),
        [
            (
                lambda state: state.reset_string_value(
                    "custom",
                    "missing",
                    in_transaction=True,
                ),
                r'Unrecognized configuration property "custom\.missing"',
            ),
            (
                lambda state: state.set_string_value(
                    "custom",
                    "missing",
                    "DEFAULT",
                    in_transaction=True,
                ),
                r'Unrecognized configuration property "custom\.missing"',
            ),
            (
                lambda state: state.reset_string_value(
                    "custom",
                    "removed_ext",
                    in_transaction=True,
                ),
                r'Unrecognized configuration property "custom\.removed_ext"',
            ),
            (
                lambda state: state.reset_string_value(
                    None,
                    "missing_ro_alias",
                    in_transaction=True,
                ),
                r'Connection property alias "missing_ro_alias" is read-only',
            ),
            (
                lambda state: state.set_local_string_value(
                    "custom", "missing", "DEFAULT", in_transaction=True
                ),
                r'Unrecognized configuration property "custom\.missing"',
            ),
            (
                lambda state: state.set_statement_scoped_string_value(
                    "custom", "missing", "DEFAULT"
                ),
                r'Unrecognized configuration property "custom\.missing"',
            ),
        ],
    )
    def test_string_reset_rejects_missing_removed_and_read_only_aliased_extensions(
        self, invoke: Callable[[ConnectionState], Any], expected_pattern: str
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_string_value(
            "custom",
            "removed_ext",
            "connection_value",
            in_transaction=False,
        )
        state.reset_string_value(
            "custom",
            "removed_ext",
            in_transaction=True,
        )
        state.add_alias("missing_ro_alias", "custom.missing", read_only=True)

        with pytest.raises(ProgrammingError, match=expected_pattern):
            invoke(state)

    def test_statement_scope_inherit_false_excludes_enclosing_layer_definitions(
        self,
    ) -> None:
        outer_validator_calls: list[str] = []
        inner_validator_calls: list[str] = []
        outer_extension = ConnectionProperty(
            name="isolated_ext",
            extension="custom",
            description="Outer statement extension.",
            default_value="outer",
            validator=lambda candidate: (
                outer_validator_calls.append(candidate) is None and True
            ),
        )
        inner_extension = ConnectionProperty(
            name="isolated_ext",
            extension="custom",
            description="Inner isolated extension.",
            default_value="inner",
            validator=lambda candidate: (
                inner_validator_calls.append(candidate) is None and True
            ),
        )
        isolation_state = _make_state(ConnectionStateType.TRANSACTIONAL)
        isolation_state.set_statement_scoped_value(outer_extension, "outer_value")
        outer_validator_calls.clear()
        inner_validator_calls.clear()

        with isolation_state.statement_scope(
            overrides={inner_extension: "inner_value"}, inherit=False
        ):
            assert isolation_state.get_value(inner_extension) == "inner_value"
        assert outer_validator_calls == []
        assert inner_validator_calls == ["inner_value"]
        assert isolation_state.get_value(outer_extension) == "outer_value"

    def test_statement_scope_duplicate_override_keys_reuse_first_definition(
        self,
    ) -> None:
        duplicate_validator_calls: list[str] = []
        first_duplicate_extension = ConnectionProperty(
            name="dup_ext",
            extension="custom",
            description="First duplicate key definition.",
            default_value="init",
            validator=lambda candidate: (
                duplicate_validator_calls.append(candidate) is None and True
            ),
        )
        second_duplicate_extension = ConnectionProperty(
            name="dup_ext",
            extension="custom",
            description="Second duplicate key definition.",
            default_value="init",
            validator=lambda candidate: candidate == "init",
        )
        duplicate_state = _make_state(ConnectionStateType.TRANSACTIONAL)
        duplicate_validator_calls.clear()
        duplicate_overrides = _CustomOverridesMapping(
            [
                (first_duplicate_extension, "first_value"),
                (second_duplicate_extension, "second_value"),
            ]
        )
        with duplicate_state.statement_scope(overrides=duplicate_overrides):
            assert (
                duplicate_state.get_value(first_duplicate_extension) == "second_value"
            )
        assert duplicate_validator_calls == ["first_value", "second_value"]


class TestRemovalMarkerPruning:
    def test_transaction_layer_omits_unneeded_removal_markers(self) -> None:
        transaction_state = _make_state(ConnectionStateType.TRANSACTIONAL)
        transaction_state.set_string_value(
            "custom",
            "ephemeral",
            "v1",
            in_transaction=True,
        )
        assert transaction_state.has_transactional_changes() is True
        transaction_state.reset_string_value(
            "custom",
            "ephemeral",
            in_transaction=True,
        )
        assert transaction_state.has_transactional_changes() is False
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.ephemeral"',
        ):
            transaction_state.get_property_value_by_name("custom", "ephemeral")

        # When a live session entry exists, resetting in transaction retains a removal marker.
        transaction_state.set_string_value(
            "custom",
            "session_ext",
            "base",
            in_transaction=False,
        )
        transaction_state.set_string_value(
            "custom",
            "other_tx",
            "keep",
            in_transaction=True,
        )
        transaction_state.set_string_value(
            "custom",
            "ephemeral",
            "temp",
            in_transaction=True,
        )
        transaction_state.reset_string_value(
            "custom",
            "ephemeral",
            in_transaction=True,
        )
        assert (
            transaction_state.get_property_value_by_name("custom", "other_tx").value
            == "keep"
        )
        transaction_state.reset_string_value(
            "custom",
            "session_ext",
            in_transaction=True,
        )
        assert transaction_state.has_transactional_changes() is True
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.session_ext"',
        ):
            transaction_state.get_property_value_by_name("custom", "session_ext")
        transaction_state.rollback()
        assert (
            transaction_state.get_property_value_by_name("custom", "session_ext").value
            == "base"
        )

    def test_local_layer_omits_unneeded_removal_markers(self) -> None:
        local_state = _make_state(ConnectionStateType.TRANSACTIONAL)
        local_state.set_local_string_value(
            "custom", "ephemeral", "local_v", in_transaction=True
        )
        assert local_state.has_transactional_changes() is True
        local_state.set_local_string_value(
            "custom", "ephemeral", "DEFAULT", in_transaction=True
        )
        assert local_state.has_transactional_changes() is False

        # When a transaction removal marker already hides a session extension,
        # local set+reset clears the local entry while the transaction removal stays active.
        local_state.set_string_value(
            "custom",
            "layered",
            "session_v",
            in_transaction=False,
        )
        local_state.reset_string_value(
            "custom",
            "layered",
            in_transaction=True,
        )
        local_state.set_local_string_value(
            "custom", "layered", "local_override", in_transaction=True
        )
        assert (
            local_state.get_property_value_by_name("custom", "layered").value
            == "local_override"
        )
        local_state.set_local_string_value(
            "custom", "layered", "DEFAULT", in_transaction=True
        )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.layered"',
        ):
            local_state.get_property_value_by_name("custom", "layered")
        local_state.rollback()
        assert (
            local_state.get_property_value_by_name("custom", "layered").value
            == "session_v"
        )

        # When a live session entry exists, local reset retains a local removal marker.
        local_state.set_local_string_value(
            "custom", "layered", "DEFAULT", in_transaction=True
        )
        assert local_state.has_transactional_changes() is True
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.layered"',
        ):
            local_state.get_property_value_by_name("custom", "layered")
        local_state.commit()
        assert (
            local_state.get_property_value_by_name("custom", "layered").value
            == "session_v"
        )

    def test_statement_layer_omits_unneeded_removal_markers(self) -> None:
        statement_state = _make_state(ConnectionStateType.TRANSACTIONAL)
        statement_state.set_statement_scoped_string_value("custom", "ephemeral", "v")
        statement_state.set_statement_scoped_string_value(
            "custom", "ephemeral", "DEFAULT"
        )
        statement_state.set_string_value(
            "custom",
            "ephemeral",
            "session_v",
            in_transaction=False,
        )
        assert (
            statement_state.get_property_value_by_name("custom", "ephemeral").value
            == "session_v"
        )

        # Nested statement_scope(inherit=True): resetting a statement-only extension
        # drops it in the inner scope without disturbing the outer scope, while
        # resetting a live session extension hides it in the inner scope.
        with statement_state.statement_scope():
            statement_state.set_statement_scoped_string_value(
                "custom", "outer_only", "outer_v"
            )
            statement_state.set_statement_scoped_string_value(
                "custom", "ephemeral", "outer_shadow"
            )
            with statement_state.statement_scope(inherit=True):
                statement_state.set_statement_scoped_string_value(
                    "custom", "outer_only", "DEFAULT"
                )
                statement_state.set_string_value(
                    "custom",
                    "outer_only",
                    "session_visible",
                    in_transaction=False,
                )
                assert (
                    statement_state.get_property_value_by_name(
                        "custom", "outer_only"
                    ).value
                    == "session_visible"
                )
                statement_state.set_statement_scoped_string_value(
                    "custom", "ephemeral", "DEFAULT"
                )
                with pytest.raises(
                    ProgrammingError,
                    match=r'Unrecognized configuration property "custom\.ephemeral"',
                ):
                    statement_state.get_property_value_by_name("custom", "ephemeral")
            assert (
                statement_state.get_property_value_by_name("custom", "outer_only").value
                == "outer_v"
            )
            assert (
                statement_state.get_property_value_by_name("custom", "ephemeral").value
                == "outer_shadow"
            )
        assert (
            statement_state.get_property_value_by_name("custom", "ephemeral").value
            == "session_v"
        )

    @pytest.mark.parametrize("lifecycle_action", ["commit", "rollback"])
    def test_commit_and_rollback_prune_unneeded_statement_removal_markers(
        self, lifecycle_action: str
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        trigger = getattr(state, lifecycle_action)

        # 1. Active statement removal marker over local-only extension is pruned on
        # commit/rollback so a subsequent session SET is not hidden.
        state.set_local_string_value(
            "custom", "local_only", "local_v", in_transaction=True
        )
        state.set_statement_scoped_string_value("custom", "local_only", "DEFAULT")
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.local_only"',
        ):
            state.get_property_value_by_name("custom", "local_only")
        trigger()
        state.set_string_value(
            "custom",
            "local_only",
            "new_session_v",
            in_transaction=False,
        )
        assert (
            state.get_property_value_by_name("custom", "local_only").value
            == "new_session_v"
        )

        # 2. Statement removal marker hiding a live committed session extension is
        # preserved while a sibling unneeded marker in a saved outer frame is pruned.
        state.set_string_value(
            "custom",
            "committed_ext",
            "committed_v",
            in_transaction=False,
        )
        state.set_local_string_value(
            "custom", "ephemeral_outer", "local_outer", in_transaction=True
        )
        with state.statement_scope():
            state.set_statement_scoped_string_value(
                "custom", "committed_ext", "DEFAULT"
            )
            state.set_statement_scoped_string_value(
                "custom", "ephemeral_outer", "DEFAULT"
            )
            with state.statement_scope(inherit=False):
                trigger()
            # Back in outer frame: committed_ext is still hidden, ephemeral_outer was pruned.
            with pytest.raises(
                ProgrammingError,
                match=r'Unrecognized configuration property "custom\.committed_ext"',
            ):
                state.get_property_value_by_name("custom", "committed_ext")
            state.set_string_value(
                "custom",
                "ephemeral_outer",
                "session_after_tx",
                in_transaction=False,
            )
            assert (
                state.get_property_value_by_name("custom", "ephemeral_outer").value
                == "session_after_tx"
            )
        assert (
            state.get_property_value_by_name("custom", "committed_ext").value
            == "committed_v"
        )

    def test_commit_deleting_committed_extension_prunes_statement_removal_marker(
        self,
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_string_value(
            "custom",
            "deleted_in_tx",
            "initial_v",
            in_transaction=False,
        )
        state.set_statement_scoped_string_value("custom", "deleted_in_tx", "DEFAULT")
        state.reset_string_value(
            "custom",
            "deleted_in_tx",
            in_transaction=True,
        )
        state.commit()
        state.set_string_value(
            "custom",
            "deleted_in_tx",
            "reborn_v",
            in_transaction=False,
        )
        assert (
            state.get_property_value_by_name("custom", "deleted_in_tx").value
            == "reborn_v"
        )

    @pytest.mark.parametrize(
        "layer_mode",
        ["direct_connection", "transaction_only", "local_only"],
    )
    def test_lower_layer_reset_prunes_active_statement_removal_marker(
        self, layer_mode: str
    ) -> None:
        if layer_mode == "direct_connection":
            state = _make_state(ConnectionStateType.NON_TRANSACTIONAL)
            state.set_string_value(
                "custom",
                "opt",
                "v1",
                in_transaction=False,
            )
            state.set_statement_scoped_string_value("custom", "opt", "DEFAULT")
            state.reset_string_value("custom", "opt", in_transaction=False)
            state.set_string_value(
                "custom",
                "opt",
                "v2",
                in_transaction=False,
            )
        elif layer_mode == "transaction_only":
            state = _make_state(ConnectionStateType.TRANSACTIONAL)
            state.set_string_value("custom", "opt", "v1", in_transaction=True)
            state.set_statement_scoped_string_value("custom", "opt", "DEFAULT")
            state.reset_string_value("custom", "opt", in_transaction=True)
            state.set_string_value("custom", "opt", "v2", in_transaction=True)
        else:
            state = _make_state(ConnectionStateType.TRANSACTIONAL)
            state.set_local_string_value("custom", "opt", "v1", in_transaction=True)
            state.set_statement_scoped_string_value("custom", "opt", "DEFAULT")
            state.set_local_string_value(
                "custom", "opt", "DEFAULT", in_transaction=True
            )
            state.set_local_string_value("custom", "opt", "v2", in_transaction=True)

        assert state.get_property_value_by_name("custom", "opt").value == "v2"

    def test_lower_layer_reset_prunes_saved_statement_scope_frames_by_key(
        self,
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_string_value(
            "custom",
            "committed_ext",
            "committed_v",
            in_transaction=False,
        )
        state.set_local_string_value(
            "custom", "sibling_local", "sibling_v", in_transaction=True
        )
        state.set_local_string_value(
            "custom", "ephemeral_outer", "local_v", in_transaction=True
        )
        state.set_local_string_value(
            "custom", "live_stmt_ext", "local_live_v", in_transaction=True
        )
        with state.statement_scope():
            state.set_statement_scoped_string_value(
                "custom", "committed_ext", "DEFAULT"
            )
            state.set_statement_scoped_string_value(
                "custom", "sibling_local", "DEFAULT"
            )
            state.set_statement_scoped_string_value(
                "custom", "ephemeral_outer", "DEFAULT"
            )
            state.set_statement_scoped_string_value(
                "custom", "live_stmt_ext", "stmt_override"
            )
            with state.statement_scope(inherit=False):
                state.set_statement_scoped_string_value(
                    "custom", "unrelated_inner", "inner_v"
                )
                for key_name in ("ephemeral_outer", "live_stmt_ext", "committed_ext"):
                    state.reset_string_value(
                        "custom",
                        key_name,
                        in_transaction=True,
                    )
            assert (
                state.get_property_value_by_name("custom", "live_stmt_ext").value
                == "stmt_override"
            )
            with pytest.raises(
                ProgrammingError,
                match=r'Unrecognized configuration property "custom\.sibling_local"',
            ):
                state.get_property_value_by_name("custom", "sibling_local")
            state.set_string_value(
                "custom",
                "ephemeral_outer",
                "reborn_v",
                in_transaction=False,
            )
            assert (
                state.get_property_value_by_name("custom", "ephemeral_outer").value
                == "reborn_v"
            )
            state.rollback()
            with pytest.raises(
                ProgrammingError,
                match=r'Unrecognized configuration property "custom\.committed_ext"',
            ):
                state.get_property_value_by_name("custom", "committed_ext")
        assert (
            state.get_property_value_by_name("custom", "committed_ext").value
            == "committed_v"
        )

    def test_statement_reset_over_transactional_removal_marker_prunes_for_rollback(
        self,
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_string_value("custom", "layered", "committed_v", in_transaction=False)
        state.reset_string_value("custom", "layered", in_transaction=True)
        state.set_statement_scoped_string_value("custom", "layered", "stmt_v")
        state.set_statement_scoped_string_value("custom", "layered", "DEFAULT")
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.layered"',
        ):
            state.get_property_value_by_name("custom", "layered")
        # Rolling back the transactional removal makes committed_v visible again.
        state.rollback()
        assert (
            state.get_property_value_by_name("custom", "layered").value == "committed_v"
        )
