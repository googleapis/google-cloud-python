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

import mock
import pytest

from google.cloud.datastore.client import _HAVE_GRPC


def _make_client(base_url, universe_domain="googleapis.com"):
    return mock.Mock(
        _base_url=base_url,
        _credentials=mock.sentinel.credentials,
        _client_info=mock.sentinel.client_info,
        universe_domain=universe_domain,
        spec=[
            "_base_url",
            "_credentials",
            "_client_info",
            "universe_domain",
            "_validate_universe_domain",
        ],
    )


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
@mock.patch(
    "google.cloud.datastore_v1.services.datastore.client.DatastoreClient",
    return_value=mock.sentinel.ds_client,
)
@mock.patch(
    "google.cloud.datastore_v1.services.datastore.transports.grpc.DatastoreGrpcTransport",
    return_value=mock.sentinel.transport,
)
@mock.patch(
    "google.cloud.datastore._gapic.make_secure_channel",
    return_value=mock.sentinel.channel,
)
def test_live_api(make_chan, mock_transport, mock_klass):
    from google.cloud._http import DEFAULT_USER_AGENT

    from google.cloud.datastore._gapic import make_datastore_api

    client = _make_client("https://datastore.googleapis.com:443")
    ds_api = make_datastore_api(client)
    assert ds_api is mock.sentinel.ds_client

    client._validate_universe_domain.assert_called_once_with()
    mock_transport.assert_called_once_with(
        host="datastore.googleapis.com:443", channel=mock.sentinel.channel
    )

    make_chan.assert_called_once_with(
        mock.sentinel.credentials,
        DEFAULT_USER_AGENT,
        "datastore.googleapis.com",
    )

    mock_klass.assert_called_once()
    kwargs = mock_klass.call_args.kwargs
    assert kwargs["transport"] is mock.sentinel.transport
    assert kwargs["client_info"] is mock.sentinel.client_info
    assert kwargs["client_options"].universe_domain == "googleapis.com"


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
@pytest.mark.parametrize("host", ["localhost:8901", "localhost", "[::1]:8901"])
@mock.patch(
    "google.cloud.datastore_v1.services.datastore.client.DatastoreClient",
    return_value=mock.sentinel.ds_client,
)
@mock.patch(
    "google.cloud.datastore_v1.services.datastore.transports.grpc.DatastoreGrpcTransport",
    return_value=mock.sentinel.transport,
)
@mock.patch(
    "google.cloud.datastore._gapic.insecure_channel",
    return_value=mock.sentinel.channel,
)
def test_emulator(make_chan, mock_transport, mock_klass, host):
    from google.cloud.datastore._gapic import make_datastore_api

    client = _make_client("http://" + host)
    ds_api = make_datastore_api(client)
    assert ds_api is mock.sentinel.ds_client

    client._validate_universe_domain.assert_not_called()
    mock_transport.assert_called_once_with(host=host, channel=mock.sentinel.channel)

    make_chan.assert_called_once_with(host)

    mock_klass.assert_called_once()
    kwargs = mock_klass.call_args.kwargs
    assert kwargs["transport"] is mock.sentinel.transport
    assert kwargs["client_info"] is mock.sentinel.client_info
    assert kwargs["client_options"].universe_domain == "googleapis.com"


