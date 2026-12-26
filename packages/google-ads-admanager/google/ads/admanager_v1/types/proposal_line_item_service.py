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
import proto  # type: ignore

from google.ads.admanager_v1.types import proposal_line_item_messages

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "GetProposalLineItemRequest",
        "ListProposalLineItemsRequest",
        "ListProposalLineItemsResponse",
        "CreateProposalLineItemRequest",
        "BatchCreateProposalLineItemsRequest",
        "BatchCreateProposalLineItemsResponse",
        "UpdateProposalLineItemRequest",
        "BatchUpdateProposalLineItemsRequest",
        "BatchUpdateProposalLineItemsResponse",
        "BatchArchiveProposalLineItemsRequest",
        "BatchArchiveProposalLineItemsResponse",
        "BatchUnarchiveProposalLineItemsRequest",
        "BatchUnarchiveProposalLineItemsResponse",
        "BatchReleaseProposalLineItemsRequest",
        "BatchReleaseProposalLineItemsResponse",
        "BatchPauseProposalLineItemsRequest",
        "BatchPauseProposalLineItemsResponse",
        "BatchResumeProposalLineItemsRequest",
        "BatchResumeProposalLineItemsResponse",
        "BatchReserveProposalLineItemsRequest",
        "BatchReserveProposalLineItemsResponse",
    },
)


class GetProposalLineItemRequest(proto.Message):
    r"""Request object for ``GetProposalLineItem`` method.

    Attributes:
        name (str):
            Required. The resource name of the ProposalLineItem. Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item_id}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListProposalLineItemsRequest(proto.Message):
    r"""Request object for ``ListProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent, which owns this collection of
            ProposalLineItems. Format: ``networks/{network_code}``
        page_size (int):
            Optional. The maximum number of ``ProposalLineItems`` to
            return. The service may return fewer than this value. If
            unspecified, at most 50 ``ProposalLineItems`` will be
            returned. The maximum value is 1000; values greater than
            1000 will be coerced to 1000.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListProposalLineItems`` call. Provide this to retrieve the
            subsequent page.

            When paginating, all other parameters provided to
            ``ListProposalLineItems`` must match the call that provided
            the page token.
        filter (str):
            Optional. Expression to filter the response. See syntax
            details at
            https://developers.google.com/ad-manager/api/beta/filters

            Syntax summary: double-quoted ``"..."`` (never ``'...'``)
            strings and RFC 3339 timestamps, full resource names on
            reference fields (for example,
            ``order = "networks/123/orders/456"``, not ``*Id`` or bare
            IDs), prefix or suffix ``*`` wildcards with ``=``
            (``displayName = "foo*"``), ``:`` for substring or
            repeated-field matching, unquoted enums and booleans,
            uppercase ``AND``/``OR``/``NOT``, and standalone
            ``IN(field, SET(v1, v2))`` (not ``field IN (...)``).

            **Filterable fields:**

            - ``archived``
            - ``costType``
            - ``displayName``
            - ``lineItem``
            - ``lineItemPriority``
            - ``notes``
            - ``proposal``
            - ``sold``
            - ``updateTime``
        order_by (str):
            Optional. Expression to specify sorting
            order. See syntax details at
            https://developers.google.com/ad-manager/api/beta/filters#order
        skip (int):
            Optional. Number of individual resources to
            skip while paginating.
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
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )
    skip: int = proto.Field(
        proto.INT32,
        number=6,
    )


class ListProposalLineItemsResponse(proto.Message):
    r"""Response object for ``ListProposalLineItemsRequest`` containing
    matching ``ProposalLineItem`` objects.

    Attributes:
        proposal_line_items (MutableSequence[google.ads.admanager_v1.types.ProposalLineItem]):
            The ``ProposalLineItem`` objects from the specified network.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
        total_size (int):
            Total number of ``ProposalLineItem`` objects. If a filter
            was included in the request, this reflects the total number
            after the filtering is applied.

            ``total_size`` won't be calculated in the response unless it
            has been included in a response field mask. The response
            field mask can be provided to the method by using the URL
            parameter ``$fields`` or ``fields``, or by using the
            HTTP/gRPC header ``X-Goog-FieldMask``.

            For more information, see
            https://developers.google.com/ad-manager/api/beta/field-masks
    """

    @property
    def raw_page(self):
        return self

    proposal_line_items: MutableSequence[
        proposal_line_item_messages.ProposalLineItem
    ] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=proposal_line_item_messages.ProposalLineItem,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    total_size: int = proto.Field(
        proto.INT32,
        number=3,
    )


