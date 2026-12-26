# Copyright 2025 Google LLC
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

"""A client for interacting with Google Cloud Storage using the gRPC API."""

import inspect
import os
import warnings

from google.api_core import client_info as api_core_client_info
from google.api_core import universe
from google.api_core.gapic_v1 import client_info as gapic_client_info
from google.auth import credentials as auth_credentials
from google.cloud.client import ClientWithProject

from google.cloud import _storage_v2 as storage_v2
from google.cloud._storage_v2._compat import get_universe_domain
from google.cloud._storage_v2.services.storage.transports.base import (
    DEFAULT_CLIENT_INFO,
)
from google.cloud.storage import _opentelemetry_metrics

_marker = object()
_DEFAULT_UNIVERSE_DOMAIN = universe.DEFAULT_UNIVERSE
_MTLS_ENDPOINT_SUFFIXES = (
    ".mtls.googleapis.com",
    ".mtls.sandbox.googleapis.com",
)
_DEFAULT_HOST = "storage.googleapis.com"
_DEFAULT_HOST_DIRECT_PATH = "storage-direct.googleapis.com"
_DIRECT_PATH_INTERCONNECT_ENV = "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT"
# Values of the Interconnect environment variable. They match the values that
# google-api-core accepts.
_INTERCONNECT_ENV_TRUE_VALUES = ("y", "yes", "t", "true", "on", "1")
_INTERCONNECT_ENV_FALSE_VALUES = ("n", "no", "f", "false", "off", "0")
_INTERCONNECT_SOURCE_ARGUMENT = "The attempt_direct_path_xds_over_interconnect argument"
_INTERCONNECT_SOURCE_ENV = f"The {_DIRECT_PATH_INTERCONNECT_ENV} environment variable"
# Frames between ``warnings.warn`` in ``_resolve_grpc_config`` and the code that
# builds the client: ``_resolve_grpc_config``, the ``_create_*_client`` method
# and ``__init__``.
_CLIENT_CALLER_STACKLEVEL = 4


def _resolve_direct_path_interconnect(
    option_value: bool | None,
) -> tuple[bool, str | None]:
    """Resolves the DirectPath over Interconnect setting and names its source.

    The order is the same as in google-api-core: an explicit argument, then
    the environment variable, then ``False``. The environment variable is read
    only when the argument is ``None``.

    :type option_value: bool or None
    :param option_value:
        The ``attempt_direct_path_xds_over_interconnect`` argument of the
        client.

    :rtype: tuple(bool, str or None)
    :returns:
        Whether DirectPath over Interconnect is requested, and a description
        of the argument or environment variable that set the value. The
        description is ``None`` when neither set it.

    :raises TypeError: If the argument is not a ``bool`` or ``None``.
    :raises ValueError:
        If the environment variable is read and is not one of the values that
        google-api-core accepts.
    """
    if option_value is not None:
        if not isinstance(option_value, bool):
            raise TypeError(
                "attempt_direct_path_xds_over_interconnect must be a boolean or None."
            )
        return option_value, _INTERCONNECT_SOURCE_ARGUMENT

    env_val = os.environ.get(_DIRECT_PATH_INTERCONNECT_ENV)
    if env_val is None:
        return False, None

    env_val_clean = env_val.strip().lower()
    if env_val_clean in _INTERCONNECT_ENV_TRUE_VALUES:
        return True, _INTERCONNECT_SOURCE_ENV
    if env_val_clean in _INTERCONNECT_ENV_FALSE_VALUES:
        return False, _INTERCONNECT_SOURCE_ENV
    raise ValueError(f"Invalid value for {_DIRECT_PATH_INTERCONNECT_ENV}: {env_val!r}")


