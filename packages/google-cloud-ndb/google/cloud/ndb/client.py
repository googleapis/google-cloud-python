# Copyright 2018 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""A client for NDB which manages credentials, project, namespace, and database."""

import contextlib
import os
from collections.abc import Mapping
from typing import Any

import google.api_core.client_options
import grpc
import requests
from google.api_core import universe
from google.api_core.gapic_v1 import client_info
from google.auth import compute_engine
from google.auth import credentials as auth_credentials
from google.cloud.datastore_v1.services.datastore.transports import (
    grpc as datastore_grpc,
)

from google.cloud import _helpers, environment_vars
from google.cloud import client as google_client
from google.cloud.ndb import __version__
from google.cloud.ndb import context as context_module
from google.cloud.ndb import key as key_module

try:
    # google.auth.aio was added in google-auth 2.28.0; older supported versions
    # only provide synchronous AnonymousCredentials.
    from google.auth.aio import credentials as _aio_credentials

    _ANONYMOUS_CREDENTIAL_TYPES: tuple[type, ...] = (
        auth_credentials.AnonymousCredentials,
        _aio_credentials.AnonymousCredentials,
    )
except ImportError:  # pragma: NO COVER
    _ANONYMOUS_CREDENTIAL_TYPES = (auth_credentials.AnonymousCredentials,)

_CLIENT_INFO = client_info.ClientInfo(
    user_agent="google-cloud-ndb/{}".format(__version__)
)

DATASTORE_API_HOST = "datastore.googleapis.com"


# TODO(universe-domain): Replace with
# google.api_core.universe.resolve_client_universe once
# testing/constraints-3.10.txt exceeds google-api-core 2.44.0.
def _resolve_client_universe(client_options=None):
    """Resolve a client's universe domain from ``client_options`` or the environment."""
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
    return universe.determine_domain(
        options_universe,
        os.getenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN"),
    ).strip()


