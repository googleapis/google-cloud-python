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

from google.cloud.chronicle_v1.types import curated_rule, featured_content_metadata

__protobuf__ = proto.module(
    package="google.cloud.chronicle.v1",
    manifest={
        "RuleEntitlement",
        "FeaturedContentRule",
        "ListFeaturedContentRulesRequest",
        "ListFeaturedContentRulesResponse",
        "RuleSet",
    },
)


class RuleEntitlement(proto.Enum):
    r"""Represents the rule entitlement for FeaturedContentRule.

    Values:
        RULE_ENTITLEMENT_UNSPECIFIED (0):
            Unspecified entitlement.
        ENTERPRISE (1):
            Enterprise entitlement.
        ENTERPRISE_PLUS (2):
            Enterprise Plus entitlement.
    """

    RULE_ENTITLEMENT_UNSPECIFIED = 0
    ENTERPRISE = 1
    ENTERPRISE_PLUS = 2


class FeaturedContentRule(proto.Message):
    r"""FeaturedContentRule resource.
    Next ID: 16

    Attributes:
        name (str):
            Identifier. Full resource name for the FeaturedContentRule.
            Format:
            projects/{project}/locations/{location}/instances/{instance}/contentHub/featuredContentRules/{featured_content_rule}
        content_metadata (google.cloud.chronicle_v1.types.FeaturedContentMetadata):
            Output only. Metadata for all teams.
        curated_rule_content (google.cloud.chronicle_v1.types.CuratedRule):
            Optional. The curated rule content.
        rule_text (str):
            Output only. Rule text.
        rule_text_hidden (bool):
            Indicates if the curated rule text is hidden
            because rule is private or customer is missing
            entitlements.
        rule_assumption (str):
            Output only. The assumption of the rule.
        severity (google.cloud.chronicle_v1.types.FeaturedContentRule.RuleSeverity):
            Output only. The severity of the rule.
        alerting_status_enabled (bool):
            Alerting status for the curated rule.
        live_status_enabled (bool):
            Live status for the curated rule.
        rule_entitlement (google.cloud.chronicle_v1.types.RuleEntitlement):
            Indicates the entitlement of the curated
            rule.
        category_id (str):
            Output only. The category pack ID of the
            curated rule.
        rule_set (google.cloud.chronicle_v1.types.RuleSet):
            Output only. The rule set information for the
            curated rule.
        private_rule (bool):
            Output only. Indicates if the curated rule is
            private. If rule is marked as private, the rule
            text will be hidden.
        missing_entitlements (bool):
            Output only. Indicates if the customer is
            missing entitlements. If customer is missing
            entitlements, the rule text will be hidden.
        non_upgradable (bool):
            Output only. Indicates if the rule is
            non-upgradable to Chronicle tiers. If rule is
            non-upgradable, the rule text will be hidden.
    """

    class RuleSeverity(proto.Enum):
        r"""RuleSeverity is an enum representing the severity of the
        rule.

        Values:
            RULE_SEVERITY_UNSPECIFIED (0):
                Unspecified severity.
            LOW (1):
                Rule is set to low severity.
            MEDIUM (2):
                Rule is set to medium severity.
            HIGH (3):
                Rule is set to high severity.
            CRITICAL (4):
                Rule is set to critical severity.
        """

        RULE_SEVERITY_UNSPECIFIED = 0
        LOW = 1
        MEDIUM = 2
        HIGH = 3
        CRITICAL = 4

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    content_metadata: featured_content_metadata.FeaturedContentMetadata = proto.Field(
        proto.MESSAGE,
        number=2,
        message=featured_content_metadata.FeaturedContentMetadata,
    )
    curated_rule_content: curated_rule.CuratedRule = proto.Field(
        proto.MESSAGE,
        number=3,
        message=curated_rule.CuratedRule,
    )
    rule_text: str = proto.Field(
        proto.STRING,
        number=4,
    )
    rule_text_hidden: bool = proto.Field(
        proto.BOOL,
        number=5,
    )
    rule_assumption: str = proto.Field(
        proto.STRING,
        number=6,
    )
    severity: RuleSeverity = proto.Field(
        proto.ENUM,
        number=7,
        enum=RuleSeverity,
    )
    alerting_status_enabled: bool = proto.Field(
        proto.BOOL,
        number=8,
    )
    live_status_enabled: bool = proto.Field(
        proto.BOOL,
        number=9,
    )
    rule_entitlement: "RuleEntitlement" = proto.Field(
        proto.ENUM,
        number=10,
        enum="RuleEntitlement",
    )
    category_id: str = proto.Field(
        proto.STRING,
        number=11,
    )
    rule_set: "RuleSet" = proto.Field(
        proto.MESSAGE,
        number=12,
        message="RuleSet",
    )
    private_rule: bool = proto.Field(
        proto.BOOL,
        number=13,
    )
    missing_entitlements: bool = proto.Field(
        proto.BOOL,
        number=14,
    )
    non_upgradable: bool = proto.Field(
        proto.BOOL,
        number=15,
    )


