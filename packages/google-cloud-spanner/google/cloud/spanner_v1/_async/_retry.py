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

"""Centralized RPC retry helpers for Cloud Spanner."""

__CROSS_SYNC_OUTPUT__ = "google.cloud.spanner_v1._retry"

import copy
import functools
import inspect
import math
import time
from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import Any, Callable, List, NoReturn, Optional, Tuple, TypeVar

from google.api_core import gapic_v1
from google.api_core.exceptions import (
    InternalServerError,
    ResourceExhausted,
    RetryError,
    ServiceUnavailable,
)
from google.api_core.retry import AsyncRetry, exponential_sleep_generator
from google.api_core.retry.retry_base import _BaseRetry
from google.api_core.timeout import TimeToDeadlineTimeout

from google.cloud.aio._cross_sync import CrossSync
from google.cloud.spanner_v1._helpers import _RETRYABLE_INTERNAL_ERROR_MESSAGES
from google.cloud.spanner_v1._helpers import (
    _extract_server_retry_delay as _extract_helpers_server_retry_delay,
)

ResponseT = TypeVar("ResponseT")
Metadata = Optional[List[Tuple[str, str]]]

if CrossSync.is_async:
    from typing import Awaitable

    UnaryRpcCallable = Callable[[Metadata, Optional[float]], Awaitable[ResponseT]]
else:  # pragma: NO COVER
    # Only used by CrossSync when generating sync _retry.py; never runs here
    # because CrossSync.is_async is always True in _async/_retry.py.
    UnaryRpcCallable = Callable[[Metadata, Optional[float]], ResponseT]

_UNSET = object()

# Default streaming retry parameters aligned with the Spanner service config
# (initial=0.25s, multiplier=1.3, maximum=32.0s, timeout=3600.0s).
_DEFAULT_STREAMING_RETRY_INITIAL = 0.25
_DEFAULT_STREAMING_RETRY_MAXIMUM = 32.0
_DEFAULT_STREAMING_RETRY_MULTIPLIER = 1.3
_DEFAULT_STREAMING_RETRY_TIMEOUT = 3600.0


def _validate_sync_callable(value: Any, name: str) -> None:
    """Validate that ``value`` is a synchronous callable."""
    if not callable(value):
        raise TypeError(
            f"{name} must be a synchronous callable; got {type(value).__name__}"
        )
    target = value
    while isinstance(target, functools.partial):
        target = target.func
    if inspect.iscoroutinefunction(target) or (
        not isinstance(target, type)
        and inspect.iscoroutinefunction(getattr(target, "__call__", None))
    ):
        raise TypeError(
            f"{name} must be a synchronous function, not an async def coroutine "
            "function."
        )


