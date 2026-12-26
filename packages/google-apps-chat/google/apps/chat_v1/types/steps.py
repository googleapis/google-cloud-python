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

from google.apps.chat_v1.types import step

__protobuf__ = proto.module(
    package="google.chat.v1",
    manifest={
        "Steps",
    },
)


class Steps(proto.Message):
    r"""The set of items associated with a Chat message that identify
    how the message was generated. A Chat app can use steps to
    display reasoning, tool calls, or progress associated with
    generating a message.

    Attributes:
        steps (MutableSequence[google.apps.chat_v1.types.Step]):
            Required. The list of steps. A message can contain up to
            1,000 steps.

            The combined length of the ``title`` and ``description`` of
            all steps can't exceed 16,000 characters. If the steps
            exceed this limit, Chat keeps only the most recent steps
            that fit within the limit and drops the older steps.
    """

    steps: MutableSequence[step.Step] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message=step.Step,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
