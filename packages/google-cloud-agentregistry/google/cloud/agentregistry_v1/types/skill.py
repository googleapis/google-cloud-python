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

__protobuf__ = proto.module(
    package="google.cloud.agentregistry.v1",
    manifest={
        "Skill",
        "ScanningConfig",
        "Frontmatter",
        "ArchiveUploadSource",
        "SkillRevision",
        "GcsSource",
        "Publisher",
    },
)


class Skill(proto.Message):
    r"""Represents an Executable Agent Skill or a Composite Tool
    Suite (Bundle). Sibling resource with Agent and McpServer under
    agentregistry.googleapis.com.

    Attributes:
        name (str):
            Identifier. Resource name of the Skill. Format:
            ``projects/{project}/locations/{location}/skills/{skill}``
            The ``{skill}`` segment acts as the resource ID. If the
            skill is associated with a Publisher, this segment typically
            uses a hyphenated namespace prefix corresponding to the
            publisher (e.g., ``google-workspace-create-docs``).
        uid (str):
            Output only. Universally unique identifier
            (UUID4) for the logical container.
        display_name (str):
            Optional. Human-readable display name of the
            skill. Maximum length is 128 characters.
        description (str):
            Optional. Brief summary describing the
            capabilities of the skill. Maximum length is
            2048 characters.
        type_ (google.cloud.agentregistry_v1.types.Skill.Type):
            Required. Structural deployment type (SIMPLE
            leaf vs COMPOSITE bundle).
        state (google.cloud.agentregistry_v1.types.Skill.State):
            Output only. The system-managed state of the
            skill.
        target_state (google.cloud.agentregistry_v1.types.Skill.TargetState):
            Required. User-managed target state of the
            skill.
        default_revision (str):
            Optional. The full resource name of the revision currently
            served by default (floating track). Format:
            ``projects/{project}/locations/{location}/skills/{skill}/revisions/{revision}``
        frontmatter (google.cloud.agentregistry_v1.types.Frontmatter):
            Output only. Lightweight frontmatter metadata
            attributes copied from the default revision.
        skill_id (str):
            Output only. A stable, globally unique logical identifier
            for the skill. It is securely constructed by the backend by
            combining the associated ``publisher``'s verified namespace
            and the skill's resource ID to enforce strict ownership. For
            example, the prefix ``google-`` is reserved exclusively for
            first-party Google publishers to prevent namespace
            squatting. Example:
            ``urn:skill:google-workspace:create-docs``
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Create time.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Update time.
        publisher (str):
            Optional. The publisher resource associated with this skill.
            Format:
            ``projects/{project}/locations/{location}/publishers/{publisher}``
            The publisher dictates the allowed namespace prefixes for
            the skill's name and logical ``skill_id`` (e.g., Publisher
            ``google`` authorizes the ``google-*`` prefix).
        initial_revision (google.cloud.agentregistry_v1.types.SkillRevision):
            Optional. Input only. Optional nested initial
            revision payload to support standard one-shot
            creation. The server processes this field on
            input during creation but must never return it
            in responses.
        scanning_config (google.cloud.agentregistry_v1.types.ScanningConfig):
            Optional. Optional. Scanning configuration
            for the skill.
    """

    class Type(proto.Enum):
        r"""The structural type of the Skill.

        Values:
            TYPE_UNSPECIFIED (0):
                Default value. This value is unused.
            SIMPLE (1):
                A standard, leaf executable skill containing
                natural language and code.
        """

        TYPE_UNSPECIFIED = 0
        SIMPLE = 1

    class State(proto.Enum):
        r"""System-managed state.

        Values:
            STATE_UNSPECIFIED (0):
                Default value. This value is unused.
            STATE_CREATING (1):
                The skill is being created. It is not served.
            STATE_DRAFT (2):
                The skill is in draft, or lacks a valid
                payload. It is not served.
            STATE_ACTIVE (3):
                The skill is active and is served.
            STATE_DISABLED (4):
                The skill is disabled and is not served.
            STATE_DEPRECATED (5):
                The skill is deprecated. It is served, but
                emits warnings.
            STATE_DECOMMISSIONED (6):
                The skill is decommissioned and is not
                served.
            STATE_DELETING (7):
                The skill is being deleted. It is not served.
        """

        STATE_UNSPECIFIED = 0
        STATE_CREATING = 1
        STATE_DRAFT = 2
        STATE_ACTIVE = 3
        STATE_DISABLED = 4
        STATE_DEPRECATED = 5
        STATE_DECOMMISSIONED = 6
        STATE_DELETING = 7

    class TargetState(proto.Enum):
        r"""User-configurable target state.

        Values:
            TARGET_STATE_UNSPECIFIED (0):
                Default value. This value is unused.
            TARGET_STATE_DRAFT (1):
                The skill is in draft and cannot be served.
            TARGET_STATE_ACTIVE (2):
                The skill is active and can be served.
            TARGET_STATE_DISABLED (3):
                The skill is disabled and cannot be served.
            TARGET_STATE_DEPRECATED (4):
                The skill is deprecated. It can still be
                served, but emits warnings.
            TARGET_STATE_DECOMMISSIONED (5):
                The skill is decommissioned and cannot be
                served.
        """

        TARGET_STATE_UNSPECIFIED = 0
        TARGET_STATE_DRAFT = 1
        TARGET_STATE_ACTIVE = 2
        TARGET_STATE_DISABLED = 3
        TARGET_STATE_DEPRECATED = 4
        TARGET_STATE_DECOMMISSIONED = 5

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    uid: str = proto.Field(
        proto.STRING,
        number=2,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=3,
    )
    description: str = proto.Field(
        proto.STRING,
        number=4,
    )
    type_: Type = proto.Field(
        proto.ENUM,
        number=5,
        enum=Type,
    )
    state: State = proto.Field(
        proto.ENUM,
        number=6,
        enum=State,
    )
    target_state: TargetState = proto.Field(
        proto.ENUM,
        number=7,
        enum=TargetState,
    )
    default_revision: str = proto.Field(
        proto.STRING,
        number=8,
    )
    frontmatter: "Frontmatter" = proto.Field(
        proto.MESSAGE,
        number=9,
        message="Frontmatter",
    )
    skill_id: str = proto.Field(
        proto.STRING,
        number=17,
    )
    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=11,
        message=timestamp_pb2.Timestamp,
    )
    update_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=12,
        message=timestamp_pb2.Timestamp,
    )
    publisher: str = proto.Field(
        proto.STRING,
        number=15,
    )
    initial_revision: "SkillRevision" = proto.Field(
        proto.MESSAGE,
        number=14,
        message="SkillRevision",
    )
    scanning_config: "ScanningConfig" = proto.Field(
        proto.MESSAGE,
        number=20,
        message="ScanningConfig",
    )


