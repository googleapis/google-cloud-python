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

import google.protobuf.any_pb2 as any_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import proto  # type: ignore

from google.cloud.universalledger_v1.types import common, status_event, transactions

__protobuf__ = proto.module(
    package="google.cloud.universalledger.v1",
    manifest={
        "ClientTransaction",
        "SignedTransaction",
        "TransactionChain",
        "MerkleTree",
        "RoundCertificate",
        "TransactionEffect",
        "TransactionStatus",
        "TransactionEffects",
        "TransactionEvent",
        "TransactionCertificate",
        "ProofOfInclusion",
        "TransactionAttempt",
        "SignedQueryRequest",
        "ClientQuery",
        "AccountQuery",
        "TransactionStateQuery",
        "TransactionState",
    },
)


class ClientTransaction(proto.Message):
    r"""Represents a transaction initiated by a client.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        operational (google.protobuf.any_pb2.Any):
            Optional. An operational transaction message. Note this can
            only be sent by the platform operator. Should be any one of:

            .. raw:: html

                <!--
                clang-format off
                -->

            - [CreateSnapshot][google.cloud.universalledger.v1.CreateSnapshot]

            .. raw:: html

                <!--
                clang-format on
                -->

            This field is a member of `oneof`_ ``kind``.
        transfer_platform_operator_transaction (google.cloud.universalledger_v1.types.TransferPlatformOperator):
            Optional. Message for transferring the
            platform operator role to a new account.

            This field is a member of `oneof`_ ``kind``.
        create_currency_operator_transaction (google.cloud.universalledger_v1.types.CreateCurrencyOperator):
            Optional. Message for creating a new currency
            operator.

            This field is a member of `oneof`_ ``kind``.
        transfer_currency_operator_transaction (google.cloud.universalledger_v1.types.TransferCurrencyOperator):
            Optional. Message for transferring the
            currency operator role to a new account.

            This field is a member of `oneof`_ ``kind``.
        create_clearinghouse_transaction (google.cloud.universalledger_v1.types.CreateClearinghouse):
            Optional. Message for creating a new
            clearinghouse.

            This field is a member of `oneof`_ ``kind``.
        create_account_manager_transaction (google.cloud.universalledger_v1.types.CreateAccountManager):
            Optional. Message for creating a new account
            manager.

            This field is a member of `oneof`_ ``kind``.
        create_token_manager_transaction (google.cloud.universalledger_v1.types.CreateTokenManager):
            Optional. Message for creating a new token
            manager associated to the currency of the
            operator sending the request.

            This field is a member of `oneof`_ ``kind``.
        increase_token_issuance_limit_transaction (google.cloud.universalledger_v1.types.IncreaseTokenIssuanceLimit):
            Optional. Notifies the network that the
            target account has deposited reserve funds and
            increases its token issuance limit.

            This field is a member of `oneof`_ ``kind``.
        decrease_token_issuance_limit_transaction (google.cloud.universalledger_v1.types.DecreaseTokenIssuanceLimit):
            Optional. Notifies the network that the
            target account wishes to withdraw reserve funds
            and decreases its token issuance limit.

            This field is a member of `oneof`_ ``kind``.
        settlement_request_transaction (google.cloud.universalledger_v1.types.SettlementRequest):
            Optional. Message for initiating a settlement
            operation.

            This field is a member of `oneof`_ ``kind``.
        mint_transaction (google.cloud.universalledger_v1.types.Mint):
            Optional. Message for minting currency tokens
            and transferring them to an account.

            This field is a member of `oneof`_ ``kind``.
        burn_transaction (google.cloud.universalledger_v1.types.Burn):
            Optional. Message for burning currency tokens
            from an account.

            This field is a member of `oneof`_ ``kind``.
        create_account_transaction (google.cloud.universalledger_v1.types.CreateAccount):
            Optional. Message for creating a new user
            account.

            This field is a member of `oneof`_ ``kind``.
        deactivate_account_transaction (google.cloud.universalledger_v1.types.DeactivateAccount):
            Optional. Message for deactivating a user
            account.

            This field is a member of `oneof`_ ``kind``.
        activate_account_transaction (google.cloud.universalledger_v1.types.ActivateAccount):
            Optional. Message for activating a user
            account.

            This field is a member of `oneof`_ ``kind``.
        add_roles_transaction (google.cloud.universalledger_v1.types.AddRoles):
            Optional. Message for adding roles to an
            account.

            This field is a member of `oneof`_ ``kind``.
        remove_roles_transaction (google.cloud.universalledger_v1.types.RemoveRoles):
            Optional. Message for removing roles from an
            account.

            This field is a member of `oneof`_ ``kind``.
        change_account_manager_transaction (google.cloud.universalledger_v1.types.ChangeAccountManager):
            Optional. Message for changing the account
            manager of an account.

            This field is a member of `oneof`_ ``kind``.
        transfer_transaction (google.cloud.universalledger_v1.types.Transfer):
            Optional. Message for transferring tokens
            from one user account to another.

            This field is a member of `oneof`_ ``kind``.
        create_contract_transaction (google.cloud.universalledger_v1.types.CreateContract):
            Optional. Message for creating a new contract
            on the ledger.

            This field is a member of `oneof`_ ``kind``.
        grant_contract_permissions_transaction (google.cloud.universalledger_v1.types.GrantContractPermissions):
            Optional. Message for granting permissions to
            a contract.

            This field is a member of `oneof`_ ``kind``.
        invoke_contract_method_transaction (google.cloud.universalledger_v1.types.InvokeContractMethod):
            Optional. Message for invoking the execution
            of a contract method.

            This field is a member of `oneof`_ ``kind``.
        create_contract_token_manager_transaction (google.cloud.universalledger_v1.types.CreateContractTokenManager):
            Optional. Message for creating a new token
            manager associated to the currency of the
            operator sending the request.

            This field is a member of `oneof`_ ``kind``.
        transfer_contract_token_manager_transaction (google.cloud.universalledger_v1.types.TransferContractTokenManager):
            Optional. Message for transferring the token
            manager role for a currency from one account to
            another.

            This field is a member of `oneof`_ ``kind``.
        remove_signing_public_key_transaction (google.cloud.universalledger_v1.types.RemoveSigningPublicKey):
            Optional. Message for removing an account
            signing key.

            This field is a member of `oneof`_ ``kind``.
        replace_signing_public_key_transaction (google.cloud.universalledger_v1.types.ReplaceSigningPublicKey):
            Optional. Message for replacing an account
            signing key.

            This field is a member of `oneof`_ ``kind``.
        chain (google.cloud.universalledger_v1.types.TransactionChain):
            Optional. Message for a transaction chain
            including multiple transaction units to execute
            in sequence.

            This field is a member of `oneof`_ ``kind``.
        sender_id (str):
            Required. The ID of the account that is
            sending this transaction.
        other_signatory_ids (MutableSequence[str]):
            Optional. The IDs of accounts that, in
            addition to the sender, have signed this
            transaction.
        sequence_number (int):
            Required. A unique, monotonically increasing
            number, starting from 0.
            This number must be increased by one for each
            transaction previously submitted to the network
            by the same transaction sender.

            Note this does not include any transaction units
            that may have been submitted as part of a chain,
            which must not set a sequence number. But it
            does include the sender of the transaction chain
            itself.
        chained_unit (bool):
            Must be set to true if this client
            transaction is part of a transaction chain.
            Otherwise, it must be set to false.

            This is necessary to prevent a signed
            transaction intended to be part of a chain from
            being submitted on its own.
        network (str):
            Required. The name of the network this transaction is
            intended for, such as ``user-testing``. The transaction will
            be rejected if the name does not match that of the network
            processing the transaction.
    """

    operational: any_pb2.Any = proto.Field(
        proto.MESSAGE,
        number=6,
        oneof="kind",
        message=any_pb2.Any,
    )
    transfer_platform_operator_transaction: transactions.TransferPlatformOperator = (
        proto.Field(
            proto.MESSAGE,
            number=13,
            oneof="kind",
            message=transactions.TransferPlatformOperator,
        )
    )
    create_currency_operator_transaction: transactions.CreateCurrencyOperator = (
        proto.Field(
            proto.MESSAGE,
            number=14,
            oneof="kind",
            message=transactions.CreateCurrencyOperator,
        )
    )
    transfer_currency_operator_transaction: transactions.TransferCurrencyOperator = (
        proto.Field(
            proto.MESSAGE,
            number=15,
            oneof="kind",
            message=transactions.TransferCurrencyOperator,
        )
    )
    create_clearinghouse_transaction: transactions.CreateClearinghouse = proto.Field(
        proto.MESSAGE,
        number=16,
        oneof="kind",
        message=transactions.CreateClearinghouse,
    )
    create_account_manager_transaction: transactions.CreateAccountManager = proto.Field(
        proto.MESSAGE,
        number=17,
        oneof="kind",
        message=transactions.CreateAccountManager,
    )
    create_token_manager_transaction: transactions.CreateTokenManager = proto.Field(
        proto.MESSAGE,
        number=18,
        oneof="kind",
        message=transactions.CreateTokenManager,
    )
    increase_token_issuance_limit_transaction: transactions.IncreaseTokenIssuanceLimit = proto.Field(
        proto.MESSAGE,
        number=19,
        oneof="kind",
        message=transactions.IncreaseTokenIssuanceLimit,
    )
    decrease_token_issuance_limit_transaction: transactions.DecreaseTokenIssuanceLimit = proto.Field(
        proto.MESSAGE,
        number=20,
        oneof="kind",
        message=transactions.DecreaseTokenIssuanceLimit,
    )
    settlement_request_transaction: transactions.SettlementRequest = proto.Field(
        proto.MESSAGE,
        number=21,
        oneof="kind",
        message=transactions.SettlementRequest,
    )
    mint_transaction: transactions.Mint = proto.Field(
        proto.MESSAGE,
        number=22,
        oneof="kind",
        message=transactions.Mint,
    )
    burn_transaction: transactions.Burn = proto.Field(
        proto.MESSAGE,
        number=23,
        oneof="kind",
        message=transactions.Burn,
    )
    create_account_transaction: transactions.CreateAccount = proto.Field(
        proto.MESSAGE,
        number=24,
        oneof="kind",
        message=transactions.CreateAccount,
    )
    deactivate_account_transaction: transactions.DeactivateAccount = proto.Field(
        proto.MESSAGE,
        number=25,
        oneof="kind",
        message=transactions.DeactivateAccount,
    )
    activate_account_transaction: transactions.ActivateAccount = proto.Field(
        proto.MESSAGE,
        number=26,
        oneof="kind",
        message=transactions.ActivateAccount,
    )
    add_roles_transaction: transactions.AddRoles = proto.Field(
        proto.MESSAGE,
        number=27,
        oneof="kind",
        message=transactions.AddRoles,
    )
    remove_roles_transaction: transactions.RemoveRoles = proto.Field(
        proto.MESSAGE,
        number=28,
        oneof="kind",
        message=transactions.RemoveRoles,
    )
    change_account_manager_transaction: transactions.ChangeAccountManager = proto.Field(
        proto.MESSAGE,
        number=29,
        oneof="kind",
        message=transactions.ChangeAccountManager,
    )
    transfer_transaction: transactions.Transfer = proto.Field(
        proto.MESSAGE,
        number=30,
        oneof="kind",
        message=transactions.Transfer,
    )
    create_contract_transaction: transactions.CreateContract = proto.Field(
        proto.MESSAGE,
        number=31,
        oneof="kind",
        message=transactions.CreateContract,
    )
    grant_contract_permissions_transaction: transactions.GrantContractPermissions = (
        proto.Field(
            proto.MESSAGE,
            number=32,
            oneof="kind",
            message=transactions.GrantContractPermissions,
        )
    )
    invoke_contract_method_transaction: transactions.InvokeContractMethod = proto.Field(
        proto.MESSAGE,
        number=33,
        oneof="kind",
        message=transactions.InvokeContractMethod,
    )
    create_contract_token_manager_transaction: transactions.CreateContractTokenManager = proto.Field(
        proto.MESSAGE,
        number=34,
        oneof="kind",
        message=transactions.CreateContractTokenManager,
    )
    transfer_contract_token_manager_transaction: transactions.TransferContractTokenManager = proto.Field(
        proto.MESSAGE,
        number=35,
        oneof="kind",
        message=transactions.TransferContractTokenManager,
    )
    remove_signing_public_key_transaction: transactions.RemoveSigningPublicKey = (
        proto.Field(
            proto.MESSAGE,
            number=36,
            oneof="kind",
            message=transactions.RemoveSigningPublicKey,
        )
    )
    replace_signing_public_key_transaction: transactions.ReplaceSigningPublicKey = (
        proto.Field(
            proto.MESSAGE,
            number=37,
            oneof="kind",
            message=transactions.ReplaceSigningPublicKey,
        )
    )
    chain: "TransactionChain" = proto.Field(
        proto.MESSAGE,
        number=8,
        oneof="kind",
        message="TransactionChain",
    )
    sender_id: str = proto.Field(
        proto.STRING,
        number=11,
    )
    other_signatory_ids: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=12,
    )
    sequence_number: int = proto.Field(
        proto.INT64,
        number=3,
    )
    chained_unit: bool = proto.Field(
        proto.BOOL,
        number=7,
    )
    network: str = proto.Field(
        proto.STRING,
        number=9,
    )


