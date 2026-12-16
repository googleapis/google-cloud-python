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

import google.protobuf.duration_pb2 as duration_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import google.type.money_pb2 as money_pb2  # type: ignore
import proto  # type: ignore

from google.ads.admanager_v1.types import (
    advertiser_brand_selector,
    pricing_rule_cpm_threshold_type_enum,
    pricing_rule_enums,
    rule_status_enum,
    size,
)
from google.ads.admanager_v1.types import targeting as gaa_targeting

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "PricingRule",
        "PricingSubrule",
        "PricingRuleCandidateSelector",
        "PricingRuleCategorySelector",
        "PricingRuleCreativeFormatSelector",
        "PricingRuleDurationSelector",
        "PricingRuleSizeSelector",
        "PricingRuleSkippabilitySelector",
        "PricingRuleDemandSelector",
        "PricingRuleDemandChannelBidderSet",
    },
)


class PricingRule(proto.Message):
    r"""Rule that dictates price thresholds for segments of
    inventory.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the ``PricingRule``.
            Format:
            ``networks/{network_code}/pricingRules/{pricing_rule_id}``
        display_name (str):
            Required. User-specified display name of this
            PricingRule.

            This field is a member of `oneof`_ ``_display_name``.
        pricing_subrules (MutableSequence[google.ads.admanager_v1.types.PricingSubrule]):
            Required. Subrules that represent the
            creative-level targeting and price thresholds
            associated with this PricingRule.
        targeting (google.ads.admanager_v1.types.Targeting):
            Optional. Inventory targeted by this
            PricingRule.
        status (google.ads.admanager_v1.types.RuleStatusEnum.RuleStatus):
            Output only. Status of this PricingRule.

            This field is a member of `oneof`_ ``_status``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    pricing_subrules: MutableSequence["PricingSubrule"] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message="PricingSubrule",
    )
    targeting: gaa_targeting.Targeting = proto.Field(
        proto.MESSAGE,
        number=4,
        message=gaa_targeting.Targeting,
    )
    status: rule_status_enum.RuleStatusEnum.RuleStatus = proto.Field(
        proto.ENUM,
        number=5,
        optional=True,
        enum=rule_status_enum.RuleStatusEnum.RuleStatus,
    )


class PricingSubrule(proto.Message):
    r"""Subrule of a PricingRule that dictates price thresholds for
    given segments of the auction.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        cpm_threshold_type (google.ads.admanager_v1.types.PricingRuleCpmThresholdTypeEnum.PricingRuleCpmThresholdType):
            Required. Whether the threshold is floor,
            target, or optimized.

            This field is a member of `oneof`_ ``_cpm_threshold_type``.
        cpm_threshold (google.type.money_pb2.Money):
            Optional. Minimum CPM for this subrule.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The last modified time of the
            [cpmThreshold][google.ads.admanager.v1.PricingSubrule.cpm_threshold]
            or the
            [cpmThresholdType][google.ads.admanager.v1.PricingSubrule.cpm_threshold_type].
        id (int):
            Optional. Non-empty default. Unique
            identifier of the subrule. This field is
            assigned by Google when the subrule is created.
            Provide this ID when updating an existing
            subrule; omit it when adding a new subrule.

            This field is a member of `oneof`_ ``_id``.
        candidate_selector (google.ads.admanager_v1.types.PricingRuleCandidateSelector):
            Optional. Specification for verticals of the
            Auction the threshold applies to.
    """

    cpm_threshold_type: pricing_rule_cpm_threshold_type_enum.PricingRuleCpmThresholdTypeEnum.PricingRuleCpmThresholdType = proto.Field(
        proto.ENUM,
        number=1,
        optional=True,
        enum=pricing_rule_cpm_threshold_type_enum.PricingRuleCpmThresholdTypeEnum.PricingRuleCpmThresholdType,
    )
    cpm_threshold: money_pb2.Money = proto.Field(
        proto.MESSAGE,
        number=2,
        message=money_pb2.Money,
    )
    update_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=3,
        message=timestamp_pb2.Timestamp,
    )
    id: int = proto.Field(
        proto.INT64,
        number=4,
        optional=True,
    )
    candidate_selector: "PricingRuleCandidateSelector" = proto.Field(
        proto.MESSAGE,
        number=5,
        message="PricingRuleCandidateSelector",
    )


class PricingRuleCandidateSelector(proto.Message):
    r"""Selector for identifying candidate opportunities for pricing
    rules.

    Attributes:
        advertiser_brand_selectors (MutableSequence[google.ads.admanager_v1.types.AdvertiserBrandSelector]):
            Optional. Selects candidates for specific
            advertisers and their brands.
        category_selector (google.ads.admanager_v1.types.PricingRuleCategorySelector):
            Optional. Selects candidates for specific
            categories.
        creative_format_selector (google.ads.admanager_v1.types.PricingRuleCreativeFormatSelector):
            Optional. Selects candidates based on
            creative format.
        duration_selector (google.ads.admanager_v1.types.PricingRuleDurationSelector):
            Optional. Selects candidates based on the
            minimum duration.
        size_selector (google.ads.admanager_v1.types.PricingRuleSizeSelector):
            Optional. Selects candidates for specific ad
            sizes.
        skippability_selector (google.ads.admanager_v1.types.PricingRuleSkippabilitySelector):
            Optional. Selects candidates based on the
            skippability.
        demand_selector (google.ads.admanager_v1.types.PricingRuleDemandSelector):
            Optional. Selects candidates based on the
            demand source.
    """

    advertiser_brand_selectors: MutableSequence[
        advertiser_brand_selector.AdvertiserBrandSelector
    ] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=advertiser_brand_selector.AdvertiserBrandSelector,
    )
    category_selector: "PricingRuleCategorySelector" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="PricingRuleCategorySelector",
    )
    creative_format_selector: "PricingRuleCreativeFormatSelector" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="PricingRuleCreativeFormatSelector",
    )
    duration_selector: "PricingRuleDurationSelector" = proto.Field(
        proto.MESSAGE,
        number=4,
        message="PricingRuleDurationSelector",
    )
    size_selector: "PricingRuleSizeSelector" = proto.Field(
        proto.MESSAGE,
        number=5,
        message="PricingRuleSizeSelector",
    )
    skippability_selector: "PricingRuleSkippabilitySelector" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="PricingRuleSkippabilitySelector",
    )
    demand_selector: "PricingRuleDemandSelector" = proto.Field(
        proto.MESSAGE,
        number=7,
        message="PricingRuleDemandSelector",
    )


class PricingRuleCategorySelector(proto.Message):
    r"""Selector for category-based targeting.

    Attributes:
        sensitive_categories (MutableSequence[str]):
            Optional. The targeted sensitive categories. Format:
            ``networks/{network_code}/adCategories/{ad_category_id}``
        general_categories (MutableSequence[str]):
            Optional. The targeted general categories. Format:
            ``networks/{network_code}/adCategories/{ad_category_id}``
    """

    sensitive_categories: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=1,
    )
    general_categories: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class PricingRuleCreativeFormatSelector(proto.Message):
    r"""Selector for creative format targeting.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        creative_format (google.ads.admanager_v1.types.PricingRuleCreativeFormatEnum.PricingRuleCreativeFormat):
            Optional. The creative format to select.

            This field is a member of `oneof`_ ``_creative_format``.
    """

    creative_format: pricing_rule_enums.PricingRuleCreativeFormatEnum.PricingRuleCreativeFormat = proto.Field(
        proto.ENUM,
        number=1,
        optional=True,
        enum=pricing_rule_enums.PricingRuleCreativeFormatEnum.PricingRuleCreativeFormat,
    )


class PricingRuleDurationSelector(proto.Message):
    r"""Selector for video duration targeting.

    Attributes:
        minimum_duration (google.protobuf.duration_pb2.Duration):
            Optional. Minimum duration.
    """

    minimum_duration: duration_pb2.Duration = proto.Field(
        proto.MESSAGE,
        number=1,
        message=duration_pb2.Duration,
    )


class PricingRuleSizeSelector(proto.Message):
    r"""Selector for size-based targeting.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        sizes (MutableSequence[google.ads.admanager_v1.types.Size]):
            Optional. The sizes to select.
        targeted (bool):
            Optional. Whether this selector targets the
            listed sizes. If false, it targets all sizes
            except those listed.

            This field is a member of `oneof`_ ``_targeted``.
    """

    sizes: MutableSequence[size.Size] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=size.Size,
    )
    targeted: bool = proto.Field(
        proto.BOOL,
        number=2,
        optional=True,
    )


class PricingRuleSkippabilitySelector(proto.Message):
    r"""Selector for skippability targeting.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        skip_select_type (google.ads.admanager_v1.types.PricingRuleSkipSelectTypeEnum.PricingRuleSkipSelectType):
            Optional. The skippability type to select.

            This field is a member of `oneof`_ ``_skip_select_type``.
    """

    skip_select_type: pricing_rule_enums.PricingRuleSkipSelectTypeEnum.PricingRuleSkipSelectType = proto.Field(
        proto.ENUM,
        number=1,
        optional=True,
        enum=pricing_rule_enums.PricingRuleSkipSelectTypeEnum.PricingRuleSkipSelectType,
    )


class PricingRuleDemandSelector(proto.Message):
    r"""Selector for demand source targeting.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        google_demand_types (MutableSequence[google.ads.admanager_v1.types.PricingRuleGoogleDemandTypeEnum.PricingRuleGoogleDemandType]):
            Optional. Google demand types.
        authorized_buyers (google.ads.admanager_v1.types.PricingRuleDemandChannelBidderSet):
            Optional. Authorized Buyers.
        open_bidders (google.ads.admanager_v1.types.PricingRuleDemandChannelBidderSet):
            Optional. Open Bidders.
        sdk_bidders (google.ads.admanager_v1.types.PricingRuleDemandChannelBidderSet):
            Optional. SDK Bidders.
        header_bidding_bidders (google.ads.admanager_v1.types.PricingRuleDemandChannelBidderSet):
            Optional. Header Bidding Trafficking bidders.
        remnant_line_items_selected (bool):
            Optional. Whether remnant line items are
            selected.

            This field is a member of `oneof`_ ``_remnant_line_items_selected``.
    """

    google_demand_types: MutableSequence[
        pricing_rule_enums.PricingRuleGoogleDemandTypeEnum.PricingRuleGoogleDemandType
    ] = proto.RepeatedField(
        proto.ENUM,
        number=1,
        enum=pricing_rule_enums.PricingRuleGoogleDemandTypeEnum.PricingRuleGoogleDemandType,
    )
    authorized_buyers: "PricingRuleDemandChannelBidderSet" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="PricingRuleDemandChannelBidderSet",
    )
    open_bidders: "PricingRuleDemandChannelBidderSet" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="PricingRuleDemandChannelBidderSet",
    )
    sdk_bidders: "PricingRuleDemandChannelBidderSet" = proto.Field(
        proto.MESSAGE,
        number=4,
        message="PricingRuleDemandChannelBidderSet",
    )
    header_bidding_bidders: "PricingRuleDemandChannelBidderSet" = proto.Field(
        proto.MESSAGE,
        number=5,
        message="PricingRuleDemandChannelBidderSet",
    )
    remnant_line_items_selected: bool = proto.Field(
        proto.BOOL,
        number=6,
        optional=True,
    )


class PricingRuleDemandChannelBidderSet(proto.Message):
    r"""Set of bidders for a demand channel.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        all_selected (bool):
            Optional. Whether all bidders are selected.

            This field is a member of `oneof`_ ``_all_selected``.
        bidders (MutableSequence[str]):
            Optional. Unordered list. Bidders. Format:
            ``networks/{network_code}/bidders/{bidder_id}``
    """

    all_selected: bool = proto.Field(
        proto.BOOL,
        number=1,
        optional=True,
    )
    bidders: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
