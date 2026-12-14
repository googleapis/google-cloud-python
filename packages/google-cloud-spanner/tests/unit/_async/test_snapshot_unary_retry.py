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
import contextlib
import datetime
import time
import unittest
from collections.abc import Callable, Iterator, Sequence
from types import SimpleNamespace
from typing import Any, Optional
from unittest import mock

import grpc
from google.api_core import datetime_helpers, gapic_v1
from google.api_core.exceptions import (
    Aborted,
    InternalServerError,
    InvalidArgument,
    ResourceExhausted,
    RetryError,
    ServiceUnavailable,
)
from google.api_core.retry import AsyncRetry, retry_base, retry_unary_async
from google.api_core.timeout import ExponentialTimeout

from google.cloud.spanner_v1._async._retry import resolve_unary_retry
from google.cloud.spanner_v1._async.snapshot import Snapshot
from google.cloud.spanner_v1._async.transaction import (
    DefaultTransactionOptions,
    Transaction,
)
from google.cloud.spanner_v1._helpers import _augment_errors_with_request_id
from google.cloud.spanner_v1.keyset import KeySet
from google.cloud.spanner_v1.services.spanner import SpannerAsyncClient
from google.cloud.spanner_v1.services.spanner.transports.grpc_asyncio import (
    SpannerGrpcAsyncIOTransport,
)
from google.cloud.spanner_v1.types import (
    MultiplexedSessionPrecommitToken,
    Partition,
    PartitionResponse,
)
from google.cloud.spanner_v1.types import Transaction as TransactionPB
from google.cloud.spanner_v1.types.mutation import Mutation

TABLE_NAME = "citizens"
COLUMNS = ["email", "first_name", "last_name", "age"]
SQL_QUERY = "SELECT email FROM citizens"
TRANSACTION_ID = b"TRANSACTION-ID"
SESSION_NAME = "projects/p/instances/i/databases/d/sessions/s"
DATABASE_NAME = "projects/p/instances/i/databases/d"


def _create_mock_async_channel() -> mock.Mock:
    """Create a hermetic autospec gRPC asyncio channel with distinct stubs."""
    channel = mock.create_autospec(grpc.aio.Channel, instance=True)
    channel._unary_unary_interceptors = []
    channel.unary_unary.side_effect = lambda *args, **kwargs: mock.MagicMock()
    channel.unary_stream.side_effect = lambda *args, **kwargs: mock.MagicMock()
    return channel


class _FakeDatabase:
    """Minimal database test double tracking request-ID augmentation calls."""

    def __init__(self, spanner_api: Any, next_nth_request: int = 1) -> None:
        self.name = DATABASE_NAME
        self.spanner_api = spanner_api
        self._route_to_leader_enabled = True
        self._directed_read_options = None
        self._nth_request_value = next_nth_request
        self._instance = SimpleNamespace(
            _client=SimpleNamespace(_client_context=None, _query_options=None)
        )
        self.observability_options = None
        self.default_transaction_options = DefaultTransactionOptions()

    @property
    def _next_nth_request(self) -> int:
        current = self._nth_request_value
        self._nth_request_value += 1
        return current

    @property
    def _resource_info(self) -> dict[str, str]:
        return {"project": "p", "instance": "i", "database": "d"}

    def with_error_augmentation(
        self,
        nth_request: int,
        nth_attempt: int,
        prior_metadata: Optional[list[tuple[str, str]]] = None,
        span: Any = None,
    ) -> tuple[list[tuple[str, str]], Any]:
        request_id = f"1.0.1.1.{nth_request}.{nth_attempt}"
        metadata = list(prior_metadata) if prior_metadata else []
        metadata.append(("x-goog-spanner-request-id", request_id))
        if span is not None and span.is_recording():
            span.set_attribute("x_goog_spanner_request_id", request_id)
        return metadata, _augment_errors_with_request_id(request_id)


class _FakeSession:
    """Minimal session test double for Snapshot unary RPC tests."""

    def __init__(self, database: _FakeDatabase) -> None:
        self._database = database
        self.name = SESSION_NAME
        self.session_id = "s"


def _extract_request_id(metadata: list[tuple[str, str]]) -> str:
    for key, value in metadata:
        if key == "x-goog-spanner-request-id":
            return value
    raise AssertionError(f"Missing x-goog-spanner-request-id in {metadata!r}")


def _make_partition_response(token: bytes = b"TOKEN-1") -> PartitionResponse:
    return PartitionResponse(
        partitions=[Partition(partition_token=token)],
        transaction=TransactionPB(id=TRANSACTION_ID),
    )


