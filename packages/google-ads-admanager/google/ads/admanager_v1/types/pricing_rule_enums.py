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

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "PricingRuleCreativeFormatEnum",
        "PricingRuleSkipSelectTypeEnum",
        "PricingRuleGoogleDemandTypeEnum",
    },
)


class PricingRuleCreativeFormatEnum(proto.Message):
    r"""Wrapper message for
    [PricingRuleCreativeFormat][google.ads.admanager.v1.PricingRuleCreativeFormatEnum.PricingRuleCreativeFormat].

    """

    class PricingRuleCreativeFormat(proto.Enum):
        r"""The creative format targeted by a pricing rule.

        Values:
            PRICING_RULE_CREATIVE_FORMAT_UNSPECIFIED (0):
                Default value. This value is unused.
            DISPLAY (1):
                Display creative format.
            VIDEO (2):
                Video creative format.
        """

        PRICING_RULE_CREATIVE_FORMAT_UNSPECIFIED = 0
        DISPLAY = 1
        VIDEO = 2


class PricingRuleSkipSelectTypeEnum(proto.Message):
    r"""Wrapper message for
    [PricingRuleSkipSelectType][google.ads.admanager.v1.PricingRuleSkipSelectTypeEnum.PricingRuleSkipSelectType].

    """

    class PricingRuleSkipSelectType(proto.Enum):
        r"""The skippability type targeted by a pricing rule.

        Values:
            PRICING_RULE_SKIP_SELECT_TYPE_UNSPECIFIED (0):
                Default value. This value is unused.
            SKIPPABLE (1):
                Target skippable inventory.
            NOT_SKIPPABLE (2):
                Target non-skippable inventory.
        """

        PRICING_RULE_SKIP_SELECT_TYPE_UNSPECIFIED = 0
        SKIPPABLE = 1
        NOT_SKIPPABLE = 2


class PricingRuleGoogleDemandTypeEnum(proto.Message):
    r"""Wrapper message for
    [PricingRuleGoogleDemandType][google.ads.admanager.v1.PricingRuleGoogleDemandTypeEnum.PricingRuleGoogleDemandType].

    """

    class PricingRuleGoogleDemandType(proto.Enum):
        r"""The Google demand source type targeted by a pricing rule.

        Values:
            PRICING_RULE_GOOGLE_DEMAND_TYPE_UNSPECIFIED (0):
                Default value. This value is unused.
            GOOGLE_ADS (1):
                Google Ads demand.
            DISPLAY_VIDEO_360 (2):
                Display & Video 360 demand.
            CROSS_PUBLISHER_ADS (3):
                Ad Manager cross-publisher ads campaigns.
        """

        PRICING_RULE_GOOGLE_DEMAND_TYPE_UNSPECIFIED = 0
        GOOGLE_ADS = 1
        DISPLAY_VIDEO_360 = 2
        CROSS_PUBLISHER_ADS = 3


__all__ = tuple(sorted(__protobuf__.manifest))
