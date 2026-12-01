# Copyright 2015 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Base classes for client used to interact with Google Cloud APIs."""

from collections.abc import Mapping
import io
import json
import os
from pickle import PicklingError
from typing import Any, Optional, Set, Tuple, TYPE_CHECKING, Union
from urllib.parse import urlsplit

# PEP 0810: Explicit Lazy Imports
# Python 3.15+ natively intercepts and defers these imports.
# Developers can disable this behavior and force eager imports.
# For more information, see:
# https://docs.python.org/3.15/library/sys.html#sys.set_lazy_imports_filter
# Older Python versions safely ignore this variable.
# NOTE: We statically define all modules here to ensure static analysis tools
# (mypy, pyright, Ruff) can easily parse them. If support is not present, the
# imports are ignored, making their presence safe.
__lazy_modules__: Set[str] = {
    "google.api_core.client_options",
    "google.api_core.exceptions",
    "google.api_core.universe",
    "google.auth",
    "google.auth.aio",
    "google.auth.aio.credentials",
    "google.auth.api_key",
    "google.auth.compute_engine",
    "google.auth.environment_vars",
    "google.auth.credentials",
    "google.auth.transport.requests",
    "google.cloud._helpers",
    "google.oauth2",
    "google.oauth2.service_account",
}

import google.api_core.client_options
import google.api_core.exceptions
import google.api_core.universe
import google.auth
from google.auth import environment_vars
import google.auth.compute_engine
import google.auth.credentials
import google.auth.transport.requests
from google.cloud._helpers import _determine_default_project
from google.oauth2 import service_account

if TYPE_CHECKING:  # pragma: NO COVER
    from google.auth.aio import credentials as aio_credentials

try:
    import google.auth.api_key

    HAS_GOOGLE_AUTH_API_KEY = True
except ImportError:  # pragma: NO COVER
    HAS_GOOGLE_AUTH_API_KEY = False  # pragma: NO COVER
    # TODO: Investigate adding a test for google.auth.api_key ImportError (https://github.com/googleapis/python-cloud-core/issues/334)

try:
    from google.api_core.universe import (  # type: ignore[attr-defined]
        resolve_client_universe as _resolve_client_universe,
        validate_credentials_universe as _validate_credentials_universe,
    )
except ImportError:  # pragma: NO COVER
    # TODO(universe-domain): Remove fallbacks once google-api-core >= 2.44.0.
    try:
        # google.auth.aio was added in google-auth 2.28.0; older supported versions
        # (down to 2.14.1) only provide synchronous AnonymousCredentials.
        from google.auth.aio import credentials as _aio_credentials

        _ANONYMOUS_CREDENTIAL_TYPES: Tuple[type[Any], ...] = (
            google.auth.credentials.AnonymousCredentials,
            _aio_credentials.AnonymousCredentials,
        )
    except ImportError:  # pragma: NO COVER
        _ANONYMOUS_CREDENTIAL_TYPES = (google.auth.credentials.AnonymousCredentials,)

    def _resolve_client_universe(  # type: ignore[misc]
        client_options: Union[
            google.api_core.client_options.ClientOptions, Mapping[str, Any], None
        ] = None,
    ) -> str:
        """Resolve a client's universe domain from ``client_options`` or the environment.

        Follows AIP-4113 precedence: ``client_options.universe_domain``, then
        ``GOOGLE_CLOUD_UNIVERSE_DOMAIN``, then ``"googleapis.com"``.

        Args:
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, Mapping[str, Any]]]):
                Optional ``ClientOptions`` instance or mapping passed to
                ``Client.__init__``. If ``None``, falls back to
                ``GOOGLE_CLOUD_UNIVERSE_DOMAIN`` and then ``"googleapis.com"``.

        Returns:
            str: The resolved universe domain string.

        Raises:
            EmptyUniverseError: If the configured universe domain is an empty string.
            TypeError: If ``client_options`` is not a ``ClientOptions`` instance,
                ``Mapping``, or ``None``.
        """
        if client_options is None:
            options_universe = None
        elif isinstance(client_options, Mapping):
            options_universe = client_options.get("universe_domain")
        elif isinstance(client_options, google.api_core.client_options.ClientOptions):
            options_universe = client_options.universe_domain
        else:
            raise TypeError(
                "client_options must be a ClientOptions instance, Mapping, or None; "
                f"got {type(client_options).__name__}"
            )
        # .strip() is needed for google-api-core < 2.33.0, where determine_domain()
        # returned whitespace-padded values unstripped.
        return google.api_core.universe.determine_domain(
            options_universe,
            os.getenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN"),
        ).strip()

    def _validate_credentials_universe(  # type: ignore[misc]
        client_universe: str,
        credentials: Union[
            google.auth.credentials.Credentials, "aio_credentials.Credentials", None
        ],
    ) -> None:
        """Validate that resolved client credentials match ``client_universe``.

        Call on ``self._credentials`` after ``super().__init__()`` or Application
        Default Credentials resolution rather than on the raw constructor
        ``credentials`` argument (which is ``None`` before ADC loads), and never
        inside ``Credentials.before_request()``. Exempts ``None``, synchronous and
        asynchronous ``AnonymousCredentials``, and ``compute_engine.Credentials``
        whose universe domain is not yet cached in memory (avoiding synchronous
        Metadata Server HTTP requests during client initialization).

        Args:
            client_universe (str): Resolved universe domain of the client.
            credentials (Optional[Union[google.auth.credentials.Credentials, google.auth.aio.credentials.Credentials]]):
                Resolved credentials bound to the client, or ``None`` (in which case
                validation is skipped).

        Raises:
            UniverseMismatchError: If ``credentials`` has an in-memory universe
                domain configured for a different universe than ``client_universe``.
        """
        if credentials is None or isinstance(credentials, _ANONYMOUS_CREDENTIAL_TYPES):
            return
        if isinstance(
            credentials, google.auth.compute_engine.Credentials
        ) and not getattr(credentials, "_universe_domain_cached", False):
            return
        google.api_core.universe.compare_domains(client_universe, credentials)


