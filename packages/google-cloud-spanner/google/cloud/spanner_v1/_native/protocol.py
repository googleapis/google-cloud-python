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

"""Internal protocol translation and packed-cell decoding for the Go shared core.

Matches the 24-byte pointer-free ``PackedCell`` layout and ``StreamTelemetry``
contract in ``cloud.google.com/go/spanner/internal/sharedcore``. No symbols in
this module are part of the public ``google-cloud-spanner`` API.
"""

from __future__ import annotations

import base64
import ctypes
import datetime
import decimal
import json
import logging
import math
import re
import struct
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import grpc
from google.api_core import exceptions, gapic_v1
from google.api_core.datetime_helpers import DatetimeWithNanoseconds
from google.protobuf.internal.enum_type_wrapper import EnumTypeWrapper
from google.protobuf.message import DecodeError, Message
from google.rpc import status_pb2

from google.cloud.spanner_v1._async._retry import _UNSET as _ASYNC_UNSET
from google.cloud.spanner_v1._helpers import (
    _NANOS_PER_SECOND,
    _RETRY_INFO_METADATA_KEY,
    _augment_error_with_request_id,
)
from google.cloud.spanner_v1._retry import _UNSET, _normalize_streaming_timeout
from google.cloud.spanner_v1.data_types import Interval, JsonObject
from google.cloud.spanner_v1.request_id_header import REQ_ID_HEADER_KEY
from google.cloud.spanner_v1.types.result_set import ResultSetMetadata
from google.cloud.spanner_v1.types.type import TypeCode

_LOGGER = logging.getLogger(__name__)

# ValueKind constants matching cloud.google.com/go/spanner/internal/sharedcore.
CELL_KIND_NULL = 0
CELL_KIND_BOOL = 1
CELL_KIND_FLOAT64 = 2
CELL_KIND_STRING = 3
CELL_KIND_BYTES = 4
CELL_KIND_TIMESTAMP = 5
CELL_KIND_FLOAT32 = 6
CELL_KIND_ARRAY = 7
CELL_KIND_STRUCT = 8

CELL_BYTE_SIZE = 24
_CELL_NUM_OFFSET = 8
MAX_CELL_NESTING_DEPTH = 64
CUSTOM_FN_SPEC_TAG = 100
MAX_TIMEOUT_MS = 2_147_483_000
_MAX_TIMEOUT_SECONDS = MAX_TIMEOUT_MS / 1000.0

_REQUEST_PARAMS_HEADER = "x-goog-request-params"
_API_CLIENT_HEADER = "x-goog-api-client"
_GRPC_STATUS_DETAILS_BIN = "grpc-status-details-bin"

_VALID_HEADER_KEY_RE = re.compile(r"^[0-9a-z_.-]+$", re.ASCII)
_VALID_HEADER_VALUE_RE = re.compile(r"^[\x20-\x7e]*$", re.ASCII)
_PROTO_PARSE_WARNING = (
    "Field could not be parsed as Proto due to excessive nesting/corruption. "
    "Returning raw bytes."
)
_UNKNOWN_ERROR_MSG = "Unknown Spanner Shared Core error"

_TYPE_BOOL = int(TypeCode.BOOL)
_TYPE_INT64 = int(TypeCode.INT64)
_TYPE_FLOAT64 = int(TypeCode.FLOAT64)
_TYPE_FLOAT32 = int(TypeCode.FLOAT32)
_TYPE_TIMESTAMP = int(TypeCode.TIMESTAMP)
_TYPE_DATE = int(TypeCode.DATE)
_TYPE_STRING = int(TypeCode.STRING)
_TYPE_BYTES = int(TypeCode.BYTES)
_TYPE_ARRAY = int(TypeCode.ARRAY)
_TYPE_STRUCT = int(TypeCode.STRUCT)
_TYPE_NUMERIC = int(TypeCode.NUMERIC)
_TYPE_JSON = int(TypeCode.JSON)
_TYPE_PROTO = int(TypeCode.PROTO)
_TYPE_ENUM = int(TypeCode.ENUM)
_TYPE_INTERVAL = int(TypeCode.INTERVAL)
_TYPE_UUID = int(TypeCode.UUID)

_UTC = datetime.timezone.utc
_EPOCH = datetime.datetime(1970, 1, 1, tzinfo=_UTC)
_TIMEDELTA = datetime.timedelta
_DATETIME_NEW = datetime.datetime.__new__
_CELL_STRUCT_FORMAT = "=iIqII"
_CELL_STRUCT_ITER_UNPACK = struct.Struct(_CELL_STRUCT_FORMAT).iter_unpack
_DOUBLE_UNPACK_FROM = struct.Struct("=d").unpack_from

