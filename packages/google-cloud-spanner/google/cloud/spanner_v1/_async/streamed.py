# Copyright 2016 Google LLC All rights reserved.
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

"""Wrapper for streaming results."""

__CROSS_SYNC_OUTPUT__ = "google.cloud.spanner_v1.streamed"
import itertools
import operator
from collections.abc import Sequence
from typing import Any, Callable, List, NoReturn

from google.protobuf.struct_pb2 import ListValue, Value

from google.cloud import exceptions
from google.cloud.aio._cross_sync import CrossSync
from google.cloud.spanner_v1._helpers import _get_type_decoder
from google.cloud.spanner_v1.types.result_set import PartialResultSet, ResultSetMetadata
from google.cloud.spanner_v1.types.type import TypeCode


@CrossSync.convert_class(
    docstring_format_vars={
        "experimental_api": (
            "\n\n    .. warning::\n        The Spanner AsyncIO API is experimental and may be subject to breaking changes.\n",
            "",
        )
    }
)
class StreamedResultSet(object):
    """{experimental_api}Process a sequence of partial result sets into a single set of row data.

    :type response_iterator:
    :param response_iterator:
        Iterator yielding
        :class:`~google.cloud.spanner_v1.types.PartialResultSet`
        instances.

    :type source: :class:`~google.cloud.spanner_v1.snapshot.Snapshot`
    :param source: Deprecated. Snapshot from which the result set was fetched.
    """

    def __init__(
        self,
        response_iterator,
        source=None,
        column_info=None,
        lazy_decode: bool = False,
    ):
        self._response_iterator = response_iterator
        self._rows = []  # Fully-processed rows
        self._metadata = None  # Until set from first PRS
        self._stats = None  # Until set from last PRS
        self._current_row = []  # Accumulated values for incomplete row
        self._pending_chunk = None  # Incomplete value
        self._column_info = column_info  # Column information
        self._field_decoders = None
        self._lazy_decode = lazy_decode  # Return protobuf values
        self._done = False
        self._error = None
        self._closed = False

    @property
    def fields(self):
        """Field descriptors for result set columns.

        :rtype: list of :class:`~google.cloud.spanner_v1.types.StructType.Field`
        :returns: list of fields describing column names / types.
        """
        return self._metadata.row_type.fields

    @property
    def metadata(self):
        """Result set metadata

        :rtype: :class:`~google.cloud.spanner_v1.types.ResultSetMetadata`
        :returns: structure describing the results
        """
        if self._metadata:
            return ResultSetMetadata.wrap(self._metadata)
        return None

    @property
    def stats(self):
        """Result set statistics

        :rtype:
           :class:`~google.cloud.spanner_v1.types.ResultSetStats`
        :returns: structure describing status about the response
        """
        return self._stats

    @property
    def _decoders(self) -> List[Callable[[Value], Any]]:
        if self._field_decoders is None:
            if self._metadata is None:
                raise ValueError("iterator not started")
            self._field_decoders = [
                _get_type_decoder(field.type_, field.name, self._column_info)
                for field in self.fields
            ]
        return self._field_decoders

    def _merge_chunk(self, value):
        """Merge pending chunk with next value.

        :type value: :class:`~google.protobuf.struct_pb2.Value`
        :param value: continuation of chunked value from previous
                      partial result set.

        :rtype: :class:`~google.protobuf.struct_pb2.Value`
        :returns: the merged value
        """
        current_column = len(self._current_row)
        field = self.fields[current_column]
        merged = _merge_by_type(self._pending_chunk, value, field.type_)
        self._pending_chunk = None
        return merged

    def _append_to_current_row(self, values: Sequence[Value]) -> None:
        """Append cells to the in-progress partial row."""
        if self._lazy_decode:
            self._current_row.extend(values)
        else:
            start_column = len(self._current_row)
            decoders = (
                self._decoders if start_column == 0 else self._decoders[start_column:]
            )
            self._current_row.extend(map(operator.call, decoders, values))

    def _decode_lazy_rows(
        self,
        values: Sequence[Value],
        values_offset: int,
        batch_end: int,
        width: int,
    ) -> None:
        """Slice raw protobuf values into rows for lazy decoding."""
        if values_offset != 0 or batch_end != len(values):
            values = values[values_offset:batch_end]
        elif type(values) is not list:
            # Slice-materialize RepeatedCompositeContainer into a Python list once
            # (faster than iterating or slicing protobuf per row).
            values = values[:]
        if width == 1:
            rows = [[value] for value in values]
        else:
            rows = [
                values[row_start : row_start + width]
                for row_start in range(0, len(values), width)
            ]
        if not self._rows:
            self._rows = rows
        else:
            self._rows.extend(rows)

    def _decode_eager_rows(
        self,
        values: Sequence[Value],
        values_offset: int,
        batch_end: int,
        width: int,
    ) -> None:
        """Decode complete row batches into typed Python values."""
        decoders = self._decoders
        if values_offset != 0 or batch_end != len(values):
            values_iter = itertools.islice(values, values_offset, batch_end)
        else:
            values_iter = iter(values)
        if width == 1:
            decoder = decoders[0]
            rows = [[decoder(cell)] for cell in values_iter]
        elif width == 2:
            decoder_0, decoder_1 = decoders
            rows = [
                [decoder_0(cell_0), decoder_1(cell_1)]
                for cell_0, cell_1 in zip(values_iter, values_iter)
            ]
        elif width == 3:
            decoder_0, decoder_1, decoder_2 = decoders
            rows = [
                [decoder_0(cell_0), decoder_1(cell_1), decoder_2(cell_2)]
                for cell_0, cell_1, cell_2 in zip(values_iter, values_iter, values_iter)
            ]
        elif width == 4:
            decoder_0, decoder_1, decoder_2, decoder_3 = decoders
            rows = [
                [
                    decoder_0(cell_0),
                    decoder_1(cell_1),
                    decoder_2(cell_2),
                    decoder_3(cell_3),
                ]
                for cell_0, cell_1, cell_2, cell_3 in zip(
                    values_iter, values_iter, values_iter, values_iter
                )
            ]
        else:
            call = operator.call
            rows = [
                list(map(call, decoders, row)) for row in zip(*([values_iter] * width))
            ]
        if not self._rows:
            self._rows = rows
        else:
            self._rows.extend(rows)

    def _append_single_row(self, values: Sequence[Value], width: int) -> None:
        """Decode and append a single complete row on the fast path."""
        if self._lazy_decode:
            self._rows.append(values[:width])
            return
        decoders = self._decoders
        if width == 1:
            self._rows.append([decoders[0](values[0])])
        else:
            self._rows.append(list(map(operator.call, decoders, values)))

    def _complete_partial_row(self, values, width, total_values):
        """Complete a pending partial row from a previous chunk.

        :returns: The number of values consumed to complete or fill the partial row.
        """
        needed = width - len(self._current_row)
        fill_count = min(needed, total_values)
        self._append_to_current_row(values[:fill_count])
        if len(self._current_row) == width:
            self._rows.append(self._current_row)
            self._current_row = []
        return fill_count

    def _merge_values(self, values):
        """Merge values into rows.

        :type values: list or RepeatedCompositeContainer of :class:`~google.protobuf.struct_pb2.Value`
        :param values: non-chunked values from partial result set.
        """
        if not values:
            return

        width = len(self.fields)
        if width == 0:
            return

        total_values = len(values)

        if not self._current_row:
            # 1. Fast path for a single-row result (point lookup)
            if total_values == width:
                self._append_single_row(values, width)
                return

            # 2. Fast path when all rows in this chunk are complete (e.g. single PartialResultSet)
            if total_values % width == 0:
                if self._lazy_decode:
                    self._decode_lazy_rows(values, 0, total_values, width)
                else:
                    self._decode_eager_rows(values, 0, total_values, width)
                return

        # 3. Complete pending partial row from previous chunk (if any)
        values_offset = 0
        if self._current_row:
            values_offset = self._complete_partial_row(values, width, total_values)
            if self._current_row:
                return

        remaining_values = total_values - values_offset
        if remaining_values == 0:
            return

        # 4. Batch-decode complete rows
        row_count = remaining_values // width
        full_values_count = row_count * width
        batch_end = values_offset + full_values_count

        if full_values_count:
            if self._lazy_decode:
                self._decode_lazy_rows(values, values_offset, batch_end, width)
            else:
                self._decode_eager_rows(values, values_offset, batch_end, width)

        # 5. Buffer trailing partial row remainder for the next chunk (if any)
        if remaining_values > full_values_count:
            self._append_to_current_row(values[batch_end:])

    def _set_terminal_error(self, message: str) -> NoReturn:
        """Record a sticky terminal InternalServerError and raise it."""
        self._error = exceptions.InternalServerError(message)
        self._done = True
        raise self._error

    def _validate_stream_termination(self) -> None:
        """Validate that the stream did not end mid-chunk or mid-row.

        :raises: :exc:`~google.cloud.exceptions.InternalServerError`: If the
            stream ended with a pending chunked value or an incomplete row.
        """
        if self._pending_chunk is not None:
            self._set_terminal_error(
                "Stream ended while waiting for continuation of chunked value."
            )
        if self._current_row:
            self._set_terminal_error("Stream ended with an incomplete row.")

    @CrossSync.convert
    async def _consume_next(self):
        """Consume the next partial result set from the stream.

        Parse the result set into new/existing rows in :attr:`_rows`
        """
        response = await self._response_iterator.__anext__()
        response_pb = PartialResultSet.pb(response)

        if self._metadata is None:  # first response
            self._metadata = response_pb.metadata

        if response_pb.HasField("stats"):  # last response
            self._stats = response.stats

        if (response_pb.values or response_pb.chunked_value) and not self.fields:
            self._set_terminal_error("Missing row_type in PartialResultSet metadata.")

        if self._pending_chunk is not None or response_pb.chunked_value:
            values = list(response_pb.values)
            if values:
                if self._pending_chunk is not None:
                    values[0] = self._merge_chunk(values[0])
                if response_pb.chunked_value:
                    self._pending_chunk = values.pop()
            elif response_pb.chunked_value:
                self._set_terminal_error(
                    "Received chunked_value=True with empty values."
                )
        else:
            values = response_pb.values

        self._merge_values(values)

        if response_pb.last:
            self._done = True

    @CrossSync.convert
    async def _close(self) -> None:
        """Close the underlying response iterator idempotently."""
        if self._closed:
            return
        self._closed = True
        self._rows = []
        iterator = self._response_iterator
        if iterator is None:
            return
        if CrossSync.is_async:
            close_methods = ("aclose", "close", "cancel")
        else:
            close_methods = ("close", "cancel")
        try:
            for method_name in close_methods:
                close_method = getattr(iterator, method_name, None)
                if close_method is not None:
                    await CrossSync.run_if_async(close_method)
                    return
        except Exception:
            pass

    @CrossSync.convert(sync_name="__iter__")
    async def __aiter__(self):
        if self._error is not None:
            raise self._error
        try:
            while True:
                if self._closed:
                    return
                if not self._rows:
                    if self._done:
                        self._validate_stream_termination()
                        return
                    try:
                        await self._consume_next()
                    except StopAsyncIteration:
                        self._done = True
                        self._validate_stream_termination()
                        return
                iter_rows, self._rows = self._rows, []
                for row in iter_rows:
                    if self._closed:
                        return
                    yield row
                if self._done:
                    self._validate_stream_termination()
                    return
        finally:
            await self._close()

    def decode_row(self, row: Sequence[Value]) -> List[Any]:
        """Decodes a row from protobuf values to Python objects. This function
           should only be called for result sets that use ``lazy_decode=True``.
           The array that is returned by this function is the same as the array
           that would have been returned by the rows iterator if ``lazy_decode=False``.

        :returns: an array containing the decoded values of all the columns in the given row
        """
        if (
            type(row) is not list
            and type(row) is not tuple
            and not hasattr(row, "__len__")
        ):
            raise TypeError("row", "row must be an array of protobuf values")
        decoders = self._field_decoders
        if decoders is None:
            decoders = self._decoders
        # Guard because map() stops at the shortest iterable instead of raising
        # on extra elements.
        if len(row) > len(decoders):
            raise IndexError("list index out of range")
        return list(map(operator.call, decoders, row))

    def decode_column(self, row: Sequence[Value], column_index: int) -> Any:
        """Decodes a column from a protobuf value to a Python object. This function
           should only be called for result sets that use ``lazy_decode=True``.
           The object that is returned by this function is the same as the object
           that would have been returned by the rows iterator if ``lazy_decode=False``.

        :returns: the decoded column value
        """
        if (
            type(row) is not list
            and type(row) is not tuple
            and not hasattr(row, "__len__")
        ):
            raise TypeError("row", "row must be an array of protobuf values")
        decoders = self._field_decoders
        if decoders is None:
            decoders = self._decoders
        cell = row[column_index]
        return decoders[column_index](cell)

    @CrossSync.convert
    async def one(self):
        """Return exactly one result, or raise an exception.

        :raises: :exc:`NotFound`: If there are no results.
        :raises: :exc:`ValueError`: If there are multiple results.
        :raises: :exc:`RuntimeError`: If consumption has already occurred,
            in whole or in part.
        """
        answer = await self.one_or_none()
        if answer is None:
            raise exceptions.NotFound("No rows matched the given query.")
        return answer

    @CrossSync.convert
    async def one_or_none(self):
        """Return exactly one result, or None if there are no results.

        :raises: :exc:`ValueError`: If there are multiple results.
        :raises: :exc:`RuntimeError`: If consumption has already occurred,
            in whole or in part.
        :raises: :exc:`~google.cloud.exceptions.InternalServerError`: If the
            stream ended with a pending chunked value or an incomplete row.
        """
        # Sanity check: Has consumption of this query already started?
        # If it has, then this is an exception.
        if self._metadata is not None:
            raise RuntimeError(
                "Can not call `.one` or `.one_or_none` after "
                "stream consumption has already started."
            )

        if self._error is not None:
            raise self._error
        if self._closed:
            return None

        try:
            while not self._done and len(self._rows) < 2:
                try:
                    await self._consume_next()
                except StopAsyncIteration:
                    self._done = True
                    break

            if self._done:
                self._validate_stream_termination()

            if len(self._rows) == 1:
                return self._rows.pop()
            if not self._rows:
                return None
            raise ValueError("Expected one result; got more.")
        finally:
            await self._close()

    @CrossSync.convert
    async def to_dict_list(self):
        """Return the result of a query as a list of dictionaries.
        In each dictionary the key is the column name and the value is the
        value of the that column in a given row.

        :rtype:
           :class:`list of dict`
        :returns: result rows as a list of dictionaries
        """
        rows = []
        column_names = None
        try:
            async for row in self:
                if column_names is None:
                    column_names = [
                        column.name for column in self._metadata.row_type.fields
                    ]
                rows.append(dict(zip(column_names, row)))
        finally:
            await self._close()
        return rows