def _validate_timeout_seconds(value: Any, name: str = "timeout") -> float:
    """Validate and coerce a finite non-negative timeout in seconds."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a numeric value; got {type(value).__name__}")
    timeout_seconds = float(value)
    if not math.isfinite(timeout_seconds) or timeout_seconds < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number")
    return timeout_seconds


def _normalize_timeout_policy(timeout: Any) -> Any:
    """Normalize ``timeout`` into ``None``, a ``TimeToDeadlineTimeout``, or callable."""
    if timeout is None or timeout is False:
        return None
    if isinstance(timeout, (int, float)) and not isinstance(timeout, bool):
        return TimeToDeadlineTimeout(timeout=_validate_timeout_seconds(timeout))
    if not callable(timeout):
        raise TypeError(
            "timeout must be a float, timeout callable, None, or False; "
            f"got {type(timeout).__name__}"
        )
    return timeout


def _normalize_streaming_timeout(timeout: Any) -> Any:
    """Normalize a streaming timeout into ``None``, numeric ``float``, or callable.

    Numeric timeouts and :class:`~google.api_core.timeout.TimeToDeadlineTimeout`
    are stored as a validated ``float`` (or ``None``) so
    :class:`StreamingRetryController` tracks monotonic remaining deadlines
    directly—intentionally using ``time.monotonic()`` rather than
    ``TimeToDeadlineTimeout``'s wall-clock ``_clock`` to avoid wall-clock jumps,
    sub-second deadline resets, and a throwaway decorator allocation per query.
    """
    if timeout is None or timeout is False:
        return None
    if isinstance(timeout, (int, float)) and not isinstance(timeout, bool):
        return _validate_timeout_seconds(timeout)
    if isinstance(timeout, TimeToDeadlineTimeout):
        return (
            _validate_timeout_seconds(timeout._timeout)
            if timeout._timeout is not None
            else None
        )
    if not callable(timeout):
        raise TypeError(
            "timeout must be a float, timeout callable, None, or False; "
            f"got {type(timeout).__name__}"
        )
    return timeout


def _extract_server_retry_delay(exception: Any) -> Optional[float]:
    """Extract a strictly positive server-supplied retry delay in seconds."""
    return _extract_helpers_server_retry_delay(exception, require_positive=True)


@CrossSync.convert
async def _sleep(seconds: float) -> None:
    """Sleep for ``seconds`` between retry attempts."""
    await CrossSync.sleep(seconds)


def _is_retryable_internal_error(exception: BaseException) -> bool:
    """Return True if ``exception`` is a transient Spanner InternalServerError."""
    if not isinstance(exception, InternalServerError):
        return False
    message = getattr(exception, "message", None)
    if not isinstance(message, str) or not message:
        message = str(exception)
    return any(
        retryable_message in message
        for retryable_message in _RETRYABLE_INTERNAL_ERROR_MESSAGES
    )


def _is_retryable_unary_error(exception: BaseException) -> bool:
    """Predicate matching Spanner unary RPC errors eligible for retry."""
    return isinstance(
        exception, (ServiceUnavailable, ResourceExhausted)
    ) or _is_retryable_internal_error(exception)


def _is_retryable_streaming_error(exception: BaseException) -> bool:
    """Predicate matching Spanner streaming RPC errors eligible for retry.

    ``ResourceExhausted`` is only retried when the server provides a positive
    ``RetryInfo`` delay, so deterministic limit errors (such as oversized rows
    or query memory limits) fail immediately instead of retrying.
    """
    if isinstance(exception, ServiceUnavailable) or _is_retryable_internal_error(
        exception
    ):
        return True
    if isinstance(exception, ResourceExhausted):
        return _extract_server_retry_delay(exception) is not None
    return False


def _extend_retry_predicate(
    existing_predicate: Optional[Callable[[Exception], bool]],
) -> Callable[[Exception], bool]:
    """Extend a GAPIC retry predicate with Spanner transient RPC errors."""
    if existing_predicate is None or existing_predicate is _is_retryable_unary_error:
        return _is_retryable_unary_error

    def predicate(exception: Exception) -> bool:
        return bool(existing_predicate(exception)) or _is_retryable_unary_error(
            exception
        )

    return predicate


def _get_callable_wrapper(api: Any, method_name: str) -> Any:
    """Return the GAPIC wrapped callable for ``method_name``, if available."""
    transport = getattr(api, "transport", None)
    wrapped_methods = getattr(transport, "_wrapped_methods", None)
    if not isinstance(wrapped_methods, dict):
        return None
    transport_method = getattr(transport, method_name, None)
    if transport_method is None:
        return None
    try:
        return wrapped_methods.get(transport_method)
    except TypeError:
        return None


def resolve_unary_retry(
    api: Any,
    method_name: str,
    retry: Any,
) -> Optional[_BaseRetry]:
    """Resolve the effective unary retry policy for a Spanner RPC call.

    When ``retry`` is :data:`google.api_core.gapic_v1.method.DEFAULT`, this
    resolves the transport's wrapped method retry policy (preserving its
    method-specific timeout, backoff configuration, and existing retryable
    error predicate) while extending its predicate to include transient
    Spanner errors. If no wrapped transport method is available (for example,
    in unit tests with mock clients), a default ``AsyncRetry`` instance with
    Spanner's transient error predicate is returned.

    Args:
        api: GAPIC client instance providing ``transport._wrapped_methods``.
        method_name: Transport method name (for example, ``"commit"``).
        retry: Explicit retry object, ``None``, ``False``, or
            ``gapic_v1.method.DEFAULT``.

    Returns:
        Effective retry policy, or ``None`` if retries are disabled.
    """
    if retry is None or retry is False:
        return None
    if retry is not gapic_v1.method.DEFAULT:
        return retry

    callable_wrapper = _get_callable_wrapper(api, method_name)
    if callable_wrapper is not None:
        gapic_retry = getattr(callable_wrapper, "_retry", _UNSET)
        if gapic_retry is None or gapic_retry is False:
            return None
        if isinstance(gapic_retry, _BaseRetry):
            existing_predicate = getattr(gapic_retry, "_predicate", None)
            return gapic_retry.with_predicate(
                _extend_retry_predicate(existing_predicate)
            )

    return AsyncRetry(predicate=_is_retryable_unary_error)


def resolve_unary_timeout(
    api: Any,
    method_name: str,
    timeout: Any,
) -> Any:
    """Resolve the effective unary timeout policy for a Spanner RPC call.

    When ``timeout`` is :data:`google.api_core.gapic_v1.method.DEFAULT`, this
    resolves the transport wrapped method's default timeout and converts numeric
    timeouts into a single :class:`google.api_core.timeout.TimeToDeadlineTimeout`
    so the deadline shrinks across retry attempts rather than resetting per call.

    Args:
        api: GAPIC client instance providing ``transport._wrapped_methods``.
        method_name: Transport method name (for example, ``"commit"``).
        timeout: Explicit timeout object/seconds, ``None``, ``False``, or
            ``gapic_v1.method.DEFAULT``.

    Returns:
        Effective timeout decorator, or ``None`` if no timeout applies.
    """
    if timeout is gapic_v1.method.DEFAULT:
        callable_wrapper = _get_callable_wrapper(api, method_name)
        if callable_wrapper is None:
            return None
        timeout = getattr(callable_wrapper, "_timeout", None)
    return _normalize_timeout_policy(timeout)


@CrossSync.convert
async def execute_unary_with_retry(
    database: Any,
    rpc_call: UnaryRpcCallable[ResponseT],
    metadata: Metadata = None,
    span: Any = None,
    retry_policy: Optional[_BaseRetry] = None,
    on_retry: Optional[Callable[[int, Exception], Any]] = None,
    timeout_policy: Any = None,
) -> ResponseT:
    """Execute a unary RPC with retries and per-attempt request IDs.

    Runs ``rpc_call`` and retries transient failures according to
    ``retry_policy``. Every try shares the same request number while increasing
    the attempt number (1, 2, ...) so request-ID headers and error messages
    record which attempt failed.

    Inside ``rpc_call``, pass ``retry=None`` and ``timeout=call_timeout`` to
    the generated API method so GAPIC does not run a hidden retry loop or reset
    ``TimeToDeadlineTimeout`` on every attempt.

    Args:
        database: Database object providing request-ID numbering
            (``_next_nth_request``) and error augmentation
            (``with_error_augmentation``).
        rpc_call: Function that takes ``(call_metadata, call_timeout)`` and
            calls the RPC (passing ``retry=None`` and ``timeout=call_timeout``
            to the generated API method).
        metadata: Optional initial gRPC metadata pairs.
        span: Optional OpenTelemetry span associated with the request.
        retry_policy: Retry policy controlling delays and which errors are
            retried, or ``None`` / ``False`` to run once without retrying.
        on_retry: Optional callback called with ``(attempt, exception)``
            whenever a failed attempt matches ``retry_policy`` (before the
            timeout check). Must be a regular ``def`` function (not
            ``async def``), because the underlying retry helper calls it
            directly without ``await``.
        timeout_policy: Optional timeout decorator (or numeric timeout in
            seconds) resolved via :func:`resolve_unary_timeout` and applied once
            across all attempts, or ``None`` / ``False`` for no timeout.

    Returns:
        The return value of ``rpc_call``.

    Raises:
        TypeError: If ``on_retry`` is an ``async def`` coroutine function.
    """
    if on_retry is not None:
        _validate_sync_callable(on_retry, "on_retry")

    nth_request = getattr(database, "_next_nth_request", 0)
    attempt = 0

    async def target(timeout: Optional[float] = None) -> ResponseT:
        nonlocal attempt
        attempt += 1
        call_metadata, error_augmenter = database.with_error_augmentation(
            nth_request, attempt, metadata, span
        )
        with error_augmenter:
            return await rpc_call(call_metadata, timeout)

    normalized_timeout = _normalize_timeout_policy(timeout_policy)
    if normalized_timeout is None:
        call_target = target
    else:
        call_target = normalized_timeout(target)

    if retry_policy is None or retry_policy is False:
        return await call_target()

    if on_retry is None:
        return await retry_policy(call_target)()

    existing_on_error = getattr(retry_policy, "_on_error", None)

    def handle_retry_error(exception: Exception) -> None:
        on_retry(attempt, exception)
        if existing_on_error is not None:
            existing_on_error(exception)

    if existing_on_error is None:
        return await retry_policy(call_target, on_error=handle_retry_error)()

    # Calling retry_policy(..., on_error=...) ignores the argument if
    # retry_policy was created with its own on_error callback. Shallow-copy
    # with handle_retry_error so both on_retry and existing_on_error run.
    updated_retry = copy.copy(retry_policy)
    updated_retry._on_error = handle_retry_error
    return await updated_retry(call_target)()


@CrossSync.convert
async def execute_unary_rpc(
    database: Any,
    api: Any,
    method_name: str,
    request: Any,
    *,
    metadata: Metadata = None,
    span: Any = None,
    retry: Any = gapic_v1.method.DEFAULT,
    timeout: Any = gapic_v1.method.DEFAULT,
) -> Any:
    """Resolve retry and timeout defaults and execute a unary Spanner RPC.

    Resolves ``retry`` and ``timeout`` via :func:`resolve_unary_retry` and
    :func:`resolve_unary_timeout`, invokes ``getattr(api, method_name)`` with
    ``retry=None`` so the generated client does not run a duplicate retry loop,
    and delegates execution to :func:`execute_unary_with_retry`.
    """
    retry_policy = resolve_unary_retry(api, method_name, retry)
    timeout_policy = resolve_unary_timeout(api, method_name, timeout)
    rpc_method = getattr(api, method_name)

    async def unary_rpc(
        call_metadata: Metadata,
        call_timeout: Optional[float],
    ) -> Any:
        return await rpc_method(
            request=request,
            metadata=call_metadata,
            retry=None,
            timeout=call_timeout,
        )

    return await execute_unary_with_retry(
        database,
        unary_rpc,
        metadata=metadata,
        span=span,
        retry_policy=retry_policy,
        timeout_policy=timeout_policy,
    )


@dataclass(frozen=True, slots=True)
class _StreamingRetryConfig:
    """Resolved retry policy configuration for a streaming RPC."""

    predicate: Callable[[Exception], bool]
    initial: float
    maximum: float
    multiplier: float
    timeout: Optional[float]
    on_error: Optional[Callable[[Exception], Any]]


_DEFAULT_STREAMING_RETRY_CONFIG = _StreamingRetryConfig(
    predicate=_is_retryable_streaming_error,
    initial=_DEFAULT_STREAMING_RETRY_INITIAL,
    maximum=_DEFAULT_STREAMING_RETRY_MAXIMUM,
    multiplier=_DEFAULT_STREAMING_RETRY_MULTIPLIER,
    timeout=_DEFAULT_STREAMING_RETRY_TIMEOUT,
    on_error=None,
)


def _resolve_streaming_retry_config(
    retry: Any,
    overall_timeout: Optional[float],
) -> Optional[_StreamingRetryConfig]:
    """Resolve streaming retry parameters, or ``None`` if retries are disabled."""
    if retry is None or retry is False:
        return None
    if isinstance(retry, _StreamingRetryConfig):
        return retry
    if retry is gapic_v1.method.DEFAULT:
        if (
            overall_timeout is None
            or overall_timeout == _DEFAULT_STREAMING_RETRY_TIMEOUT
        ):
            return _DEFAULT_STREAMING_RETRY_CONFIG
        return replace(_DEFAULT_STREAMING_RETRY_CONFIG, timeout=overall_timeout)
    if not isinstance(retry, _BaseRetry):
        raise TypeError(
            "retry must be a Retry policy, None, False, or DEFAULT; "
            f"got {type(retry).__name__}"
        )

    raw_predicate = getattr(retry, "_predicate", None)
    if raw_predicate is not None:
        _validate_sync_callable(raw_predicate, "predicate")
    predicate = (
        raw_predicate if raw_predicate is not None else _is_retryable_streaming_error
    )
    on_error = getattr(retry, "_on_error", None)
    if on_error is not None:
        _validate_sync_callable(on_error, "on_error")
    explicit_timeout = getattr(retry, "timeout", None)
    retry_timeout = (
        _validate_timeout_seconds(explicit_timeout, name="retry.timeout")
        if explicit_timeout is not None
        else overall_timeout
    )
    return _StreamingRetryConfig(
        predicate=predicate,
        initial=getattr(retry, "_initial", _DEFAULT_STREAMING_RETRY_INITIAL),
        maximum=getattr(retry, "_maximum", _DEFAULT_STREAMING_RETRY_MAXIMUM),
        multiplier=getattr(retry, "_multiplier", _DEFAULT_STREAMING_RETRY_MULTIPLIER),
        timeout=retry_timeout,
        on_error=on_error,
    )


def resolve_streaming_retry_and_timeout(
    api: Any,
    method_name: str,
    retry: Any,
    timeout: Any,
) -> Tuple[Optional[_StreamingRetryConfig], Any]:
    """Resolve and eagerly validate streaming retry and timeout policies."""
    raw_timeout = timeout
    if raw_timeout is gapic_v1.method.DEFAULT:
        callable_wrapper = _get_callable_wrapper(api, method_name)
        if callable_wrapper is None:
            # Leave timeout unset when the API does not expose GAPIC wrapped
            # methods (for example, proxy clients or mock test doubles) so we
            # do not override the underlying client's default timeout with None.
            return _resolve_streaming_retry_config(retry, None), _UNSET
        raw_timeout = getattr(callable_wrapper, "_timeout", None)
    timeout_policy = _normalize_streaming_timeout(raw_timeout)
    overall_timeout = timeout_policy if isinstance(timeout_policy, float) else None
    retry_config = _resolve_streaming_retry_config(retry, overall_timeout)
    return retry_config, timeout_policy


@CrossSync.convert_class
class StreamingRetryController:
    """Manages retry backoff, deadlines, and shrinking timeouts for streaming RPCs."""

    __slots__ = (
        "_method",
        "_pass_timeout",
        "_overall_timeout",
        "_wrapped_timeout_method",
        "_config",
        "_last_error",
        "_sleep_iterator",
        "_overall_deadline",
        "_retry_deadline",
    )

    def __init__(
        self,
        method: Callable[..., Any],
        retry: Any = gapic_v1.method.DEFAULT,
        timeout: Any = _UNSET,
    ) -> None:
        self._method = method
        self._pass_timeout = timeout is not _UNSET
        timeout_policy = (
            _normalize_streaming_timeout(timeout) if self._pass_timeout else None
        )

        if isinstance(timeout_policy, float):
            self._overall_timeout: Optional[float] = timeout_policy
            self._wrapped_timeout_method: Optional[Callable[..., Any]] = None
        elif timeout_policy is not None:
            self._overall_timeout = None
            self._wrapped_timeout_method = timeout_policy(method)
        else:
            self._overall_timeout = None
            self._wrapped_timeout_method = None

        self._config = _resolve_streaming_retry_config(retry, self._overall_timeout)
        self._last_error: Optional[Exception] = None
        # Allocated lazily on the first non-RetryInfo failure so happy-path
        # queries incur zero backoff generator overhead.
        self._sleep_iterator: Optional[Iterator[float]] = None

        self._overall_deadline = (
            time.monotonic() + self._overall_timeout
            if self._overall_timeout is not None
            else None
        )
        # Anchored lazily on the first failure of each consecutive-failure
        # streak (both before and after the first resume_token), while
        # _overall_deadline stays fixed from stream start.
        self._retry_deadline: Optional[float] = None

    def _new_sleep_iterator(self) -> Iterator[float]:
        assert self._config is not None
        return iter(
            exponential_sleep_generator(
                self._config.initial,
                self._config.maximum,
                multiplier=self._config.multiplier,
            )
        )

    def _effective_deadline_and_timeout(
        self,
    ) -> Tuple[Optional[float], Optional[float]]:
        """Return ``(deadline, timeout_seconds)`` for the tightest active budget."""
        retry_timeout = self._config.timeout if self._config is not None else None
        if self._overall_deadline is None:
            return self._retry_deadline, retry_timeout
        if self._retry_deadline is None:
            return self._overall_deadline, self._overall_timeout
        if self._retry_deadline <= self._overall_deadline:
            return self._retry_deadline, retry_timeout
        return self._overall_deadline, self._overall_timeout

    def _raise_timeout_error(self, timeout_seconds: Optional[float]) -> NoReturn:
        timeout_label = (
            f"of {timeout_seconds:0.1f}s " if timeout_seconds is not None else ""
        )
        raise RetryError(
            f"Timeout {timeout_label}exceeded", self._last_error
        ) from self._last_error

    def next_attempt_timeout(self, attempt: int) -> Optional[float]:
        """Return the per-attempt timeout, raising RetryError if expired."""
        if attempt == 1:
            return self._overall_timeout

        deadline, timeout_seconds = self._effective_deadline_and_timeout()
        if deadline is not None:
            now = time.monotonic()
            if now >= deadline:
                self._raise_timeout_error(timeout_seconds)
            # Only _overall_deadline maps to a gRPC per-attempt timeout.
            # _retry_deadline bounds how long to keep retrying failures, so we
            # must not pass it as a gRPC deadline on retry attempts (which
            # would cut off healthy long-running streams when timeout=None or
            # override a custom timeout decorator).
            if self._overall_deadline is not None:
                return self._overall_deadline - now
        return None

    @CrossSync.convert
    async def open_stream(
        self,
        request: Any,
        metadata: Metadata,
        call_timeout: Optional[float],
    ) -> Any:
        """Invoke the streaming RPC with the configured timeout behavior."""
        if self._overall_timeout is not None:
            return await CrossSync.run_if_async(
                self._method,
                request=request,
                metadata=metadata,
                timeout=call_timeout,
            )
        if self._wrapped_timeout_method is not None:
            return await CrossSync.run_if_async(
                self._wrapped_timeout_method,
                request=request,
                metadata=metadata,
            )
        if self._pass_timeout:
            return await CrossSync.run_if_async(
                self._method,
                request=request,
                metadata=metadata,
                timeout=None,
            )
        return await CrossSync.run_if_async(
            self._method,
            request=request,
            metadata=metadata,
        )

    def record_progress(self) -> None:
        """Reset consecutive-failure backoff and retry window after progress."""
        if self._config is None:
            return
        self._last_error = None
        self._sleep_iterator = None
        # Clear _retry_deadline lazily (zero clock calls on the hot path) so a
        # future failure streak gets a fresh consecutive-failure budget while
        # _overall_deadline remains anchored to stream start.
        self._retry_deadline = None

    def next_retry_delay(
        self,
        exception: Exception,
        safe_to_retry: bool,
    ) -> float:
        """Validate retryability and return backoff sleep duration, or raise."""
        if (
            self._config is None
            or not safe_to_retry
            or not self._config.predicate(exception)
        ):
            raise exception

        self._last_error = exception
        if self._config.on_error is not None:
            self._config.on_error(exception)

        now = time.monotonic()
        if self._config.timeout is not None and self._retry_deadline is None:
            self._retry_deadline = now + self._config.timeout

        server_retry_delay = _extract_server_retry_delay(exception)
        if server_retry_delay is not None:
            sleep_seconds = max(0.0, min(server_retry_delay, self._config.maximum))
        else:
            if self._sleep_iterator is None:
                self._sleep_iterator = self._new_sleep_iterator()
            sleep_seconds = max(0.0, next(self._sleep_iterator))

        deadline, timeout_seconds = self._effective_deadline_and_timeout()
        if deadline is not None and (
            now >= deadline or now + sleep_seconds >= deadline
        ):
            self._raise_timeout_error(timeout_seconds)

        return sleep_seconds

    @CrossSync.convert
    async def sleep(self, seconds: float) -> None:
        """Sleep for ``seconds`` before the next streaming retry attempt."""
        await _sleep(seconds)
