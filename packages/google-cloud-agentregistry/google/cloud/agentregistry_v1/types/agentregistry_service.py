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
from __future__ import annotations

from typing import MutableMapping, MutableSequence

import google.protobuf.field_mask_pb2 as field_mask_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import proto  # type: ignore

from google.cloud.agentregistry_v1.types import (
    agent,
    ai_application,
    endpoint,
    finding,
    mcp_server,
)
from google.cloud.agentregistry_v1.types import binding as gca_binding
from google.cloud.agentregistry_v1.types import service as gca_service
from google.cloud.agentregistry_v1.types import skill as gca_skill
from google.cloud.agentregistry_v1.types import (
    skill_encryption_spec as gca_skill_encryption_spec,
)

__protobuf__ = proto.module(
    package="google.cloud.agentregistry.v1",
    manifest={
        "SearchType",
        "ListAgentsRequest",
        "ListAgentsResponse",
        "SearchAgentsRequest",
        "SearchAgentsResponse",
        "GetAgentRequest",
        "GetAiApplicationAgentRequest",
        "ListAiApplicationAgentsRequest",
        "ListAiApplicationAgentsResponse",
        "ListEndpointsRequest",
        "ListEndpointsResponse",
        "GetEndpointRequest",
        "GetAiApplicationEndpointRequest",
        "ListAiApplicationEndpointsRequest",
        "ListAiApplicationEndpointsResponse",
        "ListMcpServersRequest",
        "ListMcpServersResponse",
        "SearchMcpServersRequest",
        "SearchMcpServersResponse",
        "GetMcpServerRequest",
        "GetAiApplicationMcpServerRequest",
        "ListAiApplicationMcpServersRequest",
        "ListAiApplicationMcpServersResponse",
        "ListServicesRequest",
        "ListServicesResponse",
        "GetServiceRequest",
        "CreateServiceRequest",
        "FetchAvailableBindingsRequest",
        "FetchAvailableBindingsResponse",
        "UpdateServiceRequest",
        "DeleteServiceRequest",
        "OperationMetadata",
        "ListBindingsRequest",
        "ListBindingsResponse",
        "GetBindingRequest",
        "CreateBindingRequest",
        "UpdateBindingRequest",
        "DeleteBindingRequest",
        "CreateSkillRequest",
        "GetSkillRequest",
        "UpdateSkillRequest",
        "DeleteSkillRequest",
        "ListSkillsRequest",
        "ListSkillsResponse",
        "SearchSkillsRequest",
        "SearchSkillsResponse",
        "CreateSkillRevisionRequest",
        "GetSkillRevisionRequest",
        "DeleteSkillRevisionRequest",
        "ListSkillRevisionsRequest",
        "ListSkillRevisionsResponse",
        "GetPublisherRequest",
        "ListPublishersRequest",
        "ListPublishersResponse",
        "GetAiApplicationRequest",
        "ListAiApplicationsRequest",
        "ListAiApplicationsResponse",
        "ListFindingsRequest",
        "ListFindingsResponse",
        "GetFindingRequest",
        "GetSkillEncryptionSpecRequest",
        "UpdateSkillEncryptionSpecRequest",
    },
)


class SearchType(proto.Enum):
    r"""The type of search to perform. Additional search types may be
    supported in the future.

    Values:
        SEARCH_TYPE_UNSPECIFIED (0):
            Invalid search type.
        KEYWORD (1):
            Search for a keyword across all searchable
            fields.
        SEMANTIC (2):
            Search based on the meaning and intent of a
            natural language query.
    """

    SEARCH_TYPE_UNSPECIFIED = 0
    KEYWORD = 1
    SEMANTIC = 2


