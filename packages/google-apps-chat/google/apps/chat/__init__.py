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
from google.apps.chat import gapic_version as package_version

__version__ = package_version.__version__


from google.apps.chat_v1.services.chat_service.async_client import (
    ChatServiceAsyncClient,
)
from google.apps.chat_v1.services.chat_service.client import ChatServiceClient
from google.apps.chat_v1.types.action_status import ActionStatus
from google.apps.chat_v1.types.annotation import (
    Annotation,
    AnnotationType,
    CalendarEventLinkData,
    ChatSpaceLinkData,
    CustomEmojiMetadata,
    DriveLinkData,
    MeetSpaceLinkData,
    RichLinkMetadata,
    SlashCommandMetadata,
    UserMentionMetadata,
)
from google.apps.chat_v1.types.app_command_metadata import AppCommandMetadata
from google.apps.chat_v1.types.attachment import (
    Attachment,
    AttachmentDataRef,
    DriveDataRef,
    GetAttachmentRequest,
    UploadAttachmentRequest,
    UploadAttachmentResponse,
)
from google.apps.chat_v1.types.audience import Audience
from google.apps.chat_v1.types.availability import (
    Availability,
    CustomStatus,
    DoNotDisturbMetadata,
    GetAvailabilityRequest,
    MarkAsActiveRequest,
    MarkAsAwayRequest,
    MarkAsDoNotDisturbRequest,
    UpdateAvailabilityRequest,
)
from google.apps.chat_v1.types.citation import Citation
from google.apps.chat_v1.types.cited_source import CitedSource
from google.apps.chat_v1.types.contextual_addon import ContextualAddOnMarkup
from google.apps.chat_v1.types.deletion_metadata import DeletionMetadata
from google.apps.chat_v1.types.elements import Elements
from google.apps.chat_v1.types.elements_common import ElementsImage
from google.apps.chat_v1.types.event_payload import (
    MembershipBatchCreatedEventData,
    MembershipBatchDeletedEventData,
    MembershipBatchUpdatedEventData,
    MembershipCreatedEventData,
    MembershipDeletedEventData,
    MembershipUpdatedEventData,
    MessageBatchCreatedEventData,
    MessageBatchDeletedEventData,
    MessageBatchUpdatedEventData,
    MessageCreatedEventData,
    MessageDeletedEventData,
    MessageUpdatedEventData,
    ReactionBatchCreatedEventData,
    ReactionBatchDeletedEventData,
    ReactionCreatedEventData,
    ReactionDeletedEventData,
    SpaceBatchUpdatedEventData,
    SpaceUpdatedEventData,
)
from google.apps.chat_v1.types.group import Group
from google.apps.chat_v1.types.history_state import HistoryState
from google.apps.chat_v1.types.icon import Icon
from google.apps.chat_v1.types.markup_syntax import MarkupSyntax
from google.apps.chat_v1.types.matched_url import MatchedUrl
from google.apps.chat_v1.types.membership import (
    CreateMembershipRequest,
    DeleteMembershipRequest,
    GetMembershipRequest,
    ListMembershipsRequest,
    ListMembershipsResponse,
    Membership,
    UpdateMembershipRequest,
)
from google.apps.chat_v1.types.message import (
    AccessoryWidget,
    ActionResponse,
    AttachedGif,
    CardWithId,
    CreateMessageNotificationOptions,
    CreateMessageRequest,
    DeleteMessageRequest,
    Dialog,
    DialogAction,
    ForwardedMetadata,
    GetMessageRequest,
    ListMessagesRequest,
    ListMessagesResponse,
    Message,
    QuotedMessageMetadata,
    QuotedMessageSnapshot,
    ReplaceMessageCardsRequest,
    ReplaceMessageCardsResponse,
    SearchMessageResult,
    SearchMessagesRequest,
    SearchMessagesResponse,
    Thread,
    ThreadMetadata,
    UpdateMessageRequest,
)
from google.apps.chat_v1.types.message_pin import (
    CreateMessagePinRequest,
    DeleteMessagePinRequest,
    ListMessagePinsRequest,
    ListMessagePinsResponse,
    MessagePin,
)
from google.apps.chat_v1.types.reaction import (
    CreateCustomEmojiRequest,
    CreateReactionRequest,
    CustomEmoji,
    DeleteCustomEmojiRequest,
    DeleteReactionRequest,
    Emoji,
    EmojiReactionSummary,
    GetCustomEmojiRequest,
    ListCustomEmojisRequest,
    ListCustomEmojisResponse,
    ListReactionsRequest,
    ListReactionsResponse,
    Reaction,
)
from google.apps.chat_v1.types.section import (
    CreateSectionRequest,
    DeleteSectionRequest,
    ListSectionItemsRequest,
    ListSectionItemsResponse,
    ListSectionsRequest,
    ListSectionsResponse,
    MoveSectionItemRequest,
    MoveSectionItemResponse,
    PositionSectionRequest,
    PositionSectionResponse,
    Section,
    SectionItem,
    UpdateSectionRequest,
)
from google.apps.chat_v1.types.slash_command import SlashCommand
from google.apps.chat_v1.types.space import (
    CompleteImportSpaceRequest,
    CompleteImportSpaceResponse,
    CreateSpaceRequest,
    DeleteSpaceRequest,
    FindDirectMessageRequest,
    FindGroupChatsRequest,
    FindGroupChatsResponse,
    GetSpaceRequest,
    ListSpacesRequest,
    ListSpacesResponse,
    SearchSpacesRequest,
    SearchSpacesResponse,
    Space,
    SpaceView,
    UpdateSpaceRequest,
)
from google.apps.chat_v1.types.space_event import (
    GetSpaceEventRequest,
    ListSpaceEventsRequest,
    ListSpaceEventsResponse,
    SpaceEvent,
)
from google.apps.chat_v1.types.space_notification_setting import (
    GetSpaceNotificationSettingRequest,
    SpaceNotificationSetting,
    UpdateSpaceNotificationSettingRequest,
)
from google.apps.chat_v1.types.space_read_state import (
    GetSpaceReadStateRequest,
    SpaceReadState,
    UpdateSpaceReadStateRequest,
)
from google.apps.chat_v1.types.space_setup import SetUpSpaceRequest
from google.apps.chat_v1.types.step import Step
from google.apps.chat_v1.types.steps import Steps
from google.apps.chat_v1.types.stream_message import (
    AppendStreamMessageContentRequest,
    CommitStreamMessageRequest,
    CommitStreamMessageResponse,
    CreateStreamMessageRequest,
    DeleteStreamMessageRequest,
    StreamContentChunk,
    StreamMessage,
    UpdateStreamMessageRequest,
)
from google.apps.chat_v1.types.system_command_metadata import SystemCommandMetadata
from google.apps.chat_v1.types.thread import (
    GetThreadRequest,
    ListThreadsRequest,
    ListThreadsResponse,
    UpdateThreadRequest,
)
from google.apps.chat_v1.types.thread_read_state import (
    GetThreadReadStateRequest,
    ThreadReadState,
    UpdateThreadReadStateRequest,
)
from google.apps.chat_v1.types.user import User
from google.apps.chat_v1.types.widgets import WidgetMarkup

