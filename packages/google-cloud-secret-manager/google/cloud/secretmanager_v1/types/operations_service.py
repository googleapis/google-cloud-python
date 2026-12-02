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
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
import proto  # type: ignore

__protobuf__ = proto.module(
    package="google.cloud.secretmanager.v1",
    manifest={
        "ListBackupsRequest",
        "ListBackupsResponse",
        "GetBackupRequest",
        "CreateBackupRequest",
        "UpdateBackupRequest",
        "DeleteBackupRequest",
        "RestoreBackupRequest",
        "OperationMetadata",
        "Backup",
    },
)


class ListBackupsRequest(proto.Message):
    r"""Request message for
    [SecretOperationsService.ListBackups][google.cloud.secretmanager.v1.SecretOperationsService.ListBackups].

    Attributes:
        parent (str):
            Required. The resource name of the location associated with
            the [Backups][google.cloud.secretmanager.v1.Backup], in the
            format ``projects/{project}/locations/{location}``.
        page_size (int):
            Optional. Maximum number of backups to
            return. The service may return fewer than this
            value. If unspecified, at most 50 backups will
            be returned. The maximum value is 1000; values
            above 1000 will be coerced to 1000.
        page_token (str):
            Optional. A token identifying a page of
            results the server should return.
        filter (str):
            Optional. Filter expression to restrict the returned
            [Backups][google.cloud.secretmanager.v1.Backup].
        order_by (str):
            Optional. Field specification for sorting the
            results in the response.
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
    order_by: str = proto.Field(
        proto.STRING,
        number=5,
    )


class ListBackupsResponse(proto.Message):
    r"""Response message for
    [SecretOperationsService.ListBackups][google.cloud.secretmanager.v1.SecretOperationsService.ListBackups].

    Attributes:
        backups (MutableSequence[google.cloud.secretmanager_v1.types.Backup]):
            The list of [Backups][google.cloud.secretmanager.v1.Backup]
            in the location.
        next_page_token (str):
            A token identifying a page of results the
            server should return.
        unreachable (MutableSequence[str]):
            Unordered list. Resource names of the unreachable locations.
            Format: ``projects/{project}/locations/{location}``
    """

    @property
    def raw_page(self):
        return self

    backups: MutableSequence["Backup"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="Backup",
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )
    unreachable: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=3,
    )


class GetBackupRequest(proto.Message):
    r"""Request message for
    [SecretOperationsService.GetBackup][google.cloud.secretmanager.v1.SecretOperationsService.GetBackup].

    Attributes:
        name (str):
            Required. The resource name of the
            [Backup][google.cloud.secretmanager.v1.Backup], in the
            format
            ``projects/{project}/locations/{location}/backups/{backup}``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class CreateBackupRequest(proto.Message):
    r"""Request message for
    [SecretOperationsService.CreateBackup][google.cloud.secretmanager.v1.SecretOperationsService.CreateBackup].

    Attributes:
        parent (str):
            Required. The resource name of the location where the
            [Backup][google.cloud.secretmanager.v1.Backup] will be
            created, in the format
            ``projects/{project}/locations/{location}``.
        backup_id (str):
            Required. The ID to use for the backup, which
            will become the final component of the backup's
            resource name.
        backup (google.cloud.secretmanager_v1.types.Backup):
            Required. The [Backup][google.cloud.secretmanager.v1.Backup]
            resource to create.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    backup_id: str = proto.Field(
        proto.STRING,
        number=2,
    )
    backup: "Backup" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Backup",
    )


class UpdateBackupRequest(proto.Message):
    r"""Request message for
    [SecretOperationsService.UpdateBackup][google.cloud.secretmanager.v1.SecretOperationsService.UpdateBackup].

    Attributes:
        update_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. Field mask is used to specify the fields to be
            overwritten in the
            [Backup][google.cloud.secretmanager.v1.Backup] resource by
            the update. The fields specified in the ``update_mask`` are
            relative to the resource, not the full request. A field will
            be overwritten if it is in the mask. If the user does not
            provide a mask then all fields present in the request will
            be overwritten.
        backup (google.cloud.secretmanager_v1.types.Backup):
            Required. The [Backup][google.cloud.secretmanager.v1.Backup]
            resource with updated fields.
    """

    update_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=1,
        message=field_mask_pb2.FieldMask,
    )
    backup: "Backup" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Backup",
    )


class DeleteBackupRequest(proto.Message):
    r"""Request message for
    [SecretOperationsService.DeleteBackup][google.cloud.secretmanager.v1.SecretOperationsService.DeleteBackup].

    Attributes:
        name (str):
            Required. The resource name of the
            [Backup][google.cloud.secretmanager.v1.Backup] to delete, in
            the format
            ``projects/{project}/locations/{location}/backups/{backup}``.
        etag (str):
            Optional. If set, the request will only succeed if it
            matches the etag of the currently stored
            [Backup][google.cloud.secretmanager.v1.Backup].
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    etag: str = proto.Field(
        proto.STRING,
        number=2,
    )


