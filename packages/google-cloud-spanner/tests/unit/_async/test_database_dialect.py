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

"""Unit tests for async cached data-plane database dialect detection."""

import asyncio
import math
import threading
import unittest
from enum import IntEnum
from unittest import mock

from google.api_core import gapic_v1
from google.api_core.client_options import ClientOptions
from google.api_core.exceptions import (
    Aborted,
    Cancelled,
    DeadlineExceeded,
    InternalServerError,
    InvalidArgument,
    NotFound,
    PermissionDenied,
    ResourceExhausted,
    ServiceUnavailable,
    Unauthenticated,
)
from google.api_core.retry_async import AsyncRetry
from google.auth.credentials import AnonymousCredentials
from google.protobuf.empty_pb2 import Empty
from google.protobuf.struct_pb2 import NULL_VALUE, Value

from google.cloud.spanner_admin_database_v1.types import DatabaseDialect
from google.cloud.spanner_v1._async._database_dialect import (
    _DATABASE_DIALECT_QUERY,
    _is_resolved_dialect,
    _parse_database_dialect_row,
)
from google.cloud.spanner_v1._async._database_dialect import (
    CrossSync as _DialectCrossSync,
)
from google.cloud.spanner_v1._async.client import Client
from google.cloud.spanner_v1._async.database import Database
from google.cloud.spanner_v1._async.streamed import StreamedResultSet
from google.cloud.spanner_v1.types.result_set import PartialResultSet, ResultSetMetadata
from google.cloud.spanner_v1.types.type import StructType, Type, TypeCode

_WAIT_TIMEOUT_SECONDS = 5.0
_MONOTONIC_PATH = "google.cloud.spanner_v1._async._database_dialect.time.monotonic"
_EVENT_WAIT_PATH = (
    "google.cloud.spanner_v1._async._database_dialect.CrossSync.event_wait"
)


class _OtherIntEnum(IntEnum):
    ONE = 1


class _StubClient:
    route_to_leader_enabled = False
    directed_read_options = None
    default_transaction_options = None


class _ClosingAsyncResponseIterator:
    """Hermetic async stream of PartialResultSets that tracks closure."""

    def __init__(self, items):
        self._iterator = iter(items)
        self.closed = False

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            item = next(self._iterator)
        except StopIteration as error:
            raise StopAsyncIteration from error
        if isinstance(item, BaseException):
            raise item
        return item

    async def aclose(self):
        self.closed = True


def _make_partial(values, *, column_names=("option_value",), include_metadata=True):
    partial = (
        PartialResultSet(
            metadata=ResultSetMetadata(
                row_type=StructType(
                    fields=[
                        StructType.Field(
                            name=column_name, type_=Type(code=TypeCode.STRING)
                        )
                        for column_name in column_names
                    ]
                )
            )
        )
        if include_metadata
        else PartialResultSet()
    )
    partial_pb = type(partial).pb(partial)
    for value in values:
        partial_pb.values.append(
            Value(null_value=NULL_VALUE) if value is None else Value(string_value=value)
        )
    return partial


def _make_dialect_stream(values, *, column_names=("option_value",)):
    """Build a StreamedResultSet backed by a close-tracking async iterator."""
    response_iterator = _ClosingAsyncResponseIterator(
        [_make_partial(values, column_names=column_names)]
    )
    return StreamedResultSet(response_iterator), response_iterator


def _make_snapshot_context(execute_sql_side_effect):
    """Build an async snapshot context manager delegating execute_sql."""
    snapshot = mock.Mock()
    snapshot.execute_sql = mock.AsyncMock(side_effect=execute_sql_side_effect)
    context_manager = mock.AsyncMock()
    context_manager.__aenter__.return_value = snapshot
    context_manager.__aexit__.return_value = False
    return context_manager, snapshot


def _make_client(project="test-project"):
    """Create a hermetic async Client that opens no network connections."""
    return Client(
        project=project,
        credentials=AnonymousCredentials(),
        client_options=ClientOptions(api_endpoint="localhost:0"),
        disable_builtin_metrics=True,
    )


def _make_database(
    client=None,
    instance_id="test-instance",
    database_id="test-database",
    database_dialect=DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
    database_role=None,
):
    """Create a Database bound to a hermetic async Client without RPCs."""
    owner_client = client if client is not None else _make_client()
    return Database(
        database_id,
        owner_client.instance(instance_id),
        database_dialect=database_dialect,
        database_role=database_role,
    )


def _make_admin_api(*, drop_side_effect=None):
    admin_api = mock.Mock()
    admin_api.drop_database = mock.AsyncMock(
        return_value=Empty(), side_effect=drop_side_effect
    )
    return admin_api


async def _cancel_tasks(*tasks):
    for task in tasks:
        if task is not None and not task.done():
            task.cancel()
            try:
                await asyncio.wait_for(task, timeout=_WAIT_TIMEOUT_SECONDS)
            except BaseException:
                pass


