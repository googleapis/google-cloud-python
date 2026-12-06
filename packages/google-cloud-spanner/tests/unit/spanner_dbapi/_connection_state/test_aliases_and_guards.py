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

"""Unit tests for property aliases, read-only, sensitive, and internal guards."""

from collections.abc import Callable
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
    _convert_non_negative_int,
    _convert_string,
    _make_state,
)


def _make_alias_state() -> tuple[ConnectionState, ConnectionProperty[int]]:
    target_property = ConnectionProperty(
        name="statement_timeout",
        description="Statement timeout.",
        default_value=10,
        converter=_convert_non_negative_int,
    )
    state = ConnectionState(
        properties={target_property.key: target_property},
        aliases={
            "timeout": "statement_timeout",
            "ro_timeout": PropertyAlias(
                name="ro_timeout", target="statement_timeout", read_only=True
            ),
            "tuple_ro_timeout": ("statement_timeout", True),
        },
    )
    return state, target_property


def _make_sensitive_state(
    property_context: PropertyContext,
) -> tuple[ConnectionState, ConnectionProperty[str]]:
    secret_property = ConnectionProperty(
        name="credentials",
        description="Sensitive credentials.",
        default_value="initial_secret",
        context=property_context,
        sensitive=True,
        converter=_convert_string,
    )
    state = ConnectionState(
        properties={secret_property.key: secret_property},
        aliases={
            "creds_alias": "credentials",
            "creds_ro_alias": PropertyAlias(
                name="creds_ro_alias", target="credentials", read_only=True
            ),
        },
    )
    return state, secret_property


class TestPropertyAliases:
    def test_read_write_aliases_and_case_insensitive_lookup(self) -> None:
        state, target_property = _make_alias_state()
        state.add_alias("added_alias", "statement_timeout")

        assert state.get_property_value_by_name(None, "timeout").value == 10
        timeout_entry = state.get_property_value_by_name("", "TIMEOUT")
        assert timeout_entry.property == target_property
        assert timeout_entry.value == 10
        assert timeout_entry.has_value is True
        assert state.get_property_value_by_name(None, "ro_timeout").value == 10
        assert state.get_property_value_by_name(None, "tuple_ro_timeout").value == 10

        state.set_string_value(
            None,
            "added_alias",
            "42",
            in_transaction=False,
        )
        assert state.get_value(target_property) == 42
        assert state.get_property_value_by_name(None, "ro_timeout").value == 42

    @pytest.mark.parametrize(
        "invoke",
        [
            lambda state: state.set_string_value(
                None,
                "ro_timeout",
                "5",
                in_transaction=False,
            ),
            lambda state: state.set_local_string_value(
                None, "ro_timeout", "5", in_transaction=True
            ),
            lambda state: state.set_statement_scoped_string_value(
                None, "ro_timeout", "5"
            ),
            lambda state: state.reset_string_value(
                None, "ro_timeout", in_transaction=False
            ),
            lambda state: state.set_string_value(
                None,
                "tuple_ro_timeout",
                "5",
                in_transaction=False,
            ),
        ],
    )
    def test_read_only_aliases_reject_writes_and_resets(
        self, invoke: Callable[[ConnectionState], Any]
    ) -> None:
        state, _ = _make_alias_state()
        with pytest.raises(ProgrammingError, match="is read-only"):
            invoke(state)

    def test_aliases_do_not_apply_to_extension_properties_or_chain_recursively(
        self,
    ) -> None:
        state, target_property = _make_alias_state()
        state.set_string_value(
            "custom",
            "timeout",
            "custom_value",
            in_transaction=False,
        )
        assert (
            state.get_property_value_by_name("custom", "timeout").value
            == "custom_value"
        )
        assert state.get_value(target_property) == 10

        state.add_alias("chained_alias", "timeout")
        with pytest.raises(
            ProgrammingError, match='Unrecognized configuration property "timeout"'
        ):
            state.get_property_value_by_name(None, "chained_alias")

    def test_add_alias_replaces_existing_mapping(self) -> None:
        first_property = ConnectionProperty(
            name="statement_timeout",
            description="First timeout.",
            default_value=10,
            converter=_convert_non_negative_int,
        )
        second_property = ConnectionProperty(
            name="second_timeout",
            description="Second timeout.",
            default_value=99,
            converter=_convert_non_negative_int,
        )
        state = ConnectionState(
            properties={
                first_property.key: first_property,
                second_property.key: second_property,
            },
            aliases={"alias_a": "statement_timeout"},
        )
        assert state.get_property_value_by_name(None, "alias_a").value == 10
        state.add_alias("ALIAS_A", "second_timeout", read_only=True)
        assert state.get_property_value_by_name(None, "alias_a").value == 99
        with pytest.raises(ProgrammingError, match="is read-only"):
            state.set_string_value(
                None,
                "alias_a",
                "12",
                in_transaction=False,
            )


