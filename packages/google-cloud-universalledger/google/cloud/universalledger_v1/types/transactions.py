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

import proto  # type: ignore

from google.cloud.universalledger_v1.types import accounts, common

__protobuf__ = proto.module(
    package="google.cloud.universalledger.v1",
    manifest={
        "SettlementMode",
        "KeyFormat",
        "SettlementRequest",
        "CreateAccount",
        "DeactivateAccount",
        "ActivateAccount",
        "AddRoles",
        "RemoveRoles",
        "ChangeAccountManager",
        "IncreaseTokenIssuanceLimit",
        "DecreaseTokenIssuanceLimit",
        "Mint",
        "Burn",
        "Transfer",
        "CreateTokenManager",
        "CreateAccountManager",
        "CreateClearinghouse",
        "TransferPlatformOperator",
        "CreateCurrencyOperator",
        "TransferCurrencyOperator",
        "CreateSnapshot",
        "CreateContract",
        "GrantContractPermissions",
        "InvokeContractMethod",
        "CreateContractTokenManager",
        "TransferContractTokenManager",
        "RemoveSigningPublicKey",
        "ReplaceSigningPublicKey",
    },
)


class SettlementMode(proto.Enum):
    r"""The settlement mode for a clearinghouse.

    Values:
        SETTLEMENT_MODE_UNSPECIFIED (0):
            The settlement mode is unspecified. This
            value is invalid and should not be used.
        SETTLEMENT_MODE_DEFERRED (1):
            The clearinghouse is responsible for tracking the ownership
            of the off-ledger funds, and periodically issuing
            [SettlementRequest][google.cloud.universalledger.v1.SettlementRequest]
            transactions to maintain the corresponding balances on the
            ledger in sync.
        SETTLEMENT_MODE_INSTANT (2):
            The clearinghouse maintains a single pool of
            funds and the ledger acts as the golden source
            for the allocation of those funds between the
            token managers. This settlement mode can also be
            described as "instant gross settlement.".
    """

    SETTLEMENT_MODE_UNSPECIFIED = 0
    SETTLEMENT_MODE_DEFERRED = 1
    SETTLEMENT_MODE_INSTANT = 2


class KeyFormat(proto.Enum):
    r"""Specifies the format a public key is provided in.
    New values may be added to this enum in the future.

    Values:
        KEY_FORMAT_UNSPECIFIED (0):
            The key format is unspecified. This value is
            invalid and should not be used.
        KEY_FORMAT_TINK_WIRE_FORMAT (1):
            Deprecated: Use ``KEY_FORMAT_PEM_EC_P256_SHA256`` instead. A
            binary serialized keyset in `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
        KEY_FORMAT_PEM_EC_P256_SHA256 (2):
            A PEM-encoded elliptic curve signing key
            using the P-256 curve with SHA256 digest.
            Signatures must be provided in DER format.
        KEY_FORMAT_PEM_ML_DSA44 (5):
            A PEM-encoded ML-DSA-44 signing key intended
            to meet NIST's level 2 security category for
            post-quantum cryptography.
        KEY_FORMAT_PEM_ML_DSA65 (6):
            A PEM-encoded ML-DSA-65 signing key intended
            to meet NIST's level 3 security category for
            post-quantum cryptography.
    """

    KEY_FORMAT_UNSPECIFIED = 0
    KEY_FORMAT_TINK_WIRE_FORMAT = 1
    KEY_FORMAT_PEM_EC_P256_SHA256 = 2
    KEY_FORMAT_PEM_ML_DSA44 = 5
    KEY_FORMAT_PEM_ML_DSA65 = 6


class SettlementRequest(proto.Message):
    r"""Initiates a settlement operation between two token managers. The
    sender must be a clearinghouse account.

    In the deferred
    [SettlementMode][google.cloud.universalledger.v1.SettlementMode]
    where the clearinghouse has custody of the token manager funds, this
    is the only transaction that needs to be sent to execute a
    settlement between the two token managers.

    Attributes:
        payer_id (str):
            Required. Immutable. The account ID of the
            party that needs to make the fund transfer.
        beneficiary_id (str):
            Required. Immutable. The account ID of the
            party that will receive the funds.
        balance (google.cloud.universalledger_v1.types.CurrencyValue):
            Required. Immutable. The balance of issued tokens that need
            to be transferred by the ``payer`` account to the
            ``beneficiary`` account on the ledger.
        round_id (int):
            Required. Immutable. The round ID at which
            this settlement amount was computed.
    """

    payer_id: str = proto.Field(
        proto.STRING,
        number=6,
    )
    beneficiary_id: str = proto.Field(
        proto.STRING,
        number=7,
    )
    balance: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=3,
        message=common.CurrencyValue,
    )
    round_id: int = proto.Field(
        proto.INT64,
        number=5,
    )


