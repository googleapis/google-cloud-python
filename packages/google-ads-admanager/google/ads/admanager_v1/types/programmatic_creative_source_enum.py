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
        "ProgrammaticCreativeSourceEnum",
    },
)


class ProgrammaticCreativeSourceEnum(proto.Message):
    r"""Wrapper message for
    [ProgrammaticCreativeSource][google.ads.admanager.v1.ProgrammaticCreativeSourceEnum.ProgrammaticCreativeSource]

    """

    class ProgrammaticCreativeSource(proto.Enum):
        r"""Types of programmatic creative sources.

        Values:
            PROGRAMMATIC_CREATIVE_SOURCE_UNSPECIFIED (0):
                Default value. This value is unused.
            ADVERTISER (1):
                Indicates that the programmatic line item is
                associated with creatives provided by the
                advertiser.
            PUBLISHER (2):
                Indicates that the programmatic line item is
                associated with creatives provided by the
                publisher.
        """

        PROGRAMMATIC_CREATIVE_SOURCE_UNSPECIFIED = 0
        ADVERTISER = 1
        PUBLISHER = 2


__all__ = tuple(sorted(__protobuf__.manifest))
