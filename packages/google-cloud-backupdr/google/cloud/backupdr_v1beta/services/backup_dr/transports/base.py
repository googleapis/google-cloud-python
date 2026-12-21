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

from google.cloud.backupdr_v1beta import gapic_version as package_version
from google.cloud.backupdr_v1beta._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.backupdr_v1beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.backupdr_v1beta._compat import (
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
from google.iam.v1 import (
    iam_policy_pb2,  # type: ignore
    policy_pb2,  # type: ignore
)
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.backupdr_v1beta.types import (
    appliedautoprotectionpolicy,
    autoprotectionpolicy,
    autoprotectionpolicybinding,
    backupdr,
    backupplan,
    backupplanassociation,
    backupvault,
    bindingmatchingresource,
    datasourcereference,
    restore_template,
    restore_template_execution,
    restore_verification_plan,
    restore_verification_plan_association,
)
from google.cloud.backupdr_v1beta.types import restore_template as gcb_restore_template
from google.cloud.backupdr_v1beta.types import (
    restore_verification_plan as gcb_restore_verification_plan,
)
from google.cloud.backupdr_v1beta.types import (
    restore_verification_plan_association as gcb_restore_verification_plan_association,
)

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class BackupDRTransport(abc.ABC):
    """Abstract transport class for BackupDR."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/cloud-backupdr",
        "https://www.googleapis.com/auth/cloud-platform",
    )

    DEFAULT_HOST: str = "backupdr.googleapis.com"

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
                 The hostname to connect to (default: 'backupdr.googleapis.com').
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
            self.list_management_servers: self._wrap_method(
                self.list_management_servers,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListManagementServers",
            ),
            self.get_management_server: self._wrap_method(
                self.get_management_server,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetManagementServer",
            ),
            self.create_management_server: self._wrap_method(
                self.create_management_server,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateManagementServer",
            ),
            self.delete_management_server: self._wrap_method(
                self.delete_management_server,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteManagementServer",
            ),
            self.create_restore_template: self._wrap_method(
                self.create_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateRestoreTemplate",
            ),
            self.get_restore_template: self._wrap_method(
                self.get_restore_template,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreTemplate",
            ),
            self.list_restore_templates: self._wrap_method(
                self.list_restore_templates,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreTemplates",
            ),
            self.update_restore_template: self._wrap_method(
                self.update_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateRestoreTemplate",
            ),
            self.delete_restore_template: self._wrap_method(
                self.delete_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreTemplate",
            ),
            self.run_restore_template: self._wrap_method(
                self.run_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/RunRestoreTemplate",
            ),
            self.get_restore_template_execution: self._wrap_method(
                self.get_restore_template_execution,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreTemplateExecution",
            ),
            self.list_restore_template_executions: self._wrap_method(
                self.list_restore_template_executions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreTemplateExecutions",
            ),
            self.trigger_restore_cleanup: self._wrap_method(
                self.trigger_restore_cleanup,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/TriggerRestoreCleanup",
            ),
            self.create_restore_verification_plan: self._wrap_method(
                self.create_restore_verification_plan,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateRestoreVerificationPlan",
            ),
            self.create_restore_verification_plan_association: self._wrap_method(
                self.create_restore_verification_plan_association,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateRestoreVerificationPlanAssociation",
            ),
            self.get_restore_verification_plan_association: self._wrap_method(
                self.get_restore_verification_plan_association,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreVerificationPlanAssociation",
            ),
            self.list_restore_verification_plan_associations: self._wrap_method(
                self.list_restore_verification_plan_associations,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreVerificationPlanAssociations",
            ),
            self.delete_restore_verification_plan_association: self._wrap_method(
                self.delete_restore_verification_plan_association,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreVerificationPlanAssociation",
            ),
            self.trigger_restore_verification: self._wrap_method(
                self.trigger_restore_verification,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/TriggerRestoreVerification",
            ),
            self.get_restore_verification_plan: self._wrap_method(
                self.get_restore_verification_plan,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreVerificationPlan",
            ),
            self.list_restore_verification_plans: self._wrap_method(
                self.list_restore_verification_plans,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreVerificationPlans",
            ),
            self.delete_restore_verification_plan: self._wrap_method(
                self.delete_restore_verification_plan,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreVerificationPlan",
            ),
            self.create_backup_vault: self._wrap_method(
                self.create_backup_vault,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateBackupVault",
            ),
            self.list_backup_vaults: self._wrap_method(
                self.list_backup_vaults,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupVaults",
            ),
            self.fetch_usable_backup_vaults: self._wrap_method(
                self.fetch_usable_backup_vaults,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchUsableBackupVaults",
            ),
            self.get_backup_vault: self._wrap_method(
                self.get_backup_vault,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupVault",
            ),
            self.update_backup_vault: self._wrap_method(
                self.update_backup_vault,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackupVault",
            ),
            self.delete_backup_vault: self._wrap_method(
                self.delete_backup_vault,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackupVault",
            ),
            self.list_data_sources: self._wrap_method(
                self.list_data_sources,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListDataSources",
            ),
            self.get_data_source: self._wrap_method(
                self.get_data_source,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetDataSource",
            ),
            self.update_data_source: self._wrap_method(
                self.update_data_source,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateDataSource",
            ),
            self.list_backups: self._wrap_method(
                self.list_backups,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackups",
            ),
            self.fetch_backups_for_resource_type: self._wrap_method(
                self.fetch_backups_for_resource_type,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchBackupsForResourceType",
            ),
            self.get_backup: self._wrap_method(
                self.get_backup,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackup",
            ),
            self.update_backup: self._wrap_method(
                self.update_backup,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackup",
            ),
            self.delete_backup: self._wrap_method(
                self.delete_backup,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackup",
            ),
            self.restore_backup: self._wrap_method(
                self.restore_backup,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/RestoreBackup",
            ),
            self.create_backup_plan: self._wrap_method(
                self.create_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateBackupPlan",
            ),
            self.update_backup_plan: self._wrap_method(
                self.update_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackupPlan",
            ),
            self.get_backup_plan: self._wrap_method(
                self.get_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupPlan",
            ),
            self.list_backup_plans: self._wrap_method(
                self.list_backup_plans,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupPlans",
            ),
            self.delete_backup_plan: self._wrap_method(
                self.delete_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackupPlan",
            ),
            self.get_backup_plan_revision: self._wrap_method(
                self.get_backup_plan_revision,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupPlanRevision",
            ),
            self.list_backup_plan_revisions: self._wrap_method(
                self.list_backup_plan_revisions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupPlanRevisions",
            ),
            self.create_backup_plan_association: self._wrap_method(
                self.create_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateBackupPlanAssociation",
            ),
            self.update_backup_plan_association: self._wrap_method(
                self.update_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackupPlanAssociation",
            ),
            self.get_backup_plan_association: self._wrap_method(
                self.get_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupPlanAssociation",
            ),
            self.list_backup_plan_associations: self._wrap_method(
                self.list_backup_plan_associations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupPlanAssociations",
            ),
            self.fetch_backup_plan_associations_for_resource_type: self._wrap_method(
                self.fetch_backup_plan_associations_for_resource_type,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchBackupPlanAssociationsForResourceType",
            ),
            self.delete_backup_plan_association: self._wrap_method(
                self.delete_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackupPlanAssociation",
            ),
            self.trigger_backup: self._wrap_method(
                self.trigger_backup,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/TriggerBackup",
            ),
            self.get_data_source_reference: self._wrap_method(
                self.get_data_source_reference,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetDataSourceReference",
            ),
            self.list_data_source_references: self._wrap_method(
                self.list_data_source_references,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListDataSourceReferences",
            ),
            self.fetch_data_source_references_for_resource_type: self._wrap_method(
                self.fetch_data_source_references_for_resource_type,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchDataSourceReferencesForResourceType",
            ),
            self.initialize_service: self._wrap_method(
                self.initialize_service,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/InitializeService",
            ),
            self.create_auto_protection_policy: self._wrap_method(
                self.create_auto_protection_policy,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateAutoProtectionPolicy",
            ),
            self.list_auto_protection_policies: self._wrap_method(
                self.list_auto_protection_policies,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListAutoProtectionPolicies",
            ),
            self.get_auto_protection_policy: self._wrap_method(
                self.get_auto_protection_policy,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetAutoProtectionPolicy",
            ),
            self.update_auto_protection_policy: self._wrap_method(
                self.update_auto_protection_policy,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateAutoProtectionPolicy",
            ),
            self.delete_auto_protection_policy: self._wrap_method(
                self.delete_auto_protection_policy,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteAutoProtectionPolicy",
            ),
            self.create_auto_protection_policy_binding: self._wrap_method(
                self.create_auto_protection_policy_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateAutoProtectionPolicyBinding",
            ),
            self.get_auto_protection_policy_binding: self._wrap_method(
                self.get_auto_protection_policy_binding,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetAutoProtectionPolicyBinding",
            ),
            self.list_auto_protection_policy_bindings: self._wrap_method(
                self.list_auto_protection_policy_bindings,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListAutoProtectionPolicyBindings",
            ),
            self.list_applied_auto_protection_policies: self._wrap_method(
                self.list_applied_auto_protection_policies,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListAppliedAutoProtectionPolicies",
            ),
            self.initiate_delete_auto_protection_policy_binding: self._wrap_method(
                self.initiate_delete_auto_protection_policy_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/InitiateDeleteAutoProtectionPolicyBinding",
            ),
            self.get_binding_matching_resource: self._wrap_method(
                self.get_binding_matching_resource,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBindingMatchingResource",
            ),
            self.list_binding_matching_resources: self._wrap_method(
                self.list_binding_matching_resources,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBindingMatchingResources",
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
            self.get_iam_policy: self._wrap_method(
                self.get_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/GetIamPolicy",
            ),
            self.set_iam_policy: self._wrap_method(
                self.set_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/SetIamPolicy",
            ),
            self.test_iam_permissions: self._wrap_method(
                self.test_iam_permissions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/TestIamPermissions",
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
    def list_management_servers(
        self,
    ) -> Callable[
        [backupdr.ListManagementServersRequest],
        Union[
            backupdr.ListManagementServersResponse,
            Awaitable[backupdr.ListManagementServersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_management_server(
        self,
    ) -> Callable[
        [backupdr.GetManagementServerRequest],
        Union[backupdr.ManagementServer, Awaitable[backupdr.ManagementServer]],
    ]:
        raise NotImplementedError()

    @property
    def create_management_server(
        self,
    ) -> Callable[
        [backupdr.CreateManagementServerRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_management_server(
        self,
    ) -> Callable[
        [backupdr.DeleteManagementServerRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_restore_template(
        self,
    ) -> Callable[
        [gcb_restore_template.CreateRestoreTemplateRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_restore_template(
        self,
    ) -> Callable[
        [restore_template.GetRestoreTemplateRequest],
        Union[
            restore_template.RestoreTemplate,
            Awaitable[restore_template.RestoreTemplate],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_restore_templates(
        self,
    ) -> Callable[
        [restore_template.ListRestoreTemplatesRequest],
        Union[
            restore_template.ListRestoreTemplatesResponse,
            Awaitable[restore_template.ListRestoreTemplatesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_restore_template(
        self,
    ) -> Callable[
        [gcb_restore_template.UpdateRestoreTemplateRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_restore_template(
        self,
    ) -> Callable[
        [restore_template.DeleteRestoreTemplateRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def run_restore_template(
        self,
    ) -> Callable[
        [restore_template.RunRestoreTemplateRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_restore_template_execution(
        self,
    ) -> Callable[
        [restore_template_execution.GetRestoreTemplateExecutionRequest],
        Union[
            restore_template_execution.RestoreTemplateExecution,
            Awaitable[restore_template_execution.RestoreTemplateExecution],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_restore_template_executions(
        self,
    ) -> Callable[
        [restore_template_execution.ListRestoreTemplateExecutionsRequest],
        Union[
            restore_template_execution.ListRestoreTemplateExecutionsResponse,
            Awaitable[restore_template_execution.ListRestoreTemplateExecutionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def trigger_restore_cleanup(
        self,
    ) -> Callable[
        [restore_template_execution.TriggerRestoreCleanupRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_restore_verification_plan(
        self,
    ) -> Callable[
        [gcb_restore_verification_plan.CreateRestoreVerificationPlanRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_restore_verification_plan_association(
        self,
    ) -> Callable[
        [
            gcb_restore_verification_plan_association.CreateRestoreVerificationPlanAssociationRequest
        ],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_restore_verification_plan_association(
        self,
    ) -> Callable[
        [
            restore_verification_plan_association.GetRestoreVerificationPlanAssociationRequest
        ],
        Union[
            restore_verification_plan_association.RestoreVerificationPlanAssociation,
            Awaitable[
                restore_verification_plan_association.RestoreVerificationPlanAssociation
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_restore_verification_plan_associations(
        self,
    ) -> Callable[
        [
            restore_verification_plan_association.ListRestoreVerificationPlanAssociationsRequest
        ],
        Union[
            restore_verification_plan_association.ListRestoreVerificationPlanAssociationsResponse,
            Awaitable[
                restore_verification_plan_association.ListRestoreVerificationPlanAssociationsResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_restore_verification_plan_association(
        self,
    ) -> Callable[
        [
            restore_verification_plan_association.DeleteRestoreVerificationPlanAssociationRequest
        ],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def trigger_restore_verification(
        self,
    ) -> Callable[
        [restore_verification_plan_association.TriggerRestoreVerificationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_restore_verification_plan(
        self,
    ) -> Callable[
        [restore_verification_plan.GetRestoreVerificationPlanRequest],
        Union[
            restore_verification_plan.RestoreVerificationPlan,
            Awaitable[restore_verification_plan.RestoreVerificationPlan],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_restore_verification_plans(
        self,
    ) -> Callable[
        [restore_verification_plan.ListRestoreVerificationPlansRequest],
        Union[
            restore_verification_plan.ListRestoreVerificationPlansResponse,
            Awaitable[restore_verification_plan.ListRestoreVerificationPlansResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_restore_verification_plan(
        self,
    ) -> Callable[
        [restore_verification_plan.DeleteRestoreVerificationPlanRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_backup_vault(
        self,
    ) -> Callable[
        [backupvault.CreateBackupVaultRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_backup_vaults(
        self,
    ) -> Callable[
        [backupvault.ListBackupVaultsRequest],
        Union[
            backupvault.ListBackupVaultsResponse,
            Awaitable[backupvault.ListBackupVaultsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def fetch_usable_backup_vaults(
        self,
    ) -> Callable[
        [backupvault.FetchUsableBackupVaultsRequest],
        Union[
            backupvault.FetchUsableBackupVaultsResponse,
            Awaitable[backupvault.FetchUsableBackupVaultsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_backup_vault(
        self,
    ) -> Callable[
        [backupvault.GetBackupVaultRequest],
        Union[backupvault.BackupVault, Awaitable[backupvault.BackupVault]],
    ]:
        raise NotImplementedError()

    @property
    def update_backup_vault(
        self,
    ) -> Callable[
        [backupvault.UpdateBackupVaultRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_backup_vault(
        self,
    ) -> Callable[
        [backupvault.DeleteBackupVaultRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_data_sources(
        self,
    ) -> Callable[
        [backupvault.ListDataSourcesRequest],
        Union[
            backupvault.ListDataSourcesResponse,
            Awaitable[backupvault.ListDataSourcesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_data_source(
        self,
    ) -> Callable[
        [backupvault.GetDataSourceRequest],
        Union[backupvault.DataSource, Awaitable[backupvault.DataSource]],
    ]:
        raise NotImplementedError()

    @property
    def update_data_source(
        self,
    ) -> Callable[
        [backupvault.UpdateDataSourceRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_backups(
        self,
    ) -> Callable[
        [backupvault.ListBackupsRequest],
        Union[
            backupvault.ListBackupsResponse, Awaitable[backupvault.ListBackupsResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def fetch_backups_for_resource_type(
        self,
    ) -> Callable[
        [backupvault.FetchBackupsForResourceTypeRequest],
        Union[
            backupvault.FetchBackupsForResourceTypeResponse,
            Awaitable[backupvault.FetchBackupsForResourceTypeResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_backup(
        self,
    ) -> Callable[
        [backupvault.GetBackupRequest],
        Union[backupvault.Backup, Awaitable[backupvault.Backup]],
    ]:
        raise NotImplementedError()

    @property
    def update_backup(
        self,
    ) -> Callable[
        [backupvault.UpdateBackupRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_backup(
        self,
    ) -> Callable[
        [backupvault.DeleteBackupRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def restore_backup(
        self,
    ) -> Callable[
        [backupvault.RestoreBackupRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_backup_plan(
        self,
    ) -> Callable[
        [backupplan.CreateBackupPlanRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_backup_plan(
        self,
    ) -> Callable[
        [backupplan.UpdateBackupPlanRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_backup_plan(
        self,
    ) -> Callable[
        [backupplan.GetBackupPlanRequest],
        Union[backupplan.BackupPlan, Awaitable[backupplan.BackupPlan]],
    ]:
        raise NotImplementedError()

    @property
    def list_backup_plans(
        self,
    ) -> Callable[
        [backupplan.ListBackupPlansRequest],
        Union[
            backupplan.ListBackupPlansResponse,
            Awaitable[backupplan.ListBackupPlansResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_backup_plan(
        self,
    ) -> Callable[
        [backupplan.DeleteBackupPlanRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_backup_plan_revision(
        self,
    ) -> Callable[
        [backupplan.GetBackupPlanRevisionRequest],
        Union[backupplan.BackupPlanRevision, Awaitable[backupplan.BackupPlanRevision]],
    ]:
        raise NotImplementedError()

    @property
    def list_backup_plan_revisions(
        self,
    ) -> Callable[
        [backupplan.ListBackupPlanRevisionsRequest],
        Union[
            backupplan.ListBackupPlanRevisionsResponse,
            Awaitable[backupplan.ListBackupPlanRevisionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.CreateBackupPlanAssociationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.UpdateBackupPlanAssociationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.GetBackupPlanAssociationRequest],
        Union[
            backupplanassociation.BackupPlanAssociation,
            Awaitable[backupplanassociation.BackupPlanAssociation],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_backup_plan_associations(
        self,
    ) -> Callable[
        [backupplanassociation.ListBackupPlanAssociationsRequest],
        Union[
            backupplanassociation.ListBackupPlanAssociationsResponse,
            Awaitable[backupplanassociation.ListBackupPlanAssociationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def fetch_backup_plan_associations_for_resource_type(
        self,
    ) -> Callable[
        [backupplanassociation.FetchBackupPlanAssociationsForResourceTypeRequest],
        Union[
            backupplanassociation.FetchBackupPlanAssociationsForResourceTypeResponse,
            Awaitable[
                backupplanassociation.FetchBackupPlanAssociationsForResourceTypeResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.DeleteBackupPlanAssociationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def trigger_backup(
        self,
    ) -> Callable[
        [backupplanassociation.TriggerBackupRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_data_source_reference(
        self,
    ) -> Callable[
        [datasourcereference.GetDataSourceReferenceRequest],
        Union[
            datasourcereference.DataSourceReference,
            Awaitable[datasourcereference.DataSourceReference],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_data_source_references(
        self,
    ) -> Callable[
        [datasourcereference.ListDataSourceReferencesRequest],
        Union[
            datasourcereference.ListDataSourceReferencesResponse,
            Awaitable[datasourcereference.ListDataSourceReferencesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def fetch_data_source_references_for_resource_type(
        self,
    ) -> Callable[
        [datasourcereference.FetchDataSourceReferencesForResourceTypeRequest],
        Union[
            datasourcereference.FetchDataSourceReferencesForResourceTypeResponse,
            Awaitable[
                datasourcereference.FetchDataSourceReferencesForResourceTypeResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def initialize_service(
        self,
    ) -> Callable[
        [backupdr.InitializeServiceRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.CreateAutoProtectionPolicyRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_auto_protection_policies(
        self,
    ) -> Callable[
        [autoprotectionpolicy.ListAutoProtectionPoliciesRequest],
        Union[
            autoprotectionpolicy.ListAutoProtectionPoliciesResponse,
            Awaitable[autoprotectionpolicy.ListAutoProtectionPoliciesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.GetAutoProtectionPolicyRequest],
        Union[
            autoprotectionpolicy.AutoProtectionPolicy,
            Awaitable[autoprotectionpolicy.AutoProtectionPolicy],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.UpdateAutoProtectionPolicyRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.DeleteAutoProtectionPolicyRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_auto_protection_policy_binding(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.CreateAutoProtectionPolicyBindingRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_auto_protection_policy_binding(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.GetAutoProtectionPolicyBindingRequest],
        Union[
            autoprotectionpolicybinding.AutoProtectionPolicyBinding,
            Awaitable[autoprotectionpolicybinding.AutoProtectionPolicyBinding],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_auto_protection_policy_bindings(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.ListAutoProtectionPolicyBindingsRequest],
        Union[
            autoprotectionpolicybinding.ListAutoProtectionPolicyBindingsResponse,
            Awaitable[
                autoprotectionpolicybinding.ListAutoProtectionPolicyBindingsResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_applied_auto_protection_policies(
        self,
    ) -> Callable[
        [appliedautoprotectionpolicy.ListAppliedAutoProtectionPoliciesRequest],
        Union[
            appliedautoprotectionpolicy.ListAppliedAutoProtectionPoliciesResponse,
            Awaitable[
                appliedautoprotectionpolicy.ListAppliedAutoProtectionPoliciesResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def initiate_delete_auto_protection_policy_binding(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.InitiateDeleteAutoProtectionPolicyBindingRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_binding_matching_resource(
        self,
    ) -> Callable[
        [bindingmatchingresource.GetBindingMatchingResourceRequest],
        Union[
            bindingmatchingresource.BindingMatchingResource,
            Awaitable[bindingmatchingresource.BindingMatchingResource],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_binding_matching_resources(
        self,
    ) -> Callable[
        [bindingmatchingresource.ListBindingMatchingResourcesRequest],
        Union[
            bindingmatchingresource.ListBindingMatchingResourcesResponse,
            Awaitable[bindingmatchingresource.ListBindingMatchingResourcesResponse],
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
    def set_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.SetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def get_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.GetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def test_iam_permissions(
        self,
    ) -> Callable[
        [iam_policy_pb2.TestIamPermissionsRequest],
        Union[
            iam_policy_pb2.TestIamPermissionsResponse,
            Awaitable[iam_policy_pb2.TestIamPermissionsResponse],
        ],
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


__all__ = ("BackupDRTransport",)
