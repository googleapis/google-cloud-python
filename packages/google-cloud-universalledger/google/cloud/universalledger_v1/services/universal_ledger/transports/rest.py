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
from google.cloud.location import locations_pb2  # type: ignore
from google.protobuf import json_format
from requests import __version__ as requests_version

from google.cloud.universalledger_v1._compat import (
    trace_http_request,
    transcode_request,
)
from google.cloud.universalledger_v1.types import universalledger

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseUniversalLedgerRestTransport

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


class UniversalLedgerRestInterceptor:
    """Interceptor for UniversalLedger.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the UniversalLedgerRestTransport.

    .. code-block:: python
        class MyCustomUniversalLedgerInterceptor(UniversalLedgerRestInterceptor):
            def pre_get_endpoint(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_endpoint(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_endpoints(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_endpoints(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_query_account(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_query_account(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_query_data(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_query_data(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_query_transaction_state(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_query_transaction_state(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_submit_operational_transaction(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_submit_operational_transaction(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_submit_transaction(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_submit_transaction(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = UniversalLedgerRestTransport(interceptor=MyCustomUniversalLedgerInterceptor())
        client = UniversalLedgerClient(transport=transport)


    """

    def pre_get_endpoint(
        self,
        request: universalledger.GetEndpointRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.GetEndpointRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for get_endpoint

        Override in a subclass to manipulate the request or metadata
        before they are sent to the UniversalLedger server.
        """
        return request, metadata

    def post_get_endpoint(
        self, response: universalledger.Endpoint
    ) -> universalledger.Endpoint:
        """Post-rpc interceptor for get_endpoint

        DEPRECATED. Please use the `post_get_endpoint_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the UniversalLedger server but before
        it is returned to user code. This `post_get_endpoint` interceptor runs
        before the `post_get_endpoint_with_metadata` interceptor.
        """
        return response

    def post_get_endpoint_with_metadata(
        self,
        response: universalledger.Endpoint,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[universalledger.Endpoint, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_endpoint

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the UniversalLedger server but before it is returned to user code.

        We recommend only using this `post_get_endpoint_with_metadata`
        interceptor in new development instead of the `post_get_endpoint` interceptor.
        When both interceptors are used, this `post_get_endpoint_with_metadata` interceptor runs after the
        `post_get_endpoint` interceptor. The (possibly modified) response returned by
        `post_get_endpoint` will be passed to
        `post_get_endpoint_with_metadata`.
        """
        return response, metadata

    def pre_list_endpoints(
        self,
        request: universalledger.ListEndpointsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.ListEndpointsRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for list_endpoints

        Override in a subclass to manipulate the request or metadata
        before they are sent to the UniversalLedger server.
        """
        return request, metadata

    def post_list_endpoints(
        self, response: universalledger.ListEndpointsResponse
    ) -> universalledger.ListEndpointsResponse:
        """Post-rpc interceptor for list_endpoints

        DEPRECATED. Please use the `post_list_endpoints_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the UniversalLedger server but before
        it is returned to user code. This `post_list_endpoints` interceptor runs
        before the `post_list_endpoints_with_metadata` interceptor.
        """
        return response

    def post_list_endpoints_with_metadata(
        self,
        response: universalledger.ListEndpointsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.ListEndpointsResponse, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for list_endpoints

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the UniversalLedger server but before it is returned to user code.

        We recommend only using this `post_list_endpoints_with_metadata`
        interceptor in new development instead of the `post_list_endpoints` interceptor.
        When both interceptors are used, this `post_list_endpoints_with_metadata` interceptor runs after the
        `post_list_endpoints` interceptor. The (possibly modified) response returned by
        `post_list_endpoints` will be passed to
        `post_list_endpoints_with_metadata`.
        """
        return response, metadata

    def pre_query_account(
        self,
        request: universalledger.QueryAccountRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.QueryAccountRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for query_account

        Override in a subclass to manipulate the request or metadata
        before they are sent to the UniversalLedger server.
        """
        return request, metadata

    def post_query_account(
        self, response: universalledger.QueryAccountResponse
    ) -> universalledger.QueryAccountResponse:
        """Post-rpc interceptor for query_account

        DEPRECATED. Please use the `post_query_account_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the UniversalLedger server but before
        it is returned to user code. This `post_query_account` interceptor runs
        before the `post_query_account_with_metadata` interceptor.
        """
        return response

    def post_query_account_with_metadata(
        self,
        response: universalledger.QueryAccountResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.QueryAccountResponse, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for query_account

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the UniversalLedger server but before it is returned to user code.

        We recommend only using this `post_query_account_with_metadata`
        interceptor in new development instead of the `post_query_account` interceptor.
        When both interceptors are used, this `post_query_account_with_metadata` interceptor runs after the
        `post_query_account` interceptor. The (possibly modified) response returned by
        `post_query_account` will be passed to
        `post_query_account_with_metadata`.
        """
        return response, metadata

    def pre_query_data(
        self,
        request: universalledger.QueryDataRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.QueryDataRequest, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Pre-rpc interceptor for query_data

        Override in a subclass to manipulate the request or metadata
        before they are sent to the UniversalLedger server.
        """
        return request, metadata

    def post_query_data(
        self, response: universalledger.QueryDataResponse
    ) -> universalledger.QueryDataResponse:
        """Post-rpc interceptor for query_data

        DEPRECATED. Please use the `post_query_data_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the UniversalLedger server but before
        it is returned to user code. This `post_query_data` interceptor runs
        before the `post_query_data_with_metadata` interceptor.
        """
        return response

    def post_query_data_with_metadata(
        self,
        response: universalledger.QueryDataResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.QueryDataResponse, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for query_data

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the UniversalLedger server but before it is returned to user code.

        We recommend only using this `post_query_data_with_metadata`
        interceptor in new development instead of the `post_query_data` interceptor.
        When both interceptors are used, this `post_query_data_with_metadata` interceptor runs after the
        `post_query_data` interceptor. The (possibly modified) response returned by
        `post_query_data` will be passed to
        `post_query_data_with_metadata`.
        """
        return response, metadata

    def pre_query_transaction_state(
        self,
        request: universalledger.QueryTransactionStateRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.QueryTransactionStateRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for query_transaction_state

        Override in a subclass to manipulate the request or metadata
        before they are sent to the UniversalLedger server.
        """
        return request, metadata

    def post_query_transaction_state(
        self, response: universalledger.QueryTransactionStateResponse
    ) -> universalledger.QueryTransactionStateResponse:
        """Post-rpc interceptor for query_transaction_state

        DEPRECATED. Please use the `post_query_transaction_state_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the UniversalLedger server but before
        it is returned to user code. This `post_query_transaction_state` interceptor runs
        before the `post_query_transaction_state_with_metadata` interceptor.
        """
        return response

    def post_query_transaction_state_with_metadata(
        self,
        response: universalledger.QueryTransactionStateResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.QueryTransactionStateResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for query_transaction_state

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the UniversalLedger server but before it is returned to user code.

        We recommend only using this `post_query_transaction_state_with_metadata`
        interceptor in new development instead of the `post_query_transaction_state` interceptor.
        When both interceptors are used, this `post_query_transaction_state_with_metadata` interceptor runs after the
        `post_query_transaction_state` interceptor. The (possibly modified) response returned by
        `post_query_transaction_state` will be passed to
        `post_query_transaction_state_with_metadata`.
        """
        return response, metadata

    def pre_submit_operational_transaction(
        self,
        request: universalledger.SubmitOperationalTransactionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.SubmitOperationalTransactionRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for submit_operational_transaction

        Override in a subclass to manipulate the request or metadata
        before they are sent to the UniversalLedger server.
        """
        return request, metadata

    def post_submit_operational_transaction(
        self, response: universalledger.SubmitOperationalTransactionResponse
    ) -> universalledger.SubmitOperationalTransactionResponse:
        """Post-rpc interceptor for submit_operational_transaction

        DEPRECATED. Please use the `post_submit_operational_transaction_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the UniversalLedger server but before
        it is returned to user code. This `post_submit_operational_transaction` interceptor runs
        before the `post_submit_operational_transaction_with_metadata` interceptor.
        """
        return response

    def post_submit_operational_transaction_with_metadata(
        self,
        response: universalledger.SubmitOperationalTransactionResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.SubmitOperationalTransactionResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for submit_operational_transaction

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the UniversalLedger server but before it is returned to user code.

        We recommend only using this `post_submit_operational_transaction_with_metadata`
        interceptor in new development instead of the `post_submit_operational_transaction` interceptor.
        When both interceptors are used, this `post_submit_operational_transaction_with_metadata` interceptor runs after the
        `post_submit_operational_transaction` interceptor. The (possibly modified) response returned by
        `post_submit_operational_transaction` will be passed to
        `post_submit_operational_transaction_with_metadata`.
        """
        return response, metadata

    def pre_submit_transaction(
        self,
        request: universalledger.SubmitTransactionRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.SubmitTransactionRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for submit_transaction

        Override in a subclass to manipulate the request or metadata
        before they are sent to the UniversalLedger server.
        """
        return request, metadata

    def post_submit_transaction(
        self, response: universalledger.SubmitTransactionResponse
    ) -> universalledger.SubmitTransactionResponse:
        """Post-rpc interceptor for submit_transaction

        DEPRECATED. Please use the `post_submit_transaction_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the UniversalLedger server but before
        it is returned to user code. This `post_submit_transaction` interceptor runs
        before the `post_submit_transaction_with_metadata` interceptor.
        """
        return response

    def post_submit_transaction_with_metadata(
        self,
        response: universalledger.SubmitTransactionResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        universalledger.SubmitTransactionResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for submit_transaction

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the UniversalLedger server but before it is returned to user code.

        We recommend only using this `post_submit_transaction_with_metadata`
        interceptor in new development instead of the `post_submit_transaction` interceptor.
        When both interceptors are used, this `post_submit_transaction_with_metadata` interceptor runs after the
        `post_submit_transaction` interceptor. The (possibly modified) response returned by
        `post_submit_transaction` will be passed to
        `post_submit_transaction_with_metadata`.
        """
        return response, metadata


@dataclasses.dataclass
class UniversalLedgerRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: UniversalLedgerRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class UniversalLedgerRestTransport(_BaseUniversalLedgerRestTransport):
    """REST backend synchronous transport for UniversalLedger.

    A service for interacting with the Google Cloud Universal
    Ledger. Endpoints are pre-created and managed by Google and
    cannot be modified by users.
    The names of available endpoints will be provided in the public
    documentation.
    An endpoint is a regional resource within a Universal Ledger
    network. Requests sent to an endpoint may be routed to different
    validators in the given network within the given region.

    This class defines the same methods as the primary client, so the
    primary client can load the underlying transport implementation
    and call it.

    It sends JSON representations of protocol buffers over HTTP/1.1
    """

    def __init__(
        self,
        *,
        host: str = "universalledger.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        client_cert_source_for_mtls: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        url_scheme: str = "https",
        interceptor: Optional[UniversalLedgerRestInterceptor] = None,
        api_audience: Optional[str] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
        **kwargs,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'universalledger.googleapis.com').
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
            interceptor (Optional[UniversalLedgerRestInterceptor]): Interceptor used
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
        self._interceptor = interceptor or UniversalLedgerRestInterceptor()
        self._prep_wrapped_messages(client_info)

    class _GetEndpoint(
        _BaseUniversalLedgerRestTransport._BaseGetEndpoint, UniversalLedgerRestStub
    ):
        def __hash__(self):
            return hash("UniversalLedgerRestTransport.GetEndpoint")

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
            request: universalledger.GetEndpointRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> universalledger.Endpoint:
            r"""Call the get endpoint method over HTTP.

            Args:
                request (~.universalledger.GetEndpointRequest):
                    The request object. Request message for GetEndpoint.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.universalledger.Endpoint:
                    Represents a Universal Ledger
                endpoint.

            """

            http_options = (
                _BaseUniversalLedgerRestTransport._BaseGetEndpoint._get_http_options()
            )
            request, metadata = self._interceptor.pre_get_endpoint(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseUniversalLedgerRestTransport._BaseGetEndpoint,
                    "_BaseGetEndpoint__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.universalledger_v1.UniversalLedgerClient.GetEndpoint",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "GetEndpoint",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = UniversalLedgerRestTransport._GetEndpoint._get_response(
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
            resp = universalledger.Endpoint()
            pb_resp = universalledger.Endpoint.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_endpoint(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_endpoint_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = universalledger.Endpoint.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.universalledger_v1.UniversalLedgerClient.get_endpoint",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "GetEndpoint",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListEndpoints(
        _BaseUniversalLedgerRestTransport._BaseListEndpoints, UniversalLedgerRestStub
    ):
        def __hash__(self):
            return hash("UniversalLedgerRestTransport.ListEndpoints")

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
            request: universalledger.ListEndpointsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> universalledger.ListEndpointsResponse:
            r"""Call the list endpoints method over HTTP.

            Args:
                request (~.universalledger.ListEndpointsRequest):
                    The request object. Request message for ListEndpoints.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.universalledger.ListEndpointsResponse:
                    Response message for ListEndpoints.
            """

            http_options = (
                _BaseUniversalLedgerRestTransport._BaseListEndpoints._get_http_options()
            )
            request, metadata = self._interceptor.pre_list_endpoints(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseUniversalLedgerRestTransport._BaseListEndpoints,
                    "_BaseListEndpoints__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.universalledger_v1.UniversalLedgerClient.ListEndpoints",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "ListEndpoints",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = UniversalLedgerRestTransport._ListEndpoints._get_response(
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
            resp = universalledger.ListEndpointsResponse()
            pb_resp = universalledger.ListEndpointsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_endpoints(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_endpoints_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = universalledger.ListEndpointsResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.universalledger_v1.UniversalLedgerClient.list_endpoints",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "ListEndpoints",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _QueryAccount(
        _BaseUniversalLedgerRestTransport._BaseQueryAccount, UniversalLedgerRestStub
    ):
        def __hash__(self):
            return hash("UniversalLedgerRestTransport.QueryAccount")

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
            request: universalledger.QueryAccountRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> universalledger.QueryAccountResponse:
            r"""Call the query account method over HTTP.

            Args:
                request (~.universalledger.QueryAccountRequest):
                    The request object. Request message for QueryAccount.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.universalledger.QueryAccountResponse:
                    Response message for QueryAccount.
            """

            http_options = (
                _BaseUniversalLedgerRestTransport._BaseQueryAccount._get_http_options()
            )
            request, metadata = self._interceptor.pre_query_account(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseUniversalLedgerRestTransport._BaseQueryAccount,
                    "_BaseQueryAccount__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.universalledger_v1.UniversalLedgerClient.QueryAccount",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "QueryAccount",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = UniversalLedgerRestTransport._QueryAccount._get_response(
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
            resp = universalledger.QueryAccountResponse()
            pb_resp = universalledger.QueryAccountResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_query_account(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_query_account_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = universalledger.QueryAccountResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.universalledger_v1.UniversalLedgerClient.query_account",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "QueryAccount",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _QueryData(
        _BaseUniversalLedgerRestTransport._BaseQueryData, UniversalLedgerRestStub
    ):
        def __hash__(self):
            return hash("UniversalLedgerRestTransport.QueryData")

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
            request: universalledger.QueryDataRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> universalledger.QueryDataResponse:
            r"""Call the query data method over HTTP.

            Args:
                request (~.universalledger.QueryDataRequest):
                    The request object. Request message for QueryData.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.universalledger.QueryDataResponse:
                    Response message for QueryData.
            """

            http_options = (
                _BaseUniversalLedgerRestTransport._BaseQueryData._get_http_options()
            )
            request, metadata = self._interceptor.pre_query_data(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseUniversalLedgerRestTransport._BaseQueryData,
                    "_BaseQueryData__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.universalledger_v1.UniversalLedgerClient.QueryData",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "QueryData",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = UniversalLedgerRestTransport._QueryData._get_response(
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
            resp = universalledger.QueryDataResponse()
            pb_resp = universalledger.QueryDataResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_query_data(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_query_data_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = universalledger.QueryDataResponse.to_json(
                        response
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.universalledger_v1.UniversalLedgerClient.query_data",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "QueryData",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _QueryTransactionState(
        _BaseUniversalLedgerRestTransport._BaseQueryTransactionState,
        UniversalLedgerRestStub,
    ):
        def __hash__(self):
            return hash("UniversalLedgerRestTransport.QueryTransactionState")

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
            request: universalledger.QueryTransactionStateRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> universalledger.QueryTransactionStateResponse:
            r"""Call the query transaction state method over HTTP.

            Args:
                request (~.universalledger.QueryTransactionStateRequest):
                    The request object. Request message for
                QueryTransactionState.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.universalledger.QueryTransactionStateResponse:
                    Response message for
                QueryTransactionState.

            """

            http_options = _BaseUniversalLedgerRestTransport._BaseQueryTransactionState._get_http_options()
            request, metadata = self._interceptor.pre_query_transaction_state(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseUniversalLedgerRestTransport._BaseQueryTransactionState,
                    "_BaseQueryTransactionState__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.universalledger_v1.UniversalLedgerClient.QueryTransactionState",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "QueryTransactionState",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                UniversalLedgerRestTransport._QueryTransactionState._get_response(
                    self._host,
                    metadata,
                    query_params,
                    self._session,
                    timeout,
                    transcoded_request,
                    client_options=getattr(self, "_client_options", None),
                    url_template=http_options[0].get("uri") if http_options else None,
                )
            )

            # In case of error, raise the appropriate core_exceptions.GoogleAPICallError exception
            # subclass.
            if response.status_code >= 400:
                raise core_exceptions.from_http_response(response)

            # Return the response
            resp = universalledger.QueryTransactionStateResponse()
            pb_resp = universalledger.QueryTransactionStateResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_query_transaction_state(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_query_transaction_state_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        universalledger.QueryTransactionStateResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.universalledger_v1.UniversalLedgerClient.query_transaction_state",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "QueryTransactionState",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SubmitOperationalTransaction(
        _BaseUniversalLedgerRestTransport._BaseSubmitOperationalTransaction,
        UniversalLedgerRestStub,
    ):
        def __hash__(self):
            return hash("UniversalLedgerRestTransport.SubmitOperationalTransaction")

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
            request: universalledger.SubmitOperationalTransactionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> universalledger.SubmitOperationalTransactionResponse:
            r"""Call the submit operational
            transaction method over HTTP.

                Args:
                    request (~.universalledger.SubmitOperationalTransactionRequest):
                        The request object. Request message for
                    SubmitOperationalTransaction.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.universalledger.SubmitOperationalTransactionResponse:
                        Response message for
                    SubmitOperationalTransaction.

            """

            http_options = _BaseUniversalLedgerRestTransport._BaseSubmitOperationalTransaction._get_http_options()
            request, metadata = self._interceptor.pre_submit_operational_transaction(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseUniversalLedgerRestTransport._BaseSubmitOperationalTransaction,
                    "_BaseSubmitOperationalTransaction__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.universalledger_v1.UniversalLedgerClient.SubmitOperationalTransaction",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "SubmitOperationalTransaction",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = UniversalLedgerRestTransport._SubmitOperationalTransaction._get_response(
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
            resp = universalledger.SubmitOperationalTransactionResponse()
            pb_resp = universalledger.SubmitOperationalTransactionResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_submit_operational_transaction(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_submit_operational_transaction_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        universalledger.SubmitOperationalTransactionResponse.to_json(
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
                    "Received response for google.cloud.universalledger_v1.UniversalLedgerClient.submit_operational_transaction",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "SubmitOperationalTransaction",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _SubmitTransaction(
        _BaseUniversalLedgerRestTransport._BaseSubmitTransaction,
        UniversalLedgerRestStub,
    ):
        def __hash__(self):
            return hash("UniversalLedgerRestTransport.SubmitTransaction")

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
            request: universalledger.SubmitTransactionRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> universalledger.SubmitTransactionResponse:
            r"""Call the submit transaction method over HTTP.

            Args:
                request (~.universalledger.SubmitTransactionRequest):
                    The request object. Request message for
                SubmitTransaction.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.universalledger.SubmitTransactionResponse:
                    Response message for
                SubmitTransaction.

            """

            http_options = _BaseUniversalLedgerRestTransport._BaseSubmitTransaction._get_http_options()
            request, metadata = self._interceptor.pre_submit_transaction(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseUniversalLedgerRestTransport._BaseSubmitTransaction,
                    "_BaseSubmitTransaction__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.universalledger_v1.UniversalLedgerClient.SubmitTransaction",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "SubmitTransaction",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = UniversalLedgerRestTransport._SubmitTransaction._get_response(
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
            resp = universalledger.SubmitTransactionResponse()
            pb_resp = universalledger.SubmitTransactionResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_submit_transaction(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_submit_transaction_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        universalledger.SubmitTransactionResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.universalledger_v1.UniversalLedgerClient.submit_transaction",
                    extra={
                        "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                        "rpcName": "SubmitTransaction",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def get_endpoint(
        self,
    ) -> Callable[[universalledger.GetEndpointRequest], universalledger.Endpoint]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetEndpoint(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_endpoints(
        self,
    ) -> Callable[
        [universalledger.ListEndpointsRequest], universalledger.ListEndpointsResponse
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListEndpoints(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def query_account(
        self,
    ) -> Callable[
        [universalledger.QueryAccountRequest], universalledger.QueryAccountResponse
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._QueryAccount(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def query_data(
        self,
    ) -> Callable[
        [universalledger.QueryDataRequest], universalledger.QueryDataResponse
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._QueryData(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def query_transaction_state(
        self,
    ) -> Callable[
        [universalledger.QueryTransactionStateRequest],
        universalledger.QueryTransactionStateResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._QueryTransactionState(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def submit_operational_transaction(
        self,
    ) -> Callable[
        [universalledger.SubmitOperationalTransactionRequest],
        universalledger.SubmitOperationalTransactionResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SubmitOperationalTransaction(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def submit_transaction(
        self,
    ) -> Callable[
        [universalledger.SubmitTransactionRequest],
        universalledger.SubmitTransactionResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._SubmitTransaction(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def kind(self) -> str:
        return "rest"

    def close(self):
        self._session.close()


__all__ = ("UniversalLedgerRestTransport",)