class ListAgentsRequest(proto.Message):
    r"""Message for requesting list of Agents

    Attributes:
        parent (str):
            Required. Parent value for ListAgentsRequest
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. Filtering results
        order_by (str):
            Optional. Hint for how to order the results
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ListAgentsResponse(proto.Message):
    r"""Message for response to listing Agents

    Attributes:
        agents (MutableSequence[google.cloud.agentregistry_v1.types.Agent]):
            The list of Agents.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
    """

    @property
    def raw_page(self):
        return self

    agents: MutableSequence[agent.Agent] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=agent.Agent,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SearchAgentsRequest(proto.Message):
    r"""Message for searching Agents

    Attributes:
        parent (str):
            Required. Parent value for SearchAgentsRequest. Format:
            ``projects/{project}/locations/{location}``.
        search_string (str):
            Optional. Search criteria used to select the Agents to
            return. If no search criteria is specified then all
            accessible Agents will be returned.

            Search expressions can be used to restrict results based
            upon searchable fields, where the operators can be used
            along with the suffix wildcard symbol ``*``. See
            `instructions <https://docs.cloud.google.com/agent-registry/search-agents-and-tools>`__
            for more details.

            Allowed operators: ``=``, ``:``, ``NOT``, ``AND``, ``OR``,
            and ``()``.

            Searchable fields:

            \| Field \| ``=`` \| ``:`` \| ``*`` \| Keyword Search \|
            \|--------------------\|-----\|-----\|-----\|----------------\|
            \| agentId \| Yes \| Yes \| Yes \| Included \| \| name \| No
            \| Yes \| Yes \| Included \| \| displayName \| No \| Yes \|
            Yes \| Included \| \| description \| No \| Yes \| No \|
            Included \| \| skills \| No \| Yes \| No \| Included \| \|
            skills.id \| No \| Yes \| No \| Included \| \| skills.name
            \| No \| Yes \| No \| Included \| \| skills.description \|
            No \| Yes \| No \| Included \| \| skills.tags \| No \| Yes
            \| No \| Included \| \| skills.examples \| No \| Yes \| No
            \| Included \|

            Examples:

            - ``agentId="urn:agent:projects-123:projects:123:locations:us-central1:aiplatform:reasoningEngines:1234"``
              to find the agent with the specified agent ID.
            - ``name:important`` to find agents whose name contains
              ``important`` as a word.
            - ``displayName:works*`` to find agents whose display name
              contains words that start with ``works``.
            - ``skills.tags:test`` to find agents whose skills tags
              contain ``test``.
            - ``planner OR booking`` to find agents whose metadata
              contains the words ``planner`` or ``booking``.
        page_size (int):
            Optional. The maximum number of search results to return per
            page. The page size is capped at ``100``, even if a larger
            value is specified. A negative value will result in an
            ``INVALID_ARGUMENT`` error. If unspecified or set to ``0``,
            a default value of ``20`` will be used. The server may
            return fewer results than requested.
        page_token (str):
            Optional. If present, retrieve the next batch of results
            from the preceding call to this method. ``page_token`` must
            be the value of ``next_page_token`` from the previous
            response. The values of all other method parameters, must be
            identical to those in the previous call.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    search_string: str = proto.Field(
        proto.STRING,
        number=3,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=6,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=7,
    )


class SearchAgentsResponse(proto.Message):
    r"""Message for response to searching Agents

    Attributes:
        agents (MutableSequence[google.cloud.agentregistry_v1.types.Agent]):
            A list of Agents that match the ``search_string``.
        next_page_token (str):
            If there are more results than those appearing in this
            response, then ``next_page_token`` is included. To get the
            next set of results, call this method again using the value
            of ``next_page_token`` as ``page_token``.
    """

    @property
    def raw_page(self):
        return self

    agents: MutableSequence[agent.Agent] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=agent.Agent,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetAgentRequest(proto.Message):
    r"""Message for getting a Agent

    Attributes:
        name (str):
            Required. Name of the resource
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class GetAiApplicationAgentRequest(proto.Message):
    r"""Message for getting an Agent under an AI Application.

    Attributes:
        name (str):
            Required. Name of the resource. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}/agents/{agent}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListAiApplicationAgentsRequest(proto.Message):
    r"""Message for requesting list of Agents under an AI
    Application.

    Attributes:
        parent (str):
            Required. Parent value (AI Application) for
            ListAiApplicationAgentsRequest. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )


class ListAiApplicationAgentsResponse(proto.Message):
    r"""Message for response to listing Agents under an AI
    Application.

    Attributes:
        agents (MutableSequence[google.cloud.agentregistry_v1.types.Agent]):
            The list of Agents.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
    """

    @property
    def raw_page(self):
        return self

    agents: MutableSequence[agent.Agent] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=agent.Agent,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class ListEndpointsRequest(proto.Message):
    r"""Message for requesting list of Endpoints

    Attributes:
        parent (str):
            Required. The project and location to list endpoints in.
            Expected format:
            ``projects/{project}/locations/{location}``.
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. A query string used to filter the list of
            endpoints returned. The filter expression must follow
            AIP-160 syntax.

            Filtering is supported on the ``name``, ``display_name``,
            ``description``, ``version``, and ``interfaces`` fields.

            Some examples:

            - ``name = "projects/p1/locations/l1/endpoints/e1"``
            - ``display_name = "my-endpoint"``
            - ``description = "my-endpoint-description"``
            - ``version = "v1"``
            - ``interfaces.transport = "HTTP_JSON"``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )


class ListEndpointsResponse(proto.Message):
    r"""Message for response to listing Endpoints

    Attributes:
        endpoints (MutableSequence[google.cloud.agentregistry_v1.types.Endpoint]):
            The list of Endpoint resources matching the parent and
            filter criteria in the request. Each Endpoint resource
            follows the format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``.
        next_page_token (str):
            A token identifying a page of results the server should
            return. Used in
            [page_token][google.cloud.agentregistry.v1main.ListEndpointsRequest.page_token].
    """

    @property
    def raw_page(self):
        return self

    endpoints: MutableSequence[endpoint.Endpoint] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=endpoint.Endpoint,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetEndpointRequest(proto.Message):
    r"""Message for getting a Endpoint

    Attributes:
        name (str):
            Required. The name of the endpoint to retrieve. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class GetAiApplicationEndpointRequest(proto.Message):
    r"""Message for getting an Endpoint under an AI Application.

    Attributes:
        name (str):
            Required. Name of the resource. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}/endpoints/{endpoint}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListAiApplicationEndpointsRequest(proto.Message):
    r"""Message for requesting list of Endpoints under an AI
    Application.

    Attributes:
        parent (str):
            Required. Parent value (AI Application) for
            ListAiApplicationEndpointsRequest. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )


class ListAiApplicationEndpointsResponse(proto.Message):
    r"""Message for response to listing Endpoints under an AI
    Application.

    Attributes:
        endpoints (MutableSequence[google.cloud.agentregistry_v1.types.Endpoint]):
            The list of Endpoints.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
    """

    @property
    def raw_page(self):
        return self

    endpoints: MutableSequence[endpoint.Endpoint] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=endpoint.Endpoint,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class ListMcpServersRequest(proto.Message):
    r"""Message for requesting list of McpServers

    Attributes:
        parent (str):
            Required. Parent value for ListMcpServersRequest. Format:
            ``projects/{project}/locations/{location}``.
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. Filtering results
        order_by (str):
            Optional. Hint for how to order the results
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ListMcpServersResponse(proto.Message):
    r"""Message for response to listing McpServers

    Attributes:
        mcp_servers (MutableSequence[google.cloud.agentregistry_v1.types.McpServer]):
            The list of McpServers.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
    """

    @property
    def raw_page(self):
        return self

    mcp_servers: MutableSequence[mcp_server.McpServer] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=mcp_server.McpServer,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SearchMcpServersRequest(proto.Message):
    r"""Message for searching MCP Servers

    Attributes:
        parent (str):
            Required. Parent value for SearchMcpServersRequest. Format:
            ``projects/{project}/locations/{location}``.
        search_string (str):
            Optional. Search criteria used to select the MCP Servers to
            return. If no search criteria is specified then all
            accessible MCP Servers will be returned.

            Search expressions can be used to restrict results based
            upon searchable fields, where the operators can be used
            along with the suffix wildcard symbol ``*``. See
            `instructions <https://docs.cloud.google.com/agent-registry/search-agents-and-tools>`__
            for more details.

            Allowed operators: ``=``, ``:``, ``NOT``, ``AND``, ``OR``,
            and ``()``.

            Searchable fields:

            \| Field \| ``=`` \| ``:`` \| ``*`` \| Keyword Search \|
            \|--------------------\|-----\|-----\|-----\|----------------\|
            \| mcpServerId \| Yes \| Yes \| Yes \| Included \| \| name
            \| No \| Yes \| Yes \| Included \| \| displayName \| No \|
            Yes \| Yes \| Included \|

            Examples:

            - ``mcpServerId="urn:mcp:projects-123:projects:123:locations:us-central1:agentregistry:services:service-id"``
              to find the MCP Server with the specified MCP Server ID.
            - ``name:important`` to find MCP Servers whose name contains
              ``important`` as a word.
            - ``displayName:works*`` to find MCP Servers whose display
              name contains words that start with ``works``.
            - ``planner OR booking`` to find MCP Servers whose metadata
              contains the words ``planner`` or ``booking``.
            - ``mcpServerId:service-id AND (displayName:planner OR displayName:booking)``
              to find MCP Servers whose MCP Server ID contains
              ``service-id`` and whose display name contains ``planner``
              or ``booking``.
        page_size (int):
            Optional. The maximum number of search results to return per
            page. The page size is capped at ``100``, even if a larger
            value is specified. A negative value will result in an
            ``INVALID_ARGUMENT`` error. If unspecified or set to ``0``,
            a default value of ``20`` will be used. The server may
            return fewer results than requested.
        page_token (str):
            Optional. If present, retrieve the next batch of results
            from the preceding call to this method. ``page_token`` must
            be the value of ``next_page_token`` from the previous
            response. The values of all other method parameters, must be
            identical to those in the previous call.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    search_string: str = proto.Field(
        proto.STRING,
        number=3,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=6,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=7,
    )


class SearchMcpServersResponse(proto.Message):
    r"""Message for response to searching MCP Servers

    Attributes:
        mcp_servers (MutableSequence[google.cloud.agentregistry_v1.types.McpServer]):
            A list of McpServers that match the ``search_string``.
        next_page_token (str):
            If there are more results than those appearing in this
            response, then ``next_page_token`` is included. To get the
            next set of results, call this method again using the value
            of ``next_page_token`` as ``page_token``.
    """

    @property
    def raw_page(self):
        return self

    mcp_servers: MutableSequence[mcp_server.McpServer] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=mcp_server.McpServer,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetMcpServerRequest(proto.Message):
    r"""Message for getting a McpServer

    Attributes:
        name (str):
            Required. Name of the resource
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class GetAiApplicationMcpServerRequest(proto.Message):
    r"""Message for getting an McpServer under an AI Application.

    Attributes:
        name (str):
            Required. Name of the resource. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}/mcpServers/{mcp_server}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListAiApplicationMcpServersRequest(proto.Message):
    r"""Message for requesting list of McpServers under an AI
    Application.

    Attributes:
        parent (str):
            Required. Parent value (AI Application) for
            ListAiApplicationMcpServersRequest. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )


