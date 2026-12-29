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

from google.cloud.dataproc_v1.types import shared, spark_common

__protobuf__ = proto.module(
    package="google.cloud.dataproc.v1",
    manifest={
        "CreateSessionRequest",
        "GetSessionRequest",
        "ListSessionsRequest",
        "ListSessionsResponse",
        "TerminateSessionRequest",
        "DeleteSessionRequest",
        "Session",
        "JupyterConfig",
        "SparkConnectConfig",
        "SearchSessionSparkApplicationsRequest",
        "SearchSessionSparkApplicationsResponse",
        "AccessSessionSparkApplicationRequest",
        "AccessSessionSparkApplicationResponse",
        "SearchSessionSparkApplicationJobsRequest",
        "SearchSessionSparkApplicationJobsResponse",
        "AccessSessionSparkApplicationJobRequest",
        "AccessSessionSparkApplicationJobResponse",
        "SearchSessionSparkApplicationStagesRequest",
        "SearchSessionSparkApplicationStagesResponse",
        "SearchSessionSparkApplicationStageAttemptsRequest",
        "SearchSessionSparkApplicationStageAttemptsResponse",
        "AccessSessionSparkApplicationStageAttemptRequest",
        "AccessSessionSparkApplicationStageAttemptResponse",
        "SearchSessionSparkApplicationStageAttemptTasksRequest",
        "SearchSessionSparkApplicationStageAttemptTasksResponse",
        "SearchSessionSparkApplicationExecutorsRequest",
        "SearchSessionSparkApplicationExecutorsResponse",
        "SearchSessionSparkApplicationExecutorStageSummaryRequest",
        "SearchSessionSparkApplicationExecutorStageSummaryResponse",
        "SearchSessionSparkApplicationSqlQueriesRequest",
        "SearchSessionSparkApplicationSqlQueriesResponse",
        "AccessSessionSparkApplicationSqlQueryRequest",
        "AccessSessionSparkApplicationSqlQueryResponse",
        "AccessSessionSparkApplicationSqlSparkPlanGraphRequest",
        "AccessSessionSparkApplicationSqlSparkPlanGraphResponse",
        "AccessSessionSparkApplicationStageRddOperationGraphRequest",
        "AccessSessionSparkApplicationStageRddOperationGraphResponse",
        "AccessSessionSparkApplicationEnvironmentInfoRequest",
        "AccessSessionSparkApplicationEnvironmentInfoResponse",
        "SummarizeSessionSparkApplicationJobsRequest",
        "SummarizeSessionSparkApplicationJobsResponse",
        "SummarizeSessionSparkApplicationStagesRequest",
        "SummarizeSessionSparkApplicationStagesResponse",
        "SummarizeSessionSparkApplicationStageAttemptTasksRequest",
        "SummarizeSessionSparkApplicationStageAttemptTasksResponse",
        "SummarizeSessionSparkApplicationExecutorsRequest",
        "SummarizeSessionSparkApplicationExecutorsResponse",
        "SearchSessionSparkApplicationNativeSqlQueriesRequest",
        "SearchSessionSparkApplicationNativeSqlQueriesResponse",
        "AccessSessionSparkApplicationNativeSqlQueryRequest",
        "AccessSessionSparkApplicationNativeSqlQueryResponse",
        "AccessSessionSparkApplicationNativeBuildInfoRequest",
        "AccessSessionSparkApplicationNativeBuildInfoResponse",
    },
)


class CreateSessionRequest(proto.Message):
    r"""A request to create a session.

    Attributes:
        parent (str):
            Required. The parent resource where this
            session will be created.
        session (google.cloud.dataproc_v1.types.Session):
            Required. The interactive session to create.
        session_id (str):
            Required. The ID to use for the session, which becomes the
            final component of the session's resource name.

            This value must be 4-63 characters. Valid characters are
            /[a-z][0-9]-/.
        request_id (str):
            Optional. A unique ID used to identify the request. If the
            service receives two
            `CreateSessionRequests <https://cloud.google.com/dataproc/docs/reference/rpc/google.cloud.dataproc.v1#google.cloud.dataproc.v1.CreateSessionRequest>`__\ s
            with the same ID, the second request is ignored, and the
            first [Session][google.cloud.dataproc.v1.Session] is created
            and stored in the backend.

            Recommendation: Set this value to a
            `UUID <https://en.wikipedia.org/wiki/Universally_unique_identifier>`__.

            The value must contain only letters (a-z, A-Z), numbers
            (0-9), underscores (\_), and hyphens (-). The maximum length
            is 40 characters.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    session: "Session" = proto.Field(
        proto.MESSAGE,
        number=2,
        message="Session",
    )
    session_id: str = proto.Field(
        proto.STRING,
        number=3,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=4,
    )


class GetSessionRequest(proto.Message):
    r"""A request to get the resource representation for a session.

    Attributes:
        name (str):
            Required. The name of the session to
            retrieve.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )


