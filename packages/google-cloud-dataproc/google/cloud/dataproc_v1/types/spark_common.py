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
    package="google.cloud.dataproc.v1",
    manifest={
        "ApplicationContextIngestionStatus",
        "QuantileDataStatus",
        "JobExecutionStatus",
        "StageStatus",
        "ExecutorStatus",
        "DeterministicLevel",
        "ApplicationAttemptInfo",
        "ApplicationInfo",
        "SparkRuntimeInfo",
        "ExecutorResourceRequest",
        "TaskResourceRequest",
        "ResourceProfileInfo",
        "ApplicationEnvironmentInfo",
        "JobData",
        "AccumulableInfo",
        "JobsSummary",
        "StagesSummary",
        "StageData",
        "StageAttemptTasksSummary",
        "TaskData",
        "ExecutorMetrics",
        "ExecutorStageSummary",
        "SpeculationStageSummary",
        "MemoryMetrics",
        "ResourceInformation",
        "ExecutorSummary",
        "ConsolidatedExecutorSummary",
        "RddOperationEdge",
        "RddOperationNode",
        "RddOperationCluster",
        "RddOperationGraph",
        "SqlPlanMetric",
        "SqlExecutionUiData",
        "SparkPlanGraphNode",
        "SparkPlanGraphCluster",
        "SparkPlanGraphNodeWrapper",
        "SparkPlanGraphEdge",
        "SparkPlanGraph",
        "StageMetrics",
        "StageInputMetrics",
        "StageOutputMetrics",
        "StageShuffleReadMetrics",
        "StageShufflePushReadMetrics",
        "StageShuffleWriteMetrics",
        "TaskMetrics",
        "InputMetrics",
        "OutputMetrics",
        "ShuffleReadMetrics",
        "ShufflePushReadMetrics",
        "ShuffleWriteMetrics",
        "ExecutorMetricsDistributions",
        "ExecutorPeakMetricsDistributions",
        "Quantiles",
        "TaskQuantileMetrics",
        "InputQuantileMetrics",
        "OutputQuantileMetrics",
        "ShuffleReadQuantileMetrics",
        "ShufflePushReadQuantileMetrics",
        "ShuffleWriteQuantileMetrics",
        "BuildInfo",
        "NativeBuildInfoUiData",
        "FallbackReason",
        "NativeSqlExecutionUiData",
    },
)


class ApplicationContextIngestionStatus(proto.Enum):
    r"""

    Values:
        APPLICATION_CONTEXT_INGESTION_STATUS_UNSPECIFIED (0):
            No description available.
        APPLICATION_CONTEXT_INGESTION_STATUS_COMPLETED (1):
            No description available.
    """

    APPLICATION_CONTEXT_INGESTION_STATUS_UNSPECIFIED = 0
    APPLICATION_CONTEXT_INGESTION_STATUS_COMPLETED = 1


class QuantileDataStatus(proto.Enum):
    r"""

    Values:
        QUANTILE_DATA_STATUS_UNSPECIFIED (0):
            No description available.
        QUANTILE_DATA_STATUS_COMPLETED (1):
            No description available.
        QUANTILE_DATA_STATUS_FAILED (2):
            No description available.
    """

    QUANTILE_DATA_STATUS_UNSPECIFIED = 0
    QUANTILE_DATA_STATUS_COMPLETED = 1
    QUANTILE_DATA_STATUS_FAILED = 2


class JobExecutionStatus(proto.Enum):
    r"""

    Values:
        JOB_EXECUTION_STATUS_UNSPECIFIED (0):
            No description available.
        JOB_EXECUTION_STATUS_RUNNING (1):
            No description available.
        JOB_EXECUTION_STATUS_SUCCEEDED (2):
            No description available.
        JOB_EXECUTION_STATUS_FAILED (3):
            No description available.
        JOB_EXECUTION_STATUS_UNKNOWN (4):
            No description available.
    """

    JOB_EXECUTION_STATUS_UNSPECIFIED = 0
    JOB_EXECUTION_STATUS_RUNNING = 1
    JOB_EXECUTION_STATUS_SUCCEEDED = 2
    JOB_EXECUTION_STATUS_FAILED = 3
    JOB_EXECUTION_STATUS_UNKNOWN = 4


class StageStatus(proto.Enum):
    r"""

    Values:
        STAGE_STATUS_UNSPECIFIED (0):
            No description available.
        STAGE_STATUS_ACTIVE (1):
            No description available.
        STAGE_STATUS_COMPLETE (2):
            No description available.
        STAGE_STATUS_FAILED (3):
            No description available.
        STAGE_STATUS_PENDING (4):
            No description available.
        STAGE_STATUS_SKIPPED (5):
            No description available.
    """

    STAGE_STATUS_UNSPECIFIED = 0
    STAGE_STATUS_ACTIVE = 1
    STAGE_STATUS_COMPLETE = 2
    STAGE_STATUS_FAILED = 3
    STAGE_STATUS_PENDING = 4
    STAGE_STATUS_SKIPPED = 5


class ExecutorStatus(proto.Enum):
    r"""

    Values:
        EXECUTOR_STATUS_UNSPECIFIED (0):
            No description available.
        EXECUTOR_STATUS_ACTIVE (1):
            No description available.
        EXECUTOR_STATUS_DEAD (2):
            No description available.
    """

    EXECUTOR_STATUS_UNSPECIFIED = 0
    EXECUTOR_STATUS_ACTIVE = 1
    EXECUTOR_STATUS_DEAD = 2


class DeterministicLevel(proto.Enum):
    r"""

    Values:
        DETERMINISTIC_LEVEL_UNSPECIFIED (0):
            No description available.
        DETERMINISTIC_LEVEL_DETERMINATE (1):
            No description available.
        DETERMINISTIC_LEVEL_UNORDERED (2):
            No description available.
        DETERMINISTIC_LEVEL_INDETERMINATE (3):
            No description available.
    """

    DETERMINISTIC_LEVEL_UNSPECIFIED = 0
    DETERMINISTIC_LEVEL_DETERMINATE = 1
    DETERMINISTIC_LEVEL_UNORDERED = 2
    DETERMINISTIC_LEVEL_INDETERMINATE = 3


class ApplicationAttemptInfo(proto.Message):
    r"""Specific attempt of an application.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        attempt_id (str):

            This field is a member of `oneof`_ ``_attempt_id``.
        start_time (google.protobuf.timestamp_pb2.Timestamp):

        end_time (google.protobuf.timestamp_pb2.Timestamp):

        last_updated (google.protobuf.timestamp_pb2.Timestamp):

        duration_millis (int):

        spark_user (str):

            This field is a member of `oneof`_ ``_spark_user``.
        completed (bool):

        app_spark_version (str):

            This field is a member of `oneof`_ ``_app_spark_version``.
        event_log_path (str):
            Output only. The event log path for the
            application attempt.

            This field is a member of `oneof`_ ``_event_log_path``.
    """

    attempt_id: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    start_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=2,
        message=timestamp_pb2.Timestamp,
    )
    end_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=3,
        message=timestamp_pb2.Timestamp,
    )
    last_updated: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=4,
        message=timestamp_pb2.Timestamp,
    )
    duration_millis: int = proto.Field(
        proto.INT64,
        number=5,
    )
    spark_user: str = proto.Field(
        proto.STRING,
        number=6,
        optional=True,
    )
    completed: bool = proto.Field(
        proto.BOOL,
        number=7,
    )
    app_spark_version: str = proto.Field(
        proto.STRING,
        number=8,
        optional=True,
    )
    event_log_path: str = proto.Field(
        proto.STRING,
        number=9,
        optional=True,
    )


class ApplicationInfo(proto.Message):
    r"""High level information corresponding to an application.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        application_id (str):

            This field is a member of `oneof`_ ``_application_id``.
        name (str):

            This field is a member of `oneof`_ ``_name``.
        cores_granted (int):

            This field is a member of `oneof`_ ``_cores_granted``.
        max_cores (int):

            This field is a member of `oneof`_ ``_max_cores``.
        cores_per_executor (int):

            This field is a member of `oneof`_ ``_cores_per_executor``.
        memory_per_executor_mb (int):

            This field is a member of `oneof`_ ``_memory_per_executor_mb``.
        attempts (MutableSequence[google.cloud.dataproc_v1.types.ApplicationAttemptInfo]):

        application_context_ingestion_status (google.cloud.dataproc_v1.types.ApplicationContextIngestionStatus):

            This field is a member of `oneof`_ ``_application_context_ingestion_status``.
        quantile_data_status (google.cloud.dataproc_v1.types.QuantileDataStatus):

            This field is a member of `oneof`_ ``_quantile_data_status``.
    """

    application_id: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    cores_granted: int = proto.Field(
        proto.INT32,
        number=3,
        optional=True,
    )
    max_cores: int = proto.Field(
        proto.INT32,
        number=4,
        optional=True,
    )
    cores_per_executor: int = proto.Field(
        proto.INT32,
        number=5,
        optional=True,
    )
    memory_per_executor_mb: int = proto.Field(
        proto.INT32,
        number=6,
        optional=True,
    )
    attempts: MutableSequence["ApplicationAttemptInfo"] = proto.RepeatedField(
        proto.MESSAGE,
        number=7,
        message="ApplicationAttemptInfo",
    )
    application_context_ingestion_status: "ApplicationContextIngestionStatus" = (
        proto.Field(
            proto.ENUM,
            number=8,
            optional=True,
            enum="ApplicationContextIngestionStatus",
        )
    )
    quantile_data_status: "QuantileDataStatus" = proto.Field(
        proto.ENUM,
        number=9,
        optional=True,
        enum="QuantileDataStatus",
    )


