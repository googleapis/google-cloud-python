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

import os
from unittest import mock

from google.cloud.exceptions import NotFound
from google.rpc import code_pb2

from google.cloud.spanner_v1 import (
    BatchCreateSessionsRequest,
    BurstyPool,
    CreateSessionRequest,
    FixedSizePool,
    GetSessionRequest,
    PingingPool,
    TypeCode,
)
from google.cloud.spanner_v1._async.database_sessions_manager import (
    TransactionType as AsyncTransactionType,
)
from google.cloud.spanner_v1._async.pool import BurstyPool as AsyncBurstyPool
from google.cloud.spanner_v1._async.pool import FixedSizePool as AsyncFixedSizePool
from google.cloud.spanner_v1._async.pool import PingingPool as AsyncPingingPool
from google.cloud.spanner_v1._async.session import Session as AsyncSession
from google.cloud.spanner_v1.database_sessions_manager import (
    DatabaseSessionsManager,
    TransactionType,
)
from google.cloud.spanner_v1.session import Session
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    _make_status,
    add_single_result,
)


class _PoolBindingAssertionsMixin:
    """Shared synchronous assertions for pool binding and role propagation."""

    @staticmethod
    def _multiplexed_env(enabled: bool):
        return mock.patch.dict(
            os.environ,
            {
                DatabaseSessionsManager._ENV_VAR_MULTIPLEXED: (
                    "true" if enabled else "false"
                )
            },
        )

    def _get_create_session_requests(self):
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, CreateSessionRequest)
        ]

    def _assert_pool_bound(self, database, expected_pool_role: str):
        self.assertEqual(database._pool.database_role, expected_pool_role)
        self.assertIs(database._pool._database, database)

    def _assert_batch_create_role(self, expected_role: str):
        batch_create_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, BatchCreateSessionsRequest)
        ]
        self.assertEqual(len(batch_create_requests), 1)
        self.assertEqual(
            batch_create_requests[0].session_template.creator_role, expected_role
        )

    def _assert_session_role(self, session, expected_role: str):
        self.assertEqual(session.database_role, expected_role)
        self.assertIn(session.name, self.spanner_service.sessions)
        server_session = self.spanner_service.sessions[session.name]
        self.assertEqual(server_session.creator_role, expected_role)

    def _assert_create_session_role(self, expected_role: str):
        create_session_requests = self._get_create_session_requests()
        self.assertEqual(len(create_session_requests), 1)
        self.assertEqual(create_session_requests[0].session.creator_role, expected_role)

    def _assert_multiplexed_session_role(self, session, expected_role):
        self.assertTrue(session.is_multiplexed)
        self.assertEqual(session.database_role, expected_role)
        self.assertIn(session.name, self.spanner_service.sessions)
        server_session = self.spanner_service.sessions[session.name]
        self.assertEqual(server_session.creator_role, expected_role or "")
        create_session_requests = self._get_create_session_requests()
        self.assertEqual(len(create_session_requests), 1)
        self.assertTrue(create_session_requests[0].session.multiplexed)
        self.assertEqual(
            create_session_requests[0].session.creator_role, expected_role or ""
        )


