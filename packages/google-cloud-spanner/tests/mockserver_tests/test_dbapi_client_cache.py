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

import json
import logging
import os
import tempfile
import threading
from unittest import mock

from google.api_core.client_options import ClientOptions
from google.auth.credentials import AnonymousCredentials
from google.oauth2 import service_account

from google.cloud.spanner_dbapi import close_client_cache, connect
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
            self.assertTrue(logger_connection_1._own_pool)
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
        finally:
            cached_connection.close()
            for uncached_connection in (
                pool_connection_1,
                pool_connection_2,
                logger_connection_1,
                logger_connection_2,
            ):
                uncached_connection.close()
            custom_pool_1.clear()
            custom_pool_2.clear()
            for uncached_connection in (
                pool_connection_1,
                pool_connection_2,
                logger_connection_1,
                logger_connection_2,
            ):
                self._close_database_and_transport(uncached_connection.database)

        # 3. Disabled multiplexed sessions (via real env vars) bypass cache and
        #    preserve _own_pool clearing.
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
                with legacy_connection.cursor() as cursor:
                    cursor.execute("select 1")
                    self.assertEqual(cursor.fetchall(), [(1,)])
                legacy_connection.commit()
                legacy_connection.close()
            finally:
                self._close_database_and_transport(legacy_connection.database)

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
