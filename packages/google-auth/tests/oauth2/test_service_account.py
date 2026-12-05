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

import concurrent.futures
import datetime
import json
import os
import pickle
from unittest import mock

import pytest  # type: ignore

from google.auth import (
    _helpers,
    _regional_access_boundary_utils,
    crypt,
    environment_vars,
    exceptions,
    iam,
    jwt,
    metrics,
    transport,
)
from google.auth.credentials import (
    DEFAULT_UNIVERSE_DOMAIN,
    CredentialsWithUniverseDomain,
)
from google.oauth2 import service_account

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

with open(os.path.join(DATA_DIR, "privatekey.pem"), "rb") as fh:
    PRIVATE_KEY_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "public_cert.pem"), "rb") as fh:
    PUBLIC_CERT_BYTES = fh.read()

with open(os.path.join(DATA_DIR, "other_cert.pem"), "rb") as fh:
    OTHER_CERT_BYTES = fh.read()

SERVICE_ACCOUNT_JSON_FILE = os.path.join(DATA_DIR, "service_account.json")
SERVICE_ACCOUNT_NON_GDU_JSON_FILE = os.path.join(
    DATA_DIR, "service_account_non_gdu.json"
)
FAKE_UNIVERSE_DOMAIN = "universe.foo"

with open(SERVICE_ACCOUNT_JSON_FILE, "rb") as fh:
    SERVICE_ACCOUNT_INFO = json.load(fh)

with open(SERVICE_ACCOUNT_NON_GDU_JSON_FILE, "rb") as fh:
    SERVICE_ACCOUNT_INFO_NON_GDU = json.load(fh)

SIGNER = crypt.RSASigner.from_string(PRIVATE_KEY_BYTES, "1")


