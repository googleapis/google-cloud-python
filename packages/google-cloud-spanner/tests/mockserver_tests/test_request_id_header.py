# Copyright 2025 Google LLC All rights reserved.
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

import asyncio
import random
import threading
from unittest import mock

from google.api_core.client_options import ClientOptions
from google.auth.credentials import AnonymousCredentials

from google.cloud.spanner_v1 import (
    BatchCreateSessionsRequest,
    BeginTransactionRequest,
    Client,
    CreateSessionRequest,
    ExecuteSqlRequest,
    FixedSizePool,
)
from google.cloud.spanner_v1.database import Database
from google.cloud.spanner_v1.database_sessions_manager import TransactionType
from google.cloud.spanner_v1.request_id_header import REQ_RAND_PROCESS_ID
from tests._interceptors import (
    XGoogRequestIDHeaderAsyncInterceptor,
    XGoogRequestIDHeaderInterceptor,
    attach_sync_interceptors,
)
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    aborted_status,
    add_error,
    add_select1_result,
    unavailable_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


class _RequestIDAssertionsMixin:
    """Shared synchronous assertions for x-goog-spanner-request-id headers."""

    def _get_request_id_segments(self):
        interceptor = self._x_goog_request_id_interceptor
        return interceptor.stream_request_ids, interceptor.unary_request_ids

    @staticmethod
    def _count_leading_session_requests(requests) -> int:
        session_requests_before = 0
        for request in requests:
            if isinstance(request, (BatchCreateSessionsRequest, CreateSessionRequest)):
                session_requests_before += 1
            else:
                break
        return session_requests_before

    def _assert_single_execute_sql_request_ids(self, database, requests):
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest],
            TransactionType.READ_ONLY,
            allow_multiple_batch_create=True,
        )
        nth_client = database._nth_client_id
        channel_id = database._channel_id
        got_stream_segments, got_unary_segments = self._get_request_id_segments()
        filtered_unary_segments = [
            segment
            for segment in got_unary_segments
            if not segment[0].endswith("/CreateSession")
        ]
        want_unary_segments = [
            (
                "/google.spanner.v1.Spanner/BatchCreateSessions",
                (1, REQ_RAND_PROCESS_ID, nth_client, channel_id, 1, 1),
            )
        ]
        session_requests_before = self._count_leading_session_requests(requests)
        want_stream_segments = [
            (
                "/google.spanner.v1.Spanner/ExecuteStreamingSql",
                (
                    1,
                    REQ_RAND_PROCESS_ID,
                    nth_client,
                    channel_id,
                    1 + session_requests_before,
                    1,
                ),
            )
        ]
        self.assertEqual(want_unary_segments, filtered_unary_segments)
        self.assertEqual(want_stream_segments, got_stream_segments)

    def _assert_concurrent_execute_sql_request_ids(
        self, database, requests, concurrency
    ):
        # 1 warmup query + `concurrency` concurrent queries
        expected_queries = concurrency + 1
        expected_min = 1 + expected_queries
        expected_max = expected_min + 1
        self.assertTrue(
            expected_min <= len(requests) <= expected_max,
            f"Expected {expected_min} or {expected_max} requests, got {len(requests)}: {requests}",
        )
        client_id = database._nth_client_id
        channel_id = database._channel_id
        got_stream_segments, got_unary_segments = self._get_request_id_segments()
        want_unary_segment = (
            "/google.spanner.v1.Spanner/BatchCreateSessions",
            (1, REQ_RAND_PROCESS_ID, client_id, channel_id, 1, 1),
        )
        self.assertTrue(
            any(segment == want_unary_segment for segment in got_unary_segments)
        )

        session_requests_before = self._count_leading_session_requests(requests)
        want_stream_segments = [
            (
                "/google.spanner.v1.Spanner/ExecuteStreamingSql",
                (
                    1,
                    REQ_RAND_PROCESS_ID,
                    client_id,
                    channel_id,
                    session_requests_before + index,
                    1,
                ),
            )
            for index in range(1, expected_queries + 1)
        ]
        self.assertEqual(sorted(want_stream_segments), sorted(got_stream_segments))

    def _assert_partitioned_dml_request_ids(self, database, requests):
        self.assert_requests_sequence(
            requests,
            [BeginTransactionRequest, ExecuteSqlRequest],
            TransactionType.PARTITIONED,
            allow_multiple_batch_create=True,
        )
        got_stream_segments, got_unary_segments = self._get_request_id_segments()
        nth_client = database._nth_client_id
        channel_id = database._channel_id
        filtered_unary_segments = [
            segment
            for segment in got_unary_segments
            if not segment[0].endswith("/CreateSession")
        ]
        session_requests_before = self._count_leading_session_requests(requests)
        begin_transaction_seq = 1 + session_requests_before
        execute_sql_seq = 2 + session_requests_before
        want_unary_segments = [
            (
                "/google.spanner.v1.Spanner/BatchCreateSessions",
                (1, REQ_RAND_PROCESS_ID, nth_client, channel_id, 1, 1),
            ),
            (
                "/google.spanner.v1.Spanner/BeginTransaction",
                (
                    1,
                    REQ_RAND_PROCESS_ID,
                    nth_client,
                    channel_id,
                    begin_transaction_seq,
                    1,
                ),
            ),
        ]
        want_stream_segments = [
            (
                "/google.spanner.v1.Spanner/ExecuteStreamingSql",
                (1, REQ_RAND_PROCESS_ID, nth_client, channel_id, execute_sql_seq, 1),
            )
        ]
        self.assertTrue(
            all(segment in filtered_unary_segments for segment in want_unary_segments)
        )
        self.assertEqual(want_stream_segments, got_stream_segments)

    def _assert_unary_retry_request_ids(self, database, requests):
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest],
            TransactionType.READ_ONLY,
            allow_multiple_batch_create=True,
        )
        nth_client = database._nth_client_id
        channel_id = database._channel_id
        got_stream_segments, got_unary_segments = self._get_request_id_segments()
        expected_batch_create_segments = [
            (
                "/google.spanner.v1.Spanner/BatchCreateSessions",
                (1, REQ_RAND_PROCESS_ID, nth_client, channel_id, 1, 1),
            ),
            (
                "/google.spanner.v1.Spanner/BatchCreateSessions",
                (1, REQ_RAND_PROCESS_ID, nth_client, channel_id, 1, 2),
            ),
        ]
        batch_create_segments = [
            segment
            for segment in got_unary_segments
            if segment[0].endswith("/BatchCreateSessions")
        ]
        self.assertEqual(expected_batch_create_segments, batch_create_segments)
        has_create_session = any(
            segment[0].endswith("/CreateSession") for segment in got_unary_segments
        )
        execute_sql_seq = 3 if has_create_session else 2
        want_stream_segments = [
            (
                "/google.spanner.v1.Spanner/ExecuteStreamingSql",
                (1, REQ_RAND_PROCESS_ID, nth_client, channel_id, execute_sql_seq, 1),
            )
        ]
        self.assertEqual(want_stream_segments, got_stream_segments)


