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

"""Unit tests for the internal DB-API Client and Database cache."""

from __future__ import annotations

import gc
import inspect
import logging
import os
import threading
import unittest
import warnings
import weakref
from types import SimpleNamespace
from unittest import mock

from google.api_core.client_options import ClientOptions
from google.api_core.gapic_v1.client_info import ClientInfo
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_dbapi import (
    _client_cache,
    close_client_cache,
    connect,
)
from google.cloud.spanner_dbapi import (
    connection as connection_module,
)
from google.cloud.spanner_dbapi._client_cache import (
    _DEFAULT_CLIENT_CACHE,
    _build_client_key,
    _CacheEntry,
    _ClientCache,
    _close_entry,
    _DatabaseEntry,
    _extract_simple_client_options,
    _SimpleClientOptions,
)
from google.cloud.spanner_dbapi.connection import Connection
from google.cloud.spanner_v1.client import Client as SpannerClient
from tests._builders import build_scoped_credentials


class _FakeTransport:
    def __init__(self, events, name, *, fail_on_close=False):
        self._events = events
        self._name = name
        self._fail_on_close = fail_on_close

    def close(self):
        self._events.append(f"{self._name}.close")
        if self._fail_on_close:
            raise RuntimeError(f"{self._name} close failed")


class _FakeApiClient:
    def __init__(self, transport, *, public_attr=False):
        if public_attr:
            self.transport = transport
        else:
            self._transport = transport


class _FakeDatabase:
    def __init__(
        self,
        database_id,
        instance,
        events,
        *,
        database_role=None,
        fail_on_close=False,
        with_spanner_api=True,
    ):
        self.database_id = database_id
        self._instance = instance
        self._events = events
        self._database_role = database_role
        self._fail_on_close = fail_on_close
        self._spanner_api = (
            _FakeApiClient(_FakeTransport(events, f"{database_id}.spanner_transport"))
            if with_spanner_api
            else None
        )

    @property
    def spanner_api(self):
        raise AssertionError("Lazy spanner_api property must not be invoked")

    def close(self):
        self._events.append(f"{self.database_id}.close")
        if self._fail_on_close:
            raise RuntimeError(f"{self.database_id} close failed")


class _FakeInstance:
    def __init__(self, instance_id, client, events, *, database_creator=None):
        self.instance_id = instance_id
        self._client = client
        self._events = events
        self._database_creator = database_creator

    def database(self, database_id, **kwargs):
        if self._database_creator is not None:
            return self._database_creator(self, database_id, **kwargs)
        return _FakeDatabase(
            database_id,
            self,
            self._events,
            database_role=kwargs.get("database_role"),
        )


class _FakeClient:
    def __init__(
        self,
        events,
        name="client",
        *,
        fail_on_close=False,
        with_admin_apis=True,
        database_creator=None,
    ):
        self._events = events
        self._name = name
        self._fail_on_close = fail_on_close
        self._database_creator = database_creator
        self._database_admin_api = (
            _FakeApiClient(_FakeTransport(events, f"{name}.database_admin_transport"))
            if with_admin_apis
            else None
        )
        self._instance_admin_api = (
            _FakeApiClient(
                _FakeTransport(events, f"{name}.instance_admin_transport"),
                public_attr=True,
            )
            if with_admin_apis
            else None
        )

    @property
    def database_admin_api(self):
        raise AssertionError("Lazy database_admin_api property must not be invoked")

    @property
    def instance_admin_api(self):
        raise AssertionError("Lazy instance_admin_api property must not be invoked")

    def instance(self, instance_id):
        return _FakeInstance(
            instance_id, self, self._events, database_creator=self._database_creator
        )

    def close(self):
        self._events.append(f"{self._name}.close")
        if self._fail_on_close:
            raise RuntimeError(f"{self._name} close failed")


class _InterruptingCloseClient(_FakeClient):
    def close(self):
        super().close()
        raise KeyboardInterrupt("eviction interrupted")


class _CustomAnonymousCredentials(AnonymousCredentials):
    pass


class _CustomClientOptions(ClientOptions):
    @property
    def api_key(self):
        return "secret-from-property"

    @api_key.setter
    def api_key(self, _value):
        pass


class _CustomOptionsDict(dict):
    pass


class _UnhashableString(str):
    __hash__ = None


class _CustomClientInfo(ClientInfo):
    pass


def _make_client_kwargs(**overrides):
    kwargs = {
        "project": "test-project",
        "credentials": None,
        "client_info": ClientInfo(user_agent="test-agent"),
        "route_to_leader_enabled": True,
        "client_options": None,
        "use_plain_text": False,
        "ca_certificate": None,
        "client_certificate": None,
        "client_key": None,
        "instance_type": None,
    }
    kwargs.update(overrides)
    return kwargs


def _make_service_account_kwargs(**overrides):
    kwargs = {
        "project": "test-project",
        "client_info": ClientInfo(user_agent="test-agent"),
        "route_to_leader_enabled": True,
        "client_options": None,
    }
    kwargs.update(overrides)
    return kwargs


def _make_database_kwargs(**overrides):
    kwargs = {
        "pool": None,
        "database_role": None,
        "logger": None,
    }
    kwargs.update(overrides)
    return kwargs


def _build_key(
    *,
    client_class=SpannerClient,
    instance_id="test-instance",
    database_id="test-database",
    client_kwargs=None,
    database_kwargs=None,
    service_account_json_path=None,
):
    if client_kwargs is None:
        client_kwargs = (
            _make_service_account_kwargs()
            if service_account_json_path is not None
            else _make_client_kwargs()
        )
    if database_kwargs is None:
        database_kwargs = _make_database_kwargs()
    return _build_client_key(
        client_class=client_class,
        instance_id=instance_id,
        database_id=database_id,
        client_kwargs=client_kwargs,
        database_kwargs=database_kwargs,
        service_account_json_path=service_account_json_path,
    )


