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
import dataclasses
import json  # type: ignore
import logging
import warnings
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import google.protobuf
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, operations_v1, rest_helpers, rest_streaming
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.transport.requests import AuthorizedSession  # type: ignore
from google.iam.v1 import (
    iam_policy_pb2,  # type: ignore
    policy_pb2,  # type: ignore
)
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf import json_format
from requests import __version__ as requests_version

from google.cloud.dataproc_v1._compat import trace_http_request, transcode_request
from google.cloud.dataproc_v1.types import sessions

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseSessionControllerRestTransport

try:
    OptionalRetry = Union[retries.Retry, gapic_v1.method._MethodDefault, None]
except AttributeError:  # pragma: NO COVER
    OptionalRetry = Union[retries.Retry, object, None]  # type: ignore

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = logging.getLogger(__name__)

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=BASE_DEFAULT_CLIENT_INFO.gapic_version,
    grpc_version=None,
    rest_version=f"requests@{requests_version}",
)

DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class SessionControllerRestInterceptor:
    """Interceptor for SessionController.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the SessionControllerRestTransport.

    .. code-block:: python
        class MyCustomSessionControllerInterceptor(SessionControllerRestInterceptor):
            def pre_access_session_spark_application(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_environment_info(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_environment_info(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_job(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_job(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_native_build_info(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_native_build_info(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_native_sql_query(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_native_sql_query(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_sql_query(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_sql_query(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_sql_spark_plan_graph(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_sql_spark_plan_graph(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_stage_attempt(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_stage_attempt(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_session_spark_application_stage_rdd_operation_graph(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_session_spark_application_stage_rdd_operation_graph(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_session(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_session(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_delete_session(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_delete_session(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_session(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_session(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_sessions(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_sessions(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_executors(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_executors(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_executor_stage_summary(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_executor_stage_summary(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_jobs(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_jobs(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_native_sql_queries(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_native_sql_queries(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_applications(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_applications(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_sql_queries(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_sql_queries(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_stage_attempts(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_stage_attempts(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_stage_attempt_tasks(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_stage_attempt_tasks(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_session_spark_application_stages(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_session_spark_application_stages(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_session_spark_application_executors(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_session_spark_application_executors(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_session_spark_application_jobs(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_session_spark_application_jobs(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_session_spark_application_stage_attempt_tasks(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_session_spark_application_stage_attempt_tasks(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_session_spark_application_stages(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_session_spark_application_stages(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_terminate_session(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_terminate_session(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = SessionControllerRestTransport(interceptor=MyCustomSessionControllerInterceptor())
        client = SessionControllerClient(transport=transport)


    """

    def pre_access_session_spark_application(
        self,
        request: sessions.AccessSessionSparkApplicationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application(
        self, response: sessions.AccessSessionSparkApplicationResponse
    ) -> sessions.AccessSessionSparkApplicationResponse:
        """Post-rpc interceptor for access_session_spark_application

        DEPRECATED. Please use the `post_access_session_spark_application_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application` interceptor runs
        before the `post_access_session_spark_application_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_with_metadata` interceptor runs after the
        `post_access_session_spark_application` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application` will be passed to
        `post_access_session_spark_application_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_environment_info(
        self,
        request: sessions.AccessSessionSparkApplicationEnvironmentInfoRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationEnvironmentInfoRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_environment_info

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_environment_info(
        self, response: sessions.AccessSessionSparkApplicationEnvironmentInfoResponse
    ) -> sessions.AccessSessionSparkApplicationEnvironmentInfoResponse:
        """Post-rpc interceptor for access_session_spark_application_environment_info

        DEPRECATED. Please use the `post_access_session_spark_application_environment_info_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_environment_info` interceptor runs
        before the `post_access_session_spark_application_environment_info_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_environment_info_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationEnvironmentInfoResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationEnvironmentInfoResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_environment_info

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_environment_info_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_environment_info` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_environment_info_with_metadata` interceptor runs after the
        `post_access_session_spark_application_environment_info` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_environment_info` will be passed to
        `post_access_session_spark_application_environment_info_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_job(
        self,
        request: sessions.AccessSessionSparkApplicationJobRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationJobRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_job

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_job(
        self, response: sessions.AccessSessionSparkApplicationJobResponse
    ) -> sessions.AccessSessionSparkApplicationJobResponse:
        """Post-rpc interceptor for access_session_spark_application_job

        DEPRECATED. Please use the `post_access_session_spark_application_job_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_job` interceptor runs
        before the `post_access_session_spark_application_job_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_job_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationJobResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationJobResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_job

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_job_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_job` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_job_with_metadata` interceptor runs after the
        `post_access_session_spark_application_job` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_job` will be passed to
        `post_access_session_spark_application_job_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_native_build_info(
        self,
        request: sessions.AccessSessionSparkApplicationNativeBuildInfoRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationNativeBuildInfoRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_native_build_info

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_native_build_info(
        self, response: sessions.AccessSessionSparkApplicationNativeBuildInfoResponse
    ) -> sessions.AccessSessionSparkApplicationNativeBuildInfoResponse:
        """Post-rpc interceptor for access_session_spark_application_native_build_info

        DEPRECATED. Please use the `post_access_session_spark_application_native_build_info_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_native_build_info` interceptor runs
        before the `post_access_session_spark_application_native_build_info_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_native_build_info_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationNativeBuildInfoResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationNativeBuildInfoResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_native_build_info

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_native_build_info_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_native_build_info` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_native_build_info_with_metadata` interceptor runs after the
        `post_access_session_spark_application_native_build_info` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_native_build_info` will be passed to
        `post_access_session_spark_application_native_build_info_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_native_sql_query(
        self,
        request: sessions.AccessSessionSparkApplicationNativeSqlQueryRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationNativeSqlQueryRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_native_sql_query

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_native_sql_query(
        self, response: sessions.AccessSessionSparkApplicationNativeSqlQueryResponse
    ) -> sessions.AccessSessionSparkApplicationNativeSqlQueryResponse:
        """Post-rpc interceptor for access_session_spark_application_native_sql_query

        DEPRECATED. Please use the `post_access_session_spark_application_native_sql_query_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_native_sql_query` interceptor runs
        before the `post_access_session_spark_application_native_sql_query_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_native_sql_query_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationNativeSqlQueryResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationNativeSqlQueryResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_native_sql_query

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_native_sql_query_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_native_sql_query` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_native_sql_query_with_metadata` interceptor runs after the
        `post_access_session_spark_application_native_sql_query` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_native_sql_query` will be passed to
        `post_access_session_spark_application_native_sql_query_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_sql_query(
        self,
        request: sessions.AccessSessionSparkApplicationSqlQueryRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationSqlQueryRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_sql_query

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_sql_query(
        self, response: sessions.AccessSessionSparkApplicationSqlQueryResponse
    ) -> sessions.AccessSessionSparkApplicationSqlQueryResponse:
        """Post-rpc interceptor for access_session_spark_application_sql_query

        DEPRECATED. Please use the `post_access_session_spark_application_sql_query_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_sql_query` interceptor runs
        before the `post_access_session_spark_application_sql_query_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_sql_query_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationSqlQueryResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationSqlQueryResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_sql_query

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_sql_query_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_sql_query` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_sql_query_with_metadata` interceptor runs after the
        `post_access_session_spark_application_sql_query` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_sql_query` will be passed to
        `post_access_session_spark_application_sql_query_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_sql_spark_plan_graph(
        self,
        request: sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_sql_spark_plan_graph

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_sql_spark_plan_graph(
        self, response: sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse
    ) -> sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse:
        """Post-rpc interceptor for access_session_spark_application_sql_spark_plan_graph

        DEPRECATED. Please use the `post_access_session_spark_application_sql_spark_plan_graph_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_sql_spark_plan_graph` interceptor runs
        before the `post_access_session_spark_application_sql_spark_plan_graph_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_sql_spark_plan_graph_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_sql_spark_plan_graph

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_sql_spark_plan_graph_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_sql_spark_plan_graph` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_sql_spark_plan_graph_with_metadata` interceptor runs after the
        `post_access_session_spark_application_sql_spark_plan_graph` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_sql_spark_plan_graph` will be passed to
        `post_access_session_spark_application_sql_spark_plan_graph_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_stage_attempt(
        self,
        request: sessions.AccessSessionSparkApplicationStageAttemptRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationStageAttemptRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_stage_attempt

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_stage_attempt(
        self, response: sessions.AccessSessionSparkApplicationStageAttemptResponse
    ) -> sessions.AccessSessionSparkApplicationStageAttemptResponse:
        """Post-rpc interceptor for access_session_spark_application_stage_attempt

        DEPRECATED. Please use the `post_access_session_spark_application_stage_attempt_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_stage_attempt` interceptor runs
        before the `post_access_session_spark_application_stage_attempt_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_stage_attempt_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationStageAttemptResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationStageAttemptResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_stage_attempt

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_stage_attempt_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_stage_attempt` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_stage_attempt_with_metadata` interceptor runs after the
        `post_access_session_spark_application_stage_attempt` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_stage_attempt` will be passed to
        `post_access_session_spark_application_stage_attempt_with_metadata`.
        """
        return response, metadata

    def pre_access_session_spark_application_stage_rdd_operation_graph(
        self,
        request: sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_session_spark_application_stage_rdd_operation_graph

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_access_session_spark_application_stage_rdd_operation_graph(
        self,
        response: sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse,
    ) -> sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse:
        """Post-rpc interceptor for access_session_spark_application_stage_rdd_operation_graph

        DEPRECATED. Please use the `post_access_session_spark_application_stage_rdd_operation_graph_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_access_session_spark_application_stage_rdd_operation_graph` interceptor runs
        before the `post_access_session_spark_application_stage_rdd_operation_graph_with_metadata` interceptor.
        """
        return response

    def post_access_session_spark_application_stage_rdd_operation_graph_with_metadata(
        self,
        response: sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_session_spark_application_stage_rdd_operation_graph

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_access_session_spark_application_stage_rdd_operation_graph_with_metadata`
        interceptor in new development instead of the `post_access_session_spark_application_stage_rdd_operation_graph` interceptor.
        When both interceptors are used, this `post_access_session_spark_application_stage_rdd_operation_graph_with_metadata` interceptor runs after the
        `post_access_session_spark_application_stage_rdd_operation_graph` interceptor. The (possibly modified) response returned by
        `post_access_session_spark_application_stage_rdd_operation_graph` will be passed to
        `post_access_session_spark_application_stage_rdd_operation_graph_with_metadata`.
        """
        return response, metadata

    def pre_create_session(
        self,
        request: sessions.CreateSessionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[sessions.CreateSessionRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for create_session

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_create_session(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for create_session

        DEPRECATED. Please use the `post_create_session_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_create_session` interceptor runs
        before the `post_create_session_with_metadata` interceptor.
        """
        return response

    def post_create_session_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for create_session

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_create_session_with_metadata`
        interceptor in new development instead of the `post_create_session` interceptor.
        When both interceptors are used, this `post_create_session_with_metadata` interceptor runs after the
        `post_create_session` interceptor. The (possibly modified) response returned by
        `post_create_session` will be passed to
        `post_create_session_with_metadata`.
        """
        return response, metadata

    def pre_delete_session(
        self,
        request: sessions.DeleteSessionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[sessions.DeleteSessionRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for delete_session

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_delete_session(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for delete_session

        DEPRECATED. Please use the `post_delete_session_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_delete_session` interceptor runs
        before the `post_delete_session_with_metadata` interceptor.
        """
        return response

    def post_delete_session_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for delete_session

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_delete_session_with_metadata`
        interceptor in new development instead of the `post_delete_session` interceptor.
        When both interceptors are used, this `post_delete_session_with_metadata` interceptor runs after the
        `post_delete_session` interceptor. The (possibly modified) response returned by
        `post_delete_session` will be passed to
        `post_delete_session_with_metadata`.
        """
        return response, metadata

    def pre_get_session(
        self,
        request: sessions.GetSessionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[sessions.GetSessionRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for get_session

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_get_session(self, response: sessions.Session) -> sessions.Session:
        """Post-rpc interceptor for get_session

        DEPRECATED. Please use the `post_get_session_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_get_session` interceptor runs
        before the `post_get_session_with_metadata` interceptor.
        """
        return response

    def post_get_session_with_metadata(
        self,
        response: sessions.Session,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[sessions.Session, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_session

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_get_session_with_metadata`
        interceptor in new development instead of the `post_get_session` interceptor.
        When both interceptors are used, this `post_get_session_with_metadata` interceptor runs after the
        `post_get_session` interceptor. The (possibly modified) response returned by
        `post_get_session` will be passed to
        `post_get_session_with_metadata`.
        """
        return response, metadata

    def pre_list_sessions(
        self,
        request: sessions.ListSessionsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[sessions.ListSessionsRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for list_sessions

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_list_sessions(
        self, response: sessions.ListSessionsResponse
    ) -> sessions.ListSessionsResponse:
        """Post-rpc interceptor for list_sessions

        DEPRECATED. Please use the `post_list_sessions_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_list_sessions` interceptor runs
        before the `post_list_sessions_with_metadata` interceptor.
        """
        return response

    def post_list_sessions_with_metadata(
        self,
        response: sessions.ListSessionsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[sessions.ListSessionsResponse, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for list_sessions

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_list_sessions_with_metadata`
        interceptor in new development instead of the `post_list_sessions` interceptor.
        When both interceptors are used, this `post_list_sessions_with_metadata` interceptor runs after the
        `post_list_sessions` interceptor. The (possibly modified) response returned by
        `post_list_sessions` will be passed to
        `post_list_sessions_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_executors(
        self,
        request: sessions.SearchSessionSparkApplicationExecutorsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationExecutorsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_executors

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_executors(
        self, response: sessions.SearchSessionSparkApplicationExecutorsResponse
    ) -> sessions.SearchSessionSparkApplicationExecutorsResponse:
        """Post-rpc interceptor for search_session_spark_application_executors

        DEPRECATED. Please use the `post_search_session_spark_application_executors_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_executors` interceptor runs
        before the `post_search_session_spark_application_executors_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_executors_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationExecutorsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationExecutorsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_executors

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_executors_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_executors` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_executors_with_metadata` interceptor runs after the
        `post_search_session_spark_application_executors` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_executors` will be passed to
        `post_search_session_spark_application_executors_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_executor_stage_summary(
        self,
        request: sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_executor_stage_summary

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_executor_stage_summary(
        self,
        response: sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse,
    ) -> sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse:
        """Post-rpc interceptor for search_session_spark_application_executor_stage_summary

        DEPRECATED. Please use the `post_search_session_spark_application_executor_stage_summary_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_executor_stage_summary` interceptor runs
        before the `post_search_session_spark_application_executor_stage_summary_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_executor_stage_summary_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_executor_stage_summary

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_executor_stage_summary_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_executor_stage_summary` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_executor_stage_summary_with_metadata` interceptor runs after the
        `post_search_session_spark_application_executor_stage_summary` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_executor_stage_summary` will be passed to
        `post_search_session_spark_application_executor_stage_summary_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_jobs(
        self,
        request: sessions.SearchSessionSparkApplicationJobsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationJobsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_jobs

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_jobs(
        self, response: sessions.SearchSessionSparkApplicationJobsResponse
    ) -> sessions.SearchSessionSparkApplicationJobsResponse:
        """Post-rpc interceptor for search_session_spark_application_jobs

        DEPRECATED. Please use the `post_search_session_spark_application_jobs_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_jobs` interceptor runs
        before the `post_search_session_spark_application_jobs_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_jobs_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationJobsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationJobsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_jobs

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_jobs_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_jobs` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_jobs_with_metadata` interceptor runs after the
        `post_search_session_spark_application_jobs` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_jobs` will be passed to
        `post_search_session_spark_application_jobs_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_native_sql_queries(
        self,
        request: sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_native_sql_queries

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_native_sql_queries(
        self, response: sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse
    ) -> sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse:
        """Post-rpc interceptor for search_session_spark_application_native_sql_queries

        DEPRECATED. Please use the `post_search_session_spark_application_native_sql_queries_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_native_sql_queries` interceptor runs
        before the `post_search_session_spark_application_native_sql_queries_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_native_sql_queries_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_native_sql_queries

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_native_sql_queries_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_native_sql_queries` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_native_sql_queries_with_metadata` interceptor runs after the
        `post_search_session_spark_application_native_sql_queries` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_native_sql_queries` will be passed to
        `post_search_session_spark_application_native_sql_queries_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_applications(
        self,
        request: sessions.SearchSessionSparkApplicationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_applications

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_applications(
        self, response: sessions.SearchSessionSparkApplicationsResponse
    ) -> sessions.SearchSessionSparkApplicationsResponse:
        """Post-rpc interceptor for search_session_spark_applications

        DEPRECATED. Please use the `post_search_session_spark_applications_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_applications` interceptor runs
        before the `post_search_session_spark_applications_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_applications_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_applications

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_applications_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_applications` interceptor.
        When both interceptors are used, this `post_search_session_spark_applications_with_metadata` interceptor runs after the
        `post_search_session_spark_applications` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_applications` will be passed to
        `post_search_session_spark_applications_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_sql_queries(
        self,
        request: sessions.SearchSessionSparkApplicationSqlQueriesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationSqlQueriesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_sql_queries

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_sql_queries(
        self, response: sessions.SearchSessionSparkApplicationSqlQueriesResponse
    ) -> sessions.SearchSessionSparkApplicationSqlQueriesResponse:
        """Post-rpc interceptor for search_session_spark_application_sql_queries

        DEPRECATED. Please use the `post_search_session_spark_application_sql_queries_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_sql_queries` interceptor runs
        before the `post_search_session_spark_application_sql_queries_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_sql_queries_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationSqlQueriesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationSqlQueriesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_sql_queries

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_sql_queries_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_sql_queries` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_sql_queries_with_metadata` interceptor runs after the
        `post_search_session_spark_application_sql_queries` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_sql_queries` will be passed to
        `post_search_session_spark_application_sql_queries_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_stage_attempts(
        self,
        request: sessions.SearchSessionSparkApplicationStageAttemptsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationStageAttemptsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_stage_attempts

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_stage_attempts(
        self, response: sessions.SearchSessionSparkApplicationStageAttemptsResponse
    ) -> sessions.SearchSessionSparkApplicationStageAttemptsResponse:
        """Post-rpc interceptor for search_session_spark_application_stage_attempts

        DEPRECATED. Please use the `post_search_session_spark_application_stage_attempts_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_stage_attempts` interceptor runs
        before the `post_search_session_spark_application_stage_attempts_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_stage_attempts_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationStageAttemptsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationStageAttemptsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_stage_attempts

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_stage_attempts_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_stage_attempts` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_stage_attempts_with_metadata` interceptor runs after the
        `post_search_session_spark_application_stage_attempts` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_stage_attempts` will be passed to
        `post_search_session_spark_application_stage_attempts_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_stage_attempt_tasks(
        self,
        request: sessions.SearchSessionSparkApplicationStageAttemptTasksRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationStageAttemptTasksRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_stage_attempt_tasks

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_stage_attempt_tasks(
        self, response: sessions.SearchSessionSparkApplicationStageAttemptTasksResponse
    ) -> sessions.SearchSessionSparkApplicationStageAttemptTasksResponse:
        """Post-rpc interceptor for search_session_spark_application_stage_attempt_tasks

        DEPRECATED. Please use the `post_search_session_spark_application_stage_attempt_tasks_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_stage_attempt_tasks` interceptor runs
        before the `post_search_session_spark_application_stage_attempt_tasks_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_stage_attempt_tasks_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationStageAttemptTasksResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationStageAttemptTasksResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_stage_attempt_tasks

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_stage_attempt_tasks_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_stage_attempt_tasks` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_stage_attempt_tasks_with_metadata` interceptor runs after the
        `post_search_session_spark_application_stage_attempt_tasks` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_stage_attempt_tasks` will be passed to
        `post_search_session_spark_application_stage_attempt_tasks_with_metadata`.
        """
        return response, metadata

    def pre_search_session_spark_application_stages(
        self,
        request: sessions.SearchSessionSparkApplicationStagesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationStagesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_session_spark_application_stages

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_search_session_spark_application_stages(
        self, response: sessions.SearchSessionSparkApplicationStagesResponse
    ) -> sessions.SearchSessionSparkApplicationStagesResponse:
        """Post-rpc interceptor for search_session_spark_application_stages

        DEPRECATED. Please use the `post_search_session_spark_application_stages_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_search_session_spark_application_stages` interceptor runs
        before the `post_search_session_spark_application_stages_with_metadata` interceptor.
        """
        return response

    def post_search_session_spark_application_stages_with_metadata(
        self,
        response: sessions.SearchSessionSparkApplicationStagesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SearchSessionSparkApplicationStagesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_session_spark_application_stages

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_search_session_spark_application_stages_with_metadata`
        interceptor in new development instead of the `post_search_session_spark_application_stages` interceptor.
        When both interceptors are used, this `post_search_session_spark_application_stages_with_metadata` interceptor runs after the
        `post_search_session_spark_application_stages` interceptor. The (possibly modified) response returned by
        `post_search_session_spark_application_stages` will be passed to
        `post_search_session_spark_application_stages_with_metadata`.
        """
        return response, metadata

    def pre_summarize_session_spark_application_executors(
        self,
        request: sessions.SummarizeSessionSparkApplicationExecutorsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationExecutorsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_session_spark_application_executors

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_summarize_session_spark_application_executors(
        self, response: sessions.SummarizeSessionSparkApplicationExecutorsResponse
    ) -> sessions.SummarizeSessionSparkApplicationExecutorsResponse:
        """Post-rpc interceptor for summarize_session_spark_application_executors

        DEPRECATED. Please use the `post_summarize_session_spark_application_executors_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_summarize_session_spark_application_executors` interceptor runs
        before the `post_summarize_session_spark_application_executors_with_metadata` interceptor.
        """
        return response

    def post_summarize_session_spark_application_executors_with_metadata(
        self,
        response: sessions.SummarizeSessionSparkApplicationExecutorsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationExecutorsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_session_spark_application_executors

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_summarize_session_spark_application_executors_with_metadata`
        interceptor in new development instead of the `post_summarize_session_spark_application_executors` interceptor.
        When both interceptors are used, this `post_summarize_session_spark_application_executors_with_metadata` interceptor runs after the
        `post_summarize_session_spark_application_executors` interceptor. The (possibly modified) response returned by
        `post_summarize_session_spark_application_executors` will be passed to
        `post_summarize_session_spark_application_executors_with_metadata`.
        """
        return response, metadata

    def pre_summarize_session_spark_application_jobs(
        self,
        request: sessions.SummarizeSessionSparkApplicationJobsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationJobsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_session_spark_application_jobs

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_summarize_session_spark_application_jobs(
        self, response: sessions.SummarizeSessionSparkApplicationJobsResponse
    ) -> sessions.SummarizeSessionSparkApplicationJobsResponse:
        """Post-rpc interceptor for summarize_session_spark_application_jobs

        DEPRECATED. Please use the `post_summarize_session_spark_application_jobs_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_summarize_session_spark_application_jobs` interceptor runs
        before the `post_summarize_session_spark_application_jobs_with_metadata` interceptor.
        """
        return response

    def post_summarize_session_spark_application_jobs_with_metadata(
        self,
        response: sessions.SummarizeSessionSparkApplicationJobsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationJobsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_session_spark_application_jobs

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_summarize_session_spark_application_jobs_with_metadata`
        interceptor in new development instead of the `post_summarize_session_spark_application_jobs` interceptor.
        When both interceptors are used, this `post_summarize_session_spark_application_jobs_with_metadata` interceptor runs after the
        `post_summarize_session_spark_application_jobs` interceptor. The (possibly modified) response returned by
        `post_summarize_session_spark_application_jobs` will be passed to
        `post_summarize_session_spark_application_jobs_with_metadata`.
        """
        return response, metadata

    def pre_summarize_session_spark_application_stage_attempt_tasks(
        self,
        request: sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_session_spark_application_stage_attempt_tasks

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_summarize_session_spark_application_stage_attempt_tasks(
        self,
        response: sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse,
    ) -> sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse:
        """Post-rpc interceptor for summarize_session_spark_application_stage_attempt_tasks

        DEPRECATED. Please use the `post_summarize_session_spark_application_stage_attempt_tasks_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_summarize_session_spark_application_stage_attempt_tasks` interceptor runs
        before the `post_summarize_session_spark_application_stage_attempt_tasks_with_metadata` interceptor.
        """
        return response

    def post_summarize_session_spark_application_stage_attempt_tasks_with_metadata(
        self,
        response: sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_session_spark_application_stage_attempt_tasks

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_summarize_session_spark_application_stage_attempt_tasks_with_metadata`
        interceptor in new development instead of the `post_summarize_session_spark_application_stage_attempt_tasks` interceptor.
        When both interceptors are used, this `post_summarize_session_spark_application_stage_attempt_tasks_with_metadata` interceptor runs after the
        `post_summarize_session_spark_application_stage_attempt_tasks` interceptor. The (possibly modified) response returned by
        `post_summarize_session_spark_application_stage_attempt_tasks` will be passed to
        `post_summarize_session_spark_application_stage_attempt_tasks_with_metadata`.
        """
        return response, metadata

    def pre_summarize_session_spark_application_stages(
        self,
        request: sessions.SummarizeSessionSparkApplicationStagesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationStagesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_session_spark_application_stages

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_summarize_session_spark_application_stages(
        self, response: sessions.SummarizeSessionSparkApplicationStagesResponse
    ) -> sessions.SummarizeSessionSparkApplicationStagesResponse:
        """Post-rpc interceptor for summarize_session_spark_application_stages

        DEPRECATED. Please use the `post_summarize_session_spark_application_stages_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_summarize_session_spark_application_stages` interceptor runs
        before the `post_summarize_session_spark_application_stages_with_metadata` interceptor.
        """
        return response

    def post_summarize_session_spark_application_stages_with_metadata(
        self,
        response: sessions.SummarizeSessionSparkApplicationStagesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.SummarizeSessionSparkApplicationStagesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_session_spark_application_stages

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_summarize_session_spark_application_stages_with_metadata`
        interceptor in new development instead of the `post_summarize_session_spark_application_stages` interceptor.
        When both interceptors are used, this `post_summarize_session_spark_application_stages_with_metadata` interceptor runs after the
        `post_summarize_session_spark_application_stages` interceptor. The (possibly modified) response returned by
        `post_summarize_session_spark_application_stages` will be passed to
        `post_summarize_session_spark_application_stages_with_metadata`.
        """
        return response, metadata

    def pre_terminate_session(
        self,
        request: sessions.TerminateSessionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        sessions.TerminateSessionRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for terminate_session

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_terminate_session(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for terminate_session

        DEPRECATED. Please use the `post_terminate_session_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code. This `post_terminate_session` interceptor runs
        before the `post_terminate_session_with_metadata` interceptor.
        """
        return response

    def post_terminate_session_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for terminate_session

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the SessionController server but before it is returned to user code.

        We recommend only using this `post_terminate_session_with_metadata`
        interceptor in new development instead of the `post_terminate_session` interceptor.
        When both interceptors are used, this `post_terminate_session_with_metadata` interceptor runs after the
        `post_terminate_session` interceptor. The (possibly modified) response returned by
        `post_terminate_session` will be passed to
        `post_terminate_session_with_metadata`.
        """
        return response, metadata

    def pre_get_iam_policy(
        self,
        request: iam_policy_pb2.GetIamPolicyRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        iam_policy_pb2.GetIamPolicyRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_iam_policy

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_get_iam_policy(self, response: policy_pb2.Policy) -> policy_pb2.Policy:
        """Post-rpc interceptor for get_iam_policy

        Override in a subclass to manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code.
        """
        return response

    def pre_set_iam_policy(
        self,
        request: iam_policy_pb2.SetIamPolicyRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        iam_policy_pb2.SetIamPolicyRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for set_iam_policy

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_set_iam_policy(self, response: policy_pb2.Policy) -> policy_pb2.Policy:
        """Post-rpc interceptor for set_iam_policy

        Override in a subclass to manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code.
        """
        return response

    def pre_test_iam_permissions(
        self,
        request: iam_policy_pb2.TestIamPermissionsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        iam_policy_pb2.TestIamPermissionsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for test_iam_permissions

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_test_iam_permissions(
        self, response: iam_policy_pb2.TestIamPermissionsResponse
    ) -> iam_policy_pb2.TestIamPermissionsResponse:
        """Post-rpc interceptor for test_iam_permissions

        Override in a subclass to manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code.
        """
        return response

    def pre_cancel_operation(
        self,
        request: operations_pb2.CancelOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.CancelOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_cancel_operation(self, response: None) -> None:
        """Post-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code.
        """
        return response

    def pre_delete_operation(
        self,
        request: operations_pb2.DeleteOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.DeleteOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for delete_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_delete_operation(self, response: None) -> None:
        """Post-rpc interceptor for delete_operation

        Override in a subclass to manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code.
        """
        return response

    def pre_get_operation(
        self,
        request: operations_pb2.GetOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.GetOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_get_operation(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for get_operation

        Override in a subclass to manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code.
        """
        return response

    def pre_list_operations(
        self,
        request: operations_pb2.ListOperationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.ListOperationsRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for list_operations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the SessionController server.
        """
        return request, metadata

    def post_list_operations(
        self, response: operations_pb2.ListOperationsResponse
    ) -> operations_pb2.ListOperationsResponse:
        """Post-rpc interceptor for list_operations

        Override in a subclass to manipulate the response
        after it is returned by the SessionController server but before
        it is returned to user code.
        """
        return response


@dataclasses.dataclass
class SessionControllerRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: SessionControllerRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class SessionControllerRestTransport(_BaseSessionControllerRestTransport):
    """REST backend synchronous transport for SessionController.

    The ``SessionController`` provides methods to manage interactive
    sessions.

    This class defines the same methods as the primary client, so the
    primary client can load the underlying transport implementation
    and call it.

    It sends JSON representations of protocol buffers over HTTP/1.1
    """

    def __init__(
        self,
        *,
        host: str = "dataproc.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        client_cert_source_for_mtls: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        url_scheme: str = "https",
        interceptor: Optional[SessionControllerRestInterceptor] = None,
        api_audience: Optional[str] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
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
                This argument is ignored if ``channel`` is provided. This argument will be
                removed in the next major version of this library.
            scopes (Optional(Sequence[str])): A list of scopes. This argument is
                ignored if ``channel`` is provided.
            client_cert_source_for_mtls (Callable[[], Tuple[bytes, bytes]]): Client
                certificate to configure mutual TLS HTTP channel. It is ignored
                if ``channel`` is provided.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you are developing
                your own client library.
            always_use_jwt_access (Optional[bool]): Whether self signed JWT should
                be used for service account credentials.
            url_scheme: the protocol scheme for the API endpoint.  Normally
                "https", but for testing or local servers,
                "http" can be specified.
            interceptor (Optional[SessionControllerRestInterceptor]): Interceptor used
                to manipulate requests, request metadata, and responses.
            api_audience (Optional[str]): The intended audience for the API calls
                to the service that will be set when using certain 3rd party
                authentication flows. Audience is typically a resource identifier.
                If not set, the host value will be used as a default.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.
        """
        # Run the base constructor
        # TODO(yon-mg): resolve other ctor params i.e. scopes, quota, etc.
        # TODO: When custom host (api_endpoint) is set, `scopes` must *also* be set on the
        # credentials object
        super().__init__(
            host=host,
            credentials=credentials,
            client_info=client_info,
            always_use_jwt_access=always_use_jwt_access,
            url_scheme=url_scheme,
            api_audience=api_audience,
            client_options=client_options,
            **kwargs,
        )
        self._session = AuthorizedSession(
            self._credentials, default_host=self.DEFAULT_HOST
        )
        self._operations_client: Optional[operations_v1.AbstractOperationsClient] = None
        if client_cert_source_for_mtls:
            self._session.configure_mtls_channel(client_cert_source_for_mtls)
        self._interceptor = interceptor or SessionControllerRestInterceptor()
        self._prep_wrapped_messages(client_info)

    @property
    def operations_client(self) -> operations_v1.AbstractOperationsClient:
        """Create the client designed to process long-running operations.

        This property caches on the instance; repeated calls return the same
        client.
        """
        # Only create a new client if we do not already have one.
        if self._operations_client is None:
            http_options: Dict[str, List[Dict[str, str]]] = {
                "google.longrunning.Operations.CancelOperation": [
                    {
                        "method": "post",
                        "uri": "/v1/{name=projects/*/regions/*/operations/*}:cancel",
                    },
                    {
                        "method": "post",
                        "uri": "/v1/{name=projects/*/locations/*/operations/*}:cancel",
                    },
                ],
                "google.longrunning.Operations.DeleteOperation": [
                    {
                        "method": "delete",
                        "uri": "/v1/{name=projects/*/regions/*/operations/*}",
                    },
                    {
                        "method": "delete",
                        "uri": "/v1/{name=projects/*/locations/*/operations/*}",
                    },
                ],
                "google.longrunning.Operations.GetOperation": [
                    {
                        "method": "get",
                        "uri": "/v1/{name=projects/*/regions/*/operations/*}",
                    },
                    {
                        "method": "get",
                        "uri": "/v1/{name=projects/*/locations/*/operations/*}",
                    },
                ],
                "google.longrunning.Operations.ListOperations": [
                    {
                        "method": "get",
                        "uri": "/v1/{name=projects/*/regions/*/operations}",
                    },
                    {
                        "method": "get",
                        "uri": "/v1/{name=projects/*/locations/*/operations}",
                    },
                ],
            }

            rest_transport = operations_v1.OperationsRestTransport(
                host=self._host,
                # use the credentials which are saved
                credentials=self._credentials,
                scopes=self._scopes,
                http_options=http_options,
                path_prefix="v1",
            )

            self._operations_client = operations_v1.AbstractOperationsClient(
                transport=rest_transport
            )

        # Return the client from cache.
        return self._operations_client

    class _AccessSessionSparkApplication(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplication,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.AccessSessionSparkApplication")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationResponse:
            r"""Call the access session spark
            application method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationRequest):
                        The request object. A request to get the summary of a
                    Spark Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationResponse:
                        A summary of Spark Application
            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplication._get_http_options()
            request, metadata = self._interceptor.pre_access_session_spark_application(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplication,
                    "_BaseAccessSessionSparkApplication__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplication",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplication",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplication._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationResponse()
            pb_resp = sessions.AccessSessionSparkApplicationResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.AccessSessionSparkApplicationResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplication",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationEnvironmentInfo(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationEnvironmentInfo,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationEnvironmentInfo"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationEnvironmentInfoRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationEnvironmentInfoResponse:
            r"""Call the access session spark
            application environment info method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationEnvironmentInfoRequest):
                        The request object. Request to get environment details of
                    a Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationEnvironmentInfoResponse:
                        Environment details of a Spark
                    Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationEnvironmentInfo._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_environment_info(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationEnvironmentInfo,
                    "_BaseAccessSessionSparkApplicationEnvironmentInfo__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationEnvironmentInfo",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationEnvironmentInfo",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationEnvironmentInfo._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationEnvironmentInfoResponse()
            pb_resp = sessions.AccessSessionSparkApplicationEnvironmentInfoResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application_environment_info(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_environment_info_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.AccessSessionSparkApplicationEnvironmentInfoResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_environment_info",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationEnvironmentInfo",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationJob(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationJob,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationJob"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationJobRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationJobResponse:
            r"""Call the access session spark
            application job method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationJobRequest):
                        The request object. A request to get details of a
                    particular job associated with a Spark
                    Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationJobResponse:
                        Details of a particular job
                    associated with Spark Application

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationJob._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_job(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationJob,
                    "_BaseAccessSessionSparkApplicationJob__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationJob",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationJob",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationJob._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationJobResponse()
            pb_resp = sessions.AccessSessionSparkApplicationJobResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application_job(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_job_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.AccessSessionSparkApplicationJobResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_job",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationJob",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationNativeBuildInfo(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationNativeBuildInfo,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationNativeBuildInfo"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationNativeBuildInfoRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationNativeBuildInfoResponse:
            r"""Call the access session spark
            application native build info method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationNativeBuildInfoRequest):
                        The request object. Request to get a specific native
                    build information for a Spark
                    Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationNativeBuildInfoResponse:
                        Details of a native build info for a
                    Spark Application

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationNativeBuildInfo._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_native_build_info(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationNativeBuildInfo,
                    "_BaseAccessSessionSparkApplicationNativeBuildInfo__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationNativeBuildInfo",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationNativeBuildInfo",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationNativeBuildInfo._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationNativeBuildInfoResponse()
            pb_resp = sessions.AccessSessionSparkApplicationNativeBuildInfoResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application_native_build_info(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_native_build_info_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.AccessSessionSparkApplicationNativeBuildInfoResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_native_build_info",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationNativeBuildInfo",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationNativeSqlQuery(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationNativeSqlQuery,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationNativeSqlQuery"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationNativeSqlQueryRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationNativeSqlQueryResponse:
            r"""Call the access session spark
            application native sql query method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationNativeSqlQueryRequest):
                        The request object. Request to get a specific native
                    query for a Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationNativeSqlQueryResponse:
                        Details of a native query for a Spark
                    Application

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationNativeSqlQuery._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_native_sql_query(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationNativeSqlQuery,
                    "_BaseAccessSessionSparkApplicationNativeSqlQuery__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationNativeSqlQuery",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationNativeSqlQuery",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationNativeSqlQuery._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationNativeSqlQueryResponse()
            pb_resp = sessions.AccessSessionSparkApplicationNativeSqlQueryResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application_native_sql_query(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_native_sql_query_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.AccessSessionSparkApplicationNativeSqlQueryResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_native_sql_query",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationNativeSqlQuery",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationSqlQuery(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationSqlQuery,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationSqlQuery"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationSqlQueryRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationSqlQueryResponse:
            r"""Call the access session spark
            application sql query method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationSqlQueryRequest):
                        The request object. Request to get a specific query for a
                    Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationSqlQueryResponse:
                        Details of a query for a Spark
                    Application

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationSqlQuery._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_sql_query(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationSqlQuery,
                    "_BaseAccessSessionSparkApplicationSqlQuery__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationSqlQuery",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationSqlQuery",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationSqlQuery._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationSqlQueryResponse()
            pb_resp = sessions.AccessSessionSparkApplicationSqlQueryResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application_sql_query(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_sql_query_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.AccessSessionSparkApplicationSqlQueryResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_sql_query",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationSqlQuery",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationSqlSparkPlanGraph(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationSqlSparkPlanGraph,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationSqlSparkPlanGraph"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse:
            r"""Call the access session spark
            application sql spark plan graph method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest):
                        The request object. Request SparkPlanGraph for an
                    execution
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse:
                        SparkPlanGraph for a Spark
                    Application execution limited to maximum
                    10000 clusters.

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationSqlSparkPlanGraph._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_sql_spark_plan_graph(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationSqlSparkPlanGraph,
                    "_BaseAccessSessionSparkApplicationSqlSparkPlanGraph__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationSqlSparkPlanGraph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationSqlSparkPlanGraph",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationSqlSparkPlanGraph._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse()
            pb_resp = (
                sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse.pb(resp)
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application_sql_spark_plan_graph(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_sql_spark_plan_graph_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_sql_spark_plan_graph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationSqlSparkPlanGraph",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationStageAttempt(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationStageAttempt,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationStageAttempt"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationStageAttemptRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationStageAttemptResponse:
            r"""Call the access session spark
            application stage attempt method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationStageAttemptRequest):
                        The request object. A request to get a Stage Attempt for
                    a stage of a Spark Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationStageAttemptResponse:
                        Stage Attempt for a Stage of a Spark
                    Application

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationStageAttempt._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_stage_attempt(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationStageAttempt,
                    "_BaseAccessSessionSparkApplicationStageAttempt__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationStageAttempt",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationStageAttempt",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationStageAttempt._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.AccessSessionSparkApplicationStageAttemptResponse()
            pb_resp = sessions.AccessSessionSparkApplicationStageAttemptResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = (
                self._interceptor.post_access_session_spark_application_stage_attempt(
                    resp
                )
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_stage_attempt_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.AccessSessionSparkApplicationStageAttemptResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_stage_attempt",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationStageAttempt",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSessionSparkApplicationStageRddOperationGraph(
        _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationStageRddOperationGraph,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.AccessSessionSparkApplicationStageRddOperationGraph"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse:
            r"""Call the access session spark
            application stage rdd operation graph method over HTTP.

                Args:
                    request (~.sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest):
                        The request object. Request to get RDD operation graph
                    for a Spark Application Stage
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse:
                        RDD operation graph for a Spark
                    Application Stage limited to maximum
                    10000 clusters.

            """

            http_options = _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationStageRddOperationGraph._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_session_spark_application_stage_rdd_operation_graph(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseAccessSessionSparkApplicationStageRddOperationGraph,
                    "_BaseAccessSessionSparkApplicationStageRddOperationGraph__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.AccessSessionSparkApplicationStageRddOperationGraph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationStageRddOperationGraph",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._AccessSessionSparkApplicationStageRddOperationGraph._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = (
                sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse()
            )
            pb_resp = (
                sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_session_spark_application_stage_rdd_operation_graph(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_session_spark_application_stage_rdd_operation_graph_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.access_session_spark_application_stage_rdd_operation_graph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "AccessSessionSparkApplicationStageRddOperationGraph",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateSession(
        _BaseSessionControllerRestTransport._BaseCreateSession,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.CreateSession")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.CreateSessionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the create session method over HTTP.

            Args:
                request (~.sessions.CreateSessionRequest):
                    The request object. A request to create a session.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = _BaseSessionControllerRestTransport._BaseCreateSession._get_http_options()
            request, metadata = self._interceptor.pre_create_session(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseCreateSession,
                    "_BaseCreateSession__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.CreateSession",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "CreateSession",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._CreateSession._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_session(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_session_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.create_session",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "CreateSession",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _DeleteSession(
        _BaseSessionControllerRestTransport._BaseDeleteSession,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.DeleteSession")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.DeleteSessionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the delete session method over HTTP.

            Args:
                request (~.sessions.DeleteSessionRequest):
                    The request object. A request to delete a session.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = _BaseSessionControllerRestTransport._BaseDeleteSession._get_http_options()
            request, metadata = self._interceptor.pre_delete_session(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseDeleteSession,
                    "_BaseDeleteSession__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.DeleteSession",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "DeleteSession",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._DeleteSession._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_delete_session(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_delete_session_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.delete_session",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "DeleteSession",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetSession(
        _BaseSessionControllerRestTransport._BaseGetSession, SessionControllerRestStub
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.GetSession")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.GetSessionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.Session:
            r"""Call the get session method over HTTP.

            Args:
                request (~.sessions.GetSessionRequest):
                    The request object. A request to get the resource
                representation for a session.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.sessions.Session:
                    A representation of a session.
            """

            http_options = (
                _BaseSessionControllerRestTransport._BaseGetSession._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_session(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseGetSession,
                    "_BaseGetSession__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.GetSession",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "GetSession",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._GetSession._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.Session()
            pb_resp = sessions.Session.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_session(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_session_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.Session.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.get_session",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "GetSession",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListSessions(
        _BaseSessionControllerRestTransport._BaseListSessions, SessionControllerRestStub
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.ListSessions")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.ListSessionsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.ListSessionsResponse:
            r"""Call the list sessions method over HTTP.

            Args:
                request (~.sessions.ListSessionsRequest):
                    The request object. A request to list sessions in a
                project.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.sessions.ListSessionsResponse:
                    A list of interactive sessions.
            """

            http_options = _BaseSessionControllerRestTransport._BaseListSessions._get_http_options()
            request, metadata = self._interceptor.pre_list_sessions(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseListSessions,
                    "_BaseListSessions__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.ListSessions",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "ListSessions",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._ListSessions._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.ListSessionsResponse()
            pb_resp = sessions.ListSessionsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_sessions(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_sessions_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.ListSessionsResponse.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.list_sessions",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "ListSessions",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationExecutors(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationExecutors,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationExecutors"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationExecutorsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationExecutorsResponse:
            r"""Call the search session spark
            application executors method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationExecutorsRequest):
                        The request object. Request to get executors for a Spark
                    Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationExecutorsResponse:
                        List of Executors associated with a
                    Spark Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationExecutors._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_executors(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationExecutors,
                    "_BaseSearchSessionSparkApplicationExecutors__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationExecutors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationExecutors",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationExecutors._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationExecutorsResponse()
            pb_resp = sessions.SearchSessionSparkApplicationExecutorsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_application_executors(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_executors_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.SearchSessionSparkApplicationExecutorsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_executors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationExecutors",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationExecutorStageSummary(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationExecutorStageSummary,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationExecutorStageSummary"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse:
            r"""Call the search session spark
            application executor stage summary method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest):
                        The request object. Request to get executor summary with
                    respect to a spark stage attempt.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse:
                        List of Executors associated with a
                    Spark Application Stage.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationExecutorStageSummary._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_executor_stage_summary(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationExecutorStageSummary,
                    "_BaseSearchSessionSparkApplicationExecutorStageSummary__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationExecutorStageSummary",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationExecutorStageSummary",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationExecutorStageSummary._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse()
            pb_resp = (
                sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_application_executor_stage_summary(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_executor_stage_summary_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_executor_stage_summary",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationExecutorStageSummary",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationJobs(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationJobs,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationJobs"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationJobsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationJobsResponse:
            r"""Call the search session spark
            application jobs method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationJobsRequest):
                        The request object. A request to get the Jobs of a Spark
                    Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationJobsResponse:
                        A list of Jobs associated with a
                    Spark Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationJobs._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_jobs(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationJobs,
                    "_BaseSearchSessionSparkApplicationJobs__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationJobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationJobs",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationJobs._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationJobsResponse()
            pb_resp = sessions.SearchSessionSparkApplicationJobsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_application_jobs(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_jobs_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.SearchSessionSparkApplicationJobsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_jobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationJobs",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationNativeSqlQueries(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationNativeSqlQueries,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationNativeSqlQueries"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse:
            r"""Call the search session spark
            application native sql queries method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest):
                        The request object. Request to get all Native queries for
                    a Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse:
                        List of all Native queries for a
                    Spark Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationNativeSqlQueries._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_native_sql_queries(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationNativeSqlQueries,
                    "_BaseSearchSessionSparkApplicationNativeSqlQueries__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationNativeSqlQueries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationNativeSqlQueries",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationNativeSqlQueries._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse()
            pb_resp = sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_application_native_sql_queries(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_native_sql_queries_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_native_sql_queries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationNativeSqlQueries",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplications(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplications,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.SearchSessionSparkApplications")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationsResponse:
            r"""Call the search session spark
            applications method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationsRequest):
                        The request object. A request to get the summary of Spark
                    Applications
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationsResponse:
                        A list of summary of Spark
                    Applications

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplications._get_http_options()
            request, metadata = self._interceptor.pre_search_session_spark_applications(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplications,
                    "_BaseSearchSessionSparkApplications__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplications",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplications",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplications._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationsResponse()
            pb_resp = sessions.SearchSessionSparkApplicationsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_applications(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_applications_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.SearchSessionSparkApplicationsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_applications",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplications",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationSqlQueries(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationSqlQueries,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationSqlQueries"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationSqlQueriesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationSqlQueriesResponse:
            r"""Call the search session spark
            application sql queries method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationSqlQueriesRequest):
                        The request object. Request to get all queries for a
                    Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationSqlQueriesResponse:
                        List of all queries for a Spark
                    Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationSqlQueries._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_sql_queries(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationSqlQueries,
                    "_BaseSearchSessionSparkApplicationSqlQueries__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationSqlQueries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationSqlQueries",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationSqlQueries._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationSqlQueriesResponse()
            pb_resp = sessions.SearchSessionSparkApplicationSqlQueriesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_application_sql_queries(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_sql_queries_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.SearchSessionSparkApplicationSqlQueriesResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_sql_queries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationSqlQueries",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationStageAttempts(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStageAttempts,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationStageAttempts"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationStageAttemptsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationStageAttemptsResponse:
            r"""Call the search session spark
            application stage attempts method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationStageAttemptsRequest):
                        The request object. A request to get a list of Stage
                    Attempts for a stage of a Spark
                    Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationStageAttemptsResponse:
                        A list of Stage Attempts for a Stage
                    of a Spark Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStageAttempts._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_stage_attempts(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStageAttempts,
                    "_BaseSearchSessionSparkApplicationStageAttempts__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationStageAttempts",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationStageAttempts",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationStageAttempts._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationStageAttemptsResponse()
            pb_resp = sessions.SearchSessionSparkApplicationStageAttemptsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = (
                self._interceptor.post_search_session_spark_application_stage_attempts(
                    resp
                )
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_stage_attempts_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.SearchSessionSparkApplicationStageAttemptsResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_stage_attempts",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationStageAttempts",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationStageAttemptTasks(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStageAttemptTasks,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationStageAttemptTasks"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationStageAttemptTasksRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationStageAttemptTasksResponse:
            r"""Call the search session spark
            application stage attempt tasks method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationStageAttemptTasksRequest):
                        The request object. Request to get tasks for a stage of a
                    Spark Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationStageAttemptTasksResponse:
                        List of tasks for a stage of a Spark
                    Application

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStageAttemptTasks._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_stage_attempt_tasks(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStageAttemptTasks,
                    "_BaseSearchSessionSparkApplicationStageAttemptTasks__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationStageAttemptTasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationStageAttemptTasks",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationStageAttemptTasks._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationStageAttemptTasksResponse()
            pb_resp = (
                sessions.SearchSessionSparkApplicationStageAttemptTasksResponse.pb(resp)
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_application_stage_attempt_tasks(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_stage_attempt_tasks_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.SearchSessionSparkApplicationStageAttemptTasksResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_stage_attempt_tasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationStageAttemptTasks",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSessionSparkApplicationStages(
        _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStages,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SearchSessionSparkApplicationStages"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SearchSessionSparkApplicationStagesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SearchSessionSparkApplicationStagesResponse:
            r"""Call the search session spark
            application stages method over HTTP.

                Args:
                    request (~.sessions.SearchSessionSparkApplicationStagesRequest):
                        The request object. A request to get the Stages of a
                    Spark Application
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SearchSessionSparkApplicationStagesResponse:
                        A list of stages associated with a
                    Spark Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStages._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_session_spark_application_stages(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSearchSessionSparkApplicationStages,
                    "_BaseSearchSessionSparkApplicationStages__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SearchSessionSparkApplicationStages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationStages",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SearchSessionSparkApplicationStages._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SearchSessionSparkApplicationStagesResponse()
            pb_resp = sessions.SearchSessionSparkApplicationStagesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_session_spark_application_stages(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_session_spark_application_stages_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.SearchSessionSparkApplicationStagesResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.search_session_spark_application_stages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SearchSessionSparkApplicationStages",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSessionSparkApplicationExecutors(
        _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationExecutors,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SummarizeSessionSparkApplicationExecutors"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SummarizeSessionSparkApplicationExecutorsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SummarizeSessionSparkApplicationExecutorsResponse:
            r"""Call the summarize session spark
            application executors method over HTTP.

                Args:
                    request (~.sessions.SummarizeSessionSparkApplicationExecutorsRequest):
                        The request object. Request to get consolidated summary
                    of executors for a Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SummarizeSessionSparkApplicationExecutorsResponse:
                        Consolidated summary of executors for
                    a Spark Application.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationExecutors._get_http_options()
            request, metadata = (
                self._interceptor.pre_summarize_session_spark_application_executors(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationExecutors,
                    "_BaseSummarizeSessionSparkApplicationExecutors__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SummarizeSessionSparkApplicationExecutors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationExecutors",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SummarizeSessionSparkApplicationExecutors._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SummarizeSessionSparkApplicationExecutorsResponse()
            pb_resp = sessions.SummarizeSessionSparkApplicationExecutorsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_summarize_session_spark_application_executors(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_session_spark_application_executors_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.SummarizeSessionSparkApplicationExecutorsResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.summarize_session_spark_application_executors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationExecutors",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSessionSparkApplicationJobs(
        _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationJobs,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SummarizeSessionSparkApplicationJobs"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SummarizeSessionSparkApplicationJobsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SummarizeSessionSparkApplicationJobsResponse:
            r"""Call the summarize session spark
            application jobs method over HTTP.

                Args:
                    request (~.sessions.SummarizeSessionSparkApplicationJobsRequest):
                        The request object. Request to get summary of a Spark
                    Application Jobs.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SummarizeSessionSparkApplicationJobsResponse:
                        Summary of a Spark Application jobs.
            """

            http_options = _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationJobs._get_http_options()
            request, metadata = (
                self._interceptor.pre_summarize_session_spark_application_jobs(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationJobs,
                    "_BaseSummarizeSessionSparkApplicationJobs__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SummarizeSessionSparkApplicationJobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationJobs",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SummarizeSessionSparkApplicationJobs._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SummarizeSessionSparkApplicationJobsResponse()
            pb_resp = sessions.SummarizeSessionSparkApplicationJobsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_summarize_session_spark_application_jobs(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_session_spark_application_jobs_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.SummarizeSessionSparkApplicationJobsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.summarize_session_spark_application_jobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationJobs",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSessionSparkApplicationStageAttemptTasks(
        _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationStageAttemptTasks,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SummarizeSessionSparkApplicationStageAttemptTasks"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse:
            r"""Call the summarize session spark
            application stage attempt tasks method over HTTP.

                Args:
                    request (~.sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest):
                        The request object. Request to get summary of tasks for a
                    Spark Application Stage Attempt.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse:
                        Summary of tasks for a Spark
                    Application stage attempt.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationStageAttemptTasks._get_http_options()
            request, metadata = (
                self._interceptor.pre_summarize_session_spark_application_stage_attempt_tasks(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationStageAttemptTasks,
                    "_BaseSummarizeSessionSparkApplicationStageAttemptTasks__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SummarizeSessionSparkApplicationStageAttemptTasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationStageAttemptTasks",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SummarizeSessionSparkApplicationStageAttemptTasks._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse()
            pb_resp = (
                sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_summarize_session_spark_application_stage_attempt_tasks(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_session_spark_application_stage_attempt_tasks_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.summarize_session_spark_application_stage_attempt_tasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationStageAttemptTasks",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSessionSparkApplicationStages(
        _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationStages,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "SessionControllerRestTransport.SummarizeSessionSparkApplicationStages"
            )

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.SummarizeSessionSparkApplicationStagesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> sessions.SummarizeSessionSparkApplicationStagesResponse:
            r"""Call the summarize session spark
            application stages method over HTTP.

                Args:
                    request (~.sessions.SummarizeSessionSparkApplicationStagesRequest):
                        The request object. Request to get summary of a Spark
                    Application Stages.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.sessions.SummarizeSessionSparkApplicationStagesResponse:
                        Summary of a Spark Application
                    stages.

            """

            http_options = _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationStages._get_http_options()
            request, metadata = (
                self._interceptor.pre_summarize_session_spark_application_stages(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSummarizeSessionSparkApplicationStages,
                    "_BaseSummarizeSessionSparkApplicationStages__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SummarizeSessionSparkApplicationStages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationStages",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SummarizeSessionSparkApplicationStages._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = sessions.SummarizeSessionSparkApplicationStagesResponse()
            pb_resp = sessions.SummarizeSessionSparkApplicationStagesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_summarize_session_spark_application_stages(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_session_spark_application_stages_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        sessions.SummarizeSessionSparkApplicationStagesResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.summarize_session_spark_application_stages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SummarizeSessionSparkApplicationStages",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _TerminateSession(
        _BaseSessionControllerRestTransport._BaseTerminateSession,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.TerminateSession")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: sessions.TerminateSessionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the terminate session method over HTTP.

            Args:
                request (~.sessions.TerminateSessionRequest):
                    The request object. A request to terminate an interactive
                session.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.operations_pb2.Operation:
                    This resource represents a
                long-running operation that is the
                result of a network API call.

            """

            http_options = _BaseSessionControllerRestTransport._BaseTerminateSession._get_http_options()
            request, metadata = self._interceptor.pre_terminate_session(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseTerminateSession,
                    "_BaseTerminateSession__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.TerminateSession",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "TerminateSession",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._TerminateSession._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = operations_pb2.Operation()
            json_format.Parse(response.content, resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_terminate_session(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_terminate_session_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerClient.terminate_session",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "TerminateSession",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def access_session_spark_application(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationRequest],
        sessions.AccessSessionSparkApplicationResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplication(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_environment_info(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationEnvironmentInfoRequest],
        sessions.AccessSessionSparkApplicationEnvironmentInfoResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationEnvironmentInfo(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_job(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationJobRequest],
        sessions.AccessSessionSparkApplicationJobResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationJob(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_native_build_info(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationNativeBuildInfoRequest],
        sessions.AccessSessionSparkApplicationNativeBuildInfoResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationNativeBuildInfo(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_native_sql_query(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationNativeSqlQueryRequest],
        sessions.AccessSessionSparkApplicationNativeSqlQueryResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationNativeSqlQuery(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_sql_query(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationSqlQueryRequest],
        sessions.AccessSessionSparkApplicationSqlQueryResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationSqlQuery(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_sql_spark_plan_graph(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest],
        sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationSqlSparkPlanGraph(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_stage_attempt(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationStageAttemptRequest],
        sessions.AccessSessionSparkApplicationStageAttemptResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationStageAttempt(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_session_spark_application_stage_rdd_operation_graph(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest],
        sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSessionSparkApplicationStageRddOperationGraph(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_session(
        self,
    ) -> Callable[[sessions.CreateSessionRequest], operations_pb2.Operation]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateSession(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def delete_session(
        self,
    ) -> Callable[[sessions.DeleteSessionRequest], operations_pb2.Operation]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._DeleteSession(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_session(self) -> Callable[[sessions.GetSessionRequest], sessions.Session]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetSession(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_sessions(
        self,
    ) -> Callable[[sessions.ListSessionsRequest], sessions.ListSessionsResponse]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListSessions(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_executors(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationExecutorsRequest],
        sessions.SearchSessionSparkApplicationExecutorsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationExecutors(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_executor_stage_summary(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest],
        sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationExecutorStageSummary(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_jobs(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationJobsRequest],
        sessions.SearchSessionSparkApplicationJobsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationJobs(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_native_sql_queries(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest],
        sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationNativeSqlQueries(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_applications(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationsRequest],
        sessions.SearchSessionSparkApplicationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplications(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_sql_queries(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationSqlQueriesRequest],
        sessions.SearchSessionSparkApplicationSqlQueriesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationSqlQueries(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_stage_attempts(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStageAttemptsRequest],
        sessions.SearchSessionSparkApplicationStageAttemptsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationStageAttempts(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStageAttemptTasksRequest],
        sessions.SearchSessionSparkApplicationStageAttemptTasksResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationStageAttemptTasks(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_session_spark_application_stages(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStagesRequest],
        sessions.SearchSessionSparkApplicationStagesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSessionSparkApplicationStages(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_session_spark_application_executors(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationExecutorsRequest],
        sessions.SummarizeSessionSparkApplicationExecutorsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSessionSparkApplicationExecutors(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_session_spark_application_jobs(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationJobsRequest],
        sessions.SummarizeSessionSparkApplicationJobsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSessionSparkApplicationJobs(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_session_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest],
        sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSessionSparkApplicationStageAttemptTasks(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_session_spark_application_stages(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationStagesRequest],
        sessions.SummarizeSessionSparkApplicationStagesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSessionSparkApplicationStages(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def terminate_session(
        self,
    ) -> Callable[[sessions.TerminateSessionRequest], operations_pb2.Operation]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._TerminateSession(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_iam_policy(self):
        return self._GetIamPolicy(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _GetIamPolicy(
        _BaseSessionControllerRestTransport._BaseGetIamPolicy, SessionControllerRestStub
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.GetIamPolicy")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: iam_policy_pb2.GetIamPolicyRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> policy_pb2.Policy:
            r"""Call the get iam policy method over HTTP.

            Args:
                request (iam_policy_pb2.GetIamPolicyRequest):
                    The request object for GetIamPolicy method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                policy_pb2.Policy: Response from GetIamPolicy method.
            """

            http_options = _BaseSessionControllerRestTransport._BaseGetIamPolicy._get_http_options()
            request, metadata = self._interceptor.pre_get_iam_policy(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseGetIamPolicy,
                    "_BaseGetIamPolicy__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.GetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "GetIamPolicy",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._GetIamPolicy._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = policy_pb2.Policy()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_get_iam_policy(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerAsyncClient.GetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "GetIamPolicy",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def set_iam_policy(self):
        return self._SetIamPolicy(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _SetIamPolicy(
        _BaseSessionControllerRestTransport._BaseSetIamPolicy, SessionControllerRestStub
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.SetIamPolicy")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: iam_policy_pb2.SetIamPolicyRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> policy_pb2.Policy:
            r"""Call the set iam policy method over HTTP.

            Args:
                request (iam_policy_pb2.SetIamPolicyRequest):
                    The request object for SetIamPolicy method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                policy_pb2.Policy: Response from SetIamPolicy method.
            """

            http_options = _BaseSessionControllerRestTransport._BaseSetIamPolicy._get_http_options()
            request, metadata = self._interceptor.pre_set_iam_policy(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseSetIamPolicy,
                    "_BaseSetIamPolicy__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.SetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SetIamPolicy",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._SetIamPolicy._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = policy_pb2.Policy()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_set_iam_policy(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerAsyncClient.SetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "SetIamPolicy",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def test_iam_permissions(self):
        return self._TestIamPermissions(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _TestIamPermissions(
        _BaseSessionControllerRestTransport._BaseTestIamPermissions,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.TestIamPermissions")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: iam_policy_pb2.TestIamPermissionsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> iam_policy_pb2.TestIamPermissionsResponse:
            r"""Call the test iam permissions method over HTTP.

            Args:
                request (iam_policy_pb2.TestIamPermissionsRequest):
                    The request object for TestIamPermissions method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                iam_policy_pb2.TestIamPermissionsResponse: Response from TestIamPermissions method.
            """

            http_options = _BaseSessionControllerRestTransport._BaseTestIamPermissions._get_http_options()
            request, metadata = self._interceptor.pre_test_iam_permissions(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseTestIamPermissions,
                    "_BaseTestIamPermissions__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.TestIamPermissions",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "TestIamPermissions",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._TestIamPermissions._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = iam_policy_pb2.TestIamPermissionsResponse()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_test_iam_permissions(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerAsyncClient.TestIamPermissions",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "TestIamPermissions",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def cancel_operation(self):
        return self._CancelOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _CancelOperation(
        _BaseSessionControllerRestTransport._BaseCancelOperation,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.CancelOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.CancelOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> None:
            r"""Call the cancel operation method over HTTP.

            Args:
                request (operations_pb2.CancelOperationRequest):
                    The request object for CancelOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.
            """

            http_options = _BaseSessionControllerRestTransport._BaseCancelOperation._get_http_options()
            request, metadata = self._interceptor.pre_cancel_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseCancelOperation,
                    "_BaseCancelOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.CancelOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "CancelOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._CancelOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            return self._interceptor.post_cancel_operation(None)

    @property
    def delete_operation(self):
        return self._DeleteOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _DeleteOperation(
        _BaseSessionControllerRestTransport._BaseDeleteOperation,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.DeleteOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.DeleteOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> None:
            r"""Call the delete operation method over HTTP.

            Args:
                request (operations_pb2.DeleteOperationRequest):
                    The request object for DeleteOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.
            """

            http_options = _BaseSessionControllerRestTransport._BaseDeleteOperation._get_http_options()
            request, metadata = self._interceptor.pre_delete_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseDeleteOperation,
                    "_BaseDeleteOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.DeleteOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "DeleteOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._DeleteOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            return self._interceptor.post_delete_operation(None)

    @property
    def get_operation(self):
        return self._GetOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _GetOperation(
        _BaseSessionControllerRestTransport._BaseGetOperation, SessionControllerRestStub
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.GetOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.GetOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the get operation method over HTTP.

            Args:
                request (operations_pb2.GetOperationRequest):
                    The request object for GetOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                operations_pb2.Operation: Response from GetOperation method.
            """

            http_options = _BaseSessionControllerRestTransport._BaseGetOperation._get_http_options()
            request, metadata = self._interceptor.pre_get_operation(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseGetOperation,
                    "_BaseGetOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.GetOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "GetOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._GetOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = operations_pb2.Operation()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_get_operation(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerAsyncClient.GetOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "GetOperation",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def list_operations(self):
        return self._ListOperations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _ListOperations(
        _BaseSessionControllerRestTransport._BaseListOperations,
        SessionControllerRestStub,
    ):
        def __hash__(self):
            return hash("SessionControllerRestTransport.ListOperations")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.ListOperationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.ListOperationsResponse:
            r"""Call the list operations method over HTTP.

            Args:
                request (operations_pb2.ListOperationsRequest):
                    The request object for ListOperations method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                operations_pb2.ListOperationsResponse: Response from ListOperations method.
            """

            http_options = _BaseSessionControllerRestTransport._BaseListOperations._get_http_options()
            request, metadata = self._interceptor.pre_list_operations(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseSessionControllerRestTransport._BaseListOperations,
                    "_BaseListOperations__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.cloud.dataproc_v1.SessionControllerClient.ListOperations",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "ListOperations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = SessionControllerRestTransport._ListOperations._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = operations_pb2.ListOperationsResponse()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_list_operations(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.SessionControllerAsyncClient.ListOperations",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.SessionController",
                        "rpcName": "ListOperations",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def kind(self) -> str:
        return "rest"

    def close(self):
        self._session.close()


__all__ = ("SessionControllerRestTransport",)
