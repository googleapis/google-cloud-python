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

import asyncio

import pytest


@pytest.fixture(autouse=True)
def _clear_universe_domain_env(monkeypatch):
    """Keeps the runner's environment from changing the universe clients resolve."""
    monkeypatch.delenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", raising=False)


@pytest.fixture(autouse=True)
def set_event_loop():
    try:
        asyncio.get_running_loop()
        yield
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            yield
        finally:
            loop.close()
            asyncio.set_event_loop(None)


@pytest.fixture(autouse=True)
def isolate_ai_agent_env(monkeypatch):
    """Isolate unit tests from workstation AI agent environment variables."""
    from google.cloud.storage import _agents

    for env_var, _, _ in _agents.AI_AGENTS:
        monkeypatch.delenv(env_var, raising=False)
    for env_var in _agents._METRICS_OPT_OUT_ENV_VARS:
        monkeypatch.delenv(env_var, raising=False)