class TestRequestIDHeader(_RequestIDAssertionsMixin, MockServerTestBase):
    def setUp(self):
        super().setUp()
        self._x_goog_request_id_interceptor = XGoogRequestIDHeaderInterceptor()

    @property
    def database(self):
        if self._database is None:
            self._database = self.create_database(
                interceptors=[self._x_goog_request_id_interceptor],
            )
        return self._database

    def test_snapshot_execute_sql(self):
        add_select1_result()
        with self.database.snapshot() as snapshot:
            results = snapshot.execute_sql("select 1")
            result_list = []
            for row in results:
                result_list.append(row)
                self.assertEqual(1, row[0])
            self.assertEqual(1, len(result_list))
        self._assert_single_execute_sql_request_ids(
            self.database, self.spanner_service.requests
        )

    def test_snapshot_read_concurrent(self):
        add_select1_result()
        db = self.database
        with db.snapshot() as snapshot:
            rows = snapshot.execute_sql("select 1")
            for row in rows:
                _ = row

        def select1():
            with db.snapshot() as snapshot:
                rows = snapshot.execute_sql("select 1")
                res_list = []
                for row in rows:
                    self.assertEqual(1, row[0])
                    res_list.append(row)
                self.assertEqual(1, len(res_list))

        n = 10
        threads = []
        for i in range(n):
            th = threading.Thread(target=select1, name=f"snapshot-select1-{i}")
            threads.append(th)
            th.start()
        random.shuffle(threads)
        for thread in threads:
            thread.join()
        self._assert_concurrent_execute_sql_request_ids(
            db, self.spanner_service.requests, n
        )

    def test_database_run_in_transaction_retries_on_abort(self):
        counters = dict(aborted=0)
        want_failed_attempts = 2

        def select_in_txn(txn):
            results = txn.execute_sql("select 1")
            for row in results:
                _ = row

            if counters["aborted"] < want_failed_attempts:
                counters["aborted"] += 1
                add_error(SpannerServicer.Commit.__name__, aborted_status())

        add_select1_result()

        self.database.run_in_transaction(select_in_txn)

    def test_database_execute_partitioned_dml_request_id(self):
        add_select1_result()
        _ = self.database.execute_partitioned_dml("select 1")
        self._assert_partitioned_dml_request_ids(
            self.database, self.spanner_service.requests
        )

    def test_unary_retryable_error(self):
        add_select1_result()
        add_error(SpannerServicer.BatchCreateSessions.__name__, unavailable_status())

        with self.database.snapshot() as snapshot:
            results = snapshot.execute_sql("select 1")
            result_list = []
            for row in results:
                result_list.append(row)
                self.assertEqual(1, row[0])
            self.assertEqual(1, len(result_list))

        self._assert_unary_retry_request_ids(
            self.database, self.spanner_service.requests
        )

    def test_streaming_retryable_error(self):
        add_select1_result()
        add_error(SpannerServicer.ExecuteStreamingSql.__name__, unavailable_status())

        with (
            mock.patch("google.cloud.spanner_v1._retry._sleep") as sleep_mock,
            self.database.snapshot() as snapshot,
        ):
            results = snapshot.execute_sql("select 1")
            result_list = []
            for row in results:
                result_list.append(row)
                self.assertEqual(1, row[0])
            self.assertEqual(1, len(result_list))

        sleep_mock.assert_called_once()
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest],
            TransactionType.READ_ONLY,
            allow_multiple_batch_create=True,
        )
        got_stream_segments, _ = self._get_request_id_segments()
        execute_segments = [
            segment[1]
            for segment in got_stream_segments
            if segment[0].endswith("/ExecuteStreamingSql")
        ]
        self.assertEqual(len(execute_segments), 2)
        self.assertEqual(execute_segments[0][4], execute_segments[1][4])
        self.assertEqual([segment[5] for segment in execute_segments], [1, 2])

    def _new_client_database(self, database_id):
        """Creates a database on a brand new Client against the mock server."""
        interceptor = XGoogRequestIDHeaderInterceptor()
        client = Client(
            project="p",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(
                api_endpoint="localhost:" + str(MockServerTestBase.port),
            ),
        )
        self.addCleanup(client.close)
        database = self.create_database(
            database_id,
            client=client,
            interceptors=[interceptor],
        )
        return database, interceptor

    def _run_select1(self, database, interceptor=None):
        if interceptor is None:
            interceptor = self._x_goog_request_id_interceptor
        add_select1_result()
        with database.snapshot() as snapshot:
            list(snapshot.execute_sql("select 1"))
        return [
            segment[1]
            for segment in interceptor.stream_request_ids
            + interceptor.unary_request_ids
        ]

    def test_process_id_is_shared_across_clients(self):
        first_segments = self._run_select1(self.database)
        other_database, other_interceptor = self._new_client_database("other-database")
        second_segments = self._run_select1(other_database, other_interceptor)

        self.assertTrue(first_segments and second_segments)
        process_ids = {segment[1] for segment in first_segments + second_segments}
        self.assertEqual(process_ids, {REQ_RAND_PROCESS_ID})

    def test_process_id_is_16_lowercase_hex_chars(self):
        self.assertRegex(REQ_RAND_PROCESS_ID, r"^[0-9a-f]{16}$")
        segments = self._run_select1(self.database)
        self.assertTrue(segments)
        for segment in segments:
            self.assertRegex(segment[1], r"^[0-9a-f]{16}$")

    def test_client_id_differs_and_increments_per_database_on_same_client(self):
        first_segments = self._run_select1(self.database)
        other_interceptor = XGoogRequestIDHeaderInterceptor()
        other_database = self.create_database(
            "other-database",
            interceptors=[other_interceptor],
        )
        second_segments = self._run_select1(other_database, other_interceptor)

        self.assertTrue(first_segments and second_segments)
        first_client_ids = {segment[2] for segment in first_segments}
        second_client_ids = {segment[2] for segment in second_segments}
        self.assertEqual(len(first_client_ids), 1)
        self.assertEqual(len(second_client_ids), 1)
        (first_client_id,) = first_client_ids
        (second_client_id,) = second_client_ids
        self.assertGreaterEqual(first_client_id, 1)
        self.assertEqual(second_client_id, first_client_id + 1)

    def test_client_id_differs_and_increments_across_clients(self):
        first_segments = self._run_select1(self.database)
        other_database, other_interceptor = self._new_client_database("other-database")
        second_segments = self._run_select1(other_database, other_interceptor)

        self.assertTrue(first_segments and second_segments)
        first_client_ids = {segment[2] for segment in first_segments}
        second_client_ids = {segment[2] for segment in second_segments}
        self.assertEqual(len(first_client_ids), 1)
        self.assertEqual(len(second_client_ids), 1)
        (first_client_id,) = first_client_ids
        (second_client_id,) = second_client_ids
        self.assertGreaterEqual(first_client_id, 1)
        self.assertEqual(second_client_id, first_client_id + 1)

    def test_channel_id_is_one(self):
        segments = self._run_select1(self.database)
        other_database, other_interceptor = self._new_client_database("other-database")
        segments += self._run_select1(other_database, other_interceptor)

        self.assertTrue(segments)
        self.assertEqual({segment[3] for segment in segments}, {1})


