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

"""Unit tests for the internal DB-API connection property registry."""

import datetime
from enum import Enum, IntEnum
from types import MappingProxyType
from typing import Any

import pytest
from proto.datetime_helpers import DatetimeWithNanoseconds

from google.cloud.spanner_admin_database_v1.types import DatabaseDialect
from google.cloud.spanner_dbapi._connection_state import (
    ConnectionProperty,
    ConnectionPropertyValue,
    ConnectionStateType,
    PropertyAlias,
    PropertyContext,
    connection_properties,
)
from google.cloud.spanner_dbapi._connection_state.connection_properties import (
    ACTIVE_TRANSACTION_TAG,
    AUTOCOMMIT,
    AUTOCOMMIT_DML_MODE,
    COMMIT_TIMESTAMP,
    CONNECTION_PROPERTIES,
    CONNECTION_STATE_TYPE,
    DATABASE_DIALECT,
    DEFAULT_PROPERTY_ALIASES,
    ISOLATION_LEVEL,
    READ_ONLY,
    READ_ONLY_STALENESS,
    READ_TIMESTAMP,
    RPC_PRIORITY,
    STATEMENT_TAG,
    STATEMENT_TIMEOUT,
    TRANSACTION_TAG,
    _build_property_registry,
    create_initial_connection_state,
    extract_initial_values,
)
from google.cloud.spanner_dbapi._connection_state.read_only_staleness import (
    ReadOnlyStaleness,
)
from google.cloud.spanner_dbapi._connection_state.value_converters import (
    _MAX_DURATION_SECONDS,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import AutocommitDmlMode
from google.cloud.spanner_v1.types.spanner import RequestOptions
from google.cloud.spanner_v1.types.transaction import TransactionOptions

_BOOLEAN_PROPERTY_KEYS = frozenset(
    (
        "autocommit",
        "read_only",
        "data_boost_enabled",
        "auto_partition_mode",
        "ignore_transaction_warnings",
    )
)


class _UnrelatedEnum(Enum):
    """Unrelated enum used to verify strict enum type checking."""

    VALUE = 1


class _UnrelatedIntEnum(IntEnum):
    """Unrelated IntEnum used to verify numeric zero normalization rejects enums."""

    ZERO = 0


class _UnrelatedStrEnum(str, Enum):
    """Unrelated string Enum used to verify properties reject string enum values."""

    TAG = "tag"
    TRUE = "true"
    TEN_S = "10s"


class TestRegistryIntegrity:
    def test_all_module_property_constants_are_registered(self) -> None:
        module_properties = {
            value
            for value in vars(connection_properties).values()
            if isinstance(value, ConnectionProperty)
        }
        assert module_properties == set(CONNECTION_PROPERTIES.values())
        assert len(module_properties) == len(CONNECTION_PROPERTIES)

    def test_registries_and_alias_maps_are_immutable(self) -> None:
        for mapping in (CONNECTION_PROPERTIES, DEFAULT_PROPERTY_ALIASES):
            assert isinstance(mapping, MappingProxyType)
            with pytest.raises(TypeError, match="does not support item assignment"):
                mapping["new_key"] = None  # type: ignore[index]

    def test_build_property_registry_rejects_duplicate_keys(self) -> None:
        first_property = ConnectionProperty(
            name="sample_flag",
            description="First definition.",
            default_value=False,
            value_type=bool,
        )
        duplicate_property = ConnectionProperty(
            name="SAMPLE_FLAG",
            description="Duplicate definition.",
            default_value=True,
            value_type=bool,
        )
        with pytest.raises(
            ValueError,
            match=r'Duplicate connection property registration "sample_flag"\.',
        ):
            _build_property_registry((first_property, duplicate_property))

    def test_registered_property_invariants(self) -> None:
        for key, registered_property in CONNECTION_PROPERTIES.items():
            assert key == registered_property.key
            assert key == key.lower()
            assert registered_property.description.strip()
            if registered_property.has_default_value:
                assert registered_property.is_valid_value(
                    registered_property.default_value
                )
            if registered_property.null_allowed:
                assert registered_property.default_value is None
                assert registered_property.has_default_value is False

    def test_aliases_target_registered_non_internal_properties_without_collisions(
        self,
    ) -> None:
        for alias_name, property_alias in DEFAULT_PROPERTY_ALIASES.items():
            assert alias_name == property_alias.name
            assert alias_name not in CONNECTION_PROPERTIES
            assert not property_alias.read_only
            target_property = CONNECTION_PROPERTIES[property_alias.target]
            assert not target_property.internal

        assert DEFAULT_PROPERTY_ALIASES == {
            "readonly": PropertyAlias(name="readonly", target="read_only"),
            "staleness": PropertyAlias(name="staleness", target="read_only_staleness"),
            "timeout": PropertyAlias(name="timeout", target="statement_timeout"),
            "request_priority": PropertyAlias(
                name="request_priority", target="rpc_priority"
            ),
            "request_tag": PropertyAlias(name="request_tag", target="statement_tag"),
        }


class TestPropertyDefinitions:
    def test_default_values(self) -> None:
        assert {
            key: registered_property.default_value
            for key, registered_property in CONNECTION_PROPERTIES.items()
        } == {
            "autocommit": False,
            "read_only": False,
            "read_only_staleness": ReadOnlyStaleness.strong(),
            "data_boost_enabled": False,
            "auto_partition_mode": False,
            "autocommit_dml_mode": AutocommitDmlMode.TRANSACTIONAL,
            "isolation_level": (
                TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED
            ),
            "transaction_tag": None,
            "ignore_transaction_warnings": False,
            "statement_timeout": 0.0,
            "rpc_priority": None,
            "statement_tag": None,
            "commit_timestamp": None,
            "read_timestamp": None,
            "_active_transaction_tag": None,
            "database_dialect": DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
            "connection_state_type": ConnectionStateType.DEFAULT,
        }

    def test_property_classifications(self) -> None:
        startup_keys = {
            key
            for key, registered_property in CONNECTION_PROPERTIES.items()
            if registered_property.context is PropertyContext.STARTUP
        }
        user_keys = {
            key
            for key, registered_property in CONNECTION_PROPERTIES.items()
            if registered_property.context is PropertyContext.USER
        }
        read_only_keys = {
            key
            for key, registered_property in CONNECTION_PROPERTIES.items()
            if registered_property.read_only
        }
        internal_keys = {
            key
            for key, registered_property in CONNECTION_PROPERTIES.items()
            if registered_property.internal
        }
        nullable_keys = {
            key
            for key, registered_property in CONNECTION_PROPERTIES.items()
            if registered_property.null_allowed
        }
        unset_default_keys = {
            key
            for key, registered_property in CONNECTION_PROPERTIES.items()
            if not registered_property.has_default_value
        }

        assert startup_keys == {"database_dialect", "connection_state_type"}
        assert user_keys == set(CONNECTION_PROPERTIES) - startup_keys
        assert read_only_keys == {
            "commit_timestamp",
            "read_timestamp",
            "database_dialect",
        }
        assert internal_keys == {"_active_transaction_tag"}
        assert not any(
            registered_property.sensitive
            for registered_property in CONNECTION_PROPERTIES.values()
        )
        assert nullable_keys == {
            "transaction_tag",
            "rpc_priority",
            "statement_tag",
            "commit_timestamp",
            "read_timestamp",
            "_active_transaction_tag",
        }
        assert unset_default_keys == nullable_keys | {"database_dialect"}

    def test_boolean_properties_validate_strictly(self) -> None:
        for key in _BOOLEAN_PROPERTY_KEYS:
            boolean_property = CONNECTION_PROPERTIES[key]
            assert boolean_property.valid_values == (True, False)
            assert boolean_property.is_valid_value(True)
            assert boolean_property.is_valid_value(False)
            for invalid_value in (None, 0, 1, "true", "false"):
                assert not boolean_property.is_valid_value(invalid_value)

    def test_enum_properties_validate_strictly(self) -> None:
        enum_cases: list[tuple[ConnectionProperty[Any], tuple[Any, ...], bool]] = [
            (AUTOCOMMIT_DML_MODE, tuple(AutocommitDmlMode), False),
            (ISOLATION_LEVEL, tuple(TransactionOptions.IsolationLevel), False),
            (RPC_PRIORITY, tuple(RequestOptions.Priority), True),
            (DATABASE_DIALECT, tuple(DatabaseDialect), False),
            (CONNECTION_STATE_TYPE, tuple(ConnectionStateType), False),
        ]
        for enum_property, valid_members, allows_none in enum_cases:
            assert enum_property.valid_values == valid_members
            for member in valid_members:
                assert enum_property.is_valid_value(member)
            assert enum_property.is_valid_value(None) is allows_none
            for invalid_value in (
                0,
                1,
                True,
                False,
                "SERIALIZABLE",
                _UnrelatedEnum.VALUE,
            ):
                assert not enum_property.is_valid_value(invalid_value)

    def test_read_only_staleness_validation(self) -> None:
        exact_staleness = ReadOnlyStaleness.of_exact_staleness(
            datetime.timedelta(seconds=5)
        )
        assert READ_ONLY_STALENESS.is_valid_value(ReadOnlyStaleness.strong())
        assert READ_ONLY_STALENESS.is_valid_value(exact_staleness)
        for invalid_value in (
            None,
            {"exact_staleness": datetime.timedelta(seconds=5)},
            "STRONG",
            5,
        ):
            assert not READ_ONLY_STALENESS.is_valid_value(invalid_value)

    def test_string_properties_validate_strictly(self) -> None:
        for string_property in (
            TRANSACTION_TAG,
            STATEMENT_TAG,
            ACTIVE_TRANSACTION_TAG,
        ):
            assert string_property.is_valid_value(None)
            assert string_property.is_valid_value("")
            assert string_property.is_valid_value("tag-value")
            for invalid_value in (123, b"tag", True, _UnrelatedStrEnum.TAG):
                assert not string_property.is_valid_value(invalid_value)

    def test_statement_timeout_validation(self) -> None:
        for valid_value in (
            0,
            0.0,
            -0.0,
            1,
            30.0,
            0.001,
            _MAX_DURATION_SECONDS,
            float(_MAX_DURATION_SECONDS),
        ):
            assert STATEMENT_TIMEOUT.is_valid_value(valid_value)
        for invalid_value in (
            None,
            -1,
            -0.5,
            -1e-9,
            _MAX_DURATION_SECONDS + 1,
            float(_MAX_DURATION_SECONDS) + 1.0,
            float(_MAX_DURATION_SECONDS) * 2.0,
            10**400,
            1e308,
            float("nan"),
            float("inf"),
            float("-inf"),
            True,
            False,
            _UnrelatedIntEnum.ZERO,
            "10s",
        ):
            assert not STATEMENT_TIMEOUT.is_valid_value(invalid_value)

    def test_timestamp_properties_accept_datetime_and_subclasses_only(self) -> None:
        utc_datetime = datetime.datetime(
            2026, 4, 1, 12, 0, 0, tzinfo=datetime.timezone.utc
        )
        nano_datetime = DatetimeWithNanoseconds(
            2026,
            4,
            1,
            12,
            0,
            0,
            nanosecond=123_456_789,
            tzinfo=datetime.timezone.utc,
        )
        for timestamp_property in (COMMIT_TIMESTAMP, READ_TIMESTAMP):
            assert timestamp_property.is_valid_value(None)
            assert timestamp_property.is_valid_value(utc_datetime)
            assert timestamp_property.is_valid_value(nano_datetime)
            for invalid_value in (
                datetime.date(2026, 4, 1),
                0,
                "2026-04-01T12:00:00Z",
            ):
                assert not timestamp_property.is_valid_value(invalid_value)


class TestRegistryConverters:
    def test_boolean_properties_convert_strictly(self) -> None:
        for key in _BOOLEAN_PROPERTY_KEYS:
            boolean_property = CONNECTION_PROPERTIES[key]
            assert boolean_property.convert("true") is True
            assert boolean_property.convert("FALSE") is False
            with pytest.raises(ProgrammingError, match="Invalid boolean value"):
                boolean_property.convert("yes")

    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("DEFAULT", ConnectionStateType.DEFAULT),
            ("default", ConnectionStateType.DEFAULT),
            ("TRANSACTIONAL", ConnectionStateType.TRANSACTIONAL),
            ("  transactional \t", ConnectionStateType.TRANSACTIONAL),
            ("NON_TRANSACTIONAL", ConnectionStateType.NON_TRANSACTIONAL),
            ("nonTransactional", ConnectionStateType.NON_TRANSACTIONAL),
        ],
    )
    def test_connection_state_type_string_conversion_valid(
        self, raw_value: str, expected: ConnectionStateType
    ) -> None:
        assert CONNECTION_STATE_TYPE.convert(raw_value) is expected

    @pytest.mark.parametrize("raw_value", ["UNKNOWN", "non transactional"])
    def test_connection_state_type_string_conversion_invalid(
        self, raw_value: str
    ) -> None:
        with pytest.raises(
            ProgrammingError, match="Invalid connection state type value"
        ):
            CONNECTION_STATE_TYPE.convert(raw_value)

    def test_connection_state_type_string_conversion_non_string(self) -> None:
        with pytest.raises(
            TypeError,
            match=r'String value expected for connection property "connection_state_type"\.',
        ):
            CONNECTION_STATE_TYPE.convert(123)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("0", 0.0),
            ("30", 0.03),
            ("1500", 1.5),
            ("0s", 0.0),
            ("1500ms", 1.5),
            ("10s", 10.0),
        ],
    )
    def test_statement_timeout_string_conversion_valid(
        self, raw_value: str, expected: float
    ) -> None:
        assert STATEMENT_TIMEOUT.convert(raw_value) == expected

    def test_statement_timeout_string_conversion_invalid(self) -> None:
        with pytest.raises(ProgrammingError, match="Invalid duration value"):
            STATEMENT_TIMEOUT.convert("-5s")
        with pytest.raises(
            TypeError,
            match=r'String value expected for connection property "statement_timeout"\.',
        ):
            STATEMENT_TIMEOUT.convert(10)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [
            ("0s", 0.0),
            ("0ms", 0.0),
            ("1500ms", 1.5),
            ("10s", 10.0),
        ],
    )
    def test_statement_timeout_initial_value_conversion_valid(
        self, raw_value: str, expected: float
    ) -> None:
        assert STATEMENT_TIMEOUT.convert_initial_value(raw_value) == expected

    @pytest.mark.parametrize("raw_value", ["0", "30", "1500"])
    def test_statement_timeout_initial_value_conversion_rejects_unitless_strings(
        self, raw_value: str
    ) -> None:
        with pytest.raises(
            ProgrammingError,
            match=(
                r"Invalid duration value: .*"
                r"Expected a non-negative duration with unit s, ms, us, or ns\."
            ),
        ):
            STATEMENT_TIMEOUT.convert_initial_value(raw_value)


