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

from google.cloud.devtools.cloudbuild_v1 import gapic_version as package_version
from google.cloud.devtools.cloudbuild_v1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.devtools.cloudbuild_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.devtools.cloudbuild_v1._compat import (
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)

_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.api_core
import google.auth  # type: ignore
import google.protobuf
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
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

from google.cloud.devtools.cloudbuild_v1.types import cloudbuild

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class CloudBuildTransport(abc.ABC):
    """Abstract transport class for CloudBuild."""

    AUTH_SCOPES = ("https://www.googleapis.com/auth/cloud-platform",)

    DEFAULT_HOST: str = "cloudbuild.googleapis.com"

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
                 The hostname to connect to (default: 'cloudbuild.googleapis.com').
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
            self.create_build: self._wrap_method(
                self.create_build,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateBuild",
            ),
            self.get_build: self._wrap_method(
                self.get_build,
                default_retry=retries.Retry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetBuild",
            ),
            self.list_builds: self._wrap_method(
                self.list_builds,
                default_retry=retries.Retry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBuilds",
            ),
            self.cancel_build: self._wrap_method(
                self.cancel_build,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CancelBuild",
            ),
            self.retry_build: self._wrap_method(
                self.retry_build,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/RetryBuild",
            ),
            self.approve_build: self._wrap_method(
                self.approve_build,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ApproveBuild",
            ),
            self.create_build_trigger: self._wrap_method(
                self.create_build_trigger,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateBuildTrigger",
            ),
            self.get_build_trigger: self._wrap_method(
                self.get_build_trigger,
                default_retry=retries.Retry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetBuildTrigger",
            ),
            self.list_build_triggers: self._wrap_method(
                self.list_build_triggers,
                default_retry=retries.Retry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBuildTriggers",
            ),
            self.delete_build_trigger: self._wrap_method(
                self.delete_build_trigger,
                default_retry=retries.Retry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteBuildTrigger",
            ),
            self.update_build_trigger: self._wrap_method(
                self.update_build_trigger,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateBuildTrigger",
            ),
            self.run_build_trigger: self._wrap_method(
                self.run_build_trigger,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/RunBuildTrigger",
            ),
            self.receive_git_hub_dot_com_webhook: self._wrap_method(
                self.receive_git_hub_dot_com_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveGitHubDotComWebhook",
            ),
            self.receive_regional_webhook: self._wrap_method(
                self.receive_regional_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveRegionalWebhook",
            ),
            self.receive_webhook: self._wrap_method(
                self.receive_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveWebhook",
            ),
            self.receive_trigger_webhook: self._wrap_method(
                self.receive_trigger_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveTriggerWebhook",
            ),
            self.create_bitbucket_server_config: self._wrap_method(
                self.create_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateBitbucketServerConfig",
            ),
            self.update_bitbucket_server_config: self._wrap_method(
                self.update_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateBitbucketServerConfig",
            ),
            self.get_bitbucket_server_config: self._wrap_method(
                self.get_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetBitbucketServerConfig",
            ),
            self.list_bitbucket_server_configs: self._wrap_method(
                self.list_bitbucket_server_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBitbucketServerConfigs",
            ),
            self.delete_bitbucket_server_config: self._wrap_method(
                self.delete_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteBitbucketServerConfig",
            ),
            self.list_bitbucket_server_repositories: self._wrap_method(
                self.list_bitbucket_server_repositories,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBitbucketServerRepositories",
            ),
            self.remove_bitbucket_server_connected_repository: self._wrap_method(
                self.remove_bitbucket_server_connected_repository,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/RemoveBitbucketServerConnectedRepository",
            ),
            self.batch_create_bitbucket_server_connected_repositories: self._wrap_method(
                self.batch_create_bitbucket_server_connected_repositories,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/BatchCreateBitbucketServerConnectedRepositories",
            ),
            self.create_git_hub_enterprise_config: self._wrap_method(
                self.create_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateGitHubEnterpriseConfig",
            ),
            self.update_git_hub_enterprise_config: self._wrap_method(
                self.update_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateGitHubEnterpriseConfig",
            ),
            self.get_git_hub_enterprise_config: self._wrap_method(
                self.get_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetGitHubEnterpriseConfig",
            ),
            self.list_git_hub_enterprise_configs: self._wrap_method(
                self.list_git_hub_enterprise_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListGitHubEnterpriseConfigs",
            ),
            self.delete_git_hub_enterprise_config: self._wrap_method(
                self.delete_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteGitHubEnterpriseConfig",
            ),
            self.create_worker_pool: self._wrap_method(
                self.create_worker_pool,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateWorkerPool",
            ),
            self.get_worker_pool: self._wrap_method(
                self.get_worker_pool,
                default_retry=retries.Retry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetWorkerPool",
            ),
            self.delete_worker_pool: self._wrap_method(
                self.delete_worker_pool,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteWorkerPool",
            ),
            self.update_worker_pool: self._wrap_method(
                self.update_worker_pool,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateWorkerPool",
            ),
            self.list_worker_pools: self._wrap_method(
                self.list_worker_pools,
                default_retry=retries.Retry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListWorkerPools",
            ),
            self.get_default_service_account: self._wrap_method(
                self.get_default_service_account,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetDefaultServiceAccount",
            ),
            self.cancel_operation: self._wrap_method(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/CancelOperation",
            ),
            self.get_operation: self._wrap_method(
                self.get_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/GetOperation",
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
    def create_build(
        self,
    ) -> Callable[
        [cloudbuild.CreateBuildRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_build(
        self,
    ) -> Callable[
        [cloudbuild.GetBuildRequest],
        Union[cloudbuild.Build, Awaitable[cloudbuild.Build]],
    ]:
        raise NotImplementedError()

    @property
    def list_builds(
        self,
    ) -> Callable[
        [cloudbuild.ListBuildsRequest],
        Union[cloudbuild.ListBuildsResponse, Awaitable[cloudbuild.ListBuildsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def cancel_build(
        self,
    ) -> Callable[
        [cloudbuild.CancelBuildRequest],
        Union[cloudbuild.Build, Awaitable[cloudbuild.Build]],
    ]:
        raise NotImplementedError()

    @property
    def retry_build(
        self,
    ) -> Callable[
        [cloudbuild.RetryBuildRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def approve_build(
        self,
    ) -> Callable[
        [cloudbuild.ApproveBuildRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.CreateBuildTriggerRequest],
        Union[cloudbuild.BuildTrigger, Awaitable[cloudbuild.BuildTrigger]],
    ]:
        raise NotImplementedError()

    @property
    def get_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.GetBuildTriggerRequest],
        Union[cloudbuild.BuildTrigger, Awaitable[cloudbuild.BuildTrigger]],
    ]:
        raise NotImplementedError()

    @property
    def list_build_triggers(
        self,
    ) -> Callable[
        [cloudbuild.ListBuildTriggersRequest],
        Union[
            cloudbuild.ListBuildTriggersResponse,
            Awaitable[cloudbuild.ListBuildTriggersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.DeleteBuildTriggerRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def update_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.UpdateBuildTriggerRequest],
        Union[cloudbuild.BuildTrigger, Awaitable[cloudbuild.BuildTrigger]],
    ]:
        raise NotImplementedError()

    @property
    def run_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.RunBuildTriggerRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def receive_git_hub_dot_com_webhook(
        self,
    ) -> Callable[
        [cloudbuild.WebhookRequest], Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]]
    ]:
        raise NotImplementedError()

    @property
    def receive_regional_webhook(
        self,
    ) -> Callable[
        [cloudbuild.RegionalWebhookRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def receive_webhook(
        self,
    ) -> Callable[
        [cloudbuild.WebhookRequest], Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]]
    ]:
        raise NotImplementedError()

    @property
    def receive_trigger_webhook(
        self,
    ) -> Callable[
        [cloudbuild.ReceiveTriggerWebhookRequest],
        Union[
            cloudbuild.ReceiveTriggerWebhookResponse,
            Awaitable[cloudbuild.ReceiveTriggerWebhookResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.CreateBitbucketServerConfigRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.UpdateBitbucketServerConfigRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.GetBitbucketServerConfigRequest],
        Union[
            cloudbuild.BitbucketServerConfig,
            Awaitable[cloudbuild.BitbucketServerConfig],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_bitbucket_server_configs(
        self,
    ) -> Callable[
        [cloudbuild.ListBitbucketServerConfigsRequest],
        Union[
            cloudbuild.ListBitbucketServerConfigsResponse,
            Awaitable[cloudbuild.ListBitbucketServerConfigsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.DeleteBitbucketServerConfigRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_bitbucket_server_repositories(
        self,
    ) -> Callable[
        [cloudbuild.ListBitbucketServerRepositoriesRequest],
        Union[
            cloudbuild.ListBitbucketServerRepositoriesResponse,
            Awaitable[cloudbuild.ListBitbucketServerRepositoriesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def remove_bitbucket_server_connected_repository(
        self,
    ) -> Callable[
        [cloudbuild.RemoveBitbucketServerConnectedRepositoryRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def batch_create_bitbucket_server_connected_repositories(
        self,
    ) -> Callable[
        [cloudbuild.BatchCreateBitbucketServerConnectedRepositoriesRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.CreateGitHubEnterpriseConfigRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.UpdateGitHubEnterpriseConfigRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.GetGitHubEnterpriseConfigRequest],
        Union[
            cloudbuild.GitHubEnterpriseConfig,
            Awaitable[cloudbuild.GitHubEnterpriseConfig],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_git_hub_enterprise_configs(
        self,
    ) -> Callable[
        [cloudbuild.ListGithubEnterpriseConfigsRequest],
        Union[
            cloudbuild.ListGithubEnterpriseConfigsResponse,
            Awaitable[cloudbuild.ListGithubEnterpriseConfigsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.DeleteGitHubEnterpriseConfigRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_worker_pool(
        self,
    ) -> Callable[
        [cloudbuild.CreateWorkerPoolRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_worker_pool(
        self,
    ) -> Callable[
        [cloudbuild.GetWorkerPoolRequest],
        Union[cloudbuild.WorkerPool, Awaitable[cloudbuild.WorkerPool]],
    ]:
        raise NotImplementedError()

    @property
    def delete_worker_pool(
        self,
    ) -> Callable[
        [cloudbuild.DeleteWorkerPoolRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_worker_pool(
        self,
    ) -> Callable[
        [cloudbuild.UpdateWorkerPoolRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_worker_pools(
        self,
    ) -> Callable[
        [cloudbuild.ListWorkerPoolsRequest],
        Union[
            cloudbuild.ListWorkerPoolsResponse,
            Awaitable[cloudbuild.ListWorkerPoolsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_default_service_account(
        self,
    ) -> Callable[
        [cloudbuild.GetDefaultServiceAccountRequest],
        Union[
            cloudbuild.DefaultServiceAccount,
            Awaitable[cloudbuild.DefaultServiceAccount],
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
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("CloudBuildTransport",)
