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

"""Internal typed connection property definitions and immutable property values.

Private to ``google.cloud.spanner_dbapi``; not part of the public API.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Generic, Optional, TypeVar, Union, cast

from google.cloud.spanner_dbapi._connection_state.types import (
    _REDACTED_VALUE,
    PropertyAlias,
    PropertyContext,
    _normalize_extension,
    _normalize_identifier,
    _strict_value_equals,
    sanitize_property_conversion_error,
)
from google.cloud.spanner_dbapi.exceptions import ProgrammingError

T = TypeVar("T")


def _validate_connection_property(connection_property: Any) -> None:
    """Ensure callers pass a :class:`ConnectionProperty` instance rather than a string key."""
    if not isinstance(connection_property, ConnectionProperty):
        raise TypeError("connection_property must be a ConnectionProperty.")


def _normalize_value_type(value_type: Any) -> Optional[tuple[type[Any], ...]]:
    """Normalize ``value_type`` into a tuple of allowed runtime types or ``None``."""
    if value_type is None:
        return None
    if isinstance(value_type, type):
        normalized_types: tuple[type[Any], ...] = (value_type,)
    elif isinstance(value_type, tuple):
        if not value_type:
            raise ValueError(
                "value_type must be None, a type, or a non-empty tuple of types."
            )
        if not all(isinstance(entry, type) for entry in value_type):
            raise TypeError("value_type must be None, a type, or a tuple of types.")
        normalized_types = value_type
    else:
        raise TypeError("value_type must be None, a type, or a tuple of types.")
    if type(None) in normalized_types:
        raise ValueError("Use null_allowed=True instead of NoneType in value_type.")
    return normalized_types


def _matches_value_type(value: Any, allowed_types: tuple[type[Any], ...]) -> bool:
    """Return True if ``value`` matches ``allowed_types`` without bool/Enum cross-matching.

    In Python, ``bool`` and ``IntEnum`` subclass ``int`` (and string enums
    subclass ``str``), so ``isinstance`` against a mixed tuple like
    ``(MyIntEnum, int)`` would otherwise accept ``bool`` or unrelated ``Enum``
    subclasses via the primitive base type. Matching ``bool`` and ``Enum``
    values strictly against explicit ``bool`` or ``Enum`` entries prevents
    silent cross-type acceptance.
    """
    if isinstance(value, bool):
        return bool in allowed_types
    if isinstance(value, Enum):
        return any(
            issubclass(expected_type, Enum) and isinstance(value, expected_type)
            for expected_type in allowed_types
        )
    return isinstance(value, allowed_types)


def _check_property_mutable(
    connection_property: "ConnectionProperty[Any]",
    *,
    allow_read_only: bool = False,
    property_alias: Optional["PropertyAlias"] = None,
) -> None:
    """Verify that ``connection_property`` may be modified after initialization.

    Enforces ``sensitive``, read-only alias, ``STARTUP`` context, and
    ``read_only`` restrictions, raising :class:`ProgrammingError` on the first
    violation.
    """
    if connection_property.sensitive:
        raise ProgrammingError(
            f'Cannot modify sensitive connection property "{connection_property.key}".'
        )
    if property_alias is not None and property_alias.read_only:
        raise ProgrammingError(
            f'Connection property alias "{property_alias.name}" is read-only.'
        )
    if connection_property.context is not PropertyContext.USER:
        raise ProgrammingError(
            f'Connection property "{connection_property.key}" has context '
            f"{connection_property.context.name} and cannot be modified after "
            "initialization."
        )
    if not allow_read_only and connection_property.read_only:
        raise ProgrammingError(
            f'Connection property "{connection_property.key}" is read-only and '
            "cannot be modified."
        )


@dataclass(frozen=True, slots=True, eq=False)
class ConnectionProperty(Generic[T]):
    """Immutable definition of a typed connection property.

    Holds a property's lowercase key, default value, allowed context, optional
    runtime ``value_type``, string converter/initial-value converter/validator,
    and access flags (``read_only``, ``sensitive``, ``internal``). Equality and
    hashing are based solely on the normalized lowercase :attr:`key`
    (``"[extension.]name"``).

    Stored property values must be treated as immutable and replaced via
    :class:`ConnectionState` setters rather than mutated in place, because
    :class:`ConnectionPropertyValue` instances and
    :meth:`ConnectionState.snapshot` share references to stored value objects.
    ``converter`` and ``initial_value_converter`` callables signal invalid
    string input by raising an exception rather than returning ``None``,
    whereas ``validator`` predicates return ``bool`` without raising on invalid
    inputs.
    """

    name: str
    description: str
    default_value: T
    extension: Optional[str] = None
    has_default_value: bool = True
    value_type: Optional[Union[type[Any], tuple[type[Any], ...]]] = None
    valid_values: Optional[Sequence[T]] = None
    null_allowed: bool = False
    context: PropertyContext = PropertyContext.USER
    converter: Optional[Callable[[str], T]] = None
    initial_value_converter: Optional[Callable[[str], T]] = None
    validator: Optional[Callable[[T], bool]] = None
    read_only: bool = False
    sensitive: bool = False
    internal: bool = False
    key: str = field(init=False)

    def __post_init__(self) -> None:
        normalized_name = _normalize_identifier(self.name, field_label="property name")
        normalized_extension = _normalize_extension(self.extension)
        if not isinstance(self.description, str):
            raise TypeError("property description must be a string.")
        if not self.description.strip():
            raise ValueError("property description must be a non-empty string.")
        if not isinstance(self.context, PropertyContext):
            raise TypeError("property context must be a PropertyContext.")
        if self.internal and normalized_extension is not None:
            raise ValueError("internal connection property cannot have an extension.")
        if self.default_value is None and not self.null_allowed:
            raise ValueError("default_value cannot be None when null_allowed is False.")
        if self.converter is not None and not callable(self.converter):
            raise TypeError("property converter must be callable or None.")
        if self.initial_value_converter is not None and not callable(
            self.initial_value_converter
        ):
            raise TypeError(
                "property initial_value_converter must be callable or None."
            )
        if self.validator is not None and not callable(self.validator):
            raise TypeError("property validator must be callable or None.")

        normalized_value_type = _normalize_value_type(self.value_type)

        normalized_valid_values: Optional[tuple[T, ...]] = None
        if self.valid_values is not None:
            if isinstance(
                self.valid_values, (str, bytes, bytearray, memoryview)
            ) or not isinstance(self.valid_values, Sequence):
                raise TypeError("valid_values must be a sequence or None.")
            normalized_valid_values = tuple(self.valid_values)
            if not normalized_valid_values:
                raise ValueError("valid_values must be None or non-empty.")

        derived_key = ConnectionProperty.create_key(
            normalized_extension, normalized_name
        )
        if normalized_valid_values is not None and normalized_value_type is not None:
            for valid_value in normalized_valid_values:
                if valid_value is not None and not _matches_value_type(
                    valid_value, normalized_value_type
                ):
                    raise ValueError(
                        "valid_values entry does not match value_type for "
                        f'connection property "{derived_key}".'
                    )

        object.__setattr__(self, "name", normalized_name)
        object.__setattr__(self, "extension", normalized_extension)
        object.__setattr__(self, "value_type", normalized_value_type)
        object.__setattr__(self, "valid_values", normalized_valid_values)
        object.__setattr__(self, "key", derived_key)

        if (
            self.has_default_value
            and self.default_value is not None
            and not self.is_valid_value(self.default_value)
        ):
            raise ValueError(
                f'default_value is not valid for connection property "{derived_key}".'
            )

    @staticmethod
    def create_key(extension: Optional[str], name: str) -> str:
        """Build the normalized lowercase lookup key ``'name'`` or ``'extension.name'``.

        Strips whitespace and lowercases both parts, rejecting blank names or
        embedded dots within either segment.
        """
        normalized_name = _normalize_identifier(name, field_label="property name")
        normalized_extension = _normalize_extension(extension)
        if normalized_extension is None:
            return normalized_name
        return f"{normalized_extension}.{normalized_name}"

    @classmethod
    def create_internal(
        cls,
        name: str,
        default_value: T,
        *,
        description: str = "Internal connection property.",
        null_allowed: Optional[bool] = None,
        has_default_value: bool = True,
        value_type: Optional[Union[type[Any], tuple[type[Any], ...]]] = None,
        valid_values: Optional[Sequence[T]] = None,
        context: PropertyContext = PropertyContext.USER,
        validator: Optional[Callable[[T], bool]] = None,
    ) -> "ConnectionProperty[T]":
        """Define a driver-internal property hidden from SQL and string lookup APIs.

        Internal properties store programmatic driver state (such as active
        transaction tags) inside :class:`ConnectionState` layers without
        exposing them to SQL ``SET``/``SHOW``/``RESET``. When ``null_allowed``
        is omitted, ``None`` is permitted if and only if ``default_value`` is
        ``None``.
        """
        effective_null_allowed = (
            default_value is None if null_allowed is None else null_allowed
        )
        return cls(
            name=name,
            description=description,
            default_value=default_value,
            extension=None,
            has_default_value=has_default_value,
            value_type=value_type,
            valid_values=valid_values,
            null_allowed=effective_null_allowed,
            context=context,
            converter=None,
            initial_value_converter=None,
            validator=validator,
            read_only=False,
            sensitive=False,
            internal=True,
        )

    @property
    def has_extension(self) -> bool:
        """Return True if this property uses a two-part ``extension.name`` key."""
        return self.extension is not None

    def __str__(self) -> str:
        return self.key

    def __repr__(self) -> str:
        rendered_default = (
            _REDACTED_VALUE if self.sensitive else repr(self.default_value)
        )
        return (
            f"ConnectionProperty(key={self.key!r}, default_value={rendered_default}, "
            f"context={self.context.name}, read_only={self.read_only!r}, "
            f"sensitive={self.sensitive!r}, internal={self.internal!r})"
        )

    def __hash__(self) -> int:
        return hash(self.key)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ConnectionProperty):
            return NotImplemented
        return self.key == other.key

    def is_valid_value(self, value: Any) -> bool:
        """Check ``value`` against ``null_allowed``, ``value_type``, ``valid_values``, and ``validator``.

        ``value_type`` rejects ``bool`` and ``Enum`` subclasses unless listed
        explicitly, and ``valid_values`` requires an exact runtime type match
        so values of different types (such as ``bool``, ``int``, ``float``,
        ``Decimal``, or distinct ``IntEnum`` types) do not cross-match.
        ``validator`` is expected to return a ``bool`` without raising on
        invalid inputs.
        """
        if value is None:
            return self.null_allowed
        if self.value_type is not None and not _matches_value_type(
            value, cast(tuple[type[Any], ...], self.value_type)
        ):
            return False
        if self.valid_values is not None and not any(
            _strict_value_equals(valid_value, value)
            for valid_value in self.valid_values
        ):
            return False
        if self.validator is not None:
            return bool(self.validator(value))
        return True

    def validate_value(self, value: Any) -> None:
        """Verify ``value`` is allowed, raising :class:`ProgrammingError` if not.

        Omits ``value`` from the error message when this property is marked
        ``sensitive``. If a validator unexpectedly raises on a ``sensitive``
        property, the original exception is suppressed and replaced with a
        redacted :class:`ProgrammingError` so secrets cannot leak.
        """
        if self.sensitive:
            try:
                is_valid = self.is_valid_value(value)
            except Exception:
                is_valid = False
            if not is_valid:
                raise ProgrammingError(
                    f'Invalid value for connection property "{self.key}".'
                )
            return
        if not self.is_valid_value(value):
            raise ProgrammingError(
                f'Invalid value {value!r} for connection property "{self.key}".'
            )

    def _convert_with(
        self, raw_value: str, converter: Optional[Callable[[str], T]]
    ) -> T:
        """Parse ``raw_value`` using ``converter`` and validate the converted result."""
        if not isinstance(raw_value, str):
            raise TypeError(
                f'String value expected for connection property "{self.key}".'
            )
        if converter is None:
            raise ProgrammingError(
                f'Connection property "{self.key}" does not support string conversion.'
            )
        try:
            converted_value = converter(raw_value)
        except Exception as error:
            # Intentionally raise ProgrammingError (rather than DataError or
            # ValueError) because spanner_dbapi has always raised
            # ProgrammingError for invalid values in SET statements.
            sanitized = sanitize_property_conversion_error(
                self.key, error, sensitive=self.sensitive
            )
            if self.sensitive:
                # Assign inside ``except`` and raise outside it so both
                # ``__cause__`` and ``__context__`` stay ``None`` (``raise ... from None``
                # still preserves the secret-bearing exception on ``__context__``).
                redacted_error = sanitized
            elif sanitized is error:
                raise
            else:
                raise sanitized from error
        else:
            self.validate_value(converted_value)
            return converted_value
        raise redacted_error

    def convert(self, raw_value: str) -> T:
        """Parse a string-encoded SQL value with :attr:`converter` and validate the result.

        Raises :class:`ProgrammingError` on conversion or validation failures.
        When the property is ``sensitive``, the original exception message and
        chain are omitted so secrets cannot leak through tracebacks or error
        text.
        """
        return self._convert_with(raw_value, self.converter)

    def convert_initial_value(self, raw_value: str) -> T:
        """Parse a startup string value with :attr:`initial_value_converter` or :attr:`converter`.

        Uses :attr:`initial_value_converter` when configured, falling back to
        :attr:`converter` otherwise. Enforces the same string type checking,
        validation, and ``sensitive`` error redaction as :meth:`convert`.
        """
        active_converter = (
            self.initial_value_converter
            if self.initial_value_converter is not None
            else self.converter
        )
        return self._convert_with(raw_value, active_converter)

    def create_default_value(self) -> "ConnectionPropertyValue[T]":
        """Build a startup :class:`ConnectionPropertyValue` initialized to :attr:`default_value`."""
        return ConnectionPropertyValue(
            property=self,
            reset_value=self.default_value,
            has_reset_value=self.has_default_value,
            value=self.default_value,
            has_value=self.has_default_value,
            remove_at_reset=False,
            removed=False,
        )

    def _validate_initial_cell_value(self, candidate: Any, has_value: bool) -> None:
        """Validate an initial entry's current or reset value unless it is an unset default."""
        if has_value or not _strict_value_equals(candidate, self.default_value):
            self.validate_value(candidate)

    def create_initial_value(
        self, initial_value: Optional["ConnectionPropertyValue[T]"] = None
    ) -> "ConnectionPropertyValue[T]":
        """Build a validated startup :class:`ConnectionPropertyValue` from ``initial_value`` or the default.

        When ``initial_value`` is ``None``, returns :meth:`create_default_value`.
        Otherwise verifies that ``initial_value`` matches this property's key,
        is not marked ``removed``, and holds valid current and reset values,
        returning a fresh value bound to this :class:`ConnectionProperty`.
        """
        if initial_value is None:
            return self.create_default_value()
        if not isinstance(initial_value, ConnectionPropertyValue):
            raise TypeError(
                f'Initial value for connection property "{self.key}" must be a '
                "ConnectionPropertyValue."
            )
        if initial_value.property != self:
            raise ValueError(
                f'Initial value property "{initial_value.property.key}" does not '
                f'match "{self.key}".'
            )
        if initial_value.removed:
            raise ValueError(
                f'Initial value for connection property "{self.key}" cannot be '
                "marked as removed."
            )
        self._validate_initial_cell_value(initial_value.value, initial_value.has_value)
        self._validate_initial_cell_value(
            initial_value.reset_value, initial_value.has_reset_value
        )
        return ConnectionPropertyValue(
            property=self,
            reset_value=initial_value.reset_value,
            has_reset_value=initial_value.has_reset_value,
            value=initial_value.value,
            has_value=initial_value.has_value,
            remove_at_reset=False,
            removed=False,
        )


