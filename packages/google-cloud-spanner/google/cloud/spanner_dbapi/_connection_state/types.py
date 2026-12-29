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

"""Internal enums, alias definitions, and validation helpers for connection state.

Private to ``google.cloud.spanner_dbapi``; not part of the public API.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

from google.cloud.spanner_dbapi.exceptions import ProgrammingError

_CONNECTION_STATE_TYPE_KEY = "connection_state_type"
_REDACTED_VALUE = "<REDACTED>"


class PropertyContext(Enum):
    """When a :class:`ConnectionProperty` may be configured or modified.

    Properties with :attr:`USER` context may be configured at connection startup
    and modified during the connection's lifetime, whereas :attr:`STARTUP`
    properties may only be configured via ``initial_values`` when
    :class:`ConnectionState` is initialized.
    """

    STARTUP = "STARTUP"
    USER = "USER"


class ConnectionStateType(Enum):
    """Mode governing whether property changes inside a transaction are transactional.

    Members:
        DEFAULT: Fall back to the ``default_type`` passed to
            :class:`ConnectionState` (for example, drivers typically pass
            :attr:`NON_TRANSACTIONAL` for GoogleSQL databases and
            :attr:`TRANSACTIONAL` for PostgreSQL databases).
        TRANSACTIONAL: Property changes made during a transaction are staged
            separately and only become permanent when :meth:`ConnectionState.commit`
            is called; :meth:`ConnectionState.rollback` discards them.
        NON_TRANSACTIONAL: Property changes made during a transaction are
            applied directly to connection state and persist regardless of
            whether the transaction commits or rolls back. Transaction-local
            overrides (``SET LOCAL``) are still supported and are cleared when
            the transaction ends.
    """

    DEFAULT = "DEFAULT"
    TRANSACTIONAL = "TRANSACTIONAL"
    NON_TRANSACTIONAL = "NON_TRANSACTIONAL"


class _PropertyOperation(Enum):
    """Kind of update applied to a :class:`ConnectionPropertyValue`.

    ``SET`` stores an explicit value, ``DEFAULT`` restores the property
    definition's built-in default (as in ``SET prop = NULL``), and ``RESET``
    restores the value the property had when the connection was initialized
    (as in ``SET prop = DEFAULT`` or ``RESET prop``).
    """

    SET = "SET"
    DEFAULT = "DEFAULT"
    RESET = "RESET"


class _ValueScope(Enum):
    """Target lifetime layer for property updates.

    ``CONNECTION`` writes to connection-level state (or stages in transaction
    state when inside a transaction on a transactional store), ``LOCAL`` writes
    to the transaction-local layer (cleared on commit and rollback), and
    ``STATEMENT`` writes to the statement-scoped layer (cleared when the
    statement ends).
    """

    CONNECTION = "CONNECTION"
    LOCAL = "LOCAL"
    STATEMENT = "STATEMENT"


def _strict_value_equals(left: Any, right: Any) -> bool:
    """Compare two values requiring the exact same runtime type.

    Prevents cross-type equality matches in Python (such as ``True == 1``,
    ``1 == 1.0``, ``Decimal(1) == 1``, ``b"a" == bytearray(b"a")``, or
    distinct ``IntEnum`` types sharing the same numeric code) from passing
    ``valid_values`` checks.
    """
    return type(left) is type(right) and bool(left == right)


def _identity_string_converter(raw_value: str) -> str:
    """Pass-through converter for unregistered ``extension.name`` properties.

    Custom namespaced properties created on the fly at runtime (such as
    ``SET my_extension.my_property = 'value'``) have no declared parser, so
    their raw string values are stored unchanged.
    """
    return raw_value


def _normalize_identifier(raw_value: Any, *, field_label: str) -> str:
    """Strip whitespace, lowercase, and reject empty or dotted identifier segments.

    Property names, extension namespaces, and alias names are stored in
    canonical lowercase form so lookups (including SQL ``SET``/``SHOW``) are
    case-insensitive. Dots are rejected inside individual segments because
    ``'.'`` separates ``extension`` from ``name`` in two-part property keys.
    """
    if not isinstance(raw_value, str):
        raise TypeError(f"{field_label} must be a string.")
    normalized = raw_value.strip().lower()
    if not normalized:
        raise ValueError(f"{field_label} must be a non-empty string.")
    if "." in normalized:
        raise ValueError(f"{field_label} {raw_value!r} cannot contain '.'.")
    return normalized


def _normalize_extension(extension: Any) -> Optional[str]:
    """Normalize an optional extension namespace, treating ``None`` and ``""`` as absent.

    Non-empty extension names are stripped, lowercased, and validated to ensure
    they are non-blank and do not contain ``'.'``.
    """
    if extension is None:
        return None
    if not isinstance(extension, str):
        raise TypeError("property extension must be None or a string.")
    if extension == "":
        return None
    return _normalize_identifier(extension, field_label="property extension")


def sanitize_property_conversion_error(
    property_key: str,
    error: Exception,
    *,
    sensitive: bool = False,
) -> ProgrammingError:
    """Wrap a conversion error in :class:`ProgrammingError`, redacting secrets.

    When ``sensitive`` is ``True``, the original exception message is omitted
    so secrets cannot be echoed in validation errors. Non-redacted
    :class:`ProgrammingError` instances are returned as-is without
    re-wrapping. Callers raising a redacted error should raise it outside any
    ``except`` block so Python does not attach the original secret-bearing
    exception to ``__context__``.
    """
    if sensitive:
        return ProgrammingError(
            f'Invalid value for connection property "{property_key}".'
        )
    if isinstance(error, ProgrammingError):
        return error
    return ProgrammingError(
        f'Invalid value for connection property "{property_key}": {error}'
    )


@dataclass(frozen=True, slots=True)
class PropertyAlias:
    """Alternate name mapping an unqualified property name to a target key.

    Aliases support backwards-compatible or dialect-specific names (such as
    mapping ``timeout`` to ``statement_timeout``). Setting ``read_only=True``
    allows reading via the alias while rejecting ``SET`` and ``RESET`` through
    that alias name.
    """

    name: str
    target: str
    read_only: bool = False

    def __post_init__(self) -> None:
        normalized_name = _normalize_identifier(self.name, field_label="alias name")
        if not isinstance(self.target, str):
            raise TypeError("alias target must be a string.")
        if not self.target.strip():
            raise ValueError("alias target must be a non-empty string.")
        target_segments = [
            segment.strip().lower() for segment in self.target.split(".")
        ]
        if len(target_segments) > 2 or any(not segment for segment in target_segments):
            raise ValueError(f"alias target {self.target!r} is not a valid key.")
        normalized_target = ".".join(target_segments)
        if normalized_name == normalized_target:
            raise ValueError(f'alias "{normalized_name}" cannot target itself.')
        object.__setattr__(self, "name", normalized_name)
        object.__setattr__(self, "target", normalized_target)


def _unknown_property_error(property_key: str) -> ProgrammingError:
    """Build the standard :class:`ProgrammingError` raised when ``property_key`` is unknown."""
    return ProgrammingError(f'Unrecognized configuration property "{property_key}".')