class ListSessionsRequest(proto.Message):
    r"""A request to list sessions in a project.

    Attributes:
        parent (str):
            Required. The parent, which owns this
            collection of sessions.
        page_size (int):
            Optional. The maximum number of sessions to
            return in each response. The service may return
            fewer than this value.
        page_token (str):
            Optional. A page token received from a previous
            ``ListSessions`` call. Provide this token to retrieve the
            subsequent page.
        filter (str):
            Optional. A filter for the sessions to return in the
            response.

            A filter is a logical expression constraining the values of
            various fields in each session resource. Filters are case
            sensitive, and may contain multiple clauses combined with
            logical operators (AND, OR). Supported fields are
            ``session_id``, ``session_uuid``, ``state``,
            ``create_time``, and ``labels``.

            Example:
            ``state = ACTIVE and create_time < "2023-01-01T00:00:00Z"``
            is a filter for sessions in an ACTIVE state that were
            created before 2023-01-01.
            ``state = ACTIVE and labels.environment=production`` is a
            filter for sessions in an ACTIVE state that have a
            production environment label.

            See https://google.aip.dev/assets/misc/ebnf-filtering.txt
            for a detailed description of the filter syntax and a list
            of supported comparators.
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


class ListSessionsResponse(proto.Message):
    r"""A list of interactive sessions.

    Attributes:
        sessions (MutableSequence[google.cloud.dataproc_v1.types.Session]):
            Output only. The sessions from the specified
            collection.
        next_page_token (str):
            A token, which can be sent as ``page_token``, to retrieve
            the next page. If this field is omitted, there are no
            subsequent pages.
    """

    @property
    def raw_page(self):
        return self

    sessions: MutableSequence["Session"] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message="Session",
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class TerminateSessionRequest(proto.Message):
    r"""A request to terminate an interactive session.

    Attributes:
        name (str):
            Required. The name of the session resource to
            terminate.
        request_id (str):
            Optional. A unique ID used to identify the request. If the
            service receives two
            `TerminateSessionRequest <https://cloud.google.com/dataproc/docs/reference/rpc/google.cloud.dataproc.v1#google.cloud.dataproc.v1.TerminateSessionRequest>`__\ s
            with the same ID, the second request is ignored.

            Recommendation: Set this value to a
            `UUID <https://en.wikipedia.org/wiki/Universally_unique_identifier>`__.

            The value must contain only letters (a-z, A-Z), numbers
            (0-9), underscores (\_), and hyphens (-). The maximum length
            is 40 characters.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=2,
    )


