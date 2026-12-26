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
        "AdvertiserBrandSelector",
    },
)


class AdvertiserBrandSelector(proto.Message):
    r"""A selection of an advertiser and associated child brands.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        exchange_advertiser (str):
            Required. The resource name for the
            [ExchangeAdvertiser][google.ads.admanager.v1.ExchangeAdvertiser]
            for this selector. Format:
            ``networks/{network_code}/exchangeAdvertisers/{exchange_advertiser_id}``

            This field is a member of `oneof`_ ``_exchange_advertiser``.
        exchange_brands (MutableSequence[str]):
            Optional. Unordered list. The resource names for the set of
            [ExchangeBrand][google.ads.admanager.v1.ExchangeBrand]
            resources for a given advertiser. Format:
            ``networks/{network_code}/exchangeBrands/{exchange_brand_id}``
    """

    exchange_advertiser: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    exchange_brands: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=4,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
