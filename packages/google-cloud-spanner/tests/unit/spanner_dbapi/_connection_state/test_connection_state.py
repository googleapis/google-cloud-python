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

"""Unit tests for core ConnectionState lifecycle, scopes, and snapshots."""

from collections.abc import Callable
from dataclasses import FrozenInstanceError
from types import MappingProxyType
from typing import Any, Optional

import pytest

from google.cloud.spanner_dbapi._connection_state import (
    ConnectionProperty,
    ConnectionPropertyValue,
    ConnectionState,
    ConnectionStateType,
    PropertyAlias,
    PropertyContext,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from tests.unit.spanner_dbapi._connection_state._helpers import (
    STATE_TYPES,
    _convert_non_negative_int,
    _convert_string,
    _make_state,
)


class TestConnectionStateTypeResolution:
    def test_default_fallback_is_non_transactional(self) -> None:
        state = ConnectionState()
        assert state.state_type is ConnectionStateType.NON_TRANSACTIONAL

    def test_nullable_connection_state_type_none_falls_back_to_default_type(
        self,
    ) -> None:
        nullable_type_property: ConnectionProperty[Optional[ConnectionStateType]] = (
            ConnectionProperty(
                name="connection_state_type",
                description="Nullable state type.",
                default_value=None,
                null_allowed=True,
                context=PropertyContext.STARTUP,
            )
        )
        state = ConnectionState(
            properties={nullable_type_property.key: nullable_type_property},
            default_type=ConnectionStateType.TRANSACTIONAL,
        )
        assert state.state_type is ConnectionStateType.TRANSACTIONAL

    def test_configured_property_overrides_default_type(self) -> None:
        state_type_property = ConnectionProperty(
            name="connection_state_type",
            description="Connection state mode.",
            default_value=ConnectionStateType.DEFAULT,
            valid_values=(
                ConnectionStateType.DEFAULT,
                ConnectionStateType.TRANSACTIONAL,
                ConnectionStateType.NON_TRANSACTIONAL,
            ),
            context=PropertyContext.STARTUP,
        )
        state = ConnectionState(
            properties={state_type_property.key: state_type_property},
            initial_values={
                state_type_property.key: ConnectionPropertyValue.of(
                    state_type_property, ConnectionStateType.TRANSACTIONAL
                )
            },
            default_type=ConnectionStateType.NON_TRANSACTIONAL,
        )
        assert state.state_type is ConnectionStateType.TRANSACTIONAL

    def test_connection_state_type_is_immutable_after_init(self) -> None:
        state_type_property = ConnectionProperty(
            name="connection_state_type",
            description="Connection state mode.",
            default_value=ConnectionStateType.DEFAULT,
            context=PropertyContext.STARTUP,
        )
        state = ConnectionState(
            properties={state_type_property.key: state_type_property},
            default_type=ConnectionStateType.TRANSACTIONAL,
        )
        assert state.state_type is ConnectionStateType.TRANSACTIONAL

        for blocked_mutation in (
            lambda: state.set_value(
                state_type_property,
                ConnectionStateType.NON_TRANSACTIONAL,
                in_transaction=False,
            ),
            lambda: state.set_internal_value(
                state_type_property,
                ConnectionStateType.NON_TRANSACTIONAL,
                in_transaction=False,
            ),
            lambda: state.set_internal_default_value(
                state_type_property, in_transaction=False
            ),
            lambda: state.set_default_value(
                state_type_property,
                in_transaction=False,
            ),
            lambda: state.reset_value(
                state_type_property,
                in_transaction=False,
            ),
        ):
            with pytest.raises(
                ProgrammingError,
                match="has context STARTUP and cannot be modified after initialization",
            ):
                blocked_mutation()

        # Immutable across reset() and preserved by snapshot().
        state.reset()
        assert state.state_type is ConnectionStateType.TRANSACTIONAL
        assert state.snapshot().state_type is ConnectionStateType.TRANSACTIONAL

    def test_invalid_configured_state_type_raises_error_at_init(self) -> None:
        bad_property = ConnectionProperty(
            name="connection_state_type",
            description="Bad type.",
            default_value="invalid_mode",
            context=PropertyContext.STARTUP,
        )
        with pytest.raises(
            ProgrammingError,
            match='Invalid value for connection property "connection_state_type"',
        ):
            ConnectionState(properties={bad_property.key: bad_property})


class TestConnectionStateCoreAndTransactions:
    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_set_outside_transaction(self, state_type: ConnectionStateType) -> None:
        read_only_property = ConnectionProperty(
            name="read_only",
            description="Read-only mode.",
            default_value=False,
        )
        state = _make_state(
            state_type, properties={read_only_property.key: read_only_property}
        )
        assert state.state_type is state_type
        assert state.get_value(read_only_property) is False
        assert state.has_transactional_changes() is False

        state.set_value(
            read_only_property,
            True,
            in_transaction=False,
        )
        assert state.get_value(read_only_property) is True
        assert state.has_transactional_changes() is False

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_set_to_none_on_nullable_and_non_nullable(
        self, state_type: ConnectionStateType
    ) -> None:
        nullable_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="tag",
            description="Nullable tag.",
            default_value="initial",
            null_allowed=True,
        )
        non_nullable_property = ConnectionProperty(
            name="strict",
            description="Non-nullable property.",
            default_value="initial",
            null_allowed=False,
        )
        state = _make_state(
            state_type,
            properties={
                nullable_property.key: nullable_property,
                non_nullable_property.key: non_nullable_property,
            },
        )
        state.set_value(nullable_property, None, in_transaction=False)
        assert state.get_value(nullable_property) is None

        with pytest.raises(
            ProgrammingError,
            match='Invalid value None for connection property "strict"',
        ):
            state.set_value(
                non_nullable_property,
                None,  # type: ignore[arg-type]
                in_transaction=False,
            )
        assert state.get_value(non_nullable_property) == "initial"

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_set_in_transaction_commit_and_rollback(
        self, state_type: ConnectionStateType
    ) -> None:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="initial",
            converter=_convert_string,
        )
        state = _make_state(state_type, properties={my_property.key: my_property})

        # Set in transaction and commit -> persisted in both modes.
        state.set_value(my_property, "committed", in_transaction=True)
        assert state.get_value(my_property) == "committed"
        assert state.has_transactional_changes() is (
            state_type is ConnectionStateType.TRANSACTIONAL
        )
        state.commit()
        assert state.get_value(my_property) == "committed"
        assert state.has_transactional_changes() is False

        # Set in transaction and rollback -> reverted only in TRANSACTIONAL mode.
        state.set_value(
            my_property,
            "rolled_back",
            in_transaction=True,
        )
        assert state.get_value(my_property) == "rolled_back"
        state.rollback()
        expected = (
            "committed"
            if state_type is ConnectionStateType.TRANSACTIONAL
            else "rolled_back"
        )
        assert state.get_value(my_property) == expected
        assert state.has_transactional_changes() is False

        # Idempotent commit/rollback outside transactions.
        state.commit()
        state.rollback()
        assert state.get_value(my_property) == expected

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_reset_value_in_transaction_commit_and_rollback(
        self, state_type: ConnectionStateType
    ) -> None:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="default_value",
            converter=_convert_string,
        )
        state = _make_state(
            state_type,
            properties={my_property.key: my_property},
            initial_values={
                my_property.key: ConnectionPropertyValue.of(
                    my_property, "startup_value"
                )
            },
        )
        state.set_value(
            my_property,
            "session_value",
            in_transaction=False,
        )

        # Reset inside transaction then rollback.
        state.reset_value(my_property, in_transaction=True)
        assert state.get_value(my_property) == "startup_value"
        state.rollback()
        expected_after_rollback = (
            "session_value"
            if state_type is ConnectionStateType.TRANSACTIONAL
            else "startup_value"
        )
        assert state.get_value(my_property) == expected_after_rollback

        # Reset inside transaction then commit -> startup_value in both modes.
        state.set_value(
            my_property,
            "session_value",
            in_transaction=False,
        )
        state.reset_value(my_property, in_transaction=True)
        state.commit()
        assert state.get_value(my_property) == "startup_value"

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_null_default_vs_reset_distinction(
        self, state_type: ConnectionStateType
    ) -> None:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="property_default",
            has_default_value=False,
            converter=_convert_string,
        )
        state = _make_state(
            state_type,
            properties={my_property.key: my_property},
            initial_values={
                my_property.key: ConnectionPropertyValue.of(
                    my_property, "startup_initial"
                )
            },
        )
        state.set_value(my_property, "changed", in_transaction=False)

        # SET my_property = NULL -> property default with has_value = has_default_value.
        state.set_string_value(
            None,
            "my_property",
            "NULL",
            in_transaction=False,
        )
        after_null = state.get_property_value(my_property)
        assert after_null.value == "property_default"
        assert after_null.has_value is False

        # SET my_property = DEFAULT -> startup reset value with has_value = has_reset_value.
        state.set_string_value(
            None,
            "my_property",
            "DEFAULT",
            in_transaction=False,
        )
        after_default = state.get_property_value(my_property)
        assert after_default.value == "startup_initial"
        assert after_default.has_value is True

        # Whitespace and lowercase variants behave identically.
        state.set_string_value(
            None,
            "my_property",
            "  null  ",
            in_transaction=False,
        )
        assert state.get_property_value(my_property).value == "property_default"
        assert state.get_property_value(my_property).has_value is False

        state.set_string_value(
            None,
            "my_property",
            "  default  ",
            in_transaction=False,
        )
        assert state.get_property_value(my_property).value == "startup_initial"
        assert state.get_property_value(my_property).has_value is True

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_typed_default_and_reset_across_session_local_and_statement_scopes(
        self, state_type: ConnectionStateType
    ) -> None:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="builtin_default",
            has_default_value=False,
        )
        state = _make_state(
            state_type,
            properties={my_property.key: my_property},
            initial_values={
                my_property.key: ConnectionPropertyValue.of(
                    my_property, "startup_override"
                )
            },
        )
        state.set_value(
            my_property,
            "session_value",
            in_transaction=False,
        )

        # set_default_value clears shadowing local override and stages transactionally.
        state.set_local_value(my_property, "local_before_default", in_transaction=True)
        state.set_default_value(my_property, in_transaction=True)
        after_default = state.get_property_value(my_property)
        assert after_default.value == "builtin_default"
        assert after_default.has_value is False
        state.rollback()
        if state_type is ConnectionStateType.TRANSACTIONAL:
            assert state.get_value(my_property) == "session_value"
        else:
            assert state.get_value(my_property) == "builtin_default"

        # Restore session value, then verify set_default_value commit persists.
        state.set_value(
            my_property,
            "session_value",
            in_transaction=False,
        )
        state.set_default_value(my_property, in_transaction=True)
        state.commit()
        committed_default = state.get_property_value(my_property)
        assert committed_default.value == "builtin_default"
        assert committed_default.has_value is False

        # set_local_default_value and reset_local_value on registered property.
        state.set_value(
            my_property,
            "session_value",
            in_transaction=False,
        )
        state.set_value(my_property, "tx_value", in_transaction=True)
        state.set_local_default_value(my_property, in_transaction=True)
        local_default = state.get_property_value(my_property)
        assert local_default.value == "builtin_default"
        assert local_default.has_value is False

        state.reset_local_value(my_property, in_transaction=True)
        local_reset = state.get_property_value(my_property)
        assert local_reset.value == "startup_override"
        assert local_reset.has_value is True

        # Local overrides with in_transaction=False are no-ops.
        state.commit()
        assert state.get_value(my_property) == "tx_value"
        state.set_local_default_value(my_property, in_transaction=False)
        state.reset_local_value(my_property, in_transaction=False)
        assert state.get_value(my_property) == "tx_value"
        assert state.has_transactional_changes() is False

        # set_statement_scoped_default_value and reset_statement_scoped_value.
        state.set_statement_scoped_default_value(my_property)
        statement_default = state.get_property_value(my_property)
        assert statement_default.value == "builtin_default"
        assert statement_default.has_value is False

        state.reset_statement_scoped_value(my_property)
        statement_reset = state.get_property_value(my_property)
        assert statement_reset.value == "startup_override"
        assert statement_reset.has_value is True

        state.clear_statement_scoped_values()
        assert state.get_value(my_property) == "tx_value"

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_set_internal_value_and_default_in_transaction_commit_and_rollback(
        self, state_type: ConnectionStateType
    ) -> None:
        timestamp_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="commit_timestamp",
            description="Last commit timestamp.",
            default_value=None,
            has_default_value=False,
            null_allowed=True,
            read_only=True,
        )
        state = _make_state(
            state_type, properties={timestamp_property.key: timestamp_property}
        )
        initial_cell = state.get_property_value(timestamp_property)
        assert initial_cell.value is None
        assert initial_cell.has_value is False

        # Stage internal value in transaction and roll back.
        state.set_internal_value(
            timestamp_property, "2026-01-01T00:00:00Z", in_transaction=True
        )
        assert state.get_value(timestamp_property) == "2026-01-01T00:00:00Z"
        assert state.get_property_value(timestamp_property).has_value is True
        state.rollback()
        if state_type is ConnectionStateType.TRANSACTIONAL:
            assert state.get_property_value(timestamp_property).value is None
            assert state.get_property_value(timestamp_property).has_value is False
        else:
            assert state.get_value(timestamp_property) == "2026-01-01T00:00:00Z"

        # Stage internal value in transaction and commit.
        state.set_internal_value(
            timestamp_property, "2026-02-02T00:00:00Z", in_transaction=True
        )
        state.commit()
        committed_cell = state.get_property_value(timestamp_property)
        assert committed_cell.value == "2026-02-02T00:00:00Z"
        assert committed_cell.has_value is True

        # Clear back to unset (has_value=False) inside transaction and roll back.
        state.set_internal_default_value(timestamp_property, in_transaction=True)
        cleared_in_transaction = state.get_property_value(timestamp_property)
        assert cleared_in_transaction.value is None
        assert cleared_in_transaction.has_value is False
        state.rollback()
        if state_type is ConnectionStateType.TRANSACTIONAL:
            assert state.get_value(timestamp_property) == "2026-02-02T00:00:00Z"
            assert state.get_property_value(timestamp_property).has_value is True
        else:
            assert state.get_property_value(timestamp_property).has_value is False

        # Direct clear outside transaction restores has_value=False unconditionally.
        state.set_internal_value(
            timestamp_property, "2026-03-03T00:00:00Z", in_transaction=False
        )
        state.set_internal_default_value(timestamp_property, in_transaction=False)
        cleared_direct = state.get_property_value(timestamp_property)
        assert cleared_direct.value is None
        assert cleared_direct.has_value is False

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    @pytest.mark.parametrize("commit_transaction", [True, False])
    def test_local_and_session_precedence_interaction(
        self, state_type: ConnectionStateType, commit_transaction: bool
    ) -> None:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="initial",
            converter=_convert_string,
        )
        state = _make_state(state_type, properties={my_property.key: my_property})

        # 1. Local override takes precedence.
        state.set_local_value(my_property, "local_one", in_transaction=True)
        assert state.get_value(my_property) == "local_one"
        assert state.has_transactional_changes() is True

        # 2. Setting session/tx value removes shadowing local value in BOTH modes.
        state.set_value(my_property, "tx_value", in_transaction=True)
        assert state.get_value(my_property) == "tx_value"

        # 3. Setting a second local value shadows tx_value without erasing tx_value.
        state.set_local_value(my_property, "local_two", in_transaction=True)
        assert state.get_value(my_property) == "local_two"

        if commit_transaction:
            state.commit()
            assert state.get_value(my_property) == "tx_value"
        else:
            state.rollback()
            expected = (
                "initial"
                if state_type is ConnectionStateType.TRANSACTIONAL
                else "tx_value"
            )
            assert state.get_value(my_property) == expected

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_local_outside_transaction_validates_then_noops(
        self, state_type: ConnectionStateType
    ) -> None:
        user_property = ConnectionProperty(
            name="count",
            description="Count.",
            default_value=1,
            valid_values=(1, 2),
            converter=_convert_non_negative_int,
        )
        startup_property = ConnectionProperty(
            name="fixed",
            description="Startup fixed.",
            default_value="a",
            context=PropertyContext.STARTUP,
            converter=_convert_string,
        )
        state = _make_state(
            state_type,
            properties={
                user_property.key: user_property,
                startup_property.key: startup_property,
            },
        )

        # Valid local call with in_transaction=False is a no-op.
        state.set_local_value(user_property, 2, in_transaction=False)
        assert state.get_value(user_property) == 1
        assert state.has_transactional_changes() is False

        state.set_local_string_value(None, "count", "2", in_transaction=False)
        assert state.get_value(user_property) == 1

        # Invalid value or STARTUP context still raises ProgrammingError.
        with pytest.raises(ProgrammingError, match="Invalid value 99"):
            state.set_local_value(user_property, 99, in_transaction=False)
        with pytest.raises(
            ProgrammingError,
            match="has context STARTUP and cannot be modified after initialization",
        ):
            state.set_local_value(startup_property, "b", in_transaction=False)

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_four_layer_precedence_order(self, state_type: ConnectionStateType) -> None:
        my_property = ConnectionProperty(
            name="priority",
            description="Priority property.",
            default_value="session_default",
        )
        state = _make_state(state_type, properties={my_property.key: my_property})

        # Layer 4: session
        state.set_value(
            my_property,
            "session_val",
            in_transaction=False,
        )
        assert state.get_value(my_property) == "session_val"

        # Layer 3: transaction
        state.set_value(my_property, "tx_val", in_transaction=True)
        assert state.get_value(my_property) == "tx_val"

        # Layer 2: local
        state.set_local_value(my_property, "local_val", in_transaction=True)
        assert state.get_value(my_property) == "local_val"

        # Layer 1: statement-scoped
        state.set_statement_scoped_value(my_property, "statement_val")
        assert state.get_value(my_property) == "statement_val"

        # Clearing layer 1 reveals layer 2
        state.clear_statement_scoped_values()
        assert state.get_value(my_property) == "local_val"

        # Rolling back clears layers 2 and 3, revealing layer 4 (or tx_val in non-tx)
        state.rollback()
        expected = (
            "session_val"
            if state_type is ConnectionStateType.TRANSACTIONAL
            else "tx_val"
        )
        assert state.get_value(my_property) == expected

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_failed_mutation_is_atomic(self, state_type: ConnectionStateType) -> None:
        my_property = ConnectionProperty(
            name="mode",
            description="Mode.",
            default_value="a",
            valid_values=("a", "b"),
        )
        unknown_property = ConnectionProperty(
            name="unknown_prop",
            description="Unregistered.",
            default_value="x",
        )
        state = _make_state(state_type, properties={my_property.key: my_property})

        # Failed unknown property in transaction must not mark transactional changes.
        with pytest.raises(
            ProgrammingError, match='Unrecognized configuration property "unknown_prop"'
        ):
            state.set_value(
                unknown_property,
                "y",
                in_transaction=True,
            )
        assert state.has_transactional_changes() is False

        # Failed set_value and set_string_value must not clear an existing local override.
        state.set_local_value(my_property, "b", in_transaction=True)
        with pytest.raises(ProgrammingError, match="Invalid value 'invalid'"):
            state.set_value(
                my_property,
                "invalid",
                in_transaction=True,
            )
        assert state.get_value(my_property) == "b"

        string_mode = ConnectionProperty(
            name="string_mode",
            description="String mode.",
            default_value="a",
            valid_values=("a", "b"),
            converter=_convert_string,
        )
        string_state = _make_state(
            state_type, properties={string_mode.key: string_mode}
        )
        string_state.set_local_value(string_mode, "b", in_transaction=True)
        with pytest.raises(ProgrammingError, match="Invalid value 'invalid'"):
            string_state.set_string_value(
                None, "string_mode", "invalid", in_transaction=True
            )
        assert string_state.get_value(string_mode) == "b"