class TestPoolBinding(_PoolBindingAssertionsMixin, MockServerTestBase):
    def test_database_binding_of_fixed_size_pool(self):
        pool = FixedSizePool(
            size=1,
            default_timeout=500,
            database_role="parent",
        )
        database = self.instance.database("fixed_size_db", pool=pool)
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            pool.put(session)

    def test_database_binding_of_pinging_pool(self):
        pool = PingingPool(
            size=1,
            default_timeout=500,
            ping_interval=100,
            database_role="parent",
        )
        database = self.instance.database("binding_db", pool=pool)
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            pool.put(session)

    def test_database_binding_of_bursty_pool(self):
        pool = BurstyPool(
            target_size=1,
            database_role="parent",
        )
        database = self.instance.database("bursty_db", pool=pool)
        self._assert_pool_bound(database, "parent")

        session = pool.get()
        try:
            self._assert_session_role(session, "parent")
            self._assert_create_session_role("parent")
        finally:
            pool.put(session)

    def test_database_binding_bursty_pool_role_precedence(self):
        pool = BurstyPool(
            target_size=1,
            database_role="pool-role",
        )
        database = self.instance.database(
            "bursty_precedence_db", pool=pool, database_role="database-role"
        )
        self.assertEqual(database.database_role, "database-role")
        self._assert_pool_bound(database, "pool-role")

        session = pool.get()
        try:
            self._assert_session_role(session, "pool-role")
            self._assert_create_session_role("pool-role")
        finally:
            pool.put(session)

    def test_database_binding_with_database_role_on_database(self):
        pool = FixedSizePool(
            size=1,
            default_timeout=500,
        )
        database = self.instance.database(
            "db_role_on_database", pool=pool, database_role="parent"
        )
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            pool.put(session)

    def test_database_binding_pinging_pool_inherits_database_role(self):
        pool = PingingPool(
            size=1,
            default_timeout=500,
            ping_interval=100,
        )
        database = self.instance.database(
            "pinging_inherits_db", pool=pool, database_role="parent"
        )
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            pool.put(session)

    def test_database_binding_bursty_pool_inherits_database_role(self):
        pool = BurstyPool(
            target_size=1,
        )
        database = self.instance.database(
            "bursty_inherits_db", pool=pool, database_role="parent"
        )
        self._assert_pool_bound(database, "parent")

        session = pool.get()
        try:
            self._assert_session_role(session, "parent")
            self._assert_create_session_role("parent")
        finally:
            pool.put(session)

    def test_database_binding_pool_role_precedence(self):
        pool = FixedSizePool(
            size=1,
            default_timeout=500,
            database_role="pool-role",
        )
        database = self.instance.database(
            "role_precedence_db", pool=pool, database_role="database-role"
        )
        self.assertEqual(database.database_role, "database-role")
        self._assert_pool_bound(database, "pool-role")
        self._assert_batch_create_role("pool-role")

        session = pool.get()
        try:
            self._assert_session_role(session, "pool-role")
        finally:
            pool.put(session)

    def test_database_session_factory_database_role(self):
        database = self.instance.database(
            "session_factory_db", database_role="database-role"
        )
        with self._multiplexed_env(False):
            session = database.session(database_role="session-role")
            session.create()
        self._assert_session_role(session, "session-role")
        self._assert_create_session_role("session-role")

    def test_pinging_pool_recreates_expired_session_with_pool_role(self):
        pool = PingingPool(
            size=1,
            default_timeout=500,
            ping_interval=-1,
            database_role="pool-role",
        )
        database = self.instance.database("pinging_recreate_db", pool=pool)
        self._assert_pool_bound(database, "pool-role")
        self._assert_batch_create_role("pool-role")
        self.spanner_service.clear_requests()

        with mock.patch.object(Session, "exists", return_value=False):
            session = pool.get()
        try:
            self._assert_session_role(session, "pool-role")
            self._assert_create_session_role("pool-role")
        finally:
            pool.put(session)

    def test_snapshot_checkout_not_found_recovery_preserves_pool_role(self):
        pool = BurstyPool(target_size=1, database_role="pool-role")
        database = self.instance.database("snapshot_recovery_db", pool=pool)
        self._assert_pool_bound(database, "pool-role")

        with self._multiplexed_env(False):
            with mock.patch.object(Session, "exists", return_value=False):
                with self.assertRaises(NotFound):
                    with database.snapshot():
                        raise NotFound("Session not found")

        create_requests = self._get_create_session_requests()
        self.assertEqual(len(create_requests), 2)
        for req in create_requests:
            self.assertEqual(req.session.creator_role, "pool-role")

        with mock.patch.object(Session, "exists", return_value=True):
            recovered = pool.get()
        try:
            self._assert_session_role(recovered, "pool-role")
        finally:
            pool.put(recovered)

    def test_multiplexed_session_uses_pool_database_role(self):
        pool = BurstyPool(target_size=1, database_role="parent")
        database = self.instance.database("mux_pool_role_db", pool=pool)
        self.addCleanup(database.close)
        self._assert_pool_bound(database, "parent")

        with self._multiplexed_env(True):
            session = database.sessions_manager.get_session(TransactionType.READ_ONLY)
            self._assert_multiplexed_session_role(session, "parent")

            self.spanner_service.clear_requests()
            self.assertTrue(database.sessions_manager._rotate_multiplexed_session())
            rotated = database.sessions_manager.get_session(TransactionType.READ_ONLY)
            self._assert_multiplexed_session_role(rotated, "parent")

    def test_multiplexed_session_database_role_precedence(self):
        pool = FixedSizePool(size=1, default_timeout=500, database_role="pool-role")
        database = self.instance.database(
            "mux_precedence_db", pool=pool, database_role="database-role"
        )
        self.addCleanup(database.close)
        self.spanner_service.clear_requests()

        with self._multiplexed_env(True):
            session = database.sessions_manager.get_session(TransactionType.READ_ONLY)
        self._assert_multiplexed_session_role(session, "database-role")

    def test_multiplexed_session_shared_pool_does_not_leak_role(self):
        shared_pool = BurstyPool(target_size=1)
        db_admin = self.instance.database(
            "mux_shared_admin_db", pool=shared_pool, database_role="admin-role"
        )
        db_none = self.instance.database("mux_shared_none_db", pool=shared_pool)
        self.addCleanup(db_admin.close)
        self.addCleanup(db_none.close)

        with self._multiplexed_env(True):
            for db, expected_role in ((db_admin, "admin-role"), (db_none, None)):
                self.spanner_service.clear_requests()
                session = db.sessions_manager.get_session(TransactionType.READ_ONLY)
                self._assert_multiplexed_session_role(session, expected_role)

    def test_multiplexed_checkout_not_found_skips_get_session_and_pool_recreation(self):
        pool = BurstyPool(target_size=1)
        database = self.instance.database("mux_not_found_db", pool=pool)
        self.addCleanup(database.close)

        add_single_result("SELECT id FROM empty_table", "id", TypeCode.INT64, [])
        # Configure GetSession to fail with NOT_FOUND so any unintended
        # session.exists() check would also trigger legacy pool recreation.
        for _ in range(3):
            self.spanner_service.mock_spanner.add_error(
                "GetSession",
                _make_status(code_pb2.NOT_FOUND, "Session not found"),
            )

        with self.assertRaisesRegex(NotFound, "No rows matched the given query."):
            with database.snapshot() as snapshot:
                snapshot.execute_sql("SELECT id FROM empty_table").one()

        self.spanner_service.mock_spanner.add_error(
            "ExecuteStreamingSql",
            _make_status(code_pb2.NOT_FOUND, "Table not found: MissingTable"),
        )
        with self.assertRaisesRegex(NotFound, "Table not found: MissingTable"):
            with database.snapshot() as snapshot:
                list(snapshot.execute_sql("SELECT * FROM MissingTable"))

        self.spanner_service.mock_spanner.add_error(
            "BatchWrite",
            _make_status(code_pb2.NOT_FOUND, "Table not found: MissingTable"),
        )
        with self.assertRaisesRegex(NotFound, "Table not found: MissingTable"):
            with database.mutation_groups() as groups:
                groups.group().insert("MissingTable", ["id"], [[1]])
                list(groups.batch_write())

        get_session_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, GetSessionRequest)
        ]
        self.assertEqual(get_session_requests, [])
        create_requests = self._get_create_session_requests()
        self.assertEqual(len(create_requests), 1)
        self.assertTrue(create_requests[0].session.multiplexed)
        self.assertTrue(pool._sessions.empty())


