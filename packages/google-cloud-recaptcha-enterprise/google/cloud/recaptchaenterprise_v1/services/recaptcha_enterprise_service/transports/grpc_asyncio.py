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

from google.cloud.recaptchaenterprise_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.recaptchaenterprise_v1._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.recaptchaenterprise_v1.types import recaptchaenterprise

from .base import DEFAULT_CLIENT_INFO, RecaptchaEnterpriseServiceTransport
from .grpc import RecaptchaEnterpriseServiceGrpcTransport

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
                    "serviceName": "google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService",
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
                    "serviceName": "google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class RecaptchaEnterpriseServiceGrpcAsyncIOTransport(
    RecaptchaEnterpriseServiceTransport
):
    """gRPC AsyncIO backend transport for RecaptchaEnterpriseService.

    Service to determine the likelihood an event is legitimate.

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
        host: str = "recaptchaenterprise.googleapis.com",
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
        host: str = "recaptchaenterprise.googleapis.com",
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
                 The hostname to connect to (default: 'recaptchaenterprise.googleapis.com').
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
    def create_assessment(
        self,
    ) -> Callable[
        [recaptchaenterprise.CreateAssessmentRequest],
        Awaitable[recaptchaenterprise.Assessment],
    ]:
        r"""Return a callable for the create assessment method over gRPC.

        Creates an Assessment of the likelihood an event is
        legitimate.

        Returns:
            Callable[[~.CreateAssessmentRequest],
                    Awaitable[~.Assessment]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_assessment" not in self._stubs:
            self._stubs["create_assessment"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/CreateAssessment",
                request_serializer=recaptchaenterprise.CreateAssessmentRequest.serialize,
                response_deserializer=recaptchaenterprise.Assessment.deserialize,
            )
        return self._stubs["create_assessment"]

    @property
    def annotate_assessment(
        self,
    ) -> Callable[
        [recaptchaenterprise.AnnotateAssessmentRequest],
        Awaitable[recaptchaenterprise.AnnotateAssessmentResponse],
    ]:
        r"""Return a callable for the annotate assessment method over gRPC.

        Annotates a previously created Assessment to provide
        additional information on whether the event turned out
        to be authentic or fraudulent.

        Returns:
            Callable[[~.AnnotateAssessmentRequest],
                    Awaitable[~.AnnotateAssessmentResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "annotate_assessment" not in self._stubs:
            self._stubs["annotate_assessment"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/AnnotateAssessment",
                request_serializer=recaptchaenterprise.AnnotateAssessmentRequest.serialize,
                response_deserializer=recaptchaenterprise.AnnotateAssessmentResponse.deserialize,
            )
        return self._stubs["annotate_assessment"]

    @property
    def create_key(
        self,
    ) -> Callable[
        [recaptchaenterprise.CreateKeyRequest], Awaitable[recaptchaenterprise.Key]
    ]:
        r"""Return a callable for the create key method over gRPC.

        Creates a new reCAPTCHA Enterprise key.

        Returns:
            Callable[[~.CreateKeyRequest],
                    Awaitable[~.Key]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_key" not in self._stubs:
            self._stubs["create_key"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/CreateKey",
                request_serializer=recaptchaenterprise.CreateKeyRequest.serialize,
                response_deserializer=recaptchaenterprise.Key.deserialize,
            )
        return self._stubs["create_key"]

    @property
    def list_keys(
        self,
    ) -> Callable[
        [recaptchaenterprise.ListKeysRequest],
        Awaitable[recaptchaenterprise.ListKeysResponse],
    ]:
        r"""Return a callable for the list keys method over gRPC.

        Returns the list of all keys that belong to a
        project.

        Returns:
            Callable[[~.ListKeysRequest],
                    Awaitable[~.ListKeysResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_keys" not in self._stubs:
            self._stubs["list_keys"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListKeys",
                request_serializer=recaptchaenterprise.ListKeysRequest.serialize,
                response_deserializer=recaptchaenterprise.ListKeysResponse.deserialize,
            )
        return self._stubs["list_keys"]

    @property
    def retrieve_legacy_secret_key(
        self,
    ) -> Callable[
        [recaptchaenterprise.RetrieveLegacySecretKeyRequest],
        Awaitable[recaptchaenterprise.RetrieveLegacySecretKeyResponse],
    ]:
        r"""Return a callable for the retrieve legacy secret key method over gRPC.

        Returns the secret key related to the specified
        public key. You must use the legacy secret key only in a
        3rd party integration with legacy reCAPTCHA.

        Returns:
            Callable[[~.RetrieveLegacySecretKeyRequest],
                    Awaitable[~.RetrieveLegacySecretKeyResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "retrieve_legacy_secret_key" not in self._stubs:
            self._stubs["retrieve_legacy_secret_key"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/RetrieveLegacySecretKey",
                    request_serializer=recaptchaenterprise.RetrieveLegacySecretKeyRequest.serialize,
                    response_deserializer=recaptchaenterprise.RetrieveLegacySecretKeyResponse.deserialize,
                )
            )
        return self._stubs["retrieve_legacy_secret_key"]

    @property
    def get_key(
        self,
    ) -> Callable[
        [recaptchaenterprise.GetKeyRequest], Awaitable[recaptchaenterprise.Key]
    ]:
        r"""Return a callable for the get key method over gRPC.

        Returns the specified key.

        Returns:
            Callable[[~.GetKeyRequest],
                    Awaitable[~.Key]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_key" not in self._stubs:
            self._stubs["get_key"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetKey",
                request_serializer=recaptchaenterprise.GetKeyRequest.serialize,
                response_deserializer=recaptchaenterprise.Key.deserialize,
            )
        return self._stubs["get_key"]

    @property
    def update_key(
        self,
    ) -> Callable[
        [recaptchaenterprise.UpdateKeyRequest], Awaitable[recaptchaenterprise.Key]
    ]:
        r"""Return a callable for the update key method over gRPC.

        Updates the specified key.

        Returns:
            Callable[[~.UpdateKeyRequest],
                    Awaitable[~.Key]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_key" not in self._stubs:
            self._stubs["update_key"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/UpdateKey",
                request_serializer=recaptchaenterprise.UpdateKeyRequest.serialize,
                response_deserializer=recaptchaenterprise.Key.deserialize,
            )
        return self._stubs["update_key"]

    @property
    def delete_key(
        self,
    ) -> Callable[[recaptchaenterprise.DeleteKeyRequest], Awaitable[empty_pb2.Empty]]:
        r"""Return a callable for the delete key method over gRPC.

        Deletes the specified key.

        Returns:
            Callable[[~.DeleteKeyRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_key" not in self._stubs:
            self._stubs["delete_key"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/DeleteKey",
                request_serializer=recaptchaenterprise.DeleteKeyRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_key"]

    @property
    def migrate_key(
        self,
    ) -> Callable[
        [recaptchaenterprise.MigrateKeyRequest], Awaitable[recaptchaenterprise.Key]
    ]:
        r"""Return a callable for the migrate key method over gRPC.

        Migrates an existing key from reCAPTCHA to reCAPTCHA
        Enterprise. Once a key is migrated, it can be used from
        either product. SiteVerify requests are billed as
        CreateAssessment calls. You must be authenticated as one
        of the current owners of the reCAPTCHA Key, and your
        user must have the reCAPTCHA Enterprise Admin IAM role
        in the destination project.

        Returns:
            Callable[[~.MigrateKeyRequest],
                    Awaitable[~.Key]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "migrate_key" not in self._stubs:
            self._stubs["migrate_key"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/MigrateKey",
                request_serializer=recaptchaenterprise.MigrateKeyRequest.serialize,
                response_deserializer=recaptchaenterprise.Key.deserialize,
            )
        return self._stubs["migrate_key"]

    @property
    def add_ip_override(
        self,
    ) -> Callable[
        [recaptchaenterprise.AddIpOverrideRequest],
        Awaitable[recaptchaenterprise.AddIpOverrideResponse],
    ]:
        r"""Return a callable for the add ip override method over gRPC.

        Adds an IP override to a key. The following restrictions hold:

        - The maximum number of IP overrides per key is 1000.
        - For any conflict (such as IP already exists or IP part of an
          existing IP range), an error is returned.

        Returns:
            Callable[[~.AddIpOverrideRequest],
                    Awaitable[~.AddIpOverrideResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "add_ip_override" not in self._stubs:
            self._stubs["add_ip_override"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/AddIpOverride",
                request_serializer=recaptchaenterprise.AddIpOverrideRequest.serialize,
                response_deserializer=recaptchaenterprise.AddIpOverrideResponse.deserialize,
            )
        return self._stubs["add_ip_override"]

    @property
    def remove_ip_override(
        self,
    ) -> Callable[
        [recaptchaenterprise.RemoveIpOverrideRequest],
        Awaitable[recaptchaenterprise.RemoveIpOverrideResponse],
    ]:
        r"""Return a callable for the remove ip override method over gRPC.

        Removes an IP override from a key. The following restrictions
        hold:

        - If the IP isn't found in an existing IP override, a
          ``NOT_FOUND`` error is returned.
        - If the IP is found in an existing IP override, but the
          override type does not match, a ``NOT_FOUND`` error is
          returned.

        Returns:
            Callable[[~.RemoveIpOverrideRequest],
                    Awaitable[~.RemoveIpOverrideResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "remove_ip_override" not in self._stubs:
            self._stubs["remove_ip_override"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/RemoveIpOverride",
                request_serializer=recaptchaenterprise.RemoveIpOverrideRequest.serialize,
                response_deserializer=recaptchaenterprise.RemoveIpOverrideResponse.deserialize,
            )
        return self._stubs["remove_ip_override"]

    @property
    def list_ip_overrides(
        self,
    ) -> Callable[
        [recaptchaenterprise.ListIpOverridesRequest],
        Awaitable[recaptchaenterprise.ListIpOverridesResponse],
    ]:
        r"""Return a callable for the list ip overrides method over gRPC.

        Lists all IP overrides for a key.

        Returns:
            Callable[[~.ListIpOverridesRequest],
                    Awaitable[~.ListIpOverridesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_ip_overrides" not in self._stubs:
            self._stubs["list_ip_overrides"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListIpOverrides",
                request_serializer=recaptchaenterprise.ListIpOverridesRequest.serialize,
                response_deserializer=recaptchaenterprise.ListIpOverridesResponse.deserialize,
            )
        return self._stubs["list_ip_overrides"]

    @property
    def get_metrics(
        self,
    ) -> Callable[
        [recaptchaenterprise.GetMetricsRequest], Awaitable[recaptchaenterprise.Metrics]
    ]:
        r"""Return a callable for the get metrics method over gRPC.

        Get some aggregated metrics for a Key. This data can
        be used to build dashboards.

        Returns:
            Callable[[~.GetMetricsRequest],
                    Awaitable[~.Metrics]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_metrics" not in self._stubs:
            self._stubs["get_metrics"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetMetrics",
                request_serializer=recaptchaenterprise.GetMetricsRequest.serialize,
                response_deserializer=recaptchaenterprise.Metrics.deserialize,
            )
        return self._stubs["get_metrics"]

    @property
    def get_policy(
        self,
    ) -> Callable[
        [recaptchaenterprise.GetPolicyRequest], Awaitable[recaptchaenterprise.Policy]
    ]:
        r"""Return a callable for the get policy method over gRPC.

        Get the policy for a key.

        Returns:
            Callable[[~.GetPolicyRequest],
                    Awaitable[~.Policy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_policy" not in self._stubs:
            self._stubs["get_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetPolicy",
                request_serializer=recaptchaenterprise.GetPolicyRequest.serialize,
                response_deserializer=recaptchaenterprise.Policy.deserialize,
            )
        return self._stubs["get_policy"]

    @property
    def update_policy(
        self,
    ) -> Callable[
        [recaptchaenterprise.UpdatePolicyRequest], Awaitable[recaptchaenterprise.Policy]
    ]:
        r"""Return a callable for the update policy method over gRPC.

        Updates the policy for a key.

        Returns:
            Callable[[~.UpdatePolicyRequest],
                    Awaitable[~.Policy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_policy" not in self._stubs:
            self._stubs["update_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/UpdatePolicy",
                request_serializer=recaptchaenterprise.UpdatePolicyRequest.serialize,
                response_deserializer=recaptchaenterprise.Policy.deserialize,
            )
        return self._stubs["update_policy"]

    @property
    def create_firewall_policy(
        self,
    ) -> Callable[
        [recaptchaenterprise.CreateFirewallPolicyRequest],
        Awaitable[recaptchaenterprise.FirewallPolicy],
    ]:
        r"""Return a callable for the create firewall policy method over gRPC.

        Creates a new FirewallPolicy, specifying conditions
        at which reCAPTCHA Enterprise actions can be executed. A
        project may have a maximum of 1000 policies.

        Returns:
            Callable[[~.CreateFirewallPolicyRequest],
                    Awaitable[~.FirewallPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_firewall_policy" not in self._stubs:
            self._stubs["create_firewall_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/CreateFirewallPolicy",
                request_serializer=recaptchaenterprise.CreateFirewallPolicyRequest.serialize,
                response_deserializer=recaptchaenterprise.FirewallPolicy.deserialize,
            )
        return self._stubs["create_firewall_policy"]

    @property
    def list_firewall_policies(
        self,
    ) -> Callable[
        [recaptchaenterprise.ListFirewallPoliciesRequest],
        Awaitable[recaptchaenterprise.ListFirewallPoliciesResponse],
    ]:
        r"""Return a callable for the list firewall policies method over gRPC.

        Returns the list of all firewall policies that belong
        to a project.

        Returns:
            Callable[[~.ListFirewallPoliciesRequest],
                    Awaitable[~.ListFirewallPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_firewall_policies" not in self._stubs:
            self._stubs["list_firewall_policies"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListFirewallPolicies",
                request_serializer=recaptchaenterprise.ListFirewallPoliciesRequest.serialize,
                response_deserializer=recaptchaenterprise.ListFirewallPoliciesResponse.deserialize,
            )
        return self._stubs["list_firewall_policies"]

    @property
    def get_firewall_policy(
        self,
    ) -> Callable[
        [recaptchaenterprise.GetFirewallPolicyRequest],
        Awaitable[recaptchaenterprise.FirewallPolicy],
    ]:
        r"""Return a callable for the get firewall policy method over gRPC.

        Returns the specified firewall policy.

        Returns:
            Callable[[~.GetFirewallPolicyRequest],
                    Awaitable[~.FirewallPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_firewall_policy" not in self._stubs:
            self._stubs["get_firewall_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetFirewallPolicy",
                request_serializer=recaptchaenterprise.GetFirewallPolicyRequest.serialize,
                response_deserializer=recaptchaenterprise.FirewallPolicy.deserialize,
            )
        return self._stubs["get_firewall_policy"]

    @property
    def update_firewall_policy(
        self,
    ) -> Callable[
        [recaptchaenterprise.UpdateFirewallPolicyRequest],
        Awaitable[recaptchaenterprise.FirewallPolicy],
    ]:
        r"""Return a callable for the update firewall policy method over gRPC.

        Updates the specified firewall policy.

        Returns:
            Callable[[~.UpdateFirewallPolicyRequest],
                    Awaitable[~.FirewallPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_firewall_policy" not in self._stubs:
            self._stubs["update_firewall_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/UpdateFirewallPolicy",
                request_serializer=recaptchaenterprise.UpdateFirewallPolicyRequest.serialize,
                response_deserializer=recaptchaenterprise.FirewallPolicy.deserialize,
            )
        return self._stubs["update_firewall_policy"]

    @property
    def delete_firewall_policy(
        self,
    ) -> Callable[
        [recaptchaenterprise.DeleteFirewallPolicyRequest], Awaitable[empty_pb2.Empty]
    ]:
        r"""Return a callable for the delete firewall policy method over gRPC.

        Deletes the specified firewall policy.

        Returns:
            Callable[[~.DeleteFirewallPolicyRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_firewall_policy" not in self._stubs:
            self._stubs["delete_firewall_policy"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/DeleteFirewallPolicy",
                request_serializer=recaptchaenterprise.DeleteFirewallPolicyRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_firewall_policy"]

    @property
    def reorder_firewall_policies(
        self,
    ) -> Callable[
        [recaptchaenterprise.ReorderFirewallPoliciesRequest],
        Awaitable[recaptchaenterprise.ReorderFirewallPoliciesResponse],
    ]:
        r"""Return a callable for the reorder firewall policies method over gRPC.

        Reorders all firewall policies.

        Returns:
            Callable[[~.ReorderFirewallPoliciesRequest],
                    Awaitable[~.ReorderFirewallPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "reorder_firewall_policies" not in self._stubs:
            self._stubs["reorder_firewall_policies"] = self._logged_channel.unary_unary(
                "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ReorderFirewallPolicies",
                request_serializer=recaptchaenterprise.ReorderFirewallPoliciesRequest.serialize,
                response_deserializer=recaptchaenterprise.ReorderFirewallPoliciesResponse.deserialize,
            )
        return self._stubs["reorder_firewall_policies"]

    @property
    def list_related_account_groups(
        self,
    ) -> Callable[
        [recaptchaenterprise.ListRelatedAccountGroupsRequest],
        Awaitable[recaptchaenterprise.ListRelatedAccountGroupsResponse],
    ]:
        r"""Return a callable for the list related account groups method over gRPC.

        List groups of related accounts.

        Returns:
            Callable[[~.ListRelatedAccountGroupsRequest],
                    Awaitable[~.ListRelatedAccountGroupsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_related_account_groups" not in self._stubs:
            self._stubs["list_related_account_groups"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListRelatedAccountGroups",
                    request_serializer=recaptchaenterprise.ListRelatedAccountGroupsRequest.serialize,
                    response_deserializer=recaptchaenterprise.ListRelatedAccountGroupsResponse.deserialize,
                )
            )
        return self._stubs["list_related_account_groups"]

    @property
    def list_related_account_group_memberships(
        self,
    ) -> Callable[
        [recaptchaenterprise.ListRelatedAccountGroupMembershipsRequest],
        Awaitable[recaptchaenterprise.ListRelatedAccountGroupMembershipsResponse],
    ]:
        r"""Return a callable for the list related account group
        memberships method over gRPC.

        Get memberships in a group of related accounts.

        Returns:
            Callable[[~.ListRelatedAccountGroupMembershipsRequest],
                    Awaitable[~.ListRelatedAccountGroupMembershipsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_related_account_group_memberships" not in self._stubs:
            self._stubs["list_related_account_group_memberships"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListRelatedAccountGroupMemberships",
                    request_serializer=recaptchaenterprise.ListRelatedAccountGroupMembershipsRequest.serialize,
                    response_deserializer=recaptchaenterprise.ListRelatedAccountGroupMembershipsResponse.deserialize,
                )
            )
        return self._stubs["list_related_account_group_memberships"]

    @property
    def search_related_account_group_memberships(
        self,
    ) -> Callable[
        [recaptchaenterprise.SearchRelatedAccountGroupMembershipsRequest],
        Awaitable[recaptchaenterprise.SearchRelatedAccountGroupMembershipsResponse],
    ]:
        r"""Return a callable for the search related account group
        memberships method over gRPC.

        Search group memberships related to a given account.

        Returns:
            Callable[[~.SearchRelatedAccountGroupMembershipsRequest],
                    Awaitable[~.SearchRelatedAccountGroupMembershipsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "search_related_account_group_memberships" not in self._stubs:
            self._stubs["search_related_account_group_memberships"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/SearchRelatedAccountGroupMemberships",
                    request_serializer=recaptchaenterprise.SearchRelatedAccountGroupMembershipsRequest.serialize,
                    response_deserializer=recaptchaenterprise.SearchRelatedAccountGroupMembershipsResponse.deserialize,
                )
            )
        return self._stubs["search_related_account_group_memberships"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.create_assessment: self._wrap_async_method(
                self.create_assessment,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/CreateAssessment",
            ),
            self.annotate_assessment: self._wrap_async_method(
                self.annotate_assessment,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/AnnotateAssessment",
            ),
            self.create_key: self._wrap_async_method(
                self.create_key,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/CreateKey",
            ),
            self.list_keys: self._wrap_async_method(
                self.list_keys,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListKeys",
            ),
            self.retrieve_legacy_secret_key: self._wrap_async_method(
                self.retrieve_legacy_secret_key,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/RetrieveLegacySecretKey",
            ),
            self.get_key: self._wrap_async_method(
                self.get_key,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetKey",
            ),
            self.update_key: self._wrap_async_method(
                self.update_key,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/UpdateKey",
            ),
            self.delete_key: self._wrap_async_method(
                self.delete_key,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/DeleteKey",
            ),
            self.migrate_key: self._wrap_async_method(
                self.migrate_key,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/MigrateKey",
            ),
            self.add_ip_override: self._wrap_async_method(
                self.add_ip_override,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/AddIpOverride",
            ),
            self.remove_ip_override: self._wrap_async_method(
                self.remove_ip_override,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/RemoveIpOverride",
            ),
            self.list_ip_overrides: self._wrap_async_method(
                self.list_ip_overrides,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListIpOverrides",
            ),
            self.get_metrics: self._wrap_async_method(
                self.get_metrics,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetMetrics",
            ),
            self.get_policy: self._wrap_async_method(
                self.get_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetPolicy",
            ),
            self.update_policy: self._wrap_async_method(
                self.update_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/UpdatePolicy",
            ),
            self.create_firewall_policy: self._wrap_async_method(
                self.create_firewall_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/CreateFirewallPolicy",
            ),
            self.list_firewall_policies: self._wrap_async_method(
                self.list_firewall_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListFirewallPolicies",
            ),
            self.get_firewall_policy: self._wrap_async_method(
                self.get_firewall_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/GetFirewallPolicy",
            ),
            self.update_firewall_policy: self._wrap_async_method(
                self.update_firewall_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/UpdateFirewallPolicy",
            ),
            self.delete_firewall_policy: self._wrap_async_method(
                self.delete_firewall_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/DeleteFirewallPolicy",
            ),
            self.reorder_firewall_policies: self._wrap_async_method(
                self.reorder_firewall_policies,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ReorderFirewallPolicies",
            ),
            self.list_related_account_groups: self._wrap_async_method(
                self.list_related_account_groups,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListRelatedAccountGroups",
            ),
            self.list_related_account_group_memberships: self._wrap_async_method(
                self.list_related_account_group_memberships,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/ListRelatedAccountGroupMemberships",
            ),
            self.search_related_account_group_memberships: self._wrap_async_method(
                self.search_related_account_group_memberships,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.recaptchaenterprise.v1.RecaptchaEnterpriseService/SearchRelatedAccountGroupMemberships",
            ),
        }

    def close(self):
        return self._logged_channel.close()

    @property
    def kind(self) -> str:
        return "grpc_asyncio"


__all__ = ("RecaptchaEnterpriseServiceGrpcAsyncIOTransport",)
