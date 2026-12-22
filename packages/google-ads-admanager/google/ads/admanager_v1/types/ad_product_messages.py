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

import google.type.interval_pb2 as interval_pb2  # type: ignore
import proto  # type: ignore

from google.ads.admanager_v1.types import ad_product_enums
from google.ads.admanager_v1.types import size as gaa_size
from google.ads.admanager_v1.types import targeting as gaa_targeting

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "AdProduct",
    },
)


class AdProduct(proto.Message):
    r"""The ``AdProduct`` resource represents packaged inventory the
    publisher is selling.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the ``AdProduct``. Format:
            ``networks/{network_code}/adProducts/{ad_product_id}``
        display_name (str):
            Required. Display name for the ``AdProduct``.

            This field is a member of `oneof`_ ``_display_name``.
        description (str):
            Optional. Description of the ``AdProduct``.

            This field is a member of `oneof`_ ``_description``.
        status (google.ads.admanager_v1.types.AdProductStatusEnum.AdProductStatus):
            Output only. Status of the ``AdProduct``.

            This field is a member of `oneof`_ ``_status``.
        targeting (google.ads.admanager_v1.types.Targeting):
            Required. Targeting expression for the ``AdProduct``.
        expected_creatives (MutableSequence[google.ads.admanager_v1.types.AdProduct.ExpectedCreative]):
            Required. Allowed creatives on the line items
            and deals created from this product.
        date_time_range (google.type.interval_pb2.Interval):
            Optional. The date time range for the ``AdProduct``. If
            omitted, the ``AdProduct`` is evergreen (always available
            with no end date). When set, both ``startTime`` and
            ``endTime`` are required. The ``startTime`` must be in the
            future at creation, and ``endTime`` must be after
            ``startTime``.
        inventory_type (google.ads.admanager_v1.types.AdProductInventoryTypeEnum.AdProductInventoryType):
            Required. The inventory type of the ``AdProduct``.

            This field is a member of `oneof`_ ``_inventory_type``.
        vertical_ad_categories (MutableSequence[str]):
            Optional. Verticals associated with the ``AdProduct`` to
            help buyers find this ad product. This field doesn't affect
            ad delivery. These are AdCategories restricted to
            [AdCategoryTypeEnum.AdCategoryType.VERTICAL][google.ads.admanager.v1.AdCategoryTypeEnum.AdCategoryType.VERTICAL].
    """

    class ExpectedCreative(proto.Message):
        r"""Represents an expected creative for the line items and deals
        created from this product.

        Attributes:
            size (google.ads.admanager_v1.types.Size):
                Required. The size of the expected creative.
            companions (MutableSequence[google.ads.admanager_v1.types.AdProduct.ExpectedCreativeCompanion]):
                Optional. The companions of the expected
                creative.
        """

        size: gaa_size.Size = proto.Field(
            proto.MESSAGE,
            number=1,
            message=gaa_size.Size,
        )
        companions: MutableSequence["AdProduct.ExpectedCreativeCompanion"] = (
            proto.RepeatedField(
                proto.MESSAGE,
                number=2,
                message="AdProduct.ExpectedCreativeCompanion",
            )
        )

    class ExpectedCreativeCompanion(proto.Message):
        r"""Represents an expected creative companion for the line items
        and deals created from this product.

        Attributes:
            size (google.ads.admanager_v1.types.Size):
                Required. The size of the expected creative
                companion.
        """

        size: gaa_size.Size = proto.Field(
            proto.MESSAGE,
            number=1,
            message=gaa_size.Size,
        )

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    description: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    status: ad_product_enums.AdProductStatusEnum.AdProductStatus = proto.Field(
        proto.ENUM,
        number=4,
        optional=True,
        enum=ad_product_enums.AdProductStatusEnum.AdProductStatus,
    )
    targeting: gaa_targeting.Targeting = proto.Field(
        proto.MESSAGE,
        number=5,
        message=gaa_targeting.Targeting,
    )
    expected_creatives: MutableSequence[ExpectedCreative] = proto.RepeatedField(
        proto.MESSAGE,
        number=6,
        message=ExpectedCreative,
    )
    date_time_range: interval_pb2.Interval = proto.Field(
        proto.MESSAGE,
        number=7,
        message=interval_pb2.Interval,
    )
    inventory_type: ad_product_enums.AdProductInventoryTypeEnum.AdProductInventoryType = proto.Field(
        proto.ENUM,
        number=8,
        optional=True,
        enum=ad_product_enums.AdProductInventoryTypeEnum.AdProductInventoryType,
    )
    vertical_ad_categories: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=9,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