class Unmergeable(ValueError):
    """Unable to merge two values.

    :type lhs: :class:`~google.protobuf.struct_pb2.Value`
    :param lhs: pending value to be merged

    :type rhs: :class:`~google.protobuf.struct_pb2.Value`
    :param rhs: remaining value to be merged

    :type type_: :class:`~google.cloud.spanner_v1.types.Type`
    :param type_: field type of values being merged
    """

    def __init__(self, lhs, rhs, type_):
        message = "Cannot merge %s values: %s %s" % (
            TypeCode(type_.code),
            lhs,
            rhs,
        )
        super(Unmergeable, self).__init__(message)


def _unmergeable(lhs, rhs, type_):
    """Helper for '_merge_by_type'."""
    raise Unmergeable(lhs, rhs, type_)


def _merge_float64(lhs, rhs, type_):
    """Helper for '_merge_by_type'."""
    lhs_kind = lhs.WhichOneof("kind")
    if lhs_kind == "string_value":
        return Value(string_value=lhs.string_value + rhs.string_value)
    rhs_kind = rhs.WhichOneof("kind")
    array_continuation = (
        lhs_kind == "number_value"
        and rhs_kind == "string_value"
        and rhs.string_value == ""
    )
    if array_continuation:
        return lhs
    raise Unmergeable(lhs, rhs, type_)