class TestStatementScope:
    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_outermost_inherit_adopts_prestaged_and_clears_on_normal_and_exception(
        self, state_type: ConnectionStateType
    ) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        timeout_property: ConnectionProperty[Optional[float]] = ConnectionProperty(
            name="statement_timeout",
            description="Statement timeout.",
            default_value=30.0,
            null_allowed=True,
        )
        state = _make_state(
            state_type,
            properties={
                tag_property.key: tag_property,
                timeout_property.key: timeout_property,
            },
        )

        # Normal exit
        state.set_statement_scoped_value(tag_property, "tag_one")
        with state.statement_scope(overrides={timeout_property: 5.0}):
            assert state.get_value(tag_property) == "tag_one"
            assert state.get_value(timeout_property) == 5.0
        assert state.get_value(tag_property) is None
        assert state.get_value(timeout_property) == 30.0

        # Exception exit
        state.set_statement_scoped_value(tag_property, "tag_two")
        with pytest.raises(RuntimeError, match="boom"):
            with state.statement_scope(overrides={timeout_property: 2.0}):
                assert state.get_value(tag_property) == "tag_two"
                assert state.get_value(timeout_property) == 2.0
                raise RuntimeError("boom")
        assert state.get_value(tag_property) is None
        assert state.get_value(timeout_property) == 30.0

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_nested_inherit_preserves_and_restores_enclosing_frame(
        self, state_type: ConnectionStateType
    ) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        timeout_property = ConnectionProperty(
            name="statement_timeout",
            description="Statement timeout.",
            default_value=30.0,
        )
        state = _make_state(
            state_type,
            properties={
                tag_property.key: tag_property,
                timeout_property.key: timeout_property,
            },
        )

        state.set_statement_scoped_value(tag_property, "outer_tag")
        with state.statement_scope(overrides={timeout_property: 10.0}):
            assert state.get_value(tag_property) == "outer_tag"
            assert state.get_value(timeout_property) == 10.0

            # Nested normal exit
            with state.statement_scope(overrides={timeout_property: 3.0}, inherit=True):
                assert state.get_value(tag_property) == "outer_tag"
                assert state.get_value(timeout_property) == 3.0
                state.set_statement_scoped_value(tag_property, "inner_mutated")
                assert state.get_value(tag_property) == "inner_mutated"

            # Enclosing frame is fully restored (not cleared, not mutated)
            assert state.get_value(tag_property) == "outer_tag"
            assert state.get_value(timeout_property) == 10.0

            # Nested exception exit
            with pytest.raises(RuntimeError, match="inner_error"):
                with state.statement_scope(
                    overrides={timeout_property: 1.0}, inherit=True
                ):
                    assert state.get_value(timeout_property) == 1.0
                    raise RuntimeError("inner_error")

            assert state.get_value(tag_property) == "outer_tag"
            assert state.get_value(timeout_property) == 10.0

        assert state.get_value(tag_property) is None
        assert state.get_value(timeout_property) == 30.0

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_isolated_scope_inherit_false_hides_and_restores_caller_frame(
        self, state_type: ConnectionStateType
    ) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        timeout_property = ConnectionProperty(
            name="statement_timeout",
            description="Statement timeout.",
            default_value=30.0,
        )
        state = _make_state(
            state_type,
            properties={
                tag_property.key: tag_property,
                timeout_property.key: timeout_property,
            },
        )

        # Outermost inherit=False preserves pre-staged properties on normal and exception exit.
        state.set_statement_scoped_value(tag_property, "prestaged_tag")
        with state.statement_scope(overrides={timeout_property: 4.0}, inherit=False):
            assert state.get_value(tag_property) is None
            assert state.get_value(timeout_property) == 4.0
        assert state.get_value(tag_property) == "prestaged_tag"
        assert state.get_value(timeout_property) == 30.0

        with pytest.raises(RuntimeError, match="isolated_fail"):
            with state.statement_scope(inherit=False):
                assert state.get_value(tag_property) is None
                raise RuntimeError("isolated_fail")
        assert state.get_value(tag_property) == "prestaged_tag"

        # Nested inherit=False inside outer scope (retry replay pattern).
        with state.statement_scope(overrides={timeout_property: 10.0}):
            assert state.get_value(tag_property) == "prestaged_tag"
            assert state.get_value(timeout_property) == 10.0

            with state.statement_scope(
                overrides={timeout_property: 2.0}, inherit=False
            ):
                assert state.get_value(tag_property) is None
                assert state.get_value(timeout_property) == 2.0

            # Aborting statement's tag and timeout remain intact for its own retry.
            assert state.get_value(tag_property) == "prestaged_tag"
            assert state.get_value(timeout_property) == 10.0

        assert state.get_value(tag_property) is None
        assert state.get_value(timeout_property) == 30.0

    @pytest.mark.parametrize(
        ("build_overrides", "expected_error", "expected_match"),
        [
            (
                lambda props: {props["user"]: 1.0, props["startup"]: "POSTGRESQL"},
                ProgrammingError,
                "has context STARTUP and cannot be modified after initialization",
            ),
            (
                lambda props: {
                    props["user"]: 1.0,
                    props["forged_startup"]: "POSTGRESQL",
                },
                ProgrammingError,
                "has context STARTUP and cannot be modified after initialization",
            ),
            (
                lambda props: {props["user"]: 1.0, props["sensitive"]: "leaked"},
                ProgrammingError,
                'Cannot modify sensitive connection property "api_token"',
            ),
            (
                lambda props: {props["user"]: 1.0, props["forged_sensitive"]: "leaked"},
                ProgrammingError,
                'Cannot modify sensitive connection property "api_token"',
            ),
            (
                lambda _props: {"timeout": 1.0},
                TypeError,
                "connection_property must be a ConnectionProperty",
            ),
            (
                lambda props: {props["user"]: 1.0, props["unregistered"]: "y"},
                ProgrammingError,
                'Unrecognized configuration property "missing"',
            ),
            (
                lambda props: {props["user"]: 999.0},
                ProgrammingError,
                r"Invalid value 999\.0 for connection property",
            ),
            (
                lambda props: {props["user"]: None},
                ProgrammingError,
                'Invalid value None for connection property "timeout"',
            ),
            (
                lambda props: {props["user"]: 1.0, props["forged_read_only"]: "hacked"},
                ProgrammingError,
                'Connection property "commit_timestamp" is read-only',
            ),
            (
                lambda _props: [("timeout", 1.0)],
                TypeError,
                "Statement scope overrides must be a mapping",
            ),
        ],
    )
    def test_statement_scope_rejects_invalid_overrides_atomically(
        self,
        build_overrides: Callable[[dict[str, ConnectionProperty[Any]]], Any],
        expected_error: type[Exception],
        expected_match: str,
    ) -> None:
        user_property = ConnectionProperty(
            name="timeout",
            description="Timeout.",
            default_value=30.0,
            valid_values=(1.0, 15.0, 30.0),
        )
        startup_property = ConnectionProperty(
            name="dialect",
            description="Dialect.",
            default_value="GOOGLE_STANDARD_SQL",
            context=PropertyContext.STARTUP,
        )
        read_only_property = ConnectionProperty(
            name="commit_timestamp",
            description="Commit timestamp.",
            default_value="initial",
            read_only=True,
        )
        sensitive_property = ConnectionProperty(
            name="api_token",
            description="Sensitive API token.",
            default_value="secret",
            sensitive=True,
        )
        props: dict[str, ConnectionProperty[Any]] = {
            "user": user_property,
            "startup": startup_property,
            "sensitive": sensitive_property,
            "unregistered": ConnectionProperty(
                name="missing", description="Unregistered.", default_value="x"
            ),
            "forged_read_only": ConnectionProperty(
                name="commit_timestamp",
                description="Forged writable.",
                default_value="initial",
                read_only=False,
            ),
            "forged_startup": ConnectionProperty(
                name="dialect",
                description="Forged user-context dialect.",
                default_value="GOOGLE_STANDARD_SQL",
                context=PropertyContext.USER,
            ),
            "forged_sensitive": ConnectionProperty(
                name="api_token",
                description="Forged non-sensitive token.",
                default_value="secret",
                sensitive=False,
            ),
        }
        state = ConnectionState(
            properties={
                user_property.key: user_property,
                startup_property.key: startup_property,
                read_only_property.key: read_only_property,
                sensitive_property.key: sensitive_property,
            }
        )
        state.set_statement_scoped_value(user_property, 15.0)

        with pytest.raises(expected_error, match=expected_match):
            with state.statement_scope(overrides=build_overrides(props)):
                pytest.fail("Should not enter statement_scope with invalid overrides")
        assert state.get_value(user_property) == 15.0

    def test_statement_scope_supports_dynamic_extension_and_empty_overrides(
        self,
    ) -> None:
        user_property = ConnectionProperty(
            name="timeout",
            description="Timeout.",
            default_value=30.0,
            valid_values=(1.0, 15.0, 30.0),
        )
        dynamic_extension = ConnectionProperty(
            name="temp_hint",
            extension="custom",
            description="Dynamic statement-scoped extension.",
            default_value="default_hint",
        )
        state = ConnectionState(properties={user_property.key: user_property})
        state.set_statement_scoped_value(user_property, 15.0)

        with state.statement_scope(
            overrides={dynamic_extension: "hint_active"}, inherit=False
        ):
            assert state.get_value(dynamic_extension) == "hint_active"
        assert state.try_get_value(dynamic_extension) is None
        assert state.get_value(user_property) == 15.0

        with state.statement_scope(overrides={}, inherit=False):
            assert state.get_value(user_property) == 30.0
            state.set_statement_scoped_value(user_property, 1.0)
            with state.statement_scope(inherit=True):
                assert state.get_value(user_property) == 1.0
                state.set_statement_scoped_value(user_property, 30.0)
            assert state.get_value(user_property) == 1.0
        assert state.get_value(user_property) == 15.0

    @pytest.mark.parametrize("state_type", STATE_TYPES)
    @pytest.mark.parametrize("lifecycle_action", ["commit", "rollback"])
    def test_commit_and_rollback_preserve_statement_scoped_values_and_frames(
        self, state_type: ConnectionStateType, lifecycle_action: str
    ) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        timeout_property = ConnectionProperty(
            name="statement_timeout",
            description="Statement timeout.",
            default_value=30.0,
        )
        state = _make_state(
            state_type,
            properties={
                tag_property.key: tag_property,
                timeout_property.key: timeout_property,
            },
        )
        trigger = getattr(state, lifecycle_action)

        # Pre-staged statement-scoped value survives commit/rollback.
        state.set_statement_scoped_value(tag_property, "prestaged_tag")
        trigger()
        assert state.get_value(tag_property) == "prestaged_tag"

        # Active statement_scope overrides and enclosing saved frames survive commit/rollback.
        with state.statement_scope(overrides={timeout_property: 10.0}):
            assert state.get_value(tag_property) == "prestaged_tag"
            assert state.get_value(timeout_property) == 10.0
            with state.statement_scope(
                overrides={timeout_property: 2.0}, inherit=False
            ):
                state.set_local_value(timeout_property, 99.0, in_transaction=True)
                trigger()
                assert state.get_value(timeout_property) == 2.0
                assert state.get_value(tag_property) is None
            # Outer scope frame is preserved intact after inner commit/rollback.
            assert state.get_value(tag_property) == "prestaged_tag"
            assert state.get_value(timeout_property) == 10.0
        assert state.get_value(tag_property) is None
        assert state.get_value(timeout_property) == 30.0

    def test_reset_inside_statement_scope_clears_active_and_enclosing_frames(
        self,
    ) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={tag_property.key: tag_property},
        )

        # Case 1: reset() inside isolated statement_scope(inherit=False)
        state.set_statement_scoped_value(tag_property, "prestaged_tag")
        state.set_statement_scoped_string_value("custom", "ephemeral", "temp_value")
        with state.statement_scope(inherit=False):
            state.reset()
        assert state.get_value(tag_property) is None
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.ephemeral"',
        ):
            state.get_property_value_by_name("custom", "ephemeral")

        # Case 2: reset() inside nested statement_scope(inherit=True)
        with state.statement_scope(overrides={tag_property: "outer_tag"}):
            with state.statement_scope(inherit=True):
                state.reset()
            assert state.get_value(tag_property) is None
        assert state.get_value(tag_property) is None

    def test_failed_override_does_not_push_statement_scope_frame(self) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            value_type=str,
            null_allowed=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={tag_property.key: tag_property},
        )
        state.set_statement_scoped_value(tag_property, "prestaged")
        with pytest.raises(ProgrammingError, match="Invalid value 123"):
            with state.statement_scope(overrides={tag_property: 123}):
                pytest.fail("Should not enter statement_scope on invalid override")

        # Subsequent outermost scope still clears the pre-staged override on exit.
        with state.statement_scope():
            assert state.get_value(tag_property) == "prestaged"
        assert state.get_value(tag_property) is None

    def test_exception_unwinds_multiple_nested_and_isolated_statement_scopes(
        self,
    ) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        timeout_property = ConnectionProperty(
            name="statement_timeout",
            description="Statement timeout.",
            default_value=30.0,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                tag_property.key: tag_property,
                timeout_property.key: timeout_property,
            },
        )
        with pytest.raises(RuntimeError, match="inner failure"):
            with state.statement_scope(overrides={tag_property: "outer"}):
                with state.statement_scope(
                    overrides={timeout_property: 10.0}, inherit=True
                ):
                    with state.statement_scope(
                        overrides={tag_property: "isolated"}, inherit=False
                    ):
                        assert state.get_value(tag_property) == "isolated"
                        assert state.get_value(timeout_property) == 30.0
                        raise RuntimeError("inner failure")
        assert state.get_value(tag_property) is None
        assert state.get_value(timeout_property) == 30.0

    def test_out_of_order_statement_scope_exit_raises_runtime_error(self) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={tag_property.key: tag_property},
        )
        outer_scope = state.statement_scope(overrides={tag_property: "outer"})
        inner_scope = state.statement_scope(overrides={tag_property: "inner"})
        outer_scope.__enter__()
        inner_scope.__enter__()
        with pytest.raises(RuntimeError, match="statement_scope exited out of order"):
            outer_scope.__exit__(None, None, None)
        # Inner scope can still exit cleanly once the outer violation is raised.
        inner_scope.__exit__(None, None, None)
        assert state.get_value(tag_property) == "outer"

    def test_clear_statement_scoped_values_preserves_outer_saved_frames(self) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={tag_property.key: tag_property},
        )

        # Nested inherit=True: clearing inside inner scope clears only inner frame;
        # exiting restores the enclosing scope's saved frame.
        with state.statement_scope(overrides={tag_property: "outer_tag"}):
            with state.statement_scope(
                overrides={tag_property: "inner_tag"}, inherit=True
            ):
                assert state.get_value(tag_property) == "inner_tag"
                state.clear_statement_scoped_values()
                assert state.get_value(tag_property) is None
            assert state.get_value(tag_property) == "outer_tag"
        assert state.get_value(tag_property) is None

        # Isolated inherit=False: clearing inside isolated scope preserves caller's frame.
        state.set_statement_scoped_value(tag_property, "prestaged_tag")
        with state.statement_scope(
            overrides={tag_property: "isolated_tag"}, inherit=False
        ):
            assert state.get_value(tag_property) == "isolated_tag"
            state.clear_statement_scoped_values()
            assert state.get_value(tag_property) is None
        assert state.get_value(tag_property) == "prestaged_tag"
        state.clear_statement_scoped_values()
        assert state.get_value(tag_property) is None


