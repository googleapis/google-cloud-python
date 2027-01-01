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

"""Incremental SHA-256 checksum for raw Spanner protobuf result rows and schemas."""

import hashlib
import math
import struct
from collections.abc import Callable, Sequence
from typing import Any, Optional, Union

from google.protobuf.message import Message
from google.protobuf.struct_pb2 import Value

from google.cloud.spanner_v1.types import StructType, TypeCode

_STRUCT_TYPE_PB = StructType.pb()

# Cache TypeCode integer values so _update_type compares raw protobuf ints
# directly without proto.Enum wrapper overhead on every schema column.
_TYPE_CODE_ARRAY = int(TypeCode.ARRAY)
_TYPE_CODE_STRUCT = int(TypeCode.STRUCT)
_TYPE_CODE_PROTO = int(TypeCode.PROTO)
_TYPE_CODE_ENUM = int(TypeCode.ENUM)

# Calling text.encode() on a 10 MB string allocates a second 10+ MB bytes
# object in memory just to pass it to SHA-256. For strings longer than this
# threshold, we encode and hash 65,536 characters at a time so the temporary
# UTF-8 buffer stays small.
_STRING_CHUNK_SIZE = 65536

# Prebuilt (tag, length) headers for lengths 0..255 so common short strings,
# rows, and arrays skip struct.pack() and a per-item bytes allocation.
_HEADER_CACHE_SIZE = 256

# Big-endian (">") packers for deterministic framing headers before each item:
#   >BQ  = 1-byte tag + unsigned 64-bit count/length (strings, lists, structs, rows)
#   >Bd  = 1-byte tag + 64-bit IEEE 754 float (number_value)
#   >Bii = 1-byte tag + two signed 32-bit ints (Type.code and Type.type_annotation)
_PACK_TAG_UINT64 = struct.Struct(">BQ").pack
_PACK_TAG_DOUBLE = struct.Struct(">Bd").pack
_PACK_TYPE_HEADER = struct.Struct(">Bii").pack

# Arbitrary, unique 1-byte type markers written ahead of each item so different
# kinds (such as false vs 0.0 vs "" vs null vs unset) can never hash to the
# same bytes. Grouped into 0x00..0x07 for Value kinds and 0x10..0x12 for
# schema/row boundaries.
_TAG_UNSET_BYTES = b"\x00"
_TAG_NULL_BYTES = b"\x01"
_TAG_NUMBER = 0x02
_TAG_STRING = 0x03
_TAG_BOOL_FALSE_BYTES = b"\x04"
_TAG_BOOL_TRUE_BYTES = b"\x05"
_TAG_STRUCT = 0x06
_TAG_LIST = 0x07
_TAG_STRUCT_TYPE = 0x10
_TAG_ROW = 0x11
_TAG_TYPE = 0x12

# Single packed NaN bit pattern so any NaN variant hashes identically.
_TAG_NAN_BYTES = _PACK_TAG_DOUBLE(_TAG_NUMBER, math.nan)

_STRING_HEADERS = tuple(
    _PACK_TAG_UINT64(_TAG_STRING, length) for length in range(_HEADER_CACHE_SIZE)
)
_ROW_HEADERS = tuple(
    _PACK_TAG_UINT64(_TAG_ROW, length) for length in range(_HEADER_CACHE_SIZE)
)
_LIST_HEADERS = tuple(
    _PACK_TAG_UINT64(_TAG_LIST, length) for length in range(_HEADER_CACHE_SIZE)
)


def _update_string(text: str, update: Callable[[bytes], None]) -> None:
    """Hash a string prefixed by its character count and UTF-8 bytes.

    Prefixing with ``len(text)`` (character count) instead of byte length avoids
    a second pass over multi-MB strings, and still prevents concatenation
    collisions such as ``["ab", "c"]`` vs ``["a", "bc"]`` because UTF-8
    character boundaries cannot overlap.
    """
    length = len(text)
    update(
        _STRING_HEADERS[length]
        if length < _HEADER_CACHE_SIZE
        else _PACK_TAG_UINT64(_TAG_STRING, length)
    )
    if length <= _STRING_CHUNK_SIZE:
        if length:
            update(text.encode())
        return
    for offset in range(0, length, _STRING_CHUNK_SIZE):
        update(text[offset : offset + _STRING_CHUNK_SIZE].encode())


def _update_type(field_type: Any, update: Callable[[bytes], None]) -> None:
    """Hash a raw protobuf ``Type`` message.

    Expects an unwrapped protobuf ``Type`` message (not a proto-plus wrapper).
    Only hashes the fields applicable to ``field_type.code`` so unused default
    subfields do not affect the digest.
    """
    code = field_type.code
    update(_PACK_TYPE_HEADER(_TAG_TYPE, code, field_type.type_annotation))
    if code == _TYPE_CODE_ARRAY:
        _update_type(field_type.array_element_type, update)
    elif code == _TYPE_CODE_STRUCT:
        _update_struct_type(field_type.struct_type, update)
    elif code == _TYPE_CODE_PROTO or code == _TYPE_CODE_ENUM:
        _update_string(field_type.proto_type_fqn, update)


def _update_struct_type(struct_type: Any, update: Callable[[bytes], None]) -> None:
    """Hash a raw protobuf ``StructType`` message field by field."""
    fields = struct_type.fields
    update(_PACK_TAG_UINT64(_TAG_STRUCT_TYPE, len(fields)))
    for field in fields:
        _update_string(field.name, update)
        _update_type(field.type_, update)


