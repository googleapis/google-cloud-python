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

import inspect
import logging
import os
import threading
import unittest
import warnings
from types import SimpleNamespace
from unittest import mock

from google.api_core.client_options import ClientOptions
from google.api_core.gapic_v1.client_info import ClientInfo
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_dbapi import _client_cache, close_client_cache, connect
from google.cloud.spanner_dbapi._client_cache import (
    _build_client_key,
    _CacheEntry,
    _ClientCache,
    _close_entry,
    _extract_simple_client_options,
    _SimpleClientOptions,
)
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


class _FakeSessionPool:
    def __init__(self, events, name, *, fail_on_clear=False):
        self._events = events
        self._name = name
        self._fail_on_clear = fail_on_clear

    def clear(self):
        self._events.append(f"{self._name}.clear")
        if self._fail_on_clear:
            raise RuntimeError(f"{self._name} clear failed")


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
        with_pool=True,
    ):
        self.database_id = database_id
        self._instance = instance
        self._events = events
        self._database_role = database_role
        self._fail_on_close = fail_on_close
        self._pool = (
            _FakeSessionPool(events, f"{database_id}.pool", fail_on_clear=fail_on_close)
            if with_pool
            else None
        )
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

    def test_teardown_order_lazy_properties_and_error_resilience(self):
        events = []
        client_without_admin = _FakeClient(events, with_admin_apis=False)
        database_without_api = _FakeDatabase(
            "database_0",
            None,
            events,
            with_spanner_api=False,
            with_pool=False,
        )
        _close_entry(
            _CacheEntry(
                client=client_without_admin,
                databases={
                    ("instance", "database_0", None): (None, database_without_api)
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
                databases={("instance", "database_1", None): (None, database)},
            )
        )
        self.assertEqual(
            events,
            [
                "database_1.pool.clear",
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
                    ("instance", "database", None): (
                        None,
                        SimpleNamespace(_spanner_api=SimpleNamespace()),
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

        instance_1, database_1 = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        instance_2, database_2 = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_2",
            database_kwargs=_make_database_kwargs(database_role="reader"),
        )
        instance_only, database_none = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id=None,
            database_kwargs=_make_database_kwargs(),
        )
        self.assertEqual(len(created_clients), 1)
        self.assertIs(instance_1._client, instance_2._client)
        self.assertIs(instance_1._client, instance_only._client)
        self.assertIsNot(database_1, database_2)
        self.assertIsNone(database_none)

        _, database_1_again = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        self.assertIs(database_1, database_1_again)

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

        _, database_1_fresh = cache.acquire(
            client_key=("key_1",),
            client_creator=create_client,
            instance_id="instance",
            database_id="database_1",
            database_kwargs=_make_database_kwargs(),
        )
        self.assertEqual(len(created_clients), 2)
        self.assertIsNot(database_1_fresh, database_1)

        events.clear()
        cache._reset_after_fork()
        self.assertEqual(events, [])
        self.assertEqual(cache._entries, {})
        self.assertEqual(cache._in_flight, {})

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

        _, database_b = cache.acquire(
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
        _, database_b_hit = cache.acquire(
            client_key=("key_b",),
            client_creator=lambda: self.fail("key_b should hit cache"),
            instance_id="instance",
            database_id="database_b",
            database_kwargs=_make_database_kwargs(),
        )
        self.assertIs(database_b, database_b_hit)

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
        self.assertIs(results["worker_1"][1], results["worker_2"][1])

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
        self.assertEqual(results["second"][0]._client._name, "client_recovered")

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
            race_result["value"][0]._client._name, "fresh_post_close_client"
        )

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
