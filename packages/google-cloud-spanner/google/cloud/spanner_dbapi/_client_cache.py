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

"""Internal process-wide cache for DB-API Spanner Client and Database handles."""

from __future__ import annotations

import atexit
import hashlib
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from google.api_core.client_options import ClientOptions
from google.api_core.gapic_v1.client_info import ClientInfo
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_v1.client import Client
from google.cloud.spanner_v1.database import Database
from google.cloud.spanner_v1.database_sessions_manager import (
    DatabaseSessionsManager,
    TransactionType,
)
from google.cloud.spanner_v1.instance import Instance

_LOGGER = logging.getLogger(__name__)

_SIMPLE_CLIENT_OPTION_FIELDS = frozenset(
    ("api_endpoint", "universe_domain", "quota_project_id")
)

_SUPPORTED_DATABASE_KWARGS = frozenset(("pool", "database_role", "logger"))
_SUPPORTED_SERVICE_ACCOUNT_KWARGS = frozenset(
    ("project", "client_info", "route_to_leader_enabled", "client_options")
)
_SUPPORTED_CLIENT_KWARGS = frozenset(
    (
        "project",
        "credentials",
        "client_info",
        "route_to_leader_enabled",
        "client_options",
        "use_plain_text",
        "ca_certificate",
        "client_certificate",
        "client_key",
        "instance_type",
    )
)

_DatabaseKey = Tuple[str, str, Optional[str]]

_DEFAULT_IDLE_TIMEOUT_SECONDS = 300.0
_DEFAULT_MAX_CACHED_CLIENTS = 16
_DEFAULT_MAX_CACHED_DATABASES = 64


def _hash_environment() -> bytes:
    """Return a SHA-256 digest of the current process environment.

    Hashing the full environment ensures runtime ``os.environ`` changes to any
    auth, proxy, TLS, or client setting isolate cache entries without
    maintaining a fragile allowlist or storing secret values in plaintext.
    """
    hasher = hashlib.sha256()
    for name in sorted(os.environ):
        value = os.environ.get(name)
        if value is None:
            continue
        encoded_name = name.encode("utf-8", errors="surrogateescape")
        encoded_value = value.encode("utf-8", errors="surrogateescape")
        hasher.update(f"{len(encoded_name)}:{len(encoded_value)}:".encode("ascii"))
        hasher.update(encoded_name)
        hasher.update(encoded_value)
    return hasher.digest()


@dataclass(frozen=True, slots=True)
class _SimpleClientOptions:
    """Hashable subset of simple string-only ClientOptions fields."""

    api_endpoint: Optional[str] = None
    universe_domain: Optional[str] = None
    quota_project_id: Optional[str] = None

    def to_client_options(self) -> ClientOptions:
        """Return a fresh ClientOptions copy detached from caller objects."""
        return ClientOptions(
            api_endpoint=self.api_endpoint,
            universe_domain=self.universe_domain,
            quota_project_id=self.quota_project_id,
        )


@dataclass(frozen=True, slots=True)
class _ClientAuthOptions:
    """Validated auth and transport fields for a cacheable Client."""

    credentials_kind: str
    credentials_path: Optional[str] = None
    instance_type: Optional[str] = None
    use_plain_text: bool = False


@dataclass(frozen=True, slots=True)
class _ClientKey:
    """Hashable cache key identifying a reusable Spanner Client configuration."""

    project: Optional[str]
    credentials_kind: str
    credentials_path: Optional[str]
    user_agent: str
    route_to_leader_enabled: bool
    client_options: _SimpleClientOptions
    instance_type: Optional[str]
    use_plain_text: bool
    working_directory: str
    environment_digest: bytes


def _multiplexed_sessions_enabled() -> bool:
    """Return True when multiplexed sessions are enabled for all operations."""
    return all(
        DatabaseSessionsManager._use_multiplexed(transaction_type)
        for transaction_type in TransactionType
    )


def _extract_simple_client_options(
    client_options: Optional[Union[ClientOptions, Dict[str, Any]]],
) -> Optional[_SimpleClientOptions]:
    """Return simple string-only ClientOptions, or None to skip caching."""
    if client_options is None:
        return _SimpleClientOptions()

    client_options_type = type(client_options)
    if client_options_type is dict:
        is_dict = True
        options = client_options
    elif client_options_type is ClientOptions:
        is_dict = False
        options = vars(client_options)
    else:
        return None

    for field_name, field_value in options.items():
        if field_name not in _SIMPLE_CLIENT_OPTION_FIELDS:
            if is_dict or field_value is not None:
                return None
        elif field_value is not None and type(field_value) is not str:
            return None

    return _SimpleClientOptions(
        api_endpoint=options.get("api_endpoint"),
        universe_domain=options.get("universe_domain"),
        quota_project_id=options.get("quota_project_id"),
    )