class DeleteSessionRequest(proto.Message):
    r"""A request to delete a session.

    Attributes:
        name (str):
            Required. The name of the session resource to
            delete.
        request_id (str):
            Optional. A unique ID used to identify the request. If the
            service receives two
            `DeleteSessionRequest <https://cloud.google.com/dataproc/docs/reference/rpc/google.cloud.dataproc.v1#google.cloud.dataproc.v1.DeleteSessionRequest>`__\ s
            with the same ID, the second request is ignored.

            Recommendation: Set this value to a
            `UUID <https://en.wikipedia.org/wiki/Universally_unique_identifier>`__.

            The value must contain only letters (a-z, A-Z), numbers
            (0-9), underscores (\_), and hyphens (-). The maximum length
            is 40 characters.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    request_id: str = proto.Field(
        proto.STRING,
        number=2,
    )


class Session(proto.Message):
    r"""A representation of a session.

    This message has `oneof`_ fields (mutually exclusive fields).
    For each oneof, at most one member field can be set at the same time.
    Setting any member of the oneof automatically clears all other
    members.

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Identifier. The resource name of the session.
        uuid (str):
            Output only. A session UUID (Unique Universal
            Identifier). The service generates this value
            when it creates the session.
        create_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time when the session was
            created.
        jupyter_session (google.cloud.dataproc_v1.types.JupyterConfig):
            Optional. Jupyter session config.

            This field is a member of `oneof`_ ``session_config``.
        spark_connect_session (google.cloud.dataproc_v1.types.SparkConnectConfig):
            Optional. Spark connect session config.

            This field is a member of `oneof`_ ``session_config``.
        runtime_info (google.cloud.dataproc_v1.types.RuntimeInfo):
            Output only. Runtime information about
            session execution.
        state (google.cloud.dataproc_v1.types.Session.State):
            Output only. A state of the session.
        state_message (str):
            Output only. Session state details, such as the failure
            description if the state is ``FAILED``.
        state_time (google.protobuf.timestamp_pb2.Timestamp):
            Output only. The time when the session
            entered the current state.
        creator (str):
            Output only. The email address of the user
            who created the session.
        labels (MutableMapping[str, str]):
            Optional. The labels to associate with the session. Label
            **keys** must contain 1 to 63 characters, and must conform
            to `RFC 1035 <https://www.ietf.org/rfc/rfc1035.txt>`__.
            Label **values** may be empty, but, if present, must contain
            1 to 63 characters, and must conform to `RFC
            1035 <https://www.ietf.org/rfc/rfc1035.txt>`__. No more than
            32 labels can be associated with a session.
        runtime_config (google.cloud.dataproc_v1.types.RuntimeConfig):
            Optional. Runtime configuration for the
            session execution.
        environment_config (google.cloud.dataproc_v1.types.EnvironmentConfig):
            Optional. Environment configuration for the
            session execution.
        user (str):
            Optional. The email address of the user who
            owns the session.
        state_history (MutableSequence[google.cloud.dataproc_v1.types.Session.SessionStateHistory]):
            Output only. Historical state information for
            the session.
        session_template (str):
            Optional. The session template used by the session.

            Only resource names, including project ID and location, are
            valid.

            Example:

            - ``https://www.googleapis.com/compute/v1/projects/[project_id]/locations/[dataproc_region]/sessionTemplates/[template_id]``
            - ``projects/[project_id]/locations/[dataproc_region]/sessionTemplates/[template_id]``

            The template must be in the same project and Dataproc region
            as the session.
    """

    class State(proto.Enum):
        r"""The session state.

        Values:
            STATE_UNSPECIFIED (0):
                The session state is unknown.
            CREATING (1):
                The session is created prior to running.
            ACTIVE (2):
                The session is running.
            TERMINATING (3):
                The session is terminating.
            TERMINATED (4):
                The session is terminated successfully.
            FAILED (5):
                The session is no longer running due to an
                error.
        """

        STATE_UNSPECIFIED = 0
        CREATING = 1
        ACTIVE = 2
        TERMINATING = 3
        TERMINATED = 4
        FAILED = 5

    class SessionStateHistory(proto.Message):
        r"""Historical state information.

        Attributes:
            state (google.cloud.dataproc_v1.types.Session.State):
                Output only. The state of the session at this
                point in the session history.
            state_message (str):
                Output only. Details about the state at this
                point in the session history.
            state_start_time (google.protobuf.timestamp_pb2.Timestamp):
                Output only. The time when the session
                entered the historical state.
        """

        state: "Session.State" = proto.Field(
            proto.ENUM,
            number=1,
            enum="Session.State",
        )
        state_message: str = proto.Field(
            proto.STRING,
            number=2,
        )
        state_start_time: timestamp_pb2.Timestamp = proto.Field(
            proto.MESSAGE,
            number=3,
            message=timestamp_pb2.Timestamp,
        )

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    uuid: str = proto.Field(
        proto.STRING,
        number=2,
    )
    create_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=3,
        message=timestamp_pb2.Timestamp,
    )
    jupyter_session: "JupyterConfig" = proto.Field(
        proto.MESSAGE,
        number=4,
        oneof="session_config",
        message="JupyterConfig",
    )
    spark_connect_session: "SparkConnectConfig" = proto.Field(
        proto.MESSAGE,
        number=17,
        oneof="session_config",
        message="SparkConnectConfig",
    )
    runtime_info: shared.RuntimeInfo = proto.Field(
        proto.MESSAGE,
        number=6,
        message=shared.RuntimeInfo,
    )
    state: State = proto.Field(
        proto.ENUM,
        number=7,
        enum=State,
    )
    state_message: str = proto.Field(
        proto.STRING,
        number=8,
    )
    state_time: timestamp_pb2.Timestamp = proto.Field(
        proto.MESSAGE,
        number=9,
        message=timestamp_pb2.Timestamp,
    )
    creator: str = proto.Field(
        proto.STRING,
        number=10,
    )
    labels: MutableMapping[str, str] = proto.MapField(
        proto.STRING,
        proto.STRING,
        number=11,
    )
    runtime_config: shared.RuntimeConfig = proto.Field(
        proto.MESSAGE,
        number=12,
        message=shared.RuntimeConfig,
    )
    environment_config: shared.EnvironmentConfig = proto.Field(
        proto.MESSAGE,
        number=13,
        message=shared.EnvironmentConfig,
    )
    user: str = proto.Field(
        proto.STRING,
        number=14,
    )
    state_history: MutableSequence[SessionStateHistory] = proto.RepeatedField(
        proto.MESSAGE,
        number=15,
        message=SessionStateHistory,
    )
    session_template: str = proto.Field(
        proto.STRING,
        number=16,
    )


class JupyterConfig(proto.Message):
    r"""Jupyter configuration for an interactive session.

    Attributes:
        kernel (google.cloud.dataproc_v1.types.JupyterConfig.Kernel):
            Optional. Kernel
        display_name (str):
            Optional. Display name, shown in the Jupyter
            kernelspec card.
    """

    class Kernel(proto.Enum):
        r"""Jupyter kernel types.

        Values:
            KERNEL_UNSPECIFIED (0):
                The kernel is unknown.
            PYTHON (1):
                Python kernel.
            SCALA (2):
                Scala kernel.
        """

        KERNEL_UNSPECIFIED = 0
        PYTHON = 1
        SCALA = 2

    kernel: Kernel = proto.Field(
        proto.ENUM,
        number=1,
        enum=Kernel,
    )
    display_name: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SparkConnectConfig(proto.Message):
    r"""Spark connect configuration for an interactive session."""


class SearchSessionSparkApplicationsRequest(proto.Message):
    r"""A request to get the summary of Spark Applications

    Attributes:
        parent (str):
            Required. The fully qualified name of the session to
            retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID".
        page_size (int):
            Optional. Maximum number of applications to
            return in each response. The service may return
            fewer than this. The default page size is 10;
            the maximum page size is 100.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplications`` call. Provide this token
            to retrieve the subsequent page.
    """

    parent: str = proto.Field(
        proto.STRING,
        number=1,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=7,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=8,
    )


class SearchSessionSparkApplicationsResponse(proto.Message):
    r"""A list of summary of Spark Applications

    Attributes:
        spark_applications (MutableSequence[google.cloud.dataproc_v1.types.SparkApplication]):
            Output only. High level information
            corresponding to an application.
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the page_token in a subsequent
            SearchSessionSparkApplicationsRequest.
    """

    @property
    def raw_page(self):
        return self

    spark_applications: MutableSequence[shared.SparkApplication] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=shared.SparkApplication,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationRequest(proto.Message):
    r"""A request to get the summary of a Spark Application

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationResponse(proto.Message):
    r"""A summary of Spark Application

    Attributes:
        application (google.cloud.dataproc_v1.types.ApplicationInfo):
            Output only. High level information
            corresponding to an application.
    """

    application: spark_common.ApplicationInfo = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.ApplicationInfo,
    )


