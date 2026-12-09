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
from google.cloud.agentregistry import gapic_version as package_version

__version__ = package_version.__version__


from google.cloud.agentregistry_v1.services.agent_registry.async_client import (
    AgentRegistryAsyncClient,
)
from google.cloud.agentregistry_v1.services.agent_registry.client import (
    AgentRegistryClient,
)
from google.cloud.agentregistry_v1.types.agent import Agent
from google.cloud.agentregistry_v1.types.agentregistry_service import (
    CreateBindingRequest,
    CreateServiceRequest,
    CreateSkillRequest,
    CreateSkillRevisionRequest,
    DeleteBindingRequest,
    DeleteServiceRequest,
    DeleteSkillRequest,
    DeleteSkillRevisionRequest,
    FetchAvailableBindingsRequest,
    FetchAvailableBindingsResponse,
    GetAgentRequest,
    GetAiApplicationAgentRequest,
    GetAiApplicationEndpointRequest,
    GetAiApplicationMcpServerRequest,
    GetAiApplicationRequest,
    GetBindingRequest,
    GetEndpointRequest,
    GetFindingRequest,
    GetMcpServerRequest,
    GetPublisherRequest,
    GetServiceRequest,
    GetSkillEncryptionSpecRequest,
    GetSkillRequest,
    GetSkillRevisionRequest,
    ListAgentsRequest,
    ListAgentsResponse,
    ListAiApplicationAgentsRequest,
    ListAiApplicationAgentsResponse,
    ListAiApplicationEndpointsRequest,
    ListAiApplicationEndpointsResponse,
    ListAiApplicationMcpServersRequest,
    ListAiApplicationMcpServersResponse,
    ListAiApplicationsRequest,
    ListAiApplicationsResponse,
    ListBindingsRequest,
    ListBindingsResponse,
    ListEndpointsRequest,
    ListEndpointsResponse,
    ListFindingsRequest,
    ListFindingsResponse,
    ListMcpServersRequest,
    ListMcpServersResponse,
    ListPublishersRequest,
    ListPublishersResponse,
    ListServicesRequest,
    ListServicesResponse,
    ListSkillRevisionsRequest,
    ListSkillRevisionsResponse,
    ListSkillsRequest,
    ListSkillsResponse,
    OperationMetadata,
    SearchAgentsRequest,
    SearchAgentsResponse,
    SearchMcpServersRequest,
    SearchMcpServersResponse,
    SearchSkillsRequest,
    SearchSkillsResponse,
    SearchType,
    UpdateBindingRequest,
    UpdateServiceRequest,
    UpdateSkillEncryptionSpecRequest,
    UpdateSkillRequest,
)
from google.cloud.agentregistry_v1.types.ai_application import AiApplication
from google.cloud.agentregistry_v1.types.binding import Binding
from google.cloud.agentregistry_v1.types.endpoint import Endpoint
from google.cloud.agentregistry_v1.types.finding import Finding, Severity
from google.cloud.agentregistry_v1.types.mcp_server import McpServer
from google.cloud.agentregistry_v1.types.properties import Interface
from google.cloud.agentregistry_v1.types.service import Service
from google.cloud.agentregistry_v1.types.skill import (
    ArchiveUploadSource,
    Frontmatter,
    GcsSource,
    Publisher,
    ScanningConfig,
    Skill,
    SkillRevision,
)
from google.cloud.agentregistry_v1.types.skill_encryption_spec import (
    SkillEncryptionSpec,
)

__all__ = (
    "AgentRegistryClient",
    "AgentRegistryAsyncClient",
    "Agent",
    "CreateBindingRequest",
    "CreateServiceRequest",
    "CreateSkillRequest",
    "CreateSkillRevisionRequest",
    "DeleteBindingRequest",
    "DeleteServiceRequest",
    "DeleteSkillRequest",
    "DeleteSkillRevisionRequest",
    "FetchAvailableBindingsRequest",
    "FetchAvailableBindingsResponse",
    "GetAgentRequest",
    "GetAiApplicationAgentRequest",
    "GetAiApplicationEndpointRequest",
    "GetAiApplicationMcpServerRequest",
    "GetAiApplicationRequest",
    "GetBindingRequest",
    "GetEndpointRequest",
    "GetFindingRequest",
    "GetMcpServerRequest",
    "GetPublisherRequest",
    "GetServiceRequest",
    "GetSkillEncryptionSpecRequest",
    "GetSkillRequest",
    "GetSkillRevisionRequest",
    "ListAgentsRequest",
    "ListAgentsResponse",
    "ListAiApplicationAgentsRequest",
    "ListAiApplicationAgentsResponse",
    "ListAiApplicationEndpointsRequest",
    "ListAiApplicationEndpointsResponse",
    "ListAiApplicationMcpServersRequest",
    "ListAiApplicationMcpServersResponse",
    "ListAiApplicationsRequest",
    "ListAiApplicationsResponse",
    "ListBindingsRequest",
    "ListBindingsResponse",
    "ListEndpointsRequest",
    "ListEndpointsResponse",
    "ListFindingsRequest",
    "ListFindingsResponse",
    "ListMcpServersRequest",
    "ListMcpServersResponse",
    "ListPublishersRequest",
    "ListPublishersResponse",
    "ListServicesRequest",
    "ListServicesResponse",
    "ListSkillRevisionsRequest",
    "ListSkillRevisionsResponse",
    "ListSkillsRequest",
    "ListSkillsResponse",
    "OperationMetadata",
    "SearchAgentsRequest",
    "SearchAgentsResponse",
    "SearchMcpServersRequest",
    "SearchMcpServersResponse",
    "SearchSkillsRequest",
    "SearchSkillsResponse",
    "UpdateBindingRequest",
    "UpdateServiceRequest",
    "UpdateSkillEncryptionSpecRequest",
    "UpdateSkillRequest",
    "SearchType",
    "AiApplication",
    "Binding",
    "Endpoint",
    "Finding",
    "Severity",
    "McpServer",
    "Interface",
    "Service",
    "ArchiveUploadSource",
    "Frontmatter",
    "GcsSource",
    "Publisher",
    "ScanningConfig",
    "Skill",
    "SkillRevision",
    "SkillEncryptionSpec",
)
