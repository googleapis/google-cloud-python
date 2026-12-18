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
from google.cloud.location import locations_pb2  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.cloud.discoveryengine_v1beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.discoveryengine_v1beta._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.discoveryengine_v1beta.types import (
    answer,
    conversation,
    conversational_search_service,
    session,
)
from google.cloud.discoveryengine_v1beta.types import conversation as gcd_conversation
from google.cloud.discoveryengine_v1beta.types import session as gcd_session

from .base import DEFAULT_CLIENT_INFO, ConversationalSearchServiceTransport
from .grpc import ConversationalSearchServiceGrpcTransport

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
                    "serviceName": "google.cloud.discoveryengine.v1beta.ConversationalSearchService",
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
                    "serviceName": "google.cloud.discoveryengine.v1beta.ConversationalSearchService",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class ConversationalSearchServiceGrpcAsyncIOTransport(
    ConversationalSearchServiceTransport
):
    """gRPC AsyncIO backend transport for ConversationalSearchService.

    Service for conversational search.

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
        host: str = "discoveryengine.googleapis.com",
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
        host: str = "discoveryengine.googleapis.com",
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
                 The hostname to connect to (default: 'discoveryengine.googleapis.com').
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
    def converse_conversation(
        self,
    ) -> Callable[
        [conversational_search_service.ConverseConversationRequest],
        Awaitable[conversational_search_service.ConverseConversationResponse],
    ]:
        r"""Return a callable for the converse conversation method over gRPC.

        Converses a conversation.

        Returns:
            Callable[[~.ConverseConversationRequest],
                    Awaitable[~.ConverseConversationResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "converse_conversation" not in self._stubs:
            self._stubs["converse_conversation"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/ConverseConversation",
                request_serializer=conversational_search_service.ConverseConversationRequest.serialize,
                response_deserializer=conversational_search_service.ConverseConversationResponse.deserialize,
            )
        return self._stubs["converse_conversation"]

    @property
    def create_conversation(
        self,
    ) -> Callable[
        [conversational_search_service.CreateConversationRequest],
        Awaitable[gcd_conversation.Conversation],
    ]:
        r"""Return a callable for the create conversation method over gRPC.

        Creates a Conversation.

        If the
        [Conversation][google.cloud.discoveryengine.v1beta.Conversation]
        to create already exists, an ALREADY_EXISTS error is returned.

        Returns:
            Callable[[~.CreateConversationRequest],
                    Awaitable[~.Conversation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_conversation" not in self._stubs:
            self._stubs["create_conversation"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/CreateConversation",
                request_serializer=conversational_search_service.CreateConversationRequest.serialize,
                response_deserializer=gcd_conversation.Conversation.deserialize,
            )
        return self._stubs["create_conversation"]

    @property
    def delete_conversation(
        self,
    ) -> Callable[
        [conversational_search_service.DeleteConversationRequest],
        Awaitable[empty_pb2.Empty],
    ]:
        r"""Return a callable for the delete conversation method over gRPC.

        Deletes a Conversation.

        If the
        [Conversation][google.cloud.discoveryengine.v1beta.Conversation]
        to delete does not exist, a NOT_FOUND error is returned.

        Returns:
            Callable[[~.DeleteConversationRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_conversation" not in self._stubs:
            self._stubs["delete_conversation"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/DeleteConversation",
                request_serializer=conversational_search_service.DeleteConversationRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_conversation"]

    @property
    def update_conversation(
        self,
    ) -> Callable[
        [conversational_search_service.UpdateConversationRequest],
        Awaitable[gcd_conversation.Conversation],
    ]:
        r"""Return a callable for the update conversation method over gRPC.

        Updates a Conversation.

        [Conversation][google.cloud.discoveryengine.v1beta.Conversation]
        action type cannot be changed. If the
        [Conversation][google.cloud.discoveryengine.v1beta.Conversation]
        to update does not exist, a NOT_FOUND error is returned.

        Returns:
            Callable[[~.UpdateConversationRequest],
                    Awaitable[~.Conversation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_conversation" not in self._stubs:
            self._stubs["update_conversation"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/UpdateConversation",
                request_serializer=conversational_search_service.UpdateConversationRequest.serialize,
                response_deserializer=gcd_conversation.Conversation.deserialize,
            )
        return self._stubs["update_conversation"]

    @property
    def get_conversation(
        self,
    ) -> Callable[
        [conversational_search_service.GetConversationRequest],
        Awaitable[conversation.Conversation],
    ]:
        r"""Return a callable for the get conversation method over gRPC.

        Gets a Conversation.

        Returns:
            Callable[[~.GetConversationRequest],
                    Awaitable[~.Conversation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_conversation" not in self._stubs:
            self._stubs["get_conversation"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/GetConversation",
                request_serializer=conversational_search_service.GetConversationRequest.serialize,
                response_deserializer=conversation.Conversation.deserialize,
            )
        return self._stubs["get_conversation"]

    @property
    def list_conversations(
        self,
    ) -> Callable[
        [conversational_search_service.ListConversationsRequest],
        Awaitable[conversational_search_service.ListConversationsResponse],
    ]:
        r"""Return a callable for the list conversations method over gRPC.

        Lists all Conversations by their parent
        [DataStore][google.cloud.discoveryengine.v1beta.DataStore].

        Returns:
            Callable[[~.ListConversationsRequest],
                    Awaitable[~.ListConversationsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_conversations" not in self._stubs:
            self._stubs["list_conversations"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/ListConversations",
                request_serializer=conversational_search_service.ListConversationsRequest.serialize,
                response_deserializer=conversational_search_service.ListConversationsResponse.deserialize,
            )
        return self._stubs["list_conversations"]

    @property
    def answer_query(
        self,
    ) -> Callable[
        [conversational_search_service.AnswerQueryRequest],
        Awaitable[conversational_search_service.AnswerQueryResponse],
    ]:
        r"""Return a callable for the answer query method over gRPC.

        Answer query method.

        Returns:
            Callable[[~.AnswerQueryRequest],
                    Awaitable[~.AnswerQueryResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "answer_query" not in self._stubs:
            self._stubs["answer_query"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/AnswerQuery",
                request_serializer=conversational_search_service.AnswerQueryRequest.serialize,
                response_deserializer=conversational_search_service.AnswerQueryResponse.deserialize,
            )
        return self._stubs["answer_query"]

    @property
    def stream_answer_query(
        self,
    ) -> Callable[
        [conversational_search_service.AnswerQueryRequest],
        Awaitable[conversational_search_service.AnswerQueryResponse],
    ]:
        r"""Return a callable for the stream answer query method over gRPC.

        Answer query method (streaming).

        It takes one
        [AnswerQueryRequest][google.cloud.discoveryengine.v1beta.AnswerQueryRequest]
        and returns multiple
        [AnswerQueryResponse][google.cloud.discoveryengine.v1beta.AnswerQueryResponse]
        messages in a stream.

        Returns:
            Callable[[~.AnswerQueryRequest],
                    Awaitable[~.AnswerQueryResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "stream_answer_query" not in self._stubs:
            self._stubs["stream_answer_query"] = self._logged_channel.unary_stream(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/StreamAnswerQuery",
                request_serializer=conversational_search_service.AnswerQueryRequest.serialize,
                response_deserializer=conversational_search_service.AnswerQueryResponse.deserialize,
            )
        return self._stubs["stream_answer_query"]

    @property
    def get_answer(
        self,
    ) -> Callable[
        [conversational_search_service.GetAnswerRequest], Awaitable[answer.Answer]
    ]:
        r"""Return a callable for the get answer method over gRPC.

        Gets a Answer.

        Returns:
            Callable[[~.GetAnswerRequest],
                    Awaitable[~.Answer]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_answer" not in self._stubs:
            self._stubs["get_answer"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/GetAnswer",
                request_serializer=conversational_search_service.GetAnswerRequest.serialize,
                response_deserializer=answer.Answer.deserialize,
            )
        return self._stubs["get_answer"]

    @property
    def create_session(
        self,
    ) -> Callable[
        [conversational_search_service.CreateSessionRequest],
        Awaitable[gcd_session.Session],
    ]:
        r"""Return a callable for the create session method over gRPC.

        Creates a Session.

        If the [Session][google.cloud.discoveryengine.v1beta.Session] to
        create already exists, an ALREADY_EXISTS error is returned.

        Returns:
            Callable[[~.CreateSessionRequest],
                    Awaitable[~.Session]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_session" not in self._stubs:
            self._stubs["create_session"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/CreateSession",
                request_serializer=conversational_search_service.CreateSessionRequest.serialize,
                response_deserializer=gcd_session.Session.deserialize,
            )
        return self._stubs["create_session"]

    @property
    def delete_session(
        self,
    ) -> Callable[
        [conversational_search_service.DeleteSessionRequest], Awaitable[empty_pb2.Empty]
    ]:
        r"""Return a callable for the delete session method over gRPC.

        Deletes a Session.

        If the [Session][google.cloud.discoveryengine.v1beta.Session] to
        delete does not exist, a NOT_FOUND error is returned.

        Returns:
            Callable[[~.DeleteSessionRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_session" not in self._stubs:
            self._stubs["delete_session"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/DeleteSession",
                request_serializer=conversational_search_service.DeleteSessionRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_session"]

    @property
    def update_session(
        self,
    ) -> Callable[
        [conversational_search_service.UpdateSessionRequest],
        Awaitable[gcd_session.Session],
    ]:
        r"""Return a callable for the update session method over gRPC.

        Updates a Session.

        [Session][google.cloud.discoveryengine.v1beta.Session] action
        type cannot be changed. If the
        [Session][google.cloud.discoveryengine.v1beta.Session] to update
        does not exist, a NOT_FOUND error is returned.

        Returns:
            Callable[[~.UpdateSessionRequest],
                    Awaitable[~.Session]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_session" not in self._stubs:
            self._stubs["update_session"] = self._logged_channel.unary_unary(
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/UpdateSession",
                request_serializer=conversational_search_service.UpdateSessionRequest.serialize,
                response_deserializer=gcd_session.Session.deserialize,
            )
        return self._stubs["update_session"]

    @property
    def get_session(
        self,
    ) -> Callable[
        [conversational_search_service.GetSessionRequest], Awaitable[session.Session]
    ]:
        r"""Return a callable for the get session method over gRPC.

        Gets a Session.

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
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/GetSession",
                request_serializer=conversational_search_service.GetSessionRequest.serialize,
                response_deserializer=session.Session.deserialize,
            )
        return self._stubs["get_session"]

    @property
    def list_sessions(
        self,
    ) -> Callable[
        [conversational_search_service.ListSessionsRequest],
        Awaitable[conversational_search_service.ListSessionsResponse],
    ]:
        r"""Return a callable for the list sessions method over gRPC.

        Lists all Sessions by their parent
        [DataStore][google.cloud.discoveryengine.v1beta.DataStore].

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
                "/google.cloud.discoveryengine.v1beta.ConversationalSearchService/ListSessions",
                request_serializer=conversational_search_service.ListSessionsRequest.serialize,
                response_deserializer=conversational_search_service.ListSessionsResponse.deserialize,
            )
        return self._stubs["list_sessions"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.converse_conversation: self._wrap_async_method(
                self.converse_conversation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/ConverseConversation",
            ),
            self.create_conversation: self._wrap_async_method(
                self.create_conversation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/CreateConversation",
            ),
            self.delete_conversation: self._wrap_async_method(
                self.delete_conversation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/DeleteConversation",
            ),
            self.update_conversation: self._wrap_async_method(
                self.update_conversation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/UpdateConversation",
            ),
            self.get_conversation: self._wrap_async_method(
                self.get_conversation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/GetConversation",
            ),
            self.list_conversations: self._wrap_async_method(
                self.list_conversations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/ListConversations",
            ),
            self.answer_query: self._wrap_async_method(
                self.answer_query,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/AnswerQuery",
            ),
            self.stream_answer_query: self._wrap_async_method(
                self.stream_answer_query,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/StreamAnswerQuery",
                is_streaming=True,
            ),
            self.get_answer: self._wrap_async_method(
                self.get_answer,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/GetAnswer",
            ),
            self.create_session: self._wrap_async_method(
                self.create_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/CreateSession",
            ),
            self.delete_session: self._wrap_async_method(
                self.delete_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/DeleteSession",
            ),
            self.update_session: self._wrap_async_method(
                self.update_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/UpdateSession",
            ),
            self.get_session: self._wrap_async_method(
                self.get_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/GetSession",
            ),
            self.list_sessions: self._wrap_async_method(
                self.list_sessions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.discoveryengine.v1beta.ConversationalSearchService/ListSessions",
            ),
            self.cancel_operation: self._wrap_async_method(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/CancelOperation",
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


__all__ = ("ConversationalSearchServiceGrpcAsyncIOTransport",)
