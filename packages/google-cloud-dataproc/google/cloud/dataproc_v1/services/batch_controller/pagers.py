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

from google.cloud.dataproc_v1.types import batches, shared, spark_common


class ListBatchesPager:
    """A pager for iterating through ``list_batches`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.ListBatchesResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``batches`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``ListBatches`` requests and continue to iterate
    through the ``batches`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.ListBatchesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.ListBatchesResponse],
        request: batches.ListBatchesRequest,
        response: batches.ListBatchesResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.ListBatchesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.ListBatchesResponse):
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
        self._request = batches.ListBatchesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.ListBatchesResponse]:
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

    def __iter__(self) -> Iterator[batches.Batch]:
        for page in self.pages:
            yield from page.batches

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class ListBatchesAsyncPager:
    """A pager for iterating through ``list_batches`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.ListBatchesResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``batches`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``ListBatches`` requests and continue to iterate
    through the ``batches`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.ListBatchesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., Awaitable[batches.ListBatchesResponse]],
        request: batches.ListBatchesRequest,
        response: batches.ListBatchesResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.ListBatchesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.ListBatchesResponse):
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
        self._request = batches.ListBatchesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(self) -> AsyncIterator[batches.ListBatchesResponse]:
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

    def __aiter__(self) -> AsyncIterator[batches.Batch]:
        async def async_generator():
            async for page in self.pages:
                for response in page.batches:
                    yield response

        return async_generator()

    def __repr__(self) -> str:
        return "{0}<{1!r}>".format(self.__class__.__name__, self._response)


class SearchSparkApplicationsPager:
    """A pager for iterating through ``search_spark_applications`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_applications`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplications`` requests and continue to iterate
    through the ``spark_applications`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationsResponse],
        request: batches.SearchSparkApplicationsRequest,
        response: batches.SearchSparkApplicationsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationsResponse):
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
        self._request = batches.SearchSparkApplicationsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.SearchSparkApplicationsResponse]:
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


class SearchSparkApplicationsAsyncPager:
    """A pager for iterating through ``search_spark_applications`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_applications`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplications`` requests and continue to iterate
    through the ``spark_applications`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., Awaitable[batches.SearchSparkApplicationsResponse]],
        request: batches.SearchSparkApplicationsRequest,
        response: batches.SearchSparkApplicationsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationsResponse):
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
        self._request = batches.SearchSparkApplicationsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(self) -> AsyncIterator[batches.SearchSparkApplicationsResponse]:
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


class SearchSparkApplicationJobsPager:
    """A pager for iterating through ``search_spark_application_jobs`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationJobsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_jobs`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationJobs`` requests and continue to iterate
    through the ``spark_application_jobs`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationJobsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationJobsResponse],
        request: batches.SearchSparkApplicationJobsRequest,
        response: batches.SearchSparkApplicationJobsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationJobsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationJobsResponse):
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
        self._request = batches.SearchSparkApplicationJobsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.SearchSparkApplicationJobsResponse]:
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


class SearchSparkApplicationJobsAsyncPager:
    """A pager for iterating through ``search_spark_application_jobs`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationJobsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_jobs`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationJobs`` requests and continue to iterate
    through the ``spark_application_jobs`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationJobsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., Awaitable[batches.SearchSparkApplicationJobsResponse]],
        request: batches.SearchSparkApplicationJobsRequest,
        response: batches.SearchSparkApplicationJobsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationJobsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationJobsResponse):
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
        self._request = batches.SearchSparkApplicationJobsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(self) -> AsyncIterator[batches.SearchSparkApplicationJobsResponse]:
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


class SearchSparkApplicationStagesPager:
    """A pager for iterating through ``search_spark_application_stages`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStagesResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stages`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationStages`` requests and continue to iterate
    through the ``spark_application_stages`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStagesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationStagesResponse],
        request: batches.SearchSparkApplicationStagesRequest,
        response: batches.SearchSparkApplicationStagesResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationStagesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationStagesResponse):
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
        self._request = batches.SearchSparkApplicationStagesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.SearchSparkApplicationStagesResponse]:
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


class SearchSparkApplicationStagesAsyncPager:
    """A pager for iterating through ``search_spark_application_stages`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStagesResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stages`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationStages`` requests and continue to iterate
    through the ``spark_application_stages`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStagesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., Awaitable[batches.SearchSparkApplicationStagesResponse]],
        request: batches.SearchSparkApplicationStagesRequest,
        response: batches.SearchSparkApplicationStagesResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationStagesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationStagesResponse):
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
        self._request = batches.SearchSparkApplicationStagesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[batches.SearchSparkApplicationStagesResponse]:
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


class SearchSparkApplicationStageAttemptsPager:
    """A pager for iterating through ``search_spark_application_stage_attempts`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stage_attempts`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationStageAttempts`` requests and continue to iterate
    through the ``spark_application_stage_attempts`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationStageAttemptsResponse],
        request: batches.SearchSparkApplicationStageAttemptsRequest,
        response: batches.SearchSparkApplicationStageAttemptsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsResponse):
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
        self._request = batches.SearchSparkApplicationStageAttemptsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.SearchSparkApplicationStageAttemptsResponse]:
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


