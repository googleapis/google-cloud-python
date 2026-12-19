# Copyright 2020 Google LLC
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

import datetime
import http.client as http_client
import json
from unittest import mock

import pytest  # type: ignore

from google.auth import _credentials_async as credentials_async
from google.auth import (
    _helpers,
    _regional_access_boundary_utils,
    crypt,
    environment_vars,
    exceptions,
    iam,
    jwt,
    transport,
)
from google.auth.credentials import (
    DEFAULT_UNIVERSE_DOMAIN,
    CredentialsWithUniverseDomain,
)
from google.oauth2 import _service_account_async as service_account
from tests.oauth2 import test_service_account


class TestCredentials(object):
    SERVICE_ACCOUNT_EMAIL = "service-account@example.com"
    TOKEN_URI = "https://example.com/oauth2/token"

    @classmethod
    def make_credentials(cls):
        return service_account.Credentials(
            test_service_account.SIGNER, cls.SERVICE_ACCOUNT_EMAIL, cls.TOKEN_URI
        )

    def test_from_service_account_info(self):
        credentials = service_account.Credentials.from_service_account_info(
            test_service_account.SERVICE_ACCOUNT_INFO
        )

        assert (
            credentials._signer.key_id
            == test_service_account.SERVICE_ACCOUNT_INFO["private_key_id"]
        )
        assert (
            credentials.service_account_email
            == test_service_account.SERVICE_ACCOUNT_INFO["client_email"]
        )
        assert (
            credentials._token_uri
            == test_service_account.SERVICE_ACCOUNT_INFO["token_uri"]
        )

    def test_from_service_account_info_args(self):
        info = test_service_account.SERVICE_ACCOUNT_INFO.copy()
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

    def test_from_service_account_file(self):
        info = test_service_account.SERVICE_ACCOUNT_INFO.copy()

        credentials = service_account.Credentials.from_service_account_file(
            test_service_account.SERVICE_ACCOUNT_JSON_FILE
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials.project_id == info["project_id"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]

    def test_from_service_account_file_args(self):
        info = test_service_account.SERVICE_ACCOUNT_INFO.copy()
        scopes = ["email", "profile"]
        subject = "subject"
        additional_claims = {"meta": "data"}

        credentials = service_account.Credentials.from_service_account_file(
            test_service_account.SERVICE_ACCOUNT_JSON_FILE,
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
        assert crypt.verify_signature(
            to_sign, signature, test_service_account.PUBLIC_CERT_BYTES
        )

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

    @pytest.mark.asyncio
    async def test_with_quota_project(self):
        credentials = self.make_credentials()
        new_credentials = credentials.with_quota_project("new-project-456")
        assert new_credentials.quota_project_id == "new-project-456"
        request = mock.create_autospec(transport.Request, instance=True)
        hdrs = {}
        new_credentials.token = "tok"
        await new_credentials.before_request(
            request, "GET", "https://example.com", hdrs
        )
        assert hdrs.get("x-goog-user-project") == "new-project-456"

    def test__make_authorization_grant_assertion(self):
        credentials = self.make_credentials()
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, test_service_account.PUBLIC_CERT_BYTES)
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        assert (
            payload["aud"]
            == service_account.service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT
        )

    def test__make_authorization_grant_assertion_scoped(self):
        credentials = self.make_credentials()
        scopes = ["email", "profile"]
        credentials = credentials.with_scopes(scopes)
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, test_service_account.PUBLIC_CERT_BYTES)
        assert payload["scope"] == "email profile"

    def test__make_authorization_grant_assertion_subject(self):
        credentials = self.make_credentials()
        subject = "user@example.com"
        credentials = credentials.with_subject(subject)
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, test_service_account.PUBLIC_CERT_BYTES)
        assert payload["sub"] == subject

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_refresh_success(self, jwt_grant):
        credentials = self.make_credentials()
        token = "token"
        jwt_grant.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        request = mock.create_autospec(transport.Request, instance=True)

        # Refresh credentials
        await credentials.refresh(request)

        # Check jwt grant call.
        assert jwt_grant.called

        called_request, token_uri, assertion = jwt_grant.call_args[0]
        assert called_request == request
        assert token_uri == credentials._token_uri
        assert jwt.decode(assertion, test_service_account.PUBLIC_CERT_BYTES)
        # No further assertion done on the token, as there are separate tests
        # for checking the authorization grant assertion.

        # Check that the credentials have the token.
        assert credentials.token == token

        # Check that the credentials are valid (have a token and are not
        # expired)
        assert credentials.valid

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_before_request_refreshes(self, jwt_grant):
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
        await credentials.before_request(request, "GET", "http://example.com?a=1#3", {})

        # The refresh endpoint should've been called.
        assert jwt_grant.called

        # Credentials should now be valid.
        assert credentials.valid

    @pytest.mark.asyncio
    async def test_token_usage_metrics(self):
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            always_use_jwt_access=False,
        )
        credentials.token = "token"
        credentials.expiry = None

        headers = {}
        await credentials.before_request(mock.Mock(), None, None, headers)
        assert headers["authorization"] == "Bearer token"
        assert headers["x-goog-api-client"] == "cred-type/sa"

    @pytest.mark.asyncio
    async def test_token_usage_metrics_self_signed_jwt(self):
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            always_use_jwt_access=True,
        )
        credentials._create_self_signed_jwt("foo.googleapis.com")
        credentials.token = "token"
        credentials.expiry = None

        headers = {}
        await credentials.before_request(mock.Mock(), None, None, headers)
        assert headers["authorization"] == "Bearer token"
        assert headers["x-goog-api-client"] == "cred-type/jwt"

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_before_request_unscoped_non_default_universe_domain_derives_audience(
        self, jwt_grant
    ):
        """Async unscoped non-default universe before_request derives URL audience."""
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            universe_domain="universe.foo",
        )
        request = mock.create_autospec(transport.Request, instance=True)
        headers = {}

        await credentials.before_request(
            request, "GET", "https://storage.universe.foo/storage/v1/b", headers
        )

        jwt_grant.assert_not_called()
        assert headers["authorization"].startswith("Bearer ")
        payload = jwt.decode(
            headers["authorization"].split(" ", 1)[1],
            test_service_account.PUBLIC_CERT_BYTES,
        )
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        assert payload["aud"] == "https://storage.universe.foo/"

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_refresh_unscoped_non_default_universe_domain_requires_self_signed_jwt(
        self, jwt_grant
    ):
        """Async unscoped non-default universe refresh raises RefreshError."""
        jwt_grant.return_value = (
            "token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            universe_domain="universe.foo",
        )
        request = mock.create_autospec(transport.Request, instance=True)

        with pytest.raises(
            exceptions.RefreshError,
            match="self-signed JWT credentials could not be created",
        ):
            await credentials.refresh(request)

        jwt_grant.assert_not_called()

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_before_request_unscoped_non_default_universe_domain_without_hostname(
        self, jwt_grant
    ):
        """Async unscoped non-default universe fails if URL has no hostname."""
        jwt_grant.return_value = (
            "token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            universe_domain="universe.foo",
        )
        request = mock.create_autospec(transport.Request, instance=True)

        with pytest.raises(
            exceptions.RefreshError,
            match="self-signed JWT credentials could not be created",
        ):
            await credentials.before_request(request, "GET", "/storage/v1/b", {})

        jwt_grant.assert_not_called()

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_refresh_non_gdu_domain_wide_delegation_not_supported(
        self, jwt_grant
    ):
        """Async non-default universe rejects domain-wide delegation."""
        jwt_grant.return_value = (
            "token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            subject="user@example.com",
            universe_domain="universe.foo",
        )
        request = mock.create_autospec(transport.Request, instance=True)

        with pytest.raises(
            exceptions.RefreshError,
            match="domain wide delegation is not supported",
        ):
            await credentials.refresh(request)

        jwt_grant.assert_not_called()

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_before_request_scoped_non_default_universe_domain_uses_scopes(
        self, jwt_grant
    ):
        """Async scoped non-default universe before_request uses scope-based JWT."""
        jwt_grant.return_value = (
            "token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            scopes=["https://www.googleapis.com/auth/cloud-platform"],
            universe_domain="universe.foo",
        )
        request = mock.create_autospec(transport.Request, instance=True)
        headers = {}

        await credentials.before_request(
            request, "GET", "https://storage.universe.foo/storage/v1/b", headers
        )

        jwt_grant.assert_not_called()
        assert headers["authorization"].startswith("Bearer ")
        payload = jwt.decode(
            headers["authorization"].split(" ", 1)[1],
            test_service_account.PUBLIC_CERT_BYTES,
        )
        assert payload["scope"] == "https://www.googleapis.com/auth/cloud-platform"
        assert "aud" not in payload
        assert not credentials._url_jwt_credentials_cache

    @mock.patch("google.oauth2._client_async.jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_before_request_preserves_explicit_jwt_audience(self, jwt_grant):
        """Async before_request uses explicit self-signed JWT audience without jwt_grant."""
        jwt_grant.return_value = (
            "token",
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )
        credentials = service_account.Credentials(
            test_service_account.SIGNER,
            self.SERVICE_ACCOUNT_EMAIL,
            self.TOKEN_URI,
            universe_domain="universe.foo",
        )
        explicit_audience = "https://compute.universe.foo/"
        credentials._create_self_signed_jwt(explicit_audience)
        request = mock.create_autospec(transport.Request, instance=True)
        headers = {}

        await credentials.before_request(
            request,
            "GET",
            "https://us-central1-compute.universe.foo/v1/projects",
            headers,
        )

        jwt_grant.assert_not_called()
        assert headers["authorization"].startswith("Bearer ")
        payload = jwt.decode(
            headers["authorization"].split(" ", 1)[1],
            test_service_account.PUBLIC_CERT_BYTES,
        )
        assert payload["aud"] == explicit_audience
        assert not credentials._url_jwt_credentials_cache

    @pytest.mark.asyncio
    async def test_before_request_triggers_rab_refresh(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        credentials = self.make_credentials()
        credentials.token = "tok"

        request = mock.AsyncMock(spec=["transport.Request"])
        headers1 = {}

        with (
            mock.patch.object(
                credentials,
                "_lookup_regional_access_boundary",
                new_callable=mock.AsyncMock,
            ) as mock_lookup,
            mock.patch.object(
                credentials,
                "_is_regional_access_boundary_lookup_required",
                return_value=True,
            ),
        ):
            mock_lookup.return_value = {
                "locations": ["us-central1", "europe-west1"],
                "encodedLocations": "0xA30",
            }

            # The first request triggers a background refresh and returns immediately.
            await credentials.before_request(
                request, "GET", "https://storage.googleapis.com/bucket", headers1
            )
            assert "x-allowed-locations" not in headers1

            # Wait for the background task to finish and update the cache.
            await credentials._rab_manager.refresh_manager._worker_task
            mock_lookup.assert_called_once_with(request)

            # The second request retrieves the locations from the cache.
            headers2 = {}
            await credentials.before_request(
                request, "GET", "https://storage.googleapis.com/bucket", headers2
            )
            assert headers2["x-allowed-locations"] == "0xA30"

    @pytest.mark.asyncio
    async def test_before_request_rab_refresh_failure_ignored(self):
        credentials = self.make_credentials()
        credentials.token = "tok"

        request = mock.AsyncMock(spec=["transport.Request"])
        headers = {}

        with (
            mock.patch.object(
                credentials,
                "_lookup_regional_access_boundary",
                new_callable=mock.AsyncMock,
                side_effect=Exception("Transport failed"),
            ) as mock_lookup,
            mock.patch.object(
                credentials,
                "_is_regional_access_boundary_lookup_required",
                return_value=True,
            ),
        ):
            # Any transport/lookup failure must be caught gracefully during refresh.
            await credentials.before_request(
                request, "GET", "https://storage.googleapis.com/bucket", headers
            )

            # Wait for the background task to finish.
            await credentials._rab_manager.refresh_manager._worker_task

            mock_lookup.assert_called_once_with(request)
            assert "x-allowed-locations" not in headers

    @pytest.mark.asyncio
    async def test_before_request_triggers_blocking_rab_refresh(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        credentials = self.make_credentials()
        credentials.token = "tok"
        credentials._set_blocking_regional_access_boundary_lookup()

        request = mock.AsyncMock(spec=["transport.Request"])
        headers = {}

        with (
            mock.patch.object(
                credentials,
                "_lookup_regional_access_boundary",
                new_callable=mock.AsyncMock,
            ) as mock_lookup,
            mock.patch.object(
                credentials,
                "_is_regional_access_boundary_lookup_required",
                return_value=True,
            ),
        ):
            mock_lookup.return_value = {
                "locations": ["us-central1", "europe-west1"],
                "encodedLocations": "0xA30",
            }

            # When blocking lookup is enabled, the first request awaits the lookup sequentially.
            await credentials.before_request(
                request, "GET", "https://storage.googleapis.com/bucket", headers
            )

            mock_lookup.assert_called_once_with(request, fail_fast=True)
            assert headers["x-allowed-locations"] == "0xA30"

    @pytest.mark.asyncio
    async def test_rab_lookup_requires_explicit_default_universe_domain(
        self, monkeypatch
    ):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        info_without_universe = test_service_account.SERVICE_ACCOUNT_INFO.copy()
        info_without_universe.pop("universe_domain", None)
        omitted_creds = service_account.Credentials.from_service_account_info(
            info_without_universe
        )

        assert omitted_creds.universe_domain == _helpers.DEFAULT_UNIVERSE_DOMAIN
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

        omitted_creds.token = "tok"
        request = mock.AsyncMock(spec=["transport.Request"])
        with mock.patch.object(
            omitted_creds,
            "_lookup_regional_access_boundary",
            new_callable=mock.AsyncMock,
        ) as mock_omitted_lookup:
            await omitted_creds.before_request(
                request, "GET", "https://storage.googleapis.com/bucket", {}
            )
            mock_omitted_lookup.assert_not_called()

        info_with_universe = info_without_universe.copy()
        info_with_universe["universe_domain"] = _helpers.DEFAULT_UNIVERSE_DOMAIN
        explicit_creds = service_account.Credentials.from_service_account_info(
            info_with_universe
        )
        assert explicit_creds._is_regional_access_boundary_lookup_required() is True

        explicit_creds.token = "tok"
        explicit_creds._set_blocking_regional_access_boundary_lookup()
        headers = {}
        with mock.patch.object(
            explicit_creds,
            "_lookup_regional_access_boundary",
            new_callable=mock.AsyncMock,
            return_value={
                "locations": ["us-central1"],
                "encodedLocations": "0xA30",
            },
        ) as mock_explicit_lookup:
            await explicit_creds.before_request(
                request, "GET", "https://storage.googleapis.com/bucket", headers
            )
            mock_explicit_lookup.assert_called_once_with(request, fail_fast=True)
            assert headers["x-allowed-locations"] == "0xA30"

    @pytest.mark.asyncio
    async def test_maybe_start_regional_access_boundary_refresh_async_invalid_url(self):
        credentials = self.make_credentials()
        request = mock.create_autospec(transport.Request)

        # Verifies that passing invalid/non-string URLs asynchronously fails safe without crashing.
        await credentials._maybe_start_regional_access_boundary_refresh_async(
            request, url=None
        )
        await credentials._maybe_start_regional_access_boundary_refresh_async(
            request, url=123
        )
        await credentials._maybe_start_regional_access_boundary_refresh_async(
            request, url=object()
        )

    def test_unpickle_old_credentials_without_rab(self):
        from google.auth import _regional_access_boundary_utils

        credentials = self.make_credentials()
        old_state = credentials.__dict__.copy()
        if "_rab_manager" in old_state:
            del old_state["_rab_manager"]
        if "_use_non_blocking_refresh" in old_state:
            del old_state["_use_non_blocking_refresh"]
        if "_refresh_worker" in old_state:
            del old_state["_refresh_worker"]

        new_instance = type(credentials).__new__(type(credentials))
        new_instance.__setstate__(old_state)

        # Verify the manager was correctly restored with the async refresh manager!
        assert hasattr(new_instance, "_rab_manager")
        assert isinstance(
            new_instance._rab_manager.refresh_manager,
            _regional_access_boundary_utils._AsyncRegionalAccessBoundaryRefreshManager,
        )

    def test_with_universe_domain(self):
        """Async credentials cleanly inherit and process with_universe_domain copying."""
        fake_rab_encoded_locations = "0xA30"
        credentials = self.make_credentials()

        credentials._rab_manager._data = _regional_access_boundary_utils._RegionalAccessBoundaryData(
            encoded_locations=fake_rab_encoded_locations,
            expiry=_helpers.utcnow() + datetime.timedelta(hours=1),
            cooldown_expiry=None,
            cooldown_duration=_regional_access_boundary_utils.DEFAULT_REGIONAL_ACCESS_BOUNDARY_COOLDOWN,
        )

        # 1. Assert that the original instance is an async credential object
        assert isinstance(credentials, credentials_async.Credentials)
        assert isinstance(credentials, CredentialsWithUniverseDomain)
        assert credentials.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert not credentials._always_use_jwt_access
        assert (
            credentials._rab_manager._data.encoded_locations
            == fake_rab_encoded_locations
        )

        # 2. Staying within the default universe preserves RAB state and async refresh manager
        same_default = credentials.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert isinstance(same_default, service_account.Credentials)
        assert isinstance(same_default, credentials_async.Credentials)
        assert (
            same_default._rab_manager._data.encoded_locations
            == fake_rab_encoded_locations
        )
        assert isinstance(
            same_default._rab_manager.refresh_manager,
            _regional_access_boundary_utils._AsyncRegionalAccessBoundaryRefreshManager,
        )

        # 3. Transitioning to a custom universe clears RAB data while retaining async refresh manager
        custom_creds = credentials.with_universe_domain("custom.universe.domain")
        assert isinstance(custom_creds, service_account.Credentials)
        assert isinstance(custom_creds, credentials_async.Credentials)
        assert custom_creds.universe_domain == "custom.universe.domain"
        assert custom_creds._always_use_jwt_access is True
        assert isinstance(
            custom_creds._rab_manager.refresh_manager,
            _regional_access_boundary_utils._AsyncRegionalAccessBoundaryRefreshManager,
        )
        assert custom_creds._rab_manager._data.encoded_locations is None
        assert custom_creds._rab_manager._data.expiry is None

        # 4. Transitioning back to the default universe resets _always_use_jwt_access
        # and keeps cleared RAB state (requiring a fresh lookup).
        back_to_default = custom_creds.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert isinstance(back_to_default, service_account.Credentials)
        assert isinstance(back_to_default, credentials_async.Credentials)
        assert back_to_default.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert back_to_default._always_use_jwt_access is False
        assert back_to_default._rab_manager._data.encoded_locations is None

        # 5. Reject None or empty universe domain
        for invalid_ud in (None, "", "   "):
            with pytest.raises(
                exceptions.InvalidValue,
                match="Universe domain must be a valid non-empty domain string.",
            ):
                credentials.with_universe_domain(invalid_ud)


class TestIDTokenCredentials(object):
    SERVICE_ACCOUNT_EMAIL = "service-account@example.com"
    TOKEN_URI = "https://example.com/oauth2/token"
    TARGET_AUDIENCE = "https://example.com"

    @classmethod
    def make_credentials(cls, **kwargs):
        return service_account.IDTokenCredentials(
            test_service_account.SIGNER,
            cls.SERVICE_ACCOUNT_EMAIL,
            cls.TOKEN_URI,
            cls.TARGET_AUDIENCE,
            **kwargs,
        )

    def test_from_service_account_info(self):
        credentials = service_account.IDTokenCredentials.from_service_account_info(
            test_service_account.SERVICE_ACCOUNT_INFO,
            target_audience=self.TARGET_AUDIENCE,
        )

        assert (
            credentials._signer.key_id
            == test_service_account.SERVICE_ACCOUNT_INFO["private_key_id"]
        )
        assert (
            credentials.service_account_email
            == test_service_account.SERVICE_ACCOUNT_INFO["client_email"]
        )
        assert (
            credentials._token_uri
            == test_service_account.SERVICE_ACCOUNT_INFO["token_uri"]
        )
        assert credentials._target_audience == self.TARGET_AUDIENCE

    def test_from_service_account_file(self):
        info = test_service_account.SERVICE_ACCOUNT_INFO.copy()

        credentials = service_account.IDTokenCredentials.from_service_account_file(
            test_service_account.SERVICE_ACCOUNT_JSON_FILE,
            target_audience=self.TARGET_AUDIENCE,
        )

        assert credentials.service_account_email == info["client_email"]
        assert credentials._signer.key_id == info["private_key_id"]
        assert credentials._token_uri == info["token_uri"]
        assert credentials._target_audience == self.TARGET_AUDIENCE

    def test_default_state(self):
        credentials = self.make_credentials()
        assert not credentials.valid
        # Expiration hasn't been set yet
        assert not credentials.expired

    def test_sign_bytes(self):
        credentials = self.make_credentials()
        to_sign = b"123"
        signature = credentials.sign_bytes(to_sign)
        assert crypt.verify_signature(
            to_sign, signature, test_service_account.PUBLIC_CERT_BYTES
        )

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

    def test_with_quota_project(self):
        credentials = self.make_credentials()
        new_credentials = credentials.with_quota_project("project-foo")
        assert new_credentials._quota_project_id == "project-foo"

    def test_with_universe_domain(self):
        """Async IDTokenCredentials inherits CredentialsWithUniverseDomain."""
        credentials = self.make_credentials()
        assert isinstance(credentials, CredentialsWithUniverseDomain)
        assert isinstance(credentials, credentials_async.Credentials)

        custom = credentials.with_universe_domain("custom.universe.domain")
        assert isinstance(custom, service_account.IDTokenCredentials)
        assert isinstance(custom, credentials_async.Credentials)
        assert custom.universe_domain == "custom.universe.domain"
        assert custom._use_iam_endpoint is True
        assert (
            custom._iam_id_token_endpoint
            == "https://iamcredentials.custom.universe.domain/v1/projects/-/serviceAccounts/{}:generateIdToken"
        )

        default = custom.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert isinstance(default, service_account.IDTokenCredentials)
        assert default.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert default._use_iam_endpoint is False
        assert default._iam_id_token_endpoint == iam._IAM_IDTOKEN_ENDPOINT

        for invalid_ud in (None, "", "   "):
            with pytest.raises(
                exceptions.InvalidValue,
                match="Universe domain must be a valid non-empty domain string.",
            ):
                credentials.with_universe_domain(invalid_ud)

    def test__make_authorization_grant_assertion(self):
        credentials = self.make_credentials()
        token = credentials._make_authorization_grant_assertion()
        payload = jwt.decode(token, test_service_account.PUBLIC_CERT_BYTES)
        assert payload["iss"] == self.SERVICE_ACCOUNT_EMAIL
        assert (
            payload["aud"]
            == service_account.service_account._GOOGLE_OAUTH2_TOKEN_ENDPOINT
        )
        assert payload["target_audience"] == self.TARGET_AUDIENCE

    @mock.patch("google.oauth2._client_async.id_token_jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_refresh_success(self, id_token_jwt_grant):
        credentials = self.make_credentials()
        token = "token"
        id_token_jwt_grant.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            {},
        )

        request = mock.AsyncMock(spec=["transport.Request"])

        # Refresh credentials
        await credentials.refresh(request)

        # Check jwt grant call.
        assert id_token_jwt_grant.called

        called_request, token_uri, assertion = id_token_jwt_grant.call_args[0]
        assert called_request == request
        assert token_uri == credentials._token_uri
        assert jwt.decode(assertion, test_service_account.PUBLIC_CERT_BYTES)
        # No further assertion done on the token, as there are separate tests
        # for checking the authorization grant assertion.

        # Check that the credentials have the token.
        assert credentials.token == token

        # Check that the credentials are valid (have a token and are not
        # expired)
        assert credentials.valid

    @mock.patch("google.oauth2._client_async.id_token_jwt_grant", autospec=True)
    @pytest.mark.asyncio
    async def test_before_request_refreshes(self, id_token_jwt_grant):
        credentials = self.make_credentials()
        token = "token"
        id_token_jwt_grant.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
            None,
        )
        request = mock.AsyncMock(spec=["transport.Request"])

        # Credentials should start as invalid
        assert not credentials.valid

        # before_request should cause a refresh
        await credentials.before_request(request, "GET", "http://example.com?a=1#3", {})

        # The refresh endpoint should've been called.
        assert id_token_jwt_grant.called

        # Credentials should now be valid.
        assert credentials.valid

    @mock.patch("google.oauth2._client_async.id_token_jwt_grant", autospec=True)
    @mock.patch(
        "google.oauth2._client_async.call_iam_generate_id_token_endpoint",
        autospec=True,
    )
    @pytest.mark.asyncio
    async def test_refresh_iam_flow(
        self, call_iam_generate_id_token_endpoint, id_token_jwt_grant
    ):
        credentials = self.make_credentials()
        credentials._use_iam_endpoint = True
        token = "id_token"
        call_iam_generate_id_token_endpoint.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
        )
        request = mock.AsyncMock(spec=["transport.Request"])

        await credentials.refresh(request)

        id_token_jwt_grant.assert_not_called()
        call_iam_generate_id_token_endpoint.assert_awaited_once()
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
        assert signer_email == self.SERVICE_ACCOUNT_EMAIL
        assert target_audience == self.TARGET_AUDIENCE
        assert universe_domain == "googleapis.com"
        decoded_access_token = jwt.decode(
            access_token, test_service_account.PUBLIC_CERT_BYTES
        )
        assert decoded_access_token["scope"] == "https://www.googleapis.com/auth/iam"
        assert "aud" not in decoded_access_token
        assert credentials.token == token
        assert credentials.valid

    @pytest.mark.parametrize(
        "universe_domain",
        ["example.com", "my.googleapis.com.example.com"],
    )
    @mock.patch("google.oauth2._client_async.id_token_jwt_grant", autospec=True)
    @mock.patch(
        "google.oauth2._client_async.call_iam_generate_id_token_endpoint",
        autospec=True,
    )
    @pytest.mark.asyncio
    async def test_refresh_iam_flow_non_default_universe(
        self,
        call_iam_generate_id_token_endpoint,
        id_token_jwt_grant,
        universe_domain,
    ):
        credentials = self.make_credentials(universe_domain=universe_domain)
        token = "id_token"
        call_iam_generate_id_token_endpoint.return_value = (
            token,
            _helpers.utcnow() + datetime.timedelta(seconds=500),
        )
        request = mock.AsyncMock(spec=["transport.Request"])

        await credentials.refresh(request)

        id_token_jwt_grant.assert_not_called()
        call_iam_generate_id_token_endpoint.assert_awaited_once()
        (
            req,
            iam_endpoint,
            signer_email,
            target_audience,
            access_token,
            passed_universe,
        ) = call_iam_generate_id_token_endpoint.call_args[0]
        assert req == request
        assert (
            iam_endpoint == f"https://iamcredentials.{universe_domain}/v1/projects/-"
            "/serviceAccounts/{}:generateIdToken"
        )
        assert signer_email == self.SERVICE_ACCOUNT_EMAIL
        assert target_audience == self.TARGET_AUDIENCE
        assert passed_universe == universe_domain
        decoded_access_token = jwt.decode(
            access_token, test_service_account.PUBLIC_CERT_BYTES
        )
        assert decoded_access_token["scope"] == "https://www.googleapis.com/auth/iam"
        assert "aud" not in decoded_access_token
        assert credentials.token == token
        assert credentials.valid

    @pytest.mark.asyncio
    async def test_refresh_iam_flow_non_default_universe_end_to_end(self):
        now = _helpers.utcnow()
        id_token_exp = _helpers.datetime_to_secs(now + datetime.timedelta(seconds=500))
        expected_id_token = jwt.encode(
            test_service_account.SIGNER, {"exp": id_token_exp}
        ).decode("utf-8")

        response = mock.AsyncMock(spec=["transport.Response"])
        response.status = http_client.OK
        response.content = mock.AsyncMock(
            return_value=json.dumps({"token": expected_id_token}).encode("utf-8")
        )
        request = mock.AsyncMock(spec=["transport.Request"], return_value=response)

        credentials = self.make_credentials(universe_domain="example.com")
        await credentials.refresh(request)

        request.assert_awaited_once()
        call_kwargs = request.call_args[1]
        assert (
            call_kwargs["url"] == "https://iamcredentials.example.com/v1/projects/-"
            "/serviceAccounts/service-account@example.com:generateIdToken"
        )
        assert call_kwargs["method"] == "POST"
        assert call_kwargs["headers"]["Content-Type"] == "application/json"
        bearer_prefix = "Bearer "
        auth_header = call_kwargs["headers"]["Authorization"]
        assert auth_header.startswith(bearer_prefix)
        decoded_access_token = jwt.decode(
            auth_header[len(bearer_prefix) :], test_service_account.PUBLIC_CERT_BYTES
        )
        assert decoded_access_token["scope"] == "https://www.googleapis.com/auth/iam"
        assert "aud" not in decoded_access_token
        assert json.loads(call_kwargs["body"]) == {
            "audience": self.TARGET_AUDIENCE,
            "includeEmail": "true",
            "useEmailAzp": "true",
        }
        assert credentials.token == expected_id_token
        assert credentials.expiry == _helpers.utcfromtimestamp(id_token_exp)
        assert credentials.valid

    @pytest.mark.asyncio
    async def test_token_usage_metrics(self):
        credentials = self.make_credentials()
        credentials.token = "token"
        credentials.expiry = None

        headers = {}
        await credentials.before_request(mock.Mock(), None, None, headers)
        assert headers["authorization"] == "Bearer token"
        assert "x-goog-api-client" not in headers
