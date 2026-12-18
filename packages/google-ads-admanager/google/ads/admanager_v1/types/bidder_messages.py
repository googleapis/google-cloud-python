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

from google.ads.admanager_v1.types import buyer_type_enum

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "Bidder",
    },
)


class Bidder(proto.Message):
    r"""Represents a ``Bidder`` resource.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the ``Bidder``. Format:
            ``networks/{network_code}/bidders/{bidder_id}``
        display_name (str):
            Output only. Display name of the Bidder.

            This field is a member of `oneof`_ ``_display_name``.
        buyer_types (MutableSequence[google.ads.admanager_v1.types.BuyerTypeEnum.BuyerType]):
            Output only. Unordered list. The buyer types
            of the Bidder.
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
    buyer_types: MutableSequence[buyer_type_enum.BuyerTypeEnum.BuyerType] = (
        proto.RepeatedField(
            proto.ENUM,
            number=3,
            enum=buyer_type_enum.BuyerTypeEnum.BuyerType,
        )
    )


__all__ = tuple(sorted(__protobuf__.manifest))