class RestoreBackupRequest(proto.Message):
    r"""Request message for
    [SecretOperationsService.RestoreBackup][google.cloud.secretmanager.v1.SecretOperationsService.RestoreBackup].

    Attributes:
        name (str):
            Required. The resource name of the
            [Backup][google.cloud.secretmanager.v1.Backup] to restore
            from. Format:
            ``projects/{project}/locations/{location}/backups/{backup}``
        destination_secret_parent (str):
            Required. Parent of the new
            [Secret][google.cloud.secretmanager.v1.Secret] to be created
            from this backup. Formats:

            - ``projects/{project}/locations/{location}`` (for regional
              secrets)
            - ``projects/{project}`` (for global secrets)
        destination_secret_id (str):
            Required. ID of the new
            [Secret][google.cloud.secretmanager.v1.Secret] to be created
            from this backup. This must be unique within the project.

            A secret ID is a string with a maximum length of 255
            characters and can contain uppercase and lowercase letters,
            numerals, and the hyphen (``-``) and underscore (``_``)
            characters.
        kms_key_name (str):
            Optional. The resource name of the Cloud KMS CryptoKey to be
            used to encrypt the
            [Secret][google.cloud.secretmanager.v1.Secret]. Format:
            ``projects/{project}/locations/{location}/keyRings/{key_ring}/cryptoKeys/{crypto_key}``
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    destination_secret_parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    destination_secret_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    kms_key_name: str = proto.Field(
        proto.STRING,
        number=4,
    )


class OperationMetadata(proto.Message):
    r"""Represents the metadata of the long-running operation.

    Attributes:
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Time the operation was created.
        end_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Time the operation finished
            running.
        target (str):
            Output only. Server-defined resource path for
            the target of the operation.
        verb (str):
            Output only. Name of the verb executed by the
            operation.
        status_message (str):
            Output only. Human-readable status of the
            operation, if any.
        requested_cancellation (bool):
            Output only. Identifies whether the user has requested
            cancellation of the operation. Operations that have been
            cancelled successfully have
            [google.longrunning.Operation.error][google.longrunning.Operation.error]
            value with a
            [google.rpc.Status.code][google.rpc.Status.code] of ``1``,
            corresponding to ``Code.CANCELLED``.
        api_version (str):
            Output only. API version used to start the
            operation.
        progress (google.cloud.secretmanager_v1.types.OperationMetadata.Progress):
            Output only. Represents the progress of the
            operation. This field is populated for
            operations that involve processing multiple
            secret versions.
    """

    class Progress(proto.Message):
        r"""Represents progress information for operations involving
        multiple secret versions.

        Attributes:
            total_version_count (int):
                Output only. Provides the total number of
                secret versions to be processed by the
                operation.
            completed_version_count (int):
                Output only. Number of secret versions that
                have been successfully processed so far.
            failed_version_count (int):
                Output only. Number of secret versions that
                failed to process.
        """

        total_version_count: int = proto.Field(
            proto.INT32,
            number=1,
        )
        completed_version_count: int = proto.Field(
            proto.INT32,
            number=2,
        )
        failed_version_count: int = proto.Field(
            proto.INT32,
            number=3,
        )

    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=1,
        message=timestamp_pb2.Timestamp,
    )
    end_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=2,
        message=timestamp_pb2.Timestamp,
    )
    target: str = proto.Field(
        proto.STRING,
        number=3,
    )
    verb: str = proto.Field(
        proto.STRING,
        number=4,
    )
    status_message: str = proto.Field(
        proto.STRING,
        number=5,
    )
    requested_cancellation: bool = proto.Field(
        proto.BOOL,
        number=6,
    )
    api_version: str = proto.Field(
        proto.STRING,
        number=7,
    )
    progress: Progress = proto.Field(
        proto.MESSAGE,
        number=8,
        message=Progress,
    )


class Backup(proto.Message):
    r"""A Backup of a Secret.
    Backups are regional resources.

    Attributes:
        name (str):
            Identifier. Resource name of the backup. Format:
            ``projects/{project}/locations/{location}/backups/{backup}``
        source_secret (str):
            Required. Immutable. Resource name of the
            [Secret][google.cloud.secretmanager.v1.Secret] that this
            backup is for. The source
            [Secret][google.cloud.secretmanager.v1.Secret] can be in a
            different region than the
            [Backup][google.cloud.secretmanager.v1.Backup]. This field
            is immutable after creation. Formats:

            - ``projects/{project}/locations/{location}/secrets/{secret}``
              (for regional secrets)
            - ``projects/{project}/secrets/{secret}`` (for global
              secrets)
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Time at which the backup
            resource was created.
        update_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Time at which the backup
            resource was last updated.
        source_secret_create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. Creation time of the source
            [Secret][google.cloud.secretmanager.v1.Secret] at the moment
            the backup was initiated.
        version_count (int):
            Output only. Number of non-destroyed secret
            versions contained in this backup.
        labels (MutableMapping[str, str]):
            Optional. Labels with user-defined metadata.
        state (google.cloud.secretmanager_v1.types.Backup.State):
            Output only. Current state of the Backup.
        etag (str):
            Optional. Used for optimistic concurrency
            control as a way to help prevent simultaneous
            updates of a backup from overwriting each other.
    """

    class State(proto.Enum):
        r"""Enum representing the state of the
        [Backup][google.cloud.secretmanager.v1.Backup].

        Values:
            STATE_UNSPECIFIED (0):
                Backup state is unspecified.
            CREATING (1):
                The backup is being created.
            ACTIVE (2):
                The backup is active and can be used.
            UPDATING (3):
                The backup is being updated.
            FAILED (4):
                The backup creation or update failed.
        """

        STATE_UNSPECIFIED = 0
        CREATING = 1
        ACTIVE = 2
        UPDATING = 3
        FAILED = 4

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    source_secret: str = proto.Field(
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
    source_secret_create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=5,
        message=timestamp_pb2.Timestamp,
    )
    version_count: int = proto.Field(
        proto.INT32,
        number=6,
    )
    labels: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=7,
    )
    state: State = proto.Field(
        proto.ENUM,
        number=8,
        enum=State,
    )
    etag: str = proto.Field(
        proto.STRING,
        number=11,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
