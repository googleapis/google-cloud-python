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

from google.cloud.storage_control_v2 import gapic_version as package_version
from google.cloud.storage_control_v2._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.storage_control_v2._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.storage_control_v2._compat import (
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)

_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.api_core
import google.auth  # type: ignore
import google.iam.v1.iam_policy_pb2 as iam_policy_pb2  # type: ignore
import google.iam.v1.policy_pb2 as policy_pb2  # type: ignore
import google.protobuf
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, operations_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.storage_control_v2.types import storage_control

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class StorageControlTransport(abc.ABC):
    """Abstract transport class for StorageControl."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/cloud-platform",
        "https://www.googleapis.com/auth/cloud-platform.read-only",
        "https://www.googleapis.com/auth/devstorage.full_control",
        "https://www.googleapis.com/auth/devstorage.read_only",
        "https://www.googleapis.com/auth/devstorage.read_write",
    )

    DEFAULT_HOST: str = "storage.googleapis.com"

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
                 The hostname to connect to (default: 'storage.googleapis.com').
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
            self.create_folder: self._wrap_method(
                self.create_folder,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/CreateFolder",
            ),
            self.delete_folder: self._wrap_method(
                self.delete_folder,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/DeleteFolder",
            ),
            self.get_folder: self._wrap_method(
                self.get_folder,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetFolder",
            ),
            self.list_folders: self._wrap_method(
                self.list_folders,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ListFolders",
            ),
            self.rename_folder: self._wrap_method(
                self.rename_folder,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/RenameFolder",
            ),
            self.delete_folder_recursive: self._wrap_method(
                self.delete_folder_recursive,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/DeleteFolderRecursive",
            ),
            self.get_storage_layout: self._wrap_method(
                self.get_storage_layout,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetStorageLayout",
            ),
            self.create_managed_folder: self._wrap_method(
                self.create_managed_folder,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/CreateManagedFolder",
            ),
            self.delete_managed_folder: self._wrap_method(
                self.delete_managed_folder,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/DeleteManagedFolder",
            ),
            self.get_managed_folder: self._wrap_method(
                self.get_managed_folder,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetManagedFolder",
            ),
            self.list_managed_folders: self._wrap_method(
                self.list_managed_folders,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ListManagedFolders",
            ),
            self.update_managed_folder: self._wrap_method(
                self.update_managed_folder,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/UpdateManagedFolder",
            ),
            self.create_anywhere_cache: self._wrap_method(
                self.create_anywhere_cache,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/CreateAnywhereCache",
            ),
            self.update_anywhere_cache: self._wrap_method(
                self.update_anywhere_cache,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/UpdateAnywhereCache",
            ),
            self.disable_anywhere_cache: self._wrap_method(
                self.disable_anywhere_cache,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/DisableAnywhereCache",
            ),
            self.pause_anywhere_cache: self._wrap_method(
                self.pause_anywhere_cache,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/PauseAnywhereCache",
            ),
            self.resume_anywhere_cache: self._wrap_method(
                self.resume_anywhere_cache,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ResumeAnywhereCache",
            ),
            self.get_anywhere_cache: self._wrap_method(
                self.get_anywhere_cache,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetAnywhereCache",
            ),
            self.list_anywhere_caches: self._wrap_method(
                self.list_anywhere_caches,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ListAnywhereCaches",
            ),
            self.create_rapid_cache: self._wrap_method(
                self.create_rapid_cache,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/CreateRapidCache",
            ),
            self.update_rapid_cache: self._wrap_method(
                self.update_rapid_cache,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/UpdateRapidCache",
            ),
            self.disable_rapid_cache: self._wrap_method(
                self.disable_rapid_cache,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/DisableRapidCache",
            ),
            self.get_rapid_cache: self._wrap_method(
                self.get_rapid_cache,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetRapidCache",
            ),
            self.list_rapid_caches: self._wrap_method(
                self.list_rapid_caches,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ListRapidCaches",
            ),
            self.get_project_intelligence_config: self._wrap_method(
                self.get_project_intelligence_config,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetProjectIntelligenceConfig",
            ),
            self.update_project_intelligence_config: self._wrap_method(
                self.update_project_intelligence_config,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/UpdateProjectIntelligenceConfig",
            ),
            self.get_folder_intelligence_config: self._wrap_method(
                self.get_folder_intelligence_config,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetFolderIntelligenceConfig",
            ),
            self.update_folder_intelligence_config: self._wrap_method(
                self.update_folder_intelligence_config,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/UpdateFolderIntelligenceConfig",
            ),
            self.get_organization_intelligence_config: self._wrap_method(
                self.get_organization_intelligence_config,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetOrganizationIntelligenceConfig",
            ),
            self.update_organization_intelligence_config: self._wrap_method(
                self.update_organization_intelligence_config,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/UpdateOrganizationIntelligenceConfig",
            ),
            self.get_iam_policy: self._wrap_method(
                self.get_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetIamPolicy",
            ),
            self.set_iam_policy: self._wrap_method(
                self.set_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/SetIamPolicy",
            ),
            self.test_iam_permissions: self._wrap_method(
                self.test_iam_permissions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/TestIamPermissions",
            ),
            self.get_intelligence_finding: self._wrap_method(
                self.get_intelligence_finding,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetIntelligenceFinding",
            ),
            self.list_intelligence_findings: self._wrap_method(
                self.list_intelligence_findings,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ListIntelligenceFindings",
            ),
            self.summarize_intelligence_findings: self._wrap_method(
                self.summarize_intelligence_findings,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/SummarizeIntelligenceFindings",
            ),
            self.get_intelligence_finding_revision: self._wrap_method(
                self.get_intelligence_finding_revision,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/GetIntelligenceFindingRevision",
            ),
            self.list_intelligence_finding_revisions: self._wrap_method(
                self.list_intelligence_finding_revisions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.InternalServerError,
                        core_exceptions.ResourceExhausted,
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ListIntelligenceFindingRevisions",
            ),
            self.view_object_full_context: self._wrap_method(
                self.view_object_full_context,
                default_timeout=None,
                client_info=client_info,
                method_name="google.storage.control.v2.StorageControl/ViewObjectFullContext",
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
    def create_folder(
        self,
    ) -> Callable[
        [storage_control.CreateFolderRequest],
        Union[storage_control.Folder, Awaitable[storage_control.Folder]],
    ]:
        raise NotImplementedError()

    @property
    def delete_folder(
        self,
    ) -> Callable[
        [storage_control.DeleteFolderRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def get_folder(
        self,
    ) -> Callable[
        [storage_control.GetFolderRequest],
        Union[storage_control.Folder, Awaitable[storage_control.Folder]],
    ]:
        raise NotImplementedError()

    @property
    def list_folders(
        self,
    ) -> Callable[
        [storage_control.ListFoldersRequest],
        Union[
            storage_control.ListFoldersResponse,
            Awaitable[storage_control.ListFoldersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def rename_folder(
        self,
    ) -> Callable[
        [storage_control.RenameFolderRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_folder_recursive(
        self,
    ) -> Callable[
        [storage_control.DeleteFolderRecursiveRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_storage_layout(
        self,
    ) -> Callable[
        [storage_control.GetStorageLayoutRequest],
        Union[storage_control.StorageLayout, Awaitable[storage_control.StorageLayout]],
    ]:
        raise NotImplementedError()

    @property
    def create_managed_folder(
        self,
    ) -> Callable[
        [storage_control.CreateManagedFolderRequest],
        Union[storage_control.ManagedFolder, Awaitable[storage_control.ManagedFolder]],
    ]:
        raise NotImplementedError()

    @property
    def delete_managed_folder(
        self,
    ) -> Callable[
        [storage_control.DeleteManagedFolderRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def get_managed_folder(
        self,
    ) -> Callable[
        [storage_control.GetManagedFolderRequest],
        Union[storage_control.ManagedFolder, Awaitable[storage_control.ManagedFolder]],
    ]:
        raise NotImplementedError()

    @property
    def list_managed_folders(
        self,
    ) -> Callable[
        [storage_control.ListManagedFoldersRequest],
        Union[
            storage_control.ListManagedFoldersResponse,
            Awaitable[storage_control.ListManagedFoldersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_managed_folder(
        self,
    ) -> Callable[
        [storage_control.UpdateManagedFolderRequest],
        Union[storage_control.ManagedFolder, Awaitable[storage_control.ManagedFolder]],
    ]:
        raise NotImplementedError()

    @property
    def create_anywhere_cache(
        self,
    ) -> Callable[
        [storage_control.CreateAnywhereCacheRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_anywhere_cache(
        self,
    ) -> Callable[
        [storage_control.UpdateAnywhereCacheRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def disable_anywhere_cache(
        self,
    ) -> Callable[
        [storage_control.DisableAnywhereCacheRequest],
        Union[storage_control.AnywhereCache, Awaitable[storage_control.AnywhereCache]],
    ]:
        raise NotImplementedError()

    @property
    def pause_anywhere_cache(
        self,
    ) -> Callable[
        [storage_control.PauseAnywhereCacheRequest],
        Union[storage_control.AnywhereCache, Awaitable[storage_control.AnywhereCache]],
    ]:
        raise NotImplementedError()

    @property
    def resume_anywhere_cache(
        self,
    ) -> Callable[
        [storage_control.ResumeAnywhereCacheRequest],
        Union[storage_control.AnywhereCache, Awaitable[storage_control.AnywhereCache]],
    ]:
        raise NotImplementedError()

    @property
    def get_anywhere_cache(
        self,
    ) -> Callable[
        [storage_control.GetAnywhereCacheRequest],
        Union[storage_control.AnywhereCache, Awaitable[storage_control.AnywhereCache]],
    ]:
        raise NotImplementedError()

    @property
    def list_anywhere_caches(
        self,
    ) -> Callable[
        [storage_control.ListAnywhereCachesRequest],
        Union[
            storage_control.ListAnywhereCachesResponse,
            Awaitable[storage_control.ListAnywhereCachesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_rapid_cache(
        self,
    ) -> Callable[
        [storage_control.CreateRapidCacheRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_rapid_cache(
        self,
    ) -> Callable[
        [storage_control.UpdateRapidCacheRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def disable_rapid_cache(
        self,
    ) -> Callable[
        [storage_control.DisableRapidCacheRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_rapid_cache(
        self,
    ) -> Callable[
        [storage_control.GetRapidCacheRequest],
        Union[storage_control.RapidCache, Awaitable[storage_control.RapidCache]],
    ]:
        raise NotImplementedError()

    @property
    def list_rapid_caches(
        self,
    ) -> Callable[
        [storage_control.ListRapidCachesRequest],
        Union[
            storage_control.ListRapidCachesResponse,
            Awaitable[storage_control.ListRapidCachesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_project_intelligence_config(
        self,
    ) -> Callable[
        [storage_control.GetProjectIntelligenceConfigRequest],
        Union[
            storage_control.IntelligenceConfig,
            Awaitable[storage_control.IntelligenceConfig],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_project_intelligence_config(
        self,
    ) -> Callable[
        [storage_control.UpdateProjectIntelligenceConfigRequest],
        Union[
            storage_control.IntelligenceConfig,
            Awaitable[storage_control.IntelligenceConfig],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_folder_intelligence_config(
        self,
    ) -> Callable[
        [storage_control.GetFolderIntelligenceConfigRequest],
        Union[
            storage_control.IntelligenceConfig,
            Awaitable[storage_control.IntelligenceConfig],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_folder_intelligence_config(
        self,
    ) -> Callable[
        [storage_control.UpdateFolderIntelligenceConfigRequest],
        Union[
            storage_control.IntelligenceConfig,
            Awaitable[storage_control.IntelligenceConfig],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_organization_intelligence_config(
        self,
    ) -> Callable[
        [storage_control.GetOrganizationIntelligenceConfigRequest],
        Union[
            storage_control.IntelligenceConfig,
            Awaitable[storage_control.IntelligenceConfig],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_organization_intelligence_config(
        self,
    ) -> Callable[
        [storage_control.UpdateOrganizationIntelligenceConfigRequest],
        Union[
            storage_control.IntelligenceConfig,
            Awaitable[storage_control.IntelligenceConfig],
        ],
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
    def set_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.SetIamPolicyRequest],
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
    def get_intelligence_finding(
        self,
    ) -> Callable[
        [storage_control.GetIntelligenceFindingRequest],
        Union[
            storage_control.IntelligenceFinding,
            Awaitable[storage_control.IntelligenceFinding],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_intelligence_findings(
        self,
    ) -> Callable[
        [storage_control.ListIntelligenceFindingsRequest],
        Union[
            storage_control.ListIntelligenceFindingsResponse,
            Awaitable[storage_control.ListIntelligenceFindingsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def summarize_intelligence_findings(
        self,
    ) -> Callable[
        [storage_control.SummarizeIntelligenceFindingsRequest],
        Union[
            storage_control.SummarizeIntelligenceFindingsResponse,
            Awaitable[storage_control.SummarizeIntelligenceFindingsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_intelligence_finding_revision(
        self,
    ) -> Callable[
        [storage_control.GetIntelligenceFindingRevisionRequest],
        Union[
            storage_control.IntelligenceFindingRevision,
            Awaitable[storage_control.IntelligenceFindingRevision],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_intelligence_finding_revisions(
        self,
    ) -> Callable[
        [storage_control.ListIntelligenceFindingRevisionsRequest],
        Union[
            storage_control.ListIntelligenceFindingRevisionsResponse,
            Awaitable[storage_control.ListIntelligenceFindingRevisionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def view_object_full_context(
        self,
    ) -> Callable[
        [storage_control.ViewObjectFullContextRequest],
        Union[
            storage_control.ObjectFullContext,
            Awaitable[storage_control.ObjectFullContext],
        ],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("StorageControlTransport",)
