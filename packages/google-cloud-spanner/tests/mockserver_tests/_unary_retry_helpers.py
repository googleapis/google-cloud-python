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

"""Shared helpers for unary RPC retry mock-server tests."""

import asyncio
import contextlib
import datetime
import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest import mock

from google.api_core import datetime_helpers
from google.api_core.retry import retry_base, retry_unary, retry_unary_async

from google.cloud.spanner_v1 import _retry as sync_retry_module
from google.cloud.spanner_v1._async import _retry as async_retry_module
from google.cloud.spanner_v1.request_id_header import REQ_RAND_PROCESS_ID
from tests._interceptors import (
    XGoogRequestIDHeaderAsyncInterceptor,
    XGoogRequestIDHeaderInterceptor,
    _normalize_method_name,
)


class _FrozenDatetime(datetime.datetime):
    """Frozen datetime class so GAPIC's inner timeout wrapper never reads wall time."""

    @classmethod
    def now(cls, tz: datetime.tzinfo | None = None) -> datetime.datetime:
        timestamp = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
        return timestamp if tz is None else timestamp.replace(tzinfo=tz)


_FROZEN_DATETIME_MODULE = SimpleNamespace(
    date=datetime.date,
    datetime=_FrozenDatetime,
    time=datetime.time,
    timedelta=datetime.timedelta,
    timezone=datetime.timezone,
)


@contextlib.contextmanager
def _patch_sync_retry_sleep(
    *,
    clock_step_seconds: float = 0.0,
) -> Iterator[mock.Mock]:
    """Patch sync retry sleep, monotonic clocks, and GAPIC's datetime clock."""
    clock = [100.0]

    def fake_monotonic() -> float:
        return clock[0]

    def fake_sleep(_seconds: float) -> None:
        if clock_step_seconds:
            clock[0] += clock_step_seconds

    sleep_mock = mock.Mock(side_effect=fake_sleep)
    fake_time = mock.Mock(wraps=time, sleep=sleep_mock, monotonic=fake_monotonic)
    with contextlib.ExitStack() as exit_stack:
        exit_stack.enter_context(mock.patch.object(retry_unary, "time", fake_time))
        exit_stack.enter_context(mock.patch.object(retry_base, "time", fake_time))
        exit_stack.enter_context(
            mock.patch.object(sync_retry_module, "time", fake_time)
        )
        exit_stack.enter_context(
            mock.patch.object(datetime_helpers, "datetime", _FROZEN_DATETIME_MODULE)
        )
        yield sleep_mock


@contextlib.contextmanager
def _patch_async_retry_sleep(
    *,
    clock_step_seconds: float = 0.0,
) -> Iterator[mock.AsyncMock]:
    """Patch async retry sleep, monotonic clocks, and GAPIC's datetime clock."""
    clock = [100.0]

    def fake_monotonic() -> float:
        return clock[0]

    async def fake_sleep(_seconds: float) -> None:
        if clock_step_seconds:
            clock[0] += clock_step_seconds

    sleep_mock = mock.AsyncMock(side_effect=fake_sleep)
    fake_asyncio = mock.Mock(wraps=asyncio, sleep=sleep_mock)
    fake_time = mock.Mock(wraps=time, monotonic=fake_monotonic)
    with contextlib.ExitStack() as exit_stack:
        exit_stack.enter_context(
            mock.patch.object(retry_unary_async, "asyncio", fake_asyncio)
        )
        exit_stack.enter_context(
            mock.patch.object(retry_unary_async, "time", fake_time)
        )
        exit_stack.enter_context(mock.patch.object(retry_base, "time", fake_time))
        exit_stack.enter_context(
            mock.patch.object(async_retry_module, "time", fake_time)
        )
        exit_stack.enter_context(
            mock.patch.object(datetime_helpers, "datetime", _FROZEN_DATETIME_MODULE)
        )
        yield sleep_mock


class _TimeoutRecordingMixin:
    """Mixin extending request-ID interceptors to record gRPC unary timeouts."""

    def __init__(self) -> None:
        super().__init__()
        self._unary_timeouts: list[tuple[str, float | None]] = []
        self._min_forwarded_timeout: float | None = None

    def _record_call(self, client_call_details: Any, *, streaming: bool) -> None:
        super()._record_call(client_call_details, streaming=streaming)
        if not streaming:
            method = _normalize_method_name(client_call_details.method)
            with self._lock:
                self._unary_timeouts.append((method, client_call_details.timeout))

    def _forward_call_details(self, client_call_details: Any) -> Any:
        with self._lock:
            min_timeout = self._min_forwarded_timeout
        if (
            min_timeout is not None
            and client_call_details.timeout is not None
            and client_call_details.timeout < min_timeout
        ):
            return client_call_details._replace(timeout=min_timeout)
        return client_call_details

    @property
    def unary_timeouts(self) -> list[tuple[str, float | None]]:
        with self._lock:
            return list(self._unary_timeouts)