class ListFeaturedContentRulesRequest(proto.Message):
    r"""Request message for ListFeaturedContentRules method.

    Attributes:
        parent (str):
            Required. The parent which owns this
            collection of FeaturedContentRules. Format:

            projects/{project}/locations/{location}/instances/{instance}/contentHub
        page_size (int):
            Optional. The maximum number of featured
            contents to return. The service may return fewer
            than this value. If unspecified, at most 100
            featured contents will be returned. The maximum
            value is 1000; values above 1000 will be coerced
            to 100.
        page_token (str):
            Optional. A page token, received from a previous
            ``ListFeaturedContentRules`` call. Provide this to retrieve
            the subsequent page.
        filter (str):
            Optional. Only the following filters are allowed: Under HAS
            operator: Filtering through category names:

            - Singular: ``category_name:"<category_name>"``
            - Multiple:
              ``category_name:"<category_name1>" OR category_name:"<category_name2>"``
              -- You can only use OR operator between multiple
              category_name filters.

            Filtering through policy names:

            - Singular: ``policy_name:"<policy_name>"``
            - Multiple:
              ``policy_name:"<policy_name1>" OR policy_name:"<policy_name2>"``
              -- You can only use OR operator between multiple
              policy_name filters.

            Filtering through rule IDs:

            - Singular: ``rule_id:"ur_<id>"``
            - Multiple:
              ``rule_id:"ur_<rule_id1>" OR rule_id:"ur_<rule_id2>"`` --
              You can only use OR operator between multiple rule_id
              filters.

            Filtering through rule precision:
            ``rule_precision:"<rule_precision>"`` -- Rule precision
            values can be "Precise" or "Broad". If something else is
            passed, the rule precision will default to "Unknown". You
            can only filter by one rule precision value.

            Under MATCHES_REGEXP operator: Search through rule name or
            description (behaves like a string contains): This search is
            case-insensitive and filters through the rule metadata,
            specifically the rule_name and description keys.
            ``search_rule_name_or_description=~"<rule_name> or <rule_description>"``.
            You can only filter by one rule name or description value.

            Multiple filters can also be used together: Ex 1:
            ``category_name:"<category_name>" AND policy_name:"<policy_name>"``
            Ex 2: Since category_name and policy_name are repeated
            fields, we can also use multiple values for each:
            ``(category_name:"<category_name1>" OR category_name:"<category_name2>") AND policy_name:"<policy_name>"``
            -- Note that the AND operator has higher precedence than the
            OR operator. Additionally, parentheses must be used to
            create a valid filter.

            Requests using filter comparators other than HAS(:) or
            MATCHES_REGEXP(=~) will result in an InvalidArgument error.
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
    filter: str = proto.Field(
        proto.STRING,
        number=4,
    )


class ListFeaturedContentRulesResponse(proto.Message):
    r"""Response message for ListFeaturedContentRules method.

    Attributes:
        featured_content_rules (MutableSequence[google.cloud.chronicle_v1.types.FeaturedContentRule]):
            The list of FeaturedContentRules.
        next_page_token (str):
            Optional. A token, which can be sent as ``page_token`` to
            retrieve the next page. If this field is omitted, there are
            no subsequent pages.
    """

    @property
    def raw_page(self):
        return self

    featured_content_rules: MutableSequence["FeaturedContentRule"] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message="FeaturedContentRule",
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class RuleSet(proto.Message):
    r"""Represents the rule set information for a
    FeaturedContentRule.

    Attributes:
        curated_rule_set (str):
            Output only. The parent CuratedRuleSet that the rule set
            belongs to. Format:
            projects/{project}/locations/{location}/instances/{instance}/curatedRuleSetCategories/{category}/curatedRuleSets/{rule_set}
        id (str):
            The hash of the rule set.
        display_name (str):
            The human readable name of the rule set.
    """

    curated_rule_set: str = proto.Field(
        proto.STRING,
        number=1,
    )
    id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=3,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
