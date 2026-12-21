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

from google.cloud.backupdr_v1beta._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.backupdr_v1beta._compat import (
    _observability,
    apply_async_channel_interceptors,
)
from google.cloud.backupdr_v1beta.types import (
    appliedautoprotectionpolicy,
    autoprotectionpolicy,
    autoprotectionpolicybinding,
    backupdr,
    backupplan,
    backupplanassociation,
    backupvault,
    bindingmatchingresource,
    datasourcereference,
    restore_template,
    restore_template_execution,
    restore_verification_plan,
    restore_verification_plan_association,
)
from google.cloud.backupdr_v1beta.types import restore_template as gcb_restore_template
from google.cloud.backupdr_v1beta.types import (
    restore_verification_plan as gcb_restore_verification_plan,
)
from google.cloud.backupdr_v1beta.types import (
    restore_verification_plan_association as gcb_restore_verification_plan_association,
)

from .base import DEFAULT_CLIENT_INFO, BackupDRTransport
from .grpc import BackupDRGrpcTransport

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
                    "serviceName": "google.cloud.backupdr.v1beta.BackupDR",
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
                    "serviceName": "google.cloud.backupdr.v1beta.BackupDR",
                    "rpcName": str(client_call_details.method),
                    "response": grpc_response,
                    "metadata": grpc_response["metadata"],
                },
            )
        return response


