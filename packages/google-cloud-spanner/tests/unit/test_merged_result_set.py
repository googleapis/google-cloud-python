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

import threading
import unittest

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

    @staticmethod
    def _make_fake_result_set(rows, metadata=None):
        class _FakeResultSet:
            def __init__(self, row_items, result_metadata):
                self._rows = row_items
                self.metadata = result_metadata

            def __iter__(self):
                return iter(self._rows)

        return _FakeResultSet(rows, metadata)

    @staticmethod
    def _make_batch_snapshot(side_effect=None):
        batch_snapshot = mock.Mock()
        batch_snapshot.observability_options = {}
        batch_snapshot.process_query_batch.side_effect = side_effect
        return batch_snapshot

    def _call_with_timeout(self, func, timeout=5.0):
        outcome = {}

        def _runner():
            try:
                outcome["value"] = func()
            except BaseException as error:
                outcome["error"] = error

        worker = threading.Thread(target=_runner, daemon=True)
        worker.start()
        worker.join(timeout=timeout)
        if worker.is_alive():
            self.fail(f"Timed out after {timeout}s waiting for call to complete")
        if "error" in outcome:
            raise outcome["error"]
        return outcome.get("value")

    def test_next_after_eof_raises_stop_iteration_without_blocking(self):
        klass = self._get_target_class()
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", 6)]  # TypeCode.STRING
        )
        partition_rows = {
            "partition-1": [["Alice"], ["Bob"]],
            "partition-2": [["Charlie"]],
        }
        batch_snapshot = self._make_batch_snapshot(
            side_effect=lambda partition_id, lazy_decode=False: (
                self._make_fake_result_set(partition_rows[partition_id], metadata)
            )
        )

        merged = klass(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=2
        )
        rows = self._call_with_timeout(lambda: list(merged))

        self.assertEqual(sorted(rows), [["Alice"], ["Bob"], ["Charlie"]])
        self.assertEqual(self._call_with_timeout(lambda: merged.metadata), metadata)

        for _ in range(2):
            with self.assertRaises(StopIteration):
                self._call_with_timeout(lambda: next(merged))
        self.assertEqual(self._call_with_timeout(lambda: list(merged)), [])

    def test_single_empty_partition_with_default_parallelism(self):
        klass = self._get_target_class()
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", 6)]  # TypeCode.STRING
        )
        batch_snapshot = self._make_batch_snapshot(
            side_effect=lambda partition_id, lazy_decode=False: (
                self._make_fake_result_set([], metadata)
            )
        )

        merged = klass(batch_snapshot, ["partition-1"], max_parallelism=0)
        self.assertEqual(self._call_with_timeout(lambda: list(merged)), [])
        self.assertEqual(self._call_with_timeout(lambda: merged.metadata), metadata)
        with self.assertRaises(StopIteration):
            self._call_with_timeout(lambda: next(merged))
        self.assertEqual(self._call_with_timeout(lambda: list(merged)), [])

    def test_empty_partition_ids(self):
        klass = self._get_target_class()
        for max_parallelism in (0, 4):
            with self.subTest(max_parallelism=max_parallelism):
                batch_snapshot = self._make_batch_snapshot()
                merged = klass(batch_snapshot, [], max_parallelism=max_parallelism)

                batch_snapshot.process_query_batch.assert_not_called()
                self.assertIsNone(self._call_with_timeout(lambda: merged.metadata))
                self.assertEqual(self._call_with_timeout(lambda: list(merged)), [])
                for _ in range(2):
                    with self.assertRaises(StopIteration):
                        self._call_with_timeout(lambda: next(merged))

    def test_partition_exception_is_sticky(self):
        klass = self._get_target_class()
        metadata = self._make_result_set_metadata(
            [self._make_scalar_field("name", 6)]  # TypeCode.STRING
        )
        expected_error = RuntimeError("partition failed")

        def _process_partition(partition_id, lazy_decode=False):
            if partition_id == "partition-1":
                return self._make_fake_result_set([["Alice"]], metadata)
            raise expected_error

        batch_snapshot = self._make_batch_snapshot(side_effect=_process_partition)

        merged = klass(batch_snapshot, ["partition-2"], max_parallelism=1)
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, "partition failed") as context:
                self._call_with_timeout(lambda: next(merged))
            self.assertIs(context.exception, expected_error)
        self.assertIsNone(self._call_with_timeout(lambda: merged.metadata))

        merged_after_row = klass(
            batch_snapshot, ["partition-1", "partition-2"], max_parallelism=1
        )
        self.assertEqual(
            self._call_with_timeout(lambda: next(merged_after_row)), ["Alice"]
        )
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, "partition failed") as context:
                self._call_with_timeout(lambda: next(merged_after_row))
            self.assertIs(context.exception, expected_error)
        self.assertEqual(
            self._call_with_timeout(lambda: merged_after_row.metadata), metadata
        )