class TestRequestIDHeaderAsync(_RequestIDAssertionsMixin, AsyncMockServerTestBase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._x_goog_request_id_interceptor = XGoogRequestIDHeaderAsyncInterceptor()

    async def get_database(self):
        if self._database is None:
            self._database = await self.create_database(
                interceptors=[self._x_goog_request_id_interceptor],
            )
        return self._database

    async def test_async_snapshot_execute_sql(self):
        add_select1_result()
        database = await self.get_database()
        async with database.snapshot() as snapshot:
            results = await snapshot.execute_sql("select 1")
            result_list = []
            async for row in results:
                result_list.append(row)
                self.assertEqual(1, row[0])
            self.assertEqual(1, len(result_list))
        self._assert_single_execute_sql_request_ids(
            database, self.spanner_service.requests
        )

    async def test_async_snapshot_read_concurrent(self):
        add_select1_result()
        database = await self.get_database()
        async with database.snapshot() as snapshot:
            rows = await snapshot.execute_sql("select 1")
            async for _ in rows:
                pass

        async def select1():
            async with database.snapshot() as snapshot:
                rows = await snapshot.execute_sql("select 1")
                result_list = []
                async for row in rows:
                    self.assertEqual(1, row[0])
                    result_list.append(row)
                self.assertEqual(1, len(result_list))

        concurrency = 10
        await asyncio.wait_for(
            asyncio.gather(*(select1() for _ in range(concurrency))),
            timeout=5.0,
        )
        self._assert_concurrent_execute_sql_request_ids(
            database, self.spanner_service.requests, concurrency
        )

    async def test_async_database_run_in_transaction_retries_on_abort(self):
        counters = {"aborted": 0}
        want_failed_attempts = 2

        async def select_in_transaction(transaction):
            results = await transaction.execute_sql("select 1")
            async for _ in results:
                pass

            if counters["aborted"] < want_failed_attempts:
                counters["aborted"] += 1
                add_error(SpannerServicer.Commit.__name__, aborted_status())

        add_select1_result()
        database = await self.get_database()
        await database.run_in_transaction(select_in_transaction)
        got_stream_segments, got_unary_segments = self._get_request_id_segments()
        stream_segments = [
            segment
            for segment in got_stream_segments
            if segment[0].endswith("/ExecuteStreamingSql")
        ]
        commit_segments = [
            segment for segment in got_unary_segments if segment[0].endswith("/Commit")
        ]
        expected_attempts = want_failed_attempts + 1
        self.assertEqual(expected_attempts, len(stream_segments))
        self.assertEqual(expected_attempts, len(commit_segments))

        expected_prefix = (
            1,
            REQ_RAND_PROCESS_ID,
            database._nth_client_id,
            database._channel_id,
        )
        session_requests_before = self._count_leading_session_requests(
            self.spanner_service.requests
        )
        for attempt_index, (stream_segment, commit_segment) in enumerate(
            zip(stream_segments, commit_segments)
        ):
            execute_seq = session_requests_before + 1 + 2 * attempt_index
            self.assertEqual(
                (*expected_prefix, execute_seq, 1),
                stream_segment[1],
            )
            self.assertEqual(
                (*expected_prefix, execute_seq + 1, 1),
                commit_segment[1],
            )

    async def test_async_database_execute_partitioned_dml_request_id(self):
        add_select1_result()
        database = await self.get_database()
        _ = await database.execute_partitioned_dml("select 1")
        self._assert_partitioned_dml_request_ids(
            database, self.spanner_service.requests
        )

    async def test_async_unary_retryable_error(self):
        add_select1_result()
        add_error(SpannerServicer.BatchCreateSessions.__name__, unavailable_status())

        database = await self.get_database()
        async with database.snapshot() as snapshot:
            results = await snapshot.execute_sql("select 1")
            result_list = []
            async for row in results:
                result_list.append(row)
                self.assertEqual(1, row[0])
            self.assertEqual(1, len(result_list))

        self._assert_unary_retry_request_ids(database, self.spanner_service.requests)

    async def test_async_streaming_retryable_error(self):
        add_select1_result()
        add_error(SpannerServicer.ExecuteStreamingSql.__name__, unavailable_status())

        database = await self.get_database()
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot() as snapshot:
                results = await snapshot.execute_sql("select 1")
                result_list = []
                async for row in results:
                    result_list.append(row)
                    self.assertEqual(1, row[0])
                self.assertEqual(1, len(result_list))

        sleep_mock.assert_called_once()
        requests = self.spanner_service.requests
        self.assert_requests_sequence(
            requests,
            [ExecuteSqlRequest, ExecuteSqlRequest],
            TransactionType.READ_ONLY,
            allow_multiple_batch_create=True,
        )
        got_stream_segments, _ = self._get_request_id_segments()
        execute_segments = [
            segment[1]
            for segment in got_stream_segments
            if segment[0].endswith("/ExecuteStreamingSql")
        ]
        self.assertEqual(len(execute_segments), 2)
        self.assertEqual(execute_segments[0][4], execute_segments[1][4])
        self.assertEqual([segment[5] for segment in execute_segments], [1, 2])

    async def _new_client_database(self, database_id):
        """Creates an async database on a brand new AsyncClient against the mock server."""
        interceptor = XGoogRequestIDHeaderAsyncInterceptor()
        client = self.create_client()
        self.addCleanup(client.close)
        database = await self.create_database(
            database_id,
            client=client,
            interceptors=[interceptor],
        )
        return database, interceptor

    async def _run_select1(self, database, interceptor=None):
        if interceptor is None:
            interceptor = self._x_goog_request_id_interceptor
        add_select1_result()
        async with database.snapshot() as snapshot:
            results = await snapshot.execute_sql("select 1")
            async for _ in results:
                pass
        return [
            segment[1]
            for segment in interceptor.stream_request_ids
            + interceptor.unary_request_ids
        ]

    async def test_async_process_id_is_shared_across_clients(self):
        database = await self.get_database()
        first_segments = await self._run_select1(database)
        other_database, other_interceptor = await self._new_client_database(
            "other-database"
        )
        second_segments = await self._run_select1(other_database, other_interceptor)

        self.assertTrue(first_segments and second_segments)
        process_ids = {segment[1] for segment in first_segments + second_segments}
        self.assertEqual(process_ids, {REQ_RAND_PROCESS_ID})

    async def test_async_process_id_is_16_lowercase_hex_chars(self):
        self.assertRegex(REQ_RAND_PROCESS_ID, r"^[0-9a-f]{16}$")
        database = await self.get_database()
        segments = await self._run_select1(database)
        self.assertTrue(segments)
        for segment in segments:
            self.assertRegex(segment[1], r"^[0-9a-f]{16}$")

    async def test_async_client_id_differs_and_increments_per_database_on_same_client(
        self,
    ):
        database = await self.get_database()
        first_segments = await self._run_select1(database)
        other_interceptor = XGoogRequestIDHeaderAsyncInterceptor()
        other_database = await self.create_database(
            "other-database",
            interceptors=[other_interceptor],
        )
        second_segments = await self._run_select1(other_database, other_interceptor)

        self.assertTrue(first_segments and second_segments)
        first_client_ids = {segment[2] for segment in first_segments}
        second_client_ids = {segment[2] for segment in second_segments}
        self.assertEqual(len(first_client_ids), 1)
        self.assertEqual(len(second_client_ids), 1)
        (first_client_id,) = first_client_ids
        (second_client_id,) = second_client_ids
        self.assertGreaterEqual(first_client_id, 1)
        self.assertEqual(second_client_id, first_client_id + 1)

    async def test_async_client_id_differs_and_increments_across_clients(self):
        database = await self.get_database()
        first_segments = await self._run_select1(database)
        other_database, other_interceptor = await self._new_client_database(
            "other-database"
        )
        second_segments = await self._run_select1(other_database, other_interceptor)

        self.assertTrue(first_segments and second_segments)
        first_client_ids = {segment[2] for segment in first_segments}
        second_client_ids = {segment[2] for segment in second_segments}
        self.assertEqual(len(first_client_ids), 1)
        self.assertEqual(len(second_client_ids), 1)
        (first_client_id,) = first_client_ids
        (second_client_id,) = second_client_ids
        self.assertGreaterEqual(first_client_id, 1)
        self.assertEqual(second_client_id, first_client_id + 1)

    async def test_sync_and_async_databases_share_client_id_counter(self):
        async_database = await self.get_database()
        async_segments = await self._run_select1(async_database)

        sync_interceptor = XGoogRequestIDHeaderInterceptor()
        sync_client = Client(
            project="p",
            credentials=AnonymousCredentials(),
            client_options=ClientOptions(
                api_endpoint=f"localhost:{AsyncMockServerTestBase.port}",
            ),
        )
        self.addCleanup(sync_client.close)
        sync_database = Database(
            "sync-database",
            sync_client.instance("test-instance"),
            pool=FixedSizePool(size=10),
            logger=self.logger,
        )
        attach_sync_interceptors(sync_database, [sync_interceptor])
        sync_database._pool.bind(sync_database)
        try:

            def run_sync_select1():
                add_select1_result()
                with sync_database.snapshot() as snapshot:
                    list(snapshot.execute_sql("select 1"))

            await asyncio.to_thread(run_sync_select1)
        finally:
            try:
                sync_database.close()
            finally:
                spanner_api = getattr(sync_database, "_spanner_api", None)
                transport = (
                    getattr(spanner_api, "transport", None) if spanner_api else None
                )
                if transport is not None and hasattr(transport, "close"):
                    transport.close()

        sync_segments = [
            segment[1]
            for segment in sync_interceptor.stream_request_ids
            + sync_interceptor.unary_request_ids
        ]

        self.assertTrue(async_segments and sync_segments)
        async_client_ids = {segment[2] for segment in async_segments}
        sync_client_ids = {segment[2] for segment in sync_segments}
        self.assertEqual(len(async_client_ids), 1)
        self.assertEqual(len(sync_client_ids), 1)
        (async_client_id,) = async_client_ids
        (sync_client_id,) = sync_client_ids
        self.assertGreaterEqual(async_client_id, 1)
        self.assertEqual(sync_client_id, async_client_id + 1)

    async def test_async_channel_id_is_one(self):
        database = await self.get_database()
        segments = await self._run_select1(database)
        other_database, other_interceptor = await self._new_client_database(
            "other-database"
        )
        segments += await self._run_select1(other_database, other_interceptor)

        self.assertTrue(segments)
        self.assertEqual({segment[3] for segment in segments}, {1})