class TestSnapshotAndAllValues:
    def test_snapshot_isolates_all_layers_and_aliases(self) -> None:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="default_val",
            converter=_convert_string,
        )
        other_property = ConnectionProperty(
            name="other_property",
            description="Other property.",
            default_value="other_default",
            converter=_convert_string,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                my_property.key: my_property,
                other_property.key: other_property,
            },
            aliases={"alias_one": "my_property"},
        )

        state.set_value(my_property, "session_1", in_transaction=False)
        state.set_value(my_property, "tx_1", in_transaction=True)
        state.set_local_value(my_property, "local_1", in_transaction=True)
        state.set_statement_scoped_value(my_property, "stmt_1")

        captured = state.snapshot()
        assert captured is not state
        assert captured.get_value(my_property) == "stmt_1"

        # Mutate parent across all layers IN PLACE (statement, local, transaction)
        # before rollback/reset so shared layer dicts cannot go undetected.
        state.set_statement_scoped_value(my_property, "stmt_2")
        state.set_local_value(my_property, "local_2", in_transaction=True)
        state.set_value(
            other_property,
            "other_tx_2",
            in_transaction=True,
        )
        assert captured.get_value(my_property) == "stmt_1"
        assert captured.get_value(other_property) == "other_default"

        state.clear_statement_scoped_values()
        assert state.get_value(my_property) == "local_2"
        assert captured.get_value(my_property) == "stmt_1"

        state.rollback()
        state.reset()
        state.add_alias("alias_two", "other_property")

        # Snapshot preserves its exact point-in-time values and aliases.
        assert captured.get_value(my_property) == "stmt_1"
        captured.clear_statement_scoped_values()
        assert captured.get_value(my_property) == "local_1"
        captured.commit()
        assert captured.get_value(my_property) == "tx_1"
        assert captured.get_value(other_property) == "other_default"
        alias_cell = captured.get_property_value_by_name(None, "alias_one")
        assert alias_cell.property == my_property
        assert alias_cell.value == "tx_1"
        assert alias_cell.has_value is True
        # Returned cell is frozen and cannot be mutated by callers.
        with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
            alias_cell.value = "mutated_copy"  # type: ignore[misc]
        assert captured.get_value(my_property) == "tx_1"

        with pytest.raises(
            ProgrammingError, match='Unrecognized configuration property "alias_two"'
        ):
            captured.get_property_value_by_name(None, "alias_two")

        # Mutating snapshot does not bleed back into parent.
        captured.set_string_value(
            "ext",
            "prop",
            "snap_val",
            in_transaction=False,
        )
        assert captured.get_property_value_by_name("ext", "prop").value == "snap_val"
        with pytest.raises(
            ProgrammingError, match=r'Unrecognized configuration property "ext\.prop"'
        ):
            state.get_property_value_by_name("ext", "prop")

    def test_snapshot_empty_tombstones_and_internal_isolation(self) -> None:
        empty_state = ConnectionState()
        empty_snapshot = empty_state.snapshot()
        assert empty_snapshot is not empty_state
        assert empty_snapshot.get_all_values() == {}

        read_only_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="read_timestamp",
            description="Read timestamp.",
            default_value=None,
            has_default_value=False,
            null_allowed=True,
            read_only=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={read_only_property.key: read_only_property},
        )
        state.set_internal_value(read_only_property, "ts_1", in_transaction=False)
        state.set_string_value("custom", "flag", "on", in_transaction=False)
        # Stage a tombstone in _transaction_properties and snapshot before commit.
        state.reset_string_value("custom", "flag", in_transaction=True)
        captured = state.snapshot()

        # Mutate parent via set_internal_default_value and rollback.
        state.set_internal_default_value(read_only_property, in_transaction=False)
        state.rollback()
        assert state.get_property_value_by_name("custom", "flag").value == "on"
        assert state.get_property_value(read_only_property).has_value is False

        # Snapshot preserves its tombstone and pre-clear read_timestamp.
        assert captured.get_value(read_only_property) == "ts_1"
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.flag"',
        ):
            captured.get_property_value_by_name("custom", "flag")
        captured.commit()
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.flag"',
        ):
            captured.get_property_value_by_name("custom", "flag")

    @staticmethod
    def _make_layered_inspection_state() -> tuple[
        ConnectionState, ConnectionProperty[str]
    ]:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="initial",
        )
        sensitive_property = ConnectionProperty(
            name="credentials",
            description="Sensitive credentials.",
            default_value="secret_value",
            context=PropertyContext.STARTUP,
            sensitive=True,
        )
        internal_property = ConnectionProperty.create_internal(
            "_active_transaction_tag", "internal_initial"
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                my_property.key: my_property,
                sensitive_property.key: sensitive_property,
                internal_property.key: internal_property,
            },
        )
        for name, value in (
            ("committed_ext", "committed_val"),
            ("to_delete_ext", "before_delete"),
            ("local_tombstoned", "before_local_delete"),
            ("stmt_tombstoned", "before_stmt_delete"),
        ):
            state.set_string_value(
                "custom",
                name,
                value,
                in_transaction=False,
            )
        state.set_value(my_property, "tx_val", in_transaction=True)
        state.set_string_value(
            "custom",
            "tx_only_ext",
            "tx_ext_val",
            in_transaction=True,
        )
        state.reset_string_value("custom", "to_delete_ext", in_transaction=True)
        state.set_local_string_value(
            "custom", "local_tombstoned", "DEFAULT", in_transaction=True
        )
        state.set_statement_scoped_string_value("custom", "stmt_tombstoned", "DEFAULT")
        state.set_local_value(my_property, "local_val", in_transaction=True)
        state.set_statement_scoped_value(my_property, "stmt_val")
        return state, my_property

    def test_get_all_values_default_and_opt_in_filtering(self) -> None:
        state, my_property = self._make_layered_inspection_state()

        # Default get_all_values() excludes sensitive/internal properties and returns committed state only.
        all_values = state.get_all_values()
        assert isinstance(all_values, MappingProxyType)
        assert set(all_values.keys()) == {
            "my_property",
            "custom.committed_ext",
            "custom.to_delete_ext",
            "custom.local_tombstoned",
            "custom.stmt_tombstoned",
        }
        assert all_values["my_property"].value == "initial"
        assert all_values["custom.committed_ext"].value == "committed_val"

        with pytest.raises(TypeError, match="does not support item assignment"):
            all_values["my_property"] = ConnectionPropertyValue.of(
                my_property, "hacked"
            )  # type: ignore[index]

        with_sensitive = state.get_all_values(include_sensitive=True)
        assert "credentials" in with_sensitive
        assert "_active_transaction_tag" not in with_sensitive

        with_internal = state.get_all_values(include_internal=True)
        assert "_active_transaction_tag" in with_internal
        assert "credentials" not in with_internal

        state.reset()
        assert set(state.get_all_values().keys()) == {"my_property"}
        assert set(state.get_all_values(include_uncommitted=True).keys()) == {
            "my_property"
        }

    def test_get_all_values_include_uncommitted_overlays_layers_and_omits_removed(
        self,
    ) -> None:
        state, _ = self._make_layered_inspection_state()

        effective_values = state.get_all_values(include_uncommitted=True)
        assert set(effective_values.keys()) == {
            "my_property",
            "custom.committed_ext",
            "custom.tx_only_ext",
        }
        assert effective_values["my_property"].value == "stmt_val"
        assert effective_values["custom.tx_only_ext"].value == "tx_ext_val"

        full_effective = state.get_all_values(
            include_uncommitted=True,
            include_sensitive=True,
            include_internal=True,
        )
        assert "credentials" in full_effective
        assert "_active_transaction_tag" in full_effective
        assert "custom.to_delete_ext" not in full_effective
        assert "custom.local_tombstoned" not in full_effective
        assert "custom.stmt_tombstoned" not in full_effective

        # Without a statement override, local overrides transaction-staged values.
        state.clear_statement_scoped_values()
        without_statement = state.get_all_values(include_uncommitted=True)
        assert without_statement["my_property"].value == "local_val"

    def test_returned_property_values_are_immutable(self) -> None:
        state, my_property = self._make_layered_inspection_state()

        all_values = state.get_all_values()
        with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
            all_values["my_property"].value = "mutated_outside"  # type: ignore[misc]

        tried = state.try_get_value(my_property)
        assert tried is not None
        assert tried.value == "stmt_val"
        with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
            tried.value = "mutated_try"  # type: ignore[misc]

        fetched = state.get_property_value(my_property)
        with pytest.raises(FrozenInstanceError, match="cannot assign to field"):
            fetched.value = "mutated_get"  # type: ignore[misc]

    def test_snapshot_inside_nested_statement_scope_has_independent_stack(self) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={tag_property.key: tag_property},
        )
        with state.statement_scope(overrides={tag_property: "outer_tag"}):
            with state.statement_scope(
                overrides={tag_property: "inner_tag"}, inherit=True
            ):
                captured = state.snapshot()
                assert captured.get_value(tag_property) == "inner_tag"

                # Entering statement_scope on the snapshot adopts its captured frame and
                # clears it on outermost exit without affecting the parent's active scopes.
                with captured.statement_scope(
                    overrides={tag_property: "snapshot_override"}, inherit=True
                ):
                    assert captured.get_value(tag_property) == "snapshot_override"
                    assert state.get_value(tag_property) == "inner_tag"
                assert captured.get_value(tag_property) is None
                assert state.get_value(tag_property) == "inner_tag"
            assert state.get_value(tag_property) == "outer_tag"
        assert state.get_value(tag_property) is None


