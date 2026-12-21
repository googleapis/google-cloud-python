# -*- coding: utf-8 -*-
# Copyright 2026 Google LLC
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
#
import abc
from typing import Awaitable, Callable, Dict, Optional, Sequence, Union

from google.cloud.oracledatabase_v1 import gapic_version as package_version
from google.cloud.oracledatabase_v1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.oracledatabase_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.oracledatabase_v1._compat import (
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)

_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.api_core
import google.auth  # type: ignore
import google.protobuf
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, operations_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.cloud.location import locations_pb2  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.oracledatabase_v1.types import (
    autonomous_database,
    database,
    database_character_set,
    database_connection,
    db_system,
    db_system_compute_performance,
    db_system_initial_storage_size,
    db_version,
    exadata_infra,
    exadb_vm_cluster,
    exascale_db_storage_vault,
    flex_component,
    goldengate_connection,
    goldengate_connection_assignment,
    goldengate_connection_type,
    goldengate_deployment,
    goldengate_deployment_environment,
    goldengate_deployment_type,
    goldengate_deployment_version,
    minor_version,
    odb_dns_zone,
    odb_network,
    odb_subnet,
    oracledatabase,
    pluggable_database,
    vm_cluster,
)
from google.cloud.oracledatabase_v1.types import (
    database_connection as gco_database_connection,
)
from google.cloud.oracledatabase_v1.types import db_system as gco_db_system
from google.cloud.oracledatabase_v1.types import (
    exascale_db_storage_vault as gco_exascale_db_storage_vault,
)
from google.cloud.oracledatabase_v1.types import execute_sql as gco_execute_sql
from google.cloud.oracledatabase_v1.types import (
    goldengate_connection as gco_goldengate_connection,
)
from google.cloud.oracledatabase_v1.types import (
    goldengate_connection_assignment as gco_goldengate_connection_assignment,
)
from google.cloud.oracledatabase_v1.types import (
    goldengate_deployment as gco_goldengate_deployment,
)
from google.cloud.oracledatabase_v1.types import odb_dns_zone as gco_odb_dns_zone
from google.cloud.oracledatabase_v1.types import odb_network as gco_odb_network
from google.cloud.oracledatabase_v1.types import odb_subnet as gco_odb_subnet

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class OracleDatabaseTransport(abc.ABC):
    """Abstract transport class for OracleDatabase."""

    AUTH_SCOPES = ("https://www.googleapis.com/auth/cloud-platform",)

    DEFAULT_HOST: str = "oracledatabase.googleapis.com"

    def __init__(
        self,
        *,
        host: str = DEFAULT_HOST,
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        api_audience: Optional[str] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
        **kwargs,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'oracledatabase.googleapis.com').
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is mutually exclusive with credentials. This argument will be
                removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A list of scopes.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you're developing
                your own client library.
            always_use_jwt_access (Optional[bool]): Whether self signed JWT should
                be used for service account credentials.
            api_audience (Optional[str]): The intended audience for the API calls
                to the service that will be set when using certain 3rd party
                authentication flows. Audience is typically a resource identifier.
                If not set, the host value will be used as a default.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.
        """

        # Save the scopes.
        self._scopes = scopes
        if not hasattr(self, "_ignore_credentials"):
            self._ignore_credentials: bool = False
        if not hasattr(self, "_user_provided_channel"):
            self._user_provided_channel: bool = False

        # If no credentials are provided, then determine the appropriate
        # defaults.
        if credentials and credentials_file:
            raise core_exceptions.DuplicateCredentialArgs(
                "'credentials_file' and 'credentials' are mutually exclusive"
            )

        if credentials_file is not None:
            credentials, _ = google.auth.load_credentials_from_file(
                credentials_file,
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
        elif credentials is None and not self._ignore_credentials:
            credentials, _ = google.auth.default(
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
            # Don't apply audience if the credentials file passed from user.
            if hasattr(credentials, "with_gdch_audience"):
                credentials = credentials.with_gdch_audience(
                    api_audience if api_audience else host
                )

        # If the credentials are service account credentials, then always try to use self signed JWT.
        if (
            always_use_jwt_access
            and isinstance(credentials, service_account.Credentials)
            and hasattr(service_account.Credentials, "with_always_use_jwt_access")
        ):
            credentials = credentials.with_always_use_jwt_access(True)

        # Save the credentials.
        self._credentials = credentials

        # Save the hostname. Default to port 443 (HTTPS) if none is specified.
        if ":" not in host:
            host += ":443"
        self._host = host

        self._client_options = client_options
        # If a pre-constructed gRPC channel was provided to the subclass before
        # super().__init__, self._host is not used to create the channel and
        # cannot be trusted as the default span endpoint.
        self._default_host: Optional[str] = (
            None if self._user_provided_channel else self._host
        )
        self._wrapped_methods: Dict[Callable, Callable] = {}

    @property
    def host(self):
        return self._host

    def _wrap_method(self, func, *args, **kwargs):
        """Wrap an RPC method with common client-level features.

        Applies retry, timeout, metadata, and tracing wrappers to the
        underlying RPC method callable. If the runtime `google-api-core`
        version supports tracing, transport attributes (`client_options` and
        `kind`) are injected. Otherwise, tracing-specific arguments are
        stripped for backward compatibility with older `google-api-core`
        versions.
        """
        if _WRAP_METHOD_SUPPORTS_TRACING:
            kwargs["client_options"] = self._client_options
            if _SUPPORTS_DEFAULT_HOST:
                kwargs["default_host"] = self._default_host
            try:
                kind = self.kind
            except NotImplementedError:
                kind = None
            if kind:
                kwargs["kind"] = kind
            return gapic_v1.method.wrap_method(func, *args, **kwargs)
        # Fallback for older runtime versions of google-api-core:
        # - Era 1 (< 2.29.0): Neither tracing args nor `kind` are supported.
        # - Era 2 (>= 2.29.0, < 2.36.0): `kind` is supported (prevents REST from
        #   falling back to gRPC wrapping), but tracing args are not.
        # (These fallbacks can be removed once google-api-core < 2.36.0 is no longer supported.)
        for k in ["client_options", "method_name", "is_streaming", "default_host"]:
            kwargs.pop(k, None)

        try:
            kind = self.kind
        except NotImplementedError:
            kind = None

        if _WRAP_METHOD_SUPPORTS_KIND and kind:
            kwargs["kind"] = kind
        else:
            kwargs.pop("kind", None)

        return gapic_v1.method.wrap_method(func, *args, **kwargs)

    def _wrap_async_method(self, func, *args, **kwargs):
        """Wrap an async RPC method with common client-level features.

        Applies asynchronous retry, timeout, metadata, and tracing wrappers
        to the underlying RPC method callable. If the runtime `google-api-core`
        version supports tracing, transport attributes (`client_options` and
        `kind`) are injected. Otherwise, tracing-specific arguments are
        stripped for backward compatibility with older `google-api-core`
        versions.
        """
        if _ASYNC_WRAP_METHOD_SUPPORTS_TRACING:
            kwargs["client_options"] = self._client_options
            if _SUPPORTS_DEFAULT_HOST:
                kwargs["default_host"] = self._default_host
            try:
                kind = self.kind
            except NotImplementedError:
                kind = None
            if kind:
                kwargs["kind"] = kind
            return gapic_v1.method_async.wrap_method(func, *args, **kwargs)
        # Fallback for older runtime versions of google-api-core:
        # - Era 1 (< 2.29.0): Neither tracing args nor `kind` are supported.
        # - Era 2 (>= 2.29.0, < 2.36.0): `kind` is supported (prevents REST from
        #   falling back to gRPC wrapping), but tracing args are not.
        # (These fallbacks can be removed once google-api-core < 2.36.0 is no longer supported.)
        for k in ["client_options", "method_name", "is_streaming", "default_host"]:
            kwargs.pop(k, None)

        try:
            kind = self.kind
        except NotImplementedError:
            kind = None

        if _ASYNC_WRAP_METHOD_SUPPORTS_KIND and kind:
            kwargs["kind"] = kind
        else:
            kwargs.pop("kind", None)

        return gapic_v1.method_async.wrap_method(func, *args, **kwargs)

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for RPC dispatch."""
        self._wrapped_methods = {
            self.list_cloud_exadata_infrastructures: self._wrap_method(
                self.list_cloud_exadata_infrastructures,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListCloudExadataInfrastructures",
            ),
            self.get_cloud_exadata_infrastructure: self._wrap_method(
                self.get_cloud_exadata_infrastructure,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetCloudExadataInfrastructure",
            ),
            self.create_cloud_exadata_infrastructure: self._wrap_method(
                self.create_cloud_exadata_infrastructure,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateCloudExadataInfrastructure",
            ),
            self.update_cloud_exadata_infrastructure: self._wrap_method(
                self.update_cloud_exadata_infrastructure,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateCloudExadataInfrastructure",
            ),
            self.delete_cloud_exadata_infrastructure: self._wrap_method(
                self.delete_cloud_exadata_infrastructure,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteCloudExadataInfrastructure",
            ),
            self.configure_exascale_cloud_exadata_infrastructure: self._wrap_method(
                self.configure_exascale_cloud_exadata_infrastructure,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ConfigureExascaleCloudExadataInfrastructure",
            ),
            self.list_cloud_vm_clusters: self._wrap_method(
                self.list_cloud_vm_clusters,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListCloudVmClusters",
            ),
            self.get_cloud_vm_cluster: self._wrap_method(
                self.get_cloud_vm_cluster,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetCloudVmCluster",
            ),
            self.create_cloud_vm_cluster: self._wrap_method(
                self.create_cloud_vm_cluster,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateCloudVmCluster",
            ),
            self.update_cloud_vm_cluster: self._wrap_method(
                self.update_cloud_vm_cluster,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateCloudVmCluster",
            ),
            self.delete_cloud_vm_cluster: self._wrap_method(
                self.delete_cloud_vm_cluster,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteCloudVmCluster",
            ),
            self.enable_cloud_vm_cluster_identity_connector: self._wrap_method(
                self.enable_cloud_vm_cluster_identity_connector,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/EnableCloudVmClusterIdentityConnector",
            ),
            self.disable_cloud_vm_cluster_identity_connector: self._wrap_method(
                self.disable_cloud_vm_cluster_identity_connector,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DisableCloudVmClusterIdentityConnector",
            ),
            self.enable_exadb_vm_cluster_identity_connector: self._wrap_method(
                self.enable_exadb_vm_cluster_identity_connector,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/EnableExadbVmClusterIdentityConnector",
            ),
            self.disable_exadb_vm_cluster_identity_connector: self._wrap_method(
                self.disable_exadb_vm_cluster_identity_connector,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DisableExadbVmClusterIdentityConnector",
            ),
            self.list_entitlements: self._wrap_method(
                self.list_entitlements,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListEntitlements",
            ),
            self.list_flex_components: self._wrap_method(
                self.list_flex_components,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListFlexComponents",
            ),
            self.list_db_servers: self._wrap_method(
                self.list_db_servers,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDbServers",
            ),
            self.list_db_nodes: self._wrap_method(
                self.list_db_nodes,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDbNodes",
            ),
            self.list_gi_versions: self._wrap_method(
                self.list_gi_versions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGiVersions",
            ),
            self.list_minor_versions: self._wrap_method(
                self.list_minor_versions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListMinorVersions",
            ),
            self.list_db_system_shapes: self._wrap_method(
                self.list_db_system_shapes,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDbSystemShapes",
            ),
            self.list_autonomous_databases: self._wrap_method(
                self.list_autonomous_databases,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListAutonomousDatabases",
            ),
            self.get_autonomous_database: self._wrap_method(
                self.get_autonomous_database,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetAutonomousDatabase",
            ),
            self.create_autonomous_database: self._wrap_method(
                self.create_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateAutonomousDatabase",
            ),
            self.update_autonomous_database: self._wrap_method(
                self.update_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateAutonomousDatabase",
            ),
            self.delete_autonomous_database: self._wrap_method(
                self.delete_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteAutonomousDatabase",
            ),
            self.restore_autonomous_database: self._wrap_method(
                self.restore_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/RestoreAutonomousDatabase",
            ),
            self.generate_autonomous_database_wallet: self._wrap_method(
                self.generate_autonomous_database_wallet,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GenerateAutonomousDatabaseWallet",
            ),
            self.list_autonomous_db_versions: self._wrap_method(
                self.list_autonomous_db_versions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListAutonomousDbVersions",
            ),
            self.list_autonomous_database_character_sets: self._wrap_method(
                self.list_autonomous_database_character_sets,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListAutonomousDatabaseCharacterSets",
            ),
            self.list_autonomous_database_backups: self._wrap_method(
                self.list_autonomous_database_backups,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListAutonomousDatabaseBackups",
            ),
            self.stop_autonomous_database: self._wrap_method(
                self.stop_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/StopAutonomousDatabase",
            ),
            self.start_autonomous_database: self._wrap_method(
                self.start_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/StartAutonomousDatabase",
            ),
            self.restart_autonomous_database: self._wrap_method(
                self.restart_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/RestartAutonomousDatabase",
            ),
            self.switchover_autonomous_database: self._wrap_method(
                self.switchover_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/SwitchoverAutonomousDatabase",
            ),
            self.failover_autonomous_database: self._wrap_method(
                self.failover_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/FailoverAutonomousDatabase",
            ),
            self.refresh_autonomous_database: self._wrap_method(
                self.refresh_autonomous_database,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/RefreshAutonomousDatabase",
            ),
            self.get_autonomous_database_refreshable_clones: self._wrap_method(
                self.get_autonomous_database_refreshable_clones,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetAutonomousDatabaseRefreshableClones",
            ),
            self.list_odb_networks: self._wrap_method(
                self.list_odb_networks,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListOdbNetworks",
            ),
            self.get_odb_network: self._wrap_method(
                self.get_odb_network,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetOdbNetwork",
            ),
            self.create_odb_network: self._wrap_method(
                self.create_odb_network,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateOdbNetwork",
            ),
            self.update_odb_network: self._wrap_method(
                self.update_odb_network,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateOdbNetwork",
            ),
            self.delete_odb_network: self._wrap_method(
                self.delete_odb_network,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteOdbNetwork",
            ),
            self.list_odb_subnets: self._wrap_method(
                self.list_odb_subnets,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListOdbSubnets",
            ),
            self.get_odb_subnet: self._wrap_method(
                self.get_odb_subnet,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetOdbSubnet",
            ),
            self.create_odb_subnet: self._wrap_method(
                self.create_odb_subnet,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateOdbSubnet",
            ),
            self.update_odb_subnet: self._wrap_method(
                self.update_odb_subnet,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateOdbSubnet",
            ),
            self.delete_odb_subnet: self._wrap_method(
                self.delete_odb_subnet,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteOdbSubnet",
            ),
            self.list_odb_dns_zones: self._wrap_method(
                self.list_odb_dns_zones,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListOdbDnsZones",
            ),
            self.get_odb_dns_zone: self._wrap_method(
                self.get_odb_dns_zone,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetOdbDnsZone",
            ),
            self.create_odb_dns_zone: self._wrap_method(
                self.create_odb_dns_zone,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateOdbDnsZone",
            ),
            self.update_odb_dns_zone: self._wrap_method(
                self.update_odb_dns_zone,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateOdbDnsZone",
            ),
            self.delete_odb_dns_zone: self._wrap_method(
                self.delete_odb_dns_zone,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteOdbDnsZone",
            ),
            self.list_exadb_vm_clusters: self._wrap_method(
                self.list_exadb_vm_clusters,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListExadbVmClusters",
            ),
            self.get_exadb_vm_cluster: self._wrap_method(
                self.get_exadb_vm_cluster,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetExadbVmCluster",
            ),
            self.create_exadb_vm_cluster: self._wrap_method(
                self.create_exadb_vm_cluster,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateExadbVmCluster",
            ),
            self.delete_exadb_vm_cluster: self._wrap_method(
                self.delete_exadb_vm_cluster,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteExadbVmCluster",
            ),
            self.update_exadb_vm_cluster: self._wrap_method(
                self.update_exadb_vm_cluster,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateExadbVmCluster",
            ),
            self.remove_virtual_machine_exadb_vm_cluster: self._wrap_method(
                self.remove_virtual_machine_exadb_vm_cluster,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/RemoveVirtualMachineExadbVmCluster",
            ),
            self.list_exascale_db_storage_vaults: self._wrap_method(
                self.list_exascale_db_storage_vaults,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListExascaleDbStorageVaults",
            ),
            self.get_exascale_db_storage_vault: self._wrap_method(
                self.get_exascale_db_storage_vault,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetExascaleDbStorageVault",
            ),
            self.create_exascale_db_storage_vault: self._wrap_method(
                self.create_exascale_db_storage_vault,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateExascaleDbStorageVault",
            ),
            self.update_exascale_db_storage_vault: self._wrap_method(
                self.update_exascale_db_storage_vault,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateExascaleDbStorageVault",
            ),
            self.delete_exascale_db_storage_vault: self._wrap_method(
                self.delete_exascale_db_storage_vault,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteExascaleDbStorageVault",
            ),
            self.list_db_system_initial_storage_sizes: self._wrap_method(
                self.list_db_system_initial_storage_sizes,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDbSystemInitialStorageSizes",
            ),
            self.list_db_system_compute_performances: self._wrap_method(
                self.list_db_system_compute_performances,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDbSystemComputePerformances",
            ),
            self.list_databases: self._wrap_method(
                self.list_databases,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDatabases",
            ),
            self.get_database: self._wrap_method(
                self.get_database,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetDatabase",
            ),
            self.list_pluggable_databases: self._wrap_method(
                self.list_pluggable_databases,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListPluggableDatabases",
            ),
            self.get_pluggable_database: self._wrap_method(
                self.get_pluggable_database,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetPluggableDatabase",
            ),
            self.list_db_systems: self._wrap_method(
                self.list_db_systems,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDbSystems",
            ),
            self.get_db_system: self._wrap_method(
                self.get_db_system,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetDbSystem",
            ),
            self.create_db_system: self._wrap_method(
                self.create_db_system,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateDbSystem",
            ),
            self.update_db_system: self._wrap_method(
                self.update_db_system,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateDbSystem",
            ),
            self.delete_db_system: self._wrap_method(
                self.delete_db_system,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteDbSystem",
            ),
            self.list_goldengate_deployments: self._wrap_method(
                self.list_goldengate_deployments,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGoldengateDeployments",
            ),
            self.get_goldengate_deployment: self._wrap_method(
                self.get_goldengate_deployment,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetGoldengateDeployment",
            ),
            self.create_goldengate_deployment: self._wrap_method(
                self.create_goldengate_deployment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateGoldengateDeployment",
            ),
            self.update_goldengate_deployment: self._wrap_method(
                self.update_goldengate_deployment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateGoldengateDeployment",
            ),
            self.delete_goldengate_deployment: self._wrap_method(
                self.delete_goldengate_deployment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteGoldengateDeployment",
            ),
            self.stop_goldengate_deployment: self._wrap_method(
                self.stop_goldengate_deployment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/StopGoldengateDeployment",
            ),
            self.start_goldengate_deployment: self._wrap_method(
                self.start_goldengate_deployment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/StartGoldengateDeployment",
            ),
            self.list_goldengate_connections: self._wrap_method(
                self.list_goldengate_connections,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGoldengateConnections",
            ),
            self.get_goldengate_connection: self._wrap_method(
                self.get_goldengate_connection,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetGoldengateConnection",
            ),
            self.create_goldengate_connection: self._wrap_method(
                self.create_goldengate_connection,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateGoldengateConnection",
            ),
            self.update_goldengate_connection: self._wrap_method(
                self.update_goldengate_connection,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateGoldengateConnection",
            ),
            self.delete_goldengate_connection: self._wrap_method(
                self.delete_goldengate_connection,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteGoldengateConnection",
            ),
            self.list_goldengate_deployment_versions: self._wrap_method(
                self.list_goldengate_deployment_versions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGoldengateDeploymentVersions",
            ),
            self.list_goldengate_deployment_types: self._wrap_method(
                self.list_goldengate_deployment_types,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGoldengateDeploymentTypes",
            ),
            self.list_goldengate_deployment_environments: self._wrap_method(
                self.list_goldengate_deployment_environments,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGoldengateDeploymentEnvironments",
            ),
            self.list_goldengate_connection_types: self._wrap_method(
                self.list_goldengate_connection_types,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGoldengateConnectionTypes",
            ),
            self.list_db_versions: self._wrap_method(
                self.list_db_versions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDbVersions",
            ),
            self.list_database_character_sets: self._wrap_method(
                self.list_database_character_sets,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDatabaseCharacterSets",
            ),
            self.list_goldengate_connection_assignments: self._wrap_method(
                self.list_goldengate_connection_assignments,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListGoldengateConnectionAssignments",
            ),
            self.get_goldengate_connection_assignment: self._wrap_method(
                self.get_goldengate_connection_assignment,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetGoldengateConnectionAssignment",
            ),
            self.create_goldengate_connection_assignment: self._wrap_method(
                self.create_goldengate_connection_assignment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateGoldengateConnectionAssignment",
            ),
            self.update_goldengate_connection_assignment: self._wrap_method(
                self.update_goldengate_connection_assignment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateGoldengateConnectionAssignment",
            ),
            self.delete_goldengate_connection_assignment: self._wrap_method(
                self.delete_goldengate_connection_assignment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteGoldengateConnectionAssignment",
            ),
            self.test_goldengate_connection_assignment: self._wrap_method(
                self.test_goldengate_connection_assignment,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/TestGoldengateConnectionAssignment",
            ),
            self.list_database_connections: self._wrap_method(
                self.list_database_connections,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ListDatabaseConnections",
            ),
            self.get_database_connection: self._wrap_method(
                self.get_database_connection,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/GetDatabaseConnection",
            ),
            self.create_database_connection: self._wrap_method(
                self.create_database_connection,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/CreateDatabaseConnection",
            ),
            self.update_database_connection: self._wrap_method(
                self.update_database_connection,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/UpdateDatabaseConnection",
            ),
            self.delete_database_connection: self._wrap_method(
                self.delete_database_connection,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/DeleteDatabaseConnection",
            ),
            self.test_database_connection: self._wrap_method(
                self.test_database_connection,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/TestDatabaseConnection",
            ),
            self.execute_sql: self._wrap_method(
                self.execute_sql,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.oracledatabase.v1.OracleDatabase/ExecuteSql",
            ),
            self.get_location: self._wrap_method(
                self.get_location,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/GetLocation",
            ),
            self.list_locations: self._wrap_method(
                self.list_locations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/ListLocations",
            ),
            self.cancel_operation: self._wrap_method(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/CancelOperation",
            ),
            self.delete_operation: self._wrap_method(
                self.delete_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/DeleteOperation",
            ),
            self.get_operation: self._wrap_method(
                self.get_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/GetOperation",
            ),
            self.list_operations: self._wrap_method(
                self.list_operations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/ListOperations",
            ),
        }

    def close(self):
        """Closes resources associated with the transport.

        .. warning::
             Only call this method if the transport is NOT shared
             with other clients - this may cause errors in other clients!
        """
        raise NotImplementedError()

    @property
    def operations_client(self):
        """Return the client designed to process long-running operations."""
        raise NotImplementedError()

    @property
    def list_cloud_exadata_infrastructures(
        self,
    ) -> Callable[
        [oracledatabase.ListCloudExadataInfrastructuresRequest],
        Union[
            oracledatabase.ListCloudExadataInfrastructuresResponse,
            Awaitable[oracledatabase.ListCloudExadataInfrastructuresResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_cloud_exadata_infrastructure(
        self,
    ) -> Callable[
        [oracledatabase.GetCloudExadataInfrastructureRequest],
        Union[
            exadata_infra.CloudExadataInfrastructure,
            Awaitable[exadata_infra.CloudExadataInfrastructure],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_cloud_exadata_infrastructure(
        self,
    ) -> Callable[
        [oracledatabase.CreateCloudExadataInfrastructureRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_cloud_exadata_infrastructure(
        self,
    ) -> Callable[
        [oracledatabase.UpdateCloudExadataInfrastructureRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_cloud_exadata_infrastructure(
        self,
    ) -> Callable[
        [oracledatabase.DeleteCloudExadataInfrastructureRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def configure_exascale_cloud_exadata_infrastructure(
        self,
    ) -> Callable[
        [exadata_infra.ConfigureExascaleCloudExadataInfrastructureRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_cloud_vm_clusters(
        self,
    ) -> Callable[
        [oracledatabase.ListCloudVmClustersRequest],
        Union[
            oracledatabase.ListCloudVmClustersResponse,
            Awaitable[oracledatabase.ListCloudVmClustersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_cloud_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.GetCloudVmClusterRequest],
        Union[vm_cluster.CloudVmCluster, Awaitable[vm_cluster.CloudVmCluster]],
    ]:
        raise NotImplementedError()

    @property
    def create_cloud_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.CreateCloudVmClusterRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_cloud_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.UpdateCloudVmClusterRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_cloud_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.DeleteCloudVmClusterRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def enable_cloud_vm_cluster_identity_connector(
        self,
    ) -> Callable[
        [oracledatabase.EnableCloudVmClusterIdentityConnectorRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def disable_cloud_vm_cluster_identity_connector(
        self,
    ) -> Callable[
        [oracledatabase.DisableCloudVmClusterIdentityConnectorRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def enable_exadb_vm_cluster_identity_connector(
        self,
    ) -> Callable[
        [oracledatabase.EnableExadbVmClusterIdentityConnectorRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def disable_exadb_vm_cluster_identity_connector(
        self,
    ) -> Callable[
        [oracledatabase.DisableExadbVmClusterIdentityConnectorRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_entitlements(
        self,
    ) -> Callable[
        [oracledatabase.ListEntitlementsRequest],
        Union[
            oracledatabase.ListEntitlementsResponse,
            Awaitable[oracledatabase.ListEntitlementsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_flex_components(
        self,
    ) -> Callable[
        [flex_component.ListFlexComponentsRequest],
        Union[
            flex_component.ListFlexComponentsResponse,
            Awaitable[flex_component.ListFlexComponentsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_db_servers(
        self,
    ) -> Callable[
        [oracledatabase.ListDbServersRequest],
        Union[
            oracledatabase.ListDbServersResponse,
            Awaitable[oracledatabase.ListDbServersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_db_nodes(
        self,
    ) -> Callable[
        [oracledatabase.ListDbNodesRequest],
        Union[
            oracledatabase.ListDbNodesResponse,
            Awaitable[oracledatabase.ListDbNodesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_gi_versions(
        self,
    ) -> Callable[
        [oracledatabase.ListGiVersionsRequest],
        Union[
            oracledatabase.ListGiVersionsResponse,
            Awaitable[oracledatabase.ListGiVersionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_minor_versions(
        self,
    ) -> Callable[
        [minor_version.ListMinorVersionsRequest],
        Union[
            minor_version.ListMinorVersionsResponse,
            Awaitable[minor_version.ListMinorVersionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_db_system_shapes(
        self,
    ) -> Callable[
        [oracledatabase.ListDbSystemShapesRequest],
        Union[
            oracledatabase.ListDbSystemShapesResponse,
            Awaitable[oracledatabase.ListDbSystemShapesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_autonomous_databases(
        self,
    ) -> Callable[
        [oracledatabase.ListAutonomousDatabasesRequest],
        Union[
            oracledatabase.ListAutonomousDatabasesResponse,
            Awaitable[oracledatabase.ListAutonomousDatabasesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.GetAutonomousDatabaseRequest],
        Union[
            autonomous_database.AutonomousDatabase,
            Awaitable[autonomous_database.AutonomousDatabase],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.CreateAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.UpdateAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.DeleteAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def restore_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.RestoreAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def generate_autonomous_database_wallet(
        self,
    ) -> Callable[
        [oracledatabase.GenerateAutonomousDatabaseWalletRequest],
        Union[
            oracledatabase.GenerateAutonomousDatabaseWalletResponse,
            Awaitable[oracledatabase.GenerateAutonomousDatabaseWalletResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_autonomous_db_versions(
        self,
    ) -> Callable[
        [oracledatabase.ListAutonomousDbVersionsRequest],
        Union[
            oracledatabase.ListAutonomousDbVersionsResponse,
            Awaitable[oracledatabase.ListAutonomousDbVersionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_autonomous_database_character_sets(
        self,
    ) -> Callable[
        [oracledatabase.ListAutonomousDatabaseCharacterSetsRequest],
        Union[
            oracledatabase.ListAutonomousDatabaseCharacterSetsResponse,
            Awaitable[oracledatabase.ListAutonomousDatabaseCharacterSetsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_autonomous_database_backups(
        self,
    ) -> Callable[
        [oracledatabase.ListAutonomousDatabaseBackupsRequest],
        Union[
            oracledatabase.ListAutonomousDatabaseBackupsResponse,
            Awaitable[oracledatabase.ListAutonomousDatabaseBackupsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def stop_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.StopAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def start_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.StartAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def restart_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.RestartAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def switchover_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.SwitchoverAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def failover_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.FailoverAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def refresh_autonomous_database(
        self,
    ) -> Callable[
        [oracledatabase.RefreshAutonomousDatabaseRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_autonomous_database_refreshable_clones(
        self,
    ) -> Callable[
        [oracledatabase.GetAutonomousDatabaseRefreshableClonesRequest],
        Union[
            oracledatabase.AutonomousDatabaseRefreshableClones,
            Awaitable[oracledatabase.AutonomousDatabaseRefreshableClones],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_odb_networks(
        self,
    ) -> Callable[
        [odb_network.ListOdbNetworksRequest],
        Union[
            odb_network.ListOdbNetworksResponse,
            Awaitable[odb_network.ListOdbNetworksResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_odb_network(
        self,
    ) -> Callable[
        [odb_network.GetOdbNetworkRequest],
        Union[odb_network.OdbNetwork, Awaitable[odb_network.OdbNetwork]],
    ]:
        raise NotImplementedError()

    @property
    def create_odb_network(
        self,
    ) -> Callable[
        [gco_odb_network.CreateOdbNetworkRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_odb_network(
        self,
    ) -> Callable[
        [gco_odb_network.UpdateOdbNetworkRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_odb_network(
        self,
    ) -> Callable[
        [odb_network.DeleteOdbNetworkRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_odb_subnets(
        self,
    ) -> Callable[
        [odb_subnet.ListOdbSubnetsRequest],
        Union[
            odb_subnet.ListOdbSubnetsResponse,
            Awaitable[odb_subnet.ListOdbSubnetsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_odb_subnet(
        self,
    ) -> Callable[
        [odb_subnet.GetOdbSubnetRequest],
        Union[odb_subnet.OdbSubnet, Awaitable[odb_subnet.OdbSubnet]],
    ]:
        raise NotImplementedError()

    @property
    def create_odb_subnet(
        self,
    ) -> Callable[
        [gco_odb_subnet.CreateOdbSubnetRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_odb_subnet(
        self,
    ) -> Callable[
        [gco_odb_subnet.UpdateOdbSubnetRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_odb_subnet(
        self,
    ) -> Callable[
        [odb_subnet.DeleteOdbSubnetRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_odb_dns_zones(
        self,
    ) -> Callable[
        [odb_dns_zone.ListOdbDnsZonesRequest],
        Union[
            odb_dns_zone.ListOdbDnsZonesResponse,
            Awaitable[odb_dns_zone.ListOdbDnsZonesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_odb_dns_zone(
        self,
    ) -> Callable[
        [odb_dns_zone.GetOdbDnsZoneRequest],
        Union[odb_dns_zone.OdbDnsZone, Awaitable[odb_dns_zone.OdbDnsZone]],
    ]:
        raise NotImplementedError()

    @property
    def create_odb_dns_zone(
        self,
    ) -> Callable[
        [gco_odb_dns_zone.CreateOdbDnsZoneRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_odb_dns_zone(
        self,
    ) -> Callable[
        [gco_odb_dns_zone.UpdateOdbDnsZoneRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_odb_dns_zone(
        self,
    ) -> Callable[
        [odb_dns_zone.DeleteOdbDnsZoneRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_exadb_vm_clusters(
        self,
    ) -> Callable[
        [oracledatabase.ListExadbVmClustersRequest],
        Union[
            oracledatabase.ListExadbVmClustersResponse,
            Awaitable[oracledatabase.ListExadbVmClustersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_exadb_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.GetExadbVmClusterRequest],
        Union[
            exadb_vm_cluster.ExadbVmCluster, Awaitable[exadb_vm_cluster.ExadbVmCluster]
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_exadb_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.CreateExadbVmClusterRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_exadb_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.DeleteExadbVmClusterRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_exadb_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.UpdateExadbVmClusterRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def remove_virtual_machine_exadb_vm_cluster(
        self,
    ) -> Callable[
        [oracledatabase.RemoveVirtualMachineExadbVmClusterRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_exascale_db_storage_vaults(
        self,
    ) -> Callable[
        [exascale_db_storage_vault.ListExascaleDbStorageVaultsRequest],
        Union[
            exascale_db_storage_vault.ListExascaleDbStorageVaultsResponse,
            Awaitable[exascale_db_storage_vault.ListExascaleDbStorageVaultsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_exascale_db_storage_vault(
        self,
    ) -> Callable[
        [exascale_db_storage_vault.GetExascaleDbStorageVaultRequest],
        Union[
            exascale_db_storage_vault.ExascaleDbStorageVault,
            Awaitable[exascale_db_storage_vault.ExascaleDbStorageVault],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_exascale_db_storage_vault(
        self,
    ) -> Callable[
        [gco_exascale_db_storage_vault.CreateExascaleDbStorageVaultRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_exascale_db_storage_vault(
        self,
    ) -> Callable[
        [gco_exascale_db_storage_vault.UpdateExascaleDbStorageVaultRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_exascale_db_storage_vault(
        self,
    ) -> Callable[
        [exascale_db_storage_vault.DeleteExascaleDbStorageVaultRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_db_system_initial_storage_sizes(
        self,
    ) -> Callable[
        [db_system_initial_storage_size.ListDbSystemInitialStorageSizesRequest],
        Union[
            db_system_initial_storage_size.ListDbSystemInitialStorageSizesResponse,
            Awaitable[
                db_system_initial_storage_size.ListDbSystemInitialStorageSizesResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_db_system_compute_performances(
        self,
    ) -> Callable[
        [db_system_compute_performance.ListDbSystemComputePerformancesRequest],
        Union[
            db_system_compute_performance.ListDbSystemComputePerformancesResponse,
            Awaitable[
                db_system_compute_performance.ListDbSystemComputePerformancesResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_databases(
        self,
    ) -> Callable[
        [database.ListDatabasesRequest],
        Union[
            database.ListDatabasesResponse, Awaitable[database.ListDatabasesResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_database(
        self,
    ) -> Callable[
        [database.GetDatabaseRequest],
        Union[database.Database, Awaitable[database.Database]],
    ]:
        raise NotImplementedError()

    @property
    def list_pluggable_databases(
        self,
    ) -> Callable[
        [pluggable_database.ListPluggableDatabasesRequest],
        Union[
            pluggable_database.ListPluggableDatabasesResponse,
            Awaitable[pluggable_database.ListPluggableDatabasesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_pluggable_database(
        self,
    ) -> Callable[
        [pluggable_database.GetPluggableDatabaseRequest],
        Union[
            pluggable_database.PluggableDatabase,
            Awaitable[pluggable_database.PluggableDatabase],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_db_systems(
        self,
    ) -> Callable[
        [db_system.ListDbSystemsRequest],
        Union[
            db_system.ListDbSystemsResponse, Awaitable[db_system.ListDbSystemsResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_db_system(
        self,
    ) -> Callable[
        [db_system.GetDbSystemRequest],
        Union[db_system.DbSystem, Awaitable[db_system.DbSystem]],
    ]:
        raise NotImplementedError()

    @property
    def create_db_system(
        self,
    ) -> Callable[
        [gco_db_system.CreateDbSystemRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_db_system(
        self,
    ) -> Callable[
        [gco_db_system.UpdateDbSystemRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_db_system(
        self,
    ) -> Callable[
        [db_system.DeleteDbSystemRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_goldengate_deployments(
        self,
    ) -> Callable[
        [goldengate_deployment.ListGoldengateDeploymentsRequest],
        Union[
            goldengate_deployment.ListGoldengateDeploymentsResponse,
            Awaitable[goldengate_deployment.ListGoldengateDeploymentsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_goldengate_deployment(
        self,
    ) -> Callable[
        [goldengate_deployment.GetGoldengateDeploymentRequest],
        Union[
            goldengate_deployment.GoldengateDeployment,
            Awaitable[goldengate_deployment.GoldengateDeployment],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_goldengate_deployment(
        self,
    ) -> Callable[
        [gco_goldengate_deployment.CreateGoldengateDeploymentRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_goldengate_deployment(
        self,
    ) -> Callable[
        [gco_goldengate_deployment.UpdateGoldengateDeploymentRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_goldengate_deployment(
        self,
    ) -> Callable[
        [goldengate_deployment.DeleteGoldengateDeploymentRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def stop_goldengate_deployment(
        self,
    ) -> Callable[
        [goldengate_deployment.StopGoldengateDeploymentRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def start_goldengate_deployment(
        self,
    ) -> Callable[
        [goldengate_deployment.StartGoldengateDeploymentRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_goldengate_connections(
        self,
    ) -> Callable[
        [goldengate_connection.ListGoldengateConnectionsRequest],
        Union[
            goldengate_connection.ListGoldengateConnectionsResponse,
            Awaitable[goldengate_connection.ListGoldengateConnectionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_goldengate_connection(
        self,
    ) -> Callable[
        [goldengate_connection.GetGoldengateConnectionRequest],
        Union[
            goldengate_connection.GoldengateConnection,
            Awaitable[goldengate_connection.GoldengateConnection],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_goldengate_connection(
        self,
    ) -> Callable[
        [gco_goldengate_connection.CreateGoldengateConnectionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_goldengate_connection(
        self,
    ) -> Callable[
        [gco_goldengate_connection.UpdateGoldengateConnectionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_goldengate_connection(
        self,
    ) -> Callable[
        [goldengate_connection.DeleteGoldengateConnectionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_goldengate_deployment_versions(
        self,
    ) -> Callable[
        [goldengate_deployment_version.ListGoldengateDeploymentVersionsRequest],
        Union[
            goldengate_deployment_version.ListGoldengateDeploymentVersionsResponse,
            Awaitable[
                goldengate_deployment_version.ListGoldengateDeploymentVersionsResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_goldengate_deployment_types(
        self,
    ) -> Callable[
        [goldengate_deployment_type.ListGoldengateDeploymentTypesRequest],
        Union[
            goldengate_deployment_type.ListGoldengateDeploymentTypesResponse,
            Awaitable[goldengate_deployment_type.ListGoldengateDeploymentTypesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_goldengate_deployment_environments(
        self,
    ) -> Callable[
        [goldengate_deployment_environment.ListGoldengateDeploymentEnvironmentsRequest],
        Union[
            goldengate_deployment_environment.ListGoldengateDeploymentEnvironmentsResponse,
            Awaitable[
                goldengate_deployment_environment.ListGoldengateDeploymentEnvironmentsResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_goldengate_connection_types(
        self,
    ) -> Callable[
        [goldengate_connection_type.ListGoldengateConnectionTypesRequest],
        Union[
            goldengate_connection_type.ListGoldengateConnectionTypesResponse,
            Awaitable[goldengate_connection_type.ListGoldengateConnectionTypesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_db_versions(
        self,
    ) -> Callable[
        [db_version.ListDbVersionsRequest],
        Union[
            db_version.ListDbVersionsResponse,
            Awaitable[db_version.ListDbVersionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_database_character_sets(
        self,
    ) -> Callable[
        [database_character_set.ListDatabaseCharacterSetsRequest],
        Union[
            database_character_set.ListDatabaseCharacterSetsResponse,
            Awaitable[database_character_set.ListDatabaseCharacterSetsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_goldengate_connection_assignments(
        self,
    ) -> Callable[
        [goldengate_connection_assignment.ListGoldengateConnectionAssignmentsRequest],
        Union[
            goldengate_connection_assignment.ListGoldengateConnectionAssignmentsResponse,
            Awaitable[
                goldengate_connection_assignment.ListGoldengateConnectionAssignmentsResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_goldengate_connection_assignment(
        self,
    ) -> Callable[
        [goldengate_connection_assignment.GetGoldengateConnectionAssignmentRequest],
        Union[
            goldengate_connection_assignment.GoldengateConnectionAssignment,
            Awaitable[goldengate_connection_assignment.GoldengateConnectionAssignment],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_goldengate_connection_assignment(
        self,
    ) -> Callable[
        [
            gco_goldengate_connection_assignment.CreateGoldengateConnectionAssignmentRequest
        ],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_goldengate_connection_assignment(
        self,
    ) -> Callable[
        [
            gco_goldengate_connection_assignment.UpdateGoldengateConnectionAssignmentRequest
        ],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_goldengate_connection_assignment(
        self,
    ) -> Callable[
        [goldengate_connection_assignment.DeleteGoldengateConnectionAssignmentRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def test_goldengate_connection_assignment(
        self,
    ) -> Callable[
        [goldengate_connection_assignment.TestGoldengateConnectionAssignmentRequest],
        Union[
            goldengate_connection_assignment.TestGoldengateConnectionAssignmentResponse,
            Awaitable[
                goldengate_connection_assignment.TestGoldengateConnectionAssignmentResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_database_connections(
        self,
    ) -> Callable[
        [database_connection.ListDatabaseConnectionsRequest],
        Union[
            database_connection.ListDatabaseConnectionsResponse,
            Awaitable[database_connection.ListDatabaseConnectionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_database_connection(
        self,
    ) -> Callable[
        [database_connection.GetDatabaseConnectionRequest],
        Union[
            database_connection.DatabaseConnection,
            Awaitable[database_connection.DatabaseConnection],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_database_connection(
        self,
    ) -> Callable[
        [gco_database_connection.CreateDatabaseConnectionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_database_connection(
        self,
    ) -> Callable[
        [gco_database_connection.UpdateDatabaseConnectionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_database_connection(
        self,
    ) -> Callable[
        [database_connection.DeleteDatabaseConnectionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def test_database_connection(
        self,
    ) -> Callable[
        [database_connection.TestDatabaseConnectionRequest],
        Union[
            database_connection.TestDatabaseConnectionResponse,
            Awaitable[database_connection.TestDatabaseConnectionResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def execute_sql(
        self,
    ) -> Callable[
        [gco_execute_sql.ExecuteSqlRequest],
        Union[
            gco_execute_sql.ExecuteSqlResponse,
            Awaitable[gco_execute_sql.ExecuteSqlResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_operations(
        self,
    ) -> Callable[
        [operations_pb2.ListOperationsRequest],
        Union[
            operations_pb2.ListOperationsResponse,
            Awaitable[operations_pb2.ListOperationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_operation(
        self,
    ) -> Callable[
        [operations_pb2.GetOperationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def cancel_operation(
        self,
    ) -> Callable[
        [operations_pb2.CancelOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def delete_operation(
        self,
    ) -> Callable[
        [operations_pb2.DeleteOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def get_location(
        self,
    ) -> Callable[
        [locations_pb2.GetLocationRequest],
        Union[locations_pb2.Location, Awaitable[locations_pb2.Location]],
    ]:
        raise NotImplementedError()

    @property
    def list_locations(
        self,
    ) -> Callable[
        [locations_pb2.ListLocationsRequest],
        Union[
            locations_pb2.ListLocationsResponse,
            Awaitable[locations_pb2.ListLocationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("OracleDatabaseTransport",)
