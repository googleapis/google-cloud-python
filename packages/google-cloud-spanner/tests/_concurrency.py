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

"""Deterministic concurrency helpers shared by unit and mockserver tests."""

from __future__ import annotations

import asyncio
import threading


class SignalingLock:
    """Lock wrapper that signals when a second thread enters acquisition."""

    def __init__(self, waiter_entering: threading.Event, on_acquire=None):
        self._lock = threading.Lock()
        self._waiter_entering = waiter_entering
        self._on_acquire = on_acquire
        self.enter_count = 0
        self._count_lock = threading.Lock()

    def __enter__(self):
        with self._count_lock:
            self.enter_count += 1
            is_waiter = self.enter_count > 1
        if is_waiter:
            self._waiter_entering.set()
        self._lock.acquire()
        if self._on_acquire is not None:
            self._on_acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._lock.release()


class SignalingAsyncLock:
    """Async lock wrapper that signals when a second coroutine waits."""

    def __init__(self, waiter_entering: asyncio.Event, on_acquire=None):
        self._lock = asyncio.Lock()
        self._waiter_entering = waiter_entering
        self._on_acquire = on_acquire
        self._enter_count = 0

    async def __aenter__(self):
        self._enter_count += 1
        if self._enter_count > 1:
            self._waiter_entering.set()
        await self._lock.acquire()
        if self._on_acquire is not None:
            await self._on_acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self._lock.release()


def start_worker(target):
    """Run ``target`` on a new thread and return ``(thread, outcome)``.

    ``outcome`` receives ``{"value": result}`` on success or
    ``{"error": error}`` if ``target`` raises.
    """
    outcome = {}

    def run() -> None:
        try:
            outcome["value"] = target()
        except BaseException as error:
            outcome["error"] = error

    thread = threading.Thread(target=run)
    thread.start()
    return thread, outcome


def run_concurrent_threads(
    count: int,
    target,
    *,
    barrier_timeout: float = 5.0,
    join_timeout: float = 5.0,
):
    """Start ``count`` threads behind a barrier and return their results."""
    barrier = threading.Barrier(count)
    results = [None] * count
    errors = []
    errors_lock = threading.Lock()

    def worker(index: int) -> None:
        try:
            barrier.wait(timeout=barrier_timeout)
            results[index] = target(index)
        except BaseException as error:
            with errors_lock:
                errors.append((index, error))

    threads = [threading.Thread(target=worker, args=(index,)) for index in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=join_timeout)
        if thread.is_alive():
            raise TimeoutError("Concurrent worker thread timed out")
    if errors:
        raise AssertionError(f"Concurrent worker errors: {errors}")
    return results
