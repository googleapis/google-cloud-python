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

from google.cloud.bigquery_analyticshub_v1 import gapic_version as package_version
from google.cloud.bigquery_analyticshub_v1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.bigquery_analyticshub_v1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.bigquery_analyticshub_v1._compat import (
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)

_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.api_core
import google.auth  # type: ignore
import google.iam.v1.iam_policy_pb2 as iam_policy_pb2  # type: ignore
import google.iam.v1.policy_pb2 as policy_pb2  # type: ignore
import google.protobuf
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, operations_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.bigquery_analyticshub_v1.types import analyticshub

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class AnalyticsHubServiceTransport(abc.ABC):
    """Abstract transport class for AnalyticsHubService."""

    AUTH_SCOPES = (
        "https://www.googleapis.com/auth/bigquery",
        "https://www.googleapis.com/auth/cloud-platform",
    )

    DEFAULT_HOST: str = "analyticshub.googleapis.com"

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
                 The hostname to connect to (default: 'analyticshub.googleapis.com').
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
            self.list_data_exchanges: self._wrap_method(
                self.list_data_exchanges,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/ListDataExchanges",
            ),
            self.list_org_data_exchanges: self._wrap_method(
                self.list_org_data_exchanges,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/ListOrgDataExchanges",
            ),
            self.get_data_exchange: self._wrap_method(
                self.get_data_exchange,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/GetDataExchange",
            ),
            self.create_data_exchange: self._wrap_method(
                self.create_data_exchange,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/CreateDataExchange",
            ),
            self.update_data_exchange: self._wrap_method(
                self.update_data_exchange,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/UpdateDataExchange",
            ),
            self.delete_data_exchange: self._wrap_method(
                self.delete_data_exchange,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/DeleteDataExchange",
            ),
            self.list_listings: self._wrap_method(
                self.list_listings,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/ListListings",
            ),
            self.get_listing: self._wrap_method(
                self.get_listing,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/GetListing",
            ),
            self.create_listing: self._wrap_method(
                self.create_listing,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/CreateListing",
            ),
            self.update_listing: self._wrap_method(
                self.update_listing,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/UpdateListing",
            ),
            self.delete_listing: self._wrap_method(
                self.delete_listing,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/DeleteListing",
            ),
            self.subscribe_listing: self._wrap_method(
                self.subscribe_listing,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/SubscribeListing",
            ),
            self.subscribe_data_exchange: self._wrap_method(
                self.subscribe_data_exchange,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/SubscribeDataExchange",
            ),
            self.refresh_subscription: self._wrap_method(
                self.refresh_subscription,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/RefreshSubscription",
            ),
            self.get_subscription: self._wrap_method(
                self.get_subscription,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/GetSubscription",
            ),
            self.list_subscriptions: self._wrap_method(
                self.list_subscriptions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/ListSubscriptions",
            ),
            self.list_shared_resource_subscriptions: self._wrap_method(
                self.list_shared_resource_subscriptions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/ListSharedResourceSubscriptions",
            ),
            self.revoke_subscription: self._wrap_method(
                self.revoke_subscription,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/RevokeSubscription",
            ),
            self.delete_subscription: self._wrap_method(
                self.delete_subscription,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/DeleteSubscription",
            ),
            self.get_iam_policy: self._wrap_method(
                self.get_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/GetIamPolicy",
            ),
            self.set_iam_policy: self._wrap_method(
                self.set_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/SetIamPolicy",
            ),
            self.test_iam_permissions: self._wrap_method(
                self.test_iam_permissions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/TestIamPermissions",
            ),
            self.create_query_template: self._wrap_method(
                self.create_query_template,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/CreateQueryTemplate",
            ),
            self.get_query_template: self._wrap_method(
                self.get_query_template,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/GetQueryTemplate",
            ),
            self.list_query_templates: self._wrap_method(
                self.list_query_templates,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/ListQueryTemplates",
            ),
            self.update_query_template: self._wrap_method(
                self.update_query_template,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/UpdateQueryTemplate",
            ),
            self.delete_query_template: self._wrap_method(
                self.delete_query_template,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/DeleteQueryTemplate",
            ),
            self.submit_query_template: self._wrap_method(
                self.submit_query_template,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/SubmitQueryTemplate",
            ),
            self.approve_query_template: self._wrap_method(
                self.approve_query_template,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.bigquery.analyticshub.v1.AnalyticsHubService/ApproveQueryTemplate",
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
    def list_data_exchanges(
        self,
    ) -> Callable[
        [analyticshub.ListDataExchangesRequest],
        Union[
            analyticshub.ListDataExchangesResponse,
            Awaitable[analyticshub.ListDataExchangesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_org_data_exchanges(
        self,
    ) -> Callable[
        [analyticshub.ListOrgDataExchangesRequest],
        Union[
            analyticshub.ListOrgDataExchangesResponse,
            Awaitable[analyticshub.ListOrgDataExchangesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_data_exchange(
        self,
    ) -> Callable[
        [analyticshub.GetDataExchangeRequest],
        Union[analyticshub.DataExchange, Awaitable[analyticshub.DataExchange]],
    ]:
        raise NotImplementedError()

    @property
    def create_data_exchange(
        self,
    ) -> Callable[
        [analyticshub.CreateDataExchangeRequest],
        Union[analyticshub.DataExchange, Awaitable[analyticshub.DataExchange]],
    ]:
        raise NotImplementedError()

    @property
    def update_data_exchange(
        self,
    ) -> Callable[
        [analyticshub.UpdateDataExchangeRequest],
        Union[analyticshub.DataExchange, Awaitable[analyticshub.DataExchange]],
    ]:
        raise NotImplementedError()

    @property
    def delete_data_exchange(
        self,
    ) -> Callable[
        [analyticshub.DeleteDataExchangeRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def list_listings(
        self,
    ) -> Callable[
        [analyticshub.ListListingsRequest],
        Union[
            analyticshub.ListListingsResponse,
            Awaitable[analyticshub.ListListingsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_listing(
        self,
    ) -> Callable[
        [analyticshub.GetListingRequest],
        Union[analyticshub.Listing, Awaitable[analyticshub.Listing]],
    ]:
        raise NotImplementedError()

    @property
    def create_listing(
        self,
    ) -> Callable[
        [analyticshub.CreateListingRequest],
        Union[analyticshub.Listing, Awaitable[analyticshub.Listing]],
    ]:
        raise NotImplementedError()

    @property
    def update_listing(
        self,
    ) -> Callable[
        [analyticshub.UpdateListingRequest],
        Union[analyticshub.Listing, Awaitable[analyticshub.Listing]],
    ]:
        raise NotImplementedError()

    @property
    def delete_listing(
        self,
    ) -> Callable[
        [analyticshub.DeleteListingRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def subscribe_listing(
        self,
    ) -> Callable[
        [analyticshub.SubscribeListingRequest],
        Union[
            analyticshub.SubscribeListingResponse,
            Awaitable[analyticshub.SubscribeListingResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def subscribe_data_exchange(
        self,
    ) -> Callable[
        [analyticshub.SubscribeDataExchangeRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def refresh_subscription(
        self,
    ) -> Callable[
        [analyticshub.RefreshSubscriptionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_subscription(
        self,
    ) -> Callable[
        [analyticshub.GetSubscriptionRequest],
        Union[analyticshub.Subscription, Awaitable[analyticshub.Subscription]],
    ]:
        raise NotImplementedError()

    @property
    def list_subscriptions(
        self,
    ) -> Callable[
        [analyticshub.ListSubscriptionsRequest],
        Union[
            analyticshub.ListSubscriptionsResponse,
            Awaitable[analyticshub.ListSubscriptionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_shared_resource_subscriptions(
        self,
    ) -> Callable[
        [analyticshub.ListSharedResourceSubscriptionsRequest],
        Union[
            analyticshub.ListSharedResourceSubscriptionsResponse,
            Awaitable[analyticshub.ListSharedResourceSubscriptionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def revoke_subscription(
        self,
    ) -> Callable[
        [analyticshub.RevokeSubscriptionRequest],
        Union[
            analyticshub.RevokeSubscriptionResponse,
            Awaitable[analyticshub.RevokeSubscriptionResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def delete_subscription(
        self,
    ) -> Callable[
        [analyticshub.DeleteSubscriptionRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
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
    def set_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.SetIamPolicyRequest],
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
    def create_query_template(
        self,
    ) -> Callable[
        [analyticshub.CreateQueryTemplateRequest],
        Union[analyticshub.QueryTemplate, Awaitable[analyticshub.QueryTemplate]],
    ]:
        raise NotImplementedError()

    @property
    def get_query_template(
        self,
    ) -> Callable[
        [analyticshub.GetQueryTemplateRequest],
        Union[analyticshub.QueryTemplate, Awaitable[analyticshub.QueryTemplate]],
    ]:
        raise NotImplementedError()

    @property
    def list_query_templates(
        self,
    ) -> Callable[
        [analyticshub.ListQueryTemplatesRequest],
        Union[
            analyticshub.ListQueryTemplatesResponse,
            Awaitable[analyticshub.ListQueryTemplatesResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_query_template(
        self,
    ) -> Callable[
        [analyticshub.UpdateQueryTemplateRequest],
        Union[analyticshub.QueryTemplate, Awaitable[analyticshub.QueryTemplate]],
    ]:
        raise NotImplementedError()

    @property
    def delete_query_template(
        self,
    ) -> Callable[
        [analyticshub.DeleteQueryTemplateRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def submit_query_template(
        self,
    ) -> Callable[
        [analyticshub.SubmitQueryTemplateRequest],
        Union[analyticshub.QueryTemplate, Awaitable[analyticshub.QueryTemplate]],
    ]:
        raise NotImplementedError()

    @property
    def approve_query_template(
        self,
    ) -> Callable[
        [analyticshub.ApproveQueryTemplateRequest],
        Union[analyticshub.QueryTemplate, Awaitable[analyticshub.QueryTemplate]],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("AnalyticsHubServiceTransport",)
