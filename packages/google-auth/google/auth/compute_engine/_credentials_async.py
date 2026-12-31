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

"""Google Compute Engine async credentials.

This module provides asynchronous authentication for an application running on
Google Compute Engine using the Compute Engine metadata server.
"""

import logging

from google.auth import _credentials_async as credentials_async
from google.auth import (
    _helpers,
    _regional_access_boundary_utils,
    exceptions,
)
from google.auth.compute_engine import _metadata, _metadata_async
from google.auth.compute_engine import credentials as compute_engine_credentials

_LOGGER = logging.getLogger(__name__)


class Credentials(
    compute_engine_credentials.Credentials,
    credentials_async.Scoped,
    credentials_async.CredentialsWithRegionalAccessBoundary,
):
    """Async Compute Engine Credentials.

    These credentials use the Google Compute Engine metadata server to obtain
    OAuth 2.0 access tokens asynchronously using ``await``.
    """

    def __setstate__(self, state):
        """Restores the credential state and ensures the async refresh manager is attached."""
        super().__setstate__(state)
        self._rab_manager.refresh_manager = (
            _regional_access_boundary_utils._AsyncRegionalAccessBoundaryRefreshManager()
        )

    async def _retrieve_info(self, request):
        """Asynchronously retrieve information about the service account.

        Updates the scopes and retrieves the full service account email.

        Args:
            request (Callable): The async object used to make HTTP requests.
        """
        info = await _metadata_async.get_service_account_info(
            request, service_account=self._service_account_email
        )

        if not info or "email" not in info:
            raise exceptions.RefreshError(
                "Unexpected response from metadata server: "
                "service account info is missing 'email' field."
            )

        self._service_account_email = info["email"]

        if self._scopes is None:
            self._scopes = info.get("scopes")

    async def _perform_refresh_token(self, request):
        """Asynchronously refresh the access token and scopes.

        Args:
            request (Callable): The async object used to make HTTP requests.

        Raises:
            google.auth.exceptions.RefreshError: If the Compute Engine metadata
                service can't be reached or the instance has no credentials.
        """
        try:
            await self._retrieve_info(request)
            scopes = self._scopes if self._scopes is not None else self._default_scopes
            # Always fetch token with default service account email.
            self.token, self.expiry = await _metadata_async.get_service_account_token(
                request, service_account="default", scopes=scopes
            )
        except exceptions.TransportError as caught_exc:
            new_exc = exceptions.RefreshError(caught_exc)
            raise new_exc from caught_exc

    @_helpers.copy_docstring(credentials_async.Credentials)
    async def refresh(self, request):
        await self._perform_refresh_token(request)

    async def _build_regional_access_boundary_lookup_url(self, request=None):
        """Asynchronously builds the Regional Access Boundary lookup URL for GCE."""
        if self._service_account_email == "default":
            owned_request = None
            lookup_request = request
            if lookup_request is None:
                from google.auth.transport import _aiohttp_requests

                owned_request = _aiohttp_requests.Request()
                lookup_request = owned_request

            try:
                info = await _metadata_async.get_service_account_info(
                    lookup_request, "default"
                )
                if not info or "email" not in info:
                    _LOGGER.error(
                        "Unexpected response from metadata server: "
                        "service account info is missing 'email' field. Cannot build Regional Access Boundary lookup URL."
                    )
                    return None
                self._service_account_email = info["email"]
            except exceptions.TransportError as e:
                _LOGGER.error(
                    "Failed to get service account email to build Regional Access Boundary lookup URL: %s",
                    e,
                )
                return None
            finally:
                if owned_request is not None:
                    await owned_request.close()

        if not _metadata._is_service_account_email(self.service_account_email):
            _LOGGER.debug(
                "Service account email '%s' is not a valid email. Skipping Regional Access Boundary lookup.",
                self.service_account_email,
            )
            self._rab_disabled = True
            return None

        return _regional_access_boundary_utils.get_service_account_rab_endpoint(
            self.service_account_email
        )
