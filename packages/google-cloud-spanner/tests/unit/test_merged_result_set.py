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
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event, Thread

import mock

from google.cloud.spanner_v1.streamed import StreamedResultSet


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

    def test_early_break_and_close_unblocks_workers_and_closes_streams(self):
        from google.cloud.spanner_v1.merged_result_set import QUEUE_SIZE_PER_WORKER

        total_rows = QUEUE_SIZE_PER_WORKER * 3
        streams = []
        streams_started = [Event(), Event()]
        idx_map = {"p1": 0, "p2": 1}

        class TrackingStream:
            def __init__(self, metadata):
                self.metadata = metadata
                self.closed = Event()
                self._i = 0

            def __iter__(self):
                return self

            def __next__(self):
                if self._i >= total_rows:
                    raise StopIteration
                self._i += 1
                return [self._i]

            def close(self):
                self.closed.set()

        batch_snapshot = mock.MagicMock()

        def process_query_batch(partition_id, lazy_decode=False):
            stream = TrackingStream(self._make_result_set_metadata())
            streams.append(stream)
            streams_started[idx_map[partition_id]].set()
            return stream

        batch_snapshot.process_query_batch.side_effect = process_query_batch
        MergedResultSet = self._get_target_class()

        with MergedResultSet(batch_snapshot, ["p1", "p2"], max_parallelism=2) as merged:
            self.assertTrue(all(ev.wait(timeout=5) for ev in streams_started))
            first_row = next(merged)
            self.assertEqual(len(first_row), 1)
            merged.close()  # idempotent explicit close

        self.assertEqual(len(streams), 2)
        self.assertTrue(all(s.closed.wait(timeout=5) for s in streams))
        with self.assertRaises(StopIteration):
            next(merged)

    def test_partition_failure_stops_sibling_workers_and_closes_streams(self):
        from google.cloud.spanner_v1.merged_result_set import QUEUE_SIZE_PER_WORKER

        p2_filling = Event()
        closed_p2 = Event()

        class BlockingStream:
            def __init__(self):
                self.metadata = None
                self._i = 0

            def __iter__(self):
                return self

            def __next__(self):
                self._i += 1
                if self._i > 1:
                    p2_filling.set()
                if self._i > QUEUE_SIZE_PER_WORKER * 4:
                    raise StopIteration
                return [self._i]

            def close(self):
                closed_p2.set()

        batch_snapshot = mock.MagicMock()

        def process_query_batch(partition_id, lazy_decode=False):
            if partition_id == "p1":
                self.assertTrue(p2_filling.wait(timeout=5))
                raise RuntimeError("partition failed")
            return BlockingStream()

        batch_snapshot.process_query_batch.side_effect = process_query_batch
        MergedResultSet = self._get_target_class()
        merged = MergedResultSet(batch_snapshot, ["p1", "p2"], max_parallelism=2)

        with self.assertRaisesRegex(RuntimeError, "partition failed"):
            for _row in merged:
                pass

        self.assertTrue(closed_p2.wait(timeout=5))

    def test_empty_partition_ids_and_negative_max_parallelism(self):
        batch_snapshot = mock.MagicMock()
        MergedResultSet = self._get_target_class()

        merged = MergedResultSet(batch_snapshot, [], max_parallelism=0)
        self.assertEqual(list(merged), [])
        self.assertIsNone(merged.metadata)

        with self.assertRaises(ValueError):
            MergedResultSet(batch_snapshot, ["p1"], max_parallelism=-1)

    def test_worker_base_exception_and_observability_error_do_not_hang(self):
        batch_snapshot = mock.MagicMock()
        batch_snapshot.process_query_batch.side_effect = asyncio.CancelledError()
        MergedResultSet = self._get_target_class()

        merged = MergedResultSet(batch_snapshot, ["p1"], max_parallelism=1)
        result_box = []
        done = Event()

        def reader():
            try:
                list(merged)
            except BaseException as exc:
                result_box.append(exc)
            finally:
                done.set()

        t = Thread(target=reader, daemon=True)
        t.start()
        self.assertTrue(done.wait(timeout=5))
        self.assertIsInstance(result_box[0], asyncio.CancelledError)
        self.assertIsNone(merged.metadata)

        # Observability wrapper failure outside __run must also unblock consumer & metadata.
        @contextmanager
        def failing_trace(*args, **kwargs):
            raise RuntimeError("trace failed")
            yield

        batch_snapshot2 = mock.MagicMock()
        batch_snapshot2.process_query_batch.return_value = iter([])
        with mock.patch(
            "google.cloud.spanner_v1.merged_result_set.trace_call",
            side_effect=failing_trace,
        ):
            merged2 = MergedResultSet(batch_snapshot2, ["p1"], max_parallelism=1)
            done2 = Event()
            err2 = []

            def reader2():
                try:
                    list(merged2)
                except Exception as exc:
                    err2.append(exc)
                finally:
                    done2.set()

            t2 = Thread(target=reader2, daemon=True)
            t2.start()
            self.assertTrue(done2.wait(timeout=5))
            self.assertIsInstance(err2[0], RuntimeError)
            self.assertIsNone(merged2.metadata)

    def test_metadata_none_does_not_preempt_valid_metadata(self):
        valid_meta = self._make_result_set_metadata(
            [self._make_scalar_field("id", 2)]
        )
        empty_finished = Event()

        class EmptyNoMeta:
            metadata = None

            def __iter__(self):
                return iter(())

        class SlowValidStream:
            def __init__(self):
                self.metadata = valid_meta

            def __iter__(self):
                empty_finished.wait(timeout=5)
                return iter([[1]])

        batch_snapshot = mock.MagicMock()

        def process_query_batch(partition_id, lazy_decode=False):
            if partition_id == "p1":
                empty_finished.set()
                return EmptyNoMeta()
            return SlowValidStream()

        batch_snapshot.process_query_batch.side_effect = process_query_batch
        MergedResultSet = self._get_target_class()
        merged = MergedResultSet(batch_snapshot, ["p1", "p2"], max_parallelism=2)

        self.assertIs(merged.metadata, valid_meta)
        self.assertEqual(list(merged), [[1]])

    def test_partial_submit_failure_stops_started_workers(self):
        first_worker_started = Event()
        first_worker_stopped = Event()

        class WaitingStream:
            metadata = None

            def __iter__(self):
                first_worker_started.set()
                return self

            def __next__(self):
                return [1]

            def close(self):
                first_worker_stopped.set()

        batch_snapshot = mock.MagicMock()
        batch_snapshot.process_query_batch.side_effect = (
            lambda pid, lazy_decode=False: WaitingStream()
        )

        orig_submit = ThreadPoolExecutor.submit
        calls = [0]

        def flaky_submit(self_exec, fn, *args, **kwargs):
            calls[0] += 1
            if calls[0] == 2:
                first_worker_started.wait(timeout=5)
                raise RuntimeError("submit failed")
            return orig_submit(self_exec, fn, *args, **kwargs)

        MergedResultSet = self._get_target_class()
        with mock.patch.object(ThreadPoolExecutor, "submit", new=flaky_submit):
            with self.assertRaisesRegex(RuntimeError, "submit failed"):
                MergedResultSet(batch_snapshot, ["p1", "p2"], max_parallelism=2)

        self.assertTrue(first_worker_stopped.wait(timeout=5))