class CreateAccount(proto.Message):
    r"""Creates a new user account. The sender must be an account manager.

    If the transaction is successful, the ID of the newly created
    account is returned as an event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the account owner. Note that
            this is *not* the public key of the sender. This is the
            public key of the *new* account owner and it will be stored
            on the ledger. It will be used to validate the signature of
            the transactions emanating from the created account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
        roles (MutableSequence[google.cloud.universalledger_v1.types.Role]):
            Optional. The list of roles to grant to this
            account.
        account_status (google.cloud.universalledger_v1.types.AccountStatus):
            Optional. The status of the account to be created. By
            default, the account status of a newly created account will
            be ``ACCOUNT_STATUS_ACTIVE``.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
        token_manager_id (str):
            Optional. The ID of the token manager for
            this account. This field is optional and if not
            supplied, the default token manager associated
            to the account manager (that is, the sender of
            this transaction) will be used. The value is
            limited to 60 characters.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=6,
        enum="KeyFormat",
    )
    roles: MutableSequence[accounts.Role] = proto.RepeatedField(
        proto.ENUM,
        number=2,
        enum=accounts.Role,
    )
    account_status: accounts.AccountStatus = proto.Field(
        proto.ENUM,
        number=3,
        enum=accounts.AccountStatus,
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=4,
    )
    token_manager_id: str = proto.Field(
        proto.STRING,
        number=7,
    )


class DeactivateAccount(proto.Message):
    r"""Marks an account as ``ACCOUNT_STATUS_INACTIVE``. The sender must be
    the account manager of the account to deactivate.

    This implies that the account owner will not be able to make any
    transactions on the account regardless of the roles.

    Attributes:
        account_id (str):
            Required. The ID of the account to be
            deactivated. The value is limited to 60
            characters.
    """

    account_id: str = proto.Field(
        proto.STRING,
        number=2,
    )


class ActivateAccount(proto.Message):
    r"""Marks an account as ``ACCOUNT_STATUS_ACTIVE``. The sender must be
    the account manager of the account to activate.

    The account owner can resume normal operations permitted by the
    roles on the account.

    Attributes:
        account_id (str):
            Required. The ID of the account to be
            activated. The value is limited to 60
            characters.
    """

    account_id: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AddRoles(proto.Message):
    r"""Adds the specified roles to the account. The sender must be
    the account manager of the account to modify.

    Attributes:
        account_id (str):
            Required. The ID of the account to be
            modified. The value is limited to 60 characters.
        roles (MutableSequence[google.cloud.universalledger_v1.types.Role]):
            Required. The roles to be added.
    """

    account_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    roles: MutableSequence[accounts.Role] = proto.RepeatedField(
        proto.ENUM,
        number=2,
        enum=accounts.Role,
    )


class RemoveRoles(proto.Message):
    r"""Removes the specified roles from the account. The sender must
    be the account manager of the account to modify.

    Attributes:
        account_id (str):
            Required. The ID of the account to be
            modified. The value is limited to 60 characters.
        roles (MutableSequence[google.cloud.universalledger_v1.types.Role]):
            Required. The roles to be removed.
    """

    account_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    roles: MutableSequence[accounts.Role] = proto.RepeatedField(
        proto.ENUM,
        number=2,
        enum=accounts.Role,
    )


class ChangeAccountManager(proto.Message):
    r"""Transfers the responsibility of managing a particular account
    to another manager. The sender must be the current account
    manager of the account and, to provide consent, the new manager
    must also sign this transaction.

    Attributes:
        account_id (str):
            Required. The ID of the account whose manager
            is to be changed. The value is limited to 60
            characters.
        next_manager_id (str):
            Required. The ID of the new proposed account
            manager. Validation requires that the new
            manager has also signed this transaction. The
            value is limited to 60 characters.
    """

    account_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    next_manager_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class IncreaseTokenIssuanceLimit(proto.Message):
    r"""Transactions for token issuance and minting.
    Notifies the network that the target account has deposited
    reserve funds and increases its token issuance limit. The sender
    must be a clearinghouse account.

    Attributes:
        token_manager_id (str):
            Required. The ID of the institutional account
            whose mint limit is to be raised. This account
            must be a token manager for the transaction to
            be valid.
        amount (google.cloud.universalledger_v1.types.CurrencyValue):
            Required. The amount by which to raise the
            limit. The amount must be positive.
    """

    token_manager_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    amount: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=2,
        message=common.CurrencyValue,
    )


class DecreaseTokenIssuanceLimit(proto.Message):
    r"""Notifies the network that the target account wishes to withdraw
    reserve funds and decreases its token issuance limit. The sender
    must be a clearinghouse account.

    Note that this transaction must be successfully finalized *before*
    the reserve funds can be withdrawn. This is necessary because it is
    possible for the transaction to fail (for example, if the minted
    amount is already above the requested reduced limit).

    Attributes:
        token_manager_id (str):
            Required. The ID of the institutional account
            whose mint limit is to be lowered. This account
            must be a token manager for the transaction to
            be valid.
        amount (google.cloud.universalledger_v1.types.CurrencyValue):
            Required. The amount by which to lower the
            limit. The amount must be positive. The
            transaction will fail if the reduced limit will
            fall below the currently issued tokens.
    """

    token_manager_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    amount: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=2,
        message=common.CurrencyValue,
    )


class Mint(proto.Message):
    r"""Mints currency tokens and transfers them to a specified
    account. The sender must be a token manager.

    Attributes:
        mint_amount (google.cloud.universalledger_v1.types.CurrencyValue):
            Required. The amount to mint. The amount must
            be such that the total tokens minted by the
            token manager do not exceed the mint limit. If
            the amount is higher than that, the transaction
            must be rejected
        beneficiary_id (str):
            Required. The ID of the account to which the minted amount
            should be transferred. The receiving account must have the
            ``ROLE_RECEIVER`` enabled on it.
    """

    mint_amount: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=1,
        message=common.CurrencyValue,
    )
    beneficiary_id: str = proto.Field(
        proto.STRING,
        number=3,
    )


class Burn(proto.Message):
    r"""Burns currency tokens. The sender must be a token manager and
    the account supplying the tokens to burn must additionally sign
    the transaction.

    The expected flow is that the token manager will have its
    designated burn account which customers would transfer the
    tokens to before they are burnt. Alternatively, the customers
    could directly sign the transaction in which case it would act
    as an atomic "transfer-and-burn" transaction.

    Attributes:
        burn_amount (google.cloud.universalledger_v1.types.CurrencyValue):
            Required. The amount to burn.
        payer_id (str):
            Required. The ID of the account supplying the tokens to
            burn. The payer account must have the ``ROLE_PAYER`` enabled
            on it.
    """

    burn_amount: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=1,
        message=common.CurrencyValue,
    )
    payer_id: str = proto.Field(
        proto.STRING,
        number=3,
    )


class Transfer(proto.Message):
    r"""Transfers tokens from one user account to another. The sender must
    be a regular user account, as opposed to a privileged account like a
    token manager or an account manager.

    Additionally, the transaction sender must have the ``ROLE_PAYER``
    enabled on it, while the receiver must have the ``ROLE_RECEIVER``
    enabled on it.

    Attributes:
        beneficiary_id (str):
            Required. The ID of the account that receives
            the tokens.
        amount (google.cloud.universalledger_v1.types.CurrencyValue):
            Required. The amount to transfer. The amount
            must be positive.
    """

    beneficiary_id: str = proto.Field(
        proto.STRING,
        number=4,
    )
    amount: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=2,
        message=common.CurrencyValue,
    )


class CreateTokenManager(proto.Message):
    r"""Creates a new token manager associated to the currency of the
    operator sending the request. The sender must be a currency
    operator.

    If the transaction is successful, the ID of the newly created
    account is returned as an event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the new token manager. Note that
            this is *not* the public key of the operator. This public
            key will be associated with the token manager and stored on
            the ledger. It will be used to validate the signature of the
            transactions emanating from the token manager's account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=5,
        enum="KeyFormat",
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=4,
    )