# Excludes OK (0); _coerce_grpc_status opts into OK only for attempt replay.
_GRPC_CODE_MAP: dict[int, grpc.StatusCode] = {
    code.value[0]: code for code in grpc.StatusCode if code.value[0] > 0
}

# Unpacked layout: (kind, flags, i64_val, offset, length).
_CellTuple = tuple[int, int, int, int, int]
_CellDecoder = Callable[[_CellTuple, int, int], Any]
_ReadableBuffer = bytes | bytearray | memoryview | ctypes.Array[Any]


class _CSpannerCellNum(ctypes.Union):
    """8-byte union inside ``CSpannerCell`` holding float64 or epoch seconds."""

    _fields_ = [("f64_val", ctypes.c_double), ("i64_val", ctypes.c_int64)]


class CSpannerCell(ctypes.Structure):
    """24-byte, 8-byte-aligned, pointer-free cell matching ``sharedcore.PackedCell``."""

    _fields_ = [
        ("kind", ctypes.c_int32),
        ("flags", ctypes.c_uint32),
        ("num", _CSpannerCellNum),
        ("offset", ctypes.c_uint32),
        ("len", ctypes.c_uint32),
    ]


def make_timestamp_from_epoch(sec: int, nanos: int) -> DatetimeWithNanoseconds:
    """Construct ``DatetimeWithNanoseconds`` from Unix epoch seconds and nanos."""
    valid_nanos = int(nanos)
    if not 0 <= valid_nanos < _NANOS_PER_SECOND:
        raise ValueError(f"Timestamp nanoseconds out of range: {valid_nanos}")
    # timedelta avoids platform-specific datetime.fromtimestamp failures (e.g.
    # negative or post-3001 epoch seconds on Windows).
    dt = _EPOCH + _TIMEDELTA(seconds=sec)
    # Mirror DatetimeWithNanoseconds.__new__ to skip kwargs overhead per cell.
    inst = _DATETIME_NEW(
        DatetimeWithNanoseconds,
        dt.year,
        dt.month,
        dt.day,
        dt.hour,
        dt.minute,
        dt.second,
        valid_nanos // 1000,
        _UTC,
    )
    inst._nanosecond = valid_nanos
    return inst


def _field_type_of(field: Any) -> Any:
    return field.type_ if hasattr(field, "type_") else field.type


def _make_proto_custom_decoder(proto_prototype: Message) -> Callable[[bytes], Any]:
    """Create a ``column_info`` decoder matching ``_helpers._parse_proto``."""
    proto_cls = type(proto_prototype)

    def _decode_proto(raw_bytes: bytes) -> Any:
        proto_message = proto_cls()
        try:
            proto_message.ParseFromString(raw_bytes)
            return proto_message
        except (DecodeError, RecursionError):
            _LOGGER.warning(_PROTO_PARSE_WARNING)
            return raw_bytes

    return _decode_proto


def _make_enum_custom_decoder(enum_wrapper: EnumTypeWrapper) -> Callable[[str], str]:
    """Create a ``column_info`` decoder matching ``_helpers._parse_proto_enum``."""

    def _decode_enum(val_str: str) -> str:
        return enum_wrapper.Name(int(val_str))

    return _decode_enum


def _compile_field_spec(
    field_type: Any,
    field_name: str = "",
    column_info: dict[str, Any] | None = None,
) -> Any:
    """Compile a Spanner ``Type`` into a compact spec shared by Python and C."""
    if field_type is None:
        return 0

    code = int(field_type.code)
    if column_info is not None:
        custom_target = column_info.get(field_name)
        if code == _TYPE_PROTO and isinstance(custom_target, Message):
            return (
                CUSTOM_FN_SPEC_TAG,
                _make_proto_custom_decoder(custom_target),
                CELL_KIND_BYTES,
            )
        if code == _TYPE_ENUM and isinstance(custom_target, EnumTypeWrapper):
            return (
                CUSTOM_FN_SPEC_TAG,
                _make_enum_custom_decoder(custom_target),
                CELL_KIND_STRING,
            )

    if code == _TYPE_ARRAY:
        return (
            _TYPE_ARRAY,
            _compile_field_spec(field_type.array_element_type, field_name, column_info),
        )
    if code == _TYPE_STRUCT:
        # Pass the outer field_name to match _helpers._get_type_decoder.
        field_specs = tuple(
            _compile_field_spec(_field_type_of(f), field_name, column_info)
            for f in field_type.struct_type.fields
        )
        return (_TYPE_STRUCT, field_specs)
    return code


