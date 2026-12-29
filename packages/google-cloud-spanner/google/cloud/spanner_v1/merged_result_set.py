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
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from queue import Empty, Full, Queue
from threading import Event, Lock
from typing import TYPE_CHECKING, Any, Optional

from google.cloud.spanner_v1._opentelemetry_tracing import trace_call
from google.cloud.spanner_v1.metrics.metrics_capture import MetricsCapture

if TYPE_CHECKING:  # pragma: NO COVER
    from google.cloud.spanner_v1.database import BatchSnapshot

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
        self._stop_event: Event = merged_result_set._stop_event

    def run(self):
        results = None
        try:
            if self._stop_event.is_set():
                return
            observability_options = getattr(
                self._batch_snapshot, "observability_options", {}
            )
            with (
                trace_call(
                    "CloudSpanner.PartitionExecutor.run",
                    observability_options=observability_options,
                ),
                MetricsCapture(),
            ):
                results = self._batch_snapshot.process_query_batch(
                    self._partition_id, lazy_decode=self._lazy_decode
                )
                if self._stop_event.is_set():
                    return
                for row in results:
                    if self._stop_event.is_set():
                        return
                    if self._merged_result_set._metadata is None:
                        self._set_metadata(results)
                    if not self._put_result(PartitionExecutorResult(data=row)):
                        return
                # Special case: The result set did not return any rows.
                # Push the metadata to the merged result set.
                if (
                    not self._stop_event.is_set()
                    and self._merged_result_set._metadata is None
                ):
                    self._set_metadata(results)
        except BaseException as ex:  # noqa
            if self._merged_result_set._metadata is None:
                self._set_metadata(results, is_exception=True)
            self._put_result(PartitionExecutorResult(exception=ex))
        finally:
            self._close_results(results)
            self._merged_result_set._on_partition_finished()
            # Emit a special 'is_last' result to ensure that the MergedResultSet
            # is not blocked on a queue that never receives any more results.
            self._put_result(PartitionExecutorResult(is_last=True))

    def _put_result(self, result: "PartitionExecutorResult") -> bool:
        while not self._stop_event.is_set():
            try:
                self._queue.put(result, timeout=_QUEUE_PUT_TIMEOUT_SECONDS)
                return not self._stop_event.is_set()
            except Full:
                continue
        return False

    @staticmethod
    def _close_results(results):
        if results is None:
            return
        for method_name in ("close", "_close"):
            close_method = getattr(results, method_name, None)
            if callable(close_method):
                try:
                    close_method()
                except Exception:
                    pass
                return

    def _set_metadata(self, results, is_exception=False):
        if is_exception:
            self._merged_result_set.metadata_event.set()
            return
        res_metadata = getattr(results, "metadata", None)
        if res_metadata is None:
            return
        with self._merged_result_set.metadata_lock:
            if self._merged_result_set._metadata is None:
                self._merged_result_set._metadata = res_metadata
                self._merged_result_set._result_set = results
                self._merged_result_set.metadata_event.set()


@dataclass
class PartitionExecutorResult:
    data: Any = None
    exception: Optional[BaseException] = None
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
            raise ValueError("max_parallelism must be >= 0")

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
            self._queue = Queue()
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
        else:
            self._executor.shutdown(wait=False)

    def _on_partition_finished(self):
        with self.metadata_lock:
            self._remaining_workers -= 1
            if self._remaining_workers == 0:
                self.metadata_event.set()

    def _drain_queue(self):
        while True:
            try:
                self._queue.get_nowait()
            except Empty:
                return

    def close(self):
        """Cancel running partition workers and release resources.

        This method is idempotent and safe to call multiple times.
        """
        with self._close_lock:
            if self._closed:
                return
            self._closed = True
            self._stop_event.set()
            self.metadata_event.set()
            executor = self._executor
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)
                self._drain_queue()
                try:
                    self._queue.put_nowait(None)
                except Full:
                    pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False

    def __iter__(self):
        return self

    def __next__(self):
        if self._exception is not None:
            raise self._exception
        if self._stop_event.is_set() or self._finished_count_down_latch == 0:
            raise StopIteration
        while True:
            partition_result = self._queue.get()
            if partition_result is None or self._stop_event.is_set():
                raise StopIteration
            if partition_result.is_last:
                self._finished_count_down_latch -= 1
                if self._finished_count_down_latch == 0:
                    self.close()
                    raise StopIteration
            elif partition_result.exception is not None:
                self._exception = partition_result.exception
                self.close()
                raise self._exception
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
