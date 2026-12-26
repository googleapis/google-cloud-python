# Copyright 2021 Google LLC All rights reserved.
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

import freezegun
import pytest

from google.cloud.firestore_v1 import rate_limiter

# Pick a point in time as the center of our universe for this test run.
# It is okay for this to update every time the tests are run.
fake_now = datetime.datetime.now(tz=datetime.timezone.utc)


def test_rate_limiter_basic():
    """Verifies that if the clock does not advance, the RateLimiter allows 500
    writes before crashing out.
    """
    with freezegun.freeze_time(fake_now):
        # This RateLimiter will never advance.
        ramp = rate_limiter.RateLimiter()
        for _ in range(rate_limiter.default_initial_tokens):
            assert ramp.take_tokens() == 1
        assert ramp.take_tokens() == 0


def test_rate_limiter_with_refill():
    """Verifies that if the clock advances, the RateLimiter allows appropriate
    additional writes.
    """
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter()
        ramp._available_tokens = 0
        assert ramp.take_tokens() == 0
        # Advance the clock 0.1 seconds
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                microseconds=100000,
            )
        )
        for _ in range(round(rate_limiter.default_initial_tokens / 10)):
            assert ramp.take_tokens() == 1
        assert ramp.take_tokens() == 0


def test_rate_limiter_phase_length():
    """Verifies that if the clock advances, the RateLimiter allows appropriate
    additional writes.
    """
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter()
        assert ramp.take_tokens() == 1
        ramp._available_tokens = 0
        assert ramp.take_tokens() == 0

        # Advance the clock 1 phase
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length,
                microseconds=1,
            )
        )
        for _ in range(round(rate_limiter.default_initial_tokens * 3 / 2)):
            assert ramp.take_tokens()

        assert ramp.take_tokens() == 0


def test_rate_limiter_idle_phase_length():
    """Verifies that if the clock advances but nothing happens, the RateLimiter
    doesn't ramp up.
    """
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter()
        ramp._available_tokens = 0
        assert ramp.take_tokens() == 0

        # Advance the clock 1 phase
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length,
                microseconds=1,
            )
        )

        for _ in range(round(rate_limiter.default_initial_tokens)):
            assert ramp.take_tokens() == 1
            assert ramp._maximum_tokens == 500
        assert ramp.take_tokens() == 0


def test_take_batch_size():
    """Verifies that if the clock advances but nothing happens, the RateLimiter
    doesn't ramp up.
    """
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        page_size: int = 20

        ramp = rate_limiter.RateLimiter()
        ramp._available_tokens = 15
        assert ramp.take_tokens(page_size, allow_less=True) == 15

        # Advance the clock 1 phase
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length,
                microseconds=1,
            )
        )
        ramp._check_phase()
        assert ramp._maximum_tokens == 750

        for _ in range(740 // page_size):
            assert ramp.take_tokens(page_size) == page_size
        assert ramp.take_tokens(page_size, allow_less=True) == 10
        assert ramp.take_tokens(page_size, allow_less=True) == 0


def test_phase_progress():
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter()
        assert ramp._phase == 0
        assert ramp._maximum_tokens == 500
        ramp.take_tokens()

        # Advance the clock 1 phase
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length,
                microseconds=1,
            )
        )
        ramp.take_tokens()
        assert ramp._phase == 1
        assert ramp._maximum_tokens == 750

        # Advance the clock another phase
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length * 2,
                microseconds=1,
            )
        )

        ramp.take_tokens()
        assert ramp._phase == 2
        assert ramp._maximum_tokens == 1125

        # Advance the clock another ms and the phase should not advance
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length * 2,
                microseconds=2,
            )
        )

        ramp.take_tokens()
        assert ramp._phase == 2
        assert ramp._maximum_tokens == 1125


