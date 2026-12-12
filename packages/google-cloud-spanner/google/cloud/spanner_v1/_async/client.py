# Copyright 2016 Google LLC All rights reserved.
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

"""Parent client for calling the Cloud Spanner API.

This is the base from which all interactions with the API occur.

In the hierarchy of API concepts

* a :class:`~google.cloud.spanner_v1.client.Client` owns an
  :class:`~google.cloud.spanner_v1.instance.Instance`
* a :class:`~google.cloud.spanner_v1.instance.Instance` owns a
  :class:`~google.cloud.spanner_v1.database.Database`
"""

__CROSS_SYNC_OUTPUT__ = "google.cloud.spanner_v1.client"
import copy
import logging
import os
import threading
import warnings
from typing import Optional

import google.api_core.client_options
import grpc
from google.api_core.gapic_v1 import client_info
from google.auth.credentials import AnonymousCredentials
from google.cloud.client import ClientWithProject

from google.cloud.aio._cross_sync import CrossSync  # noqa: F401
from google.cloud.spanner_admin_database_v1 import (
    DatabaseAdminAsyncClient as DatabaseAdminClient,
)

if CrossSync.is_async:
    from google.cloud.spanner_admin_database_v1.services.database_admin.transports.grpc_asyncio import (
        DatabaseAdminGrpcAsyncIOTransport as DatabaseAdminGrpcTransport,
    )
else:
    from google.cloud.spanner_admin_database_v1.services.database_admin.transports.grpc import (
        DatabaseAdminGrpcTransport,
    )

from google.cloud.spanner_admin_instance_v1 import (
    InstanceAdminAsyncClient as InstanceAdminClient,
)
from google.cloud.spanner_admin_instance_v1 import (
    ListInstanceConfigsRequest,
    ListInstancesRequest,
)

if CrossSync.is_async:
    from google.cloud.spanner_admin_instance_v1.services.instance_admin.transports.grpc_asyncio import (
        InstanceAdminGrpcAsyncIOTransport as InstanceAdminGrpcTransport,
    )
else:
    from google.cloud.spanner_admin_instance_v1.services.instance_admin.transports.grpc import (
        InstanceAdminGrpcTransport,
    )


from google.cloud.spanner_v1._async._database_dialect import _DatabaseDialectCache
from google.cloud.spanner_v1._async.instance import Instance
from google.cloud.spanner_v1._helpers import (
    AtomicCounter,
    _merge_query_options,
    _metadata_with_prefix,
    _validate_client_context,
)
from google.cloud.spanner_v1.gapic_version import __version__
from google.cloud.spanner_v1.metrics.constants import METRIC_EXPORT_INTERVAL_MS
from google.cloud.spanner_v1.metrics.metrics_exporter import (
    CloudMonitoringMetricsExporter,
)
from google.cloud.spanner_v1.metrics.spanner_metrics_tracer_factory import (
    SpannerMetricsTracerFactory,
    _extract_custom_meter_provider,
)
from google.cloud.spanner_v1.transaction import DefaultTransactionOptions
from google.cloud.spanner_v1.types.spanner import ExecuteSqlRequest

try:
    from opentelemetry import metrics
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader

    HAS_GOOGLE_CLOUD_MONITORING_INSTALLED = True
except ImportError:  # pragma: NO COVER
    HAS_GOOGLE_CLOUD_MONITORING_INSTALLED = False


_CLIENT_INFO = client_info.ClientInfo(client_library_version=__version__)

