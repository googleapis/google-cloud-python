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

from typing import Any
from unittest import mock

from google.api_core.exceptions import (
    Aborted,
    InternalServerError,
    ServiceUnavailable,
)
from google.rpc import code_pb2

from google.cloud.spanner_v1 import (
    BeginTransactionRequest,
    CommitRequest,
    KeySet,
    Partition,
    PartitionQueryRequest,
    PartitionReadRequest,
    PartitionResponse,
)
from google.cloud.spanner_v1.request_id_header import REQ_RAND_PROCESS_ID
from tests._interceptors import (
    XGoogRequestIDHeaderAsyncInterceptor,
    XGoogRequestIDHeaderInterceptor,
)
from tests.mockserver_tests.mock_server_test_base import (
    AsyncMockServerTestBase,
    MockServerTestBase,
    _make_status,
    aborted_status,
    add_error,
    internal_server_error_status,
    unavailable_status,
)
from tests.mockserver_tests.mock_spanner import SpannerServicer


def _resource_exhausted_status() -> Any:
    return _make_status(code_pb2.RESOURCE_EXHAUSTED, "Resource exhausted.")


class _SnapshotUnaryRetryAssertionsMixin:
    """Shared wire request-ID assertions for snapshot unary RPC retries."""

    def _segments_for_method(
        self, method_suffix: str
    ) -> list[tuple[int, int, int, int, int, int]]:
        return [
            segment[1]
            for segment in self._x_goog_request_id_interceptor.unary_request_ids
            if segment[0].endswith(method_suffix)
        ]

    @staticmethod
    def _format_segment(segment: tuple[int, int, int, int, int, int]) -> str:
        return ".".join(str(part) for part in segment)

    def _assert_gapic_backoff_delays(
        self, sleep_mock: mock.Mock, expected_count: int = 3
    ) -> None:
        self.assertEqual(sleep_mock.call_count, expected_count)
        for attempt_index, call_entry in enumerate(sleep_mock.call_args_list):
            sleep_seconds = call_entry.args[0]
            max_expected_delay = 0.25 * (1.3**attempt_index)
            self.assertGreaterEqual(sleep_seconds, 0.0)
            self.assertLessEqual(sleep_seconds, max_expected_delay + 1e-9)

    def _assert_same_request_incrementing_attempts(
        self, database: Any, method_suffix: str, expected_attempts: int
    ) -> None:
        segments = self._segments_for_method(method_suffix)
        self.assertEqual(len(segments), expected_attempts)
        nth_request = segments[0][4]
        expected_segments = [
            (
                1,
                REQ_RAND_PROCESS_ID,
                database._nth_client_id,
                database._channel_id,
                nth_request,
                attempt_number,
            )
            for attempt_number in range(1, expected_attempts + 1)
        ]
        self.assertEqual(segments, expected_segments)