__all__ = (
    "ChatServiceClient",
    "ChatServiceAsyncClient",
    "ActionStatus",
    "Annotation",
    "CalendarEventLinkData",
    "ChatSpaceLinkData",
    "CustomEmojiMetadata",
    "DriveLinkData",
    "MeetSpaceLinkData",
    "RichLinkMetadata",
    "SlashCommandMetadata",
    "UserMentionMetadata",
    "AnnotationType",
    "AppCommandMetadata",
    "Attachment",
    "AttachmentDataRef",
    "DriveDataRef",
    "GetAttachmentRequest",
    "UploadAttachmentRequest",
    "UploadAttachmentResponse",
    "Audience",
    "Availability",
    "CustomStatus",
    "DoNotDisturbMetadata",
    "GetAvailabilityRequest",
    "MarkAsActiveRequest",
    "MarkAsAwayRequest",
    "MarkAsDoNotDisturbRequest",
    "UpdateAvailabilityRequest",
    "Citation",
    "CitedSource",
    "ContextualAddOnMarkup",
    "DeletionMetadata",
    "Elements",
    "ElementsImage",
    "MembershipBatchCreatedEventData",
    "MembershipBatchDeletedEventData",
    "MembershipBatchUpdatedEventData",
    "MembershipCreatedEventData",
    "MembershipDeletedEventData",
    "MembershipUpdatedEventData",
    "MessageBatchCreatedEventData",
    "MessageBatchDeletedEventData",
    "MessageBatchUpdatedEventData",
    "MessageCreatedEventData",
    "MessageDeletedEventData",
    "MessageUpdatedEventData",
    "ReactionBatchCreatedEventData",
    "ReactionBatchDeletedEventData",
    "ReactionCreatedEventData",
    "ReactionDeletedEventData",
    "SpaceBatchUpdatedEventData",
    "SpaceUpdatedEventData",
    "Group",
    "HistoryState",
    "Icon",
    "MarkupSyntax",
    "MatchedUrl",
    "CreateMembershipRequest",
    "DeleteMembershipRequest",
    "GetMembershipRequest",
    "ListMembershipsRequest",
    "ListMembershipsResponse",
    "Membership",
    "UpdateMembershipRequest",
    "AccessoryWidget",
    "ActionResponse",
    "AttachedGif",
    "CardWithId",
    "CreateMessageNotificationOptions",
    "CreateMessageRequest",
    "DeleteMessageRequest",
    "Dialog",
    "DialogAction",
    "ForwardedMetadata",
    "GetMessageRequest",
    "ListMessagesRequest",
    "ListMessagesResponse",
    "Message",
    "QuotedMessageMetadata",
    "QuotedMessageSnapshot",
    "ReplaceMessageCardsRequest",
    "ReplaceMessageCardsResponse",
    "SearchMessageResult",
    "SearchMessagesRequest",
    "SearchMessagesResponse",
    "Thread",
    "ThreadMetadata",
    "UpdateMessageRequest",
    "CreateMessagePinRequest",
    "DeleteMessagePinRequest",
    "ListMessagePinsRequest",
    "ListMessagePinsResponse",
    "MessagePin",
    "CreateCustomEmojiRequest",
    "CreateReactionRequest",
    "CustomEmoji",
    "DeleteCustomEmojiRequest",
    "DeleteReactionRequest",
    "Emoji",
    "EmojiReactionSummary",
    "GetCustomEmojiRequest",
    "ListCustomEmojisRequest",
    "ListCustomEmojisResponse",
    "ListReactionsRequest",
    "ListReactionsResponse",
    "Reaction",
    "CreateSectionRequest",
    "DeleteSectionRequest",
    "ListSectionItemsRequest",
    "ListSectionItemsResponse",
    "ListSectionsRequest",
    "ListSectionsResponse",
    "MoveSectionItemRequest",
    "MoveSectionItemResponse",
    "PositionSectionRequest",
    "PositionSectionResponse",
    "Section",
    "SectionItem",
    "UpdateSectionRequest",
    "SlashCommand",
    "CompleteImportSpaceRequest",
    "CompleteImportSpaceResponse",
    "CreateSpaceRequest",
    "DeleteSpaceRequest",
    "FindDirectMessageRequest",
    "FindGroupChatsRequest",
    "FindGroupChatsResponse",
    "GetSpaceRequest",
    "ListSpacesRequest",
    "ListSpacesResponse",
    "SearchSpacesRequest",
    "SearchSpacesResponse",
    "Space",
    "UpdateSpaceRequest",
    "SpaceView",
    "GetSpaceEventRequest",
    "ListSpaceEventsRequest",
    "ListSpaceEventsResponse",
    "SpaceEvent",
    "GetSpaceNotificationSettingRequest",
    "SpaceNotificationSetting",
    "UpdateSpaceNotificationSettingRequest",
    "GetSpaceReadStateRequest",
    "SpaceReadState",
    "UpdateSpaceReadStateRequest",
    "SetUpSpaceRequest",
    "Step",
    "Steps",
    "AppendStreamMessageContentRequest",
    "CommitStreamMessageRequest",
    "CommitStreamMessageResponse",
    "CreateStreamMessageRequest",
    "DeleteStreamMessageRequest",
    "StreamContentChunk",
    "StreamMessage",
    "UpdateStreamMessageRequest",
    "SystemCommandMetadata",
    "GetThreadRequest",
    "ListThreadsRequest",
    "ListThreadsResponse",
    "UpdateThreadRequest",
    "GetThreadReadStateRequest",
    "ThreadReadState",
    "UpdateThreadReadStateRequest",
    "User",
    "WidgetMarkup",
)
