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
import google.protobuf.wrappers_pb2 as wrappers_pb2  # type: ignore
import proto  # type: ignore
from google.apps.script.type.calendar.types import calendar_addon_manifest
from google.apps.script.type.docs.types import docs_addon_manifest
from google.apps.script.type.drive.types import drive_addon_manifest
from google.apps.script.type.gmail.types import gmail_addon_manifest
from google.apps.script.type.sheets.types import sheets_addon_manifest
from google.apps.script.type.slides.types import slides_addon_manifest
from google.apps.script.type.types import script_manifest

__protobuf__ = proto.module(
    package="google.cloud.gsuiteaddons.v1",
    manifest={
        "GetAuthorizationRequest",
        "Authorization",
        "CreateDeploymentRequest",
        "ReplaceDeploymentRequest",
        "GetDeploymentRequest",
        "ListDeploymentsRequest",
        "ListDeploymentsResponse",
        "DeleteDeploymentRequest",
        "InstallDeploymentRequest",
        "UninstallDeploymentRequest",
        "GetInstallStatusRequest",
        "InstallStatus",
        "Deployment",
        "AddOns",
        "GetChatAppConfigRequest",
        "UpdateChatAppConfigRequest",
        "ChatAppConfig",
        "InteractiveFeatureConfig",
        "ConnectionConfig",
        "HttpEndpointConfig",
        "HttpPerEventEndpointConfig",
        "AppsScriptEndpointConfig",
        "AppsScriptPerEventEndpointConfig",
        "CloudPubSubEndpointConfig",
        "DialogflowEndpointConfig",
        "AppCommand",
        "UrlPattern",
        "AgenticConfig",
    },
)


class GetAuthorizationRequest(proto.Message):
    r"""Request message to get Google Workspace add-ons authorization
    information.

    Attributes:
        name (str):
            Required. Name of the project for which to get the Google
            Workspace add-ons authorization information.

            Example: ``projects/my_project/authorization``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=2,
    )


class Authorization(proto.Message):
    r"""The authorization information used when invoking deployment
    endpoints.

    Attributes:
        name (str):
            The canonical full name of this resource. Example:
            ``projects/123/authorization``
        service_account_email (str):
            The email address of the service account used
            to authenticate requests to add-on callback
            endpoints.
        oauth_client_id (str):
            The OAuth client ID used to obtain OAuth
            access tokens for a user on the add-on's behalf.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    service_account_email: str = proto.Field(
        proto.STRING,
        number=2,
    )
    oauth_client_id: str = proto.Field(
        proto.STRING,
        number=3,
    )


class CreateDeploymentRequest(proto.Message):
    r"""Request message to create a deployment.

    Attributes:
        parent (str):
            Required. Name of the project in which to create the
            deployment.

            Example: ``projects/my_project``.
        deployment_id (str):
            Required. The id to use for this deployment. The full name
            of the created resource will be
            ``projects/<project_number>/deployments/<deployment_id>``.
        deployment (google.cloud.gsuiteaddons_v1.types.Deployment):
            Required. The deployment to create
            (deployment.name cannot be set).
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    deployment_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    deployment: "Deployment" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Deployment",
    )


class ReplaceDeploymentRequest(proto.Message):
    r"""Request message to create or replace a deployment.

    Attributes:
        deployment (google.cloud.gsuiteaddons_v1.types.Deployment):
            Required. The deployment to create or
            replace.
    """

    deployment: "Deployment" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Deployment",
    )


class GetDeploymentRequest(proto.Message):
    r"""Request message to get a deployment.

    Attributes:
        name (str):
            Required. The full resource name of the deployment to get.

            Example: ``projects/my_project/deployments/my_deployment``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListDeploymentsRequest(proto.Message):
    r"""Request message to list deployments for a project.

    Attributes:
        parent (str):
            Required. Name of the project in which to create the
            deployment.

            Example: ``projects/my_project``.
        page_size (int):
            The maximum number of deployments to return.
            The service may return fewer than this value. If
            unspecified, at most 1000 deployments will be
            returned. The maximum value is 1000; values
            above 1000 will be coerced to 1000.
        page_token (str):
            A page token, received from a previous ``ListDeployments``
            call. Provide this to retrieve the subsequent page.

            When paginating, all other parameters provided to
            ``ListDeployments`` must match the call that provided the
            page token.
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


class ListDeploymentsResponse(proto.Message):
    r"""Response message to list deployments.

    Attributes:
        deployments (MutableSequence[google.cloud.gsuiteaddons_v1.types.Deployment]):
            The list of deployments for the given
            project.
        next_page_token (str):
            A token, which can be sent as ``page_token`` to retrieve the
            next page. If this field is omitted, there are no subsequent
            pages.
    """

    @property
    def raw_page(self):
        return self

    deployments: MutableSequence["Deployment"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="Deployment",
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class DeleteDeploymentRequest(proto.Message):
    r"""Request message to delete a deployment.

    Attributes:
        name (str):
            Required. The full resource name of the deployment to
            delete.

            Example: ``projects/my_project/deployments/my_deployment``.
        etag (str):
            The etag of the deployment to delete.
            If this is provided, it must match the server's
            etag.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    etag: str = proto.Field(
        proto.STRING,
        number=2,
    )


