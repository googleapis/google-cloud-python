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
from google.cloud.agentregistry_v1.types import endpoint, mcp_server
from google.protobuf import json_format
from requests import __version__ as requests_version

from google.cloud.agentregistryendpoint_v1._compat import (
    trace_http_request,
    transcode_request,
)
from google.cloud.agentregistryendpoint_v1.types import agentregistryendpoint_service

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseAgentRegistryEndpointRestTransport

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


class AgentRegistryEndpointRestInterceptor:
    """Interceptor for AgentRegistryEndpoint.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the AgentRegistryEndpointRestTransport.

    .. code-block:: python
        class MyCustomAgentRegistryEndpointInterceptor(AgentRegistryEndpointRestInterceptor):
            def pre_get_ai_application_endpoint(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_ai_application_endpoint(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_ai_application_mcp_server(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_ai_application_mcp_server(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ai_application_agents(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ai_application_agents(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ai_application_endpoints(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ai_application_endpoints(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_ai_application_mcp_servers(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_ai_application_mcp_servers(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = AgentRegistryEndpointRestTransport(interceptor=MyCustomAgentRegistryEndpointInterceptor())
        client = AgentRegistryEndpointClient(transport=transport)


    """

    def pre_get_ai_application_endpoint(
        self,
        request: agentregistryendpoint_service.GetAiApplicationEndpointRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.GetAiApplicationEndpointRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_ai_application_endpoint

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistryEndpoint server.
        """
        return request, metadata

    def post_get_ai_application_endpoint(
        self, response: endpoint.Endpoint
    ) -> endpoint.Endpoint:
        """Post-rpc interceptor for get_ai_application_endpoint

        DEPRECATED. Please use the `post_get_ai_application_endpoint_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistryEndpoint server but before
        it is returned to user code. This `post_get_ai_application_endpoint` interceptor runs
        before the `post_get_ai_application_endpoint_with_metadata` interceptor.
        """
        return response

    def post_get_ai_application_endpoint_with_metadata(
        self,
        response: endpoint.Endpoint,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[endpoint.Endpoint, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_ai_application_endpoint

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistryEndpoint server but before it is returned to user code.

        We recommend only using this `post_get_ai_application_endpoint_with_metadata`
        interceptor in new development instead of the `post_get_ai_application_endpoint` interceptor.
        When both interceptors are used, this `post_get_ai_application_endpoint_with_metadata` interceptor runs after the
        `post_get_ai_application_endpoint` interceptor. The (possibly modified) response returned by
        `post_get_ai_application_endpoint` will be passed to
        `post_get_ai_application_endpoint_with_metadata`.
        """
        return response, metadata

    def pre_get_ai_application_mcp_server(
        self,
        request: agentregistryendpoint_service.GetAiApplicationMcpServerRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.GetAiApplicationMcpServerRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_ai_application_mcp_server

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistryEndpoint server.
        """
        return request, metadata

    def post_get_ai_application_mcp_server(
        self, response: mcp_server.McpServer
    ) -> mcp_server.McpServer:
        """Post-rpc interceptor for get_ai_application_mcp_server

        DEPRECATED. Please use the `post_get_ai_application_mcp_server_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistryEndpoint server but before
        it is returned to user code. This `post_get_ai_application_mcp_server` interceptor runs
        before the `post_get_ai_application_mcp_server_with_metadata` interceptor.
        """
        return response

    def post_get_ai_application_mcp_server_with_metadata(
        self,
        response: mcp_server.McpServer,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[mcp_server.McpServer, Sequence[Tuple[str, Union[str, bytes]]]]:
        """Post-rpc interceptor for get_ai_application_mcp_server

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistryEndpoint server but before it is returned to user code.

        We recommend only using this `post_get_ai_application_mcp_server_with_metadata`
        interceptor in new development instead of the `post_get_ai_application_mcp_server` interceptor.
        When both interceptors are used, this `post_get_ai_application_mcp_server_with_metadata` interceptor runs after the
        `post_get_ai_application_mcp_server` interceptor. The (possibly modified) response returned by
        `post_get_ai_application_mcp_server` will be passed to
        `post_get_ai_application_mcp_server_with_metadata`.
        """
        return response, metadata

    def pre_list_ai_application_agents(
        self,
        request: agentregistryendpoint_service.ListAiApplicationAgentsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.ListAiApplicationAgentsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ai_application_agents

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistryEndpoint server.
        """
        return request, metadata

    def post_list_ai_application_agents(
        self, response: agentregistryendpoint_service.ListAiApplicationAgentsResponse
    ) -> agentregistryendpoint_service.ListAiApplicationAgentsResponse:
        """Post-rpc interceptor for list_ai_application_agents

        DEPRECATED. Please use the `post_list_ai_application_agents_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistryEndpoint server but before
        it is returned to user code. This `post_list_ai_application_agents` interceptor runs
        before the `post_list_ai_application_agents_with_metadata` interceptor.
        """
        return response

    def post_list_ai_application_agents_with_metadata(
        self,
        response: agentregistryendpoint_service.ListAiApplicationAgentsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.ListAiApplicationAgentsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ai_application_agents

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistryEndpoint server but before it is returned to user code.

        We recommend only using this `post_list_ai_application_agents_with_metadata`
        interceptor in new development instead of the `post_list_ai_application_agents` interceptor.
        When both interceptors are used, this `post_list_ai_application_agents_with_metadata` interceptor runs after the
        `post_list_ai_application_agents` interceptor. The (possibly modified) response returned by
        `post_list_ai_application_agents` will be passed to
        `post_list_ai_application_agents_with_metadata`.
        """
        return response, metadata

    def pre_list_ai_application_endpoints(
        self,
        request: agentregistryendpoint_service.ListAiApplicationEndpointsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.ListAiApplicationEndpointsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ai_application_endpoints

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistryEndpoint server.
        """
        return request, metadata

    def post_list_ai_application_endpoints(
        self, response: agentregistryendpoint_service.ListAiApplicationEndpointsResponse
    ) -> agentregistryendpoint_service.ListAiApplicationEndpointsResponse:
        """Post-rpc interceptor for list_ai_application_endpoints

        DEPRECATED. Please use the `post_list_ai_application_endpoints_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistryEndpoint server but before
        it is returned to user code. This `post_list_ai_application_endpoints` interceptor runs
        before the `post_list_ai_application_endpoints_with_metadata` interceptor.
        """
        return response

    def post_list_ai_application_endpoints_with_metadata(
        self,
        response: agentregistryendpoint_service.ListAiApplicationEndpointsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.ListAiApplicationEndpointsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ai_application_endpoints

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistryEndpoint server but before it is returned to user code.

        We recommend only using this `post_list_ai_application_endpoints_with_metadata`
        interceptor in new development instead of the `post_list_ai_application_endpoints` interceptor.
        When both interceptors are used, this `post_list_ai_application_endpoints_with_metadata` interceptor runs after the
        `post_list_ai_application_endpoints` interceptor. The (possibly modified) response returned by
        `post_list_ai_application_endpoints` will be passed to
        `post_list_ai_application_endpoints_with_metadata`.
        """
        return response, metadata

    def pre_list_ai_application_mcp_servers(
        self,
        request: agentregistryendpoint_service.ListAiApplicationMcpServersRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.ListAiApplicationMcpServersRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_ai_application_mcp_servers

        Override in a subclass to manipulate the request or metadata
        before they are sent to the AgentRegistryEndpoint server.
        """
        return request, metadata

    def post_list_ai_application_mcp_servers(
        self,
        response: agentregistryendpoint_service.ListAiApplicationMcpServersResponse,
    ) -> agentregistryendpoint_service.ListAiApplicationMcpServersResponse:
        """Post-rpc interceptor for list_ai_application_mcp_servers

        DEPRECATED. Please use the `post_list_ai_application_mcp_servers_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the AgentRegistryEndpoint server but before
        it is returned to user code. This `post_list_ai_application_mcp_servers` interceptor runs
        before the `post_list_ai_application_mcp_servers_with_metadata` interceptor.
        """
        return response

    def post_list_ai_application_mcp_servers_with_metadata(
        self,
        response: agentregistryendpoint_service.ListAiApplicationMcpServersResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        agentregistryendpoint_service.ListAiApplicationMcpServersResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_ai_application_mcp_servers

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the AgentRegistryEndpoint server but before it is returned to user code.

        We recommend only using this `post_list_ai_application_mcp_servers_with_metadata`
        interceptor in new development instead of the `post_list_ai_application_mcp_servers` interceptor.
        When both interceptors are used, this `post_list_ai_application_mcp_servers_with_metadata` interceptor runs after the
        `post_list_ai_application_mcp_servers` interceptor. The (possibly modified) response returned by
        `post_list_ai_application_mcp_servers` will be passed to
        `post_list_ai_application_mcp_servers_with_metadata`.
        """
        return response, metadata


@dataclasses.dataclass
class AgentRegistryEndpointRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: AgentRegistryEndpointRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class AgentRegistryEndpointRestTransport(_BaseAgentRegistryEndpointRestTransport):
    """REST backend synchronous transport for AgentRegistryEndpoint.

    The localized dataplane API for Agent Registry.

    This service provides access to the local catalog of agents and
    tools, allowing agents at runtime to quickly and securely look
    up peer agents or tools without querying the global control
    plane.

    This class defines the same methods as the primary client, so the
    primary client can load the underlying transport implementation
    and call it.

    It sends JSON representations of protocol buffers over HTTP/1.1
    """

    def __init__(
        self,
        *,
        host: str = "agentregistryendpoint.googleapis.com",
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        client_cert_source_for_mtls: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        url_scheme: str = "https",
        interceptor: Optional[AgentRegistryEndpointRestInterceptor] = None,
        api_audience: Optional[str] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
        **kwargs,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'agentregistryendpoint.googleapis.com').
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
            interceptor (Optional[AgentRegistryEndpointRestInterceptor]): Interceptor used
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
        self._interceptor = interceptor or AgentRegistryEndpointRestInterceptor()
        self._prep_wrapped_messages(client_info)

    class _GetAiApplicationEndpoint(
        _BaseAgentRegistryEndpointRestTransport._BaseGetAiApplicationEndpoint,
        AgentRegistryEndpointRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryEndpointRestTransport.GetAiApplicationEndpoint")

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
            request: agentregistryendpoint_service.GetAiApplicationEndpointRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> endpoint.Endpoint:
            r"""Call the get ai application
            endpoint method over HTTP.

                Args:
                    request (~.agentregistryendpoint_service.GetAiApplicationEndpointRequest):
                        The request object. Request message for getting an
                    endpoint active within the localized
                    dataplane of the AI Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.endpoint.Endpoint:
                        Represents an Endpoint.
            """

            http_options = _BaseAgentRegistryEndpointRestTransport._BaseGetAiApplicationEndpoint._get_http_options()
            request, metadata = self._interceptor.pre_get_ai_application_endpoint(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryEndpointRestTransport._BaseGetAiApplicationEndpoint,
                    "_BaseGetAiApplicationEndpoint__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.GetAiApplicationEndpoint",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "GetAiApplicationEndpoint",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryEndpointRestTransport._GetAiApplicationEndpoint._get_response(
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
            resp = endpoint.Endpoint()
            pb_resp = endpoint.Endpoint.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_ai_application_endpoint(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_ai_application_endpoint_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = endpoint.Endpoint.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.get_ai_application_endpoint",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "GetAiApplicationEndpoint",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetAiApplicationMcpServer(
        _BaseAgentRegistryEndpointRestTransport._BaseGetAiApplicationMcpServer,
        AgentRegistryEndpointRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryEndpointRestTransport.GetAiApplicationMcpServer")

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
            request: agentregistryendpoint_service.GetAiApplicationMcpServerRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> mcp_server.McpServer:
            r"""Call the get ai application mcp
            server method over HTTP.

                Args:
                    request (~.agentregistryendpoint_service.GetAiApplicationMcpServerRequest):
                        The request object. Request message for getting an MCP
                    server active within the localized
                    dataplane of the AI Application.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.mcp_server.McpServer:
                        Represents an MCP (Model Context
                    Protocol) Server.

            """

            http_options = _BaseAgentRegistryEndpointRestTransport._BaseGetAiApplicationMcpServer._get_http_options()
            request, metadata = self._interceptor.pre_get_ai_application_mcp_server(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryEndpointRestTransport._BaseGetAiApplicationMcpServer,
                    "_BaseGetAiApplicationMcpServer__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.GetAiApplicationMcpServer",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "GetAiApplicationMcpServer",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryEndpointRestTransport._GetAiApplicationMcpServer._get_response(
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
            resp = mcp_server.McpServer()
            pb_resp = mcp_server.McpServer.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_ai_application_mcp_server(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_get_ai_application_mcp_server_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = mcp_server.McpServer.to_json(response)
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.get_ai_application_mcp_server",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "GetAiApplicationMcpServer",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAiApplicationAgents(
        _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationAgents,
        AgentRegistryEndpointRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryEndpointRestTransport.ListAiApplicationAgents")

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
            request: agentregistryendpoint_service.ListAiApplicationAgentsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistryendpoint_service.ListAiApplicationAgentsResponse:
            r"""Call the list ai application
            agents method over HTTP.

                Args:
                    request (~.agentregistryendpoint_service.ListAiApplicationAgentsRequest):
                        The request object. Request message for listing agents
                    active within the localized dataplane.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.agentregistryendpoint_service.ListAiApplicationAgentsResponse:
                        Response message for listing agents
                    active within the localized dataplane.

            """

            http_options = _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationAgents._get_http_options()
            request, metadata = self._interceptor.pre_list_ai_application_agents(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationAgents,
                    "_BaseListAiApplicationAgents__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.ListAiApplicationAgents",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "ListAiApplicationAgents",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryEndpointRestTransport._ListAiApplicationAgents._get_response(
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
            resp = agentregistryendpoint_service.ListAiApplicationAgentsResponse()
            pb_resp = agentregistryendpoint_service.ListAiApplicationAgentsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ai_application_agents(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_ai_application_agents_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agentregistryendpoint_service.ListAiApplicationAgentsResponse.to_json(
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
                    "Received response for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.list_ai_application_agents",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "ListAiApplicationAgents",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAiApplicationEndpoints(
        _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationEndpoints,
        AgentRegistryEndpointRestStub,
    ):
        def __hash__(self):
            return hash("AgentRegistryEndpointRestTransport.ListAiApplicationEndpoints")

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
            request: agentregistryendpoint_service.ListAiApplicationEndpointsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistryendpoint_service.ListAiApplicationEndpointsResponse:
            r"""Call the list ai application
            endpoints method over HTTP.

                Args:
                    request (~.agentregistryendpoint_service.ListAiApplicationEndpointsRequest):
                        The request object. Request message for listing endpoints
                    active within the localized dataplane.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.agentregistryendpoint_service.ListAiApplicationEndpointsResponse:
                        Response message for listing
                    endpoints active within the localized
                    dataplane.

            """

            http_options = _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationEndpoints._get_http_options()
            request, metadata = self._interceptor.pre_list_ai_application_endpoints(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationEndpoints,
                    "_BaseListAiApplicationEndpoints__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.ListAiApplicationEndpoints",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "ListAiApplicationEndpoints",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryEndpointRestTransport._ListAiApplicationEndpoints._get_response(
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
            resp = agentregistryendpoint_service.ListAiApplicationEndpointsResponse()
            pb_resp = (
                agentregistryendpoint_service.ListAiApplicationEndpointsResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ai_application_endpoints(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_list_ai_application_endpoints_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agentregistryendpoint_service.ListAiApplicationEndpointsResponse.to_json(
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
                    "Received response for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.list_ai_application_endpoints",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "ListAiApplicationEndpoints",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListAiApplicationMcpServers(
        _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationMcpServers,
        AgentRegistryEndpointRestStub,
    ):
        def __hash__(self):
            return hash(
                "AgentRegistryEndpointRestTransport.ListAiApplicationMcpServers"
            )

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
            request: agentregistryendpoint_service.ListAiApplicationMcpServersRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> agentregistryendpoint_service.ListAiApplicationMcpServersResponse:
            r"""Call the list ai application mcp
            servers method over HTTP.

                Args:
                    request (~.agentregistryendpoint_service.ListAiApplicationMcpServersRequest):
                        The request object. Request message for listing MCP
                    servers active within the localized
                    dataplane.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.agentregistryendpoint_service.ListAiApplicationMcpServersResponse:
                        Response message for listing MCP
                    servers active within the localized
                    dataplane.

            """

            http_options = _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationMcpServers._get_http_options()
            request, metadata = self._interceptor.pre_list_ai_application_mcp_servers(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseAgentRegistryEndpointRestTransport._BaseListAiApplicationMcpServers,
                    "_BaseListAiApplicationMcpServers__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.ListAiApplicationMcpServers",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "ListAiApplicationMcpServers",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = AgentRegistryEndpointRestTransport._ListAiApplicationMcpServers._get_response(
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
            resp = agentregistryendpoint_service.ListAiApplicationMcpServersResponse()
            pb_resp = (
                agentregistryendpoint_service.ListAiApplicationMcpServersResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_ai_application_mcp_servers(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_list_ai_application_mcp_servers_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = agentregistryendpoint_service.ListAiApplicationMcpServersResponse.to_json(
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
                    "Received response for google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointClient.list_ai_application_mcp_servers",
                    extra={
                        "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                        "rpcName": "ListAiApplicationMcpServers",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def get_ai_application_endpoint(
        self,
    ) -> Callable[
        [agentregistryendpoint_service.GetAiApplicationEndpointRequest],
        endpoint.Endpoint,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAiApplicationEndpoint(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_ai_application_mcp_server(
        self,
    ) -> Callable[
        [agentregistryendpoint_service.GetAiApplicationMcpServerRequest],
        mcp_server.McpServer,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetAiApplicationMcpServer(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ai_application_agents(
        self,
    ) -> Callable[
        [agentregistryendpoint_service.ListAiApplicationAgentsRequest],
        agentregistryendpoint_service.ListAiApplicationAgentsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAiApplicationAgents(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ai_application_endpoints(
        self,
    ) -> Callable[
        [agentregistryendpoint_service.ListAiApplicationEndpointsRequest],
        agentregistryendpoint_service.ListAiApplicationEndpointsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAiApplicationEndpoints(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_ai_application_mcp_servers(
        self,
    ) -> Callable[
        [agentregistryendpoint_service.ListAiApplicationMcpServersRequest],
        agentregistryendpoint_service.ListAiApplicationMcpServersResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListAiApplicationMcpServers(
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


__all__ = ("AgentRegistryEndpointRestTransport",)
