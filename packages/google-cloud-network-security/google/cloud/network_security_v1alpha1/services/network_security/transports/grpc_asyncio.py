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
from google.iam.v1 import (
    iam_policy_pb2,  # type: ignore
    policy_pb2,  # type: ignore
)
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.cloud.network_security_v1alpha1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.network_security_v1alpha1._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.network_security_v1alpha1.types import (
    authorization_policy,
    authz_policy,
    backend_authentication_config,
    client_tls_policy,
    gateway_security_policy,
    gateway_security_policy_rule,
    server_tls_policy,
    tls_inspection_policy,
    url_list,
)
from google.cloud.network_security_v1alpha1.types import (
    authorization_policy as gcn_authorization_policy,
)
from google.cloud.network_security_v1alpha1.types import (
    authz_policy as gcn_authz_policy,
)
from google.cloud.network_security_v1alpha1.types import (
    backend_authentication_config as gcn_backend_authentication_config,
)
from google.cloud.network_security_v1alpha1.types import (
    client_tls_policy as gcn_client_tls_policy,
)
from google.cloud.network_security_v1alpha1.types import (
    gateway_security_policy as gcn_gateway_security_policy,
)
from google.cloud.network_security_v1alpha1.types import (
    gateway_security_policy_rule as gcn_gateway_security_policy_rule,
)
from google.cloud.network_security_v1alpha1.types import (
    server_tls_policy as gcn_server_tls_policy,
)
from google.cloud.network_security_v1alpha1.types import (
    tls_inspection_policy as gcn_tls_inspection_policy,
)
from google.cloud.network_security_v1alpha1.types import url_list as gcn_url_list

