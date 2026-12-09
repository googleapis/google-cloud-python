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
import abc
from typing import Awaitable, Callable, Dict, Optional, Sequence, Union

import google.api_core
import google.auth  # type: ignore
import google.protobuf
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, operations_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.iam.v1 import (
    iam_policy_pb2,  # type: ignore
    policy_pb2,  # type: ignore
)
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.dataproc_v1 import gapic_version as package_version
from google.cloud.dataproc_v1.types import sessions

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class SessionControllerTransport(abc.ABC):
    """Abstract transport class for SessionController."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/cloud-platform",
        "https://www.googleapis.com/auth/dataproc",
        "https://www.googleapis.com/auth/dataproc.read-only",
    )

    DEFAULT_HOST: str = "dataproc.googleapis.com"

    def __init__(
        self,
        *,
        host: str = DEFAULT_HOST,
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        api_audience: Optional[str] = None,
        **kwargs,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'dataproc.googleapis.com').
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is mutually exclusive with credentials. This argument will be
                removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A list of scopes.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you're developing
                your own client library.
            always_use_jwt_access (Optional[bool]): Whether self signed JWT should
                be used for service account credentials.
            api_audience (Optional[str]): The intended audience for the API calls
                to the service that will be set when using certain 3rd party
                authentication flows. Audience is typically a resource identifier.
                If not set, the host value will be used as a default.
        """

        # Save the scopes.
        self._scopes = scopes
        if not hasattr(self, "_ignore_credentials"):
            self._ignore_credentials: bool = False

        # If no credentials are provided, then determine the appropriate
        # defaults.
        if credentials and credentials_file:
            raise core_exceptions.DuplicateCredentialArgs(
                "'credentials_file' and 'credentials' are mutually exclusive"
            )

        if credentials_file is not None:
            credentials, _ = google.auth.load_credentials_from_file(
                credentials_file,
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
        elif credentials is None and not self._ignore_credentials:
            credentials, _ = google.auth.default(
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
            # Don't apply audience if the credentials file passed from user.
            if hasattr(credentials, "with_gdch_audience"):
                credentials = credentials.with_gdch_audience(
                    api_audience if api_audience else host
                )

        # If the credentials are service account credentials, then always try to use self signed JWT.
        if (
            always_use_jwt_access
            and isinstance(credentials, service_account.Credentials)
            and hasattr(service_account.Credentials, "with_always_use_jwt_access")
        ):
            credentials = credentials.with_always_use_jwt_access(True)

        # Save the credentials.
        self._credentials = credentials

        # Save the hostname. Default to port 443 (HTTPS) if none is specified.
        if ":" not in host:
            host += ":443"
        self._host = host

        self._wrapped_methods: Dict[Callable, Callable] = {}

    @property
    def host(self):
        return self._host

    def _prep_wrapped_messages(self, client_info):
        # Precompute the wrapped methods.
        self._wrapped_methods = {
            self.create_session: gapic_v1.method.wrap_method(
                self.create_session,
                default_timeout=None,
                client_info=client_info,
            ),
            self.get_session: gapic_v1.method.wrap_method(
                self.get_session,
                default_timeout=None,
                client_info=client_info,
            ),
            self.list_sessions: gapic_v1.method.wrap_method(
                self.list_sessions,
                default_timeout=None,
                client_info=client_info,
            ),
            self.terminate_session: gapic_v1.method.wrap_method(
                self.terminate_session,
                default_timeout=None,
                client_info=client_info,
            ),
            self.delete_session: gapic_v1.method.wrap_method(
                self.delete_session,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_applications: gapic_v1.method.wrap_method(
                self.search_session_spark_applications,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application: gapic_v1.method.wrap_method(
                self.access_session_spark_application,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_jobs: gapic_v1.method.wrap_method(
                self.search_session_spark_application_jobs,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_job: gapic_v1.method.wrap_method(
                self.access_session_spark_application_job,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_stages: gapic_v1.method.wrap_method(
                self.search_session_spark_application_stages,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_stage_attempts: gapic_v1.method.wrap_method(
                self.search_session_spark_application_stage_attempts,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_stage_attempt: gapic_v1.method.wrap_method(
                self.access_session_spark_application_stage_attempt,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_stage_attempt_tasks: gapic_v1.method.wrap_method(
                self.search_session_spark_application_stage_attempt_tasks,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_executors: gapic_v1.method.wrap_method(
                self.search_session_spark_application_executors,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_executor_stage_summary: gapic_v1.method.wrap_method(
                self.search_session_spark_application_executor_stage_summary,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_sql_queries: gapic_v1.method.wrap_method(
                self.search_session_spark_application_sql_queries,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_sql_query: gapic_v1.method.wrap_method(
                self.access_session_spark_application_sql_query,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_sql_spark_plan_graph: gapic_v1.method.wrap_method(
                self.access_session_spark_application_sql_spark_plan_graph,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_stage_rdd_operation_graph: gapic_v1.method.wrap_method(
                self.access_session_spark_application_stage_rdd_operation_graph,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_environment_info: gapic_v1.method.wrap_method(
                self.access_session_spark_application_environment_info,
                default_timeout=None,
                client_info=client_info,
            ),
            self.summarize_session_spark_application_jobs: gapic_v1.method.wrap_method(
                self.summarize_session_spark_application_jobs,
                default_timeout=None,
                client_info=client_info,
            ),
            self.summarize_session_spark_application_stages: gapic_v1.method.wrap_method(
                self.summarize_session_spark_application_stages,
                default_timeout=None,
                client_info=client_info,
            ),
            self.summarize_session_spark_application_stage_attempt_tasks: gapic_v1.method.wrap_method(
                self.summarize_session_spark_application_stage_attempt_tasks,
                default_timeout=None,
                client_info=client_info,
            ),
            self.summarize_session_spark_application_executors: gapic_v1.method.wrap_method(
                self.summarize_session_spark_application_executors,
                default_timeout=None,
                client_info=client_info,
            ),
            self.search_session_spark_application_native_sql_queries: gapic_v1.method.wrap_method(
                self.search_session_spark_application_native_sql_queries,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_native_sql_query: gapic_v1.method.wrap_method(
                self.access_session_spark_application_native_sql_query,
                default_timeout=None,
                client_info=client_info,
            ),
            self.access_session_spark_application_native_build_info: gapic_v1.method.wrap_method(
                self.access_session_spark_application_native_build_info,
                default_timeout=None,
                client_info=client_info,
            ),
            self.get_iam_policy: gapic_v1.method.wrap_method(
                self.get_iam_policy,
                default_timeout=None,
                client_info=client_info,
            ),
            self.set_iam_policy: gapic_v1.method.wrap_method(
                self.set_iam_policy,
                default_timeout=None,
                client_info=client_info,
            ),
            self.test_iam_permissions: gapic_v1.method.wrap_method(
                self.test_iam_permissions,
                default_timeout=None,
                client_info=client_info,
            ),
            self.cancel_operation: gapic_v1.method.wrap_method(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
            ),
            self.delete_operation: gapic_v1.method.wrap_method(
                self.delete_operation,
                default_timeout=None,
                client_info=client_info,
            ),
            self.get_operation: gapic_v1.method.wrap_method(
                self.get_operation,
                default_timeout=None,
                client_info=client_info,
            ),
            self.list_operations: gapic_v1.method.wrap_method(
                self.list_operations,
                default_timeout=None,
                client_info=client_info,
            ),
        }

    def close(self):
        """Closes resources associated with the transport.

        .. warning::
             Only call this method if the transport is NOT shared
             with other clients - this may cause errors in other clients!
        """
        raise NotImplementedError()

    @property
    def operations_client(self):
        """Return the client designed to process long-running operations."""
        raise NotImplementedError()

    @property
    def create_session(
        self,
    ) -> Callable[
        [sessions.CreateSessionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_session(
        self,
    ) -> Callable[
        [sessions.GetSessionRequest],
        Union[sessions.Session, Awaitable[sessions.Session]],
    ]:
        raise NotImplementedError()

    @property
    def list_sessions(
        self,
    ) -> Callable[
        [sessions.ListSessionsRequest],
        Union[sessions.ListSessionsResponse, Awaitable[sessions.ListSessionsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def terminate_session(
        self,
    ) -> Callable[
        [sessions.TerminateSessionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_session(
        self,
    ) -> Callable[
        [sessions.DeleteSessionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_applications(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationsRequest],
        Union[
            sessions.SearchSessionSparkApplicationsResponse,
            Awaitable[sessions.SearchSessionSparkApplicationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationRequest],
        Union[
            sessions.AccessSessionSparkApplicationResponse,
            Awaitable[sessions.AccessSessionSparkApplicationResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_jobs(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationJobsRequest],
        Union[
            sessions.SearchSessionSparkApplicationJobsResponse,
            Awaitable[sessions.SearchSessionSparkApplicationJobsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_job(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationJobRequest],
        Union[
            sessions.AccessSessionSparkApplicationJobResponse,
            Awaitable[sessions.AccessSessionSparkApplicationJobResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_stages(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStagesRequest],
        Union[
            sessions.SearchSessionSparkApplicationStagesResponse,
            Awaitable[sessions.SearchSessionSparkApplicationStagesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_stage_attempts(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStageAttemptsRequest],
        Union[
            sessions.SearchSessionSparkApplicationStageAttemptsResponse,
            Awaitable[sessions.SearchSessionSparkApplicationStageAttemptsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_stage_attempt(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationStageAttemptRequest],
        Union[
            sessions.AccessSessionSparkApplicationStageAttemptResponse,
            Awaitable[sessions.AccessSessionSparkApplicationStageAttemptResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStageAttemptTasksRequest],
        Union[
            sessions.SearchSessionSparkApplicationStageAttemptTasksResponse,
            Awaitable[sessions.SearchSessionSparkApplicationStageAttemptTasksResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_executors(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationExecutorsRequest],
        Union[
            sessions.SearchSessionSparkApplicationExecutorsResponse,
            Awaitable[sessions.SearchSessionSparkApplicationExecutorsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_executor_stage_summary(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest],
        Union[
            sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse,
            Awaitable[
                sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_sql_queries(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationSqlQueriesRequest],
        Union[
            sessions.SearchSessionSparkApplicationSqlQueriesResponse,
            Awaitable[sessions.SearchSessionSparkApplicationSqlQueriesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_sql_query(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationSqlQueryRequest],
        Union[
            sessions.AccessSessionSparkApplicationSqlQueryResponse,
            Awaitable[sessions.AccessSessionSparkApplicationSqlQueryResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_sql_spark_plan_graph(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest],
        Union[
            sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse,
            Awaitable[sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_stage_rdd_operation_graph(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest],
        Union[
            sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse,
            Awaitable[
                sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_environment_info(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationEnvironmentInfoRequest],
        Union[
            sessions.AccessSessionSparkApplicationEnvironmentInfoResponse,
            Awaitable[sessions.AccessSessionSparkApplicationEnvironmentInfoResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def summarize_session_spark_application_jobs(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationJobsRequest],
        Union[
            sessions.SummarizeSessionSparkApplicationJobsResponse,
            Awaitable[sessions.SummarizeSessionSparkApplicationJobsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def summarize_session_spark_application_stages(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationStagesRequest],
        Union[
            sessions.SummarizeSessionSparkApplicationStagesResponse,
            Awaitable[sessions.SummarizeSessionSparkApplicationStagesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def summarize_session_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest],
        Union[
            sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse,
            Awaitable[
                sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse
            ],
        ],
    ]:
        raise NotImplementedError()

    @property
    def summarize_session_spark_application_executors(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationExecutorsRequest],
        Union[
            sessions.SummarizeSessionSparkApplicationExecutorsResponse,
            Awaitable[sessions.SummarizeSessionSparkApplicationExecutorsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_session_spark_application_native_sql_queries(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest],
        Union[
            sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse,
            Awaitable[sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_native_sql_query(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationNativeSqlQueryRequest],
        Union[
            sessions.AccessSessionSparkApplicationNativeSqlQueryResponse,
            Awaitable[sessions.AccessSessionSparkApplicationNativeSqlQueryResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def access_session_spark_application_native_build_info(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationNativeBuildInfoRequest],
        Union[
            sessions.AccessSessionSparkApplicationNativeBuildInfoResponse,
            Awaitable[sessions.AccessSessionSparkApplicationNativeBuildInfoResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_operations(
        self,
    ) -> Callable[
        [operations_pb2.ListOperationsRequest],
        Union[
            operations_pb2.ListOperationsResponse,
            Awaitable[operations_pb2.ListOperationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_operation(
        self,
    ) -> Callable[
        [operations_pb2.GetOperationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def cancel_operation(
        self,
    ) -> Callable[
        [operations_pb2.CancelOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def delete_operation(
        self,
    ) -> Callable[
        [operations_pb2.DeleteOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def set_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.SetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def get_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.GetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def test_iam_permissions(
        self,
    ) -> Callable[
        [iam_policy_pb2.TestIamPermissionsRequest],
        Union[
            iam_policy_pb2.TestIamPermissionsResponse,
            Awaitable[iam_policy_pb2.TestIamPermissionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("SessionControllerTransport",)
