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
        "AdCategoryTypeEnum",
    },
)


class AdCategoryTypeEnum(proto.Message):
    r"""Wrapper message for
    [AdCategoryType][google.ads.admanager.v1.AdCategoryTypeEnum.AdCategoryType]

    """

    class AdCategoryType(proto.Enum):
        r"""The type of an [AdCategory][google.ads.admanager.v1.AdCategory].

        Values:
            AD_CATEGORY_TYPE_UNSPECIFIED (0):
                Default value. This value is unused.
            GENERAL (1):
                General categories. For example, ``cars``.
            SENSITIVE (2):
                Sensitive categories. For example, ``dating``.
            RESTRICTED (3):
                Restricted categories. For example, ``alcohol``.
            VERTICAL (4):
                Verticals. For example, ``Arts & Entertainment``.
        """

        AD_CATEGORY_TYPE_UNSPECIFIED = 0
        GENERAL = 1
        SENSITIVE = 2
        RESTRICTED = 3
        VERTICAL = 4


__all__ = tuple(sorted(__protobuf__.manifest))
