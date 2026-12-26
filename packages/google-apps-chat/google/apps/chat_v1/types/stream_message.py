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

from google.apps.chat_v1.types import citation as gc_citation
from google.apps.chat_v1.types import cited_source as gc_cited_source
from google.apps.chat_v1.types import markup_syntax as gc_markup_syntax
from google.apps.chat_v1.types import message as gc_message
from google.apps.chat_v1.types import step as gc_step

__protobuf__ = proto.module(
    package="google.chat.v1",
    manifest={
        "StreamMessage",
        "StreamContentChunk",
        "CreateStreamMessageRequest",
        "AppendStreamMessageContentRequest",
        "UpdateStreamMessageRequest",
        "CommitStreamMessageRequest",
        "CommitStreamMessageResponse",
        "DeleteStreamMessageRequest",
    },
)


class StreamMessage(proto.Message):
    r"""A streaming message in a Google Chat space. Stream messages
    let Chat apps display incremental progress updates, steps,
    citations, and text chunks before committing a finalized
    message.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. Resource name of the stream message. Format:
            ``spaces/{space}/streamMessages/{stream_message}``
        referenced_message (str):
            Resource name of the message that the stream message is
            referencing, such as the user message that invoked the Chat
            app. Must belong to the same space and be accessible to the
            Chat app. The space must have threading enabled.

            Format: ``spaces/{space}/messages/{message}``

            This field is a member of `oneof`_ ``reference``.
        progress_text (str):
            Required. Plain-text progress status displayed for the
            active stream message. Maximum length is 250 characters.
            Must be non-empty when creating a stream message or when
            included in ``update_mask`` during an update.
        stream_content_chunks (MutableSequence[google.apps.chat_v1.types.StreamContentChunk]):
            Optional. Input only. A list of chunks that
            define the content of the stream message.
        markup_syntax (google.apps.chat_v1.types.MarkupSyntax):
            Optional. Specifies how the server interprets
            the stream content chunks.
        next_chunk_token (str):
            Optional. Token returned by the server for sequencing
            subsequent stream requests. Pass this token as
            ``chunk_token`` when appending or committing content, or
            populate ``next_chunk_token`` when updating the stream
            message.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    referenced_message: str = proto.Field(
        proto.STRING,
        number=2,
        oneof="reference",
    )
    progress_text: str = proto.Field(
        proto.STRING,
        number=4,
    )
    stream_content_chunks: MutableSequence["StreamContentChunk"] = proto.RepeatedField(
        proto.MESSAGE,
        number=5,
        message="StreamContentChunk",
    )
    markup_syntax: gc_markup_syntax.MarkupSyntax = proto.Field(
        proto.ENUM,
        number=6,
        enum=gc_markup_syntax.MarkupSyntax,
    )
    next_chunk_token: str = proto.Field(
        proto.STRING,
        number=7,
    )


class StreamContentChunk(proto.Message):
    r"""A chunk of content within a stream message.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        text (str):
            Optional. Text content of the stream message. Concatenated
            across append requests and replaced when
            ``stream_content_chunks`` is included in an update request.
            Supports Markdown formatting when ``markup_syntax`` is set
            to ``MARKUP_SYNTAX_MARKDOWN``.

            This field is a member of `oneof`_ ``chunk``.
        step (google.apps.chat_v1.types.Step):
            Optional. A step that the Chat app performed
            while generating the response, such as a
            reasoning step or tool call.

            This field is a member of `oneof`_ ``chunk``.
        card (google.apps.chat_v1.types.CardWithId):
            Optional. A
            `card <https://developers.google.com/workspace/chat/api/reference/rest/v1/cards>`__.
            Only supported when committing a stream message.

            To learn how to create a message that contains cards, see
            `Send a
            message <https://developers.google.com/workspace/chat/create-messages>`__.

            `Card
            builder <https://addons.gsuite.google.com/uikit/builder>`__

            This field is a member of `oneof`_ ``chunk``.
        accessory_widget (google.apps.chat_v1.types.AccessoryWidget):
            Optional. An interactive widget that appears at the bottom
            of a message. Only supported when committing a stream
            message.

            For details, see `Add interactive widgets at the bottom of a
            message <https://developers.google.com/workspace/chat/create-messages#add-accessory-widgets>`__.

            This field is a member of `oneof`_ ``chunk``.
        citation (google.apps.chat_v1.types.Citation):
            Optional. An inline citation referenced within the message
            text (via ``<chat-citation>`` tags) that renders as an
            interactive hover card. Only supported when the stream
            message's ``markup_syntax`` is set to
            ``MARKUP_SYNTAX_MARKDOWN``. If a citation with a duplicate
            ``id`` is provided, it overwrites the existing citation with
            the same ``id``.

            This field is a member of `oneof`_ ``chunk``.
        cited_source (google.apps.chat_v1.types.CitedSource):
            Optional. A source to be displayed under the
            message as a footer link. Only supported when
            committing a stream message.

            This field is a member of `oneof`_ ``chunk``.
    """

    text: str = proto.Field(
        proto.STRING,
        number=1,
        oneof="chunk",
    )
    step: gc_step.Step = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="chunk",
        message=gc_step.Step,
    )
    card: gc_message.CardWithId = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="chunk",
        message=gc_message.CardWithId,
    )
    accessory_widget: gc_message.AccessoryWidget = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="chunk",
        message=gc_message.AccessoryWidget,
    )
    citation: gc_citation.Citation = proto.Field(
        proto.MESSAGE,
        number=5,
        oneof="chunk",
        message=gc_citation.Citation,
    )
    cited_source: gc_cited_source.CitedSource = proto.Field(
        proto.MESSAGE,
        number=6,
        oneof="chunk",
        message=gc_cited_source.CitedSource,
    )


class CreateStreamMessageRequest(proto.Message):
    r"""Request message for creating a stream message.

    Attributes:
        parent (str):
            Required. The resource name of the space where the stream
            message will be created. Format: ``spaces/{space}``
        stream_message (google.apps.chat_v1.types.StreamMessage):
            Required. The stream message to create.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    stream_message: "StreamMessage" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="StreamMessage",
    )


