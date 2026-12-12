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

"""Google Compute Engine credentials.

This module provides authentication for an application running on Google
Compute Engine using the Compute Engine metadata server.

"""

import datetime
import logging
import urllib.parse
from typing import TYPE_CHECKING, Optional

from google.auth import (
    _helpers,
    _regional_access_boundary_utils,
    credentials,
    exceptions,
    iam,
    jwt,
    metrics,
)
from google.auth.compute_engine import _metadata
from google.oauth2 import _client

if TYPE_CHECKING:  # pragma: NO COVER
    import google.auth.transport

_LOGGER = logging.getLogger(__name__)


class Credentials(
    credentials.Scoped,
    credentials.CredentialsWithQuotaProject,
    credentials.CredentialsWithUniverseDomain,
    credentials.CredentialsWithRegionalAccessBoundary,
):
    """Compute Engine Credentials.

    These credentials use the Google Compute Engine metadata server to obtain
    OAuth 2.0 access tokens associated with the instance's service account,
    and are also used for Cloud Run, Flex and App Engine (except for the Python
    2.7 runtime, which is supported only on older versions of this library).

    For more information about Compute Engine authentication, including how
    to configure scopes, see the `Compute Engine authentication
    documentation`_.

    .. note:: On Compute Engine the metadata server ignores requested scopes.
        On Cloud Run, Flex and App Engine the server honours requested scopes.

    .. _Compute Engine authentication documentation:
        https://cloud.google.com/compute/docs/authentication#using
    """

    def __init__(
        self,
        service_account_email="default",
        quota_project_id=None,
        scopes=None,
        default_scopes=None,
        universe_domain=None,
        trust_boundary=None,
    ):
        """
        Args:
            service_account_email (str): The service account email to use, or
                'default'. A Compute Engine instance may have multiple service
                accounts.
            quota_project_id (Optional[str]): The project ID used for quota and
                billing.
            scopes (Optional[Sequence[str]]): The list of scopes for the credentials.
            default_scopes (Optional[Sequence[str]]): Default scopes passed by a
                Google client library. Use 'scopes' for user-defined scopes.
            universe_domain (Optional[str]): The universe domain. If not
                provided or None, credential will attempt to fetch the value
                from metadata server. If metadata server doesn't have universe
                domain endpoint, then the default googleapis.com will be used.
            trust_boundary (Mapping[str,str]): A credential trust boundary.
        """
        super(Credentials, self).__init__()
        self._service_account_email = service_account_email
        self._quota_project_id = quota_project_id
        self._scopes = scopes
        self._default_scopes = default_scopes
        self._universe_domain_cached = False
        if universe_domain:
            self._universe_domain = universe_domain
            self._universe_domain_cached = True

        self._trust_boundary = trust_boundary
        self._rab_disabled = False

    def _retrieve_info(self, request):
        """Retrieve information about the service account.

        Updates the scopes and retrieves the full service account email.

        Args:
            request (google.auth.transport.Request): The object used to make
                HTTP requests.
        """
        info = _metadata.get_service_account_info(
            request, service_account=self._service_account_email
        )

        if not info or "email" not in info:
            raise exceptions.RefreshError(
                "Unexpected response from metadata server: "
                "service account info is missing 'email' field."
            )

        self._service_account_email = info["email"]

        # Don't override scopes requested by the user.
        if self._scopes is None:
            self._scopes = info.get("scopes")

    def _metric_header_for_usage(self):
        return metrics.CRED_TYPE_SA_MDS

    def _perform_refresh_token(self, request):
        """Refresh the access token and scopes.

        Args:
            request (google.auth.transport.Request): The object used to make
                HTTP requests.

        Raises:
            google.auth.exceptions.RefreshError: If the Compute Engine metadata
                service can't be reached if if the instance has not
                credentials.
        """
        try:
            self._retrieve_info(request)
            scopes = self._scopes if self._scopes is not None else self._default_scopes
            # Always fetch token with default service account email.
            self.token, self.expiry = _metadata.get_service_account_token(
                request, service_account="default", scopes=scopes
            )
        except exceptions.TransportError as caught_exc:
            new_exc = exceptions.RefreshError(caught_exc)
            raise new_exc from caught_exc

    def _is_regional_access_boundary_lookup_required(self):
        """Checks if a Regional Access Boundary lookup is required.

        Returns:
            bool: True if a Regional Access Boundary lookup is required, False otherwise.
        """
        if not super()._is_regional_access_boundary_lookup_required():
            return False

        if getattr(self, "_rab_disabled", False):
            return False

        # If the field is 'default', the actual value hasn't been fetched from the metadata
        # server yet. Allow it to proceed so the actual value can be retrieved and checked
        # during the URL construction.
        if self.service_account_email == "default":
            return True

        return _metadata._is_service_account_email(self.service_account_email)

    def _build_regional_access_boundary_lookup_url(
        self,
        request: "Optional[google.auth.transport.Request]" = None,  # noqa: F821
    ):
        """Builds and returns the URL for the regional access boundary lookup API for GCE.

        Args:
            request (Optional[google.auth.transport.Request]): The object used to make
                HTTP requests.

        Returns:
            Optional[str]: The URL for the regional access boundary lookup,
                or None if it fails to fetch the service account email from
                the metadata server (due to TransportError or missing email field).
        """
        # If the service account email is 'default', we need to get the
        # actual email address from the metadata server.
        if self._service_account_email == "default":
            if request is None:
                try:
                    from google.auth.transport import requests as google_auth_requests

                    request = google_auth_requests.Request()
                except ImportError:
                    from google.auth.transport import _http_client

                    request = _http_client.Request()
            try:
                info = _metadata.get_service_account_info(request, "default")
                if not info or "email" not in info:
                    _LOGGER.error(
                        "Unexpected response from metadata server: "
                        "service account info is missing 'email' field. Cannot build Regional Access Boundary lookup URL."
                    )
                    return None
                self._service_account_email = info["email"]

            except exceptions.TransportError as e:
                # If fetching the service account email fails due to a transport error,
                # it means we cannot build the regional access boundary lookup URL.
                _LOGGER.error(
                    "Failed to get service account email to build Regional Access Boundary lookup URL: %s",
                    e,
                )
                return None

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

    @property
    def service_account_email(self):
        """The service account email.

        .. note:: This is not guaranteed to be set until :meth:`refresh` has been
            called.
        """
        return self._service_account_email

    @property
    def requires_scopes(self):
        return not self._scopes

    @property
    def universe_domain(self):
        if not self._universe_domain_cached:
            try:
                from google.auth.transport import requests as google_auth_requests

                request = google_auth_requests.Request()
            except ImportError:
                from google.auth.transport import _http_client

                request = _http_client.Request()

            self._universe_domain = _metadata._get_explicit_universe_domain(request)
            self._universe_domain_cached = True
        return self._universe_domain or credentials.DEFAULT_UNIVERSE_DOMAIN

    @_helpers.copy_docstring(credentials.Credentials)
    def get_cred_info(self):
        return {
            "credential_source": "metadata server",
            "credential_type": "VM credentials",
            "principal": self.service_account_email,
        }

    def _copy_with(self, **overrides):
        kwargs = {
            "service_account_email": self._service_account_email,
            "quota_project_id": self._quota_project_id,
            "scopes": self._scopes,
            "default_scopes": self._default_scopes,
            "universe_domain": (
                self._universe_domain if self._universe_domain_cached else None
            ),
            "trust_boundary": self._trust_boundary,
        }
        kwargs.update(overrides)
        creds = self.__class__(**kwargs)
        if "universe_domain" not in overrides:
            creds._universe_domain_cached = self._universe_domain_cached
        # RAB state only applies to the default universe domain, so do not carry
        # cached RAB data onto credentials targeting another universe.
        if (
            not creds._universe_domain_cached
            or (creds._universe_domain or "").lower()
            == credentials.DEFAULT_UNIVERSE_DOMAIN
        ):
            self._copy_regional_access_boundary_manager(creds)
        return creds

    def _make_copy(self):
        return self._copy_with()

    @_helpers.copy_docstring(credentials.CredentialsWithQuotaProject)
    def with_quota_project(self, quota_project_id):
        return self._copy_with(quota_project_id=quota_project_id)

    @_helpers.copy_docstring(credentials.Scoped)
    def with_scopes(self, scopes, default_scopes=None):
        # Compute Engine credentials can not be scoped (the metadata service
        # ignores the scopes parameter). App Engine, Cloud Run and Flex support
        # requesting scopes.
        return self._copy_with(scopes=scopes, default_scopes=default_scopes)

    @_helpers.copy_docstring(credentials.CredentialsWithUniverseDomain)
    def with_universe_domain(self, universe_domain):
        _helpers.validate_universe_domain(universe_domain)
        return self._copy_with(universe_domain=universe_domain)


