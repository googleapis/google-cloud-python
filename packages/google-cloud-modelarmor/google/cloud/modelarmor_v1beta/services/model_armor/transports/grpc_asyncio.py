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
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.cloud.modelarmor_v1beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.modelarmor_v1beta._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.modelarmor_v1beta.types import service

from .base import DEFAULT_CLIENT_INFO, ModelArmorTransport
from .grpc import ModelArmorGrpcTransport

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
                    "serviceName": "google.cloud.modelarmor.v1beta.ModelArmor",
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
                    "serviceName": "google.cloud.modelarmor.v1beta.ModelArmor",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class ModelArmorGrpcAsyncIOTransport(ModelArmorTransport):
    """gRPC AsyncIO backend transport for ModelArmor.

    Service describing handlers for resources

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
        host: str = "modelarmor.googleapis.com",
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
        host: str = "modelarmor.googleapis.com",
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
                 The hostname to connect to (default: 'modelarmor.googleapis.com').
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
    def list_templates(
        self,
    ) -> Callable[
        [service.ListTemplatesRequest], Awaitable[service.ListTemplatesResponse]
    ]:
        r"""Return a callable for the list templates method over gRPC.

        Lists Templates in a given project and location.

        Returns:
            Callable[[~.ListTemplatesRequest],
                    Awaitable[~.ListTemplatesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_templates" not in self._stubs:
            self._stubs["list_templates"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/ListTemplates",
                request_serializer=service.ListTemplatesRequest.serialize,
                response_deserializer=service.ListTemplatesResponse.deserialize,
            )
        return self._stubs["list_templates"]

    @property
    def get_template(
        self,
    ) -> Callable[[service.GetTemplateRequest], Awaitable[service.Template]]:
        r"""Return a callable for the get template method over gRPC.

        Gets details of a single Template.

        Returns:
            Callable[[~.GetTemplateRequest],
                    Awaitable[~.Template]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_template" not in self._stubs:
            self._stubs["get_template"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/GetTemplate",
                request_serializer=service.GetTemplateRequest.serialize,
                response_deserializer=service.Template.deserialize,
            )
        return self._stubs["get_template"]

    @property
    def create_template(
        self,
    ) -> Callable[[service.CreateTemplateRequest], Awaitable[service.Template]]:
        r"""Return a callable for the create template method over gRPC.

        Creates a new Template in a given project and
        location.

        Returns:
            Callable[[~.CreateTemplateRequest],
                    Awaitable[~.Template]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_template" not in self._stubs:
            self._stubs["create_template"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/CreateTemplate",
                request_serializer=service.CreateTemplateRequest.serialize,
                response_deserializer=service.Template.deserialize,
            )
        return self._stubs["create_template"]

    @property
    def update_template(
        self,
    ) -> Callable[[service.UpdateTemplateRequest], Awaitable[service.Template]]:
        r"""Return a callable for the update template method over gRPC.

        Updates the parameters of a single Template.

        Returns:
            Callable[[~.UpdateTemplateRequest],
                    Awaitable[~.Template]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_template" not in self._stubs:
            self._stubs["update_template"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/UpdateTemplate",
                request_serializer=service.UpdateTemplateRequest.serialize,
                response_deserializer=service.Template.deserialize,
            )
        return self._stubs["update_template"]

    @property
    def delete_template(
        self,
    ) -> Callable[[service.DeleteTemplateRequest], Awaitable[empty_pb2.Empty]]:
        r"""Return a callable for the delete template method over gRPC.

        Deletes a single Template.

        Returns:
            Callable[[~.DeleteTemplateRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_template" not in self._stubs:
            self._stubs["delete_template"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/DeleteTemplate",
                request_serializer=service.DeleteTemplateRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_template"]

    @property
    def get_floor_setting(
        self,
    ) -> Callable[[service.GetFloorSettingRequest], Awaitable[service.FloorSetting]]:
        r"""Return a callable for the get floor setting method over gRPC.

        Gets details of a single floor setting of a project

        Returns:
            Callable[[~.GetFloorSettingRequest],
                    Awaitable[~.FloorSetting]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_floor_setting" not in self._stubs:
            self._stubs["get_floor_setting"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/GetFloorSetting",
                request_serializer=service.GetFloorSettingRequest.serialize,
                response_deserializer=service.FloorSetting.deserialize,
            )
        return self._stubs["get_floor_setting"]

    @property
    def update_floor_setting(
        self,
    ) -> Callable[[service.UpdateFloorSettingRequest], Awaitable[service.FloorSetting]]:
        r"""Return a callable for the update floor setting method over gRPC.

        Updates the parameters of a single floor setting of a
        project

        Returns:
            Callable[[~.UpdateFloorSettingRequest],
                    Awaitable[~.FloorSetting]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_floor_setting" not in self._stubs:
            self._stubs["update_floor_setting"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/UpdateFloorSetting",
                request_serializer=service.UpdateFloorSettingRequest.serialize,
                response_deserializer=service.FloorSetting.deserialize,
            )
        return self._stubs["update_floor_setting"]

    @property
    def sanitize_user_prompt(
        self,
    ) -> Callable[
        [service.SanitizeUserPromptRequest],
        Awaitable[service.SanitizeUserPromptResponse],
    ]:
        r"""Return a callable for the sanitize user prompt method over gRPC.

        Sanitizes User Prompt.

        Returns:
            Callable[[~.SanitizeUserPromptRequest],
                    Awaitable[~.SanitizeUserPromptResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "sanitize_user_prompt" not in self._stubs:
            self._stubs["sanitize_user_prompt"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/SanitizeUserPrompt",
                request_serializer=service.SanitizeUserPromptRequest.serialize,
                response_deserializer=service.SanitizeUserPromptResponse.deserialize,
            )
        return self._stubs["sanitize_user_prompt"]

    @property
    def sanitize_model_response(
        self,
    ) -> Callable[
        [service.SanitizeModelResponseRequest],
        Awaitable[service.SanitizeModelResponseResponse],
    ]:
        r"""Return a callable for the sanitize model response method over gRPC.

        Sanitizes Model Response.

        Returns:
            Callable[[~.SanitizeModelResponseRequest],
                    Awaitable[~.SanitizeModelResponseResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "sanitize_model_response" not in self._stubs:
            self._stubs["sanitize_model_response"] = self._logged_channel.unary_unary(
                "/google.cloud.modelarmor.v1beta.ModelArmor/SanitizeModelResponse",
                request_serializer=service.SanitizeModelResponseRequest.serialize,
                response_deserializer=service.SanitizeModelResponseResponse.deserialize,
            )
        return self._stubs["sanitize_model_response"]

    @property
    def stream_sanitize_user_prompt(
        self,
    ) -> Callable[
        [service.SanitizeUserPromptRequest],
        Awaitable[service.SanitizeUserPromptResponse],
    ]:
        r"""Return a callable for the stream sanitize user prompt method over gRPC.

        Streaming version of Sanitize User Prompt.

        Returns:
            Callable[[~.SanitizeUserPromptRequest],
                    Awaitable[~.SanitizeUserPromptResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "stream_sanitize_user_prompt" not in self._stubs:
            self._stubs["stream_sanitize_user_prompt"] = (
                self._logged_channel.stream_stream(
                    "/google.cloud.modelarmor.v1beta.ModelArmor/StreamSanitizeUserPrompt",
                    request_serializer=service.SanitizeUserPromptRequest.serialize,
                    response_deserializer=service.SanitizeUserPromptResponse.deserialize,
                )
            )
        return self._stubs["stream_sanitize_user_prompt"]

    @property
    def stream_sanitize_model_response(
        self,
    ) -> Callable[
        [service.SanitizeModelResponseRequest],
        Awaitable[service.SanitizeModelResponseResponse],
    ]:
        r"""Return a callable for the stream sanitize model response method over gRPC.

        Streaming version of Sanitizes Model Response.

        Returns:
            Callable[[~.SanitizeModelResponseRequest],
                    Awaitable[~.SanitizeModelResponseResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "stream_sanitize_model_response" not in self._stubs:
            self._stubs["stream_sanitize_model_response"] = (
                self._logged_channel.stream_stream(
                    "/google.cloud.modelarmor.v1beta.ModelArmor/StreamSanitizeModelResponse",
                    request_serializer=service.SanitizeModelResponseRequest.serialize,
                    response_deserializer=service.SanitizeModelResponseResponse.deserialize,
                )
            )
        return self._stubs["stream_sanitize_model_response"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.list_templates: self._wrap_async_method(
                self.list_templates,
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
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/ListTemplates",
            ),
            self.get_template: self._wrap_async_method(
                self.get_template,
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
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/GetTemplate",
            ),
            self.create_template: self._wrap_async_method(
                self.create_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/CreateTemplate",
            ),
            self.update_template: self._wrap_async_method(
                self.update_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/UpdateTemplate",
            ),
            self.delete_template: self._wrap_async_method(
                self.delete_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/DeleteTemplate",
            ),
            self.get_floor_setting: self._wrap_async_method(
                self.get_floor_setting,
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
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/GetFloorSetting",
            ),
            self.update_floor_setting: self._wrap_async_method(
                self.update_floor_setting,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/UpdateFloorSetting",
            ),
            self.sanitize_user_prompt: self._wrap_async_method(
                self.sanitize_user_prompt,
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
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/SanitizeUserPrompt",
            ),
            self.sanitize_model_response: self._wrap_async_method(
                self.sanitize_model_response,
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
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/SanitizeModelResponse",
            ),
            self.stream_sanitize_user_prompt: self._wrap_async_method(
                self.stream_sanitize_user_prompt,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/StreamSanitizeUserPrompt",
                is_streaming=True,
            ),
            self.stream_sanitize_model_response: self._wrap_async_method(
                self.stream_sanitize_model_response,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.modelarmor.v1beta.ModelArmor/StreamSanitizeModelResponse",
                is_streaming=True,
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
        }

    def close(self):
        return self._logged_channel.close()

    @property
    def kind(self) -> str:
        return "grpc_asyncio"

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


__all__ = ("ModelArmorGrpcAsyncIOTransport",)
