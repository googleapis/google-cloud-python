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

from google.apps.chat_v1 import gapic_version as package_version
from google.apps.chat_v1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.apps.chat_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.apps.chat_v1._compat import (
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)

_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.api_core
import google.auth  # type: ignore
import google.protobuf
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.apps.chat_v1.types import (
    attachment,
    availability,
    membership,
    message,
    message_pin,
    reaction,
    section,
    space,
    space_event,
    space_notification_setting,
    space_read_state,
    space_setup,
    stream_message,
    thread,
    thread_read_state,
)
from google.apps.chat_v1.types import availability as gc_availability
from google.apps.chat_v1.types import membership as gc_membership
from google.apps.chat_v1.types import message as gc_message
from google.apps.chat_v1.types import message_pin as gc_message_pin
from google.apps.chat_v1.types import reaction as gc_reaction
from google.apps.chat_v1.types import section as gc_section
from google.apps.chat_v1.types import space as gc_space
from google.apps.chat_v1.types import (
    space_notification_setting as gc_space_notification_setting,
)
from google.apps.chat_v1.types import space_read_state as gc_space_read_state
from google.apps.chat_v1.types import stream_message as gc_stream_message
from google.apps.chat_v1.types import thread as gc_thread
from google.apps.chat_v1.types import thread_read_state as gc_thread_read_state

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class ChatServiceTransport(abc.ABC):
    """Abstract transport class for ChatService."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/chat.admin.delete",
        "https://www.googleapis.com/auth/chat.admin.memberships",
        "https://www.googleapis.com/auth/chat.admin.memberships.readonly",
        "https://www.googleapis.com/auth/chat.admin.spaces",
        "https://www.googleapis.com/auth/chat.admin.spaces.readonly",
        "https://www.googleapis.com/auth/chat.app.all.memberships.readonly",
        "https://www.googleapis.com/auth/chat.app.all.messages.readonly",
        "https://www.googleapis.com/auth/chat.app.all.spaces.readonly",
        "https://www.googleapis.com/auth/chat.app.delete",
        "https://www.googleapis.com/auth/chat.app.memberships",
        "https://www.googleapis.com/auth/chat.app.memberships.readonly",
        "https://www.googleapis.com/auth/chat.app.messages.readonly",
        "https://www.googleapis.com/auth/chat.app.spaces",
        "https://www.googleapis.com/auth/chat.app.spaces.create",
        "https://www.googleapis.com/auth/chat.app.spaces.readonly",
        "https://www.googleapis.com/auth/chat.bot",
        "https://www.googleapis.com/auth/chat.customemojis",
        "https://www.googleapis.com/auth/chat.customemojis.readonly",
        "https://www.googleapis.com/auth/chat.delete",
        "https://www.googleapis.com/auth/chat.import",
        "https://www.googleapis.com/auth/chat.memberships",
        "https://www.googleapis.com/auth/chat.memberships.app",
        "https://www.googleapis.com/auth/chat.memberships.readonly",
        "https://www.googleapis.com/auth/chat.messages",
        "https://www.googleapis.com/auth/chat.messages.create",
        "https://www.googleapis.com/auth/chat.messages.reactions",
        "https://www.googleapis.com/auth/chat.messages.reactions.create",
        "https://www.googleapis.com/auth/chat.messages.reactions.readonly",
        "https://www.googleapis.com/auth/chat.messages.readonly",
        "https://www.googleapis.com/auth/chat.spaces",
        "https://www.googleapis.com/auth/chat.spaces.create",
        "https://www.googleapis.com/auth/chat.spaces.pins",
        "https://www.googleapis.com/auth/chat.spaces.pins.readonly",
        "https://www.googleapis.com/auth/chat.spaces.readonly",
        "https://www.googleapis.com/auth/chat.users.availability",
        "https://www.googleapis.com/auth/chat.users.availability.readonly",
        "https://www.googleapis.com/auth/chat.users.readstate",
        "https://www.googleapis.com/auth/chat.users.readstate.readonly",
        "https://www.googleapis.com/auth/chat.users.sections",
        "https://www.googleapis.com/auth/chat.users.sections.readonly",
        "https://www.googleapis.com/auth/chat.users.spacesettings",
    )

    DEFAULT_HOST: str = "chat.googleapis.com"

    def __init__(
        self,
        *,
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
                 The hostname to connect to (default: 'chat.googleapis.com').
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
            raise core_exceptions.DuplicateCredentialArgs(
                "'credentials_file' and 'credentials' are mutually exclusive"
            )

        if credentials_file is not None:
            credentials, _ = google.auth.load_credentials_from_file(
                credentials_file,
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
        elif credentials is None and not self._ignore_credentials:
            credentials, _ = google.auth.default(
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
            # Don't apply audience if the credentials file passed from user.
            if hasattr(credentials, "with_gdch_audience"):
                credentials = credentials.with_gdch_audience(
                    api_audience if api_audience else host
                )

        # If the credentials are service account credentials, then always try to use self signed JWT.
        if (
            always_use_jwt_access
            and isinstance(credentials, service_account.Credentials)
            and hasattr(service_account.Credentials, "with_always_use_jwt_access")
        ):
            credentials = credentials.with_always_use_jwt_access(True)

        # Save the credentials.
        self._credentials = credentials

        # Save the hostname. Default to port 443 (HTTPS) if none is specified.
        if ":" not in host:
            host += ":443"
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

    def _wrap_method(self, func, *args, **kwargs):
        """Wrap an RPC method with common client-level features.

        Applies retry, timeout, metadata, and tracing wrappers to the
        underlying RPC method callable. If the runtime `google-api-core`
        version supports tracing, transport attributes (`client_options` and
        `kind`) are injected. Otherwise, tracing-specific arguments are
        stripped for backward compatibility with older `google-api-core`
        versions.
        """
        if _WRAP_METHOD_SUPPORTS_TRACING:
            kwargs["client_options"] = self._client_options
            if _SUPPORTS_DEFAULT_HOST:
                kwargs["default_host"] = self._default_host
            try:
                kind = self.kind
            except NotImplementedError:
                kind = None
            if kind:
                kwargs["kind"] = kind
            return gapic_v1.method.wrap_method(func, *args, **kwargs)
        # Fallback for older runtime versions of google-api-core:
        # - Era 1 (< 2.29.0): Neither tracing args nor `kind` are supported.
        # - Era 2 (>= 2.29.0, < 2.36.0): `kind` is supported (prevents REST from
        #   falling back to gRPC wrapping), but tracing args are not.
        # (These fallbacks can be removed once google-api-core < 2.36.0 is no longer supported.)
        for k in ["client_options", "method_name", "is_streaming", "default_host"]:
            kwargs.pop(k, None)

        try:
            kind = self.kind
        except NotImplementedError:
            kind = None

        if _WRAP_METHOD_SUPPORTS_KIND and kind:
            kwargs["kind"] = kind
        else:
            kwargs.pop("kind", None)

        return gapic_v1.method.wrap_method(func, *args, **kwargs)

    def _wrap_async_method(self, func, *args, **kwargs):
        """Wrap an async RPC method with common client-level features.

        Applies asynchronous retry, timeout, metadata, and tracing wrappers
        to the underlying RPC method callable. If the runtime `google-api-core`
        version supports tracing, transport attributes (`client_options` and
        `kind`) are injected. Otherwise, tracing-specific arguments are
        stripped for backward compatibility with older `google-api-core`
        versions.
        """
        if _ASYNC_WRAP_METHOD_SUPPORTS_TRACING:
            kwargs["client_options"] = self._client_options
            if _SUPPORTS_DEFAULT_HOST:
                kwargs["default_host"] = self._default_host
            try:
                kind = self.kind
            except NotImplementedError:
                kind = None
            if kind:
                kwargs["kind"] = kind
            return gapic_v1.method_async.wrap_method(func, *args, **kwargs)
        # Fallback for older runtime versions of google-api-core:
        # - Era 1 (< 2.29.0): Neither tracing args nor `kind` are supported.
        # - Era 2 (>= 2.29.0, < 2.36.0): `kind` is supported (prevents REST from
        #   falling back to gRPC wrapping), but tracing args are not.
        # (These fallbacks can be removed once google-api-core < 2.36.0 is no longer supported.)
        for k in ["client_options", "method_name", "is_streaming", "default_host"]:
            kwargs.pop(k, None)

        try:
            kind = self.kind
        except NotImplementedError:
            kind = None

        if _ASYNC_WRAP_METHOD_SUPPORTS_KIND and kind:
            kwargs["kind"] = kind
        else:
            kwargs.pop("kind", None)

        return gapic_v1.method_async.wrap_method(func, *args, **kwargs)

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for RPC dispatch."""
        self._wrapped_methods = {
            self.create_message: self._wrap_method(
                self.create_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateMessage",
            ),
            self.list_messages: self._wrap_method(
                self.list_messages,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListMessages",
            ),
            self.list_memberships: self._wrap_method(
                self.list_memberships,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListMemberships",
            ),
            self.get_membership: self._wrap_method(
                self.get_membership,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetMembership",
            ),
            self.get_message: self._wrap_method(
                self.get_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetMessage",
            ),
            self.update_message: self._wrap_method(
                self.update_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateMessage",
            ),
            self.delete_message: self._wrap_method(
                self.delete_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteMessage",
            ),
            self.search_messages: self._wrap_method(
                self.search_messages,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/SearchMessages",
            ),
            self.create_stream_message: self._wrap_method(
                self.create_stream_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateStreamMessage",
            ),
            self.append_stream_message_content: self._wrap_method(
                self.append_stream_message_content,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/AppendStreamMessageContent",
            ),
            self.update_stream_message: self._wrap_method(
                self.update_stream_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateStreamMessage",
            ),
            self.commit_stream_message: self._wrap_method(
                self.commit_stream_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CommitStreamMessage",
            ),
            self.delete_stream_message: self._wrap_method(
                self.delete_stream_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteStreamMessage",
            ),
            self.get_attachment: self._wrap_method(
                self.get_attachment,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetAttachment",
            ),
            self.upload_attachment: self._wrap_method(
                self.upload_attachment,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UploadAttachment",
            ),
            self.list_spaces: self._wrap_method(
                self.list_spaces,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListSpaces",
            ),
            self.search_spaces: self._wrap_method(
                self.search_spaces,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/SearchSpaces",
            ),
            self.get_space: self._wrap_method(
                self.get_space,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetSpace",
            ),
            self.create_space: self._wrap_method(
                self.create_space,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateSpace",
            ),
            self.set_up_space: self._wrap_method(
                self.set_up_space,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/SetUpSpace",
            ),
            self.update_space: self._wrap_method(
                self.update_space,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateSpace",
            ),
            self.delete_space: self._wrap_method(
                self.delete_space,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteSpace",
            ),
            self.complete_import_space: self._wrap_method(
                self.complete_import_space,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CompleteImportSpace",
            ),
            self.find_direct_message: self._wrap_method(
                self.find_direct_message,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/FindDirectMessage",
            ),
            self.find_group_chats: self._wrap_method(
                self.find_group_chats,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/FindGroupChats",
            ),
            self.create_membership: self._wrap_method(
                self.create_membership,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateMembership",
            ),
            self.update_membership: self._wrap_method(
                self.update_membership,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateMembership",
            ),
            self.delete_membership: self._wrap_method(
                self.delete_membership,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteMembership",
            ),
            self.create_reaction: self._wrap_method(
                self.create_reaction,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateReaction",
            ),
            self.list_reactions: self._wrap_method(
                self.list_reactions,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListReactions",
            ),
            self.delete_reaction: self._wrap_method(
                self.delete_reaction,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteReaction",
            ),
            self.list_message_pins: self._wrap_method(
                self.list_message_pins,
                default_timeout=None,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListMessagePins",
            ),
            self.create_message_pin: self._wrap_method(
                self.create_message_pin,
                default_timeout=None,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateMessagePin",
            ),
            self.delete_message_pin: self._wrap_method(
                self.delete_message_pin,
                default_timeout=None,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteMessagePin",
            ),
            self.create_custom_emoji: self._wrap_method(
                self.create_custom_emoji,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateCustomEmoji",
            ),
            self.get_custom_emoji: self._wrap_method(
                self.get_custom_emoji,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetCustomEmoji",
            ),
            self.list_custom_emojis: self._wrap_method(
                self.list_custom_emojis,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListCustomEmojis",
            ),
            self.delete_custom_emoji: self._wrap_method(
                self.delete_custom_emoji,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteCustomEmoji",
            ),
            self.get_space_read_state: self._wrap_method(
                self.get_space_read_state,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetSpaceReadState",
            ),
            self.update_space_read_state: self._wrap_method(
                self.update_space_read_state,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateSpaceReadState",
            ),
            self.update_thread_read_state: self._wrap_method(
                self.update_thread_read_state,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateThreadReadState",
            ),
            self.get_thread_read_state: self._wrap_method(
                self.get_thread_read_state,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetThreadReadState",
            ),
            self.get_thread: self._wrap_method(
                self.get_thread,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetThread",
            ),
            self.update_thread: self._wrap_method(
                self.update_thread,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateThread",
            ),
            self.list_threads: self._wrap_method(
                self.list_threads,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListThreads",
            ),
            self.get_availability: self._wrap_method(
                self.get_availability,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetAvailability",
            ),
            self.mark_as_active: self._wrap_method(
                self.mark_as_active,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/MarkAsActive",
            ),
            self.mark_as_away: self._wrap_method(
                self.mark_as_away,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/MarkAsAway",
            ),
            self.mark_as_do_not_disturb: self._wrap_method(
                self.mark_as_do_not_disturb,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/MarkAsDoNotDisturb",
            ),
            self.update_availability: self._wrap_method(
                self.update_availability,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateAvailability",
            ),
            self.get_space_event: self._wrap_method(
                self.get_space_event,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetSpaceEvent",
            ),
            self.list_space_events: self._wrap_method(
                self.list_space_events,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListSpaceEvents",
            ),
            self.get_space_notification_setting: self._wrap_method(
                self.get_space_notification_setting,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/GetSpaceNotificationSetting",
            ),
            self.update_space_notification_setting: self._wrap_method(
                self.update_space_notification_setting,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateSpaceNotificationSetting",
            ),
            self.create_section: self._wrap_method(
                self.create_section,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/CreateSection",
            ),
            self.delete_section: self._wrap_method(
                self.delete_section,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/DeleteSection",
            ),
            self.update_section: self._wrap_method(
                self.update_section,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/UpdateSection",
            ),
            self.list_sections: self._wrap_method(
                self.list_sections,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListSections",
            ),
            self.position_section: self._wrap_method(
                self.position_section,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/PositionSection",
            ),
            self.list_section_items: self._wrap_method(
                self.list_section_items,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ListSectionItems",
            ),
            self.move_section_item: self._wrap_method(
                self.move_section_item,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/MoveSectionItem",
            ),
            self.replace_message_cards: self._wrap_method(
                self.replace_message_cards,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=10.0,
                    multiplier=1.3,
                    predicate=retries.if_exception_type(
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=30.0,
                ),
                default_timeout=30.0,
                client_info=client_info,
                method_name="google.chat.v1.ChatService/ReplaceMessageCards",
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
    def create_message(
        self,
    ) -> Callable[
        [gc_message.CreateMessageRequest],
        Union[gc_message.Message, Awaitable[gc_message.Message]],
    ]:
        raise NotImplementedError()

    @property
    def list_messages(
        self,
    ) -> Callable[
        [message.ListMessagesRequest],
        Union[message.ListMessagesResponse, Awaitable[message.ListMessagesResponse]],
    ]:
        raise NotImplementedError()

    @property
    def list_memberships(
        self,
    ) -> Callable[
        [membership.ListMembershipsRequest],
        Union[
            membership.ListMembershipsResponse,
            Awaitable[membership.ListMembershipsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_membership(
        self,
    ) -> Callable[
        [membership.GetMembershipRequest],
        Union[membership.Membership, Awaitable[membership.Membership]],
    ]:
        raise NotImplementedError()

    @property
    def get_message(
        self,
    ) -> Callable[
        [message.GetMessageRequest], Union[message.Message, Awaitable[message.Message]]
    ]:
        raise NotImplementedError()

    @property
    def update_message(
        self,
    ) -> Callable[
        [gc_message.UpdateMessageRequest],
        Union[gc_message.Message, Awaitable[gc_message.Message]],
    ]:
        raise NotImplementedError()

    @property
    def delete_message(
        self,
    ) -> Callable[
        [message.DeleteMessageRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def search_messages(
        self,
    ) -> Callable[
        [message.SearchMessagesRequest],
        Union[
            message.SearchMessagesResponse, Awaitable[message.SearchMessagesResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_stream_message(
        self,
    ) -> Callable[
        [gc_stream_message.CreateStreamMessageRequest],
        Union[
            gc_stream_message.StreamMessage, Awaitable[gc_stream_message.StreamMessage]
        ],
    ]:
        raise NotImplementedError()

    @property
    def append_stream_message_content(
        self,
    ) -> Callable[
        [stream_message.AppendStreamMessageContentRequest],
        Union[stream_message.StreamMessage, Awaitable[stream_message.StreamMessage]],
    ]:
        raise NotImplementedError()

    @property
    def update_stream_message(
        self,
    ) -> Callable[
        [gc_stream_message.UpdateStreamMessageRequest],
        Union[
            gc_stream_message.StreamMessage, Awaitable[gc_stream_message.StreamMessage]
        ],
    ]:
        raise NotImplementedError()

    @property
    def commit_stream_message(
        self,
    ) -> Callable[
        [stream_message.CommitStreamMessageRequest],
        Union[
            stream_message.CommitStreamMessageResponse,
            Awaitable[stream_message.CommitStreamMessageResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_stream_message(
        self,
    ) -> Callable[
        [stream_message.DeleteStreamMessageRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def get_attachment(
        self,
    ) -> Callable[
        [attachment.GetAttachmentRequest],
        Union[attachment.Attachment, Awaitable[attachment.Attachment]],
    ]:
        raise NotImplementedError()

    @property
    def upload_attachment(
        self,
    ) -> Callable[
        [attachment.UploadAttachmentRequest],
        Union[
            attachment.UploadAttachmentResponse,
            Awaitable[attachment.UploadAttachmentResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_spaces(
        self,
    ) -> Callable[
        [space.ListSpacesRequest],
        Union[space.ListSpacesResponse, Awaitable[space.ListSpacesResponse]],
    ]:
        raise NotImplementedError()

    @property
    def search_spaces(
        self,
    ) -> Callable[
        [space.SearchSpacesRequest],
        Union[space.SearchSpacesResponse, Awaitable[space.SearchSpacesResponse]],
    ]:
        raise NotImplementedError()

    @property
    def get_space(
        self,
    ) -> Callable[[space.GetSpaceRequest], Union[space.Space, Awaitable[space.Space]]]:
        raise NotImplementedError()

    @property
    def create_space(
        self,
    ) -> Callable[
        [gc_space.CreateSpaceRequest], Union[gc_space.Space, Awaitable[gc_space.Space]]
    ]:
        raise NotImplementedError()

    @property
    def set_up_space(
        self,
    ) -> Callable[
        [space_setup.SetUpSpaceRequest], Union[space.Space, Awaitable[space.Space]]
    ]:
        raise NotImplementedError()

    @property
    def update_space(
        self,
    ) -> Callable[
        [gc_space.UpdateSpaceRequest], Union[gc_space.Space, Awaitable[gc_space.Space]]
    ]:
        raise NotImplementedError()

    @property
    def delete_space(
        self,
    ) -> Callable[
        [space.DeleteSpaceRequest], Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]]
    ]:
        raise NotImplementedError()

    @property
    def complete_import_space(
        self,
    ) -> Callable[
        [space.CompleteImportSpaceRequest],
        Union[
            space.CompleteImportSpaceResponse,
            Awaitable[space.CompleteImportSpaceResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def find_direct_message(
        self,
    ) -> Callable[
        [space.FindDirectMessageRequest], Union[space.Space, Awaitable[space.Space]]
    ]:
        raise NotImplementedError()

    @property
    def find_group_chats(
        self,
    ) -> Callable[
        [space.FindGroupChatsRequest],
        Union[space.FindGroupChatsResponse, Awaitable[space.FindGroupChatsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def create_membership(
        self,
    ) -> Callable[
        [gc_membership.CreateMembershipRequest],
        Union[gc_membership.Membership, Awaitable[gc_membership.Membership]],
    ]:
        raise NotImplementedError()

    @property
    def update_membership(
        self,
    ) -> Callable[
        [gc_membership.UpdateMembershipRequest],
        Union[gc_membership.Membership, Awaitable[gc_membership.Membership]],
    ]:
        raise NotImplementedError()

    @property
    def delete_membership(
        self,
    ) -> Callable[
        [membership.DeleteMembershipRequest],
        Union[membership.Membership, Awaitable[membership.Membership]],
    ]:
        raise NotImplementedError()

    @property
    def create_reaction(
        self,
    ) -> Callable[
        [gc_reaction.CreateReactionRequest],
        Union[gc_reaction.Reaction, Awaitable[gc_reaction.Reaction]],
    ]:
        raise NotImplementedError()

    @property
    def list_reactions(
        self,
    ) -> Callable[
        [reaction.ListReactionsRequest],
        Union[
            reaction.ListReactionsResponse, Awaitable[reaction.ListReactionsResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_reaction(
        self,
    ) -> Callable[
        [reaction.DeleteReactionRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def list_message_pins(
        self,
    ) -> Callable[
        [message_pin.ListMessagePinsRequest],
        Union[
            message_pin.ListMessagePinsResponse,
            Awaitable[message_pin.ListMessagePinsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_message_pin(
        self,
    ) -> Callable[
        [gc_message_pin.CreateMessagePinRequest],
        Union[gc_message_pin.MessagePin, Awaitable[gc_message_pin.MessagePin]],
    ]:
        raise NotImplementedError()

    @property
    def delete_message_pin(
        self,
    ) -> Callable[
        [message_pin.DeleteMessagePinRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def create_custom_emoji(
        self,
    ) -> Callable[
        [reaction.CreateCustomEmojiRequest],
        Union[reaction.CustomEmoji, Awaitable[reaction.CustomEmoji]],
    ]:
        raise NotImplementedError()

    @property
    def get_custom_emoji(
        self,
    ) -> Callable[
        [reaction.GetCustomEmojiRequest],
        Union[reaction.CustomEmoji, Awaitable[reaction.CustomEmoji]],
    ]:
        raise NotImplementedError()

    @property
    def list_custom_emojis(
        self,
    ) -> Callable[
        [reaction.ListCustomEmojisRequest],
        Union[
            reaction.ListCustomEmojisResponse,
            Awaitable[reaction.ListCustomEmojisResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_custom_emoji(
        self,
    ) -> Callable[
        [reaction.DeleteCustomEmojiRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def get_space_read_state(
        self,
    ) -> Callable[
        [space_read_state.GetSpaceReadStateRequest],
        Union[
            space_read_state.SpaceReadState, Awaitable[space_read_state.SpaceReadState]
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_space_read_state(
        self,
    ) -> Callable[
        [gc_space_read_state.UpdateSpaceReadStateRequest],
        Union[
            gc_space_read_state.SpaceReadState,
            Awaitable[gc_space_read_state.SpaceReadState],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_thread_read_state(
        self,
    ) -> Callable[
        [gc_thread_read_state.UpdateThreadReadStateRequest],
        Union[
            gc_thread_read_state.ThreadReadState,
            Awaitable[gc_thread_read_state.ThreadReadState],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_thread_read_state(
        self,
    ) -> Callable[
        [thread_read_state.GetThreadReadStateRequest],
        Union[
            thread_read_state.ThreadReadState,
            Awaitable[thread_read_state.ThreadReadState],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_thread(
        self,
    ) -> Callable[
        [thread.GetThreadRequest], Union[message.Thread, Awaitable[message.Thread]]
    ]:
        raise NotImplementedError()

    @property
    def update_thread(
        self,
    ) -> Callable[
        [gc_thread.UpdateThreadRequest],
        Union[message.Thread, Awaitable[message.Thread]],
    ]:
        raise NotImplementedError()

    @property
    def list_threads(
        self,
    ) -> Callable[
        [thread.ListThreadsRequest],
        Union[thread.ListThreadsResponse, Awaitable[thread.ListThreadsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def get_availability(
        self,
    ) -> Callable[
        [availability.GetAvailabilityRequest],
        Union[availability.Availability, Awaitable[availability.Availability]],
    ]:
        raise NotImplementedError()

    @property
    def mark_as_active(
        self,
    ) -> Callable[
        [availability.MarkAsActiveRequest],
        Union[availability.Availability, Awaitable[availability.Availability]],
    ]:
        raise NotImplementedError()

    @property
    def mark_as_away(
        self,
    ) -> Callable[
        [availability.MarkAsAwayRequest],
        Union[availability.Availability, Awaitable[availability.Availability]],
    ]:
        raise NotImplementedError()

    @property
    def mark_as_do_not_disturb(
        self,
    ) -> Callable[
        [availability.MarkAsDoNotDisturbRequest],
        Union[availability.Availability, Awaitable[availability.Availability]],
    ]:
        raise NotImplementedError()

    @property
    def update_availability(
        self,
    ) -> Callable[
        [gc_availability.UpdateAvailabilityRequest],
        Union[gc_availability.Availability, Awaitable[gc_availability.Availability]],
    ]:
        raise NotImplementedError()

    @property
    def get_space_event(
        self,
    ) -> Callable[
        [space_event.GetSpaceEventRequest],
        Union[space_event.SpaceEvent, Awaitable[space_event.SpaceEvent]],
    ]:
        raise NotImplementedError()

    @property
    def list_space_events(
        self,
    ) -> Callable[
        [space_event.ListSpaceEventsRequest],
        Union[
            space_event.ListSpaceEventsResponse,
            Awaitable[space_event.ListSpaceEventsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_space_notification_setting(
        self,
    ) -> Callable[
        [space_notification_setting.GetSpaceNotificationSettingRequest],
        Union[
            space_notification_setting.SpaceNotificationSetting,
            Awaitable[space_notification_setting.SpaceNotificationSetting],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_space_notification_setting(
        self,
    ) -> Callable[
        [gc_space_notification_setting.UpdateSpaceNotificationSettingRequest],
        Union[
            gc_space_notification_setting.SpaceNotificationSetting,
            Awaitable[gc_space_notification_setting.SpaceNotificationSetting],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_section(
        self,
    ) -> Callable[
        [gc_section.CreateSectionRequest],
        Union[gc_section.Section, Awaitable[gc_section.Section]],
    ]:
        raise NotImplementedError()

    @property
    def delete_section(
        self,
    ) -> Callable[
        [section.DeleteSectionRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def update_section(
        self,
    ) -> Callable[
        [gc_section.UpdateSectionRequest],
        Union[gc_section.Section, Awaitable[gc_section.Section]],
    ]:
        raise NotImplementedError()

    @property
    def list_sections(
        self,
    ) -> Callable[
        [section.ListSectionsRequest],
        Union[section.ListSectionsResponse, Awaitable[section.ListSectionsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def position_section(
        self,
    ) -> Callable[
        [section.PositionSectionRequest],
        Union[
            section.PositionSectionResponse, Awaitable[section.PositionSectionResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_section_items(
        self,
    ) -> Callable[
        [section.ListSectionItemsRequest],
        Union[
            section.ListSectionItemsResponse,
            Awaitable[section.ListSectionItemsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def move_section_item(
        self,
    ) -> Callable[
        [section.MoveSectionItemRequest],
        Union[
            section.MoveSectionItemResponse, Awaitable[section.MoveSectionItemResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def replace_message_cards(
        self,
    ) -> Callable[
        [message.ReplaceMessageCardsRequest],
        Union[
            message.ReplaceMessageCardsResponse,
            Awaitable[message.ReplaceMessageCardsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("ChatServiceTransport",)