EMULATOR_ENV_VAR = "SPANNER_EMULATOR_HOST"
SPANNER_DISABLE_BUILTIN_METRICS_ENV_VAR = "SPANNER_DISABLE_BUILTIN_METRICS"
SPANNER_MONITORING_HOST_ENV_VAR = "SPANNER_MONITORING_HOST"
LOG_CLIENT_OPTIONS_ENV_VAR = "GOOGLE_CLOUD_SPANNER_ENABLE_LOG_CLIENT_OPTIONS"
_EMULATOR_HOST_HTTP_SCHEME = (
    "%s contains a http scheme. When used with a scheme it may cause gRPC's "
    "DNS resolver to endlessly attempt to resolve. %s is intended to be used "
    "without a scheme: ex %s=localhost:8080."
) % ((EMULATOR_ENV_VAR,) * 3)
SPANNER_ADMIN_SCOPE = "https://www.googleapis.com/auth/spanner.admin"
OPTIMIZER_VERSION_ENV_VAR = "SPANNER_OPTIMIZER_VERSION"
OPTIMIZER_STATISITCS_PACKAGE_ENV_VAR = "SPANNER_OPTIMIZER_STATISTICS_PACKAGE"


def _get_spanner_emulator_host():
    return os.getenv(EMULATOR_ENV_VAR)


def _get_spanner_optimizer_version():
    return os.getenv(OPTIMIZER_VERSION_ENV_VAR, "")


def _get_spanner_optimizer_statistics_package():
    return os.getenv(OPTIMIZER_STATISITCS_PACKAGE_ENV_VAR, "")


log = logging.getLogger(__name__)

_metrics_monitor_initialized = False
_metrics_monitor_lock = threading.Lock()


def _get_spanner_enable_builtin_metrics_env():
    return os.getenv(SPANNER_DISABLE_BUILTIN_METRICS_ENV_VAR) != "true"


def _get_spanner_monitoring_host_env():
    return os.getenv(SPANNER_MONITORING_HOST_ENV_VAR)


def _get_spanner_log_client_options_env():
    return os.getenv(LOG_CLIENT_OPTIONS_ENV_VAR, "false").lower() == "true"


def _initialize_metrics(project, credentials, emulator_host=None, client_options=None):
    """
    Initializes the Spanner built-in metrics.

    This function sets up the OpenTelemetry MeterProvider and the SpannerMetricsTracerFactory.
    It uses a lock to ensure that initialization happens only once.
    """
    global _metrics_monitor_initialized
    if not _metrics_monitor_initialized:
        with _metrics_monitor_lock:
            if not _metrics_monitor_initialized:
                meter_provider = metrics.NoOpMeterProvider()
                try:
                    if isinstance(client_options, dict):
                        client_options = google.api_core.client_options.from_dict(
                            client_options
                        )
                    monitoring_host = _get_spanner_monitoring_host_env()
                    # Skip metrics export when a custom Spanner api_endpoint is
                    # set unless SPANNER_MONITORING_HOST is explicitly provided.
                    has_custom_endpoint = bool(
                        getattr(client_options, "api_endpoint", None)
                    )
                    if (
                        not _get_spanner_emulator_host()
                        and not emulator_host
                        and not isinstance(credentials, AnonymousCredentials)
                        and (not has_custom_endpoint or monitoring_host)
                    ):
                        # Only forward universe_domain (and explicit monitoring host).
                        universe_domain = getattr(
                            client_options, "universe_domain", None
                        )
                        monitoring_options = (
                            google.api_core.client_options.ClientOptions(
                                api_endpoint=monitoring_host or None,
                                universe_domain=universe_domain,
                            )
                            if monitoring_host or universe_domain
                            else None
                        )
                        meter_provider = MeterProvider(
                            metric_readers=[
                                PeriodicExportingMetricReader(
                                    CloudMonitoringMetricsExporter(
                                        project_id=project,
                                        credentials=credentials,
                                        client_options=monitoring_options,
                                    ),
                                    export_interval_millis=METRIC_EXPORT_INTERVAL_MS,
                                ),
                            ]
                        )
                    metrics.set_meter_provider(meter_provider)
                    SpannerMetricsTracerFactory()
                    _metrics_monitor_initialized = True
                except Exception as e:
                    # log is already defined at module level
                    log.warning(
                        "Failed to initialize Spanner built-in metrics. Error: %s",
                        e,
                    )


