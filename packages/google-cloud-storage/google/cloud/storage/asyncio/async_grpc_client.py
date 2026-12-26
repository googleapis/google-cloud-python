# Copyright 2025 Google LLC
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

"""An async client for interacting with Google Cloud Storage using the gRPC API."""

import grpc
from google.auth import credentials as auth_credentials

from google.cloud import _storage_v2 as storage_v2
from google.cloud._storage_v2.services.storage.transports.base import (
    DEFAULT_CLIENT_INFO,
)
from google.cloud.storage import __version__, _opentelemetry_metrics
from google.cloud.storage._bucket_metadata_cache import BucketMetadataCache
from google.cloud.storage._helpers import create_trace_span_helper
from google.cloud.storage.asyncio import _utils
from google.cloud.storage.grpc_client import (
    _resolve_direct_path_interconnect,
    _resolve_grpc_config,
    _resolve_universe_domain,
    _rewrite_host_for_interconnect,
    _validate_universe_domain,
)

# Detect a dead connection while an RPC or bidi stream is open. Without HTTP/2
# keepalive, a pending recv() on a bidi stream can block indefinitely when the
# path to the server silently drops traffic or the peer stops responding while
# its kernel still ACKs TCP keepalives. While an RPC is open, send a ping after
# 30 s without activity and drop the connection if it is not ACKed within 20 s,
# so the stream fails with a retryable error instead of hanging. On a stream
# with no outgoing data, gRPC limits these pings to one per minute.
# grpc.http2.ping_timeout_ms is set alongside keepalive_timeout_ms because
# grpc-python otherwise waits its 60 s default for the ping ACK.
# keepalive_permit_without_calls is intentionally left unset so channels with no
# open RPC send no pings (more frequent or idle pings can trigger GOAWAY
# too_many_pings from GCS frontends).
_KEEPALIVE_CHANNEL_OPTIONS: tuple[tuple[str, int], ...] = (
    ("grpc.keepalive_time_ms", 30000),
    ("grpc.keepalive_timeout_ms", 20000),
    ("grpc.http2.ping_timeout_ms", 20000),
)


def _is_mtls_endpoint(host: str) -> bool:
    """Returns whether ``host`` targets the default Storage mTLS endpoint."""
    target = host.strip().lower()
    for prefix in ("google-c2p:///", "dns:///", "https://", "http://"):
        if target.startswith(prefix):
            target = target.removeprefix(prefix)
            break
    return (
        target.partition("/")[0].partition("?")[0].partition(":")[0]
        == storage_v2.StorageClient.DEFAULT_MTLS_ENDPOINT
    )


def _validate_metadata(metadata):
    """Validates that metadata is a sequence of (key, value) pairs."""
    if metadata is None:
        return
    if not isinstance(metadata, (list, tuple)):
        raise TypeError("metadata must be a list or tuple of (key, value) pairs.")
    for item in metadata:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError(
                "Each element in metadata must be a list or tuple of exactly 2 strings (key, value)."
            )
        key, value = item
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError("Both key and value in metadata pairs must be strings.")