def _make_fake_datetime_module(
    current_time: list[datetime.datetime],
) -> SimpleNamespace:
    class _FakeDatetime(datetime.datetime):
        @classmethod
        def now(cls, tz: Optional[datetime.tzinfo] = None) -> datetime.datetime:
            timestamp = current_time[0]
            return timestamp if tz is None else timestamp.replace(tzinfo=tz)

    return SimpleNamespace(
        datetime=_FakeDatetime,
        timezone=datetime.timezone,
        timedelta=datetime.timedelta,
    )


class _ScopedModuleProxy:
    """Module proxy overriding selected attributes without mutating the module."""

    def __init__(self, module: Any, **overrides: Any) -> None:
        self._module = module
        self._overrides = overrides

    def __getattr__(self, name: str) -> Any:
        if name in self._overrides:
            return self._overrides[name]
        return getattr(self._module, name)


@contextlib.contextmanager
def _patch_retry_sleep(
    *,
    monotonic_clock: Optional[Callable[[], float]] = None,
    sleep_side_effect: Any = None,
) -> Iterator[mock.AsyncMock]:
    """Patch retry sleep and optional monotonic clock only on api_core retry modules."""
    sleep_mock = mock.AsyncMock(side_effect=sleep_side_effect)
    with contextlib.ExitStack() as exit_stack:
        exit_stack.enter_context(
            mock.patch.object(
                retry_unary_async,
                "asyncio",
                _ScopedModuleProxy(asyncio, sleep=sleep_mock),
            )
        )
        if monotonic_clock is not None:
            fake_time = _ScopedModuleProxy(time, monotonic=monotonic_clock)
            exit_stack.enter_context(mock.patch.object(retry_base, "time", fake_time))
            exit_stack.enter_context(
                mock.patch.object(retry_unary_async, "time", fake_time)
            )
        yield sleep_mock