def _extract_service_account_auth_options(
    service_account_json_path: Any,
) -> Optional[_ClientAuthOptions]:
    """Return auth options for a service-account JSON path, or None."""
    if type(service_account_json_path) is not str:
        return None
    return _ClientAuthOptions(
        credentials_kind="service_account_file",
        credentials_path=service_account_json_path,
    )


def _extract_standard_auth_options(
    client_kwargs: Dict[str, Any],
    raw_client_options: Any,
) -> Optional[_ClientAuthOptions]:
    """Return auth and transport options for standard Client kwargs, or None."""
    if any(
        client_kwargs[option] is not None
        for option in ("ca_certificate", "client_certificate", "client_key")
    ):
        return None

    credentials = client_kwargs["credentials"]
    if type(credentials) is AnonymousCredentials:
        # Client.__init__ raises AttributeError when AnonymousCredentials
        # is combined with None or empty-dict client_options outside the
        # emulator; skip caching so invalid calls still fail consistently.
        if not os.environ.get("SPANNER_EMULATOR_HOST") and (
            raw_client_options is None
            or (type(raw_client_options) is dict and not raw_client_options)
        ):
            return None
        credentials_kind = "anonymous"
    elif credentials is None:
        credentials_kind = "default"
    else:
        return None

    instance_type = client_kwargs["instance_type"]
    if instance_type is not None and type(instance_type) is not str:
        return None
    use_plain_text = client_kwargs["use_plain_text"]
    if type(use_plain_text) is not bool:
        return None

    return _ClientAuthOptions(
        credentials_kind=credentials_kind,
        instance_type=instance_type,
        use_plain_text=use_plain_text,
    )


def _build_client_key(
    *,
    client_class: Any,
    instance_id: Any,
    database_id: Any,
    client_kwargs: Dict[str, Any],
    database_kwargs: Dict[str, Any],
    service_account_json_path: Optional[str] = None,
) -> Optional[_ClientKey]:
    """Return a cache key for eligible configurations, or None to skip caching.

    Only multiplexed sessions support caching; any session pool usage (an
    explicit ``pool`` argument or multiplexed sessions disabled) returns
    ``None``. Unrecognized kwargs, custom loggers, custom credential objects,
    TLS certificates, non-simple ``client_options``, and non-standard
    ``Client`` classes also return ``None`` so the caller falls back to
    uncached creation. Additional options may become cache-eligible in future
    versions.
    """
    if client_class is not Client:
        return None
    if not _multiplexed_sessions_enabled():
        return None
    if database_kwargs.keys() != _SUPPORTED_DATABASE_KWARGS:
        return None
    if database_kwargs["pool"] is not None or database_kwargs["logger"] is not None:
        return None

    database_role = database_kwargs["database_role"]
    if type(instance_id) is not str:
        return None
    if database_id is not None and type(database_id) is not str:
        return None
    if database_role is not None and type(database_role) is not str:
        return None

    expected_client_kwargs = (
        _SUPPORTED_SERVICE_ACCOUNT_KWARGS
        if service_account_json_path is not None
        else _SUPPORTED_CLIENT_KWARGS
    )
    if client_kwargs.keys() != expected_client_kwargs:
        return None

    project = client_kwargs["project"]
    if project is not None and type(project) is not str:
        return None

    route_to_leader_enabled = client_kwargs["route_to_leader_enabled"]
    if type(route_to_leader_enabled) is not bool:
        return None

    client_info = client_kwargs["client_info"]
    if type(client_info) is not ClientInfo or type(client_info.user_agent) is not str:
        return None

    raw_client_options = client_kwargs["client_options"]
    simple_client_options = _extract_simple_client_options(raw_client_options)
    if simple_client_options is None:
        return None

    auth_options = (
        _extract_service_account_auth_options(service_account_json_path)
        if service_account_json_path is not None
        else _extract_standard_auth_options(client_kwargs, raw_client_options)
    )
    if auth_options is None:
        return None

    try:
        working_directory = os.getcwd()
    except OSError:
        return None

    return _ClientKey(
        project=project,
        credentials_kind=auth_options.credentials_kind,
        credentials_path=auth_options.credentials_path,
        user_agent=client_info.to_user_agent(),
        route_to_leader_enabled=route_to_leader_enabled,
        client_options=simple_client_options,
        instance_type=auth_options.instance_type,
        use_plain_text=auth_options.use_plain_text,
        working_directory=working_directory,
        environment_digest=_hash_environment(),
    )


