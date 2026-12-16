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
import base64
import datetime
import json
import re
import sys
from unittest import mock

import pytest  # type: ignore
import responses  # type: ignore

from google.auth import (
    _helpers,
    environment_vars,
    exceptions,
    iam,
    jwt,
    metrics,
    transport,
)
from google.auth import credentials as base_credentials
from google.auth.compute_engine import credentials
from google.auth.transport import _http_client, requests
from tests import conftest

SAMPLE_ID_TOKEN_EXP = 1584393400

# header: {"alg": "RS256", "typ": "JWT", "kid": "1"}
# payload: {"iss": "issuer", "iat": 1584393348, "sub": "subject",
#   "exp": 1584393400,"aud": "audience"}
SAMPLE_ID_TOKEN = (
    b"eyJhbGciOiAiUlMyNTYiLCAidHlwIjogIkpXVCIsICJraWQiOiAiMSJ9."
    b"eyJpc3MiOiAiaXNzdWVyIiwgImlhdCI6IDE1ODQzOTMzNDgsICJzdWIiO"
    b"iAic3ViamVjdCIsICJleHAiOiAxNTg0MzkzNDAwLCAiYXVkIjogImF1ZG"
    b"llbmNlIn0."
    b"OquNjHKhTmlgCk361omRo18F_uY-7y0f_AmLbzW062Q1Zr61HAwHYP5FM"
    b"316CK4_0cH8MUNGASsvZc3VqXAqub6PUTfhemH8pFEwBdAdG0LhrNkU0H"
    b"WN1YpT55IiQ31esLdL5q-qDsOPpNZJUti1y1lAreM5nIn2srdWzGXGs4i"
    b"TRQsn0XkNUCL4RErpciXmjfhMrPkcAjKA-mXQm2fa4jmTlEZFqFmUlym1"
    b"ozJ0yf5grjN6AslN4OGvAv1pS-_Ko_pGBS6IQtSBC6vVKCUuBfaqNjykg"
    b"bsxbLa6Fp0SYeYwO8ifEnkRvasVpc1WTQqfRB2JCj5pTBDzJpIpFCMmnQ"
)

ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE = "gl-python/<python-version> auth/<library-version> auth-request-type/at cred-type/mds"
ID_TOKEN_REQUEST_METRICS_HEADER_VALUE = "gl-python/<python-version> auth/<library-version> auth-request-type/it cred-type/mds"
FAKE_SERVICE_ACCOUNT_EMAIL = "foo@project.iam.gserviceaccount.com"
FAKE_QUOTA_PROJECT_ID = "fake-quota-project"
FAKE_SCOPES = ["scope1", "scope2"]
FAKE_DEFAULT_SCOPES = ["scope3", "scope4"]
FAKE_UNIVERSE_DOMAIN = "fake-universe-domain"