def _update_values(values: Sequence[Value], update: Callable[[bytes], None]) -> None:
    """Hash a sequence of protobuf ``Value`` objects."""
    string_headers = _STRING_HEADERS
    list_headers = _LIST_HEADERS
    pack_tag_uint64 = _PACK_TAG_UINT64
    pack_tag_double = _PACK_TAG_DOUBLE
    for value in values:
        # Most Spanner columns arrive as non-empty wire strings (INT64, STRING,
        # TIMESTAMP, DATE, NUMERIC, BYTES, etc.). Reading an unset string_value
        # returns "" without mutating the message, letting us skip the slower
        # WhichOneof("kind") lookup on the common path.
        text = value.string_value
        if text:
            length = len(text)
            if length < _HEADER_CACHE_SIZE:
                update(string_headers[length])
                update(text.encode())
            else:
                _update_string(text, update)
            continue

        kind = value.WhichOneof("kind")
        if kind == "string_value":
            update(string_headers[0])
        elif kind == "null_value":
            update(_TAG_NULL_BYTES)
        elif kind == "number_value":
            number = value.number_value
            if number != number:
                # Collapse all NaN bit patterns to one canonical value.
                update(_TAG_NAN_BYTES)
            else:
                # Packing as double preserves finite values, +-inf, and +0.0 vs -0.0.
                update(pack_tag_double(_TAG_NUMBER, number))
        elif kind == "bool_value":
            update(_TAG_BOOL_TRUE_BYTES if value.bool_value else _TAG_BOOL_FALSE_BYTES)
        elif kind == "list_value":
            elements = value.list_value.values
            element_count = len(elements)
            update(
                list_headers[element_count]
                if element_count < _HEADER_CACHE_SIZE
                else pack_tag_uint64(_TAG_LIST, element_count)
            )
            _update_values(elements, update)
        elif kind == "struct_value":
            fields = value.struct_value.fields
            update(pack_tag_uint64(_TAG_STRUCT, len(fields)))
            # Protobuf map iteration order is not deterministic, so sort keys first.
            for field_name in sorted(fields):
                _update_string(field_name, update)
                _update_values((fields[field_name],), update)
        else:
            # Unset Value (no oneof field set), kept distinct from explicit null_value.
            update(_TAG_UNSET_BYTES)


class ValueChecksumHasher:
    """Incremental SHA-256 hasher for result schemas and raw protobuf rows.

    Feeds ``ResultSetMetadata.row_type`` schemas and wire ``Value`` rows directly
    into a running SHA-256 digest so transaction retries can detect data or schema
    changes without decoding rows first. Every item is prefixed with its type tag
    and length/count so boundaries and value types cannot collide.

    ``row_type`` accepts either a proto-plus
    :class:`~google.cloud.spanner_v1.types.StructType` wrapper or its underlying
    raw protobuf ``StructType`` message. Calls to :meth:`update_row_type` and
    :meth:`update_row` are hashed in the order called, supporting both single
    result sets and sequential multi-result-set executions.
    """

    __slots__ = ("_hasher", "_update", "_row_count")

    def __init__(self, row_type: Optional[Union[StructType, Message]] = None) -> None:
        self._hasher = hashlib.sha256(usedforsecurity=False)
        self._update = self._hasher.update
        self._row_count: int = 0
        if row_type is not None:
            self.update_row_type(row_type)

    @property
    def row_count(self) -> int:
        """Return the number of rows added so far."""
        return self._row_count

    def update_row_type(self, row_type: Union[StructType, Message]) -> None:
        """Hash a ``ResultSetMetadata.row_type`` schema into the checksum.

        Accepts either a proto-plus
        :class:`~google.cloud.spanner_v1.types.StructType` wrapper or an
        unwrapped raw protobuf ``StructType`` message.
        """
        if isinstance(row_type, StructType):
            raw_row_type = StructType.pb(row_type)
        elif isinstance(row_type, _STRUCT_TYPE_PB):
            raw_row_type = row_type
        else:
            raise TypeError(
                f"row_type must be a StructType, got {type(row_type).__name__}"
            )
        _update_struct_type(raw_row_type, self._update)

    def update_row(self, row: Sequence[Value]) -> None:
        """Hash one row of raw protobuf ``Value`` elements into the checksum.

        Rejects invalid container types (including strings and bytes) without
        changing hasher state. Non-``Value`` elements raise ``TypeError``,
        leaving ``row_count`` unchanged and the digest state unspecified.
        """
        # Fast-path list/tuple to avoid abc.Sequence check overhead on every row.
        if type(row) is not list and type(row) is not tuple:
            if isinstance(row, (str, bytes, bytearray, memoryview)) or not isinstance(
                row, Sequence
            ):
                raise TypeError(
                    f"row must be a sequence of protobuf Value instances, "
                    f"got {type(row).__name__}"
                )
        column_count = len(row)
        update = self._update
        update(
            _ROW_HEADERS[column_count]
            if column_count < _HEADER_CACHE_SIZE
            else _PACK_TAG_UINT64(_TAG_ROW, column_count)
        )
        try:
            _update_values(row, update)
        except AttributeError as error:
            raise TypeError("row elements must be protobuf Value instances") from error
        self._row_count += 1

    def digest(self) -> bytes:
        """Return the current 32-byte SHA-256 digest without changing state."""
        return self._hasher.digest()

    def __eq__(self, other: object) -> bool:
        if other is self:
            return True
        if not isinstance(other, ValueChecksumHasher):
            return NotImplemented
        return (
            self._row_count == other._row_count
            and self._hasher.digest() == other._hasher.digest()
        )

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(row_count={self._row_count}, "
            f"digest={self._hasher.hexdigest()[:16]!r})"
        )
