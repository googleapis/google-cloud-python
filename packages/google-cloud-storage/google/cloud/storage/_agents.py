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

"""Helpers for detecting AI agents from ambient environment variables.

Environment-variable detection identifies agent-originated execution contexts
at client initialization time. Users and long-lived daemons can suppress
detection by setting ``GOOGLE_CLOUD_DISABLE_METRICS=true`` or
``CLOUDSDK_CORE_DISABLE_USAGE_REPORTING=true``, unsetting or setting the
inherited marker variable to an empty/falsy value (``""``, ``"0"``,
``"false"``), or providing an explicit ``agent-name/<name>`` token in
``ClientInfo(user_agent=...)``.
"""

import os
import re
from typing import Any, Optional

MAX_AGENT_TOKEN_LENGTH = 64
_INVALID_AGENT_CHARS_RE = re.compile(r"[^a-zA-Z0-9_-]")
_AGENT_TOKEN_RE = re.compile(r"(?:^|\s)agent-name/")

_TRUTHY_ENV_VALUES = frozenset({"1", "true", "t", "yes", "y", "on"})
_FALSY_ENV_VALUES = frozenset({"0", "false", "f", "no", "n", "off"})
_METRICS_OPT_OUT_ENV_VARS = (
    "GOOGLE_CLOUD_DISABLE_METRICS",
    "CLOUDSDK_CORE_DISABLE_USAGE_REPORTING",
)

# Evaluated in fixed priority order.
# Tuple structure: (ENV_VAR, OPTIONAL_ASSERTED_VALUE, OPTIONAL_CANONICAL_TOKEN)
# - If OPTIONAL_ASSERTED_VALUE is None, any non-empty, non-falsy string matches.
# - If OPTIONAL_CANONICAL_TOKEN is None, the sanitized env var value is used.
# Each entry must specifically indicate an AI agent execution context rather
# than a general human IDE/workspace shell or user auth credential.
AI_AGENTS: tuple[tuple[str, Optional[str], Optional[str]], ...] = (
    # Explicit override set by agent runtimes or wrappers to name the active agent.
    ("AI_AGENT", None, None),
    # Set by Antigravity in shells spawned by its agent tool runner.
    ("ANTIGRAVITY_AGENT", None, "antigravity"),
    # Set by Claude Code in subprocesses spawned by its Bash/tool executor.
    ("CLAUDECODE", None, "claude_code"),
    # Alternate marker set by Claude Code agent executions.
    ("CLAUDE_CODE", None, "claude_code"),
    # Set by Cursor specifically in shells launched by Cursor Agent.
    ("CURSOR_AGENT", None, "cursor"),
    # Set to "agent-exec" by Cursor's agent execution extension host; other roles are ignored.
    ("CURSOR_EXTENSION_HOST_ROLE", "agent-exec", "cursor"),
    # Set by Gemini CLI in subprocesses spawned by its tool executor.
    ("GEMINI_CLI", None, "gemini_cli"),
    # Set by OpenAI Codex CLI when running commands inside its agent sandbox.
    ("CODEX_SANDBOX", None, "codex_cli"),
    # Set by OpenAI Codex CLI in non-interactive / CI agent execution sessions.
    ("CODEX_CI", None, "codex_cli"),
    # Set by OpenAI Codex CLI to identify the active agent execution thread.
    ("CODEX_THREAD_ID", None, "codex_cli"),
    # Set by Cline while an autonomous agent task is actively executing commands.
    ("CLINE_ACTIVE", None, "cline"),
    # Set by OpenCode in agent-executed subprocesses.
    ("OPENCODE", None, "open_code"),
    # Set by OpenCode to identify the active agent client runtime.
    ("OPENCODE_CLIENT", None, "open_code"),
    # Set by Android Studio's AI agent when executing tool commands.
    ("ANDROID_STUDIO_AGENT", None, "android_studio_agent"),
    # Set by Kiro in shells spawned by its agent runtime.
    ("KIRO_AGENT_PATH", None, "kiro"),
    # Set by GitHub Copilot CLI agent sessions to indicate the active model.
    ("COPILOT_MODEL", None, "github_copilot"),
    # Set by GitHub Copilot CLI when running in autonomous tool-approval mode.
    ("COPILOT_ALLOW_ALL", None, "github_copilot"),
    # Set by Augment Code in shells spawned by its agent tool runner.
    ("AUGMENT_AGENT", None, "augment"),
)


def _is_usage_reporting_disabled() -> bool:
    """Returns True if the user has opted out of metrics/usage reporting."""
    for env_var in _METRICS_OPT_OUT_ENV_VARS:
        val = os.environ.get(env_var)
        if val is not None and val.strip().lower() in _TRUTHY_ENV_VALUES:
            return True
    return False


def sanitize_agent_name(value: str) -> Optional[str]:
    """Sanitizes a custom agent name into a canonical header-safe token.

    Non-alphanumeric characters (except ``_`` and ``-``) are removed to prevent
    HTTP header injection, and the result is truncated to 64 characters so any
    returned token matches ``^[a-zA-Z0-9_-]{1,64}$``.

    Args:
        value (str): Raw agent identifier string.

    Returns:
        Optional[str]: The sanitized agent token, or ``None`` if no valid
            characters remain.
    """
    sanitized = _INVALID_AGENT_CHARS_RE.sub("", value)[:MAX_AGENT_TOKEN_LENGTH]
    return sanitized or None


def detect_ai_agent() -> Optional[str]:
    """Detects an active AI agent from ambient process environment variables.

    Evaluates known AI agent environment variables in priority order and returns
    the canonical agent token for the first matching non-empty, non-falsy
    variable. Returns ``None`` if metrics/usage reporting is disabled or no
    agent environment variable matches.

    Returns:
        Optional[str]: The canonical or sanitized AI agent token, or ``None``.
    """
    if _is_usage_reporting_disabled():
        return None

    for env_var, asserted_value, canonical_token in AI_AGENTS:
        raw_val = os.environ.get(env_var)
        if raw_val is None:
            continue
        val = raw_val.strip()
        if not val or val.lower() in _FALSY_ENV_VALUES:
            continue
        if asserted_value is not None and val != asserted_value:
            continue
        if canonical_token is not None:
            return canonical_token
        sanitized = sanitize_agent_name(val)
        if sanitized is not None:
            return sanitized

    return None


def append_agent_to_client_info(client_info: Any) -> None:
    """Appends ``agent-name/<name>`` to ``client_info.user_agent`` if detected.

    Skips modification when no AI agent is detected, when an ``agent-name/``
    token is already present on ``client_info`` (preventing double-tagging on
    ``Batch`` reuse, custom user-agent values, or future ``google-api-core``
    detection), or when ``client_info`` explicitly opts out of detection.

    Args:
        client_info: A ``ClientInfo`` instance whose ``user_agent`` attribute
            may be updated in place.
    """
    if getattr(client_info, "_agent_explicit", False) is True:
        return

    user_agent = getattr(client_info, "user_agent", None)
    if isinstance(user_agent, str) and _AGENT_TOKEN_RE.search(user_agent):
        return

    to_user_agent = getattr(client_info, "to_user_agent", None)
    if callable(to_user_agent):
        rendered = to_user_agent()
        if isinstance(rendered, str) and _AGENT_TOKEN_RE.search(rendered):
            return

    detected_agent = detect_ai_agent()
    if not detected_agent:
        return

    token = f"agent-name/{detected_agent}"
    prefix = user_agent.rstrip() if isinstance(user_agent, str) else ""
    if prefix.strip():
        client_info.user_agent = f"{prefix} {token}"
    else:
        client_info.user_agent = token
