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

from google.ads.admanager_v1.types import exchange_advertiser_enums

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "ExchangeAdvertiser",
    },
)


class ExchangeAdvertiser(proto.Message):
    r"""The ``ExchangeAdvertiser`` resource.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the ``ExchangeAdvertiser``.
            Format:
            ``networks/{network_code}/exchangeAdvertisers/{exchange_advertiser_id}``
        display_name (str):
            Output only. The display name of the ``ExchangeAdvertiser``.

            This field is a member of `oneof`_ ``_display_name``.
        status (google.ads.admanager_v1.types.ExchangeAdvertiserStatusEnum.ExchangeAdvertiserStatus):
            Output only. The status of the ``ExchangeAdvertiser``.

            This field is a member of `oneof`_ ``_status``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    status: exchange_advertiser_enums.ExchangeAdvertiserStatusEnum.ExchangeAdvertiserStatus = proto.Field(
        proto.ENUM,
        number=4,
        optional=True,
        enum=exchange_advertiser_enums.ExchangeAdvertiserStatusEnum.ExchangeAdvertiserStatus,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