class SignedTransaction(proto.Message):
    r"""A transaction with attached signatures. To submit a transaction,
    this message should be serialized and included in a
    [SubmitTransactionRequest][google.cloud.universalledger.v1.SubmitTransactionRequest].

    Attributes:
        serialized_client_transaction (bytes):
            Required. A serialized
            [ClientTransaction][google.cloud.universalledger.v1.ClientTransaction]
            with the transaction details.
        sender_signature (bytes):
            Required. The signature of the transaction sender.

            The signature should be computed by signing the
            ``serialized_client_transaction`` bytes with their own
            private key.

            For a transaction chain, the bytes to be signed are computed
            as the concatenation of:

            - A digest of the serialized client transaction of the
              entire chain.
            - A digest of the serialized signed transaction of each unit
              in the chain, in the order they appear in the chain.

            The digests are computed using SHA-256.
        sender_signing_key_slot (google.cloud.universalledger_v1.types.KeySlot):
            Optional. The key slot of the sender used to
            sign the transaction. Uses the primary slot of
            the sender account if not specified.
        other_signatures (MutableSequence[bytes]):
            Optional. The signatures of accounts listed as additional
            transaction signatories. The number and order of these
            signatures must match the ``signatories`` field in the
            [ClientTransaction][google.cloud.universalledger.v1.ClientTransaction].

            The bytes to be signed are the same as those for the
            ``sender_signature``, which each signatory should sign with
            their own private key.

            The number and identity of additional signatories depends on
            the particular transaction kind. For a transaction chain,
            one signature is needed for each account appearing either as
            the sender or as a signatory of a unit in the chain.
        other_signing_key_slots (MutableSequence[google.cloud.universalledger_v1.types.KeySlot]):
            Optional. The key slots of the accounts listed as additional
            transaction signatories. If set, the number and order of
            these key slots must match the ``other_signatures`` field in
            the
            [SignedTransaction][google.cloud.universalledger.v1.SignedTransaction].
            Defaults to the primary slot of each account if not
            specified.
    """

    serialized_client_transaction: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    sender_signature: bytes = proto.Field(
        proto.BYTES,
        number=3,
    )
    sender_signing_key_slot: common.KeySlot = proto.Field(
        proto.ENUM,
        number=5,
        enum=common.KeySlot,
    )
    other_signatures: MutableSequence[bytes] = proto.RepeatedField(
        proto.BYTES,
        number=4,
    )
    other_signing_key_slots: MutableSequence[common.KeySlot] = proto.RepeatedField(
        proto.ENUM,
        number=6,
        enum=common.KeySlot,
    )


