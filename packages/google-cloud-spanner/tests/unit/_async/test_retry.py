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
import datetime
import functools
import unittest
from types import SimpleNamespace
from typing import Any
from unittest import mock

import grpc
from google.api_core import gapic_v1
from google.api_core.exceptions import (
    Aborted,
    DeadlineExceeded,
    InternalServerError,
    InvalidArgument,
    ResourceExhausted,
    RetryError,
    ServiceUnavailable,
)
from google.api_core.retry import AsyncRetry, AsyncStreamingRetry, retry_unary_async
from google.api_core.timeout import (
    ConstantTimeout,
    ExponentialTimeout,
    TimeToDeadlineTimeout,
)
from google.protobuf import any_pb2
from google.protobuf.duration_pb2 import Duration
from google.rpc.error_details_pb2 import ErrorInfo, RetryInfo

from google.cloud.spanner_v1._async import _retry as retry_module
from google.cloud.spanner_v1.services.spanner import SpannerAsyncClient
from google.cloud.spanner_v1.services.spanner.transports.grpc_asyncio import (
    SpannerGrpcAsyncIOTransport,
)


def _create_mock_async_channel() -> mock.Mock:
    """Create a hermetic autospec gRPC asyncio channel with distinct stubs."""
    channel = mock.create_autospec(grpc.aio.Channel, instance=True)
    channel._unary_unary_interceptors = []
    channel.unary_unary.side_effect = lambda *args, **kwargs: mock.MagicMock()
    channel.unary_stream.side_effect = lambda *args, **kwargs: mock.MagicMock()
    return channel


class _RecordingDatabase:
    """Minimal database test double tracking request-ID augmentation calls."""

    def __init__(self, next_nth_request: int = 7) -> None:
        self._nth_request_value = next_nth_request
        self.augmentation_calls: list[tuple] = []
        self.augmented_errors: list[BaseException] = []

    @property
    def _next_nth_request(self) -> int:
        current = self._nth_request_value
        self._nth_request_value += 1
        return current

    def with_error_augmentation(
        self,
        nth_request: int,
        nth_attempt: int,
        prior_metadata: object = None,
        span: object = None,
    ) -> tuple:
        self.augmentation_calls.append((nth_request, nth_attempt, prior_metadata, span))
        base_metadata = list(prior_metadata) if prior_metadata else []
        base_metadata.append(
            ("x-goog-spanner-request-id", f"1.0.{nth_request}.{nth_attempt}")
        )

        class _ErrorAugmenter:
            def __init__(self, recorder: "_RecordingDatabase") -> None:
                self._recorder = recorder

            def __enter__(self) -> "_ErrorAugmenter":
                return self

            def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
                if exc_val is not None:
                    self._recorder.augmented_errors.append(exc_val)
                return False

        return base_metadata, _ErrorAugmenter(self)