class SearchSessionSparkApplicationJobsRequest(proto.Message):
    r"""A request to get the Jobs of a Spark Application

    .. _oneof: https://proto-plus-python.readthedocs.io/en/stable/fields.html#oneofs-mutually-exclusive-fields

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        job_status (google.cloud.dataproc_v1.types.JobExecutionStatus):
            Optional. List only jobs in the specific
            state.

            This field is a member of `oneof`_ ``_job_status``.
        page_size (int):
            Optional. Maximum number of jobs to return in
            each response. The service may return fewer than
            this. The default page size is 10; the maximum
            page size is 100.
        page_token (str):
            Optional. A page token received from a
            previous SearchSessionSparkApplicationJobs call.
            Provide this token to retrieve the subsequent
            page.
        job_ids (MutableSequence[int]):
            Optional. List of Job IDs to filter by if
            provided.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    job_status: spark_common.JobExecutionStatus = proto.Field(
        proto.ENUM,
        number=3,
        optional=True,
        enum=spark_common.JobExecutionStatus,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=4,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=5,
    )
    job_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=6,
    )


class SearchSessionSparkApplicationJobsResponse(proto.Message):
    r"""A list of Jobs associated with a Spark Application.

    Attributes:
        spark_application_jobs (MutableSequence[google.cloud.dataproc_v1.types.JobData]):
            Output only. Data corresponding to a spark
            job.
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the page_token in a subsequent
            SearchSessionSparkApplicationJobsRequest.
    """

    @property
    def raw_page(self):
        return self

    spark_application_jobs: MutableSequence[spark_common.JobData] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=spark_common.JobData,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationJobRequest(proto.Message):
    r"""A request to get details of a particular job associated with
    a Spark Application

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        job_id (int):
            Required. Job ID to fetch data for.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    job_id: int = proto.Field(
        proto.INT64,
        number=3,
    )


class AccessSessionSparkApplicationJobResponse(proto.Message):
    r"""Details of a particular job associated with Spark Application

    Attributes:
        job_data (google.cloud.dataproc_v1.types.JobData):
            Output only. Data corresponding to a spark
            job.
    """

    job_data: spark_common.JobData = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.JobData,
    )