class TransactionChain(proto.Message):
    r"""A transaction chain including multiple transaction units to
    execute in sequence.

    The units will be executed sequentially, in the order they are
    listed. If all of the units succeed, their cumulative effects
    will be committed atomically to the world state. Otherwise, if
    any of them fails, the whole chain will be failed and none of
    its effects will be applied.

    Attributes:
        units (MutableSequence[bytes]):
            The individual units of the chain. Each unit must be a
            serialized
            [SignedTransaction][google.cloud.universalledger.v1.SignedTransaction].

            Note that the serialized bytes are required in order to
            determine the bytes to be signed for the chain itself.
    """

    units: MutableSequence[bytes] = proto.RepeatedField(
        proto.BYTES,
        number=1,
    )


class MerkleTree(proto.Message):
    r"""A Merkle tree with a cryptographic digest of the root node.

    Attributes:
        root_digest_hex (str):
            Output only. The hexadecimal representation
            of the digest of the root node. Format: A
            64-character hexadecimal string.
        num_transactions (int):
            Output only. The number of transactions in
            the tree.
    """

    root_digest_hex: str = proto.Field(
        proto.STRING,
        number=3,
    )
    num_transactions: int = proto.Field(
        proto.INT64,
        number=2,
    )


class RoundCertificate(proto.Message):
    r"""Certificate of the execution of a round by a specific
    validator.

    Attributes:
        round_id (int):
            Output only. The ID of the round for which
            the certificate is for.
        validator_id (str):
            Output only. The human readable validator identifier. This
            is used to look up the public key against which the
            ``validator_signatures`` is verified.
        round_state_checksum_hex (str):
            Output only. The hex representation of the
            homomorphic digest over the world state after
            the effects of this round are applied.
        round_delta_checksum_hex (str):
            Output only. The hex representation of the
            homomorphic digest over the aggregated
            transaction effects of this round.
        merkle_tree (google.cloud.universalledger_v1.types.MerkleTree):
            Output only. Merkle tree having this round as
            root node and transaction batches (executed in
            the round) as the leaves.
        validator_signatures (MutableSequence[bytes]):
            Optional. The signature of the validator.
            This is signed over the digest of the preceding
            payload of this record.
        is_finalized (bool):
            Output only. Boolean to indicate if the round
            is finalized, i.e., whether a sufficient quorum
            of validators have certified this round with the
            same certificate.
    """

    round_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    validator_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    round_state_checksum_hex: str = proto.Field(
        proto.STRING,
        number=3,
    )
    round_delta_checksum_hex: str = proto.Field(
        proto.STRING,
        number=4,
    )
    merkle_tree: "MerkleTree" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="MerkleTree",
    )
    validator_signatures: MutableSequence[bytes] = proto.RepeatedField(
        proto.BYTES,
        number=5,
    )
    is_finalized: bool = proto.Field(
        proto.BOOL,
        number=7,
    )


