# -*- coding: utf-8 -*-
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

import re
from types import SimpleNamespace

import pytest
from google.api_core import client_info as client_info_lib

from google.cloud.storage import _agents

_VALID_TOKEN_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")


def test_detect_ai_agent_none():
    assert _agents.detect_ai_agent() is None


@pytest.mark.parametrize(
    ("env_var", "env_value", "expected"),
    [
        ("AI_AGENT", "custom_agent-1", "custom_agent-1"),
        ("ANTIGRAVITY_AGENT", "1", "antigravity"),
        ("ANTIGRAVITY_AGENT", "true", "antigravity"),
        ("CLAUDECODE", "1", "claude_code"),
        ("CLAUDE_CODE", "true", "claude_code"),
        ("CURSOR_AGENT", "1", "cursor"),
        ("CURSOR_EXTENSION_HOST_ROLE", "agent-exec", "cursor"),
        ("GEMINI_CLI", "1", "gemini_cli"),
        ("CODEX_SANDBOX", "seatbelt", "codex_cli"),
        ("CODEX_CI", "1", "codex_cli"),
        ("CODEX_THREAD_ID", "thread-abc", "codex_cli"),
        ("CLINE_ACTIVE", "true", "cline"),
        ("OPENCODE", "1", "open_code"),
        ("OPENCODE_CLIENT", "cli", "open_code"),
        ("ANDROID_STUDIO_AGENT", "true", "android_studio_agent"),
        ("KIRO_AGENT_PATH", "/usr/local/bin/kiro", "kiro"),
        ("COPILOT_MODEL", "gpt-4o", "github_copilot"),
        ("COPILOT_ALLOW_ALL", "true", "github_copilot"),
        ("AUGMENT_AGENT", "1", "augment"),
    ],
)
def test_detect_ai_agent_known_env_vars(monkeypatch, env_var, env_value, expected):
    monkeypatch.setenv(env_var, env_value)
    detected = _agents.detect_ai_agent()
    assert detected == expected
    assert _VALID_TOKEN_RE.match(detected) is not None


@pytest.mark.parametrize(
    ("env_var", "env_value"),
    [
        ("CURSOR_TRACE_ID", "trace-123"),
        ("COPILOT_GITHUB_TOKEN", "ghu_exampletoken"),
        ("REPL_ID", "repl-xyz"),
    ],
)
def test_detect_ai_agent_ignores_noisy_human_or_ci_env_vars(
    monkeypatch, env_var, env_value
):
    monkeypatch.setenv(env_var, env_value)
    assert _agents.detect_ai_agent() is None


def test_detect_ai_agent_cursor_extension_host_role_mismatch(monkeypatch):
    monkeypatch.setenv("CURSOR_EXTENSION_HOST_ROLE", "other-role")
    assert _agents.detect_ai_agent() is None

    monkeypatch.setenv("GEMINI_CLI", "1")
    assert _agents.detect_ai_agent() == "gemini_cli"


def test_detect_ai_agent_priority_order(monkeypatch):
    monkeypatch.setenv("AUGMENT_AGENT", "1")
    monkeypatch.setenv("GEMINI_CLI", "1")
    assert _agents.detect_ai_agent() == "gemini_cli"

    monkeypatch.setenv("CURSOR_AGENT", "1")
    assert _agents.detect_ai_agent() == "cursor"

    monkeypatch.setenv("CLAUDECODE", "1")
    assert _agents.detect_ai_agent() == "claude_code"

    monkeypatch.setenv("ANTIGRAVITY_AGENT", "1")
    assert _agents.detect_ai_agent() == "antigravity"

    monkeypatch.setenv("AI_AGENT", "override_agent")
    assert _agents.detect_ai_agent() == "override_agent"


@pytest.mark.parametrize(
    "empty_or_falsy",
    ["", "   ", "\t\n", "0", "false", "FALSE", "False", "f", "no", "n", "off", " 0 "],
)
def test_detect_ai_agent_skips_empty_or_falsy_values(monkeypatch, empty_or_falsy):
    monkeypatch.setenv("CLAUDECODE", empty_or_falsy)
    monkeypatch.setenv("GEMINI_CLI", "1")
    assert _agents.detect_ai_agent() == "gemini_cli"


def test_detect_ai_agent_ai_agent_all_invalid_chars_falls_through(monkeypatch):
    monkeypatch.setenv("AI_AGENT", "   !@#$%^&*()   ")
    monkeypatch.setenv("GEMINI_CLI", "1")
    assert _agents.detect_ai_agent() == "gemini_cli"


def test_detect_ai_agent_ai_agent_all_invalid_chars_alone(monkeypatch):
    monkeypatch.setenv("AI_AGENT", "\r\n /;:")
    assert _agents.detect_ai_agent() is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("valid_agent-123", "valid_agent-123"),
        ("my agent/1.0\r\nX-Injected: bad", "myagent10X-Injectedbad"),
        ("a" * 100, "a" * 64),
        ("!!!" + ("b" * 70), "b" * 64),
        ("", None),
        ("   \r\n\t/@!#$%   ", None),
    ],
)
def test_sanitize_agent_name(raw, expected):
    result = _agents.sanitize_agent_name(raw)
    assert result == expected
    if result is not None:
        assert _VALID_TOKEN_RE.match(result) is not None