class SearchSparkApplicationStageAttemptsAsyncPager:
    """A pager for iterating through ``search_spark_application_stage_attempts`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stage_attempts`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationStageAttempts`` requests and continue to iterate
    through the ``spark_application_stage_attempts`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[batches.SearchSparkApplicationStageAttemptsResponse]
        ],
        request: batches.SearchSparkApplicationStageAttemptsRequest,
        response: batches.SearchSparkApplicationStageAttemptsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptsResponse):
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
        self._request = batches.SearchSparkApplicationStageAttemptsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[batches.SearchSparkApplicationStageAttemptsResponse]:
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


class SearchSparkApplicationStageAttemptTasksPager:
    """A pager for iterating through ``search_spark_application_stage_attempt_tasks`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stage_attempt_tasks`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationStageAttemptTasks`` requests and continue to iterate
    through the ``spark_application_stage_attempt_tasks`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationStageAttemptTasksResponse],
        request: batches.SearchSparkApplicationStageAttemptTasksRequest,
        response: batches.SearchSparkApplicationStageAttemptTasksResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksResponse):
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
        self._request = batches.SearchSparkApplicationStageAttemptTasksRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(
        self,
    ) -> Iterator[batches.SearchSparkApplicationStageAttemptTasksResponse]:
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


class SearchSparkApplicationStageAttemptTasksAsyncPager:
    """A pager for iterating through ``search_spark_application_stage_attempt_tasks`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stage_attempt_tasks`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationStageAttemptTasks`` requests and continue to iterate
    through the ``spark_application_stage_attempt_tasks`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[batches.SearchSparkApplicationStageAttemptTasksResponse]
        ],
        request: batches.SearchSparkApplicationStageAttemptTasksRequest,
        response: batches.SearchSparkApplicationStageAttemptTasksResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationStageAttemptTasksResponse):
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
        self._request = batches.SearchSparkApplicationStageAttemptTasksRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[batches.SearchSparkApplicationStageAttemptTasksResponse]:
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


class SearchSparkApplicationExecutorsPager:
    """A pager for iterating through ``search_spark_application_executors`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_executors`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationExecutors`` requests and continue to iterate
    through the ``spark_application_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationExecutorsResponse],
        request: batches.SearchSparkApplicationExecutorsRequest,
        response: batches.SearchSparkApplicationExecutorsResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsResponse):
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
        self._request = batches.SearchSparkApplicationExecutorsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.SearchSparkApplicationExecutorsResponse]:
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


class SearchSparkApplicationExecutorsAsyncPager:
    """A pager for iterating through ``search_spark_application_executors`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_executors`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationExecutors`` requests and continue to iterate
    through the ``spark_application_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[batches.SearchSparkApplicationExecutorsResponse]
        ],
        request: batches.SearchSparkApplicationExecutorsRequest,
        response: batches.SearchSparkApplicationExecutorsResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorsResponse):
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
        self._request = batches.SearchSparkApplicationExecutorsRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[batches.SearchSparkApplicationExecutorsResponse]:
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


