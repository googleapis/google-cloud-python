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

import pytest
import requests
from google.api_core.client_options import ClientOptions
from google.api_core.universe import EmptyUniverseError, UniverseMismatchError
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


def _make_credentials(universe_domain="googleapis.com"):
    creds = mock.Mock(spec=auth_credentials.Credentials)
    creds.universe_domain = universe_domain
    return creds


def test_default_universe_domain():
    client = Client(project=PROJECT, credentials=_make_credentials())
    assert client.universe_domain == "googleapis.com"
    assert client.base_url == "https://datastore.googleapis.com"


@pytest.mark.parametrize(
    "client_options",
    [
        ClientOptions(universe_domain=CUSTOM_UNIVERSE),
        {"universe_domain": CUSTOM_UNIVERSE},
        MappingProxyType({"universe_domain": CUSTOM_UNIVERSE}),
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
        credentials=_make_credentials("googleapis.com"),
        client_options={"universe_domain": "googleapis.com"},
    )
    assert client.universe_domain == "googleapis.com"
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
    assert client.base_url == "http://localhost:8081"
    assert isinstance(client._credentials, auth_credentials.AnonymousCredentials)


@pytest.mark.parametrize("use_emulator", [False, True])
def test_empty_universe_domain_in_options_raises(monkeypatch, use_emulator):
    kwargs = {"project": PROJECT, "client_options": {"universe_domain": ""}}
    if use_emulator:
        monkeypatch.setenv(DATASTORE_EMULATOR_HOST, "localhost:8081")
    else:
        kwargs["credentials"] = _make_credentials()
    with pytest.raises(EmptyUniverseError):
        Client(**kwargs)


@pytest.mark.parametrize("use_emulator", [False, True])
def test_empty_universe_domain_in_env_raises(monkeypatch, use_emulator):
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", "")
    kwargs = {"project": PROJECT}
    if use_emulator:
        monkeypatch.setenv(DATASTORE_EMULATOR_HOST, "localhost:8081")
    else:
        kwargs["credentials"] = _make_credentials()
    with pytest.raises(EmptyUniverseError):
        Client(**kwargs)


@pytest.mark.parametrize(
    "client_options,cred_universe,extra_kwargs",
    [
        (None, CUSTOM_UNIVERSE, {}),
        ({"universe_domain": CUSTOM_UNIVERSE}, "googleapis.com", {}),
        ({"api_endpoint": f"https://datastore.{CUSTOM_UNIVERSE}"}, CUSTOM_UNIVERSE, {}),
        (None, CUSTOM_UNIVERSE, {"_http": object()}),
    ],
)
def test_universe_mismatch_raises_on_init(client_options, cred_universe, extra_kwargs):
    with pytest.raises(UniverseMismatchError):
        Client(
            project=PROJECT,
            credentials=_make_credentials(cred_universe),
            client_options=client_options,
            **extra_kwargs,
        )


def test_adc_universe_mismatch_raises_on_init():
    with mock.patch(
        "google.auth.default",
        return_value=(_make_credentials(CUSTOM_UNIVERSE), None),
    ):
        with pytest.raises(UniverseMismatchError):
            Client(project=PROJECT)


def test_anonymous_and_uncached_compute_engine_credentials_exempt():
    anon_client = Client(
        project=PROJECT,
        credentials=auth_credentials.AnonymousCredentials(),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
    )
    assert anon_client.universe_domain == CUSTOM_UNIVERSE

    gce_client = Client(
        project=PROJECT,
        credentials=compute_engine.Credentials(),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
    )
    assert gce_client.universe_domain == CUSTOM_UNIVERSE


def test_http_transport_uses_universe_base_url_and_skips_mtls(monkeypatch):
    seen_urls = []

    def _fake_send(self, request, *args, **kwargs):
        seen_urls.append(request.url)
        response = requests.Response()
        response.status_code = 200
        response._content = datastore_pb2.LookupResponse()._pb.SerializeToString()
        return response

    monkeypatch.setenv("GOOGLE_API_USE_CLIENT_CERTIFICATE", "true")
    monkeypatch.setattr(requests.Session, "send", _fake_send)

    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
        _use_grpc=False,
    )
    with mock.patch.object(
        AuthorizedSession, "configure_mtls_channel"
    ) as configure_mtls:
        client._datastore_api.lookup({"project_id": PROJECT})

    assert seen_urls == [
        f"https://datastore.{CUSTOM_UNIVERSE}/v1/projects/{PROJECT}:lookup"
    ]
    configure_mtls.assert_not_called()


def test_http_revalidates_mutated_credentials_before_request(monkeypatch):
    send = mock.Mock()
    monkeypatch.setattr(requests.Session, "send", send)

    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
        _use_grpc=False,
    )
    client._credentials = _make_credentials("googleapis.com")

    with pytest.raises(UniverseMismatchError):
        client._datastore_api.lookup({"project_id": PROJECT})

    send.assert_not_called()


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
@mock.patch("google.cloud.datastore._gapic.make_secure_channel")
def test_grpc_revalidates_mutated_credentials_before_channel(make_chan):
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"universe_domain": CUSTOM_UNIVERSE},
        _use_grpc=True,
    )
    client._credentials = _make_credentials("googleapis.com")

    with pytest.raises(UniverseMismatchError):
        _ = client._datastore_api

    make_chan.assert_not_called()


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
def test_grpc_preserves_env_universe_and_wires_real_gapic_client(monkeypatch):
    import grpc

    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", CUSTOM_UNIVERSE)
    client = Client(
        project=PROJECT,
        credentials=_make_credentials(CUSTOM_UNIVERSE),
        client_options={"scopes": ["https://www.googleapis.com/auth/datastore"]},
        _use_grpc=True,
    )
    monkeypatch.setenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN", "other.example.com")

    fake_channel = grpc.insecure_channel("localhost:1")
    try:
        with mock.patch(
            "google.cloud.datastore._gapic.make_secure_channel",
            return_value=fake_channel,
        ) as make_chan:
            api = client._datastore_api
    finally:
        fake_channel.close()

    assert client.universe_domain == CUSTOM_UNIVERSE
    assert client.base_url == f"https://datastore.{CUSTOM_UNIVERSE}"
    assert api.universe_domain == CUSTOM_UNIVERSE
    assert api.api_endpoint == f"datastore.{CUSTOM_UNIVERSE}:443"
    assert make_chan.call_args.args[2] == f"datastore.{CUSTOM_UNIVERSE}"