_GOOGLE_AUTH_CREDENTIALS_HELP = (
    "This library only supports credentials from google-auth-library-python. "
    "See https://google-auth.readthedocs.io/en/latest/ "
    "for help on authentication with this library."
)

# Default timeout for auth requests.
_CREDENTIALS_REFRESH_TIMEOUT = 300


class _ClientFactoryMixin(object):
    """Mixin to allow factories that create credentials.

    .. note::

        This class is virtual.
    """

    _SET_PROJECT = False

    @classmethod
    def from_service_account_info(cls, info, *args, **kwargs):
        """Factory to retrieve JSON credentials while creating client.

        :type info: dict
        :param info:
            The JSON object with a private key and other credentials
            information (downloaded from the Google APIs console).

        :type args: tuple
        :param args: Remaining positional arguments to pass to constructor.

        :param kwargs: Remaining keyword arguments to pass to constructor.

        :rtype: :class:`_ClientFactoryMixin`
        :returns: The client created with the retrieved JSON credentials.
        :raises TypeError: if there is a conflict with the kwargs
                 and the credentials created by the factory.
        """
        if "credentials" in kwargs:
            raise TypeError("credentials must not be in keyword arguments")

        credentials = service_account.Credentials.from_service_account_info(info)
        if cls._SET_PROJECT:
            if "project" not in kwargs:
                kwargs["project"] = info.get("project_id")

        kwargs["credentials"] = credentials
        return cls(*args, **kwargs)

    @classmethod
    def from_service_account_json(cls, json_credentials_path, *args, **kwargs):
        """Factory to retrieve JSON credentials while creating client.

        :type json_credentials_path: str
        :param json_credentials_path: The path to a private key file (this file
                                      was given to you when you created the
                                      service account). This file must contain
                                      a JSON object with a private key and
                                      other credentials information (downloaded
                                      from the Google APIs console).

        :type args: tuple
        :param args: Remaining positional arguments to pass to constructor.

        :param kwargs: Remaining keyword arguments to pass to constructor.

        :rtype: :class:`_ClientFactoryMixin`
        :returns: The client created with the retrieved JSON credentials.
        :raises TypeError: if there is a conflict with the kwargs
                 and the credentials created by the factory.
        """
        with io.open(json_credentials_path, "r", encoding="utf-8") as json_fi:
            credentials_info = json.load(json_fi)

        return cls.from_service_account_info(credentials_info, *args, **kwargs)