class ScanningConfig(proto.Message):
    r"""Configuration for scanning of the skill.

    Attributes:
        policy (google.cloud.agentregistry_v1.types.ScanningConfig.Policy):
            Optional. The security scanning policy.
    """

    class Policy(proto.Enum):
        r"""Defines the policy for security scanning.

        This enum is not frozen; new values may be added in the future.

        Values:
            POLICY_UNSPECIFIED (0):
                Default value. Inherits system default (ENABLED_BLOCKING).
            DISABLED (1):
                Bypasses scanning.
            ENABLED_BLOCKING (2):
                Scans the skill package and blocks download
                if security or safety issues are found.
            ENABLED_NONBLOCKING (3):
                Scans the skill package in audit mode without
                blocking downloads.
        """

        POLICY_UNSPECIFIED = 0
        DISABLED = 1
        ENABLED_BLOCKING = 2
        ENABLED_NONBLOCKING = 3

    policy: Policy = proto.Field(
        proto.ENUM,
        number=1,
        enum=Policy,
    )


class Frontmatter(proto.Message):
    r"""Structured metadata attributes extracted from the package's
    local SKILL.md frontmatter.

    Attributes:
        name (str):
            Required. The name of the skill.
        description (str):
            Required. Functional description.
        license_ (str):
            Optional. License.
        compatibility (str):
            Optional. Environmental dependencies or
            companion services.
        metadata (MutableMapping[str, str]):
            Optional. Extensible flattened map mapping
            custom tags, authors, and version parameters.
    """

    name: str = proto.Field(
        proto.STRING,
        number=5,
    )
    description: str = proto.Field(
        proto.STRING,
        number=2,
    )
    license_: str = proto.Field(
        proto.STRING,
        number=6,
    )
    compatibility: str = proto.Field(
        proto.STRING,
        number=3,
    )
    metadata: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=4,
    )


