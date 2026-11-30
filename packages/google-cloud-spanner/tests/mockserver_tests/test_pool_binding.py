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

from google.cloud import spanner_dbapi
from google.cloud.spanner_v1 import (
    BatchCreateSessionsRequest,
    BurstyPool,
    CreateSessionRequest,
    FixedSizePool,
    PingingPool,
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

    def _assert_pool_bound(self, database, expected_pool_role: str | None):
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

    def _assert_session_role(self, session, expected_role: str | None):
        self.assertEqual(session.database_role, expected_role)
        self.assertIn(session.name, self.spanner_service.sessions)
        server_session = self.spanner_service.sessions[session.name]
        self.assertEqual(server_session.creator_role, expected_role or "")

    def _assert_create_session_role(
        self, expected_role: str | None, expected_multiplexed: bool | None = None
    ):
        create_session_requests = self._get_create_session_requests()
        self.assertEqual(len(create_session_requests), 1)
        self.assertEqual(
            create_session_requests[0].session.creator_role, expected_role or ""
        )
        if expected_multiplexed is not None:
            self.assertEqual(
                create_session_requests[0].session.multiplexed, expected_multiplexed
            )

    def _assert_multiplexed_session_role(self, session, expected_role: str | None):
        self.assertTrue(session.is_multiplexed)
        self._assert_session_role(session, expected_role)
        self._assert_create_session_role(expected_role, expected_multiplexed=True)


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
            self._assert_create_session_role("parent", expected_multiplexed=False)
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
            self._assert_create_session_role("pool-role", expected_multiplexed=False)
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
            self._assert_create_session_role("parent", expected_multiplexed=False)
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
        self._assert_create_session_role("session-role", expected_multiplexed=False)

    def test_database_session_factory_inherits_pool_database_role(self):
        pool = BurstyPool(target_size=1, database_role="pool-role")
        database = self.instance.database("session_factory_pool_db", pool=pool)
        with self._multiplexed_env(False):
            session = database.session()
            session.create()
        self._assert_session_role(session, "pool-role")
        self._assert_create_session_role("pool-role", expected_multiplexed=False)

    def test_multiplexed_session_uses_pool_database_role(self):
        pool = BurstyPool(
            target_size=1,
            database_role="parent",
        )
        database = self.instance.database("mux_pool_role_db", pool=pool)
        self.addCleanup(database.close)
        self._assert_pool_bound(database, "parent")

        with self._multiplexed_env(True):
            session = database.sessions_manager.get_session(TransactionType.READ_ONLY)
        self._assert_multiplexed_session_role(session, "parent")

    def test_multiplexed_session_pool_role_precedence(self):
        pool = FixedSizePool(
            size=1,
            default_timeout=500,
            database_role="pool-role",
        )
        database = self.instance.database(
            "mux_precedence_db", pool=pool, database_role="database-role"
        )
        self.addCleanup(database.close)
        self.assertEqual(database.database_role, "database-role")
        self._assert_pool_bound(database, "pool-role")
        self._assert_batch_create_role("pool-role")

        with self._multiplexed_env(True):
            session = database.sessions_manager.get_session(TransactionType.READ_ONLY)
        self._assert_multiplexed_session_role(session, "pool-role")

    def test_shared_pool_does_not_leak_role_across_databases(self):
        # Verify both bind orders: broad -> restricted -> None, and restricted -> broad.
        for order in (
            [
                ("admin_db", "admin-role"),
                ("restricted_db", "restricted-role"),
                ("none_db", None),
            ],
            [("restricted_db_2", "restricted-role"), ("admin_db_2", "admin-role")],
        ):
            with self.subTest(order=order):
                self.spanner_service.clear_requests()
                shared_pool = BurstyPool(target_size=1)
                databases = []
                for db_id, role in order:
                    db = self.instance.database(
                        db_id, pool=shared_pool, database_role=role
                    )
                    self.addCleanup(db.close)
                    databases.append((db, role))

                with self._multiplexed_env(True):
                    for db, expected_role in databases:
                        # Initial multiplexed session creation
                        self.spanner_service.clear_requests()
                        session = db.sessions_manager.get_session(
                            TransactionType.READ_ONLY
                        )
                        self._assert_multiplexed_session_role(session, expected_role)

                        # 7-day multiplexed session rotation
                        self.spanner_service.clear_requests()
                        self.assertTrue(
                            db.sessions_manager._rotate_multiplexed_session()
                        )
                        rotated = db.sessions_manager.get_session(
                            TransactionType.READ_ONLY
                        )
                        self._assert_multiplexed_session_role(rotated, expected_role)

                with self._multiplexed_env(False):
                    for db, expected_role in databases:
                        self.spanner_service.clear_requests()
                        direct_session = db.session()
                        direct_session.create()
                        self._assert_session_role(direct_session, expected_role)
                        self._assert_create_session_role(
                            expected_role, expected_multiplexed=False
                        )

    def test_shared_pool_explicit_role_wins_across_databases(self):
        shared_pool = BurstyPool(target_size=1, database_role="pool-role")
        db_admin = self.instance.database(
            "shared_explicit_admin", pool=shared_pool, database_role="admin-role"
        )
        db_restricted = self.instance.database(
            "shared_explicit_restricted",
            pool=shared_pool,
            database_role="restricted-role",
        )
        self.addCleanup(db_admin.close)
        self.addCleanup(db_restricted.close)

        with self._multiplexed_env(True):
            for db in (db_admin, db_restricted):
                self.spanner_service.clear_requests()
                session = db.sessions_manager.get_session(TransactionType.READ_ONLY)
                self._assert_multiplexed_session_role(session, "pool-role")

                self.spanner_service.clear_requests()
                self.assertTrue(db.sessions_manager._rotate_multiplexed_session())
                rotated = db.sessions_manager.get_session(TransactionType.READ_ONLY)
                self._assert_multiplexed_session_role(rotated, "pool-role")

        with self._multiplexed_env(False):
            for db in (db_admin, db_restricted):
                self.spanner_service.clear_requests()
                direct_session = db.session()
                direct_session.create()
                self._assert_session_role(direct_session, "pool-role")
                self._assert_create_session_role(
                    "pool-role", expected_multiplexed=False
                )

    def test_dbapi_shared_pool_does_not_leak_role(self):
        shared_pool = BurstyPool(target_size=1)
        conn_admin = spanner_dbapi.connect(
            self.instance.instance_id,
            "dbapi_shared_db",
            client=self.client,
            pool=shared_pool,
            database_role="admin-role",
        )
        conn_restricted = spanner_dbapi.connect(
            self.instance.instance_id,
            "dbapi_shared_db",
            client=self.client,
            pool=shared_pool,
            database_role="restricted-role",
        )
        conn_none = spanner_dbapi.connect(
            self.instance.instance_id,
            "dbapi_shared_db",
            client=self.client,
            pool=shared_pool,
        )
        for conn in (conn_admin, conn_restricted, conn_none):
            self.addCleanup(conn.database.close)

        with self._multiplexed_env(True):
            for conn, expected_role in (
                (conn_admin, "admin-role"),
                (conn_restricted, "restricted-role"),
                (conn_none, None),
            ):
                self.spanner_service.clear_requests()
                session = conn.database.sessions_manager.get_session(
                    TransactionType.READ_ONLY
                )
                self._assert_multiplexed_session_role(session, expected_role)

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
            self._assert_create_session_role("pool-role", expected_multiplexed=False)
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
            self.assertFalse(req.session.multiplexed)

        with mock.patch.object(Session, "exists", return_value=True):
            recovered = pool.get()
        try:
            self._assert_session_role(recovered, "pool-role")
        finally:
            pool.put(recovered)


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
            self._assert_create_session_role("parent", expected_multiplexed=False)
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
            self._assert_create_session_role("pool-role", expected_multiplexed=False)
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
            self._assert_create_session_role("parent", expected_multiplexed=False)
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
        self._assert_create_session_role("session-role", expected_multiplexed=False)

    async def test_async_database_session_factory_inherits_pool_database_role(self):
        pool = AsyncBurstyPool(target_size=1, database_role="pool-role")
        database = await self.create_database("session_factory_pool_db", pool=pool)
        with self._multiplexed_env(False):
            session = database.session()
            await session.create()
        self._assert_session_role(session, "pool-role")
        self._assert_create_session_role("pool-role", expected_multiplexed=False)

    async def test_async_multiplexed_session_uses_pool_database_role(self):
        pool = AsyncBurstyPool(
            target_size=1,
            database_role="parent",
        )
        database = await self.create_database("mux_pool_role_db", pool=pool)
        self._assert_pool_bound(database, "parent")

        with self._multiplexed_env(True):
            session = await database.sessions_manager.get_session(
                AsyncTransactionType.READ_ONLY
            )
        self._assert_multiplexed_session_role(session, "parent")

    async def test_async_multiplexed_session_pool_role_precedence(self):
        pool = AsyncFixedSizePool(
            size=1,
            default_timeout=500,
            database_role="pool-role",
        )
        database = await self.create_database(
            "mux_precedence_db", pool=pool, database_role="database-role"
        )
        self.assertEqual(database.database_role, "database-role")
        self._assert_pool_bound(database, "pool-role")
        self._assert_batch_create_role("pool-role")

        with self._multiplexed_env(True):
            session = await database.sessions_manager.get_session(
                AsyncTransactionType.READ_ONLY
            )
        self._assert_multiplexed_session_role(session, "pool-role")

    async def test_async_shared_pool_does_not_leak_role_across_databases(self):
        for order in (
            [
                ("admin_db", "admin-role"),
                ("restricted_db", "restricted-role"),
                ("none_db", None),
            ],
            [("restricted_db_2", "restricted-role"), ("admin_db_2", "admin-role")],
        ):
            with self.subTest(order=order):
                self.spanner_service.clear_requests()
                shared_pool = AsyncBurstyPool(target_size=1)
                databases = []
                for db_id, role in order:
                    db = await self.create_database(
                        db_id, pool=shared_pool, database_role=role
                    )
                    databases.append((db, role))

                with self._multiplexed_env(True):
                    for db, expected_role in databases:
                        self.spanner_service.clear_requests()
                        session = await db.sessions_manager.get_session(
                            AsyncTransactionType.READ_ONLY
                        )
                        self._assert_multiplexed_session_role(session, expected_role)

                        self.spanner_service.clear_requests()
                        self.assertTrue(
                            await db.sessions_manager._rotate_multiplexed_session()
                        )
                        rotated = await db.sessions_manager.get_session(
                            AsyncTransactionType.READ_ONLY
                        )
                        self._assert_multiplexed_session_role(rotated, expected_role)

                with self._multiplexed_env(False):
                    for db, expected_role in databases:
                        self.spanner_service.clear_requests()
                        direct_session = db.session()
                        await direct_session.create()
                        self._assert_session_role(direct_session, expected_role)
                        self._assert_create_session_role(
                            expected_role, expected_multiplexed=False
                        )

    async def test_async_shared_pool_explicit_role_wins_across_databases(self):
        shared_pool = AsyncBurstyPool(target_size=1, database_role="pool-role")
        db_admin = await self.create_database(
            "shared_explicit_admin", pool=shared_pool, database_role="admin-role"
        )
        db_restricted = await self.create_database(
            "shared_explicit_restricted",
            pool=shared_pool,
            database_role="restricted-role",
        )

        with self._multiplexed_env(True):
            for db in (db_admin, db_restricted):
                self.spanner_service.clear_requests()
                session = await db.sessions_manager.get_session(
                    AsyncTransactionType.READ_ONLY
                )
                self._assert_multiplexed_session_role(session, "pool-role")

                self.spanner_service.clear_requests()
                self.assertTrue(await db.sessions_manager._rotate_multiplexed_session())
                rotated = await db.sessions_manager.get_session(
                    AsyncTransactionType.READ_ONLY
                )
                self._assert_multiplexed_session_role(rotated, "pool-role")

        with self._multiplexed_env(False):
            for db in (db_admin, db_restricted):
                self.spanner_service.clear_requests()
                direct_session = db.session()
                await direct_session.create()
                self._assert_session_role(direct_session, "pool-role")
                self._assert_create_session_role(
                    "pool-role", expected_multiplexed=False
                )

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
            self._assert_create_session_role("pool-role", expected_multiplexed=False)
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
            self.assertFalse(req.session.multiplexed)

        with mock.patch.object(
            AsyncSession, "exists", new=mock.AsyncMock(return_value=True)
        ):
            recovered = await pool.get()
        try:
            self._assert_session_role(recovered, "pool-role")
        finally:
            await pool.put(recovered)
