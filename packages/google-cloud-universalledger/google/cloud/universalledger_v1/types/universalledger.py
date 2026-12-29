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

from google.cloud.universalledger_v1.types import query, types

__protobuf__ = proto.module(
    package="google.cloud.universalledger.v1",
    manifest={
        "Endpoint",
        "ListEndpointsRequest",
        "ListEndpointsResponse",
        "GetEndpointRequest",
        "QueryAccountRequest",
        "QueryAccountResponse",
        "SubmitTransactionRequest",
        "SubmitTransactionResponse",
        "SubmitOperationalTransactionRequest",
        "SubmitOperationalTransactionResponse",
        "QueryTransactionStateRequest",
        "QueryTransactionStateResponse",
        "QueryDataRequest",
        "QueryDataResponse",
    },
)


class Endpoint(proto.Message):
    r"""Represents a Universal Ledger endpoint.

    Attributes:
        name (str):
            Identifier. The resource name of the endpoint. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListEndpointsRequest(proto.Message):
    r"""Request message for ListEndpoints.

    Attributes:
        parent (str):
            Required. The parent, which owns this collection of
            endpoints. Format:
            ``projects/{project}/locations/{location}``
        page_size (int):
            Optional. The maximum number of endpoints to
            return. The service may return fewer than this
            value. If unspecified, at most 50 endpoints will
            be returned. The maximum value is 1000; values
            above 1000 will be coerced to 1000.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListEndpoints`` call. Provide this to retrieve the
            subsequent page.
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


class ListEndpointsResponse(proto.Message):
    r"""Response message for ListEndpoints.

    Attributes:
        endpoints (MutableSequence[google.cloud.universalledger_v1.types.Endpoint]):
            The endpoints for the given project and
            location.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
    """

    @property
    def raw_page(self):
        return self

    endpoints: MutableSequence["Endpoint"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="Endpoint",
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class GetEndpointRequest(proto.Message):
    r"""Request message for GetEndpoint.

    Attributes:
        name (str):
            Required. The name of the endpoint to retrieve. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class QueryAccountRequest(proto.Message):
    r"""Request message for QueryAccount.

    Attributes:
        endpoint (str):
            Required. The endpoint to serve the request. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
            The location is a region.
        account_id (str):
            Required. The account ID to get information
            about. The value is limited to 60 characters.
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

    endpoint: str = proto.Field(
        proto.STRING,
        number=1,
    )
    account_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    round_id: int = proto.Field(
        proto.INT64,
        number=3,
    )


class QueryAccountResponse(proto.Message):
    r"""Response message for QueryAccount.

    Attributes:
        account (google.cloud.universalledger_v1.types.Account):
            The account information, along with the
            height at which it was obtained.
    """

    account: query.Account = proto.Field(
        proto.MESSAGE,
        number=1,
        message=query.Account,
    )


class SubmitTransactionRequest(proto.Message):
    r"""Request message for SubmitTransaction.

    Attributes:
        endpoint (str):
            Required. The endpoint to submit the transaction to. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
            The location is a region.
        serialized_signed_transaction (bytes):
            Required. A protobuf serialized
            [SignedTransaction][google.cloud.universalledger.v1.SignedTransaction]
            to submit to the ledger. Using a serialized format ensures
            that all validators compute the same transaction ID as the
            SHA-256 digest of the serialized bytes.
    """

    endpoint: str = proto.Field(
        proto.STRING,
        number=1,
    )
    serialized_signed_transaction: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )


class SubmitTransactionResponse(proto.Message):
    r"""Response message for SubmitTransaction.

    Attributes:
        transaction_digest_hex (str):
            Identifier that uniquely represents the submitted
            transaction. It is the hexadecimal representation of the
            SHA-256 digest of the ``serialized_signed_transaction``.
            This transaction ID is provided so that a client can track
            the transaction without needing to implement the hashing
            logic itself. The identifier can be directly used in
            subsequent API calls, for example to query the transaction
            state.
    """

    transaction_digest_hex: str = proto.Field(
        proto.STRING,
        number=1,
    )


