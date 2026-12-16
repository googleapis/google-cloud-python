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

from types import MappingProxyType
from unittest import mock

import google.auth
import pytest
import requests
from google.api_core.client_options import ClientOptions
from google.api_core.universe import (
    DEFAULT_UNIVERSE,
    EmptyUniverseError,
    UniverseMismatchError,
)
from google.auth import compute_engine
from google.auth import credentials as auth_credentials
from google.auth.transport.requests import AuthorizedSession

from google.cloud.datastore.client import (
    _HAVE_GRPC,
    DATASTORE_EMULATOR_HOST,
    Client,
)
from google.cloud.datastore_v1.types import datastore as datastore_pb2

PROJECT = "test-project"
CUSTOM_UNIVERSE = "example.com"


def _make_credentials(universe_domain=DEFAULT_UNIVERSE):
    creds = mock.Mock(spec=auth_credentials.Credentials)
    creds.universe_domain = universe_domain
    return creds


def test_default_universe_domain():
    client = Client(project=PROJECT, credentials=_make_credentials())
    assert client.universe_domain == DEFAULT_UNIVERSE
    assert client.base_url == "https://datastore.googleapis.com"


@pytest.mark.parametrize(
    "client_options",
    [
        pytest.param(
            ClientOptions(universe_domain=CUSTOM_UNIVERSE), id="client_options"
        ),
        pytest.param({"universe_domain": CUSTOM_UNIVERSE}, id="dict"),
        pytest.param(
            MappingProxyType({"universe_domain": CUSTOM_UNIVERSE}), id="mapping_proxy"
        ),
    ],
)
def test_universe_domain_from_client_options(client_options):
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options=client_options,
    )
    assert client.universe_domain == CUSTOM_UNIVERSE
    assert client.base_url == f"https://datastore.{CUSTOM_UNIVERSE}"


def test_universe_domain_from_env(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    client = Client(project=PROJECT, credentials=_make_credentials(CUSTOM_UNIVERSE))
    assert client.universe_domain == CUSTOM_UNIVERSE
    assert client.base_url == f"https://datastore.{CUSTOM_UNIVERSE}"


def test_client_options_overrides_env(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(DEFAULT_UNIVERSE),
        client_options={"universe_domain": DEFAULT_UNIVERSE},
    )
    assert client.universe_domain == DEFAULT_UNIVERSE
    assert client.base_url == "https://datastore.googleapis.com"


def test_api_endpoint_overrides_universe_template():
    endpoint = "https://custom-datastore.example.com"
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options=MappingProxyType(
            {"universe_domain": CUSTOM_UNIVERSE, "api_endpoint": endpoint}
        ),
    )
    assert client.universe_domain == CUSTOM_UNIVERSE
    assert client.base_url == endpoint


def test_emulator_host_precedence_and_anonymous_creds(monkeypatch):
    monkeypatch.setenv(DATASTORE_EMULATOR_HOST, "localhost:8081")
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    client = Client(
        project=PROJECT,
        client_options={"api_endpoint": "https://custom.example.com"},
    )
    assert client.universe_domain == CUSTOM_UNIVERSE
    assert client.base_url == "http://localhost:8081"
    assert isinstance(client._credentials, auth_credentials.AnonymousCredentials)


@pytest.mark.parametrize(
    "env_vars,client_options,credentials_factory",
    [
        pytest.param(
            {}, {"universe_domain": ""}, _make_credentials, id="options_live_client"
        ),
        pytest.param(
            {DATASTORE_EMULATOR_HOST: "localhost:8081"},
            {"universe_domain": ""},
            lambda: None,
            id="options_emulator",
        ),
        pytest.param(
            {"GOOGLE_CLOUD_UNIVERSE_DOMAIN": ""},
            None,
            _make_credentials,
            id="env_live_client",
        ),
        pytest.param(
            {
                "GOOGLE_CLOUD_UNIVERSE_DOMAIN": "",
                DATASTORE_EMULATOR_HOST: "localhost:8081",
            },
            None,
            lambda: None,
            id="env_emulator",
        ),
    ],
)
def test_empty_universe_domain_raises(
    monkeypatch, env_vars, client_options, credentials_factory
):
    for key, value in env_vars.items():
        monkeypatch.setenv(key, value)
    with pytest.raises(EmptyUniverseError, match=r"(?i)empty"):
        Client(
            project=PROJECT,
            credentials=credentials_factory(),
            client_options=client_options,
        )