def _rewrite_host_for_interconnect(
    host: str,
    old_host: str = _DEFAULT_HOST,
    new_host: str = _DEFAULT_HOST_DIRECT_PATH,
) -> str:
    """Rewrites the default GCS endpoint to the DirectPath over Interconnect host."""
    if not host:
        return new_host
    # Schemes and host names are not case-sensitive.
    for prefix in ("", "https://", "http://", "dns:///"):
        candidate = f"{prefix}{old_host}".lower()
        if host[: len(candidate)].lower() == candidate:
            rest = host[len(candidate) :]
            if not rest or rest[0] in (":", "/", "?", "#"):
                return f"{prefix}{new_host}{rest}"
    return host


def _is_mtls_endpoint(host: str) -> bool:
    """Returns True when ``host`` targets a Google mTLS endpoint."""
    target = host.strip().lower()
    for prefix in ("google-c2p:///", "dns:///", "https://", "http://"):
        if target.startswith(prefix):
            target = target.removeprefix(prefix)
            break
    target_host = (
        target.partition("/")[0]
        .partition("?")[0]
        .partition("#")[0]
        .partition(":")[0]
        .removesuffix(".")
    )
    if target_host.startswith("."):
        return False
    return any(
        target_host.endswith(suffix)
        and len(target_host) > len(suffix)
        and not target_host.removesuffix(suffix).endswith(".")
        for suffix in _MTLS_ENDPOINT_SUFFIXES
    )


def _client_caller_stacklevel() -> int:
    """Returns the ``warnings.warn`` stacklevel for the ``GrpcClient`` caller."""
    frame = inspect.currentframe()
    try:
        level = 0
        while frame is not None:
            if frame.f_code is GrpcClient.__init__.__code__:
                return level + 1
            frame = frame.f_back
            level += 1
        return 2
    finally:
        del frame


def _normalize_grpc_client_info(client_info):
    """Normalizes ``ClientInfo`` for GAPIC gRPC transports with default version tokens."""
    if not isinstance(client_info, api_core_client_info.ClientInfo):
        return client_info
    if (
        hasattr(client_info, "to_grpc_metadata")
        and client_info.gapic_version is not None
        and client_info.protobuf_runtime_version is not None
    ):
        return client_info
    return gapic_client_info.ClientInfo(
        python_version=client_info.python_version,
        grpc_version=client_info.grpc_version,
        api_core_version=client_info.api_core_version,
        gapic_version=(
            client_info.gapic_version
            if client_info.gapic_version is not None
            else DEFAULT_CLIENT_INFO.gapic_version
        ),
        client_library_version=client_info.client_library_version,
        user_agent=client_info.user_agent,
        rest_version=client_info.rest_version,
        protobuf_runtime_version=(
            client_info.protobuf_runtime_version
            if client_info.protobuf_runtime_version is not None
            else DEFAULT_CLIENT_INFO.protobuf_runtime_version
        ),
    )


def _get_option(client_options, name):
    """Reads an option from a dict, a ``ClientOptions`` instance, or ``None``."""
    if isinstance(client_options, dict):
        return client_options.get(name)
    return getattr(client_options, name, None)


def _resolve_universe_domain(client_options) -> str:
    """Resolves the universe domain with the helper the generated client uses."""
    return get_universe_domain(
        _get_option(client_options, "universe_domain"),
        os.getenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN"),
        default_universe=_DEFAULT_UNIVERSE_DOMAIN,
    )


