# Copyright 2017 Google LLC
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

import base64
import datetime
import http.client as http_client
import json
from unittest import mock

import pytest  # type: ignore

import google.auth.credentials
from google.auth import _helpers, exceptions, iam, transport


def make_request(status, data=None):
    response = mock.create_autospec(transport.Response, instance=True)
    response.status = status

    if data is not None:
        response.data = json.dumps(data).encode("utf-8")

    request = mock.create_autospec(transport.Request)
    request.return_value = response
    return request


def make_credentials():
    class CredentialsImpl(google.auth.credentials.Credentials):
        def __init__(self):
            super(CredentialsImpl, self).__init__()
            self.token = "token"
            # Force refresh
            self.expiry = datetime.datetime.min + _helpers.REFRESH_THRESHOLD

        def refresh(self, request):
            pass

        def with_quota_project(self, quota_project_id):
            raise NotImplementedError()

    return CredentialsImpl()


class TestSigner(object):
    def test_constructor(self):
        request = mock.sentinel.request
        credentials = mock.create_autospec(
            google.auth.credentials.Credentials, instance=True
        )

        signer = iam.Signer(request, credentials, mock.sentinel.service_account_email)

        assert signer._request == mock.sentinel.request
        assert signer._credentials == credentials
        assert signer._service_account_email == mock.sentinel.service_account_email

    def test_key_id(self):
        signer = iam.Signer(
            mock.sentinel.request,
            mock.sentinel.credentials,
            mock.sentinel.service_account_email,
        )

        assert signer.key_id is None

    def test_sign_bytes(self):
        signature = b"DEADBEEF"
        encoded_signature = base64.b64encode(signature).decode("utf-8")
        request = make_request(http_client.OK, data={"signedBlob": encoded_signature})
        credentials = make_credentials()

        signer = iam.Signer(request, credentials, mock.sentinel.service_account_email)

        returned_signature = signer.sign("123")

        assert returned_signature == signature
        kwargs = request.call_args[1]
        assert kwargs["headers"]["Content-Type"] == "application/json"
        request.call_count == 1

    def test_sign_bytes_failure(self):
        request = make_request(http_client.UNAUTHORIZED)
        credentials = make_credentials()

        signer = iam.Signer(request, credentials, mock.sentinel.service_account_email)

        with pytest.raises(exceptions.TransportError):
            signer.sign("123")
        request.call_count == 1

    @mock.patch("time.sleep", return_value=None)
    def test_sign_bytes_retryable_failure(self, mock_time):
        request = make_request(http_client.INTERNAL_SERVER_ERROR)
        credentials = make_credentials()

        signer = iam.Signer(request, credentials, mock.sentinel.service_account_email)

        with pytest.raises(exceptions.TransportError):
            signer.sign("123")
        request.call_count == 3


@pytest.mark.parametrize(
    "universe_domain,override,action,expected_url",
    [
        pytest.param(
            "googleapis.com",
            None,
            "generateAccessToken",
            "https://iamcredentials.googleapis.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken",
            id="default_universe",
        ),
        pytest.param(
            "GOOGLEAPIS.COM",
            None,
            "generateIdToken",
            "https://iamcredentials.googleapis.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateIdToken",
            id="default_universe_uppercase",
        ),
        pytest.param(
            "example.com",
            None,
            "signBlob",
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="custom_universe_sign_blob",
        ),
        pytest.param(
            "example.com",
            None,
            "signJwt",
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signJwt",
            id="custom_universe_sign_jwt",
        ),
        pytest.param(
            "example.com",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken?alt=json",
            "generateIdToken",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateIdToken?alt=json",
            id="override_rewrites_action_and_preserves_query",
        ),
        pytest.param(
            "example.com",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken?alt=json",
            "generateAccessToken",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken?alt=json",
            id="override_preserves_generate_access_token",
        ),
        pytest.param(
            "example.com",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            "generateIdToken",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateIdToken",
            id="override_rewrites_sign_blob",
        ),
        pytest.param(
            "example.com",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signJwt",
            "signBlob",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="override_rewrites_sign_jwt",
        ),
        pytest.param(
            "example.com",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateIdToken",
            "generateAccessToken",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken",
            id="override_rewrites_generate_id_token",
        ),
        pytest.param(
            "googleapis.com",
            "https://proxy.example.com/iam/",
            "signBlob",
            "https://proxy.example.com/iam/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="override_proxy_path_prefix",
        ),
        pytest.param(
            "googleapis.com",
            "https://us-east1-iamcredentials.googleapis.com",
            "signBlob",
            "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="override_origin_only",
        ),
        pytest.param(
            "googleapis.com",
            "https://us-east1-iamcredentials.googleapis.com/",
            "signBlob",
            "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="override_origin_with_trailing_slash",
        ),
        pytest.param(
            "googleapis.com",
            "",
            "signBlob",
            "https://iamcredentials.googleapis.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="empty_override_uses_default",
        ),
        pytest.param(
            "example.com",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken/",
            "signBlob",
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="override_rewrites_action_with_trailing_slash",
        ),
        pytest.param(
            "googleapis.com",
            "https://proxy.example.com:8443/iam/",
            "signBlob",
            "https://proxy.example.com:8443/iam/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="override_with_explicit_port",
        ),
    ],
)
def test_build_iam_endpoint(universe_domain, override, action, expected_url):
    with mock.patch("google.auth.iam._IAM_DOMAIN", "iamcredentials.googleapis.com"):
        assert (
            iam._build_iam_endpoint("sa@example.com", universe_domain, override, action)
            == expected_url
        )


