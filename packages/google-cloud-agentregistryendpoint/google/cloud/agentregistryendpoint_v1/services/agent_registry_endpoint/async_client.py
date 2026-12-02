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
import logging as std_logging
import re
from collections import OrderedDict
from typing import (
    Callable,
    Dict,
    Mapping,
    MutableMapping,
    MutableSequence,
    Optional,
    Sequence,
    Tuple,
    Type,
    Union,
)

import google.protobuf
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1
from google.api_core import retry_async as retries
from google.api_core.client_options import ClientOptions
from google.auth import credentials as ga_credentials  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.agentregistryendpoint_v1 import gapic_version as package_version

try:
    OptionalRetry = Union[retries.AsyncRetry, gapic_v1.method._MethodDefault, None]
except AttributeError:  # pragma: NO COVER
    OptionalRetry = Union[retries.AsyncRetry, object, None]  # type: ignore

import google.cloud.agentregistry.v1.agent_pb2 as agent_pb2  # type: ignore
import google.cloud.agentregistry.v1.endpoint_pb2 as endpoint_pb2  # type: ignore
import google.cloud.agentregistry.v1.mcp_server_pb2 as mcp_server_pb2  # type: ignore
import google.cloud.agentregistry.v1.properties_pb2 as properties_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore

from google.cloud.agentregistryendpoint_v1.services.agent_registry_endpoint import (
    pagers,
)
from google.cloud.agentregistryendpoint_v1.types import agentregistryendpoint_service

from .client import AgentRegistryEndpointClient
from .transports.base import DEFAULT_CLIENT_INFO, AgentRegistryEndpointTransport
from .transports.grpc_asyncio import AgentRegistryEndpointGrpcAsyncIOTransport

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = std_logging.getLogger(__name__)


