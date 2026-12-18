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

    def test_PeekIterator_close_closes_streamed_result_set(self):
        from unittest import mock

        from google.cloud.spanner_dbapi.utils import PeekIterator
        from google.cloud.spanner_v1._helpers import _make_value_pb
        from google.cloud.spanner_v1.streamed import StreamedResultSet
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
        partials = [partial_1, partial_2]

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
        from google.cloud.spanner_dbapi.exceptions import InterfaceError

        with self.assertRaisesRegex(InterfaceError, "already closed"):
            next(peek_iterator)

    def test_StreamedManyResultSets_close_closes_all_sub_iterators(self):
        from unittest import mock

        from google.cloud.spanner_dbapi.utils import (
            PeekIterator,
            StreamedManyResultSets,
        )
        from google.cloud.spanner_v1._helpers import _make_value_pb
        from google.cloud.spanner_v1.streamed import StreamedResultSet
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

        def make_stream():
            partial_1 = PartialResultSet(metadata=metadata)
            partial_1.values.append(_make_value_pb(1))
            partial_2 = PartialResultSet(last=True)
            partial_2.values.append(_make_value_pb(2))
            partials = [partial_1, partial_2]
            result_set = StreamedResultSet(iter(partials))
            return result_set, PeekIterator(result_set)

        result_set_1, peek_1 = make_stream()
        result_set_2, peek_2 = make_stream()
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
        from google.cloud.spanner_dbapi.exceptions import InterfaceError

        with self.assertRaisesRegex(InterfaceError, "already closed"):
            next(many)
