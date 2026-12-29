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
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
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
    line_item_creative_association_messages,
    line_item_creative_association_service,
)

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BaseLineItemCreativeAssociationServiceRestTransport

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


class LineItemCreativeAssociationServiceRestInterceptor:
    """Interceptor for LineItemCreativeAssociationService.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the LineItemCreativeAssociationServiceRestTransport.

    .. code-block:: python
        class MyCustomLineItemCreativeAssociationServiceInterceptor(LineItemCreativeAssociationServiceRestInterceptor):
            def pre_batch_activate_line_item_creative_associations(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_activate_line_item_creative_associations(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_create_line_item_creative_associations(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_create_line_item_creative_associations(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_deactivate_line_item_creative_associations(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_deactivate_line_item_creative_associations(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_delete_line_item_creative_associations(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def pre_batch_update_line_item_creative_associations(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_update_line_item_creative_associations(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_line_item_creative_association(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_line_item_creative_association(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_line_item_creative_association(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_line_item_creative_association(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_line_item_creative_associations(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_line_item_creative_associations(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_preview_line_item_creative_association(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_preview_line_item_creative_association(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_line_item_creative_association(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_line_item_creative_association(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = LineItemCreativeAssociationServiceRestTransport(interceptor=MyCustomLineItemCreativeAssociationServiceInterceptor())
        client = LineItemCreativeAssociationServiceClient(transport=transport)


    """

    def pre_batch_activate_line_item_creative_associations(
        self,
        request: line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_activate_line_item_creative_associations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_batch_activate_line_item_creative_associations(
        self,
        response: line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse,
    ) -> line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse:
        """Post-rpc interceptor for batch_activate_line_item_creative_associations

        DEPRECATED. Please use the `post_batch_activate_line_item_creative_associations_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_batch_activate_line_item_creative_associations` interceptor runs
        before the `post_batch_activate_line_item_creative_associations_with_metadata` interceptor.
        """
        return response

    def post_batch_activate_line_item_creative_associations_with_metadata(
        self,
        response: line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_activate_line_item_creative_associations

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_batch_activate_line_item_creative_associations_with_metadata`
        interceptor in new development instead of the `post_batch_activate_line_item_creative_associations` interceptor.
        When both interceptors are used, this `post_batch_activate_line_item_creative_associations_with_metadata` interceptor runs after the
        `post_batch_activate_line_item_creative_associations` interceptor. The (possibly modified) response returned by
        `post_batch_activate_line_item_creative_associations` will be passed to
        `post_batch_activate_line_item_creative_associations_with_metadata`.
        """
        return response, metadata

    def pre_batch_create_line_item_creative_associations(
        self,
        request: line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_create_line_item_creative_associations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_batch_create_line_item_creative_associations(
        self,
        response: line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse,
    ) -> line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse:
        """Post-rpc interceptor for batch_create_line_item_creative_associations

        DEPRECATED. Please use the `post_batch_create_line_item_creative_associations_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_batch_create_line_item_creative_associations` interceptor runs
        before the `post_batch_create_line_item_creative_associations_with_metadata` interceptor.
        """
        return response

    def post_batch_create_line_item_creative_associations_with_metadata(
        self,
        response: line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_create_line_item_creative_associations

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_batch_create_line_item_creative_associations_with_metadata`
        interceptor in new development instead of the `post_batch_create_line_item_creative_associations` interceptor.
        When both interceptors are used, this `post_batch_create_line_item_creative_associations_with_metadata` interceptor runs after the
        `post_batch_create_line_item_creative_associations` interceptor. The (possibly modified) response returned by
        `post_batch_create_line_item_creative_associations` will be passed to
        `post_batch_create_line_item_creative_associations_with_metadata`.
        """
        return response, metadata

    def pre_batch_deactivate_line_item_creative_associations(
        self,
        request: line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_deactivate_line_item_creative_associations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_batch_deactivate_line_item_creative_associations(
        self,
        response: line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse,
    ) -> line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse:
        """Post-rpc interceptor for batch_deactivate_line_item_creative_associations

        DEPRECATED. Please use the `post_batch_deactivate_line_item_creative_associations_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_batch_deactivate_line_item_creative_associations` interceptor runs
        before the `post_batch_deactivate_line_item_creative_associations_with_metadata` interceptor.
        """
        return response

    def post_batch_deactivate_line_item_creative_associations_with_metadata(
        self,
        response: line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_deactivate_line_item_creative_associations

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_batch_deactivate_line_item_creative_associations_with_metadata`
        interceptor in new development instead of the `post_batch_deactivate_line_item_creative_associations` interceptor.
        When both interceptors are used, this `post_batch_deactivate_line_item_creative_associations_with_metadata` interceptor runs after the
        `post_batch_deactivate_line_item_creative_associations` interceptor. The (possibly modified) response returned by
        `post_batch_deactivate_line_item_creative_associations` will be passed to
        `post_batch_deactivate_line_item_creative_associations_with_metadata`.
        """
        return response, metadata

    def pre_batch_delete_line_item_creative_associations(
        self,
        request: line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_delete_line_item_creative_associations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def pre_batch_update_line_item_creative_associations(
        self,
        request: line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_update_line_item_creative_associations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_batch_update_line_item_creative_associations(
        self,
        response: line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse,
    ) -> line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse:
        """Post-rpc interceptor for batch_update_line_item_creative_associations

        DEPRECATED. Please use the `post_batch_update_line_item_creative_associations_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_batch_update_line_item_creative_associations` interceptor runs
        before the `post_batch_update_line_item_creative_associations_with_metadata` interceptor.
        """
        return response

    def post_batch_update_line_item_creative_associations_with_metadata(
        self,
        response: line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_update_line_item_creative_associations

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_batch_update_line_item_creative_associations_with_metadata`
        interceptor in new development instead of the `post_batch_update_line_item_creative_associations` interceptor.
        When both interceptors are used, this `post_batch_update_line_item_creative_associations_with_metadata` interceptor runs after the
        `post_batch_update_line_item_creative_associations` interceptor. The (possibly modified) response returned by
        `post_batch_update_line_item_creative_associations` will be passed to
        `post_batch_update_line_item_creative_associations_with_metadata`.
        """
        return response, metadata

    def pre_create_line_item_creative_association(
        self,
        request: line_item_creative_association_service.CreateLineItemCreativeAssociationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.CreateLineItemCreativeAssociationRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_line_item_creative_association

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_create_line_item_creative_association(
        self,
        response: line_item_creative_association_messages.LineItemCreativeAssociation,
    ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
        """Post-rpc interceptor for create_line_item_creative_association

        DEPRECATED. Please use the `post_create_line_item_creative_association_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_create_line_item_creative_association` interceptor runs
        before the `post_create_line_item_creative_association_with_metadata` interceptor.
        """
        return response

    def post_create_line_item_creative_association_with_metadata(
        self,
        response: line_item_creative_association_messages.LineItemCreativeAssociation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_messages.LineItemCreativeAssociation,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for create_line_item_creative_association

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_create_line_item_creative_association_with_metadata`
        interceptor in new development instead of the `post_create_line_item_creative_association` interceptor.
        When both interceptors are used, this `post_create_line_item_creative_association_with_metadata` interceptor runs after the
        `post_create_line_item_creative_association` interceptor. The (possibly modified) response returned by
        `post_create_line_item_creative_association` will be passed to
        `post_create_line_item_creative_association_with_metadata`.
        """
        return response, metadata

    def pre_get_line_item_creative_association(
        self,
        request: line_item_creative_association_service.GetLineItemCreativeAssociationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.GetLineItemCreativeAssociationRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_line_item_creative_association

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_get_line_item_creative_association(
        self,
        response: line_item_creative_association_messages.LineItemCreativeAssociation,
    ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
        """Post-rpc interceptor for get_line_item_creative_association

        DEPRECATED. Please use the `post_get_line_item_creative_association_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_get_line_item_creative_association` interceptor runs
        before the `post_get_line_item_creative_association_with_metadata` interceptor.
        """
        return response

    def post_get_line_item_creative_association_with_metadata(
        self,
        response: line_item_creative_association_messages.LineItemCreativeAssociation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_messages.LineItemCreativeAssociation,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for get_line_item_creative_association

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_get_line_item_creative_association_with_metadata`
        interceptor in new development instead of the `post_get_line_item_creative_association` interceptor.
        When both interceptors are used, this `post_get_line_item_creative_association_with_metadata` interceptor runs after the
        `post_get_line_item_creative_association` interceptor. The (possibly modified) response returned by
        `post_get_line_item_creative_association` will be passed to
        `post_get_line_item_creative_association_with_metadata`.
        """
        return response, metadata

    def pre_list_line_item_creative_associations(
        self,
        request: line_item_creative_association_service.ListLineItemCreativeAssociationsRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.ListLineItemCreativeAssociationsRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_line_item_creative_associations

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_list_line_item_creative_associations(
        self,
        response: line_item_creative_association_service.ListLineItemCreativeAssociationsResponse,
    ) -> (
        line_item_creative_association_service.ListLineItemCreativeAssociationsResponse
    ):
        """Post-rpc interceptor for list_line_item_creative_associations

        DEPRECATED. Please use the `post_list_line_item_creative_associations_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_list_line_item_creative_associations` interceptor runs
        before the `post_list_line_item_creative_associations_with_metadata` interceptor.
        """
        return response

    def post_list_line_item_creative_associations_with_metadata(
        self,
        response: line_item_creative_association_service.ListLineItemCreativeAssociationsResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.ListLineItemCreativeAssociationsResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_line_item_creative_associations

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_list_line_item_creative_associations_with_metadata`
        interceptor in new development instead of the `post_list_line_item_creative_associations` interceptor.
        When both interceptors are used, this `post_list_line_item_creative_associations_with_metadata` interceptor runs after the
        `post_list_line_item_creative_associations` interceptor. The (possibly modified) response returned by
        `post_list_line_item_creative_associations` will be passed to
        `post_list_line_item_creative_associations_with_metadata`.
        """
        return response, metadata

    def pre_preview_line_item_creative_association(
        self,
        request: line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for preview_line_item_creative_association

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_preview_line_item_creative_association(
        self,
        response: line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse,
    ) -> line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse:
        """Post-rpc interceptor for preview_line_item_creative_association

        DEPRECATED. Please use the `post_preview_line_item_creative_association_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_preview_line_item_creative_association` interceptor runs
        before the `post_preview_line_item_creative_association_with_metadata` interceptor.
        """
        return response

    def post_preview_line_item_creative_association_with_metadata(
        self,
        response: line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for preview_line_item_creative_association

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_preview_line_item_creative_association_with_metadata`
        interceptor in new development instead of the `post_preview_line_item_creative_association` interceptor.
        When both interceptors are used, this `post_preview_line_item_creative_association_with_metadata` interceptor runs after the
        `post_preview_line_item_creative_association` interceptor. The (possibly modified) response returned by
        `post_preview_line_item_creative_association` will be passed to
        `post_preview_line_item_creative_association_with_metadata`.
        """
        return response, metadata

    def pre_update_line_item_creative_association(
        self,
        request: line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_line_item_creative_association

        Override in a subclass to manipulate the request or metadata
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_update_line_item_creative_association(
        self,
        response: line_item_creative_association_messages.LineItemCreativeAssociation,
    ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
        """Post-rpc interceptor for update_line_item_creative_association

        DEPRECATED. Please use the `post_update_line_item_creative_association_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code. This `post_update_line_item_creative_association` interceptor runs
        before the `post_update_line_item_creative_association_with_metadata` interceptor.
        """
        return response

    def post_update_line_item_creative_association_with_metadata(
        self,
        response: line_item_creative_association_messages.LineItemCreativeAssociation,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        line_item_creative_association_messages.LineItemCreativeAssociation,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for update_line_item_creative_association

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the LineItemCreativeAssociationService server but before it is returned to user code.

        We recommend only using this `post_update_line_item_creative_association_with_metadata`
        interceptor in new development instead of the `post_update_line_item_creative_association` interceptor.
        When both interceptors are used, this `post_update_line_item_creative_association_with_metadata` interceptor runs after the
        `post_update_line_item_creative_association` interceptor. The (possibly modified) response returned by
        `post_update_line_item_creative_association` will be passed to
        `post_update_line_item_creative_association_with_metadata`.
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
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_cancel_operation(self, response: None) -> None:
        """Post-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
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
        before they are sent to the LineItemCreativeAssociationService server.
        """
        return request, metadata

    def post_get_operation(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for get_operation

        Override in a subclass to manipulate the response
        after it is returned by the LineItemCreativeAssociationService server but before
        it is returned to user code.
        """
        return response


@dataclasses.dataclass
class LineItemCreativeAssociationServiceRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: LineItemCreativeAssociationServiceRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class LineItemCreativeAssociationServiceRestTransport(
    _BaseLineItemCreativeAssociationServiceRestTransport
):
    """REST backend synchronous transport for LineItemCreativeAssociationService.

    Provides methods for handling ``LineItemCreativeAssociation``
    objects.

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
        interceptor: Optional[LineItemCreativeAssociationServiceRestInterceptor] = None,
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
            interceptor (Optional[LineItemCreativeAssociationServiceRestInterceptor]): Interceptor used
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
        self._interceptor = (
            interceptor or LineItemCreativeAssociationServiceRestInterceptor()
        )
        self._prep_wrapped_messages(client_info)

    class _BatchActivateLineItemCreativeAssociations(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchActivateLineItemCreativeAssociations,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.BatchActivateLineItemCreativeAssociations"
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
            request: line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse:
            r"""Call the batch activate line item
            creative associations method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest):
                        The request object. Request message for
                    ``BatchActivateLineItemCreativeAssociations`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse:
                        Response object for
                    ``BatchActivateLineItemCreativeAssociations`` method.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchActivateLineItemCreativeAssociations._get_http_options()
            request, metadata = (
                self._interceptor.pre_batch_activate_line_item_creative_associations(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchActivateLineItemCreativeAssociations,
                    "_BaseBatchActivateLineItemCreativeAssociations__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.BatchActivateLineItemCreativeAssociations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchActivateLineItemCreativeAssociations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._BatchActivateLineItemCreativeAssociations._get_response(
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
            resp = line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse()
            pb_resp = line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = (
                self._interceptor.post_batch_activate_line_item_creative_associations(
                    resp
                )
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_activate_line_item_creative_associations_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.batch_activate_line_item_creative_associations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchActivateLineItemCreativeAssociations",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchCreateLineItemCreativeAssociations(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchCreateLineItemCreativeAssociations,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.BatchCreateLineItemCreativeAssociations"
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
            request: line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse:
            r"""Call the batch create line item
            creative associations method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest):
                        The request object. Request object for
                    ``BatchCreateLineItemCreativeAssociations`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse:
                        Response object for
                    ``BatchCreateLineItemCreativeAssociations`` method.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchCreateLineItemCreativeAssociations._get_http_options()
            request, metadata = (
                self._interceptor.pre_batch_create_line_item_creative_associations(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchCreateLineItemCreativeAssociations,
                    "_BaseBatchCreateLineItemCreativeAssociations__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.BatchCreateLineItemCreativeAssociations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchCreateLineItemCreativeAssociations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._BatchCreateLineItemCreativeAssociations._get_response(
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
            resp = line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse()
            pb_resp = line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_create_line_item_creative_associations(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_create_line_item_creative_associations_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.batch_create_line_item_creative_associations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchCreateLineItemCreativeAssociations",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchDeactivateLineItemCreativeAssociations(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchDeactivateLineItemCreativeAssociations,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.BatchDeactivateLineItemCreativeAssociations"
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
            request: line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse:
            r"""Call the batch deactivate line
            item creative associations method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest):
                        The request object. Request message for
                    ``BatchDeactivateLineItemCreativeAssociations`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse:
                        Response object for
                    ``BatchDeactivateLineItemCreativeAssociations`` method.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchDeactivateLineItemCreativeAssociations._get_http_options()
            request, metadata = (
                self._interceptor.pre_batch_deactivate_line_item_creative_associations(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchDeactivateLineItemCreativeAssociations,
                    "_BaseBatchDeactivateLineItemCreativeAssociations__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.BatchDeactivateLineItemCreativeAssociations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchDeactivateLineItemCreativeAssociations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._BatchDeactivateLineItemCreativeAssociations._get_response(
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
            resp = line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse()
            pb_resp = line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = (
                self._interceptor.post_batch_deactivate_line_item_creative_associations(
                    resp
                )
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_deactivate_line_item_creative_associations_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.batch_deactivate_line_item_creative_associations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchDeactivateLineItemCreativeAssociations",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchDeleteLineItemCreativeAssociations(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchDeleteLineItemCreativeAssociations,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.BatchDeleteLineItemCreativeAssociations"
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
            request: line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ):
            r"""Call the batch delete line item
            creative associations method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest):
                        The request object. Request message for
                    ``BatchDeleteLineItemCreativeAssociations`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.
            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchDeleteLineItemCreativeAssociations._get_http_options()
            request, metadata = (
                self._interceptor.pre_batch_delete_line_item_creative_associations(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchDeleteLineItemCreativeAssociations,
                    "_BaseBatchDeleteLineItemCreativeAssociations__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.BatchDeleteLineItemCreativeAssociations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchDeleteLineItemCreativeAssociations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._BatchDeleteLineItemCreativeAssociations._get_response(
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

    class _BatchUpdateLineItemCreativeAssociations(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchUpdateLineItemCreativeAssociations,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.BatchUpdateLineItemCreativeAssociations"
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
            request: line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse:
            r"""Call the batch update line item
            creative associations method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest):
                        The request object. Request object for
                    ``BatchUpdateLineItemCreativeAssociations`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse:
                        Response object for
                    ``BatchUpdateLineItemCreativeAssociations`` method.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchUpdateLineItemCreativeAssociations._get_http_options()
            request, metadata = (
                self._interceptor.pre_batch_update_line_item_creative_associations(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseBatchUpdateLineItemCreativeAssociations,
                    "_BaseBatchUpdateLineItemCreativeAssociations__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.BatchUpdateLineItemCreativeAssociations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchUpdateLineItemCreativeAssociations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._BatchUpdateLineItemCreativeAssociations._get_response(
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
            resp = line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse()
            pb_resp = line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_update_line_item_creative_associations(
                resp
            )
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_update_line_item_creative_associations_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.batch_update_line_item_creative_associations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "BatchUpdateLineItemCreativeAssociations",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreateLineItemCreativeAssociation(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseCreateLineItemCreativeAssociation,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.CreateLineItemCreativeAssociation"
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
            request: line_item_creative_association_service.CreateLineItemCreativeAssociationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
            r"""Call the create line item creative
            association method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.CreateLineItemCreativeAssociationRequest):
                        The request object. Request object for ``CreateLineItemCreativeAssociation``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_messages.LineItemCreativeAssociation:
                        A LineItemCreativeAssociation associates a
                    [Creative][google.ads.admanager.v1.Creative] or
                    [CreativeSet][google.ads.admanager.v1.CreativeSet] with
                    a [LineItem][google.ads.admanager.v1.LineItem] so that
                    the creative can be served in ad units targeted by the
                    line item.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseCreateLineItemCreativeAssociation._get_http_options()
            request, metadata = (
                self._interceptor.pre_create_line_item_creative_association(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseCreateLineItemCreativeAssociation,
                    "_BaseCreateLineItemCreativeAssociation__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.CreateLineItemCreativeAssociation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "CreateLineItemCreativeAssociation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._CreateLineItemCreativeAssociation._get_response(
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
            resp = line_item_creative_association_messages.LineItemCreativeAssociation()
            pb_resp = (
                line_item_creative_association_messages.LineItemCreativeAssociation.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_line_item_creative_association(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_create_line_item_creative_association_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_messages.LineItemCreativeAssociation.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.create_line_item_creative_association",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "CreateLineItemCreativeAssociation",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetLineItemCreativeAssociation(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseGetLineItemCreativeAssociation,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.GetLineItemCreativeAssociation"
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
            request: line_item_creative_association_service.GetLineItemCreativeAssociationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
            r"""Call the get line item creative
            association method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.GetLineItemCreativeAssociationRequest):
                        The request object. Request object for ``GetLineItemCreativeAssociation``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_messages.LineItemCreativeAssociation:
                        A LineItemCreativeAssociation associates a
                    [Creative][google.ads.admanager.v1.Creative] or
                    [CreativeSet][google.ads.admanager.v1.CreativeSet] with
                    a [LineItem][google.ads.admanager.v1.LineItem] so that
                    the creative can be served in ad units targeted by the
                    line item.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseGetLineItemCreativeAssociation._get_http_options()
            request, metadata = (
                self._interceptor.pre_get_line_item_creative_association(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseGetLineItemCreativeAssociation,
                    "_BaseGetLineItemCreativeAssociation__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.GetLineItemCreativeAssociation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "GetLineItemCreativeAssociation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._GetLineItemCreativeAssociation._get_response(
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
            resp = line_item_creative_association_messages.LineItemCreativeAssociation()
            pb_resp = (
                line_item_creative_association_messages.LineItemCreativeAssociation.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_line_item_creative_association(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_get_line_item_creative_association_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_messages.LineItemCreativeAssociation.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.get_line_item_creative_association",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "GetLineItemCreativeAssociation",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListLineItemCreativeAssociations(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseListLineItemCreativeAssociations,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.ListLineItemCreativeAssociations"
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
            request: line_item_creative_association_service.ListLineItemCreativeAssociationsRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_service.ListLineItemCreativeAssociationsResponse:
            r"""Call the list line item creative
            associations method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.ListLineItemCreativeAssociationsRequest):
                        The request object. Request object for ``ListLineItemCreativeAssociations``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_service.ListLineItemCreativeAssociationsResponse:
                        Response object for
                    ``ListLineItemCreativeAssociationsRequest`` containing
                    matching ``LineItemCreativeAssociation`` objects.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseListLineItemCreativeAssociations._get_http_options()
            request, metadata = (
                self._interceptor.pre_list_line_item_creative_associations(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseListLineItemCreativeAssociations,
                    "_BaseListLineItemCreativeAssociations__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.ListLineItemCreativeAssociations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "ListLineItemCreativeAssociations",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._ListLineItemCreativeAssociations._get_response(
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
            resp = line_item_creative_association_service.ListLineItemCreativeAssociationsResponse()
            pb_resp = line_item_creative_association_service.ListLineItemCreativeAssociationsResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_line_item_creative_associations(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_list_line_item_creative_associations_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_service.ListLineItemCreativeAssociationsResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.list_line_item_creative_associations",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "ListLineItemCreativeAssociations",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _PreviewLineItemCreativeAssociation(
        _BaseLineItemCreativeAssociationServiceRestTransport._BasePreviewLineItemCreativeAssociation,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.PreviewLineItemCreativeAssociation"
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
            request: line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse:
            r"""Call the preview line item
            creative association method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest):
                        The request object. Request message for
                    ``PreviewLineItemCreativeAssociation`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse:
                        Response object for
                    ``PreviewLineItemCreativeAssociation`` method.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BasePreviewLineItemCreativeAssociation._get_http_options()
            request, metadata = (
                self._interceptor.pre_preview_line_item_creative_association(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BasePreviewLineItemCreativeAssociation,
                    "_BasePreviewLineItemCreativeAssociation__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.PreviewLineItemCreativeAssociation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "PreviewLineItemCreativeAssociation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._PreviewLineItemCreativeAssociation._get_response(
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
            resp = line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse()
            pb_resp = line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_preview_line_item_creative_association(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_preview_line_item_creative_association_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.preview_line_item_creative_association",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "PreviewLineItemCreativeAssociation",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdateLineItemCreativeAssociation(
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseUpdateLineItemCreativeAssociation,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.UpdateLineItemCreativeAssociation"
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
            request: line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
            r"""Call the update line item creative
            association method over HTTP.

                Args:
                    request (~.line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest):
                        The request object. Request object for ``UpdateLineItemCreativeAssociation``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.line_item_creative_association_messages.LineItemCreativeAssociation:
                        A LineItemCreativeAssociation associates a
                    [Creative][google.ads.admanager.v1.Creative] or
                    [CreativeSet][google.ads.admanager.v1.CreativeSet] with
                    a [LineItem][google.ads.admanager.v1.LineItem] so that
                    the creative can be served in ad units targeted by the
                    line item.

            """

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseUpdateLineItemCreativeAssociation._get_http_options()
            request, metadata = (
                self._interceptor.pre_update_line_item_creative_association(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseUpdateLineItemCreativeAssociation,
                    "_BaseUpdateLineItemCreativeAssociation__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.UpdateLineItemCreativeAssociation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "UpdateLineItemCreativeAssociation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._UpdateLineItemCreativeAssociation._get_response(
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
            resp = line_item_creative_association_messages.LineItemCreativeAssociation()
            pb_resp = (
                line_item_creative_association_messages.LineItemCreativeAssociation.pb(
                    resp
                )
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_line_item_creative_association(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_update_line_item_creative_association_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = line_item_creative_association_messages.LineItemCreativeAssociation.to_json(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.update_line_item_creative_association",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "UpdateLineItemCreativeAssociation",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def batch_activate_line_item_creative_associations(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest
        ],
        line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchActivateLineItemCreativeAssociations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_create_line_item_creative_associations(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest
        ],
        line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchCreateLineItemCreativeAssociations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_deactivate_line_item_creative_associations(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest
        ],
        line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchDeactivateLineItemCreativeAssociations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_delete_line_item_creative_associations(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest
        ],
        empty_pb2.Empty,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchDeleteLineItemCreativeAssociations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_update_line_item_creative_associations(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest
        ],
        line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchUpdateLineItemCreativeAssociations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_line_item_creative_association(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.CreateLineItemCreativeAssociationRequest
        ],
        line_item_creative_association_messages.LineItemCreativeAssociation,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreateLineItemCreativeAssociation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_line_item_creative_association(
        self,
    ) -> Callable[
        [line_item_creative_association_service.GetLineItemCreativeAssociationRequest],
        line_item_creative_association_messages.LineItemCreativeAssociation,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetLineItemCreativeAssociation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_line_item_creative_associations(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.ListLineItemCreativeAssociationsRequest
        ],
        line_item_creative_association_service.ListLineItemCreativeAssociationsResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListLineItemCreativeAssociations(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def preview_line_item_creative_association(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest
        ],
        line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._PreviewLineItemCreativeAssociation(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_line_item_creative_association(
        self,
    ) -> Callable[
        [
            line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest
        ],
        line_item_creative_association_messages.LineItemCreativeAssociation,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdateLineItemCreativeAssociation(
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
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseCancelOperation,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "LineItemCreativeAssociationServiceRestTransport.CancelOperation"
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

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseCancelOperation._get_http_options()
            request, metadata = self._interceptor.pre_cancel_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseCancelOperation,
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.CancelOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "CancelOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._CancelOperation._get_response(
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
        _BaseLineItemCreativeAssociationServiceRestTransport._BaseGetOperation,
        LineItemCreativeAssociationServiceRestStub,
    ):
        def __hash__(self):
            return hash("LineItemCreativeAssociationServiceRestTransport.GetOperation")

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

            http_options = _BaseLineItemCreativeAssociationServiceRestTransport._BaseGetOperation._get_http_options()
            request, metadata = self._interceptor.pre_get_operation(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BaseLineItemCreativeAssociationServiceRestTransport._BaseGetOperation,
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
                    f"Sending request for google.ads.admanager_v1.LineItemCreativeAssociationServiceClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "rpcName": "GetOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = LineItemCreativeAssociationServiceRestTransport._GetOperation._get_response(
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
                    "Received response for google.ads.admanager_v1.LineItemCreativeAssociationServiceAsyncClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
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


__all__ = ("LineItemCreativeAssociationServiceRestTransport",)
