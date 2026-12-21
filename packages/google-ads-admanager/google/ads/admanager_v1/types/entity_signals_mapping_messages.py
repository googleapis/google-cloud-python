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
    package="google.ads.admanager.v1",
    manifest={
        "EntitySignalsMapping",
    },
)


class EntitySignalsMapping(proto.Message):
    r"""The ``EntitySignalsMapping`` resource.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        audience_segment (str):
            The resource name of an
            [AudienceSegment][google.ads.admanager.v1.AudienceSegment]
            that this mapping belongs to. Format:
            ``networks/{network_code}/audienceSegments/{audience_segment_id}``

            This field is a member of `oneof`_ ``entity_name``.
        content_bundle (str):
            The resource name of a
            [ContentBundle][google.ads.admanager.v1.ContentBundle] that
            this mapping belongs to. Format:
            ``networks/{network_code}/contentBundles/{content_bundle_id}``

            This field is a member of `oneof`_ ``entity_name``.
        custom_targeting_value (str):
            The resource name of a
            [CustomTargetingValue][google.ads.admanager.v1.CustomTargetingValue]
            that this mapping belongs to. Format:
            ``networks/{network_code}/customTargetingValues/{custom_targeting_value_id}``

            This field is a member of `oneof`_ ``entity_name``.
        name (str):
            Identifier. The resource name of the
            ``EntitySignalsMapping``. Format:
            ``networks/{network_code}/entitySignalsMappings/{entity_signals_mapping_id}``
        taxonomy_categories (MutableSequence[str]):
            Optional. The resource names of the
            [TaxonomyCategory][google.ads.admanager.v1.TaxonomyCategory]
            that are associated with the referencing entity. Format:
            ``networks/{network_code}/taxonomyCategories/{taxonomyCategoryId}``
    """

    audience_segment: str = proto.Field(
        proto.STRING,
        number=10,
        oneof="entity_name",
    )
    content_bundle: str = proto.Field(
        proto.STRING,
        number=11,
        oneof="entity_name",
    )
    custom_targeting_value: str = proto.Field(
        proto.STRING,
        number=12,
        oneof="entity_name",
    )
    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    taxonomy_categories: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=13,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
