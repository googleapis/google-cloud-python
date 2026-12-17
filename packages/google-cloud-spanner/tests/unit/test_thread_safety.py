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

"""Unit tests for thread-safe lazy init and teardown in sync spanner_v1."""

from __future__ import annotations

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
from google.cloud.spanner_v1 import client as sync_client_module
from google.cloud.spanner_v1 import database as sync_database_module
from google.cloud.spanner_v1._helpers import _ThreadSafeLazyProperty
from google.cloud.spanner_v1.client import Client
from google.cloud.spanner_v1.database import Database
from google.cloud.spanner_v1.database_sessions_manager import (
    DatabaseSessionsManager,
    TransactionType,
)
from tests._builders import build_scoped_credentials
from tests._concurrency import (
    SignalingLock,
    run_concurrent_threads,
    start_worker,
)


class TestSyncSpannerThreadSafety(unittest.TestCase):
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
                sync_client_module,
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
        self.assertTrue(hasattr(database, "_dialect_reload_lock"))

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
            sync_database_module, "SpannerClient", return_value=_FakeSpannerApi()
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
        scoped_grpc = SimpleNamespace(insecure_channel=mock.Mock())
        with (
            mock.patch.object(sync_database_module, "grpc", scoped_grpc),
            mock.patch.object(sync_database_module, "SpannerGrpcTransport"),
            mock.patch.object(
                sync_database_module, "SpannerClient", return_value=object()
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
        # Waiter recovers if the first reload raises.
        recovering_database = self._make_database()
        recovering_database._database_dialect = (
            DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED
        )
        fail_started, fail_release, fail_waiter = (
            threading.Event(),
            threading.Event(),
            threading.Event(),
        )
        fail_lock = SignalingLock(fail_waiter)
        recovering_database._dialect_reload_lock = fail_lock
        fail_attempts = []

        def failing_then_succeeding_reload():
            fail_attempts.append(1)
            if len(fail_attempts) == 1:
                fail_started.set()
                assert fail_release.wait(timeout=5.0)
                raise InternalServerError("transient reload failure")
            recovering_database._database_dialect = DatabaseDialect.POSTGRESQL

        with mock.patch.object(
            recovering_database, "reload", side_effect=failing_then_succeeding_reload
        ):
            first_fail, first_outcome = start_worker(
                lambda: recovering_database.database_dialect
            )
            self.assertTrue(fail_started.wait(timeout=5.0))
            second_fail, second_outcome = start_worker(
                lambda: recovering_database.database_dialect
            )
            self.assertTrue(fail_waiter.wait(timeout=5.0))
            fail_release.set()
            for thread in (first_fail, second_fail):
                thread.join(timeout=5.0)
                self.assertFalse(thread.is_alive())

        self.assertIsInstance(first_outcome.get("error"), InternalServerError)
        self.assertIn("transient reload failure", str(first_outcome["error"]))
        self.assertNotIn("error", second_outcome)
        self.assertEqual(second_outcome["value"], DatabaseDialect.POSTGRESQL)
        self.assertEqual(len(fail_attempts), 2)
        self.assertEqual(fail_lock.enter_count, 2)

        # Waiter reuses resolved dialect without issuing a second reload.
        database = self._make_database()
        database._database_dialect = DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED
        started, release, waiter_entering = (
            threading.Event(),
            threading.Event(),
            threading.Event(),
        )
        signaling_lock = SignalingLock(waiter_entering)
        database._dialect_reload_lock = signaling_lock
        reload_calls = []

        def fake_reload():
            reload_calls.append(1)
            started.set()
            assert release.wait(timeout=5.0)
            database._database_dialect = DatabaseDialect.POSTGRESQL

        with mock.patch.object(database, "reload", side_effect=fake_reload):
            first_thread, first_result = start_worker(lambda: database.database_dialect)
            self.assertTrue(started.wait(timeout=5.0))
            second_thread, second_result = start_worker(
                lambda: database.database_dialect
            )
            self.assertTrue(waiter_entering.wait(timeout=5.0))
            release.set()
            for thread in (first_thread, second_thread):
                thread.join(timeout=5.0)
                self.assertFalse(thread.is_alive())

        self.assertEqual(len(reload_calls), 1)
        self.assertEqual(first_result, {"value": DatabaseDialect.POSTGRESQL})
        self.assertEqual(second_result, {"value": DatabaseDialect.POSTGRESQL})
        self.assertEqual(database.database_dialect, DatabaseDialect.POSTGRESQL)
        self.assertEqual(signaling_lock.enter_count, 2)

        # If reload leaves dialect UNSPECIFIED, subsequent reads retry reload.
        retry_database = self._make_database()
        retry_database._database_dialect = DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED
        retry_calls = []

        def unspecified_then_postgresql():
            retry_calls.append(1)
            if len(retry_calls) == 2:
                retry_database._database_dialect = DatabaseDialect.POSTGRESQL

        with mock.patch.object(
            retry_database, "reload", side_effect=unspecified_then_postgresql
        ):
            self.assertEqual(
                retry_database.database_dialect,
                DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
            )
            self.assertEqual(
                retry_database.database_dialect, DatabaseDialect.POSTGRESQL
            )
        self.assertEqual(len(retry_calls), 2)

    def test_reload_stages_responses_before_updating_metadata(self):
        client = self._make_client()
        database = self._make_database(client)
        database._ddl_statements = (
            "CREATE TABLE Original (Id INT64) PRIMARY KEY (Id)",
        )
        database._proto_descriptors = b"original"

        admin_api = mock.MagicMock()
        admin_api.get_database_ddl.return_value = GetDatabaseDdlResponse(
            statements=["CREATE TABLE Updated (Id INT64) PRIMARY KEY (Id)"],
            proto_descriptors=b"updated",
        )
        admin_api.get_database.side_effect = InternalServerError("transient failure")
        client._database_admin_api = admin_api

        with self.assertRaisesRegex(InternalServerError, "transient failure"):
            database.reload()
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
        database.reload()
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
        database.reload()
        self.assertEqual(database._database_dialect, DatabaseDialect.POSTGRESQL)

    def test_sessions_manager_get_session_after_close_raises(self):
        pool = mock.Mock()
        manager = DatabaseSessionsManager(self._make_database(), pool)
        manager.close()

        with mock.patch.object(manager, "_build_multiplexed_session") as mock_build:
            with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                manager._get_multiplexed_session()
            with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                manager.get_session(TransactionType.READ_ONLY)
            with mock.patch.object(
                DatabaseSessionsManager, "_use_multiplexed", return_value=False
            ):
                with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                    manager.get_session(TransactionType.READ_ONLY)
            mock_build.assert_not_called()
            pool.get.assert_not_called()

    def test_sessions_manager_close_during_build_prevents_orphan_thread(self):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        build_started, release_build, waiter_entering = (
            threading.Event(),
            threading.Event(),
            threading.Event(),
        )
        manager._multiplexed_session_lock = SignalingLock(waiter_entering)
        manager._multiplexed_session_terminate_event = threading.Event()
        build_calls = []

        def slow_build():
            build_calls.append(1)
            build_started.set()
            assert release_build.wait(timeout=5.0)
            return mock.Mock(session_id="orphan-session")

        with (
            mock.patch.object(
                manager, "_build_multiplexed_session", side_effect=slow_build
            ),
            mock.patch.object(
                manager, "_build_maintenance_thread"
            ) as mock_build_thread,
        ):
            first_thread, first_outcome = start_worker(manager._get_multiplexed_session)
            self.assertTrue(build_started.wait(timeout=5.0))
            second_thread, second_outcome = start_worker(
                manager._get_multiplexed_session
            )
            self.assertTrue(waiter_entering.wait(timeout=5.0))

            manager.close()
            self.assertTrue(manager._multiplexed_session_terminate_event.is_set())

            release_build.set()
            for thread in (first_thread, second_thread):
                thread.join(timeout=5.0)
                self.assertFalse(thread.is_alive())

        self.assertEqual(len(build_calls), 1)
        mock_build_thread.assert_not_called()
        self.assertIsNone(manager._multiplexed_session)
        self.assertIsNone(manager._multiplexed_session_thread)
        for outcome in (first_outcome, second_outcome):
            self.assertIsInstance(outcome.get("error"), RuntimeError)
            self.assertEqual(str(outcome["error"]), "Database has been closed.")

    def test_sessions_manager_close_before_waiter_build_skips_rpc(self):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        manager._multiplexed_session_terminate_event = threading.Event()
        manager._multiplexed_session_lock = SignalingLock(
            threading.Event(), on_acquire=manager.close
        )

        with mock.patch.object(manager, "_build_multiplexed_session") as mock_build:
            with self.assertRaisesRegex(RuntimeError, "Database has been closed."):
                manager._get_multiplexed_session()
            mock_build.assert_not_called()

    def test_sessions_manager_rotate_after_close_does_not_resurrect_session(self):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        manager._multiplexed_session_lock = threading.Lock()
        manager._multiplexed_session_terminate_event = threading.Event()
        build_started, release_build = threading.Event(), threading.Event()
        build_calls = []

        def slow_rotate_build():
            build_calls.append(1)
            build_started.set()
            assert release_build.wait(timeout=5.0)
            return mock.Mock()

        with mock.patch.object(
            manager, "_build_multiplexed_session", side_effect=slow_rotate_build
        ):
            rotate_thread, rotate_outcome = start_worker(
                manager._rotate_multiplexed_session
            )
            self.assertTrue(build_started.wait(timeout=5.0))
            manager.close()
            release_build.set()
            rotate_thread.join(timeout=5.0)
            self.assertFalse(rotate_thread.is_alive())
            self.assertFalse(manager._rotate_multiplexed_session())

        self.assertEqual(rotate_outcome, {"value": False})
        self.assertEqual(len(build_calls), 1)
        self.assertIsNone(manager._multiplexed_session)

    def test_sessions_manager_close_stops_stalled_background_work_and_is_idempotent(
        self,
    ):
        manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
        manager._multiplexed_session_terminate_event = threading.Event()

        # Closing from the maintenance thread itself skips join() and is idempotent.
        manager._multiplexed_session_thread = threading.current_thread()
        manager.close()
        self.assertTrue(manager._multiplexed_session_terminate_event.is_set())
        self.assertIsNone(manager._multiplexed_session_thread)
        manager.close()

        # Default join timeout constant is passed to maintenance_thread.join().
        mock_thread = mock.Mock()
        manager._multiplexed_session_thread = mock_thread
        manager.close()
        mock_thread.join.assert_called_once_with(
            timeout=DatabaseSessionsManager._MAINTENANCE_THREAD_JOIN_TIMEOUT
        )
        self.assertIsNone(manager._multiplexed_session_thread)

        # A stalled maintenance thread does not hang close() indefinitely.
        thread_started, release_thread = threading.Event(), threading.Event()

        def stalled_maintenance() -> None:
            thread_started.set()
            release_thread.wait()

        stalled_thread = threading.Thread(target=stalled_maintenance, daemon=True)
        stalled_thread.start()
        try:
            self.assertTrue(thread_started.wait(timeout=5.0))
            stalled_manager = DatabaseSessionsManager(
                self._make_database(), mock.Mock()
            )
            stalled_manager._multiplexed_session_thread = stalled_thread
            with mock.patch.object(
                stalled_manager, "_MAINTENANCE_THREAD_JOIN_TIMEOUT", 0.01
            ):
                stalled_manager.close()
            self.assertIsNone(stalled_manager._multiplexed_session_thread)
            self.assertTrue(stalled_thread.is_alive())
        finally:
            release_thread.set()
            stalled_thread.join(timeout=5.0)
            self.assertFalse(stalled_thread.is_alive())

    def test_sessions_manager_concurrent_close_waits_for_background_work(self):
        thread_started, release_thread, both_joining = (
            threading.Event(),
            threading.Event(),
            threading.Event(),
        )
        join_count_lock = threading.Lock()
        join_calls = [0]

        class _TrackedThread(threading.Thread):
            def join(self, timeout=None):
                with join_count_lock:
                    join_calls[0] += 1
                    if join_calls[0] == 2:
                        both_joining.set()
                super().join(timeout=timeout)

        def background_work() -> None:
            thread_started.set()
            release_thread.wait()

        maintenance_thread = _TrackedThread(target=background_work, daemon=True)
        maintenance_thread.start()
        try:
            self.assertTrue(thread_started.wait(timeout=5.0))
            manager = DatabaseSessionsManager(self._make_database(), mock.Mock())
            manager._multiplexed_session_thread = maintenance_thread

            with mock.patch.object(manager, "_MAINTENANCE_THREAD_JOIN_TIMEOUT", None):
                close_one, outcome_one = start_worker(manager.close)
                close_two, outcome_two = start_worker(manager.close)
                self.assertTrue(both_joining.wait(timeout=5.0))
                self.assertTrue(close_one.is_alive())
                self.assertTrue(close_two.is_alive())

                release_thread.set()
                for thread in (close_one, close_two):
                    thread.join(timeout=5.0)
                    self.assertFalse(thread.is_alive())
            self.assertEqual(outcome_one, {"value": None})
            self.assertEqual(outcome_two, {"value": None})
            self.assertFalse(maintenance_thread.is_alive())
            self.assertIsNone(manager._multiplexed_session_thread)
        finally:
            release_thread.set()
            maintenance_thread.join(timeout=5.0)
            self.assertFalse(maintenance_thread.is_alive())
