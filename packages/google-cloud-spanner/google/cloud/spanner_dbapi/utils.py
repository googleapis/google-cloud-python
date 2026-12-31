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


import logging
from typing import Any, Optional

from google.cloud.spanner_dbapi.exceptions import InterfaceError
from google.cloud.spanner_v1.types.result_set import ResultSetStats

_LOGGER = logging.getLogger(__name__)


def _close_iterator(iterator: Any) -> None:
    """Close an iterator or generator if it exposes a callable ``close()``."""
    close_method = getattr(iterator, "close", None)
    if callable(close_method):
        try:
            close_method()
        except Exception as exception:
            _LOGGER.warning("Failed to close iterator: %s", exception)


def _extract_row_count_exact(result_set: Any) -> Optional[int]:
    """Return ``row_count_exact`` from ``result_set.stats``, if present."""
    stats = getattr(result_set, "stats", None)
    if isinstance(stats, ResultSetStats) and "row_count_exact" in stats:
        return stats.row_count_exact
    return None


class BufferedIterator:
    """
    An eager, in-memory iterator that consumes and buffers all rows from a
    source stream upon instantiation.

    Used when the underlying database transaction is committed and closed before
    the caller fetches results (e.g. autocommit DML with THEN RETURN / RETURNING).
    If a row is an instance of list, it is converted to a tuple to conform
    with DBAPI v2's sequence expectations.

    :type source: iterable
    :param source: A source iterable/stream of rows.
    """

    def __init__(self, source):
        self._rows = [
            tuple(row) if isinstance(row, list) else row for row in (source or ())
        ]
        self._itr = iter(self._rows)

    def __next__(self):
        return next(self._itr)

    def __iter__(self):
        return self

    def __len__(self):
        return len(self._rows)


class PeekIterator:
    """
    Peek at the first element out of an iterator for the sake of operations
    like auto-population of fields on reading the first element.
    If next's result is an instance of list, it'll be converted into a tuple to
    conform with DBAPI v2's sequence expectations.

    :type source: list
    :param source: A list of source for the Iterator.
    """

    def __init__(self, source):
        itr_src = iter(source)

        self._source: Any = None
        self._row_count_exact: Optional[int] = None
        self.__iters = []
        self.__index = 0
        self.__closed = False

        try:
            head = next(itr_src)
            # Restitch and prepare to read from multiple iterators.
            self.__iters = [iter(itr) for itr in [[head], itr_src]]
        except StopIteration:
            self._row_count_exact = _extract_row_count_exact(source)
            _close_iterator(itr_src)
        else:
            self._source = source

    @property
    def row_count_exact(self) -> Optional[int]:
        """Return exact affected row count from stream stats once received."""
        if self._row_count_exact is not None:
            return self._row_count_exact
        return _extract_row_count_exact(self._source)

    def _release_iterators(self) -> None:
        if self._source is not None:
            self._row_count_exact = _extract_row_count_exact(self._source)
            self._source = None
        iterators = self.__iters
        self.__iters = []
        self.__index = 0
        for iterator in iterators:
            _close_iterator(iterator)

    def __next__(self):
        if self.__closed:
            raise InterfaceError("Iterator is already closed.")
        if self.__index >= len(self.__iters):
            self._release_iterators()
            raise StopIteration

        iterator = self.__iters[self.__index]
        try:
            head = next(iterator)
        except StopIteration:
            # That iterator has been exhausted, try with the next one.
            self.__index += 1
            return self.__next__()
        else:
            return tuple(head) if isinstance(head, list) else head

    def __iter__(self):
        return self

    def close(self) -> None:
        """Close underlying iterators, if closeable, and mark this iterator closed."""
        self.__closed = True
        self._release_iterators()


class StreamedManyResultSets:
    """Iterator to walk through several `StreamedResultsSet` iterators.
    This type of iterator is used by `Cursor.executemany()`
    method to iterate through several `StreamedResultsSet`
    iterators like they all are merged into single iterator.
    """

    def __init__(self):
        self._iterators = []
        self._index = 0
        self._closed = False

    def add_iter(self, iterator):
        """Add new iterator into this one.
        :type iterator: :class:`google.cloud.spanner_v1.streamed.StreamedResultSet`
        :param iterator: Iterator to merge into this one.
        """
        self._iterators.append(iterator)

    def __next__(self):
        """Return the next value from the currently streamed iterator.
        If the current iterator is streamed to the end,
        start to stream the next one.
        :rtype: list
        :returns: The next result row.
        """
        if self._closed:
            raise InterfaceError("Iterator is already closed.")
        try:
            res = next(self._iterators[self._index])
        except StopIteration:
            self._index += 1
            res = self.__next__()
        except IndexError:
            raise StopIteration

        return res

    def __iter__(self):
        return self

    def close(self) -> None:
        """Close all wrapped iterators and mark this iterator closed."""
        self._closed = True
        iterators = self._iterators
        self._iterators = []
        self._index = 0
        for iterator in iterators:
            _close_iterator(iterator)
