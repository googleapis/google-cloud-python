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
import google.api_core as api_core

from google.cloud.agentregistry_v1 import gapic_version as package_version

__version__ = package_version.__version__

# PEP 0810: Explicit Lazy Imports
# Python 3.15+ natively intercepts and defers these imports.
# Developers can disable this behavior and force eager imports.
# For more information, see:
# https://docs.python.org/3.15/library/sys.html#sys.set_lazy_imports_filter
# Older Python versions safely ignore this variable.
__lazy_modules__ = {
    "google.cloud.agentregistry_v1.services.agent_registry",
    "google.cloud.agentregistry_v1.types.agent",
    "google.cloud.agentregistry_v1.types.agentregistry_service",
    "google.cloud.agentregistry_v1.types.ai_application",
    "google.cloud.agentregistry_v1.types.binding",
    "google.cloud.agentregistry_v1.types.endpoint",
    "google.cloud.agentregistry_v1.types.finding",
    "google.cloud.agentregistry_v1.types.mcp_server",
    "google.cloud.agentregistry_v1.types.properties",
    "google.cloud.agentregistry_v1.types.service",
    "google.cloud.agentregistry_v1.types.skill",
    "google.cloud.agentregistry_v1.types.skill_encryption_spec",
}


from .services.agent_registry import AgentRegistryAsyncClient, AgentRegistryClient
from .types.agent import Agent
from .types.agentregistry_service import (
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
from .types.ai_application import AiApplication
from .types.binding import Binding
from .types.endpoint import Endpoint
from .types.finding import Finding, Severity
from .types.mcp_server import McpServer
from .types.properties import Interface
from .types.service import Service
from .types.skill import (
    ArchiveUploadSource,
    Frontmatter,
    GcsSource,
    Publisher,
    ScanningConfig,
    Skill,
    SkillRevision,
)
from .types.skill_encryption_spec import SkillEncryptionSpec

__all__ = (
    "AgentRegistryAsyncClient",
    "Agent",
    "AgentRegistryClient",
    "AiApplication",
    "ArchiveUploadSource",
    "Binding",
    "CreateBindingRequest",
    "CreateServiceRequest",
    "CreateSkillRequest",
    "CreateSkillRevisionRequest",
    "DeleteBindingRequest",
    "DeleteServiceRequest",
    "DeleteSkillRequest",
    "DeleteSkillRevisionRequest",
    "Endpoint",
    "FetchAvailableBindingsRequest",
    "FetchAvailableBindingsResponse",
    "Finding",
    "Frontmatter",
    "GcsSource",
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
    "Interface",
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
    "McpServer",
    "OperationMetadata",
    "Publisher",
    "ScanningConfig",
    "SearchAgentsRequest",
    "SearchAgentsResponse",
    "SearchMcpServersRequest",
    "SearchMcpServersResponse",
    "SearchSkillsRequest",
    "SearchSkillsResponse",
    "SearchType",
    "Service",
    "Severity",
    "Skill",
    "SkillEncryptionSpec",
    "SkillRevision",
    "UpdateBindingRequest",
    "UpdateServiceRequest",
    "UpdateSkillEncryptionSpecRequest",
    "UpdateSkillRequest",
)

api_core.check_python_version("google.cloud.agentregistry_v1")
api_core.check_dependency_versions("google.cloud.agentregistry_v1")
