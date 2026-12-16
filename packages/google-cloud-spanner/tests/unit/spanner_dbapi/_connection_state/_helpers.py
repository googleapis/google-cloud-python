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

"""Shared helpers for google.cloud.spanner_dbapi._connection_state unit tests."""

from collections.abc import Iterator, Mapping
from typing import Any, Optional

from google.cloud.spanner_dbapi._connection_state import (
    ConnectionProperty,
    ConnectionPropertyValue,
    ConnectionState,
    ConnectionStateType,
)

STATE_TYPES = [
    ConnectionStateType.TRANSACTIONAL,
    ConnectionStateType.NON_TRANSACTIONAL,
]


class _CustomOverridesMapping(Mapping[ConnectionProperty[Any], Any]):
    """Mapping test double yielding caller-supplied ``(property, value)`` pairs."""

    def __init__(self, entries: list[tuple[ConnectionProperty[Any], Any]]) -> None:
        self._entries = entries

    def __getitem__(self, key: ConnectionProperty[Any]) -> Any:
        for entry_key, entry_value in self._entries:
            if entry_key == key:
                return entry_value
        raise KeyError(key)

    def __iter__(self) -> Iterator[ConnectionProperty[Any]]:
        return (entry_key for entry_key, _ in self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def items(self) -> Any:
        return list(self._entries)


def _convert_string(raw_value: str) -> str:
    return raw_value


def _convert_non_negative_int(raw_value: str) -> int:
    parsed = int(raw_value)
    if parsed < 0:
        raise ValueError(f"must be non-negative: {raw_value}")
    return parsed


def _make_state(
    state_type: ConnectionStateType,
    properties: Optional[dict[str, ConnectionProperty[Any]]] = None,
    initial_values: Optional[dict[str, ConnectionPropertyValue[Any]]] = None,
    aliases: Optional[dict[str, Any]] = None,
) -> ConnectionState:
    return ConnectionState(
        properties=properties,
        initial_values=initial_values,
        default_type=state_type,
        aliases=aliases,
    )