class SubmitOperationalTransactionRequest(proto.Message):
    r"""Request message for SubmitOperationalTransaction.

    Attributes:
        endpoint (str):
            Required. The endpoint to serve the request. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
            The location is a region.
        serialized_signed_operational_transaction (bytes):
            Required. A protobuf serialized
            [SignedTransaction][google.cloud.universalledger.v1.SignedTransaction]
            to submit to the ledger. The enclosed client transaction
            must be an operational transaction, and the sender must be
            the platform operator. Using a serialized format ensures
            that all validators compute the same transaction ID as the
            SHA-256 digest of the serialized bytes.
    """

    endpoint: str = proto.Field(
        proto.STRING,
        number=1,
    )
    serialized_signed_operational_transaction: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )


class SubmitOperationalTransactionResponse(proto.Message):
    r"""Response message for SubmitOperationalTransaction.

    Attributes:
        transaction_digest_hex (str):
            Identifier that uniquely represents the submitted
            operational transaction. It is the hexadecimal
            representation of the SHA-256 digest of the
            ``serialized_signed_operational_transaction``. This
            transaction ID is provided so that a client can track the
            transaction without needing to implement the hashing logic
            itself. The identifier can be directly used in subsequent
            API calls, for example to query the transaction state.
    """

    transaction_digest_hex: str = proto.Field(
        proto.STRING,
        number=1,
    )


class QueryTransactionStateRequest(proto.Message):
    r"""Request message for QueryTransactionState.

    Attributes:
        endpoint (str):
            Required. The endpoint to serve the request. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
            The location is a region.
        transaction_digest_hex (str):
            Required. The transaction ID to get the state
            of.
    """

    endpoint: str = proto.Field(
        proto.STRING,
        number=1,
    )
    transaction_digest_hex: str = proto.Field(
        proto.STRING,
        number=2,
    )


class QueryTransactionStateResponse(proto.Message):
    r"""Response message for QueryTransactionState.

    Attributes:
        transaction_attempts (MutableSequence[google.cloud.universalledger_v1.types.TransactionAttempt]):
            One entry per each known submission of the
            transaction to the validator handling the
            request.
    """

    transaction_attempts: MutableSequence[types.TransactionAttempt] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=types.TransactionAttempt,
        )
    )


class QueryDataRequest(proto.Message):
    r"""Request message for QueryData.

    Attributes:
        endpoint (str):
            Required. The endpoint to serve the request. Format:
            ``projects/{project}/locations/{location}/endpoints/{endpoint}``
            The location is a region.
        serialized_signed_query_request (bytes):
            Required. A protobuf serialized
            [SignedQueryRequest][google.cloud.universalledger.v1.SignedQueryRequest]
            to query the Universal Ledger network.
    """

    endpoint: str = proto.Field(
        proto.STRING,
        number=1,
    )
    serialized_signed_query_request: bytes = proto.Field(
        proto.BYTES,
        number=2,
    )


class QueryDataResponse(proto.Message):
    r"""Response message for QueryData.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        account (google.cloud.universalledger_v1.types.Account):
            The account information, if the query was for
            an account.

            This field is a member of `oneof`_ ``kind``.
        transaction_state (google.cloud.universalledger_v1.types.TransactionState):
            The state of a transaction, if the query was
            for a transaction.

            This field is a member of `oneof`_ ``kind``.
        redacted_fields (MutableSequence[google.cloud.universalledger_v1.types.RedactedField]):
            Indicates which fields have been redacted
            from the response due to permission
            restrictions.
    """

    account: query.Account = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="kind",
        message=query.Account,
    )
    transaction_state: types.TransactionState = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="kind",
        message=types.TransactionState,
    )
    redacted_fields: MutableSequence[query.RedactedField] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message=query.RedactedField,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