from .base import DEFAULT_CLIENT_INFO, NetworkSecurityTransport
from .grpc import NetworkSecurityGrpcTransport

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
                    "serviceName": "google.cloud.networksecurity.v1alpha1.NetworkSecurity",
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
                    "serviceName": "google.cloud.networksecurity.v1alpha1.NetworkSecurity",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class NetworkSecurityGrpcAsyncIOTransport(NetworkSecurityTransport):
    """gRPC AsyncIO backend transport for NetworkSecurity.

    Network Security API provides resources to configure
    authentication and authorization policies. Refer to per API
    resource documentation for more information.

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
        host: str = "networksecurity.googleapis.com",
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
        host: str = "networksecurity.googleapis.com",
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
                 The hostname to connect to (default: 'networksecurity.googleapis.com').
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
    def list_authorization_policies(
        self,
    ) -> Callable[
        [authorization_policy.ListAuthorizationPoliciesRequest],
        Awaitable[authorization_policy.ListAuthorizationPoliciesResponse],
    ]:
        r"""Return a callable for the list authorization policies method over gRPC.

        Lists AuthorizationPolicies in a given project and
        location.

        Returns:
            Callable[[~.ListAuthorizationPoliciesRequest],
                    Awaitable[~.ListAuthorizationPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_authorization_policies" not in self._stubs:
            self._stubs["list_authorization_policies"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListAuthorizationPolicies",
                    request_serializer=authorization_policy.ListAuthorizationPoliciesRequest.serialize,
                    response_deserializer=authorization_policy.ListAuthorizationPoliciesResponse.deserialize,
                )
            )
        return self._stubs["list_authorization_policies"]

    @property
    def get_authorization_policy(
        self,
    ) -> Callable[
        [authorization_policy.GetAuthorizationPolicyRequest],
        Awaitable[authorization_policy.AuthorizationPolicy],
    ]:
        r"""Return a callable for the get authorization policy method over gRPC.

        Gets details of a single AuthorizationPolicy.

        Returns:
            Callable[[~.GetAuthorizationPolicyRequest],
                    Awaitable[~.AuthorizationPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_authorization_policy" not in self._stubs:
            self._stubs["get_authorization_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetAuthorizationPolicy",
                request_serializer=authorization_policy.GetAuthorizationPolicyRequest.serialize,
                response_deserializer=authorization_policy.AuthorizationPolicy.deserialize,
            )
        return self._stubs["get_authorization_policy"]

    @property
    def create_authorization_policy(
        self,
    ) -> Callable[
        [gcn_authorization_policy.CreateAuthorizationPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create authorization policy method over gRPC.

        Creates a new AuthorizationPolicy in a given project
        and location.

        Returns:
            Callable[[~.CreateAuthorizationPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_authorization_policy" not in self._stubs:
            self._stubs["create_authorization_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateAuthorizationPolicy",
                    request_serializer=gcn_authorization_policy.CreateAuthorizationPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_authorization_policy"]

    @property
    def update_authorization_policy(
        self,
    ) -> Callable[
        [gcn_authorization_policy.UpdateAuthorizationPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update authorization policy method over gRPC.

        Updates the parameters of a single
        AuthorizationPolicy.

        Returns:
            Callable[[~.UpdateAuthorizationPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_authorization_policy" not in self._stubs:
            self._stubs["update_authorization_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateAuthorizationPolicy",
                    request_serializer=gcn_authorization_policy.UpdateAuthorizationPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_authorization_policy"]

    @property
    def delete_authorization_policy(
        self,
    ) -> Callable[
        [authorization_policy.DeleteAuthorizationPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete authorization policy method over gRPC.

        Deletes a single AuthorizationPolicy.

        Returns:
            Callable[[~.DeleteAuthorizationPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_authorization_policy" not in self._stubs:
            self._stubs["delete_authorization_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteAuthorizationPolicy",
                    request_serializer=authorization_policy.DeleteAuthorizationPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_authorization_policy"]

    @property
    def list_backend_authentication_configs(
        self,
    ) -> Callable[
        [backend_authentication_config.ListBackendAuthenticationConfigsRequest],
        Awaitable[
            backend_authentication_config.ListBackendAuthenticationConfigsResponse
        ],
    ]:
        r"""Return a callable for the list backend authentication
        configs method over gRPC.

        Lists BackendAuthenticationConfigs in a given project
        and location.

        Returns:
            Callable[[~.ListBackendAuthenticationConfigsRequest],
                    Awaitable[~.ListBackendAuthenticationConfigsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_backend_authentication_configs" not in self._stubs:
            self._stubs["list_backend_authentication_configs"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListBackendAuthenticationConfigs",
                    request_serializer=backend_authentication_config.ListBackendAuthenticationConfigsRequest.serialize,
                    response_deserializer=backend_authentication_config.ListBackendAuthenticationConfigsResponse.deserialize,
                )
            )
        return self._stubs["list_backend_authentication_configs"]

    @property
    def get_backend_authentication_config(
        self,
    ) -> Callable[
        [backend_authentication_config.GetBackendAuthenticationConfigRequest],
        Awaitable[backend_authentication_config.BackendAuthenticationConfig],
    ]:
        r"""Return a callable for the get backend authentication
        config method over gRPC.

        Gets details of a single BackendAuthenticationConfig
        to BackendAuthenticationConfig.

        Returns:
            Callable[[~.GetBackendAuthenticationConfigRequest],
                    Awaitable[~.BackendAuthenticationConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_backend_authentication_config" not in self._stubs:
            self._stubs["get_backend_authentication_config"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetBackendAuthenticationConfig",
                    request_serializer=backend_authentication_config.GetBackendAuthenticationConfigRequest.serialize,
                    response_deserializer=backend_authentication_config.BackendAuthenticationConfig.deserialize,
                )
            )
        return self._stubs["get_backend_authentication_config"]

    @property
    def create_backend_authentication_config(
        self,
    ) -> Callable[
        [gcn_backend_authentication_config.CreateBackendAuthenticationConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create backend authentication
        config method over gRPC.

        Creates a new BackendAuthenticationConfig in a given
        project and location.

        Returns:
            Callable[[~.CreateBackendAuthenticationConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_backend_authentication_config" not in self._stubs:
            self._stubs["create_backend_authentication_config"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateBackendAuthenticationConfig",
                    request_serializer=gcn_backend_authentication_config.CreateBackendAuthenticationConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_backend_authentication_config"]

    @property
    def update_backend_authentication_config(
        self,
    ) -> Callable[
        [gcn_backend_authentication_config.UpdateBackendAuthenticationConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update backend authentication
        config method over gRPC.

        Updates the parameters of a single
        BackendAuthenticationConfig to
        BackendAuthenticationConfig.

        Returns:
            Callable[[~.UpdateBackendAuthenticationConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_backend_authentication_config" not in self._stubs:
            self._stubs["update_backend_authentication_config"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateBackendAuthenticationConfig",
                    request_serializer=gcn_backend_authentication_config.UpdateBackendAuthenticationConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_backend_authentication_config"]

    @property
    def delete_backend_authentication_config(
        self,
    ) -> Callable[
        [backend_authentication_config.DeleteBackendAuthenticationConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete backend authentication
        config method over gRPC.

        Deletes a single BackendAuthenticationConfig to
        BackendAuthenticationConfig.

        Returns:
            Callable[[~.DeleteBackendAuthenticationConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_backend_authentication_config" not in self._stubs:
            self._stubs["delete_backend_authentication_config"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteBackendAuthenticationConfig",
                    request_serializer=backend_authentication_config.DeleteBackendAuthenticationConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_backend_authentication_config"]

    @property
    def list_server_tls_policies(
        self,
    ) -> Callable[
        [server_tls_policy.ListServerTlsPoliciesRequest],
        Awaitable[server_tls_policy.ListServerTlsPoliciesResponse],
    ]:
        r"""Return a callable for the list server tls policies method over gRPC.

        Lists ServerTlsPolicies in a given project and
        location.

        Returns:
            Callable[[~.ListServerTlsPoliciesRequest],
                    Awaitable[~.ListServerTlsPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_server_tls_policies" not in self._stubs:
            self._stubs["list_server_tls_policies"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListServerTlsPolicies",
                request_serializer=server_tls_policy.ListServerTlsPoliciesRequest.serialize,
                response_deserializer=server_tls_policy.ListServerTlsPoliciesResponse.deserialize,
            )
        return self._stubs["list_server_tls_policies"]

    @property
    def get_server_tls_policy(
        self,
    ) -> Callable[
        [server_tls_policy.GetServerTlsPolicyRequest],
        Awaitable[server_tls_policy.ServerTlsPolicy],
    ]:
        r"""Return a callable for the get server tls policy method over gRPC.

        Gets details of a single ServerTlsPolicy.

        Returns:
            Callable[[~.GetServerTlsPolicyRequest],
                    Awaitable[~.ServerTlsPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_server_tls_policy" not in self._stubs:
            self._stubs["get_server_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetServerTlsPolicy",
                request_serializer=server_tls_policy.GetServerTlsPolicyRequest.serialize,
                response_deserializer=server_tls_policy.ServerTlsPolicy.deserialize,
            )
        return self._stubs["get_server_tls_policy"]

    @property
    def create_server_tls_policy(
        self,
    ) -> Callable[
        [gcn_server_tls_policy.CreateServerTlsPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create server tls policy method over gRPC.

        Creates a new ServerTlsPolicy in a given project and
        location.

        Returns:
            Callable[[~.CreateServerTlsPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_server_tls_policy" not in self._stubs:
            self._stubs["create_server_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateServerTlsPolicy",
                request_serializer=gcn_server_tls_policy.CreateServerTlsPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_server_tls_policy"]

    @property
    def update_server_tls_policy(
        self,
    ) -> Callable[
        [gcn_server_tls_policy.UpdateServerTlsPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update server tls policy method over gRPC.

        Updates the parameters of a single ServerTlsPolicy.

        Returns:
            Callable[[~.UpdateServerTlsPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_server_tls_policy" not in self._stubs:
            self._stubs["update_server_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateServerTlsPolicy",
                request_serializer=gcn_server_tls_policy.UpdateServerTlsPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_server_tls_policy"]

    @property
    def delete_server_tls_policy(
        self,
    ) -> Callable[
        [server_tls_policy.DeleteServerTlsPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete server tls policy method over gRPC.

        Deletes a single ServerTlsPolicy.

        Returns:
            Callable[[~.DeleteServerTlsPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_server_tls_policy" not in self._stubs:
            self._stubs["delete_server_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteServerTlsPolicy",
                request_serializer=server_tls_policy.DeleteServerTlsPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_server_tls_policy"]

    @property
    def list_client_tls_policies(
        self,
    ) -> Callable[
        [client_tls_policy.ListClientTlsPoliciesRequest],
        Awaitable[client_tls_policy.ListClientTlsPoliciesResponse],
    ]:
        r"""Return a callable for the list client tls policies method over gRPC.

        Lists ClientTlsPolicies in a given project and
        location.

        Returns:
            Callable[[~.ListClientTlsPoliciesRequest],
                    Awaitable[~.ListClientTlsPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_client_tls_policies" not in self._stubs:
            self._stubs["list_client_tls_policies"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListClientTlsPolicies",
                request_serializer=client_tls_policy.ListClientTlsPoliciesRequest.serialize,
                response_deserializer=client_tls_policy.ListClientTlsPoliciesResponse.deserialize,
            )
        return self._stubs["list_client_tls_policies"]

    @property
    def get_client_tls_policy(
        self,
    ) -> Callable[
        [client_tls_policy.GetClientTlsPolicyRequest],
        Awaitable[client_tls_policy.ClientTlsPolicy],
    ]:
        r"""Return a callable for the get client tls policy method over gRPC.

        Gets details of a single ClientTlsPolicy.

        Returns:
            Callable[[~.GetClientTlsPolicyRequest],
                    Awaitable[~.ClientTlsPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_client_tls_policy" not in self._stubs:
            self._stubs["get_client_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetClientTlsPolicy",
                request_serializer=client_tls_policy.GetClientTlsPolicyRequest.serialize,
                response_deserializer=client_tls_policy.ClientTlsPolicy.deserialize,
            )
        return self._stubs["get_client_tls_policy"]

    @property
    def create_client_tls_policy(
        self,
    ) -> Callable[
        [gcn_client_tls_policy.CreateClientTlsPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create client tls policy method over gRPC.

        Creates a new ClientTlsPolicy in a given project and
        location.

        Returns:
            Callable[[~.CreateClientTlsPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_client_tls_policy" not in self._stubs:
            self._stubs["create_client_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateClientTlsPolicy",
                request_serializer=gcn_client_tls_policy.CreateClientTlsPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_client_tls_policy"]

    @property
    def update_client_tls_policy(
        self,
    ) -> Callable[
        [gcn_client_tls_policy.UpdateClientTlsPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update client tls policy method over gRPC.

        Updates the parameters of a single ClientTlsPolicy.

        Returns:
            Callable[[~.UpdateClientTlsPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_client_tls_policy" not in self._stubs:
            self._stubs["update_client_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateClientTlsPolicy",
                request_serializer=gcn_client_tls_policy.UpdateClientTlsPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_client_tls_policy"]

    @property
    def delete_client_tls_policy(
        self,
    ) -> Callable[
        [client_tls_policy.DeleteClientTlsPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete client tls policy method over gRPC.

        Deletes a single ClientTlsPolicy.

        Returns:
            Callable[[~.DeleteClientTlsPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_client_tls_policy" not in self._stubs:
            self._stubs["delete_client_tls_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteClientTlsPolicy",
                request_serializer=client_tls_policy.DeleteClientTlsPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_client_tls_policy"]

    @property
    def list_gateway_security_policies(
        self,
    ) -> Callable[
        [gateway_security_policy.ListGatewaySecurityPoliciesRequest],
        Awaitable[gateway_security_policy.ListGatewaySecurityPoliciesResponse],
    ]:
        r"""Return a callable for the list gateway security policies method over gRPC.

        Lists GatewaySecurityPolicies in a given project and
        location.

        Returns:
            Callable[[~.ListGatewaySecurityPoliciesRequest],
                    Awaitable[~.ListGatewaySecurityPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_gateway_security_policies" not in self._stubs:
            self._stubs["list_gateway_security_policies"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListGatewaySecurityPolicies",
                    request_serializer=gateway_security_policy.ListGatewaySecurityPoliciesRequest.serialize,
                    response_deserializer=gateway_security_policy.ListGatewaySecurityPoliciesResponse.deserialize,
                )
            )
        return self._stubs["list_gateway_security_policies"]

    @property
    def get_gateway_security_policy(
        self,
    ) -> Callable[
        [gateway_security_policy.GetGatewaySecurityPolicyRequest],
        Awaitable[gateway_security_policy.GatewaySecurityPolicy],
    ]:
        r"""Return a callable for the get gateway security policy method over gRPC.

        Gets details of a single GatewaySecurityPolicy.

        Returns:
            Callable[[~.GetGatewaySecurityPolicyRequest],
                    Awaitable[~.GatewaySecurityPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_gateway_security_policy" not in self._stubs:
            self._stubs["get_gateway_security_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetGatewaySecurityPolicy",
                    request_serializer=gateway_security_policy.GetGatewaySecurityPolicyRequest.serialize,
                    response_deserializer=gateway_security_policy.GatewaySecurityPolicy.deserialize,
                )
            )
        return self._stubs["get_gateway_security_policy"]

    @property
    def create_gateway_security_policy(
        self,
    ) -> Callable[
        [gcn_gateway_security_policy.CreateGatewaySecurityPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create gateway security policy method over gRPC.

        Creates a new GatewaySecurityPolicy in a given
        project and location.

        Returns:
            Callable[[~.CreateGatewaySecurityPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_gateway_security_policy" not in self._stubs:
            self._stubs["create_gateway_security_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateGatewaySecurityPolicy",
                    request_serializer=gcn_gateway_security_policy.CreateGatewaySecurityPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_gateway_security_policy"]

    @property
    def update_gateway_security_policy(
        self,
    ) -> Callable[
        [gcn_gateway_security_policy.UpdateGatewaySecurityPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update gateway security policy method over gRPC.

        Updates the parameters of a single
        GatewaySecurityPolicy.

        Returns:
            Callable[[~.UpdateGatewaySecurityPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_gateway_security_policy" not in self._stubs:
            self._stubs["update_gateway_security_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateGatewaySecurityPolicy",
                    request_serializer=gcn_gateway_security_policy.UpdateGatewaySecurityPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_gateway_security_policy"]

    @property
    def delete_gateway_security_policy(
        self,
    ) -> Callable[
        [gateway_security_policy.DeleteGatewaySecurityPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete gateway security policy method over gRPC.

        Deletes a single GatewaySecurityPolicy.

        Returns:
            Callable[[~.DeleteGatewaySecurityPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_gateway_security_policy" not in self._stubs:
            self._stubs["delete_gateway_security_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteGatewaySecurityPolicy",
                    request_serializer=gateway_security_policy.DeleteGatewaySecurityPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_gateway_security_policy"]

    @property
    def list_gateway_security_policy_rules(
        self,
    ) -> Callable[
        [gateway_security_policy_rule.ListGatewaySecurityPolicyRulesRequest],
        Awaitable[gateway_security_policy_rule.ListGatewaySecurityPolicyRulesResponse],
    ]:
        r"""Return a callable for the list gateway security policy
        rules method over gRPC.

        Lists GatewaySecurityPolicyRules in a given project
        and location.

        Returns:
            Callable[[~.ListGatewaySecurityPolicyRulesRequest],
                    Awaitable[~.ListGatewaySecurityPolicyRulesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_gateway_security_policy_rules" not in self._stubs:
            self._stubs["list_gateway_security_policy_rules"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListGatewaySecurityPolicyRules",
                    request_serializer=gateway_security_policy_rule.ListGatewaySecurityPolicyRulesRequest.serialize,
                    response_deserializer=gateway_security_policy_rule.ListGatewaySecurityPolicyRulesResponse.deserialize,
                )
            )
        return self._stubs["list_gateway_security_policy_rules"]

    @property
    def get_gateway_security_policy_rule(
        self,
    ) -> Callable[
        [gateway_security_policy_rule.GetGatewaySecurityPolicyRuleRequest],
        Awaitable[gateway_security_policy_rule.GatewaySecurityPolicyRule],
    ]:
        r"""Return a callable for the get gateway security policy
        rule method over gRPC.

        Gets details of a single GatewaySecurityPolicyRule.

        Returns:
            Callable[[~.GetGatewaySecurityPolicyRuleRequest],
                    Awaitable[~.GatewaySecurityPolicyRule]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_gateway_security_policy_rule" not in self._stubs:
            self._stubs["get_gateway_security_policy_rule"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetGatewaySecurityPolicyRule",
                    request_serializer=gateway_security_policy_rule.GetGatewaySecurityPolicyRuleRequest.serialize,
                    response_deserializer=gateway_security_policy_rule.GatewaySecurityPolicyRule.deserialize,
                )
            )
        return self._stubs["get_gateway_security_policy_rule"]

    @property
    def create_gateway_security_policy_rule(
        self,
    ) -> Callable[
        [gcn_gateway_security_policy_rule.CreateGatewaySecurityPolicyRuleRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create gateway security policy
        rule method over gRPC.

        Creates a new GatewaySecurityPolicy in a given
        project and location.

        Returns:
            Callable[[~.CreateGatewaySecurityPolicyRuleRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_gateway_security_policy_rule" not in self._stubs:
            self._stubs["create_gateway_security_policy_rule"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateGatewaySecurityPolicyRule",
                    request_serializer=gcn_gateway_security_policy_rule.CreateGatewaySecurityPolicyRuleRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_gateway_security_policy_rule"]

    @property
    def update_gateway_security_policy_rule(
        self,
    ) -> Callable[
        [gcn_gateway_security_policy_rule.UpdateGatewaySecurityPolicyRuleRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update gateway security policy
        rule method over gRPC.

        Updates the parameters of a single
        GatewaySecurityPolicyRule.

        Returns:
            Callable[[~.UpdateGatewaySecurityPolicyRuleRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_gateway_security_policy_rule" not in self._stubs:
            self._stubs["update_gateway_security_policy_rule"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateGatewaySecurityPolicyRule",
                    request_serializer=gcn_gateway_security_policy_rule.UpdateGatewaySecurityPolicyRuleRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_gateway_security_policy_rule"]

    @property
    def delete_gateway_security_policy_rule(
        self,
    ) -> Callable[
        [gateway_security_policy_rule.DeleteGatewaySecurityPolicyRuleRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete gateway security policy
        rule method over gRPC.

        Deletes a single GatewaySecurityPolicyRule.

        Returns:
            Callable[[~.DeleteGatewaySecurityPolicyRuleRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_gateway_security_policy_rule" not in self._stubs:
            self._stubs["delete_gateway_security_policy_rule"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteGatewaySecurityPolicyRule",
                    request_serializer=gateway_security_policy_rule.DeleteGatewaySecurityPolicyRuleRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_gateway_security_policy_rule"]

    @property
    def list_url_lists(
        self,
    ) -> Callable[
        [url_list.ListUrlListsRequest], Awaitable[url_list.ListUrlListsResponse]
    ]:
        r"""Return a callable for the list url lists method over gRPC.

        Lists UrlLists in a given project and location.

        Returns:
            Callable[[~.ListUrlListsRequest],
                    Awaitable[~.ListUrlListsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_url_lists" not in self._stubs:
            self._stubs["list_url_lists"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListUrlLists",
                request_serializer=url_list.ListUrlListsRequest.serialize,
                response_deserializer=url_list.ListUrlListsResponse.deserialize,
            )
        return self._stubs["list_url_lists"]

    @property
    def get_url_list(
        self,
    ) -> Callable[[url_list.GetUrlListRequest], Awaitable[url_list.UrlList]]:
        r"""Return a callable for the get url list method over gRPC.

        Gets details of a single UrlList.

        Returns:
            Callable[[~.GetUrlListRequest],
                    Awaitable[~.UrlList]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_url_list" not in self._stubs:
            self._stubs["get_url_list"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetUrlList",
                request_serializer=url_list.GetUrlListRequest.serialize,
                response_deserializer=url_list.UrlList.deserialize,
            )
        return self._stubs["get_url_list"]

    @property
    def create_url_list(
        self,
    ) -> Callable[
        [gcn_url_list.CreateUrlListRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create url list method over gRPC.

        Creates a new UrlList in a given project and
        location.

        Returns:
            Callable[[~.CreateUrlListRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_url_list" not in self._stubs:
            self._stubs["create_url_list"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateUrlList",
                request_serializer=gcn_url_list.CreateUrlListRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_url_list"]

    @property
    def update_url_list(
        self,
    ) -> Callable[
        [gcn_url_list.UpdateUrlListRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update url list method over gRPC.

        Updates the parameters of a single UrlList.

        Returns:
            Callable[[~.UpdateUrlListRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_url_list" not in self._stubs:
            self._stubs["update_url_list"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateUrlList",
                request_serializer=gcn_url_list.UpdateUrlListRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_url_list"]

    @property
    def delete_url_list(
        self,
    ) -> Callable[[url_list.DeleteUrlListRequest], Awaitable[operations_pb2.Operation]]:
        r"""Return a callable for the delete url list method over gRPC.

        Deletes a single UrlList.

        Returns:
            Callable[[~.DeleteUrlListRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_url_list" not in self._stubs:
            self._stubs["delete_url_list"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteUrlList",
                request_serializer=url_list.DeleteUrlListRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_url_list"]

    @property
    def list_tls_inspection_policies(
        self,
    ) -> Callable[
        [tls_inspection_policy.ListTlsInspectionPoliciesRequest],
        Awaitable[tls_inspection_policy.ListTlsInspectionPoliciesResponse],
    ]:
        r"""Return a callable for the list tls inspection policies method over gRPC.

        Lists TlsInspectionPolicies in a given project and
        location.

        Returns:
            Callable[[~.ListTlsInspectionPoliciesRequest],
                    Awaitable[~.ListTlsInspectionPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_tls_inspection_policies" not in self._stubs:
            self._stubs["list_tls_inspection_policies"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListTlsInspectionPolicies",
                    request_serializer=tls_inspection_policy.ListTlsInspectionPoliciesRequest.serialize,
                    response_deserializer=tls_inspection_policy.ListTlsInspectionPoliciesResponse.deserialize,
                )
            )
        return self._stubs["list_tls_inspection_policies"]

    @property
    def get_tls_inspection_policy(
        self,
    ) -> Callable[
        [tls_inspection_policy.GetTlsInspectionPolicyRequest],
        Awaitable[tls_inspection_policy.TlsInspectionPolicy],
    ]:
        r"""Return a callable for the get tls inspection policy method over gRPC.

        Gets details of a single TlsInspectionPolicy.

        Returns:
            Callable[[~.GetTlsInspectionPolicyRequest],
                    Awaitable[~.TlsInspectionPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_tls_inspection_policy" not in self._stubs:
            self._stubs["get_tls_inspection_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetTlsInspectionPolicy",
                request_serializer=tls_inspection_policy.GetTlsInspectionPolicyRequest.serialize,
                response_deserializer=tls_inspection_policy.TlsInspectionPolicy.deserialize,
            )
        return self._stubs["get_tls_inspection_policy"]

    @property
    def create_tls_inspection_policy(
        self,
    ) -> Callable[
        [gcn_tls_inspection_policy.CreateTlsInspectionPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create tls inspection policy method over gRPC.

        Creates a new TlsInspectionPolicy in a given project
        and location.

        Returns:
            Callable[[~.CreateTlsInspectionPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_tls_inspection_policy" not in self._stubs:
            self._stubs["create_tls_inspection_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateTlsInspectionPolicy",
                    request_serializer=gcn_tls_inspection_policy.CreateTlsInspectionPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_tls_inspection_policy"]

    @property
    def update_tls_inspection_policy(
        self,
    ) -> Callable[
        [gcn_tls_inspection_policy.UpdateTlsInspectionPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update tls inspection policy method over gRPC.

        Updates the parameters of a single
        TlsInspectionPolicy.

        Returns:
            Callable[[~.UpdateTlsInspectionPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_tls_inspection_policy" not in self._stubs:
            self._stubs["update_tls_inspection_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateTlsInspectionPolicy",
                    request_serializer=gcn_tls_inspection_policy.UpdateTlsInspectionPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_tls_inspection_policy"]

    @property
    def delete_tls_inspection_policy(
        self,
    ) -> Callable[
        [tls_inspection_policy.DeleteTlsInspectionPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete tls inspection policy method over gRPC.

        Deletes a single TlsInspectionPolicy.

        Returns:
            Callable[[~.DeleteTlsInspectionPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_tls_inspection_policy" not in self._stubs:
            self._stubs["delete_tls_inspection_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteTlsInspectionPolicy",
                    request_serializer=tls_inspection_policy.DeleteTlsInspectionPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_tls_inspection_policy"]

    @property
    def list_authz_policies(
        self,
    ) -> Callable[
        [authz_policy.ListAuthzPoliciesRequest],
        Awaitable[authz_policy.ListAuthzPoliciesResponse],
    ]:
        r"""Return a callable for the list authz policies method over gRPC.

        Lists AuthzPolicies in a given project and location.

        Returns:
            Callable[[~.ListAuthzPoliciesRequest],
                    Awaitable[~.ListAuthzPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_authz_policies" not in self._stubs:
            self._stubs["list_authz_policies"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListAuthzPolicies",
                request_serializer=authz_policy.ListAuthzPoliciesRequest.serialize,
                response_deserializer=authz_policy.ListAuthzPoliciesResponse.deserialize,
            )
        return self._stubs["list_authz_policies"]

    @property
    def get_authz_policy(
        self,
    ) -> Callable[
        [authz_policy.GetAuthzPolicyRequest], Awaitable[authz_policy.AuthzPolicy]
    ]:
        r"""Return a callable for the get authz policy method over gRPC.

        Gets details of a single AuthzPolicy.

        Returns:
            Callable[[~.GetAuthzPolicyRequest],
                    Awaitable[~.AuthzPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_authz_policy" not in self._stubs:
            self._stubs["get_authz_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetAuthzPolicy",
                request_serializer=authz_policy.GetAuthzPolicyRequest.serialize,
                response_deserializer=authz_policy.AuthzPolicy.deserialize,
            )
        return self._stubs["get_authz_policy"]

    @property
    def create_authz_policy(
        self,
    ) -> Callable[
        [gcn_authz_policy.CreateAuthzPolicyRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create authz policy method over gRPC.

        Creates a new AuthzPolicy in a given project and
        location.

        Returns:
            Callable[[~.CreateAuthzPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_authz_policy" not in self._stubs:
            self._stubs["create_authz_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateAuthzPolicy",
                request_serializer=gcn_authz_policy.CreateAuthzPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_authz_policy"]

    @property
    def update_authz_policy(
        self,
    ) -> Callable[
        [gcn_authz_policy.UpdateAuthzPolicyRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update authz policy method over gRPC.

        Updates the parameters of a single AuthzPolicy.

        Returns:
            Callable[[~.UpdateAuthzPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_authz_policy" not in self._stubs:
            self._stubs["update_authz_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateAuthzPolicy",
                request_serializer=gcn_authz_policy.UpdateAuthzPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_authz_policy"]

    @property
    def delete_authz_policy(
        self,
    ) -> Callable[
        [authz_policy.DeleteAuthzPolicyRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete authz policy method over gRPC.

        Deletes a single AuthzPolicy.

        Returns:
            Callable[[~.DeleteAuthzPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_authz_policy" not in self._stubs:
            self._stubs["delete_authz_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteAuthzPolicy",
                request_serializer=authz_policy.DeleteAuthzPolicyRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_authz_policy"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.list_authorization_policies: self._wrap_async_method(
                self.list_authorization_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListAuthorizationPolicies",
            ),
            self.get_authorization_policy: self._wrap_async_method(
                self.get_authorization_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetAuthorizationPolicy",
            ),
            self.create_authorization_policy: self._wrap_async_method(
                self.create_authorization_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateAuthorizationPolicy",
            ),
            self.update_authorization_policy: self._wrap_async_method(
                self.update_authorization_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateAuthorizationPolicy",
            ),
            self.delete_authorization_policy: self._wrap_async_method(
                self.delete_authorization_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteAuthorizationPolicy",
            ),
            self.list_backend_authentication_configs: self._wrap_async_method(
                self.list_backend_authentication_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListBackendAuthenticationConfigs",
            ),
            self.get_backend_authentication_config: self._wrap_async_method(
                self.get_backend_authentication_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetBackendAuthenticationConfig",
            ),
            self.create_backend_authentication_config: self._wrap_async_method(
                self.create_backend_authentication_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateBackendAuthenticationConfig",
            ),
            self.update_backend_authentication_config: self._wrap_async_method(
                self.update_backend_authentication_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateBackendAuthenticationConfig",
            ),
            self.delete_backend_authentication_config: self._wrap_async_method(
                self.delete_backend_authentication_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteBackendAuthenticationConfig",
            ),
            self.list_server_tls_policies: self._wrap_async_method(
                self.list_server_tls_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListServerTlsPolicies",
            ),
            self.get_server_tls_policy: self._wrap_async_method(
                self.get_server_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetServerTlsPolicy",
            ),
            self.create_server_tls_policy: self._wrap_async_method(
                self.create_server_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateServerTlsPolicy",
            ),
            self.update_server_tls_policy: self._wrap_async_method(
                self.update_server_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateServerTlsPolicy",
            ),
            self.delete_server_tls_policy: self._wrap_async_method(
                self.delete_server_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteServerTlsPolicy",
            ),
            self.list_client_tls_policies: self._wrap_async_method(
                self.list_client_tls_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListClientTlsPolicies",
            ),
            self.get_client_tls_policy: self._wrap_async_method(
                self.get_client_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetClientTlsPolicy",
            ),
            self.create_client_tls_policy: self._wrap_async_method(
                self.create_client_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateClientTlsPolicy",
            ),
            self.update_client_tls_policy: self._wrap_async_method(
                self.update_client_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateClientTlsPolicy",
            ),
            self.delete_client_tls_policy: self._wrap_async_method(
                self.delete_client_tls_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteClientTlsPolicy",
            ),
            self.list_gateway_security_policies: self._wrap_async_method(
                self.list_gateway_security_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListGatewaySecurityPolicies",
            ),
            self.get_gateway_security_policy: self._wrap_async_method(
                self.get_gateway_security_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetGatewaySecurityPolicy",
            ),
            self.create_gateway_security_policy: self._wrap_async_method(
                self.create_gateway_security_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateGatewaySecurityPolicy",
            ),
            self.update_gateway_security_policy: self._wrap_async_method(
                self.update_gateway_security_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateGatewaySecurityPolicy",
            ),
            self.delete_gateway_security_policy: self._wrap_async_method(
                self.delete_gateway_security_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteGatewaySecurityPolicy",
            ),
            self.list_gateway_security_policy_rules: self._wrap_async_method(
                self.list_gateway_security_policy_rules,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListGatewaySecurityPolicyRules",
            ),
            self.get_gateway_security_policy_rule: self._wrap_async_method(
                self.get_gateway_security_policy_rule,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetGatewaySecurityPolicyRule",
            ),
            self.create_gateway_security_policy_rule: self._wrap_async_method(
                self.create_gateway_security_policy_rule,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateGatewaySecurityPolicyRule",
            ),
            self.update_gateway_security_policy_rule: self._wrap_async_method(
                self.update_gateway_security_policy_rule,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateGatewaySecurityPolicyRule",
            ),
            self.delete_gateway_security_policy_rule: self._wrap_async_method(
                self.delete_gateway_security_policy_rule,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteGatewaySecurityPolicyRule",
            ),
            self.list_url_lists: self._wrap_async_method(
                self.list_url_lists,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListUrlLists",
            ),
            self.get_url_list: self._wrap_async_method(
                self.get_url_list,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetUrlList",
            ),
            self.create_url_list: self._wrap_async_method(
                self.create_url_list,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateUrlList",
            ),
            self.update_url_list: self._wrap_async_method(
                self.update_url_list,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateUrlList",
            ),
            self.delete_url_list: self._wrap_async_method(
                self.delete_url_list,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteUrlList",
            ),
            self.list_tls_inspection_policies: self._wrap_async_method(
                self.list_tls_inspection_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListTlsInspectionPolicies",
            ),
            self.get_tls_inspection_policy: self._wrap_async_method(
                self.get_tls_inspection_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetTlsInspectionPolicy",
            ),
            self.create_tls_inspection_policy: self._wrap_async_method(
                self.create_tls_inspection_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateTlsInspectionPolicy",
            ),
            self.update_tls_inspection_policy: self._wrap_async_method(
                self.update_tls_inspection_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateTlsInspectionPolicy",
            ),
            self.delete_tls_inspection_policy: self._wrap_async_method(
                self.delete_tls_inspection_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteTlsInspectionPolicy",
            ),
            self.list_authz_policies: self._wrap_async_method(
                self.list_authz_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/ListAuthzPolicies",
            ),
            self.get_authz_policy: self._wrap_async_method(
                self.get_authz_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/GetAuthzPolicy",
            ),
            self.create_authz_policy: self._wrap_async_method(
                self.create_authz_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/CreateAuthzPolicy",
            ),
            self.update_authz_policy: self._wrap_async_method(
                self.update_authz_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/UpdateAuthzPolicy",
            ),
            self.delete_authz_policy: self._wrap_async_method(
                self.delete_authz_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.networksecurity.v1alpha1.NetworkSecurity/DeleteAuthzPolicy",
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


__all__ = ("NetworkSecurityGrpcAsyncIOTransport",)