class SparkRuntimeInfo(proto.Message):
    r"""

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        java_version (str):

            This field is a member of `oneof`_ ``_java_version``.
        java_home (str):

            This field is a member of `oneof`_ ``_java_home``.
        scala_version (str):

            This field is a member of `oneof`_ ``_scala_version``.
    """

    java_version: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    java_home: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    scala_version: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )


class ExecutorResourceRequest(proto.Message):
    r"""Resources used per executor used by the application.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        resource_name (str):

            This field is a member of `oneof`_ ``_resource_name``.
        amount (int):

        discovery_script (str):

            This field is a member of `oneof`_ ``_discovery_script``.
        vendor (str):

            This field is a member of `oneof`_ ``_vendor``.
    """

    resource_name: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    amount: int = proto.Field(
        proto.INT64,
        number=2,
    )
    discovery_script: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    vendor: str = proto.Field(
        proto.STRING,
        number=4,
        optional=True,
    )


class TaskResourceRequest(proto.Message):
    r"""Resources used per task created by the application.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        resource_name (str):

            This field is a member of `oneof`_ ``_resource_name``.
        amount (float):

    """

    resource_name: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    amount: float = proto.Field(
        proto.DOUBLE,
        number=2,
    )


class ResourceProfileInfo(proto.Message):
    r"""Resource profile that contains information about all the
    resources required by executors and tasks.

    Attributes:
        resource_profile_id (int):

        executor_resources (MutableMapping[str, google.cloud.dataproc_v1.types.ExecutorResourceRequest]):

        task_resources (MutableMapping[str, google.cloud.dataproc_v1.types.TaskResourceRequest]):

    """

    resource_profile_id: int = proto.Field(
        proto.INT32,
        number=1,
    )
    executor_resources: MutableMapping[str, "ExecutorResourceRequest"] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=2,
        message="ExecutorResourceRequest",
    )
    task_resources: MutableMapping[str, "TaskResourceRequest"] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=3,
        message="TaskResourceRequest",
    )


class ApplicationEnvironmentInfo(proto.Message):
    r"""Details about the Environment that the application is running
    in.

    Attributes:
        runtime (google.cloud.dataproc_v1.types.SparkRuntimeInfo):

        spark_properties (MutableMapping[str, str]):

        hadoop_properties (MutableMapping[str, str]):

        system_properties (MutableMapping[str, str]):

        metrics_properties (MutableMapping[str, str]):

        classpath_entries (MutableMapping[str, str]):

        resource_profiles (MutableSequence[google.cloud.dataproc_v1.types.ResourceProfileInfo]):

    """

    runtime: "SparkRuntimeInfo" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="SparkRuntimeInfo",
    )
    spark_properties: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=2,
    )
    hadoop_properties: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=3,
    )
    system_properties: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=4,
    )
    metrics_properties: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=5,
    )
    classpath_entries: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=6,
    )
    resource_profiles: MutableSequence["ResourceProfileInfo"] = proto.RepeatedField(
        proto.MESSAGE,
        number=7,
        message="ResourceProfileInfo",
    )


class JobData(proto.Message):
    r"""Data corresponding to a spark job.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        job_id (int):

        name (str):

            This field is a member of `oneof`_ ``_name``.
        description (str):

            This field is a member of `oneof`_ ``_description``.
        submission_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_submission_time``.
        completion_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_completion_time``.
        stage_ids (MutableSequence[int]):

        job_group (str):

            This field is a member of `oneof`_ ``_job_group``.
        status (google.cloud.dataproc_v1.types.JobExecutionStatus):

        num_tasks (int):

        num_active_tasks (int):

        num_completed_tasks (int):

        num_skipped_tasks (int):

        num_failed_tasks (int):

        num_killed_tasks (int):

        num_completed_indices (int):

        num_active_stages (int):

        num_completed_stages (int):

        num_skipped_stages (int):

        num_failed_stages (int):

        kill_tasks_summary (MutableMapping[str, int]):

        skipped_stages (MutableSequence[int]):

        sql_execution_id (int):

            This field is a member of `oneof`_ ``_sql_execution_id``.
    """

    job_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    description: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    submission_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=4,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    completion_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=5,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    stage_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=6,
    )
    job_group: str = proto.Field(
        proto.STRING,
        number=7,
        optional=True,
    )
    status: "JobExecutionStatus" = proto.Field(
        proto.ENUM,
        number=8,
        enum="JobExecutionStatus",
    )
    num_tasks: int = proto.Field(
        proto.INT32,
        number=9,
    )
    num_active_tasks: int = proto.Field(
        proto.INT32,
        number=10,
    )
    num_completed_tasks: int = proto.Field(
        proto.INT32,
        number=11,
    )
    num_skipped_tasks: int = proto.Field(
        proto.INT32,
        number=12,
    )
    num_failed_tasks: int = proto.Field(
        proto.INT32,
        number=13,
    )
    num_killed_tasks: int = proto.Field(
        proto.INT32,
        number=14,
    )
    num_completed_indices: int = proto.Field(
        proto.INT32,
        number=15,
    )
    num_active_stages: int = proto.Field(
        proto.INT32,
        number=16,
    )
    num_completed_stages: int = proto.Field(
        proto.INT32,
        number=17,
    )
    num_skipped_stages: int = proto.Field(
        proto.INT32,
        number=18,
    )
    num_failed_stages: int = proto.Field(
        proto.INT32,
        number=19,
    )
    kill_tasks_summary: MutableMapping[str, int] = proto.MapField(
        proto.STRING,
        proto.INT32,
        number=20,
    )
    skipped_stages: MutableSequence[int] = proto.RepeatedField(
        proto.INT32,
        number=21,
    )
    sql_execution_id: int = proto.Field(
        proto.INT64,
        number=22,
        optional=True,
    )


class AccumulableInfo(proto.Message):
    r"""

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        accumullable_info_id (int):

            This field is a member of `oneof`_ ``_accumullable_info_id``.
        name (str):

            This field is a member of `oneof`_ ``_name``.
        update (str):

            This field is a member of `oneof`_ ``_update``.
        value (str):

            This field is a member of `oneof`_ ``_value``.
    """

    accumullable_info_id: int = proto.Field(
        proto.INT64,
        number=1,
        optional=True,
    )
    name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    update: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    value: str = proto.Field(
        proto.STRING,
        number=4,
        optional=True,
    )


class JobsSummary(proto.Message):
    r"""Data related to Jobs page summary

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        application_id (str):
            Spark Application Id

            This field is a member of `oneof`_ ``_application_id``.
        scheduling_mode (str):
            Spark Scheduling mode

            This field is a member of `oneof`_ ``_scheduling_mode``.
        active_jobs (int):
            Number of active jobs

            This field is a member of `oneof`_ ``_active_jobs``.
        completed_jobs (int):
            Number of completed jobs

            This field is a member of `oneof`_ ``_completed_jobs``.
        failed_jobs (int):
            Number of failed jobs

            This field is a member of `oneof`_ ``_failed_jobs``.
        attempts (MutableSequence[google.cloud.dataproc_v1.types.ApplicationAttemptInfo]):
            Attempts info
    """

    application_id: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    scheduling_mode: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    active_jobs: int = proto.Field(
        proto.INT32,
        number=3,
        optional=True,
    )
    completed_jobs: int = proto.Field(
        proto.INT32,
        number=4,
        optional=True,
    )
    failed_jobs: int = proto.Field(
        proto.INT32,
        number=5,
        optional=True,
    )
    attempts: MutableSequence["ApplicationAttemptInfo"] = proto.RepeatedField(
        proto.MESSAGE,
        number=6,
        message="ApplicationAttemptInfo",
    )


class StagesSummary(proto.Message):
    r"""Data related to Stages page summary

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        application_id (str):

            This field is a member of `oneof`_ ``_application_id``.
        num_active_stages (int):

            This field is a member of `oneof`_ ``_num_active_stages``.
        num_completed_stages (int):

            This field is a member of `oneof`_ ``_num_completed_stages``.
        num_skipped_stages (int):

            This field is a member of `oneof`_ ``_num_skipped_stages``.
        num_failed_stages (int):

            This field is a member of `oneof`_ ``_num_failed_stages``.
        num_pending_stages (int):

            This field is a member of `oneof`_ ``_num_pending_stages``.
    """

    application_id: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    num_active_stages: int = proto.Field(
        proto.INT32,
        number=2,
        optional=True,
    )
    num_completed_stages: int = proto.Field(
        proto.INT32,
        number=3,
        optional=True,
    )
    num_skipped_stages: int = proto.Field(
        proto.INT32,
        number=4,
        optional=True,
    )
    num_failed_stages: int = proto.Field(
        proto.INT32,
        number=5,
        optional=True,
    )
    num_pending_stages: int = proto.Field(
        proto.INT32,
        number=6,
        optional=True,
    )


