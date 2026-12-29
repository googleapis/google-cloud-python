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

import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
import google.protobuf.message
import grpc  # type: ignore
import proto  # type: ignore
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, grpc_helpers_async
from google.api_core import retry_async as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.transport.grpc import SslCredentials  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.maps.mapmanagement_v2beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.maps.mapmanagement_v2beta._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.maps.mapmanagement_v2beta.types import map_management_service

from .base import DEFAULT_CLIENT_INFO, MapManagementTransport
from .grpc import MapManagementGrpcTransport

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
                    "serviceName": "google.maps.mapmanagement.v2beta.MapManagement",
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
                    "serviceName": "google.maps.mapmanagement.v2beta.MapManagement",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class MapManagementGrpcAsyncIOTransport(MapManagementTransport):
    """gRPC AsyncIO backend transport for MapManagement.

    The Map Management API uses your inputs to create and manage Google
    Cloud based styling resources for Google Maps.

    Using this API, you can can create and manage MapConfigs (Map IDs),
    StyleConfigs (JSON-based styling), and MapContextConfigs
    (associations between styles, datasets, and map variants).

    This API offers features through three channels:

    - ``v2alpha``: Experimental features.
    - ``v2beta``: Preview features, recommended for early adoption.
    - ``v2``: General Availability (GA) features.

    Capabilities described here are generally available across both the
    v2alpha and v2beta endpoints.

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
        host: str = "mapmanagement.googleapis.com",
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
        host: str = "mapmanagement.googleapis.com",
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
                 The hostname to connect to (default: 'mapmanagement.googleapis.com').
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
    def create_map_config(
        self,
    ) -> Callable[
        [map_management_service.CreateMapConfigRequest],
        Awaitable[map_management_service.MapConfig],
    ]:
        r"""Return a callable for the create map config method over gRPC.

        Creates a MapConfig in a project.

        Returns:
            Callable[[~.CreateMapConfigRequest],
                    Awaitable[~.MapConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_map_config" not in self._stubs:
            self._stubs["create_map_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/CreateMapConfig",
                request_serializer=map_management_service.CreateMapConfigRequest.serialize,
                response_deserializer=map_management_service.MapConfig.deserialize,
            )
        return self._stubs["create_map_config"]

    @property
    def get_map_config(
        self,
    ) -> Callable[
        [map_management_service.GetMapConfigRequest],
        Awaitable[map_management_service.MapConfig],
    ]:
        r"""Return a callable for the get map config method over gRPC.

        Gets a MapConfig.

        Returns:
            Callable[[~.GetMapConfigRequest],
                    Awaitable[~.MapConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_map_config" not in self._stubs:
            self._stubs["get_map_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/GetMapConfig",
                request_serializer=map_management_service.GetMapConfigRequest.serialize,
                response_deserializer=map_management_service.MapConfig.deserialize,
            )
        return self._stubs["get_map_config"]

    @property
    def list_map_configs(
        self,
    ) -> Callable[
        [map_management_service.ListMapConfigsRequest],
        Awaitable[map_management_service.ListMapConfigsResponse],
    ]:
        r"""Return a callable for the list map configs method over gRPC.

        Lists MapConfigs for a project.

        Returns:
            Callable[[~.ListMapConfigsRequest],
                    Awaitable[~.ListMapConfigsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_map_configs" not in self._stubs:
            self._stubs["list_map_configs"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/ListMapConfigs",
                request_serializer=map_management_service.ListMapConfigsRequest.serialize,
                response_deserializer=map_management_service.ListMapConfigsResponse.deserialize,
            )
        return self._stubs["list_map_configs"]

    @property
    def update_map_config(
        self,
    ) -> Callable[
        [map_management_service.UpdateMapConfigRequest],
        Awaitable[map_management_service.MapConfig],
    ]:
        r"""Return a callable for the update map config method over gRPC.

        Updates a MapConfig.

        Returns:
            Callable[[~.UpdateMapConfigRequest],
                    Awaitable[~.MapConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_map_config" not in self._stubs:
            self._stubs["update_map_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/UpdateMapConfig",
                request_serializer=map_management_service.UpdateMapConfigRequest.serialize,
                response_deserializer=map_management_service.MapConfig.deserialize,
            )
        return self._stubs["update_map_config"]

    @property
    def delete_map_config(
        self,
    ) -> Callable[
        [map_management_service.DeleteMapConfigRequest], Awaitable[empty_pb2.Empty]
    ]:
        r"""Return a callable for the delete map config method over gRPC.

        Deletes a MapConfig.

        Returns:
            Callable[[~.DeleteMapConfigRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_map_config" not in self._stubs:
            self._stubs["delete_map_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/DeleteMapConfig",
                request_serializer=map_management_service.DeleteMapConfigRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_map_config"]

    @property
    def create_style_config(
        self,
    ) -> Callable[
        [map_management_service.CreateStyleConfigRequest],
        Awaitable[map_management_service.StyleConfig],
    ]:
        r"""Return a callable for the create style config method over gRPC.

        Creates a StyleConfig.

        Returns:
            Callable[[~.CreateStyleConfigRequest],
                    Awaitable[~.StyleConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_style_config" not in self._stubs:
            self._stubs["create_style_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/CreateStyleConfig",
                request_serializer=map_management_service.CreateStyleConfigRequest.serialize,
                response_deserializer=map_management_service.StyleConfig.deserialize,
            )
        return self._stubs["create_style_config"]

    @property
    def get_style_config(
        self,
    ) -> Callable[
        [map_management_service.GetStyleConfigRequest],
        Awaitable[map_management_service.StyleConfig],
    ]:
        r"""Return a callable for the get style config method over gRPC.

        Gets a StyleConfig.

        Returns:
            Callable[[~.GetStyleConfigRequest],
                    Awaitable[~.StyleConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_style_config" not in self._stubs:
            self._stubs["get_style_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/GetStyleConfig",
                request_serializer=map_management_service.GetStyleConfigRequest.serialize,
                response_deserializer=map_management_service.StyleConfig.deserialize,
            )
        return self._stubs["get_style_config"]

    @property
    def list_style_configs(
        self,
    ) -> Callable[
        [map_management_service.ListStyleConfigsRequest],
        Awaitable[map_management_service.ListStyleConfigsResponse],
    ]:
        r"""Return a callable for the list style configs method over gRPC.

        Lists StyleConfigs.

        Returns:
            Callable[[~.ListStyleConfigsRequest],
                    Awaitable[~.ListStyleConfigsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_style_configs" not in self._stubs:
            self._stubs["list_style_configs"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/ListStyleConfigs",
                request_serializer=map_management_service.ListStyleConfigsRequest.serialize,
                response_deserializer=map_management_service.ListStyleConfigsResponse.deserialize,
            )
        return self._stubs["list_style_configs"]

    @property
    def update_style_config(
        self,
    ) -> Callable[
        [map_management_service.UpdateStyleConfigRequest],
        Awaitable[map_management_service.StyleConfig],
    ]:
        r"""Return a callable for the update style config method over gRPC.

        Updates a StyleConfig.

        Returns:
            Callable[[~.UpdateStyleConfigRequest],
                    Awaitable[~.StyleConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_style_config" not in self._stubs:
            self._stubs["update_style_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/UpdateStyleConfig",
                request_serializer=map_management_service.UpdateStyleConfigRequest.serialize,
                response_deserializer=map_management_service.StyleConfig.deserialize,
            )
        return self._stubs["update_style_config"]

    @property
    def delete_style_config(
        self,
    ) -> Callable[
        [map_management_service.DeleteStyleConfigRequest], Awaitable[empty_pb2.Empty]
    ]:
        r"""Return a callable for the delete style config method over gRPC.

        Deletes a StyleConfig.

        Returns:
            Callable[[~.DeleteStyleConfigRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_style_config" not in self._stubs:
            self._stubs["delete_style_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/DeleteStyleConfig",
                request_serializer=map_management_service.DeleteStyleConfigRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_style_config"]

    @property
    def create_map_context_config(
        self,
    ) -> Callable[
        [map_management_service.CreateMapContextConfigRequest],
        Awaitable[map_management_service.MapContextConfig],
    ]:
        r"""Return a callable for the create map context config method over gRPC.

        Creates a MapContextConfig.

        Returns:
            Callable[[~.CreateMapContextConfigRequest],
                    Awaitable[~.MapContextConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_map_context_config" not in self._stubs:
            self._stubs["create_map_context_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/CreateMapContextConfig",
                request_serializer=map_management_service.CreateMapContextConfigRequest.serialize,
                response_deserializer=map_management_service.MapContextConfig.deserialize,
            )
        return self._stubs["create_map_context_config"]

    @property
    def get_map_context_config(
        self,
    ) -> Callable[
        [map_management_service.GetMapContextConfigRequest],
        Awaitable[map_management_service.MapContextConfig],
    ]:
        r"""Return a callable for the get map context config method over gRPC.

        Gets a MapContextConfig.

        Returns:
            Callable[[~.GetMapContextConfigRequest],
                    Awaitable[~.MapContextConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_map_context_config" not in self._stubs:
            self._stubs["get_map_context_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/GetMapContextConfig",
                request_serializer=map_management_service.GetMapContextConfigRequest.serialize,
                response_deserializer=map_management_service.MapContextConfig.deserialize,
            )
        return self._stubs["get_map_context_config"]

    @property
    def list_map_context_configs(
        self,
    ) -> Callable[
        [map_management_service.ListMapContextConfigsRequest],
        Awaitable[map_management_service.ListMapContextConfigsResponse],
    ]:
        r"""Return a callable for the list map context configs method over gRPC.

        Lists MapContextConfigs.

        Returns:
            Callable[[~.ListMapContextConfigsRequest],
                    Awaitable[~.ListMapContextConfigsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_map_context_configs" not in self._stubs:
            self._stubs["list_map_context_configs"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/ListMapContextConfigs",
                request_serializer=map_management_service.ListMapContextConfigsRequest.serialize,
                response_deserializer=map_management_service.ListMapContextConfigsResponse.deserialize,
            )
        return self._stubs["list_map_context_configs"]

    @property
    def update_map_context_config(
        self,
    ) -> Callable[
        [map_management_service.UpdateMapContextConfigRequest],
        Awaitable[map_management_service.MapContextConfig],
    ]:
        r"""Return a callable for the update map context config method over gRPC.

        Updates a MapContextConfig.

        Returns:
            Callable[[~.UpdateMapContextConfigRequest],
                    Awaitable[~.MapContextConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_map_context_config" not in self._stubs:
            self._stubs["update_map_context_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/UpdateMapContextConfig",
                request_serializer=map_management_service.UpdateMapContextConfigRequest.serialize,
                response_deserializer=map_management_service.MapContextConfig.deserialize,
            )
        return self._stubs["update_map_context_config"]

    @property
    def delete_map_context_config(
        self,
    ) -> Callable[
        [map_management_service.DeleteMapContextConfigRequest],
        Awaitable[empty_pb2.Empty],
    ]:
        r"""Return a callable for the delete map context config method over gRPC.

        Deletes a MapContextConfig.

        Returns:
            Callable[[~.DeleteMapContextConfigRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_map_context_config" not in self._stubs:
            self._stubs["delete_map_context_config"] = self._logged_channel.unary_unary(
                "/google.maps.mapmanagement.v2beta.MapManagement/DeleteMapContextConfig",
                request_serializer=map_management_service.DeleteMapContextConfigRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_map_context_config"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.create_map_config: self._wrap_async_method(
                self.create_map_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/CreateMapConfig",
            ),
            self.get_map_config: self._wrap_async_method(
                self.get_map_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/GetMapConfig",
            ),
            self.list_map_configs: self._wrap_async_method(
                self.list_map_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/ListMapConfigs",
            ),
            self.update_map_config: self._wrap_async_method(
                self.update_map_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/UpdateMapConfig",
            ),
            self.delete_map_config: self._wrap_async_method(
                self.delete_map_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/DeleteMapConfig",
            ),
            self.create_style_config: self._wrap_async_method(
                self.create_style_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/CreateStyleConfig",
            ),
            self.get_style_config: self._wrap_async_method(
                self.get_style_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/GetStyleConfig",
            ),
            self.list_style_configs: self._wrap_async_method(
                self.list_style_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/ListStyleConfigs",
            ),
            self.update_style_config: self._wrap_async_method(
                self.update_style_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/UpdateStyleConfig",
            ),
            self.delete_style_config: self._wrap_async_method(
                self.delete_style_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/DeleteStyleConfig",
            ),
            self.create_map_context_config: self._wrap_async_method(
                self.create_map_context_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/CreateMapContextConfig",
            ),
            self.get_map_context_config: self._wrap_async_method(
                self.get_map_context_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/GetMapContextConfig",
            ),
            self.list_map_context_configs: self._wrap_async_method(
                self.list_map_context_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/ListMapContextConfigs",
            ),
            self.update_map_context_config: self._wrap_async_method(
                self.update_map_context_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/UpdateMapContextConfig",
            ),
            self.delete_map_context_config: self._wrap_async_method(
                self.delete_map_context_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.maps.mapmanagement.v2beta.MapManagement/DeleteMapContextConfig",
            ),
        }

    def close(self):
        return self._logged_channel.close()

    @property
    def kind(self) -> str:
        return "grpc_asyncio"


__all__ = ("MapManagementGrpcAsyncIOTransport",)
