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

from google.ads.admanager_v1.types import pricing_rule_messages

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "GetPricingRuleRequest",
        "ListPricingRulesRequest",
        "ListPricingRulesResponse",
        "CreatePricingRuleRequest",
        "UpdatePricingRuleRequest",
        "BatchActivatePricingRulesRequest",
        "BatchActivatePricingRulesResponse",
        "BatchDeactivatePricingRulesRequest",
        "BatchDeactivatePricingRulesResponse",
        "BatchEnableTargetCpmPricingRulesRequest",
        "BatchEnableTargetCpmPricingRulesResponse",
    },
)


class GetPricingRuleRequest(proto.Message):
    r"""Request object for ``GetPricingRule`` method.

    Attributes:
        name (str):
            Required. The resource name of the PricingRule. Format:
            ``networks/{network_code}/pricingRules/{pricing_rule}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListPricingRulesRequest(proto.Message):
    r"""Request object for ``ListPricingRules`` method.

    Attributes:
        parent (str):
            Required. The parent, which owns this collection of
            PricingRules. Format: ``networks/{network_code}``
        page_size (int):
            Optional. The maximum number of ``PricingRules`` to return.
            The service may return fewer than this value. If
            unspecified, at most 50 ``PricingRules`` will be returned.
            The maximum value is 1000; values greater than 1000 will be
            coerced to 1000.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListPricingRules`` call. Provide this to retrieve the
            subsequent page.

            When paginating, all other parameters provided to
            ``ListPricingRules`` must match the call that provided the
            page token.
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

            - ``displayName``
            - ``name``
            - ``status``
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


class ListPricingRulesResponse(proto.Message):
    r"""Response object for ``ListPricingRulesRequest`` containing matching
    ``PricingRule`` objects.

    Attributes:
        pricing_rules (MutableSequence[google.ads.admanager_v1.types.PricingRule]):
            The ``PricingRule`` objects from the specified network.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
        total_size (int):
            Total number of ``PricingRule`` objects. If a filter was
            included in the request, this reflects the total number
            after the filtering is applied.
    """

    @property
    def raw_page(self):
        return self

    pricing_rules: MutableSequence[pricing_rule_messages.PricingRule] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=pricing_rule_messages.PricingRule,
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    total_size: int = proto.Field(
        proto.INT32,
        number=3,
    )


class CreatePricingRuleRequest(proto.Message):
    r"""Request object for ``CreatePricingRule`` method.

    Attributes:
        parent (str):
            Required. The parent resource where this ``PricingRule``
            will be created. Format: ``networks/{network_code}``
        pricing_rule (google.ads.admanager_v1.types.PricingRule):
            Required. The ``PricingRule`` to create.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    pricing_rule: pricing_rule_messages.PricingRule = proto.Field(
        proto.MESSAGE,
        number=2,
        message=pricing_rule_messages.PricingRule,
    )


class UpdatePricingRuleRequest(proto.Message):
    r"""Request object for ``UpdatePricingRule`` method.

    Attributes:
        pricing_rule (google.ads.admanager_v1.types.PricingRule):
            Required. The ``PricingRule`` to update.

            The ``PricingRule``'s ``name`` is used to identify the
            ``PricingRule`` to update.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. The list of fields to update.
    """

    pricing_rule: pricing_rule_messages.PricingRule = proto.Field(
        proto.MESSAGE,
        number=1,
        message=pricing_rule_messages.PricingRule,
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )


class BatchActivatePricingRulesRequest(proto.Message):
    r"""Request object for ``BatchActivatePricingRules`` method.

    Attributes:
        parent (str):
            Required. The parent, which owns this collection of
            PricingRules. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The resource names of the PricingRules to
            activate. Format:
            ``networks/{network_code}/pricingRules/{pricing_rule}``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchActivatePricingRulesResponse(proto.Message):
    r"""Response object for ``BatchActivatePricingRules`` method."""


class BatchDeactivatePricingRulesRequest(proto.Message):
    r"""Request object for ``BatchDeactivatePricingRules`` method.

    Attributes:
        parent (str):
            Required. The parent, which owns this collection of
            PricingRules. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The resource names of the PricingRules to
            deactivate. Format:
            ``networks/{network_code}/pricingRules/{pricing_rule}``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchDeactivatePricingRulesResponse(proto.Message):
    r"""Response object for ``BatchDeactivatePricingRules`` method."""


class BatchEnableTargetCpmPricingRulesRequest(proto.Message):
    r"""Request object for ``BatchEnableTargetCpmPricingRules`` method.

    Attributes:
        parent (str):
            Required. The parent, which owns this collection of
            PricingRules. Format: ``networks/{network_code}``
        names (MutableSequence[str]):
            Required. The resource names of the PricingRules to enable
            target CPM for. Format:
            ``networks/{network_code}/pricingRules/{pricing_rule}``
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    names: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class BatchEnableTargetCpmPricingRulesResponse(proto.Message):
    r"""Response object for ``BatchEnableTargetCpmPricingRules`` method."""


__all__ = tuple(sorted(__protobuf__.manifest))