class TestReadOnlyAndStartupGuards:
    def test_startup_properties_are_configured_via_initial_values_and_immutable_after_init(
        self,
    ) -> None:
        read_only_startup = ConnectionProperty(
            name="database_dialect",
            description="Database dialect.",
            default_value="GOOGLE_STANDARD_SQL",
            context=PropertyContext.STARTUP,
            read_only=True,
            converter=_convert_string,
        )
        writable_startup = ConnectionProperty(
            name="database_role",
            description="Database role.",
            default_value="",
            context=PropertyContext.STARTUP,
            converter=_convert_string,
        )
        state = ConnectionState(
            properties={
                read_only_startup.key: read_only_startup,
                writable_startup.key: writable_startup,
            },
            initial_values={
                read_only_startup.key: ConnectionPropertyValue.of(
                    read_only_startup, "POSTGRESQL"
                ),
                writable_startup.key: ConnectionPropertyValue.of(
                    writable_startup, "reader"
                ),
            },
        )
        assert state.get_value(read_only_startup) == "POSTGRESQL"
        assert state.get_value(writable_startup) == "reader"

        for blocked in (
            lambda: state.set_value(writable_startup, "admin", in_transaction=False),
            lambda: state.set_default_value(writable_startup, in_transaction=False),
            lambda: state.reset_value(writable_startup, in_transaction=False),
            lambda: state.set_local_value(
                writable_startup, "admin", in_transaction=True
            ),
            lambda: state.set_statement_scoped_value(writable_startup, "admin"),
            lambda: state.set_string_value(
                None, "database_role", "admin", in_transaction=False
            ),
            lambda: state.set_internal_value(
                read_only_startup, "GOOGLE_STANDARD_SQL", in_transaction=False
            ),
            lambda: state.set_internal_default_value(
                read_only_startup, in_transaction=False
            ),
            lambda: state.set_internal_value(
                read_only_startup, "GOOGLE_STANDARD_SQL", in_transaction=True
            ),
            lambda: state.set_internal_default_value(
                read_only_startup, in_transaction=True
            ),
        ):
            with pytest.raises(
                ProgrammingError,
                match="has context STARTUP and cannot be modified after initialization",
            ):
                blocked()

    @pytest.mark.parametrize(
        "invoke",
        [
            lambda state, prop: state.set_value(
                prop, "2026-01-01", in_transaction=False
            ),
            lambda state, prop: state.set_default_value(prop, in_transaction=False),
            lambda state, prop: state.reset_value(prop, in_transaction=False),
            lambda state, prop: state.set_local_value(
                prop, "2026-01-01", in_transaction=True
            ),
            lambda state, prop: state.reset_local_value(prop, in_transaction=True),
            lambda state, prop: state.set_statement_scoped_value(prop, "2026-01-01"),
            lambda state, prop: state.reset_statement_scoped_value(prop),
            lambda state, _prop: state.set_string_value(
                None,
                "commit_timestamp",
                "2026-01-01",
                in_transaction=False,
            ),
            lambda state, _prop: state.reset_string_value(
                None,
                "commit_timestamp",
                in_transaction=False,
            ),
        ],
    )
    def test_read_only_property_rejects_user_writes_and_resets(
        self,
        invoke: Callable[[ConnectionState, ConnectionProperty[Optional[str]]], Any],
    ) -> None:
        commit_timestamp_property: ConnectionProperty[Optional[str]] = (
            ConnectionProperty(
                name="commit_timestamp",
                description="Commit timestamp.",
                default_value=None,
                null_allowed=True,
                context=PropertyContext.USER,
                read_only=True,
                converter=_convert_string,
            )
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={commit_timestamp_property.key: commit_timestamp_property},
        )
        with pytest.raises(ProgrammingError, match="is read-only"):
            invoke(state, commit_timestamp_property)

    def test_read_only_property_allows_internal_writes_and_default_clears(self) -> None:
        commit_timestamp_property: ConnectionProperty[Optional[str]] = (
            ConnectionProperty(
                name="commit_timestamp",
                description="Commit timestamp.",
                default_value=None,
                null_allowed=True,
                context=PropertyContext.USER,
                read_only=True,
                converter=_convert_string,
            )
        )
        read_timestamp_property: ConnectionProperty[Optional[str]] = ConnectionProperty(
            name="read_timestamp",
            description="Read timestamp.",
            default_value=None,
            has_default_value=False,
            null_allowed=True,
            context=PropertyContext.USER,
            read_only=True,
        )
        dialect_property = ConnectionProperty(
            name="database_dialect",
            description="Database dialect.",
            default_value="GOOGLE_STANDARD_SQL",
            context=PropertyContext.STARTUP,
            read_only=True,
            converter=_convert_string,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={
                commit_timestamp_property.key: commit_timestamp_property,
                read_timestamp_property.key: read_timestamp_property,
                dialect_property.key: dialect_property,
            },
        )

        state.set_internal_value(
            commit_timestamp_property, "2026-05-01T12:00:00Z", in_transaction=False
        )
        assert state.get_value(commit_timestamp_property) == "2026-05-01T12:00:00Z"
        timestamp_entry = state.get_property_value_by_name(None, "commit_timestamp")
        assert timestamp_entry.value == "2026-05-01T12:00:00Z"
        assert timestamp_entry.has_value is True

        state.set_internal_value(
            read_timestamp_property, "2026-05-01T12:00:00Z", in_transaction=False
        )
        assert (
            state.get_property_value_by_name(None, "read_timestamp").has_value is True
        )
        state.set_internal_default_value(read_timestamp_property, in_transaction=False)
        cleared_entry = state.get_property_value_by_name(None, "read_timestamp")
        assert cleared_entry.value is None
        assert cleared_entry.has_value is False


