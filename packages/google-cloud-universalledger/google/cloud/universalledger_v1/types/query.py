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
import google.rpc.code_pb2 as code_pb2  # type: ignore
import proto  # type: ignore

from google.cloud.universalledger_v1.types import accounts, common, transactions

__protobuf__ = proto.module(
    package="google.cloud.universalledger.v1",
    manifest={
        "Account",
        "AccountManagerDetails",
        "TokenManagerDetails",
        "ContractTokenManagerDetails",
        "UserDetails",
        "CurrencyOperatorDetails",
        "PlatformOperatorDetails",
        "ClearingHouseDetails",
        "ContractDetails",
        "BalanceToSettle",
        "Fields",
        "RedactedField",
    },
)


class Account(proto.Message):
    r"""Represents the state of an account on the ledger.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        user_details (google.cloud.universalledger_v1.types.UserDetails):
            Output only. Details for a standard user
            account.

            This field is a member of `oneof`_ ``account_details``.
        account_manager_details (google.cloud.universalledger_v1.types.AccountManagerDetails):
            Output only. Details for an account manager
            account.

            This field is a member of `oneof`_ ``account_details``.
        token_manager_details (google.cloud.universalledger_v1.types.TokenManagerDetails):
            Output only. Details for a token manager
            account.

            This field is a member of `oneof`_ ``account_details``.
        contract_token_manager_details (google.cloud.universalledger_v1.types.ContractTokenManagerDetails):
            Output only. Details for a contract token
            manager account.

            This field is a member of `oneof`_ ``account_details``.
        contract_details (google.cloud.universalledger_v1.types.ContractDetails):
            Output only. Details for a smart contract
            account.

            This field is a member of `oneof`_ ``account_details``.
        clearinghouse_details (google.cloud.universalledger_v1.types.ClearingHouseDetails):
            Output only. Details for a clearinghouse
            account.

            This field is a member of `oneof`_ ``account_details``.
        currency_operator_details (google.cloud.universalledger_v1.types.CurrencyOperatorDetails):
            Output only. Details for a currency operator
            account.

            This field is a member of `oneof`_ ``account_details``.
        platform_operator_details (google.cloud.universalledger_v1.types.PlatformOperatorDetails):
            Output only. Details for a platform operator
            account.

            This field is a member of `oneof`_ ``account_details``.
        sequence_number (int):
            Output only. The sequence number of this
            account. This number increments with each
            transaction sent by this account.
        public_key (bytes):
            Output only. The primary public key
            associated with this account, used for signature
            verification.
        round_id (int):
            Output only. The ID of the execution round
            (similar to block "height") at which the account
            information provided is accurate.
        comment (str):
            Output only. The account comment stored when
            this account was created.
    """

    user_details: "UserDetails" = proto.Field(
        proto.MESSAGE,
        number=6,
        oneof="account_details",
        message="UserDetails",
    )
    account_manager_details: "AccountManagerDetails" = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="account_details",
        message="AccountManagerDetails",
    )
    token_manager_details: "TokenManagerDetails" = proto.Field(
        proto.MESSAGE,
        number=5,
        oneof="account_details",
        message="TokenManagerDetails",
    )
    contract_token_manager_details: "ContractTokenManagerDetails" = proto.Field(
        proto.MESSAGE,
        number=12,
        oneof="account_details",
        message="ContractTokenManagerDetails",
    )
    contract_details: "ContractDetails" = proto.Field(
        proto.MESSAGE,
        number=11,
        oneof="account_details",
        message="ContractDetails",
    )
    clearinghouse_details: "ClearingHouseDetails" = proto.Field(
        proto.MESSAGE,
        number=10,
        oneof="account_details",
        message="ClearingHouseDetails",
    )
    currency_operator_details: "CurrencyOperatorDetails" = proto.Field(
        proto.MESSAGE,
        number=7,
        oneof="account_details",
        message="CurrencyOperatorDetails",
    )
    platform_operator_details: "PlatformOperatorDetails" = proto.Field(
        proto.MESSAGE,
        number=8,
        oneof="account_details",
        message="PlatformOperatorDetails",
    )
    sequence_number: int = proto.Field(
        proto.INT64,
        number=1,
    )
    public_key: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )
    round_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    comment: str = proto.Field(
        proto.STRING,
        number=9,
    )


