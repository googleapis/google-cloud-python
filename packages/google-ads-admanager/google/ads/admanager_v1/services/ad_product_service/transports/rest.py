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
import dataclasses
import json  # type: ignore
import logging
import warnings
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import google.protobuf
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, rest_helpers, rest_streaming
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.transport.requests import AuthorizedSession  # type: ignore
from google.longrunning import operations_pb2  # type: ignore
from google.protobuf import json_format
from requests import __version__ as requests_version

from google.ads.admanager_v1._compat import trace_http_request, transcode_request
from google.ads.admanager_v1.types import ad_product_messages, ad_product_service

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseAdProductServiceRestTransport

try:
    OptionalRetry = Union[retries.Retry, gapic_v1.method._MethodDefault, None]
except AttributeError:  # pragma: NO COVER
    OptionalRetry = Union[retries.Retry, object, None]  # type: ignore

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = logging.getLogger(__name__)

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=BASE_DEFAULT_CLIENT_INFO.gapic_version,
    grpc_version=None,
    rest_version=f"requests@{requests_version}",
)

DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class AdProductServiceRestInterceptor:
    """Interceptor for AdProductService.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the AdProductServiceRestTransport.

    .. code-block:: python
        class MyCustomAdProductServiceInterceptor(AdProductServiceRestInterceptor):
            def pre_batch_archive_ad_products(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_archive_ad_products(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_create_ad_products(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_create_ad_products(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_unarchive_ad_products(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_unarchive_ad_products(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_update_ad_products(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_update_ad_products(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_ad_product(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_ad_product(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_ad_product(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_ad_product(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ad_products(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ad_products(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_ad_product(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_ad_product(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = AdProductServiceRestTransport(interceptor=MyCustomAdProductServiceInterceptor())
        client = AdProductServiceClient(transport=transport)


    """

    def pre_batch_archive_ad_products(
        self,
        request: ad_product_service.BatchArchiveAdProductsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchArchiveAdProductsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_archive_ad_products

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_batch_archive_ad_products(
        self, response: ad_product_service.BatchArchiveAdProductsResponse
    ) -> ad_product_service.BatchArchiveAdProductsResponse:
        """Post-rpc interceptor for batch_archive_ad_products

        DEPRECATED. Please use the `post_batch_archive_ad_products_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_batch_archive_ad_products` interceptor runs
        before the `post_batch_archive_ad_products_with_metadata` interceptor.
        """
        return response

    def post_batch_archive_ad_products_with_metadata(
        self,
        response: ad_product_service.BatchArchiveAdProductsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchArchiveAdProductsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_archive_ad_products

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_batch_archive_ad_products_with_metadata`
        interceptor in new development instead of the `post_batch_archive_ad_products` interceptor.
        When both interceptors are used, this `post_batch_archive_ad_products_with_metadata` interceptor runs after the
        `post_batch_archive_ad_products` interceptor. The (possibly modified) response returned by
        `post_batch_archive_ad_products` will be passed to
        `post_batch_archive_ad_products_with_metadata`.
        """
        return response, metadata

    def pre_batch_create_ad_products(
        self,
        request: ad_product_service.BatchCreateAdProductsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchCreateAdProductsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_create_ad_products

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_batch_create_ad_products(
        self, response: ad_product_service.BatchCreateAdProductsResponse
    ) -> ad_product_service.BatchCreateAdProductsResponse:
        """Post-rpc interceptor for batch_create_ad_products

        DEPRECATED. Please use the `post_batch_create_ad_products_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_batch_create_ad_products` interceptor runs
        before the `post_batch_create_ad_products_with_metadata` interceptor.
        """
        return response

    def post_batch_create_ad_products_with_metadata(
        self,
        response: ad_product_service.BatchCreateAdProductsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchCreateAdProductsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_create_ad_products

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_batch_create_ad_products_with_metadata`
        interceptor in new development instead of the `post_batch_create_ad_products` interceptor.
        When both interceptors are used, this `post_batch_create_ad_products_with_metadata` interceptor runs after the
        `post_batch_create_ad_products` interceptor. The (possibly modified) response returned by
        `post_batch_create_ad_products` will be passed to
        `post_batch_create_ad_products_with_metadata`.
        """
        return response, metadata

    def pre_batch_unarchive_ad_products(
        self,
        request: ad_product_service.BatchUnarchiveAdProductsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchUnarchiveAdProductsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_unarchive_ad_products

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_batch_unarchive_ad_products(
        self, response: ad_product_service.BatchUnarchiveAdProductsResponse
    ) -> ad_product_service.BatchUnarchiveAdProductsResponse:
        """Post-rpc interceptor for batch_unarchive_ad_products

        DEPRECATED. Please use the `post_batch_unarchive_ad_products_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_batch_unarchive_ad_products` interceptor runs
        before the `post_batch_unarchive_ad_products_with_metadata` interceptor.
        """
        return response

    def post_batch_unarchive_ad_products_with_metadata(
        self,
        response: ad_product_service.BatchUnarchiveAdProductsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchUnarchiveAdProductsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_unarchive_ad_products

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_batch_unarchive_ad_products_with_metadata`
        interceptor in new development instead of the `post_batch_unarchive_ad_products` interceptor.
        When both interceptors are used, this `post_batch_unarchive_ad_products_with_metadata` interceptor runs after the
        `post_batch_unarchive_ad_products` interceptor. The (possibly modified) response returned by
        `post_batch_unarchive_ad_products` will be passed to
        `post_batch_unarchive_ad_products_with_metadata`.
        """
        return response, metadata

    def pre_batch_update_ad_products(
        self,
        request: ad_product_service.BatchUpdateAdProductsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchUpdateAdProductsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_update_ad_products

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_batch_update_ad_products(
        self, response: ad_product_service.BatchUpdateAdProductsResponse
    ) -> ad_product_service.BatchUpdateAdProductsResponse:
        """Post-rpc interceptor for batch_update_ad_products

        DEPRECATED. Please use the `post_batch_update_ad_products_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_batch_update_ad_products` interceptor runs
        before the `post_batch_update_ad_products_with_metadata` interceptor.
        """
        return response

    def post_batch_update_ad_products_with_metadata(
        self,
        response: ad_product_service.BatchUpdateAdProductsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.BatchUpdateAdProductsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_update_ad_products

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_batch_update_ad_products_with_metadata`
        interceptor in new development instead of the `post_batch_update_ad_products` interceptor.
        When both interceptors are used, this `post_batch_update_ad_products_with_metadata` interceptor runs after the
        `post_batch_update_ad_products` interceptor. The (possibly modified) response returned by
        `post_batch_update_ad_products` will be passed to
        `post_batch_update_ad_products_with_metadata`.
        """
        return response, metadata

    def pre_create_ad_product(
        self,
        request: ad_product_service.CreateAdProductRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.CreateAdProductRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_ad_product

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_create_ad_product(
        self, response: ad_product_messages.AdProduct
    ) -> ad_product_messages.AdProduct:
        """Post-rpc interceptor for create_ad_product

        DEPRECATED. Please use the `post_create_ad_product_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_create_ad_product` interceptor runs
        before the `post_create_ad_product_with_metadata` interceptor.
        """
        return response

    def post_create_ad_product_with_metadata(
        self,
        response: ad_product_messages.AdProduct,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[ad_product_messages.AdProduct, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for create_ad_product

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_create_ad_product_with_metadata`
        interceptor in new development instead of the `post_create_ad_product` interceptor.
        When both interceptors are used, this `post_create_ad_product_with_metadata` interceptor runs after the
        `post_create_ad_product` interceptor. The (possibly modified) response returned by
        `post_create_ad_product` will be passed to
        `post_create_ad_product_with_metadata`.
        """
        return response, metadata

    def pre_get_ad_product(
        self,
        request: ad_product_service.GetAdProductRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.GetAdProductRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_ad_product

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_get_ad_product(
        self, response: ad_product_messages.AdProduct
    ) -> ad_product_messages.AdProduct:
        """Post-rpc interceptor for get_ad_product

        DEPRECATED. Please use the `post_get_ad_product_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_get_ad_product` interceptor runs
        before the `post_get_ad_product_with_metadata` interceptor.
        """
        return response

    def post_get_ad_product_with_metadata(
        self,
        response: ad_product_messages.AdProduct,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[ad_product_messages.AdProduct, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_ad_product

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_get_ad_product_with_metadata`
        interceptor in new development instead of the `post_get_ad_product` interceptor.
        When both interceptors are used, this `post_get_ad_product_with_metadata` interceptor runs after the
        `post_get_ad_product` interceptor. The (possibly modified) response returned by
        `post_get_ad_product` will be passed to
        `post_get_ad_product_with_metadata`.
        """
        return response, metadata

    def pre_list_ad_products(
        self,
        request: ad_product_service.ListAdProductsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.ListAdProductsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ad_products

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_list_ad_products(
        self, response: ad_product_service.ListAdProductsResponse
    ) -> ad_product_service.ListAdProductsResponse:
        """Post-rpc interceptor for list_ad_products

        DEPRECATED. Please use the `post_list_ad_products_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_list_ad_products` interceptor runs
        before the `post_list_ad_products_with_metadata` interceptor.
        """
        return response

    def post_list_ad_products_with_metadata(
        self,
        response: ad_product_service.ListAdProductsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.ListAdProductsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ad_products

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_list_ad_products_with_metadata`
        interceptor in new development instead of the `post_list_ad_products` interceptor.
        When both interceptors are used, this `post_list_ad_products_with_metadata` interceptor runs after the
        `post_list_ad_products` interceptor. The (possibly modified) response returned by
        `post_list_ad_products` will be passed to
        `post_list_ad_products_with_metadata`.
        """
        return response, metadata

    def pre_update_ad_product(
        self,
        request: ad_product_service.UpdateAdProductRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        ad_product_service.UpdateAdProductRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_ad_product

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_update_ad_product(
        self, response: ad_product_messages.AdProduct
    ) -> ad_product_messages.AdProduct:
        """Post-rpc interceptor for update_ad_product

        DEPRECATED. Please use the `post_update_ad_product_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code. This `post_update_ad_product` interceptor runs
        before the `post_update_ad_product_with_metadata` interceptor.
        """
        return response

    def post_update_ad_product_with_metadata(
        self,
        response: ad_product_messages.AdProduct,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[ad_product_messages.AdProduct, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for update_ad_product

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AdProductService server but before it is returned to user code.

        We recommend only using this `post_update_ad_product_with_metadata`
        interceptor in new development instead of the `post_update_ad_product` interceptor.
        When both interceptors are used, this `post_update_ad_product_with_metadata` interceptor runs after the
        `post_update_ad_product` interceptor. The (possibly modified) response returned by
        `post_update_ad_product` will be passed to
        `post_update_ad_product_with_metadata`.
        """
        return response, metadata

    def pre_cancel_operation(
        self,
        request: operations_pb2.CancelOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.CancelOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_cancel_operation(self, response: None) -> None:
        """Post-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code.
        """
        return response

    def pre_get_operation(
        self,
        request: operations_pb2.GetOperationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        operations_pb2.GetOperationRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_operation

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AdProductService server.
        """
        return request, metadata

    def post_get_operation(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for get_operation

        Override in a subclass to manipulate the response
        after it is returned by the AdProductService server but before
        it is returned to user code.
        """
        return response


@dataclasses.dataclass
class AdProductServiceRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: AdProductServiceRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class AdProductServiceRestTransport(_BaseAdProductServiceRestTransport):
    """REST backend synchronous transport for AdProductService.

    Provides methods for handling ``AdProduct`` objects.

    This class defines the same methods as the primary client, so the
    primary client can load the underlying transport implementation
    and call it.

    It sends JSON representations of protocol buffers over HTTP/1.1
    """

    def __init__(
        self,
        *,
        host: str = "admanager.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        client_cert_source_for_mtls: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        url_scheme: str = "https",
        interceptor: Optional[AdProductServiceRestInterceptor] = None,
        api_audience: Optional[str] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
        **kwargs,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'admanager.googleapis.com').
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.

            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is ignored if ``channel`` is provided. This argument will be
                removed in the next major version of this library.
            scopes (Optional(Sequence[str])): A list of scopes. This argument is
                ignored if ``channel`` is provided.
            client_cert_source_for_mtls (Callable[[], Tuple[bytes, bytes]]): Client
                certificate to configure mutual TLS HTTP channel. It is ignored
                if ``channel`` is provided.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you are developing
                your own client library.
            always_use_jwt_access (Optional[bool]): Whether self signed JWT should
                be used for service account credentials.
            url_scheme: the protocol scheme for the API endpoint.  Normally
                "https", but for testing or local servers,
                "http" can be specified.
            interceptor (Optional[AdProductServiceRestInterceptor]): Interceptor used
                to manipulate requests, request metadata, and responses.
            api_audience (Optional[str]): The intended audience for the API calls
                to the service that will be set when using certain 3rd party
                authentication flows. Audience is typically a resource identifier.
                If not set, the host value will be used as a default.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.
        """
        # Run the base constructor
        # TODO(yon-mg): resolve other ctor params i.e. scopes, quota, etc.
        # TODO: When custom host (api_endpoint) is set, `scopes` must *also* be set on the
        # credentials object
        super().__init__(
            host=host,
            credentials=credentials,
            client_info=client_info,
            always_use_jwt_access=always_use_jwt_access,
            url_scheme=url_scheme,
            api_audience=api_audience,
            client_options=client_options,
            **kwargs,
        )
        self._session = AuthorizedSession(
            self._credentials, default_host=self.DEFAULT_HOST
        )
        if client_cert_source_for_mtls:
            self._session.configure_mtls_channel(client_cert_source_for_mtls)
        self._interceptor = interceptor or AdProductServiceRestInterceptor()
        self._prep_wrapped_messages(client_info)

    class _BatchArchiveAdProducts(
        _BaseAdProductServiceRestTransport._BaseBatchArchiveAdProducts,
        AdProductServiceRestStub,
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.BatchArchiveAdProducts")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.BatchArchiveAdProductsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_service.BatchArchiveAdProductsResponse:
            r"""Call the batch archive ad products method over HTTP.

            Args:
                request (~.ad_product_service.BatchArchiveAdProductsRequest):
                    The request object. Request object for ``BatchArchiveAdProducts`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ad_product_service.BatchArchiveAdProductsResponse:
                    Response object for ``BatchArchiveAdProducts`` method.
            """

            http_options = _BaseAdProductServiceRestTransport._BaseBatchArchiveAdProducts._get_http_options()
            request, metadata = self._interceptor.pre_batch_archive_ad_products(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseBatchArchiveAdProducts,
                    "_BaseBatchArchiveAdProducts__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.BatchArchiveAdProducts",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchArchiveAdProducts",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AdProductServiceRestTransport._BatchArchiveAdProducts._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    body,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_service.BatchArchiveAdProductsResponse()
            pb_resp = ad_product_service.BatchArchiveAdProductsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_archive_ad_products(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_batch_archive_ad_products_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        ad_product_service.BatchArchiveAdProductsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.batch_archive_ad_products",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchArchiveAdProducts",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchCreateAdProducts(
        _BaseAdProductServiceRestTransport._BaseBatchCreateAdProducts,
        AdProductServiceRestStub,
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.BatchCreateAdProducts")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.BatchCreateAdProductsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_service.BatchCreateAdProductsResponse:
            r"""Call the batch create ad products method over HTTP.

            Args:
                request (~.ad_product_service.BatchCreateAdProductsRequest):
                    The request object. Request object for ``BatchCreateAdProducts`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ad_product_service.BatchCreateAdProductsResponse:
                    Response object for ``BatchCreateAdProducts`` method.
            """

            http_options = _BaseAdProductServiceRestTransport._BaseBatchCreateAdProducts._get_http_options()
            request, metadata = self._interceptor.pre_batch_create_ad_products(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseBatchCreateAdProducts,
                    "_BaseBatchCreateAdProducts__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.BatchCreateAdProducts",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchCreateAdProducts",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AdProductServiceRestTransport._BatchCreateAdProducts._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    body,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_service.BatchCreateAdProductsResponse()
            pb_resp = ad_product_service.BatchCreateAdProductsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_create_ad_products(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_batch_create_ad_products_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        ad_product_service.BatchCreateAdProductsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.batch_create_ad_products",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchCreateAdProducts",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchUnarchiveAdProducts(
        _BaseAdProductServiceRestTransport._BaseBatchUnarchiveAdProducts,
        AdProductServiceRestStub,
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.BatchUnarchiveAdProducts")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.BatchUnarchiveAdProductsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_service.BatchUnarchiveAdProductsResponse:
            r"""Call the batch unarchive ad
            products method over HTTP.

                Args:
                    request (~.ad_product_service.BatchUnarchiveAdProductsRequest):
                        The request object. Request object for ``BatchUnarchiveAdProducts`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.ad_product_service.BatchUnarchiveAdProductsResponse:
                        Response object for ``BatchUnarchiveAdProducts`` method.
            """

            http_options = _BaseAdProductServiceRestTransport._BaseBatchUnarchiveAdProducts._get_http_options()
            request, metadata = self._interceptor.pre_batch_unarchive_ad_products(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseBatchUnarchiveAdProducts,
                    "_BaseBatchUnarchiveAdProducts__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.BatchUnarchiveAdProducts",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchUnarchiveAdProducts",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AdProductServiceRestTransport._BatchUnarchiveAdProducts._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    body,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_service.BatchUnarchiveAdProductsResponse()
            pb_resp = ad_product_service.BatchUnarchiveAdProductsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_unarchive_ad_products(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_batch_unarchive_ad_products_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        ad_product_service.BatchUnarchiveAdProductsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.batch_unarchive_ad_products",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchUnarchiveAdProducts",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchUpdateAdProducts(
        _BaseAdProductServiceRestTransport._BaseBatchUpdateAdProducts,
        AdProductServiceRestStub,
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.BatchUpdateAdProducts")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.BatchUpdateAdProductsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_service.BatchUpdateAdProductsResponse:
            r"""Call the batch update ad products method over HTTP.

            Args:
                request (~.ad_product_service.BatchUpdateAdProductsRequest):
                    The request object. Request object for ``BatchUpdateAdProducts`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ad_product_service.BatchUpdateAdProductsResponse:
                    Response object for ``BatchUpdateAdProducts`` method.
            """

            http_options = _BaseAdProductServiceRestTransport._BaseBatchUpdateAdProducts._get_http_options()
            request, metadata = self._interceptor.pre_batch_update_ad_products(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseBatchUpdateAdProducts,
                    "_BaseBatchUpdateAdProducts__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.BatchUpdateAdProducts",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchUpdateAdProducts",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                AdProductServiceRestTransport._BatchUpdateAdProducts._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    body,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_service.BatchUpdateAdProductsResponse()
            pb_resp = ad_product_service.BatchUpdateAdProductsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_update_ad_products(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_batch_update_ad_products_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        ad_product_service.BatchUpdateAdProductsResponse.to_json(
                            response
                        )
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.batch_update_ad_products",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "BatchUpdateAdProducts",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateAdProduct(
        _BaseAdProductServiceRestTransport._BaseCreateAdProduct,
        AdProductServiceRestStub,
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.CreateAdProduct")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.CreateAdProductRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_messages.AdProduct:
            r"""Call the create ad product method over HTTP.

            Args:
                request (~.ad_product_service.CreateAdProductRequest):
                    The request object. Request object for ``CreateAdProduct`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ad_product_messages.AdProduct:
                    The ``AdProduct`` resource represents packaged inventory
                the publisher is selling.

            """

            http_options = _BaseAdProductServiceRestTransport._BaseCreateAdProduct._get_http_options()
            request, metadata = self._interceptor.pre_create_ad_product(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseCreateAdProduct,
                    "_BaseCreateAdProduct__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.CreateAdProduct",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "CreateAdProduct",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AdProductServiceRestTransport._CreateAdProduct._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_messages.AdProduct()
            pb_resp = ad_product_messages.AdProduct.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_ad_product(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_ad_product_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = ad_product_messages.AdProduct.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.create_ad_product",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "CreateAdProduct",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetAdProduct(
        _BaseAdProductServiceRestTransport._BaseGetAdProduct, AdProductServiceRestStub
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.GetAdProduct")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.GetAdProductRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_messages.AdProduct:
            r"""Call the get ad product method over HTTP.

            Args:
                request (~.ad_product_service.GetAdProductRequest):
                    The request object. Request object for ``GetAdProduct`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ad_product_messages.AdProduct:
                    The ``AdProduct`` resource represents packaged inventory
                the publisher is selling.

            """

            http_options = (
                _BaseAdProductServiceRestTransport._BaseGetAdProduct._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_ad_product(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseGetAdProduct,
                    "_BaseGetAdProduct__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.GetAdProduct",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "GetAdProduct",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AdProductServiceRestTransport._GetAdProduct._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_messages.AdProduct()
            pb_resp = ad_product_messages.AdProduct.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_ad_product(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_ad_product_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = ad_product_messages.AdProduct.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.get_ad_product",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "GetAdProduct",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAdProducts(
        _BaseAdProductServiceRestTransport._BaseListAdProducts, AdProductServiceRestStub
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.ListAdProducts")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.ListAdProductsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_service.ListAdProductsResponse:
            r"""Call the list ad products method over HTTP.

            Args:
                request (~.ad_product_service.ListAdProductsRequest):
                    The request object. Request object for ``ListAdProducts`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ad_product_service.ListAdProductsResponse:
                    Response object for ``ListAdProductsRequest`` containing
                matching ``AdProduct`` objects.

            """

            http_options = _BaseAdProductServiceRestTransport._BaseListAdProducts._get_http_options()
            request, metadata = self._interceptor.pre_list_ad_products(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseListAdProducts,
                    "_BaseListAdProducts__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.ListAdProducts",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "ListAdProducts",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AdProductServiceRestTransport._ListAdProducts._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_service.ListAdProductsResponse()
            pb_resp = ad_product_service.ListAdProductsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ad_products(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_ad_products_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        ad_product_service.ListAdProductsResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.list_ad_products",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "ListAdProducts",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdateAdProduct(
        _BaseAdProductServiceRestTransport._BaseUpdateAdProduct,
        AdProductServiceRestStub,
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.UpdateAdProduct")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: ad_product_service.UpdateAdProductRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> ad_product_messages.AdProduct:
            r"""Call the update ad product method over HTTP.

            Args:
                request (~.ad_product_service.UpdateAdProductRequest):
                    The request object. Request object for ``UpdateAdProduct`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.ad_product_messages.AdProduct:
                    The ``AdProduct`` resource represents packaged inventory
                the publisher is selling.

            """

            http_options = _BaseAdProductServiceRestTransport._BaseUpdateAdProduct._get_http_options()
            request, metadata = self._interceptor.pre_update_ad_product(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseUpdateAdProduct,
                    "_BaseUpdateAdProduct__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=True,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = type(request).to_json(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.UpdateAdProduct",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "UpdateAdProduct",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AdProductServiceRestTransport._UpdateAdProduct._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                body,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = ad_product_messages.AdProduct()
            pb_resp = ad_product_messages.AdProduct.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_ad_product(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_update_ad_product_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = ad_product_messages.AdProduct.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceClient.update_ad_product",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "UpdateAdProduct",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def batch_archive_ad_products(
        self,
    ) -> Callable[
        [ad_product_service.BatchArchiveAdProductsRequest],
        ad_product_service.BatchArchiveAdProductsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchArchiveAdProducts(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_create_ad_products(
        self,
    ) -> Callable[
        [ad_product_service.BatchCreateAdProductsRequest],
        ad_product_service.BatchCreateAdProductsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchCreateAdProducts(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_unarchive_ad_products(
        self,
    ) -> Callable[
        [ad_product_service.BatchUnarchiveAdProductsRequest],
        ad_product_service.BatchUnarchiveAdProductsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchUnarchiveAdProducts(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_update_ad_products(
        self,
    ) -> Callable[
        [ad_product_service.BatchUpdateAdProductsRequest],
        ad_product_service.BatchUpdateAdProductsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchUpdateAdProducts(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_ad_product(
        self,
    ) -> Callable[
        [ad_product_service.CreateAdProductRequest], ad_product_messages.AdProduct
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateAdProduct(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_ad_product(
        self,
    ) -> Callable[
        [ad_product_service.GetAdProductRequest], ad_product_messages.AdProduct
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAdProduct(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ad_products(
        self,
    ) -> Callable[
        [ad_product_service.ListAdProductsRequest],
        ad_product_service.ListAdProductsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAdProducts(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_ad_product(
        self,
    ) -> Callable[
        [ad_product_service.UpdateAdProductRequest], ad_product_messages.AdProduct
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdateAdProduct(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def cancel_operation(self):
        return self._CancelOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _CancelOperation(
        _BaseAdProductServiceRestTransport._BaseCancelOperation,
        AdProductServiceRestStub,
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.CancelOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.CancelOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> None:
            r"""Call the cancel operation method over HTTP.

            Args:
                request (operations_pb2.CancelOperationRequest):
                    The request object for CancelOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.
            """

            http_options = _BaseAdProductServiceRestTransport._BaseCancelOperation._get_http_options()
            request, metadata = self._interceptor.pre_cancel_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseCancelOperation,
                    "_BaseCancelOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.CancelOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "CancelOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AdProductServiceRestTransport._CancelOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            return self._interceptor.post_cancel_operation(None)

    @property
    def get_operation(self):
        return self._GetOperation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    class _GetOperation(
        _BaseAdProductServiceRestTransport._BaseGetOperation, AdProductServiceRestStub
    ):
        def __hash__(self):
            return hash("AdProductServiceRestTransport.GetOperation")

        @staticmethod
        def _get_response(
            host,
            metadata,
            query_params,
            session,
            timeout,
            transcoded_request,
            body=None,
            client_options=None,
            url_template=None,
        ):
            """Execute the HTTP request over the transport session with
            OpenTelemetry tracing and metadata propagation."""

            uri = transcoded_request["uri"]
            method = transcoded_request["method"]
            headers = dict(metadata)
            headers["Content-Type"] = "application/json"
            url = "{host}{uri}".format(host=host, uri=uri)

            with trace_http_request(
                client_options=client_options,
                method=method,
                url=url,
                url_template=url_template,
                headers=headers,
                body=body,
            ) as trace_ctx:
                response = getattr(session, method)(
                    url,
                    timeout=timeout,
                    headers=headers,
                    params=rest_helpers.flatten_query_params(query_params, strict=True),
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: operations_pb2.GetOperationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> operations_pb2.Operation:
            r"""Call the get operation method over HTTP.

            Args:
                request (operations_pb2.GetOperationRequest):
                    The request object for GetOperation method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                operations_pb2.Operation: Response from GetOperation method.
            """

            http_options = (
                _BaseAdProductServiceRestTransport._BaseGetOperation._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_operation(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAdProductServiceRestTransport._BaseGetOperation,
                    "_BaseGetOperation__REQUIRED_FIELDS_DEFAULT_VALUES",
                    None,
                ),
                rest_numeric_enums=False,
            )

            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                request_url = "{host}{uri}".format(
                    host=self._host, uri=transcoded_request["uri"]
                )
                method = transcoded_request["method"]
                try:
                    request_payload = json_format.MessageToJson(request)
                except:
                    request_payload = None
                http_request = {
                    "payload": request_payload,
                    "requestMethod": method,
                    "requestUrl": request_url,
                    "headers": dict(metadata),
                }
                _LOGGER.debug(
                    f"Sending request for google.ads.admanager_v1.AdProductServiceClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "GetOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AdProductServiceRestTransport._GetOperation._get_response(
                self._host,
                metadata,
                query_params,
                self._session,
                timeout,
                transcoded_request,
                client_options=getattr(self, "_client_options", None),
                url_template=http_options[0].get("uri") if http_options else None,
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            content = response.content.decode("utf-8")
            resp = operations_pb2.Operation()
            resp = json_format.Parse(content, resp)
            resp = self._interceptor.post_get_operation(resp)
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = json_format.MessageToJson(resp)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.AdProductServiceAsyncClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.AdProductService",
                        "rpcName": "GetOperation",
                        "httpResponse": http_response,
                        "metadata": http_response["headers"],
                    },
                )
            return resp

    @property
    def kind(self) -> str:
        return "rest"

    def close(self):
        self._session.close()


__all__ = ("AdProductServiceRestTransport",)