class TestSensitivePropertyGuards:
    @pytest.mark.parametrize(
        "property_context", [PropertyContext.STARTUP, PropertyContext.USER]
    )
    def test_allows_programmatic_reads_and_initial_values(
        self, property_context: PropertyContext
    ) -> None:
        state, secret_property = _make_sensitive_state(property_context)
        assert state.get_value(secret_property) == "initial_secret"
        assert state.find_property(None, "credentials").sensitive is True
        assert state.find_property(None, "creds_alias").sensitive is True

    @pytest.mark.parametrize(
        "property_context", [PropertyContext.STARTUP, PropertyContext.USER]
    )
    @pytest.mark.parametrize(
        "lookup_name",
        ["credentials", "CREDENTIALS", "creds_alias", "creds_ro_alias"],
    )
    def test_rejects_string_reads(
        self, property_context: PropertyContext, lookup_name: str
    ) -> None:
        state, _ = _make_sensitive_state(property_context)
        with pytest.raises(
            ProgrammingError,
            match='Cannot read sensitive connection property "credentials"',
        ):
            state.get_property_value_by_name(None, lookup_name)

    @pytest.mark.parametrize(
        "property_context", [PropertyContext.STARTUP, PropertyContext.USER]
    )
    @pytest.mark.parametrize(
        "invoke",
        [
            lambda state, prop: state.set_value(prop, "leaked", in_transaction=False),
            lambda state, prop: state.set_default_value(prop, in_transaction=False),
            lambda state, prop: state.reset_value(prop, in_transaction=False),
            lambda state, prop: state.set_local_value(
                prop, "leaked", in_transaction=True
            ),
            lambda state, prop: state.set_local_default_value(
                prop, in_transaction=True
            ),
            lambda state, prop: state.reset_local_value(prop, in_transaction=True),
            lambda state, prop: state.set_statement_scoped_value(prop, "leaked"),
            lambda state, prop: state.set_statement_scoped_default_value(prop),
            lambda state, prop: state.reset_statement_scoped_value(prop),
            lambda state, _prop: state.set_string_value(
                None,
                "credentials",
                "leaked",
                in_transaction=False,
            ),
            lambda state, _prop: state.set_string_value(
                None,
                "credentials",
                "NULL",
                in_transaction=False,
            ),
            lambda state, _prop: state.set_string_value(
                None,
                "credentials",
                "DEFAULT",
                in_transaction=False,
            ),
            lambda state, _prop: state.set_string_value(
                None,
                "creds_ro_alias",
                "leaked",
                in_transaction=False,
            ),
            lambda state, _prop: state.set_local_string_value(
                None, "credentials", "leaked", in_transaction=True
            ),
            lambda state, _prop: state.set_statement_scoped_string_value(
                None, "credentials", "leaked"
            ),
            lambda state, _prop: state.reset_string_value(
                None,
                "credentials",
                in_transaction=False,
            ),
            lambda state, prop: state.set_internal_value(
                prop, "leaked", in_transaction=False
            ),
            lambda state, prop: state.set_internal_default_value(
                prop, in_transaction=False
            ),
        ],
    )
    def test_rejects_user_and_internal_mutations(
        self,
        property_context: PropertyContext,
        invoke: Callable[[ConnectionState, ConnectionProperty[str]], Any],
    ) -> None:
        state, secret_property = _make_sensitive_state(property_context)
        with pytest.raises(
            ProgrammingError,
            match='Cannot modify sensitive connection property "credentials"',
        ):
            invoke(state, secret_property)
        assert state.get_value(secret_property) == "initial_secret"

    @pytest.mark.parametrize(
        "property_context", [PropertyContext.STARTUP, PropertyContext.USER]
    )
    @pytest.mark.parametrize(
        "invoke",
        [
            lambda state, forged: state.set_internal_value(
                forged, "bypassed", in_transaction=False
            ),
            lambda state, forged: state.set_internal_default_value(
                forged, in_transaction=False
            ),
            lambda state, forged: state.set_value(
                forged, "bypassed", in_transaction=False
            ),
            lambda state, forged: state.set_local_value(
                forged, "bypassed", in_transaction=True
            ),
            lambda state, forged: state.set_statement_scoped_value(forged, "bypassed"),
            lambda state, forged: state.reset_value(forged, in_transaction=False),
        ],
    )
    def test_forged_property_cannot_bypass_sensitive_guard(
        self,
        property_context: PropertyContext,
        invoke: Callable[[ConnectionState, ConnectionProperty[str]], Any],
    ) -> None:
        state, secret_property = _make_sensitive_state(property_context)
        forged_property = ConnectionProperty(
            name="credentials",
            description="Forged non-sensitive property definition.",
            default_value="",
            context=PropertyContext.USER,
            sensitive=False,
        )
        with pytest.raises(
            ProgrammingError,
            match='Cannot modify sensitive connection property "credentials"',
        ):
            invoke(state, forged_property)
        assert state.get_value(secret_property) == "initial_secret"