@pytest.mark.parametrize(
    ("opt_out_var", "opt_out_val"),
    [
        ("GOOGLE_CLOUD_DISABLE_METRICS", "true"),
        ("GOOGLE_CLOUD_DISABLE_METRICS", "TRUE"),
        ("GOOGLE_CLOUD_DISABLE_METRICS", "1"),
        ("GOOGLE_CLOUD_DISABLE_METRICS", "t"),
        ("GOOGLE_CLOUD_DISABLE_METRICS", "yes"),
        ("GOOGLE_CLOUD_DISABLE_METRICS", "y"),
        ("GOOGLE_CLOUD_DISABLE_METRICS", "on"),
        ("CLOUDSDK_CORE_DISABLE_USAGE_REPORTING", "true"),
        ("CLOUDSDK_CORE_DISABLE_USAGE_REPORTING", "True"),
        ("CLOUDSDK_CORE_DISABLE_USAGE_REPORTING", "1"),
    ],
)
def test_detect_ai_agent_respects_telemetry_opt_out(
    monkeypatch, opt_out_var, opt_out_val
):
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("AI_AGENT", "my_agent")
    monkeypatch.setenv(opt_out_var, opt_out_val)
    assert _agents.detect_ai_agent() is None


@pytest.mark.parametrize(
    ("opt_out_var", "opt_out_val"),
    [
        ("GOOGLE_CLOUD_DISABLE_METRICS", "false"),
        ("GOOGLE_CLOUD_DISABLE_METRICS", "0"),
        ("CLOUDSDK_CORE_DISABLE_USAGE_REPORTING", "false"),
        ("CLOUDSDK_CORE_DISABLE_USAGE_REPORTING", "0"),
    ],
)
def test_detect_ai_agent_enabled_when_opt_out_is_false(
    monkeypatch, opt_out_var, opt_out_val
):
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv(opt_out_var, opt_out_val)
    assert _agents.detect_ai_agent() == "claude_code"


def test_append_agent_to_client_info_noop_without_agent():
    info = client_info_lib.ClientInfo(user_agent="gcloud-python/1.0 ")
    _agents.append_agent_to_client_info(info)
    assert info.user_agent == "gcloud-python/1.0 "


def test_append_agent_to_client_info_appends_single_spaced(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info_lib.ClientInfo(user_agent=" gcloud-python/1.0 ")
    _agents.append_agent_to_client_info(info)
    assert info.user_agent == " gcloud-python/1.0 agent-name/claude_code"


def test_append_agent_to_client_info_empty_or_none_user_agent(monkeypatch):
    monkeypatch.setenv("GEMINI_CLI", "1")

    info_none = client_info_lib.ClientInfo(user_agent=None)
    _agents.append_agent_to_client_info(info_none)
    assert info_none.user_agent == "agent-name/gemini_cli"

    info_blank = client_info_lib.ClientInfo(user_agent="   ")
    _agents.append_agent_to_client_info(info_blank)
    assert info_blank.user_agent == "agent-name/gemini_cli"


def test_append_agent_to_client_info_skips_when_already_in_user_agent(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info_lib.ClientInfo(user_agent="my-app/1.0 agent-name/custom")
    _agents.append_agent_to_client_info(info)
    assert info.user_agent == "my-app/1.0 agent-name/custom"


def test_append_agent_to_client_info_respects_token_boundary(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info_lib.ClientInfo(user_agent="my-agent-name/1.0")
    _agents.append_agent_to_client_info(info)
    assert info.user_agent == "my-agent-name/1.0 agent-name/claude_code"


def test_append_agent_to_client_info_skips_when_to_user_agent_has_token(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")

    class CoreClientInfo(client_info_lib.ClientInfo):
        def to_user_agent(self):
            return super().to_user_agent() + " agent-name/claude_code"

    info = CoreClientInfo(user_agent="gcloud-python/1.0 ")
    _agents.append_agent_to_client_info(info)
    assert info.user_agent == "gcloud-python/1.0 "


def test_append_agent_to_client_info_skips_when_agent_explicit(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info_lib.ClientInfo(user_agent="gcloud-python/1.0 ")
    info._agent_explicit = True
    _agents.append_agent_to_client_info(info)
    assert info.user_agent == "gcloud-python/1.0 "


def test_append_agent_to_client_info_without_to_user_agent_method(monkeypatch):
    monkeypatch.setenv("CURSOR_AGENT", "1")
    info = SimpleNamespace(user_agent="custom/1.0")
    _agents.append_agent_to_client_info(info)
    assert info.user_agent == "custom/1.0 agent-name/cursor"