class TestRetryHelpers(unittest.IsolatedAsyncioTestCase):
    def test_is_retryable_internal_error_matching_messages(self) -> None:
        retryable_messages = (
            "RST_STREAM",
            "Received unexpected EOS on DATA frame from server",
            "HTTP/2 error code: INTERNAL_ERROR",
            "Connection closed with unknown cause",
            "Authentication backend internal server error. Please retry",
        )
        for message in retryable_messages:
            with self.subTest(message=message):
                exception = InternalServerError(f"prefix: {message} (details)")
                self.assertTrue(retry_module._is_retryable_internal_error(exception))

    def test_is_retryable_internal_error_non_retryable_messages(self) -> None:
        non_retryable = (
            InternalServerError("Unexpected server failure"),
            InternalServerError(""),
            InternalServerError("rst_stream lowercase"),
            ServiceUnavailable("RST_STREAM"),
            ValueError("RST_STREAM"),
        )
        for exception in non_retryable:
            with self.subTest(exception=exception):
                self.assertFalse(retry_module._is_retryable_internal_error(exception))

    def test_is_retryable_internal_error_fallback_to_str(self) -> None:
        class _CustomInternalError(InternalServerError):
            def __str__(self) -> str:
                return "500 RST_STREAM in str representation"

        exception_empty_message = _CustomInternalError("")
        self.assertTrue(
            retry_module._is_retryable_internal_error(exception_empty_message)
        )

        exception_none_message = _CustomInternalError(None)
        self.assertTrue(
            retry_module._is_retryable_internal_error(exception_none_message)
        )

        exception_deleted_message = _CustomInternalError("ignored")
        del exception_deleted_message.message
        self.assertTrue(
            retry_module._is_retryable_internal_error(exception_deleted_message)
        )

        mock_retryable = mock.Mock(spec=InternalServerError)
        mock_retryable.__str__ = mock.Mock(return_value="500 RST_STREAM")
        self.assertTrue(retry_module._is_retryable_internal_error(mock_retryable))

        mock_non_retryable = mock.Mock(spec=InternalServerError)
        mock_non_retryable.__str__ = mock.Mock(return_value="500 permanent error")
        self.assertFalse(retry_module._is_retryable_internal_error(mock_non_retryable))

    def test_is_retryable_unary_error(self) -> None:
        retryable = (
            ServiceUnavailable("unavailable"),
            ResourceExhausted("exhausted"),
            InternalServerError("Received unexpected EOS on DATA frame from server"),
        )
        for exception in retryable:
            with self.subTest(retryable=exception):
                self.assertTrue(retry_module._is_retryable_unary_error(exception))

        non_retryable = (
            InternalServerError("non-retryable internal bug"),
            Aborted("transaction aborted"),
            InvalidArgument("bad argument"),
            DeadlineExceeded("deadline exceeded"),
            RuntimeError("unexpected runtime error"),
        )
        for exception in non_retryable:
            with self.subTest(non_retryable=exception):
                self.assertFalse(retry_module._is_retryable_unary_error(exception))

    def test_resolve_unary_retry_none(self) -> None:
        api = mock.MagicMock()
        self.assertIsNone(retry_module.resolve_unary_retry(api, "commit", retry=None))

    def test_resolve_unary_retry_explicit_policy_preserved(self) -> None:
        api = mock.MagicMock()
        custom_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=1.0,
            maximum=5.0,
            multiplier=2.0,
            timeout=12.0,
        )
        resolved = retry_module.resolve_unary_retry(api, "commit", retry=custom_retry)
        self.assertIs(resolved, custom_retry)

    def test_resolve_unary_retry_from_real_client_transport(self) -> None:
        transport = SpannerGrpcAsyncIOTransport(channel=_create_mock_async_channel())
        client = SpannerAsyncClient(transport=transport)

        commit_retry = retry_module.resolve_unary_retry(
            client, "commit", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(commit_retry, AsyncRetry)
        self.assertEqual(commit_retry.timeout, 3600.0)
        self.assertTrue(commit_retry._predicate(ServiceUnavailable("unavailable")))
        self.assertTrue(commit_retry._predicate(ResourceExhausted("exhausted")))
        self.assertTrue(commit_retry._predicate(InternalServerError("RST_STREAM")))
        self.assertFalse(commit_retry._predicate(Aborted("aborted")))
        self.assertFalse(commit_retry._predicate(DeadlineExceeded("deadline")))

        batch_create_retry = retry_module.resolve_unary_retry(
            client, "batch_create_sessions", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(batch_create_retry, AsyncRetry)
        self.assertEqual(batch_create_retry.timeout, 60.0)
        self.assertTrue(
            batch_create_retry._predicate(InternalServerError("RST_STREAM"))
        )

        rollback_retry = retry_module.resolve_unary_retry(
            client, "rollback", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(rollback_retry, AsyncRetry)
        self.assertEqual(rollback_retry.timeout, 30.0)
        self.assertTrue(rollback_retry._predicate(ServiceUnavailable("unavailable")))

        streaming_retry = retry_module.resolve_unary_retry(
            client, "streaming_read", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsNone(streaming_retry)

    def test_resolve_unary_retry_preserves_existing_predicate(self) -> None:
        custom_gapic_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, DeadlineExceeded),
            initial=1.0,
            maximum=10.0,
            multiplier=2.0,
            timeout=120.0,
        )
        method_key = object()
        api = SimpleNamespace(
            transport=SimpleNamespace(
                _wrapped_methods={
                    method_key: SimpleNamespace(_retry=custom_gapic_retry)
                },
                custom_rpc=method_key,
            )
        )

        resolved_retry = retry_module.resolve_unary_retry(
            api, "custom_rpc", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(resolved_retry, AsyncRetry)
        self.assertEqual(resolved_retry.timeout, 120.0)
        self.assertEqual(resolved_retry._initial, 1.0)
        self.assertTrue(resolved_retry._predicate(DeadlineExceeded("timed out")))
        self.assertTrue(resolved_retry._predicate(ServiceUnavailable("unavailable")))
        self.assertTrue(resolved_retry._predicate(ResourceExhausted("exhausted")))
        self.assertTrue(resolved_retry._predicate(InternalServerError("RST_STREAM")))
        self.assertFalse(resolved_retry._predicate(InvalidArgument("bad request")))

        self.assertIs(
            retry_module._extend_retry_predicate(None),
            retry_module._is_retryable_unary_error,
        )
        self.assertIs(
            retry_module._extend_retry_predicate(
                retry_module._is_retryable_unary_error
            ),
            retry_module._is_retryable_unary_error,
        )

    def test_resolve_unary_retry_fallback_for_mock_api(self) -> None:
        none_api_retry = retry_module.resolve_unary_retry(
            None, "rollback", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(none_api_retry, AsyncRetry)
        self.assertIs(none_api_retry._predicate, retry_module._is_retryable_unary_error)

        api = mock.MagicMock()
        default_retry = retry_module.resolve_unary_retry(
            api, "rollback", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(default_retry, AsyncRetry)
        self.assertIs(default_retry._predicate, retry_module._is_retryable_unary_error)

        missing_method_api = SimpleNamespace(
            transport=SimpleNamespace(_wrapped_methods={})
        )
        missing_method_retry = retry_module.resolve_unary_retry(
            missing_method_api, "commit", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(missing_method_retry, AsyncRetry)
        self.assertIs(
            missing_method_retry._predicate, retry_module._is_retryable_unary_error
        )

        method_key = object()
        missing_retry_attr_api = SimpleNamespace(
            transport=SimpleNamespace(
                _wrapped_methods={method_key: SimpleNamespace()},
                commit=method_key,
            )
        )
        missing_retry_attr_result = retry_module.resolve_unary_retry(
            missing_retry_attr_api, "commit", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(missing_retry_attr_result, AsyncRetry)
        self.assertIs(
            missing_retry_attr_result._predicate, retry_module._is_retryable_unary_error
        )

        non_retry_attr_api = SimpleNamespace(
            transport=SimpleNamespace(
                _wrapped_methods={method_key: SimpleNamespace(_retry="not-a-retry")},
                commit=method_key,
            )
        )
        non_retry_attr_result = retry_module.resolve_unary_retry(
            non_retry_attr_api, "commit", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(non_retry_attr_result, AsyncRetry)
        self.assertIs(
            non_retry_attr_result._predicate, retry_module._is_retryable_unary_error
        )

        unhashable_transport = SimpleNamespace(
            _wrapped_methods={},
            commit=["unhashable"],
        )
        unhashable_api = SimpleNamespace(transport=unhashable_transport)
        fallback_from_unhashable = retry_module.resolve_unary_retry(
            unhashable_api, "commit", retry=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(fallback_from_unhashable, AsyncRetry)
        self.assertIs(
            fallback_from_unhashable._predicate, retry_module._is_retryable_unary_error
        )

    async def test_execute_unary_with_retry_disabled(self) -> None:
        database = _RecordingDatabase(next_nth_request=11)
        metadata = [("google-cloud-resource-prefix", "projects/p/instances/i")]
        metadata_snapshot = list(metadata)
        span = mock.MagicMock()
        retry_events: list[tuple[int, Exception]] = []
        rpc_call = mock.AsyncMock(return_value="ok")

        result = await retry_module.execute_unary_with_retry(
            database=database,
            rpc_call=rpc_call,
            metadata=metadata,
            span=span,
            retry_policy=None,
            on_retry=lambda attempt, exception: retry_events.append(
                (attempt, exception)
            ),
        )

        self.assertEqual(result, "ok")
        self.assertEqual(rpc_call.call_count, 1)
        self.assertEqual(metadata, metadata_snapshot)
        self.assertEqual(
            database.augmentation_calls,
            [(11, 1, metadata, span)],
        )
        self.assertEqual(database.augmented_errors, [])
        self.assertEqual(retry_events, [])

        class _MinimalDatabase:
            def __init__(self) -> None:
                self.calls: list[tuple[int, int]] = []

            def with_error_augmentation(
                self,
                nth_request: int,
                nth_attempt: int,
                prior_metadata: object = None,
                span: object = None,
            ) -> tuple:
                self.calls.append((nth_request, nth_attempt))

                class _NoOpContext:
                    def __enter__(self) -> "_NoOpContext":
                        return self

                    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
                        return False

                return [], _NoOpContext()

        minimal_database = _MinimalDatabase()
        minimal_rpc = mock.AsyncMock(return_value="minimal-ok")
        self.assertEqual(
            await retry_module.execute_unary_with_retry(
                database=minimal_database,
                rpc_call=minimal_rpc,
                retry_policy=None,
            ),
            "minimal-ok",
        )
        self.assertEqual(minimal_database.calls, [(0, 1)])

        failing_rpc = mock.AsyncMock(
            side_effect=ServiceUnavailable("backend temporarily unavailable")
        )
        with self.assertRaisesRegex(
            ServiceUnavailable, "backend temporarily unavailable"
        ):
            await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=failing_rpc,
                metadata=metadata,
                span=span,
                retry_policy=None,
                on_retry=lambda attempt, exception: retry_events.append(
                    (attempt, exception)
                ),
            )

        self.assertEqual(failing_rpc.call_count, 1)
        self.assertEqual(retry_events, [])
        self.assertEqual(len(database.augmented_errors), 1)
        self.assertEqual(
            database.augmentation_calls[-1],
            (12, 1, metadata, span),
        )

    async def test_execute_unary_with_retry_succeeds_first_attempt(self) -> None:
        database = _RecordingDatabase(next_nth_request=3)
        metadata = [("x-custom", "value")]
        span = mock.MagicMock()
        retry_events: list[tuple[int, Exception]] = []
        rpc_call = mock.AsyncMock(return_value="first-try")
        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=30.0,
        )

        with mock.patch(
            "google.api_core.retry.retry_unary_async.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            result = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                metadata=metadata,
                span=span,
                retry_policy=retry_policy,
                on_retry=lambda attempt, exception: retry_events.append(
                    (attempt, exception)
                ),
            )

        self.assertEqual(result, "first-try")
        self.assertEqual(rpc_call.call_count, 1)
        sleep_mock.assert_not_called()
        self.assertEqual(retry_events, [])
        self.assertEqual(database.augmentation_calls, [(3, 1, metadata, span)])

    async def test_execute_unary_with_retry_transient_then_success(self) -> None:
        database = _RecordingDatabase(next_nth_request=5)
        metadata = [("x-custom", "value")]
        metadata_snapshot = list(metadata)
        span = mock.MagicMock()
        retry_events: list[tuple[int, Exception]] = []
        observed_metadata: list[list[tuple[str, str]]] = []
        transient_errors = [
            ServiceUnavailable("unavailable"),
            ResourceExhausted("rate limited"),
            InternalServerError("RST_STREAM"),
        ]

        async def rpc_call(
            call_metadata: list[tuple[str, str]],
            _timeout: float | None = None,
        ) -> str:
            observed_metadata.append(call_metadata)
            if len(observed_metadata) <= len(transient_errors):
                raise transient_errors[len(observed_metadata) - 1]
            return "recovered"

        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=30.0,
        )

        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
            mock.patch(
                "google.api_core.retry.retry_base.time.monotonic",
                side_effect=[0.0, 1.0, 2.0, 3.0],
            ),
        ):
            result = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                metadata=metadata,
                span=span,
                retry_policy=retry_policy,
                on_retry=lambda attempt, exception: retry_events.append(
                    (attempt, exception)
                ),
            )

        self.assertEqual(result, "recovered")
        self.assertEqual(metadata, metadata_snapshot)
        self.assertEqual(len(observed_metadata), 4)
        self.assertEqual(sleep_mock.call_count, 3)
        self.assertEqual(
            database.augmentation_calls,
            [
                (5, 1, metadata, span),
                (5, 2, metadata, span),
                (5, 3, metadata, span),
                (5, 4, metadata, span),
            ],
        )
        self.assertEqual(
            [item[-1] for item in observed_metadata],
            [
                ("x-goog-spanner-request-id", "1.0.5.1"),
                ("x-goog-spanner-request-id", "1.0.5.2"),
                ("x-goog-spanner-request-id", "1.0.5.3"),
                ("x-goog-spanner-request-id", "1.0.5.4"),
            ],
        )
        self.assertEqual(
            retry_events,
            [
                (1, transient_errors[0]),
                (2, transient_errors[1]),
                (3, transient_errors[2]),
            ],
        )
        self.assertEqual(database.augmented_errors, transient_errors)

    async def test_execute_unary_with_retry_retryable_then_non_retryable(self) -> None:
        database = _RecordingDatabase(next_nth_request=18)
        retry_events: list[tuple[int, Exception]] = []
        first_error = ServiceUnavailable("temporary outage")
        second_error = InvalidArgument("bad request on retry")
        rpc_call = mock.AsyncMock(side_effect=[first_error, second_error])
        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=30.0,
        )

        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
            mock.patch(
                "google.api_core.retry.retry_base.time.monotonic",
                side_effect=[0.0, 1.0],
            ),
            self.assertRaisesRegex(InvalidArgument, "bad request on retry"),
        ):
            await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=retry_policy,
                on_retry=lambda attempt, exception: retry_events.append(
                    (attempt, exception)
                ),
            )

        self.assertEqual(rpc_call.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(retry_events, [(1, first_error)])
        self.assertEqual(database.augmented_errors, [first_error, second_error])

    async def test_execute_unary_with_retry_non_retryable_internal_error_no_retry(
        self,
    ) -> None:
        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=30.0,
        )
        non_retryable_errors = (
            InternalServerError("Non-retryable internal bug"),
            Aborted("Transaction aborted"),
            InvalidArgument("Invalid SQL"),
        )
        for error in non_retryable_errors:
            with self.subTest(error=error):
                database = _RecordingDatabase(next_nth_request=9)
                retry_events: list[tuple[int, Exception]] = []
                rpc_call = mock.AsyncMock(side_effect=error)
                with (
                    mock.patch(
                        "google.api_core.retry.retry_unary_async.asyncio.sleep",
                        new_callable=mock.AsyncMock,
                    ) as sleep_mock,
                    self.assertRaisesRegex(type(error), str(error.message)),
                ):
                    await retry_module.execute_unary_with_retry(
                        database=database,
                        rpc_call=rpc_call,
                        retry_policy=retry_policy,
                        on_retry=lambda attempt, exception: retry_events.append(
                            (attempt, exception)
                        ),
                    )
                self.assertEqual(rpc_call.call_count, 1)
                sleep_mock.assert_not_called()
                self.assertEqual(retry_events, [])
                self.assertEqual(database.augmented_errors, [error])

    async def test_execute_unary_with_retry_timeout_exceeded(self) -> None:
        database = _RecordingDatabase(next_nth_request=14)
        first_error = ServiceUnavailable("still unavailable 1")
        second_error = ServiceUnavailable("still unavailable 2")
        rpc_call = mock.AsyncMock(side_effect=[first_error, second_error])
        retry_events: list[tuple[int, Exception]] = []
        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=5.0,
        )

        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
            mock.patch(
                "google.api_core.retry.retry_base.time.monotonic",
                side_effect=[0.0, 1.0, 10.0],
            ),
            self.assertRaisesRegex(
                RetryError,
                r"Timeout of 5\.0s exceeded, last exception: .*still unavailable 2",
            ) as context,
        ):
            await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=retry_policy,
                on_retry=lambda attempt, exception: retry_events.append(
                    (attempt, exception)
                ),
            )

        self.assertIs(context.exception.__cause__, second_error)
        self.assertEqual(rpc_call.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(retry_events, [(1, first_error), (2, second_error)])
        self.assertEqual(database.augmented_errors, [first_error, second_error])
        self.assertEqual(
            database.augmentation_calls,
            [(14, 1, None, None), (14, 2, None, None)],
        )

    async def test_execute_unary_with_retry_preserves_existing_on_error(self) -> None:
        database = _RecordingDatabase(next_nth_request=21)
        callback_order: list[str] = []
        rpc_call = mock.AsyncMock(
            side_effect=[ServiceUnavailable("retry once"), "done"]
        )

        def existing_on_error(exception: Exception) -> None:
            callback_order.append(f"user:{exception.message}")

        def on_retry(attempt: int, exception: Exception) -> None:
            callback_order.append(f"retry:{attempt}:{exception.message}")

        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=30.0,
            on_error=existing_on_error,
        )

        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
            mock.patch(
                "google.api_core.retry.retry_base.time.monotonic",
                side_effect=[0.0, 1.0],
            ),
        ):
            result = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=retry_policy,
                on_retry=on_retry,
            )

        self.assertEqual(result, "done")
        self.assertEqual(rpc_call.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(
            callback_order,
            ["retry:1:retry once", "user:retry once"],
        )

        callback_order.clear()
        rpc_call_no_on_retry = mock.AsyncMock(
            side_effect=[ServiceUnavailable("retry without hook"), "ok"]
        )
        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
            mock.patch(
                "google.api_core.retry.retry_base.time.monotonic",
                side_effect=[0.0, 1.0],
            ),
        ):
            result_no_hook = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call_no_on_retry,
                retry_policy=retry_policy,
            )

        self.assertEqual(result_no_hook, "ok")
        self.assertEqual(rpc_call_no_on_retry.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(callback_order, ["user:retry without hook"])

    async def test_execute_unary_with_retry_on_retry_exception_propagates(self) -> None:
        database = _RecordingDatabase(next_nth_request=25)
        rpc_call = mock.AsyncMock(side_effect=ServiceUnavailable("unavailable"))
        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=30.0,
        )

        def failing_on_retry(attempt: int, exception: Exception) -> None:
            raise RuntimeError("on_retry hook failed")

        with (
            mock.patch(
                "google.api_core.retry.retry_unary_async.asyncio.sleep",
                new_callable=mock.AsyncMock,
            ) as sleep_mock,
            self.assertRaisesRegex(RuntimeError, "on_retry hook failed"),
        ):
            await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=retry_policy,
                on_retry=failing_on_retry,
            )

        self.assertEqual(rpc_call.call_count, 1)
        sleep_mock.assert_not_called()

    async def test_execute_unary_with_retry_without_timeout(self) -> None:
        database = _RecordingDatabase(next_nth_request=30)
        rpc_call = mock.AsyncMock(
            side_effect=[ServiceUnavailable("retry unbounded"), "ok"]
        )
        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.25,
            maximum=1.0,
            multiplier=1.3,
            timeout=None,
        )

        with mock.patch(
            "google.api_core.retry.retry_unary_async.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            result = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=retry_policy,
            )

        self.assertEqual(result, "ok")
        self.assertEqual(rpc_call.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)

    async def test_execute_unary_rpc_forwards_overrides_and_disables_inner_retry(
        self,
    ) -> None:
        database = _RecordingDatabase(next_nth_request=31)
        api = mock.MagicMock()
        api.commit = mock.AsyncMock(return_value="committed")
        request = object()
        span = object()

        result = await retry_module.execute_unary_rpc(
            database,
            api,
            "commit",
            request,
            metadata=[("custom-header", "value")],
            span=span,
            retry=AsyncRetry(),
            timeout=12.5,
        )

        self.assertEqual(result, "committed")
        self.assertEqual(
            database.augmentation_calls,
            [(31, 1, [("custom-header", "value")], span)],
        )
        api.commit.assert_called_once_with(
            request=request,
            metadata=[
                ("custom-header", "value"),
                ("x-goog-spanner-request-id", "1.0.31.1"),
            ],
            retry=None,
            timeout=mock.ANY,
        )
        passed_timeout = api.commit.call_args.kwargs["timeout"]
        self.assertIsNotNone(passed_timeout)
        self.assertGreater(passed_timeout, 0.0)
        self.assertLessEqual(passed_timeout, 12.5)

    async def test_execute_unary_rpc_respects_retry_disabled_on_transient_error(
        self,
    ) -> None:
        database = _RecordingDatabase(next_nth_request=32)
        api = mock.MagicMock()
        error = ServiceUnavailable("unavailable")
        api.commit = mock.AsyncMock(side_effect=error)

        with self.assertRaises(ServiceUnavailable) as raised_context:
            await retry_module.execute_unary_rpc(
                database,
                api,
                "commit",
                object(),
                retry=None,
                timeout=None,
            )

        self.assertIs(raised_context.exception, error)
        self.assertEqual(api.commit.call_count, 1)
        self.assertIsNone(api.commit.call_args.kwargs["retry"])
        self.assertIsNone(api.commit.call_args.kwargs["timeout"])

    def test_resolve_unary_retry_false_and_transport_default_false(self) -> None:
        api = mock.MagicMock()
        self.assertIsNone(
            retry_module.resolve_unary_retry(api, "rollback", retry=False)
        )

        async def raw_rpc(request: object, **kwargs: Any) -> str:
            del request, kwargs
            return "ok"

        wrapped = gapic_v1.method_async.wrap_method(raw_rpc, default_retry=False)
        wrapped_api = SimpleNamespace(
            transport=SimpleNamespace(
                _wrapped_methods={raw_rpc: wrapped},
                execute_streaming_sql=raw_rpc,
            )
        )
        self.assertIsNone(
            retry_module.resolve_unary_retry(
                wrapped_api,
                "execute_streaming_sql",
                retry=gapic_v1.method.DEFAULT,
            )
        )

    async def test_execute_unary_with_retry_false_policy(self) -> None:
        database = _RecordingDatabase(next_nth_request=31)
        rpc_call = mock.AsyncMock(return_value="ok")

        result = await retry_module.execute_unary_with_retry(
            database=database,
            rpc_call=rpc_call,
            retry_policy=False,  # type: ignore[arg-type]
        )

        self.assertEqual(result, "ok")
        self.assertEqual(rpc_call.call_count, 1)
        self.assertEqual(database.augmentation_calls, [(31, 1, None, None)])

    async def test_execute_unary_with_retry_custom_subclass_preserves_fields(
        self,
    ) -> None:
        class _LabeledRetry(AsyncRetry):
            def __init__(self, label: str, **kwargs: Any) -> None:
                super().__init__(**kwargs)
                self.label = label

        database = _RecordingDatabase(next_nth_request=32)
        existing_events: list[Exception] = []
        on_retry_events: list[tuple[int, Exception]] = []
        rpc_call = mock.AsyncMock(side_effect=[ServiceUnavailable("transient"), "ok"])
        retry_policy = _LabeledRetry(
            "spanner-commit",
            predicate=retry_module._is_retryable_unary_error,
            initial=0.0,
            timeout=30.0,
            on_error=existing_events.append,
        )

        with mock.patch(
            "google.api_core.retry.retry_unary_async.asyncio.sleep",
            new_callable=mock.AsyncMock,
        ) as sleep_mock:
            result = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=retry_policy,
                on_retry=lambda attempt, exception: on_retry_events.append(
                    (attempt, exception)
                ),
            )

        self.assertEqual(result, "ok")
        self.assertEqual(rpc_call.call_count, 2)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(len(on_retry_events), 1)
        self.assertEqual(len(existing_events), 1)
        self.assertEqual(retry_policy.label, "spanner-commit")

    async def test_execute_unary_with_retry_rejects_async_on_retry(self) -> None:
        database = _RecordingDatabase(next_nth_request=33)
        rpc_call = mock.AsyncMock(return_value="ok")
        retry_policy = AsyncRetry(
            predicate=retry_module._is_retryable_unary_error,
            initial=0.0,
            timeout=30.0,
        )

        async def async_hook(attempt: int, exception: Exception) -> None:
            del attempt, exception

        with self.assertRaisesRegex(
            TypeError,
            "on_retry must be a synchronous function, not an async def coroutine",
        ):
            await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=retry_policy,
                on_retry=async_hook,
            )

        rpc_call.assert_not_called()

    def test_resolve_unary_timeout_variants(self) -> None:
        transport = SpannerGrpcAsyncIOTransport(channel=_create_mock_async_channel())
        client = SpannerAsyncClient(transport=transport)

        commit_timeout = retry_module.resolve_unary_timeout(
            client, "commit", timeout=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(commit_timeout, TimeToDeadlineTimeout)
        self.assertEqual(commit_timeout._timeout, 3600.0)

        rollback_timeout = retry_module.resolve_unary_timeout(
            client, "rollback", timeout=gapic_v1.method.DEFAULT
        )
        self.assertIsInstance(rollback_timeout, TimeToDeadlineTimeout)
        self.assertEqual(rollback_timeout._timeout, 30.0)

        cache_timeout = retry_module.resolve_unary_timeout(
            client, "fetch_cache_update", timeout=gapic_v1.method.DEFAULT
        )
        self.assertIsNone(cache_timeout)

        self.assertIsNone(
            retry_module.resolve_unary_timeout(client, "commit", timeout=None)
        )
        self.assertIsNone(
            retry_module.resolve_unary_timeout(client, "commit", timeout=False)
        )

        explicit_numeric = retry_module.resolve_unary_timeout(
            client, "commit", timeout=12.5
        )
        self.assertIsInstance(explicit_numeric, TimeToDeadlineTimeout)
        self.assertEqual(explicit_numeric._timeout, 12.5)

        explicit_policy = ExponentialTimeout(initial=1.0, maximum=4.0, multiplier=2.0)
        self.assertIs(
            retry_module.resolve_unary_timeout(
                client, "commit", timeout=explicit_policy
            ),
            explicit_policy,
        )

        self.assertIsNone(
            retry_module.resolve_unary_timeout(
                mock.MagicMock(), "commit", timeout=gapic_v1.method.DEFAULT
            )
        )

    async def test_execute_unary_with_retry_shrinks_per_attempt_timeout(
        self,
    ) -> None:
        database = _RecordingDatabase(next_nth_request=34)
        observed_timeouts: list[float | None] = []
        current_time = [
            datetime.datetime(2026, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc)
        ]

        async def rpc_call(
            call_metadata: list[tuple[str, str]],
            call_timeout: float | None = None,
        ) -> str:
            del call_metadata
            observed_timeouts.append(call_timeout)
            if len(observed_timeouts) == 1:
                current_time[0] += datetime.timedelta(seconds=20.0)
                raise ServiceUnavailable("transient")
            return "ok"

        timeout_policy = TimeToDeadlineTimeout(
            timeout=30.0,
            clock=lambda: current_time[0],
        )
        sleep_mock = mock.AsyncMock()
        with mock.patch.object(
            retry_unary_async,
            "asyncio",
            mock.Mock(wraps=asyncio, sleep=sleep_mock),
        ):
            result = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=AsyncRetry(
                    predicate=retry_module._is_retryable_unary_error,
                    initial=0.0,
                    timeout=None,
                ),
                timeout_policy=timeout_policy,
            )

        self.assertEqual(result, "ok")
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(observed_timeouts, [30.0, 10.0])

    async def test_execute_unary_with_retry_stateful_timeout_advances_across_retries(
        self,
    ) -> None:
        database = _RecordingDatabase(next_nth_request=35)
        observed_timeouts: list[float | None] = []
        wrap_calls = 0

        def stateful_timeout_policy(target: Any) -> Any:
            nonlocal wrap_calls
            wrap_calls += 1
            remaining_timeouts = iter((5.0, 10.0))

            async def wrapped(*args: Any, **kwargs: Any) -> Any:
                return await target(*args, timeout=next(remaining_timeouts), **kwargs)

            return wrapped

        async def rpc_call(
            call_metadata: list[tuple[str, str]],
            call_timeout: float | None = None,
        ) -> str:
            del call_metadata
            observed_timeouts.append(call_timeout)
            if len(observed_timeouts) == 1:
                raise ServiceUnavailable("transient")
            return "ok"

        sleep_mock = mock.AsyncMock()
        with mock.patch.object(
            retry_unary_async,
            "asyncio",
            mock.Mock(wraps=asyncio, sleep=sleep_mock),
        ):
            result = await retry_module.execute_unary_with_retry(
                database=database,
                rpc_call=rpc_call,
                retry_policy=AsyncRetry(
                    predicate=retry_module._is_retryable_unary_error,
                    initial=0.0,
                    timeout=None,
                ),
                timeout_policy=stateful_timeout_policy,
            )

        self.assertEqual(result, "ok")
        self.assertEqual(wrap_calls, 1)
        self.assertEqual(sleep_mock.call_count, 1)
        self.assertEqual(observed_timeouts, [5.0, 10.0])

    async def test_sleep_delegates_to_cross_sync(self) -> None:
        with mock.patch.object(
            retry_module.CrossSync,
            "sleep",
            new_callable=mock.AsyncMock,
        ) as cross_sync_sleep:
            await retry_module._sleep(0.25)

        cross_sync_sleep.assert_awaited_once_with(0.25)

    async def test_streaming_retry_controller_timeout_modes(self) -> None:
        observed_calls: list[dict[str, Any]] = []

        async def method(**kwargs: Any) -> str:
            observed_calls.append(kwargs)
            return "stream"

        now = [100.0]
        with mock.patch.object(
            retry_module, "time", SimpleNamespace(monotonic=lambda: now[0])
        ):
            numeric_controller = retry_module.StreamingRetryController(
                method, timeout=10.0
            )
            self.assertEqual(numeric_controller.next_attempt_timeout(1), 10.0)
            now[0] = 104.0
            self.assertEqual(numeric_controller.next_attempt_timeout(2), 6.0)
            result = await numeric_controller.open_stream(
                request="req", metadata=[("k", "v")], call_timeout=6.0
            )
            self.assertEqual(result, "stream")

            false_controller = retry_module.StreamingRetryController(
                method, timeout=False
            )
            self.assertIsNone(false_controller.next_attempt_timeout(1))
            await false_controller.open_stream(
                request="req", metadata=None, call_timeout=None
            )

            unset_controller = retry_module.StreamingRetryController(method)
            self.assertIsNone(unset_controller.next_attempt_timeout(1))
            await unset_controller.open_stream(
                request="req", metadata=None, call_timeout=None
            )

        self.assertEqual(
            observed_calls,
            [
                {"request": "req", "metadata": [("k", "v")], "timeout": 6.0},
                {"request": "req", "metadata": None, "timeout": None},
                {"request": "req", "metadata": None},
            ],
        )

    async def test_streaming_retry_controller_retry_deadline_preserves_timeout_mode(
        self,
    ) -> None:
        observed_calls: list[dict[str, Any]] = []

        async def method(**kwargs: Any) -> str:
            observed_calls.append(kwargs)
            return "stream"

        now = [100.0]
        with mock.patch.object(
            retry_module, "time", SimpleNamespace(monotonic=lambda: now[0])
        ):
            none_timeout_controller = retry_module.StreamingRetryController(
                method,
                retry=AsyncRetry(initial=0.1, maximum=1.0, timeout=10.0),
                timeout=None,
            )
            none_timeout_controller.next_retry_delay(
                ServiceUnavailable("transient"), safe_to_retry=True
            )
            now[0] = 104.0
            call_timeout = none_timeout_controller.next_attempt_timeout(2)
            self.assertIsNone(call_timeout)
            await none_timeout_controller.open_stream(
                request="req-none", metadata=None, call_timeout=call_timeout
            )
            now[0] = 110.0
            with self.assertRaisesRegex(RetryError, r"Timeout of 10\.0s exceeded"):
                none_timeout_controller.next_attempt_timeout(3)

            now[0] = 200.0
            constant_timeout_controller = retry_module.StreamingRetryController(
                method,
                retry=AsyncRetry(initial=0.1, maximum=1.0, timeout=10.0),
                timeout=ConstantTimeout(timeout=5.0),
            )
            constant_timeout_controller.next_retry_delay(
                ServiceUnavailable("transient"), safe_to_retry=True
            )
            now[0] = 204.0
            call_timeout = constant_timeout_controller.next_attempt_timeout(2)
            self.assertIsNone(call_timeout)
            await constant_timeout_controller.open_stream(
                request="req-const", metadata=None, call_timeout=call_timeout
            )
            now[0] = 210.0
            with self.assertRaisesRegex(RetryError, r"Timeout of 10\.0s exceeded"):
                constant_timeout_controller.next_attempt_timeout(3)

        self.assertEqual(
            observed_calls,
            [
                {"request": "req-none", "metadata": None, "timeout": None},
                {"request": "req-const", "metadata": None, "timeout": 5.0},
            ],
        )

    def test_extract_server_retry_delay_variants(self) -> None:
        valid_retry_info = RetryInfo(retry_delay=Duration(seconds=2, nanos=500_000_000))
        self.assertEqual(
            retry_module._extract_server_retry_delay(
                ServiceUnavailable(
                    "unavailable",
                    details=[ErrorInfo(reason="OTHER"), valid_retry_info],
                )
            ),
            2.5,
        )
        self.assertEqual(
            retry_module._extract_server_retry_delay(
                ServiceUnavailable(
                    "sub-millisecond",
                    details=[RetryInfo(retry_delay=Duration(seconds=0, nanos=1))],
                )
            ),
            1e-9,
        )
        any_detail = any_pb2.Any()
        any_detail.Pack(valid_retry_info)
        self.assertEqual(
            retry_module._extract_server_retry_delay(
                ResourceExhausted("packed", details=[any_detail])
            ),
            2.5,
        )
        for bad_info in (
            RetryInfo(),
            RetryInfo(retry_delay=Duration(seconds=0, nanos=0)),
            RetryInfo(retry_delay=Duration(seconds=-1, nanos=0)),
            RetryInfo(retry_delay=Duration(seconds=0, nanos=-1)),
            RetryInfo(retry_delay=Duration(seconds=0, nanos=1_500_000_000)),
        ):
            self.assertIsNone(
                retry_module._extract_server_retry_delay(
                    ServiceUnavailable("bad", details=[bad_info])
                )
            )

        encoded_metadata_info = RetryInfo(
            retry_delay=Duration(seconds=7, nanos=0)
        ).SerializeToString()
        rpc_cause = SimpleNamespace(
            trailing_metadata=lambda: [
                ("other-key", b"ignored"),
                ("google.rpc.retryinfo-bin", "not-bytes"),
                ("google.rpc.retryinfo-bin", b"\xff\xff"),
                ("google.rpc.retryinfo-bin", encoded_metadata_info),
            ]
        )
        self.assertEqual(
            retry_module._extract_server_retry_delay(
                ServiceUnavailable(
                    "structured-wins",
                    details=[valid_retry_info],
                    errors=[rpc_cause],
                )
            ),
            2.5,
        )
        self.assertEqual(
            retry_module._extract_server_retry_delay(
                ServiceUnavailable(
                    "fallback-to-metadata",
                    details=[RetryInfo(retry_delay=Duration(seconds=0, nanos=0))],
                    errors=[rpc_cause],
                )
            ),
            7.0,
        )
        self.assertEqual(retry_module._extract_server_retry_delay(rpc_cause), 7.0)
        for empty_exception in (
            SimpleNamespace(details="not-a-sequence", trailing_metadata="not-fn"),
            SimpleNamespace(trailing_metadata=lambda: ()),
            SimpleNamespace(
                trailing_metadata=lambda: [
                    (
                        "google.rpc.retryinfo-bin",
                        RetryInfo(
                            retry_delay=Duration(seconds=-5, nanos=0)
                        ).SerializeToString(),
                    )
                ]
            ),
        ):
            self.assertIsNone(retry_module._extract_server_retry_delay(empty_exception))

    def test_is_retryable_streaming_error(self) -> None:
        self.assertTrue(
            retry_module._is_retryable_streaming_error(ServiceUnavailable("down"))
        )
        self.assertTrue(
            retry_module._is_retryable_streaming_error(
                InternalServerError("stream terminated by RST_STREAM")
            )
        )
        self.assertTrue(
            retry_module._is_retryable_streaming_error(
                ResourceExhausted(
                    "overloaded",
                    details=[RetryInfo(retry_delay=Duration(seconds=1, nanos=0))],
                )
            )
        )
        self.assertFalse(
            retry_module._is_retryable_streaming_error(
                ResourceExhausted("row exceeds 100 MiB")
            )
        )
        self.assertFalse(
            retry_module._is_retryable_streaming_error(
                ResourceExhausted(
                    "zero delay",
                    details=[RetryInfo(retry_delay=Duration(seconds=0, nanos=0))],
                )
            )
        )
        self.assertFalse(retry_module._is_retryable_streaming_error(Aborted("aborted")))

    def test_streaming_retry_and_timeout_input_validation(self) -> None:
        with self.assertRaisesRegex(TypeError, "timeout must be"):
            retry_module.resolve_unary_timeout(mock.MagicMock(), "commit", timeout=True)
        with self.assertRaisesRegex(TypeError, "must be a numeric value"):
            retry_module._validate_timeout_seconds(True)
        for bad_type_timeout in (True, "30", gapic_v1.method.DEFAULT):
            with self.assertRaisesRegex(TypeError, "timeout must be"):
                retry_module.StreamingRetryController(
                    lambda **kwargs: kwargs, timeout=bad_type_timeout
                )
        for bad_timeout in (-5.0, float("nan"), float("inf")):
            with self.assertRaisesRegex(ValueError, "finite non-negative"):
                retry_module.StreamingRetryController(
                    lambda **kwargs: kwargs, timeout=bad_timeout
                )
            with self.assertRaisesRegex(ValueError, "finite non-negative"):
                retry_module.StreamingRetryController(
                    lambda **kwargs: kwargs, retry=AsyncRetry(timeout=bad_timeout)
                )
        with self.assertRaisesRegex(TypeError, "retry must be"):
            retry_module.StreamingRetryController(
                lambda **kwargs: kwargs, retry=object()
            )

        async def async_on_error(exception: Exception) -> None:
            del exception

        async def async_predicate(exception: Exception) -> bool:
            del exception
            return True

        class AsyncCallablePredicate:
            async def __call__(self, exception: Exception) -> bool:
                del exception
                return False

        class AsyncCallableOnError:
            async def __call__(self, exception: Exception) -> None:
                del exception

        for bad_on_error in (
            async_on_error,
            AsyncCallableOnError(),
            functools.partial(AsyncCallableOnError()),
        ):
            with self.assertRaisesRegex(TypeError, "on_error must be a synchronous"):
                retry_module.StreamingRetryController(
                    lambda **kwargs: kwargs, retry=AsyncRetry(on_error=bad_on_error)
                )
        for bad_predicate in (
            async_predicate,
            AsyncCallablePredicate(),
            functools.partial(AsyncCallablePredicate()),
        ):
            with self.assertRaisesRegex(TypeError, "predicate must be a synchronous"):
                retry_module.StreamingRetryController(
                    lambda **kwargs: kwargs, retry=AsyncRetry(predicate=bad_predicate)
                )
        with self.assertRaisesRegex(TypeError, "on_error must be a synchronous"):
            retry_module.StreamingRetryController(
                lambda **kwargs: kwargs, retry=AsyncRetry(on_error=123)
            )
        with self.assertRaisesRegex(TypeError, "predicate must be a synchronous"):
            retry_module.StreamingRetryController(
                lambda **kwargs: kwargs, retry=AsyncRetry(predicate=123)
            )

    def test_resolve_streaming_retry_and_timeout_modes(self) -> None:
        none_predicate_retry = AsyncRetry()
        none_predicate_retry._predicate = None
        none_predicate_config = retry_module._resolve_streaming_retry_config(
            none_predicate_retry, overall_timeout=30.0
        )
        self.assertIsNotNone(none_predicate_config)
        self.assertIs(
            none_predicate_config.predicate, retry_module._is_retryable_streaming_error
        )

        streaming_retry_config = retry_module._resolve_streaming_retry_config(
            AsyncStreamingRetry(initial=0.5, maximum=8.0, multiplier=2.0, timeout=15.0),
            overall_timeout=60.0,
        )
        self.assertIsNotNone(streaming_retry_config)
        self.assertEqual(streaming_retry_config.initial, 0.5)
        self.assertEqual(streaming_retry_config.maximum, 8.0)
        self.assertEqual(streaming_retry_config.multiplier, 2.0)
        self.assertEqual(streaming_retry_config.timeout, 15.0)

        client = SpannerAsyncClient(
            transport=SpannerGrpcAsyncIOTransport(channel=_create_mock_async_channel())
        )
        default_config, default_timeout = (
            retry_module.resolve_streaming_retry_and_timeout(
                client,
                "execute_streaming_sql",
                gapic_v1.method.DEFAULT,
                gapic_v1.method.DEFAULT,
            )
        )
        self.assertIs(default_config, retry_module._DEFAULT_STREAMING_RETRY_CONFIG)
        self.assertEqual(default_timeout, 3600.0)

        none_timeout_config, none_timeout_policy = (
            retry_module.resolve_streaming_retry_and_timeout(
                client,
                "execute_streaming_sql",
                gapic_v1.method.DEFAULT,
                TimeToDeadlineTimeout(timeout=None),
            )
        )
        self.assertIs(none_timeout_config, retry_module._DEFAULT_STREAMING_RETRY_CONFIG)
        self.assertIsNone(none_timeout_policy)

        explicit_deadline_config, explicit_deadline_policy = (
            retry_module.resolve_streaming_retry_and_timeout(
                client,
                "execute_streaming_sql",
                gapic_v1.method.DEFAULT,
                TimeToDeadlineTimeout(timeout=12.0),
            )
        )
        self.assertEqual(explicit_deadline_policy, 12.0)
        self.assertEqual(explicit_deadline_config.timeout, 12.0)

        constant_timeout = ConstantTimeout(timeout=5.0)
        _, resolved_constant = retry_module.resolve_streaming_retry_and_timeout(
            client,
            "execute_streaming_sql",
            gapic_v1.method.DEFAULT,
            constant_timeout,
        )
        self.assertIs(resolved_constant, constant_timeout)

        disabled_controller = retry_module.StreamingRetryController(
            lambda **kwargs: kwargs, retry=None, timeout=10.0
        )
        disabled_controller.record_progress()
        self.assertIsNotNone(disabled_controller._effective_deadline_and_timeout()[0])

    async def test_resolve_streaming_default_timeout_without_wrapped_methods_omits_timeout(
        self,
    ) -> None:
        proxy_api = SimpleNamespace()
        retry_config, timeout_policy = retry_module.resolve_streaming_retry_and_timeout(
            proxy_api,
            "execute_streaming_sql",
            gapic_v1.method.DEFAULT,
            gapic_v1.method.DEFAULT,
        )
        self.assertIs(retry_config, retry_module._DEFAULT_STREAMING_RETRY_CONFIG)
        self.assertIs(timeout_policy, retry_module._UNSET)

        observed_calls: list[dict[str, Any]] = []

        async def method(**kwargs: Any) -> str:
            observed_calls.append(kwargs)
            return "stream"

        controller = retry_module.StreamingRetryController(
            method, retry=retry_config, timeout=timeout_policy
        )
        await controller.open_stream(
            request="req",
            metadata=None,
            call_timeout=controller.next_attempt_timeout(1),
        )
        self.assertEqual(observed_calls, [{"request": "req", "metadata": None}])

        explicit_none_config, explicit_none_policy = (
            retry_module.resolve_streaming_retry_and_timeout(
                proxy_api,
                "execute_streaming_sql",
                gapic_v1.method.DEFAULT,
                None,
            )
        )
        self.assertIsNone(explicit_none_policy)
        explicit_none_controller = retry_module.StreamingRetryController(
            method, retry=explicit_none_config, timeout=explicit_none_policy
        )
        await explicit_none_controller.open_stream(
            request="req",
            metadata=None,
            call_timeout=explicit_none_controller.next_attempt_timeout(1),
        )
        self.assertEqual(
            observed_calls[-1],
            {"request": "req", "metadata": None, "timeout": None},
        )


if __name__ == "__main__":
    unittest.main()
