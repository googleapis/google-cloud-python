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

"""Mock Spanner Server tests for DB-API Client and Database caching."""

from __future__ import annotations

import gc
import json
import logging
import os
import tempfile
import threading
import weakref
from unittest import mock

from google.api_core.client_options import ClientOptions
from google.auth.credentials import AnonymousCredentials
from google.oauth2 import service_account

from google.cloud.spanner_dbapi import close_client_cache, connect
from google.cloud.spanner_dbapi._client_cache import _DEFAULT_CLIENT_CACHE
from google.cloud.spanner_v1 import (
    BatchCreateSessionsRequest,
    CommitRequest,
    CreateSessionRequest,
    DeleteSessionRequest,
    ExecuteSqlRequest,
    FixedSizePool,
    RollbackRequest,
)
from google.cloud.spanner_v1._database_dialect import _DATABASE_DIALECT_QUERY
from tests.mockserver_tests.mock_server_test_base import (
    MockServerTestBase,
    add_select1_result,
    add_update_count,
)


class TestDbapiClientCache(MockServerTestBase):
    def setUp(self):
        super().setUp()
        close_client_cache()
        add_select1_result()

    def tearDown(self):
        close_client_cache()
        super().tearDown()

    def _endpoint(self) -> str:
        return f"localhost:{MockServerTestBase.port}"

    def _requests(self, request_type):
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]

    def _dialect_requests(self):
        return [
            request
            for request in self._requests(ExecuteSqlRequest)
            if request.sql == _DATABASE_DIALECT_QUERY
        ]

    def test_connect_reuses_client_database_multiplexed_session_dialect_and_teardown(
        self,
    ):
        connection_1 = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(api_endpoint=self._endpoint()),
            read_only=True,
            timeout=15.0,
        )
        connection_2 = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
            read_only=False,
            timeout=30.0,
        )

        self.assertIs(connection_1.spanner_client, connection_2.spanner_client)
        self.assertIs(connection_1.database, connection_2.database)
        self.assertFalse(connection_1._own_pool)
        self.assertFalse(connection_2._own_pool)

        # Per-connection settings remain independent.
        self.assertTrue(connection_1.read_only)
        self.assertFalse(connection_2.read_only)
        self.assertEqual(connection_1.timeout, 15.0)
        self.assertEqual(connection_2.timeout, 30.0)

        for current_connection in (connection_1, connection_2):
            with current_connection.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            current_connection.database.get_database_dialect()

        self.assertEqual(len(self._requests(CreateSessionRequest)), 1)
        self.assertEqual(len(self._dialect_requests()), 1)

        shared_client = connection_1.spanner_client
        shared_database = connection_1.database
        maintenance_thread = (
            shared_database._sessions_manager._multiplexed_session_thread
        )
        self.assertIsNotNone(maintenance_thread)
        self.assertTrue(maintenance_thread.is_alive())
        self.assertIsNone(shared_client._database_admin_api)
        self.assertIsNone(shared_client._instance_admin_api)

        connection_1.close()
        connection_2.close()

        # Closing connections keeps the cached client and database warm.
        connection_3 = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        self.assertIs(connection_3.spanner_client, shared_client)
        self.assertIs(connection_3.database, shared_database)
        with connection_3.cursor() as cursor:
            cursor.execute("select 1")
            self.assertEqual(cursor.fetchall(), [(1,)])
        connection_3.database.get_database_dialect()

        self.assertEqual(len(self._requests(CreateSessionRequest)), 1)
        self.assertEqual(len(self._dialect_requests()), 1)

        connection_3.close()

        with mock.patch.object(
            shared_database._spanner_api._transport,
            "close",
            wraps=shared_database._spanner_api._transport.close,
        ) as transport_close_spy:
            close_client_cache()

        # Verify real teardown stops the maintenance thread, closes the real
        # transport, and does not lazily initialize unused admin GAPIC clients.
        self.assertFalse(maintenance_thread.is_alive())
        transport_close_spy.assert_called_once_with()
        self.assertIsNone(shared_client._database_admin_api)
        self.assertIsNone(shared_client._instance_admin_api)

        # After closing the cache, a new connection creates a fresh client and database.
        connection_4 = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        self.assertIsNot(connection_4.spanner_client, shared_client)
        self.assertIsNot(connection_4.database, shared_database)
        connection_4.database.get_database_dialect()
        self.assertEqual(len(self._requests(CreateSessionRequest)), 2)
        self.assertEqual(len(self._dialect_requests()), 2)
        connection_4.close()

    def test_open_connection_fails_after_close_client_cache(self):
        connection = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("select 1")
            self.assertEqual(cursor.fetchall(), [(1,)])

        close_client_cache()
        with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
            with connection.cursor() as cursor:
                cursor.execute("select 1")
        connection.close()

    def test_connect_shares_client_across_databases_roles_and_instance_only(self):
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        connection_a = connect("test-instance", "database-a", **common)
        connection_b = connect("test-instance", "database-b", **common)
        connection_role_1 = connect(
            "test-instance", "database-a", database_role="reader", **common
        )
        connection_role_2 = connect(
            "test-instance", "database-a", database_role="reader", **common
        )
        connection_instance_only = connect("test-instance", None, **common)

        try:
            self.assertIs(connection_a.spanner_client, connection_b.spanner_client)
            self.assertIs(connection_a.spanner_client, connection_role_1.spanner_client)
            self.assertIs(
                connection_a.spanner_client, connection_instance_only.spanner_client
            )

            self.assertIsNot(connection_a.database, connection_b.database)
            self.assertIsNot(connection_a.database, connection_role_1.database)
            self.assertIs(connection_role_1.database, connection_role_2.database)
            self.assertIsNone(connection_instance_only.database)
        finally:
            for current_connection in (
                connection_a,
                connection_b,
                connection_role_1,
                connection_role_2,
                connection_instance_only,
            ):
                current_connection.close()

    def test_mutating_caller_client_options_does_not_affect_cached_client(self):
        caller_options = ClientOptions(api_endpoint=self._endpoint())
        connection_1 = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options=caller_options,
        )
        caller_options.api_endpoint = "mutated.example.com:443"
        connection_2 = connect(
            "test-instance",
            "test-database",
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(api_endpoint=self._endpoint()),
        )
        try:
            self.assertIs(connection_1.spanner_client, connection_2.spanner_client)
            self.assertEqual(
                connection_2.spanner_client._client_options.api_endpoint,
                self._endpoint(),
            )
        finally:
            connection_1.close()
            connection_2.close()

    def test_key_isolation_across_client_and_instance_options(self):
        base = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        baseline = connect("instance-1", "test-database", **base)
        different_project = connect(
            "instance-1", "test-database", **{**base, "project": "other-project"}
        )
        different_agent = connect(
            "instance-1", "test-database", **{**base, "user_agent": "custom-agent/1.0"}
        )
        different_routing = connect(
            "instance-1", "test-database", **{**base, "route_to_leader_enabled": False}
        )
        different_universe = connect(
            "instance-1",
            "test-database",
            **{
                **base,
                "client_options": {
                    "api_endpoint": self._endpoint(),
                    "universe_domain": "other-universe.test",
                },
            },
        )
        different_instance = connect("instance-2", "test-database", **base)
        try:
            for isolated in (
                different_project,
                different_agent,
                different_routing,
                different_universe,
            ):
                self.assertIsNot(baseline.spanner_client, isolated.spanner_client)
            self.assertIs(baseline.spanner_client, different_instance.spanner_client)
            self.assertIsNot(baseline.database, different_instance.database)
        finally:
            for current_connection in (
                baseline,
                different_project,
                different_agent,
                different_routing,
                different_universe,
                different_instance,
            ):
                current_connection.close()

    def test_service_account_json_and_plaintext_omni_caching(self):
        with tempfile.TemporaryDirectory() as temp_directory:
            credentials_path = os.path.join(temp_directory, "service-account.json")
            with open(credentials_path, "w", encoding="utf-8") as credentials_file:
                json.dump({"project_id": "test-project"}, credentials_file)

            with mock.patch.object(
                service_account.Credentials,
                "from_service_account_info",
                return_value=AnonymousCredentials(),
            ) as mock_from_service_account_info:
                service_account_connection_1 = connect(
                    "test-instance",
                    "test-database",
                    project="test-project",
                    credentials=credentials_path,
                    client_options={"api_endpoint": self._endpoint()},
                )
                service_account_connection_2 = connect(
                    "test-instance",
                    "test-database",
                    project="test-project",
                    credentials=credentials_path,
                    client_options={"api_endpoint": self._endpoint()},
                )
                try:
                    self.assertEqual(mock_from_service_account_info.call_count, 1)
                    self.assertIs(
                        service_account_connection_1.spanner_client,
                        service_account_connection_2.spanner_client,
                    )
                    self.assertIs(
                        service_account_connection_1.database,
                        service_account_connection_2.database,
                    )
                    with service_account_connection_1.cursor() as cursor:
                        cursor.execute("select 1")
                        self.assertEqual(cursor.fetchall(), [(1,)])
                finally:
                    service_account_connection_1.close()
                    service_account_connection_2.close()

        omni_connection_1 = connect(
            "test-instance",
            "test-database",
            instance_type="omni",
            use_plain_text=True,
            client_options={"api_endpoint": self._endpoint()},
        )
        omni_connection_2 = connect(
            "test-instance",
            "test-database",
            instance_type="omni",
            use_plain_text=True,
            client_options={"api_endpoint": self._endpoint()},
        )
        try:
            self.assertIs(
                omni_connection_1.spanner_client, omni_connection_2.spanner_client
            )
            self.assertIs(omni_connection_1.database, omni_connection_2.database)
            with omni_connection_1.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
        finally:
            omni_connection_1.close()
            omni_connection_2.close()

    def test_transactions_and_ddl_over_shared_cached_handles(self):
        update_sql = "UPDATE Singers SET Name = 'New' WHERE SingerId = 1"
        ddl_statement = "CREATE TABLE Singers (SingerId INT64) PRIMARY KEY (SingerId)"
        add_update_count(update_sql, 1)

        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        writer_commit = connect("test-instance", "test-database", **common)
        writer_rollback = connect("test-instance", "test-database", **common)
        ddl_connection = connect("test-instance", "test-database", **common)
        try:
            self.assertIs(writer_commit.database, writer_rollback.database)
            self.assertIs(writer_commit.spanner_client, ddl_connection.spanner_client)

            with writer_commit.cursor() as cursor:
                cursor.execute(update_sql)
            writer_commit.commit()

            with writer_rollback.cursor() as cursor:
                cursor.execute(update_sql)
            writer_rollback.rollback()

            ddl_connection.autocommit = True
            with ddl_connection.cursor() as cursor:
                cursor.execute(ddl_statement)

            self.assertEqual(len(self._requests(CommitRequest)), 1)
            self.assertEqual(len(self._requests(RollbackRequest)), 1)
            self.assertEqual(len(self.database_admin_service.requests), 1)
            self.assertIsNotNone(ddl_connection.spanner_client._database_admin_api)
        finally:
            writer_commit.close()
            writer_rollback.close()
            ddl_connection.close()

        admin_transport = ddl_connection.spanner_client._database_admin_api._transport
        with mock.patch.object(
            admin_transport, "close", wraps=admin_transport.close
        ) as admin_close_spy:
            close_client_cache()
        admin_close_spy.assert_called_once_with()

    def test_concurrent_cold_start_connections_share_handles_and_session(self):
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        barrier = threading.Barrier(4)
        clients = []
        databases = []
        errors = []
        results_lock = threading.Lock()

        def worker():
            try:
                barrier.wait(timeout=5.0)
                worker_connection = connect("test-instance", "test-database", **common)
                try:
                    with worker_connection.cursor() as cursor:
                        cursor.execute("select 1")
                        rows = cursor.fetchall()
                    self.assertEqual(rows, [(1,)])
                    with results_lock:
                        clients.append(worker_connection.spanner_client)
                        databases.append(worker_connection.database)
                finally:
                    worker_connection.close()
            except BaseException as error:
                with results_lock:
                    errors.append(error)

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10.0)
            self.assertFalse(thread.is_alive(), "Concurrent connect worker timed out")

        self.assertEqual(errors, [])
        self.assertEqual(len(clients), 4)
        self.assertTrue(all(client is clients[0] for client in clients))
        self.assertTrue(all(database is databases[0] for database in databases))
        self.assertEqual(len(self._requests(CreateSessionRequest)), 1)

    def test_runtime_env_change_isolates_cached_client(self):
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        connection_1 = connect("test-instance", "test-database", **common)
        try:
            with mock.patch.dict(
                os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": "/tmp/other-creds.json"}
            ):
                connection_2 = connect("test-instance", "test-database", **common)
                try:
                    self.assertIsNot(
                        connection_1.spanner_client, connection_2.spanner_client
                    )
                    self.assertIsNot(connection_1.database, connection_2.database)
                finally:
                    connection_2.close()

            with mock.patch.dict(os.environ, {"SPANNER_OPTIMIZER_VERSION": "7"}):
                connection_3 = connect("test-instance", "test-database", **common)
                try:
                    self.assertIsNot(
                        connection_1.spanner_client, connection_3.spanner_client
                    )
                    self.assertIsNot(connection_1.database, connection_3.database)
                finally:
                    connection_3.close()
        finally:
            connection_1.close()

    def test_uncached_fallbacks_preserve_existing_behavior(self):
        # 1. Custom client is never cached.
        custom_1 = connect("test-instance", "test-database", client=self.client)
        custom_2 = connect("test-instance", "test-database", client=self.client)
        try:
            self.assertIsNot(custom_1.database, custom_2.database)
            self.assertTrue(custom_1._own_pool)
        finally:
            custom_1.close()
            custom_2.close()
            self._close_database_and_transport(custom_1.database)
            self._close_database_and_transport(custom_2.database)

        # 2. Custom session pool and custom logger bypass and never share the cache.
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )
        cached_connection = connect("test-instance", "test-database", **common)
        custom_pool_1 = FixedSizePool(size=1)
        custom_pool_2 = FixedSizePool(size=1)
        pool_connection_1 = connect(
            "test-instance", "test-database", pool=custom_pool_1, **common
        )
        pool_connection_2 = connect(
            "test-instance", "test-database", pool=custom_pool_2, **common
        )
        custom_logger = logging.getLogger("test.dbapi.custom")
        logger_connection_1 = connect(
            "test-instance", "test-database", logger=custom_logger, **common
        )
        logger_connection_2 = connect(
            "test-instance", "test-database", logger=custom_logger, **common
        )
        try:
            self.assertFalse(pool_connection_1._own_pool)
            self.assertFalse(pool_connection_1._own_client)
            self.assertTrue(logger_connection_1._own_pool)
            self.assertTrue(logger_connection_1._own_client)
            self.assertIsNot(
                pool_connection_1.spanner_client, pool_connection_2.spanner_client
            )
            self.assertIsNot(
                pool_connection_1.spanner_client, cached_connection.spanner_client
            )
            self.assertIsNot(
                logger_connection_1.spanner_client, logger_connection_2.spanner_client
            )
            self.assertIsNot(
                logger_connection_1.spanner_client, cached_connection.spanner_client
            )
            self.assertIsNot(logger_connection_1.database, logger_connection_2.database)
            self.assertEqual(len(self._requests(BatchCreateSessionsRequest)), 2)

            with logger_connection_1.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            logger_thread = logger_connection_1.database._sessions_manager._multiplexed_session_thread
            self.assertTrue(logger_thread.is_alive())
            with mock.patch.object(
                logger_connection_1.database._spanner_api._transport,
                "close",
                wraps=logger_connection_1.database._spanner_api._transport.close,
            ) as logger_transport_close_spy:
                logger_connection_1.close()
            self.assertFalse(logger_thread.is_alive())
            logger_transport_close_spy.assert_called_once_with()
        finally:
            cached_connection.close()
            for uncached_connection in (
                pool_connection_1,
                pool_connection_2,
                logger_connection_1,
                logger_connection_2,
            ):
                if not uncached_connection.is_closed:
                    uncached_connection.close()
            custom_pool_1.clear()
            custom_pool_2.clear()
            for pool_connection in (pool_connection_1, pool_connection_2):
                self._close_database_and_transport(pool_connection.database)

        # 3. Disabled multiplexed sessions (via real env vars) bypass cache and
        #    clear _own_pool before closing owned transport resources.
        self.spanner_service.clear_requests()
        with mock.patch.dict(
            os.environ,
            {
                "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS": "false",
                "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS_FOR_RW": "false",
                "GOOGLE_CLOUD_SPANNER_MULTIPLEXED_SESSIONS_PARTITIONED_OPS": "false",
            },
        ):
            legacy_connection = connect(
                "test-instance",
                "test-database",
                project="test-project",
                credentials=AnonymousCredentials(),
                client_options={"api_endpoint": self._endpoint()},
            )
            try:
                self.assertTrue(legacy_connection._own_pool)
                self.assertTrue(legacy_connection._own_client)
                with legacy_connection.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
                legacy_connection.commit()
                with mock.patch.object(
                    legacy_connection.database._spanner_api._transport,
                    "close",
                    wraps=legacy_connection.database._spanner_api._transport.close,
                ) as legacy_transport_close_spy:
                    legacy_connection.close()
                legacy_transport_close_spy.assert_called_once_with()
            finally:
                if not legacy_connection.is_closed:
                    legacy_connection.close()

        self.assertEqual(len(self._requests(CreateSessionRequest)), 1)
        self.assertEqual(len(self._requests(DeleteSessionRequest)), 1)

    def test_emulator_host_with_no_client_options_reuses_cached_handles(self):
        with mock.patch.dict(os.environ, {"SPANNER_EMULATOR_HOST": self._endpoint()}):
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
                for current_connection in (connection_1, connection_2):
                    with current_connection.cursor() as cursor:
                        cursor.execute("select 1")
                        self.assertEqual(cursor.fetchall(), [(1,)])
                self.assertEqual(len(self._requests(CreateSessionRequest)), 1)
            finally:
                connection_1.close()
                connection_2.close()

    def test_checkout_eviction_closes_idle_database_resources(self):
        now = {"value": 100.0}
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        with mock.patch.object(_DEFAULT_CLIENT_CACHE, "_clock", lambda: now["value"]):
            connection_a = connect("test-instance", "database-a", **common)
            with connection_a.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            database_a = connection_a.database
            client_1 = connection_a.spanner_client
            maintenance_thread_a = (
                database_a._sessions_manager._multiplexed_session_thread
            )
            self.assertIsNotNone(maintenance_thread_a)
            self.assertTrue(maintenance_thread_a.is_alive())
            connection_a.close()

            # Advance past the 300s idle timeout and open database-b on the same
            # client: database-a is evicted while client_1 stays warm.
            now["value"] = 400.0
            with mock.patch.object(
                database_a._spanner_api._transport,
                "close",
                wraps=database_a._spanner_api._transport.close,
            ) as transport_a_close_spy:
                connection_b = connect("test-instance", "database-b", **common)
            connection_a_reconnected = None
            try:
                self.assertIs(connection_b.spanner_client, client_1)
                self.assertFalse(maintenance_thread_a.is_alive())
                transport_a_close_spy.assert_called_once_with()
                with connection_b.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])

                # Reconnecting to database-a creates a fresh database and session
                # on the wire while still reusing client_1.
                sessions_before_reconnect = len(self._requests(CreateSessionRequest))
                connection_a_reconnected = connect(
                    "test-instance", "database-a", **common
                )
                self.assertIs(connection_a_reconnected.spanner_client, client_1)
                self.assertIsNot(connection_a_reconnected.database, database_a)
                with connection_a_reconnected.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
                self.assertEqual(
                    len(self._requests(CreateSessionRequest)),
                    sessions_before_reconnect + 1,
                )
            finally:
                connection_b.close()
                if connection_a_reconnected is not None:
                    connection_a_reconnected.close()

    def test_checkout_eviction_closes_idle_client_resources(self):
        now = {"value": 100.0}
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        with mock.patch.object(_DEFAULT_CLIENT_CACHE, "_clock", lambda: now["value"]):
            connection_1 = connect("test-instance", "database-a", **common)
            with connection_1.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            database_1 = connection_1.database
            client_1 = connection_1.spanner_client
            maintenance_thread_1 = (
                database_1._sessions_manager._multiplexed_session_thread
            )
            self.assertIsNotNone(maintenance_thread_1)
            self.assertTrue(maintenance_thread_1.is_alive())
            connection_1.close()

            # Advance past the 300s idle timeout and open a different project:
            # client_1 and database_1 are evicted and torn down together.
            now["value"] = 400.0
            with mock.patch.object(
                database_1._spanner_api._transport,
                "close",
                wraps=database_1._spanner_api._transport.close,
            ) as transport_1_close_spy:
                connection_other = connect(
                    "test-instance",
                    "database-b",
                    **{**common, "project": "other-project"},
                )
            try:
                self.assertIsNot(connection_other.spanner_client, client_1)
                self.assertFalse(maintenance_thread_1.is_alive())
                transport_1_close_spy.assert_called_once_with()
                with connection_other.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
            finally:
                connection_other.close()

    def test_gc_collected_unclosed_connection_becomes_evictable_on_checkout(self):
        now = {"value": 100.0}
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        def open_and_query_without_closing():
            leaked_connection = connect("test-instance", "database-leaked", **common)
            with leaked_connection.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            database = leaked_connection.database
            thread = database._sessions_manager._multiplexed_session_thread
            return database, thread, weakref.ref(leaked_connection)

        with mock.patch.object(_DEFAULT_CLIENT_CACHE, "_clock", lambda: now["value"]):
            leaked_database, leaked_thread, leaked_ref = (
                open_and_query_without_closing()
            )
            self.assertIsNotNone(leaked_thread)
            self.assertTrue(leaked_thread.is_alive())

            # Trigger GC after the unclosed connection and its cursor leave
            # scope; weakref.finalize marks the entry idle at t=100.0.
            gc.collect()
            self.assertIsNone(leaked_ref())

            now["value"] = 400.0
            with mock.patch.object(
                leaked_database._spanner_api._transport,
                "close",
                wraps=leaked_database._spanner_api._transport.close,
            ) as leaked_transport_close_spy:
                next_connection = connect("test-instance", "database-fresh", **common)
            try:
                self.assertFalse(leaked_thread.is_alive())
                leaked_transport_close_spy.assert_called_once_with()
                with next_connection.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
            finally:
                next_connection.close()

    def test_cache_cap_overflow_falls_back_to_uncached_connection(self):
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        with (
            mock.patch.object(_DEFAULT_CLIENT_CACHE, "_max_clients", 1),
            mock.patch.object(_DEFAULT_CLIENT_CACHE, "_max_databases", 1),
        ):
            cached_connection = connect("test-instance", "database-a", **common)
            overflow_db_connection = connect("test-instance", "database-b", **common)
            overflow_client_connection = connect(
                "test-instance",
                "database-c",
                **{**common, "project": "other-project"},
            )
            try:
                self.assertFalse(cached_connection._own_pool)
                self.assertFalse(cached_connection._own_client)
                self.assertTrue(overflow_db_connection._own_pool)
                self.assertTrue(overflow_db_connection._own_client)
                self.assertTrue(overflow_client_connection._own_pool)
                self.assertTrue(overflow_client_connection._own_client)
                self.assertIsNot(
                    cached_connection.spanner_client,
                    overflow_db_connection.spanner_client,
                )
                for current_connection in (
                    cached_connection,
                    overflow_db_connection,
                    overflow_client_connection,
                ):
                    with current_connection.cursor() as cursor:
                        cursor.execute("select 1")
                        self.assertEqual(cursor.fetchall(), [(1,)])

                cached_thread = cached_connection.database._sessions_manager._multiplexed_session_thread
                overflow_db_thread = overflow_db_connection.database._sessions_manager._multiplexed_session_thread
                overflow_client_thread = overflow_client_connection.database._sessions_manager._multiplexed_session_thread
                self.assertTrue(cached_thread.is_alive())
                self.assertTrue(overflow_db_thread.is_alive())
                self.assertTrue(overflow_client_thread.is_alive())

                with (
                    mock.patch.object(
                        overflow_db_connection.database._spanner_api._transport,
                        "close",
                        wraps=overflow_db_connection.database._spanner_api._transport.close,
                    ) as overflow_db_transport_spy,
                    mock.patch.object(
                        overflow_client_connection.database._spanner_api._transport,
                        "close",
                        wraps=overflow_client_connection.database._spanner_api._transport.close,
                    ) as overflow_client_transport_spy,
                ):
                    overflow_db_connection.close()
                    overflow_client_connection.close()

                self.assertFalse(overflow_db_thread.is_alive())
                self.assertFalse(overflow_client_thread.is_alive())
                overflow_db_transport_spy.assert_called_once_with()
                overflow_client_transport_spy.assert_called_once_with()
            finally:
                cached_connection.close()
                if not overflow_db_connection.is_closed:
                    overflow_db_connection.close()
                if not overflow_client_connection.is_closed:
                    overflow_client_connection.close()

    def test_same_config_reconnect_past_idle_timeout_reuses_session_and_dialect(self):
        now = {"value": 100.0}
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        with mock.patch.object(_DEFAULT_CLIENT_CACHE, "_clock", lambda: now["value"]):
            connection_1 = connect("test-instance", "test-database", **common)
            with connection_1.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            connection_1.database.get_database_dialect()
            client_1 = connection_1.spanner_client
            database_1 = connection_1.database
            connection_1.close()

            # Reconnecting to the same configuration past the 300s idle timeout
            # reuses the warm client, database, multiplexed session, and dialect.
            now["value"] = 500.0
            connection_2 = connect("test-instance", "test-database", **common)
            try:
                self.assertIs(connection_2.spanner_client, client_1)
                self.assertIs(connection_2.database, database_1)
                with connection_2.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
                connection_2.database.get_database_dialect()
                self.assertEqual(len(self._requests(CreateSessionRequest)), 1)
                self.assertEqual(len(self._dialect_requests()), 1)
            finally:
                connection_2.close()

    def test_active_connection_stays_usable_past_idle_timeout_during_other_checkouts(
        self,
    ):
        now = {"value": 100.0}
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        with mock.patch.object(_DEFAULT_CLIENT_CACHE, "_clock", lambda: now["value"]):
            active_connection = connect("test-instance", "database-active", **common)
            idle_connection = connect(
                "test-instance",
                "database-idle",
                **{**common, "project": "idle-project"},
            )
            other_connection = None
            try:
                with active_connection.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
                with idle_connection.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])

                active_thread = active_connection.database._sessions_manager._multiplexed_session_thread
                idle_thread = idle_connection.database._sessions_manager._multiplexed_session_thread
                idle_connection.close()

                now["value"] = 500.0
                other_connection = connect(
                    "test-instance",
                    "database-other",
                    **{**common, "project": "other-project"},
                )
                self.assertFalse(idle_thread.is_alive())
                self.assertTrue(active_thread.is_alive())
                with active_connection.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
            finally:
                active_connection.close()
                if other_connection is not None:
                    other_connection.close()

    def test_checkout_eviction_closes_database_admin_transport_after_ddl(self):
        now = {"value": 100.0}
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        with mock.patch.object(_DEFAULT_CLIENT_CACHE, "_clock", lambda: now["value"]):
            connection_ddl = connect("test-instance", "database-ddl", **common)
            connection_ddl.autocommit = True
            with connection_ddl.cursor() as cursor:
                cursor.execute(
                    "CREATE TABLE Singers (SingerId INT64 NOT NULL) PRIMARY KEY (SingerId)"
                )
            self.assertEqual(len(self.database_admin_service.requests), 1)
            client_ddl = connection_ddl.spanner_client
            self.assertIsNotNone(client_ddl._database_admin_api)
            connection_ddl.close()

            now["value"] = 400.0
            with mock.patch.object(
                client_ddl._database_admin_api._transport,
                "close",
                wraps=client_ddl._database_admin_api._transport.close,
            ) as admin_transport_close_spy:
                connection_other = connect(
                    "test-instance",
                    "database-other",
                    **{**common, "project": "other-project"},
                )
            try:
                admin_transport_close_spy.assert_called_once_with()
            finally:
                connection_other.close()

    def test_cache_cap_evicts_expired_idle_entry_and_caches_new_connection(self):
        now = {"value": 100.0}
        common = dict(
            project="test-project",
            credentials=AnonymousCredentials(),
            client_options={"api_endpoint": self._endpoint()},
        )

        with (
            mock.patch.object(_DEFAULT_CLIENT_CACHE, "_clock", lambda: now["value"]),
            mock.patch.object(_DEFAULT_CLIENT_CACHE, "_max_clients", 1),
            mock.patch.object(_DEFAULT_CLIENT_CACHE, "_max_databases", 1),
        ):
            connection_old = connect("test-instance", "database-old", **common)
            with connection_old.cursor() as cursor:
                cursor.execute("select 1")
                self.assertEqual(cursor.fetchall(), [(1,)])
            database_old = connection_old.database
            thread_old = database_old._sessions_manager._multiplexed_session_thread
            self.assertTrue(thread_old.is_alive())
            connection_old.close()

            # Once the sole cached slot expires, a new config evicts it and is cached.
            now["value"] = 400.0
            with mock.patch.object(
                database_old._spanner_api._transport,
                "close",
                wraps=database_old._spanner_api._transport.close,
            ) as transport_old_close_spy:
                connection_new_1 = connect(
                    "test-instance",
                    "database-new",
                    **{**common, "project": "new-project"},
                )
            connection_new_2 = connect(
                "test-instance",
                "database-new",
                **{**common, "project": "new-project"},
            )
            try:
                self.assertFalse(thread_old.is_alive())
                transport_old_close_spy.assert_called_once_with()
                self.assertFalse(connection_new_1._own_pool)
                self.assertFalse(connection_new_1._own_client)
                self.assertIs(
                    connection_new_1.spanner_client, connection_new_2.spanner_client
                )
                self.assertIs(connection_new_1.database, connection_new_2.database)
                with connection_new_2.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
            finally:
                connection_new_1.close()
                connection_new_2.close()