def compile_type_plan(
    metadata_pb: Any,
    column_info: dict[str, Any] | None = None,
) -> tuple[Any, ...]:
    """Compile ``metadata_pb.row_type.fields`` into a tuple of column specs.

    Each spec is one of: a non-negative ``TypeCode`` ``int`` (``0`` or unknown
    codes decode as untyped), ``(ARRAY, elem_spec)``,
    ``(STRUCT, (field_spec, ...))``, or
    ``(CUSTOM_FN_SPEC_TAG, fn, CELL_KIND_BYTES | CELL_KIND_STRING)``.
    """
    if metadata_pb is None:
        return ()
    pb = (
        ResultSetMetadata.pb(metadata_pb)
        if isinstance(metadata_pb, ResultSetMetadata)
        else metadata_pb
    )
    return tuple(
        _compile_field_spec(_field_type_of(f), f.name, column_info)
        for f in pb.row_type.fields
    )


@dataclass(slots=True)
class _DecodeContext:
    cells: list[_CellTuple]
    view: memoryview
    total: int
    arena: bytes
    arena_len: int
    next_child: int

    def decode_untyped(self, cell: _CellTuple, idx: int, depth: int) -> Any:
        kind = cell[0]
        if kind == CELL_KIND_BOOL:
            return cell[1] != 0
        if kind in (CELL_KIND_FLOAT64, CELL_KIND_FLOAT32):
            off = idx * CELL_BYTE_SIZE + _CELL_NUM_OFFSET
            return _DOUBLE_UNPACK_FROM(self.view, off)[0]
        if kind == CELL_KIND_STRING:
            return _slice_arena(self.arena, self.arena_len, cell[3], cell[4]).decode()
        if kind == CELL_KIND_BYTES:
            return _slice_arena(self.arena, self.arena_len, cell[3], cell[4])
        if kind == CELL_KIND_TIMESTAMP:
            return make_timestamp_from_epoch(cell[2], cell[1])
        if kind in (CELL_KIND_ARRAY, CELL_KIND_STRUCT):
            return _decode_child_cells(
                self, cell, depth, "container", self.decode_untyped
            )
        raise ValueError(f"Unknown cell kind: {kind}")


def _slice_arena(arena: bytes, arena_len: int, offset: int, length: int) -> bytes:
    end = offset + length
    if end > arena_len:
        raise ValueError(
            f"PackedCell byte arena slice [{offset}:{end}] exceeds length {arena_len}"
        )
    return arena[offset:end] if length > 0 else b""


def _unexpected_kind(kind: int, expected: Any) -> ValueError:
    return ValueError(f"Unexpected cell kind {kind} for Spanner type spec {expected}")


def _read_child_range(
    ctx: _DecodeContext, cell: _CellTuple, depth: int, label: str
) -> tuple[int, int]:
    if depth >= MAX_CELL_NESTING_DEPTH:
        raise ValueError("Maximum cell nesting depth exceeded")
    start, count = cell[3], cell[4]
    if start + count > ctx.total:
        raise ValueError(f"PackedCell {label} child slice out of bounds")
    # Go's PackRowsIntoArena emits non-empty child slices in DFS pre-order from
    # top_cells; skip count == 0 so empty ARRAY(0, 0) stays valid.
    if count > 0 and start != ctx.next_child:
        raise ValueError(f"PackedCell {label} child slice out of order")
    ctx.next_child += count
    return start, count


def _decode_child_cells(
    ctx: _DecodeContext,
    cell: _CellTuple,
    depth: int,
    label: str,
    elem_decoder: _CellDecoder,
) -> list[Any]:
    start, count = _read_child_range(ctx, cell, depth, label)
    cells = ctx.cells
    next_depth = depth + 1
    return [
        None
        if (child := cells[start + i])[0] == CELL_KIND_NULL
        else elem_decoder(child, start + i, next_depth)
        for i in range(count)
    ]


def _make_utf8_parser(parse: Callable[[str], Any]) -> Callable[[bytes], Any]:
    def _parse(raw: bytes) -> Any:
        return parse(raw.decode("utf-8"))

    return _parse


