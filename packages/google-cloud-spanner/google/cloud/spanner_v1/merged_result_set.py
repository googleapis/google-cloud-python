# Copyright 2024 Google LLC All rights reserved.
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
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from queue import Empty, Full, Queue
from threading import Event, Lock
from typing import TYPE_CHECKING, Any

from google.cloud.spanner_v1._opentelemetry_tracing import trace_call
from google.cloud.spanner_v1.metrics.metrics_capture import MetricsCapture

if TYPE_CHECKING:
    from google.cloud.spanner_v1.database import BatchSnapshot

_LOGGER = logging.getLogger(__name__)

QUEUE_SIZE_PER_WORKER = 32
MAX_PARALLELISM = 16
_QUEUE_PUT_TIMEOUT_SECONDS = 0.05


class PartitionExecutor:
    """
    Executor that executes single partition on a separate thread and inserts
    rows in the queue
    """

    def __init__(
        self, batch_snapshot, partition_id, merged_result_set, lazy_decode=False
    ):
        self._batch_snapshot: BatchSnapshot = batch_snapshot
        self._partition_id = partition_id
        self._merged_result_set: MergedResultSet = merged_result_set
        self._lazy_decode = lazy_decode
        self._queue: Queue[PartitionExecutorResult] = merged_result_set._queue

    def run(self):
        observability_options = getattr(
            self._batch_snapshot, "observability_options", {}
        )
        results = None
        try:
            with (
                trace_call(
                    "CloudSpanner.PartitionExecutor.run",
                    observability_options=observability_options,
                ),
                MetricsCapture(),
            ):
                results = self.__run()
        except BaseException as ex:
            self._merged_result_set._record_worker_outcome(results, is_exception=True)
            self._put_or_stop(PartitionExecutorResult(exception=ex))
        finally:
            self._close_stream(results)
            self._merged_result_set._record_worker_outcome(results, finished=True)
            self._put_or_stop(PartitionExecutorResult(is_last=True))

    def __run(self):
        if self._merged_result_set._stop_event.is_set():
            return None
        results = self._batch_snapshot.process_query_batch(
            self._partition_id, lazy_decode=self._lazy_decode
        )
        for row in results:
            if self._merged_result_set._stop_event.is_set():
                return results
            if self._merged_result_set._metadata is None:
                self._set_metadata(results)
            if not self._put_or_stop(PartitionExecutorResult(data=row)):
                return results
        # Special case: The result set did not return any rows.
        # Push the metadata to the merged result set.
        if (
            self._merged_result_set._metadata is None
            and getattr(results, "metadata", None) is not None
        ):
            self._set_metadata(results)
        return results

    def _put_or_stop(self, item: "PartitionExecutorResult") -> bool:
        while not self._merged_result_set._stop_event.is_set():
            try:
                self._queue.put(item, timeout=_QUEUE_PUT_TIMEOUT_SECONDS)
                return True
            except Full:
                continue
        return False

    @staticmethod
    def _close_stream(results: Any) -> None:
        close_fn = getattr(results, "close", None)
        if callable(close_fn):
            try:
                close_fn()
            except Exception as ex:
                _LOGGER.debug("Failed to close partition result stream: %s", ex)

    def _set_metadata(self, results, is_exception=False):
        self._merged_result_set._record_worker_outcome(
            results, is_exception=is_exception
        )


@dataclass
class PartitionExecutorResult:
    data: Any = None
    exception: BaseException = None
    is_last: bool = False