class StageData(proto.Message):
    r"""Data corresponding to a stage.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        status (google.cloud.dataproc_v1.types.StageStatus):

        stage_id (int):

        stage_attempt_id (int):

        num_tasks (int):

        num_active_tasks (int):

        num_complete_tasks (int):

        num_failed_tasks (int):

        num_killed_tasks (int):

        num_completed_indices (int):

        submission_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_submission_time``.
        first_task_launched_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_first_task_launched_time``.
        completion_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_completion_time``.
        failure_reason (str):

            This field is a member of `oneof`_ ``_failure_reason``.
        stage_metrics (google.cloud.dataproc_v1.types.StageMetrics):

        name (str):

            This field is a member of `oneof`_ ``_name``.
        description (str):

            This field is a member of `oneof`_ ``_description``.
        details (str):

            This field is a member of `oneof`_ ``_details``.
        scheduling_pool (str):

            This field is a member of `oneof`_ ``_scheduling_pool``.
        rdd_ids (MutableSequence[int]):

        accumulator_updates (MutableSequence[google.cloud.dataproc_v1.types.AccumulableInfo]):

        tasks (MutableMapping[int, google.cloud.dataproc_v1.types.TaskData]):

        executor_summary (MutableMapping[str, google.cloud.dataproc_v1.types.ExecutorStageSummary]):

        speculation_summary (google.cloud.dataproc_v1.types.SpeculationStageSummary):

            This field is a member of `oneof`_ ``_speculation_summary``.
        killed_tasks_summary (MutableMapping[str, int]):

        resource_profile_id (int):

        peak_executor_metrics (google.cloud.dataproc_v1.types.ExecutorMetrics):

            This field is a member of `oneof`_ ``_peak_executor_metrics``.
        executor_metrics_distributions (google.cloud.dataproc_v1.types.ExecutorMetricsDistributions):

            This field is a member of `oneof`_ ``_executor_metrics_distributions``.
        is_shuffle_push_enabled (bool):

        shuffle_mergers_count (int):

        job_ids (MutableSequence[int]):

        locality (MutableMapping[str, int]):

        parent_stage_ids (MutableSequence[int]):

        task_quantile_metrics (google.cloud.dataproc_v1.types.TaskQuantileMetrics):
            Summary metrics fields. These are included in response only
            if present in summary_metrics_mask field in request

            This field is a member of `oneof`_ ``_task_quantile_metrics``.
    """

    status: "StageStatus" = proto.Field(
        proto.ENUM,
        number=1,
        enum="StageStatus",
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=2,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=3,
    )
    num_tasks: int = proto.Field(
        proto.INT32,
        number=4,
    )
    num_active_tasks: int = proto.Field(
        proto.INT32,
        number=5,
    )
    num_complete_tasks: int = proto.Field(
        proto.INT32,
        number=6,
    )
    num_failed_tasks: int = proto.Field(
        proto.INT32,
        number=7,
    )
    num_killed_tasks: int = proto.Field(
        proto.INT32,
        number=8,
    )
    num_completed_indices: int = proto.Field(
        proto.INT32,
        number=9,
    )
    submission_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=10,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    first_task_launched_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=11,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    completion_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=12,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    failure_reason: str = proto.Field(
        proto.STRING,
        number=13,
        optional=True,
    )
    stage_metrics: "StageMetrics" = proto.Field(
        proto.MESSAGE,
        number=14,
        message="StageMetrics",
    )
    name: str = proto.Field(
        proto.STRING,
        number=15,
        optional=True,
    )
    description: str = proto.Field(
        proto.STRING,
        number=16,
        optional=True,
    )
    details: str = proto.Field(
        proto.STRING,
        number=17,
        optional=True,
    )
    scheduling_pool: str = proto.Field(
        proto.STRING,
        number=18,
        optional=True,
    )
    rdd_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=19,
    )
    accumulator_updates: MutableSequence["AccumulableInfo"] = proto.RepeatedField(
        proto.MESSAGE,
        number=20,
        message="AccumulableInfo",
    )
    tasks: MutableMapping[int, "TaskData"] = proto.MapField(
        proto.INT64,
        proto.MESSAGE,
        number=21,
        message="TaskData",
    )
    executor_summary: MutableMapping[str, "ExecutorStageSummary"] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=22,
        message="ExecutorStageSummary",
    )
    speculation_summary: "SpeculationStageSummary" = proto.Field(
        proto.MESSAGE,
        number=23,
        optional=True,
        message="SpeculationStageSummary",
    )
    killed_tasks_summary: MutableMapping[str, int] = proto.MapField(
        proto.STRING,
        proto.INT32,
        number=24,
    )
    resource_profile_id: int = proto.Field(
        proto.INT32,
        number=25,
    )
    peak_executor_metrics: "ExecutorMetrics" = proto.Field(
        proto.MESSAGE,
        number=26,
        optional=True,
        message="ExecutorMetrics",
    )
    executor_metrics_distributions: "ExecutorMetricsDistributions" = proto.Field(
        proto.MESSAGE,
        number=28,
        optional=True,
        message="ExecutorMetricsDistributions",
    )
    is_shuffle_push_enabled: bool = proto.Field(
        proto.BOOL,
        number=29,
    )
    shuffle_mergers_count: int = proto.Field(
        proto.INT32,
        number=30,
    )
    job_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=31,
    )
    locality: MutableMapping[str, int] = proto.MapField(
        proto.STRING,
        proto.INT64,
        number=32,
    )
    parent_stage_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=33,
    )
    task_quantile_metrics: "TaskQuantileMetrics" = proto.Field(
        proto.MESSAGE,
        number=34,
        optional=True,
        message="TaskQuantileMetrics",
    )


class StageAttemptTasksSummary(proto.Message):
    r"""Data related to tasks summary for a Spark Stage Attempt

    Attributes:
        application_id (str):

        stage_id (int):

        stage_attempt_id (int):

        num_tasks (int):

        num_running_tasks (int):

        num_success_tasks (int):

        num_failed_tasks (int):

        num_killed_tasks (int):

        num_pending_tasks (int):

    """

    application_id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=2,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=3,
    )
    num_tasks: int = proto.Field(
        proto.INT32,
        number=4,
    )
    num_running_tasks: int = proto.Field(
        proto.INT32,
        number=5,
    )
    num_success_tasks: int = proto.Field(
        proto.INT32,
        number=6,
    )
    num_failed_tasks: int = proto.Field(
        proto.INT32,
        number=7,
    )
    num_killed_tasks: int = proto.Field(
        proto.INT32,
        number=8,
    )
    num_pending_tasks: int = proto.Field(
        proto.INT32,
        number=9,
    )


class TaskData(proto.Message):
    r"""Data corresponding to tasks created by spark.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        stage_id (int):

        stage_attempt_id (int):

        task_id (int):

        index (int):

        attempt (int):

        partition_id (int):

        launch_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_launch_time``.
        result_fetch_start (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_result_fetch_start``.
        duration_millis (int):

            This field is a member of `oneof`_ ``_duration_millis``.
        executor_id (str):

            This field is a member of `oneof`_ ``_executor_id``.
        host (str):

            This field is a member of `oneof`_ ``_host``.
        status (str):

            This field is a member of `oneof`_ ``_status``.
        task_locality (str):

            This field is a member of `oneof`_ ``_task_locality``.
        speculative (bool):

        accumulator_updates (MutableSequence[google.cloud.dataproc_v1.types.AccumulableInfo]):

        error_message (str):

            This field is a member of `oneof`_ ``_error_message``.
        has_metrics (bool):

        task_metrics (google.cloud.dataproc_v1.types.TaskMetrics):

            This field is a member of `oneof`_ ``_task_metrics``.
        executor_logs (MutableMapping[str, str]):

        scheduler_delay_millis (int):

        getting_result_time_millis (int):

    """

    stage_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=2,
    )
    task_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    index: int = proto.Field(
        proto.INT32,
        number=4,
    )
    attempt: int = proto.Field(
        proto.INT32,
        number=5,
    )
    partition_id: int = proto.Field(
        proto.INT32,
        number=6,
    )
    launch_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=7,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    result_fetch_start: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=8,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    duration_millis: int = proto.Field(
        proto.INT64,
        number=9,
        optional=True,
    )
    executor_id: str = proto.Field(
        proto.STRING,
        number=10,
        optional=True,
    )
    host: str = proto.Field(
        proto.STRING,
        number=11,
        optional=True,
    )
    status: str = proto.Field(
        proto.STRING,
        number=12,
        optional=True,
    )
    task_locality: str = proto.Field(
        proto.STRING,
        number=13,
        optional=True,
    )
    speculative: bool = proto.Field(
        proto.BOOL,
        number=14,
    )
    accumulator_updates: MutableSequence["AccumulableInfo"] = proto.RepeatedField(
        proto.MESSAGE,
        number=15,
        message="AccumulableInfo",
    )
    error_message: str = proto.Field(
        proto.STRING,
        number=16,
        optional=True,
    )
    has_metrics: bool = proto.Field(
        proto.BOOL,
        number=17,
    )
    task_metrics: "TaskMetrics" = proto.Field(
        proto.MESSAGE,
        number=18,
        optional=True,
        message="TaskMetrics",
    )
    executor_logs: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=19,
    )
    scheduler_delay_millis: int = proto.Field(
        proto.INT64,
        number=20,
    )
    getting_result_time_millis: int = proto.Field(
        proto.INT64,
        number=21,
    )