class TestSnapshotUnaryRetry(_SnapshotUnaryRetryAssertionsMixin, MockServerTestBase):
    def setUp(self) -> None:
        super().setUp()
        self._x_goog_request_id_interceptor = XGoogRequestIDHeaderInterceptor()

    @property
    def database(self) -> Any:
        if self._database is None:
            self._database = self.create_database(
                interceptors=[self._x_goog_request_id_interceptor]
            )
        return self._database

    def test_begin_transaction_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(
            SpannerServicer.BeginTransaction.__name__, _resource_exhausted_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            mock.patch("google.api_core.retry.retry_unary.time.sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            transaction_id = snapshot.begin()

        self.assertIsNotNone(transaction_id)
        self._assert_gapic_backoff_delays(sleep_mock)
        begin_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, BeginTransactionRequest)
        ]
        self.assertEqual(len(begin_requests), 4)
        self._assert_same_request_incrementing_attempts(
            self.database, "/BeginTransaction", expected_attempts=4
        )

    def test_begin_transaction_non_retryable_error_does_not_retry(self) -> None:
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("permanent failure"),
        )
        with (
            mock.patch("google.api_core.retry.retry_unary.time.sleep") as no_sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
            self.assertRaisesRegex(
                InternalServerError, "permanent failure"
            ) as raised_context,
        ):
            snapshot.begin()
        no_sleep_mock.assert_not_called()
        non_retryable_segments = self._segments_for_method("/BeginTransaction")
        self.assertEqual(len(non_retryable_segments), 1)
        self.assertEqual(non_retryable_segments[0][5], 1)
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(non_retryable_segments[0]),
        )

    def test_begin_transaction_aborted_propagates_to_run_in_transaction(self) -> None:
        # Direct begin() does not retry Aborted internally.
        add_error(SpannerServicer.BeginTransaction.__name__, aborted_status())
        with (
            mock.patch("google.api_core.retry.retry_unary.time.sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
            self.assertRaisesRegex(
                Aborted, "Transaction was aborted"
            ) as raised_context,
        ):
            snapshot.begin()

        sleep_mock.assert_not_called()
        direct_begin_segments = self._segments_for_method("/BeginTransaction")
        self.assertEqual(len(direct_begin_segments), 1)
        self.assertEqual(direct_begin_segments[0][5], 1)
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(direct_begin_segments[0]),
        )

        # In run_in_transaction, Aborted on BeginTransaction bubbles out and
        # retries with a new request number and attempt=1.
        begin_count_before = len(self._segments_for_method("/BeginTransaction"))
        self.spanner_service.clear_requests()
        add_error(SpannerServicer.BeginTransaction.__name__, aborted_status())

        def insert_mutations(transaction: Any) -> None:
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )

        with mock.patch("google.cloud.spanner_v1._helpers.time.sleep") as sleep_mock:
            self.database.run_in_transaction(insert_mutations)

        sleep_mock.assert_called_once_with(1e-9)
        transaction_requests = [
            type(request)
            for request in self.spanner_service.requests
            if isinstance(request, (BeginTransactionRequest, CommitRequest))
        ]
        self.assertEqual(
            transaction_requests,
            [BeginTransactionRequest, BeginTransactionRequest, CommitRequest],
        )
        begin_segments = self._segments_for_method("/BeginTransaction")[
            begin_count_before:
        ]
        self.assertEqual(len(begin_segments), 2)
        self.assertEqual(begin_segments[0][5], 1)
        self.assertEqual(begin_segments[1][5], 1)
        self.assertGreater(begin_segments[1][4], begin_segments[0][4])

    def test_partition_read_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        self.spanner_service.mock_spanner.add_partition_result(
            "Singers",
            PartitionResponse(partitions=[Partition(partition_token=b"read-token-1")]),
        )
        add_error(SpannerServicer.PartitionRead.__name__, unavailable_status())
        add_error(SpannerServicer.PartitionRead.__name__, _resource_exhausted_status())
        add_error(
            SpannerServicer.PartitionRead.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            mock.patch("google.api_core.retry.retry_unary.time.sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            tokens = snapshot.partition_read(
                table="Singers",
                columns=("SingerId",),
                keyset=KeySet(all_=True),
            )

            self.assertEqual(tokens, [b"read-token-1"])
            self._assert_gapic_backoff_delays(sleep_mock)
            partition_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, PartitionReadRequest)
            ]
            self.assertEqual(len(partition_requests), 4)
            self._assert_same_request_incrementing_attempts(
                self.database, "/PartitionRead", expected_attempts=4
            )

            # Verify retry=None disables retries on the wire and augments errors.
            read_count_before = len(self._segments_for_method("/PartitionRead"))
            add_error(SpannerServicer.PartitionRead.__name__, unavailable_status())
            with self.assertRaisesRegex(
                ServiceUnavailable, "Service unavailable"
            ) as raised_context:
                snapshot.partition_read(
                    table="Singers",
                    columns=("SingerId",),
                    keyset=KeySet(all_=True),
                    retry=None,
                )
            no_retry_segments = self._segments_for_method("/PartitionRead")[
                read_count_before:
            ]
            self.assertEqual(len(no_retry_segments), 1)
            self.assertEqual(no_retry_segments[0][5], 1)
            self.assertEqual(
                raised_context.exception.request_id,
                self._format_segment(no_retry_segments[0]),
            )

            # Verify non-retryable errors stop immediately and include request_id.
            read_count_before = len(self._segments_for_method("/PartitionRead"))
            add_error(
                SpannerServicer.PartitionRead.__name__,
                internal_server_error_status("permanent read failure"),
            )
            sleep_mock.reset_mock()
            with self.assertRaisesRegex(
                InternalServerError, "permanent read failure"
            ) as raised_context:
                snapshot.partition_read(
                    table="Singers",
                    columns=("SingerId",),
                    keyset=KeySet(all_=True),
                )
            sleep_mock.assert_not_called()
            non_retryable_segments = self._segments_for_method("/PartitionRead")[
                read_count_before:
            ]
            self.assertEqual(len(non_retryable_segments), 1)
            self.assertEqual(non_retryable_segments[0][5], 1)
            self.assertEqual(
                raised_context.exception.request_id,
                self._format_segment(non_retryable_segments[0]),
            )

    def test_partition_query_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        sql = "SELECT SingerId FROM Singers"
        self.spanner_service.mock_spanner.add_partition_result(
            sql,
            PartitionResponse(partitions=[Partition(partition_token=b"query-token-1")]),
        )
        add_error(SpannerServicer.PartitionQuery.__name__, unavailable_status())
        add_error(SpannerServicer.PartitionQuery.__name__, _resource_exhausted_status())
        add_error(
            SpannerServicer.PartitionQuery.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        with (
            mock.patch("google.api_core.retry.retry_unary.time.sleep") as sleep_mock,
            self.database.snapshot(multi_use=True) as snapshot,
        ):
            snapshot.begin()
            tokens = snapshot.partition_query(sql)

            self.assertEqual(tokens, [b"query-token-1"])
            self._assert_gapic_backoff_delays(sleep_mock)
            partition_requests = [
                request
                for request in self.spanner_service.requests
                if isinstance(request, PartitionQueryRequest)
            ]
            self.assertEqual(len(partition_requests), 4)
            self._assert_same_request_incrementing_attempts(
                self.database, "/PartitionQuery", expected_attempts=4
            )

            # Verify retry=None disables retries on the wire and augments errors.
            query_count_before = len(self._segments_for_method("/PartitionQuery"))
            add_error(SpannerServicer.PartitionQuery.__name__, unavailable_status())
            with self.assertRaisesRegex(
                ServiceUnavailable, "Service unavailable"
            ) as raised_context:
                snapshot.partition_query(sql, retry=None)
            no_retry_segments = self._segments_for_method("/PartitionQuery")[
                query_count_before:
            ]
            self.assertEqual(len(no_retry_segments), 1)
            self.assertEqual(no_retry_segments[0][5], 1)
            self.assertEqual(
                raised_context.exception.request_id,
                self._format_segment(no_retry_segments[0]),
            )

            # Verify non-retryable errors stop immediately and include request_id.
            query_count_before = len(self._segments_for_method("/PartitionQuery"))
            add_error(
                SpannerServicer.PartitionQuery.__name__,
                internal_server_error_status("permanent query failure"),
            )
            sleep_mock.reset_mock()
            with self.assertRaisesRegex(
                InternalServerError, "permanent query failure"
            ) as raised_context:
                snapshot.partition_query(sql)
            sleep_mock.assert_not_called()
            non_retryable_segments = self._segments_for_method("/PartitionQuery")[
                query_count_before:
            ]
            self.assertEqual(len(non_retryable_segments), 1)
            self.assertEqual(non_retryable_segments[0][5], 1)
            self.assertEqual(
                raised_context.exception.request_id,
                self._format_segment(non_retryable_segments[0]),
            )


class TestSnapshotUnaryRetryAsync(
    _SnapshotUnaryRetryAssertionsMixin, AsyncMockServerTestBase
):
    async def asyncSetUp(self) -> None:
        await super().asyncSetUp()
        self._x_goog_request_id_interceptor = XGoogRequestIDHeaderAsyncInterceptor()

    async def get_database(self) -> Any:
        if self._database is None:
            self._database = await self.create_database(
                interceptors=[self._x_goog_request_id_interceptor]
            )
        return self._database

    async def test_async_begin_transaction_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        add_error(SpannerServicer.BeginTransaction.__name__, unavailable_status())
        add_error(
            SpannerServicer.BeginTransaction.__name__, _resource_exhausted_status()
        )
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        database = await self.get_database()
        with mock.patch(
            "google.api_core.retry.retry_unary_async.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                transaction_id = await snapshot.begin()

        self.assertIsNotNone(transaction_id)
        self._assert_gapic_backoff_delays(sleep_mock)
        begin_requests = [
            request
            for request in self.spanner_service.requests
            if isinstance(request, BeginTransactionRequest)
        ]
        self.assertEqual(len(begin_requests), 4)
        self._assert_same_request_incrementing_attempts(
            database, "/BeginTransaction", expected_attempts=4
        )

    async def test_async_begin_transaction_non_retryable_error_does_not_retry(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(
            SpannerServicer.BeginTransaction.__name__,
            internal_server_error_status("permanent failure"),
        )
        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as no_sleep_mock,
            self.assertRaisesRegex(
                InternalServerError, "permanent failure"
            ) as raised_context,
        ):
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
        no_sleep_mock.assert_not_called()
        non_retryable_segments = self._segments_for_method("/BeginTransaction")
        self.assertEqual(len(non_retryable_segments), 1)
        self.assertEqual(non_retryable_segments[0][5], 1)
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(non_retryable_segments[0]),
        )

    async def test_async_begin_transaction_aborted_propagates_to_run_in_transaction(
        self,
    ) -> None:
        database = await self.get_database()
        add_error(SpannerServicer.BeginTransaction.__name__, aborted_status())
        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
            self.assertRaisesRegex(
                Aborted, "Transaction was aborted"
            ) as raised_context,
        ):
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()

        sleep_mock.assert_not_called()
        direct_begin_segments = self._segments_for_method("/BeginTransaction")
        self.assertEqual(len(direct_begin_segments), 1)
        self.assertEqual(direct_begin_segments[0][5], 1)
        self.assertEqual(
            raised_context.exception.request_id,
            self._format_segment(direct_begin_segments[0]),
        )

        begin_count_before = len(self._segments_for_method("/BeginTransaction"))
        self.spanner_service.clear_requests()
        add_error(SpannerServicer.BeginTransaction.__name__, aborted_status())

        async def insert_mutations(transaction: Any) -> None:
            transaction.insert(
                table="Singers",
                columns=("SingerId", "FirstName"),
                values=[(1, "Marc")],
            )

        with mock.patch(
            "google.cloud.spanner_v1._async._helpers.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            await database.run_in_transaction(insert_mutations)

        sleep_mock.assert_called_once_with(1e-9)
        transaction_requests = [
            type(request)
            for request in self.spanner_service.requests
            if isinstance(request, (BeginTransactionRequest, CommitRequest))
        ]
        self.assertEqual(
            transaction_requests,
            [BeginTransactionRequest, BeginTransactionRequest, CommitRequest],
        )
        begin_segments = self._segments_for_method("/BeginTransaction")[
            begin_count_before:
        ]
        self.assertEqual(len(begin_segments), 2)
        self.assertEqual(begin_segments[0][5], 1)
        self.assertEqual(begin_segments[1][5], 1)
        self.assertGreater(begin_segments[1][4], begin_segments[0][4])

    async def test_async_partition_read_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        self.spanner_service.mock_spanner.add_partition_result(
            "Singers",
            PartitionResponse(partitions=[Partition(partition_token=b"read-token-1")]),
        )
        add_error(SpannerServicer.PartitionRead.__name__, unavailable_status())
        add_error(SpannerServicer.PartitionRead.__name__, _resource_exhausted_status())
        add_error(
            SpannerServicer.PartitionRead.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        database = await self.get_database()
        with mock.patch(
            "google.api_core.retry.retry_unary_async.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                tokens = await snapshot.partition_read(
                    table="Singers",
                    columns=("SingerId",),
                    keyset=KeySet(all_=True),
                )

                self.assertEqual(tokens, [b"read-token-1"])
                self._assert_gapic_backoff_delays(sleep_mock)
                partition_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, PartitionReadRequest)
                ]
                self.assertEqual(len(partition_requests), 4)
                self._assert_same_request_incrementing_attempts(
                    database, "/PartitionRead", expected_attempts=4
                )

                read_count_before = len(self._segments_for_method("/PartitionRead"))
                add_error(SpannerServicer.PartitionRead.__name__, unavailable_status())
                with self.assertRaisesRegex(
                    ServiceUnavailable, "Service unavailable"
                ) as raised_context:
                    await snapshot.partition_read(
                        table="Singers",
                        columns=("SingerId",),
                        keyset=KeySet(all_=True),
                        retry=None,
                    )
                no_retry_segments = self._segments_for_method("/PartitionRead")[
                    read_count_before:
                ]
                self.assertEqual(len(no_retry_segments), 1)
                self.assertEqual(no_retry_segments[0][5], 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(no_retry_segments[0]),
                )

                read_count_before = len(self._segments_for_method("/PartitionRead"))
                add_error(
                    SpannerServicer.PartitionRead.__name__,
                    internal_server_error_status("permanent read failure"),
                )
                sleep_mock.reset_mock()
                with self.assertRaisesRegex(
                    InternalServerError, "permanent read failure"
                ) as raised_context:
                    await snapshot.partition_read(
                        table="Singers",
                        columns=("SingerId",),
                        keyset=KeySet(all_=True),
                    )
                sleep_mock.assert_not_called()
                non_retryable_segments = self._segments_for_method("/PartitionRead")[
                    read_count_before:
                ]
                self.assertEqual(len(non_retryable_segments), 1)
                self.assertEqual(non_retryable_segments[0][5], 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(non_retryable_segments[0]),
                )

    async def test_async_partition_query_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        sql = "SELECT SingerId FROM Singers"
        self.spanner_service.mock_spanner.add_partition_result(
            sql,
            PartitionResponse(partitions=[Partition(partition_token=b"query-token-1")]),
        )
        add_error(SpannerServicer.PartitionQuery.__name__, unavailable_status())
        add_error(SpannerServicer.PartitionQuery.__name__, _resource_exhausted_status())
        add_error(
            SpannerServicer.PartitionQuery.__name__,
            internal_server_error_status("RST_STREAM"),
        )

        database = await self.get_database()
        with mock.patch(
            "google.api_core.retry.retry_unary_async.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            async with database.snapshot(multi_use=True) as snapshot:
                await snapshot.begin()
                tokens = await snapshot.partition_query(sql)

                self.assertEqual(tokens, [b"query-token-1"])
                self._assert_gapic_backoff_delays(sleep_mock)
                partition_requests = [
                    request
                    for request in self.spanner_service.requests
                    if isinstance(request, PartitionQueryRequest)
                ]
                self.assertEqual(len(partition_requests), 4)
                self._assert_same_request_incrementing_attempts(
                    database, "/PartitionQuery", expected_attempts=4
                )

                query_count_before = len(self._segments_for_method("/PartitionQuery"))
                add_error(SpannerServicer.PartitionQuery.__name__, unavailable_status())
                with self.assertRaisesRegex(
                    ServiceUnavailable, "Service unavailable"
                ) as raised_context:
                    await snapshot.partition_query(sql, retry=None)
                no_retry_segments = self._segments_for_method("/PartitionQuery")[
                    query_count_before:
                ]
                self.assertEqual(len(no_retry_segments), 1)
                self.assertEqual(no_retry_segments[0][5], 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(no_retry_segments[0]),
                )

                query_count_before = len(self._segments_for_method("/PartitionQuery"))
                add_error(
                    SpannerServicer.PartitionQuery.__name__,
                    internal_server_error_status("permanent query failure"),
                )
                sleep_mock.reset_mock()
                with self.assertRaisesRegex(
                    InternalServerError, "permanent query failure"
                ) as raised_context:
                    await snapshot.partition_query(sql)
                sleep_mock.assert_not_called()
                non_retryable_segments = self._segments_for_method("/PartitionQuery")[
                    query_count_before:
                ]
                self.assertEqual(len(non_retryable_segments), 1)
                self.assertEqual(non_retryable_segments[0][5], 1)
                self.assertEqual(
                    raised_context.exception.request_id,
                    self._format_segment(non_retryable_segments[0]),
                )