def test_version_from_gapic_version_matches_datastore_version():
    from google.cloud.datastore import gapic_version
    from google.cloud.datastore_admin import gapic_version as gapic_version_admin
    from google.cloud.datastore_admin_v1 import gapic_version as gapic_version_admin_v1
    from google.cloud.datastore_v1 import gapic_version as gapic_version_v1

    assert gapic_version.__version__ == gapic_version_admin.__version__
    assert gapic_version.__version__ == gapic_version_v1.__version__
    assert gapic_version.__version__ == gapic_version_admin_v1.__version__


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
@pytest.mark.parametrize(
    "base_url,expected_channel_host,expected_transport_host",
    [
        (
            "https://datastore.example.com",
            "datastore.example.com",
            "datastore.example.com",
        ),
        (
            "HTTPS://datastore.example.com/",
            "datastore.example.com",
            "datastore.example.com",
        ),
        (
            " https://datastore.example.com ",
            "datastore.example.com",
            "datastore.example.com",
        ),
        ("datastore.example.com", "datastore.example.com", "datastore.example.com"),
        (
            "datastore.example.com:443",
            "datastore.example.com",
            "datastore.example.com:443",
        ),
        (
            "datastore.example.com/extra",
            "datastore.example.com",
            "datastore.example.com",
        ),
        ("[::1]:443", "[::1]", "[::1]:443"),
    ],
)
@mock.patch(
    "google.cloud.datastore_v1.services.datastore.client.DatastoreClient",
    return_value=mock.sentinel.ds_client,
)
@mock.patch(
    "google.cloud.datastore_v1.services.datastore.transports.grpc.DatastoreGrpcTransport",
    return_value=mock.sentinel.transport,
)
@mock.patch(
    "google.cloud.datastore._gapic.make_secure_channel",
    return_value=mock.sentinel.channel,
)
@mock.patch("google.cloud.datastore._gapic.insecure_channel")
def test_live_api_endpoint_parsing(
    insecure_chan,
    make_chan,
    mock_transport,
    mock_klass,
    base_url,
    expected_channel_host,
    expected_transport_host,
):
    from google.cloud._http import DEFAULT_USER_AGENT

    from google.cloud.datastore._gapic import make_datastore_api

    client = _make_client(base_url, universe_domain="example.com")
    ds_api = make_datastore_api(client)
    assert ds_api is mock.sentinel.ds_client

    client._validate_universe_domain.assert_called_once_with()
    insecure_chan.assert_not_called()
    make_chan.assert_called_once_with(
        mock.sentinel.credentials,
        DEFAULT_USER_AGENT,
        expected_channel_host,
    )
    mock_transport.assert_called_once_with(
        host=expected_transport_host, channel=mock.sentinel.channel
    )
    assert (
        mock_klass.call_args.kwargs["client_options"].universe_domain == "example.com"
    )


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
@mock.patch("google.cloud.datastore._gapic.make_secure_channel")
@mock.patch("google.cloud.datastore._gapic.insecure_channel")
@pytest.mark.parametrize(
    "base_url,match",
    [
        ("ftp://datastore.example.com", "Unsupported endpoint scheme 'ftp'"),
        ("dns:///datastore.example.com", "Unsupported endpoint scheme 'dns'"),
        (
            "google-c2p:///datastore.example.com",
            "Unsupported endpoint scheme 'google-c2p'",
        ),
        ("://datastore.example.com", "Invalid endpoint URL"),
        ("", "Invalid endpoint URL"),
        ("   ", "Invalid endpoint URL"),
        ("https://", "Invalid endpoint URL"),
        ("http://", "Invalid endpoint URL"),
        (":443", "Invalid endpoint URL"),
        ("https://:443", "Invalid endpoint URL"),
        ("https://user:pass@datastore.example.com", "Invalid endpoint URL"),
        ("https://bad host.example.com", "Invalid endpoint URL"),
        ("http:localhost:8081", "Port"),
        ("datastore.example.com:abc", "Port"),
        ("datastore.example.com:8443", "Unsupported HTTPS port 8443"),
        ("https://datastore.example.com:8443", "Unsupported HTTPS port 8443"),
    ],
)
def test_make_datastore_api_invalid_endpoint(insecure_chan, make_chan, base_url, match):
    from google.cloud.datastore._gapic import make_datastore_api

    client = _make_client(base_url, universe_domain="example.com")
    with pytest.raises(ValueError, match=match):
        make_datastore_api(client)

    client._validate_universe_domain.assert_not_called()
    make_chan.assert_not_called()
    insecure_chan.assert_not_called()