@dataclass(frozen=True, slots=True)
class ConnectionPropertyValue(Generic[T]):
    """Immutable container storing a property's active and startup reset values.

    Keeping ``value`` and ``reset_value`` separate allows ``SET prop = NULL``
    (reverting to the property's built-in default) and ``SET prop = DEFAULT`` /
    ``RESET prop`` (restoring the value configured when the connection was
    opened) to behave distinctly.

    Because instances are frozen, read APIs, :meth:`ConnectionState.snapshot`,
    and :meth:`ConnectionState.statement_scope` share them directly without
    copying. Composite ``value``/``reset_value`` objects must still be treated
    as immutable and replaced rather than mutated in place.
    """

    property: ConnectionProperty[T]
    # Value restored by ``RESET prop`` / ``SET prop = DEFAULT`` (the value the
    # property had when the connection was created).
    reset_value: T
    has_reset_value: bool
    # Active value in the current scope layer, plus whether an explicit value
    # is set (as opposed to an unset default that should be omitted on RPCs).
    value: T
    has_value: bool
    # True for unregistered ``extension.name`` properties created after startup
    # (for example ``SET custom.flag = 'on'``), so resetting removes them
    # completely instead of keeping them defined at a default value.
    remove_at_reset: bool = False
    # Marks an ``extension.name`` property as removed in an override layer
    # (transaction, local, or statement scope) while it still exists in a lower
    # layer. Lookups treat it as missing until the change commits (deleting the
    # lower entry) or rolls back/exits.
    removed: bool = False

    @classmethod
    def of(
        cls, connection_property: ConnectionProperty[T], value: T
    ) -> "ConnectionPropertyValue[T]":
        """Build a validated startup value using ``value`` as both current and reset value.

        Intended for passing explicit startup options into :class:`ConnectionState`,
        where a later ``RESET`` should return to the startup value rather than
        the property's built-in default.
        """
        _validate_connection_property(connection_property)
        connection_property.validate_value(value)
        return cls(
            property=connection_property,
            reset_value=value,
            has_reset_value=True,
            value=value,
            has_value=True,
            remove_at_reset=False,
            removed=False,
        )

    def __repr__(self) -> str:
        rendered_reset_value = (
            _REDACTED_VALUE if self.property.sensitive else repr(self.reset_value)
        )
        rendered_value = (
            _REDACTED_VALUE if self.property.sensitive else repr(self.value)
        )
        return (
            f"ConnectionPropertyValue(property={self.property.key!r}, "
            f"reset_value={rendered_reset_value}, "
            f"has_reset_value={self.has_reset_value!r}, "
            f"value={rendered_value}, "
            f"has_value={self.has_value!r}, "
            f"remove_at_reset={self.remove_at_reset!r}, "
            f"removed={self.removed!r})"
        )

    def _with_value(self, value: T) -> "ConnectionPropertyValue[T]":
        """Return a copy with a new active value (already validated by the caller)."""
        return ConnectionPropertyValue(
            property=self.property,
            reset_value=self.reset_value,
            has_reset_value=self.has_reset_value,
            value=value,
            has_value=True,
            remove_at_reset=self.remove_at_reset,
            removed=False,
        )

    def _with_default(self) -> "ConnectionPropertyValue[T]":
        """Return a copy cleared to the property definition's built-in default."""
        return ConnectionPropertyValue(
            property=self.property,
            reset_value=self.reset_value,
            has_reset_value=self.has_reset_value,
            value=self.property.default_value,
            has_value=self.property.has_default_value,
            remove_at_reset=self.remove_at_reset,
            removed=False,
        )

    def _with_reset(self) -> "ConnectionPropertyValue[T]":
        """Return a copy restored to its startup reset value (or marked as removed)."""
        return ConnectionPropertyValue(
            property=self.property,
            reset_value=self.reset_value,
            has_reset_value=self.has_reset_value,
            value=self.reset_value,
            has_value=self.has_reset_value,
            remove_at_reset=self.remove_at_reset,
            removed=self.remove_at_reset,
        )