class BackupDRGrpcAsyncIOTransport(BackupDRTransport):
    """gRPC AsyncIO backend transport for BackupDR.

    The BackupDR Service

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
        host: str = "backupdr.googleapis.com",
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
        host: str = "backupdr.googleapis.com",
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
                 The hostname to connect to (default: 'backupdr.googleapis.com').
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
    def list_management_servers(
        self,
    ) -> Callable[
        [backupdr.ListManagementServersRequest],
        Awaitable[backupdr.ListManagementServersResponse],
    ]:
        r"""Return a callable for the list management servers method over gRPC.

        Lists ManagementServers in a given project and
        location.

        Returns:
            Callable[[~.ListManagementServersRequest],
                    Awaitable[~.ListManagementServersResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_management_servers" not in self._stubs:
            self._stubs["list_management_servers"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/ListManagementServers",
                request_serializer=backupdr.ListManagementServersRequest.serialize,
                response_deserializer=backupdr.ListManagementServersResponse.deserialize,
            )
        return self._stubs["list_management_servers"]

    @property
    def get_management_server(
        self,
    ) -> Callable[
        [backupdr.GetManagementServerRequest], Awaitable[backupdr.ManagementServer]
    ]:
        r"""Return a callable for the get management server method over gRPC.

        Gets details of a single ManagementServer.

        Returns:
            Callable[[~.GetManagementServerRequest],
                    Awaitable[~.ManagementServer]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_management_server" not in self._stubs:
            self._stubs["get_management_server"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetManagementServer",
                request_serializer=backupdr.GetManagementServerRequest.serialize,
                response_deserializer=backupdr.ManagementServer.deserialize,
            )
        return self._stubs["get_management_server"]

    @property
    def create_management_server(
        self,
    ) -> Callable[
        [backupdr.CreateManagementServerRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create management server method over gRPC.

        Creates a new ManagementServer in a given project and
        location.

        Returns:
            Callable[[~.CreateManagementServerRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_management_server" not in self._stubs:
            self._stubs["create_management_server"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/CreateManagementServer",
                request_serializer=backupdr.CreateManagementServerRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_management_server"]

    @property
    def delete_management_server(
        self,
    ) -> Callable[
        [backupdr.DeleteManagementServerRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete management server method over gRPC.

        Deletes a single ManagementServer.

        Returns:
            Callable[[~.DeleteManagementServerRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_management_server" not in self._stubs:
            self._stubs["delete_management_server"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/DeleteManagementServer",
                request_serializer=backupdr.DeleteManagementServerRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_management_server"]

    @property
    def create_restore_template(
        self,
    ) -> Callable[
        [gcb_restore_template.CreateRestoreTemplateRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create restore template method over gRPC.

        Creates a new RestoreTemplate in a given project and
        location.

        Returns:
            Callable[[~.CreateRestoreTemplateRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_restore_template" not in self._stubs:
            self._stubs["create_restore_template"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/CreateRestoreTemplate",
                request_serializer=gcb_restore_template.CreateRestoreTemplateRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_restore_template"]

    @property
    def get_restore_template(
        self,
    ) -> Callable[
        [restore_template.GetRestoreTemplateRequest],
        Awaitable[restore_template.RestoreTemplate],
    ]:
        r"""Return a callable for the get restore template method over gRPC.

        Gets details of a RestoreTemplate.

        Returns:
            Callable[[~.GetRestoreTemplateRequest],
                    Awaitable[~.RestoreTemplate]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_restore_template" not in self._stubs:
            self._stubs["get_restore_template"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetRestoreTemplate",
                request_serializer=restore_template.GetRestoreTemplateRequest.serialize,
                response_deserializer=restore_template.RestoreTemplate.deserialize,
            )
        return self._stubs["get_restore_template"]

    @property
    def list_restore_templates(
        self,
    ) -> Callable[
        [restore_template.ListRestoreTemplatesRequest],
        Awaitable[restore_template.ListRestoreTemplatesResponse],
    ]:
        r"""Return a callable for the list restore templates method over gRPC.

        Lists RestoreTemplates in a given project and
        location.

        Returns:
            Callable[[~.ListRestoreTemplatesRequest],
                    Awaitable[~.ListRestoreTemplatesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_restore_templates" not in self._stubs:
            self._stubs["list_restore_templates"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/ListRestoreTemplates",
                request_serializer=restore_template.ListRestoreTemplatesRequest.serialize,
                response_deserializer=restore_template.ListRestoreTemplatesResponse.deserialize,
            )
        return self._stubs["list_restore_templates"]

    @property
    def update_restore_template(
        self,
    ) -> Callable[
        [gcb_restore_template.UpdateRestoreTemplateRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update restore template method over gRPC.

        Updates the settings of a RestoreTemplate.

        Returns:
            Callable[[~.UpdateRestoreTemplateRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_restore_template" not in self._stubs:
            self._stubs["update_restore_template"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/UpdateRestoreTemplate",
                request_serializer=gcb_restore_template.UpdateRestoreTemplateRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_restore_template"]

    @property
    def delete_restore_template(
        self,
    ) -> Callable[
        [restore_template.DeleteRestoreTemplateRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete restore template method over gRPC.

        Deletes a RestoreTemplate.

        Returns:
            Callable[[~.DeleteRestoreTemplateRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_restore_template" not in self._stubs:
            self._stubs["delete_restore_template"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreTemplate",
                request_serializer=restore_template.DeleteRestoreTemplateRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_restore_template"]

    @property
    def run_restore_template(
        self,
    ) -> Callable[
        [restore_template.RunRestoreTemplateRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the run restore template method over gRPC.

        Runs a RestoreTemplate.

        Returns:
            Callable[[~.RunRestoreTemplateRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "run_restore_template" not in self._stubs:
            self._stubs["run_restore_template"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/RunRestoreTemplate",
                request_serializer=restore_template.RunRestoreTemplateRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["run_restore_template"]

    @property
    def get_restore_template_execution(
        self,
    ) -> Callable[
        [restore_template_execution.GetRestoreTemplateExecutionRequest],
        Awaitable[restore_template_execution.RestoreTemplateExecution],
    ]:
        r"""Return a callable for the get restore template execution method over gRPC.

        Gets details of a RestoreTemplateExecution.

        Returns:
            Callable[[~.GetRestoreTemplateExecutionRequest],
                    Awaitable[~.RestoreTemplateExecution]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_restore_template_execution" not in self._stubs:
            self._stubs["get_restore_template_execution"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/GetRestoreTemplateExecution",
                    request_serializer=restore_template_execution.GetRestoreTemplateExecutionRequest.serialize,
                    response_deserializer=restore_template_execution.RestoreTemplateExecution.deserialize,
                )
            )
        return self._stubs["get_restore_template_execution"]

    @property
    def list_restore_template_executions(
        self,
    ) -> Callable[
        [restore_template_execution.ListRestoreTemplateExecutionsRequest],
        Awaitable[restore_template_execution.ListRestoreTemplateExecutionsResponse],
    ]:
        r"""Return a callable for the list restore template
        executions method over gRPC.

        Lists RestoreTemplateExecutions in a given project,
        location and restore template.

        Returns:
            Callable[[~.ListRestoreTemplateExecutionsRequest],
                    Awaitable[~.ListRestoreTemplateExecutionsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_restore_template_executions" not in self._stubs:
            self._stubs["list_restore_template_executions"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListRestoreTemplateExecutions",
                    request_serializer=restore_template_execution.ListRestoreTemplateExecutionsRequest.serialize,
                    response_deserializer=restore_template_execution.ListRestoreTemplateExecutionsResponse.deserialize,
                )
            )
        return self._stubs["list_restore_template_executions"]

    @property
    def trigger_restore_cleanup(
        self,
    ) -> Callable[
        [restore_template_execution.TriggerRestoreCleanupRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the trigger restore cleanup method over gRPC.

        Triggers cleanup of restored resources created during
        execution.

        Returns:
            Callable[[~.TriggerRestoreCleanupRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "trigger_restore_cleanup" not in self._stubs:
            self._stubs["trigger_restore_cleanup"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/TriggerRestoreCleanup",
                request_serializer=restore_template_execution.TriggerRestoreCleanupRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["trigger_restore_cleanup"]

    @property
    def create_restore_verification_plan(
        self,
    ) -> Callable[
        [gcb_restore_verification_plan.CreateRestoreVerificationPlanRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create restore verification
        plan method over gRPC.

        Creates a new RestoreVerificationPlan in a given
        project and location.

        Returns:
            Callable[[~.CreateRestoreVerificationPlanRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_restore_verification_plan" not in self._stubs:
            self._stubs["create_restore_verification_plan"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/CreateRestoreVerificationPlan",
                    request_serializer=gcb_restore_verification_plan.CreateRestoreVerificationPlanRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_restore_verification_plan"]

    @property
    def create_restore_verification_plan_association(
        self,
    ) -> Callable[
        [
            gcb_restore_verification_plan_association.CreateRestoreVerificationPlanAssociationRequest
        ],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create restore verification
        plan association method over gRPC.

        Creates a new RestoreVerificationPlanAssociation in a
        given RestoreVerificationPlan.

        Returns:
            Callable[[~.CreateRestoreVerificationPlanAssociationRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_restore_verification_plan_association" not in self._stubs:
            self._stubs["create_restore_verification_plan_association"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/CreateRestoreVerificationPlanAssociation",
                    request_serializer=gcb_restore_verification_plan_association.CreateRestoreVerificationPlanAssociationRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_restore_verification_plan_association"]

    @property
    def get_restore_verification_plan_association(
        self,
    ) -> Callable[
        [
            restore_verification_plan_association.GetRestoreVerificationPlanAssociationRequest
        ],
        Awaitable[
            restore_verification_plan_association.RestoreVerificationPlanAssociation
        ],
    ]:
        r"""Return a callable for the get restore verification plan
        association method over gRPC.

        Gets details of a single
        RestoreVerificationPlanAssociation in a given
        RestoreVerificationPlan.

        Returns:
            Callable[[~.GetRestoreVerificationPlanAssociationRequest],
                    Awaitable[~.RestoreVerificationPlanAssociation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_restore_verification_plan_association" not in self._stubs:
            self._stubs["get_restore_verification_plan_association"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/GetRestoreVerificationPlanAssociation",
                    request_serializer=restore_verification_plan_association.GetRestoreVerificationPlanAssociationRequest.serialize,
                    response_deserializer=restore_verification_plan_association.RestoreVerificationPlanAssociation.deserialize,
                )
            )
        return self._stubs["get_restore_verification_plan_association"]

    @property
    def list_restore_verification_plan_associations(
        self,
    ) -> Callable[
        [
            restore_verification_plan_association.ListRestoreVerificationPlanAssociationsRequest
        ],
        Awaitable[
            restore_verification_plan_association.ListRestoreVerificationPlanAssociationsResponse
        ],
    ]:
        r"""Return a callable for the list restore verification plan
        associations method over gRPC.

        Lists RestoreVerificationPlanAssociations in a given
        RestoreVerificationPlan.

        Returns:
            Callable[[~.ListRestoreVerificationPlanAssociationsRequest],
                    Awaitable[~.ListRestoreVerificationPlanAssociationsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_restore_verification_plan_associations" not in self._stubs:
            self._stubs["list_restore_verification_plan_associations"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListRestoreVerificationPlanAssociations",
                    request_serializer=restore_verification_plan_association.ListRestoreVerificationPlanAssociationsRequest.serialize,
                    response_deserializer=restore_verification_plan_association.ListRestoreVerificationPlanAssociationsResponse.deserialize,
                )
            )
        return self._stubs["list_restore_verification_plan_associations"]

    @property
    def delete_restore_verification_plan_association(
        self,
    ) -> Callable[
        [
            restore_verification_plan_association.DeleteRestoreVerificationPlanAssociationRequest
        ],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete restore verification
        plan association method over gRPC.

        Deletes a single RestoreVerificationPlanAssociation
        in a given RestoreVerificationPlan.

        Returns:
            Callable[[~.DeleteRestoreVerificationPlanAssociationRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_restore_verification_plan_association" not in self._stubs:
            self._stubs["delete_restore_verification_plan_association"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreVerificationPlanAssociation",
                    request_serializer=restore_verification_plan_association.DeleteRestoreVerificationPlanAssociationRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_restore_verification_plan_association"]

    @property
    def trigger_restore_verification(
        self,
    ) -> Callable[
        [restore_verification_plan_association.TriggerRestoreVerificationRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the trigger restore verification method over gRPC.

        Triggers a new Restore Verification for the
        association in a given RestoreVerificationPlan.

        Returns:
            Callable[[~.TriggerRestoreVerificationRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "trigger_restore_verification" not in self._stubs:
            self._stubs["trigger_restore_verification"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/TriggerRestoreVerification",
                    request_serializer=restore_verification_plan_association.TriggerRestoreVerificationRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["trigger_restore_verification"]

    @property
    def get_restore_verification_plan(
        self,
    ) -> Callable[
        [restore_verification_plan.GetRestoreVerificationPlanRequest],
        Awaitable[restore_verification_plan.RestoreVerificationPlan],
    ]:
        r"""Return a callable for the get restore verification plan method over gRPC.

        Gets details of a single RestoreVerificationPlan.
        Returns the requested RestoreVerificationPlan.

        Returns:
            Callable[[~.GetRestoreVerificationPlanRequest],
                    Awaitable[~.RestoreVerificationPlan]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_restore_verification_plan" not in self._stubs:
            self._stubs["get_restore_verification_plan"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/GetRestoreVerificationPlan",
                    request_serializer=restore_verification_plan.GetRestoreVerificationPlanRequest.serialize,
                    response_deserializer=restore_verification_plan.RestoreVerificationPlan.deserialize,
                )
            )
        return self._stubs["get_restore_verification_plan"]

    @property
    def list_restore_verification_plans(
        self,
    ) -> Callable[
        [restore_verification_plan.ListRestoreVerificationPlansRequest],
        Awaitable[restore_verification_plan.ListRestoreVerificationPlansResponse],
    ]:
        r"""Return a callable for the list restore verification
        plans method over gRPC.

        Lists RestoreVerificationPlans in a given project and
        location.

        Returns:
            Callable[[~.ListRestoreVerificationPlansRequest],
                    Awaitable[~.ListRestoreVerificationPlansResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_restore_verification_plans" not in self._stubs:
            self._stubs["list_restore_verification_plans"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListRestoreVerificationPlans",
                    request_serializer=restore_verification_plan.ListRestoreVerificationPlansRequest.serialize,
                    response_deserializer=restore_verification_plan.ListRestoreVerificationPlansResponse.deserialize,
                )
            )
        return self._stubs["list_restore_verification_plans"]

    @property
    def delete_restore_verification_plan(
        self,
    ) -> Callable[
        [restore_verification_plan.DeleteRestoreVerificationPlanRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete restore verification
        plan method over gRPC.

        Deletes a single RestoreVerificationPlan. If the ``force`` flag
        is set to ``true``, any RestoreVerificationPlanAssociations
        linked to this RestoreVerificationPlan will also be deleted.

        Returns:
            Callable[[~.DeleteRestoreVerificationPlanRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_restore_verification_plan" not in self._stubs:
            self._stubs["delete_restore_verification_plan"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreVerificationPlan",
                    request_serializer=restore_verification_plan.DeleteRestoreVerificationPlanRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_restore_verification_plan"]

    @property
    def create_backup_vault(
        self,
    ) -> Callable[
        [backupvault.CreateBackupVaultRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create backup vault method over gRPC.

        Creates a new BackupVault in a given project and
        location.

        Returns:
            Callable[[~.CreateBackupVaultRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_backup_vault" not in self._stubs:
            self._stubs["create_backup_vault"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/CreateBackupVault",
                request_serializer=backupvault.CreateBackupVaultRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_backup_vault"]

    @property
    def list_backup_vaults(
        self,
    ) -> Callable[
        [backupvault.ListBackupVaultsRequest],
        Awaitable[backupvault.ListBackupVaultsResponse],
    ]:
        r"""Return a callable for the list backup vaults method over gRPC.

        Lists BackupVaults in a given project and location.

        Returns:
            Callable[[~.ListBackupVaultsRequest],
                    Awaitable[~.ListBackupVaultsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_backup_vaults" not in self._stubs:
            self._stubs["list_backup_vaults"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/ListBackupVaults",
                request_serializer=backupvault.ListBackupVaultsRequest.serialize,
                response_deserializer=backupvault.ListBackupVaultsResponse.deserialize,
            )
        return self._stubs["list_backup_vaults"]

    @property
    def fetch_usable_backup_vaults(
        self,
    ) -> Callable[
        [backupvault.FetchUsableBackupVaultsRequest],
        Awaitable[backupvault.FetchUsableBackupVaultsResponse],
    ]:
        r"""Return a callable for the fetch usable backup vaults method over gRPC.

        FetchUsableBackupVaults lists usable BackupVaults in
        a given project and location. Usable BackupVault are the
        ones that user has backupdr.backupVaults.get permission.

        Returns:
            Callable[[~.FetchUsableBackupVaultsRequest],
                    Awaitable[~.FetchUsableBackupVaultsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "fetch_usable_backup_vaults" not in self._stubs:
            self._stubs["fetch_usable_backup_vaults"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/FetchUsableBackupVaults",
                    request_serializer=backupvault.FetchUsableBackupVaultsRequest.serialize,
                    response_deserializer=backupvault.FetchUsableBackupVaultsResponse.deserialize,
                )
            )
        return self._stubs["fetch_usable_backup_vaults"]

    @property
    def get_backup_vault(
        self,
    ) -> Callable[
        [backupvault.GetBackupVaultRequest], Awaitable[backupvault.BackupVault]
    ]:
        r"""Return a callable for the get backup vault method over gRPC.

        Gets details of a BackupVault.

        Returns:
            Callable[[~.GetBackupVaultRequest],
                    Awaitable[~.BackupVault]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_backup_vault" not in self._stubs:
            self._stubs["get_backup_vault"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetBackupVault",
                request_serializer=backupvault.GetBackupVaultRequest.serialize,
                response_deserializer=backupvault.BackupVault.deserialize,
            )
        return self._stubs["get_backup_vault"]

    @property
    def update_backup_vault(
        self,
    ) -> Callable[
        [backupvault.UpdateBackupVaultRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update backup vault method over gRPC.

        Updates the settings of a BackupVault.

        Returns:
            Callable[[~.UpdateBackupVaultRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_backup_vault" not in self._stubs:
            self._stubs["update_backup_vault"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/UpdateBackupVault",
                request_serializer=backupvault.UpdateBackupVaultRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_backup_vault"]

    @property
    def delete_backup_vault(
        self,
    ) -> Callable[
        [backupvault.DeleteBackupVaultRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete backup vault method over gRPC.

        Deletes a BackupVault.

        Returns:
            Callable[[~.DeleteBackupVaultRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_backup_vault" not in self._stubs:
            self._stubs["delete_backup_vault"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/DeleteBackupVault",
                request_serializer=backupvault.DeleteBackupVaultRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_backup_vault"]

    @property
    def list_data_sources(
        self,
    ) -> Callable[
        [backupvault.ListDataSourcesRequest],
        Awaitable[backupvault.ListDataSourcesResponse],
    ]:
        r"""Return a callable for the list data sources method over gRPC.

        Lists DataSources in a given project and location.

        Returns:
            Callable[[~.ListDataSourcesRequest],
                    Awaitable[~.ListDataSourcesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_data_sources" not in self._stubs:
            self._stubs["list_data_sources"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/ListDataSources",
                request_serializer=backupvault.ListDataSourcesRequest.serialize,
                response_deserializer=backupvault.ListDataSourcesResponse.deserialize,
            )
        return self._stubs["list_data_sources"]

    @property
    def get_data_source(
        self,
    ) -> Callable[
        [backupvault.GetDataSourceRequest], Awaitable[backupvault.DataSource]
    ]:
        r"""Return a callable for the get data source method over gRPC.

        Gets details of a DataSource.

        Returns:
            Callable[[~.GetDataSourceRequest],
                    Awaitable[~.DataSource]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_data_source" not in self._stubs:
            self._stubs["get_data_source"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetDataSource",
                request_serializer=backupvault.GetDataSourceRequest.serialize,
                response_deserializer=backupvault.DataSource.deserialize,
            )
        return self._stubs["get_data_source"]

    @property
    def update_data_source(
        self,
    ) -> Callable[
        [backupvault.UpdateDataSourceRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update data source method over gRPC.

        Updates the settings of a DataSource.

        Returns:
            Callable[[~.UpdateDataSourceRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_data_source" not in self._stubs:
            self._stubs["update_data_source"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/UpdateDataSource",
                request_serializer=backupvault.UpdateDataSourceRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_data_source"]

    @property
    def list_backups(
        self,
    ) -> Callable[
        [backupvault.ListBackupsRequest], Awaitable[backupvault.ListBackupsResponse]
    ]:
        r"""Return a callable for the list backups method over gRPC.

        Lists Backups in a given project and location.

        Returns:
            Callable[[~.ListBackupsRequest],
                    Awaitable[~.ListBackupsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_backups" not in self._stubs:
            self._stubs["list_backups"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/ListBackups",
                request_serializer=backupvault.ListBackupsRequest.serialize,
                response_deserializer=backupvault.ListBackupsResponse.deserialize,
            )
        return self._stubs["list_backups"]

    @property
    def fetch_backups_for_resource_type(
        self,
    ) -> Callable[
        [backupvault.FetchBackupsForResourceTypeRequest],
        Awaitable[backupvault.FetchBackupsForResourceTypeResponse],
    ]:
        r"""Return a callable for the fetch backups for resource
        type method over gRPC.

        Fetch Backups for a given resource type.

        Returns:
            Callable[[~.FetchBackupsForResourceTypeRequest],
                    Awaitable[~.FetchBackupsForResourceTypeResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "fetch_backups_for_resource_type" not in self._stubs:
            self._stubs["fetch_backups_for_resource_type"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/FetchBackupsForResourceType",
                    request_serializer=backupvault.FetchBackupsForResourceTypeRequest.serialize,
                    response_deserializer=backupvault.FetchBackupsForResourceTypeResponse.deserialize,
                )
            )
        return self._stubs["fetch_backups_for_resource_type"]

    @property
    def get_backup(
        self,
    ) -> Callable[[backupvault.GetBackupRequest], Awaitable[backupvault.Backup]]:
        r"""Return a callable for the get backup method over gRPC.

        Gets details of a Backup.

        Returns:
            Callable[[~.GetBackupRequest],
                    Awaitable[~.Backup]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_backup" not in self._stubs:
            self._stubs["get_backup"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetBackup",
                request_serializer=backupvault.GetBackupRequest.serialize,
                response_deserializer=backupvault.Backup.deserialize,
            )
        return self._stubs["get_backup"]

    @property
    def update_backup(
        self,
    ) -> Callable[
        [backupvault.UpdateBackupRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update backup method over gRPC.

        Updates the settings of a Backup.

        Returns:
            Callable[[~.UpdateBackupRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_backup" not in self._stubs:
            self._stubs["update_backup"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/UpdateBackup",
                request_serializer=backupvault.UpdateBackupRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_backup"]

    @property
    def delete_backup(
        self,
    ) -> Callable[
        [backupvault.DeleteBackupRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete backup method over gRPC.

        Deletes a Backup.

        Returns:
            Callable[[~.DeleteBackupRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_backup" not in self._stubs:
            self._stubs["delete_backup"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/DeleteBackup",
                request_serializer=backupvault.DeleteBackupRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_backup"]

    @property
    def restore_backup(
        self,
    ) -> Callable[
        [backupvault.RestoreBackupRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the restore backup method over gRPC.

        Restore from a Backup

        Returns:
            Callable[[~.RestoreBackupRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "restore_backup" not in self._stubs:
            self._stubs["restore_backup"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/RestoreBackup",
                request_serializer=backupvault.RestoreBackupRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["restore_backup"]

    @property
    def create_backup_plan(
        self,
    ) -> Callable[
        [backupplan.CreateBackupPlanRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the create backup plan method over gRPC.

        Create a BackupPlan

        Returns:
            Callable[[~.CreateBackupPlanRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_backup_plan" not in self._stubs:
            self._stubs["create_backup_plan"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/CreateBackupPlan",
                request_serializer=backupplan.CreateBackupPlanRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["create_backup_plan"]

    @property
    def update_backup_plan(
        self,
    ) -> Callable[
        [backupplan.UpdateBackupPlanRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the update backup plan method over gRPC.

        Update a BackupPlan.

        Returns:
            Callable[[~.UpdateBackupPlanRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_backup_plan" not in self._stubs:
            self._stubs["update_backup_plan"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/UpdateBackupPlan",
                request_serializer=backupplan.UpdateBackupPlanRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["update_backup_plan"]

    @property
    def get_backup_plan(
        self,
    ) -> Callable[[backupplan.GetBackupPlanRequest], Awaitable[backupplan.BackupPlan]]:
        r"""Return a callable for the get backup plan method over gRPC.

        Gets details of a single BackupPlan.

        Returns:
            Callable[[~.GetBackupPlanRequest],
                    Awaitable[~.BackupPlan]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_backup_plan" not in self._stubs:
            self._stubs["get_backup_plan"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetBackupPlan",
                request_serializer=backupplan.GetBackupPlanRequest.serialize,
                response_deserializer=backupplan.BackupPlan.deserialize,
            )
        return self._stubs["get_backup_plan"]

    @property
    def list_backup_plans(
        self,
    ) -> Callable[
        [backupplan.ListBackupPlansRequest],
        Awaitable[backupplan.ListBackupPlansResponse],
    ]:
        r"""Return a callable for the list backup plans method over gRPC.

        Lists BackupPlans in a given project and location.

        Returns:
            Callable[[~.ListBackupPlansRequest],
                    Awaitable[~.ListBackupPlansResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_backup_plans" not in self._stubs:
            self._stubs["list_backup_plans"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/ListBackupPlans",
                request_serializer=backupplan.ListBackupPlansRequest.serialize,
                response_deserializer=backupplan.ListBackupPlansResponse.deserialize,
            )
        return self._stubs["list_backup_plans"]

    @property
    def delete_backup_plan(
        self,
    ) -> Callable[
        [backupplan.DeleteBackupPlanRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the delete backup plan method over gRPC.

        Deletes a single BackupPlan.

        Returns:
            Callable[[~.DeleteBackupPlanRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_backup_plan" not in self._stubs:
            self._stubs["delete_backup_plan"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/DeleteBackupPlan",
                request_serializer=backupplan.DeleteBackupPlanRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["delete_backup_plan"]

    @property
    def get_backup_plan_revision(
        self,
    ) -> Callable[
        [backupplan.GetBackupPlanRevisionRequest],
        Awaitable[backupplan.BackupPlanRevision],
    ]:
        r"""Return a callable for the get backup plan revision method over gRPC.

        Gets details of a single BackupPlanRevision.

        Returns:
            Callable[[~.GetBackupPlanRevisionRequest],
                    Awaitable[~.BackupPlanRevision]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_backup_plan_revision" not in self._stubs:
            self._stubs["get_backup_plan_revision"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetBackupPlanRevision",
                request_serializer=backupplan.GetBackupPlanRevisionRequest.serialize,
                response_deserializer=backupplan.BackupPlanRevision.deserialize,
            )
        return self._stubs["get_backup_plan_revision"]

    @property
    def list_backup_plan_revisions(
        self,
    ) -> Callable[
        [backupplan.ListBackupPlanRevisionsRequest],
        Awaitable[backupplan.ListBackupPlanRevisionsResponse],
    ]:
        r"""Return a callable for the list backup plan revisions method over gRPC.

        Lists BackupPlanRevisions in a given project and
        location.

        Returns:
            Callable[[~.ListBackupPlanRevisionsRequest],
                    Awaitable[~.ListBackupPlanRevisionsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_backup_plan_revisions" not in self._stubs:
            self._stubs["list_backup_plan_revisions"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListBackupPlanRevisions",
                    request_serializer=backupplan.ListBackupPlanRevisionsRequest.serialize,
                    response_deserializer=backupplan.ListBackupPlanRevisionsResponse.deserialize,
                )
            )
        return self._stubs["list_backup_plan_revisions"]

    @property
    def create_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.CreateBackupPlanAssociationRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create backup plan association method over gRPC.

        Create a BackupPlanAssociation

        Returns:
            Callable[[~.CreateBackupPlanAssociationRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_backup_plan_association" not in self._stubs:
            self._stubs["create_backup_plan_association"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/CreateBackupPlanAssociation",
                    request_serializer=backupplanassociation.CreateBackupPlanAssociationRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_backup_plan_association"]

    @property
    def update_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.UpdateBackupPlanAssociationRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update backup plan association method over gRPC.

        Update a BackupPlanAssociation.

        Returns:
            Callable[[~.UpdateBackupPlanAssociationRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_backup_plan_association" not in self._stubs:
            self._stubs["update_backup_plan_association"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/UpdateBackupPlanAssociation",
                    request_serializer=backupplanassociation.UpdateBackupPlanAssociationRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_backup_plan_association"]

    @property
    def get_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.GetBackupPlanAssociationRequest],
        Awaitable[backupplanassociation.BackupPlanAssociation],
    ]:
        r"""Return a callable for the get backup plan association method over gRPC.

        Gets details of a single BackupPlanAssociation.

        Returns:
            Callable[[~.GetBackupPlanAssociationRequest],
                    Awaitable[~.BackupPlanAssociation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_backup_plan_association" not in self._stubs:
            self._stubs["get_backup_plan_association"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/GetBackupPlanAssociation",
                    request_serializer=backupplanassociation.GetBackupPlanAssociationRequest.serialize,
                    response_deserializer=backupplanassociation.BackupPlanAssociation.deserialize,
                )
            )
        return self._stubs["get_backup_plan_association"]

    @property
    def list_backup_plan_associations(
        self,
    ) -> Callable[
        [backupplanassociation.ListBackupPlanAssociationsRequest],
        Awaitable[backupplanassociation.ListBackupPlanAssociationsResponse],
    ]:
        r"""Return a callable for the list backup plan associations method over gRPC.

        Lists BackupPlanAssociations in a given project and
        location.

        Returns:
            Callable[[~.ListBackupPlanAssociationsRequest],
                    Awaitable[~.ListBackupPlanAssociationsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_backup_plan_associations" not in self._stubs:
            self._stubs["list_backup_plan_associations"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListBackupPlanAssociations",
                    request_serializer=backupplanassociation.ListBackupPlanAssociationsRequest.serialize,
                    response_deserializer=backupplanassociation.ListBackupPlanAssociationsResponse.deserialize,
                )
            )
        return self._stubs["list_backup_plan_associations"]

    @property
    def fetch_backup_plan_associations_for_resource_type(
        self,
    ) -> Callable[
        [backupplanassociation.FetchBackupPlanAssociationsForResourceTypeRequest],
        Awaitable[
            backupplanassociation.FetchBackupPlanAssociationsForResourceTypeResponse
        ],
    ]:
        r"""Return a callable for the fetch backup plan associations
        for resource type method over gRPC.

        List BackupPlanAssociations for a given resource
        type.

        Returns:
            Callable[[~.FetchBackupPlanAssociationsForResourceTypeRequest],
                    Awaitable[~.FetchBackupPlanAssociationsForResourceTypeResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "fetch_backup_plan_associations_for_resource_type" not in self._stubs:
            self._stubs["fetch_backup_plan_associations_for_resource_type"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/FetchBackupPlanAssociationsForResourceType",
                    request_serializer=backupplanassociation.FetchBackupPlanAssociationsForResourceTypeRequest.serialize,
                    response_deserializer=backupplanassociation.FetchBackupPlanAssociationsForResourceTypeResponse.deserialize,
                )
            )
        return self._stubs["fetch_backup_plan_associations_for_resource_type"]

    @property
    def delete_backup_plan_association(
        self,
    ) -> Callable[
        [backupplanassociation.DeleteBackupPlanAssociationRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete backup plan association method over gRPC.

        Deletes a single BackupPlanAssociation.

        Returns:
            Callable[[~.DeleteBackupPlanAssociationRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_backup_plan_association" not in self._stubs:
            self._stubs["delete_backup_plan_association"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/DeleteBackupPlanAssociation",
                    request_serializer=backupplanassociation.DeleteBackupPlanAssociationRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_backup_plan_association"]

    @property
    def trigger_backup(
        self,
    ) -> Callable[
        [backupplanassociation.TriggerBackupRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the trigger backup method over gRPC.

        Triggers a new Backup.

        Returns:
            Callable[[~.TriggerBackupRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "trigger_backup" not in self._stubs:
            self._stubs["trigger_backup"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/TriggerBackup",
                request_serializer=backupplanassociation.TriggerBackupRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["trigger_backup"]

    @property
    def get_data_source_reference(
        self,
    ) -> Callable[
        [datasourcereference.GetDataSourceReferenceRequest],
        Awaitable[datasourcereference.DataSourceReference],
    ]:
        r"""Return a callable for the get data source reference method over gRPC.

        Gets details of a single DataSourceReference.

        Returns:
            Callable[[~.GetDataSourceReferenceRequest],
                    Awaitable[~.DataSourceReference]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_data_source_reference" not in self._stubs:
            self._stubs["get_data_source_reference"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/GetDataSourceReference",
                request_serializer=datasourcereference.GetDataSourceReferenceRequest.serialize,
                response_deserializer=datasourcereference.DataSourceReference.deserialize,
            )
        return self._stubs["get_data_source_reference"]

    @property
    def list_data_source_references(
        self,
    ) -> Callable[
        [datasourcereference.ListDataSourceReferencesRequest],
        Awaitable[datasourcereference.ListDataSourceReferencesResponse],
    ]:
        r"""Return a callable for the list data source references method over gRPC.

        Lists DataSourceReferences for a given project and
        location.

        Returns:
            Callable[[~.ListDataSourceReferencesRequest],
                    Awaitable[~.ListDataSourceReferencesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_data_source_references" not in self._stubs:
            self._stubs["list_data_source_references"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListDataSourceReferences",
                    request_serializer=datasourcereference.ListDataSourceReferencesRequest.serialize,
                    response_deserializer=datasourcereference.ListDataSourceReferencesResponse.deserialize,
                )
            )
        return self._stubs["list_data_source_references"]

    @property
    def fetch_data_source_references_for_resource_type(
        self,
    ) -> Callable[
        [datasourcereference.FetchDataSourceReferencesForResourceTypeRequest],
        Awaitable[datasourcereference.FetchDataSourceReferencesForResourceTypeResponse],
    ]:
        r"""Return a callable for the fetch data source references
        for resource type method over gRPC.

        Fetch DataSourceReferences for a given project,
        location and resource type.

        Returns:
            Callable[[~.FetchDataSourceReferencesForResourceTypeRequest],
                    Awaitable[~.FetchDataSourceReferencesForResourceTypeResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "fetch_data_source_references_for_resource_type" not in self._stubs:
            self._stubs["fetch_data_source_references_for_resource_type"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/FetchDataSourceReferencesForResourceType",
                    request_serializer=datasourcereference.FetchDataSourceReferencesForResourceTypeRequest.serialize,
                    response_deserializer=datasourcereference.FetchDataSourceReferencesForResourceTypeResponse.deserialize,
                )
            )
        return self._stubs["fetch_data_source_references_for_resource_type"]

    @property
    def initialize_service(
        self,
    ) -> Callable[
        [backupdr.InitializeServiceRequest], Awaitable[operations_pb2.Operation]
    ]:
        r"""Return a callable for the initialize service method over gRPC.

        Initializes the service related config for a project.

        Returns:
            Callable[[~.InitializeServiceRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "initialize_service" not in self._stubs:
            self._stubs["initialize_service"] = self._logged_channel.unary_unary(
                "/google.cloud.backupdr.v1beta.BackupDR/InitializeService",
                request_serializer=backupdr.InitializeServiceRequest.serialize,
                response_deserializer=operations_pb2.Operation.FromString,
            )
        return self._stubs["initialize_service"]

    @property
    def create_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.CreateAutoProtectionPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create auto protection policy method over gRPC.

        Creates a new AutoProtectionPolicy in a given project
        and location.

        Returns:
            Callable[[~.CreateAutoProtectionPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_auto_protection_policy" not in self._stubs:
            self._stubs["create_auto_protection_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/CreateAutoProtectionPolicy",
                    request_serializer=autoprotectionpolicy.CreateAutoProtectionPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_auto_protection_policy"]

    @property
    def list_auto_protection_policies(
        self,
    ) -> Callable[
        [autoprotectionpolicy.ListAutoProtectionPoliciesRequest],
        Awaitable[autoprotectionpolicy.ListAutoProtectionPoliciesResponse],
    ]:
        r"""Return a callable for the list auto protection policies method over gRPC.

        Lists AutoProtectionPolicies for a given project and
        location.

        Returns:
            Callable[[~.ListAutoProtectionPoliciesRequest],
                    Awaitable[~.ListAutoProtectionPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_auto_protection_policies" not in self._stubs:
            self._stubs["list_auto_protection_policies"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListAutoProtectionPolicies",
                    request_serializer=autoprotectionpolicy.ListAutoProtectionPoliciesRequest.serialize,
                    response_deserializer=autoprotectionpolicy.ListAutoProtectionPoliciesResponse.deserialize,
                )
            )
        return self._stubs["list_auto_protection_policies"]

    @property
    def get_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.GetAutoProtectionPolicyRequest],
        Awaitable[autoprotectionpolicy.AutoProtectionPolicy],
    ]:
        r"""Return a callable for the get auto protection policy method over gRPC.

        Gets details of a single AutoProtectionPolicy.

        Returns:
            Callable[[~.GetAutoProtectionPolicyRequest],
                    Awaitable[~.AutoProtectionPolicy]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_auto_protection_policy" not in self._stubs:
            self._stubs["get_auto_protection_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/GetAutoProtectionPolicy",
                    request_serializer=autoprotectionpolicy.GetAutoProtectionPolicyRequest.serialize,
                    response_deserializer=autoprotectionpolicy.AutoProtectionPolicy.deserialize,
                )
            )
        return self._stubs["get_auto_protection_policy"]

    @property
    def update_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.UpdateAutoProtectionPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the update auto protection policy method over gRPC.

        Updates the parameters of a single
        AutoProtectionPolicy.

        Returns:
            Callable[[~.UpdateAutoProtectionPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "update_auto_protection_policy" not in self._stubs:
            self._stubs["update_auto_protection_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/UpdateAutoProtectionPolicy",
                    request_serializer=autoprotectionpolicy.UpdateAutoProtectionPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["update_auto_protection_policy"]

    @property
    def delete_auto_protection_policy(
        self,
    ) -> Callable[
        [autoprotectionpolicy.DeleteAutoProtectionPolicyRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the delete auto protection policy method over gRPC.

        Deletes a single AutoProtectionPolicy.

        Returns:
            Callable[[~.DeleteAutoProtectionPolicyRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "delete_auto_protection_policy" not in self._stubs:
            self._stubs["delete_auto_protection_policy"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/DeleteAutoProtectionPolicy",
                    request_serializer=autoprotectionpolicy.DeleteAutoProtectionPolicyRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["delete_auto_protection_policy"]

    @property
    def create_auto_protection_policy_binding(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.CreateAutoProtectionPolicyBindingRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the create auto protection policy
        binding method over gRPC.

        Creates a new AutoProtectionPolicyBinding in a given
        project and location.

        Returns:
            Callable[[~.CreateAutoProtectionPolicyBindingRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "create_auto_protection_policy_binding" not in self._stubs:
            self._stubs["create_auto_protection_policy_binding"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/CreateAutoProtectionPolicyBinding",
                    request_serializer=autoprotectionpolicybinding.CreateAutoProtectionPolicyBindingRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["create_auto_protection_policy_binding"]

    @property
    def get_auto_protection_policy_binding(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.GetAutoProtectionPolicyBindingRequest],
        Awaitable[autoprotectionpolicybinding.AutoProtectionPolicyBinding],
    ]:
        r"""Return a callable for the get auto protection policy
        binding method over gRPC.

        Returns the auto protection policy binding read from
        the CCFE tables.

        Returns:
            Callable[[~.GetAutoProtectionPolicyBindingRequest],
                    Awaitable[~.AutoProtectionPolicyBinding]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_auto_protection_policy_binding" not in self._stubs:
            self._stubs["get_auto_protection_policy_binding"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/GetAutoProtectionPolicyBinding",
                    request_serializer=autoprotectionpolicybinding.GetAutoProtectionPolicyBindingRequest.serialize,
                    response_deserializer=autoprotectionpolicybinding.AutoProtectionPolicyBinding.deserialize,
                )
            )
        return self._stubs["get_auto_protection_policy_binding"]

    @property
    def list_auto_protection_policy_bindings(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.ListAutoProtectionPolicyBindingsRequest],
        Awaitable[autoprotectionpolicybinding.ListAutoProtectionPolicyBindingsResponse],
    ]:
        r"""Return a callable for the list auto protection policy
        bindings method over gRPC.

        Returns the auto protection policy bindings read from
        the CCFE tables.

        Returns:
            Callable[[~.ListAutoProtectionPolicyBindingsRequest],
                    Awaitable[~.ListAutoProtectionPolicyBindingsResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_auto_protection_policy_bindings" not in self._stubs:
            self._stubs["list_auto_protection_policy_bindings"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListAutoProtectionPolicyBindings",
                    request_serializer=autoprotectionpolicybinding.ListAutoProtectionPolicyBindingsRequest.serialize,
                    response_deserializer=autoprotectionpolicybinding.ListAutoProtectionPolicyBindingsResponse.deserialize,
                )
            )
        return self._stubs["list_auto_protection_policy_bindings"]

    @property
    def list_applied_auto_protection_policies(
        self,
    ) -> Callable[
        [appliedautoprotectionpolicy.ListAppliedAutoProtectionPoliciesRequest],
        Awaitable[
            appliedautoprotectionpolicy.ListAppliedAutoProtectionPoliciesResponse
        ],
    ]:
        r"""Return a callable for the list applied auto protection
        policies method over gRPC.

        Lists AppliedAutoProtectionPolicies in a given
        project and location.

        Returns:
            Callable[[~.ListAppliedAutoProtectionPoliciesRequest],
                    Awaitable[~.ListAppliedAutoProtectionPoliciesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_applied_auto_protection_policies" not in self._stubs:
            self._stubs["list_applied_auto_protection_policies"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListAppliedAutoProtectionPolicies",
                    request_serializer=appliedautoprotectionpolicy.ListAppliedAutoProtectionPoliciesRequest.serialize,
                    response_deserializer=appliedautoprotectionpolicy.ListAppliedAutoProtectionPoliciesResponse.deserialize,
                )
            )
        return self._stubs["list_applied_auto_protection_policies"]

    @property
    def initiate_delete_auto_protection_policy_binding(
        self,
    ) -> Callable[
        [autoprotectionpolicybinding.InitiateDeleteAutoProtectionPolicyBindingRequest],
        Awaitable[operations_pb2.Operation],
    ]:
        r"""Return a callable for the initiate delete auto
        protection policy binding method over gRPC.

        InitiateDeleteAutoProtectionPolicyBinding initiates
        delete for AutoProtectionPolicy Binding

        Returns:
            Callable[[~.InitiateDeleteAutoProtectionPolicyBindingRequest],
                    Awaitable[~.Operation]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "initiate_delete_auto_protection_policy_binding" not in self._stubs:
            self._stubs["initiate_delete_auto_protection_policy_binding"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/InitiateDeleteAutoProtectionPolicyBinding",
                    request_serializer=autoprotectionpolicybinding.InitiateDeleteAutoProtectionPolicyBindingRequest.serialize,
                    response_deserializer=operations_pb2.Operation.FromString,
                )
            )
        return self._stubs["initiate_delete_auto_protection_policy_binding"]

    @property
    def get_binding_matching_resource(
        self,
    ) -> Callable[
        [bindingmatchingresource.GetBindingMatchingResourceRequest],
        Awaitable[bindingmatchingresource.BindingMatchingResource],
    ]:
        r"""Return a callable for the get binding matching resource method over gRPC.

        Gets details of a single Binding Matching Resource.

        Returns:
            Callable[[~.GetBindingMatchingResourceRequest],
                    Awaitable[~.BindingMatchingResource]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "get_binding_matching_resource" not in self._stubs:
            self._stubs["get_binding_matching_resource"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/GetBindingMatchingResource",
                    request_serializer=bindingmatchingresource.GetBindingMatchingResourceRequest.serialize,
                    response_deserializer=bindingmatchingresource.BindingMatchingResource.deserialize,
                )
            )
        return self._stubs["get_binding_matching_resource"]

    @property
    def list_binding_matching_resources(
        self,
    ) -> Callable[
        [bindingmatchingresource.ListBindingMatchingResourcesRequest],
        Awaitable[bindingmatchingresource.ListBindingMatchingResourcesResponse],
    ]:
        r"""Return a callable for the list binding matching
        resources method over gRPC.

        Lists Binding Matching Resources for a given
        AutoProtectionPolicyBinding.

        Returns:
            Callable[[~.ListBindingMatchingResourcesRequest],
                    Awaitable[~.ListBindingMatchingResourcesResponse]]:
                A function that, when called, will call the underlying RPC
                on the server.
        """
        # Generate a "stub function" on-the-fly which will actually make
        # the request.
        # gRPC handles serialization and deserialization, so we just need
        # to pass in the functions for each.
        if "list_binding_matching_resources" not in self._stubs:
            self._stubs["list_binding_matching_resources"] = (
                self._logged_channel.unary_unary(
                    "/google.cloud.backupdr.v1beta.BackupDR/ListBindingMatchingResources",
                    request_serializer=bindingmatchingresource.ListBindingMatchingResourcesRequest.serialize,
                    response_deserializer=bindingmatchingresource.ListBindingMatchingResourcesResponse.deserialize,
                )
            )
        return self._stubs["list_binding_matching_resources"]

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for async RPC dispatch.

        Overrides the base class method to use asynchronous wrappers and retries.
        """
        self._wrapped_methods = {
            self.list_management_servers: self._wrap_async_method(
                self.list_management_servers,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListManagementServers",
            ),
            self.get_management_server: self._wrap_async_method(
                self.get_management_server,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetManagementServer",
            ),
            self.create_management_server: self._wrap_async_method(
                self.create_management_server,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateManagementServer",
            ),
            self.delete_management_server: self._wrap_async_method(
                self.delete_management_server,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteManagementServer",
            ),
            self.create_restore_template: self._wrap_async_method(
                self.create_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateRestoreTemplate",
            ),
            self.get_restore_template: self._wrap_async_method(
                self.get_restore_template,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreTemplate",
            ),
            self.list_restore_templates: self._wrap_async_method(
                self.list_restore_templates,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreTemplates",
            ),
            self.update_restore_template: self._wrap_async_method(
                self.update_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateRestoreTemplate",
            ),
            self.delete_restore_template: self._wrap_async_method(
                self.delete_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreTemplate",
            ),
            self.run_restore_template: self._wrap_async_method(
                self.run_restore_template,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/RunRestoreTemplate",
            ),
            self.get_restore_template_execution: self._wrap_async_method(
                self.get_restore_template_execution,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreTemplateExecution",
            ),
            self.list_restore_template_executions: self._wrap_async_method(
                self.list_restore_template_executions,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreTemplateExecutions",
            ),
            self.trigger_restore_cleanup: self._wrap_async_method(
                self.trigger_restore_cleanup,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/TriggerRestoreCleanup",
            ),
            self.create_restore_verification_plan: self._wrap_async_method(
                self.create_restore_verification_plan,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateRestoreVerificationPlan",
            ),
            self.create_restore_verification_plan_association: self._wrap_async_method(
                self.create_restore_verification_plan_association,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateRestoreVerificationPlanAssociation",
            ),
            self.get_restore_verification_plan_association: self._wrap_async_method(
                self.get_restore_verification_plan_association,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreVerificationPlanAssociation",
            ),
            self.list_restore_verification_plan_associations: self._wrap_async_method(
                self.list_restore_verification_plan_associations,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreVerificationPlanAssociations",
            ),
            self.delete_restore_verification_plan_association: self._wrap_async_method(
                self.delete_restore_verification_plan_association,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreVerificationPlanAssociation",
            ),
            self.trigger_restore_verification: self._wrap_async_method(
                self.trigger_restore_verification,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/TriggerRestoreVerification",
            ),
            self.get_restore_verification_plan: self._wrap_async_method(
                self.get_restore_verification_plan,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetRestoreVerificationPlan",
            ),
            self.list_restore_verification_plans: self._wrap_async_method(
                self.list_restore_verification_plans,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListRestoreVerificationPlans",
            ),
            self.delete_restore_verification_plan: self._wrap_async_method(
                self.delete_restore_verification_plan,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteRestoreVerificationPlan",
            ),
            self.create_backup_vault: self._wrap_async_method(
                self.create_backup_vault,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateBackupVault",
            ),
            self.list_backup_vaults: self._wrap_async_method(
                self.list_backup_vaults,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupVaults",
            ),
            self.fetch_usable_backup_vaults: self._wrap_async_method(
                self.fetch_usable_backup_vaults,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchUsableBackupVaults",
            ),
            self.get_backup_vault: self._wrap_async_method(
                self.get_backup_vault,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupVault",
            ),
            self.update_backup_vault: self._wrap_async_method(
                self.update_backup_vault,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackupVault",
            ),
            self.delete_backup_vault: self._wrap_async_method(
                self.delete_backup_vault,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackupVault",
            ),
            self.list_data_sources: self._wrap_async_method(
                self.list_data_sources,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListDataSources",
            ),
            self.get_data_source: self._wrap_async_method(
                self.get_data_source,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetDataSource",
            ),
            self.update_data_source: self._wrap_async_method(
                self.update_data_source,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateDataSource",
            ),
            self.list_backups: self._wrap_async_method(
                self.list_backups,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackups",
            ),
            self.fetch_backups_for_resource_type: self._wrap_async_method(
                self.fetch_backups_for_resource_type,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchBackupsForResourceType",
            ),
            self.get_backup: self._wrap_async_method(
                self.get_backup,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackup",
            ),
            self.update_backup: self._wrap_async_method(
                self.update_backup,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackup",
            ),
            self.delete_backup: self._wrap_async_method(
                self.delete_backup,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackup",
            ),
            self.restore_backup: self._wrap_async_method(
                self.restore_backup,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/RestoreBackup",
            ),
            self.create_backup_plan: self._wrap_async_method(
                self.create_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateBackupPlan",
            ),
            self.update_backup_plan: self._wrap_async_method(
                self.update_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackupPlan",
            ),
            self.get_backup_plan: self._wrap_async_method(
                self.get_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupPlan",
            ),
            self.list_backup_plans: self._wrap_async_method(
                self.list_backup_plans,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupPlans",
            ),
            self.delete_backup_plan: self._wrap_async_method(
                self.delete_backup_plan,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackupPlan",
            ),
            self.get_backup_plan_revision: self._wrap_async_method(
                self.get_backup_plan_revision,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupPlanRevision",
            ),
            self.list_backup_plan_revisions: self._wrap_async_method(
                self.list_backup_plan_revisions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupPlanRevisions",
            ),
            self.create_backup_plan_association: self._wrap_async_method(
                self.create_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateBackupPlanAssociation",
            ),
            self.update_backup_plan_association: self._wrap_async_method(
                self.update_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateBackupPlanAssociation",
            ),
            self.get_backup_plan_association: self._wrap_async_method(
                self.get_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBackupPlanAssociation",
            ),
            self.list_backup_plan_associations: self._wrap_async_method(
                self.list_backup_plan_associations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBackupPlanAssociations",
            ),
            self.fetch_backup_plan_associations_for_resource_type: self._wrap_async_method(
                self.fetch_backup_plan_associations_for_resource_type,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchBackupPlanAssociationsForResourceType",
            ),
            self.delete_backup_plan_association: self._wrap_async_method(
                self.delete_backup_plan_association,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteBackupPlanAssociation",
            ),
            self.trigger_backup: self._wrap_async_method(
                self.trigger_backup,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/TriggerBackup",
            ),
            self.get_data_source_reference: self._wrap_async_method(
                self.get_data_source_reference,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetDataSourceReference",
            ),
            self.list_data_source_references: self._wrap_async_method(
                self.list_data_source_references,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListDataSourceReferences",
            ),
            self.fetch_data_source_references_for_resource_type: self._wrap_async_method(
                self.fetch_data_source_references_for_resource_type,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/FetchDataSourceReferencesForResourceType",
            ),
            self.initialize_service: self._wrap_async_method(
                self.initialize_service,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/InitializeService",
            ),
            self.create_auto_protection_policy: self._wrap_async_method(
                self.create_auto_protection_policy,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateAutoProtectionPolicy",
            ),
            self.list_auto_protection_policies: self._wrap_async_method(
                self.list_auto_protection_policies,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListAutoProtectionPolicies",
            ),
            self.get_auto_protection_policy: self._wrap_async_method(
                self.get_auto_protection_policy,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetAutoProtectionPolicy",
            ),
            self.update_auto_protection_policy: self._wrap_async_method(
                self.update_auto_protection_policy,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/UpdateAutoProtectionPolicy",
            ),
            self.delete_auto_protection_policy: self._wrap_async_method(
                self.delete_auto_protection_policy,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/DeleteAutoProtectionPolicy",
            ),
            self.create_auto_protection_policy_binding: self._wrap_async_method(
                self.create_auto_protection_policy_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/CreateAutoProtectionPolicyBinding",
            ),
            self.get_auto_protection_policy_binding: self._wrap_async_method(
                self.get_auto_protection_policy_binding,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetAutoProtectionPolicyBinding",
            ),
            self.list_auto_protection_policy_bindings: self._wrap_async_method(
                self.list_auto_protection_policy_bindings,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListAutoProtectionPolicyBindings",
            ),
            self.list_applied_auto_protection_policies: self._wrap_async_method(
                self.list_applied_auto_protection_policies,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListAppliedAutoProtectionPolicies",
            ),
            self.initiate_delete_auto_protection_policy_binding: self._wrap_async_method(
                self.initiate_delete_auto_protection_policy_binding,
                default_timeout=60.0,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/InitiateDeleteAutoProtectionPolicyBinding",
            ),
            self.get_binding_matching_resource: self._wrap_async_method(
                self.get_binding_matching_resource,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.backupdr.v1beta.BackupDR/GetBindingMatchingResource",
            ),
            self.list_binding_matching_resources: self._wrap_async_method(
                self.list_binding_matching_resources,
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
                method_name="google.cloud.backupdr.v1beta.BackupDR/ListBindingMatchingResources",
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


__all__ = ("BackupDRGrpcAsyncIOTransport",)