# TODO(universe-domain): Replace with
# google.api_core.universe.validate_credentials_universe once
# testing/constraints-3.10.txt exceeds google-api-core 2.44.0.
def _validate_credentials_universe(
    client_universe: str | None,
    credentials: Any,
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
        client_universe: Resolved universe domain of the client, or ``None``
            (in which case validation is skipped).
        credentials: Resolved credentials bound to the client, or ``None`` (in
            which case validation is skipped).

    Raises:
        google.api_core.universe.UniverseMismatchError: If ``credentials`` has
            an in-memory universe domain configured for a different universe
            than ``client_universe``.
    """
    if (
        not client_universe
        or credentials is None
        or isinstance(credentials, _ANONYMOUS_CREDENTIAL_TYPES)
    ):
        return
    if isinstance(credentials, compute_engine.Credentials) and not getattr(
        credentials, "_universe_domain_cached", False
    ):
        return
    universe.compare_domains(client_universe, credentials)


def _get_gcd_project():
    """Gets the GCD application ID if it can be inferred."""
    return os.getenv(environment_vars.GCD_DATASET)


def _determine_default_project(project=None):
    """Determine default project explicitly or implicitly as fall-back.

        In implicit case, supports four environments. In order of precedence, the
        implicit environments are:

        * DATASTORE_DATASET environment variable (for ``gcd`` / emulator testing)
        * GOOGLE_CLOUD_PROJECT environment variable
        * Google App Engine application ID
        * Google Compute Engine project ID (from metadata server)
    _
        Arguments:
            project (Optional[str]): The project to use as default.

        Returns:
            Union([str, None]): Default project if it can be determined.
    """
    if project is None:
        project = _get_gcd_project()

    if project is None:
        project = _helpers._determine_default_project(project=project)

    return project


class Client(google_client.ClientWithProject):
    """An NDB client.

    The NDB client must be created in order to use NDB, and any use of NDB must
    be within the context of a call to :meth:`context`.

    The Datastore Emulator is used for the client if and only if the
    DATASTORE_EMULATOR_HOST environment variable is set.

    Arguments:
        project (Optional[str]): The project to pass to proxied API methods. If
            not passed, falls back to the default inferred from the
            environment.
        namespace (Optional[str]): Namespace to pass to proxied API methods.
        credentials (Optional[:class:`~google.auth.credentials.Credentials`]):
            The OAuth2 Credentials to use for this client. If not passed, falls
            back to the default inferred from the environment.
        client_options (Optional[:class:`~google.api_core.client_options.ClientOptions` or :class:`dict`])
            Client options used to set user options on the client.
            API Endpoint should be set through client_options.
        database (Optional[str]): Database to access. Defaults to the (default) database.
    """

    SCOPE = ("https://www.googleapis.com/auth/datastore",)
    """The scopes required for authenticating as a Cloud Datastore consumer."""

    def __init__(
        self,
        project=None,
        namespace=None,
        credentials=None,
        client_options=None,
        database=None,
    ):
        self.namespace = namespace
        self.client_info = _CLIENT_INFO
        self._client_options = client_options
        self.database = database

        # Use insecure connection when using Datastore Emulator, otherwise
        # use secure connection
        emulator_host = os.environ.get(environment_vars.GCD_HOST)
        emulator = bool(emulator_host)
        self.secure = not emulator

        if isinstance(client_options, Mapping):
            client_options = google.api_core.client_options.from_dict(client_options)

        universe_domain = _resolve_client_universe(client_options)
        self._universe_domain = universe_domain

        # Use Datastore API host from client_options if provided, otherwise
        # template using the resolved universe_domain.
        api_endpoint = f"datastore.{universe_domain}"
        if client_options is not None and client_options.api_endpoint:
            api_endpoint = client_options.api_endpoint

        self.host = emulator_host or api_endpoint

        if emulator:
            # When using the emulator, in theory, the client shouldn't need to
            # call home to authenticate, as you don't need to authenticate to
            # use the local emulator. Unfortunately, the client calls home to
            # authenticate anyway, unless you pass ``requests.Session`` to
            # ``_http`` which seems to be the preferred work around.
            super(Client, self).__init__(
                project=project,
                credentials=credentials,
                client_options=client_options,
                _http=requests.Session,
            )
        else:
            super(Client, self).__init__(
                project=project, credentials=credentials, client_options=client_options
            )

        if emulator:
            channel = grpc.insecure_channel(
                self.host,
                options=[
                    # Default options provided in DatastoreGrpcTransport, but not when we override the channel.
                    ("grpc.max_send_message_length", -1),
                    ("grpc.max_receive_message_length", -1),
                ],
            )
        else:
            _validate_credentials_universe(self._universe_domain, self._credentials)
            user_agent = self.client_info.to_user_agent()
            channel = _helpers.make_secure_channel(
                self._credentials, user_agent, self.host
            )
        self.stub = datastore_grpc.DatastoreGrpcTransport(
            host=self.host,
            credentials=credentials,
            client_info=self.client_info,
            channel=channel,
        )

    @contextlib.contextmanager
    def context(
        self,
        namespace=key_module.UNDEFINED,
        cache_policy=None,
        global_cache=None,
        global_cache_policy=None,
        global_cache_timeout_policy=None,
        legacy_data=True,
    ):
        """Establish a context for a set of NDB calls.

        This method provides a context manager which establishes the runtime
        state for using NDB.

        For example:

        .. code-block:: python

            from google.cloud import ndb

            client = ndb.Client()
            with client.context():
                # Use NDB for some stuff
                pass

        Use of a context is required--NDB can only be used inside a running
        context. The context is used to manage the connection to Google Cloud
        Datastore, an event loop for asynchronous API calls, runtime caching
        policy, and other essential runtime state.

        Code within an asynchronous context should be single threaded.
        Internally, a :class:`threading.local` instance is used to track the
        current event loop.

        In a web application, it is recommended that a single context be used
        per HTTP request. This can typically be accomplished in a middleware
        layer.

        Arguments:
            cache_policy (Optional[Callable[[key.Key], bool]]): The
                cache policy to use in this context. See:
                :meth:`~google.cloud.ndb.context.Context.set_cache_policy`.
            global_cache (Optional[global_cache.GlobalCache]):
                The global cache for this context. See:
                :class:`~google.cloud.ndb.global_cache.GlobalCache`.
            global_cache_policy (Optional[Callable[[key.Key], bool]]): The
                global cache policy to use in this context. See:
                :meth:`~google.cloud.ndb.context.Context.set_global_cache_policy`.
            global_cache_timeout_policy (Optional[Callable[[key.Key], int]]):
                The global cache timeout to use in this context. See:
                :meth:`~google.cloud.ndb.context.Context.set_global_cache_timeout_policy`.
            legacy_data (bool): Set to ``True`` (the default) to write data in
                a way that can be read by the legacy version of NDB.
        """
        context = context_module.get_context(False)
        if context is not None:
            raise RuntimeError("Context is already created for this thread.")

        context = context_module.Context(
            self,
            namespace=namespace,
            cache_policy=cache_policy,
            global_cache=global_cache,
            global_cache_policy=global_cache_policy,
            global_cache_timeout_policy=global_cache_timeout_policy,
            legacy_data=legacy_data,
        )
        with context.use():
            yield context

            # Finish up any work left to do on the event loop
            context.eventloop.run()

    @property
    def universe_domain(self):
        """The universe domain used by the client."""
        return self._universe_domain

    @property
    def _http(self):
        """Getter for object used for HTTP transport.

        Raises:
            NotImplementedError: Always, HTTP transport is not supported.
        """
        raise NotImplementedError("HTTP transport is not supported.")

    @staticmethod
    def _determine_default(project):
        """Helper:  override default project detection."""
        return _determine_default_project(project)
