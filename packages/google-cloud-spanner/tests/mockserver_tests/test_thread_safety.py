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

"""Mock Spanner Server concurrency tests for shared Client and Database handles."""

from __future__ import annotations

import asyncio
import inspect
import threading
from unittest import mock

from google.cloud.spanner_admin_database_v1 import (
    DatabaseAdminAsyncClient,
    DatabaseAdminClient,
)
from google.cloud.spanner_admin_database_v1.types import (
    DatabaseDialect,
    GetDatabaseDdlRequest,
    GetDatabaseRequest,
    UpdateDatabaseDdlRequest,
)
from google.cloud.spanner_dbapi.parsed_statement import AutocommitDmlMode
from google.cloud.spanner_v1 import (
    BurstyPool,
    CreateSessionRequest,
    ExecuteSqlRequest,
    SpannerClient,
)
from google.cloud.spanner_v1._async.pool import BurstyPool as AsyncBurstyPool
from google.cloud.spanner_v1.services.spanner.async_client import (
    SpannerAsyncClient,
)
from tests._concurrency import run_concurrent_threads
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    add_select1_result,
    add_update_count,
)


def _iter_admin_transports(client):
    if client is None:
        return
    for attribute_name in ("_database_admin_api", "_instance_admin_api"):
        admin_api = getattr(client, attribute_name, None)
        transport = getattr(admin_api, "transport", None) if admin_api else None
        if transport is not None and hasattr(transport, "close"):
            yield transport


class TestSyncThreadSafetyMockServer(MockServerTestBase):
    def tearDown(self):
        client = self._client
        try:
            super().tearDown()
        finally:
            for transport in _iter_admin_transports(client):
                transport.close()

    def test_concurrent_cold_start_queries_and_pdml_create_single_spanner_api(self):
        add_select1_result()
        pdml_sql = "UPDATE Singers SET Name = 'Updated' WHERE SingerId > 0"
        add_update_count(pdml_sql, 2, dml_mode=AutocommitDmlMode.PARTITIONED_NON_ATOMIC)

        database = self.create_database(pool=BurstyPool())
        lock = threading.Lock()
        observed_apis = []

        def worker(index: int) -> None:
            if index % 2 == 0:
                with database.snapshot() as snapshot:
                    self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])
            else:
                self.assertEqual(database.execute_partitioned_dml(pdml_sql), 2)
            with lock:
                observed_apis.append(database.spanner_api)

        with mock.patch(
            "google.cloud.spanner_v1.database.SpannerClient", wraps=SpannerClient
        ) as spanner_client_spy:
            run_concurrent_threads(6, worker, join_timeout=10.0)

        self.assertEqual(spanner_client_spy.call_count, 1)
        self.assertTrue(all(api is observed_apis[0] for api in observed_apis))
        requests = self.spanner_service.requests
        self.assertEqual(
            sum(isinstance(request, CreateSessionRequest) for request in requests), 1
        )
        self.assertEqual(
            sum(isinstance(request, ExecuteSqlRequest) for request in requests), 6
        )

    def test_concurrent_ddl_and_dialect_reload_create_single_admin_api(self):
        self.database_admin_service.database_dialect = DatabaseDialect.POSTGRESQL
        expected_ddl = ["CREATE TABLE Singers (SingerId bigint primary key)"]
        self.database_admin_service.ddl_statements = expected_ddl
        database = self.create_database(pool=BurstyPool())
        lock = threading.Lock()
        observed_apis, observed_schemas = [], []

        def worker(index: int) -> None:
            if index < 4:
                schema = database.default_schema_name
                with lock:
                    observed_schemas.append(schema)
            else:
                database.update_ddl(
                    ["CREATE TABLE Albums (AlbumId bigint primary key)"]
                ).result(timeout=5.0)
            with lock:
                observed_apis.append(self.client.database_admin_api)

        with mock.patch(
            "google.cloud.spanner_v1.client.DatabaseAdminClient",
            wraps=DatabaseAdminClient,
        ) as admin_client_spy:
            run_concurrent_threads(6, worker, join_timeout=10.0)

        self.assertEqual(admin_client_spy.call_count, 1)

        self.assertEqual(observed_schemas, ["public"] * 4)
        self.assertEqual(database.ddl_statements, tuple(expected_ddl))
        self.assertTrue(all(api is observed_apis[0] for api in observed_apis))
        admin_requests = self.database_admin_service.requests
        self.assertEqual(
            sum(isinstance(request, GetDatabaseRequest) for request in admin_requests),
            1,
        )
        self.assertEqual(
            sum(
                isinstance(request, GetDatabaseDdlRequest) for request in admin_requests
            ),
            1,
        )
        self.assertEqual(
            sum(
                isinstance(request, UpdateDatabaseDdlRequest)
                for request in admin_requests
            ),
            2,
        )

    def test_close_stops_maintenance_thread_and_rejects_subsequent_checkout(self):
        add_select1_result()
        database = self.create_database(pool=BurstyPool())
        with database.snapshot() as snapshot:
            self.assertEqual(list(snapshot.execute_sql("select 1")), [[1]])

        maintenance_thread = database._sessions_manager._multiplexed_session_thread
        self.assertTrue(maintenance_thread.is_alive())
        database.close()
        self.assertFalse(maintenance_thread.is_alive())
        self.assertIsNone(database._sessions_manager._multiplexed_session_thread)

        with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
            with database.snapshot():
                pass


class TestAsyncThreadSafetyMockServer(AsyncMockServerTestBase):
    async def asyncTearDown(self):
        client = self._client
        try:
            await super().asyncTearDown()
        finally:
            for transport in _iter_admin_transports(client):
                result = transport.close()
                if inspect.isawaitable(result):
                    await result

    async def test_concurrent_async_queries_reload_and_clean_close(self):
        add_select1_result()
        self.database_admin_service.database_dialect = DatabaseDialect.POSTGRESQL
        database = await self.create_database(pool=AsyncBurstyPool())

        async def run_query():
            async with database.snapshot() as snapshot:
                return [row async for row in await snapshot.execute_sql("select 1")]

        with (
            mock.patch(
                "google.cloud.spanner_v1._async.database.SpannerClient",
                wraps=SpannerAsyncClient,
            ) as spanner_client_spy,
            mock.patch(
                "google.cloud.spanner_v1._async.client.DatabaseAdminClient",
                wraps=DatabaseAdminAsyncClient,
            ) as admin_client_spy,
        ):
            results = await asyncio.wait_for(
                asyncio.gather(*(run_query() for _ in range(4)), database.reload()),
                timeout=10.0,
            )
        self.assertEqual(spanner_client_spy.call_count, 1)
        self.assertEqual(admin_client_spy.call_count, 1)
        self.assertEqual(results[:4], [[[1]]] * 4)
        self.assertEqual(database.database_dialect, DatabaseDialect.POSTGRESQL)
        self.assertEqual(
            sum(
                isinstance(request, CreateSessionRequest)
                for request in self.spanner_service.requests
            ),
            1,
        )

        maintenance_task = database._sessions_manager._multiplexed_session_thread
        await database.close()
        self.assertTrue(maintenance_task.done())
        self.assertIsNone(database._sessions_manager._multiplexed_session_thread)

        with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
            async with database.snapshot():
                pass