class ExecutorMetrics(proto.Message):
    r"""

    Attributes:
        metrics (MutableMapping[str, int]):

    """

    metrics: MutableMapping[str, int] = proto.MapField(
        proto.STRING,
        proto.INT64,
        number=1,
    )


class ExecutorStageSummary(proto.Message):
    r"""Executor resources consumed by a stage.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        stage_id (int):

        stage_attempt_id (int):

        executor_id (str):

        task_time_millis (int):

        failed_tasks (int):

        succeeded_tasks (int):

        killed_tasks (int):

        input_bytes (int):

        input_records (int):

        output_bytes (int):

        output_records (int):

        shuffle_read (int):

        shuffle_read_records (int):

        shuffle_write (int):

        shuffle_write_records (int):

        memory_bytes_spilled (int):

        disk_bytes_spilled (int):

        is_excluded_for_stage (bool):

        peak_memory_metrics (google.cloud.dataproc_v1.types.ExecutorMetrics):

            This field is a member of `oneof`_ ``_peak_memory_metrics``.
    """

    stage_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=2,
    )
    executor_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    task_time_millis: int = proto.Field(
        proto.INT64,
        number=4,
    )
    failed_tasks: int = proto.Field(
        proto.INT32,
        number=5,
    )
    succeeded_tasks: int = proto.Field(
        proto.INT32,
        number=6,
    )
    killed_tasks: int = proto.Field(
        proto.INT32,
        number=7,
    )
    input_bytes: int = proto.Field(
        proto.INT64,
        number=8,
    )
    input_records: int = proto.Field(
        proto.INT64,
        number=9,
    )
    output_bytes: int = proto.Field(
        proto.INT64,
        number=10,
    )
    output_records: int = proto.Field(
        proto.INT64,
        number=11,
    )
    shuffle_read: int = proto.Field(
        proto.INT64,
        number=12,
    )
    shuffle_read_records: int = proto.Field(
        proto.INT64,
        number=13,
    )
    shuffle_write: int = proto.Field(
        proto.INT64,
        number=14,
    )
    shuffle_write_records: int = proto.Field(
        proto.INT64,
        number=15,
    )
    memory_bytes_spilled: int = proto.Field(
        proto.INT64,
        number=16,
    )
    disk_bytes_spilled: int = proto.Field(
        proto.INT64,
        number=17,
    )
    is_excluded_for_stage: bool = proto.Field(
        proto.BOOL,
        number=18,
    )
    peak_memory_metrics: "ExecutorMetrics" = proto.Field(
        proto.MESSAGE,
        number=19,
        optional=True,
        message="ExecutorMetrics",
    )


class SpeculationStageSummary(proto.Message):
    r"""Details of the speculation task when speculative execution is
    enabled.

    Attributes:
        stage_id (int):

        stage_attempt_id (int):

        num_tasks (int):

        num_active_tasks (int):

        num_completed_tasks (int):

        num_failed_tasks (int):

        num_killed_tasks (int):

    """

    stage_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=2,
    )
    num_tasks: int = proto.Field(
        proto.INT32,
        number=3,
    )
    num_active_tasks: int = proto.Field(
        proto.INT32,
        number=4,
    )
    num_completed_tasks: int = proto.Field(
        proto.INT32,
        number=5,
    )
    num_failed_tasks: int = proto.Field(
        proto.INT32,
        number=6,
    )
    num_killed_tasks: int = proto.Field(
        proto.INT32,
        number=7,
    )


class MemoryMetrics(proto.Message):
    r"""

    Attributes:
        used_on_heap_storage_memory (int):

        used_off_heap_storage_memory (int):

        total_on_heap_storage_memory (int):

        total_off_heap_storage_memory (int):

    """

    used_on_heap_storage_memory: int = proto.Field(
        proto.INT64,
        number=1,
    )
    used_off_heap_storage_memory: int = proto.Field(
        proto.INT64,
        number=2,
    )
    total_on_heap_storage_memory: int = proto.Field(
        proto.INT64,
        number=3,
    )
    total_off_heap_storage_memory: int = proto.Field(
        proto.INT64,
        number=4,
    )


