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
import unittest
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any, Optional
from unittest import mock

from google.api_core import gapic_v1
from google.api_core.exceptions import (
    InvalidArgument,
    ResourceExhausted,
    RetryError,
    ServiceUnavailable,
)
from google.api_core.retry import AsyncRetry
from google.api_core.timeout import (
    ConstantTimeout,
    TimeToDeadlineTimeout,
)
from google.protobuf.duration_pb2 import Duration
from google.rpc.error_details_pb2 import RetryInfo

from google.cloud.spanner_v1._async import _retry as retry_module
from google.cloud.spanner_v1._async.snapshot import (
    Snapshot,
)
from google.cloud.spanner_v1._helpers import _make_value_pb
from google.cloud.spanner_v1.keyset import KeySet
from google.cloud.spanner_v1.types import (
    PartialResultSet,
    ResultSetMetadata,
    StructType,
    Type,
    TypeCode,
)

TABLE_NAME = "citizens"
COLUMNS = ["email"]
SQL_QUERY = "SELECT email FROM citizens"
SESSION_NAME = "projects/p/instances/i/databases/d/sessions/s"
DATABASE_NAME = "projects/p/instances/i/databases/d"


class _FakeDatabase:
    """Minimal database test double tracking request-ID generation."""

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

    @property
    def _next_nth_request(self) -> int:
        current = self._nth_request_value
        self._nth_request_value += 1
        return current

    @property
    def _resource_info(self) -> dict[str, str]:
        return {"project": "p", "instance": "i", "database": "d"}

    def metadata_and_request_id(
        self,
        nth_request: int,
        nth_attempt: int,
        prior_metadata: Optional[list[tuple[str, str]]] = None,
        span: Any = None,
    ) -> tuple[list[tuple[str, str]], str]:
        request_id = f"1.0.1.1.{nth_request}.{nth_attempt}"
        metadata = list(prior_metadata) if prior_metadata else []
        metadata.append(("x-goog-spanner-request-id", request_id))
        if span is not None and span.is_recording():
            span.set_attribute("x_goog_spanner_request_id", request_id)
        return metadata, request_id


class _FakeSession:
    """Minimal session test double for Snapshot streaming RPC tests."""

    def __init__(self, database: _FakeDatabase) -> None:
        self._database = database
        self.name = SESSION_NAME
        self.session_id = "s"


class _AsyncChunkIterator:
    """Async iterator yielding PartialResultSet chunks or raising errors."""

    def __init__(self, *items: Any) -> None:
        self._items = iter(items)
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True

    def __aiter__(self) -> "_AsyncChunkIterator":
        return self

    async def __anext__(self) -> PartialResultSet:
        try:
            item = next(self._items)
        except StopIteration:
            raise StopAsyncIteration
        if isinstance(item, BaseException):
            raise item
        return item


def _make_chunk(
    value: str,
    *,
    include_metadata: bool = False,
    resume_token: bytes = b"",
    chunked_value: bool = False,
    last: bool = False,
) -> PartialResultSet:
    metadata = None
    if include_metadata:
        metadata = ResultSetMetadata(
            row_type=StructType(
                fields=[
                    StructType.Field(name="email", type_=Type(code=TypeCode.STRING))
                ]
            )
        )
    chunk = PartialResultSet(
        metadata=metadata,
        resume_token=resume_token,
        chunked_value=chunked_value,
        last=last,
    )
    chunk.values.append(_make_value_pb(value))
    return chunk


class _FakeClock:
    """Deterministic monotonic clock advancing cleanly with mocked sleeps."""

    def __init__(self, initial: float = 0.0) -> None:
        self.now = initial
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds

    async def async_sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


@contextlib.contextmanager
def _patch_clock_and_sleep(clock: _FakeClock) -> Iterator[None]:
    with (
        mock.patch.object(
            retry_module,
            "time",
            SimpleNamespace(monotonic=clock.monotonic),
        ),
        mock.patch.object(
            retry_module,
            "_sleep",
            side_effect=clock.async_sleep,
        ),
    ):
        yield