class SearchSessionSparkApplicationStagesRequest(proto.Message):
    r"""A request to get the Stages of a Spark Application

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_status (google.cloud.dataproc_v1.types.StageStatus):
            Optional. List only stages in the given
            state.
        page_size (int):
            Optional. Maximum number of stages (paging based on
            stage_id) to return in each response. The service may return
            fewer than this. The default page size is 10; the maximum
            page size is 100.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplicationStages`` call. Provide this
            token to retrieve the subsequent page.
        summary_metrics_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. The list of summary metrics fields to include.
            Empty list will default to skip all summary metrics fields.
            Example, if the response should include TaskQuantileMetrics,
            the request should have ``task_quantile_metrics`` in
            summary_metrics_mask field
        stage_ids (MutableSequence[int]):
            Optional. List of Stage IDs to filter by if
            provided.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_status: spark_common.StageStatus = proto.Field(
        proto.ENUM,
        number=3,
        enum=spark_common.StageStatus,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=4,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=5,
    )
    summary_metrics_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=6,
        message=field_mask_pb2.FieldMask,
    )
    stage_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=7,
    )


class SearchSessionSparkApplicationStagesResponse(proto.Message):
    r"""A list of stages associated with a Spark Application.

    Attributes:
        spark_application_stages (MutableSequence[google.cloud.dataproc_v1.types.StageData]):
            Output only. Data corresponding to a stage.
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the ``page_token`` in a subsequent
            ``SearchSessionSparkApplicationStagesRequest``.
    """

    @property
    def raw_page(self):
        return self

    spark_application_stages: MutableSequence[spark_common.StageData] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=spark_common.StageData,
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SearchSessionSparkApplicationStageAttemptsRequest(proto.Message):
    r"""A request to get a list of Stage Attempts for a stage of a
    Spark Application

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_id (int):
            Required. Stage ID for which attempts are to
            be fetched
        page_size (int):
            Optional. Maximum number of stage attempts (paging based on
            stage_attempt_id) to return in each response. The service
            may return fewer than this. The default page size is 10; the
            maximum page size is 100.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplicationStageAttempts`` call. Provide
            this token to retrieve the subsequent page.
        summary_metrics_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. The list of summary metrics fields to include.
            Empty list will default to skip all summary metrics fields.
            Example, if the response should include TaskQuantileMetrics,
            the request should have ``task_quantile_metrics`` in
            summary_metrics_mask field
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=4,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=5,
    )
    summary_metrics_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=6,
        message=field_mask_pb2.FieldMask,
    )


class SearchSessionSparkApplicationStageAttemptsResponse(proto.Message):
    r"""A list of Stage Attempts for a Stage of a Spark Application.

    Attributes:
        spark_application_stage_attempts (MutableSequence[google.cloud.dataproc_v1.types.StageData]):
            Output only. Data corresponding to a stage
            attempts
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the ``page_token`` in a subsequent
            ``SearchSessionSparkApplicationStageAttemptsRequest``.
    """

    @property
    def raw_page(self):
        return self

    spark_application_stage_attempts: MutableSequence[spark_common.StageData] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=spark_common.StageData,
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationStageAttemptRequest(proto.Message):
    r"""A request to get a Stage Attempt for a stage of a Spark
    Application

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_id (int):
            Required. Stage ID
        stage_attempt_id (int):
            Required. Stage Attempt ID
        summary_metrics_mask (google.protobuf.field_mask_pb2.FieldMask):
            Optional. The list of summary metrics fields to include.
            Empty list will default to skip all summary metrics fields.
            Example, if the response should include TaskQuantileMetrics,
            the request should have ``task_quantile_metrics`` in
            summary_metrics_mask field
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=4,
    )
    summary_metrics_mask: field_mask_pb2.FieldMask = proto.Field(
        proto.MESSAGE,
        number=6,
        message=field_mask_pb2.FieldMask,
    )


class AccessSessionSparkApplicationStageAttemptResponse(proto.Message):
    r"""Stage Attempt for a Stage of a Spark Application

    Attributes:
        stage_data (google.cloud.dataproc_v1.types.StageData):
            Output only. Data corresponding to a stage.
    """

    stage_data: spark_common.StageData = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.StageData,
    )


class SearchSessionSparkApplicationStageAttemptTasksRequest(proto.Message):
    r"""Request to get tasks for a stage of a Spark Application

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_id (int):
            Required. Stage ID
        stage_attempt_id (int):
            Required. Stage Attempt ID
        page_size (int):
            Optional. Maximum number of tasks to return
            in each response. The service may return fewer
            than this. The default page size is 10; the
            maximum page size is 1000.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplicationStageAttemptTasks`` call.
            Provide this token to retrieve the subsequent page.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=4,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=7,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=8,
    )


