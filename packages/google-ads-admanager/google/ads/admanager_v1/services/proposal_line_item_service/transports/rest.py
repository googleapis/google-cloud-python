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
from google.ads.admanager_v1.types import (
    proposal_line_item_messages,
    proposal_line_item_service,
)

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseProposalLineItemServiceRestTransport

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


class ProposalLineItemServiceRestInterceptor:
    """Interceptor for ProposalLineItemService.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the ProposalLineItemServiceRestTransport.

    .. code-block:: python
        class MyCustomProposalLineItemServiceInterceptor(ProposalLineItemServiceRestInterceptor):
            def pre_batch_archive_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_archive_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_create_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_create_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_pause_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_pause_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_release_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_release_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_reserve_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_reserve_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_resume_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_resume_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_unarchive_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_unarchive_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_update_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_update_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_proposal_line_item(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_proposal_line_item(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_proposal_line_item(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_proposal_line_item(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_proposal_line_items(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_proposal_line_items(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_proposal_line_item(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_proposal_line_item(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = ProposalLineItemServiceRestTransport(interceptor=MyCustomProposalLineItemServiceInterceptor())
        client = ProposalLineItemServiceClient(transport=transport)


    """

    def pre_batch_archive_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchArchiveProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchArchiveProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_archive_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_archive_proposal_line_items(
        self, response: proposal_line_item_service.BatchArchiveProposalLineItemsResponse
    ) -> proposal_line_item_service.BatchArchiveProposalLineItemsResponse:
        """Post-rpc interceptor for batch_archive_proposal_line_items

        DEPRECATED. Please use the `post_batch_archive_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_archive_proposal_line_items` interceptor runs
        before the `post_batch_archive_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_archive_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchArchiveProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchArchiveProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_archive_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_archive_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_archive_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_archive_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_archive_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_archive_proposal_line_items` will be passed to
        `post_batch_archive_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_batch_create_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchCreateProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchCreateProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_create_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_create_proposal_line_items(
        self, response: proposal_line_item_service.BatchCreateProposalLineItemsResponse
    ) -> proposal_line_item_service.BatchCreateProposalLineItemsResponse:
        """Post-rpc interceptor for batch_create_proposal_line_items

        DEPRECATED. Please use the `post_batch_create_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_create_proposal_line_items` interceptor runs
        before the `post_batch_create_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_create_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchCreateProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchCreateProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_create_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_create_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_create_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_create_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_create_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_create_proposal_line_items` will be passed to
        `post_batch_create_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_batch_pause_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchPauseProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchPauseProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_pause_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_pause_proposal_line_items(
        self, response: proposal_line_item_service.BatchPauseProposalLineItemsResponse
    ) -> proposal_line_item_service.BatchPauseProposalLineItemsResponse:
        """Post-rpc interceptor for batch_pause_proposal_line_items

        DEPRECATED. Please use the `post_batch_pause_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_pause_proposal_line_items` interceptor runs
        before the `post_batch_pause_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_pause_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchPauseProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchPauseProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_pause_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_pause_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_pause_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_pause_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_pause_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_pause_proposal_line_items` will be passed to
        `post_batch_pause_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_batch_release_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchReleaseProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchReleaseProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_release_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_release_proposal_line_items(
        self, response: proposal_line_item_service.BatchReleaseProposalLineItemsResponse
    ) -> proposal_line_item_service.BatchReleaseProposalLineItemsResponse:
        """Post-rpc interceptor for batch_release_proposal_line_items

        DEPRECATED. Please use the `post_batch_release_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_release_proposal_line_items` interceptor runs
        before the `post_batch_release_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_release_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchReleaseProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchReleaseProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_release_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_release_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_release_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_release_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_release_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_release_proposal_line_items` will be passed to
        `post_batch_release_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_batch_reserve_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchReserveProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchReserveProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_reserve_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_reserve_proposal_line_items(
        self, response: proposal_line_item_service.BatchReserveProposalLineItemsResponse
    ) -> proposal_line_item_service.BatchReserveProposalLineItemsResponse:
        """Post-rpc interceptor for batch_reserve_proposal_line_items

        DEPRECATED. Please use the `post_batch_reserve_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_reserve_proposal_line_items` interceptor runs
        before the `post_batch_reserve_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_reserve_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchReserveProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchReserveProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_reserve_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_reserve_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_reserve_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_reserve_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_reserve_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_reserve_proposal_line_items` will be passed to
        `post_batch_reserve_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_batch_resume_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchResumeProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchResumeProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_resume_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_resume_proposal_line_items(
        self, response: proposal_line_item_service.BatchResumeProposalLineItemsResponse
    ) -> proposal_line_item_service.BatchResumeProposalLineItemsResponse:
        """Post-rpc interceptor for batch_resume_proposal_line_items

        DEPRECATED. Please use the `post_batch_resume_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_resume_proposal_line_items` interceptor runs
        before the `post_batch_resume_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_resume_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchResumeProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchResumeProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_resume_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_resume_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_resume_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_resume_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_resume_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_resume_proposal_line_items` will be passed to
        `post_batch_resume_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_batch_unarchive_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_unarchive_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_unarchive_proposal_line_items(
        self,
        response: proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse,
    ) -> proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse:
        """Post-rpc interceptor for batch_unarchive_proposal_line_items

        DEPRECATED. Please use the `post_batch_unarchive_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_unarchive_proposal_line_items` interceptor runs
        before the `post_batch_unarchive_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_unarchive_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_unarchive_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_unarchive_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_unarchive_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_unarchive_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_unarchive_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_unarchive_proposal_line_items` will be passed to
        `post_batch_unarchive_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_batch_update_proposal_line_items(
        self,
        request: proposal_line_item_service.BatchUpdateProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchUpdateProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_update_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_batch_update_proposal_line_items(
        self, response: proposal_line_item_service.BatchUpdateProposalLineItemsResponse
    ) -> proposal_line_item_service.BatchUpdateProposalLineItemsResponse:
        """Post-rpc interceptor for batch_update_proposal_line_items

        DEPRECATED. Please use the `post_batch_update_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_batch_update_proposal_line_items` interceptor runs
        before the `post_batch_update_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_batch_update_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.BatchUpdateProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.BatchUpdateProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_update_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_batch_update_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_batch_update_proposal_line_items` interceptor.
        When both interceptors are used, this `post_batch_update_proposal_line_items_with_metadata` interceptor runs after the
        `post_batch_update_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_batch_update_proposal_line_items` will be passed to
        `post_batch_update_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_create_proposal_line_item(
        self,
        request: proposal_line_item_service.CreateProposalLineItemRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.CreateProposalLineItemRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_proposal_line_item

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_create_proposal_line_item(
        self, response: proposal_line_item_messages.ProposalLineItem
    ) -> proposal_line_item_messages.ProposalLineItem:
        """Post-rpc interceptor for create_proposal_line_item

        DEPRECATED. Please use the `post_create_proposal_line_item_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_create_proposal_line_item` interceptor runs
        before the `post_create_proposal_line_item_with_metadata` interceptor.
        """
        return response

    def post_create_proposal_line_item_with_metadata(
        self,
        response: proposal_line_item_messages.ProposalLineItem,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_messages.ProposalLineItem,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for create_proposal_line_item

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_create_proposal_line_item_with_metadata`
        interceptor in new development instead of the `post_create_proposal_line_item` interceptor.
        When both interceptors are used, this `post_create_proposal_line_item_with_metadata` interceptor runs after the
        `post_create_proposal_line_item` interceptor. The (possibly modified) response returned by
        `post_create_proposal_line_item` will be passed to
        `post_create_proposal_line_item_with_metadata`.
        """
        return response, metadata

    def pre_get_proposal_line_item(
        self,
        request: proposal_line_item_service.GetProposalLineItemRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.GetProposalLineItemRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_proposal_line_item

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_get_proposal_line_item(
        self, response: proposal_line_item_messages.ProposalLineItem
    ) -> proposal_line_item_messages.ProposalLineItem:
        """Post-rpc interceptor for get_proposal_line_item

        DEPRECATED. Please use the `post_get_proposal_line_item_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_get_proposal_line_item` interceptor runs
        before the `post_get_proposal_line_item_with_metadata` interceptor.
        """
        return response

    def post_get_proposal_line_item_with_metadata(
        self,
        response: proposal_line_item_messages.ProposalLineItem,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_messages.ProposalLineItem,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for get_proposal_line_item

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_get_proposal_line_item_with_metadata`
        interceptor in new development instead of the `post_get_proposal_line_item` interceptor.
        When both interceptors are used, this `post_get_proposal_line_item_with_metadata` interceptor runs after the
        `post_get_proposal_line_item` interceptor. The (possibly modified) response returned by
        `post_get_proposal_line_item` will be passed to
        `post_get_proposal_line_item_with_metadata`.
        """
        return response, metadata

    def pre_list_proposal_line_items(
        self,
        request: proposal_line_item_service.ListProposalLineItemsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.ListProposalLineItemsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_proposal_line_items

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_list_proposal_line_items(
        self, response: proposal_line_item_service.ListProposalLineItemsResponse
    ) -> proposal_line_item_service.ListProposalLineItemsResponse:
        """Post-rpc interceptor for list_proposal_line_items

        DEPRECATED. Please use the `post_list_proposal_line_items_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_list_proposal_line_items` interceptor runs
        before the `post_list_proposal_line_items_with_metadata` interceptor.
        """
        return response

    def post_list_proposal_line_items_with_metadata(
        self,
        response: proposal_line_item_service.ListProposalLineItemsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.ListProposalLineItemsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_proposal_line_items

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_list_proposal_line_items_with_metadata`
        interceptor in new development instead of the `post_list_proposal_line_items` interceptor.
        When both interceptors are used, this `post_list_proposal_line_items_with_metadata` interceptor runs after the
        `post_list_proposal_line_items` interceptor. The (possibly modified) response returned by
        `post_list_proposal_line_items` will be passed to
        `post_list_proposal_line_items_with_metadata`.
        """
        return response, metadata

    def pre_update_proposal_line_item(
        self,
        request: proposal_line_item_service.UpdateProposalLineItemRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_service.UpdateProposalLineItemRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_proposal_line_item

        Override in a subclass to manipulate the request or metadata
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_update_proposal_line_item(
        self, response: proposal_line_item_messages.ProposalLineItem
    ) -> proposal_line_item_messages.ProposalLineItem:
        """Post-rpc interceptor for update_proposal_line_item

        DEPRECATED. Please use the `post_update_proposal_line_item_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code. This `post_update_proposal_line_item` interceptor runs
        before the `post_update_proposal_line_item_with_metadata` interceptor.
        """
        return response

    def post_update_proposal_line_item_with_metadata(
        self,
        response: proposal_line_item_messages.ProposalLineItem,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        proposal_line_item_messages.ProposalLineItem,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for update_proposal_line_item

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the ProposalLineItemService server but before it is returned to user code.

        We recommend only using this `post_update_proposal_line_item_with_metadata`
        interceptor in new development instead of the `post_update_proposal_line_item` interceptor.
        When both interceptors are used, this `post_update_proposal_line_item_with_metadata` interceptor runs after the
        `post_update_proposal_line_item` interceptor. The (possibly modified) response returned by
        `post_update_proposal_line_item` will be passed to
        `post_update_proposal_line_item_with_metadata`.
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
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_cancel_operation(self, response: None) -> None:
        """Post-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the response
        after it is returned by the ProposalLineItemService server but before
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
        before they are sent to the ProposalLineItemService server.
        """
        return request, metadata

    def post_get_operation(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for get_operation

        Override in a subclass to manipulate the response
        after it is returned by the ProposalLineItemService server but before
        it is returned to user code.
        """
        return response


@dataclasses.dataclass
class ProposalLineItemServiceRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: ProposalLineItemServiceRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class ProposalLineItemServiceRestTransport(_BaseProposalLineItemServiceRestTransport):
    """REST backend synchronous transport for ProposalLineItemService.

    Provides methods for handling ``ProposalLineItem`` objects.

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
        interceptor: Optional[ProposalLineItemServiceRestInterceptor] = None,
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
            interceptor (Optional[ProposalLineItemServiceRestInterceptor]): Interceptor used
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
        self._interceptor = interceptor or ProposalLineItemServiceRestInterceptor()
        self._prep_wrapped_messages(client_info)

    class _BatchArchiveProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchArchiveProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchArchiveProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchArchiveProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchArchiveProposalLineItemsResponse:
            r"""Call the batch archive proposal
            line items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchArchiveProposalLineItemsRequest):
                        The request object. Request object for ``BatchArchiveProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchArchiveProposalLineItemsResponse:
                        Response object for ``BatchArchiveProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchArchiveProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_batch_archive_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchArchiveProposalLineItems,
                    "_BaseBatchArchiveProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchArchiveProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchArchiveProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchArchiveProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchArchiveProposalLineItemsResponse()
            pb_resp = (
                proposal_line_item_service.BatchArchiveProposalLineItemsResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_archive_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_archive_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchArchiveProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_archive_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchArchiveProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchCreateProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchCreateProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchCreateProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchCreateProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchCreateProposalLineItemsResponse:
            r"""Call the batch create proposal
            line items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchCreateProposalLineItemsRequest):
                        The request object. Request object for ``BatchCreateProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchCreateProposalLineItemsResponse:
                        Response object for ``BatchCreateProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchCreateProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_batch_create_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchCreateProposalLineItems,
                    "_BaseBatchCreateProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchCreateProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchCreateProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchCreateProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchCreateProposalLineItemsResponse()
            pb_resp = (
                proposal_line_item_service.BatchCreateProposalLineItemsResponse.pb(resp)
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_create_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_create_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchCreateProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_create_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchCreateProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchPauseProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchPauseProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchPauseProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchPauseProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchPauseProposalLineItemsResponse:
            r"""Call the batch pause proposal line
            items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchPauseProposalLineItemsRequest):
                        The request object. Request object for ``BatchPauseProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchPauseProposalLineItemsResponse:
                        Response object for ``BatchPauseProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchPauseProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_batch_pause_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchPauseProposalLineItems,
                    "_BaseBatchPauseProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchPauseProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchPauseProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchPauseProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchPauseProposalLineItemsResponse()
            pb_resp = proposal_line_item_service.BatchPauseProposalLineItemsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_pause_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_pause_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchPauseProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_pause_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchPauseProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchReleaseProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchReleaseProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchReleaseProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchReleaseProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchReleaseProposalLineItemsResponse:
            r"""Call the batch release proposal
            line items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchReleaseProposalLineItemsRequest):
                        The request object. Request object for ``BatchReleaseProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchReleaseProposalLineItemsResponse:
                        Response object for ``BatchReleaseProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchReleaseProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_batch_release_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchReleaseProposalLineItems,
                    "_BaseBatchReleaseProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchReleaseProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchReleaseProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchReleaseProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchReleaseProposalLineItemsResponse()
            pb_resp = (
                proposal_line_item_service.BatchReleaseProposalLineItemsResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_release_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_release_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchReleaseProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_release_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchReleaseProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchReserveProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchReserveProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchReserveProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchReserveProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchReserveProposalLineItemsResponse:
            r"""Call the batch reserve proposal
            line items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchReserveProposalLineItemsRequest):
                        The request object. Request object for ``BatchReserveProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchReserveProposalLineItemsResponse:
                        Response object for ``BatchReserveProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchReserveProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_batch_reserve_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchReserveProposalLineItems,
                    "_BaseBatchReserveProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchReserveProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchReserveProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchReserveProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchReserveProposalLineItemsResponse()
            pb_resp = (
                proposal_line_item_service.BatchReserveProposalLineItemsResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_reserve_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_reserve_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchReserveProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_reserve_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchReserveProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchResumeProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchResumeProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchResumeProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchResumeProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchResumeProposalLineItemsResponse:
            r"""Call the batch resume proposal
            line items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchResumeProposalLineItemsRequest):
                        The request object. Request object for ``BatchResumeProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchResumeProposalLineItemsResponse:
                        Response object for ``BatchResumeProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchResumeProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_batch_resume_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchResumeProposalLineItems,
                    "_BaseBatchResumeProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchResumeProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchResumeProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchResumeProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchResumeProposalLineItemsResponse()
            pb_resp = (
                proposal_line_item_service.BatchResumeProposalLineItemsResponse.pb(resp)
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_resume_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_resume_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchResumeProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_resume_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchResumeProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchUnarchiveProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchUnarchiveProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchUnarchiveProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse:
            r"""Call the batch unarchive proposal
            line items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest):
                        The request object. Request object for ``BatchUnarchiveProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse:
                        Response object for ``BatchUnarchiveProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchUnarchiveProposalLineItems._get_http_options()
            request, metadata = (
                self._interceptor.pre_batch_unarchive_proposal_line_items(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchUnarchiveProposalLineItems,
                    "_BaseBatchUnarchiveProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchUnarchiveProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchUnarchiveProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchUnarchiveProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse()
            pb_resp = (
                proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_unarchive_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_unarchive_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_unarchive_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchUnarchiveProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchUpdateProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseBatchUpdateProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "ProposalLineItemServiceRestTransport.BatchUpdateProposalLineItems"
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
                    data=body,
                )
                trace_ctx.record_response(response)
                return response

        def __call__(
            self,
            request: proposal_line_item_service.BatchUpdateProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.BatchUpdateProposalLineItemsResponse:
            r"""Call the batch update proposal
            line items method over HTTP.

                Args:
                    request (~.proposal_line_item_service.BatchUpdateProposalLineItemsRequest):
                        The request object. Request object for ``BatchUpdateProposalLineItems``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.proposal_line_item_service.BatchUpdateProposalLineItemsResponse:
                        Response object for ``BatchUpdateProposalLineItems``
                    method.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseBatchUpdateProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_batch_update_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseBatchUpdateProposalLineItems,
                    "_BaseBatchUpdateProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.BatchUpdateProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchUpdateProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._BatchUpdateProposalLineItems._get_response(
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
            resp = proposal_line_item_service.BatchUpdateProposalLineItemsResponse()
            pb_resp = (
                proposal_line_item_service.BatchUpdateProposalLineItemsResponse.pb(resp)
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_update_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_update_proposal_line_items_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.BatchUpdateProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.batch_update_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "BatchUpdateProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateProposalLineItem(
        _BaseProposalLineItemServiceRestTransport._BaseCreateProposalLineItem,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash("ProposalLineItemServiceRestTransport.CreateProposalLineItem")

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
            request: proposal_line_item_service.CreateProposalLineItemRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_messages.ProposalLineItem:
            r"""Call the create proposal line item method over HTTP.

            Args:
                request (~.proposal_line_item_service.CreateProposalLineItemRequest):
                    The request object. Request object for ``CreateProposalLineItem`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.proposal_line_item_messages.ProposalLineItem:
                    A ProposalLineItem is added to a
                programmatic Proposal and is similar to
                a delivery LineItem. It contains
                delivery details including information
                like impression goal or quantity, start
                and end times, and targeting.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseCreateProposalLineItem._get_http_options()
            request, metadata = self._interceptor.pre_create_proposal_line_item(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseCreateProposalLineItem,
                    "_BaseCreateProposalLineItem__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.CreateProposalLineItem",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "CreateProposalLineItem",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._CreateProposalLineItem._get_response(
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
            resp = proposal_line_item_messages.ProposalLineItem()
            pb_resp = proposal_line_item_messages.ProposalLineItem.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_proposal_line_item(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_proposal_line_item_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        proposal_line_item_messages.ProposalLineItem.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.create_proposal_line_item",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "CreateProposalLineItem",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetProposalLineItem(
        _BaseProposalLineItemServiceRestTransport._BaseGetProposalLineItem,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash("ProposalLineItemServiceRestTransport.GetProposalLineItem")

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
            request: proposal_line_item_service.GetProposalLineItemRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_messages.ProposalLineItem:
            r"""Call the get proposal line item method over HTTP.

            Args:
                request (~.proposal_line_item_service.GetProposalLineItemRequest):
                    The request object. Request object for ``GetProposalLineItem`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.proposal_line_item_messages.ProposalLineItem:
                    A ProposalLineItem is added to a
                programmatic Proposal and is similar to
                a delivery LineItem. It contains
                delivery details including information
                like impression goal or quantity, start
                and end times, and targeting.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseGetProposalLineItem._get_http_options()
            request, metadata = self._interceptor.pre_get_proposal_line_item(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseGetProposalLineItem,
                    "_BaseGetProposalLineItem__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.GetProposalLineItem",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "GetProposalLineItem",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                ProposalLineItemServiceRestTransport._GetProposalLineItem._get_response(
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
            resp = proposal_line_item_messages.ProposalLineItem()
            pb_resp = proposal_line_item_messages.ProposalLineItem.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_proposal_line_item(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_proposal_line_item_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        proposal_line_item_messages.ProposalLineItem.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.get_proposal_line_item",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "GetProposalLineItem",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListProposalLineItems(
        _BaseProposalLineItemServiceRestTransport._BaseListProposalLineItems,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash("ProposalLineItemServiceRestTransport.ListProposalLineItems")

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
            request: proposal_line_item_service.ListProposalLineItemsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_service.ListProposalLineItemsResponse:
            r"""Call the list proposal line items method over HTTP.

            Args:
                request (~.proposal_line_item_service.ListProposalLineItemsRequest):
                    The request object. Request object for ``ListProposalLineItems`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.proposal_line_item_service.ListProposalLineItemsResponse:
                    Response object for ``ListProposalLineItemsRequest``
                containing matching ``ProposalLineItem`` objects.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseListProposalLineItems._get_http_options()
            request, metadata = self._interceptor.pre_list_proposal_line_items(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseListProposalLineItems,
                    "_BaseListProposalLineItems__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.ListProposalLineItems",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "ListProposalLineItems",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._ListProposalLineItems._get_response(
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
            resp = proposal_line_item_service.ListProposalLineItemsResponse()
            pb_resp = proposal_line_item_service.ListProposalLineItemsResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_proposal_line_items(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_proposal_line_items_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = proposal_line_item_service.ListProposalLineItemsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.list_proposal_line_items",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "ListProposalLineItems",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdateProposalLineItem(
        _BaseProposalLineItemServiceRestTransport._BaseUpdateProposalLineItem,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash("ProposalLineItemServiceRestTransport.UpdateProposalLineItem")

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
            request: proposal_line_item_service.UpdateProposalLineItemRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> proposal_line_item_messages.ProposalLineItem:
            r"""Call the update proposal line item method over HTTP.

            Args:
                request (~.proposal_line_item_service.UpdateProposalLineItemRequest):
                    The request object. Request object for ``UpdateProposalLineItem`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.proposal_line_item_messages.ProposalLineItem:
                    A ProposalLineItem is added to a
                programmatic Proposal and is similar to
                a delivery LineItem. It contains
                delivery details including information
                like impression goal or quantity, start
                and end times, and targeting.

            """

            http_options = _BaseProposalLineItemServiceRestTransport._BaseUpdateProposalLineItem._get_http_options()
            request, metadata = self._interceptor.pre_update_proposal_line_item(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseUpdateProposalLineItem,
                    "_BaseUpdateProposalLineItem__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.UpdateProposalLineItem",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "UpdateProposalLineItem",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._UpdateProposalLineItem._get_response(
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
            resp = proposal_line_item_messages.ProposalLineItem()
            pb_resp = proposal_line_item_messages.ProposalLineItem.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_proposal_line_item(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_update_proposal_line_item_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        proposal_line_item_messages.ProposalLineItem.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceClient.update_proposal_line_item",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "UpdateProposalLineItem",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def batch_archive_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchArchiveProposalLineItemsRequest],
        proposal_line_item_service.BatchArchiveProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchArchiveProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_create_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchCreateProposalLineItemsRequest],
        proposal_line_item_service.BatchCreateProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchCreateProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_pause_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchPauseProposalLineItemsRequest],
        proposal_line_item_service.BatchPauseProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchPauseProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_release_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchReleaseProposalLineItemsRequest],
        proposal_line_item_service.BatchReleaseProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchReleaseProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_reserve_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchReserveProposalLineItemsRequest],
        proposal_line_item_service.BatchReserveProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchReserveProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_resume_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchResumeProposalLineItemsRequest],
        proposal_line_item_service.BatchResumeProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchResumeProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_unarchive_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchUnarchiveProposalLineItemsRequest],
        proposal_line_item_service.BatchUnarchiveProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchUnarchiveProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_update_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.BatchUpdateProposalLineItemsRequest],
        proposal_line_item_service.BatchUpdateProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchUpdateProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_proposal_line_item(
        self,
    ) -> Callable[
        [proposal_line_item_service.CreateProposalLineItemRequest],
        proposal_line_item_messages.ProposalLineItem,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateProposalLineItem(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_proposal_line_item(
        self,
    ) -> Callable[
        [proposal_line_item_service.GetProposalLineItemRequest],
        proposal_line_item_messages.ProposalLineItem,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetProposalLineItem(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_proposal_line_items(
        self,
    ) -> Callable[
        [proposal_line_item_service.ListProposalLineItemsRequest],
        proposal_line_item_service.ListProposalLineItemsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListProposalLineItems(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_proposal_line_item(
        self,
    ) -> Callable[
        [proposal_line_item_service.UpdateProposalLineItemRequest],
        proposal_line_item_messages.ProposalLineItem,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdateProposalLineItem(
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
        _BaseProposalLineItemServiceRestTransport._BaseCancelOperation,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash("ProposalLineItemServiceRestTransport.CancelOperation")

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

            http_options = _BaseProposalLineItemServiceRestTransport._BaseCancelOperation._get_http_options()
            request, metadata = self._interceptor.pre_cancel_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseCancelOperation,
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.CancelOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "CancelOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = (
                ProposalLineItemServiceRestTransport._CancelOperation._get_response(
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
        _BaseProposalLineItemServiceRestTransport._BaseGetOperation,
        ProposalLineItemServiceRestStub,
    ):
        def __hash__(self):
            return hash("ProposalLineItemServiceRestTransport.GetOperation")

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

            http_options = _BaseProposalLineItemServiceRestTransport._BaseGetOperation._get_http_options()
            request, metadata = self._interceptor.pre_get_operation(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseProposalLineItemServiceRestTransport._BaseGetOperation,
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
                    f"Sending request for google.ads.admanager_v1.ProposalLineItemServiceClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
                        "rpcName": "GetOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = ProposalLineItemServiceRestTransport._GetOperation._get_response(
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
                    "Received response for google.ads.admanager_v1.ProposalLineItemServiceAsyncClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.ProposalLineItemService",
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


__all__ = ("ProposalLineItemServiceRestTransport",)
