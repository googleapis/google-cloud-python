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
    package="google.chat.v1",
    manifest={
        "SystemCommandMetadata",
    },
)


class SystemCommandMetadata(proto.Message):
    r"""Metadata about a system command that is triggered by the
    user.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        cancel_stream (google.apps.chat_v1.types.SystemCommandMetadata.CancelStream):
            Command for cancelling an active stream
            message.

            This field is a member of `oneof`_ ``command``.
    """

    class CancelStream(proto.Message):
        r"""Command for cancelling an active stream message.

        Attributes:
            stream_message (str):
                Required. The resource name of the stream message on which
                the cancel command was performed.

                Format: ``spaces/{space}/streamMessages/{stream_message}``
        """

        stream_message: str = proto.Field(
            proto.STRING,
            number=1,
        )

    cancel_stream: CancelStream = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="command",
        message=CancelStream,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
