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

from google.cloud.dataproc_v1.types import sessions, shared, spark_common


class ListSessionsPager:
    """A pager for iterating through ``list_sessions`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.ListSessionsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``sessions`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``ListSessions`` requests and continue to iterate
    through the ``sessions`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.ListSessionsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., sessions.ListSessionsResponse],
        request: sessions.ListSessionsRequest,
        response: sessions.ListSessionsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.ListSessionsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.ListSessionsResponse):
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
        self._request = sessions.ListSessionsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[sessions.ListSessionsResponse]:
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

    def __iter__(self) -> Iterator[sessions.Session]:
        for page in self.pages:
            yield from page.sessions

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class ListSessionsAsyncPager:
    """A pager for iterating through ``list_sessions`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.ListSessionsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``sessions`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``ListSessions`` requests and continue to iterate
    through the ``sessions`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.ListSessionsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., Awaitable[sessions.ListSessionsResponse]],
        request: sessions.ListSessionsRequest,
        response: sessions.ListSessionsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.ListSessionsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.ListSessionsResponse):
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
        self._request = sessions.ListSessionsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(self) -> AsyncIterator[sessions.ListSessionsResponse]:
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

    def __aiter__(self) -> AsyncIterator[sessions.Session]:
        async def async_generator():
            async for page in self.pages:
                for response in page.sessions:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationsPager:
    """A pager for iterating through ``search_session_spark_applications`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_applications`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplications`` requests and continue to iterate
    through the ``spark_applications`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., sessions.SearchSessionSparkApplicationsResponse],
        request: sessions.SearchSessionSparkApplicationsRequest,
        response: sessions.SearchSessionSparkApplicationsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[sessions.SearchSessionSparkApplicationsResponse]:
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

    def __iter__(self) -> Iterator[shared.SparkApplication]:
        for page in self.pages:
            yield from page.spark_applications

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationsAsyncPager:
    """A pager for iterating through ``search_session_spark_applications`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_applications`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplications`` requests and continue to iterate
    through the ``spark_applications`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[sessions.SearchSessionSparkApplicationsResponse]
        ],
        request: sessions.SearchSessionSparkApplicationsRequest,
        response: sessions.SearchSessionSparkApplicationsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationsResponse]:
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

    def __aiter__(self) -> AsyncIterator[shared.SparkApplication]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_applications:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationJobsPager:
    """A pager for iterating through ``search_session_spark_application_jobs`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_jobs`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationJobs`` requests and continue to iterate
    through the ``spark_application_jobs`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., sessions.SearchSessionSparkApplicationJobsResponse],
        request: sessions.SearchSessionSparkApplicationJobsRequest,
        response: sessions.SearchSessionSparkApplicationJobsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationJobsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[sessions.SearchSessionSparkApplicationJobsResponse]:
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

    def __iter__(self) -> Iterator[spark_common.JobData]:
        for page in self.pages:
            yield from page.spark_application_jobs

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationJobsAsyncPager:
    """A pager for iterating through ``search_session_spark_application_jobs`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_jobs`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationJobs`` requests and continue to iterate
    through the ``spark_application_jobs`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[sessions.SearchSessionSparkApplicationJobsResponse]
        ],
        request: sessions.SearchSessionSparkApplicationJobsRequest,
        response: sessions.SearchSessionSparkApplicationJobsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationJobsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationJobsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationJobsResponse]:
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

    def __aiter__(self) -> AsyncIterator[spark_common.JobData]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_jobs:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationStagesPager:
    """A pager for iterating through ``search_session_spark_application_stages`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stages`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationStages`` requests and continue to iterate
    through the ``spark_application_stages`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., sessions.SearchSessionSparkApplicationStagesResponse],
        request: sessions.SearchSessionSparkApplicationStagesRequest,
        response: sessions.SearchSessionSparkApplicationStagesResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesResponse):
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
        self._request = sessions.SearchSessionSparkApplicationStagesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[sessions.SearchSessionSparkApplicationStagesResponse]:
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

    def __iter__(self) -> Iterator[spark_common.StageData]:
        for page in self.pages:
            yield from page.spark_application_stages

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationStagesAsyncPager:
    """A pager for iterating through ``search_session_spark_application_stages`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stages`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationStages`` requests and continue to iterate
    through the ``spark_application_stages`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[sessions.SearchSessionSparkApplicationStagesResponse]
        ],
        request: sessions.SearchSessionSparkApplicationStagesRequest,
        response: sessions.SearchSessionSparkApplicationStagesResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStagesResponse):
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
        self._request = sessions.SearchSessionSparkApplicationStagesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationStagesResponse]:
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

    def __aiter__(self) -> AsyncIterator[spark_common.StageData]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_stages:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationStageAttemptsPager:
    """A pager for iterating through ``search_session_spark_application_stage_attempts`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stage_attempts`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationStageAttempts`` requests and continue to iterate
    through the ``spark_application_stage_attempts`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., sessions.SearchSessionSparkApplicationStageAttemptsResponse
        ],
        request: sessions.SearchSessionSparkApplicationStageAttemptsRequest,
        response: sessions.SearchSessionSparkApplicationStageAttemptsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationStageAttemptsRequest(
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
    ) -> Iterator[sessions.SearchSessionSparkApplicationStageAttemptsResponse]:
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

    def __iter__(self) -> Iterator[spark_common.StageData]:
        for page in self.pages:
            yield from page.spark_application_stage_attempts

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationStageAttemptsAsyncPager:
    """A pager for iterating through ``search_session_spark_application_stage_attempts`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stage_attempts`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationStageAttempts`` requests and continue to iterate
    through the ``spark_application_stage_attempts`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[sessions.SearchSessionSparkApplicationStageAttemptsResponse]
        ],
        request: sessions.SearchSessionSparkApplicationStageAttemptsRequest,
        response: sessions.SearchSessionSparkApplicationStageAttemptsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationStageAttemptsRequest(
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
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationStageAttemptsResponse]:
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

    def __aiter__(self) -> AsyncIterator[spark_common.StageData]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_stage_attempts:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationStageAttemptTasksPager:
    """A pager for iterating through ``search_session_spark_application_stage_attempt_tasks`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stage_attempt_tasks`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationStageAttemptTasks`` requests and continue to iterate
    through the ``spark_application_stage_attempt_tasks`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., sessions.SearchSessionSparkApplicationStageAttemptTasksResponse
        ],
        request: sessions.SearchSessionSparkApplicationStageAttemptTasksRequest,
        response: sessions.SearchSessionSparkApplicationStageAttemptTasksResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksResponse):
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
        self._request = sessions.SearchSessionSparkApplicationStageAttemptTasksRequest(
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
    ) -> Iterator[sessions.SearchSessionSparkApplicationStageAttemptTasksResponse]:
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

    def __iter__(self) -> Iterator[spark_common.TaskData]:
        for page in self.pages:
            yield from page.spark_application_stage_attempt_tasks

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationStageAttemptTasksAsyncPager:
    """A pager for iterating through ``search_session_spark_application_stage_attempt_tasks`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stage_attempt_tasks`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationStageAttemptTasks`` requests and continue to iterate
    through the ``spark_application_stage_attempt_tasks`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ...,
            Awaitable[sessions.SearchSessionSparkApplicationStageAttemptTasksResponse],
        ],
        request: sessions.SearchSessionSparkApplicationStageAttemptTasksRequest,
        response: sessions.SearchSessionSparkApplicationStageAttemptTasksResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationStageAttemptTasksResponse):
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
        self._request = sessions.SearchSessionSparkApplicationStageAttemptTasksRequest(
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
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationStageAttemptTasksResponse]:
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

    def __aiter__(self) -> AsyncIterator[spark_common.TaskData]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_stage_attempt_tasks:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationExecutorsPager:
    """A pager for iterating through ``search_session_spark_application_executors`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_executors`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationExecutors`` requests and continue to iterate
    through the ``spark_application_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., sessions.SearchSessionSparkApplicationExecutorsResponse],
        request: sessions.SearchSessionSparkApplicationExecutorsRequest,
        response: sessions.SearchSessionSparkApplicationExecutorsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationExecutorsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(
        self,
    ) -> Iterator[sessions.SearchSessionSparkApplicationExecutorsResponse]:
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

    def __iter__(self) -> Iterator[spark_common.ExecutorSummary]:
        for page in self.pages:
            yield from page.spark_application_executors

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationExecutorsAsyncPager:
    """A pager for iterating through ``search_session_spark_application_executors`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_executors`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationExecutors`` requests and continue to iterate
    through the ``spark_application_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[sessions.SearchSessionSparkApplicationExecutorsResponse]
        ],
        request: sessions.SearchSessionSparkApplicationExecutorsRequest,
        response: sessions.SearchSessionSparkApplicationExecutorsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorsResponse):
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
        self._request = sessions.SearchSessionSparkApplicationExecutorsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationExecutorsResponse]:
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

    def __aiter__(self) -> AsyncIterator[spark_common.ExecutorSummary]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_executors:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationExecutorStageSummaryPager:
    """A pager for iterating through ``search_session_spark_application_executor_stage_summary`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stage_executors`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationExecutorStageSummary`` requests and continue to iterate
    through the ``spark_application_stage_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse
        ],
        request: sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest,
        response: sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryResponse):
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
            sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest(request)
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
    ) -> Iterator[sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse]:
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

    def __iter__(self) -> Iterator[spark_common.ExecutorStageSummary]:
        for page in self.pages:
            yield from page.spark_application_stage_executors

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationExecutorStageSummaryAsyncPager:
    """A pager for iterating through ``search_session_spark_application_executor_stage_summary`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stage_executors`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationExecutorStageSummary`` requests and continue to iterate
    through the ``spark_application_stage_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ...,
            Awaitable[
                sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse
            ],
        ],
        request: sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest,
        response: sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationExecutorStageSummaryResponse):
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
            sessions.SearchSessionSparkApplicationExecutorStageSummaryRequest(request)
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
        sessions.SearchSessionSparkApplicationExecutorStageSummaryResponse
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

    def __aiter__(self) -> AsyncIterator[spark_common.ExecutorStageSummary]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_stage_executors:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationSqlQueriesPager:
    """A pager for iterating through ``search_session_spark_application_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_sql_queries`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationSqlQueries`` requests and continue to iterate
    through the ``spark_application_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., sessions.SearchSessionSparkApplicationSqlQueriesResponse],
        request: sessions.SearchSessionSparkApplicationSqlQueriesRequest,
        response: sessions.SearchSessionSparkApplicationSqlQueriesResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesResponse):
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
        self._request = sessions.SearchSessionSparkApplicationSqlQueriesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(
        self,
    ) -> Iterator[sessions.SearchSessionSparkApplicationSqlQueriesResponse]:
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

    def __iter__(self) -> Iterator[spark_common.SqlExecutionUiData]:
        for page in self.pages:
            yield from page.spark_application_sql_queries

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationSqlQueriesAsyncPager:
    """A pager for iterating through ``search_session_spark_application_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_sql_queries`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationSqlQueries`` requests and continue to iterate
    through the ``spark_application_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[sessions.SearchSessionSparkApplicationSqlQueriesResponse]
        ],
        request: sessions.SearchSessionSparkApplicationSqlQueriesRequest,
        response: sessions.SearchSessionSparkApplicationSqlQueriesResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationSqlQueriesResponse):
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
        self._request = sessions.SearchSessionSparkApplicationSqlQueriesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationSqlQueriesResponse]:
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

    def __aiter__(self) -> AsyncIterator[spark_common.SqlExecutionUiData]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_sql_queries:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationNativeSqlQueriesPager:
    """A pager for iterating through ``search_session_spark_application_native_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_native_sql_queries`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSessionSparkApplicationNativeSqlQueries`` requests and continue to iterate
    through the ``spark_application_native_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse
        ],
        request: sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest,
        response: sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesResponse):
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
        self._request = sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest(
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
    ) -> Iterator[sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse]:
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

    def __iter__(self) -> Iterator[spark_common.NativeSqlExecutionUiData]:
        for page in self.pages:
            yield from page.spark_application_native_sql_queries

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSessionSparkApplicationNativeSqlQueriesAsyncPager:
    """A pager for iterating through ``search_session_spark_application_native_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_native_sql_queries`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSessionSparkApplicationNativeSqlQueries`` requests and continue to iterate
    through the ``spark_application_native_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ...,
            Awaitable[sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse],
        ],
        request: sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest,
        response: sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSessionSparkApplicationNativeSqlQueriesResponse):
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
        self._request = sessions.SearchSessionSparkApplicationNativeSqlQueriesRequest(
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
    ) -> AsyncIterator[sessions.SearchSessionSparkApplicationNativeSqlQueriesResponse]:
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

    def __aiter__(self) -> AsyncIterator[spark_common.NativeSqlExecutionUiData]:
        async def async_generator():
            async for page in self.pages:
                for response in page.spark_application_native_sql_queries:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)