class InstallDeploymentRequest(proto.Message):
    r"""Request message to install a developer mode deployment.

    Attributes:
        name (str):
            Required. The full resource name of the deployment to
            install.

            Example: ``projects/my_project/deployments/my_deployment``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class UninstallDeploymentRequest(proto.Message):
    r"""Request message to uninstall a developer mode deployment.

    Attributes:
        name (str):
            Required. The full resource name of the deployment to
            install.

            Example: ``projects/my_project/deployments/my_deployment``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class GetInstallStatusRequest(proto.Message):
    r"""Request message to get the install status of a developer mode
    deployment.

    Attributes:
        name (str):
            Required. The full resource name of the deployment.

            Example:
            ``projects/my_project/deployments/my_deployment/installStatus``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class InstallStatus(proto.Message):
    r"""Developer mode install status of a deployment

    Attributes:
        name (str):
            The canonical full resource name of the deployment install
            status.

            Example:
            ``projects/123/deployments/my_deployment/installStatus``.
        installed (google.protobuf.wrappers_pb2.BoolValue):
            True if the deployment is installed for the
            user
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    installed: wrappers_pb2.BoolValue = proto.Field(
        proto.MESSAGE,
        number=2,
        message=wrappers_pb2.BoolValue,
    )


class Deployment(proto.Message):
    r"""A Google Workspace add-on deployment

    Attributes:
        name (str):
            The deployment resource name. Example:
            projects/123/deployments/my_deployment.
        oauth_scopes (MutableSequence[str]):
            The list of Google OAuth scopes for which to
            request consent from the end user before
            executing an add-on endpoint.
        add_ons (google.cloud.gsuiteaddons_v1.types.AddOns):
            The Google Workspace add-on configuration.
        etag (str):
            This value is computed by the server based on
            the version of the deployment in storage, and
            may be sent on update and delete requests to
            ensure the client has an up-to-date value before
            proceeding.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    oauth_scopes: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )
    add_ons: "AddOns" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="AddOns",
    )
    etag: str = proto.Field(
        proto.STRING,
        number=5,
    )


class AddOns(proto.Message):
    r"""A Google Workspace add-on configuration.

    Attributes:
        common (google.apps.script.type.types.CommonAddOnManifest):
            Configuration that is common across all
            Google Workspace add-ons.
        gmail (google.apps.script.type.gmail.types.GmailAddOnManifest):
            Gmail add-on configuration.
        drive (google.apps.script.type.drive.types.DriveAddOnManifest):
            Drive add-on configuration.
        calendar (google.apps.script.type.calendar.types.CalendarAddOnManifest):
            Calendar add-on configuration.
        docs (google.apps.script.type.docs.types.DocsAddOnManifest):
            Docs add-on configuration.
        sheets (google.apps.script.type.sheets.types.SheetsAddOnManifest):
            Sheets add-on configuration.
        slides (google.apps.script.type.slides.types.SlidesAddOnManifest):
            Slides add-on configuration.
        http_options (google.apps.script.type.types.HttpOptions):
            Options for sending requests to add-on HTTP
            endpoints
    """

    common: script_manifest.CommonAddOnManifest = proto.Field(
        proto.MESSAGE,
        number=1,
        message=script_manifest.CommonAddOnManifest,
    )
    gmail: gmail_addon_manifest.GmailAddOnManifest = proto.Field(
        proto.MESSAGE,
        number=2,
        message=gmail_addon_manifest.GmailAddOnManifest,
    )
    drive: drive_addon_manifest.DriveAddOnManifest = proto.Field(
        proto.MESSAGE,
        number=5,
        message=drive_addon_manifest.DriveAddOnManifest,
    )
    calendar: calendar_addon_manifest.CalendarAddOnManifest = proto.Field(
        proto.MESSAGE,
        number=6,
        message=calendar_addon_manifest.CalendarAddOnManifest,
    )
    docs: docs_addon_manifest.DocsAddOnManifest = proto.Field(
        proto.MESSAGE,
        number=7,
        message=docs_addon_manifest.DocsAddOnManifest,
    )
    sheets: sheets_addon_manifest.SheetsAddOnManifest = proto.Field(
        proto.MESSAGE,
        number=8,
        message=sheets_addon_manifest.SheetsAddOnManifest,
    )
    slides: slides_addon_manifest.SlidesAddOnManifest = proto.Field(
        proto.MESSAGE,
        number=10,
        message=slides_addon_manifest.SlidesAddOnManifest,
    )
    http_options: script_manifest.HttpOptions = proto.Field(
        proto.MESSAGE,
        number=15,
        message=script_manifest.HttpOptions,
    )


class GetChatAppConfigRequest(proto.Message):
    r"""Request message to get the Chat app configuration.

    Attributes:
        name (str):
            Required. Resource name of the Chat app configuration.

            Format: ``projects/{project}/chatAppConfig``, where
            ``{project}`` is the Google Cloud project number.
        view (google.cloud.gsuiteaddons_v1.types.GetChatAppConfigRequest.ChatAppConfigView):
            Optional. The view of the ChatAppConfig to return. If
            unspecified, defaults to ``BASIC``.
    """

    class ChatAppConfigView(proto.Enum):
        r"""A view that specifies which fields should be populated in the
        ChatAppConfig resource.

        Values:
            CHAT_APP_CONFIG_VIEW_UNSPECIFIED (0):
                The default or unset value. Defaults to ``BASIC``.
            BASIC (1):
                Populates only the basic metadata about the
                app configuration, without the interactive
                feature configuration. This is the default
                value.
            FULL (2):
                Populates all the fields including the
                interactive feature configurations.
        """

        CHAT_APP_CONFIG_VIEW_UNSPECIFIED = 0
        BASIC = 1
        FULL = 2

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    view: ChatAppConfigView = proto.Field(
        proto.ENUM,
        number=2,
        enum=ChatAppConfigView,
    )


class UpdateChatAppConfigRequest(proto.Message):
    r"""Request message for UpdateChatAppConfig.

    Attributes:
        chat_app_config (google.cloud.gsuiteaddons_v1.types.ChatAppConfig):
            Required. The app configuration to update.
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. The list of fields to update.

            If omitted, only the fields with non-empty
            values in the provided Chat app configuration
            are updated.
    """

    chat_app_config: "ChatAppConfig" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="ChatAppConfig",
    )
    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=2,
        message=field_mask_pb2.FieldMask,
    )


class ChatAppConfig(proto.Message):
    r"""Represents the configuration of a Google Chat app built as a
    Google Workspace add-on.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Required. Identifier. Resource name of the Chat app
            configuration.

            Format: ``projects/{project}/chatAppConfig``, where
            ``{project}`` is the Google Cloud project number.
        display_name (str):
            Required. The display name of the Chat app.
            Length should be between 3 and 25 characters.
        avatar_uri (str):
            Optional. The URL for the app's avatar image.
            Must be an HTTPS URL that hosts a square (aspect
            ratio of 1:1) PNG image. Recommended minimum
            size:

            256 by 256 pixels. A default app avatar will be
            used if not specified.

            This field is a member of `oneof`_ ``_avatar_uri``.
        description (str):
            Required. A short description of the Chat
            app. Should be between 1 and 40 characters.
        state (google.cloud.gsuiteaddons_v1.types.ChatAppConfig.AppState):
            Optional. The state of the app. Defaults to ``ACTIVE`` if
            not specified.

            This field is a member of `oneof`_ ``_state``.
        interactive_feature_config (google.cloud.gsuiteaddons_v1.types.InteractiveFeatureConfig):
            Optional. The settings for interactive
            features of the app. If this is not provided,
            the app will be non-interactive, meaning that it
            can use the Chat API, but users can't interact
            with the app.
        error_logging_enabled (bool):
            Optional. Whether to log errors to Cloud Logging. Defaults
            to ``false`` if not specified.

            This field is a member of `oneof`_ ``_error_logging_enabled``.
        markup_syntax (google.cloud.gsuiteaddons_v1.types.ChatAppConfig.MarkupSyntax):
            Optional. The default markup syntax for messages sent or
            read by this Chat app. Defaults to
            ``MARKUP_SYNTAX_MARKDOWN`` if not specified.

            This field is a member of `oneof`_ ``_markup_syntax``.
    """

    class AppState(proto.Enum):
        r"""The current state of the Chat app.

        Values:
            APP_STATE_UNSPECIFIED (0):
                Default value. Unspecified.
            ACTIVE (1):
                Maps to LIVE in the Chat API configuration
                page. The app is active, it can be found and
                used by people with visibility.
            DISABLED (2):
                The app is disabled, it can no longer be
                found by anyone, and nobody can talk to the app
                any more.
        """

        APP_STATE_UNSPECIFIED = 0
        ACTIVE = 1
        DISABLED = 2

    class MarkupSyntax(proto.Enum):
        r"""The markup syntax used to format message text for this Chat
        app.

        Values:
            MARKUP_SYNTAX_UNSPECIFIED (0):
                Default value. Unspecified. Existing Chat apps created
                before ``markup_syntax`` was introduced have this value and
                use ``MARKUP_SYNTAX_CHAT`` until explicitly updated.
            MARKUP_SYNTAX_CHAT (1):
                Uses Google Chat's markup syntax.
                See
                https://developers.google.com/workspace/chat/format-messages#format-texts
                for more information.
            MARKUP_SYNTAX_MARKDOWN (2):
                Uses Markdown syntax. This syntax is based on the
                `CommonMark <https://commonmark.org/help/>`__ specification,
                with additional extensions. See
                https://developers.google.com/workspace/chat/format-messages#format-texts
                for more information.
        """

        MARKUP_SYNTAX_UNSPECIFIED = 0
        MARKUP_SYNTAX_CHAT = 1
        MARKUP_SYNTAX_MARKDOWN = 2

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
    )
    avatar_uri: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    description: str = proto.Field(
        proto.STRING,
        number=4,
    )
    state: AppState = proto.Field(
        proto.ENUM,
        number=5,
        optional=True,
        enum=AppState,
    )
    interactive_feature_config: "InteractiveFeatureConfig" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="InteractiveFeatureConfig",
    )
    error_logging_enabled: bool = proto.Field(
        proto.BOOL,
        number=7,
        optional=True,
    )
    markup_syntax: MarkupSyntax = proto.Field(
        proto.ENUM,
        number=8,
        optional=True,
        enum=MarkupSyntax,
    )


class InteractiveFeatureConfig(proto.Message):
    r"""Settings for the `interactive
    features <https://developers.google.com/workspace/chat/interact-users-overview>`__
    of the app.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        supports_multiuser_spaces (bool):
            Optional. Whether the app can be added to 1:1 human DMs,
            group chats and spaces. Defaults to ``false`` if not
            specified.

            This field is a member of `oneof`_ ``_supports_multiuser_spaces``.
        connection_config (google.cloud.gsuiteaddons_v1.types.ConnectionConfig):
            Required. How the app receives events from
            Google Chat.
        app_commands (MutableSequence[google.cloud.gsuiteaddons_v1.types.AppCommand]):
            Optional. Configuration for app commands.
        url_patterns (MutableSequence[google.cloud.gsuiteaddons_v1.types.UrlPattern]):
            Optional. Configuration for link previews.
        allowlisted_testing_principals (MutableSequence[str]):
            Optional. The email addresses of users and
            groups in your Google Workspace domain who can
            find and use the app.
        agentic_config (google.cloud.gsuiteaddons_v1.types.AgenticConfig):
            Optional. Configuration for agentic features
            of the Chat app.
    """

    supports_multiuser_spaces: bool = proto.Field(
        proto.BOOL,
        number=1,
        optional=True,
    )
    connection_config: "ConnectionConfig" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="ConnectionConfig",
    )
    app_commands: MutableSequence["AppCommand"] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message="AppCommand",
    )
    url_patterns: MutableSequence["UrlPattern"] = proto.RepeatedField(
        proto.MESSAGE,
        number=4,
        message="UrlPattern",
    )
    allowlisted_testing_principals: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=5,
    )
    agentic_config: "AgenticConfig" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="AgenticConfig",
    )


class ConnectionConfig(proto.Message):
    r"""How the app receives events.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        http_endpoint_config (google.cloud.gsuiteaddons_v1.types.HttpEndpointConfig):
            HTTP endpoint configuration.

            This field is a member of `oneof`_ ``config``.
        apps_script_endpoint_config (google.cloud.gsuiteaddons_v1.types.AppsScriptEndpointConfig):
            Apps Script deployment configuration.

            This field is a member of `oneof`_ ``config``.
        cloud_pub_sub_endpoint_config (google.cloud.gsuiteaddons_v1.types.CloudPubSubEndpointConfig):
            Pub/Sub topic configuration.

            This field is a member of `oneof`_ ``config``.
        dialogflow_endpoint_config (google.cloud.gsuiteaddons_v1.types.DialogflowEndpointConfig):
            Dialogflow configuration.

            This field is a member of `oneof`_ ``config``.
    """

    http_endpoint_config: "HttpEndpointConfig" = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="config",
        message="HttpEndpointConfig",
    )
    apps_script_endpoint_config: "AppsScriptEndpointConfig" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="config",
        message="AppsScriptEndpointConfig",
    )
    cloud_pub_sub_endpoint_config: "CloudPubSubEndpointConfig" = proto.Field(
        proto.MESSAGE,
        number=3,
        oneof="config",
        message="CloudPubSubEndpointConfig",
    )
    dialogflow_endpoint_config: "DialogflowEndpointConfig" = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="config",
        message="DialogflowEndpointConfig",
    )


class HttpEndpointConfig(proto.Message):
    r"""HTTP endpoint configuration.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        common_url (str):
            Optional. The HTTPS URL to which Google Chat
            sends all interactive events.

            This field is a member of `oneof`_ ``config``.
        per_event_endpoint_config (google.cloud.gsuiteaddons_v1.types.HttpPerEventEndpointConfig):
            Optional. Separate HTTPS URLs to which Google
            Chat sends each type of interactive event.

            This field is a member of `oneof`_ ``config``.
    """

    common_url: str = proto.Field(
        proto.STRING,
        number=1,
        oneof="config",
    )
    per_event_endpoint_config: "HttpPerEventEndpointConfig" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="config",
        message="HttpPerEventEndpointConfig",
    )


class HttpPerEventEndpointConfig(proto.Message):
    r"""HTTP endpoint configuration for specific event types.

    Attributes:
        app_command_endpoint (str):
            Required. HTTPS URL endpoint for app command
            events.
        added_to_space_endpoint (str):
            Required. HTTPS URL endpoint for added to
            space events.
        message_endpoint (str):
            Required. HTTPS URL endpoint for message
            events.
        removed_from_space_endpoint (str):
            Required. HTTPS URL endpoint for removed from
            space events.
    """

    app_command_endpoint: str = proto.Field(
        proto.STRING,
        number=1,
    )
    added_to_space_endpoint: str = proto.Field(
        proto.STRING,
        number=2,
    )
    message_endpoint: str = proto.Field(
        proto.STRING,
        number=3,
    )
    removed_from_space_endpoint: str = proto.Field(
        proto.STRING,
        number=4,
    )


class AppsScriptEndpointConfig(proto.Message):
    r"""Apps Script endpoint configuration.

    Attributes:
        deployment_id (str):
            Required. The Apps Script deployment ID.
        per_event_endpoint_config (google.cloud.gsuiteaddons_v1.types.AppsScriptPerEventEndpointConfig):
            Optional. The names of the Apps Script
            functions that Google Chat calls for each type
            of interactive event. If not specified, Chat
            calls the default function for each event type.
    """

    deployment_id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    per_event_endpoint_config: "AppsScriptPerEventEndpointConfig" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="AppsScriptPerEventEndpointConfig",
    )


class AppsScriptPerEventEndpointConfig(proto.Message):
    r"""Apps Script endpoint configuration for specific event types.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        app_command_endpoint (str):
            Optional. Function name for app command events. If not
            specified, the default ``onAppCommand`` function name will
            be used.

            This field is a member of `oneof`_ ``_app_command_endpoint``.
        added_to_space_endpoint (str):
            Optional. Function name for added to space events. If not
            specified, the default ``onAddedToSpace`` function name will
            be used.

            This field is a member of `oneof`_ ``_added_to_space_endpoint``.
        message_endpoint (str):
            Optional. Function name for message events. If not
            specified, the default ``onMessage`` function name will be
            used.

            This field is a member of `oneof`_ ``_message_endpoint``.
        removed_from_space_endpoint (str):
            Optional. Function name for removed from space events. If
            not specified, the default ``onRemovedFromSpace`` function
            name will be used.

            This field is a member of `oneof`_ ``_removed_from_space_endpoint``.
    """

    app_command_endpoint: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    added_to_space_endpoint: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    message_endpoint: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    removed_from_space_endpoint: str = proto.Field(
        proto.STRING,
        number=4,
        optional=True,
    )


class CloudPubSubEndpointConfig(proto.Message):
    r"""Pub/Sub endpoint configuration.

    Attributes:
        topic (str):
            Required. The Pub/Sub topic to which Google Chat publishes
            all interactive events. The topic must be in the same Google
            Cloud project as the app, and Chat must have permission to
            publish messages to the topic. For details, see `Build a
            Google Chat app with
            Pub/Sub <https://developers.google.com/workspace/chat/quickstart/pub-sub#configure-chat-app>`__.

            Format: ``projects/{project}/topics/{topic}``
    """

    topic: str = proto.Field(
        proto.STRING,
        number=1,
    )


class DialogflowEndpointConfig(proto.Message):
    r"""Dialogflow endpoint configuration.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        dialogflow_edition (google.cloud.gsuiteaddons_v1.types.DialogflowEndpointConfig.DialogflowEdition):
            Required. The Dialogflow edition.
        agent (str):
            Optional. The Dialogflow CX agent or environment name.
            Required for Dialogflow CX. Do not set for Dialogflow ES.

            Format:
            ``projects/{project}/locations/{location}/agents/{agent}``
            or
            ``projects/{project}/locations/{location}/agents/{agent}/environments/{environment}``.

            This field is a member of `oneof`_ ``_agent``.
    """

    class DialogflowEdition(proto.Enum):
        r"""Dialogflow edition type.

        Values:
            DIALOGFLOW_EDITION_UNSPECIFIED (0):
                Default value. Unspecified.
            ES (1):
                Dialogflow ES edition. To use this edition, a
                Dialogflow ES agent must exist in the same
                Google Cloud project as the app. Google Chat
                sends all interactive events to that agent.
            CX (2):
                Dialogflow CX edition. To use this edition, a Dialogflow CX
                agent must exist in the same Google Cloud project as the app
                and be specified in the ``agent`` field. Google Chat sends
                all interactive events to that agent.
        """

        DIALOGFLOW_EDITION_UNSPECIFIED = 0
        ES = 1
        CX = 2

    dialogflow_edition: DialogflowEdition = proto.Field(
        proto.ENUM,
        number=1,
        enum=DialogflowEdition,
    )
    agent: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )


class AppCommand(proto.Message):
    r"""Configuration for an `app
    command <https://developers.google.com/workspace/chat/commands>`__.

    Attributes:
        command_type (google.cloud.gsuiteaddons_v1.types.AppCommand.CommandType):
            Required. The type of this command.
        command_id (int):
            Required. The ID of the command (1-1000).
            Must be unique within the app.
        command (str):
            Optional. The name of the command. Required for
            SLASH_COMMAND, do not set for other command types. Must
            start with a "/", e.g., "/command".
        display_name (str):
            Optional. The user-friendly display name of the command.
            Required for MESSAGE_ACTION and QUICK_COMMAND, do not set
            for SLASH_COMMAND.
        description (str):
            Required. A short description of the command.
        dialog_enabled (bool):
            Optional. Whether this command should trigger a dialog.
            Defaults to ``false``, if not specified.
        loading_notification_message (str):
            Optional. A notification to be sent to the user when they
            trigger the message action. Only supported for
            MESSAGE_ACTION commands.
    """

    class CommandType(proto.Enum):
        r"""The type of the App Command.

        Values:
            COMMAND_TYPE_UNSPECIFIED (0):
                Default value. Unspecified.
            SLASH_COMMAND (1):
                A command invoked by typing a '/' followed by
                the command name. It may accept additional
                arguments in the message text.
            QUICK_COMMAND (2):
                A quick command invoked from the message
                compose context menu. Quick commands do not
                accept additional arguments.
            MESSAGE_ACTION (3):
                A command invoked from a message context
                menu.
        """

        COMMAND_TYPE_UNSPECIFIED = 0
        SLASH_COMMAND = 1
        QUICK_COMMAND = 2
        MESSAGE_ACTION = 3

    command_type: CommandType = proto.Field(
        proto.ENUM,
        number=1,
        enum=CommandType,
    )
    command_id: int = proto.Field(
        proto.INT32,
        number=2,
    )
    command: str = proto.Field(
        proto.STRING,
        number=3,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=4,
    )
    description: str = proto.Field(
        proto.STRING,
        number=5,
    )
    dialog_enabled: bool = proto.Field(
        proto.BOOL,
        number=6,
    )
    loading_notification_message: str = proto.Field(
        proto.STRING,
        number=7,
    )


class UrlPattern(proto.Message):
    r"""Configuration for a `link
    preview <https://developers.google.com/workspace/chat/preview-links>`__.

    Attributes:
        host_pattern (str):
            Required. The domain to match. Match a specific subdomain,
            like "subdomain.example.com", or an entire domain by
            including an asterisk (*) as a leading wildcard character.
            For example, "*.example.com" matches
            "https://subdomain.example.com" and
            "https://any.number.of.subdomains.example.com".
        path_prefix (str):
            Optional. Path prefix appended to the host
            pattern. If blank, matches all URLs in the host
            pattern. For example, when paired with the host
            pattern "subdomain.example.com", specify "path/"
            to match page URLs that begin with
            "https://subdomain.example.com/path/".
    """

    host_pattern: str = proto.Field(
        proto.STRING,
        number=1,
    )
    path_prefix: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AgenticConfig(proto.Message):
    r"""Configuration for agentic features of the Chat app.

    Attributes:
        is_agentic (bool):
            Optional. Whether the app is declared as an agentic app.
            Defaults to ``false`` if not specified.
    """

    is_agentic: bool = proto.Field(
        proto.BOOL,
        number=1,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