class TestExtractInitialValues:
    def test_none_and_empty_return_empty_dict(self) -> None:
        assert extract_initial_values(None) == {}
        assert extract_initial_values({}) == {}

    def test_extracts_typed_user_and_startup_values_without_mutating_caller_mapping(
        self,
    ) -> None:
        staleness = ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(seconds=5))
        caller_mapping = MappingProxyType(
            {
                "autocommit": True,
                "read_only": True,
                "read_only_staleness": staleness,
                "data_boost_enabled": True,
                "auto_partition_mode": True,
                "autocommit_dml_mode": AutocommitDmlMode.PARTITIONED_NON_ATOMIC,
                "isolation_level": TransactionOptions.IsolationLevel.REPEATABLE_READ,
                "transaction_tag": "txn-tag",
                "ignore_transaction_warnings": True,
                "statement_timeout": 12.5,
                "rpc_priority": RequestOptions.Priority.PRIORITY_HIGH,
                "statement_tag": "stmt-tag",
                "connection_state_type": ConnectionStateType.TRANSACTIONAL,
            }
        )
        extracted = extract_initial_values(caller_mapping)

        assert extracted["autocommit"].value is True
        assert extracted["autocommit"].has_value is True
        assert extracted["read_only"].value is True
        assert extracted["read_only_staleness"].value == staleness
        assert extracted["data_boost_enabled"].value is True
        assert extracted["auto_partition_mode"].value is True
        assert (
            extracted["autocommit_dml_mode"].value
            is AutocommitDmlMode.PARTITIONED_NON_ATOMIC
        )
        assert (
            extracted["isolation_level"].value
            is TransactionOptions.IsolationLevel.REPEATABLE_READ
        )
        assert extracted["transaction_tag"].value == "txn-tag"
        assert extracted["ignore_transaction_warnings"].value is True
        assert extracted["statement_timeout"].value == 12.5
        assert extracted["rpc_priority"].value is RequestOptions.Priority.PRIORITY_HIGH
        assert extracted["statement_tag"].value == "stmt-tag"
        assert (
            extracted["connection_state_type"].value
            is ConnectionStateType.TRANSACTIONAL
        )

    def test_extracts_string_values_whitespace_keys_and_aliases(self) -> None:
        extracted = extract_initial_values(
            {
                "  AutoCommit  ": "TRUE",
                "READONLY": "true",
                "STALENESS": "EXACT_STALENESS 5s",
                "Timeout": "2500ms",
                "Request_Priority": "HIGH",
                "Request_Tag": "my-req-tag",
                "isolation_level": "REPEATABLE READ",
                "autocommit_dml_mode": "PartitionedNonAtomic",
                "connection_state_type": "nonTransactional",
            }
        )

        assert extracted["autocommit"].value is True
        assert extracted["read_only"].value is True
        assert extracted["read_only_staleness"].value == (
            ReadOnlyStaleness.of_exact_staleness(datetime.timedelta(seconds=5))
        )
        assert extracted["statement_timeout"].value == 2.5
        assert extracted["rpc_priority"].value is RequestOptions.Priority.PRIORITY_HIGH
        assert extracted["statement_tag"].value == "my-req-tag"
        assert (
            extracted["isolation_level"].value
            is TransactionOptions.IsolationLevel.REPEATABLE_READ
        )
        assert (
            extracted["autocommit_dml_mode"].value
            is AutocommitDmlMode.PARTITIONED_NON_ATOMIC
        )
        assert (
            extracted["connection_state_type"].value
            is ConnectionStateType.NON_TRANSACTIONAL
        )

    def test_string_null_and_default_are_treated_as_literals_not_sql_keywords(
        self,
    ) -> None:
        extracted = extract_initial_values(
            {
                "transaction_tag": "default",
                "statement_tag": "null",
            }
        )
        assert extracted["transaction_tag"].value == "default"
        assert extracted["transaction_tag"].has_value is True
        assert extracted["statement_tag"].value == "null"
        assert extracted["statement_tag"].has_value is True

    @pytest.mark.parametrize("disabled_timeout", [0, 0.0, "0s", "0ms"])
    def test_zero_timeouts_extract_with_zero_value(self, disabled_timeout: Any) -> None:
        extracted = extract_initial_values({"timeout": disabled_timeout})
        entry = extracted["statement_timeout"]
        assert entry.value == 0.0
        assert entry.has_value is True
        assert entry.reset_value == 0.0
        assert entry.has_reset_value is True

    @pytest.mark.parametrize("key", ["timeout", "statement_timeout"])
    @pytest.mark.parametrize("unitless_timeout", ["0", "30", "1500"])
    def test_rejects_unitless_timeout_strings(
        self, key: str, unitless_timeout: str
    ) -> None:
        with pytest.raises(
            ProgrammingError,
            match=(
                r"Invalid duration value: .*"
                r"Expected a non-negative duration with unit s, ms, us, or ns\."
            ),
        ):
            extract_initial_values({key: unitless_timeout})

    @pytest.mark.parametrize("key", ["timeout", "statement_timeout"])
    def test_accepts_numeric_seconds_and_unit_suffixed_timeout_strings(
        self, key: str
    ) -> None:
        assert extract_initial_values({key: 30})["statement_timeout"].value == 30
        assert extract_initial_values({key: 30.5})["statement_timeout"].value == 30.5
        assert extract_initial_values({key: "30s"})["statement_timeout"].value == 30.0
        assert extract_initial_values({key: "30ms"})["statement_timeout"].value == 0.03

    def test_none_for_nullable_properties_creates_explicit_none_entry(self) -> None:
        extracted = extract_initial_values(
            {
                "transaction_tag": None,
                "rpc_priority": None,
                "statement_tag": None,
            }
        )
        for key in ("transaction_tag", "rpc_priority", "statement_tag"):
            assert extracted[key].value is None
            assert extracted[key].has_value is True
            assert extracted[key].reset_value is None
            assert extracted[key].has_reset_value is True

    @pytest.mark.parametrize(
        ("property_name", "invalid_value", "match_pattern"),
        [
            (
                "autocommit",
                None,
                r'Invalid value None for connection property "autocommit"\.',
            ),
            (
                "autocommit",
                1,
                r'Invalid value 1 for connection property "autocommit"\.',
            ),
            ("autocommit", "yes", "Invalid boolean value"),
            (
                "autocommit",
                _UnrelatedStrEnum.TRUE,
                r'Invalid value .* for connection property "autocommit"\.',
            ),
            (
                "statement_timeout",
                None,
                r'Invalid value None for connection property "statement_timeout"\.',
            ),
            (
                "statement_timeout",
                -1.0,
                r'Invalid value -1\.0 for connection property "statement_timeout"\.',
            ),
            (
                "statement_timeout",
                float("nan"),
                r'Invalid value nan for connection property "statement_timeout"\.',
            ),
            (
                "statement_timeout",
                float("inf"),
                r'Invalid value inf for connection property "statement_timeout"\.',
            ),
            (
                "statement_timeout",
                _UnrelatedStrEnum.TEN_S,
                r'Invalid value .* for connection property "statement_timeout"\.',
            ),
            (
                "transaction_tag",
                _UnrelatedStrEnum.TAG,
                r'Invalid value .* for connection property "transaction_tag"\.',
            ),
            (
                "statement_timeout",
                False,
                r'Invalid value False for connection property "statement_timeout"\.',
            ),
            (
                "statement_timeout",
                _UnrelatedIntEnum.ZERO,
                r'Invalid value .* for connection property "statement_timeout"\.',
            ),
            (
                "statement_timeout",
                10**400,
                r'Invalid value .* for connection property "statement_timeout"\.',
            ),
            ("statement_timeout", "-5s", "Invalid duration value"),
            (
                "isolation_level",
                1,
                r'Invalid value 1 for connection property "isolation_level"\.',
            ),
            ("rpc_priority", "INVALID", "Invalid RPC priority value"),
            ("connection_state_type", "BOGUS", "Invalid connection state type value"),
        ],
    )
    def test_invalid_typed_and_string_values_raise_programming_error(
        self, property_name: str, invalid_value: Any, match_pattern: str
    ) -> None:
        with pytest.raises(ProgrammingError, match=match_pattern):
            extract_initial_values({property_name: invalid_value})

    def test_rejects_duplicate_resolved_keys(self) -> None:
        with pytest.raises(
            ValueError,
            match=r'Duplicate initial value for connection property "autocommit"\.',
        ):
            extract_initial_values({"AutoCommit": True, "autocommit": False})

        with pytest.raises(
            ValueError,
            match=r'Duplicate initial value for connection property "statement_timeout"\.',
        ):
            extract_initial_values({"timeout": 0, "statement_timeout": 10.0})

        with pytest.raises(
            ValueError,
            match=r'Duplicate initial value for connection property "statement_timeout"\.',
        ):
            extract_initial_values({"statement_timeout": 10.0, "timeout": 20.0})

        with pytest.raises(
            ValueError,
            match=r'Duplicate initial value for connection property "read_only"\.',
        ):
            extract_initial_values({"readonly": True, "read_only": False})

    @pytest.mark.parametrize("ignore_unknown", [False, True])
    @pytest.mark.parametrize(
        ("property_name", "value"),
        [
            ("database_dialect", DatabaseDialect.GOOGLE_STANDARD_SQL),
            (
                "commit_timestamp",
                datetime.datetime(2026, 4, 1, tzinfo=datetime.timezone.utc),
            ),
            (
                "read_timestamp",
                datetime.datetime(2026, 4, 1, tzinfo=datetime.timezone.utc),
            ),
            ("commit_timestamp", "2026-04-01T00:00:00Z"),
        ],
    )
    def test_rejects_read_only_properties_even_when_ignoring_unknown(
        self, property_name: str, value: Any, ignore_unknown: bool
    ) -> None:
        with pytest.raises(
            ProgrammingError,
            match=rf'Connection property "{property_name}" is read-only and cannot be modified\.',
        ):
            extract_initial_values(
                {property_name: value}, ignore_unknown=ignore_unknown
            )

    def test_internal_properties_are_hidden_as_unknown(self) -> None:
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "_active_transaction_tag"\.',
        ):
            extract_initial_values({"_active_transaction_tag": "tag"})

        assert (
            extract_initial_values(
                {"_active_transaction_tag": "tag"}, ignore_unknown=True
            )
            == {}
        )

    def test_unknown_property_behavior(self) -> None:
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "nonexistent_option"\.',
        ):
            extract_initial_values({"nonexistent_option": True})

        extracted = extract_initial_values(
            {"nonexistent_option": True, "autocommit": True}, ignore_unknown=True
        )
        assert list(extracted.keys()) == ["autocommit"]
        assert extracted["autocommit"].value is True

        # ignore_unknown=True still validates known values and duplicate keys.
        with pytest.raises(ProgrammingError, match="Invalid boolean value"):
            extract_initial_values(
                {"nonexistent_option": True, "autocommit": "invalid"},
                ignore_unknown=True,
            )
        with pytest.raises(
            ValueError,
            match=r'Duplicate initial value for connection property "autocommit"\.',
        ):
            extract_initial_values(
                {"nonexistent_option": True, "autocommit": True, "AUTOCOMMIT": False},
                ignore_unknown=True,
            )

    @pytest.mark.parametrize("ignore_unknown", [False, True])
    def test_malformed_and_non_string_keys_raise_regardless_of_ignore_unknown(
        self, ignore_unknown: bool
    ) -> None:
        with pytest.raises(TypeError, match="Initial value keys must be strings"):
            extract_initial_values(
                {123: True},
                ignore_unknown=ignore_unknown,  # type: ignore[dict-item]
            )

        for malformed_key, expected_pattern in (
            ("", "property name must be a non-empty string"),
            ("   ", "property name must be a non-empty string"),
            ("ext.prop", r"property name 'ext\.prop' cannot contain '\.'"),
        ):
            with pytest.raises(ProgrammingError, match=expected_pattern):
                extract_initial_values(
                    {malformed_key: "value"}, ignore_unknown=ignore_unknown
                )

    def test_argument_validation_errors(self) -> None:
        with pytest.raises(TypeError, match="ignore_unknown must be a bool"):
            extract_initial_values(None, ignore_unknown=1)  # type: ignore[arg-type]

        with pytest.raises(TypeError, match="values must be a mapping or None"):
            extract_initial_values([("autocommit", True)])  # type: ignore[arg-type]

        with pytest.raises(TypeError, match="values must be a mapping or None"):
            extract_initial_values([])  # type: ignore[arg-type]