class ListAiApplicationMcpServersResponse(proto.Message):
    r"""Message for response to listing McpServers under an AI
    Application.

    Attributes:
        mcp_servers (MutableSequence[google.cloud.agentregistry_v1.types.McpServer]):
            The list of McpServers.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
    """

    @property
    def raw_page(self):
        return self

    mcp_servers: MutableSequence[mcp_server.McpServer] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=mcp_server.McpServer,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class ListServicesRequest(proto.Message):
    r"""Message for requesting list of Services

    Attributes:
        parent (str):
            Required. The project and location to list services in.
            Expected format:
            ``projects/{project}/locations/{location}``.
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. A query string used to filter the list of services
            returned. The filter expression must follow AIP-160 syntax.

            Filtering is supported on the ``name``, ``display_name``,
            ``description``, and ``labels`` fields.

            Some examples:

            - ``name = "projects/p1/locations/l1/services/s1"``
            - ``display_name = "my-service"``
            - ``description : "myservice description"``
            - ``labels.env = "prod"``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )


class ListServicesResponse(proto.Message):
    r"""Message for response to listing Services

    Attributes:
        services (MutableSequence[google.cloud.agentregistry_v1.types.Service]):
            The list of Service resources matching the parent and filter
            criteria in the request. Each Service resource follows the
            format:
            ``projects/{project}/locations/{location}/services/{service}``.
        next_page_token (str):
            A token identifying a page of results the server should
            return. Used in
            [page_token][google.cloud.agentregistry.v1main.ListServicesRequest.page_token].
    """

    @property
    def raw_page(self):
        return self

    services: MutableSequence[gca_service.Service] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=gca_service.Service,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetServiceRequest(proto.Message):
    r"""Message for getting a Service

    Attributes:
        name (str):
            Required. The name of the Service. Format:
            ``projects/{project}/locations/{location}/services/{service}``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class CreateServiceRequest(proto.Message):
    r"""Message for creating a Service

    Attributes:
        parent (str):
            Required. The project and location to create the Service in.
            Expected format:
            ``projects/{project}/locations/{location}``.
        service_id (str):
            Required. The ID to use for the service, which will become
            the final component of the service's resource name.

            This value should be 4-63 characters, and valid characters
            are ``/[a-z][0-9]-/``.
        service (google.cloud.agentregistry_v1.types.Service):
            Required. The Service resource that is being created.
            Format:
            ``projects/{project}/locations/{location}/services/{service}``.
        request_id (str):
            Optional. An optional request ID to identify
            requests. Specify a unique request ID so that if
            you must retry your request, the server will
            know to ignore the request if it has already
            been completed. The server will guarantee that
            for at least 60 minutes since the first request.

            For example, consider a situation where you make
            an initial request and the request times out. If
            you make the request again with the same request
            ID, the server can check if original operation
            with the same request ID was received, and if
            so, will ignore the second request. This
            prevents clients from accidentally creating
            duplicate commitments.

            The request ID must be a valid UUID with the
            exception that zero UUID is not supported
            (00000000-0000-0000-0000-000000000000).
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    service_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    service: gca_service.Service = proto.Field(
        proto.MESSAGE,
        number=3,
        message=gca_service.Service,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class FetchAvailableBindingsRequest(proto.Message):
    r"""Message for fetching available Bindings.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        source_identifier (str):
            The identifier of the source Agent. Format:

            - ``urn:agent:{publisher}:{namespace}:{name}``

            This field is a member of `oneof`_ ``source``.
        target_identifier (str):
            Optional. The identifier of the target Agent, MCP Server, or
            Endpoint. Format:

            - ``urn:agent:{publisher}:{namespace}:{name}``
            - ``urn:mcp:{publisher}:{namespace}:{name}``
            - ``urn:endpoint:{publisher}:{namespace}:{name}``

            This field is a member of `oneof`_ ``target``.
        parent (str):
            Required. The parent, in the format
            ``projects/{project}/locations/{location}``.
        page_size (int):
            Optional. Requested page size. Server may return fewer items
            than requested. Page size is 500 if unspecified and is
            capped at ``500`` even if a larger value is given.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
    """

    source_identifier: str = proto.Field(
        proto.STRING,
        number=2,
        oneof="source",
    )
    target_identifier: str = proto.Field(
        proto.STRING,
        number=3,
        oneof="target",
    )
    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=4,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=5,
    )


class FetchAvailableBindingsResponse(proto.Message):
    r"""Message for response to fetching available Bindings.

    Attributes:
        bindings (MutableSequence[google.cloud.agentregistry_v1.types.Binding]):
            The list of Bindings.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
    """

    @property
    def raw_page(self):
        return self

    bindings: MutableSequence[gca_binding.Binding] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=gca_binding.Binding,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class UpdateServiceRequest(proto.Message):
    r"""Message for updating a Service

    Attributes:
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. Field mask is used to specify the fields to be
            overwritten in the Service resource by the update. The
            fields specified in the update_mask are relative to the
            resource, not the full request. A field will be overwritten
            if it is in the mask. If the user does not provide a mask
            then all fields present in the request will be overwritten.
        service (google.cloud.agentregistry_v1.types.Service):
            Required. The Service resource that is being updated.
            Format:
            ``projects/{project}/locations/{location}/services/{service}``.
        request_id (str):
            Optional. An optional request ID to identify
            requests. Specify a unique request ID so that if
            you must retry your request, the server will
            know to ignore the request if it has already
            been completed. The server will guarantee that
            for at least 60 minutes since the first request.

            For example, consider a situation where you make
            an initial request and the request times out. If
            you make the request again with the same request
            ID, the server can check if original operation
            with the same request ID was received, and if
            so, will ignore the second request. This
            prevents clients from accidentally creating
            duplicate commitments.

            The request ID must be a valid UUID with the
            exception that zero UUID is not supported
            (00000000-0000-0000-0000-000000000000).
    """

    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=1,
        message=field_mask_pb2.FieldMask,
    )
    service: gca_service.Service = proto.Field(
        proto.MESSAGE,
        number=2,
        message=gca_service.Service,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=3,
    )


class DeleteServiceRequest(proto.Message):
    r"""Message for deleting a Service

    Attributes:
        name (str):
            Required. The name of the Service. Format:
            ``projects/{project}/locations/{location}/services/{service}``.
        request_id (str):
            Optional. An optional request ID to identify
            requests. Specify a unique request ID so that if
            you must retry your request, the server will
            know to ignore the request if it has already
            been completed. The server will guarantee that
            for at least 60 minutes after the first request.

            For example, consider a situation where you make
            an initial request and the request times out. If
            you make the request again with the same request
            ID, the server can check if original operation
            with the same request ID was received, and if
            so, will ignore the second request. This
            prevents clients from accidentally creating
            duplicate commitments.

            The request ID must be a valid UUID with the
            exception that zero UUID is not supported
            (00000000-0000-0000-0000-000000000000).
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=2,
    )


