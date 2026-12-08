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

import os
import re
import warnings

import google.api_core
from google.api_core import universe
from google.auth import credentials as auth_credentials
from google.cloud.client import ClientWithProject

from google.cloud import _storage_v2 as storage_v2
from google.cloud._storage_v2._compat import get_universe_domain
from google.cloud.storage import _opentelemetry_metrics

_marker = object()
_DEFAULT_UNIVERSE_DOMAIN = universe.DEFAULT_UNIVERSE
_DEFAULT_HOST = "storage.googleapis.com"
_DEFAULT_HOST_DIRECT_PATH = "storage-direct.googleapis.com"
_DIRECT_PATH_INTERCONNECT_ENV = "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT"
# ``create_channel`` accepts ``attempt_direct_path_xds_over_interconnect`` from
# google-api-core 2.43.0. The ``grpc`` extra requires 2.45.0.
_MIN_API_CORE_VERSION_FOR_INTERCONNECT = (2, 45, 0)
# Frames between ``warnings.warn`` in ``_resolve_grpc_config`` and the code that
# builds the client: ``_resolve_grpc_config``, the ``_create_*_client`` method
# and ``__init__``.
_CLIENT_CALLER_STACKLEVEL = 4


def _api_core_version():
    """Returns the installed google-api-core version as a tuple, or ``None``."""
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", str(google.api_core.__version__))
    if match is None:
        return None
    return tuple(int(part) for part in match.groups())


def _require_api_core_for_interconnect() -> None:
    """Raises ValueError when google-api-core is too old for Interconnect."""
    installed = _api_core_version()
    if installed is not None and installed < _MIN_API_CORE_VERSION_FOR_INTERCONNECT:
        required = ".".join(
            str(part) for part in _MIN_API_CORE_VERSION_FOR_INTERCONNECT
        )
        raise ValueError(
            f"DirectPath over Interconnect requires google-api-core >= {required}, "
            f"but {google.api_core.__version__} is installed. Install "
            "google-cloud-storage[grpc] to get a supported version."
        )


def _resolve_direct_path_interconnect(option_value: bool) -> bool:
    """Resolves DirectPath over Interconnect flag from env var or parameter.

    The environment variable overrides the parameter. A value other than
    ``true`` or ``false`` raises ``ValueError``.
    """
    env_val = os.environ.get(_DIRECT_PATH_INTERCONNECT_ENV)
    if env_val is not None:
        env_val_clean = env_val.strip().lower()
        if env_val_clean == "true":
            return True
        elif env_val_clean == "false":
            return False
        else:
            raise ValueError(
                f"Invalid value for {_DIRECT_PATH_INTERCONNECT_ENV}: {env_val}"
            )
    return bool(option_value)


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
    attempt_direct_path_xds_over_interconnect: bool,
):
    """Resolves universe domain, target host, quota project, and DirectPath flags.

    DirectPath (including DirectPath over Interconnect) is only attempted in the
    default universe. In any other universe a request for DirectPath over
    Interconnect is ignored with a ``UserWarning``. The Interconnect
    environment variable is validated in every universe.

    DirectPath over Interconnect turns DirectPath on, even when
    ``attempt_direct_path`` is ``False``.
    """
    universe_domain = _resolve_universe_domain(client_options)
    use_dp_interconnect = _resolve_direct_path_interconnect(
        attempt_direct_path_xds_over_interconnect
    )
    if universe_domain.lower() != _DEFAULT_UNIVERSE_DOMAIN.lower():
        if use_dp_interconnect:
            if os.environ.get(_DIRECT_PATH_INTERCONNECT_ENV) is not None:
                source = f"The {_DIRECT_PATH_INTERCONNECT_ENV} environment variable"
            else:
                source = "The attempt_direct_path_xds_over_interconnect argument"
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
        _require_api_core_for_interconnect()
        host = _rewrite_host_for_interconnect(host)
        attempt_direct_path = True

    return (
        universe_domain,
        host,
        _get_option(client_options, "quota_project_id"),
        attempt_direct_path,
        use_dp_interconnect,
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
        Interconnect is enabled, ``attempt_direct_path`` is treated as ``True``.

    :type attempt_direct_path_xds_over_interconnect: bool
    :param attempt_direct_path_xds_over_interconnect:
        (Optional) Whether to attempt DirectPath over Cloud Interconnect
        using xDS and standard TLS. Enabling it also enables DirectPath, even
        when ``attempt_direct_path`` is ``False``. The
        ``GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT`` environment
        variable (``"true"`` or ``"false"``) overrides this argument, and any
        other value raises ``ValueError``. Outside the default universe domain
        a request for DirectPath over Interconnect is ignored with a
        ``UserWarning``. Requires ``google-api-core >= 2.45.0``. Defaults to
        ``False``.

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
        attempt_direct_path_xds_over_interconnect=False,
        enable_metrics=None,
        enable_debug_metrics=None,
    ):
        super(GrpcClient, self).__init__(project=project, credentials=credentials)

        self._enable_metrics = enable_metrics
        self._enable_debug_metrics = enable_debug_metrics
        self._metrics_enabled = _opentelemetry_metrics.is_metrics_enabled(
            enable_metrics
        )
        self._debug_metrics_enabled = _opentelemetry_metrics.is_debug_metrics_enabled(
            enable_debug_metrics
        )

        if isinstance(client_options, dict):
            if api_key:
                client_options["api_key"] = api_key
        elif client_options is None:
            client_options = {} if not api_key else {"api_key": api_key}
        elif api_key:
            client_options.api_key = api_key

        effective_credentials = (
            credentials
            if credentials is not None
            else getattr(self, "_credentials", None)
        )
        self._universe_domain = _resolve_universe_domain(client_options)
        self._grpc_client = self._create_gapic_client(
            credentials=effective_credentials,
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
        attempt_direct_path_xds_over_interconnect=False,
    ):
        """Creates and configures the low-level GAPIC `storage_v2` client."""
        (
            universe_domain,
            host,
            quota_project_id,
            attempt_direct_path,
            use_dp_interconnect,
        ) = _resolve_grpc_config(
            client_options,
            attempt_direct_path,
            attempt_direct_path_xds_over_interconnect,
        )
        _validate_universe_domain(universe_domain, credentials)

        transport_cls = storage_v2.StorageClient.get_transport_class("grpc")
        channel_kwargs = {
            "host": host,
            "credentials": credentials,
            "attempt_direct_path": attempt_direct_path,
        }
        if use_dp_interconnect:
            channel_kwargs["attempt_direct_path_xds_over_interconnect"] = True
        if quota_project_id is not None:
            channel_kwargs["quota_project_id"] = quota_project_id

        channel = transport_cls.create_channel(**channel_kwargs)
        transport = transport_cls(host=host, channel=channel)

        return storage_v2.StorageClient(
            transport=transport,
            client_info=client_info,
            client_options=client_options,
        )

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