class AsyncGrpcClient:
    """An asynchronous client for interacting with Google Cloud Storage using the gRPC API.

    :type credentials: :class:`~google.auth.credentials.Credentials`
    :param credentials: (Optional) The OAuth2 Credentials to use for this
                        client. If not passed, falls back to the default
                        inferred from the environment.

    :type client_info: :class:`~google.api_core.client_info.ClientInfo`
    :param client_info:
        The client info used to send a user-agent string along with API
        requests. If ``None``, then default info will be used.

    :type client_options: :class:`~google.api_core.client_options.ClientOptions`
    :param client_options: (Optional) Client options used to set user options
        on the client.

    :type attempt_direct_path: bool
    :param attempt_direct_path:
        (Optional) Whether to attempt to use DirectPath for gRPC connections.
        Defaults to ``True``. When DirectPath over Interconnect is enabled,
        by its argument or by the environment variable,
        ``attempt_direct_path`` is treated as ``True``. When the channel uses
        mutual TLS (a client certificate or the mTLS endpoint), DirectPath and
        DirectPath over Interconnect are not attempted and the endpoint is not
        rewritten.

    :type attempt_direct_path_xds_over_interconnect: bool or None
    :param attempt_direct_path_xds_over_interconnect:
        (Optional) Whether to attempt DirectPath over Cloud Interconnect
        using xDS and standard TLS. Enabling it also enables DirectPath, even
        when ``attempt_direct_path`` is ``False``. An explicit ``True`` or
        ``False`` takes precedence over the
        ``GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT`` environment
        variable. The variable is used only when this argument is ``None``. It
        accepts the values that ``google-api-core`` accepts, without regard to
        case: ``true``, ``t``, ``yes``, ``y``, ``on``, ``1``, ``false``,
        ``f``, ``no``, ``n``, ``off`` and ``0``. Any other value of the
        variable raises ``ValueError``. An argument that is not a ``bool`` or
        ``None`` raises ``TypeError``. Outside the
        default universe domain a request for DirectPath over Interconnect is
        ignored with a ``UserWarning``. With ``AnonymousCredentials`` the
        client uses an insecure channel and never attempts DirectPath over
        Interconnect. The variable is still validated when this argument is
        ``None``. When the channel uses mutual TLS (a client certificate or
        the mTLS endpoint), DirectPath and DirectPath over Interconnect are
        not attempted and the endpoint is not rewritten. Defaults to ``None``,
        which is off unless the variable turns it on.

    :type enable_metrics: bool or None
    :param enable_metrics:
        (Optional, Experimental) Whether to enable OpenTelemetry metrics. If
        ``None``, falls back to the ``GCP_STORAGE_PYTHON_ENABLE_OTEL_METRICS``
        environment variable, or ``False`` if unset.

    :type enable_debug_metrics: bool or None
    :param enable_debug_metrics:
        (Optional, Experimental) Whether to enable debug OpenTelemetry
        metrics. If ``None``, falls back to the
        ``GCP_STORAGE_PYTHON_ENABLE_OTEL_DEBUG_METRICS`` environment variable,
        or ``False`` if unset.
    """

    def __init__(
        self,
        credentials=None,
        client_info=None,
        client_options=None,
        *,
        attempt_direct_path=True,
        attempt_direct_path_xds_over_interconnect=None,
        enable_metrics=None,
        enable_debug_metrics=None,
    ):
        self._enable_metrics = enable_metrics
        self._enable_debug_metrics = enable_debug_metrics
        self._metrics_enabled = _opentelemetry_metrics.is_metrics_enabled(
            enable_metrics
        )
        self._debug_metrics_enabled = _opentelemetry_metrics.is_debug_metrics_enabled(
            enable_debug_metrics
        )
        self._is_async_grpc_client = True
        self._bucket_metadata_cache = BucketMetadataCache(self)

        if isinstance(credentials, auth_credentials.AnonymousCredentials):
            if client_options is None or client_options.api_endpoint is None:
                raise ValueError(
                    "Either client_options or `client_option.api_endpoint` is None. Please provide api_endpoint when `AnonymousCredentials` is used "
                )
            # The anonymous client uses an insecure channel and never attempts
            # DirectPath over Interconnect. The setting is still resolved, so
            # that an invalid argument or environment variable raises as in
            # ``GrpcClient``.
            _resolve_direct_path_interconnect(attempt_direct_path_xds_over_interconnect)
            self._universe_domain = _resolve_universe_domain(client_options)
            self._grpc_client = self._create_anonymous_client(
                client_options, credentials
            )
            return

        if client_info is None:
            client_info = DEFAULT_CLIENT_INFO
        client_info.client_library_version = __version__
        if client_info.user_agent is None:
            client_info.user_agent = ""
        agent_version = f"gcloud-python/{__version__}"
        if agent_version not in client_info.user_agent:
            client_info.user_agent += f" {agent_version} "

        self._universe_domain = _resolve_universe_domain(client_options)
        self._grpc_client = self._create_async_grpc_client(
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
            attempt_direct_path=attempt_direct_path,
            attempt_direct_path_xds_over_interconnect=attempt_direct_path_xds_over_interconnect,
        )

    @property
    def universe_domain(self) -> str:
        """The universe domain used by the client instance."""
        return self._universe_domain

    @property
    def metrics_enabled(self) -> bool:
        """(Experimental) Returns ``True`` if OpenTelemetry metrics recording is active for this client."""
        return self._metrics_enabled

    @property
    def debug_metrics_enabled(self) -> bool:
        """(Experimental) Returns ``True`` if debug metrics recording is active for this client."""
        return self._debug_metrics_enabled

    def _create_anonymous_client(self, client_options, credentials):
        channel = grpc.aio.insecure_channel(client_options.api_endpoint)
        transport = storage_v2.services.storage.transports.StorageGrpcAsyncIOTransport(
            channel=channel, credentials=credentials
        )
        return storage_v2.StorageAsyncClient(transport=transport)

    @classmethod
    def _create_insecure_grpc_client(cls, client_options):
        return cls(
            credentials=auth_credentials.AnonymousCredentials(),
            client_options=client_options,
            attempt_direct_path=False,
        )

    def _create_async_grpc_client(
        self,
        credentials=None,
        client_info=None,
        client_options=None,
        attempt_direct_path=True,
        attempt_direct_path_xds_over_interconnect=None,
    ):
        # Host and quota project are resolved by the generated client; only the
        # DirectPath flags are used here.
        _, _, _, direct_path, dp_interconnect_kwarg = _resolve_grpc_config(
            client_options,
            attempt_direct_path,
            attempt_direct_path_xds_over_interconnect,
        )
        transport_cls = storage_v2.StorageAsyncClient.get_transport_class(
            "grpc_asyncio"
        )
        _validate_universe_domain(self._universe_domain, credentials)

        primary_user_agent = client_info.to_user_agent()
        async_channel_options = (
            ("grpc.primary_user_agent", primary_user_agent),
        ) + _KEEPALIVE_CHANNEL_OPTIONS

        def channel_factory(host, **channel_kwargs):
            _validate_universe_domain(
                self._universe_domain, channel_kwargs.get("credentials")
            )
            is_mtls_active = channel_kwargs.get(
                "ssl_credentials"
            ) is not None or _is_mtls_endpoint(host)
            if is_mtls_active:
                channel_kwargs["attempt_direct_path"] = False
                if dp_interconnect_kwarg is not None:
                    channel_kwargs["attempt_direct_path_xds_over_interconnect"] = False
            else:
                channel_kwargs["attempt_direct_path"] = direct_path
                if dp_interconnect_kwarg is not None:
                    channel_kwargs["attempt_direct_path_xds_over_interconnect"] = (
                        dp_interconnect_kwarg
                    )
                if dp_interconnect_kwarg:
                    host = _rewrite_host_for_interconnect(host)
            channel_kwargs["options"] = [
                *(channel_kwargs.get("options") or ()),
                *async_channel_options,
            ]
            return transport_cls.create_channel(host, **channel_kwargs)

        def transport_factory(**transport_kwargs):
            # StorageGrpcAsyncIOTransport expects a gapic_v1 ClientInfo with
            # to_grpc_metadata(), whereas AsyncGrpcClient accepts
            # google.api_core.client_info.ClientInfo and sends it via
            # grpc.primary_user_agent.
            transport_kwargs.pop("client_info", None)
            return transport_cls(channel=channel_factory, **transport_kwargs)

        return storage_v2.StorageAsyncClient(
            transport=transport_factory,
            credentials=credentials,
            client_info=client_info,
            client_options=client_options,
        )

    @property
    def grpc_client(self):
        """The underlying gRPC client.

        This property gives users direct access to the `_storage_v2.StorageAsyncClient`
         instance. This can be useful for accessing
        newly added or experimental RPCs that are not yet exposed through
        the high-level GrpcClient.
        Returns:
            google.cloud._storage_v2.StorageAsyncClient: The configured GAPIC client.
        """
        return self._grpc_client

    async def delete_object(
        self,
        bucket_name,
        object_name,
        generation=None,
        if_generation_match=None,
        if_generation_not_match=None,
        if_metageneration_match=None,
        if_metageneration_not_match=None,
        metadata=(),
        timeout=None,
        retry=None,
        **kwargs,
    ):
        """Deletes an object and its metadata.

        :type bucket_name: str
        :param bucket_name: The name of the bucket in which the object resides.

        :type object_name: str
        :param object_name: The name of the object to delete.

        :type generation: int
        :param generation:
            (Optional) If present, permanently deletes a specific generation
            of an object.

        :type if_generation_match: int
        :param if_generation_match: (Optional)

        :type if_generation_not_match: int
        :param if_generation_not_match: (Optional)

        :type if_metageneration_match: int
        :param if_metageneration_match: (Optional)

        :type if_metageneration_not_match: int
        :param if_metageneration_not_match: (Optional)

        :type metadata: Sequence[Tuple[str, str]]
        :param metadata: (Optional) Additional metadata that is provided to the method.

        :type timeout: float or None
        :param timeout:
            (Optional) The amount of time, in seconds, to wait for the request to
            complete.

        :type retry: :class:`~google.api_core.retry_async.AsyncRetry` or None
        :param retry: (Optional) Designation of what errors, if any, should be retried.
        """
        _validate_metadata(metadata)
        async with create_trace_span_helper(
            self,
            bucket_name,
            "Storage.AsyncGrpcClient.deleteObject",
            rpc_system="grpc",
        ):
            # The gRPC API requires the bucket name to be in the format "projects/_/buckets/bucket_name"
            bucket_path = f"projects/_/buckets/{bucket_name}"
            request = storage_v2.DeleteObjectRequest(
                bucket=bucket_path,
                object=object_name,
                generation=generation,
                if_generation_match=if_generation_match,
                if_generation_not_match=if_generation_not_match,
                if_metageneration_match=if_metageneration_match,
                if_metageneration_not_match=if_metageneration_not_match,
                **kwargs,
            )
            final_metadata = _utils.inject_traceparent_to_metadata(metadata)
            await self._grpc_client.delete_object(
                request=request,
                metadata=final_metadata,
                timeout=timeout,
                retry=retry,
            )

    async def get_object(
        self,
        bucket_name,
        object_name,
        generation=None,
        if_generation_match=None,
        if_generation_not_match=None,
        if_metageneration_match=None,
        if_metageneration_not_match=None,
        soft_deleted=None,
        metadata=(),
        timeout=None,
        retry=None,
        **kwargs,
    ):
        """Retrieves an object's metadata.

        In the gRPC API, this is performed by the GetObject RPC, which
        returns the object resource (metadata) without the object's data.

        :type bucket_name: str
        :param bucket_name: The name of the bucket in which the object resides.

        :type object_name: str
        :param object_name: The name of the object.

        :type generation: int
        :param generation:
            (Optional) If present, selects a specific generation of an object.

        :type if_generation_match: int
        :param if_generation_match: (Optional) Precondition for object generation match.

        :type if_generation_not_match: int
        :param if_generation_not_match: (Optional) Precondition for object generation mismatch.

        :type if_metageneration_match: int
        :param if_metageneration_match: (Optional) Precondition for metageneration match.

        :type if_metageneration_not_match: int
        :param if_metageneration_not_match: (Optional) Precondition for metageneration mismatch.

        :type soft_deleted: bool
        :param soft_deleted:
            (Optional) If True, return the soft-deleted version of this object.

        :type metadata: Sequence[Tuple[str, str]]
        :param metadata: (Optional) Additional metadata that is provided to the method.

        :type timeout: float or None
        :param timeout:
            (Optional) The amount of time, in seconds, to wait for the request to
            complete.

        :type retry: :class:`~google.api_core.retry_async.AsyncRetry` or None
        :param retry: (Optional) Designation of what errors, if any, should be retried.

        :rtype: :class:`google.cloud._storage_v2.types.Object`
        :returns: The object metadata resource.
        """
        _validate_metadata(metadata)
        async with create_trace_span_helper(
            self,
            bucket_name,
            "Storage.AsyncGrpcClient.getObject",
            rpc_system="grpc",
        ):
            bucket_path = f"projects/_/buckets/{bucket_name}"

            request = storage_v2.GetObjectRequest(
                bucket=bucket_path,
                object=object_name,
                generation=generation,
                if_generation_match=if_generation_match,
                if_generation_not_match=if_generation_not_match,
                if_metageneration_match=if_metageneration_match,
                if_metageneration_not_match=if_metageneration_not_match,
                soft_deleted=soft_deleted or False,
                **kwargs,
            )

            final_metadata = _utils.inject_traceparent_to_metadata(metadata)
            # Calls the underlying GAPIC StorageAsyncClient.get_object method
            return await self._grpc_client.get_object(
                request=request,
                metadata=final_metadata,
                timeout=timeout,
                retry=retry,
            )
