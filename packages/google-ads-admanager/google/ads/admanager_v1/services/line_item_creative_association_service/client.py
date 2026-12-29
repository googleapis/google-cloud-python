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
import json
import logging as std_logging
import os
import re
import warnings
from collections import OrderedDict
from http import HTTPStatus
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
    cast,
)

import google.protobuf
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.auth.exceptions import MutualTLSChannelError  # type: ignore
from google.auth.transport import mtls  # type: ignore
from google.auth.transport.grpc import SslCredentials  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.ads.admanager_v1 import gapic_version as package_version
from google.ads.admanager_v1._compat import (
    _observability,
    get_api_endpoint,
    get_default_mtls_endpoint,
    get_universe_domain,
    read_environment_variables,
    should_use_client_cert,
)

try:
    OptionalRetry = Union[retries.Retry, gapic_v1.method._MethodDefault, None]
except AttributeError:  # pragma: NO COVER
    OptionalRetry = Union[retries.Retry, object, None]  # type: ignore

try:
    from google.api_core import client_logging  # type: ignore

    CLIENT_LOGGING_SUPPORTED = True  # pragma: NO COVER
except ImportError:  # pragma: NO COVER
    CLIENT_LOGGING_SUPPORTED = False

_LOGGER = std_logging.getLogger(__name__)

import google.protobuf.field_mask_pb2 as field_mask_pb2  # type: ignore
import google.protobuf.timestamp_pb2 as timestamp_pb2  # type: ignore
from google.longrunning import operations_pb2  # type: ignore

from google.ads.admanager_v1.services.line_item_creative_association_service import (
    pagers,
)
from google.ads.admanager_v1.types import (
    line_item_creative_association_enums,
    line_item_creative_association_messages,
    line_item_creative_association_service,
    size,
)

from .transports.base import (
    DEFAULT_CLIENT_INFO,
    LineItemCreativeAssociationServiceTransport,
)
from .transports.rest import LineItemCreativeAssociationServiceRestTransport


class LineItemCreativeAssociationServiceClientMeta(type):
    """Metaclass for the LineItemCreativeAssociationService client.

    This provides class-level methods for building and retrieving
    support objects (e.g. transport) without polluting the client instance
    objects.
    """

    _transport_registry = OrderedDict()  # type: Dict[str, Type[LineItemCreativeAssociationServiceTransport]]
    _transport_registry["rest"] = LineItemCreativeAssociationServiceRestTransport

    def get_transport_class(
        cls,
        label: Optional[str] = None,
    ) -> Type[LineItemCreativeAssociationServiceTransport]:
        """Returns an appropriate transport class.

        Args:
            label: The name of the desired transport. If none is
                provided, then the first transport in the registry is used.

        Returns:
            The transport class to use.
        """
        # If a specific transport is requested, return that one.
        if label:
            return cls._transport_registry[label]

        # No transport is requested; return the default (that is, the first one
        # in the dictionary).
        return next(iter(cls._transport_registry.values()))


