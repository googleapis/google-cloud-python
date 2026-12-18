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
import copy
import os
from collections.abc import Mapping
from typing import Any, Awaitable, Callable, Dict, Optional, Sequence, Union

from google.cloud.compute_v1beta import gapic_version as package_version
from google.cloud.compute_v1beta._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.compute_v1beta._compat import (
    DEFAULT_UNIVERSE as _DEFAULT_UNIVERSE,
)
from google.cloud.compute_v1beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.compute_v1beta._compat import (
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)
from google.cloud.compute_v1beta._compat import (
    get_universe_domain as _get_universe_domain,
)

_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.api_core
import google.auth  # type: ignore
import google.protobuf
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.compute_v1beta.services import zone_operations
from google.cloud.compute_v1beta.types import compute

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


def _inherit_universe_in_client_options(
    parent_universe: str,
    client_options: client_options_lib.ClientOptions | Mapping[str, Any] | None = None,
    *,
    parent_api_endpoint: str | None = None,
    clear_credentials: bool = False,
) -> client_options_lib.ClientOptions | None:
    """Inherit ``parent_universe`` onto child ``client_options`` when unset.

    Args:
        parent_universe (str): Resolved universe domain of the parent client.
        client_options:
            Optional child ``ClientOptions`` instance or mapping. If ``None``,
            a new ``ClientOptions`` is created only when propagation is required.
        parent_api_endpoint (str | None): Optional parent ``api_endpoint``
            override inherited when both ``api_endpoint`` and ``universe_domain``
            are unset on ``client_options``. If ``None``, no endpoint is inherited.
        clear_credentials (bool): Whether to clear ``credentials_file`` and
            ``api_key`` on the returned copy to avoid duplicate-credential errors.

    Returns:
        google.api_core.client_options.ClientOptions | None: Updated
        ``ClientOptions`` copy (never mutating caller inputs), or ``None``
        when ``client_options`` is ``None`` and default resolution already
        matches the parent.

    Raises:
        TypeError: If ``client_options`` is not a ``ClientOptions`` instance,
            ``Mapping``, or ``None``.
    """
    env_universe = os.getenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN")
    should_propagate = parent_universe != _DEFAULT_UNIVERSE or (
        env_universe is not None and env_universe.strip() != parent_universe
    )
    has_parent_endpoint = bool(parent_api_endpoint)
    if client_options is None:
        if should_propagate or has_parent_endpoint:
            return client_options_lib.ClientOptions(
                api_endpoint=parent_api_endpoint if has_parent_endpoint else None,
                universe_domain=parent_universe if should_propagate else None,
            )
        return None
    if isinstance(client_options, Mapping):
        opts = client_options_lib.from_dict(client_options)
    elif isinstance(client_options, client_options_lib.ClientOptions):
        opts = copy.copy(client_options)
    else:
        raise TypeError(
            "client_options must be a ClientOptions instance, Mapping, or None; "
            f"got {type(client_options).__name__}"
        )
    opts_universe = getattr(opts, "universe_domain", None)
    needs_universe = opts_universe is None and should_propagate
    needs_endpoint = (
        has_parent_endpoint and not opts.api_endpoint and opts_universe is None
    )
    needs_cred_clear = clear_credentials and bool(
        getattr(opts, "credentials_file", None) or getattr(opts, "api_key", None)
    )
    if needs_universe:
        opts.universe_domain = parent_universe
    if needs_endpoint:
        opts.api_endpoint = parent_api_endpoint
    if needs_cred_clear:
        opts.credentials_file = None
        opts.api_key = None
    return opts


