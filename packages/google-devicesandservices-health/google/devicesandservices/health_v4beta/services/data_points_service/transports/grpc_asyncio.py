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
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.devicesandservices.health_v4beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.devicesandservices.health_v4beta._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.devicesandservices.health_v4beta.types import data_points

from .base import DEFAULT_CLIENT_INFO, DataPointsServiceTransport
from .grpc import DataPointsServiceGrpcTransport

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
                    "serviceName": "google.devicesandservices.health.v4beta.DataPointsService",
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
                    "serviceName": "google.devicesandservices.health.v4beta.DataPointsService",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class DataPointsServiceGrpcAsyncIOTransport(DataPointsServiceTransport):
    """gRPC AsyncIO backend transport for DataPointsService.

    Data Points Service exposing the user's health and fitness
    measured and derived data.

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
        host: str = "health.googleapis.com",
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
        host: str = "health.googleapis.com",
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
                 The hostname to connect to (default: 'health.googleapis.com').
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
    def get_data_point(
        self,
    ) -> Callable[[data_points.GetDataPointRequest], Awaitable[data_points.DataPoint]]:
        r"""Return a callable for the get data point method over gRPC.

        Get a single identifyable data point.

        Returns:
            Callable[[~.GetDataPointRequest],
                    Awaitable[~.DataPoint]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_data_point" not in self._stubs:
            self._stubs["get_data_point"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/GetDataPoint",
                request_serializer=data_points.GetDataPointRequest.serialize,
                response_deserializer=data_points.DataPoint.deserialize,
            )
        return self._stubs["get_data_point"]

    @property
    def list_data_points(
        self,
    ) -> Callable[
        [data_points.ListDataPointsRequest],
        Awaitable[data_points.ListDataPointsResponse],
    ]:
        r"""Return a callable for the list data points method over gRPC.

        Query user health and fitness data points.

        Returns:
            Callable[[~.ListDataPointsRequest],
                    Awaitable[~.ListDataPointsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_data_points" not in self._stubs:
            self._stubs["list_data_points"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/ListDataPoints",
                request_serializer=data_points.ListDataPointsRequest.serialize,
                response_deserializer=data_points.ListDataPointsResponse.deserialize,
            )
        return self._stubs["list_data_points"]

    @property
    def create_data_point(
        self,
    ) -> Callable[
        [data_points.CreateDataPointRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create data point method over gRPC.

        Creates a single identifiable data point.

        Returns:
            Callable[[~.CreateDataPointRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_data_point" not in self._stubs:
            self._stubs["create_data_point"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/CreateDataPoint",
                request_serializer=data_points.CreateDataPointRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_data_point"]

    @property
    def update_data_point(
        self,
    ) -> Callable[
        [data_points.UpdateDataPointRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update data point method over gRPC.

        Updates a single identifiable data point. If a data point with
        the specified ``name`` is not found, the request will fail.

        Returns:
            Callable[[~.UpdateDataPointRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_data_point" not in self._stubs:
            self._stubs["update_data_point"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/UpdateDataPoint",
                request_serializer=data_points.UpdateDataPointRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_data_point"]

    @property
    def batch_delete_data_points(
        self,
    ) -> Callable[
        [data_points.BatchDeleteDataPointsRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the batch delete data points method over gRPC.

        Delete a batch of identifyable data points.

        Returns:
            Callable[[~.BatchDeleteDataPointsRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "batch_delete_data_points" not in self._stubs:
            self._stubs["batch_delete_data_points"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/BatchDeleteDataPoints",
                request_serializer=data_points.BatchDeleteDataPointsRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["batch_delete_data_points"]

    @property
    def reconcile_data_points(
        self,
    ) -> Callable[
        [data_points.ReconcileDataPointsRequest],
        Awaitable[data_points.ReconcileDataPointsResponse],
    ]:
        r"""Return a callable for the reconcile data points method over gRPC.

        Reconcile data points from multiple data sources into
        a single data stream.

        Returns:
            Callable[[~.ReconcileDataPointsRequest],
                    Awaitable[~.ReconcileDataPointsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "reconcile_data_points" not in self._stubs:
            self._stubs["reconcile_data_points"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/ReconcileDataPoints",
                request_serializer=data_points.ReconcileDataPointsRequest.serialize,
                response_deserializer=data_points.ReconcileDataPointsResponse.deserialize,
            )
        return self._stubs["reconcile_data_points"]

    @property
    def roll_up_data_points(
        self,
    ) -> Callable[
        [data_points.RollUpDataPointsRequest],
        Awaitable[data_points.RollUpDataPointsResponse],
    ]:
        r"""Return a callable for the roll up data points method over gRPC.

        Roll up data points over physical time intervals for
        supported data types.

        Returns:
            Callable[[~.RollUpDataPointsRequest],
                    Awaitable[~.RollUpDataPointsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "roll_up_data_points" not in self._stubs:
            self._stubs["roll_up_data_points"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/RollUpDataPoints",
                request_serializer=data_points.RollUpDataPointsRequest.serialize,
                response_deserializer=data_points.RollUpDataPointsResponse.deserialize,
            )
        return self._stubs["roll_up_data_points"]

    @property
    def daily_roll_up_data_points(
        self,
    ) -> Callable[
        [data_points.DailyRollUpDataPointsRequest],
        Awaitable[data_points.DailyRollUpDataPointsResponse],
    ]:
        r"""Return a callable for the daily roll up data points method over gRPC.

        Roll up data points over civil time intervals for
        supported data types.

        Returns:
            Callable[[~.DailyRollUpDataPointsRequest],
                    Awaitable[~.DailyRollUpDataPointsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "daily_roll_up_data_points" not in self._stubs:
            self._stubs["daily_roll_up_data_points"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/DailyRollUpDataPoints",
                request_serializer=data_points.DailyRollUpDataPointsRequest.serialize,
                response_deserializer=data_points.DailyRollUpDataPointsResponse.deserialize,
            )
        return self._stubs["daily_roll_up_data_points"]

    @property
    def export_exercise_tcx(
        self,
    ) -> Callable[
        [data_points.ExportExerciseTcxRequest],
        Awaitable[data_points.ExportExerciseTcxResponse],
    ]:
        r"""Return a callable for the export exercise tcx method over gRPC.

        Exports exercise data in TCX format.

        **IMPORTANT:** HTTP clients must append ``?alt=media`` to the
        request URL to download the raw TCX file.

        Examples:
        ---------

        ``https://health.googleapis.com/v4/users/me/dataTypes/exercise/dataPoints/EXERCISE_ID:exportExerciseTcx?alt=media``

        ``https://health.googleapis.com/v4/users/1234567890/dataTypes/exercise/dataPoints/EXERCISE_ID:exportExerciseTcx?alt=media``

        Without ``alt=media``, the server returns a JSON response
        (``ExportExerciseTcxResponse``) which is intended primarily for
        gRPC clients.

        **Note:** While the Authorization section below states that any
        one of the listed scopes is accepted, this specific method
        requires the user to provide both one of the
        ``activity_and_fitness`` scopes (``normal`` or ``readonly``) AND
        one of the ``location`` scopes (``normal`` or ``readonly``) in
        their access token to succeed.

        Returns:
            Callable[[~.ExportExerciseTcxRequest],
                    Awaitable[~.ExportExerciseTcxResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "export_exercise_tcx" not in self._stubs:
            self._stubs["export_exercise_tcx"] = self._logged_channel.unary_unary(
                "/google.devicesandservices.health.v4beta.DataPointsService/ExportExerciseTcx",
                request_serializer=data_points.ExportExerciseTcxRequest.serialize,
                response_deserializer=data_points.ExportExerciseTcxResponse.deserialize,
            )
        return self._stubs["export_exercise_tcx"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.get_data_point: self._wrap_async_method(
                self.get_data_point,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/GetDataPoint",
            ),
            self.list_data_points: self._wrap_async_method(
                self.list_data_points,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/ListDataPoints",
            ),
            self.create_data_point: self._wrap_async_method(
                self.create_data_point,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/CreateDataPoint",
            ),
            self.update_data_point: self._wrap_async_method(
                self.update_data_point,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/UpdateDataPoint",
            ),
            self.batch_delete_data_points: self._wrap_async_method(
                self.batch_delete_data_points,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/BatchDeleteDataPoints",
            ),
            self.reconcile_data_points: self._wrap_async_method(
                self.reconcile_data_points,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/ReconcileDataPoints",
            ),
            self.roll_up_data_points: self._wrap_async_method(
                self.roll_up_data_points,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/RollUpDataPoints",
            ),
            self.daily_roll_up_data_points: self._wrap_async_method(
                self.daily_roll_up_data_points,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/DailyRollUpDataPoints",
            ),
            self.export_exercise_tcx: self._wrap_async_method(
                self.export_exercise_tcx,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.devicesandservices.health.v4beta.DataPointsService/ExportExerciseTcx",
            ),
        }

    def close(self):
        return self._logged_channel.close()

    @property
    def kind(self) -> str:
        return "grpc_asyncio"


__all__ = ("DataPointsServiceGrpcAsyncIOTransport",)
