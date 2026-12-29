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
import json
import logging as std_logging
import pickle
import warnings
from typing import (
    TYPE_CHECKING,
    Awaitable,
    Callable,
    Dict,
    Optional,
    Sequence,
    Tuple,
    Union,
)

import google.protobuf.message
import grpc  # type: ignore
import proto  # type: ignore
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, grpc_helpers_async, operations_v1
from google.api_core import retry_async as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.transport.grpc import SslCredentials  # type: ignore
from google.iam.v1 import (
    iam_policy_pb2,  # type: ignore
    policy_pb2,  # type: ignore
)
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.cloud.dataproc_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.dataproc_v1._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.dataproc_v1.types import sessions

from .base import DEFAULT_CLIENT_INFO, SessionControllerTransport
from .grpc import SessionControllerGrpcTransport

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = std_logging.getLogger(__name__)


class _LoggingClientAIOInterceptor(
    grpc.aio.UnaryUnaryClientInterceptor
):  # pragma: NO COVER
    async def intercept_unary_unary(self, continuation, client_call_details, request):
        logging_enabled = CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
            std_logging.DEBUG
        )
        if logging_enabled:  # pragma: NO COVER
            request_metadata = client_call_details.metadata
            if isinstance(request, proto.Message):
                request_payload = type(request).to_json(request)
            elif isinstance(request, google.protobuf.message.Message):
                request_payload = MessageToJson(request)
            else:
                request_payload = f"{type(request).__name__}: {pickle.dumps(request)!r}"

            request_metadata = {
                key: value.decode("utf-8") if isinstance(value, bytes) else value
                for key, value in request_metadata
            }
            grpc_request = {
                "payload": request_payload,
                "requestMethod": "grpc",
                "metadata": dict(request_metadata),
            }
            _LOGGER.debug(
                f"Sending request for {client_call_details.method}",
                extra={
                    "serviceName": "google.cloud.dataproc.v1.SessionController",
                    "rpcName": str(client_call_details.method),
                    "request": grpc_request,
                    "metadata": grpc_request["metadata"],
                },
            )
        response = await continuation(client_call_details, request)
        if logging_enabled:  # pragma: NO COVER
            response_metadata = await response.trailing_metadata()
            # Convert gRPC metadata `<class 'grpc.aio._metadata.Metadata'>` to list of tuples
            metadata = (
                dict([(k, str(v)) for k, v in response_metadata])
                if response_metadata
                else None
            )
            result = await response
            if isinstance(result, proto.Message):
                response_payload = type(result).to_json(result)
            elif isinstance(result, google.protobuf.message.Message):
                response_payload = MessageToJson(result)
            else:
                response_payload = f"{type(result).__name__}: {pickle.dumps(result)!r}"
            grpc_response = {
                "payload": response_payload,
                "metadata": metadata,
                "status": "OK",
            }
            _LOGGER.debug(
                f"Received response to rpc {client_call_details.method}.",
                extra={
                    "serviceName": "google.cloud.dataproc.v1.SessionController",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class SessionControllerGrpcAsyncIOTransport(SessionControllerTransport):
    """gRPC AsyncIO backend transport for SessionController.

    The ``SessionController`` provides methods to manage interactive
    sessions.

    This class defines the same methods as the primary client, so the
    primary client can load the underlying transport implementation
    and call it.

    It sends protocol buffers over the wire using gRPC (which is built on
    top of HTTP/2); the ``grpcio`` package must be installed.
    """

    _grpc_channel: aio.Channel
    _stubs: Dict[str, Callable] = {}

    @classmethod
    def create_channel(
        cls,
        host: str = "dataproc.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        quota_project_id: Optional[str] = None,
        **kwargs,
    ) -> aio.Channel:
        """Create and return a gRPC AsyncIO channel object.
        Args:
            host (Optional[str]): The host for the channel to use.
            credentials (Optional[~.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify this application to the service. If
                none are specified, the client will attempt to ascertain
                the credentials from the environment.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`. This argument will be
                removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A optional list of scopes needed for this
                service. These are only used when credentials are not specified and
                are passed to :func:`google.auth.default`.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            kwargs (Optional[dict]): Keyword arguments, which are passed to the
                channel creation.
        Returns:
            aio.Channel: A gRPC AsyncIO channel object.
        """

        return grpc_helpers_async.create_channel(
            host,
            credentials=credentials,
            credentials_file=credentials_file,
            quota_project_id=quota_project_id,
            default_scopes=cls.AUTH_SCOPES,
            scopes=scopes,
            default_host=cls.DEFAULT_HOST,
            **kwargs,
        )

    def __init__(
        self,
        *,
        host: str = "dataproc.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        channel: Optional[Union[aio.Channel, Callable[..., aio.Channel]]] = None,
        api_mtls_endpoint: Optional[str] = None,
        client_cert_source: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        ssl_channel_credentials: Optional[grpc.ChannelCredentials] = None,
        client_cert_source_for_mtls: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        api_audience: Optional[str] = None,
        interceptors: Optional[
            Sequence[Union[aio.ClientInterceptor, Callable[..., aio.ClientInterceptor]]]
        ] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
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
                This argument is ignored if a ``channel`` instance is provided.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is ignored if a ``channel`` instance is provided.
                This argument will be removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A optional list of scopes needed for this
                service. These are only used when credentials are not specified and
                are passed to :func:`google.auth.default`.
            channel (Optional[Union[aio.Channel, Callable[..., aio.Channel]]]):
                A ``Channel`` instance through which to make calls, or a Callable
                that constructs and returns one. If set to None, ``self.create_channel``
                is used to create the channel. If a Callable is given, it will be called
                with the same arguments as used in ``self.create_channel``.
            api_mtls_endpoint (Optional[str]): Deprecated. The mutual TLS endpoint.
                If provided, it overrides the ``host`` argument and tries to create
                a mutual TLS channel with client SSL credentials from
                ``client_cert_source`` or application default SSL credentials.
            client_cert_source (Optional[Callable[[], Tuple[bytes, bytes]]]):
                Deprecated. A callback to provide client SSL certificate bytes and
                private key bytes, both in PEM format. It is ignored if
                ``api_mtls_endpoint`` is None.
            ssl_channel_credentials (grpc.ChannelCredentials): SSL credentials
                for the grpc channel. It is ignored if a ``channel`` instance is provided.
            client_cert_source_for_mtls (Optional[Callable[[], Tuple[bytes, bytes]]]):
                A callback to provide client certificate bytes and private key bytes,
                both in PEM format. It is used to configure a mutual TLS channel. It is
                ignored if a ``channel`` instance or ``ssl_channel_credentials`` is provided.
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
            interceptors (Optional[Sequence[Union[aio.ClientInterceptor, Callable[..., aio.ClientInterceptor]]]]):
                Additional interceptors (or callables that apply interceptors) to apply to the
                gRPC channel.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.

        Raises:
            google.auth.exceptions.MutualTlsChannelError: If mutual TLS transport
              creation failed for any reason.
          google.api_core.exceptions.DuplicateCredentialArgs: If both ``credentials``
              and ``credentials_file`` are passed.
        """
        self._grpc_channel = None
        self._ssl_channel_credentials = ssl_channel_credentials
        self._stubs: Dict[str, Callable] = {}
        self._operations_client: Optional[operations_v1.OperationsAsyncClient] = None

        if api_mtls_endpoint:
            warnings.warn("api_mtls_endpoint is deprecated", DeprecationWarning)
        if client_cert_source:
            warnings.warn("client_cert_source is deprecated", DeprecationWarning)

        if isinstance(channel, aio.Channel):
            # Ignore credentials if a channel was passed.
            credentials = None
            self._ignore_credentials = True
            # If a channel was explicitly provided, set it.
            self._grpc_channel = channel
            self._user_provided_channel = True
            self._ssl_channel_credentials = None
        else:
            if api_mtls_endpoint:
                host = api_mtls_endpoint

                # Create SSL credentials with client_cert_source or application
                # default SSL credentials.
                if client_cert_source:
                    cert, key = client_cert_source()
                    self._ssl_channel_credentials = grpc.ssl_channel_credentials(
                        certificate_chain=cert, private_key=key
                    )
                else:
                    self._ssl_channel_credentials = SslCredentials().ssl_credentials

            else:
                if client_cert_source_for_mtls and not ssl_channel_credentials:
                    cert, key = client_cert_source_for_mtls()
                    self._ssl_channel_credentials = grpc.ssl_channel_credentials(
                        certificate_chain=cert, private_key=key
                    )

        # The base transport sets the host, credentials and scopes
        super().__init__(
            host=host,
            credentials=credentials,
            credentials_file=credentials_file,
            scopes=scopes,
            quota_project_id=quota_project_id,
            client_info=client_info,
            always_use_jwt_access=always_use_jwt_access,
            api_audience=api_audience,
            client_options=client_options,
        )

        if not self._grpc_channel:
            # initialize with the provided callable or the default channel
            channel_init = channel or type(self).create_channel
            self._grpc_channel = channel_init(
                self._host,
                # use the credentials which are saved
                credentials=self._credentials,
                # Set ``credentials_file`` to ``None`` here as
                # the credentials that we saved earlier should be used.
                credentials_file=None,
                scopes=self._scopes,
                ssl_credentials=self._ssl_channel_credentials,
                quota_project_id=quota_project_id,
                options=[
                    ("grpc.max_send_message_length", -1),
                    ("grpc.max_receive_message_length", -1),
                ],
            )

        # Wrap channel with user-specified and logging interceptors.
        channel_interceptors = list(interceptors) if interceptors else []
        self._interceptor = _LoggingClientAIOInterceptor()
        channel_interceptors.append(self._interceptor)
        self._grpc_channel = apply_async_channel_interceptors(
            self._grpc_channel, channel_interceptors
        )

        # Configure OpenTelemetry tracing and span suppression on the channel.
        if _observability is not None and hasattr(
            _observability, "apply_otel_async_channel_interceptors"
        ):
            # NOTE: Coverage tool ignores async interceptors in environments running
            # legacy google-api-core (< 2.36.0) where OpenTelemetry is unavailable.
            # TODO (Issue #18657): Remove once lowest constraints require google-api-core >= v2.43.0.
            _otel_interceptor_kwargs = (
                {"default_host": self._default_host} if _SUPPORTS_DEFAULT_HOST else {}
            )  # pragma: NO COVER
            self._grpc_channel = _observability.apply_otel_async_channel_interceptors(
                self._grpc_channel, self._client_options, **_otel_interceptor_kwargs
            )  # pragma: NO COVER

        self._logged_channel = self._grpc_channel
        # Wrap messages. This must be done after self._logged_channel exists
        self._prep_wrapped_messages(client_info)

    @property
    def grpc_channel(self) -> aio.Channel:
        """Create the channel designed to connect to this service.

        This property caches on the instance; repeated calls return
        the same channel.
        """
        # Return the channel from cache.
        return self._grpc_channel

    @property
    def operations_client(self) -> operations_v1.OperationsAsyncClient:
        """Create the client designed to process long-running operations.

        This property caches on the instance; repeated calls return the same
        client.
        """
        # Quick check: Only create a new client if we do not already have one.
        if self._operations_client is None:
            self._operations_client = operations_v1.OperationsAsyncClient(
                self._logged_channel
            )

        # Return the client from cache.
        return self._operations_client

    @property
    def create_session(
        self,
    ) -> Callable[[sessions.CreateSessionRequest], Awaitable[operations_pb2.Operation]]:
        r"""Return a callable for the create session method over gRPC.

        Create an interactive session asynchronously.

        Returns:
            Callable[[~.CreateSessionRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_session" not in self._stubs:
            self._stubs["create_session"] = self._logged_channel.unary_unary(
                "/google.cloud.dataproc.v1.SessionController/CreateSession",
                request_serializer=sessions.CreateSessionRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_session"]

    @property
    def get_session(
        self,
    ) -> Callable[[sessions.GetSessionRequest], Awaitable[sessions.Session]]:
        r"""Return a callable for the get session method over gRPC.

        Gets the resource representation for an interactive
        session.

        Returns:
            Callable[[~.GetSessionRequest],
                    Awaitable[~.Session]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_session" not in self._stubs:
            self._stubs["get_session"] = self._logged_channel.unary_unary(
                "/google.cloud.dataproc.v1.SessionController/GetSession",
                request_serializer=sessions.GetSessionRequest.serialize,
                response_deserializer=sessions.Session.deserialize,
            )
        return self._stubs["get_session"]

    @property
    def list_sessions(
        self,
    ) -> Callable[
        [sessions.ListSessionsRequest], Awaitable[sessions.ListSessionsResponse]
    ]:
        r"""Return a callable for the list sessions method over gRPC.

        Lists interactive sessions.

        Returns:
            Callable[[~.ListSessionsRequest],
                    Awaitable[~.ListSessionsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_sessions" not in self._stubs:
            self._stubs["list_sessions"] = self._logged_channel.unary_unary(
                "/google.cloud.dataproc.v1.SessionController/ListSessions",
                request_serializer=sessions.ListSessionsRequest.serialize,
                response_deserializer=sessions.ListSessionsResponse.deserialize,
            )
        return self._stubs["list_sessions"]

    @property
    def terminate_session(
        self,
    ) -> Callable[
        [sessions.TerminateSessionRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the terminate session method over gRPC.

        Terminates the interactive session.

        Returns:
            Callable[[~.TerminateSessionRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "terminate_session" not in self._stubs:
            self._stubs["terminate_session"] = self._logged_channel.unary_unary(
                "/google.cloud.dataproc.v1.SessionController/TerminateSession",
                request_serializer=sessions.TerminateSessionRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["terminate_session"]

    @property
    def delete_session(
        self,
    ) -> Callable[[sessions.DeleteSessionRequest], Awaitable[operations_pb2.Operation]]:
        r"""Return a callable for the delete session method over gRPC.

        Deletes the interactive session resource. If the
        session is not in terminal state, it is terminated, and
        then deleted.

        Returns:
            Callable[[~.DeleteSessionRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_session" not in self._stubs:
            self._stubs["delete_session"] = self._logged_channel.unary_unary(
                "/google.cloud.dataproc.v1.SessionController/DeleteSession",
                request_serializer=sessions.DeleteSessionRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_session"]

    @property
    def search_session_spark_applications(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationsRequest],
        Awaitable[sessions.SearchSessionSparkApplicationsResponse],
    ]:
        r"""Return a callable for the search session spark
        applications method over gRPC.

        Obtain high level information and list of Spark
        Applications corresponding to a session

        Returns:
            Callable[[~.SearchSessionSparkApplicationsRequest],
                    Awaitable[~.SearchSessionSparkApplicationsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_applications" not in self._stubs:
            self._stubs["search_session_spark_applications"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplications",
                    request_serializer=sessions.SearchSessionSparkApplicationsRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationsResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_applications"]

    @property
    def access_session_spark_application(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationRequest],
        Awaitable[sessions.AccessSessionSparkApplicationResponse],
    ]:
        r"""Return a callable for the access session spark
        application method over gRPC.

        Obtain high level information corresponding to a
        single Spark Application.

        Returns:
            Callable[[~.AccessSessionSparkApplicationRequest],
                    Awaitable[~.AccessSessionSparkApplicationResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application" not in self._stubs:
            self._stubs["access_session_spark_application"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplication",
                    request_serializer=sessions.AccessSessionSparkApplicationRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application"]

    @property
    def search_session_spark_application_jobs(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationJobsRequest],
        Awaitable[sessions.SearchSessionSparkApplicationJobsResponse],
    ]:
        r"""Return a callable for the search session spark
        application jobs method over gRPC.

        Obtain list of spark jobs corresponding to a Spark
        Application.

        Returns:
            Callable[[~.SearchSessionSparkApplicationJobsRequest],
                    Awaitable[~.SearchSessionSparkApplicationJobsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_jobs" not in self._stubs:
            self._stubs["search_session_spark_application_jobs"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationJobs",
                    request_serializer=sessions.SearchSessionSparkApplicationJobsRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationJobsResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_jobs"]

    @property
    def access_session_spark_application_job(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationJobRequest],
        Awaitable[sessions.AccessSessionSparkApplicationJobResponse],
    ]:
        r"""Return a callable for the access session spark
        application job method over gRPC.

        Obtain data corresponding to a spark job for a Spark
        Application.

        Returns:
            Callable[[~.AccessSessionSparkApplicationJobRequest],
                    Awaitable[~.AccessSessionSparkApplicationJobResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application_job" not in self._stubs:
            self._stubs["access_session_spark_application_job"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationJob",
                    request_serializer=sessions.AccessSessionSparkApplicationJobRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationJobResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application_job"]

    @property
    def search_session_spark_application_stages(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStagesRequest],
        Awaitable[sessions.SearchSessionSparkApplicationStagesResponse],
    ]:
        r"""Return a callable for the search session spark
        application stages method over gRPC.

        Obtain data corresponding to stages for a Spark
        Application.

        Returns:
            Callable[[~.SearchSessionSparkApplicationStagesRequest],
                    Awaitable[~.SearchSessionSparkApplicationStagesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_stages" not in self._stubs:
            self._stubs["search_session_spark_application_stages"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationStages",
                    request_serializer=sessions.SearchSessionSparkApplicationStagesRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationStagesResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_stages"]

    @property
    def search_session_spark_application_stage_attempts(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStageAttemptsRequest],
        Awaitable[sessions.SearchSessionSparkApplicationStageAttemptsResponse],
    ]:
        r"""Return a callable for the search session spark
        application stage attempts method over gRPC.

        Obtain data corresponding to a spark stage attempts
        for a Spark Application.

        Returns:
            Callable[[~.SearchSessionSparkApplicationStageAttemptsRequest],
                    Awaitable[~.SearchSessionSparkApplicationStageAttemptsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_stage_attempts" not in self._stubs:
            self._stubs["search_session_spark_application_stage_attempts"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationStageAttempts",
                    request_serializer=sessions.SearchSessionSparkApplicationStageAttemptsRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationStageAttemptsResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_stage_attempts"]

    @property
    def access_session_spark_application_stage_attempt(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationStageAttemptRequest],
        Awaitable[sessions.AccessSessionSparkApplicationStageAttemptResponse],
    ]:
        r"""Return a callable for the access session spark
        application stage attempt method over gRPC.

        Obtain data corresponding to a spark stage attempt
        for a Spark Application.

        Returns:
            Callable[[~.AccessSessionSparkApplicationStageAttemptRequest],
                    Awaitable[~.AccessSessionSparkApplicationStageAttemptResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application_stage_attempt" not in self._stubs:
            self._stubs["access_session_spark_application_stage_attempt"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationStageAttempt",
                    request_serializer=sessions.AccessSessionSparkApplicationStageAttemptRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationStageAttemptResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application_stage_attempt"]

    @property
    def search_session_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationStageAttemptTasksRequest],
        Awaitable[sessions.SearchSessionSparkApplicationStageAttemptTasksResponse],
    ]:
        r"""Return a callable for the search session spark
        application stage attempt tasks method over gRPC.

        Obtain data corresponding to tasks for a spark stage
        attempt for a Spark Application.

        Returns:
            Callable[[~.SearchSessionSparkApplicationStageAttemptTasksRequest],
                    Awaitable[~.SearchSessionSparkApplicationStageAttemptTasksResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_stage_attempt_tasks" not in self._stubs:
            self._stubs["search_session_spark_application_stage_attempt_tasks"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationStageAttemptTasks",
                    request_serializer=sessions.SearchSessionSparkApplicationStageAttemptTasksRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationStageAttemptTasksResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_stage_attempt_tasks"]

    @property
    def search_session_spark_application_executors(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationExecutorsRequest],
        Awaitable[sessions.SearchSessionSparkApplicationExecutorsResponse],
    ]:
        r"""Return a callable for the search session spark
        application executors method over gRPC.

        Obtain data corresponding to executors for a Spark
        Application.

        Returns:
            Callable[[~.SearchSessionSparkApplicationExecutorsRequest],
                    Awaitable[~.SearchSessionSparkApplicationExecutorsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_executors" not in self._stubs:
            self._stubs["search_session_spark_application_executors"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationExecutors",
                    request_serializer=sessions.SearchSessionSparkApplicationExecutorsRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationExecutorsResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_executors"]

    @property
    def search_session_spark_application_executor_stage_summary(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest],
        Awaitable[sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse],
    ]:
        r"""Return a callable for the search session spark
        application executor stage summary method over gRPC.

        Obtain executor summary with respect to a spark stage
        attempt.

        Returns:
            Callable[[~.SearchSessionSparkApplicationExecutorStageSummaryRequest],
                    Awaitable[~.SearchSessionSparkApplicationExecutorStageSummaryResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_executor_stage_summary" not in self._stubs:
            self._stubs["search_session_spark_application_executor_stage_summary"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationExecutorStageSummary",
                    request_serializer=sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_executor_stage_summary"]

    @property
    def search_session_spark_application_sql_queries(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationSqlQueriesRequest],
        Awaitable[sessions.SearchSessionSparkApplicationSqlQueriesResponse],
    ]:
        r"""Return a callable for the search session spark
        application sql queries method over gRPC.

        Obtain data corresponding to SQL Queries for a Spark
        Application.

        Returns:
            Callable[[~.SearchSessionSparkApplicationSqlQueriesRequest],
                    Awaitable[~.SearchSessionSparkApplicationSqlQueriesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_sql_queries" not in self._stubs:
            self._stubs["search_session_spark_application_sql_queries"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationSqlQueries",
                    request_serializer=sessions.SearchSessionSparkApplicationSqlQueriesRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationSqlQueriesResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_sql_queries"]

    @property
    def access_session_spark_application_sql_query(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationSqlQueryRequest],
        Awaitable[sessions.AccessSessionSparkApplicationSqlQueryResponse],
    ]:
        r"""Return a callable for the access session spark
        application sql query method over gRPC.

        Obtain data corresponding to a particular SQL Query
        for a Spark Application.

        Returns:
            Callable[[~.AccessSessionSparkApplicationSqlQueryRequest],
                    Awaitable[~.AccessSessionSparkApplicationSqlQueryResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application_sql_query" not in self._stubs:
            self._stubs["access_session_spark_application_sql_query"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationSqlQuery",
                    request_serializer=sessions.AccessSessionSparkApplicationSqlQueryRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationSqlQueryResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application_sql_query"]

    @property
    def access_session_spark_application_sql_spark_plan_graph(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest],
        Awaitable[sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse],
    ]:
        r"""Return a callable for the access session spark
        application sql spark plan graph method over gRPC.

        Obtain Spark Plan Graph for a Spark Application SQL
        execution. Limits the number of clusters returned as
        part of the graph to 10000.

        Returns:
            Callable[[~.AccessSessionSparkApplicationSqlSparkPlanGraphRequest],
                    Awaitable[~.AccessSessionSparkApplicationSqlSparkPlanGraphResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application_sql_spark_plan_graph" not in self._stubs:
            self._stubs["access_session_spark_application_sql_spark_plan_graph"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationSqlSparkPlanGraph",
                    request_serializer=sessions.AccessSessionSparkApplicationSqlSparkPlanGraphRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationSqlSparkPlanGraphResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application_sql_spark_plan_graph"]

    @property
    def access_session_spark_application_stage_rdd_operation_graph(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest],
        Awaitable[sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse],
    ]:
        r"""Return a callable for the access session spark
        application stage rdd operation graph method over gRPC.

        Obtain RDD operation graph for a Spark Application
        Stage. Limits the number of clusters returned as part of
        the graph to 10000.

        Returns:
            Callable[[~.AccessSessionSparkApplicationStageRddOperationGraphRequest],
                    Awaitable[~.AccessSessionSparkApplicationStageRddOperationGraphResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if (
            "access_session_spark_application_stage_rdd_operation_graph"
            not in self._stubs
        ):
            self._stubs[
                "access_session_spark_application_stage_rdd_operation_graph"
            ] = self._logged_channel.unary_unary(
                "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationStageRddOperationGraph",
                request_serializer=sessions.AccessSessionSparkApplicationStageRddOperationGraphRequest.serialize,
                response_deserializer=sessions.AccessSessionSparkApplicationStageRddOperationGraphResponse.deserialize,
            )
        return self._stubs["access_session_spark_application_stage_rdd_operation_graph"]

    @property
    def access_session_spark_application_environment_info(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationEnvironmentInfoRequest],
        Awaitable[sessions.AccessSessionSparkApplicationEnvironmentInfoResponse],
    ]:
        r"""Return a callable for the access session spark
        application environment info method over gRPC.

        Obtain environment details for a Spark Application

        Returns:
            Callable[[~.AccessSessionSparkApplicationEnvironmentInfoRequest],
                    Awaitable[~.AccessSessionSparkApplicationEnvironmentInfoResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application_environment_info" not in self._stubs:
            self._stubs["access_session_spark_application_environment_info"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationEnvironmentInfo",
                    request_serializer=sessions.AccessSessionSparkApplicationEnvironmentInfoRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationEnvironmentInfoResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application_environment_info"]

    @property
    def summarize_session_spark_application_jobs(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationJobsRequest],
        Awaitable[sessions.SummarizeSessionSparkApplicationJobsResponse],
    ]:
        r"""Return a callable for the summarize session spark
        application jobs method over gRPC.

        Obtain summary of Jobs for a Spark Application

        Returns:
            Callable[[~.SummarizeSessionSparkApplicationJobsRequest],
                    Awaitable[~.SummarizeSessionSparkApplicationJobsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "summarize_session_spark_application_jobs" not in self._stubs:
            self._stubs["summarize_session_spark_application_jobs"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationJobs",
                    request_serializer=sessions.SummarizeSessionSparkApplicationJobsRequest.serialize,
                    response_deserializer=sessions.SummarizeSessionSparkApplicationJobsResponse.deserialize,
                )
            )
        return self._stubs["summarize_session_spark_application_jobs"]

    @property
    def summarize_session_spark_application_stages(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationStagesRequest],
        Awaitable[sessions.SummarizeSessionSparkApplicationStagesResponse],
    ]:
        r"""Return a callable for the summarize session spark
        application stages method over gRPC.

        Obtain summary of Stages for a Spark Application

        Returns:
            Callable[[~.SummarizeSessionSparkApplicationStagesRequest],
                    Awaitable[~.SummarizeSessionSparkApplicationStagesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "summarize_session_spark_application_stages" not in self._stubs:
            self._stubs["summarize_session_spark_application_stages"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationStages",
                    request_serializer=sessions.SummarizeSessionSparkApplicationStagesRequest.serialize,
                    response_deserializer=sessions.SummarizeSessionSparkApplicationStagesResponse.deserialize,
                )
            )
        return self._stubs["summarize_session_spark_application_stages"]

    @property
    def summarize_session_spark_application_stage_attempt_tasks(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest],
        Awaitable[sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse],
    ]:
        r"""Return a callable for the summarize session spark
        application stage attempt tasks method over gRPC.

        Obtain summary of Tasks for a Spark Application Stage
        Attempt

        Returns:
            Callable[[~.SummarizeSessionSparkApplicationStageAttemptTasksRequest],
                    Awaitable[~.SummarizeSessionSparkApplicationStageAttemptTasksResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "summarize_session_spark_application_stage_attempt_tasks" not in self._stubs:
            self._stubs["summarize_session_spark_application_stage_attempt_tasks"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationStageAttemptTasks",
                    request_serializer=sessions.SummarizeSessionSparkApplicationStageAttemptTasksRequest.serialize,
                    response_deserializer=sessions.SummarizeSessionSparkApplicationStageAttemptTasksResponse.deserialize,
                )
            )
        return self._stubs["summarize_session_spark_application_stage_attempt_tasks"]

    @property
    def summarize_session_spark_application_executors(
        self,
    ) -> Callable[
        [sessions.SummarizeSessionSparkApplicationExecutorsRequest],
        Awaitable[sessions.SummarizeSessionSparkApplicationExecutorsResponse],
    ]:
        r"""Return a callable for the summarize session spark
        application executors method over gRPC.

        Obtain summary of Executor Summary for a Spark
        Application

        Returns:
            Callable[[~.SummarizeSessionSparkApplicationExecutorsRequest],
                    Awaitable[~.SummarizeSessionSparkApplicationExecutorsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "summarize_session_spark_application_executors" not in self._stubs:
            self._stubs["summarize_session_spark_application_executors"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationExecutors",
                    request_serializer=sessions.SummarizeSessionSparkApplicationExecutorsRequest.serialize,
                    response_deserializer=sessions.SummarizeSessionSparkApplicationExecutorsResponse.deserialize,
                )
            )
        return self._stubs["summarize_session_spark_application_executors"]

    @property
    def search_session_spark_application_native_sql_queries(
        self,
    ) -> Callable[
        [sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest],
        Awaitable[sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse],
    ]:
        r"""Return a callable for the search session spark
        application native sql queries method over gRPC.

        Obtain data corresponding to Native SQL Queries for a
        Spark Application.

        Returns:
            Callable[[~.SearchSessionSparkApplicationNativeSqlQueriesRequest],
                    Awaitable[~.SearchSessionSparkApplicationNativeSqlQueriesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_session_spark_application_native_sql_queries" not in self._stubs:
            self._stubs["search_session_spark_application_native_sql_queries"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationNativeSqlQueries",
                    request_serializer=sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest.serialize,
                    response_deserializer=sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse.deserialize,
                )
            )
        return self._stubs["search_session_spark_application_native_sql_queries"]

    @property
    def access_session_spark_application_native_sql_query(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationNativeSqlQueryRequest],
        Awaitable[sessions.AccessSessionSparkApplicationNativeSqlQueryResponse],
    ]:
        r"""Return a callable for the access session spark
        application native sql query method over gRPC.

        Obtain data corresponding to a particular Native SQL
        Query for a Spark Application.

        Returns:
            Callable[[~.AccessSessionSparkApplicationNativeSqlQueryRequest],
                    Awaitable[~.AccessSessionSparkApplicationNativeSqlQueryResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application_native_sql_query" not in self._stubs:
            self._stubs["access_session_spark_application_native_sql_query"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationNativeSqlQuery",
                    request_serializer=sessions.AccessSessionSparkApplicationNativeSqlQueryRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationNativeSqlQueryResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application_native_sql_query"]

    @property
    def access_session_spark_application_native_build_info(
        self,
    ) -> Callable[
        [sessions.AccessSessionSparkApplicationNativeBuildInfoRequest],
        Awaitable[sessions.AccessSessionSparkApplicationNativeBuildInfoResponse],
    ]:
        r"""Return a callable for the access session spark
        application native build info method over gRPC.

        Obtain data corresponding to Native Build Information
        for a Spark Application.

        Returns:
            Callable[[~.AccessSessionSparkApplicationNativeBuildInfoRequest],
                    Awaitable[~.AccessSessionSparkApplicationNativeBuildInfoResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "access_session_spark_application_native_build_info" not in self._stubs:
            self._stubs["access_session_spark_application_native_build_info"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationNativeBuildInfo",
                    request_serializer=sessions.AccessSessionSparkApplicationNativeBuildInfoRequest.serialize,
                    response_deserializer=sessions.AccessSessionSparkApplicationNativeBuildInfoResponse.deserialize,
                )
            )
        return self._stubs["access_session_spark_application_native_build_info"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.create_session: self._wrap_async_method(
                self.create_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/CreateSession",
            ),
            self.get_session: self._wrap_async_method(
                self.get_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/GetSession",
            ),
            self.list_sessions: self._wrap_async_method(
                self.list_sessions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/ListSessions",
            ),
            self.terminate_session: self._wrap_async_method(
                self.terminate_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/TerminateSession",
            ),
            self.delete_session: self._wrap_async_method(
                self.delete_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/DeleteSession",
            ),
            self.search_session_spark_applications: self._wrap_async_method(
                self.search_session_spark_applications,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplications",
            ),
            self.access_session_spark_application: self._wrap_async_method(
                self.access_session_spark_application,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplication",
            ),
            self.search_session_spark_application_jobs: self._wrap_async_method(
                self.search_session_spark_application_jobs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationJobs",
            ),
            self.access_session_spark_application_job: self._wrap_async_method(
                self.access_session_spark_application_job,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationJob",
            ),
            self.search_session_spark_application_stages: self._wrap_async_method(
                self.search_session_spark_application_stages,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationStages",
            ),
            self.search_session_spark_application_stage_attempts: self._wrap_async_method(
                self.search_session_spark_application_stage_attempts,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationStageAttempts",
            ),
            self.access_session_spark_application_stage_attempt: self._wrap_async_method(
                self.access_session_spark_application_stage_attempt,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationStageAttempt",
            ),
            self.search_session_spark_application_stage_attempt_tasks: self._wrap_async_method(
                self.search_session_spark_application_stage_attempt_tasks,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationStageAttemptTasks",
            ),
            self.search_session_spark_application_executors: self._wrap_async_method(
                self.search_session_spark_application_executors,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationExecutors",
            ),
            self.search_session_spark_application_executor_stage_summary: self._wrap_async_method(
                self.search_session_spark_application_executor_stage_summary,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationExecutorStageSummary",
            ),
            self.search_session_spark_application_sql_queries: self._wrap_async_method(
                self.search_session_spark_application_sql_queries,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationSqlQueries",
            ),
            self.access_session_spark_application_sql_query: self._wrap_async_method(
                self.access_session_spark_application_sql_query,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationSqlQuery",
            ),
            self.access_session_spark_application_sql_spark_plan_graph: self._wrap_async_method(
                self.access_session_spark_application_sql_spark_plan_graph,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationSqlSparkPlanGraph",
            ),
            self.access_session_spark_application_stage_rdd_operation_graph: self._wrap_async_method(
                self.access_session_spark_application_stage_rdd_operation_graph,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationStageRddOperationGraph",
            ),
            self.access_session_spark_application_environment_info: self._wrap_async_method(
                self.access_session_spark_application_environment_info,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationEnvironmentInfo",
            ),
            self.summarize_session_spark_application_jobs: self._wrap_async_method(
                self.summarize_session_spark_application_jobs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationJobs",
            ),
            self.summarize_session_spark_application_stages: self._wrap_async_method(
                self.summarize_session_spark_application_stages,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationStages",
            ),
            self.summarize_session_spark_application_stage_attempt_tasks: self._wrap_async_method(
                self.summarize_session_spark_application_stage_attempt_tasks,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationStageAttemptTasks",
            ),
            self.summarize_session_spark_application_executors: self._wrap_async_method(
                self.summarize_session_spark_application_executors,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SummarizeSessionSparkApplicationExecutors",
            ),
            self.search_session_spark_application_native_sql_queries: self._wrap_async_method(
                self.search_session_spark_application_native_sql_queries,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/SearchSessionSparkApplicationNativeSqlQueries",
            ),
            self.access_session_spark_application_native_sql_query: self._wrap_async_method(
                self.access_session_spark_application_native_sql_query,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationNativeSqlQuery",
            ),
            self.access_session_spark_application_native_build_info: self._wrap_async_method(
                self.access_session_spark_application_native_build_info,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.dataproc.v1.SessionController/AccessSessionSparkApplicationNativeBuildInfo",
            ),
            self.get_iam_policy: self._wrap_async_method(
                self.get_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/GetIamPolicy",
            ),
            self.set_iam_policy: self._wrap_async_method(
                self.set_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/SetIamPolicy",
            ),
            self.test_iam_permissions: self._wrap_async_method(
                self.test_iam_permissions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/TestIamPermissions",
            ),
            self.cancel_operation: self._wrap_async_method(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/CancelOperation",
            ),
            self.delete_operation: self._wrap_async_method(
                self.delete_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/DeleteOperation",
            ),
            self.get_operation: self._wrap_async_method(
                self.get_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/GetOperation",
            ),
            self.list_operations: self._wrap_async_method(
                self.list_operations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/ListOperations",
            ),
        }

    def close(self):
        return self._logged_channel.close()

    @property
    def kind(self) -> str:
        return "grpc_asyncio"

    @property
    def delete_operation(
        self,
    ) -> Callable[[operations_pb2.DeleteOperationRequest], None]:
        r"""Return a callable for the delete_operation method over gRPC."""
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_operation" not in self._stubs:
            self._stubs["delete_operation"] = self._logged_channel.unary_unary(
                "/google.longrunning.Operations/DeleteOperation",
                request_serializer=operations_pb2.DeleteOperationRequest.SerializeToString,
                response_deserializer=None,
            )
        return self._stubs["delete_operation"]

    @property
    def cancel_operation(
        self,
    ) -> Callable[[operations_pb2.CancelOperationRequest], None]:
        r"""Return a callable for the cancel_operation method over gRPC."""
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "cancel_operation" not in self._stubs:
            self._stubs["cancel_operation"] = self._logged_channel.unary_unary(
                "/google.longrunning.Operations/CancelOperation",
                request_serializer=operations_pb2.CancelOperationRequest.SerializeToString,
                response_deserializer=None,
            )
        return self._stubs["cancel_operation"]

    @property
    def get_operation(
        self,
    ) -> Callable[[operations_pb2.GetOperationRequest], operations_pb2.Operation]:
        r"""Return a callable for the get_operation method over gRPC."""
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_operation" not in self._stubs:
            self._stubs["get_operation"] = self._logged_channel.unary_unary(
                "/google.longrunning.Operations/GetOperation",
                request_serializer=operations_pb2.GetOperationRequest.SerializeToString,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["get_operation"]

    @property
    def list_operations(
        self,
    ) -> Callable[
        [operations_pb2.ListOperationsRequest], operations_pb2.ListOperationsResponse
    ]:
        r"""Return a callable for the list_operations method over gRPC."""
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_operations" not in self._stubs:
            self._stubs["list_operations"] = self._logged_channel.unary_unary(
                "/google.longrunning.Operations/ListOperations",
                request_serializer=operations_pb2.ListOperationsRequest.SerializeToString,
                response_deserializer=operations_pb2.ListOperationsResponse.FromString,
            )
        return self._stubs["list_operations"]

    @property
    def set_iam_policy(
        self,
    ) -> Callable[[iam_policy_pb2.SetIamPolicyRequest], policy_pb2.Policy]:
        r"""Return a callable for the set iam policy method over gRPC.
        Sets the IAM access control policy on the specified
        function. Replaces any existing policy.
        Returns:
            Callable[[~.SetIamPolicyRequest],
                    ~.Policy]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "set_iam_policy" not in self._stubs:
            self._stubs["set_iam_policy"] = self._logged_channel.unary_unary(
                "/google.iam.v1.IAMPolicy/SetIamPolicy",
                request_serializer=iam_policy_pb2.SetIamPolicyRequest.SerializeToString,
                response_deserializer=policy_pb2.Policy.FromString,
            )
        return self._stubs["set_iam_policy"]

    @property
    def get_iam_policy(
        self,
    ) -> Callable[[iam_policy_pb2.GetIamPolicyRequest], policy_pb2.Policy]:
        r"""Return a callable for the get iam policy method over gRPC.
        Gets the IAM access control policy for a function.
        Returns an empty policy if the function exists and does
        not have a policy set.
        Returns:
            Callable[[~.GetIamPolicyRequest],
                    ~.Policy]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_iam_policy" not in self._stubs:
            self._stubs["get_iam_policy"] = self._logged_channel.unary_unary(
                "/google.iam.v1.IAMPolicy/GetIamPolicy",
                request_serializer=iam_policy_pb2.GetIamPolicyRequest.SerializeToString,
                response_deserializer=policy_pb2.Policy.FromString,
            )
        return self._stubs["get_iam_policy"]

    @property
    def test_iam_permissions(
        self,
    ) -> Callable[
        [iam_policy_pb2.TestIamPermissionsRequest],
        iam_policy_pb2.TestIamPermissionsResponse,
    ]:
        r"""Return a callable for the test iam permissions method over gRPC.
        Tests the specified permissions against the IAM access control
        policy for a function. If the function does not exist, this will
        return an empty set of permissions, not a NOT_FOUND error.
        Returns:
            Callable[[~.TestIamPermissionsRequest],
                    ~.TestIamPermissionsResponse]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "test_iam_permissions" not in self._stubs:
            self._stubs["test_iam_permissions"] = self._logged_channel.unary_unary(
                "/google.iam.v1.IAMPolicy/TestIamPermissions",
                request_serializer=iam_policy_pb2.TestIamPermissionsRequest.SerializeToString,
                response_deserializer=iam_policy_pb2.TestIamPermissionsResponse.FromString,
            )
        return self._stubs["test_iam_permissions"]


__all__ = ("SessionControllerGrpcAsyncIOTransport",)