class TestCredentials(object):
    SERVICE_ACCOUNT_EMAIL = "service-account@example.com"
    TOKEN_URI = "https://example.com/oauth2/token"
    VALID_TRUST_BOUNDARY = {
        "locations": ["us-central1", "us-east1"],
        "encodedLocations": "0xVALIDHEXSA",
    }
    EXPECTED_TRUST_BOUNDARY_LOOKUP_URL_DEFAULT_UNIVERSE = (
        "https://iamcredentials.googleapis.com/v1/projects/-"
        "/serviceAccounts/service-account@example.com/allowedLocations"
    )

    @classmethod
    def make_credentials(
        cls,
        universe_domain=DEFAULT_UNIVERSE_DOMAIN,
    ):
        return service_account.Credentials(
            SIGNER,
            cls.SERVICE_ACCOUNT_EMAIL,
            cls.TOKEN_URI,
            universe_domain=universe_domain,
        )

    def test_get_cred_info(self):
        credentials = self.make_credentials()
        assert not credentials.get_cred_info()

        credentials._cred_file_path = "/path/to/file"
        assert credentials.get_cred_info() == {
            "credential_source": "/path/to/file",
            "credential_type": "service account credentials",
            "principal": "service-account@example.com",
        }

    def test__make_copy_get_cred_info(self):
        credentials = self.make_credentials()
        credentials._cred_file_path = "/path/to/file"
        cred_copy = credentials._make_copy()
        assert cred_copy._cred_file_path == "/path/to/file"

    def test__make_copy_preserves_jwt_credentials(self):
        """Copying audience-bound credentials preserves self-signed JWT state."""
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        audience = f"https://compute.{FAKE_UNIVERSE_DOMAIN}/"
        credentials._create_self_signed_jwt(audience)

        assert credentials._jwt_credentials is not None
        assert credentials._jwt_credentials._audience == audience

        copied = credentials.with_quota_project("quota-project-123")

        assert copied._jwt_credentials is not None
        assert copied._jwt_credentials is not credentials._jwt_credentials
        assert copied._jwt_credentials._audience == audience
        assert copied._jwt_credentials.universe_domain == FAKE_UNIVERSE_DOMAIN

        request = mock.create_autospec(transport.Request, instance=True)
        copied.refresh(request)

        request.assert_not_called()
        payload = jwt.decode(copied.token, PUBLIC_CERT_BYTES)
        assert payload["aud"] == audience

    def test_with_scopes_clears_jwt_credentials(self):
        """with_scopes clears cached self-signed JWT credentials so new scopes apply."""
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        credentials._create_self_signed_jwt(f"https://compute.{FAKE_UNIVERSE_DOMAIN}/")
        assert credentials._jwt_credentials is not None

        scoped = credentials.with_scopes(
            ["https://www.googleapis.com/auth/cloud-platform"]
        )
        assert scoped._jwt_credentials is None

        request = mock.create_autospec(transport.Request, instance=True)
        scoped.refresh(request)

        request.assert_not_called()
        payload = jwt.decode(scoped.token, PUBLIC_CERT_BYTES)
        assert payload["scope"] == "https://www.googleapis.com/auth/cloud-platform"
        assert "aud" not in payload

    def test_with_always_use_jwt_access_false_clears_jwt_credentials(self):
        """Disabling always_use_jwt_access clears cached self-signed JWT credentials."""
        credentials = self.make_credentials().with_always_use_jwt_access(True)
        credentials._create_self_signed_jwt("https://compute.googleapis.com/")
        assert credentials._jwt_credentials is not None

        updated = credentials.with_always_use_jwt_access(False)
        assert not updated._always_use_jwt_access
        assert updated._jwt_credentials is None

    def test_with_universe_domain_resets_always_use_jwt_access(self):
        """Transitioning from non-default back to default domain resets always_use_jwt_access."""
        creds = self.make_credentials()
        assert not creds._always_use_jwt_access

        non_default = creds.with_universe_domain("custom.universe.domain")
        assert non_default._always_use_jwt_access is True

        back_to_default = non_default.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert back_to_default._always_use_jwt_access is False

        # Explicit always_use_jwt_access=True opt-in is preserved across transitions.
        explicit_jwt_creds = creds.with_always_use_jwt_access(True)
        assert explicit_jwt_creds._always_use_jwt_access is True
        explicit_roundtrip = explicit_jwt_creds.with_universe_domain(
            "custom.universe.domain"
        ).with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert explicit_roundtrip._always_use_jwt_access is True

    def test_with_universe_domain_clears_rab_state_for_non_default_domain(self):
        """Switching to a non-default universe domain clears cached RAB data."""
        fake_rab_encoded_locations = "0xA30"
        creds = self.make_credentials()

        creds._rab_manager._data = _regional_access_boundary_utils._RegionalAccessBoundaryData(
            encoded_locations=fake_rab_encoded_locations,
            expiry=_helpers.utcnow() + datetime.timedelta(hours=1),
            cooldown_expiry=None,
            cooldown_duration=_regional_access_boundary_utils.DEFAULT_REGIONAL_ACCESS_BOUNDARY_COOLDOWN,
        )
        assert creds._rab_manager._data.encoded_locations == fake_rab_encoded_locations

        # Switching to a non-default domain clears the boundary
        custom_creds = creds.with_universe_domain("custom.universe.domain")
        assert custom_creds._rab_manager._data.encoded_locations is None
        assert custom_creds._rab_manager._data.expiry is None
        assert custom_creds._rab_manager is not creds._rab_manager

        # Switching within the default domain preserves the boundary
        default_creds = creds.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert (
            default_creds._rab_manager._data.encoded_locations
            == fake_rab_encoded_locations
        )
        assert default_creds._rab_manager is not creds._rab_manager

    def test_with_universe_domain_clears_jwt_credentials(self):
        """with_universe_domain clears cached self-signed JWT credentials."""
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        credentials._create_self_signed_jwt(f"https://compute.{FAKE_UNIVERSE_DOMAIN}/")
        assert credentials._jwt_credentials is not None

        updated = credentials.with_universe_domain("other.universe.foo")
        assert updated.universe_domain == "other.universe.foo"
        assert updated._jwt_credentials is None

    def test_with_subject_clears_jwt_credentials(self):
        """with_subject clears cached self-signed JWT credentials."""
        credentials = self.make_credentials()
        credentials._create_self_signed_jwt("https://compute.googleapis.com/")
        assert credentials._jwt_credentials is not None

        delegated = credentials.with_subject("user@example.com")
        assert delegated._subject == "user@example.com"
        assert delegated._jwt_credentials is None

    @pytest.mark.parametrize("invalid_ud", [None, "", "   ", 123])
    def test_with_universe_domain_invalid_raises(self, invalid_ud):
        """Explicitly passing None, empty, whitespace, or non-str raises InvalidValue."""
        credentials = self.make_credentials()
        with pytest.raises(
            exceptions.InvalidValue,
            match="Universe domain must be a valid non-empty domain string.",
        ):
            credentials.with_universe_domain(invalid_ud)

    def test_inherits_credentials_with_universe_domain(self):
        """Credentials implements the CredentialsWithUniverseDomain interface."""
        credentials = self.make_credentials()
        assert isinstance(credentials, CredentialsWithUniverseDomain)

    def test_constructor_no_universe_domain(self):
        credentials = service_account.Credentials(
            SIGNER, self.SERVICE_ACCOUNT_EMAIL, self.TOKEN_URI, universe_domain=None
        )
        assert credentials.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert not credentials._always_use_jwt_access

    def test_constructor_none_universe_domain_jwt_access(self):
        """None universe_domain defaults without forcing JWT access."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            universe_domain=None,
        )
        assert credentials.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert not credentials._always_use_jwt_access

    @pytest.mark.parametrize("invalid_ud", ["", "   ", 123])
    def test_constructor_empty_universe_domain_raises(self, invalid_ud):
        """Empty, whitespace, or non-str universe_domain in constructor raises."""
        with pytest.raises(
            exceptions.InvalidValue,
            match="Universe domain must be a valid non-empty domain string.",
        ):
            service_account.Credentials(
                SIGNER,
                self.SERVICE_ACCOUNT_EMAIL,
                self.TOKEN_URI,
                universe_domain=invalid_ud,
            )

    def test_from_service_account_info(self):
        credentials = service_account.Credentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO
        )

        assert credentials._signer.key_id == SERVICE_ACCOUNT_INFO["private_key_id"]
        assert credentials.service_account_email == SERVICE_ACCOUNT_INFO["client_email"]
        assert credentials._token_uri == SERVICE_ACCOUNT_INFO["token_uri"]
        assert credentials.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert credentials._universe_domain is None
        assert not credentials._always_use_jwt_access

    def test_from_service_account_info_non_gdu(self):
        credentials = service_account.Credentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO_NON_GDU
        )

        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert credentials._always_use_jwt_access

    @pytest.mark.parametrize("info_universe_domain", [None, ""])
    def test_from_service_account_info_explicit_universe_domain_preserved(
        self, info_universe_domain
    ):
        """Explicit universe_domain kwarg is not overridden by empty JSON values."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = info_universe_domain

        credentials = service_account.Credentials.from_service_account_info(
            info, universe_domain=FAKE_UNIVERSE_DOMAIN
        )

        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert credentials._always_use_jwt_access

    def test_from_service_account_info_explicit_none_universe_domain_overrides_info(
        self,
    ):
        """Explicit None universe_domain kwarg overrides the JSON value and defaults."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = FAKE_UNIVERSE_DOMAIN

        credentials = service_account.Credentials.from_service_account_info(
            info, universe_domain=None
        )

        assert credentials.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert not credentials._always_use_jwt_access

    @pytest.mark.parametrize("empty_ud", ["", "   "])
    def test_from_service_account_info_explicit_empty_universe_domain_raises(
        self, empty_ud
    ):
        """Explicit empty or whitespace universe_domain kwarg raises InvalidValue."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = FAKE_UNIVERSE_DOMAIN

        with pytest.raises(
            exceptions.InvalidValue,
            match="Universe domain must be a valid non-empty domain string.",
        ):
            service_account.Credentials.from_service_account_info(
                info, universe_domain=empty_ud
            )

    @pytest.mark.parametrize("empty_ud", ["", "   "])
    def test_from_service_account_info_empty_universe_domain_in_json_raises(
        self, empty_ud
    ):
        """Empty or whitespace universe_domain in JSON raises InvalidValue."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = empty_ud

        with pytest.raises(
            exceptions.InvalidValue,
            match="Universe domain must be a valid non-empty domain string.",
        ):
            service_account.Credentials.from_service_account_info(info)

    def test_from_service_account_info_does_not_inject_default_into_kwargs(self):
        """Factory does not inject DEFAULT_UNIVERSE_DOMAIN when key is absent from info."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info.pop("universe_domain", None)

        with mock.patch.object(
            service_account.Credentials, "__init__", return_value=None
        ) as mock_init:
            service_account.Credentials.from_service_account_info(info)
            _, kwargs = mock_init.call_args
            assert "universe_domain" not in kwargs

    def test_from_service_account_info_args(self):
        info = SERVICE_ACCOUNT_INFO.copy()
        scopes = ["email", "profile"]
        subject = "subject"
        additional_claims = {"meta": "data"}

        credentials = service_account.Credentials.from_service_account_info(
            info, scopes=scopes, subject=subject, additional_claims=additional_claims
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials.project_id == info["project_id"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]
        assert credentials._scopes == scopes
        assert credentials._subject == subject
        assert credentials._additional_claims == additional_claims
        assert not credentials._always_use_jwt_access

    def test_from_service_account_file(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_JSON_FILE
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials.project_id == info["project_id"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]

    def test_from_service_account_file_non_gdu(self):
        info = SERVICE_ACCOUNT_INFO_NON_GDU.copy()

        credentials = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_NON_GDU_JSON_FILE
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials.project_id == info["project_id"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]
        assert credentials._universe_domain == FAKE_UNIVERSE_DOMAIN
        assert credentials._always_use_jwt_access

    def test_from_service_account_file_args(self):
        info = SERVICE_ACCOUNT_INFO.copy()
        scopes = ["email", "profile"]
        subject = "subject"
        additional_claims = {"meta": "data"}

        credentials = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_JSON_FILE,
            subject=subject,
            scopes=scopes,
            additional_claims=additional_claims,
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials.project_id == info["project_id"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]
        assert credentials._scopes == scopes
        assert credentials._subject == subject
        assert credentials._additional_claims == additional_claims

    def test_default_state(self):
        credentials = self.make_credentials()
        assert not credentials.valid
        # Expiration hasn't been set yet
        assert not credentials.expired
        # Scopes haven't been specified yet
        assert credentials.requires_scopes

    def test_sign_bytes(self):
        credentials = self.make_credentials()
        to_sign = b"123"
        signature = credentials.sign_bytes(to_sign)
        assert crypt.verify_signature(to_sign, signature, PUBLIC_CERT_BYTES)

    def test_signer(self):
        credentials = self.make_credentials()
        assert isinstance(credentials.signer, crypt.Signer)

    def test_signer_email(self):
        credentials = self.make_credentials()
        assert credentials.signer_email == self.SERVICE_ACCOUNT_EMAIL

    def test_create_scoped(self):
        credentials = self.make_credentials()
        scopes = ["email", "profile"]
        credentials = credentials.with_scopes(scopes)
        assert credentials._scopes == scopes

    def test_with_claims(self):
        credentials = self.make_credentials()
        new_credentials = credentials.with_claims({"meep": "moop"})
        assert new_credentials._additional_claims == {"meep": "moop"}

    def test_with_quota_project(self):
        credentials = self.make_credentials()
        new_credentials = credentials.with_quota_project("new-project-456")
        assert new_credentials.quota_project_id == "new-project-456"
        request = mock.create_autospec(transport.Request, instance=True)
        hdrs = {}
        new_credentials.token = "tok"
        new_credentials.before_request(request, "GET", "https://example.com", hdrs)
        assert hdrs.get("x-goog-user-project") == "new-project-456"

    def test_copy_regional_access_boundary_manager_state_and_config_with_scopes(self):
        credentials = self.make_credentials()
        credentials._rab_manager._data = mock.sentinel.rab_data
        credentials._rab_manager._use_blocking_regional_access_boundary_lookup = True

        new_credentials = credentials.with_scopes(["scope-foo"])

        # Verify references to boundary data are shared
        assert new_credentials._rab_manager._data == mock.sentinel.rab_data
        # Verify blocking config flag is preserved
        assert (
            new_credentials._rab_manager._use_blocking_regional_access_boundary_lookup
            is True
        )
        # Verify target manager object is not replaced
        assert new_credentials._rab_manager is not credentials._rab_manager

    def test_copy_regional_access_boundary_manager_state_and_config_with_quota_project(
        self,
    ):
        credentials = self.make_credentials()
        credentials._rab_manager._data = mock.sentinel.rab_data
        credentials._rab_manager._use_blocking_regional_access_boundary_lookup = True

        new_credentials = credentials.with_quota_project("new-project-foo")

        # Verify references to boundary data are shared
        assert new_credentials._rab_manager._data == mock.sentinel.rab_data
        # Verify blocking config flag is preserved
        assert (
            new_credentials._rab_manager._use_blocking_regional_access_boundary_lookup
            is True
        )
        # Verify target manager object is not replaced
        assert new_credentials._rab_manager is not credentials._rab_manager

    def test_build_regional_access_boundary_lookup_url_standard(self, monkeypatch):
        from google.auth.transport import _mtls_helper

        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: False)

        credentials = self.make_credentials()
        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/{}/allowedLocations".format(
            credentials.service_account_email
        )
        assert url == expected_url

    def test_build_regional_access_boundary_lookup_url_mtls(self, monkeypatch):
        from google.auth.transport import _mtls_helper

        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: True)

        credentials = self.make_credentials()
        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.mtls.googleapis.com/v1/projects/-/serviceAccounts/{}/allowedLocations".format(
            credentials.service_account_email
        )
        assert url == expected_url

    def test_build_regional_access_boundary_lookup_url_with_subject(self):
        credentials = self.make_credentials().with_subject("user@example.com")
        assert credentials._build_regional_access_boundary_lookup_url() is None

    def test_rab_lookup_requires_explicit_default_universe_domain(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        info_without_universe = SERVICE_ACCOUNT_INFO.copy()
        info_without_universe.pop("universe_domain", None)
        omitted_creds = service_account.Credentials.from_service_account_info(
            info_without_universe
        )

        assert omitted_creds.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert omitted_creds._is_regional_access_boundary_lookup_required() is False
        assert (
            omitted_creds.with_scopes(
                ["email"]
            )._is_regional_access_boundary_lookup_required()
            is False
        )
        assert (
            omitted_creds.with_quota_project(
                "p"
            )._is_regional_access_boundary_lookup_required()
            is False
        )

        info_with_universe = info_without_universe.copy()
        info_with_universe["universe_domain"] = DEFAULT_UNIVERSE_DOMAIN
        explicit_creds = service_account.Credentials.from_service_account_info(
            info_with_universe
        )
        assert explicit_creds._is_regional_access_boundary_lookup_required() is True

    def test_with_token_uri(self):
        credentials = self.make_credentials()
        new_token_uri = "https://example2.com/oauth2/token"
        assert credentials._token_uri == self.TOKEN_URI
        creds_with_new_token_uri = credentials.with_token_uri(new_token_uri)
        assert creds_with_new_token_uri._token_uri == new_token_uri

    def test_with_universe_domain(self):
        credentials = self.make_credentials()

        new_credentials = credentials.with_universe_domain("dummy_universe.com")
        assert new_credentials.universe_domain == "dummy_universe.com"
        assert new_credentials._always_use_jwt_access

        new_credentials = credentials.with_universe_domain("googleapis.com")
        assert new_credentials.universe_domain == "googleapis.com"
        assert not new_credentials._always_use_jwt_access

    def test__with_always_use_jwt_access(self):
        credentials = self.make_credentials()
        assert not credentials._always_use_jwt_access

        new_credentials = credentials.with_always_use_jwt_access(True)
        assert new_credentials._always_use_jwt_access

    def test__with_always_use_jwt_access_non_default_universe_domain(self):
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        with pytest.raises(exceptions.InvalidValue) as excinfo:
            credentials.with_always_use_jwt_access(False)

        assert excinfo.match(
            "always_use_jwt_access should be True for non-default universe domain"
        )

    def test__make_authorization_grant_assertion(self):
        credentials = self.make_credentials()
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        assert payload["aud"] == service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT

    def test__make_authorization_grant_assertion_scoped(self):
        credentials = self.make_credentials()
        scopes = ["email", "profile"]
        credentials = credentials.with_scopes(scopes)
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["scope"] == "email profile"

    def test__make_authorization_grant_assertion_subject(self):
        credentials = self.make_credentials()
        subject = "user@example.com"
        credentials = credentials.with_subject(subject)
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["sub"] == subject

    def test_apply_with_quota_project_id(self):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            quota_project_id="quota-project-123",
        )

        headers = {}
        credentials.apply(headers, token="token")

        assert headers["x-goog-user-project"] == "quota-project-123"
        assert "token" in headers["authorization"]

    def test_apply_with_no_quota_project_id(self):
        credentials = service_account.Credentials(
            SIGNER, self.SERVICE_ACCOUNT_EMAIL, self.TOKEN_URI
        )

        headers = {}
        credentials.apply(headers, token="token")

        assert "x-goog-user-project" not in headers
        assert "token" in headers["authorization"]

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt(self, jwt):
        credentials = service_account.Credentials(
            SIGNER, self.SERVICE_ACCOUNT_EMAIL, self.TOKEN_URI
        )

        audience = "https://pubsub.googleapis.com"
        credentials._create_self_signed_jwt(audience)
        jwt.from_signing_credentials.assert_called_once_with(credentials, audience)

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_with_user_scopes(self, jwt):
        credentials = service_account.Credentials(
            SIGNER, self.SERVICE_ACCOUNT_EMAIL, self.TOKEN_URI, scopes=["foo"]
        )

        audience = "https://pubsub.googleapis.com"
        credentials._create_self_signed_jwt(audience)

        # JWT should not be created if there are user-defined scopes
        jwt.from_signing_credentials.assert_not_called()

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_always_use_jwt_access_with_audience(self, jwt):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            default_scopes=["bar", "foo"],
            always_use_jwt_access=True,
        )

        audience = "https://pubsub.googleapis.com"
        credentials._create_self_signed_jwt(audience)
        jwt.from_signing_credentials.assert_called_once_with(credentials, audience)

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_always_use_jwt_access_with_audience_similar_jwt_is_reused(
        self, jwt
    ):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            default_scopes=["bar", "foo"],
            always_use_jwt_access=True,
        )

        audience = "https://pubsub.googleapis.com"
        credentials._create_self_signed_jwt(audience)
        credentials._jwt_credentials._audience = audience
        credentials._create_self_signed_jwt(audience)
        jwt.from_signing_credentials.assert_called_once_with(credentials, audience)

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_always_use_jwt_access_with_scopes(self, jwt):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            scopes=["bar", "foo"],
            always_use_jwt_access=True,
        )

        audience = "https://pubsub.googleapis.com"
        credentials._create_self_signed_jwt(audience)
        jwt.from_signing_credentials.assert_called_once_with(
            credentials, None, additional_claims={"scope": "bar foo"}
        )

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_always_use_jwt_access_with_scopes_similar_jwt_is_reused(
        self, jwt
    ):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            scopes=["bar", "foo"],
            always_use_jwt_access=True,
        )

        audience = "https://pubsub.googleapis.com"
        credentials._create_self_signed_jwt(audience)
        credentials._jwt_credentials.additional_claims = {"scope": "bar foo"}
        credentials._create_self_signed_jwt(audience)
        jwt.from_signing_credentials.assert_called_once_with(
            credentials, None, additional_claims={"scope": "bar foo"}
        )

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_always_use_jwt_access_with_default_scopes(
        self, jwt
    ):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            default_scopes=["bar", "foo"],
            always_use_jwt_access=True,
        )

        credentials._create_self_signed_jwt(None)
        jwt.from_signing_credentials.assert_called_once_with(
            credentials, None, additional_claims={"scope": "bar foo"}
        )

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_always_use_jwt_access_with_default_scopes_similar_jwt_is_reused(
        self, jwt
    ):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            default_scopes=["bar", "foo"],
            always_use_jwt_access=True,
        )

        credentials._create_self_signed_jwt(None)
        credentials._jwt_credentials.additional_claims = {"scope": "bar foo"}
        credentials._create_self_signed_jwt(None)
        jwt.from_signing_credentials.assert_called_once_with(
            credentials, None, additional_claims={"scope": "bar foo"}
        )

    @mock.patch("google.auth.jwt.Credentials", instance=True, autospec=True)
    def test__create_self_signed_jwt_always_use_jwt_access(self, jwt):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            always_use_jwt_access=True,
        )

        credentials._create_self_signed_jwt(None)
        jwt.from_signing_credentials.assert_not_called()

    def test_token_usage_metrics_assertion(self):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            always_use_jwt_access=False,
        )
        credentials.token = "token"
        credentials.expiry = None

        headers = {}
        credentials.before_request(mock.Mock(), None, None, headers)
        assert headers["authorization"] == "Bearer token"
        assert headers["x-goog-api-client"] == "cred-type/sa"

    def test_token_usage_metrics_self_signed_jwt(self):
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            always_use_jwt_access=True,
        )
        credentials._create_self_signed_jwt("foo.googleapis.com")
        credentials.token = "token"
        credentials.expiry = None

        headers = {}
        credentials.before_request(mock.Mock(), None, None, headers)
        assert headers["authorization"] == "Bearer token"
        assert headers["x-goog-api-client"] == "cred-type/jwt"

    @mock.patch("google.oauth2._client.jwt_grant", autospec=True)
    def test_refresh_success(self, jwt_grant):
        credentials = self.make_credentials()
        token = "token"
        jwt_grant.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        request = mock.create_autospec(transport.Request, instance=True)

        # Refresh credentials
        credentials.refresh(request)

        # Check jwt grant call.
        assert jwt_grant.called

        called_request, token_uri, assertion = jwt_grant.call_args[0]
        assert called_request == request
        assert token_uri == credentials._token_uri
        assert jwt.decode(assertion, PUBLIC_CERT_BYTES)
        # No further assertion done on the token, as there are separate tests
        # for checking the authorization grant assertion.

        # Check that the credentials have the token.
        assert credentials.token == token

        # Check that the credentials are valid (have a token and are not expired).
        assert credentials.valid

    @mock.patch("google.oauth2._client.jwt_grant", autospec=True)
    def test_before_request_refreshes(self, jwt_grant):
        credentials = self.make_credentials()
        token = "token"
        jwt_grant.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            None,
        )
        request = mock.create_autospec(transport.Request, instance=True)

        # Credentials should start as invalid
        assert not credentials.valid

        # before_request should cause a refresh
        credentials.before_request(request, "GET", "http://example.com?a=1#3", {})

        # The refresh endpoint should've been called.
        assert jwt_grant.called

        # Credentials should now be valid.
        assert credentials.valid

    @mock.patch("google.auth.jwt.Credentials._make_jwt")
    def test_refresh_with_jwt_credentials(self, make_jwt):
        credentials = self.make_credentials()
        credentials._create_self_signed_jwt("https://pubsub.googleapis.com")

        request = mock.create_autospec(transport.Request, instance=True)

        token = "token"
        expiry = _helpers.utcnow() + datetime.timedelta(seconds=500)
        make_jwt.return_value = (b"token", expiry)

        # Credentials should start as invalid
        assert not credentials.valid

        # before_request should cause a refresh
        credentials.before_request(request, "GET", "http://example.com?a=1#3", {})

        # Credentials should now be valid.
        assert credentials.valid

        # Assert make_jwt was called
        assert make_jwt.call_count == 1

        assert credentials.token == token
        assert credentials.expiry == expiry

    def test_refresh_with_jwt_credentials_token_type_check(self):
        credentials = self.make_credentials()
        credentials._create_self_signed_jwt("https://pubsub.googleapis.com")
        credentials.refresh(mock.Mock())

        # Credentials token should be a JWT string.
        assert isinstance(credentials.token, str)
        payload = jwt.decode(credentials.token, verify=False)
        assert payload["aud"] == "https://pubsub.googleapis.com"

    @mock.patch("google.oauth2._client.jwt_grant", autospec=True)
    @mock.patch("google.auth.jwt.Credentials.refresh", autospec=True)
    def test_refresh_jwt_not_used_for_domain_wide_delegation(
        self, self_signed_jwt_refresh, jwt_grant
    ):
        # Create a domain wide delegation credentials by setting the subject.
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            always_use_jwt_access=True,
            subject="subject",
        )
        credentials._create_self_signed_jwt("https://pubsub.googleapis.com")
        jwt_grant.return_value = (
            "token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        request = mock.create_autospec(transport.Request, instance=True)

        # Refresh credentials
        credentials.refresh(request)

        # Make sure we are using jwt_grant and not self signed JWT refresh
        # method to obtain the token.
        assert jwt_grant.called
        assert not self_signed_jwt_refresh.called

    def test_refresh_missing_jwt_credentials(self):
        credentials = self.make_credentials()
        credentials = credentials.with_scopes(["foo", "bar"])
        credentials = credentials.with_always_use_jwt_access(True)
        assert not credentials._jwt_credentials

        credentials.refresh(mock.Mock())

        # jwt credentials should have been automatically created with scopes
        assert credentials._jwt_credentials is not None

    def test_refresh_non_gdu_domain_wide_delegation_not_supported(self):
        credentials = self.make_credentials(universe_domain="foo")
        credentials._subject = "bar@example.com"
        credentials._create_self_signed_jwt("https://pubsub.googleapis.com")

        with pytest.raises(exceptions.RefreshError) as excinfo:
            credentials.refresh(None)
        assert excinfo.match("domain wide delegation is not supported")

    def test_with_claims_clears_jwt_credentials(self):
        """with_claims clears cached self-signed JWT credentials so stale JWT state is not reused."""
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        credentials._create_self_signed_jwt(f"https://compute.{FAKE_UNIVERSE_DOMAIN}/")
        assert credentials._jwt_credentials is not None

        updated = credentials.with_claims({"custom_key": "custom_val"})

        # FAILS WITHOUT FIX:
        # _make_copy() cloned _jwt_credentials, so updated._jwt_credentials is not None.
        assert updated._jwt_credentials is None

    def test_refresh_unscoped_non_default_universe_domain_requires_self_signed_jwt(
        self,
    ):
        """Unscoped non-default universe refresh raises RefreshError without audience."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            scopes=None,
            default_scopes=None,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)
        response = mock.create_autospec(transport.Response, instance=True)
        response.status = 200
        response.data = json.dumps(
            {
                "access_token": "token",
                "expires_in": 3600,
                "token_type": "Bearer",
            }
        ).encode("utf-8")
        request.return_value = response

        assert credentials._always_use_jwt_access
        assert credentials._jwt_credentials is None

        with pytest.raises(
            exceptions.RefreshError,
            match="self-signed JWT credentials could not be created",
        ):
            credentials.refresh(request)

        request.assert_not_called()

    def test_before_request_unscoped_non_default_universe_domain_derives_audience(self):
        """Unscoped non-default universe before_request derives audience from URL."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            scopes=None,
            default_scopes=None,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)
        response = mock.create_autospec(transport.Response, instance=True)
        response.status = 200
        response.data = json.dumps(
            {
                "access_token": "token",
                "expires_in": 3600,
                "token_type": "Bearer",
            }
        ).encode("utf-8")
        request.return_value = response

        headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b?alt=json",
            headers,
        )

        request.assert_not_called()
        assert credentials._jwt_credentials is None
        assert credentials.token is None
        assert headers["x-goog-api-client"] == metrics.CRED_TYPE_SA_JWT
        assert headers["authorization"].startswith("Bearer ")
        first_token = headers["authorization"].split(" ", 1)[1]
        payload = jwt.decode(first_token, PUBLIC_CERT_BYTES)
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        assert payload["aud"] == f"https://storage.{FAKE_UNIVERSE_DOMAIN}/"

        # A subsequent request to the same host reuses the cached token.
        same_host_headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/o",
            same_host_headers,
        )
        assert same_host_headers["authorization"] == f"Bearer {first_token}"

        # A subsequent request to a different host derives and caches its own
        # audience without evicting the first host's cached token.
        other_host_headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/v1/projects/p/topics",
            other_host_headers,
        )
        request.assert_not_called()
        second_token = other_host_headers["authorization"].split(" ", 1)[1]
        second_payload = jwt.decode(second_token, PUBLIC_CERT_BYTES)
        assert second_payload["aud"] == f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/"

        # Alternating back to the first host reuses the cached token (no thrashing).
        return_host_headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b",
            return_host_headers,
        )
        assert return_host_headers["authorization"] == f"Bearer {first_token}"

        # Expiring the cached entry causes a fresh token to be minted.
        cached_jwt_creds = credentials._url_jwt_credentials_cache[
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/"
        ]
        cached_jwt_creds.expiry = _helpers.utcnow() - datetime.timedelta(seconds=10)
        with mock.patch.object(
            cached_jwt_creds, "refresh", wraps=cached_jwt_creds.refresh
        ) as refresh_spy:
            refreshed_headers = {}
            credentials.before_request(
                request,
                "GET",
                f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b",
                refreshed_headers,
            )
            refresh_spy.assert_called_once_with(request)
        refreshed_payload = jwt.decode(
            refreshed_headers["authorization"].split(" ", 1)[1], PUBLIC_CERT_BYTES
        )
        assert refreshed_payload["aud"] == f"https://storage.{FAKE_UNIVERSE_DOMAIN}/"

    def test_before_request_unscoped_non_default_universe_domain_without_hostname(self):
        """Unscoped non-default universe before_request fails if URL has no host."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            scopes=None,
            default_scopes=None,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)
        response = mock.create_autospec(transport.Response, instance=True)
        response.status = 200
        response.data = json.dumps(
            {
                "access_token": "token",
                "expires_in": 3600,
                "token_type": "Bearer",
            }
        ).encode("utf-8")
        request.return_value = response

        with pytest.raises(exceptions.RefreshError):
            credentials.before_request(request, "GET", "/storage/v1/b", {})

        request.assert_not_called()

    def test_before_request_scoped_non_default_universe_domain_uses_scopes(self):
        """Scoped non-default universe before_request keeps scope-based self-signed JWT."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            scopes=["https://www.googleapis.com/auth/cloud-platform"],
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)

        headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b",
            headers,
        )

        request.assert_not_called()
        token = headers["authorization"].split(" ", 1)[1]
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["scope"] == "https://www.googleapis.com/auth/cloud-platform"
        assert "aud" not in payload
        assert not credentials._url_jwt_credentials_cache

    def test_before_request_preserves_explicit_jwt_audience(self):
        """Explicitly configured JWT audience is not overwritten by request URLs."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        explicit_audience = f"https://compute.{FAKE_UNIVERSE_DOMAIN}/"
        credentials._create_self_signed_jwt(explicit_audience)
        request = mock.create_autospec(transport.Request, instance=True)

        headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://us-central1-compute.{FAKE_UNIVERSE_DOMAIN}/v1/projects",
            headers,
        )

        request.assert_not_called()
        token = headers["authorization"].split(" ", 1)[1]
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["aud"] == explicit_audience
        assert not credentials._url_jwt_credentials_cache

    def test_before_request_default_scopes_non_default_universe_domain_uses_default_scopes(
        self,
    ):
        """Default-scoped non-default universe before_request keeps default scopes."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            scopes=None,
            default_scopes=["https://www.googleapis.com/auth/cloud-platform"],
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)

        headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://us-central1-aiplatform.{FAKE_UNIVERSE_DOMAIN}/v1/projects",
            headers,
        )

        request.assert_not_called()
        token = headers["authorization"].split(" ", 1)[1]
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["scope"] == "https://www.googleapis.com/auth/cloud-platform"
        assert "aud" not in payload
        assert not credentials._url_jwt_credentials_cache

    @mock.patch("google.oauth2._client.jwt_grant", autospec=True)
    def test_before_request_preserves_subject_credentials_without_deriving_url_audience(
        self, jwt_grant
    ):
        """Domain-wide delegation credentials do not derive URL audiences or drop tokens."""
        jwt_grant.return_value = (
            "oauth-token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            always_use_jwt_access=True,
            subject="user@example.com",
        )
        request = mock.create_autospec(transport.Request, instance=True)

        first_headers = {}
        credentials.before_request(
            request, "GET", "https://storage.googleapis.com/storage/v1/b", first_headers
        )
        second_headers = {}
        credentials.before_request(
            request, "GET", "https://pubsub.googleapis.com/v1/topics", second_headers
        )

        assert jwt_grant.call_count == 1
        assert credentials._jwt_credentials is None
        assert not credentials._url_jwt_credentials_cache
        assert first_headers["authorization"] == "Bearer oauth-token"
        assert second_headers["authorization"] == "Bearer oauth-token"

    def test_create_self_signed_jwt_none_preserves_url_derivation(self):
        """No-op _create_self_signed_jwt(None) keeps URL derivation active."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)

        first_headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b",
            first_headers,
        )

        # Calling _create_self_signed_jwt(None) is a no-op and keeps URL
        # derivation working for other hosts.
        credentials._create_self_signed_jwt(None)

        second_headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/v1/projects/p/topics",
            second_headers,
        )
        second_payload = jwt.decode(
            second_headers["authorization"].split(" ", 1)[1], PUBLIC_CERT_BYTES
        )
        assert second_payload["aud"] == f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/"

        # Passing an explicit audience pins it so later URLs do not override it.
        explicit_audience = f"https://compute.{FAKE_UNIVERSE_DOMAIN}/"
        credentials._create_self_signed_jwt(explicit_audience)

        third_headers = {}
        credentials.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b",
            third_headers,
        )
        third_payload = jwt.decode(
            third_headers["authorization"].split(" ", 1)[1], PUBLIC_CERT_BYTES
        )
        assert third_payload["aud"] == explicit_audience

    def test_before_request_concurrent_multi_host_thread_safe(self):
        """Concurrent multi-host before_request calls get matching per-host JWTs."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)
        hosts = [
            f"storage.{FAKE_UNIVERSE_DOMAIN}",
            f"pubsub.{FAKE_UNIVERSE_DOMAIN}",
            f"compute.{FAKE_UNIVERSE_DOMAIN}",
        ]

        def call_before_request(host):
            headers = {}
            credentials.before_request(request, "GET", f"https://{host}/v1/x", headers)
            payload = jwt.decode(
                headers["authorization"].split(" ", 1)[1], PUBLIC_CERT_BYTES
            )
            return host, payload["aud"]

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            futures = [
                executor.submit(call_before_request, hosts[i % len(hosts)])
                for i in range(30)
            ]
            results = [f.result() for f in futures]

        request.assert_not_called()
        for host, aud in results:
            assert aud == f"https://{host}/"

    def test_pickle_roundtrip_with_url_jwt_cache(self):
        """Credentials with populated URL JWT cache can be pickled and unpickled."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)
        credentials.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b",
            {},
        )
        assert f"https://storage.{FAKE_UNIVERSE_DOMAIN}/" in (
            credentials._url_jwt_credentials_cache
        )

        restored = pickle.loads(pickle.dumps(credentials))
        assert not restored._url_jwt_credentials_cache

        headers = {}
        restored.before_request(
            request,
            "GET",
            f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/v1/projects/p/topics",
            headers,
        )
        payload = jwt.decode(
            headers["authorization"].split(" ", 1)[1], PUBLIC_CERT_BYTES
        )
        assert payload["aud"] == f"https://pubsub.{FAKE_UNIVERSE_DOMAIN}/"

    def test_refresh_self_signed_jwt_for_url(self):
        """_refresh_self_signed_jwt_for_url re-mints cached URL JWTs when applicable."""
        credentials = service_account.Credentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        request = mock.create_autospec(transport.Request, instance=True)
        target_url = f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b"
        real_now = _helpers.utcnow()
        past_time = real_now - datetime.timedelta(seconds=30)

        with mock.patch.object(_helpers, "utcnow", return_value=past_time):
            first_headers = {}
            credentials.before_request(request, "GET", target_url, first_headers)

        with mock.patch.object(_helpers, "utcnow", return_value=real_now):
            assert credentials._refresh_self_signed_jwt_for_url(request, target_url)
            second_headers = {}
            credentials.before_request(request, "GET", target_url, second_headers)

        request.assert_not_called()
        first_token = first_headers["authorization"].split(" ", 1)[1]
        second_token = second_headers["authorization"].split(" ", 1)[1]
        assert first_token != second_token
        first_payload = jwt.decode(first_token, PUBLIC_CERT_BYTES)
        second_payload = jwt.decode(second_token, PUBLIC_CERT_BYTES)
        assert first_payload["aud"] == f"https://storage.{FAKE_UNIVERSE_DOMAIN}/"
        assert second_payload["aud"] == f"https://storage.{FAKE_UNIVERSE_DOMAIN}/"
        assert second_payload["iat"] > first_payload["iat"]

        # Relative URLs and non-URL-JWT credentials return False.
        assert not credentials._refresh_self_signed_jwt_for_url(
            request, "/storage/v1/b"
        )
        scoped = credentials.with_scopes(
            ["https://www.googleapis.com/auth/cloud-platform"]
        )
        assert not scoped._refresh_self_signed_jwt_for_url(request, target_url)
        default_creds = self.make_credentials()
        assert not default_creds._refresh_self_signed_jwt_for_url(request, target_url)

    @pytest.mark.parametrize(
        "url,expected",
        [
            (
                "https://storage.universe.foo:443/storage/v1/b",
                "https://storage.universe.foo/",
            ),
            (
                "https://STORAGE.UNIVERSE.FOO/storage/v1/b",
                "https://storage.universe.foo/",
            ),
            ("http://[::1]:8080/storage/v1/b", "https://[::1]/"),
            ("https://[invalid/path", None),
            ("/storage/v1/b", None),
            (None, None),
        ],
    )
    def test_derive_self_signed_jwt_audience_url_edge_cases(self, url, expected):
        """URL audience derivation normalizes hosts, brackets IPv6, and rejects malformed URLs."""
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        assert credentials._derive_self_signed_jwt_audience(url) == expected

    def test_unpickle_legacy_state_without_url_jwt_cache(self):
        """Unpickling pre-change state initializes URL JWT lock and cache."""
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        legacy_state = credentials.__getstate__()
        assert "_url_jwt_credentials_lock" not in legacy_state
        assert "_url_jwt_credentials_cache" not in legacy_state

        restored = service_account.Credentials.__new__(service_account.Credentials)
        restored.__setstate__(legacy_state)

        request = mock.create_autospec(transport.Request, instance=True)
        headers = {}
        restored.before_request(
            request,
            "GET",
            f"https://storage.{FAKE_UNIVERSE_DOMAIN}/storage/v1/b",
            headers,
        )
        payload = jwt.decode(
            headers["authorization"].split(" ", 1)[1], PUBLIC_CERT_BYTES
        )
        assert payload["aud"] == f"https://storage.{FAKE_UNIVERSE_DOMAIN}/"

    def test_url_jwt_credentials_cache_evicts_lru_entry(self, monkeypatch):
        """URL-derived JWT cache enforces its bounded LRU maxsize."""
        monkeypatch.setattr(service_account, "_DEFAULT_URL_JWT_CACHE_SIZE", 2)
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        request = mock.create_autospec(transport.Request, instance=True)

        credentials.before_request(
            request, "GET", f"https://a.{FAKE_UNIVERSE_DOMAIN}/v1", {}
        )
        credentials.before_request(
            request, "GET", f"https://b.{FAKE_UNIVERSE_DOMAIN}/v1", {}
        )
        # Touch 'a' so 'b' becomes least recently used.
        credentials.before_request(
            request, "GET", f"https://a.{FAKE_UNIVERSE_DOMAIN}/v1", {}
        )
        credentials.before_request(
            request, "GET", f"https://c.{FAKE_UNIVERSE_DOMAIN}/v1", {}
        )

        assert set(credentials._url_jwt_credentials_cache.keys()) == {
            f"https://a.{FAKE_UNIVERSE_DOMAIN}/",
            f"https://c.{FAKE_UNIVERSE_DOMAIN}/",
        }


class TestIDTokenCredentials(object):
    SERVICE_ACCOUNT_EMAIL = "service-account@example.com"
    TOKEN_URI = "https://example.com/oauth2/token"
    TARGET_AUDIENCE = "https://example.com"

    @classmethod
    def make_credentials(cls, universe_domain=DEFAULT_UNIVERSE_DOMAIN):
        return service_account.IDTokenCredentials(
            SIGNER,
            cls.SERVICE_ACCOUNT_EMAIL,
            cls.TOKEN_URI,
            cls.TARGET_AUDIENCE,
            universe_domain=universe_domain,
        )

    def test_constructor_no_universe_domain(self):
        credentials = service_account.IDTokenCredentials(
            SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            self.TARGET_AUDIENCE,
            universe_domain=None,
        )
        assert credentials.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert credentials._universe_domain is None

    def test_inherits_credentials_with_universe_domain(self):
        """IDTokenCredentials implements the CredentialsWithUniverseDomain interface."""
        credentials = self.make_credentials()
        assert isinstance(credentials, CredentialsWithUniverseDomain)

    def test_from_service_account_info(self):
        credentials = service_account.IDTokenCredentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO, target_audience=self.TARGET_AUDIENCE
        )

        assert credentials._signer.key_id == SERVICE_ACCOUNT_INFO["private_key_id"]
        assert credentials.service_account_email == SERVICE_ACCOUNT_INFO["client_email"]
        assert credentials._token_uri == SERVICE_ACCOUNT_INFO["token_uri"]
        assert credentials._target_audience == self.TARGET_AUDIENCE
        assert not credentials._use_iam_endpoint

    def test_from_service_account_info_non_gdu(self):
        credentials = service_account.IDTokenCredentials.from_service_account_info(
            SERVICE_ACCOUNT_INFO_NON_GDU, target_audience=self.TARGET_AUDIENCE
        )

        assert (
            credentials._signer.key_id == SERVICE_ACCOUNT_INFO_NON_GDU["private_key_id"]
        )
        assert (
            credentials.service_account_email
            == SERVICE_ACCOUNT_INFO_NON_GDU["client_email"]
        )
        assert credentials._token_uri == SERVICE_ACCOUNT_INFO_NON_GDU["token_uri"]
        assert credentials._target_audience == self.TARGET_AUDIENCE
        assert credentials._use_iam_endpoint

    @pytest.mark.parametrize("info_universe_domain", [None, ""])
    @mock.patch(
        "google.oauth2._client.call_iam_generate_id_token_endpoint", autospec=True
    )
    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_from_service_account_info_explicit_universe_domain_preserved(
        self,
        id_token_jwt_grant,
        call_iam_generate_id_token_endpoint,
        info_universe_domain,
    ):
        """Explicit universe_domain kwarg wins over null or empty JSON values."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = info_universe_domain
        expiry = _helpers.utcnow() + datetime.timedelta(seconds=500)
        call_iam_generate_id_token_endpoint.return_value = ("id_token", expiry)
        id_token_jwt_grant.return_value = ("id_token", expiry, {})

        credentials = service_account.IDTokenCredentials.from_service_account_info(
            info,
            target_audience=self.TARGET_AUDIENCE,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )

        assert credentials.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert credentials._use_iam_endpoint is True

        request = mock.create_autospec(transport.Request, instance=True)
        credentials.refresh(request)

        call_iam_generate_id_token_endpoint.assert_called_once()
        id_token_jwt_grant.assert_not_called()

    def test_from_service_account_info_explicit_none_universe_domain_overrides_info(
        self,
    ):
        """Explicit None universe_domain kwarg overrides the JSON value and defaults."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = FAKE_UNIVERSE_DOMAIN

        credentials = service_account.IDTokenCredentials.from_service_account_info(
            info,
            target_audience=self.TARGET_AUDIENCE,
            universe_domain=None,
        )

        assert credentials.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert not credentials._use_iam_endpoint

    @pytest.mark.parametrize("empty_ud", ["", "   "])
    def test_id_token_from_service_account_info_explicit_empty_universe_domain_raises(
        self, empty_ud
    ):
        """Explicit empty or whitespace universe_domain kwarg raises InvalidValue."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = FAKE_UNIVERSE_DOMAIN

        with pytest.raises(
            exceptions.InvalidValue,
            match="Universe domain must be a valid non-empty domain string.",
        ):
            service_account.IDTokenCredentials.from_service_account_info(
                info,
                target_audience=self.TARGET_AUDIENCE,
                universe_domain=empty_ud,
            )

    @pytest.mark.parametrize("empty_ud", ["", "   "])
    def test_id_token_from_service_account_info_empty_universe_domain_in_json_raises(
        self, empty_ud
    ):
        """Empty or whitespace universe_domain in JSON raises InvalidValue."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info["universe_domain"] = empty_ud

        with pytest.raises(
            exceptions.InvalidValue,
            match="Universe domain must be a valid non-empty domain string.",
        ):
            service_account.IDTokenCredentials.from_service_account_info(
                info, target_audience=self.TARGET_AUDIENCE
            )

    def test_from_service_account_file(self):
        info = SERVICE_ACCOUNT_INFO.copy()

        credentials = service_account.IDTokenCredentials.from_service_account_file(
            SERVICE_ACCOUNT_JSON_FILE, target_audience=self.TARGET_AUDIENCE
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]
        assert credentials._target_audience == self.TARGET_AUDIENCE
        assert not credentials._use_iam_endpoint

    def test_from_service_account_file_non_gdu(self):
        info = SERVICE_ACCOUNT_INFO_NON_GDU.copy()

        credentials = service_account.IDTokenCredentials.from_service_account_file(
            SERVICE_ACCOUNT_NON_GDU_JSON_FILE, target_audience=self.TARGET_AUDIENCE
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]
        assert credentials._target_audience == self.TARGET_AUDIENCE
        assert credentials._use_iam_endpoint

    def test_default_state(self):
        credentials = self.make_credentials()
        assert not credentials.valid
        # Expiration hasn't been set yet
        assert not credentials.expired

    def test_sign_bytes(self):
        credentials = self.make_credentials()
        to_sign = b"123"
        signature = credentials.sign_bytes(to_sign)
        assert crypt.verify_signature(to_sign, signature, PUBLIC_CERT_BYTES)

    def test_signer(self):
        credentials = self.make_credentials()
        assert isinstance(credentials.signer, crypt.Signer)

    def test_signer_email(self):
        credentials = self.make_credentials()
        assert credentials.signer_email == self.SERVICE_ACCOUNT_EMAIL

    def test_with_target_audience(self):
        credentials = self.make_credentials()
        new_credentials = credentials.with_target_audience("https://new.example.com")
        assert new_credentials._target_audience == "https://new.example.com"

    def test__with_use_iam_endpoint(self):
        credentials = self.make_credentials()
        new_credentials = credentials._with_use_iam_endpoint(True)
        assert new_credentials._use_iam_endpoint

    def test__with_use_iam_endpoint_non_default_universe_domain(self):
        credentials = self.make_credentials(universe_domain=FAKE_UNIVERSE_DOMAIN)
        with pytest.raises(exceptions.InvalidValue) as excinfo:
            credentials._with_use_iam_endpoint(False)

        assert excinfo.match(
            "use_iam_endpoint should be True for non-default universe domain"
        )

    def test_with_quota_project(self):
        credentials = self.make_credentials()
        new_credentials = credentials.with_quota_project("project-foo")
        assert new_credentials._quota_project_id == "project-foo"

    def test_with_token_uri(self):
        credentials = self.make_credentials()
        new_token_uri = "https://example2.com/oauth2/token"
        assert credentials._token_uri == self.TOKEN_URI
        creds_with_new_token_uri = credentials.with_token_uri(new_token_uri)
        assert creds_with_new_token_uri._token_uri == new_token_uri

    def test_with_universe_domain(self):
        """with_universe_domain updates domain, IAM endpoint, and IAM flow flag."""
        credentials = self.make_credentials()

        non_default = credentials.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
        assert non_default.universe_domain == FAKE_UNIVERSE_DOMAIN
        assert non_default._use_iam_endpoint is True
        expected_endpoint = f"https://iamcredentials.{FAKE_UNIVERSE_DOMAIN}/v1/projects/-/serviceAccounts/{{}}:generateIdToken"
        assert non_default._iam_id_token_endpoint == expected_endpoint

        default = non_default.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert default.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert default._use_iam_endpoint is False
        assert default._iam_id_token_endpoint == iam._IAM_IDTOKEN_ENDPOINT

    def test__make_authorization_grant_assertion(self):
        credentials = self.make_credentials()
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, PUBLIC_CERT_BYTES)
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        assert payload["aud"] == service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT
        assert payload["target_audience"] == self.TARGET_AUDIENCE

    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_refresh_success(self, id_token_jwt_grant):
        credentials = self.make_credentials()
        token = "token"
        id_token_jwt_grant.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        request = mock.create_autospec(transport.Request, instance=True)

        # Refresh credentials
        credentials.refresh(request)

        # Check jwt grant call.
        assert id_token_jwt_grant.called

        called_request, token_uri, assertion = id_token_jwt_grant.call_args[0]
        assert called_request == request
        assert token_uri == credentials._token_uri
        assert jwt.decode(assertion, PUBLIC_CERT_BYTES)
        # No further assertion done on the token, as there are separate tests
        # for checking the authorization grant assertion.

        # Check that the credentials have the token.
        assert credentials.token == token

        # Check that the credentials are valid (have a token and are not
        # expired)
        assert credentials.valid

    @mock.patch(
        "google.oauth2._client.call_iam_generate_id_token_endpoint", autospec=True
    )
    def test_refresh_iam_flow(self, call_iam_generate_id_token_endpoint):
        credentials = self.make_credentials()
        credentials._use_iam_endpoint = True
        token = "id_token"
        call_iam_generate_id_token_endpoint.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
        )
        request = mock.Mock()
        credentials.refresh(request)
        (
            req,
            iam_endpoint,
            signer_email,
            target_audience,
            access_token,
            universe_domain,
        ) = call_iam_generate_id_token_endpoint.call_args[0]
        assert req == request
        assert iam_endpoint == iam._IAM_IDTOKEN_ENDPOINT
        assert signer_email == "service-account@example.com"
        assert target_audience == "https://example.com"
        decoded_access_token = jwt.decode(access_token, verify=False)
        assert decoded_access_token["scope"] == "https://www.googleapis.com/auth/iam"

    @mock.patch(
        "google.oauth2._client.call_iam_generate_id_token_endpoint", autospec=True
    )
    def test_refresh_iam_flow_non_gdu(self, call_iam_generate_id_token_endpoint):
        credentials = self.make_credentials(universe_domain="fake-universe")
        token = "id_token"
        call_iam_generate_id_token_endpoint.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
        )
        request = mock.Mock()
        credentials.refresh(request)
        (
            req,
            iam_endpoint,
            signer_email,
            target_audience,
            access_token,
            universe_domain,
        ) = call_iam_generate_id_token_endpoint.call_args[0]
        assert req == request
        assert (
            iam_endpoint
            == "https://iamcredentials.fake-universe/v1/projects/-/serviceAccounts/{}:generateIdToken"
        )
        assert signer_email == "service-account@example.com"
        assert target_audience == "https://example.com"
        decoded_access_token = jwt.decode(access_token, verify=False)
        assert decoded_access_token["scope"] == "https://www.googleapis.com/auth/iam"

    @mock.patch("google.oauth2._client.id_token_jwt_grant", autospec=True)
    def test_before_request_refreshes(self, id_token_jwt_grant):
        credentials = self.make_credentials()
        token = "token"
        id_token_jwt_grant.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            None,
        )
        request = mock.create_autospec(transport.Request, instance=True)

        # Credentials should start as invalid
        assert not credentials.valid

        # before_request should cause a refresh
        credentials.before_request(request, "GET", "http://example.com?a=1#3", {})

        # The refresh endpoint should've been called.
        assert id_token_jwt_grant.called

        # Credentials should now be valid.
        assert credentials.valid

    @pytest.mark.parametrize("invalid_ud", [None, "", "   ", 123])
    def test_id_token_with_universe_domain_invalid_raises(self, invalid_ud):
        """Explicitly passing None, empty, whitespace, or non-str raises InvalidValue."""
        credentials = self.make_credentials()
        with pytest.raises(
            exceptions.InvalidValue,
            match="Universe domain must be a valid non-empty domain string.",
        ):
            credentials.with_universe_domain(invalid_ud)

    def test_id_token_credentials_universe_domain_substring_safety(self):
        """Universe domains containing 'googleapis.com' as a substring do not corrupt endpoint."""
        tricky_ud = "googleapis.com.custom.internal"
        creds = self.make_credentials()
        updated = creds.with_universe_domain(tricky_ud)

        expected = f"https://iamcredentials.{tricky_ud}/v1/projects/-/serviceAccounts/{{}}:generateIdToken"
        assert updated._iam_id_token_endpoint == expected
        assert updated._use_iam_endpoint is True

    def test_from_service_account_info_does_not_inject_default_into_kwargs(self):
        """Factory does not inject DEFAULT_UNIVERSE_DOMAIN when key is absent from info."""
        info = SERVICE_ACCOUNT_INFO.copy()
        info.pop("universe_domain", None)

        with mock.patch.object(
            service_account.IDTokenCredentials, "__init__", return_value=None
        ) as mock_init:
            service_account.IDTokenCredentials.from_service_account_info(
                info, target_audience=self.TARGET_AUDIENCE
            )
            _, kwargs = mock_init.call_args
            assert "universe_domain" not in kwargs
