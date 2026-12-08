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

from google.cloud.chronicle_v1.types import rule

__protobuf__ = proto.module(
    package="google.cloud.chronicle.v1",
    manifest={
        "CuratedRulePrecision",
        "CuratedRule",
        "MitreTactic",
        "MitreTechnique",
    },
)


class CuratedRulePrecision(proto.Enum):
    r"""CuratedRulePrecision is an enum representing the precision
    level of CuratedRules.

    Values:
        CURATED_RULE_PRECISION_UNSPECIFIED (0):
            Unspecified precision.
        PRECISE (1):
            Precise rules tend to match relatively few
            events, but carry a higher significance.
        BROAD (2):
            Broad rules tend to match more events, but
            may be less significant.
    """

    CURATED_RULE_PRECISION_UNSPECIFIED = 0
    PRECISE = 1
    BROAD = 2


class CuratedRule(proto.Message):
    r"""Represents a rule authored by Chronicle's Google Cloud Threat
    Intelligence (GCTI).

    Attributes:
        name (str):
            Required. Full resource name for the curated
            rule. Format:

            projects/{project}/locations/{location}/instances/{instance}/curatedRules/{curatedRule}
        display_name (str):
            Output only. Unique display name of the
            curated rule.
        severity (google.cloud.chronicle_v1.types.Severity):
            Output only. The severity of the curated
            rule.
        metadata (MutableMapping[str, str]):
            Output only. Additional unstructured
            metadata.
        type_ (google.cloud.chronicle_v1.types.RuleType):
            Output only. User-facing type of the curated
            rule.
        precision (google.cloud.chronicle_v1.types.CuratedRulePrecision):
            Output only. Precision level of the curated
            rule.
        tactics (MutableSequence[google.cloud.chronicle_v1.types.MitreTactic]):
            Output only. Mitre tactics covered by the
            curated rule.
        techniques (MutableSequence[google.cloud.chronicle_v1.types.MitreTechnique]):
            Output only. Mitre techniques covered by the
            curated rule.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The timestamp of when the
            curated rule was last updated.
        curated_rule_set (str):
            Output only. The parent CuratedRuleSet that the rule is
            listed under. Format:
            projects/{project}/locations/{location}/instances/{instance}/curatedRuleSetCategories/{category}/curatedRuleSets/{rule_set}
        description (str):
            Output only. The description of the curated
            rule.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
    )
    severity: rule.Severity = proto.Field(
        proto.MESSAGE,
        number=3,
        message=rule.Severity,
    )
    metadata: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=4,
    )
    type_: rule.RuleType = proto.Field(
        proto.ENUM,
        number=5,
        enum=rule.RuleType,
    )
    precision: "CuratedRulePrecision" = proto.Field(
        proto.ENUM,
        number=6,
        enum="CuratedRulePrecision",
    )
    tactics: MutableSequence["MitreTactic"] = proto.RepeatedField(
        proto.MESSAGE,
        number=7,
        message="MitreTactic",
    )
    techniques: MutableSequence["MitreTechnique"] = proto.RepeatedField(
        proto.MESSAGE,
        number=8,
        message="MitreTechnique",
    )
    update_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=9,
        message=timestamp_pb2.Timestamp,
    )
    curated_rule_set: str = proto.Field(
        proto.STRING,
        number=10,
    )
    description: str = proto.Field(
        proto.STRING,
        number=11,
    )


class MitreTactic(proto.Message):
    r"""MitreTactic represents a MITRE ATT&CK tactic.

    Attributes:
        id (str):
            The ID of the tactic.
        display_name (str):
            The human-readable name of the tactic.
    """

    id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
    )


class MitreTechnique(proto.Message):
    r"""MitreTechnique represents a MITRE ATT&CK technique.

    Attributes:
        id (str):
            The ID of the technique.
        display_name (str):
            The human-readable name of the technique.
    """

    id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