class TestForgedAndGuardedExtensions:
    @pytest.mark.parametrize(
        ("registered_kwargs", "forged_kwargs", "expected_pattern"),
        [
            (
                {"read_only": True},
                {"read_only": False},
                "is read-only",
            ),
            (
                {"context": PropertyContext.STARTUP},
                {"context": PropertyContext.USER},
                "has context STARTUP and cannot be modified after initialization",
            ),
        ],
    )
    def test_forged_property_cannot_bypass_read_only_or_startup_guard(
        self,
        registered_kwargs: dict[str, Any],
        forged_kwargs: dict[str, Any],
        expected_pattern: str,
    ) -> None:
        registered_property = ConnectionProperty(
            name="guarded_prop",
            description="Guarded property.",
            default_value="locked",
            **registered_kwargs,
        )
        forged_property = ConnectionProperty(
            name="guarded_prop",
            description="Forged property.",
            default_value="locked",
            **forged_kwargs,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={registered_property.key: registered_property},
        )
        for operation in (
            lambda: state.set_value(
                forged_property,
                "hacked",
                in_transaction=False,
            ),
            lambda: state.set_local_value(
                forged_property, "hacked", in_transaction=True
            ),
            lambda: state.set_statement_scoped_value(forged_property, "hacked"),
            lambda: state.reset_value(
                forged_property,
                in_transaction=False,
            ),
        ):
            with pytest.raises(ProgrammingError, match=expected_pattern):
                operation()
        assert state.get_value(registered_property) == "locked"

    def test_forged_property_cannot_bypass_valid_values(self) -> None:
        bounded_property = ConnectionProperty(
            name="bounded_prop",
            description="Bounded property.",
            default_value="allowed",
            valid_values=("allowed",),
        )
        forged_bounded = ConnectionProperty(
            name="bounded_prop",
            description="Forged unbounded.",
            default_value="allowed",
            valid_values=None,
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={bounded_property.key: bounded_property},
        )
        with pytest.raises(ProgrammingError, match="Invalid value 'disallowed'"):
            state.set_value(
                forged_bounded,
                "disallowed",
                in_transaction=False,
            )
        assert state.get_value(bounded_property) == "allowed"

    def test_direct_writes_cannot_bypass_staged_read_only_extension(self) -> None:
        staged_read_only_extension: ConnectionProperty[Optional[str]] = (
            ConnectionProperty(
                name="protected",
                extension="custom",
                description="Staged read-only extension.",
                default_value=None,
                null_allowed=True,
                read_only=True,
            )
        )
        forged_writable_extension: ConnectionProperty[Optional[str]] = (
            ConnectionProperty(
                name="protected",
                extension="custom",
                description="Forged writable extension.",
                default_value=None,
                null_allowed=True,
                read_only=False,
            )
        )
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_internal_value(
            staged_read_only_extension, "protected_value", in_transaction=True
        )

        for blocked_operation in (
            lambda: state.set_string_value(
                "custom",
                "protected",
                "overwritten",
                in_transaction=False,
            ),
            lambda: state.set_value(
                forged_writable_extension,
                "overwritten",
                in_transaction=False,
            ),
            lambda: state.set_default_value(
                forged_writable_extension,
                in_transaction=False,
            ),
            lambda: state.reset_value(
                forged_writable_extension,
                in_transaction=False,
            ),
            lambda: state.reset_string_value(
                "custom",
                "protected",
                in_transaction=False,
            ),
        ):
            with pytest.raises(
                ProgrammingError,
                match=r'Connection property "custom\.protected" is read-only',
            ):
                blocked_operation()
        assert state.get_value(staged_read_only_extension) == "protected_value"
        assert state.has_transactional_changes() is True

        state.set_internal_value(
            staged_read_only_extension, "updated_internally", in_transaction=False
        )
        assert state.get_value(staged_read_only_extension) == "updated_internally"

    def test_direct_writes_cannot_bypass_local_validated_extension(self) -> None:
        local_validated_extension = ConnectionProperty(
            name="restricted",
            extension="custom",
            description="Validated local extension.",
            default_value="allowed",
            valid_values=("allowed", "also_allowed"),
            converter=_convert_string,
        )
        forged_unbounded_extension = ConnectionProperty(
            name="restricted",
            extension="custom",
            description="Forged unbounded extension.",
            default_value="allowed",
        )
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_local_value(
            local_validated_extension, "also_allowed", in_transaction=True
        )

        with pytest.raises(
            ProgrammingError,
            match=r"Invalid value 'forbidden' for connection property \"custom\.restricted\"",
        ):
            state.set_string_value(
                "custom",
                "restricted",
                "forbidden",
                in_transaction=False,
            )
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid value 'forbidden' for connection property \"custom\.restricted\"",
        ):
            state.set_value(
                forged_unbounded_extension,
                "forbidden",
                in_transaction=False,
            )
        assert state.get_value(local_validated_extension) == "also_allowed"

    @pytest.mark.parametrize(
        ("extension_kwargs", "expected_pattern"),
        [
            (
                {"name": "token", "sensitive": True},
                r'Cannot modify sensitive connection property "custom\.token"',
            ),
            (
                {"name": "readonly_ext", "read_only": True},
                r'Connection property "custom\.readonly_ext" is read-only',
            ),
            (
                {"name": "startup_ext", "context": PropertyContext.STARTUP},
                r"has context STARTUP and cannot be modified after initialization",
            ),
            (
                {"name": "missing_writable"},
                r'Unrecognized configuration property "custom\.missing_writable"',
            ),
        ],
    )
    def test_reset_on_unregistered_extension_enforces_mutability_before_unknown_error(
        self, extension_kwargs: dict[str, Any], expected_pattern: str
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        extension_property = ConnectionProperty(
            extension="custom",
            description="Unregistered extension.",
            default_value="init",
            **extension_kwargs,
        )
        for reset_operation in (
            lambda: state.reset_value(extension_property, in_transaction=False),
            lambda: state.reset_local_value(extension_property, in_transaction=True),
            lambda: state.reset_statement_scoped_value(extension_property),
        ):
            with pytest.raises(ProgrammingError, match=expected_pattern):
                reset_operation()

    def test_statement_scope_over_removed_extension_uses_supplied_typed_definition(
        self,
    ) -> None:
        typed_extension = ConnectionProperty(
            name="mode",
            extension="custom",
            description="Constrained extension.",
            default_value="fast",
            value_type=str,
            valid_values=("fast", "safe"),
        )
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        state.set_string_value(
            "custom",
            "mode",
            "legacy_unconstrained",
            in_transaction=False,
        )
        state.reset_string_value(
            "custom",
            "mode",
            in_transaction=True,
        )
        with pytest.raises(
            ProgrammingError,
            match=r"Invalid value 'bad' for connection property \"custom\.mode\"",
        ):
            with state.statement_scope(overrides={typed_extension: "bad"}):
                pytest.fail("Should reject invalid override against typed_extension")

        with state.statement_scope(overrides={typed_extension: "safe"}):
            assert state.get_value(typed_extension) == "safe"
            assert state.get_property_value(typed_extension).property is typed_extension
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "custom\.mode"',
        ):
            state.get_value(typed_extension)