class AgentRegistryEndpointAsyncClient:
    """The localized dataplane API for Agent Registry.

    This service provides access to the local catalog of agents and
    tools, allowing agents at runtime to quickly and securely look
    up peer agents or tools without querying the global control
    plane.
    """

    _client: AgentRegistryEndpointClient

    # Copy defaults from the synchronous client for use here.
    # Note: DEFAULT_ENDPOINT is deprecated. Use _DEFAULT_ENDPOINT_TEMPLATE instead.
    DEFAULT_ENDPOINT = AgentRegistryEndpointClient.DEFAULT_ENDPOINT
    DEFAULT_MTLS_ENDPOINT = AgentRegistryEndpointClient.DEFAULT_MTLS_ENDPOINT
    _DEFAULT_ENDPOINT_TEMPLATE = AgentRegistryEndpointClient._DEFAULT_ENDPOINT_TEMPLATE
    _DEFAULT_UNIVERSE = AgentRegistryEndpointClient._DEFAULT_UNIVERSE

    agent_path = staticmethod(AgentRegistryEndpointClient.agent_path)
    parse_agent_path = staticmethod(AgentRegistryEndpointClient.parse_agent_path)
    endpoint_path = staticmethod(AgentRegistryEndpointClient.endpoint_path)
    parse_endpoint_path = staticmethod(AgentRegistryEndpointClient.parse_endpoint_path)
    mcp_server_path = staticmethod(AgentRegistryEndpointClient.mcp_server_path)
    parse_mcp_server_path = staticmethod(
        AgentRegistryEndpointClient.parse_mcp_server_path
    )
    common_billing_account_path = staticmethod(
        AgentRegistryEndpointClient.common_billing_account_path
    )
    parse_common_billing_account_path = staticmethod(
        AgentRegistryEndpointClient.parse_common_billing_account_path
    )
    common_folder_path = staticmethod(AgentRegistryEndpointClient.common_folder_path)
    parse_common_folder_path = staticmethod(
        AgentRegistryEndpointClient.parse_common_folder_path
    )
    common_organization_path = staticmethod(
        AgentRegistryEndpointClient.common_organization_path
    )
    parse_common_organization_path = staticmethod(
        AgentRegistryEndpointClient.parse_common_organization_path
    )
    common_project_path = staticmethod(AgentRegistryEndpointClient.common_project_path)
    parse_common_project_path = staticmethod(
        AgentRegistryEndpointClient.parse_common_project_path
    )
    common_location_path = staticmethod(
        AgentRegistryEndpointClient.common_location_path
    )
    parse_common_location_path = staticmethod(
        AgentRegistryEndpointClient.parse_common_location_path
    )

    @classmethod
    def from_service_account_info(cls, info: dict, *args, **kwargs):
        """Creates an instance of this client using the provided credentials
            info.

        Args:
            info (dict): The service account private key info.
            args: Additional arguments to pass to the constructor.
            kwargs: Additional arguments to pass to the constructor.

        Returns:
            AgentRegistryEndpointAsyncClient: The constructed client.
        """
        sa_info_func = (
            AgentRegistryEndpointClient.from_service_account_info.__func__  # type: ignore
        )
        return sa_info_func(AgentRegistryEndpointAsyncClient, info, *args, **kwargs)

    @classmethod
    def from_service_account_file(cls, filename: str, *args, **kwargs):
        """Creates an instance of this client using the provided credentials
            file.

        Args:
            filename (str): The path to the service account private key json
                file.
            args: Additional arguments to pass to the constructor.
            kwargs: Additional arguments to pass to the constructor.

        Returns:
            AgentRegistryEndpointAsyncClient: The constructed client.
        """
        sa_file_func = (
            AgentRegistryEndpointClient.from_service_account_file.__func__  # type: ignore
        )
        return sa_file_func(AgentRegistryEndpointAsyncClient, filename, *args, **kwargs)

    from_service_account_json = from_service_account_file

    @classmethod
    def get_mtls_endpoint_and_cert_source(
        cls, client_options: Optional[ClientOptions] = None
    ):
        """Return the API endpoint and client cert source for mutual TLS.

        The client cert source is determined in the following order:
        (1) if `GOOGLE_API_USE_CLIENT_CERTIFICATE` environment variable is not "true", the
        client cert source is None.
        (2) if `client_options.client_cert_source` is provided, use the provided one; if the
        default client cert source exists, use the default one; otherwise the client cert
        source is None.

        The API endpoint is determined in the following order:
        (1) if `client_options.api_endpoint` if provided, use the provided one.
        (2) if `GOOGLE_API_USE_CLIENT_CERTIFICATE` environment variable is "always", use the
        default mTLS endpoint; if the environment variable is "never", use the default API
        endpoint; otherwise if client cert source exists, use the default mTLS endpoint, otherwise
        use the default API endpoint.

        More details can be found at https://google.aip.dev/auth/4114.

        Args:
            client_options (google.api_core.client_options.ClientOptions): Custom options for the
                client. Only the `api_endpoint` and `client_cert_source` properties may be used
                in this method.

        Returns:
            Tuple[str, Callable[[], Tuple[bytes, bytes]]]: returns the API endpoint and the
                client cert source to use.

        Raises:
            google.auth.exceptions.MutualTLSChannelError: If any errors happen.
        """
        return AgentRegistryEndpointClient.get_mtls_endpoint_and_cert_source(
            client_options
        )  # type: ignore

    @property
    def transport(self) -> AgentRegistryEndpointTransport:
        """Returns the transport used by the client instance.

        Returns:
            AgentRegistryEndpointTransport: The transport used by the client instance.
        """
        return self._client.transport

    @property
    def api_endpoint(self) -> str:
        """Return the API endpoint used by the client instance.

        Returns:
            str: The API endpoint used by the client instance.
        """
        return self._client._api_endpoint

    @property
    def universe_domain(self) -> str:
        """Return the universe domain used by the client instance.

        Returns:
            str: The universe domain used
                by the client instance.
        """
        return self._client._universe_domain

    get_transport_class = AgentRegistryEndpointClient.get_transport_class

    def __init__(
        self,
        *,
        credentials: Optional[ga_credentials.Credentials] = None,
        transport: Optional[
            Union[
                str,
                AgentRegistryEndpointTransport,
                Callable[..., AgentRegistryEndpointTransport],
            ]
        ] = "grpc_asyncio",
        client_options: Optional[ClientOptions] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
    ) -> None:
        """Instantiates the agent registry endpoint async client.

        Args:
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            transport (Optional[Union[str,AgentRegistryEndpointTransport,Callable[..., AgentRegistryEndpointTransport]]]):
                The transport to use, or a Callable that constructs and returns a new transport to use.
                If a Callable is given, it will be called with the same set of initialization
                arguments as used in the AgentRegistryEndpointTransport constructor.
                If set to None, a transport is chosen automatically.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client.

                1. The ``api_endpoint`` property can be used to override the
                default endpoint provided by the client when ``transport`` is
                not explicitly provided. Only if this property is not set and
                ``transport`` was not explicitly provided, the endpoint is
                determined by the GOOGLE_API_USE_MTLS_ENDPOINT environment
                variable, which have one of the following values:
                "always" (always use the default mTLS endpoint), "never" (always
                use the default regular endpoint) and "auto" (auto-switch to the
                default mTLS endpoint if client certificate is present; this is
                the default value).

                2. If the GOOGLE_API_USE_CLIENT_CERTIFICATE environment variable
                is "true", then the ``client_cert_source`` property can be used
                to provide a client certificate for mTLS transport. If
                not provided, the default SSL client certificate will be used if
                present. If GOOGLE_API_USE_CLIENT_CERTIFICATE is "false" or not
                set, no client certificate will be used.

                3. The ``universe_domain`` property can be used to override the
                default "googleapis.com" universe. Note that ``api_endpoint``
                property still takes precedence; and ``universe_domain`` is
                currently not supported for mTLS.

            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you're developing
                your own client library.

        Raises:
            google.auth.exceptions.MutualTlsChannelError: If mutual TLS transport
                creation failed for any reason.
        """
        self._client = AgentRegistryEndpointClient(
            credentials=credentials,
            transport=transport,
            client_options=client_options,
            client_info=client_info,
        )

        if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
            std_logging.DEBUG
        ):  # pragma: NO COVER
            _LOGGER.debug(
                "Created client `google.cloud.agentregistryendpoint_v1.AgentRegistryEndpointAsyncClient`.",
                extra={
                    "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                    "universeDomain": getattr(
                        self._client._transport._credentials, "universe_domain", ""
                    ),
                    "credentialsType": f"{type(self._client._transport._credentials).__module__}.{type(self._client._transport._credentials).__qualname__}",
                    "credentialsInfo": getattr(
                        self.transport._credentials, "get_cred_info", lambda: None
                    )(),
                }
                if hasattr(self._client._transport, "_credentials")
                else {
                    "serviceName": "google.cloud.agentregistryendpoint.v1.AgentRegistryEndpoint",
                    "credentialsType": None,
                },
            )

    async def get_ai_application_mcp_server(
        self,
        request: Optional[
            Union[agentregistryendpoint_service.GetAiApplicationMcpServerRequest, dict]
        ] = None,
        *,
        name: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> mcp_server_pb2.McpServer:
        r"""Gets an MCP server active within the localized
        dataplane of the AI Application.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import agentregistryendpoint_v1

            async def sample_get_ai_application_mcp_server():
                # Create a client
                client = agentregistryendpoint_v1.AgentRegistryEndpointAsyncClient()

                # Initialize request argument(s)
                request = agentregistryendpoint_v1.GetAiApplicationMcpServerRequest(
                    name="name_value",
                )

                # Make the request
                response = await client.get_ai_application_mcp_server(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.agentregistryendpoint_v1.types.GetAiApplicationMcpServerRequest, dict]]):
                The request object. Request message for getting an MCP
                server active within the localized
                dataplane of the AI Application.
            name (:class:`str`):
                Required. The resource name of the MCP server, in the
                format
                ``projects/{project}/locations/{location}/aiApplications/{ai_application}/mcpServers/{mcp_server}``.

                This corresponds to the ``name`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry_async.AsyncRetry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.cloud.agentregistry.v1.mcp_server_pb2.McpServer:
                Represents an MCP (Model Context
                Protocol) Server.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [name]
        has_flattened_params = (
            len([param for param in flattened_params if param is not None]) > 0
        )
        if request is not None and has_flattened_params:
            raise ValueError(
                "If the `request` argument is set, then none of "
                "the individual field arguments should be set."
            )

        # - Use the request object if provided (there's no risk of modifying the input as
        #   there are no flattened fields), or create one.
        if not isinstance(
            request, agentregistryendpoint_service.GetAiApplicationMcpServerRequest
        ):
            request = agentregistryendpoint_service.GetAiApplicationMcpServerRequest(
                request
            )

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if name is not None:
            request.name = name

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.get_ai_application_mcp_server
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("name", request.name),)),
        )

        # Validate the universe domain.
        self._client._validate_universe_domain()

        # Send the request.
        response = await rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    async def get_ai_application_endpoint(
        self,
        request: Optional[
            Union[agentregistryendpoint_service.GetAiApplicationEndpointRequest, dict]
        ] = None,
        *,
        name: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> endpoint_pb2.Endpoint:
        r"""Gets an endpoint active within the localized
        dataplane of the AI Application.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import agentregistryendpoint_v1

            async def sample_get_ai_application_endpoint():
                # Create a client
                client = agentregistryendpoint_v1.AgentRegistryEndpointAsyncClient()

                # Initialize request argument(s)
                request = agentregistryendpoint_v1.GetAiApplicationEndpointRequest(
                    name="name_value",
                )

                # Make the request
                response = await client.get_ai_application_endpoint(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.agentregistryendpoint_v1.types.GetAiApplicationEndpointRequest, dict]]):
                The request object. Request message for getting an
                endpoint active within the localized
                dataplane of the AI Application.
            name (:class:`str`):
                Required. The resource name of the endpoint, in the
                format
                ``projects/{project}/locations/{location}/aiApplications/{ai_application}/endpoints/{endpoint}``.

                This corresponds to the ``name`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry_async.AsyncRetry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.cloud.agentregistry.v1.endpoint_pb2.Endpoint:
                Represents an Endpoint.
        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [name]
        has_flattened_params = (
            len([param for param in flattened_params if param is not None]) > 0
        )
        if request is not None and has_flattened_params:
            raise ValueError(
                "If the `request` argument is set, then none of "
                "the individual field arguments should be set."
            )

        # - Use the request object if provided (there's no risk of modifying the input as
        #   there are no flattened fields), or create one.
        if not isinstance(
            request, agentregistryendpoint_service.GetAiApplicationEndpointRequest
        ):
            request = agentregistryendpoint_service.GetAiApplicationEndpointRequest(
                request
            )

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if name is not None:
            request.name = name

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.get_ai_application_endpoint
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("name", request.name),)),
        )

        # Validate the universe domain.
        self._client._validate_universe_domain()

        # Send the request.
        response = await rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    async def list_ai_application_agents(
        self,
        request: Optional[
            Union[agentregistryendpoint_service.ListAiApplicationAgentsRequest, dict]
        ] = None,
        *,
        parent: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> pagers.ListAiApplicationAgentsAsyncPager:
        r"""Lists agents active within the localized dataplane of
        the AI Application.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import agentregistryendpoint_v1

            async def sample_list_ai_application_agents():
                # Create a client
                client = agentregistryendpoint_v1.AgentRegistryEndpointAsyncClient()

                # Initialize request argument(s)
                request = agentregistryendpoint_v1.ListAiApplicationAgentsRequest(
                    parent="parent_value",
                )

                # Make the request
                page_result = client.list_ai_application_agents(request=request)

                # Handle the response
                async for response in page_result:
                    print(response)

        Args:
            request (Optional[Union[google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsRequest, dict]]):
                The request object. Request message for listing agents
                active within the localized dataplane.
            parent (:class:`str`):
                Required. The parent resource name, in the format
                ``projects/{project}/locations/{location}/aiApplications/{ai_application}``.

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry_async.AsyncRetry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.cloud.agentregistryendpoint_v1.services.agent_registry_endpoint.pagers.ListAiApplicationAgentsAsyncPager:
                Response message for listing agents
                active within the localized dataplane.
                Iterating over this object will yield
                results and resolve additional pages
                automatically.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent]
        has_flattened_params = (
            len([param for param in flattened_params if param is not None]) > 0
        )
        if request is not None and has_flattened_params:
            raise ValueError(
                "If the `request` argument is set, then none of "
                "the individual field arguments should be set."
            )

        # - Use the request object if provided (there's no risk of modifying the input as
        #   there are no flattened fields), or create one.
        if not isinstance(
            request, agentregistryendpoint_service.ListAiApplicationAgentsRequest
        ):
            request = agentregistryendpoint_service.ListAiApplicationAgentsRequest(
                request
            )

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if parent is not None:
            request.parent = parent

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.list_ai_application_agents
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._client._validate_universe_domain()

        # Send the request.
        response = await rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # This method is paged; wrap the response in a pager, which provides
        # an `__aiter__` convenience method.
        response = pagers.ListAiApplicationAgentsAsyncPager(
            method=rpc,
            request=request,
            response=response,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    async def list_ai_application_mcp_servers(
        self,
        request: Optional[
            Union[
                agentregistryendpoint_service.ListAiApplicationMcpServersRequest, dict
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> pagers.ListAiApplicationMcpServersAsyncPager:
        r"""Lists MCP servers active within the localized
        dataplane of the AI Application.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import agentregistryendpoint_v1

            async def sample_list_ai_application_mcp_servers():
                # Create a client
                client = agentregistryendpoint_v1.AgentRegistryEndpointAsyncClient()

                # Initialize request argument(s)
                request = agentregistryendpoint_v1.ListAiApplicationMcpServersRequest(
                    parent="parent_value",
                )

                # Make the request
                page_result = client.list_ai_application_mcp_servers(request=request)

                # Handle the response
                async for response in page_result:
                    print(response)

        Args:
            request (Optional[Union[google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersRequest, dict]]):
                The request object. Request message for listing MCP
                servers active within the localized
                dataplane.
            parent (:class:`str`):
                Required. The parent resource name, in the format
                ``projects/{project}/locations/{location}/aiApplications/{ai_application}``.

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry_async.AsyncRetry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.cloud.agentregistryendpoint_v1.services.agent_registry_endpoint.pagers.ListAiApplicationMcpServersAsyncPager:
                Response message for listing MCP
                servers active within the localized
                dataplane.

                Iterating over this object will yield
                results and resolve additional pages
                automatically.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent]
        has_flattened_params = (
            len([param for param in flattened_params if param is not None]) > 0
        )
        if request is not None and has_flattened_params:
            raise ValueError(
                "If the `request` argument is set, then none of "
                "the individual field arguments should be set."
            )

        # - Use the request object if provided (there's no risk of modifying the input as
        #   there are no flattened fields), or create one.
        if not isinstance(
            request, agentregistryendpoint_service.ListAiApplicationMcpServersRequest
        ):
            request = agentregistryendpoint_service.ListAiApplicationMcpServersRequest(
                request
            )

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if parent is not None:
            request.parent = parent

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.list_ai_application_mcp_servers
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._client._validate_universe_domain()

        # Send the request.
        response = await rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # This method is paged; wrap the response in a pager, which provides
        # an `__aiter__` convenience method.
        response = pagers.ListAiApplicationMcpServersAsyncPager(
            method=rpc,
            request=request,
            response=response,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    async def list_ai_application_endpoints(
        self,
        request: Optional[
            Union[agentregistryendpoint_service.ListAiApplicationEndpointsRequest, dict]
        ] = None,
        *,
        parent: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> pagers.ListAiApplicationEndpointsAsyncPager:
        r"""Lists endpoints active within the localized dataplane
        of the AI Application.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import agentregistryendpoint_v1

            async def sample_list_ai_application_endpoints():
                # Create a client
                client = agentregistryendpoint_v1.AgentRegistryEndpointAsyncClient()

                # Initialize request argument(s)
                request = agentregistryendpoint_v1.ListAiApplicationEndpointsRequest(
                    parent="parent_value",
                )

                # Make the request
                page_result = client.list_ai_application_endpoints(request=request)

                # Handle the response
                async for response in page_result:
                    print(response)

        Args:
            request (Optional[Union[google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsRequest, dict]]):
                The request object. Request message for listing endpoints
                active within the localized dataplane.
            parent (:class:`str`):
                Required. The parent resource name, in the format
                ``projects/{project}/locations/{location}/aiApplications/{ai_application}``.

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry_async.AsyncRetry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.cloud.agentregistryendpoint_v1.services.agent_registry_endpoint.pagers.ListAiApplicationEndpointsAsyncPager:
                Response message for listing
                endpoints active within the localized
                dataplane.

                Iterating over this object will yield
                results and resolve additional pages
                automatically.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent]
        has_flattened_params = (
            len([param for param in flattened_params if param is not None]) > 0
        )
        if request is not None and has_flattened_params:
            raise ValueError(
                "If the `request` argument is set, then none of "
                "the individual field arguments should be set."
            )

        # - Use the request object if provided (there's no risk of modifying the input as
        #   there are no flattened fields), or create one.
        if not isinstance(
            request, agentregistryendpoint_service.ListAiApplicationEndpointsRequest
        ):
            request = agentregistryendpoint_service.ListAiApplicationEndpointsRequest(
                request
            )

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if parent is not None:
            request.parent = parent

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.list_ai_application_endpoints
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._client._validate_universe_domain()

        # Send the request.
        response = await rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # This method is paged; wrap the response in a pager, which provides
        # an `__aiter__` convenience method.
        response = pagers.ListAiApplicationEndpointsAsyncPager(
            method=rpc,
            request=request,
            response=response,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    async def __aenter__(self) -> "AgentRegistryEndpointAsyncClient":
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.transport.close()


DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


__all__ = ("AgentRegistryEndpointAsyncClient",)