class _TimeoutRecordingRequestIDInterceptor(
    _TimeoutRecordingMixin, XGoogRequestIDHeaderInterceptor
):
    """Sync interceptor recording both request IDs and gRPC call timeouts."""

    def intercept_unary_unary(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record_call(client_call_details, streaming=False)
        return continuation(self._forward_call_details(client_call_details), request)


class _TimeoutRecordingRequestIDAsyncInterceptor(
    _TimeoutRecordingMixin, XGoogRequestIDHeaderAsyncInterceptor
):
    """Async interceptor recording both request IDs and gRPC call timeouts."""

    async def intercept_unary_unary(
        self, continuation: Any, client_call_details: Any, request: Any
    ) -> Any:
        self._record_call(client_call_details, streaming=False)
        return await continuation(
            self._forward_call_details(client_call_details), request
        )


class _UnaryRetryAssertionsMixin:
    """Shared wire request-ID, timeout, and backoff assertions for unary RPCs."""

    def _segments_for_method(
        self, method_suffix: str
    ) -> list[tuple[int, int, int, int, int, int]]:
        return [
            segment[1]
            for segment in self._x_goog_request_id_interceptor.unary_request_ids
            if segment[0].endswith(method_suffix)
        ]

    def _stream_segments_for_method(
        self, method_suffix: str
    ) -> list[tuple[int, int, int, int, int, int]]:
        return [
            segment[1]
            for segment in self._x_goog_request_id_interceptor.stream_request_ids
            if segment[0].endswith(method_suffix)
        ]

    def _timeouts_for_method(self, method_suffix: str) -> list[float | None]:
        return [
            timeout
            for method, timeout in self._x_goog_request_id_interceptor.unary_timeouts
            if method.endswith(method_suffix)
        ]

    @contextlib.contextmanager
    def _floor_forwarded_timeout(self, min_timeout_seconds: float) -> Iterator[None]:
        """Forward short gRPC deadlines as ``min_timeout_seconds`` after recording."""
        interceptor = self._x_goog_request_id_interceptor
        with interceptor._lock:
            previous = interceptor._min_forwarded_timeout
            interceptor._min_forwarded_timeout = min_timeout_seconds
        try:
            yield
        finally:
            with interceptor._lock:
                interceptor._min_forwarded_timeout = previous

    @staticmethod
    def _format_segment(segment: tuple[int, int, int, int, int, int]) -> str:
        return ".".join(str(part) for part in segment)

    def _assert_gapic_backoff_delays(
        self,
        sleep_mock: mock.Mock,
        expected_count: int = 3,
        *,
        start_index: int = 0,
    ) -> None:
        calls = sleep_mock.call_args_list[start_index : start_index + expected_count]
        self.assertEqual(len(calls), expected_count)
        for attempt_index, call_entry in enumerate(calls):
            sleep_seconds = call_entry.args[0]
            max_expected_delay = 0.25 * (1.3**attempt_index)
            self.assertGreaterEqual(sleep_seconds, 0.0)
            self.assertLessEqual(sleep_seconds, max_expected_delay + 1e-9)

    def _assert_same_request_incrementing_attempts(
        self,
        database: Any,
        method_suffix: str,
        expected_attempts: int,
        start_index: int = 0,
    ) -> list[tuple[int, int, int, int, int, int]]:
        segments = self._segments_for_method(method_suffix)[start_index:]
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
        return segments

    def _assert_single_failed_attempt(
        self,
        database: Any,
        method_suffix: str,
        start_index: int,
        raised_exception: Any,
        sleep_mock: mock.Mock,
    ) -> None:
        sleep_mock.assert_not_called()
        segments = self._assert_same_request_incrementing_attempts(
            database,
            method_suffix,
            expected_attempts=1,
            start_index=start_index,
        )
        self.assertEqual(raised_exception.request_id, self._format_segment(segments[0]))

    def _requests_of_type(self, request_type: type) -> list[Any]:
        return [
            request
            for request in self.spanner_service.requests
            if isinstance(request, request_type)
        ]
