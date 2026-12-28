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

"""Helpers for making API requests via gapic / gRPC."""

from urllib.parse import urlparse

from google.api_core.client_options import ClientOptions
from google.cloud._helpers import make_secure_channel
from google.cloud._http import DEFAULT_USER_AGENT
from grpc import insecure_channel

from google.cloud.datastore_v1.services.datastore import client as datastore_client
from google.cloud.datastore_v1.services.datastore.transports import grpc


def _parse_endpoint(base_url: str) -> tuple[str, str, int | None]:
    """Parse and validate a gRPC endpoint URL into ``(scheme, host, port)``."""
    raw = base_url.strip()
    if (
        not raw
        or "#" in raw
        or "\\" in raw
        or not raw.isprintable()
        or any(ch.isspace() for ch in raw)
    ):
        raise ValueError(f"Invalid endpoint URL: {base_url!r}")
    has_scheme = "://" in raw
    # Default scheme-less endpoints (e.g. "datastore.example.com") to HTTPS so
    # urlparse() does not drop the host or misread a host:port as a scheme.
    parsed = urlparse(raw if has_scheme else f"https://{raw}")
    if has_scheme and parsed.scheme not in ("https", "http"):
        if parsed.scheme:
            raise ValueError(
                f"Unsupported endpoint scheme {parsed.scheme!r}; "
                "expected 'https' or 'http'."
            )
        raise ValueError(f"Invalid endpoint URL: {base_url!r}")

    hostname = parsed.hostname
    port = parsed.port  # Validates integer port in 0-65535.
    if not hostname or "@" in parsed.netloc:
        raise ValueError(f"Invalid endpoint URL: {base_url!r}")

    bracketed_host = f"[{hostname}]" if ":" in hostname else hostname
    return parsed.scheme, bracketed_host, port


def make_datastore_api(client):
    """Create an instance of the GAPIC Datastore API.

    :type client: :class:`~google.cloud.datastore.client.Client`
    :param client: The client that holds configuration details.

    :rtype: :class:`.datastore.v1.datastore_client.DatastoreClient`
    :returns: A datastore API instance with the proper credentials.
    """
    scheme, hostname, port = _parse_endpoint(client._base_url)
    host = f"{hostname}:{port}" if port is not None else hostname
    if scheme == "https":
        if port not in (None, 443):
            raise ValueError(
                f"Unsupported HTTPS port {port} in {client._base_url!r}; "
                "only port 443 is supported."
            )
        client._validate_universe_domain()
        # make_secure_channel() always appends :443, so pass only hostname.
        channel = make_secure_channel(client._credentials, DEFAULT_USER_AGENT, hostname)
    else:
        channel = insecure_channel(host)

    transport = grpc.DatastoreGrpcTransport(host=host, channel=channel)
    # Pass only universe_domain: DatastoreClient rejects credentials_file,
    # api_key, and scopes when a transport instance is provided directly.
    client_options = ClientOptions(universe_domain=client.universe_domain)
    return datastore_client.DatastoreClient(
        transport=transport,
        client_options=client_options,
        client_info=client._client_info,
    )