_DEFAULT_TOKEN_LIFETIME_SECS = 3600  # 1 hour in seconds
_DEFAULT_TOKEN_URI = "https://www.googleapis.com/oauth2/v4/token"


def _validate_non_default_token_uri(token_uri, universe_domain):
    """Raises RefreshError if ``token_uri`` is invalid or targets googleapis.com."""
    error_msg = (
        "Cannot use invalid or default-universe token URI for non-default "
        f"universe domain ({universe_domain}). Set "
        "use_metadata_identity_endpoint=True or configure a "
        "universe-specific token_uri."
    )
    if (
        not isinstance(token_uri, str)
        or "#" in token_uri
        or "\\" in token_uri
        or not token_uri.isprintable()
        or any(ch.isspace() for ch in token_uri)
    ):
        raise exceptions.RefreshError(error_msg)
    try:
        parsed = urllib.parse.urlsplit(token_uri)
        # urlsplit() validates the port lazily when .port is accessed.
        _ = parsed.port
    except ValueError as exc:
        raise exceptions.RefreshError(error_msg) from exc
    hostname = (parsed.hostname or "").removesuffix(".")
    if (
        parsed.scheme != "https"
        or not token_uri[len(parsed.scheme) :].startswith("://")
        or not hostname
        or hostname.startswith(".")
        or hostname.endswith(".")
        or ".." in hostname
        or not hostname.isascii()
        or "%" in hostname
        or "@" in parsed.netloc
        or hostname == credentials.DEFAULT_UNIVERSE_DOMAIN
        or hostname.endswith("." + credentials.DEFAULT_UNIVERSE_DOMAIN)
    ):
        raise exceptions.RefreshError(error_msg)


