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

from google.apps.script.type.types import extension_point

__protobuf__ = proto.module(
    package="google.apps.script.type.meet",
    manifest={
        "MeetAddOnManifest",
        "Web",
    },
)


class MeetAddOnManifest(proto.Message):
    r"""Meet add-on manifest.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        homepage_trigger (google.apps.script.type.types.HomepageExtensionPoint):
            If present, this overrides the configuration from
            ``addOns.common.homepageTrigger``.
        web (google.apps.script.type.meet.types.Web):
            Details for addons that enhance the Meet web
            client.
        terms_uri (str):
            A link to the terms of service for the
            add-on, if any should be shown.

            This field is a member of `oneof`_ ``_terms_uri``.
        supports_collaboration (bool):
            Whether the addon supports collaboration or
            inviting others into the addon experience.
    """

    homepage_trigger: extension_point.HomepageExtensionPoint = proto.Field(
        proto.MESSAGE,
        number=2,
        message=extension_point.HomepageExtensionPoint,
    )
    web: "Web" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Web",
    )
    terms_uri: str = proto.Field(
        proto.STRING,
        number=6,
        optional=True,
    )
    supports_collaboration: bool = proto.Field(
        proto.BOOL,
        number=7,
    )


class Web(proto.Message):
    r"""Details for addons that enhance the Meet web client.

    Attributes:
        side_panel_uri (str):
            The URI for the side panel iframe.
        side_panel_url (str):
            The URL for the side panel iframe.
        main_stage_uri (str):
            The URI for the "main stage" iframe.
        supports_screen_sharing (bool):
            Whether the addon supports screen sharing the
            main stage.
        supports_collaboration (bool):
            Whether the addon supports collaboration or
            inviting others into the addon experience. This
            field is deprecated now, please use the top
            level field in MeetAddOnManifest.
        supports_pop_out (bool):
            Whether the addon supports popping out to a
            browser PiP experience.
        host_origins (MutableSequence[str]):
            Deprecated, legacy name. Origins that should be added to the
            frame-src property of the iframe containing the third party
            site. Use add_on_origins instead.
        add_on_origins (MutableSequence[str]):
            Origins that should be added to the frame-src
            property of the iframe containing the third
            party site.
        open_state (google.apps.script.type.meet.types.Web.State):
            The initial state when the addon is opened.
        supports_collaboration_host_controls (bool):
            Whether the collaboration add-on supports
            host controls.
        logo_url (str):
            The URL of the logo to be displayed for the
            addon. If not specified, the logo defaults to
            the logo in the common section of the manifest.
        dark_mode_logo_url (str):
            A dark mode version of the logo_url.
        display_flow (google.apps.script.type.meet.types.Web.DisplayFlow):
            The display flow the add-on will follow when
            launched.
    """

    class State(proto.Enum):
        r"""Enum for specifying initial addon opening state.

        Values:
            STATE_UNSPECIFIED (0):
                Initial state has not been specified with the
                addon.
            SIDE_PANEL_ONLY (1):
                The addon opens with only the side panel
                active.
            MAIN_STAGE_ONLY (2):
                The addon opens with only the main stage
                active.
            SIDE_PANEL_AND_MAIN_STAGE (3):
                The addon opens with both the side panel and
                the main stage active.
        """

        STATE_UNSPECIFIED = 0
        SIDE_PANEL_ONLY = 1
        MAIN_STAGE_ONLY = 2
        SIDE_PANEL_AND_MAIN_STAGE = 3

    class DisplayFlow(proto.Enum):
        r"""Enum for specifying the display flow the add-on will follow
        when launched

        Values:
            DISPLAY_FLOW_UNSPECIFIED (0):
                Display flow has not been specified.
            FOCUS (1):
                Add-on should launch in the "focus" display
                flow.
            AUGMENT (2):
                Add-on should launch in the "augment" display
                flow.
        """

        DISPLAY_FLOW_UNSPECIFIED = 0
        FOCUS = 1
        AUGMENT = 2

    side_panel_uri: str = proto.Field(
        proto.STRING,
        number=1,
    )
    side_panel_url: str = proto.Field(
        proto.STRING,
        number=12,
    )
    main_stage_uri: str = proto.Field(
        proto.STRING,
        number=2,
    )
    supports_screen_sharing: bool = proto.Field(
        proto.BOOL,
        number=3,
    )
    supports_collaboration: bool = proto.Field(
        proto.BOOL,
        number=4,
    )
    supports_pop_out: bool = proto.Field(
        proto.BOOL,
        number=5,
    )
    host_origins: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=6,
    )
    add_on_origins: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=11,
    )
    open_state: State = proto.Field(
        proto.ENUM,
        number=7,
        enum=State,
    )
    supports_collaboration_host_controls: bool = proto.Field(
        proto.BOOL,
        number=8,
    )
    logo_url: str = proto.Field(
        proto.STRING,
        number=9,
    )
    dark_mode_logo_url: str = proto.Field(
        proto.STRING,
        number=13,
    )
    display_flow: DisplayFlow = proto.Field(
        proto.ENUM,
        number=10,
        enum=DisplayFlow,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
