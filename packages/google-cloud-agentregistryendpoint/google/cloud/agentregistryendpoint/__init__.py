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
from google.cloud.agentregistryendpoint import gapic_version as package_version

__version__ = package_version.__version__


from google.cloud.agentregistryendpoint_v1.services.agent_registry_endpoint.async_client import (
    AgentRegistryEndpointAsyncClient,
)
from google.cloud.agentregistryendpoint_v1.services.agent_registry_endpoint.client import (
    AgentRegistryEndpointClient,
)
from google.cloud.agentregistryendpoint_v1.types.agentregistryendpoint_service import (
    GetAiApplicationEndpointRequest,
    GetAiApplicationMcpServerRequest,
    ListAiApplicationAgentsRequest,
    ListAiApplicationAgentsResponse,
    ListAiApplicationEndpointsRequest,
    ListAiApplicationEndpointsResponse,
    ListAiApplicationMcpServersRequest,
    ListAiApplicationMcpServersResponse,
)

__all__ = (
    "AgentRegistryEndpointClient",
    "AgentRegistryEndpointAsyncClient",
    "GetAiApplicationEndpointRequest",
    "GetAiApplicationMcpServerRequest",
    "ListAiApplicationAgentsRequest",
    "ListAiApplicationAgentsResponse",
    "ListAiApplicationEndpointsRequest",
    "ListAiApplicationEndpointsResponse",
    "ListAiApplicationMcpServersRequest",
    "ListAiApplicationMcpServersResponse",
)