class TestClientKeyAllowList(unittest.TestCase):
    def test_connect_parameters_accounted_for(self):
        # Every parameter on connect() must be explicitly classified here so
        # newly added Client/Database options fail tests instead of silently
        # drifting from the cache key.
        accounted_connect_params = frozenset(
            (
                "project",
                "credentials",
                "user_agent",
                "route_to_leader_enabled",
                "client_options",
                "experimental_host",
                "use_plain_text",
                "ca_certificate",
                "client_certificate",
                "client_key",
                "instance_type",
                "username",
                "password",
                "pool",
                "database_role",
                "instance_id",
                "database_id",
                "client",
                "data_boost_enabled",
                "auto_partition_mode",
                "timeout",
                "kwargs",
            )
        )
        self.assertEqual(
            set(inspect.signature(connect).parameters),
            accounted_connect_params,
            "connect() parameters changed; update DB-API client cache handling "
            "and this test.",
        )

    def test_extract_simple_client_options(self):
        self.assertEqual(_extract_simple_client_options(None), _SimpleClientOptions())
        self.assertEqual(_extract_simple_client_options({}), _SimpleClientOptions())
        # Asserting a default ClientOptions() extracts cleanly catches any
        # upstream field added with a non-None default without breaking on
        # harmless None-defaulted additions.
        self.assertEqual(
            _extract_simple_client_options(ClientOptions()), _SimpleClientOptions()
        )

        dict_options = _extract_simple_client_options(
            {
                "api_endpoint": "spanner.example.com:443",
                "universe_domain": "example.com",
                "quota_project_id": "quota-project",
            }
        )
        object_options = _extract_simple_client_options(
            ClientOptions(
                api_endpoint="spanner.example.com:443",
                universe_domain="example.com",
                quota_project_id="quota-project",
            )
        )
        expected = _SimpleClientOptions(
            api_endpoint="spanner.example.com:443",
            universe_domain="example.com",
            quota_project_id="quota-project",
        )
        self.assertEqual(dict_options, expected)
        self.assertEqual(object_options, expected)

        copied_options = expected.to_client_options()
        self.assertIsInstance(copied_options, ClientOptions)
        self.assertEqual(copied_options.api_endpoint, "spanner.example.com:443")
        self.assertEqual(copied_options.universe_domain, "example.com")
        self.assertEqual(copied_options.quota_project_id, "quota-project")

        # Advanced options, subclasses, unknown keys, or non-str values skip cache.
        self.assertIsNone(_extract_simple_client_options({"api_key": "secret"}))
        self.assertIsNone(_extract_simple_client_options({"scopes": ["a"]}))
        self.assertIsNone(_extract_simple_client_options({"unknown": "x"}))
        self.assertIsNone(_extract_simple_client_options({"unknown": None}))
        self.assertIsNone(_extract_simple_client_options({"api_endpoint": 123}))
        self.assertIsNone(
            _extract_simple_client_options({"api_endpoint": _UnhashableString("host")})
        )
        self.assertIsNone(
            _extract_simple_client_options(ClientOptions(api_endpoint=123))
        )
        self.assertIsNone(
            _extract_simple_client_options(ClientOptions(api_key="secret"))
        )
        self.assertIsNone(
            _extract_simple_client_options(
                _CustomClientOptions(api_endpoint="spanner.example.com:443")
            )
        )
        self.assertIsNone(
            _extract_simple_client_options(
                _CustomOptionsDict(api_endpoint="spanner.example.com:443")
            )
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            credentials_file_options = ClientOptions(credentials_file="creds.json")
        self.assertIsNone(_extract_simple_client_options(credentials_file_options))

    def test_build_client_key_eligible_configurations(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            adc_key = _build_key()
            self.assertIsNotNone(adc_key)

            anonymous_key_1 = _build_key(
                client_kwargs=_make_client_kwargs(
                    credentials=AnonymousCredentials(),
                    client_options=ClientOptions(api_endpoint="localhost:9010"),
                )
            )
            anonymous_key_2 = _build_key(
                client_kwargs=_make_client_kwargs(
                    credentials=AnonymousCredentials(),
                    client_options={"api_endpoint": "localhost:9010"},
                )
            )
            self.assertEqual(anonymous_key_1, anonymous_key_2)
            self.assertNotEqual(anonymous_key_1, adc_key)

            # AnonymousCredentials without an endpoint or emulator skips cache
            # when client_options is None or empty dict (matching Client error).
            self.assertIsNone(
                _build_key(
                    client_kwargs=_make_client_kwargs(
                        credentials=AnonymousCredentials(), client_options=None
                    )
                )
            )
            self.assertIsNone(
                _build_key(
                    client_kwargs=_make_client_kwargs(
                        credentials=AnonymousCredentials(), client_options={}
                    )
                )
            )
            self.assertIsNotNone(
                _build_key(
                    client_kwargs=_make_client_kwargs(
                        credentials=AnonymousCredentials(),
                        client_options=ClientOptions(),
                    )
                )
            )
            with mock.patch.dict(
                os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}
            ):
                self.assertIsNotNone(
                    _build_key(
                        client_kwargs=_make_client_kwargs(
                            credentials=AnonymousCredentials(), client_options=None
                        )
                    )
                )

            # Service-account JSON paths use exact string equality (no path
            # normalization); working directory changes are isolated via
            # working_directory on _ClientKey.
            service_account_key_1 = _build_key(
                service_account_json_path="/keys/sa.json"
            )
            service_account_key_2 = _build_key(
                service_account_json_path="/keys/sa.json"
            )
            service_account_key_other = _build_key(
                service_account_json_path="/keys/sub/../sa.json"
            )
            self.assertEqual(service_account_key_1, service_account_key_2)
            self.assertNotEqual(service_account_key_1, service_account_key_other)

            relative_key_1 = _build_key(service_account_json_path="keys/sa.json")
            relative_key_2 = _build_key(service_account_json_path="keys/sa.json")
            relative_key_other = _build_key(
                service_account_json_path="keys/sub/../sa.json"
            )
            self.assertEqual(relative_key_1, relative_key_2)
            self.assertEqual(relative_key_1.credentials_path, "keys/sa.json")
            self.assertEqual(relative_key_1.working_directory, os.getcwd())
            self.assertNotEqual(relative_key_1, relative_key_other)

            with mock.patch.object(
                _client_cache,
                "os",
                SimpleNamespace(environ=os.environ, getcwd=lambda: "/dir_a"),
            ):
                dir_a_key = _build_key(service_account_json_path="keys/sa.json")
            with mock.patch.object(
                _client_cache,
                "os",
                SimpleNamespace(environ=os.environ, getcwd=lambda: "/dir_b"),
            ):
                dir_b_key = _build_key(service_account_json_path="keys/sa.json")
            self.assertNotEqual(dir_a_key, dir_b_key)

            with mock.patch.object(
                _client_cache,
                "os",
                SimpleNamespace(
                    environ=os.environ,
                    getcwd=mock.MagicMock(side_effect=FileNotFoundError("deleted cwd")),
                ),
            ):
                self.assertIsNone(_build_key())

            omni_plaintext_key = _build_key(
                client_kwargs=_make_client_kwargs(
                    project="default",
                    credentials=AnonymousCredentials(),
                    instance_type="omni",
                    use_plain_text=True,
                    client_options={"api_endpoint": "omni:15000"},
                )
            )
            self.assertIsNotNone(omni_plaintext_key)

    def test_build_client_key_env_isolation_hashing_and_multiplexed_vars(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            baseline_key = _build_key()
            self.assertIsNotNone(baseline_key)

            # Changing any environment variable isolates the cache key, and
            # values are hashed rather than stored in plaintext.
            for env_var in (
                "GOOGLE_APPLICATION_CREDENTIALS",
                "GOOGLE_CLOUD_PROJECT",
                "SPANNER_EMULATOR_HOST",
                "SPANNER_OPTIMIZER_VERSION",
                "SPANNER_OPTIMIZER_STATISTICS_PACKAGE",
                "AWS_SECRET_ACCESS_KEY",
                "GRPC_DEFAULT_SSL_ROOTS_FILE_PATH",
                "HTTP_PROXY",
                "CUSTOM_ENV_VAR",
            ):
                with self.subTest(env_var=env_var):
                    secret_value = f"super-secret-{env_var}"
                    with mock.patch.dict(os.environ, {env_var: secret_value}):
                        changed_key = _build_key()
                    self.assertNotEqual(baseline_key, changed_key)
                    self.assertNotIn(secret_value, repr(changed_key))

            # Empty environment values stay distinct from unset variables.
            with mock.patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": ""}):
                empty_env_key = _build_key()
            self.assertNotEqual(baseline_key, empty_env_key)

            # Length-prefixed framing avoids boundary collisions between names
            # and values.
            with mock.patch.dict(os.environ, {"AB": "C"}):
                boundary_key_1 = _build_key()
            with mock.patch.dict(os.environ, {"A": "BC"}):
                boundary_key_2 = _build_key()
            self.assertNotEqual(boundary_key_1, boundary_key_2)

            # Keys deleted concurrently while iterating os.environ are skipped cleanly.
            class _DisappearingEnviron:
                def __iter__(self):
                    return iter(("KEPT_VAR", "DELETED_VAR"))

                def get(self, name):
                    return "kept-value" if name == "KEPT_VAR" else None

            with mock.patch.dict(os.environ, {"KEPT_VAR": "kept-value"}):
                expected_kept_key = _build_key()
            with mock.patch.object(
                _client_cache,
                "os",
                SimpleNamespace(environ=_DisappearingEnviron(), getcwd=os.getcwd),
            ):
                concurrent_delete_key = _build_key()
            self.assertEqual(concurrent_delete_key, expected_kept_key)

            # Disabling any one of the three multiplexed env vars skips caching.
            for multiplexed_env_var in (
                "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS",
                "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS_PARTITIONED_OPS",
                "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS_FOR_RW",
            ):
                with self.subTest(multiplexed_env_var=multiplexed_env_var):
                    with mock.patch.dict(os.environ, {multiplexed_env_var: "false"}):
                        self.assertIsNone(_build_key())

    def test_build_client_key_rejects_unrecognized_and_non_allowlisted_inputs(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            # Unrecognized kwargs fail closed even when set to None or False.
            self.assertIsNone(
                _build_key(client_kwargs={**_make_client_kwargs(), "new_option": None})
            )
            self.assertIsNone(
                _build_key(
                    service_account_json_path="/keys/sa.json",
                    client_kwargs={
                        **_make_service_account_kwargs(),
                        "new_option": False,
                    },
                )
            )
            self.assertIsNone(
                _build_key(
                    database_kwargs={**_make_database_kwargs(), "new_option": None}
                )
            )

            # Non-allowlisted arguments and unhashable subclasses return None.
            for case_name, call_kwargs in (
                ("non_standard_client_class", {"client_class": mock.MagicMock()}),
                (
                    "custom_pool",
                    {"database_kwargs": _make_database_kwargs(pool=object())},
                ),
                (
                    "custom_logger",
                    {
                        "database_kwargs": _make_database_kwargs(
                            logger=logging.getLogger("custom")
                        )
                    },
                ),
                ("non_str_instance_id", {"instance_id": 123}),
                ("unhashable_instance_id", {"instance_id": _UnhashableString("inst")}),
                ("non_str_database_id", {"database_id": 123}),
                (
                    "non_str_database_role",
                    {"database_kwargs": _make_database_kwargs(database_role=123)},
                ),
                (
                    "non_str_project",
                    {"client_kwargs": _make_client_kwargs(project=123)},
                ),
                (
                    "non_bool_route_to_leader",
                    {"client_kwargs": _make_client_kwargs(route_to_leader_enabled=1)},
                ),
                (
                    "non_bool_use_plain_text",
                    {"client_kwargs": _make_client_kwargs(use_plain_text=1)},
                ),
                (
                    "non_client_info",
                    {"client_kwargs": _make_client_kwargs(client_info="agent")},
                ),
                (
                    "client_info_subclass",
                    {
                        "client_kwargs": _make_client_kwargs(
                            client_info=_CustomClientInfo(user_agent="agent")
                        )
                    },
                ),
                (
                    "non_str_user_agent",
                    {
                        "client_kwargs": _make_client_kwargs(
                            client_info=ClientInfo(user_agent=123)
                        )
                    },
                ),
                ("non_str_service_account_path", {"service_account_json_path": 123}),
                (
                    "non_str_instance_type",
                    {"client_kwargs": _make_client_kwargs(instance_type=123)},
                ),
                (
                    "advanced_client_options",
                    {
                        "client_kwargs": _make_client_kwargs(
                            client_options={"api_key": "secret"}
                        )
                    },
                ),
                (
                    "custom_credentials",
                    {
                        "client_kwargs": _make_client_kwargs(
                            credentials=build_scoped_credentials()
                        )
                    },
                ),
                (
                    "custom_anonymous_subclass",
                    {
                        "client_kwargs": _make_client_kwargs(
                            credentials=_CustomAnonymousCredentials(),
                            client_options=ClientOptions(),
                        )
                    },
                ),
                (
                    "ca_certificate",
                    {"client_kwargs": _make_client_kwargs(ca_certificate="ca.pem")},
                ),
                (
                    "client_certificate",
                    {
                        "client_kwargs": _make_client_kwargs(
                            client_certificate="client.pem"
                        )
                    },
                ),
                (
                    "client_key",
                    {"client_kwargs": _make_client_kwargs(client_key="client.key")},
                ),
            ):
                with self.subTest(case=case_name):
                    self.assertIsNone(_build_key(**call_kwargs))


class TestClientCacheLifecycle(unittest.TestCase):
    def setUp(self):
        close_client_cache()

    def tearDown(self):
        close_client_cache()

    def _acquire(
        self,
        cache,
        client_key,
        *,
        database_id="database_1",
        client_creator=None,
        events=None,
        client_name="client",
    ):
        if client_creator is None:
            if events is None:

                def client_creator():
                    self.fail(f"expected cache hit for {client_key}")

            else:

                def client_creator():
                    return _FakeClient(events, name=client_name)

        return cache.acquire(
            client_key=client_key,
            client_creator=client_creator,
            instance_id="instance",
            database_id=database_id,
            database_kwargs=_make_database_kwargs(),
        )

    def test_teardown_order_lazy_properties_and_error_resilience(self):
        events = []
        client_without_admin = _FakeClient(events, with_admin_apis=False)
        database_without_api = _FakeDatabase(
            "database_0",
            None,
            events,
            with_spanner_api=False,
        )
        _close_entry(
            _CacheEntry(
                client=client_without_admin,
                databases={
                    ("instance", "database_0", None): _DatabaseEntry(
                        instance=None, database=database_without_api
                    )
                },
            )
        )
        self.assertEqual(events, ["database_0.close", "client.close"])

        events.clear()
        client = _FakeClient(events, name="client_1", fail_on_close=True)
        client._database_admin_api = _FakeApiClient(
            _FakeTransport(events, "client_1.database_admin", fail_on_close=True)
        )
        client._instance_admin_api = _FakeApiClient(
            _FakeTransport(events, "client_1.instance_admin", fail_on_close=True),
            public_attr=True,
        )
        database = _FakeDatabase("database_1", None, events, fail_on_close=True)
        database._spanner_api = _FakeApiClient(
            _FakeTransport(events, "database_1.spanner_transport", fail_on_close=True)
        )
        _close_entry(
            _CacheEntry(
                client=client,
                databases={
                    ("instance", "database_1", None): _DatabaseEntry(
                        instance=None, database=database
                    )
                },
            )
        )
        self.assertEqual(
            events,
            [
                "database_1.close",
                "database_1.spanner_transport.close",
                "client_1.database_admin.close",
                "client_1.instance_admin.close",
                "client_1.close",
            ],
        )

        _close_entry(
            _CacheEntry(
                client=SimpleNamespace(),
                databases={
                    ("instance", "database", None): _DatabaseEntry(
                        instance=None,
                        database=SimpleNamespace(_spanner_api=SimpleNamespace()),
                    )
                },
            )
        )

    def test_acquire_reuse_creation_failure_close_and_fork_reset(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        def failing_database(_instance, _database_id, **_kwargs):
            raise ValueError("bad database")

        with self.assertRaisesRegex(ValueError, "bad database"):
            cache.acquire(
                client_key=("key_1",),
                client_creator=lambda: _FakeClient(
                    events, name="failed-client", database_creator=failing_database
                ),
                instance_id="instance",
                database_id="database_1",
                database_kwargs=_make_database_kwargs(),
            )
        self.assertIn("failed-client.close", events)
        self.assertEqual(cache._entries, {})

        events.clear()
        created_clients = []

        def create_client():
            client = _FakeClient(events, name=f"client_{len(created_clients) + 1}")
            created_clients.append(client)
            return client

        lease_1 = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        lease_2 = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_2",
            database_kwargs=_make_database_kwargs(database_role="reader"),
        )
        lease_instance_only = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id=None,
            database_kwargs=_make_database_kwargs(),
        )
        self.assertEqual(len(created_clients), 1)
        self.assertIs(lease_1.instance._client, lease_2.instance._client)
        self.assertIs(lease_1.instance._client, lease_instance_only.instance._client)
        self.assertIsNot(lease_1.database, lease_2.database)
        self.assertIsNone(lease_instance_only.database)

        lease_1_again = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        self.assertIs(lease_1.database, lease_1_again.database)

        def failing_second_database(_instance, _database_id, **_kwargs):
            raise ValueError("second database failed")

        created_clients[0]._database_creator = failing_second_database
        with self.assertRaisesRegex(ValueError, "second database failed"):
            cache.acquire(
                client_key=("key_1",),
                client_creator=create_client,
                instance_id="instance",
                database_id="database_broken",
                database_kwargs=_make_database_kwargs(),
            )
        created_clients[0]._database_creator = None
        self.assertNotIn("client_1.close", events)

        cache.close()
        self.assertIn("database_1.close", events)
        self.assertIn("database_2.close", events)
        self.assertIn("client_1.close", events)
        self.assertEqual(cache._entries, {})

        lease_fresh = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        self.assertEqual(len(created_clients), 2)
        self.assertIsNot(lease_fresh.database, lease_1.database)

        events.clear()
        cache._reset_after_fork()
        self.assertEqual(events, [])
        self.assertEqual(cache._entries, {})
        self.assertEqual(cache._in_flight, {})

    def test_lease_release_is_idempotent(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        lease_1 = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: _FakeClient(events, name="client_1"),
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        lease_2 = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: self.fail("should reuse client_1"),
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )

        # Repeated release (and direct locked double-release guard) is idempotent.
        lease_1.release()
        lease_1.release()
        cache._release_lease(lease_1)
        entry = cache._entries[("key_1",)]
        self.assertEqual(entry.active_connections, 1)
        self.assertEqual(
            entry.databases[("instance", "database_1", None)].active_connections, 1
        )
        lease_2.release()

    def test_lease_release_marks_entry_idle_only_when_last_connection_closes(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        lease_database = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: _FakeClient(events, name="client_1"),
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        lease_instance_only = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: self.fail("should reuse client_1"),
            instance_id="instance",
            database_id=None,
            database_kwargs=_make_database_kwargs(),
        )
        entry = cache._entries[("key_1",)]

        lease_database.release()
        self.assertEqual(entry.active_connections, 1)
        self.assertIsNone(entry.idle_since)
        self.assertIsNotNone(
            entry.databases[("instance", "database_1", None)].idle_since
        )

        lease_instance_only.release()
        self.assertEqual(entry.active_connections, 0)
        self.assertIsNotNone(entry.idle_since)

    def test_stale_lease_release_after_close_does_not_affect_replacement(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        stale_lease = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: _FakeClient(events, name="client_1"),
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        cache.close()
        replacement_lease = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: _FakeClient(events, name="client_2"),
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        stale_lease.release()
        self.assertEqual(cache._entries[("key_1",)].active_connections, 1)
        replacement_lease.release()

    def test_lease_release_after_fork_reset_is_noop(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        lease = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: _FakeClient(events, name="client_1"),
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        events.clear()
        cache._reset_after_fork()
        lease.release()
        self.assertEqual(events, [])
        self.assertEqual(cache._entries, {})

    def test_reset_after_fork_preserves_reentrant_lock(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        cache._reset_after_fork()
        lease = self._acquire(
            cache,
            ("key_post_fork",),
            database_id="database_post_fork",
            events=events,
            client_name="client_post_fork",
        )
        # Releasing a lease while the same thread holds cache._lock (e.g. from
        # cyclic GC during a checkout) must not deadlock after fork.
        with cache._lock:
            self.assertTrue(
                cache._lock.acquire(blocking=False),
                "post-fork cache lock must be reentrant",
            )
            cache._lock.release()
            lease.release()

        entry = cache._entries[("key_post_fork",)]
        self.assertEqual(entry.active_connections, 0)
        self.assertIsNotNone(entry.idle_since)

    def test_isolated_process_hook_registration_posix_and_non_posix(self):
        events = []

        fake_atexit = SimpleNamespace(register=mock.MagicMock())
        fake_os = SimpleNamespace(register_at_fork=mock.MagicMock())
        posix_cache = _ClientCache(register_process_hooks=True)
        with (
            mock.patch.object(_client_cache, "atexit", fake_atexit),
            mock.patch.object(_client_cache, "os", fake_os),
        ):
            posix_cache.acquire(
                client_key=("key_1",),
                client_creator=lambda: _FakeClient(events, name="posix_client"),
                instance_id="instance",
                database_id="database_1",
                database_kwargs=_make_database_kwargs(),
            )
            posix_cache.acquire(
                client_key=("key_2",),
                client_creator=lambda: _FakeClient(events, name="posix_client_2"),
                instance_id="instance",
                database_id="database_1",
                database_kwargs=_make_database_kwargs(),
            )
        fake_atexit.register.assert_called_once_with(posix_cache.close)
        fake_os.register_at_fork.assert_called_once_with(
            after_in_child=posix_cache._reset_after_fork
        )
        posix_cache.close()

        fake_atexit_windows = SimpleNamespace(register=mock.MagicMock())
        fake_os_windows = SimpleNamespace()
        windows_cache = _ClientCache(register_process_hooks=True)
        with (
            mock.patch.object(_client_cache, "atexit", fake_atexit_windows),
            mock.patch.object(_client_cache, "os", fake_os_windows),
        ):
            windows_cache.acquire(
                client_key=("key_1",),
                client_creator=lambda: _FakeClient(events, name="windows_client"),
                instance_id="instance",
                database_id="database_1",
                database_kwargs=_make_database_kwargs(),
            )
        fake_atexit_windows.register.assert_called_once_with(windows_cache.close)
        windows_cache.close()

    def test_connect_with_emulator_and_no_client_options_caches_handles(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection_1 = connect(
                "test-instance",
                "test-database",
                project="test-project",
            )
            connection_2 = connect(
                "test-instance",
                "test-database",
                project="test-project",
            )
            try:
                self.assertIs(connection_1.spanner_client, connection_2.spanner_client)
                self.assertIs(connection_1.database, connection_2.database)
                self.assertIsNone(connection_1.spanner_client._client_options)
                self.assertFalse(connection_1._own_pool)
            finally:
                connection_1.close()
                connection_2.close()

    def test_same_key_reuses_warm_client_past_idle_timeout(self):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=16,
            max_databases=64,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_1 = self._acquire(
            cache, ("key_1",), events=events, client_name="client_1"
        )
        lease_1.release()

        # Checking out the same key reuses the warm entry even past idle_timeout.
        now["value"] = 1000.0
        lease_reused = self._acquire(cache, ("key_1",))
        self.assertIs(lease_reused.database, lease_1.database)
        self.assertEqual(events, [])
        lease_reused.release()

    def test_instance_only_reconnect_keeps_expired_client_and_evicts_expired_databases(
        self,
    ):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=16,
            max_databases=64,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_database = self._acquire(
            cache, ("key_1",), events=events, client_name="client_1"
        )
        lease_database.release()

        now["value"] = 350.0
        lease_instance = self._acquire(cache, ("key_1",), database_id=None)
        self.assertIs(lease_instance.instance._client, lease_database.instance._client)
        self.assertIsNone(lease_instance.database)
        self.assertEqual(cache._entries[("key_1",)].databases, {})
        self.assertIn("database_1.close", events)
        self.assertNotIn("client_1.close", events)
        lease_instance.release()

    def test_checkout_evicts_expired_idle_clients_at_timeout_boundary(self):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=16,
            max_databases=64,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_old = self._acquire(
            cache,
            ("key_old",),
            database_id="database_old",
            events=events,
            client_name="client_old",
        )
        lease_old.release()  # idle since 10.0

        now["value"] = 100.0
        lease_mid = self._acquire(
            cache,
            ("key_mid",),
            database_id="database_mid",
            events=events,
            client_name="client_mid",
        )
        lease_mid.release()  # idle since 100.0

        now["value"] = 200.0
        lease_recent = self._acquire(
            cache,
            ("key_recent",),
            database_id="database_recent",
            events=events,
            client_name="client_recent",
        )
        lease_recent.release()  # idle since 200.0

        lease_active = self._acquire(
            cache,
            ("key_active",),
            database_id="database_active",
            events=events,
            client_name="client_active",
        )

        # Just before 300s has elapsed for key_old (309.9 - 10.0 < 300.0), nothing evicts.
        now["value"] = 309.9
        lease_active_hit = self._acquire(
            cache, ("key_active",), database_id="database_active"
        )
        self.assertIn(("key_old",), cache._entries)
        self.assertEqual(events, [])

        # At 310.0 (exact 300s boundary), key_old is evicted while active and
        # non-expired idle entries survive.
        now["value"] = 310.0
        lease_active_hit_2 = self._acquire(
            cache, ("key_active",), database_id="database_active"
        )
        self.assertNotIn(("key_old",), cache._entries)
        self.assertIn(("key_mid",), cache._entries)
        self.assertIn(("key_recent",), cache._entries)
        self.assertIn(("key_active",), cache._entries)
        self.assertIn("database_old.close", events)
        self.assertIn("client_old.close", events)
        self.assertNotIn("client_mid.close", events)
        self.assertNotIn("client_active.close", events)

        lease_active.release()
        lease_active_hit.release()
        lease_active_hit_2.release()

    def test_multi_connection_idle_timer_starts_when_last_closes_and_resets_on_reopen(
        self,
    ):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=16,
            max_databases=64,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_1 = self._acquire(
            cache, ("key_1",), database_id="db_1", events=events, client_name="client_1"
        )
        lease_2 = self._acquire(cache, ("key_1",), database_id="db_1")

        # Closing the first connection at t=10 does not start the idle timer.
        lease_1.release()
        entry = cache._entries[("key_1",)]
        self.assertEqual(entry.active_connections, 1)
        self.assertIsNone(entry.idle_since)

        # Closing the second connection at t=50 starts the timer at 50.0.
        now["value"] = 50.0
        lease_2.release()
        self.assertEqual(entry.idle_since, 50.0)

        # At t=349.9 (only 299.9s after t=50), key_1 is still alive.
        now["value"] = 349.9
        lease_other = self._acquire(
            cache,
            ("key_other",),
            database_id="db_other",
            events=events,
            client_name="client_other",
        )
        self.assertIn(("key_1",), cache._entries)

        # Reopening at t=349.9 and closing at t=360.0 resets idle_since to 360.0.
        lease_reopen = self._acquire(cache, ("key_1",), database_id="db_1")
        self.assertIsNone(entry.idle_since)
        now["value"] = 360.0
        lease_reopen.release()
        self.assertEqual(entry.idle_since, 360.0)

        # At t=659.9 it is still cached; at t=660.0 it is evicted.
        now["value"] = 659.9
        lease_other_2 = self._acquire(cache, ("key_other",), database_id="db_other")
        self.assertIn(("key_1",), cache._entries)

        now["value"] = 660.0
        lease_other_3 = self._acquire(cache, ("key_other",), database_id="db_other")
        self.assertNotIn(("key_1",), cache._entries)
        self.assertIn("client_1.close", events)

        lease_other.release()
        lease_other_2.release()
        lease_other_3.release()

    def test_checkout_evicts_expired_idle_databases_on_active_client(self):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=16,
            max_databases=64,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_active = self._acquire(
            cache,
            ("shared",),
            database_id="db_active",
            events=events,
            client_name="shared_client",
        )
        lease_old = self._acquire(cache, ("shared",), database_id="db_old")
        lease_old.release()  # idle since 10.0

        now["value"] = 100.0
        lease_mid = self._acquire(cache, ("shared",), database_id="db_mid")
        lease_mid.release()  # idle since 100.0

        now["value"] = 200.0
        lease_recent = self._acquire(cache, ("shared",), database_id="db_recent")
        lease_recent.release()  # idle since 200.0

        now["value"] = 315.0
        lease_active_2 = self._acquire(cache, ("shared",), database_id="db_active")

        shared_entry = cache._entries[("shared",)]
        self.assertIn(("instance", "db_active", None), shared_entry.databases)
        self.assertIn(("instance", "db_mid", None), shared_entry.databases)
        self.assertIn(("instance", "db_recent", None), shared_entry.databases)
        self.assertNotIn(("instance", "db_old", None), shared_entry.databases)
        self.assertIn("db_old.close", events)
        self.assertIn("db_old.spanner_transport.close", events)
        self.assertNotIn("db_mid.close", events)
        self.assertNotIn("db_recent.close", events)
        self.assertNotIn("shared_client.close", events)

        # Re-acquiring db_old creates a fresh database on the existing client.
        lease_old_fresh = self._acquire(cache, ("shared",), database_id="db_old")
        self.assertIs(lease_old_fresh.instance._client, lease_active.instance._client)
        self.assertIsNot(lease_old_fresh.database, lease_old.database)

        lease_active.release()
        lease_active_2.release()
        lease_old_fresh.release()

    def test_same_database_key_on_different_client_still_evicts(self):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=4,
            max_databases=4,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_client_1_keep = self._acquire(
            cache,
            ("client_1",),
            database_id="database_keep",
            events=events,
            client_name="client_1",
        )
        lease_client_1_shared = self._acquire(
            cache, ("client_1",), database_id="database_shared"
        )
        lease_client_2_shared = self._acquire(
            cache,
            ("client_2",),
            database_id="database_shared",
            events=events,
            client_name="client_2",
        )
        lease_client_1_shared.release()
        lease_client_2_shared.release()

        now["value"] = 350.0
        lease_client_2_reconnect = self._acquire(
            cache, ("client_2",), database_id="database_shared"
        )
        self.assertIs(lease_client_2_reconnect.database, lease_client_2_shared.database)
        self.assertNotIn(
            ("instance", "database_shared", None),
            cache._entries[("client_1",)].databases,
        )
        self.assertIn("database_shared.close", events)
        self.assertNotIn("client_1.close", events)

        lease_client_1_keep.release()
        lease_client_2_reconnect.release()

    def test_client_hard_cap_evicts_expired_or_skips_caching(self):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=2,
            max_databases=64,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_key_1 = self._acquire(
            cache,
            ("key_1",),
            database_id="db_key_1",
            events=events,
            client_name="client_key_1",
        )
        lease_key_1.release()
        lease_key_2 = self._acquire(
            cache,
            ("key_2",),
            database_id="db_key_2",
            events=events,
            client_name="client_key_2",
        )

        # Before key_1 expires, acquiring key_3 sees client cap full and skips caching.
        self.assertIsNone(self._acquire(cache, ("key_3",), database_id="db_key_3"))
        self.assertEqual(set(cache._entries.keys()), {("key_1",), ("key_2",)})

        # Once key_1 expires, acquiring key_3 evicts key_1 and caches key_3.
        now["value"] = 310.0
        lease_key_3 = self._acquire(
            cache,
            ("key_3",),
            database_id="db_key_3",
            events=events,
            client_name="client_key_3",
        )
        self.assertIsNotNone(lease_key_3)
        self.assertEqual(set(cache._entries.keys()), {("key_2",), ("key_3",)})
        self.assertIn("client_key_1.close", events)

        lease_key_2.release()
        lease_key_3.release()

    def test_global_database_cap_skips_caching_new_databases(self):
        events = []
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=4,
            max_databases=2,
            clock=lambda: 0.0,
        )
        self.addCleanup(cache.close)

        lease_key_1 = self._acquire(
            cache,
            ("key_1",),
            database_id="db_1",
            events=events,
            client_name="client_key_1",
        )
        lease_key_2 = self._acquire(
            cache,
            ("key_2",),
            database_id="db_2",
            events=events,
            client_name="client_key_2",
        )
        lease_key_2.release()

        self.assertIsNone(self._acquire(cache, ("key_1",), database_id="db_3"))
        self.assertIsNone(self._acquire(cache, ("key_3",), database_id="db_3"))
        lease_key_1.release()

    def test_global_database_cap_allows_existing_database_and_instance_only_hits(self):
        events = []
        cache = _ClientCache(idle_timeout=300.0, max_clients=4, max_databases=1)
        self.addCleanup(cache.close)

        lease_key_1 = self._acquire(
            cache,
            ("key_1",),
            database_id="db_1",
            events=events,
            client_name="client_key_1",
        )
        lease_hit = self._acquire(cache, ("key_1",), database_id="db_1")
        self.assertIs(lease_hit.database, lease_key_1.database)

        lease_instance_only = self._acquire(cache, ("key_1",), database_id=None)
        self.assertIsNotNone(lease_instance_only)
        self.assertIsNone(lease_instance_only.database)

        lease_key_1.release()
        lease_hit.release()
        lease_instance_only.release()

    def test_global_database_cap_evicts_expired_and_protects_existing_client(self):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=4,
            max_databases=2,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_key_1 = self._acquire(
            cache,
            ("key_1",),
            database_id="db_1",
            events=events,
            client_name="client_key_1",
        )
        lease_key_2 = self._acquire(
            cache,
            ("key_2",),
            database_id="db_2",
            events=events,
            client_name="client_key_2",
        )
        lease_key_1.release()
        lease_key_2.release()

        # Requesting a new DB on expired key_1 protects key_1 itself, evicts
        # expired key_2 and db_1, and caches db_3.
        now["value"] = 320.0
        lease_key_1_db_3 = self._acquire(cache, ("key_1",), database_id="db_3")
        self.assertIsNotNone(lease_key_1_db_3)
        self.assertIs(lease_key_1_db_3.instance._client, lease_key_1.instance._client)
        self.assertEqual(set(cache._entries.keys()), {("key_1",)})
        self.assertEqual(
            set(cache._entries[("key_1",)].databases.keys()),
            {("instance", "db_3", None)},
        )
        self.assertIn("db_1.close", events)
        self.assertIn("client_key_2.close", events)
        self.assertNotIn("client_key_1.close", events)
        lease_key_1_db_3.release()

    def test_global_database_cap_full_of_active_databases_leaves_idle_client_evictable(
        self,
    ):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=4,
            max_databases=1,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_idle_client = self._acquire(
            cache,
            ("key_idle",),
            database_id=None,
            events=events,
            client_name="client_idle",
        )
        lease_idle_client.release()

        lease_active_db = self._acquire(
            cache,
            ("key_active",),
            database_id="db_active",
            events=events,
            client_name="client_active",
        )

        # At t=320, adding a DB to expired key_idle hits the active DB cap,
        # returns None, and keeps key_idle evictable for later checkouts.
        now["value"] = 320.0
        self.assertIsNone(self._acquire(cache, ("key_idle",), database_id="db_new"))
        self.assertIn(("key_idle",), cache._entries)

        # A subsequent checkout on key_active evicts the expired key_idle client.
        lease_active_hit = self._acquire(
            cache, ("key_active",), database_id="db_active"
        )
        self.assertNotIn(("key_idle",), cache._entries)
        self.assertIn("client_idle.close", events)
        lease_active_db.release()
        lease_active_hit.release()

    def test_database_creation_error_after_cap_eviction_still_closes_evicted_entries(
        self,
    ):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=4,
            max_databases=1,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        failing_client = _FakeClient(events, name="client_keep")
        lease_keep = self._acquire(
            cache,
            ("key_keep",),
            database_id=None,
            client_creator=lambda: failing_client,
        )
        lease_expired = self._acquire(
            cache,
            ("key_expired",),
            database_id="db_expired",
            events=events,
            client_name="client_expired",
        )
        lease_expired.release()

        def failing_database(_instance, _database_id, **_kwargs):
            raise ValueError("database creation failed")

        failing_client._database_creator = failing_database
        now["value"] = 320.0
        with self.assertRaisesRegex(ValueError, "database creation failed"):
            self._acquire(cache, ("key_keep",), database_id="db_broken")

        # Evicted entry popped to make room was still closed via finally.
        self.assertIn("db_expired.close", events)
        self.assertIn("client_expired.close", events)
        lease_keep.release()

    def test_connect_falls_back_to_uncached_when_cache_full(self):
        with (
            mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}),
            mock.patch.object(_DEFAULT_CLIENT_CACHE, "_max_clients", 1),
        ):
            cached_connection = connect(
                "test-instance", "test-database", project="project-1"
            )
            overflow_connection_1 = connect(
                "test-instance", "test-database", project="project-2"
            )
            overflow_connection_2 = connect(
                "test-instance", "test-database", project="project-2"
            )
            try:
                self.assertFalse(cached_connection._own_pool)
                self.assertTrue(overflow_connection_1._own_pool)
                self.assertTrue(overflow_connection_2._own_pool)
                self.assertIsNot(
                    overflow_connection_1.spanner_client,
                    overflow_connection_2.spanner_client,
                )
            finally:
                cached_connection.close()
                overflow_connection_1.close()
                overflow_connection_2.close()

    def test_publish_entry_eviction_error_does_not_poison_cache(self):
        events = []
        now = {"value": 0.0}
        fail_clock = {"enabled": False}

        def flaky_clock():
            if fail_clock["enabled"]:
                raise RuntimeError("clock boom")
            return now["value"]

        cache = _ClientCache(
            idle_timeout=10.0,
            max_clients=2,
            max_databases=4,
            clock=flaky_clock,
        )
        self.addCleanup(cache.close)

        lease_1 = cache.acquire(
            client_key=("key_1",),
            client_creator=lambda: _FakeClient(events, name="client_1"),
            instance_id="instance",
            database_id="db_1",
            database_kwargs=_make_database_kwargs(),
        )
        lease_1.release()

        def creator_that_arms_clock_failure():
            fail_clock["enabled"] = True
            return _FakeClient(events, name="aborted_client")

        with self.assertRaisesRegex(RuntimeError, "clock boom"):
            cache.acquire(
                client_key=("key_2",),
                client_creator=creator_that_arms_clock_failure,
                instance_id="instance",
                database_id="db_2",
                database_kwargs=_make_database_kwargs(),
            )
        fail_clock["enabled"] = False
        self.assertNotIn(("key_2",), cache._entries)
        self.assertEqual(cache._in_flight, {})
        self.assertIn("aborted_client.close", events)

    def test_publish_entry_database_error_still_closes_evicted_entries(self):
        events = []
        now = {"value": 10.0}
        cache = _ClientCache(
            idle_timeout=300.0,
            max_clients=4,
            max_databases=4,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_expired = self._acquire(
            cache,
            ("key_expired",),
            database_id="database_expired",
            events=events,
            client_name="client_expired",
        )
        lease_expired.release()

        def failing_database(_instance, _database_id, **_kwargs):
            raise ValueError("new client database failed")

        now["value"] = 350.0
        with self.assertRaisesRegex(ValueError, "new client database failed"):
            self._acquire(
                cache,
                ("key_new",),
                database_id="database_broken",
                client_creator=lambda: _FakeClient(
                    events, name="client_new", database_creator=failing_database
                ),
            )

        self.assertEqual(cache._entries, {})
        self.assertEqual(cache._in_flight, {})
        self.assertIn("client_new.close", events)
        self.assertIn("database_expired.close", events)
        self.assertIn("client_expired.close", events)

    def test_lookup_hit_eviction_interrupt_releases_lease(self):
        events = []
        now = {"value": 0.0}
        cache = _ClientCache(
            idle_timeout=10.0,
            max_clients=4,
            max_databases=4,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_expired = self._acquire(
            cache,
            ("expired",),
            database_id="db_expired",
            client_creator=lambda: _InterruptingCloseClient(events, name="expired"),
        )
        lease_expired.release()
        lease_stay = self._acquire(
            cache,
            ("stay",),
            database_id="db_stay",
            events=events,
            client_name="stay_client",
        )

        now["value"] = 20.0
        with self.assertRaisesRegex(KeyboardInterrupt, "eviction interrupted"):
            self._acquire(cache, ("stay",), database_id="db_stay")
        self.assertEqual(cache._entries[("stay",)].active_connections, 1)
        lease_stay.release()

    def test_publish_entry_eviction_interrupt_releases_lease(self):
        events = []
        now = {"value": 0.0}
        cache = _ClientCache(
            idle_timeout=10.0,
            max_clients=4,
            max_databases=4,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_expired = self._acquire(
            cache,
            ("expired",),
            database_id="db_expired",
            client_creator=lambda: _InterruptingCloseClient(events, name="expired"),
        )
        lease_expired.release()

        def creator_advancing_clock():
            now["value"] = 50.0
            return _FakeClient(events, name="published_client")

        with self.assertRaisesRegex(KeyboardInterrupt, "eviction interrupted"):
            self._acquire(
                cache,
                ("new_key",),
                database_id="db_new",
                client_creator=creator_advancing_clock,
            )
        self.assertEqual(cache._entries[("new_key",)].active_connections, 0)

    def test_lookup_cap_full_eviction_interrupt_propagates_cleanly(self):
        events = []
        now = {"value": 0.0}
        cache = _ClientCache(
            idle_timeout=10.0,
            max_clients=2,
            max_databases=1,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_stay = self._acquire(
            cache,
            ("stay",),
            database_id="db_stay",
            events=events,
            client_name="stay_client",
        )
        # Cache an instance-only client that expires, leaving max_databases=1
        # still full after it is evicted.
        lease_expired = self._acquire(
            cache,
            ("expired",),
            database_id=None,
            client_creator=lambda: _InterruptingCloseClient(events, name="expired"),
        )
        lease_expired.release()

        now["value"] = 20.0
        with self.assertRaisesRegex(KeyboardInterrupt, "eviction interrupted"):
            self._acquire(cache, ("blocked_key",), database_id="db_blocked")
        self.assertEqual(cache._in_flight, {})
        lease_stay.release()

    def test_lookup_slot_claim_eviction_interrupt_releases_in_flight_slot(self):
        events = []
        now = {"value": 0.0}
        cache = _ClientCache(
            idle_timeout=10.0,
            max_clients=1,
            max_databases=4,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        lease_expired = self._acquire(
            cache,
            ("expired",),
            database_id="db_expired",
            client_creator=lambda: _InterruptingCloseClient(events, name="expired"),
        )
        lease_expired.release()

        # At cap=1, claiming new_key evicts expired and stores created_event in
        # _in_flight; an interrupt while closing expired must clear _in_flight.
        now["value"] = 20.0
        with self.assertRaisesRegex(KeyboardInterrupt, "eviction interrupted"):
            self._acquire(cache, ("new_key",), database_id="db_new")
        self.assertEqual(cache._in_flight, {})

        # A follow-up acquire for the same key succeeds instead of deadlocking.
        lease_recovered = self._acquire(
            cache,
            ("new_key",),
            database_id="db_new",
            events=events,
            client_name="recovered_client",
        )
        self.assertIsNotNone(lease_recovered)
        lease_recovered.release()

    def test_connection_context_manager_normal_exit_releases_lease(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            with connect(
                "test-instance",
                "test-database",
                project="test-project",
                ignore_transaction_warnings=True,
            ) as connection:
                connection.autocommit = True
                entry = next(iter(_DEFAULT_CLIENT_CACHE._entries.values()))
                self.assertEqual(entry.active_connections, 1)
            self.assertTrue(connection.is_closed)
            self.assertEqual(entry.active_connections, 0)

    def test_connection_context_manager_exception_releases_lease(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            with self.assertRaisesRegex(ValueError, "boom"):
                with connect(
                    "test-instance",
                    "test-database",
                    project="test-project",
                    ignore_transaction_warnings=True,
                ) as connection:
                    connection.autocommit = True
                    entry = next(iter(_DEFAULT_CLIENT_CACHE._entries.values()))
                    self.assertEqual(entry.active_connections, 1)
                    raise ValueError("boom")
            self.assertTrue(connection.is_closed)
            self.assertEqual(entry.active_connections, 0)

    def test_connection_rollback_failure_still_releases_lease(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection = connect(
                "test-instance", "test-database", project="test-project"
            )
            entry = next(iter(_DEFAULT_CLIENT_CACHE._entries.values()))
            connection._spanner_transaction_started = True
            connection._transaction = mock.MagicMock()
            connection._transaction.rollback.side_effect = RuntimeError(
                "rollback failed"
            )
            self.assertEqual(entry.active_connections, 1)
            with self.assertRaisesRegex(RuntimeError, "rollback failed"):
                connection.close()
            self.assertTrue(connection.is_closed)
            self.assertEqual(entry.active_connections, 0)
            self.assertIsNotNone(entry.idle_since)

    def test_connection_close_twice_is_idempotent(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection_1 = connect(
                "test-instance", "test-database", project="test-project"
            )
            connection_2 = connect(
                "test-instance", "test-database", project="test-project"
            )
            entry = next(iter(_DEFAULT_CLIENT_CACHE._entries.values()))
            self.assertEqual(entry.active_connections, 2)
            connection_1.close()
            connection_1.close()
            self.assertEqual(entry.active_connections, 1)
            connection_2.close()
            self.assertEqual(entry.active_connections, 0)

    def test_unclosed_connection_gc_releases_lease_and_avoids_rlock_deadlock(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection = connect(
                "test-instance",
                "test-database",
                project="test-project",
            )
            connection_ref = weakref.ref(connection)
            self.assertEqual(len(_DEFAULT_CLIENT_CACHE._entries), 1)
            entry = next(iter(_DEFAULT_CLIENT_CACHE._entries.values()))
            self.assertEqual(entry.active_connections, 1)
            self.assertIsNone(entry.idle_since)

            # Triggering GC while the same thread holds _DEFAULT_CLIENT_CACHE._lock
            # must release the lease cleanly without self-deadlocking.
            with _DEFAULT_CLIENT_CACHE._lock:
                del connection
                gc.collect()

            self.assertIsNone(connection_ref())
            self.assertEqual(entry.active_connections, 0)
            self.assertIsNotNone(entry.idle_since)

    def test_connection_init_failure_releases_cache_lease(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            with mock.patch.object(
                Connection,
                "__init__",
                side_effect=RuntimeError("connection init boom"),
            ):
                with self.assertRaisesRegex(RuntimeError, "connection init boom"):
                    connect(
                        "test-instance",
                        "test-database",
                        project="test-project",
                    )

            self.assertEqual(len(_DEFAULT_CLIENT_CACHE._entries), 1)
            entry = next(iter(_DEFAULT_CLIENT_CACHE._entries.values()))
            self.assertEqual(entry.active_connections, 0)
            self.assertIsNotNone(entry.idle_since)

    def test_uncached_connection_close_closes_owned_client_and_is_idempotent(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection = connect(
                "test-instance",
                "test-database",
                project="test-project",
                logger=logging.getLogger("test.owned.uncached"),
            )
            self.assertTrue(connection._own_pool)
            self.assertTrue(connection._own_client)
            with (
                mock.patch.object(
                    connection.database._sessions_manager._pool,
                    "clear",
                    wraps=connection.database._sessions_manager._pool.clear,
                ) as pool_clear_spy,
                mock.patch.object(
                    connection.database, "close", wraps=connection.database.close
                ) as database_close_spy,
                mock.patch.object(
                    connection.spanner_client,
                    "close",
                    wraps=connection.spanner_client.close,
                ) as client_close_spy,
            ):
                connection.close()
                connection.close()

            pool_clear_spy.assert_called_once_with()
            database_close_spy.assert_called_once_with()
            client_close_spy.assert_called_once_with()
            self.assertTrue(connection.is_closed)

    def test_custom_client_connection_close_does_not_close_caller_client(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            custom_client = SpannerClient(project="test-project")
            connection = connect(
                "test-instance",
                "test-database",
                client=custom_client,
            )
            self.assertFalse(connection._own_client)
            with (
                mock.patch.object(
                    connection.database, "close", wraps=connection.database.close
                ) as database_close_spy,
                mock.patch.object(
                    custom_client, "close", wraps=custom_client.close
                ) as client_close_spy,
            ):
                connection.close()

            database_close_spy.assert_not_called()
            client_close_spy.assert_not_called()
            custom_client.close()

    def test_uncached_connection_init_failure_closes_owned_client(self):
        events = []
        created_client = _FakeClient(events, name="uncached_client")
        with (
            mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}),
            mock.patch.object(
                connection_module, "_create_client", return_value=created_client
            ),
            mock.patch.object(
                Connection,
                "__init__",
                side_effect=RuntimeError("uncached init boom"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "uncached init boom"):
                connect(
                    "test-instance",
                    "test-database",
                    project="test-project",
                    logger=logging.getLogger("test.init.failure"),
                )

        self.assertIn("test-database.close", events)
        self.assertIn("uncached_client.close", events)

    def test_custom_client_connection_init_failure_does_not_close_caller_client(self):
        events = []
        custom_client = _FakeClient(events, name="caller_client")
        custom_client.project = "test-project"
        with mock.patch.object(
            Connection,
            "__init__",
            side_effect=RuntimeError("custom init boom"),
        ):
            with self.assertRaisesRegex(RuntimeError, "custom init boom"):
                connect(
                    "test-instance",
                    "test-database",
                    client=custom_client,
                )

        self.assertEqual(events, [])

    def test_uncached_connection_pool_clear_failure_still_closes_owned_client(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection = connect(
                "test-instance",
                "test-database",
                project="test-project",
                logger=logging.getLogger("test.pool.clear.failure"),
            )
            self.assertTrue(connection._own_pool)
            self.assertTrue(connection._own_client)
            with (
                mock.patch.object(
                    connection.database._sessions_manager._pool,
                    "clear",
                    side_effect=RuntimeError("pool clear failed"),
                ) as pool_clear_mock,
                mock.patch.object(
                    connection.database, "close", wraps=connection.database.close
                ) as database_close_spy,
                mock.patch.object(
                    connection.spanner_client,
                    "close",
                    wraps=connection.spanner_client.close,
                ) as client_close_spy,
            ):
                with self.assertRaisesRegex(RuntimeError, "pool clear failed"):
                    connection.close()
                connection.close()

            self.assertTrue(connection.is_closed)
            pool_clear_mock.assert_called_once_with()
            database_close_spy.assert_called_once_with()
            client_close_spy.assert_called_once_with()

    def test_uncached_connection_rollback_failure_still_closes_owned_client(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection = connect(
                "test-instance",
                "test-database",
                project="test-project",
                logger=logging.getLogger("test.uncached.rollback.failure"),
            )
            self.assertTrue(connection._own_client)
            connection._spanner_transaction_started = True
            connection._transaction = mock.MagicMock()
            connection._transaction.rollback.side_effect = RuntimeError(
                "rollback failed"
            )
            with (
                mock.patch.object(
                    connection.database, "close", wraps=connection.database.close
                ) as database_close_spy,
                mock.patch.object(
                    connection.spanner_client,
                    "close",
                    wraps=connection.spanner_client.close,
                ) as client_close_spy,
            ):
                with self.assertRaisesRegex(RuntimeError, "rollback failed"):
                    connection.close()

            self.assertTrue(connection.is_closed)
            self.assertFalse(connection._spanner_transaction_started)
            self.assertIsNone(connection._transaction)
            database_close_spy.assert_called_once_with()
            client_close_spy.assert_called_once_with()

    def test_uncached_connection_double_close_after_active_transaction_rolls_back_once(
        self,
    ):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}):
            connection = connect(
                "test-instance",
                "test-database",
                project="test-project",
                logger=logging.getLogger("test.double.close.tx"),
            )
            mock_transaction = mock.MagicMock()
            connection._transaction = mock_transaction
            connection._spanner_transaction_started = True

            connection.close()
            connection.close()

            mock_transaction.rollback.assert_called_once_with()
            self.assertFalse(connection._spanner_transaction_started)
            self.assertIsNone(connection._transaction)

    def test_custom_pool_connection_close_does_not_close_client(self):
        events = []
        created_client = _FakeClient(events, name="pooled_client")
        custom_pool = SimpleNamespace(bind=lambda _database: None, clear=lambda: None)
        with (
            mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}),
            mock.patch.object(
                connection_module, "_create_client", return_value=created_client
            ),
        ):
            connection = connect(
                "test-instance",
                "test-database",
                project="test-project",
                pool=custom_pool,
            )
            self.assertFalse(connection._own_pool)
            self.assertFalse(connection._own_client)
            connection.close()
            self.assertEqual(events, [])

    def test_custom_pool_connection_init_failure_does_not_close_client(self):
        events = []
        created_client = _FakeClient(events, name="pooled_client")
        custom_pool = SimpleNamespace(bind=lambda _database: None, clear=lambda: None)
        with (
            mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}),
            mock.patch.object(
                connection_module, "_create_client", return_value=created_client
            ),
            mock.patch.object(
                Connection,
                "__init__",
                side_effect=RuntimeError("pooled init boom"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "pooled init boom"):
                connect(
                    "test-instance",
                    "test-database",
                    project="test-project",
                    pool=custom_pool,
                )
        self.assertEqual(events, [])

    def test_instance_only_uncached_connection_close_closes_owned_client(self):
        events = []
        created_client = _FakeClient(events, name="instance_only_client")
        with (
            mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}),
            mock.patch.object(
                connection_module, "_create_client", return_value=created_client
            ),
        ):
            connection = connect(
                "test-instance",
                project="test-project",
                logger=logging.getLogger("test.instance.only.uncached"),
            )
            self.assertIsNone(connection.database)
            self.assertTrue(connection._own_client)
            connection.close()
            self.assertIn("instance_only_client.close", events)
            self.assertTrue(connection.is_closed)

    def test_instance_only_uncached_connection_init_failure_closes_owned_client(self):
        events = []
        created_client = _FakeClient(events, name="instance_only_client")
        with (
            mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": "localhost:9010"}),
            mock.patch.object(
                connection_module, "_create_client", return_value=created_client
            ),
            mock.patch.object(
                Connection,
                "__init__",
                side_effect=RuntimeError("instance only init boom"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "instance only init boom"):
                connect(
                    "test-instance",
                    project="test-project",
                    logger=logging.getLogger("test.instance.only.uncached"),
                )
        self.assertIn("instance_only_client.close", events)


class TestClientCacheConcurrency(unittest.TestCase):
    def _instrument_in_flight_wait(self, cache, client_key):
        """Wrap the in-flight Event.wait so tests observe deterministic entry."""
        waiter_entered = threading.Event()
        with cache._lock:
            in_flight_event = cache._in_flight[client_key]
        original_wait = in_flight_event.wait

        def signaled_wait(*args, **kwargs):
            waiter_entered.set()
            return original_wait(*args, **kwargs)

        in_flight_event.wait = signaled_wait
        return waiter_entered

    def test_single_flight_deduplicates_and_does_not_block_other_keys(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        lease_b = cache.acquire(
            client_key=("key_b",),
            client_creator=lambda: _FakeClient(events, name="client_b"),
            instance_id="instance",
            database_id="database_b",
            database_kwargs=_make_database_kwargs(),
        )

        creator_started = threading.Event()
        release_creator = threading.Event()
        created_clients = []
        results = {}
        errors = []

        def slow_create_a():
            creator_started.set()
            if not release_creator.wait(timeout=5.0):
                raise TimeoutError("Timed out waiting to release slow_create_a")
            client = _FakeClient(events, name=f"client_a_{len(created_clients) + 1}")
            created_clients.append(client)
            return client

        def worker(worker_name):
            try:
                results[worker_name] = cache.acquire(
                    client_key=("key_a",),
                    client_creator=slow_create_a,
                    instance_id="instance",
                    database_id="database_a",
                    database_kwargs=_make_database_kwargs(),
                )
            except BaseException as error:
                errors.append((worker_name, error))

        thread_1 = threading.Thread(target=worker, args=("worker_1",))
        thread_1.start()
        self.assertTrue(
            creator_started.wait(timeout=5.0),
            "Timed out waiting for worker_1 to enter slow_create_a",
        )

        # Cache hit on key_b returns immediately while key_a is in flight.
        lease_b_hit = cache.acquire(
            client_key=("key_b",),
            client_creator=lambda: self.fail("key_b should hit cache"),
            instance_id="instance",
            database_id="database_b",
            database_kwargs=_make_database_kwargs(),
        )
        self.assertIs(lease_b.database, lease_b_hit.database)

        waiter_entered = self._instrument_in_flight_wait(cache, ("key_a",))
        thread_2 = threading.Thread(target=worker, args=("worker_2",))
        thread_2.start()
        self.assertTrue(
            waiter_entered.wait(timeout=5.0),
            "Timed out waiting for worker_2 to enter single-flight wait",
        )
        release_creator.set()

        thread_1.join(timeout=5.0)
        thread_2.join(timeout=5.0)
        self.assertFalse(thread_1.is_alive())
        self.assertFalse(thread_2.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(len(created_clients), 1)
        self.assertIs(results["worker_1"].database, results["worker_2"].database)
        lease_b.release()
        lease_b_hit.release()
        results["worker_1"].release()
        results["worker_2"].release()

    def test_single_flight_creator_failure_unblocks_waiter_to_retry(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        failing_started = threading.Event()
        release_failing = threading.Event()
        attempts = {"count": 0}
        results = {}
        errors = []

        def flaky_creator():
            attempts["count"] += 1
            if attempts["count"] == 1:
                failing_started.set()
                if not release_failing.wait(timeout=5.0):
                    raise TimeoutError("Timed out waiting to release flaky_creator")
                raise RuntimeError("transient auth failure")
            return _FakeClient(events, name="client_recovered")

        def worker(worker_name):
            try:
                results[worker_name] = cache.acquire(
                    client_key=("key_flaky",),
                    client_creator=flaky_creator,
                    instance_id="instance",
                    database_id="database_flaky",
                    database_kwargs=_make_database_kwargs(),
                )
            except BaseException as error:
                errors.append((worker_name, error))

        thread_fail = threading.Thread(target=worker, args=("first",))
        thread_fail.start()
        self.assertTrue(
            failing_started.wait(timeout=5.0),
            "Timed out waiting for first worker to enter flaky_creator",
        )

        waiter_entered = self._instrument_in_flight_wait(cache, ("key_flaky",))
        thread_waiter = threading.Thread(target=worker, args=("second",))
        thread_waiter.start()
        self.assertTrue(
            waiter_entered.wait(timeout=5.0),
            "Timed out waiting for second worker to enter single-flight wait",
        )
        release_failing.set()

        thread_fail.join(timeout=5.0)
        thread_waiter.join(timeout=5.0)
        self.assertFalse(thread_fail.is_alive())
        self.assertFalse(thread_waiter.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0][0], "first")
        self.assertIsInstance(errors[0][1], RuntimeError)
        self.assertEqual(str(errors[0][1]), "transient auth failure")
        self.assertEqual(list(results.keys()), ["second"])
        self.assertEqual(results["second"].instance._client._name, "client_recovered")
        results["second"].release()

    def test_close_racing_with_in_flight_creation_and_failure(self):
        events = []
        cache = _ClientCache()
        self.addCleanup(cache.close)

        race_started = threading.Event()
        release_race = threading.Event()
        race_calls = {"count": 0}
        race_result = {}
        race_errors = []

        def racing_creator():
            race_calls["count"] += 1
            if race_calls["count"] == 1:
                race_started.set()
                if not release_race.wait(timeout=5.0):
                    raise TimeoutError("Timed out waiting to release racing_creator")
                return _FakeClient(events, name="stale_pre_close_client")
            return _FakeClient(events, name="fresh_post_close_client")

        def worker_race():
            try:
                race_result["value"] = cache.acquire(
                    client_key=("key_race",),
                    client_creator=racing_creator,
                    instance_id="instance",
                    database_id="database_race",
                    database_kwargs=_make_database_kwargs(),
                )
            except BaseException as error:
                race_errors.append(error)

        thread_race = threading.Thread(target=worker_race)
        thread_race.start()
        self.assertTrue(
            race_started.wait(timeout=5.0),
            "Timed out waiting for worker_race to enter racing_creator",
        )
        cache.close()
        release_race.set()
        thread_race.join(timeout=5.0)
        self.assertFalse(thread_race.is_alive())
        self.assertEqual(race_errors, [])
        self.assertEqual(race_calls["count"], 2)
        self.assertIn("stale_pre_close_client.close", events)
        self.assertEqual(
            race_result["value"].instance._client._name, "fresh_post_close_client"
        )
        race_result["value"].release()

        fail_race_started = threading.Event()
        release_fail_race = threading.Event()
        fail_race_errors = []

        def failing_racing_creator():
            fail_race_started.set()
            if not release_fail_race.wait(timeout=5.0):
                raise TimeoutError(
                    "Timed out waiting to release failing_racing_creator"
                )
            raise RuntimeError("failed after close")

        def worker_fail_race():
            try:
                cache.acquire(
                    client_key=("key_fail_race",),
                    client_creator=failing_racing_creator,
                    instance_id="instance",
                    database_id="database_fail_race",
                    database_kwargs=_make_database_kwargs(),
                )
            except BaseException as error:
                fail_race_errors.append(error)

        thread_fail_race = threading.Thread(target=worker_fail_race)
        thread_fail_race.start()
        self.assertTrue(
            fail_race_started.wait(timeout=5.0),
            "Timed out waiting for worker_fail_race to enter failing_racing_creator",
        )
        cache.close()
        release_fail_race.set()
        thread_fail_race.join(timeout=5.0)
        self.assertFalse(thread_fail_race.is_alive())
        self.assertEqual(len(fail_race_errors), 1)
        self.assertIsInstance(fail_race_errors[0], RuntimeError)
        self.assertEqual(str(fail_race_errors[0]), "failed after close")
        self.assertEqual(cache._entries, {})
        self.assertEqual(cache._in_flight, {})

    def test_eviction_closes_handles_outside_cache_lock(self):
        events = []
        now = {"value": 0.0}
        close_entered = threading.Event()
        release_close = threading.Event()
        cache = _ClientCache(
            idle_timeout=10.0,
            max_clients=8,
            max_databases=32,
            clock=lambda: now["value"],
        )
        self.addCleanup(cache.close)

        class _BlockingCloseClient(_FakeClient):
            def close(self):
                close_entered.set()
                if not release_close.wait(timeout=5.0):
                    raise TimeoutError("Timed out waiting to release eviction close")
                super().close()

        lease_old = cache.acquire(
            client_key=("old",),
            client_creator=lambda: _BlockingCloseClient(events, name="old_client"),
            instance_id="instance",
            database_id="old_db",
            database_kwargs=_make_database_kwargs(),
        )
        lease_old.release()

        now["value"] = 20.0
        errors = []
        evicting_leases = []

        def trigger_eviction():
            try:
                evicting_leases.append(
                    cache.acquire(
                        client_key=("new",),
                        client_creator=lambda: _FakeClient(events, name="new_client"),
                        instance_id="instance",
                        database_id="new_db",
                        database_kwargs=_make_database_kwargs(),
                    )
                )
            except BaseException as error:
                errors.append(error)

        evictor_thread = threading.Thread(target=trigger_eviction)
        evictor_thread.start()
        self.assertTrue(
            close_entered.wait(timeout=5.0),
            "Timed out waiting for evicted client close to start",
        )

        # While the evicted client's close() is blocked, another thread can
        # still hit the newly published entry without blocking on cache._lock.
        concurrent_lease = cache.acquire(
            client_key=("new",),
            client_creator=lambda: self.fail("new should already be published"),
            instance_id="instance",
            database_id="new_db",
            database_kwargs=_make_database_kwargs(),
        )
        release_close.set()
        evictor_thread.join(timeout=5.0)
        self.assertFalse(evictor_thread.is_alive(), "Evictor thread timed out")
        self.assertEqual(errors, [])
        self.assertEqual(len(evicting_leases), 1)
        self.assertIs(concurrent_lease.database, evicting_leases[0].database)
        self.assertIn("old_client.close", events)

        concurrent_lease.release()
        evicting_leases[0].release()

    def test_in_flight_creation_counts_toward_client_cap(self):
        events = []
        creator_started = threading.Event()
        release_creator = threading.Event()
        cache = _ClientCache(idle_timeout=300.0, max_clients=1, max_databases=4)
        self.addCleanup(cache.close)

        results = {}
        errors = []

        def slow_creator():
            creator_started.set()
            if not release_creator.wait(timeout=5.0):
                raise TimeoutError("Timed out waiting to release slow_creator")
            return _FakeClient(events, name="client_1")

        def worker(name, client_key, creator):
            try:
                results[name] = cache.acquire(
                    client_key=client_key,
                    client_creator=creator,
                    instance_id="instance",
                    database_id="db_1",
                    database_kwargs=_make_database_kwargs(),
                )
            except BaseException as error:
                errors.append((name, error))

        thread_owner = threading.Thread(
            target=worker, args=("owner", ("key_1",), slow_creator)
        )
        thread_owner.start()
        self.assertTrue(
            creator_started.wait(timeout=5.0),
            "Timed out waiting for owner to enter slow_creator",
        )

        # A different key sees the in-flight slot filling max_clients=1 and
        # immediately returns None without starting creation.
        overflow_lease = cache.acquire(
            client_key=("key_2",),
            client_creator=lambda: self.fail("in-flight slot should fill max_clients"),
            instance_id="instance",
            database_id="db_2",
            database_kwargs=_make_database_kwargs(),
        )
        self.assertIsNone(overflow_lease)

        # A waiter for the SAME key_1 joins the in-flight creation instead of
        # being rejected as cache-full.
        waiter_entered = self._instrument_in_flight_wait(cache, ("key_1",))
        thread_waiter = threading.Thread(
            target=worker,
            args=(
                "waiter",
                ("key_1",),
                lambda: self.fail("waiter should share in-flight client"),
            ),
        )
        thread_waiter.start()
        self.assertTrue(
            waiter_entered.wait(timeout=5.0),
            "Timed out waiting for waiter to enter single-flight wait",
        )
        release_creator.set()

        thread_owner.join(timeout=5.0)
        thread_waiter.join(timeout=5.0)
        self.assertFalse(thread_owner.is_alive(), "Owner thread timed out")
        self.assertFalse(thread_waiter.is_alive(), "Waiter thread timed out")
        self.assertEqual(errors, [])
        self.assertIs(results["owner"].database, results["waiter"].database)
        results["owner"].release()
        results["waiter"].release()

    def test_in_flight_creation_counts_toward_database_cap(self):
        events = []
        creator_started = threading.Event()
        release_creator = threading.Event()
        cache = _ClientCache(idle_timeout=300.0, max_clients=4, max_databases=2)
        self.addCleanup(cache.close)

        lease_existing = cache.acquire(
            client_key=("key_existing",),
            client_creator=lambda: _FakeClient(events, name="client_existing"),
            instance_id="instance",
            database_id="db_1",
            database_kwargs=_make_database_kwargs(),
        )

        results = {}
        errors = []

        def slow_creator():
            creator_started.set()
            if not release_creator.wait(timeout=5.0):
                raise TimeoutError("Timed out waiting to release slow_creator")
            return _FakeClient(events, name="client_in_flight")

        def worker():
            try:
                results["owner"] = cache.acquire(
                    client_key=("key_in_flight",),
                    client_creator=slow_creator,
                    instance_id="instance",
                    database_id="db_2",
                    database_kwargs=_make_database_kwargs(),
                )
            except BaseException as error:
                errors.append(error)

        thread_owner = threading.Thread(target=worker)
        thread_owner.start()
        self.assertTrue(
            creator_started.wait(timeout=5.0),
            "Timed out waiting for owner to enter slow_creator",
        )

        # With 1 cached DB + 1 in-flight client creation == max_databases(2),
        # neither a new client nor adding a new DB to key_existing is cached.
        self.assertIsNone(
            cache.acquire(
                client_key=("key_other",),
                client_creator=lambda: self.fail(
                    "in-flight slot should fill max_databases"
                ),
                instance_id="instance",
                database_id="db_3",
                database_kwargs=_make_database_kwargs(),
            )
        )
        self.assertIsNone(
            cache.acquire(
                client_key=("key_existing",),
                client_creator=lambda: self.fail("should reuse client_existing"),
                instance_id="instance",
                database_id="db_3",
                database_kwargs=_make_database_kwargs(),
            )
        )

        release_creator.set()
        thread_owner.join(timeout=5.0)
        self.assertFalse(thread_owner.is_alive(), "Owner thread timed out")
        self.assertEqual(errors, [])
        self.assertIsNotNone(results["owner"])
        results["owner"].release()
        lease_existing.release()

    def test_concurrent_checkout_release_eviction_and_hard_cap(self):
        events = []
        clock_lock = threading.Lock()
        clock_state = {"value": 0.0}

        def advancing_clock():
            with clock_lock:
                clock_state["value"] += 1.0
                return clock_state["value"]

        cache = _ClientCache(
            idle_timeout=5.0,
            max_clients=2,
            max_databases=2,
            clock=advancing_clock,
        )
        self.addCleanup(cache.close)

        barrier = threading.Barrier(4)
        errors = []

        def worker(worker_index):
            try:
                barrier.wait(timeout=5.0)
                for iteration in range(25):
                    key_name = f"key_{(worker_index + iteration) % 5}"
                    db_name = f"db_{iteration % 4}"
                    lease = cache.acquire(
                        client_key=(key_name,),
                        client_creator=lambda name=key_name: _FakeClient(
                            events, name=f"client_{name}"
                        ),
                        instance_id="instance",
                        database_id=db_name,
                        database_kwargs=_make_database_kwargs(),
                    )
                    if lease is not None:
                        lease.release()
            except BaseException as error:
                errors.append(error)

        threads = [threading.Thread(target=worker, args=(index,)) for index in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10.0)
            self.assertFalse(thread.is_alive(), "Concurrent worker thread timed out")

        self.assertEqual(errors, [])
        self.assertTrue(
            any(event.endswith(".close") for event in events),
            "Expected advancing clock to trigger concurrent eviction closes",
        )
        with cache._lock:
            self.assertLessEqual(len(cache._entries), 2)
            self.assertLessEqual(cache._total_databases_locked(), 2)
            for entry in cache._entries.values():
                self.assertEqual(entry.active_connections, 0)
                self.assertIsNotNone(entry.idle_since)
                for database_entry in entry.databases.values():
                    self.assertEqual(database_entry.active_connections, 0)
                    self.assertIsNotNone(database_entry.idle_since)