class ArchiveUploadSource(proto.Message):
    r"""Direct write-only raw archive payload upload.

    Attributes:
        archive_content (bytes):
            Required. Input only. Write-only raw ZIP/TAR
            archive payload bytes containing the skill
            package.
    """

    archive_content: bytes = proto.Field(
        proto.BYTES,
        number=1,
    )


class SkillRevision(proto.Message):
    r"""Represents an immutable, versioned snapshot of a Skill
    package.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        gcs_source (google.cloud.agentregistry_v1.types.GcsSource):
            Optional. Immutable. Cloud Storage object
            generation URI.

            This field is a member of `oneof`_ ``source``.
        archive_upload_source (google.cloud.agentregistry_v1.types.ArchiveUploadSource):
            Optional. Immutable. Direct write-only raw
            archive upload source.

            This field is a member of `oneof`_ ``source``.
        name (str):
            Identifier. Resource name of the SkillRevision. Format:
            ``projects/{project}/locations/{location}/skills/{skill}/revisions/{revision}``
        state (google.cloud.agentregistry_v1.types.SkillRevision.State):
            Output only. The system-managed lifecycle
            state of this revision.
        sha256_hash (str):
            Output only. Cryptographic SHA-256 integrity
            and deduplication digest of the payload zip.
        frontmatter (google.cloud.agentregistry_v1.types.Frontmatter):
            Output only. Extracted YAML frontmatter
            configuration snapshot.
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Revision creation timestamp.
        size_bytes (int):
            Output only. Size of the compiled zip payload
            in bytes (assists client download progress).
        uid (str):
            Output only. Universally unique identifier
            (UUID4) for the skill revision.
        scan_result (google.cloud.agentregistry_v1.types.SkillRevision.ScanResult):
            Output only. Scan result of the skill
            revision.
    """

    class State(proto.Enum):
        r"""System-managed computed state.

        Values:
            STATE_UNSPECIFIED (0):
                Default value. This value is unused.
            CREATING (1):
                The revision is being created.
            ACTIVE (2):
                The revision is active.
            FAILED (3):
                The revision failed to compile or ingest.
            DELETING (4):
                The revision is being deleted.
        """

        STATE_UNSPECIFIED = 0
        CREATING = 1
        ACTIVE = 2
        FAILED = 3
        DELETING = 4

    class ScanResult(proto.Message):
        r"""Scan result of the skill revision.

        Attributes:
            scan_state (google.cloud.agentregistry_v1.types.SkillRevision.ScanResult.ScanState):
                Output only. The state of the vulnerability
                check.
            scan_time (google.protobuf.timestamp_pb2.Timestamp):
                Output only. The time when the scan was
                completed.
            error_message (str):
                Output only. The error message if the scan
                failed.
            findings (MutableSequence[str]):
                Output only. The finding resource names for
                the skill revision.
        """

        class ScanState(proto.Enum):
            r"""Represents the lifecycle state of the vulnerability scan.

            Values:
                SCAN_STATE_UNSPECIFIED (0):
                    Should not be used.
                FAILED (1):
                    The underlying scanning system failed to
                    execute the scan.
                UNSUPPORTED_FORMAT (2):
                    The uploaded artifact format is unsupported
                    by the scanning system.
                SUCCEEDED (3):
                    The scan has completed successfully.
                DISABLED (4):
                    The scan was disabled.
                RUNNING (5):
                    The scan is running.
            """

            SCAN_STATE_UNSPECIFIED = 0
            FAILED = 1
            UNSUPPORTED_FORMAT = 2
            SUCCEEDED = 3
            DISABLED = 4
            RUNNING = 5

        scan_state: "SkillRevision.ScanResult.ScanState" = proto.Field(
            proto.ENUM,
            number=1,
            enum="SkillRevision.ScanResult.ScanState",
        )
        scan_time: timestamp_pb2.Timestamp = proto.Field(
            proto.MESSAGE,
            number=2,
            message=timestamp_pb2.Timestamp,
        )
        error_message: str = proto.Field(
            proto.STRING,
            number=3,
        )
        findings: MutableSequence[str] = proto.RepeatedField(
            proto.STRING,
            number=4,
        )

    gcs_source: "GcsSource" = proto.Field(
        proto.MESSAGE,
        number=9,
        oneof="source",
        message="GcsSource",
    )
    archive_upload_source: "ArchiveUploadSource" = proto.Field(
        proto.MESSAGE,
        number=12,
        oneof="source",
        message="ArchiveUploadSource",
    )
    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    state: State = proto.Field(
        proto.ENUM,
        number=2,
        enum=State,
    )
    sha256_hash: str = proto.Field(
        proto.STRING,
        number=3,
    )
    frontmatter: "Frontmatter" = proto.Field(
        proto.MESSAGE,
        number=4,
        message="Frontmatter",
    )
    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=6,
        message=timestamp_pb2.Timestamp,
    )
    size_bytes: int = proto.Field(
        proto.INT64,
        number=11,
    )
    uid: str = proto.Field(
        proto.STRING,
        number=14,
    )
    scan_result: ScanResult = proto.Field(
        proto.MESSAGE,
        number=15,
        message=ScanResult,
    )