class Client(_ClientFactoryMixin):
    """Client to bundle configuration needed for API requests.

    Stores ``credentials`` and an HTTP object so that subclasses
    can pass them along to a connection class.

    If no value is passed in for ``_http``, a :class:`requests.Session` object
    will be created and authorized with the ``credentials``. If not, the
    ``credentials`` and ``_http`` need not be related.

    Callers and subclasses may seek to use the private key from
    ``credentials`` to sign data.

    Args:
        credentials (google.auth.credentials.Credentials):
            (Optional) The OAuth2 Credentials to use for this client. If not
            passed (and if no ``_http`` object is passed), falls back to the
            default inferred from the environment.
        client_options (google.api_core.client_options.ClientOptions):
            (Optional) Custom options for the client.
        _http (requests.Session):
            (Optional) HTTP object to make requests. Can be any object that
            defines ``request()`` with the same interface as
            :meth:`requests.Session.request`. If not passed, an ``_http``
            object is created that is bound to the ``credentials`` for the
            current object.
            This parameter should be considered private, and could change in
            the future.

    Raises:
        google.auth.exceptions.DefaultCredentialsError:
            Raised if ``credentials`` is not specified and the library fails
            to acquire default credentials.
    """

    SCOPE: Union[Tuple[str, ...], None] = None
    """The scopes required for authenticating with a service.

    Needs to be set by subclasses.
    """

    def __init__(self, credentials=None, _http=None, client_options=None):
        # Respect subclasses (such as older google-cloud-storage releases) that
        # resolve and set self._universe_domain before calling super().__init__().
        if "_universe_domain" not in self.__dict__:
            self._universe_domain: Optional[str] = _resolve_client_universe(
                client_options
            )
        if isinstance(client_options, Mapping):
            client_options = google.api_core.client_options.from_dict(client_options)
        if client_options is None:
            client_options = google.api_core.client_options.ClientOptions()

        if credentials and client_options.credentials_file:
            raise google.api_core.exceptions.DuplicateCredentialArgs(
                "'credentials' and 'client_options.credentials_file' are mutually exclusive."
            )

        if (
            HAS_GOOGLE_AUTH_API_KEY
            and client_options.api_key
            and (credentials or client_options.credentials_file)
        ):
            raise google.api_core.exceptions.DuplicateCredentialArgs(
                "'client_options.api_key' is mutually exclusive with 'credentials' and 'client_options.credentials_file'."
            )

        if credentials and not isinstance(
            credentials, google.auth.credentials.Credentials
        ):
            raise ValueError(_GOOGLE_AUTH_CREDENTIALS_HELP)

        scopes = client_options.scopes or self.SCOPE

        # if no http is provided, credentials must exist
        if not _http and credentials is None:
            if client_options.credentials_file:
                credentials, _ = google.auth.load_credentials_from_file(
                    client_options.credentials_file, scopes=scopes
                )
            elif HAS_GOOGLE_AUTH_API_KEY and client_options.api_key is not None:
                credentials = google.auth.api_key.Credentials(client_options.api_key)
            else:
                credentials, _ = google.auth.default(scopes=scopes)

        self._credentials = google.auth.credentials.with_scopes_if_required(
            credentials, scopes=scopes
        )

        if client_options.quota_project_id:
            self._credentials = self._credentials.with_quota_project(
                client_options.quota_project_id
            )

        self._http_internal = _http
        self._client_cert_source = client_options.client_cert_source
        self._api_endpoint = client_options.api_endpoint

    @property
    def universe_domain(self) -> str:
        """Return the universe domain used by the client instance.

        :rtype: str
        :returns: The resolved universe domain string.
        """
        return self._universe_domain or google.api_core.universe.DEFAULT_UNIVERSE

    def __getstate__(self):
        """Explicitly state that clients are not pickleable."""
        raise PicklingError(
            "\n".join(
                [
                    "Pickling client objects is explicitly not supported.",
                    "Clients have non-trivial state that is local and unpickleable.",
                ]
            )
        )

    def _validate_universe_domain(self) -> bool:
        """Validate that resolved credentials match :attr:`universe_domain`.

        Runs automatically on lazy :attr:`_http` creation (skipped if a custom
        ``_http`` session is passed). Subclasses may call it in ``__init__``
        to fail fast.

        Returns:
            bool: ``True`` if credentials match or validation is exempted
            (``None``, ``AnonymousCredentials``, or uncached
            ``compute_engine.Credentials``).

        Raises:
            google.api_core.universe.UniverseMismatchError: If credentials are
                configured for a different universe than :attr:`universe_domain`.
        """
        _validate_credentials_universe(self.universe_domain, self._credentials)
        return True

    def _get_default_host(self) -> Optional[str]:
        """Extract the default service hostname from an attached connection."""
        connection = getattr(self, "_connection", None)
        template = getattr(connection, "DEFAULT_API_ENDPOINT_TEMPLATE", None)
        api_base_url: Any
        if (
            getattr(connection, "_custom_api_endpoint", False)
            and isinstance(template, str)
            and template
        ):
            api_base_url = template.format(
                universe_domain=self.universe_domain,
                UNIVERSE_DOMAIN=self.universe_domain,
            )
        else:
            api_base_url = getattr(connection, "API_BASE_URL", None)
        if not isinstance(api_base_url, str) or not api_base_url:
            return None
        try:
            parsed = urlsplit(
                api_base_url if "://" in api_base_url else f"//{api_base_url}"
            )
            return parsed.hostname
        except ValueError:
            return None

    @property
    def _http(self):
        """Getter for object used for HTTP transport.

        :rtype: :class:`~requests.Session`
        :returns: An HTTP object.
        """
        if self._http_internal is None:
            self._validate_universe_domain()
            session_kwargs = {"refresh_timeout": _CREDENTIALS_REFRESH_TIMEOUT}
            default_host = self._get_default_host()
            if default_host is not None:
                session_kwargs["default_host"] = default_host
            self._http_internal = google.auth.transport.requests.AuthorizedSession(
                self._credentials,
                **session_kwargs,
            )
            if (
                self.universe_domain.lower()
                == google.api_core.universe.DEFAULT_UNIVERSE
            ):
                self._http_internal.configure_mtls_channel(self._client_cert_source)
        return self._http_internal

    def close(self):
        """Clean up transport, if set.

        Suggested use:

        .. code-block:: python

           import contextlib

           with contextlib.closing(client):  # closes on exit
               do_something_with(client)
        """
        if self._http_internal is not None:
            self._http_internal.close()