class TestCredentials(object):
    credentials = None
    credentials_with_all_fields = None

    @pytest.fixture(autouse=True)
    def credentials_fixture(self):
        self.credentials = credentials.Credentials()
        self.credentials_with_all_fields = credentials.Credentials(
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            quota_project_id=FAKE_QUOTA_PROJECT_ID,
            scopes=FAKE_SCOPES,
            default_scopes=FAKE_DEFAULT_SCOPES,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )

    def test_get_cred_info(self):
        assert self.credentials.get_cred_info() == {
            "credential_source": "metadata server",
            "credential_type": "VM credentials",
            "principal": "default",
        }

    def test_default_state(self):
        assert not self.credentials.valid
        # Expiration hasn't been set yet
        assert not self.credentials.expired
        # Scopes are needed
        assert self.credentials.requires_scopes
        # Service account email hasn't been populated
        assert self.credentials.service_account_email == "default"
        # No quota project
        assert not self.credentials._quota_project_id
        # Universe domain is unset and not cached
        assert self.credentials._universe_domain is None
        assert not self.credentials._universe_domain_cached

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=datetime.datetime.min + _helpers.REFRESH_THRESHOLD,
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_success(self, get, utcnow):
        get.side_effect = [
            {
                # First request is for sevice account info.
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            },
            {
                # Second request is for the token.
                "access_token": "token",
                "expires_in": 500,
            },
        ]

        # Refresh credentials
        self.credentials.refresh(None)

        # Check that the credentials have the token and proper expiration
        assert self.credentials.token == "token"
        assert self.credentials.expiry == (utcnow() + datetime.timedelta(seconds=500))

        # Check the credential info
        assert (
            self.credentials.service_account_email
            == "service-account@project.iam.gserviceaccount.com"
        )
        assert self.credentials._scopes == ["one", "two"]

        # Check that the credentials are valid (have a token and are not
        # expired)
        assert self.credentials.valid

    @mock.patch(
        "google.auth.metrics.token_request_access_token_mds",
        return_value=ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE,
    )
    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=datetime.datetime.min + _helpers.REFRESH_THRESHOLD,
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_success_with_scopes(self, get, utcnow, mock_metrics_header_value):
        get.side_effect = [
            {
                # First request is for sevice account info.
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            },
            {
                # Second request is for the token.
                "access_token": "token",
                "expires_in": 500,
            },
        ]

        # Refresh credentials
        scopes = ["three", "four"]
        self.credentials = self.credentials.with_scopes(scopes)
        self.credentials.refresh(None)

        # Check that the credentials have the token and proper expiration
        assert self.credentials.token == "token"
        assert self.credentials.expiry == (utcnow() + datetime.timedelta(seconds=500))

        # Check the credential info
        assert (
            self.credentials.service_account_email
            == "service-account@project.iam.gserviceaccount.com"
        )
        assert self.credentials._scopes == scopes

        # Check that the credentials are valid (have a token and are not
        # expired)
        assert self.credentials.valid

        kwargs = get.call_args[1]
        assert kwargs["params"] == {"scopes": "three,four"}
        assert kwargs["headers"] == {
            "x-goog-api-client": ACCESS_TOKEN_REQUEST_METRICS_HEADER_VALUE
        }

    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_no_email(self, get):
        get.return_value = {
            # No "email" field.
            "scopes": ["one", "two"]
        }

        with pytest.raises(exceptions.RefreshError) as excinfo:
            self.credentials.refresh(None)

        assert excinfo.match(r"missing 'email' field")

    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_error(self, get):
        get.side_effect = exceptions.TransportError("http error")

        with pytest.raises(exceptions.RefreshError) as excinfo:
            self.credentials.refresh(None)

        assert excinfo.match(r"http error")

    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_before_request_refreshes(self, get):
        get.side_effect = [
            {
                # First request is for sevice account info.
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": "one two",
            },
            {
                # Second request is for the token.
                "access_token": "token",
                "expires_in": 500,
            },
            "googleapis.com",
        ]

        # Credentials should start as invalid
        assert not self.credentials.valid

        # before_request should cause a refresh
        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials.before_request(request, "GET", "http://example.com?a=1#3", {})

        # The refresh endpoint should've been called.
        assert get.called

        # Credentials should now be valid.
        assert self.credentials.valid

    def test_with_quota_project(self):
        creds = self.credentials_with_all_fields.with_quota_project("project-foo")

        assert creds._quota_project_id == "project-foo"
        assert creds._service_account_email == FAKE_SERVICE_ACCOUNT_EMAIL
        assert creds._scopes == FAKE_SCOPES
        assert creds._default_scopes == FAKE_DEFAULT_SCOPES
        assert creds.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert creds._universe_domain_cached

    def test_with_scopes(self):
        scopes = ["one", "two"]
        creds = self.credentials_with_all_fields.with_scopes(scopes)

        assert creds._scopes == scopes
        assert creds._quota_project_id == FAKE_QUOTA_PROJECT_ID
        assert creds._service_account_email == FAKE_SERVICE_ACCOUNT_EMAIL
        assert creds._default_scopes is None
        assert creds.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert creds._universe_domain_cached

    def test_with_universe_domain(self):
        creds = self.credentials_with_all_fields.with_universe_domain("universe_domain")

        assert creds._scopes == FAKE_SCOPES
        assert creds._quota_project_id == FAKE_QUOTA_PROJECT_ID
        assert creds._service_account_email == FAKE_SERVICE_ACCOUNT_EMAIL
        assert creds._default_scopes == FAKE_DEFAULT_SCOPES
        assert creds.universe_domain == "universe_domain"
        assert creds._universe_domain_cached

    @pytest.mark.parametrize("bad_universe", conftest.INVALID_UNIVERSE_DOMAINS)
    def test_with_universe_domain_invalid(self, bad_universe):
        with pytest.raises(
            exceptions.InvalidValue,
            match=conftest.INVALID_UNIVERSE_DOMAIN_MATCH,
        ):
            self.credentials.with_universe_domain(bad_universe)

    @pytest.mark.parametrize(
        "clone_fn",
        [
            pytest.param(
                lambda creds: creds.with_quota_project("project-foo"),
                id="with_quota_project",
            ),
            pytest.param(
                lambda creds: creds.with_scopes(["one"]),
                id="with_scopes",
            ),
            pytest.param(
                lambda creds: creds.with_universe_domain("googleapis.com"),
                id="with_universe_domain_default",
            ),
            pytest.param(
                lambda creds: creds.with_universe_domain("GoogleApis.Com"),
                id="with_universe_domain_mixed_case",
            ),
        ],
    )
    def test_clone_preserves_rab_state_in_default_universe(self, clone_fn):
        default_creds = credentials.Credentials(universe_domain="googleapis.com")
        rab_data = conftest.make_regional_access_boundary_data()
        default_creds._rab_manager._data = rab_data
        default_creds._rab_manager._use_blocking_regional_access_boundary_lookup = True

        cloned = clone_fn(default_creds)

        assert cloned._rab_manager._data == rab_data
        assert cloned._rab_manager._use_blocking_regional_access_boundary_lookup is True
        assert cloned._rab_manager is not default_creds._rab_manager

    def test_with_trust_boundary_returns_copy_preserving_rab_state(self):
        default_creds = credentials.Credentials(universe_domain="googleapis.com")
        rab_data = conftest.make_regional_access_boundary_data()
        default_creds._rab_manager._data = rab_data
        default_creds._rab_manager._use_blocking_regional_access_boundary_lookup = True

        with pytest.warns(DeprecationWarning):
            cloned = default_creds.with_trust_boundary({})

        assert cloned._rab_manager._data == rab_data
        assert cloned._rab_manager._use_blocking_regional_access_boundary_lookup is True
        assert cloned._rab_manager is not default_creds._rab_manager

    def test_with_universe_domain_resets_rab_state_for_non_default_universe(self):
        default_creds = credentials.Credentials(universe_domain="googleapis.com")
        default_creds._rab_manager._data = conftest.make_regional_access_boundary_data()
        default_creds._rab_manager._use_blocking_regional_access_boundary_lookup = True

        non_default = default_creds.with_universe_domain("example.com")

        assert non_default._rab_manager is not default_creds._rab_manager
        assert non_default._rab_manager._data.encoded_locations is None
        assert non_default._rab_manager._data.expiry is None
        assert (
            non_default._rab_manager._use_blocking_regional_access_boundary_lookup
            is False
        )

    def test_clone_uncached_credentials_preserves_rab_state_without_lookup(self):
        uncached = credentials.Credentials()
        rab_data = conftest.make_regional_access_boundary_data()
        uncached._rab_manager._data = rab_data
        uncached._rab_manager._use_blocking_regional_access_boundary_lookup = True

        with mock.patch(
            "google.auth.compute_engine._metadata._get_explicit_universe_domain",
            side_effect=AssertionError("metadata server should not be queried"),
        ) as mock_get_universe:
            uncached_copy = uncached.with_quota_project("project-foo")

        mock_get_universe.assert_not_called()
        assert uncached_copy._rab_manager._data == rab_data
        assert (
            uncached_copy._rab_manager._use_blocking_regional_access_boundary_lookup
            is True
        )
        assert not uncached_copy._universe_domain_cached

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        return_value="googleapis.com",
    )
    def test_token_usage_metrics(self, mock_get_universe_domain):
        self.credentials.token = "token"
        self.credentials.expiry = None

        headers = {}
        self.credentials.before_request(mock.Mock(), None, None, headers)
        assert headers["authorization"] == "Bearer token"
        assert headers["x-goog-api-client"] == "cred-type/mds"

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        return_value="fake_universe_domain",
    )
    def test_universe_domain(self, get_universe_domain):
        # Check the default state
        assert not self.credentials._universe_domain_cached
        assert self.credentials._universe_domain is None

        # calling the universe_domain property should trigger a call to
        # get_universe_domain to fetch the value. The value should be cached.
        assert self.credentials.universe_domain == "fake_universe_domain"
        assert self.credentials._universe_domain == "fake_universe_domain"
        assert self.credentials._universe_domain_cached
        get_universe_domain.assert_called_once()

        # calling the universe_domain property the second time should use the
        # cached value instead of calling get_universe_domain
        assert self.credentials.universe_domain == "fake_universe_domain"
        get_universe_domain.assert_called_once()

    @mock.patch("google.auth.compute_engine._metadata._get_explicit_universe_domain")
    def test_user_provided_universe_domain(self, get_universe_domain):
        assert self.credentials_with_all_fields.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert self.credentials_with_all_fields._universe_domain_cached

        # Since user provided universe_domain, we will not call the universe
        # domain endpoint.
        get_universe_domain.assert_not_called()

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    def test_build_regional_access_boundary_lookup_url_default_email(
        self, mock_get_service_account_info
    ):
        mock_get_service_account_info.return_value = {
            "email": "resolved-email@project.iam.gserviceaccount.com"
        }
        creds = self.credentials
        creds._universe_domain_cached = True
        mock_request = mock.Mock()
        url = creds._build_regional_access_boundary_lookup_url(request=mock_request)

        mock_get_service_account_info.assert_called_once_with(mock_request, "default")
        expected_url_standard = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/resolved-email@project.iam.gserviceaccount.com/allowedLocations"
        expected_url_mtls = "https://iamcredentials.mtls.googleapis.com/v1/projects/-/serviceAccounts/resolved-email@project.iam.gserviceaccount.com/allowedLocations"
        assert url in (expected_url_standard, expected_url_mtls)

    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_build_regional_access_boundary_lookup_url_http_client_request(
        self, mock_get
    ):
        mock_get.return_value = {
            "email": "resolved-email@project.iam.gserviceaccount.com"
        }
        creds = self.credentials
        creds._universe_domain_cached = True

        from google.auth.transport import _http_client

        req = _http_client.Request()

        url = creds._build_regional_access_boundary_lookup_url(request=req)

        expected_url_standard = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/resolved-email@project.iam.gserviceaccount.com/allowedLocations"
        expected_url_mtls = "https://iamcredentials.mtls.googleapis.com/v1/projects/-/serviceAccounts/resolved-email@project.iam.gserviceaccount.com/allowedLocations"
        assert url in (expected_url_standard, expected_url_mtls)

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
    )
    def test_build_regional_access_boundary_lookup_url_explicit_email_standard(
        self, mock_get_universe_domain, mock_get_service_account_info, monkeypatch
    ):
        from google.auth.transport import _mtls_helper

        # Mock check_use_client_cert to return False
        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: False)

        # Test with an explicit service account email, no resolution needed
        creds = self.credentials
        creds._service_account_email = FAKE_SERVICE_ACCOUNT_EMAIL
        mock_get_universe_domain.return_value = "googleapis.com"

        url = creds._build_regional_access_boundary_lookup_url()

        mock_get_service_account_info.assert_not_called()
        expected_url = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/foo@project.iam.gserviceaccount.com/allowedLocations"
        assert url == expected_url

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
    )
    def test_build_regional_access_boundary_lookup_url_explicit_email_mtls(
        self, mock_get_universe_domain, mock_get_service_account_info, monkeypatch
    ):
        from google.auth.transport import _mtls_helper

        # Mock check_use_client_cert to return True
        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: True)

        # Test with an explicit service account email, no resolution needed
        creds = self.credentials
        creds._service_account_email = FAKE_SERVICE_ACCOUNT_EMAIL
        mock_get_universe_domain.return_value = "googleapis.com"

        url = creds._build_regional_access_boundary_lookup_url()

        mock_get_service_account_info.assert_not_called()
        expected_url = "https://iamcredentials.mtls.googleapis.com/v1/projects/-/serviceAccounts/foo@project.iam.gserviceaccount.com/allowedLocations"
        assert url == expected_url

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    def test_build_regional_access_boundary_lookup_url_get_service_account_info_fails(
        self, mock_get_service_account_info, mock_get_universe_domain
    ):
        mock_get_service_account_info.side_effect = exceptions.TransportError(
            "Metadata server error"
        )
        creds = self.credentials
        url = creds._build_regional_access_boundary_lookup_url()
        assert url is None
        mock_get_service_account_info.assert_called_once()

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    def test_build_regional_access_boundary_lookup_url_no_email(
        self, mock_get_service_account_info
    ):
        # Test with default service account email, which needs resolution, but metadata
        # returns no email.
        creds = self.credentials
        creds._service_account_email = "default"
        mock_get_service_account_info.return_value = {"scopes": ["one", "two"]}

        url = creds._build_regional_access_boundary_lookup_url()
        assert url is None

    def test_is_regional_access_boundary_lookup_required(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        creds = self.credentials
        creds._universe_domain = "googleapis.com"
        creds._universe_domain_cached = True

        # Valid email formats should pass.
        creds._service_account_email = "my-sa@my-project.iam.gserviceaccount.com"
        assert creds._is_regional_access_boundary_lookup_required() is True

        # GCE default email placeholder should pass to allow dynamic resolution.
        creds._service_account_email = "default"
        assert creds._is_regional_access_boundary_lookup_required() is True

        # Lookup for non-email based identities should be skipped.
        creds._service_account_email = "my-gcp-project.svc.id.goog"
        assert creds._is_regional_access_boundary_lookup_required() is False

        creds._service_account_email = "principal://iam.googleapis.com/projects/1234567890/locations/global/workloadIdentityPools/my-project.svc.id.goog/subject/ns/my-namespace/sa/my-kubernetes-sa"
        assert creds._is_regional_access_boundary_lookup_required() is False

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
    )
    def test_rab_lookup_skipped_when_metadata_universe_domain_missing(
        self, mock_get_universe_domain, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        mock_get_universe_domain.return_value = None
        creds = credentials.Credentials()

        assert creds._is_regional_access_boundary_lookup_required() is False
        assert creds.universe_domain == "googleapis.com"
        assert (
            creds.with_scopes(["scope"])._is_regional_access_boundary_lookup_required()
            is False
        )
        mock_get_universe_domain.assert_called_once()

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
    )
    def test_rab_lookup_allowed_when_metadata_confirms_default_universe(
        self, mock_get_universe_domain, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        mock_get_universe_domain.return_value = "googleapis.com"
        creds = credentials.Credentials()

        assert creds._is_regional_access_boundary_lookup_required() is True
        mock_get_universe_domain.assert_called_once()

    def test_build_regional_access_boundary_lookup_url_with_invalid_email(self):
        creds = self.credentials
        creds._universe_domain_cached = True

        # Set a non-email identity.
        creds._service_account_email = "my-gcp-project.svc.id.goog"
        url = creds._build_regional_access_boundary_lookup_url()
        assert url is None

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    def test_regional_access_boundary_disabled_state_transitions(
        self, mock_get_service_account_info, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        mock_get_service_account_info.return_value = {
            "email": "spiffe://trust-domain/ns/ns/sa/sa",
            "scopes": ["one", "two"],
        }
        creds = self.credentials
        creds._universe_domain = "googleapis.com"
        creds._universe_domain_cached = True
        creds._service_account_email = "default"

        # Initially, GCE 'default' placeholder passes the pre-check
        assert not creds._rab_disabled
        assert creds._is_regional_access_boundary_lookup_required() is True

        # Resolving a non-email identity should disable RAB lookup
        url = creds._build_regional_access_boundary_lookup_url()
        assert url is None
        assert creds._rab_disabled is True

        # Subsequent check calls should return False early
        assert creds._is_regional_access_boundary_lookup_required() is False

    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes"
    )
    @mock.patch(
        "google.auth._agent_identity_utils.should_request_bound_token",
        return_value=True,
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_with_agent_identity(
        self,
        mock_metadata_get,
        mock_should_request,
        mock_get_cert_and_bytes,
    ):
        mock_cert = mock.sentinel.cert
        mock_cert_bytes = b"cert_content"
        mock_get_cert_and_bytes.return_value = (mock_cert, mock_cert_bytes)

        mock_metadata_get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            },
            {"access_token": "token", "expires_in": 500},
        ]

        self.credentials.refresh(None)

        assert self.credentials.token == "token"
        mock_get_cert_and_bytes.assert_called_once()
        mock_should_request.assert_called_once_with(mock_cert)
        kwargs = mock_metadata_get.call_args[1]
        assert kwargs["params"] == {
            "scopes": "one,two",
        }
        assert kwargs["method"] == "POST"
        assert kwargs["body"] == json.dumps(
            {"certificate_chain": mock_cert_bytes.decode("utf-8")}
        ).encode("utf-8")
        assert kwargs["headers"]["Content-Type"] == "application/json"

    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes"
    )
    @mock.patch(
        "google.auth._agent_identity_utils.should_request_bound_token",
        return_value=False,
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_with_agent_identity_opt_out_or_not_agent(
        self,
        mock_metadata_get,
        mock_should_request,
        mock_get_cert_and_bytes,
    ):
        mock_metadata_get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            },
            {"access_token": "token", "expires_in": 500},
        ]

        mock_cert = mock.sentinel.cert
        mock_cert_bytes = b"cert_content"
        mock_get_cert_and_bytes.return_value = (mock_cert, mock_cert_bytes)

        self.credentials.refresh(None)

        assert self.credentials.token == "token"
        mock_get_cert_and_bytes.assert_called_once()
        mock_should_request.assert_called_once_with(mock_cert)
        kwargs = mock_metadata_get.call_args[1]
        assert kwargs["method"] == "GET"
        assert kwargs["body"] is None
        assert "Content-Type" not in kwargs["headers"]

    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes"
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_without_agent_identity_certificate(
        self,
        mock_metadata_get,
        mock_get_cert_and_bytes,
    ):
        mock_metadata_get.side_effect = [
            {"email": "service-account@example.com", "scopes": ["one", "two"]},
            {"access_token": "token", "expires_in": 500},
        ]

        mock_get_cert_and_bytes.return_value = (None, None)

        self.credentials.refresh(None)

        assert self.credentials.token == "token"
        mock_get_cert_and_bytes.assert_called_once()
        kwargs = mock_metadata_get.call_args[1]
        assert kwargs["method"] == "GET"
        assert kwargs["body"] is None
        assert "Content-Type" not in kwargs["headers"]

    def test_set_blocking_regional_access_boundary_lookup(self):
        creds = self.credentials
        assert not creds._rab_manager._use_blocking_regional_access_boundary_lookup

        new_creds = creds._set_blocking_regional_access_boundary_lookup()
        assert creds._rab_manager._use_blocking_regional_access_boundary_lookup
        assert new_creds is creds

    @responses.activate
    def test_before_request_skips_rab_when_disabled_by_env_var(
        self, monkeypatch, tmp_path
    ):
        monkeypatch.setenv(environment_vars.CLOUD_SDK_CONFIG_DIR, str(tmp_path))
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "false",
        )
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={"email": "service-account@project.iam.gserviceaccount.com"},
        )
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/token",
            status=200,
            content_type="application/json",
            json={"access_token": "mds-token", "expires_in": 500},
        )

        creds = credentials.Credentials()
        creds._set_blocking_regional_access_boundary_lookup()
        headers = {}
        creds.before_request(
            requests.Request(), "GET", "https://storage.googleapis.com", headers
        )

        assert headers["authorization"] == "Bearer mds-token"
        assert "x-allowed-locations" not in headers
        assert [call.request.url for call in responses.calls] == [
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/token",
        ]


