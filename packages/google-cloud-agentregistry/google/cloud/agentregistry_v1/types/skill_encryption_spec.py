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
        "SkillEncryptionSpec",
    },
)


class SkillEncryptionSpec(proto.Message):
    r"""Once the SkillEncryptionSpec is configured, new Skill
    payloads are protected using the provided customer-managed
    encryption key instead of a Google-managed encryption key.

    SkillEncryptionSpec cannot be set if any Skills have already
    been created in the project and location.

    Attributes:
        name (str):
            Identifier. Resource name of the SkillEncryptionSpec.
            Format:
            ``projects/{project}/locations/{location}/skillEncryptionSpec``
        crypto_key_name (str):
            Required. The Cloud KMS CryptoKey resource name used to
            protect Skill payloads in this project and location. This
            field can be set or updated only when no Skills exist in the
            target project and location. Once any Skill exists in the
            location, updating this field is rejected with
            ``FAILED_PRECONDITION``. Format:
            ``projects/{project}/locations/{location}/keyRings/{keyRing}/cryptoKeys/{cryptoKey}``
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Creation timestamp.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Most recent update timestamp.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    crypto_key_name: str = proto.Field(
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


__all__ = tuple(sorted(__protobuf__.manifest))
