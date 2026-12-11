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

from google.cloud.auditmanager_v1 import gapic_version as package_version

__version__ = package_version.__version__

# PEP 0810: Explicit Lazy Imports
# Python 3.15+ natively intercepts and defers these imports.
# Developers can disable this behavior and force eager imports.
# For more information, see:
# https://docs.python.org/3.15/library/sys.html#sys.set_lazy_imports_filter
# Older Python versions safely ignore this variable.
__lazy_modules__ = {
    "google.cloud.auditmanager_v1.services.audit_manager",
    "google.cloud.auditmanager_v1.types.auditmanager",
    "google.cloud.auditmanager_v1.types.parameters",
}


from .services.audit_manager import AuditManagerAsyncClient, AuditManagerClient
from .types.auditmanager import (
    AuditReport,
    AuditSchedule,
    AuditScopeReport,
    ComplianceState,
    Control,
    ControlDetails,
    ControlFamily,
    CreateAuditScheduleRequest,
    DestinationDetails,
    Enrollment,
    EnrollResourceRequest,
    GenerateAuditReportRequest,
    GenerateAuditScopeReportRequest,
    GetAuditReportRequest,
    GetAuditScheduleRequest,
    GetResourceEnrollmentStatusRequest,
    ListAuditReportsRequest,
    ListAuditReportsResponse,
    ListAuditSchedulesRequest,
    ListAuditSchedulesResponse,
    ListControlsRequest,
    ListControlsResponse,
    ListResourceEnrollmentStatusesRequest,
    ListResourceEnrollmentStatusesResponse,
    OperationMetadata,
    OperationState,
    ReportExportFormat,
    ReportGenerationProgress,
    ReportSummary,
    ResourceEnrollmentStatus,
    ScheduleConfig,
    ScheduleState,
    UpdateAuditScheduleRequest,
)
from .types.parameters import (
    CloudControlParameterStates,
    Parameter,
    ParameterOverrides,
    ParameterState,
    ParamValue,
    StringList,
)

__all__ = (
    "AuditManagerAsyncClient",
    "AuditManagerClient",
    "AuditReport",
    "AuditSchedule",
    "AuditScopeReport",
    "CloudControlParameterStates",
    "ComplianceState",
    "Control",
    "ControlDetails",
    "ControlFamily",
    "CreateAuditScheduleRequest",
    "DestinationDetails",
    "EnrollResourceRequest",
    "Enrollment",
    "GenerateAuditReportRequest",
    "GenerateAuditScopeReportRequest",
    "GetAuditReportRequest",
    "GetAuditScheduleRequest",
    "GetResourceEnrollmentStatusRequest",
    "ListAuditReportsRequest",
    "ListAuditReportsResponse",
    "ListAuditSchedulesRequest",
    "ListAuditSchedulesResponse",
    "ListControlsRequest",
    "ListControlsResponse",
    "ListResourceEnrollmentStatusesRequest",
    "ListResourceEnrollmentStatusesResponse",
    "OperationMetadata",
    "OperationState",
    "ParamValue",
    "Parameter",
    "ParameterOverrides",
    "ParameterState",
    "ReportExportFormat",
    "ReportGenerationProgress",
    "ReportSummary",
    "ResourceEnrollmentStatus",
    "ScheduleConfig",
    "ScheduleState",
    "StringList",
    "UpdateAuditScheduleRequest",
)

api_core.check_python_version("google.cloud.auditmanager_v1")
api_core.check_dependency_versions("google.cloud.auditmanager_v1")
