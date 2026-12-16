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
import warnings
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

from google.cloud.universalledger_v1 import gapic_version as package_version

try:
    OptionalRetry = Union[retries.AsyncRetry, gapic_v1.method._MethodDefault, None]
except AttributeError:  # pragma: NO COVER
    OptionalRetry = Union[retries.AsyncRetry, object, None]  # type: ignore

from google.cloud.location import locations_pb2  # type: ignore

from google.cloud.universalledger_v1.services.universal_ledger import pagers
from google.cloud.universalledger_v1.types import query, types, universalledger

from .client import UniversalLedgerClient
from .transports.base import DEFAULT_CLIENT_INFO, UniversalLedgerTransport
from .transports.grpc_asyncio import UniversalLedgerGrpcAsyncIOTransport

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = std_logging.getLogger(__name__)


class UniversalLedgerAsyncClient:
    """A service for interacting with the Google Cloud Universal
    Ledger. Endpoints are pre-created and managed by Google and
    cannot be modified by users.
    The names of available endpoints will be provided in the public
    documentation.
    An endpoint is a regional resource within a Universal Ledger
    network. Requests sent to an endpoint may be routed to different
    validators in the given network within the given region.
    """

    _client: UniversalLedgerClient

    # Copy defaults from the synchronous client for use here.
    # Note: DEFAULT_ENDPOINT is deprecated. Use _DEFAULT_ENDPOINT_TEMPLATE instead.
    DEFAULT_ENDPOINT = UniversalLedgerClient.DEFAULT_ENDPOINT
    DEFAULT_MTLS_ENDPOINT = UniversalLedgerClient.DEFAULT_MTLS_ENDPOINT
    _DEFAULT_ENDPOINT_TEMPLATE = UniversalLedgerClient._DEFAULT_ENDPOINT_TEMPLATE
    _DEFAULT_UNIVERSE = UniversalLedgerClient._DEFAULT_UNIVERSE

    endpoint_path = staticmethod(UniversalLedgerClient.endpoint_path)
    parse_endpoint_path = staticmethod(UniversalLedgerClient.parse_endpoint_path)
    common_billing_account_path = staticmethod(
        UniversalLedgerClient.common_billing_account_path
    )
    parse_common_billing_account_path = staticmethod(
        UniversalLedgerClient.parse_common_billing_account_path
    )
    common_folder_path = staticmethod(UniversalLedgerClient.common_folder_path)
    parse_common_folder_path = staticmethod(
        UniversalLedgerClient.parse_common_folder_path
    )
    common_organization_path = staticmethod(
        UniversalLedgerClient.common_organization_path
    )
    parse_common_organization_path = staticmethod(
        UniversalLedgerClient.parse_common_organization_path
    )
    common_project_path = staticmethod(UniversalLedgerClient.common_project_path)
    parse_common_project_path = staticmethod(
        UniversalLedgerClient.parse_common_project_path
    )
    common_location_path = staticmethod(UniversalLedgerClient.common_location_path)
    parse_common_location_path = staticmethod(
        UniversalLedgerClient.parse_common_location_path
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
            UniversalLedgerAsyncClient: The constructed client.
        """
        sa_info_func = (
            UniversalLedgerClient.from_service_account_info.__func__  # type: ignore
        )
        return sa_info_func(UniversalLedgerAsyncClient, info, *args, **kwargs)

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
            UniversalLedgerAsyncClient: The constructed client.
        """
        sa_file_func = (
            UniversalLedgerClient.from_service_account_file.__func__  # type: ignore
        )
        return sa_file_func(UniversalLedgerAsyncClient, filename, *args, **kwargs)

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
        return UniversalLedgerClient.get_mtls_endpoint_and_cert_source(client_options)  # type: ignore

    @property
    def transport(self) -> UniversalLedgerTransport:
        """Returns the transport used by the client instance.

        Returns:
            UniversalLedgerTransport: The transport used by the client instance.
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

    get_transport_class = UniversalLedgerClient.get_transport_class

    def __init__(
        self,
        *,
        credentials: Optional[ga_credentials.Credentials] = None,
        transport: Optional[
            Union[
                str, UniversalLedgerTransport, Callable[..., UniversalLedgerTransport]
            ]
        ] = "grpc_asyncio",
        client_options: Optional[ClientOptions] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
    ) -> None:
        """Instantiates the universal ledger async client.

        Args:
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            transport (Optional[Union[str,UniversalLedgerTransport,Callable[..., UniversalLedgerTransport]]]):
                The transport to use, or a Callable that constructs and returns a new transport to use.
                If a Callable is given, it will be called with the same set of initialization
                arguments as used in the UniversalLedgerTransport constructor.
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
        self._client = UniversalLedgerClient(
            credentials=credentials,
            transport=transport,
            client_options=client_options,
            client_info=client_info,
        )

        if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
            std_logging.DEBUG
        ):  # pragma: NO COVER
            _LOGGER.debug(
                "Created client `google.cloud.universalledger_v1.UniversalLedgerAsyncClient`.",
                extra={
                    "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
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
                    "serviceName": "google.cloud.universalledger.v1.UniversalLedger",
                    "credentialsType": None,
                },
            )

    async def submit_transaction(
        self,
        request: Optional[Union[universalledger.SubmitTransactionRequest, dict]] = None,
        *,
        endpoint: Optional[str] = None,
        serialized_signed_transaction: Optional[bytes] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> universalledger.SubmitTransactionResponse:
        r"""Submits a transaction to the network.
        The request is first validated for basic correctness. If
        validation fails, the request will fail immediately.
        If validation succeeds, this method returns only after
        the transaction has been replicated across a majority of
        validators in the network, or until the request fails.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import universalledger_v1

            async def sample_submit_transaction():
                # Create a client
                client = universalledger_v1.UniversalLedgerAsyncClient()

                # Initialize request argument(s)
                request = universalledger_v1.SubmitTransactionRequest(
                    endpoint="endpoint_value",
                    serialized_signed_transaction=b'serialized_signed_transaction_blob',
                )

                # Make the request
                response = await client.submit_transaction(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.universalledger_v1.types.SubmitTransactionRequest, dict]]):
                The request object. Request message for
                SubmitTransaction.
            endpoint (:class:`str`):
                Required. The endpoint to submit the transaction to.
                Format:
                ``projects/{project}/locations/{location}/endpoints/{endpoint}``
                The location is a region.

                This corresponds to the ``endpoint`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            serialized_signed_transaction (:class:`bytes`):
                Required. A protobuf serialized
                [SignedTransaction][google.cloud.universalledger.v1.SignedTransaction]
                to submit to the ledger. Using a serialized format
                ensures that all validators compute the same transaction
                ID as the SHA-256 digest of the serialized bytes.

                This corresponds to the ``serialized_signed_transaction`` field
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
            google.cloud.universalledger_v1.types.SubmitTransactionResponse:
                Response message for
                SubmitTransaction.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [endpoint, serialized_signed_transaction]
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
        if not isinstance(request, universalledger.SubmitTransactionRequest):
            request = universalledger.SubmitTransactionRequest(request)

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if endpoint is not None:
            request.endpoint = endpoint
        if serialized_signed_transaction is not None:
            request.serialized_signed_transaction = serialized_signed_transaction

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.submit_transaction
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("endpoint", request.endpoint),)),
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

    async def list_endpoints(
        self,
        request: Optional[Union[universalledger.ListEndpointsRequest, dict]] = None,
        *,
        parent: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> pagers.ListEndpointsAsyncPager:
        r"""Lists all endpoints for a given project and location.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import universalledger_v1

            async def sample_list_endpoints():
                # Create a client
                client = universalledger_v1.UniversalLedgerAsyncClient()

                # Initialize request argument(s)
                request = universalledger_v1.ListEndpointsRequest(
                    parent="parent_value",
                )

                # Make the request
                page_result = client.list_endpoints(request=request)

                # Handle the response
                async for response in page_result:
                    print(response)

        Args:
            request (Optional[Union[google.cloud.universalledger_v1.types.ListEndpointsRequest, dict]]):
                The request object. Request message for ListEndpoints.
            parent (:class:`str`):
                Required. The parent, which owns this collection of
                endpoints. Format:
                ``projects/{project}/locations/{location}``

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
            google.cloud.universalledger_v1.services.universal_ledger.pagers.ListEndpointsAsyncPager:
                Response message for ListEndpoints.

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
        if not isinstance(request, universalledger.ListEndpointsRequest):
            request = universalledger.ListEndpointsRequest(request)

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if parent is not None:
            request.parent = parent

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.list_endpoints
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
        response = pagers.ListEndpointsAsyncPager(
            method=rpc,
            request=request,
            response=response,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    async def get_endpoint(
        self,
        request: Optional[Union[universalledger.GetEndpointRequest, dict]] = None,
        *,
        name: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> universalledger.Endpoint:
        r"""Gets the details of a specific endpoint.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import universalledger_v1

            async def sample_get_endpoint():
                # Create a client
                client = universalledger_v1.UniversalLedgerAsyncClient()

                # Initialize request argument(s)
                request = universalledger_v1.GetEndpointRequest(
                    name="name_value",
                )

                # Make the request
                response = await client.get_endpoint(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.universalledger_v1.types.GetEndpointRequest, dict]]):
                The request object. Request message for GetEndpoint.
            name (:class:`str`):
                Required. The name of the endpoint to retrieve. Format:
                ``projects/{project}/locations/{location}/endpoints/{endpoint}``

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
            google.cloud.universalledger_v1.types.Endpoint:
                Represents a Universal Ledger
                endpoint.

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
        if not isinstance(request, universalledger.GetEndpointRequest):
            request = universalledger.GetEndpointRequest(request)

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if name is not None:
            request.name = name

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.get_endpoint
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

    async def submit_operational_transaction(
        self,
        request: Optional[
            Union[universalledger.SubmitOperationalTransactionRequest, dict]
        ] = None,
        *,
        endpoint: Optional[str] = None,
        serialized_signed_operational_transaction: Optional[bytes] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> universalledger.SubmitOperationalTransactionResponse:
        r"""Submits an operational transaction to the network.
        This method returns only after the transaction has been
        replicated across a majority of validators in the
        network, or if the transaction fails.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import universalledger_v1

            async def sample_submit_operational_transaction():
                # Create a client
                client = universalledger_v1.UniversalLedgerAsyncClient()

                # Initialize request argument(s)
                request = universalledger_v1.SubmitOperationalTransactionRequest(
                    endpoint="endpoint_value",
                    serialized_signed_operational_transaction=b'serialized_signed_operational_transaction_blob',
                )

                # Make the request
                response = await client.submit_operational_transaction(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.universalledger_v1.types.SubmitOperationalTransactionRequest, dict]]):
                The request object. Request message for
                SubmitOperationalTransaction.
            endpoint (:class:`str`):
                Required. The endpoint to serve the request. Format:
                ``projects/{project}/locations/{location}/endpoints/{endpoint}``
                The location is a region.

                This corresponds to the ``endpoint`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            serialized_signed_operational_transaction (:class:`bytes`):
                Required. A protobuf serialized
                [SignedTransaction][google.cloud.universalledger.v1.SignedTransaction]
                to submit to the ledger. The enclosed client transaction
                must be an operational transaction, and the sender must
                be the platform operator. Using a serialized format
                ensures that all validators compute the same transaction
                ID as the SHA-256 digest of the serialized bytes.

                This corresponds to the ``serialized_signed_operational_transaction`` field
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
            google.cloud.universalledger_v1.types.SubmitOperationalTransactionResponse:
                Response message for
                SubmitOperationalTransaction.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [endpoint, serialized_signed_operational_transaction]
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
        if not isinstance(request, universalledger.SubmitOperationalTransactionRequest):
            request = universalledger.SubmitOperationalTransactionRequest(request)

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if endpoint is not None:
            request.endpoint = endpoint
        if serialized_signed_operational_transaction is not None:
            request.serialized_signed_operational_transaction = (
                serialized_signed_operational_transaction
            )

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.submit_operational_transaction
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("endpoint", request.endpoint),)),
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

    async def query_transaction_state(
        self,
        request: Optional[
            Union[universalledger.QueryTransactionStateRequest, dict]
        ] = None,
        *,
        endpoint: Optional[str] = None,
        transaction_digest_hex: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> universalledger.QueryTransactionStateResponse:
        r"""Deprecated: Use the
        [QueryData][google.cloud.universalledger.v1.UniversalLedger.QueryData]
        method instead. Queries the state of a transaction. This method
        can be called for any transaction submitted to the network. The
        returned transaction details may vary between calls, because an
        endpoint may route requests to different validators within the
        network and region, and the validators may not be at the same
        round ID at any given time.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import universalledger_v1

            async def sample_query_transaction_state():
                # Create a client
                client = universalledger_v1.UniversalLedgerAsyncClient()

                # Initialize request argument(s)
                request = universalledger_v1.QueryTransactionStateRequest(
                    endpoint="endpoint_value",
                    transaction_digest_hex="transaction_digest_hex_value",
                )

                # Make the request
                response = await client.query_transaction_state(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.universalledger_v1.types.QueryTransactionStateRequest, dict]]):
                The request object. Request message for
                QueryTransactionState.
            endpoint (:class:`str`):
                Required. The endpoint to serve the request. Format:
                ``projects/{project}/locations/{location}/endpoints/{endpoint}``
                The location is a region.

                This corresponds to the ``endpoint`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            transaction_digest_hex (:class:`str`):
                Required. The transaction ID to get
                the state of.

                This corresponds to the ``transaction_digest_hex`` field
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
            google.cloud.universalledger_v1.types.QueryTransactionStateResponse:
                Response message for
                QueryTransactionState.

        """
        warnings.warn(
            "UniversalLedgerAsyncClient.query_transaction_state is deprecated",
            DeprecationWarning,
        )

        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [endpoint, transaction_digest_hex]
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
        if not isinstance(request, universalledger.QueryTransactionStateRequest):
            request = universalledger.QueryTransactionStateRequest(request)

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if endpoint is not None:
            request.endpoint = endpoint
        if transaction_digest_hex is not None:
            request.transaction_digest_hex = transaction_digest_hex

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.query_transaction_state
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("endpoint", request.endpoint),)),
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

    async def query_account(
        self,
        request: Optional[Union[universalledger.QueryAccountRequest, dict]] = None,
        *,
        endpoint: Optional[str] = None,
        account_id: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> universalledger.QueryAccountResponse:
        r"""Deprecated: Use the
        [QueryData][google.cloud.universalledger.v1.UniversalLedger.QueryData]
        method instead. Queries all the information stored about an
        account in the network. The returned account details may vary
        between calls, because an endpoint may route requests to
        different validators within the network and region, and the
        validators may not be at the same round ID at any given time.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import universalledger_v1

            async def sample_query_account():
                # Create a client
                client = universalledger_v1.UniversalLedgerAsyncClient()

                # Initialize request argument(s)
                request = universalledger_v1.QueryAccountRequest(
                    endpoint="endpoint_value",
                    account_id="account_id_value",
                )

                # Make the request
                response = await client.query_account(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.universalledger_v1.types.QueryAccountRequest, dict]]):
                The request object. Request message for QueryAccount.
            endpoint (:class:`str`):
                Required. The endpoint to serve the request. Format:
                ``projects/{project}/locations/{location}/endpoints/{endpoint}``
                The location is a region.

                This corresponds to the ``endpoint`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            account_id (:class:`str`):
                Required. The account ID to get
                information about. The value is limited
                to 60 characters.

                This corresponds to the ``account_id`` field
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
            google.cloud.universalledger_v1.types.QueryAccountResponse:
                Response message for QueryAccount.
        """
        warnings.warn(
            "UniversalLedgerAsyncClient.query_account is deprecated", DeprecationWarning
        )

        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [endpoint, account_id]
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
        if not isinstance(request, universalledger.QueryAccountRequest):
            request = universalledger.QueryAccountRequest(request)

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if endpoint is not None:
            request.endpoint = endpoint
        if account_id is not None:
            request.account_id = account_id

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.query_account
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("endpoint", request.endpoint),)),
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

    async def query_data(
        self,
        request: Optional[Union[universalledger.QueryDataRequest, dict]] = None,
        *,
        endpoint: Optional[str] = None,
        serialized_signed_query_request: Optional[bytes] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> universalledger.QueryDataResponse:
        r"""Queries the network for information stored on the ledger, such
        as accounts and transactions.

        Access to certain sensitive fields, such as account balances,
        may be restricted based on the identity of the sender derived
        from the signature in the request. If the sender lacks
        permission, sensitive fields will be redacted from the response
        and reported in the ``redacted_fields`` field.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.cloud import universalledger_v1

            async def sample_query_data():
                # Create a client
                client = universalledger_v1.UniversalLedgerAsyncClient()

                # Initialize request argument(s)
                request = universalledger_v1.QueryDataRequest(
                    endpoint="endpoint_value",
                    serialized_signed_query_request=b'serialized_signed_query_request_blob',
                )

                # Make the request
                response = await client.query_data(request=request)

                # Handle the response
                print(response)

        Args:
            request (Optional[Union[google.cloud.universalledger_v1.types.QueryDataRequest, dict]]):
                The request object. Request message for QueryData.
            endpoint (:class:`str`):
                Required. The endpoint to serve the request. Format:
                ``projects/{project}/locations/{location}/endpoints/{endpoint}``
                The location is a region.

                This corresponds to the ``endpoint`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            serialized_signed_query_request (:class:`bytes`):
                Required. A protobuf serialized
                [SignedQueryRequest][google.cloud.universalledger.v1.SignedQueryRequest]
                to query the Universal Ledger network.

                This corresponds to the ``serialized_signed_query_request`` field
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
            google.cloud.universalledger_v1.types.QueryDataResponse:
                Response message for QueryData.
        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [endpoint, serialized_signed_query_request]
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
        if not isinstance(request, universalledger.QueryDataRequest):
            request = universalledger.QueryDataRequest(request)

        # If we have keyword arguments corresponding to fields on the
        # request, apply these.
        if endpoint is not None:
            request.endpoint = endpoint
        if serialized_signed_query_request is not None:
            request.serialized_signed_query_request = serialized_signed_query_request

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._client._transport._wrapped_methods[
            self._client._transport.query_data
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("endpoint", request.endpoint),)),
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

    async def __aenter__(self) -> "UniversalLedgerAsyncClient":
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.transport.close()


DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


__all__ = ("UniversalLedgerAsyncClient",)
