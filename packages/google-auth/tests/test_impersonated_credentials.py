# Copyright 2018 Google Inc.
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

import copy
import datetime
import http.client as http_client
import json
import os
from unittest import mock

import pytest  # type: ignore

from google.auth import (
    _helpers,
    crypt,
    environment_vars,
    exceptions,
    impersonated_credentials,
    transport,
)
from google.auth import credentials as auth_credentials
from google.auth.credentials import DEFAULT_UNIVERSE_DOMAIN
from google.auth.impersonated_credentials import Credentials
from google.oauth2 import credentials, service_account

DATA_DIR = os.path.join(os.path.dirname(__file__), "", "data")

with open(os.path.join(DATA_DIR, "privatekey.pem"), "rb") as fh:
    PRIVATE_KEY_BYTES = fh.read()

SERVICE_ACCOUNT_JSON_FILE = os.path.join(DATA_DIR, "service_account.json")
EXTERNAL_ACCOUNT_AUTHORIZED_USER_JSON_FILE = os.path.join(
    DATA_DIR, "external_account_authorized_user.json"
)
IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_FILE = os.path.join(
    DATA_DIR, "impersonated_service_account_authorized_user_source.json"
)

ID_TOKEN_DATA = (
    "eyJhbGciOiJSUzI1NiIsImtpZCI6ImRmMzc1ODkwOGI3OTIyOTNhZDk3N2Ew"
    "Yjk5MWQ5OGE3N2Y0ZWVlY2QiLCJ0eXAiOiJKV1QifQ.eyJhdWQiOiJodHRwc"
    "zovL2Zvby5iYXIiLCJhenAiOiIxMDIxMDE1NTA4MzQyMDA3MDg1NjgiLCJle"
    "HAiOjE1NjQ0NzUwNTEsImlhdCI6MTU2NDQ3MTQ1MSwiaXNzIjoiaHR0cHM6L"
    "y9hY2NvdW50cy5nb29nbGUuY29tIiwic3ViIjoiMTAyMTAxNTUwODM0MjAwN"
    "zA4NTY4In0.redacted"
)
ID_TOKEN_EXPIRY = 1564475051

with open(SERVICE_ACCOUNT_JSON_FILE, "rb") as fh:
    SERVICE_ACCOUNT_INFO = json.load(fh)

with open(EXTERNAL_ACCOUNT_AUTHORIZED_USER_JSON_FILE, "rb") as fh:
    EXTERNAL_ACCOUNT_AUTHORIZED_USER_INFO = json.load(fh)

with open(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_FILE, "rb") as fh:
    IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO = json.load(fh)

SIGNER = crypt.RSASigner.from_string(PRIVATE_KEY_BYTES, "1")
TOKEN_URI = "https://example.com/oauth2/token"

ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE = "gl-python/<python-version> auth/<library-version> auth-request-type/at cred-type/imp"
ID_TOKEN_REQUEST_METRICS_HEADER_VALUE = "gl-python/<python-version> auth/<library-version> auth-request-type/it cred-type/imp"


