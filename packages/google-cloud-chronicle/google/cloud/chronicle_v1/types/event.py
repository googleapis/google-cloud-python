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
from google.backstory.types import udm as gb_udm

__protobuf__ = proto.module(
    package="google.cloud.chronicle.v1",
    manifest={
        "Event",
    },
)


class Event(proto.Message):
    r"""Event is a resource that contains information about a
    telemetry event.

    Attributes:
        name (str):
            The resource name of the event.
            Format:

            projects/{project}/locations/{location}/instances/{instance}/events/{event}
            where 'event' is URL-encoded Base64. The
            unencoded value of 'event' can also be found in
            udm.metadata.id.
        udm (google.backstory.types.UDM):
            Event data in UDM format.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    udm: gb_udm.UDM = proto.Field(
        proto.MESSAGE,
        number=2,
        message=gb_udm.UDM,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