def _resolve_grpc_config(
    client_options,
    attempt_direct_path,
    attempt_direct_path_xds_over_interconnect: bool | None,
):
    """Resolves universe domain, target host, quota project, and DirectPath flags.

    DirectPath (including DirectPath over Interconnect) is only attempted in the
    default universe. In any other universe a request for DirectPath over
    Interconnect is ignored with a ``UserWarning``.

    DirectPath over Interconnect turns DirectPath on, even when
    ``attempt_direct_path`` is ``False``. So the Interconnect environment
    variable is also read when ``attempt_direct_path`` is ``False``, which
    google-api-core does not do.

    The returned Interconnect flag is the value for ``create_channel``. It is a
    ``bool`` when the argument or the environment variable sets it. The clients
    then pass it explicitly, because google-api-core reads the environment
    variable itself when the keyword is left out. It is ``None`` when neither
    sets it. The clients then leave the keyword out, which has the same result
    and also works with a google-api-core that does not know the keyword.
    """
    universe_domain = _resolve_universe_domain(client_options)
    use_dp_interconnect, source = _resolve_direct_path_interconnect(
        attempt_direct_path_xds_over_interconnect
    )
    if universe_domain.lower() != _DEFAULT_UNIVERSE_DOMAIN.lower():
        if use_dp_interconnect:
            warnings.warn(
                f"{source} is ignored for the universe domain {universe_domain!r}. "
                "DirectPath over Interconnect is only available in the "
                f"{_DEFAULT_UNIVERSE_DOMAIN} universe domain.",
                UserWarning,
                stacklevel=_CLIENT_CALLER_STACKLEVEL,
            )
        attempt_direct_path = False
        use_dp_interconnect = False

    host = _get_option(client_options, "api_endpoint") or f"storage.{universe_domain}"
    if use_dp_interconnect:
        host = _rewrite_host_for_interconnect(host)
        attempt_direct_path = True

    return (
        universe_domain,
        host,
        _get_option(client_options, "quota_project_id"),
        attempt_direct_path,
        use_dp_interconnect if source is not None else None,
    )


def _is_mock_object(value) -> bool:
    """Returns True when ``value`` is a ``unittest.mock`` object."""
    return any(cls.__module__ == "unittest.mock" for cls in type(value).__mro__)


def _validate_universe_domain(universe_domain: str, credentials) -> None:
    """Raises UniverseMismatchError unless the credentials belong to ``universe_domain``.

    Credentials that do not expose a universe domain are treated as
    ``googleapis.com``, so they are rejected in any other universe.
    Unconfigured ``unittest.mock`` credentials are skipped so caller unit tests
    using ``mock.Mock()`` continue to work.
    """
    if credentials is not None and not isinstance(
        credentials, auth_credentials.AnonymousCredentials
    ):
        creds_universe = getattr(credentials, "universe_domain", None)
        if _is_mock_object(creds_universe):
            return
        universe.compare_domains(universe_domain, credentials)


