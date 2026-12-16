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

"""Internal transactional connection state store for the Spanner DB-API driver.

This subpackage is private to ``google.cloud.spanner_dbapi`` and is not part of
the public API. External callers should not instantiate :class:`ConnectionState`,
:class:`ConnectionProperty`, or related types directly; instead, configure
connections via :func:`google.cloud.spanner_dbapi.connect`,
:class:`google.cloud.spanner_dbapi.Connection`, or SQL ``SET``/``SHOW``/``RESET``
statements. Everything in this package may change without notice.
"""

from google.cloud.spanner_dbapi._connection_state.connection_property import (
    ConnectionProperty,
    ConnectionPropertyValue,
)
from google.cloud.spanner_dbapi._connection_state.state import ConnectionState
from google.cloud.spanner_dbapi._connection_state.types import (
    ConnectionStateType,
    PropertyAlias,
    PropertyContext,
    sanitize_property_conversion_error,
)

__all__ = [
    "ConnectionProperty",
    "ConnectionPropertyValue",
    "ConnectionState",
    "ConnectionStateType",
    "PropertyAlias",
    "PropertyContext",
    "sanitize_property_conversion_error",
]
