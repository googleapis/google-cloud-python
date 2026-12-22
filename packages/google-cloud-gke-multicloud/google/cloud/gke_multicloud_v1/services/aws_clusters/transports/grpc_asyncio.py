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

from google.cloud.gke_multicloud_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.gke_multicloud_v1._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.gke_multicloud_v1.types import aws_resources, aws_service

from .base import DEFAULT_CLIENT_INFO, AwsClustersTransport
from .grpc import AwsClustersGrpcTransport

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
                    "serviceName": "google.cloud.gkemulticloud.v1.AwsClusters",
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
                    "serviceName": "google.cloud.gkemulticloud.v1.AwsClusters",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class AwsClustersGrpcAsyncIOTransport(AwsClustersTransport):
    """gRPC AsyncIO backend transport for AwsClusters.

    The AwsClusters API provides a single centrally managed
    service to create and manage Anthos clusters that run on AWS
    infrastructure.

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
        host: str = "gkemulticloud.googleapis.com",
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
        host: str = "gkemulticloud.googleapis.com",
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
                 The hostname to connect to (default: 'gkemulticloud.googleapis.com').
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
    def create_aws_cluster(
        self,
    ) -> Callable[
        [aws_service.CreateAwsClusterRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create aws cluster method over gRPC.

        Creates a new
        [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster] resource
        on a given Google Cloud Platform project and region.

        If successful, the response contains a newly created
        [Operation][google.longrunning.Operation] resource that can be
        described to track the status of the operation.

        Returns:
            Callable[[~.CreateAwsClusterRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_aws_cluster" not in self._stubs:
            self._stubs["create_aws_cluster"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/CreateAwsCluster",
                request_serializer=aws_service.CreateAwsClusterRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_aws_cluster"]

    @property
    def update_aws_cluster(
        self,
    ) -> Callable[
        [aws_service.UpdateAwsClusterRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update aws cluster method over gRPC.

        Updates an
        [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster].

        Returns:
            Callable[[~.UpdateAwsClusterRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_aws_cluster" not in self._stubs:
            self._stubs["update_aws_cluster"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/UpdateAwsCluster",
                request_serializer=aws_service.UpdateAwsClusterRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_aws_cluster"]

    @property
    def get_aws_cluster(
        self,
    ) -> Callable[
        [aws_service.GetAwsClusterRequest], Awaitable[aws_resources.AwsCluster]
    ]:
        r"""Return a callable for the get aws cluster method over gRPC.

        Describes a specific
        [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster] resource.

        Returns:
            Callable[[~.GetAwsClusterRequest],
                    Awaitable[~.AwsCluster]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_aws_cluster" not in self._stubs:
            self._stubs["get_aws_cluster"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/GetAwsCluster",
                request_serializer=aws_service.GetAwsClusterRequest.serialize,
                response_deserializer=aws_resources.AwsCluster.deserialize,
            )
        return self._stubs["get_aws_cluster"]

    @property
    def list_aws_clusters(
        self,
    ) -> Callable[
        [aws_service.ListAwsClustersRequest],
        Awaitable[aws_service.ListAwsClustersResponse],
    ]:
        r"""Return a callable for the list aws clusters method over gRPC.

        Lists all [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster]
        resources on a given Google Cloud project and region.

        Returns:
            Callable[[~.ListAwsClustersRequest],
                    Awaitable[~.ListAwsClustersResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_aws_clusters" not in self._stubs:
            self._stubs["list_aws_clusters"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/ListAwsClusters",
                request_serializer=aws_service.ListAwsClustersRequest.serialize,
                response_deserializer=aws_service.ListAwsClustersResponse.deserialize,
            )
        return self._stubs["list_aws_clusters"]

    @property
    def delete_aws_cluster(
        self,
    ) -> Callable[
        [aws_service.DeleteAwsClusterRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete aws cluster method over gRPC.

        Deletes a specific
        [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster] resource.

        Fails if the cluster has one or more associated
        [AwsNodePool][google.cloud.gkemulticloud.v1.AwsNodePool]
        resources.

        If successful, the response contains a newly created
        [Operation][google.longrunning.Operation] resource that can be
        described to track the status of the operation.

        Returns:
            Callable[[~.DeleteAwsClusterRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_aws_cluster" not in self._stubs:
            self._stubs["delete_aws_cluster"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/DeleteAwsCluster",
                request_serializer=aws_service.DeleteAwsClusterRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_aws_cluster"]

    @property
    def generate_aws_cluster_agent_token(
        self,
    ) -> Callable[
        [aws_service.GenerateAwsClusterAgentTokenRequest],
        Awaitable[aws_service.GenerateAwsClusterAgentTokenResponse],
    ]:
        r"""Return a callable for the generate aws cluster agent
        token method over gRPC.

        Generates an access token for a cluster agent.

        Returns:
            Callable[[~.GenerateAwsClusterAgentTokenRequest],
                    Awaitable[~.GenerateAwsClusterAgentTokenResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "generate_aws_cluster_agent_token" not in self._stubs:
            self._stubs["generate_aws_cluster_agent_token"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.gkemulticloud.v1.AwsClusters/GenerateAwsClusterAgentToken",
                    request_serializer=aws_service.GenerateAwsClusterAgentTokenRequest.serialize,
                    response_deserializer=aws_service.GenerateAwsClusterAgentTokenResponse.deserialize,
                )
            )
        return self._stubs["generate_aws_cluster_agent_token"]

    @property
    def generate_aws_access_token(
        self,
    ) -> Callable[
        [aws_service.GenerateAwsAccessTokenRequest],
        Awaitable[aws_service.GenerateAwsAccessTokenResponse],
    ]:
        r"""Return a callable for the generate aws access token method over gRPC.

        Generates a short-lived access token to authenticate to a given
        [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster] resource.

        Returns:
            Callable[[~.GenerateAwsAccessTokenRequest],
                    Awaitable[~.GenerateAwsAccessTokenResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "generate_aws_access_token" not in self._stubs:
            self._stubs["generate_aws_access_token"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/GenerateAwsAccessToken",
                request_serializer=aws_service.GenerateAwsAccessTokenRequest.serialize,
                response_deserializer=aws_service.GenerateAwsAccessTokenResponse.deserialize,
            )
        return self._stubs["generate_aws_access_token"]

    @property
    def create_aws_node_pool(
        self,
    ) -> Callable[
        [aws_service.CreateAwsNodePoolRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create aws node pool method over gRPC.

        Creates a new
        [AwsNodePool][google.cloud.gkemulticloud.v1.AwsNodePool],
        attached to a given
        [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster].

        If successful, the response contains a newly created
        [Operation][google.longrunning.Operation] resource that can be
        described to track the status of the operation.

        Returns:
            Callable[[~.CreateAwsNodePoolRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_aws_node_pool" not in self._stubs:
            self._stubs["create_aws_node_pool"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/CreateAwsNodePool",
                request_serializer=aws_service.CreateAwsNodePoolRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_aws_node_pool"]

    @property
    def update_aws_node_pool(
        self,
    ) -> Callable[
        [aws_service.UpdateAwsNodePoolRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update aws node pool method over gRPC.

        Updates an
        [AwsNodePool][google.cloud.gkemulticloud.v1.AwsNodePool].

        Returns:
            Callable[[~.UpdateAwsNodePoolRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_aws_node_pool" not in self._stubs:
            self._stubs["update_aws_node_pool"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/UpdateAwsNodePool",
                request_serializer=aws_service.UpdateAwsNodePoolRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_aws_node_pool"]

    @property
    def rollback_aws_node_pool_update(
        self,
    ) -> Callable[
        [aws_service.RollbackAwsNodePoolUpdateRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the rollback aws node pool update method over gRPC.

        Rolls back a previously aborted or failed
        [AwsNodePool][google.cloud.gkemulticloud.v1.AwsNodePool] update
        request. Makes no changes if the last update request
        successfully finished. If an update request is in progress, you
        cannot rollback the update. You must first cancel or let it
        finish unsuccessfully before you can rollback.

        Returns:
            Callable[[~.RollbackAwsNodePoolUpdateRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "rollback_aws_node_pool_update" not in self._stubs:
            self._stubs["rollback_aws_node_pool_update"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.gkemulticloud.v1.AwsClusters/RollbackAwsNodePoolUpdate",
                    request_serializer=aws_service.RollbackAwsNodePoolUpdateRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["rollback_aws_node_pool_update"]

    @property
    def get_aws_node_pool(
        self,
    ) -> Callable[
        [aws_service.GetAwsNodePoolRequest], Awaitable[aws_resources.AwsNodePool]
    ]:
        r"""Return a callable for the get aws node pool method over gRPC.

        Describes a specific
        [AwsNodePool][google.cloud.gkemulticloud.v1.AwsNodePool]
        resource.

        Returns:
            Callable[[~.GetAwsNodePoolRequest],
                    Awaitable[~.AwsNodePool]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_aws_node_pool" not in self._stubs:
            self._stubs["get_aws_node_pool"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/GetAwsNodePool",
                request_serializer=aws_service.GetAwsNodePoolRequest.serialize,
                response_deserializer=aws_resources.AwsNodePool.deserialize,
            )
        return self._stubs["get_aws_node_pool"]

    @property
    def list_aws_node_pools(
        self,
    ) -> Callable[
        [aws_service.ListAwsNodePoolsRequest],
        Awaitable[aws_service.ListAwsNodePoolsResponse],
    ]:
        r"""Return a callable for the list aws node pools method over gRPC.

        Lists all
        [AwsNodePool][google.cloud.gkemulticloud.v1.AwsNodePool]
        resources on a given
        [AwsCluster][google.cloud.gkemulticloud.v1.AwsCluster].

        Returns:
            Callable[[~.ListAwsNodePoolsRequest],
                    Awaitable[~.ListAwsNodePoolsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_aws_node_pools" not in self._stubs:
            self._stubs["list_aws_node_pools"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/ListAwsNodePools",
                request_serializer=aws_service.ListAwsNodePoolsRequest.serialize,
                response_deserializer=aws_service.ListAwsNodePoolsResponse.deserialize,
            )
        return self._stubs["list_aws_node_pools"]

    @property
    def delete_aws_node_pool(
        self,
    ) -> Callable[
        [aws_service.DeleteAwsNodePoolRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete aws node pool method over gRPC.

        Deletes a specific
        [AwsNodePool][google.cloud.gkemulticloud.v1.AwsNodePool]
        resource.

        If successful, the response contains a newly created
        [Operation][google.longrunning.Operation] resource that can be
        described to track the status of the operation.

        Returns:
            Callable[[~.DeleteAwsNodePoolRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_aws_node_pool" not in self._stubs:
            self._stubs["delete_aws_node_pool"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/DeleteAwsNodePool",
                request_serializer=aws_service.DeleteAwsNodePoolRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_aws_node_pool"]

    @property
    def get_aws_open_id_config(
        self,
    ) -> Callable[
        [aws_service.GetAwsOpenIdConfigRequest],
        Awaitable[aws_resources.AwsOpenIdConfig],
    ]:
        r"""Return a callable for the get aws open id config method over gRPC.

        Gets the OIDC discovery document for the cluster. See the
        `OpenID Connect Discovery 1.0
        specification <https://openid.net/specs/openid-connect-discovery-1_0.html>`__
        for details.

        Returns:
            Callable[[~.GetAwsOpenIdConfigRequest],
                    Awaitable[~.AwsOpenIdConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_aws_open_id_config" not in self._stubs:
            self._stubs["get_aws_open_id_config"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/GetAwsOpenIdConfig",
                request_serializer=aws_service.GetAwsOpenIdConfigRequest.serialize,
                response_deserializer=aws_resources.AwsOpenIdConfig.deserialize,
            )
        return self._stubs["get_aws_open_id_config"]

    @property
    def get_aws_json_web_keys(
        self,
    ) -> Callable[
        [aws_service.GetAwsJsonWebKeysRequest], Awaitable[aws_resources.AwsJsonWebKeys]
    ]:
        r"""Return a callable for the get aws json web keys method over gRPC.

        Gets the public component of the cluster signing keys
        in JSON Web Key format.

        Returns:
            Callable[[~.GetAwsJsonWebKeysRequest],
                    Awaitable[~.AwsJsonWebKeys]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_aws_json_web_keys" not in self._stubs:
            self._stubs["get_aws_json_web_keys"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/GetAwsJsonWebKeys",
                request_serializer=aws_service.GetAwsJsonWebKeysRequest.serialize,
                response_deserializer=aws_resources.AwsJsonWebKeys.deserialize,
            )
        return self._stubs["get_aws_json_web_keys"]

    @property
    def get_aws_server_config(
        self,
    ) -> Callable[
        [aws_service.GetAwsServerConfigRequest],
        Awaitable[aws_resources.AwsServerConfig],
    ]:
        r"""Return a callable for the get aws server config method over gRPC.

        Returns information, such as supported AWS regions
        and Kubernetes versions, on a given Google Cloud
        location.

        Returns:
            Callable[[~.GetAwsServerConfigRequest],
                    Awaitable[~.AwsServerConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_aws_server_config" not in self._stubs:
            self._stubs["get_aws_server_config"] = self._logged_channel.unary_unary(
                "/google.cloud.gkemulticloud.v1.AwsClusters/GetAwsServerConfig",
                request_serializer=aws_service.GetAwsServerConfigRequest.serialize,
                response_deserializer=aws_resources.AwsServerConfig.deserialize,
            )
        return self._stubs["get_aws_server_config"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.create_aws_cluster: self._wrap_async_method(
                self.create_aws_cluster,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/CreateAwsCluster",
            ),
            self.update_aws_cluster: self._wrap_async_method(
                self.update_aws_cluster,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/UpdateAwsCluster",
            ),
            self.get_aws_cluster: self._wrap_async_method(
                self.get_aws_cluster,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/GetAwsCluster",
            ),
            self.list_aws_clusters: self._wrap_async_method(
                self.list_aws_clusters,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/ListAwsClusters",
            ),
            self.delete_aws_cluster: self._wrap_async_method(
                self.delete_aws_cluster,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/DeleteAwsCluster",
            ),
            self.generate_aws_cluster_agent_token: self._wrap_async_method(
                self.generate_aws_cluster_agent_token,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/GenerateAwsClusterAgentToken",
            ),
            self.generate_aws_access_token: self._wrap_async_method(
                self.generate_aws_access_token,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/GenerateAwsAccessToken",
            ),
            self.create_aws_node_pool: self._wrap_async_method(
                self.create_aws_node_pool,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/CreateAwsNodePool",
            ),
            self.update_aws_node_pool: self._wrap_async_method(
                self.update_aws_node_pool,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/UpdateAwsNodePool",
            ),
            self.rollback_aws_node_pool_update: self._wrap_async_method(
                self.rollback_aws_node_pool_update,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/RollbackAwsNodePoolUpdate",
            ),
            self.get_aws_node_pool: self._wrap_async_method(
                self.get_aws_node_pool,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/GetAwsNodePool",
            ),
            self.list_aws_node_pools: self._wrap_async_method(
                self.list_aws_node_pools,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/ListAwsNodePools",
            ),
            self.delete_aws_node_pool: self._wrap_async_method(
                self.delete_aws_node_pool,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/DeleteAwsNodePool",
            ),
            self.get_aws_open_id_config: self._wrap_async_method(
                self.get_aws_open_id_config,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/GetAwsOpenIdConfig",
            ),
            self.get_aws_json_web_keys: self._wrap_async_method(
                self.get_aws_json_web_keys,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/GetAwsJsonWebKeys",
            ),
            self.get_aws_server_config: self._wrap_async_method(
                self.get_aws_server_config,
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
                method_name="google.cloud.gkemulticloud.v1.AwsClusters/GetAwsServerConfig",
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


__all__ = ("AwsClustersGrpcAsyncIOTransport",)
