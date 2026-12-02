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

import pickle

try:
    import grpc
except ImportError:  # pragma: NO COVER
    grpc = None

from google.api_core import client_info


def test_constructor_defaults():
    info = client_info.ClientInfo()

    assert info.python_version is not None

    if grpc is not None:  # pragma: NO COVER
        assert info.grpc_version is not None
    else:  # pragma: NO COVER
        assert info.grpc_version is None

    assert info.api_core_version is not None
    assert info.gapic_version is None
    assert info.client_library_version is None
    assert info.rest_version is None
    assert info.agent is None


def test_constructor_options():
    info = client_info.ClientInfo(
        python_version="1",
        grpc_version="2",
        api_core_version="3",
        gapic_version="4",
        client_library_version="5",
        user_agent="6",
        rest_version="7",
        protobuf_runtime_version="8",
        agent="custom_agent",
    )

    assert info.python_version == "1"
    assert info.grpc_version == "2"
    assert info.api_core_version == "3"
    assert info.gapic_version == "4"
    assert info.client_library_version == "5"
    assert info.user_agent == "6"
    assert info.rest_version == "7"
    assert info.protobuf_runtime_version == "8"
    assert info.agent == "custom_agent"


def test_to_user_agent_minimal():
    info = client_info.ClientInfo(
        python_version="1",
        api_core_version="2",
        grpc_version=None,
        protobuf_runtime_version=None,
    )

    user_agent = info.to_user_agent()

    assert user_agent == "gl-python/1 gax/2"


def test_to_user_agent_full():
    info = client_info.ClientInfo(
        python_version="1",
        grpc_version="2",
        api_core_version="3",
        gapic_version="4",
        client_library_version="5",
        user_agent="app-name/1.0",
        protobuf_runtime_version="6",
    )

    user_agent = info.to_user_agent()

    assert user_agent == "app-name/1.0 gl-python/1 grpc/2 gax/3 gapic/4 gccl/5 pb/6"


def test_to_user_agent_rest():
    info = client_info.ClientInfo(
        python_version="1",
        grpc_version=None,
        rest_version="2",
        api_core_version="3",
        gapic_version="4",
        client_library_version="5",
        user_agent="app-name/1.0",
    )

    user_agent = info.to_user_agent()

    assert user_agent == "app-name/1.0 gl-python/1 rest/2 gax/3 gapic/4 gccl/5"


def test_to_user_agent_with_detected_agent(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version=None,
        api_core_version="2.19.0",
        client_library_version="2.14.0",
        protobuf_runtime_version=None,
    )

    assert info.agent == "claude_code"
    assert (
        info.to_user_agent()
        == "gl-python/3.11.0 gax/2.19.0 gccl/2.14.0 agent-name/claude_code"
    )


def test_to_user_agent_with_explicit_agent_sanitized(monkeypatch):
    monkeypatch.setenv("GEMINI_CLI", "1")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version=None,
        api_core_version="2.19.0",
        agent="my custom/agent\r\n",
    )

    assert info.agent == "mycustomagent"
    assert (
        info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 agent-name/mycustomagent"
    )


def test_to_user_agent_with_empty_explicit_agent_suppresses_detection(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info.ClientInfo(
        python_version="1",
        api_core_version="2",
        grpc_version=None,
        protobuf_runtime_version=None,
        agent="",
    )

    assert info.agent is None
    assert info.to_user_agent() == "gl-python/1 gax/2"


def test_to_user_agent_opt_out_disables_agent_detection(monkeypatch):
    monkeypatch.setenv("CURSOR_AGENT", "1")
    monkeypatch.setenv("GOOGLE_CLOUD_DISABLE_METRICS", "true")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version=None,
        api_core_version="2.19.0",
        client_library_version="2.14.0",
    )

    assert info.agent is None
    assert info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 gccl/2.14.0"


def test_to_user_agent_respects_opt_out_set_after_init(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version=None,
        api_core_version="2.19.0",
        client_library_version="2.14.0",
    )
    assert (
        info.to_user_agent()
        == "gl-python/3.11.0 gax/2.19.0 gccl/2.14.0 agent-name/claude_code"
    )

    monkeypatch.setenv("GOOGLE_CLOUD_DISABLE_METRICS", "true")
    assert info.agent is None
    assert info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 gccl/2.14.0"


def test_agent_setter_pins_sanitizes_and_resets(monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version=None,
        api_core_version="2.19.0",
    )

    # Assigning the same value as detected pins it against subsequent env changes.
    info.agent = "claude_code"
    monkeypatch.delenv("CLAUDECODE")
    monkeypatch.setenv("GEMINI_CLI", "1")
    assert info.agent == "claude_code"
    assert info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 agent-name/claude_code"

    # Direct assignment sanitizes against header injection.
    info.agent = "x\r\nX-Injected: 1"
    assert info.agent == "xX-Injected1"
    assert info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 agent-name/xX-Injected1"

    # Assigning "" explicitly suppresses detection even when env markers exist.
    info.agent = ""
    assert info.agent is None
    assert info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0"

    # Assigning None re-enables auto-detection.
    info.agent = None
    assert info.agent == "gemini_cli"
    assert info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 agent-name/gemini_cli"


def test_to_user_agent_with_resolved_agent_attribute(monkeypatch):
    monkeypatch.setenv("GEMINI_CLI", "1")
    info = client_info.ClientInfo(
        python_version="3.11.0",
        grpc_version=None,
        api_core_version="2.19.0",
    )
    info.resolved_agent = "unrelated"
    assert info.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 agent-name/gemini_cli"


def test_to_user_agent_backward_compat_without_agent_attrs(monkeypatch):
    # Simulate an instance unpickled from an older google-api-core version
    # whose __dict__ lacks _agent and _agent_explicit.
    legacy = client_info.ClientInfo.__new__(client_info.ClientInfo)
    legacy.__dict__.update(
        {
            "python_version": "3.11.0",
            "grpc_version": None,
            "api_core_version": "2.19.0",
            "gapic_version": None,
            "client_library_version": None,
            "user_agent": None,
            "rest_version": None,
            "protobuf_runtime_version": None,
        }
    )
    assert legacy.agent is None
    assert legacy.to_user_agent() == "gl-python/3.11.0 gax/2.19.0"

    monkeypatch.setenv("CLAUDECODE", "1")
    assert legacy.agent == "claude_code"
    assert (
        legacy.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 agent-name/claude_code"
    )

    # Pickle round-trip preserves explicit agent and explicit suppression.
    pinned = pickle.loads(
        pickle.dumps(
            client_info.ClientInfo(
                python_version="3.11.0",
                grpc_version=None,
                api_core_version="2.19.0",
                agent="pinned_agent",
            )
        )
    )
    assert pinned.agent == "pinned_agent"
    assert (
        pinned.to_user_agent() == "gl-python/3.11.0 gax/2.19.0 agent-name/pinned_agent"
    )

    suppressed = pickle.loads(
        pickle.dumps(
            client_info.ClientInfo(
                python_version="3.11.0",
                grpc_version=None,
                api_core_version="2.19.0",
                agent="",
            )
        )
    )
    assert suppressed.agent is None
    assert suppressed.to_user_agent() == "gl-python/3.11.0 gax/2.19.0"
