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
import abc
from typing import Awaitable, Callable, Dict, Optional, Sequence, Union

from google.showcase_v1beta1 import gapic_version as package_version
from google.showcase_v1beta1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)
_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.auth  # type: ignore
import google.api_core
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1
from google.api_core import retry as retries
from google.api_core import operations_v1
from google.auth import credentials as ga_credentials  # type: ignore
from google.oauth2 import service_account # type: ignore
import google.protobuf

from google.cloud.location import locations_pb2 # type: ignore
from google.iam.v1 import iam_policy_pb2  # type: ignore
from google.iam.v1 import policy_pb2  # type: ignore
from google.longrunning import operations_pb2 # type: ignore
from google.showcase_v1beta1.types import messaging
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(gapic_version=package_version.__version__)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class MessagingTransport(abc.ABC):
    """Abstract transport class for Messaging."""

    AUTH_SCOPES = (
    )

    DEFAULT_HOST: str = 'localhost:7469'
    _is_async: bool = False
    _retry_type = retries.Retry

    def __init__(
            self, *,
            host: str = DEFAULT_HOST,
            credentials: Optional[ga_credentials.Credentials] = None,
            credentials_file: Optional[str] = None,
            scopes: Optional[Sequence[str]] = None,
            quota_project_id: Optional[str] = None,
            client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
            always_use_jwt_access: Optional[bool] = False,
            api_audience: Optional[str] = None,
            client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
            **kwargs,
            ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'localhost:7469').
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is mutually exclusive with credentials. This argument will be
                removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A list of scopes.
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
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.
        """

        # Save the scopes.
        self._scopes = scopes
        if not hasattr(self, "_ignore_credentials"):
            self._ignore_credentials: bool = False
        if not hasattr(self, "_user_provided_channel"):
            self._user_provided_channel: bool = False

        # If no credentials are provided, then determine the appropriate
        # defaults.
        if credentials and credentials_file:
            raise core_exceptions.DuplicateCredentialArgs("'credentials_file' and 'credentials' are mutually exclusive")

        if credentials_file is not None:
            credentials, _ = google.auth.load_credentials_from_file(
                                credentials_file,
                                scopes=scopes,
                                quota_project_id=quota_project_id,
                                default_scopes=self.AUTH_SCOPES,
                            )
        elif credentials is None and not self._ignore_credentials:
            credentials, _ = google.auth.default(scopes=scopes, quota_project_id=quota_project_id, default_scopes=self.AUTH_SCOPES)
            # Don't apply audience if the credentials file passed from user.
            if hasattr(credentials, "with_gdch_audience"):
                credentials = credentials.with_gdch_audience(api_audience if api_audience else host)

        # If the credentials are service account credentials, then always try to use self signed JWT.
        if always_use_jwt_access and isinstance(credentials, service_account.Credentials) and hasattr(service_account.Credentials, "with_always_use_jwt_access"):
            credentials = credentials.with_always_use_jwt_access(True)

        # Save the credentials.
        self._credentials = credentials

        # Save the hostname. Default to port 443 (HTTPS) if none is specified.
        if ':' not in host:
            host += ':443'
        self._host = host

        self._client_options = client_options
        # If a pre-constructed gRPC channel was provided to the subclass before
        # super().__init__, self._host is not used to create the channel and
        # cannot be trusted as the default span endpoint.
        self._default_host: Optional[str] = (
            None if self._user_provided_channel else self._host
        )
        self._wrapped_methods: Dict[Callable, Callable] = {}

    @property
    def host(self):
        return self._host

    def _wrap_rpc(self, func, *args, is_async: bool = False, **kwargs):
        """Wrap an RPC method with common client-level features.

        Applies retry, timeout, metadata, and tracing wrappers to the
        underlying RPC method callable. If the runtime `google-api-core`
        version supports tracing, transport attributes (`client_options` and
        `kind`) are injected. Otherwise, tracing-specific arguments are
        stripped for backward compatibility with older `google-api-core`
        versions.
        """
        supports_tracing = (
            _ASYNC_WRAP_METHOD_SUPPORTS_TRACING
            if is_async
            else _WRAP_METHOD_SUPPORTS_TRACING
        )
        supports_kind = (
            _ASYNC_WRAP_METHOD_SUPPORTS_KIND
            if is_async
            else _WRAP_METHOD_SUPPORTS_KIND
        )
        wrap_method = (
            gapic_v1.method_async.wrap_method
            if is_async
            else gapic_v1.method.wrap_method
        )
        try:
            kind = self.kind
        except NotImplementedError:
            kind = None

        if supports_tracing:
            kwargs["client_options"] = self._client_options
            if _SUPPORTS_DEFAULT_HOST:
                kwargs["default_host"] = self._default_host
            if kind:
                kwargs["kind"] = kind
            return wrap_method(func, *args, **kwargs)
        # Fallback for older runtime versions of google-api-core:
        # - Era 1 (< 2.29.0): Neither tracing args nor `kind` are supported.
        # - Era 2 (>= 2.29.0, < 2.36.0): `kind` is supported (prevents REST from
        #   falling back to gRPC wrapping), but tracing args are not.
        # (These fallbacks can be removed once google-api-core < 2.36.0 is no longer supported.)
        for k in ["client_options", "method_name", "is_streaming", "default_host"]:
            kwargs.pop(k, None)

        if supports_kind and kind:
            kwargs["kind"] = kind
        else:
            kwargs.pop("kind", None)

        return wrap_method(func, *args, **kwargs)

    def _wrap_method(self, func, *args, **kwargs):
        """Wrap a synchronous RPC method with common client-level features."""
        return self._wrap_rpc(func, *args, is_async=False, **kwargs)

    def _wrap_async_method(self, func, *args, **kwargs):
        """Wrap an async RPC method with common client-level features."""
        return self._wrap_rpc(func, *args, is_async=True, **kwargs)

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for RPC dispatch."""
        self._wrapped_methods = {
            self.create_room: self._wrap_rpc(
                self.create_room,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/CreateRoom",
                is_async=self._is_async,
            ),
            self.get_room: self._wrap_rpc(
                self.get_room,
                default_retry=self._retry_type(
                    initial=0.1,
                    maximum=3.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=10.0,
                ),
                default_timeout=10.0,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/GetRoom",
                is_async=self._is_async,
            ),
            self.update_room: self._wrap_rpc(
                self.update_room,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/UpdateRoom",
                is_async=self._is_async,
            ),
            self.delete_room: self._wrap_rpc(
                self.delete_room,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/DeleteRoom",
                is_async=self._is_async,
            ),
            self.list_rooms: self._wrap_rpc(
                self.list_rooms,
                default_retry=self._retry_type(
                    initial=0.1,
                    maximum=3.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=10.0,
                ),
                default_timeout=10.0,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/ListRooms",
                is_async=self._is_async,
            ),
            self.create_blurb: self._wrap_rpc(
                self.create_blurb,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/CreateBlurb",
                is_async=self._is_async,
            ),
            self.get_blurb: self._wrap_rpc(
                self.get_blurb,
                default_retry=self._retry_type(
                    initial=0.1,
                    maximum=3.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=10.0,
                ),
                default_timeout=10.0,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/GetBlurb",
                is_async=self._is_async,
            ),
            self.update_blurb: self._wrap_rpc(
                self.update_blurb,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/UpdateBlurb",
                is_async=self._is_async,
            ),
            self.delete_blurb: self._wrap_rpc(
                self.delete_blurb,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/DeleteBlurb",
                is_async=self._is_async,
            ),
            self.list_blurbs: self._wrap_rpc(
                self.list_blurbs,
                default_retry=self._retry_type(
                    initial=0.1,
                    maximum=3.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=10.0,
                ),
                default_timeout=10.0,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/ListBlurbs",
                is_async=self._is_async,
            ),
            self.search_blurbs: self._wrap_rpc(
                self.search_blurbs,
                default_retry=self._retry_type(
                    initial=0.1,
                    maximum=3.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=10.0,
                ),
                default_timeout=10.0,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/SearchBlurbs",
                is_async=self._is_async,
            ),
            self.stream_blurbs: self._wrap_rpc(
                self.stream_blurbs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/StreamBlurbs",
                is_streaming=True,
                is_async=self._is_async,
            ),
            self.send_blurbs: self._wrap_rpc(
                self.send_blurbs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/SendBlurbs",
                is_streaming=True,
                is_async=self._is_async,
            ),
            self.connect: self._wrap_rpc(
                self.connect,
                default_retry=self._retry_type(
                    initial=0.1,
                    maximum=3.0,
                    multiplier=2,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                        core_exceptions.Unknown,
                    ),
                    deadline=10.0,
                ),
                default_timeout=10.0,
                client_info=client_info,
                method_name="google.showcase.v1beta1.Messaging/Connect",
                is_streaming=True,
                is_async=self._is_async,
            ),
            self.list_locations: self._wrap_rpc(
                self.list_locations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/ListLocations",
                is_async=self._is_async,
            ),
            self.get_location: self._wrap_rpc(
                self.get_location,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/GetLocation",
                is_async=self._is_async,
            ),
            self.set_iam_policy: self._wrap_rpc(
                self.set_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/SetIamPolicy",
                is_async=self._is_async,
            ),
            self.get_iam_policy: self._wrap_rpc(
                self.get_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/GetIamPolicy",
                is_async=self._is_async,
            ),
            self.test_iam_permissions: self._wrap_rpc(
                self.test_iam_permissions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/TestIamPermissions",
                is_async=self._is_async,
            ),
            self.list_operations: self._wrap_rpc(
                self.list_operations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/ListOperations",
                is_async=self._is_async,
            ),
            self.get_operation: self._wrap_rpc(
                self.get_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/GetOperation",
                is_async=self._is_async,
            ),
            self.delete_operation: self._wrap_rpc(
                self.delete_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/DeleteOperation",
                is_async=self._is_async,
            ),
            self.cancel_operation: self._wrap_rpc(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/CancelOperation",
                is_async=self._is_async,
            ),
        }

    def close(self):
        """Closes resources associated with the transport.

       .. warning::
            Only call this method if the transport is NOT shared
            with other clients - this may cause errors in other clients!
        """
        raise NotImplementedError()

    @property
    def operations_client(self):
        """Return the client designed to process long-running operations."""
        raise NotImplementedError()

    @property
    def create_room(self) -> Callable[
            [messaging.CreateRoomRequest],
            Union[
                messaging.Room,
                Awaitable[messaging.Room]
            ]]:
        raise NotImplementedError()

    @property
    def get_room(self) -> Callable[
            [messaging.GetRoomRequest],
            Union[
                messaging.Room,
                Awaitable[messaging.Room]
            ]]:
        raise NotImplementedError()

    @property
    def update_room(self) -> Callable[
            [messaging.UpdateRoomRequest],
            Union[
                messaging.Room,
                Awaitable[messaging.Room]
            ]]:
        raise NotImplementedError()

    @property
    def delete_room(self) -> Callable[
            [messaging.DeleteRoomRequest],
            Union[
                empty_pb2.Empty,
                Awaitable[empty_pb2.Empty]
            ]]:
        raise NotImplementedError()

    @property
    def list_rooms(self) -> Callable[
            [messaging.ListRoomsRequest],
            Union[
                messaging.ListRoomsResponse,
                Awaitable[messaging.ListRoomsResponse]
            ]]:
        raise NotImplementedError()

    @property
    def create_blurb(self) -> Callable[
            [messaging.CreateBlurbRequest],
            Union[
                messaging.Blurb,
                Awaitable[messaging.Blurb]
            ]]:
        raise NotImplementedError()

    @property
    def get_blurb(self) -> Callable[
            [messaging.GetBlurbRequest],
            Union[
                messaging.Blurb,
                Awaitable[messaging.Blurb]
            ]]:
        raise NotImplementedError()

    @property
    def update_blurb(self) -> Callable[
            [messaging.UpdateBlurbRequest],
            Union[
                messaging.Blurb,
                Awaitable[messaging.Blurb]
            ]]:
        raise NotImplementedError()

    @property
    def delete_blurb(self) -> Callable[
            [messaging.DeleteBlurbRequest],
            Union[
                empty_pb2.Empty,
                Awaitable[empty_pb2.Empty]
            ]]:
        raise NotImplementedError()

    @property
    def list_blurbs(self) -> Callable[
            [messaging.ListBlurbsRequest],
            Union[
                messaging.ListBlurbsResponse,
                Awaitable[messaging.ListBlurbsResponse]
            ]]:
        raise NotImplementedError()

    @property
    def search_blurbs(self) -> Callable[
            [messaging.SearchBlurbsRequest],
            Union[
                operations_pb2.Operation,
                Awaitable[operations_pb2.Operation]
            ]]:
        raise NotImplementedError()

    @property
    def stream_blurbs(self) -> Callable[
            [messaging.StreamBlurbsRequest],
            Union[
                messaging.StreamBlurbsResponse,
                Awaitable[messaging.StreamBlurbsResponse]
            ]]:
        raise NotImplementedError()

    @property
    def send_blurbs(self) -> Callable[
            [messaging.CreateBlurbRequest],
            Union[
                messaging.SendBlurbsResponse,
                Awaitable[messaging.SendBlurbsResponse]
            ]]:
        raise NotImplementedError()

    @property
    def connect(self) -> Callable[
            [messaging.ConnectRequest],
            Union[
                messaging.StreamBlurbsResponse,
                Awaitable[messaging.StreamBlurbsResponse]
            ]]:
        raise NotImplementedError()

    @property
    def list_operations(
        self,
    ) -> Callable[
        [operations_pb2.ListOperationsRequest],
        Union[operations_pb2.ListOperationsResponse, Awaitable[operations_pb2.ListOperationsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def get_operation(
        self,
    ) -> Callable[
        [operations_pb2.GetOperationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def cancel_operation(
        self,
    ) -> Callable[
        [operations_pb2.CancelOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def delete_operation(
        self,
    ) -> Callable[
        [operations_pb2.DeleteOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def set_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.SetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def get_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.GetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def test_iam_permissions(
        self,
    ) -> Callable[
        [iam_policy_pb2.TestIamPermissionsRequest],
        Union[
            iam_policy_pb2.TestIamPermissionsResponse,
            Awaitable[iam_policy_pb2.TestIamPermissionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_location(self,
    ) -> Callable[
        [locations_pb2.GetLocationRequest],
        Union[locations_pb2.Location, Awaitable[locations_pb2.Location]],
    ]:
        raise NotImplementedError()

    @property
    def list_locations(self,
    ) -> Callable[
        [locations_pb2.ListLocationsRequest],
        Union[locations_pb2.ListLocationsResponse, Awaitable[locations_pb2.ListLocationsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = (
    'MessagingTransport',
)
