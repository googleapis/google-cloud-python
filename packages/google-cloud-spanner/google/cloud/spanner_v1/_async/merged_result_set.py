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

import asyncio
import collections
import contextlib
from typing import (
    TYPE_CHECKING,
    Any,
    Deque,
    Iterable,
    List,
    NoReturn,
    Optional,
    Sequence,
)

from google.api_core.exceptions import Cancelled

from google.cloud.spanner_v1._opentelemetry_tracing import trace_call
from google.cloud.spanner_v1.merged_result_set import (
    MAX_PARALLELISM,
    QUEUE_SIZE_PER_WORKER,
)

if TYPE_CHECKING:  # pragma: NO COVER
    from google.cloud.spanner_v1._async.database import BatchSnapshot
    from google.cloud.spanner_v1.types.result_set import ResultSetMetadata

_PARTITION_DONE = object()
_WAKEUP = object()


class MergedResultSet:
    """Executes multiple partitions concurrently and yields rows asynchronously.

    .. warning::
        The Spanner AsyncIO API is experimental and may be subject to
        breaking changes.

    This class is an async iterator and async context manager (``async with``).
    Use ``async with`` or call ``await close()`` if stopping iteration early so
    background partition tasks are cancelled. Cancelling a read (for example
    with ``asyncio.wait_for()``) closes the result set and raises ``Cancelled``
    on subsequent reads. The order of yielded records is not guaranteed, and a
    single instance is not safe for concurrent ``__anext__()`` calls from
    multiple tasks.
    """

    def __init__(
        self,
        batch_snapshot: "BatchSnapshot",
        partition_ids: Iterable[Any],
        max_parallelism: int = 0,
        lazy_decode: bool = False,
    ) -> None:
        """Initialize an async merged result set over partitioned query results.

        :type batch_snapshot: :class:`~google.cloud.spanner_v1._async.database.BatchSnapshot`
        :param batch_snapshot: The batch snapshot used to execute partitions.

        :type partition_ids: Iterable[Any]
        :param partition_ids: Partition tokens or batches returned by
            :meth:`~google.cloud.spanner_v1._async.database.BatchSnapshot.generate_query_batches`.

        :type max_parallelism: int
        :param max_parallelism: Maximum number of partitions to execute
            concurrently. ``0`` defaults to ``MAX_PARALLELISM``.

        :type lazy_decode: bool
        :param lazy_decode: If ``True``, defer decoding protobuf row values
            until :meth:`decode_row` or :meth:`decode_column` is called.

        :raises TypeError: If ``max_parallelism`` is not an ``int`` (or is a ``bool``).
        :raises ValueError: If ``max_parallelism`` is negative.
        """
        if isinstance(max_parallelism, bool) or not isinstance(max_parallelism, int):
            raise TypeError("max_parallelism must be an integer")
        if max_parallelism < 0:
            raise ValueError("max_parallelism must be non-negative")

        self._batch_snapshot = batch_snapshot
        self._lazy_decode = lazy_decode
        self._result_set: Any = None
        self._metadata: Optional["ResultSetMetadata"] = None
        self._exception: Optional[BaseException] = None
        self._exception_raised = False
        self._partitions: Deque[Any] = collections.deque(partition_ids)
        self._remaining_partitions = len(self._partitions)
        self._closed = self._remaining_partitions == 0
        self._workers_cancelled = False
        self._tasks: List[asyncio.Task[None]] = []
        self._queue: Optional[asyncio.Queue[Any]] = None

        limit = MAX_PARALLELISM if max_parallelism == 0 else max_parallelism
        self._parallelism = min(self._remaining_partitions, limit)

    def _ensure_started(self) -> asyncio.Queue[Any]:
        if self._queue is None:
            queue: asyncio.Queue[Any] = asyncio.Queue(
                maxsize=QUEUE_SIZE_PER_WORKER * self._parallelism
            )
            self._queue = queue
            for _ in range(self._parallelism):
                task = asyncio.create_task(self._run_worker(queue))
                task.add_done_callback(self._on_worker_done)
                self._tasks.append(task)
        return self._queue

    @staticmethod
    def _wake_consumer(queue: Optional[asyncio.Queue[Any]]) -> None:
        if queue is not None and queue.empty():
            queue.put_nowait(_WAKEUP)

    def _cancel_workers(self) -> None:
        if self._workers_cancelled:
            return
        self._workers_cancelled = True
        current_task = asyncio.current_task()
        for task in self._tasks:
            if not task.done() and task is not current_task:
                task.cancel()

    def _fail(self, error: BaseException) -> None:
        if not self._closed and self._exception is None:
            self._exception = error
            self._partitions.clear()
            self._cancel_workers()
            self._wake_consumer(self._queue)

    def _on_worker_done(self, task: asyncio.Task[None]) -> None:
        if task.cancelled():
            self._fail(Cancelled("Partition query was cancelled."))
            return
        error = task.exception()
        if error is not None:
            self._fail(error)

    def _set_metadata(self, result_set: Any) -> None:
        metadata = getattr(result_set, "metadata", None)
        if metadata is not None:
            self._metadata = metadata
            self._result_set = result_set

    async def _run_worker(self, queue: asyncio.Queue[Any]) -> None:
        observability_options = getattr(
            self._batch_snapshot, "observability_options", {}
        )
        while self._partitions:
            partition_id = self._partitions.popleft()
            await self._execute_partition(partition_id, queue, observability_options)

    async def _execute_partition(
        self,
        partition_id: Any,
        queue: asyncio.Queue[Any],
        observability_options: Any,
    ) -> None:
        try:
            with trace_call(
                "CloudSpanner.PartitionExecutor.run",
                observability_options=observability_options,
            ):
                result_set = await self._batch_snapshot.process_query_batch(
                    partition_id, lazy_decode=self._lazy_decode
                )
                async with contextlib.aclosing(
                    result_set.__aiter__()
                ) as stream_iterator:
                    async for row in stream_iterator:
                        if self._metadata is None:
                            self._set_metadata(result_set)
                        await queue.put(row)
                if self._metadata is None:
                    self._set_metadata(result_set)
        except Exception as error:
            self._fail(error)
            return

        await queue.put(_PARTITION_DONE)

    async def _raise_exception(self, exception: BaseException) -> NoReturn:
        await self.close()
        if self._exception_raised:
            raise exception.with_traceback(None)
        self._exception_raised = True
        raise exception

    def __aiter__(self) -> "MergedResultSet":
        return self

    async def __anext__(self) -> Any:
        while True:
            if self._exception is not None and (
                self._queue is None or self._queue.empty()
            ):
                await self._raise_exception(self._exception)
            if self._closed:
                await self.close()
                raise StopAsyncIteration

            queue = self._ensure_started()
            try:
                item = await queue.get()
            except asyncio.CancelledError:
                self._fail(Cancelled("Partition query was cancelled."))
                await self.close()
                raise
            if item is _WAKEUP or self._closed:
                continue
            if item is _PARTITION_DONE:
                self._remaining_partitions -= 1
                if self._remaining_partitions == 0:
                    await self.close()
            else:
                return item

    async def close(self) -> None:
        """Close the result set and cancel any running partition tasks."""
        if not self._closed:
            self._closed = True
            self._partitions.clear()
            self._wake_consumer(self._queue)
            self._queue = None
            self._cancel_workers()
        tasks = [task for task in self._tasks if not task.done()]
        if tasks:
            await asyncio.wait(tasks)
        self._tasks = []

    aclose = close

    async def __aenter__(self) -> "MergedResultSet":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()

    @property
    def metadata(self) -> Optional["ResultSetMetadata"]:
        """Return result set metadata once iteration has started, or ``None`` if unavailable."""
        return self._metadata

    @property
    def stats(self) -> None:
        """Return result set statistics (currently unimplemented)."""
        return None

    def decode_row(self, row: Sequence[Any]) -> List[Any]:
        """Decode a row from protobuf values to Python objects.

        This function should only be called for result sets that use
        ``lazy_decode=True``.
        """
        if self._result_set is None:
            raise ValueError("iterator not started")
        return self._result_set.decode_row(row)

    def decode_column(self, row: Sequence[Any], column_index: int) -> Any:
        """Decode a column from a protobuf value to a Python object.

        This function should only be called for result sets that use
        ``lazy_decode=True``.
        """
        if self._result_set is None:
            raise ValueError("iterator not started")
        return self._result_set.decode_column(row, column_index)