class AccountManagerDetails(proto.Message):
    r"""Details specific to an Account Manager.

    Attributes:
        num_accounts (int):
            Output only. The number of accounts created
            by this account manager.
        token_manager_id (str):
            Output only. The ID of the default token
            manager for accounts created by this account
            manager.
        currency_operator_id (str):
            Output only. The ID of the active currency
            operator for this account manager's currency.
    """

    num_accounts: int = proto.Field(
        proto.INT32,
        number=2,
    )
    token_manager_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    currency_operator_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class TokenManagerDetails(proto.Message):
    r"""Details specific to a Token Manager.

    Attributes:
        issuance_limit (google.cloud.universalledger_v1.types.CurrencyValue):
            Output only. The amount of tokens this token
            manager is allowed to mint.
        issued_tokens (google.cloud.universalledger_v1.types.CurrencyValue):
            Output only. The amount of tokens minted by
            this token manager. This number will increase
            when minting and decrease when burning.
        currency_operator_id (str):
            Output only. The ID of the active currency
            operator for this token manager's currency.
        clearinghouse_id (str):
            Output only. The ID of the clearinghouse for
            this token manager's currency.
    """

    issuance_limit: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=1,
        message=common.CurrencyValue,
    )
    issued_tokens: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=2,
        message=common.CurrencyValue,
    )
    currency_operator_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    clearinghouse_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class ContractTokenManagerDetails(proto.Message):
    r"""Details specific to a Contract Token Manager.

    Attributes:
        issuance_limit (google.cloud.universalledger_v1.types.CurrencyValue):
            Output only. The amount of tokens this contract token
            manager is allowed to provide backing for.

            Since contract token managers cannot increase or decrease
            their issuance limit, this should equal the
            ``issued_tokens``.
        issued_tokens (google.cloud.universalledger_v1.types.CurrencyValue):
            Output only. The amount of tokens this
            contract token manager is providing backing for
            (that is, its total liability).

            This equals to the sum of all balances held in
            contracts for its currency, plus its net
            position in the settlement matrix.
        previous_contract_token_manager_id (str):
            Output only. The account ID of the previous
            contract token manager for this currency. This
            forms an audit trail that can be traversed to
            discover all previous managers. If this is the
            first contract token manager for the currency,
            this will be empty.
        account_status (google.cloud.universalledger_v1.types.AccountStatus):
            Output only. The status of this account.
    """

    issuance_limit: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=1,
        message=common.CurrencyValue,
    )
    issued_tokens: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=2,
        message=common.CurrencyValue,
    )
    previous_contract_token_manager_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    account_status: accounts.AccountStatus = proto.Field(
        proto.ENUM,
        number=4,
        enum=accounts.AccountStatus,
    )


class UserDetails(proto.Message):
    r"""Details specific to a User account.

    Attributes:
        account_manager_id (str):
            Output only. The ID of the account manager
            for this user.
        token_manager_id (str):
            Output only. The ID of the token manager for
            this user.
        roles (MutableSequence[google.cloud.universalledger_v1.types.Role]):
            Output only. The list of roles granted to
            this account.
        account_status (google.cloud.universalledger_v1.types.AccountStatus):
            Output only. The status of this account.
        balance (google.cloud.universalledger_v1.types.CurrencyValue):
            Output only. The token balance of this user
            account.
        contract_account_fields (MutableMapping[str, google.cloud.universalledger_v1.types.Fields]):
            Output only. The contract account fields
            (contract ID -> fields) for this user.
    """

    account_manager_id: str = proto.Field(
        proto.STRING,
        number=7,
    )
    token_manager_id: str = proto.Field(
        proto.STRING,
        number=8,
    )
    roles: MutableSequence[accounts.Role] = proto.RepeatedField(
        proto.ENUM,
        number=3,
        enum=accounts.Role,
    )
    account_status: accounts.AccountStatus = proto.Field(
        proto.ENUM,
        number=4,
        enum=accounts.AccountStatus,
    )
    balance: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=5,
        message=common.CurrencyValue,
    )
    contract_account_fields: MutableMapping[str, "Fields"] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=16,
        message="Fields",
    )


class CurrencyOperatorDetails(proto.Message):
    r"""Details specific to a Currency Operator.

    Attributes:
        currency_code (str):
            Output only. The ID of the currency
            associated with this account, represented by the
            3-letter ISO 4217 code.
        account_status (google.cloud.universalledger_v1.types.AccountStatus):
            Output only. The status of this account.
        previous_currency_operator_id (str):
            Output only. The ID of the previous currency
            operator which transferred ownership of the
            currency operator role to this account. If this
            is the first currency operator for the currency,
            this will be empty.
        platform_operator_id (str):
            Output only. The ID of the platform operator
            which created this currency operator.
        contract_token_manager_id (str):
            Output only. The ID of the contract token
            manager associated with this currency operator.
        clearinghouse_id (str):
            Output only. The ID of the clearinghouse
            associated with this currency operator.
    """

    currency_code: str = proto.Field(
        proto.STRING,
        number=9,
    )
    account_status: accounts.AccountStatus = proto.Field(
        proto.ENUM,
        number=2,
        enum=accounts.AccountStatus,
    )
    previous_currency_operator_id: str = proto.Field(
        proto.STRING,
        number=10,
    )
    platform_operator_id: str = proto.Field(
        proto.STRING,
        number=11,
    )
    contract_token_manager_id: str = proto.Field(
        proto.STRING,
        number=8,
    )
    clearinghouse_id: str = proto.Field(
        proto.STRING,
        number=12,
    )


