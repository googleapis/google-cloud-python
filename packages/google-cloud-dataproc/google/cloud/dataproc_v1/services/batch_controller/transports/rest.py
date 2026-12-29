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
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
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
from google.cloud.dataproc_v1.types import batches

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseBatchControllerRestTransport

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


class BatchControllerRestInterceptor:
    """Interceptor for BatchController.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the BatchControllerRestTransport.

    .. code-block:: python
        class MyCustomBatchControllerInterceptor(BatchControllerRestInterceptor):
            def pre_access_spark_application(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_environment_info(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_environment_info(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_job(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_job(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_native_build_info(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_native_build_info(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_native_sql_query(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_native_sql_query(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_sql_query(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_sql_query(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_sql_spark_plan_graph(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_sql_spark_plan_graph(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_stage_attempt(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_stage_attempt(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_access_spark_application_stage_rdd_operation_graph(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_access_spark_application_stage_rdd_operation_graph(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_batch(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_batch(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_delete_batch(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def pre_get_batch(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_batch(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_batches(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_batches(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_executors(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_executors(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_executor_stage_summary(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_executor_stage_summary(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_jobs(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_jobs(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_native_sql_queries(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_native_sql_queries(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_applications(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_applications(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_sql_queries(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_sql_queries(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_stage_attempts(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_stage_attempts(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_stage_attempt_tasks(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_stage_attempt_tasks(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_search_spark_application_stages(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_search_spark_application_stages(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_spark_application_executors(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_spark_application_executors(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_spark_application_jobs(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_spark_application_jobs(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_spark_application_stage_attempt_tasks(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_spark_application_stage_attempt_tasks(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_summarize_spark_application_stages(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_summarize_spark_application_stages(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = BatchControllerRestTransport(interceptor=MyCustomBatchControllerInterceptor())
        client = BatchControllerClient(transport=transport)


    """

    def pre_access_spark_application(
        self,
        request: batches.AccessSparkApplicationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for access_spark_application

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application(
        self, response: batches.AccessSparkApplicationResponse
    ) -> batches.AccessSparkApplicationResponse:
        """Post-rpc interceptor for access_spark_application

        DEPRECATED. Please use the `post_access_spark_application_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application` interceptor runs
        before the `post_access_spark_application_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_with_metadata(
        self,
        response: batches.AccessSparkApplicationResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationResponse, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for access_spark_application

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_with_metadata`
        interceptor in new development instead of the `post_access_spark_application` interceptor.
        When both interceptors are used, this `post_access_spark_application_with_metadata` interceptor runs after the
        `post_access_spark_application` interceptor. The (possibly modified) response returned by
        `post_access_spark_application` will be passed to
        `post_access_spark_application_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_environment_info(
        self,
        request: batches.AccessSparkApplicationEnvironmentInfoRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationEnvironmentInfoRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_environment_info

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_environment_info(
        self, response: batches.AccessSparkApplicationEnvironmentInfoResponse
    ) -> batches.AccessSparkApplicationEnvironmentInfoResponse:
        """Post-rpc interceptor for access_spark_application_environment_info

        DEPRECATED. Please use the `post_access_spark_application_environment_info_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_environment_info` interceptor runs
        before the `post_access_spark_application_environment_info_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_environment_info_with_metadata(
        self,
        response: batches.AccessSparkApplicationEnvironmentInfoResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationEnvironmentInfoResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_environment_info

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_environment_info_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_environment_info` interceptor.
        When both interceptors are used, this `post_access_spark_application_environment_info_with_metadata` interceptor runs after the
        `post_access_spark_application_environment_info` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_environment_info` will be passed to
        `post_access_spark_application_environment_info_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_job(
        self,
        request: batches.AccessSparkApplicationJobRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationJobRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_job

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_job(
        self, response: batches.AccessSparkApplicationJobResponse
    ) -> batches.AccessSparkApplicationJobResponse:
        """Post-rpc interceptor for access_spark_application_job

        DEPRECATED. Please use the `post_access_spark_application_job_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_job` interceptor runs
        before the `post_access_spark_application_job_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_job_with_metadata(
        self,
        response: batches.AccessSparkApplicationJobResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationJobResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_job

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_job_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_job` interceptor.
        When both interceptors are used, this `post_access_spark_application_job_with_metadata` interceptor runs after the
        `post_access_spark_application_job` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_job` will be passed to
        `post_access_spark_application_job_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_native_build_info(
        self,
        request: batches.AccessSparkApplicationNativeBuildInfoRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationNativeBuildInfoRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_native_build_info

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_native_build_info(
        self, response: batches.AccessSparkApplicationNativeBuildInfoResponse
    ) -> batches.AccessSparkApplicationNativeBuildInfoResponse:
        """Post-rpc interceptor for access_spark_application_native_build_info

        DEPRECATED. Please use the `post_access_spark_application_native_build_info_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_native_build_info` interceptor runs
        before the `post_access_spark_application_native_build_info_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_native_build_info_with_metadata(
        self,
        response: batches.AccessSparkApplicationNativeBuildInfoResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationNativeBuildInfoResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_native_build_info

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_native_build_info_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_native_build_info` interceptor.
        When both interceptors are used, this `post_access_spark_application_native_build_info_with_metadata` interceptor runs after the
        `post_access_spark_application_native_build_info` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_native_build_info` will be passed to
        `post_access_spark_application_native_build_info_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_native_sql_query(
        self,
        request: batches.AccessSparkApplicationNativeSqlQueryRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationNativeSqlQueryRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_native_sql_query

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_native_sql_query(
        self, response: batches.AccessSparkApplicationNativeSqlQueryResponse
    ) -> batches.AccessSparkApplicationNativeSqlQueryResponse:
        """Post-rpc interceptor for access_spark_application_native_sql_query

        DEPRECATED. Please use the `post_access_spark_application_native_sql_query_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_native_sql_query` interceptor runs
        before the `post_access_spark_application_native_sql_query_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_native_sql_query_with_metadata(
        self,
        response: batches.AccessSparkApplicationNativeSqlQueryResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationNativeSqlQueryResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_native_sql_query

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_native_sql_query_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_native_sql_query` interceptor.
        When both interceptors are used, this `post_access_spark_application_native_sql_query_with_metadata` interceptor runs after the
        `post_access_spark_application_native_sql_query` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_native_sql_query` will be passed to
        `post_access_spark_application_native_sql_query_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_sql_query(
        self,
        request: batches.AccessSparkApplicationSqlQueryRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationSqlQueryRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_sql_query

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_sql_query(
        self, response: batches.AccessSparkApplicationSqlQueryResponse
    ) -> batches.AccessSparkApplicationSqlQueryResponse:
        """Post-rpc interceptor for access_spark_application_sql_query

        DEPRECATED. Please use the `post_access_spark_application_sql_query_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_sql_query` interceptor runs
        before the `post_access_spark_application_sql_query_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_sql_query_with_metadata(
        self,
        response: batches.AccessSparkApplicationSqlQueryResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationSqlQueryResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_sql_query

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_sql_query_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_sql_query` interceptor.
        When both interceptors are used, this `post_access_spark_application_sql_query_with_metadata` interceptor runs after the
        `post_access_spark_application_sql_query` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_sql_query` will be passed to
        `post_access_spark_application_sql_query_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_sql_spark_plan_graph(
        self,
        request: batches.AccessSparkApplicationSqlSparkPlanGraphRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationSqlSparkPlanGraphRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_sql_spark_plan_graph

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_sql_spark_plan_graph(
        self, response: batches.AccessSparkApplicationSqlSparkPlanGraphResponse
    ) -> batches.AccessSparkApplicationSqlSparkPlanGraphResponse:
        """Post-rpc interceptor for access_spark_application_sql_spark_plan_graph

        DEPRECATED. Please use the `post_access_spark_application_sql_spark_plan_graph_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_sql_spark_plan_graph` interceptor runs
        before the `post_access_spark_application_sql_spark_plan_graph_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_sql_spark_plan_graph_with_metadata(
        self,
        response: batches.AccessSparkApplicationSqlSparkPlanGraphResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationSqlSparkPlanGraphResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_sql_spark_plan_graph

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_sql_spark_plan_graph_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_sql_spark_plan_graph` interceptor.
        When both interceptors are used, this `post_access_spark_application_sql_spark_plan_graph_with_metadata` interceptor runs after the
        `post_access_spark_application_sql_spark_plan_graph` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_sql_spark_plan_graph` will be passed to
        `post_access_spark_application_sql_spark_plan_graph_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_stage_attempt(
        self,
        request: batches.AccessSparkApplicationStageAttemptRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationStageAttemptRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_stage_attempt

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_stage_attempt(
        self, response: batches.AccessSparkApplicationStageAttemptResponse
    ) -> batches.AccessSparkApplicationStageAttemptResponse:
        """Post-rpc interceptor for access_spark_application_stage_attempt

        DEPRECATED. Please use the `post_access_spark_application_stage_attempt_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_stage_attempt` interceptor runs
        before the `post_access_spark_application_stage_attempt_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_stage_attempt_with_metadata(
        self,
        response: batches.AccessSparkApplicationStageAttemptResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationStageAttemptResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_stage_attempt

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_stage_attempt_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_stage_attempt` interceptor.
        When both interceptors are used, this `post_access_spark_application_stage_attempt_with_metadata` interceptor runs after the
        `post_access_spark_application_stage_attempt` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_stage_attempt` will be passed to
        `post_access_spark_application_stage_attempt_with_metadata`.
        """
        return response, metadata

    def pre_access_spark_application_stage_rdd_operation_graph(
        self,
        request: batches.AccessSparkApplicationStageRddOperationGraphRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationStageRddOperationGraphRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for access_spark_application_stage_rdd_operation_graph

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_access_spark_application_stage_rdd_operation_graph(
        self, response: batches.AccessSparkApplicationStageRddOperationGraphResponse
    ) -> batches.AccessSparkApplicationStageRddOperationGraphResponse:
        """Post-rpc interceptor for access_spark_application_stage_rdd_operation_graph

        DEPRECATED. Please use the `post_access_spark_application_stage_rdd_operation_graph_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_access_spark_application_stage_rdd_operation_graph` interceptor runs
        before the `post_access_spark_application_stage_rdd_operation_graph_with_metadata` interceptor.
        """
        return response

    def post_access_spark_application_stage_rdd_operation_graph_with_metadata(
        self,
        response: batches.AccessSparkApplicationStageRddOperationGraphResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.AccessSparkApplicationStageRddOperationGraphResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for access_spark_application_stage_rdd_operation_graph

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_access_spark_application_stage_rdd_operation_graph_with_metadata`
        interceptor in new development instead of the `post_access_spark_application_stage_rdd_operation_graph` interceptor.
        When both interceptors are used, this `post_access_spark_application_stage_rdd_operation_graph_with_metadata` interceptor runs after the
        `post_access_spark_application_stage_rdd_operation_graph` interceptor. The (possibly modified) response returned by
        `post_access_spark_application_stage_rdd_operation_graph` will be passed to
        `post_access_spark_application_stage_rdd_operation_graph_with_metadata`.
        """
        return response, metadata

    def pre_create_batch(
        self,
        request: batches.CreateBatchRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[batches.CreateBatchRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for create_batch

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_create_batch(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for create_batch

        DEPRECATED. Please use the `post_create_batch_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_create_batch` interceptor runs
        before the `post_create_batch_with_metadata` interceptor.
        """
        return response

    def post_create_batch_with_metadata(
        self,
        response: operations_pb2.Operation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[operations_pb2.Operation, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for create_batch

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_create_batch_with_metadata`
        interceptor in new development instead of the `post_create_batch` interceptor.
        When both interceptors are used, this `post_create_batch_with_metadata` interceptor runs after the
        `post_create_batch` interceptor. The (possibly modified) response returned by
        `post_create_batch` will be passed to
        `post_create_batch_with_metadata`.
        """
        return response, metadata

    def pre_delete_batch(
        self,
        request: batches.DeleteBatchRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[batches.DeleteBatchRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for delete_batch

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def pre_get_batch(
        self,
        request: batches.GetBatchRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[batches.GetBatchRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for get_batch

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_get_batch(self, response: batches.Batch) -> batches.Batch:
        """Post-rpc interceptor for get_batch

        DEPRECATED. Please use the `post_get_batch_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_get_batch` interceptor runs
        before the `post_get_batch_with_metadata` interceptor.
        """
        return response

    def post_get_batch_with_metadata(
        self, response: batches.Batch, metadata: Sequence[Tuple[str, Union[str, bytes]]]
    ) -> Tuple[batches.Batch, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_batch

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_get_batch_with_metadata`
        interceptor in new development instead of the `post_get_batch` interceptor.
        When both interceptors are used, this `post_get_batch_with_metadata` interceptor runs after the
        `post_get_batch` interceptor. The (possibly modified) response returned by
        `post_get_batch` will be passed to
        `post_get_batch_with_metadata`.
        """
        return response, metadata

    def pre_list_batches(
        self,
        request: batches.ListBatchesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[batches.ListBatchesRequest, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Pre-rpc interceptor for list_batches

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_list_batches(
        self, response: batches.ListBatchesResponse
    ) -> batches.ListBatchesResponse:
        """Post-rpc interceptor for list_batches

        DEPRECATED. Please use the `post_list_batches_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_list_batches` interceptor runs
        before the `post_list_batches_with_metadata` interceptor.
        """
        return response

    def post_list_batches_with_metadata(
        self,
        response: batches.ListBatchesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[batches.ListBatchesResponse, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for list_batches

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_list_batches_with_metadata`
        interceptor in new development instead of the `post_list_batches` interceptor.
        When both interceptors are used, this `post_list_batches_with_metadata` interceptor runs after the
        `post_list_batches` interceptor. The (possibly modified) response returned by
        `post_list_batches` will be passed to
        `post_list_batches_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_executors(
        self,
        request: batches.SearchSparkApplicationExecutorsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationExecutorsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_executors

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_executors(
        self, response: batches.SearchSparkApplicationExecutorsResponse
    ) -> batches.SearchSparkApplicationExecutorsResponse:
        """Post-rpc interceptor for search_spark_application_executors

        DEPRECATED. Please use the `post_search_spark_application_executors_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_executors` interceptor runs
        before the `post_search_spark_application_executors_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_executors_with_metadata(
        self,
        response: batches.SearchSparkApplicationExecutorsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationExecutorsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_executors

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_executors_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_executors` interceptor.
        When both interceptors are used, this `post_search_spark_application_executors_with_metadata` interceptor runs after the
        `post_search_spark_application_executors` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_executors` will be passed to
        `post_search_spark_application_executors_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_executor_stage_summary(
        self,
        request: batches.SearchSparkApplicationExecutorStageSummaryRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationExecutorStageSummaryRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_executor_stage_summary

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_executor_stage_summary(
        self, response: batches.SearchSparkApplicationExecutorStageSummaryResponse
    ) -> batches.SearchSparkApplicationExecutorStageSummaryResponse:
        """Post-rpc interceptor for search_spark_application_executor_stage_summary

        DEPRECATED. Please use the `post_search_spark_application_executor_stage_summary_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_executor_stage_summary` interceptor runs
        before the `post_search_spark_application_executor_stage_summary_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_executor_stage_summary_with_metadata(
        self,
        response: batches.SearchSparkApplicationExecutorStageSummaryResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationExecutorStageSummaryResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_executor_stage_summary

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_executor_stage_summary_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_executor_stage_summary` interceptor.
        When both interceptors are used, this `post_search_spark_application_executor_stage_summary_with_metadata` interceptor runs after the
        `post_search_spark_application_executor_stage_summary` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_executor_stage_summary` will be passed to
        `post_search_spark_application_executor_stage_summary_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_jobs(
        self,
        request: batches.SearchSparkApplicationJobsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationJobsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_jobs

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_jobs(
        self, response: batches.SearchSparkApplicationJobsResponse
    ) -> batches.SearchSparkApplicationJobsResponse:
        """Post-rpc interceptor for search_spark_application_jobs

        DEPRECATED. Please use the `post_search_spark_application_jobs_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_jobs` interceptor runs
        before the `post_search_spark_application_jobs_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_jobs_with_metadata(
        self,
        response: batches.SearchSparkApplicationJobsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationJobsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_jobs

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_jobs_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_jobs` interceptor.
        When both interceptors are used, this `post_search_spark_application_jobs_with_metadata` interceptor runs after the
        `post_search_spark_application_jobs` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_jobs` will be passed to
        `post_search_spark_application_jobs_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_native_sql_queries(
        self,
        request: batches.SearchSparkApplicationNativeSqlQueriesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationNativeSqlQueriesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_native_sql_queries

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_native_sql_queries(
        self, response: batches.SearchSparkApplicationNativeSqlQueriesResponse
    ) -> batches.SearchSparkApplicationNativeSqlQueriesResponse:
        """Post-rpc interceptor for search_spark_application_native_sql_queries

        DEPRECATED. Please use the `post_search_spark_application_native_sql_queries_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_native_sql_queries` interceptor runs
        before the `post_search_spark_application_native_sql_queries_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_native_sql_queries_with_metadata(
        self,
        response: batches.SearchSparkApplicationNativeSqlQueriesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationNativeSqlQueriesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_native_sql_queries

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_native_sql_queries_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_native_sql_queries` interceptor.
        When both interceptors are used, this `post_search_spark_application_native_sql_queries_with_metadata` interceptor runs after the
        `post_search_spark_application_native_sql_queries` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_native_sql_queries` will be passed to
        `post_search_spark_application_native_sql_queries_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_applications(
        self,
        request: batches.SearchSparkApplicationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationsRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for search_spark_applications

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_applications(
        self, response: batches.SearchSparkApplicationsResponse
    ) -> batches.SearchSparkApplicationsResponse:
        """Post-rpc interceptor for search_spark_applications

        DEPRECATED. Please use the `post_search_spark_applications_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_applications` interceptor runs
        before the `post_search_spark_applications_with_metadata` interceptor.
        """
        return response

    def post_search_spark_applications_with_metadata(
        self,
        response: batches.SearchSparkApplicationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationsResponse, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for search_spark_applications

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_applications_with_metadata`
        interceptor in new development instead of the `post_search_spark_applications` interceptor.
        When both interceptors are used, this `post_search_spark_applications_with_metadata` interceptor runs after the
        `post_search_spark_applications` interceptor. The (possibly modified) response returned by
        `post_search_spark_applications` will be passed to
        `post_search_spark_applications_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_sql_queries(
        self,
        request: batches.SearchSparkApplicationSqlQueriesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationSqlQueriesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_sql_queries

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_sql_queries(
        self, response: batches.SearchSparkApplicationSqlQueriesResponse
    ) -> batches.SearchSparkApplicationSqlQueriesResponse:
        """Post-rpc interceptor for search_spark_application_sql_queries

        DEPRECATED. Please use the `post_search_spark_application_sql_queries_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_sql_queries` interceptor runs
        before the `post_search_spark_application_sql_queries_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_sql_queries_with_metadata(
        self,
        response: batches.SearchSparkApplicationSqlQueriesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationSqlQueriesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_sql_queries

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_sql_queries_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_sql_queries` interceptor.
        When both interceptors are used, this `post_search_spark_application_sql_queries_with_metadata` interceptor runs after the
        `post_search_spark_application_sql_queries` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_sql_queries` will be passed to
        `post_search_spark_application_sql_queries_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_stage_attempts(
        self,
        request: batches.SearchSparkApplicationStageAttemptsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationStageAttemptsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_stage_attempts

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_stage_attempts(
        self, response: batches.SearchSparkApplicationStageAttemptsResponse
    ) -> batches.SearchSparkApplicationStageAttemptsResponse:
        """Post-rpc interceptor for search_spark_application_stage_attempts

        DEPRECATED. Please use the `post_search_spark_application_stage_attempts_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_stage_attempts` interceptor runs
        before the `post_search_spark_application_stage_attempts_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_stage_attempts_with_metadata(
        self,
        response: batches.SearchSparkApplicationStageAttemptsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationStageAttemptsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_stage_attempts

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_stage_attempts_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_stage_attempts` interceptor.
        When both interceptors are used, this `post_search_spark_application_stage_attempts_with_metadata` interceptor runs after the
        `post_search_spark_application_stage_attempts` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_stage_attempts` will be passed to
        `post_search_spark_application_stage_attempts_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_stage_attempt_tasks(
        self,
        request: batches.SearchSparkApplicationStageAttemptTasksRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationStageAttemptTasksRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_stage_attempt_tasks

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_stage_attempt_tasks(
        self, response: batches.SearchSparkApplicationStageAttemptTasksResponse
    ) -> batches.SearchSparkApplicationStageAttemptTasksResponse:
        """Post-rpc interceptor for search_spark_application_stage_attempt_tasks

        DEPRECATED. Please use the `post_search_spark_application_stage_attempt_tasks_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_stage_attempt_tasks` interceptor runs
        before the `post_search_spark_application_stage_attempt_tasks_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_stage_attempt_tasks_with_metadata(
        self,
        response: batches.SearchSparkApplicationStageAttemptTasksResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationStageAttemptTasksResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_stage_attempt_tasks

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_stage_attempt_tasks_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_stage_attempt_tasks` interceptor.
        When both interceptors are used, this `post_search_spark_application_stage_attempt_tasks_with_metadata` interceptor runs after the
        `post_search_spark_application_stage_attempt_tasks` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_stage_attempt_tasks` will be passed to
        `post_search_spark_application_stage_attempt_tasks_with_metadata`.
        """
        return response, metadata

    def pre_search_spark_application_stages(
        self,
        request: batches.SearchSparkApplicationStagesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationStagesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for search_spark_application_stages

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_search_spark_application_stages(
        self, response: batches.SearchSparkApplicationStagesResponse
    ) -> batches.SearchSparkApplicationStagesResponse:
        """Post-rpc interceptor for search_spark_application_stages

        DEPRECATED. Please use the `post_search_spark_application_stages_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_search_spark_application_stages` interceptor runs
        before the `post_search_spark_application_stages_with_metadata` interceptor.
        """
        return response

    def post_search_spark_application_stages_with_metadata(
        self,
        response: batches.SearchSparkApplicationStagesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SearchSparkApplicationStagesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for search_spark_application_stages

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_search_spark_application_stages_with_metadata`
        interceptor in new development instead of the `post_search_spark_application_stages` interceptor.
        When both interceptors are used, this `post_search_spark_application_stages_with_metadata` interceptor runs after the
        `post_search_spark_application_stages` interceptor. The (possibly modified) response returned by
        `post_search_spark_application_stages` will be passed to
        `post_search_spark_application_stages_with_metadata`.
        """
        return response, metadata

    def pre_summarize_spark_application_executors(
        self,
        request: batches.SummarizeSparkApplicationExecutorsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationExecutorsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_spark_application_executors

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_summarize_spark_application_executors(
        self, response: batches.SummarizeSparkApplicationExecutorsResponse
    ) -> batches.SummarizeSparkApplicationExecutorsResponse:
        """Post-rpc interceptor for summarize_spark_application_executors

        DEPRECATED. Please use the `post_summarize_spark_application_executors_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_summarize_spark_application_executors` interceptor runs
        before the `post_summarize_spark_application_executors_with_metadata` interceptor.
        """
        return response

    def post_summarize_spark_application_executors_with_metadata(
        self,
        response: batches.SummarizeSparkApplicationExecutorsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationExecutorsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_spark_application_executors

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_summarize_spark_application_executors_with_metadata`
        interceptor in new development instead of the `post_summarize_spark_application_executors` interceptor.
        When both interceptors are used, this `post_summarize_spark_application_executors_with_metadata` interceptor runs after the
        `post_summarize_spark_application_executors` interceptor. The (possibly modified) response returned by
        `post_summarize_spark_application_executors` will be passed to
        `post_summarize_spark_application_executors_with_metadata`.
        """
        return response, metadata

    def pre_summarize_spark_application_jobs(
        self,
        request: batches.SummarizeSparkApplicationJobsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationJobsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_spark_application_jobs

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_summarize_spark_application_jobs(
        self, response: batches.SummarizeSparkApplicationJobsResponse
    ) -> batches.SummarizeSparkApplicationJobsResponse:
        """Post-rpc interceptor for summarize_spark_application_jobs

        DEPRECATED. Please use the `post_summarize_spark_application_jobs_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_summarize_spark_application_jobs` interceptor runs
        before the `post_summarize_spark_application_jobs_with_metadata` interceptor.
        """
        return response

    def post_summarize_spark_application_jobs_with_metadata(
        self,
        response: batches.SummarizeSparkApplicationJobsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationJobsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_spark_application_jobs

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_summarize_spark_application_jobs_with_metadata`
        interceptor in new development instead of the `post_summarize_spark_application_jobs` interceptor.
        When both interceptors are used, this `post_summarize_spark_application_jobs_with_metadata` interceptor runs after the
        `post_summarize_spark_application_jobs` interceptor. The (possibly modified) response returned by
        `post_summarize_spark_application_jobs` will be passed to
        `post_summarize_spark_application_jobs_with_metadata`.
        """
        return response, metadata

    def pre_summarize_spark_application_stage_attempt_tasks(
        self,
        request: batches.SummarizeSparkApplicationStageAttemptTasksRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationStageAttemptTasksRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_spark_application_stage_attempt_tasks

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_summarize_spark_application_stage_attempt_tasks(
        self, response: batches.SummarizeSparkApplicationStageAttemptTasksResponse
    ) -> batches.SummarizeSparkApplicationStageAttemptTasksResponse:
        """Post-rpc interceptor for summarize_spark_application_stage_attempt_tasks

        DEPRECATED. Please use the `post_summarize_spark_application_stage_attempt_tasks_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_summarize_spark_application_stage_attempt_tasks` interceptor runs
        before the `post_summarize_spark_application_stage_attempt_tasks_with_metadata` interceptor.
        """
        return response

    def post_summarize_spark_application_stage_attempt_tasks_with_metadata(
        self,
        response: batches.SummarizeSparkApplicationStageAttemptTasksResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationStageAttemptTasksResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_spark_application_stage_attempt_tasks

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_summarize_spark_application_stage_attempt_tasks_with_metadata`
        interceptor in new development instead of the `post_summarize_spark_application_stage_attempt_tasks` interceptor.
        When both interceptors are used, this `post_summarize_spark_application_stage_attempt_tasks_with_metadata` interceptor runs after the
        `post_summarize_spark_application_stage_attempt_tasks` interceptor. The (possibly modified) response returned by
        `post_summarize_spark_application_stage_attempt_tasks` will be passed to
        `post_summarize_spark_application_stage_attempt_tasks_with_metadata`.
        """
        return response, metadata

    def pre_summarize_spark_application_stages(
        self,
        request: batches.SummarizeSparkApplicationStagesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationStagesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for summarize_spark_application_stages

        Override in a subclass to manipulate the request or metadata
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_summarize_spark_application_stages(
        self, response: batches.SummarizeSparkApplicationStagesResponse
    ) -> batches.SummarizeSparkApplicationStagesResponse:
        """Post-rpc interceptor for summarize_spark_application_stages

        DEPRECATED. Please use the `post_summarize_spark_application_stages_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code. This `post_summarize_spark_application_stages` interceptor runs
        before the `post_summarize_spark_application_stages_with_metadata` interceptor.
        """
        return response

    def post_summarize_spark_application_stages_with_metadata(
        self,
        response: batches.SummarizeSparkApplicationStagesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        batches.SummarizeSparkApplicationStagesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for summarize_spark_application_stages

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the BatchController server but before it is returned to user code.

        We recommend only using this `post_summarize_spark_application_stages_with_metadata`
        interceptor in new development instead of the `post_summarize_spark_application_stages` interceptor.
        When both interceptors are used, this `post_summarize_spark_application_stages_with_metadata` interceptor runs after the
        `post_summarize_spark_application_stages` interceptor. The (possibly modified) response returned by
        `post_summarize_spark_application_stages` will be passed to
        `post_summarize_spark_application_stages_with_metadata`.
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
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_get_iam_policy(self, response: policy_pb2.Policy) -> policy_pb2.Policy:
        """Post-rpc interceptor for get_iam_policy

        Override in a subclass to manipulate the response
        after it is returned by the BatchController server but before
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
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_set_iam_policy(self, response: policy_pb2.Policy) -> policy_pb2.Policy:
        """Post-rpc interceptor for set_iam_policy

        Override in a subclass to manipulate the response
        after it is returned by the BatchController server but before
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
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_test_iam_permissions(
        self, response: iam_policy_pb2.TestIamPermissionsResponse
    ) -> iam_policy_pb2.TestIamPermissionsResponse:
        """Post-rpc interceptor for test_iam_permissions

        Override in a subclass to manipulate the response
        after it is returned by the BatchController server but before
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
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_cancel_operation(self, response: None) -> None:
        """Post-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the response
        after it is returned by the BatchController server but before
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
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_delete_operation(self, response: None) -> None:
        """Post-rpc interceptor for delete_operation

        Override in a subclass to manipulate the response
        after it is returned by the BatchController server but before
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
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_get_operation(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for get_operation

        Override in a subclass to manipulate the response
        after it is returned by the BatchController server but before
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
        before they are sent to the BatchController server.
        """
        return request, metadata

    def post_list_operations(
        self, response: operations_pb2.ListOperationsResponse
    ) -> operations_pb2.ListOperationsResponse:
        """Post-rpc interceptor for list_operations

        Override in a subclass to manipulate the response
        after it is returned by the BatchController server but before
        it is returned to user code.
        """
        return response


@dataclasses.dataclass
class BatchControllerRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: BatchControllerRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class BatchControllerRestTransport(_BaseBatchControllerRestTransport):
    """REST backend synchronous transport for BatchController.

    The BatchController provides methods to manage batch
    workloads.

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
        interceptor: Optional[BatchControllerRestInterceptor] = None,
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
            interceptor (Optional[BatchControllerRestInterceptor]): Interceptor used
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
        self._interceptor = interceptor or BatchControllerRestInterceptor()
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

    class _AccessSparkApplication(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplication,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.AccessSparkApplication")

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
            request: batches.AccessSparkApplicationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationResponse:
            r"""Call the access spark application method over HTTP.

            Args:
                request (~.batches.AccessSparkApplicationRequest):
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
                ~.batches.AccessSparkApplicationResponse:
                    A summary of Spark Application
            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplication._get_http_options()
            request, metadata = self._interceptor.pre_access_spark_application(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplication,
                    "_BaseAccessSparkApplication__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplication",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplication",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                BatchControllerRestTransport._AccessSparkApplication._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = batches.AccessSparkApplicationResponse()
            pb_resp = batches.AccessSparkApplicationResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_access_spark_application_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = batches.AccessSparkApplicationResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplication",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationEnvironmentInfo(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationEnvironmentInfo,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.AccessSparkApplicationEnvironmentInfo"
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
            request: batches.AccessSparkApplicationEnvironmentInfoRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationEnvironmentInfoResponse:
            r"""Call the access spark application
            environment info method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationEnvironmentInfoRequest):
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
                    ~.batches.AccessSparkApplicationEnvironmentInfoResponse:
                        Environment details of a Spark
                    Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationEnvironmentInfo._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_spark_application_environment_info(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationEnvironmentInfo,
                    "_BaseAccessSparkApplicationEnvironmentInfo__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationEnvironmentInfo",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationEnvironmentInfo",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._AccessSparkApplicationEnvironmentInfo._get_response(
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
            resp = batches.AccessSparkApplicationEnvironmentInfoResponse()
            pb_resp = batches.AccessSparkApplicationEnvironmentInfoResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_environment_info(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_spark_application_environment_info_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.AccessSparkApplicationEnvironmentInfoResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_environment_info",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationEnvironmentInfo",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationJob(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationJob,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.AccessSparkApplicationJob")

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
            request: batches.AccessSparkApplicationJobRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationJobResponse:
            r"""Call the access spark application
            job method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationJobRequest):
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
                    ~.batches.AccessSparkApplicationJobResponse:
                        Details of a particular job
                    associated with Spark Application

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationJob._get_http_options()
            request, metadata = self._interceptor.pre_access_spark_application_job(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationJob,
                    "_BaseAccessSparkApplicationJob__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationJob",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationJob",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                BatchControllerRestTransport._AccessSparkApplicationJob._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = batches.AccessSparkApplicationJobResponse()
            pb_resp = batches.AccessSparkApplicationJobResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_job(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_access_spark_application_job_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.AccessSparkApplicationJobResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_job",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationJob",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationNativeBuildInfo(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationNativeBuildInfo,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.AccessSparkApplicationNativeBuildInfo"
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
            request: batches.AccessSparkApplicationNativeBuildInfoRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationNativeBuildInfoResponse:
            r"""Call the access spark application
            native build info method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationNativeBuildInfoRequest):
                        The request object. Request to get a Native build info
                    for a Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.batches.AccessSparkApplicationNativeBuildInfoResponse:
                        Details of Native Build Info for a
                    Spark Application

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationNativeBuildInfo._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_spark_application_native_build_info(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationNativeBuildInfo,
                    "_BaseAccessSparkApplicationNativeBuildInfo__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationNativeBuildInfo",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationNativeBuildInfo",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._AccessSparkApplicationNativeBuildInfo._get_response(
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
            resp = batches.AccessSparkApplicationNativeBuildInfoResponse()
            pb_resp = batches.AccessSparkApplicationNativeBuildInfoResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_native_build_info(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_spark_application_native_build_info_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.AccessSparkApplicationNativeBuildInfoResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_native_build_info",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationNativeBuildInfo",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationNativeSqlQuery(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationNativeSqlQuery,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.AccessSparkApplicationNativeSqlQuery"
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
            request: batches.AccessSparkApplicationNativeSqlQueryRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationNativeSqlQueryResponse:
            r"""Call the access spark application
            native sql query method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationNativeSqlQueryRequest):
                        The request object. Request to get a specific Native
                    query for a Spark Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.batches.AccessSparkApplicationNativeSqlQueryResponse:
                        Details of a query for a Spark
                    Application

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationNativeSqlQuery._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_spark_application_native_sql_query(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationNativeSqlQuery,
                    "_BaseAccessSparkApplicationNativeSqlQuery__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationNativeSqlQuery",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationNativeSqlQuery",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._AccessSparkApplicationNativeSqlQuery._get_response(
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
            resp = batches.AccessSparkApplicationNativeSqlQueryResponse()
            pb_resp = batches.AccessSparkApplicationNativeSqlQueryResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_native_sql_query(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_spark_application_native_sql_query_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.AccessSparkApplicationNativeSqlQueryResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_native_sql_query",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationNativeSqlQuery",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationSqlQuery(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationSqlQuery,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.AccessSparkApplicationSqlQuery")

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
            request: batches.AccessSparkApplicationSqlQueryRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationSqlQueryResponse:
            r"""Call the access spark application
            sql query method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationSqlQueryRequest):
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
                    ~.batches.AccessSparkApplicationSqlQueryResponse:
                        Details of a query for a Spark
                    Application

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationSqlQuery._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_spark_application_sql_query(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationSqlQuery,
                    "_BaseAccessSparkApplicationSqlQuery__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationSqlQuery",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationSqlQuery",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._AccessSparkApplicationSqlQuery._get_response(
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
            resp = batches.AccessSparkApplicationSqlQueryResponse()
            pb_resp = batches.AccessSparkApplicationSqlQueryResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_sql_query(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_spark_application_sql_query_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.AccessSparkApplicationSqlQueryResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_sql_query",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationSqlQuery",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationSqlSparkPlanGraph(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationSqlSparkPlanGraph,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.AccessSparkApplicationSqlSparkPlanGraph"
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
            request: batches.AccessSparkApplicationSqlSparkPlanGraphRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationSqlSparkPlanGraphResponse:
            r"""Call the access spark application
            sql spark plan graph method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationSqlSparkPlanGraphRequest):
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
                    ~.batches.AccessSparkApplicationSqlSparkPlanGraphResponse:
                        SparkPlanGraph for a Spark
                    Application execution limited to maximum
                    10000 clusters.

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationSqlSparkPlanGraph._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_spark_application_sql_spark_plan_graph(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationSqlSparkPlanGraph,
                    "_BaseAccessSparkApplicationSqlSparkPlanGraph__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationSqlSparkPlanGraph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationSqlSparkPlanGraph",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._AccessSparkApplicationSqlSparkPlanGraph._get_response(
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
            resp = batches.AccessSparkApplicationSqlSparkPlanGraphResponse()
            pb_resp = batches.AccessSparkApplicationSqlSparkPlanGraphResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_sql_spark_plan_graph(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_spark_application_sql_spark_plan_graph_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.AccessSparkApplicationSqlSparkPlanGraphResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_sql_spark_plan_graph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationSqlSparkPlanGraph",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationStageAttempt(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationStageAttempt,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.AccessSparkApplicationStageAttempt"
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
            request: batches.AccessSparkApplicationStageAttemptRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationStageAttemptResponse:
            r"""Call the access spark application
            stage attempt method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationStageAttemptRequest):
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
                    ~.batches.AccessSparkApplicationStageAttemptResponse:
                        Stage Attempt for a Stage of a Spark
                    Application

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationStageAttempt._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_spark_application_stage_attempt(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationStageAttempt,
                    "_BaseAccessSparkApplicationStageAttempt__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationStageAttempt",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationStageAttempt",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._AccessSparkApplicationStageAttempt._get_response(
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
            resp = batches.AccessSparkApplicationStageAttemptResponse()
            pb_resp = batches.AccessSparkApplicationStageAttemptResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_stage_attempt(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_spark_application_stage_attempt_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.AccessSparkApplicationStageAttemptResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_stage_attempt",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationStageAttempt",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _AccessSparkApplicationStageRddOperationGraph(
        _BaseBatchControllerRestTransport._BaseAccessSparkApplicationStageRddOperationGraph,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.AccessSparkApplicationStageRddOperationGraph"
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
            request: batches.AccessSparkApplicationStageRddOperationGraphRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.AccessSparkApplicationStageRddOperationGraphResponse:
            r"""Call the access spark application
            stage rdd operation graph method over HTTP.

                Args:
                    request (~.batches.AccessSparkApplicationStageRddOperationGraphRequest):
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
                    ~.batches.AccessSparkApplicationStageRddOperationGraphResponse:
                        RDD operation graph for a Spark
                    Application Stage limited to maximum
                    10000 clusters.

            """

            http_options = _BaseBatchControllerRestTransport._BaseAccessSparkApplicationStageRddOperationGraph._get_http_options()
            request, metadata = (
                self._interceptor.pre_access_spark_application_stage_rdd_operation_graph(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseAccessSparkApplicationStageRddOperationGraph,
                    "_BaseAccessSparkApplicationStageRddOperationGraph__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.AccessSparkApplicationStageRddOperationGraph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationStageRddOperationGraph",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._AccessSparkApplicationStageRddOperationGraph._get_response(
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
            resp = batches.AccessSparkApplicationStageRddOperationGraphResponse()
            pb_resp = batches.AccessSparkApplicationStageRddOperationGraphResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_access_spark_application_stage_rdd_operation_graph(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_access_spark_application_stage_rdd_operation_graph_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = batches.AccessSparkApplicationStageRddOperationGraphResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.access_spark_application_stage_rdd_operation_graph",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "AccessSparkApplicationStageRddOperationGraph",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateBatch(
        _BaseBatchControllerRestTransport._BaseCreateBatch, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.CreateBatch")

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
            request: batches.CreateBatchRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the create batch method over HTTP.

            Args:
                request (~.batches.CreateBatchRequest):
                    The request object. A request to create a batch workload.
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

            http_options = (
                _BaseBatchControllerRestTransport._BaseCreateBatch._get_http_options()
            )
            request, metadata = self._interceptor.pre_create_batch(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseCreateBatch,
                    "_BaseCreateBatch__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.CreateBatch",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "CreateBatch",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._CreateBatch._get_response(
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
            resp = self._interceptor.post_create_batch(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_batch_with_metadata(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.create_batch",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "CreateBatch",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _DeleteBatch(
        _BaseBatchControllerRestTransport._BaseDeleteBatch, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.DeleteBatch")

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
            request: batches.DeleteBatchRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ):
            r"""Call the delete batch method over HTTP.

            Args:
                request (~.batches.DeleteBatchRequest):
                    The request object. A request to delete a batch workload.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.
            """

            http_options = (
                _BaseBatchControllerRestTransport._BaseDeleteBatch._get_http_options()
            )
            request, metadata = self._interceptor.pre_delete_batch(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseDeleteBatch,
                    "_BaseDeleteBatch__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.DeleteBatch",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "DeleteBatch",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._DeleteBatch._get_response(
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

    class _GetBatch(
        _BaseBatchControllerRestTransport._BaseGetBatch, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.GetBatch")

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
            request: batches.GetBatchRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.Batch:
            r"""Call the get batch method over HTTP.

            Args:
                request (~.batches.GetBatchRequest):
                    The request object. A request to get the resource
                representation for a batch workload.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.batches.Batch:
                    A representation of a batch workload
                in the service.

            """

            http_options = (
                _BaseBatchControllerRestTransport._BaseGetBatch._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_batch(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseGetBatch,
                    "_BaseGetBatch__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.GetBatch",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "GetBatch",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._GetBatch._get_response(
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
            resp = batches.Batch()
            pb_resp = batches.Batch.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_batch(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_batch_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = batches.Batch.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.get_batch",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "GetBatch",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListBatches(
        _BaseBatchControllerRestTransport._BaseListBatches, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.ListBatches")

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
            request: batches.ListBatchesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.ListBatchesResponse:
            r"""Call the list batches method over HTTP.

            Args:
                request (~.batches.ListBatchesRequest):
                    The request object. A request to list batch workloads in
                a project.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.batches.ListBatchesResponse:
                    A list of batch workloads.
            """

            http_options = (
                _BaseBatchControllerRestTransport._BaseListBatches._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_batches(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseListBatches,
                    "_BaseListBatches__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.ListBatches",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "ListBatches",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._ListBatches._get_response(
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
            resp = batches.ListBatchesResponse()
            pb_resp = batches.ListBatchesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_batches(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_batches_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = batches.ListBatchesResponse.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.list_batches",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "ListBatches",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationExecutors(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationExecutors,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SearchSparkApplicationExecutors")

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
            request: batches.SearchSparkApplicationExecutorsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationExecutorsResponse:
            r"""Call the search spark application
            executors method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationExecutorsRequest):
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
                    ~.batches.SearchSparkApplicationExecutorsResponse:
                        List of Executors associated with a
                    Spark Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationExecutors._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_spark_application_executors(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationExecutors,
                    "_BaseSearchSparkApplicationExecutors__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationExecutors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationExecutors",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SearchSparkApplicationExecutors._get_response(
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
            resp = batches.SearchSparkApplicationExecutorsResponse()
            pb_resp = batches.SearchSparkApplicationExecutorsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_application_executors(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_executors_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SearchSparkApplicationExecutorsResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_executors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationExecutors",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationExecutorStageSummary(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationExecutorStageSummary,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.SearchSparkApplicationExecutorStageSummary"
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
            request: batches.SearchSparkApplicationExecutorStageSummaryRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationExecutorStageSummaryResponse:
            r"""Call the search spark application
            executor stage summary method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationExecutorStageSummaryRequest):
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
                    ~.batches.SearchSparkApplicationExecutorStageSummaryResponse:
                        List of Executors associated with a
                    Spark Application Stage.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationExecutorStageSummary._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_spark_application_executor_stage_summary(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationExecutorStageSummary,
                    "_BaseSearchSparkApplicationExecutorStageSummary__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationExecutorStageSummary",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationExecutorStageSummary",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SearchSparkApplicationExecutorStageSummary._get_response(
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
            resp = batches.SearchSparkApplicationExecutorStageSummaryResponse()
            pb_resp = batches.SearchSparkApplicationExecutorStageSummaryResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = (
                self._interceptor.post_search_spark_application_executor_stage_summary(
                    resp
                )
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_executor_stage_summary_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = batches.SearchSparkApplicationExecutorStageSummaryResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_executor_stage_summary",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationExecutorStageSummary",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationJobs(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationJobs,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SearchSparkApplicationJobs")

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
            request: batches.SearchSparkApplicationJobsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationJobsResponse:
            r"""Call the search spark application
            jobs method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationJobsRequest):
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
                    ~.batches.SearchSparkApplicationJobsResponse:
                        A list of Jobs associated with a
                    Spark Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationJobs._get_http_options()
            request, metadata = self._interceptor.pre_search_spark_application_jobs(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationJobs,
                    "_BaseSearchSparkApplicationJobs__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationJobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationJobs",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                BatchControllerRestTransport._SearchSparkApplicationJobs._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = batches.SearchSparkApplicationJobsResponse()
            pb_resp = batches.SearchSparkApplicationJobsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_application_jobs(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_jobs_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SearchSparkApplicationJobsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_jobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationJobs",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationNativeSqlQueries(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationNativeSqlQueries,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.SearchSparkApplicationNativeSqlQueries"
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
            request: batches.SearchSparkApplicationNativeSqlQueriesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationNativeSqlQueriesResponse:
            r"""Call the search spark application
            native sql queries method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationNativeSqlQueriesRequest):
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
                    ~.batches.SearchSparkApplicationNativeSqlQueriesResponse:
                        List of all Native SQL queries
                    details for a Spark Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationNativeSqlQueries._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_spark_application_native_sql_queries(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationNativeSqlQueries,
                    "_BaseSearchSparkApplicationNativeSqlQueries__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationNativeSqlQueries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationNativeSqlQueries",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SearchSparkApplicationNativeSqlQueries._get_response(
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
            resp = batches.SearchSparkApplicationNativeSqlQueriesResponse()
            pb_resp = batches.SearchSparkApplicationNativeSqlQueriesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_application_native_sql_queries(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_native_sql_queries_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SearchSparkApplicationNativeSqlQueriesResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_native_sql_queries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationNativeSqlQueries",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplications(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplications,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SearchSparkApplications")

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
            request: batches.SearchSparkApplicationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationsResponse:
            r"""Call the search spark applications method over HTTP.

            Args:
                request (~.batches.SearchSparkApplicationsRequest):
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
                ~.batches.SearchSparkApplicationsResponse:
                    A list of summary of Spark
                Applications

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplications._get_http_options()
            request, metadata = self._interceptor.pre_search_spark_applications(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplications,
                    "_BaseSearchSparkApplications__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplications",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplications",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                BatchControllerRestTransport._SearchSparkApplications._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = batches.SearchSparkApplicationsResponse()
            pb_resp = batches.SearchSparkApplicationsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_applications(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_search_spark_applications_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = batches.SearchSparkApplicationsResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_applications",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplications",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationSqlQueries(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationSqlQueries,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SearchSparkApplicationSqlQueries")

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
            request: batches.SearchSparkApplicationSqlQueriesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationSqlQueriesResponse:
            r"""Call the search spark application
            sql queries method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationSqlQueriesRequest):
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
                    ~.batches.SearchSparkApplicationSqlQueriesResponse:
                        List of all queries for a Spark
                    Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationSqlQueries._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_spark_application_sql_queries(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationSqlQueries,
                    "_BaseSearchSparkApplicationSqlQueries__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationSqlQueries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationSqlQueries",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SearchSparkApplicationSqlQueries._get_response(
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
            resp = batches.SearchSparkApplicationSqlQueriesResponse()
            pb_resp = batches.SearchSparkApplicationSqlQueriesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_application_sql_queries(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_sql_queries_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SearchSparkApplicationSqlQueriesResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_sql_queries",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationSqlQueries",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationStageAttempts(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStageAttempts,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.SearchSparkApplicationStageAttempts"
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
            request: batches.SearchSparkApplicationStageAttemptsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationStageAttemptsResponse:
            r"""Call the search spark application
            stage attempts method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationStageAttemptsRequest):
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
                    ~.batches.SearchSparkApplicationStageAttemptsResponse:
                        A list of Stage Attempts for a Stage
                    of a Spark Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStageAttempts._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_spark_application_stage_attempts(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStageAttempts,
                    "_BaseSearchSparkApplicationStageAttempts__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationStageAttempts",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationStageAttempts",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SearchSparkApplicationStageAttempts._get_response(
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
            resp = batches.SearchSparkApplicationStageAttemptsResponse()
            pb_resp = batches.SearchSparkApplicationStageAttemptsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_application_stage_attempts(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_stage_attempts_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SearchSparkApplicationStageAttemptsResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_stage_attempts",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationStageAttempts",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationStageAttemptTasks(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStageAttemptTasks,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.SearchSparkApplicationStageAttemptTasks"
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
            request: batches.SearchSparkApplicationStageAttemptTasksRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationStageAttemptTasksResponse:
            r"""Call the search spark application
            stage attempt tasks method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationStageAttemptTasksRequest):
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
                    ~.batches.SearchSparkApplicationStageAttemptTasksResponse:
                        List of tasks for a stage of a Spark
                    Application

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStageAttemptTasks._get_http_options()
            request, metadata = (
                self._interceptor.pre_search_spark_application_stage_attempt_tasks(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStageAttemptTasks,
                    "_BaseSearchSparkApplicationStageAttemptTasks__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationStageAttemptTasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationStageAttemptTasks",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SearchSparkApplicationStageAttemptTasks._get_response(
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
            resp = batches.SearchSparkApplicationStageAttemptTasksResponse()
            pb_resp = batches.SearchSparkApplicationStageAttemptTasksResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_application_stage_attempt_tasks(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_stage_attempt_tasks_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SearchSparkApplicationStageAttemptTasksResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_stage_attempt_tasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationStageAttemptTasks",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SearchSparkApplicationStages(
        _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStages,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SearchSparkApplicationStages")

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
            request: batches.SearchSparkApplicationStagesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SearchSparkApplicationStagesResponse:
            r"""Call the search spark application
            stages method over HTTP.

                Args:
                    request (~.batches.SearchSparkApplicationStagesRequest):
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
                    ~.batches.SearchSparkApplicationStagesResponse:
                        A list of stages associated with a
                    Spark Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStages._get_http_options()
            request, metadata = self._interceptor.pre_search_spark_application_stages(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSearchSparkApplicationStages,
                    "_BaseSearchSparkApplicationStages__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SearchSparkApplicationStages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationStages",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SearchSparkApplicationStages._get_response(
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
            resp = batches.SearchSparkApplicationStagesResponse()
            pb_resp = batches.SearchSparkApplicationStagesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_search_spark_application_stages(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_search_spark_application_stages_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SearchSparkApplicationStagesResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.search_spark_application_stages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SearchSparkApplicationStages",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSparkApplicationExecutors(
        _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationExecutors,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.SummarizeSparkApplicationExecutors"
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
            request: batches.SummarizeSparkApplicationExecutorsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SummarizeSparkApplicationExecutorsResponse:
            r"""Call the summarize spark
            application executors method over HTTP.

                Args:
                    request (~.batches.SummarizeSparkApplicationExecutorsRequest):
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
                    ~.batches.SummarizeSparkApplicationExecutorsResponse:
                        Consolidated summary of executors for
                    a Spark Application.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationExecutors._get_http_options()
            request, metadata = (
                self._interceptor.pre_summarize_spark_application_executors(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationExecutors,
                    "_BaseSummarizeSparkApplicationExecutors__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SummarizeSparkApplicationExecutors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationExecutors",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SummarizeSparkApplicationExecutors._get_response(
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
            resp = batches.SummarizeSparkApplicationExecutorsResponse()
            pb_resp = batches.SummarizeSparkApplicationExecutorsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_summarize_spark_application_executors(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_spark_application_executors_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SummarizeSparkApplicationExecutorsResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.summarize_spark_application_executors",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationExecutors",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSparkApplicationJobs(
        _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationJobs,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SummarizeSparkApplicationJobs")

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
            request: batches.SummarizeSparkApplicationJobsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SummarizeSparkApplicationJobsResponse:
            r"""Call the summarize spark
            application jobs method over HTTP.

                Args:
                    request (~.batches.SummarizeSparkApplicationJobsRequest):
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
                    ~.batches.SummarizeSparkApplicationJobsResponse:
                        Summary of a Spark Application jobs.
            """

            http_options = _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationJobs._get_http_options()
            request, metadata = self._interceptor.pre_summarize_spark_application_jobs(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationJobs,
                    "_BaseSummarizeSparkApplicationJobs__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SummarizeSparkApplicationJobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationJobs",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SummarizeSparkApplicationJobs._get_response(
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
            resp = batches.SummarizeSparkApplicationJobsResponse()
            pb_resp = batches.SummarizeSparkApplicationJobsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_summarize_spark_application_jobs(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_spark_application_jobs_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SummarizeSparkApplicationJobsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.summarize_spark_application_jobs",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationJobs",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSparkApplicationStageAttemptTasks(
        _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationStageAttemptTasks,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash(
                "BatchControllerRestTransport.SummarizeSparkApplicationStageAttemptTasks"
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
            request: batches.SummarizeSparkApplicationStageAttemptTasksRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SummarizeSparkApplicationStageAttemptTasksResponse:
            r"""Call the summarize spark
            application stage attempt tasks method over HTTP.

                Args:
                    request (~.batches.SummarizeSparkApplicationStageAttemptTasksRequest):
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
                    ~.batches.SummarizeSparkApplicationStageAttemptTasksResponse:
                        Summary of tasks for a Spark
                    Application stage attempt.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationStageAttemptTasks._get_http_options()
            request, metadata = (
                self._interceptor.pre_summarize_spark_application_stage_attempt_tasks(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationStageAttemptTasks,
                    "_BaseSummarizeSparkApplicationStageAttemptTasks__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SummarizeSparkApplicationStageAttemptTasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationStageAttemptTasks",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SummarizeSparkApplicationStageAttemptTasks._get_response(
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
            resp = batches.SummarizeSparkApplicationStageAttemptTasksResponse()
            pb_resp = batches.SummarizeSparkApplicationStageAttemptTasksResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = (
                self._interceptor.post_summarize_spark_application_stage_attempt_tasks(
                    resp
                )
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_spark_application_stage_attempt_tasks_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = batches.SummarizeSparkApplicationStageAttemptTasksResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.summarize_spark_application_stage_attempt_tasks",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationStageAttemptTasks",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SummarizeSparkApplicationStages(
        _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationStages,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SummarizeSparkApplicationStages")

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
            request: batches.SummarizeSparkApplicationStagesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> batches.SummarizeSparkApplicationStagesResponse:
            r"""Call the summarize spark
            application stages method over HTTP.

                Args:
                    request (~.batches.SummarizeSparkApplicationStagesRequest):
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
                    ~.batches.SummarizeSparkApplicationStagesResponse:
                        Summary of a Spark Application
                    stages.

            """

            http_options = _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationStages._get_http_options()
            request, metadata = (
                self._interceptor.pre_summarize_spark_application_stages(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSummarizeSparkApplicationStages,
                    "_BaseSummarizeSparkApplicationStages__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SummarizeSparkApplicationStages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationStages",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SummarizeSparkApplicationStages._get_response(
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
            resp = batches.SummarizeSparkApplicationStagesResponse()
            pb_resp = batches.SummarizeSparkApplicationStagesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_summarize_spark_application_stages(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_summarize_spark_application_stages_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        batches.SummarizeSparkApplicationStagesResponse.to_json(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerClient.summarize_spark_application_stages",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SummarizeSparkApplicationStages",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def access_spark_application(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationRequest], batches.AccessSparkApplicationResponse
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplication(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_environment_info(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationEnvironmentInfoRequest],
        batches.AccessSparkApplicationEnvironmentInfoResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationEnvironmentInfo(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_job(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationJobRequest],
        batches.AccessSparkApplicationJobResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationJob(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_native_build_info(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationNativeBuildInfoRequest],
        batches.AccessSparkApplicationNativeBuildInfoResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationNativeBuildInfo(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_native_sql_query(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationNativeSqlQueryRequest],
        batches.AccessSparkApplicationNativeSqlQueryResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationNativeSqlQuery(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_sql_query(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationSqlQueryRequest],
        batches.AccessSparkApplicationSqlQueryResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationSqlQuery(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_sql_spark_plan_graph(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationSqlSparkPlanGraphRequest],
        batches.AccessSparkApplicationSqlSparkPlanGraphResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationSqlSparkPlanGraph(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_stage_attempt(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationStageAttemptRequest],
        batches.AccessSparkApplicationStageAttemptResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationStageAttempt(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def access_spark_application_stage_rdd_operation_graph(
        self,
    ) -> Callable[
        [batches.AccessSparkApplicationStageRddOperationGraphRequest],
        batches.AccessSparkApplicationStageRddOperationGraphResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._AccessSparkApplicationStageRddOperationGraph(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_batch(
        self,
    ) -> Callable[[batches.CreateBatchRequest], operations_pb2.Operation]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateBatch(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def delete_batch(self) -> Callable[[batches.DeleteBatchRequest], empty_pb2.Empty]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._DeleteBatch(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_batch(self) -> Callable[[batches.GetBatchRequest], batches.Batch]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetBatch(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_batches(
        self,
    ) -> Callable[[batches.ListBatchesRequest], batches.ListBatchesResponse]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListBatches(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_executors(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationExecutorsRequest],
        batches.SearchSparkApplicationExecutorsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationExecutors(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_executor_stage_summary(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationExecutorStageSummaryRequest],
        batches.SearchSparkApplicationExecutorStageSummaryResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationExecutorStageSummary(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_jobs(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationJobsRequest],
        batches.SearchSparkApplicationJobsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationJobs(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_native_sql_queries(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationNativeSqlQueriesRequest],
        batches.SearchSparkApplicationNativeSqlQueriesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationNativeSqlQueries(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_applications(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationsRequest],
        batches.SearchSparkApplicationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplications(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_sql_queries(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationSqlQueriesRequest],
        batches.SearchSparkApplicationSqlQueriesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationSqlQueries(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_stage_attempts(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationStageAttemptsRequest],
        batches.SearchSparkApplicationStageAttemptsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationStageAttempts(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationStageAttemptTasksRequest],
        batches.SearchSparkApplicationStageAttemptTasksResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationStageAttemptTasks(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def search_spark_application_stages(
        self,
    ) -> Callable[
        [batches.SearchSparkApplicationStagesRequest],
        batches.SearchSparkApplicationStagesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SearchSparkApplicationStages(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_spark_application_executors(
        self,
    ) -> Callable[
        [batches.SummarizeSparkApplicationExecutorsRequest],
        batches.SummarizeSparkApplicationExecutorsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSparkApplicationExecutors(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_spark_application_jobs(
        self,
    ) -> Callable[
        [batches.SummarizeSparkApplicationJobsRequest],
        batches.SummarizeSparkApplicationJobsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSparkApplicationJobs(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [batches.SummarizeSparkApplicationStageAttemptTasksRequest],
        batches.SummarizeSparkApplicationStageAttemptTasksResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSparkApplicationStageAttemptTasks(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def summarize_spark_application_stages(
        self,
    ) -> Callable[
        [batches.SummarizeSparkApplicationStagesRequest],
        batches.SummarizeSparkApplicationStagesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SummarizeSparkApplicationStages(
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
        _BaseBatchControllerRestTransport._BaseGetIamPolicy, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.GetIamPolicy")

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

            http_options = (
                _BaseBatchControllerRestTransport._BaseGetIamPolicy._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_iam_policy(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseGetIamPolicy,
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.GetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "GetIamPolicy",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._GetIamPolicy._get_response(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerAsyncClient.GetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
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
        _BaseBatchControllerRestTransport._BaseSetIamPolicy, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.SetIamPolicy")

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

            http_options = (
                _BaseBatchControllerRestTransport._BaseSetIamPolicy._get_http_options()
            )
            request, metadata = self._interceptor.pre_set_iam_policy(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseSetIamPolicy,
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.SetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "SetIamPolicy",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._SetIamPolicy._get_response(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerAsyncClient.SetIamPolicy",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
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
        _BaseBatchControllerRestTransport._BaseTestIamPermissions,
        BatchControllerRestStub,
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.TestIamPermissions")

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

            http_options = _BaseBatchControllerRestTransport._BaseTestIamPermissions._get_http_options()
            request, metadata = self._interceptor.pre_test_iam_permissions(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseTestIamPermissions,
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.TestIamPermissions",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "TestIamPermissions",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._TestIamPermissions._get_response(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerAsyncClient.TestIamPermissions",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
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
        _BaseBatchControllerRestTransport._BaseCancelOperation, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.CancelOperation")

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

            http_options = _BaseBatchControllerRestTransport._BaseCancelOperation._get_http_options()
            request, metadata = self._interceptor.pre_cancel_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseCancelOperation,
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.CancelOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "CancelOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._CancelOperation._get_response(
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
        _BaseBatchControllerRestTransport._BaseDeleteOperation, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.DeleteOperation")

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

            http_options = _BaseBatchControllerRestTransport._BaseDeleteOperation._get_http_options()
            request, metadata = self._interceptor.pre_delete_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseDeleteOperation,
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.DeleteOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "DeleteOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._DeleteOperation._get_response(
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
        _BaseBatchControllerRestTransport._BaseGetOperation, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.GetOperation")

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

            http_options = (
                _BaseBatchControllerRestTransport._BaseGetOperation._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_operation(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseGetOperation,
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.GetOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "GetOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._GetOperation._get_response(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerAsyncClient.GetOperation",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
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
        _BaseBatchControllerRestTransport._BaseListOperations, BatchControllerRestStub
    ):
        def __hash__(self):
            return hash("BatchControllerRestTransport.ListOperations")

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

            http_options = _BaseBatchControllerRestTransport._BaseListOperations._get_http_options()
            request, metadata = self._interceptor.pre_list_operations(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseBatchControllerRestTransport._BaseListOperations,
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
                    f"Sending request for google.cloud.dataproc_v1.BatchControllerClient.ListOperations",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
                        "rpcName": "ListOperations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = BatchControllerRestTransport._ListOperations._get_response(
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
                    "Received response for google.cloud.dataproc_v1.BatchControllerAsyncClient.ListOperations",
                    extra={
                        "serviceName": "google.cloud.dataproc.v1.BatchController",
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


__all__ = ("BatchControllerRestTransport",)
