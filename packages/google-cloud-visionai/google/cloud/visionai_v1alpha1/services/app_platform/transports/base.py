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

from google.cloud.visionai_v1alpha1 import gapic_version as package_version
from google.cloud.visionai_v1alpha1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.visionai_v1alpha1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.visionai_v1alpha1._compat import (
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

from google.cloud.visionai_v1alpha1.types import platform

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class AppPlatformTransport(abc.ABC):
    """Abstract transport class for AppPlatform."""

    AUTH_SCOPES = ("https://www.googleapis.com/auth/cloud-platform",)

    DEFAULT_HOST: str = "visionai.googleapis.com"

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
                 The hostname to connect to (default: 'visionai.googleapis.com').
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
            self.list_applications: self._wrap_method(
                self.list_applications,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/ListApplications",
            ),
            self.get_application: self._wrap_method(
                self.get_application,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/GetApplication",
            ),
            self.create_application: self._wrap_method(
                self.create_application,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/CreateApplication",
            ),
            self.update_application: self._wrap_method(
                self.update_application,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/UpdateApplication",
            ),
            self.delete_application: self._wrap_method(
                self.delete_application,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/DeleteApplication",
            ),
            self.deploy_application: self._wrap_method(
                self.deploy_application,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/DeployApplication",
            ),
            self.undeploy_application: self._wrap_method(
                self.undeploy_application,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/UndeployApplication",
            ),
            self.add_application_stream_input: self._wrap_method(
                self.add_application_stream_input,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/AddApplicationStreamInput",
            ),
            self.remove_application_stream_input: self._wrap_method(
                self.remove_application_stream_input,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/RemoveApplicationStreamInput",
            ),
            self.update_application_stream_input: self._wrap_method(
                self.update_application_stream_input,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/UpdateApplicationStreamInput",
            ),
            self.list_instances: self._wrap_method(
                self.list_instances,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/ListInstances",
            ),
            self.get_instance: self._wrap_method(
                self.get_instance,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/GetInstance",
            ),
            self.create_application_instances: self._wrap_method(
                self.create_application_instances,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/CreateApplicationInstances",
            ),
            self.delete_application_instances: self._wrap_method(
                self.delete_application_instances,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/DeleteApplicationInstances",
            ),
            self.update_application_instances: self._wrap_method(
                self.update_application_instances,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/UpdateApplicationInstances",
            ),
            self.list_drafts: self._wrap_method(
                self.list_drafts,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/ListDrafts",
            ),
            self.get_draft: self._wrap_method(
                self.get_draft,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/GetDraft",
            ),
            self.create_draft: self._wrap_method(
                self.create_draft,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/CreateDraft",
            ),
            self.update_draft: self._wrap_method(
                self.update_draft,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/UpdateDraft",
            ),
            self.delete_draft: self._wrap_method(
                self.delete_draft,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/DeleteDraft",
            ),
            self.list_processors: self._wrap_method(
                self.list_processors,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/ListProcessors",
            ),
            self.list_prebuilt_processors: self._wrap_method(
                self.list_prebuilt_processors,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/ListPrebuiltProcessors",
            ),
            self.get_processor: self._wrap_method(
                self.get_processor,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/GetProcessor",
            ),
            self.create_processor: self._wrap_method(
                self.create_processor,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/CreateProcessor",
            ),
            self.update_processor: self._wrap_method(
                self.update_processor,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/UpdateProcessor",
            ),
            self.delete_processor: self._wrap_method(
                self.delete_processor,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.AppPlatform/DeleteProcessor",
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
    def list_applications(
        self,
    ) -> Callable[
        [platform.ListApplicationsRequest],
        Union[
            platform.ListApplicationsResponse,
            Awaitable[platform.ListApplicationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_application(
        self,
    ) -> Callable[
        [platform.GetApplicationRequest],
        Union[platform.Application, Awaitable[platform.Application]],
    ]:
        raise NotImplementedError()

    @property
    def create_application(
        self,
    ) -> Callable[
        [platform.CreateApplicationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_application(
        self,
    ) -> Callable[
        [platform.UpdateApplicationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_application(
        self,
    ) -> Callable[
        [platform.DeleteApplicationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def deploy_application(
        self,
    ) -> Callable[
        [platform.DeployApplicationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def undeploy_application(
        self,
    ) -> Callable[
        [platform.UndeployApplicationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def add_application_stream_input(
        self,
    ) -> Callable[
        [platform.AddApplicationStreamInputRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def remove_application_stream_input(
        self,
    ) -> Callable[
        [platform.RemoveApplicationStreamInputRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_application_stream_input(
        self,
    ) -> Callable[
        [platform.UpdateApplicationStreamInputRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_instances(
        self,
    ) -> Callable[
        [platform.ListInstancesRequest],
        Union[
            platform.ListInstancesResponse, Awaitable[platform.ListInstancesResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_instance(
        self,
    ) -> Callable[
        [platform.GetInstanceRequest],
        Union[platform.Instance, Awaitable[platform.Instance]],
    ]:
        raise NotImplementedError()

    @property
    def create_application_instances(
        self,
    ) -> Callable[
        [platform.CreateApplicationInstancesRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_application_instances(
        self,
    ) -> Callable[
        [platform.DeleteApplicationInstancesRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_application_instances(
        self,
    ) -> Callable[
        [platform.UpdateApplicationInstancesRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_drafts(
        self,
    ) -> Callable[
        [platform.ListDraftsRequest],
        Union[platform.ListDraftsResponse, Awaitable[platform.ListDraftsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def get_draft(
        self,
    ) -> Callable[
        [platform.GetDraftRequest], Union[platform.Draft, Awaitable[platform.Draft]]
    ]:
        raise NotImplementedError()

    @property
    def create_draft(
        self,
    ) -> Callable[
        [platform.CreateDraftRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_draft(
        self,
    ) -> Callable[
        [platform.UpdateDraftRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_draft(
        self,
    ) -> Callable[
        [platform.DeleteDraftRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_processors(
        self,
    ) -> Callable[
        [platform.ListProcessorsRequest],
        Union[
            platform.ListProcessorsResponse, Awaitable[platform.ListProcessorsResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_prebuilt_processors(
        self,
    ) -> Callable[
        [platform.ListPrebuiltProcessorsRequest],
        Union[
            platform.ListPrebuiltProcessorsResponse,
            Awaitable[platform.ListPrebuiltProcessorsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_processor(
        self,
    ) -> Callable[
        [platform.GetProcessorRequest],
        Union[platform.Processor, Awaitable[platform.Processor]],
    ]:
        raise NotImplementedError()

    @property
    def create_processor(
        self,
    ) -> Callable[
        [platform.CreateProcessorRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_processor(
        self,
    ) -> Callable[
        [platform.UpdateProcessorRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_processor(
        self,
    ) -> Callable[
        [platform.DeleteProcessorRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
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


__all__ = ("AppPlatformTransport",)
