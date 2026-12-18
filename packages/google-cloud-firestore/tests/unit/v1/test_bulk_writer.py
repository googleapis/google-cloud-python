# # Copyright 2021 Google LLC All rights reserved.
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

import datetime
from typing import List, NoReturn, Optional, Tuple, Type

import aiounittest  # type: ignore
import mock
import pytest

from google.cloud.firestore_v1 import async_client, base_client, client


def _make_no_send_bulk_writer(*args, **kwargs):
    from google.rpc import code_pb2, status_pb2

    from google.cloud.firestore_v1._helpers import build_timestamp
    from google.cloud.firestore_v1.bulk_batch import BulkWriteBatch
    from google.cloud.firestore_v1.bulk_writer import BulkWriter, BulkWriterOperation
    from google.cloud.firestore_v1.types.firestore import BatchWriteResponse
    from google.cloud.firestore_v1.types.write import WriteResult
    from tests.unit.v1._test_helpers import FakeThreadPoolExecutor

    class NoSendBulkWriter(BulkWriter):
        """Test-friendly BulkWriter subclass whose `_send` method returns faked
        BatchWriteResponse instances and whose _process_response` method stores
        those faked instances for later evaluation."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._responses: List[
                Tuple[BulkWriteBatch, BatchWriteResponse, BulkWriterOperation]
            ] = []
            self._fail_indices: List[int] = []
            self._fail_code: int = code_pb2.UNAVAILABLE

        def _send(self, batch: BulkWriteBatch) -> BatchWriteResponse:
            """Generate a fake `BatchWriteResponse` for the supplied batch instead
            of actually submitting it to the server.
            """
            return BatchWriteResponse(
                write_results=[
                    WriteResult(update_time=build_timestamp())
                    if index not in self._fail_indices
                    else WriteResult()
                    for index, el in enumerate(batch._document_references.values())
                ],
                status=[
                    status_pb2.Status(
                        code=0 if index not in self._fail_indices else self._fail_code
                    )
                    for index, el in enumerate(batch._document_references.values())
                ],
            )

        def _process_response(
            self,
            batch: BulkWriteBatch,
            response: BatchWriteResponse,
            operations: List[BulkWriterOperation],
        ) -> NoReturn:
            super()._process_response(batch, response, operations)
            self._responses.append((batch, response, operations))

        def _instantiate_executor(self):
            return FakeThreadPoolExecutor()

    return NoSendBulkWriter(*args, **kwargs)


def _make_credentials():
    from google.auth.credentials import Credentials

    return mock.create_autospec(
        Credentials, project_id="project-id", universe_domain="googleapis.com"
    )


class _SyncClientMixin:
    """Mixin which helps a `_BaseBulkWriterTests` subclass simulate usage of
    synchronous Clients, Collections, DocumentReferences, etc."""

    _PRESERVES_CLIENT = True

    @staticmethod
    def _make_client() -> client.Client:
        return client.Client(credentials=_make_credentials(), project="project-id")


class _AsyncClientMixin:
    """Mixin which helps a `_BaseBulkWriterTests` subclass simulate usage of
    AsyncClients, AsyncCollections, AsyncDocumentReferences, etc."""

    _PRESERVES_CLIENT = False

    @staticmethod
    def _make_client() -> async_client.AsyncClient:
        return async_client.AsyncClient(
            credentials=_make_credentials(), project="project-id"
        )


class _BaseBulkWriterTests:
    def _basebulkwriter_ctor_helper(self, **kw):
        from google.cloud.firestore_v1.bulk_writer import BulkWriterOptions

        client = self._make_client()

        if not self._PRESERVES_CLIENT:
            sync_copy = client._sync_copy = object()

        bw = _make_no_send_bulk_writer(client, **kw)

        if self._PRESERVES_CLIENT:
            assert bw._client is client
        else:
            assert bw._client is sync_copy

        if "options" in kw:
            assert bw._options is kw["options"]
        else:
            assert bw._options == BulkWriterOptions()

    def test_basebulkwriter_ctor_defaults(self):
        self._basebulkwriter_ctor_helper()

    def test_basebulkwriter_ctor_explicit(self):
        from google.cloud.firestore_v1.bulk_writer import BulkRetry, BulkWriterOptions

        options = BulkWriterOptions(retry=BulkRetry.immediate)
        self._basebulkwriter_ctor_helper(options=options)

    def test_bulkwriteroperation_ctor(self):
        from google.cloud.firestore_v1.bulk_writer import BulkWriterOperation

        op = BulkWriterOperation()
        assert op.attempts == 0
        attempts = 9
        op2 = BulkWriterOperation(attempts)
        assert op2.attempts == attempts

    def _doc_iter(self, client, num: int, ids: Optional[List[str]] = None):
        for _ in range(num):
            id: Optional[str] = ids[_] if ids else None
            yield _get_document_reference(client, id=id), {"id": _}

    def _verify_bw_activity(self, bw, counts: List[Tuple[int, int]]):
        """
        Args:
            bw: (BulkWriter)
                The BulkWriter instance to inspect.
            counts: (tuple) A sequence of integer pairs, with 0-index integers
                representing the size of sent batches, and 1-index integers
                representing the number of times batches of that size should
                have been sent.
        """
        from google.cloud.firestore_v1.types.firestore import BatchWriteResponse

        total_batches = sum([el[1] for el in counts])
        assert len(bw._responses) == total_batches
        docs_count = {}
        resp: BatchWriteResponse
        for _, resp, ops in bw._responses:
            docs_count.setdefault(len(resp.write_results), 0)
            docs_count[len(resp.write_results)] += 1

        assert len(docs_count) == len(counts)
        for size, num_sent in counts:
            assert docs_count[size] == num_sent

        # Assert flush leaves no operation behind
        assert len(bw._operations) == 0

    def test_basebulkwriter_create_calls_send_correctly(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        for ref, data in self._doc_iter(client, 101):
            bw.create(ref, data)
        bw.flush()
        # Full batches with 20 items should have been sent 5 times, and a 1-item
        # batch should have been sent once.
        self._verify_bw_activity(
            bw,
            [
                (
                    20,
                    5,
                ),
                (
                    1,
                    1,
                ),
            ],
        )

    def test_basebulkwriter_delete_calls_send_correctly(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        for ref, _ in self._doc_iter(client, 101):
            bw.delete(ref)
        bw.flush()
        # Full batches with 20 items should have been sent 5 times, and a 1-item
        # batch should have been sent once.
        self._verify_bw_activity(
            bw,
            [
                (
                    20,
                    5,
                ),
                (
                    1,
                    1,
                ),
            ],
        )

    def test_basebulkwriter_delete_separates_batch(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        ref = _get_document_reference(client, id="asdf")
        bw.create(ref, {})
        bw.delete(ref)
        bw.flush()
        # Consecutive batches each with 1 operation should have been sent
        self._verify_bw_activity(
            bw,
            [
                (
                    1,
                    2,
                )
            ],
        )

    def test_basebulkwriter_set_calls_send_correctly(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        for ref, data in self._doc_iter(client, 101):
            bw.set(ref, data)
        bw.flush()
        # Full batches with 20 items should have been sent 5 times, and a 1-item
        # batch should have been sent once.
        self._verify_bw_activity(
            bw,
            [
                (
                    20,
                    5,
                ),
                (
                    1,
                    1,
                ),
            ],
        )

    def test_basebulkwriter_update_calls_send_correctly(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        for ref, data in self._doc_iter(client, 101):
            bw.update(ref, data)
        bw.flush()
        # Full batches with 20 items should have been sent 5 times, and a 1-item
        # batch should have been sent once.
        self._verify_bw_activity(
            bw,
            [
                (
                    20,
                    5,
                ),
                (
                    1,
                    1,
                ),
            ],
        )

    def test_basebulkwriter_update_separates_batch(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        ref = _get_document_reference(client, id="asdf")
        bw.create(ref, {})
        bw.update(ref, {"field": "value"})
        bw.flush()
        # Full batches with 20 items should have been sent 5 times, and a 1-item
        # batch should have been sent once.
        self._verify_bw_activity(
            bw,
            [
                (
                    1,
                    2,
                )
            ],
        )

    def test_basebulkwriter_invokes_success_callbacks_successfully(self):
        from google.cloud.firestore_v1.base_document import BaseDocumentReference
        from google.cloud.firestore_v1.bulk_batch import BulkWriteBatch
        from google.cloud.firestore_v1.bulk_writer import BulkWriter
        from google.cloud.firestore_v1.types.firestore import BatchWriteResponse
        from google.cloud.firestore_v1.types.write import WriteResult

        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        bw._fail_indices = []
        bw._sent_batches = 0
        bw._sent_documents = 0

        def _on_batch(batch, response, bulk_writer):
            assert isinstance(batch, BulkWriteBatch)
            assert isinstance(response, BatchWriteResponse)
            assert isinstance(bulk_writer, BulkWriter)
            bulk_writer._sent_batches += 1

        def _on_write(ref, result, bulk_writer):
            assert isinstance(ref, BaseDocumentReference)
            assert isinstance(result, WriteResult)
            assert isinstance(bulk_writer, BulkWriter)
            bulk_writer._sent_documents += 1

        bw.on_write_result(_on_write)
        bw.on_batch_result(_on_batch)

        for ref, data in self._doc_iter(client, 101):
            bw.create(ref, data)
        bw.flush()

        assert bw._sent_batches == 6
        assert bw._sent_documents == 101
        assert len(bw._operations) == 0

    def test_basebulkwriter_invokes_error_callbacks_successfully(self):
        from google.cloud.firestore_v1.bulk_writer import BulkWriteFailure

        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        # First document in each batch will "fail"
        bw._fail_indices = [0]
        bw._sent_batches = 0
        bw._sent_documents = 0
        bw._total_retries = 0

        times_to_retry = 1

        def _on_batch(batch, response, bulk_writer):
            bulk_writer._sent_batches += 1

        def _on_write(ref, result, bulk_writer):
            bulk_writer._sent_documents += 1  # pragma: NO COVER

        def _on_error(error, bw) -> bool:
            assert isinstance(error, BulkWriteFailure)
            should_retry = error.attempts < times_to_retry
            if should_retry:
                bw._total_retries += 1
            return should_retry

        bw.on_batch_result(_on_batch)
        bw.on_write_result(_on_write)
        bw.on_write_error(_on_error)

        for ref, data in self._doc_iter(client, 1):
            bw.create(ref, data)
        bw.flush()

        assert bw._sent_documents == 0
        assert bw._total_retries == times_to_retry
        assert bw._sent_batches == 2
        assert len(bw._operations) == 0

    def test_basebulkwriter_invokes_error_callbacks_successfully_multiple_retries(self):
        from google.cloud.firestore_v1.bulk_writer import (
            BulkRetry,
            BulkWriteFailure,
            BulkWriterOptions,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(retry=BulkRetry.immediate),
        )
        # First document in each batch will "fail"
        bw._fail_indices = [0]
        bw._sent_batches = 0
        bw._sent_documents = 0
        bw._total_retries = 0

        times_to_retry = 10

        def _on_batch(batch, response, bulk_writer):
            bulk_writer._sent_batches += 1

        def _on_write(ref, result, bulk_writer):
            bulk_writer._sent_documents += 1

        def _on_error(error, bw) -> bool:
            assert isinstance(error, BulkWriteFailure)
            should_retry = error.attempts < times_to_retry
            if should_retry:
                bw._total_retries += 1
            return should_retry

        bw.on_batch_result(_on_batch)
        bw.on_write_result(_on_write)
        bw.on_write_error(_on_error)

        for ref, data in self._doc_iter(client, 2):
            bw.create(ref, data)
        bw.flush()

        assert bw._sent_documents == 1
        assert bw._total_retries == times_to_retry
        assert bw._sent_batches == times_to_retry + 1
        assert len(bw._operations) == 0

    def test_basebulkwriter_default_error_handler(self):
        from google.cloud.firestore_v1.bulk_writer import BulkRetry, BulkWriterOptions

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(retry=BulkRetry.immediate),
        )
        bw._attempts = 0

        def _on_error(error, bw):
            bw._attempts = error.attempts
            return bw._default_on_error(error, bw)

        bw.on_write_error(_on_error)

        # First document in each batch will "fail"
        bw._fail_indices = [0]
        for ref, data in self._doc_iter(client, 1):
            bw.create(ref, data)
        bw.flush()
        assert bw._attempts == 15

    def test_basebulkwriter_handles_errors_and_successes_correctly(self):
        from google.cloud.firestore_v1.bulk_writer import (
            BulkRetry,
            BulkWriteFailure,
            BulkWriterOptions,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(retry=BulkRetry.immediate),
        )
        # First document in each batch will "fail"
        bw._fail_indices = [0]
        bw._sent_batches = 0
        bw._sent_documents = 0
        bw._total_retries = 0

        times_to_retry = 1

        def _on_batch(batch, response, bulk_writer):
            bulk_writer._sent_batches += 1

        def _on_write(ref, result, bulk_writer):
            bulk_writer._sent_documents += 1

        def _on_error(error, bw) -> bool:
            assert isinstance(error, BulkWriteFailure)
            should_retry = error.attempts < times_to_retry
            if should_retry:
                bw._total_retries += 1
            return should_retry

        bw.on_batch_result(_on_batch)
        bw.on_write_result(_on_write)
        bw.on_write_error(_on_error)

        for ref, data in self._doc_iter(client, 40):
            bw.create(ref, data)
        bw.flush()

        # 19 successful writes per batch
        assert bw._sent_documents == 38
        assert bw._total_retries == times_to_retry * 2
        assert bw._sent_batches == 4
        assert len(bw._operations) == 0

    def test_basebulkwriter_create_retriable(self):
        from google.cloud.firestore_v1.bulk_writer import (
            BulkRetry,
            BulkWriteFailure,
            BulkWriterOptions,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(retry=BulkRetry.immediate),
        )
        # First document in each batch will "fail"
        bw._fail_indices = [0]
        bw._total_retries = 0
        times_to_retry = 6

        def _on_error(error, bw) -> bool:
            assert isinstance(error, BulkWriteFailure)
            should_retry = error.attempts < times_to_retry
            if should_retry:
                bw._total_retries += 1
            return should_retry

        bw.on_write_error(_on_error)

        for ref, data in self._doc_iter(client, 1):
            bw.create(ref, data)
        bw.flush()

        assert bw._total_retries == times_to_retry
        assert len(bw._operations) == 0

    def test_basebulkwriter_delete_retriable(self):
        from google.cloud.firestore_v1.bulk_writer import (
            BulkRetry,
            BulkWriteFailure,
            BulkWriterOptions,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(retry=BulkRetry.immediate),
        )
        # First document in each batch will "fail"
        bw._fail_indices = [0]
        bw._total_retries = 0
        times_to_retry = 6

        def _on_error(error, bw) -> bool:
            assert isinstance(error, BulkWriteFailure)
            should_retry = error.attempts < times_to_retry
            if should_retry:
                bw._total_retries += 1
            return should_retry

        bw.on_write_error(_on_error)

        for ref, _ in self._doc_iter(client, 1):
            bw.delete(ref)
        bw.flush()

        assert bw._total_retries == times_to_retry
        assert len(bw._operations) == 0

    def test_basebulkwriter_set_retriable(self):
        from google.cloud.firestore_v1.bulk_writer import (
            BulkRetry,
            BulkWriteFailure,
            BulkWriterOptions,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(retry=BulkRetry.immediate),
        )
        # First document in each batch will "fail"
        bw._fail_indices = [0]
        bw._total_retries = 0
        times_to_retry = 6

        def _on_error(error, bw) -> bool:
            assert isinstance(error, BulkWriteFailure)
            should_retry = error.attempts < times_to_retry
            if should_retry:
                bw._total_retries += 1
            return should_retry

        bw.on_write_error(_on_error)

        for ref, data in self._doc_iter(client, 1):
            bw.set(ref, data)
        bw.flush()

        assert bw._total_retries == times_to_retry
        assert len(bw._operations) == 0

    def test_basebulkwriter_update_retriable(self):
        from google.cloud.firestore_v1.bulk_writer import (
            BulkRetry,
            BulkWriteFailure,
            BulkWriterOptions,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(retry=BulkRetry.immediate),
        )
        # First document in each batch will "fail"
        bw._fail_indices = [0]
        bw._total_retries = 0
        times_to_retry = 6

        def _on_error(error, bw) -> bool:
            assert isinstance(error, BulkWriteFailure)
            should_retry = error.attempts < times_to_retry
            if should_retry:
                bw._total_retries += 1
            return should_retry

        bw.on_write_error(_on_error)

        for ref, data in self._doc_iter(client, 1):
            bw.update(ref, data)
        bw.flush()

        assert bw._total_retries == times_to_retry
        assert len(bw._operations) == 0

    def test_basebulkwriter_serial_calls_send_correctly(self):
        from google.cloud.firestore_v1.bulk_writer import BulkWriterOptions, SendMode

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client, options=BulkWriterOptions(mode=SendMode.serial)
        )
        for ref, data in self._doc_iter(client, 101):
            bw.create(ref, data)
        bw.flush()
        # Full batches with 20 items should have been sent 5 times, and a 1-item
        # batch should have been sent once.
        self._verify_bw_activity(
            bw,
            [
                (
                    20,
                    5,
                ),
                (
                    1,
                    1,
                ),
            ],
        )

    def test_basebulkwriter_separates_same_document(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        for ref, data in self._doc_iter(client, 2, ["same-id", "same-id"]):
            bw.create(ref, data)
        bw.flush()
        # Seeing the same document twice should lead to separate batches
        # Expect to have sent 1-item batches twice.
        self._verify_bw_activity(
            bw,
            [
                (
                    1,
                    2,
                )
            ],
        )

    def test_basebulkwriter_separates_same_document_different_operation(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        for ref, data in self._doc_iter(client, 1, ["same-id"]):
            bw.create(ref, data)
            bw.set(ref, data)
        bw.flush()
        # Seeing the same document twice should lead to separate batches.
        # Expect to have sent 1-item batches twice.
        self._verify_bw_activity(
            bw,
            [
                (
                    1,
                    2,
                )
            ],
        )

    def test_basebulkwriter_ensure_sending_repeatedly_callable(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        bw._is_sending = True
        bw._ensure_sending()

    def test_basebulkwriter_flush_close_repeatedly_callable(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        bw.flush()
        bw.flush()
        bw.close()

    def test_basebulkwriter_flush_sends_in_progress(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        bw.create(_get_document_reference(client), {"whatever": "you want"})
        bw.flush()
        self._verify_bw_activity(
            bw,
            [
                (
                    1,
                    1,
                )
            ],
        )

    def test_basebulkwriter_flush_sends_all_queued_batches(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        for _ in range(2):
            bw.create(_get_document_reference(client), {"whatever": "you want"})
            bw._queued_batches.append(bw._operations)
            bw._reset_operations()
        bw.flush()
        self._verify_bw_activity(
            bw,
            [
                (
                    1,
                    2,
                )
            ],
        )

    def test_basebulkwriter_cannot_add_after_close(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        bw.close()
        with pytest.raises(Exception):
            bw._verify_not_closed()

    def test_basebulkwriter_multiple_flushes(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        bw.flush()
        bw.flush()

    def test_basebulkwriter_update_raises_with_bad_option(self):
        from google.cloud.firestore_v1._helpers import ExistsOption

        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        with pytest.raises(ValueError):
            bw.update(
                _get_document_reference(client, "id"),
                {},
                option=ExistsOption(exists=True),
            )

    def test_basebulkwriter_reentrancy_empty_deque_retry(self):
        # See https://github.com/googleapis/google-cloud-python/issues/16138
        import bisect
        import datetime

        from google.cloud.firestore_v1.bulk_writer import (
            BulkWriterCreateOperation,
            OperationRetry,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)

        ref1 = _get_document_reference(client, id="doc1")
        ref2 = _get_document_reference(client, id="doc2")
        data = {"field": "value"}

        # Put ref1 in current operations to trigger a document path collision
        # and subsequent flush/enqueue when we create ref1 again.
        bw.create(ref1, data)

        run_at = datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(
            seconds=1
        )

        retry1 = OperationRetry(
            operation=BulkWriterCreateOperation(reference=ref1, document_data=data),
            run_at=run_at,
        )
        retry2 = OperationRetry(
            operation=BulkWriterCreateOperation(reference=ref2, document_data=data),
            run_at=run_at,
        )

        bisect.insort(bw._retries, retry1)
        bisect.insort(bw._retries, retry2)

        # This should not raise IndexError: pop from an empty deque due to re-entrant scheduling
        bw._schedule_ready_retries()

    def test_basebulkwriter_wire_size_exact_parity(self):
        from google.cloud.firestore_v1 import _helpers
        from google.cloud.firestore_v1.bulk_batch import BulkWriteBatch
        from google.cloud.firestore_v1.bulk_writer import (
            BulkWriterCreateOperation,
            BulkWriterDeleteOperation,
            BulkWriterSetOperation,
            BulkWriterUpdateOperation,
            _database_overhead_bytes,
        )
        from google.cloud.firestore_v1.transforms import (
            DELETE_FIELD,
            SERVER_TIMESTAMP,
            ArrayUnion,
        )
        from google.cloud.firestore_v1.types.firestore import BatchWriteRequest

        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        ts = _helpers.build_timestamp()

        ops = [
            BulkWriterCreateOperation(
                reference=_get_document_reference(client, id="c1"),
                document_data={
                    "s": "hello",
                    "b": b"x" * 200,
                    "n": 42,
                    "f": 3.5,
                    "flag": True,
                    "nil": None,
                    "arr": [1, {"nested": "v"}],
                    "ts": SERVER_TIMESTAMP,
                },
            ),
            BulkWriterSetOperation(
                reference=_get_document_reference(client, id="s1"),
                document_data={"a": "b" * 20000},
                merge=False,
            ),
            BulkWriterSetOperation(
                reference=_get_document_reference(client, id="s2"),
                document_data={"a": 1, "drop": DELETE_FIELD},
                merge=True,
            ),
            BulkWriterSetOperation(
                reference=_get_document_reference(client, id="s3"),
                document_data={"a": "keep", "b": "skip"},
                merge=["a"],
            ),
            BulkWriterUpdateOperation(
                reference=_get_document_reference(client, id="u1"),
                field_updates={
                    "blob": b"z" * (2 * 1024 * 1024 + 50000),
                    "tags": ArrayUnion(["a", "b"]),
                },
                option=_helpers.LastUpdateOption(ts),
            ),
            BulkWriterDeleteOperation(
                reference=_get_document_reference(client, id="d1"),
                option=_helpers.ExistsOption(True),
            ),
        ]

        batch = BulkWriteBatch(client=bw._client)
        # First op exercises lazy serialization inside add_to_batch() directly.
        ops[0].add_to_batch(batch)
        computed = _database_overhead_bytes(bw._client) + ops[0]._prepare()
        for op in ops[1:]:
            computed += op._prepare()
            op.add_to_batch(batch)

        req = BatchWriteRequest(
            database=bw._client._database_string,
            writes=batch._write_pbs,
        )
        assert computed == req._pb.ByteSize()
        assert computed == len(BatchWriteRequest.serialize(req))

        # Direct BulkWriterUpdateOperation with ExistsOption must also raise ValueError.
        bad_update = BulkWriterUpdateOperation(
            reference=_get_document_reference(client, id="bad"),
            field_updates={"a": 1},
            option=_helpers.ExistsOption(True),
        )
        with pytest.raises(ValueError, match="explicit write option"):
            bad_update.add_to_batch(BulkWriteBatch(client=bw._client))

        # Base BulkWriterOperation without subclass override raises NotImplementedError.
        from google.cloud.firestore_v1.bulk_writer import BulkWriterOperation

        with pytest.raises(NotImplementedError, match="_build_write_pbs"):
            BulkWriterOperation()._prepare()

    def test_basebulkwriter_byte_budget_splits_initial_batches(self):
        from google.cloud.firestore_v1.bulk_writer import _MAX_BATCH_BYTES
        from google.cloud.firestore_v1.types.firestore import BatchWriteRequest

        client = self._make_client()

        # 2 x 6 MiB docs split into 2 batches of 1 doc each.
        bw = _make_no_send_bulk_writer(client)
        payload_6m = b"a" * (6 * 1024 * 1024)
        bw.set(_get_document_reference(client, id="big1"), {"data": payload_6m})
        bw.set(_get_document_reference(client, id="big2"), {"data": payload_6m})
        bw.flush()
        self._verify_bw_activity(bw, [(1, 2)])
        for batch, _, _ in bw._responses:
            req = BatchWriteRequest(
                database=bw._client._database_string,
                writes=batch._write_pbs,
            )
            assert req._pb.ByteSize() <= _MAX_BATCH_BYTES

        # 11 x 1_000_000-byte docs: 10 fit within 10 MiB (10,485,760), 11th splits.
        bw2 = _make_no_send_bulk_writer(client)
        payload_1m = b"b" * 1_000_000
        for i in range(11):
            bw2.set(_get_document_reference(client, id=f"m{i:02d}"), {"d": payload_1m})
        bw2.flush()
        self._verify_bw_activity(bw2, [(10, 1), (1, 1)])
        for batch, _, _ in bw2._responses:
            req = BatchWriteRequest(
                database=bw2._client._database_string,
                writes=batch._write_pbs,
            )
            assert req._pb.ByteSize() <= _MAX_BATCH_BYTES

        # 20 small docs pack into 1 batch of 20.
        bw3 = _make_no_send_bulk_writer(client)
        for i in range(20):
            bw3.set(_get_document_reference(client, id=f"s{i:02d}"), {"n": i})
        bw3.flush()
        self._verify_bw_activity(bw3, [(20, 1)])

    def test_basebulkwriter_byte_budget_exact_boundary(self):
        from google.cloud.firestore_v1.bulk_writer import (
            _MAX_BATCH_BYTES,
            BulkWriterSetOperation,
            _database_overhead_bytes,
        )
        from google.cloud.firestore_v1.types.firestore import BatchWriteRequest

        client = self._make_client()

        def _exact_payload(ref, target_wire_size: int) -> bytes:
            base_len = 5_000_000
            base_size = BulkWriterSetOperation(
                reference=ref, document_data={"p": b"a" * base_len}
            )._prepare()
            return b"a" * (base_len + (target_wire_size - base_size))

        # Exact 10 MiB (10,485,760 bytes including database overhead): fits in 1 batch.
        bw_fit = _make_no_send_bulk_writer(client)
        db_overhead = _database_overhead_bytes(bw_fit._client)
        remaining = _MAX_BATCH_BYTES - db_overhead
        size1 = remaining // 2
        size2 = remaining - size1
        ref1 = _get_document_reference(client, id="exact1")
        ref2 = _get_document_reference(client, id="exact2")

        bw_fit.set(ref1, {"p": _exact_payload(ref1, size1)})
        assert len(bw_fit._responses) == 0
        bw_fit.set(ref2, {"p": _exact_payload(ref2, size2)})
        # Reached exact 10 MiB -> enqueued immediately without waiting for flush().
        assert len(bw_fit._responses) == 1
        bw_fit.flush()
        self._verify_bw_activity(bw_fit, [(2, 1)])
        req = BatchWriteRequest(
            database=bw_fit._client._database_string,
            writes=bw_fit._responses[0][0]._write_pbs,
        )
        assert req._pb.ByteSize() == _MAX_BATCH_BYTES

        # 1 byte over 10 MiB (10,485,761 bytes): splits into 2 batches of 1 op each.
        bw_over = _make_no_send_bulk_writer(client)
        bw_over.set(ref1, {"p": _exact_payload(ref1, size1)})
        bw_over.set(ref2, {"p": _exact_payload(ref2, size2 + 1)})
        bw_over.flush()
        self._verify_bw_activity(bw_over, [(1, 2)])

    def test_basebulkwriter_solo_oversized_operation(self):
        from google.cloud.firestore_v1.bulk_writer import (
            _MAX_BATCH_BYTES,
            BulkRetry,
            BulkWriterOptions,
        )
        from google.cloud.firestore_v1.types.firestore import BatchWriteRequest

        client = self._make_client()
        oversized = b"x" * (_MAX_BATCH_BYTES + 1024)

        # Solo >10 MiB doc on empty batch sends solo immediately.
        bw = _make_no_send_bulk_writer(client)
        bw.set(_get_document_reference(client, id="solo1"), {"blob": oversized})
        assert len(bw._responses) == 1
        bw.flush()
        self._verify_bw_activity(bw, [(1, 1)])
        req = BatchWriteRequest(
            database=bw._client._database_string,
            writes=bw._responses[0][0]._write_pbs,
        )
        assert req._pb.ByteSize() > _MAX_BATCH_BYTES

        # Small + >10 MiB + small -> 3 separate batches: [small1], [large], [small2].
        bw2 = _make_no_send_bulk_writer(client)
        bw2.set(_get_document_reference(client, id="small1"), {"k": "v"})
        bw2.set(_get_document_reference(client, id="large"), {"blob": oversized})
        bw2.set(_get_document_reference(client, id="small2"), {"k": "v"})
        bw2.flush()
        self._verify_bw_activity(bw2, [(1, 3)])
        sent_ids = [[op.reference.id for op in ops] for _, _, ops in bw2._responses]
        assert sent_ids == [["small1"], ["large"], ["small2"]]

        # Solo >10 MiB doc retried during close() succeeds solo while _is_open is False.
        import bisect

        from google.cloud.firestore_v1.bulk_writer import (
            BulkWriterSetOperation,
            OperationRetry,
        )

        bw3 = _make_no_send_bulk_writer(
            client, options=BulkWriterOptions(retry=BulkRetry.immediate)
        )
        retry_op = BulkWriterSetOperation(
            reference=_get_document_reference(client, id="solo_close"),
            document_data={"blob": oversized},
            attempts=1,
        )
        retry_op._prepare()
        ready_at = datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(
            seconds=1
        )
        bisect.insort(bw3._retries, OperationRetry(operation=retry_op, run_at=ready_at))
        assert bw3._has_pending_retries() is True
        assert len(bw3._responses) == 0
        bw3.close()
        assert bw3._has_pending_retries() is False
        assert bw3._is_open is False
        self._verify_bw_activity(bw3, [(1, 1)])

    def test_basebulkwriter_retry_enforces_byte_budget_and_solo_rule(self):
        import bisect

        from google.cloud.firestore_v1.bulk_writer import (
            _MAX_BATCH_BYTES,
            BulkRetry,
            BulkWriterOptions,
            BulkWriterSetOperation,
            OperationRetry,
        )
        from google.cloud.firestore_v1.types.firestore import BatchWriteRequest

        client = self._make_client()
        ready_at = datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(
            seconds=1
        )

        # Four 4 MiB retries becoming ready simultaneously must pack into 2 batches
        # of 2 ops (~8 MiB <= 10 MiB), never 3 or 4 ops (>10 MiB).
        bw = _make_no_send_bulk_writer(
            client, options=BulkWriterOptions(retry=BulkRetry.immediate)
        )
        payload_4m = b"r" * (4 * 1024 * 1024)
        for i in range(4):
            op = BulkWriterSetOperation(
                reference=_get_document_reference(client, id=f"r{i}"),
                document_data={"d": payload_4m},
                attempts=1,
            )
            op._prepare()
            bisect.insort(bw._retries, OperationRetry(operation=op, run_at=ready_at))
        bw.flush()

        self._verify_bw_activity(bw, [(2, 2)])
        for batch, _, _ in bw._responses:
            req = BatchWriteRequest(
                database=bw._client._database_string,
                writes=batch._write_pbs,
            )
            assert req._pb.ByteSize() <= _MAX_BATCH_BYTES

        # Two >10 MiB retries ready simultaneously must each retry solo (1 per batch).
        bw2 = _make_no_send_bulk_writer(
            client, options=BulkWriterOptions(retry=BulkRetry.immediate)
        )
        oversized = b"o" * (_MAX_BATCH_BYTES + 1024)
        for i in range(2):
            op = BulkWriterSetOperation(
                reference=_get_document_reference(client, id=f"big_r{i}"),
                document_data={"d": oversized},
                attempts=1,
            )
            op._prepare()
            bisect.insort(bw2._retries, OperationRetry(operation=op, run_at=ready_at))
        bw2.flush()
        self._verify_bw_activity(bw2, [(1, 2)])

    def test_basebulkwriter_single_pass_serialization_and_invalid_input(self):
        from google.cloud.firestore_v1.bulk_writer import BulkRetry, BulkWriterOptions
        from google.cloud.firestore_v1.transforms import DELETE_FIELD

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client, options=BulkWriterOptions(retry=BulkRetry.immediate)
        )
        bw._fail_indices = [0]

        def _fail_once(error, writer):
            writer._fail_indices = []
            return True

        bw.on_write_error(_fail_once)

        ref1 = _get_document_reference(client, id="doc1")
        ref2 = _get_document_reference(client, id="doc2")
        user_data = {"val": "original"}
        bw.set(ref1, user_data)

        # Mutate user_data after queuing; cached Write proto must retain "original".
        user_data["val"] = "mutated"

        # Invalid inputs must fail synchronously without flushing doc1.
        with pytest.raises(ValueError, match="DELETE_FIELD"):
            bw.create(ref2, {"bad": DELETE_FIELD})
        with pytest.raises(ValueError, match="empty document"):
            bw.update(ref2, {})
        assert len(bw._operations) == 1
        assert len(bw._responses) == 0

        bw.flush()
        # Sent twice (initial failure + retry); both batches carry "original".
        assert len(bw._responses) == 2
        for batch, _, _ in bw._responses:
            assert batch._write_pbs[0].update.fields["val"].string_value == "original"

    def test_basebulkwriter_default_error_handler_status_filtering(self):
        from google.rpc import code_pb2

        from google.cloud.firestore_v1.bulk_writer import BulkRetry, BulkWriterOptions

        client = self._make_client()

        for retryable_code in (
            code_pb2.ABORTED,
            code_pb2.RESOURCE_EXHAUSTED,
            code_pb2.UNAVAILABLE,
        ):
            bw = _make_no_send_bulk_writer(
                client, options=BulkWriterOptions(retry=BulkRetry.immediate)
            )
            bw._fail_indices = [0]
            bw._fail_code = retryable_code
            bw.create(_get_document_reference(client, id="retry_doc"), {"a": 1})
            bw.flush()
            # Initial attempt + 15 retries = 16 batches sent.
            assert len(bw._responses) == 16

        for non_retryable_code in (
            code_pb2.CANCELLED,
            code_pb2.UNKNOWN,
            code_pb2.INVALID_ARGUMENT,
            code_pb2.DEADLINE_EXCEEDED,
            code_pb2.NOT_FOUND,
            code_pb2.ALREADY_EXISTS,
            code_pb2.PERMISSION_DENIED,
            code_pb2.FAILED_PRECONDITION,
        ):
            bw = _make_no_send_bulk_writer(
                client, options=BulkWriterOptions(retry=BulkRetry.immediate)
            )
            bw._fail_indices = [0]
            bw._fail_code = non_retryable_code
            bw.create(_get_document_reference(client, id="fail_doc"), {"a": 1})
            bw.flush()
            # Failed immediately on attempt 0 with zero retries.
            assert len(bw._responses) == 1

    def test_basebulkwriter_close_allows_in_flight_retries(self):
        from google.cloud.firestore_v1.bulk_writer import BulkRetry, BulkWriterOptions

        client = self._make_client()
        bw = _make_no_send_bulk_writer(
            client, options=BulkWriterOptions(retry=BulkRetry.immediate)
        )
        bw._fail_indices = [0]
        succeeded = []

        def _fail_once(error, writer):
            writer._fail_indices = []
            return True

        bw.on_write_error(_fail_once)
        bw.on_write_result(lambda ref, res, writer: succeeded.append(ref.id))

        ref = _get_document_reference(client, id="close_retry")
        bw.create(ref, {"a": 1})
        assert len(bw._responses) == 0
        bw.close()

        assert succeeded == ["close_retry"]
        assert len(bw._responses) == 2

        with pytest.raises(Exception, match="closed"):
            bw.create(ref, {"a": 2})

    def test_basebulkwriter_low_rate_no_deadlock(self):
        from google.cloud.firestore_v1.bulk_writer import BulkWriter, BulkWriterOptions

        client = self._make_client()
        assert BulkWriter.batch_size == 20

        with pytest.raises(ValueError, match="initial_tokens"):
            _make_no_send_bulk_writer(
                client, options=BulkWriterOptions(initial_ops_per_second=0)
            )
        with pytest.raises(ValueError, match="global_max_tokens"):
            _make_no_send_bulk_writer(
                client, options=BulkWriterOptions(max_ops_per_second=0)
            )

        bw = _make_no_send_bulk_writer(
            client,
            options=BulkWriterOptions(initial_ops_per_second=5, max_ops_per_second=5),
        )
        assert bw.batch_size == 20
        assert bw._effective_batch_size() == 5

        for ref, data in self._doc_iter(client, 7):
            bw.create(ref, data)
        bw.flush()
        self._verify_bw_activity(bw, [(5, 1), (2, 1)])

    def test_basebulkwriter_post_flush_writes_not_dropped(self):
        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)
        succeeded = []
        bw.on_write_result(lambda ref, res, writer: succeeded.append(ref.id))

        bw.create(_get_document_reference(client, id="d1"), {"n": 1})
        bw.create(_get_document_reference(client, id="d2"), {"n": 2})
        bw.flush()
        assert succeeded == ["d1", "d2"]

        # Adding < batch_size writes after flush() must NOT be silently dropped.
        bw.create(_get_document_reference(client, id="d3"), {"n": 3})
        bw.flush()
        assert succeeded == ["d1", "d2", "d3"]

        bw.create(_get_document_reference(client, id="d4"), {"n": 4})
        bw.close()
        assert succeeded == ["d1", "d2", "d3", "d4"]

    def test_basebulkwriter_pre_append_reentrancy_preserves_invariants(self):
        import bisect

        from google.cloud.firestore_v1.bulk_writer import (
            _MAX_BATCH_BYTES,
            BulkWriterSetOperation,
            OperationRetry,
        )
        from google.cloud.firestore_v1.types.firestore import BatchWriteRequest

        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)

        ref1 = _get_document_reference(client, id="doc1")
        ref2 = _get_document_reference(client, id="doc2")
        payload_4m = b"a" * (4 * 1024 * 1024)
        payload_7m = b"b" * (7 * 1024 * 1024)

        bw.set(ref1, {"v": payload_4m})

        run_at = datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(
            seconds=1
        )
        bisect.insort(
            bw._retries,
            OperationRetry(
                operation=BulkWriterSetOperation(
                    reference=ref1, document_data={"v": "retry_same_doc"}
                ),
                run_at=run_at,
            ),
        )
        bisect.insort(
            bw._retries,
            OperationRetry(
                operation=BulkWriterSetOperation(
                    reference=ref2, document_data={"v": payload_7m}
                ),
                run_at=run_at,
            ),
        )

        # Triggers pre-append flush on doc1 collision; ready retries must not
        # interleave into self._operations before this incoming op is placed.
        bw.set(ref1, {"v": payload_4m})
        bw.flush()

        total_ops = 0
        for batch, _, ops in bw._responses:
            total_ops += len(ops)
            paths = [op.reference._document_path for op in ops]
            assert len(paths) == len(set(paths))
            req = BatchWriteRequest(
                database=bw._client._database_string,
                writes=batch._write_pbs,
            )
            assert req._pb.ByteSize() <= _MAX_BATCH_BYTES
        assert total_ops == 4

    def test_basebulkwriter_runtime_batch_size_reduction(self):
        import bisect

        from google.cloud.firestore_v1.bulk_writer import (
            BulkWriterCreateOperation,
            OperationRetry,
        )

        client = self._make_client()
        bw = _make_no_send_bulk_writer(client)

        # Buffer 5 ops under default batch_size=20.
        for i in range(5):
            bw.create(_get_document_reference(client, id=f"init-{i}"), {"n": i})
        assert len(bw._operations) == 5
        assert len(bw._responses) == 0

        # Lower batch_size at runtime; next op seals the buffered 5-op batch first.
        bw.batch_size = 3
        bw.create(_get_document_reference(client, id="after-0"), {"n": 5})
        assert len(bw._responses) == 1
        assert len(bw._responses[0][2]) == 5

        # Two more ops fill the new batch_size=3 and send immediately.
        bw.create(_get_document_reference(client, id="after-1"), {"n": 6})
        bw.create(_get_document_reference(client, id="after-2"), {"n": 7})
        assert len(bw._responses) == 2
        assert len(bw._responses[1][2]) == 3

        # Ready retries also respect the reduced batch_size=3 (3 + 1).
        ready_at = datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(
            seconds=1
        )
        for i in range(4):
            op = BulkWriterCreateOperation(
                reference=_get_document_reference(client, id=f"retry-{i}"),
                document_data={"n": i},
                attempts=1,
            )
            op._prepare()
            bisect.insort(bw._retries, OperationRetry(operation=op, run_at=ready_at))
        bw.flush()
        self._verify_bw_activity(bw, [(5, 1), (3, 2), (1, 1)])


class TestSyncBulkWriter(_SyncClientMixin, _BaseBulkWriterTests):
    """All BulkWriters are opaquely async, but this one simulates a BulkWriter
    dealing with synchronous DocumentReferences."""


class TestAsyncBulkWriter(
    _AsyncClientMixin, _BaseBulkWriterTests, aiounittest.AsyncTestCase
):
    """All BulkWriters are opaquely async, but this one simulates a BulkWriter
    dealing with AsyncDocumentReferences."""


def _make_sync_client() -> client.Client:
    return client.Client(credentials=_make_credentials(), project="project-id")


def test_scheduling_max_in_flight_honored():
    bw = _make_no_send_bulk_writer(_make_sync_client())
    # Calling this method sets up all the internal timekeeping machinery
    bw._rate_limiter.take_tokens(20)

    # Now we pretend that all tokens have been consumed. This will force us
    # to wait actual, real world milliseconds before being cleared to send more
    bw._rate_limiter._available_tokens = 0

    st = datetime.datetime.now()

    # Make a real request, subject to the actual real world clock.
    # As this request is 1/10th the per second limit, we should wait ~100ms
    bw._request_send(50)

    assert datetime.datetime.now() - st > datetime.timedelta(milliseconds=90)


def test_scheduling_operation_retry_scheduling():
    from google.cloud.firestore_v1.bulk_writer import (
        BulkWriterCreateOperation,
        OperationRetry,
    )

    now = datetime.datetime.now()
    one_second_from_now = now + datetime.timedelta(seconds=1)

    db = _make_sync_client()
    operation = BulkWriterCreateOperation(
        reference=db.collection("asdf").document("asdf"),
        document_data={"does.not": "matter"},
    )
    operation2 = BulkWriterCreateOperation(
        reference=db.collection("different").document("document"),
        document_data={"different": "values"},
    )

    op1 = OperationRetry(operation=operation, run_at=now)
    op2 = OperationRetry(operation=operation2, run_at=now)
    op3 = OperationRetry(operation=operation, run_at=one_second_from_now)

    assert op1 < op3
    assert op1 < op3.run_at
    assert op2 < op3
    assert op2 < op3.run_at

    # Because these have the same values for `run_at`, neither should conclude
    # they are less than the other. It is okay that if we checked them with
    # greater-than evaluation, they would return True (because
    # @functools.total_ordering flips the result from __lt__). In practice,
    # this only arises for actual ties, and we don't care how actual ties are
    # ordered as we maintain the sorted list of scheduled retries.
    assert not (op1 < op2)
    assert not (op2 < op1)


def test_operation_retry_requeues_operation():
    from google.cloud.firestore_v1.bulk_writer import (
        BulkWriterCreateOperation,
        OperationRetry,
    )

    db = _make_sync_client()
    bw = _make_no_send_bulk_writer(db)
    op = BulkWriterCreateOperation(
        reference=db.collection("col").document("retry-doc"),
        document_data={"field": "value"},
        attempts=2,
    )
    retry = OperationRetry(
        operation=op,
        run_at=datetime.datetime.now(tz=datetime.timezone.utc),
    )

    retry.retry(bw)

    assert bw._operations == [op]
    assert bw._operations[0].attempts == 2
    assert len(bw._responses) == 0

    bw.flush()
    assert len(bw._responses) == 1
    assert bw._responses[0][2] == [op]

    bw_immediate = _make_no_send_bulk_writer(db)
    bw_immediate.batch_size = 1
    op_immediate = BulkWriterCreateOperation(
        reference=db.collection("col").document("retry-immediate"),
        document_data={"other": "payload"},
        attempts=3,
    )
    OperationRetry(
        operation=op_immediate,
        run_at=datetime.datetime.now(tz=datetime.timezone.utc),
    ).retry(bw_immediate)

    assert bw_immediate._operations == []
    assert len(bw_immediate._responses) == 1
    assert bw_immediate._responses[0][2] == [op_immediate]


def _get_document_reference(
    client: base_client.BaseClient,
    collection_name: Optional[str] = "col",
    id: Optional[str] = None,
) -> Type:
    return client.collection(collection_name).document(id)


def _make_real_executor_bulk_writer(client, send_fn, options=None):
    from google.cloud.firestore_v1.bulk_batch import BulkWriteBatch
    from google.cloud.firestore_v1.bulk_writer import BulkWriter
    from google.cloud.firestore_v1.types.firestore import BatchWriteResponse

    class RealExecutorBulkWriter(BulkWriter):
        def _send(self, batch: BulkWriteBatch) -> BatchWriteResponse:
            return send_fn(batch)

    return RealExecutorBulkWriter(client=client, options=options)


def _ok_batch_response(batch):
    from google.rpc import status_pb2

    from google.cloud.firestore_v1._helpers import build_timestamp
    from google.cloud.firestore_v1.types.firestore import BatchWriteResponse
    from google.cloud.firestore_v1.types.write import WriteResult

    count = len(batch._document_references)
    return BatchWriteResponse(
        write_results=[
            WriteResult(update_time=build_timestamp()) for _ in range(count)
        ],
        status=[status_pb2.Status(code=0) for _ in range(count)],
    )


def test_bulkwriter_whole_rpc_errors_serial_and_parallel():
    import threading

    import grpc
    from google.api_core import exceptions as core_exceptions
    from google.rpc import code_pb2

    from google.cloud.firestore_v1.bulk_writer import (
        BulkRetry,
        BulkWriterOptions,
        SendMode,
    )

    class _DetailedGrpcError(grpc.RpcError):
        def code(self):
            return grpc.StatusCode.UNAVAILABLE

        def details(self):
            return "grpc unavailable"

    class _UnimplementedNoneDetailsGrpcError(grpc.RpcError):
        def code(self):
            return grpc.StatusCode.UNIMPLEMENTED

        def details(self):
            return None

    unimplemented_none_details = _UnimplementedNoneDetailsGrpcError(
        "unimplemented without details"
    )

    int_status_err = core_exceptions.GoogleAPICallError("int status code")
    int_status_err.grpc_status_code = code_pb2.ABORTED  # type: ignore[assignment]

    retry_resource_exhausted = core_exceptions.RetryError(
        "Deadline exceeded", core_exceptions.ResourceExhausted("quota")
    )
    retry_unavailable = core_exceptions.RetryError(
        "Deadline exceeded", core_exceptions.ServiceUnavailable("down")
    )
    retry_invalid_arg = core_exceptions.RetryError(
        "Deadline exceeded", core_exceptions.InvalidArgument("bad")
    )
    retry_no_cause = core_exceptions.RetryError("Deadline exceeded", None)
    retry_non_rpc_cause = core_exceptions.RetryError(
        "Deadline exceeded", RuntimeError("untyped")
    )

    cases = [
        (
            core_exceptions.ResourceExhausted("quota exceeded"),
            code_pb2.RESOURCE_EXHAUSTED,
            "quota exceeded",
        ),
        (
            core_exceptions.InvalidArgument("bad request"),
            code_pb2.INVALID_ARGUMENT,
            "bad request",
        ),
        (
            int_status_err,
            code_pb2.ABORTED,
            "int status code",
        ),
        (
            core_exceptions.GoogleAPICallError("generic api error"),
            code_pb2.UNKNOWN,
            "generic api error",
        ),
        (
            retry_resource_exhausted,
            code_pb2.DEADLINE_EXCEEDED,
            str(retry_resource_exhausted),
        ),
        (
            retry_unavailable,
            code_pb2.DEADLINE_EXCEEDED,
            str(retry_unavailable),
        ),
        (
            retry_invalid_arg,
            code_pb2.DEADLINE_EXCEEDED,
            str(retry_invalid_arg),
        ),
        (
            retry_no_cause,
            code_pb2.DEADLINE_EXCEEDED,
            str(retry_no_cause),
        ),
        (
            retry_non_rpc_cause,
            code_pb2.DEADLINE_EXCEEDED,
            str(retry_non_rpc_cause),
        ),
        (
            _DetailedGrpcError(),
            code_pb2.UNAVAILABLE,
            "grpc unavailable",
        ),
        (
            unimplemented_none_details,
            code_pb2.UNIMPLEMENTED,
            str(unimplemented_none_details),
        ),
        (
            grpc.RpcError("raw grpc error"),
            code_pb2.UNKNOWN,
            "raw grpc error",
        ),
    ]

    db = _make_sync_client()
    for mode in (SendMode.serial, SendMode.parallel):
        for exc, expected_code, expected_msg in cases:
            errors = []
            err_lock = threading.Lock()

            def _raise_rpc(batch, _exc=exc):
                raise _exc

            bw = _make_real_executor_bulk_writer(
                db,
                _raise_rpc,
                options=BulkWriterOptions(mode=mode, retry=BulkRetry.immediate),
            )

            def _on_error(error, writer):
                with err_lock:
                    errors.append(
                        (error.code, error.message, error.operation.reference.id)
                    )
                return False

            bw.on_write_error(_on_error)
            bw.create(db.collection("col").document("d1"), {"a": 1})
            bw.create(db.collection("col").document("d2"), {"a": 2})
            bw.flush()

            assert bw._in_flight_documents == 0
            assert bw._total_batches_sent == 1
            assert bw._total_write_operations == 2
            assert sorted(errors) == [
                (expected_code, expected_msg, "d1"),
                (expected_code, expected_msg, "d2"),
            ]

    # Retryable whole-RPC failure retries and succeeds on next attempt (real executor).
    attempts = {"count": 0}
    succeeded = []
    lock = threading.Lock()

    def _fail_first_then_succeed(batch):
        with lock:
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise core_exceptions.ServiceUnavailable("transient")
        return _ok_batch_response(batch)

    bw_retry = _make_real_executor_bulk_writer(
        db,
        _fail_first_then_succeed,
        options=BulkWriterOptions(mode=SendMode.parallel, retry=BulkRetry.immediate),
    )
    bw_retry.on_write_result(lambda ref, res, w: succeeded.append(ref.id))
    bw_retry.create(db.collection("col").document("ok1"), {"a": 1})
    bw_retry.flush()

    assert attempts["count"] == 2
    assert succeeded == ["ok1"]
    assert bw_retry._in_flight_documents == 0


def test_bulkwriter_real_executor_many_whole_rpc_failures_no_deadlock():
    import threading

    from google.api_core import exceptions as core_exceptions
    from google.rpc import code_pb2

    from google.cloud.firestore_v1.bulk_writer import (
        BulkRetry,
        BulkWriterOptions,
        SendMode,
    )

    db = _make_sync_client()
    errors = []
    lock = threading.Lock()

    def _always_fail(batch):
        raise core_exceptions.InvalidArgument("payload invalid")

    # 30 batches x 20 ops = 600 ops > 500 max_ops_per_second: would deadlock
    # permanently after batch 26 if `_in_flight_documents` leaked on RPC error.
    bw = _make_real_executor_bulk_writer(
        db,
        _always_fail,
        options=BulkWriterOptions(
            initial_ops_per_second=500,
            max_ops_per_second=500,
            mode=SendMode.parallel,
            retry=BulkRetry.immediate,
        ),
    )

    def _on_error(error, writer):
        with lock:
            errors.append(error.code)
        return False

    bw.on_write_error(_on_error)
    for i in range(600):
        bw.create(db.collection("col").document(f"doc-{i:04d}"), {"i": i})
    bw.flush()

    assert len(errors) == 600
    assert all(code == code_pb2.INVALID_ARGUMENT for code in errors)
    assert bw._in_flight_documents == 0
    assert bw._total_batches_sent == 30
    assert bw._total_write_operations == 600


def test_bulkwriter_real_executor_callback_exception_propagates_from_flush():
    from google.cloud.firestore_v1.bulk_writer import BulkWriterOptions, SendMode

    db = _make_sync_client()
    bw = _make_real_executor_bulk_writer(
        db,
        _ok_batch_response,
        options=BulkWriterOptions(mode=SendMode.parallel),
    )

    def _boom(ref, result, writer):
        raise RuntimeError("callback boom")

    bw.on_write_result(_boom)
    bw.create(db.collection("col").document("d1"), {"a": 1})

    with pytest.raises(RuntimeError, match="callback boom"):
        bw.flush()

    assert bw._in_flight_documents == 0
    assert bw._executor._shutdown is True

    # FakeThreadPoolExecutor runs callback inline inside submit(); verify
    # `_in_flight_documents` is not double-decremented when `_run` already ran.
    bw_fake = _make_no_send_bulk_writer(db)
    bw_fake.on_write_result(_boom)
    bw_fake.create(db.collection("col").document("d2"), {"a": 2})
    with pytest.raises(RuntimeError, match="callback boom"):
        bw_fake.flush()
    assert bw_fake._in_flight_documents == 0

    # If executor.submit() itself raises before `_run` executes, rollback in-flight.
    bw_submit_fail = _make_real_executor_bulk_writer(
        db,
        _ok_batch_response,
        options=BulkWriterOptions(mode=SendMode.parallel),
    )
    bw_submit_fail._executor.shutdown()
    bw_submit_fail._executor.submit = mock.Mock(side_effect=RuntimeError("submit boom"))
    bw_submit_fail._executor._shutdown = False
    bw_submit_fail.create(db.collection("col").document("d3"), {"a": 3})
    with pytest.raises(RuntimeError, match="submit boom"):
        bw_submit_fail.flush()
    assert bw_submit_fail._in_flight_documents == 0


def test_bulkwriter_real_executor_concurrent_retries_and_close_stress():
    import threading
    import time

    from google.api_core import exceptions as core_exceptions
    from google.rpc import code_pb2, status_pb2

    from google.cloud.firestore_v1._helpers import build_timestamp
    from google.cloud.firestore_v1.bulk_writer import (
        BulkRetry,
        BulkWriterOptions,
        SendMode,
    )
    from google.cloud.firestore_v1.types.firestore import BatchWriteResponse
    from google.cloud.firestore_v1.types.write import WriteResult

    db = _make_sync_client()
    lock = threading.Lock()
    seen_docs = set()
    rpc_failed_batches = {"count": 0}
    succeeded_docs = []

    def _flaky_send(batch):
        time.sleep(0.002)
        refs = list(batch._document_references.values())
        with lock:
            if rpc_failed_batches["count"] < 2 and len(refs) == 20:
                rpc_failed_batches["count"] += 1
                raise core_exceptions.ServiceUnavailable("transient whole batch")

            statuses = []
            results = []
            for idx, ref in enumerate(refs):
                if ref.id not in seen_docs and idx % 4 == 0:
                    seen_docs.add(ref.id)
                    statuses.append(
                        status_pb2.Status(code=code_pb2.UNAVAILABLE, message="retry me")
                    )
                    results.append(WriteResult())
                else:
                    seen_docs.add(ref.id)
                    statuses.append(status_pb2.Status(code=0))
                    results.append(WriteResult(update_time=build_timestamp()))

        return BatchWriteResponse(write_results=results, status=statuses)

    bw = _make_real_executor_bulk_writer(
        db,
        _flaky_send,
        options=BulkWriterOptions(
            initial_ops_per_second=500,
            max_ops_per_second=500,
            mode=SendMode.parallel,
            retry=BulkRetry.immediate,
        ),
    )

    def _on_success(ref, result, writer):
        with lock:
            succeeded_docs.append(ref.id)

    bw.on_write_result(_on_success)
    for i in range(200):
        bw.create(db.collection("col").document(f"doc-{i:03d}"), {"i": i})
    bw.close()

    assert len(succeeded_docs) == 200
    assert len(set(succeeded_docs)) == 200
    assert bw._in_flight_documents == 0
    assert not bw._has_pending_retries()
    assert bw._total_batches_sent > 10
    assert bw._total_write_operations > 200


def test_bulkwriter_client_none_compatibility():
    import types

    from google.cloud.firestore_v1.bulk_writer import _database_overhead_bytes

    assert _database_overhead_bytes(None) == 0
    assert _database_overhead_bytes(types.SimpleNamespace(_database_string="")) == 0

    ref_client = _make_sync_client()
    bw = _make_no_send_bulk_writer(client=None)
    assert bw._operations_byte_size == 0

    payload_6m = b"n" * (6 * 1024 * 1024)
    bw.set(ref_client.collection("col").document("d1"), {"v": payload_6m})
    bw.set(ref_client.collection("col").document("d2"), {"v": payload_6m})
    bw.flush()

    assert len(bw._responses) == 2
    assert [len(ops) for _, _, ops in bw._responses] == [1, 1]


def test_bulkwriter_real_executor_retry_error_no_nested_retry_and_close_oversized_retry():
    import concurrent.futures
    import threading

    from google.api_core import exceptions as core_exceptions

    from google.cloud.firestore_v1.bulk_writer import (
        _MAX_BATCH_BYTES,
        BulkRetry,
        BulkWriterOptions,
        SendMode,
    )

    db = _make_sync_client()

    # RetryError (exhausted GAPIC retry deadline) must NOT trigger a second
    # nested retry layer in BulkWriter under the default error handler, even
    # when its cause was a retryable ServiceUnavailable error.
    retry_err_attempts = {"count": 0}
    retry_err_lock = threading.Lock()

    def _always_raise_retry_error(batch):
        with retry_err_lock:
            retry_err_attempts["count"] += 1
        raise core_exceptions.RetryError(
            "Deadline of 60.0s exceeded",
            core_exceptions.ServiceUnavailable("transient"),
        )

    bw_no_nest = _make_real_executor_bulk_writer(
        db,
        _always_raise_retry_error,
        options=BulkWriterOptions(mode=SendMode.parallel, retry=BulkRetry.immediate),
    )
    bw_no_nest.create(db.collection("col").document("no_nested_retry"), {"a": 1})
    bw_no_nest.flush()
    assert retry_err_attempts["count"] == 1
    assert bw_no_nest._total_batches_sent == 1
    assert bw_no_nest._in_flight_documents == 0

    # Oversized (>10 MiB) write hitting a retryable error while close() has
    # already flipped _is_open=False must retry and complete cleanly.
    send_started = threading.Event()
    allow_attempt_1_fail = threading.Event()
    attempts = {"count": 0}
    succeeded = []
    lock = threading.Lock()

    def _send_unavailable_during_close(batch):
        with lock:
            attempts["count"] += 1
            attempt = attempts["count"]
        if attempt == 1:
            send_started.set()
            assert allow_attempt_1_fail.wait(timeout=5.0)
            raise core_exceptions.ServiceUnavailable("transient")
        return _ok_batch_response(batch)

    bw = _make_real_executor_bulk_writer(
        db,
        _send_unavailable_during_close,
        options=BulkWriterOptions(mode=SendMode.parallel, retry=BulkRetry.immediate),
    )
    bw.on_write_result(lambda ref, res, w: succeeded.append(ref.id))

    oversized = b"z" * (_MAX_BATCH_BYTES + 1024)
    bw.set(db.collection("col").document("oversized_close"), {"blob": oversized})
    assert send_started.wait(timeout=5.0)

    close_entered_flush = threading.Event()
    original_flush = bw.flush

    def _signaling_flush():
        close_entered_flush.set()
        original_flush()

    bw.flush = _signaling_flush

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as close_pool:
        close_future = close_pool.submit(bw.close)
        # Wait until close() has flipped _is_open to False and entered flush().
        assert close_entered_flush.wait(timeout=5.0)
        assert bw._is_open is False
        allow_attempt_1_fail.set()
        close_future.result(timeout=5.0)
    assert attempts["count"] == 2
    assert succeeded == ["oversized_close"]
    assert bw._in_flight_documents == 0
    assert bw._is_open is False
