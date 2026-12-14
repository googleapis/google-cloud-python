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

"""Unit tests for thread-safe lazy init and teardown in async spanner_v1."""

from __future__ import annotations

import asyncio
import logging
import threading
import unittest
import uuid
from types import SimpleNamespace
from unittest import mock

from google.api_core.exceptions import InternalServerError

from google.cloud.spanner_admin_database_v1 import Database as DatabasePB
from google.cloud.spanner_admin_database_v1 import GetDatabaseDdlResponse
from google.cloud.spanner_admin_database_v1.types import DatabaseDialect
from google.cloud.spanner_v1._async import client as async_client_module
from google.cloud.spanner_v1._async import database as async_database_module
from google.cloud.spanner_v1._async.client import Client
from google.cloud.spanner_v1._async.database import Database
from google.cloud.spanner_v1._async.database_sessions_manager import (
    DatabaseSessionsManager,
    TransactionType,
)
from google.cloud.spanner_v1._helpers import _ThreadSafeLazyProperty
from tests._builders import build_scoped_credentials
from tests._concurrency import (
    SignalingAsyncLock,
    SignalingLock,
    run_concurrent_threads,
    start_worker,
)


class TestAsyncSpannerThreadSafety(unittest.IsolatedAsyncioTestCase):
    def _make_client(self) -> Client:
        return Client(
            project="test-project",
            credentials=build_scoped_credentials(),
            disable_builtin_metrics=True,
        )

    def _make_database(
        self, client: Client | None = None, database_id: str = "test-database"
    ) -> Database:
        target_client = client or self._make_client()
        return Database(database_id, target_client.instance("test-instance"))

    def test_client_admin_apis_are_lazy_and_single_init(self):
        for property_name in ("instance_admin_api", "database_admin_api"):
            descriptor = getattr(Client, property_name)
            self.assertIsInstance(descriptor, _ThreadSafeLazyProperty)
            self.assertIsInstance(descriptor, property)

        client = self._make_client()
        for property_name, lock_attribute, constructor_name in (
            ("instance_admin_api", "_instance_admin_api_lock", "InstanceAdminClient"),
            ("database_admin_api", "_database_admin_api_lock", "DatabaseAdminClient"),
        ):
            started, release, waiter_entering = (
                threading.Event(),
                threading.Event(),
                threading.Event(),
            )
            signaling_lock = SignalingLock(waiter_entering)
            setattr(client, lock_attribute, signaling_lock)
            calls = []

            def blocking_constructor(**_kwargs):
                calls.append(1)
                if len(calls) == 1:
                    started.set()
                    assert release.wait(timeout=5.0)
                else:
                    waiter_entering.set()
                return object()

            with mock.patch.object(
                async_client_module,
                constructor_name,
                side_effect=blocking_constructor,
            ) as admin_constructor:
                first_thread, first_outcome = start_worker(
                    lambda name=property_name: getattr(client, name)
                )
                self.assertTrue(started.wait(timeout=5.0))
                second_thread, second_outcome = start_worker(
                    lambda name=property_name: getattr(client, name)
                )
                self.assertTrue(waiter_entering.wait(timeout=5.0))
                release.set()
                for thread in (first_thread, second_thread):
                    thread.join(timeout=5.0)
                    self.assertFalse(thread.is_alive())

            admin_constructor.assert_called_once()
            self.assertNotIn("error", first_outcome)
            self.assertNotIn("error", second_outcome)
            self.assertIs(first_outcome["value"], second_outcome["value"])
            self.assertEqual(signaling_lock.enter_count, 2)

    def test_database_spanner_api_publishes_channel_id_and_caches_prefix(self):
        self.assertIsInstance(Database.spanner_api, _ThreadSafeLazyProperty)
        self.assertIsInstance(Database.spanner_api, property)

        database = self._make_database()
        self.assertFalse(hasattr(database, "_dialect_reload_lock"))

        # Before spanner_api initializes, _req_id_prefix is not cached.
        initial_prefix = database._req_id_prefix
        self.assertTrue(initial_prefix.endswith(".0."))
        self.assertNotIn("_req_id_prefix", database.__dict__)

        seen_api = []
        mid_init_prefixes = []

        class _FakeSpannerApi:
            def __init__(self):
                self._transport = object()

            @property
            def transport(self):
                seen_api.append(database._spanner_api)
                mid_init_prefixes.append(
                    (database._req_id_prefix, "_req_id_prefix" in database.__dict__)
                )
                return self._transport

        with mock.patch.object(
            async_database_module, "SpannerClient", return_value=_FakeSpannerApi()
        ):
            api = database.spanner_api

        self.assertIs(database._spanner_api, api)
        self.assertEqual(seen_api, [None])
        self.assertEqual(len(mid_init_prefixes), 1)
        self.assertTrue(mid_init_prefixes[0][0].endswith(".0."))
        self.assertFalse(mid_init_prefixes[0][1])
        self.assertGreater(database._channel_id, 0)

        cached_prefix = database._req_id_prefix
        self.assertTrue(cached_prefix.endswith(f".{database._channel_id}."))
        self.assertEqual(database.__dict__["_req_id_prefix"], cached_prefix)

        # Emulator / Omni leaves _channel_id == 0 but still caches after init.
        emulator_database = self._make_database()
        emulator_database._instance.emulator_host = "localhost:9010"
        scoped_grpc = SimpleNamespace(aio=SimpleNamespace(insecure_channel=mock.Mock()))
        with (
            mock.patch.object(async_database_module, "grpc", scoped_grpc),
            mock.patch.object(async_database_module, "SpannerGrpcTransport"),
            mock.patch.object(
                async_database_module, "SpannerClient", return_value=object()
            ),
        ):
            _ = emulator_database.spanner_api
        self.assertEqual(emulator_database._channel_id, 0)
        emulator_prefix = emulator_database._req_id_prefix
        self.assertTrue(emulator_prefix.endswith(".0."))
        self.assertEqual(emulator_database.__dict__["_req_id_prefix"], emulator_prefix)

    def test_database_logger_concurrent_init_attaches_single_handler(self):
        self.assertIsInstance(Database.logger, _ThreadSafeLazyProperty)
        self.assertIsInstance(Database.logger, property)

        database = self._make_database(database_id=f"test-logger-{uuid.uuid4().hex}")
        std_logger = logging.getLogger(database.name)
        previous_handlers = list(std_logger.handlers)
        previous_level = std_logger.level

        def cleanup_logger():
            for handler in list(std_logger.handlers):
                if handler not in previous_handlers:
                    std_logger.removeHandler(handler)
            std_logger.setLevel(previous_level)

        self.addCleanup(cleanup_logger)

        loggers = run_concurrent_threads(4, lambda _index: database.logger)
        self.assertTrue(all(logger is std_logger for logger in loggers))
        self.assertEqual(len(std_logger.handlers), len(previous_handlers) + 1)

    def test_database_observability_options_does_not_mutate_client_options(self):
        client = self._make_client()
        database = self._make_database(client, database_id="first-database")
        other_database = self._make_database(client, database_id="second-database")

        self.assertEqual(database.observability_options, {"db_name": database.name})
        self.assertIsNone(client._observability_options)

        client._observability_options = {"enable_extended_tracing": True}
        self.assertEqual(
            database.observability_options,
            {"enable_extended_tracing": True, "db_name": database.name},
        )
        self.assertEqual(
            other_database.observability_options,
            {"enable_extended_tracing": True, "db_name": other_database.name},
        )
        self.assertEqual(
            client._observability_options, {"enable_extended_tracing": True}
        )

    def test_database_dialect_coalesces_concurrent_reloads_and_recovers_from_error(
        self,
    ):
        # Async database_dialect never triggers sync reload(); method name
        # matches the sync test suite for 1:1 parity.
        database = self._make_database()
        database._database_dialect = DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED

        with mock.patch.object(database, "reload") as mock_reload:
            self.assertEqual(
                database.database_dialect, DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED
            )
            mock_reload.assert_not_called()

        database._database_dialect = DatabaseDialect.POSTGRESQL
        self.assertEqual(database.database_dialect, DatabaseDialect.POSTGRESQL)

    async def test_reload_stages_responses_before_updating_metadata(self):
        client = self._make_client()
        database = self._make_database(client)
        database._ddl_statements = (
            "CREATE TABLE Original (Id INT64) PRIMARY KEY (Id)",
        )
        database._proto_descriptors = b"original"

        admin_api = mock.AsyncMock()
        admin_api.get_database_ddl.return_value = GetDatabaseDdlResponse(
            statements=["CREATE TABLE Updated (Id INT64) PRIMARY KEY (Id)"],
            proto_descriptors=b"updated",
        )
        admin_api.get_database.side_effect = InternalServerError("transient failure")
        client._database_admin_api = admin_api

        with self.assertRaisesRegex(InternalServerError, "transient failure"):
            await database.reload()
        self.assertEqual(
            database.ddl_statements,
            ("CREATE TABLE Original (Id INT64) PRIMARY KEY (Id)",),
        )
        self.assertEqual(database.proto_descriptors, b"original")

        # Successful reload updates all fields; UNSPECIFIED preserves dialect.
        admin_api.get_database.side_effect = None
        admin_api.get_database.return_value = DatabasePB(
            name=database.name,
            state=DatabasePB.State.READY,
            database_dialect=DatabaseDialect.POSTGRESQL,
            enable_drop_protection=True,
            reconciling=True,
        )
        await database.reload()
        self.assertEqual(
            database.ddl_statements,
            ("CREATE TABLE Updated (Id INT64) PRIMARY KEY (Id)",),
        )
        self.assertEqual(database.proto_descriptors, b"updated")
        self.assertEqual(database._database_dialect, DatabaseDialect.POSTGRESQL)
        self.assertTrue(database.enable_drop_protection)
        self.assertTrue(database.reconciling)

        admin_api.get_database.return_value = DatabasePB(
            name=database.name,
            state=DatabasePB.State.READY,
            database_dialect=DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
        )
        await database.reload()
        self.assertEqual(database._database_dialect, DatabaseDialect.POSTGRESQL)

    async def test_sessions_manager_get_session_after_close_raises(self):
        pool = mock.AsyncMock()
        manager = DatabaseSessionsManager(self._make_database(), pool)
        await manager.close()

        with mock.patch.object(manager, "_build_multiplexed_session") as mock_build:
            with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                await manager._get_multiplexed_session()
            with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                await manager.get_session(TransactionType.READ_ONLY)
            with mock.patch.object(
                DatabaseSessionsManager, "_use_multiplexed", return_value=False
            ):
                with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                    await manager.get_session(TransactionType.READ_ONLY)
            mock_build.assert_not_called()
            pool.get.assert_not_called()

    async def test_sessions_manager_close_during_build_prevents_orphan_thread(self):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        build_started, release_build, waiter_entering = (
            asyncio.Event(),
            asyncio.Event(),
            asyncio.Event(),
        )
        manager._multiplexed_session_lock = SignalingAsyncLock(waiter_entering)
        manager._multiplexed_session_terminate_event = asyncio.Event()
        build_calls = []

        async def slow_build():
            build_calls.append(1)
            build_started.set()
            await release_build.wait()
            return mock.Mock(session_id="orphan-session")

        with (
            mock.patch.object(
                manager, "_build_multiplexed_session", side_effect=slow_build
            ),
            mock.patch.object(
                manager, "_build_maintenance_thread"
            ) as mock_build_thread,
        ):
            first_task = asyncio.create_task(manager._get_multiplexed_session())
            await asyncio.wait_for(build_started.wait(), timeout=5.0)
            second_task = asyncio.create_task(manager._get_multiplexed_session())
            await asyncio.wait_for(waiter_entering.wait(), timeout=5.0)

            await asyncio.wait_for(manager.close(), timeout=5.0)
            self.assertTrue(manager._multiplexed_session_terminate_event.is_set())

            release_build.set()
            results = await asyncio.wait_for(
                asyncio.gather(first_task, second_task, return_exceptions=True),
                timeout=5.0,
            )

        self.assertEqual(len(build_calls), 1)
        mock_build_thread.assert_not_called()
        self.assertIsNone(manager._multiplexed_session)
        self.assertIsNone(manager._multiplexed_session_thread)
        for result in results:
            self.assertIsInstance(result, RuntimeError)
            self.assertEqual(str(result), "Database has been closed.")

    async def test_sessions_manager_close_before_waiter_build_skips_rpc(self):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        manager._multiplexed_session_terminate_event = asyncio.Event()
        manager._multiplexed_session_lock = SignalingAsyncLock(
            asyncio.Event(), on_acquire=manager.close
        )

        with mock.patch.object(manager, "_build_multiplexed_session") as mock_build:
            with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                await manager._get_multiplexed_session()
            mock_build.assert_not_called()

    async def test_sessions_manager_rotate_after_close_does_not_resurrect_session(
        self,
    ):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        manager._multiplexed_session_lock = asyncio.Lock()
        manager._multiplexed_session_terminate_event = asyncio.Event()
        build_started, release_build = asyncio.Event(), asyncio.Event()
        build_calls = []

        async def slow_rotate_build():
            build_calls.append(1)
            build_started.set()
            await release_build.wait()
            return mock.Mock()

        with mock.patch.object(
            manager, "_build_multiplexed_session", side_effect=slow_rotate_build
        ):
            rotate_task = asyncio.create_task(manager._rotate_multiplexed_session())
            await asyncio.wait_for(build_started.wait(), timeout=5.0)
            await manager.close()
            release_build.set()
            self.assertFalse(await asyncio.wait_for(rotate_task, timeout=5.0))
            self.assertFalse(await manager._rotate_multiplexed_session())

        self.assertEqual(len(build_calls), 1)
        self.assertIsNone(manager._multiplexed_session)

    async def test_sessions_manager_close_stops_stalled_background_work_and_is_idempotent(
        self,
    ):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        manager._multiplexed_session_terminate_event = asyncio.Event()
        blocker = asyncio.Event()

        async def idle_maintenance():
            await blocker.wait()

        maintenance_task = asyncio.create_task(idle_maintenance())
        manager._multiplexed_session_thread = maintenance_task
        await asyncio.wait_for(manager.close(), timeout=5.0)
        self.assertTrue(manager._multiplexed_session_terminate_event.is_set())
        self.assertTrue(maintenance_task.cancelled())
        self.assertIsNone(manager._multiplexed_session_thread)
        await asyncio.wait_for(manager.close(), timeout=5.0)

        # Mid-await caller cancellation propagates cleanly, and retrying close()
        # afterwards still awaits the maintenance task to completion.
        cleanup_started, cleanup_release = asyncio.Event(), asyncio.Event()

        async def slow_cleanup_maintenance():
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cleanup_started.set()
                await cleanup_release.wait()
                raise

        manager_with_cleanup = DatabaseSessionsManager(
            self._make_database(), mock.Mock()
        )
        cleanup_task = asyncio.create_task(slow_cleanup_maintenance())
        manager_with_cleanup._multiplexed_session_thread = cleanup_task
        close_task = asyncio.create_task(manager_with_cleanup.close())
        try:
            await asyncio.wait_for(cleanup_started.wait(), timeout=5.0)
            close_task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await asyncio.wait_for(close_task, timeout=5.0)
            self.assertIs(
                manager_with_cleanup._multiplexed_session_thread, cleanup_task
            )
            cleanup_release.set()
            await asyncio.wait_for(manager_with_cleanup.close(), timeout=5.0)
            self.assertTrue(cleanup_task.done())
            self.assertIsNone(manager_with_cleanup._multiplexed_session_thread)
        finally:
            cleanup_release.set()
            await asyncio.wait_for(
                asyncio.gather(cleanup_task, return_exceptions=True), timeout=5.0
            )

        # Calling close() from inside the maintenance task skips self-await.
        self_manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        self_manager._multiplexed_session_terminate_event = asyncio.Event()

        async def close_from_maintenance_task():
            self_manager._multiplexed_session_thread = asyncio.current_task()
            await self_manager.close()
            return "completed"

        self_task = asyncio.create_task(close_from_maintenance_task())
        self.assertEqual(await asyncio.wait_for(self_task, timeout=5.0), "completed")
        self.assertTrue(self_manager._multiplexed_session_terminate_event.is_set())
        self.assertIsNone(self_manager._multiplexed_session_thread)

        # Same-tick caller cancellation propagates even if maintenance finished.
        manager_same_tick = DatabaseSessionsManager(self._make_database(), mock.Mock())
        same_tick_task = asyncio.create_task(asyncio.Event().wait())
        manager_same_tick._multiplexed_session_thread = same_tick_task
        same_tick_close = asyncio.create_task(manager_same_tick.close())
        same_tick_task.add_done_callback(lambda _future: same_tick_close.cancel())
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(same_tick_close, timeout=5.0)

    async def test_sessions_manager_concurrent_close_waits_for_background_work(self):
        cleanup_started, cleanup_release = asyncio.Event(), asyncio.Event()

        async def slow_cleanup_maintenance():
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cleanup_started.set()
                await cleanup_release.wait()
                raise

        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        cleanup_task = asyncio.create_task(slow_cleanup_maintenance())
        manager._multiplexed_session_thread = cleanup_task
        try:
            close_one = asyncio.create_task(manager.close())
            await asyncio.wait_for(cleanup_started.wait(), timeout=5.0)
            close_two = asyncio.create_task(manager.close())
            turn_completed = asyncio.Event()
            asyncio.get_running_loop().call_soon(turn_completed.set)
            await asyncio.wait_for(turn_completed.wait(), timeout=5.0)

            self.assertFalse(close_one.done())
            self.assertFalse(close_two.done())

            cleanup_release.set()
            await asyncio.wait_for(asyncio.gather(close_one, close_two), timeout=5.0)
            self.assertTrue(cleanup_task.done())
            self.assertIsNone(manager._multiplexed_session_thread)
        finally:
            cleanup_release.set()
            await asyncio.wait_for(
                asyncio.gather(cleanup_task, return_exceptions=True), timeout=5.0
            )
