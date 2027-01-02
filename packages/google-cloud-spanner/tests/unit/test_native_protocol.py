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

"""Unit tests for ``google.cloud.spanner_v1._native.protocol``."""

from __future__ import annotations

import base64
import ctypes
import datetime
import decimal
import gc
import json
import logging
import math
import struct
import sys
import types
import uuid
from unittest import mock

import grpc
import pytest
from google.api_core import exceptions, gapic_v1
from google.api_core.datetime_helpers import DatetimeWithNanoseconds
from google.api_core.timeout import TimeToDeadlineTimeout
from google.protobuf import struct_pb2
from google.rpc import error_details_pb2, status_pb2

from google.cloud.spanner_v1._async._retry import _UNSET as _ASYNC_UNSET
from google.cloud.spanner_v1._helpers import (
    _extract_server_retry_delay,
    _parse_value_pb,
)
from google.cloud.spanner_v1._native import protocol
from google.cloud.spanner_v1._retry import _UNSET
from google.cloud.spanner_v1.data_types import Interval, JsonObject
from google.cloud.spanner_v1.metrics.metrics_tracer import MetricsTracer
from google.cloud.spanner_v1.types.result_set import ResultSetMetadata
from google.cloud.spanner_v1.types.type import StructType, Type, TypeCode
from tests.unit.testdata import singer_pb2

_PACK_INT = struct.Struct("=iIqII").pack
_PACK_FLOAT = struct.Struct("=iIdII").pack
_UTC = datetime.timezone.utc
_Value = struct_pb2.Value


class _ArenaBuilder:
    """Helper to construct flat 24-byte ``PackedCell`` and arena buffers."""

    def __init__(self, top_count: int = 0) -> None:
        self.cells = [_PACK_INT(0, 0, 0, 0, 0)] * top_count
        self.arena = bytearray()

    def _put(self, index: int | None, packed: bytes) -> int:
        if index is None:
            self.cells.append(packed)
            return len(self.cells) - 1
        self.cells[index] = packed
        return index

    def _put_bytes(self, kind: int, data: bytes, index: int | None) -> int:
        offset = len(self.arena)
        self.arena.extend(data)
        return self._put(index, _PACK_INT(kind, 0, 0, offset, len(data)))

    def null(self, index: int | None = None) -> int:
        return self._put(index, _PACK_INT(protocol.CELL_KIND_NULL, 0, 0, 0, 0))

    def bool_cell(self, value: bool, index: int | None = None) -> int:
        return self._put(index, _PACK_INT(protocol.CELL_KIND_BOOL, int(value), 0, 0, 0))

    def float_cell(self, kind: int, value: float, index: int | None = None) -> int:
        return self._put(index, _PACK_FLOAT(kind, 0, value, 0, 0))

    def string(self, text: str, index: int | None = None) -> int:
        return self._put_bytes(protocol.CELL_KIND_STRING, text.encode("utf-8"), index)

    def raw_bytes(self, data: bytes, index: int | None = None) -> int:
        return self._put_bytes(protocol.CELL_KIND_BYTES, data, index)

    def timestamp(self, sec: int, nanos: int, index: int | None = None) -> int:
        return self._put(
            index, _PACK_INT(protocol.CELL_KIND_TIMESTAMP, nanos, sec, 0, 0)
        )

    def container(
        self, kind: int, start: int, count: int, index: int | None = None
    ) -> int:
        return self._put(index, _PACK_INT(kind, 0, 0, start, count))

    def build(self) -> tuple[bytes, bytes]:
        return b"".join(self.cells), bytes(self.arena)


def _utc_ts(*args: int, nanos: int = 0) -> DatetimeWithNanoseconds:
    return DatetimeWithNanoseconds(*args, nanosecond=nanos, tzinfo=_UTC)


def _metadata_for(fields: list[tuple[str, Type]]) -> ResultSetMetadata:
    return ResultSetMetadata(
        row_type=StructType(
            fields=[StructType.Field(name=n, type_=t) for n, t in fields]
        )
    )


