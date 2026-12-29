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
        "ProposalLineItemReservationStatusEnum",
    },
)


class ProposalLineItemReservationStatusEnum(proto.Message):
    r"""Wrapper message for [ReservationStatus][]."""

    class ProposalLineItemReservationStatus(proto.Enum):
        r"""Defines the different reservation statuses of a proposal line
        item.

        Values:
            PROPOSAL_LINE_ITEM_RESERVATION_STATUS_UNSPECIFIED (0):
                No value specified
            RESERVED (1):
                Indicates that inventory has been reserved
                for the proposal line item.
            NOT_RESERVED (2):
                Indicates that inventory has not been
                reserved for the proposal line item.
            CHECK_LINE_ITEM_RESERVATION_STATUS (3):
                Indicates that the reservation status of the
                proposal line item is ignored and the
                reservation status of the parent proposal line
                item is used.
            RELEASED (4):
                Indicates that the inventory was previously
                reserved and has been released.
        """

        PROPOSAL_LINE_ITEM_RESERVATION_STATUS_UNSPECIFIED = 0
        RESERVED = 1
        NOT_RESERVED = 2
        CHECK_LINE_ITEM_RESERVATION_STATUS = 3
        RELEASED = 4


__all__ = tuple(sorted(__protobuf__.manifest))
