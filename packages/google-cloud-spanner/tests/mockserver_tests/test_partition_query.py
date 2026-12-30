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

import asyncio
import threading
import unittest
from typing import Any

import mock
from google.api_core.exceptions import Cancelled, DeadlineExceeded

from google.cloud.spanner_v1 import ExecuteSqlRequest, TypeCode
from google.cloud.spanner_v1._async.merged_result_set import QUEUE_SIZE_PER_WORKER
from google.cloud.spanner_v1._async.pool import BurstyPool
from google.cloud.spanner_v1.types import spanner as spanner_types
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    _make_partial_result_sets,
    add_execute_streaming_sql_error,
    add_execute_streaming_sql_results,
    add_single_result,
    current_service,
    deadline_exceeded_status,
)


class _PartitionedQueryContractMixin:
    """Shared end-to-end contract tests for sync and async run_partitioned_query."""

    async def test_run_partitioned_query_multiple_partitions(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[
                spanner_types.Partition(partition_token=b"mock-token-1"),
                spanner_types.Partition(partition_token=b"mock-token-2"),
            ]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",), ("Bob",)])

        batch_snapshot = await self._create_batch_snapshot()
        try:
            results = await self._run_partitioned_query(batch_snapshot, sql)
            rows = await self._collect_rows(results)

            self.assertEqual(
                sorted(rows),
                [["Alice"], ["Alice"], ["Bob"], ["Bob"]],
            )
            self.assertIsNotNone(results.metadata)
            self.assertEqual(results.metadata.row_type.fields[0].name, "name")

            execute_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, ExecuteSqlRequest)
            ]
            self.assertEqual(
                sorted(request.partition_token for request in execute_requests),
                [b"mock-token-1", b"mock-token-2"],
            )
        finally:
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_lazy_decode(self):
        sql = "SELECT first_name, last_name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        partials = _make_partial_result_sets(
            [("first_name", TypeCode.STRING), ("last_name", TypeCode.STRING)],
            [{"values": ["Alice", "Smith"], "last": True}],
        )
        add_execute_streaming_sql_results(sql, partials)

        batch_snapshot = await self._create_batch_snapshot()
        try:
            results = await self._run_partitioned_query(
                batch_snapshot, sql, lazy_decode=True
            )
            rows = await self._collect_rows(results)
            self.assertEqual(len(rows), 1)
            self.assertEqual(results.decode_row(rows[0]), ["Alice", "Smith"])
            self.assertEqual(results.decode_column(rows[0], 0), "Alice")
            self.assertEqual(results.decode_column(rows[0], 1), "Smith")
        finally:
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_partition_error_is_sticky(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",)])
        add_execute_streaming_sql_error(sql, 0, deadline_exceeded_status())

        batch_snapshot = await self._create_batch_snapshot()
        try:
            results = await self._run_partitioned_query(batch_snapshot, sql)
            with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded"):
                await self._collect_rows(results)
            with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded"):
                await self._next_row(results)
        finally:
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_mid_stream_error_after_partial_rows(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        partials = _make_partial_result_sets(
            [("name", TypeCode.STRING)],
            [
                {"values": ["Alice"], "resume_token": b"tok-1"},
                {"values": ["Bob"], "last": True},
            ],
        )
        add_execute_streaming_sql_results(sql, partials)
        add_execute_streaming_sql_error(sql, 1, deadline_exceeded_status())

        batch_snapshot = await self._create_batch_snapshot()
        try:
            results = await self._run_partitioned_query(batch_snapshot, sql)
            first_row = await self._next_row(results)
            self.assertEqual(first_row, ["Alice"])
            self.assertIsNotNone(results.metadata)
            self.assertEqual(results.metadata.row_type.fields[0].name, "name")

            with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded"):
                await self._next_row(results)
            with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded"):
                await self._next_row(results)
        finally:
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_zero_row_partition_returns_metadata(self):
        sql = "SELECT name FROM users WHERE active = false"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        partials = _make_partial_result_sets(
            [("name", TypeCode.STRING)],
            [{"values": [], "last": True}],
        )
        add_execute_streaming_sql_results(sql, partials)

        batch_snapshot = await self._create_batch_snapshot()
        try:
            results = await self._run_partitioned_query(batch_snapshot, sql)
            rows = await self._collect_rows(results)
            self.assertEqual(rows, [])
            self.assertIsNotNone(results.metadata)
            self.assertEqual(results.metadata.row_type.fields[0].name, "name")
        finally:
            await self._close_batch_snapshot(batch_snapshot)


class TestPartitionQuerySync(
    _PartitionedQueryContractMixin,
    MockServerTestBase,
    unittest.IsolatedAsyncioTestCase,
):
    async def asyncSetUp(self):
        current_service.set(MockServerTestBase.spanner_service)

    async def _create_batch_snapshot(self):
        database = self.create_database()
        return database.batch_snapshot()

    async def _run_partitioned_query(self, batch_snapshot, sql, **kwargs):
        return batch_snapshot.run_partitioned_query(sql, **kwargs)

    async def _collect_rows(self, results):
        return list(results)

    async def _next_row(self, results):
        try:
            return next(results)
        except StopIteration as error:
            raise StopAsyncIteration from error

    async def _close_batch_snapshot(self, batch_snapshot):
        batch_snapshot.close()


class TestPartitionQueryAsync(_PartitionedQueryContractMixin, AsyncMockServerTestBase):
    async def _create_batch_snapshot(self):
        database = await self.create_database()
        return database.batch_snapshot()

    async def _run_partitioned_query(self, batch_snapshot, sql, **kwargs):
        return await batch_snapshot.run_partitioned_query(sql, **kwargs)

    async def _collect_rows(self, results):
        async def _collect():
            return [row async for row in results]

        return await asyncio.wait_for(_collect(), timeout=5.0)

    async def _next_row(self, results):
        return await asyncio.wait_for(results.__anext__(), timeout=5.0)

    async def _close_batch_snapshot(self, batch_snapshot):
        await batch_snapshot.close()

    def _patch_blocking_execute_streaming_sql(
        self,
        *,
        chunks_before_block: int = 0,
        expected_streams: int = 1,
        fail_partition_token: bytes | None = None,
        fail_status: Any = None,
    ) -> Any:
        """Patch _execute_streaming to pause ExecuteStreamingSql until released."""
        loop = asyncio.get_running_loop()
        lock = threading.Lock()
        state = {
            "started_count": 0,
            "terminated_count": 0,
            "cancelled_count": 0,
            "trailing_chunks_yielded": 0,
            "timed_out": False,
        }
        all_blocked = asyncio.Event()
        all_blocked_thread = threading.Event()
        all_terminated = asyncio.Event()
        release_events = []
        original_execute_streaming = self.spanner_service._execute_streaming

        def _signal(event):
            if not loop.is_closed():
                try:
                    loop.call_soon_threadsafe(event.set)
                except RuntimeError:
                    pass

        class _BlockingStreamProbe:
            def __init__(self, patcher):
                self.patcher = patcher
                self.all_blocked = all_blocked
                self.all_terminated = all_terminated

            @property
            def cancelled_count(self):
                with lock:
                    return state["cancelled_count"]

            @property
            def trailing_chunks_yielded(self):
                with lock:
                    return state["trailing_chunks_yielded"]

            @property
            def timed_out(self):
                with lock:
                    return state["timed_out"]

            def release_all(self):
                all_blocked_thread.set()
                with lock:
                    events = list(release_events)
                for release_event in events:
                    release_event.set()

        def _blocking_execute_streaming(
            method_name, sql, request, context, allow_missing_result=False
        ):
            stream = original_execute_streaming(
                method_name,
                sql,
                request,
                context,
                allow_missing_result=allow_missing_result,
            )
            if method_name != "ExecuteStreamingSql":
                yield from stream
                return

            if (
                fail_partition_token is not None
                and request.partition_token == fail_partition_token
            ):
                if not all_blocked_thread.wait(timeout=5.0):
                    with lock:
                        state["timed_out"] = True
                context.abort_with_status(fail_status)
                return

            rpc_release = threading.Event()
            with lock:
                release_events.append(rpc_release)
            context.add_callback(rpc_release.set)
            try:
                for _ in range(chunks_before_block):
                    yield next(stream)
                with lock:
                    state["started_count"] += 1
                    if state["started_count"] == expected_streams:
                        all_blocked_thread.set()
                        _signal(all_blocked)
                if not rpc_release.wait(timeout=5.0):
                    with lock:
                        state["timed_out"] = True
                if not context.is_active():
                    return
                for chunk in stream:
                    with lock:
                        state["trailing_chunks_yielded"] += 1
                    yield chunk
            finally:
                rpc_release.set()
                with lock:
                    if not context.is_active():
                        state["cancelled_count"] += 1
                    state["terminated_count"] += 1
                    if state["terminated_count"] == expected_streams:
                        _signal(all_terminated)

        patcher = mock.patch.object(
            self.spanner_service,
            "_execute_streaming",
            side_effect=_blocking_execute_streaming,
        )
        return _BlockingStreamProbe(patcher)

    async def test_run_partitioned_query_post_eof_raises_stop(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[
                spanner_types.Partition(partition_token=b"mock-token-1"),
                spanner_types.Partition(partition_token=b"mock-token-2"),
            ]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",), ("Bob",)])

        batch_snapshot = await self._create_batch_snapshot()
        try:
            results = await self._run_partitioned_query(batch_snapshot, sql)
            rows = await self._collect_rows(results)
            self.assertEqual(sorted(rows), [["Alice"], ["Alice"], ["Bob"], ["Bob"]])
            self.assertEqual(results._tasks, [])
            self.assertIsNone(results._queue)

            for _ in range(2):
                with self.assertRaises(StopAsyncIteration):
                    await self._next_row(results)
            self.assertEqual(await self._collect_rows(results), [])
        finally:
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_empty_partitions(self):
        sql = "SELECT name FROM users WHERE active = false"
        partition_response = spanner_types.PartitionResponse(partitions=[])
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)

        batch_snapshot = await self._create_batch_snapshot()
        try:
            results = await self._run_partitioned_query(batch_snapshot, sql)
            self.assertIsNone(results.metadata)
            self.assertEqual(await self._collect_rows(results), [])
            for _ in range(2):
                with self.assertRaises(StopAsyncIteration):
                    await self._next_row(results)
        finally:
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_early_close_context_manager(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[
                spanner_types.Partition(partition_token=b"mock-token-1"),
                spanner_types.Partition(partition_token=b"mock-token-2"),
            ]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        partials = _make_partial_result_sets(
            [("name", TypeCode.STRING)],
            [
                {"values": ["user-0"], "resume_token": b"tok-1"},
                {"values": ["user-1"], "last": True},
            ],
        )
        add_execute_streaming_sql_results(sql, partials)

        probe = self._patch_blocking_execute_streaming_sql(
            chunks_before_block=1, expected_streams=2
        )
        batch_snapshot = await self._create_batch_snapshot()
        results = None
        try:
            with probe.patcher:
                results = await self._run_partitioned_query(batch_snapshot, sql)
                async with results:
                    first_row = await self._next_row(results)
                    self.assertEqual(first_row, ["user-0"])
                    await asyncio.wait_for(probe.all_blocked.wait(), timeout=5.0)

                await asyncio.wait_for(probe.all_terminated.wait(), timeout=5.0)
                self.assertFalse(probe.timed_out)
                self.assertEqual(probe.cancelled_count, 2)
                self.assertEqual(probe.trailing_chunks_yielded, 0)
                self.assertEqual(results._tasks, [])
                with self.assertRaises(StopAsyncIteration):
                    await self._next_row(results)
        finally:
            probe.release_all()
            if results is not None:
                await asyncio.wait_for(results.close(), timeout=5.0)
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_early_close_full_queue_cancels_server_stream(
        self,
    ):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        prefetched_chunks = QUEUE_SIZE_PER_WORKER + 4
        partials = _make_partial_result_sets(
            [("name", TypeCode.STRING)],
            [
                {"values": [f"user-{index}"], "resume_token": f"tok-{index}".encode()}
                for index in range(prefetched_chunks)
            ]
            + [{"values": ["user-last"], "last": True}],
        )
        add_execute_streaming_sql_results(sql, partials)

        probe = self._patch_blocking_execute_streaming_sql(
            chunks_before_block=prefetched_chunks, expected_streams=1
        )
        batch_snapshot = await self._create_batch_snapshot()
        results = None
        try:
            with probe.patcher:
                results = await self._run_partitioned_query(batch_snapshot, sql)
                blocked_on_put = asyncio.Event()
                put_count = 0
                wrapped = False
                original_ensure_started = results._ensure_started

                def _wrap_started():
                    nonlocal wrapped
                    queue = original_ensure_started()
                    if not wrapped:
                        wrapped = True
                        original_put = queue.put

                        async def _tracking_put(item):
                            nonlocal put_count
                            put_count += 1
                            if put_count >= QUEUE_SIZE_PER_WORKER + 2:
                                blocked_on_put.set()
                            return await original_put(item)

                        queue.put = _tracking_put
                    return queue

                results._ensure_started = _wrap_started
                async with results:
                    first_row = await self._next_row(results)
                    self.assertEqual(first_row, ["user-0"])
                    await asyncio.wait_for(blocked_on_put.wait(), timeout=5.0)
                    await asyncio.wait_for(probe.all_blocked.wait(), timeout=5.0)

                await asyncio.wait_for(probe.all_terminated.wait(), timeout=5.0)
                self.assertFalse(probe.timed_out)
                self.assertEqual(probe.cancelled_count, 1)
                self.assertEqual(probe.trailing_chunks_yielded, 0)
                self.assertEqual(results._tasks, [])
                with self.assertRaises(StopAsyncIteration):
                    await self._next_row(results)
        finally:
            probe.release_all()
            if results is not None:
                await asyncio.wait_for(results.close(), timeout=5.0)
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_channel_close_mid_query(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        partials = _make_partial_result_sets(
            [("name", TypeCode.STRING)],
            [
                {"values": ["Alice"], "resume_token": b"tok-1"},
                {"values": ["Bob"], "last": True},
            ],
        )
        add_execute_streaming_sql_results(sql, partials)

        database = await self.create_database(pool=BurstyPool())
        batch_snapshot = database.batch_snapshot()
        probe = self._patch_blocking_execute_streaming_sql(
            chunks_before_block=1, expected_streams=1
        )
        results = None
        try:
            with probe.patcher:
                results = await self._run_partitioned_query(batch_snapshot, sql)
                first_row = await self._next_row(results)
                self.assertEqual(first_row, ["Alice"])
                await asyncio.wait_for(probe.all_blocked.wait(), timeout=5.0)

                await database._spanner_api.transport.close()
                with self.assertRaisesRegex(Cancelled, "(?i)cancel"):
                    await self._next_row(results)
                with self.assertRaisesRegex(Cancelled, "(?i)cancel"):
                    await self._next_row(results)
                self.assertEqual(results._tasks, [])
                await asyncio.wait_for(probe.all_terminated.wait(), timeout=5.0)
                self.assertFalse(probe.timed_out)
        finally:
            probe.release_all()
            if results is not None:
                await asyncio.wait_for(results.close(), timeout=5.0)

    async def test_run_partitioned_query_wait_for_timeout_raises_sticky_cancelled(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",), ("Bob",)])

        batch_snapshot = await self._create_batch_snapshot()
        probe = self._patch_blocking_execute_streaming_sql(
            chunks_before_block=0, expected_streams=1
        )
        results = None
        consumer = None
        try:
            with probe.patcher:
                results = await self._run_partitioned_query(batch_snapshot, sql)
                consumer = asyncio.create_task(results.__anext__())
                await asyncio.wait_for(probe.all_blocked.wait(), timeout=5.0)
                with self.assertRaises(TimeoutError):
                    await asyncio.wait_for(consumer, timeout=0)

                await asyncio.wait_for(probe.all_terminated.wait(), timeout=5.0)
                self.assertFalse(probe.timed_out)
                self.assertEqual(probe.cancelled_count, 1)
                self.assertEqual(results._tasks, [])
                with self.assertRaisesRegex(Cancelled, "Partition query was cancelled"):
                    await self._next_row(results)
        finally:
            probe.release_all()
            if consumer is not None and not consumer.done():
                consumer.cancel()
                await asyncio.wait_for(
                    asyncio.gather(consumer, return_exceptions=True), timeout=5.0
                )
            if results is not None:
                await asyncio.wait_for(results.close(), timeout=5.0)
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_concurrent_close_wakes_consumer(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[spanner_types.Partition(partition_token=b"mock-token-1")]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        add_single_result(sql, "name", TypeCode.STRING, [("Alice",)])

        batch_snapshot = await self._create_batch_snapshot()
        probe = self._patch_blocking_execute_streaming_sql(
            chunks_before_block=0, expected_streams=1
        )
        results = None
        consumer = None
        try:
            with probe.patcher:
                results = await self._run_partitioned_query(batch_snapshot, sql)
                consumer = asyncio.create_task(results.__anext__())
                await asyncio.wait_for(probe.all_blocked.wait(), timeout=5.0)

                await asyncio.wait_for(results.close(), timeout=5.0)
                with self.assertRaises(StopAsyncIteration):
                    await asyncio.wait_for(consumer, timeout=5.0)
                await asyncio.wait_for(probe.all_terminated.wait(), timeout=5.0)
                self.assertFalse(probe.timed_out)
                self.assertEqual(probe.cancelled_count, 1)
                self.assertEqual(results._tasks, [])
        finally:
            probe.release_all()
            if consumer is not None and not consumer.done():
                consumer.cancel()
                await asyncio.wait_for(
                    asyncio.gather(consumer, return_exceptions=True), timeout=5.0
                )
            if results is not None:
                await asyncio.wait_for(results.close(), timeout=5.0)
            await self._close_batch_snapshot(batch_snapshot)

    async def test_run_partitioned_query_failing_partition_cancels_sibling_stream(self):
        sql = "SELECT name FROM users WHERE active = true"
        partition_response = spanner_types.PartitionResponse(
            partitions=[
                spanner_types.Partition(partition_token=b"mock-token-1"),
                spanner_types.Partition(partition_token=b"mock-token-2"),
            ]
        )
        self.spanner_service.mock_spanner.add_partition_result(sql, partition_response)
        partials = _make_partial_result_sets(
            [("name", TypeCode.STRING)],
            [
                {"values": ["Alice"], "resume_token": b"tok-1"},
                {"values": ["Bob"], "last": True},
            ],
        )
        add_execute_streaming_sql_results(sql, partials)

        probe = self._patch_blocking_execute_streaming_sql(
            chunks_before_block=1,
            expected_streams=1,
            fail_partition_token=b"mock-token-2",
            fail_status=deadline_exceeded_status(),
        )
        batch_snapshot = await self._create_batch_snapshot()
        results = None
        try:
            with probe.patcher:
                results = await self._run_partitioned_query(batch_snapshot, sql)
                with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded"):
                    await self._collect_rows(results)

                await asyncio.wait_for(probe.all_terminated.wait(), timeout=5.0)
                self.assertFalse(probe.timed_out)
                self.assertEqual(probe.cancelled_count, 1)
                self.assertEqual(probe.trailing_chunks_yielded, 0)
                self.assertEqual(results._tasks, [])
                with self.assertRaisesRegex(DeadlineExceeded, "Deadline exceeded"):
                    await self._next_row(results)
        finally:
            probe.release_all()
            if results is not None:
                await asyncio.wait_for(results.close(), timeout=5.0)
            await self._close_batch_snapshot(batch_snapshot)
