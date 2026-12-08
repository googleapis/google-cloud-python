# Copyright 2026 Google LLC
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

"""Unit tests for ci/cancel_superseded_builds.py."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest import mock

import cancel_superseded_builds as csb
import pytest


class TestParseTimestamp:
    def test_zulu_nanoseconds(self):
        parsed = csb._parse_timestamp("2026-11-19T17:00:00.123456789Z")
        assert parsed == datetime(2026, 11, 19, 17, 0, 0, 123456, tzinfo=timezone.utc)

    def test_zulu_short_fraction(self):
        parsed = csb._parse_timestamp("2026-11-19T17:00:00.5Z")
        assert parsed == datetime(2026, 11, 19, 17, 0, 0, 500000, tzinfo=timezone.utc)

    def test_explicit_offset(self):
        parsed = csb._parse_timestamp("2026-11-19T17:00:00.123456789-07:00")
        assert parsed.microsecond == 123456
        assert parsed.utcoffset().total_seconds() == -7 * 3600

    def test_naive_fractional_without_timezone(self):
        parsed = csb._parse_timestamp("2026-11-19T17:00:00.123456789")
        assert parsed == datetime(2026, 11, 19, 17, 0, 0, 123456)

    def test_no_fractional_seconds(self):
        parsed = csb._parse_timestamp("2026-11-19T17:00:00Z")
        assert parsed == datetime(2026, 11, 19, 17, 0, 0, tzinfo=timezone.utc)


class TestExtractPrContext:
    def test_valid_pr_build(self):
        build = {
            "buildTriggerId": "trig-1",
            "createTime": "2026-11-19T17:00:00Z",
            "substitutions": {"_PR_NUMBER": "18976", "COMMIT_SHA": "abcdef1234"},
        }
        ctx = csb._extract_pr_context(build)
        assert ctx == (
            "trig-1",
            "18976",
            "abcdef1234",
            datetime(2026, 11, 19, 17, 0, 0, tzinfo=timezone.utc),
        )

    def test_non_pr_build_returns_none(self):
        build = {
            "buildTriggerId": "trig-1",
            "createTime": "2026-11-19T17:00:00Z",
            "substitutions": {"COMMIT_SHA": "abcdef1234"},
        }
        assert csb._extract_pr_context(build) is None


class TestCancelOlderBuilds:
    def test_cancels_older_and_same_timestamp_tiebreak_and_continues_on_error(self):
        my_time = csb._parse_timestamp("2026-11-19T17:05:00Z")
        active = [
            # Older commit on same PR -> cancel (will raise TimeoutError to test loop resilience)
            {
                "id": "build-a",
                "status": "WORKING",
                "createTime": "2026-11-19T17:00:00Z",
                "substitutions": {"_PR_NUMBER": "42", "COMMIT_SHA": "oldsha"},
            },
            # Duplicate same timestamp + smaller ID -> cancel
            {
                "id": "build-b",
                "status": "QUEUED",
                "createTime": "2026-11-19T17:05:00Z",
                "substitutions": {"_PR_NUMBER": "42", "COMMIT_SHA": "samesha"},
            },
            # Current build -> skip
            {
                "id": "build-c",
                "status": "WORKING",
                "createTime": "2026-11-19T17:05:00Z",
                "substitutions": {"_PR_NUMBER": "42", "COMMIT_SHA": "samesha"},
            },
            # Newer build -> do NOT cancel
            {
                "id": "build-d",
                "status": "QUEUED",
                "createTime": "2026-11-19T17:06:00Z",
                "substitutions": {"_PR_NUMBER": "42", "COMMIT_SHA": "newsha"},
            },
            # Different PR -> do NOT cancel
            {
                "id": "build-e",
                "status": "WORKING",
                "createTime": "2026-11-19T16:59:00Z",
                "substitutions": {"_PR_NUMBER": "99", "COMMIT_SHA": "othersha"},
            },
        ]

        cancelled = []

        def fake_cancel(proj, loc, bid, tok):
            cancelled.append(bid)
            if bid == "build-a":
                raise TimeoutError("transient timeout")

        with (
            mock.patch.object(csb, "_list_active_trigger_builds", return_value=active),
            mock.patch.object(csb, "_cancel_build", side_effect=fake_cancel),
        ):
            csb._cancel_older_builds(
                "proj",
                "us-central1",
                "build-c",
                "trig-1",
                "42",
                "samesha",
                my_time,
                "tok",
            )

        assert cancelled == ["build-a", "build-b"]


class TestWatchForNewerBuild:
    def test_self_cancels_when_newer_build_appears(self):
        my_time = csb._parse_timestamp("2026-11-19T17:05:00Z")
        active = [
            {
                "id": "build-newer",
                "status": "QUEUED",
                "createTime": "2026-11-19T17:06:00Z",
                "substitutions": {"_PR_NUMBER": "42", "COMMIT_SHA": "newsha"},
            }
        ]
        with (
            mock.patch.object(csb.time, "sleep"),
            mock.patch.object(csb, "_get_access_token", return_value="tok"),
            mock.patch.object(csb, "_list_active_trigger_builds", return_value=active),
            mock.patch.object(csb, "_cancel_build") as cancel_mock,
        ):
            csb._watch_for_newer_build(
                "proj", "us-central1", "build-me", "trig-1", "42", "oldsha", my_time, 1
            )

        cancel_mock.assert_called_once_with("proj", "us-central1", "build-me", "tok")


class TestMainArgValidation:
    def test_rejects_non_positive_interval(self, monkeypatch):
        monkeypatch.setattr(
            "sys.argv", ["cancel_superseded_builds.py", "--interval", "0"]
        )
        with pytest.raises(SystemExit) as exc_info:
            csb.main()
        assert exc_info.value.code == 2