class PlatformOperatorDetails(proto.Message):
    r"""Details specific to a Platform Operator.

    Attributes:
        account_status (google.cloud.universalledger_v1.types.AccountStatus):
            Output only. The status of this account.
        previous_platform_operator_id (str):
            Output only. The ID of the previous platform
            operator which transferred ownership of the
            platform operator role to this account. If this
            is the first platform operator, this will be
            empty.
    """

    account_status: accounts.AccountStatus = proto.Field(
        proto.ENUM,
        number=1,
        enum=accounts.AccountStatus,
    )
    previous_platform_operator_id: str = proto.Field(
        proto.STRING,
        number=3,
    )


class ClearingHouseDetails(proto.Message):
    r"""Details specific to a Clearinghouse.

    Attributes:
        account_status (google.cloud.universalledger_v1.types.AccountStatus):
            Output only. The status of this account.
        balances (MutableSequence[google.cloud.universalledger_v1.types.BalanceToSettle]):
            Output only. The balances that this
            clearinghouse is currently tracking for
            settlement.
        settlement_mode (google.cloud.universalledger_v1.types.SettlementMode):
            Output only. The settlement mode of this
            clearinghouse.
        currency_operator_id (str):
            Output only. The ID of the active currency
            operator for this clearinghouse's currency.
    """

    account_status: accounts.AccountStatus = proto.Field(
        proto.ENUM,
        number=1,
        enum=accounts.AccountStatus,
    )
    balances: MutableSequence["BalanceToSettle"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="BalanceToSettle",
    )
    settlement_mode: transactions.SettlementMode = proto.Field(
        proto.ENUM,
        number=3,
        enum=transactions.SettlementMode,
    )
    currency_operator_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class ContractDetails(proto.Message):
    r"""Details specific to a Smart Contract.

    Attributes:
        owner_id (str):
            Output only. The ID of the owner of the
            contract.
        code (bytes):
            Output only. The serialized contract code.
        contract_fields (google.cloud.universalledger_v1.types.Fields):
            Output only. The contract fields (field name
            -> value) for this contract.
        currency_balances (MutableMapping[str, google.cloud.universalledger_v1.types.CurrencyValue]):
            Output only. The currency balances held by
            the contract (currency operator -> balance).
    """

    owner_id: str = proto.Field(
        proto.STRING,
        number=5,
    )
    code: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )
    contract_fields: "Fields" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Fields",
    )
    currency_balances: MutableMapping[str, common.CurrencyValue] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=4,
        message=common.CurrencyValue,
    )


class BalanceToSettle(proto.Message):
    r"""A balance to settle between two token managers.

    Attributes:
        balance_payer_id (str):
            Output only. The ID of the account which owes
            the balance to be settled.
        balance_receiver_id (str):
            Output only. The ID of the account which is
            owed the balance to be settled.
        balance (google.cloud.universalledger_v1.types.CurrencyValue):
            Output only. The balance to settle. Must be
            positive.
    """

    balance_payer_id: str = proto.Field(
        proto.STRING,
        number=4,
    )
    balance_receiver_id: str = proto.Field(
        proto.STRING,
        number=5,
    )
    balance: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=3,
        message=common.CurrencyValue,
    )


class Fields(proto.Message):
    r"""A map of fields (field name -> value) from a contract used to
    represent contract fields or account fields.

    Attributes:
        fields (MutableMapping[str, google.cloud.universalledger_v1.types.Value]):
            Output only. The map of field names to their
            values.
    """

    fields: MutableMapping[str, common.Value] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=1,
        message=common.Value,
    )


class RedactedField(proto.Message):
    r"""Information about a redacted field in the response.

    Attributes:
        redacted_path (google.protobuf.field_mask_pb2.FieldMask):
            Output only. The fully qualified field paths
            that were redacted from the payload.
        reason (str):
            Output only. A human-readable explanation of
            why the fields were redacted.
        reason_code (google.rpc.code_pb2.Code):
            Output only. A machine readable code for why
            the fields were redacted.
    """

    redacted_path: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=1,
        message=field_mask_pb2.FieldMask,
    )
    reason: str = proto.Field(
        proto.STRING,
        number=2,
    )
    reason_code: code_pb2.Code = proto.Field(
        proto.ENUM,
        number=3,
        enum=code_pb2.Code,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