_PLAIN_STR_PARSERS: dict[int, Callable[[bytes], Any]] = {
    _TYPE_STRING: bytes.decode,
    _TYPE_INT64: int,
    _TYPE_ENUM: int,
    _TYPE_JSON: _make_utf8_parser(JsonObject.from_str),
    _TYPE_INTERVAL: _make_utf8_parser(Interval.from_str),
    _TYPE_UUID: _make_utf8_parser(uuid.UUID),
}

# Only immutable, reflexive values may share the cache (Decimal NaN excluded).
_CACHED_STR_PARSERS: dict[int, Callable[[bytes], Any]] = {
    _TYPE_DATE: _make_utf8_parser(datetime.date.fromisoformat),
    _TYPE_NUMERIC: _make_utf8_parser(decimal.Decimal),
}


def _make_bytes_decoder(
    ctx: _DecodeContext, spec: int, expected_kind: int, parse: Callable[[bytes], Any]
) -> _CellDecoder:
    arena, arena_len = ctx.arena, ctx.arena_len

    def _decode(cell: _CellTuple, _idx: int, _depth: int) -> Any:
        if cell[0] != expected_kind:
            raise _unexpected_kind(cell[0], spec)
        return parse(_slice_arena(arena, arena_len, cell[3], cell[4]))

    return _decode


def _make_cached_bytes_decoder(
    ctx: _DecodeContext, spec: int, expected_kind: int, parse: Callable[[bytes], Any]
) -> _CellDecoder:
    arena, arena_len = ctx.arena, ctx.arena_len
    last_raw: bytes | None = None
    last_val: Any = None

    def _decode(cell: _CellTuple, _idx: int, _depth: int) -> Any:
        nonlocal last_raw, last_val
        if cell[0] != expected_kind:
            raise _unexpected_kind(cell[0], spec)
        raw = _slice_arena(arena, arena_len, cell[3], cell[4])
        if raw == last_raw:
            return last_val
        val = parse(raw)
        if spec != _TYPE_NUMERIC or not val.is_nan():
            last_raw = raw
            last_val = val
        return val

    return _decode


def _decode_bool(cell: _CellTuple, _idx: int, _depth: int) -> bool:
    if cell[0] != CELL_KIND_BOOL:
        raise _unexpected_kind(cell[0], _TYPE_BOOL)
    return cell[1] != 0


def _make_float_decoder(ctx: _DecodeContext, spec: int) -> _CellDecoder:
    view = ctx.view
    expected_kind = CELL_KIND_FLOAT64 if spec == _TYPE_FLOAT64 else CELL_KIND_FLOAT32

    def _decode(cell: _CellTuple, idx: int, _depth: int) -> float:
        if cell[0] != expected_kind:
            raise _unexpected_kind(cell[0], spec)
        return _DOUBLE_UNPACK_FROM(view, idx * CELL_BYTE_SIZE + _CELL_NUM_OFFSET)[0]

    return _decode


def _make_timestamp_decoder() -> _CellDecoder:
    last_sec: int | None = None
    last_nanos = -1
    last_ts: Any = None

    def _decode(cell: _CellTuple, _idx: int, _depth: int) -> DatetimeWithNanoseconds:
        nonlocal last_sec, last_nanos, last_ts
        if cell[0] != CELL_KIND_TIMESTAMP:
            raise _unexpected_kind(cell[0], _TYPE_TIMESTAMP)
        sec, nanos = cell[2], cell[1]
        if sec == last_sec and nanos == last_nanos:
            return last_ts
        last_ts = make_timestamp_from_epoch(sec, nanos)
        last_sec = sec
        last_nanos = nanos
        return last_ts

    return _decode


def _make_array_decoder(ctx: _DecodeContext, elem_spec: Any) -> _CellDecoder:
    elem_decoder = _compile_cell_decoder(elem_spec, ctx)

    def _decode(cell: _CellTuple, _idx: int, depth: int) -> list[Any]:
        if cell[0] != CELL_KIND_ARRAY:
            raise _unexpected_kind(cell[0], _TYPE_ARRAY)
        return _decode_child_cells(ctx, cell, depth, "ARRAY", elem_decoder)

    return _decode


