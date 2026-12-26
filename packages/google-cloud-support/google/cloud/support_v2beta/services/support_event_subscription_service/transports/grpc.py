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
from typing import TYPE_CHECKING, Callable, Dict, Optional, Sequence, Tuple, Union

import google.auth  # type: ignore
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
import google.protobuf.message
import grpc  # type: ignore
import proto  # type: ignore
from google.api_core import client_options as client_options_lib
from google.api_core import gapic_v1, grpc_helpers
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.transport.grpc import SslCredentials  # type: ignore
from google.protobuf.json_format import MessageToJson

from google.cloud.support_v2beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.support_v2beta._compat import (
    _observability,
    apply_channel_interceptors,
)
from google.cloud.support_v2beta.types import (
    support_event_subscription,
    support_event_subscription_service,
)
from google.cloud.support_v2beta.types import (
    support_event_subscription as gcs_support_event_subscription,
)

from .base import DEFAULT_CLIENT_INFO, SupportEventSubscriptionServiceTransport

if TYPE_CHECKING:  # pragma: NO COVER
    # ClientInterceptor was added in google-api-core 2.36.0+; ignore attribute-defined for older api-core versions during type checking
    from google.api_core.grpc_helpers import (
        ClientInterceptor,  # type: ignore[attr-defined]
    )

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = std_logging.getLogger(__name__)