class OperationMetadata(proto.Message):
    r"""Represents the metadata of the long-running operation.

    Attributes:
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time the operation was
            created.
        end_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time the operation finished
            running.
        target (str):
            Output only. Server-defined resource path for
            the target of the operation.
        verb (str):
            Output only. Name of the verb executed by the
            operation.
        status_message (str):
            Output only. Human-readable status of the
            operation, if any.
        requested_cancellation (bool):
            Output only. Identifies whether the user has requested
            cancellation of the operation. Operations that have been
            cancelled successfully have
            [google.longrunning.Operation.error][google.longrunning.Operation.error]
            value with a
            [google.rpc.Status.code][google.rpc.Status.code] of ``1``,
            corresponding to ``Code.CANCELLED``.
        api_version (str):
            Output only. API version used to start the
            operation.
    """

    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=1,
        message=timestamp_pb2.Timestamp,
    )
    end_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=2,
        message=timestamp_pb2.Timestamp,
    )
    target: str = proto.Field(
        proto.STRING,
        number=3,
    )
    verb: str = proto.Field(
        proto.STRING,
        number=4,
    )
    status_message: str = proto.Field(
        proto.STRING,
        number=5,
    )
    requested_cancellation: bool = proto.Field(
        proto.BOOL,
        number=6,
    )
    api_version: str = proto.Field(
        proto.STRING,
        number=7,
    )


class ListBindingsRequest(proto.Message):
    r"""Message for requesting a list of Bindings.

    Attributes:
        parent (str):
            Required. The project and location to list bindings in.
            Expected format:
            ``projects/{project}/locations/{location}``.
        page_size (int):
            Optional. Requested page size. Server may return fewer items
            than requested. Page size is 500 if unspecified and is
            capped at ``500`` even if a larger value is given.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. A query string used to filter the
            list of bindings returned. The filter expression
            must follow AIP-160 syntax.
        order_by (str):
            Optional. Hint for how to order the results
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ListBindingsResponse(proto.Message):
    r"""Message for response to listing Bindings

    Attributes:
        bindings (MutableSequence[google.cloud.agentregistry_v1.types.Binding]):
            The list of Binding resources matching the parent and filter
            criteria in the request. Each Binding resource follows the
            format:
            ``projects/{project}/locations/{location}/bindings/{binding}``.
        next_page_token (str):
            A token identifying a page of results the server should
            return. Used in
            [page_token][google.cloud.agentregistry.v1main.ListBindingsRequest.page_token].
    """

    @property
    def raw_page(self):
        return self

    bindings: MutableSequence[gca_binding.Binding] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=gca_binding.Binding,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetBindingRequest(proto.Message):
    r"""Message for getting a Binding

    Attributes:
        name (str):
            Required. The name of the Binding. Format:
            ``projects/{project}/locations/{location}/bindings/{binding}``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class CreateBindingRequest(proto.Message):
    r"""Message for creating a Binding

    Attributes:
        parent (str):
            Required. The project and location to create the Binding in.
            Expected format:
            ``projects/{project}/locations/{location}``.
        binding_id (str):
            Required. The ID to use for the binding, which will become
            the final component of the binding's resource name.

            This value should be 4-63 characters, and must conform to
            RFC-1034. Specifically, it must match the regular expression
            ``^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$``.
        binding (google.cloud.agentregistry_v1.types.Binding):
            Required. The Binding resource that is being
            created.
        request_id (str):
            Optional. An optional request ID to identify
            requests. Specify a unique request ID so that if
            you must retry your request, the server will
            know to ignore the request if it has already
            been completed. The server will guarantee that
            for at least 60 minutes since the first request.

            For example, consider a situation where you make
            an initial request and the request times out. If
            you make the request again with the same request
            ID, the server can check if original operation
            with the same request ID was received, and if
            so, will ignore the second request. This
            prevents clients from accidentally creating
            duplicate commitments.

            The request ID must be a valid UUID with the
            exception that zero UUID is not supported
            (00000000-0000-0000-0000-000000000000).
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    binding_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    binding: gca_binding.Binding = proto.Field(
        proto.MESSAGE,
        number=3,
        message=gca_binding.Binding,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class UpdateBindingRequest(proto.Message):
    r"""Message for updating a Binding

    Attributes:
        binding (google.cloud.agentregistry_v1.types.Binding):
            Required. The Binding resource that is being
            updated.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. Field mask is used to specify the fields to be
            overwritten in the Binding resource by the update. The
            fields specified in the update_mask are relative to the
            resource, not the full request. A field will be overwritten
            if it is in the mask. If the user does not provide a mask
            then all fields present in the request will be overwritten.
        request_id (str):
            Optional. An optional request ID to identify
            requests. Specify a unique request ID so that if
            you must retry your request, the server will
            know to ignore the request if it has already
            been completed. The server will guarantee that
            for at least 60 minutes since the first request.

            For example, consider a situation where you make
            an initial request and the request times out. If
            you make the request again with the same request
            ID, the server can check if original operation
            with the same request ID was received, and if
            so, will ignore the second request. This
            prevents clients from accidentally creating
            duplicate commitments.

            The request ID must be a valid UUID with the
            exception that zero UUID is not supported
            (00000000-0000-0000-0000-000000000000).
    """

    binding: gca_binding.Binding = proto.Field(
        proto.MESSAGE,
        number=1,
        message=gca_binding.Binding,
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=3,
    )


class DeleteBindingRequest(proto.Message):
    r"""Message for deleting a Binding

    Attributes:
        name (str):
            Required. The name of the Binding. Format:
            ``projects/{project}/locations/{location}/bindings/{binding}``.
        request_id (str):
            Optional. An optional request ID to identify
            requests. Specify a unique request ID so that if
            you must retry your request, the server will
            know to ignore the request if it has already
            been completed. The server will guarantee that
            for at least 60 minutes after the first request.

            For example, consider a situation where you make
            an initial request and the request times out. If
            you make the request again with the same request
            ID, the server can check if original operation
            with the same request ID was received, and if
            so, will ignore the second request. This
            prevents clients from accidentally creating
            duplicate commitments.

            The request ID must be a valid UUID with the
            exception that zero UUID is not supported
            (00000000-0000-0000-0000-000000000000).
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=2,
    )


