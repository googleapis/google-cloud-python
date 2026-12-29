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
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from queue import Empty, Full

import mock

from google.cloud.spanner_v1.streamed import StreamedResultSet


class _FakeResultSet:
    def __init__(
        self,
        rows,
        metadata=None,
        fail_after=None,
        error=None,
        worker_done=None,
        row_gate=None,
        use_public_close=False,
        close_error=None,
    ):
        self._rows = rows
        self.metadata = metadata
        self._fail_after = fail_after
        self._error = error or RuntimeError("partition error")
        self._worker_done = worker_done
        self._row_gate = row_gate
        self._close_error = close_error
        self.closed = False
        self.close_count = 0
        if use_public_close:
            self.close = self._do_close
        else:
            self._close = self._do_close

    def _do_close(self):
        self.closed = True
        self.close_count += 1
        if self._close_error is not None:
            raise self._close_error

    def __iter__(self):
        try:
            for index, row in enumerate(self._rows):
                if self._row_gate is not None:
                    self._row_gate(index)
                if self._fail_after is not None and index == self._fail_after:
                    raise self._error
                yield row
        finally:
            if self._worker_done is not None:
                self._worker_done.set()


class _FakeBatchSnapshot:
    def __init__(self, factory):
        self._factory = factory
        self.observability_options = {}

    def process_query_batch(self, partition_id, lazy_decode=False):
        return self._factory(partition_id, lazy_decode)


