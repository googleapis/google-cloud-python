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
import dataclasses
import json  # type: ignore
import logging
import warnings
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import google.protobuf
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, operations_v1, rest_helpers, rest_streaming
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.transport.requests import AuthorizedSession  # type: ignore
from google.cloud.location import locations_pb2  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf import json_format
from requests import __version__ as requests_version

from google.cloud.agentregistry_v1._compat import trace_http_request, transcode_request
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

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseAgentRegistryRestTransport

try:
    OptionalRetry = Union[retries.Retry, gapic_v1.method._MethodDefault, None]
except AttributeError:  # pragma: NO COVER
    OptionalRetry = Union[retries.Retry, object, None]  # type: ignore

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = logging.getLogger(__name__)

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=BASE_DEFAULT_CLIENT_INFO.gapic_version,
    grpc_version=None,
    rest_version=f"requests@{requests_version}",
)

DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class AgentRegistryRestInterceptor:
    """Interceptor for AgentRegistry.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the AgentRegistryRestTransport.

    .. code-block:: python
        class MyCustomAgentRegistryInterceptor(AgentRegistryRestInterceptor):
            def pre_create_binding(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_binding(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_service(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_service(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_skill(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_skill(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_skill_revision(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_skill_revision(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_delete_binding(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_delete_binding(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_delete_service(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_delete_service(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_delete_skill(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_delete_skill(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_delete_skill_revision(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_delete_skill_revision(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_fetch_available_bindings(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_fetch_available_bindings(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_agent(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_agent(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_ai_application(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_ai_application(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_ai_application_agent(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_ai_application_agent(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_ai_application_endpoint(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_ai_application_endpoint(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_ai_application_mcp_server(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_ai_application_mcp_server(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_binding(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_binding(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_endpoint(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_endpoint(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_finding(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_finding(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_mcp_server(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_mcp_server(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_publisher(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_publisher(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_service(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_service(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_skill(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_skill(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_skill_encryption_spec(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_skill_encryption_spec(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_skill_revision(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_skill_revision(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_agents(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_agents(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ai_application_agents(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ai_application_agents(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ai_application_endpoints(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ai_application_endpoints(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ai_application_mcp_servers(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ai_application_mcp_servers(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ai_applications(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ai_applications(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_bindings(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_bindings(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_endpoints(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_endpoints(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_findings(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_findings(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_mcp_servers(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_mcp_servers(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_publishers(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_publishers(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_services(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_services(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_skill_revisions(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_skill_revisions(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_skills(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_skills(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_agents(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_agents(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_mcp_servers(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_mcp_servers(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_skills(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_skills(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_binding(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_binding(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_service(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_service(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_skill(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_skill(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_skill_encryption_spec(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_skill_encryption_spec(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = AgentRegistryRestTransport(interceptor=MyCustomAgentRegistryInterceptor())
        client = AgentRegistryClient(transport=transport)


    """

    def pre_create_binding(
        self,
        request: agentregistry_service.CreateBindingRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.CreateBindingRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_binding

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_create_binding(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for create_binding

        DEPRECATED. Please use the `post_create_binding_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_create_binding` interceptor runs
        before the `post_create_binding_with_metadata` interceptor.
        """
        return response

    def post_create_binding_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for create_binding

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_create_binding_with_metadata`
        interceptor in new development instead of the `post_create_binding` interceptor.
        When both interceptors are used, this `post_create_binding_with_metadata` interceptor runs after the
        `post_create_binding` interceptor. The (possibly modified) response returned by
        `post_create_binding` will be passed to
        `post_create_binding_with_metadata`.
        """
        return response, metadata

    def pre_create_service(
        self,
        request: agentregistry_service.CreateServiceRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.CreateServiceRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_service

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_create_service(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for create_service

        DEPRECATED. Please use the `post_create_service_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_create_service` interceptor runs
        before the `post_create_service_with_metadata` interceptor.
        """
        return response

    def post_create_service_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for create_service

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_create_service_with_metadata`
        interceptor in new development instead of the `post_create_service` interceptor.
        When both interceptors are used, this `post_create_service_with_metadata` interceptor runs after the
        `post_create_service` interceptor. The (possibly modified) response returned by
        `post_create_service` will be passed to
        `post_create_service_with_metadata`.
        """
        return response, metadata

    def pre_create_skill(
        self,
        request: agentregistry_service.CreateSkillRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.CreateSkillRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_skill

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_create_skill(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for create_skill

        DEPRECATED. Please use the `post_create_skill_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_create_skill` interceptor runs
        before the `post_create_skill_with_metadata` interceptor.
        """
        return response

    def post_create_skill_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for create_skill

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_create_skill_with_metadata`
        interceptor in new development instead of the `post_create_skill` interceptor.
        When both interceptors are used, this `post_create_skill_with_metadata` interceptor runs after the
        `post_create_skill` interceptor. The (possibly modified) response returned by
        `post_create_skill` will be passed to
        `post_create_skill_with_metadata`.
        """
        return response, metadata

    def pre_create_skill_revision(
        self,
        request: agentregistry_service.CreateSkillRevisionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.CreateSkillRevisionRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_skill_revision

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_create_skill_revision(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for create_skill_revision

        DEPRECATED. Please use the `post_create_skill_revision_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_create_skill_revision` interceptor runs
        before the `post_create_skill_revision_with_metadata` interceptor.
        """
        return response

    def post_create_skill_revision_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for create_skill_revision

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_create_skill_revision_with_metadata`
        interceptor in new development instead of the `post_create_skill_revision` interceptor.
        When both interceptors are used, this `post_create_skill_revision_with_metadata` interceptor runs after the
        `post_create_skill_revision` interceptor. The (possibly modified) response returned by
        `post_create_skill_revision` will be passed to
        `post_create_skill_revision_with_metadata`.
        """
        return response, metadata

    def pre_delete_binding(
        self,
        request: agentregistry_service.DeleteBindingRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.DeleteBindingRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for delete_binding

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_delete_binding(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for delete_binding

        DEPRECATED. Please use the `post_delete_binding_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_delete_binding` interceptor runs
        before the `post_delete_binding_with_metadata` interceptor.
        """
        return response

    def post_delete_binding_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for delete_binding

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_delete_binding_with_metadata`
        interceptor in new development instead of the `post_delete_binding` interceptor.
        When both interceptors are used, this `post_delete_binding_with_metadata` interceptor runs after the
        `post_delete_binding` interceptor. The (possibly modified) response returned by
        `post_delete_binding` will be passed to
        `post_delete_binding_with_metadata`.
        """
        return response, metadata

    def pre_delete_service(
        self,
        request: agentregistry_service.DeleteServiceRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.DeleteServiceRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for delete_service

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_delete_service(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for delete_service

        DEPRECATED. Please use the `post_delete_service_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_delete_service` interceptor runs
        before the `post_delete_service_with_metadata` interceptor.
        """
        return response

    def post_delete_service_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for delete_service

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_delete_service_with_metadata`
        interceptor in new development instead of the `post_delete_service` interceptor.
        When both interceptors are used, this `post_delete_service_with_metadata` interceptor runs after the
        `post_delete_service` interceptor. The (possibly modified) response returned by
        `post_delete_service` will be passed to
        `post_delete_service_with_metadata`.
        """
        return response, metadata

    def pre_delete_skill(
        self,
        request: agentregistry_service.DeleteSkillRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.DeleteSkillRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for delete_skill

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_delete_skill(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for delete_skill

        DEPRECATED. Please use the `post_delete_skill_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_delete_skill` interceptor runs
        before the `post_delete_skill_with_metadata` interceptor.
        """
        return response

    def post_delete_skill_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for delete_skill

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_delete_skill_with_metadata`
        interceptor in new development instead of the `post_delete_skill` interceptor.
        When both interceptors are used, this `post_delete_skill_with_metadata` interceptor runs after the
        `post_delete_skill` interceptor. The (possibly modified) response returned by
        `post_delete_skill` will be passed to
        `post_delete_skill_with_metadata`.
        """
        return response, metadata

    def pre_delete_skill_revision(
        self,
        request: agentregistry_service.DeleteSkillRevisionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.DeleteSkillRevisionRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for delete_skill_revision

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_delete_skill_revision(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for delete_skill_revision

        DEPRECATED. Please use the `post_delete_skill_revision_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_delete_skill_revision` interceptor runs
        before the `post_delete_skill_revision_with_metadata` interceptor.
        """
        return response

    def post_delete_skill_revision_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for delete_skill_revision

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_delete_skill_revision_with_metadata`
        interceptor in new development instead of the `post_delete_skill_revision` interceptor.
        When both interceptors are used, this `post_delete_skill_revision_with_metadata` interceptor runs after the
        `post_delete_skill_revision` interceptor. The (possibly modified) response returned by
        `post_delete_skill_revision` will be passed to
        `post_delete_skill_revision_with_metadata`.
        """
        return response, metadata

    def pre_fetch_available_bindings(
        self,
        request: agentregistry_service.FetchAvailableBindingsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.FetchAvailableBindingsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for fetch_available_bindings

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_fetch_available_bindings(
        self, response: agentregistry_service.FetchAvailableBindingsResponse
    ) -> agentregistry_service.FetchAvailableBindingsResponse:
        """Post-rpc interceptor for fetch_available_bindings

        DEPRECATED. Please use the `post_fetch_available_bindings_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_fetch_available_bindings` interceptor runs
        before the `post_fetch_available_bindings_with_metadata` interceptor.
        """
        return response

    def post_fetch_available_bindings_with_metadata(
        self,
        response: agentregistry_service.FetchAvailableBindingsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.FetchAvailableBindingsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for fetch_available_bindings

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_fetch_available_bindings_with_metadata`
        interceptor in new development instead of the `post_fetch_available_bindings` interceptor.
        When both interceptors are used, this `post_fetch_available_bindings_with_metadata` interceptor runs after the
        `post_fetch_available_bindings` interceptor. The (possibly modified) response returned by
        `post_fetch_available_bindings` will be passed to
        `post_fetch_available_bindings_with_metadata`.
        """
        return response, metadata

    def pre_get_agent(
        self,
        request: agentregistry_service.GetAgentRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetAgentRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_agent

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_agent(self, response: agent.Agent) -> agent.Agent:
        """Post-rpc interceptor for get_agent

        DEPRECATED. Please use the `post_get_agent_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_agent` interceptor runs
        before the `post_get_agent_with_metadata` interceptor.
        """
        return response

    def post_get_agent_with_metadata(
        self, response: agent.Agent, metadata: Sequence[Tuple[str, Union[str, bytes]]]
    ) -> Tuple[agent.Agent, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_agent

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_agent_with_metadata`
        interceptor in new development instead of the `post_get_agent` interceptor.
        When both interceptors are used, this `post_get_agent_with_metadata` interceptor runs after the
        `post_get_agent` interceptor. The (possibly modified) response returned by
        `post_get_agent` will be passed to
        `post_get_agent_with_metadata`.
        """
        return response, metadata

    def pre_get_ai_application(
        self,
        request: agentregistry_service.GetAiApplicationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetAiApplicationRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_ai_application

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_ai_application(
        self, response: ai_application.AiApplication
    ) -> ai_application.AiApplication:
        """Post-rpc interceptor for get_ai_application

        DEPRECATED. Please use the `post_get_ai_application_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_ai_application` interceptor runs
        before the `post_get_ai_application_with_metadata` interceptor.
        """
        return response

    def post_get_ai_application_with_metadata(
        self,
        response: ai_application.AiApplication,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[ai_application.AiApplication, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_ai_application

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_ai_application_with_metadata`
        interceptor in new development instead of the `post_get_ai_application` interceptor.
        When both interceptors are used, this `post_get_ai_application_with_metadata` interceptor runs after the
        `post_get_ai_application` interceptor. The (possibly modified) response returned by
        `post_get_ai_application` will be passed to
        `post_get_ai_application_with_metadata`.
        """
        return response, metadata

    def pre_get_ai_application_agent(
        self,
        request: agentregistry_service.GetAiApplicationAgentRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetAiApplicationAgentRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_ai_application_agent

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_ai_application_agent(self, response: agent.Agent) -> agent.Agent:
        """Post-rpc interceptor for get_ai_application_agent

        DEPRECATED. Please use the `post_get_ai_application_agent_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_ai_application_agent` interceptor runs
        before the `post_get_ai_application_agent_with_metadata` interceptor.
        """
        return response

    def post_get_ai_application_agent_with_metadata(
        self, response: agent.Agent, metadata: Sequence[Tuple[str, Union[str, bytes]]]
    ) -> Tuple[agent.Agent, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_ai_application_agent

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_ai_application_agent_with_metadata`
        interceptor in new development instead of the `post_get_ai_application_agent` interceptor.
        When both interceptors are used, this `post_get_ai_application_agent_with_metadata` interceptor runs after the
        `post_get_ai_application_agent` interceptor. The (possibly modified) response returned by
        `post_get_ai_application_agent` will be passed to
        `post_get_ai_application_agent_with_metadata`.
        """
        return response, metadata

    def pre_get_ai_application_endpoint(
        self,
        request: agentregistry_service.GetAiApplicationEndpointRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetAiApplicationEndpointRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_ai_application_endpoint

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_ai_application_endpoint(
        self, response: endpoint.Endpoint
    ) -> endpoint.Endpoint:
        """Post-rpc interceptor for get_ai_application_endpoint

        DEPRECATED. Please use the `post_get_ai_application_endpoint_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_ai_application_endpoint` interceptor runs
        before the `post_get_ai_application_endpoint_with_metadata` interceptor.
        """
        return response

    def post_get_ai_application_endpoint_with_metadata(
        self,
        response: endpoint.Endpoint,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[endpoint.Endpoint, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_ai_application_endpoint

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_ai_application_endpoint_with_metadata`
        interceptor in new development instead of the `post_get_ai_application_endpoint` interceptor.
        When both interceptors are used, this `post_get_ai_application_endpoint_with_metadata` interceptor runs after the
        `post_get_ai_application_endpoint` interceptor. The (possibly modified) response returned by
        `post_get_ai_application_endpoint` will be passed to
        `post_get_ai_application_endpoint_with_metadata`.
        """
        return response, metadata

    def pre_get_ai_application_mcp_server(
        self,
        request: agentregistry_service.GetAiApplicationMcpServerRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetAiApplicationMcpServerRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_ai_application_mcp_server

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_ai_application_mcp_server(
        self, response: mcp_server.McpServer
    ) -> mcp_server.McpServer:
        """Post-rpc interceptor for get_ai_application_mcp_server

        DEPRECATED. Please use the `post_get_ai_application_mcp_server_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_ai_application_mcp_server` interceptor runs
        before the `post_get_ai_application_mcp_server_with_metadata` interceptor.
        """
        return response

    def post_get_ai_application_mcp_server_with_metadata(
        self,
        response: mcp_server.McpServer,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[mcp_server.McpServer, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_ai_application_mcp_server

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_ai_application_mcp_server_with_metadata`
        interceptor in new development instead of the `post_get_ai_application_mcp_server` interceptor.
        When both interceptors are used, this `post_get_ai_application_mcp_server_with_metadata` interceptor runs after the
        `post_get_ai_application_mcp_server` interceptor. The (possibly modified) response returned by
        `post_get_ai_application_mcp_server` will be passed to
        `post_get_ai_application_mcp_server_with_metadata`.
        """
        return response, metadata

    def pre_get_binding(
        self,
        request: agentregistry_service.GetBindingRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetBindingRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_binding

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_binding(self, response: binding.Binding) -> binding.Binding:
        """Post-rpc interceptor for get_binding

        DEPRECATED. Please use the `post_get_binding_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_binding` interceptor runs
        before the `post_get_binding_with_metadata` interceptor.
        """
        return response

    def post_get_binding_with_metadata(
        self,
        response: binding.Binding,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[binding.Binding, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_binding

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_binding_with_metadata`
        interceptor in new development instead of the `post_get_binding` interceptor.
        When both interceptors are used, this `post_get_binding_with_metadata` interceptor runs after the
        `post_get_binding` interceptor. The (possibly modified) response returned by
        `post_get_binding` will be passed to
        `post_get_binding_with_metadata`.
        """
        return response, metadata

    def pre_get_endpoint(
        self,
        request: agentregistry_service.GetEndpointRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetEndpointRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_endpoint

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_endpoint(self, response: endpoint.Endpoint) -> endpoint.Endpoint:
        """Post-rpc interceptor for get_endpoint

        DEPRECATED. Please use the `post_get_endpoint_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_endpoint` interceptor runs
        before the `post_get_endpoint_with_metadata` interceptor.
        """
        return response

    def post_get_endpoint_with_metadata(
        self,
        response: endpoint.Endpoint,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[endpoint.Endpoint, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_endpoint

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_endpoint_with_metadata`
        interceptor in new development instead of the `post_get_endpoint` interceptor.
        When both interceptors are used, this `post_get_endpoint_with_metadata` interceptor runs after the
        `post_get_endpoint` interceptor. The (possibly modified) response returned by
        `post_get_endpoint` will be passed to
        `post_get_endpoint_with_metadata`.
        """
        return response, metadata

    def pre_get_finding(
        self,
        request: agentregistry_service.GetFindingRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetFindingRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_finding

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_finding(self, response: finding.Finding) -> finding.Finding:
        """Post-rpc interceptor for get_finding

        DEPRECATED. Please use the `post_get_finding_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_finding` interceptor runs
        before the `post_get_finding_with_metadata` interceptor.
        """
        return response

    def post_get_finding_with_metadata(
        self,
        response: finding.Finding,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[finding.Finding, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_finding

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_finding_with_metadata`
        interceptor in new development instead of the `post_get_finding` interceptor.
        When both interceptors are used, this `post_get_finding_with_metadata` interceptor runs after the
        `post_get_finding` interceptor. The (possibly modified) response returned by
        `post_get_finding` will be passed to
        `post_get_finding_with_metadata`.
        """
        return response, metadata

    def pre_get_mcp_server(
        self,
        request: agentregistry_service.GetMcpServerRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetMcpServerRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_mcp_server

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_mcp_server(
        self, response: mcp_server.McpServer
    ) -> mcp_server.McpServer:
        """Post-rpc interceptor for get_mcp_server

        DEPRECATED. Please use the `post_get_mcp_server_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_mcp_server` interceptor runs
        before the `post_get_mcp_server_with_metadata` interceptor.
        """
        return response

    def post_get_mcp_server_with_metadata(
        self,
        response: mcp_server.McpServer,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[mcp_server.McpServer, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_mcp_server

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_mcp_server_with_metadata`
        interceptor in new development instead of the `post_get_mcp_server` interceptor.
        When both interceptors are used, this `post_get_mcp_server_with_metadata` interceptor runs after the
        `post_get_mcp_server` interceptor. The (possibly modified) response returned by
        `post_get_mcp_server` will be passed to
        `post_get_mcp_server_with_metadata`.
        """
        return response, metadata

    def pre_get_publisher(
        self,
        request: agentregistry_service.GetPublisherRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetPublisherRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_publisher

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_publisher(self, response: skill.Publisher) -> skill.Publisher:
        """Post-rpc interceptor for get_publisher

        DEPRECATED. Please use the `post_get_publisher_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_publisher` interceptor runs
        before the `post_get_publisher_with_metadata` interceptor.
        """
        return response

    def post_get_publisher_with_metadata(
        self,
        response: skill.Publisher,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[skill.Publisher, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_publisher

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_publisher_with_metadata`
        interceptor in new development instead of the `post_get_publisher` interceptor.
        When both interceptors are used, this `post_get_publisher_with_metadata` interceptor runs after the
        `post_get_publisher` interceptor. The (possibly modified) response returned by
        `post_get_publisher` will be passed to
        `post_get_publisher_with_metadata`.
        """
        return response, metadata

    def pre_get_service(
        self,
        request: agentregistry_service.GetServiceRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetServiceRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_service

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_service(self, response: service.Service) -> service.Service:
        """Post-rpc interceptor for get_service

        DEPRECATED. Please use the `post_get_service_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_service` interceptor runs
        before the `post_get_service_with_metadata` interceptor.
        """
        return response

    def post_get_service_with_metadata(
        self,
        response: service.Service,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[service.Service, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_service

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_service_with_metadata`
        interceptor in new development instead of the `post_get_service` interceptor.
        When both interceptors are used, this `post_get_service_with_metadata` interceptor runs after the
        `post_get_service` interceptor. The (possibly modified) response returned by
        `post_get_service` will be passed to
        `post_get_service_with_metadata`.
        """
        return response, metadata

    def pre_get_skill(
        self,
        request: agentregistry_service.GetSkillRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetSkillRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_skill

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_skill(self, response: skill.Skill) -> skill.Skill:
        """Post-rpc interceptor for get_skill

        DEPRECATED. Please use the `post_get_skill_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_skill` interceptor runs
        before the `post_get_skill_with_metadata` interceptor.
        """
        return response

    def post_get_skill_with_metadata(
        self, response: skill.Skill, metadata: Sequence[Tuple[str, Union[str, bytes]]]
    ) -> Tuple[skill.Skill, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_skill

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_skill_with_metadata`
        interceptor in new development instead of the `post_get_skill` interceptor.
        When both interceptors are used, this `post_get_skill_with_metadata` interceptor runs after the
        `post_get_skill` interceptor. The (possibly modified) response returned by
        `post_get_skill` will be passed to
        `post_get_skill_with_metadata`.
        """
        return response, metadata

    def pre_get_skill_encryption_spec(
        self,
        request: agentregistry_service.GetSkillEncryptionSpecRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetSkillEncryptionSpecRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_skill_encryption_spec

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_skill_encryption_spec(
        self, response: skill_encryption_spec.SkillEncryptionSpec
    ) -> skill_encryption_spec.SkillEncryptionSpec:
        """Post-rpc interceptor for get_skill_encryption_spec

        DEPRECATED. Please use the `post_get_skill_encryption_spec_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_skill_encryption_spec` interceptor runs
        before the `post_get_skill_encryption_spec_with_metadata` interceptor.
        """
        return response

    def post_get_skill_encryption_spec_with_metadata(
        self,
        response: skill_encryption_spec.SkillEncryptionSpec,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        skill_encryption_spec.SkillEncryptionSpec,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for get_skill_encryption_spec

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_skill_encryption_spec_with_metadata`
        interceptor in new development instead of the `post_get_skill_encryption_spec` interceptor.
        When both interceptors are used, this `post_get_skill_encryption_spec_with_metadata` interceptor runs after the
        `post_get_skill_encryption_spec` interceptor. The (possibly modified) response returned by
        `post_get_skill_encryption_spec` will be passed to
        `post_get_skill_encryption_spec_with_metadata`.
        """
        return response, metadata

    def pre_get_skill_revision(
        self,
        request: agentregistry_service.GetSkillRevisionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.GetSkillRevisionRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_skill_revision

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_skill_revision(
        self, response: skill.SkillRevision
    ) -> skill.SkillRevision:
        """Post-rpc interceptor for get_skill_revision

        DEPRECATED. Please use the `post_get_skill_revision_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_get_skill_revision` interceptor runs
        before the `post_get_skill_revision_with_metadata` interceptor.
        """
        return response

    def post_get_skill_revision_with_metadata(
        self,
        response: skill.SkillRevision,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[skill.SkillRevision, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_skill_revision

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_get_skill_revision_with_metadata`
        interceptor in new development instead of the `post_get_skill_revision` interceptor.
        When both interceptors are used, this `post_get_skill_revision_with_metadata` interceptor runs after the
        `post_get_skill_revision` interceptor. The (possibly modified) response returned by
        `post_get_skill_revision` will be passed to
        `post_get_skill_revision_with_metadata`.
        """
        return response, metadata

    def pre_list_agents(
        self,
        request: agentregistry_service.ListAgentsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAgentsRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for list_agents

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_agents(
        self, response: agentregistry_service.ListAgentsResponse
    ) -> agentregistry_service.ListAgentsResponse:
        """Post-rpc interceptor for list_agents

        DEPRECATED. Please use the `post_list_agents_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_agents` interceptor runs
        before the `post_list_agents_with_metadata` interceptor.
        """
        return response

    def post_list_agents_with_metadata(
        self,
        response: agentregistry_service.ListAgentsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAgentsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_agents

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_agents_with_metadata`
        interceptor in new development instead of the `post_list_agents` interceptor.
        When both interceptors are used, this `post_list_agents_with_metadata` interceptor runs after the
        `post_list_agents` interceptor. The (possibly modified) response returned by
        `post_list_agents` will be passed to
        `post_list_agents_with_metadata`.
        """
        return response, metadata

    def pre_list_ai_application_agents(
        self,
        request: agentregistry_service.ListAiApplicationAgentsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationAgentsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ai_application_agents

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_ai_application_agents(
        self, response: agentregistry_service.ListAiApplicationAgentsResponse
    ) -> agentregistry_service.ListAiApplicationAgentsResponse:
        """Post-rpc interceptor for list_ai_application_agents

        DEPRECATED. Please use the `post_list_ai_application_agents_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_ai_application_agents` interceptor runs
        before the `post_list_ai_application_agents_with_metadata` interceptor.
        """
        return response

    def post_list_ai_application_agents_with_metadata(
        self,
        response: agentregistry_service.ListAiApplicationAgentsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationAgentsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ai_application_agents

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_ai_application_agents_with_metadata`
        interceptor in new development instead of the `post_list_ai_application_agents` interceptor.
        When both interceptors are used, this `post_list_ai_application_agents_with_metadata` interceptor runs after the
        `post_list_ai_application_agents` interceptor. The (possibly modified) response returned by
        `post_list_ai_application_agents` will be passed to
        `post_list_ai_application_agents_with_metadata`.
        """
        return response, metadata

    def pre_list_ai_application_endpoints(
        self,
        request: agentregistry_service.ListAiApplicationEndpointsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationEndpointsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ai_application_endpoints

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_ai_application_endpoints(
        self, response: agentregistry_service.ListAiApplicationEndpointsResponse
    ) -> agentregistry_service.ListAiApplicationEndpointsResponse:
        """Post-rpc interceptor for list_ai_application_endpoints

        DEPRECATED. Please use the `post_list_ai_application_endpoints_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_ai_application_endpoints` interceptor runs
        before the `post_list_ai_application_endpoints_with_metadata` interceptor.
        """
        return response

    def post_list_ai_application_endpoints_with_metadata(
        self,
        response: agentregistry_service.ListAiApplicationEndpointsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationEndpointsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ai_application_endpoints

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_ai_application_endpoints_with_metadata`
        interceptor in new development instead of the `post_list_ai_application_endpoints` interceptor.
        When both interceptors are used, this `post_list_ai_application_endpoints_with_metadata` interceptor runs after the
        `post_list_ai_application_endpoints` interceptor. The (possibly modified) response returned by
        `post_list_ai_application_endpoints` will be passed to
        `post_list_ai_application_endpoints_with_metadata`.
        """
        return response, metadata

    def pre_list_ai_application_mcp_servers(
        self,
        request: agentregistry_service.ListAiApplicationMcpServersRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationMcpServersRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ai_application_mcp_servers

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_ai_application_mcp_servers(
        self, response: agentregistry_service.ListAiApplicationMcpServersResponse
    ) -> agentregistry_service.ListAiApplicationMcpServersResponse:
        """Post-rpc interceptor for list_ai_application_mcp_servers

        DEPRECATED. Please use the `post_list_ai_application_mcp_servers_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_ai_application_mcp_servers` interceptor runs
        before the `post_list_ai_application_mcp_servers_with_metadata` interceptor.
        """
        return response

    def post_list_ai_application_mcp_servers_with_metadata(
        self,
        response: agentregistry_service.ListAiApplicationMcpServersResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationMcpServersResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ai_application_mcp_servers

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_ai_application_mcp_servers_with_metadata`
        interceptor in new development instead of the `post_list_ai_application_mcp_servers` interceptor.
        When both interceptors are used, this `post_list_ai_application_mcp_servers_with_metadata` interceptor runs after the
        `post_list_ai_application_mcp_servers` interceptor. The (possibly modified) response returned by
        `post_list_ai_application_mcp_servers` will be passed to
        `post_list_ai_application_mcp_servers_with_metadata`.
        """
        return response, metadata

    def pre_list_ai_applications(
        self,
        request: agentregistry_service.ListAiApplicationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ai_applications

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_ai_applications(
        self, response: agentregistry_service.ListAiApplicationsResponse
    ) -> agentregistry_service.ListAiApplicationsResponse:
        """Post-rpc interceptor for list_ai_applications

        DEPRECATED. Please use the `post_list_ai_applications_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_ai_applications` interceptor runs
        before the `post_list_ai_applications_with_metadata` interceptor.
        """
        return response

    def post_list_ai_applications_with_metadata(
        self,
        response: agentregistry_service.ListAiApplicationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListAiApplicationsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ai_applications

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_ai_applications_with_metadata`
        interceptor in new development instead of the `post_list_ai_applications` interceptor.
        When both interceptors are used, this `post_list_ai_applications_with_metadata` interceptor runs after the
        `post_list_ai_applications` interceptor. The (possibly modified) response returned by
        `post_list_ai_applications` will be passed to
        `post_list_ai_applications_with_metadata`.
        """
        return response, metadata

    def pre_list_bindings(
        self,
        request: agentregistry_service.ListBindingsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListBindingsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_bindings

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_bindings(
        self, response: agentregistry_service.ListBindingsResponse
    ) -> agentregistry_service.ListBindingsResponse:
        """Post-rpc interceptor for list_bindings

        DEPRECATED. Please use the `post_list_bindings_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_bindings` interceptor runs
        before the `post_list_bindings_with_metadata` interceptor.
        """
        return response

    def post_list_bindings_with_metadata(
        self,
        response: agentregistry_service.ListBindingsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListBindingsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_bindings

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_bindings_with_metadata`
        interceptor in new development instead of the `post_list_bindings` interceptor.
        When both interceptors are used, this `post_list_bindings_with_metadata` interceptor runs after the
        `post_list_bindings` interceptor. The (possibly modified) response returned by
        `post_list_bindings` will be passed to
        `post_list_bindings_with_metadata`.
        """
        return response, metadata

    def pre_list_endpoints(
        self,
        request: agentregistry_service.ListEndpointsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListEndpointsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_endpoints

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_endpoints(
        self, response: agentregistry_service.ListEndpointsResponse
    ) -> agentregistry_service.ListEndpointsResponse:
        """Post-rpc interceptor for list_endpoints

        DEPRECATED. Please use the `post_list_endpoints_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_endpoints` interceptor runs
        before the `post_list_endpoints_with_metadata` interceptor.
        """
        return response

    def post_list_endpoints_with_metadata(
        self,
        response: agentregistry_service.ListEndpointsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListEndpointsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_endpoints

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_endpoints_with_metadata`
        interceptor in new development instead of the `post_list_endpoints` interceptor.
        When both interceptors are used, this `post_list_endpoints_with_metadata` interceptor runs after the
        `post_list_endpoints` interceptor. The (possibly modified) response returned by
        `post_list_endpoints` will be passed to
        `post_list_endpoints_with_metadata`.
        """
        return response, metadata

    def pre_list_findings(
        self,
        request: agentregistry_service.ListFindingsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListFindingsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_findings

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_findings(
        self, response: agentregistry_service.ListFindingsResponse
    ) -> agentregistry_service.ListFindingsResponse:
        """Post-rpc interceptor for list_findings

        DEPRECATED. Please use the `post_list_findings_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_findings` interceptor runs
        before the `post_list_findings_with_metadata` interceptor.
        """
        return response

    def post_list_findings_with_metadata(
        self,
        response: agentregistry_service.ListFindingsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListFindingsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_findings

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_findings_with_metadata`
        interceptor in new development instead of the `post_list_findings` interceptor.
        When both interceptors are used, this `post_list_findings_with_metadata` interceptor runs after the
        `post_list_findings` interceptor. The (possibly modified) response returned by
        `post_list_findings` will be passed to
        `post_list_findings_with_metadata`.
        """
        return response, metadata

    def pre_list_mcp_servers(
        self,
        request: agentregistry_service.ListMcpServersRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListMcpServersRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_mcp_servers

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_mcp_servers(
        self, response: agentregistry_service.ListMcpServersResponse
    ) -> agentregistry_service.ListMcpServersResponse:
        """Post-rpc interceptor for list_mcp_servers

        DEPRECATED. Please use the `post_list_mcp_servers_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_mcp_servers` interceptor runs
        before the `post_list_mcp_servers_with_metadata` interceptor.
        """
        return response

    def post_list_mcp_servers_with_metadata(
        self,
        response: agentregistry_service.ListMcpServersResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListMcpServersResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_mcp_servers

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_mcp_servers_with_metadata`
        interceptor in new development instead of the `post_list_mcp_servers` interceptor.
        When both interceptors are used, this `post_list_mcp_servers_with_metadata` interceptor runs after the
        `post_list_mcp_servers` interceptor. The (possibly modified) response returned by
        `post_list_mcp_servers` will be passed to
        `post_list_mcp_servers_with_metadata`.
        """
        return response, metadata

    def pre_list_publishers(
        self,
        request: agentregistry_service.ListPublishersRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListPublishersRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_publishers

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_publishers(
        self, response: agentregistry_service.ListPublishersResponse
    ) -> agentregistry_service.ListPublishersResponse:
        """Post-rpc interceptor for list_publishers

        DEPRECATED. Please use the `post_list_publishers_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_publishers` interceptor runs
        before the `post_list_publishers_with_metadata` interceptor.
        """
        return response

    def post_list_publishers_with_metadata(
        self,
        response: agentregistry_service.ListPublishersResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListPublishersResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_publishers

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_publishers_with_metadata`
        interceptor in new development instead of the `post_list_publishers` interceptor.
        When both interceptors are used, this `post_list_publishers_with_metadata` interceptor runs after the
        `post_list_publishers` interceptor. The (possibly modified) response returned by
        `post_list_publishers` will be passed to
        `post_list_publishers_with_metadata`.
        """
        return response, metadata

    def pre_list_services(
        self,
        request: agentregistry_service.ListServicesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListServicesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_services

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_services(
        self, response: agentregistry_service.ListServicesResponse
    ) -> agentregistry_service.ListServicesResponse:
        """Post-rpc interceptor for list_services

        DEPRECATED. Please use the `post_list_services_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_services` interceptor runs
        before the `post_list_services_with_metadata` interceptor.
        """
        return response

    def post_list_services_with_metadata(
        self,
        response: agentregistry_service.ListServicesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListServicesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_services

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_services_with_metadata`
        interceptor in new development instead of the `post_list_services` interceptor.
        When both interceptors are used, this `post_list_services_with_metadata` interceptor runs after the
        `post_list_services` interceptor. The (possibly modified) response returned by
        `post_list_services` will be passed to
        `post_list_services_with_metadata`.
        """
        return response, metadata

    def pre_list_skill_revisions(
        self,
        request: agentregistry_service.ListSkillRevisionsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListSkillRevisionsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_skill_revisions

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_skill_revisions(
        self, response: agentregistry_service.ListSkillRevisionsResponse
    ) -> agentregistry_service.ListSkillRevisionsResponse:
        """Post-rpc interceptor for list_skill_revisions

        DEPRECATED. Please use the `post_list_skill_revisions_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_skill_revisions` interceptor runs
        before the `post_list_skill_revisions_with_metadata` interceptor.
        """
        return response

    def post_list_skill_revisions_with_metadata(
        self,
        response: agentregistry_service.ListSkillRevisionsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListSkillRevisionsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_skill_revisions

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_skill_revisions_with_metadata`
        interceptor in new development instead of the `post_list_skill_revisions` interceptor.
        When both interceptors are used, this `post_list_skill_revisions_with_metadata` interceptor runs after the
        `post_list_skill_revisions` interceptor. The (possibly modified) response returned by
        `post_list_skill_revisions` will be passed to
        `post_list_skill_revisions_with_metadata`.
        """
        return response, metadata

    def pre_list_skills(
        self,
        request: agentregistry_service.ListSkillsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListSkillsRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for list_skills

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_skills(
        self, response: agentregistry_service.ListSkillsResponse
    ) -> agentregistry_service.ListSkillsResponse:
        """Post-rpc interceptor for list_skills

        DEPRECATED. Please use the `post_list_skills_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_list_skills` interceptor runs
        before the `post_list_skills_with_metadata` interceptor.
        """
        return response

    def post_list_skills_with_metadata(
        self,
        response: agentregistry_service.ListSkillsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.ListSkillsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_skills

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_list_skills_with_metadata`
        interceptor in new development instead of the `post_list_skills` interceptor.
        When both interceptors are used, this `post_list_skills_with_metadata` interceptor runs after the
        `post_list_skills` interceptor. The (possibly modified) response returned by
        `post_list_skills` will be passed to
        `post_list_skills_with_metadata`.
        """
        return response, metadata

    def pre_search_agents(
        self,
        request: agentregistry_service.SearchAgentsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.SearchAgentsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_agents

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_search_agents(
        self, response: agentregistry_service.SearchAgentsResponse
    ) -> agentregistry_service.SearchAgentsResponse:
        """Post-rpc interceptor for search_agents

        DEPRECATED. Please use the `post_search_agents_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_search_agents` interceptor runs
        before the `post_search_agents_with_metadata` interceptor.
        """
        return response

    def post_search_agents_with_metadata(
        self,
        response: agentregistry_service.SearchAgentsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.SearchAgentsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_agents

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_search_agents_with_metadata`
        interceptor in new development instead of the `post_search_agents` interceptor.
        When both interceptors are used, this `post_search_agents_with_metadata` interceptor runs after the
        `post_search_agents` interceptor. The (possibly modified) response returned by
        `post_search_agents` will be passed to
        `post_search_agents_with_metadata`.
        """
        return response, metadata

    def pre_search_mcp_servers(
        self,
        request: agentregistry_service.SearchMcpServersRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.SearchMcpServersRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_mcp_servers

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_search_mcp_servers(
        self, response: agentregistry_service.SearchMcpServersResponse
    ) -> agentregistry_service.SearchMcpServersResponse:
        """Post-rpc interceptor for search_mcp_servers

        DEPRECATED. Please use the `post_search_mcp_servers_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_search_mcp_servers` interceptor runs
        before the `post_search_mcp_servers_with_metadata` interceptor.
        """
        return response

    def post_search_mcp_servers_with_metadata(
        self,
        response: agentregistry_service.SearchMcpServersResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.SearchMcpServersResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_mcp_servers

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_search_mcp_servers_with_metadata`
        interceptor in new development instead of the `post_search_mcp_servers` interceptor.
        When both interceptors are used, this `post_search_mcp_servers_with_metadata` interceptor runs after the
        `post_search_mcp_servers` interceptor. The (possibly modified) response returned by
        `post_search_mcp_servers` will be passed to
        `post_search_mcp_servers_with_metadata`.
        """
        return response, metadata

    def pre_search_skills(
        self,
        request: agentregistry_service.SearchSkillsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.SearchSkillsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_skills

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_search_skills(
        self, response: agentregistry_service.SearchSkillsResponse
    ) -> agentregistry_service.SearchSkillsResponse:
        """Post-rpc interceptor for search_skills

        DEPRECATED. Please use the `post_search_skills_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_search_skills` interceptor runs
        before the `post_search_skills_with_metadata` interceptor.
        """
        return response

    def post_search_skills_with_metadata(
        self,
        response: agentregistry_service.SearchSkillsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.SearchSkillsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_skills

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_search_skills_with_metadata`
        interceptor in new development instead of the `post_search_skills` interceptor.
        When both interceptors are used, this `post_search_skills_with_metadata` interceptor runs after the
        `post_search_skills` interceptor. The (possibly modified) response returned by
        `post_search_skills` will be passed to
        `post_search_skills_with_metadata`.
        """
        return response, metadata

    def pre_update_binding(
        self,
        request: agentregistry_service.UpdateBindingRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.UpdateBindingRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_binding

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_update_binding(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for update_binding

        DEPRECATED. Please use the `post_update_binding_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_update_binding` interceptor runs
        before the `post_update_binding_with_metadata` interceptor.
        """
        return response

    def post_update_binding_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for update_binding

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_update_binding_with_metadata`
        interceptor in new development instead of the `post_update_binding` interceptor.
        When both interceptors are used, this `post_update_binding_with_metadata` interceptor runs after the
        `post_update_binding` interceptor. The (possibly modified) response returned by
        `post_update_binding` will be passed to
        `post_update_binding_with_metadata`.
        """
        return response, metadata

    def pre_update_service(
        self,
        request: agentregistry_service.UpdateServiceRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.UpdateServiceRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_service

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_update_service(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for update_service

        DEPRECATED. Please use the `post_update_service_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_update_service` interceptor runs
        before the `post_update_service_with_metadata` interceptor.
        """
        return response

    def post_update_service_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for update_service

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_update_service_with_metadata`
        interceptor in new development instead of the `post_update_service` interceptor.
        When both interceptors are used, this `post_update_service_with_metadata` interceptor runs after the
        `post_update_service` interceptor. The (possibly modified) response returned by
        `post_update_service` will be passed to
        `post_update_service_with_metadata`.
        """
        return response, metadata

    def pre_update_skill(
        self,
        request: agentregistry_service.UpdateSkillRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.UpdateSkillRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_skill

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_update_skill(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for update_skill

        DEPRECATED. Please use the `post_update_skill_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_update_skill` interceptor runs
        before the `post_update_skill_with_metadata` interceptor.
        """
        return response

    def post_update_skill_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for update_skill

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_update_skill_with_metadata`
        interceptor in new development instead of the `post_update_skill` interceptor.
        When both interceptors are used, this `post_update_skill_with_metadata` interceptor runs after the
        `post_update_skill` interceptor. The (possibly modified) response returned by
        `post_update_skill` will be passed to
        `post_update_skill_with_metadata`.
        """
        return response, metadata

    def pre_update_skill_encryption_spec(
        self,
        request: agentregistry_service.UpdateSkillEncryptionSpecRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistry_service.UpdateSkillEncryptionSpecRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_skill_encryption_spec

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_update_skill_encryption_spec(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for update_skill_encryption_spec

        DEPRECATED. Please use the `post_update_skill_encryption_spec_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code. This `post_update_skill_encryption_spec` interceptor runs
        before the `post_update_skill_encryption_spec_with_metadata` interceptor.
        """
        return response

    def post_update_skill_encryption_spec_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for update_skill_encryption_spec

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistry server but before it is returned to user code.

        We recommend only using this `post_update_skill_encryption_spec_with_metadata`
        interceptor in new development instead of the `post_update_skill_encryption_spec` interceptor.
        When both interceptors are used, this `post_update_skill_encryption_spec_with_metadata` interceptor runs after the
        `post_update_skill_encryption_spec` interceptor. The (possibly modified) response returned by
        `post_update_skill_encryption_spec` will be passed to
        `post_update_skill_encryption_spec_with_metadata`.
        """
        return response, metadata

    def pre_get_location(
        self,
        request: locations_pb2.GetLocationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        locations_pb2.GetLocationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_location

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_location(
        self, response: locations_pb2.Location
    ) -> locations_pb2.Location:
        """Post-rpc interceptor for get_location

        Override in a subclass to manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code.
        """
        return response

    def pre_list_locations(
        self,
        request: locations_pb2.ListLocationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        locations_pb2.ListLocationsRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for list_locations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_locations(
        self, response: locations_pb2.ListLocationsResponse
    ) -> locations_pb2.ListLocationsResponse:
        """Post-rpc interceptor for list_locations

        Override in a subclass to manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code.
        """
        return response

    def pre_cancel_operation(
        self,
        request: operations_pb2.CancelOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.CancelOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_cancel_operation(self, response: None) -> None:
        """Post-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code.
        """
        return response

    def pre_delete_operation(
        self,
        request: operations_pb2.DeleteOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.DeleteOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for delete_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_delete_operation(self, response: None) -> None:
        """Post-rpc interceptor for delete_operation

        Override in a subclass to manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code.
        """
        return response

    def pre_get_operation(
        self,
        request: operations_pb2.GetOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.GetOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_get_operation(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for get_operation

        Override in a subclass to manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code.
        """
        return response

    def pre_list_operations(
        self,
        request: operations_pb2.ListOperationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.ListOperationsRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for list_operations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistry server.
        """
        return request, metadata

    def post_list_operations(
        self, response: operations_pb2.ListOperationsResponse
    ) -> operations_pb2.ListOperationsResponse:
        """Post-rpc interceptor for list_operations

        Override in a subclass to manipulate the response
        after it is returned by the AgentRegistry server but before
        it is returned to user code.
        """
        return response


@dataclasses.dataclass
class AgentRegistryRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: AgentRegistryRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class AgentRegistryRestTransport(_BaseAgentRegistryRestTransport):
    """REST backend synchronous transport for AgentRegistry.

    Service for managing Agent Registry resources.

    This class defines the same methods as the primary client, so the
    primary client can load the underlying transport implementation
    and call it.

    It sends JSON representations of protocol buffers over HTTP/1.1
    """

    def __init__(
        self,
        *,
        host: str = "agentregistry.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        client_cert_source_for_mtls: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        url_scheme: str = "https",
        interceptor: Optional[AgentRegistryRestInterceptor] = None,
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
                This argument is ignored if ``channel`` is provided. This argument will be
                removed in the next major version of this library.
            scopes (Optional(Sequence[str])): A list of scopes. This argument is
                ignored if ``channel`` is provided.
            client_cert_source_for_mtls (Callable[[], Tuple[bytes, bytes]]): Client
                certificate to configure mutual TLS HTTP channel. It is ignored
                if ``channel`` is provided.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you are developing
                your own client library.
            always_use_jwt_access (Optional[bool]): Whether self signed JWT should
                be used for service account credentials.
            url_scheme: the protocol scheme for the API endpoint.  Normally
                "https", but for testing or local servers,
                "http" can be specified.
            interceptor (Optional[AgentRegistryRestInterceptor]): Interceptor used
                to manipulate requests, request metadata, and responses.
            api_audience (Optional[str]): The intended audience for the API calls
                to the service that will be set when using certain 3rd party
                authentication flows. Audience is typically a resource identifier.
                If not set, the host value will be used as a default.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.
        """
        # Run the base constructor
        # TODO(yon-mg): resolve other ctor params i.e. scopes, quota, etc.
        # TODO: When custom host (api_endpoint) is set, `scopes` must *also* be set on the
        # credentials object
        super().__init__(
            host=host,
            credentials=credentials,
            client_info=client_info,
            always_use_jwt_access=always_use_jwt_access,
            url_scheme=url_scheme,
            api_audience=api_audience,
            client_options=client_options,
            **kwargs,
        )
        self._session = AuthorizedSession(
            self._credentials, default_host=self.DEFAULT_HOST
        )
        self._operations_client: Optional[operations_v1.AbstractOperationsClient] = None
        if client_cert_source_for_mtls:
            self._session.configure_mtls_channel(client_cert_source_for_mtls)
        self._interceptor = interceptor or AgentRegistryRestInterceptor()
        self._prep_wrapped_messages(client_info)

    @property
    def operations_client(self) -> operations_v1.AbstractOperationsClient:
        """Create the client designed to process long-running operations.

        This property caches on the instance; repeated calls return the same
        client.
        """
        # Only create a new client if we do not already have one.
        if self._operations_client is None:
            http_options: Dict[str, List[Dict[str, str]]] = {
                "google.longrunning.Operations.CancelOperation": [
                    {
                        "method": "post",
                        "uri": "/v1/{name=projects/*/locations/*/operations/*}:cancel",
                        "body": "*",
                    },
                ],
                "google.longrunning.Operations.DeleteOperation": [
                    {
                        "method": "delete",
                        "uri": "/v1/{name=projects/*/locations/*/operations/*}",
                    },
                ],
                "google.longrunning.Operations.GetOperation": [
                    {
                        "method": "get",
                        "uri": "/v1/{name=projects/*/locations/*/operations/*}",
                    },
                ],
                "google.longrunning.Operations.ListOperations": [
                    {
                        "method": "get",
                        "uri": "/v1/{name=projects/*/locations/*}/operations",
                    },
                ],
            }

            rest_transport = operations_v1.OperationsRestTransport(
                host=self._host,
                # use the credentials which are saved
                credentials=self._credentials,
                scopes=self._scopes,
                http_options=http_options,
                path_prefix="v1",
            )

            self._operations_client = operations_v1.AbstractOperationsClient(
                transport=rest_transport
            )

        # Return the client from cache.
        return self._operations_client

    class _CreateBinding(
        _BaseAgentRegistryRestTransport._BaseCreateBinding, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.CreateBinding")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.CreateBindingRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the create binding method over HTTP.

            Args:
                request (~.agentregistry_service.CreateBindingRequest):
                    The request object. Message for creating a Binding
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseCreateBinding._get_http_options()
            )
            request, metadata = self._interceptor.pre_create_binding(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseCreateBinding,
                    "_BaseCreateBinding__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.CreateBinding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateBinding",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._CreateBinding._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_binding(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_binding_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.create_binding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateBinding",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateService(
        _BaseAgentRegistryRestTransport._BaseCreateService, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.CreateService")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.CreateServiceRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the create service method over HTTP.

            Args:
                request (~.agentregistry_service.CreateServiceRequest):
                    The request object. Message for creating a Service
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseCreateService._get_http_options()
            )
            request, metadata = self._interceptor.pre_create_service(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseCreateService,
                    "_BaseCreateService__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.CreateService",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateService",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._CreateService._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_service(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_service_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.create_service",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateService",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateSkill(
        _BaseAgentRegistryRestTransport._BaseCreateSkill, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.CreateSkill")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.CreateSkillRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the create skill method over HTTP.

            Args:
                request (~.agentregistry_service.CreateSkillRequest):
                    The request object. =========================================================================
                # Skills Messages

                Message requesting creation of a logical
                Skill container.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseCreateSkill._get_http_options()
            )
            request, metadata = self._interceptor.pre_create_skill(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseCreateSkill,
                    "_BaseCreateSkill__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.CreateSkill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateSkill",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._CreateSkill._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_skill(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_skill_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.create_skill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateSkill",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateSkillRevision(
        _BaseAgentRegistryRestTransport._BaseCreateSkillRevision, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.CreateSkillRevision")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.CreateSkillRevisionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the create skill revision method over HTTP.

            Args:
                request (~.agentregistry_service.CreateSkillRevisionRequest):
                    The request object. Requesting creation of a new
                SkillRevision snapshot.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseCreateSkillRevision._get_http_options()
            request, metadata = self._interceptor.pre_create_skill_revision(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseCreateSkillRevision,
                    "_BaseCreateSkillRevision__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.CreateSkillRevision",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateSkillRevision",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._CreateSkillRevision._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_skill_revision(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_skill_revision_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.create_skill_revision",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CreateSkillRevision",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _DeleteBinding(
        _BaseAgentRegistryRestTransport._BaseDeleteBinding, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.DeleteBinding")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.DeleteBindingRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the delete binding method over HTTP.

            Args:
                request (~.agentregistry_service.DeleteBindingRequest):
                    The request object. Message for deleting a Binding
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseDeleteBinding._get_http_options()
            )
            request, metadata = self._interceptor.pre_delete_binding(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseDeleteBinding,
                    "_BaseDeleteBinding__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.DeleteBinding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteBinding",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._DeleteBinding._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_delete_binding(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_delete_binding_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.delete_binding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteBinding",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _DeleteService(
        _BaseAgentRegistryRestTransport._BaseDeleteService, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.DeleteService")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.DeleteServiceRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the delete service method over HTTP.

            Args:
                request (~.agentregistry_service.DeleteServiceRequest):
                    The request object. Message for deleting a Service
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseDeleteService._get_http_options()
            )
            request, metadata = self._interceptor.pre_delete_service(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseDeleteService,
                    "_BaseDeleteService__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.DeleteService",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteService",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._DeleteService._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_delete_service(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_delete_service_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.delete_service",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteService",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _DeleteSkill(
        _BaseAgentRegistryRestTransport._BaseDeleteSkill, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.DeleteSkill")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.DeleteSkillRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the delete skill method over HTTP.

            Args:
                request (~.agentregistry_service.DeleteSkillRequest):
                    The request object. Message requesting deletion of a
                Skill.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseDeleteSkill._get_http_options()
            )
            request, metadata = self._interceptor.pre_delete_skill(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseDeleteSkill,
                    "_BaseDeleteSkill__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.DeleteSkill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteSkill",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._DeleteSkill._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_delete_skill(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_delete_skill_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.delete_skill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteSkill",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _DeleteSkillRevision(
        _BaseAgentRegistryRestTransport._BaseDeleteSkillRevision, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.DeleteSkillRevision")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.DeleteSkillRevisionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the delete skill revision method over HTTP.

            Args:
                request (~.agentregistry_service.DeleteSkillRevisionRequest):
                    The request object. Requesting deletion of a specific
                Revision.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseDeleteSkillRevision._get_http_options()
            request, metadata = self._interceptor.pre_delete_skill_revision(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseDeleteSkillRevision,
                    "_BaseDeleteSkillRevision__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.DeleteSkillRevision",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteSkillRevision",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._DeleteSkillRevision._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_delete_skill_revision(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_delete_skill_revision_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.delete_skill_revision",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteSkillRevision",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _FetchAvailableBindings(
        _BaseAgentRegistryRestTransport._BaseFetchAvailableBindings,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.FetchAvailableBindings")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.FetchAvailableBindingsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.FetchAvailableBindingsResponse:
            r"""Call the fetch available bindings method over HTTP.

            Args:
                request (~.agentregistry_service.FetchAvailableBindingsRequest):
                    The request object. Message for fetching available
                Bindings.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.FetchAvailableBindingsResponse:
                    Message for response to fetching
                available Bindings.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseFetchAvailableBindings._get_http_options()
            request, metadata = self._interceptor.pre_fetch_available_bindings(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseFetchAvailableBindings,
                    "_BaseFetchAvailableBindings__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.FetchAvailableBindings",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "FetchAvailableBindings",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._FetchAvailableBindings._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.FetchAvailableBindingsResponse()
            pb_resp = agentregistry_service.FetchAvailableBindingsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_fetch_available_bindings(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_fetch_available_bindings_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.FetchAvailableBindingsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.fetch_available_bindings",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "FetchAvailableBindings",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetAgent(
        _BaseAgentRegistryRestTransport._BaseGetAgent, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetAgent")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetAgentRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agent.Agent:
            r"""Call the get agent method over HTTP.

            Args:
                request (~.agentregistry_service.GetAgentRequest):
                    The request object. Message for getting a Agent
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agent.Agent:
                    Represents an Agent.
                "A2A" below refers to the Agent-to-Agent
                protocol.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetAgent._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_agent(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetAgent,
                    "_BaseGetAgent__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetAgent",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAgent",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetAgent._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agent.Agent()
            pb_resp = agent.Agent.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_agent(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_agent_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agent.Agent.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_agent",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAgent",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetAiApplication(
        _BaseAgentRegistryRestTransport._BaseGetAiApplication, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetAiApplication")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetAiApplicationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ai_application.AiApplication:
            r"""Call the get ai application method over HTTP.

            Args:
                request (~.agentregistry_service.GetAiApplicationRequest):
                    The request object. Message for getting an AI
                Application.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ai_application.AiApplication:
                    Represents an AI Application.
            """

            http_options = _BaseAgentRegistryRestTransport._BaseGetAiApplication._get_http_options()
            request, metadata = self._interceptor.pre_get_ai_application(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetAiApplication,
                    "_BaseGetAiApplication__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetAiApplication",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplication",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetAiApplication._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ai_application.AiApplication()
            pb_resp = ai_application.AiApplication.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_ai_application(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_ai_application_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = ai_application.AiApplication.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_ai_application",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplication",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetAiApplicationAgent(
        _BaseAgentRegistryRestTransport._BaseGetAiApplicationAgent,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetAiApplicationAgent")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetAiApplicationAgentRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agent.Agent:
            r"""Call the get ai application agent method over HTTP.

            Args:
                request (~.agentregistry_service.GetAiApplicationAgentRequest):
                    The request object. Message for getting an Agent under an
                AI Application.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agent.Agent:
                    Represents an Agent.
                "A2A" below refers to the Agent-to-Agent
                protocol.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseGetAiApplicationAgent._get_http_options()
            request, metadata = self._interceptor.pre_get_ai_application_agent(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetAiApplicationAgent,
                    "_BaseGetAiApplicationAgent__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetAiApplicationAgent",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplicationAgent",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetAiApplicationAgent._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agent.Agent()
            pb_resp = agent.Agent.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_ai_application_agent(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_ai_application_agent_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agent.Agent.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_ai_application_agent",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplicationAgent",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetAiApplicationEndpoint(
        _BaseAgentRegistryRestTransport._BaseGetAiApplicationEndpoint,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetAiApplicationEndpoint")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetAiApplicationEndpointRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> endpoint.Endpoint:
            r"""Call the get ai application
            endpoint method over HTTP.

                Args:
                    request (~.agentregistry_service.GetAiApplicationEndpointRequest):
                        The request object. Message for getting an Endpoint under
                    an AI Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.endpoint.Endpoint:
                        Represents an Endpoint.
            """

            http_options = _BaseAgentRegistryRestTransport._BaseGetAiApplicationEndpoint._get_http_options()
            request, metadata = self._interceptor.pre_get_ai_application_endpoint(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetAiApplicationEndpoint,
                    "_BaseGetAiApplicationEndpoint__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetAiApplicationEndpoint",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplicationEndpoint",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AgentRegistryRestTransport._GetAiApplicationEndpoint._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = endpoint.Endpoint()
            pb_resp = endpoint.Endpoint.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_ai_application_endpoint(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_ai_application_endpoint_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = endpoint.Endpoint.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_ai_application_endpoint",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplicationEndpoint",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetAiApplicationMcpServer(
        _BaseAgentRegistryRestTransport._BaseGetAiApplicationMcpServer,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetAiApplicationMcpServer")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetAiApplicationMcpServerRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> mcp_server.McpServer:
            r"""Call the get ai application mcp
            server method over HTTP.

                Args:
                    request (~.agentregistry_service.GetAiApplicationMcpServerRequest):
                        The request object. Message for getting an McpServer
                    under an AI Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.mcp_server.McpServer:
                        Represents an MCP (Model Context
                    Protocol) Server.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseGetAiApplicationMcpServer._get_http_options()
            request, metadata = self._interceptor.pre_get_ai_application_mcp_server(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetAiApplicationMcpServer,
                    "_BaseGetAiApplicationMcpServer__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetAiApplicationMcpServer",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplicationMcpServer",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AgentRegistryRestTransport._GetAiApplicationMcpServer._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = mcp_server.McpServer()
            pb_resp = mcp_server.McpServer.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_ai_application_mcp_server(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_get_ai_application_mcp_server_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = mcp_server.McpServer.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_ai_application_mcp_server",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetAiApplicationMcpServer",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetBinding(
        _BaseAgentRegistryRestTransport._BaseGetBinding, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetBinding")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetBindingRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> binding.Binding:
            r"""Call the get binding method over HTTP.

            Args:
                request (~.agentregistry_service.GetBindingRequest):
                    The request object. Message for getting a Binding
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.binding.Binding:
                    Represents a user-defined Binding.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetBinding._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_binding(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetBinding,
                    "_BaseGetBinding__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetBinding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetBinding",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetBinding._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = binding.Binding()
            pb_resp = binding.Binding.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_binding(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_binding_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = binding.Binding.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_binding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetBinding",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetEndpoint(
        _BaseAgentRegistryRestTransport._BaseGetEndpoint, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetEndpoint")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetEndpointRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> endpoint.Endpoint:
            r"""Call the get endpoint method over HTTP.

            Args:
                request (~.agentregistry_service.GetEndpointRequest):
                    The request object. Message for getting a Endpoint
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.endpoint.Endpoint:
                    Represents an Endpoint.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetEndpoint._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_endpoint(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetEndpoint,
                    "_BaseGetEndpoint__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetEndpoint",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetEndpoint",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetEndpoint._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = endpoint.Endpoint()
            pb_resp = endpoint.Endpoint.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_endpoint(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_endpoint_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = endpoint.Endpoint.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_endpoint",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetEndpoint",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetFinding(
        _BaseAgentRegistryRestTransport._BaseGetFinding, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetFinding")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetFindingRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> finding.Finding:
            r"""Call the get finding method over HTTP.

            Args:
                request (~.agentregistry_service.GetFindingRequest):
                    The request object. Message for getting a Finding.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.finding.Finding:
                    Represents a security Finding.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetFinding._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_finding(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetFinding,
                    "_BaseGetFinding__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetFinding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetFinding",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetFinding._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = finding.Finding()
            pb_resp = finding.Finding.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_finding(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_finding_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = finding.Finding.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_finding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetFinding",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetMcpServer(
        _BaseAgentRegistryRestTransport._BaseGetMcpServer, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetMcpServer")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetMcpServerRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> mcp_server.McpServer:
            r"""Call the get mcp server method over HTTP.

            Args:
                request (~.agentregistry_service.GetMcpServerRequest):
                    The request object. Message for getting a McpServer
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.mcp_server.McpServer:
                    Represents an MCP (Model Context
                Protocol) Server.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetMcpServer._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_mcp_server(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetMcpServer,
                    "_BaseGetMcpServer__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetMcpServer",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetMcpServer",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetMcpServer._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = mcp_server.McpServer()
            pb_resp = mcp_server.McpServer.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_mcp_server(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_mcp_server_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = mcp_server.McpServer.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_mcp_server",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetMcpServer",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetPublisher(
        _BaseAgentRegistryRestTransport._BaseGetPublisher, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetPublisher")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetPublisherRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> skill.Publisher:
            r"""Call the get publisher method over HTTP.

            Args:
                request (~.agentregistry_service.GetPublisherRequest):
                    The request object. Requesting details of a specific
                Publisher.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.skill.Publisher:
                    Represents a verified Publisher of Skills. Prepopulated
                publishers include ``publishers/cloud.google.com`` and
                ``publishers/workspace.google.com``.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetPublisher._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_publisher(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetPublisher,
                    "_BaseGetPublisher__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetPublisher",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetPublisher",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetPublisher._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = skill.Publisher()
            pb_resp = skill.Publisher.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_publisher(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_publisher_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = skill.Publisher.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_publisher",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetPublisher",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetService(
        _BaseAgentRegistryRestTransport._BaseGetService, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetService")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetServiceRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> service.Service:
            r"""Call the get service method over HTTP.

            Args:
                request (~.agentregistry_service.GetServiceRequest):
                    The request object. Message for getting a Service
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.service.Service:
                    Represents a user-defined Service.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetService._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_service(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetService,
                    "_BaseGetService__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetService",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetService",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetService._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = service.Service()
            pb_resp = service.Service.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_service(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_service_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = service.Service.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_service",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetService",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetSkill(
        _BaseAgentRegistryRestTransport._BaseGetSkill, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetSkill")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetSkillRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> skill.Skill:
            r"""Call the get skill method over HTTP.

            Args:
                request (~.agentregistry_service.GetSkillRequest):
                    The request object. Message requesting details of a
                Skill.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.skill.Skill:
                    Represents an Executable Agent Skill
                or a Composite Tool Suite (Bundle).
                Sibling resource with Agent and
                McpServer under
                agentregistry.googleapis.com.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetSkill._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_skill(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetSkill,
                    "_BaseGetSkill__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetSkill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetSkill",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetSkill._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = skill.Skill()
            pb_resp = skill.Skill.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_skill(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_skill_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = skill.Skill.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_skill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetSkill",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetSkillEncryptionSpec(
        _BaseAgentRegistryRestTransport._BaseGetSkillEncryptionSpec,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetSkillEncryptionSpec")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetSkillEncryptionSpecRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> skill_encryption_spec.SkillEncryptionSpec:
            r"""Call the get skill encryption spec method over HTTP.

            Args:
                request (~.agentregistry_service.GetSkillEncryptionSpecRequest):
                    The request object. Message for requesting a
                SkillEncryptionSpec.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.skill_encryption_spec.SkillEncryptionSpec:
                    Once the SkillEncryptionSpec is
                configured, new Skill payloads are
                protected using the provided
                customer-managed encryption key instead
                of a Google-managed encryption key.

                SkillEncryptionSpec cannot be set if any
                Skills have already been created in the
                project and location.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseGetSkillEncryptionSpec._get_http_options()
            request, metadata = self._interceptor.pre_get_skill_encryption_spec(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetSkillEncryptionSpec,
                    "_BaseGetSkillEncryptionSpec__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetSkillEncryptionSpec",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetSkillEncryptionSpec",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetSkillEncryptionSpec._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = skill_encryption_spec.SkillEncryptionSpec()
            pb_resp = skill_encryption_spec.SkillEncryptionSpec.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_skill_encryption_spec(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_skill_encryption_spec_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        skill_encryption_spec.SkillEncryptionSpec.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_skill_encryption_spec",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetSkillEncryptionSpec",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetSkillRevision(
        _BaseAgentRegistryRestTransport._BaseGetSkillRevision, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetSkillRevision")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.GetSkillRevisionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> skill.SkillRevision:
            r"""Call the get skill revision method over HTTP.

            Args:
                request (~.agentregistry_service.GetSkillRevisionRequest):
                    The request object. Requesting details of a Revision.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.skill.SkillRevision:
                    Represents an immutable, versioned
                snapshot of a Skill package.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseGetSkillRevision._get_http_options()
            request, metadata = self._interceptor.pre_get_skill_revision(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetSkillRevision,
                    "_BaseGetSkillRevision__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetSkillRevision",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetSkillRevision",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetSkillRevision._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = skill.SkillRevision()
            pb_resp = skill.SkillRevision.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_skill_revision(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_skill_revision_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = skill.SkillRevision.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.get_skill_revision",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetSkillRevision",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAgents(
        _BaseAgentRegistryRestTransport._BaseListAgents, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListAgents")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListAgentsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListAgentsResponse:
            r"""Call the list agents method over HTTP.

            Args:
                request (~.agentregistry_service.ListAgentsRequest):
                    The request object. Message for requesting list of Agents
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListAgentsResponse:
                    Message for response to listing
                Agents

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListAgents._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_agents(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListAgents,
                    "_BaseListAgents__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListAgents",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAgents",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListAgents._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListAgentsResponse()
            pb_resp = agentregistry_service.ListAgentsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_agents(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_agents_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agentregistry_service.ListAgentsResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_agents",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAgents",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAiApplicationAgents(
        _BaseAgentRegistryRestTransport._BaseListAiApplicationAgents,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListAiApplicationAgents")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListAiApplicationAgentsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListAiApplicationAgentsResponse:
            r"""Call the list ai application
            agents method over HTTP.

                Args:
                    request (~.agentregistry_service.ListAiApplicationAgentsRequest):
                        The request object. Message for requesting list of Agents
                    under an AI Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.agentregistry_service.ListAiApplicationAgentsResponse:
                        Message for response to listing
                    Agents under an AI Application.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseListAiApplicationAgents._get_http_options()
            request, metadata = self._interceptor.pre_list_ai_application_agents(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListAiApplicationAgents,
                    "_BaseListAiApplicationAgents__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListAiApplicationAgents",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplicationAgents",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AgentRegistryRestTransport._ListAiApplicationAgents._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListAiApplicationAgentsResponse()
            pb_resp = agentregistry_service.ListAiApplicationAgentsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ai_application_agents(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_ai_application_agents_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListAiApplicationAgentsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_ai_application_agents",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplicationAgents",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAiApplicationEndpoints(
        _BaseAgentRegistryRestTransport._BaseListAiApplicationEndpoints,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListAiApplicationEndpoints")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListAiApplicationEndpointsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListAiApplicationEndpointsResponse:
            r"""Call the list ai application
            endpoints method over HTTP.

                Args:
                    request (~.agentregistry_service.ListAiApplicationEndpointsRequest):
                        The request object. Message for requesting list of
                    Endpoints under an AI Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.agentregistry_service.ListAiApplicationEndpointsResponse:
                        Message for response to listing
                    Endpoints under an AI Application.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseListAiApplicationEndpoints._get_http_options()
            request, metadata = self._interceptor.pre_list_ai_application_endpoints(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListAiApplicationEndpoints,
                    "_BaseListAiApplicationEndpoints__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListAiApplicationEndpoints",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplicationEndpoints",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AgentRegistryRestTransport._ListAiApplicationEndpoints._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListAiApplicationEndpointsResponse()
            pb_resp = agentregistry_service.ListAiApplicationEndpointsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ai_application_endpoints(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_list_ai_application_endpoints_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agentregistry_service.ListAiApplicationEndpointsResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_ai_application_endpoints",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplicationEndpoints",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAiApplicationMcpServers(
        _BaseAgentRegistryRestTransport._BaseListAiApplicationMcpServers,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListAiApplicationMcpServers")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListAiApplicationMcpServersRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListAiApplicationMcpServersResponse:
            r"""Call the list ai application mcp
            servers method over HTTP.

                Args:
                    request (~.agentregistry_service.ListAiApplicationMcpServersRequest):
                        The request object. Message for requesting list of
                    McpServers under an AI Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.agentregistry_service.ListAiApplicationMcpServersResponse:
                        Message for response to listing
                    McpServers under an AI Application.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseListAiApplicationMcpServers._get_http_options()
            request, metadata = self._interceptor.pre_list_ai_application_mcp_servers(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListAiApplicationMcpServers,
                    "_BaseListAiApplicationMcpServers__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListAiApplicationMcpServers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplicationMcpServers",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AgentRegistryRestTransport._ListAiApplicationMcpServers._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListAiApplicationMcpServersResponse()
            pb_resp = agentregistry_service.ListAiApplicationMcpServersResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ai_application_mcp_servers(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_list_ai_application_mcp_servers_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agentregistry_service.ListAiApplicationMcpServersResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_ai_application_mcp_servers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplicationMcpServers",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAiApplications(
        _BaseAgentRegistryRestTransport._BaseListAiApplications, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListAiApplications")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListAiApplicationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListAiApplicationsResponse:
            r"""Call the list ai applications method over HTTP.

            Args:
                request (~.agentregistry_service.ListAiApplicationsRequest):
                    The request object. Message for requesting a list of
                AiApplications.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListAiApplicationsResponse:
                    Message for response to listing
                AiApplications.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseListAiApplications._get_http_options()
            request, metadata = self._interceptor.pre_list_ai_applications(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListAiApplications,
                    "_BaseListAiApplications__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListAiApplications",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplications",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListAiApplications._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListAiApplicationsResponse()
            pb_resp = agentregistry_service.ListAiApplicationsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ai_applications(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_ai_applications_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListAiApplicationsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_ai_applications",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListAiApplications",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListBindings(
        _BaseAgentRegistryRestTransport._BaseListBindings, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListBindings")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListBindingsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListBindingsResponse:
            r"""Call the list bindings method over HTTP.

            Args:
                request (~.agentregistry_service.ListBindingsRequest):
                    The request object. Message for requesting a list of
                Bindings.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListBindingsResponse:
                    Message for response to listing
                Bindings

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListBindings._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_bindings(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListBindings,
                    "_BaseListBindings__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListBindings",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListBindings",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListBindings._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListBindingsResponse()
            pb_resp = agentregistry_service.ListBindingsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_bindings(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_bindings_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListBindingsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_bindings",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListBindings",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListEndpoints(
        _BaseAgentRegistryRestTransport._BaseListEndpoints, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListEndpoints")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListEndpointsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListEndpointsResponse:
            r"""Call the list endpoints method over HTTP.

            Args:
                request (~.agentregistry_service.ListEndpointsRequest):
                    The request object. Message for requesting list of
                Endpoints
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListEndpointsResponse:
                    Message for response to listing
                Endpoints

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListEndpoints._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_endpoints(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListEndpoints,
                    "_BaseListEndpoints__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListEndpoints",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListEndpoints",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListEndpoints._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListEndpointsResponse()
            pb_resp = agentregistry_service.ListEndpointsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_endpoints(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_endpoints_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListEndpointsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_endpoints",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListEndpoints",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListFindings(
        _BaseAgentRegistryRestTransport._BaseListFindings, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListFindings")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListFindingsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListFindingsResponse:
            r"""Call the list findings method over HTTP.

            Args:
                request (~.agentregistry_service.ListFindingsRequest):
                    The request object. Message for requesting list of
                Findings.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListFindingsResponse:
                    Message for response to listing
                Findings.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListFindings._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_findings(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListFindings,
                    "_BaseListFindings__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListFindings",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListFindings",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListFindings._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListFindingsResponse()
            pb_resp = agentregistry_service.ListFindingsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_findings(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_findings_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListFindingsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_findings",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListFindings",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListMcpServers(
        _BaseAgentRegistryRestTransport._BaseListMcpServers, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListMcpServers")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListMcpServersRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListMcpServersResponse:
            r"""Call the list mcp servers method over HTTP.

            Args:
                request (~.agentregistry_service.ListMcpServersRequest):
                    The request object. Message for requesting list of
                McpServers
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListMcpServersResponse:
                    Message for response to listing
                McpServers

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListMcpServers._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_mcp_servers(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListMcpServers,
                    "_BaseListMcpServers__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListMcpServers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListMcpServers",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListMcpServers._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListMcpServersResponse()
            pb_resp = agentregistry_service.ListMcpServersResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_mcp_servers(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_mcp_servers_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListMcpServersResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_mcp_servers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListMcpServers",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListPublishers(
        _BaseAgentRegistryRestTransport._BaseListPublishers, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListPublishers")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListPublishersRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListPublishersResponse:
            r"""Call the list publishers method over HTTP.

            Args:
                request (~.agentregistry_service.ListPublishersRequest):
                    The request object. Requesting a list of Publishers.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListPublishersResponse:
                    Response listing Publishers.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListPublishers._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_publishers(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListPublishers,
                    "_BaseListPublishers__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListPublishers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListPublishers",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListPublishers._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListPublishersResponse()
            pb_resp = agentregistry_service.ListPublishersResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_publishers(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_publishers_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListPublishersResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_publishers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListPublishers",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListServices(
        _BaseAgentRegistryRestTransport._BaseListServices, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListServices")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListServicesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListServicesResponse:
            r"""Call the list services method over HTTP.

            Args:
                request (~.agentregistry_service.ListServicesRequest):
                    The request object. Message for requesting list of
                Services
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListServicesResponse:
                    Message for response to listing
                Services

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListServices._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_services(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListServices,
                    "_BaseListServices__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListServices",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListServices",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListServices._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListServicesResponse()
            pb_resp = agentregistry_service.ListServicesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_services(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_services_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListServicesResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_services",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListServices",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListSkillRevisions(
        _BaseAgentRegistryRestTransport._BaseListSkillRevisions, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListSkillRevisions")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListSkillRevisionsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListSkillRevisionsResponse:
            r"""Call the list skill revisions method over HTTP.

            Args:
                request (~.agentregistry_service.ListSkillRevisionsRequest):
                    The request object. Requesting a list of Revisions under
                a Skill.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListSkillRevisionsResponse:
                    Response listing Revisions.
            """

            http_options = _BaseAgentRegistryRestTransport._BaseListSkillRevisions._get_http_options()
            request, metadata = self._interceptor.pre_list_skill_revisions(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListSkillRevisions,
                    "_BaseListSkillRevisions__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListSkillRevisions",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListSkillRevisions",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListSkillRevisions._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListSkillRevisionsResponse()
            pb_resp = agentregistry_service.ListSkillRevisionsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_skill_revisions(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_skill_revisions_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.ListSkillRevisionsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_skill_revisions",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListSkillRevisions",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListSkills(
        _BaseAgentRegistryRestTransport._BaseListSkills, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListSkills")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.ListSkillsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.ListSkillsResponse:
            r"""Call the list skills method over HTTP.

            Args:
                request (~.agentregistry_service.ListSkillsRequest):
                    The request object. Requesting a list of Skills inside a
                location.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.ListSkillsResponse:
                    Response structure listing logical
                Skills.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListSkills._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_skills(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListSkills,
                    "_BaseListSkills__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListSkills",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListSkills",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListSkills._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.ListSkillsResponse()
            pb_resp = agentregistry_service.ListSkillsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_skills(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_skills_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agentregistry_service.ListSkillsResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.list_skills",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListSkills",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchAgents(
        _BaseAgentRegistryRestTransport._BaseSearchAgents, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.SearchAgents")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.SearchAgentsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.SearchAgentsResponse:
            r"""Call the search agents method over HTTP.

            Args:
                request (~.agentregistry_service.SearchAgentsRequest):
                    The request object. Message for searching Agents
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.SearchAgentsResponse:
                    Message for response to searching
                Agents

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseSearchAgents._get_http_options()
            )
            request, metadata = self._interceptor.pre_search_agents(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseSearchAgents,
                    "_BaseSearchAgents__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.SearchAgents",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "SearchAgents",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._SearchAgents._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.SearchAgentsResponse()
            pb_resp = agentregistry_service.SearchAgentsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_agents(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_search_agents_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.SearchAgentsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.search_agents",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "SearchAgents",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchMcpServers(
        _BaseAgentRegistryRestTransport._BaseSearchMcpServers, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.SearchMcpServers")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.SearchMcpServersRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.SearchMcpServersResponse:
            r"""Call the search mcp servers method over HTTP.

            Args:
                request (~.agentregistry_service.SearchMcpServersRequest):
                    The request object. Message for searching MCP Servers
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.SearchMcpServersResponse:
                    Message for response to searching MCP
                Servers

            """

            http_options = _BaseAgentRegistryRestTransport._BaseSearchMcpServers._get_http_options()
            request, metadata = self._interceptor.pre_search_mcp_servers(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseSearchMcpServers,
                    "_BaseSearchMcpServers__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.SearchMcpServers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "SearchMcpServers",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._SearchMcpServers._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.SearchMcpServersResponse()
            pb_resp = agentregistry_service.SearchMcpServersResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_mcp_servers(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_search_mcp_servers_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.SearchMcpServersResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.search_mcp_servers",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "SearchMcpServers",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSkills(
        _BaseAgentRegistryRestTransport._BaseSearchSkills, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.SearchSkills")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.SearchSkillsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistry_service.SearchSkillsResponse:
            r"""Call the search skills method over HTTP.

            Args:
                request (~.agentregistry_service.SearchSkillsRequest):
                    The request object. Requesting a deep search of Skills.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.agentregistry_service.SearchSkillsResponse:
                    Response listing searched Skills.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseSearchSkills._get_http_options()
            )
            request, metadata = self._interceptor.pre_search_skills(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseSearchSkills,
                    "_BaseSearchSkills__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.SearchSkills",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "SearchSkills",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._SearchSkills._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = agentregistry_service.SearchSkillsResponse()
            pb_resp = agentregistry_service.SearchSkillsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_skills(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_search_skills_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        agentregistry_service.SearchSkillsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.search_skills",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "SearchSkills",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdateBinding(
        _BaseAgentRegistryRestTransport._BaseUpdateBinding, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.UpdateBinding")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.UpdateBindingRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the update binding method over HTTP.

            Args:
                request (~.agentregistry_service.UpdateBindingRequest):
                    The request object. Message for updating a Binding
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseUpdateBinding._get_http_options()
            )
            request, metadata = self._interceptor.pre_update_binding(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseUpdateBinding,
                    "_BaseUpdateBinding__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.UpdateBinding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateBinding",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._UpdateBinding._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_binding(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_update_binding_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.update_binding",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateBinding",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdateService(
        _BaseAgentRegistryRestTransport._BaseUpdateService, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.UpdateService")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.UpdateServiceRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the update service method over HTTP.

            Args:
                request (~.agentregistry_service.UpdateServiceRequest):
                    The request object. Message for updating a Service
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseUpdateService._get_http_options()
            )
            request, metadata = self._interceptor.pre_update_service(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseUpdateService,
                    "_BaseUpdateService__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.UpdateService",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateService",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._UpdateService._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_service(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_update_service_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.update_service",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateService",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdateSkill(
        _BaseAgentRegistryRestTransport._BaseUpdateSkill, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.UpdateSkill")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.UpdateSkillRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the update skill method over HTTP.

            Args:
                request (~.agentregistry_service.UpdateSkillRequest):
                    The request object. Message requesting a metadata update
                of a Skill.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseUpdateSkill._get_http_options()
            )
            request, metadata = self._interceptor.pre_update_skill(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseUpdateSkill,
                    "_BaseUpdateSkill__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.UpdateSkill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateSkill",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._UpdateSkill._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_skill(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_update_skill_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.update_skill",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateSkill",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdateSkillEncryptionSpec(
        _BaseAgentRegistryRestTransport._BaseUpdateSkillEncryptionSpec,
        AgentRegistryRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.UpdateSkillEncryptionSpec")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: agentregistry_service.UpdateSkillEncryptionSpecRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the update skill encryption
            spec method over HTTP.

                Args:
                    request (~.agentregistry_service.UpdateSkillEncryptionSpecRequest):
                        The request object. Message for updating a
                    SkillEncryptionSpec.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.operations_pb2.Operation:
                        This resource represents a
                    long-running operation that is the
                    result of a network API call.

            """

            http_options = _BaseAgentRegistryRestTransport._BaseUpdateSkillEncryptionSpec._get_http_options()
            request, metadata = self._interceptor.pre_update_skill_encryption_spec(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseUpdateSkillEncryptionSpec,
                    "_BaseUpdateSkillEncryptionSpec__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.UpdateSkillEncryptionSpec",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateSkillEncryptionSpec",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AgentRegistryRestTransport._UpdateSkillEncryptionSpec._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    body,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_skill_encryption_spec(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_update_skill_encryption_spec_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryClient.update_skill_encryption_spec",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "UpdateSkillEncryptionSpec",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def create_binding(
        self,
    ) -> Callable[
        [agentregistry_service.CreateBindingRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateBinding(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_service(
        self,
    ) -> Callable[
        [agentregistry_service.CreateServiceRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateService(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_skill(
        self,
    ) -> Callable[[agentregistry_service.CreateSkillRequest], operations_pb2.Operation]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateSkill(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.CreateSkillRevisionRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateSkillRevision(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def delete_binding(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteBindingRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._DeleteBinding(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def delete_service(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteServiceRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._DeleteService(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def delete_skill(
        self,
    ) -> Callable[[agentregistry_service.DeleteSkillRequest], operations_pb2.Operation]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._DeleteSkill(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def delete_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteSkillRevisionRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._DeleteSkillRevision(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def fetch_available_bindings(
        self,
    ) -> Callable[
        [agentregistry_service.FetchAvailableBindingsRequest],
        agentregistry_service.FetchAvailableBindingsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._FetchAvailableBindings(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_agent(
        self,
    ) -> Callable[[agentregistry_service.GetAgentRequest], agent.Agent]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAgent(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_ai_application(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationRequest], ai_application.AiApplication
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAiApplication(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_ai_application_agent(
        self,
    ) -> Callable[[agentregistry_service.GetAiApplicationAgentRequest], agent.Agent]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAiApplicationAgent(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_ai_application_endpoint(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationEndpointRequest], endpoint.Endpoint
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAiApplicationEndpoint(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_ai_application_mcp_server(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationMcpServerRequest], mcp_server.McpServer
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAiApplicationMcpServer(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_binding(
        self,
    ) -> Callable[[agentregistry_service.GetBindingRequest], binding.Binding]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetBinding(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_endpoint(
        self,
    ) -> Callable[[agentregistry_service.GetEndpointRequest], endpoint.Endpoint]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetEndpoint(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_finding(
        self,
    ) -> Callable[[agentregistry_service.GetFindingRequest], finding.Finding]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetFinding(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_mcp_server(
        self,
    ) -> Callable[[agentregistry_service.GetMcpServerRequest], mcp_server.McpServer]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetMcpServer(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_publisher(
        self,
    ) -> Callable[[agentregistry_service.GetPublisherRequest], skill.Publisher]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetPublisher(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_service(
        self,
    ) -> Callable[[agentregistry_service.GetServiceRequest], service.Service]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetService(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_skill(
        self,
    ) -> Callable[[agentregistry_service.GetSkillRequest], skill.Skill]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetSkill(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_skill_encryption_spec(
        self,
    ) -> Callable[
        [agentregistry_service.GetSkillEncryptionSpecRequest],
        skill_encryption_spec.SkillEncryptionSpec,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetSkillEncryptionSpec(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_skill_revision(
        self,
    ) -> Callable[[agentregistry_service.GetSkillRevisionRequest], skill.SkillRevision]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetSkillRevision(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_agents(
        self,
    ) -> Callable[
        [agentregistry_service.ListAgentsRequest],
        agentregistry_service.ListAgentsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAgents(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ai_application_agents(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationAgentsRequest],
        agentregistry_service.ListAiApplicationAgentsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAiApplicationAgents(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ai_application_endpoints(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationEndpointsRequest],
        agentregistry_service.ListAiApplicationEndpointsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAiApplicationEndpoints(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ai_application_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationMcpServersRequest],
        agentregistry_service.ListAiApplicationMcpServersResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAiApplicationMcpServers(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ai_applications(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationsRequest],
        agentregistry_service.ListAiApplicationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAiApplications(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_bindings(
        self,
    ) -> Callable[
        [agentregistry_service.ListBindingsRequest],
        agentregistry_service.ListBindingsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListBindings(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_endpoints(
        self,
    ) -> Callable[
        [agentregistry_service.ListEndpointsRequest],
        agentregistry_service.ListEndpointsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListEndpoints(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_findings(
        self,
    ) -> Callable[
        [agentregistry_service.ListFindingsRequest],
        agentregistry_service.ListFindingsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListFindings(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.ListMcpServersRequest],
        agentregistry_service.ListMcpServersResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListMcpServers(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_publishers(
        self,
    ) -> Callable[
        [agentregistry_service.ListPublishersRequest],
        agentregistry_service.ListPublishersResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListPublishers(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_services(
        self,
    ) -> Callable[
        [agentregistry_service.ListServicesRequest],
        agentregistry_service.ListServicesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListServices(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_skill_revisions(
        self,
    ) -> Callable[
        [agentregistry_service.ListSkillRevisionsRequest],
        agentregistry_service.ListSkillRevisionsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListSkillRevisions(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_skills(
        self,
    ) -> Callable[
        [agentregistry_service.ListSkillsRequest],
        agentregistry_service.ListSkillsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListSkills(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_agents(
        self,
    ) -> Callable[
        [agentregistry_service.SearchAgentsRequest],
        agentregistry_service.SearchAgentsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchAgents(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.SearchMcpServersRequest],
        agentregistry_service.SearchMcpServersResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchMcpServers(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_skills(
        self,
    ) -> Callable[
        [agentregistry_service.SearchSkillsRequest],
        agentregistry_service.SearchSkillsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSkills(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_binding(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateBindingRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdateBinding(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_service(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateServiceRequest], operations_pb2.Operation
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdateService(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_skill(
        self,
    ) -> Callable[[agentregistry_service.UpdateSkillRequest], operations_pb2.Operation]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdateSkill(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_skill_encryption_spec(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateSkillEncryptionSpecRequest],
        operations_pb2.Operation,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdateSkillEncryptionSpec(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_location(self):
        return self._GetLocation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _GetLocation(
        _BaseAgentRegistryRestTransport._BaseGetLocation, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetLocation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: locations_pb2.GetLocationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> locations_pb2.Location:
            r"""Call the get location method over HTTP.

            Args:
                request (locations_pb2.GetLocationRequest):
                    The request object for GetLocation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                locations_pb2.Location: Response from GetLocation method.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetLocation._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_location(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetLocation,
                    "_BaseGetLocation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetLocation",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetLocation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetLocation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = locations_pb2.Location()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_get_location(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryAsyncClient.GetLocation",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetLocation",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def list_locations(self):
        return self._ListLocations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _ListLocations(
        _BaseAgentRegistryRestTransport._BaseListLocations, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListLocations")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: locations_pb2.ListLocationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> locations_pb2.ListLocationsResponse:
            r"""Call the list locations method over HTTP.

            Args:
                request (locations_pb2.ListLocationsRequest):
                    The request object for ListLocations method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                locations_pb2.ListLocationsResponse: Response from ListLocations method.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListLocations._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_locations(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListLocations,
                    "_BaseListLocations__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListLocations",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListLocations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListLocations._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = locations_pb2.ListLocationsResponse()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_list_locations(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryAsyncClient.ListLocations",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListLocations",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def cancel_operation(self):
        return self._CancelOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _CancelOperation(
        _BaseAgentRegistryRestTransport._BaseCancelOperation, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.CancelOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.CancelOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> None:
            r"""Call the cancel operation method over HTTP.

            Args:
                request (operations_pb2.CancelOperationRequest):
                    The request object for CancelOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseCancelOperation._get_http_options()
            )
            request, metadata = self._interceptor.pre_cancel_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseCancelOperation,
                    "_BaseCancelOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.CancelOperation",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "CancelOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._CancelOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            return self._interceptor.post_cancel_operation(None)

    @property
    def delete_operation(self):
        return self._DeleteOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _DeleteOperation(
        _BaseAgentRegistryRestTransport._BaseDeleteOperation, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.DeleteOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.DeleteOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> None:
            r"""Call the delete operation method over HTTP.

            Args:
                request (operations_pb2.DeleteOperationRequest):
                    The request object for DeleteOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseDeleteOperation._get_http_options()
            )
            request, metadata = self._interceptor.pre_delete_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseDeleteOperation,
                    "_BaseDeleteOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.DeleteOperation",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "DeleteOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._DeleteOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            return self._interceptor.post_delete_operation(None)

    @property
    def get_operation(self):
        return self._GetOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _GetOperation(
        _BaseAgentRegistryRestTransport._BaseGetOperation, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.GetOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.GetOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the get operation method over HTTP.

            Args:
                request (operations_pb2.GetOperationRequest):
                    The request object for GetOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                operations_pb2.Operation: Response from GetOperation method.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseGetOperation._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_operation(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseGetOperation,
                    "_BaseGetOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.GetOperation",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._GetOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = operations_pb2.Operation()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_get_operation(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryAsyncClient.GetOperation",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "GetOperation",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def list_operations(self):
        return self._ListOperations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _ListOperations(
        _BaseAgentRegistryRestTransport._BaseListOperations, AgentRegistryRestStub
    ):
        def __hash__(self):
            return hash("AgentRegistryRestTransport.ListOperations")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.ListOperationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.ListOperationsResponse:
            r"""Call the list operations method over HTTP.

            Args:
                request (operations_pb2.ListOperationsRequest):
                    The request object for ListOperations method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                operations_pb2.ListOperationsResponse: Response from ListOperations method.
            """

            http_options = (
                _BaseAgentRegistryRestTransport._BaseListOperations._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_operations(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryRestTransport._BaseListOperations,
                    "_BaseListOperations__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.agentregistry_v1.AgentRegistryClient.ListOperations",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListOperations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryRestTransport._ListOperations._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = operations_pb2.ListOperationsResponse()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_list_operations(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistry_v1.AgentRegistryAsyncClient.ListOperations",
                    extra={
                        "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                        "rpcName": "ListOperations",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def kind(self) -> str:
        return "rest"

    def close(self):
        self._session.close()


__all__ = ("AgentRegistryRestTransport",)
