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

"""MockServer end-to-end tests for cached data-plane database dialect detection."""

import asyncio
import threading
from unittest import mock

from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import (
    DeadlineExceeded,
    NotFound,
    PermissionDenied,
    ResourceExhausted,
)
from google.auth.credentials import AnonymousCredentials
from google.protobuf.struct_pb2 import NULL_VALUE, Value
from google.rpc import code_pb2

from google.cloud.spanner_admin_database_v1.types import DatabaseDialect
from google.cloud.spanner_v1 import (
    Client,
    ExecuteSqlRequest,
    FixedSizePool,
    ResultSet,
    ResultSetMetadata,
    StructType,
    Type,
    TypeCode,
)
from google.cloud.spanner_v1._async.pool import FixedSizePool as AsyncFixedSizePool
from google.cloud.spanner_v1._database_dialect import _DATABASE_DIALECT_QUERY
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    _make_status,
    add_execute_streaming_sql_error,
    add_result,
    add_single_result,
    deadline_exceeded_status,
    resource_exhausted_status,
    set_database_dialect,
)
from tests.mockserver_tests.mock_spanner import PartialResultSetConfig

_WAIT_TIMEOUT_SECONDS = 5.0


def _dialect_sql_requests(requests):
    return [
        request
        for request in requests
        if isinstance(request, ExecuteSqlRequest)
        and request.sql == _DATABASE_DIALECT_QUERY
    ]


def _make_null_dialect_result():
    result = ResultSet(
        metadata=ResultSetMetadata(
            row_type=StructType(
                fields=[
                    StructType.Field(
                        name="option_value", type_=Type(code=TypeCode.STRING)
                    )
                ]
            )
        )
    )
    result_pb = type(result).pb(result)
    result_pb.rows.add(values=[Value(null_value=NULL_VALUE)])
    return result