class CreateSkillRequest(proto.Message):
    r"""=========================================================================
    # Skills Messages

    Message requesting creation of a logical Skill container.

    Attributes:
        parent (str):
            Required. The project and location location
            to bootstrap.
        skill_id (str):
            Required. Custom, user-defined unique container identifier.
            Must be unique within the parent project and location. This
            value should be 4-64 characters, and valid characters are
            ``/[a-z][0-9]-/``.
        skill (google.cloud.agentregistry_v1.types.Skill):
            Required. Skill container body config.
        request_id (str):
            Optional. Signed UUID request idempotency
            token.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    skill_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    skill: gca_skill.Skill = proto.Field(
        proto.MESSAGE,
        number=3,
        message=gca_skill.Skill,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class GetSkillRequest(proto.Message):
    r"""Message requesting details of a Skill.

    Attributes:
        name (str):
            Required. Target resource container name.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class UpdateSkillRequest(proto.Message):
    r"""Message requesting a metadata update of a Skill.

    Attributes:
        skill (google.cloud.agentregistry_v1.types.Skill):
            Required. Mutable Skill container config
            fields to write.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. Standard update target mask mapping
            relative fields.
        request_id (str):
            Optional. Signed UUID request idempotency
            token.
    """

    skill: gca_skill.Skill = proto.Field(
        proto.MESSAGE,
        number=1,
        message=gca_skill.Skill,
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=3,
    )


class DeleteSkillRequest(proto.Message):
    r"""Message requesting deletion of a Skill.

    Attributes:
        name (str):
            Required. Target Skill container name to
            remove.
        request_id (str):
            Optional. Signed UUID request idempotency
            token.
        force (bool):
            Optional. If set to true, any child
            SkillRevisions under this Skill will also be
            deleted. Otherwise, the request will only
            succeed if the Skill has no child
            SkillRevisions.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    force: bool = proto.Field(
        proto.BOOL,
        number=3,
    )


class ListSkillsRequest(proto.Message):
    r"""Requesting a list of Skills inside a location.

    Attributes:
        parent (str):
            Required. Parent value for ListSkillsRequest
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. Use this field to specify filter criteria on list
            results. Filter expressions can be used to restrict results
            based upon filterable fields, where equality operators can
            be used. See
            `instructions <https://docs.cloud.google.com/agent-registry/search-agents-and-tools>`__
            for more details.

            Allowed operators: ``=``, ``<``, ``>``, ``NOT``, ``AND``,
            ``OR``, and ``()``.

            \| Field \| ``=`` \| ``<``, ``>`` \|
            \|--------------\|-----\|----------\| \| state \| Yes \| No
            \| \| targetState \| Yes \| No \| \| createTime \| Yes \|
            Yes \| \| updateTime \| Yes \| Yes \|

            Examples:

            - ``state=ACTIVE`` to restrict results to skills in the
              ``ACTIVE`` state.
        order_by (str):
            Optional. Hint for how to order the results
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ListSkillsResponse(proto.Message):
    r"""Response structure listing logical Skills.

    Attributes:
        skills (MutableSequence[google.cloud.agentregistry_v1.types.Skill]):
            Returned container list.
        next_page_token (str):
            Page continuation continuation token.
        unreachable (MutableSequence[str]):
            Unreachable locations or failures.
    """

    @property
    def raw_page(self):
        return self

    skills: MutableSequence[gca_skill.Skill] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=gca_skill.Skill,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    unreachable: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=3,
    )