class CreateAccountManager(proto.Message):
    r"""Creates a new account manager. The sender must be a currency
    operator.

    If the transaction is successful, the ID of the newly created
    account is returned as an event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the new account manager. Note
            that this is *not* the public key of the operator. This
            public key will be associated with the account manager and
            stored on the ledger. It will be used to validate the
            signature of the transactions emanating from the account
            manager's account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
        default_token_manager_id (str):
            Optional. The ID of the default token manager
            for the accounts that will be created by this
            manager. The value is limited to 60 characters.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=5,
        enum="KeyFormat",
    )
    default_token_manager_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=4,
    )


class CreateClearinghouse(proto.Message):
    r"""Creates a new clearinghouse. The sender must be a currency operator.

    If the transaction is successful, the ID of the newly created
    account is returned as an event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the new clearinghouse. Note that
            this is *not* the public key of the operator. This public
            key will be associated with the clearinghouse and stored on
            the ledger. It will be used to validate signature of the
            transactions emanating from the clearinghouse's account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
        settlement_mode (google.cloud.universalledger_v1.types.SettlementMode):
            Required. The settlement mode for this
            clearinghouse. Required. Considered public
            information.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=6,
        enum="KeyFormat",
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=4,
    )
    settlement_mode: "SettlementMode" = proto.Field(
        proto.ENUM,
        number=5,
        enum="SettlementMode",
    )