class GcsSource(proto.Message):
    r"""Specifications for Cloud Storage objects.

    Attributes:
        uri (str):
            Required. Cloud Storage object URI. Format:
            ``gs://{bucket_name}/{object_name}``
        generation (int):
            Optional. Cloud Storage object generation ID.
            If not specified, the latest generation is used.
    """

    uri: str = proto.Field(
        proto.STRING,
        number=1,
    )
    generation: int = proto.Field(
        proto.INT64,
        number=2,
    )


class Publisher(proto.Message):
    r"""Represents a verified Publisher of Skills. Prepopulated publishers
    include ``publishers/cloud.google.com`` and
    ``publishers/workspace.google.com``.

    Attributes:
        name (str):
            Identifier. Resource name of the publisher. Format:
            ``projects/{project}/locations/{location}/publishers/{publisher}``
        verified_prefix (str):
            Required. The verified prefix (e.g.
            "snowflake-", "google-") associated with this
            publisher. The system uses this prefix to
            enforce name-squatting rules during Skill
            registration. Must be globally unique across all
            publishers.
        display_name (str):
            Optional. Human readable display name of the
            publisher.
        publisher_tier (google.cloud.agentregistry_v1.types.Publisher.PublisherTier):
            Output only. The curation tier of the
            publisher.
        documentation_uri (str):
            Optional. URI pointing to official publisher
            documentation.
        support_uri (str):
            Optional. URI pointing to the support portal
            or email.
    """

    class PublisherTier(proto.Enum):
        r"""Curation tier representing the publisher's level of
        verification.

        Values:
            PUBLISHER_TIER_UNSPECIFIED (0):
                Default value. Unspecified.
            FIRST_PARTY (1):
                First-party Google-curated and verified
                global publishers.
            THIRD_PARTY (2):
                Third-party verified enterprise partner
                publishers.
            PRIVATE (3):
                Private publishers within the developer's
                workspace/project.
        """

        PUBLISHER_TIER_UNSPECIFIED = 0
        FIRST_PARTY = 1
        THIRD_PARTY = 2
        PRIVATE = 3

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    verified_prefix: str = proto.Field(
        proto.STRING,
        number=2,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=3,
    )
    publisher_tier: PublisherTier = proto.Field(
        proto.ENUM,
        number=4,
        enum=PublisherTier,
    )
    documentation_uri: str = proto.Field(
        proto.STRING,
        number=5,
    )
    support_uri: str = proto.Field(
        proto.STRING,
        number=6,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
