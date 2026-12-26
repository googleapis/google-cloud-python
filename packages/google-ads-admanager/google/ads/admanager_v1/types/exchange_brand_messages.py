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

from google.ads.admanager_v1.types import exchange_brand_enums

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "ExchangeBrand",
    },
)


class ExchangeBrand(proto.Message):
    r"""The ``ExchangeBrand`` resource.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the Ad Exchange brand.
            Format:
            ``networks/{network_code}/exchangeBrands/{exchange_brand_id}``
        exchange_advertiser (str):
            Output only. The resource name of the parent Ad Exchange
            advertiser. Format:
            ``networks/{network_code}/exchangeAdvertisers/{exchange_advertiser_id}``

            This field is a member of `oneof`_ ``_exchange_advertiser``.
        display_name (str):
            Output only. The display name of the Ad
            Exchange brand.

            This field is a member of `oneof`_ ``_display_name``.
        status (google.ads.admanager_v1.types.ExchangeBrandStatusEnum.ExchangeBrandStatus):
            Output only. The status of the Ad Exchange
            brand.

            This field is a member of `oneof`_ ``_status``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    exchange_advertiser: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=5,
        optional=True,
    )
    status: exchange_brand_enums.ExchangeBrandStatusEnum.ExchangeBrandStatus = (
        proto.Field(
            proto.ENUM,
            number=7,
            optional=True,
            enum=exchange_brand_enums.ExchangeBrandStatusEnum.ExchangeBrandStatus,
        )
    )


__all__ = tuple(sorted(__protobuf__.manifest))