class TestPoolBindingAsync(_PoolBindingAssertionsMixin, AsyncMockServerTestBase):
    async def test_async_database_binding_of_fixed_size_pool(self):
        pool = AsyncFixedSizePool(
            size=1,
            default_timeout=500,
            database_role="parent",
        )
        database = await self.create_database("fixed_size_db", pool=pool)
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = await pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            await pool.put(session)

    async def test_async_database_binding_of_pinging_pool(self):
        pool = AsyncPingingPool(
            size=1,
            default_timeout=500,
            ping_interval=100,
            database_role="parent",
        )
        database = await self.create_database("binding_db", pool=pool)
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = await pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            await pool.put(session)

    async def test_async_database_binding_of_bursty_pool(self):
        pool = AsyncBurstyPool(
            target_size=1,
            database_role="parent",
        )
        database = await self.create_database("bursty_db", pool=pool)
        self._assert_pool_bound(database, "parent")

        session = await pool.get()
        try:
            self._assert_session_role(session, "parent")
            self._assert_create_session_role("parent")
        finally:
            await pool.put(session)

    async def test_async_database_binding_bursty_pool_role_precedence(self):
        pool = AsyncBurstyPool(
            target_size=1,
            database_role="pool-role",
        )
        database = await self.create_database(
            "bursty_precedence_db", pool=pool, database_role="database-role"
        )
        self.assertEqual(database.database_role, "database-role")
        self._assert_pool_bound(database, "pool-role")

        session = await pool.get()
        try:
            self._assert_session_role(session, "pool-role")
            self._assert_create_session_role("pool-role")
        finally:
            await pool.put(session)

    async def test_async_database_binding_with_database_role_on_database(self):
        pool = AsyncFixedSizePool(
            size=1,
            default_timeout=500,
        )
        database = await self.create_database(
            "db_role_on_database", pool=pool, database_role="parent"
        )
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = await pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            await pool.put(session)

    async def test_async_database_binding_pinging_pool_inherits_database_role(self):
        pool = AsyncPingingPool(
            size=1,
            default_timeout=500,
            ping_interval=100,
        )
        database = await self.create_database(
            "pinging_inherits_db", pool=pool, database_role="parent"
        )
        self._assert_pool_bound(database, "parent")
        self._assert_batch_create_role("parent")

        session = await pool.get()
        try:
            self._assert_session_role(session, "parent")
        finally:
            await pool.put(session)

    async def test_async_database_binding_bursty_pool_inherits_database_role(self):
        pool = AsyncBurstyPool(
            target_size=1,
        )
        database = await self.create_database(
            "bursty_inherits_db", pool=pool, database_role="parent"
        )
        self._assert_pool_bound(database, "parent")

        session = await pool.get()
        try:
            self._assert_session_role(session, "parent")
            self._assert_create_session_role("parent")
        finally:
            await pool.put(session)

    async def test_async_database_binding_pool_role_precedence(self):
        pool = AsyncFixedSizePool(
            size=1,
            default_timeout=500,
            database_role="pool-role",
        )
        database = await self.create_database(
            "role_precedence_db", pool=pool, database_role="database-role"
        )
        self.assertEqual(database.database_role, "database-role")
        self._assert_pool_bound(database, "pool-role")
        self._assert_batch_create_role("pool-role")

        session = await pool.get()
        try:
            self._assert_session_role(session, "pool-role")
        finally:
            await pool.put(session)

    async def test_async_database_session_factory_database_role(self):
        database = await self.create_database(
            "session_factory_db",
            pool=AsyncBurstyPool(target_size=1),
            database_role="database-role",
        )
        with self._multiplexed_env(False):
            session = database.session(database_role="session-role")
            await session.create()
        self._assert_session_role(session, "session-role")
        self._assert_create_session_role("session-role")

    async def test_async_pinging_pool_recreates_expired_session_with_pool_role(self):
        pool = AsyncPingingPool(
            size=1,
            default_timeout=500,
            ping_interval=-1,
            database_role="pool-role",
        )
        database = await self.create_database("pinging_recreate_db", pool=pool)
        self._assert_pool_bound(database, "pool-role")
        self._assert_batch_create_role("pool-role")
        self.spanner_service.clear_requests()

        with mock.patch.object(
            AsyncSession, "exists", new=mock.AsyncMock(return_value=False)
        ):
            session = await pool.get()
        try:
            self._assert_session_role(session, "pool-role")
            self._assert_create_session_role("pool-role")
        finally:
            await pool.put(session)

    async def test_async_snapshot_checkout_not_found_recovery_preserves_pool_role(self):
        pool = AsyncBurstyPool(target_size=1, database_role="pool-role")
        database = await self.create_database("snapshot_recovery_db", pool=pool)
        self._assert_pool_bound(database, "pool-role")

        with self._multiplexed_env(False):
            with mock.patch.object(
                AsyncSession, "exists", new=mock.AsyncMock(return_value=False)
            ):
                with self.assertRaises(NotFound):
                    async with database.snapshot():
                        raise NotFound("Session not found")

        create_requests = self._get_create_session_requests()
        self.assertEqual(len(create_requests), 2)
        for req in create_requests:
            self.assertEqual(req.session.creator_role, "pool-role")

        with mock.patch.object(
            AsyncSession, "exists", new=mock.AsyncMock(return_value=True)
        ):
            recovered = await pool.get()
        try:
            self._assert_session_role(recovered, "pool-role")
        finally:
            await pool.put(recovered)

    async def test_async_multiplexed_session_uses_pool_database_role(self):
        pool = AsyncBurstyPool(target_size=1, database_role="parent")
        database = await self.create_database("mux_pool_role_db", pool=pool)
        self._assert_pool_bound(database, "parent")

        with self._multiplexed_env(True):
            session = await database.sessions_manager.get_session(
                AsyncTransactionType.READ_ONLY
            )
            self._assert_multiplexed_session_role(session, "parent")

            self.spanner_service.clear_requests()
            self.assertTrue(
                await database.sessions_manager._rotate_multiplexed_session()
            )
            rotated = await database.sessions_manager.get_session(
                AsyncTransactionType.READ_ONLY
            )
            self._assert_multiplexed_session_role(rotated, "parent")

    async def test_async_multiplexed_session_database_role_precedence(self):
        pool = AsyncFixedSizePool(
            size=1, default_timeout=500, database_role="pool-role"
        )
        database = await self.create_database(
            "mux_precedence_db", pool=pool, database_role="database-role"
        )
        self.spanner_service.clear_requests()

        with self._multiplexed_env(True):
            session = await database.sessions_manager.get_session(
                AsyncTransactionType.READ_ONLY
            )
        self._assert_multiplexed_session_role(session, "database-role")

    async def test_async_multiplexed_session_shared_pool_does_not_leak_role(self):
        shared_pool = AsyncBurstyPool(target_size=1)
        db_admin = await self.create_database(
            "mux_shared_admin_db", pool=shared_pool, database_role="admin-role"
        )
        db_none = await self.create_database("mux_shared_none_db", pool=shared_pool)

        with self._multiplexed_env(True):
            for db, expected_role in ((db_admin, "admin-role"), (db_none, None)):
                self.spanner_service.clear_requests()
                session = await db.sessions_manager.get_session(
                    AsyncTransactionType.READ_ONLY
                )
                self._assert_multiplexed_session_role(session, expected_role)

    async def test_async_multiplexed_checkout_not_found_skips_get_session_and_pool_recreation(
        self,
    ):
        pool = AsyncBurstyPool(target_size=1)
        database = await self.create_database("mux_not_found_db", pool=pool)

        add_single_result("SELECT id FROM empty_table", "id", TypeCode.INT64, [])
        for _ in range(3):
            self.spanner_service.mock_spanner.add_error(
                "GetSession",
                _make_status(code_pb2.NOT_FOUND, "Session not found"),
            )

        with self.assertRaisesRegex(NotFound, "No rows matched the given query."):
            async with database.snapshot() as snapshot:
                results = await snapshot.execute_sql("SELECT id FROM empty_table")
                await results.one()

        self.spanner_service.mock_spanner.add_error(
            "ExecuteStreamingSql",
            _make_status(code_pb2.NOT_FOUND, "Table not found: MissingTable"),
        )
        with self.assertRaisesRegex(NotFound, "Table not found: MissingTable"):
            async with database.snapshot() as snapshot:
                results = await snapshot.execute_sql("SELECT * FROM MissingTable")
                _ = [row async for row in results]

        self.spanner_service.mock_spanner.add_error(
            "BatchWrite",
            _make_status(code_pb2.NOT_FOUND, "Table not found: MissingTable"),
        )
        with self.assertRaisesRegex(NotFound, "Table not found: MissingTable"):
            async with database.mutation_groups() as groups:
                groups.group().insert("MissingTable", ["id"], [[1]])
                responses = await groups.batch_write()
                _ = [response async for response in responses]

        get_session_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, GetSessionRequest)
        ]
        self.assertEqual(get_session_requests, [])
        create_requests = self._get_create_session_requests()
        self.assertEqual(len(create_requests), 1)
        self.assertTrue(create_requests[0].session.multiplexed)
        self.assertTrue(pool._sessions.empty())
