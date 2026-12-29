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

from google.cloud.secretmanager_v1 import gapic_version as package_version

__version__ = package_version.__version__

# PEP 0810: Explicit Lazy Imports
# Python 3.15+ natively intercepts and defers these imports.
# Developers can disable this behavior and force eager imports.
# For more information, see:
# https://docs.python.org/3.15/library/sys.html#sys.set_lazy_imports_filter
# Older Python versions safely ignore this variable.
__lazy_modules__ = {
    "google.cloud.secretmanager_v1.services.secret_manager_service",
    "google.cloud.secretmanager_v1.services.secret_operations_service",
    "google.cloud.secretmanager_v1.types.operations_service",
    "google.cloud.secretmanager_v1.types.resources",
    "google.cloud.secretmanager_v1.types.service",
}


from .services.secret_manager_service import (
    SecretManagerServiceAsyncClient,
    SecretManagerServiceClient,
)
from .services.secret_operations_service import (
    SecretOperationsServiceAsyncClient,
    SecretOperationsServiceClient,
)
from .types.operations_service import (
    Backup,
    CreateBackupRequest,
    DeleteBackupRequest,
    GetBackupRequest,
    ListBackupsRequest,
    ListBackupsResponse,
    OperationMetadata,
    RestoreBackupRequest,
    UpdateBackupRequest,
)
from .types.resources import (
    CloudSqlSingleUserCredentials,
    CustomerManagedEncryption,
    CustomerManagedEncryptionStatus,
    Replication,
    ReplicationStatus,
    Rotation,
    Secret,
    SecretPayload,
    SecretVersion,
    Topic,
)
from .types.service import (
    AccessSecretVersionRequest,
    AccessSecretVersionResponse,
    AddSecretVersionRequest,
    CreateSecretRequest,
    DeleteSecretRequest,
    DestroySecretVersionRequest,
    DisableSecretVersionRequest,
    EnableManagedRotationRequest,
    EnableSecretVersionRequest,
    GetSecretRequest,
    GetSecretVersionRequest,
    ListSecretsRequest,
    ListSecretsResponse,
    ListSecretVersionsRequest,
    ListSecretVersionsResponse,
    RotateSecretRequest,
    UpdateSecretRequest,
)

__all__ = (
    "SecretManagerServiceAsyncClient",
    "SecretOperationsServiceAsyncClient",
    "AccessSecretVersionRequest",
    "AccessSecretVersionResponse",
    "AddSecretVersionRequest",
    "Backup",
    "CloudSqlSingleUserCredentials",
    "CreateBackupRequest",
    "CreateSecretRequest",
    "CustomerManagedEncryption",
    "CustomerManagedEncryptionStatus",
    "DeleteBackupRequest",
    "DeleteSecretRequest",
    "DestroySecretVersionRequest",
    "DisableSecretVersionRequest",
    "EnableManagedRotationRequest",
    "EnableSecretVersionRequest",
    "GetBackupRequest",
    "GetSecretRequest",
    "GetSecretVersionRequest",
    "ListBackupsRequest",
    "ListBackupsResponse",
    "ListSecretVersionsRequest",
    "ListSecretVersionsResponse",
    "ListSecretsRequest",
    "ListSecretsResponse",
    "OperationMetadata",
    "Replication",
    "ReplicationStatus",
    "RestoreBackupRequest",
    "RotateSecretRequest",
    "Rotation",
    "Secret",
    "SecretManagerServiceClient",
    "SecretOperationsServiceClient",
    "SecretPayload",
    "SecretVersion",
    "Topic",
    "UpdateBackupRequest",
    "UpdateSecretRequest",
)

api_core.check_python_version("google.cloud.secretmanager_v1")
api_core.check_dependency_versions("google.cloud.secretmanager_v1")