class SearchSessionSparkApplicationStageAttemptTasksResponse(proto.Message):
    r"""List of tasks for a stage of a Spark Application

    Attributes:
        spark_application_stage_attempt_tasks (MutableSequence[google.cloud.dataproc_v1.types.TaskData]):
            Output only. Data corresponding to tasks
            created by spark.
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the ``page_token`` in a subsequent
            ``SearchSessionSparkApplicationStageAttemptTasksRequest``.
    """

    @property
    def raw_page(self):
        return self

    spark_application_stage_attempt_tasks: MutableSequence[spark_common.TaskData] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=spark_common.TaskData,
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SearchSessionSparkApplicationExecutorsRequest(proto.Message):
    r"""Request to get executors for a Spark Application

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        executor_status (google.cloud.dataproc_v1.types.ExecutorStatus):
            Optional. Filter to select whether active/
            dead or all executors should be selected.
        page_size (int):
            Optional. Maximum number of executors to
            return in each response. The service may return
            fewer than this. The default page size is 10;
            the maximum page size is 100.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplicationExecutors`` call. Provide
            this token to retrieve the subsequent page.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    executor_status: spark_common.ExecutorStatus = proto.Field(
        proto.ENUM,
        number=3,
        enum=spark_common.ExecutorStatus,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=4,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=5,
    )


class SearchSessionSparkApplicationExecutorsResponse(proto.Message):
    r"""List of Executors associated with a Spark Application.

    Attributes:
        spark_application_executors (MutableSequence[google.cloud.dataproc_v1.types.ExecutorSummary]):
            Details about executors used by the
            application.
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the ``page_token`` in a subsequent
            ``SearchSessionSparkApplicationExecutorsRequest``.
    """

    @property
    def raw_page(self):
        return self

    spark_application_executors: MutableSequence[spark_common.ExecutorSummary] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=spark_common.ExecutorSummary,
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SearchSessionSparkApplicationExecutorStageSummaryRequest(proto.Message):
    r"""Request to get executor summary with respect to a spark stage
    attempt.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_id (int):
            Required. Stage ID
        stage_attempt_id (int):
            Required. Stage Attempt ID
        page_size (int):
            Optional. Maximum number of executors to
            return in each response. The service may return
            fewer than this. The default page size is 10;
            the maximum page size is 100.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplicationExecutorStageSummary`` call.
            Provide this token to retrieve the subsequent page.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=4,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=5,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=6,
    )


class SearchSessionSparkApplicationExecutorStageSummaryResponse(proto.Message):
    r"""List of Executors associated with a Spark Application Stage.

    Attributes:
        spark_application_stage_executors (MutableSequence[google.cloud.dataproc_v1.types.ExecutorStageSummary]):
            Details about executors used by the
            application stage.
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the ``page_token`` in a subsequent
            ``SearchSessionSparkApplicationExecutorStageSummaryRequest``.
    """

    @property
    def raw_page(self):
        return self

    spark_application_stage_executors: MutableSequence[
        spark_common.ExecutorStageSummary
    ] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=spark_common.ExecutorStageSummary,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SearchSessionSparkApplicationSqlQueriesRequest(proto.Message):
    r"""Request to get all queries for a Spark Application.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        details (bool):
            Optional. Lists/ hides details of Spark plan
            nodes. True is set to list and false to hide.
        plan_description (bool):
            Optional. Enables/ disables physical plan
            description on demand
        page_size (int):
            Optional. Maximum number of queries to return
            in each response. The service may return fewer
            than this. The default page size is 10; the
            maximum page size is 100.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplicationSqlQueries`` call. Provide
            this token to retrieve the subsequent page.
        operation_ids (MutableSequence[str]):
            Optional. List of Spark Connect operation IDs
            to filter by if provided.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    details: bool = proto.Field(
        proto.BOOL,
        number=3,
    )
    plan_description: bool = proto.Field(
        proto.BOOL,
        number=4,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=5,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=6,
    )
    operation_ids: MutableSequence[str] = proto.RepeatedField(
        proto.STRING,
        number=7,
    )


class SearchSessionSparkApplicationSqlQueriesResponse(proto.Message):
    r"""List of all queries for a Spark Application.

    Attributes:
        spark_application_sql_queries (MutableSequence[google.cloud.dataproc_v1.types.SqlExecutionUiData]):
            Output only. SQL Execution Data
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the ``page_token`` in a subsequent
            ``SearchSessionSparkApplicationSqlQueriesRequest``.
    """

    @property
    def raw_page(self):
        return self

    spark_application_sql_queries: MutableSequence[spark_common.SqlExecutionUiData] = (
        proto.RepeatedField(
            proto.MESSAGE,
            number=1,
            message=spark_common.SqlExecutionUiData,
        )
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationSqlQueryRequest(proto.Message):
    r"""Request to get a specific query for a Spark Application.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        execution_id (int):
            Required. Execution ID
        details (bool):
            Optional. Lists/ hides details of Spark plan
            nodes. True is set to list and false to hide.
        plan_description (bool):
            Optional. Enables/ disables physical plan
            description on demand
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    execution_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    details: bool = proto.Field(
        proto.BOOL,
        number=4,
    )
    plan_description: bool = proto.Field(
        proto.BOOL,
        number=5,
    )


