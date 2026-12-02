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
from typing import (
    Any,
    AsyncIterator,
    Awaitable,
    Callable,
    Iterator,
    Optional,
    Sequence,
    Tuple,
    Union,
)

from google.api_core import gapic_v1
from google.api_core import retry as retries
from google.api_core import retry_async as retries_async

try:
    OptionalRetry = Union[retries.Retry, gapic_v1.method._MethodDefault, None]
    OptionalAsyncRetry = Union[
        retries_async.AsyncRetry, gapic_v1.method._MethodDefault, None
    ]
except AttributeError:  # pragma: NO COVER
    OptionalRetry = Union[retries.Retry, object, None]  # type: ignore
    OptionalAsyncRetry = Union[retries_async.AsyncRetry, object, None]  # type: ignore

import google.cloud.agentregistry.v1.agent_pb2 as agent_pb2  # type: ignore
import google.cloud.agentregistry.v1.endpoint_pb2 as endpoint_pb2  # type: ignore
import google.cloud.agentregistry.v1.mcp_server_pb2 as mcp_server_pb2  # type: ignore

from google.cloud.agentregistryendpoint_v1.types import agentregistryendpoint_service


class ListAiApplicationAgentsPager:
    """A pager for iterating through ``list_ai_application_agents`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``agents`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``ListAiApplicationAgents`` requests and continue to iterate
    through the ``agents`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., agentregistryendpoint_service.ListAiApplicationAgentsResponse
        ],
        request: agentregistryendpoint_service.ListAiApplicationAgentsRequest,
        response: agentregistryendpoint_service.ListAiApplicationAgentsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsRequest):
                The initial request object.
            response (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsResponse):
                The initial response object.
            retry (google.api_core.retry.Retry): Designation of what errors,
                if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        """
        self._method = method
        self._request = agentregistryendpoint_service.ListAiApplicationAgentsRequest(
            request
        )
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(
        self,
    ) -> Iterator[agentregistryendpoint_service.ListAiApplicationAgentsResponse]:
        yield self._response
        while self._response.next_page_token:
            self._request.page_token = self._response.next_page_token
            self._response = self._method(
                self._request,
                retry=self._retry,
                timeout=self._timeout,
                metadata=self._metadata,
            )
            yield self._response

    def __iter__(self) -> Iterator[agent_pb2.Agent]:
        for page in self.pages:
            yield from page.agents

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class ListAiApplicationAgentsAsyncPager:
    """A pager for iterating through ``list_ai_application_agents`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``agents`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``ListAiApplicationAgents`` requests and continue to iterate
    through the ``agents`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ...,
            Awaitable[agentregistryendpoint_service.ListAiApplicationAgentsResponse],
        ],
        request: agentregistryendpoint_service.ListAiApplicationAgentsRequest,
        response: agentregistryendpoint_service.ListAiApplicationAgentsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsRequest):
                The initial request object.
            response (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationAgentsResponse):
                The initial response object.
            retry (google.api_core.retry.AsyncRetry): Designation of what errors,
                if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        """
        self._method = method
        self._request = agentregistryendpoint_service.ListAiApplicationAgentsRequest(
            request
        )
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[agentregistryendpoint_service.ListAiApplicationAgentsResponse]:
        yield self._response
        while self._response.next_page_token:
            self._request.page_token = self._response.next_page_token
            self._response = await self._method(
                self._request,
                retry=self._retry,
                timeout=self._timeout,
                metadata=self._metadata,
            )
            yield self._response

    def __aiter__(self) -> AsyncIterator[agent_pb2.Agent]:
        async def async_generator():
            async for page in self.pages:
                for response in page.agents:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class ListAiApplicationMcpServersPager:
    """A pager for iterating through ``list_ai_application_mcp_servers`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``mcp_servers`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``ListAiApplicationMcpServers`` requests and continue to iterate
    through the ``mcp_servers`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., agentregistryendpoint_service.ListAiApplicationMcpServersResponse
        ],
        request: agentregistryendpoint_service.ListAiApplicationMcpServersRequest,
        response: agentregistryendpoint_service.ListAiApplicationMcpServersResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersRequest):
                The initial request object.
            response (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersResponse):
                The initial response object.
            retry (google.api_core.retry.Retry): Designation of what errors,
                if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        """
        self._method = method
        self._request = (
            agentregistryendpoint_service.ListAiApplicationMcpServersRequest(request)
        )
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(
        self,
    ) -> Iterator[agentregistryendpoint_service.ListAiApplicationMcpServersResponse]:
        yield self._response
        while self._response.next_page_token:
            self._request.page_token = self._response.next_page_token
            self._response = self._method(
                self._request,
                retry=self._retry,
                timeout=self._timeout,
                metadata=self._metadata,
            )
            yield self._response

    def __iter__(self) -> Iterator[mcp_server_pb2.McpServer]:
        for page in self.pages:
            yield from page.mcp_servers

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class ListAiApplicationMcpServersAsyncPager:
    """A pager for iterating through ``list_ai_application_mcp_servers`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``mcp_servers`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``ListAiApplicationMcpServers`` requests and continue to iterate
    through the ``mcp_servers`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ...,
            Awaitable[
                agentregistryendpoint_service.ListAiApplicationMcpServersResponse
            ],
        ],
        request: agentregistryendpoint_service.ListAiApplicationMcpServersRequest,
        response: agentregistryendpoint_service.ListAiApplicationMcpServersResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersRequest):
                The initial request object.
            response (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationMcpServersResponse):
                The initial response object.
            retry (google.api_core.retry.AsyncRetry): Designation of what errors,
                if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        """
        self._method = method
        self._request = (
            agentregistryendpoint_service.ListAiApplicationMcpServersRequest(request)
        )
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[
        agentregistryendpoint_service.ListAiApplicationMcpServersResponse
    ]:
        yield self._response
        while self._response.next_page_token:
            self._request.page_token = self._response.next_page_token
            self._response = await self._method(
                self._request,
                retry=self._retry,
                timeout=self._timeout,
                metadata=self._metadata,
            )
            yield self._response

    def __aiter__(self) -> AsyncIterator[mcp_server_pb2.McpServer]:
        async def async_generator():
            async for page in self.pages:
                for response in page.mcp_servers:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class ListAiApplicationEndpointsPager:
    """A pager for iterating through ``list_ai_application_endpoints`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``endpoints`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``ListAiApplicationEndpoints`` requests and continue to iterate
    through the ``endpoints`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., agentregistryendpoint_service.ListAiApplicationEndpointsResponse
        ],
        request: agentregistryendpoint_service.ListAiApplicationEndpointsRequest,
        response: agentregistryendpoint_service.ListAiApplicationEndpointsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsRequest):
                The initial request object.
            response (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsResponse):
                The initial response object.
            retry (google.api_core.retry.Retry): Designation of what errors,
                if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        """
        self._method = method
        self._request = agentregistryendpoint_service.ListAiApplicationEndpointsRequest(
            request
        )
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(
        self,
    ) -> Iterator[agentregistryendpoint_service.ListAiApplicationEndpointsResponse]:
        yield self._response
        while self._response.next_page_token:
            self._request.page_token = self._response.next_page_token
            self._response = self._method(
                self._request,
                retry=self._retry,
                timeout=self._timeout,
                metadata=self._metadata,
            )
            yield self._response

    def __iter__(self) -> Iterator[endpoint_pb2.Endpoint]:
        for page in self.pages:
            yield from page.endpoints

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class ListAiApplicationEndpointsAsyncPager:
    """A pager for iterating through ``list_ai_application_endpoints`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``endpoints`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``ListAiApplicationEndpoints`` requests and continue to iterate
    through the ``endpoints`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ...,
            Awaitable[agentregistryendpoint_service.ListAiApplicationEndpointsResponse],
        ],
        request: agentregistryendpoint_service.ListAiApplicationEndpointsRequest,
        response: agentregistryendpoint_service.ListAiApplicationEndpointsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsRequest):
                The initial request object.
            response (google.cloud.agentregistryendpoint_v1.types.ListAiApplicationEndpointsResponse):
                The initial response object.
            retry (google.api_core.retry.AsyncRetry): Designation of what errors,
                if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        """
        self._method = method
        self._request = agentregistryendpoint_service.ListAiApplicationEndpointsRequest(
            request
        )
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[
        agentregistryendpoint_service.ListAiApplicationEndpointsResponse
    ]:
        yield self._response
        while self._response.next_page_token:
            self._request.page_token = self._response.next_page_token
            self._response = await self._method(
                self._request,
                retry=self._retry,
                timeout=self._timeout,
                metadata=self._metadata,
            )
            yield self._response

    def __aiter__(self) -> AsyncIterator[endpoint_pb2.Endpoint]:
        async def async_generator():
            async for page in self.pages:
                for response in page.endpoints:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)
