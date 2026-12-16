# Copyright 2022 Google LLC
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

from google.auth import (
    _helpers,
    environment_vars,
    exceptions,
    external_account_authorized_user,
    transport,
)
from google.auth.credentials import (
    DEFAULT_UNIVERSE_DOMAIN,
    CredentialsWithUniverseDomain,
)
from tests import conftest

TOKEN_URL = "https://sts.googleapis.com/v1/token"
TOKEN_INFO_URL = "https://sts.googleapis.com/v1/introspect"
REVOKE_URL = "https://sts.googleapis.com/v1/revoke"
QUOTA_PROJECT_ID = "654321"
POOL_ID = "POOL_ID"
PROVIDER_ID = "PROVIDER_ID"
AUDIENCE = (
    "//iam.googleapis.com/locations/global/workforcePools/{}/providers/{}".format(
        POOL_ID, PROVIDER_ID
    )
)
REFRESH_TOKEN = "REFRESH_TOKEN"
NEW_REFRESH_TOKEN = "NEW_REFRESH_TOKEN"
ACCESS_TOKEN = "ACCESS_TOKEN"
CLIENT_ID = "username"
CLIENT_SECRET = "password"
# Base64 encoding of "username:password".
BASIC_AUTH_ENCODING = "dXNlcm5hbWU6cGFzc3dvcmQ="
SCOPES = ["email", "profile"]
NOW = datetime.datetime(1990, 8, 27, 6, 54, 30)
FAKE_UNIVERSE_DOMAIN = "fake-universe-domain"