class _LoggingClientInterceptor(grpc.UnaryUnaryClientInterceptor):  # pragma: NO COVER
    def intercept_unary_unary(self, continuation, client_call_details, request):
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
                    "serviceName": "google.cloud.support.v2beta.SupportEventSubscriptionService",
                    "rpcName": str(client_call_details.method),
                    "request": grpc_request,
                    "metadata": grpc_request["metadata"],
                },
            )
        response = continuation(client_call_details, request)
        if logging_enabled:  # pragma: NO COVER
            response_metadata = response.trailing_metadata()
            # Convert gRPC metadata `<class 'grpc.aio._metadata.Metadata'>` to list of tuples
            metadata = (
                dict([(k, str(v)) for k, v in response_metadata])
                if response_metadata
                else None
            )
            result = response.result()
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
                f"Received response for {client_call_details.method}.",
                extra={
                    "serviceName": "google.cloud.support.v2beta.SupportEventSubscriptionService",
                    "rpcName": client_call_details.method,
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class SupportEventSubscriptionServiceGrpcTransport(
    SupportEventSubscriptionServiceTransport
):
    """gRPC backend transport for SupportEventSubscriptionService.

    Service for managing customer support event subscriptions.

    This class defines the same methods as the primary client, so the
    primary client can load the underlying transport implementation
    and call it.

    It sends protocol buffers over the wire using gRPC (which is built on
    top of HTTP/2); the ``grpcio`` package must be installed.
    """

    _stubs: Dict[str, Callable]

    def __init__(
        self,
        *,
        host: str = "cloudsupport.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        channel: Optional[Union[grpc.Channel, Callable[..., grpc.Channel]]] = None,
        api_mtls_endpoint: Optional[str] = None,
        client_cert_source: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        ssl_channel_credentials: Optional[grpc.ChannelCredentials] = None,
        client_cert_source_for_mtls: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        api_audience: Optional[str] = None,
        interceptors: Optional[
            Sequence[Union["ClientInterceptor", Callable[[grpc.Channel], grpc.Channel]]]
        ] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'cloudsupport.googleapis.com').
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
            scopes (Optional(Sequence[str])): A list of scopes. This argument is
                ignored if a ``channel`` instance is provided.
            channel (Optional[Union[grpc.Channel, Callable[..., grpc.Channel]]]):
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
            interceptors (Optional[Sequence[Union[ClientInterceptor, Callable[[grpc.Channel], grpc.Channel]]]]):
                Additional interceptors (or callables that apply interceptors) to apply to the
                gRPC channel.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.

        Raises:
          google.auth.exceptions.MutualTLSChannelError: If mutual TLS transport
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

        if isinstance(channel, grpc.Channel):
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

        channel_interceptors = list(interceptors) if interceptors else []
        _otel_interceptor_kwargs = (
            {"default_host": self._default_host} if _SUPPORTS_DEFAULT_HOST else {}
        )
        if (
            _observability is not None
            and (
                otel_interceptor := _observability.get_otel_interceptor(
                    self._client_options, **_otel_interceptor_kwargs
                )
            )
            is not None
            and otel_interceptor not in channel_interceptors
            and not any(
                getattr(i, "_is_otel_interceptor", None) is True
                for i in channel_interceptors
            )
        ):
            channel_interceptors.append(otel_interceptor)

        self._grpc_channel = apply_channel_interceptors(
            self._grpc_channel, channel_interceptors
        )

        self._interceptor = _LoggingClientInterceptor()
        self._logged_channel = grpc.intercept_channel(
            self._grpc_channel, self._interceptor
        )

        # Wrap messages. This must be done after self._logged_channel exists
        self._prep_wrapped_messages(client_info)

    @classmethod
    def create_channel(
        cls,
        host: str = "cloudsupport.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        quota_project_id: Optional[str] = None,
        **kwargs,
    ) -> grpc.Channel:
        """Create and return a gRPC channel object.
        Args:
            host (Optional[str]): The host for the channel to use.
            credentials (Optional[~.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify this application to the service. If
                none are specified, the client will attempt to ascertain
                the credentials from the environment.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is mutually exclusive with credentials.  This argument will be
                removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A optional list of scopes needed for this
                service. These are only used when credentials are not specified and
                are passed to :func:`google.auth.default`.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            kwargs (Optional[dict]): Keyword arguments, which are passed to the
                channel creation.
        Returns:
            grpc.Channel: A gRPC channel object.

        Raises:
            google.api_core.exceptions.DuplicateCredentialArgs: If both ``credentials``
              and ``credentials_file`` are passed.
        """

        return grpc_helpers.create_channel(
            host,
            credentials=credentials,
            credentials_file=credentials_file,
            quota_project_id=quota_project_id,
            default_scopes=cls.AUTH_SCOPES,
            scopes=scopes,
            default_host=cls.DEFAULT_HOST,
            **kwargs,
        )

    @property
    def grpc_channel(self) -> grpc.Channel:
        """Return the channel designed to connect to this service."""
        return self._grpc_channel

    @property
    def create_support_event_subscription(
        self,
    ) -> Callable[
        [support_event_subscription_service.CreateSupportEventSubscriptionRequest],
        gcs_support_event_subscription.SupportEventSubscription,
    ]:
        r"""Return a callable for the create support event
        subscription method over gRPC.

        Creates a support event subscription for an
        organization.

        Returns:
            Callable[[~.CreateSupportEventSubscriptionRequest],
                    ~.SupportEventSubscription]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_support_event_subscription" not in self._stubs:
            self._stubs["create_support_event_subscription"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.support.v2beta.SupportEventSubscriptionService/CreateSupportEventSubscription",
                    request_serializer=support_event_subscription_service.CreateSupportEventSubscriptionRequest.serialize,
                    response_deserializer=gcs_support_event_subscription.SupportEventSubscription.deserialize,
                )
            )
        return self._stubs["create_support_event_subscription"]

    @property
    def get_support_event_subscription(
        self,
    ) -> Callable[
        [support_event_subscription_service.GetSupportEventSubscriptionRequest],
        support_event_subscription.SupportEventSubscription,
    ]:
        r"""Return a callable for the get support event subscription method over gRPC.

        Gets a support event subscription.

        Returns:
            Callable[[~.GetSupportEventSubscriptionRequest],
                    ~.SupportEventSubscription]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_support_event_subscription" not in self._stubs:
            self._stubs["get_support_event_subscription"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.support.v2beta.SupportEventSubscriptionService/GetSupportEventSubscription",
                    request_serializer=support_event_subscription_service.GetSupportEventSubscriptionRequest.serialize,
                    response_deserializer=support_event_subscription.SupportEventSubscription.deserialize,
                )
            )
        return self._stubs["get_support_event_subscription"]

    @property
    def list_support_event_subscriptions(
        self,
    ) -> Callable[
        [support_event_subscription_service.ListSupportEventSubscriptionsRequest],
        support_event_subscription_service.ListSupportEventSubscriptionsResponse,
    ]:
        r"""Return a callable for the list support event
        subscriptions method over gRPC.

        Lists support event subscriptions for an
        organization.

        Returns:
            Callable[[~.ListSupportEventSubscriptionsRequest],
                    ~.ListSupportEventSubscriptionsResponse]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_support_event_subscriptions" not in self._stubs:
            self._stubs["list_support_event_subscriptions"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.support.v2beta.SupportEventSubscriptionService/ListSupportEventSubscriptions",
                    request_serializer=support_event_subscription_service.ListSupportEventSubscriptionsRequest.serialize,
                    response_deserializer=support_event_subscription_service.ListSupportEventSubscriptionsResponse.deserialize,
                )
            )
        return self._stubs["list_support_event_subscriptions"]

    @property
    def update_support_event_subscription(
        self,
    ) -> Callable[
        [support_event_subscription_service.UpdateSupportEventSubscriptionRequest],
        gcs_support_event_subscription.SupportEventSubscription,
    ]:
        r"""Return a callable for the update support event
        subscription method over gRPC.

        Updates a support event subscription.

        Returns:
            Callable[[~.UpdateSupportEventSubscriptionRequest],
                    ~.SupportEventSubscription]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_support_event_subscription" not in self._stubs:
            self._stubs["update_support_event_subscription"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.support.v2beta.SupportEventSubscriptionService/UpdateSupportEventSubscription",
                    request_serializer=support_event_subscription_service.UpdateSupportEventSubscriptionRequest.serialize,
                    response_deserializer=gcs_support_event_subscription.SupportEventSubscription.deserialize,
                )
            )
        return self._stubs["update_support_event_subscription"]

    @property
    def delete_support_event_subscription(
        self,
    ) -> Callable[
        [support_event_subscription_service.DeleteSupportEventSubscriptionRequest],
        support_event_subscription.SupportEventSubscription,
    ]:
        r"""Return a callable for the delete support event
        subscription method over gRPC.

        Soft deletes a support event subscription.

        Returns:
            Callable[[~.DeleteSupportEventSubscriptionRequest],
                    ~.SupportEventSubscription]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_support_event_subscription" not in self._stubs:
            self._stubs["delete_support_event_subscription"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.support.v2beta.SupportEventSubscriptionService/DeleteSupportEventSubscription",
                    request_serializer=support_event_subscription_service.DeleteSupportEventSubscriptionRequest.serialize,
                    response_deserializer=support_event_subscription.SupportEventSubscription.deserialize,
                )
            )
        return self._stubs["delete_support_event_subscription"]

    @property
    def undelete_support_event_subscription(
        self,
    ) -> Callable[
        [support_event_subscription_service.UndeleteSupportEventSubscriptionRequest],
        support_event_subscription.SupportEventSubscription,
    ]:
        r"""Return a callable for the undelete support event
        subscription method over gRPC.

        Undeletes a support event subscription.

        Returns:
            Callable[[~.UndeleteSupportEventSubscriptionRequest],
                    ~.SupportEventSubscription]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "undelete_support_event_subscription" not in self._stubs:
            self._stubs["undelete_support_event_subscription"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.support.v2beta.SupportEventSubscriptionService/UndeleteSupportEventSubscription",
                    request_serializer=support_event_subscription_service.UndeleteSupportEventSubscriptionRequest.serialize,
                    response_deserializer=support_event_subscription.SupportEventSubscription.deserialize,
                )
            )
        return self._stubs["undelete_support_event_subscription"]

    @property
    def expunge_support_event_subscription(
        self,
    ) -> Callable[
        [support_event_subscription_service.ExpungeSupportEventSubscriptionRequest],
        empty_pb2.Empty,
    ]:
        r"""Return a callable for the expunge support event
        subscription method over gRPC.

        Expunges a support event subscription.

        EXAMPLES:

        cURL:

        .. code:: shell

           support_event_subscription="organizations/123456789/supportEventSubscriptions/abcdef123456"
           curl \
             --request POST \
             --header "Authorization: Bearer $(gcloud auth print-access-token)" \
             "https://cloudsupport.googleapis.com/v2beta/$support_event_subscription:expunge"

        Python:

        .. code:: python

           import googleapiclient.discovery

           api_version = "v2beta"
           supportApiService = googleapiclient.discovery.build(
               serviceName="cloudsupport",
               version=api_version,
               discoveryServiceUrl=f"https://cloudsupport.googleapis.com/$discovery/rest?version={api_version}",
           )

           request = supportApiService.supportEventSubscriptions().expunge(
               name="organizations/123456789/supportEventSubscriptions/abcdef123456"
           )
           print(request.execute())

        Returns:
            Callable[[~.ExpungeSupportEventSubscriptionRequest],
                    ~.Empty]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "expunge_support_event_subscription" not in self._stubs:
            self._stubs["expunge_support_event_subscription"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.support.v2beta.SupportEventSubscriptionService/ExpungeSupportEventSubscription",
                    request_serializer=support_event_subscription_service.ExpungeSupportEventSubscriptionRequest.serialize,
                    response_deserializer=empty_pb2.Empty.FromString,
                )
            )
        return self._stubs["expunge_support_event_subscription"]

    def close(self):
        self._logged_channel.close()

    @property
    def kind(self) -> str:
        return "grpc"


__all__ = ("SupportEventSubscriptionServiceGrpcTransport",)