class TestAsyncDatabaseDialect(unittest.IsolatedAsyncioTestCase):
    async def test_construction_is_lazy_without_query(self):
        client = _make_client()
        instance = client.instance("test-instance")
        with mock.patch.object(Database, "snapshot") as mock_snapshot:
            database = Database("test-database", instance)
            self.assertIs(
                database._database_dialect,
                DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
            )
            mock_snapshot.assert_not_called()
            self.assertEqual(client._database_dialect_cache._dialects, {})

    async def test_get_database_dialect_supported_and_empty_rows(self):
        expected_sql = (
            "select option_value from information_schema.database_options "
            "where option_name='database_dialect'"
        )
        self.assertEqual(_DATABASE_DIALECT_QUERY, expected_sql)
        cases = [
            (
                "google_sql",
                ["GOOGLE_STANDARD_SQL"],
                DatabaseDialect.GOOGLE_STANDARD_SQL,
            ),
            ("postgresql", ["POSTGRESQL"], DatabaseDialect.POSTGRESQL),
            ("empty_defaults_to_google_sql", [], DatabaseDialect.GOOGLE_STANDARD_SQL),
        ]
        for label, values, expected_dialect in cases:
            with self.subTest(case=label):
                client = _make_client()
                database = _make_database(client=client)
                result_set, response_iterator = _make_dialect_stream(values)
                snapshot_context, snapshot = _make_snapshot_context([result_set])
                with mock.patch.object(
                    database, "snapshot", return_value=snapshot_context
                ) as mock_snapshot:
                    dialect = await database.get_database_dialect()

                self.assertIs(dialect, expected_dialect)
                self.assertIs(
                    database._database_dialect,
                    DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
                )
                self.assertIs(
                    client._database_dialect_cache._dialects[database.name],
                    expected_dialect,
                )
                self.assertEqual(client._database_dialect_cache._in_flight, {})
                self.assertTrue(response_iterator.closed)
                mock_snapshot.assert_called_once_with()
                snapshot.execute_sql.assert_awaited_once_with(
                    sql=expected_sql,
                    retry=gapic_v1.method.DEFAULT,
                    timeout=gapic_v1.method.DEFAULT,
                )

    async def test_get_database_dialect_invalid_results_raise_and_do_not_cache(self):
        expected_supported = r"Expected one of: GOOGLE_STANDARD_SQL, POSTGRESQL\."
        cases = [
            (
                "multiple_rows",
                ["GOOGLE_STANDARD_SQL", "POSTGRESQL"],
                ("option_value",),
                r"Expected one result; got more\.",
            ),
            (
                "two_columns",
                ["database_dialect", "POSTGRESQL"],
                ("option_name", "option_value"),
                r"Expected 1 column in database dialect query result, got 2\.",
            ),
            (
                "null_value",
                [None],
                ("option_value",),
                r"Expected string option_value for database_dialect, got NoneType\.",
            ),
            (
                "unspecified_dialect",
                ["DATABASE_DIALECT_UNSPECIFIED"],
                ("option_value",),
                rf"Unknown database dialect: 'DATABASE_DIALECT_UNSPECIFIED'\. {expected_supported}",
            ),
            (
                "unknown_dialect",
                ["MYSQL"],
                ("option_value",),
                rf"Unknown database dialect: 'MYSQL'\. {expected_supported}",
            ),
            (
                "lowercase_dialect",
                ["postgresql"],
                ("option_value",),
                rf"Unknown database dialect: 'postgresql'\. {expected_supported}",
            ),
        ]
        for label, values, column_names, expected_pattern in cases:
            with self.subTest(case=label):
                client = _make_client()
                database = _make_database(client=client)
                result_set, response_iterator = _make_dialect_stream(
                    values, column_names=column_names
                )
                snapshot_context, _ = _make_snapshot_context([result_set])
                with mock.patch.object(
                    database, "snapshot", return_value=snapshot_context
                ):
                    with self.assertRaisesRegex(ValueError, expected_pattern):
                        await database.get_database_dialect()

                self.assertTrue(response_iterator.closed)
                self.assertEqual(client._database_dialect_cache._dialects, {})
                self.assertEqual(client._database_dialect_cache._in_flight, {})

    async def test_multiple_rows_across_chunks_stops_before_trailing_partial(self):
        response_iterator = _ClosingAsyncResponseIterator(
            [
                _make_partial(["GOOGLE_STANDARD_SQL"]),
                _make_partial(["POSTGRESQL"], include_metadata=False),
                AssertionError("Trailing partial should not be read."),
            ]
        )
        database = _make_database()
        snapshot_context, _ = _make_snapshot_context(
            [StreamedResultSet(response_iterator)]
        )
        with mock.patch.object(database, "snapshot", return_value=snapshot_context):
            with self.assertRaisesRegex(ValueError, r"Expected one result; got more\."):
                await database.get_database_dialect()
        self.assertTrue(response_iterator.closed)

    async def test_mid_stream_error_closes_iterator_and_does_not_cache(self):
        client = _make_client()
        database = _make_database(client=client)
        response_iterator = _ClosingAsyncResponseIterator(
            [_make_partial([]), ServiceUnavailable("stream interrupted")]
        )
        snapshot_context, _ = _make_snapshot_context(
            [StreamedResultSet(response_iterator)]
        )
        with mock.patch.object(database, "snapshot", return_value=snapshot_context):
            with self.assertRaisesRegex(ServiceUnavailable, "stream interrupted"):
                await database.get_database_dialect()
        self.assertTrue(response_iterator.closed)
        self.assertEqual(client._database_dialect_cache._dialects, {})
        self.assertEqual(client._database_dialect_cache._in_flight, {})

    def test_parse_database_dialect_row_rejects_non_list_and_empty_row(self):
        for bad_row in (
            ("POSTGRESQL",),
            "POSTGRESQL",
            b"POSTGRESQL",
            bytearray(b"x"),
            memoryview(b"x"),
            123,
        ):
            with self.subTest(row=type(bad_row).__name__):
                with self.assertRaisesRegex(
                    ValueError,
                    r"Expected a list row in database dialect query result",
                ):
                    _parse_database_dialect_row(bad_row)

        with self.assertRaisesRegex(
            ValueError, r"Expected 1 column in database dialect query result, got 0\."
        ):
            _parse_database_dialect_row([])

    def test_is_resolved_dialect_strict_types(self):
        for valid_value in (
            DatabaseDialect.GOOGLE_STANDARD_SQL,
            DatabaseDialect.POSTGRESQL,
            1,
            2,
        ):
            with self.subTest(valid=repr(valid_value)):
                self.assertTrue(_is_resolved_dialect(valid_value))

        for invalid_value in (
            DatabaseDialect.DATABASE_DIALECT_UNSPECIFIED,
            0,
            99,
            True,
            False,
            1.0,
            2.0,
            1 + 0j,
            _OtherIntEnum.ONE,
            None,
            [],
            {},
        ):
            with self.subTest(invalid=repr(invalid_value)):
                self.assertFalse(_is_resolved_dialect(invalid_value))

    async def test_explicit_constructor_dialect_skips_rpc_beats_client_cache_and_stays_local(
        self,
    ):
        client = _make_client()
        explicit_database = _make_database(
            client=client, database_dialect=DatabaseDialect.POSTGRESQL
        )
        client._database_dialect_cache._dialects[explicit_database.name] = (
            DatabaseDialect.GOOGLE_STANDARD_SQL
        )
        with mock.patch.object(explicit_database, "snapshot") as mock_snapshot:
            self.assertIs(
                await explicit_database.get_database_dialect(),
                DatabaseDialect.POSTGRESQL,
            )
        mock_snapshot.assert_not_called()
        self.assertIs(
            client._database_dialect_cache._dialects[explicit_database.name],
            DatabaseDialect.GOOGLE_STANDARD_SQL,
        )

        raw_int_database = _make_database(
            client=client,
            database_id="raw-int-database",
            database_dialect=DatabaseDialect.GOOGLE_STANDARD_SQL.value,
        )
        with mock.patch.object(raw_int_database, "snapshot") as mock_raw_snapshot:
            self.assertIs(
                await raw_int_database.get_database_dialect(),
                DatabaseDialect.GOOGLE_STANDARD_SQL,
            )
        mock_raw_snapshot.assert_not_called()
        self.assertNotIn(
            raw_int_database.name, client._database_dialect_cache._dialects
        )

        for unresolved_value in (True, 1.0, []):
            with self.subTest(unresolved=repr(unresolved_value)):
                database = _make_database(database_dialect=unresolved_value)
                result_set, _ = _make_dialect_stream(["POSTGRESQL"])
                snapshot_context, _ = _make_snapshot_context([result_set])
                with mock.patch.object(
                    database, "snapshot", return_value=snapshot_context
                ) as query_snapshot:
                    self.assertIs(
                        await database.get_database_dialect(),
                        DatabaseDialect.POSTGRESQL,
                    )
                query_snapshot.assert_called_once_with()

    async def test_cache_shared_across_handles_and_roles_and_isolated_by_name_and_client(
        self,
    ):
        first_client = _make_client()
        second_client = _make_client()
        google_sql_database = _make_database(
            client=first_client, instance_id="instance-a", database_id="database-a"
        )
        sibling_database = _make_database(
            client=first_client, instance_id="instance-a", database_id="database-a"
        )
        role_database = _make_database(
            client=first_client,
            instance_id="instance-a",
            database_id="database-a",
            database_role="reader",
        )
        other_instance_database = _make_database(
            client=first_client, instance_id="instance-b", database_id="database-a"
        )
        postgres_database = _make_database(
            client=first_client, instance_id="instance-a", database_id="database-b"
        )
        other_client_database = _make_database(
            client=second_client, instance_id="instance-a", database_id="database-a"
        )

        for database, wire_value, expected in (
            (
                google_sql_database,
                "GOOGLE_STANDARD_SQL",
                DatabaseDialect.GOOGLE_STANDARD_SQL,
            ),
            (other_instance_database, "POSTGRESQL", DatabaseDialect.POSTGRESQL),
            (postgres_database, "POSTGRESQL", DatabaseDialect.POSTGRESQL),
            (other_client_database, "POSTGRESQL", DatabaseDialect.POSTGRESQL),
        ):
            result_set, _ = _make_dialect_stream([wire_value])
            snapshot_context, _ = _make_snapshot_context([result_set])
            with mock.patch.object(
                database, "snapshot", return_value=snapshot_context
            ) as mock_snapshot:
                self.assertIs(await database.get_database_dialect(), expected)
            mock_snapshot.assert_called_once_with()

        for shared_database in (google_sql_database, sibling_database, role_database):
            with mock.patch.object(shared_database, "snapshot") as shared_snapshot:
                self.assertIs(
                    await shared_database.get_database_dialect(),
                    DatabaseDialect.GOOGLE_STANDARD_SQL,
                )
            shared_snapshot.assert_not_called()

    async def test_drop_evicts_client_cache_for_sibling_handles_and_preserves_explicit_dialect(
        self,
    ):
        client = _make_client()
        client._database_admin_api = _make_admin_api()
        first_database = _make_database(client=client, database_id="target-database")
        second_database = _make_database(client=client, database_id="target-database")
        explicit_database = _make_database(
            client=client,
            database_id="target-database",
            database_dialect=DatabaseDialect.POSTGRESQL,
        )
        other_database = _make_database(client=client, database_id="other-database")
        client._database_dialect_cache._dialects[other_database.name] = (
            DatabaseDialect.GOOGLE_STANDARD_SQL
        )

        initial_stream, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
        recreated_stream, _ = _make_dialect_stream(["POSTGRESQL"])
        first_context, _ = _make_snapshot_context([initial_stream])
        second_context, _ = _make_snapshot_context([recreated_stream])
        with (
            mock.patch.object(first_database, "snapshot", return_value=first_context),
            mock.patch.object(
                second_database, "snapshot", return_value=second_context
            ) as second_snapshot,
        ):
            self.assertIs(
                await first_database.get_database_dialect(),
                DatabaseDialect.GOOGLE_STANDARD_SQL,
            )
            self.assertIs(
                await second_database.get_database_dialect(),
                DatabaseDialect.GOOGLE_STANDARD_SQL,
            )
            second_snapshot.assert_not_called()

            # Successful drop invalidates cache for sibling handles.
            client._database_admin_api = _make_admin_api()
            await first_database.drop()
            self.assertEqual(
                client._database_dialect_cache._dialects,
                {other_database.name: DatabaseDialect.GOOGLE_STANDARD_SQL},
            )
            self.assertIs(
                await second_database.get_database_dialect(),
                DatabaseDialect.POSTGRESQL,
            )
            second_snapshot.assert_called_once_with()

            # Failed drop also evicts the cache unconditionally while re-raising.
            client._database_admin_api = _make_admin_api(
                drop_side_effect=PermissionDenied("drop denied")
            )
            with self.assertRaisesRegex(PermissionDenied, "drop denied"):
                await first_database.drop()
            self.assertEqual(
                client._database_dialect_cache._dialects,
                {other_database.name: DatabaseDialect.GOOGLE_STANDARD_SQL},
            )
            client._database_admin_api = _make_admin_api()

        await explicit_database.drop()
        self.assertIs(explicit_database._database_dialect, DatabaseDialect.POSTGRESQL)

        stub_client = _StubClient()
        stub_client.database_admin_api = _make_admin_api()
        stub_instance = mock.Mock(spec=["name", "_client"])
        stub_instance.name = "projects/p/instances/i"
        stub_instance._client = stub_client
        await Database("stub-database", stub_instance).drop()

    async def test_drop_during_in_flight_lookup_wakes_waiter_and_preserves_replacement_flight(
        self,
    ):
        client = _make_client()
        client._database_admin_api = _make_admin_api()
        database = _make_database(client=client, database_id="recreated-database")
        stale_started = asyncio.Event()
        waiter_attached = asyncio.Event()
        replacement_started = asyncio.Event()
        release_stale = asyncio.Event()
        release_replacement = asyncio.Event()
        attempt = 0
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_attached.set()
            return result

        async def execute_sql(*args, **kwargs):
            nonlocal attempt
            attempt += 1
            if attempt == 1:
                stale_started.set()
                await release_stale.wait()
                result_set, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
                return result_set
            replacement_started.set()
            await release_replacement.wait()
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        stale_task = waiter_task = None
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(database, "snapshot", return_value=snapshot_context),
            ):
                stale_task = asyncio.create_task(database.get_database_dialect())
                await asyncio.wait_for(
                    stale_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                waiter_task = asyncio.create_task(database.get_database_dialect())
                await asyncio.wait_for(
                    waiter_attached.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                await database.drop()
                # Waiter wakes immediately from eviction and owns the replacement flight.
                await asyncio.wait_for(
                    replacement_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                release_stale.set()
                stale_dialect = await asyncio.wait_for(
                    stale_task, timeout=_WAIT_TIMEOUT_SECONDS
                )
                self.assertEqual(client._database_dialect_cache._dialects, {})
                with client._database_dialect_cache._guard:
                    self.assertIn(
                        database.name, client._database_dialect_cache._in_flight
                    )
                release_replacement.set()
                replacement_dialect = await asyncio.wait_for(
                    waiter_task, timeout=_WAIT_TIMEOUT_SECONDS
                )
        except asyncio.TimeoutError:
            self.fail("Drop during in-flight dialect lookup timed out (DEADLOCK)!")
        finally:
            release_stale.set()
            release_replacement.set()
            await _cancel_tasks(stale_task, waiter_task)

        self.assertIs(stale_dialect, DatabaseDialect.GOOGLE_STANDARD_SQL)
        self.assertIs(replacement_dialect, DatabaseDialect.POSTGRESQL)
        self.assertIs(
            client._database_dialect_cache._dialects[database.name],
            DatabaseDialect.POSTGRESQL,
        )

    async def test_client_without_dialect_cache_queries_directly_and_enforces_deadline(
        self,
    ):
        for label, stub_client in (
            ("stub_client", _StubClient()),
            ("unspecced_mock", mock.Mock()),
        ):
            with self.subTest(client_type=label):
                instance = mock.Mock(spec=["name", "_client"])
                instance.name = "projects/p/instances/i"
                instance._client = stub_client
                database = Database("database", instance)
                first_stream, _ = _make_dialect_stream(["POSTGRESQL"])
                second_stream, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
                snapshot_context, _ = _make_snapshot_context(
                    [first_stream, second_stream]
                )
                with mock.patch.object(
                    database, "snapshot", return_value=snapshot_context
                ) as mock_snapshot:
                    with self.assertRaisesRegex(
                        DeadlineExceeded,
                        r"Timed out waiting to resolve database dialect\.",
                    ):
                        await database.get_database_dialect(timeout=0)
                    self.assertIs(
                        await database.get_database_dialect(),
                        DatabaseDialect.POSTGRESQL,
                    )
                    self.assertIs(
                        await database.get_database_dialect(),
                        DatabaseDialect.GOOGLE_STANDARD_SQL,
                    )
                self.assertEqual(mock_snapshot.call_count, 2)

    async def test_errors_are_not_cached_and_do_not_poison_retries(self):
        errors = [
            DeadlineExceeded("deadline exceeded"),
            ResourceExhausted("resource exhausted"),
            ServiceUnavailable("service unavailable"),
            Cancelled("cancelled"),
            Aborted("aborted"),
            InternalServerError("Received unexpected EOS on DATA frame"),
            NotFound("database not found"),
            PermissionDenied("missing role permission"),
            Unauthenticated("expired token"),
            InvalidArgument("invalid query"),
        ]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                client = _make_client()
                database = _make_database(client=client)
                success_stream, _ = _make_dialect_stream(["POSTGRESQL"])
                snapshot_context, _ = _make_snapshot_context([error, success_stream])
                with mock.patch.object(
                    database, "snapshot", return_value=snapshot_context
                ):
                    with self.assertRaisesRegex(type(error), error.message):
                        await database.get_database_dialect()
                    self.assertIs(
                        await database.get_database_dialect(),
                        DatabaseDialect.POSTGRESQL,
                    )
                self.assertEqual(client._database_dialect_cache._in_flight, {})

    async def test_concurrent_same_database_lookups_coalesce(self):
        client = _make_client()
        first_database = _make_database(client=client, database_id="shared-database")
        second_database = _make_database(client=client, database_id="shared-database")
        query_started = asyncio.Event()
        waiters_ready = asyncio.Event()
        release_query = asyncio.Event()
        call_count = 0
        waiter_count = 0
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            nonlocal waiter_count
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_count += 1
                if waiter_count == 2:
                    waiters_ready.set()
            return result

        async def execute_sql(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            query_started.set()
            await release_query.wait()
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        first_task = same_handle_task = second_task = None
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(Database, "snapshot", return_value=snapshot_context),
            ):
                first_task = asyncio.create_task(first_database.get_database_dialect())
                await asyncio.wait_for(
                    query_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                same_handle_task = asyncio.create_task(
                    first_database.get_database_dialect()
                )
                second_task = asyncio.create_task(
                    second_database.get_database_dialect()
                )
                await asyncio.wait_for(
                    waiters_ready.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                release_query.set()
                results = await asyncio.wait_for(
                    asyncio.gather(first_task, same_handle_task, second_task),
                    timeout=_WAIT_TIMEOUT_SECONDS,
                )
        except asyncio.TimeoutError:
            self.fail("Concurrent dialect coalescing test timed out (DEADLOCK)!")
        finally:
            release_query.set()
            await _cancel_tasks(first_task, same_handle_task, second_task)

        self.assertEqual(results, [DatabaseDialect.POSTGRESQL] * 3)
        self.assertEqual(call_count, 1)
        self.assertEqual(client._database_dialect_cache._in_flight, {})

    async def test_concurrent_distinct_databases_do_not_block_each_other(self):
        client = _make_client()
        first_database = _make_database(client=client, database_id="database-one")
        second_database = _make_database(client=client, database_id="database-two")
        first_started = asyncio.Event()
        release_first = asyncio.Event()

        async def execute_first(*args, **kwargs):
            first_started.set()
            await release_first.wait()
            result_set, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
            return result_set

        second_stream, _ = _make_dialect_stream(["POSTGRESQL"])
        first_context, _ = _make_snapshot_context(execute_first)
        second_context, _ = _make_snapshot_context([second_stream])
        first_task = None
        try:
            with (
                mock.patch.object(
                    first_database, "snapshot", return_value=first_context
                ),
                mock.patch.object(
                    second_database, "snapshot", return_value=second_context
                ),
            ):
                first_task = asyncio.create_task(first_database.get_database_dialect())
                await asyncio.wait_for(
                    first_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                second_dialect = await asyncio.wait_for(
                    second_database.get_database_dialect(),
                    timeout=_WAIT_TIMEOUT_SECONDS,
                )
                release_first.set()
                first_dialect = await asyncio.wait_for(
                    first_task, timeout=_WAIT_TIMEOUT_SECONDS
                )
        except asyncio.TimeoutError:
            self.fail("Distinct database dialect lookup timed out (DEADLOCK)!")
        finally:
            release_first.set()
            await _cancel_tasks(first_task)

        self.assertIs(first_dialect, DatabaseDialect.GOOGLE_STANDARD_SQL)
        self.assertIs(second_dialect, DatabaseDialect.POSTGRESQL)
        self.assertEqual(client._database_dialect_cache._in_flight, {})

    async def test_leader_cancellation_wakes_waiter_to_retry_with_own_options(self):
        client = _make_client()
        first_database = _make_database(client=client, database_id="shared-database")
        second_database = _make_database(client=client, database_id="shared-database")
        first_started = asyncio.Event()
        waiter_registered = asyncio.Event()
        observed_timeouts = []
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_registered.set()
            return result

        async def execute_first(*args, timeout=None, **kwargs):
            observed_timeouts.append(timeout)
            first_started.set()
            await asyncio.Future()

        async def execute_second(*args, timeout=None, **kwargs):
            observed_timeouts.append(timeout)
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        first_context, _ = _make_snapshot_context(execute_first)
        second_context, _ = _make_snapshot_context(execute_second)
        first_task = second_task = None
        try:
            with (
                mock.patch(_MONOTONIC_PATH, return_value=100.0),
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(
                    first_database, "snapshot", return_value=first_context
                ),
                mock.patch.object(
                    second_database, "snapshot", return_value=second_context
                ),
            ):
                first_task = asyncio.create_task(
                    first_database.get_database_dialect(timeout=1.5)
                )
                await asyncio.wait_for(
                    first_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                second_task = asyncio.create_task(
                    second_database.get_database_dialect(timeout=9.0)
                )
                await asyncio.wait_for(
                    waiter_registered.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                first_task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(first_task, timeout=_WAIT_TIMEOUT_SECONDS)
                second_dialect = await asyncio.wait_for(
                    second_task, timeout=_WAIT_TIMEOUT_SECONDS
                )
        except asyncio.TimeoutError:
            self.fail("Waiter recovery after cancellation timed out (DEADLOCK)!")
        finally:
            await _cancel_tasks(first_task, second_task)

        self.assertIs(second_dialect, DatabaseDialect.POSTGRESQL)
        self.assertEqual(observed_timeouts, [1.5, 9.0])
        self.assertEqual(client._database_dialect_cache._in_flight, {})

    async def test_leader_exception_wakes_multiple_waiters_for_single_retry(self):
        client = _make_client()
        database = _make_database(client=client, database_id="shared-database")
        first_started = asyncio.Event()
        initial_waiters_ready = asyncio.Event()
        retry_started = asyncio.Event()
        retry_waiter_ready = asyncio.Event()
        release_first = asyncio.Event()
        release_retry = asyncio.Event()
        call_count = 0
        waiter_count = 0
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            nonlocal waiter_count
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_count += 1
                if waiter_count == 2:
                    initial_waiters_ready.set()
                elif waiter_count == 3:
                    retry_waiter_ready.set()
            return result

        async def execute_sql(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                first_started.set()
                await release_first.wait()
                raise ServiceUnavailable("transient outage")
            retry_started.set()
            await release_retry.wait()
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        leader = waiter_one = waiter_two = None
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(database, "snapshot", return_value=snapshot_context),
            ):
                leader = asyncio.create_task(database.get_database_dialect())
                await asyncio.wait_for(
                    first_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                waiter_one = asyncio.create_task(database.get_database_dialect())
                waiter_two = asyncio.create_task(database.get_database_dialect())
                await asyncio.wait_for(
                    initial_waiters_ready.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                release_first.set()
                with self.assertRaisesRegex(ServiceUnavailable, "transient outage"):
                    await asyncio.wait_for(leader, timeout=_WAIT_TIMEOUT_SECONDS)
                await asyncio.wait_for(
                    retry_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                await asyncio.wait_for(
                    retry_waiter_ready.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                release_retry.set()
                results = await asyncio.wait_for(
                    asyncio.gather(waiter_one, waiter_two),
                    timeout=_WAIT_TIMEOUT_SECONDS,
                )
        except asyncio.TimeoutError:
            self.fail("Multi-waiter leader failure recovery timed out (DEADLOCK)!")
        finally:
            release_first.set()
            release_retry.set()
            await _cancel_tasks(leader, waiter_one, waiter_two)

        self.assertEqual(results, [DatabaseDialect.POSTGRESQL] * 2)
        self.assertEqual(call_count, 2)

    async def test_waiter_cancellation_preserves_in_flight_leader_for_third_caller(
        self,
    ):
        client = _make_client()
        database = _make_database(client=client, database_id="shared-database")
        leader_started = asyncio.Event()
        second_waiting = asyncio.Event()
        third_waiting = asyncio.Event()
        release_leader = asyncio.Event()
        call_count = 0
        waiters_seen = 0
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            nonlocal waiters_seen
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiters_seen += 1
                if waiters_seen == 1:
                    second_waiting.set()
                elif waiters_seen == 2:
                    third_waiting.set()
            return result

        async def execute_sql(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            leader_started.set()
            await release_leader.wait()
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        leader_task = waiter_task = third_task = None
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(database, "snapshot", return_value=snapshot_context),
            ):
                leader_task = asyncio.create_task(database.get_database_dialect())
                await asyncio.wait_for(
                    leader_started.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                waiter_task = asyncio.create_task(database.get_database_dialect())
                await asyncio.wait_for(
                    second_waiting.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                waiter_task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await asyncio.wait_for(waiter_task, timeout=_WAIT_TIMEOUT_SECONDS)
                with client._database_dialect_cache._guard:
                    self.assertIn(
                        database.name, client._database_dialect_cache._in_flight
                    )
                third_task = asyncio.create_task(database.get_database_dialect())
                await asyncio.wait_for(
                    third_waiting.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                )
                release_leader.set()
                leader_result, third_result = await asyncio.wait_for(
                    asyncio.gather(leader_task, third_task),
                    timeout=_WAIT_TIMEOUT_SECONDS,
                )
        except asyncio.TimeoutError:
            self.fail("Waiter cancellation coalescing test timed out (DEADLOCK)!")
        finally:
            release_leader.set()
            await _cancel_tasks(leader_task, waiter_task, third_task)

        self.assertIs(leader_result, DatabaseDialect.POSTGRESQL)
        self.assertIs(third_result, DatabaseDialect.POSTGRESQL)
        self.assertEqual(call_count, 1)

    async def test_timeout_bounds_waiter_shrinks_remaining_budget_and_handles_special_values(
        self,
    ):
        client = _make_client()
        cold_database = _make_database(client=client, database_id="cold-database")
        warm_handle = _make_database(
            client=client,
            database_id="warm-handle",
            database_dialect=DatabaseDialect.POSTGRESQL,
        )
        warm_cached_database = _make_database(client=client, database_id="warm-cached")
        client._database_dialect_cache._dialects[warm_cached_database.name] = (
            DatabaseDialect.POSTGRESQL
        )

        for bool_timeout in (True, False):
            with self.subTest(bool_timeout=bool_timeout):
                with self.assertRaisesRegex(TypeError, r"timeout must not be a bool\."):
                    await cold_database.get_database_dialect(timeout=bool_timeout)

        for target in (cold_database, warm_handle):
            with self.assertRaisesRegex(ValueError, r"timeout must not be NaN\."):
                await target.get_database_dialect(timeout=math.nan)

        for warm_target in (warm_handle, warm_cached_database):
            self.assertIs(
                await warm_target.get_database_dialect(timeout=0),
                DatabaseDialect.POSTGRESQL,
            )

        for expired_timeout in (0, -1.0, -math.inf, -(10**400)):
            with self.subTest(timeout=expired_timeout):
                with mock.patch.object(cold_database, "snapshot") as mock_snapshot:
                    with self.assertRaisesRegex(
                        DeadlineExceeded,
                        r"Timed out waiting to resolve database dialect\.",
                    ):
                        await cold_database.get_database_dialect(
                            timeout=expired_timeout
                        )
                mock_snapshot.assert_not_called()

        # Timeouts >= threading.TIMEOUT_MAX pass timeout=None to real event_wait.
        original_event_wait = _DialectCrossSync.event_wait
        for index, huge_timeout in enumerate(
            (threading.TIMEOUT_MAX, threading.TIMEOUT_MAX * 2)
        ):
            with self.subTest(huge_timeout=huge_timeout):
                huge_database = _make_database(
                    client=client, database_id=f"huge-timeout-{index}"
                )
                huge_event = asyncio.Event()
                waiter_attached = asyncio.Event()
                observed_timeouts = []

                async def spy_event_wait(event, timeout=None):
                    if event is huge_event:
                        observed_timeouts.append(timeout)
                        waiter_attached.set()
                    return await original_event_wait(event, timeout=timeout)

                with client._database_dialect_cache._guard:
                    client._database_dialect_cache._in_flight[huge_database.name] = (
                        huge_event
                    )
                with mock.patch(_EVENT_WAIT_PATH, side_effect=spy_event_wait):
                    huge_task = asyncio.create_task(
                        huge_database.get_database_dialect(timeout=huge_timeout)
                    )
                    try:
                        await asyncio.wait_for(
                            waiter_attached.wait(), timeout=_WAIT_TIMEOUT_SECONDS
                        )
                        with client._database_dialect_cache._guard:
                            client._database_dialect_cache._dialects[
                                huge_database.name
                            ] = DatabaseDialect.POSTGRESQL
                        huge_event.set()
                        self.assertIs(
                            await asyncio.wait_for(
                                huge_task, timeout=_WAIT_TIMEOUT_SECONDS
                            ),
                            DatabaseDialect.POSTGRESQL,
                        )
                    finally:
                        huge_event.set()
                        await _cancel_tasks(huge_task)
                self.assertEqual(observed_timeouts, [None])

        # +inf forwards directly without deadline arithmetic.
        inf_database = _make_database(client=client, database_id="inf-database")
        inf_stream, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
        inf_context, inf_snapshot = _make_snapshot_context([inf_stream])
        with mock.patch.object(inf_database, "snapshot", return_value=inf_context):
            await inf_database.get_database_dialect(timeout=math.inf)
        inf_snapshot.execute_sql.assert_awaited_once_with(
            sql=_DATABASE_DIALECT_QUERY,
            retry=gapic_v1.method.DEFAULT,
            timeout=math.inf,
        )

        # Waiter expires while leader stays stalled, then succeeds if filled at expiry.
        waiter = _make_database(client=client, database_id="stalled-database")
        with client._database_dialect_cache._guard:
            client._database_dialect_cache._in_flight[waiter.name] = asyncio.Event()
        clock = [100.0]

        async def expire_wait(event, timeout=None):
            self.assertEqual(timeout, 1.0)
            clock[0] = 101.0

        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch(_EVENT_WAIT_PATH, side_effect=expire_wait),
        ):
            with self.assertRaisesRegex(
                DeadlineExceeded, r"Timed out waiting to resolve database dialect\."
            ):
                await waiter.get_database_dialect(timeout=1.0)

        clock[0] = 200.0

        async def populate_at_expiry(event, timeout=None):
            client._database_dialect_cache._dialects[waiter.name] = (
                DatabaseDialect.POSTGRESQL
            )
            clock[0] = 205.0

        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch(_EVENT_WAIT_PATH, side_effect=populate_at_expiry),
        ):
            self.assertIs(
                await waiter.get_database_dialect(timeout=1.0),
                DatabaseDialect.POSTGRESQL,
            )

        # Waiter promoted after leader failure forwards remaining budget minus checkout time.
        takeover = _make_database(client=client, database_id="takeover-database")
        with client._database_dialect_cache._guard:
            client._database_dialect_cache._in_flight[takeover.name] = asyncio.Event()
        clock[0] = 300.0

        async def leader_fails_after_delay(event, timeout=None):
            self.assertEqual(timeout, 1.0)
            with client._database_dialect_cache._guard:
                client._database_dialect_cache._in_flight.pop(takeover.name)
            clock[0] = 300.5

        takeover_stream, _ = _make_dialect_stream(["POSTGRESQL"])
        takeover_context, takeover_snapshot = _make_snapshot_context([takeover_stream])

        async def enter_takeover_snapshot():
            clock[0] = 300.75
            return takeover_snapshot

        takeover_context.__aenter__.side_effect = enter_takeover_snapshot
        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch(_EVENT_WAIT_PATH, side_effect=leader_fails_after_delay),
            mock.patch.object(takeover, "snapshot", return_value=takeover_context),
        ):
            self.assertIs(
                await takeover.get_database_dialect(timeout=1.0),
                DatabaseDialect.POSTGRESQL,
            )
        takeover_snapshot.execute_sql.assert_awaited_once_with(
            sql=_DATABASE_DIALECT_QUERY,
            retry=gapic_v1.method.DEFAULT,
            timeout=0.25,
        )

        # Expiring during snapshot checkout skips execute_sql cleanly.
        slow_checkout = _make_database(client=client, database_id="slow-checkout")
        slow_snapshot = mock.Mock()
        slow_snapshot.execute_sql = mock.AsyncMock()
        slow_context = mock.AsyncMock()

        async def enter_after_expiry():
            clock[0] = 401.0
            return slow_snapshot

        slow_context.__aenter__.side_effect = enter_after_expiry
        slow_context.__aexit__.return_value = False
        clock[0] = 400.0
        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch.object(slow_checkout, "snapshot", return_value=slow_context),
        ):
            with self.assertRaisesRegex(
                DeadlineExceeded, r"Timed out waiting to resolve database dialect\."
            ):
                await slow_checkout.get_database_dialect(timeout=1.0)
        slow_snapshot.execute_sql.assert_not_awaited()

    async def test_forwards_retry_and_timeout_sentinels(self):
        custom_retry = AsyncRetry(initial=0.1, maximum=1.0)
        for retry_value, timeout_value in (
            (gapic_v1.method.DEFAULT, gapic_v1.method.DEFAULT),
            (None, None),
            (custom_retry, 12.5),
        ):
            with self.subTest(retry=retry_value, timeout=timeout_value):
                database = _make_database()
                result_set, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
                snapshot_context, snapshot = _make_snapshot_context([result_set])
                with (
                    mock.patch(_MONOTONIC_PATH, return_value=10.0),
                    mock.patch.object(
                        database, "snapshot", return_value=snapshot_context
                    ),
                ):
                    self.assertIs(
                        await database.get_database_dialect(
                            retry=retry_value, timeout=timeout_value
                        ),
                        DatabaseDialect.GOOGLE_STANDARD_SQL,
                    )
                snapshot.execute_sql.assert_awaited_once_with(
                    sql=_DATABASE_DIALECT_QUERY,
                    retry=retry_value,
                    timeout=timeout_value,
                )