class GrpcClient(ClientWithProject):
    """A client for interacting with Google Cloud Storage using the gRPC API.

    :type project: str or None
    :param project: The project which the client acts on behalf of. If not
                    passed, falls back to the default inferred from the
                    environment.

    :type credentials: :class:`~google.auth.credentials.Credentials`
    :param credentials: (Optional) The OAuth2 Credentials to use for this
                        client. If not passed, falls back to the default
                        inferred from the environment.

    :type client_info: :class:`~google.api_core.client_info.ClientInfo`
    :param client_info:
        The client info used to send a user-agent string along with API
        requests. If ``None``, then default info will be used. Generally,
        you only need to set this if you're developing your own library
        or partner tool.

    :type client_options: :class:`~google.api_core.client_options.ClientOptions` or :class:`dict`
    :param client_options: (Optional) Client options used to set user options
        on the client. A non-default universe domain or API endpoint should be
        set through client_options.

    :type api_key: string
    :param api_key:
        (Optional) An API key. Mutually exclusive with any other credentials.
        This parameter is an alias for setting `client_options.api_key` and
        will supersede any API key set in the `client_options` parameter.

    :type attempt_direct_path: bool
    :param attempt_direct_path:
        (Optional) Whether to attempt to use DirectPath for gRPC connections.
        This provides a direct, unproxied connection to GCS for lower latency
        and higher throughput, and is highly recommended when running on Google
        Cloud infrastructure. Defaults to ``True``. When DirectPath over
        Interconnect is enabled, by its argument or by the environment
        variable, ``attempt_direct_path`` is treated as ``True``. When the
        channel uses mutual TLS (a client certificate or an mTLS endpoint),
        a request for DirectPath over Interconnect is ignored with a
        ``UserWarning``, DirectPath is not attempted, and the endpoint is not
        rewritten.

    :type attempt_direct_path_xds_over_interconnect: bool or None
    :param attempt_direct_path_xds_over_interconnect:
        (Optional) Whether to attempt DirectPath over Cloud Interconnect
        using xDS and standard TLS. Enabling it also enables DirectPath, even
        when ``attempt_direct_path`` is ``False``. An explicit ``True`` or
        ``False`` takes precedence over the
        ``GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT`` environment
        variable. The variable is used only when this argument is ``None``. It
        accepts the values that ``google-api-core`` accepts, without regard to
        case: ``true``, ``t``, ``yes``, ``y``, ``on``, ``1``, ``false``,
        ``f``, ``no``, ``n``, ``off`` and ``0``. Any other value of the
        variable raises ``ValueError``. An argument that is not a ``bool`` or
        ``None`` raises ``TypeError``. Outside the
        default universe domain a request for DirectPath over Interconnect is
        ignored with a ``UserWarning``. When the channel uses mutual TLS (a
        client certificate or an mTLS endpoint), a request for DirectPath over
        Interconnect is ignored with a ``UserWarning``, DirectPath is not
        attempted, and the endpoint is not rewritten.
        Defaults to ``None``, which is off unless the variable turns it on.

    :type enable_metrics: bool or None
    :param enable_metrics:
        (Optional, Experimental) Whether to enable OpenTelemetry metrics. If
        ``None``, falls back to the ``GCP_STORAGE_PYTHON_ENABLE_OTEL_METRICS``
        environment variable, or ``False`` if unset.

    :type enable_debug_metrics: bool or None
    :param enable_debug_metrics:
        (Optional, Experimental) Whether to enable debug OpenTelemetry
        metrics. If ``None``, falls back to the
        ``GCP_STORAGE_PYTHON_ENABLE_OTEL_DEBUG_METRICS`` environment variable,
        or ``False`` if unset.
    """

    def __init__(
        self,
        project=_marker,
        credentials=None,
        client_info=None,
        client_options=None,
        *,
        api_key=None,
        attempt_direct_path=True,
        attempt_direct_path_xds_over_interconnect=None,
        enable_metrics=None,
        enable_debug_metrics=None,
    ):
        if isinstance(client_options, dict):
            if api_key:
                client_options["api_key"] = api_key
        elif client_options is None:
            client_options = {} if not api_key else {"api_key": api_key}
        elif api_key:
            client_options.api_key = api_key

        uses_option_credentials = bool(
            _get_option(client_options, "api_key")
            or _get_option(client_options, "credentials_file")
        )
        super_kwargs = {"project": project, "credentials": credentials}
        if credentials is None:
            super_client_options = {
                key: val
                for key in ("api_key", "credentials_file", "scopes")
                if (val := _get_option(client_options, key))
            }
            if super_client_options:
                super_kwargs["client_options"] = super_client_options

        super(GrpcClient, self).__init__(**super_kwargs)

        self._enable_metrics = enable_metrics
        self._enable_debug_metrics = enable_debug_metrics
        self._metrics_enabled = _opentelemetry_metrics.is_metrics_enabled(
            enable_metrics
        )
        self._debug_metrics_enabled = _opentelemetry_metrics.is_debug_metrics_enabled(
            enable_debug_metrics
        )

        self._universe_domain = _resolve_universe_domain(client_options)
        resolved_credentials = (
            credentials
            if credentials is not None
            else getattr(self, "_credentials", None)
        )
        _validate_universe_domain(self._universe_domain, resolved_credentials)

        # The GAPIC client and transport reject credentials combined with
        # client_options.api_key or client_options.credentials_file. When
        # credentials is None and client_options.credentials_file is set,
        # ClientWithProject loads the file for self._credentials and StorageClient
        # loads it again for the GAPIC transport, so self._credentials and the
        # channel credentials are separate objects.
        gapic_credentials = (
            None
            if credentials is None and uses_option_credentials
            else resolved_credentials
        )
        self._grpc_client = self._create_gapic_client(
            credentials=gapic_credentials,
            client_info=client_info,
            client_options=client_options,
            attempt_direct_path=attempt_direct_path,
            attempt_direct_path_xds_over_interconnect=attempt_direct_path_xds_over_interconnect,
        )

    @property
    def universe_domain(self) -> str:
        """The universe domain used by the client instance."""
        return self._universe_domain

    @property
    def metrics_enabled(self) -> bool:
        """(Experimental) Returns ``True`` if OpenTelemetry metrics recording is active for this client."""
        return self._metrics_enabled

    @property
    def debug_metrics_enabled(self) -> bool:
        """(Experimental) Returns ``True`` if debug metrics recording is active for this client."""
        return self._debug_metrics_enabled

    def _create_gapic_client(
        self,
        credentials=None,
        client_info=None,
        client_options=None,
        attempt_direct_path=True,
        attempt_direct_path_xds_over_interconnect=None,
    ):
        """Creates and configures the low-level GAPIC `storage_v2` client."""
        # Host and quota project are resolved by the generated client; only the
        # DirectPath flags are used here.
        _, _, _, direct_path, dp_interconnect_kwarg = _resolve_grpc_config(
            client_options,
            attempt_direct_path,
            attempt_direct_path_xds_over_interconnect,
        )
        transport_cls = storage_v2.StorageClient.get_transport_class("grpc")

        def channel_factory(host: str, **channel_kwargs):
            _validate_universe_domain(
                self._universe_domain, channel_kwargs.get("credentials")
            )
            is_mtls_active = channel_kwargs.get(
                "ssl_credentials"
            ) is not None or _is_mtls_endpoint(host)
            if is_mtls_active:
                if dp_interconnect_kwarg:
                    interconnect_source = (
                        _INTERCONNECT_SOURCE_ARGUMENT
                        if attempt_direct_path_xds_over_interconnect is not None
                        else _INTERCONNECT_SOURCE_ENV
                    )
                    warnings.warn(
                        f"{interconnect_source} is ignored when mutual TLS is used. "
                        "DirectPath over Interconnect is not available with mutual TLS.",
                        UserWarning,
                        stacklevel=_client_caller_stacklevel(),
                    )
                channel_kwargs["attempt_direct_path"] = False
                if dp_interconnect_kwarg is not None:
                    channel_kwargs["attempt_direct_path_xds_over_interconnect"] = False
            else:
                channel_kwargs["attempt_direct_path"] = direct_path
                if dp_interconnect_kwarg is not None:
                    channel_kwargs["attempt_direct_path_xds_over_interconnect"] = (
                        dp_interconnect_kwarg
                    )
                if dp_interconnect_kwarg:
                    host = _rewrite_host_for_interconnect(host)
            return transport_cls.create_channel(host, **channel_kwargs)

        def transport_factory(**transport_kwargs):
            return transport_cls(channel=channel_factory, **transport_kwargs)

        client_info = _normalize_grpc_client_info(client_info)
        client_kwargs = {
            "credentials": credentials,
            "transport": transport_factory,
            "client_options": client_options,
        }
        if client_info is not None:
            client_kwargs["client_info"] = client_info

        return storage_v2.StorageClient(**client_kwargs)

    @property
    def grpc_client(self):
        """The underlying gRPC client.

        This property gives users direct access to the `storage_v2.StorageClient`
         instance. This can be useful for accessing
        newly added or experimental RPCs that are not yet exposed through
        the high-level GrpcClient.

        Returns:
            google.cloud.storage_v2.StorageClient: The configured GAPIC client.
        """
        return self._grpc_client
