# Copyright 2026 Google LLC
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
from unittest import mock

import pytest  # type: ignore

from google.auth import _credentials_async as credentials_async
from google.auth import _helpers, _regional_access_boundary_utils, exceptions
from google.auth.compute_engine import _credentials_async as ce_async
from google.auth.compute_engine import credentials as ce_sync


class TestCredentials:
    @pytest.fixture(autouse=True)
    def credentials_fixture(self):
        self.credentials = ce_async.Credentials()

    def test_inheritance_and_defaults(self):
        assert isinstance(self.credentials, ce_sync.Credentials)
        assert isinstance(self.credentials, credentials_async.Credentials)
        assert isinstance(
            self.credentials, credentials_async.CredentialsWithRegionalAccessBoundary
        )
        assert isinstance(
            self.credentials._rab_manager.refresh_manager,
            _regional_access_boundary_utils._AsyncRegionalAccessBoundaryRefreshManager,
        )
        assert not self.credentials.valid
        assert self.credentials.requires_scopes
        assert self.credentials.service_account_email == "default"

    def test_setstate_restores_async_rab_manager(self):
        state = self.credentials.__dict__.copy()
        restored = ce_async.Credentials.__new__(ce_async.Credentials)
        restored.__setstate__(state)
        assert isinstance(restored, ce_async.Credentials)
        assert isinstance(
            restored._rab_manager.refresh_manager,
            _regional_access_boundary_utils._AsyncRegionalAccessBoundaryRefreshManager,
        )

    def test_copy_helpers_preserve_async_type(self):
        scoped = self.credentials.with_scopes(["scope1"], default_scopes=["scope2"])
        assert isinstance(scoped, ce_async.Credentials)
        assert scoped.scopes == ["scope1"]
        assert scoped.default_scopes == ["scope2"]

        with_qp = scoped.with_quota_project("quota-proj")
        assert isinstance(with_qp, ce_async.Credentials)
        assert with_qp.quota_project_id == "quota-proj"

        with_ud = with_qp.with_universe_domain("custom.universe")
        assert isinstance(with_ud, ce_async.Credentials)
        assert with_ud.universe_domain == "custom.universe"

    @pytest.mark.asyncio
    @mock.patch(
        "google.auth._helpers.utcnow",
        return_value=datetime.datetime.min + _helpers.REFRESH_THRESHOLD,
    )
    @mock.patch(
        "google.auth.compute_engine._metadata_async.get",
        new_callable=mock.AsyncMock,
    )
    async def test_refresh_and_before_request_success(self, get, utcnow):
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["one", "two"],
            },
            {
                "access_token": "async-token",
                "expires_in": 500,
            },
        ]

        headers = {}
        await self.credentials.before_request(
            mock.AsyncMock(), "GET", "https://example.com", headers
        )

        assert self.credentials.token == "async-token"
        assert self.credentials.expiry == utcnow() + datetime.timedelta(seconds=500)
        assert (
            self.credentials.service_account_email
            == "service-account@project.iam.gserviceaccount.com"
        )
        assert self.credentials.scopes == ["one", "two"]
        assert self.credentials.valid
        assert headers["authorization"] == "Bearer async-token"

        # Second call reuses valid token without refreshing again.
        headers2 = {}
        await self.credentials.before_request(
            mock.AsyncMock(), "GET", "https://example.com", headers2
        )
        assert get.await_count == 2
        assert headers2["authorization"] == "Bearer async-token"

    @pytest.mark.asyncio
    @mock.patch(
        "google.auth.compute_engine._metadata_async.get",
        new_callable=mock.AsyncMock,
    )
    async def test_refresh_preserves_explicit_scopes(self, get):
        creds = ce_async.Credentials(scopes=["explicit-scope"])
        get.side_effect = [
            {
                "email": "service-account@project.iam.gserviceaccount.com",
                "scopes": ["ignored-scope"],
            },
            {
                "access_token": "async-token",
                "expires_in": 500,
            },
        ]

        await creds.refresh(mock.AsyncMock())

        assert creds.scopes == ["explicit-scope"]
        assert get.await_args_list[1].kwargs["params"] == {"scopes": "explicit-scope"}

    @pytest.mark.asyncio
    @mock.patch(
        "google.auth.compute_engine._metadata_async.get_service_account_info",
        new_callable=mock.AsyncMock,
        return_value={"scopes": ["one"]},
    )
    async def test_refresh_missing_email_raises(self, unused_info):
        with pytest.raises(exceptions.RefreshError, match="missing 'email'"):
            await self.credentials.refresh(mock.AsyncMock())

    @pytest.mark.asyncio
    @mock.patch(
        "google.auth.compute_engine._metadata_async.get_service_account_info",
        new_callable=mock.AsyncMock,
        side_effect=exceptions.TransportError("network error"),
    )
    async def test_refresh_transport_error_raises_refresh_error(self, unused_info):
        with pytest.raises(exceptions.RefreshError, match="network error"):
            await self.credentials.refresh(mock.AsyncMock())

    @pytest.mark.asyncio
    @mock.patch(
        "google.auth.compute_engine._metadata_async.get_service_account_info",
        new_callable=mock.AsyncMock,
    )
    async def test_build_rab_lookup_url_cases(self, get_info):
        # 1. Valid default service account email resolved via request=None.
        get_info.return_value = {"email": "sa@proj.iam.gserviceaccount.com"}
        mock_owned_req = mock.Mock()
        mock_owned_req.close = mock.AsyncMock()
        with mock.patch(
            "google.auth.transport._aiohttp_requests.Request",
            return_value=mock_owned_req,
        ):
            url = await self.credentials._build_regional_access_boundary_lookup_url()
        assert (
            url
            == "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/sa@proj.iam.gserviceaccount.com/allowedLocations"
        )
        mock_owned_req.close.assert_awaited_once()

        # 1b. Valid default service account email resolved via explicit request.
        creds_explicit_req = ce_async.Credentials()
        url_explicit = (
            await creds_explicit_req._build_regional_access_boundary_lookup_url(
                request=mock.AsyncMock()
            )
        )
        assert (
            url_explicit
            == "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/sa@proj.iam.gserviceaccount.com/allowedLocations"
        )

        # 2. Missing email field returns None.
        creds_missing = ce_async.Credentials()
        get_info.return_value = {}
        assert (
            await creds_missing._build_regional_access_boundary_lookup_url(
                request=mock.AsyncMock()
            )
            is None
        )

        # 3. TransportError returns None.
        creds_err = ce_async.Credentials()
        get_info.side_effect = exceptions.TransportError("mds down")
        assert (
            await creds_err._build_regional_access_boundary_lookup_url(
                request=mock.AsyncMock()
            )
            is None
        )

        # 4. Non-service-account email disables RAB and returns None.
        creds_non_sa = ce_async.Credentials(service_account_email="not-an-email")
        assert (
            await creds_non_sa._build_regional_access_boundary_lookup_url(
                request=mock.AsyncMock()
            )
            is None
        )
        assert creds_non_sa._rab_disabled is True

        # 5. Pre-populated valid service account email returns RAB endpoint directly.
        creds_preset = ce_async.Credentials(
            service_account_email="preset@proj.iam.gserviceaccount.com"
        )
        get_info.reset_mock()
        assert (
            await creds_preset._build_regional_access_boundary_lookup_url(
                request=mock.AsyncMock()
            )
            == "https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/preset@proj.iam.gserviceaccount.com/allowedLocations"
        )
        get_info.assert_not_awaited()