class TestCredentials(object):
    @classmethod
    def make_credentials(
        cls,
        audience=AUDIENCE,
        refresh_token=REFRESH_TOKEN,
        token_url=TOKEN_URL,
        token_info_url=TOKEN_INFO_URL,
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        **kwargs,
    ):
        return external_account_authorized_user.Credentials(
            audience=audience,
            refresh_token=refresh_token,
            token_url=token_url,
            token_info_url=token_info_url,
            client_id=client_id,
            client_secret=client_secret,
            **kwargs,
        )

    @classmethod
    def make_mock_request(cls, status=http_client.OK, data=None):
        # STS token exchange request.
        token_response = mock.create_autospec(transport.Response, instance=True)
        token_response.status = status
        token_response.data = json.dumps(data).encode("utf-8")
        responses = [token_response]

        request = mock.create_autospec(transport.Request)
        request.side_effect = responses

        return request

    def test_get_cred_info(self):
        credentials = self.make_credentials()
        assert not credentials.get_cred_info()

        credentials._cred_file_path = "/path/to/file"
        assert credentials.get_cred_info() == {
            "credential_source": "/path/to/file",
            "credential_type": "external account authorized user credentials",
        }

    def test__make_copy_get_cred_info(self):
        credentials = self.make_credentials()
        credentials._cred_file_path = "/path/to/file"
        cred_copy = credentials._make_copy()
        assert cred_copy._cred_file_path == "/path/to/file"

    def test_default_state(self):
        creds = self.make_credentials()

        assert not creds.expiry
        assert not creds.expired
        assert not creds.token
        assert not creds.valid
        assert not creds.requires_scopes
        assert not creds.scopes
        assert not creds.revoke_url
        assert creds.token_info_url
        assert creds.client_id
        assert creds.client_secret
        assert creds.is_user
        assert creds.refresh_token == REFRESH_TOKEN
        assert creds.audience == AUDIENCE
        assert creds.token_url == TOKEN_URL
        assert creds.universe_domain == DEFAULT_UNIVERSE_DOMAIN

    def test_basic_create(self):
        creds = external_account_authorized_user.Credentials(
            token=ACCESS_TOKEN,
            expiry=datetime.datetime.max,
            scopes=SCOPES,
            revoke_url=REVOKE_URL,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )

        assert creds.expiry == datetime.datetime.max
        assert not creds.expired
        assert creds.token == ACCESS_TOKEN
        assert creds.valid
        assert not creds.requires_scopes
        assert creds.scopes == SCOPES
        assert creds.is_user
        assert creds.revoke_url == REVOKE_URL
        assert creds.universe_domain == FAKE_UNIVERSE_DOMAIN

    def test_stunted_create_no_refresh_token(self):
        with pytest.raises(ValueError) as excinfo:
            self.make_credentials(token=None, refresh_token=None)

        assert excinfo.match(
            r"Token should be created with fields to make it valid \(`token` and "
            r"`expiry`\), or fields to allow it to refresh \(`refresh_token`, "
            r"`token_url`, `client_id`, `client_secret`\)\."
        )

    def test_stunted_create_no_token_url(self):
        with pytest.raises(ValueError) as excinfo:
            self.make_credentials(token=None, token_url=None)

        assert excinfo.match(
            r"Token should be created with fields to make it valid \(`token` and "
            r"`expiry`\), or fields to allow it to refresh \(`refresh_token`, "
            r"`token_url`, `client_id`, `client_secret`\)\."
        )

    def test_stunted_create_no_client_id(self):
        with pytest.raises(ValueError) as excinfo:
            self.make_credentials(token=None, client_id=None)

        assert excinfo.match(
            r"Token should be created with fields to make it valid \(`token` and "
            r"`expiry`\), or fields to allow it to refresh \(`refresh_token`, "
            r"`token_url`, `client_id`, `client_secret`\)\."
        )

    def test_stunted_create_no_client_secret(self):
        with pytest.raises(ValueError) as excinfo:
            self.make_credentials(token=None, client_secret=None)

        assert excinfo.match(
            r"Token should be created with fields to make it valid \(`token` and "
            r"`expiry`\), or fields to allow it to refresh \(`refresh_token`, "
            r"`token_url`, `client_id`, `client_secret`\)\."
        )

    @mock.patch("google.auth._helpers.utcnow", return_value=NOW)
    def test_refresh_auth_success(self, utcnow):
        request = self.make_mock_request(
            status=http_client.OK,
            data={"access_token": ACCESS_TOKEN, "expires_in": 3600},
        )
        creds = self.make_credentials()

        creds.refresh(request)

        assert creds.expiry == utcnow() + datetime.timedelta(seconds=3600)
        assert not creds.expired
        assert creds.token == ACCESS_TOKEN
        assert creds.valid
        assert not creds.requires_scopes
        assert creds.is_user
        assert creds._refresh_token == REFRESH_TOKEN

        request.assert_called_once_with(
            url=TOKEN_URL,
            method="POST",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": "Basic " + BASIC_AUTH_ENCODING,
            },
            body=("grant_type=refresh_token&refresh_token=" + REFRESH_TOKEN).encode(
                "UTF-8"
            ),
        )

    @mock.patch("google.auth._helpers.utcnow", return_value=NOW)
    def test_refresh_auth_success_new_refresh_token(self, utcnow):
        request = self.make_mock_request(
            status=http_client.OK,
            data={
                "access_token": ACCESS_TOKEN,
                "expires_in": 3600,
                "refresh_token": NEW_REFRESH_TOKEN,
            },
        )
        creds = self.make_credentials()

        creds.refresh(request)

        assert creds.expiry == utcnow() + datetime.timedelta(seconds=3600)
        assert not creds.expired
        assert creds.token == ACCESS_TOKEN
        assert creds.valid
        assert not creds.requires_scopes
        assert creds.is_user
        assert creds._refresh_token == NEW_REFRESH_TOKEN

        request.assert_called_once_with(
            url=TOKEN_URL,
            method="POST",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": "Basic " + BASIC_AUTH_ENCODING,
            },
            body=("grant_type=refresh_token&refresh_token=" + REFRESH_TOKEN).encode(
                "UTF-8"
            ),
        )

    def test_refresh_auth_failure(self):
        request = self.make_mock_request(
            status=http_client.BAD_REQUEST,
            data={
                "error": "invalid_request",
                "error_description": "Invalid subject token",
                "error_uri": "https://tools.ietf.org/html/rfc6749",
            },
        )
        creds = self.make_credentials()

        with pytest.raises(exceptions.OAuthError) as excinfo:
            creds.refresh(request)

        assert excinfo.match(
            r"Error code invalid_request: Invalid subject token - https://tools.ietf.org/html/rfc6749"
        )

        assert not creds.expiry
        assert not creds.expired
        assert not creds.token
        assert not creds.valid
        assert not creds.requires_scopes
        assert creds.is_user

        request.assert_called_once_with(
            url=TOKEN_URL,
            method="POST",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": "Basic " + BASIC_AUTH_ENCODING,
            },
            body=("grant_type=refresh_token&refresh_token=" + REFRESH_TOKEN).encode(
                "UTF-8"
            ),
        )

    def test_refresh_without_refresh_token(self):
        request = self.make_mock_request()
        creds = self.make_credentials(refresh_token=None, token=ACCESS_TOKEN)

        with pytest.raises(exceptions.RefreshError) as excinfo:
            creds.refresh(request)

        assert excinfo.match(
            r"The credentials do not contain the necessary fields need to refresh the access token. You must specify refresh_token, token_url, client_id, and client_secret."
        )

        assert not creds.expiry
        assert not creds.expired
        assert not creds.requires_scopes
        assert creds.is_user

        request.assert_not_called()

    def test_refresh_without_token_url(self):
        request = self.make_mock_request()
        creds = self.make_credentials(token_url=None, token=ACCESS_TOKEN)

        with pytest.raises(exceptions.RefreshError) as excinfo:
            creds.refresh(request)

        assert excinfo.match(
            r"The credentials do not contain the necessary fields need to refresh the access token. You must specify refresh_token, token_url, client_id, and client_secret."
        )

        assert not creds.expiry
        assert not creds.expired
        assert not creds.requires_scopes
        assert creds.is_user

        request.assert_not_called()

    def test_refresh_without_client_id(self):
        request = self.make_mock_request()
        creds = self.make_credentials(client_id=None, token=ACCESS_TOKEN)

        with pytest.raises(exceptions.RefreshError) as excinfo:
            creds.refresh(request)

        assert excinfo.match(
            r"The credentials do not contain the necessary fields need to refresh the access token. You must specify refresh_token, token_url, client_id, and client_secret."
        )

        assert not creds.expiry
        assert not creds.expired
        assert not creds.requires_scopes
        assert creds.is_user

        request.assert_not_called()

    def test_refresh_without_client_secret(self):
        request = self.make_mock_request()
        creds = self.make_credentials(client_secret=None, token=ACCESS_TOKEN)

        with pytest.raises(exceptions.RefreshError) as excinfo:
            creds.refresh(request)

        assert excinfo.match(
            r"The credentials do not contain the necessary fields need to refresh the access token. You must specify refresh_token, token_url, client_id, and client_secret."
        )

        assert not creds.expiry
        assert not creds.expired
        assert not creds.requires_scopes
        assert creds.is_user

        request.assert_not_called()

    def test_revoke_auth_success(self):
        request = self.make_mock_request(status=http_client.OK, data={})
        creds = self.make_credentials(revoke_url=REVOKE_URL)

        creds.revoke(request)

        request.assert_called_once_with(
            url=REVOKE_URL,
            method="POST",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": "Basic " + BASIC_AUTH_ENCODING,
            },
            body=("token=" + REFRESH_TOKEN + "&token_type_hint=refresh_token").encode(
                "utf-8"
            ),
        )
        assert creds.token is None
        assert creds._refresh_token is None

    def test_revoke_without_revoke_url(self):
        request = self.make_mock_request()
        creds = self.make_credentials(token=ACCESS_TOKEN)

        with pytest.raises(exceptions.OAuthError) as excinfo:
            creds.revoke(request)

        assert excinfo.match(
            r"The credentials do not contain the necessary fields to revoke the refresh token. You must specify revoke_url and refresh_token."
        )

    def test_revoke_without_refresh_token(self):
        request = self.make_mock_request()
        creds = self.make_credentials(
            refresh_token=None, token=ACCESS_TOKEN, revoke_url=REVOKE_URL
        )

        with pytest.raises(exceptions.OAuthError) as excinfo:
            creds.revoke(request)

        assert excinfo.match(
            r"The credentials do not contain the necessary fields to revoke the refresh token. You must specify revoke_url and refresh_token."
        )

    def test_info(self):
        creds = self.make_credentials()
        info = creds.info

        assert info["audience"] == AUDIENCE
        assert info["refresh_token"] == REFRESH_TOKEN
        assert info["token_url"] == TOKEN_URL
        assert info["token_info_url"] == TOKEN_INFO_URL
        assert info["client_id"] == CLIENT_ID
        assert info["client_secret"] == CLIENT_SECRET
        assert "universe_domain" not in info
        assert "token" not in info
        assert "expiry" not in info
        assert "revoke_url" not in info
        assert "quota_project_id" not in info

    def test_info_full(self):
        creds = self.make_credentials(
            token=ACCESS_TOKEN,
            expiry=NOW,
            revoke_url=REVOKE_URL,
            quota_project_id=QUOTA_PROJECT_ID,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        info = creds.info

        assert info["audience"] == AUDIENCE
        assert info["refresh_token"] == REFRESH_TOKEN
        assert info["token_url"] == TOKEN_URL
        assert info["token_info_url"] == TOKEN_INFO_URL
        assert info["client_id"] == CLIENT_ID
        assert info["client_secret"] == CLIENT_SECRET
        assert info["token"] == ACCESS_TOKEN
        assert info["expiry"] == NOW.isoformat() + "Z"
        assert info["revoke_url"] == REVOKE_URL
        assert info["quota_project_id"] == QUOTA_PROJECT_ID
        assert info["universe_domain"] == FAKE_UNIVERSE_DOMAIN

    def test_to_json(self):
        creds = self.make_credentials()
        json_info = creds.to_json()
        info = json.loads(json_info)

        assert info["audience"] == AUDIENCE
        assert info["refresh_token"] == REFRESH_TOKEN
        assert info["token_url"] == TOKEN_URL
        assert info["token_info_url"] == TOKEN_INFO_URL
        assert info["client_id"] == CLIENT_ID
        assert info["client_secret"] == CLIENT_SECRET
        assert "universe_domain" not in info
        assert "token" not in info
        assert "expiry" not in info
        assert "revoke_url" not in info
        assert "quota_project_id" not in info

    def test_to_json_full(self):
        creds = self.make_credentials(
            token=ACCESS_TOKEN,
            expiry=NOW,
            revoke_url=REVOKE_URL,
            quota_project_id=QUOTA_PROJECT_ID,
            universe_domain=FAKE_UNIVERSE_DOMAIN,
        )
        json_info = creds.to_json()
        info = json.loads(json_info)

        assert info["audience"] == AUDIENCE
        assert info["refresh_token"] == REFRESH_TOKEN
        assert info["token_url"] == TOKEN_URL
        assert info["token_info_url"] == TOKEN_INFO_URL
        assert info["client_id"] == CLIENT_ID
        assert info["client_secret"] == CLIENT_SECRET
        assert info["token"] == ACCESS_TOKEN
        assert info["expiry"] == NOW.isoformat() + "Z"
        assert info["revoke_url"] == REVOKE_URL
        assert info["quota_project_id"] == QUOTA_PROJECT_ID
        assert info["universe_domain"] == FAKE_UNIVERSE_DOMAIN

    def test_to_json_full_with_strip(self):
        creds = self.make_credentials(
            token=ACCESS_TOKEN,
            expiry=NOW,
            revoke_url=REVOKE_URL,
            quota_project_id=QUOTA_PROJECT_ID,
        )
        json_info = creds.to_json(strip=["token", "expiry"])
        info = json.loads(json_info)

        assert info["audience"] == AUDIENCE
        assert info["refresh_token"] == REFRESH_TOKEN
        assert info["token_url"] == TOKEN_URL
        assert info["token_info_url"] == TOKEN_INFO_URL
        assert info["client_id"] == CLIENT_ID
        assert info["client_secret"] == CLIENT_SECRET
        assert "token" not in info
        assert "expiry" not in info
        assert info["revoke_url"] == REVOKE_URL
        assert info["quota_project_id"] == QUOTA_PROJECT_ID

    def test_get_project_id(self):
        creds = self.make_credentials()
        request = mock.create_autospec(transport.Request)

        assert creds.get_project_id(request) is None
        request.assert_not_called()

    def test_with_quota_project(self):
        creds = self.make_credentials(
            token=ACCESS_TOKEN,
            expiry=NOW,
            revoke_url=REVOKE_URL,
            quota_project_id=QUOTA_PROJECT_ID,
        )
        new_creds = creds.with_quota_project(QUOTA_PROJECT_ID)
        assert new_creds._audience == creds._audience
        assert new_creds._refresh_token == creds.refresh_token
        assert new_creds._token_url == creds._token_url
        assert new_creds._token_info_url == creds._token_info_url
        assert new_creds._client_id == creds._client_id
        assert new_creds._client_secret == creds._client_secret
        assert new_creds.token == creds.token
        assert new_creds.expiry == creds.expiry
        assert new_creds._revoke_url == creds._revoke_url
        assert new_creds._quota_project_id == QUOTA_PROJECT_ID

    def test_with_token_uri(self):
        creds = self.make_credentials(
            token=ACCESS_TOKEN,
            expiry=NOW,
            revoke_url=REVOKE_URL,
            quota_project_id=QUOTA_PROJECT_ID,
        )
        new_creds = creds.with_token_uri("https://google.com")
        assert new_creds._audience == creds._audience
        assert new_creds._refresh_token == creds.refresh_token
        assert new_creds._token_url == "https://google.com"
        assert new_creds._sts_client._token_exchange_endpoint == "https://google.com"
        assert new_creds._token_info_url == creds._token_info_url
        assert new_creds._client_id == creds._client_id
        assert new_creds._client_secret == creds._client_secret
        assert new_creds.token == creds.token
        assert new_creds.expiry == creds.expiry
        assert new_creds._revoke_url == creds._revoke_url
        assert new_creds._quota_project_id == creds._quota_project_id

        request = self.make_mock_request(
            data={"access_token": "NEW_TOKEN", "expires_in": 3600}
        )
        new_creds.refresh(request)
        assert request.call_args[1]["url"] == "https://google.com"

    def test_with_universe_domain(self):
        creds = self.make_credentials(
            token=ACCESS_TOKEN,
            expiry=NOW,
            revoke_url=REVOKE_URL,
            quota_project_id=QUOTA_PROJECT_ID,
        )
        assert isinstance(creds, CredentialsWithUniverseDomain)

        new_creds = creds.with_universe_domain(FAKE_UNIVERSE_DOMAIN)
        assert new_creds._audience == creds._audience
        assert new_creds._refresh_token == creds.refresh_token
        assert new_creds._token_url == creds._token_url
        assert new_creds._token_info_url == creds._token_info_url
        assert new_creds._client_id == creds._client_id
        assert new_creds._client_secret == creds._client_secret
        assert new_creds.token is None
        assert new_creds.expiry is None
        assert not new_creds.valid
        assert new_creds._revoke_url == creds._revoke_url
        assert new_creds._quota_project_id == QUOTA_PROJECT_ID
        assert new_creds.universe_domain == FAKE_UNIVERSE_DOMAIN

        # Staying in the same universe (case-insensitively) preserves cached token and expiry.
        for target_universe in (DEFAULT_UNIVERSE_DOMAIN, "GoogleApis.Com"):
            same_universe = creds.with_universe_domain(target_universe)
            assert same_universe.token == ACCESS_TOKEN
            assert same_universe.expiry == NOW

    def test_with_universe_domain_token_only(self, monkeypatch):
        # Use deterministic NOW clock and verify token-only credentials keep their
        # token on the same universe, but reject switching universes.
        monkeypatch.setattr(_helpers, "utcnow", lambda: NOW)
        future_expiry = NOW + datetime.timedelta(hours=1)
        creds = external_account_authorized_user.Credentials(
            token=ACCESS_TOKEN,
            expiry=future_expiry,
        )
        same_universe = creds.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN)
        assert same_universe.token == ACCESS_TOKEN
        assert same_universe.expiry == future_expiry

        with pytest.raises(
            exceptions.InvalidOperation,
            match=r"Token should be created with fields to make it valid",
        ):
            creds.with_universe_domain(FAKE_UNIVERSE_DOMAIN)

    def test_with_universe_domain_rebuilds_template_token_url_and_refreshes(self):
        creds = self.make_credentials(
            token_url="https://sts.{universe_domain}/v1/oauth/token",
        )
        assert creds.token_url == "https://sts.googleapis.com/v1/oauth/token"
        assert (
            creds._sts_client._token_exchange_endpoint
            == "https://sts.googleapis.com/v1/oauth/token"
        )

        # with_quota_project preserves _raw_token_url for subsequent universe changes.
        with_quota = creds.with_quota_project(QUOTA_PROJECT_ID)
        assert (
            with_quota.info["token_url"] == "https://sts.googleapis.com/v1/oauth/token"
        )

        custom = with_quota.with_universe_domain("example.com")
        assert custom.universe_domain == "example.com"
        assert custom.token_url == "https://sts.example.com/v1/oauth/token"
        assert (
            custom._sts_client._token_exchange_endpoint
            == "https://sts.example.com/v1/oauth/token"
        )

        request = self.make_mock_request(
            data={"access_token": "NEW_TOKEN", "expires_in": 3600}
        )
        custom.refresh(request)
        assert request.call_args[1]["url"] == "https://sts.example.com/v1/oauth/token"

    def test_with_universe_domain_chained_reformats_template_token_url(self):
        # Chained with_universe_domain re-formats from _raw_token_url each time.
        creds = self.make_credentials(
            token_url="https://sts.{universe_domain}/v1/oauth/token",
        )
        other = creds.with_universe_domain("example.com").with_universe_domain(
            "other.example.com"
        )
        assert other.token_url == "https://sts.other.example.com/v1/oauth/token"
        assert (
            other._sts_client._token_exchange_endpoint
            == "https://sts.other.example.com/v1/oauth/token"
        )

    @pytest.mark.parametrize("bad_universe", conftest.INVALID_UNIVERSE_DOMAINS)
    def test_with_universe_domain_invalid(self, bad_universe):
        creds = self.make_credentials()
        with pytest.raises(
            exceptions.InvalidValue,
            match=conftest.INVALID_UNIVERSE_DOMAIN_MATCH,
        ):
            creds.with_universe_domain(bad_universe)

    @pytest.mark.parametrize(
        "clone_fn",
        [
            pytest.param(
                lambda creds: creds.with_quota_project(QUOTA_PROJECT_ID),
                id="with_quota_project",
            ),
            pytest.param(
                lambda creds: creds.with_token_uri(
                    "https://sts.googleapis.com/v1/oauth/token"
                ),
                id="with_token_uri",
            ),
            pytest.param(
                lambda creds: creds.with_universe_domain(DEFAULT_UNIVERSE_DOMAIN),
                id="with_universe_domain_default",
            ),
            pytest.param(
                lambda creds: creds.with_universe_domain("GoogleApis.Com"),
                id="with_universe_domain_mixed_case",
            ),
        ],
    )
    def test_copy_regional_access_boundary_manager_preserves_state_in_default_universe(
        self, clone_fn
    ):
        creds = self.make_credentials()
        rab_data = conftest.make_regional_access_boundary_data()
        creds._rab_manager._data = rab_data
        creds._rab_manager._use_blocking_regional_access_boundary_lookup = True

        cloned = clone_fn(creds)

        assert cloned._rab_manager._data == rab_data
        assert cloned._rab_manager._use_blocking_regional_access_boundary_lookup is True
        assert cloned._rab_manager is not creds._rab_manager

    def test_with_universe_domain_resets_rab_state_for_non_default_universe(self):
        creds = self.make_credentials()
        creds._rab_manager._data = conftest.make_regional_access_boundary_data()
        creds._rab_manager._use_blocking_regional_access_boundary_lookup = True

        non_default = creds.with_universe_domain(FAKE_UNIVERSE_DOMAIN)

        assert non_default._rab_manager is not creds._rab_manager
        assert non_default._rab_manager._data.encoded_locations is None
        assert non_default._rab_manager._data.expiry is None
        assert (
            non_default._rab_manager._use_blocking_regional_access_boundary_lookup
            is False
        )

    def test_from_file_required_options_only(self, tmpdir):
        from_creds = self.make_credentials()
        config_file = tmpdir.join("config.json")
        config_file.write(from_creds.to_json())
        creds = external_account_authorized_user.Credentials.from_file(str(config_file))

        assert isinstance(creds, external_account_authorized_user.Credentials)
        assert creds.audience == AUDIENCE
        assert creds.refresh_token == REFRESH_TOKEN
        assert creds.token_url == TOKEN_URL
        assert creds.token_info_url == TOKEN_INFO_URL
        assert creds.client_id == CLIENT_ID
        assert creds.client_secret == CLIENT_SECRET
        assert creds.token is None
        assert creds.expiry is None
        assert creds.scopes is None
        assert creds._revoke_url is None
        assert creds._quota_project_id is None

    def test_from_file_full_options(self, tmpdir):
        from_creds = self.make_credentials(
            token=ACCESS_TOKEN,
            expiry=NOW,
            revoke_url=REVOKE_URL,
            quota_project_id=QUOTA_PROJECT_ID,
            scopes=SCOPES,
        )
        config_file = tmpdir.join("config.json")
        config_file.write(from_creds.to_json())
        creds = external_account_authorized_user.Credentials.from_file(str(config_file))

        assert isinstance(creds, external_account_authorized_user.Credentials)
        assert creds.audience == AUDIENCE
        assert creds.refresh_token == REFRESH_TOKEN
        assert creds.token_url == TOKEN_URL
        assert creds.token_info_url == TOKEN_INFO_URL
        assert creds.client_id == CLIENT_ID
        assert creds.client_secret == CLIENT_SECRET
        assert creds.token == ACCESS_TOKEN
        assert creds.expiry == NOW
        assert creds.scopes == SCOPES
        assert creds._revoke_url == REVOKE_URL
        assert creds._quota_project_id == QUOTA_PROJECT_ID

    def test_build_regional_access_boundary_lookup_url_standard(self, monkeypatch):
        from google.auth.transport import _mtls_helper

        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: False)

        credentials = self.make_credentials()
        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.googleapis.com/v1/locations/global/workforcePools/POOL_ID/allowedLocations"
        assert url == expected_url

    def test_build_regional_access_boundary_lookup_url_mtls(self, monkeypatch):
        from google.auth.transport import _mtls_helper

        monkeypatch.setattr(_mtls_helper, "check_use_client_cert", lambda: True)

        credentials = self.make_credentials()
        url = credentials._build_regional_access_boundary_lookup_url()
        expected_url = "https://iamcredentials.mtls.googleapis.com/v1/locations/global/workforcePools/POOL_ID/allowedLocations"
        assert url == expected_url

    @pytest.mark.parametrize(
        "audience",
        [
            "invalid",
            "//iam.googleapis.com/locations/global/providers/",
        ],
    )
    def test_build_regional_access_boundary_lookup_url_invalid_audience(self, audience):
        credentials = self.make_credentials(audience=audience)
        assert credentials._build_regional_access_boundary_lookup_url() is None

    def test_rab_lookup_requires_explicit_default_universe_domain(self, monkeypatch):
        monkeypatch.setenv(
            environment_vars.GOOGLE_SDK_EXPERIMENTAL_PYTHON_REGIONAL_ACCESS_BOUNDARY_LOOKUP_ENABLED,
            "true",
        )
        info = {
            "audience": AUDIENCE,
            "refresh_token": REFRESH_TOKEN,
            "token_url": TOKEN_URL,
            "token_info_url": TOKEN_INFO_URL,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        }
        omitted_creds = external_account_authorized_user.Credentials.from_info(info)

        assert omitted_creds.universe_domain == DEFAULT_UNIVERSE_DOMAIN
        assert omitted_creds._is_regional_access_boundary_lookup_required() is False
        assert "universe_domain" not in omitted_creds.info
        assert (
            external_account_authorized_user.Credentials.from_info(
                omitted_creds.info
            )._is_regional_access_boundary_lookup_required()
            is False
        )
        assert (
            external_account_authorized_user.Credentials.from_info(
                json.loads(omitted_creds.to_json())
            )._is_regional_access_boundary_lookup_required()
            is False
        )
        assert (
            omitted_creds.with_quota_project(
                QUOTA_PROJECT_ID
            )._is_regional_access_boundary_lookup_required()
            is False
        )

        explicit_info = info.copy()
        explicit_info["universe_domain"] = DEFAULT_UNIVERSE_DOMAIN
        explicit_creds = external_account_authorized_user.Credentials.from_info(
            explicit_info
        )
        assert explicit_creds._is_regional_access_boundary_lookup_required() is True
        assert explicit_creds.info["universe_domain"] == DEFAULT_UNIVERSE_DOMAIN
        assert (
            external_account_authorized_user.Credentials.from_info(
                explicit_creds.info
            )._is_regional_access_boundary_lookup_required()
            is True
        )
