# Copyright 2020 Google LLC All rights reserved.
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

import unittest


class TestUtils(unittest.TestCase):
    def test_PeekIterator(self):
        from google.cloud.spanner_dbapi.utils import PeekIterator

        cases = [
            ("list", [1, 2, 3, 4, 6, 7], [1, 2, 3, 4, 6, 7]),
            ("iter_from_list", iter([1, 2, 3, 4, 6, 7]), [1, 2, 3, 4, 6, 7]),
            ("tuple", ("a", 12, 0xFF), ["a", 12, 0xFF]),
            ("iter_from_tuple", iter(("a", 12, 0xFF)), ["a", 12, 0xFF]),
            ("no_args", (), []),
        ]

        for name, data_in, expected in cases:
            with self.subTest(name=name):
                pitr = PeekIterator(data_in)
                actual = list(pitr)
                self.assertEqual(actual, expected)

    def test_peekIterator_list_rows_converted_to_tuples(self):
        from google.cloud.spanner_dbapi.utils import PeekIterator

        # Cloud Spanner returns results in lists e.g. [result].
        # PeekIterator is used by BaseCursor in its fetch* methods.
        # This test ensures that anything passed into PeekIterator
        # will be returned as a tuple.
        pit = PeekIterator([["a"], ["b"], ["c"], ["d"], ["e"]])
        got = list(pit)
        want = [("a",), ("b",), ("c",), ("d",), ("e",)]
        self.assertEqual(got, want, "Rows of type list must be returned as tuples")

        seventeen = PeekIterator([[17]])
        self.assertEqual(list(seventeen), [(17,)])

        pit = PeekIterator([["%", "%d"]])
        self.assertEqual(next(pit), ("%", "%d"))

        pit = PeekIterator([("Clark", "Kent")])
        self.assertEqual(next(pit), ("Clark", "Kent"))

    def test_peekIterator_nonlist_rows_unconverted(self):
        from google.cloud.spanner_dbapi.utils import PeekIterator

        pi = PeekIterator(["a", "b", "c", "d", "e"])
        got = list(pi)
        want = ["a", "b", "c", "d", "e"]
        self.assertEqual(got, want, "Values should be returned unchanged")

    def test_StreamedManyResultSets(self):
        from google.cloud.spanner_dbapi.utils import StreamedManyResultSets

        cases = [
            ("iter_from_list", iter([1, 2, 3, 4, 6, 7]), [1, 2, 3, 4, 6, 7]),
            ("iter_from_tuple", iter(("a", 12, 0xFF)), ["a", 12, 0xFF]),
        ]

        for name, data_in, expected in cases:
            with self.subTest(name=name):
                stream_result = StreamedManyResultSets()
                stream_result._iterators.append(data_in)
                actual = list(stream_result)
                self.assertEqual(actual, expected)

    def test_BufferedIterator(self):
        from google.cloud.spanner_dbapi.utils import BufferedIterator

        cases = [
            ("list_of_lists", [["a", 1], ["b", 2]], [("a", 1), ("b", 2)]),
            ("iter_of_lists", iter([["a", 1], ["b", 2]]), [("a", 1), ("b", 2)]),
            ("list_of_tuples", [("a", 1), ("b", 2)], [("a", 1), ("b", 2)]),
            ("iter_of_tuples", iter([("a", 1), ("b", 2)]), [("a", 1), ("b", 2)]),
            ("empty_list", [], []),
            ("empty_tuple", (), []),
            ("none_source", None, []),
        ]

        for name, data_in, expected in cases:
            with self.subTest(name=name):
                bitr = BufferedIterator(data_in)
                self.assertEqual(len(bitr), len(expected))
                actual = list(bitr)
                self.assertEqual(actual, expected)
                with self.assertRaises(StopIteration):
                    next(bitr)

    def test_BufferedIterator_eagerly_drains_stream(self):
        from google.cloud.spanner_dbapi.utils import BufferedIterator

        drained = False

        def generator():
            nonlocal drained
            yield ["first", 1]
            yield ["second", 2]
            drained = True

        bitr = BufferedIterator(generator())
        # The generator must be completely drained during __init__
        self.assertTrue(drained)
        self.assertEqual(len(bitr), 2)
        self.assertEqual(next(bitr), ("first", 1))
        self.assertEqual(next(bitr), ("second", 2))
        with self.assertRaises(StopIteration):
            next(bitr)

    @staticmethod
    def _make_two_row_partials():
        from google.cloud.spanner_v1._helpers import _make_value_pb
        from google.cloud.spanner_v1.types.result_set import (
            PartialResultSet,
            ResultSetMetadata,
        )
        from google.cloud.spanner_v1.types.type import StructType, Type, TypeCode

        metadata = ResultSetMetadata(
            row_type=StructType(
                fields=[StructType.Field(name="id", type_=Type(code=TypeCode.INT64))]
            )
        )
        partial_1 = PartialResultSet(metadata=metadata)
        partial_1.values.append(_make_value_pb(1))
        partial_2 = PartialResultSet(last=True)
        partial_2.values.append(_make_value_pb(2))
        return [partial_1, partial_2]

    def test_PeekIterator_close_closes_streamed_result_set(self):
        from unittest import mock

        from google.cloud.spanner_dbapi.exceptions import InterfaceError
        from google.cloud.spanner_dbapi.utils import PeekIterator
        from google.cloud.spanner_v1.streamed import StreamedResultSet

        partials = self._make_two_row_partials()

        class _ClosableResponses:
            def __init__(self, items):
                self._iter = iter(items)
                self.close = mock.Mock()

            def __iter__(self):
                return self

            def __next__(self):
                return next(self._iter)

        responses = _ClosableResponses(partials)
        result_set = StreamedResultSet(responses)
        peek_iterator = PeekIterator(result_set)

        self.assertFalse(result_set._closed)
        self.assertEqual(next(peek_iterator), (1,))
        self.assertFalse(result_set._closed)

        peek_iterator.close()
        self.assertTrue(result_set._closed)
        responses.close.assert_called_once_with()

        # Idempotent close; reading after close raises InterfaceError rather
        # than silently returning EOF.
        peek_iterator.close()
        responses.close.assert_called_once_with()
        with self.assertRaisesRegex(InterfaceError, "already closed"):
            next(peek_iterator)

    def test_StreamedManyResultSets_close_closes_all_sub_iterators(self):
        from unittest import mock

        from google.cloud.spanner_dbapi.exceptions import InterfaceError
        from google.cloud.spanner_dbapi.utils import (
            PeekIterator,
            StreamedManyResultSets,
        )
        from google.cloud.spanner_v1.streamed import StreamedResultSet

        result_set_1 = StreamedResultSet(iter(self._make_two_row_partials()))
        peek_1 = PeekIterator(result_set_1)
        result_set_2 = StreamedResultSet(iter(self._make_two_row_partials()))
        peek_2 = PeekIterator(result_set_2)
        failing_iterator = mock.Mock()
        failing_iterator.close.side_effect = RuntimeError("close failed")

        many = StreamedManyResultSets()
        many.add_iter(peek_1)
        many.add_iter(failing_iterator)
        many.add_iter(peek_2)

        with self.assertLogs(
            "google.cloud.spanner_dbapi.utils", level="WARNING"
        ) as logs:
            many.close()

        self.assertTrue(result_set_1._closed)
        self.assertTrue(result_set_2._closed)
        self.assertIn("Failed to close iterator: close failed", logs.output[0])

        # Idempotent close; reading after close raises InterfaceError rather
        # than silently returning EOF.
        many.close()
        with self.assertRaisesRegex(InterfaceError, "already closed"):
            next(many)

    def test_extract_row_count_exact(self):
        from types import SimpleNamespace
        from unittest import mock

        from google.cloud.spanner_dbapi.utils import _extract_row_count_exact
        from google.cloud.spanner_v1.types.result_set import ResultSetStats

        self.assertIsNone(_extract_row_count_exact(None))
        self.assertIsNone(_extract_row_count_exact(SimpleNamespace(stats=None)))
        self.assertIsNone(_extract_row_count_exact(mock.Mock()))
        self.assertIsNone(
            _extract_row_count_exact(SimpleNamespace(stats={"row_count_exact": 5}))
        )
        self.assertIsNone(
            _extract_row_count_exact(SimpleNamespace(stats=ResultSetStats()))
        )
        self.assertIsNone(
            _extract_row_count_exact(
                SimpleNamespace(stats=ResultSetStats(row_count_lower_bound=5))
            )
        )
        self.assertEqual(
            _extract_row_count_exact(
                SimpleNamespace(stats=ResultSetStats(row_count_exact=0))
            ),
            0,
        )
        self.assertEqual(
            _extract_row_count_exact(
                SimpleNamespace(stats=ResultSetStats(row_count_exact=7))
            ),
            7,
        )

    @staticmethod
    def _make_int64_metadata():
        from google.cloud.spanner_v1.types.result_set import ResultSetMetadata
        from google.cloud.spanner_v1.types.type import StructType, Type, TypeCode

        return ResultSetMetadata(
            row_type=StructType(
                fields=[StructType.Field(name="id", type_=Type(code=TypeCode.INT64))]
            )
        )

    def test_PeekIterator_row_count_exact_plain_and_empty_stream(self):
        import gc
        import weakref

        from google.cloud.spanner_dbapi.utils import PeekIterator
        from google.cloud.spanner_v1.streamed import StreamedResultSet
        from google.cloud.spanner_v1.types.result_set import (
            PartialResultSet,
            ResultSetStats,
        )

        # Plain iterable leaves row_count_exact None.
        plain_peek = PeekIterator([1, 2])
        self.assertIsNone(plain_peek.row_count_exact)

        # Empty stream (0-row DML RETURNING) captures 0 in __init__ and releases source.
        empty_partial = PartialResultSet(
            metadata=self._make_int64_metadata(),
            stats=ResultSetStats(row_count_exact=0),
            last=True,
        )
        empty_result_set = StreamedResultSet(iter([empty_partial]))
        empty_ref = weakref.ref(empty_result_set)
        empty_peek = PeekIterator(empty_result_set)
        del empty_result_set
        gc.collect()
        self.assertIsNone(empty_ref())
        self.assertEqual(empty_peek.row_count_exact, 0)

        # Empty custom closeable iterator is closed in __init__.
        class _EmptyCloseableIterator:
            def __init__(self):
                self.close_count = 0

            def __iter__(self):
                return self

            def __next__(self):
                raise StopIteration

            def close(self):
                self.close_count += 1

        empty_custom = _EmptyCloseableIterator()
        PeekIterator(empty_custom)
        self.assertEqual(empty_custom.close_count, 1)

    def test_PeekIterator_row_count_exact_single_chunk_and_close(self):
        import gc
        import weakref

        from google.cloud.spanner_dbapi.utils import PeekIterator
        from google.cloud.spanner_v1._helpers import _make_value_pb
        from google.cloud.spanner_v1.streamed import StreamedResultSet
        from google.cloud.spanner_v1.types.result_set import (
            PartialResultSet,
            ResultSetStats,
        )

        single_partial = PartialResultSet(
            metadata=self._make_int64_metadata(),
            stats=ResultSetStats(row_count_exact=1),
            last=True,
        )
        single_partial.values.append(_make_value_pb(1))
        single_result_set = StreamedResultSet(iter([single_partial]))
        single_ref = weakref.ref(single_result_set)
        single_peek = PeekIterator(single_result_set)
        del single_result_set

        self.assertEqual(single_peek.row_count_exact, 1)
        single_peek.close()
        gc.collect()
        self.assertIsNone(single_ref())
        self.assertEqual(single_peek.row_count_exact, 1)
        single_peek.close()
        self.assertEqual(single_peek.row_count_exact, 1)

    def test_PeekIterator_row_count_exact_multi_chunk_and_trailing_stats_eof(self):
        import gc
        import weakref

        from google.cloud.spanner_dbapi.utils import PeekIterator
        from google.cloud.spanner_v1._helpers import _make_value_pb
        from google.cloud.spanner_v1.streamed import StreamedResultSet
        from google.cloud.spanner_v1.types.result_set import (
            PartialResultSet,
            ResultSetStats,
        )

        metadata = self._make_int64_metadata()
        chunk_1 = PartialResultSet(metadata=metadata)
        chunk_1.values.append(_make_value_pb(1))
        chunk_2 = PartialResultSet(stats=ResultSetStats(row_count_exact=2), last=True)
        chunk_2.values.append(_make_value_pb(2))
        multi_result_set = StreamedResultSet(iter([chunk_1, chunk_2]))
        multi_ref = weakref.ref(multi_result_set)
        multi_peek = PeekIterator(multi_result_set)
        del multi_result_set

        self.assertIsNone(multi_peek.row_count_exact)
        self.assertEqual(next(multi_peek), (1,))
        self.assertIsNone(multi_peek.row_count_exact)
        self.assertEqual(next(multi_peek), (2,))
        self.assertEqual(multi_peek.row_count_exact, 2)
        with self.assertRaises(StopIteration):
            next(multi_peek)
        gc.collect()
        self.assertIsNone(multi_ref())
        self.assertEqual(multi_peek.row_count_exact, 2)
        multi_peek.close()
        self.assertEqual(multi_peek.row_count_exact, 2)

        # Trailing empty stats chunk captures stats on StopIteration.
        trailing_1 = PartialResultSet(metadata=metadata)
        trailing_1.values.append(_make_value_pb(1))
        trailing_2 = PartialResultSet(
            stats=ResultSetStats(row_count_exact=1), last=True
        )
        trailing_peek = PeekIterator(StreamedResultSet(iter([trailing_1, trailing_2])))
        self.assertEqual(next(trailing_peek), (1,))
        self.assertIsNone(trailing_peek.row_count_exact)
        with self.assertRaises(StopIteration):
            next(trailing_peek)
        self.assertEqual(trailing_peek.row_count_exact, 1)

    def test_PeekIterator_close_snapshots_unaccessed_multi_chunk_stats(self):
        import gc
        import weakref

        from google.cloud.spanner_dbapi.utils import PeekIterator
        from google.cloud.spanner_v1._helpers import _make_value_pb
        from google.cloud.spanner_v1.streamed import StreamedResultSet
        from google.cloud.spanner_v1.types.result_set import (
            PartialResultSet,
            ResultSetStats,
        )

        chunk_1 = PartialResultSet(metadata=self._make_int64_metadata())
        chunk_1.values.append(_make_value_pb(1))
        chunk_2 = PartialResultSet(stats=ResultSetStats(row_count_exact=2), last=True)
        chunk_2.values.append(_make_value_pb(2))
        late_result_set = StreamedResultSet(iter([chunk_1, chunk_2]))
        late_ref = weakref.ref(late_result_set)
        late_peek = PeekIterator(late_result_set)
        del late_result_set

        self.assertEqual(next(late_peek), (1,))
        self.assertEqual(next(late_peek), (2,))
        late_peek.close()
        gc.collect()
        self.assertIsNone(late_ref())
        self.assertEqual(late_peek.row_count_exact, 2)
        late_peek.close()
        self.assertEqual(late_peek.row_count_exact, 2)

    def test_PeekIterator_eof_closes_and_releases_custom_iterator(self):
        import gc
        import weakref

        from google.cloud.spanner_dbapi.utils import PeekIterator

        close_calls = []

        class _CustomIterator:
            def __init__(self):
                self._yielded = False

            def __iter__(self):
                return self

            def __next__(self):
                if not self._yielded:
                    self._yielded = True
                    return (1,)
                raise StopIteration

            def close(self):
                close_calls.append(True)

        custom_iterator = _CustomIterator()
        custom_ref = weakref.ref(custom_iterator)
        custom_peek = PeekIterator(custom_iterator)
        del custom_iterator

        self.assertEqual(next(custom_peek), (1,))
        self.assertEqual(close_calls, [])
        with self.assertRaises(StopIteration):
            next(custom_peek)
        gc.collect()
        self.assertIsNone(custom_ref())
        self.assertEqual(len(close_calls), 1)

        with self.assertRaises(StopIteration):
            next(custom_peek)
        custom_peek.close()
        self.assertEqual(len(close_calls), 1)
