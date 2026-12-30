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
import contextlib
import unittest

import mock
from google.api_core.exceptions import Cancelled

from google.cloud.spanner_v1 import TypeCode


def _traceback_depth(error: BaseException) -> int:
    depth = 0
    traceback = error.__traceback__
    while traceback is not None:
        depth += 1
        traceback = traceback.tb_next
    return depth


class _FakeAsyncResultSet:
    """Async streamable result set double used in unit tests."""

    def __init__(self, rows, metadata=None, *, on_row=None, on_close=None, error=None):
        self._rows = list(rows)
        self.metadata = metadata
        self.closed = False
        self.stream_closed = False
        self._on_row = on_row
        self._on_close = on_close
        self._error = error

    def __aiter__(self):
        async def _generator():
            try:
                for row in self._rows:
                    if self._on_row is not None:
                        await self._on_row()
                    yield row
                if self._error is not None:
                    raise self._error
            finally:
                self.stream_closed = True
                await self._close()

        return _generator()

    async def _close(self):
        if self.closed:
            return
        try:
            if self._on_close is not None:
                await self._on_close()
        finally:
            self.closed = True


class TestAsyncMergedResultSet(unittest.IsolatedAsyncioTestCase):
    def _get_target_class(self):
        from google.cloud.spanner_v1._async.merged_result_set import MergedResultSet

        return MergedResultSet

    def _make_one(
        self, batch_snapshot=None, partition_ids=(), max_parallelism=0, **kwargs
    ):
        klass = self._get_target_class()
        if batch_snapshot is None:
            batch_snapshot = self._make_batch_snapshot()
        merged = klass(
            batch_snapshot, partition_ids, max_parallelism=max_parallelism, **kwargs
        )

        async def _close_merged():
            await asyncio.wait_for(merged.close(), timeout=5.0)

        self.addAsyncCleanup(_close_merged)
        return merged

    @staticmethod
    def _make_value(value):
        from google.cloud.spanner_v1._helpers import _make_value_pb

        return _make_value_pb(value)

    @staticmethod
    def _make_scalar_field(name, type_code):
        from google.cloud.spanner_v1 import StructType, Type

        return StructType.Field(name=name, type_=Type(code=type_code))

    @staticmethod
    def _make_result_set_metadata(fields=()):
        from google.cloud.spanner_v1 import ResultSetMetadata, StructType

        metadata = ResultSetMetadata(row_type=StructType(fields=[]))
        for field in fields:
            metadata.row_type.fields.append(field)
        return metadata

    @staticmethod
    def _make_batch_snapshot(side_effect=None, return_value=None):
        batch_snapshot = mock.Mock()
        batch_snapshot.observability_options = {}
        batch_snapshot.process_query_batch = mock.AsyncMock(
            side_effect=side_effect, return_value=return_value
        )
        return batch_snapshot

    @staticmethod
    async def _collect_async(merged):
        return [row async for row in merged]

    def _make_multi_partition_merged(self):
        from google.cloud.spanner_v1._async.merged_result_set import (
            QUEUE_SIZE_PER_WORKER,
        )

        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("idx", TypeCode.INT64)]
        )
        created_result_sets = []
        many_rows = [[index] for index in range(QUEUE_SIZE_PER_WORKER + 10)]

        async def _process_partition(partition_id, lazy_decode=False):
            result_set = _FakeAsyncResultSet(many_rows, metadata)
            created_result_sets.append(result_set)
            return result_set

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=2
        )
        return merged, created_result_sets

    def _make_full_queue_merged(self):
        from google.cloud.spanner_v1._async.merged_result_set import (
            QUEUE_SIZE_PER_WORKER,
        )

        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("idx", TypeCode.INT64)]
        )
        total_rows = QUEUE_SIZE_PER_WORKER + 5
        state = {"produced_count": 0}
        queue_full_reached = asyncio.Event()

        async def _on_row():
            state["produced_count"] += 1
            if state["produced_count"] == QUEUE_SIZE_PER_WORKER + 2:
                queue_full_reached.set()

        result_set = _FakeAsyncResultSet(
            [[index] for index in range(total_rows)], metadata, on_row=_on_row
        )
        batch_snapshot = self._make_batch_snapshot(return_value=result_set)
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)
        return merged, result_set, queue_full_reached, state, total_rows

    def _make_slow_close_merged(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        row_blocked = asyncio.Event()
        close_started = asyncio.Event()
        allow_close_finish = asyncio.Event()
        never_set = asyncio.Event()
        state = {"close_interrupted": False}

        async def _block_row():
            row_blocked.set()
            await never_set.wait()

        async def _slow_close():
            close_started.set()
            try:
                await allow_close_finish.wait()
            except asyncio.CancelledError:
                state["close_interrupted"] = True
                raise

        result_set = _FakeAsyncResultSet(
            [["Alice"]], metadata, on_row=_block_row, on_close=_slow_close
        )
        batch_snapshot = self._make_batch_snapshot(return_value=result_set)
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        async def _release_close():
            allow_close_finish.set()

        self.addAsyncCleanup(_release_close)
        return (
            merged,
            result_set,
            row_blocked,
            close_started,
            allow_close_finish,
            state,
        )

    def test_stats_property(self):
        merged = self._make_one()
        self.assertIsNone(merged.stats)

    def test_decode_row_no_result_set(self):
        merged = self._make_one()
        with self.assertRaisesRegex(ValueError, "iterator not started"):
            merged.decode_row([])

    def test_decode_column_no_result_set(self):
        merged = self._make_one()
        with self.assertRaisesRegex(ValueError, "iterator not started"):
            merged.decode_column([], 0)

    def test_constructed_outside_running_loop(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        fake_result_set = _FakeAsyncResultSet([["Alice"]], metadata)
        batch_snapshot = self._make_batch_snapshot(return_value=fake_result_set)
        klass = self._get_target_class()

        merged = klass(batch_snapshot, ["partition-1"], max_parallelism=1)
        rows = asyncio.run(asyncio.wait_for(self._collect_async(merged), timeout=5.0))

        self.assertEqual(rows, [["Alice"]])
        self.assertTrue(fake_result_set.stream_closed)
        self.assertTrue(fake_result_set.closed)

    async def test_multi_partition_concurrent_iteration_and_post_eof(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        partition_rows = {
            "partition-1": [["Alice"], ["Bob"]],
            "partition-2": [["Charlie"]],
            "partition-3": [["Dana"]],
        }
        created_result_sets = {}

        async def _process_partition(partition_id, lazy_decode=False):
            result_set = _FakeAsyncResultSet(partition_rows[partition_id], metadata)
            created_result_sets[partition_id] = result_set
            return result_set

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot,
            ["partition-1", "partition-2", "partition-3"],
            max_parallelism=2,
        )

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(merged.metadata, metadata)

        rows = await asyncio.wait_for(self._collect_async(merged), timeout=5.0)
        self.assertEqual(
            sorted([first_row, *rows]), [["Alice"], ["Bob"], ["Charlie"], ["Dana"]]
        )
        self.assertEqual(
            set(created_result_sets), {"partition-1", "partition-2", "partition-3"}
        )
        self.assertTrue(
            all(
                result_set.closed and result_set.stream_closed
                for result_set in created_result_sets.values()
            )
        )
        self.assertTrue(merged._closed)
        self.assertEqual(merged._tasks, [])
        self.assertIsNone(merged._queue)

        for _ in range(2):
            with self.assertRaises(StopAsyncIteration):
                await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(
            await asyncio.wait_for(self._collect_async(merged), timeout=5.0), []
        )

    async def test_single_empty_row_partition_with_default_parallelism(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        result_set = _FakeAsyncResultSet([], metadata)
        batch_snapshot = self._make_batch_snapshot(return_value=result_set)

        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=0)
        rows = await asyncio.wait_for(self._collect_async(merged), timeout=5.0)

        self.assertEqual(rows, [])
        self.assertEqual(merged.metadata, metadata)
        self.assertTrue(result_set.stream_closed)
        self.assertTrue(result_set.closed)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)

    async def test_empty_partition_ids(self):
        for max_parallelism in (0, 4):
            with self.subTest(max_parallelism=max_parallelism):
                batch_snapshot = self._make_batch_snapshot()
                merged = self._make_one(
                    batch_snapshot, [], max_parallelism=max_parallelism
                )

                self.assertIsNone(merged.metadata)
                self.assertEqual(
                    await asyncio.wait_for(self._collect_async(merged), timeout=5.0),
                    [],
                )
                batch_snapshot.process_query_batch.assert_not_called()
                for _ in range(2):
                    with self.assertRaises(StopAsyncIteration):
                        await merged.__anext__()
                await merged.close()
                await merged.close()

    def test_negative_max_parallelism_raises_value_error(self):
        batch_snapshot = self._make_batch_snapshot()
        with self.assertRaisesRegex(ValueError, "max_parallelism must be non-negative"):
            self._make_one(batch_snapshot, ["partition-1"], max_parallelism=-1)
        batch_snapshot.process_query_batch.assert_not_called()

    def test_invalid_max_parallelism_type_raises_type_error(self):
        for invalid_value in (True, False, 1.5, "2"):
            with self.subTest(max_parallelism=invalid_value):
                batch_snapshot = self._make_batch_snapshot()
                with self.assertRaisesRegex(
                    TypeError, "max_parallelism must be an integer"
                ):
                    self._make_one(
                        batch_snapshot, ["partition-1"], max_parallelism=invalid_value
                    )
                batch_snapshot.process_query_batch.assert_not_called()

    async def test_parallelism_caps_concurrency(self):
        from google.cloud.spanner_v1._async.merged_result_set import (
            MAX_PARALLELISM,
            QUEUE_SIZE_PER_WORKER,
        )

        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("id", TypeCode.INT64)]
        )
        cases = (
            ("explicit_limit", 4, 2, 2),
            ("limit_exceeds_partitions", 2, 5, 2),
            ("default_limit", MAX_PARALLELISM + 4, 0, MAX_PARALLELISM),
        )
        for label, partition_count, max_parallelism, expected_parallelism in cases:
            with self.subTest(case=label):
                active_workers = 0
                max_active_workers = 0
                reached_limit = asyncio.Event()
                release_workers = asyncio.Event()

                async def _process_partition(
                    partition_id,
                    lazy_decode=False,
                    *,
                    expected_limit=expected_parallelism,
                    limit_event=reached_limit,
                    release_event=release_workers,
                ):
                    nonlocal active_workers, max_active_workers
                    active_workers += 1
                    max_active_workers = max(max_active_workers, active_workers)
                    try:
                        if active_workers == expected_limit:
                            limit_event.set()
                        await asyncio.wait_for(release_event.wait(), timeout=5.0)
                        return _FakeAsyncResultSet([[partition_id]], metadata)
                    finally:
                        active_workers -= 1

                batch_snapshot = self._make_batch_snapshot(
                    side_effect=_process_partition
                )
                partition_ids = [
                    f"partition-{index}" for index in range(partition_count)
                ]
                merged = self._make_one(
                    batch_snapshot, partition_ids, max_parallelism=max_parallelism
                )

                collect_task = asyncio.create_task(self._collect_async(merged))
                await asyncio.wait_for(reached_limit.wait(), timeout=5.0)
                self.assertEqual(len(merged._tasks), expected_parallelism)
                self.assertEqual(
                    merged._queue.maxsize,
                    QUEUE_SIZE_PER_WORKER * expected_parallelism,
                )
                release_workers.set()
                rows = await asyncio.wait_for(collect_task, timeout=5.0)

                self.assertEqual(max_active_workers, expected_parallelism)
                self.assertEqual(
                    sorted(rows),
                    sorted([[partition_id] for partition_id in partition_ids]),
                )

    async def test_generator_partition_ids_accepted(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("id", TypeCode.INT64)]
        )

        async def _process_partition(partition_id, lazy_decode=False):
            return _FakeAsyncResultSet([[partition_id]], metadata)

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        partition_generator = (f"partition-{index}" for index in range(2))
        merged = self._make_one(batch_snapshot, partition_generator, max_parallelism=2)

        rows = await asyncio.wait_for(self._collect_async(merged), timeout=5.0)
        self.assertEqual(sorted(rows), [["partition-0"], ["partition-1"]])

    async def test_queue_backpressure_bounds_prefetched_rows(self):
        from google.cloud.spanner_v1._async.merged_result_set import (
            QUEUE_SIZE_PER_WORKER,
        )

        merged, result_set, queue_full_reached, state, total_rows = (
            self._make_full_queue_merged()
        )

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(first_row, [0])

        await asyncio.wait_for(queue_full_reached.wait(), timeout=5.0)
        self.assertEqual(merged._queue.maxsize, QUEUE_SIZE_PER_WORKER)
        self.assertEqual(merged._queue.qsize(), QUEUE_SIZE_PER_WORKER)
        self.assertEqual(state["produced_count"], QUEUE_SIZE_PER_WORKER + 2)
        self.assertFalse(result_set.closed)

        remaining_rows = await asyncio.wait_for(
            self._collect_async(merged), timeout=5.0
        )
        self.assertEqual(
            [first_row, *remaining_rows], [[index] for index in range(total_rows)]
        )
        self.assertTrue(result_set.stream_closed)
        self.assertTrue(result_set.closed)

    async def test_close_while_queue_is_full_does_not_raise(self):
        merged, result_set, queue_full_reached, _, _ = self._make_full_queue_merged()

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(first_row, [0])

        await asyncio.wait_for(queue_full_reached.wait(), timeout=5.0)
        self.assertTrue(merged._queue.full())

        await asyncio.wait_for(merged.close(), timeout=5.0)
        self.assertEqual(merged._tasks, [])
        self.assertIsNone(merged._queue)
        self.assertTrue(result_set.stream_closed)
        self.assertTrue(result_set.closed)
        with self.assertRaises(StopAsyncIteration):
            await merged.__anext__()

    async def test_overlapping_close_does_not_interrupt_cleanup(self):
        (
            merged,
            result_set,
            row_blocked,
            close_started,
            allow_close_finish,
            state,
        ) = self._make_slow_close_merged()

        consumer = asyncio.create_task(merged.__anext__())
        await asyncio.wait_for(row_blocked.wait(), timeout=5.0)

        close_task_1 = asyncio.create_task(merged.close())
        await asyncio.wait_for(close_started.wait(), timeout=5.0)

        loop = asyncio.get_running_loop()
        close_2_stepped = asyncio.Event()
        close_task_2 = asyncio.create_task(merged.close())
        late_reader = asyncio.create_task(merged.__anext__())
        loop.call_soon(close_2_stepped.set)
        await asyncio.wait_for(close_2_stepped.wait(), timeout=5.0)
        self.assertFalse(close_task_2.done())
        self.assertFalse(consumer.done())
        self.assertFalse(late_reader.done())

        allow_close_finish.set()
        await asyncio.wait_for(asyncio.gather(close_task_1, close_task_2), timeout=5.0)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(consumer, timeout=5.0)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(late_reader, timeout=5.0)

        self.assertFalse(state["close_interrupted"])
        self.assertTrue(result_set.closed)
        self.assertEqual(merged._tasks, [])

    async def test_cancelled_close_does_not_interrupt_cleanup(self):
        (
            merged,
            result_set,
            row_blocked,
            close_started,
            allow_close_finish,
            state,
        ) = self._make_slow_close_merged()

        consumer = asyncio.create_task(merged.__anext__())
        await asyncio.wait_for(row_blocked.wait(), timeout=5.0)

        close_task = asyncio.create_task(merged.close())
        await asyncio.wait_for(close_started.wait(), timeout=5.0)
        close_task.cancel()

        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(close_task, timeout=5.0)

        allow_close_finish.set()
        await asyncio.wait_for(merged.close(), timeout=5.0)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(consumer, timeout=5.0)

        self.assertFalse(state["close_interrupted"])
        self.assertTrue(result_set.closed)
        self.assertEqual(merged._tasks, [])

    async def test_lazy_decode_forwarded_and_decodes_rows(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        raw_row = [self._make_value("Alice")]
        result_set = _FakeAsyncResultSet([raw_row], metadata)
        result_set.decode_row = mock.Mock(return_value=["Alice"])
        result_set.decode_column = mock.Mock(return_value="Alice")
        batch_snapshot = self._make_batch_snapshot(return_value=result_set)

        merged = self._make_one(
            batch_snapshot, ["partition-1"], max_parallelism=1, lazy_decode=True
        )
        rows = await asyncio.wait_for(self._collect_async(merged), timeout=5.0)

        self.assertEqual(rows, [raw_row])
        batch_snapshot.process_query_batch.assert_called_once_with(
            "partition-1", lazy_decode=True
        )
        self.assertEqual(merged.decode_row(raw_row), ["Alice"])
        result_set.decode_row.assert_called_once_with(raw_row)
        self.assertEqual(merged.decode_column(raw_row, 0), "Alice")
        result_set.decode_column.assert_called_once_with(raw_row, 0)

    async def test_early_exit_context_manager_cancels_workers_and_closes_streams(self):
        for label, enter_context in (
            ("async_with", lambda result_set: result_set),
            ("aclosing", contextlib.aclosing),
        ):
            with self.subTest(context_manager=label):
                merged, created_result_sets = self._make_multi_partition_merged()

                async with enter_context(merged) as result_stream:
                    first_row = await asyncio.wait_for(
                        result_stream.__anext__(), timeout=5.0
                    )
                    self.assertEqual(first_row, [0])

                self.assertEqual(merged._tasks, [])
                self.assertIsNone(merged._queue)
                self.assertTrue(
                    all(
                        result_set.closed and result_set.stream_closed
                        for result_set in created_result_sets
                    )
                )
                with self.assertRaises(StopAsyncIteration):
                    await merged.__anext__()

    async def test_context_manager_exception_closes_workers_and_propagates(self):
        merged, created_result_sets = self._make_multi_partition_merged()

        with self.assertRaisesRegex(ValueError, "caller boom"):
            async with merged as result_stream:
                first_row = await asyncio.wait_for(
                    result_stream.__anext__(), timeout=5.0
                )
                self.assertEqual(first_row, [0])
                raise ValueError("caller boom")

        self.assertEqual(merged._tasks, [])
        self.assertIsNone(merged._queue)
        self.assertTrue(
            all(
                result_set.closed and result_set.stream_closed
                for result_set in created_result_sets
            )
        )

    async def test_close_before_iteration_skips_workers(self):
        batch_snapshot = self._make_batch_snapshot()
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        await merged.close()
        await merged.close()
        batch_snapshot.process_query_batch.assert_not_called()
        with self.assertRaises(StopAsyncIteration):
            await merged.__anext__()

    async def test_partition_exception_is_sticky_and_cancels_sibling_workers(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("idx", TypeCode.INT64)]
        )
        expected_error = RuntimeError("partition failed")
        sibling_active = asyncio.Event()
        never_set = asyncio.Event()
        sibling_cancelled = False

        async def _block_sibling():
            nonlocal sibling_cancelled
            sibling_active.set()
            try:
                await never_set.wait()
            except asyncio.CancelledError:
                sibling_cancelled = True
                raise

        sibling_result_set = _FakeAsyncResultSet([[0]], metadata, on_row=_block_sibling)

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-slow":
                return sibling_result_set
            await asyncio.wait_for(sibling_active.wait(), timeout=5.0)
            raise expected_error

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot,
            ["partition-slow", "partition-fail"],
            max_parallelism=2,
        )

        depths = []
        raised_error = None
        try:
            await asyncio.wait_for(self._collect_async(merged), timeout=5.0)
        except RuntimeError as error:
            raised_error = error
            depths.append(_traceback_depth(error))
        self.assertIs(raised_error, expected_error)
        self.assertIn("partition failed", str(raised_error))

        self.assertTrue(sibling_cancelled)
        self.assertTrue(sibling_result_set.stream_closed)
        self.assertTrue(sibling_result_set.closed)
        self.assertEqual(merged._tasks, [])

        for _ in range(3):
            raised_error = None
            try:
                await asyncio.wait_for(merged.__anext__(), timeout=5.0)
            except RuntimeError as error:
                raised_error = error
                depths.append(_traceback_depth(error))
            self.assertIs(raised_error, expected_error)
            self.assertIn("partition failed", str(raised_error))

        self.assertTrue(all(depth > 0 for depth in depths))
        self.assertEqual(len(set(depths[1:])), 1)
        self.assertLessEqual(depths[-1], depths[0])

    async def test_mid_stream_error_after_partial_rows(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        expected_error = RuntimeError("mid-stream failed")
        result_set = _FakeAsyncResultSet([["Alice"]], metadata, error=expected_error)
        batch_snapshot = self._make_batch_snapshot(return_value=result_set)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=1
        )

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(first_row, ["Alice"])
        self.assertEqual(merged.metadata, metadata)

        with self.assertRaisesRegex(RuntimeError, "mid-stream failed") as first_context:
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertIs(first_context.exception, expected_error)
        self.assertTrue(result_set.stream_closed)
        self.assertTrue(result_set.closed)
        self.assertEqual(batch_snapshot.process_query_batch.call_count, 1)

        with self.assertRaisesRegex(
            RuntimeError, "mid-stream failed"
        ) as second_context:
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertIs(second_context.exception, expected_error)

    async def test_single_partition_without_metadata_leaves_result_set_unset(self):
        result_set = _FakeAsyncResultSet([], None)
        batch_snapshot = self._make_batch_snapshot(return_value=result_set)
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        rows = await asyncio.wait_for(self._collect_async(merged), timeout=5.0)

        self.assertEqual(rows, [])
        self.assertIsNone(merged.metadata)
        with self.assertRaisesRegex(ValueError, "iterator not started"):
            merged.decode_row([])

    async def test_metadata_none_result_set_keeps_searching_for_metadata(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        without_metadata = _FakeAsyncResultSet([], None)
        with_metadata = _FakeAsyncResultSet([["Alice"]], metadata)

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-no-meta":
                return without_metadata
            return with_metadata

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot,
            ["partition-no-meta", "partition-with-meta"],
            max_parallelism=1,
        )
        rows = await asyncio.wait_for(self._collect_async(merged), timeout=5.0)
        self.assertEqual(rows, [["Alice"]])
        self.assertEqual(merged.metadata, metadata)

    async def test_observability_error_propagates_without_hanging(self):
        batch_snapshot = self._make_batch_snapshot()
        batch_snapshot.observability_options = {"enable_extended_tracing": True}
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        with mock.patch(
            "google.cloud.spanner_v1._async.merged_result_set.trace_call",
            side_effect=RuntimeError("trace failed"),
        ) as mocked_trace_call:
            for _ in range(2):
                with self.assertRaisesRegex(RuntimeError, "trace failed"):
                    await asyncio.wait_for(merged.__anext__(), timeout=5.0)
            mocked_trace_call.assert_called_once_with(
                "CloudSpanner.PartitionExecutor.run",
                observability_options={"enable_extended_tracing": True},
            )

    async def test_consumer_cancellation_closes_workers(self):
        worker_started = asyncio.Event()
        never_set = asyncio.Event()

        async def _process_partition(partition_id, lazy_decode=False):
            worker_started.set()
            await never_set.wait()

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        consumer = asyncio.create_task(merged.__anext__())
        await asyncio.wait_for(worker_started.wait(), timeout=5.0)
        consumer.cancel()

        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(consumer, timeout=5.0)
        self.assertEqual(merged._tasks, [])
        self.assertIsNone(merged._queue)
        self.assertTrue(merged._closed)

        with self.assertRaisesRegex(Cancelled, "Partition query was cancelled"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)

    async def test_external_worker_cancellation_wakes_consumer_and_closes_siblings(
        self,
    ):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        entered_count = 0
        both_entered = asyncio.Event()
        never_set = asyncio.Event()
        created_result_sets = []

        async def _block_row():
            nonlocal entered_count
            entered_count += 1
            if entered_count == 2:
                both_entered.set()
            await never_set.wait()

        async def _process_partition(partition_id, lazy_decode=False):
            result_set = _FakeAsyncResultSet([["Alice"]], metadata, on_row=_block_row)
            created_result_sets.append(result_set)
            return result_set

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=2
        )

        consumer = asyncio.create_task(merged.__anext__())
        await asyncio.wait_for(both_entered.wait(), timeout=5.0)

        worker_tasks = list(merged._tasks)
        worker_tasks[0].cancel()
        await asyncio.wait_for(
            asyncio.gather(worker_tasks[0], return_exceptions=True), timeout=5.0
        )
        first_exception = merged._exception
        self.assertIsInstance(first_exception, Cancelled)

        with self.assertRaisesRegex(
            Cancelled, "Partition query was cancelled"
        ) as context:
            await asyncio.wait_for(consumer, timeout=5.0)
        self.assertIs(context.exception, first_exception)

        self.assertEqual(merged._tasks, [])
        self.assertTrue(
            all(
                result_set.closed and result_set.stream_closed
                for result_set in created_result_sets
            )
        )
        with self.assertRaisesRegex(Cancelled, "Partition query was cancelled"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)

    async def test_external_worker_cancellation_between_reads_closes_siblings(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        worker_1_blocking = asyncio.Event()
        worker_2_blocking = asyncio.Event()
        worker_2_cancelled = asyncio.Event()
        never_set = asyncio.Event()
        row_index = 0

        async def _block_after_first():
            nonlocal row_index
            row_index += 1
            if row_index == 2:
                worker_1_blocking.set()
                await never_set.wait()

        async def _block_worker_2():
            worker_2_blocking.set()
            try:
                await never_set.wait()
            except asyncio.CancelledError:
                worker_2_cancelled.set()
                raise

        result_set_1 = _FakeAsyncResultSet(
            [["Alice"], ["Bob"]], metadata, on_row=_block_after_first
        )
        result_set_2 = _FakeAsyncResultSet(
            [["Charlie"]], metadata, on_row=_block_worker_2
        )

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-1":
                return result_set_1
            return result_set_2

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=2
        )

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(first_row, ["Alice"])
        await asyncio.wait_for(worker_1_blocking.wait(), timeout=5.0)
        await asyncio.wait_for(worker_2_blocking.wait(), timeout=5.0)

        worker_tasks = list(merged._tasks)
        worker_tasks[0].cancel()
        await asyncio.wait_for(
            asyncio.gather(worker_tasks[0], return_exceptions=True), timeout=5.0
        )
        await asyncio.wait_for(worker_2_cancelled.wait(), timeout=5.0)

        with self.assertRaisesRegex(Cancelled, "Partition query was cancelled"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)

        self.assertEqual(merged._tasks, [])
        self.assertTrue(result_set_1.closed and result_set_1.stream_closed)
        self.assertTrue(result_set_2.closed and result_set_2.stream_closed)

    async def test_pre_start_worker_cancellation_wakes_consumer(self):
        batch_snapshot = self._make_batch_snapshot()
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        original_ensure_started = merged._ensure_started

        def _cancel_before_start():
            queue = original_ensure_started()
            merged._tasks[0].cancel()
            return queue

        merged._ensure_started = _cancel_before_start
        consumer = asyncio.create_task(merged.__anext__())

        with self.assertRaisesRegex(Cancelled, "Partition query was cancelled"):
            await asyncio.wait_for(consumer, timeout=5.0)
        batch_snapshot.process_query_batch.assert_not_called()
        self.assertEqual(merged._tasks, [])

    async def test_worker_base_exception_wakes_consumer_and_closes_siblings(self):
        class _FatalBaseError(BaseException):
            pass

        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        sibling_blocking = asyncio.Event()
        never_set = asyncio.Event()

        async def _block_sibling():
            sibling_blocking.set()
            await never_set.wait()

        sibling_result_set = _FakeAsyncResultSet(
            [["Alice"]], metadata, on_row=_block_sibling
        )

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-slow":
                return sibling_result_set
            await asyncio.wait_for(sibling_blocking.wait(), timeout=5.0)
            raise _FatalBaseError("fatal base failure")

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-slow", "partition-fail"], max_parallelism=2
        )

        with self.assertRaisesRegex(_FatalBaseError, "fatal base failure"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        with self.assertRaisesRegex(_FatalBaseError, "fatal base failure"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)

        self.assertTrue(sibling_result_set.closed and sibling_result_set.stream_closed)
        self.assertEqual(merged._tasks, [])

    async def test_between_reads_worker_failure_preserves_initial_traceback_and_cancels_siblings(
        self,
    ):
        class _FatalBaseError(BaseException):
            pass

        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        expected_error = _FatalBaseError("fatal base failure")
        worker_1_blocking = asyncio.Event()
        worker_1_cancelled = asyncio.Event()
        never_set = asyncio.Event()
        row_index = 0

        async def _block_worker_1():
            nonlocal row_index
            row_index += 1
            if row_index == 2:
                worker_1_blocking.set()
                try:
                    await never_set.wait()
                except asyncio.CancelledError:
                    worker_1_cancelled.set()
                    raise

        result_set_1 = _FakeAsyncResultSet(
            [["Alice"], ["Bob"]], metadata, on_row=_block_worker_1
        )

        def _raise_deep():
            raise expected_error

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-1":
                return result_set_1
            await asyncio.wait_for(worker_1_blocking.wait(), timeout=5.0)
            _raise_deep()

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-fail"], max_parallelism=2
        )

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(first_row, ["Alice"])
        await asyncio.wait_for(worker_1_cancelled.wait(), timeout=5.0)

        depths = []
        for _ in range(3):
            raised_error = None
            try:
                await asyncio.wait_for(merged.__anext__(), timeout=5.0)
            except _FatalBaseError as error:
                raised_error = error
                depths.append(_traceback_depth(error))
            self.assertIs(raised_error, expected_error)
            self.assertIn("fatal base failure", str(raised_error))

        self.assertGreater(depths[0], depths[1])
        self.assertGreater(depths[1], 0)
        self.assertEqual(len(set(depths[1:])), 1)
        self.assertTrue(result_set_1.closed and result_set_1.stream_closed)
        self.assertEqual(merged._tasks, [])

    async def test_observability_options_property_error_wakes_consumer(self):
        batch_snapshot = self._make_batch_snapshot()
        type(batch_snapshot).observability_options = mock.PropertyMock(
            side_effect=RuntimeError("options broken")
        )
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        with self.assertRaisesRegex(RuntimeError, "options broken"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        with self.assertRaisesRegex(RuntimeError, "options broken"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(merged._tasks, [])

    async def test_concurrent_close_wakes_blocked_consumer(self):
        worker_started = asyncio.Event()
        never_set = asyncio.Event()

        async def _process_partition(partition_id, lazy_decode=False):
            worker_started.set()
            await never_set.wait()

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        consumer = asyncio.create_task(merged.__anext__())
        await asyncio.wait_for(worker_started.wait(), timeout=5.0)

        await asyncio.wait_for(merged.close(), timeout=5.0)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(consumer, timeout=5.0)
        self.assertEqual(merged._tasks, [])

    async def test_partition_exception_on_full_queue_cancels_siblings_and_stops_unstarted_partitions(
        self,
    ):
        from google.cloud.spanner_v1._async.merged_result_set import (
            QUEUE_SIZE_PER_WORKER,
        )

        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("idx", TypeCode.INT64)]
        )
        max_queue_size = QUEUE_SIZE_PER_WORKER * 2
        total_rows = max_queue_size + 5
        produced_count = 0
        queue_full = asyncio.Event()
        sibling_cancelled = asyncio.Event()
        expected_error = RuntimeError("boom")

        async def _on_row():
            nonlocal produced_count
            produced_count += 1
            if produced_count == max_queue_size + 2:
                queue_full.set()

        async def _mark_sibling_closed():
            sibling_cancelled.set()

        sibling_result_set = _FakeAsyncResultSet(
            [[index] for index in range(total_rows)],
            metadata,
            on_row=_on_row,
            on_close=_mark_sibling_closed,
        )

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-1":
                return sibling_result_set
            await asyncio.wait_for(queue_full.wait(), timeout=5.0)
            raise expected_error

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot,
            ["partition-1", "partition-2", "partition-3"],
            max_parallelism=2,
        )

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(first_row, [0])
        await asyncio.wait_for(queue_full.wait(), timeout=5.0)
        self.assertTrue(merged._queue.full())

        await asyncio.wait_for(sibling_cancelled.wait(), timeout=5.0)
        self.assertEqual(len(merged._partitions), 0)
        self.assertEqual(batch_snapshot.process_query_batch.call_count, 2)
        self.assertTrue(sibling_result_set.stream_closed and sibling_result_set.closed)

        collected_rows = []

        async def _drain():
            async for row in merged:
                collected_rows.append(row)

        with self.assertRaisesRegex(RuntimeError, "boom") as first_context:
            await asyncio.wait_for(_drain(), timeout=5.0)
        self.assertIs(first_context.exception, expected_error)
        self.assertEqual(
            collected_rows, [[index] for index in range(1, max_queue_size + 1)]
        )
        with self.assertRaisesRegex(RuntimeError, "boom") as second_context:
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertIs(second_context.exception, expected_error)

    async def test_close_after_worker_failure_does_not_double_cancel_slow_sibling_cleanup(
        self,
    ):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        worker_1_blocking = asyncio.Event()
        close_started = asyncio.Event()
        allow_close_finish = asyncio.Event()
        never_set = asyncio.Event()
        close_interrupted = False
        row_index = 0

        async def _block_after_first():
            nonlocal row_index
            row_index += 1
            if row_index == 2:
                worker_1_blocking.set()
                await never_set.wait()

        async def _slow_close():
            nonlocal close_interrupted
            close_started.set()
            try:
                await allow_close_finish.wait()
            except asyncio.CancelledError:
                close_interrupted = True
                raise

        sibling_result_set = _FakeAsyncResultSet(
            [["Alice"], ["Bob"]],
            metadata,
            on_row=_block_after_first,
            on_close=_slow_close,
        )

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-1":
                return sibling_result_set
            await asyncio.wait_for(worker_1_blocking.wait(), timeout=5.0)
            raise RuntimeError("worker failed")

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=2
        )

        async def _release_close():
            allow_close_finish.set()

        self.addAsyncCleanup(_release_close)

        first_row = await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(first_row, ["Alice"])
        await asyncio.wait_for(close_started.wait(), timeout=5.0)

        loop = asyncio.get_running_loop()
        stepped = asyncio.Event()
        next_read = asyncio.create_task(merged.__anext__())
        loop.call_soon(stepped.set)
        await asyncio.wait_for(stepped.wait(), timeout=5.0)
        self.assertFalse(next_read.done())

        allow_close_finish.set()
        with self.assertRaisesRegex(RuntimeError, "worker failed"):
            await asyncio.wait_for(next_read, timeout=5.0)
        self.assertFalse(close_interrupted)
        self.assertEqual(merged._tasks, [])

    async def test_late_worker_exception_after_close_does_not_override_clean_eof(self):
        class _LateBaseError(BaseException):
            pass

        worker_started = asyncio.Event()
        never_set = asyncio.Event()

        async def _process_partition(partition_id, lazy_decode=False):
            try:
                worker_started.set()
                await never_set.wait()
            finally:
                raise _LateBaseError("late")

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        consumer = asyncio.create_task(merged.__anext__())
        await asyncio.wait_for(worker_started.wait(), timeout=5.0)

        await asyncio.wait_for(merged.close(), timeout=5.0)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(consumer, timeout=5.0)
        self.assertIsNone(merged._exception)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)

    async def test_second_worker_base_exception_does_not_overwrite_first_exception(
        self,
    ):
        class _FirstBaseError(BaseException):
            pass

        class _SecondBaseError(BaseException):
            pass

        worker_2_waiting = asyncio.Event()
        never_set = asyncio.Event()

        async def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-2":
                try:
                    worker_2_waiting.set()
                    await never_set.wait()
                finally:
                    raise _SecondBaseError("second")
            await asyncio.wait_for(worker_2_waiting.wait(), timeout=5.0)
            raise _FirstBaseError("first")

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=2
        )

        with self.assertRaisesRegex(_FirstBaseError, "first"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        with self.assertRaisesRegex(_FirstBaseError, "first"):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertEqual(merged._tasks, [])

    async def test_worker_failure_followed_by_concurrent_close_raises_consistently(
        self,
    ):
        worker_started = asyncio.Event()
        trigger_failure = asyncio.Event()
        close_ready = asyncio.Event()
        trigger_close = asyncio.Event()
        expected_error = RuntimeError("worker failed")

        async def _process_partition(partition_id, lazy_decode=False):
            worker_started.set()
            await trigger_failure.wait()
            raise expected_error

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=1
        )

        async def _close_when_triggered():
            close_ready.set()
            await trigger_close.wait()
            self.assertFalse(consumer.done())
            self.assertIs(merged._exception, expected_error)
            await merged.close()

        consumer = asyncio.create_task(merged.__anext__())
        close_runner = asyncio.create_task(_close_when_triggered())
        await asyncio.wait_for(worker_started.wait(), timeout=5.0)
        await asyncio.wait_for(close_ready.wait(), timeout=5.0)

        trigger_failure.set()
        trigger_close.set()

        await asyncio.wait_for(close_runner, timeout=5.0)
        with self.assertRaisesRegex(RuntimeError, "worker failed") as first_context:
            await asyncio.wait_for(consumer, timeout=5.0)
        self.assertIs(first_context.exception, expected_error)

        with self.assertRaisesRegex(RuntimeError, "worker failed") as second_context:
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)
        self.assertIs(second_context.exception, expected_error)

        self.assertEqual(merged._tasks, [])
        self.assertIsNone(merged._queue)
        self.assertEqual(len(merged._partitions), 0)

    async def test_row_enqueued_followed_by_concurrent_close_raises_stop(self):
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", TypeCode.STRING)]
        )
        worker_started = asyncio.Event()
        trigger_row = asyncio.Event()
        close_ready = asyncio.Event()
        trigger_close = asyncio.Event()
        result_set = _FakeAsyncResultSet([["Alice"]], metadata)

        async def _process_partition(partition_id, lazy_decode=False):
            worker_started.set()
            await trigger_row.wait()
            return result_set

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)
        merged = self._make_one(batch_snapshot, ["partition-1"], max_parallelism=1)

        async def _close_when_triggered():
            close_ready.set()
            await trigger_close.wait()
            self.assertFalse(consumer.done())
            self.assertEqual(merged.metadata, metadata)
            await merged.close()

        consumer = asyncio.create_task(merged.__anext__())
        close_runner = asyncio.create_task(_close_when_triggered())
        await asyncio.wait_for(worker_started.wait(), timeout=5.0)
        await asyncio.wait_for(close_ready.wait(), timeout=5.0)

        trigger_row.set()
        trigger_close.set()

        await asyncio.wait_for(close_runner, timeout=5.0)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(consumer, timeout=5.0)
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(merged.__anext__(), timeout=5.0)

        self.assertEqual(merged._tasks, [])
        self.assertIsNone(merged._queue)
