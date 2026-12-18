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

"""Internal driver connection property registry for the Spanner DB-API driver.

This module is private to ``google.cloud.spanner_dbapi`` and is not part of the
public API. It defines the built-in connection properties, property aliases,
startup keyword extraction, and initial :class:`ConnectionState` construction
for DB-API connections.

Concurrency: module-level registries and property definitions are immutable,
and the factory functions are stateless, so they are safe to share across
threads (matching PEP 249 ``threadsafety = 1``), while each returned
:class:`ConnectionState` instance is per-connection and not thread-safe.
"""

import datetime
import functools
import math
from collections.abc import Mapping, Sequence
from enum import Enum
from types import MappingProxyType
from typing import Any, Optional, Union

from google.cloud.spanner_admin_database_v1.types import DatabaseDialect
from google.cloud.spanner_dbapi._connection_state._normalization import (
    _normalize_initial_values,
)
from google.cloud.spanner_dbapi._connection_state.connection_property import (
    ConnectionProperty,
    ConnectionPropertyValue,
)
from google.cloud.spanner_dbapi._connection_state.read_only_staleness import (
    ReadOnlyStaleness,
    convert_read_only_staleness,
)
from google.cloud.spanner_dbapi._connection_state.state import ConnectionState
from google.cloud.spanner_dbapi._connection_state.types import (
    ConnectionStateType,
    PropertyAlias,
    PropertyContext,
    _normalize_identifier,
    _unknown_property_error,
)
from google.cloud.spanner_dbapi._connection_state.value_converters import (
    _MAX_DURATION_SECONDS,
    convert_autocommit_dml_mode,
    convert_bool,
    convert_duration_seconds,
    convert_isolation_level,
    convert_rpc_priority,
    convert_string,
    create_enum_converter,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError
from google.cloud.spanner_dbapi.parsed_statement import AutocommitDmlMode
from google.cloud.spanner_v1.types.spanner import RequestOptions
from google.cloud.spanner_v1.types.transaction import TransactionOptions

_BOOLEANS: tuple[bool, bool] = (True, False)


_convert_connection_state_type = create_enum_converter(
    ConnectionStateType,
    value_label="connection state type",
    allow_compact=True,
)


def _is_valid_statement_timeout(value: Union[int, float]) -> bool:
    """Return True when ``value`` is a finite non-negative timeout in seconds within Spanner bounds."""
    if isinstance(value, float):
        return math.isfinite(value) and 0.0 <= value <= _MAX_DURATION_SECONDS
    return 0 <= value <= _MAX_DURATION_SECONDS


def _build_property_registry(
    properties: Sequence[ConnectionProperty[Any]],
) -> Mapping[str, ConnectionProperty[Any]]:
    """Build an immutable key-to-property registry, rejecting duplicate keys."""
    registry: dict[str, ConnectionProperty[Any]] = {}
    for connection_property in properties:
        if connection_property.key in registry:
            raise ValueError(
                "Duplicate connection property registration "
                f'"{connection_property.key}".'
            )
        registry[connection_property.key] = connection_property
    return MappingProxyType(registry)


# ---------------------------------------------------------------------------
# User-configurable connection properties (PropertyContext.USER)
# ---------------------------------------------------------------------------

AUTOCOMMIT: ConnectionProperty[bool] = ConnectionProperty(
    name="autocommit",
    description="Whether the connection operates in autocommit mode.",
    default_value=False,
    value_type=bool,
    valid_values=_BOOLEANS,
    context=PropertyContext.USER,
    converter=convert_bool,
)

READ_ONLY: ConnectionProperty[bool] = ConnectionProperty(
    name="read_only",
    description="Whether the connection may only execute read operations and queries.",
    default_value=False,
    value_type=bool,
    valid_values=_BOOLEANS,
    context=PropertyContext.USER,
    converter=convert_bool,
)

READ_ONLY_STALENESS: ConnectionProperty[ReadOnlyStaleness] = ConnectionProperty(
    name="read_only_staleness",
    description=(
        "Timestamp bound used for read-only transactions and single-use queries."
    ),
    default_value=ReadOnlyStaleness.strong(),
    value_type=ReadOnlyStaleness,
    context=PropertyContext.USER,
    converter=convert_read_only_staleness,
)

DATA_BOOST_ENABLED: ConnectionProperty[bool] = ConnectionProperty(
    name="data_boost_enabled",
    description=(
        "Whether Data Boost is enabled for partitioned queries executed on this "
        "connection."
    ),
    default_value=False,
    value_type=bool,
    valid_values=_BOOLEANS,
    context=PropertyContext.USER,
    converter=convert_bool,
)

AUTO_PARTITION_MODE: ConnectionProperty[bool] = ConnectionProperty(
    name="auto_partition_mode",
    description=(
        "Whether queries on read-only or autocommit connections are automatically "
        "executed as partitioned queries."
    ),
    default_value=False,
    value_type=bool,
    valid_values=_BOOLEANS,
    context=PropertyContext.USER,
    converter=convert_bool,
)

AUTOCOMMIT_DML_MODE: ConnectionProperty[AutocommitDmlMode] = ConnectionProperty(
    name="autocommit_dml_mode",
    description=(
        "Transaction mode used to execute DML statements when the connection is "
        "in autocommit mode."
    ),
    default_value=AutocommitDmlMode.TRANSACTIONAL,
    value_type=AutocommitDmlMode,
    valid_values=tuple(AutocommitDmlMode),
    context=PropertyContext.USER,
    converter=convert_autocommit_dml_mode,
)

ISOLATION_LEVEL: ConnectionProperty[TransactionOptions.IsolationLevel] = (
    ConnectionProperty(
        name="isolation_level",
        description=(
            "Default transaction isolation level used for read-write transactions."
        ),
        default_value=TransactionOptions.IsolationLevel.ISOLATION_LEVEL_UNSPECIFIED,
        value_type=TransactionOptions.IsolationLevel,
        valid_values=tuple(TransactionOptions.IsolationLevel),
        context=PropertyContext.USER,
        converter=convert_isolation_level,
    )
)

TRANSACTION_TAG: ConnectionProperty[Optional[str]] = ConnectionProperty(
    name="transaction_tag",
    description=(
        "Transaction tag applied to the next read-write transaction started on "
        "this connection."
    ),
    default_value=None,
    has_default_value=False,
    value_type=str,
    null_allowed=True,
    context=PropertyContext.USER,
    converter=convert_string,
)

IGNORE_TRANSACTION_WARNINGS: ConnectionProperty[bool] = ConnectionProperty(
    name="ignore_transaction_warnings",
    description=(
        "Whether to suppress warnings when commit() or rollback() is called "
        "without an active transaction."
    ),
    default_value=False,
    value_type=bool,
    valid_values=_BOOLEANS,
    context=PropertyContext.USER,
    converter=convert_bool,
)

STATEMENT_TIMEOUT: ConnectionProperty[float] = ConnectionProperty(
    name="statement_timeout",
    description=(
        "Timeout in seconds applied to statements executed on this connection "
        "(0 disables the timeout). Duration strings accept s, ms, us, or ns "
        "units; in SQL SET statements, unitless integer values (such as 30) "
        "are interpreted as milliseconds, while startup string values require "
        "an explicit unit."
    ),
    default_value=0.0,
    value_type=(int, float),
    context=PropertyContext.USER,
    converter=convert_duration_seconds,
    initial_value_converter=functools.partial(
        convert_duration_seconds, allow_bare_millis=False
    ),
    validator=_is_valid_statement_timeout,
)

RPC_PRIORITY: ConnectionProperty[Optional[RequestOptions.Priority]] = (
    ConnectionProperty(
        name="rpc_priority",
        description="Request priority applied to Spanner RPCs issued by this connection.",
        default_value=None,
        has_default_value=False,
        value_type=RequestOptions.Priority,
        valid_values=tuple(RequestOptions.Priority),
        null_allowed=True,
        context=PropertyContext.USER,
        converter=convert_rpc_priority,
    )
)

STATEMENT_TAG: ConnectionProperty[Optional[str]] = ConnectionProperty(
    name="statement_tag",
    description=(
        "Request tag applied to the next statement executed on this connection."
    ),
    default_value=None,
    has_default_value=False,
    value_type=str,
    null_allowed=True,
    context=PropertyContext.USER,
    converter=convert_string,
)

# ---------------------------------------------------------------------------
# Derived read-only runtime properties (read_only=True, PropertyContext.USER)
# ---------------------------------------------------------------------------

COMMIT_TIMESTAMP: ConnectionProperty[Optional[datetime.datetime]] = ConnectionProperty(
    name="commit_timestamp",
    description=(
        "Commit timestamp of the most recent committed read-write transaction "
        "on this connection."
    ),
    default_value=None,
    has_default_value=False,
    value_type=datetime.datetime,
    null_allowed=True,
    context=PropertyContext.USER,
    read_only=True,
)

READ_TIMESTAMP: ConnectionProperty[Optional[datetime.datetime]] = ConnectionProperty(
    name="read_timestamp",
    description=(
        "Read timestamp of the most recent read-only snapshot executed on "
        "this connection."
    ),
    default_value=None,
    has_default_value=False,
    value_type=datetime.datetime,
    null_allowed=True,
    context=PropertyContext.USER,
    read_only=True,
)

# ---------------------------------------------------------------------------
# Driver-internal properties (internal=True, hidden from SQL and startup kwargs)
# ---------------------------------------------------------------------------

ACTIVE_TRANSACTION_TAG: ConnectionProperty[Optional[str]] = (
    ConnectionProperty.create_internal(
        name="_active_transaction_tag",
        default_value=None,
        description=(
            "Transaction tag bound to the active read-write transaction so it "
            "is preserved across abort retries."
        ),
        has_default_value=False,
        value_type=str,
        context=PropertyContext.USER,
    )
)

# ---------------------------------------------------------------------------
# Startup properties (PropertyContext.STARTUP)
# ---------------------------------------------------------------------------

DATABASE_DIALECT: ConnectionProperty[DatabaseDialect] = ConnectionProperty(
    name="database_dialect",
    description=(
        "Dialect of the database to which this connection is linked. Read-only "
        "and determined at connection startup."
    ),
    default_value=DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
    has_default_value=False,
    value_type=DatabaseDialect,
    valid_values=tuple(DatabaseDialect),
    context=PropertyContext.STARTUP,
    read_only=True,
)

CONNECTION_STATE_TYPE: ConnectionProperty[ConnectionStateType] = ConnectionProperty(
    name="connection_state_type",
    description=(
        "Mode controlling whether property changes inside a transaction are "
        "transactional or non-transactional. Defaults to NON_TRANSACTIONAL for "
        "GoogleSQL and TRANSACTIONAL for PostgreSQL when set to DEFAULT."
    ),
    default_value=ConnectionStateType.DEFAULT,
    value_type=ConnectionStateType,
    valid_values=tuple(ConnectionStateType),
    context=PropertyContext.STARTUP,
    converter=_convert_connection_state_type,
)

CONNECTION_PROPERTIES: Mapping[str, ConnectionProperty[Any]] = _build_property_registry(
    (
        AUTOCOMMIT,
        READ_ONLY,
        READ_ONLY_STALENESS,
        DATA_BOOST_ENABLED,
        AUTO_PARTITION_MODE,
        AUTOCOMMIT_DML_MODE,
        ISOLATION_LEVEL,
        TRANSACTION_TAG,
        IGNORE_TRANSACTION_WARNINGS,
        STATEMENT_TIMEOUT,
        RPC_PRIORITY,
        STATEMENT_TAG,
        COMMIT_TIMESTAMP,
        READ_TIMESTAMP,
        ACTIVE_TRANSACTION_TAG,
        DATABASE_DIALECT,
        CONNECTION_STATE_TYPE,
    )
)

DEFAULT_PROPERTY_ALIASES: Mapping[str, PropertyAlias] = MappingProxyType(
    {
        "readonly": PropertyAlias(name="readonly", target=READ_ONLY.key),
        "staleness": PropertyAlias(name="staleness", target=READ_ONLY_STALENESS.key),
        "timeout": PropertyAlias(name="timeout", target=STATEMENT_TIMEOUT.key),
        "request_priority": PropertyAlias(
            name="request_priority", target=RPC_PRIORITY.key
        ),
        "request_tag": PropertyAlias(name="request_tag", target=STATEMENT_TAG.key),
    }
)


def _resolve_initial_property(
    raw_key: Any, *, ignore_unknown: bool
) -> Optional[ConnectionProperty[Any]]:
    """Resolve one startup key or alias to a writable :class:`ConnectionProperty`."""
    if not isinstance(raw_key, str):
        raise TypeError("Initial value keys must be strings.")
    try:
        normalized_name = _normalize_identifier(raw_key, field_label="property name")
    except ValueError as error:
        raise ProgrammingError(str(error)) from error

    property_alias = DEFAULT_PROPERTY_ALIASES.get(normalized_name)
    target_key = (
        property_alias.target if property_alias is not None else normalized_name
    )

    connection_property = CONNECTION_PROPERTIES.get(target_key)
    if connection_property is None or connection_property.internal:
        if ignore_unknown:
            return None
        raise _unknown_property_error(target_key)

    if connection_property.read_only:
        raise ProgrammingError(
            f'Connection property "{connection_property.key}" is read-only '
            "and cannot be modified."
        )
    return connection_property


def _build_initial_property_value(
    connection_property: ConnectionProperty[Any], raw_value: Any
) -> ConnectionPropertyValue[Any]:
    """Convert and validate one startup value into a :class:`ConnectionPropertyValue`."""
    resolved_value = (
        connection_property.convert_initial_value(raw_value)
        if isinstance(raw_value, str) and not isinstance(raw_value, Enum)
        else raw_value
    )
    return ConnectionPropertyValue.of(connection_property, resolved_value)


def extract_initial_values(
    values: Optional[Mapping[str, Any]],
    *,
    ignore_unknown: bool = False,
) -> dict[str, ConnectionPropertyValue[Any]]:
    """Extract validated startup :class:`ConnectionPropertyValue` entries from ``values``.

    Resolves keys case-insensitively against :data:`CONNECTION_PROPERTIES` and
    :data:`DEFAULT_PROPERTY_ALIASES`. Accepts both typed Python values and
    string values, parsing strings through
    :meth:`ConnectionProperty.convert_initial_value` (which defaults to each
    property's standard converter unless overridden). String ``"null"`` and
    ``"default"`` are treated as literal values rather than SQL keywords. Hides
    ``internal`` properties as unknown, rejects ``read_only`` properties, and
    rejects duplicate entries targeting the same property. Blank or dotted
    (``extension.name``) keys are treated as malformed identifiers and always
    raise :class:`ProgrammingError`, even when ``ignore_unknown=True``.

    Callers should not mutate ``values`` concurrently during extraction.

    Args:
        values: Mapping of connection keyword names (or aliases) to initial
            values, or ``None``.
        ignore_unknown: When ``True``, unrecognized valid identifier keys (and
            internal property keys) are skipped instead of raising
            :class:`ProgrammingError`.

    Returns:
        A dictionary mapping canonical lowercase property keys to validated
        :class:`ConnectionPropertyValue` entries ready to pass as
        ``initial_values`` to :func:`create_initial_connection_state`.

    Raises:
        TypeError: If an argument or mapping key has an invalid Python type.
        ValueError: If ``values`` specifies the same target property more than
            once (for example via case variants or an alias alongside its
            canonical name).
        ProgrammingError: If a property key is invalid, unrecognized (when
            ``ignore_unknown=False``), read-only, or assigned an invalid value.
    """
    if not isinstance(ignore_unknown, bool):
        raise TypeError("ignore_unknown must be a bool.")
    if values is not None and not isinstance(values, Mapping):
        raise TypeError("values must be a mapping or None.")
    if not values:
        return {}

    extracted: dict[str, ConnectionPropertyValue[Any]] = {}
    for raw_key, raw_value in values.items():
        connection_property = _resolve_initial_property(
            raw_key, ignore_unknown=ignore_unknown
        )
        if connection_property is None:
            continue
        if connection_property.key in extracted:
            raise ValueError(
                "Duplicate initial value for connection property "
                f'"{connection_property.key}".'
            )
        extracted[connection_property.key] = _build_initial_property_value(
            connection_property, raw_value
        )

    return extracted


def create_initial_connection_state(
    *,
    dialect: DatabaseDialect = DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
    default_type: Optional[ConnectionStateType] = None,
    initial_values: Optional[Mapping[str, ConnectionPropertyValue[Any]]] = None,
) -> ConnectionState:
    """Create a populated :class:`ConnectionState` for a DB-API connection.

    When ``default_type`` is omitted, defaults to
    :attr:`ConnectionStateType.TRANSACTIONAL` for
    :attr:`DatabaseDialect.POSTGRESQL` and
    :attr:`ConnectionStateType.NON_TRANSACTIONAL` otherwise. An explicit
    ``connection_state_type`` entry in ``initial_values`` (other than
    :attr:`ConnectionStateType.DEFAULT`) always overrides ``default_type``.

    When ``dialect`` is specified (anything other than
    :attr:`DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED`), stores it in the
    read-only startup property :data:`DATABASE_DIALECT`. Leaving ``dialect``
    unspecified keeps :data:`DATABASE_DIALECT` unset and immutable for the
    lifetime of the returned state. The dialect must be supplied via
    ``dialect`` rather than inside ``initial_values``.

    Each returned :class:`ConnectionState` is per-connection and not
    thread-safe; callers should not mutate ``initial_values`` concurrently
    during construction.

    Args:
        dialect: Resolved :class:`DatabaseDialect` for the target database, or
            :attr:`DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED` when no
            database is attached.
        default_type: Optional explicit fallback :class:`ConnectionStateType`
            (``TRANSACTIONAL`` or ``NON_TRANSACTIONAL``).
        initial_values: Optional mapping of canonical property keys to
            :class:`ConnectionPropertyValue` entries (typically returned by
            :func:`extract_initial_values`).

    Returns:
        An initialized :class:`ConnectionState` registered with
        :data:`CONNECTION_PROPERTIES` and :data:`DEFAULT_PROPERTY_ALIASES`.

    Raises:
        TypeError: If ``dialect``, ``default_type``, or ``initial_values`` has
            an invalid type.
        ValueError: If ``default_type`` is
            :attr:`ConnectionStateType.DEFAULT`, or if ``initial_values``
            contains ``database_dialect`` or malformed startup entries.
        ProgrammingError: If ``initial_values`` contains an unknown
            non-extension property or an invalid property value.
    """
    if not isinstance(dialect, DatabaseDialect):
        raise TypeError("dialect must be a DatabaseDialect.")
    if default_type is not None:
        if not isinstance(default_type, ConnectionStateType):
            raise TypeError("default_type must be a ConnectionStateType or None.")
        if default_type is ConnectionStateType.DEFAULT:
            raise ValueError("default_type must be TRANSACTIONAL or NON_TRANSACTIONAL.")

    merged_initial_values = _normalize_initial_values(initial_values)
    if DATABASE_DIALECT.key in merged_initial_values:
        raise ValueError(
            f'Pass dialect=... instead of including "{DATABASE_DIALECT.key}" '
            "in initial_values."
        )
    if dialect is not DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED:
        merged_initial_values[DATABASE_DIALECT.key] = ConnectionPropertyValue.of(
            DATABASE_DIALECT, dialect
        )

    if default_type is not None:
        effective_default_type = default_type
    elif dialect is DatabaseDialect.POSTGRESQL:
        effective_default_type = ConnectionStateType.TRANSACTIONAL
    else:
        effective_default_type = ConnectionStateType.NON_TRANSACTIONAL

    return ConnectionState(
        properties=CONNECTION_PROPERTIES,
        initial_values=merged_initial_values or None,
        default_type=effective_default_type,
        aliases=DEFAULT_PROPERTY_ALIASES,
    )


__all__ = [
    "ACTIVE_TRANSACTION_TAG",
    "AUTOCOMMIT",
    "AUTOCOMMIT_DML_MODE",
    "AUTO_PARTITION_MODE",
    "COMMIT_TIMESTAMP",
    "CONNECTION_PROPERTIES",
    "CONNECTION_STATE_TYPE",
    "DATABASE_DIALECT",
    "DATA_BOOST_ENABLED",
    "DEFAULT_PROPERTY_ALIASES",
    "IGNORE_TRANSACTION_WARNINGS",
    "ISOLATION_LEVEL",
    "READ_ONLY",
    "READ_ONLY_STALENESS",
    "READ_TIMESTAMP",
    "RPC_PRIORITY",
    "STATEMENT_TAG",
    "STATEMENT_TIMEOUT",
    "TRANSACTION_TAG",
    "create_initial_connection_state",
    "extract_initial_values",
]