class TransferPlatformOperator(proto.Message):
    r"""Transfers the ownership of the platform operator to a new account.
    The sender must be the current platform operator.

    If the transaction is successful, deactivates the current platform
    operator, and the ID of the newly created account is returned as an
    event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the new platform operator. This
            public key will be associated with the platform operator and
            stored on the ledger. It will be used to validate the
            signature of the transactions emanating from the platform
            operator's account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=3,
        enum="KeyFormat",
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=2,
    )


class CreateCurrencyOperator(proto.Message):
    r"""Creates a new currency operator. The sender must be the platform
    operator.

    If the transaction is successful, the ID of the newly created
    account is returned as an event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    This transaction can introduce a new currency into the system or
    create an additional currency operator for an existing currency. If
    an existing currency operator has to be replaced, the
    [TransferCurrencyOperator][google.cloud.universalledger.v1.TransferCurrencyOperator]
    transaction should be sent instead.

    Attributes:
        public_key (bytes):
            Required. The public key of the new currency operator. This
            public key will be associated with the currency operator and
            stored on the ledger. It will be used to validate the
            signature of the transactions emanating from the operator's
            account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
        currency_code (str):
            Required. The fiat currency associated with
            this operator, represented as a 3-capital-letter
            ISO 4217 code. Considered public information.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=4,
        enum="KeyFormat",
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=2,
    )
    currency_code: str = proto.Field(
        proto.STRING,
        number=5,
    )


class TransferCurrencyOperator(proto.Message):
    r"""Transfers the ownership of the given currency operator to a new
    account. The sender must be the platform operator.

    If the transaction is successful, deactivates the given currency
    operator, and the ID of the newly created account is returned as an
    event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the new currency operator. This
            public key will be associated with the currency operator and
            stored on the ledger. It will be used to validate the
            signature of the transactions emanating from the currency
            operator's account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
        currency_operator_id (str):
            Required. The ID of the currency operator to
            be replaced. Must be active. The value is
            limited to 60 characters.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=5,
        enum="KeyFormat",
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=2,
    )
    currency_operator_id: str = proto.Field(
        proto.STRING,
        number=6,
    )


class CreateSnapshot(proto.Message):
    r"""Triggers the creation of a snapshot of the network. The
    sender must be the platform operator.

    """


class CreateContract(proto.Message):
    r"""Stores a contract on the ledger.

    Attributes:
        contract_bytes (bytes):
            Serialised contract bytes.
        init_arguments (MutableMapping[str, google.cloud.universalledger_v1.types.Value]):
            Optional. Immutable. Contains arguments for the ``__init__``
            method.
        contract_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the contract. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
    """

    contract_bytes: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    init_arguments: MutableMapping[str, common.Value] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=4,
        message=common.Value,
    )
    contract_comment: str = proto.Field(
        proto.STRING,
        number=3,
    )


class GrantContractPermissions(proto.Message):
    r"""Grants permissions to the contract by the transaction sender. If
    ``delegate_contract_id`` is specified, the permissions and
    corresponding storage are granted exclusively to the
    ``delegate_contract_id`` contract, not the sender.

    Note that there is no support for revoking permissions.

    Attributes:
        contract_id (str):
            Required. The ID of the contract to which
            permissions are being granted.
        permissions (MutableSequence[google.cloud.universalledger_v1.types.ContractPermission]):
            The permissions to be granted.
        delegate_contract_id (str):
            Optional. The contract ID for which
            permissions are being granted. The transaction
            sender must be the owner of this contract.
    """

    contract_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    permissions: MutableSequence[accounts.ContractPermission] = proto.RepeatedField(
        proto.ENUM,
        number=2,
        enum=accounts.ContractPermission,
    )
    delegate_contract_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class InvokeContractMethod(proto.Message):
    r"""Invokes the execution of a contract method.

    Attributes:
        contract_id (str):
            Required. The ID of the contract to run.
        method_name (str):
            Name of the method to run.
        method_arguments (MutableMapping[str, google.cloud.universalledger_v1.types.Value]):
            Optional. Immutable. Contains arguments to
            pass to the method.
        payment (google.cloud.universalledger_v1.types.CurrencyValue):
            The amount to be paid.
            Must be greater than zero when invoking payable
            methods; and zero for non-payable ones.
    """

    contract_id: str = proto.Field(
        proto.STRING,
        number=5,
    )
    method_name: str = proto.Field(
        proto.STRING,
        number=2,
    )
    method_arguments: MutableMapping[str, common.Value] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=6,
        message=common.Value,
    )
    payment: common.CurrencyValue = proto.Field(
        proto.MESSAGE,
        number=4,
        message=common.CurrencyValue,
    )


class CreateContractTokenManager(proto.Message):
    r"""Creates a new contract token manager associated with the currency of
    the operator sending the request. The sender must be a currency
    operator. The newly created contract token manager is active by
    default. If the contract token manager has to be replaced, the
    TransferContractTokenManager transaction should be sent instead. If
    another contract token manager associated with the same currency
    exists, this transaction will fail.

    Unlike regular token managers, contract token managers are not
    allowed to execute transactions such as mint or burn. They can,
    however, participate in settlement operations.

    If the transaction is successful, the ID of the newly created
    account is returned as an event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the new contract token manager.
            Note that this is *not* the public key of the operator. This
            public key will be associated with the contract token
            manager and stored on the ledger. It will be used to
            validate the signature of the transactions emanating from
            the contract token manager's account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=2,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=3,
        enum="KeyFormat",
    )


