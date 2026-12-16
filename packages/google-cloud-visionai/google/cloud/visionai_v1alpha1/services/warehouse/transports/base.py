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
import abc
from typing import Awaitable, Callable, Dict, Optional, Sequence, Union

from google.cloud.visionai_v1alpha1 import gapic_version as package_version
from google.cloud.visionai_v1alpha1._compat import (
    ASYNC_WRAP_METHOD_SUPPORTS_KIND as _ASYNC_WRAP_METHOD_SUPPORTS_KIND,
)
from google.cloud.visionai_v1alpha1._compat import (
    SUPPORTS_DEFAULT_HOST as _SUPPORTS_DEFAULT_HOST,
)
from google.cloud.visionai_v1alpha1._compat import (
    WRAP_METHOD_SUPPORTS_TRACING as _WRAP_METHOD_SUPPORTS_TRACING,
)

_ASYNC_WRAP_METHOD_SUPPORTS_TRACING = _WRAP_METHOD_SUPPORTS_TRACING
_WRAP_METHOD_SUPPORTS_KIND = _WRAP_METHOD_SUPPORTS_TRACING

import google.api_core
import google.auth  # type: ignore
import google.protobuf
import google.protobuf.empty_pb2 as empty_pb2  # type: ignore
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as core_exceptions
from google.api_core import gapic_v1, operations_v1
from google.api_core import retry as retries
from google.auth import credentials as ga_credentials  # type: ignore
from google.cloud.location import locations_pb2  # type: ignore
from google.iam.v1 import (
    iam_policy_pb2,  # type: ignore
    policy_pb2,  # type: ignore
)
from google.longrunning import operations_pb2  # type: ignore
from google.oauth2 import service_account  # type: ignore

from google.cloud.visionai_v1alpha1.types import warehouse

DEFAULT_CLIENT_INFO = gapic_v1.client_info.ClientInfo(
    gapic_version=package_version.__version__
)
DEFAULT_CLIENT_INFO.protobuf_runtime_version = google.protobuf.__version__