@pytest.mark.parametrize(
    "client_options,cred_universe,extra_kwargs",
    [
        pytest.param(None, CUSTOM_UNIVERSE, {}, id="default_client_custom_creds"),
        pytest.param(
            {"universe_domain": CUSTOM_UNIVERSE},
            DEFAULT_UNIVERSE,
            {},
            id="custom_client_default_creds",
        ),
        pytest.param(
            {"api_endpoint": f"https://datastore.{CUSTOM_UNIVERSE}"},
            CUSTOM_UNIVERSE,
            {},
            id="api_endpoint_only_custom_creds",
        ),
        pytest.param(
            None, CUSTOM_UNIVERSE, {"_http": object()}, id="custom_http_mismatch"
        ),
    ],
)
def test_universe_mismatch_raises_on_init(client_options, cred_universe, extra_kwargs):
    with pytest.raises(UniverseMismatchError, match=r"does not match"):
        Client(
            project=PROJECT,
            credentials=_make_credentials(cred_universe),
            client_options=client_options,
            **extra_kwargs,
        )


def test_adc_universe_mismatch_raises_on_init():
    with (
        mock.patch.object(
            google.auth,
            "default",
            autospec=True,
            return_value=(_make_credentials(CUSTOM_UNIVERSE), None),
        ),
        pytest.raises(UniverseMismatchError, match=r"does not match"),
    ):
        Client(project=PROJECT)


def test_anonymous_credentials_exempt():
    client = Client(
        project=PROJECT,
        credentials=auth_credentials.AnonymousCredentials(),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
    )
    assert client.universe_domain == CUSTOM_UNIVERSE


def test_uncached_compute_engine_credentials_exempt():
    client = Client(
        project=PROJECT,
        credentials=compute_engine.Credentials(),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
    )
    assert client.universe_domain == CUSTOM_UNIVERSE


def test_cached_compute_engine_credentials_mismatch_raises():
    cached_gce = compute_engine.Credentials(scopes=Client.SCOPE)
    cached_gce._universe_domain_cached = True  # type: ignore[attr-defined]
    with pytest.raises(UniverseMismatchError, match=r"does not match"):
        Client(
            project=PROJECT,
            credentials=cached_gce,
            client_options={"universe_domain": CUSTOM_UNIVERSE},
        )


def test_http_transport_uses_universe_base_url_and_skips_mtls(monkeypatch):
    seen_urls = []

    def _fake_send(self, request, *args, **kwargs):
        seen_urls.append(request.url)
        response = requests.Response()
        response.status_code = 200
        response._content = datastore_pb2.LookupResponse()._pb.SerializeToString()
        return response

    monkeypatch.setenv("GOOGLE_API_USE_CLIENT_CERTIFICATE", "true")
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
        _use_grpc=False,
    )
    with (
        mock.patch.object(
            requests.Session, "send", autospec=True, side_effect=_fake_send
        ),
        mock.patch.object(
            AuthorizedSession, "configure_mtls_channel", autospec=True
        ) as configure_mtls,
    ):
        result = client.get(client.key("Kind", 1))

    assert result is None
    assert seen_urls == [
        f"https://datastore.{CUSTOM_UNIVERSE}/v1/projects/{PROJECT}:lookup"
    ]
    configure_mtls.assert_not_called()


def test_http_revalidates_mutated_credentials_before_request():
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
        _use_grpc=False,
    )
    client._credentials = _make_credentials(DEFAULT_UNIVERSE)

    with (
        mock.patch.object(requests.Session, "send", autospec=True) as send,
        pytest.raises(UniverseMismatchError, match=r"does not match"),
    ):
        client.get(client.key("Kind", 1))

    send.assert_not_called()


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
def test_grpc_revalidates_mutated_credentials_before_channel():
    from google.cloud.datastore import _gapic

    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
        _use_grpc=True,
    )
    client._credentials = _make_credentials(DEFAULT_UNIVERSE)

    with (
        mock.patch.object(_gapic, "make_secure_channel", autospec=True) as make_chan,
        pytest.raises(UniverseMismatchError, match=r"does not match"),
    ):
        _ = client._datastore_api

    make_chan.assert_not_called()


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
def test_grpc_preserves_env_universe_and_wires_real_gapic_client(monkeypatch):
    import grpc

    from google.cloud.datastore import _gapic

    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"scopes": ["https://www.googleapis.com/auth/datastore"]},
        _use_grpc=True,
    )
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", "other.example.com")

    with (
        grpc.insecure_channel("localhost:1") as fake_channel,
        mock.patch.object(
            _gapic,
            "make_secure_channel",
            autospec=True,
            return_value=fake_channel,
        ) as make_chan,
    ):
        api = client._datastore_api

    assert client.universe_domain == CUSTOM_UNIVERSE
    assert client.base_url == f"https://datastore.{CUSTOM_UNIVERSE}"
    assert api.universe_domain == CUSTOM_UNIVERSE
    assert api.api_endpoint == f"datastore.{CUSTOM_UNIVERSE}:443"
    assert make_chan.call_args.args[2] == f"datastore.{CUSTOM_UNIVERSE}"
