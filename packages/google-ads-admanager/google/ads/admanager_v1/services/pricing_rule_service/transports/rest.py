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
from google.ads.admanager_v1.types import pricing_rule_messages, pricing_rule_service

from .base import DEFAULT_CLIENT_INFO as BASE_DEFAULT_CLIENT_INFO
from .rest_base import _BasePricingRuleServiceRestTransport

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


class PricingRuleServiceRestInterceptor:
    """Interceptor for PricingRuleService.

    Interceptors are used to manipulate requests, request metadata, and responses
    in arbitrary ways.
    Example use cases include:
    * Logging
    * Verifying requests according to service or custom semantics
    * Stripping extraneous information from responses

    These use cases and more can be enabled by injecting an
    instance of a custom subclass when constructing the PricingRuleServiceRestTransport.

    .. code-block:: python
        class MyCustomPricingRuleServiceInterceptor(PricingRuleServiceRestInterceptor):
            def pre_batch_activate_pricing_rules(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_activate_pricing_rules(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_deactivate_pricing_rules(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_deactivate_pricing_rules(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_batch_enable_target_cpm_pricing_rules(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_batch_enable_target_cpm_pricing_rules(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_create_pricing_rule(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_create_pricing_rule(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_get_pricing_rule(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_get_pricing_rule(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_list_pricing_rules(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_list_pricing_rules(self, response):
                logging.log(f"Received response: {response}")
                return response

            def pre_update_pricing_rule(self, request, metadata):
                logging.log(f"Received request: {request}")
                return request, metadata

            def post_update_pricing_rule(self, response):
                logging.log(f"Received response: {response}")
                return response

        transport = PricingRuleServiceRestTransport(interceptor=MyCustomPricingRuleServiceInterceptor())
        client = PricingRuleServiceClient(transport=transport)


    """

    def pre_batch_activate_pricing_rules(
        self,
        request: pricing_rule_service.BatchActivatePricingRulesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.BatchActivatePricingRulesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_activate_pricing_rules

        Override in a subclass to manipulate the request or metadata
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_batch_activate_pricing_rules(
        self, response: pricing_rule_service.BatchActivatePricingRulesResponse
    ) -> pricing_rule_service.BatchActivatePricingRulesResponse:
        """Post-rpc interceptor for batch_activate_pricing_rules

        DEPRECATED. Please use the `post_batch_activate_pricing_rules_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code. This `post_batch_activate_pricing_rules` interceptor runs
        before the `post_batch_activate_pricing_rules_with_metadata` interceptor.
        """
        return response

    def post_batch_activate_pricing_rules_with_metadata(
        self,
        response: pricing_rule_service.BatchActivatePricingRulesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.BatchActivatePricingRulesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_activate_pricing_rules

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the PricingRuleService server but before it is returned to user code.

        We recommend only using this `post_batch_activate_pricing_rules_with_metadata`
        interceptor in new development instead of the `post_batch_activate_pricing_rules` interceptor.
        When both interceptors are used, this `post_batch_activate_pricing_rules_with_metadata` interceptor runs after the
        `post_batch_activate_pricing_rules` interceptor. The (possibly modified) response returned by
        `post_batch_activate_pricing_rules` will be passed to
        `post_batch_activate_pricing_rules_with_metadata`.
        """
        return response, metadata

    def pre_batch_deactivate_pricing_rules(
        self,
        request: pricing_rule_service.BatchDeactivatePricingRulesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.BatchDeactivatePricingRulesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_deactivate_pricing_rules

        Override in a subclass to manipulate the request or metadata
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_batch_deactivate_pricing_rules(
        self, response: pricing_rule_service.BatchDeactivatePricingRulesResponse
    ) -> pricing_rule_service.BatchDeactivatePricingRulesResponse:
        """Post-rpc interceptor for batch_deactivate_pricing_rules

        DEPRECATED. Please use the `post_batch_deactivate_pricing_rules_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code. This `post_batch_deactivate_pricing_rules` interceptor runs
        before the `post_batch_deactivate_pricing_rules_with_metadata` interceptor.
        """
        return response

    def post_batch_deactivate_pricing_rules_with_metadata(
        self,
        response: pricing_rule_service.BatchDeactivatePricingRulesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.BatchDeactivatePricingRulesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_deactivate_pricing_rules

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the PricingRuleService server but before it is returned to user code.

        We recommend only using this `post_batch_deactivate_pricing_rules_with_metadata`
        interceptor in new development instead of the `post_batch_deactivate_pricing_rules` interceptor.
        When both interceptors are used, this `post_batch_deactivate_pricing_rules_with_metadata` interceptor runs after the
        `post_batch_deactivate_pricing_rules` interceptor. The (possibly modified) response returned by
        `post_batch_deactivate_pricing_rules` will be passed to
        `post_batch_deactivate_pricing_rules_with_metadata`.
        """
        return response, metadata

    def pre_batch_enable_target_cpm_pricing_rules(
        self,
        request: pricing_rule_service.BatchEnableTargetCpmPricingRulesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.BatchEnableTargetCpmPricingRulesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for batch_enable_target_cpm_pricing_rules

        Override in a subclass to manipulate the request or metadata
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_batch_enable_target_cpm_pricing_rules(
        self, response: pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse
    ) -> pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse:
        """Post-rpc interceptor for batch_enable_target_cpm_pricing_rules

        DEPRECATED. Please use the `post_batch_enable_target_cpm_pricing_rules_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code. This `post_batch_enable_target_cpm_pricing_rules` interceptor runs
        before the `post_batch_enable_target_cpm_pricing_rules_with_metadata` interceptor.
        """
        return response

    def post_batch_enable_target_cpm_pricing_rules_with_metadata(
        self,
        response: pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for batch_enable_target_cpm_pricing_rules

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the PricingRuleService server but before it is returned to user code.

        We recommend only using this `post_batch_enable_target_cpm_pricing_rules_with_metadata`
        interceptor in new development instead of the `post_batch_enable_target_cpm_pricing_rules` interceptor.
        When both interceptors are used, this `post_batch_enable_target_cpm_pricing_rules_with_metadata` interceptor runs after the
        `post_batch_enable_target_cpm_pricing_rules` interceptor. The (possibly modified) response returned by
        `post_batch_enable_target_cpm_pricing_rules` will be passed to
        `post_batch_enable_target_cpm_pricing_rules_with_metadata`.
        """
        return response, metadata

    def pre_create_pricing_rule(
        self,
        request: pricing_rule_service.CreatePricingRuleRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.CreatePricingRuleRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for create_pricing_rule

        Override in a subclass to manipulate the request or metadata
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_create_pricing_rule(
        self, response: pricing_rule_messages.PricingRule
    ) -> pricing_rule_messages.PricingRule:
        """Post-rpc interceptor for create_pricing_rule

        DEPRECATED. Please use the `post_create_pricing_rule_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code. This `post_create_pricing_rule` interceptor runs
        before the `post_create_pricing_rule_with_metadata` interceptor.
        """
        return response

    def post_create_pricing_rule_with_metadata(
        self,
        response: pricing_rule_messages.PricingRule,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_messages.PricingRule, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for create_pricing_rule

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the PricingRuleService server but before it is returned to user code.

        We recommend only using this `post_create_pricing_rule_with_metadata`
        interceptor in new development instead of the `post_create_pricing_rule` interceptor.
        When both interceptors are used, this `post_create_pricing_rule_with_metadata` interceptor runs after the
        `post_create_pricing_rule` interceptor. The (possibly modified) response returned by
        `post_create_pricing_rule` will be passed to
        `post_create_pricing_rule_with_metadata`.
        """
        return response, metadata

    def pre_get_pricing_rule(
        self,
        request: pricing_rule_service.GetPricingRuleRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.GetPricingRuleRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for get_pricing_rule

        Override in a subclass to manipulate the request or metadata
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_get_pricing_rule(
        self, response: pricing_rule_messages.PricingRule
    ) -> pricing_rule_messages.PricingRule:
        """Post-rpc interceptor for get_pricing_rule

        DEPRECATED. Please use the `post_get_pricing_rule_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code. This `post_get_pricing_rule` interceptor runs
        before the `post_get_pricing_rule_with_metadata` interceptor.
        """
        return response

    def post_get_pricing_rule_with_metadata(
        self,
        response: pricing_rule_messages.PricingRule,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_messages.PricingRule, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for get_pricing_rule

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the PricingRuleService server but before it is returned to user code.

        We recommend only using this `post_get_pricing_rule_with_metadata`
        interceptor in new development instead of the `post_get_pricing_rule` interceptor.
        When both interceptors are used, this `post_get_pricing_rule_with_metadata` interceptor runs after the
        `post_get_pricing_rule` interceptor. The (possibly modified) response returned by
        `post_get_pricing_rule` will be passed to
        `post_get_pricing_rule_with_metadata`.
        """
        return response, metadata

    def pre_list_pricing_rules(
        self,
        request: pricing_rule_service.ListPricingRulesRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.ListPricingRulesRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for list_pricing_rules

        Override in a subclass to manipulate the request or metadata
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_list_pricing_rules(
        self, response: pricing_rule_service.ListPricingRulesResponse
    ) -> pricing_rule_service.ListPricingRulesResponse:
        """Post-rpc interceptor for list_pricing_rules

        DEPRECATED. Please use the `post_list_pricing_rules_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code. This `post_list_pricing_rules` interceptor runs
        before the `post_list_pricing_rules_with_metadata` interceptor.
        """
        return response

    def post_list_pricing_rules_with_metadata(
        self,
        response: pricing_rule_service.ListPricingRulesResponse,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.ListPricingRulesResponse,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Post-rpc interceptor for list_pricing_rules

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the PricingRuleService server but before it is returned to user code.

        We recommend only using this `post_list_pricing_rules_with_metadata`
        interceptor in new development instead of the `post_list_pricing_rules` interceptor.
        When both interceptors are used, this `post_list_pricing_rules_with_metadata` interceptor runs after the
        `post_list_pricing_rules` interceptor. The (possibly modified) response returned by
        `post_list_pricing_rules` will be passed to
        `post_list_pricing_rules_with_metadata`.
        """
        return response, metadata

    def pre_update_pricing_rule(
        self,
        request: pricing_rule_service.UpdatePricingRuleRequest,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_service.UpdatePricingRuleRequest,
        Sequence[Tuple[str, Union[str, bytes]]],
    ]:
        """Pre-rpc interceptor for update_pricing_rule

        Override in a subclass to manipulate the request or metadata
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_update_pricing_rule(
        self, response: pricing_rule_messages.PricingRule
    ) -> pricing_rule_messages.PricingRule:
        """Post-rpc interceptor for update_pricing_rule

        DEPRECATED. Please use the `post_update_pricing_rule_with_metadata`
        interceptor instead.

        Override in a subclass to read or manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code. This `post_update_pricing_rule` interceptor runs
        before the `post_update_pricing_rule_with_metadata` interceptor.
        """
        return response

    def post_update_pricing_rule_with_metadata(
        self,
        response: pricing_rule_messages.PricingRule,
        metadata: Sequence[Tuple[str, Union[str, bytes]]],
    ) -> Tuple[
        pricing_rule_messages.PricingRule, Sequence[Tuple[str, Union[str, bytes]]]
    ]:
        """Post-rpc interceptor for update_pricing_rule

        Override in a subclass to read or manipulate the response or metadata after it
        is returned by the PricingRuleService server but before it is returned to user code.

        We recommend only using this `post_update_pricing_rule_with_metadata`
        interceptor in new development instead of the `post_update_pricing_rule` interceptor.
        When both interceptors are used, this `post_update_pricing_rule_with_metadata` interceptor runs after the
        `post_update_pricing_rule` interceptor. The (possibly modified) response returned by
        `post_update_pricing_rule` will be passed to
        `post_update_pricing_rule_with_metadata`.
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
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_cancel_operation(self, response: None) -> None:
        """Post-rpc interceptor for cancel_operation

        Override in a subclass to manipulate the response
        after it is returned by the PricingRuleService server but before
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
        before they are sent to the PricingRuleService server.
        """
        return request, metadata

    def post_get_operation(
        self, response: operations_pb2.Operation
    ) -> operations_pb2.Operation:
        """Post-rpc interceptor for get_operation

        Override in a subclass to manipulate the response
        after it is returned by the PricingRuleService server but before
        it is returned to user code.
        """
        return response


@dataclasses.dataclass
class PricingRuleServiceRestStub:
    _session: AuthorizedSession
    _host: str
    _interceptor: PricingRuleServiceRestInterceptor
    _client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None


class PricingRuleServiceRestTransport(_BasePricingRuleServiceRestTransport):
    """REST backend synchronous transport for PricingRuleService.

    Provides methods for handling ``PricingRule`` objects.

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
        interceptor: Optional[PricingRuleServiceRestInterceptor] = None,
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
            interceptor (Optional[PricingRuleServiceRestInterceptor]): Interceptor used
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
        self._interceptor = interceptor or PricingRuleServiceRestInterceptor()
        self._prep_wrapped_messages(client_info)

    class _BatchActivatePricingRules(
        _BasePricingRuleServiceRestTransport._BaseBatchActivatePricingRules,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.BatchActivatePricingRules")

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
            request: pricing_rule_service.BatchActivatePricingRulesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> pricing_rule_service.BatchActivatePricingRulesResponse:
            r"""Call the batch activate pricing
            rules method over HTTP.

                Args:
                    request (~.pricing_rule_service.BatchActivatePricingRulesRequest):
                        The request object. Request object for ``BatchActivatePricingRules`` method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.pricing_rule_service.BatchActivatePricingRulesResponse:
                        Response object for ``BatchActivatePricingRules``
                    method.

            """

            http_options = _BasePricingRuleServiceRestTransport._BaseBatchActivatePricingRules._get_http_options()
            request, metadata = self._interceptor.pre_batch_activate_pricing_rules(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseBatchActivatePricingRules,
                    "_BaseBatchActivatePricingRules__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.BatchActivatePricingRules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "BatchActivatePricingRules",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._BatchActivatePricingRules._get_response(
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
            resp = pricing_rule_service.BatchActivatePricingRulesResponse()
            pb_resp = pricing_rule_service.BatchActivatePricingRulesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_activate_pricing_rules(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_batch_activate_pricing_rules_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        pricing_rule_service.BatchActivatePricingRulesResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.PricingRuleServiceClient.batch_activate_pricing_rules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "BatchActivatePricingRules",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchDeactivatePricingRules(
        _BasePricingRuleServiceRestTransport._BaseBatchDeactivatePricingRules,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.BatchDeactivatePricingRules")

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
            request: pricing_rule_service.BatchDeactivatePricingRulesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> pricing_rule_service.BatchDeactivatePricingRulesResponse:
            r"""Call the batch deactivate pricing
            rules method over HTTP.

                Args:
                    request (~.pricing_rule_service.BatchDeactivatePricingRulesRequest):
                        The request object. Request object for ``BatchDeactivatePricingRules``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.pricing_rule_service.BatchDeactivatePricingRulesResponse:
                        Response object for ``BatchDeactivatePricingRules``
                    method.

            """

            http_options = _BasePricingRuleServiceRestTransport._BaseBatchDeactivatePricingRules._get_http_options()
            request, metadata = self._interceptor.pre_batch_deactivate_pricing_rules(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseBatchDeactivatePricingRules,
                    "_BaseBatchDeactivatePricingRules__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.BatchDeactivatePricingRules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "BatchDeactivatePricingRules",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._BatchDeactivatePricingRules._get_response(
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
            resp = pricing_rule_service.BatchDeactivatePricingRulesResponse()
            pb_resp = pricing_rule_service.BatchDeactivatePricingRulesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_deactivate_pricing_rules(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_deactivate_pricing_rules_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = pricing_rule_service.BatchDeactivatePricingRulesResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.PricingRuleServiceClient.batch_deactivate_pricing_rules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "BatchDeactivatePricingRules",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _BatchEnableTargetCpmPricingRules(
        _BasePricingRuleServiceRestTransport._BaseBatchEnableTargetCpmPricingRules,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash(
                "PricingRuleServiceRestTransport.BatchEnableTargetCpmPricingRules"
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
            request: pricing_rule_service.BatchEnableTargetCpmPricingRulesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse:
            r"""Call the batch enable target cpm
            pricing rules method over HTTP.

                Args:
                    request (~.pricing_rule_service.BatchEnableTargetCpmPricingRulesRequest):
                        The request object. Request object for ``BatchEnableTargetCpmPricingRules``
                    method.
                    retry (google.api_core.retry.Retry): Designation of what errors, if any,
                        should be retried.
                    timeout (float): The timeout for this request.
                    metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                        sent along with the request as metadata. Normally, each value must be of type `str`,
                        but for metadata keys ending with the suffix `-bin`, the corresponding values must
                        be of type `bytes`.

                Returns:
                    ~.pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse:
                        Response object for ``BatchEnableTargetCpmPricingRules``
                    method.

            """

            http_options = _BasePricingRuleServiceRestTransport._BaseBatchEnableTargetCpmPricingRules._get_http_options()
            request, metadata = (
                self._interceptor.pre_batch_enable_target_cpm_pricing_rules(
                    request, metadata
                )
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseBatchEnableTargetCpmPricingRules,
                    "_BaseBatchEnableTargetCpmPricingRules__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.BatchEnableTargetCpmPricingRules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "BatchEnableTargetCpmPricingRules",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._BatchEnableTargetCpmPricingRules._get_response(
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
            resp = pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse()
            pb_resp = pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse.pb(
                resp
            )

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_batch_enable_target_cpm_pricing_rules(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = (
                self._interceptor.post_batch_enable_target_cpm_pricing_rules_with_metadata(
                    resp, response_metadata
                )
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse.to_json(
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
                    "Received response for google.ads.admanager_v1.PricingRuleServiceClient.batch_enable_target_cpm_pricing_rules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "BatchEnableTargetCpmPricingRules",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _CreatePricingRule(
        _BasePricingRuleServiceRestTransport._BaseCreatePricingRule,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.CreatePricingRule")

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
            request: pricing_rule_service.CreatePricingRuleRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> pricing_rule_messages.PricingRule:
            r"""Call the create pricing rule method over HTTP.

            Args:
                request (~.pricing_rule_service.CreatePricingRuleRequest):
                    The request object. Request object for ``CreatePricingRule`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.pricing_rule_messages.PricingRule:
                    Rule that dictates price thresholds
                for segments of inventory.

            """

            http_options = _BasePricingRuleServiceRestTransport._BaseCreatePricingRule._get_http_options()
            request, metadata = self._interceptor.pre_create_pricing_rule(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseCreatePricingRule,
                    "_BaseCreatePricingRule__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.CreatePricingRule",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "CreatePricingRule",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._CreatePricingRule._get_response(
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
            resp = pricing_rule_messages.PricingRule()
            pb_resp = pricing_rule_messages.PricingRule.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_create_pricing_rule(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_create_pricing_rule_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = pricing_rule_messages.PricingRule.to_json(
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
                    "Received response for google.ads.admanager_v1.PricingRuleServiceClient.create_pricing_rule",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "CreatePricingRule",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _GetPricingRule(
        _BasePricingRuleServiceRestTransport._BaseGetPricingRule,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.GetPricingRule")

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
            request: pricing_rule_service.GetPricingRuleRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> pricing_rule_messages.PricingRule:
            r"""Call the get pricing rule method over HTTP.

            Args:
                request (~.pricing_rule_service.GetPricingRuleRequest):
                    The request object. Request object for ``GetPricingRule`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.pricing_rule_messages.PricingRule:
                    Rule that dictates price thresholds
                for segments of inventory.

            """

            http_options = _BasePricingRuleServiceRestTransport._BaseGetPricingRule._get_http_options()
            request, metadata = self._interceptor.pre_get_pricing_rule(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseGetPricingRule,
                    "_BaseGetPricingRule__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.GetPricingRule",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "GetPricingRule",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._GetPricingRule._get_response(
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
            resp = pricing_rule_messages.PricingRule()
            pb_resp = pricing_rule_messages.PricingRule.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_get_pricing_rule(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_get_pricing_rule_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = pricing_rule_messages.PricingRule.to_json(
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
                    "Received response for google.ads.admanager_v1.PricingRuleServiceClient.get_pricing_rule",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "GetPricingRule",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _ListPricingRules(
        _BasePricingRuleServiceRestTransport._BaseListPricingRules,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.ListPricingRules")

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
            request: pricing_rule_service.ListPricingRulesRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> pricing_rule_service.ListPricingRulesResponse:
            r"""Call the list pricing rules method over HTTP.

            Args:
                request (~.pricing_rule_service.ListPricingRulesRequest):
                    The request object. Request object for ``ListPricingRules`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.pricing_rule_service.ListPricingRulesResponse:
                    Response object for ``ListPricingRulesRequest``
                containing matching ``PricingRule`` objects.

            """

            http_options = _BasePricingRuleServiceRestTransport._BaseListPricingRules._get_http_options()
            request, metadata = self._interceptor.pre_list_pricing_rules(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseListPricingRules,
                    "_BaseListPricingRules__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.ListPricingRules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "ListPricingRules",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._ListPricingRules._get_response(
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
            resp = pricing_rule_service.ListPricingRulesResponse()
            pb_resp = pricing_rule_service.ListPricingRulesResponse.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_list_pricing_rules(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_list_pricing_rules_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = (
                        pricing_rule_service.ListPricingRulesResponse.to_json(response)
                    )
                except:
                    response_payload = None
                http_response = {
                    "payload": response_payload,
                    "headers": dict(response.headers),
                    "status": response.status_code,
                }
                _LOGGER.debug(
                    "Received response for google.ads.admanager_v1.PricingRuleServiceClient.list_pricing_rules",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "ListPricingRules",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    class _UpdatePricingRule(
        _BasePricingRuleServiceRestTransport._BaseUpdatePricingRule,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.UpdatePricingRule")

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
            request: pricing_rule_service.UpdatePricingRuleRequest,
            *,
            retry: OptionalRetry = gapic_v1.method.DEFAULT,
            timeout: Optional[float] = None,
            metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
        ) -> pricing_rule_messages.PricingRule:
            r"""Call the update pricing rule method over HTTP.

            Args:
                request (~.pricing_rule_service.UpdatePricingRuleRequest):
                    The request object. Request object for ``UpdatePricingRule`` method.
                retry (google.api_core.retry.Retry): Designation of what errors, if any,
                    should be retried.
                timeout (float): The timeout for this request.
                metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                    sent along with the request as metadata. Normally, each value must be of type `str`,
                    but for metadata keys ending with the suffix `-bin`, the corresponding values must
                    be of type `bytes`.

            Returns:
                ~.pricing_rule_messages.PricingRule:
                    Rule that dictates price thresholds
                for segments of inventory.

            """

            http_options = _BasePricingRuleServiceRestTransport._BaseUpdatePricingRule._get_http_options()
            request, metadata = self._interceptor.pre_update_pricing_rule(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseUpdatePricingRule,
                    "_BaseUpdatePricingRule__REQUIRED_FIELDS_DEFAULT_VALUES",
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.UpdatePricingRule",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "UpdatePricingRule",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._UpdatePricingRule._get_response(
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
            resp = pricing_rule_messages.PricingRule()
            pb_resp = pricing_rule_messages.PricingRule.pb(resp)

            json_format.Parse(response.content, pb_resp, ignore_unknown_fields=True)
            resp = self._interceptor.post_update_pricing_rule(resp)
            response_metadata = [(k, str(v)) for k, v in response.headers.items()]
            resp, _ = self._interceptor.post_update_pricing_rule_with_metadata(
                resp, response_metadata
            )
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                logging.DEBUG
            ):  # pragma: NO COVER
                try:
                    response_payload = pricing_rule_messages.PricingRule.to_json(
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
                    "Received response for google.ads.admanager_v1.PricingRuleServiceClient.update_pricing_rule",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "UpdatePricingRule",
                        "metadata": http_response["headers"],
                        "httpResponse": http_response,
                    },
                )
            return resp

    @property
    def batch_activate_pricing_rules(
        self,
    ) -> Callable[
        [pricing_rule_service.BatchActivatePricingRulesRequest],
        pricing_rule_service.BatchActivatePricingRulesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchActivatePricingRules(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_deactivate_pricing_rules(
        self,
    ) -> Callable[
        [pricing_rule_service.BatchDeactivatePricingRulesRequest],
        pricing_rule_service.BatchDeactivatePricingRulesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchDeactivatePricingRules(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def batch_enable_target_cpm_pricing_rules(
        self,
    ) -> Callable[
        [pricing_rule_service.BatchEnableTargetCpmPricingRulesRequest],
        pricing_rule_service.BatchEnableTargetCpmPricingRulesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._BatchEnableTargetCpmPricingRules(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def create_pricing_rule(
        self,
    ) -> Callable[
        [pricing_rule_service.CreatePricingRuleRequest],
        pricing_rule_messages.PricingRule,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._CreatePricingRule(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def get_pricing_rule(
        self,
    ) -> Callable[
        [pricing_rule_service.GetPricingRuleRequest], pricing_rule_messages.PricingRule
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._GetPricingRule(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def list_pricing_rules(
        self,
    ) -> Callable[
        [pricing_rule_service.ListPricingRulesRequest],
        pricing_rule_service.ListPricingRulesResponse,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._ListPricingRules(
            self._session,
            self._host,
            self._interceptor,
            getattr(self, "_client_options", None),
        )  # type: ignore

    @property
    def update_pricing_rule(
        self,
    ) -> Callable[
        [pricing_rule_service.UpdatePricingRuleRequest],
        pricing_rule_messages.PricingRule,
    ]:
        # The return type is fine, but mypy isn't sophisticated enough to determine what's going on here.
        # In C++ this would require a dynamic_cast
        return self._UpdatePricingRule(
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
        _BasePricingRuleServiceRestTransport._BaseCancelOperation,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.CancelOperation")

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

            http_options = _BasePricingRuleServiceRestTransport._BaseCancelOperation._get_http_options()
            request, metadata = self._interceptor.pre_cancel_operation(
                request, metadata
            )
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseCancelOperation,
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.CancelOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "CancelOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._CancelOperation._get_response(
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
        _BasePricingRuleServiceRestTransport._BaseGetOperation,
        PricingRuleServiceRestStub,
    ):
        def __hash__(self):
            return hash("PricingRuleServiceRestTransport.GetOperation")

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

            http_options = _BasePricingRuleServiceRestTransport._BaseGetOperation._get_http_options()
            request, metadata = self._interceptor.pre_get_operation(request, metadata)
            transcoded_request, body, query_params = transcode_request(
                http_options,
                request,
                required_fields_default_values=getattr(
                    _BasePricingRuleServiceRestTransport._BaseGetOperation,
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
                    f"Sending request for google.ads.admanager_v1.PricingRuleServiceClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
                        "rpcName": "GetOperation",
                        "httpRequest": http_request,
                        "metadata": http_request["headers"],
                    },
                )

            # Send the request
            response = PricingRuleServiceRestTransport._GetOperation._get_response(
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
                    "Received response for google.ads.admanager_v1.PricingRuleServiceAsyncClient.GetOperation",
                    extra={
                        "serviceName": "google.ads.admanager.v1.PricingRuleService",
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


__all__ = ("PricingRuleServiceRestTransport",)