class ResourceInformation(proto.Message):
    r"""

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):

            This field is a member of `oneof`_ ``_name``.
        addresses (MutableSequence[str]):

    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    addresses: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=2,
    )


class ExecutorSummary(proto.Message):
    r"""Details about executors used by the application.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        executor_id (str):

        host_port (str):

        is_active (bool):

        rdd_blocks (int):

        memory_used (int):

        disk_used (int):

        total_cores (int):

        max_tasks (int):

        active_tasks (int):

        failed_tasks (int):

        completed_tasks (int):

        total_tasks (int):

        total_duration_millis (int):

        total_gc_time_millis (int):

        total_input_bytes (int):

        total_shuffle_read (int):

        total_shuffle_write (int):

        is_excluded (bool):

        max_memory (int):

        add_time (google.protobuf.timestamp_pb2.Timestamp):

        remove_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_remove_time``.
        remove_reason (str):

            This field is a member of `oneof`_ ``_remove_reason``.
        executor_logs (MutableMapping[str, str]):

        memory_metrics (google.cloud.dataproc_v1.types.MemoryMetrics):

            This field is a member of `oneof`_ ``_memory_metrics``.
        excluded_in_stages (MutableSequence[int]):

        peak_memory_metrics (google.cloud.dataproc_v1.types.ExecutorMetrics):

            This field is a member of `oneof`_ ``_peak_memory_metrics``.
        attributes (MutableMapping[str, str]):

        resources (MutableMapping[str, google.cloud.dataproc_v1.types.ResourceInformation]):

        resource_profile_id (int):

    """

    executor_id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    host_port: str = proto.Field(
        proto.STRING,
        number=2,
    )
    is_active: bool = proto.Field(
        proto.BOOL,
        number=3,
    )
    rdd_blocks: int = proto.Field(
        proto.INT32,
        number=4,
    )
    memory_used: int = proto.Field(
        proto.INT64,
        number=5,
    )
    disk_used: int = proto.Field(
        proto.INT64,
        number=6,
    )
    total_cores: int = proto.Field(
        proto.INT32,
        number=7,
    )
    max_tasks: int = proto.Field(
        proto.INT32,
        number=8,
    )
    active_tasks: int = proto.Field(
        proto.INT32,
        number=9,
    )
    failed_tasks: int = proto.Field(
        proto.INT32,
        number=10,
    )
    completed_tasks: int = proto.Field(
        proto.INT32,
        number=11,
    )
    total_tasks: int = proto.Field(
        proto.INT32,
        number=12,
    )
    total_duration_millis: int = proto.Field(
        proto.INT64,
        number=13,
    )
    total_gc_time_millis: int = proto.Field(
        proto.INT64,
        number=14,
    )
    total_input_bytes: int = proto.Field(
        proto.INT64,
        number=15,
    )
    total_shuffle_read: int = proto.Field(
        proto.INT64,
        number=16,
    )
    total_shuffle_write: int = proto.Field(
        proto.INT64,
        number=17,
    )
    is_excluded: bool = proto.Field(
        proto.BOOL,
        number=18,
    )
    max_memory: int = proto.Field(
        proto.INT64,
        number=19,
    )
    add_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=20,
        message=timestamp_pb2.Timestamp,
    )
    remove_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=21,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    remove_reason: str = proto.Field(
        proto.STRING,
        number=22,
        optional=True,
    )
    executor_logs: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=23,
    )
    memory_metrics: "MemoryMetrics" = proto.Field(
        proto.MESSAGE,
        number=24,
        optional=True,
        message="MemoryMetrics",
    )
    excluded_in_stages: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=25,
    )
    peak_memory_metrics: "ExecutorMetrics" = proto.Field(
        proto.MESSAGE,
        number=26,
        optional=True,
        message="ExecutorMetrics",
    )
    attributes: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=27,
    )
    resources: MutableMapping[str, "ResourceInformation"] = proto.MapField(
        proto.STRING,
        proto.MESSAGE,
        number=28,
        message="ResourceInformation",
    )
    resource_profile_id: int = proto.Field(
        proto.INT32,
        number=29,
    )


class ConsolidatedExecutorSummary(proto.Message):
    r"""Consolidated summary about executors used by the application.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        count (int):

        rdd_blocks (int):

        memory_used (int):

        disk_used (int):

        total_cores (int):

        active_tasks (int):

        failed_tasks (int):

        completed_tasks (int):

        total_tasks (int):

        total_duration_millis (int):

        total_gc_time_millis (int):

        total_input_bytes (int):

        total_shuffle_read (int):

        total_shuffle_write (int):

        is_excluded (int):

        max_memory (int):

        memory_metrics (google.cloud.dataproc_v1.types.MemoryMetrics):

            This field is a member of `oneof`_ ``_memory_metrics``.
    """

    count: int = proto.Field(
        proto.INT32,
        number=1,
    )
    rdd_blocks: int = proto.Field(
        proto.INT32,
        number=2,
    )
    memory_used: int = proto.Field(
        proto.INT64,
        number=3,
    )
    disk_used: int = proto.Field(
        proto.INT64,
        number=4,
    )
    total_cores: int = proto.Field(
        proto.INT32,
        number=5,
    )
    active_tasks: int = proto.Field(
        proto.INT32,
        number=6,
    )
    failed_tasks: int = proto.Field(
        proto.INT32,
        number=7,
    )
    completed_tasks: int = proto.Field(
        proto.INT32,
        number=8,
    )
    total_tasks: int = proto.Field(
        proto.INT32,
        number=9,
    )
    total_duration_millis: int = proto.Field(
        proto.INT64,
        number=10,
    )
    total_gc_time_millis: int = proto.Field(
        proto.INT64,
        number=11,
    )
    total_input_bytes: int = proto.Field(
        proto.INT64,
        number=12,
    )
    total_shuffle_read: int = proto.Field(
        proto.INT64,
        number=13,
    )
    total_shuffle_write: int = proto.Field(
        proto.INT64,
        number=14,
    )
    is_excluded: int = proto.Field(
        proto.INT32,
        number=15,
    )
    max_memory: int = proto.Field(
        proto.INT64,
        number=16,
    )
    memory_metrics: "MemoryMetrics" = proto.Field(
        proto.MESSAGE,
        number=17,
        optional=True,
        message="MemoryMetrics",
    )


class RddOperationEdge(proto.Message):
    r"""A directed edge representing dependency between two RDDs.

    Attributes:
        from_id (int):

        to_id (int):

    """

    from_id: int = proto.Field(
        proto.INT32,
        number=1,
    )
    to_id: int = proto.Field(
        proto.INT32,
        number=2,
    )


class RddOperationNode(proto.Message):
    r"""A node in the RDD operation graph. Corresponds to a single
    RDD.


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        node_id (int):

        name (str):

            This field is a member of `oneof`_ ``_name``.
        cached (bool):

        barrier (bool):

        callsite (str):

            This field is a member of `oneof`_ ``_callsite``.
        output_deterministic_level (google.cloud.dataproc_v1.types.DeterministicLevel):

    """

    node_id: int = proto.Field(
        proto.INT32,
        number=1,
    )
    name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    cached: bool = proto.Field(
        proto.BOOL,
        number=3,
    )
    barrier: bool = proto.Field(
        proto.BOOL,
        number=4,
    )
    callsite: str = proto.Field(
        proto.STRING,
        number=5,
        optional=True,
    )
    output_deterministic_level: "DeterministicLevel" = proto.Field(
        proto.ENUM,
        number=6,
        enum="DeterministicLevel",
    )


class RddOperationCluster(proto.Message):
    r"""A grouping of nodes representing higher level constructs
    (stage, job etc.).


    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        rdd_cluster_id (str):

            This field is a member of `oneof`_ ``_rdd_cluster_id``.
        name (str):

            This field is a member of `oneof`_ ``_name``.
        child_nodes (MutableSequence[google.cloud.dataproc_v1.types.RddOperationNode]):

        child_clusters (MutableSequence[google.cloud.dataproc_v1.types.RddOperationCluster]):

    """

    rdd_cluster_id: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    child_nodes: MutableSequence["RddOperationNode"] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message="RddOperationNode",
    )
    child_clusters: MutableSequence["RddOperationCluster"] = proto.RepeatedField(
        proto.MESSAGE,
        number=4,
        message="RddOperationCluster",
    )


class RddOperationGraph(proto.Message):
    r"""Graph representing RDD dependencies. Consists of edges and a
    root cluster.

    Attributes:
        stage_id (int):

        edges (MutableSequence[google.cloud.dataproc_v1.types.RddOperationEdge]):

        outgoing_edges (MutableSequence[google.cloud.dataproc_v1.types.RddOperationEdge]):

        incoming_edges (MutableSequence[google.cloud.dataproc_v1.types.RddOperationEdge]):

        root_cluster (google.cloud.dataproc_v1.types.RddOperationCluster):

    """

    stage_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    edges: MutableSequence["RddOperationEdge"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="RddOperationEdge",
    )
    outgoing_edges: MutableSequence["RddOperationEdge"] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message="RddOperationEdge",
    )
    incoming_edges: MutableSequence["RddOperationEdge"] = proto.RepeatedField(
        proto.MESSAGE,
        number=4,
        message="RddOperationEdge",
    )
    root_cluster: "RddOperationCluster" = proto.Field(
        proto.MESSAGE,
        number=5,
        message="RddOperationCluster",
    )


class SqlPlanMetric(proto.Message):
    r"""Metrics related to SQL execution.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):

            This field is a member of `oneof`_ ``_name``.
        accumulator_id (int):

        metric_type (str):

            This field is a member of `oneof`_ ``_metric_type``.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
        optional=True,
    )
    accumulator_id: int = proto.Field(
        proto.INT64,
        number=2,
    )
    metric_type: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )


class SqlExecutionUiData(proto.Message):
    r"""SQL Execution Data

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        execution_id (int):

        root_execution_id (int):

        description (str):

            This field is a member of `oneof`_ ``_description``.
        details (str):

            This field is a member of `oneof`_ ``_details``.
        physical_plan_description (str):

            This field is a member of `oneof`_ ``_physical_plan_description``.
        modified_configs (MutableMapping[str, str]):

        metrics (MutableSequence[google.cloud.dataproc_v1.types.SqlPlanMetric]):

        submission_time (google.protobuf.timestamp_pb2.Timestamp):

        completion_time (google.protobuf.timestamp_pb2.Timestamp):

            This field is a member of `oneof`_ ``_completion_time``.
        error_message (str):

            This field is a member of `oneof`_ ``_error_message``.
        jobs (MutableMapping[int, google.cloud.dataproc_v1.types.JobExecutionStatus]):

        stages (MutableSequence[int]):

        metric_values_is_null (bool):

        metric_values (MutableMapping[int, str]):

    """

    execution_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    root_execution_id: int = proto.Field(
        proto.INT64,
        number=2,
    )
    description: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    details: str = proto.Field(
        proto.STRING,
        number=4,
        optional=True,
    )
    physical_plan_description: str = proto.Field(
        proto.STRING,
        number=5,
        optional=True,
    )
    modified_configs: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=6,
    )
    metrics: MutableSequence["SqlPlanMetric"] = proto.RepeatedField(
        proto.MESSAGE,
        number=7,
        message="SqlPlanMetric",
    )
    submission_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=8,
        message=timestamp_pb2.Timestamp,
    )
    completion_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=9,
        optional=True,
        message=timestamp_pb2.Timestamp,
    )
    error_message: str = proto.Field(
        proto.STRING,
        number=10,
        optional=True,
    )
    jobs: MutableMapping[int, "JobExecutionStatus"] = proto.MapField(
        proto.INT64,
        proto.ENUM,
        number=11,
        enum="JobExecutionStatus",
    )
    stages: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=12,
    )
    metric_values_is_null: bool = proto.Field(
        proto.BOOL,
        number=13,
    )
    metric_values: MutableMapping[int, str] = proto.MapField(
        proto.INT64,
        proto.STRING,
        number=14,
    )


class SparkPlanGraphNode(proto.Message):
    r"""Represents a node in the spark plan tree.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        spark_plan_graph_node_id (int):

        name (str):

            This field is a member of `oneof`_ ``_name``.
        desc (str):

            This field is a member of `oneof`_ ``_desc``.
        metrics (MutableSequence[google.cloud.dataproc_v1.types.SqlPlanMetric]):

        metadata (MutableMapping[str, str]):
            Optional. Additional metadata for the spark
            plan graph node.
    """

    spark_plan_graph_node_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    desc: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    metrics: MutableSequence["SqlPlanMetric"] = proto.RepeatedField(
        proto.MESSAGE,
        number=4,
        message="SqlPlanMetric",
    )
    metadata: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=5,
    )


class SparkPlanGraphCluster(proto.Message):
    r"""Represents a tree of spark plan.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        spark_plan_graph_cluster_id (int):

        name (str):

            This field is a member of `oneof`_ ``_name``.
        desc (str):

            This field is a member of `oneof`_ ``_desc``.
        nodes (MutableSequence[google.cloud.dataproc_v1.types.SparkPlanGraphNodeWrapper]):

        metrics (MutableSequence[google.cloud.dataproc_v1.types.SqlPlanMetric]):

        metadata (MutableMapping[str, str]):
            Optional. Additional metadata for the spark
            plan graph cluster.
    """

    spark_plan_graph_cluster_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    name: str = proto.Field(
        proto.STRING,
        number=2,
        optional=True,
    )
    desc: str = proto.Field(
        proto.STRING,
        number=3,
        optional=True,
    )
    nodes: MutableSequence["SparkPlanGraphNodeWrapper"] = proto.RepeatedField(
        proto.MESSAGE,
        number=4,
        message="SparkPlanGraphNodeWrapper",
    )
    metrics: MutableSequence["SqlPlanMetric"] = proto.RepeatedField(
        proto.MESSAGE,
        number=5,
        message="SqlPlanMetric",
    )
    metadata: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=6,
    )


