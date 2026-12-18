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
        "BuyerTypeEnum",
    },
)


class BuyerTypeEnum(proto.Message):
    r"""Wrapper message for
    [BuyerType][google.ads.admanager.v1.BuyerTypeEnum.BuyerType].

    """

    class BuyerType(proto.Enum):
        r"""Represents the possible buyer types.

        Values:
            BUYER_TYPE_UNSPECIFIED (0):
                Default value. This value is unused.
            AUTHORIZED_BUYER (1):
                Authorized Buyer.
            HEADER_BIDDER (2):
                Header Bidding.
            OPEN_BIDDER (3):
                Open Bidding.
            SDK_BIDDER (4):
                SDK Bidding.
        """

        BUYER_TYPE_UNSPECIFIED = 0
        AUTHORIZED_BUYER = 1
        HEADER_BIDDER = 2
        OPEN_BIDDER = 3
        SDK_BIDDER = 4


__all__ = tuple(sorted(__protobuf__.manifest))