def _merge_string(lhs, rhs, type_):
    """Helper for '_merge_by_type'."""
    return Value(string_value=lhs.string_value + rhs.string_value)


_UNMERGEABLE_TYPES = (TypeCode.BOOL,)


def _merge_array(lhs, rhs, type_):
    """Helper for '_merge_by_type'."""
    element_type = type_.array_element_type
    if element_type.code in _UNMERGEABLE_TYPES:
        # Individual values cannot be merged, just concatenate
        lhs.list_value.values.extend(rhs.list_value.values)
        return lhs
    lhs, rhs = list(lhs.list_value.values), list(rhs.list_value.values)

    # Sanity check: If either list is empty, short-circuit.
    # This is effectively a no-op.
    if not len(lhs) or not len(rhs):
        return Value(list_value=ListValue(values=(lhs + rhs)))

    first = rhs.pop(0)
    if first.HasField("null_value"):  # can't merge
        lhs.append(first)
    else:
        last = lhs.pop()
        if last.HasField("null_value"):
            lhs.append(last)
            lhs.append(first)
        else:
            try:
                merged = _merge_by_type(last, first, element_type)
            except Unmergeable:
                lhs.append(last)
                lhs.append(first)
            else:
                lhs.append(merged)
    return Value(list_value=ListValue(values=(lhs + rhs)))