class SparkPlanGraphNodeWrapper(proto.Message):
    r"""Wrapper used to represent either a node or a cluster.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        node (google.cloud.dataproc_v1.types.SparkPlanGraphNode):

            This field is a member of `oneof`_ ``wrapper``.
        cluster (google.cloud.dataproc_v1.types.SparkPlanGraphCluster):

            This field is a member of `oneof`_ ``wrapper``.
    """

    node: "SparkPlanGraphNode" = proto.Field(
        proto.MESSAGE,
        number=1,
        oneof="wrapper",
        message="SparkPlanGraphNode",
    )
    cluster: "SparkPlanGraphCluster" = proto.Field(
        proto.MESSAGE,
        number=2,
        oneof="wrapper",
        message="SparkPlanGraphCluster",
    )


class SparkPlanGraphEdge(proto.Message):
    r"""Represents a directed edge in the spark plan tree from child
    to parent.

    Attributes:
        from_id (int):

        to_id (int):

    """

    from_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    to_id: int = proto.Field(
        proto.INT64,
        number=2,
    )


class SparkPlanGraph(proto.Message):
    r"""A graph used for storing information of an executionPlan of
    DataFrame.

    Attributes:
        execution_id (int):

        nodes (MutableSequence[google.cloud.dataproc_v1.types.SparkPlanGraphNodeWrapper]):

        edges (MutableSequence[google.cloud.dataproc_v1.types.SparkPlanGraphEdge]):

    """

    execution_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    nodes: MutableSequence["SparkPlanGraphNodeWrapper"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="SparkPlanGraphNodeWrapper",
    )
    edges: MutableSequence["SparkPlanGraphEdge"] = proto.RepeatedField(
        proto.MESSAGE,
        number=3,
        message="SparkPlanGraphEdge",
    )


class StageMetrics(proto.Message):
    r"""Stage Level Aggregated Metrics

    Attributes:
        executor_deserialize_time_millis (int):

        executor_deserialize_cpu_time_nanos (int):

        executor_run_time_millis (int):

        executor_cpu_time_nanos (int):

        result_size (int):

        jvm_gc_time_millis (int):

        result_serialization_time_millis (int):

        memory_bytes_spilled (int):

        disk_bytes_spilled (int):

        peak_execution_memory_bytes (int):

        stage_input_metrics (google.cloud.dataproc_v1.types.StageInputMetrics):

        stage_output_metrics (google.cloud.dataproc_v1.types.StageOutputMetrics):

        stage_shuffle_read_metrics (google.cloud.dataproc_v1.types.StageShuffleReadMetrics):

        stage_shuffle_write_metrics (google.cloud.dataproc_v1.types.StageShuffleWriteMetrics):

    """

    executor_deserialize_time_millis: int = proto.Field(
        proto.INT64,
        number=1,
    )
    executor_deserialize_cpu_time_nanos: int = proto.Field(
        proto.INT64,
        number=2,
    )
    executor_run_time_millis: int = proto.Field(
        proto.INT64,
        number=3,
    )
    executor_cpu_time_nanos: int = proto.Field(
        proto.INT64,
        number=4,
    )
    result_size: int = proto.Field(
        proto.INT64,
        number=5,
    )
    jvm_gc_time_millis: int = proto.Field(
        proto.INT64,
        number=6,
    )
    result_serialization_time_millis: int = proto.Field(
        proto.INT64,
        number=7,
    )
    memory_bytes_spilled: int = proto.Field(
        proto.INT64,
        number=8,
    )
    disk_bytes_spilled: int = proto.Field(
        proto.INT64,
        number=9,
    )
    peak_execution_memory_bytes: int = proto.Field(
        proto.INT64,
        number=10,
    )
    stage_input_metrics: "StageInputMetrics" = proto.Field(
        proto.MESSAGE,
        number=11,
        message="StageInputMetrics",
    )
    stage_output_metrics: "StageOutputMetrics" = proto.Field(
        proto.MESSAGE,
        number=12,
        message="StageOutputMetrics",
    )
    stage_shuffle_read_metrics: "StageShuffleReadMetrics" = proto.Field(
        proto.MESSAGE,
        number=13,
        message="StageShuffleReadMetrics",
    )
    stage_shuffle_write_metrics: "StageShuffleWriteMetrics" = proto.Field(
        proto.MESSAGE,
        number=14,
        message="StageShuffleWriteMetrics",
    )


class StageInputMetrics(proto.Message):
    r"""Metrics about the input read by the stage.

    Attributes:
        bytes_read (int):

        records_read (int):

    """

    bytes_read: int = proto.Field(
        proto.INT64,
        number=1,
    )
    records_read: int = proto.Field(
        proto.INT64,
        number=2,
    )


class StageOutputMetrics(proto.Message):
    r"""Metrics about the output written by the stage.

    Attributes:
        bytes_written (int):

        records_written (int):

    """

    bytes_written: int = proto.Field(
        proto.INT64,
        number=1,
    )
    records_written: int = proto.Field(
        proto.INT64,
        number=2,
    )


class StageShuffleReadMetrics(proto.Message):
    r"""Shuffle data read for the stage.

    Attributes:
        remote_blocks_fetched (int):

        local_blocks_fetched (int):

        fetch_wait_time_millis (int):

        remote_bytes_read (int):

        remote_bytes_read_to_disk (int):

        local_bytes_read (int):

        records_read (int):

        bytes_read (int):

        remote_reqs_duration (int):

        stage_shuffle_push_read_metrics (google.cloud.dataproc_v1.types.StageShufflePushReadMetrics):

    """

    remote_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=1,
    )
    local_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=2,
    )
    fetch_wait_time_millis: int = proto.Field(
        proto.INT64,
        number=3,
    )
    remote_bytes_read: int = proto.Field(
        proto.INT64,
        number=4,
    )
    remote_bytes_read_to_disk: int = proto.Field(
        proto.INT64,
        number=5,
    )
    local_bytes_read: int = proto.Field(
        proto.INT64,
        number=6,
    )
    records_read: int = proto.Field(
        proto.INT64,
        number=7,
    )
    bytes_read: int = proto.Field(
        proto.INT64,
        number=8,
    )
    remote_reqs_duration: int = proto.Field(
        proto.INT64,
        number=9,
    )
    stage_shuffle_push_read_metrics: "StageShufflePushReadMetrics" = proto.Field(
        proto.MESSAGE,
        number=10,
        message="StageShufflePushReadMetrics",
    )


class StageShufflePushReadMetrics(proto.Message):
    r"""

    Attributes:
        corrupt_merged_block_chunks (int):

        merged_fetch_fallback_count (int):

        remote_merged_blocks_fetched (int):

        local_merged_blocks_fetched (int):

        remote_merged_chunks_fetched (int):

        local_merged_chunks_fetched (int):

        remote_merged_bytes_read (int):

        local_merged_bytes_read (int):

        remote_merged_reqs_duration (int):

    """

    corrupt_merged_block_chunks: int = proto.Field(
        proto.INT64,
        number=1,
    )
    merged_fetch_fallback_count: int = proto.Field(
        proto.INT64,
        number=2,
    )
    remote_merged_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=3,
    )
    local_merged_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=4,
    )
    remote_merged_chunks_fetched: int = proto.Field(
        proto.INT64,
        number=5,
    )
    local_merged_chunks_fetched: int = proto.Field(
        proto.INT64,
        number=6,
    )
    remote_merged_bytes_read: int = proto.Field(
        proto.INT64,
        number=7,
    )
    local_merged_bytes_read: int = proto.Field(
        proto.INT64,
        number=8,
    )
    remote_merged_reqs_duration: int = proto.Field(
        proto.INT64,
        number=9,
    )


class StageShuffleWriteMetrics(proto.Message):
    r"""Shuffle data written for the stage.

    Attributes:
        bytes_written (int):

        write_time_nanos (int):

        records_written (int):

    """

    bytes_written: int = proto.Field(
        proto.INT64,
        number=1,
    )
    write_time_nanos: int = proto.Field(
        proto.INT64,
        number=2,
    )
    records_written: int = proto.Field(
        proto.INT64,
        number=3,
    )


