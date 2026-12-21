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

import google.api.httpbody_pb2 as httpbody_pb2  # type: ignore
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
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf.json_format import MessageToJson
from grpc.experimental import aio  # type: ignore

from google.cloud.chronicle_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.chronicle_v1._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.chronicle_v1.types import feed
from google.cloud.chronicle_v1.types import feed as gcc_feed

from .base import DEFAULT_CLIENT_INFO, FeedsServiceTransport
from .grpc import FeedsServiceGrpcTransport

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
                    "serviceName": "google.cloud.chronicle.v1.FeedsService",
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
                    "serviceName": "google.cloud.chronicle.v1.FeedsService",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class FeedsServiceGrpcAsyncIOTransport(FeedsServiceTransport):
    """gRPC AsyncIO backend transport for FeedsService.

    FeedsService contains procedures for managing Chronicle
    third-party feeds.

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
        host: str = "chronicle.googleapis.com",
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
        host: str = "chronicle.googleapis.com",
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
                 The hostname to connect to (default: 'chronicle.googleapis.com').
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
    def fetch_service_account_for_customer(
        self,
    ) -> Callable[
        [feed.FetchServiceAccountForCustomerRequest], Awaitable[feed.FeedServiceAccount]
    ]:
        r"""Return a callable for the fetch service account for
        customer method over gRPC.

        Fetch Chronicle's service account used for ingesting
        data from Cloud Storage buckets.

        Returns:
            Callable[[~.FetchServiceAccountForCustomerRequest],
                    Awaitable[~.FeedServiceAccount]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "fetch_service_account_for_customer" not in self._stubs:
            self._stubs["fetch_service_account_for_customer"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.chronicle.v1.FeedsService/FetchServiceAccountForCustomer",
                    request_serializer=feed.FetchServiceAccountForCustomerRequest.serialize,
                    response_deserializer=feed.FeedServiceAccount.deserialize,
                )
            )
        return self._stubs["fetch_service_account_for_customer"]

    @property
    def create_feed(
        self,
    ) -> Callable[[gcc_feed.CreateFeedRequest], Awaitable[gcc_feed.Feed]]:
        r"""Return a callable for the create feed method over gRPC.

        Creates a feed.

        Returns:
            Callable[[~.CreateFeedRequest],
                    Awaitable[~.Feed]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_feed" not in self._stubs:
            self._stubs["create_feed"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/CreateFeed",
                request_serializer=gcc_feed.CreateFeedRequest.serialize,
                response_deserializer=gcc_feed.Feed.deserialize,
            )
        return self._stubs["create_feed"]

    @property
    def get_feed(self) -> Callable[[feed.GetFeedRequest], Awaitable[feed.Feed]]:
        r"""Return a callable for the get feed method over gRPC.

        Gets a feed.

        Returns:
            Callable[[~.GetFeedRequest],
                    Awaitable[~.Feed]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_feed" not in self._stubs:
            self._stubs["get_feed"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/GetFeed",
                request_serializer=feed.GetFeedRequest.serialize,
                response_deserializer=feed.Feed.deserialize,
            )
        return self._stubs["get_feed"]

    @property
    def delete_feed(
        self,
    ) -> Callable[[feed.DeleteFeedRequest], Awaitable[empty_pb2.Empty]]:
        r"""Return a callable for the delete feed method over gRPC.

        Deletes a feed.

        Returns:
            Callable[[~.DeleteFeedRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_feed" not in self._stubs:
            self._stubs["delete_feed"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/DeleteFeed",
                request_serializer=feed.DeleteFeedRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_feed"]

    @property
    def enable_feed(self) -> Callable[[feed.EnableFeedRequest], Awaitable[feed.Feed]]:
        r"""Return a callable for the enable feed method over gRPC.

        Enable feed for ingestion.

        Returns:
            Callable[[~.EnableFeedRequest],
                    Awaitable[~.Feed]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "enable_feed" not in self._stubs:
            self._stubs["enable_feed"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/EnableFeed",
                request_serializer=feed.EnableFeedRequest.serialize,
                response_deserializer=feed.Feed.deserialize,
            )
        return self._stubs["enable_feed"]

    @property
    def disable_feed(self) -> Callable[[feed.DisableFeedRequest], Awaitable[feed.Feed]]:
        r"""Return a callable for the disable feed method over gRPC.

        Disable feed for ingestion. Make FeedState ARCHIVED.

        Returns:
            Callable[[~.DisableFeedRequest],
                    Awaitable[~.Feed]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "disable_feed" not in self._stubs:
            self._stubs["disable_feed"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/DisableFeed",
                request_serializer=feed.DisableFeedRequest.serialize,
                response_deserializer=feed.Feed.deserialize,
            )
        return self._stubs["disable_feed"]

    @property
    def list_feeds(
        self,
    ) -> Callable[[feed.ListFeedsRequest], Awaitable[feed.ListFeedsResponse]]:
        r"""Return a callable for the list feeds method over gRPC.

        Lists all feeds for the customer.

        Returns:
            Callable[[~.ListFeedsRequest],
                    Awaitable[~.ListFeedsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_feeds" not in self._stubs:
            self._stubs["list_feeds"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/ListFeeds",
                request_serializer=feed.ListFeedsRequest.serialize,
                response_deserializer=feed.ListFeedsResponse.deserialize,
            )
        return self._stubs["list_feeds"]

    @property
    def list_feed_packs(
        self,
    ) -> Callable[[feed.ListFeedPacksRequest], Awaitable[feed.ListFeedPacksResponse]]:
        r"""Return a callable for the list feed packs method over gRPC.

        Lists Packs for which feeds can be configured.

        Returns:
            Callable[[~.ListFeedPacksRequest],
                    Awaitable[~.ListFeedPacksResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_feed_packs" not in self._stubs:
            self._stubs["list_feed_packs"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/ListFeedPacks",
                request_serializer=feed.ListFeedPacksRequest.serialize,
                response_deserializer=feed.ListFeedPacksResponse.deserialize,
            )
        return self._stubs["list_feed_packs"]

    @property
    def get_feed_pack(
        self,
    ) -> Callable[[feed.GetFeedPackRequest], Awaitable[feed.FeedPack]]:
        r"""Return a callable for the get feed pack method over gRPC.

        Gets a feed pack.

        Returns:
            Callable[[~.GetFeedPackRequest],
                    Awaitable[~.FeedPack]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_feed_pack" not in self._stubs:
            self._stubs["get_feed_pack"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/GetFeedPack",
                request_serializer=feed.GetFeedPackRequest.serialize,
                response_deserializer=feed.FeedPack.deserialize,
            )
        return self._stubs["get_feed_pack"]

    @property
    def update_feed(
        self,
    ) -> Callable[[gcc_feed.UpdateFeedRequest], Awaitable[gcc_feed.Feed]]:
        r"""Return a callable for the update feed method over gRPC.

        Updates the full feed.

        Returns:
            Callable[[~.UpdateFeedRequest],
                    Awaitable[~.Feed]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_feed" not in self._stubs:
            self._stubs["update_feed"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/UpdateFeed",
                request_serializer=gcc_feed.UpdateFeedRequest.serialize,
                response_deserializer=gcc_feed.Feed.deserialize,
            )
        return self._stubs["update_feed"]

    @property
    def list_feed_source_type_schemas(
        self,
    ) -> Callable[
        [feed.ListFeedSourceTypeSchemasRequest],
        Awaitable[feed.ListFeedSourceTypeSchemasResponse],
    ]:
        r"""Return a callable for the list feed source type schemas method over gRPC.

        List all FeedSourceTypeSchemas.

        Returns:
            Callable[[~.ListFeedSourceTypeSchemasRequest],
                    Awaitable[~.ListFeedSourceTypeSchemasResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_feed_source_type_schemas" not in self._stubs:
            self._stubs["list_feed_source_type_schemas"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.chronicle.v1.FeedsService/ListFeedSourceTypeSchemas",
                    request_serializer=feed.ListFeedSourceTypeSchemasRequest.serialize,
                    response_deserializer=feed.ListFeedSourceTypeSchemasResponse.deserialize,
                )
            )
        return self._stubs["list_feed_source_type_schemas"]

    @property
    def list_log_type_schemas(
        self,
    ) -> Callable[
        [feed.ListLogTypeSchemasRequest], Awaitable[feed.ListLogTypeSchemasResponse]
    ]:
        r"""Return a callable for the list log type schemas method over gRPC.

        List all LogTypeSchemas compatible with a given
        FeedSourceType.

        Returns:
            Callable[[~.ListLogTypeSchemasRequest],
                    Awaitable[~.ListLogTypeSchemasResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_log_type_schemas" not in self._stubs:
            self._stubs["list_log_type_schemas"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/ListLogTypeSchemas",
                request_serializer=feed.ListLogTypeSchemasRequest.serialize,
                response_deserializer=feed.ListLogTypeSchemasResponse.deserialize,
            )
        return self._stubs["list_log_type_schemas"]

    @property
    def import_push_logs(
        self,
    ) -> Callable[[feed.ImportPushLogsRequest], Awaitable[httpbody_pb2.HttpBody]]:
        r"""Return a callable for the import push logs method over gRPC.

        Import logs coming from https push feeds.
        All log entries must be valid UTF-8. A single invalid
        event will cause the entire request to be rejected.

        Returns:
            Callable[[~.ImportPushLogsRequest],
                    Awaitable[~.HttpBody]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "import_push_logs" not in self._stubs:
            self._stubs["import_push_logs"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/ImportPushLogs",
                request_serializer=feed.ImportPushLogsRequest.serialize,
                response_deserializer=httpbody_pb2.HttpBody.FromString,
            )
        return self._stubs["import_push_logs"]

    @property
    def generate_secret(
        self,
    ) -> Callable[[feed.GenerateSecretRequest], Awaitable[feed.GenerateSecretResponse]]:
        r"""Return a callable for the generate secret method over gRPC.

        Generates a new secret for https push feeds which do
        not support jwt tokens. Secrets once generated should be
        copied and stored in safe place to be used while
        configuring https push feeds.Please note that you can
        always generate a new secret again for a feed using this
        API but it will invalidate the previously generated
        secret for the feed.

        Returns:
            Callable[[~.GenerateSecretRequest],
                    Awaitable[~.GenerateSecretResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "generate_secret" not in self._stubs:
            self._stubs["generate_secret"] = self._logged_channel.unary_unary(
                "/google.cloud.chronicle.v1.FeedsService/GenerateSecret",
                request_serializer=feed.GenerateSecretRequest.serialize,
                response_deserializer=feed.GenerateSecretResponse.deserialize,
            )
        return self._stubs["generate_secret"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.fetch_service_account_for_customer: self._wrap_async_method(
                self.fetch_service_account_for_customer,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/FetchServiceAccountForCustomer",
            ),
            self.create_feed: self._wrap_async_method(
                self.create_feed,
                default_timeout=300.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/CreateFeed",
            ),
            self.get_feed: self._wrap_async_method(
                self.get_feed,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=30.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/GetFeed",
            ),
            self.delete_feed: self._wrap_async_method(
                self.delete_feed,
                default_timeout=300.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/DeleteFeed",
            ),
            self.enable_feed: self._wrap_async_method(
                self.enable_feed,
                default_timeout=300.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/EnableFeed",
            ),
            self.disable_feed: self._wrap_async_method(
                self.disable_feed,
                default_timeout=300.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/DisableFeed",
            ),
            self.list_feeds: self._wrap_async_method(
                self.list_feeds,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=300.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=300.0,
                ),
                default_timeout=300.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/ListFeeds",
            ),
            self.list_feed_packs: self._wrap_async_method(
                self.list_feed_packs,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/ListFeedPacks",
            ),
            self.get_feed_pack: self._wrap_async_method(
                self.get_feed_pack,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=30.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/GetFeedPack",
            ),
            self.update_feed: self._wrap_async_method(
                self.update_feed,
                default_timeout=300.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/UpdateFeed",
            ),
            self.list_feed_source_type_schemas: self._wrap_async_method(
                self.list_feed_source_type_schemas,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/ListFeedSourceTypeSchemas",
            ),
            self.list_log_type_schemas: self._wrap_async_method(
                self.list_log_type_schemas,
                default_retry=retries.AsyncRetry(
                    initial=1.0,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=60.0,
                ),
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/ListLogTypeSchemas",
            ),
            self.import_push_logs: self._wrap_async_method(
                self.import_push_logs,
                default_timeout=120.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/ImportPushLogs",
            ),
            self.generate_secret: self._wrap_async_method(
                self.generate_secret,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.chronicle.v1.FeedsService/GenerateSecret",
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


__all__ = ("FeedsServiceGrpcAsyncIOTransport",)