class TestMergedResultSet(unittest.TestCase):
    def _get_target_class(self):
        from google.cloud.spanner_v1.merged_result_set import MergedResultSet

        return MergedResultSet

    def _make_one(self, *args, **kwargs):
        klass = self._get_target_class()
        obj = super(klass, klass).__new__(klass)
        from threading import Event, Lock

        obj.metadata_event = Event()
        obj.metadata_lock = Lock()
        obj._metadata = None
        obj._result_set = None
        return obj

    @staticmethod
    def _make_value(value):
        from google.cloud.spanner_v1._helpers import _make_value_pb

        return _make_value_pb(value)

    @staticmethod
    def _make_scalar_field(name, type_):
        from google.cloud.spanner_v1 import StructType, Type

        return StructType.Field(name=name, type_=Type(code=type_))

    @staticmethod
    def _make_result_set_metadata(fields=()):
        from google.cloud.spanner_v1 import ResultSetMetadata, StructType

        metadata = ResultSetMetadata(row_type=StructType(fields=[]))
        for field in fields:
            metadata.row_type.fields.append(field)
        return metadata

    @staticmethod
    def _join_executor_threads(merged, timeout=1.0):
        executor = merged._executor
        if executor is None:
            return
        for thread in list(executor._threads):
            thread.join(timeout=timeout)
            if thread.is_alive():
                raise AssertionError(f"Worker thread {thread.name} did not terminate")

    def test_stats_property(self):
        merged = self._make_one()
        # The property is currently not implemented, so it should just return None.
        self.assertIsNone(merged.stats)

    def test_decode_row(self):
        merged = self._make_one()

        merged._result_set = mock.create_autospec(StreamedResultSet, instance=True)
        merged._result_set.decode_row.return_value = ["Phred", 42]

        raw_row = [self._make_value("Phred"), self._make_value(42)]
        decoded_row = merged.decode_row(raw_row)

        self.assertEqual(decoded_row, ["Phred", 42])
        merged._result_set.decode_row.assert_called_once_with(raw_row)

    def test_decode_row_no_result_set(self):
        merged = self._make_one()
        merged._result_set = None
        with self.assertRaisesRegex(ValueError, "iterator not started"):
            merged.decode_row([])

    def test_decode_row_type_error(self):
        merged = self._make_one()
        merged._result_set = mock.create_autospec(StreamedResultSet, instance=True)
        merged._result_set.decode_row.side_effect = TypeError

        with self.assertRaises(TypeError):
            merged.decode_row("not a list")

    def test_decode_column(self):
        merged = self._make_one()
        merged._result_set = mock.create_autospec(StreamedResultSet, instance=True)
        merged._result_set.decode_column.side_effect = ["Phred", 42]

        raw_row = [self._make_value("Phred"), self._make_value(42)]
        decoded_name = merged.decode_column(raw_row, 0)
        decoded_age = merged.decode_column(raw_row, 1)

        self.assertEqual(decoded_name, "Phred")
        self.assertEqual(decoded_age, 42)
        merged._result_set.decode_column.assert_has_calls(
            [mock.call(raw_row, 0), mock.call(raw_row, 1)]
        )

    def test_decode_column_no_result_set(self):
        merged = self._make_one()
        merged._result_set = None
        with self.assertRaisesRegex(ValueError, "iterator not started"):
            merged.decode_column([], 0)

    def test_decode_column_type_error(self):
        merged = self._make_one()
        merged._result_set = mock.create_autospec(StreamedResultSet, instance=True)
        merged._result_set.decode_column.side_effect = TypeError

        with self.assertRaises(TypeError):
            merged.decode_column("not a list", 0)

    def test_empty_partition_ids(self):
        klass = self._get_target_class()
        called = []
        snapshot = _FakeBatchSnapshot(
            lambda pid, lazy: called.append(pid) or _FakeResultSet([])
        )

        with klass(snapshot, [], 0) as merged:
            self.assertIsNone(merged.metadata)
            self.assertEqual(list(merged), [])
            with self.assertRaises(StopIteration):
                next(merged)
            merged.close()
            merged.close()

        self.assertEqual(called, [])

    def test_multiple_partitions_merge_and_close_streams(self):
        klass = self._get_target_class()
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("id", "INT64")]
        )
        result_sets = {
            "p1": _FakeResultSet([[1], [2]], metadata=metadata),
            "p2": _FakeResultSet([[3], [4]], metadata=metadata, use_public_close=True),
            "p3": _FakeResultSet([], metadata=metadata),
        }
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: result_sets[pid])

        with klass(snapshot, ["p1", "p2", "p3"], 0) as merged:
            rows = list(merged)
            self.assertEqual(sorted(rows), [[1], [2], [3], [4]])
            self.assertEqual(merged.metadata, metadata)
            with self.assertRaises(StopIteration):
                next(merged)

        self._join_executor_threads(merged)
        for rs in result_sets.values():
            self.assertTrue(rs.closed)

    def test_zero_row_partition_sets_metadata(self):
        klass = self._get_target_class()
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("id", "INT64")]
        )
        rs = _FakeResultSet([], metadata=metadata)
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: rs)

        with klass(snapshot, ["p1"], 1) as merged:
            self.assertEqual(list(merged), [])
            self.assertEqual(merged.metadata, metadata)

        self._join_executor_threads(merged)
        self.assertTrue(rs.closed)

    def test_partition_error_cancels_sibling_workers_without_deadlock(self):
        klass = self._get_target_class()
        sibling_iterating = threading.Event()
        sibling_done = threading.Event()
        metadata = self._make_result_set_metadata()

        def on_row(index):
            if index == 0:
                sibling_iterating.set()

        sibling_rs = _FakeResultSet(
            [[i] for i in range(500)],
            metadata=metadata,
            worker_done=sibling_done,
            row_gate=on_row,
        )
        expected_error = RuntimeError("partition boom")

        def factory(pid, lazy):
            if pid == "bad":
                sibling_iterating.wait(timeout=2.0)
                raise expected_error
            return sibling_rs

        merged = klass(_FakeBatchSnapshot(factory), ["bad", "good"], 2)
        with self.assertRaises(RuntimeError) as ctx:
            for _ in merged:
                pass
        self.assertIs(ctx.exception, expected_error)

        # Sticky error on subsequent next() calls.
        with self.assertRaises(RuntimeError) as ctx2:
            next(merged)
        self.assertIs(ctx2.exception, expected_error)

        self.assertTrue(sibling_done.wait(timeout=1.0))
        self._join_executor_threads(merged, timeout=1.0)
        self.assertTrue(sibling_rs.closed)

    def test_early_break_with_context_manager_stops_blocked_worker(self):
        klass = self._get_target_class()
        worker_done = threading.Event()
        metadata = self._make_result_set_metadata()
        rs = _FakeResultSet(
            [[i] for i in range(200)],
            metadata=metadata,
            worker_done=worker_done,
        )
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: rs)

        with klass(snapshot, ["p1"], 1) as merged:
            first_row = next(merged)
            self.assertEqual(first_row, [0])

        self.assertTrue(worker_done.wait(timeout=1.0))
        self._join_executor_threads(merged, timeout=1.0)
        self.assertTrue(rs.closed)
        # Idempotent close and StopIteration after close.
        merged.close()
        with self.assertRaises(StopIteration):
            next(merged)

    def test_context_manager_propagates_user_exception_and_closes(self):
        klass = self._get_target_class()
        worker_done = threading.Event()
        rs = _FakeResultSet(
            [[i] for i in range(200)],
            metadata=self._make_result_set_metadata(),
            worker_done=worker_done,
        )
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: rs)

        with self.assertRaisesRegex(ValueError, "consumer failed"):
            with klass(snapshot, ["p1"], 1) as merged:
                next(merged)
                raise ValueError("consumer failed")

        self.assertTrue(worker_done.wait(timeout=1.0))
        self._join_executor_threads(merged, timeout=1.0)
        self.assertTrue(rs.closed)

    def test_real_streamed_result_set_closed_on_early_stop(self):
        from google.cloud.spanner_v1.types.result_set import PartialResultSet
        from google.cloud.spanner_v1.types.type import TypeCode

        klass = self._get_target_class()
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("n", TypeCode.INT64)]
        )
        iterator_closed = threading.Event()

        make_value = self._make_value

        class _FakeResponseIterator:
            def __init__(self):
                self._count = 0

            def __iter__(self):
                return self

            def __next__(self):
                if self._count >= 200:
                    raise StopIteration
                val = make_value(self._count)
                self._count += 1
                prs = (
                    PartialResultSet(metadata=metadata)
                    if self._count == 1
                    else PartialResultSet()
                )
                prs._pb.values.append(val)
                return prs

            def close(self):
                iterator_closed.set()

        response_iter = _FakeResponseIterator()
        streamed = StreamedResultSet(response_iter)
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: streamed)

        with klass(snapshot, ["p1"], 1) as merged:
            row = next(merged)
            self.assertEqual(row, [0])

        self._join_executor_threads(merged, timeout=1.0)
        self.assertTrue(iterator_closed.wait(timeout=1.0))
        self.assertTrue(streamed._closed)

    def test_metadata_unblocks_when_all_partitions_fail(self):
        klass = self._get_target_class()

        def factory(pid, lazy):
            raise RuntimeError(f"boom-{pid}")

        merged = klass(_FakeBatchSnapshot(factory), ["p1", "p2"], 2)
        result_holder = []
        done = threading.Event()

        def read_metadata():
            result_holder.append(merged.metadata)
            done.set()

        reader = threading.Thread(target=read_metadata)
        reader.start()
        self.assertTrue(done.wait(timeout=1.0))
        reader.join(timeout=1.0)
        self.assertEqual(result_holder, [None])
        merged.close()
        self._join_executor_threads(merged, timeout=1.0)

    def test_metadata_unblocks_when_closed_before_results(self):
        klass = self._get_target_class()
        release_worker = threading.Event()
        worker_entered = threading.Event()

        def factory(pid, lazy):
            worker_entered.set()
            release_worker.wait(timeout=2.0)
            return _FakeResultSet([[1]], metadata=self._make_result_set_metadata())

        merged = klass(_FakeBatchSnapshot(factory), ["p1"], 1)
        self.assertTrue(worker_entered.wait(timeout=1.0))
        merged.close()
        self.assertIsNone(merged.metadata)
        release_worker.set()
        self._join_executor_threads(merged, timeout=1.0)

    def test_concurrent_close_unblocks_blocked_next(self):
        klass = self._get_target_class()
        release_worker = threading.Event()
        worker_entered = threading.Event()

        def factory(pid, lazy):
            worker_entered.set()
            release_worker.wait(timeout=2.0)
            return _FakeResultSet([], metadata=self._make_result_set_metadata())

        merged = klass(_FakeBatchSnapshot(factory), ["p1"], 1)
        self.assertTrue(worker_entered.wait(timeout=1.0))

        get_entered = threading.Event()
        orig_get = merged._queue.get

        def tracked_get(*args, **kwargs):
            get_entered.set()
            return orig_get(*args, **kwargs)

        merged._queue.get = tracked_get
        consumer_stopped = threading.Event()

        def consume():
            try:
                next(merged)
            except StopIteration:
                consumer_stopped.set()

        consumer = threading.Thread(target=consume)
        consumer.start()
        self.assertTrue(get_entered.wait(timeout=1.0))
        merged.close()
        self.assertTrue(consumer_stopped.wait(timeout=1.0))
        consumer.join(timeout=1.0)
        release_worker.set()
        self._join_executor_threads(merged, timeout=1.0)

        # Deterministic sentinel wakeup check directly on _queue.
        merged_sentinel = klass(_FakeBatchSnapshot(factory), [], 0)
        merged_sentinel._finished_count_down_latch = 1
        merged_sentinel._queue.put_nowait(None)
        with self.assertRaises(StopIteration):
            next(merged_sentinel)

    def test_close_cancels_queued_unstarted_partitions(self):
        klass = self._get_target_class()
        started = []
        started_lock = threading.Lock()
        first_entered = threading.Event()
        release_first = threading.Event()

        def factory(pid, lazy):
            with started_lock:
                started.append(pid)
            first_entered.set()
            release_first.wait(timeout=2.0)
            return _FakeResultSet([[1]], metadata=self._make_result_set_metadata())

        merged = klass(_FakeBatchSnapshot(factory), ["p1", "p2", "p3", "p4", "p5"], 1)
        self.assertTrue(first_entered.wait(timeout=1.0))
        merged.close()
        release_first.set()
        self._join_executor_threads(merged, timeout=1.0)
        self.assertEqual(started, ["p1"])

    def test_partition_executor_stop_points_and_edge_cases(self):
        from google.cloud.spanner_v1.merged_result_set import (
            PartitionExecutor,
            PartitionExecutorResult,
        )

        klass = self._get_target_class()
        metadata = self._make_result_set_metadata()

        # 1. Stop event set BEFORE process_query_batch is called.
        snapshot = mock.MagicMock()
        merged = klass(snapshot, [], 0)
        merged._stop_event.set()
        merged._remaining_workers = 1
        pe = PartitionExecutor(snapshot, "p1", merged)
        pe.run()
        snapshot.process_query_batch.assert_not_called()

        # 2. Stop event set INSIDE row iteration before row is enqueued.
        merged2 = klass(snapshot, [], 0)
        merged2._remaining_workers = 1

        def stop_on_row(index):
            merged2._stop_event.set()

        rs_stop_mid = _FakeResultSet(
            [[1], [2]], metadata=metadata, row_gate=stop_on_row
        )
        snapshot2 = _FakeBatchSnapshot(lambda pid, lazy: rs_stop_mid)
        pe2 = PartitionExecutor(snapshot2, "p1", merged2)
        pe2.run()
        self.assertTrue(rs_stop_mid.closed)
        self.assertTrue(merged2._queue.empty())

        # 3. _put_result hits Full timeout, loops, then exits on stop_event.
        merged3 = klass(snapshot, [], 0)
        merged3._queue = mock.MagicMock()
        call_count = {"n": 0}

        def full_then_stop(item, timeout=None):
            call_count["n"] += 1
            if call_count["n"] >= 2:
                merged3._stop_event.set()
            raise Full

        merged3._queue.put.side_effect = full_then_stop
        pe3 = PartitionExecutor(snapshot, "p1", merged3)
        self.assertFalse(pe3._put_result(PartitionExecutorResult(data=[1])))
        self.assertEqual(call_count["n"], 2)

        # 4. _close_results handles raising close and plain iterables without close.
        failing_close_rs = _FakeResultSet(
            [], metadata=metadata, close_error=RuntimeError("close boom")
        )
        PartitionExecutor._close_results(failing_close_rs)
        self.assertTrue(failing_close_rs.closed)
        PartitionExecutor._close_results([[1], [2]])

        # 5. _set_metadata does not overwrite already-set metadata, and
        # exception path with existing metadata leaves metadata intact.
        merged4 = klass(snapshot, [], 0)
        merged4._metadata = metadata
        merged4._result_set = rs_stop_mid
        other_rs = _FakeResultSet([], metadata=self._make_result_set_metadata())
        pe4 = PartitionExecutor(snapshot, "p1", merged4)
        pe4._set_metadata(other_rs, is_exception=False)
        self.assertIs(merged4._metadata, metadata)
        self.assertIs(merged4._result_set, rs_stop_mid)

        # 6. Exception after metadata was already set (e.g. mid-stream error).
        merged5 = klass(snapshot, [], 0)
        merged5._remaining_workers = 1
        rs_mid_err = _FakeResultSet(
            [[1], [2]], metadata=metadata, fail_after=1, error=RuntimeError("mid")
        )
        pe5 = PartitionExecutor(
            _FakeBatchSnapshot(lambda pid, lazy: rs_mid_err), "p1", merged5
        )
        pe5.run()
        self.assertIs(merged5._metadata, metadata)
        self.assertTrue(rs_mid_err.closed)

        # 7. close() tolerates Full when pushing wakeup sentinel.
        merged6 = klass(snapshot, [], 0)
        merged6._executor = mock.MagicMock()
        merged6._queue = mock.MagicMock()
        merged6._queue.get_nowait.side_effect = Empty
        merged6._queue.put_nowait.side_effect = Full
        merged6.close()
        merged6._executor.shutdown.assert_called_once_with(
            wait=False, cancel_futures=True
        )

        # 8. Zero-row partition where _metadata is already set by another partition.
        merged8 = klass(snapshot, [], 0)
        merged8._metadata = metadata
        merged8._remaining_workers = 1
        rs_empty = _FakeResultSet([], metadata=self._make_result_set_metadata())
        pe8 = PartitionExecutor(
            _FakeBatchSnapshot(lambda pid, lazy: rs_empty), "p1", merged8
        )
        pe8.run()
        self.assertIs(merged8._metadata, metadata)
        self.assertTrue(rs_empty.closed)

        # 9. Partition yields row, then _put_result returns False (stop mid-put).
        merged9 = klass(snapshot, [], 0)
        merged9._remaining_workers = 1
        merged9._queue = mock.MagicMock()

        def stop_on_put(item, timeout=None):
            merged9._stop_event.set()
            raise Full

        merged9._queue.put.side_effect = stop_on_put
        rs_rows = _FakeResultSet([[1], [2]], metadata=metadata)
        pe9 = PartitionExecutor(
            _FakeBatchSnapshot(lambda pid, lazy: rs_rows), "p1", merged9
        )
        pe9.run()
        self.assertTrue(rs_rows.closed)

    def test_observability_failure_propagates_and_unblocks_metadata(self):
        klass = self._get_target_class()
        metadata = self._make_result_set_metadata()

        # 1. trace_call.__enter__ raises before process_query_batch runs.
        enter_error = RuntimeError("tracer enter failed")

        @contextmanager
        def failing_trace_enter(*args, **kwargs):
            raise enter_error
            yield  # pragma: NO COVER

        snapshot = _FakeBatchSnapshot(
            lambda pid, lazy: _FakeResultSet([[1]], metadata=metadata)
        )
        with mock.patch(
            "google.cloud.spanner_v1.merged_result_set.trace_call",
            side_effect=failing_trace_enter,
        ):
            with klass(snapshot, ["p1"], 1) as merged:
                self.assertIsNone(merged.metadata)
                with self.assertRaises(RuntimeError) as ctx:
                    next(merged)
                self.assertIs(ctx.exception, enter_error)
            self._join_executor_threads(merged, timeout=1.0)

        # 2. MetricsCapture.__enter__ raises.
        metrics_error = RuntimeError("metrics enter failed")
        failing_metrics = mock.MagicMock()
        failing_metrics.__enter__.side_effect = metrics_error
        with mock.patch(
            "google.cloud.spanner_v1.merged_result_set.MetricsCapture",
            return_value=failing_metrics,
        ):
            with klass(snapshot, ["p1"], 1) as merged_m:
                self.assertIsNone(merged_m.metadata)
                with self.assertRaises(RuntimeError) as ctx_m:
                    next(merged_m)
                self.assertIs(ctx_m.exception, metrics_error)
            self._join_executor_threads(merged_m, timeout=1.0)

        # 3. trace_call.__exit__ raises after partition completes.
        exit_error = RuntimeError("tracer exit failed")

        @contextmanager
        def failing_trace_exit(*args, **kwargs):
            yield
            raise exit_error

        with mock.patch(
            "google.cloud.spanner_v1.merged_result_set.trace_call",
            side_effect=failing_trace_exit,
        ):
            with klass(snapshot, ["p1"], 1) as merged_exit:
                self.assertEqual(next(merged_exit), [1])
                with self.assertRaises(RuntimeError) as ctx_exit:
                    next(merged_exit)
                self.assertIs(ctx_exit.exception, exit_error)
            self._join_executor_threads(merged_exit, timeout=1.0)

        # 4. Broken observability_options property on batch_snapshot.
        prop_error = RuntimeError("observability_options broken")

        class _BrokenOptionsSnapshot:
            @property
            def observability_options(self):
                raise prop_error

            def process_query_batch(self, partition_id, lazy_decode=False):
                return _FakeResultSet([], metadata=metadata)  # pragma: NO COVER

        with klass(_BrokenOptionsSnapshot(), ["p1"], 1) as merged_prop:
            self.assertIsNone(merged_prop.metadata)
            with self.assertRaises(RuntimeError) as ctx_prop:
                next(merged_prop)
            self.assertIs(ctx_prop.exception, prop_error)
        self._join_executor_threads(merged_prop, timeout=1.0)

    def test_partition_error_propagates_through_trace_call_context(self):
        klass = self._get_target_class()
        expected_error = RuntimeError("query failed inside span")
        observed_exc = []

        class _RecordingTraceContext:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                observed_exc.append((exc_type, exc_val))
                return False

        def factory(pid, lazy):
            raise expected_error

        with mock.patch(
            "google.cloud.spanner_v1.merged_result_set.trace_call",
            return_value=_RecordingTraceContext(),
        ):
            with klass(_FakeBatchSnapshot(factory), ["p1"], 1) as merged:
                with self.assertRaises(RuntimeError) as ctx:
                    next(merged)
                self.assertIs(ctx.exception, expected_error)
            self._join_executor_threads(merged, timeout=1.0)

        self.assertEqual(observed_exc, [(RuntimeError, expected_error)])

    def test_partition_base_exception_propagates_and_cancels_siblings(self):
        klass = self._get_target_class()
        sibling_iterating = threading.Event()
        sibling_done = threading.Event()
        metadata = self._make_result_set_metadata()

        def on_row(index):
            if index == 0:
                sibling_iterating.set()

        sibling_rs = _FakeResultSet(
            [[i] for i in range(500)],
            metadata=metadata,
            worker_done=sibling_done,
            row_gate=on_row,
        )
        expected_error = asyncio.CancelledError("partition cancelled")

        def factory(pid, lazy):
            if pid == "cancelled":
                sibling_iterating.wait(timeout=2.0)
                raise expected_error
            return sibling_rs

        merged = klass(_FakeBatchSnapshot(factory), ["cancelled", "good"], 2)
        with self.assertRaises(asyncio.CancelledError) as ctx:
            for _ in merged:
                pass
        self.assertIs(ctx.exception, expected_error)

        with self.assertRaises(asyncio.CancelledError) as ctx2:
            next(merged)
        self.assertIs(ctx2.exception, expected_error)

        self.assertTrue(sibling_done.wait(timeout=1.0))
        self._join_executor_threads(merged, timeout=1.0)
        self.assertTrue(sibling_rs.closed)

    def test_negative_max_parallelism_raises_value_error(self):
        klass = self._get_target_class()
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: _FakeResultSet([]))

        with self.assertRaisesRegex(ValueError, "max_parallelism must be >= 0"):
            klass(snapshot, [], -1)
        with self.assertRaisesRegex(ValueError, "max_parallelism must be >= 0"):
            klass(snapshot, ["p1"], -1)

    def test_partial_submit_failure_stops_started_workers(self):
        klass = self._get_target_class()
        worker_started = threading.Event()
        worker_done = threading.Event()
        metadata = self._make_result_set_metadata()

        def on_row(index):
            if index == 0:
                worker_started.set()

        started_rs = _FakeResultSet(
            [[i] for i in range(200)],
            metadata=metadata,
            worker_done=worker_done,
            row_gate=on_row,
        )
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: started_rs)
        created_executors = []

        class _PartialFailingExecutor(ThreadPoolExecutor):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._submit_count = 0
                created_executors.append(self)

            def submit(self, fn, *args, **kwargs):
                self._submit_count += 1
                if self._submit_count == 2:
                    worker_started.wait(timeout=2.0)
                    raise RuntimeError("can't start new thread")
                return super().submit(fn, *args, **kwargs)

        with mock.patch(
            "google.cloud.spanner_v1.merged_result_set.ThreadPoolExecutor",
            _PartialFailingExecutor,
        ):
            with self.assertRaisesRegex(RuntimeError, "can't start new thread"):
                klass(snapshot, ["p1", "p2", "p3"], 2)

        self.assertTrue(worker_done.wait(timeout=1.0))
        self.assertTrue(started_rs.closed)
        for thread in list(created_executors[0]._threads):
            thread.join(timeout=1.0)
            self.assertFalse(thread.is_alive())

    def test_empty_metadata_none_partition_does_not_preempt_sibling_metadata(self):
        from google.cloud.spanner_v1.types.result_set import PartialResultSet
        from google.cloud.spanner_v1.types.type import TypeCode

        klass = self._get_target_class()
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("id", TypeCode.INT64)]
        )
        empty_done = threading.Event()
        release_data = threading.Event()

        class _EmptyResponseIter:
            def __iter__(self):
                return self

            def __next__(self):
                raise StopIteration

            def close(self):
                empty_done.set()

        prs = PartialResultSet(metadata=metadata)
        prs._pb.values.append(self._make_value(7))
        empty_stream = StreamedResultSet(_EmptyResponseIter())
        data_stream = StreamedResultSet(iter([prs]), lazy_decode=True)

        def factory(pid, lazy):
            if pid == "empty":
                return empty_stream
            release_data.wait(timeout=2.0)
            return data_stream

        with klass(_FakeBatchSnapshot(factory), ["empty", "data"], 2, True) as merged:
            self.assertTrue(empty_done.wait(timeout=1.0))
            meta_holder = []
            meta_done = threading.Event()

            def read_meta():
                meta_holder.append(merged.metadata)
                meta_done.set()

            reader = threading.Thread(target=read_meta)
            reader.start()
            # Metadata must NOT have been prematurely unblocked by empty_stream.
            self.assertFalse(merged.metadata_event.is_set())
            self.assertIsNone(merged._result_set)

            release_data.set()
            self.assertTrue(meta_done.wait(timeout=1.0))
            reader.join(timeout=1.0)
            self.assertEqual(meta_holder, [metadata])

            rows = list(merged)
            self.assertEqual(len(rows), 1)
            self.assertEqual(merged.decode_row(rows[0]), [7])
            self.assertEqual(merged.decode_column(rows[0], 0), 7)

        self._join_executor_threads(merged, timeout=1.0)

    def test_all_partitions_metadata_none_unblocks_metadata(self):
        klass = self._get_target_class()
        streams = [StreamedResultSet(iter([])), StreamedResultSet(iter([]))]
        snapshot = _FakeBatchSnapshot(lambda pid, lazy: streams[pid])

        with klass(snapshot, [0, 1], 2) as merged:
            self.assertIsNone(merged.metadata)
            self.assertEqual(list(merged), [])

        self._join_executor_threads(merged, timeout=1.0)
        for stream in streams:
            self.assertTrue(stream._closed)