class TaskMetrics(proto.Message):
    r"""Executor Task Metrics

    Attributes:
        executor_deserialize_time_millis (int):

        executor_deserialize_cpu_time_nanos (int):

        executor_run_time_millis (int):

        executor_cpu_time_nanos (int):

        result_size (int):

        jvm_gc_time_millis (int):

        result_serialization_time_millis (int):

        memory_bytes_spilled (int):

        disk_bytes_spilled (int):

        peak_execution_memory_bytes (int):

        input_metrics (google.cloud.dataproc_v1.types.InputMetrics):

        output_metrics (google.cloud.dataproc_v1.types.OutputMetrics):

        shuffle_read_metrics (google.cloud.dataproc_v1.types.ShuffleReadMetrics):

        shuffle_write_metrics (google.cloud.dataproc_v1.types.ShuffleWriteMetrics):

    """

    executor_deserialize_time_millis: int = proto.Field(
        proto.INT64,
        number=1,
    )
    executor_deserialize_cpu_time_nanos: int = proto.Field(
        proto.INT64,
        number=2,
    )
    executor_run_time_millis: int = proto.Field(
        proto.INT64,
        number=3,
    )
    executor_cpu_time_nanos: int = proto.Field(
        proto.INT64,
        number=4,
    )
    result_size: int = proto.Field(
        proto.INT64,
        number=5,
    )
    jvm_gc_time_millis: int = proto.Field(
        proto.INT64,
        number=6,
    )
    result_serialization_time_millis: int = proto.Field(
        proto.INT64,
        number=7,
    )
    memory_bytes_spilled: int = proto.Field(
        proto.INT64,
        number=8,
    )
    disk_bytes_spilled: int = proto.Field(
        proto.INT64,
        number=9,
    )
    peak_execution_memory_bytes: int = proto.Field(
        proto.INT64,
        number=10,
    )
    input_metrics: "InputMetrics" = proto.Field(
        proto.MESSAGE,
        number=11,
        message="InputMetrics",
    )
    output_metrics: "OutputMetrics" = proto.Field(
        proto.MESSAGE,
        number=12,
        message="OutputMetrics",
    )
    shuffle_read_metrics: "ShuffleReadMetrics" = proto.Field(
        proto.MESSAGE,
        number=13,
        message="ShuffleReadMetrics",
    )
    shuffle_write_metrics: "ShuffleWriteMetrics" = proto.Field(
        proto.MESSAGE,
        number=14,
        message="ShuffleWriteMetrics",
    )


class InputMetrics(proto.Message):
    r"""Metrics about the input data read by the task.

    Attributes:
        bytes_read (int):

        records_read (int):

    """

    bytes_read: int = proto.Field(
        proto.INT64,
        number=1,
    )
    records_read: int = proto.Field(
        proto.INT64,
        number=2,
    )


class OutputMetrics(proto.Message):
    r"""Metrics about the data written by the task.

    Attributes:
        bytes_written (int):

        records_written (int):

    """

    bytes_written: int = proto.Field(
        proto.INT64,
        number=1,
    )
    records_written: int = proto.Field(
        proto.INT64,
        number=2,
    )


class ShuffleReadMetrics(proto.Message):
    r"""Shuffle data read by the task.

    Attributes:
        remote_blocks_fetched (int):

        local_blocks_fetched (int):

        fetch_wait_time_millis (int):

        remote_bytes_read (int):

        remote_bytes_read_to_disk (int):

        local_bytes_read (int):

        records_read (int):

        remote_reqs_duration (int):

        shuffle_push_read_metrics (google.cloud.dataproc_v1.types.ShufflePushReadMetrics):

    """

    remote_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=1,
    )
    local_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=2,
    )
    fetch_wait_time_millis: int = proto.Field(
        proto.INT64,
        number=3,
    )
    remote_bytes_read: int = proto.Field(
        proto.INT64,
        number=4,
    )
    remote_bytes_read_to_disk: int = proto.Field(
        proto.INT64,
        number=5,
    )
    local_bytes_read: int = proto.Field(
        proto.INT64,
        number=6,
    )
    records_read: int = proto.Field(
        proto.INT64,
        number=7,
    )
    remote_reqs_duration: int = proto.Field(
        proto.INT64,
        number=8,
    )
    shuffle_push_read_metrics: "ShufflePushReadMetrics" = proto.Field(
        proto.MESSAGE,
        number=9,
        message="ShufflePushReadMetrics",
    )


class ShufflePushReadMetrics(proto.Message):
    r"""

    Attributes:
        corrupt_merged_block_chunks (int):

        merged_fetch_fallback_count (int):

        remote_merged_blocks_fetched (int):

        local_merged_blocks_fetched (int):

        remote_merged_chunks_fetched (int):

        local_merged_chunks_fetched (int):

        remote_merged_bytes_read (int):

        local_merged_bytes_read (int):

        remote_merged_reqs_duration (int):

    """

    corrupt_merged_block_chunks: int = proto.Field(
        proto.INT64,
        number=1,
    )
    merged_fetch_fallback_count: int = proto.Field(
        proto.INT64,
        number=2,
    )
    remote_merged_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=3,
    )
    local_merged_blocks_fetched: int = proto.Field(
        proto.INT64,
        number=4,
    )
    remote_merged_chunks_fetched: int = proto.Field(
        proto.INT64,
        number=5,
    )
    local_merged_chunks_fetched: int = proto.Field(
        proto.INT64,
        number=6,
    )
    remote_merged_bytes_read: int = proto.Field(
        proto.INT64,
        number=7,
    )
    local_merged_bytes_read: int = proto.Field(
        proto.INT64,
        number=8,
    )
    remote_merged_reqs_duration: int = proto.Field(
        proto.INT64,
        number=9,
    )


class ShuffleWriteMetrics(proto.Message):
    r"""Shuffle data written by task.

    Attributes:
        bytes_written (int):

        write_time_nanos (int):

        records_written (int):

    """

    bytes_written: int = proto.Field(
        proto.INT64,
        number=1,
    )
    write_time_nanos: int = proto.Field(
        proto.INT64,
        number=2,
    )
    records_written: int = proto.Field(
        proto.INT64,
        number=3,
    )


class ExecutorMetricsDistributions(proto.Message):
    r"""

    Attributes:
        quantiles (MutableSequence[float]):

        task_time_millis (MutableSequence[float]):

        failed_tasks (MutableSequence[float]):

        succeeded_tasks (MutableSequence[float]):

        killed_tasks (MutableSequence[float]):

        input_bytes (MutableSequence[float]):

        input_records (MutableSequence[float]):

        output_bytes (MutableSequence[float]):

        output_records (MutableSequence[float]):

        shuffle_read (MutableSequence[float]):

        shuffle_read_records (MutableSequence[float]):

        shuffle_write (MutableSequence[float]):

        shuffle_write_records (MutableSequence[float]):

        memory_bytes_spilled (MutableSequence[float]):

        disk_bytes_spilled (MutableSequence[float]):

        peak_memory_metrics (google.cloud.dataproc_v1.types.ExecutorPeakMetricsDistributions):

    """

    quantiles: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=1,
    )
    task_time_millis: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=2,
    )
    failed_tasks: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=3,
    )
    succeeded_tasks: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=4,
    )
    killed_tasks: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=5,
    )
    input_bytes: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=6,
    )
    input_records: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=7,
    )
    output_bytes: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=8,
    )
    output_records: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=9,
    )
    shuffle_read: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=10,
    )
    shuffle_read_records: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=11,
    )
    shuffle_write: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=12,
    )
    shuffle_write_records: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=13,
    )
    memory_bytes_spilled: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=14,
    )
    disk_bytes_spilled: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=15,
    )
    peak_memory_metrics: "ExecutorPeakMetricsDistributions" = proto.Field(
        proto.MESSAGE,
        number=16,
        message="ExecutorPeakMetricsDistributions",
    )


class ExecutorPeakMetricsDistributions(proto.Message):
    r"""

    Attributes:
        quantiles (MutableSequence[float]):

        executor_metrics (MutableSequence[google.cloud.dataproc_v1.types.ExecutorMetrics]):

    """

    quantiles: MutableSequence[float] = proto.RepeatedField(
        proto.DOUBLE,
        number=1,
    )
    executor_metrics: MutableSequence["ExecutorMetrics"] = proto.RepeatedField(
        proto.MESSAGE,
        number=2,
        message="ExecutorMetrics",
    )


class Quantiles(proto.Message):
    r"""Quantile metrics data related to Tasks. Units can be seconds,
    bytes, milliseconds, etc depending on the message type.

    Attributes:
        minimum (int):

        percentile_25 (int):

        percentile_50 (int):

        percentile_75 (int):

        maximum (int):

        sum (int):

        count (int):

    """

    minimum: int = proto.Field(
        proto.INT64,
        number=1,
    )
    percentile_25: int = proto.Field(
        proto.INT64,
        number=2,
    )
    percentile_50: int = proto.Field(
        proto.INT64,
        number=3,
    )
    percentile_75: int = proto.Field(
        proto.INT64,
        number=4,
    )
    maximum: int = proto.Field(
        proto.INT64,
        number=5,
    )
    sum: int = proto.Field(
        proto.INT64,
        number=6,
    )
    count: int = proto.Field(
        proto.INT64,
        number=7,
    )