class TestSnapshotStreamingRetry(unittest.IsolatedAsyncioTestCase):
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
        next_nth_request: int = 1,
    ) -> tuple[Snapshot, _FakeDatabase]:
        database = _FakeDatabase(
            spanner_api=spanner_api,
            next_nth_request=next_nth_request,
        )
        session = _FakeSession(database)
        return Snapshot(session, multi_use=False), database

    async def test_streaming_sustained_unavailable_respects_explicit_timeout_and_shrinks(
        self,
    ) -> None:
        for method_name in ("execute_sql", "read"):
            with self.subTest(method=method_name):
                clock = _FakeClock()
                observed_timeouts: list[Optional[float]] = []

                async def failing_stream(**kwargs: Any) -> _AsyncChunkIterator:
                    observed_timeouts.append(kwargs["timeout"])
                    if len(observed_timeouts) == 1:
                        clock.advance(4.0)
                    elif len(observed_timeouts) == 2:
                        clock.advance(5.5 - clock.sleeps[0])
                    else:
                        clock.advance(0.6)
                    raise ServiceUnavailable(
                        f"server down attempt {len(observed_timeouts)}"
                    )

                api = mock.MagicMock()
                if method_name == "execute_sql":
                    api.execute_streaming_sql = mock.AsyncMock(
                        side_effect=failing_stream
                    )
                else:
                    api.streaming_read = mock.AsyncMock(side_effect=failing_stream)
                snapshot, _ = self._make_snapshot(api, next_nth_request=9)

                with (
                    _patch_clock_and_sleep(clock),
                    self.assertRaisesRegex(
                        RetryError, r"Timeout of 10\.0s exceeded"
                    ) as raised_context,
                ):
                    if method_name == "execute_sql":
                        result_set = await snapshot.execute_sql(SQL_QUERY, timeout=10.0)
                    else:
                        result_set = await snapshot.read(
                            TABLE_NAME, COLUMNS, KeySet(all_=True), timeout=10.0
                        )
                    _ = [row async for row in result_set]

                self.assertEqual(len(observed_timeouts), 3)
                self.assertEqual(observed_timeouts[0], 10.0)
                self.assertAlmostEqual(
                    observed_timeouts[1], 10.0 - 4.0 - clock.sleeps[0], places=6
                )
                # Remaining timeout below 1.0s shrinks cleanly instead of resetting.
                self.assertAlmostEqual(
                    observed_timeouts[2], 0.5 - clock.sleeps[1], places=6
                )
                self.assertGreater(observed_timeouts[2], 0.0)
                self.assertLess(observed_timeouts[2], 1.0)
                self.assertIsInstance(
                    raised_context.exception.cause, ServiceUnavailable
                )
                self.assertEqual(
                    raised_context.exception.cause.request_id, "1.0.1.1.9.3"
                )
                self.assertIn("1.0.1.1.9.3", str(raised_context.exception))

    async def test_streaming_default_retry_exhausts_at_3600s_deadline(self) -> None:
        clock = _FakeClock()
        attempts = 0

        async def sustained_outage(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal attempts
            del kwargs
            attempts += 1
            if attempts == 1:
                clock.advance(100.0)
            else:
                clock.advance(3600.0)
            raise ServiceUnavailable("emulator stopped")

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=sustained_outage)
        snapshot, _ = self._make_snapshot(api, next_nth_request=10)

        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(
                RetryError, r"Timeout of 3600\.0s exceeded"
            ) as raised_context,
        ):
            result_set = await snapshot.execute_sql(SQL_QUERY)
            _ = [row async for row in result_set]

        self.assertEqual(attempts, 2)
        self.assertEqual(len(clock.sleeps), 1)
        self.assertEqual(raised_context.exception.cause.request_id, "1.0.1.1.10.2")
        self.assertIn("1.0.1.1.10.2", str(raised_context.exception))

    async def test_streaming_post_sleep_overshoot_raises_retry_error_without_stale_rpc(
        self,
    ) -> None:
        for label, retry_arg, timeout_arg in (
            ("overall_timeout", gapic_v1.method.DEFAULT, 5.0),
            (
                "retry_timeout_with_longer_overall",
                AsyncRetry(
                    predicate=lambda exception: isinstance(
                        exception, ServiceUnavailable
                    ),
                    timeout=5.0,
                ),
                30.0,
            ),
            (
                "retry_timeout_with_timeout_none",
                AsyncRetry(
                    predicate=lambda exception: isinstance(
                        exception, ServiceUnavailable
                    ),
                    timeout=5.0,
                ),
                None,
            ),
        ):
            with self.subTest(case=label):
                clock = _FakeClock()

                async def overshooting_sleep(seconds: float) -> None:
                    clock.sleeps.append(seconds)
                    # Simulate scheduler wake-up past the 5.0s deadline.
                    clock.now = 5.5

                api = mock.MagicMock()
                api.execute_streaming_sql = mock.AsyncMock(
                    side_effect=ServiceUnavailable("unavailable")
                )
                snapshot, _ = self._make_snapshot(api, next_nth_request=11)

                with (
                    mock.patch.object(
                        retry_module,
                        "time",
                        SimpleNamespace(monotonic=clock.monotonic),
                    ),
                    mock.patch.object(
                        retry_module,
                        "_sleep",
                        side_effect=overshooting_sleep,
                    ),
                    self.assertRaisesRegex(
                        RetryError, r"Timeout of 5\.0s exceeded"
                    ) as raised_context,
                ):
                    result_set = await snapshot.execute_sql(
                        SQL_QUERY, retry=retry_arg, timeout=timeout_arg
                    )
                    _ = [row async for row in result_set]

                # Attempt 2 is never issued because the deadline expired after sleep.
                self.assertEqual(api.execute_streaming_sql.call_count, 1)
                self.assertEqual(len(clock.sleeps), 1)
                self.assertEqual(
                    raised_context.exception.cause.request_id, "1.0.1.1.11.1"
                )
                self.assertIn("1.0.1.1.11.1", str(raised_context.exception))

        # timeout=None with zero-timeout / zero-sleep retry terminates immediately.
        clock = _FakeClock()
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=ServiceUnavailable("immediate")
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=11)
        zero_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.0,
            maximum=0.0,
            multiplier=1.0,
            timeout=0.0,
        )
        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, r"Timeout of 0\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, retry=zero_retry, timeout=None
            )
            _ = [row async for row in result_set]
        self.assertEqual(api.execute_streaming_sql.call_count, 1)
        self.assertEqual(clock.sleeps, [])

    async def test_streaming_none_deadline_and_custom_callable_timeout(self) -> None:
        # TimeToDeadlineTimeout(timeout=None) and custom callable timeout decorators.
        clock = _FakeClock()
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("transient"),
                _AsyncChunkIterator(
                    _make_chunk(
                        "none-deadline@example.com", include_metadata=True, last=True
                    )
                ),
            ]
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=18)
        with _patch_clock_and_sleep(clock):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, timeout=TimeToDeadlineTimeout(timeout=None)
            )
            self.assertEqual(await result_set.one(), ["none-deadline@example.com"])
        self.assertEqual(
            [
                call_entry.kwargs["timeout"]
                for call_entry in api.execute_streaming_sql.call_args_list
            ],
            [None, None],
        )

        custom_timeout_calls: list[int] = []

        def custom_timeout_decorator(func: Any) -> Any:
            async def wrapped(*args: Any, **kwargs: Any) -> Any:
                custom_timeout_calls.append(len(custom_timeout_calls) + 1)
                return await func(*args, timeout=7.5, **kwargs)

            return wrapped

        clock = _FakeClock()
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=[
                ServiceUnavailable("transient"),
                _AsyncChunkIterator(
                    _make_chunk(
                        "custom-dec@example.com", include_metadata=True, last=True
                    )
                ),
            ]
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=19)
        with _patch_clock_and_sleep(clock):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, timeout=custom_timeout_decorator
            )
            self.assertEqual(
                await result_set.to_dict_list(), [{"email": "custom-dec@example.com"}]
            )
        self.assertEqual(custom_timeout_calls, [1, 2])
        self.assertEqual(
            [
                call_entry.kwargs["timeout"]
                for call_entry in api.execute_streaming_sql.call_args_list
            ],
            [7.5, 7.5],
        )

        # timeout=None and timeout=False with Retry(timeout=None) disable deadline.
        for timeout_sentinel in (None, False):
            with self.subTest(timeout=timeout_sentinel):
                clock = _FakeClock()
                api = mock.MagicMock()
                api.execute_streaming_sql = mock.AsyncMock(
                    side_effect=[
                        ServiceUnavailable("transient"),
                        _AsyncChunkIterator(
                            _make_chunk(
                                "unbounded@example.com",
                                include_metadata=True,
                                last=True,
                            )
                        ),
                    ]
                )
                snapshot, _ = self._make_snapshot(api, next_nth_request=18)
                unbounded_retry = AsyncRetry(
                    predicate=lambda exception: isinstance(
                        exception, ServiceUnavailable
                    ),
                    initial=0.1,
                    maximum=1.0,
                    multiplier=2.0,
                    timeout=None,
                )

                with _patch_clock_and_sleep(clock):
                    clock.advance(5000.0)
                    result_set = await snapshot.execute_sql(
                        SQL_QUERY, retry=unbounded_retry, timeout=timeout_sentinel
                    )
                    rows = [row async for row in result_set]

                self.assertEqual(rows, [["unbounded@example.com"]])
                for call_entry in api.execute_streaming_sql.call_args_list:
                    self.assertIsNone(call_entry.kwargs["timeout"])

    async def test_streaming_resume_token_progress_resets_backoff_keeping_overall_deadline(
        self,
    ) -> None:
        clock = _FakeClock()
        observed_resume_tokens: list[bytes] = []

        async def progressive_stream(**kwargs: Any) -> _AsyncChunkIterator:
            observed_resume_tokens.append(kwargs["request"].resume_token)
            call_number = len(observed_resume_tokens)
            if call_number in (1, 2, 3):
                raise ServiceUnavailable(f"initial outage {call_number}")
            if call_number == 4:
                return _AsyncChunkIterator(
                    _make_chunk("row-1", include_metadata=True, resume_token=b"tok-1"),
                    ServiceUnavailable("late blip after progress"),
                )
            return _AsyncChunkIterator(_make_chunk("row-2", last=True))

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=progressive_stream)
        snapshot, _ = self._make_snapshot(api, next_nth_request=19)
        custom_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.25,
            maximum=32.0,
            multiplier=4.0,
            timeout=100.0,
        )

        with _patch_clock_and_sleep(clock):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, retry=custom_retry, timeout=100.0
            )
            rows = [row async for row in result_set]

        self.assertEqual(rows, [["row-1"], ["row-2"]])
        self.assertEqual(observed_resume_tokens, [b"", b"", b"", b"", b"tok-1"])
        # Sleep #4 happened after tok-1 progress so backoff reset to initial=0.25.
        self.assertEqual(len(clock.sleeps), 4)
        self.assertLessEqual(clock.sleeps[3], 0.25 + 1e-9)

        # Verify progress does NOT extend overall_deadline past 10.0s.
        clock = _FakeClock()
        calls = 0

        async def late_failure_after_progress(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal calls
            del kwargs
            calls += 1
            if calls == 1:
                clock.advance(8.0)
                return _AsyncChunkIterator(
                    _make_chunk("row-1", include_metadata=True, resume_token=b"tok-1"),
                    ServiceUnavailable("transient at t=8"),
                )
            clock.advance(3.0)
            raise ServiceUnavailable("outage past 10s deadline")

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=late_failure_after_progress
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=20)
        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, r"Timeout of 10\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=10.0)
            _ = [row async for row in result_set]

    async def test_streaming_retry_deadline_and_timeout_corner_cases(self) -> None:
        # Retry(timeout=5.0) with timeout=None still enforces the 5.0s retry budget.
        clock = _FakeClock()

        async def advance_6s(**kwargs: Any) -> _AsyncChunkIterator:
            self.assertIsNone(kwargs["timeout"])
            clock.advance(6.0)
            raise ServiceUnavailable("outage")

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=advance_6s)
        snapshot, _ = self._make_snapshot(api, next_nth_request=24)
        retry_only = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.1,
            maximum=1.0,
            multiplier=2.0,
            timeout=5.0,
        )
        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, r"Timeout of 5\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, retry=retry_only, timeout=None
            )
            _ = [row async for row in result_set]

        # Legacy Retry(deadline=5.0) behaves identically to Retry(timeout=5.0).
        clock = _FakeClock()
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=advance_6s)
        snapshot, _ = self._make_snapshot(api, next_nth_request=25)
        legacy_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.1,
            maximum=1.0,
            multiplier=2.0,
            deadline=5.0,
        )
        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, r"Timeout of 5\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, retry=legacy_retry, timeout=None
            )
            _ = [row async for row in result_set]

        # ConstantTimeout with default retry still caps retries at 3600.0s.
        clock = _FakeClock()

        async def advance_3601s(**kwargs: Any) -> _AsyncChunkIterator:
            self.assertEqual(kwargs["timeout"], 5.0)
            clock.advance(3601.0)
            raise ServiceUnavailable("outage")

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=advance_3601s)
        snapshot, _ = self._make_snapshot(api, next_nth_request=27)
        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, r"Timeout of 3600\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, timeout=ConstantTimeout(timeout=5.0)
            )
            _ = [row async for row in result_set]

        # timeout=0.0 with zero-sleep retry terminates cleanly without infinite looping.
        clock = _FakeClock()
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=ServiceUnavailable("immediate failure")
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=28)
        zero_sleep_retry = AsyncRetry(
            predicate=lambda exception: isinstance(exception, ServiceUnavailable),
            initial=0.0,
            maximum=0.0,
            multiplier=1.0,
            timeout=10.0,
        )
        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, r"Timeout of 0\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, retry=zero_sleep_retry, timeout=0.0
            )
            _ = [row async for row in result_set]
        self.assertEqual(api.execute_streaming_sql.call_count, 1)

    async def test_streaming_duplicate_resume_token_does_not_reset_backoff(
        self,
    ) -> None:
        # Identical repeated resume_token does NOT reset backoff.
        clock = _FakeClock()
        calls = 0

        async def duplicate_token_stream(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal calls
            del kwargs
            calls += 1
            if calls == 1:
                return _AsyncChunkIterator(
                    _make_chunk("row-1", include_metadata=True, resume_token=b"tok-1"),
                    ServiceUnavailable("first failure"),
                )
            if calls == 2:
                return _AsyncChunkIterator(
                    _make_chunk("row-2-buffered", resume_token=b"tok-1"),
                    ServiceUnavailable("second failure with duplicate token"),
                )
            return _AsyncChunkIterator(
                _make_chunk("row-2"),
                _make_chunk("row-3", last=True),
            )

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=duplicate_token_stream)
        snapshot, _ = self._make_snapshot(api, next_nth_request=29)
        deterministic_sleeps = iter([0.25, 1.0, 4.0])
        with (
            _patch_clock_and_sleep(clock),
            mock.patch(
                "google.cloud.spanner_v1._async._retry.exponential_sleep_generator",
                return_value=deterministic_sleeps,
            ),
        ):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
            rows = [row async for row in result_set]

        self.assertEqual(rows, [["row-1"], ["row-2"], ["row-3"]])
        # Sleep 2 continued from the same iterator (1.0) rather than resetting to 0.25.
        self.assertEqual(clock.sleeps, [0.25, 1.0])

    async def test_streaming_server_retry_info_preserves_backoff_schedule(self) -> None:
        clock = _FakeClock()
        observed_errors: list[Exception] = []
        custom_retry = AsyncRetry(
            predicate=lambda exception: isinstance(
                exception, (ServiceUnavailable, ResourceExhausted)
            ),
            initial=0.25,
            maximum=32.0,
            multiplier=4.0,
            timeout=3600.0,
            on_error=observed_errors.append,
        )
        retry_info_error = ResourceExhausted(
            "overloaded",
            details=[RetryInfo(retry_delay=Duration(seconds=3, nanos=500_000_000))],
        )
        zero_delay_error = ServiceUnavailable(
            "zero delay falls back to backoff",
            details=[RetryInfo(retry_delay=Duration(seconds=0, nanos=0))],
        )
        huge_delay_error = ResourceExhausted(
            "huge delay capped at maximum",
            details=[RetryInfo(retry_delay=Duration(seconds=120, nanos=0))],
        )
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=[
                retry_info_error,
                zero_delay_error,
                huge_delay_error,
                ServiceUnavailable("no retry info"),
                _AsyncChunkIterator(
                    _make_chunk("ok@example.com", include_metadata=True, last=True)
                ),
            ]
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=31)
        with (
            _patch_clock_and_sleep(clock),
            mock.patch(
                "google.cloud.spanner_v1._async._retry.exponential_sleep_generator",
                return_value=iter([0.25, 1.0, 4.0]),
            ),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY, retry=custom_retry, timeout=3600.0
            )
            rows = [row async for row in result_set]

        self.assertEqual(rows, [["ok@example.com"]])
        # 1. RetryInfo(3.5s) sleeps 3.5s without advancing backoff.
        # 2. RetryInfo(0s) falls back to exponential backoff (0.25s).
        # 3. RetryInfo(120s) is capped at maximum=32.0s (without advancing backoff).
        # 4. Missing RetryInfo resumes backoff at 1.0s.
        self.assertEqual(clock.sleeps, [3.5, 0.25, 32.0, 1.0])
        self.assertEqual(len(observed_errors), 4)
        self.assertEqual(
            [error.request_id for error in observed_errors],
            ["1.0.1.1.31.1", "1.0.1.1.31.2", "1.0.1.1.31.3", "1.0.1.1.31.4"],
        )

    async def test_streaming_eager_validation_preserves_multi_use_snapshot_state(
        self,
    ) -> None:
        for method_name in ("execute_sql", "read"):
            with self.subTest(method=method_name):
                api = mock.MagicMock()
                success_chunk = _make_chunk(
                    "healthy@example.com", include_metadata=True, last=True
                )
                success_chunk.metadata.transaction.id = b"txn-healthy"
                if method_name == "execute_sql":
                    api.execute_streaming_sql = mock.AsyncMock(
                        return_value=_AsyncChunkIterator(success_chunk)
                    )
                else:
                    api.streaming_read = mock.AsyncMock(
                        return_value=_AsyncChunkIterator(success_chunk)
                    )
                database = _FakeDatabase(spanner_api=api, next_nth_request=38)
                session = _FakeSession(database)
                snapshot = Snapshot(session, multi_use=True)

                # Invalid retry and invalid timeout fail immediately on call
                # (before iterating) without mutating inline-begin state or counts.
                with self.assertRaisesRegex(TypeError, "retry must be"):
                    if method_name == "execute_sql":
                        await snapshot.execute_sql(SQL_QUERY, retry="bad")
                    else:
                        await snapshot.read(
                            TABLE_NAME, COLUMNS, KeySet(all_=True), retry="bad"
                        )
                with self.assertRaisesRegex(TypeError, "timeout must be"):
                    if method_name == "execute_sql":
                        await snapshot.execute_sql(SQL_QUERY, timeout="bad")
                    else:
                        await snapshot.read(
                            TABLE_NAME, COLUMNS, KeySet(all_=True), timeout="bad"
                        )

                self.assertFalse(snapshot._begin_request_sent)
                self.assertIsNone(snapshot._transaction_id)
                self.assertEqual(snapshot._read_request_count, 0)
                self.assertEqual(snapshot._execute_sql_request_count, 0)

                # Subsequent valid call begins cleanly without hanging.
                if method_name == "execute_sql":
                    result_set = await snapshot.execute_sql(SQL_QUERY)
                else:
                    result_set = await snapshot.read(
                        TABLE_NAME, COLUMNS, KeySet(all_=True)
                    )
                rows = [row async for row in result_set]
                self.assertEqual(rows, [["healthy@example.com"]])
                self.assertEqual(snapshot._transaction_id, b"txn-healthy")

    async def test_streaming_lazy_retry_deadline_and_repeated_token_non_progress(
        self,
    ) -> None:
        # Pre-first-token slow query: with timeout=3600 and retry.timeout=30,
        # taking 40s before the first transient failure still gets a full 30s
        # retry window (not 0 retries).
        clock = _FakeClock()
        calls = 0

        async def slow_first_row(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal calls
            del kwargs
            calls += 1
            if calls == 1:
                clock.advance(40.0)
                raise ServiceUnavailable("blip after slow compile")
            return _AsyncChunkIterator(
                _make_chunk("after-slow-start", include_metadata=True, last=True)
            )

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=slow_first_row)
        snapshot, _ = self._make_snapshot(api, next_nth_request=39)
        with _patch_clock_and_sleep(clock):
            result_set = await snapshot.execute_sql(
                SQL_QUERY,
                retry=AsyncRetry(
                    initial=1.0, maximum=5.0, multiplier=2.0, timeout=30.0
                ),
                timeout=3600.0,
            )
            rows = [row async for row in result_set]
        self.assertEqual(rows, [["after-slow-start"]])
        self.assertEqual(calls, 2)
        self.assertEqual(len(clock.sleeps), 1)

        # Repeating the exact same resume_token does NOT reset the consecutive-
        # failure retry window; after 10s of non-progress it raises RetryError.
        clock = _FakeClock()
        repeated_calls = 0

        async def repeated_token_stream(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal repeated_calls
            del kwargs
            repeated_calls += 1
            if repeated_calls == 1:
                return _AsyncChunkIterator(
                    _make_chunk("r1", include_metadata=True, resume_token=b"same-tok"),
                    ServiceUnavailable("drop-1"),
                )
            clock.advance(6.0)
            return _AsyncChunkIterator(
                _make_chunk("r2", resume_token=b"same-tok"),
                ServiceUnavailable(f"drop-{repeated_calls}"),
            )

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=repeated_token_stream)
        snapshot, _ = self._make_snapshot(api, next_nth_request=40)
        with (
            _patch_clock_and_sleep(clock),
            mock.patch(
                "google.cloud.spanner_v1._async._retry.exponential_sleep_generator",
                return_value=iter([1.0, 1.0, 1.0, 1.0]),
            ),
            self.assertRaisesRegex(RetryError, r"Timeout of 10\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY,
                retry=AsyncRetry(timeout=10.0),
                timeout=None,
            )
            _ = [row async for row in result_set]
        self.assertEqual(repeated_calls, 3)

    async def test_streaming_iterator_cleanup_fallbacks_and_error_isolation(
        self,
    ) -> None:
        # Iterator whose cancel() raises still recovers cleanly; an iterator
        # exposing only aclose() or a non-callable cancel attribute falls
        # through to aclose() cleanly on retry and teardown.
        class _RaisingCancelIterator(_AsyncChunkIterator):
            def cancel(self) -> None:
                self.cancelled = True
                raise RuntimeError("cancel failed")

        class _AcloseOnlyIterator:
            def __init__(self, *items: Any) -> None:
                self._items = iter(items)
                self.closed = False

            async def aclose(self) -> None:
                self.closed = True

            def __aiter__(self) -> "_AcloseOnlyIterator":
                return self

            async def __anext__(self) -> PartialResultSet:
                try:
                    item = next(self._items)
                except StopIteration:
                    raise StopAsyncIteration
                if isinstance(item, BaseException):
                    raise item
                return item

        class _NonCallableCancelIterator(_AcloseOnlyIterator):
            cancel = "not-callable"

        clock = _FakeClock()
        raising_cancel_iter = _RaisingCancelIterator(ServiceUnavailable("err-1"))
        aclose_retry_iter = _AcloseOnlyIterator(ServiceUnavailable("err-2"))
        non_callable_cancel_iter = _NonCallableCancelIterator(
            ServiceUnavailable("err-3")
        )
        aclose_final_iter = _AcloseOnlyIterator(
            _make_chunk("final-1", include_metadata=True, resume_token=b"tok-f1"),
            _make_chunk("final-2", last=True),
        )
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=[
                raising_cancel_iter,
                aclose_retry_iter,
                non_callable_cancel_iter,
                aclose_final_iter,
            ]
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=41)
        with _patch_clock_and_sleep(clock):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
            first_row = None
            async for row in result_set:
                first_row = row
                break
            await result_set._close()
        self.assertEqual(first_row, ["final-1"])
        self.assertTrue(raising_cancel_iter.cancelled)
        self.assertTrue(aclose_retry_iter.closed)
        self.assertTrue(non_callable_cancel_iter.closed)
        self.assertTrue(aclose_final_iter.closed)

        # If on_error raises, the active iterator is still closed in finally.
        def failing_on_error(exception: Exception) -> None:
            del exception
            raise RuntimeError("on_error boom")

        failing_iter = _AsyncChunkIterator(ServiceUnavailable("mid-stream error"))
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(return_value=failing_iter)
        snapshot, _ = self._make_snapshot(api, next_nth_request=45)
        with self.assertRaisesRegex(RuntimeError, "on_error boom"):
            result_set = await snapshot.execute_sql(
                SQL_QUERY,
                retry=AsyncRetry(on_error=failing_on_error),
                timeout=60.0,
            )
            _ = [row async for row in result_set]
        self.assertTrue(failing_iter.cancelled)

    async def test_streaming_long_running_progress_resets_retry_window(self) -> None:
        # Long-running stream (timeout=None) making progress past 3600s resets
        # its consecutive-failure retry window so a late blip still retries,
        # while a sustained 3600s outage without progress raises RetryError.
        clock = _FakeClock()
        first_iterator = _AsyncChunkIterator(
            _make_chunk("row-1", include_metadata=True, resume_token=b"tok-1"),
            ServiceUnavailable("blip after 2 hours"),
        )
        second_iterator = _AsyncChunkIterator(
            _make_chunk("row-2", resume_token=b"tok-2"),
            _make_chunk("row-3", last=True),
        )
        calls = 0

        async def long_stream(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal calls
            del kwargs
            calls += 1
            if calls == 1:
                clock.advance(7200.0)
                return first_iterator
            return second_iterator

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=long_stream)
        snapshot, _ = self._make_snapshot(api, next_nth_request=33)
        with _patch_clock_and_sleep(clock):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=None)
            rows = [row async for row in result_set]

        self.assertEqual(rows, [["row-1"], ["row-2"], ["row-3"]])
        self.assertEqual(calls, 2)
        self.assertEqual(len(clock.sleeps), 1)
        # First iterator was cancelled before clearing on retry.
        self.assertTrue(first_iterator.cancelled)

        # After progress resets the retry window, a sustained 3600s outage
        # without further progress still exhausts the retry budget.
        clock = _FakeClock()
        outage_calls = 0

        async def progress_then_sustained_outage(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal outage_calls
            del kwargs
            outage_calls += 1
            if outage_calls == 1:
                clock.advance(7200.0)
                return _AsyncChunkIterator(
                    _make_chunk("row-1", include_metadata=True, resume_token=b"tok-p1"),
                    ServiceUnavailable("outage-1"),
                )
            clock.advance(2000.0)
            raise ServiceUnavailable(f"outage-{outage_calls}")

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=progress_then_sustained_outage
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=42)
        with (
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, r"Timeout of 3600\.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=None)
            _ = [row async for row in result_set]
        self.assertEqual(outage_calls, 3)

    async def test_streaming_cancellation_during_sleep_and_active_stream(self) -> None:
        # Task cancellation while suspended inside retry sleep propagates cleanly.
        sleep_started = asyncio.Event()

        async def blocking_sleep(seconds: float) -> None:
            del seconds
            sleep_started.set()
            await asyncio.Future()

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=ServiceUnavailable("unavailable")
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=35)
        with mock.patch(
            "google.cloud.spanner_v1._async._retry._sleep",
            side_effect=blocking_sleep,
        ):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
            task = asyncio.create_task(result_set.one_or_none())
            await asyncio.wait_for(sleep_started.wait(), timeout=5.0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await asyncio.wait_for(task, timeout=5.0)

        # Task cancellation while awaiting an active stream iterator cancels it.
        stream_waiting = asyncio.Event()

        class _BlockingStreamIterator:
            def __init__(self) -> None:
                self.cancelled = False

            def cancel(self) -> None:
                self.cancelled = True

            def __aiter__(self) -> "_BlockingStreamIterator":
                return self

            async def __anext__(self) -> PartialResultSet:
                stream_waiting.set()
                await asyncio.Future()
                raise StopAsyncIteration

        blocking_iterator = _BlockingStreamIterator()
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(return_value=blocking_iterator)
        snapshot, _ = self._make_snapshot(api, next_nth_request=44)
        result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
        stream_task = asyncio.create_task(result_set.one_or_none())
        await asyncio.wait_for(stream_waiting.wait(), timeout=5.0)
        stream_task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(stream_task, timeout=5.0)
        self.assertTrue(blocking_iterator.cancelled)

    async def test_streaming_terminal_error_clears_buffered_chunks(self) -> None:
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            return_value=_AsyncChunkIterator(
                _make_chunk("buffered-0", include_metadata=True),
                _make_chunk("buffered-1"),
                InvalidArgument("terminal syntax failure"),
            )
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=49)

        caught_exception: Optional[InvalidArgument] = None
        try:
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
            _ = [row async for row in result_set]
        except InvalidArgument as exception:
            caught_exception = exception
            traceback = exception.__traceback__
            restart_frame = None
            while traceback is not None:
                if traceback.tb_frame.f_code.co_name == "_restart_on_unavailable":
                    restart_frame = traceback.tb_frame
                    break
                traceback = traceback.tb_next
            self.assertIsNotNone(restart_frame)
            self.assertEqual(restart_frame.f_locals["item_buffer"], [])
        self.assertIsNotNone(caught_exception)
        self.assertIn("terminal syntax failure", str(caught_exception))

    async def test_streaming_metrics_tracer_records_completion_once_on_retry_and_exhaustion(
        self,
    ) -> None:
        from google.cloud.spanner_v1.metrics.metrics_tracer_factory import (
            MetricsTracerFactory,
        )
        from google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory import (
            SpannerMetricsTracerFactory,
        )

        factory = SpannerMetricsTracerFactory()

        # Case 1: Transient mid-stream failure followed by retry recovery.
        clock = _FakeClock()
        mock_tracer = mock.Mock()
        tracers_during_calls: list[Any] = []
        first_iterator = _AsyncChunkIterator(
            _make_chunk("row-1", include_metadata=True, resume_token=b"tok-1"),
            ServiceUnavailable("transient drop"),
        )
        second_iterator = _AsyncChunkIterator(_make_chunk("row-2", last=True))

        async def recover_on_retry(**kwargs: Any) -> _AsyncChunkIterator:
            del kwargs
            tracers_during_calls.append(
                SpannerMetricsTracerFactory.get_current_tracer()
            )
            if len(tracers_during_calls) == 1:
                return first_iterator
            return second_iterator

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(side_effect=recover_on_retry)
        snapshot, _ = self._make_snapshot(api, next_nth_request=55)

        with (
            mock.patch.object(factory, "enabled", True),
            mock.patch.object(
                MetricsTracerFactory,
                "create_metrics_tracer",
                return_value=mock_tracer,
            ),
            _patch_clock_and_sleep(clock),
        ):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
            rows = []
            async for row in result_set:
                self.assertIsNone(SpannerMetricsTracerFactory.get_current_tracer())
                rows.append(row)

        self.assertEqual(rows, [["row-1"], ["row-2"]])
        self.assertEqual(tracers_during_calls, [mock_tracer, mock_tracer])
        mock_tracer.record_operation_start.assert_called_once()
        mock_tracer.record_operation_completion.assert_called_once()
        self.assertIsNone(SpannerMetricsTracerFactory.get_current_tracer())

        # Case 2: Retry budget exhaustion raises RetryError and completes once.
        clock = _FakeClock()
        exhausted_tracer = mock.Mock()
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=ServiceUnavailable("persistent outage")
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=56)

        with (
            mock.patch.object(factory, "enabled", True),
            mock.patch.object(
                MetricsTracerFactory,
                "create_metrics_tracer",
                return_value=exhausted_tracer,
            ),
            _patch_clock_and_sleep(clock),
            self.assertRaisesRegex(RetryError, "Timeout of 1.0s exceeded"),
        ):
            result_set = await snapshot.execute_sql(
                SQL_QUERY,
                retry=AsyncRetry(initial=0.5, maximum=1.0, multiplier=2.0, timeout=1.0),
                timeout=1.0,
            )
            _ = [row async for row in result_set]

        exhausted_tracer.record_operation_start.assert_called_once()
        exhausted_tracer.record_operation_completion.assert_called_once()
        self.assertIsNone(SpannerMetricsTracerFactory.get_current_tracer())

    async def test_streamed_result_set_buffer_overflow_recovery_and_retry(self) -> None:
        # Case 1: Overflow flushes chunks without resume_token; later resume_token
        # restores safe_to_retry, discards a buffered chunked_value fragment on
        # transient failure, and merges the retried chunked_value cleanly.
        clock = _FakeClock()
        first_iterator = _AsyncChunkIterator(
            _make_chunk("row-0", include_metadata=True),
            _make_chunk("row-1"),
            _make_chunk("row-2"),
            _make_chunk("row-3", resume_token=b"tok-recovered"),
            _make_chunk("discarded-fragment-", chunked_value=True),
            ServiceUnavailable("drop after recovery"),
        )
        second_iterator = _AsyncChunkIterator(
            _make_chunk("part-a-", chunked_value=True),
            _make_chunk("part-b", resume_token=b"tok-final", last=True),
        )
        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=[first_iterator, second_iterator]
        )
        snapshot, _ = self._make_snapshot(api, next_nth_request=60)

        with (
            mock.patch(
                "google.cloud.spanner_v1._async.snapshot._MAX_BUFFERED_CHUNKS",
                2,
            ),
            _patch_clock_and_sleep(clock),
        ):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
            rows = [row async for row in result_set]

        self.assertEqual(
            rows,
            [["row-0"], ["row-1"], ["row-2"], ["row-3"], ["part-a-part-b"]],
        )
        self.assertEqual(api.execute_streaming_sql.call_count, 2)
        self.assertEqual(
            api.execute_streaming_sql.call_args_list[1].kwargs["request"].resume_token,
            b"tok-recovered",
        )
        self.assertEqual(len(clock.sleeps), 1)
        self.assertTrue(first_iterator.cancelled)

    async def test_streaming_retry_does_not_duplicate_end_to_end_tracing_metadata(
        self,
    ) -> None:
        clock = _FakeClock()
        observed_metadata: list[list[tuple[str, str]]] = []
        attempt_count = 0

        async def fake_execute_streaming_sql(**kwargs: Any) -> _AsyncChunkIterator:
            nonlocal attempt_count
            attempt_count += 1
            observed_metadata.append(list(kwargs["metadata"]))
            if attempt_count == 1:
                raise ServiceUnavailable("transient drop")
            return _AsyncChunkIterator(
                _make_chunk("ok", include_metadata=True, last=True)
            )

        api = mock.MagicMock()
        api.execute_streaming_sql = mock.AsyncMock(
            side_effect=fake_execute_streaming_sql
        )
        snapshot, database = self._make_snapshot(api, next_nth_request=62)
        database.observability_options = {"enable_end_to_end_tracing": True}

        with _patch_clock_and_sleep(clock):
            result_set = await snapshot.execute_sql(SQL_QUERY, timeout=60.0)
            rows = [row async for row in result_set]

        self.assertEqual(rows, [["ok"]])
        self.assertEqual(len(observed_metadata), 2)
        for attempt_metadata in observed_metadata:
            e2e_headers = [
                entry
                for entry in attempt_metadata
                if entry[0] == "x-goog-spanner-end-to-end-tracing"
            ]
            self.assertEqual(
                e2e_headers, [("x-goog-spanner-end-to-end-tracing", "true")]
            )


if __name__ == "__main__":
    unittest.main()