def _make_struct_decoder(
    ctx: _DecodeContext, field_specs: Sequence[Any]
) -> _CellDecoder:
    cells = ctx.cells
    field_decoders = tuple(_compile_cell_decoder(f_spec, ctx) for f_spec in field_specs)
    num_specs = len(field_decoders)

    def _decode(cell: _CellTuple, _idx: int, depth: int) -> list[Any]:
        if cell[0] != CELL_KIND_STRUCT:
            raise _unexpected_kind(cell[0], _TYPE_STRUCT)
        start, count = _read_child_range(ctx, cell, depth, "STRUCT")
        if count != num_specs:
            raise ValueError(
                f"PackedCell STRUCT field count {count} != schema ({num_specs})"
            )
        next_depth = depth + 1
        return [
            None
            if (child := cells[start + i])[0] == CELL_KIND_NULL
            else field_decoders[i](child, start + i, next_depth)
            for i in range(count)
        ]

    return _decode


def _compile_cell_decoder(spec: Any, ctx: _DecodeContext) -> _CellDecoder:
    if isinstance(spec, int) and not isinstance(spec, bool) and spec >= 0:
        if (str_parser := _PLAIN_STR_PARSERS.get(spec)) is not None:
            return _make_bytes_decoder(ctx, spec, CELL_KIND_STRING, str_parser)
        if (cached_parser := _CACHED_STR_PARSERS.get(spec)) is not None:
            return _make_cached_bytes_decoder(
                ctx, spec, CELL_KIND_STRING, cached_parser
            )
        if spec == _TYPE_BOOL:
            return _decode_bool
        if spec in (_TYPE_FLOAT64, _TYPE_FLOAT32):
            return _make_float_decoder(ctx, spec)
        if spec == _TYPE_TIMESTAMP:
            return _make_timestamp_decoder()
        if spec == _TYPE_BYTES:
            return _make_cached_bytes_decoder(
                ctx, _TYPE_BYTES, CELL_KIND_BYTES, base64.b64encode
            )
        if spec == _TYPE_PROTO:
            return _make_bytes_decoder(ctx, _TYPE_PROTO, CELL_KIND_BYTES, bytes)
        # Forward-compat fallback matching sharedcore/decode.go packDefaultValue
        # (unlike _helpers._get_type_decoder, which raises on unknown TypeCode).
        return ctx.decode_untyped

    if isinstance(spec, tuple) and spec:
        tag = spec[0]
        if tag == _TYPE_ARRAY and len(spec) == 2:
            return _make_array_decoder(ctx, spec[1])
        if tag == _TYPE_STRUCT and len(spec) == 2:
            return _make_struct_decoder(ctx, spec[1])
        if tag == CUSTOM_FN_SPEC_TAG and len(spec) == 3:
            fn, expected_kind = spec[1], spec[2]
            if expected_kind == CELL_KIND_BYTES:
                return _make_bytes_decoder(ctx, _TYPE_PROTO, CELL_KIND_BYTES, fn)
            if expected_kind == CELL_KIND_STRING:
                return _make_bytes_decoder(
                    ctx, _TYPE_ENUM, CELL_KIND_STRING, _make_utf8_parser(fn)
                )
    raise ValueError(f"Unsupported type plan spec: {spec!r}")


def _resolve_total_cells(
    buf_len: int, num_rows: int, num_cols: int, total_cells: int | None
) -> int:
    if total_cells is None:
        if buf_len % CELL_BYTE_SIZE != 0:
            raise ValueError(
                f"cells_buf length {buf_len} is not a multiple of {CELL_BYTE_SIZE}"
            )
        total = buf_len // CELL_BYTE_SIZE
    elif total_cells < 0 or buf_len < total_cells * CELL_BYTE_SIZE:
        raise ValueError(
            f"cells_buf length {buf_len} is smaller than "
            f"total_cells * {CELL_BYTE_SIZE} ({total_cells * CELL_BYTE_SIZE})"
        )
    else:
        total = total_cells

    top_cells = num_rows * num_cols
    if top_cells > total:
        raise ValueError(
            f"num_rows * num_cols ({top_cells}) exceeds total_cells ({total})"
        )
    return total


