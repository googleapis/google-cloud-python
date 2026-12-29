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
        "Severity",
        "Finding",
    },
)


class Severity(proto.Enum):
    r"""The severity of the finding.

    Values:
        SEVERITY_UNSPECIFIED (0):
            This value is used for findings when a source
            doesn't write a severity value.
        SEVERITY_CRITICAL (1):
            Critical severity.
        SEVERITY_HIGH (2):
            High severity.
        SEVERITY_MEDIUM (3):
            Medium severity.
        SEVERITY_LOW (4):
            Low severity.
    """

    SEVERITY_UNSPECIFIED = 0
    SEVERITY_CRITICAL = 1
    SEVERITY_HIGH = 2
    SEVERITY_MEDIUM = 3
    SEVERITY_LOW = 4


class Finding(proto.Message):
    r"""Represents a security Finding.

    Attributes:
        name (str):
            Identifier. Resource name of the Finding. Format:
            ``projects/{project}/locations/{location}/findings/{finding}``.
        uid (str):
            Output only. Universally unique identifier
            (UUID4) for the Finding.
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Create time.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Update time.
        severity (google.cloud.agentregistry_v1.types.Severity):
            Optional. Severity of the finding.
        finding_class (google.cloud.agentregistry_v1.types.Finding.FindingClass):
            Optional. Class of the finding.
        files (MutableSequence[google.cloud.agentregistry_v1.types.Finding.File]):
            Optional. File associated with the finding.
        detail (str):
            Optional. Detailed description of the
            finding.
        resource (str):
            Optional. The resource that the finding is
            associated with.
    """

    class FindingClass(proto.Enum):
        r"""Represents what kind of Finding it is.
        For more information on finding classes, see
        https://cloud.google.com/security-command-center/docs/concepts-vulnerabilities-findings#classes.

        Values:
            FINDING_CLASS_UNSPECIFIED (0):
                Unspecified finding class.
            VULNERABILITY (1):
                Describes a potential weakness in software
                that increases risk to Confidentiality &
                Integrity & Availability.
            SECRET (3):
                Describes a potential security risk due to
                plaintext credentials, keys, or tokens being
                exposed in an asset or workload.
        """

        FINDING_CLASS_UNSPECIFIED = 0
        VULNERABILITY = 1
        SECRET = 3

    class File(proto.Message):
        r"""File location of the finding.

        Attributes:
            path (str):
                Optional. Relative path of the file
                containing the finding.
            line_number (int):
                Optional. Line number (1-based), or 0 if
                whole File / unknown.
        """

        path: str = proto.Field(
            proto.STRING,
            number=1,
        )
        line_number: int = proto.Field(
            proto.INT64,
            number=2,
        )

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    uid: str = proto.Field(
        proto.STRING,
        number=2,
    )
    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=3,
        message=timestamp_pb2.Timestamp,
    )
    update_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=4,
        message=timestamp_pb2.Timestamp,
    )
    severity: "Severity" = proto.Field(
        proto.ENUM,
        number=6,
        enum="Severity",
    )
    finding_class: FindingClass = proto.Field(
        proto.ENUM,
        number=7,
        enum=FindingClass,
    )
    files: MutableSequence[File] = proto.RepeatedField(
        proto.MESSAGE,
        number=8,
        message=File,
    )
    detail: str = proto.Field(
        proto.STRING,
        number=10,
    )
    resource: str = proto.Field(
        proto.STRING,
        number=11,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
