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

"""Unit tests for sync cached data-plane database dialect detection."""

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
from google.api_core.retry import Retry
from google.auth.credentials import AnonymousCredentials
from google.protobuf.empty_pb2 import Empty
from google.protobuf.struct_pb2 import NULL_VALUE, Value

from google.cloud.spanner_admin_database_v1.types import DatabaseDialect
from google.cloud.spanner_v1._database_dialect import (
    _DATABASE_DIALECT_QUERY,
    _is_resolved_dialect,
    _parse_database_dialect_row,
)
from google.cloud.spanner_v1._database_dialect import (
    CrossSync as _DialectCrossSync,
)
from google.cloud.spanner_v1.client import Client
from google.cloud.spanner_v1.database import Database
from google.cloud.spanner_v1.streamed import StreamedResultSet
from google.cloud.spanner_v1.types.result_set import PartialResultSet, ResultSetMetadata
from google.cloud.spanner_v1.types.type import StructType, Type, TypeCode

_WAIT_TIMEOUT_SECONDS = 5.0
_MONOTONIC_PATH = "google.cloud.spanner_v1._database_dialect.time.monotonic"
_EVENT_WAIT_PATH = (
    "google.cloud.spanner_v1._database_dialect.CrossSync._Sync_Impl.event_wait"
)


class _OtherIntEnum(IntEnum):
    ONE = 1


class _SimulatedAbort(BaseException):
    """BaseException subclass modeling caller interruption in synchronous code."""


class _StubClient:
    route_to_leader_enabled = False
    directed_read_options = None
    default_transaction_options = None


class _ClosingResponseIterator:
    """Hermetic sync stream of PartialResultSets that tracks closure."""

    def __init__(self, items):
        self._iterator = iter(items)
        self.closed = False

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self._iterator)
        if isinstance(item, BaseException):
            raise item
        return item

    def close(self):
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
    """Build a StreamedResultSet backed by a close-tracking sync iterator."""
    response_iterator = _ClosingResponseIterator(
        [_make_partial(values, column_names=column_names)]
    )
    return StreamedResultSet(response_iterator), response_iterator


def _make_snapshot_context(execute_sql_side_effect):
    """Build a sync snapshot context manager delegating execute_sql."""
    snapshot = mock.Mock()
    snapshot.execute_sql = mock.Mock(side_effect=execute_sql_side_effect)
    context_manager = mock.MagicMock()
    context_manager.__enter__.return_value = snapshot
    context_manager.__exit__.return_value = False
    return context_manager, snapshot


def _make_client(project="test-project"):
    """Create a hermetic sync Client that opens no network connections."""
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
    """Create a Database bound to a hermetic sync Client without RPCs."""
    owner_client = client if client is not None else _make_client()
    return Database(
        database_id,
        owner_client.instance(instance_id),
        database_dialect=database_dialect,
        database_role=database_role,
    )


def _make_admin_api(*, drop_side_effect=None):
    admin_api = mock.Mock()
    admin_api.drop_database.return_value = Empty()
    admin_api.drop_database.side_effect = drop_side_effect
    return admin_api