def _b64_str(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def test_cspanner_cell_abi_layout():
    assert ctypes.sizeof(protocol.CSpannerCell) == protocol.CELL_BYTE_SIZE == 24
    assert ctypes.sizeof(protocol._CSpannerCellNum) == 8
    assert struct.calcsize(protocol._CELL_STRUCT_FORMAT) == protocol.CELL_BYTE_SIZE
    assert ctypes.alignment(protocol.CSpannerCell) == 8
    assert protocol.CSpannerCell.kind.offset == 0
    assert protocol.CSpannerCell.flags.offset == 4
    assert protocol.CSpannerCell.num.offset == protocol._CELL_NUM_OFFSET == 8
    assert protocol.CSpannerCell.offset.offset == 16
    assert protocol.CSpannerCell.len.offset == 20
    kinds = "NULL BOOL FLOAT64 STRING BYTES TIMESTAMP FLOAT32 ARRAY STRUCT".split()
    assert [getattr(protocol, f"CELL_KIND_{k}") for k in kinds] == list(range(9))


@pytest.mark.skipif(sys.byteorder != "little", reason="little-endian Go fixture")
def test_decode_go_packed_golden_fixture():
    # Produced by google-cloud-go sharedcore.PackRowsIntoArena (7 cols, 11 cells).
    cells = base64.b64decode(
        "AwAAAAAAAAAAAAAAAAAAAAAAAAADAAAABQAAAP/Jmjt/QfT/OgAAAAAAAAAAAAAABAAAAAAA"
        "AAAAAAAAAAAAAAMAAAACAAAABwAAAAAAAAAAAAAAAAAAAAcAAAACAAAAAwAAAAAAAAAAAAAA"
        "AAAAAAoAAAAGAAAABgAAAAAAAAAAAAAAAADw/wAAAAAAAAAAAwAAAAAAAAAAAAAAAAAAABAA"
        "AAADAAAACAAAAAAAAAAAAAAAAAAAAAkAAAACAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        "AwAAAAAAAAAAAAAAAAAAAAUAAAAEAAAABAAAAAAAAAAAAAAAAAAAAAkAAAABAAAA"
    )
    arena = base64.b64decode("MTIzAP8tMTIzYcO88J+YgE5hTg==")
    # Raw TypeCode numbers: INT64, TIMESTAMP, BYTES, ARRAY<STRUCT<INT64, BYTES>>,
    # STRING, FLOAT32, NUMERIC.
    plan = (2, 4, 7, (8, (9, (2, 7))), 6, 15, 10)
    [row] = protocol.decode_packed_rows(cells, arena, 1, 7, type_plan=plan)
    assert row[:3] == [
        123,
        _utc_ts(9999, 12, 31, 23, 59, 59, nanos=999_999_999),
        b"AP8=",
    ]
    assert row[3:6] == [[[-123, b"YQ=="], None], "ü😀", float("-inf")]
    assert row[1].nanosecond == 999_999_999 and row[6].is_nan()


@pytest.mark.parametrize(
    ("sec", "nanos", "expected"),
    [
        (-62135596800, 0, _utc_ts(1, 1, 1)),
        (-1, 987_654_321, _utc_ts(1969, 12, 31, 23, 59, 59, nanos=987_654_321)),
        (0, 0, _utc_ts(1970, 1, 1)),
        (1793880000, 123_456_789, _utc_ts(2026, 11, 5, 12, 0, 0, nanos=123_456_789)),
        (
            253402300799,
            999_999_999,
            _utc_ts(9999, 12, 31, 23, 59, 59, nanos=999_999_999),
        ),
    ],
)
def test_make_timestamp_from_epoch(sec, nanos, expected):
    ts = protocol.make_timestamp_from_epoch(sec, nanos)
    assert isinstance(ts, DatetimeWithNanoseconds)
    assert ts == expected
    assert ts.nanosecond == nanos
    assert ts.microsecond == nanos // 1000
    assert ts.tzinfo == _UTC
    assert ts.rfc3339() == expected.rfc3339()


@pytest.mark.parametrize("bad_nanos", [-1, 1_000_000_000])
def test_make_timestamp_from_epoch_out_of_range(bad_nanos):
    with pytest.raises(ValueError, match="nanoseconds out of range"):
        protocol.make_timestamp_from_epoch(0, bad_nanos)


@pytest.mark.parametrize("bad_sec", [-62135596801, 253402300800])
def test_make_timestamp_from_epoch_sec_overflow(bad_sec):
    with pytest.raises(OverflowError):
        protocol.make_timestamp_from_epoch(bad_sec, 0)


def test_compile_type_plan_and_column_info():
    assert protocol.compile_type_plan(None) == ()
    int_t = Type(code=TypeCode.INT64)
    proto_t, enum_t = Type(code=TypeCode.PROTO), Type(code=TypeCode.ENUM)
    arr_proto_t = Type(code=TypeCode.ARRAY, array_element_type=proto_t)
    assert protocol.compile_type_plan(_metadata_for([("n", int_t)])) == (
        int(TypeCode.INT64),
    )

    struct_fields = [
        StructType.Field(name="inner", type_=enum_t),
        StructType.Field(name="n", type_=int_t),
    ]
    struct_t = Type(code=TypeCode.STRUCT, struct_type=StructType(fields=struct_fields))
    metadata = _metadata_for(
        [
            ("s", Type(code=TypeCode.STRING)),
            ("p", proto_t),
            ("e", enum_t),
            ("a", arr_proto_t),
            ("ap", arr_proto_t),
            ("st", struct_t),
            ("e_bad", enum_t),
        ]
    )
    column_info = {
        "p": singer_pb2.SingerInfo(),
        "e": singer_pb2.Genre,
        "a": "not-a-message",
        "ap": singer_pb2.SingerInfo(),
        "st": singer_pb2.Genre,
        "e_bad": "not-an-enum",
    }
    plan = protocol.compile_type_plan(metadata, column_info)
    raw_plan = protocol.compile_type_plan(ResultSetMetadata.pb(metadata), column_info)
    tag = protocol.CUSTOM_FN_SPEC_TAG

    assert plan[0] == raw_plan[0] == int(TypeCode.STRING)
    assert (plan[1][0], plan[1][2]) == (tag, protocol.CELL_KIND_BYTES)
    assert (plan[2][0], plan[2][2]) == (tag, protocol.CELL_KIND_STRING)
    assert plan[3] == raw_plan[3] == (int(TypeCode.ARRAY), int(TypeCode.PROTO))
    assert plan[4][0] == int(TypeCode.ARRAY) and plan[4][1][0] == tag
    # Outer field_name applies to nested STRUCT fields (matching _helpers.py).
    assert plan[5][0] == int(TypeCode.STRUCT)
    assert plan[5][1][0][0] == tag and plan[5][1][1] == int(TypeCode.INT64)
    assert plan[6] == int(TypeCode.ENUM)

    none_field = types.SimpleNamespace(name="x", type_=None)
    none_meta = types.SimpleNamespace(
        row_type=types.SimpleNamespace(fields=[none_field])
    )
    assert protocol.compile_type_plan(none_meta) == (0,)


def test_decode_all_types_parity_with_helpers():
    singer = singer_pb2.SingerInfo(singer_id=7, nationality="IN", genre=singer_pb2.JAZZ)
    singer_bytes = singer.SerializeToString()
    raw_blob = b"\x00\x01\xffraw"
    sample_uuid = "550e8400-e29b-41d4-a716-446655440000"
    f64, f32 = protocol.CELL_KIND_FLOAT64, protocol.CELL_KIND_FLOAT32
    builder = _ArenaBuilder()
    fields: list[tuple[str, Type]] = []
    pb_values: list[struct_pb2.Value] = []

    def add_col(name: str, ftype: Type, pb_val: struct_pb2.Value) -> int:
        fields.append((name, ftype))
        pb_values.append(pb_val)
        return len(fields) - 1

    def add_str(name: str, code: TypeCode, text: str) -> None:
        add_col(name, Type(code=code), _Value(string_value=text))
        builder.string(text)

    def add_bin(name: str, code: TypeCode, data: bytes) -> None:
        add_col(name, Type(code=code), _Value(string_value=_b64_str(data)))
        builder.raw_bytes(data)

    add_col("c_null", Type(code=TypeCode.STRING), _Value(null_value=0))
    builder.null()
    add_col("c_bool", Type(code=TypeCode.BOOL), _Value(bool_value=True))
    builder.bool_cell(True)
    add_str("c_imax", TypeCode.INT64, "9223372036854775807")
    add_str("c_imin", TypeCode.INT64, "-9223372036854775808")
    add_col("c_f64", Type(code=TypeCode.FLOAT64), _Value(number_value=3.1415926535))
    builder.float_cell(f64, 3.1415926535)
    add_col("c_nan", Type(code=TypeCode.FLOAT64), _Value(string_value="NaN"))
    builder.float_cell(f64, float("nan"))
    add_col("c_inf", Type(code=TypeCode.FLOAT64), _Value(string_value="Infinity"))
    builder.float_cell(f64, float("inf"))
    add_col("c_ninf", Type(code=TypeCode.FLOAT64), _Value(string_value="-Infinity"))
    builder.float_cell(f64, float("-inf"))
    add_col("c_f32_neg0", Type(code=TypeCode.FLOAT32), _Value(number_value=-0.0))
    builder.float_cell(f32, -0.0)
    add_str("c_str", TypeCode.STRING, "Hello 世界")
    add_str("c_empty_s", TypeCode.STRING, "")
    add_bin("c_bytes", TypeCode.BYTES, raw_blob)
    add_bin("c_empty_b", TypeCode.BYTES, b"")
    ts_str = "2026-11-05T12:00:00.123456789Z"
    add_col("c_ts", Type(code=TypeCode.TIMESTAMP), _Value(string_value=ts_str))
    builder.timestamp(1793880000, 123_456_789)
    add_str("c_date", TypeCode.DATE, "2026-11-05")
    add_str("c_num", TypeCode.NUMERIC, "1234567890123456789.987654321")
    add_str("c_num_nan", TypeCode.NUMERIC, "NaN")
    add_str("c_json", TypeCode.JSON, '{"k":"v","n":[1,2]}')
    add_str("c_interval", TypeCode.INTERVAL, "P1Y2M3DT4H5M6.5S")
    add_str("c_uuid", TypeCode.UUID, sample_uuid)
    add_bin("c_proto_raw", TypeCode.PROTO, singer_bytes)
    add_bin("c_proto_msg", TypeCode.PROTO, singer_bytes)
    add_str("c_enum_int", TypeCode.ENUM, "2")
    add_str("c_enum_name", TypeCode.ENUM, "1")

    array_type = Type(code=TypeCode.ARRAY, array_element_type=Type(code=TypeCode.INT64))
    struct_fields = [
        StructType.Field(name="a", type_=Type(code=TypeCode.INT64)),
        StructType.Field(name="b", type_=Type(code=TypeCode.STRING)),
    ]
    struct_type = Type(
        code=TypeCode.STRUCT, struct_type=StructType(fields=struct_fields)
    )

    def list_pb(first: str) -> struct_pb2.Value:
        items = [_Value(string_value=first), _Value(null_value=0)]
        return _Value(list_value=struct_pb2.ListValue(values=items))

    arr_idx = add_col("c_arr", array_type, list_pb("10"))
    builder.null()
    st_idx = add_col("c_struct", struct_type, list_pb("1"))
    builder.null()
    arr_start = builder.string("10")
    builder.null()
    builder.container(protocol.CELL_KIND_ARRAY, arr_start, 2, arr_idx)
    st_start = builder.string("1")
    builder.null()
    builder.container(protocol.CELL_KIND_STRUCT, st_start, 2, st_idx)

    column_info = {
        "c_proto_msg": singer_pb2.SingerInfo(),
        "c_enum_name": singer_pb2.Genre,
    }
    cells_buf, arena = builder.build()
    plan = protocol.compile_type_plan(_metadata_for(fields), column_info)
    [row] = protocol.decode_packed_rows(
        cells_buf, arena, 1, len(fields), type_plan=plan
    )
    by_name = dict(zip((n for n, _ in fields), row, strict=True))

    for (name, ftype), got, pb_val in zip(fields, row, pb_values, strict=True):
        expected = _parse_value_pb(pb_val, ftype, name, column_info)
        assert type(got) is type(expected), name
        if isinstance(expected, float) and math.isnan(expected):
            assert math.isnan(got), name
        elif isinstance(expected, decimal.Decimal) and expected.is_nan():
            assert got.is_nan(), name
        elif name == "c_f32_neg0":
            assert got == 0.0 and math.copysign(1.0, got) == -1.0
        elif isinstance(expected, DatetimeWithNanoseconds):
            assert got.rfc3339() == expected.rfc3339()
        else:
            assert got == expected, name

    assert isinstance(by_name["c_json"], JsonObject)
    assert isinstance(by_name["c_interval"], Interval)
    assert isinstance(by_name["c_uuid"], uuid.UUID)
    assert by_name["c_bytes"] == base64.b64encode(raw_blob)
    assert by_name["c_proto_raw"] == singer_bytes
    assert by_name["c_proto_msg"] == singer
    assert by_name["c_enum_name"] == "JAZZ"


def test_decode_caches_single_col_and_buffer_types():
    builder = _ArenaBuilder()
    for nanos, dt, num, blob in (
        (42, "2026-01-02", "9.50", b"xy"),
        (42, "2026-01-02", "9.50", b"xy"),
        (43, "2026-01-03", "9.500", b"xz"),
    ):
        builder.timestamp(1700000000, nanos)
        builder.string(dt)
        builder.string(num)
        builder.raw_bytes(blob)
        builder.string('{"a":1}')
        builder.string("P1D")
    cells_buf, arena = builder.build()
    tc = TypeCode
    plan = (tc.TIMESTAMP, tc.DATE, tc.NUMERIC, tc.BYTES, tc.JSON, tc.INTERVAL)
    r0, r1, r2 = protocol.decode_packed_rows(
        bytearray(cells_buf), bytearray(arena), 3, 6, type_plan=tuple(map(int, plan))
    )
    assert all(r0[c] is r1[c] and r1[c] is not r2[c] for c in range(4))
    assert r2[0].nanosecond == 43 and r2[2] == decimal.Decimal("9.500")
    # Mutable JSON and INTERVAL objects are never shared across rows.
    assert all(r0[c] == r1[c] and r0[c] is not r1[c] for c in (4, 5))

    # Single-column fast path with NULL, raw ctypes array input, and oversized buffer.
    arr = (protocol.CSpannerCell * 3)()
    arr[0].kind = protocol.CELL_KIND_FLOAT64
    arr[0].num.f64_val = 2.5
    arr[1].kind = protocol.CELL_KIND_NULL
    got = protocol.decode_packed_rows(arr, memoryview(b""), 2, 1, total_cells=2)
    assert got == [[2.5], [None]]

    # Decimal NaN variants (including sNaN) are never shared from the repeat cache.
    nb = _ArenaBuilder()
    for text in ("1.0", "NaN", "NaN", "1.0", "-NaN", "-NaN", "sNaN", "sNaN"):
        nb.string(text)
    nc, na = nb.build()
    vals = [r[0] for r in protocol.decode_packed_rows(nc, na, 8, 1, type_plan=(10,))]
    assert vals[0] is vals[3] and all(vals[i].is_nan() for i in (1, 2, 4, 5, 6, 7))
    assert vals[1] is not vals[2] and [vals[1]] != [vals[2]]
    assert vals[4] is not vals[5] and vals[6] is not vals[7]

    # Decoding creates no reference cycles retaining _DecodeContext / arenas.
    gc.collect()
    s1 = _PACK_INT(protocol.CELL_KIND_STRING, 0, 0, 0, 1)
    nested = _PACK_INT(protocol.CELL_KIND_ARRAY, 0, 0, 1, 1) + s1
    gc.disable()
    try:
        protocol.decode_packed_rows(s1, b"a", 1, 1, type_plan=(int(tc.STRING),))
        protocol.decode_packed_rows(nested, b"a", 1, 1)
        assert not [o for o in gc.get_objects() if type(o) is protocol._DecodeContext]
    finally:
        gc.enable()


def test_decode_nested_untyped_and_custom_errors(caplog):
    builder = _ArenaBuilder(top_count=4)
    st_start = builder.string("9")
    builder.string("extra")
    builder.container(protocol.CELL_KIND_STRUCT, st_start, 2, 0)
    builder.raw_bytes(b"\xab", 1)
    builder.bool_cell(False, 2)
    u_start = builder.null()
    builder.timestamp(0, 5)
    builder.container(protocol.CELL_KIND_ARRAY, u_start, 2, 3)
    cells_buf, arena = builder.build()

    plan = ((int(TypeCode.STRUCT), (int(TypeCode.INT64), 0)), 99, 0, 0)
    [row] = protocol.decode_packed_rows(cells_buf, arena, 1, 4, type_plan=plan)
    assert row == [[9, "extra"], b"\xab", False, [None, _utc_ts(1970, 1, 1, nanos=5)]]
    assert row[3][1].nanosecond == 5

    decode = protocol.decode_packed_rows
    bad_proto = b"\xff\xff\xff"
    p_meta = _metadata_for([("p", Type(code=TypeCode.PROTO))])
    p_plan = protocol.compile_type_plan(p_meta, {"p": singer_pb2.SingerInfo()})
    p_cell = _PACK_INT(protocol.CELL_KIND_BYTES, 0, 0, 0, len(bad_proto))
    with caplog.at_level(logging.WARNING, logger=protocol._LOGGER.name):
        assert decode(p_cell, bad_proto, 1, 1, type_plan=p_plan) == [[bad_proto]]
    assert "Returning raw bytes" in caplog.text

    e_meta = _metadata_for([("e", Type(code=TypeCode.ENUM))])
    e_plan = protocol.compile_type_plan(e_meta, {"e": singer_pb2.Genre})
    e_cell = _PACK_INT(protocol.CELL_KIND_STRING, 0, 0, 0, 3)
    with pytest.raises(ValueError):
        decode(e_cell, b"999", 1, 1, type_plan=e_plan)


def test_decode_validation_and_bounds_errors():
    assert protocol.decode_packed_rows(b"", b"", 0, 2) == []
    assert protocol.decode_packed_rows(b"", b"", 2, 0) == []
    one_null = b"\x00" * protocol.CELL_BYTE_SIZE
    str_cell = _PACK_INT(protocol.CELL_KIND_STRING, 0, 0, 0, 0)
    custom = protocol.CUSTOM_FN_SPEC_TAG

    def check(match, cells, arena=b"", rows=1, cols=1, total=None, plan=None):
        with pytest.raises(ValueError, match=match):
            protocol.decode_packed_rows(
                cells, arena, rows, cols, total_cells=total, type_plan=plan
            )

    check("Invalid batch dimensions", b"", rows=-1)
    check("Invalid batch dimensions", b"", cols=-1)
    check("multiple of 24", b"short")
    check("smaller than total_cells", one_null, total=2)
    check("smaller than total_cells", one_null, total=-1)
    check("exceeds total_cells", one_null, rows=2)
    check("arena slice", _PACK_INT(protocol.CELL_KIND_STRING, 0, 0, 2, 3), b"ab")
    arr_kind, st_kind = protocol.CELL_KIND_ARRAY, protocol.CELL_KIND_STRUCT
    decode = protocol.decode_packed_rows
    depth_chain = b"".join(_PACK_INT(arr_kind, 0, 0, i + 1, 1) for i in range(65))
    check("nesting depth", depth_chain + one_null)
    dag = b"".join(_PACK_INT(arr_kind, 0, 0, i + 1, 2) for i in range(2))
    check("out of order", dag + one_null * 2)
    check("out of order", _PACK_INT(arr_kind, 0, 0, 2, 1) * 2 + one_null * 2, cols=2)
    check("out of order", one_null + _PACK_INT(arr_kind, 0, 0, 0, 1), cols=2)
    # Empty arrays/structs pass with next_child == top_cells.
    assert decode(_PACK_INT(arr_kind, 0, 0, 0, 0), b"", 1, 1) == [[[]]]
    assert decode(_PACK_INT(arr_kind, 0, 0, 1, 0), b"", 1, 1) == [[[]]]
    empty_st = _PACK_INT(st_kind, 0, 0, 0, 0)
    assert decode(empty_st, b"", 1, 1, type_plan=((9, ()),)) == [[[]]]
    check("type_plan length", one_null, plan=())
    check("type_plan length", one_null * 2, cols=2, plan=(2,))
    check("type_plan length", one_null, plan=(2, 2))
    check("STRUCT field count", empty_st, plan=((int(TypeCode.STRUCT), (2,)),))
    st1 = _PACK_INT(st_kind, 0, 0, 1, 1) + one_null
    check("STRUCT field count", st1, plan=((9, ()),))
    check("ARRAY child", _PACK_INT(arr_kind, 0, 0, 1, 2), plan=((8, 0),))
    check("STRUCT child", _PACK_INT(st_kind, 0, 0, 1, 1), plan=((9, ()),))
    check("Unknown cell kind", _PACK_INT(99, 0, 0, 0, 0))
    bad_specs = (True, False, -1, "bad", (999, 1), (custom, lambda v: v, 1))
    for bad_spec in bad_specs:
        check("Unsupported type plan", str_cell, plan=(bad_spec,))


@pytest.mark.parametrize(
    ("spec", "wrong_kind"),
    [
        (int(TypeCode.STRING), protocol.CELL_KIND_BOOL),
        (int(TypeCode.DATE), protocol.CELL_KIND_BOOL),
        (int(TypeCode.BOOL), protocol.CELL_KIND_STRING),
        (int(TypeCode.FLOAT64), protocol.CELL_KIND_FLOAT32),
        (int(TypeCode.FLOAT32), protocol.CELL_KIND_FLOAT64),
        (int(TypeCode.TIMESTAMP), protocol.CELL_KIND_STRING),
        (int(TypeCode.BYTES), protocol.CELL_KIND_STRING),
        (int(TypeCode.PROTO), protocol.CELL_KIND_STRING),
        ((int(TypeCode.ARRAY), int(TypeCode.INT64)), protocol.CELL_KIND_STRUCT),
        ((int(TypeCode.STRUCT), ()), protocol.CELL_KIND_ARRAY),
        (
            (protocol.CUSTOM_FN_SPEC_TAG, lambda b: b, protocol.CELL_KIND_BYTES),
            protocol.CELL_KIND_STRING,
        ),
        (
            (protocol.CUSTOM_FN_SPEC_TAG, lambda s: s, protocol.CELL_KIND_STRING),
            protocol.CELL_KIND_BYTES,
        ),
    ],
)
def test_decode_unexpected_cell_kind(spec, wrong_kind):
    with pytest.raises(ValueError, match="Unexpected cell kind"):
        protocol.decode_packed_rows(
            _PACK_INT(wrong_kind, 0, 0, 0, 0), b"", 1, 1, type_plan=(spec,)
        )


def test_serialize_headers():
    assert protocol.serialize_headers(None) == ""
    assert protocol.serialize_headers([]) == ""
    assert protocol.serialize_headers([("x-goog-spanner-request-id", "")]) == ""
    assert (
        protocol.serialize_headers(
            [
                ("x-goog-spanner-request-id", "1.0123456789abcdef.1.1.1.1"),
                ("x-goog-spanner-request-id", ""),
                ("x-goog-spanner-request-id", "   "),
            ]
        )
        == "x-goog-spanner-request-id:1.0123456789abcdef.1.1.1.1"
    )

    req_id = "1.0123456789abcdef.2.1.1.1"
    serialized = protocol.serialize_headers(
        [
            ("x-goog-spanner-request-id", req_id),
            ("X-Goog-Api-Client", "gccl/1.0\nbad"),
            ("X-Custom", "first"),
            ("x-goog-request-params", "database=db1"),
            ("A-Header", "val:with:colons"),
            ("x-custom", "second"),
            ("x-goog-request-params", "database=db2"),
        ]
    )
    assert serialized == "\n".join(
        [
            "a-header:val:with:colons",
            "x-custom:second",
            "x-goog-request-params:database=db1",
            "x-goog-request-params:database=db2",
            f"x-goog-spanner-request-id:{req_id}",
        ]
    )


@pytest.mark.parametrize(
    "bad_metadata",
    [
        [(b"x-key", "val")],
        [("x-key", b"val")],
        [("x-\u212aey", "val")],
        [("trace-bin", "abc")],
        [("bad:key", "abc")],
        [("bad key", "abc")],
        [("x-key", "line1\nline2")],
        [("x-key", "line1\rline2")],
        [("x-key", "café")],
    ],
)
def test_serialize_headers_rejects_invalid(bad_metadata):
    with pytest.raises(ValueError):
        protocol.serialize_headers(bad_metadata)


@pytest.mark.parametrize(
    ("policy", "expected"),
    [
        (None, (0, True)),
        (False, (0, True)),
        (TimeToDeadlineTimeout(timeout=None), (0, True)),
        (gapic_v1.method.DEFAULT, (0, False)),
        (_UNSET, (0, False)),
        (_ASYNC_UNSET, (0, False)),
        (0, (-1, False)),
        (0.0, (-1, False)),
        (0.0001, (1, False)),
        (1.5, (1500, False)),
        (TimeToDeadlineTimeout(timeout=2.0), (2000, False)),
        (1e308, (protocol.MAX_TIMEOUT_MS, False)),
        (lambda fn: fn, None),
    ],
)
def test_normalize_timeout_ms(policy, expected):
    assert protocol.normalize_timeout_ms(policy) == expected


@pytest.mark.parametrize(
    ("bad", "exc"),
    [
        (True, TypeError),
        ("5", TypeError),
        (-1.0, ValueError),
        (float("nan"), ValueError),
        (float("inf"), ValueError),
    ],
)
def test_normalize_timeout_ms_errors(bad, exc):
    with pytest.raises(exc):
        protocol.normalize_timeout_ms(bad)


def test_map_grpc_error_codes_details_and_trailers():
    for code in grpc.StatusCode:
        if code.value[0] > 0:
            err = protocol.map_grpc_error(code.value[0], "boom")
            assert err.grpc_status_code == code and err.message == "boom"

    for invalid_code in (0, -1, 999, True, "5"):
        err = protocol.map_grpc_error(invalid_code, None)
        assert err.grpc_status_code == grpc.StatusCode.UNKNOWN
        assert err.message == "Unknown Spanner Shared Core error"

    empty_msg = protocol.map_grpc_error(grpc.StatusCode.INTERNAL.value[0], "")
    assert empty_msg.message == "" and str(empty_msg.response) == ""
    assert empty_msg.response.initial_metadata() == ()

    status_proto = status_pb2.Status(code=14, message="try again")
    retry_info = error_details_pb2.RetryInfo()
    retry_info.retry_delay.seconds = 4
    status_proto.details.add().Pack(retry_info)
    status_proto.details.add().Pack(
        error_details_pb2.ErrorInfo(
            reason="OVERLOADED", domain="spanner.googleapis.com"
        )
    )
    trailers_json = json.dumps(
        {
            "Grpc-Status-Details-Bin": "ignored-dup",
            "google.rpc.retryinfo-bin": "ignored-dup",
            "x-meta": ["a", "b", 123],
            "x-single": "ok",
            "x-raw-bin": _b64_str(b"\x01\x02"),
            "x-bad-bin": "!!!not-base64!!!",
        }
    )
    req_id = "1.0123456789abcdef.2.1.1.1"
    mapped = protocol.map_grpc_error(
        14,
        "try again",
        retry_info_pb=retry_info.SerializeToString(),
        status_pb=status_proto.SerializeToString(),
        trailers_json=trailers_json,
        request_id=req_id,
    )
    assert isinstance(mapped, exceptions.ServiceUnavailable)
    assert _extract_server_retry_delay(mapped) == 4.0
    assert mapped.reason == "OVERLOADED" and req_id in str(mapped)
    trailers = list(mapped.response.trailing_metadata())
    assert ("x-meta", "a") in trailers and ("x-meta", "b") in trailers
    assert ("x-single", "ok") in trailers and ("x-raw-bin", b"\x01\x02") in trailers
    assert not any(k == "x-bad-bin" for k, _ in trailers)

    # Message mismatch (code matches) preserves details via status_pb or trailers_json.
    raw_status = status_proto.SerializeToString()
    aligned = protocol.map_grpc_error(14, "cleaned", status_pb=raw_status)
    assert aligned.message == "cleaned" and aligned.reason == "OVERLOADED"
    assert _extract_server_retry_delay(aligned) == 4.0
    t_json = json.dumps({"Grpc-Status-Details-Bin": _b64_str(raw_status)})
    aligned_t = protocol.map_grpc_error(14, "cleaned", trailers_json=t_json)
    assert aligned_t.reason == "OVERLOADED"

    # Unrelated ValueError without grpc-status-details-bin falls back cleanly.
    with mock.patch.object(exceptions, "from_grpc_error", side_effect=ValueError("x")):
        assert isinstance(
            protocol.map_grpc_error(14, "boom"), exceptions.ServiceUnavailable
        )

    # Corrupt, invalid-UTF8, and code-mismatched status_pb fall back cleanly.
    for bad_status in (
        b"\xff\xff",
        b"\x08\x0e\x12\x02\xff\xfe",
        status_pb2.Status(code=4, message="try again").SerializeToString(),
    ):
        fallback = protocol.map_grpc_error(14, "try again", status_pb=bad_status)
        assert isinstance(fallback, exceptions.ServiceUnavailable)
        assert fallback.message == "try again" and fallback.details == []

    for bad_json in ("{bad", "[]", "123"):
        err = protocol.map_grpc_error(14, "msg", trailers_json=bad_json)
        assert err.response.trailing_metadata() == ()


def test_server_timing_and_record_attempt_metrics(caplog):
    fmt = protocol._build_server_timing_metadata
    assert fmt(-1.0, -1.0) == [] and fmt(float("nan"), float("inf")) == []
    assert fmt(True, False) == [] and fmt(10**400, None) == []
    assert fmt(-0.0, 12.5) == [("server-timing", "gfet4t7; dur=0, afe; dur=12.5")]
    assert MetricsTracer.extract_front_end_latencies(fmt(1e-5, 1e-9)) == (0, 0)
    protocol.record_attempt_metrics(None, "OK", 1.0, 2.0)

    tracer = mock.Mock()

    def record(status, gfe, afe, attempts=None, count=0):
        tracer.reset_mock()
        payload = json.dumps(attempts) if isinstance(attempts, list) else attempts
        protocol.record_attempt_metrics(
            tracer, status, gfe, afe, attempts_json=payload, attempt_count=count
        )

    def statuses(*names):
        return [mock.call(status=n) for n in names]

    def timings(*vals):
        return [mock.call([("server-timing", v)] if v else []) for v in vals]

    ok_attempts = [
        {"code": 14, "ms": 10.0, "gfe": 0, "afe": 3.5},
        {"code": 0, "ms": 5.0, "gfe": 1.0, "afe": 2.0},
    ]
    record("OK", 1.0, 2.0, ok_attempts, count=2)
    assert tracer.record_attempt_completion.call_args_list == statuses(
        "UNAVAILABLE", "OK"
    )
    assert tracer.record_front_end_metrics.call_args_list == timings(
        "gfet4t7; dur=0, afe; dur=3.5", "gfet4t7; dur=1, afe; dur=2"
    )
    assert tracer.record_attempt_start.call_count == 1

    # Abort during retrySleep after 2 failed attempts keeps both entries intact.
    record(
        "DEADLINE_EXCEEDED",
        -1.0,
        -1.0,
        [{"code": 14, "gfe": 10}, {"code": 13, "gfe": 20}],
        2,
    )
    assert tracer.record_attempt_completion.call_args_list == statuses(
        "UNAVAILABLE", "INTERNAL"
    )
    assert tracer.record_front_end_metrics.call_args_list == timings(
        "gfet4t7; dur=10", "gfet4t7; dur=20"
    )

    # Non-dicts are filtered before length check; early cancel appends CANCELLED.
    record("CANCELLED", float("inf"), -1.0, ["skip", {"code": "bad", "gfe": True}], 2)
    assert tracer.record_attempt_completion.call_args_list == statuses(
        "UNKNOWN", "CANCELLED"
    )
    assert tracer.record_front_end_metrics.call_args_list == timings(None)
    assert tracer.record_attempt_start.call_count == 1

    record("CANCELLED", 5.0, -1.0)
    assert tracer.record_front_end_metrics.call_args_list == timings("gfet4t7; dur=5")

    for bad_attempts in ("{bad", "[]", "{}", ["skip"]):
        record("OK", -1.0, -1.0, bad_attempts, count=2)
        tracer.record_attempt_start.assert_not_called()

    broken = mock.Mock()
    broken.record_attempt_completion.side_effect = RuntimeError("boom")
    with caplog.at_level(logging.DEBUG, logger=protocol._LOGGER.name):
        protocol.record_attempt_metrics(broken, "OK", 1.0, 1.0)
    assert "Failed to record native core attempt metrics" in caplog.text