class TestSnapshotUnaryRetry(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        super().setUp()
        for target in (
            "google.cloud.spanner_v1._opentelemetry_tracing._get_cloud_region",
            "google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory._get_cloud_region",
        ):
            patcher = mock.patch(target, return_value="global")
            patcher.start()
            self.addCleanup(patcher.stop)

    def _make_snapshot(
        self,
        spanner_api: Any,
        *,
        begun: bool = False,
        next_nth_request: int = 1,
    ) -> tuple[Snapshot, _FakeDatabase]:
        database = _FakeDatabase(
            spanner_api=spanner_api,
            next_nth_request=next_nth_request,
        )
        session = _FakeSession(database)
        snapshot = Snapshot(session, multi_use=True)
        if begun:
            snapshot._transaction_id = TRANSACTION_ID
        return snapshot, database

    def _make_transaction(
        self,
        spanner_api: Any,
        *,
        next_nth_request: int = 1,
        transaction_tag: Optional[str] = None,
    ) -> tuple[Transaction, _FakeDatabase]:
        database = _FakeDatabase(
            spanner_api=spanner_api,
            next_nth_request=next_nth_request,
        )
        session = _FakeSession(database)
        transaction = Transaction(session)
        if transaction_tag is not None:
            transaction.transaction_tag = transaction_tag
        return transaction, database

    async def test_begin_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        api = mock.MagicMock()
        api.begin_transaction = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("unavailable"),
                ResourceExhausted("exhausted"),
                InternalServerError(
                    "Received unexpected EOS on DATA frame from server"
                ),
                TransactionPB(id=TRANSACTION_ID),
            ]
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=7)

        with _patch_retry_sleep() as sleep_mock:
            transaction_id = await snapshot.begin()

        self.assertEqual(transaction_id, TRANSACTION_ID)
        self.assertEqual(snapshot._transaction_id, TRANSACTION_ID)
        self.assertEqual(api.begin_transaction.call_count, 4)
        self.assertEqual(sleep_mock.call_count, 3)

        request_ids = [
            _extract_request_id(call_entry.kwargs["metadata"])
            for call_entry in api.begin_transaction.call_args_list
        ]
        self.assertEqual(
            request_ids,
            ["1.0.1.1.7.1", "1.0.1.1.7.2", "1.0.1.1.7.3", "1.0.1.1.7.4"],
        )
        for call_entry in api.begin_transaction.call_args_list:
            self.assertIsNone(call_entry.kwargs["retry"])
            self.assertIsNone(call_entry.kwargs["timeout"])

    async def test_transaction_begin_retries_transient_errors_preserving_rw_fields(
        self,
    ) -> None:
        precommit_token = MultiplexedSessionPrecommitToken(
            precommit_token=b"token", seq_num=2
        )
        mutation = Mutation(
            insert=Mutation.Write(table=TABLE_NAME, columns=COLUMNS, values=[])
        )
        api = mock.MagicMock()
        api.begin_transaction = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("unavailable"),
                ResourceExhausted("exhausted"),
                InternalServerError("RST_STREAM"),
                TransactionPB(id=TRANSACTION_ID, precommit_token=precommit_token),
            ]
        )
        transaction, _ = self._make_transaction(
            api, next_nth_request=18, transaction_tag="rw-tag"
        )

        with _patch_retry_sleep() as sleep_mock:
            transaction_id = await transaction._begin_transaction(mutation=mutation)

        self.assertEqual(transaction_id, TRANSACTION_ID)
        self.assertEqual(transaction._transaction_id, TRANSACTION_ID)
        self.assertEqual(transaction._precommit_token, precommit_token)
        self.assertEqual(api.begin_transaction.call_count, 4)
        self.assertEqual(sleep_mock.call_count, 3)

        request_ids = [
            _extract_request_id(call_entry.kwargs["metadata"])
            for call_entry in api.begin_transaction.call_args_list
        ]
        self.assertEqual(
            request_ids,
            ["1.0.1.1.18.1", "1.0.1.1.18.2", "1.0.1.1.18.3", "1.0.1.1.18.4"],
        )
        for call_entry in api.begin_transaction.call_args_list:
            self.assertIsNone(call_entry.kwargs["retry"])
            self.assertIsNone(call_entry.kwargs["timeout"])
            self.assertIn(
                ("x-goog-spanner-route-to-leader", "true"),
                call_entry.kwargs["metadata"],
            )
            begin_request = call_entry.kwargs["request"]
            self.assertEqual(begin_request.mutation_key, mutation)
            self.assertEqual(begin_request.request_options.transaction_tag, "rw-tag")

    async def test_begin_transient_error_then_aborted_stops_with_second_attempt_id(
        self,
    ) -> None:
        api = mock.MagicMock()
        api.begin_transaction = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("temporary outage"),
                Aborted("aborted on second attempt"),
                TransactionPB(id=TRANSACTION_ID),
            ]
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=19)

        with (
            _patch_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(
                Aborted, "aborted on second attempt"
            ) as raised_context,
        ):
            await snapshot.begin()

        self.assertEqual(api.begin_transaction.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(raised_context.exception.request_id, "1.0.1.1.19.2")

    async def test_begin_propagates_aborted_and_non_retryable_errors_without_retry(
        self,
    ) -> None:
        cases = (
            ("aborted", Aborted("transaction aborted"), "transaction aborted"),
            (
                "non_retryable_internal",
                InternalServerError("permanent internal failure"),
                "permanent internal failure",
            ),
            ("invalid_argument", InvalidArgument("bad request"), "bad request"),
        )
        for label, exception, message_pattern in cases:
            with self.subTest(case=label):
                api = mock.MagicMock()
                api.begin_transaction = mock.AsyncMock(
                    side_effect=[exception, TransactionPB(id=TRANSACTION_ID)]
                )
                snapshot, _ = self._make_snapshot(api, next_nth_request=3)

                with (
                    _patch_retry_sleep() as sleep_mock,
                    self.assertRaisesRegex(
                        type(exception), message_pattern
                    ) as raised_context,
                ):
                    await snapshot.begin()

                self.assertEqual(api.begin_transaction.call_count, 1)
                sleep_mock.assert_not_called()
                self.assertEqual(raised_context.exception.request_id, "1.0.1.1.3.1")
                self.assertIsNone(api.begin_transaction.call_args.kwargs["retry"])
                self.assertIsNone(api.begin_transaction.call_args.kwargs["timeout"])

    async def test_begin_wrapped_transport_shrinks_timeout_and_skips_aborted(
        self,
    ) -> None:
        transport = SpannerGrpcAsyncIOTransport(channel=_create_mock_async_channel())
        client = SpannerAsyncClient(transport=transport)
        resolved_retry = resolve_unary_retry(
            client, "begin_transaction", gapic_v1.method.DEFAULT
        )
        self.assertEqual(resolved_retry._initial, 0.25)
        self.assertEqual(resolved_retry._maximum, 32.0)
        self.assertEqual(resolved_retry._multiplier, 1.3)
        self.assertEqual(resolved_retry._timeout, 30.0)

        observed_calls: list[tuple[Optional[float], str]] = []
        current_time = [datetime.datetime(2026, 1, 1, 0, 0, 0)]

        async def fake_begin_rpc(
            request: Any,
            *,
            timeout: Optional[float] = None,
            metadata: Sequence[tuple[str, str]] = (),
        ) -> TransactionPB:
            del request
            observed_calls.append((timeout, _extract_request_id(list(metadata))))
            if len(observed_calls) == 1:
                current_time[0] += datetime.timedelta(seconds=20.0)
                raise InternalServerError("RST_STREAM")
            return TransactionPB(id=TRANSACTION_ID)

        original_stub = transport.begin_transaction
        existing_wrapped = transport._wrapped_methods[original_stub]
        transport._wrapped_methods[original_stub] = gapic_v1.method_async.wrap_method(
            fake_begin_rpc,
            default_retry=existing_wrapped._retry,
            default_timeout=existing_wrapped._timeout,
        )

        snapshot, _ = self._make_snapshot(client, next_nth_request=11)
        with (
            mock.patch.object(
                datetime_helpers, "datetime", _make_fake_datetime_module(current_time)
            ),
            _patch_retry_sleep() as sleep_mock,
        ):
            transaction_id = await snapshot.begin()

        self.assertEqual(transaction_id, TRANSACTION_ID)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(observed_calls), 2)
        self.assertEqual(observed_calls[0], (30.0, "1.0.1.1.11.1"))
        self.assertEqual(observed_calls[1], (10.0, "1.0.1.1.11.2"))

        # Verify Aborted bubbles out immediately without internal retry.
        aborted_calls: list[str] = []

        async def fake_aborted_begin_rpc(
            request: Any,
            *,
            timeout: Optional[float] = None,
            metadata: Sequence[tuple[str, str]] = (),
        ) -> TransactionPB:
            del request, timeout
            aborted_calls.append(_extract_request_id(list(metadata)))
            raise Aborted("begin aborted")

        transport._wrapped_methods[original_stub] = gapic_v1.method_async.wrap_method(
            fake_aborted_begin_rpc,
            default_retry=existing_wrapped._retry,
            default_timeout=existing_wrapped._timeout,
        )
        second_snapshot, _ = self._make_snapshot(client, next_nth_request=12)
        with (
            _patch_retry_sleep() as sleep_mock,
            self.assertRaisesRegex(Aborted, "begin aborted"),
        ):
            await second_snapshot.begin()

        self.assertEqual(aborted_calls, ["1.0.1.1.12.1"])
        sleep_mock.assert_not_called()

    async def test_begin_retry_exhaustion_raises_retry_error_and_leaves_unbegun(
        self,
    ) -> None:
        transport = SpannerGrpcAsyncIOTransport(channel=_create_mock_async_channel())
        client = SpannerAsyncClient(transport=transport)

        async def failing_begin_rpc(
            request: Any,
            *,
            timeout: Optional[float] = None,
            metadata: Sequence[tuple[str, str]] = (),
        ) -> TransactionPB:
            del request, timeout, metadata
            raise InternalServerError("RST_STREAM")

        original_stub = transport.begin_transaction
        existing_wrapped = transport._wrapped_methods[original_stub]
        transport._wrapped_methods[original_stub] = gapic_v1.method_async.wrap_method(
            failing_begin_rpc,
            default_retry=existing_wrapped._retry,
            default_timeout=existing_wrapped._timeout,
        )

        snapshot, _ = self._make_snapshot(client, next_nth_request=21)
        current_time = [0.0]

        async def advance_clock_on_sleep(delay_seconds: float) -> None:
            del delay_seconds
            current_time[0] = 60.0

        with (
            _patch_retry_sleep(
                monotonic_clock=lambda: current_time[0],
                sleep_side_effect=advance_clock_on_sleep,
            ) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, "Timeout of 30.0s exceeded"
            ) as raised_context,
        ):
            await snapshot.begin()

        self.assertIsNone(snapshot._transaction_id)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(raised_context.exception.cause.request_id, "1.0.1.1.21.2")

    async def test_partition_read_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        api = mock.MagicMock()
        api.partition_read = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("unavailable"),
                ResourceExhausted("exhausted"),
                InternalServerError("RST_STREAM"),
                _make_partition_response(b"PART-READ-1"),
            ]
        )
        snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=5)

        with _patch_retry_sleep() as sleep_mock:
            tokens = await snapshot.partition_read(
                TABLE_NAME, COLUMNS, KeySet(all_=True)
            )

        self.assertEqual(tokens, [b"PART-READ-1"])
        self.assertEqual(api.partition_read.call_count, 4)
        self.assertEqual(sleep_mock.call_count, 3)
        request_ids = [
            _extract_request_id(call_entry.kwargs["metadata"])
            for call_entry in api.partition_read.call_args_list
        ]
        self.assertEqual(
            request_ids,
            ["1.0.1.1.5.1", "1.0.1.1.5.2", "1.0.1.1.5.3", "1.0.1.1.5.4"],
        )
        for call_entry in api.partition_read.call_args_list:
            self.assertIsNone(call_entry.kwargs["retry"])
            self.assertIsNone(call_entry.kwargs["timeout"])

    async def test_partition_read_does_not_retry_non_retryable_errors(
        self,
    ) -> None:
        cases = (
            ("aborted", Aborted("aborted"), "aborted"),
            (
                "non_retryable_internal",
                InternalServerError("permanent bug"),
                "permanent bug",
            ),
            ("invalid_argument", InvalidArgument("bad arg"), "bad arg"),
        )
        for label, exception, message_pattern in cases:
            with self.subTest(case=label):
                api = mock.MagicMock()
                api.partition_read = mock.AsyncMock(side_effect=exception)
                snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=6)

                with (
                    _patch_retry_sleep() as sleep_mock,
                    self.assertRaisesRegex(
                        type(exception), message_pattern
                    ) as raised_context,
                ):
                    await snapshot.partition_read(
                        TABLE_NAME, COLUMNS, KeySet(all_=True)
                    )

                self.assertEqual(api.partition_read.call_count, 1)
                sleep_mock.assert_not_called()
                self.assertEqual(raised_context.exception.request_id, "1.0.1.1.6.1")

    async def test_partition_read_retry_disabled_sentinels(self) -> None:
        for retry_sentinel in (None, False):
            with self.subTest(retry_disabled=retry_sentinel, outcome="success"):
                api = mock.MagicMock()
                api.partition_read = mock.AsyncMock(
                    return_value=_make_partition_response(b"OK")
                )
                snapshot, _ = self._make_snapshot(api, begun=True)
                tokens = await snapshot.partition_read(
                    TABLE_NAME,
                    COLUMNS,
                    KeySet(all_=True),
                    retry=retry_sentinel,
                    timeout=None,
                )
                self.assertEqual(tokens, [b"OK"])
                self.assertEqual(api.partition_read.call_count, 1)
                self.assertIsNone(api.partition_read.call_args.kwargs["retry"])
                self.assertIsNone(api.partition_read.call_args.kwargs["timeout"])

            with self.subTest(retry_disabled=retry_sentinel, outcome="exception"):
                api = mock.MagicMock()
                api.partition_read = mock.AsyncMock(
                    side_effect=ServiceUnavailable("no retry")
                )
                snapshot, _ = self._make_snapshot(api, begun=True)
                with (
                    _patch_retry_sleep() as sleep_mock,
                    self.assertRaisesRegex(ServiceUnavailable, "no retry"),
                ):
                    await snapshot.partition_read(
                        TABLE_NAME,
                        COLUMNS,
                        KeySet(all_=True),
                        retry=retry_sentinel,
                        timeout=False,
                    )
                self.assertEqual(api.partition_read.call_count, 1)
                sleep_mock.assert_not_called()
                self.assertIsNone(api.partition_read.call_args.kwargs["timeout"])

    async def test_partition_read_numeric_timeout_shrinks_across_retries(
        self,
    ) -> None:
        observed_numeric_timeouts: list[Optional[float]] = []
        current_time = [datetime.datetime(2026, 1, 1, 0, 0, 0)]

        async def partition_read_advancing_clock(
            *args: Any, **kwargs: Any
        ) -> PartitionResponse:
            del args
            observed_numeric_timeouts.append(kwargs["timeout"])
            if len(observed_numeric_timeouts) == 1:
                current_time[0] += datetime.timedelta(seconds=3.0)
                raise ServiceUnavailable("transient numeric timeout")
            return _make_partition_response(b"NUMERIC-TIMEOUT")

        api = mock.MagicMock()
        api.partition_read = mock.AsyncMock(side_effect=partition_read_advancing_clock)
        snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=16)
        with (
            mock.patch.object(
                datetime_helpers, "datetime", _make_fake_datetime_module(current_time)
            ),
            _patch_retry_sleep() as sleep_mock,
        ):
            tokens = await snapshot.partition_read(
                TABLE_NAME,
                COLUMNS,
                KeySet(all_=True),
                retry=gapic_v1.method.DEFAULT,
                timeout=5.0,
            )
        self.assertEqual(tokens, [b"NUMERIC-TIMEOUT"])
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(observed_numeric_timeouts, [5.0, 2.0])

    async def test_partition_read_custom_retry_and_exponential_timeout(self) -> None:
        observed_errors: list[Exception] = []
        custom_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.0,
            timeout=30.0,
            on_error=observed_errors.append,
        )
        custom_timeout = ExponentialTimeout(
            initial=2.0, maximum=10.0, multiplier=2.0, deadline=30.0
        )
        api = mock.MagicMock()
        api.partition_read = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("transient"),
                _make_partition_response(b"CUSTOM"),
            ]
        )
        snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=9)

        with _patch_retry_sleep() as sleep_mock:
            tokens = await snapshot.partition_read(
                TABLE_NAME,
                COLUMNS,
                KeySet(all_=True),
                retry=custom_retry,
                timeout=custom_timeout,
            )

        self.assertEqual(tokens, [b"CUSTOM"])
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(observed_errors), 1)
        self.assertEqual(
            [
                call_entry.kwargs["timeout"]
                for call_entry in api.partition_read.call_args_list
            ],
            [2.0, 4.0],
        )
        self.assertEqual(
            [
                _extract_request_id(call_entry.kwargs["metadata"])
                for call_entry in api.partition_read.call_args_list
            ],
            ["1.0.1.1.9.1", "1.0.1.1.9.2"],
        )

    async def test_partition_read_retry_exhaustion_raises_retry_error_with_final_request_id(
        self,
    ) -> None:
        api = mock.MagicMock()
        api.partition_read = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("transient 1"),
                InternalServerError("RST_STREAM"),
            ]
        )
        snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=20)
        retry_policy = AsyncRetry(
            predicate=lambda exception: isinstance(
                exception, (ServiceUnavailable, InternalServerError)
            ),
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=5.0,
        )
        current_time = [0.0]

        async def advance_clock_on_sleep(delay_seconds: float) -> None:
            del delay_seconds
            current_time[0] = 10.0

        with (
            _patch_retry_sleep(
                monotonic_clock=lambda: current_time[0],
                sleep_side_effect=advance_clock_on_sleep,
            ) as sleep_mock,
            self.assertRaisesRegex(
                RetryError, "Timeout of 5.0s exceeded"
            ) as raised_context,
        ):
            await snapshot.partition_read(
                TABLE_NAME,
                COLUMNS,
                KeySet(all_=True),
                retry=retry_policy,
            )

        self.assertEqual(api.partition_read.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertIsInstance(raised_context.exception.cause, InternalServerError)
        self.assertIn("RST_STREAM", str(raised_context.exception.cause))
        self.assertEqual(raised_context.exception.cause.request_id, "1.0.1.1.20.2")

    async def test_partition_read_wrapped_transport_shrinks_timeout(
        self,
    ) -> None:
        transport = SpannerGrpcAsyncIOTransport(channel=_create_mock_async_channel())
        client = SpannerAsyncClient(transport=transport)
        resolved_retry = resolve_unary_retry(
            client, "partition_read", gapic_v1.method.DEFAULT
        )
        self.assertEqual(resolved_retry._initial, 0.25)
        self.assertEqual(resolved_retry._maximum, 32.0)
        self.assertEqual(resolved_retry._multiplier, 1.3)
        self.assertEqual(resolved_retry._timeout, 30.0)

        observed_calls: list[tuple[Optional[float], str]] = []
        current_time = [datetime.datetime(2026, 1, 1, 0, 0, 0)]

        async def fake_partition_read_rpc(
            request: Any,
            *,
            timeout: Optional[float] = None,
            metadata: Sequence[tuple[str, str]] = (),
        ) -> PartitionResponse:
            del request
            observed_calls.append((timeout, _extract_request_id(list(metadata))))
            if len(observed_calls) == 1:
                current_time[0] += datetime.timedelta(seconds=20.0)
                raise ServiceUnavailable("transient")
            return _make_partition_response(b"WRAPPED-READ")

        original_stub = transport.partition_read
        existing_wrapped = transport._wrapped_methods[original_stub]
        transport._wrapped_methods[original_stub] = gapic_v1.method_async.wrap_method(
            fake_partition_read_rpc,
            default_retry=existing_wrapped._retry,
            default_timeout=existing_wrapped._timeout,
        )

        snapshot, _ = self._make_snapshot(client, begun=True, next_nth_request=14)
        with (
            mock.patch.object(
                datetime_helpers, "datetime", _make_fake_datetime_module(current_time)
            ),
            _patch_retry_sleep() as sleep_mock,
        ):
            tokens = await snapshot.partition_read(
                TABLE_NAME, COLUMNS, KeySet(all_=True)
            )

        self.assertEqual(tokens, [b"WRAPPED-READ"])
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(observed_calls), 2)
        self.assertEqual(observed_calls[0], (30.0, "1.0.1.1.14.1"))
        self.assertEqual(observed_calls[1], (10.0, "1.0.1.1.14.2"))

    async def test_partition_query_retries_transient_errors_and_increments_attempt(
        self,
    ) -> None:
        api = mock.MagicMock()
        api.partition_query = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("unavailable"),
                ResourceExhausted("exhausted"),
                InternalServerError("RST_STREAM"),
                _make_partition_response(b"PART-QUERY-1"),
            ]
        )
        snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=8)

        with _patch_retry_sleep() as sleep_mock:
            tokens = await snapshot.partition_query(SQL_QUERY)

        self.assertEqual(tokens, [b"PART-QUERY-1"])
        self.assertEqual(api.partition_query.call_count, 4)
        self.assertEqual(sleep_mock.call_count, 3)
        request_ids = [
            _extract_request_id(call_entry.kwargs["metadata"])
            for call_entry in api.partition_query.call_args_list
        ]
        self.assertEqual(
            request_ids,
            ["1.0.1.1.8.1", "1.0.1.1.8.2", "1.0.1.1.8.3", "1.0.1.1.8.4"],
        )
        for call_entry in api.partition_query.call_args_list:
            self.assertIsNone(call_entry.kwargs["retry"])
            self.assertIsNone(call_entry.kwargs["timeout"])

    async def test_partition_query_does_not_retry_non_retryable_errors(
        self,
    ) -> None:
        cases = (
            ("aborted", Aborted("aborted"), "aborted"),
            (
                "non_retryable_internal",
                InternalServerError("permanent bug"),
                "permanent bug",
            ),
            ("invalid_argument", InvalidArgument("bad arg"), "bad arg"),
        )
        for label, exception, message_pattern in cases:
            with self.subTest(case=label):
                api = mock.MagicMock()
                api.partition_query = mock.AsyncMock(side_effect=exception)
                snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=10)

                with (
                    _patch_retry_sleep() as sleep_mock,
                    self.assertRaisesRegex(
                        type(exception), message_pattern
                    ) as raised_context,
                ):
                    await snapshot.partition_query(SQL_QUERY)

                self.assertEqual(api.partition_query.call_count, 1)
                sleep_mock.assert_not_called()
                self.assertEqual(raised_context.exception.request_id, "1.0.1.1.10.1")

    async def test_partition_query_retry_disabled_sentinels(self) -> None:
        for retry_sentinel in (None, False):
            with self.subTest(retry_disabled=retry_sentinel, outcome="success"):
                api = mock.MagicMock()
                api.partition_query = mock.AsyncMock(
                    return_value=_make_partition_response(b"OK")
                )
                snapshot, _ = self._make_snapshot(api, begun=True)
                tokens = await snapshot.partition_query(
                    SQL_QUERY,
                    retry=retry_sentinel,
                    timeout=None,
                )
                self.assertEqual(tokens, [b"OK"])
                self.assertEqual(api.partition_query.call_count, 1)
                self.assertIsNone(api.partition_query.call_args.kwargs["retry"])
                self.assertIsNone(api.partition_query.call_args.kwargs["timeout"])

            with self.subTest(retry_disabled=retry_sentinel, outcome="exception"):
                api = mock.MagicMock()
                api.partition_query = mock.AsyncMock(
                    side_effect=ServiceUnavailable("no retry")
                )
                snapshot, _ = self._make_snapshot(api, begun=True)
                with (
                    _patch_retry_sleep() as sleep_mock,
                    self.assertRaisesRegex(ServiceUnavailable, "no retry"),
                ):
                    await snapshot.partition_query(
                        SQL_QUERY,
                        retry=retry_sentinel,
                        timeout=False,
                    )
                self.assertEqual(api.partition_query.call_count, 1)
                sleep_mock.assert_not_called()
                self.assertIsNone(api.partition_query.call_args.kwargs["timeout"])

    async def test_partition_query_numeric_timeout_shrinks_across_retries(
        self,
    ) -> None:
        observed_numeric_timeouts: list[Optional[float]] = []
        current_time = [datetime.datetime(2026, 1, 1, 0, 0, 0)]

        async def partition_query_advancing_clock(
            *args: Any, **kwargs: Any
        ) -> PartitionResponse:
            del args
            observed_numeric_timeouts.append(kwargs["timeout"])
            if len(observed_numeric_timeouts) == 1:
                current_time[0] += datetime.timedelta(seconds=3.0)
                raise ServiceUnavailable("transient numeric timeout")
            return _make_partition_response(b"NUMERIC-TIMEOUT")

        api = mock.MagicMock()
        api.partition_query = mock.AsyncMock(
            side_effect=partition_query_advancing_clock
        )
        snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=17)
        with (
            mock.patch.object(
                datetime_helpers, "datetime", _make_fake_datetime_module(current_time)
            ),
            _patch_retry_sleep() as sleep_mock,
        ):
            tokens = await snapshot.partition_query(
                SQL_QUERY,
                retry=gapic_v1.method.DEFAULT,
                timeout=5.0,
            )
        self.assertEqual(tokens, [b"NUMERIC-TIMEOUT"])
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(observed_numeric_timeouts, [5.0, 2.0])

    async def test_partition_query_custom_retry_and_exponential_timeout(self) -> None:
        observed_errors: list[Exception] = []
        custom_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.0,
            timeout=30.0,
            on_error=observed_errors.append,
        )
        custom_timeout = ExponentialTimeout(
            initial=2.0, maximum=10.0, multiplier=2.0, deadline=30.0
        )
        api = mock.MagicMock()
        api.partition_query = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("transient"),
                _make_partition_response(b"CUSTOM"),
            ]
        )
        snapshot, _ = self._make_snapshot(api, begun=True, next_nth_request=13)

        with _patch_retry_sleep() as sleep_mock:
            tokens = await snapshot.partition_query(
                SQL_QUERY,
                retry=custom_retry,
                timeout=custom_timeout,
            )

        self.assertEqual(tokens, [b"CUSTOM"])
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(observed_errors), 1)
        self.assertEqual(
            [
                call_entry.kwargs["timeout"]
                for call_entry in api.partition_query.call_args_list
            ],
            [2.0, 4.0],
        )
        self.assertEqual(
            [
                _extract_request_id(call_entry.kwargs["metadata"])
                for call_entry in api.partition_query.call_args_list
            ],
            ["1.0.1.1.13.1", "1.0.1.1.13.2"],
        )

    async def test_partition_query_wrapped_transport_shrinks_timeout(
        self,
    ) -> None:
        transport = SpannerGrpcAsyncIOTransport(channel=_create_mock_async_channel())
        client = SpannerAsyncClient(transport=transport)
        resolved_retry = resolve_unary_retry(
            client, "partition_query", gapic_v1.method.DEFAULT
        )
        self.assertEqual(resolved_retry._initial, 0.25)
        self.assertEqual(resolved_retry._maximum, 32.0)
        self.assertEqual(resolved_retry._multiplier, 1.3)
        self.assertEqual(resolved_retry._timeout, 30.0)

        observed_calls: list[tuple[Optional[float], str]] = []
        current_time = [datetime.datetime(2026, 1, 1, 0, 0, 0)]

        async def fake_partition_query_rpc(
            request: Any,
            *,
            timeout: Optional[float] = None,
            metadata: Sequence[tuple[str, str]] = (),
        ) -> PartitionResponse:
            del request
            observed_calls.append((timeout, _extract_request_id(list(metadata))))
            if len(observed_calls) == 1:
                current_time[0] += datetime.timedelta(seconds=20.0)
                raise ServiceUnavailable("transient")
            return _make_partition_response(b"WRAPPED-QUERY")

        original_stub = transport.partition_query
        existing_wrapped = transport._wrapped_methods[original_stub]
        transport._wrapped_methods[original_stub] = gapic_v1.method_async.wrap_method(
            fake_partition_query_rpc,
            default_retry=existing_wrapped._retry,
            default_timeout=existing_wrapped._timeout,
        )

        snapshot, _ = self._make_snapshot(client, begun=True, next_nth_request=15)
        with (
            mock.patch.object(
                datetime_helpers, "datetime", _make_fake_datetime_module(current_time)
            ),
            _patch_retry_sleep() as sleep_mock,
        ):
            tokens = await snapshot.partition_query(SQL_QUERY)

        self.assertEqual(tokens, [b"WRAPPED-QUERY"])
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(observed_calls), 2)
        self.assertEqual(observed_calls[0], (30.0, "1.0.1.1.15.1"))
        self.assertEqual(observed_calls[1], (10.0, "1.0.1.1.15.2"))


if __name__ == "__main__":
    unittest.main()