@pytest.mark.parametrize(
    "universe_domain,expected_url",
    [
        pytest.param(
            "googleapis.com",
            "https://iamcredentials.mtls.googleapis.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="default_universe_uses_mtls",
        ),
        pytest.param(
            "GOOGLEAPIS.COM",
            "https://iamcredentials.mtls.googleapis.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="default_universe_uppercase_uses_mtls",
        ),
        pytest.param(
            "example.com",
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:signBlob",
            id="non_default_universe_omits_mtls",
        ),
    ],
)
def test_build_iam_endpoint_mtls_scoped_to_default_universe(
    universe_domain, expected_url
):
    with mock.patch(
        "google.auth.iam._IAM_DOMAIN", "iamcredentials.mtls.googleapis.com"
    ):
        url = iam._build_iam_endpoint(
            "sa@example.com",
            universe_domain,
            None,
            "signBlob",
        )
    assert url == expected_url


def test_build_iam_endpoint_template_placeholder():
    default_template = iam._build_iam_endpoint(
        "{}",
        google.auth.credentials.DEFAULT_UNIVERSE_DOMAIN,
        None,
        "generateIdToken",
    )
    assert default_template == iam._IAM_IDTOKEN_ENDPOINT

    custom_template = iam._build_iam_endpoint(
        "{}",
        "custom.universe.domain",
        None,
        "generateIdToken",
    )
    assert (
        custom_template == "https://iamcredentials.custom.universe.domain/v1/projects/-"
        "/serviceAccounts/{}:generateIdToken"
    )
    assert (
        custom_template.format("sa@example.com")
        == "https://iamcredentials.custom.universe.domain/v1/projects/-"
        "/serviceAccounts/sa@example.com:generateIdToken"
    )


@pytest.mark.parametrize(
    "bad_override",
    [
        pytest.param("us-east1-iamcredentials.googleapis.com", id="schemeless"),
        pytest.param("http://us-east1-iamcredentials.example.com", id="plaintext_http"),
        pytest.param("ftp://us-east1-iamcredentials.example.com", id="ftp_scheme"),
        pytest.param("https:us-east1-iamcredentials.example.com", id="missing_slashes"),
        pytest.param("https://", id="missing_host"),
        pytest.param("https://:443/path", id="missing_host_with_port"),
        pytest.param("https://[invalid", id="malformed_ipv6"),
        pytest.param("https://iamcredentials.example.com:abc", id="non_numeric_port"),
        pytest.param(
            "https://iamcredentials.example.com:99999", id="out_of_range_port"
        ),
        pytest.param(
            "https://user@iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken",
            id="userinfo_in_netloc",
        ),
        pytest.param(
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken#frag",
            id="fragment",
        ),
        pytest.param(
            "https://evil.example\\iamcredentials.googleapis.com",
            id="backslash_in_authority",
        ),
        pytest.param(
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/sa@example.com:generateAccessToken\\extra",
            id="backslash_in_path",
        ),
        pytest.param(
            "https://iamcredentials.example.com/path with space", id="inner_space"
        ),
        pytest.param(" https://iamcredentials.example.com", id="leading_space"),
        pytest.param("https://iamcredentials.example.com/\tpath", id="tab_char"),
        pytest.param("https://iamcredentials.example.com/\x00path", id="control_char"),
        pytest.param(123, id="non_str_int"),
        pytest.param(0, id="non_str_falsy_int"),
        pytest.param([], id="non_str_empty_list"),
        pytest.param(b"https://iamcredentials.example.com", id="non_str_bytes"),
    ],
)
def test_build_iam_endpoint_invalid_override(bad_override):
    with pytest.raises(exceptions.InvalidValue, match="Invalid iam_endpoint_override"):
        iam._build_iam_endpoint(
            "sa@example.com", "googleapis.com", bad_override, "signBlob"
        )


@pytest.mark.parametrize(
    "bad_universe_domain",
    [
        None,
        "",
        "   ",
        "example.com/path",
    ],
)
def test_build_iam_endpoint_invalid_universe_domain(bad_universe_domain):
    with pytest.raises(
        exceptions.InvalidValue,
        match="Universe domain must be a valid non-empty domain string.",
    ):
        iam._build_iam_endpoint(
            "sa@example.com", bad_universe_domain, None, "generateIdToken"
        )
