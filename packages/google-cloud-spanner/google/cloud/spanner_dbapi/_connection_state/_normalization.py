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

"""Internal startup mapping normalization and layer helpers for ConnectionState.

Private to ``google.cloud.spanner_dbapi``; not part of the public API.
"""

from collections.abc import Callable, Mapping
from typing import Any, Optional, TypeVar, Union

from google.cloud.spanner_dbapi._connection_state.connection_property import (
    ConnectionProperty,
    ConnectionPropertyValue,
)
from google.cloud.spanner_dbapi._connection_state.types import PropertyAlias

T = TypeVar("T")


def _normalize_keyed_mapping(
    entries: Optional[Mapping[str, Any]],
    *,
    mapping_name: str,
    duplicate_label: str,
    validate_entry: Callable[[Any, Any], tuple[str, T]],
) -> dict[str, T]:
    """Validate and normalize a startup mapping keyed by lowercase property key.

    Skips entries whose value is ``None`` and rejects case-variant duplicate
    keys (such as ``"Mode"`` and ``"mode"``) with :class:`ValueError`.
    """
    if entries is None:
        return {}
    if not isinstance(entries, Mapping):
        raise TypeError(f"{mapping_name} must be a mapping or None.")
    normalized: dict[str, T] = {}
    for key, raw_entry in entries.items():
        if raw_entry is None:
            continue
        normalized_key, validated_entry = validate_entry(key, raw_entry)
        if normalized_key in normalized:
            raise ValueError(f'Duplicate {duplicate_label} "{normalized_key}".')
        normalized[normalized_key] = validated_entry
    return normalized


def _validate_initial_value_entry(
    key: Any, initial_value: Any
) -> tuple[str, ConnectionPropertyValue[Any]]:
    """Validate one ``initial_values`` entry and return ``(normalized_key, value)``."""
    if not isinstance(key, str):
        raise TypeError("initial_values keys must be strings.")
    if not isinstance(initial_value, ConnectionPropertyValue):
        raise TypeError(f'Initial value for "{key}" must be a ConnectionPropertyValue.')
    normalized_key = key.strip().lower()
    if normalized_key != initial_value.property.key:
        raise ValueError(
            f'Initial value key "{key}" does not match property key '
            f'"{initial_value.property.key}".'
        )
    return normalized_key, initial_value


def _normalize_initial_values(
    initial_values: Optional[Mapping[str, ConnectionPropertyValue[Any]]],
) -> dict[str, ConnectionPropertyValue[Any]]:
    """Build a lowercase-keyed dict of startup :class:`ConnectionPropertyValue` entries."""
    return _normalize_keyed_mapping(
        initial_values,
        mapping_name="initial_values",
        duplicate_label="initial value for connection property",
        validate_entry=_validate_initial_value_entry,
    )


def _validate_property_entry(
    key: Any, connection_property: Any
) -> tuple[str, ConnectionProperty[Any]]:
    """Validate one ``properties`` entry and return ``(normalized_key, property)``."""
    if not isinstance(key, str):
        raise TypeError("properties keys must be strings.")
    if not isinstance(connection_property, ConnectionProperty):
        raise TypeError(f'Property entry for "{key}" must be a ConnectionProperty.')
    normalized_key = key.strip().lower()
    if normalized_key != connection_property.key:
        raise ValueError(
            f'Property key "{key}" does not match ConnectionProperty key '
            f'"{connection_property.key}".'
        )
    return normalized_key, connection_property


def _normalize_properties(
    properties: Optional[Mapping[str, ConnectionProperty[Any]]],
) -> dict[str, ConnectionProperty[Any]]:
    """Build a lowercase-keyed dict of registered :class:`ConnectionProperty` definitions."""
    return _normalize_keyed_mapping(
        properties,
        mapping_name="properties",
        duplicate_label="connection property",
        validate_entry=_validate_property_entry,
    )


def _validate_alias_entry(
    alias_name: Any, alias_definition: Any
) -> tuple[str, PropertyAlias]:
    """Validate one ``aliases`` entry and return ``(normalized_name, alias)``.

    Accepts a :class:`PropertyAlias`, a target key string (writable alias), or
    a ``(target_key, read_only)`` tuple.
    """
    if not isinstance(alias_name, str):
        raise TypeError("Alias names must be strings.")
    if isinstance(alias_definition, PropertyAlias):
        if alias_name.strip().lower() != alias_definition.name:
            raise ValueError(
                f'Alias key "{alias_name}" does not match alias name '
                f'"{alias_definition.name}".'
            )
        property_alias = alias_definition
    elif isinstance(alias_definition, str):
        property_alias = PropertyAlias(
            name=alias_name, target=alias_definition, read_only=False
        )
    elif (
        isinstance(alias_definition, tuple)
        and len(alias_definition) == 2
        and isinstance(alias_definition[0], str)
        and isinstance(alias_definition[1], bool)
    ):
        property_alias = PropertyAlias(
            name=alias_name, target=alias_definition[0], read_only=alias_definition[1]
        )
    else:
        raise TypeError(f'Invalid alias definition for "{alias_name}".')
    return property_alias.name, property_alias


def _normalize_aliases(
    aliases: Optional[Mapping[str, Union[str, PropertyAlias, tuple[str, bool]]]],
) -> dict[str, PropertyAlias]:
    """Build a lowercase-keyed dict of startup :class:`PropertyAlias` entries."""
    return _normalize_keyed_mapping(
        aliases,
        mapping_name="aliases",
        duplicate_label="connection property alias",
        validate_entry=_validate_alias_entry,
    )


def _copy_property_map(
    source: Optional[Mapping[str, ConnectionPropertyValue[Any]]],
) -> Optional[dict[str, ConnectionPropertyValue[Any]]]:
    """Shallow-copy ``source`` into a new dict, returning ``None`` if absent or empty.

    Because :class:`ConnectionPropertyValue` instances are immutable, copying
    the mapping without copying each entry isolates snapshots and nested
    statement scopes while keeping empty layers represented uniformly as
    ``None``.
    """
    if not source:
        return None
    return dict(source)


def _pop_from_layer(
    layer: Optional[dict[str, ConnectionPropertyValue[Any]]],
    property_key: str,
) -> Optional[dict[str, ConnectionPropertyValue[Any]]]:
    """Delete ``property_key`` from an optional override layer and return ``None`` if empty.

    Collapsing empty override dicts back to ``None`` keeps empty layers
    represented uniformly and avoids copying or iterating empty dicts on
    subsequent operations.
    """
    if layer is not None:
        layer.pop(property_key, None)
        if not layer:
            return None
    return layer
