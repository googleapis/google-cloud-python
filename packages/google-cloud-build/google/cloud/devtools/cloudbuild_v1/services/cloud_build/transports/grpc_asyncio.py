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

from google.cloud.devtools.cloudbuild_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.devtools.cloudbuild_v1._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.devtools.cloudbuild_v1.types import cloudbuild

from .base import DEFAULT_CLIENT_INFO, CloudBuildTransport
from .grpc import CloudBuildGrpcTransport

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
                    "serviceName": "google.devtools.cloudbuild.v1.CloudBuild",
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
                    "serviceName": "google.devtools.cloudbuild.v1.CloudBuild",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class CloudBuildGrpcAsyncIOTransport(CloudBuildTransport):
    """gRPC AsyncIO backend transport for CloudBuild.

    Creates and manages builds on Google Cloud Platform.

    The main concept used by this API is a ``Build``, which describes
    the location of the source to build, how to build the source, and
    where to store the built artifacts, if any.

    A user can list previously-requested builds or get builds by their
    ID to determine the status of the build.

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
        host: str = "cloudbuild.googleapis.com",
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
        host: str = "cloudbuild.googleapis.com",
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
                 The hostname to connect to (default: 'cloudbuild.googleapis.com').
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
    def create_build(
        self,
    ) -> Callable[[cloudbuild.CreateBuildRequest], Awaitable[operations_pb2.Operation]]:
        r"""Return a callable for the create build method over gRPC.

        Starts a build with the specified configuration.

        This method returns a long-running ``Operation``, which includes
        the build ID. Pass the build ID to ``GetBuild`` to determine the
        build status (such as ``SUCCESS`` or ``FAILURE``).

        Note: This method only creates builds in the "global" region
        when using the legacy resource path
        projects/{project_id}/builds. For all regions, use the regional
        resource path:
        ``projects/{project_id}/locations/{location}/builds``.

        Returns:
            Callable[[~.CreateBuildRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_build" not in self._stubs:
            self._stubs["create_build"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/CreateBuild",
                request_serializer=cloudbuild.CreateBuildRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_build"]

    @property
    def get_build(
        self,
    ) -> Callable[[cloudbuild.GetBuildRequest], Awaitable[cloudbuild.Build]]:
        r"""Return a callable for the get build method over gRPC.

        Returns information about a previously requested build.

        The ``Build`` that is returned includes its status (such as
        ``SUCCESS``, ``FAILURE``, or ``WORKING``), and timing
        information.

        Note: This method only gets builds in the "global" region when
        using the legacy resource path
        projects/{project_id}/builds/{id}. For all regions, use the
        regional resource path:
        ``projects/{project_id}/locations/{location}/builds/{id}``.

        Returns:
            Callable[[~.GetBuildRequest],
                    Awaitable[~.Build]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_build" not in self._stubs:
            self._stubs["get_build"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/GetBuild",
                request_serializer=cloudbuild.GetBuildRequest.serialize,
                response_deserializer=cloudbuild.Build.deserialize,
            )
        return self._stubs["get_build"]

    @property
    def list_builds(
        self,
    ) -> Callable[
        [cloudbuild.ListBuildsRequest], Awaitable[cloudbuild.ListBuildsResponse]
    ]:
        r"""Return a callable for the list builds method over gRPC.

        Lists previously requested builds.

        Previously requested builds may still be in-progress, or may
        have finished successfully or unsuccessfully.

        Note: This method only lists builds in the "global" region when
        using the legacy resource path projects/{project_id}/builds. For
        all regions, use the regional resource path:
        ``projects/{project_id}/locations/{location}/builds``.

        Returns:
            Callable[[~.ListBuildsRequest],
                    Awaitable[~.ListBuildsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_builds" not in self._stubs:
            self._stubs["list_builds"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/ListBuilds",
                request_serializer=cloudbuild.ListBuildsRequest.serialize,
                response_deserializer=cloudbuild.ListBuildsResponse.deserialize,
            )
        return self._stubs["list_builds"]

    @property
    def cancel_build(
        self,
    ) -> Callable[[cloudbuild.CancelBuildRequest], Awaitable[cloudbuild.Build]]:
        r"""Return a callable for the cancel build method over gRPC.

        Cancels a build in progress.

        Note: This method only cancels builds in the "global" region
        when using the legacy resource path
        projects/{project_id}/builds/{id}:cancel. For all regions, use
        the regional resource path:
        ``projects/{project_id}/locations/{location}/builds/{id}:cancel``.

        Returns:
            Callable[[~.CancelBuildRequest],
                    Awaitable[~.Build]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "cancel_build" not in self._stubs:
            self._stubs["cancel_build"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/CancelBuild",
                request_serializer=cloudbuild.CancelBuildRequest.serialize,
                response_deserializer=cloudbuild.Build.deserialize,
            )
        return self._stubs["cancel_build"]

    @property
    def retry_build(
        self,
    ) -> Callable[[cloudbuild.RetryBuildRequest], Awaitable[operations_pb2.Operation]]:
        r"""Return a callable for the retry build method over gRPC.

        Creates a new build based on the specified build.

        Note: This method only creates builds in the "global" region
        when using the legacy resource path
        projects/{project_id}/builds/{id}:retry. For all regions, use
        the regional resource path:
        ``projects/{project_id}/locations/{location}/builds/{id}:retry``.

        This method creates a new build using the original build
        request, which may or may not result in an identical build.

        For triggered builds:

        - Triggered builds resolve to a precise revision; therefore a
          retry of a triggered build will result in a build that uses
          the same revision.

        For non-triggered builds that specify ``RepoSource``:

        - If the original build built from the tip of a branch, the
          retried build will build from the tip of that branch, which
          may not be the same revision as the original build.
        - If the original build specified a commit sha or revision ID,
          the retried build will use the identical source.

        For builds that specify ``StorageSource``:

        - If the original build pulled source from Cloud Storage without
          specifying the generation of the object, the new build will
          use the current object, which may be different from the
          original build source.
        - If the original build pulled source from Cloud Storage and
          specified the generation of the object, the new build will
          attempt to use the same object, which may or may not be
          available depending on the bucket's lifecycle management
          settings.

        Returns:
            Callable[[~.RetryBuildRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "retry_build" not in self._stubs:
            self._stubs["retry_build"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/RetryBuild",
                request_serializer=cloudbuild.RetryBuildRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["retry_build"]

    @property
    def approve_build(
        self,
    ) -> Callable[
        [cloudbuild.ApproveBuildRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the approve build method over gRPC.

        Approves or rejects a pending build.

        If approved, the returned long-running operation (LRO) will be
        analogous to the LRO returned from a CreateBuild call.

        If rejected, the returned LRO will be immediately done.

        Note: This method only approves or rejects builds in the
        "global" region when using the legacy resource path
        projects/{project_id}/builds/{id}:approve. For all regions, use
        the regional resource path:
        ``projects/{project_id}/locations/{location}/builds/{id}:approve``.

        Returns:
            Callable[[~.ApproveBuildRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "approve_build" not in self._stubs:
            self._stubs["approve_build"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/ApproveBuild",
                request_serializer=cloudbuild.ApproveBuildRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["approve_build"]

    @property
    def create_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.CreateBuildTriggerRequest], Awaitable[cloudbuild.BuildTrigger]
    ]:
        r"""Return a callable for the create build trigger method over gRPC.

        Creates a new ``BuildTrigger``.

        Note: This method only creates triggers in the "global" region
        when using the legacy resource path
        projects/{project_id}/triggers. For all regions, use the
        regional resource path:
        ``projects/{project_id}/locations/{location}/triggers``.

        Returns:
            Callable[[~.CreateBuildTriggerRequest],
                    Awaitable[~.BuildTrigger]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_build_trigger" not in self._stubs:
            self._stubs["create_build_trigger"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/CreateBuildTrigger",
                request_serializer=cloudbuild.CreateBuildTriggerRequest.serialize,
                response_deserializer=cloudbuild.BuildTrigger.deserialize,
            )
        return self._stubs["create_build_trigger"]

    @property
    def get_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.GetBuildTriggerRequest], Awaitable[cloudbuild.BuildTrigger]
    ]:
        r"""Return a callable for the get build trigger method over gRPC.

        Returns information about a ``BuildTrigger``.

        Note: This method only gets triggers in the "global" region when
        using the legacy resource path
        projects/{project_id}/triggers/{trigger_id}. For all regions,
        use the regional resource path:
        ``projects/{project_id}/locations/{location}/triggers/{trigger_id}``.

        Returns:
            Callable[[~.GetBuildTriggerRequest],
                    Awaitable[~.BuildTrigger]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_build_trigger" not in self._stubs:
            self._stubs["get_build_trigger"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/GetBuildTrigger",
                request_serializer=cloudbuild.GetBuildTriggerRequest.serialize,
                response_deserializer=cloudbuild.BuildTrigger.deserialize,
            )
        return self._stubs["get_build_trigger"]

    @property
    def list_build_triggers(
        self,
    ) -> Callable[
        [cloudbuild.ListBuildTriggersRequest],
        Awaitable[cloudbuild.ListBuildTriggersResponse],
    ]:
        r"""Return a callable for the list build triggers method over gRPC.

        Lists existing ``BuildTrigger``\ s.

        Note: This method only lists triggers in the "global" region
        when using the legacy resource path
        projects/{project_id}/triggers. For all regions, use the
        regional resource path:
        ``projects/{project_id}/locations/{location}/triggers``.

        Returns:
            Callable[[~.ListBuildTriggersRequest],
                    Awaitable[~.ListBuildTriggersResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_build_triggers" not in self._stubs:
            self._stubs["list_build_triggers"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/ListBuildTriggers",
                request_serializer=cloudbuild.ListBuildTriggersRequest.serialize,
                response_deserializer=cloudbuild.ListBuildTriggersResponse.deserialize,
            )
        return self._stubs["list_build_triggers"]

    @property
    def delete_build_trigger(
        self,
    ) -> Callable[[cloudbuild.DeleteBuildTriggerRequest], Awaitable[empty_pb2.Empty]]:
        r"""Return a callable for the delete build trigger method over gRPC.

        Deletes a ``BuildTrigger`` by its project ID and trigger ID.

        Note: This method only deletes triggers in the "global" region
        when using the legacy resource path
        projects/{project_id}/triggers/{trigger_id}. For all regions,
        use the regional resource path:
        ``projects/{project_id}/locations/{location}/triggers/{trigger_id}``.

        Returns:
            Callable[[~.DeleteBuildTriggerRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_build_trigger" not in self._stubs:
            self._stubs["delete_build_trigger"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/DeleteBuildTrigger",
                request_serializer=cloudbuild.DeleteBuildTriggerRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["delete_build_trigger"]

    @property
    def update_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.UpdateBuildTriggerRequest], Awaitable[cloudbuild.BuildTrigger]
    ]:
        r"""Return a callable for the update build trigger method over gRPC.

        Updates a ``BuildTrigger`` by its project ID and trigger ID.

        Note: This method only updates triggers in the "global" region
        when using the legacy resource path
        projects/{project_id}/triggers/{trigger_id}. For all regions,
        use the regional resource path:
        ``projects/{project_id}/locations/{location}/triggers/{trigger_id}``.

        Returns:
            Callable[[~.UpdateBuildTriggerRequest],
                    Awaitable[~.BuildTrigger]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_build_trigger" not in self._stubs:
            self._stubs["update_build_trigger"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/UpdateBuildTrigger",
                request_serializer=cloudbuild.UpdateBuildTriggerRequest.serialize,
                response_deserializer=cloudbuild.BuildTrigger.deserialize,
            )
        return self._stubs["update_build_trigger"]

    @property
    def run_build_trigger(
        self,
    ) -> Callable[
        [cloudbuild.RunBuildTriggerRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the run build trigger method over gRPC.

        Runs a ``BuildTrigger`` at a particular source revision.

        To run a regional or global trigger, use the POST request that
        includes the location endpoint in the path (ex.
        v1/projects/{projectId}/locations/{region}/triggers/{triggerId}:run).
        The POST request that does not include the location endpoint in
        the path can only be used when running global triggers.

        Returns:
            Callable[[~.RunBuildTriggerRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "run_build_trigger" not in self._stubs:
            self._stubs["run_build_trigger"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/RunBuildTrigger",
                request_serializer=cloudbuild.RunBuildTriggerRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["run_build_trigger"]

    @property
    def receive_git_hub_dot_com_webhook(
        self,
    ) -> Callable[[cloudbuild.WebhookRequest], Awaitable[empty_pb2.Empty]]:
        r"""Return a callable for the receive git hub dot com
        webhook method over gRPC.

        ReceiveGitHubDotComWebhook is called when the API
        receives a github.com webhook.

        Returns:
            Callable[[~.WebhookRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "receive_git_hub_dot_com_webhook" not in self._stubs:
            self._stubs["receive_git_hub_dot_com_webhook"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/ReceiveGitHubDotComWebhook",
                    request_serializer=cloudbuild.WebhookRequest.serialize,
                    response_deserializer=empty_pb2.Empty.FromString,
                )
            )
        return self._stubs["receive_git_hub_dot_com_webhook"]

    @property
    def receive_regional_webhook(
        self,
    ) -> Callable[[cloudbuild.RegionalWebhookRequest], Awaitable[empty_pb2.Empty]]:
        r"""Return a callable for the receive regional webhook method over gRPC.

        ReceiveRegionalWebhook is called when the API
        receives a regional GitHub webhook.

        Returns:
            Callable[[~.RegionalWebhookRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "receive_regional_webhook" not in self._stubs:
            self._stubs["receive_regional_webhook"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/ReceiveRegionalWebhook",
                request_serializer=cloudbuild.RegionalWebhookRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["receive_regional_webhook"]

    @property
    def receive_webhook(
        self,
    ) -> Callable[[cloudbuild.WebhookRequest], Awaitable[empty_pb2.Empty]]:
        r"""Return a callable for the receive webhook method over gRPC.

        ReceiveWebhook is called when the API receives a
        GitHub webhook.

        Returns:
            Callable[[~.WebhookRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "receive_webhook" not in self._stubs:
            self._stubs["receive_webhook"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/ReceiveWebhook",
                request_serializer=cloudbuild.WebhookRequest.serialize,
                response_deserializer=empty_pb2.Empty.FromString,
            )
        return self._stubs["receive_webhook"]

    @property
    def receive_trigger_webhook(
        self,
    ) -> Callable[
        [cloudbuild.ReceiveTriggerWebhookRequest],
        Awaitable[cloudbuild.ReceiveTriggerWebhookResponse],
    ]:
        r"""Return a callable for the receive trigger webhook method over gRPC.

        ReceiveTriggerWebhook [Experimental] is called when the API
        receives a webhook request targeted at a specific trigger.

        Returns:
            Callable[[~.ReceiveTriggerWebhookRequest],
                    Awaitable[~.ReceiveTriggerWebhookResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "receive_trigger_webhook" not in self._stubs:
            self._stubs["receive_trigger_webhook"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/ReceiveTriggerWebhook",
                request_serializer=cloudbuild.ReceiveTriggerWebhookRequest.serialize,
                response_deserializer=cloudbuild.ReceiveTriggerWebhookResponse.deserialize,
            )
        return self._stubs["receive_trigger_webhook"]

    @property
    def create_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.CreateBitbucketServerConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create bitbucket server config method over gRPC.

        Creates a new ``BitbucketServerConfig``.

        This API is experimental.

        Returns:
            Callable[[~.CreateBitbucketServerConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_bitbucket_server_config" not in self._stubs:
            self._stubs["create_bitbucket_server_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/CreateBitbucketServerConfig",
                    request_serializer=cloudbuild.CreateBitbucketServerConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_bitbucket_server_config"]

    @property
    def update_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.UpdateBitbucketServerConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update bitbucket server config method over gRPC.

        Updates an existing ``BitbucketServerConfig``.

        This API is experimental.

        Returns:
            Callable[[~.UpdateBitbucketServerConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_bitbucket_server_config" not in self._stubs:
            self._stubs["update_bitbucket_server_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/UpdateBitbucketServerConfig",
                    request_serializer=cloudbuild.UpdateBitbucketServerConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_bitbucket_server_config"]

    @property
    def get_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.GetBitbucketServerConfigRequest],
        Awaitable[cloudbuild.BitbucketServerConfig],
    ]:
        r"""Return a callable for the get bitbucket server config method over gRPC.

        Retrieve a ``BitbucketServerConfig``.

        This API is experimental.

        Returns:
            Callable[[~.GetBitbucketServerConfigRequest],
                    Awaitable[~.BitbucketServerConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_bitbucket_server_config" not in self._stubs:
            self._stubs["get_bitbucket_server_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/GetBitbucketServerConfig",
                    request_serializer=cloudbuild.GetBitbucketServerConfigRequest.serialize,
                    response_deserializer=cloudbuild.BitbucketServerConfig.deserialize,
                )
            )
        return self._stubs["get_bitbucket_server_config"]

    @property
    def list_bitbucket_server_configs(
        self,
    ) -> Callable[
        [cloudbuild.ListBitbucketServerConfigsRequest],
        Awaitable[cloudbuild.ListBitbucketServerConfigsResponse],
    ]:
        r"""Return a callable for the list bitbucket server configs method over gRPC.

        List all ``BitbucketServerConfigs`` for a given project.

        This API is experimental.

        Returns:
            Callable[[~.ListBitbucketServerConfigsRequest],
                    Awaitable[~.ListBitbucketServerConfigsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_bitbucket_server_configs" not in self._stubs:
            self._stubs["list_bitbucket_server_configs"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/ListBitbucketServerConfigs",
                    request_serializer=cloudbuild.ListBitbucketServerConfigsRequest.serialize,
                    response_deserializer=cloudbuild.ListBitbucketServerConfigsResponse.deserialize,
                )
            )
        return self._stubs["list_bitbucket_server_configs"]

    @property
    def delete_bitbucket_server_config(
        self,
    ) -> Callable[
        [cloudbuild.DeleteBitbucketServerConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete bitbucket server config method over gRPC.

        Delete a ``BitbucketServerConfig``.

        This API is experimental.

        Returns:
            Callable[[~.DeleteBitbucketServerConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_bitbucket_server_config" not in self._stubs:
            self._stubs["delete_bitbucket_server_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/DeleteBitbucketServerConfig",
                    request_serializer=cloudbuild.DeleteBitbucketServerConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_bitbucket_server_config"]

    @property
    def list_bitbucket_server_repositories(
        self,
    ) -> Callable[
        [cloudbuild.ListBitbucketServerRepositoriesRequest],
        Awaitable[cloudbuild.ListBitbucketServerRepositoriesResponse],
    ]:
        r"""Return a callable for the list bitbucket server
        repositories method over gRPC.

        List all repositories for a given ``BitbucketServerConfig``.

        This API is experimental.

        Returns:
            Callable[[~.ListBitbucketServerRepositoriesRequest],
                    Awaitable[~.ListBitbucketServerRepositoriesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_bitbucket_server_repositories" not in self._stubs:
            self._stubs["list_bitbucket_server_repositories"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/ListBitbucketServerRepositories",
                    request_serializer=cloudbuild.ListBitbucketServerRepositoriesRequest.serialize,
                    response_deserializer=cloudbuild.ListBitbucketServerRepositoriesResponse.deserialize,
                )
            )
        return self._stubs["list_bitbucket_server_repositories"]

    @property
    def remove_bitbucket_server_connected_repository(
        self,
    ) -> Callable[
        [cloudbuild.RemoveBitbucketServerConnectedRepositoryRequest],
        Awaitable[empty_pb2.Empty],
    ]:
        r"""Return a callable for the remove bitbucket server
        connected repository method over gRPC.

        Remove a Bitbucket Server repository from a given
        BitbucketServerConfig's connected repositories.

        This API is experimental.

        Returns:
            Callable[[~.RemoveBitbucketServerConnectedRepositoryRequest],
                    Awaitable[~.Empty]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "remove_bitbucket_server_connected_repository" not in self._stubs:
            self._stubs["remove_bitbucket_server_connected_repository"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/RemoveBitbucketServerConnectedRepository",
                    request_serializer=cloudbuild.RemoveBitbucketServerConnectedRepositoryRequest.serialize,
                    response_deserializer=empty_pb2.Empty.FromString,
                )
            )
        return self._stubs["remove_bitbucket_server_connected_repository"]

    @property
    def batch_create_bitbucket_server_connected_repositories(
        self,
    ) -> Callable[
        [cloudbuild.BatchCreateBitbucketServerConnectedRepositoriesRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the batch create bitbucket server
        connected repositories method over gRPC.

        Batch connecting Bitbucket Server repositories to
        Cloud Build.

        Returns:
            Callable[[~.BatchCreateBitbucketServerConnectedRepositoriesRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "batch_create_bitbucket_server_connected_repositories" not in self._stubs:
            self._stubs["batch_create_bitbucket_server_connected_repositories"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/BatchCreateBitbucketServerConnectedRepositories",
                    request_serializer=cloudbuild.BatchCreateBitbucketServerConnectedRepositoriesRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["batch_create_bitbucket_server_connected_repositories"]

    @property
    def create_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.CreateGitHubEnterpriseConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create git hub enterprise
        config method over gRPC.

        Create an association between a GCP project and a
        GitHub Enterprise server.

        Returns:
            Callable[[~.CreateGitHubEnterpriseConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_git_hub_enterprise_config" not in self._stubs:
            self._stubs["create_git_hub_enterprise_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/CreateGitHubEnterpriseConfig",
                    request_serializer=cloudbuild.CreateGitHubEnterpriseConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_git_hub_enterprise_config"]

    @property
    def update_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.UpdateGitHubEnterpriseConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update git hub enterprise
        config method over gRPC.

        Update an association between a GCP project and a
        GitHub Enterprise server.

        Returns:
            Callable[[~.UpdateGitHubEnterpriseConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_git_hub_enterprise_config" not in self._stubs:
            self._stubs["update_git_hub_enterprise_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/UpdateGitHubEnterpriseConfig",
                    request_serializer=cloudbuild.UpdateGitHubEnterpriseConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_git_hub_enterprise_config"]

    @property
    def get_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.GetGitHubEnterpriseConfigRequest],
        Awaitable[cloudbuild.GitHubEnterpriseConfig],
    ]:
        r"""Return a callable for the get git hub enterprise config method over gRPC.

        Retrieve a GitHubEnterpriseConfig.

        Returns:
            Callable[[~.GetGitHubEnterpriseConfigRequest],
                    Awaitable[~.GitHubEnterpriseConfig]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_git_hub_enterprise_config" not in self._stubs:
            self._stubs["get_git_hub_enterprise_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/GetGitHubEnterpriseConfig",
                    request_serializer=cloudbuild.GetGitHubEnterpriseConfigRequest.serialize,
                    response_deserializer=cloudbuild.GitHubEnterpriseConfig.deserialize,
                )
            )
        return self._stubs["get_git_hub_enterprise_config"]

    @property
    def list_git_hub_enterprise_configs(
        self,
    ) -> Callable[
        [cloudbuild.ListGithubEnterpriseConfigsRequest],
        Awaitable[cloudbuild.ListGithubEnterpriseConfigsResponse],
    ]:
        r"""Return a callable for the list git hub enterprise
        configs method over gRPC.

        List all GitHubEnterpriseConfigs for a given project.

        Returns:
            Callable[[~.ListGithubEnterpriseConfigsRequest],
                    Awaitable[~.ListGithubEnterpriseConfigsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_git_hub_enterprise_configs" not in self._stubs:
            self._stubs["list_git_hub_enterprise_configs"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/ListGitHubEnterpriseConfigs",
                    request_serializer=cloudbuild.ListGithubEnterpriseConfigsRequest.serialize,
                    response_deserializer=cloudbuild.ListGithubEnterpriseConfigsResponse.deserialize,
                )
            )
        return self._stubs["list_git_hub_enterprise_configs"]

    @property
    def delete_git_hub_enterprise_config(
        self,
    ) -> Callable[
        [cloudbuild.DeleteGitHubEnterpriseConfigRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete git hub enterprise
        config method over gRPC.

        Delete an association between a GCP project and a
        GitHub Enterprise server.

        Returns:
            Callable[[~.DeleteGitHubEnterpriseConfigRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_git_hub_enterprise_config" not in self._stubs:
            self._stubs["delete_git_hub_enterprise_config"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/DeleteGitHubEnterpriseConfig",
                    request_serializer=cloudbuild.DeleteGitHubEnterpriseConfigRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_git_hub_enterprise_config"]

    @property
    def create_worker_pool(
        self,
    ) -> Callable[
        [cloudbuild.CreateWorkerPoolRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create worker pool method over gRPC.

        Creates a ``WorkerPool``.

        Returns:
            Callable[[~.CreateWorkerPoolRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_worker_pool" not in self._stubs:
            self._stubs["create_worker_pool"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/CreateWorkerPool",
                request_serializer=cloudbuild.CreateWorkerPoolRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_worker_pool"]

    @property
    def get_worker_pool(
        self,
    ) -> Callable[[cloudbuild.GetWorkerPoolRequest], Awaitable[cloudbuild.WorkerPool]]:
        r"""Return a callable for the get worker pool method over gRPC.

        Returns details of a ``WorkerPool``.

        Returns:
            Callable[[~.GetWorkerPoolRequest],
                    Awaitable[~.WorkerPool]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_worker_pool" not in self._stubs:
            self._stubs["get_worker_pool"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/GetWorkerPool",
                request_serializer=cloudbuild.GetWorkerPoolRequest.serialize,
                response_deserializer=cloudbuild.WorkerPool.deserialize,
            )
        return self._stubs["get_worker_pool"]

    @property
    def delete_worker_pool(
        self,
    ) -> Callable[
        [cloudbuild.DeleteWorkerPoolRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete worker pool method over gRPC.

        Deletes a ``WorkerPool``.

        Returns:
            Callable[[~.DeleteWorkerPoolRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_worker_pool" not in self._stubs:
            self._stubs["delete_worker_pool"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/DeleteWorkerPool",
                request_serializer=cloudbuild.DeleteWorkerPoolRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_worker_pool"]

    @property
    def update_worker_pool(
        self,
    ) -> Callable[
        [cloudbuild.UpdateWorkerPoolRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update worker pool method over gRPC.

        Updates a ``WorkerPool``.

        Returns:
            Callable[[~.UpdateWorkerPoolRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_worker_pool" not in self._stubs:
            self._stubs["update_worker_pool"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/UpdateWorkerPool",
                request_serializer=cloudbuild.UpdateWorkerPoolRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_worker_pool"]

    @property
    def list_worker_pools(
        self,
    ) -> Callable[
        [cloudbuild.ListWorkerPoolsRequest],
        Awaitable[cloudbuild.ListWorkerPoolsResponse],
    ]:
        r"""Return a callable for the list worker pools method over gRPC.

        Lists ``WorkerPool``\ s.

        Returns:
            Callable[[~.ListWorkerPoolsRequest],
                    Awaitable[~.ListWorkerPoolsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_worker_pools" not in self._stubs:
            self._stubs["list_worker_pools"] = self._logged_channel.unary_unary(
                "/google.devtools.cloudbuild.v1.CloudBuild/ListWorkerPools",
                request_serializer=cloudbuild.ListWorkerPoolsRequest.serialize,
                response_deserializer=cloudbuild.ListWorkerPoolsResponse.deserialize,
            )
        return self._stubs["list_worker_pools"]

    @property
    def get_default_service_account(
        self,
    ) -> Callable[
        [cloudbuild.GetDefaultServiceAccountRequest],
        Awaitable[cloudbuild.DefaultServiceAccount],
    ]:
        r"""Return a callable for the get default service account method over gRPC.

        Returns the ``DefaultServiceAccount`` used by the project.

        Returns:
            Callable[[~.GetDefaultServiceAccountRequest],
                    Awaitable[~.DefaultServiceAccount]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_default_service_account" not in self._stubs:
            self._stubs["get_default_service_account"] = (
                self._logged_channel.unary_unary(
                    "/google.devtools.cloudbuild.v1.CloudBuild/GetDefaultServiceAccount",
                    request_serializer=cloudbuild.GetDefaultServiceAccountRequest.serialize,
                    response_deserializer=cloudbuild.DefaultServiceAccount.deserialize,
                )
            )
        return self._stubs["get_default_service_account"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.create_build: self._wrap_async_method(
                self.create_build,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateBuild",
            ),
            self.get_build: self._wrap_async_method(
                self.get_build,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetBuild",
            ),
            self.list_builds: self._wrap_async_method(
                self.list_builds,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBuilds",
            ),
            self.cancel_build: self._wrap_async_method(
                self.cancel_build,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CancelBuild",
            ),
            self.retry_build: self._wrap_async_method(
                self.retry_build,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/RetryBuild",
            ),
            self.approve_build: self._wrap_async_method(
                self.approve_build,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ApproveBuild",
            ),
            self.create_build_trigger: self._wrap_async_method(
                self.create_build_trigger,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateBuildTrigger",
            ),
            self.get_build_trigger: self._wrap_async_method(
                self.get_build_trigger,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetBuildTrigger",
            ),
            self.list_build_triggers: self._wrap_async_method(
                self.list_build_triggers,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBuildTriggers",
            ),
            self.delete_build_trigger: self._wrap_async_method(
                self.delete_build_trigger,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteBuildTrigger",
            ),
            self.update_build_trigger: self._wrap_async_method(
                self.update_build_trigger,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateBuildTrigger",
            ),
            self.run_build_trigger: self._wrap_async_method(
                self.run_build_trigger,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/RunBuildTrigger",
            ),
            self.receive_git_hub_dot_com_webhook: self._wrap_async_method(
                self.receive_git_hub_dot_com_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveGitHubDotComWebhook",
            ),
            self.receive_regional_webhook: self._wrap_async_method(
                self.receive_regional_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveRegionalWebhook",
            ),
            self.receive_webhook: self._wrap_async_method(
                self.receive_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveWebhook",
            ),
            self.receive_trigger_webhook: self._wrap_async_method(
                self.receive_trigger_webhook,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ReceiveTriggerWebhook",
            ),
            self.create_bitbucket_server_config: self._wrap_async_method(
                self.create_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateBitbucketServerConfig",
            ),
            self.update_bitbucket_server_config: self._wrap_async_method(
                self.update_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateBitbucketServerConfig",
            ),
            self.get_bitbucket_server_config: self._wrap_async_method(
                self.get_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetBitbucketServerConfig",
            ),
            self.list_bitbucket_server_configs: self._wrap_async_method(
                self.list_bitbucket_server_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBitbucketServerConfigs",
            ),
            self.delete_bitbucket_server_config: self._wrap_async_method(
                self.delete_bitbucket_server_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteBitbucketServerConfig",
            ),
            self.list_bitbucket_server_repositories: self._wrap_async_method(
                self.list_bitbucket_server_repositories,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListBitbucketServerRepositories",
            ),
            self.remove_bitbucket_server_connected_repository: self._wrap_async_method(
                self.remove_bitbucket_server_connected_repository,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/RemoveBitbucketServerConnectedRepository",
            ),
            self.batch_create_bitbucket_server_connected_repositories: self._wrap_async_method(
                self.batch_create_bitbucket_server_connected_repositories,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/BatchCreateBitbucketServerConnectedRepositories",
            ),
            self.create_git_hub_enterprise_config: self._wrap_async_method(
                self.create_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateGitHubEnterpriseConfig",
            ),
            self.update_git_hub_enterprise_config: self._wrap_async_method(
                self.update_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateGitHubEnterpriseConfig",
            ),
            self.get_git_hub_enterprise_config: self._wrap_async_method(
                self.get_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetGitHubEnterpriseConfig",
            ),
            self.list_git_hub_enterprise_configs: self._wrap_async_method(
                self.list_git_hub_enterprise_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListGitHubEnterpriseConfigs",
            ),
            self.delete_git_hub_enterprise_config: self._wrap_async_method(
                self.delete_git_hub_enterprise_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteGitHubEnterpriseConfig",
            ),
            self.create_worker_pool: self._wrap_async_method(
                self.create_worker_pool,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/CreateWorkerPool",
            ),
            self.get_worker_pool: self._wrap_async_method(
                self.get_worker_pool,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetWorkerPool",
            ),
            self.delete_worker_pool: self._wrap_async_method(
                self.delete_worker_pool,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/DeleteWorkerPool",
            ),
            self.update_worker_pool: self._wrap_async_method(
                self.update_worker_pool,
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/UpdateWorkerPool",
            ),
            self.list_worker_pools: self._wrap_async_method(
                self.list_worker_pools,
                default_retry=retries.AsyncRetry(
                    initial=0.1,
                    maximum=60.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=600.0,
                ),
                default_timeout=600.0,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/ListWorkerPools",
            ),
            self.get_default_service_account: self._wrap_async_method(
                self.get_default_service_account,
                default_timeout=None,
                client_info=client_info,
                method_name="google.devtools.cloudbuild.v1.CloudBuild/GetDefaultServiceAccount",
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


__all__ = ("CloudBuildGrpcAsyncIOTransport",)