class SearchSkillsRequest(proto.Message):
    r"""Requesting a deep search of Skills.

    Attributes:
        parent (str):
            Required. Parent value for SearchSkillsRequest. Format:
            ``projects/{project}/locations/{location}``.
        search_type (google.cloud.agentregistry_v1.types.SearchType):
            Optional. The type of search.
        search_string (str):
            Optional. Search criteria used to select the Skills to
            return. If no search criteria is specified then all
            accessible Skills will be returned.

            Search expressions can be used to restrict results based
            upon searchable fields, where the operators can be used
            along with the suffix wildcard symbol ``*``. See
            `instructions <https://docs.cloud.google.com/agent-registry/search-agents-and-tools>`__
            for more details.

            Allowed operators: ``=``, ``:``, ``NOT``, ``AND``, ``OR``,
            and ``()``.

            Searchable fields:

            \| Field \| ``=`` \| ``:`` \| ``*`` \| Keyword Search \|
            \|---------------------------\|-----\|-----\|-----\|----------------\|
            \| skillId \| Yes \| Yes \| Yes \| Included \| \| name \| No
            \| Yes \| Yes \| Included \| \| displayName \| No \| Yes \|
            Yes \| Included \| \| description \| No \| Yes \| No \|
            Included \| \| frontmatter.name \| No \| Yes \| No \|
            Included \| \| frontmatter.description \| No \| Yes \| No \|
            Included \| \| frontmatter.compatibility \| No \| Yes \| No
            \| Included \| \| frontmatter.license \| No \| Yes \| No \|
            Included \|

            Examples:

            - ``skillId="urn:skill:projects-1234:locations:global:private-important-skill"``
              to find the skill with the specified skill ID.
            - ``name:important`` to find skills whose name contains
              ``important`` as a word.
            - ``displayName:works*`` to find skills whose display name
              contains words that start with ``works``.
        filter (str):
            Optional. Use this field to specify additional filter
            criteria on search results. Filter expressions can be used
            to restrict results based upon filterable fields, where
            equality operators can be used. See
            `instructions <https://docs.cloud.google.com/agent-registry/search-agents-and-tools>`__
            for more details.

            Allowed operators: ``=``, ``<``, ``>``, ``NOT``, ``AND``,
            ``OR``, and ``()``.

            \| Field \| ``=`` \| ``<``, ``>`` \|
            \|--------------\|-----\|----------\| \| state \| Yes \| No
            \| \| targetState \| Yes \| No \| \| createTime \| Yes \|
            Yes \| \| updateTime \| Yes \| Yes \|

            Examples:

            - ``state=ACTIVE`` to restrict results to skills in the
              ``ACTIVE`` state.
        page_size (int):
            Optional. The maximum number of search results to return per
            page. The page size is capped at ``100``, even if a larger
            value is specified. A negative value will result in an
            ``INVALID_ARGUMENT`` error. If unspecified or set to ``0``,
            a default value of ``20`` will be used. The server may
            return fewer results than requested.
        page_token (str):
            Optional. If present, retrieve the next batch of results
            from the preceding call to this method. ``page_token`` must
            be the value of ``next_page_token`` from the previous
            response. The values of all other method parameters, must be
            identical to those in the previous call.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    search_type: "SearchType" = proto.Field(
        proto.ENUM,
        number=6,
        enum="SearchType",
    )
    search_string: str = proto.Field(
        proto.STRING,
        number=7,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=5,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=3,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=4,
    )


class SearchSkillsResponse(proto.Message):
    r"""Response listing searched Skills.

    Attributes:
        skills (MutableSequence[google.cloud.agentregistry_v1.types.Skill]):
            Matched Skills list.
        next_page_token (str):
            Query page offset continuation token.
    """

    @property
    def raw_page(self):
        return self

    skills: MutableSequence[gca_skill.Skill] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=gca_skill.Skill,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class CreateSkillRevisionRequest(proto.Message):
    r"""Requesting creation of a new SkillRevision snapshot.

    Attributes:
        parent (str):
            Required. Parent logical container name.
        skill_revision (google.cloud.agentregistry_v1.types.SkillRevision):
            Required. Immutable SkillRevision snapshot
            definition schema.
        skill_revision_id (str):
            Optional. Custom, user-defined unique revision identifier.
            Format: 4-63 characters, matching regex
            ``^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$``
        request_id (str):
            Optional. Signed UUID request idempotency
            token.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    skill_revision: gca_skill.SkillRevision = proto.Field(
        proto.MESSAGE,
        number=2,
        message=gca_skill.SkillRevision,
    )
    skill_revision_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class GetSkillRevisionRequest(proto.Message):
    r"""Requesting details of a Revision.

    Attributes:
        name (str):
            Required. Target revision name.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class DeleteSkillRevisionRequest(proto.Message):
    r"""Requesting deletion of a specific Revision.

    Attributes:
        name (str):
            Required. Target revision name to remove.
        request_id (str):
            Optional. Signed UUID request idempotency
            token.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=2,
    )


