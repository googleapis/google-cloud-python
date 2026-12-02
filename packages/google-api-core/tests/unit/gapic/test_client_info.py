# Copyright 2017 Google LLC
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

import pytest

try:
    import grpc  # noqa: F401
except ImportError:
    pytest.skip("No GRPC", allow_module_level=True)


from google.api_core.gapic_v1 import client_info


def test_to_grpc_metadata():
    info = client_info.ClientInfo()

    metadata = info.to_grpc_metadata()

    assert metadata == (client_info.METRICS_METADATA_KEY, info.to_user_agent())


def test_to_grpc_metadata_with_detected_agent(monkeypatch):
    monkeypatch.setenv("GEMINI_CLI", "1")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version="1.60.0",
        api_core_version="2.19.0",
        gapic_version="2.14.0",
    )

    key, value = info.to_grpc_metadata()

    assert key == "x-goog-api-client"
    assert (
        value
        == "gl-python/3.11.0 grpc/1.60.0 gax/2.19.0 gapic/2.14.0 agent-name/gemini_cli"
    )


def test_to_grpc_metadata_evaluates_env_at_client_construction(monkeypatch):
    # Simulate module-level DEFAULT_CLIENT_INFO created while an agent env var
    # was inherited, followed by daemon opt-out before client construction.
    monkeypatch.setenv("CLAUDECODE", "1")
    module_default_info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version="1.60.0",
        api_core_version="2.19.0",
        gapic_version="2.14.0",
    )
    assert module_default_info.agent == "claude_code"

    monkeypatch.setenv("GOOGLE_CLOUD_DISABLE_METRICS", "true")
    _, value = module_default_info.to_grpc_metadata()
    assert value == "gl-python/3.11.0 grpc/1.60.0 gax/2.19.0 gapic/2.14.0"
    assert module_default_info.to_user_agent() == value


def test_default_client_info_detects_env_dynamically(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    _, value = client_info.DEFAULT_CLIENT_INFO.to_grpc_metadata()
    assert value.endswith(" agent-name/claude_code")
    assert client_info.DEFAULT_CLIENT_INFO.to_user_agent() == value


def test_to_grpc_metadata_preserves_post_init_agent_mutation(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version="1.60.0",
        api_core_version="2.19.0",
    )
    info.agent = "mutated_agent"
    _, value = info.to_grpc_metadata()
    assert value == "gl-python/3.11.0 grpc/1.60.0 gax/2.19.0 agent-name/mutated_agent"
    assert info.to_user_agent() == value


def test_to_grpc_metadata_respects_explicit_agent_override(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    suppressed = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version="1.60.0",
        api_core_version="2.19.0",
        agent="",
    )
    _, suppressed_val = suppressed.to_grpc_metadata()
    assert suppressed_val == "gl-python/3.11.0 grpc/1.60.0 gax/2.19.0"

    overridden = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version="1.60.0",
        api_core_version="2.19.0",
        agent="custom_daemon",
    )
    _, overridden_val = overridden.to_grpc_metadata()
    assert (
        overridden_val
        == "gl-python/3.11.0 grpc/1.60.0 gax/2.19.0 agent-name/custom_daemon"
    )


def test_to_grpc_metadata_respects_subclass_to_user_agent_override(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")

    class CustomClientInfo(client_info.ClientInfo):
        def to_user_agent(self):
            return f"{super().to_user_agent()} custom-token/1.0"

    info = CustomClientInfo(
        python_version="3.11.0",
        grpc_version="1.60.0",
        api_core_version="2.19.0",
    )
    key, value = info.to_grpc_metadata()
    assert key == "x-goog-api-client"
    assert (
        value
        == "gl-python/3.11.0 grpc/1.60.0 gax/2.19.0 agent-name/claude_code custom-token/1.0"
    )
