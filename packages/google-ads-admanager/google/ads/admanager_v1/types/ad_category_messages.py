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

from google.ads.admanager_v1.types import ad_category_enums

__protobuf__ = proto.module(
    package="google.ads.admanager.v1",
    manifest={
        "AdCategory",
    },
)


class AdCategory(proto.Message):
    r"""An AdCategory is a read-only classification defined
    canonically by Google.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the ``AdCategory``. Format:
            ``networks/{network_code}/adCategories/{ad_category_id}``
        display_name (str):
            Output only. Display name of the AdCategory.

            This field is a member of `oneof`_ ``_display_name``.
        parent (str):
            Output only. The resource name of the ``AdCategory`` parent.
            Format:
            ``networks/{network_code}/adCategories/{ad_category_id}``

            This field is a member of `oneof`_ ``_parent``.
        children (MutableSequence[str]):
            Output only. The resource names of the ``AdCategory``
            children. Format:
            ``networks/{network_code}/adCategories/{ad_category_id}``
        type_ (google.ads.admanager_v1.types.AdCategoryTypeEnum.AdCategoryType):
            Output only. The type of the AdCategory.

            This field is a member of `oneof`_ ``_type``.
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
    parent: str = proto.Field(
        proto.STRING,
        number=5,
        optional=True,
    )
    children: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=6,
    )
    type_: ad_category_enums.AdCategoryTypeEnum.AdCategoryType = proto.Field(
        proto.ENUM,
        number=7,
        optional=True,
        enum=ad_category_enums.AdCategoryTypeEnum.AdCategoryType,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