class TestCreateInitialConnectionState:
    def test_default_unspecified_dialect_state(self) -> None:
        state = create_initial_connection_state()

        assert state.state_type is ConnectionStateType.NON_TRANSACTIONAL
        dialect_entry = state.get_property_value(DATABASE_DIALECT)
        assert dialect_entry.value is DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED
        assert dialect_entry.has_value is False
        assert state.get_value(AUTOCOMMIT) is False
        assert state.get_value(READ_ONLY_STALENESS) == ReadOnlyStaleness.strong()
        assert state.find_property(None, "timeout") == STATEMENT_TIMEOUT

    def test_googlesql_dialect_defaults_to_non_transactional(self) -> None:
        state = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL
        )

        assert state.state_type is ConnectionStateType.NON_TRANSACTIONAL
        dialect_entry = state.get_property_value(DATABASE_DIALECT)
        assert dialect_entry.value is DatabaseDialect.GOOGLE_STANDARD_SQL
        assert dialect_entry.has_value is True

        state.set_string_value(None, "autocommit", "true", in_transaction=True)
        state.rollback()
        assert state.get_value(AUTOCOMMIT) is True

    def test_postgresql_dialect_defaults_to_transactional(self) -> None:
        state = create_initial_connection_state(dialect=DatabaseDialect.POSTGRESQL)

        assert state.state_type is ConnectionStateType.TRANSACTIONAL
        dialect_entry = state.get_property_value(DATABASE_DIALECT)
        assert dialect_entry.value is DatabaseDialect.POSTGRESQL
        assert dialect_entry.has_value is True

        state.set_string_value(None, "autocommit", "true", in_transaction=True)
        assert state.get_value(AUTOCOMMIT) is True
        state.rollback()
        assert state.get_value(AUTOCOMMIT) is False

    def test_default_type_and_connection_state_type_precedence(self) -> None:
        postgresql_non_transactional = create_initial_connection_state(
            dialect=DatabaseDialect.POSTGRESQL,
            default_type=ConnectionStateType.NON_TRANSACTIONAL,
        )
        assert (
            postgresql_non_transactional.state_type
            is ConnectionStateType.NON_TRANSACTIONAL
        )

        googlesql_transactional = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
            default_type=ConnectionStateType.TRANSACTIONAL,
        )
        assert googlesql_transactional.state_type is ConnectionStateType.TRANSACTIONAL

        override_values = extract_initial_values(
            {"connection_state_type": ConnectionStateType.TRANSACTIONAL}
        )
        overridden = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
            default_type=ConnectionStateType.NON_TRANSACTIONAL,
            initial_values=override_values,
        )
        assert overridden.state_type is ConnectionStateType.TRANSACTIONAL

        postgresql_non_transactional_override = create_initial_connection_state(
            dialect=DatabaseDialect.POSTGRESQL,
            initial_values=extract_initial_values(
                {"connection_state_type": ConnectionStateType.NON_TRANSACTIONAL}
            ),
        )
        assert (
            postgresql_non_transactional_override.state_type
            is ConnectionStateType.NON_TRANSACTIONAL
        )
        postgresql_non_transactional_override.set_string_value(
            None, "autocommit", "true", in_transaction=True
        )
        postgresql_non_transactional_override.rollback()
        assert postgresql_non_transactional_override.get_value(AUTOCOMMIT) is True

        default_values = extract_initial_values(
            {"connection_state_type": ConnectionStateType.DEFAULT}
        )
        fallback = create_initial_connection_state(
            dialect=DatabaseDialect.POSTGRESQL,
            initial_values=default_values,
        )
        assert fallback.state_type is ConnectionStateType.TRANSACTIONAL

        googlesql_explicit_default_fallback = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
            default_type=ConnectionStateType.TRANSACTIONAL,
            initial_values=default_values,
        )
        assert (
            googlesql_explicit_default_fallback.state_type
            is ConnectionStateType.TRANSACTIONAL
        )

    def test_rejects_database_dialect_in_initial_values_and_preserves_caller_mapping(
        self,
    ) -> None:
        caller_values = {
            DATABASE_DIALECT.key: ConnectionPropertyValue.of(
                DATABASE_DIALECT, DatabaseDialect.POSTGRESQL
            )
        }
        snapshot_before = dict(caller_values)

        with pytest.raises(
            ValueError,
            match=r'Pass dialect=\.\.\. instead of including "database_dialect" in initial_values\.',
        ):
            create_initial_connection_state(
                dialect=DatabaseDialect.POSTGRESQL,
                initial_values=caller_values,
            )
        assert caller_values == snapshot_before

        # Also rejected when dialect is omitted or key has whitespace/uppercase.
        with pytest.raises(
            ValueError,
            match=r'Pass dialect=\.\.\. instead of including "database_dialect" in initial_values\.',
        ):
            create_initial_connection_state(initial_values=caller_values)

        with pytest.raises(
            ValueError,
            match=r'Pass dialect=\.\.\. instead of including "database_dialect" in initial_values\.',
        ):
            create_initial_connection_state(
                initial_values={
                    "  DATABASE_DIALECT  ": ConnectionPropertyValue.of(
                        DATABASE_DIALECT, DatabaseDialect.POSTGRESQL
                    )
                }
            )

        # Caller initial_values dict is not mutated when concrete dialect is added.
        normal_values = extract_initial_values({"autocommit": True})
        normal_snapshot = dict(normal_values)
        state = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
            initial_values=normal_values,
        )
        assert state.get_value(DATABASE_DIALECT) is DatabaseDialect.GOOGLE_STANDARD_SQL
        assert normal_values == normal_snapshot

    def test_unknown_and_extension_initial_values(self) -> None:
        unknown_property = ConnectionProperty(
            name="unregistered_option",
            description="Unregistered property.",
            default_value="val",
            value_type=str,
        )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "unregistered_option"\.',
        ):
            create_initial_connection_state(
                initial_values={
                    unknown_property.key: ConnectionPropertyValue.of(
                        unknown_property, "val"
                    )
                }
            )

        extension_property = ConnectionProperty(
            name="flag",
            extension="custom_ext",
            description="Custom startup extension.",
            default_value="off",
            value_type=str,
        )
        state = create_initial_connection_state(
            initial_values={
                extension_property.key: ConnectionPropertyValue.of(
                    extension_property, "on"
                )
            }
        )
        assert state.get_value(extension_property) == "on"

    def test_validation_errors(self) -> None:
        for invalid_dialect in ("POSTGRESQL", 1, None):
            with pytest.raises(TypeError, match="dialect must be a DatabaseDialect"):
                create_initial_connection_state(dialect=invalid_dialect)  # type: ignore[arg-type]

        with pytest.raises(
            TypeError, match="default_type must be a ConnectionStateType or None"
        ):
            create_initial_connection_state(default_type="TRANSACTIONAL")  # type: ignore[arg-type]

        with pytest.raises(
            ValueError, match="default_type must be TRANSACTIONAL or NON_TRANSACTIONAL"
        ):
            create_initial_connection_state(default_type=ConnectionStateType.DEFAULT)

        with pytest.raises(TypeError, match="initial_values must be a mapping or None"):
            create_initial_connection_state(initial_values=[])  # type: ignore[arg-type]

    def test_startup_connection_state_type_is_immutable(self) -> None:
        state = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
            initial_values=extract_initial_values(
                {"connection_state_type": ConnectionStateType.TRANSACTIONAL}
            ),
        )

        assert state.state_type is ConnectionStateType.TRANSACTIONAL
        with pytest.raises(
            ProgrammingError,
            match=r'Connection property "connection_state_type" has context STARTUP',
        ):
            state.set_value(
                CONNECTION_STATE_TYPE,
                ConnectionStateType.NON_TRANSACTIONAL,
                in_transaction=False,
            )
        with pytest.raises(
            ProgrammingError,
            match=r'Connection property "connection_state_type" has context STARTUP',
        ):
            state.set_string_value(
                None, "connection_state_type", "NON_TRANSACTIONAL", in_transaction=False
            )
        with pytest.raises(
            ProgrammingError,
            match=r'Connection property "connection_state_type" has context STARTUP',
        ):
            state.reset_string_value(
                None, "connection_state_type", in_transaction=False
            )

    def test_aliases_work_end_to_end_and_reset_restores_startup_values(self) -> None:
        initial_staleness = ReadOnlyStaleness.of_exact_staleness(
            datetime.timedelta(seconds=5)
        )
        state = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
            initial_values=extract_initial_values(
                {
                    "autocommit": True,
                    "readonly": True,
                    "staleness": initial_staleness,
                    "timeout": 15.0,
                    "request_priority": RequestOptions.Priority.PRIORITY_MEDIUM,
                    "request_tag": "startup-tag",
                }
            ),
        )

        state.set_string_value(None, "readonly", "false", in_transaction=False)
        assert state.get_property_value_by_name(None, "readonly").value is False
        state.set_string_value(None, "staleness", "STRONG", in_transaction=False)
        assert (
            state.get_property_value_by_name(None, "staleness").value
            == ReadOnlyStaleness.strong()
        )
        state.set_string_value(None, "timeout", "5s", in_transaction=False)
        assert state.get_property_value_by_name(None, "timeout").value == 5.0
        state.set_string_value(None, "request_priority", "HIGH", in_transaction=False)
        assert (
            state.get_property_value_by_name(None, "request_priority").value
            is RequestOptions.Priority.PRIORITY_HIGH
        )
        state.set_string_value(
            None, "request_tag", "override-tag", in_transaction=False
        )
        assert state.get_property_value_by_name(None, "request_tag").value == (
            "override-tag"
        )

        state.reset_string_value(None, "timeout", in_transaction=False)
        assert state.get_value(STATEMENT_TIMEOUT) == 15.0

        state.reset()
        assert state.get_value(AUTOCOMMIT) is True
        assert state.get_value(READ_ONLY) is True
        assert state.get_value(READ_ONLY_STALENESS) == initial_staleness
        assert state.get_value(STATEMENT_TIMEOUT) == 15.0
        assert state.get_value(RPC_PRIORITY) is RequestOptions.Priority.PRIORITY_MEDIUM
        assert state.get_value(STATEMENT_TAG) == "startup-tag"
        assert state.get_value(DATABASE_DIALECT) is DatabaseDialect.GOOGLE_STANDARD_SQL

    def test_statement_timeout_zero_null_and_statement_scope(self) -> None:
        state = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL,
            initial_values=extract_initial_values({"timeout": 15.0}),
        )

        state.set_string_value(None, "statement_timeout", "1500", in_transaction=False)
        assert state.get_value(STATEMENT_TIMEOUT) == 1.5

        state.set_string_value(None, "statement_timeout", "0", in_transaction=False)
        assert state.get_value(STATEMENT_TIMEOUT) == 0.0

        state.set_string_value(None, "timeout", "0s", in_transaction=False)
        timeout_entry = state.get_property_value_by_name(None, "timeout")
        assert timeout_entry.value == 0.0
        assert timeout_entry.has_value is True

        state.set_string_value(None, "timeout", "NULL", in_transaction=False)
        timeout_after_null = state.get_property_value_by_name(None, "timeout")
        assert timeout_after_null.value == 0.0
        assert timeout_after_null.has_value is True

        state.set_value(STATEMENT_TIMEOUT, 0, in_transaction=False)
        assert state.get_value(STATEMENT_TIMEOUT) == 0

        state.reset_string_value(None, "timeout", in_transaction=False)
        assert state.get_value(STATEMENT_TIMEOUT) == 15.0
        with state.statement_scope(overrides={STATEMENT_TIMEOUT: 0}):
            assert state.get_value(STATEMENT_TIMEOUT) == 0
        assert state.get_value(STATEMENT_TIMEOUT) == 15.0

    def test_end_to_end_lifecycle_for_readonly_and_internal_properties(self) -> None:
        state = create_initial_connection_state(
            dialect=DatabaseDialect.GOOGLE_STANDARD_SQL
        )

        timestamp = datetime.datetime(
            2026, 4, 1, 10, 0, 0, tzinfo=datetime.timezone.utc
        )
        with pytest.raises(
            ProgrammingError,
            match=r'Connection property "commit_timestamp" is read-only',
        ):
            state.set_value(COMMIT_TIMESTAMP, timestamp, in_transaction=False)
        for readonly_name in ("commit_timestamp", "read_timestamp"):
            with pytest.raises(
                ProgrammingError,
                match=rf'Connection property "{readonly_name}" is read-only',
            ):
                state.set_string_value(
                    None, readonly_name, "NULL", in_transaction=False
                )
            with pytest.raises(
                ProgrammingError,
                match=rf'Connection property "{readonly_name}" is read-only',
            ):
                state.reset_string_value(None, readonly_name, in_transaction=False)

        state.set_internal_value(COMMIT_TIMESTAMP, timestamp, in_transaction=False)
        assert state.get_property_value(COMMIT_TIMESTAMP).has_value is True
        assert state.get_value(COMMIT_TIMESTAMP) == timestamp
        state.set_internal_default_value(COMMIT_TIMESTAMP, in_transaction=False)
        assert state.get_property_value(COMMIT_TIMESTAMP).has_value is False

        with pytest.raises(
            ProgrammingError,
            match=r'Connection property "database_dialect" has context STARTUP',
        ):
            state.set_internal_value(
                DATABASE_DIALECT, DatabaseDialect.POSTGRESQL, in_transaction=False
            )

        assert ACTIVE_TRANSACTION_TAG.key not in state.get_all_values()
        state.set_local_value(
            ACTIVE_TRANSACTION_TAG, "active-txn-tag", in_transaction=True
        )
        assert state.get_value(ACTIVE_TRANSACTION_TAG) == "active-txn-tag"
        assert ACTIVE_TRANSACTION_TAG.key not in state.get_all_values(
            include_uncommitted=True
        )
        with pytest.raises(
            ProgrammingError,
            match=r'Unrecognized configuration property "_active_transaction_tag"\.',
        ):
            state.get_property_value_by_name(None, ACTIVE_TRANSACTION_TAG.key)

        state.commit()
        assert state.get_value(ACTIVE_TRANSACTION_TAG) is None

        state.set_local_value(
            ACTIVE_TRANSACTION_TAG, "rolled-back-tag", in_transaction=True
        )
        state.rollback()
        assert state.get_value(ACTIVE_TRANSACTION_TAG) is None

        state.set_local_value(ACTIVE_TRANSACTION_TAG, "reset-tag", in_transaction=True)
        state.set_internal_value(READ_TIMESTAMP, timestamp, in_transaction=False)
        state.reset()
        assert state.get_property_value(READ_TIMESTAMP).has_value is False
        assert state.get_value(ACTIVE_TRANSACTION_TAG) is None