class AccessSessionSparkApplicationSqlQueryResponse(proto.Message):
    r"""Details of a query for a Spark Application

    Attributes:
        execution_data (google.cloud.dataproc_v1.types.SqlExecutionUiData):
            SQL Execution Data
    """

    execution_data: spark_common.SqlExecutionUiData = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.SqlExecutionUiData,
    )


class AccessSessionSparkApplicationSqlSparkPlanGraphRequest(proto.Message):
    r"""Request SparkPlanGraph for an execution

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        execution_id (int):
            Required. Execution ID
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    execution_id: int = proto.Field(
        proto.INT64,
        number=3,
    )


class AccessSessionSparkApplicationSqlSparkPlanGraphResponse(proto.Message):
    r"""SparkPlanGraph for a Spark Application execution limited to
    maximum 10000 clusters.

    Attributes:
        spark_plan_graph (google.cloud.dataproc_v1.types.SparkPlanGraph):
            SparkPlanGraph for a Spark Application
            execution.
    """

    spark_plan_graph: spark_common.SparkPlanGraph = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.SparkPlanGraph,
    )


class AccessSessionSparkApplicationStageRddOperationGraphRequest(proto.Message):
    r"""Request to get RDD operation graph for a Spark Application
    Stage

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_id (int):
            Required. Stage ID
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=3,
    )


class AccessSessionSparkApplicationStageRddOperationGraphResponse(proto.Message):
    r"""RDD operation graph for a Spark Application Stage limited to
    maximum 10000 clusters.

    Attributes:
        rdd_operation_graph (google.cloud.dataproc_v1.types.RddOperationGraph):
            RDD operation graph for a Spark Application
            Stage.
    """

    rdd_operation_graph: spark_common.RddOperationGraph = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.RddOperationGraph,
    )


class AccessSessionSparkApplicationEnvironmentInfoRequest(proto.Message):
    r"""Request to get environment details of a Spark Application.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationEnvironmentInfoResponse(proto.Message):
    r"""Environment details of a Spark Application.

    Attributes:
        application_environment_info (google.cloud.dataproc_v1.types.ApplicationEnvironmentInfo):
            Details about the Environment that the
            application is running in.
    """

    application_environment_info: spark_common.ApplicationEnvironmentInfo = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.ApplicationEnvironmentInfo,
    )


class SummarizeSessionSparkApplicationJobsRequest(proto.Message):
    r"""Request to get summary of a Spark Application Jobs.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        job_ids (MutableSequence[int]):
            Optional. List of Job IDs to filter by if
            provided.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    job_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=3,
    )


class SummarizeSessionSparkApplicationJobsResponse(proto.Message):
    r"""Summary of a Spark Application jobs.

    Attributes:
        jobs_summary (google.cloud.dataproc_v1.types.JobsSummary):
            Summary of a Spark Application Jobs
    """

    jobs_summary: spark_common.JobsSummary = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.JobsSummary,
    )


class SummarizeSessionSparkApplicationStagesRequest(proto.Message):
    r"""Request to get summary of a Spark Application Stages.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_ids (MutableSequence[int]):
            Optional. List of Stage IDs to filter by if
            provided.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_ids: MutableSequence[int] = proto.RepeatedField(
        proto.INT64,
        number=3,
    )


class SummarizeSessionSparkApplicationStagesResponse(proto.Message):
    r"""Summary of a Spark Application stages.

    Attributes:
        stages_summary (google.cloud.dataproc_v1.types.StagesSummary):
            Summary of a Spark Application Stages
    """

    stages_summary: spark_common.StagesSummary = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.StagesSummary,
    )


class SummarizeSessionSparkApplicationStageAttemptTasksRequest(proto.Message):
    r"""Request to get summary of tasks for a Spark Application Stage
    Attempt.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        stage_id (int):
            Required. Stage ID
        stage_attempt_id (int):
            Required. Stage Attempt ID
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    stage_id: int = proto.Field(
        proto.INT64,
        number=3,
    )
    stage_attempt_id: int = proto.Field(
        proto.INT32,
        number=4,
    )


class SummarizeSessionSparkApplicationStageAttemptTasksResponse(proto.Message):
    r"""Summary of tasks for a Spark Application stage attempt.

    Attributes:
        stage_attempt_tasks_summary (google.cloud.dataproc_v1.types.StageAttemptTasksSummary):
            Summary of tasks for a Spark Application
            Stage Attempt
    """

    stage_attempt_tasks_summary: spark_common.StageAttemptTasksSummary = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.StageAttemptTasksSummary,
    )