class TestIDTokenCredentials(object):
    credentials = None

    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_default_state(self, get):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scope": ["one", "two"],
            }
        ]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://example.com"
        )

        assert not self.credentials.valid
        # Expiration hasn't been set yet
        assert not self.credentials.expired
        # Service account email hasn't been populated
        assert (
            self.credentials.service_account_email
            == "service-account@project.iam.gserviceaccount.com"
        )
        # Signer is initialized
        assert self.credentials.signer
        assert (
            self.credentials.signer_email
            == "service-account@project.iam.gserviceaccount.com"
        )
        # No quota project
        assert not self.credentials._quota_project_id

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_make_authorization_grant_assertion(self, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            }
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://audience.com"
        )

        # Generate authorization grant:
        token = self.credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, verify=False)

        # The JWT token signature is 'signature' encoded in base 64:
        assert token.endswith(b".c2lnbmF0dXJl")

        # Check that the credentials have the token and proper expiration
        assert payload == {
            "aud": "https://www.googleapis.com/oauth2/v4/token",
            "exp": 3600,
            "iat": 0,
            "iss": "service-account@project.iam.gserviceaccount.com",
            "target_audience": "https://audience.com",
        }

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_with_service_account(self, sign, get, utcnow):
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            service_account_email="service-account@other.com",
        )

        # Generate authorization grant:
        token = self.credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, verify=False)

        # The JWT token signature is 'signature' encoded in base 64:
        assert token.endswith(b".c2lnbmF0dXJl")

        # Check that the credentials have the token and proper expiration
        assert payload == {
            "aud": "https://www.googleapis.com/oauth2/v4/token",
            "exp": 3600,
            "iat": 0,
            "iss": "service-account@other.com",
            "target_audience": "https://audience.com",
        }

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_additional_claims(self, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            }
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            additional_claims={"foo": "bar"},
        )

        # Generate authorization grant:
        token = self.credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, verify=False)

        # The JWT token signature is 'signature' encoded in base 64:
        assert token.endswith(b".c2lnbmF0dXJl")

        # Check that the credentials have the token and proper expiration
        assert payload == {
            "aud": "https://www.googleapis.com/oauth2/v4/token",
            "exp": 3600,
            "iat": 0,
            "iss": "service-account@project.iam.gserviceaccount.com",
            "target_audience": "https://audience.com",
            "foo": "bar",
        }

    def test_token_uri(self):
        request = mock.create_autospec(transport.Request, instance=True)

        self.credentials = credentials.IDTokenCredentials(
            request=request,
            signer=mock.Mock(),
            service_account_email="foo@project.iam.gserviceaccount.com",
            target_audience="https://audience.com",
        )
        assert self.credentials._token_uri == credentials._DEFAULT_TOKEN_URI

        self.credentials = credentials.IDTokenCredentials(
            request=request,
            signer=mock.Mock(),
            service_account_email="foo@project.iam.gserviceaccount.com",
            target_audience="https://audience.com",
            token_uri="https://example.com/token",
        )
        assert self.credentials._token_uri == "https://example.com/token"

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_with_target_audience(self, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            }
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://audience.com"
        )
        self.credentials = self.credentials.with_target_audience("https://actually.not")

        # Generate authorization grant:
        token = self.credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, verify=False)

        # The JWT token signature is 'signature' encoded in base 64:
        assert token.endswith(b".c2lnbmF0dXJl")

        # Check that the credentials have the token and proper expiration
        assert payload == {
            "aud": "https://www.googleapis.com/oauth2/v4/token",
            "exp": 3600,
            "iat": 0,
            "iss": "service-account@project.iam.gserviceaccount.com",
            "target_audience": "https://actually.not",
        }

        # Check that the signer have been initialized with a Request object
        assert isinstance(self.credentials._signer._request, transport.Request)

    @responses.activate
    def test_with_target_audience_integration(self):
        """Test that it is possible to refresh credentials
        generated from `with_target_audience`.

        Instead of mocking the methods, the HTTP responses
        have been mocked.
        """

        # mock information about credentials
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={
                "scopes": "email",
                "email": "service-account@project.iam.gserviceaccount.com",
                "aliases": ["default"],
            },
        )

        # mock information about universe_domain
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/universe/"
            "universe-domain",
            status=200,
            content_type="application/json",
            json={},
        )

        # mock allowedLocations for Regional Access Boundary
        responses.add(
            responses.GET,
            re.compile(r".*/allowedLocations$"),
            status=200,
            content_type="application/json",
            json={"encodedLocations": "0xABC"},
        )

        # mock token for credentials
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/token",
            status=200,
            content_type="application/json",
            json={
                "access_token": "some-token",
                "expires_in": 3210,
                "token_type": "Bearer",
            },
        )

        # mock sign blob endpoint
        signature = base64.b64encode(b"some-signature").decode("utf-8")
        responses.add(
            responses.POST,
            re.compile(
                r"https://iamcredentials\.(mtls\.)?googleapis\.com/v1/projects/-/"
                r"serviceAccounts/service-account@project\.iam\.gserviceaccount\.com:signBlob"
            ),
            status=200,
            content_type="application/json",
            json={"keyId": "some-key-id", "signedBlob": signature},
        )

        id_token = "{}.{}.{}".format(
            base64.b64encode(b'{"some":"some"}').decode("utf-8"),
            base64.b64encode(b'{"exp": 3210}').decode("utf-8"),
            base64.b64encode(b"token").decode("utf-8"),
        )

        # mock id token endpoint
        responses.add(
            responses.POST,
            "https://www.googleapis.com/oauth2/v4/token",
            status=200,
            content_type="application/json",
            json={"id_token": id_token, "expiry": 3210},
        )

        self.credentials = credentials.IDTokenCredentials(
            request=requests.Request(),
            service_account_email="service-account@project.iam.gserviceaccount.com",
            target_audience="https://audience.com",
        )

        self.credentials = self.credentials.with_target_audience("https://actually.not")

        self.credentials.refresh(requests.Request())

        assert self.credentials.token is not None

    @pytest.mark.parametrize("bind_id_token", [None, True])
    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes"
    )
    @mock.patch(
        "google.auth._agent_identity_utils.should_request_bound_token",
        return_value=True,
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_with_agent_identity(
        self,
        mock_metadata_get,
        mock_should_request,
        mock_get_cert_and_bytes,
        bind_id_token,
    ):
        mock_metadata_get.side_effect = [
            {"email": "service-account@example.com", "scopes": ["one", "two"]},
            SAMPLE_ID_TOKEN,
        ]

        mock_cert = mock.sentinel.cert
        mock_cert_bytes = b"cert_content"
        mock_get_cert_and_bytes.return_value = (mock_cert, mock_cert_bytes)

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            use_metadata_identity_endpoint=True,
            bind_id_token=bind_id_token,
        )

        self.credentials.refresh(None)

        assert self.credentials.token == SAMPLE_ID_TOKEN
        mock_get_cert_and_bytes.assert_called_once()
        mock_should_request.assert_called_once_with(mock_cert)

        kwargs = mock_metadata_get.call_args[1]
        assert kwargs["method"] == "POST"
        assert kwargs["body"] == json.dumps(
            {"certificate_chain": mock_cert_bytes.decode("utf-8")}
        ).encode("utf-8")
        assert kwargs["headers"]["Content-Type"] == "application/json"
        assert (
            kwargs["headers"][metrics.API_CLIENT_HEADER]
            == metrics.token_request_id_token_mds()
        )

    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes"
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_with_agent_identity_unbound(
        self,
        mock_metadata_get,
        mock_get_cert_and_bytes,
    ):
        mock_metadata_get.side_effect = [
            {"email": "service-account@example.com", "scopes": ["one", "two"]},
            SAMPLE_ID_TOKEN,
        ]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            use_metadata_identity_endpoint=True,
            bind_id_token=False,
        )

        self.credentials.refresh(None)

        assert self.credentials.token == SAMPLE_ID_TOKEN
        mock_get_cert_and_bytes.assert_not_called()

        kwargs = mock_metadata_get.call_args[1]
        assert kwargs["method"] == "GET"
        assert kwargs["body"] is None
        assert "Content-Type" not in kwargs["headers"]
        assert (
            kwargs["headers"][metrics.API_CLIENT_HEADER]
            == metrics.token_request_id_token_mds()
        )

    @pytest.mark.parametrize("bind_id_token", [None, True])
    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes"
    )
    @mock.patch(
        "google.auth._agent_identity_utils.should_request_bound_token",
        return_value=False,
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_with_agent_identity_opt_out_or_not_agent(
        self,
        mock_metadata_get,
        mock_should_request,
        mock_get_cert_and_bytes,
        bind_id_token,
    ):
        mock_metadata_get.side_effect = [
            {"email": "service-account@example.com", "scopes": ["one", "two"]},
            SAMPLE_ID_TOKEN,
        ]

        mock_cert = mock.sentinel.cert
        mock_cert_bytes = b"cert_content"
        mock_get_cert_and_bytes.return_value = (mock_cert, mock_cert_bytes)

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            use_metadata_identity_endpoint=True,
            bind_id_token=bind_id_token,
        )

        self.credentials.refresh(None)

        assert self.credentials.token == SAMPLE_ID_TOKEN
        mock_get_cert_and_bytes.assert_called_once()
        mock_should_request.assert_called_once_with(mock_cert)

        kwargs = mock_metadata_get.call_args[1]
        assert kwargs["method"] == "GET"
        assert kwargs["body"] is None
        assert "Content-Type" not in kwargs["headers"]
        assert (
            kwargs["headers"][metrics.API_CLIENT_HEADER]
            == metrics.token_request_id_token_mds()
        )

    @pytest.mark.parametrize("bind_id_token", [None, True])
    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes"
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_refresh_without_agent_identity_certificate(
        self,
        mock_metadata_get,
        mock_get_cert_and_bytes,
        bind_id_token,
    ):
        mock_metadata_get.side_effect = [
            {"email": "service-account@example.com", "scopes": ["one", "two"]},
            SAMPLE_ID_TOKEN,
        ]

        mock_get_cert_and_bytes.return_value = (None, None)

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            use_metadata_identity_endpoint=True,
            bind_id_token=bind_id_token,
        )

        self.credentials.refresh(None)

        assert self.credentials.token == SAMPLE_ID_TOKEN
        mock_get_cert_and_bytes.assert_called_once()

        kwargs = mock_metadata_get.call_args[1]
        assert kwargs["method"] == "GET"
        assert kwargs["body"] is None
        assert "Content-Type" not in kwargs["headers"]
        assert (
            kwargs["headers"][metrics.API_CLIENT_HEADER]
            == metrics.token_request_id_token_mds()
        )

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_with_quota_project(self, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            }
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://audience.com"
        )
        self.credentials = self.credentials.with_quota_project("project-foo")

        assert self.credentials._quota_project_id == "project-foo"

        # Generate authorization grant:
        token = self.credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, verify=False)

        # The JWT token signature is 'signature' encoded in base 64:
        assert token.endswith(b".c2lnbmF0dXJl")

        # Check that the credentials have the token and proper expiration
        assert payload == {
            "aud": "https://www.googleapis.com/oauth2/v4/token",
            "exp": 3600,
            "iat": 0,
            "iss": "service-account@project.iam.gserviceaccount.com",
            "target_audience": "https://audience.com",
        }

        # Check that the signer have been initialized with a Request object
        assert isinstance(self.credentials._signer._request, transport.Request)

        headers = {}
        self.credentials.token = "fake-token"
        self.credentials.before_request(request, "GET", "https://example.com", headers)
        assert headers.get("x-goog-user-project") == "project-foo"

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_with_token_uri(self, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            }
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            token_uri="http://xyz.com",
        )
        assert self.credentials._token_uri == "http://xyz.com"
        creds_with_token_uri = self.credentials.with_token_uri("http://example.com")
        assert creds_with_token_uri._token_uri == "http://example.com"

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_with_token_uri_exception(self, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            }
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request,
            target_audience="https://audience.com",
            use_metadata_identity_endpoint=True,
        )
        assert self.credentials._token_uri is None
        with pytest.raises(ValueError):
            self.credentials.with_token_uri("http://example.com")

    @responses.activate
    def test_with_quota_project_integration(self):
        """Test that it is possible to refresh credentials
        generated from `with_quota_project`.

        Instead of mocking the methods, the HTTP responses
        have been mocked.
        """

        # mock information about credentials
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={
                "scopes": "email",
                "email": "service-account@project.iam.gserviceaccount.com",
                "aliases": ["default"],
            },
        )

        # mock token for credentials
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/token",
            status=200,
            content_type="application/json",
            json={
                "access_token": "some-token",
                "expires_in": 3210,
                "token_type": "Bearer",
            },
        )

        # stubby response about universe_domain
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/universe/"
            "universe-domain",
            status=200,
            content_type="application/json",
            json={},
        )

        # mock allowedLocations for Regional Access Boundary
        responses.add(
            responses.GET,
            re.compile(r".*/allowedLocations$"),
            status=200,
            content_type="application/json",
            json={"encodedLocations": "0xABC"},
        )

        # mock sign blob endpoint
        signature = base64.b64encode(b"some-signature").decode("utf-8")
        responses.add(
            responses.POST,
            re.compile(
                r"https://iamcredentials\.(mtls\.)?googleapis\.com/v1/projects/-/"
                r"serviceAccounts/service-account@project\.iam\.gserviceaccount\.com:signBlob"
            ),
            status=200,
            content_type="application/json",
            json={"keyId": "some-key-id", "signedBlob": signature},
        )

        id_token = "{}.{}.{}".format(
            base64.b64encode(b'{"some":"some"}').decode("utf-8"),
            base64.b64encode(b'{"exp": 3210}').decode("utf-8"),
            base64.b64encode(b"token").decode("utf-8"),
        )

        # mock id token endpoint
        responses.add(
            responses.POST,
            "https://www.googleapis.com/oauth2/v4/token",
            status=200,
            content_type="application/json",
            json={"id_token": id_token, "expiry": 3210},
        )

        self.credentials = credentials.IDTokenCredentials(
            request=requests.Request(),
            service_account_email="service-account@project.iam.gserviceaccount.com",
            target_audience="https://audience.com",
        )

        self.credentials = self.credentials.with_quota_project("project-foo")

        self.credentials.refresh(requests.Request())

        assert self.credentials.token is not None
        assert self.credentials._quota_project_id == "project-foo"

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_refresh_success(self, id_token_jwt_grant, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            },
            "googleapis.com",
        ]
        sign.side_effect = [b"signature"]
        id_token_jwt_grant.side_effect = [
            (
                "idtoken",
                _helpers.utcfromtimestamp(3600),
                {},
            )
        ]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://audience.com"
        )

        # Refresh credentials
        self.credentials.refresh(None)

        # Check that the credentials have the token and proper expiration
        assert self.credentials.token == "idtoken"
        assert self.credentials.expiry == _helpers.utcfromtimestamp(3600)

        # Check the credential info
        assert (
            self.credentials.service_account_email
            == "service-account@project.iam.gserviceaccount.com"
        )

        # Check that the credentials are valid (have a token and are not
        # expired)
        assert self.credentials.valid

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_refresh_error(self, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            },
            "googleapis.com",
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        response = mock.Mock()
        response.data = b'{"error": "http error"}'
        response.status = 404  # Throw a 404 so the request is not retried.
        request.side_effect = [response]

        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://audience.com"
        )

        with pytest.raises(exceptions.RefreshError) as excinfo:
            self.credentials.refresh(request)

        assert excinfo.match(r"http error")

    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=_helpers.utcfromtimestamp(0),
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_before_request_refreshes(self, id_token_jwt_grant, sign, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": "one two",
            },
            "googleapis.com",
        ]
        sign.side_effect = [b"signature"]
        id_token_jwt_grant.side_effect = [
            (
                "idtoken",
                _helpers.utcfromtimestamp(3600),
                {},
            )
        ]

        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://audience.com"
        )

        # Credentials should start as invalid
        assert not self.credentials.valid

        # before_request should cause a refresh
        request = mock.create_autospec(transport.Request, instance=True)
        self.credentials.before_request(request, "GET", "http://example.com?a=1#3", {})

        # The refresh endpoint should've been called.
        assert get.called

        # Credentials should now be valid.
        assert self.credentials.valid

    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    def test_sign_bytes(self, sign, get):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            }
        ]
        sign.side_effect = [b"signature"]

        request = mock.create_autospec(transport.Request, instance=True)
        response = mock.Mock()
        response.data = b'{"signature": "c2lnbmF0dXJl"}'
        response.status = 200
        request.side_effect = [response]

        self.credentials = credentials.IDTokenCredentials(
            request=request, target_audience="https://audience.com"
        )

        # Generate authorization grant:
        signature = self.credentials.sign_bytes(b"some bytes")

        # The JWT token signature is 'signature' encoded in base 64:
        assert signature == b"signature"

    @mock.patch(
        "google.auth.metrics.token_request_id_token_mds",
        return_value=ID_TOKEN_REQUEST_METRICS_HEADER_VALUE,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_get_id_token_from_metadata(
        self, get, get_service_account_info, mock_metrics_header_value
    ):
        get.return_value = SAMPLE_ID_TOKEN
        get_service_account_info.return_value = {
            "email": "foo@project.iam.gserviceaccount.com"
        }

        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )
        cred.refresh(request=mock.Mock())

        assert get.call_args.kwargs["headers"] == {
            "x-goog-api-client": ID_TOKEN_REQUEST_METRICS_HEADER_VALUE
        }

        assert cred.token == SAMPLE_ID_TOKEN
        assert cred.expiry == _helpers.utcfromtimestamp(SAMPLE_ID_TOKEN_EXP)
        assert cred._use_metadata_identity_endpoint
        assert cred._bind_id_token is None
        assert cred._signer is None
        assert cred._token_uri is None
        assert cred._service_account_email == "foo@project.iam.gserviceaccount.com"
        assert cred._target_audience == "audience"
        with pytest.raises(ValueError):
            cred.sign_bytes(b"bytes")

    @pytest.mark.parametrize("bind_id_token", [None, True, False])
    @responses.activate
    def test_with_target_audience_for_metadata(self, bind_id_token):
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={"email": "foo@project.iam.gserviceaccount.com"},
        )
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/identity?audience=new_audience&format=full",
            status=200,
            content_type="text/plain",
            body=SAMPLE_ID_TOKEN,
        )

        cred = credentials.IDTokenCredentials(
            requests.Request(),
            "audience",
            use_metadata_identity_endpoint=True,
            bind_id_token=bind_id_token,
        )
        cred = cred.with_target_audience("new_audience")
        cred.refresh(requests.Request())

        assert cred._target_audience == "new_audience"
        assert cred._use_metadata_identity_endpoint
        assert cred._bind_id_token is bind_id_token
        assert cred._signer is None
        assert cred._token_uri is None
        assert cred._service_account_email == "foo@project.iam.gserviceaccount.com"
        assert cred.token == SAMPLE_ID_TOKEN.decode("utf-8")

    @pytest.mark.parametrize("bind_id_token", [None, True, False])
    @responses.activate
    def test_id_token_with_quota_project(self, bind_id_token):
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={"email": "foo@project.iam.gserviceaccount.com"},
        )
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/identity?audience=audience&format=full",
            status=200,
            content_type="text/plain",
            body=SAMPLE_ID_TOKEN,
        )

        cred = credentials.IDTokenCredentials(
            requests.Request(),
            "audience",
            use_metadata_identity_endpoint=True,
            bind_id_token=bind_id_token,
        )
        cred = cred.with_quota_project("project-foo")
        cred.refresh(requests.Request())

        assert cred._quota_project_id == "project-foo"
        assert cred._use_metadata_identity_endpoint
        assert cred._bind_id_token is bind_id_token
        assert cred._signer is None
        assert cred._token_uri is None
        assert cred._service_account_email == "foo@project.iam.gserviceaccount.com"
        assert cred.token == SAMPLE_ID_TOKEN.decode("utf-8")

    @mock.patch(
        "google.auth._agent_identity_utils.get_agent_identity_certificate_and_bytes",
        return_value=(None, None),
    )
    @responses.activate
    def test_id_token_missing_bind_id_token_attribute(self, mock_get_agent_cert):
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={"email": "foo@project.iam.gserviceaccount.com"},
        )
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/identity?audience=audience&format=full",
            status=200,
            content_type="text/plain",
            body=SAMPLE_ID_TOKEN,
        )

        cred = credentials.IDTokenCredentials(
            requests.Request(),
            "audience",
            use_metadata_identity_endpoint=True,
        )
        # Simulate credentials pickled with an older version without _bind_id_token.
        del cred._bind_id_token

        cred_with_audience = cred.with_target_audience("new_audience")
        assert cred_with_audience._bind_id_token is None

        cred_with_quota = cred.with_quota_project("project-foo")
        assert cred_with_quota._bind_id_token is None

        cred.refresh(requests.Request())
        assert cred.token == SAMPLE_ID_TOKEN.decode("utf-8")
        mock_get_agent_cert.assert_called_once()

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_invalid_id_token_from_metadata(self, get, get_service_account_info):
        get.return_value = "invalid_id_token"
        get_service_account_info.return_value = {
            "email": "foo@project.iam.gserviceaccount.com"
        }

        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )

        with pytest.raises(ValueError):
            cred.refresh(request=mock.Mock())

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    @mock.patch("google.auth.compute_engine._metadata.get", autospec=True)
    def test_transport_error_from_metadata(self, get, get_service_account_info):
        get.side_effect = exceptions.TransportError("transport error")
        get_service_account_info.return_value = {
            "email": "foo@project.iam.gserviceaccount.com"
        }

        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )

        with pytest.raises(exceptions.RefreshError) as excinfo:
            cred.refresh(request=mock.Mock())
        assert excinfo.match(r"transport error")

    def test_get_id_token_from_metadata_constructor(self):
        with pytest.raises(ValueError):
            credentials.IDTokenCredentials(
                mock.Mock(),
                "audience",
                use_metadata_identity_endpoint=True,
                token_uri="token_uri",
            )
        with pytest.raises(ValueError):
            credentials.IDTokenCredentials(
                mock.Mock(),
                "audience",
                use_metadata_identity_endpoint=True,
                signer=mock.Mock(),
            )
        with pytest.raises(ValueError):
            credentials.IDTokenCredentials(
                mock.Mock(),
                "audience",
                use_metadata_identity_endpoint=True,
                additional_claims={"key", "value"},
            )
        with pytest.raises(ValueError):
            credentials.IDTokenCredentials(
                mock.Mock(),
                "audience",
                use_metadata_identity_endpoint=True,
                service_account_email="foo@project.iam.gserviceaccount.com",
            )
        for bind_id_token in (True, False):
            with pytest.raises(
                ValueError,
                match="If use_metadata_identity_endpoint is False, bind_id_token must not be set",
            ):
                credentials.IDTokenCredentials(
                    mock.Mock(),
                    "audience",
                    use_metadata_identity_endpoint=False,
                    bind_id_token=bind_id_token,
                )

    @mock.patch(
        "google.auth.compute_engine._metadata.get_universe_domain",
        autospec=True,
        return_value=FAKE_UNIVERSE_DOMAIN,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_universe_domain_metadata_mode_lazy_and_cached(
        self, get_service_account_info, get_universe_domain
    ):
        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )
        assert not cred._universe_domain_cached
        get_universe_domain.assert_not_called()

        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert cred._universe_domain == FAKE_UNIVERSE_DOMAIN
        assert cred._universe_domain_cached
        get_universe_domain.assert_called_once()

        # Subsequent access uses the cached value.
        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        get_universe_domain.assert_called_once()

    @pytest.mark.parametrize(
        "status,body,expected",
        [
            (200, "example.com", "example.com"),
            (404, "", "googleapis.com"),
            (200, "", "googleapis.com"),
        ],
    )
    @responses.activate
    def test_universe_domain_metadata_mode_http(self, status, body, expected):
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
        )
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/universe/"
            "universe-domain",
            status=status,
            content_type="text/plain",
            body=body,
        )

        cred = credentials.IDTokenCredentials(
            requests.Request(), "audience", use_metadata_identity_endpoint=True
        )
        assert len(responses.calls) == 1

        assert cred.universe_domain == expected
        assert cred.universe_domain == expected
        assert len(responses.calls) == 2

    @mock.patch(
        "google.auth.compute_engine._metadata.get_universe_domain",
        autospec=True,
        side_effect=[exceptions.TransportError("mds error"), FAKE_UNIVERSE_DOMAIN],
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_universe_domain_metadata_mode_transport_error_not_cached(
        self, get_service_account_info, get_universe_domain
    ):
        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )

        with pytest.raises(exceptions.TransportError, match="mds error"):
            _ = cred.universe_domain

        assert not cred._universe_domain_cached
        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert cred._universe_domain_cached
        assert get_universe_domain.call_count == 2

    @mock.patch(
        "google.auth.compute_engine._metadata.get_universe_domain",
        autospec=True,
        return_value=FAKE_UNIVERSE_DOMAIN,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_universe_domain_metadata_mode_http_client_fallback(
        self, get_service_account_info, get_universe_domain, monkeypatch
    ):
        monkeypatch.setitem(sys.modules, "google.auth.transport.requests", None)
        monkeypatch.delattr(transport, "requests", raising=False)

        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )

        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        get_universe_domain.assert_called_once()
        assert isinstance(get_universe_domain.call_args[0][0], _http_client.Request)

    @mock.patch(
        "google.auth.compute_engine._metadata.get_universe_domain",
        autospec=True,
        return_value=FAKE_UNIVERSE_DOMAIN,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_universe_domain_preserved_across_copy_in_metadata_mode(
        self, get_service_account_info, get_universe_domain
    ):
        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )

        # Copying before resolution does not trigger a metadata lookup.
        uncached_copy = cred.with_target_audience("new_audience")
        assert not uncached_copy._universe_domain_cached
        get_universe_domain.assert_not_called()

        # Resolving on the original caches the value for subsequent copies.
        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        get_universe_domain.assert_called_once()

        audience_copy = cred.with_target_audience("new_audience")
        quota_copy = cred.with_quota_project("project-foo")
        assert audience_copy._universe_domain_cached
        assert audience_copy.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert quota_copy._universe_domain_cached
        assert quota_copy.universe_domain == FAKE_UNIVERSE_DOMAIN
        get_universe_domain.assert_called_once()

        # Uncached copy still resolves lazily on access.
        assert uncached_copy.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert get_universe_domain.call_count == 2

    @mock.patch(
        "google.auth.compute_engine._metadata.get_universe_domain",
        autospec=True,
        return_value=FAKE_UNIVERSE_DOMAIN,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_universe_domain_unpickled_missing_cached_attr(
        self, get_service_account_info, get_universe_domain
    ):
        cred = credentials.IDTokenCredentials(
            mock.Mock(), "audience", use_metadata_identity_endpoint=True
        )
        # Simulate credentials unpickled from an older version.
        del cred._universe_domain_cached
        del cred._universe_domain

        copied = cred.with_target_audience("new_audience")
        assert not copied._universe_domain_cached
        get_universe_domain.assert_not_called()

        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert cred._universe_domain_cached
        get_universe_domain.assert_called_once()

    @mock.patch(
        "google.auth.compute_engine._metadata.get_universe_domain",
        autospec=True,
    )
    def test_universe_domain_non_metadata_mode_does_not_query_mds(
        self, get_universe_domain
    ):
        cred = credentials.IDTokenCredentials(
            request=mock.create_autospec(transport.Request, instance=True),
            signer=mock.Mock(),
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            target_audience="https://audience.com",
            use_metadata_identity_endpoint=False,
        )

        assert cred.universe_domain == "googleapis.com"
        get_universe_domain.assert_not_called()

        # Missing _universe_domain (older pickled instance) still falls back safely.
        del cred._universe_domain
        assert cred.universe_domain == "googleapis.com"
        get_universe_domain.assert_not_called()

    @responses.activate
    def test_refresh_iam_mode_blocks_default_universe_token_uri_in_custom_universe(
        self,
    ):
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/instance/"
            "service-accounts/default/?recursive=true",
            status=200,
            content_type="application/json",
            json={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
        )
        responses.add(
            responses.GET,
            "http://metadata.google.internal/computeMetadata/v1/universe/"
            "universe-domain",
            status=200,
            content_type="text/plain",
            body="example.com",
        )
        cred = credentials.IDTokenCredentials(
            requests.Request(), "https://audience.com"
        )
        assert cred.universe_domain == "example.com"
        assert len(responses.calls) == 2
        with pytest.raises(exceptions.RefreshError, match="default-universe token URI"):
            cred.refresh(requests.Request())
        assert len(responses.calls) == 2

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
        return_value=FAKE_UNIVERSE_DOMAIN,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_universe_domain_iam_mode_lazy_cached_and_copied(
        self, get_service_account_info, get_universe_domain
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        cred = credentials.IDTokenCredentials(req, "https://audience.com")
        assert not cred._universe_domain_cached
        uncached_copy = cred.with_target_audience("https://other.com")
        assert not uncached_copy._universe_domain_cached
        get_universe_domain.assert_not_called()

        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert cred._universe_domain_cached
        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        cached_copy = cred.with_quota_project("project-foo")
        assert cached_copy._universe_domain_cached
        assert cached_copy.universe_domain == FAKE_UNIVERSE_DOMAIN
        get_universe_domain.assert_called_once()

        # Unpickled IAM-mode instance missing cache attrs resolves from iam.Signer.
        del cred._universe_domain_cached
        del cred._universe_domain
        copied_legacy = cred.with_target_audience("https://legacy.com")
        assert not copied_legacy._universe_domain_cached
        assert copied_legacy.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        get_universe_domain.assert_called_once()

        # Copying preserves an unvalidated MDS universe value without re-validating.
        cred._universe_domain = "example.com\n"
        assert (
            cred.with_target_audience("https://newline.com").universe_domain
            == "example.com\n"
        )

        # Cached None falls back to the default universe domain.
        cred._universe_domain = None
        assert cred.universe_domain == "googleapis.com"

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
        side_effect=[exceptions.TransportError("mds error"), FAKE_UNIVERSE_DOMAIN],
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_universe_domain_iam_mode_transport_error_in_refresh(
        self, id_token_jwt_grant, sign, get_service_account_info, get_universe_domain
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        cred = credentials.IDTokenCredentials(req, "https://audience.com")
        with pytest.raises(exceptions.RefreshError, match="mds error") as exc_info:
            cred.refresh(req)
        assert isinstance(exc_info.value.__cause__, exceptions.TransportError)
        assert not cred._universe_domain_cached
        sign.assert_not_called()
        id_token_jwt_grant.assert_not_called()
        # Transient TransportError is not cached; subsequent lookup succeeds.
        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert cred._universe_domain_cached
        assert get_universe_domain.call_count == 2

    @pytest.mark.parametrize("use_mds", [False, True])
    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_universe_domain_explicit_param(
        self, get_service_account_info, get_universe_domain, use_mds
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            use_metadata_identity_endpoint=use_mds,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        assert cred.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert (
            cred.with_target_audience("https://other.com").universe_domain
            == FAKE_UNIVERSE_DOMAIN
        )
        assert (
            cred.with_quota_project("project-foo").universe_domain
            == FAKE_UNIVERSE_DOMAIN
        )
        if not use_mds:
            assert cred._signer._credentials.universe_domain == FAKE_UNIVERSE_DOMAIN
            assert (
                cred.with_token_uri("https://oauth2.example.com/token").universe_domain
                == FAKE_UNIVERSE_DOMAIN
            )
        get_universe_domain.assert_not_called()

    @pytest.mark.parametrize("invalid_universe", ["", "   ", "bad/domain", 123])
    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info", autospec=True
    )
    def test_universe_domain_explicit_param_invalid(
        self, get_service_account_info, invalid_universe
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        with pytest.raises(exceptions.InvalidValue):
            credentials.IDTokenCredentials(
                req, "https://audience.com", universe_domain=invalid_universe
            )
        get_service_account_info.assert_not_called()

    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_universe_domain_explicit_param_with_custom_signer(
        self, id_token_jwt_grant, sign
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        custom_universe_signer = iam.Signer(
            req,
            credentials.Credentials(universe_domain="example.com"),
            FAKE_SERVICE_ACCOUNT_EMAIL,
        )
        matching = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            signer=custom_universe_signer,
            universe_domain="EXAMPLE.COM",
        )
        assert matching.universe_domain == "EXAMPLE.COM"

        with pytest.raises(exceptions.InvalidValue, match="does not match"):
            credentials.IDTokenCredentials(
                req,
                "https://audience.com",
                service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
                signer=custom_universe_signer,
                universe_domain="googleapis.com",
            )

        custom_signer = mock.Mock(spec=["sign", "key_id"])
        custom_cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            signer=custom_signer,
            universe_domain="example.com",
        )
        assert custom_cred.universe_domain == "example.com"
        for cred_to_refresh in (
            custom_cred,
            custom_cred.with_target_audience("https://other.com"),
            custom_cred.with_quota_project("project-foo"),
        ):
            with pytest.raises(
                exceptions.RefreshError, match="default-universe token URI"
            ):
                cred_to_refresh.refresh(req)
        custom_signer.sign.assert_not_called()
        sign.assert_not_called()
        id_token_jwt_grant.assert_not_called()

    @pytest.mark.parametrize(
        "token_uri",
        [
            None,
            "https://oauth2.googleapis.com/token",
            "https://WWW.GOOGLEAPIS.COM/oauth2/v4/token",
            "https://www.googleapis.com./oauth2/v4/token",
            "https://www.googleapis.com../oauth2/v4/token",
            "https://googleapis.com../token",
            "https://googleapis.com/token",
            "https://.example.com/token",
            "https://oauth2..example.com/token",
            "https://oauth2.example.com../token",
            "https:oauth2.example.com/token",
            "https://x-.googleapis.com/token",
            "https://-x.googleapis.com/token",
            "https://www.%67oogleapis.com/oauth2/v4/token",
            "https://www.googleapis.com%2e/oauth2/v4/token",
            "https://www\u3002googleapis\u3002com/oauth2/v4/token",
            "http://oauth2.example.com/token",
            "//oauth2.example.com/token",
            "https:///token",
            "https://oauth2.example.com:99999/token",
            "https://oauth2.example.com/token#frag",
            "https://user@oauth2.example.com/token",
            "https://oauth2.example.com\\token",
            "https://oauth2.example.com/token ",
            "https://oauth2.example.com/token\x00",
            "https://[invalid/token",
            "not-a-url",
            b"https://oauth2.example.com/token",
        ],
    )
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_refresh_iam_mode_blocks_default_universe_token_uris(
        self, id_token_jwt_grant, sign, token_uri
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            token_uri=token_uri,
            universe_domain="example.com",
        )
        with pytest.raises(
            exceptions.RefreshError, match="default-universe token URI"
        ) as exc_info:
            cred.refresh(req)
        assert "user@" not in str(exc_info.value)
        sign.assert_not_called()
        id_token_jwt_grant.assert_not_called()

    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_refresh_iam_mode_blocks_switching_back_to_default_universe_token_uri(
        self, id_token_jwt_grant, sign
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            token_uri="https://oauth2.example.com/token",
            universe_domain="example.com",
        )
        for blocked_uri in ("https://www.googleapis.com/oauth2/v4/token", None):
            with pytest.raises(
                exceptions.RefreshError, match="default-universe token URI"
            ):
                cred.with_token_uri(blocked_uri).refresh(req)
        sign.assert_not_called()
        id_token_jwt_grant.assert_not_called()

    @pytest.mark.parametrize(
        "universe_domain,token_uri",
        [
            ("example.com", "https://oauth2.example.com/token"),
            ("example.com", "https://oauth2.example.com./token"),
            ("example.com", "https://oauth2.example.com:8443/token"),
            ("example.com", "https://notgoogleapis.com/token"),
            ("GOOGLEAPIS.COM", "https://www.googleapis.com/oauth2/v4/token"),
        ],
    )
    @mock.patch("google.auth.iam.Signer.sign", autospec=True, return_value=b"sig")
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_refresh_iam_mode_allows_valid_universe_token_uri_pairs(
        self, id_token_jwt_grant, sign, universe_domain, token_uri
    ):
        id_token_jwt_grant.return_value = (
            "idtoken",
            _helpers.utcfromtimestamp(3600),
            {},
        )
        req = mock.create_autospec(transport.Request, instance=True)
        cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            token_uri=token_uri,
            universe_domain=universe_domain,
        )
        cred.refresh(req)
        assert cred.token == "idtoken"
        sign.assert_called_once()
        id_token_jwt_grant.assert_called_once()

    @mock.patch(
        "google.auth.compute_engine._metadata.get_service_account_info",
        autospec=True,
        return_value={"email": FAKE_SERVICE_ACCOUNT_EMAIL},
    )
    def test_init_mismatched_signer_universe_fails_before_mds_sa_lookup(
        self, get_service_account_info
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        custom_signer = iam.Signer(
            req,
            credentials.Credentials(universe_domain="example.com"),
            FAKE_SERVICE_ACCOUNT_EMAIL,
        )
        with pytest.raises(exceptions.InvalidValue, match="does not match"):
            credentials.IDTokenCredentials(
                req,
                "https://audience.com",
                signer=custom_signer,
                universe_domain="googleapis.com",
            )

        non_ce_creds = mock.Mock(spec=["universe_domain"])
        non_ce_creds.universe_domain = "example.com"
        non_ce_signer = iam.Signer(req, non_ce_creds, FAKE_SERVICE_ACCOUNT_EMAIL)
        with pytest.raises(exceptions.InvalidValue, match="does not match"):
            credentials.IDTokenCredentials(
                req,
                "https://audience.com",
                signer=non_ce_signer,
                universe_domain="googleapis.com",
            )
        get_service_account_info.assert_not_called()

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
        return_value="example.com",
    )
    @mock.patch("google.auth.iam.Signer.sign", autospec=True)
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_init_with_uncached_iam_signer_defers_mds_lookup_and_guards_refresh(
        self, id_token_jwt_grant, sign, get_universe_domain
    ):
        req = mock.create_autospec(transport.Request, instance=True)
        uncached_signer = iam.Signer(
            req,
            credentials.Credentials(),
            FAKE_SERVICE_ACCOUNT_EMAIL,
        )
        cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            signer=uncached_signer,
            universe_domain="googleapis.com",
        )
        get_universe_domain.assert_not_called()

        with pytest.raises(exceptions.RefreshError, match="does not match") as exc_info:
            cred.refresh(req)
        assert isinstance(exc_info.value.__cause__, exceptions.InvalidValue)
        sign.assert_not_called()
        id_token_jwt_grant.assert_not_called()

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
        side_effect=[exceptions.TransportError("mds error"), "googleapis.com"],
    )
    @mock.patch("google.auth.iam.Signer.sign", autospec=True, return_value=b"sig")
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_uncached_iam_signer_refresh_wraps_transport_error_and_allows_match(
        self, id_token_jwt_grant, sign, get_universe_domain
    ):
        id_token_jwt_grant.return_value = (
            "idtoken",
            _helpers.utcfromtimestamp(3600),
            {},
        )
        req = mock.create_autospec(transport.Request, instance=True)
        uncached_signer = iam.Signer(
            req,
            credentials.Credentials(),
            FAKE_SERVICE_ACCOUNT_EMAIL,
        )
        cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            signer=uncached_signer,
            universe_domain="googleapis.com",
        )
        get_universe_domain.assert_not_called()

        with pytest.raises(exceptions.RefreshError, match="mds error") as exc_info:
            cred.refresh(req)
        assert isinstance(exc_info.value.__cause__, exceptions.TransportError)
        sign.assert_not_called()
        id_token_jwt_grant.assert_not_called()

        cred.refresh(req)
        assert cred.token == "idtoken"
        sign.assert_called_once()
        id_token_jwt_grant.assert_called_once()

    def test_iam_signer_credentials_without_universe_domain_attr(self):
        req = mock.create_autospec(transport.Request, instance=True)
        legacy_creds = mock.Mock(spec=[])
        legacy_signer = iam.Signer(req, legacy_creds, FAKE_SERVICE_ACCOUNT_EMAIL)

        cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            signer=legacy_signer,
        )
        assert cred.universe_domain == "googleapis.com"

        explicit_cred = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            signer=legacy_signer,
            universe_domain="googleapis.com",
        )
        assert explicit_cred.universe_domain == "googleapis.com"

        with pytest.raises(exceptions.InvalidValue, match="does not match"):
            credentials.IDTokenCredentials(
                req,
                "https://audience.com",
                service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
                signer=legacy_signer,
                universe_domain="example.com",
            )

    @mock.patch(
        "google.auth.compute_engine._metadata._get_explicit_universe_domain",
        autospec=True,
        return_value=None,
    )
    def test_iam_mode_preserves_omitted_universe_domain(self, get_universe_domain):
        req = mock.create_autospec(transport.Request, instance=True)
        implicit = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
        )
        assert implicit.universe_domain == "googleapis.com"
        assert base_credentials._get_explicit_universe_domain(implicit) is None
        get_universe_domain.assert_called_once()

        explicit = credentials.IDTokenCredentials(
            req,
            "https://audience.com",
            service_account_email=FAKE_SERVICE_ACCOUNT_EMAIL,
            universe_domain="googleapis.com",
        )
        assert explicit.universe_domain == "googleapis.com"
        assert base_credentials._get_explicit_universe_domain(explicit) == (
            "googleapis.com"
        )