class SearchSparkApplicationExecutorStageSummaryPager:
    """A pager for iterating through ``search_spark_application_executor_stage_summary`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_stage_executors`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationExecutorStageSummary`` requests and continue to iterate
    through the ``spark_application_stage_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., batches.SearchSparkApplicationExecutorStageSummaryResponse
        ],
        request: batches.SearchSparkApplicationExecutorStageSummaryRequest,
        response: batches.SearchSparkApplicationExecutorStageSummaryResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryResponse):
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
        self._request = batches.SearchSparkApplicationExecutorStageSummaryRequest(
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
    ) -> Iterator[batches.SearchSparkApplicationExecutorStageSummaryResponse]:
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


class SearchSparkApplicationExecutorStageSummaryAsyncPager:
    """A pager for iterating through ``search_spark_application_executor_stage_summary`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_stage_executors`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationExecutorStageSummary`` requests and continue to iterate
    through the ``spark_application_stage_executors`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[batches.SearchSparkApplicationExecutorStageSummaryResponse]
        ],
        request: batches.SearchSparkApplicationExecutorStageSummaryRequest,
        response: batches.SearchSparkApplicationExecutorStageSummaryResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationExecutorStageSummaryResponse):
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
        self._request = batches.SearchSparkApplicationExecutorStageSummaryRequest(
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
    ) -> AsyncIterator[batches.SearchSparkApplicationExecutorStageSummaryResponse]:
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


class SearchSparkApplicationSqlQueriesPager:
    """A pager for iterating through ``search_spark_application_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_sql_queries`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationSqlQueries`` requests and continue to iterate
    through the ``spark_application_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationSqlQueriesResponse],
        request: batches.SearchSparkApplicationSqlQueriesRequest,
        response: batches.SearchSparkApplicationSqlQueriesResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesResponse):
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
        self._request = batches.SearchSparkApplicationSqlQueriesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.SearchSparkApplicationSqlQueriesResponse]:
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


class SearchSparkApplicationSqlQueriesAsyncPager:
    """A pager for iterating through ``search_spark_application_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_sql_queries`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationSqlQueries`` requests and continue to iterate
    through the ``spark_application_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[batches.SearchSparkApplicationSqlQueriesResponse]
        ],
        request: batches.SearchSparkApplicationSqlQueriesRequest,
        response: batches.SearchSparkApplicationSqlQueriesResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationSqlQueriesResponse):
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
        self._request = batches.SearchSparkApplicationSqlQueriesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[batches.SearchSparkApplicationSqlQueriesResponse]:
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


class SearchSparkApplicationNativeSqlQueriesPager:
    """A pager for iterating through ``search_spark_application_native_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesResponse` object, and
    provides an ``__iter__`` method to iterate through its
    ``spark_application_native_sql_queries`` field.

    If there are more pages, the ``__iter__`` method will make additional
    ``SearchSparkApplicationNativeSqlQueries`` requests and continue to iterate
    through the ``spark_application_native_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[..., batches.SearchSparkApplicationNativeSqlQueriesResponse],
        request: batches.SearchSparkApplicationNativeSqlQueriesRequest,
        response: batches.SearchSparkApplicationNativeSqlQueriesResponse,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiate the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesResponse):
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
        self._request = batches.SearchSparkApplicationNativeSqlQueriesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    def pages(self) -> Iterator[batches.SearchSparkApplicationNativeSqlQueriesResponse]:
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


class SearchSparkApplicationNativeSqlQueriesAsyncPager:
    """A pager for iterating through ``search_spark_application_native_sql_queries`` requests.

    This class thinly wraps an initial
    :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesResponse` object, and
    provides an ``__aiter__`` method to iterate through its
    ``spark_application_native_sql_queries`` field.

    If there are more pages, the ``__aiter__`` method will make additional
    ``SearchSparkApplicationNativeSqlQueries`` requests and continue to iterate
    through the ``spark_application_native_sql_queries`` field on the
    corresponding responses.

    All the usual :class:`google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesResponse`
    attributes are available on the pager. If multiple requests are made, only
    the most recent response is retained, and thus used for attribute lookup.
    """

    def __init__(
        self,
        method: Callable[
            ..., Awaitable[batches.SearchSparkApplicationNativeSqlQueriesResponse]
        ],
        request: batches.SearchSparkApplicationNativeSqlQueriesRequest,
        response: batches.SearchSparkApplicationNativeSqlQueriesResponse,
        *,
        retry: OptionalAsyncRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ):
        """Instantiates the pager.

        Args:
            method (Callable): The method that was originally called, and
                which instantiated this pager.
            request (google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesRequest):
                The initial request object.
            response (google.cloud.dataproc_v1.types.SearchSparkApplicationNativeSqlQueriesResponse):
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
        self._request = batches.SearchSparkApplicationNativeSqlQueriesRequest(request)
        self._response = response
        self._retry = retry
        self._timeout = timeout
        self._metadata = metadata

    def __getattr__(self, name: str) -> Any:
        return getattr(self._response, name)

    @property
    async def pages(
        self,
    ) -> AsyncIterator[batches.SearchSparkApplicationNativeSqlQueriesResponse]:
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