class SummarizeSessionSparkApplicationExecutorsRequest(proto.Message):
    r"""Request to get consolidated summary of executors for a Spark
    Application.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )


class SummarizeSessionSparkApplicationExecutorsResponse(proto.Message):
    r"""Consolidated summary of executors for a Spark Application.

    Attributes:
        application_id (str):
            Spark Application Id
        active_executor_summary (google.cloud.dataproc_v1.types.ConsolidatedExecutorSummary):
            Consolidated summary for active executors.
        dead_executor_summary (google.cloud.dataproc_v1.types.ConsolidatedExecutorSummary):
            Consolidated summary for dead executors.
        total_executor_summary (google.cloud.dataproc_v1.types.ConsolidatedExecutorSummary):
            Overall consolidated summary for all
            executors.
    """

    application_id: str = proto.Field(
        proto.STRING,
        number=1,
    )
    active_executor_summary: spark_common.ConsolidatedExecutorSummary = proto.Field(
        proto.MESSAGE,
        number=2,
        message=spark_common.ConsolidatedExecutorSummary,
    )
    dead_executor_summary: spark_common.ConsolidatedExecutorSummary = proto.Field(
        proto.MESSAGE,
        number=3,
        message=spark_common.ConsolidatedExecutorSummary,
    )
    total_executor_summary: spark_common.ConsolidatedExecutorSummary = proto.Field(
        proto.MESSAGE,
        number=4,
        message=spark_common.ConsolidatedExecutorSummary,
    )


class SearchSessionSparkApplicationNativeSqlQueriesRequest(proto.Message):
    r"""Request to get all Native queries for a Spark Application.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        page_size (int):
            Optional. Maximum number of queries to return
            in each response. The service may return fewer
            than this. The default page size is 10; the
            maximum page size is 100.
        page_token (str):
            Optional. A page token received from a previous
            ``SearchSessionSparkApplicationNativeSqlQueries`` call.
            Provide this token to retrieve the subsequent page.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    page_size: int = proto.Field(
        proto.INT32,
        number=3,
    )
    page_token: str = proto.Field(
        proto.STRING,
        number=4,
    )


class SearchSessionSparkApplicationNativeSqlQueriesResponse(proto.Message):
    r"""List of all Native queries for a Spark Application.

    Attributes:
        spark_application_native_sql_queries (MutableSequence[google.cloud.dataproc_v1.types.NativeSqlExecutionUiData]):
            Output only. Native SQL Execution Data
        next_page_token (str):
            This token is included in the response if there are more
            results to fetch. To fetch additional results, provide this
            value as the ``page_token`` in a subsequent
            ``SearchSessionSparkApplicationNativeSqlQueriesRequest``.
    """

    @property
    def raw_page(self):
        return self

    spark_application_native_sql_queries: MutableSequence[
        spark_common.NativeSqlExecutionUiData
    ] = proto.RepeatedField(
        proto.MESSAGE,
        number=1,
        message=spark_common.NativeSqlExecutionUiData,
    )
    next_page_token: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationNativeSqlQueryRequest(proto.Message):
    r"""Request to get a specific native query for a Spark
    Application.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
        execution_id (int):
            Required. Execution ID
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )
    execution_id: int = proto.Field(
        proto.INT64,
        number=3,
    )


class AccessSessionSparkApplicationNativeSqlQueryResponse(proto.Message):
    r"""Details of a native query for a Spark Application

    Attributes:
        execution_data (google.cloud.dataproc_v1.types.NativeSqlExecutionUiData):
            Native SQL Execution Data
    """

    execution_data: spark_common.NativeSqlExecutionUiData = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.NativeSqlExecutionUiData,
    )


class AccessSessionSparkApplicationNativeBuildInfoRequest(proto.Message):
    r"""Request to get a specific native build information for a
    Spark Application.

    Attributes:
        name (str):
            Required. The fully qualified name of the spark application
            to retrieve in the format
            "projects/PROJECT_ID/locations/DATAPROC_REGION/sessions/SESSION_ID/sparkApplications/APPLICATION_ID".
        parent (str):
            Required. Parent (Session) resource
            reference.
    """

    name: str = proto.Field(
        proto.STRING,
        number=1,
    )
    parent: str = proto.Field(
        proto.STRING,
        number=2,
    )


class AccessSessionSparkApplicationNativeBuildInfoResponse(proto.Message):
    r"""Details of a native build info for a Spark Application

    Attributes:
        execution_data (google.cloud.dataproc_v1.types.NativeBuildInfoUiData):
            Native Build Info Data
    """

    execution_data: spark_common.NativeBuildInfoUiData = proto.Field(
        proto.MESSAGE,
        number=1,
        message=spark_common.NativeBuildInfoUiData,
    )


__all__ = tuple(sorted(__protobuf__.manifest))
