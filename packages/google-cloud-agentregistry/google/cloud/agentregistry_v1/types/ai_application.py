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

import google.cloud.apphub.v1.application_pb2 as application_pb2  # type: ignore
import google.cloud.apphub.v1.attributes_pb2 as attributes_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import proto  # type: ignore

__protobuf__ = proto.module(
    package="google.cloud.agentregistry.v1",
    manifest={
        "AiApplication",
    },
)


class AiApplication(proto.Message):
    r"""Represents an AI Application.

    Attributes:
        name (str):
            Identifier. Resource name of the AI Application. Format:
            ``projects/{project}/locations/{location}/aiApplications/{ai_application}``
        display_name (str):
            Optional. User-defined name for the AI
            Application.
        description (str):
            Optional. User-defined description of the AI
            Application.
        uid (str):
            Output only. Universally unique identifier
            (UUID4) for the AI Application.
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Creation time.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Last update time.
        state (google.cloud.agentregistry_v1.types.AiApplication.State):
            Output only. The current state of the AI
            Application.
        attributes (google.cloud.apphub.v1.attributes_pb2.Attributes):
            Optional. Consumer provided attributes.
        application_properties (google.cloud.apphub.v1.application_pb2.ApplicationProperties):
            Output only. Properties of an underlying
            cloud resource that can comprise an AI
            Application.
    """

    class State(proto.Enum):
        r"""The lifecycle states of an AI Application.

        Values:
            STATE_UNSPECIFIED (0):
                Default value. This value is unused.
            CREATING (1):
                The resource is being provisioned or created.
            ACTIVE (2):
                The resource is active and ready for use.
            DELETING (3):
                The resource is in the process of being
                deleted.
        """

        STATE_UNSPECIFIED = 0
        CREATING = 1
        ACTIVE = 2
        DELETING = 3

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
    )
    description: str = proto.Field(
        proto.STRING,
        number=3,
    )
    uid: str = proto.Field(
        proto.STRING,
        number=4,
    )
    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=5,
        message=timestamp_pb2.Timestamp,
    )
    update_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=6,
        message=timestamp_pb2.Timestamp,
    )
    state: State = proto.Field(
        proto.ENUM,
        number=7,
        enum=State,
    )
    attributes: attributes_pb2.Attributes = proto.Field(
        proto.MESSAGE,
        number=8,
        message=attributes_pb2.Attributes,
    )
    application_properties: application_pb2.ApplicationProperties = proto.Field(
        proto.MESSAGE,
        number=9,
        message=application_pb2.ApplicationProperties,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