class TestInternalProperties:
    @staticmethod
    def _assert_invisible_to_string_apis(
        target_state: ConnectionState,
        property_name: str,
        lookup_names: tuple[str, ...],
    ) -> None:
        expected_pattern = f'Unrecognized configuration property "{property_name}"'
        for lookup_name in lookup_names:
            for operation in (
                lambda name=lookup_name: target_state.find_property(None, name),
                lambda name=lookup_name: target_state.get_property_value_by_name(
                    None, name
                ),
                lambda name=lookup_name: target_state.set_string_value(
                    None,
                    name,
                    "hacked",
                    in_transaction=False,
                ),
                lambda name=lookup_name: target_state.set_local_string_value(
                    None, name, "hacked", in_transaction=True
                ),
                lambda name=lookup_name: target_state.set_statement_scoped_string_value(
                    None, name, "hacked"
                ),
                lambda name=lookup_name: target_state.reset_string_value(
                    None,
                    name,
                    in_transaction=False,
                ),
            ):
                with pytest.raises(ProgrammingError, match=expected_pattern):
                    operation()

    def test_registered_internal_property_hidden_from_string_apis(self) -> None:
        internal_property: ConnectionProperty[Optional[str]] = (
            ConnectionProperty.create_internal("_active_transaction_tag", None)
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={internal_property.key: internal_property},
            aliases={"hidden_alias": "_active_transaction_tag"},
        )
        self._assert_invisible_to_string_apis(
            state,
            "_active_transaction_tag",
            ("_active_transaction_tag", "hidden_alias"),
        )

        # Extension property with the same name stays completely separate.
        state.set_string_value(
            "spanner",
            "_active_transaction_tag",
            "ext_val",
            in_transaction=False,
        )
        assert (
            state.get_property_value_by_name("spanner", "_active_transaction_tag").value
            == "ext_val"
        )
        assert state.get_value(internal_property) is None

    def test_transient_unregistered_internal_properties_hidden_from_string_apis(
        self,
    ) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)

        tx_internal = ConnectionProperty.create_internal("_transient_tx_internal", None)
        state.set_value(
            tx_internal,
            "staged_internal",
            in_transaction=True,
        )
        assert state.get_value(tx_internal) == "staged_internal"
        self._assert_invisible_to_string_apis(
            state, "_transient_tx_internal", ("_transient_tx_internal",)
        )
        state.rollback()
        assert state.try_get_value(tx_internal) is None

        local_internal = ConnectionProperty.create_internal(
            "_transient_local_internal", None
        )
        state.set_local_value(local_internal, "local_internal", in_transaction=True)
        assert state.get_value(local_internal) == "local_internal"
        self._assert_invisible_to_string_apis(
            state, "_transient_local_internal", ("_transient_local_internal",)
        )
        state.commit()
        assert state.try_get_value(local_internal) is None

        stmt_internal = ConnectionProperty.create_internal(
            "_transient_statement_internal", None
        )
        with state.statement_scope(overrides={stmt_internal: "statement_internal"}):
            assert state.get_value(stmt_internal) == "statement_internal"
            self._assert_invisible_to_string_apis(
                state,
                "_transient_statement_internal",
                ("_transient_statement_internal",),
            )
        assert state.try_get_value(stmt_internal) is None

    def test_internal_property_supports_all_four_layers(self) -> None:
        internal_property: ConnectionProperty[Optional[str]] = (
            ConnectionProperty.create_internal("_active_transaction_tag", None)
        )
        state = _make_state(
            ConnectionStateType.TRANSACTIONAL,
            properties={internal_property.key: internal_property},
        )

        state.set_value(
            internal_property,
            "connection_tag",
            in_transaction=False,
        )
        assert state.get_value(internal_property) == "connection_tag"
        state.reset_value(internal_property, in_transaction=False)
        assert state.get_value(internal_property) is None

        state.set_value(
            internal_property,
            "staged_tag",
            in_transaction=True,
        )
        assert state.get_value(internal_property) == "staged_tag"
        state.rollback()
        assert state.get_value(internal_property) is None

        state.set_value(
            internal_property,
            "committed_tag",
            in_transaction=True,
        )
        state.commit()
        assert state.get_value(internal_property) == "committed_tag"
        state.reset_value(internal_property, in_transaction=False)
        assert state.get_value(internal_property) is None

        state.set_local_value(internal_property, "local_tag_1", in_transaction=True)
        assert state.get_value(internal_property) == "local_tag_1"
        state.commit()
        assert state.get_value(internal_property) is None

        state.set_statement_scoped_value(internal_property, "statement_tag_1")
        assert state.get_value(internal_property) == "statement_tag_1"
        state.reset_statement_scoped_value(internal_property)
        assert state.get_value(internal_property) is None
        state.set_statement_scoped_value(internal_property, "statement_tag_2")
        state.clear_statement_scoped_values()
        assert state.get_value(internal_property) is None
        with state.statement_scope(overrides={internal_property: "scoped_tag"}):
            assert state.get_value(internal_property) == "scoped_tag"
        assert state.get_value(internal_property) is None

    def test_unregistered_internal_property_lifecycle_and_initial_values(self) -> None:
        state = _make_state(ConnectionStateType.TRANSACTIONAL)
        unregistered_internal = ConnectionProperty.create_internal(
            "_unregistered_internal", "default_internal"
        )
        state.set_value(
            unregistered_internal,
            "custom_internal",
            in_transaction=False,
        )
        assert state.get_value(unregistered_internal) == "custom_internal"
        state.reset_value(unregistered_internal, in_transaction=False)
        assert state.get_value(unregistered_internal) == "default_internal"

        startup_internal = ConnectionProperty.create_internal(
            "_startup_internal", "fallback"
        )
        state_with_internal_initial = ConnectionState(
            initial_values={
                startup_internal.key: ConnectionPropertyValue.of(
                    startup_internal, "initial_internal"
                )
            }
        )
        assert state_with_internal_initial.get_value(startup_internal) == (
            "initial_internal"
        )
        with pytest.raises(
            ProgrammingError,
            match='Unrecognized configuration property "_startup_internal"',
        ):
            state_with_internal_initial.get_property_value_by_name(
                None, "_startup_internal"
            )
