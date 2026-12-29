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
from google.api_core import gapic_v1, grpc_helpers_async
from google.api_core import retry_async as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.transport.grpc import SslCredentials  # type: ignore
from google.cloud.location import locations_pb2  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.cloud.ces_v1beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.ces_v1beta._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.ces_v1beta.types import session_service

from .base import DEFAULT_CLIENT_INFO, SessionServiceTransport
from .grpc import SessionServiceGrpcTransport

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
                    "serviceName": "google.cloud.ces.v1beta.SessionService",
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
                    "serviceName": "google.cloud.ces.v1beta.SessionService",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class SessionServiceGrpcAsyncIOTransport(SessionServiceTransport):
    """gRPC AsyncIO backend transport for SessionService.

    Session service provides APIs for interacting with CES
    agents.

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
        host: str = "ces.googleapis.com",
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
        host: str = "ces.googleapis.com",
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
                 The hostname to connect to (default: 'ces.googleapis.com').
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
    def run_session(
        self,
    ) -> Callable[
        [session_service.RunSessionRequest],
        Awaitable[session_service.RunSessionResponse],
    ]:
        r"""Return a callable for the run session method over gRPC.

        Initiates a single-turn interaction with the CES
        agent within a session.

        Returns:
            Callable[[~.RunSessionRequest],
                    Awaitable[~.RunSessionResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "run_session" not in self._stubs:
            self._stubs["run_session"] = self._logged_channel.unary_unary(
                "/google.cloud.ces.v1beta.SessionService/RunSession",
                request_serializer=session_service.RunSessionRequest.serialize,
                response_deserializer=session_service.RunSessionResponse.deserialize,
            )
        return self._stubs["run_session"]

    @property
    def stream_run_session(
        self,
    ) -> Callable[
        [session_service.RunSessionRequest],
        Awaitable[session_service.RunSessionResponse],
    ]:
        r"""Return a callable for the stream run session method over gRPC.

        Initiates a single-turn interaction with the CES agent. Uses
        server-side streaming to deliver incremental results and partial
        responses as they are generated.

        By default, complete responses (e.g., messages from callbacks or
        full LLM responses) are sent to the client as soon as they are
        available. To enable streaming individual text chunks directly
        from the model, set
        [enable_text_streaming][google.cloud.ces.v1beta.SessionConfig.enable_text_streaming]
        to true.

        Returns:
            Callable[[~.RunSessionRequest],
                    Awaitable[~.RunSessionResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "stream_run_session" not in self._stubs:
            self._stubs["stream_run_session"] = self._logged_channel.unary_stream(
                "/google.cloud.ces.v1beta.SessionService/StreamRunSession",
                request_serializer=session_service.RunSessionRequest.serialize,
                response_deserializer=session_service.RunSessionResponse.deserialize,
            )
        return self._stubs["stream_run_session"]

    @property
    def bidi_run_session(
        self,
    ) -> Callable[
        [session_service.BidiSessionClientMessage],
        Awaitable[session_service.BidiSessionServerMessage],
    ]:
        r"""Return a callable for the bidi run session method over gRPC.

        Establishes a bidirectional streaming connection with the CES
        agent. The agent processes continuous multimodal inputs (e.g.,
        text, audio) and generates real-time multimodal output streams.

        --- Client Request Stream --- The client streams requests in the
        following order:

        1. Initialization: The first message must contain
           [SessionConfig][google.cloud.ces.v1beta.BidiSessionClientMessage.config].
           For audio sessions, this should also include
           [InputAudioConfig][google.cloud.ces.v1beta.SessionConfig.input_audio_config]
           and
           [OutputAudioConfig][google.cloud.ces.v1beta.SessionConfig.output_audio_config]
           to define audio processing and synthesis parameters.

        2. Interaction: Subsequent messages stream
           [SessionInput][google.cloud.ces.v1beta.BidiSessionClientMessage.realtime_input]
           containing real-time user input data.

        3. Termination: The client should half-close the stream when
           there is no more user input. It should also half-close upon
           receiving
           [EndSession][google.cloud.ces.v1beta.BidiSessionServerMessage.end_session]
           or
           [GoAway][google.cloud.ces.v1beta.BidiSessionServerMessage.go_away]
           from the agent.

        --- Server Response Stream --- For each interaction turn, the
        agent streams messages in the following sequence:

        1. Speech Recognition (First N messages): Contains
           [RecognitionResult][google.cloud.ces.v1beta.BidiSessionServerMessage.recognition_result]
           representing the concatenated user speech segments captured
           so far. This is only populated for audio sessions.

        2. Response (Next M messages): Contains
           [SessionOutput][google.cloud.ces.v1beta.BidiSessionServerMessage.session_output]
           delivering the agent's response in various modalities (e.g.,
           text, audio).

        3. Turn Completion (Final message of the turn): Contains
           [SessionOutput][google.cloud.ces.v1beta.BidiSessionServerMessage.session_output]
           with
           [turn_completed][google.cloud.ces.v1beta.SessionOutput.turn_completed]
           set to true. This signals the end of the current turn and
           includes
           [DiagnosticInfo][google.cloud.ces.v1beta.SessionOutput.diagnostic_info]
           with execution details.

        --- Audio Best Practices ---

        1. Streaming: Stream [audio
           data][google.cloud.ces.v1beta.SessionInput.audio]
           **CONTINUOUSLY**, even during silence. Recommended chunk
           size: 40-120ms (balances latency vs. efficiency).

        2. Playback & Interruption: Play [audio
           responses][google.cloud.ces.v1beta.SessionOutput.audio] upon
           receipt. Stop playback immediately if an
           [InterruptionSignal][google.cloud.ces.v1beta.BidiSessionServerMessage.interruption_signal]
           is received (e.g., user barge-in or new agent response).

        Returns:
            Callable[[~.BidiSessionClientMessage],
                    Awaitable[~.BidiSessionServerMessage]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "bidi_run_session" not in self._stubs:
            self._stubs["bidi_run_session"] = self._logged_channel.stream_stream(
                "/google.cloud.ces.v1beta.SessionService/BidiRunSession",
                request_serializer=session_service.BidiSessionClientMessage.serialize,
                response_deserializer=session_service.BidiSessionServerMessage.deserialize,
            )
        return self._stubs["bidi_run_session"]

    @property
    def stream_chat_ai_assistant(
        self,
    ) -> Callable[
        [session_service.StreamChatAiAssistantRequest],
        Awaitable[session_service.StreamChatAiAssistantResponse],
    ]:
        r"""Return a callable for the stream chat ai assistant method over gRPC.

        Runs Arc, the AI assistant, for the specified
        assistant session in a streaming fashion.

        Returns:
            Callable[[~.StreamChatAiAssistantRequest],
                    Awaitable[~.StreamChatAiAssistantResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "stream_chat_ai_assistant" not in self._stubs:
            self._stubs["stream_chat_ai_assistant"] = self._logged_channel.unary_stream(
                "/google.cloud.ces.v1beta.SessionService/StreamChatAiAssistant",
                request_serializer=session_service.StreamChatAiAssistantRequest.serialize,
                response_deserializer=session_service.StreamChatAiAssistantResponse.deserialize,
            )
        return self._stubs["stream_chat_ai_assistant"]

    @property
    def cancel_assistant_turn(
        self,
    ) -> Callable[
        [session_service.CancelAssistantTurnRequest],
        Awaitable[session_service.CancelAssistantTurnResponse],
    ]:
        r"""Return a callable for the cancel assistant turn method over gRPC.

        Cancels the assistant session's in-flight turn, if
        any: the explicit user stop for a turn running detached
        from any stream. A cancel landing on a task that does
        not host the turn preempts it through the session turn
        epoch instead, ending it within one lease renewal.

        Returns:
            Callable[[~.CancelAssistantTurnRequest],
                    Awaitable[~.CancelAssistantTurnResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "cancel_assistant_turn" not in self._stubs:
            self._stubs["cancel_assistant_turn"] = self._logged_channel.unary_unary(
                "/google.cloud.ces.v1beta.SessionService/CancelAssistantTurn",
                request_serializer=session_service.CancelAssistantTurnRequest.serialize,
                response_deserializer=session_service.CancelAssistantTurnResponse.deserialize,
            )
        return self._stubs["cancel_assistant_turn"]

    @property
    def generate_onboarding_suggestions(
        self,
    ) -> Callable[
        [session_service.GenerateOnboardingSuggestionsRequest],
        Awaitable[session_service.GenerateOnboardingSuggestionsResponse],
    ]:
        r"""Return a callable for the generate onboarding
        suggestions method over gRPC.

        Generates personalized onboarding suggestions for the
        Arc zero state: classifies the requesting user (new /
        exploring / returning) from their assistant-session
        history in the app and returns suggestion chips (resume
        a session, continue work, or start something new) to
        render before any message is sent.

        Returns:
            Callable[[~.GenerateOnboardingSuggestionsRequest],
                    Awaitable[~.GenerateOnboardingSuggestionsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "generate_onboarding_suggestions" not in self._stubs:
            self._stubs["generate_onboarding_suggestions"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.ces.v1beta.SessionService/GenerateOnboardingSuggestions",
                    request_serializer=session_service.GenerateOnboardingSuggestionsRequest.serialize,
                    response_deserializer=session_service.GenerateOnboardingSuggestionsResponse.deserialize,
                )
            )
        return self._stubs["generate_onboarding_suggestions"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.run_session: self._wrap_async_method(
                self.run_session,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(),
                    deadline=220.0,
                ),
                default_timeout=220.0,
                client_info=client_info,
                method_name="google.cloud.ces.v1beta.SessionService/RunSession",
            ),
            self.stream_run_session: self._wrap_async_method(
                self.stream_run_session,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.ces.v1beta.SessionService/StreamRunSession",
                is_streaming=True,
            ),
            self.bidi_run_session: self._wrap_async_method(
                self.bidi_run_session,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(),
                    deadline=3600.0,
                ),
                default_timeout=3600.0,
                client_info=client_info,
                method_name="google.cloud.ces.v1beta.SessionService/BidiRunSession",
                is_streaming=True,
            ),
            self.stream_chat_ai_assistant: self._wrap_async_method(
                self.stream_chat_ai_assistant,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(),
                    deadline=3600.0,
                ),
                default_timeout=3600.0,
                client_info=client_info,
                method_name="google.cloud.ces.v1beta.SessionService/StreamChatAiAssistant",
                is_streaming=True,
            ),
            self.cancel_assistant_turn: self._wrap_async_method(
                self.cancel_assistant_turn,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.ces.v1beta.SessionService/CancelAssistantTurn",
            ),
            self.generate_onboarding_suggestions: self._wrap_async_method(
                self.generate_onboarding_suggestions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.ces.v1beta.SessionService/GenerateOnboardingSuggestions",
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


__all__ = ("SessionServiceGrpcAsyncIOTransport",)