def test_global_max_tokens():
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter(
            global_max_tokens=499,
        )
        assert ramp._phase == 0
        assert ramp._maximum_tokens == 499
        ramp.take_tokens()

        # Advance the clock 1 phase
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length,
                microseconds=1,
            )
        )
        ramp.take_tokens()
        assert ramp._phase == 1
        assert ramp._maximum_tokens == 499

        # Advance the clock another phase
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length * 2,
                microseconds=1,
            )
        )

        ramp.take_tokens()
        assert ramp._phase == 2
        assert ramp._maximum_tokens == 499

        # Advance the clock another ms and the phase should not advance
        frozen_datetime.move_to(
            fake_now
            + datetime.timedelta(
                seconds=rate_limiter.default_phase_length * 2,
                microseconds=2,
            )
        )

        ramp.take_tokens()
        assert ramp._phase == 2
        assert ramp._maximum_tokens == 499


def test_utcnow():
    with pytest.warns(
        DeprecationWarning,
        match="google.cloud.firestore_v1.rate_limiter.utcnow",
    ):
        now = rate_limiter.utcnow()
    assert isinstance(now, datetime.datetime)


def test_rate_limiter_check_phase_error():
    """
    calling _check_phase with no _start time raises TypeError
    """
    ramp = rate_limiter.RateLimiter(
        global_max_tokens=499,
    )
    with pytest.raises(TypeError):
        ramp._check_phase()


def test_rate_limiter_refill_error():
    """
    calling _refill with no _last_refill raises TypeError
    """
    ramp = rate_limiter.RateLimiter(
        global_max_tokens=499,
    )
    with pytest.raises(TypeError):
        ramp._refill()


def test_rate_limiter_invalid_initial_tokens():
    with pytest.raises(ValueError, match="initial_tokens"):
        rate_limiter.RateLimiter(initial_tokens=0)
    with pytest.raises(ValueError, match="initial_tokens"):
        rate_limiter.RateLimiter(initial_tokens=-5)


def test_rate_limiter_invalid_global_max_tokens():
    with pytest.raises(ValueError, match="global_max_tokens"):
        rate_limiter.RateLimiter(global_max_tokens=0)
    with pytest.raises(ValueError, match="global_max_tokens"):
        rate_limiter.RateLimiter(global_max_tokens=-1)


def test_rate_limiter_over_24_hours_phase_and_refill():
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter(initial_tokens=100)
        assert ramp.take_tokens(100) == 100
        assert ramp.take_tokens(1) == 0

        # Advance by >24 hours (where timedelta.seconds wraps mod 86400).
        elapsed = datetime.timedelta(days=1, seconds=5)
        frozen_datetime.move_to(fake_now + elapsed)

        assert ramp.take_tokens(150) == 150
        assert (
            ramp._phase
            == int(elapsed.total_seconds()) // rate_limiter.default_phase_length
        )
        assert ramp._maximum_tokens == 150

        # Exact 24-hour boundary (timedelta.seconds == 0, microseconds == 0)
        # must still trigger a full refill.
        assert ramp.take_tokens(1) == 0
        frozen_datetime.move_to(fake_now + elapsed + datetime.timedelta(days=1))
        assert ramp.take_tokens(150) == 150