class TaskQuantileMetrics(proto.Message):
    r"""

    Attributes:
        duration_millis (google.cloud.dataproc_v1.types.Quantiles):

        executor_deserialize_time_millis (google.cloud.dataproc_v1.types.Quantiles):

        executor_deserialize_cpu_time_nanos (google.cloud.dataproc_v1.types.Quantiles):

        executor_run_time_millis (google.cloud.dataproc_v1.types.Quantiles):

        executor_cpu_time_nanos (google.cloud.dataproc_v1.types.Quantiles):

        result_size (google.cloud.dataproc_v1.types.Quantiles):

        jvm_gc_time_millis (google.cloud.dataproc_v1.types.Quantiles):

        result_serialization_time_millis (google.cloud.dataproc_v1.types.Quantiles):

        getting_result_time_millis (google.cloud.dataproc_v1.types.Quantiles):

        scheduler_delay_millis (google.cloud.dataproc_v1.types.Quantiles):

        peak_execution_memory_bytes (google.cloud.dataproc_v1.types.Quantiles):

        memory_bytes_spilled (google.cloud.dataproc_v1.types.Quantiles):

        disk_bytes_spilled (google.cloud.dataproc_v1.types.Quantiles):

        input_metrics (google.cloud.dataproc_v1.types.InputQuantileMetrics):

        output_metrics (google.cloud.dataproc_v1.types.OutputQuantileMetrics):

        shuffle_read_metrics (google.cloud.dataproc_v1.types.ShuffleReadQuantileMetrics):

        shuffle_write_metrics (google.cloud.dataproc_v1.types.ShuffleWriteQuantileMetrics):

    """

    duration_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="Quantiles",
    )
    executor_deserialize_time_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Quantiles",
    )
    executor_deserialize_cpu_time_nanos: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Quantiles",
    )
    executor_run_time_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=4,
        message="Quantiles",
    )
    executor_cpu_time_nanos: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=5,
        message="Quantiles",
    )
    result_size: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="Quantiles",
    )
    jvm_gc_time_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=7,
        message="Quantiles",
    )
    result_serialization_time_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=8,
        message="Quantiles",
    )
    getting_result_time_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=9,
        message="Quantiles",
    )
    scheduler_delay_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=10,
        message="Quantiles",
    )
    peak_execution_memory_bytes: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=11,
        message="Quantiles",
    )
    memory_bytes_spilled: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=12,
        message="Quantiles",
    )
    disk_bytes_spilled: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=13,
        message="Quantiles",
    )
    input_metrics: "InputQuantileMetrics" = proto.Field(
        proto.MESSAGE,
        number=14,
        message="InputQuantileMetrics",
    )
    output_metrics: "OutputQuantileMetrics" = proto.Field(
        proto.MESSAGE,
        number=15,
        message="OutputQuantileMetrics",
    )
    shuffle_read_metrics: "ShuffleReadQuantileMetrics" = proto.Field(
        proto.MESSAGE,
        number=16,
        message="ShuffleReadQuantileMetrics",
    )
    shuffle_write_metrics: "ShuffleWriteQuantileMetrics" = proto.Field(
        proto.MESSAGE,
        number=17,
        message="ShuffleWriteQuantileMetrics",
    )


class InputQuantileMetrics(proto.Message):
    r"""

    Attributes:
        bytes_read (google.cloud.dataproc_v1.types.Quantiles):

        records_read (google.cloud.dataproc_v1.types.Quantiles):

    """

    bytes_read: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="Quantiles",
    )
    records_read: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Quantiles",
    )


class OutputQuantileMetrics(proto.Message):
    r"""

    Attributes:
        bytes_written (google.cloud.dataproc_v1.types.Quantiles):

        records_written (google.cloud.dataproc_v1.types.Quantiles):

    """

    bytes_written: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="Quantiles",
    )
    records_written: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Quantiles",
    )


class ShuffleReadQuantileMetrics(proto.Message):
    r"""

    Attributes:
        read_bytes (google.cloud.dataproc_v1.types.Quantiles):

        read_records (google.cloud.dataproc_v1.types.Quantiles):

        remote_blocks_fetched (google.cloud.dataproc_v1.types.Quantiles):

        local_blocks_fetched (google.cloud.dataproc_v1.types.Quantiles):

        fetch_wait_time_millis (google.cloud.dataproc_v1.types.Quantiles):

        remote_bytes_read (google.cloud.dataproc_v1.types.Quantiles):

        remote_bytes_read_to_disk (google.cloud.dataproc_v1.types.Quantiles):

        total_blocks_fetched (google.cloud.dataproc_v1.types.Quantiles):

        remote_reqs_duration (google.cloud.dataproc_v1.types.Quantiles):

        shuffle_push_read_metrics (google.cloud.dataproc_v1.types.ShufflePushReadQuantileMetrics):

    """

    read_bytes: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="Quantiles",
    )
    read_records: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Quantiles",
    )
    remote_blocks_fetched: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Quantiles",
    )
    local_blocks_fetched: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=4,
        message="Quantiles",
    )
    fetch_wait_time_millis: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=5,
        message="Quantiles",
    )
    remote_bytes_read: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="Quantiles",
    )
    remote_bytes_read_to_disk: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=7,
        message="Quantiles",
    )
    total_blocks_fetched: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=8,
        message="Quantiles",
    )
    remote_reqs_duration: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=9,
        message="Quantiles",
    )
    shuffle_push_read_metrics: "ShufflePushReadQuantileMetrics" = proto.Field(
        proto.MESSAGE,
        number=10,
        message="ShufflePushReadQuantileMetrics",
    )


class ShufflePushReadQuantileMetrics(proto.Message):
    r"""

    Attributes:
        corrupt_merged_block_chunks (google.cloud.dataproc_v1.types.Quantiles):

        merged_fetch_fallback_count (google.cloud.dataproc_v1.types.Quantiles):

        remote_merged_blocks_fetched (google.cloud.dataproc_v1.types.Quantiles):

        local_merged_blocks_fetched (google.cloud.dataproc_v1.types.Quantiles):

        remote_merged_chunks_fetched (google.cloud.dataproc_v1.types.Quantiles):

        local_merged_chunks_fetched (google.cloud.dataproc_v1.types.Quantiles):

        remote_merged_bytes_read (google.cloud.dataproc_v1.types.Quantiles):

        local_merged_bytes_read (google.cloud.dataproc_v1.types.Quantiles):

        remote_merged_reqs_duration (google.cloud.dataproc_v1.types.Quantiles):

    """

    corrupt_merged_block_chunks: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="Quantiles",
    )
    merged_fetch_fallback_count: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Quantiles",
    )
    remote_merged_blocks_fetched: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Quantiles",
    )
    local_merged_blocks_fetched: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=4,
        message="Quantiles",
    )
    remote_merged_chunks_fetched: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=5,
        message="Quantiles",
    )
    local_merged_chunks_fetched: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=6,
        message="Quantiles",
    )
    remote_merged_bytes_read: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=7,
        message="Quantiles",
    )
    local_merged_bytes_read: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=8,
        message="Quantiles",
    )
    remote_merged_reqs_duration: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=9,
        message="Quantiles",
    )


class ShuffleWriteQuantileMetrics(proto.Message):
    r"""

    Attributes:
        write_bytes (google.cloud.dataproc_v1.types.Quantiles):

        write_records (google.cloud.dataproc_v1.types.Quantiles):

        write_time_nanos (google.cloud.dataproc_v1.types.Quantiles):

    """

    write_bytes: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=1,
        message="Quantiles",
    )
    write_records: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Quantiles",
    )
    write_time_nanos: "Quantiles" = proto.Field(
        proto.MESSAGE,
        number=3,
        message="Quantiles",
    )


class BuildInfo(proto.Message):
    r"""Native Build Info

    Attributes:
        build_key (str):
            Optional. Build key.
        build_value (str):
            Optional. Build value.
    """

    build_key: str = proto.Field(
        proto.STRING,
        number=1,
    )
    build_value: str = proto.Field(
        proto.STRING,
        number=2,
    )


class NativeBuildInfoUiData(proto.Message):
    r"""

    Attributes:
        build_info (MutableSequence[google.cloud.dataproc_v1.types.BuildInfo]):
            Optional. Build related details.
        build_class (str):
            Optional. Build class of Native.
    """

    build_info: MutableSequence["BuildInfo"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="BuildInfo",
    )
    build_class: str = proto.Field(
        proto.STRING,
        number=2,
    )


class FallbackReason(proto.Message):
    r"""Native SQL Execution Data

    Attributes:
        fallback_node (str):
            Optional. Fallback node information.
        fallback_reason (str):
            Optional. Fallback to Spark reason.
    """

    fallback_node: str = proto.Field(
        proto.STRING,
        number=1,
    )
    fallback_reason: str = proto.Field(
        proto.STRING,
        number=2,
    )


class NativeSqlExecutionUiData(proto.Message):
    r"""Native SQL Execution Data

    Attributes:
        execution_id (int):
            Output only. Execution ID of the Native SQL
            Execution.
        description (str):
            Optional. Description of the execution.
        num_native_nodes (int):
            Optional. Number of nodes in Native.
        num_fallback_nodes (int):
            Optional. Number of nodes fallen back to
            Spark.
        fallback_description (str):
            Optional. Description of the fallback.
        fallback_node_to_reason (MutableSequence[google.cloud.dataproc_v1.types.FallbackReason]):
            Optional. Fallback node to reason.
    """

    execution_id: int = proto.Field(
        proto.INT64,
        number=1,
    )
    description: str = proto.Field(
        proto.STRING,
        number=2,
    )
    num_native_nodes: int = proto.Field(
        proto.INT32,
        number=3,
    )
    num_fallback_nodes: int = proto.Field(
        proto.INT32,
        number=4,
    )
    fallback_description: str = proto.Field(
        proto.STRING,
        number=5,
    )
    fallback_node_to_reason: MutableSequence["FallbackReason"] = proto.RepeatedField(
        proto.MESSAGE,
        number=6,
        message="FallbackReason",
    )


__all__ = tuple(sorted(__protobuf__.manifest))