class _ClientProjectMixin(object):
    """Mixin to allow setting the project on the client.

    :type project: str
    :param project:
        (Optional) the project which the client acts on behalf of. If not
        passed, falls back to the default inferred from the environment.

    :type credentials: :class:`google.auth.credentials.Credentials`
    :param credentials:
        (Optional) credentials used to discover a project, if not passed.

    :raises: :class:`EnvironmentError` if the project is neither passed in nor
             set on the credentials or in the environment. :class:`ValueError`
             if the project value is invalid.
    """

    def __init__(self, project=None, credentials=None):
        # This test duplicates the one from `google.auth.default`, but earlier,
        # for backward compatibility:  we want the environment variable to
        # override any project set on the credentials.  See:
        # https://github.com/googleapis/python-cloud-core/issues/27
        if project is None:
            project = os.getenv(
                environment_vars.PROJECT,
                os.getenv(environment_vars.LEGACY_PROJECT),
            )

        # Project set on explicit credentials overrides discovery from
        # SDK / GAE / GCE.
        if project is None and credentials is not None:
            project = getattr(credentials, "project_id", None)

        if project is None:
            project = self._determine_default(project)

        if project is None:
            raise EnvironmentError(
                "Project was not passed and could not be "
                "determined from the environment."
            )

        if isinstance(project, bytes):
            project = project.decode("utf-8")

        if not isinstance(project, str):
            raise ValueError("Project must be a string.")

        self.project = project

    @staticmethod
    def _determine_default(project):
        """Helper:  use default project detection."""
        return _determine_default_project(project)


class ClientWithProject(Client, _ClientProjectMixin):
    """Client that also stores a project.

    :type project: str
    :param project: the project which the client acts on behalf of. If not
                    passed falls back to the default inferred from the
                    environment.

    :type credentials: :class:`~google.auth.credentials.Credentials`
    :param credentials: (Optional) The OAuth2 Credentials to use for this
                        client. If not passed (and if no ``_http`` object is
                        passed), falls back to the default inferred from the
                        environment.

    :type _http: :class:`~requests.Session`
    :param _http: (Optional) HTTP object to make requests. Can be any object
                  that defines ``request()`` with the same interface as
                  :meth:`~requests.Session.request`. If not passed, an
                  ``_http`` object is created that is bound to the
                  ``credentials`` for the current object.
                  This parameter should be considered private, and could
                  change in the future.

    :raises: :class:`ValueError` if the project is neither passed in nor
             set in the environment.
    """

    _SET_PROJECT = True  # Used by from_service_account_json()

    def __init__(self, project=None, credentials=None, client_options=None, _http=None):
        _ClientProjectMixin.__init__(self, project=project, credentials=credentials)
        Client.__init__(
            self, credentials=credentials, client_options=client_options, _http=_http
        )