class TestDatabaseDialectMockServer(MockServerTestBase):
    def test_default_dialect_uses_single_use_strong_data_plane_query(self):
        database = self.create_database()
        self.assertEqual(_dialect_sql_requests(self.spanner_service.requests), [])

        dialect = database.get_database_dialect()

        self.assertIs(dialect, DatabaseDialect.GOOGLE_STANDARD_SQL)
        dialect_requests = _dialect_sql_requests(self.spanner_service.requests)
        self.assertEqual(len(dialect_requests), 1)
        transaction_pb = type(dialect_requests[0].transaction).pb(
            dialect_requests[0].transaction
        )
        self.assertTrue(transaction_pb.HasField("single_use"))
        self.assertTrue(transaction_pb.single_use.read_only.strong)
        self.assertEqual(self.database_admin_service.requests, [])

    def test_set_database_dialect_and_clear_results_reset(self):
        set_database_dialect(DatabaseDialect.POSTGRESQL)
        postgres_database = self.create_database("pg-database")
        self.assertIs(
            postgres_database.get_database_dialect(), DatabaseDialect.POSTGRESQL
        )

        self.spanner_service.clear_results()
        default_database = self.create_database("default-database")
        self.assertIs(
            default_database.get_database_dialect(),
            DatabaseDialect.GOOGLE_STANDARD_SQL,
        )

    def test_set_database_dialect_rejects_invalid_values(self):
        for invalid_value in (
            DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
            "POSTGRESQL",
            None,
            1,
            True,
            99,
        ):
            with self.subTest(value=repr(invalid_value)):
                with self.assertRaisesRegex(
                    ValueError, r"Unsupported mock database dialect"
                ):
                    set_database_dialect(invalid_value)

    def test_caches_across_handles_and_roles_and_isolates_clients(self):
        set_database_dialect(DatabaseDialect.POSTGRESQL)
        first_database = self.create_database("shared-database")
        second_database = self.create_database("shared-database")
        role_database = self.create_database("shared-database", database_role="reader")

        self.assertIs(first_database.get_database_dialect(), DatabaseDialect.POSTGRESQL)
        self.assertIs(
            second_database.get_database_dialect(), DatabaseDialect.POSTGRESQL
        )
        self.assertIs(role_database.get_database_dialect(), DatabaseDialect.POSTGRESQL)
        self.assertEqual(len(_dialect_sql_requests(self.spanner_service.requests)), 1)

        other_client = Client(
            project="p",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(
                api_endpoint=f"localhost:{MockServerTestBase.port}"
            ),
        )
        other_database = self.create_database("shared-database", client=other_client)
        self.assertIs(other_database.get_database_dialect(), DatabaseDialect.POSTGRESQL)
        self.assertEqual(len(_dialect_sql_requests(self.spanner_service.requests)), 2)

    def test_empty_and_chunked_results_resolve_cleanly(self):
        add_single_result(_DATABASE_DIALECT_QUERY, "option_value", TypeCode.STRING, [])
        empty_database = self.create_database("empty-dialect-database")
        self.assertIs(
            empty_database.get_database_dialect(), DatabaseDialect.GOOGLE_STANDARD_SQL
        )

        add_single_result(
            _DATABASE_DIALECT_QUERY,
            "option_value",
            TypeCode.STRING,
            [("POSTGRESQL",)],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        chunked_database = self.create_database("chunked-dialect-database")
        self.assertIs(
            chunked_database.get_database_dialect(retry=None, timeout=None),
            DatabaseDialect.POSTGRESQL,
        )

    def test_errors_are_not_cached_and_succeed_on_retry(self):
        cases = [
            ("deadline_exceeded", deadline_exceeded_status(), DeadlineExceeded),
            ("resource_exhausted", resource_exhausted_status(), ResourceExhausted),
            (
                "permission_denied",
                _make_status(code_pb2.PERMISSION_DENIED, "Permission denied."),
                PermissionDenied,
            ),
            (
                "not_found",
                _make_status(code_pb2.NOT_FOUND, "Database not found."),
                NotFound,
            ),
        ]
        for label, status, expected_exception in cases:
            with self.subTest(case=label):
                self.spanner_service.clear_requests()
                set_database_dialect(DatabaseDialect.POSTGRESQL)
                add_execute_streaming_sql_error(_DATABASE_DIALECT_QUERY, 0, status)
                database = self.create_database(f"retry-{label}-database")

                with self.assertRaisesRegex(expected_exception, status.details):
                    database.get_database_dialect()

                self.assertIs(
                    database.get_database_dialect(), DatabaseDialect.POSTGRESQL
                )
                self.assertEqual(
                    len(_dialect_sql_requests(self.spanner_service.requests)), 2
                )
                self.assertEqual(self.database_admin_service.requests, [])

    def test_invalid_mock_responses_raise_value_error(self):
        cases = [
            (
                "unknown",
                TypeCode.STRING,
                [("UNKNOWN_DIALECT",)],
                r"Unknown database dialect",
            ),
            (
                "unspecified",
                TypeCode.STRING,
                [("DATABASE_DIALECT_UNSPECIFIED",)],
                r"Unknown database dialect",
            ),
            (
                "multiple_rows",
                TypeCode.STRING,
                [("GOOGLE_STANDARD_SQL",), ("POSTGRESQL",)],
                r"Expected one result; got more\.",
            ),
            (
                "non_string_column",
                TypeCode.INT64,
                [("1",)],
                r"Expected string option_value for database_dialect, got int\.",
            ),
        ]
        for label, type_code, rows, expected_pattern in cases:
            with self.subTest(case=label):
                add_single_result(
                    _DATABASE_DIALECT_QUERY, "option_value", type_code, rows
                )
                database = self.create_database(f"invalid-{label}-database")
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    database.get_database_dialect()

        add_result(_DATABASE_DIALECT_QUERY, _make_null_dialect_result())
        null_database = self.create_database("invalid-null-database")
        with self.assertRaisesRegex(
            ValueError,
            r"Expected string option_value for database_dialect, got NoneType\.",
        ):
            null_database.get_database_dialect()

    def test_regular_session_pool_returns_session_on_success_and_error(self):
        with mock.patch(
            "google.cloud.spanner_v1.database_sessions_manager.getenv",
            return_value="false",
        ):
            error_pool = FixedSizePool(size=1)
            error_database = self.create_database("pooled-error-db", pool=error_pool)
            add_execute_streaming_sql_error(
                _DATABASE_DIALECT_QUERY, 0, deadline_exceeded_status()
            )
            with mock.patch.object(
                error_pool, "put", wraps=error_pool.put
            ) as error_put:
                with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded."):
                    error_database.get_database_dialect()
            error_put.assert_called_once()
            self.assertEqual(error_pool._sessions.qsize(), 1)

            success_pool = FixedSizePool(size=1)
            success_database = self.create_database(
                "pooled-success-db", pool=success_pool
            )
            with mock.patch.object(
                success_pool, "put", wraps=success_pool.put
            ) as success_put:
                self.assertIs(
                    success_database.get_database_dialect(),
                    DatabaseDialect.GOOGLE_STANDARD_SQL,
                )
            success_put.assert_called_once()
            self.assertEqual(success_pool._sessions.qsize(), 1)

    def test_concurrent_handles_issue_single_mock_server_query(self):
        set_database_dialect(DatabaseDialect.POSTGRESQL)
        first_database = self.create_database("concurrent-database")
        second_database = self.create_database("concurrent-database")
        query_started = threading.Event()
        waiter_attached = threading.Event()
        release_query = threading.Event()
        original_claim = self.client._database_dialect_cache._claim_or_wait
        original_execute = (
            self.spanner_service.mock_spanner.get_execute_streaming_sql_results
        )
        results = {}
        errors = []

        def spy_claim(*args, **kwargs):
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_attached.set()
            return result

        def gated_results(sql, started_transaction):
            if sql == _DATABASE_DIALECT_QUERY:
                query_started.set()
                if not release_query.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                    raise TimeoutError("Timed out waiting to release mock dialect RPC.")
            return original_execute(sql, started_transaction)

        def run_lookup(key, database):
            try:
                results[key] = database.get_database_dialect()
            except BaseException as error:
                errors.append(error)

        try:
            with (
                mock.patch.object(
                    self.client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(
                    self.spanner_service.mock_spanner,
                    "get_execute_streaming_sql_results",
                    side_effect=gated_results,
                ),
            ):
                first_worker = threading.Thread(
                    target=run_lookup, args=("first", first_database), daemon=True
                )
                second_worker = threading.Thread(
                    target=run_lookup, args=("second", second_database), daemon=True
                )
                first_worker.start()
                self.assertTrue(
                    query_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Dialect RPC did not reach mock server in time (DEADLOCK)!",
                )
                second_worker.start()
                self.assertTrue(
                    waiter_attached.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Second handle did not wait on in-flight RPC (DEADLOCK)!",
                )
                release_query.set()
                for worker in (first_worker, second_worker):
                    worker.join(timeout=_WAIT_TIMEOUT_SECONDS)
                    self.assertFalse(worker.is_alive(), "Worker hung (DEADLOCK)!")
        finally:
            release_query.set()

        self.assertEqual(errors, [])
        self.assertEqual(
            results,
            {
                "first": DatabaseDialect.POSTGRESQL,
                "second": DatabaseDialect.POSTGRESQL,
            },
        )
        self.assertEqual(len(_dialect_sql_requests(self.spanner_service.requests)), 1)


class TestAsyncDatabaseDialectMockServer(AsyncMockServerTestBase):
    async def test_default_dialect_uses_single_use_strong_data_plane_query(self):
        database = await self.create_database()
        self.assertEqual(_dialect_sql_requests(self.spanner_service.requests), [])

        dialect = await database.get_database_dialect()

        self.assertIs(dialect, DatabaseDialect.GOOGLE_STANDARD_SQL)
        dialect_requests = _dialect_sql_requests(self.spanner_service.requests)
        self.assertEqual(len(dialect_requests), 1)
        transaction_pb = type(dialect_requests[0].transaction).pb(
            dialect_requests[0].transaction
        )
        self.assertTrue(transaction_pb.HasField("single_use"))
        self.assertTrue(transaction_pb.single_use.read_only.strong)
        self.assertEqual(self.database_admin_service.requests, [])

    async def test_caches_across_handles_and_roles_and_isolates_clients(self):
        set_database_dialect(DatabaseDialect.POSTGRESQL)
        first_database = await self.create_database("shared-database")
        second_database = await self.create_database("shared-database")
        role_database = await self.create_database(
            "shared-database", database_role="reader"
        )

        self.assertIs(
            await first_database.get_database_dialect(), DatabaseDialect.POSTGRESQL
        )
        self.assertIs(
            await second_database.get_database_dialect(), DatabaseDialect.POSTGRESQL
        )
        self.assertIs(
            await role_database.get_database_dialect(), DatabaseDialect.POSTGRESQL
        )
        self.assertEqual(len(_dialect_sql_requests(self.spanner_service.requests)), 1)

        self.spanner_service.clear_results()
        other_client = self.create_client()
        other_database = await self.create_database(
            "shared-database", client=other_client
        )
        self.assertIs(
            await other_database.get_database_dialect(),
            DatabaseDialect.GOOGLE_STANDARD_SQL,
        )
        self.assertEqual(len(_dialect_sql_requests(self.spanner_service.requests)), 2)

    async def test_empty_and_chunked_results_resolve_cleanly(self):
        add_single_result(_DATABASE_DIALECT_QUERY, "option_value", TypeCode.STRING, [])
        empty_database = await self.create_database("empty-dialect-database")
        self.assertIs(
            await empty_database.get_database_dialect(),
            DatabaseDialect.GOOGLE_STANDARD_SQL,
        )

        add_single_result(
            _DATABASE_DIALECT_QUERY,
            "option_value",
            TypeCode.STRING,
            [("POSTGRESQL",)],
            chunk_config=PartialResultSetConfig(max_string_chunk_length=4),
        )
        chunked_database = await self.create_database("chunked-dialect-database")
        self.assertIs(
            await chunked_database.get_database_dialect(retry=None, timeout=None),
            DatabaseDialect.POSTGRESQL,
        )

    async def test_errors_are_not_cached_and_succeed_on_retry(self):
        for label, status, expected_exception in (
            ("deadline_exceeded", deadline_exceeded_status(), DeadlineExceeded),
            ("resource_exhausted", resource_exhausted_status(), ResourceExhausted),
            (
                "permission_denied",
                _make_status(code_pb2.PERMISSION_DENIED, "Permission denied."),
                PermissionDenied,
            ),
            (
                "not_found",
                _make_status(code_pb2.NOT_FOUND, "Database not found."),
                NotFound,
            ),
        ):
            with self.subTest(case=label):
                self.spanner_service.clear_requests()
                set_database_dialect(DatabaseDialect.POSTGRESQL)
                add_execute_streaming_sql_error(_DATABASE_DIALECT_QUERY, 0, status)
                database = await self.create_database(f"retry-{label}-database")

                with self.assertRaisesRegex(expected_exception, status.details):
                    await database.get_database_dialect()

                self.assertIs(
                    await database.get_database_dialect(), DatabaseDialect.POSTGRESQL
                )
                self.assertEqual(
                    len(_dialect_sql_requests(self.spanner_service.requests)), 2
                )
                self.assertEqual(self.database_admin_service.requests, [])

    async def test_invalid_mock_responses_raise_value_error(self):
        for label, type_code, rows, expected_pattern in (
            (
                "unknown",
                TypeCode.STRING,
                [("UNKNOWN_DIALECT",)],
                r"Unknown database dialect",
            ),
            (
                "unspecified",
                TypeCode.STRING,
                [("DATABASE_DIALECT_UNSPECIFIED",)],
                r"Unknown database dialect",
            ),
            (
                "multiple_rows",
                TypeCode.STRING,
                [("GOOGLE_STANDARD_SQL",), ("POSTGRESQL",)],
                r"Expected one result; got more\.",
            ),
            (
                "non_string_column",
                TypeCode.INT64,
                [("1",)],
                r"Expected string option_value for database_dialect, got int\.",
            ),
        ):
            with self.subTest(case=label):
                add_single_result(
                    _DATABASE_DIALECT_QUERY, "option_value", type_code, rows
                )
                database = await self.create_database(f"invalid-{label}-database")
                with self.assertRaisesRegex(ValueError, expected_pattern):
                    await database.get_database_dialect()

        add_result(_DATABASE_DIALECT_QUERY, _make_null_dialect_result())
        null_database = await self.create_database("invalid-null-database")
        with self.assertRaisesRegex(
            ValueError,
            r"Expected string option_value for database_dialect, got NoneType\.",
        ):
            await null_database.get_database_dialect()

    async def test_regular_session_pool_returns_session_on_success_and_error(self):
        with mock.patch(
            "google.cloud.spanner_v1._async.database_sessions_manager.getenv",
            return_value="false",
        ):
            error_pool = AsyncFixedSizePool(size=1)
            error_database = await self.create_database(
                "pooled-error-db", pool=error_pool
            )
            add_execute_streaming_sql_error(
                _DATABASE_DIALECT_QUERY, 0, deadline_exceeded_status()
            )
            with mock.patch.object(
                error_pool, "put", wraps=error_pool.put
            ) as error_put:
                with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded."):
                    await error_database.get_database_dialect()
            error_put.assert_called_once()
            self.assertEqual(error_pool._sessions.qsize(), 1)

            success_pool = AsyncFixedSizePool(size=1)
            success_database = await self.create_database(
                "pooled-success-db", pool=success_pool
            )
            with mock.patch.object(
                success_pool, "put", wraps=success_pool.put
            ) as success_put:
                self.assertIs(
                    await success_database.get_database_dialect(),
                    DatabaseDialect.GOOGLE_STANDARD_SQL,
                )
            success_put.assert_called_once()
            self.assertEqual(success_pool._sessions.qsize(), 1)

    async def test_concurrent_handles_issue_single_mock_server_query(self):
        set_database_dialect(DatabaseDialect.POSTGRESQL)
        first_database = await self.create_database("concurrent-database")
        second_database = await self.create_database("concurrent-database")
        loop = asyncio.get_running_loop()
        query_started = asyncio.Event()
        waiter_attached = asyncio.Event()
        release_query = threading.Event()
        original_claim = self.client._database_dialect_cache._claim_or_wait
        original_execute = (
            self.spanner_service.mock_spanner.get_execute_streaming_sql_results
        )

        def spy_claim(*args, **kwargs):
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_attached.set()
            return result

        def gated_results(sql, started_transaction):
            if sql == _DATABASE_DIALECT_QUERY:
                loop.call_soon_threadsafe(query_started.set)
                if not release_query.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                    raise TimeoutError("Timed out waiting to release mock dialect RPC.")
            return original_execute(sql, started_transaction)

        first_task = second_task = None
        try:
            with (
                mock.patch.object(
                    self.client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(
                    self.spanner_service.mock_spanner,
                    "get_execute_streaming_sql_results",
                    side_effect=gated_results,
                ),
            ):
                first_task = asyncio.create_task(first_database.get_database_dialect())
                await asyncio.wait_for(
                    query_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                second_task = asyncio.create_task(
                    second_database.get_database_dialect()
                )
                await asyncio.wait_for(
                    waiter_attached.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                release_query.set()
                results = await asyncio.wait_for(
                    asyncio.gather(first_task, second_task),
                    timeout=_WAIT_TIMEOUT_SECONDS,
                )
        except asyncio.TimeoutError:
            self.fail("Async concurrent mock server lookup timed out (DEADLOCK)!")
        finally:
            release_query.set()
            for task in (first_task, second_task):
                if task is not None and not task.done():
                    task.cancel()
                    try:
                        await asyncio.wait_for(task, timeout=_WAIT_TIMEOUT_SECONDS)
                    except BaseException:
                        pass

        self.assertEqual(results, [DatabaseDialect.POSTGRESQL] * 2)
        self.assertEqual(len(_dialect_sql_requests(self.spanner_service.requests)), 1)