def _merge_struct(lhs, rhs, type_):
    """Helper for '_merge_by_type'."""
    fields = type_.struct_type.fields
    lhs, rhs = list(lhs.list_value.values), list(rhs.list_value.values)

    # Sanity check: If either list is empty, short-circuit.
    # This is effectively a no-op.
    if not len(lhs) or not len(rhs):
        return Value(list_value=ListValue(values=(lhs + rhs)))

    candidate_type = fields[len(lhs) - 1].type_
    first = rhs.pop(0)
    if first.HasField("null_value") or candidate_type.code in _UNMERGEABLE_TYPES:
        lhs.append(first)
    else:
        last = lhs.pop()
        if last.HasField("null_value"):
            lhs.append(last)
            lhs.append(first)
        else:
            try:
                merged = _merge_by_type(last, first, candidate_type)
            except Unmergeable:
                lhs.append(last)
                lhs.append(first)
            else:
                lhs.append(merged)
    return Value(list_value=ListValue(values=lhs + rhs))


_MERGE_BY_TYPE = {
    TypeCode.ARRAY: _merge_array,
    TypeCode.BOOL: _unmergeable,
    TypeCode.BYTES: _merge_string,
    TypeCode.DATE: _merge_string,
    TypeCode.FLOAT64: _merge_float64,
    TypeCode.FLOAT32: _merge_float64,
    TypeCode.INT64: _merge_string,
    TypeCode.STRING: _merge_string,
    TypeCode.STRUCT: _merge_struct,
    TypeCode.TIMESTAMP: _merge_string,
    TypeCode.NUMERIC: _merge_string,
    TypeCode.JSON: _merge_string,
    TypeCode.PROTO: _merge_string,
    TypeCode.INTERVAL: _merge_string,
    TypeCode.ENUM: _merge_string,
    TypeCode.UUID: _merge_string,
}


def _merge_by_type(lhs, rhs, type_):
    """Helper for '_merge_chunk'."""
    merger = _MERGE_BY_TYPE[type_.code]
    return merger(lhs, rhs, type_)
