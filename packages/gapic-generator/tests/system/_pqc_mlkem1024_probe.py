# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Standalone REST Echo probe executed in a fresh subprocess by test_pqc.py.

OpenSSL reads OPENSSL_CONF once at library initialization, so ML-KEM-1024
opt-in and default-rejection tests run this script in isolated child processes.
"""

import json
import sys

from google import showcase
from google.auth import credentials as ga_credentials
from google.showcase import EchoClient
from google.showcase_v1beta1.services.echo.transports import EchoRestInterceptor


class _EchoRestMetadataInterceptor(EchoRestInterceptor):
    def __init__(self):
        self.response_metadata = []

    def post_echo_with_metadata(self, response, metadata):
        self.response_metadata = list(metadata)
        return response, metadata


def main(host, ca_cert_path):
    interceptor = _EchoRestMetadataInterceptor()
    transport_cls = EchoClient.get_transport_class("rest")
    transport = transport_cls(
        credentials=ga_credentials.AnonymousCredentials(),
        host=host,
        url_scheme="https",
        interceptor=interceptor,
    )
    transport._session.verify = ca_cert_path

    client = EchoClient(transport=transport)
    response = client.echo(
        request=showcase.EchoRequest(content="Verify ML-KEM-1024 connection.")
    )
    headers = {k.lower(): v for k, v in interceptor.response_metadata}
    print(
        json.dumps(
            {
                "content": response.content,
                "x-showcase-tls-group": headers.get("x-showcase-tls-group"),
                "x-showcase-tls-client-supported-groups": headers.get(
                    "x-showcase-tls-client-supported-groups"
                ),
            }
        )
    )


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
