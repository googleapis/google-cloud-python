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

import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import proto  # type: ignore

__protobuf__ = proto.module(
    package="google.cloud.universalledger.v1",
    manifest={
        "EventType",
        "StatusEvent",
        "EventDetails",
        "ExecutionDetails",
    },
)


class EventType(proto.Enum):
    r"""Represents the type of an event in the processing of a
    transaction, as observed by the validator that the request was
    routed to.

    Values:
        EVENT_TYPE_UNSPECIFIED (0):
            Unknown or unspecified event.
        EVENT_TYPE_RECEIVED (1):
            The transaction was received by this
            validator directly from a client.
        EVENT_TYPE_BROADCASTED (2):
            The transaction was broadcasted by this to
            other validators.
        EVENT_TYPE_ORDERED (3):
            The transaction was ordered and scheduled for
            execution by this validator.
        EVENT_TYPE_EXECUTION_STARTED (4):
            The execution of the transaction has started.
        EVENT_TYPE_EXECUTION_COMPLETED (5):
            The execution of the transaction has
            completed.
        EVENT_TYPE_FINALIZED (6):
            The transaction has been finalized by this
            validator.
    """

    EVENT_TYPE_UNSPECIFIED = 0
    EVENT_TYPE_RECEIVED = 1
    EVENT_TYPE_BROADCASTED = 2
    EVENT_TYPE_ORDERED = 3
    EVENT_TYPE_EXECUTION_STARTED = 4
    EVENT_TYPE_EXECUTION_COMPLETED = 5
    EVENT_TYPE_FINALIZED = 6


class StatusEvent(proto.Message):
    r"""Represents an event in the processing of a transaction as
    observed by a single validator.

    All values reported are from the perspective of the validator
    handling the request and may differ from the view of other
    validators.

    Attributes:
        event_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time when the event was
            recorded by this validator.
        event_type (google.cloud.universalledger_v1.types.EventType):
            Output only. The type of the event.
        event_details (google.cloud.universalledger_v1.types.EventDetails):
            Output only. Additional details associated
            with the event.
    """

    event_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=1,
        message=timestamp_pb2.Timestamp,
    )
    event_type: "EventType" = proto.Field(
        proto.ENUM,
        number=2,
        enum="EventType",
    )
    event_details: "EventDetails" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="EventDetails",
    )


class EventDetails(proto.Message):
    r"""Represents additional details of a status event.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        execution_details (google.cloud.universalledger_v1.types.ExecutionDetails):
            Output only. Additional details for an
            execution event.

            This field is a member of `oneof`_ ``event_details``.
    """

    execution_details: "ExecutionDetails" = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="event_details",
        message="ExecutionDetails",
    )


class ExecutionDetails(proto.Message):
    r"""Additional details for an execution event.

    Attributes:
        round_id (int):
            Output only. The round ID at which the
            execution event occurred.
    """

    round_id: int = proto.Field(
        proto.INT64,
        number=1,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
