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
from google.api_core.universe import DEFAULT_UNIVERSE

from google.cloud.datastore.client import _HAVE_GRPC


def _make_client(base_url, universe_domain=DEFAULT_UNIVERSE):
    from google.cloud.datastore.client import Client

    client = mock.create_autospec(Client, instance=True)
    client._base_url = base_url
    client._credentials = mock.sentinel.credentials
    client._client_info = mock.sentinel.client_info
    client.universe_domain = universe_domain
    return client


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
    assert kwargs["client_options"].universe_domain == DEFAULT_UNIVERSE


@pytest.mark.skipif(not _HAVE_GRPC, reason="No gRPC")
@pytest.mark.parametrize(
    "host",
    [
        pytest.param("localhost:8901", id="localhost_port"),
        pytest.param("localhost", id="localhost_no_port"),
        pytest.param("localhost:0", id="localhost_port_zero"),
        pytest.param("[::1]:8901", id="ipv6_port"),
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
    assert kwargs["client_options"].universe_domain == DEFAULT_UNIVERSE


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
        pytest.param(
            "https://datastore.example.com",
            "datastore.example.com",
            "datastore.example.com",
            id="https_default",
        ),
        pytest.param(
            "HTTPS://datastore.example.com/",
            "datastore.example.com",
            "datastore.example.com",
            id="uppercase_scheme_trailing_slash",
        ),
        pytest.param(
            " https://datastore.example.com ",
            "datastore.example.com",
            "datastore.example.com",
            id="surrounding_whitespace",
        ),
        pytest.param(
            "datastore.example.com",
            "datastore.example.com",
            "datastore.example.com",
            id="schemeless_host",
        ),
        pytest.param(
            "datastore.example.com:443",
            "datastore.example.com",
            "datastore.example.com:443",
            id="schemeless_port_443",
        ),
        pytest.param(
            "datastore.example.com/extra",
            "datastore.example.com",
            "datastore.example.com",
            id="schemeless_with_path",
        ),
        pytest.param(
            "[::1]:443",
            "[::1]",
            "[::1]:443",
            id="ipv6_port_443",
        ),
    ],
)
def test_live_api_endpoint_parsing(
    base_url,
    expected_channel_host,
    expected_transport_host,
):
    from google.cloud._http import DEFAULT_USER_AGENT

    from google.cloud.datastore import _gapic
    from google.cloud.datastore_v1.services.datastore import (
        client as datastore_client,
    )
    from google.cloud.datastore_v1.services.datastore.transports import (
        grpc as datastore_grpc,
    )

    client = _make_client(base_url, universe_domain="example.com")
    with (
        mock.patch.object(
            datastore_client,
            "DatastoreClient",
            autospec=True,
            return_value=mock.sentinel.ds_client,
        ) as mock_klass,
        mock.patch.object(
            datastore_grpc,
            "DatastoreGrpcTransport",
            autospec=True,
            return_value=mock.sentinel.transport,
        ) as mock_transport,
        mock.patch.object(
            _gapic,
            "make_secure_channel",
            autospec=True,
            return_value=mock.sentinel.channel,
        ) as make_chan,
        mock.patch.object(_gapic, "insecure_channel", autospec=True) as insecure_chan,
    ):
        ds_api = _gapic.make_datastore_api(client)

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
@pytest.mark.parametrize(
    "base_url,match",
    [
        pytest.param(
            "ftp://datastore.example.com",
            "Unsupported endpoint scheme 'ftp'",
            id="ftp_scheme",
        ),
        pytest.param(
            "dns:///datastore.example.com",
            "Unsupported endpoint scheme 'dns'",
            id="dns_scheme",
        ),
        pytest.param(
            "google-c2p:///datastore.example.com",
            "Unsupported endpoint scheme 'google-c2p'",
            id="directpath_scheme",
        ),
        pytest.param(
            "://datastore.example.com", "Invalid endpoint URL", id="empty_scheme"
        ),
        pytest.param("", "Invalid endpoint URL", id="empty"),
        pytest.param("   ", "Invalid endpoint URL", id="whitespace_only"),
        pytest.param("https://", "Invalid endpoint URL", id="https_no_host"),
        pytest.param("http://", "Invalid endpoint URL", id="http_no_host"),
        pytest.param(":443", "Invalid endpoint URL", id="port_only"),
        pytest.param("https://:443", "Invalid endpoint URL", id="https_port_only"),
        pytest.param(
            "https://user:pass@datastore.example.com",
            "Invalid endpoint URL",
            id="userinfo",
        ),
        pytest.param(
            "https://bad host.example.com",
            "Invalid endpoint URL",
            id="embedded_space",
        ),
        pytest.param(
            "https://bad\nhost.example.com",
            "Invalid endpoint URL",
            id="embedded_newline",
        ),
        pytest.param(
            "https://bad\thost.example.com",
            "Invalid endpoint URL",
            id="embedded_tab",
        ),
        pytest.param(
            "https://bad\rhost.example.com",
            "Invalid endpoint URL",
            id="embedded_cr",
        ),
        pytest.param(
            "https://datastore.example.com#frag",
            "Invalid endpoint URL",
            id="fragment",
        ),
        pytest.param(
            "https://datastore.example.com\\evil.com",
            "Invalid endpoint URL",
            id="backslash",
        ),
        pytest.param(
            "https://datastore.example.com\x00",
            "Invalid endpoint URL",
            id="nul_char",
        ),
        pytest.param("http:localhost:8081", "Port", id="opaque_http_scheme"),
        pytest.param("datastore.example.com:abc", "Port", id="non_numeric_port"),
        pytest.param("http://localhost:65536", "Port", id="port_out_of_range"),
        pytest.param(
            "datastore.example.com:0",
            "Unsupported HTTPS port 0",
            id="schemeless_port_zero",
        ),
        pytest.param(
            "https://datastore.example.com:0",
            "Unsupported HTTPS port 0",
            id="https_port_zero",
        ),
        pytest.param(
            "datastore.example.com:8443",
            "Unsupported HTTPS port 8443",
            id="schemeless_port_8443",
        ),
        pytest.param(
            "https://datastore.example.com:8443",
            "Unsupported HTTPS port 8443",
            id="https_port_8443",
        ),
    ],
)
def test_make_datastore_api_invalid_endpoint(base_url, match):
    from google.cloud.datastore import _gapic

    client = _make_client(base_url, universe_domain="example.com")
    with (
        mock.patch.object(_gapic, "make_secure_channel", autospec=True) as make_chan,
        mock.patch.object(_gapic, "insecure_channel", autospec=True) as insecure_chan,
        pytest.raises(ValueError, match=match),
    ):
        _gapic.make_datastore_api(client)

    client._validate_universe_domain.assert_not_called()
    make_chan.assert_not_called()
    insecure_chan.assert_not_called()
