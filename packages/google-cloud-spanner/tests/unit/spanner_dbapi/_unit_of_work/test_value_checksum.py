# Copyright 2026 Google LLC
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

import math
import struct
import unittest
from unittest import mock

from google.protobuf.struct_pb2 import NULL_VALUE, ListValue, Struct, Value

from google.cloud.spanner_dbapi._unit_of_work import ValueChecksumHasher, value_checksum
from google.cloud.spanner_dbapi.utils import PeekIterator
from google.cloud.spanner_v1.streamed import StreamedResultSet
from google.cloud.spanner_v1.types import (
    ResultSetMetadata,
    StructType,
    Type,
    TypeAnnotationCode,
    TypeCode,
)
from google.cloud.spanner_v1.types.result_set import PartialResultSet


def _make_struct_type(*fields):
    return StructType(
        fields=[
            StructType.Field(name=name, type_=field_type) for name, field_type in fields
        ]
    )


def _array_type(element_type):
    return Type(code=TypeCode.ARRAY, array_element_type=element_type)


def _struct_field_type(*fields):
    return Type(code=TypeCode.STRUCT, struct_type=_make_struct_type(*fields))


def _hash_single_row(*values, row_type=None):
    hasher = ValueChecksumHasher(row_type=row_type)
    hasher.update_row(list(values))
    return hasher.digest()


def _hash_stream(chunks, *, decode=False):
    result_set = StreamedResultSet(iter(chunks), lazy_decode=True)
    hasher = ValueChecksumHasher()
    row_type_hashed = False
    decoded_rows = []
    for row in result_set:
        if not row_type_hashed:
            hasher.update_row_type(result_set.metadata.row_type)
            row_type_hashed = True
        hasher.update_row(row)
        if decode:
            decoded_rows.append(result_set.decode_row(row))
    if not row_type_hashed and result_set.metadata is not None:
        hasher.update_row_type(result_set.metadata.row_type)
    if decode:
        return hasher, decoded_rows
    return hasher


def _make_partial_result_set(values, *, metadata=None, chunked_value=False, last=False):
    partial_protobuf = PartialResultSet.pb()(
        metadata=ResultSetMetadata.pb(metadata) if metadata is not None else None,
        values=values,
        chunked_value=chunked_value,
        last=last,
    )
    return PartialResultSet.wrap(partial_protobuf)