@dataclass(slots=True)
class _DatabaseEntry:
    """Cached Instance and Database handle with active-connection tracking."""

    instance: Instance
    database: Database
    active_connections: int = 0
    idle_since: Optional[float] = None


@dataclass(slots=True)
class _CacheEntry:
    """Cached Client and its Database handles with active-connection tracking."""

    client: Client
    databases: Dict[_DatabaseKey, _DatabaseEntry] = field(default_factory=dict)
    active_connections: int = 0
    idle_since: Optional[float] = None


@dataclass(slots=True)
class _CacheLease:
    """Active checkout from ``_ClientCache`` that releases on close or GC."""

    instance: Instance
    database: Optional[Database]
    _cache: Optional[_ClientCache]
    _client_key: Optional[_ClientKey]
    _entry: Optional[_CacheEntry]
    _database_entry: Optional[_DatabaseEntry]

    def release(self) -> None:
        """Release this checkout at most once, marking entries idle if unused."""
        cache = self._cache
        if cache is None:
            return
        cache._release_lease(self)


@dataclass(frozen=True, slots=True)
class _SlotLookupResult:
    """Outcome of looking up or claiming a cache slot."""

    lease: Optional[_CacheLease] = None
    created_event: Optional[threading.Event] = None
    wait_event: Optional[threading.Event] = None
    cache_full: bool = False


@dataclass(slots=True)
class _Evictions:
    """Evicted handles collected under ``_ClientCache._lock`` for lock-free teardown."""

    entries: List[_CacheEntry] = field(default_factory=list)
    databases: List[Database] = field(default_factory=list)

    def __bool__(self) -> bool:
        return bool(self.entries or self.databases)


def _close_quietly(target: Any, label: str) -> None:
    """Invoke ``target.close()`` if present, logging errors."""
    method = getattr(target, "close", None)
    if callable(method):
        try:
            method()
        except Exception:
            _LOGGER.debug(
                "Failed to close %s during client cache cleanup",
                label,
                exc_info=True,
            )


def _close_api_transport(api_client: Any) -> None:
    """Close the transport on an already-initialized GAPIC client, if present."""
    if api_client is None:
        return
    transport = getattr(api_client, "_transport", None)
    if transport is None:
        transport = getattr(api_client, "transport", None)
    if transport is not None:
        _close_quietly(transport, "Spanner API transport")


def _close_database(database: Database) -> None:
    """Close a Spanner database's session manager and transport."""
    _close_quietly(database, "Spanner database")
    _close_api_transport(getattr(database, "_spanner_api", None))


def _close_client_resources(
    client: Client, database: Optional[Database] = None
) -> None:
    """Close an owned database's resources, then admin transports and client."""
    if database is not None:
        _close_database(database)
    _close_api_transport(getattr(client, "_database_admin_api", None))
    _close_api_transport(getattr(client, "_instance_admin_api", None))
    _close_quietly(client, "Spanner client")


def _close_entry(entry: _CacheEntry) -> None:
    """Close all cached databases, then admin transports and client."""
    cached_databases = list(entry.databases.values())
    entry.databases.clear()
    for database_entry in cached_databases:
        _close_database(database_entry.database)
    _close_client_resources(entry.client)


def _close_evicted(evictions: _Evictions) -> None:
    """Close evicted database and client entries outside the cache lock."""
    for database in evictions.databases:
        _close_database(database)
    for entry in evictions.entries:
        _close_entry(entry)


