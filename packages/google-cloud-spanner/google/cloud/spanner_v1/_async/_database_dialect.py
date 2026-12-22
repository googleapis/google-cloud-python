# Copyright 2026 Google LLC All rights reserved.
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

"""Internal single-flight cache and parsing helpers for database dialect lookup."""

__CROSS_SYNC_OUTPUT__ = "google.cloud.spanner_v1._database_dialect"

import math
import threading
import time
from typing import Any, Callable, Dict, Optional, Tuple

from google.api_core.exceptions import DeadlineExceeded

from google.cloud.aio._cross_sync import CrossSync
from google.cloud.spanner_admin_database_v1.types import DatabaseDialect

_DATABASE_DIALECT_QUERY = (
    "select option_value from information_schema.database_options "
    "where option_name='database_dialect'"
)

_SUPPORTED_DATABASE_DIALECTS: Dict[str, DatabaseDialect] = {
    dialect.name: dialect
    for dialect in DatabaseDialect
    if dialect != DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED
}
_RESOLVED_DATABASE_DIALECTS = frozenset(_SUPPORTED_DATABASE_DIALECTS.values())


def _is_resolved_dialect(value: Any) -> bool:
    """Return True when ``value`` is a concrete supported DatabaseDialect or int."""
    return (
        isinstance(value, DatabaseDialect) or type(value) is int
    ) and value in _RESOLVED_DATABASE_DIALECTS


def _compute_deadline(timeout: Any) -> Optional[float]:
    """Return a monotonic deadline for numeric timeouts below ``TIMEOUT_MAX``."""
    if isinstance(timeout, bool):
        raise TypeError("timeout must not be a bool.")
    if isinstance(timeout, (int, float)):
        if isinstance(timeout, float) and math.isnan(timeout):
            raise ValueError("timeout must not be NaN.")
        if timeout <= 0:
            return -math.inf
        if timeout < threading.TIMEOUT_MAX:
            return time.monotonic() + timeout
    return None


def _remaining_timeout(deadline: Optional[float], default_timeout: Any) -> Any:
    """Return remaining seconds until ``deadline``, or ``default_timeout``."""
    if deadline is None:
        return default_timeout
    return deadline - time.monotonic()


def _require_remaining_timeout(deadline: Optional[float], default_timeout: Any) -> Any:
    """Return remaining seconds until ``deadline``, raising if already expired."""
    remaining = _remaining_timeout(deadline, default_timeout)
    if deadline is not None and remaining <= 0:
        raise DeadlineExceeded("Timed out waiting to resolve database dialect.")
    return remaining


def _parse_database_dialect_row(row: Any) -> DatabaseDialect:
    """Parse the optional single row returned by :data:`_DATABASE_DIALECT_QUERY`.

    When no row is returned, defaults to ``DatabaseDialect.GOOGLE_STANDARD_SQL``.
    """
    if row is None:
        return DatabaseDialect.GOOGLE_STANDARD_SQL
    if not isinstance(row, list):
        raise ValueError(
            "Expected a list row in database dialect query result, "
            f"got {type(row).__name__}."
        )
    if len(row) != 1:
        raise ValueError(
            f"Expected 1 column in database dialect query result, got {len(row)}."
        )
    dialect_name = row[0]
    if not isinstance(dialect_name, str):
        raise ValueError(
            "Expected string option_value for database_dialect, "
            f"got {type(dialect_name).__name__}."
        )
    dialect = _SUPPORTED_DATABASE_DIALECTS.get(dialect_name)
    if dialect is None:
        supported = ", ".join(sorted(_SUPPORTED_DATABASE_DIALECTS))
        raise ValueError(
            f"Unknown database dialect: {dialect_name!r}. Expected one of: {supported}."
        )
    return dialect


@CrossSync.convert_class
class _DatabaseDialectCache(object):
    """Per-client positive cache of database dialects with single-flight waits.

    Only server-confirmed resolved dialects are cached, keyed by full database
    resource name; failed lookups are never stored. Each active lookup stores
    one ``CrossSync.Event`` while running and removes it on completion, so idle
    entries are never retained and sequential reuse across asyncio event loops
    allocates a fresh event automatically.
    """

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._dialects: Dict[str, DatabaseDialect] = {}
        self._in_flight: Dict[str, CrossSync.Event] = {}

    def evict_database(self, database_name: str) -> None:
        """Remove cached and in-flight entries for ``database_name``."""
        with self._guard:
            self._dialects.pop(database_name, None)
            evicted_event = self._in_flight.pop(database_name, None)
        if evicted_event is not None:
            evicted_event.set()

    def _claim_or_wait(
        self, database_name: str, *, allow_claim: bool
    ) -> Tuple[Optional[DatabaseDialect], Optional[CrossSync.Event], bool]:
        with self._guard:
            cached_dialect = self._dialects.get(database_name)
            if cached_dialect is not None or not allow_claim:
                return cached_dialect, None, False
            existing_event = self._in_flight.get(database_name)
            if existing_event is not None:
                return None, existing_event, False
            flight_event = CrossSync.Event()
            self._in_flight[database_name] = flight_event
            return None, flight_event, True

    def _finish(
        self,
        database_name: str,
        flight_event: CrossSync.Event,
        dialect: Optional[DatabaseDialect],
    ) -> None:
        with self._guard:
            if self._in_flight.get(database_name) is flight_event:
                del self._in_flight[database_name]
                if dialect is not None:
                    self._dialects[database_name] = dialect
        flight_event.set()

    @CrossSync.convert
    async def resolve(
        self,
        database_name: str,
        loader: Callable[[], Any],
        *,
        deadline: Optional[float] = None,
    ) -> DatabaseDialect:
        """Resolve ``database_name`` via cache or a single in-flight ``loader`` call.

        Waiters honor ``deadline`` and re-enter single-flight selection if the
        active lookup exits without populating the cache.
        """
        while True:
            wait_timeout = _remaining_timeout(deadline, None)
            allow_claim = wait_timeout is None or wait_timeout > 0
            cached_dialect, flight_event, is_owner = self._claim_or_wait(
                database_name, allow_claim=allow_claim
            )
            if cached_dialect is not None:
                return cached_dialect
            if flight_event is None:
                raise DeadlineExceeded("Timed out waiting to resolve database dialect.")
            if not is_owner:
                await CrossSync.event_wait(flight_event, timeout=wait_timeout)
                continue
            dialect_to_publish: Optional[DatabaseDialect] = None
            try:
                resolved_dialect: DatabaseDialect = await loader()
                dialect_to_publish = resolved_dialect
                return resolved_dialect
            finally:
                self._finish(database_name, flight_event, dialect_to_publish)
