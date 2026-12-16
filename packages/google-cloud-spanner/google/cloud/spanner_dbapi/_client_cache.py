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
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Tuple, Union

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
class _CacheEntry:
    """Cached Client and its Database handles."""

    client: Client
    databases: Dict[_DatabaseKey, Tuple[Instance, Database]] = field(
        default_factory=dict
    )


def _close_quietly(target: Any, label: str, method_name: str = "close") -> None:
    """Invoke ``getattr(target, method_name)()`` if present, logging errors."""
    method = getattr(target, method_name, None)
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


def _close_entry(entry: _CacheEntry) -> None:
    """Close all cached databases (session maintenance threads, pools, and transports), then client."""
    cached_databases = list(entry.databases.values())
    entry.databases.clear()
    for _, database in cached_databases:
        _close_quietly(
            getattr(database, "_pool", None),
            "cached Spanner session pool",
            method_name="clear",
        )
        _close_quietly(database, "cached Spanner database")
        _close_api_transport(getattr(database, "_spanner_api", None))
    _close_api_transport(getattr(entry.client, "_database_admin_api", None))
    _close_api_transport(getattr(entry.client, "_instance_admin_api", None))
    _close_quietly(entry.client, "cached Spanner client")


class _ClientCache:
    """Thread-safe process-wide cache for Spanner Client and Database handles."""

    def __init__(self, *, register_process_hooks: bool = False) -> None:
        self._register_process_hooks = register_process_hooks
        self._hooks_registered = False
        self._lock = threading.Lock()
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
        self._lock = threading.Lock()
        self._entries = {}
        self._in_flight = {}

    @staticmethod
    def _get_or_create_database_locked(
        entry: _CacheEntry,
        instance_id: str,
        database_id: Optional[str],
        database_kwargs: Dict[str, Any],
    ) -> Tuple[Instance, Optional[Database]]:
        if not database_id:
            return entry.client.instance(instance_id), None
        database_key: _DatabaseKey = (
            instance_id,
            database_id,
            database_kwargs["database_role"],
        )
        cached = entry.databases.get(database_key)
        if cached is None:
            instance = entry.client.instance(instance_id)
            database = instance.database(database_id, **database_kwargs)
            cached = (instance, database)
            entry.databases[database_key] = cached
        return cached

    def _lookup_or_claim_slot(
        self,
        client_key: _ClientKey,
        instance_id: str,
        database_id: Optional[str],
        database_kwargs: Dict[str, Any],
    ) -> Tuple[
        Optional[threading.Event], Optional[Tuple[Instance, Optional[Database]]]
    ]:
        """Look up a cached entry, claim creation for ``client_key``, or wait.

        Returns ``(None, result)`` on a cache hit, ``(event, None)`` when the
        caller owns creating the client, or ``(None, None)`` after waiting for
        another thread's in-flight creation to finish.
        """
        with self._lock:
            self._ensure_hooks_registered_locked()
            entry = self._entries.get(client_key)
            if entry is not None:
                return None, self._get_or_create_database_locked(
                    entry, instance_id, database_id, database_kwargs
                )
            existing_event = self._in_flight.get(client_key)
            if existing_event is None:
                created_event = threading.Event()
                self._in_flight[client_key] = created_event
                return created_event, None

        existing_event.wait()
        return None, None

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
    ) -> Optional[Tuple[Instance, Optional[Database]]]:
        """Store a newly created client and resolve its database if still current.

        Returns ``None`` if a concurrent ``close()`` invalidated this flight.
        """
        entry = _CacheEntry(client=client)
        is_current = False
        try:
            with self._lock:
                is_current = self._in_flight.get(client_key) is in_flight_event
                if is_current:
                    result = self._get_or_create_database_locked(
                        entry, instance_id, database_id, database_kwargs
                    )
                    self._entries[client_key] = entry
                    self._in_flight.pop(client_key, None)
        except BaseException:
            self._release_in_flight(client_key, in_flight_event)
            _close_entry(entry)
            raise
        finally:
            in_flight_event.set()

        if is_current:
            return result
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
    ) -> Tuple[Instance, Optional[Database]]:
        """Return a cached ``(instance, database)`` pair for ``client_key``.

        Uses per-key single-flight coordination so ``client_creator()`` runs
        without holding ``self._lock``. Concurrent cache hits for other keys
        and ``close()`` calls do not block behind a slow cold-start miss.
        """
        while True:
            in_flight_event, cached_result = self._lookup_or_claim_slot(
                client_key, instance_id, database_id, database_kwargs
            )
            if cached_result is not None:
                return cached_result
            if in_flight_event is None:
                continue

            try:
                client = client_creator()
            except BaseException:
                self._release_in_flight(client_key, in_flight_event)
                raise

            published_result = self._publish_entry(
                client_key=client_key,
                client=client,
                in_flight_event=in_flight_event,
                instance_id=instance_id,
                database_id=database_id,
                database_kwargs=database_kwargs,
            )
            if published_result is not None:
                return published_result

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
    connections share cached ``Client`` and ``Database`` handles. Cached
    handles remain open until this function is called or the interpreter exits;
    subsequent calls to ``connect()`` create fresh cached handles on demand.

    .. warning::

        Calling this function immediately closes the underlying gRPC channels
        and session managers for all cached clients and databases, which will
        cause any open connections using them to fail. Close all open
        connections before calling ``close_client_cache()``.
    """
    _DEFAULT_CLIENT_CACHE.close()