class CreateProposalLineItemRequest(proto.Message):
    r"""Request object for ``CreateProposalLineItem`` method.

    Attributes:
        parent (str):
            Required. The parent resource where this
            ``ProposalLineItem`` will be created. Format:
            ``networks/{network_code}``
        proposal_line_item (google.ads.admanager_v1.types.ProposalLineItem):
            Required. The ``ProposalLineItem`` to create.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    proposal_line_item: proposal_line_item_messages.ProposalLineItem = proto.Field(
        proto.MESSAGE,
        number=2,
        message=proposal_line_item_messages.ProposalLineItem,
    )


class BatchCreateProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchCreateProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be created. Format: ``networks/{network_code}`` The
            parent field in the CreateProposalLineItemRequest must match
            this field.
        requests (MutableSequence[google.ads.admanager_v1.types.CreateProposalLineItemRequest]):
            Required. The ``ProposalLineItem`` objects to create. A
            maximum of 100 objects can be created in a batch.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    requests: MutableSequence["CreateProposalLineItemRequest"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="CreateProposalLineItemRequest",
    )


class BatchCreateProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchCreateProposalLineItems`` method.

    Attributes:
        proposal_line_items (MutableSequence[google.ads.admanager_v1.types.ProposalLineItem]):
            The ``ProposalLineItem`` objects created.
    """

    proposal_line_items: MutableSequence[
        proposal_line_item_messages.ProposalLineItem
    ] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=proposal_line_item_messages.ProposalLineItem,
    )


class UpdateProposalLineItemRequest(proto.Message):
    r"""Request object for ``UpdateProposalLineItem`` method.

    Attributes:
        proposal_line_item (google.ads.admanager_v1.types.ProposalLineItem):
            Required. The ``ProposalLineItem`` to update.

            The ``ProposalLineItem``'s ``name`` is used to identify the
            ``ProposalLineItem`` to update.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. The list of fields to update.
    """

    proposal_line_item: proposal_line_item_messages.ProposalLineItem = proto.Field(
        proto.MESSAGE,
        number=1,
        message=proposal_line_item_messages.ProposalLineItem,
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )


class BatchUpdateProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchUpdateProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be updated. Format: ``networks/{network_code}`` The
            parent field in the UpdateProposalLineItemRequest must match
            this field.
        requests (MutableSequence[google.ads.admanager_v1.types.UpdateProposalLineItemRequest]):
            Required. The ``ProposalLineItem`` objects to update. A
            maximum of 100 objects can be updated in a batch.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    requests: MutableSequence["UpdateProposalLineItemRequest"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="UpdateProposalLineItemRequest",
    )


class BatchUpdateProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchUpdateProposalLineItems`` method.

    Attributes:
        proposal_line_items (MutableSequence[google.ads.admanager_v1.types.ProposalLineItem]):
            The ``ProposalLineItem`` objects updated.
    """

    proposal_line_items: MutableSequence[
        proposal_line_item_messages.ProposalLineItem
    ] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=proposal_line_item_messages.ProposalLineItem,
    )


class BatchArchiveProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchArchiveProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be updated. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``ProposalLineItem`` objects to
            archive. Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item}``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchArchiveProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchArchiveProposalLineItems`` method."""


class BatchUnarchiveProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchUnarchiveProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be updated. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``ProposalLineItem`` objects to
            unarchive. Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item}``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchUnarchiveProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchUnarchiveProposalLineItems`` method."""


class BatchReleaseProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchReleaseProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be updated. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``ProposalLineItem`` objects to
            release. Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item}``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchReleaseProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchReleaseProposalLineItems`` method."""


class BatchPauseProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchPauseProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be updated. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``ProposalLineItem`` objects to
            pause. Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item}``
        reason (str):
            Required. The reason the deal was paused,
            communicated to the buyer.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )
    reason: str = proto.Field(
        proto.STRING,
        number=3,
    )


class BatchPauseProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchPauseProposalLineItems`` method."""


class BatchResumeProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchResumeProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be updated. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``ProposalLineItem`` objects to
            resume. Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item}``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchResumeProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchResumeProposalLineItems`` method."""


class BatchReserveProposalLineItemsRequest(proto.Message):
    r"""Request object for ``BatchReserveProposalLineItems`` method.

    Attributes:
        parent (str):
            Required. The parent resource where ``ProposalLineItems``
            will be updated. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The names of the ``ProposalLineItem`` objects to
            reserve. Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item}``
        allow_overbook (bool):
            Optional. Whether to allow overbooking when
            reserving inventory.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )
    allow_overbook: bool = proto.Field(
        proto.BOOL,
        number=3,
    )


class BatchReserveProposalLineItemsResponse(proto.Message):
    r"""Response object for ``BatchReserveProposalLineItems`` method."""


__all__ = tuple(sorted(__protobuf__.manifest))
