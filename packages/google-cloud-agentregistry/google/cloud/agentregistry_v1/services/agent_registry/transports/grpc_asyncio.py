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
from google.cloud.location import locations_pb2  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.cloud.agentregistry_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.agentregistry_v1._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.agentregistry_v1.types import (
    agent,
    agentregistry_service,
    ai_application,
    binding,
    endpoint,
    finding,
    mcp_server,
    service,
    skill,
    skill_encryption_spec,
)

from .base import DEFAULT_CLIENT_INFO, AgentRegistryTransport
from .grpc import AgentRegistryGrpcTransport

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
                    "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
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
                    "serviceName": "google.cloud.agentregistry.v1.AgentRegistry",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class AgentRegistryGrpcAsyncIOTransport(AgentRegistryTransport):
    """gRPC AsyncIO backend transport for AgentRegistry.

    Service for managing Agent Registry resources.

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
        host: str = "agentregistry.googleapis.com",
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
        host: str = "agentregistry.googleapis.com",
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
                 The hostname to connect to (default: 'agentregistry.googleapis.com').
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
    def list_agents(
        self,
    ) -> Callable[
        [agentregistry_service.ListAgentsRequest],
        Awaitable[agentregistry_service.ListAgentsResponse],
    ]:
        r"""Return a callable for the list agents method over gRPC.

        Lists Agents in a given project and location.

        Returns:
            Callable[[~.ListAgentsRequest],
                    Awaitable[~.ListAgentsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_agents" not in self._stubs:
            self._stubs["list_agents"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListAgents",
                request_serializer=agentregistry_service.ListAgentsRequest.serialize,
                response_deserializer=agentregistry_service.ListAgentsResponse.deserialize,
            )
        return self._stubs["list_agents"]

    @property
    def search_agents(
        self,
    ) -> Callable[
        [agentregistry_service.SearchAgentsRequest],
        Awaitable[agentregistry_service.SearchAgentsResponse],
    ]:
        r"""Return a callable for the search agents method over gRPC.

        Searches Agents in a given project and location.

        Returns:
            Callable[[~.SearchAgentsRequest],
                    Awaitable[~.SearchAgentsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_agents" not in self._stubs:
            self._stubs["search_agents"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/SearchAgents",
                request_serializer=agentregistry_service.SearchAgentsRequest.serialize,
                response_deserializer=agentregistry_service.SearchAgentsResponse.deserialize,
            )
        return self._stubs["search_agents"]

    @property
    def get_agent(
        self,
    ) -> Callable[[agentregistry_service.GetAgentRequest], Awaitable[agent.Agent]]:
        r"""Return a callable for the get agent method over gRPC.

        Gets details of a single Agent.

        Returns:
            Callable[[~.GetAgentRequest],
                    Awaitable[~.Agent]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_agent" not in self._stubs:
            self._stubs["get_agent"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetAgent",
                request_serializer=agentregistry_service.GetAgentRequest.serialize,
                response_deserializer=agent.Agent.deserialize,
            )
        return self._stubs["get_agent"]

    @property
    def list_endpoints(
        self,
    ) -> Callable[
        [agentregistry_service.ListEndpointsRequest],
        Awaitable[agentregistry_service.ListEndpointsResponse],
    ]:
        r"""Return a callable for the list endpoints method over gRPC.

        Lists Endpoints in a given project and location.

        Returns:
            Callable[[~.ListEndpointsRequest],
                    Awaitable[~.ListEndpointsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_endpoints" not in self._stubs:
            self._stubs["list_endpoints"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListEndpoints",
                request_serializer=agentregistry_service.ListEndpointsRequest.serialize,
                response_deserializer=agentregistry_service.ListEndpointsResponse.deserialize,
            )
        return self._stubs["list_endpoints"]

    @property
    def get_endpoint(
        self,
    ) -> Callable[
        [agentregistry_service.GetEndpointRequest], Awaitable[endpoint.Endpoint]
    ]:
        r"""Return a callable for the get endpoint method over gRPC.

        Gets details of a single Endpoint.

        Returns:
            Callable[[~.GetEndpointRequest],
                    Awaitable[~.Endpoint]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_endpoint" not in self._stubs:
            self._stubs["get_endpoint"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetEndpoint",
                request_serializer=agentregistry_service.GetEndpointRequest.serialize,
                response_deserializer=endpoint.Endpoint.deserialize,
            )
        return self._stubs["get_endpoint"]

    @property
    def list_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.ListMcpServersRequest],
        Awaitable[agentregistry_service.ListMcpServersResponse],
    ]:
        r"""Return a callable for the list mcp servers method over gRPC.

        Lists McpServers in a given project and location.

        Returns:
            Callable[[~.ListMcpServersRequest],
                    Awaitable[~.ListMcpServersResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_mcp_servers" not in self._stubs:
            self._stubs["list_mcp_servers"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListMcpServers",
                request_serializer=agentregistry_service.ListMcpServersRequest.serialize,
                response_deserializer=agentregistry_service.ListMcpServersResponse.deserialize,
            )
        return self._stubs["list_mcp_servers"]

    @property
    def search_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.SearchMcpServersRequest],
        Awaitable[agentregistry_service.SearchMcpServersResponse],
    ]:
        r"""Return a callable for the search mcp servers method over gRPC.

        Searches McpServers in a given project and location.

        Returns:
            Callable[[~.SearchMcpServersRequest],
                    Awaitable[~.SearchMcpServersResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_mcp_servers" not in self._stubs:
            self._stubs["search_mcp_servers"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/SearchMcpServers",
                request_serializer=agentregistry_service.SearchMcpServersRequest.serialize,
                response_deserializer=agentregistry_service.SearchMcpServersResponse.deserialize,
            )
        return self._stubs["search_mcp_servers"]

    @property
    def get_mcp_server(
        self,
    ) -> Callable[
        [agentregistry_service.GetMcpServerRequest], Awaitable[mcp_server.McpServer]
    ]:
        r"""Return a callable for the get mcp server method over gRPC.

        Gets details of a single McpServer.

        Returns:
            Callable[[~.GetMcpServerRequest],
                    Awaitable[~.McpServer]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_mcp_server" not in self._stubs:
            self._stubs["get_mcp_server"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetMcpServer",
                request_serializer=agentregistry_service.GetMcpServerRequest.serialize,
                response_deserializer=mcp_server.McpServer.deserialize,
            )
        return self._stubs["get_mcp_server"]

    @property
    def list_services(
        self,
    ) -> Callable[
        [agentregistry_service.ListServicesRequest],
        Awaitable[agentregistry_service.ListServicesResponse],
    ]:
        r"""Return a callable for the list services method over gRPC.

        Lists Services in a given project and location.

        Returns:
            Callable[[~.ListServicesRequest],
                    Awaitable[~.ListServicesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_services" not in self._stubs:
            self._stubs["list_services"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListServices",
                request_serializer=agentregistry_service.ListServicesRequest.serialize,
                response_deserializer=agentregistry_service.ListServicesResponse.deserialize,
            )
        return self._stubs["list_services"]

    @property
    def get_service(
        self,
    ) -> Callable[
        [agentregistry_service.GetServiceRequest], Awaitable[service.Service]
    ]:
        r"""Return a callable for the get service method over gRPC.

        Gets details of a single Service.

        Returns:
            Callable[[~.GetServiceRequest],
                    Awaitable[~.Service]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_service" not in self._stubs:
            self._stubs["get_service"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetService",
                request_serializer=agentregistry_service.GetServiceRequest.serialize,
                response_deserializer=service.Service.deserialize,
            )
        return self._stubs["get_service"]

    @property
    def create_service(
        self,
    ) -> Callable[
        [agentregistry_service.CreateServiceRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create service method over gRPC.

        Creates a new Service in a given project and
        location.

        Returns:
            Callable[[~.CreateServiceRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_service" not in self._stubs:
            self._stubs["create_service"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/CreateService",
                request_serializer=agentregistry_service.CreateServiceRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_service"]

    @property
    def update_service(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateServiceRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update service method over gRPC.

        Updates the parameters of a single Service.

        Returns:
            Callable[[~.UpdateServiceRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_service" not in self._stubs:
            self._stubs["update_service"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/UpdateService",
                request_serializer=agentregistry_service.UpdateServiceRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_service"]

    @property
    def delete_service(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteServiceRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete service method over gRPC.

        Deletes a single Service.

        Returns:
            Callable[[~.DeleteServiceRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_service" not in self._stubs:
            self._stubs["delete_service"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/DeleteService",
                request_serializer=agentregistry_service.DeleteServiceRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_service"]

    @property
    def list_bindings(
        self,
    ) -> Callable[
        [agentregistry_service.ListBindingsRequest],
        Awaitable[agentregistry_service.ListBindingsResponse],
    ]:
        r"""Return a callable for the list bindings method over gRPC.

        Lists Bindings in a given project and location.

        Returns:
            Callable[[~.ListBindingsRequest],
                    Awaitable[~.ListBindingsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_bindings" not in self._stubs:
            self._stubs["list_bindings"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListBindings",
                request_serializer=agentregistry_service.ListBindingsRequest.serialize,
                response_deserializer=agentregistry_service.ListBindingsResponse.deserialize,
            )
        return self._stubs["list_bindings"]

    @property
    def get_binding(
        self,
    ) -> Callable[
        [agentregistry_service.GetBindingRequest], Awaitable[binding.Binding]
    ]:
        r"""Return a callable for the get binding method over gRPC.

        Gets details of a single Binding.

        Returns:
            Callable[[~.GetBindingRequest],
                    Awaitable[~.Binding]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_binding" not in self._stubs:
            self._stubs["get_binding"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetBinding",
                request_serializer=agentregistry_service.GetBindingRequest.serialize,
                response_deserializer=binding.Binding.deserialize,
            )
        return self._stubs["get_binding"]

    @property
    def create_binding(
        self,
    ) -> Callable[
        [agentregistry_service.CreateBindingRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create binding method over gRPC.

        Creates a new Binding in a given project and
        location.

        Returns:
            Callable[[~.CreateBindingRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_binding" not in self._stubs:
            self._stubs["create_binding"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/CreateBinding",
                request_serializer=agentregistry_service.CreateBindingRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_binding"]

    @property
    def update_binding(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateBindingRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update binding method over gRPC.

        Updates the parameters of a single Binding.

        Returns:
            Callable[[~.UpdateBindingRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_binding" not in self._stubs:
            self._stubs["update_binding"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/UpdateBinding",
                request_serializer=agentregistry_service.UpdateBindingRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_binding"]

    @property
    def delete_binding(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteBindingRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete binding method over gRPC.

        Deletes a single Binding.

        Returns:
            Callable[[~.DeleteBindingRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_binding" not in self._stubs:
            self._stubs["delete_binding"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/DeleteBinding",
                request_serializer=agentregistry_service.DeleteBindingRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_binding"]

    @property
    def fetch_available_bindings(
        self,
    ) -> Callable[
        [agentregistry_service.FetchAvailableBindingsRequest],
        Awaitable[agentregistry_service.FetchAvailableBindingsResponse],
    ]:
        r"""Return a callable for the fetch available bindings method over gRPC.

        Fetches available Bindings.

        Returns:
            Callable[[~.FetchAvailableBindingsRequest],
                    Awaitable[~.FetchAvailableBindingsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "fetch_available_bindings" not in self._stubs:
            self._stubs["fetch_available_bindings"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/FetchAvailableBindings",
                request_serializer=agentregistry_service.FetchAvailableBindingsRequest.serialize,
                response_deserializer=agentregistry_service.FetchAvailableBindingsResponse.deserialize,
            )
        return self._stubs["fetch_available_bindings"]

    @property
    def create_skill(
        self,
    ) -> Callable[
        [agentregistry_service.CreateSkillRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create skill method over gRPC.

        =========================================================================
        # Skills Collection APIs

        Creates a Skill resource container, optionally
        publishing the initial SkillRevision inline in a single,
        atomic CRUD roundtrip.

        Returns:
            Callable[[~.CreateSkillRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_skill" not in self._stubs:
            self._stubs["create_skill"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/CreateSkill",
                request_serializer=agentregistry_service.CreateSkillRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_skill"]

    @property
    def get_skill(
        self,
    ) -> Callable[[agentregistry_service.GetSkillRequest], Awaitable[skill.Skill]]:
        r"""Return a callable for the get skill method over gRPC.

        Fetches the active configuration and metadata of a
        Skill.

        Returns:
            Callable[[~.GetSkillRequest],
                    Awaitable[~.Skill]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_skill" not in self._stubs:
            self._stubs["get_skill"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetSkill",
                request_serializer=agentregistry_service.GetSkillRequest.serialize,
                response_deserializer=skill.Skill.deserialize,
            )
        return self._stubs["get_skill"]

    @property
    def update_skill(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateSkillRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update skill method over gRPC.

        Updates Skill metadata or overrides active
        pointers/state using REST standard PATCH.

        Returns:
            Callable[[~.UpdateSkillRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_skill" not in self._stubs:
            self._stubs["update_skill"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/UpdateSkill",
                request_serializer=agentregistry_service.UpdateSkillRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_skill"]

    @property
    def delete_skill(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteSkillRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete skill method over gRPC.

        Deletes a Skill container along with all its
        revisions.

        Returns:
            Callable[[~.DeleteSkillRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_skill" not in self._stubs:
            self._stubs["delete_skill"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/DeleteSkill",
                request_serializer=agentregistry_service.DeleteSkillRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_skill"]

    @property
    def list_skills(
        self,
    ) -> Callable[
        [agentregistry_service.ListSkillsRequest],
        Awaitable[agentregistry_service.ListSkillsResponse],
    ]:
        r"""Return a callable for the list skills method over gRPC.

        Lists logical Skills available in a project.

        Returns:
            Callable[[~.ListSkillsRequest],
                    Awaitable[~.ListSkillsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_skills" not in self._stubs:
            self._stubs["list_skills"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListSkills",
                request_serializer=agentregistry_service.ListSkillsRequest.serialize,
                response_deserializer=agentregistry_service.ListSkillsResponse.deserialize,
            )
        return self._stubs["list_skills"]

    @property
    def search_skills(
        self,
    ) -> Callable[
        [agentregistry_service.SearchSkillsRequest],
        Awaitable[agentregistry_service.SearchSkillsResponse],
    ]:
        r"""Return a callable for the search skills method over gRPC.

        Custom deep-search method to filter by frontmatter or
        query SKILL.md text blobs.

        Returns:
            Callable[[~.SearchSkillsRequest],
                    Awaitable[~.SearchSkillsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_skills" not in self._stubs:
            self._stubs["search_skills"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/SearchSkills",
                request_serializer=agentregistry_service.SearchSkillsRequest.serialize,
                response_deserializer=agentregistry_service.SearchSkillsResponse.deserialize,
            )
        return self._stubs["search_skills"]

    @property
    def create_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.CreateSkillRevisionRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create skill revision method over gRPC.

        Creates a new immutable revision and triggers
        validation pipelines.

        Returns:
            Callable[[~.CreateSkillRevisionRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_skill_revision" not in self._stubs:
            self._stubs["create_skill_revision"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/CreateSkillRevision",
                request_serializer=agentregistry_service.CreateSkillRevisionRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_skill_revision"]

    @property
    def get_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.GetSkillRevisionRequest], Awaitable[skill.SkillRevision]
    ]:
        r"""Return a callable for the get skill revision method over gRPC.

        Gets details of a single immutable Revision.

        Returns:
            Callable[[~.GetSkillRevisionRequest],
                    Awaitable[~.SkillRevision]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_skill_revision" not in self._stubs:
            self._stubs["get_skill_revision"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetSkillRevision",
                request_serializer=agentregistry_service.GetSkillRevisionRequest.serialize,
                response_deserializer=skill.SkillRevision.deserialize,
            )
        return self._stubs["get_skill_revision"]

    @property
    def delete_skill_revision(
        self,
    ) -> Callable[
        [agentregistry_service.DeleteSkillRevisionRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete skill revision method over gRPC.

        Deletes a specific revision (restricted to admins to
        purge accidentally committed secrets).

        Returns:
            Callable[[~.DeleteSkillRevisionRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_skill_revision" not in self._stubs:
            self._stubs["delete_skill_revision"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/DeleteSkillRevision",
                request_serializer=agentregistry_service.DeleteSkillRevisionRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_skill_revision"]

    @property
    def list_skill_revisions(
        self,
    ) -> Callable[
        [agentregistry_service.ListSkillRevisionsRequest],
        Awaitable[agentregistry_service.ListSkillRevisionsResponse],
    ]:
        r"""Return a callable for the list skill revisions method over gRPC.

        Lists all revisions belonging to a parent Skill.

        Returns:
            Callable[[~.ListSkillRevisionsRequest],
                    Awaitable[~.ListSkillRevisionsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_skill_revisions" not in self._stubs:
            self._stubs["list_skill_revisions"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListSkillRevisions",
                request_serializer=agentregistry_service.ListSkillRevisionsRequest.serialize,
                response_deserializer=agentregistry_service.ListSkillRevisionsResponse.deserialize,
            )
        return self._stubs["list_skill_revisions"]

    @property
    def get_publisher(
        self,
    ) -> Callable[
        [agentregistry_service.GetPublisherRequest], Awaitable[skill.Publisher]
    ]:
        r"""Return a callable for the get publisher method over gRPC.

        Fetches details of a specific Publisher.

        Returns:
            Callable[[~.GetPublisherRequest],
                    Awaitable[~.Publisher]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_publisher" not in self._stubs:
            self._stubs["get_publisher"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetPublisher",
                request_serializer=agentregistry_service.GetPublisherRequest.serialize,
                response_deserializer=skill.Publisher.deserialize,
            )
        return self._stubs["get_publisher"]

    @property
    def list_publishers(
        self,
    ) -> Callable[
        [agentregistry_service.ListPublishersRequest],
        Awaitable[agentregistry_service.ListPublishersResponse],
    ]:
        r"""Return a callable for the list publishers method over gRPC.

        Lists all Publishers in a location.

        Returns:
            Callable[[~.ListPublishersRequest],
                    Awaitable[~.ListPublishersResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_publishers" not in self._stubs:
            self._stubs["list_publishers"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListPublishers",
                request_serializer=agentregistry_service.ListPublishersRequest.serialize,
                response_deserializer=agentregistry_service.ListPublishersResponse.deserialize,
            )
        return self._stubs["list_publishers"]

    @property
    def get_ai_application(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationRequest],
        Awaitable[ai_application.AiApplication],
    ]:
        r"""Return a callable for the get ai application method over gRPC.

        Gets details of a single AI Application.

        Returns:
            Callable[[~.GetAiApplicationRequest],
                    Awaitable[~.AiApplication]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_ai_application" not in self._stubs:
            self._stubs["get_ai_application"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetAiApplication",
                request_serializer=agentregistry_service.GetAiApplicationRequest.serialize,
                response_deserializer=ai_application.AiApplication.deserialize,
            )
        return self._stubs["get_ai_application"]

    @property
    def list_ai_applications(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationsRequest],
        Awaitable[agentregistry_service.ListAiApplicationsResponse],
    ]:
        r"""Return a callable for the list ai applications method over gRPC.

        Lists AI Applications in a given project and
        location.

        Returns:
            Callable[[~.ListAiApplicationsRequest],
                    Awaitable[~.ListAiApplicationsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_ai_applications" not in self._stubs:
            self._stubs["list_ai_applications"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListAiApplications",
                request_serializer=agentregistry_service.ListAiApplicationsRequest.serialize,
                response_deserializer=agentregistry_service.ListAiApplicationsResponse.deserialize,
            )
        return self._stubs["list_ai_applications"]

    @property
    def get_ai_application_agent(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationAgentRequest], Awaitable[agent.Agent]
    ]:
        r"""Return a callable for the get ai application agent method over gRPC.

        Gets details of a single Agent under an AI
        Application.

        Returns:
            Callable[[~.GetAiApplicationAgentRequest],
                    Awaitable[~.Agent]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_ai_application_agent" not in self._stubs:
            self._stubs["get_ai_application_agent"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationAgent",
                request_serializer=agentregistry_service.GetAiApplicationAgentRequest.serialize,
                response_deserializer=agent.Agent.deserialize,
            )
        return self._stubs["get_ai_application_agent"]

    @property
    def list_ai_application_agents(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationAgentsRequest],
        Awaitable[agentregistry_service.ListAiApplicationAgentsResponse],
    ]:
        r"""Return a callable for the list ai application agents method over gRPC.

        Lists Agents under an AI Application.

        Returns:
            Callable[[~.ListAiApplicationAgentsRequest],
                    Awaitable[~.ListAiApplicationAgentsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_ai_application_agents" not in self._stubs:
            self._stubs["list_ai_application_agents"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationAgents",
                    request_serializer=agentregistry_service.ListAiApplicationAgentsRequest.serialize,
                    response_deserializer=agentregistry_service.ListAiApplicationAgentsResponse.deserialize,
                )
            )
        return self._stubs["list_ai_application_agents"]

    @property
    def get_ai_application_mcp_server(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationMcpServerRequest],
        Awaitable[mcp_server.McpServer],
    ]:
        r"""Return a callable for the get ai application mcp server method over gRPC.

        Gets details of a single McpServer under an AI
        Application.

        Returns:
            Callable[[~.GetAiApplicationMcpServerRequest],
                    Awaitable[~.McpServer]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_ai_application_mcp_server" not in self._stubs:
            self._stubs["get_ai_application_mcp_server"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationMcpServer",
                    request_serializer=agentregistry_service.GetAiApplicationMcpServerRequest.serialize,
                    response_deserializer=mcp_server.McpServer.deserialize,
                )
            )
        return self._stubs["get_ai_application_mcp_server"]

    @property
    def list_ai_application_mcp_servers(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationMcpServersRequest],
        Awaitable[agentregistry_service.ListAiApplicationMcpServersResponse],
    ]:
        r"""Return a callable for the list ai application mcp
        servers method over gRPC.

        Lists McpServers under an AI Application.

        Returns:
            Callable[[~.ListAiApplicationMcpServersRequest],
                    Awaitable[~.ListAiApplicationMcpServersResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_ai_application_mcp_servers" not in self._stubs:
            self._stubs["list_ai_application_mcp_servers"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationMcpServers",
                    request_serializer=agentregistry_service.ListAiApplicationMcpServersRequest.serialize,
                    response_deserializer=agentregistry_service.ListAiApplicationMcpServersResponse.deserialize,
                )
            )
        return self._stubs["list_ai_application_mcp_servers"]

    @property
    def get_finding(
        self,
    ) -> Callable[
        [agentregistry_service.GetFindingRequest], Awaitable[finding.Finding]
    ]:
        r"""Return a callable for the get finding method over gRPC.

        Gets details of a single Finding.

        Returns:
            Callable[[~.GetFindingRequest],
                    Awaitable[~.Finding]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_finding" not in self._stubs:
            self._stubs["get_finding"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetFinding",
                request_serializer=agentregistry_service.GetFindingRequest.serialize,
                response_deserializer=finding.Finding.deserialize,
            )
        return self._stubs["get_finding"]

    @property
    def list_findings(
        self,
    ) -> Callable[
        [agentregistry_service.ListFindingsRequest],
        Awaitable[agentregistry_service.ListFindingsResponse],
    ]:
        r"""Return a callable for the list findings method over gRPC.

        Lists Findings in a given project and location.

        Returns:
            Callable[[~.ListFindingsRequest],
                    Awaitable[~.ListFindingsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_findings" not in self._stubs:
            self._stubs["list_findings"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/ListFindings",
                request_serializer=agentregistry_service.ListFindingsRequest.serialize,
                response_deserializer=agentregistry_service.ListFindingsResponse.deserialize,
            )
        return self._stubs["list_findings"]

    @property
    def get_ai_application_endpoint(
        self,
    ) -> Callable[
        [agentregistry_service.GetAiApplicationEndpointRequest],
        Awaitable[endpoint.Endpoint],
    ]:
        r"""Return a callable for the get ai application endpoint method over gRPC.

        Gets details of a single Endpoint under an AI
        Application.

        Returns:
            Callable[[~.GetAiApplicationEndpointRequest],
                    Awaitable[~.Endpoint]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_ai_application_endpoint" not in self._stubs:
            self._stubs["get_ai_application_endpoint"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationEndpoint",
                    request_serializer=agentregistry_service.GetAiApplicationEndpointRequest.serialize,
                    response_deserializer=endpoint.Endpoint.deserialize,
                )
            )
        return self._stubs["get_ai_application_endpoint"]

    @property
    def list_ai_application_endpoints(
        self,
    ) -> Callable[
        [agentregistry_service.ListAiApplicationEndpointsRequest],
        Awaitable[agentregistry_service.ListAiApplicationEndpointsResponse],
    ]:
        r"""Return a callable for the list ai application endpoints method over gRPC.

        Lists Endpoints under an AI Application.

        Returns:
            Callable[[~.ListAiApplicationEndpointsRequest],
                    Awaitable[~.ListAiApplicationEndpointsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_ai_application_endpoints" not in self._stubs:
            self._stubs["list_ai_application_endpoints"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationEndpoints",
                    request_serializer=agentregistry_service.ListAiApplicationEndpointsRequest.serialize,
                    response_deserializer=agentregistry_service.ListAiApplicationEndpointsResponse.deserialize,
                )
            )
        return self._stubs["list_ai_application_endpoints"]

    @property
    def get_skill_encryption_spec(
        self,
    ) -> Callable[
        [agentregistry_service.GetSkillEncryptionSpecRequest],
        Awaitable[skill_encryption_spec.SkillEncryptionSpec],
    ]:
        r"""Return a callable for the get skill encryption spec method over gRPC.

        =========================================================================
        # Skill Encryption Spec Service Methods

        Gets the customer-managed encryption key (CMEK)
        configuration for Skills in a specific project and
        location.

        Returns:
            Callable[[~.GetSkillEncryptionSpecRequest],
                    Awaitable[~.SkillEncryptionSpec]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_skill_encryption_spec" not in self._stubs:
            self._stubs["get_skill_encryption_spec"] = self._logged_channel.unary_unary(
                "/google.cloud.agentregistry.v1.AgentRegistry/GetSkillEncryptionSpec",
                request_serializer=agentregistry_service.GetSkillEncryptionSpecRequest.serialize,
                response_deserializer=skill_encryption_spec.SkillEncryptionSpec.deserialize,
            )
        return self._stubs["get_skill_encryption_spec"]

    @property
    def update_skill_encryption_spec(
        self,
    ) -> Callable[
        [agentregistry_service.UpdateSkillEncryptionSpecRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update skill encryption spec method over gRPC.

        Updates the customer-managed encryption key (CMEK) configuration
        for Skills in a specific project and location.

        This method is only allowed when no Skills exist in the target
        project and location. If any Skill already exists in the
        location, the request fails with ``FAILED_PRECONDITION``.

        Returns:
            Callable[[~.UpdateSkillEncryptionSpecRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_skill_encryption_spec" not in self._stubs:
            self._stubs["update_skill_encryption_spec"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.agentregistry.v1.AgentRegistry/UpdateSkillEncryptionSpec",
                    request_serializer=agentregistry_service.UpdateSkillEncryptionSpecRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_skill_encryption_spec"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.list_agents: self._wrap_async_method(
                self.list_agents,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAgents",
            ),
            self.search_agents: self._wrap_async_method(
                self.search_agents,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/SearchAgents",
            ),
            self.get_agent: self._wrap_async_method(
                self.get_agent,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAgent",
            ),
            self.list_endpoints: self._wrap_async_method(
                self.list_endpoints,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListEndpoints",
            ),
            self.get_endpoint: self._wrap_async_method(
                self.get_endpoint,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetEndpoint",
            ),
            self.list_mcp_servers: self._wrap_async_method(
                self.list_mcp_servers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListMcpServers",
            ),
            self.search_mcp_servers: self._wrap_async_method(
                self.search_mcp_servers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/SearchMcpServers",
            ),
            self.get_mcp_server: self._wrap_async_method(
                self.get_mcp_server,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetMcpServer",
            ),
            self.list_services: self._wrap_async_method(
                self.list_services,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListServices",
            ),
            self.get_service: self._wrap_async_method(
                self.get_service,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetService",
            ),
            self.create_service: self._wrap_async_method(
                self.create_service,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateService",
            ),
            self.update_service: self._wrap_async_method(
                self.update_service,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateService",
            ),
            self.delete_service: self._wrap_async_method(
                self.delete_service,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteService",
            ),
            self.list_bindings: self._wrap_async_method(
                self.list_bindings,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListBindings",
            ),
            self.get_binding: self._wrap_async_method(
                self.get_binding,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetBinding",
            ),
            self.create_binding: self._wrap_async_method(
                self.create_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateBinding",
            ),
            self.update_binding: self._wrap_async_method(
                self.update_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateBinding",
            ),
            self.delete_binding: self._wrap_async_method(
                self.delete_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteBinding",
            ),
            self.fetch_available_bindings: self._wrap_async_method(
                self.fetch_available_bindings,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/FetchAvailableBindings",
            ),
            self.create_skill: self._wrap_async_method(
                self.create_skill,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateSkill",
            ),
            self.get_skill: self._wrap_async_method(
                self.get_skill,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetSkill",
            ),
            self.update_skill: self._wrap_async_method(
                self.update_skill,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateSkill",
            ),
            self.delete_skill: self._wrap_async_method(
                self.delete_skill,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteSkill",
            ),
            self.list_skills: self._wrap_async_method(
                self.list_skills,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListSkills",
            ),
            self.search_skills: self._wrap_async_method(
                self.search_skills,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/SearchSkills",
            ),
            self.create_skill_revision: self._wrap_async_method(
                self.create_skill_revision,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/CreateSkillRevision",
            ),
            self.get_skill_revision: self._wrap_async_method(
                self.get_skill_revision,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetSkillRevision",
            ),
            self.delete_skill_revision: self._wrap_async_method(
                self.delete_skill_revision,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/DeleteSkillRevision",
            ),
            self.list_skill_revisions: self._wrap_async_method(
                self.list_skill_revisions,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListSkillRevisions",
            ),
            self.get_publisher: self._wrap_async_method(
                self.get_publisher,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetPublisher",
            ),
            self.list_publishers: self._wrap_async_method(
                self.list_publishers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListPublishers",
            ),
            self.get_ai_application: self._wrap_async_method(
                self.get_ai_application,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplication",
            ),
            self.list_ai_applications: self._wrap_async_method(
                self.list_ai_applications,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplications",
            ),
            self.get_ai_application_agent: self._wrap_async_method(
                self.get_ai_application_agent,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationAgent",
            ),
            self.list_ai_application_agents: self._wrap_async_method(
                self.list_ai_application_agents,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationAgents",
            ),
            self.get_ai_application_mcp_server: self._wrap_async_method(
                self.get_ai_application_mcp_server,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationMcpServer",
            ),
            self.list_ai_application_mcp_servers: self._wrap_async_method(
                self.list_ai_application_mcp_servers,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationMcpServers",
            ),
            self.get_finding: self._wrap_async_method(
                self.get_finding,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetFinding",
            ),
            self.list_findings: self._wrap_async_method(
                self.list_findings,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListFindings",
            ),
            self.get_ai_application_endpoint: self._wrap_async_method(
                self.get_ai_application_endpoint,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetAiApplicationEndpoint",
            ),
            self.list_ai_application_endpoints: self._wrap_async_method(
                self.list_ai_application_endpoints,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/ListAiApplicationEndpoints",
            ),
            self.get_skill_encryption_spec: self._wrap_async_method(
                self.get_skill_encryption_spec,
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
                method_name="google.cloud.agentregistry.v1.AgentRegistry/GetSkillEncryptionSpec",
            ),
            self.update_skill_encryption_spec: self._wrap_async_method(
                self.update_skill_encryption_spec,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.agentregistry.v1.AgentRegistry/UpdateSkillEncryptionSpec",
            ),
            self.get_location: self._wrap_async_method(
                self.get_location,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/GetLocation",
            ),
            self.list_locations: self._wrap_async_method(
                self.list_locations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/ListLocations",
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
    def list_locations(
        self,
    ) -> Callable[
        [locations_pb2.ListLocationsRequest], locations_pb2.ListLocationsResponse
    ]:
        r"""Return a callable for the list locations method over gRPC."""
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_locations" not in self._stubs:
            self._stubs["list_locations"] = self._logged_channel.unary_unary(
                "/google.cloud.location.Locations/ListLocations",
                request_serializer=locations_pb2.ListLocationsRequest.SerializeToString,
                response_deserializer=locations_pb2.ListLocationsResponse.FromString,
            )
        return self._stubs["list_locations"]

    @property
    def get_location(
        self,
    ) -> Callable[[locations_pb2.GetLocationRequest], locations_pb2.Location]:
        r"""Return a callable for the list locations method over gRPC."""
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_location" not in self._stubs:
            self._stubs["get_location"] = self._logged_channel.unary_unary(
                "/google.cloud.location.Locations/GetLocation",
                request_serializer=locations_pb2.GetLocationRequest.SerializeToString,
                response_deserializer=locations_pb2.Location.FromString,
            )
        return self._stubs["get_location"]


__all__ = ("AgentRegistryGrpcAsyncIOTransport",)