class _ClientCache:
    """Thread-safe process-wide cache for Spanner Client and Database handles.

    Active connections are tracked per cached client and per cached database.
    When an entry's active connections drop to zero, it is marked idle and
    becomes eligible for eviction on subsequent ``acquire()`` calls once it has
    been idle for at least ``idle_timeout`` seconds; reconnecting to that same
    handle first reuses it instead of evicting it. Non-expired idle entries
    are intentionally not LRU-evicted at capacity so rotating workloads above
    the cap do not thrash channels; if the cache is still full after evicting
    expired entries, ``acquire()`` returns ``None`` so the caller falls back to
    uncached creation. Eviction runs lazily during ``acquire()`` so the cache
    does not spawn a background thread.
    """

    def __init__(
        self,
        *,
        register_process_hooks: bool = False,
        idle_timeout: float = _DEFAULT_IDLE_TIMEOUT_SECONDS,
        max_clients: int = _DEFAULT_MAX_CACHED_CLIENTS,
        max_databases: int = _DEFAULT_MAX_CACHED_DATABASES,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._register_process_hooks = register_process_hooks
        self._hooks_registered = False
        self._idle_timeout = idle_timeout
        self._max_clients = max_clients
        self._max_databases = max_databases
        self._clock = clock
        # Use a reentrant lock so GC-triggered weakref finalizers releasing an
        # unclosed connection while the same thread holds the lock cannot
        # self-deadlock.
        self._lock = threading.RLock()
        self._entries: Dict[_ClientKey, _CacheEntry] = {}
        self._in_flight: Dict[_ClientKey, threading.Event] = {}

    def _ensure_hooks_registered_locked(self) -> None:
        if not self._register_process_hooks or self._hooks_registered:
            return
        atexit.register(self.close)
        if hasattr(os, "register_at_fork"):
            os.register_at_fork(after_in_child=self._reset_after_fork)
        self._hooks_registered = True

    def _reset_after_fork(self) -> None:
        """Drop inherited entries in a forked child without touching parent channels."""
        self._lock = threading.RLock()
        self._entries = {}
        self._in_flight = {}

    def _total_databases_locked(self) -> int:
        return sum(len(entry.databases) for entry in self._entries.values())

    def _checkout_from_entry_locked(
        self,
        client_key: _ClientKey,
        entry: _CacheEntry,
        instance_id: str,
        database_id: Optional[str],
        database_kwargs: Dict[str, Any],
    ) -> _CacheLease:
        if not database_id:
            instance = entry.client.instance(instance_id)
            entry.active_connections += 1
            entry.idle_since = None
            return _CacheLease(
                instance=instance,
                database=None,
                _cache=self,
                _client_key=client_key,
                _entry=entry,
                _database_entry=None,
            )

        database_key: _DatabaseKey = (
            instance_id,
            database_id,
            database_kwargs["database_role"],
        )
        database_entry = entry.databases.get(database_key)
        if database_entry is None:
            instance = entry.client.instance(instance_id)
            database = instance.database(database_id, **database_kwargs)
            database_entry = _DatabaseEntry(
                instance=instance, database=database, active_connections=1
            )
            entry.databases[database_key] = database_entry
        else:
            database_entry.active_connections += 1
            database_entry.idle_since = None

        entry.active_connections += 1
        entry.idle_since = None
        return _CacheLease(
            instance=database_entry.instance,
            database=database_entry.database,
            _cache=self,
            _client_key=client_key,
            _entry=entry,
            _database_entry=database_entry,
        )

    def _release_lease(self, lease: _CacheLease) -> None:
        """Decrement active counts for a released lease and record idle timestamps."""
        with self._lock:
            if lease._cache is None:
                return
            client_key = lease._client_key
            entry = lease._entry
            database_entry = lease._database_entry
            lease._cache = None
            lease._client_key = None
            lease._entry = None
            lease._database_entry = None

            if self._entries.get(client_key) is not entry:
                return

            idle_database_entry: Optional[_DatabaseEntry] = None
            if database_entry is not None:
                database_entry.active_connections -= 1
                if database_entry.active_connections == 0:
                    idle_database_entry = database_entry

            entry.active_connections -= 1
            entry_became_idle = entry.active_connections == 0

            if idle_database_entry is not None or entry_became_idle:
                now = self._clock()
                if idle_database_entry is not None:
                    idle_database_entry.idle_since = now
                if entry_became_idle:
                    entry.idle_since = now

    def _collect_expired_databases_locked(
        self,
        now: float,
        evictions: _Evictions,
        *,
        protected_key: Optional[_ClientKey] = None,
        protected_database_key: Optional[_DatabaseKey] = None,
    ) -> None:
        """Pop expired idle databases across surviving clients into ``evictions``."""
        expired_databases: List[Tuple[_CacheEntry, _DatabaseKey]] = []
        for client_key, entry in self._entries.items():
            for database_key, database_entry in entry.databases.items():
                if (
                    client_key == protected_key
                    and database_key == protected_database_key
                ):
                    continue
                if (
                    database_entry.idle_since is not None
                    and now - database_entry.idle_since >= self._idle_timeout
                ):
                    expired_databases.append((entry, database_key))

        for entry, database_key in expired_databases:
            evictions.databases.append(entry.databases.pop(database_key).database)

    def _collect_evictions_locked(
        self,
        evictions: _Evictions,
        *,
        protected_key: Optional[_ClientKey] = None,
        protected_database_key: Optional[_DatabaseKey] = None,
    ) -> None:
        """Pop expired idle clients and databases into ``evictions``.

        Only entries with zero active connections (``idle_since is not None``)
        that have been idle for at least ``self._idle_timeout`` seconds are
        evicted.
        """
        if not self._entries:
            return
        now = self._clock()
        expired_client_keys = [
            client_key
            for client_key, entry in self._entries.items()
            if client_key != protected_key
            and entry.idle_since is not None
            and now - entry.idle_since >= self._idle_timeout
        ]
        for client_key in expired_client_keys:
            evictions.entries.append(self._entries.pop(client_key))

        self._collect_expired_databases_locked(
            now,
            evictions,
            protected_key=protected_key,
            protected_database_key=protected_database_key,
        )

    def _is_at_database_cap_locked(self) -> bool:
        return (
            self._total_databases_locked() + len(self._in_flight) >= self._max_databases
        )

    def _checkout_existing_entry_locked(
        self,
        client_key: _ClientKey,
        entry: _CacheEntry,
        instance_id: str,
        database_id: Optional[str],
        database_kwargs: Dict[str, Any],
        evictions: _Evictions,
    ) -> Optional[_CacheLease]:
        """Check out from an existing entry, or return ``None`` if at database cap."""
        database_key: Optional[_DatabaseKey] = (
            (instance_id, database_id, database_kwargs["database_role"])
            if database_id
            else None
        )
        self._collect_evictions_locked(
            evictions,
            protected_key=client_key,
            protected_database_key=database_key,
        )
        if (
            database_key is not None
            and database_key not in entry.databases
            and self._is_at_database_cap_locked()
        ):
            return None
        return self._checkout_from_entry_locked(
            client_key, entry, instance_id, database_id, database_kwargs
        )

    def _is_at_capacity_locked(self, *, has_database: bool) -> bool:
        at_client_cap = len(self._entries) + len(self._in_flight) >= self._max_clients
        return at_client_cap or (has_database and self._is_at_database_cap_locked())

    def _claim_new_entry_slot_locked(
        self,
        client_key: _ClientKey,
        has_database: bool,
        evictions: _Evictions,
    ) -> _SlotLookupResult:
        """Claim single-flight creation for ``client_key``, wait, or signal cap full."""
        existing_event = self._in_flight.get(client_key)
        if existing_event is not None:
            return _SlotLookupResult(wait_event=existing_event)

        if self._is_at_capacity_locked(has_database=has_database):
            self._collect_evictions_locked(evictions)
            if self._is_at_capacity_locked(has_database=has_database):
                return _SlotLookupResult(cache_full=True)

        created_event = threading.Event()
        self._in_flight[client_key] = created_event
        return _SlotLookupResult(created_event=created_event)

    def _close_evicted_or_rollback(
        self,
        evictions: _Evictions,
        *,
        lease: Optional[_CacheLease] = None,
        client_key: Optional[_ClientKey] = None,
        created_event: Optional[threading.Event] = None,
    ) -> None:
        """Close evicted handles outside ``self._lock``, rolling back on interruption."""
        if not evictions:
            return
        try:
            _close_evicted(evictions)
        except BaseException:
            if lease is not None:
                lease.release()
            if client_key is not None and created_event is not None:
                self._release_in_flight(client_key, created_event)
            raise

    def _lookup_or_claim_slot(
        self,
        client_key: _ClientKey,
        instance_id: str,
        database_id: Optional[str],
        database_kwargs: Dict[str, Any],
    ) -> _SlotLookupResult:
        """Look up a cached entry, claim creation for ``client_key``, or wait."""
        evictions = _Evictions()
        result = _SlotLookupResult(cache_full=True)

        try:
            with self._lock:
                self._ensure_hooks_registered_locked()
                entry = self._entries.get(client_key)
                if entry is not None:
                    lease = self._checkout_existing_entry_locked(
                        client_key,
                        entry,
                        instance_id,
                        database_id,
                        database_kwargs,
                        evictions,
                    )
                    if lease is not None:
                        result = _SlotLookupResult(lease=lease)
                else:
                    result = self._claim_new_entry_slot_locked(
                        client_key, bool(database_id), evictions
                    )
        finally:
            self._close_evicted_or_rollback(
                evictions,
                lease=result.lease,
                client_key=client_key,
                created_event=result.created_event,
            )

        if result.wait_event is not None:
            result.wait_event.wait()
        return result

    def _release_in_flight(
        self, client_key: _ClientKey, in_flight_event: threading.Event
    ) -> None:
        """Remove ``in_flight_event`` if still active and wake waiting threads."""
        with self._lock:
            if self._in_flight.get(client_key) is in_flight_event:
                self._in_flight.pop(client_key, None)
        in_flight_event.set()

    def _publish_entry(
        self,
        *,
        client_key: _ClientKey,
        client: Client,
        in_flight_event: threading.Event,
        instance_id: str,
        database_id: Optional[str],
        database_kwargs: Dict[str, Any],
    ) -> Optional[_CacheLease]:
        """Store a newly created client and check out its handle if still current.

        Returns ``None`` if a concurrent ``close()`` invalidated this flight.
        """
        entry = _CacheEntry(client=client)
        lease: Optional[_CacheLease] = None
        evictions = _Evictions()
        try:
            with self._lock:
                if self._in_flight.get(client_key) is in_flight_event:
                    self._collect_evictions_locked(evictions)
                    lease = self._checkout_from_entry_locked(
                        client_key, entry, instance_id, database_id, database_kwargs
                    )
                    self._in_flight.pop(client_key, None)
                    self._entries[client_key] = entry
        except BaseException:
            self._release_in_flight(client_key, in_flight_event)
            _close_entry(entry)
            raise
        finally:
            in_flight_event.set()
            self._close_evicted_or_rollback(evictions, lease=lease)

        if lease is not None:
            return lease
        _close_entry(entry)
        return None

    def acquire(
        self,
        *,
        client_key: _ClientKey,
        client_creator: Callable[[], Client],
        instance_id: str,
        database_id: Optional[str],
        database_kwargs: Dict[str, Any],
    ) -> Optional[_CacheLease]:
        """Return a leased cached handle for ``client_key``, or ``None`` if full.

        Uses per-key single-flight coordination so ``client_creator()`` runs
        without holding ``self._lock``. Concurrent cache hits for other keys
        and ``close()`` calls do not block behind a slow cold-start miss.
        """
        while True:
            slot = self._lookup_or_claim_slot(
                client_key, instance_id, database_id, database_kwargs
            )
            if slot.lease is not None:
                return slot.lease
            if slot.cache_full:
                return None
            if slot.created_event is None:
                continue

            try:
                client = client_creator()
            except BaseException:
                self._release_in_flight(client_key, slot.created_event)
                raise

            published_lease = self._publish_entry(
                client_key=client_key,
                client=client,
                in_flight_event=slot.created_event,
                instance_id=instance_id,
                database_id=database_id,
                database_kwargs=database_kwargs,
            )
            if published_lease is not None:
                return published_lease

    def close(self) -> None:
        """Close and remove all cached Spanner clients and databases."""
        with self._lock:
            entries_to_close = list(self._entries.values())
            self._entries.clear()
            in_flight_events = list(self._in_flight.values())
            self._in_flight.clear()

        for in_flight_event in in_flight_events:
            in_flight_event.set()
        for entry in entries_to_close:
            _close_entry(entry)


_DEFAULT_CLIENT_CACHE = _ClientCache(register_process_hooks=True)


def close_client_cache() -> None:
    """Close and release all cached Spanner clients and databases managed by DB-API.

    See :func:`~google.cloud.spanner_dbapi.connect` for details on which
    connections share cached ``Client`` and ``Database`` handles. Idle
    handles are evicted automatically on later cached ``connect()`` calls, and
    any remaining handles are closed on interpreter exit. Call this function to
    release cached handles immediately; subsequent ``connect()`` calls create
    fresh handles on demand.

    .. warning::

        Calling this function immediately closes the underlying gRPC channels
        and session managers for all cached clients and databases, which will
        cause any open connections using them to fail. Close all open
        connections before calling ``close_client_cache()``.
    """
    _DEFAULT_CLIENT_CACHE.close()
