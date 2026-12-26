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

from google.cloud.agentregistry_v1 import gapic_version as package_version
from google.cloud.agentregistry_v1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.agentregistry_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.agentregistry_v1._compat import (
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

from google.cloud.agentregistry_v1.types import (
    agent,
    agentregistry_service,
    ai_application,
    binding,
    endpoint,
    finding,
    mcp_server,
    service,
    skill,
    skill_encryption_spec,
)

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class AgentRegistryTransport(abc.ABC):
    """Abstract transport class for AgentRegistry."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/agentregistry.read-only",
        "https://www.googleapis.com/auth/agentregistry.read-write",
        "https://www.googleapis.com/auth/cloud-platform",
        "https://www.googleapis.com/auth/cloud-platform.read-only",
    )

    DEFAULT_HOST: str = "agentregistry.googleapis.com"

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
                 The hostname to connect to (default: 'agentregistry.googleapis.com').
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
            self.list_agents: self._wrap_method(
                self.list_agents,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAgents",
            ),
            self.search_agents: self._wrap_method(
                self.search_agents,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/SearchAgents",
            ),
            self.get_agent: self._wrap_method(
                self.get_agent,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAgent",
            ),
            self.list_endpoints: self._wrap_method(
                self.list_endpoints,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListEndpoints",
            ),
            self.get_endpoint: self._wrap_method(
                self.get_endpoint,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetEndpoint",
            ),
            self.list_mcp_servers: self._wrap_method(
                self.list_mcp_servers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListMcpServers",
            ),
            self.search_mcp_servers: self._wrap_method(
                self.search_mcp_servers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/SearchMcpServers",
            ),
            self.get_mcp_server: self._wrap_method(
                self.get_mcp_server,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetMcpServer",
            ),
            self.list_services: self._wrap_method(
                self.list_services,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListServices",
            ),
            self.get_service: self._wrap_method(
                self.get_service,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetService",
            ),
            self.create_service: self._wrap_method(
                self.create_service,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateService",
            ),
            self.update_service: self._wrap_method(
                self.update_service,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateService",
            ),
            self.delete_service: self._wrap_method(
                self.delete_service,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteService",
            ),
            self.list_bindings: self._wrap_method(
                self.list_bindings,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListBindings",
            ),
            self.get_binding: self._wrap_method(
                self.get_binding,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetBinding",
            ),
            self.create_binding: self._wrap_method(
                self.create_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateBinding",
            ),
            self.update_binding: self._wrap_method(
                self.update_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateBinding",
            ),
            self.delete_binding: self._wrap_method(
                self.delete_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteBinding",
            ),
            self.fetch_available_bindings: self._wrap_method(
                self.fetch_available_bindings,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/FetchAvailableBindings",
            ),
            self.create_skill: self._wrap_method(
                self.create_skill,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateSkill",
            ),
            self.get_skill: self._wrap_method(
                self.get_skill,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetSkill",
            ),
            self.update_skill: self._wrap_method(
                self.update_skill,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateSkill",
            ),
            self.delete_skill: self._wrap_method(
                self.delete_skill,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteSkill",
            ),
            self.list_skills: self._wrap_method(
                self.list_skills,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListSkills",
            ),
            self.search_skills: self._wrap_method(
                self.search_skills,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/SearchSkills",
            ),
            self.create_skill_revision: self._wrap_method(
                self.create_skill_revision,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateSkillRevision",
            ),
            self.get_skill_revision: self._wrap_method(
                self.get_skill_revision,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetSkillRevision",
            ),
            self.delete_skill_revision: self._wrap_method(
                self.delete_skill_revision,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteSkillRevision",
            ),
            self.list_skill_revisions: self._wrap_method(
                self.list_skill_revisions,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListSkillRevisions",
            ),
            self.get_publisher: self._wrap_method(
                self.get_publisher,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetPublisher",
            ),
            self.list_publishers: self._wrap_method(
                self.list_publishers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListPublishers",
            ),
            self.get_ai_application: self._wrap_method(
                self.get_ai_application,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplication",
            ),
            self.list_ai_applications: self._wrap_method(
                self.list_ai_applications,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplications",
            ),
            self.get_ai_application_agent: self._wrap_method(
                self.get_ai_application_agent,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationAgent",
            ),
            self.list_ai_application_agents: self._wrap_method(
                self.list_ai_application_agents,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationAgents",
            ),
            self.get_ai_application_mcp_server: self._wrap_method(
                self.get_ai_application_mcp_server,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationMcpServer",
            ),
            self.list_ai_application_mcp_servers: self._wrap_method(
                self.list_ai_application_mcp_servers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationMcpServers",
            ),
            self.get_finding: self._wrap_method(
                self.get_finding,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetFinding",
            ),
            self.list_findings: self._wrap_method(
                self.list_findings,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListFindings",
            ),
            self.get_ai_application_endpoint: self._wrap_method(
                self.get_ai_application_endpoint,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationEndpoint",
            ),
            self.list_ai_application_endpoints: self._wrap_method(
                self.list_ai_application_endpoints,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationEndpoints",
            ),
            self.get_skill_encryption_spec: self._wrap_method(
                self.get_skill_encryption_spec,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetSkillEncryptionSpec",
            ),
            self.update_skill_encryption_spec: self._wrap_method(
                self.update_skill_encryption_spec,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateSkillEncryptionSpec",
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
    def list_agents(
        self,
    ) -> Callable[
        [agentregistry_service.ListAgentsRequest],
        Union[
            agentregistry_service.ListAgentsResponse,
            Awaitable[agentregistry_service.ListAgentsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_agents(
        self,
    ) -> Callable[
        [agentregistry_service.SearchAgentsRequest],
        Union[
            agentregistry_service.SearchAgentsResponse,
            Awaitable[agentregistry_service.SearchAgentsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_agent(
        self,
    ) -> Callable[
        [agentregistry_service.GetAgentRequest],
        Union[agent.Agent, Awaitable[agent.Agent]],
    ]:
        raise NotImplementedError()

    @property
    def list_endpoints(
        self,
    ) -> Callable[
        [agentregistry_service.ListEndpointsRequest],
        Union[
            agentregistry_service.ListEndpointsResponse,
            Awaitable[agentregistry_service.ListEndpointsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_endpoint(
        self,
    ) -> Callable[
        [agentregistry_service.GetEndpointRequest],
        Union[endpoint.Endpoint, Awaitable[endpoint.Endpoint]],
    ]:
        raise NotImplementedError()

    @property
    def list_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.ListMcpServersRequest],
        Union[
            agentregistry_service.ListMcpServersResponse,
            Awaitable[agentregistry_service.ListMcpServersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.SearchMcpServersRequest],
        Union[
            agentregistry_service.SearchMcpServersResponse,
            Awaitable[agentregistry_service.SearchMcpServersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_mcp_server(
        self,
    ) -> Callable[
        [agentregistry_service.GetMcpServerRequest],
        Union[mcp_server.McpServer, Awaitable[mcp_server.McpServer]],
    ]:
        raise NotImplementedError()

    @property
    def list_services(
        self,
    ) -> Callable[
        [agentregistry_service.ListServicesRequest],
        Union[
            agentregistry_service.ListServicesResponse,
            Awaitable[agentregistry_service.ListServicesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_service(
        self,
    ) -> Callable[
        [agentregistry_service.GetServiceRequest],
        Union[service.Service, Awaitable[service.Service]],
    ]:
        raise NotImplementedError()

    @property
    def create_service(
        self,
    ) -> Callable[
        [agentregistry_service.CreateServiceRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_service(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateServiceRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_service(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteServiceRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_bindings(
        self,
    ) -> Callable[
        [agentregistry_service.ListBindingsRequest],
        Union[
            agentregistry_service.ListBindingsResponse,
            Awaitable[agentregistry_service.ListBindingsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_binding(
        self,
    ) -> Callable[
        [agentregistry_service.GetBindingRequest],
        Union[binding.Binding, Awaitable[binding.Binding]],
    ]:
        raise NotImplementedError()

    @property
    def create_binding(
        self,
    ) -> Callable[
        [agentregistry_service.CreateBindingRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def update_binding(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateBindingRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_binding(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteBindingRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def fetch_available_bindings(
        self,
    ) -> Callable[
        [agentregistry_service.FetchAvailableBindingsRequest],
        Union[
            agentregistry_service.FetchAvailableBindingsResponse,
            Awaitable[agentregistry_service.FetchAvailableBindingsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_skill(
        self,
    ) -> Callable[
        [agentregistry_service.CreateSkillRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_skill(
        self,
    ) -> Callable[
        [agentregistry_service.GetSkillRequest],
        Union[skill.Skill, Awaitable[skill.Skill]],
    ]:
        raise NotImplementedError()

    @property
    def update_skill(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateSkillRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_skill(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteSkillRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_skills(
        self,
    ) -> Callable[
        [agentregistry_service.ListSkillsRequest],
        Union[
            agentregistry_service.ListSkillsResponse,
            Awaitable[agentregistry_service.ListSkillsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_skills(
        self,
    ) -> Callable[
        [agentregistry_service.SearchSkillsRequest],
        Union[
            agentregistry_service.SearchSkillsResponse,
            Awaitable[agentregistry_service.SearchSkillsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.CreateSkillRevisionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.GetSkillRevisionRequest],
        Union[skill.SkillRevision, Awaitable[skill.SkillRevision]],
    ]:
        raise NotImplementedError()

    @property
    def delete_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteSkillRevisionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def list_skill_revisions(
        self,
    ) -> Callable[
        [agentregistry_service.ListSkillRevisionsRequest],
        Union[
            agentregistry_service.ListSkillRevisionsResponse,
            Awaitable[agentregistry_service.ListSkillRevisionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_publisher(
        self,
    ) -> Callable[
        [agentregistry_service.GetPublisherRequest],
        Union[skill.Publisher, Awaitable[skill.Publisher]],
    ]:
        raise NotImplementedError()

    @property
    def list_publishers(
        self,
    ) -> Callable[
        [agentregistry_service.ListPublishersRequest],
        Union[
            agentregistry_service.ListPublishersResponse,
            Awaitable[agentregistry_service.ListPublishersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_ai_application(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationRequest],
        Union[ai_application.AiApplication, Awaitable[ai_application.AiApplication]],
    ]:
        raise NotImplementedError()

    @property
    def list_ai_applications(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationsRequest],
        Union[
            agentregistry_service.ListAiApplicationsResponse,
            Awaitable[agentregistry_service.ListAiApplicationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_ai_application_agent(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationAgentRequest],
        Union[agent.Agent, Awaitable[agent.Agent]],
    ]:
        raise NotImplementedError()

    @property
    def list_ai_application_agents(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationAgentsRequest],
        Union[
            agentregistry_service.ListAiApplicationAgentsResponse,
            Awaitable[agentregistry_service.ListAiApplicationAgentsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_ai_application_mcp_server(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationMcpServerRequest],
        Union[mcp_server.McpServer, Awaitable[mcp_server.McpServer]],
    ]:
        raise NotImplementedError()

    @property
    def list_ai_application_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationMcpServersRequest],
        Union[
            agentregistry_service.ListAiApplicationMcpServersResponse,
            Awaitable[agentregistry_service.ListAiApplicationMcpServersResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_finding(
        self,
    ) -> Callable[
        [agentregistry_service.GetFindingRequest],
        Union[finding.Finding, Awaitable[finding.Finding]],
    ]:
        raise NotImplementedError()

    @property
    def list_findings(
        self,
    ) -> Callable[
        [agentregistry_service.ListFindingsRequest],
        Union[
            agentregistry_service.ListFindingsResponse,
            Awaitable[agentregistry_service.ListFindingsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_ai_application_endpoint(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationEndpointRequest],
        Union[endpoint.Endpoint, Awaitable[endpoint.Endpoint]],
    ]:
        raise NotImplementedError()

    @property
    def list_ai_application_endpoints(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationEndpointsRequest],
        Union[
            agentregistry_service.ListAiApplicationEndpointsResponse,
            Awaitable[agentregistry_service.ListAiApplicationEndpointsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_skill_encryption_spec(
        self,
    ) -> Callable[
        [agentregistry_service.GetSkillEncryptionSpecRequest],
        Union[
            skill_encryption_spec.SkillEncryptionSpec,
            Awaitable[skill_encryption_spec.SkillEncryptionSpec],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_skill_encryption_spec(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateSkillEncryptionSpecRequest],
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


__all__ = ("AgentRegistryTransport",)