class TransactionEffect(proto.Message):
    r"""Represents an update by some transaction to the world state.

    If it has a ``delta_val``, it is assumed to be a delta (an integer
    offset) applied to the previously stored value on a given key. In
    that case, ``new_val`` and ``old_val`` should be empty.

    Otherwise, it is assumed to have at least one of ``old_val`` or
    ``new_val`` (or both). An empty ``old_val`` indicates the value was
    inserted. An empty ``new_val`` indicates the value was deleted.

    Attributes:
        key (bytes):
            Output only. The key in the world state that
            was updated.
        old_val (bytes):
            Output only. The value of the key before the
            transaction was executed.
        new_val (bytes):
            Output only. The value of the key after the
            transaction was executed.
        delta_val (int):
            Output only. An integer offset that was
            applied to the previously stored value.
    """

    key: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    old_val: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )
    new_val: bytes = proto.Field(
        proto.BYTES,
        number=3,
    )
    delta_val: int = proto.Field(
        proto.INT64,
        number=4,
    )


class TransactionStatus(proto.Message):
    r"""Represents the status of a transaction execution.

    Attributes:
        code (int):
            Output only. The status code, a numeric value whose meaning
            is defined by the corresponding `gRPC status
            code <https://github.com/grpc/grpc/blob/master/doc/statuscodes.md>`__.
        message (bytes):
            Output only. The error message, if any. Set only if code is
            not ``OK``. This is a string encoded as utf-8 bytes. Stored
            as bytes to prevent any issues with the determinism of the
            encoding.
    """

    code: int = proto.Field(
        proto.INT32,
        number=1,
    )
    message: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )


class TransactionEffects(proto.Message):
    r"""Effects of the execution of a transaction.

    Attributes:
        status (google.cloud.universalledger_v1.types.TransactionStatus):
            Output only. The resulting status of the
            transaction execution.
        effects (MutableSequence[google.cloud.universalledger_v1.types.TransactionEffect]):
            Output only. Deprecated: Query the network
            state instead to determine any changes to the
            world state. The effects of the transaction in
            the world state.
    """

    status: "TransactionStatus" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="TransactionStatus",
    )
    effects: MutableSequence["TransactionEffect"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="TransactionEffect",
    )


class TransactionEvent(proto.Message):
    r"""An event produced by a transaction.

    Attributes:
        type_ (str):
            Output only. The type of event. A special event of type
            ``transaction_output`` contains the outputs produced by the
            transaction—for example, the account ID of a newly created
            account.
        attributes (MutableSequence[google.cloud.universalledger_v1.types.TransactionEvent.EventAttribute]):
            Output only. The event attributes as
            arbitrary key-value pairs.
    """

    class EventAttribute(proto.Message):
        r"""An individual attribute as a key-value pair.

        Attributes:
            key (str):
                Output only. The key of the attribute.
            value (str):
                Output only. The value of the attribute.
        """

        key: str = proto.Field(
            proto.STRING,
            number=1,
        )
        value: str = proto.Field(
            proto.STRING,
            number=2,
        )

    type_: str = proto.Field(
        proto.STRING,
        number=1,
    )
    attributes: MutableSequence[EventAttribute] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message=EventAttribute,
    )


