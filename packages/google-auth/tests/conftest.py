# Copyright 2016 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
import os
import sys
from unittest import mock

import pytest  # type: ignore

from google.auth import _regional_access_boundary_utils, environment_vars
from google.auth.transport import _mtls_helper

INVALID_UNIVERSE_DOMAIN_MATCH = (
    r"Universe domain must be a valid non-empty domain string\."
)

INVALID_NON_NONE_UNIVERSE_DOMAINS = [
    pytest.param("", id="empty"),
    pytest.param("   ", id="whitespace_only"),
    pytest.param("example.com/path", id="contains_path"),
]

INVALID_UNIVERSE_DOMAINS = [
    pytest.param(None, id="none"),
    *INVALID_NON_NONE_UNIVERSE_DOMAINS,
]


def make_regional_access_boundary_data():
    return _regional_access_boundary_utils._RegionalAccessBoundaryData(
        encoded_locations="0xABC",
        expiry=datetime.datetime(2030, 1, 1),
        cooldown_expiry=None,
        cooldown_duration=_regional_access_boundary_utils.DEFAULT_REGIONAL_ACCESS_BOUNDARY_COOLDOWN,
    )


@pytest.fixture(autouse=True)
def isolate_mtls_configuration(monkeypatch, tmp_path):
    """Keep workstation certificate configuration out of unit tests."""
    for name in (
        "GOOGLE_API_USE_CLIENT_CERTIFICATE",
        "GOOGLE_API_CERTIFICATE_CONFIG",
        "CLOUDSDK_CONTEXT_AWARE_USE_CLIENT_CERTIFICATE",
        "CLOUDSDK_CONTEXT_AWARE_CERTIFICATE_CONFIG_FILE_PATH",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLOUDSDK_CONFIG", str(tmp_path))


def pytest_configure(config):
    """Load public certificate and private key."""
    # IAM chooses its endpoint at import time, before test fixtures run.
    name = "GOOGLE_API_USE_CLIENT_CERTIFICATE"
    original = os.environ.get(name)

    def restore_client_certificate_setting():
        if original is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = original

    config.add_cleanup(restore_client_certificate_setting)
    os.environ[name] = "false"
    pytest.data_dir = os.path.join(os.path.dirname(__file__), "data")

    with open(os.path.join(pytest.data_dir, "privatekey.pem"), "rb") as fh:
        pytest.private_key_bytes = fh.read()

    with open(os.path.join(pytest.data_dir, "public_cert.pem"), "rb") as fh:
        pytest.public_cert_bytes = fh.read()

    _mtls_helper._GKE_CREDENTIAL_BUNDLE_PATH = os.path.join(
        pytest.data_dir, "nonexistent_gke_credential_bundle.pem"
    )


@pytest.fixture(autouse=True)
def clean_cert_config_env(monkeypatch, tmp_path):
    monkeypatch.delenv(
        environment_vars.GOOGLE_API_USE_CLIENT_CERTIFICATE,
        raising=False,
    )
    monkeypatch.delenv(
        environment_vars.CLOUDSDK_CONTEXT_AWARE_USE_CLIENT_CERTIFICATE,
        raising=False,
    )
    monkeypatch.delenv(
        environment_vars.GOOGLE_API_CERTIFICATE_CONFIG,
        raising=False,
    )
    monkeypatch.delenv(
        environment_vars.CLOUDSDK_CONTEXT_AWARE_CERTIFICATE_CONFIG_FILE_PATH,
        raising=False,
    )
    monkeypatch.delenv(
        environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
        raising=False,
    )
    monkeypatch.setattr(
        _mtls_helper,
        "_GKE_CREDENTIAL_BUNDLE_PATH",
        str(tmp_path / "gke" / "credential" / "bundle" / "path"),
    )
    monkeypatch.setattr(_mtls_helper, "_spiffe_poll_timed_out", False)


@pytest.fixture
def mock_non_existent_module(monkeypatch):
    """Mocks a non-existing module in sys.modules.

    Additionally mocks any non-existing modules specified in the dotted path.
    """

    def _mock_non_existent_module(path):
        parts = path.split(".")
        partial = []
        for part in parts:
            partial.append(part)
            current_module = ".".join(partial)
            if current_module not in sys.modules:
                monkeypatch.setitem(sys.modules, current_module, mock.MagicMock())

    return _mock_non_existent_module