class InstanceType:
    CLOUD = "cloud"
    OMNI = "omni"
    EMULATOR = "emulator"


@CrossSync.convert_class(
    docstring_format_vars={
        "experimental_api": (
            "\n\n    .. warning::\n        The Async API is currently experimental and subject to breaking changes. This comment will be removed once the API has stabilized.\n",
            "",
        )
    }
)
class Client(ClientWithProject):
    """{experimental_api}Client for interacting with Cloud Spanner API.

    .. note::

        Since the Cloud Spanner API requires the gRPC transport, no
        ``_http`` argument is accepted by this class.

    :type project: :class:`str` or :func:`unicode <unicode>`
    :param project: (Optional) The ID of the project which owns the
                    instances, tables and data. If not provided, will
                    attempt to determine from the environment.

    :type credentials:
        :class:`Credentials <google.auth.credentials.Credentials>` or
        :data:`NoneType <types.NoneType>`
    :param credentials: (Optional) The authorization credentials to attach to requests.
                        These credentials identify this application to the service.
                        If none are specified, the client will attempt to ascertain
                        the credentials from the environment.

    :type client_info: :class:`~google.api_core.gapic_v1.client_info.ClientInfo`
    :param client_info:
        (Optional) The client info used to send a user-agent string along with
        API requests. If ``None``, then default info will be used. Generally,
        you only need to set this if you're developing your own library or
        partner tool.

    :type client_options: :class:`~google.api_core.client_options.ClientOptions`
        or :class:`dict`
    :param client_options: (Optional) Client options used to set user options
        on the client. API Endpoint should be set through client_options.

    :type query_options:
        :class:`~google.cloud.spanner_v1.types.ExecuteSqlRequest.QueryOptions`
        or :class:`dict`
    :param query_options:
        (Optional) Query optimizer configuration to use for the given query.
        If a dict is provided, it must be of the same form as the protobuf
        message :class:`~google.cloud.spanner_v1.types.QueryOptions`

    :type route_to_leader_enabled: boolean
    :param route_to_leader_enabled:
        (Optional) Default True. Set route_to_leader_enabled as False to
        disable leader aware routing. Disabling leader aware routing would
        route all requests in RW/PDML transactions to the closest region.

    :type directed_read_options: :class:`~google.cloud.spanner_v1.DirectedReadOptions`
        or :class:`dict`
    :param directed_read_options: (Optional) Client options used to set the directed_read_options
            for all ReadRequests and ExecuteSqlRequests that indicates which replicas
            or regions should be used for non-transactional reads or queries.

    :type observability_options: dict (str -> any) or None
    :param observability_options: (Optional) the configuration to control
           tracing and metrics behavior.
           tracer_provider is the injected tracer provider.
           meter_provider is an optional OpenTelemetry MeterProvider used to
           export Spanner built-in metrics (sole sink on Spanner Omni or when
           default Cloud Monitoring is disabled; additive alongside default
           Cloud Monitoring on Cloud Spanner; disabled on Emulator).
           enable_extended_tracing: :type:boolean when set to true will allow for
           spans that issue SQL statements to be annotated with SQL.
           Default `True`, please set it to `False` to turn it off
           or you can use the environment variable `SPANNER_ENABLE_EXTENDED_TRACING=<boolean>`
           to control it.
           enable_end_to_end_tracing: :type:boolean when set to true will allow for spans from Spanner server side.
           Default `False`, please set it to `True` to turn it on
           or you can use the environment variable `SPANNER_ENABLE_END_TO_END_TRACING=<boolean>`
           to control it.

    :type default_transaction_options: :class:`~google.cloud.spanner_v1.DefaultTransactionOptions`
        or :class:`dict`
    :param default_transaction_options: (Optional) Default options to use for all transactions.

    :type experimental_host: str
    :param experimental_host: (Deprecated) Use `client_options` with `api_endpoint` and `instance_type="omni"` instead.

    :type instance_type: str
    :param instance_type: (Optional) The type of Spanner instance to connect to.
        Supported values are `"cloud"` or `"omni"`. Connecting to Spanner Omni requires setting instance_type="omni".

    :type disable_builtin_metrics: bool
    :param disable_builtin_metrics: (Optional) Default False. Set to True to disable
            the Spanner built-in metrics collection and exporting.

    :raises: :class:`ValueError <exceptions.ValueError>` if both ``read_only``
             and ``admin`` are :data:`True`
    """

    _instance_admin_api = None
    _database_admin_api = None
    _SET_PROJECT = True  # Used by from_service_account_json()

    SCOPE = (SPANNER_ADMIN_SCOPE,)
    """The scopes required for Google Cloud Spanner."""

    NTH_CLIENT = AtomicCounter()

    def __init__(
        self,
        project=None,
        credentials=None,
        client_info=_CLIENT_INFO,
        client_options=None,
        query_options=None,
        route_to_leader_enabled=True,
        directed_read_options=None,
        observability_options=None,
        default_transaction_options: Optional[DefaultTransactionOptions] = None,
        experimental_host=None,
        disable_builtin_metrics=False,
        client_context=None,
        use_plain_text=False,
        ca_certificate=None,
        client_certificate=None,
        client_key=None,
        instance_type=None,
        username=None,
        password=None,
    ):
        custom_meter_provider = _extract_custom_meter_provider(observability_options)
        env_emulator_host = _get_spanner_emulator_host()
        self._emulator_host = env_emulator_host
        self._use_plain_text = use_plain_text
        self._ca_certificate = ca_certificate
        self._client_certificate = client_certificate
        self._client_key = client_key

        if client_options and type(client_options) is dict:
            self._client_options = google.api_core.client_options.from_dict(
                client_options
            )
        else:
            self._client_options = client_options

        host_endpoint = None
        if experimental_host is not None:
            warnings.warn(
                "experimental_host is deprecated. Please use client_options with api_endpoint instead, along with instance_type='omni'.",
                DeprecationWarning,
                stacklevel=2,
            )
            instance_type = "omni"
            host_endpoint = experimental_host

        if instance_type is not None:
            instance_type = instance_type.lower()
            if instance_type not in ("cloud", "omni"):
                raise ValueError("instance_type must be one of 'cloud' or 'omni'")
        self._instance_type = instance_type

        if self._emulator_host:
            credentials = AnonymousCredentials()
        elif self._instance_type == "omni":
            if not host_endpoint:
                if self._client_options:
                    if hasattr(self._client_options, "api_endpoint"):
                        host_endpoint = self._client_options.api_endpoint
                    elif isinstance(self._client_options, dict):
                        host_endpoint = self._client_options.get("api_endpoint")

            if not host_endpoint:
                raise ValueError(
                    "Host must be set for connecting to Spanner Omni instances"
                )

            # For all spanner omni endpoints project is default
            project = "default"
            self._use_plain_text = use_plain_text
            self._ca_certificate = ca_certificate
            self._client_certificate = client_certificate
            self._client_key = client_key
            self._host = host_endpoint
            has_username = username is not None
            has_password = password is not None
            if has_username != has_password:
                raise ValueError(
                    "Both username and password must be specified for Omni authentication"
                )
            from google.cloud.spanner_v1.omni.credentials import (
                SpannerOmniCredentials,
            )

            if has_username and has_password:
                credentials = SpannerOmniCredentials(
                    username=username,
                    password=password,
                    target=host_endpoint,
                    use_plain_text=use_plain_text,
                    ca_certificate=ca_certificate,
                    client_certificate=client_certificate,
                    client_key=client_key,
                )
            elif not isinstance(credentials, SpannerOmniCredentials):
                credentials = AnonymousCredentials()
            disable_builtin_metrics = True
        elif isinstance(credentials, AnonymousCredentials):
            self._emulator_host = self._client_options.api_endpoint
        else:
            if username is not None or password is not None:
                raise ValueError(
                    "username and password can only be used when instance_type='omni'."
                )

        # NOTE: This API has no use for the _http argument, but sending it
        #       will have no impact since the _http() @property only lazily
        #       creates a working HTTP object.
        super(Client, self).__init__(
            project=project,
            credentials=credentials,
            client_options=client_options,
            _http=None,
        )
        self._client_info = client_info

        env_query_options = ExecuteSqlRequest.QueryOptions(
            optimizer_version=_get_spanner_optimizer_version(),
            optimizer_statistics_package=_get_spanner_optimizer_statistics_package(),
        )

        # Environment flag config has higher precedence than application config.
        self._query_options = _merge_query_options(query_options, env_query_options)

        self._client_context = _validate_client_context(client_context)

        if self._emulator_host is not None and (
            "http://" in self._emulator_host or "https://" in self._emulator_host
        ):
            warnings.warn(_EMULATOR_HOST_HTTP_SCHEME)
        self._disable_builtin_metrics = disable_builtin_metrics
        self._metrics_tracer_factory = None
        # Only an env-configured emulator or a custom meter provider selects a
        # disabled per-client factory; AnonymousCredentials with a custom
        # endpoint and no custom meter provider keeps the process-wide built-in
        # metrics path.
        if env_emulator_host or (
            self._emulator_host and custom_meter_provider is not None
        ):
            self._metrics_tracer_factory = (
                SpannerMetricsTracerFactory.create_metrics_tracer_factory(
                    csm_enabled=False
                )
            )
        else:
            csm_enabled = (
                self._instance_type != "omni"
                and _get_spanner_enable_builtin_metrics_env()
                and not disable_builtin_metrics
                and HAS_GOOGLE_CLOUD_MONITORING_INSTALLED
            )
            if csm_enabled:
                _initialize_metrics(
                    self.project,
                    self._credentials,
                    self._emulator_host,
                    client_options=self._client_options,
                )
            if custom_meter_provider is not None or self._instance_type == "omni":
                self._metrics_tracer_factory = (
                    SpannerMetricsTracerFactory.create_metrics_tracer_factory(
                        csm_enabled=csm_enabled,
                        metrics_initialized=_metrics_monitor_initialized,
                        custom_meter_provider=custom_meter_provider,
                    )
                )
            elif not csm_enabled:
                SpannerMetricsTracerFactory(enabled=False)

        self._route_to_leader_enabled = route_to_leader_enabled
        self._directed_read_options = directed_read_options
        self._observability_options = observability_options
        if default_transaction_options is None:
            default_transaction_options = DefaultTransactionOptions()
        elif not isinstance(default_transaction_options, DefaultTransactionOptions):
            raise TypeError(
                "default_transaction_options must be an instance of DefaultTransactionOptions"
            )
        self._default_transaction_options = default_transaction_options
        self._nth_client_id = Client.NTH_CLIENT.increment()
        self._nth_request = AtomicCounter(0)
        self._database_dialect_cache = _DatabaseDialectCache()

        self._host = "spanner.googleapis.com"
        if self._emulator_host:
            self._host = self._emulator_host
        elif self._instance_type == "omni":
            self._host = host_endpoint
        elif self._client_options and self._client_options.api_endpoint:
            self._host = self._client_options.api_endpoint

        if _get_spanner_log_client_options_env():
            self._log_spanner_options()

    def _log_spanner_options(self):
        """Logs Spanner client options."""
        log.info(
            "Spanner options: \n"
            "  Project ID: %s\n"
            "  Host: %s\n"
            "  Route to leader enabled: %s\n"
            "  Directed read options: %s\n"
            "  Default transaction options: %s\n"
            "  Observability options: %s\n"
            "  Built-in metrics enabled: %s",
            self.project,
            self._host,
            self.route_to_leader_enabled,
            self._directed_read_options,
            self._default_transaction_options,
            self._observability_options,
            _get_spanner_enable_builtin_metrics_env(),
        )

    @property
    def _next_nth_request(self):
        return self._nth_request.increment()

    @property
    def credentials(self):
        """Getter for client's credentials.

        :rtype:
            :class:`Credentials <google.auth.credentials.Credentials>`
        :returns: The credentials stored on the client.
        """
        return self._credentials

    @property
    def instance_type(self):
        """Getter for client's instance type.

        :rtype: str
        :returns: The instance type of the client."""
        return self._instance_type

    @property
    def project_name(self):
        """Project name to be used with Spanner APIs.

        .. note::

            This property will not change if ``project`` does not, but the
            return value is not cached.

        The project name is of the form

            ``"projects/{project}"``

        :rtype: str
        :returns: The project name to be used with the Cloud Spanner Admin
                  API RPC service.
        """
        return "projects/" + self.project

    @property
    def instance_admin_api(self):
        """Helper for session-related API calls."""
        if self._instance_admin_api is None:
            if self._emulator_host is not None:
                if CrossSync.is_async:
                    channel = grpc.aio.insecure_channel(self._emulator_host)
                else:
                    channel = grpc.insecure_channel(self._emulator_host)
                transport = InstanceAdminGrpcTransport(channel=channel)
                self._instance_admin_api = InstanceAdminClient(
                    client_info=self._client_info,
                    client_options=self._client_options,
                    transport=transport,
                )

            elif self._instance_type == "omni":
                from google.cloud.spanner_v1._async._helpers import (
                    _create_spanner_omni_transport as _create_spanner_omni_transport_async,
                )
                from google.cloud.spanner_v1._helpers import (
                    _create_spanner_omni_transport as _create_spanner_omni_transport_sync,
                )

                if CrossSync.is_async:
                    transport = _create_spanner_omni_transport_async(
                        InstanceAdminGrpcTransport,
                        self._host,
                        self._use_plain_text,
                        self._ca_certificate,
                        self._client_certificate,
                        self._client_key,
                        credentials=self.credentials,
                    )

                else:
                    transport = _create_spanner_omni_transport_sync(
                        InstanceAdminGrpcTransport,
                        self._host,
                        self._use_plain_text,
                        self._ca_certificate,
                        self._client_certificate,
                        self._client_key,
                        credentials=self.credentials,
                    )

                self._instance_admin_api = InstanceAdminClient(
                    client_info=self._client_info,
                    client_options=self._client_options,
                    transport=transport,
                )
            else:
                self._instance_admin_api = InstanceAdminClient(
                    credentials=self.credentials,
                    client_info=self._client_info,
                    client_options=self._client_options,
                )

        return self._instance_admin_api

    @property
    def database_admin_api(self):
        """Helper for session-related API calls."""
        if self._database_admin_api is None:
            if self._emulator_host is not None:
                if CrossSync.is_async:
                    channel = grpc.aio.insecure_channel(self._emulator_host)
                else:
                    channel = grpc.insecure_channel(self._emulator_host)
                transport = DatabaseAdminGrpcTransport(channel=channel)
                self._database_admin_api = DatabaseAdminClient(
                    client_info=self._client_info,
                    client_options=self._client_options,
                    transport=transport,
                )

            elif self._instance_type == "omni":
                from google.cloud.spanner_v1._async._helpers import (
                    _create_spanner_omni_transport as _create_spanner_omni_transport_async,
                )
                from google.cloud.spanner_v1._helpers import (
                    _create_spanner_omni_transport as _create_spanner_omni_transport_sync,
                )

                if CrossSync.is_async:
                    transport = _create_spanner_omni_transport_async(
                        DatabaseAdminGrpcTransport,
                        self._host,
                        self._use_plain_text,
                        self._ca_certificate,
                        self._client_certificate,
                        self._client_key,
                        credentials=self.credentials,
                    )

                else:
                    transport = _create_spanner_omni_transport_sync(
                        DatabaseAdminGrpcTransport,
                        self._host,
                        self._use_plain_text,
                        self._ca_certificate,
                        self._client_certificate,
                        self._client_key,
                        credentials=self.credentials,
                    )

                self._database_admin_api = DatabaseAdminClient(
                    client_info=self._client_info,
                    client_options=self._client_options,
                    transport=transport,
                )

            else:
                self._database_admin_api = DatabaseAdminClient(
                    credentials=self.credentials,
                    client_info=self._client_info,
                    client_options=self._client_options,
                )
        return self._database_admin_api

    @property
    def route_to_leader_enabled(self):
        """Getter for if read-write or pdml requests will be routed to leader.

        :rtype: boolean
        :returns: If read-write requests will be routed to leader.
        """
        return self._route_to_leader_enabled

    @property
    def observability_options(self):
        """Getter for observability_options.

        :rtype: dict
        :returns: The configured observability_options if set.
        """
        return self._observability_options

    @property
    def default_transaction_options(self):
        """Getter for default_transaction_options.

        :rtype:
            :class:`~google.cloud.spanner_v1.DefaultTransactionOptions`
            or :class:`dict`
        :returns: The default transaction options that are used by this client for all transactions.
        """
        return self._default_transaction_options

    @property
    def directed_read_options(self):
        """Getter for directed_read_options.

        :rtype:
            :class:`~google.cloud.spanner_v1.DirectedReadOptions`
            or :class:`dict`
        :returns: The directed_read_options for the client.
        """
        return self._directed_read_options

    def copy(self) -> "Client":
        """Make a copy of this client.

        Copies local client configuration (including ``client_options``,
        ``client_info``, ``query_options``, ``route_to_leader_enabled``,
        ``directed_read_options``, ``observability_options``,
        ``default_transaction_options``, ``disable_builtin_metrics``,
        ``client_context``, ``instance_type``, and TLS settings) without
        copying open RPC connections. Clears ``credentials_file`` and
        ``api_key`` on the copied ``client_options`` because resolved
        credentials are passed directly.

        :rtype: :class:`.Client`
        :returns: A copy of the current client.
        """
        if not self._client_options:
            client_options = None
        else:
            client_options = copy.copy(self._client_options)

        if client_options is not None:
            # Resolved self._credentials is forwarded directly; keeping
            # credentials_file or api_key would raise DuplicateCredentialArgs.
            client_options.credentials_file = None
            client_options.api_key = None

        if self._instance_type == "omni":
            if client_options is None:
                client_options = google.api_core.client_options.ClientOptions(
                    api_endpoint=self._host
                )
            else:
                client_options.api_endpoint = self._host

        return self.__class__(
            project=self.project,
            credentials=self._credentials,
            client_info=self._client_info,
            client_options=client_options,
            query_options=self._query_options,
            route_to_leader_enabled=self._route_to_leader_enabled,
            directed_read_options=copy.copy(self._directed_read_options),
            observability_options=copy.copy(self._observability_options),
            default_transaction_options=self._default_transaction_options,
            disable_builtin_metrics=self._disable_builtin_metrics,
            client_context=self._client_context,
            instance_type=self._instance_type,
            use_plain_text=self._use_plain_text,
            ca_certificate=self._ca_certificate,
            client_certificate=self._client_certificate,
            client_key=self._client_key,
        )

    @CrossSync.convert
    async def list_instance_configs(self, page_size=None):
        """List available instance configurations for the client's project.

        .. _RPC docs: https://cloud.google.com/spanner/docs/reference/rpc/\
                      google.spanner.admin.instance.v1#google.spanner.admin.\
                      instance.v1.InstanceAdmin.ListInstanceConfigs

        See `RPC docs`_.

        :type page_size: int
        :param page_size:
            Optional. The maximum number of configs in each page of results
            from this request. Non-positive values are ignored. Defaults
            to a sensible value set by the API.

        :rtype: :class:`~google.api_core.page_iterator.Iterator`
        :returns:
            Iterator of
            :class:`~google.cloud.spanner_admin_instance_v1.types.InstanceConfig`
            resources within the client's project.
        """
        metadata = _metadata_with_prefix(self.project_name)
        request = ListInstanceConfigsRequest(
            parent=self.project_name, page_size=page_size
        )
        page_iter = await self.instance_admin_api.list_instance_configs(
            request=request, metadata=metadata
        )
        return page_iter

    def instance(
        self,
        instance_id,
        configuration_name=None,
        display_name=None,
        node_count=None,
        labels=None,
        processing_units=None,
    ):
        """Factory to create a instance associated with this client.

        :type instance_id: str
        :param instance_id: The ID of the instance.

        :type configuration_name: string
        :param configuration_name:
           (Optional) Name of the instance configuration used to set up the
           instance's cluster, in the form:
           ``projects/<project>/instanceConfigs/``
           ``<config>``.
           **Required** for instances which do not yet exist.

        :type display_name: str
        :param display_name: (Optional) The display name for the instance in
                             the Cloud Console UI. (Must be between 4 and 30
                             characters.) If this value is not set in the
                             constructor, will fall back to the instance ID.

        :type node_count: int
        :param node_count: (Optional) The number of nodes in the instance's
                            cluster; used to set up the instance's cluster.

        :type processing_units: int
        :param processing_units: (Optional) The number of processing units
                                allocated to this instance.

        :type labels: dict (str -> str) or None
        :param labels: (Optional) User-assigned labels for this instance.

        :rtype: :class:`~google.cloud.spanner_v1.instance.Instance`
        :returns: an instance owned by this client.
        """
        return Instance(
            instance_id,
            self,
            configuration_name,
            node_count,
            display_name,
            self._emulator_host,
            labels,
            processing_units,
        )

    @CrossSync.convert
    async def list_instances(self, filter_="", page_size=None):
        """List instances for the client's project.

        See
        https://cloud.google.com/spanner/reference/rpc/google.spanner.admin.database.v1#google.spanner.admin.database.v1.InstanceAdmin.ListInstances

        :type filter_: string
        :param filter_: (Optional) Filter to select instances listed.  See
                        the ``ListInstancesRequest`` docs above for examples.

        :type page_size: int
        :param page_size:
            Optional. The maximum number of instances in each page of results
            from this request. Non-positive values are ignored. Defaults
            to a sensible value set by the API.

        :rtype: :class:`~google.api_core.page_iterator.Iterator`
        :returns:
            Iterator of :class:`~google.cloud.spanner_admin_instance_v1.types.Instance`
            resources within the client's project.
        """
        metadata = _metadata_with_prefix(self.project_name)
        request = ListInstancesRequest(
            parent=self.project_name, filter=filter_, page_size=page_size
        )
        page_iter = await self.instance_admin_api.list_instances(
            request=request, metadata=metadata
        )
        return page_iter

    @directed_read_options.setter
    def directed_read_options(self, directed_read_options):
        """Sets directed_read_options for the client
        :type directed_read_options: :class:`~google.cloud.spanner_v1.DirectedReadOptions`
            or :class:`dict`
        :param directed_read_options: Client options used to set the directed_read_options
            for all ReadRequests and ExecuteSqlRequests that indicates which replicas
            or regions should be used for non-transactional reads or queries.
        """
        self._directed_read_options = directed_read_options

    @default_transaction_options.setter
    def default_transaction_options(
        self, default_transaction_options: DefaultTransactionOptions
    ):
        """Sets default_transaction_options for the client
        :type default_transaction_options: :class:`~google.cloud.spanner_v1.DefaultTransactionOptions`
            or :class:`dict`
        :param default_transaction_options: Default options to use for transactions.
        """
        if default_transaction_options is None:
            default_transaction_options = DefaultTransactionOptions()
        elif not isinstance(default_transaction_options, DefaultTransactionOptions):
            raise TypeError(
                "default_transaction_options must be an instance of DefaultTransactionOptions"
            )

        self._default_transaction_options = default_transaction_options