class TransactionCertificate(proto.Message):
    r"""Certificate of the execution of a specific transaction in a
    round.

    Attributes:
        transaction_digest_hex (str):
            Output only. The ID of the transaction this
            certificate is for.
        round_id (int):
            Output only. The ID of the execution round at
            which this transaction was executed in.
        transaction_effects (google.cloud.universalledger_v1.types.TransactionEffects):
            Output only. The effects from the transaction
            execution.
        events (MutableSequence[google.cloud.universalledger_v1.types.TransactionEvent]):
            Output only. Events produced by the
            transaction.
        transaction_effects_state_checksum_hex (str):
            Output only. Homomorphic checksum of the
            effects. A 2048 byte value encoded as a
            hexadecimal string.
        certification_results_digest_hex (str):
            Output only. The cryptographic digest of all
            the previous fields in sequence. Used to build a
            Merkle tree for the proof of inclusion.
    """

    transaction_digest_hex: str = proto.Field(
        proto.STRING,
        number=1,
    )
    round_id: int = proto.Field(
        proto.INT64,
        number=2,
    )
    transaction_effects: "TransactionEffects" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="TransactionEffects",
    )
    events: MutableSequence["TransactionEvent"] = proto.RepeatedField(
        proto.MESSAGE,
        number=6,
        message="TransactionEvent",
    )
    transaction_effects_state_checksum_hex: str = proto.Field(
        proto.STRING,
        number=4,
    )
    certification_results_digest_hex: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ProofOfInclusion(proto.Message):
    r"""Certificate of the inclusion of the effects of a transaction
    in the world state.

    Attributes:
        transaction_certificate (google.cloud.universalledger_v1.types.TransactionCertificate):
            Output only. Certificate of the inclusion of
            the transaction effects in a specific round.
        round_certificate (google.cloud.universalledger_v1.types.RoundCertificate):
            Output only. Certificate of the execution of
            the round.
        path_to_round_root (MutableSequence[google.cloud.universalledger_v1.types.ProofOfInclusion.MerkleTreeNode]):
            Output only. Cryptographic proof of inclusion of the
            transaction effects in the execution round.

            It is given as a path from a given leaf (a transaction
            digest) to the root of the execution round. The path is
            represented as a list of (left child, right child) pairs,
            and the first pair is the left and right children of the
            given leaf's parent node. For example, assuming the Merkle
            tree was built with eight leaf digests
            ``[t0, t1, t2, t3, t4, t5, t6, t7]``, having the following
            structure:

            ::

                       _____root_digest____
                      |                    |
                   __ h20__             __h21__
                  |        |           |       |
                 h10     h11          h12     h13
                 | |     | |          | |     | |
                t0 t1   t2 t3        t4 t5   t6 t7

            In here, ``path_to_round_root`` for ``t0`` will contain:
            ``[(t0, t1), (h10, h11), (h20, h21)]``.

            One can consecutively compute SHA-256 digests of each path
            node to verify that the digest of the path produces the same
            value as the
            ``round_certificate.merkle_tree.root_digest_hex``. Thus,
            verifying that the leaf was included in the round's Merkle
            tree.
    """

    class MerkleTreeNode(proto.Message):
        r"""Represents a node in a Merkle tree path.

        Attributes:
            left_child_digest_hex (str):
                Output only. The hexadecimal representation
                of the digest of the left child of a node.
                Format: A 64-character hexadecimal string.
            right_child_digest_hex (str):
                Output only. The hexadecimal representation
                of the digest of the right child of a node.
                Format: A 64-character hexadecimal string.
        """

        left_child_digest_hex: str = proto.Field(
            proto.STRING,
            number=3,
        )
        right_child_digest_hex: str = proto.Field(
            proto.STRING,
            number=4,
        )

    transaction_certificate: "TransactionCertificate" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="TransactionCertificate",
    )
    round_certificate: "RoundCertificate" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="RoundCertificate",
    )
    path_to_round_root: MutableSequence[MerkleTreeNode] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message=MerkleTreeNode,
    )