def decode_packed_rows(
    cells_buf: _ReadableBuffer,
    arena: _ReadableBuffer,
    num_rows: int,
    num_cols: int,
    *,
    total_cells: int | None = None,
    type_plan: Sequence[Any] | None = None,
) -> list[list[Any]]:
    """Decode a flat buffer of 24-byte ``PackedCell`` structs into Python rows."""
    if num_rows < 0 or num_cols < 0:
        raise ValueError(
            f"Invalid batch dimensions: num_rows={num_rows}, num_cols={num_cols}"
        )
    if num_rows == 0 or num_cols == 0:
        return []

    top_cells = num_rows * num_cols
    with memoryview(cells_buf) as base_view, base_view.cast("B") as raw_view:
        total = _resolve_total_cells(len(raw_view), num_rows, num_cols, total_cells)
        with raw_view[: total * CELL_BYTE_SIZE] as cells_view:
            cells_list = list(_CELL_STRUCT_ITER_UNPACK(cells_view))
            arena_bytes = arena if isinstance(arena, bytes) else bytes(arena)
            ctx = _DecodeContext(
                cells_list, cells_view, total, arena_bytes, len(arena_bytes), top_cells
            )
            if type_plan is None:
                col_decoders = [ctx.decode_untyped] * num_cols
            elif len(type_plan) != num_cols:
                raise ValueError(
                    f"type_plan length {len(type_plan)} != num_cols ({num_cols})"
                )
            else:
                col_decoders = [_compile_cell_decoder(spec, ctx) for spec in type_plan]

            if num_cols == 1:
                dec0 = col_decoders[0]
                return [
                    [
                        None
                        if (cell := cells_list[r])[0] == CELL_KIND_NULL
                        else dec0(cell, r, 0)
                    ]
                    for r in range(num_rows)
                ]

            col_indices = range(num_cols)
            return [
                [
                    None
                    if (cell := cells_list[row_start + c])[0] == CELL_KIND_NULL
                    else col_decoders[c](cell, row_start + c, 0)
                    for c in col_indices
                ]
                for row_start in range(0, top_cells, num_cols)
            ]


def serialize_headers(metadata: Sequence[tuple[str, str]] | None) -> str:
    """Validate and serialize outgoing ASCII gRPC metadata as ``key:value`` lines.

    Drops ``x-goog-api-client`` (set by the Go transport), preserves multiple
    ``x-goog-request-params`` entries, applies case-insensitive last-wins
    deduplication (sorted deterministically) to other headers, and emits the
    last non-blank ``x-goog-spanner-request-id`` last for O(1) caching in Go.
    """
    if not metadata:
        return ""

    headers: dict[str, str] = {}
    request_params: list[str] = []
    request_id = ""

    for raw_key, raw_val in metadata:
        if not isinstance(raw_key, str) or not isinstance(raw_val, str):
            raise ValueError("Native header keys and values must be ASCII strings")
        if not raw_key.isascii():
            raise ValueError(f"Invalid native header key: {raw_key!r}")
        key = raw_key.lower()
        if key == _API_CLIENT_HEADER:
            continue
        if key.endswith("-bin") or _VALID_HEADER_KEY_RE.fullmatch(key) is None:
            raise ValueError(f"Invalid native header key: {raw_key!r}")
        if _VALID_HEADER_VALUE_RE.fullmatch(raw_val) is None:
            raise ValueError(f"Invalid native header value for key: {key!r}")
        if key == REQ_ID_HEADER_KEY:
            if raw_val.strip():
                request_id = raw_val
        elif key == _REQUEST_PARAMS_HEADER:
            request_params.append(raw_val)
        else:
            headers[key] = raw_val

    lines = [f"{k}:{v}" for k, v in sorted(headers.items())]
    lines.extend(f"{_REQUEST_PARAMS_HEADER}:{v}" for v in request_params)
    if request_id:
        lines.append(f"{REQ_ID_HEADER_KEY}:{request_id}")
    return "\n".join(lines)


def normalize_timeout_ms(timeout_policy: Any) -> tuple[int, bool] | None:
    """Convert a streaming timeout policy into ``(timeout_ms, disable_timeout)``.

    Returns ``(0, True)`` when disabled (``None``, ``False``, or
    ``TimeToDeadlineTimeout(None)``), ``(0, False)`` for ``DEFAULT``/``_UNSET``,
    ``(-1, False)`` for ``0``, ``(ms, False)`` clamped to ``[1, MAX_TIMEOUT_MS]``,
    or ``None`` for other callables so the caller falls back to pure Python.
    """
    if (
        timeout_policy is gapic_v1.method.DEFAULT
        or timeout_policy is _UNSET
        or timeout_policy is _ASYNC_UNSET
    ):
        return (0, False)
    normalized = _normalize_streaming_timeout(timeout_policy)
    if normalized is None:
        return (0, True)
    if isinstance(normalized, float):
        if normalized == 0.0:
            return (-1, False)
        if normalized >= _MAX_TIMEOUT_SECONDS:
            return (MAX_TIMEOUT_MS, False)
        return (max(1, int(normalized * 1000)), False)
    return None


