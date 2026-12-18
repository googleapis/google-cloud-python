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
    applied_label,
    creative_placeholder,
    custom_field_value,
    deal_buyer_permission_type_enum,
    delivery_enums,
    environment_type_enum,
    frequency_cap,
    line_item_allowed_format_enum,
    line_item_enums,
    programmatic_creative_source_enum,
    proposal_line_item_enums,
    proposal_negotiation_role_enum,
    skippable_ad_type_enum,
)
from google.ads.admanager_v1.types import delivery_indicator as gaa_delivery_indicator
from google.ads.admanager_v1.types import goal as gaa_goal
from google.ads.admanager_v1.types import grp_settings as gaa_grp_settings
from google.ads.admanager_v1.types import targeting as gaa_targeting
from google.ads.admanager_v1.types import (
    third_party_measurement_settings as gaa_third_party_measurement_settings,
)

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "ProposalLineItem",
        "ProposalLineItemStats",
        "ProposalLineItemMakegoodInfo",
    },
)


class ProposalLineItem(proto.Message):
    r"""A ProposalLineItem is added to a programmatic Proposal and is
    similar to a delivery LineItem. It contains delivery details
    including information like impression goal or quantity, start
    and end times, and targeting.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the ``ProposalLineItem``.

            Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item_id}``
        proposal (str):
            Required. Immutable. The resource name of the Proposal to
            which the ProposalLineItem belongs.

            Format: ``networks/{network_code}/proposals/{proposal_id}``

            This field is a member of `oneof`_ ``_proposal``.
        display_name (str):
            Required. The display name of the
            ProposalLineItem which should be unique under
            the same Proposal. This attribute has a maximum
            length of 255 characters.

            This field is a member of `oneof`_ ``_display_name``.
        start_time (google.protobuf.timestamp_pb2.Timestamp):
            Required. The time at which the LineItem
            associated with the ProposalLineItem is enabled
            to begin serving. This attribute becomes
            readonly once the ProposalLineItem has started
            delivering.

            This field is a member of `oneof`_ ``_start_time``.
        end_time (google.protobuf.timestamp_pb2.Timestamp):
            Optional. The time at which the LineItem
            associated with the ProposalLineItem stops
            serving.

            This field is a member of `oneof`_ ``_end_time``.
        notes (str):
            Optional. Provides any additional notes that
            may annotate the ProposalLineItem.

            This field is a member of `oneof`_ ``_notes``.
        archived (bool):
            Output only. The archival status of the
            ProposalLineItem.

            This field is a member of `oneof`_ ``_archived``.
        goal (google.ads.admanager_v1.types.Goal):
            Optional. The goal (i.e. contracted quantity, quantity, or
            limit) that this ProposalLineItem is associated with which
            is used in its pacing and budgeting.
            [units][google.ads.admanager.v1.Goal.units] must be greater
            than 0 when the ProposalLineItem turns into a LineItem,
            [goalType][google.ads.admanager.v1.Goal.goal_type] and
            [unitType][google.ads.admanager.v1.Goal.unit_type] are
            readonly and inferred from the reservation type. For a
            [LineItemTypeEnum.LineItemType.PREFERRED_DEAL][google.ads.admanager.v1.LineItemTypeEnum.LineItemType.PREFERRED_DEAL]
            the goal type can only be
            [GoalTypeEnum.GoalType.NONE][google.ads.admanager.v1.GoalTypeEnum.GoalType.NONE].

            This field is a member of `oneof`_ ``_goal``.
        secondary_goals (MutableSequence[google.ads.admanager_v1.types.Goal]):
            Optional. The secondary goals that this ProposalLineItem is
            associated with. For a
            [LineItemTypeEnum.LineItemType.SPONSORSHIP][google.ads.admanager.v1.LineItemTypeEnum.LineItemType.SPONSORSHIP]
            ProposalLineItem with a cost type of
            [CPM][google.ads.admanager.v1.LineItemCostTypeEnum.LineItemCostType.CPM],
            this field will have one goal which describes the
            impressions cap. For other cases this field will be empty.
        contracted_units_bought (int):
            Optional. The contracted number of daily minimum impressions
            used for
            [LineItemTypeEnum.LineItemType.SPONSORSHIP][google.ads.admanager.v1.LineItemTypeEnum.LineItemType.SPONSORSHIP]
            ProposalLineItem deals with a cost type of
            [CPD][google.ads.admanager.v1.LineItemCostTypeEnum.LineItemCostType.CPD].
            This does not impact ad-serving and is for reporting
            purposes only.

            This field is a member of `oneof`_ ``_contracted_units_bought``.
        delivery_rate_type (google.ads.admanager_v1.types.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType):
            Optional. The strategy for delivering ads over the course of
            the ProposalLineItem's duration. For a
            [LineItemTypeEnum.LineItemType.PREFERRED_DEAL][google.ads.admanager.v1.LineItemTypeEnum.LineItemType.PREFERRED_DEAL]
            the value can only be
            [LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.FRONTLOADED][google.ads.admanager.v1.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType.FRONTLOADED].

            This field is a member of `oneof`_ ``_delivery_rate_type``.
        roadblocking_type (google.ads.admanager_v1.types.RoadblockingTypeEnum.RoadblockingType):
            Optional. The strategy for serving
            roadblocked creatives, i.e. instances where
            multiple creatives must be served together on a
            single web page.

            This field is a member of `oneof`_ ``_roadblocking_type``.
        buyer_permission_type (google.ads.admanager_v1.types.DealBuyerPermissionTypeEnum.DealBuyerPermissionType):
            Required. The options for allowing buyers to transact on the deal.
            ------------------------------------------------------------------

            [DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY][google.ads.admanager.v1.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.NEGOTIATOR_ONLY] means that only the buyer listed on the deal can bid on the deal.
            ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

            [DealBuyerPermissionTypeEnum.DealBuyerPermissionType.BIDDER][google.ads.admanager.v1.DealBuyerPermissionTypeEnum.DealBuyerPermissionType.BIDDER]
            means that all buyers under the listed buyer's bidder can
            bid on the deal.

            This field is a member of `oneof`_ ``_buyer_permission_type``.
        companion_delivery_option (google.ads.admanager_v1.types.CompanionDeliveryOptionEnum.CompanionDeliveryOption):
            Optional. The delivery option for companions. This is only
            valid if the
            [roadblockingType][google.ads.admanager.v1.ProposalLineItem.roadblocking_type]
            is
            [CREATIVE_SET][google.ads.admanager.v1.RoadblockingTypeEnum.RoadblockingType.CREATIVE_SET].
            The default value for roadblocking creatives is
            [CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL][google.ads.admanager.v1.CompanionDeliveryOptionEnum.CompanionDeliveryOption.OPTIONAL].

            This field is a member of `oneof`_ ``_companion_delivery_option``.
        max_video_creative_duration (google.protobuf.duration_pb2.Duration):
            Optional. The max duration of a video creative associated
            with this ProposalLineItem. This attribute is only
            meaningful if the
            [environmentType][google.ads.admanager.v1.ProposalLineItem.environment_type]
            is
            [VIDEO_PLAYER][google.ads.admanager.v1.EnvironmentTypeEnum.EnvironmentType.VIDEO_PLAYER].

            This field is a member of `oneof`_ ``_max_video_creative_duration``.
        skippable_ad_type (google.ads.admanager_v1.types.SkippableAdTypeEnum.SkippableAdType):
            Optional. The ProposalLineItem's creatives' skippability. It
            defaults to
            [SkippableAdTypeEnum.SkippableAdType.DISABLED][google.ads.admanager.v1.SkippableAdTypeEnum.SkippableAdType.DISABLED]
            and is only applicable when the
            [environmentType][google.ads.admanager.v1.ProposalLineItem.environment_type]
            is
            [VIDEO_PLAYER][google.ads.admanager.v1.EnvironmentTypeEnum.EnvironmentType.VIDEO_PLAYER].

            This field is a member of `oneof`_ ``_skippable_ad_type``.
        frequency_caps (MutableSequence[google.ads.admanager_v1.types.FrequencyCap]):
            Optional. The set of
            [FrequencyCaps][google.ads.admanager.v1.FrequencyCap] for
            this ProposalLineItem.
        line_item (str):
            Output only. The resource name of corresponding LineItem.
            This will be unset if the Proposal has not been finalized.

            Format: ``networks/{network_code}/lineItems/{line_item_id}``

            This field is a member of `oneof`_ ``_line_item``.
        line_item_type (google.ads.admanager_v1.types.LineItemTypeEnum.LineItemType):
            Required. The corresponding LineItemType of the ProposalLineItem. The supported values are:
            -------------------------------------------------------------------------------------------

            [LineItemTypeEnum.LineItemType.SPONSORSHIP][google.ads.admanager.v1.LineItemTypeEnum.LineItemType.SPONSORSHIP]
            --------------------------------------------------------------------------------------------------------------

            [LineItemTypeEnum.LineItemType.STANDARD][google.ads.admanager.v1.LineItemTypeEnum.LineItemType.STANDARD]
            --------------------------------------------------------------------------------------------------------

            [LineItemTypeEnum.LineItemType.PREFERRED_DEAL][google.ads.admanager.v1.LineItemTypeEnum.LineItemType.PREFERRED_DEAL]

            This field is a member of `oneof`_ ``_line_item_type``.
        line_item_priority (int):
            Output only. The priority for the
            corresponding LineItem of the ProposalLineItem.
            Defaults to the default priority of the LineItem
            type.

            This field is a member of `oneof`_ ``_line_item_priority``.
        cost_type (google.ads.admanager_v1.types.LineItemCostTypeEnum.LineItemCostType):
            Required. The method used for billing the
            ProposalLineItem.

            This field is a member of `oneof`_ ``_cost_type``.
        creative_placeholders (MutableSequence[google.ads.admanager_v1.types.CreativePlaceholder]):
            Required. Details about the creatives that
            are expected to serve through the
            ProposalLineItem.
        targeting (google.ads.admanager_v1.types.Targeting):
            Optional. [Targeting][google.ads.admanager.v1.Targeting] for
            the ProposalLineItem.

            This field is a member of `oneof`_ ``_targeting``.
        custom_field_values (MutableSequence[google.ads.admanager_v1.types.CustomFieldValue]):
            Optional. The values of the custom fields
            associated with the ProposalLineItem.
        applied_labels (MutableSequence[google.ads.admanager_v1.types.AppliedLabel]):
            Optional. The set of labels applied directly
            to the ProposalLineItem.
        effective_applied_labels (MutableSequence[google.ads.admanager_v1.types.AppliedLabel]):
            Output only. The set of labels applied
            directly to the proposal as well as inherited
            ones. If a label has been negated only the
            negated label is returned.
        enabled_for_same_advertiser_exception (bool):
            Optional. Non-empty default. If a LineItem
            has a series of competitive exclusions on it, it
            could be blocked from serving with LineItems
            from the same advertiser. Setting this to true
            will allow LineItems from the same advertiser to
            serve regardless of the other competitive
            exclusion labels being applied. This attribute
            defaults to false.

            This field is a member of `oneof`_ ``_enabled_for_same_advertiser_exception``.
        sold (bool):
            Output only. Whether this ProposalLineItem
            has been sold.

            This field is a member of `oneof`_ ``_sold``.
        net_rate (google.type.money_pb2.Money):
            Optional. The rate per unit (for example, impression or
            click). The value supports precision up to four decimal
            places. When represented as the standard Money type, the
            [google.type.Money.nanos][google.type.Money.nanos] must be a
            multiple of 100,000. For example, a rate of 123.4567 units
            of a currency would have
            [google.type.Money.units][google.type.Money.units] as 123
            and [google.type.Money.nanos][google.type.Money.nanos] as
            456,700,000.

            This field is a member of `oneof`_ ``_net_rate``.
        delivery_indicator (google.ads.admanager_v1.types.DeliveryIndicator):
            Output only. Indicates how well the
            corresponding LineItem generated from this
            ProposalLineItem has been performing. This will
            be unset if the delivery indicator information
            is not available due to one of the following
            reasons:

            - The ProposalLineItem is not finalized.
            - The LineItem is not delivering
            - The LineItem has an unlimited goal or cap
            - The LineItem has a percentage based goal or
              cap.

            This field is a member of `oneof`_ ``_delivery_indicator``.
        stats (google.ads.admanager_v1.types.ProposalLineItemStats):
            Output only. Trafficking statistics for the
            ProposalLineItem.

            This field is a member of `oneof`_ ``_stats``.
        computed_status (google.ads.admanager_v1.types.LineItemComputedStatusEnum.LineItemComputedStatus):
            Output only. The status of the LineItem
            generated from this ProposalLineItem. This will
            be unset if the ProposalLineItem is not
            finalized.

            This field is a member of `oneof`_ ``_computed_status``.
        reservation_status (google.ads.admanager_v1.types.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus):
            Output only. The reservation status of the
            ProposalLineItem.

            This field is a member of `oneof`_ ``_reservation_status``.
        last_reservation_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The last time when the
            ProposalLineItem reserved inventory.

            This field is a member of `oneof`_ ``_last_reservation_time``.
        environment_type (google.ads.admanager_v1.types.EnvironmentTypeEnum.EnvironmentType):
            Optional. Non-empty default. The environment that the
            ProposalLineItem is targeting. The default value is
            [EnvironmentTypeEnum.EnvironmentType.BROWSER][google.ads.admanager.v1.EnvironmentTypeEnum.EnvironmentType.BROWSER].
            If this value is
            [EnvironmentTypeEnum.EnvironmentType.VIDEO_PLAYER][google.ads.admanager.v1.EnvironmentTypeEnum.EnvironmentType.VIDEO_PLAYER],
            then this ProposalLineItem can only target
            [AdUnits][google.ads.admanager.v1.AdUnit] that have sizes
            with
            [AdUnitSize.environmentType][google.ads.admanager.v1.AdUnitSize.environment_type]
            also set to
            [EnvironmentTypeEnum.EnvironmentType.VIDEO_PLAYER][google.ads.admanager.v1.EnvironmentTypeEnum.EnvironmentType.VIDEO_PLAYER].

            This field is a member of `oneof`_ ``_environment_type``.
        allowed_formats (MutableSequence[google.ads.admanager_v1.types.LineItemAllowedFormatEnum.LineItemAllowedFormat]):
            Optional. The set of allowed formats for this
            ProposalLineItem. If empty, all formats are
            allowed. This property only applies to video
            ProposalLineItems.
        additional_terms (str):
            Optional. Additional terms shown to the buyer
            in Marketplace.

            This field is a member of `oneof`_ ``_additional_terms``.
        programmatic_creative_source (google.ads.admanager_v1.types.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource):
            Optional. Non-empty default.
            [ProgrammaticCreativeSource][google.ads.admanager.v1.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource]
            of the ProposalLineItem.

            This field is a member of `oneof`_ ``_programmatic_creative_source``.
        grp_settings (google.ads.admanager_v1.types.GrpSettings):
            Optional. GRP information for the
            ProposalLineItem.

            This field is a member of `oneof`_ ``_grp_settings``.
        estimated_minimum_impressions (int):
            Optional. The estimated minimum impressions
            that should be delivered for the current
            ProposalLineItem.

            This field is a member of `oneof`_ ``_estimated_minimum_impressions``.
        third_party_measurement_settings (google.ads.admanager_v1.types.ThirdPartyMeasurementSettings):
            Optional. Third party measurement settings
            for cross-sell partners

            This field is a member of `oneof`_ ``_third_party_measurement_settings``.
        makegood_info (google.ads.admanager_v1.types.ProposalLineItemMakegoodInfo):
            Optional. Makegood info for this ProposalLineItem. Unset if
            this ProposalLineItem is not a makegood. Only the ``reason``
            of an existing makegood can be updated.

            This field is a member of `oneof`_ ``_makegood_info``.
        pause_role (google.ads.admanager_v1.types.ProposalNegotiationRoleEnum.ProposalNegotiationRole):
            Output only. The NegotiationRole that paused the
            ProposalLineItem, i.e.
            [ProposalNegotiationRoleEnum.ProposalNegotiationRole.SELLER][google.ads.admanager.v1.ProposalNegotiationRoleEnum.ProposalNegotiationRole.SELLER]
            or
            [ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER][google.ads.admanager.v1.ProposalNegotiationRoleEnum.ProposalNegotiationRole.BUYER],
            or unset when the proposal is not paused.

            This field is a member of `oneof`_ ``_pause_role``.
        pause_reason (str):
            Output only. The reason for pausing the ProposalLineItem
            provided by the
            [pauseRole][google.ads.admanager.v1.ProposalLineItem.pause_role].
            It is unset when the ProposalLineItem is not paused.

            This field is a member of `oneof`_ ``_pause_reason``.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time this ProposalLineItem
            was last modified.

            This field is a member of `oneof`_ ``_update_time``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    proposal: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    start_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=4,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    end_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=5,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    notes: str = proto.Field(
        proto.STRING,
        number=7,
        optional=True,
    )
    archived: bool = proto.Field(
        proto.BOOL,
        number=8,
        optional=True,
    )
    goal: gaa_goal.Goal = proto.Field(
        proto.MESSAGE,
        number=9,
        optional=True,
        message=gaa_goal.Goal,
    )
    secondary_goals: MutableSequence[gaa_goal.Goal] = proto.RepeatedField(
        proto.MESSAGE,
        number=10,
        message=gaa_goal.Goal,
    )
    contracted_units_bought: int = proto.Field(
        proto.INT64,
        number=11,
        optional=True,
    )
    delivery_rate_type: delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType = proto.Field(
        proto.ENUM,
        number=12,
        optional=True,
        enum=delivery_enums.LineItemDeliveryRateTypeEnum.LineItemDeliveryRateType,
    )
    roadblocking_type: delivery_enums.RoadblockingTypeEnum.RoadblockingType = (
        proto.Field(
            proto.ENUM,
            number=13,
            optional=True,
            enum=delivery_enums.RoadblockingTypeEnum.RoadblockingType,
        )
    )
    buyer_permission_type: deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType = proto.Field(
        proto.ENUM,
        number=14,
        optional=True,
        enum=deal_buyer_permission_type_enum.DealBuyerPermissionTypeEnum.DealBuyerPermissionType,
    )
    companion_delivery_option: delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption = proto.Field(
        proto.ENUM,
        number=15,
        optional=True,
        enum=delivery_enums.CompanionDeliveryOptionEnum.CompanionDeliveryOption,
    )
    max_video_creative_duration: duration_pb2.Duration = proto.Field(
        proto.MESSAGE,
        number=17,
        optional=True,
        message=duration_pb2.Duration,
    )
    skippable_ad_type: skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType = (
        proto.Field(
            proto.ENUM,
            number=18,
            optional=True,
            enum=skippable_ad_type_enum.SkippableAdTypeEnum.SkippableAdType,
        )
    )
    frequency_caps: MutableSequence[frequency_cap.FrequencyCap] = proto.RepeatedField(
        proto.MESSAGE,
        number=20,
        message=frequency_cap.FrequencyCap,
    )
    line_item: str = proto.Field(
        proto.STRING,
        number=21,
        optional=True,
    )
    line_item_type: line_item_enums.LineItemTypeEnum.LineItemType = proto.Field(
        proto.ENUM,
        number=23,
        optional=True,
        enum=line_item_enums.LineItemTypeEnum.LineItemType,
    )
    line_item_priority: int = proto.Field(
        proto.INT32,
        number=24,
        optional=True,
    )
    cost_type: line_item_enums.LineItemCostTypeEnum.LineItemCostType = proto.Field(
        proto.ENUM,
        number=25,
        optional=True,
        enum=line_item_enums.LineItemCostTypeEnum.LineItemCostType,
    )
    creative_placeholders: MutableSequence[creative_placeholder.CreativePlaceholder] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=26,
            message=creative_placeholder.CreativePlaceholder,
        )
    )
    targeting: gaa_targeting.Targeting = proto.Field(
        proto.MESSAGE,
        number=27,
        optional=True,
        message=gaa_targeting.Targeting,
    )
    custom_field_values: MutableSequence[custom_field_value.CustomFieldValue] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=28,
            message=custom_field_value.CustomFieldValue,
        )
    )
    applied_labels: MutableSequence[applied_label.AppliedLabel] = proto.RepeatedField(
        proto.MESSAGE,
        number=29,
        message=applied_label.AppliedLabel,
    )
    effective_applied_labels: MutableSequence[applied_label.AppliedLabel] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=30,
            message=applied_label.AppliedLabel,
        )
    )
    enabled_for_same_advertiser_exception: bool = proto.Field(
        proto.BOOL,
        number=31,
        optional=True,
    )
    sold: bool = proto.Field(
        proto.BOOL,
        number=39,
        optional=True,
    )
    net_rate: money_pb2.Money = proto.Field(
        proto.MESSAGE,
        number=41,
        optional=True,
        message=money_pb2.Money,
    )
    delivery_indicator: gaa_delivery_indicator.DeliveryIndicator = proto.Field(
        proto.MESSAGE,
        number=44,
        optional=True,
        message=gaa_delivery_indicator.DeliveryIndicator,
    )
    stats: "ProposalLineItemStats" = proto.Field(
        proto.MESSAGE,
        number=45,
        optional=True,
        message="ProposalLineItemStats",
    )
    computed_status: line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus = proto.Field(
        proto.ENUM,
        number=46,
        optional=True,
        enum=line_item_enums.LineItemComputedStatusEnum.LineItemComputedStatus,
    )
    reservation_status: proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus = proto.Field(
        proto.ENUM,
        number=49,
        optional=True,
        enum=proposal_line_item_enums.ProposalLineItemReservationStatusEnum.ProposalLineItemReservationStatus,
    )
    last_reservation_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=50,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    environment_type: environment_type_enum.EnvironmentTypeEnum.EnvironmentType = (
        proto.Field(
            proto.ENUM,
            number=51,
            optional=True,
            enum=environment_type_enum.EnvironmentTypeEnum.EnvironmentType,
        )
    )
    allowed_formats: MutableSequence[
        line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat
    ] = proto.RepeatedField(
        proto.ENUM,
        number=52,
        enum=line_item_allowed_format_enum.LineItemAllowedFormatEnum.LineItemAllowedFormat,
    )
    additional_terms: str = proto.Field(
        proto.STRING,
        number=58,
        optional=True,
    )
    programmatic_creative_source: programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource = proto.Field(
        proto.ENUM,
        number=59,
        optional=True,
        enum=programmatic_creative_source_enum.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource,
    )
    grp_settings: gaa_grp_settings.GrpSettings = proto.Field(
        proto.MESSAGE,
        number=60,
        optional=True,
        message=gaa_grp_settings.GrpSettings,
    )
    estimated_minimum_impressions: int = proto.Field(
        proto.INT64,
        number=61,
        optional=True,
    )
    third_party_measurement_settings: gaa_third_party_measurement_settings.ThirdPartyMeasurementSettings = proto.Field(
        proto.MESSAGE,
        number=62,
        optional=True,
        message=gaa_third_party_measurement_settings.ThirdPartyMeasurementSettings,
    )
    makegood_info: "ProposalLineItemMakegoodInfo" = proto.Field(
        proto.MESSAGE,
        number=63,
        optional=True,
        message="ProposalLineItemMakegoodInfo",
    )
    pause_role: proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole = proto.Field(
        proto.ENUM,
        number=66,
        optional=True,
        enum=proposal_negotiation_role_enum.ProposalNegotiationRoleEnum.ProposalNegotiationRole,
    )
    pause_reason: str = proto.Field(
        proto.STRING,
        number=67,
        optional=True,
    )
    update_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=74,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )


class ProposalLineItemStats(proto.Message):
    r"""Stats for a ProposalLineItem.

    Attributes:
        last_seven_day_impressions (MutableSequence[int]):
            Output only. Impressions delivered for the
            last 7 days. This field is expected to contain
            exactly 7 elements which are ordered
            chronologically, with the index 0 being the
            oldest day (7 days ago) and index 6 being the
            most recent day (yesterday).
    """

    last_seven_day_impressions: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=1,
    )


class ProposalLineItemMakegoodInfo(proto.Message):
    r"""Makegood info for a ProposalLineItem.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        original_proposal_line_item (str):
            Required. Immutable. The resource name of the original
            ProposalLineItem on which this makegood is based.

            Format:
            ``networks/{network_code}/proposalLineItems/{proposal_line_item_id}``

            This field is a member of `oneof`_ ``_original_proposal_line_item``.
        reason (str):
            Optional. The publisher-provided reason why this makegood
            was initiated. This is free form text. The following
            predefined values can be used to render predefined options
            in the UI.

            - UNDERDELIVERY: 'Impression underdelivery',
            - SECONDARY_DELIVERY_TERMS: 'Did not meet secondary delivery
              terms ',
            - PERFORMANCE: 'Performance issues',

            This field is a member of `oneof`_ ``_reason``.
    """

    original_proposal_line_item: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    reason: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