class TransactionAttempt(proto.Message):
    r"""The state of an attempted transaction submission.

    Attributes:
        status (google.cloud.universalledger_v1.types.TransactionAttempt.TransactionStatus):
            Output only. The current status of the
            transaction attempt.
        proof_of_inclusion (google.cloud.universalledger_v1.types.ProofOfInclusion):
            Output only. Certificate of the inclusion of the transaction
            effects in the world state. Only provided if status is
            ``FINALIZED``.
        status_events (MutableSequence[google.cloud.universalledger_v1.types.StatusEvent]):
            Output only. The ordered status events
            recorded for the transaction attempt.
    """

    class TransactionStatus(proto.Enum):
        r"""The status of the transaction attempt.

        Values:
            TRANSACTION_STATUS_UNSPECIFIED (0):
                Unknown or uninitialized state.
            PENDING (1):
                The transaction is known to this validator,
                but it is not finalized yet.
            FINALIZED (2):
                The transaction is finalized. Its effects
                have been persisted on the blockchain and cannot
                be reversed.
        """

        TRANSACTION_STATUS_UNSPECIFIED = 0
        PENDING = 1
        FINALIZED = 2

    status: TransactionStatus = proto.Field(
        proto.ENUM,
        number=1,
        enum=TransactionStatus,
    )
    proof_of_inclusion: "ProofOfInclusion" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="ProofOfInclusion",
    )
    status_events: MutableSequence[status_event.StatusEvent] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message=status_event.StatusEvent,
    )


