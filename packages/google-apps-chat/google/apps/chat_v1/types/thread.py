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

import google.protobuf.field_mask_pb2 as field_mask_pb2  # type: ignore
import proto  # type: ignore

from google.apps.chat_v1.types import message

__protobuf__ = proto.module(
    package="google.chat.v1",
    manifest={
        "GetThreadRequest",
        "UpdateThreadRequest",
        "ListThreadsRequest",
        "ListThreadsResponse",
    },
)


class GetThreadRequest(proto.Message):
    r"""Request message for GetThread.

    Attributes:
        name (str):
            Required. Resource name of the thread to retrieve.

            Format: ``spaces/{space}/threads/{thread}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class UpdateThreadRequest(proto.Message):
    r"""Request message for UpdateThread.

    Attributes:
        thread (google.apps.chat_v1.types.Thread):
            Required. The thread with updated fields.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Required. The list of fields to update. Specifying ``*`` or
            ``thread_metadata`` replaces all ``thread_metadata`` fields,
            so the request must include both ``title`` and ``icon``. To
            update a single field, specify ``thread_metadata.title`` or
            ``thread_metadata.icon``.

            Currently supported field paths:

            - ``thread_metadata``
            - ``thread_metadata.title``
            - ``thread_metadata.icon``
    """

    thread: message.Thread = proto.Field(
        proto.MESSAGE,
        number=1,
        message=message.Thread,
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )


class ListThreadsRequest(proto.Message):
    r"""Request message for ListThreads.

    Attributes:
        parent (str):
            Required. The resource name of the space to list threads
            from. Format: ``spaces/{space}``
        page_size (int):
            Optional. The maximum number of threads to
            return. The service may return fewer than this
            value. If unspecified, at most 50 threads will
            be returned. The maximum value is 1000; values
            above 1000 will be coerced to 1000.
        page_token (str):
            Optional. A page token received from a previous
            ``ListThreads`` call. Provide this to retrieve the
            subsequent page.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=2,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=3,
    )


class ListThreadsResponse(proto.Message):
    r"""Response message for ListThreads.

    Attributes:
        threads (MutableSequence[google.apps.chat_v1.types.Thread]):
            List of threads. Ordered in reverse
            chronological order based on the thread creation
            timestamp.
        next_page_token (str):
            A token that can be sent as ``pageToken`` to retrieve the
            next page of results. If empty, there are no subsequent
            pages.
    """

    @property
    def raw_page(self):
        return self

    threads: MutableSequence[message.Thread] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=message.Thread,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