class LineItemCreativeAssociationServiceClient(
    metaclass=LineItemCreativeAssociationServiceClientMeta
):
    """Provides methods for handling ``LineItemCreativeAssociation``
    objects.
    """

    # Note: DEFAULT_ENDPOINT is deprecated. Use _DEFAULT_ENDPOINT_TEMPLATE instead.
    DEFAULT_ENDPOINT = "admanager.googleapis.com"
    DEFAULT_MTLS_ENDPOINT = get_default_mtls_endpoint(DEFAULT_ENDPOINT)

    _DEFAULT_ENDPOINT_TEMPLATE = "admanager.{UNIVERSE_DOMAIN}"
    _DEFAULT_UNIVERSE = "googleapis.com"

    @classmethod
    def from_service_account_info(cls, info: dict, *args, **kwargs):
        """Creates an instance of this client using the provided credentials
            info.

        Args:
            info (dict): The service account private key info.
            args: Additional arguments to pass to the constructor.
            kwargs: Additional arguments to pass to the constructor.

        Returns:
            LineItemCreativeAssociationServiceClient: The constructed client.
        """
        credentials = service_account.Credentials.from_service_account_info(info)
        kwargs["credentials"] = credentials
        return cls(*args, **kwargs)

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
            LineItemCreativeAssociationServiceClient: The constructed client.
        """
        credentials = service_account.Credentials.from_service_account_file(filename)
        kwargs["credentials"] = credentials
        return cls(*args, **kwargs)

    from_service_account_json = from_service_account_file

    @property
    def transport(self) -> LineItemCreativeAssociationServiceTransport:
        """Returns the transport used by the client instance.

        Returns:
            LineItemCreativeAssociationServiceTransport: The transport used by the client
                instance.
        """
        return self._transport

    @staticmethod
    def creative_path(
        network_code: str,
        creative: str,
    ) -> str:
        """Returns a fully-qualified creative string."""
        return "networks/{network_code}/creatives/{creative}".format(
            network_code=network_code,
            creative=creative,
        )

    @staticmethod
    def parse_creative_path(path: str) -> Dict[str, str]:
        """Parses a creative path into its component segments."""
        m = re.match(
            r"^networks/(?P<network_code>.+?)/creatives/(?P<creative>.+?)$", path
        )
        return m.groupdict() if m else {}

    @staticmethod
    def creative_set_path(
        network_code: str,
        creative_set: str,
    ) -> str:
        """Returns a fully-qualified creative_set string."""
        return "networks/{network_code}/creativeSets/{creative_set}".format(
            network_code=network_code,
            creative_set=creative_set,
        )

    @staticmethod
    def parse_creative_set_path(path: str) -> Dict[str, str]:
        """Parses a creative_set path into its component segments."""
        m = re.match(
            r"^networks/(?P<network_code>.+?)/creativeSets/(?P<creative_set>.+?)$", path
        )
        return m.groupdict() if m else {}

    @staticmethod
    def line_item_path(
        network_code: str,
        line_item: str,
    ) -> str:
        """Returns a fully-qualified line_item string."""
        return "networks/{network_code}/lineItems/{line_item}".format(
            network_code=network_code,
            line_item=line_item,
        )

    @staticmethod
    def parse_line_item_path(path: str) -> Dict[str, str]:
        """Parses a line_item path into its component segments."""
        m = re.match(
            r"^networks/(?P<network_code>.+?)/lineItems/(?P<line_item>.+?)$", path
        )
        return m.groupdict() if m else {}

    @staticmethod
    def line_item_creative_association_path(
        network_code: str,
        line_item: str,
        creative: str,
    ) -> str:
        """Returns a fully-qualified line_item_creative_association string."""
        return (
            "networks/{network_code}/lineItems/{line_item}/creatives/{creative}".format(
                network_code=network_code,
                line_item=line_item,
                creative=creative,
            )
        )

    @staticmethod
    def parse_line_item_creative_association_path(path: str) -> Dict[str, str]:
        """Parses a line_item_creative_association path into its component segments."""
        m = re.match(
            r"^networks/(?P<network_code>.+?)/lineItems/(?P<line_item>.+?)/creatives/(?P<creative>.+?)$",
            path,
        )
        return m.groupdict() if m else {}

    @staticmethod
    def common_billing_account_path(
        billing_account: str,
    ) -> str:
        """Returns a fully-qualified billing_account string."""
        return "billingAccounts/{billing_account}".format(
            billing_account=billing_account,
        )

    @staticmethod
    def parse_common_billing_account_path(path: str) -> Dict[str, str]:
        """Parse a billing_account path into its component segments."""
        m = re.match(r"^billingAccounts/(?P<billing_account>.+?)$", path)
        return m.groupdict() if m else {}

    @staticmethod
    def common_folder_path(
        folder: str,
    ) -> str:
        """Returns a fully-qualified folder string."""
        return "folders/{folder}".format(
            folder=folder,
        )

    @staticmethod
    def parse_common_folder_path(path: str) -> Dict[str, str]:
        """Parse a folder path into its component segments."""
        m = re.match(r"^folders/(?P<folder>.+?)$", path)
        return m.groupdict() if m else {}

    @staticmethod
    def common_organization_path(
        organization: str,
    ) -> str:
        """Returns a fully-qualified organization string."""
        return "organizations/{organization}".format(
            organization=organization,
        )

    @staticmethod
    def parse_common_organization_path(path: str) -> Dict[str, str]:
        """Parse a organization path into its component segments."""
        m = re.match(r"^organizations/(?P<organization>.+?)$", path)
        return m.groupdict() if m else {}

    @staticmethod
    def common_project_path(
        project: str,
    ) -> str:
        """Returns a fully-qualified project string."""
        return "projects/{project}".format(
            project=project,
        )

    @staticmethod
    def parse_common_project_path(path: str) -> Dict[str, str]:
        """Parse a project path into its component segments."""
        m = re.match(r"^projects/(?P<project>.+?)$", path)
        return m.groupdict() if m else {}

    @staticmethod
    def common_location_path(
        project: str,
        location: str,
    ) -> str:
        """Returns a fully-qualified location string."""
        return "projects/{project}/locations/{location}".format(
            project=project,
            location=location,
        )

    @staticmethod
    def parse_common_location_path(path: str) -> Dict[str, str]:
        """Parse a location path into its component segments."""
        m = re.match(r"^projects/(?P<project>.+?)/locations/(?P<location>.+?)$", path)
        return m.groupdict() if m else {}

    @classmethod
    def get_mtls_endpoint_and_cert_source(
        cls, client_options: Optional[client_options_lib.ClientOptions] = None
    ):
        """Deprecated. Return the API endpoint and client cert source for mutual TLS.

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

        warnings.warn(
            "get_mtls_endpoint_and_cert_source is deprecated. Use the api_endpoint property instead.",
            DeprecationWarning,
        )
        if client_options is None:
            client_options = client_options_lib.ClientOptions()
        use_client_cert = should_use_client_cert()
        use_mtls_endpoint = os.getenv("GOOGLE_API_USE_MTLS_ENDPOINT", "auto")
        if use_mtls_endpoint not in ("auto", "never", "always"):
            raise MutualTLSChannelError(
                "Environment variable `GOOGLE_API_USE_MTLS_ENDPOINT` must be `never`, `auto` or `always`"
            )

        # Figure out the client cert source to use.
        client_cert_source = None
        if use_client_cert:
            if client_options.client_cert_source:
                client_cert_source = client_options.client_cert_source
            elif mtls.has_default_client_cert_source():
                client_cert_source = mtls.default_client_cert_source()

        # Figure out which api endpoint to use.
        if client_options.api_endpoint is not None:
            api_endpoint = client_options.api_endpoint
        elif use_mtls_endpoint == "always" or (
            use_mtls_endpoint == "auto" and client_cert_source
        ):
            api_endpoint = cls.DEFAULT_MTLS_ENDPOINT  # type: ignore
        else:
            api_endpoint = cls.DEFAULT_ENDPOINT

        return api_endpoint, client_cert_source

    @staticmethod
    def _get_client_cert_source(provided_cert_source, use_cert_flag):
        """Return the client cert source to be used by the client.

        Args:
            provided_cert_source (bytes): The client certificate source provided.
            use_cert_flag (bool): A flag indicating whether to use the client certificate.

        Returns:
            bytes or None: The client cert source to be used by the client.
        """
        client_cert_source = None
        if use_cert_flag:
            if provided_cert_source:
                client_cert_source = provided_cert_source
            elif mtls.has_default_client_cert_source():
                client_cert_source = mtls.default_client_cert_source()
        return client_cert_source

    def _validate_universe_domain(self):
        """Validates client's and credentials' universe domains are consistent.

        Returns:
            bool: True iff the configured universe domain is valid.

        Raises:
            ValueError: If the configured universe domain is not valid.
        """

        # NOTE (b/349488459): universe validation is disabled until further notice.
        return True

    def _add_cred_info_for_auth_errors(
        self, error: core_exceptions.GoogleAPICallError
    ) -> None:
        """Adds credential info string to error details for 401/403/404 errors.

        Args:
            error (google.api_core.exceptions.GoogleAPICallError): The error to add the cred info.
        """
        if error.code not in [
            HTTPStatus.UNAUTHORIZED,
            HTTPStatus.FORBIDDEN,
            HTTPStatus.NOT_FOUND,
        ]:
            return

        cred = self._transport._credentials

        # get_cred_info is only available in google-auth>=2.35.0
        if not hasattr(cred, "get_cred_info"):
            return

        # ignore the type check since pypy test fails when get_cred_info
        # is not available
        cred_info = cred.get_cred_info()  # type: ignore
        if cred_info and hasattr(error._details, "append"):
            error._details.append(json.dumps(cred_info))

    @property
    def api_endpoint(self) -> str:
        """Return the API endpoint used by the client instance.

        Returns:
            str: The API endpoint used by the client instance.
        """
        return self._api_endpoint

    @property
    def universe_domain(self) -> str:
        """Return the universe domain used by the client instance.

        Returns:
            str: The universe domain used by the client instance.
        """
        return self._universe_domain

    def __init__(
        self,
        *,
        credentials: Optional[ga_credentials.Credentials] = None,
        transport: Optional[
            Union[
                str,
                LineItemCreativeAssociationServiceTransport,
                Callable[..., LineItemCreativeAssociationServiceTransport],
            ]
        ] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
    ) -> None:
        """Instantiates the line item creative association service client.

        Args:
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            transport (Optional[Union[str,LineItemCreativeAssociationServiceTransport,Callable[..., LineItemCreativeAssociationServiceTransport]]]):
                The transport to use, or a Callable that constructs and returns a new transport.
                If a Callable is given, it will be called with the same set of initialization
                arguments as used in the LineItemCreativeAssociationServiceTransport constructor.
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
                default "googleapis.com" universe. Note that the ``api_endpoint``
                property still takes precedence; and ``universe_domain`` is
                currently not supported for mTLS.

            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you're developing
                your own client library.

        Raises:
            google.auth.exceptions.MutualTLSChannelError: If mutual TLS transport
                creation failed for any reason.
        """
        self._client_options = client_options
        if isinstance(self._client_options, dict):
            self._client_options = client_options_lib.from_dict(self._client_options)
        if self._client_options is None:
            self._client_options = client_options_lib.ClientOptions()
        self._client_options = cast(
            client_options_lib.ClientOptions, self._client_options
        )

        universe_domain_opt = getattr(self._client_options, "universe_domain", None)

        self._use_client_cert, self._use_mtls_endpoint, self._universe_domain_env = (
            read_environment_variables()
        )
        self._client_cert_source = (
            LineItemCreativeAssociationServiceClient._get_client_cert_source(
                self._client_options.client_cert_source, self._use_client_cert
            )
        )
        self._universe_domain = get_universe_domain(
            universe_domain_opt,
            self._universe_domain_env,
            default_universe=LineItemCreativeAssociationServiceClient._DEFAULT_UNIVERSE,
        )
        self._api_endpoint: str = ""  # updated below, depending on `transport`

        # Initialize the universe domain validation.
        self._is_universe_domain_valid = False

        if CLIENT_LOGGING_SUPPORTED:  # pragma: NO COVER
            # Setup logging.
            client_logging.initialize_logging()

        api_key_value = getattr(self._client_options, "api_key", None)
        if api_key_value and credentials:
            raise ValueError(
                "client_options.api_key and credentials are mutually exclusive"
            )

        # Save or instantiate the transport.
        # Ordinarily, we provide the transport, but allowing a custom transport
        # instance provides an extensibility point for unusual situations.
        transport_provided = isinstance(
            transport, LineItemCreativeAssociationServiceTransport
        )
        if transport_provided:
            # transport is a LineItemCreativeAssociationServiceTransport instance.
            if credentials or self._client_options.credentials_file or api_key_value:
                raise ValueError(
                    "When providing a transport instance, "
                    "provide its credentials directly."
                )
            if self._client_options.scopes:
                raise ValueError(
                    "When providing a transport instance, provide its scopes directly."
                )
            self._transport = cast(
                LineItemCreativeAssociationServiceTransport, transport
            )
            self._api_endpoint = self._transport.host

        self._api_endpoint = self._api_endpoint or get_api_endpoint(
            api_override=self._client_options.api_endpoint,
            universe_domain=self._universe_domain,
            default_universe=LineItemCreativeAssociationServiceClient._DEFAULT_UNIVERSE,
            default_mtls_endpoint=LineItemCreativeAssociationServiceClient.DEFAULT_MTLS_ENDPOINT,
            default_endpoint_template=LineItemCreativeAssociationServiceClient._DEFAULT_ENDPOINT_TEMPLATE,
            use_mtls=self._use_mtls_endpoint == "always"
            or (self._use_mtls_endpoint == "auto" and self._client_cert_source),
        )

        if not transport_provided:
            import google.auth._default  # type: ignore

            if api_key_value and hasattr(
                google.auth._default, "get_api_key_credentials"
            ):
                credentials = google.auth._default.get_api_key_credentials(
                    api_key_value
                )

            transport_init: Union[
                Type[LineItemCreativeAssociationServiceTransport],
                Callable[..., LineItemCreativeAssociationServiceTransport],
            ] = (
                LineItemCreativeAssociationServiceClient.get_transport_class(transport)
                if isinstance(transport, str) or transport is None
                else cast(
                    Callable[..., LineItemCreativeAssociationServiceTransport],
                    transport,
                )
            )
            # When OpenTelemetry tracing is enabled, pass client_options to the transport
            # so it can wire tracing interceptors and method spans.
            client_options = None
            if (
                _observability is not None
                and _observability.is_otel_capabilities_enabled(self._client_options)
            ):
                # NOTE: Coverage tool ignores this line in environments running
                # legacy google-api-core (< 2.36.0) where OpenTelemetry is unavailable.
                # Lifecycle: Can be lifted once lowest constraints require google-api-core >= 2.36.0.
                client_options = self._client_options  # pragma: NO COVER

            # initialize with the provided callable or the passed in class
            transport_kwargs = {
                "credentials": credentials,
                "credentials_file": self._client_options.credentials_file,
                "host": self._api_endpoint,
                "scopes": self._client_options.scopes,
                "client_cert_source_for_mtls": self._client_cert_source,
                "quota_project_id": self._client_options.quota_project_id,
                "client_info": client_info,
                "always_use_jwt_access": True,
                "api_audience": self._client_options.api_audience,
                **(
                    {"client_options": client_options}
                    if client_options is not None
                    else {}
                ),
            }
            self._transport = transport_init(**transport_kwargs)

        if "async" not in str(self._transport):
            if CLIENT_LOGGING_SUPPORTED and _LOGGER.isEnabledFor(
                std_logging.DEBUG
            ):  # pragma: NO COVER
                _LOGGER.debug(
                    "Created client `google.ads.admanager_v1.LineItemCreativeAssociationServiceClient`.",
                    extra={
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "universeDomain": getattr(
                            self._transport._credentials, "universe_domain", ""
                        ),
                        "credentialsType": f"{type(self._transport._credentials).__module__}.{type(self._transport._credentials).__qualname__}",
                        "credentialsInfo": getattr(
                            self.transport._credentials, "get_cred_info", lambda: None
                        )(),
                    }
                    if hasattr(self._transport, "_credentials")
                    else {
                        "serviceName": "google.ads.admanager.v1.LineItemCreativeAssociationService",
                        "credentialsType": None,
                    },
                )

    def get_line_item_creative_association(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.GetLineItemCreativeAssociationRequest,
                dict,
            ]
        ] = None,
        *,
        name: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
        r"""Retrieves a ``LineItemCreativeAssociation`` object.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_get_line_item_creative_association():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.GetLineItemCreativeAssociationRequest(
                    name="name_value",
                )

                # Make the request
                response = client.get_line_item_creative_association(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.GetLineItemCreativeAssociationRequest, dict]):
                The request object. Request object for ``GetLineItemCreativeAssociation``
                method.
            name (str):
                Required. The resource name of the
                LineItemCreativeAssociation. Format:
                ``networks/{network_code}/lineItems/{line_item_id}/creatives/{creative_id}``

                This corresponds to the ``name`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.LineItemCreativeAssociation:
                A LineItemCreativeAssociation associates a
                   [Creative][google.ads.admanager.v1.Creative] or
                   [CreativeSet][google.ads.admanager.v1.CreativeSet]
                   with a [LineItem][google.ads.admanager.v1.LineItem]
                   so that the creative can be served in ad units
                   targeted by the line item.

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
            request,
            line_item_creative_association_service.GetLineItemCreativeAssociationRequest,
        ):
            request = line_item_creative_association_service.GetLineItemCreativeAssociationRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if name is not None:
                request.name = name

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.get_line_item_creative_association
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("name", request.name),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def list_line_item_creative_associations(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.ListLineItemCreativeAssociationsRequest,
                dict,
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> pagers.ListLineItemCreativeAssociationsPager:
        r"""Lists ``LineItemCreativeAssociation`` objects.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_list_line_item_creative_associations():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.ListLineItemCreativeAssociationsRequest(
                    parent="parent_value",
                )

                # Make the request
                page_result = client.list_line_item_creative_associations(request=request)

                # Handle the response
                for response in page_result:
                    print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.ListLineItemCreativeAssociationsRequest, dict]):
                The request object. Request object for ``ListLineItemCreativeAssociations``
                method.
            parent (str):
                Required. The parent, which owns this collection of
                LineItemCreativeAssociations. This request supports
                using the "-" character as a wildcard for resources that
                span across multiple LineItem parents. Format:
                ``networks/{network_code}/lineItems/{line_item_id}``
                Format: ``networks/{network_code}/lineItems/-``

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.services.line_item_creative_association_service.pagers.ListLineItemCreativeAssociationsPager:
                Response object for ListLineItemCreativeAssociationsRequest containing
                   matching LineItemCreativeAssociation objects.

                Iterating over this object will yield results and
                resolve additional pages automatically.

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
            request,
            line_item_creative_association_service.ListLineItemCreativeAssociationsRequest,
        ):
            request = line_item_creative_association_service.ListLineItemCreativeAssociationsRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if parent is not None:
                request.parent = parent

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.list_line_item_creative_associations
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # This method is paged; wrap the response in a pager, which provides
        # an `__iter__` convenience method.
        response = pagers.ListLineItemCreativeAssociationsPager(
            method=rpc,
            request=request,
            response=response,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def create_line_item_creative_association(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.CreateLineItemCreativeAssociationRequest,
                dict,
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        line_item_creative_association: Optional[
            line_item_creative_association_messages.LineItemCreativeAssociation
        ] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
        r"""Creates a ``LineItemCreativeAssociation`` object.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_create_line_item_creative_association():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.CreateLineItemCreativeAssociationRequest(
                    parent="parent_value",
                )

                # Make the request
                response = client.create_line_item_creative_association(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.CreateLineItemCreativeAssociationRequest, dict]):
                The request object. Request object for ``CreateLineItemCreativeAssociation``
                method.
            parent (str):
                Required. The parent resource where this
                ``LineItemCreativeAssociation`` will be created. Format:
                ``networks/{network_code}/lineItems/{line_item_id}``

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            line_item_creative_association (google.ads.admanager_v1.types.LineItemCreativeAssociation):
                Required. The ``LineItemCreativeAssociation`` to create.
                This corresponds to the ``line_item_creative_association`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.LineItemCreativeAssociation:
                A LineItemCreativeAssociation associates a
                   [Creative][google.ads.admanager.v1.Creative] or
                   [CreativeSet][google.ads.admanager.v1.CreativeSet]
                   with a [LineItem][google.ads.admanager.v1.LineItem]
                   so that the creative can be served in ad units
                   targeted by the line item.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent, line_item_creative_association]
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
            request,
            line_item_creative_association_service.CreateLineItemCreativeAssociationRequest,
        ):
            request = line_item_creative_association_service.CreateLineItemCreativeAssociationRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if parent is not None:
                request.parent = parent
            if line_item_creative_association is not None:
                request.line_item_creative_association = line_item_creative_association

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.create_line_item_creative_association
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def batch_create_line_item_creative_associations(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest,
                dict,
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        requests: Optional[
            MutableSequence[
                line_item_creative_association_service.CreateLineItemCreativeAssociationRequest
            ]
        ] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsResponse:
        r"""Creates ``LineItemCreativeAssociation`` objects.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_batch_create_line_item_creative_associations():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                requests = admanager_v1.CreateLineItemCreativeAssociationRequest()
                requests.parent = "parent_value"

                request = admanager_v1.BatchCreateLineItemCreativeAssociationsRequest(
                    parent="parent_value",
                    requests=requests,
                )

                # Make the request
                response = client.batch_create_line_item_creative_associations(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.BatchCreateLineItemCreativeAssociationsRequest, dict]):
                The request object. Request object for
                ``BatchCreateLineItemCreativeAssociations`` method.
            parent (str):
                Required. The parent resource where
                ``LineItemCreativeAssociations`` will be created. This
                request supports using the "-" character as a wildcard
                for resources that span across multiple LineItem
                parents. Format:
                ``networks/{network_code}/lineItems/{line_item_id}``
                Format: ``networks/{network_code}/lineItems/-``

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            requests (MutableSequence[google.ads.admanager_v1.types.CreateLineItemCreativeAssociationRequest]):
                Required. The ``LineItemCreativeAssociation`` objects to
                create. A maximum of 100 objects can be created in a
                batch.

                This corresponds to the ``requests`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.BatchCreateLineItemCreativeAssociationsResponse:
                Response object for
                BatchCreateLineItemCreativeAssociations method.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent, requests]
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
            request,
            line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest,
        ):
            request = line_item_creative_association_service.BatchCreateLineItemCreativeAssociationsRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if parent is not None:
                request.parent = parent
            if requests is not None:
                request.requests = requests

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.batch_create_line_item_creative_associations
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def update_line_item_creative_association(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest,
                dict,
            ]
        ] = None,
        *,
        line_item_creative_association: Optional[
            line_item_creative_association_messages.LineItemCreativeAssociation
        ] = None,
        update_mask: Optional[field_mask_pb2.FieldMask] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_messages.LineItemCreativeAssociation:
        r"""Updates a ``LineItemCreativeAssociation`` object.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_update_line_item_creative_association():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.UpdateLineItemCreativeAssociationRequest(
                )

                # Make the request
                response = client.update_line_item_creative_association(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.UpdateLineItemCreativeAssociationRequest, dict]):
                The request object. Request object for ``UpdateLineItemCreativeAssociation``
                method.
            line_item_creative_association (google.ads.admanager_v1.types.LineItemCreativeAssociation):
                Required. The ``LineItemCreativeAssociation`` to update.
                Format:
                ``networks/{network_code}/lineItems/{line_item_id}/creatives/{creative_id}``

                This corresponds to the ``line_item_creative_association`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            update_mask (google.protobuf.field_mask_pb2.FieldMask):
                Optional. The list of fields to
                update.

                This corresponds to the ``update_mask`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.LineItemCreativeAssociation:
                A LineItemCreativeAssociation associates a
                   [Creative][google.ads.admanager.v1.Creative] or
                   [CreativeSet][google.ads.admanager.v1.CreativeSet]
                   with a [LineItem][google.ads.admanager.v1.LineItem]
                   so that the creative can be served in ad units
                   targeted by the line item.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [line_item_creative_association, update_mask]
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
            request,
            line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest,
        ):
            request = line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if line_item_creative_association is not None:
                request.line_item_creative_association = line_item_creative_association
            if update_mask is not None:
                request.update_mask = update_mask

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.update_line_item_creative_association
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata(
                (
                    (
                        "line_item_creative_association.name",
                        request.line_item_creative_association.name,
                    ),
                )
            ),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def batch_update_line_item_creative_associations(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest,
                dict,
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        requests: Optional[
            MutableSequence[
                line_item_creative_association_service.UpdateLineItemCreativeAssociationRequest
            ]
        ] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsResponse:
        r"""Batch updates ``LineItemCreativeAssociation`` objects.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_batch_update_line_item_creative_associations():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.BatchUpdateLineItemCreativeAssociationsRequest(
                    parent="parent_value",
                )

                # Make the request
                response = client.batch_update_line_item_creative_associations(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.BatchUpdateLineItemCreativeAssociationsRequest, dict]):
                The request object. Request object for
                ``BatchUpdateLineItemCreativeAssociations`` method.
            parent (str):
                Required. The parent resource where
                ``LineItemCreativeAssociations`` will be updated. This
                request supports using the "-" character as a wildcard
                for resources that span across multiple LineItem
                parents. Format:
                ``networks/{network_code}/lineItems/{line_item_id}``
                Format: ``networks/{network_code}/lineItems/-``

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            requests (MutableSequence[google.ads.admanager_v1.types.UpdateLineItemCreativeAssociationRequest]):
                Required. The ``LineItemCreativeAssociation`` objects to
                update. A maximum of 100 objects can be updated in a
                batch.

                This corresponds to the ``requests`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.BatchUpdateLineItemCreativeAssociationsResponse:
                Response object for
                BatchUpdateLineItemCreativeAssociations method.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent, requests]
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
            request,
            line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest,
        ):
            request = line_item_creative_association_service.BatchUpdateLineItemCreativeAssociationsRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if parent is not None:
                request.parent = parent
            if requests is not None:
                request.requests = requests

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.batch_update_line_item_creative_associations
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def batch_activate_line_item_creative_associations(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest,
                dict,
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        names: Optional[MutableSequence[str]] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsResponse:
        r"""Activate a list of ``LineItemCreativeAssociation`` objects.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_batch_activate_line_item_creative_associations():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.BatchActivateLineItemCreativeAssociationsRequest(
                    parent="parent_value",
                    names=['names_value1', 'names_value2'],
                )

                # Make the request
                response = client.batch_activate_line_item_creative_associations(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.BatchActivateLineItemCreativeAssociationsRequest, dict]):
                The request object. Request message for
                ``BatchActivateLineItemCreativeAssociations`` method.
            parent (str):
                Required. The parent resource where
                ``LineItemCreativeAssociations`` will be activated. This
                request supports using the "-" character as a wildcard
                for resources that span across multiple LineItem
                parents. Format:
                ``networks/{network_code}/lineItems/{line_item_id}``
                Format: ``networks/{network_code}/lineItems/-``

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            names (MutableSequence[str]):
                Required. The names of the
                ``LineItemCreativeAssociation`` objects to activate. A
                maximum of 1000 objects can be activated in a batch.
                Format:
                ``networks/{network_code}/lineItems/{line_item_id}/creatives/{creative_id}``

                This corresponds to the ``names`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.BatchActivateLineItemCreativeAssociationsResponse:
                Response object for
                BatchActivateLineItemCreativeAssociations method.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent, names]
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
            request,
            line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest,
        ):
            request = line_item_creative_association_service.BatchActivateLineItemCreativeAssociationsRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if parent is not None:
                request.parent = parent
            if names is not None:
                request.names = names

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.batch_activate_line_item_creative_associations
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def batch_deactivate_line_item_creative_associations(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest,
                dict,
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        names: Optional[MutableSequence[str]] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsResponse:
        r"""Deactivates a list of ``LineItemCreativeAssociation`` objects.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_batch_deactivate_line_item_creative_associations():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.BatchDeactivateLineItemCreativeAssociationsRequest(
                    parent="parent_value",
                    names=['names_value1', 'names_value2'],
                )

                # Make the request
                response = client.batch_deactivate_line_item_creative_associations(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.BatchDeactivateLineItemCreativeAssociationsRequest, dict]):
                The request object. Request message for
                ``BatchDeactivateLineItemCreativeAssociations`` method.
            parent (str):
                Required. The parent resource where
                ``LineItemCreativeAssociations`` will be deactivated.
                This request supports using the "-" character as a
                wildcard for resources that span across multiple
                LineItem parents. Format:
                ``networks/{network_code}/lineItems/{line_item_id}``
                Format: ``networks/{network_code}/lineItems/-``

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            names (MutableSequence[str]):
                Required. The names of the
                ``LineItemCreativeAssociation`` objects to deactivate. A
                maximum of 1000 objects can be deactivated in a batch.
                Format:
                ``networks/{network_code}/lineItems/{line_item_id}/creatives/{creative_id}``

                This corresponds to the ``names`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.BatchDeactivateLineItemCreativeAssociationsResponse:
                Response object for
                BatchDeactivateLineItemCreativeAssociations method.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent, names]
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
            request,
            line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest,
        ):
            request = line_item_creative_association_service.BatchDeactivateLineItemCreativeAssociationsRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if parent is not None:
                request.parent = parent
            if names is not None:
                request.names = names

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.batch_deactivate_line_item_creative_associations
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def batch_delete_line_item_creative_associations(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest,
                dict,
            ]
        ] = None,
        *,
        parent: Optional[str] = None,
        names: Optional[MutableSequence[str]] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> None:
        r"""Deletes a list of ``LineItemCreativeAssociation`` objects.

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_batch_delete_line_item_creative_associations():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.BatchDeleteLineItemCreativeAssociationsRequest(
                    parent="parent_value",
                    names=['names_value1', 'names_value2'],
                )

                # Make the request
                client.batch_delete_line_item_creative_associations(request=request)

        Args:
            request (Union[google.ads.admanager_v1.types.BatchDeleteLineItemCreativeAssociationsRequest, dict]):
                The request object. Request message for
                ``BatchDeleteLineItemCreativeAssociations`` method.
            parent (str):
                Required. The parent resource where
                ``LineItemCreativeAssociations`` will be deleted. This
                request supports using the "-" character as a wildcard
                for resources that span across multiple LineItem
                parents. Format:
                ``networks/{network_code}/lineItems/{line_item_id}``
                Format: ``networks/{network_code}/lineItems/-``

                This corresponds to the ``parent`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            names (MutableSequence[str]):
                Required. The names of the
                ``LineItemCreativeAssociation`` objects to delete. A
                maximum of 1000 objects can be deleted in a batch.
                Format:
                ``networks/{network_code}/lineItems/{line_item_id}/creatives/{creative_id}``

                This corresponds to the ``names`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [parent, names]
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
            request,
            line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest,
        ):
            request = line_item_creative_association_service.BatchDeleteLineItemCreativeAssociationsRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if parent is not None:
                request.parent = parent
            if names is not None:
                request.names = names

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.batch_delete_line_item_creative_associations
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("parent", request.parent),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

    def preview_line_item_creative_association(
        self,
        request: Optional[
            Union[
                line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest,
                dict,
            ]
        ] = None,
        *,
        name: Optional[str] = None,
        site_url: Optional[str] = None,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> line_item_creative_association_service.PreviewLineItemCreativeAssociationResponse:
        r"""Fetch previews for the
        [LineItemCreativeAssociation][google.ads.admanager.v1.LineItemCreativeAssociation].

        .. code-block:: python

            # This snippet has been automatically generated and should be regarded as a
            # code template only.
            # It will require modifications to work:
            # - It may require correct/in-range values for request initialization.
            # - It may require specifying regional endpoints when creating the service
            #   client as shown in:
            #   https://googleapis.dev/python/google-api-core/latest/client_options.html
            from google.ads import admanager_v1

            def sample_preview_line_item_creative_association():
                # Create a client
                client = admanager_v1.LineItemCreativeAssociationServiceClient()

                # Initialize request argument(s)
                request = admanager_v1.PreviewLineItemCreativeAssociationRequest(
                    name="name_value",
                    site_url="site_url_value",
                )

                # Make the request
                response = client.preview_line_item_creative_association(request=request)

                # Handle the response
                print(response)

        Args:
            request (Union[google.ads.admanager_v1.types.PreviewLineItemCreativeAssociationRequest, dict]):
                The request object. Request message for
                ``PreviewLineItemCreativeAssociation`` method.
            name (str):
                Required. The name of the
                ``LineItemCreativeAssociation`` object to preview.
                Format:
                ``networks/{network_code}/lineItems/{line_item_id}/creatives/{creative_id}``

                This corresponds to the ``name`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            site_url (str):
                Required. The URL of the site that
                the creative should be previewed in

                This corresponds to the ``site_url`` field
                on the ``request`` instance; if ``request`` is provided, this
                should not be set.
            retry (google.api_core.retry.Retry): Designation of what errors, if any,
                should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.

        Returns:
            google.ads.admanager_v1.types.PreviewLineItemCreativeAssociationResponse:
                Response object for PreviewLineItemCreativeAssociation
                method.

        """
        # Create or coerce a protobuf request object.
        # - Quick check: If we got a request object, we should *not* have
        #   gotten any keyword arguments that map to the request.
        flattened_params = [name, site_url]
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
            request,
            line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest,
        ):
            request = line_item_creative_association_service.PreviewLineItemCreativeAssociationRequest(
                request
            )
            # If we have keyword arguments corresponding to fields on the
            # request, apply these.
            if name is not None:
                request.name = name
            if site_url is not None:
                request.site_url = site_url

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[
            self._transport.preview_line_item_creative_association
        ]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("name", request.name),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        response = rpc(
            request,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )

        # Done; return the response.
        return response

    def __enter__(self) -> "LineItemCreativeAssociationServiceClient":
        return self

    def __exit__(self, type, value, traceback):
        """Releases underlying transport's resources.

        .. warning::
            ONLY use as a context manager if the transport is NOT shared
            with other clients! Exiting the with block will CLOSE the transport
            and may cause errors in other clients!
        """
        self.transport.close()

    def get_operation(
        self,
        request: Optional[Union[operations_pb2.GetOperationRequest, dict]] = None,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> operations_pb2.Operation:
        r"""Gets the latest state of a long-running operation.

        Args:
            request (:class:`~.operations_pb2.GetOperationRequest`):
                The request object. Request message for
                `GetOperation` method.
            retry (google.api_core.retry.Retry): Designation of what errors,
                    if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        Returns:
            ~.operations_pb2.Operation:
                An ``Operation`` object.
        """
        # Create or coerce a protobuf request object.
        # The request isn't a proto-plus wrapped type,
        # so it must be constructed via keyword expansion.
        if request is None:
            request_pb = operations_pb2.GetOperationRequest()
        elif isinstance(request, dict):
            request_pb = operations_pb2.GetOperationRequest(**request)
        else:
            request_pb = request

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[self._transport.get_operation]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("name", request_pb.name),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        try:
            # Send the request.
            response = rpc(
                request_pb,
                retry=retry,
                timeout=timeout,
                metadata=metadata,
            )

            # Done; return the response.
            return response
        except core_exceptions.GoogleAPICallError as e:
            self._add_cred_info_for_auth_errors(e)
            raise e

    def cancel_operation(
        self,
        request: Optional[Union[operations_pb2.CancelOperationRequest, dict]] = None,
        *,
        retry: OptionalRetry = gapic_v1.method.DEFAULT,
        timeout: Union[float, object] = gapic_v1.method.DEFAULT,
        metadata: Sequence[Tuple[str, Union[str, bytes]]] = (),
    ) -> None:
        r"""Starts asynchronous cancellation on a long-running operation.

        The server makes a best effort to cancel the operation, but success
        is not guaranteed.  If the server doesn't support this method, it returns
        `google.rpc.Code.UNIMPLEMENTED`.

        Args:
            request (:class:`~.operations_pb2.CancelOperationRequest`):
                The request object. Request message for
                `CancelOperation` method.
            retry (google.api_core.retry.Retry): Designation of what errors,
                    if any, should be retried.
            timeout (float): The timeout for this request.
            metadata (Sequence[Tuple[str, Union[str, bytes]]]): Key/value pairs which should be
                sent along with the request as metadata. Normally, each value must be of type `str`,
                but for metadata keys ending with the suffix `-bin`, the corresponding values must
                be of type `bytes`.
        Returns:
            None
        """
        # Create or coerce a protobuf request object.
        # The request isn't a proto-plus wrapped type,
        # so it must be constructed via keyword expansion.
        if request is None:
            request_pb = operations_pb2.CancelOperationRequest()
        elif isinstance(request, dict):
            request_pb = operations_pb2.CancelOperationRequest(**request)
        else:
            request_pb = request

        # Wrap the RPC method; this adds retry and timeout information,
        # and friendly error handling.
        rpc = self._transport._wrapped_methods[self._transport.cancel_operation]

        # Certain fields should be provided within the metadata header;
        # add these here.
        metadata = tuple(metadata) + (
            gapic_v1.routing_header.to_grpc_metadata((("name", request_pb.name),)),
        )

        # Validate the universe domain.
        self._validate_universe_domain()

        # Send the request.
        rpc(
            request_pb,
            retry=retry,
            timeout=timeout,
            metadata=metadata,
        )


DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__

__all__ = ("LineItemCreativeAssociationServiceClient",)