class IDTokenCredentials(
    credentials.CredentialsWithQuotaProject,
    credentials.Signing,
    credentials.CredentialsWithTokenUri,
):
    """Open ID Connect ID Token-based service account credentials.

    These credentials relies on the default service account of a GCE instance.

    ID token can be requested from `GCE metadata server identity endpoint`_, IAM
    token endpoint or other token endpoints you specify. If metadata server
    identity endpoint is not used, the GCE instance must have been started with
    a service account that has access to the IAM Cloud API.

    .. _GCE metadata server identity endpoint:
        https://cloud.google.com/compute/docs/instances/verifying-instance-identity
    """

    def __init__(
        self,
        request,
        target_audience,
        token_uri=None,
        additional_claims=None,
        service_account_email=None,
        signer=None,
        use_metadata_identity_endpoint=False,
        quota_project_id=None,
        bind_id_token=None,
        universe_domain=None,
    ):
        """
        Args:
            request (google.auth.transport.Request): The object used to make
                HTTP requests.
            target_audience (str): The intended audience for these credentials,
                used when requesting the ID Token. The ID Token's ``aud`` claim
                will be set to this string.
            token_uri (str): The OAuth 2.0 Token URI.
            additional_claims (Mapping[str, str]): Any additional claims for
                the JWT assertion used in the authorization grant.
            service_account_email (str): Optional explicit service account to
                use to sign JWT tokens.
                By default, this is the default GCE service account.
            signer (google.auth.crypt.Signer): The signer used to sign JWTs.
                In case the signer is specified, the request argument will be
                ignored.
            use_metadata_identity_endpoint (bool): Whether to use GCE metadata
                identity endpoint. For backward compatibility the default value
                is False. If set to True, ``token_uri``, ``additional_claims``,
                ``service_account_email``, ``signer`` argument should not be set;
                otherwise ValueError will be raised.
            quota_project_id (Optional[str]): The project ID used for quota and
                billing.
            bind_id_token (Optional[bool]): Controls whether to request a
                certificate-bound ID token. Can only be set when
                ``use_metadata_identity_endpoint`` is ``True``.
                If ``True``, requests a bound token whenever a valid Agent
                Identity certificate is available and token binding is not
                disabled via ``GOOGLE_API_ENABLE_RUNTIME_BOUND_TOKEN``, falling
                back to an unbound token otherwise (or raising
                :class:`~google.auth.exceptions.RefreshError` if a configured
                certificate is not found after retries). If ``False``, always
                requests an unbound token. If ``None`` (default), token binding
                is determined automatically by the library. Set ``True`` or
                ``False`` explicitly if your application requires a specific
                behavior.
            universe_domain (Optional[str]): The universe domain. If not
                provided or None, the credential resolves it lazily from the
                metadata server (in metadata mode) or from the underlying
                :class:`~google.auth.iam.Signer` credentials (in default IAM
                signing mode). When a custom non-IAM ``signer`` is provided
                without ``universe_domain``, it defaults to ``googleapis.com``.

        Raises:
            ValueError:
                If ``use_metadata_identity_endpoint`` is set to True, and one of
                ``token_uri``, ``additional_claims``, ``service_account_email``,
                ``signer`` arguments is set, or if
                ``use_metadata_identity_endpoint`` is False and
                ``bind_id_token`` is not None.
            google.auth.exceptions.InvalidValue:
                If ``universe_domain`` is invalid or conflicts with the
                ``universe_domain`` of a provided
                :class:`~google.auth.iam.Signer` (for an uncached
                :class:`Credentials` signer, mismatch validation is deferred to
                :meth:`refresh`, which raises
                :class:`~google.auth.exceptions.RefreshError`).
        """
        super(IDTokenCredentials, self).__init__()

        self._quota_project_id = quota_project_id
        self._use_metadata_identity_endpoint = use_metadata_identity_endpoint
        self._target_audience = target_audience
        self._bind_id_token = bind_id_token
        self._universe_domain_cached = False
        if universe_domain is not None:
            _helpers.validate_universe_domain(universe_domain)
            self._universe_domain = universe_domain
            self._universe_domain_cached = True

        if use_metadata_identity_endpoint:
            if token_uri or additional_claims or service_account_email or signer:
                raise ValueError(
                    "If use_metadata_identity_endpoint is set, token_uri, "
                    "additional_claims, service_account_email, signer arguments"
                    " must not be set"
                )
            self._token_uri = None
            self._additional_claims = None
            self._signer = None
        elif bind_id_token is not None:
            raise ValueError(
                "If use_metadata_identity_endpoint is False, bind_id_token "
                "must not be set"
            )

        if (
            not use_metadata_identity_endpoint
            and universe_domain is not None
            and isinstance(signer, iam.Signer)
            and not (
                isinstance(signer._credentials, Credentials)
                and not getattr(signer._credentials, "_universe_domain_cached", False)
            )
        ):
            signer_universe = (
                credentials._get_explicit_universe_domain(signer._credentials)
                or credentials.DEFAULT_UNIVERSE_DOMAIN
            )
            _helpers.compare_universe_domains(universe_domain, signer_universe)

        if service_account_email is None and request is not None:
            sa_info = _metadata.get_service_account_info(request)
            self._service_account_email = sa_info["email"]
        else:
            self._service_account_email = service_account_email

        if not use_metadata_identity_endpoint:
            if signer is None:
                signer = iam.Signer(
                    request=request,
                    credentials=Credentials(universe_domain=universe_domain),
                    service_account_email=self._service_account_email,
                )
            self._signer = signer
            self._token_uri = token_uri or _DEFAULT_TOKEN_URI

            if additional_claims is not None:
                self._additional_claims = additional_claims
            else:
                self._additional_claims = {}

    def _make_copy(self):
        # since the signer is already instantiated,
        # the request is not needed
        if self._use_metadata_identity_endpoint:
            cred = self.__class__(
                None,
                target_audience=self._target_audience,
                use_metadata_identity_endpoint=True,
                quota_project_id=self._quota_project_id,
            )
            cred._service_account_email = self._service_account_email
            cred._bind_id_token = getattr(self, "_bind_id_token", None)
            if getattr(self, "_universe_domain_cached", False):
                cred._universe_domain = self._universe_domain
                cred._universe_domain_cached = True
            return cred
        else:
            cred = self.__class__(
                None,
                service_account_email=self._service_account_email,
                token_uri=self._token_uri,
                target_audience=self._target_audience,
                additional_claims=self._additional_claims.copy(),
                signer=self.signer,
                use_metadata_identity_endpoint=False,
                quota_project_id=self._quota_project_id,
            )
            if getattr(self, "_universe_domain_cached", False):
                cred._universe_domain = self._universe_domain
                cred._universe_domain_cached = True
            return cred

    def with_target_audience(self, target_audience):
        """Create a copy of these credentials with the specified target
        audience.
        Args:
            target_audience (str): The intended audience for these credentials,
            used when requesting the ID Token.
        Returns:
            google.auth.service_account.IDTokenCredentials: A new credentials
                instance.
        """
        cred = self._make_copy()
        cred._target_audience = target_audience
        return cred

    @_helpers.copy_docstring(credentials.CredentialsWithQuotaProject)
    def with_quota_project(self, quota_project_id):
        cred = self._make_copy()
        cred._quota_project_id = quota_project_id
        return cred

    @_helpers.copy_docstring(credentials.CredentialsWithTokenUri)
    def with_token_uri(self, token_uri):
        if self._use_metadata_identity_endpoint:
            raise ValueError(
                "If use_metadata_identity_endpoint is set, token_uri must not be set"
            )
        cred = self._make_copy()
        cred._token_uri = token_uri
        return cred

    def _make_authorization_grant_assertion(self):
        """Create the OAuth 2.0 assertion.
        This assertion is used during the OAuth 2.0 grant to acquire an
        ID token.
        Returns:
            bytes: The authorization grant assertion.
        """
        now = _helpers.utcnow()
        lifetime = datetime.timedelta(seconds=_DEFAULT_TOKEN_LIFETIME_SECS)
        expiry = now + lifetime

        payload = {
            "iat": _helpers.datetime_to_secs(now),
            "exp": _helpers.datetime_to_secs(expiry),
            # The issuer must be the service account email.
            "iss": self.service_account_email,
            # The audience must be the auth token endpoint's URI
            "aud": self._token_uri,
            # The target audience specifies which service the ID token is
            # intended for.
            "target_audience": self._target_audience,
        }

        payload.update(self._additional_claims)

        token = jwt.encode(self._signer, payload)

        return token

    def _call_metadata_identity_endpoint(self, request):
        """Request ID token from metadata identity endpoint.

        Args:
            request (google.auth.transport.Request): The object used to make
                HTTP requests.

        Returns:
            Tuple[str, datetime.datetime]: The ID token and the expiry of the ID token.

        Raises:
            google.auth.exceptions.RefreshError: If the Compute Engine metadata
                service can't be reached or if the instance has no credentials.
            ValueError: If extracting expiry from the obtained ID token fails.
        """
        try:
            path = "instance/service-accounts/default/identity"
            params = {"audience": self._target_audience, "format": "full"}
            bind_token = getattr(self, "_bind_id_token", None) is not False
            method, body, headers = _metadata._build_token_request_options(
                metrics.token_request_id_token_mds(),
                bind_token=bind_token,
            )

            id_token = _metadata.get(
                request,
                path,
                params=params,
                headers=headers,
                method=method,
                body=body,
            )
        except exceptions.TransportError as caught_exc:
            new_exc = exceptions.RefreshError(caught_exc)
            raise new_exc from caught_exc

        _, payload, _, _ = jwt._unverified_decode(id_token)
        return id_token, _helpers.utcfromtimestamp(payload["exp"])

    def refresh(self, request):
        """Refreshes the ID token.

        Args:
            request (google.auth.transport.Request): The object used to make
                HTTP requests.

        Raises:
            google.auth.exceptions.RefreshError: If the credentials could
                not be refreshed.
            ValueError: If extracting expiry from the obtained ID token fails.
        """
        if self._use_metadata_identity_endpoint:
            self.token, self.expiry = self._call_metadata_identity_endpoint(request)
        else:
            try:
                universe_domain = self.universe_domain
                if isinstance(self._signer, iam.Signer):
                    signer_universe = (
                        credentials._get_explicit_universe_domain(
                            self._signer._credentials
                        )
                        or credentials.DEFAULT_UNIVERSE_DOMAIN
                    )
                    _helpers.compare_universe_domains(universe_domain, signer_universe)
            except (exceptions.TransportError, exceptions.InvalidValue) as caught_exc:
                new_exc = exceptions.RefreshError(caught_exc)
                raise new_exc from caught_exc

            if universe_domain.lower() != credentials.DEFAULT_UNIVERSE_DOMAIN:
                _validate_non_default_token_uri(self._token_uri, universe_domain)

            assertion = self._make_authorization_grant_assertion()
            access_token, expiry, _ = _client.id_token_jwt_grant(
                request, self._token_uri, assertion
            )
            self.token = access_token
            self.expiry = expiry

    @property  # type: ignore
    @_helpers.copy_docstring(credentials.Signing)
    def signer(self):
        return self._signer

    def sign_bytes(self, message):
        """Signs the given message.

        Args:
            message (bytes): The message to sign.

        Returns:
            bytes: The message's cryptographic signature.

        Raises:
            ValueError:
                Signer is not available if metadata identity endpoint is used.
        """
        if self._use_metadata_identity_endpoint:
            raise exceptions.InvalidOperation(
                "Signer is not available if metadata identity endpoint is used"
            )
        return self._signer.sign(message)

    @property
    def service_account_email(self):
        """The service account email."""
        return self._service_account_email

    @property
    def signer_email(self):
        return self._service_account_email

    @property
    def universe_domain(self):
        if getattr(self, "_universe_domain_cached", False):
            return (
                getattr(self, "_universe_domain", None)
                or credentials.DEFAULT_UNIVERSE_DOMAIN
            )

        if not self._use_metadata_identity_endpoint:
            if isinstance(self._signer, iam.Signer):
                self._universe_domain = credentials._get_explicit_universe_domain(
                    self._signer._credentials
                )
                self._universe_domain_cached = True
            return (
                getattr(self, "_universe_domain", None)
                or credentials.DEFAULT_UNIVERSE_DOMAIN
            )

        try:
            from google.auth.transport import requests as google_auth_requests

            request = google_auth_requests.Request()
        except ImportError:
            from google.auth.transport import _http_client

            request = _http_client.Request()

        self._universe_domain = _metadata.get_universe_domain(request)
        self._universe_domain_cached = True
        return self._universe_domain
