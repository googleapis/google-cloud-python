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

import google.cloud.agentregistry.v1.agent_pb2 as agent_pb2  # type: ignore
import google.cloud.agentregistry.v1.endpoint_pb2 as endpoint_pb2  # type: ignore
import google.cloud.agentregistry.v1.mcp_server_pb2 as mcp_server_pb2  # type: ignore
import proto  # type: ignore

__protobuf__ = proto.module(
    package="google.cloud.agentregistryendpoint.v1",
    manifest={
        "GetAiApplicationMcpServerRequest",
        "GetAiApplicationEndpointRequest",
        "ListAiApplicationAgentsRequest",
        "ListAiApplicationAgentsResponse",
        "ListAiApplicationMcpServersRequest",
        "ListAiApplicationMcpServersResponse",
        "ListAiApplicationEndpointsRequest",
        "ListAiApplicationEndpointsResponse",
    },
)


class GetAiApplicationMcpServerRequest(proto.Message):
    r"""Request message for getting an MCP server active within the
    localized dataplane of the AI Application.

    Attributes:
        name (str):
            Required. The resource name of the MCP server, in the format
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}/mcpServers/{mcp_server}``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class GetAiApplicationEndpointRequest(proto.Message):
    r"""Request message for getting an endpoint active within the
    localized dataplane of the AI Application.

    Attributes:
        name (str):
            Required. The resource name of the endpoint, in the format
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}/endpoints/{endpoint}``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListAiApplicationAgentsRequest(proto.Message):
    r"""Request message for listing agents active within the
    localized dataplane.

    Attributes:
        parent (str):
            Required. The parent resource name, in the format
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``.
        page_size (int):
            Optional. The maximum number of agents to return. The
            service may return fewer than this value. If unspecified or
            set to ``0``, at most 50 agents are returned. The maximum
            value is 100; values above 100 are coerced to 100.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListAiApplicationAgents`` call. Provide this to retrieve
            the subsequent page.

            When paginating, all other parameters provided to
            ``ListAiApplicationAgents`` must match the call that
            provided the page token.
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
    r"""Response message for listing agents active within the
    localized dataplane.

    Attributes:
        agents (MutableSequence[google.cloud.agentregistry.v1.agent_pb2.Agent]):
            The list of agents.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
    """

    @property
    def raw_page(self):
        return self

    agents: MutableSequence[agent_pb2.Agent] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=agent_pb2.Agent,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class ListAiApplicationMcpServersRequest(proto.Message):
    r"""Request message for listing MCP servers active within the
    localized dataplane.

    Attributes:
        parent (str):
            Required. The parent resource name, in the format
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``.
        page_size (int):
            Optional. The maximum number of MCP servers to return. The
            service may return fewer than this value. If unspecified or
            set to ``0``, at most 50 MCP servers are returned. The
            maximum value is 100; values above 100 are coerced to 100.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListAiApplicationMcpServers`` call. Provide this to
            retrieve the subsequent page.

            When paginating, all other parameters provided to
            ``ListAiApplicationMcpServers`` must match the call that
            provided the page token.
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
    r"""Response message for listing MCP servers active within the
    localized dataplane.

    Attributes:
        mcp_servers (MutableSequence[google.cloud.agentregistry.v1.mcp_server_pb2.McpServer]):
            The list of MCP servers.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
    """

    @property
    def raw_page(self):
        return self

    mcp_servers: MutableSequence[mcp_server_pb2.McpServer] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=mcp_server_pb2.McpServer,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class ListAiApplicationEndpointsRequest(proto.Message):
    r"""Request message for listing endpoints active within the
    localized dataplane.

    Attributes:
        parent (str):
            Required. The parent resource name, in the format
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``.
        page_size (int):
            Optional. The maximum number of endpoints to return. The
            service may return fewer than this value. If unspecified or
            set to ``0``, at most 50 endpoints are returned. The maximum
            value is 100; values above 100 are coerced to 100.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListAiApplicationEndpoints`` call. Provide this to
            retrieve the subsequent page.

            When paginating, all other parameters provided to
            ``ListAiApplicationEndpoints`` must match the call that
            provided the page token.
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
    r"""Response message for listing endpoints active within the
    localized dataplane.

    Attributes:
        endpoints (MutableSequence[google.cloud.agentregistry.v1.endpoint_pb2.Endpoint]):
            The list of endpoints.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
    """

    @property
    def raw_page(self):
        return self

    endpoints: MutableSequence[endpoint_pb2.Endpoint] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=endpoint_pb2.Endpoint,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