class ListSkillRevisionsRequest(proto.Message):
    r"""Requesting a list of Revisions under a Skill.

    Attributes:
        parent (str):
            Required. Parent logical container name to
            query.
        page_size (int):
            Optional. Page limit size.
        page_token (str):
            Optional. Page offset token.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )


class ListSkillRevisionsResponse(proto.Message):
    r"""Response listing Revisions.

    Attributes:
        skill_revisions (MutableSequence[google.cloud.agentregistry_v1.types.SkillRevision]):
            Returned version snapshot list.
        next_page_token (str):
            Page offset continuation token.
    """

    @property
    def raw_page(self):
        return self

    skill_revisions: MutableSequence[gca_skill.SkillRevision] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=gca_skill.SkillRevision,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetPublisherRequest(proto.Message):
    r"""Requesting details of a specific Publisher.

    Attributes:
        name (str):
            Required. Target publisher resource name. Format:
            ``projects/{project}/locations/{location}/publishers/{publisher}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListPublishersRequest(proto.Message):
    r"""Requesting a list of Publishers.

    Attributes:
        parent (str):
            Required. Parent location to query. Format:
            ``projects/{project}/locations/{location}``
        page_size (int):
            Optional. Page limit size.
        page_token (str):
            Optional. Page offset token.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )


class ListPublishersResponse(proto.Message):
    r"""Response listing Publishers.

    Attributes:
        publishers (MutableSequence[google.cloud.agentregistry_v1.types.Publisher]):
            The returned list of Publishers.
        next_page_token (str):
            Page offset continuation token.
    """

    @property
    def raw_page(self):
        return self

    publishers: MutableSequence[gca_skill.Publisher] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=gca_skill.Publisher,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetAiApplicationRequest(proto.Message):
    r"""Message for getting an AI Application.

    Attributes:
        name (str):
            Required. Target AI Application resource name. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListAiApplicationsRequest(proto.Message):
    r"""Message for requesting a list of AiApplications.

    Attributes:
        parent (str):
            Required. Parent project and location to query. Format:
            ``projects/{project}/locations/{location}``
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. Filtering results.
        order_by (str):
            Optional. Hint for how to order the results.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ListAiApplicationsResponse(proto.Message):
    r"""Message for response to listing AiApplications.

    Attributes:
        ai_applications (MutableSequence[google.cloud.agentregistry_v1.types.AiApplication]):
            The list of AiApplications.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
        unreachable (MutableSequence[str]):
            Unordered list. Locations that could not be
            reached.
    """

    @property
    def raw_page(self):
        return self

    ai_applications: MutableSequence[ai_application.AiApplication] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=ai_application.AiApplication,
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    unreachable: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=3,
    )


class ListFindingsRequest(proto.Message):
    r"""Message for requesting list of Findings.

    Attributes:
        parent (str):
            Required. Parent value for ListFindingsRequest. Format:
            ``projects/{project}/locations/{location}``.
        page_size (int):
            Optional. Requested page size. Server may
            return fewer items than requested. If
            unspecified, server will pick an appropriate
            default.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. Filtering results
        order_by (str):
            Optional. Hint for how to order the results
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ListFindingsResponse(proto.Message):
    r"""Message for response to listing Findings.

    Attributes:
        findings (MutableSequence[google.cloud.agentregistry_v1.types.Finding]):
            The list of Findings.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
    """

    @property
    def raw_page(self):
        return self

    findings: MutableSequence[finding.Finding] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=finding.Finding,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetFindingRequest(proto.Message):
    r"""Message for getting a Finding.

    Attributes:
        name (str):
            Required. The name of the Finding to retrieve. Format:
            ``projects/{project}/locations/{location}/findings/{finding}``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class GetSkillEncryptionSpecRequest(proto.Message):
    r"""Message for requesting a SkillEncryptionSpec.

    Attributes:
        name (str):
            Required. The name of the SkillEncryptionSpec to retrieve.
            Format:
            ``projects/{project}/locations/{location}/skillEncryptionSpec``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class UpdateSkillEncryptionSpecRequest(proto.Message):
    r"""Message for updating a SkillEncryptionSpec.

    Attributes:
        skill_encryption_spec (google.cloud.agentregistry_v1.types.SkillEncryptionSpec):
            Required. The SkillEncryptionSpec to update.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. Field mask is used to specify the fields to be
            overwritten in the SkillEncryptionSpec resource by the
            update. The fields specified in the update_mask are relative
            to the resource, not the full request. A field will be
            overwritten if it is in the mask. If the user does not
            provide a mask then all fields present in the request will
            be overwritten.
    """

    skill_encryption_spec: gca_skill_encryption_spec.SkillEncryptionSpec = proto.Field(
        proto.MESSAGE,
        number=1,
        message=gca_skill_encryption_spec.SkillEncryptionSpec,
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
