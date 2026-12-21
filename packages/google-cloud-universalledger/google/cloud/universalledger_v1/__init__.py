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

from google.cloud.universalledger_v1 import gapic_version as package_version

__version__ = package_version.__version__

# PEP 0810: Explicit Lazy Imports
# Python 3.15+ natively intercepts and defers these imports.
# Developers can disable this behavior and force eager imports.
# For more information, see:
# https://docs.python.org/3.15/library/sys.html#sys.set_lazy_imports_filter
# Older Python versions safely ignore this variable.
__lazy_modules__ = {
    "google.cloud.universalledger_v1.services.universal_ledger",
    "google.cloud.universalledger_v1.types.accounts",
    "google.cloud.universalledger_v1.types.common",
    "google.cloud.universalledger_v1.types.query",
    "google.cloud.universalledger_v1.types.status_event",
    "google.cloud.universalledger_v1.types.transactions",
    "google.cloud.universalledger_v1.types.types",
    "google.cloud.universalledger_v1.types.universalledger",
}


from .services.universal_ledger import UniversalLedgerAsyncClient, UniversalLedgerClient
from .types.accounts import AccountStatus, ContractPermission, Role
from .types.common import (
    AccountValue,
    AmountValue,
    BoolList,
    ContractValue,
    CurrencyValue,
    DictValue,
    Int64List,
    KeySlot,
    ListValue,
    NoneValue,
    QualifiedCurrencyValue,
    RepeatedValue,
    StringList,
    Value,
)
from .types.query import (
    Account,
    AccountManagerDetails,
    BalanceToSettle,
    ClearingHouseDetails,
    ContractDetails,
    ContractTokenManagerDetails,
    CurrencyOperatorDetails,
    Fields,
    PlatformOperatorDetails,
    RedactedField,
    TokenManagerDetails,
    UserDetails,
)
from .types.status_event import EventDetails, EventType, ExecutionDetails, StatusEvent
from .types.transactions import (
    ActivateAccount,
    AddRoles,
    Burn,
    ChangeAccountManager,
    CreateAccount,
    CreateAccountManager,
    CreateClearinghouse,
    CreateContract,
    CreateContractTokenManager,
    CreateCurrencyOperator,
    CreateSnapshot,
    CreateTokenManager,
    DeactivateAccount,
    DecreaseTokenIssuanceLimit,
    GrantContractPermissions,
    IncreaseTokenIssuanceLimit,
    InvokeContractMethod,
    KeyFormat,
    Mint,
    RemoveRoles,
    RemoveSigningPublicKey,
    ReplaceSigningPublicKey,
    SettlementMode,
    SettlementRequest,
    Transfer,
    TransferContractTokenManager,
    TransferCurrencyOperator,
    TransferPlatformOperator,
)
from .types.types import (
    AccountQuery,
    ClientQuery,
    ClientTransaction,
    MerkleTree,
    ProofOfInclusion,
    RoundCertificate,
    SignedQueryRequest,
    SignedTransaction,
    TransactionAttempt,
    TransactionCertificate,
    TransactionChain,
    TransactionEffect,
    TransactionEffects,
    TransactionEvent,
    TransactionState,
    TransactionStateQuery,
    TransactionStatus,
)
from .types.universalledger import (
    Endpoint,
    GetEndpointRequest,
    ListEndpointsRequest,
    ListEndpointsResponse,
    QueryAccountRequest,
    QueryAccountResponse,
    QueryDataRequest,
    QueryDataResponse,
    QueryTransactionStateRequest,
    QueryTransactionStateResponse,
    SubmitOperationalTransactionRequest,
    SubmitOperationalTransactionResponse,
    SubmitTransactionRequest,
    SubmitTransactionResponse,
)

__all__ = (
    "UniversalLedgerAsyncClient",
    "Account",
    "AccountManagerDetails",
    "AccountQuery",
    "AccountStatus",
    "AccountValue",
    "ActivateAccount",
    "AddRoles",
    "AmountValue",
    "BalanceToSettle",
    "BoolList",
    "Burn",
    "ChangeAccountManager",
    "ClearingHouseDetails",
    "ClientQuery",
    "ClientTransaction",
    "ContractDetails",
    "ContractPermission",
    "ContractTokenManagerDetails",
    "ContractValue",
    "CreateAccount",
    "CreateAccountManager",
    "CreateClearinghouse",
    "CreateContract",
    "CreateContractTokenManager",
    "CreateCurrencyOperator",
    "CreateSnapshot",
    "CreateTokenManager",
    "CurrencyOperatorDetails",
    "CurrencyValue",
    "DeactivateAccount",
    "DecreaseTokenIssuanceLimit",
    "DictValue",
    "Endpoint",
    "EventDetails",
    "EventType",
    "ExecutionDetails",
    "Fields",
    "GetEndpointRequest",
    "GrantContractPermissions",
    "IncreaseTokenIssuanceLimit",
    "Int64List",
    "InvokeContractMethod",
    "KeyFormat",
    "KeySlot",
    "ListEndpointsRequest",
    "ListEndpointsResponse",
    "ListValue",
    "MerkleTree",
    "Mint",
    "NoneValue",
    "PlatformOperatorDetails",
    "ProofOfInclusion",
    "QualifiedCurrencyValue",
    "QueryAccountRequest",
    "QueryAccountResponse",
    "QueryDataRequest",
    "QueryDataResponse",
    "QueryTransactionStateRequest",
    "QueryTransactionStateResponse",
    "RedactedField",
    "RemoveRoles",
    "RemoveSigningPublicKey",
    "RepeatedValue",
    "ReplaceSigningPublicKey",
    "Role",
    "RoundCertificate",
    "SettlementMode",
    "SettlementRequest",
    "SignedQueryRequest",
    "SignedTransaction",
    "StatusEvent",
    "StringList",
    "SubmitOperationalTransactionRequest",
    "SubmitOperationalTransactionResponse",
    "SubmitTransactionRequest",
    "SubmitTransactionResponse",
    "TokenManagerDetails",
    "TransactionAttempt",
    "TransactionCertificate",
    "TransactionChain",
    "TransactionEffect",
    "TransactionEffects",
    "TransactionEvent",
    "TransactionState",
    "TransactionStateQuery",
    "TransactionStatus",
    "Transfer",
    "TransferContractTokenManager",
    "TransferCurrencyOperator",
    "TransferPlatformOperator",
    "UniversalLedgerClient",
    "UserDetails",
    "Value",
)

api_core.check_python_version("google.cloud.universalledger_v1")
api_core.check_dependency_versions("google.cloud.universalledger_v1")