class InstanceGroupManagersTransport(abc.ABC):
    """Abstract transport class for InstanceGroupManagers."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/compute",
        "https://www.googleapis.com/auth/cloud-platform",
    )

    DEFAULT_HOST: str = "compute.googleapis.com"
    _extended_operations_client_options: client_options_lib.ClientOptions | None = None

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
                 The hostname to connect to (default: 'compute.googleapis.com').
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
        self._extended_operations_services: Dict[str, Any] = {}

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
        self._extended_operations_client_options = None
        env_universe = os.getenv("GOOGLE_CLOUD_UNIVERSE_DOMAIN")
        if isinstance(client_options, Mapping):
            client_universe = client_options.get("universe_domain")
        else:
            client_universe = getattr(client_options, "universe_domain", None)
        if client_universe is not None or env_universe is None or env_universe.strip():
            extended_ops_universe = _get_universe_domain(
                client_universe,
                env_universe,
                default_universe=_DEFAULT_UNIVERSE,
            )
            default_hosts = (
                self.DEFAULT_HOST,
                f"{self.DEFAULT_HOST}:443",
                f"https://{self.DEFAULT_HOST}",
                f"https://{self.DEFAULT_HOST}:443",
            )
            fallback_endpoint = None
            if self._default_host and self._default_host not in default_hosts:
                fallback_endpoint = self._default_host
            self._configure_extended_operations_client_options(
                extended_ops_universe,
                client_options,
                fallback_endpoint=fallback_endpoint,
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
            self.abandon_instances: self._wrap_method(
                self.abandon_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/AbandonInstances",
            ),
            self.aggregated_list: self._wrap_method(
                self.aggregated_list,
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
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/AggregatedList",
            ),
            self.apply_updates_to_instances: self._wrap_method(
                self.apply_updates_to_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/ApplyUpdatesToInstances",
            ),
            self.configure_accelerator_topologies: self._wrap_method(
                self.configure_accelerator_topologies,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/ConfigureAcceleratorTopologies",
            ),
            self.create_instances: self._wrap_method(
                self.create_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/CreateInstances",
            ),
            self.delete: self._wrap_method(
                self.delete,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/Delete",
            ),
            self.delete_instances: self._wrap_method(
                self.delete_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/DeleteInstances",
            ),
            self.delete_per_instance_configs: self._wrap_method(
                self.delete_per_instance_configs,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/DeletePerInstanceConfigs",
            ),
            self.get: self._wrap_method(
                self.get,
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
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/Get",
            ),
            self.get_available_accelerator_topologies: self._wrap_method(
                self.get_available_accelerator_topologies,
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
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/GetAvailableAcceleratorTopologies",
            ),
            self.insert: self._wrap_method(
                self.insert,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/Insert",
            ),
            self.list: self._wrap_method(
                self.list,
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
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/List",
            ),
            self.list_errors: self._wrap_method(
                self.list_errors,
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
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/ListErrors",
            ),
            self.list_managed_instances: self._wrap_method(
                self.list_managed_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/ListManagedInstances",
            ),
            self.list_per_instance_configs: self._wrap_method(
                self.list_per_instance_configs,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/ListPerInstanceConfigs",
            ),
            self.patch: self._wrap_method(
                self.patch,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/Patch",
            ),
            self.patch_per_instance_configs: self._wrap_method(
                self.patch_per_instance_configs,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/PatchPerInstanceConfigs",
            ),
            self.recreate_instances: self._wrap_method(
                self.recreate_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/RecreateInstances",
            ),
            self.resize: self._wrap_method(
                self.resize,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/Resize",
            ),
            self.resize_advanced: self._wrap_method(
                self.resize_advanced,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/ResizeAdvanced",
            ),
            self.resume_instances: self._wrap_method(
                self.resume_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/ResumeInstances",
            ),
            self.set_auto_healing_policies: self._wrap_method(
                self.set_auto_healing_policies,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/SetAutoHealingPolicies",
            ),
            self.set_instance_template: self._wrap_method(
                self.set_instance_template,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/SetInstanceTemplate",
            ),
            self.set_target_pools: self._wrap_method(
                self.set_target_pools,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/SetTargetPools",
            ),
            self.start_instances: self._wrap_method(
                self.start_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/StartInstances",
            ),
            self.stop_instances: self._wrap_method(
                self.stop_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/StopInstances",
            ),
            self.suspend_instances: self._wrap_method(
                self.suspend_instances,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/SuspendInstances",
            ),
            self.test_iam_permissions: self._wrap_method(
                self.test_iam_permissions,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/TestIamPermissions",
            ),
            self.update: self._wrap_method(
                self.update,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/Update",
            ),
            self.update_per_instance_configs: self._wrap_method(
                self.update_per_instance_configs,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.InstanceGroupManagers/UpdatePerInstanceConfigs",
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
    def abandon_instances(
        self,
    ) -> Callable[
        [compute.AbandonInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def aggregated_list(
        self,
    ) -> Callable[
        [compute.AggregatedListInstanceGroupManagersRequest],
        Union[
            compute.InstanceGroupManagerAggregatedList,
            Awaitable[compute.InstanceGroupManagerAggregatedList],
        ],
    ]:
        raise NotImplementedError()

    @property
    def apply_updates_to_instances(
        self,
    ) -> Callable[
        [compute.ApplyUpdatesToInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def configure_accelerator_topologies(
        self,
    ) -> Callable[
        [compute.ConfigureAcceleratorTopologiesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_instances(
        self,
    ) -> Callable[
        [compute.CreateInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete(
        self,
    ) -> Callable[
        [compute.DeleteInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_instances(
        self,
    ) -> Callable[
        [compute.DeleteInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_per_instance_configs(
        self,
    ) -> Callable[
        [compute.DeletePerInstanceConfigsInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get(
        self,
    ) -> Callable[
        [compute.GetInstanceGroupManagerRequest],
        Union[compute.InstanceGroupManager, Awaitable[compute.InstanceGroupManager]],
    ]:
        raise NotImplementedError()

    @property
    def get_available_accelerator_topologies(
        self,
    ) -> Callable[
        [compute.GetAvailableAcceleratorTopologiesInstanceGroupManagerRequest],
        Union[
            compute.InstanceGroupManagersGetAvailableAcceleratorTopologiesResponse,
            Awaitable[
                compute.InstanceGroupManagersGetAvailableAcceleratorTopologiesResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def insert(
        self,
    ) -> Callable[
        [compute.InsertInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list(
        self,
    ) -> Callable[
        [compute.ListInstanceGroupManagersRequest],
        Union[
            compute.InstanceGroupManagerList,
            Awaitable[compute.InstanceGroupManagerList],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_errors(
        self,
    ) -> Callable[
        [compute.ListErrorsInstanceGroupManagersRequest],
        Union[
            compute.InstanceGroupManagersListErrorsResponse,
            Awaitable[compute.InstanceGroupManagersListErrorsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_managed_instances(
        self,
    ) -> Callable[
        [compute.ListManagedInstancesInstanceGroupManagersRequest],
        Union[
            compute.InstanceGroupManagersListManagedInstancesResponse,
            Awaitable[compute.InstanceGroupManagersListManagedInstancesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_per_instance_configs(
        self,
    ) -> Callable[
        [compute.ListPerInstanceConfigsInstanceGroupManagersRequest],
        Union[
            compute.InstanceGroupManagersListPerInstanceConfigsResp,
            Awaitable[compute.InstanceGroupManagersListPerInstanceConfigsResp],
        ],
    ]:
        raise NotImplementedError()

    @property
    def patch(
        self,
    ) -> Callable[
        [compute.PatchInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def patch_per_instance_configs(
        self,
    ) -> Callable[
        [compute.PatchPerInstanceConfigsInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def recreate_instances(
        self,
    ) -> Callable[
        [compute.RecreateInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def resize(
        self,
    ) -> Callable[
        [compute.ResizeInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def resize_advanced(
        self,
    ) -> Callable[
        [compute.ResizeAdvancedInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def resume_instances(
        self,
    ) -> Callable[
        [compute.ResumeInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_auto_healing_policies(
        self,
    ) -> Callable[
        [compute.SetAutoHealingPoliciesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_instance_template(
        self,
    ) -> Callable[
        [compute.SetInstanceTemplateInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_target_pools(
        self,
    ) -> Callable[
        [compute.SetTargetPoolsInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def start_instances(
        self,
    ) -> Callable[
        [compute.StartInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def stop_instances(
        self,
    ) -> Callable[
        [compute.StopInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def suspend_instances(
        self,
    ) -> Callable[
        [compute.SuspendInstancesInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def test_iam_permissions(
        self,
    ) -> Callable[
        [compute.TestIamPermissionsInstanceGroupManagerRequest],
        Union[
            compute.TestPermissionsResponse, Awaitable[compute.TestPermissionsResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def update(
        self,
    ) -> Callable[
        [compute.UpdateInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_per_instance_configs(
        self,
    ) -> Callable[
        [compute.UpdatePerInstanceConfigsInstanceGroupManagerRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()

    def _configure_extended_operations_client_options(
        self,
        universe_domain: str,
        client_options: client_options_lib.ClientOptions
        | Mapping[str, Any]
        | None = None,
        *,
        fallback_endpoint: str | None = None,
    ) -> None:
        """Configure ``ClientOptions`` forwarded to extended operations sub-clients.

        Preserves ``fallback_endpoint`` (such as a custom transport ``host``) when
        ``client_options`` does not set ``api_endpoint``, without mutating caller inputs.
        """
        opts = _inherit_universe_in_client_options(
            universe_domain,
            client_options,
            clear_credentials=self._credentials is not None,
        )
        if fallback_endpoint:
            if opts is None:
                opts = client_options_lib.ClientOptions(api_endpoint=fallback_endpoint)
            elif not opts.api_endpoint:
                if opts is client_options:
                    opts = copy.copy(opts)
                opts.api_endpoint = fallback_endpoint
        self._extended_operations_client_options = opts
        self._extended_operations_services.clear()

    @property
    def _zone_operations_client(self) -> zone_operations.ZoneOperationsClient:
        ex_op_service = self._extended_operations_services.get("zone_operations")
        if not ex_op_service:
            ex_op_service = zone_operations.ZoneOperationsClient(
                credentials=self._credentials,
                transport=self.kind,
                client_options=self._extended_operations_client_options,
            )
            self._extended_operations_services["zone_operations"] = ex_op_service

        return ex_op_service


__all__ = ("InstanceGroupManagersTransport",)