def _coerce_grpc_status(
    code: Any, default: grpc.StatusCode, *, allow_ok: bool = False
) -> grpc.StatusCode:
    if isinstance(code, int) and not isinstance(code, bool):
        if allow_ok and code == 0:
            return grpc.StatusCode.OK
        return _GRPC_CODE_MAP.get(code, default)
    return default


class _SyntheticGrpcError(grpc.RpcError, grpc.Call):
    """Minimal ``grpc.Call``/``grpc.RpcError`` preserving code and trailers.

    Leaves ``grpc.RpcContext`` abstract methods unimplemented, matching
    ``grpc._channel._InactiveRpcError`` (unused by ``from_grpc_error``).
    """

    def __init__(
        self,
        status_code: grpc.StatusCode,
        details: str,
        trailing_metadata: tuple[tuple[str, Any], ...],
    ) -> None:
        super().__init__()
        self._status_code = status_code
        self._details = details
        self._trailing_metadata = trailing_metadata

    def code(self) -> grpc.StatusCode:
        return self._status_code

    def details(self) -> str:
        return self._details

    def trailing_metadata(self) -> tuple[tuple[str, Any], ...]:
        return self._trailing_metadata

    def initial_metadata(self) -> tuple[tuple[str, Any], ...]:
        return ()

    def __str__(self) -> str:
        return self._details


def _parse_trailers_json(
    trailers_json: str, seen_keys: set[str]
) -> list[tuple[str, Any]]:
    try:
        parsed = json.loads(trailers_json)
    except ValueError as exc:
        _LOGGER.debug("Ignoring malformed native trailers JSON: %s", exc)
        return []
    if not isinstance(parsed, dict):
        return []

    trailers: list[tuple[str, Any]] = []
    for key, vals in parsed.items():
        lower_key = key.lower()
        if lower_key in seen_keys:
            continue
        items = vals if isinstance(vals, list) else [vals]
        is_bin = lower_key.endswith("-bin")
        for val in items:
            if not isinstance(val, str):
                continue
            if is_bin:
                try:
                    trailers.append((lower_key, base64.b64decode(val, validate=True)))
                except ValueError:
                    continue
            else:
                trailers.append((lower_key, val))
    return trailers


def _align_status_message(
    trailers: list[tuple[str, Any]], code: int, message: str
) -> list[tuple[str, Any]] | None:
    """Align the first ``grpc-status-details-bin`` message when its code matches."""
    idx = next(
        (i for i, (k, _) in enumerate(trailers) if k == _GRPC_STATUS_DETAILS_BIN),
        None,
    )
    if idx is None:
        return None
    try:
        rich = status_pb2.Status.FromString(trailers[idx][1])
    except (DecodeError, ValueError):
        return None
    if rich.code != code or rich.message == message:
        return None
    rich.message = message
    updated = list(trailers)
    updated[idx] = (_GRPC_STATUS_DETAILS_BIN, rich.SerializeToString())
    return updated


def map_grpc_error(
    error_code: Any,
    error_msg: str | None,
    *,
    retry_info_pb: bytes | None = None,
    status_pb: bytes | None = None,
    trailers_json: str | None = None,
    request_id: str | None = None,
) -> exceptions.GoogleAPICallError:
    """Map a native error into ``GoogleAPICallError`` with unpacked details."""
    grpc_status = _coerce_grpc_status(error_code, grpc.StatusCode.UNKNOWN)
    message = error_msg if error_msg is not None else _UNKNOWN_ERROR_MSG

    trailers: list[tuple[str, Any]] = []
    seen_keys: set[str] = set()
    if status_pb:
        # bytes() is zero-copy for exact bytes and snapshots bytearray/memoryview.
        trailers.append((_GRPC_STATUS_DETAILS_BIN, bytes(status_pb)))
        seen_keys.add(_GRPC_STATUS_DETAILS_BIN)
    if retry_info_pb:
        trailers.append((_RETRY_INFO_METADATA_KEY, bytes(retry_info_pb)))
        seen_keys.add(_RETRY_INFO_METADATA_KEY)
    if trailers_json:
        trailers.extend(_parse_trailers_json(trailers_json, seen_keys))

    rpc_error = _SyntheticGrpcError(grpc_status, message, tuple(trailers))
    api_error: exceptions.GoogleAPICallError | None = None
    try:
        api_error = exceptions.from_grpc_error(rpc_error)
    except (DecodeError, ValueError) as exc:
        # Go's bridge may normalize error_msg relative to the inner Status.message;
        # align the message when the code matches so rpc_status.from_call keeps details.
        aligned = (
            _align_status_message(trailers, grpc_status.value[0], message)
            if isinstance(exc, ValueError)
            else None
        )
        if aligned is not None:
            rpc_error = _SyntheticGrpcError(grpc_status, message, tuple(aligned))
            try:
                api_error = exceptions.from_grpc_error(rpc_error)
            except (DecodeError, ValueError) as retry_exc:
                exc = retry_exc
        if api_error is None:
            _LOGGER.debug("Failed to parse gRPC status details: %s", exc)
            api_error = exceptions.from_grpc_status(
                grpc_status, message, errors=(rpc_error,), response=rpc_error
            )

    if request_id:
        return _augment_error_with_request_id(api_error, request_id)
    return api_error