class TestStringScopeOperationsAndMultiPropertyStaging:
    @pytest.mark.parametrize("state_type", STATE_TYPES)
    def test_local_and_statement_string_operations_with_value_null_default(
        self, state_type: ConnectionStateType
    ) -> None:
        my_property = ConnectionProperty(
            name="my_property",
            description="Test property.",
            default_value="prop_default",
            has_default_value=False,
            converter=_convert_string,
        )
        state = _make_state(
            state_type,
            properties={my_property.key: my_property},
            initial_values={
                my_property.key: ConnectionPropertyValue.of(
                    my_property, "startup_initial"
                )
            },
        )
        state.set_value(
            my_property,
            "session_changed",
            in_transaction=False,
        )

        # Local string value, NULL (property default), and DEFAULT (startup reset).
        state.set_local_string_value(
            None, "my_property", "local_str", in_transaction=True
        )
        assert state.get_value(my_property) == "local_str"

        state.set_local_string_value(None, "my_property", "NULL", in_transaction=True)
        local_null = state.get_property_value(my_property)
        assert local_null.value == "prop_default"
        assert local_null.has_value is False

        state.set_local_string_value(
            None, "my_property", "DEFAULT", in_transaction=True
        )
        local_default = state.get_property_value(my_property)
        assert local_default.value == "startup_initial"
        assert local_default.has_value is True

        # Statement-scoped string value, NULL (property default), and DEFAULT (startup reset).
        state.set_statement_scoped_string_value(None, "my_property", "stmt_str")
        assert state.get_value(my_property) == "stmt_str"

        state.set_statement_scoped_string_value(None, "my_property", "NULL")
        statement_null = state.get_property_value(my_property)
        assert statement_null.value == "prop_default"
        assert statement_null.has_value is False

        state.set_statement_scoped_string_value(None, "my_property", "DEFAULT")
        statement_default = state.get_property_value(my_property)
        assert statement_default.value == "startup_initial"
        assert statement_default.has_value is True

        # Clearing statement scope reveals local; committing reveals session_changed.
        state.clear_statement_scoped_values()
        assert state.get_value(my_property) == "startup_initial"
        state.commit()
        assert state.get_value(my_property) == "session_changed"

    def test_allow_special_keywords_false_preserves_literal_null_and_default(
        self,
    ) -> None:
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            null_allowed=True,
            converter=_convert_string,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={tag_property.key: tag_property},
            aliases={
                "request_tag": "statement_tag",
                "readonly_tag": PropertyAlias(
                    name="readonly_tag", target="statement_tag", read_only=True
                ),
            },
        )

        state.set_string_value(
            None,
            "statement_tag",
            "null",
            in_transaction=False,
            allow_special_keywords=False,
        )
        assert state.get_value(tag_property) == "null"

        state.set_local_string_value(
            None,
            "request_tag",
            "default",
            in_transaction=True,
            allow_special_keywords=False,
        )
        assert state.get_value(tag_property) == "default"

        state.set_statement_scoped_string_value(
            None,
            "request_tag",
            "DEFAULT",
            allow_special_keywords=False,
        )
        assert state.get_value(tag_property) == "DEFAULT"

        with pytest.raises(ProgrammingError, match="is read-only"):
            state.set_string_value(
                None,
                "readonly_tag",
                "default",
                in_transaction=False,
                allow_special_keywords=False,
            )

    @pytest.mark.parametrize("literal_keyword", ["null", "default"])
    def test_allow_special_keywords_false_sends_keywords_to_non_string_converter(
        self, literal_keyword: str
    ) -> None:
        integer_property = ConnectionProperty(
            name="retry_count",
            description="Retry count.",
            default_value=3,
            converter=_convert_non_negative_int,
        )
        numeric_state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={integer_property.key: integer_property},
        )
        with pytest.raises(
            ProgrammingError,
            match='Invalid value for connection property "retry_count"',
        ):
            numeric_state.set_string_value(
                None,
                "retry_count",
                literal_keyword,
                in_transaction=False,
                allow_special_keywords=False,
            )

    def test_multiple_properties_in_transaction_and_local_maps_and_unregistered_internal_reset(
        self,
    ) -> None:
        property_one = ConnectionProperty(
            name="prop_one", description="First property.", default_value="one_0"
        )
        property_two = ConnectionProperty(
            name="prop_two", description="Second property.", default_value="two_0"
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                property_one.key: property_one,
                property_two.key: property_two,
            },
        )

        # Stage multiple properties in transaction and local maps.
        state.set_value(property_one, "one_tx", in_transaction=True)
        state.set_value(property_two, "two_tx", in_transaction=True)
        state.set_local_value(property_one, "one_local", in_transaction=True)
        state.set_local_value(property_two, "two_local", in_transaction=True)

        # Updating property_one removes only property_one from local, keeping property_two local.
        state.set_value(property_one, "one_tx_2", in_transaction=True)
        assert state.get_value(property_one) == "one_tx_2"
        assert state.get_value(property_two) == "two_local"
        state.commit()
        assert state.get_value(property_one) == "one_tx_2"
        assert state.get_value(property_two) == "two_tx"

        # Resetting a never-set unregistered internal property initializes it to default.
        never_set_internal = ConnectionProperty.create_internal(
            "_never_set_internal", "internal_default"
        )
        state.reset_value(never_set_internal, in_transaction=False)
        assert state.get_value(never_set_internal) == "internal_default"

        # Resetting a local-only unregistered internal property transactionally stages its default.
        local_only_internal = ConnectionProperty.create_internal(
            "_local_only_internal", "internal_baseline"
        )
        state.set_local_value(local_only_internal, "temp_local", in_transaction=True)
        assert state.get_value(local_only_internal) == "temp_local"
        state.reset_value(local_only_internal, in_transaction=True)
        assert state.get_value(local_only_internal) == "internal_baseline"
        state.commit()
        assert state.get_value(local_only_internal) == "internal_baseline"

    def test_statement_scope_overrides_removed_dynamic_extension(self) -> None:
        dynamic_extension = ConnectionProperty(
            name="removed_ext",
            extension="custom",
            description="Dynamic extension.",
            default_value=None,
            has_default_value=False,
            null_allowed=True,
            converter=_convert_string,
        )
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_string_value(
            "custom",
            "removed_ext",
            "committed_v",
            in_transaction=False,
        )
        state.reset_string_value(
            "custom",
            "removed_ext",
            in_transaction=True,
        )
        with state.statement_scope(overrides={dynamic_extension: "scoped_v"}):
            assert state.get_value(dynamic_extension) == "scoped_v"
            assert (
                state.get_property_value_by_name("custom", "removed_ext").value
                == "scoped_v"
            )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.removed_ext"',
        ):
            state.get_property_value_by_name("custom", "removed_ext")

    def test_direct_reset_string_value_clears_shadowing_tx_and_local_layers(
        self,
    ) -> None:
        registered_property = ConnectionProperty(
            name="mode",
            description="Mode property.",
            default_value="default_mode",
            converter=_convert_string,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={registered_property.key: registered_property},
            initial_values={
                registered_property.key: ConnectionPropertyValue.of(
                    registered_property, "startup_mode"
                )
            },
        )
        state.set_value(
            registered_property,
            "tx_mode",
            in_transaction=True,
        )
        state.set_local_value(registered_property, "local_mode", in_transaction=True)
        assert state.get_value(registered_property) == "local_mode"
        state.reset_string_value(
            None,
            "mode",
            in_transaction=False,
        )
        assert state.get_value(registered_property) == "startup_mode"
        assert state.has_transactional_changes() is False
        state.commit()
        assert state.get_value(registered_property) == "startup_mode"

    def test_driver_transaction_retry_commit_and_autocommit_lifecycle(self) -> None:
        autocommit_property = ConnectionProperty(
            name="autocommit",
            description="Autocommit flag.",
            default_value=False,
            value_type=bool,
        )
        isolation_property = ConnectionProperty(
            name="isolation_level",
            description="Transaction isolation level.",
            default_value="SERIALIZABLE",
            value_type=str,
            valid_values=("SERIALIZABLE", "REPEATABLE_READ"),
        )
        timeout_property: ConnectionProperty[Optional[float]] = ConnectionProperty(
            name="statement_timeout",
            description="Statement timeout.",
            default_value=None,
            value_type=(int, float),
            null_allowed=True,
        )
        tag_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="statement_tag",
            description="Statement tag.",
            default_value=None,
            value_type=str,
            null_allowed=True,
        )
        commit_ts_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="commit_timestamp",
            description="Last commit timestamp.",
            default_value=None,
            has_default_value=False,
            value_type=str,
            null_allowed=True,
            read_only=True,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                autocommit_property.key: autocommit_property,
                isolation_property.key: isolation_property,
                timeout_property.key: timeout_property,
                tag_property.key: tag_property,
                commit_ts_property.key: commit_ts_property,
            },
        )

        # 1. Implicit transaction (autocommit=False): BEGIN ISOLATION LEVEL sets
        # local override and SET statement_timeout stages a transactional change.
        state.set_local_value(
            isolation_property, "REPEATABLE_READ", in_transaction=True
        )
        state.set_value(timeout_property, 15.0, in_transaction=True)

        # 2. Executing statement stages a statement-scoped tag; on Aborted,
        # replay isolates prior statements (inherit=False) without losing tx/local
        # state or the aborting statement's tag.
        with state.statement_scope(overrides={tag_property: "insert_order"}):
            assert state.get_value(isolation_property) == "REPEATABLE_READ"
            assert state.get_value(timeout_property) == 15.0
            assert state.get_value(tag_property) == "insert_order"

            with state.statement_scope(inherit=False):
                assert state.get_value(tag_property) is None
                assert state.get_value(isolation_property) == "REPEATABLE_READ"
                assert state.get_value(timeout_property) == 15.0

            assert state.get_value(tag_property) == "insert_order"
        assert state.get_value(tag_property) is None

        # 3. Non-retryable commit failure rolls back staged and local state.
        state.rollback()
        assert state.get_value(isolation_property) == "SERIALIZABLE"
        assert state.get_value(timeout_property) is None
        assert state.has_transactional_changes() is False

        # 4. Next transaction commits cleanly and records runtime commit_timestamp.
        state.set_local_value(
            isolation_property, "REPEATABLE_READ", in_transaction=True
        )
        state.set_value(timeout_property, 20.0, in_transaction=True)
        state.commit()
        state.set_internal_value(
            commit_ts_property, "2026-12-06T12:00:00Z", in_transaction=False
        )
        assert state.get_value(isolation_property) == "SERIALIZABLE"
        assert state.get_value(timeout_property) == 20.0
        assert state.get_value(commit_ts_property) == "2026-12-06T12:00:00Z"
        assert state.has_transactional_changes() is False

        # 5. Transition autocommit False -> True stages then commits immediately.
        state.set_value(autocommit_property, True, in_transaction=True)
        state.commit()
        assert state.get_value(autocommit_property) is True
        assert state.has_transactional_changes() is False