class MergedResultSet:
    """
    Executes multiple partitions on different threads and then combines the
    results from multiple queries using a synchronized queue. The order of the
    records in the MergedResultSet is not guaranteed.
    """

    def __init__(
        self, batch_snapshot, partition_ids, max_parallelism, lazy_decode=False
    ):
        if max_parallelism < 0:
            raise ValueError("max_parallelism must be non-negative")

        self._result_set = None
        self._exception = None
        self._metadata = None
        self.metadata_event = Event()
        self.metadata_lock = Lock()
        self._stop_event = Event()
        self._close_lock = Lock()
        self._closed = False
        self._executor = None

        partition_ids_count = len(partition_ids)
        self._finished_count_down_latch = partition_ids_count
        self._remaining_workers = partition_ids_count

        if partition_ids_count == 0:
            self._queue = Queue(maxsize=1)
            self._closed = True
            self.metadata_event.set()
            return

        parallelism = min(MAX_PARALLELISM, partition_ids_count)
        if max_parallelism != 0:
            parallelism = min(partition_ids_count, max_parallelism)
        self._queue = Queue(maxsize=QUEUE_SIZE_PER_WORKER * parallelism)

        partition_executors = [
            PartitionExecutor(batch_snapshot, partition_id, self, lazy_decode)
            for partition_id in partition_ids
        ]
        self._executor = ThreadPoolExecutor(max_workers=parallelism)
        try:
            for partition_executor in partition_executors:
                self._executor.submit(partition_executor.run)
        except BaseException:
            self.close()
            raise
        self._executor.shutdown(False)

    def _record_worker_outcome(
        self, results: Any, is_exception: bool = False, finished: bool = False
    ) -> None:
        with self.metadata_lock:
            if (
                not is_exception
                and self._metadata is None
                and results is not None
                and getattr(results, "metadata", None) is not None
            ):
                self._metadata = results.metadata
                self._result_set = results
                self.metadata_event.set()
            if finished and self._remaining_workers > 0:
                self._remaining_workers -= 1
                if self._remaining_workers == 0:
                    self.metadata_event.set()

    def close(self) -> None:
        """Stop background partition workers, drain buffered items, and unblock consumers."""
        with self._close_lock:
            if self._closed:
                return
            self._closed = True
            self._stop_event.set()
            self.metadata_event.set()
            if self._executor is not None:
                self._executor.shutdown(wait=False, cancel_futures=True)
            while True:
                try:
                    self._queue.get_nowait()
                except Empty:
                    break
            try:
                self._queue.put_nowait(PartitionExecutorResult(is_last=True))
            except Full:
                _LOGGER.debug("Result queue full while posting shutdown sentinel")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __iter__(self):
        return self

    def __next__(self):
        if self._exception is not None:
            raise self._exception
        if self._closed:
            raise StopIteration
        while True:
            partition_result = self._queue.get()
            if partition_result.exception is not None:
                self._exception = partition_result.exception
                self.close()
                raise self._exception
            if partition_result.is_last:
                if self._closed:
                    raise StopIteration
                self._finished_count_down_latch -= 1
                if self._finished_count_down_latch == 0:
                    self.close()
                    raise StopIteration
            elif self._closed:
                raise StopIteration
            else:
                return partition_result.data

    @property
    def metadata(self):
        self.metadata_event.wait()
        return self._metadata

    @property
    def stats(self):
        # TODO: Implement
        return None

    def decode_row(self, row: []) -> []:
        """Decodes a row from protobuf values to Python objects. This function
           should only be called for result sets that use ``lazy_decoding=True``.
           The array that is returned by this function is the same as the array
           that would have been returned by the rows iterator if ``lazy_decoding=False``.

        :returns: an array containing the decoded values of all the columns in the given row
        """
        if self._result_set is None:
            raise ValueError("iterator not started")
        return self._result_set.decode_row(row)

    def decode_column(self, row: [], column_index: int):
        """Decodes a column from a protobuf value to a Python object. This function
           should only be called for result sets that use ``lazy_decoding=True``.
           The object that is returned by this function is the same as the object
           that would have been returned by the rows iterator if ``lazy_decoding=False``.

        :returns: the decoded column value
        """
        if self._result_set is None:
            raise ValueError("iterator not started")
        return self._result_set.decode_column(row, column_index)