def _format_latency_ms(value: Any) -> str | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        fval = float(value)
    except OverflowError:
        return None
    if not math.isfinite(fval) or fval < 0.0:
        return None
    # + 0.0 collapses -0.0; fixed format avoids scientific notation for [0-9.]+ regex.
    return f"{fval + 0.0:.6f}".rstrip("0").rstrip(".") or "0"


def _build_server_timing_metadata(
    gfe_latency_ms: Any, afe_latency_ms: Any
) -> list[tuple[str, str]]:
    """Format ``server-timing`` metadata for ``MetricsTracer``."""
    parts: list[str] = []
    if (gfe := _format_latency_ms(gfe_latency_ms)) is not None:
        parts.append(f"gfet4t7; dur={gfe}")
    if (afe := _format_latency_ms(afe_latency_ms)) is not None:
        parts.append(f"afe; dur={afe}")
    return [("server-timing", ", ".join(parts))] if parts else []


def _parse_attempts_json(attempts_json: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(attempts_json)
    except ValueError as exc:
        _LOGGER.debug("Ignoring malformed native attempts JSON: %s", exc)
        return []
    if not isinstance(parsed, list):
        return []
    return [entry for entry in parsed if isinstance(entry, dict)]


def _record_single_attempt(
    metrics_tracer: Any, status_name: str, gfe_latency_ms: Any, afe_latency_ms: Any
) -> None:
    metrics_tracer.record_attempt_completion(status=status_name)
    metadata = _build_server_timing_metadata(gfe_latency_ms, afe_latency_ms)
    if status_name != grpc.StatusCode.CANCELLED.name or metadata:
        metrics_tracer.record_front_end_metrics(metadata)


def record_attempt_metrics(
    metrics_tracer: Any,
    status_name: str,
    gfe_latency_ms: float,
    afe_latency_ms: float,
    *,
    attempts_json: str | None = None,
    attempt_count: int = 0,
) -> None:
    """Record attempt completion and GFE/AFE metrics matching Go ``AttemptsJSON``.

    Go encodes every completed RPC attempt as
    ``{"code", "ms", "gfe"?, "afe"?, "rt"?}``, omitting ``gfe``/``afe`` only
    when absent (so ``0`` records ``0`` ms). When a stream ends during retry
    backoff after ``N >= 2`` attempts, ``len(entries) == attempt_count`` so all
    completed attempts are recorded verbatim without overwriting the last one.
    An extra trailing ``status_name`` attempt is recorded only when no entries
    were provided or ``len(entries) < attempt_count`` (e.g. cancelled mid-RPC).
    Attempt ``ms`` durations are not forwarded yet because ``MetricsTracer``
    computes wall-clock elapsed time on completion.
    """
    if metrics_tracer is None:
        return
    try:
        entries = _parse_attempts_json(attempts_json) if attempts_json else []
        for idx, entry in enumerate(entries):
            if idx > 0:
                metrics_tracer.record_attempt_start()
            entry_status = _coerce_grpc_status(
                entry.get("code"), grpc.StatusCode.UNKNOWN, allow_ok=True
            )
            _record_single_attempt(
                metrics_tracer, entry_status.name, entry.get("gfe"), entry.get("afe")
            )
        if not entries or (0 < attempt_count and len(entries) < attempt_count):
            if entries:
                metrics_tracer.record_attempt_start()
            _record_single_attempt(
                metrics_tracer, status_name, gfe_latency_ms, afe_latency_ms
            )
    except Exception as exc:
        _LOGGER.debug("Failed to record native core attempt metrics: %s", exc)