class SignedQueryRequest(proto.Message):
    r"""A signed query request from the client.

    Attributes:
        serialized_client_query (bytes):
            Required. A protobuf serialized
            [ClientQuery][google.cloud.universalledger.v1.ClientQuery]
            to query the Universal Ledger network.
        sender_signature (bytes):
            Optional. The signature of the sender of the query request,
            computed over the ``serialized_client_query`` bytes. If this
            field is omitted, the query is treated as anonymous, and
            only public information will be returned.

            The signature is verified by the server only if the sender
            identifier is provided in the
            [ClientQuery][google.cloud.universalledger.v1.ClientQuery].
            The signature is rejected if expiry time in the serialized
            [ClientQuery][google.cloud.universalledger.v1.ClientQuery]
            is missing, is in the past, or more than 5 minutes in the
            future.
        sender_signing_key_slot (google.cloud.universalledger_v1.types.KeySlot):
            Optional. The key slot of the sender used to
            sign the query request. Uses the primary slot of
            the sender account if not specified.
    """

    serialized_client_query: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )
    sender_signature: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )
    sender_signing_key_slot: common.KeySlot = proto.Field(
        proto.ENUM,
        number=3,
        enum=common.KeySlot,
    )


class ClientQuery(proto.Message):
    r"""Represents a query request from a client.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        account_query (google.cloud.universalledger_v1.types.AccountQuery):
            Optional. Query for the details of an
            account.

            This field is a member of `oneof`_ ``kind``.
        transaction_state_query (google.cloud.universalledger_v1.types.TransactionStateQuery):
            Optional. Query for the state of a
            transaction.

            This field is a member of `oneof`_ ``kind``.
        sender_id (str):
            Optional. The sender of the query request.
        expire_time (google.protobuf.timestamp_pb2.Timestamp):
            Optional. The time at which the query will expire. This
            helps to limit the exposure to replay attacks. This field is
            required if the
            [SignedQueryRequest][google.cloud.universalledger.v1.SignedQueryRequest]
            contains a signature and is optional otherwise. The
            expiration time must be in the future and at most 5 minutes
            from the current time, that is
            ``now <= expire_time <= now + 5 min``.
    """

    account_query: "AccountQuery" = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="kind",
        message="AccountQuery",
    )
    transaction_state_query: "TransactionStateQuery" = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="kind",
        message="TransactionStateQuery",
    )
    sender_id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    expire_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=2,
        message=timestamp_pb2.Timestamp,
    )


class AccountQuery(proto.Message):
    r"""A request to query information about an account.

    Attributes:
        account_id (str):
            Required. The ID of the account to get
            information about.
        round_id (int):
            Optional. The ID of the execution round
            (similar to block "height") at which to request
            data. The returned account information will be
            accurate for the world state at this execution
            round. If unspecified, uses the latest finalized
            round as known by the serving validator. The
            state at a given round ID is always consistent
            and canonical.
    """

    account_id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    round_id: int = proto.Field(
        proto.INT64,
        number=2,
    )


class TransactionStateQuery(proto.Message):
    r"""A request to query the state of a transaction.

    Attributes:
        transaction_digest_hex (str):
            Required. The transaction ID to get the state
            of.
    """

    transaction_digest_hex: str = proto.Field(
        proto.STRING,
        number=1,
    )


class TransactionState(proto.Message):
    r"""The state of a transaction.

    Attributes:
        transaction_attempts (MutableSequence[google.cloud.universalledger_v1.types.TransactionAttempt]):
            One entry per each known submission of the
            transaction to the validator handling the
            request.
    """

    transaction_attempts: MutableSequence["TransactionAttempt"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="TransactionAttempt",
    )


__all__ = tuple(sorted(__protobuf__.manifest))