class TestValueChecksumHasher(unittest.TestCase):
    def test_initial_state_and_unhashable(self):
        first = ValueChecksumHasher()
        second = ValueChecksumHasher()

        self.assertEqual(first.row_count, 0)
        self.assertEqual(len(first.digest()), 32)
        self.assertEqual(first, second)

        with self.assertRaisesRegex(TypeError, "unhashable"):
            hash(first)

    def test_repr_includes_row_count_and_digest_prefix(self):
        hasher = ValueChecksumHasher()
        initial_repr = repr(hasher)
        self.assertIn("ValueChecksumHasher(", initial_repr)
        self.assertIn("row_count=0", initial_repr)
        self.assertIn(f"digest='{hasher.digest().hex()[:16]}'", initial_repr)

        hasher.update_row([Value(string_value="alpha")])
        updated_repr = repr(hasher)
        self.assertIn("row_count=1", updated_repr)
        self.assertIn(f"digest='{hasher.digest().hex()[:16]}'", updated_repr)

    def test_equality_semantics(self):
        first = ValueChecksumHasher()
        first.update_row([Value(string_value="alpha"), Value(number_value=1.5)])

        same = ValueChecksumHasher()
        same.update_row([Value(string_value="alpha"), Value(number_value=1.5)])

        different_value = ValueChecksumHasher()
        different_value.update_row(
            [Value(string_value="beta"), Value(number_value=1.5)]
        )

        different_row_count = ValueChecksumHasher()
        different_row_count.update_row(
            [Value(string_value="alpha"), Value(number_value=1.5)]
        )
        different_row_count.update_row([Value(bool_value=True)])

        self.assertEqual(first, first)
        self.assertEqual(first, same)
        self.assertNotEqual(first, different_value)
        self.assertNotEqual(first, different_row_count)

        for non_hasher in (None, first.digest(), object()):
            with self.subTest(non_hasher=non_hasher):
                self.assertIs(first.__eq__(non_hasher), NotImplemented)
                self.assertNotEqual(first, non_hasher)

    def test_digest_is_non_destructive(self):
        hasher = ValueChecksumHasher()
        hasher.update_row([Value(string_value="alpha")])
        mid_digest = hasher.digest()

        self.assertEqual(hasher.digest(), mid_digest)
        hasher.update_row([Value(string_value="beta")])

        reference = ValueChecksumHasher()
        reference.update_row([Value(string_value="alpha")])
        reference.update_row([Value(string_value="beta")])

        self.assertEqual(hasher, reference)

    def test_constructor_row_type_matches_explicit_update_row_type(self):
        schema = _make_struct_type(
            ("id", Type(code=TypeCode.INT64)),
            ("name", Type(code=TypeCode.STRING)),
        )
        from_constructor = ValueChecksumHasher(row_type=schema)
        from_method = ValueChecksumHasher()
        from_method.update_row_type(schema)

        self.assertEqual(from_constructor, from_method)

    def test_row_type_and_row_domain_separation(self):
        empty_schema = ValueChecksumHasher(row_type=StructType())
        empty_row = ValueChecksumHasher()
        empty_row.update_row([])
        self.assertNotEqual(empty_schema.digest(), empty_row.digest())

        schema_first = ValueChecksumHasher()
        schema_first.update_row_type(StructType())
        schema_first.update_row([])

        row_first = ValueChecksumHasher()
        row_first.update_row([])
        row_first.update_row_type(StructType())
        self.assertEqual(schema_first.row_count, 1)
        self.assertEqual(row_first.row_count, 1)
        self.assertNotEqual(schema_first, row_first)

    def test_row_order_sensitivity(self):
        row_a = [Value(string_value="alpha")]
        row_b = [Value(string_value="beta")]
        forward = ValueChecksumHasher()
        forward.update_row(row_a)
        forward.update_row(row_b)

        reversed_rows = ValueChecksumHasher()
        reversed_rows.update_row(row_b)
        reversed_rows.update_row(row_a)
        self.assertNotEqual(forward, reversed_rows)

    def test_sequential_segments_preserve_boundaries(self):
        first_schema = _make_struct_type(("id", Type(code=TypeCode.INT64)))
        second_schema = _make_struct_type(("name", Type(code=TypeCode.STRING)))
        first_row = [Value(string_value="1")]
        second_row = [Value(string_value="alice")]

        interleaved_a = ValueChecksumHasher()
        interleaved_a.update_row_type(first_schema)
        interleaved_a.update_row(first_row)
        interleaved_a.update_row_type(second_schema)
        interleaved_a.update_row(second_row)

        interleaved_b = ValueChecksumHasher()
        interleaved_b.update_row_type(first_schema)
        interleaved_b.update_row(first_row)
        interleaved_b.update_row_type(second_schema)
        interleaved_b.update_row(second_row)

        schemas_first = ValueChecksumHasher()
        schemas_first.update_row_type(first_schema)
        schemas_first.update_row_type(second_schema)
        schemas_first.update_row(first_row)
        schemas_first.update_row(second_row)

        rows_before_second_schema = ValueChecksumHasher()
        rows_before_second_schema.update_row_type(first_schema)
        rows_before_second_schema.update_row(first_row)
        rows_before_second_schema.update_row(second_row)
        rows_before_second_schema.update_row_type(second_schema)

        self.assertEqual(interleaved_a, interleaved_b)
        self.assertEqual(interleaved_a.row_count, 2)
        self.assertNotEqual(interleaved_a, schemas_first)
        self.assertNotEqual(interleaved_a, rows_before_second_schema)

    def test_nan_canonicalization(self):
        nan_positive = math.nan
        nan_negative = math.copysign(math.nan, -1.0)
        nan_payload = struct.unpack(">d", b"\x7f\xf8\x00\x00\x00\x00\x00\x2a")[0]

        positive_digest = _hash_single_row(Value(number_value=nan_positive))
        self.assertEqual(
            positive_digest, _hash_single_row(Value(number_value=nan_negative))
        )
        self.assertEqual(
            positive_digest, _hash_single_row(Value(number_value=nan_payload))
        )
        self.assertNotEqual(
            positive_digest, _hash_single_row(Value(string_value="NaN"))
        )
        self.assertNotEqual(
            positive_digest, _hash_single_row(Value(number_value=float("inf")))
        )
        self.assertNotEqual(
            positive_digest, _hash_single_row(Value(number_value=float("-inf")))
        )

    def test_all_value_kinds_and_wire_precisions_distinct(self):
        distinct_values = [
            Value(),
            Value(null_value=NULL_VALUE),
            Value(number_value=0.0),
            Value(number_value=-0.0),
            Value(number_value=1.0),
            Value(number_value=1.0 + 1e-12),
            Value(number_value=float("inf")),
            Value(number_value=float("-inf")),
            Value(number_value=math.nan),
            Value(string_value=""),
            Value(string_value="1"),
            Value(string_value="true"),
            Value(string_value="NaN"),
            Value(string_value="Infinity"),
            Value(string_value="-Infinity"),
            Value(string_value="m" * 300),
            Value(string_value="héllo \U0001f680"),
            Value(string_value="a\x00b\x03c"),
            Value(string_value="2026-01-02T03:04:05.123456789Z"),
            Value(string_value="2026-01-02T03:04:05.123456788Z"),
            Value(string_value="12345678901234567890123456789.123456789"),
            Value(bool_value=False),
            Value(bool_value=True),
            Value(list_value=ListValue()),
            Value(
                list_value=ListValue(
                    values=[
                        Value(null_value=NULL_VALUE),
                        Value(number_value=2.0),
                        Value(string_value="item"),
                        Value(bool_value=True),
                        Value(
                            list_value=ListValue(values=[Value(string_value="nested")])
                        ),
                    ]
                )
            ),
            Value(struct_value=Struct()),
            Value(
                struct_value=Struct(
                    fields={
                        "": Value(string_value="empty-key"),
                        "beta": Value(number_value=2.0),
                        "alpha": Value(
                            struct_value=Struct(
                                fields={"inner": Value(string_value="yes")}
                            )
                        ),
                    }
                )
            ),
        ]
        seen: dict[bytes, Value] = {}
        for value in distinct_values:
            digest = _hash_single_row(value)
            self.assertNotIn(
                digest,
                seen,
                f"Checksum collision between {seen.get(digest)!r} and {value!r}",
            )
            seen[digest] = value

    def test_zero_payload_value_tags_are_written(self):
        zero_payload_values = (
            ("unset", Value()),
            ("null", Value(null_value=NULL_VALUE)),
            ("bool_false", Value(bool_value=False)),
            ("bool_true", Value(bool_value=True)),
        )
        marker = Value(string_value="x")
        for label, value in zero_payload_values:
            with self.subTest(label=label):
                self.assertNotEqual(
                    _hash_single_row(value, marker),
                    _hash_single_row(marker, value),
                )

    def test_hashing_does_not_mutate_input_protobufs(self):
        values = [
            Value(),
            Value(null_value=NULL_VALUE),
            Value(number_value=1.5),
            Value(string_value="alpha"),
            Value(bool_value=True),
            Value(list_value=ListValue(values=[Value(number_value=2.0)])),
            Value(struct_value=Struct(fields={"k": Value(string_value="v")})),
        ]
        wrapper_schema = _make_struct_type(
            ("id", Type(code=TypeCode.INT64)),
            ("tags", _array_type(Type(code=TypeCode.STRING))),
            ("details", _struct_field_type(("flag", Type(code=TypeCode.BOOL)))),
            ("genre", Type(code=TypeCode.ENUM, proto_type_fqn="examples.Genre")),
        )
        raw_schema = StructType.pb(wrapper_schema)

        before_values = [
            value.SerializeToString(deterministic=True) for value in values
        ]
        before_schema = raw_schema.SerializeToString(deterministic=True)

        wrapper_hasher = ValueChecksumHasher(row_type=wrapper_schema)
        wrapper_hasher.update_row(values)

        raw_hasher = ValueChecksumHasher(row_type=raw_schema)
        raw_hasher.update_row(values)

        after_values = [value.SerializeToString(deterministic=True) for value in values]
        after_schema = raw_schema.SerializeToString(deterministic=True)

        self.assertEqual(wrapper_hasher, raw_hasher)
        self.assertEqual(before_values, after_values)
        self.assertEqual(before_schema, after_schema)

    def test_struct_field_order_is_deterministic(self):
        first_struct = Value()
        for index in range(25):
            first_struct.struct_value.fields[f"key_{index}"].string_value = str(index)

        second_struct = Value()
        for index in reversed(range(25)):
            second_struct.struct_value.fields[f"key_{index}"].string_value = str(index)

        self.assertEqual(
            _hash_single_row(first_struct),
            _hash_single_row(second_struct),
        )

    def test_list_value_element_content_and_order(self):
        pairs = [
            (
                "element_value_changed",
                Value(
                    list_value=ListValue(
                        values=[Value(string_value="a"), Value(string_value="b")]
                    )
                ),
                Value(
                    list_value=ListValue(
                        values=[Value(string_value="a"), Value(string_value="c")]
                    )
                ),
            ),
            (
                "element_order_changed",
                Value(
                    list_value=ListValue(
                        values=[Value(string_value="a"), Value(string_value="b")]
                    )
                ),
                Value(
                    list_value=ListValue(
                        values=[Value(string_value="b"), Value(string_value="a")]
                    )
                ),
            ),
            (
                "null_vs_empty_string_element",
                Value(list_value=ListValue(values=[Value(null_value=NULL_VALUE)])),
                Value(list_value=ListValue(values=[Value(string_value="")])),
            ),
        ]
        for label, left, right in pairs:
            with self.subTest(label=label):
                self.assertNotEqual(_hash_single_row(left), _hash_single_row(right))

    def test_string_header_cache_boundary_and_uncached_framing(self):
        self.assertNotEqual(
            _hash_single_row(Value(string_value="a" * 255)),
            _hash_single_row(Value(string_value="a" * 256)),
        )
        # Multi-byte UTF-8 exercises character-count indexing above 255 bytes.
        self.assertNotEqual(
            _hash_single_row(Value(string_value="é" * 255)),
            _hash_single_row(Value(string_value="é" * 256)),
        )

        # Uncached strings (>= 256) with embedded tag shift across columns.
        prefix = "a" * 256
        middle = "b" * 256
        suffix = "c" * 256
        self.assertNotEqual(
            _hash_single_row(
                Value(string_value=prefix + "\x03" + middle),
                Value(string_value=suffix),
            ),
            _hash_single_row(
                Value(string_value=prefix),
                Value(string_value=middle + "\x03" + suffix),
            ),
        )

    def test_list_header_cache_boundary_and_uncached_framing(self):
        list_255 = [Value(string_value="x")] * 255
        list_256 = [Value(string_value="x")] * 256
        self.assertNotEqual(
            _hash_single_row(Value(list_value=ListValue(values=list_255))),
            _hash_single_row(Value(list_value=ListValue(values=list_256))),
        )

        # Uncached nested lists (>= 256 elements) keep distinct length framing.
        inner_256 = [Value(string_value="x")] * 256
        uncached_nested_flat = Value(
            list_value=ListValue(
                values=list_255
                + [
                    Value(list_value=ListValue(values=inner_256)),
                    Value(string_value="y"),
                ]
            )
        )
        uncached_nested_single = Value(
            list_value=ListValue(
                values=list_255
                + [
                    Value(
                        list_value=ListValue(
                            values=inner_256 + [Value(string_value="y")]
                        )
                    )
                ]
            )
        )
        self.assertNotEqual(
            _hash_single_row(uncached_nested_flat),
            _hash_single_row(uncached_nested_single),
        )

        wide_elements_a = [Value(string_value=str(index)) for index in range(260)]
        wide_elements_b = list(wide_elements_a)
        wide_elements_b[-1] = Value(string_value="changed")
        self.assertNotEqual(
            _hash_single_row(Value(list_value=ListValue(values=wide_elements_a))),
            _hash_single_row(Value(list_value=ListValue(values=wide_elements_b))),
        )

    def test_row_header_cache_boundary_and_uncached_framing(self):
        row_255 = [Value(string_value="x")] * 255
        row_256 = [Value(string_value="x")] * 256
        self.assertNotEqual(_hash_single_row(*row_255), _hash_single_row(*row_256))

        wide_columns_a = [Value(string_value=str(index)) for index in range(260)]
        wide_columns_b = list(wide_columns_a)
        wide_columns_b[-1] = Value(string_value="changed")
        self.assertNotEqual(
            _hash_single_row(*wide_columns_a), _hash_single_row(*wide_columns_b)
        )

        rows_left = ValueChecksumHasher()
        rows_left.update_row([Value(string_value="x")] * 256)
        rows_left.update_row([Value(string_value="x")] * 2)

        rows_right = ValueChecksumHasher()
        rows_right.update_row([Value(string_value="x")] * 257)
        rows_right.update_row([Value(string_value="x")] * 1)
        self.assertNotEqual(rows_left, rows_right)

    def test_uncached_string_and_list_tags_are_distinct(self):
        # String header and list header share the same length (256) and payload bytes
        # (256 * b"\x05"); only the outer type tag separates them.
        string_256 = Value(string_value="\x05" * 256)
        list_256_trues = Value(
            list_value=ListValue(values=[Value(bool_value=True)] * 256)
        )
        self.assertNotEqual(
            _hash_single_row(string_256),
            _hash_single_row(list_256_trues),
        )

    def test_struct_value_key_and_value_mutations(self):
        same_key_different_value_a = Value(
            struct_value=Struct(fields={"a": Value(string_value="1")})
        )
        same_key_different_value_b = Value(
            struct_value=Struct(fields={"a": Value(string_value="2")})
        )
        different_key_same_value_b = Value(
            struct_value=Struct(fields={"b": Value(string_value="1")})
        )
        self.assertNotEqual(
            _hash_single_row(same_key_different_value_a),
            _hash_single_row(same_key_different_value_b),
        )
        self.assertNotEqual(
            _hash_single_row(same_key_different_value_a),
            _hash_single_row(different_key_same_value_b),
        )

        # Check struct field names >= _HEADER_CACHE_SIZE (256) and <= chunk size.
        long_key_a = Value(
            struct_value=Struct(fields={"k" * 300: Value(number_value=1.0)})
        )
        long_key_b = Value(
            struct_value=Struct(fields={"k" * 299 + "x": Value(number_value=1.0)})
        )
        self.assertNotEqual(_hash_single_row(long_key_a), _hash_single_row(long_key_b))

    def test_string_length_framing_prevents_collision(self):
        # Same column count and tags, differing only where the string length boundary falls.
        self.assertNotEqual(
            _hash_single_row(Value(string_value="a\x03b"), Value(string_value="c")),
            _hash_single_row(Value(string_value="a"), Value(string_value="b\x03c")),
        )
        self.assertNotEqual(
            _hash_single_row(Value(string_value="ab"), Value(string_value="c")),
            _hash_single_row(Value(string_value="a"), Value(string_value="bc")),
        )

    def test_list_length_framing_prevents_collision(self):
        # Same column count and identical tag stream if list lengths were omitted:
        # [LIST(2), LIST(0), STRING("a")] vs [LIST(1), LIST(1), STRING("a")].
        empty_and_item = Value(
            list_value=ListValue(
                values=[Value(list_value=ListValue()), Value(string_value="a")]
            )
        )
        nested_item = Value(
            list_value=ListValue(
                values=[Value(list_value=ListValue(values=[Value(string_value="a")]))]
            )
        )
        nested_empty = Value(
            list_value=ListValue(values=[Value(list_value=ListValue())])
        )
        self.assertNotEqual(
            _hash_single_row(empty_and_item), _hash_single_row(nested_item)
        )
        self.assertNotEqual(
            _hash_single_row(nested_empty),
            _hash_single_row(Value(list_value=ListValue())),
        )

    def test_struct_length_framing_prevents_collision(self):
        # Same tag stream if struct lengths were omitted:
        # STRUCT(2) {"a": STRUCT(0), "b": "c"} vs STRUCT(1) {"a": STRUCT(1) {"b": "c"}}.
        flat_pair = Value(
            struct_value=Struct(
                fields={
                    "a": Value(struct_value=Struct()),
                    "b": Value(string_value="c"),
                }
            )
        )
        nested_struct = Value(
            struct_value=Struct(
                fields={
                    "a": Value(
                        struct_value=Struct(fields={"b": Value(string_value="c")})
                    )
                }
            )
        )
        struct_ab_c = Value(struct_value=Struct(fields={"ab": Value(string_value="c")}))
        struct_a_bc = Value(struct_value=Struct(fields={"a": Value(string_value="bc")}))
        struct_a_1 = Value(struct_value=Struct(fields={"a": Value(string_value="1")}))
        list_a_1 = Value(
            list_value=ListValue(
                values=[Value(string_value="a"), Value(string_value="1")]
            )
        )

        self.assertNotEqual(
            _hash_single_row(flat_pair), _hash_single_row(nested_struct)
        )
        self.assertNotEqual(
            _hash_single_row(struct_ab_c), _hash_single_row(struct_a_bc)
        )
        self.assertNotEqual(_hash_single_row(struct_a_1), _hash_single_row(list_a_1))

    def test_row_length_framing_prevents_collision(self):
        # Same row count (2 rows) and identical Value sequence across both hashers.
        left = ValueChecksumHasher()
        left.update_row([Value(string_value="a"), Value(string_value="b")])
        left.update_row([Value(string_value="c")])

        right = ValueChecksumHasher()
        right.update_row([Value(string_value="a")])
        right.update_row([Value(string_value="b"), Value(string_value="c")])

        self.assertNotEqual(left, right)

        zero_rows = ValueChecksumHasher()
        one_empty_row = ValueChecksumHasher()
        one_empty_row.update_row([])
        two_empty_rows = ValueChecksumHasher()
        two_empty_rows.update_row([])
        two_empty_rows.update_row([])

        self.assertEqual(
            len({zero_rows.digest(), one_empty_row.digest(), two_empty_rows.digest()}),
            3,
        )

    def test_large_chunked_string_detects_single_character_mutations(self):
        base_length = value_checksum._STRING_CHUNK_SIZE * 2 + 17
        # Include multi-byte UTF-8 characters spanning the default chunk boundary.
        prefix = "a" * (value_checksum._STRING_CHUNK_SIZE - 2)
        boundary = "\U0001f680é€"
        suffix = "z" * (base_length - len(prefix) - len(boundary))
        large_text = prefix + boundary + suffix

        expected_digest = _hash_single_row(Value(string_value=large_text))
        mutated_start = "X" + large_text[1:]
        mutated_middle = (
            large_text[: value_checksum._STRING_CHUNK_SIZE]
            + "X"
            + large_text[value_checksum._STRING_CHUNK_SIZE + 1 :]
        )
        mutated_end = large_text[:-1] + "X"

        self.assertEqual(
            len(
                {
                    expected_digest,
                    _hash_single_row(Value(string_value=mutated_start)),
                    _hash_single_row(Value(string_value=mutated_middle)),
                    _hash_single_row(Value(string_value=mutated_end)),
                }
            ),
            4,
        )

    def test_string_hashing_invariant_across_chunk_size(self):
        # Must be >= _HEADER_CACHE_SIZE (256) so Value.string_value hits the
        # uncached/chunked path when _STRING_CHUNK_SIZE is patched to 7.
        mixed_text = "alpha-\U0001f680-é€-omega-" * 20
        long_key = "key-\U0001f680-é€-" * 4
        struct_with_long_key = Value(
            struct_value=Struct(fields={long_key: Value(string_value=mixed_text)})
        )
        large_value = Value(string_value="x" * (value_checksum._STRING_CHUNK_SIZE + 5))

        default_medium_digest = _hash_single_row(
            Value(string_value=mixed_text), struct_with_long_key
        )
        default_large_digest = _hash_single_row(large_value)

        with mock.patch.object(value_checksum, "_STRING_CHUNK_SIZE", 7):
            patched_medium_digest = _hash_single_row(
                Value(string_value=mixed_text), struct_with_long_key
            )
            patched_large_digest = _hash_single_row(large_value)

        self.assertEqual(patched_medium_digest, default_medium_digest)
        self.assertEqual(patched_large_digest, default_large_digest)

    def test_row_type_accepts_wrapper_and_raw_protobuf(self):
        schema = _make_struct_type(
            ("id", Type(code=TypeCode.INT64)),
            ("name", Type(code=TypeCode.STRING)),
            ("tags", _array_type(Type(code=TypeCode.STRING))),
            ("details", _struct_field_type(("flag", Type(code=TypeCode.BOOL)))),
            (
                "proto_value",
                Type(code=TypeCode.PROTO, proto_type_fqn="examples.SingerInfo"),
            ),
            ("enum_value", Type(code=TypeCode.ENUM, proto_type_fqn="examples.Genre")),
        )
        self.assertEqual(
            ValueChecksumHasher(row_type=schema),
            ValueChecksumHasher(row_type=StructType.pb(schema)),
        )

    def test_row_type_handles_unknown_future_type_code(self):
        def make_raw_schema(code):
            return StructType.pb()(
                fields=[
                    StructType.Field.pb()(name="future", type_=Type.pb()(code=code))
                ]
            )

        future_hasher = ValueChecksumHasher(row_type=make_raw_schema(999))
        other_future_hasher = ValueChecksumHasher(row_type=make_raw_schema(998))
        int_hasher = ValueChecksumHasher(row_type=make_raw_schema(int(TypeCode.INT64)))

        self.assertNotEqual(future_hasher, other_future_hasher)
        self.assertNotEqual(future_hasher, int_hasher)

    def test_row_type_mismatch_detection(self):
        schema_pairs = [
            (
                "added_column",
                _make_struct_type(("id", Type(code=TypeCode.INT64))),
                _make_struct_type(
                    ("id", Type(code=TypeCode.INT64)),
                    ("extra", Type(code=TypeCode.BOOL)),
                ),
            ),
            (
                "renamed_column",
                _make_struct_type(("id", Type(code=TypeCode.INT64))),
                _make_struct_type(("singer_id", Type(code=TypeCode.INT64))),
            ),
            (
                "unnamed_vs_named",
                _make_struct_type(("", Type(code=TypeCode.INT64))),
                _make_struct_type(("id", Type(code=TypeCode.INT64))),
            ),
            (
                "reordered_columns",
                _make_struct_type(
                    ("id", Type(code=TypeCode.INT64)),
                    ("name", Type(code=TypeCode.STRING)),
                ),
                _make_struct_type(
                    ("name", Type(code=TypeCode.STRING)),
                    ("id", Type(code=TypeCode.INT64)),
                ),
            ),
            (
                "type_code_changed",
                _make_struct_type(("id", Type(code=TypeCode.INT64))),
                _make_struct_type(("id", Type(code=TypeCode.STRING))),
            ),
            (
                "type_annotation_changed",
                _make_struct_type(
                    (
                        "amount",
                        Type(
                            code=TypeCode.NUMERIC,
                            type_annotation=TypeAnnotationCode.PG_NUMERIC,
                        ),
                    )
                ),
                _make_struct_type(("amount", Type(code=TypeCode.NUMERIC))),
            ),
            (
                "array_element_type_changed",
                _make_struct_type(("tags", _array_type(Type(code=TypeCode.STRING)))),
                _make_struct_type(("tags", _array_type(Type(code=TypeCode.INT64)))),
            ),
            (
                "nested_array_element_type_changed",
                _make_struct_type(
                    ("matrix", _array_type(_array_type(Type(code=TypeCode.INT64))))
                ),
                _make_struct_type(
                    ("matrix", _array_type(_array_type(Type(code=TypeCode.STRING))))
                ),
            ),
            (
                "nested_struct_field_type_changed",
                _make_struct_type(
                    ("details", _struct_field_type(("flag", Type(code=TypeCode.BOOL))))
                ),
                _make_struct_type(
                    ("details", _struct_field_type(("flag", Type(code=TypeCode.INT64))))
                ),
            ),
            (
                "nested_struct_field_renamed",
                _make_struct_type(
                    ("details", _struct_field_type(("flag", Type(code=TypeCode.BOOL))))
                ),
                _make_struct_type(
                    (
                        "details",
                        _struct_field_type(("active", Type(code=TypeCode.BOOL))),
                    )
                ),
            ),
            (
                "proto_fqn_changed",
                _make_struct_type(
                    (
                        "message_column",
                        Type(
                            code=TypeCode.PROTO,
                            proto_type_fqn="examples.SingerInfo",
                        ),
                    )
                ),
                _make_struct_type(
                    (
                        "message_column",
                        Type(
                            code=TypeCode.PROTO,
                            proto_type_fqn="examples.AlbumInfo",
                        ),
                    )
                ),
            ),
            (
                "enum_fqn_changed",
                _make_struct_type(
                    (
                        "genre",
                        Type(code=TypeCode.ENUM, proto_type_fqn="examples.Genre"),
                    )
                ),
                _make_struct_type(
                    (
                        "genre",
                        Type(
                            code=TypeCode.ENUM,
                            proto_type_fqn="examples.OtherGenre",
                        ),
                    )
                ),
            ),
            (
                "enum_empty_vs_named_fqn",
                _make_struct_type(("genre", Type(code=TypeCode.ENUM))),
                _make_struct_type(
                    (
                        "genre",
                        Type(code=TypeCode.ENUM, proto_type_fqn="examples.Genre"),
                    )
                ),
            ),
            (
                "array_of_struct_vs_struct_of_array",
                _make_struct_type(
                    (
                        "items",
                        _array_type(
                            _struct_field_type(("x", Type(code=TypeCode.INT64)))
                        ),
                    )
                ),
                _make_struct_type(
                    (
                        "items",
                        _struct_field_type(
                            ("x", _array_type(Type(code=TypeCode.INT64)))
                        ),
                    )
                ),
            ),
            (
                "duplicate_column_name_vs_distinct",
                _make_struct_type(
                    ("duplicate", Type(code=TypeCode.INT64)),
                    ("duplicate", Type(code=TypeCode.STRING)),
                ),
                _make_struct_type(
                    ("duplicate", Type(code=TypeCode.INT64)),
                    ("other", Type(code=TypeCode.STRING)),
                ),
            ),
        ]

        for label, first_schema, second_schema in schema_pairs:
            with self.subTest(label=label):
                self.assertNotEqual(
                    ValueChecksumHasher(row_type=first_schema),
                    ValueChecksumHasher(row_type=second_schema),
                )

    def test_row_type_framing_prevents_collision(self):
        # Schema boundary framing: empty StructType vs omitted schema.
        self.assertNotEqual(
            ValueChecksumHasher(row_type=StructType()),
            ValueChecksumHasher(),
        )

        # Column name split boundary.
        self.assertNotEqual(
            ValueChecksumHasher(
                row_type=_make_struct_type(
                    ("ab", Type(code=TypeCode.INT64)),
                    ("c", Type(code=TypeCode.INT64)),
                )
            ),
            ValueChecksumHasher(
                row_type=_make_struct_type(
                    ("a", Type(code=TypeCode.INT64)),
                    ("bc", Type(code=TypeCode.INT64)),
                )
            ),
        )

        # StructType field count framing:
        # STRUCT<a STRUCT<>, b INT64> vs STRUCT<a STRUCT<b INT64>>.
        flat_fields = _make_struct_type(
            ("a", Type(code=TypeCode.STRUCT, struct_type=StructType())),
            ("b", Type(code=TypeCode.INT64)),
        )
        nested_field = _make_struct_type(
            (
                "a",
                Type(
                    code=TypeCode.STRUCT,
                    struct_type=_make_struct_type(("b", Type(code=TypeCode.INT64))),
                ),
            )
        )
        self.assertNotEqual(
            ValueChecksumHasher(row_type=flat_fields),
            ValueChecksumHasher(row_type=nested_field),
        )

    def test_row_type_canonical_equivalence_ignores_unset_subfields(self):
        canonical = _make_struct_type(("id", Type(code=TypeCode.INT64)))
        canonical_hasher = ValueChecksumHasher(row_type=canonical)

        variants = {
            "empty_array_element_type": _make_struct_type(
                ("id", Type(code=TypeCode.INT64, array_element_type=Type()))
            ),
            "empty_struct_type": _make_struct_type(
                ("id", Type(code=TypeCode.INT64, struct_type=StructType()))
            ),
            "non_applicable_proto_type_fqn": _make_struct_type(
                ("id", Type(code=TypeCode.INT64, proto_type_fqn="examples.Ignored"))
            ),
        }
        for label, variant in variants.items():
            with self.subTest(label=label):
                self.assertEqual(
                    canonical_hasher, ValueChecksumHasher(row_type=variant)
                )

    def test_proto_descriptors_match_hashed_fields(self):
        # Fail loudly if protobuf generation adds new fields to Type or
        # StructType (not TypeCode enum members) so we decide whether to hash
        # or ignore new schema fields.
        self.assertEqual(
            {field.name for field in Type.pb().DESCRIPTOR.fields},
            {
                "array_element_type",
                "code",
                "proto_type_fqn",
                "struct_type",
                "type_annotation",
            },
            "Type proto fields changed; update _update_type or ignore explicitly.",
        )
        self.assertEqual(
            {field.name for field in StructType.pb().DESCRIPTOR.fields},
            {"fields"},
            "StructType proto fields changed; update _update_struct_type or ignore explicitly.",
        )
        self.assertEqual(
            {field.name for field in StructType.Field.pb().DESCRIPTOR.fields},
            {"name", "type_"},
            "StructType.Field proto fields changed; update _update_struct_type or ignore explicitly.",
        )

    def test_constructor_rejects_invalid_row_type(self):
        for bad_row_type in ("bad", ResultSetMetadata(), ResultSetMetadata.pb()(), 123):
            with self.subTest(bad_row_type=bad_row_type):
                with self.assertRaisesRegex(TypeError, "row_type must be a StructType"):
                    ValueChecksumHasher(row_type=bad_row_type)

    def test_update_row_type_rejects_invalid_inputs_atomically(self):
        hasher = ValueChecksumHasher()
        initial_digest = hasher.digest()

        for bad_row_type in (
            None,
            ResultSetMetadata(),
            ResultSetMetadata.pb()(),
            Value(),
            {"fields": []},
            "StructType",
            123,
        ):
            with self.subTest(bad_row_type=bad_row_type):
                with self.assertRaisesRegex(TypeError, "row_type must be a StructType"):
                    hasher.update_row_type(bad_row_type)
                self.assertEqual(hasher.digest(), initial_digest)

        seeded_hasher = ValueChecksumHasher(
            row_type=_make_struct_type(("name", Type(code=TypeCode.STRING)))
        )
        seeded_hasher.update_row([Value(string_value="first")])
        expected_hasher = ValueChecksumHasher(
            row_type=_make_struct_type(("name", Type(code=TypeCode.STRING)))
        )
        expected_hasher.update_row([Value(string_value="first")])
        with self.assertRaisesRegex(TypeError, "row_type must be a StructType"):
            seeded_hasher.update_row_type(ResultSetMetadata.pb()())
        self.assertEqual(seeded_hasher, expected_hasher)

    def test_update_row_rejects_invalid_containers_atomically(self):
        hasher = ValueChecksumHasher()
        initial_digest = hasher.digest()

        invalid_containers = (
            None,
            123,
            Value(string_value="x"),
            (Value(string_value="x") for _ in range(1)),
            "",
            "abc",
            b"",
            b"abc",
            bytearray(b""),
            bytearray(b"abc"),
            memoryview(b""),
            memoryview(b"abc"),
        )
        for bad_row in invalid_containers:
            with self.subTest(bad_row_type=type(bad_row).__name__, bad_row=bad_row):
                with self.assertRaisesRegex(
                    TypeError, "row must be a sequence of protobuf Value instances"
                ):
                    hasher.update_row(bad_row)
                self.assertEqual(hasher.row_count, 0)
                self.assertEqual(hasher.digest(), initial_digest)

    def test_update_row_rejects_invalid_elements(self):
        # Element validation errors are intentionally non-atomic for hot-path
        # performance; only row_count is guaranteed to remain unchanged.
        for bad_element in (
            "not-a-value",
            42,
            None,
            True,
            1.5,
            StructType(),
            ListValue(),
        ):
            with self.subTest(bad_element=bad_element):
                hasher = ValueChecksumHasher()
                with self.assertRaisesRegex(
                    TypeError, "row elements must be protobuf Value instances"
                ):
                    hasher.update_row([Value(string_value="ok"), bad_element])
                self.assertEqual(hasher.row_count, 0)

    def test_update_row_accepts_list_tuple_and_repeated_container(self):
        first_value = Value(string_value="row-1")
        second_value = Value(number_value=42.0)

        list_hasher = ValueChecksumHasher()
        list_hasher.update_row([first_value, second_value])

        tuple_hasher = ValueChecksumHasher()
        tuple_hasher.update_row((first_value, second_value))

        repeated = ListValue(values=[first_value, second_value]).values
        repeated_hasher = ValueChecksumHasher()
        repeated_hasher.update_row(repeated)

        self.assertEqual(list_hasher, tuple_hasher)
        self.assertEqual(list_hasher, repeated_hasher)

    def test_streamed_result_set_chunked_string_and_nanosecond_timestamp(self):
        schema = _make_struct_type(
            ("id", Type(code=TypeCode.INT64)),
            ("bio", Type(code=TypeCode.STRING)),
            ("created_at", Type(code=TypeCode.TIMESTAMP)),
        )
        metadata = ResultSetMetadata(row_type=schema)

        single_chunk = _make_partial_result_set(
            [
                Value(string_value="1"),
                Value(string_value="hello world"),
                Value(string_value="2026-01-02T03:04:05.123456789Z"),
            ],
            metadata=metadata,
            last=True,
        )
        chunk_one = _make_partial_result_set(
            [Value(string_value="1"), Value(string_value="hello ")],
            metadata=metadata,
            chunked_value=True,
        )
        chunk_two = _make_partial_result_set(
            [
                Value(string_value="world"),
                Value(string_value="2026-01-02T03:04:05.123456789Z"),
            ],
            last=True,
        )
        changed_nanosecond = _make_partial_result_set(
            [
                Value(string_value="1"),
                Value(string_value="hello world"),
                Value(string_value="2026-01-02T03:04:05.123456788Z"),
            ],
            metadata=metadata,
            last=True,
        )

        single_hasher, single_decoded = _hash_stream([single_chunk], decode=True)
        multi_hasher, multi_decoded = _hash_stream([chunk_one, chunk_two], decode=True)
        changed_hasher = _hash_stream([changed_nanosecond])

        self.assertEqual(single_hasher.row_count, 1)
        self.assertEqual(single_hasher, multi_hasher)
        self.assertEqual(single_decoded, multi_decoded)
        self.assertEqual(single_decoded[0][0], 1)
        self.assertEqual(single_decoded[0][1], "hello world")
        self.assertNotEqual(single_hasher, changed_hasher)

    def test_streamed_result_set_zero_rows_detects_schema_change(self):
        schema_a = _make_struct_type(("id", Type(code=TypeCode.INT64)))
        schema_b = _make_struct_type(("id", Type(code=TypeCode.STRING)))

        chunk_a = _make_partial_result_set(
            [], metadata=ResultSetMetadata(row_type=schema_a), last=True
        )
        chunk_b = _make_partial_result_set(
            [], metadata=ResultSetMetadata(row_type=schema_b), last=True
        )

        hasher_a = _hash_stream([chunk_a])
        hasher_b = _hash_stream([chunk_b])
        self.assertEqual(hasher_a.row_count, 0)
        self.assertEqual(hasher_b.row_count, 0)
        self.assertNotEqual(hasher_a, hasher_b)

    def _build_complex_stream_fixtures(self):
        schema = _make_struct_type(
            ("flag", Type(code=TypeCode.BOOL)),
            ("flag", Type(code=TypeCode.STRING)),
            ("score", Type(code=TypeCode.FLOAT64)),
            ("score32", Type(code=TypeCode.FLOAT32)),
            (
                "tags",
                Type(
                    code=TypeCode.ARRAY,
                    array_element_type=Type(code=TypeCode.STRING),
                ),
            ),
            (
                "person",
                Type(
                    code=TypeCode.STRUCT,
                    struct_type=_make_struct_type(
                        ("name", Type(code=TypeCode.STRING)),
                        ("age", Type(code=TypeCode.INT64)),
                    ),
                ),
            ),
            ("raw_bytes", Type(code=TypeCode.BYTES)),
            ("amount", Type(code=TypeCode.NUMERIC)),
            ("payload", Type(code=TypeCode.JSON)),
            ("genre", Type(code=TypeCode.ENUM, proto_type_fqn="examples.Genre")),
            ("birth_date", Type(code=TypeCode.DATE)),
            ("item_uuid", Type(code=TypeCode.UUID)),
            ("duration", Type(code=TypeCode.INTERVAL)),
        )
        metadata = ResultSetMetadata(row_type=schema)

        row_one = [
            Value(bool_value=True),
            Value(string_value="first"),
            Value(string_value="NaN"),
            Value(string_value="-Infinity"),
            Value(
                list_value=ListValue(
                    values=[Value(string_value="alpha"), Value(string_value="beta")]
                )
            ),
            Value(
                list_value=ListValue(
                    values=[Value(string_value="Alice"), Value(string_value="30")]
                )
            ),
            Value(string_value="AQID"),
            Value(string_value="12.34"),
            Value(string_value='{"a": 1}'),
            Value(string_value="1"),
            Value(string_value="2026-01-02"),
            Value(string_value="550e8400-e29b-41d4-a716-446655440000"),
            Value(string_value="P1Y"),
        ]
        row_two = [
            Value(null_value=NULL_VALUE),
            Value(string_value="second"),
            Value(number_value=float("inf")),
            Value(number_value=1.25),
            Value(list_value=ListValue(values=[Value(string_value="gamma")])),
            Value(
                list_value=ListValue(
                    values=[Value(string_value="Bob"), Value(null_value=NULL_VALUE)]
                )
            ),
            Value(string_value="BAUG"),
            Value(string_value="56.78"),
            Value(string_value='{"b": 2}'),
            Value(string_value="2"),
            Value(string_value="2026-01-03"),
            Value(string_value="660e8400-e29b-41d4-a716-446655440000"),
            Value(string_value="PT2S"),
        ]

        single_chunk = _make_partial_result_set(
            row_one + row_two,
            metadata=metadata,
            last=True,
        )
        # Split across PartialResultSets with chunked ARRAY and chunked STRUCT values.
        chunk_one = _make_partial_result_set(
            row_one[:4]
            + [Value(list_value=ListValue(values=[Value(string_value="al")]))],
            metadata=metadata,
            chunked_value=True,
        )
        chunk_two = _make_partial_result_set(
            [
                Value(
                    list_value=ListValue(
                        values=[
                            Value(string_value="pha"),
                            Value(string_value="beta"),
                        ]
                    )
                ),
                Value(list_value=ListValue(values=[Value(string_value="Al")])),
            ],
            chunked_value=True,
        )
        chunk_three = _make_partial_result_set(
            [
                Value(
                    list_value=ListValue(
                        values=[
                            Value(string_value="ice"),
                            Value(string_value="30"),
                        ]
                    )
                )
            ]
            + row_one[6:]
            + row_two,
            last=True,
        )
        mutated_chunk_two = _make_partial_result_set(
            [
                Value(
                    list_value=ListValue(
                        values=[
                            Value(string_value="pha"),
                            Value(string_value="gamma"),
                        ]
                    )
                ),
                Value(list_value=ListValue(values=[Value(string_value="Al")])),
            ],
            chunked_value=True,
        )
        return (
            single_chunk,
            [chunk_one, chunk_two, chunk_three],
            [chunk_one, mutated_chunk_two, chunk_three],
        )

    def test_streamed_result_set_multi_row_chunked_complex_types(self):
        single_chunk, chunked_valid, chunked_mutated = (
            self._build_complex_stream_fixtures()
        )

        direct_hasher, direct_decoded = _hash_stream([single_chunk], decode=True)
        chunked_hasher, chunked_decoded = _hash_stream(chunked_valid, decode=True)
        mutated_hasher = _hash_stream(chunked_mutated)

        self.assertEqual(direct_hasher.row_count, 2)
        self.assertEqual(direct_hasher, chunked_hasher)
        self.assertNotEqual(direct_hasher, mutated_hasher)

        self.assertTrue(math.isnan(direct_decoded[0][2]))
        self.assertTrue(math.isnan(chunked_decoded[0][2]))
        self.assertEqual(direct_decoded[0][:2], chunked_decoded[0][:2])
        self.assertEqual(direct_decoded[0][3:], chunked_decoded[0][3:])
        self.assertEqual(direct_decoded[1], chunked_decoded[1])

    def test_streamed_result_set_with_peek_iterator_tuple_rows(self):
        single_chunk, chunked_valid, _ = self._build_complex_stream_fixtures()
        direct_hasher = _hash_stream([single_chunk])

        peeked_result_set = StreamedResultSet(iter(chunked_valid), lazy_decode=True)
        peek_iterator = PeekIterator(peeked_result_set)
        peeked_hasher = ValueChecksumHasher(
            row_type=peeked_result_set.metadata.row_type
        )
        for row in peek_iterator:
            self.assertIsInstance(row, tuple)
            peeked_hasher.update_row(row)

        self.assertEqual(direct_hasher.row_count, 2)
        self.assertEqual(direct_hasher, peeked_hasher)

    def test_streamed_result_set_partial_consumption_replay(self):
        schema = _make_struct_type(
            ("id", Type(code=TypeCode.INT64)),
            ("name", Type(code=TypeCode.STRING)),
        )
        metadata = ResultSetMetadata(row_type=schema)

        single_chunk = _make_partial_result_set(
            [
                Value(string_value="1"),
                Value(string_value="alice"),
                Value(string_value="2"),
                Value(string_value="bob"),
                Value(string_value="3"),
                Value(string_value="carol"),
            ],
            metadata=metadata,
            last=True,
        )
        multi_chunk_replay = [
            _make_partial_result_set(
                [Value(string_value="1"), Value(string_value="al")],
                metadata=metadata,
                chunked_value=True,
            ),
            _make_partial_result_set(
                [Value(string_value="ice"), Value(string_value="2")],
                chunked_value=False,
            ),
            _make_partial_result_set(
                [
                    Value(string_value="bob"),
                    Value(string_value="3"),
                    Value(string_value="carol"),
                ],
                last=True,
            ),
        ]

        initial_stream = iter(StreamedResultSet(iter([single_chunk]), lazy_decode=True))
        first_row = next(initial_stream)
        initial_hasher = ValueChecksumHasher(row_type=schema)
        initial_hasher.update_row(first_row)

        replay_stream = iter(
            StreamedResultSet(iter(multi_chunk_replay), lazy_decode=True)
        )
        replay_row = next(replay_stream)
        replay_hasher = ValueChecksumHasher(row_type=schema)
        replay_hasher.update_row(replay_row)

        self.assertEqual(initial_hasher.row_count, 1)
        self.assertEqual(initial_hasher, replay_hasher)

        for remaining_initial, remaining_replay in zip(
            initial_stream, replay_stream, strict=True
        ):
            initial_hasher.update_row(remaining_initial)
            replay_hasher.update_row(remaining_replay)

        self.assertEqual(initial_hasher.row_count, 3)
        self.assertEqual(initial_hasher, replay_hasher)