class AppendStreamMessageContentRequest(proto.Message):
    r"""Request message for appending content to a stream message.

    Attributes:
        name (str):
            Required. The resource name of the stream message to append
            content to. Format:
            ``spaces/{space}/streamMessages/{stream_message}``
        chunk_token (str):
            Required. Token for appending the next chunk of content,
            obtained from the ``next_chunk_token`` field of the previous
            stream response.
        progress_text (str):
            Optional. Updated plain-text progress status for the stream
            message. Maximum length is 250 characters. If omitted or
            empty, the existing ``progress_text`` is preserved.
        stream_content_chunks (MutableSequence[google.apps.chat_v1.types.StreamContentChunk]):
            Required. A list of chunks to append to the
            message.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    chunk_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    progress_text: str = proto.Field(
        proto.STRING,
        number=3,
    )
    stream_content_chunks: MutableSequence["StreamContentChunk"] = proto.RepeatedField(
        proto.MESSAGE,
        number=4,
        message="StreamContentChunk",
    )


class UpdateStreamMessageRequest(proto.Message):
    r"""Request message for updating a stream message.

    Attributes:
        stream_message (google.apps.chat_v1.types.StreamMessage):
            Required. The stream message with fields to update,
            including the latest ``next_chunk_token``.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Required. The field paths to update. Separate multiple
            values with commas.

            Currently supported field paths:

            - ``progress_text``

            - ``stream_content_chunks``
    """

    stream_message: "StreamMessage" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="StreamMessage",
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )


class CommitStreamMessageRequest(proto.Message):
    r"""Request message for committing a stream message.

    Attributes:
        name (str):
            Required. The resource name of the stream message to commit.
            Format: ``spaces/{space}/streamMessages/{stream_message}``
        chunk_token (str):
            Required. Token for committing the stream message, obtained
            from the ``next_chunk_token`` field of the previous stream
            response.
        stream_content_chunks (MutableSequence[google.apps.chat_v1.types.StreamContentChunk]):
            Optional. Any final chunks to append before
            finalizing the message.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    chunk_token: str = proto.Field(
        proto.STRING,
        number=3,
    )
    stream_content_chunks: MutableSequence["StreamContentChunk"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="StreamContentChunk",
    )


class CommitStreamMessageResponse(proto.Message):
    r"""Response message for committing a stream message.

    Attributes:
        message (google.apps.chat_v1.types.Message):
            The finalized message.
    """

    message: gc_message.Message = proto.Field(
        proto.MESSAGE,
        number=1,
        message=gc_message.Message,
    )


class DeleteStreamMessageRequest(proto.Message):
    r"""Request message for deleting a stream message.

    Attributes:
        name (str):
            Required. The resource name of the stream message to delete.
            Format: ``spaces/{space}/streamMessages/{stream_message}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
