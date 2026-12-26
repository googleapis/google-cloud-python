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
from google.apps.card_v1.types import card

__protobuf__ = proto.module(
    package="google.chat.v1",
    manifest={
        "Icon",
    },
)


class Icon(proto.Message):
    r"""An icon displayed in a prompt or thread.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        alt_text (str):
            Optional. The alternative text of this icon
            that's used for accessibility.
        material_icon (google.apps.card_v1.types.MaterialIcon):
            Displays one of the `Google Material
            Icons <https://fonts.google.com/icons>`__.

            For example, to display a `checkbox
            icon <https://fonts.google.com/icons?selected=Material%20Symbols%20Outlined%3Acheck_box%3AFILL%400%3Bwght%40400%3BGRAD%400%3Bopsz%4048>`__,
            use

            ::

               "material_icon": {
                 "name": "check_box"
               }

            This field is a member of `oneof`_ ``icons``.
    """

    alt_text: str = proto.Field(
        proto.STRING,
        number=1,
    )
    material_icon: card.MaterialIcon = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="icons",
        message=card.MaterialIcon,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