class WarehouseTransport(abc.ABC):
    """Abstract transport class for Warehouse."""

    AUTH_SCOPES = ("https://www.googleapis.com/auth/cloud-platform",)

    DEFAULT_HOST: str = "visionai.googleapis.com"

    def __init__(
        self,
        *,
        host: str = DEFAULT_HOST,
        credentials: Optional[ga_credentials.Credentials] = None,
        credentials_file: Optional[str] = None,
        scopes: Optional[Sequence[str]] = None,
        quota_project_id: Optional[str] = None,
        client_info: gapic_v1.client_info.ClientInfo = DEFAULT_CLIENT_INFO,
        always_use_jwt_access: Optional[bool] = False,
        api_audience: Optional[str] = None,
        client_options: Optional[Union[client_options_lib.ClientOptions, dict]] = None,
        **kwargs,
    ) -> None:
        """Instantiate the transport.

        Args:
            host (Optional[str]):
                 The hostname to connect to (default: 'visionai.googleapis.com').
            credentials (Optional[google.auth.credentials.Credentials]): The
                authorization credentials to attach to requests. These
                credentials identify the application to the service; if none
                are specified, the client will attempt to ascertain the
                credentials from the environment.
            credentials_file (Optional[str]): Deprecated. A file with credentials that can
                be loaded with :func:`google.auth.load_credentials_from_file`.
                This argument is mutually exclusive with credentials. This argument will be
                removed in the next major version of this library.
            scopes (Optional[Sequence[str]]): A list of scopes.
            quota_project_id (Optional[str]): An optional project to use for billing
                and quota.
            client_info (google.api_core.gapic_v1.client_info.ClientInfo):
                The client info used to send a user-agent string along with
                API requests. If ``None``, then default info will be used.
                Generally, you only need to set this if you're developing
                your own client library.
            always_use_jwt_access (Optional[bool]): Whether self signed JWT should
                be used for service account credentials.
            api_audience (Optional[str]): The intended audience for the API calls
                to the service that will be set when using certain 3rd party
                authentication flows. Audience is typically a resource identifier.
                If not set, the host value will be used as a default.
            client_options (Optional[Union[google.api_core.client_options.ClientOptions, dict]]):
                Custom options for the client, containing options such as
                custom OpenTelemetry tracer providers.
        """

        # Save the scopes.
        self._scopes = scopes
        if not hasattr(self, "_ignore_credentials"):
            self._ignore_credentials: bool = False
        if not hasattr(self, "_user_provided_channel"):
            self._user_provided_channel: bool = False

        # If no credentials are provided, then determine the appropriate
        # defaults.
        if credentials and credentials_file:
            raise core_exceptions.DuplicateCredentialArgs(
                "'credentials_file' and 'credentials' are mutually exclusive"
            )

        if credentials_file is not None:
            credentials, _ = google.auth.load_credentials_from_file(
                credentials_file,
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
        elif credentials is None and not self._ignore_credentials:
            credentials, _ = google.auth.default(
                scopes=scopes,
                quota_project_id=quota_project_id,
                default_scopes=self.AUTH_SCOPES,
            )
            # Don't apply audience if the credentials file passed from user.
            if hasattr(credentials, "with_gdch_audience"):
                credentials = credentials.with_gdch_audience(
                    api_audience if api_audience else host
                )

        # If the credentials are service account credentials, then always try to use self signed JWT.
        if (
            always_use_jwt_access
            and isinstance(credentials, service_account.Credentials)
            and hasattr(service_account.Credentials, "with_always_use_jwt_access")
        ):
            credentials = credentials.with_always_use_jwt_access(True)

        # Save the credentials.
        self._credentials = credentials

        # Save the hostname. Default to port 443 (HTTPS) if none is specified.
        if ":" not in host:
            host += ":443"
        self._host = host

        self._client_options = client_options
        # If a pre-constructed gRPC channel was provided to the subclass before
        # super().__init__, self._host is not used to create the channel and
        # cannot be trusted as the default span endpoint.
        self._default_host: Optional[str] = (
            None if self._user_provided_channel else self._host
        )
        self._wrapped_methods: Dict[Callable, Callable] = {}

    @property
    def host(self):
        return self._host

    def _wrap_method(self, func, *args, **kwargs):
        """Wrap an RPC method with common client-level features.

        Applies retry, timeout, metadata, and tracing wrappers to the
        underlying RPC method callable. If the runtime `google-api-core`
        version supports tracing, transport attributes (`client_options` and
        `kind`) are injected. Otherwise, tracing-specific arguments are
        stripped for backward compatibility with older `google-api-core`
        versions.
        """
        if _WRAP_METHOD_SUPPORTS_TRACING:
            kwargs["client_options"] = self._client_options
            if _SUPPORTS_DEFAULT_HOST:
                kwargs["default_host"] = self._default_host
            try:
                kind = self.kind
            except NotImplementedError:
                kind = None
            if kind:
                kwargs["kind"] = kind
            return gapic_v1.method.wrap_method(func, *args, **kwargs)
        # Fallback for older runtime versions of google-api-core:
        # - Era 1 (< 2.29.0): Neither tracing args nor `kind` are supported.
        # - Era 2 (>= 2.29.0, < 2.36.0): `kind` is supported (prevents REST from
        #   falling back to gRPC wrapping), but tracing args are not.
        # (These fallbacks can be removed once google-api-core < 2.36.0 is no longer supported.)
        for k in ["client_options", "method_name", "is_streaming", "default_host"]:
            kwargs.pop(k, None)

        try:
            kind = self.kind
        except NotImplementedError:
            kind = None

        if _WRAP_METHOD_SUPPORTS_KIND and kind:
            kwargs["kind"] = kind
        else:
            kwargs.pop("kind", None)

        return gapic_v1.method.wrap_method(func, *args, **kwargs)

    def _wrap_async_method(self, func, *args, **kwargs):
        """Wrap an async RPC method with common client-level features.

        Applies asynchronous retry, timeout, metadata, and tracing wrappers
        to the underlying RPC method callable. If the runtime `google-api-core`
        version supports tracing, transport attributes (`client_options` and
        `kind`) are injected. Otherwise, tracing-specific arguments are
        stripped for backward compatibility with older `google-api-core`
        versions.
        """
        if _ASYNC_WRAP_METHOD_SUPPORTS_TRACING:
            kwargs["client_options"] = self._client_options
            if _SUPPORTS_DEFAULT_HOST:
                kwargs["default_host"] = self._default_host
            try:
                kind = self.kind
            except NotImplementedError:
                kind = None
            if kind:
                kwargs["kind"] = kind
            return gapic_v1.method_async.wrap_method(func, *args, **kwargs)
        # Fallback for older runtime versions of google-api-core:
        # - Era 1 (< 2.29.0): Neither tracing args nor `kind` are supported.
        # - Era 2 (>= 2.29.0, < 2.36.0): `kind` is supported (prevents REST from
        #   falling back to gRPC wrapping), but tracing args are not.
        # (These fallbacks can be removed once google-api-core < 2.36.0 is no longer supported.)
        for k in ["client_options", "method_name", "is_streaming", "default_host"]:
            kwargs.pop(k, None)

        try:
            kind = self.kind
        except NotImplementedError:
            kind = None

        if _ASYNC_WRAP_METHOD_SUPPORTS_KIND and kind:
            kwargs["kind"] = kind
        else:
            kwargs.pop("kind", None)

        return gapic_v1.method_async.wrap_method(func, *args, **kwargs)

    def _prep_wrapped_messages(self, client_info):
        """Precompute and cache wrapped methods for RPC dispatch."""
        self._wrapped_methods = {
            self.create_asset: self._wrap_method(
                self.create_asset,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=120.0,
                    multiplier=2.5,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=120.0,
                ),
                default_timeout=120.0,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/CreateAsset",
            ),
            self.update_asset: self._wrap_method(
                self.update_asset,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/UpdateAsset",
            ),
            self.get_asset: self._wrap_method(
                self.get_asset,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/GetAsset",
            ),
            self.list_assets: self._wrap_method(
                self.list_assets,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/ListAssets",
            ),
            self.delete_asset: self._wrap_method(
                self.delete_asset,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/DeleteAsset",
            ),
            self.create_corpus: self._wrap_method(
                self.create_corpus,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=120.0,
                    multiplier=2.5,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=120.0,
                ),
                default_timeout=120.0,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/CreateCorpus",
            ),
            self.get_corpus: self._wrap_method(
                self.get_corpus,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/GetCorpus",
            ),
            self.update_corpus: self._wrap_method(
                self.update_corpus,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/UpdateCorpus",
            ),
            self.list_corpora: self._wrap_method(
                self.list_corpora,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/ListCorpora",
            ),
            self.delete_corpus: self._wrap_method(
                self.delete_corpus,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/DeleteCorpus",
            ),
            self.create_data_schema: self._wrap_method(
                self.create_data_schema,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=120.0,
                    multiplier=2.5,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=120.0,
                ),
                default_timeout=120.0,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/CreateDataSchema",
            ),
            self.update_data_schema: self._wrap_method(
                self.update_data_schema,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/UpdateDataSchema",
            ),
            self.get_data_schema: self._wrap_method(
                self.get_data_schema,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/GetDataSchema",
            ),
            self.delete_data_schema: self._wrap_method(
                self.delete_data_schema,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/DeleteDataSchema",
            ),
            self.list_data_schemas: self._wrap_method(
                self.list_data_schemas,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/ListDataSchemas",
            ),
            self.create_annotation: self._wrap_method(
                self.create_annotation,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=120.0,
                    multiplier=2.5,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=120.0,
                ),
                default_timeout=120.0,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/CreateAnnotation",
            ),
            self.get_annotation: self._wrap_method(
                self.get_annotation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/GetAnnotation",
            ),
            self.list_annotations: self._wrap_method(
                self.list_annotations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/ListAnnotations",
            ),
            self.update_annotation: self._wrap_method(
                self.update_annotation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/UpdateAnnotation",
            ),
            self.delete_annotation: self._wrap_method(
                self.delete_annotation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/DeleteAnnotation",
            ),
            self.ingest_asset: self._wrap_method(
                self.ingest_asset,
                default_retry=retries.Retry(
                    initial=1.0,
                    maximum=120.0,
                    multiplier=2.5,
                    predicate=retries.if_exception_type(
                        core_exceptions.DeadlineExceeded,
                        core_exceptions.ServiceUnavailable,
                    ),
                    deadline=120.0,
                ),
                default_timeout=120.0,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/IngestAsset",
                is_streaming=True,
            ),
            self.clip_asset: self._wrap_method(
                self.clip_asset,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/ClipAsset",
            ),
            self.generate_hls_uri: self._wrap_method(
                self.generate_hls_uri,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/GenerateHlsUri",
            ),
            self.create_search_config: self._wrap_method(
                self.create_search_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/CreateSearchConfig",
            ),
            self.update_search_config: self._wrap_method(
                self.update_search_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/UpdateSearchConfig",
            ),
            self.get_search_config: self._wrap_method(
                self.get_search_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/GetSearchConfig",
            ),
            self.delete_search_config: self._wrap_method(
                self.delete_search_config,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/DeleteSearchConfig",
            ),
            self.list_search_configs: self._wrap_method(
                self.list_search_configs,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/ListSearchConfigs",
            ),
            self.search_assets: self._wrap_method(
                self.search_assets,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.visionai.v1alpha1.Warehouse/SearchAssets",
            ),
            self.get_location: self._wrap_method(
                self.get_location,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/GetLocation",
            ),
            self.list_locations: self._wrap_method(
                self.list_locations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.cloud.location.Locations/ListLocations",
            ),
            self.get_iam_policy: self._wrap_method(
                self.get_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/GetIamPolicy",
            ),
            self.set_iam_policy: self._wrap_method(
                self.set_iam_policy,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/SetIamPolicy",
            ),
            self.test_iam_permissions: self._wrap_method(
                self.test_iam_permissions,
                default_timeout=None,
                client_info=client_info,
                method_name="google.iam.v1.IAMPolicy/TestIamPermissions",
            ),
            self.cancel_operation: self._wrap_method(
                self.cancel_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/CancelOperation",
            ),
            self.delete_operation: self._wrap_method(
                self.delete_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/DeleteOperation",
            ),
            self.get_operation: self._wrap_method(
                self.get_operation,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/GetOperation",
            ),
            self.list_operations: self._wrap_method(
                self.list_operations,
                default_timeout=None,
                client_info=client_info,
                method_name="google.longrunning.Operations/ListOperations",
            ),
        }

    def close(self):
        """Closes resources associated with the transport.

        .. warning::
             Only call this method if the transport is NOT shared
             with other clients - this may cause errors in other clients!
        """
        raise NotImplementedError()

    @property
    def operations_client(self):
        """Return the client designed to process long-running operations."""
        raise NotImplementedError()

    @property
    def create_asset(
        self,
    ) -> Callable[
        [warehouse.CreateAssetRequest],
        Union[warehouse.Asset, Awaitable[warehouse.Asset]],
    ]:
        raise NotImplementedError()

    @property
    def update_asset(
        self,
    ) -> Callable[
        [warehouse.UpdateAssetRequest],
        Union[warehouse.Asset, Awaitable[warehouse.Asset]],
    ]:
        raise NotImplementedError()

    @property
    def get_asset(
        self,
    ) -> Callable[
        [warehouse.GetAssetRequest], Union[warehouse.Asset, Awaitable[warehouse.Asset]]
    ]:
        raise NotImplementedError()

    @property
    def list_assets(
        self,
    ) -> Callable[
        [warehouse.ListAssetsRequest],
        Union[warehouse.ListAssetsResponse, Awaitable[warehouse.ListAssetsResponse]],
    ]:
        raise NotImplementedError()

    @property
    def delete_asset(
        self,
    ) -> Callable[
        [warehouse.DeleteAssetRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def create_corpus(
        self,
    ) -> Callable[
        [warehouse.CreateCorpusRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def get_corpus(
        self,
    ) -> Callable[
        [warehouse.GetCorpusRequest],
        Union[warehouse.Corpus, Awaitable[warehouse.Corpus]],
    ]:
        raise NotImplementedError()

    @property
    def update_corpus(
        self,
    ) -> Callable[
        [warehouse.UpdateCorpusRequest],
        Union[warehouse.Corpus, Awaitable[warehouse.Corpus]],
    ]:
        raise NotImplementedError()

    @property
    def list_corpora(
        self,
    ) -> Callable[
        [warehouse.ListCorporaRequest],
        Union[warehouse.ListCorporaResponse, Awaitable[warehouse.ListCorporaResponse]],
    ]:
        raise NotImplementedError()

    @property
    def delete_corpus(
        self,
    ) -> Callable[
        [warehouse.DeleteCorpusRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def create_data_schema(
        self,
    ) -> Callable[
        [warehouse.CreateDataSchemaRequest],
        Union[warehouse.DataSchema, Awaitable[warehouse.DataSchema]],
    ]:
        raise NotImplementedError()

    @property
    def update_data_schema(
        self,
    ) -> Callable[
        [warehouse.UpdateDataSchemaRequest],
        Union[warehouse.DataSchema, Awaitable[warehouse.DataSchema]],
    ]:
        raise NotImplementedError()

    @property
    def get_data_schema(
        self,
    ) -> Callable[
        [warehouse.GetDataSchemaRequest],
        Union[warehouse.DataSchema, Awaitable[warehouse.DataSchema]],
    ]:
        raise NotImplementedError()

    @property
    def delete_data_schema(
        self,
    ) -> Callable[
        [warehouse.DeleteDataSchemaRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def list_data_schemas(
        self,
    ) -> Callable[
        [warehouse.ListDataSchemasRequest],
        Union[
            warehouse.ListDataSchemasResponse,
            Awaitable[warehouse.ListDataSchemasResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_annotation(
        self,
    ) -> Callable[
        [warehouse.CreateAnnotationRequest],
        Union[warehouse.Annotation, Awaitable[warehouse.Annotation]],
    ]:
        raise NotImplementedError()

    @property
    def get_annotation(
        self,
    ) -> Callable[
        [warehouse.GetAnnotationRequest],
        Union[warehouse.Annotation, Awaitable[warehouse.Annotation]],
    ]:
        raise NotImplementedError()

    @property
    def list_annotations(
        self,
    ) -> Callable[
        [warehouse.ListAnnotationsRequest],
        Union[
            warehouse.ListAnnotationsResponse,
            Awaitable[warehouse.ListAnnotationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def update_annotation(
        self,
    ) -> Callable[
        [warehouse.UpdateAnnotationRequest],
        Union[warehouse.Annotation, Awaitable[warehouse.Annotation]],
    ]:
        raise NotImplementedError()

    @property
    def delete_annotation(
        self,
    ) -> Callable[
        [warehouse.DeleteAnnotationRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def ingest_asset(
        self,
    ) -> Callable[
        [warehouse.IngestAssetRequest],
        Union[warehouse.IngestAssetResponse, Awaitable[warehouse.IngestAssetResponse]],
    ]:
        raise NotImplementedError()

    @property
    def clip_asset(
        self,
    ) -> Callable[
        [warehouse.ClipAssetRequest],
        Union[warehouse.ClipAssetResponse, Awaitable[warehouse.ClipAssetResponse]],
    ]:
        raise NotImplementedError()

    @property
    def generate_hls_uri(
        self,
    ) -> Callable[
        [warehouse.GenerateHlsUriRequest],
        Union[
            warehouse.GenerateHlsUriResponse,
            Awaitable[warehouse.GenerateHlsUriResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def create_search_config(
        self,
    ) -> Callable[
        [warehouse.CreateSearchConfigRequest],
        Union[warehouse.SearchConfig, Awaitable[warehouse.SearchConfig]],
    ]:
        raise NotImplementedError()

    @property
    def update_search_config(
        self,
    ) -> Callable[
        [warehouse.UpdateSearchConfigRequest],
        Union[warehouse.SearchConfig, Awaitable[warehouse.SearchConfig]],
    ]:
        raise NotImplementedError()

    @property
    def get_search_config(
        self,
    ) -> Callable[
        [warehouse.GetSearchConfigRequest],
        Union[warehouse.SearchConfig, Awaitable[warehouse.SearchConfig]],
    ]:
        raise NotImplementedError()

    @property
    def delete_search_config(
        self,
    ) -> Callable[
        [warehouse.DeleteSearchConfigRequest],
        Union[empty_pb2.Empty, Awaitable[empty_pb2.Empty]],
    ]:
        raise NotImplementedError()

    @property
    def list_search_configs(
        self,
    ) -> Callable[
        [warehouse.ListSearchConfigsRequest],
        Union[
            warehouse.ListSearchConfigsResponse,
            Awaitable[warehouse.ListSearchConfigsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def search_assets(
        self,
    ) -> Callable[
        [warehouse.SearchAssetsRequest],
        Union[
            warehouse.SearchAssetsResponse, Awaitable[warehouse.SearchAssetsResponse]
        ],
    ]:
        raise NotImplementedError()

    @property
    def list_operations(
        self,
    ) -> Callable[
        [operations_pb2.ListOperationsRequest],
        Union[
            operations_pb2.ListOperationsResponse,
            Awaitable[operations_pb2.ListOperationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_operation(
        self,
    ) -> Callable[
        [operations_pb2.GetOperationRequest],
        Union[operations_pb2.Operation, Awaitable[operations_pb2.Operation]],
    ]:
        raise NotImplementedError()

    @property
    def cancel_operation(
        self,
    ) -> Callable[
        [operations_pb2.CancelOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def delete_operation(
        self,
    ) -> Callable[
        [operations_pb2.DeleteOperationRequest],
        None,
    ]:
        raise NotImplementedError()

    @property
    def set_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.SetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def get_iam_policy(
        self,
    ) -> Callable[
        [iam_policy_pb2.GetIamPolicyRequest],
        Union[policy_pb2.Policy, Awaitable[policy_pb2.Policy]],
    ]:
        raise NotImplementedError()

    @property
    def test_iam_permissions(
        self,
    ) -> Callable[
        [iam_policy_pb2.TestIamPermissionsRequest],
        Union[
            iam_policy_pb2.TestIamPermissionsResponse,
            Awaitable[iam_policy_pb2.TestIamPermissionsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def get_location(
        self,
    ) -> Callable[
        [locations_pb2.GetLocationRequest],
        Union[locations_pb2.Location, Awaitable[locations_pb2.Location]],
    ]:
        raise NotImplementedError()

    @property
    def list_locations(
        self,
    ) -> Callable[
        [locations_pb2.ListLocationsRequest],
        Union[
            locations_pb2.ListLocationsResponse,
            Awaitable[locations_pb2.ListLocationsResponse],
        ],
    ]:
        raise NotImplementedError()

    @property
    def kind(self) -> str:
        raise NotImplementedError()


__all__ = ("WarehouseTransport",)