class TransferContractTokenManager(proto.Message):
    r"""Transfers the ownership of the contract token manager to a new
    account. The sender must be the current currency operator for the
    currency.

    If the transaction is successful, deactivates the current contract
    token manager for the currency, and the ID of the newly created
    account is returned as an event in the
    [TransactionCertificate][google.cloud.universalledger.v1.TransactionCertificate]
    of the finalized transaction.

    Attributes:
        public_key (bytes):
            Required. The public key of the new contract token manager.
            Note that this is *not* the public key of the operator. This
            is the public key of the *new* contract token manager and it
            will be stored on the ledger. It will be used to validate
            the signature of the transactions emanating from the
            contract token manager's account.

            The format of the public key is defined by the
            ``key_format`` field. Considered public information.
        account_comment (str):
            Optional. Immutable. An opaque comment field
            that is not interpreted by the system but stored
            on the ledger in the account. Considered public
            information. Maximum length is 128 characters.
            May be left empty. Once created, the field is
            immutable.
        key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Optional. Immutable. The key format of the public key. If
            not specified, defaults to a binary serialized keyset in
            `Tink wire
            format <https://developers.google.com/tink/wire-format#keyset_serialization>`__.
            Considered public information.
    """

    public_key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    account_comment: str = proto.Field(
        proto.STRING,
        number=2,
    )
    key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=3,
        enum="KeyFormat",
    )


class RemoveSigningPublicKey(proto.Message):
    r"""Removes the account signing key from the specified slot. The other
    slot must not be empty, and must hold the key used to sign the
    ``ClientTransaction``.

    Attributes:
        key_slot (google.cloud.universalledger_v1.types.KeySlot):
            Required. The key slot we're removing the key
            from. If this is already empty, the transaction
            will fail.
    """

    key_slot: common.KeySlot = proto.Field(
        proto.ENUM,
        number=1,
        enum=common.KeySlot,
    )


class ReplaceSigningPublicKey(proto.Message):
    r"""Replaces the account signing key in the specified slot. The other
    slot must not be empty, and must hold the key used to sign the
    ``ClientTransaction``.

    Attributes:
        key_slot (google.cloud.universalledger_v1.types.KeySlot):
            Required. The key slot we're replacing the
            key in.
        new_public_key (bytes):
            Required. The new public key, which will replace the public
            key in the specified slot.

            The format of the public key is defined by the
            new_key_format field. Considered public information.
        new_key_format (google.cloud.universalledger_v1.types.KeyFormat):
            Required. The key format of the new public
            key. See the definition of KeyFormat for a list
            of supported formats. Considered public
            information.
    """

    key_slot: common.KeySlot = proto.Field(
        proto.ENUM,
        number=1,
        enum=common.KeySlot,
    )
    new_public_key: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )
    new_key_format: "KeyFormat" = proto.Field(
        proto.ENUM,
        number=3,
        enum="KeyFormat",
    )


__all__ = tuple(sorted(__protobuf__.manifest))
