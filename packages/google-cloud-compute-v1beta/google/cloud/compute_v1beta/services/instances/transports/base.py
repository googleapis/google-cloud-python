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


class InstancesTransport(abc.ABC):
    """Abstract transport class for Instances."""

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
            self.add_access_config: self._wrap_method(
                self.add_access_config,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/AddAccessConfig",
            ),
            self.add_network_interface: self._wrap_method(
                self.add_network_interface,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/AddNetworkInterface",
            ),
            self.add_resource_policies: self._wrap_method(
                self.add_resource_policies,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/AddResourcePolicies",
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
                method_name="google.cloud.compute.v1beta.Instances/AggregatedList",
            ),
            self.attach_disk: self._wrap_method(
                self.attach_disk,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/AttachDisk",
            ),
            self.bulk_insert: self._wrap_method(
                self.bulk_insert,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/BulkInsert",
            ),
            self.delete: self._wrap_method(
                self.delete,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Delete",
            ),
            self.delete_access_config: self._wrap_method(
                self.delete_access_config,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/DeleteAccessConfig",
            ),
            self.delete_network_interface: self._wrap_method(
                self.delete_network_interface,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/DeleteNetworkInterface",
            ),
            self.detach_disk: self._wrap_method(
                self.detach_disk,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/DetachDisk",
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
                method_name="google.cloud.compute.v1beta.Instances/Get",
            ),
            self.get_effective_firewalls: self._wrap_method(
                self.get_effective_firewalls,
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
                method_name="google.cloud.compute.v1beta.Instances/GetEffectiveFirewalls",
            ),
            self.get_guest_attributes: self._wrap_method(
                self.get_guest_attributes,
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
                method_name="google.cloud.compute.v1beta.Instances/GetGuestAttributes",
            ),
            self.get_iam_policy: self._wrap_method(
                self.get_iam_policy,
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
                method_name="google.cloud.compute.v1beta.Instances/GetIamPolicy",
            ),
            self.get_partner_metadata: self._wrap_method(
                self.get_partner_metadata,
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
                method_name="google.cloud.compute.v1beta.Instances/GetPartnerMetadata",
            ),
            self.get_screenshot: self._wrap_method(
                self.get_screenshot,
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
                method_name="google.cloud.compute.v1beta.Instances/GetScreenshot",
            ),
            self.get_serial_port_output: self._wrap_method(
                self.get_serial_port_output,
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
                method_name="google.cloud.compute.v1beta.Instances/GetSerialPortOutput",
            ),
            self.get_shielded_instance_identity: self._wrap_method(
                self.get_shielded_instance_identity,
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
                method_name="google.cloud.compute.v1beta.Instances/GetShieldedInstanceIdentity",
            ),
            self.get_shielded_vm_identity: self._wrap_method(
                self.get_shielded_vm_identity,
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
                method_name="google.cloud.compute.v1beta.Instances/GetShieldedVmIdentity",
            ),
            self.get_vm_extension_state: self._wrap_method(
                self.get_vm_extension_state,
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
                method_name="google.cloud.compute.v1beta.Instances/GetVmExtensionState",
            ),
            self.insert: self._wrap_method(
                self.insert,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Insert",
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
                method_name="google.cloud.compute.v1beta.Instances/List",
            ),
            self.list_referrers: self._wrap_method(
                self.list_referrers,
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
                method_name="google.cloud.compute.v1beta.Instances/ListReferrers",
            ),
            self.list_vm_extension_states: self._wrap_method(
                self.list_vm_extension_states,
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
                method_name="google.cloud.compute.v1beta.Instances/ListVmExtensionStates",
            ),
            self.patch_partner_metadata: self._wrap_method(
                self.patch_partner_metadata,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/PatchPartnerMetadata",
            ),
            self.perform_maintenance: self._wrap_method(
                self.perform_maintenance,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/PerformMaintenance",
            ),
            self.remove_resource_policies: self._wrap_method(
                self.remove_resource_policies,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/RemoveResourcePolicies",
            ),
            self.report_host_as_faulty: self._wrap_method(
                self.report_host_as_faulty,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/ReportHostAsFaulty",
            ),
            self.reset: self._wrap_method(
                self.reset,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Reset",
            ),
            self.resume: self._wrap_method(
                self.resume,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Resume",
            ),
            self.send_diagnostic_interrupt: self._wrap_method(
                self.send_diagnostic_interrupt,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SendDiagnosticInterrupt",
            ),
            self.set_deletion_protection: self._wrap_method(
                self.set_deletion_protection,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetDeletionProtection",
            ),
            self.set_disk_auto_delete: self._wrap_method(
                self.set_disk_auto_delete,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetDiskAutoDelete",
            ),
            self.set_iam_policy: self._wrap_method(
                self.set_iam_policy,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetIamPolicy",
            ),
            self.set_labels: self._wrap_method(
                self.set_labels,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetLabels",
            ),
            self.set_machine_resources: self._wrap_method(
                self.set_machine_resources,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetMachineResources",
            ),
            self.set_machine_type: self._wrap_method(
                self.set_machine_type,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetMachineType",
            ),
            self.set_metadata: self._wrap_method(
                self.set_metadata,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetMetadata",
            ),
            self.set_min_cpu_platform: self._wrap_method(
                self.set_min_cpu_platform,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetMinCpuPlatform",
            ),
            self.set_name: self._wrap_method(
                self.set_name,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetName",
            ),
            self.set_scheduling: self._wrap_method(
                self.set_scheduling,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetScheduling",
            ),
            self.set_security_policy: self._wrap_method(
                self.set_security_policy,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetSecurityPolicy",
            ),
            self.set_service_account: self._wrap_method(
                self.set_service_account,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetServiceAccount",
            ),
            self.set_shielded_instance_integrity_policy: self._wrap_method(
                self.set_shielded_instance_integrity_policy,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetShieldedInstanceIntegrityPolicy",
            ),
            self.set_shielded_vm_integrity_policy: self._wrap_method(
                self.set_shielded_vm_integrity_policy,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetShieldedVmIntegrityPolicy",
            ),
            self.set_tags: self._wrap_method(
                self.set_tags,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SetTags",
            ),
            self.simulate_maintenance_event: self._wrap_method(
                self.simulate_maintenance_event,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/SimulateMaintenanceEvent",
            ),
            self.start: self._wrap_method(
                self.start,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Start",
            ),
            self.start_with_encryption_key: self._wrap_method(
                self.start_with_encryption_key,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/StartWithEncryptionKey",
            ),
            self.stop: self._wrap_method(
                self.stop,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Stop",
            ),
            self.suspend: self._wrap_method(
                self.suspend,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Suspend",
            ),
            self.test_iam_permissions: self._wrap_method(
                self.test_iam_permissions,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/TestIamPermissions",
            ),
            self.update: self._wrap_method(
                self.update,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/Update",
            ),
            self.update_access_config: self._wrap_method(
                self.update_access_config,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/UpdateAccessConfig",
            ),
            self.update_display_device: self._wrap_method(
                self.update_display_device,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/UpdateDisplayDevice",
            ),
            self.update_network_interface: self._wrap_method(
                self.update_network_interface,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/UpdateNetworkInterface",
            ),
            self.update_shielded_instance_config: self._wrap_method(
                self.update_shielded_instance_config,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/UpdateShieldedInstanceConfig",
            ),
            self.update_shielded_vm_config: self._wrap_method(
                self.update_shielded_vm_config,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.compute.v1beta.Instances/UpdateShieldedVmConfig",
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
    def add_access_config(
        self,
    ) -> Callable[
        [compute.AddAccessConfigInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def add_network_interface(
        self,
    ) -> Callable[
        [compute.AddNetworkInterfaceInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def add_resource_policies(
        self,
    ) -> Callable[
        [compute.AddResourcePoliciesInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def aggregated_list(
        self,
    ) -> Callable[
        [compute.AggregatedListInstancesRequest],
        Union[
            compute.InstanceAggregatedList, Awaitable[compute.InstanceAggregatedList]
        ],
    ]:
        raise NotImplementedError()

    @property
    def attach_disk(
        self,
    ) -> Callable[
        [compute.AttachDiskInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def bulk_insert(
        self,
    ) -> Callable[
        [compute.BulkInsertInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete(
        self,
    ) -> Callable[
        [compute.DeleteInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_access_config(
        self,
    ) -> Callable[
        [compute.DeleteAccessConfigInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_network_interface(
        self,
    ) -> Callable[
        [compute.DeleteNetworkInterfaceInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def detach_disk(
        self,
    ) -> Callable[
        [compute.DetachDiskInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get(
        self,
    ) -> Callable[
        [compute.GetInstanceRequest],
        Union[compute.Instance, Awaitable[compute.Instance]],
    ]:
        raise NotImplementedError()

    @property
    def get_effective_firewalls(
        self,
    ) -> Callable[
        [compute.GetEffectiveFirewallsInstanceRequest],
        Union[
            compute.InstancesGetEffectiveFirewallsResponse,
            Awaitable[compute.InstancesGetEffectiveFirewallsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_guest_attributes(
        self,
    ) -> Callable[
        [compute.GetGuestAttributesInstanceRequest],
        Union[compute.GuestAttributes, Awaitable[compute.GuestAttributes]],
    ]:
        raise NotImplementedError()

    @property
    def get_iam_policy(
        self,
    ) -> Callable[
        [compute.GetIamPolicyInstanceRequest],
        Union[compute.Policy, Awaitable[compute.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def get_partner_metadata(
        self,
    ) -> Callable[
        [compute.GetPartnerMetadataInstanceRequest],
        Union[compute.PartnerMetadata, Awaitable[compute.PartnerMetadata]],
    ]:
        raise NotImplementedError()

    @property
    def get_screenshot(
        self,
    ) -> Callable[
        [compute.GetScreenshotInstanceRequest],
        Union[compute.Screenshot, Awaitable[compute.Screenshot]],
    ]:
        raise NotImplementedError()

    @property
    def get_serial_port_output(
        self,
    ) -> Callable[
        [compute.GetSerialPortOutputInstanceRequest],
        Union[compute.SerialPortOutput, Awaitable[compute.SerialPortOutput]],
    ]:
        raise NotImplementedError()

    @property
    def get_shielded_instance_identity(
        self,
    ) -> Callable[
        [compute.GetShieldedInstanceIdentityInstanceRequest],
        Union[
            compute.ShieldedInstanceIdentity,
            Awaitable[compute.ShieldedInstanceIdentity],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_shielded_vm_identity(
        self,
    ) -> Callable[
        [compute.GetShieldedVmIdentityInstanceRequest],
        Union[compute.ShieldedVmIdentity, Awaitable[compute.ShieldedVmIdentity]],
    ]:
        raise NotImplementedError()

    @property
    def get_vm_extension_state(
        self,
    ) -> Callable[
        [compute.GetVmExtensionStateInstanceRequest],
        Union[compute.VmExtensionState, Awaitable[compute.VmExtensionState]],
    ]:
        raise NotImplementedError()

    @property
    def insert(
        self,
    ) -> Callable[
        [compute.InsertInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list(
        self,
    ) -> Callable[
        [compute.ListInstancesRequest],
        Union[compute.InstanceList, Awaitable[compute.InstanceList]],
    ]:
        raise NotImplementedError()

    @property
    def list_referrers(
        self,
    ) -> Callable[
        [compute.ListReferrersInstancesRequest],
        Union[compute.InstanceListReferrers, Awaitable[compute.InstanceListReferrers]],
    ]:
        raise NotImplementedError()

    @property
    def list_vm_extension_states(
        self,
    ) -> Callable[
        [compute.ListVmExtensionStatesInstancesRequest],
        Union[
            compute.ListVmExtensionStatesResponse,
            Awaitable[compute.ListVmExtensionStatesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def patch_partner_metadata(
        self,
    ) -> Callable[
        [compute.PatchPartnerMetadataInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def perform_maintenance(
        self,
    ) -> Callable[
        [compute.PerformMaintenanceInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def remove_resource_policies(
        self,
    ) -> Callable[
        [compute.RemoveResourcePoliciesInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def report_host_as_faulty(
        self,
    ) -> Callable[
        [compute.ReportHostAsFaultyInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def reset(
        self,
    ) -> Callable[
        [compute.ResetInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def resume(
        self,
    ) -> Callable[
        [compute.ResumeInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def send_diagnostic_interrupt(
        self,
    ) -> Callable[
        [compute.SendDiagnosticInterruptInstanceRequest],
        Union[
            compute.SendDiagnosticInterruptInstanceResponse,
            Awaitable[compute.SendDiagnosticInterruptInstanceResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def set_deletion_protection(
        self,
    ) -> Callable[
        [compute.SetDeletionProtectionInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_disk_auto_delete(
        self,
    ) -> Callable[
        [compute.SetDiskAutoDeleteInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_iam_policy(
        self,
    ) -> Callable[
        [compute.SetIamPolicyInstanceRequest],
        Union[compute.Policy, Awaitable[compute.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def set_labels(
        self,
    ) -> Callable[
        [compute.SetLabelsInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_machine_resources(
        self,
    ) -> Callable[
        [compute.SetMachineResourcesInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_machine_type(
        self,
    ) -> Callable[
        [compute.SetMachineTypeInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_metadata(
        self,
    ) -> Callable[
        [compute.SetMetadataInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_min_cpu_platform(
        self,
    ) -> Callable[
        [compute.SetMinCpuPlatformInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_name(
        self,
    ) -> Callable[
        [compute.SetNameInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_scheduling(
        self,
    ) -> Callable[
        [compute.SetSchedulingInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_security_policy(
        self,
    ) -> Callable[
        [compute.SetSecurityPolicyInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_service_account(
        self,
    ) -> Callable[
        [compute.SetServiceAccountInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_shielded_instance_integrity_policy(
        self,
    ) -> Callable[
        [compute.SetShieldedInstanceIntegrityPolicyInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_shielded_vm_integrity_policy(
        self,
    ) -> Callable[
        [compute.SetShieldedVmIntegrityPolicyInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def set_tags(
        self,
    ) -> Callable[
        [compute.SetTagsInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def simulate_maintenance_event(
        self,
    ) -> Callable[
        [compute.SimulateMaintenanceEventInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def start(
        self,
    ) -> Callable[
        [compute.StartInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def start_with_encryption_key(
        self,
    ) -> Callable[
        [compute.StartWithEncryptionKeyInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def stop(
        self,
    ) -> Callable[
        [compute.StopInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def suspend(
        self,
    ) -> Callable[
        [compute.SuspendInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def test_iam_permissions(
        self,
    ) -> Callable[
        [compute.TestIamPermissionsInstanceRequest],
        Union[
            compute.TestPermissionsResponse, Awaitable[compute.TestPermissionsResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def update(
        self,
    ) -> Callable[
        [compute.UpdateInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_access_config(
        self,
    ) -> Callable[
        [compute.UpdateAccessConfigInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_display_device(
        self,
    ) -> Callable[
        [compute.UpdateDisplayDeviceInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_network_interface(
        self,
    ) -> Callable[
        [compute.UpdateNetworkInterfaceInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_shielded_instance_config(
        self,
    ) -> Callable[
        [compute.UpdateShieldedInstanceConfigInstanceRequest],
        Union[compute.Operation, Awaitable[compute.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_shielded_vm_config(
        self,
    ) -> Callable[
        [compute.UpdateShieldedVmConfigInstanceRequest],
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


__all__ = ("InstancesTransport",)
