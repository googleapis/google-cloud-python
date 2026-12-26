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
        "AdProductStatusEnum",
        "AdProductInventoryTypeEnum",
    },
)


class AdProductStatusEnum(proto.Message):
    r"""Wrapper message for
    [AdProductStatusEnum.AdProductStatus][google.ads.admanager.v1.AdProductStatusEnum.AdProductStatus]

    """

    class AdProductStatus(proto.Enum):
        r"""Status of the AdProduct.

        Values:
            AD_PRODUCT_STATUS_UNSPECIFIED (0):
                Not specified value.
            ACTIVE (1):
                AdProduct is active and can be used.
            INACTIVE (2):
                AdProduct is inactive and cannot be booked.
            ARCHIVED (3):
                AdProduct is archived and cannot be used.
            UNASSIGNED (4):
                AdProduct is unassigned and cannot be booked.
        """

        AD_PRODUCT_STATUS_UNSPECIFIED = 0
        ACTIVE = 1
        INACTIVE = 2
        ARCHIVED = 3
        UNASSIGNED = 4


class AdProductInventoryTypeEnum(proto.Message):
    r"""Wrapper message for
    [AdProductInventoryTypeEnum.AdProductInventoryType][google.ads.admanager.v1.AdProductInventoryTypeEnum.AdProductInventoryType]

    """

    class AdProductInventoryType(proto.Enum):
        r"""Inventory type of the AdProduct.

        Values:
            AD_PRODUCT_INVENTORY_TYPE_UNSPECIFIED (0):
                Not specified value.
            STANDARD (1):
                Standard display inventory.
            VIDEO (2):
                Video inventory.
            MASTER_COMPANION (3):
                Master/companion inventory.
        """

        AD_PRODUCT_INVENTORY_TYPE_UNSPECIFIED = 0
        STANDARD = 1
        VIDEO = 2
        MASTER_COMPANION = 3


__all__ = tuple(sorted(__protobuf__.manifest))