@pytest.fixture
def mock_donor_credentials():
    with mock.patch("google.oauth2._client.jwt_grant", autospec=True) as grant:
        grant.return_value = (
            "source token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        yield grant


@pytest.fixture
def mock_dwd_credentials():
    with mock.patch("google.oauth2._client.jwt_grant", autospec=True) as grant:
        grant.return_value = (
            "1/fFAGRNJasdfz70BzhT3Zg",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        yield grant


class MockResponse:
    def __init__(self, json_data, status_code):
        self.json_data = json_data
        self.status_code = status_code

    def json(self):
        return self.json_data


@pytest.fixture
def mock_authorizedsession_sign():
    with mock.patch(
        "google.auth.transport.requests.AuthorizedSession.request", autospec=True
    ) as auth_session:
        data = {"keyId": "1", "signedBlob": "c2lnbmF0dXJl"}
        auth_session.return_value = MockResponse(data, http_client.OK)
        yield auth_session


@pytest.fixture
def mock_authorizedsession_idtoken():
    with mock.patch(
        "google.auth.transport.requests.AuthorizedSession.request", autospec=True
    ) as auth_session:
        data = {"token": ID_TOKEN_DATA}
        auth_session.return_value = MockResponse(data, http_client.OK)
        yield auth_session


class TestImpersonatedCredentials(object):
    SERVICE_ACCOUNT_EMAIL = "service-account@example.com"
    TARGET_PRINCIPAL = "impersonated@project.iam.gserviceaccount.com"
    TARGET_SCOPES = ["https://www.googleapis.com/auth/devstorage.read_only"]
    # DELEGATES: List[str] = []
    # Because Python 2.7:
    DELEGATES = []  # type: ignore
    LIFETIME = 3600

    SOURCE_CREDENTIALS = service_account.Credentials(
        SIGNER, SERVICE_ACCOUNT_EMAIL, TOKEN_URI
    )
    USER_SOURCE_CREDENTIALS = credentials.Credentials(token="ABCDE")
    IAM_ENDPOINT_OVERRIDE = (
        "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
        + "/serviceAccounts/{}:generateAccessToken".format(SERVICE_ACCOUNT_EMAIL)
    )

    def make_credentials(
        self,
        source_credentials=SOURCE_CREDENTIALS,
        lifetime=LIFETIME,
        target_principal=TARGET_PRINCIPAL,
        subject=None,
        iam_endpoint_override=None,
    ):
        return Credentials(
            source_credentials=source_credentials,
            target_principal=target_principal,
            target_scopes=self.TARGET_SCOPES,
            delegates=self.DELEGATES,
            lifetime=lifetime,
            subject=subject,
            iam_endpoint_override=iam_endpoint_override,
        )

    def test_from_impersonated_service_account_info(self):
        credentials = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO
            )
        )
        assert isinstance(credentials, impersonated_credentials.Credentials)

    def test_from_impersonated_service_account_info_with_invalid_source_credentials_type(
        self,
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        assert "source_credentials" in info
        # Set the source_credentials to an invalid type
        info["source_credentials"]["type"] = "invalid_type"
        with pytest.raises(exceptions.DefaultCredentialsError) as excinfo:
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        assert excinfo.match(
            "source credential of type {} is not supported".format("invalid_type")
        )

    def test_from_impersonated_service_account_info_with_invalid_impersonation_url(
        self,
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        info["service_account_impersonation_url"] = "invalid_url"
        with pytest.raises(exceptions.DefaultCredentialsError) as excinfo:
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        assert excinfo.match(r"Cannot extract target principal from")

    def test_from_impersonated_service_account_info_with_scopes(self):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        info["scopes"] = ["scope1", "scope2"]
        credentials = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        )
        assert credentials._target_scopes == ["scope1", "scope2"]

    def test_from_impersonated_service_account_info_with_scopes_param(self):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        info["scopes"] = ["scope_from_info_1", "scope_from_info_2"]
        scopes_param = ["scope_from_param_1", "scope_from_param_2"]
        credentials = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info, scopes=scopes_param
            )
        )
        assert credentials._target_scopes == scopes_param

    def test_get_cred_info(self):
        credentials = self.make_credentials()
        assert not credentials.get_cred_info()

        credentials._cred_file_path = "/path/to/file"
        assert credentials.get_cred_info() == {
            "credential_source": "/path/to/file",
            "credential_type": "impersonated credentials",
            "principal": "impersonated@project.iam.gserviceaccount.com",
        }

    def test_universe_domain_matching_source(self):
        source_credentials = service_account.Credentials(
            SIGNER, "some@email.com", TOKEN_URI, universe_domain="foo.bar"
        )
        credentials = self.make_credentials(source_credentials=source_credentials)
        assert credentials.universe_domain == "foo.bar"

    def test__make_copy_get_cred_info(self):
        credentials = self.make_credentials()
        credentials._cred_file_path = "/path/to/file"
        cred_copy = credentials._make_copy()
        assert cred_copy._cred_file_path == "/path/to/file"

    @pytest.mark.parametrize("subject", [None, "test@email.com"])
    @pytest.mark.parametrize(
        "derive",
        [
            lambda creds: creds._make_copy(),
            lambda creds: creds.with_scopes(["fake_scope"]),
            lambda creds: creds.with_quota_project("project-foo"),
        ],
        ids=["make_copy", "with_scopes", "with_quota_project"],
    )
    def test_derived_credentials_keep_subject(self, subject, derive):
        credentials = self.make_credentials(subject=subject)

        derived = derive(credentials)

        assert derived is not credentials
        assert derived._subject == subject
        assert credentials._subject == subject

    def test_derived_credentials_with_subject_skip_regional_access_boundary(self):
        credentials = self.make_credentials(subject="user@example.com")

        derived = credentials.with_scopes(["fake_scope"]).with_quota_project("foo")

        assert derived._build_regional_access_boundary_lookup_url() is None
        assert derived._rab_manager._data.encoded_locations is None

    def test_derived_credentials_without_subject_keep_regional_access_boundary_url(
        self, monkeypatch
    ):
        from google.auth.transport import _mtls_helper

        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: False)
        credentials = self.make_credentials()

        derived = credentials.with_scopes(["fake_scope"])

        assert derived._build_regional_access_boundary_lookup_url() == (
            credentials._build_regional_access_boundary_lookup_url()
        )

    def test_derived_credentials_use_domain_wide_delegation_flow(
        self, mock_dwd_credentials
    ):
        credentials = self.make_credentials(subject="test@email.com", lifetime=None)
        scoped = credentials.with_scopes(["fake_scope"])
        request = self.make_request(
            data=json.dumps({"signedJwt": "example_signed_jwt"}),
            status=http_client.OK,
        )

        scoped.refresh(request)

        assert ":signJwt" in request.call_args.kwargs["url"]
        assert scoped.token == "1/fFAGRNJasdfz70BzhT3Zg"

    def test_make_from_user_credentials(self):
        credentials = self.make_credentials(
            source_credentials=self.USER_SOURCE_CREDENTIALS
        )
        assert not credentials.valid
        assert credentials.expired

    def test_default_state(self):
        credentials = self.make_credentials()
        assert not credentials.valid
        assert credentials.expired

    def test_make_from_service_account_self_signed_jwt(self):
        source_credentials = service_account.Credentials(
            SIGNER, self.SERVICE_ACCOUNT_EMAIL, TOKEN_URI, always_use_jwt_access=True
        )
        credentials = self.make_credentials(source_credentials=source_credentials)
        # test the source credential don't lose self signed jwt setting
        assert credentials._source_credentials._always_use_jwt_access
        assert credentials._source_credentials._jwt_credentials

    def make_request(
        self,
        data,
        status=http_client.OK,
        headers=None,
        side_effect=None,
        use_data_bytes=True,
    ):
        response = mock.create_autospec(transport.Response, instance=False)
        response.status = status
        response.data = _helpers.to_bytes(data) if use_data_bytes else data
        response.headers = headers or {}

        request = mock.create_autospec(transport.Request, instance=False)
        request.side_effect = side_effect
        request.return_value = response

        return request

    def test_token_usage_metrics(self):
        credentials = self.make_credentials()
        credentials.token = "token"
        credentials.expiry = None

        headers = {}
        credentials.before_request(mock.Mock(), None, None, headers)
        assert headers["authorization"] == "Bearer token"
        assert headers["x-goog-api-client"] == "cred-type/imp"

    @pytest.mark.parametrize("use_data_bytes", [True, False])
    def test_refresh_success(self, use_data_bytes, mock_donor_credentials):
        credentials = self.make_credentials(lifetime=None)
        token = "token"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body),
            status=http_client.OK,
            use_data_bytes=use_data_bytes,
        )

        with mock.patch(
            "google.auth.metrics.token_request_access_token_impersonate",
            return_value=ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE,
        ):
            credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired
        assert (
            request.call_args.kwargs["headers"]["x-goog-api-client"]
            == ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE
        )

    @pytest.mark.parametrize("use_data_bytes", [True, False])
    def test_refresh_with_subject_success(self, use_data_bytes, mock_dwd_credentials):
        credentials = self.make_credentials(subject="test@email.com", lifetime=None)

        response_body = {"signedJwt": "example_signed_jwt"}

        request = self.make_request(
            data=json.dumps(response_body),
            status=http_client.OK,
            use_data_bytes=use_data_bytes,
        )

        with mock.patch(
            "google.auth.metrics.token_request_access_token_impersonate",
            return_value=ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE,
        ):
            credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired
        assert credentials.token == "1/fFAGRNJasdfz70BzhT3Zg"

    @pytest.mark.parametrize("use_data_bytes", [True, False])
    def test_refresh_success_nonGdu(self, use_data_bytes, mock_donor_credentials):
        source_credentials = service_account.Credentials(
            SIGNER, "some@email.com", TOKEN_URI, universe_domain="foo.bar"
        )
        credentials = self.make_credentials(
            lifetime=None, source_credentials=source_credentials
        )
        token = "token"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body),
            status=http_client.OK,
            use_data_bytes=use_data_bytes,
        )

        credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired
        # Confirm override endpoint used.
        request_kwargs = request.call_args[1]
        assert (
            request_kwargs["url"]
            == "https://iamcredentials.foo.bar/v1/projects/-/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateAccessToken"
        )

    @pytest.mark.parametrize("use_data_bytes", [True, False])
    def test_refresh_success_iam_endpoint_override(
        self, use_data_bytes, mock_donor_credentials
    ):
        credentials = self.make_credentials(
            lifetime=None, iam_endpoint_override=self.IAM_ENDPOINT_OVERRIDE
        )
        token = "token"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body),
            status=http_client.OK,
            use_data_bytes=use_data_bytes,
        )

        credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired
        # Confirm override endpoint used.
        request_kwargs = request.call_args[1]
        assert request_kwargs["url"] == self.IAM_ENDPOINT_OVERRIDE

    @pytest.mark.parametrize("time_skew", [150, -150])
    def test_refresh_source_credentials(self, time_skew):
        credentials = self.make_credentials(lifetime=None)

        # Source credentials is refreshed only if it is expired within
        # _helpers.REFRESH_THRESHOLD from now. We add a time_skew to the expiry, so
        # source credentials is refreshed only if time_skew <= 0.
        credentials._source_credentials.expiry = (
            _helpers.utcnow()
            + _helpers.REFRESH_THRESHOLD
            + datetime.timedelta(seconds=time_skew)
        )
        credentials._source_credentials.token = "Token"

        with mock.patch(
            "google.oauth2.service_account.Credentials._perform_refresh_token",
            autospec=True,
        ) as source_cred_refresh_token:
            expire_time = (
                _helpers.utcnow().replace(microsecond=0)
                + datetime.timedelta(seconds=500)
            ).isoformat("T") + "Z"
            response_body = {"accessToken": "token", "expireTime": expire_time}
            request = self.make_request(
                data=json.dumps(response_body), status=http_client.OK
            )

            credentials.refresh(request)

            if time_skew <= 0:
                source_cred_refresh_token.assert_called_once()
            else:
                source_cred_refresh_token.assert_not_called()

    def test_refresh_failure_malformed_expire_time(self, mock_donor_credentials):
        credentials = self.make_credentials(lifetime=None)
        token = "token"

        expire_time = (_helpers.utcnow() + datetime.timedelta(seconds=500)).isoformat(
            "T"
        )
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        with pytest.raises(exceptions.RefreshError) as excinfo:
            credentials.refresh(request)

        assert excinfo.match(impersonated_credentials._REFRESH_ERROR)

        assert not credentials.valid
        assert credentials.expired

    def test_refresh_failure_unauthorzed(self, mock_donor_credentials):
        credentials = self.make_credentials(lifetime=None)

        response_body = {
            "error": {
                "code": 403,
                "message": "The caller does not have permission",
                "status": "PERMISSION_DENIED",
            }
        }

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.UNAUTHORIZED
        )

        with pytest.raises(exceptions.RefreshError) as excinfo:
            credentials.refresh(request)

        assert excinfo.match(impersonated_credentials._REFRESH_ERROR)

        assert not credentials.valid
        assert credentials.expired

    def test_refresh_failure(self):
        credentials = self.make_credentials(lifetime=None)
        credentials.expiry = None
        credentials.token = "token"
        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience="audience"
        )

        response = mock.create_autospec(transport.Response, instance=False)
        response.status_code = http_client.UNAUTHORIZED
        response.json = mock.Mock(return_value="failed to get ID token")

        with mock.patch(
            "google.auth.transport.requests.AuthorizedSession.post",
            return_value=response,
        ):
            with pytest.raises(exceptions.RefreshError) as excinfo:
                id_creds.refresh(None)

        assert excinfo.match("Error getting ID token")

    def test_refresh_failure_missing_token_in_200_response(self):
        credentials = self.make_credentials(lifetime=None)
        credentials.expiry = None
        credentials.token = "token"
        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience="audience"
        )

        # Response has 200 OK status but is missing the "token" field
        response = mock.create_autospec(transport.Response, instance=False)
        response.status_code = http_client.OK
        response.json = mock.Mock(return_value={"not_token": "something"})

        with mock.patch(
            "google.auth.transport.requests.AuthorizedSession.post",
            return_value=response,
        ):
            with pytest.raises(exceptions.RefreshError) as excinfo:
                id_creds.refresh(None)

        assert excinfo.match("No ID token in response")

    def test_refresh_failure_http_error(self, mock_donor_credentials):
        credentials = self.make_credentials(lifetime=None)

        response_body = {}

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.HTTPException
        )

        with pytest.raises(exceptions.RefreshError) as excinfo:
            credentials.refresh(request)

        assert excinfo.match(impersonated_credentials._REFRESH_ERROR)

        assert not credentials.valid
        assert credentials.expired

    def test_refresh_failure_subject_with_nondefault_domain(
        self, mock_donor_credentials
    ):
        source_credentials = service_account.Credentials(
            SIGNER, "some@email.com", TOKEN_URI, universe_domain="foo.bar"
        )
        credentials = self.make_credentials(
            source_credentials=source_credentials, subject="test@email.com"
        )

        expire_time = (_helpers.utcnow().replace(microsecond=0)).isoformat("T") + "Z"
        response_body = {"accessToken": "token", "expireTime": expire_time}
        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        with pytest.raises(exceptions.GoogleAuthError) as excinfo:
            credentials.refresh(request)

        assert excinfo.match(
            "Domain-wide delegation is not supported in universes other "
            + "than googleapis.com"
        )

        assert not credentials.valid
        assert credentials.expired

    def test_expired(self):
        credentials = self.make_credentials(lifetime=None)
        assert credentials.expired

    def test_signer(self):
        credentials = self.make_credentials()
        assert isinstance(credentials.signer, impersonated_credentials.Credentials)

    def test_signer_email(self):
        credentials = self.make_credentials(target_principal=self.TARGET_PRINCIPAL)
        assert credentials.signer_email == self.TARGET_PRINCIPAL

    def test_service_account_email(self):
        credentials = self.make_credentials(target_principal=self.TARGET_PRINCIPAL)
        assert credentials.service_account_email == self.TARGET_PRINCIPAL

    def test_sign_bytes(self, mock_donor_credentials, mock_authorizedsession_sign):
        credentials = self.make_credentials(lifetime=None)
        expected_url = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/impersonated@project.iam.gserviceaccount.com:signBlob"
        self._sign_bytes_helper(
            credentials,
            mock_donor_credentials,
            mock_authorizedsession_sign,
            expected_url,
        )

    def test_sign_bytes_nonGdu(
        self, mock_donor_credentials, mock_authorizedsession_sign
    ):
        source_credentials = service_account.Credentials(
            SIGNER, "some@email.com", TOKEN_URI, universe_domain="foo.bar"
        )
        credentials = self.make_credentials(
            lifetime=None, source_credentials=source_credentials
        )
        expected_url = "https://iamcredentials.foo.bar/v1/projects/-/serviceAccounts/impersonated@project.iam.gserviceaccount.com:signBlob"
        self._sign_bytes_helper(
            credentials,
            mock_donor_credentials,
            mock_authorizedsession_sign,
            expected_url,
        )

    def _sign_bytes_helper(
        self,
        credentials,
        mock_donor_credentials,
        mock_authorizedsession_sign,
        expected_url,
    ):
        token = "token"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        token_response_body = {"accessToken": token, "expireTime": expire_time}

        response = mock.create_autospec(transport.Response, instance=False)
        response.status = http_client.OK
        response.data = _helpers.to_bytes(json.dumps(token_response_body))

        request = mock.create_autospec(transport.Request, instance=False)
        request.return_value = response

        credentials.refresh(request)
        assert credentials.valid
        assert not credentials.expired

        signature = credentials.sign_bytes(b"signed bytes")
        mock_authorizedsession_sign.assert_called_with(
            mock.ANY,
            "POST",
            expected_url,
            None,
            json={"payload": "c2lnbmVkIGJ5dGVz", "delegates": []},
            headers={"Content-Type": "application/json"},
        )

        assert signature == b"signature"

    @mock.patch(
        "google.auth.transport.requests.AuthorizedSession.configure_mtls_channel",
        autospec=True,
    )
    def test_sign_bytes_configures_mtls(
        self, mock_configure_mtls, mock_donor_credentials, mock_authorizedsession_sign
    ):
        credentials = self.make_credentials(lifetime=None)
        # Refresh is needed to make credentials valid before signing
        request = self.make_request(
            data=json.dumps(
                {"accessToken": "token", "expireTime": "2026-06-09T00:00:00Z"}
            ),
            status=http_client.OK,
        )
        credentials.refresh(request)

        credentials.sign_bytes(b"signed bytes")
        mock_configure_mtls.assert_called_once()

    def test_sign_bytes_failure(self):
        credentials = self.make_credentials(lifetime=None)

        with mock.patch(
            "google.auth.transport.requests.AuthorizedSession.request", autospec=True
        ) as auth_session:
            data = {"error": {"code": 403, "message": "unauthorized"}}
            mock_response = MockResponse(data, http_client.UNAUTHORIZED)
            auth_session.return_value = mock_response

            with pytest.raises(exceptions.TransportError) as excinfo:
                credentials.sign_bytes(b"foo")
            assert excinfo.match("'code': 403")

    @mock.patch("time.sleep", return_value=None)
    def test_sign_bytes_retryable_failure(self, mock_time):
        credentials = self.make_credentials(lifetime=None)

        with mock.patch(
            "google.auth.transport.requests.AuthorizedSession.request", autospec=True
        ) as auth_session:
            data = {"error": {"code": 500, "message": "internal_failure"}}
            mock_response = MockResponse(data, http_client.INTERNAL_SERVER_ERROR)
            auth_session.return_value = mock_response

            with pytest.raises(exceptions.TransportError) as excinfo:
                credentials.sign_bytes(b"foo")
            assert excinfo.match("exhausted signBlob endpoint retries")

    def test_with_quota_project(self):
        credentials = self.make_credentials()

        quota_project_creds = credentials.with_quota_project("project-foo")
        assert quota_project_creds._quota_project_id == "project-foo"

    @pytest.mark.parametrize("use_data_bytes", [True, False])
    def test_with_quota_project_iam_endpoint_override(
        self, use_data_bytes, mock_donor_credentials
    ):
        credentials = self.make_credentials(
            lifetime=None, iam_endpoint_override=self.IAM_ENDPOINT_OVERRIDE
        )
        token = "token"
        # iam_endpoint_override should be copied to created credentials.
        quota_project_creds = credentials.with_quota_project("project-foo")

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body),
            status=http_client.OK,
            use_data_bytes=use_data_bytes,
        )

        quota_project_creds.refresh(request)

        assert quota_project_creds.valid
        assert not quota_project_creds.expired
        # Confirm override endpoint used.
        request_kwargs = request.call_args[1]
        assert request_kwargs["url"] == self.IAM_ENDPOINT_OVERRIDE

    def test_with_scopes(self):
        credentials = self.make_credentials()
        credentials._target_scopes = []
        assert credentials.requires_scopes is True
        credentials = credentials.with_scopes(["fake_scope1", "fake_scope2"])
        assert credentials.requires_scopes is False
        assert credentials._target_scopes == ["fake_scope1", "fake_scope2"]

    def test_build_regional_access_boundary_lookup_url_no_email(self):
        credentials = self.make_credentials(target_principal=None)

        assert credentials._build_regional_access_boundary_lookup_url() is None

    def test_build_regional_access_boundary_lookup_url_success_standard(
        self, monkeypatch
    ):
        from google.auth.transport import _mtls_helper

        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: False)

        credentials = self.make_credentials()
        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{}/allowedLocations".format(
            credentials.service_account_email
        )
        assert url == expected_url

    def test_build_regional_access_boundary_lookup_url_success_mtls(self, monkeypatch):
        from google.auth.transport import _mtls_helper

        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: True)

        credentials = self.make_credentials()
        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.mtls.googleapis.com/v1/projects/-/serviceAccounts/{}/allowedLocations".format(
            credentials.service_account_email
        )
        assert url == expected_url

    def test_build_regional_access_boundary_lookup_url_with_subject(self):
        credentials = self.make_credentials(subject="user@example.com")
        assert credentials._build_regional_access_boundary_lookup_url() is None

    def test_with_scopes_provide_default_scopes(self):
        credentials = self.make_credentials()
        credentials._target_scopes = []
        credentials = credentials.with_scopes(
            ["fake_scope1"], default_scopes=["fake_scope2"]
        )
        assert credentials._target_scopes == ["fake_scope1"]

    @mock.patch(
        "google.auth.transport.requests.AuthorizedSession.configure_mtls_channel",
        autospec=True,
    )
    def test_id_token_refresh_configures_mtls(
        self, mock_configure_mtls, mock_donor_credentials
    ):
        credentials = self.make_credentials(lifetime=None)
        credentials.token = "token"
        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience="https://foo.bar"
        )

        with mock.patch(
            "google.auth.transport.requests.AuthorizedSession.post", autospec=True
        ) as mock_post:
            mock_post.return_value = MockResponse(
                {"token": ID_TOKEN_DATA}, http_client.OK
            )
            id_creds.refresh(None)

            mock_configure_mtls.assert_called_once()

    def test_id_token_success(
        self, mock_donor_credentials, mock_authorizedsession_idtoken
    ):
        credentials = self.make_credentials(lifetime=None)
        token = "token"
        target_audience = "https://foo.bar"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired

        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience=target_audience
        )
        id_creds.refresh(request)

        assert id_creds.token == ID_TOKEN_DATA
        expected_expiry = _helpers.utcfromtimestamp(ID_TOKEN_EXPIRY)
        assert id_creds.expiry == expected_expiry

    def test_id_token_metrics(self, mock_donor_credentials):
        credentials = self.make_credentials(lifetime=None)
        credentials.token = "token"
        credentials.expiry = None
        target_audience = "https://foo.bar"

        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience=target_audience
        )

        with mock.patch(
            "google.auth.metrics.token_request_id_token_impersonate",
            return_value=ID_TOKEN_REQUEST_METRICS_HEADER_VALUE,
        ):
            with mock.patch(
                "google.auth.transport.requests.AuthorizedSession.post", autospec=True
            ) as mock_post:
                data = {"token": ID_TOKEN_DATA}
                mock_post.return_value = MockResponse(data, http_client.OK)
                id_creds.refresh(None)

                assert id_creds.token == ID_TOKEN_DATA
                expected_expiry = _helpers.utcfromtimestamp(ID_TOKEN_EXPIRY)
                assert id_creds.expiry == expected_expiry
                assert (
                    mock_post.call_args.kwargs["headers"]["x-goog-api-client"]
                    == ID_TOKEN_REQUEST_METRICS_HEADER_VALUE
                )

    def test_id_token_from_credential(
        self, mock_donor_credentials, mock_authorizedsession_idtoken
    ):
        credentials = self.make_credentials(lifetime=None)
        target_credentials = self.make_credentials(lifetime=None)
        expected_url = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateIdToken"
        self._test_id_token_helper(
            credentials,
            target_credentials,
            mock_donor_credentials,
            mock_authorizedsession_idtoken,
            expected_url,
        )

    def test_id_token_from_credential_nonGdu(
        self, mock_donor_credentials, mock_authorizedsession_idtoken
    ):
        source_credentials = service_account.Credentials(
            SIGNER, "some@email.com", TOKEN_URI, universe_domain="foo.bar"
        )
        credentials = self.make_credentials(
            lifetime=None, source_credentials=source_credentials
        )
        target_credentials = self.make_credentials(
            lifetime=None, source_credentials=source_credentials
        )
        expected_url = "https://iamcredentials.foo.bar/v1/projects/-/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateIdToken"
        self._test_id_token_helper(
            credentials,
            target_credentials,
            mock_donor_credentials,
            mock_authorizedsession_idtoken,
            expected_url,
        )

    def _test_id_token_helper(
        self,
        credentials,
        target_credentials,
        mock_donor_credentials,
        mock_authorizedsession_idtoken,
        expected_url,
    ):
        token = "token"
        target_audience = "https://foo.bar"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired

        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience=target_audience, include_email=True
        )
        id_creds = id_creds.from_credentials(target_credentials=target_credentials)
        id_creds.refresh(request)

        args = mock_authorizedsession_idtoken.call_args.args

        assert args[2] == expected_url

        assert id_creds.token == ID_TOKEN_DATA
        assert id_creds._include_email is True
        assert id_creds._target_credentials is target_credentials
        assert id_creds.universe_domain == target_credentials.universe_domain
        assert id_creds._universe_domain == target_credentials.universe_domain

    def test_id_token_with_target_audience(
        self, mock_donor_credentials, mock_authorizedsession_idtoken
    ):
        credentials = self.make_credentials(lifetime=None)
        token = "token"
        target_audience = "https://foo.bar"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired

        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, include_email=True
        )
        id_creds = id_creds.with_target_audience(target_audience=target_audience)
        id_creds.refresh(request)

        assert id_creds.token == ID_TOKEN_DATA
        expected_expiry = _helpers.utcfromtimestamp(ID_TOKEN_EXPIRY)
        assert id_creds.expiry == expected_expiry
        assert id_creds._include_email is True

    def test_id_token_invalid_cred(
        self, mock_donor_credentials, mock_authorizedsession_idtoken
    ):
        credentials = None

        with pytest.raises(exceptions.GoogleAuthError) as excinfo:
            impersonated_credentials.IDTokenCredentials(credentials)

        assert excinfo.match("Provided Credential must be impersonated_credentials")

    def test_id_token_with_include_email(
        self, mock_donor_credentials, mock_authorizedsession_idtoken
    ):
        credentials = self.make_credentials(lifetime=None)
        token = "token"
        target_audience = "https://foo.bar"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired

        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience=target_audience
        )
        id_creds = id_creds.with_include_email(True)
        id_creds.refresh(request)

        assert id_creds.token == ID_TOKEN_DATA

    def test_id_token_with_quota_project(
        self, mock_donor_credentials, mock_authorizedsession_idtoken
    ):
        credentials = self.make_credentials(lifetime=None)
        token = "token"
        target_audience = "https://foo.bar"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        response_body = {"accessToken": token, "expireTime": expire_time}

        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        credentials.refresh(request)

        assert credentials.valid
        assert not credentials.expired

        id_creds = impersonated_credentials.IDTokenCredentials(
            credentials, target_audience=target_audience
        )
        id_creds = id_creds.with_quota_project("project-foo")
        id_creds.refresh(request)

        assert id_creds.quota_project_id == "project-foo"

    @pytest.mark.parametrize(
        "universe_domain",
        [auth_credentials.DEFAULT_UNIVERSE_DOMAIN, "example.com"],
    )
    def test_id_token_universe_domain_propagation(self, universe_domain):
        source_credentials = service_account.Credentials(
            SIGNER,
            "some@email.com",
            TOKEN_URI,
            universe_domain=universe_domain,
        )
        target_creds = self.make_credentials(
            lifetime=None, source_credentials=source_credentials
        )

        id_creds = impersonated_credentials.IDTokenCredentials(
            target_creds, target_audience="https://example.com"
        )
        assert id_creds.universe_domain == universe_domain
        assert id_creds._universe_domain == universe_domain

        for cloned in (
            id_creds.with_target_audience("https://other.example.com"),
            id_creds.with_include_email(True),
            id_creds.with_quota_project("project-foo"),
        ):
            assert cloned.universe_domain == universe_domain
            assert cloned._universe_domain == universe_domain

        other_source = service_account.Credentials(
            SIGNER,
            "some@email.com",
            TOKEN_URI,
            universe_domain="other.example.com",
        )
        other_target = self.make_credentials(
            lifetime=None, source_credentials=other_source
        )
        rebound = id_creds.from_credentials(other_target)
        assert rebound.universe_domain == "other.example.com"
        assert rebound._universe_domain == "other.example.com"

    def test_id_token_universe_domain_unpickled_legacy_instance(self):
        source_credentials = service_account.Credentials(
            SIGNER,
            "some@email.com",
            TOKEN_URI,
            universe_domain="example.com",
        )
        target_creds = self.make_credentials(
            lifetime=None, source_credentials=source_credentials
        )
        id_creds = impersonated_credentials.IDTokenCredentials(
            target_creds, target_audience="https://example.com"
        )

        # Simulate an older pickled instance where _universe_domain was stored as default.
        id_creds._universe_domain = auth_credentials.DEFAULT_UNIVERSE_DOMAIN
        assert id_creds.universe_domain == "example.com"

        del id_creds._universe_domain
        assert id_creds.universe_domain == "example.com"

    def test_sign_jwt_request_success(self):
        principal = "foo@example.com"
        expected_signed_jwt = "correct_signed_jwt"

        response_body = {"keyId": "1", "signedJwt": expected_signed_jwt}
        request = self.make_request(
            data=json.dumps(response_body), status=http_client.OK
        )

        signed_jwt = impersonated_credentials._sign_jwt_request(
            request=request, principal=principal, headers={}, payload={}
        )

        assert signed_jwt == expected_signed_jwt
        request.assert_called_once_with(
            url="https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/foo@example.com:signJwt",
            method="POST",
            headers={},
            body=json.dumps({"delegates": [], "payload": json.dumps({})}).encode(
                "utf-8"
            ),
        )

    def test_sign_jwt_request_http_error(self):
        principal = "foo@example.com"

        request = self.make_request(
            data="error_message", status=http_client.BAD_REQUEST
        )

        with pytest.raises(exceptions.RefreshError) as excinfo:
            _ = impersonated_credentials._sign_jwt_request(
                request=request, principal=principal, headers={}, payload={}
            )

        assert excinfo.match(impersonated_credentials._REFRESH_ERROR)

        assert excinfo.value.args[0] == "Unable to acquire impersonated credentials"
        assert excinfo.value.args[1] == "error_message"

    def test_sign_jwt_request_invalid_response_error(self):
        principal = "foo@example.com"

        request = self.make_request(data="invalid_data", status=http_client.OK)

        with pytest.raises(exceptions.RefreshError) as excinfo:
            _ = impersonated_credentials._sign_jwt_request(
                request=request, principal=principal, headers={}, payload={}
            )

        assert excinfo.match(impersonated_credentials._REFRESH_ERROR)

        assert (
            excinfo.value.args[0]
            == "Unable to acquire impersonated credentials: No signed JWT in response."
        )
        assert excinfo.value.args[1] == "invalid_data"

    def test_rab_lookup_inherits_explicit_universe_domain_from_source(
        self, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        with open(SERVICE_ACCOUNT_JSON_FILE, "r") as fh:
            sa_info = json.load(fh)
        sa_info.pop("universe_domain", None)

        omitted_source = service_account.Credentials.from_service_account_info(sa_info)
        omitted_impersonated = Credentials(
            source_credentials=omitted_source,
            target_principal="target@example.iam.gserviceaccount.com",
            target_scopes=["https://www.googleapis.com/auth/devstorage.read_only"],
        )
        assert omitted_impersonated.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert (
            omitted_impersonated._is_regional_access_boundary_lookup_required() is False
        )

        explicit_source = omitted_source.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        explicit_impersonated = Credentials(
            source_credentials=explicit_source,
            target_principal="target@example.iam.gserviceaccount.com",
            target_scopes=["https://www.googleapis.com/auth/devstorage.read_only"],
        )
        assert (
            explicit_impersonated._is_regional_access_boundary_lookup_required() is True
        )

    @pytest.mark.parametrize(
        "explicit_universe",
        [DEFAULT_UNIVERSE_DOMAIN, DEFAULT_UNIVERSE_DOMAIN.upper()],
    )
    def test_explicit_universe_domain_over_omitted_source_enables_rab_and_dwd(
        self, explicit_universe, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        with open(SERVICE_ACCOUNT_JSON_FILE, "r") as fh:
            sa_info = json.load(fh)
        sa_info.pop("universe_domain", None)
        omitted_source = service_account.Credentials.from_service_account_info(sa_info)

        creds = Credentials(
            source_credentials=omitted_source,
            target_principal="target@example.iam.gserviceaccount.com",
            target_scopes=["https://www.googleapis.com/auth/devstorage.read_only"],
            universe_domain=explicit_universe,
        )
        assert creds.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert creds._is_regional_access_boundary_lookup_required() is True
        assert (
            creds.with_scopes(
                ["https://www.googleapis.com/auth/devstorage.read_only"]
            )._is_regional_access_boundary_lookup_required()
            is True
        )

        # Domain-wide delegation refresh also succeeds with canonical casing.
        dwd_creds = Credentials(
            source_credentials=omitted_source,
            target_principal="target@example.iam.gserviceaccount.com",
            target_scopes=["https://www.googleapis.com/auth/devstorage.read_only"],
            subject="user@example.com",
            universe_domain=explicit_universe,
        )
        assert dwd_creds.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        dwd_creds._source_credentials.token = "source-token"
        dwd_creds._source_credentials.expiry = _helpers.utcnow() + datetime.timedelta(
            seconds=500
        )
        request = self.make_request(
            data=json.dumps({"signedJwt": "signed-jwt"}),
            status=http_client.OK,
        )
        with mock.patch(
            "google.oauth2._client.jwt_grant",
            return_value=(
                "dwd-token",
                _helpers.utcnow() + datetime.timedelta(seconds=500),
                {},
            ),
            autospec=True,
        ) as mock_jwt_grant:
            dwd_creds.refresh(request)

        assert dwd_creds.token == "dwd-token"
        mock_jwt_grant.assert_called_once()

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
    )
    def test_rab_lookup_resolves_lazy_compute_engine_source_universe_domain(
        self, mock_get_universe_domain, monkeypatch
    ):
        from google.auth import compute_engine

        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )

        mock_get_universe_domain.return_value = None
        missing_impersonated = Credentials(
            source_credentials=compute_engine.Credentials(),
            target_principal="target@example.iam.gserviceaccount.com",
            target_scopes=["https://www.googleapis.com/auth/devstorage.read_only"],
        )
        assert missing_impersonated.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert (
            missing_impersonated._is_regional_access_boundary_lookup_required() is False
        )

        mock_get_universe_domain.return_value = DEFAULT_UNIVERSE_DOMAIN
        confirmed_impersonated = Credentials(
            source_credentials=compute_engine.Credentials(),
            target_principal="target@example.iam.gserviceaccount.com",
            target_scopes=["https://www.googleapis.com/auth/devstorage.read_only"],
        )
        assert (
            confirmed_impersonated._is_regional_access_boundary_lookup_required()
            is True
        )

    def test_rab_lookup_skips_omitted_non_rab_and_custom_sources(self, monkeypatch):
        from google.auth import downscoped

        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        oauth_source = credentials.Credentials(token="access-token")
        downscoped_source = downscoped.Credentials(
            source_credentials=oauth_source,
            credential_access_boundary=downscoped.CredentialAccessBoundary(
                rules=[
                    downscoped.AccessBoundaryRule(
                        available_resource="//storage.googleapis.com/projects/_/buckets/b",
                        available_permissions=["inRole:roles/storage.objectViewer"],
                    )
                ]
            ),
        )
        custom_default_source = mock.Mock(universe_domain=DEFAULT_UNIVERSE_DOMAIN)
        custom_none_source = mock.Mock(universe_domain=None)
        custom_other_source = mock.Mock(universe_domain="example.com")

        for source, expected_universe in [
            (oauth_source, DEFAULT_UNIVERSE_DOMAIN),
            (downscoped_source, DEFAULT_UNIVERSE_DOMAIN),
            (custom_default_source, DEFAULT_UNIVERSE_DOMAIN),
            (custom_none_source, DEFAULT_UNIVERSE_DOMAIN),
            (custom_other_source, "example.com"),
        ]:
            impersonated = Credentials(
                source_credentials=source,
                target_principal="target@example.iam.gserviceaccount.com",
                target_scopes=["https://www.googleapis.com/auth/devstorage.read_only"],
            )
            assert impersonated.universe_domain == expected_universe
            assert impersonated._is_regional_access_boundary_lookup_required() is False

    @pytest.mark.parametrize(
        "iam_endpoint_override,expected_sign_url",
        [
            pytest.param(
                "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateAccessToken",
                "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:signBlob",
                id="full_generate_access_token_url",
            ),
            pytest.param(
                "https://iamcredentials.example.com/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateAccessToken?alt=json",
                "https://iamcredentials.example.com/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:signBlob?alt=json",
                id="full_url_with_query",
            ),
            pytest.param(
                "https://proxy.example.com/iam/",
                "https://proxy.example.com/iam/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:signBlob",
                id="proxy_base_url_with_path_prefix",
            ),
            pytest.param(
                "https://us-east1-iamcredentials.googleapis.com",
                "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:signBlob",
                id="origin_only_override",
            ),
        ],
    )
    def test_sign_bytes_uses_iam_endpoint_override(
        self,
        iam_endpoint_override,
        expected_sign_url,
        mock_authorizedsession_sign,
    ):
        creds = self.make_credentials(
            lifetime=None, iam_endpoint_override=iam_endpoint_override
        )
        signature = creds.sign_bytes(b"signed bytes")

        assert signature == b"signature"
        mock_authorizedsession_sign.assert_called_once_with(
            mock.ANY,
            "POST",
            expected_sign_url,
            None,
            json={"payload": "c2lnbmVkIGJ5dGVz", "delegates": []},
            headers={"Content-Type": "application/json"},
        )

    def test_sign_bytes_rejects_schemeless_iam_endpoint_override(self):
        creds = self.make_credentials(
            lifetime=None,
            iam_endpoint_override="us-east1-iamcredentials.googleapis.com",
        )
        with pytest.raises(
            exceptions.InvalidValue, match="Invalid iam_endpoint_override"
        ):
            creds.sign_bytes(b"signed bytes")

    @pytest.mark.parametrize(
        "iam_endpoint_override,expected_token_url",
        [
            pytest.param(
                "https://proxy.example.com/iam/",
                "https://proxy.example.com/iam/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateAccessToken",
                id="proxy_base_url_with_path_prefix",
            ),
            pytest.param(
                "https://us-east1-iamcredentials.googleapis.com",
                "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateAccessToken",
                id="origin_only_override",
            ),
        ],
    )
    def test_refresh_expands_iam_endpoint_override(
        self, iam_endpoint_override, expected_token_url, mock_donor_credentials
    ):
        creds = self.make_credentials(
            lifetime=None, iam_endpoint_override=iam_endpoint_override
        )
        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        request = self.make_request(
            data=json.dumps({"accessToken": "token", "expireTime": expire_time}),
            status=http_client.OK,
        )

        creds.refresh(request)

        assert creds.valid
        assert request.call_args[1]["url"] == expected_token_url

    def test_refresh_rejects_schemeless_iam_endpoint_override(
        self, mock_donor_credentials
    ):
        creds = self.make_credentials(
            lifetime=None,
            iam_endpoint_override="us-east1-iamcredentials.googleapis.com",
        )
        request = self.make_request(data="{}", status=http_client.OK)

        with pytest.raises(
            exceptions.InvalidValue, match="Invalid iam_endpoint_override"
        ):
            creds.refresh(request)

    def test_id_token_refresh_uses_iam_endpoint_override(
        self, mock_authorizedsession_idtoken
    ):
        override = (
            "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateAccessToken"
        )
        source = service_account.Credentials(
            SIGNER, "some@email.com", TOKEN_URI, universe_domain="example.com"
        )
        target_creds = self.make_credentials(
            lifetime=None, source_credentials=source, iam_endpoint_override=override
        )
        id_creds = impersonated_credentials.IDTokenCredentials(
            target_creds, target_audience="https://example.com"
        )
        request = mock.create_autospec(transport.Request)

        id_creds.refresh(request)

        assert id_creds.token == ID_TOKEN_DATA
        assert (
            mock_authorizedsession_idtoken.call_args[0][2]
            == "https://us-east1-iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/impersonated@project.iam.gserviceaccount.com:generateIdToken"
        )

    @pytest.mark.parametrize(
        "source_info",
        [
            pytest.param(
                IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO[
                    "source_credentials"
                ],
                id="authorized_user_source",
            ),
            pytest.param(
                SERVICE_ACCOUNT_INFO,
                id="service_account_source",
            ),
            pytest.param(
                EXTERNAL_ACCOUNT_AUTHORIZED_USER_INFO,
                id="external_account_authorized_user_source",
            ),
        ],
    )
    def test_from_impersonated_service_account_info_top_level_universe_domain(
        self, source_info
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        info["source_credentials"] = copy.deepcopy(source_info)
        info["universe_domain"] = "example.com"
        info["service_account_impersonation_url"] = (
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/some@email.com:generateAccessToken"
        )
        original_source = copy.deepcopy(info["source_credentials"])

        creds = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        )

        assert creds.universe_domain == "example.com"
        assert creds._source_credentials.universe_domain == "example.com"
        # Caller's source_credentials dict must not be mutated.
        assert info["source_credentials"] == original_source
        assert creds.with_quota_project("qp").universe_domain == "example.com"

        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        request = self.make_request(
            data=json.dumps({"accessToken": "token", "expireTime": expire_time}),
            status=http_client.OK,
        )
        with mock.patch.object(creds._source_credentials, "refresh"):
            creds._source_credentials.token = "source-token"
            creds._source_credentials.expiry = _helpers.utcnow() + datetime.timedelta(
                seconds=500
            )
            creds.refresh(request)

        assert (
            request.call_args[1]["url"] == "https://iamcredentials.example.com"
            "/v1/projects/-/serviceAccounts/some@email.com:generateAccessToken"
        )

    def test_from_impersonated_service_account_info_matching_universes(self):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        info["universe_domain"] = "example.com"
        info["source_credentials"]["universe_domain"] = "example.com"
        info["service_account_impersonation_url"] = (
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/some@email.com:generateAccessToken"
        )

        creds = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        )
        assert creds.universe_domain == "example.com"
        assert creds._source_credentials.universe_domain == "example.com"

    def test_from_impersonated_service_account_info_source_only_universe(self):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        info["source_credentials"]["universe_domain"] = "example.com"
        info["service_account_impersonation_url"] = (
            "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/some@email.com:generateAccessToken"
        )

        creds = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        )
        assert creds.universe_domain == "example.com"
        assert creds._source_credentials.universe_domain == "example.com"

    @pytest.mark.parametrize(
        "top_level_universe,source_universe,expected_match",
        [
            pytest.param(
                "googleapis.com",
                "other.com",
                "does not match the expected universe domain",
                id="top_level_conflicts_with_source",
            ),
            pytest.param(
                "",
                None,
                "must be a valid non-empty domain string",
                id="empty_top_level_universe",
            ),
            pytest.param(
                " example.com ",
                None,
                "must be a valid non-empty domain string",
                id="whitespace_top_level_universe",
            ),
            pytest.param(
                123,
                None,
                "must be a valid non-empty domain string",
                id="non_string_top_level_universe",
            ),
        ],
    )
    def test_from_impersonated_service_account_info_universe_validation_errors(
        self, top_level_universe, source_universe, expected_match
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        if top_level_universe is not None:
            info["universe_domain"] = top_level_universe
        if source_universe is not None:
            info["source_credentials"]["universe_domain"] = source_universe

        with pytest.raises(exceptions.InvalidValue, match=expected_match):
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )

    def test_constructor_universe_domain_validation(self):
        source = service_account.Credentials(
            SIGNER, "some@email.com", TOKEN_URI, universe_domain="example.com"
        )
        creds = impersonated_credentials.Credentials(
            source_credentials=source,
            target_principal=self.TARGET_PRINCIPAL,
            target_scopes=self.TARGET_SCOPES,
            universe_domain="example.com",
        )
        assert creds.universe_domain == "example.com"

        with pytest.raises(
            exceptions.InvalidValue,
            match="does not match the expected universe domain",
        ):
            impersonated_credentials.Credentials(
                source_credentials=source,
                target_principal=self.TARGET_PRINCIPAL,
                target_scopes=self.TARGET_SCOPES,
                universe_domain="other.com",
            )

        with pytest.raises(
            exceptions.InvalidValue,
            match="must be a valid non-empty domain string",
        ):
            impersonated_credentials.Credentials(
                source_credentials=source,
                target_principal=self.TARGET_PRINCIPAL,
                target_scopes=self.TARGET_SCOPES,
                universe_domain="   ",
            )

    def _refresh_impersonated_and_get_url(self, creds):
        expire_time = (
            _helpers.utcnow().replace(microsecond=0) + datetime.timedelta(seconds=500)
        ).isoformat("T") + "Z"
        request = self.make_request(
            data=json.dumps({"accessToken": "token", "expireTime": expire_time}),
            status=http_client.OK,
        )
        with mock.patch.object(creds._source_credentials, "refresh"):
            creds._source_credentials.token = "source-token"
            creds._source_credentials.expiry = _helpers.utcnow() + datetime.timedelta(
                seconds=500
            )
            creds.refresh(request)
        return request.call_args[1]["url"]

    def test_from_impersonated_service_account_info_default_url_preserves_mtls_path(
        self,
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        creds = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        )
        assert creds.universe_domain == "googleapis.com"
        assert creds._iam_endpoint_override is None
        assert (
            self._refresh_impersonated_and_get_url(creds)
            == info["service_account_impersonation_url"]
        )

    @pytest.mark.parametrize(
        "impersonation_url,expected_universe",
        [
            pytest.param(
                "https://iamcredentials.example.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="global_custom_universe",
            ),
            pytest.param(
                "https://iamcredentials.example.com./v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="trailing_dot_custom_universe",
            ),
            pytest.param(
                "https://us-east1-iamcredentials.example.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="dash_regional_custom_universe",
            ),
            pytest.param(
                "https://us-east1.iamcredentials.example.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="dot_regional_custom_universe",
            ),
            pytest.param(
                "https://iamcredentials.us-east1.rep.example.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="rep_custom_universe",
            ),
            pytest.param(
                "https://iamcredentials-ep1.p.example.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="psc_custom_universe",
            ),
            pytest.param(
                "https://iamcredentials.p.example.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="psc_plain_custom_universe",
            ),
            pytest.param(
                "https://iamcredentials.mtls.example.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="mtls_custom_universe",
            ),
        ],
    )
    def test_from_impersonated_service_account_info_infers_universe_from_url(
        self, impersonation_url, expected_universe
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        info["service_account_impersonation_url"] = impersonation_url

        creds = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        )
        assert creds.universe_domain == expected_universe
        assert creds._source_credentials.universe_domain == expected_universe
        assert creds._iam_endpoint_override == impersonation_url
        assert self._refresh_impersonated_and_get_url(creds) == impersonation_url

    @pytest.mark.parametrize(
        "top_level_universe,impersonation_url,expected_universe",
        [
            pytest.param(
                None,
                "https://us-east1-iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "googleapis.com",
                id="regional_default_universe",
            ),
            pytest.param(
                "googleapis.com",
                "https://iamcredentials.us-east1.rep.mtls.googleapis.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "googleapis.com",
                id="rep_mtls_default_universe",
            ),
            pytest.param(
                None,
                "https://iamcredentials.foo.googleapis.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "googleapis.com",
                id="extra_subdomain_default_universe",
            ),
            pytest.param(
                "googleapis.com",
                "https://iamcredentials.foo.googleapis.com/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "googleapis.com",
                id="extra_subdomain_explicit_default_universe",
            ),
            pytest.param(
                None,
                "https://proxy.internal.corp/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "googleapis.com",
                id="custom_proxy_with_omitted_universe",
            ),
            pytest.param(
                "googleapis.com",
                "https://proxy.internal.corp/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "googleapis.com",
                id="custom_proxy_with_default_universe",
            ),
            pytest.param(
                "example.com",
                "https://proxy.internal.corp/v1/projects/-"
                "/serviceAccounts/some@email.com:generateAccessToken",
                "example.com",
                id="custom_proxy_with_non_default_universe",
            ),
        ],
    )
    def test_from_impersonated_service_account_info_preserves_custom_origin(
        self, top_level_universe, impersonation_url, expected_universe
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        if top_level_universe is not None:
            info["universe_domain"] = top_level_universe
        info["service_account_impersonation_url"] = impersonation_url

        creds = (
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )
        )
        assert creds.universe_domain == expected_universe
        assert creds._iam_endpoint_override == impersonation_url
        assert self._refresh_impersonated_and_get_url(creds) == impersonation_url

    @pytest.mark.parametrize(
        "top_level_universe,source_universe,impersonation_url,expected_match",
        [
            pytest.param(
                "example.com",
                None,
                "https://iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "does not match the expected universe domain",
                id="non_default_universe_with_default_iam_url",
            ),
            pytest.param(
                "example.com",
                None,
                "https://iamcredentials.googleapis.com./v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "does not match the expected universe domain",
                id="non_default_universe_with_trailing_dot_default_iam_url",
            ),
            pytest.param(
                "example.com",
                None,
                "https://proxy.googleapis.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "cannot use default-universe impersonation URL host",
                id="non_default_universe_with_googleapis_proxy_url",
            ),
            pytest.param(
                "example.com",
                None,
                "https://proxy.googleapis.com./v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "cannot use default-universe impersonation URL host",
                id="non_default_universe_with_trailing_dot_googleapis_proxy",
            ),
            pytest.param(
                None,
                "googleapis.com",
                "https://iamcredentials.example.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "does not match the expected universe domain",
                id="source_universe_conflicts_with_url_universe",
            ),
            pytest.param(
                None,
                None,
                None,
                "Cannot extract target principal",
                id="missing_impersonation_url",
            ),
            pytest.param(
                None,
                None,
                "https://[invalid/v1/projects/-/serviceAccounts/sa@example.com:generateAccessToken",
                "Cannot extract target principal",
                id="malformed_ipv6_impersonation_url",
            ),
            pytest.param(
                None,
                None,
                "https://iamcredentials.googleapis.com:notaport/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "Cannot extract target principal",
                id="invalid_port_impersonation_url",
            ),
            pytest.param(
                None,
                None,
                "http://iamcredentials.example.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "Cannot extract target principal",
                id="plaintext_http_impersonation_url",
            ),
            pytest.param(
                None,
                None,
                "https://evil.com@iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "Cannot extract target principal",
                id="userinfo_in_impersonation_url",
            ),
            pytest.param(
                None,
                None,
                "https://iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken#frag",
                "Cannot extract target principal",
                id="fragment_in_impersonation_url",
            ),
            pytest.param(
                None,
                None,
                "https://iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken\t",
                "Cannot extract target principal",
                id="whitespace_in_impersonation_url",
            ),
            pytest.param(
                None,
                None,
                "https://iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/sa\x00@example.com:generateAccessToken",
                "Cannot extract target principal",
                id="control_char_in_impersonation_url",
            ),
            pytest.param(
                "example.com",
                None,
                "https://iamcredentials.googleapis.com\\bypass/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken",
                "Cannot extract target principal",
                id="backslash_in_impersonation_url_authority",
            ),
            pytest.param(
                None,
                None,
                "https://iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/sa@example.com:generateAccessToken:extra",
                "Cannot extract target principal",
                id="trailing_junk_after_action",
            ),
            pytest.param(
                None,
                None,
                "https://iamcredentials.googleapis.com/v1/projects/-"
                "/serviceAccounts/:generateAccessToken",
                "Cannot extract target principal",
                id="empty_target_principal_in_url",
            ),
            pytest.param(
                None,
                None,
                "https://./v1/projects/-/serviceAccounts/sa@example.com:generateAccessToken",
                "Cannot extract target principal",
                id="dot_only_host_in_url",
            ),
        ],
    )
    def test_from_impersonated_service_account_info_url_validation_errors(
        self, top_level_universe, source_universe, impersonation_url, expected_match
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        if top_level_universe is not None:
            info["universe_domain"] = top_level_universe
        if source_universe is not None:
            info["source_credentials"]["universe_domain"] = source_universe
        info["service_account_impersonation_url"] = impersonation_url

        with pytest.raises(exceptions.InvalidValue, match=expected_match):
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )

    @pytest.mark.parametrize("source_credentials_value", [None, "invalid"])
    def test_from_impersonated_service_account_info_missing_source_credentials(
        self, source_credentials_value
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        if source_credentials_value is None:
            info.pop("source_credentials", None)
        else:
            info["source_credentials"] = source_credentials_value

        with pytest.raises(
            exceptions.InvalidValue,
            match="The 'source_credentials' field is required",
        ):
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )

    @pytest.mark.parametrize(
        "top_level_universe,source_universe",
        [
            pytest.param(None, "", id="empty_source_universe"),
            pytest.param("googleapis.com", "", id="default_top_level_empty_source"),
            pytest.param("example.com", "", id="custom_top_level_empty_source"),
            pytest.param(None, "   ", id="whitespace_source_universe"),
            pytest.param(
                None, "googleapis.com@testdomain.com", id="userinfo_injection_source"
            ),
            pytest.param(None, 123, id="non_string_source_universe"),
        ],
    )
    def test_from_impersonated_service_account_info_invalid_source_universe_domain(
        self, top_level_universe, source_universe
    ):
        info = copy.deepcopy(IMPERSONATED_SERVICE_ACCOUNT_AUTHORIZED_USER_SOURCE_INFO)
        if top_level_universe is None:
            info.pop("universe_domain", None)
        else:
            info["universe_domain"] = top_level_universe
        info["source_credentials"]["universe_domain"] = source_universe

        with pytest.raises(
            exceptions.InvalidValue,
            match="must be a valid non-empty domain string",
        ):
            impersonated_credentials.Credentials.from_impersonated_service_account_info(
                info
            )

    @pytest.mark.parametrize(
        "invalid_source_universe",
        [
            pytest.param("   ", id="whitespace"),
            pytest.param("googleapis.com@testdomain.com", id="userinfo_injection"),
        ],
    )
    def test_constructor_invalid_source_universe_domain_when_universe_omitted(
        self, invalid_source_universe
    ):
        source = mock.Mock(spec=["universe_domain", "refresh", "apply", "token_state"])
        source.universe_domain = invalid_source_universe
        source.token_state = auth_credentials.TokenState.FRESH

        with pytest.raises(
            exceptions.InvalidValue,
            match="must be a valid non-empty domain string",
        ):
            impersonated_credentials.Credentials(
                source_credentials=source,
                target_principal=self.TARGET_PRINCIPAL,
                target_scopes=self.TARGET_SCOPES,
            )

    def test_impersonated_credentials_source_universe_none_defaults_to_default_universe(
        self,
    ):
        source = mock.Mock(spec=["universe_domain", "refresh", "apply", "token_state"])
        source.universe_domain = None
        source.token_state = auth_credentials.TokenState.FRESH

        creds = impersonated_credentials.Credentials(
            source_credentials=source,
            target_principal=self.TARGET_PRINCIPAL,
            target_scopes=self.TARGET_SCOPES,
        )

        assert creds.universe_domain == auth_credentials.DEFAULT_UNIVERSE_DOMAIN