def test_rate_limiter_uses_monotonic_ns_clock(monkeypatch):
    """RateLimiter uses time.monotonic_ns() (immune to wall-clock jumps),
    handles timestamp 0, accumulates sub-microsecond nanosecond remainders,
    and advances phases at the exact nanosecond boundary."""
    now_ns = {"value": 0}
    monkeypatch.setattr(rate_limiter.time, "monotonic_ns", lambda: now_ns["value"])

    ramp = rate_limiter.RateLimiter(initial_tokens=1_000_000)
    assert ramp.take_tokens(1_000_000) == 1_000_000
    assert ramp._start == 0
    assert ramp._last_refill == 0
    assert ramp.take_tokens(1) == 0

    # At 1,000,000 ops/s (1 token per 1,000 ns), two +500 ns sub-microsecond
    # steps accumulate to 0 then 1 token via exact nanosecond remainder tracking.
    now_ns["value"] += 500
    assert ramp.take_tokens(1) == 0
    now_ns["value"] += 500
    assert ramp.take_tokens(1) == 1
    assert ramp.take_tokens(1) == 0

    # 1 ns before the phase boundary stays in phase 0 (no ramp-up).
    phase1_boundary_ns = (
        rate_limiter.default_phase_length * rate_limiter.nanoseconds_per_second
    )
    now_ns["value"] = phase1_boundary_ns - 1
    assert ramp.take_tokens(1_000_000) == 1_000_000
    assert ramp._phase == 0
    assert ramp._maximum_tokens == 1_000_000
    assert ramp.take_tokens(1) == 0

    # +1 ns crosses the exact phase boundary into phase 1 (ramps up 1M -> 1.5M).
    now_ns["value"] = phase1_boundary_ns
    assert ramp.take_tokens(1) == 0
    assert ramp._phase == 1
    assert ramp._maximum_tokens == 1_500_000

    # Advancing 1 full second refills to the ramped-up capacity.
    now_ns["value"] += rate_limiter.nanoseconds_per_second
    assert ramp.take_tokens(1_500_000) == 1_500_000


def test_rate_limiter_exact_remainder_non_divisor_and_high_rates():
    # Non-divisor low rate (3 ops/s): 10 polls of 100ms = 1.0s -> exact 3 tokens.
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter(initial_tokens=3, global_max_tokens=3)
        assert ramp.take_tokens(3) == 3
        granted = 0
        for step in range(1, 11):
            frozen_datetime.move_to(
                fake_now + datetime.timedelta(milliseconds=100 * step)
            )
            granted += ramp.take_tokens(3, allow_less=True)
        assert granted == 3

    # Non-divisor high rate (600,000 ops/s): 10 polls of 1us -> exact 6 tokens.
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter(
            initial_tokens=600_000, global_max_tokens=600_000
        )
        assert ramp.take_tokens(600_000) == 600_000
        granted = 0
        for step in range(1, 11):
            frozen_datetime.move_to(fake_now + datetime.timedelta(microseconds=step))
            granted += ramp.take_tokens(600_000, allow_less=True)
        assert granted == 6

    # Rate > 1,000,000 ops/s (1,500,000 ops/s): 10 polls of 1us -> exact 15 tokens,
    # and no unlimited refill when polling repeatedly at the same timestamp.
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter(
            initial_tokens=1_500_000, global_max_tokens=1_500_000
        )
        assert ramp.take_tokens(1_500_000) == 1_500_000
        granted = 0
        for step in range(1, 11):
            frozen_datetime.move_to(fake_now + datetime.timedelta(microseconds=step))
            granted += ramp.take_tokens(1_500_000, allow_less=True)
        assert granted == 15
        assert ramp.take_tokens(1) == 0


def test_rate_limiter_low_rate_frequent_polling_refills():
    """Frequent sub-token polls (e.g. every 10ms at 5 ops/s) must accumulate
    elapsed time instead of resetting _last_refill to zero new tokens."""
    with freezegun.freeze_time(fake_now) as frozen_datetime:
        ramp = rate_limiter.RateLimiter(initial_tokens=5, global_max_tokens=5)
        assert ramp.take_tokens(5) == 5
        assert ramp.take_tokens(1) == 0

        # Poll every 10ms for 190ms: still < 1 token (200ms per token at 5/s).
        for step in range(1, 20):
            frozen_datetime.move_to(
                fake_now + datetime.timedelta(milliseconds=10 * step)
            )
            assert ramp.take_tokens(1) == 0

        # At 200ms, 1 token becomes available.
        frozen_datetime.move_to(fake_now + datetime.timedelta(milliseconds=200))
        assert ramp.take_tokens(1) == 1
        assert ramp.take_tokens(1) == 0

        # Refilling when close to maximum clamps to _maximum_tokens and sets _last_refill=now.
        ramp._available_tokens = 4
        frozen_datetime.move_to(fake_now + datetime.timedelta(milliseconds=600))
        assert ramp.take_tokens(5) == 5