class TestSyncDatabaseDialect(unittest.TestCase):
    def _join_workers(self, *workers):
        for worker in workers:
            if worker is not None:
                worker.join(timeout=_WAIT_TIMEOUT_SECONDS)
                self.assertFalse(worker.is_alive(), "Worker thread hung (DEADLOCK)!")

    def test_construction_is_lazy_without_query(self):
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

    def test_get_database_dialect_supported_and_empty_rows(self):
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
                    dialect = database.get_database_dialect()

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
                snapshot.execute_sql.assert_called_once_with(
                    sql=expected_sql,
                    retry=gapic_v1.method.DEFAULT,
                    timeout=gapic_v1.method.DEFAULT,
                )

    def test_get_database_dialect_invalid_results_raise_and_do_not_cache(self):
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
                        database.get_database_dialect()

                self.assertTrue(response_iterator.closed)
                self.assertEqual(client._database_dialect_cache._dialects, {})
                self.assertEqual(client._database_dialect_cache._in_flight, {})

    def test_multiple_rows_across_chunks_stops_before_trailing_partial(self):
        response_iterator = _ClosingResponseIterator(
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
                database.get_database_dialect()
        self.assertTrue(response_iterator.closed)

    def test_mid_stream_error_closes_iterator_and_does_not_cache(self):
        client = _make_client()
        database = _make_database(client=client)
        response_iterator = _ClosingResponseIterator(
            [_make_partial([]), ServiceUnavailable("stream interrupted")]
        )
        snapshot_context, _ = _make_snapshot_context(
            [StreamedResultSet(response_iterator)]
        )
        with mock.patch.object(database, "snapshot", return_value=snapshot_context):
            with self.assertRaisesRegex(ServiceUnavailable, "stream interrupted"):
                database.get_database_dialect()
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

    def test_explicit_constructor_dialect_skips_rpc_beats_client_cache_and_stays_local(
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
                explicit_database.get_database_dialect(),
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
                raw_int_database.get_database_dialect(),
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
                        database.get_database_dialect(),
                        DatabaseDialect.POSTGRESQL,
                    )
                query_snapshot.assert_called_once_with()

    def test_cache_shared_across_handles_and_roles_and_isolated_by_name_and_client(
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
                self.assertIs(database.get_database_dialect(), expected)
            mock_snapshot.assert_called_once_with()

        for shared_database in (google_sql_database, sibling_database, role_database):
            with mock.patch.object(shared_database, "snapshot") as shared_snapshot:
                self.assertIs(
                    shared_database.get_database_dialect(),
                    DatabaseDialect.GOOGLE_STANDARD_SQL,
                )
            shared_snapshot.assert_not_called()

    def test_drop_evicts_client_cache_for_sibling_handles_and_preserves_explicit_dialect(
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
                first_database.get_database_dialect(),
                DatabaseDialect.GOOGLE_STANDARD_SQL,
            )
            self.assertIs(
                second_database.get_database_dialect(),
                DatabaseDialect.GOOGLE_STANDARD_SQL,
            )
            second_snapshot.assert_not_called()

            client._database_admin_api = _make_admin_api()
            first_database.drop()
            self.assertEqual(
                client._database_dialect_cache._dialects,
                {other_database.name: DatabaseDialect.GOOGLE_STANDARD_SQL},
            )
            self.assertIs(
                second_database.get_database_dialect(), DatabaseDialect.POSTGRESQL
            )
            second_snapshot.assert_called_once_with()

            client._database_admin_api = _make_admin_api(
                drop_side_effect=PermissionDenied("drop denied")
            )
            with self.assertRaisesRegex(PermissionDenied, "drop denied"):
                first_database.drop()
            self.assertEqual(
                client._database_dialect_cache._dialects,
                {other_database.name: DatabaseDialect.GOOGLE_STANDARD_SQL},
            )
            client._database_admin_api = _make_admin_api()

        explicit_database.drop()
        self.assertIs(explicit_database._database_dialect, DatabaseDialect.POSTGRESQL)

        stub_client = _StubClient()
        stub_client.database_admin_api = _make_admin_api()
        stub_instance = mock.Mock(spec=["name", "_client"])
        stub_instance.name = "projects/p/instances/i"
        stub_instance._client = stub_client
        Database("stub-database", stub_instance).drop()

    def test_drop_during_in_flight_lookup_wakes_waiter_and_preserves_replacement_flight(
        self,
    ):
        client = _make_client()
        client._database_admin_api = _make_admin_api()
        database = _make_database(client=client, database_id="recreated-database")
        stale_started = threading.Event()
        waiter_attached = threading.Event()
        replacement_started = threading.Event()
        release_stale = threading.Event()
        release_replacement = threading.Event()
        attempt_lock = threading.Lock()
        attempt = 0
        results = {}
        errors = []
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_attached.set()
            return result

        def execute_sql(*args, **kwargs):
            nonlocal attempt
            with attempt_lock:
                attempt += 1
                current_attempt = attempt
            if current_attempt == 1:
                stale_started.set()
                if not release_stale.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                    raise TimeoutError("Timed out waiting to release stale lookup.")
                result_set, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
                return result_set
            replacement_started.set()
            if not release_replacement.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                raise TimeoutError("Timed out waiting to release replacement lookup.")
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        def run_lookup(key):
            try:
                results[key] = database.get_database_dialect()
            except BaseException as error:
                errors.append(error)

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(database, "snapshot", return_value=snapshot_context),
            ):
                stale_worker = threading.Thread(
                    target=run_lookup, args=("stale",), daemon=True
                )
                waiter_worker = threading.Thread(
                    target=run_lookup, args=("replacement",), daemon=True
                )
                stale_worker.start()
                self.assertTrue(
                    stale_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Stale lookup did not start in time (DEADLOCK)!",
                )
                waiter_worker.start()
                self.assertTrue(
                    waiter_attached.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Waiter did not attach before drop (DEADLOCK)!",
                )
                database.drop()
                self.assertTrue(
                    replacement_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Waiter did not start replacement lookup after drop (DEADLOCK)!",
                )
                release_stale.set()
                self._join_workers(stale_worker)
                self.assertEqual(client._database_dialect_cache._dialects, {})
                with client._database_dialect_cache._guard:
                    self.assertIn(
                        database.name, client._database_dialect_cache._in_flight
                    )
                release_replacement.set()
                self._join_workers(waiter_worker)
        finally:
            release_stale.set()
            release_replacement.set()

        self.assertEqual(errors, [])
        self.assertIs(results["stale"], DatabaseDialect.GOOGLE_STANDARD_SQL)
        self.assertIs(results["replacement"], DatabaseDialect.POSTGRESQL)
        self.assertIs(
            client._database_dialect_cache._dialects[database.name],
            DatabaseDialect.POSTGRESQL,
        )

    def test_client_without_dialect_cache_queries_directly_and_enforces_deadline(self):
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
                        database.get_database_dialect(timeout=0)
                    self.assertIs(
                        database.get_database_dialect(), DatabaseDialect.POSTGRESQL
                    )
                    self.assertIs(
                        database.get_database_dialect(),
                        DatabaseDialect.GOOGLE_STANDARD_SQL,
                    )
                self.assertEqual(mock_snapshot.call_count, 2)

    def test_errors_are_not_cached_and_do_not_poison_retries(self):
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
                        database.get_database_dialect()
                    self.assertIs(
                        database.get_database_dialect(), DatabaseDialect.POSTGRESQL
                    )
                self.assertEqual(client._database_dialect_cache._in_flight, {})

    def test_concurrent_same_database_lookups_coalesce(self):
        client = _make_client()
        first_database = _make_database(client=client, database_id="shared-database")
        second_database = _make_database(client=client, database_id="shared-database")
        query_started = threading.Event()
        waiters_ready = threading.Event()
        release_query = threading.Event()
        counter_lock = threading.Lock()
        call_count = 0
        waiter_count = 0
        results = {}
        errors = []
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            nonlocal waiter_count
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                with counter_lock:
                    waiter_count += 1
                    if waiter_count == 2:
                        waiters_ready.set()
            return result

        def execute_sql(*args, **kwargs):
            nonlocal call_count
            with counter_lock:
                call_count += 1
            query_started.set()
            if not release_query.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                raise TimeoutError("Timed out waiting to release query.")
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        def run_lookup(key, database):
            try:
                results[key] = database.get_database_dialect()
            except BaseException as error:
                errors.append(error)

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(Database, "snapshot", return_value=snapshot_context),
            ):
                first_worker = threading.Thread(
                    target=run_lookup, args=("first", first_database), daemon=True
                )
                same_handle_worker = threading.Thread(
                    target=run_lookup, args=("same_handle", first_database), daemon=True
                )
                second_worker = threading.Thread(
                    target=run_lookup, args=("second", second_database), daemon=True
                )
                first_worker.start()
                self.assertTrue(
                    query_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "First lookup did not start in time (DEADLOCK)!",
                )
                same_handle_worker.start()
                second_worker.start()
                self.assertTrue(
                    waiters_ready.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Waiters did not attach to in-flight lookup in time (DEADLOCK)!",
                )
                release_query.set()
                self._join_workers(first_worker, same_handle_worker, second_worker)
        finally:
            release_query.set()

        self.assertEqual(errors, [])
        self.assertEqual(
            results,
            {
                "first": DatabaseDialect.POSTGRESQL,
                "same_handle": DatabaseDialect.POSTGRESQL,
                "second": DatabaseDialect.POSTGRESQL,
            },
        )
        self.assertEqual(call_count, 1)
        self.assertEqual(client._database_dialect_cache._in_flight, {})

    def test_concurrent_distinct_databases_do_not_block_each_other(self):
        client = _make_client()
        first_database = _make_database(client=client, database_id="database-one")
        second_database = _make_database(client=client, database_id="database-two")
        first_started = threading.Event()
        release_first = threading.Event()
        results = {}
        errors = []

        def execute_first(*args, **kwargs):
            first_started.set()
            if not release_first.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                raise TimeoutError("Timed out waiting to release first query.")
            result_set, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
            return result_set

        def run_lookup(key, database):
            try:
                results[key] = database.get_database_dialect()
            except BaseException as error:
                errors.append(error)

        second_stream, _ = _make_dialect_stream(["POSTGRESQL"])
        first_context, _ = _make_snapshot_context(execute_first)
        second_context, _ = _make_snapshot_context([second_stream])
        try:
            with (
                mock.patch.object(
                    first_database, "snapshot", return_value=first_context
                ),
                mock.patch.object(
                    second_database, "snapshot", return_value=second_context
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
                    first_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "First database query did not start in time (DEADLOCK)!",
                )
                second_worker.start()
                self._join_workers(second_worker)
                release_first.set()
                self._join_workers(first_worker)
        finally:
            release_first.set()

        self.assertEqual(errors, [])
        self.assertIs(results["first"], DatabaseDialect.GOOGLE_STANDARD_SQL)
        self.assertIs(results["second"], DatabaseDialect.POSTGRESQL)
        self.assertEqual(client._database_dialect_cache._in_flight, {})

    def test_leader_cancellation_wakes_waiter_to_retry_with_own_options(self):
        client = _make_client()
        first_database = _make_database(client=client, database_id="shared-database")
        second_database = _make_database(client=client, database_id="shared-database")
        first_started = threading.Event()
        waiter_registered = threading.Event()
        observed_timeouts = []
        first_errors = []
        second_results = []
        second_errors = []
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                waiter_registered.set()
            return result

        def execute_first(*args, timeout=None, **kwargs):
            observed_timeouts.append(timeout)
            first_started.set()
            if not waiter_registered.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                raise TimeoutError("Waiter did not register in time.")
            raise _SimulatedAbort("aborted caller")

        def execute_second(*args, timeout=None, **kwargs):
            observed_timeouts.append(timeout)
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        def run_first():
            try:
                first_database.get_database_dialect(timeout=1.5)
            except BaseException as error:
                first_errors.append(error)

        def run_second():
            try:
                second_results.append(second_database.get_database_dialect(timeout=9.0))
            except BaseException as error:
                second_errors.append(error)

        first_context, _ = _make_snapshot_context(execute_first)
        second_context, _ = _make_snapshot_context(execute_second)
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
                first_worker = threading.Thread(target=run_first, daemon=True)
                second_worker = threading.Thread(target=run_second, daemon=True)
                first_worker.start()
                self.assertTrue(
                    first_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "First lookup did not start in time (DEADLOCK)!",
                )
                second_worker.start()
                self._join_workers(first_worker, second_worker)
        finally:
            waiter_registered.set()

        self.assertEqual(len(first_errors), 1)
        self.assertIsInstance(first_errors[0], _SimulatedAbort)
        self.assertEqual(str(first_errors[0]), "aborted caller")
        self.assertEqual(second_errors, [])
        self.assertEqual(second_results, [DatabaseDialect.POSTGRESQL])
        self.assertEqual(observed_timeouts, [1.5, 9.0])
        self.assertEqual(client._database_dialect_cache._in_flight, {})

    def test_leader_exception_wakes_multiple_waiters_for_single_retry(self):
        client = _make_client()
        database = _make_database(client=client, database_id="shared-database")
        first_started = threading.Event()
        initial_waiters_ready = threading.Event()
        retry_started = threading.Event()
        retry_waiter_ready = threading.Event()
        release_first = threading.Event()
        release_retry = threading.Event()
        counter_lock = threading.Lock()
        call_count = 0
        waiter_count = 0
        leader_errors = []
        waiter_results = {}
        waiter_errors = []
        original_claim = client._database_dialect_cache._claim_or_wait

        def spy_claim(*args, **kwargs):
            nonlocal waiter_count
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                with counter_lock:
                    waiter_count += 1
                    if waiter_count == 2:
                        initial_waiters_ready.set()
                    elif waiter_count == 3:
                        retry_waiter_ready.set()
            return result

        def execute_sql(*args, **kwargs):
            nonlocal call_count
            with counter_lock:
                call_count += 1
                current_call = call_count
            if current_call == 1:
                first_started.set()
                if not release_first.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                    raise TimeoutError("Timed out releasing failing leader.")
                raise ServiceUnavailable("transient outage")
            retry_started.set()
            if not release_retry.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                raise TimeoutError("Timed out releasing retry leader.")
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        def run_lookup(key, error_sink):
            try:
                waiter_results[key] = database.get_database_dialect()
            except BaseException as error:
                error_sink.append(error)

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch.object(database, "snapshot", return_value=snapshot_context),
            ):
                leader = threading.Thread(
                    target=run_lookup, args=("leader", leader_errors), daemon=True
                )
                waiter_one = threading.Thread(
                    target=run_lookup, args=("one", waiter_errors), daemon=True
                )
                waiter_two = threading.Thread(
                    target=run_lookup, args=("two", waiter_errors), daemon=True
                )
                leader.start()
                self.assertTrue(
                    first_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Leader did not start in time (DEADLOCK)!",
                )
                waiter_one.start()
                waiter_two.start()
                self.assertTrue(
                    initial_waiters_ready.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Initial waiters did not attach in time (DEADLOCK)!",
                )
                release_first.set()
                self._join_workers(leader)
                self.assertTrue(
                    retry_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Retry leader did not start in time (DEADLOCK)!",
                )
                self.assertTrue(
                    retry_waiter_ready.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Second waiter did not re-attach to retry in time (DEADLOCK)!",
                )
                release_retry.set()
                self._join_workers(waiter_one, waiter_two)
        finally:
            release_first.set()
            release_retry.set()

        self.assertEqual(len(leader_errors), 1)
        self.assertIsInstance(leader_errors[0], ServiceUnavailable)
        self.assertIn("transient outage", str(leader_errors[0]))
        self.assertEqual(waiter_errors, [])
        self.assertEqual(
            waiter_results,
            {
                "one": DatabaseDialect.POSTGRESQL,
                "two": DatabaseDialect.POSTGRESQL,
            },
        )
        self.assertEqual(call_count, 2)

    def test_waiter_cancellation_preserves_in_flight_leader_for_third_caller(self):
        client = _make_client()
        database = _make_database(client=client, database_id="shared-database")
        leader_started = threading.Event()
        third_waiting = threading.Event()
        release_leader = threading.Event()
        counter_lock = threading.Lock()
        call_count = 0
        waiters_seen = 0
        results = {}
        waiter_errors = []
        unexpected_errors = []
        original_claim = client._database_dialect_cache._claim_or_wait
        original_event_wait = _DialectCrossSync._Sync_Impl.event_wait

        def spy_claim(*args, **kwargs):
            nonlocal waiters_seen
            result = original_claim(*args, **kwargs)
            if result[1] is not None and not result[2]:
                with counter_lock:
                    waiters_seen += 1
                    if waiters_seen == 2:
                        third_waiting.set()
            return result

        def abort_first_waiter(event, timeout=None):
            with counter_lock:
                should_abort = waiters_seen == 1
            if should_abort:
                raise _SimulatedAbort("waiter aborted")
            return original_event_wait(event, timeout=timeout)

        def execute_sql(*args, **kwargs):
            nonlocal call_count
            with counter_lock:
                call_count += 1
            leader_started.set()
            if not release_leader.wait(timeout=_WAIT_TIMEOUT_SECONDS):
                raise TimeoutError("Timed out waiting to release leader.")
            result_set, _ = _make_dialect_stream(["POSTGRESQL"])
            return result_set

        def run_lookup(key, error_sink):
            try:
                results[key] = database.get_database_dialect()
            except BaseException as error:
                error_sink.append(error)

        snapshot_context, _ = _make_snapshot_context(execute_sql)
        try:
            with (
                mock.patch.object(
                    client._database_dialect_cache,
                    "_claim_or_wait",
                    side_effect=spy_claim,
                ),
                mock.patch(_EVENT_WAIT_PATH, side_effect=abort_first_waiter),
                mock.patch.object(database, "snapshot", return_value=snapshot_context),
            ):
                leader_worker = threading.Thread(
                    target=run_lookup, args=("leader", unexpected_errors), daemon=True
                )
                waiter_worker = threading.Thread(
                    target=run_lookup, args=("waiter", waiter_errors), daemon=True
                )
                third_worker = threading.Thread(
                    target=run_lookup, args=("third", unexpected_errors), daemon=True
                )
                leader_worker.start()
                self.assertTrue(
                    leader_started.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Leader lookup did not start in time (DEADLOCK)!",
                )
                waiter_worker.start()
                self._join_workers(waiter_worker)
                with client._database_dialect_cache._guard:
                    self.assertIn(
                        database.name, client._database_dialect_cache._in_flight
                    )
                third_worker.start()
                self.assertTrue(
                    third_waiting.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                    "Third caller did not coalesce onto leader in time (DEADLOCK)!",
                )
                release_leader.set()
                self._join_workers(leader_worker, third_worker)
        finally:
            release_leader.set()

        self.assertEqual(unexpected_errors, [])
        self.assertEqual(len(waiter_errors), 1)
        self.assertIsInstance(waiter_errors[0], _SimulatedAbort)
        self.assertEqual(str(waiter_errors[0]), "waiter aborted")
        self.assertIs(results["leader"], DatabaseDialect.POSTGRESQL)
        self.assertIs(results["third"], DatabaseDialect.POSTGRESQL)
        self.assertEqual(call_count, 1)

    def test_timeout_bounds_waiter_shrinks_remaining_budget_and_handles_special_values(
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
                    cold_database.get_database_dialect(timeout=bool_timeout)

        for target in (cold_database, warm_handle):
            with self.assertRaisesRegex(ValueError, r"timeout must not be NaN\."):
                target.get_database_dialect(timeout=math.nan)

        for warm_target in (warm_handle, warm_cached_database):
            self.assertIs(
                warm_target.get_database_dialect(timeout=0),
                DatabaseDialect.POSTGRESQL,
            )

        for expired_timeout in (0, -1.0, -math.inf, -(10**400)):
            with self.subTest(timeout=expired_timeout):
                with mock.patch.object(cold_database, "snapshot") as mock_snapshot:
                    with self.assertRaisesRegex(
                        DeadlineExceeded,
                        r"Timed out waiting to resolve database dialect\.",
                    ):
                        cold_database.get_database_dialect(timeout=expired_timeout)
                mock_snapshot.assert_not_called()

        # Timeouts >= threading.TIMEOUT_MAX pass timeout=None to real event_wait.
        original_event_wait = _DialectCrossSync._Sync_Impl.event_wait
        for index, huge_timeout in enumerate(
            (threading.TIMEOUT_MAX, threading.TIMEOUT_MAX * 2)
        ):
            with self.subTest(huge_timeout=huge_timeout):
                huge_database = _make_database(
                    client=client, database_id=f"huge-timeout-{index}"
                )
                huge_event = threading.Event()
                waiter_attached = threading.Event()
                observed_timeouts = []
                huge_results = []
                huge_errors = []

                def spy_event_wait(event, timeout=None):
                    if event is huge_event:
                        observed_timeouts.append(timeout)
                        waiter_attached.set()
                    return original_event_wait(event, timeout=timeout)

                with client._database_dialect_cache._guard:
                    client._database_dialect_cache._in_flight[huge_database.name] = (
                        huge_event
                    )

                def run_huge():
                    try:
                        huge_results.append(
                            huge_database.get_database_dialect(timeout=huge_timeout)
                        )
                    except BaseException as error:
                        huge_errors.append(error)

                with mock.patch(_EVENT_WAIT_PATH, side_effect=spy_event_wait):
                    huge_worker = threading.Thread(target=run_huge, daemon=True)
                    huge_worker.start()
                    try:
                        self.assertTrue(
                            waiter_attached.wait(timeout=_WAIT_TIMEOUT_SECONDS),
                            "Huge-timeout waiter did not attach in time (DEADLOCK)!",
                        )
                        with client._database_dialect_cache._guard:
                            client._database_dialect_cache._dialects[
                                huge_database.name
                            ] = DatabaseDialect.POSTGRESQL
                        huge_event.set()
                        self._join_workers(huge_worker)
                    finally:
                        huge_event.set()
                self.assertEqual(observed_timeouts, [None])
                self.assertEqual(huge_errors, [])
                self.assertEqual(huge_results, [DatabaseDialect.POSTGRESQL])

        inf_database = _make_database(client=client, database_id="inf-database")
        inf_stream, _ = _make_dialect_stream(["GOOGLE_STANDARD_SQL"])
        inf_context, inf_snapshot = _make_snapshot_context([inf_stream])
        with mock.patch.object(inf_database, "snapshot", return_value=inf_context):
            inf_database.get_database_dialect(timeout=math.inf)
        inf_snapshot.execute_sql.assert_called_once_with(
            sql=_DATABASE_DIALECT_QUERY,
            retry=gapic_v1.method.DEFAULT,
            timeout=math.inf,
        )

        waiter = _make_database(client=client, database_id="stalled-database")
        with client._database_dialect_cache._guard:
            client._database_dialect_cache._in_flight[waiter.name] = threading.Event()
        clock = [100.0]

        def expire_wait(event, timeout=None):
            self.assertEqual(timeout, 1.0)
            clock[0] = 101.0

        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch(_EVENT_WAIT_PATH, side_effect=expire_wait),
        ):
            with self.assertRaisesRegex(
                DeadlineExceeded, r"Timed out waiting to resolve database dialect\."
            ):
                waiter.get_database_dialect(timeout=1.0)

        clock[0] = 200.0

        def populate_at_expiry(event, timeout=None):
            client._database_dialect_cache._dialects[waiter.name] = (
                DatabaseDialect.POSTGRESQL
            )
            clock[0] = 205.0

        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch(_EVENT_WAIT_PATH, side_effect=populate_at_expiry),
        ):
            self.assertIs(
                waiter.get_database_dialect(timeout=1.0),
                DatabaseDialect.POSTGRESQL,
            )

        takeover = _make_database(client=client, database_id="takeover-database")
        with client._database_dialect_cache._guard:
            client._database_dialect_cache._in_flight[takeover.name] = threading.Event()
        clock[0] = 300.0

        def leader_fails_after_delay(event, timeout=None):
            self.assertEqual(timeout, 1.0)
            with client._database_dialect_cache._guard:
                client._database_dialect_cache._in_flight.pop(takeover.name)
            clock[0] = 300.5

        takeover_stream, _ = _make_dialect_stream(["POSTGRESQL"])
        takeover_context, takeover_snapshot = _make_snapshot_context([takeover_stream])

        def enter_takeover_snapshot():
            clock[0] = 300.75
            return takeover_snapshot

        takeover_context.__enter__.side_effect = enter_takeover_snapshot
        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch(_EVENT_WAIT_PATH, side_effect=leader_fails_after_delay),
            mock.patch.object(takeover, "snapshot", return_value=takeover_context),
        ):
            self.assertIs(
                takeover.get_database_dialect(timeout=1.0),
                DatabaseDialect.POSTGRESQL,
            )
        takeover_snapshot.execute_sql.assert_called_once_with(
            sql=_DATABASE_DIALECT_QUERY,
            retry=gapic_v1.method.DEFAULT,
            timeout=0.25,
        )

        slow_checkout = _make_database(client=client, database_id="slow-checkout")
        slow_snapshot = mock.Mock()
        slow_context = mock.MagicMock()

        def enter_after_expiry():
            clock[0] = 401.0
            return slow_snapshot

        slow_context.__enter__.side_effect = enter_after_expiry
        slow_context.__exit__.return_value = False
        clock[0] = 400.0
        with (
            mock.patch(_MONOTONIC_PATH, side_effect=lambda: clock[0]),
            mock.patch.object(slow_checkout, "snapshot", return_value=slow_context),
        ):
            with self.assertRaisesRegex(
                DeadlineExceeded, r"Timed out waiting to resolve database dialect\."
            ):
                slow_checkout.get_database_dialect(timeout=1.0)
        slow_snapshot.execute_sql.assert_not_called()

    def test_forwards_retry_and_timeout_sentinels(self):
        custom_retry = Retry(initial=0.1, maximum=1.0)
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
                        database.get_database_dialect(
                            retry=retry_value, timeout=timeout_value
                        ),
                        DatabaseDialect.GOOGLE_STANDARD_SQL,
                    )
                snapshot.execute_sql.assert_called_once_with(
                    sql=_DATABASE_DIALECT_QUERY,
                    retry=retry_value,
                    timeout=timeout_value,
                )
