# Copyright 2017 Google LLC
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

"""Helpers for :mod:`grpc`."""

import collections
import contextlib
import functools
import logging
import os
import threading
import time
import urllib.parse
import warnings
import weakref
from typing import (
    Any,
    Callable,
    Generic,
    Iterator,
    List,
    Literal,
    Optional,
    Sequence,
    Tuple,
    TypeAlias,
    TypeVar,
    cast,
    get_args,
)

import google.auth
import google.auth.credentials
import google.auth.exceptions
import google.auth.transport.grpc
import google.auth.transport.requests
import google.protobuf
import grpc

from google.api_core import exceptions, general_helpers
from google.api_core._feature_gating_helpers import _strtobool

_LOGGER = logging.getLogger(__name__)
_DIRECT_PATH_INTERCONNECT_ENV = "GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT"


def _resolve_direct_path_interconnect(
    attempt_direct_path_xds_over_interconnect: Optional[bool] = None,
) -> bool:
    """Resolves whether DirectPath over Interconnect is enabled.

    Args:
        attempt_direct_path_xds_over_interconnect (Optional[bool]): Programmatic
            override. If specified, this value takes precedence over environment
            variables. If None, falls back to the environment variable.

    Returns:
        bool: True if DirectPath over Interconnect is enabled, False otherwise.

    Raises:
        ValueError: If the environment variable contains an invalid boolean value.
    """
    if attempt_direct_path_xds_over_interconnect is not None:
        return attempt_direct_path_xds_over_interconnect

    env_val = os.environ.get(_DIRECT_PATH_INTERCONNECT_ENV)
    if env_val is not None:
        try:
            val = _strtobool(env_val)
        except ValueError:
            val = None
        if val is None:
            raise ValueError(
                f"Invalid value for {_DIRECT_PATH_INTERCONNECT_ENV}: {env_val!r}"
            )
        return val

    return False


def _extract_target_host(target: str) -> str:
    """Extracts the host from a target URI or address."""
    stripped_target = target
    for prefix in ("google-c2p:///", "dns:///", "https://", "http://"):
        if target.startswith(prefix):
            stripped_target = target.removeprefix(prefix)
            break
    try:
        return urllib.parse.urlsplit(f"//{stripped_target}").hostname or target
    except ValueError:
        return target


def _extract_direct_path_authority(target: str) -> Optional[str]:
    """Extracts the canonical TLS/HTTP2 authority for a ``-direct.googleapis.com`` target."""
    clean_host = _extract_target_host(target)
    suffix = "-direct.googleapis.com"
    if clean_host.endswith(suffix):
        service_prefix = clean_host.removesuffix(suffix)
        if service_prefix:
            return f"{service_prefix}.googleapis.com"
    return None


def _canonicalize_non_direct_path_target(target: str) -> str:
    """Rewrites ``-direct.googleapis.com`` targets to ``.googleapis.com`` when DirectPath is off."""
    if not target.startswith("google-c2p:///"):
        clean_host = _extract_target_host(target)
        if clean_host.endswith("-direct.googleapis.com") and len(clean_host) > len(
            "-direct.googleapis.com"
        ):
            new_host = (
                clean_host.removesuffix("-direct.googleapis.com") + ".googleapis.com"
            )
            return target.replace(clean_host, new_host, 1)
    return target


# The list of gRPC Callable interfaces that return iterators.
_STREAM_WRAP_CLASSES = (grpc.UnaryStreamMultiCallable, grpc.StreamStreamMultiCallable)

# denotes the proto response type for grpc calls
P = TypeVar("P")

# Type alias representing any client-side gRPC interceptor
ClientInterceptor: TypeAlias = (
    grpc.UnaryUnaryClientInterceptor
    | grpc.UnaryStreamClientInterceptor
    | grpc.StreamUnaryClientInterceptor
    | grpc.StreamStreamClientInterceptor
)

# Runtime tuple of gRPC client interceptor base classes for isinstance checks
_CLIENT_INTERCEPTOR_CLASSES = get_args(ClientInterceptor)


def _patch_callable_name(callable_):
    """Fix-up gRPC callable attributes.

    gRPC callable lack the ``__name__`` attribute which causes
    :func:`functools.wraps` to error. This adds the attribute if needed.
    """
    if not hasattr(callable_, "__name__"):
        callable_.__name__ = callable_.__class__.__name__


def _wrap_unary_errors(callable_):
    """Map errors for Unary-Unary and Stream-Unary gRPC callables."""
    _patch_callable_name(callable_)

    @functools.wraps(callable_)
    def error_remapped_callable(*args, **kwargs):
        try:
            return callable_(*args, **kwargs)
        except grpc.RpcError as exc:
            raise exceptions.from_grpc_error(exc) from exc

    return error_remapped_callable


class _StreamingResponseIterator(Generic[P], grpc.Call):
    def __init__(self, wrapped, prefetch_first_result=True):
        self._wrapped = wrapped

        # This iterator is used in a retry context, and returned outside after init.
        # gRPC will not throw an exception until the stream is consumed, so we need
        # to retrieve the first result, in order to fail, in order to trigger a retry.
        try:
            if prefetch_first_result:
                self._stored_first_result = next(self._wrapped)
        except TypeError:
            # It is possible the wrapped method isn't an iterable (a grpc.Call
            # for instance). If this happens don't store the first result.
            pass
        except StopIteration:
            # ignore stop iteration at this time. This should be handled outside of retry.
            pass

    def __iter__(self) -> Iterator[P]:
        """This iterator is also an iterable that returns itself."""
        return self

    def __next__(self) -> P:
        """Get the next response from the stream.

        Returns:
            protobuf.Message: A single response from the stream.
        """
        try:
            if hasattr(self, "_stored_first_result"):
                result = self._stored_first_result
                del self._stored_first_result
                return result
            return next(self._wrapped)
        except grpc.RpcError as exc:
            # If the stream has already returned data, we cannot recover here.
            raise exceptions.from_grpc_error(exc) from exc

    # grpc.Call & grpc.RpcContext interface

    def add_callback(self, callback):
        return self._wrapped.add_callback(callback)

    def cancel(self):
        return self._wrapped.cancel()

    def code(self):
        return self._wrapped.code()

    def details(self):
        return self._wrapped.details()

    def initial_metadata(self):
        return self._wrapped.initial_metadata()

    def is_active(self):
        return self._wrapped.is_active()

    def time_remaining(self):
        return self._wrapped.time_remaining()

    def trailing_metadata(self):
        return self._wrapped.trailing_metadata()


# public type alias denoting the return type of streaming gapic calls
GrpcStream = _StreamingResponseIterator[P]


def _wrap_stream_errors(callable_):
    """Wrap errors for Unary-Stream and Stream-Stream gRPC callables.

    The callables that return iterators require a bit more logic to re-map
    errors when iterating. This wraps both the initial invocation and the
    iterator of the return value to re-map errors.
    """
    _patch_callable_name(callable_)

    @functools.wraps(callable_)
    def error_remapped_callable(*args, **kwargs):
        try:
            result = callable_(*args, **kwargs)
            # Auto-fetching the first result causes PubSub client's streaming pull
            # to hang when re-opening the stream, thus we need examine the hacky
            # hidden flag to see if pre-fetching is disabled.
            # https://github.com/googleapis/python-pubsub/issues/93#issuecomment-630762257
            prefetch_first = getattr(callable_, "_prefetch_first_result_", True)
            return _StreamingResponseIterator(
                result, prefetch_first_result=prefetch_first
            )
        except grpc.RpcError as exc:
            raise exceptions.from_grpc_error(exc) from exc

    return error_remapped_callable


def wrap_errors(callable_):
    """Wrap a gRPC callable and map :class:`grpc.RpcErrors` to friendly error
    classes.

    Errors raised by the gRPC callable are mapped to the appropriate
    :class:`google.api_core.exceptions.GoogleAPICallError` subclasses.
    The original `grpc.RpcError` (which is usually also a `grpc.Call`) is
    available from the ``response`` property on the mapped exception. This
    is useful for extracting metadata from the original error.

    Args:
        callable_ (Callable): A gRPC callable.

    Returns:
        Callable: The wrapped gRPC callable.
    """
    if isinstance(callable_, _STREAM_WRAP_CLASSES):
        return _wrap_stream_errors(callable_)
    else:
        return _wrap_unary_errors(callable_)


def _create_call_credentials(
    credentials=None,
    credentials_file=None,
    default_scopes=None,
    scopes=None,
    quota_project_id=None,
    default_host=None,
    cert_manager=None,
):
    """Resolve Google Auth credentials and wrap them in gRPC call credentials."""
    if credentials_file is not None:
        warnings.warn(general_helpers._CREDENTIALS_FILE_WARNING, DeprecationWarning)

    if credentials and credentials_file:
        raise exceptions.DuplicateCredentialArgs(
            "'credentials' and 'credentials_file' are mutually exclusive."
        )

    if credentials_file:
        credentials, _ = google.auth.load_credentials_from_file(
            credentials_file, scopes=scopes, default_scopes=default_scopes
        )
    elif credentials:
        credentials = google.auth.credentials.with_scopes_if_required(
            credentials, scopes=scopes, default_scopes=default_scopes
        )
    else:
        credentials, _ = google.auth.default(
            scopes=scopes, default_scopes=default_scopes
        )

    if quota_project_id and isinstance(
        credentials, google.auth.credentials.CredentialsWithQuotaProject
    ):
        credentials = credentials.with_quota_project(quota_project_id)

    if cert_manager is not None:
        try:
            request = google.auth.transport.requests.Request(cert_manager=cert_manager)
        except TypeError:
            request = google.auth.transport.requests.Request()
    else:
        request = google.auth.transport.requests.Request()

    # Create the metadata plugin for inserting the authorization header.
    metadata_plugin = None
    if cert_manager is not None:
        try:
            metadata_plugin = google.auth.transport.grpc.AuthMetadataPlugin(
                credentials,
                request,
                default_host=default_host,
                suppress_metrics_header=True,
                cert_manager=cert_manager,
            )
        except TypeError:
            pass

    if metadata_plugin is None:
        try:
            metadata_plugin = google.auth.transport.grpc.AuthMetadataPlugin(
                credentials,
                request,
                default_host=default_host,
                suppress_metrics_header=True,
            )
        except TypeError:
            # Support older versions of google-auth that do not accept suppress_metrics_header
            metadata_plugin = google.auth.transport.grpc.AuthMetadataPlugin(
                credentials,
                request,
                default_host=default_host,
            )

    # Create a set of grpc.CallCredentials using the metadata plugin.
    return grpc.metadata_call_credentials(metadata_plugin)


def _create_composite_credentials(
    credentials=None,
    credentials_file=None,
    default_scopes=None,
    scopes=None,
    ssl_credentials=None,
    quota_project_id=None,
    default_host=None,
):
    """Create the composite credentials for secure channels.

    Args:
        credentials (google.auth.credentials.Credentials): The credentials. If
            not specified, then this function will attempt to ascertain the
            credentials from the environment using :func:`google.auth.default`.
        credentials_file (str): Deprecated. A file with credentials that can be loaded with
            :func:`google.auth.load_credentials_from_file`. This argument is
            mutually exclusive with credentials. This argument will be
            removed in the next major version of `google-api-core`.

            .. warning::
                Important: If you accept a credential configuration (credential JSON/File/Stream)
                from an external source for authentication to Google Cloud Platform, you must
                validate it before providing it to any Google API or client library. Providing an
                unvalidated credential configuration to Google APIs or libraries can compromise
                the security of your systems and data. For more information, refer to
                `Validate credential configurations from external sources`_.

            .. _Validate credential configurations from external sources:

            https://cloud.google.com/docs/authentication/external/externally-sourced-credentials
        default_scopes (Sequence[str]): A optional list of scopes needed for this
            service. These are only used when credentials are not specified and
            are passed to :func:`google.auth.default`.
        scopes (Sequence[str]): A optional list of scopes needed for this
            service. These are only used when credentials are not specified and
            are passed to :func:`google.auth.default`.
        ssl_credentials (grpc.ChannelCredentials): Optional SSL channel
            credentials. This can be used to specify different certificates.
        quota_project_id (str): An optional project to use for billing and quota.
        default_host (str): The default endpoint. e.g., "pubsub.googleapis.com".

    Returns:
        grpc.ChannelCredentials: The composed channel credentials object.

    Raises:
        google.api_core.DuplicateCredentialArgs: If both a credentials object and credentials_file are passed.
    """
    google_auth_credentials = _create_call_credentials(
        credentials=credentials,
        credentials_file=credentials_file,
        default_scopes=default_scopes,
        scopes=scopes,
        quota_project_id=quota_project_id,
        default_host=default_host,
    )

    # if `ssl_credentials` is set, use `grpc.composite_channel_credentials` instead of
    # `grpc.compute_engine_channel_credentials` as the former supports passing
    # `ssl_credentials` via `channel_credentials` which is needed for mTLS.
    if ssl_credentials:
        # Combine the ssl credentials and the authorization credentials.
        # See https://grpc.github.io/grpc/python/grpc.html#grpc.composite_channel_credentials
        return grpc.composite_channel_credentials(
            ssl_credentials, google_auth_credentials
        )
    else:
        # Use grpc.compute_engine_channel_credentials in order to support Direct Path.
        # See https://grpc.github.io/grpc/python/grpc.html#grpc.compute_engine_channel_credentials
        # TODO(https://github.com/googleapis/python-api-core/issues/598):
        # Although `grpc.compute_engine_channel_credentials` returns channel credentials
        # outside of a Google Compute Engine environment (GCE), we should determine if
        # there is a way to reliably detect a GCE environment so that
        # `grpc.compute_engine_channel_credentials` is not called outside of GCE.
        return grpc.compute_engine_channel_credentials(google_auth_credentials)


def _setup_direct_path_and_credentials(
    target,
    credentials=None,
    scopes=None,
    ssl_credentials=None,
    credentials_file=None,
    quota_project_id=None,
    default_scopes=None,
    default_host=None,
    attempt_direct_path: Optional[bool] = False,
    attempt_direct_path_xds_over_interconnect: Optional[bool] = None,
    **kwargs,
):
    """Configures credentials, options, and target for DirectPath and Interconnect.

    Args:
        target (str): The target service address in the format 'hostname:port'.
        credentials (google.auth.credentials.Credentials): The credentials. If
            not specified, then this function will attempt to ascertain the
            credentials from the environment using :func:`google.auth.default`.
        scopes (Sequence[str]): A optional list of scopes needed for this
            service. These are only used when credentials are not specified and
            are passed to :func:`google.auth.default`.
        ssl_credentials (grpc.ChannelCredentials): Optional SSL channel
            credentials. This can be used to specify different certificates.
        credentials_file (str): Deprecated. A file with credentials that can be
            loaded with :func:`google.auth.load_credentials_from_file`.
        quota_project_id (str): An optional project to use for billing and quota.
        default_scopes (Sequence[str]): Default scopes passed by a Google client
            library. Use 'scopes' for user-defined scopes.
        default_host (str): The default endpoint. e.g., "pubsub.googleapis.com".
        attempt_direct_path (Optional[bool]): If set, Direct Path will be attempted.
        attempt_direct_path_xds_over_interconnect (Optional[bool]): If set,
            DirectPath over Cloud Interconnect will be attempted using standard
            TLS credentials and ``?force-xds`` C2P target resolution. If None
            (default), the setting is resolved from the
            ``GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT``
            environment variable.
        kwargs: Additional key-word args passed to the channel creation function.

    Returns:
        tuple[str, grpc.ChannelCredentials, dict]: A tuple containing the resolved
            target, composite credentials, and kwargs.

    Raises:
        google.api_core.DuplicateCredentialArgs: If both a credentials object
            and credentials_file are passed.
        ValueError: If `ssl_credentials` is set and `attempt_direct_path` is
            set to `True` without `attempt_direct_path_xds_over_interconnect`.
    """
    if attempt_direct_path or attempt_direct_path_xds_over_interconnect is not None:
        use_dp_interconnect = _resolve_direct_path_interconnect(
            attempt_direct_path_xds_over_interconnect
        )
    else:
        use_dp_interconnect = False

    # If `ssl_credentials` is set and `attempt_direct_path` is set to `True`,
    # raise ValueError as this is not yet supported for GCE ALTS DirectPath.
    # See https://github.com/googleapis/python-api-core/issues/590
    if ssl_credentials and attempt_direct_path and not use_dp_interconnect:
        raise ValueError("Using ssl_credentials with Direct Path is not supported")

    if use_dp_interconnect and ssl_credentials is None:
        ssl_credentials = grpc.ssl_channel_credentials()

    composite_credentials = _create_composite_credentials(
        credentials=credentials,
        credentials_file=credentials_file,
        default_scopes=default_scopes,
        scopes=scopes,
        ssl_credentials=ssl_credentials,
        quota_project_id=quota_project_id,
        default_host=default_host,
    )

    if use_dp_interconnect:
        authority = _extract_direct_path_authority(target)
        if authority:
            existing_options = tuple(kwargs.get("options") or ())
            option_keys = {opt[0] for opt in existing_options}
            if (
                "grpc.ssl_target_name_override" not in option_keys
                and "grpc.default_authority" not in option_keys
            ):
                kwargs["options"] = existing_options + (
                    ("grpc.default_authority", authority),
                )

    if attempt_direct_path or use_dp_interconnect:
        target = _modify_target_for_direct_path(
            target,
            attempt_direct_path_xds_over_interconnect=use_dp_interconnect,
        )
    else:
        target = _canonicalize_non_direct_path_target(target)

    return target, composite_credentials, kwargs


def _should_use_client_cert() -> bool:
    """Return whether ambient mTLS client certificates are enabled in google-auth."""
    try:
        from google.auth.transport.mtls import should_use_client_cert
    except ImportError:
        return False
    return bool(should_use_client_cert())


def _get_mtls_cert_manager_class():
    """Return google-auth's ``_MtlsCertManager`` class if installed, else ``None``."""
    try:
        from google.auth.transport._mtls_helper import _MtlsCertManager
    except ImportError:
        return None
    return _MtlsCertManager


def _fallback_mtls_ssl_credentials(
    client_cert_source: Optional[Callable[[], Tuple[bytes, bytes]]],
) -> Optional[grpc.ChannelCredentials]:
    """Build static SSL credentials when google-auth lacks ``_MtlsCertManager``."""
    ssl_credentials = None
    if client_cert_source is not None:
        cert, key = client_cert_source()
        ssl_credentials = grpc.ssl_channel_credentials(
            certificate_chain=cert, private_key=key
        )
    else:
        ssl_creds = google.auth.transport.grpc.SslCredentials()
        if ssl_creds.is_mtls:
            ssl_credentials = ssl_creds.ssl_credentials
    if ssl_credentials is not None:
        _LOGGER.warning(
            "mTLS certificate rotation is unavailable with the installed "
            "version of google-auth. Upgrade google-auth to enable automatic "
            "client certificate rotation."
        )
    return ssl_credentials


def _create_rotating_channel(
    target,
    cert_manager,
    credentials=None,
    credentials_file=None,
    scopes=None,
    default_scopes=None,
    quota_project_id=None,
    default_host=None,
    compression=None,
    **kwargs,
) -> "_RotatingGrpcChannel":
    """Create a channel that rebuilds itself with the manager's current certificate."""
    google_auth_credentials = _create_call_credentials(
        credentials=credentials,
        credentials_file=credentials_file,
        default_scopes=default_scopes,
        scopes=scopes,
        quota_project_id=quota_project_id,
        default_host=default_host,
        cert_manager=cert_manager,
    )
    target = _canonicalize_non_direct_path_target(target)

    def channel_factory() -> grpc.Channel:
        cert_bytes, key_bytes, _ = cert_manager.get_credential_snapshot()
        ssl_credentials = grpc.ssl_channel_credentials(
            certificate_chain=cert_bytes, private_key=key_bytes
        )
        return grpc.secure_channel(
            target,
            grpc.composite_channel_credentials(
                ssl_credentials, google_auth_credentials
            ),
            compression=compression,
            **kwargs,
        )

    return _RotatingGrpcChannel(channel_factory, cert_manager=cert_manager)


def create_channel(
    target,
    credentials=None,
    scopes=None,
    ssl_credentials=None,
    credentials_file=None,
    quota_project_id=None,
    default_scopes=None,
    default_host=None,
    compression=None,
    attempt_direct_path: Optional[bool] = False,
    attempt_direct_path_xds_over_interconnect: Optional[bool] = None,
    client_cert_source: Optional[Callable[[], Tuple[bytes, bytes]]] = None,
    support_mtls_channel_rotation: bool = True,
    **kwargs,
):
    """Create a secure channel with credentials.

    Args:
        target (str): The target service address in the format 'hostname:port'.
        credentials (google.auth.credentials.Credentials): The credentials. If
            not specified, then this function will attempt to ascertain the
            credentials from the environment using :func:`google.auth.default`.
        scopes (Sequence[str]): A optional list of scopes needed for this
            service. These are only used when credentials are not specified and
            are passed to :func:`google.auth.default`.
        ssl_credentials (grpc.ChannelCredentials): Optional SSL channel
            credentials. This can be used to specify different certificates.
        credentials_file (str): A file with credentials that can be loaded with
            :func:`google.auth.load_credentials_from_file`. This argument is
            mutually exclusive with credentials.

            .. warning::
                Important: If you accept a credential configuration (credential JSON/File/Stream)
                from an external source for authentication to Google Cloud Platform, you must
                validate it before providing it to any Google API or client library. Providing an
                unvalidated credential configuration to Google APIs or libraries can compromise
                the security of your systems and data. For more information, refer to
                `Validate credential configurations from external sources`_.

            .. _Validate credential configurations from external sources:

            https://cloud.google.com/docs/authentication/external/externally-sourced-credentials
        quota_project_id (str): An optional project to use for billing and quota.
        default_scopes (Sequence[str]): Default scopes passed by a Google client
            library. Use 'scopes' for user-defined scopes.
        default_host (str): The default endpoint. e.g., "pubsub.googleapis.com".
        compression (grpc.Compression): An optional value indicating the
            compression method to be used over the lifetime of the channel.
        attempt_direct_path (Optional[bool]): If set, Direct Path will be attempted
            when the request is made. Direct Path is only available within a Google
            Compute Engine (GCE) environment and provides a proxyless connection
            which increases the available throughput, reduces latency, and increases
            reliability. Note:

            - This argument should only be set in a GCE environment and for Services
              that are known to support Direct Path.
            - If this argument is set outside of GCE, then this request will fail
              unless the back-end service happens to have configured fall-back to DNS.
            - If the request causes a `ServiceUnavailable` response, it is recommended
              that the client repeat the request with `attempt_direct_path` set to
              `False` as the Service may not support Direct Path.
            - Using `ssl_credentials` or `client_cert_source` with
              `attempt_direct_path` set to `True` will result in `ValueError` as
              this combination is not yet supported.
        attempt_direct_path_xds_over_interconnect (Optional[bool]): If set,
            DirectPath over Cloud Interconnect will be attempted using standard
            TLS credentials and ``?force-xds`` C2P target resolution. If None
            (default), the setting is resolved from the
            ``GOOGLE_CLOUD_ENABLE_DIRECT_PATH_XDS_OVER_INTERCONNECT``
            environment variable.
        client_cert_source (Optional[Callable[[], Tuple[bytes, bytes]]]): Optional
            callback returning ``(cert_bytes, key_bytes)`` in PEM format for mutual
            TLS. Ignored when ``ssl_credentials`` is explicitly provided or
            DirectPath over Cloud Interconnect is enabled. When both
            ``ssl_credentials`` and ``client_cert_source`` are ``None`` and
            ``support_mtls_channel_rotation`` is ``True``, client certificates may
            still be loaded from the environment if enabled in ``google-auth``.
        support_mtls_channel_rotation (bool): Whether to wrap mutual TLS channels
            for automatic client certificate rotation. Defaults to ``True``. Set to
            ``False`` to bypass the rotation wrapper and return a plain
            :class:`grpc.Channel`.

        kwargs: Additional key-word args passed to
            :func:`grpc.secure_channel`.

    Returns:
        grpc.Channel: The created channel.

    Raises:
        google.api_core.DuplicateCredentialArgs: If both a credentials object
            and credentials_file are passed.
        google.auth.exceptions.MutualTLSChannelError: If loading or validating
            the initial client certificate fails (exceptions raised directly by
            a caller-supplied ``client_cert_source`` propagate unchanged).
        ValueError: If `ssl_credentials` or `client_cert_source` is set and
            `attempt_direct_path` is set to `True` without
            `attempt_direct_path_xds_over_interconnect`.
    """
    use_dp_interconnect = (
        _resolve_direct_path_interconnect(attempt_direct_path_xds_over_interconnect)
        if attempt_direct_path or attempt_direct_path_xds_over_interconnect is not None
        else False
    )

    if attempt_direct_path and not use_dp_interconnect:
        if not ssl_credentials and client_cert_source is not None:
            raise ValueError(
                "Using client_cert_source with Direct Path is not supported"
            )
    elif not use_dp_interconnect and ssl_credentials is None:
        if not support_mtls_channel_rotation:
            if client_cert_source is not None:
                cert, key = client_cert_source()
                ssl_credentials = grpc.ssl_channel_credentials(
                    certificate_chain=cert, private_key=key
                )
        elif client_cert_source is not None or _should_use_client_cert():
            cert_manager_cls = _get_mtls_cert_manager_class()
            if cert_manager_cls is None:
                ssl_credentials = _fallback_mtls_ssl_credentials(client_cert_source)
            else:
                cert_manager = cert_manager_cls(client_cert_source=client_cert_source)
                try:
                    cert_manager.refresh()
                except google.auth.exceptions.ClientCertError as exc:
                    raise google.auth.exceptions.MutualTLSChannelError(exc) from exc

                # With ambient discovery and no default certificate on disk,
                # fall through to a plain TLS channel.
                if cert_manager.generation_id > 0:
                    return _create_rotating_channel(
                        target,
                        cert_manager,
                        credentials=credentials,
                        credentials_file=credentials_file,
                        scopes=scopes,
                        default_scopes=default_scopes,
                        quota_project_id=quota_project_id,
                        default_host=default_host,
                        compression=compression,
                        **kwargs,
                    )

    target, composite_credentials, kwargs = _setup_direct_path_and_credentials(
        target=target,
        credentials=credentials,
        scopes=scopes,
        ssl_credentials=ssl_credentials,
        credentials_file=credentials_file,
        quota_project_id=quota_project_id,
        default_scopes=default_scopes,
        default_host=default_host,
        attempt_direct_path=attempt_direct_path,
        attempt_direct_path_xds_over_interconnect=attempt_direct_path_xds_over_interconnect,
        **kwargs,
    )

    return grpc.secure_channel(
        target, composite_credentials, compression=compression, **kwargs
    )


def _modify_target_for_direct_path(
    target: str,
    attempt_direct_path_xds_over_interconnect: Optional[bool] = False,
) -> str:
    """
    Given a target, return a modified version which is compatible with Direct Path.

    Args:
        target (str): The target service address in the format 'hostname[:port]' or
            'dns://hostname[:port]'.
        attempt_direct_path_xds_over_interconnect (Optional[bool]): Whether to
            append ``?force-xds`` for DirectPath over Cloud Interconnect.

    Returns:
        target (str): The target service address which is converted into a format compatible with Direct Path.
            If the target contains `dns:///` or does not contain `:///`, the target will be converted in
            a format compatible with Direct Path; otherwise the original target will be returned as the
            original target may already denote Direct Path.
    """

    # Strip standard URI scheme prefixes ("dns:///", "https://", "http://") if
    # `attempt_direct_path` is enabled, as the Direct Path prefix `google-c2p:///`
    # will be used instead.
    for scheme_prefix in ("dns:///", "https://", "http://"):
        if target.startswith(scheme_prefix):
            target = target.removeprefix(scheme_prefix)
            break

    direct_path_separator = ":///"
    if direct_path_separator not in target:
        if "?" in target:
            host_part, query_part = target.split("?", 1)
            target_without_port = host_part.split("/")[0].split(":")[0]
            target = (
                f"google-c2p{direct_path_separator}{target_without_port}?{query_part}"
            )
        else:
            target_without_port = target.split("/")[0].split(":")[0]
            # Modify the target to use Direct Path by adding the `google-c2p:///` prefix
            target = f"google-c2p{direct_path_separator}{target_without_port}"

    if attempt_direct_path_xds_over_interconnect and target.startswith(
        "google-c2p:///"
    ):
        if "force-xds" not in target:
            separator = "&" if "?" in target else "?"
            target = f"{target}{separator}force-xds"
    return target


def apply_channel_interceptors(
    channel: grpc.Channel,
    interceptors: (
        Sequence[ClientInterceptor | Callable[[grpc.Channel], grpc.Channel]] | None
    ) = None,
) -> grpc.Channel:
    """Applies client interceptors or channel-intercepting callables to a gRPC channel.

    Executes in reverse order so the first interceptor in the sequence becomes the
    outermost layer on outbound requests and the innermost layer on inbound responses,
    aligning with the behavior of ``grpc.intercept_channel``.

    Args:
        channel (grpc.Channel): The channel to intercept.
        interceptors (Optional[Sequence[Union[ClientInterceptor, Callable[[grpc.Channel], grpc.Channel]]]]):
            Additional interceptors (or callables that apply interceptors) to apply to the gRPC channel.

    Returns:
        grpc.Channel: The intercepted channel, or the original channel if no
            interceptors were provided.

    Raises:
        TypeError: If an item in ``interceptors`` is neither a gRPC ClientInterceptor
            nor a Callable[[Channel], Channel].
    """
    if not interceptors:
        return channel

    modified_channel = channel
    # Reverse the inputs to align with the behavior of grpc.create_channel(*interceptors)
    for interceptor in reversed(list(interceptors)):
        if isinstance(interceptor, _CLIENT_INTERCEPTOR_CLASSES):
            modified_channel = grpc.intercept_channel(modified_channel, interceptor)
        elif callable(interceptor):
            interceptor_callable = cast(
                Callable[[grpc.Channel], grpc.Channel], interceptor
            )
            modified_channel = interceptor_callable(modified_channel)
        else:
            raise TypeError(
                f"Expected ClientInterceptor or Callable[[Channel], Channel], got {type(interceptor).__name__}"
            )

    return modified_channel


_MethodCall = collections.namedtuple(
    "_MethodCall", ("request", "timeout", "metadata", "credentials", "compression")
)

_ChannelRequest = collections.namedtuple("_ChannelRequest", ("method", "request"))


class _CallableStub(object):
    """Stub for the grpc.*MultiCallable interfaces."""

    def __init__(self, method, channel):
        self._method = method
        self._channel = channel
        self.response = None
        """Union[protobuf.Message, Callable[protobuf.Message], exception]:
        The response to give when invoking this callable. If this is a
        callable, it will be invoked with the request protobuf. If it's an
        exception, the exception will be raised when this is invoked.
        """
        self.responses = None
        """Iterator[
            Union[protobuf.Message, Callable[protobuf.Message], exception]]:
        An iterator of responses. If specified, self.response will be populated
        on each invocation by calling ``next(self.responses)``."""
        self.requests = []
        """List[protobuf.Message]: All requests sent to this callable."""
        self.calls = []
        """List[Tuple]: All invocations of this callable. Each tuple is the
        request, timeout, metadata, compression, and credentials."""

    def __call__(
        self, request, timeout=None, metadata=None, credentials=None, compression=None
    ):
        self._channel.requests.append(_ChannelRequest(self._method, request))
        self.calls.append(
            _MethodCall(request, timeout, metadata, credentials, compression)
        )
        self.requests.append(request)

        response = self.response
        if self.responses is not None:
            if response is None:
                response = next(self.responses)
            else:
                raise ValueError(
                    "{method}.response and {method}.responses are mutually "
                    "exclusive.".format(method=self._method)
                )

        if callable(response):
            return response(request)

        if isinstance(response, Exception):
            raise response

        if response is not None:
            return response

        raise ValueError('Method stub for "{}" has no response.'.format(self._method))


def _simplify_method_name(method):
    """Simplifies a gRPC method name.

    When gRPC invokes the channel to create a callable, it gives a full
    method name like "/google.pubsub.v1.Publisher/CreateTopic". This
    returns just the name of the method, in this case "CreateTopic".

    Args:
        method (str): The name of the method.

    Returns:
        str: The simplified name of the method.
    """
    return method.rsplit("/", 1).pop()


class ChannelStub(grpc.Channel):
    """A testing stub for the grpc.Channel interface.

    This can be used to test any client that eventually uses a gRPC channel
    to communicate. By passing in a channel stub, you can configure which
    responses are returned and track which requests are made.

    For example:

    .. code-block:: python

        channel_stub = grpc_helpers.ChannelStub()
        client = FooClient(channel=channel_stub)

        channel_stub.GetFoo.response = foo_pb2.Foo(name='bar')

        foo = client.get_foo(labels=['baz'])

        assert foo.name == 'bar'
        assert channel_stub.GetFoo.requests[0].labels = ['baz']

    Each method on the stub can be accessed and configured on the channel.
    Here's some examples of various configurations:

    .. code-block:: python

        # Return a basic response:

        channel_stub.GetFoo.response = foo_pb2.Foo(name='bar')
        assert client.get_foo().name == 'bar'

        # Raise an exception:
        channel_stub.GetFoo.response = NotFound('...')

        with pytest.raises(NotFound):
            client.get_foo()

        # Use a sequence of responses:
        channel_stub.GetFoo.responses = iter([
            foo_pb2.Foo(name='bar'),
            foo_pb2.Foo(name='baz'),
        ])

        assert client.get_foo().name == 'bar'
        assert client.get_foo().name == 'baz'

        # Use a callable

        def on_get_foo(request):
            return foo_pb2.Foo(name='bar' + request.id)

        channel_stub.GetFoo.response = on_get_foo

        assert client.get_foo(id='123').name == 'bar123'
    """

    def __init__(self, responses=[]):
        self.requests = []
        """Sequence[Tuple[str, protobuf.Message]]: A list of all requests made
        on this channel in order. The tuple is of method name, request
        message."""
        self._method_stubs = {}

    def _stub_for_method(self, method):
        method = _simplify_method_name(method)
        self._method_stubs[method] = _CallableStub(method, self)
        return self._method_stubs[method]

    def __getattr__(self, key):
        try:
            return self._method_stubs[key]
        except KeyError:
            raise AttributeError

    def unary_unary(
        self,
        method,
        request_serializer=None,
        response_deserializer=None,
        _registered_method=False,
    ):
        """grpc.Channel.unary_unary implementation."""
        return self._stub_for_method(method)

    def unary_stream(
        self,
        method,
        request_serializer=None,
        response_deserializer=None,
        _registered_method=False,
    ):
        """grpc.Channel.unary_stream implementation."""
        return self._stub_for_method(method)

    def stream_unary(
        self,
        method,
        request_serializer=None,
        response_deserializer=None,
        _registered_method=False,
    ):
        """grpc.Channel.stream_unary implementation."""
        return self._stub_for_method(method)

    def stream_stream(
        self,
        method,
        request_serializer=None,
        response_deserializer=None,
        _registered_method=False,
    ):
        """grpc.Channel.stream_stream implementation."""
        return self._stub_for_method(method)

    def subscribe(self, callback, try_to_connect=False):
        """grpc.Channel.subscribe implementation."""
        pass

    def unsubscribe(self, callback):
        """grpc.Channel.unsubscribe implementation."""
        pass

    def close(self):
        """grpc.Channel.close implementation."""
        pass


def _rpc_error_code(exc: grpc.RpcError) -> Optional[grpc.StatusCode]:
    code_fn = getattr(exc, "code", None)
    return code_fn() if callable(code_fn) else None


class _RotatingCall(grpc.Call, grpc.Future):
    """Call and Future proxy that runs the rotation check when the call fails."""

    def __init__(
        self,
        rotating_channel: "_RotatingGrpcChannel",
        channel: grpc.Channel,
        call: Any,
        generation: int,
    ) -> None:
        self._rotating_channel = rotating_channel
        # Keep the inner channel alive for the lifetime of this call. With
        # grpcio's single-threaded unary-stream option, nothing else holds a
        # reference to it, and a garbage-collected channel cancels its calls.
        self._channel = channel
        self._call = call
        self._generation = generation
        self._check_lock = threading.Lock()
        self._rotated: Optional[bool] = None

    def _check_rotation(self, code: Optional[grpc.StatusCode]) -> bool:
        # Check at most once per call. result(), code() and the callbacks can
        # all see the same failure, and each check may reload the certificate.
        if code != grpc.StatusCode.UNAUTHENTICATED:
            return False
        with self._check_lock:
            if self._rotated is None:
                self._rotated = self._rotating_channel._rotate_on_unauthenticated(
                    code, self._generation
                )
            return self._rotated

    def __iter__(self) -> "_RotatingCall":
        return self

    def __next__(self) -> Any:
        try:
            return next(self._call)
        except grpc.RpcError as exc:
            self._check_rotation(_rpc_error_code(exc))
            raise

    def cancel(self) -> Any:
        return self._call.cancel()

    def cancelled(self) -> Any:
        return self._call.cancelled()

    def running(self) -> Any:
        return self._call.running()

    def done(self) -> Any:
        return self._call.done()

    def result(self, timeout: Optional[float] = None) -> Any:
        try:
            return self._call.result(timeout=timeout)
        except grpc.RpcError as exc:
            self._check_rotation(_rpc_error_code(exc))
            raise

    def exception(self, timeout: Optional[float] = None) -> Any:
        exc = self._call.exception(timeout=timeout)
        if isinstance(exc, grpc.RpcError):
            self._check_rotation(_rpc_error_code(exc))
        return exc

    def traceback(self, timeout: Optional[float] = None) -> Any:
        return self._call.traceback(timeout=timeout)

    def _check_rotation_from_callback(self) -> None:
        # Callbacks run on grpcio's channel thread, where an exception would
        # skip the caller's callback (and, for add_callback, stop the thread).
        with contextlib.suppress(Exception):
            self._check_rotation(self._call.code())

    def add_done_callback(self, fn: Callable[[Any], None]) -> Any:
        def _done_callback(future: Any) -> None:
            self._check_rotation_from_callback()
            # Pass grpcio's future, not self: bidi recovery needs a grpc.RpcError.
            fn(future)

        return self._call.add_done_callback(_done_callback)

    def add_callback(self, callback: Callable[[], None]) -> Any:
        def _callback() -> None:
            self._check_rotation_from_callback()
            callback()

        # grpcio logs callbacks that raise via their .func attribute, so wrap
        # in a partial to keep that working.
        return self._call.add_callback(functools.partial(_callback))

    def is_active(self) -> Any:
        return self._call.is_active()

    def time_remaining(self) -> Any:
        return self._call.time_remaining()

    def code(self) -> Any:
        status_code = self._call.code()
        self._check_rotation(status_code)
        return status_code

    def details(self) -> Any:
        return self._call.details()

    def debug_error_string(self) -> Any:
        return self._call.debug_error_string()

    def initial_metadata(self) -> Any:
        return self._call.initial_metadata()

    def trailing_metadata(self) -> Any:
        return self._call.trailing_metadata()


class _BaseRotatingMultiCallable:
    """Base helper for MultiCallable proxies bound to a _RotatingGrpcChannel."""

    # Name of the grpc.Channel method that builds the inner multicallable.
    _factory_name: str

    def __init__(
        self,
        rotating_channel: "_RotatingGrpcChannel",
        method: str,
        request_serializer: Optional[Callable] = None,
        response_deserializer: Optional[Callable] = None,
        _registered_method: Optional[bool] = False,
    ) -> None:
        self._rotating_channel = rotating_channel
        self._method = method
        self._request_serializer = request_serializer
        self._response_deserializer = response_deserializer
        self._registered_method = _registered_method

    def _resolve_callable(self) -> Tuple[grpc.Channel, int, Any]:
        rotating = self._rotating_channel
        # grpcio before 1.63 doesn't accept _registered_method, so only pass it
        # when True. GAPIC leaves it False.
        if not self._registered_method:
            channel, generation = rotating._get_active_channel_and_generation()
            factory = getattr(channel, self._factory_name)
            return (
                channel,
                generation,
                factory(
                    self._method, self._request_serializer, self._response_deserializer
                ),
            )
        # grpcio crashes if a registered call handle is requested on a closed
        # channel, so check and register under the lock.
        with rotating._lock:
            if rotating._closed:
                raise ValueError("Cannot invoke RPC on closed channel!")
            rotating._replace_stale_channel_locked()
            channel = rotating._channel
            generation = rotating._channel_generation_id
            factory = getattr(channel, self._factory_name)
            return (
                channel,
                generation,
                factory(
                    self._method,
                    self._request_serializer,
                    self._response_deserializer,
                    _registered_method=True,
                ),
            )


class _RotatingUnaryUnaryMultiCallable(
    _BaseRotatingMultiCallable, grpc.UnaryUnaryMultiCallable
):
    """UnaryUnaryMultiCallable proxy that resolves the active inner channel per call."""

    _factory_name = "unary_unary"

    def __call__(
        self,
        request: Any,
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> Any:
        response, _ = self.with_call(
            request,
            timeout=timeout,
            metadata=metadata,
            credentials=credentials,
            wait_for_ready=wait_for_ready,
            compression=compression,
        )
        return response

    def with_call(
        self,
        request: Any,
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> Tuple[Any, grpc.Call]:
        start_time = time.monotonic()
        _, attempt_gen, inner = self._resolve_callable()
        try:
            return inner.with_call(
                request,
                timeout=timeout,
                metadata=metadata,
                credentials=credentials,
                wait_for_ready=wait_for_ready,
                compression=compression,
            )
        except grpc.RpcError as exc:
            if not self._rotating_channel._rotate_on_unauthenticated(
                _rpc_error_code(exc), attempt_gen
            ):
                raise
            if timeout is not None:
                timeout -= time.monotonic() - start_time
                if timeout <= 0:
                    raise
            _, _, retry_inner = self._resolve_callable()
            return retry_inner.with_call(
                request,
                timeout=timeout,
                metadata=metadata,
                credentials=credentials,
                wait_for_ready=wait_for_ready,
                compression=compression,
            )

    def future(
        self,
        request: Any,
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> _RotatingCall:
        channel, attempt_gen, inner = self._resolve_callable()
        call = inner.future(
            request,
            timeout=timeout,
            metadata=metadata,
            credentials=credentials,
            wait_for_ready=wait_for_ready,
            compression=compression,
        )
        return _RotatingCall(self._rotating_channel, channel, call, attempt_gen)


class _RotatingUnaryStreamMultiCallable(
    _BaseRotatingMultiCallable, grpc.UnaryStreamMultiCallable
):
    """UnaryStreamMultiCallable proxy that resolves the active inner channel per call."""

    _factory_name = "unary_stream"

    def __call__(
        self,
        request: Any,
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> _RotatingCall:
        channel, attempt_gen, inner = self._resolve_callable()
        call = inner(
            request,
            timeout=timeout,
            metadata=metadata,
            credentials=credentials,
            wait_for_ready=wait_for_ready,
            compression=compression,
        )
        return _RotatingCall(self._rotating_channel, channel, call, attempt_gen)


class _RotatingStreamUnaryMultiCallable(
    _BaseRotatingMultiCallable, grpc.StreamUnaryMultiCallable
):
    """StreamUnaryMultiCallable proxy that resolves the active inner channel per call."""

    _factory_name = "stream_unary"

    def __call__(
        self,
        request_iterator: Iterator[Any],
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> Any:
        response, _ = self.with_call(
            request_iterator,
            timeout=timeout,
            metadata=metadata,
            credentials=credentials,
            wait_for_ready=wait_for_ready,
            compression=compression,
        )
        return response

    def with_call(
        self,
        request_iterator: Iterator[Any],
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> Tuple[Any, grpc.Call]:
        _, attempt_gen, inner = self._resolve_callable()
        try:
            return inner.with_call(
                request_iterator,
                timeout=timeout,
                metadata=metadata,
                credentials=credentials,
                wait_for_ready=wait_for_ready,
                compression=compression,
            )
        except grpc.RpcError as exc:
            self._rotating_channel._rotate_on_unauthenticated(
                _rpc_error_code(exc), attempt_gen
            )
            raise

    def future(
        self,
        request_iterator: Iterator[Any],
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> _RotatingCall:
        channel, attempt_gen, inner = self._resolve_callable()
        call = inner.future(
            request_iterator,
            timeout=timeout,
            metadata=metadata,
            credentials=credentials,
            wait_for_ready=wait_for_ready,
            compression=compression,
        )
        return _RotatingCall(self._rotating_channel, channel, call, attempt_gen)


class _RotatingStreamStreamMultiCallable(
    _BaseRotatingMultiCallable, grpc.StreamStreamMultiCallable
):
    """StreamStreamMultiCallable proxy that resolves the active inner channel per call."""

    _factory_name = "stream_stream"

    def __call__(
        self,
        request_iterator: Iterator[Any],
        timeout: Optional[float] = None,
        metadata: Optional[Any] = None,
        credentials: Optional[grpc.CallCredentials] = None,
        wait_for_ready: Optional[bool] = None,
        compression: Optional[grpc.Compression] = None,
    ) -> _RotatingCall:
        channel, attempt_gen, inner = self._resolve_callable()
        call = inner(
            request_iterator,
            timeout=timeout,
            metadata=metadata,
            credentials=credentials,
            wait_for_ready=wait_for_ready,
            compression=compression,
        )
        return _RotatingCall(self._rotating_channel, channel, call, attempt_gen)


class _RotatingGrpcChannel(grpc.Channel):
    """A gRPC channel wrapper that supports swapping the underlying channel.

    Supports both mTLS client certificate rotation (when ``cert_manager`` is
    provided) and caller-driven channel replacement via :meth:`create_channel`
    and :meth:`swap_channel` (when ``cert_manager`` is ``None``).
    """

    def __init__(
        self,
        channel_factory: Callable[[], grpc.Channel],
        cert_manager: Optional[Any] = None,
    ) -> None:
        self._channel_factory = channel_factory
        self._cert_manager = cert_manager
        self._lock = threading.Lock()
        self._subscribers: List[
            Tuple[Callable[[grpc.ChannelConnectivity], None], bool]
        ] = []
        # Certificate generation of each channel returned by create_channel().
        self._created_generations: "weakref.WeakKeyDictionary[grpc.Channel, int]" = (
            weakref.WeakKeyDictionary()
        )
        self._closed = False
        self._channel, self._channel_generation_id = self._build_channel()

    @property
    def channel(self) -> grpc.Channel:
        """Return the active inner gRPC channel."""
        return self._channel

    def _current_generation(self) -> int:
        return self._cert_manager.generation_id if self._cert_manager is not None else 0

    def _build_channel(self) -> Tuple[grpc.Channel, int]:
        # Read the generation before building, so a channel built mid-rotation
        # is tagged with the older generation and replaced on the next check.
        generation = self._current_generation()
        return self._channel_factory(), generation

    def create_channel(self) -> grpc.Channel:
        """Create a fresh inner gRPC channel using ``channel_factory``.

        The channel is not installed. Pass it to :meth:`swap_channel` to make
        it active.

        Returns:
            grpc.Channel: The new channel, not yet installed.

        Raises:
            ValueError: If the channel was closed.
        """
        with self._lock:
            if self._closed:
                raise ValueError("Cannot create an inner channel after close().")
        channel, generation = self._build_channel()
        with self._lock:
            if not self._closed:
                self._created_generations[channel] = generation
                return channel
        channel.close()
        raise ValueError("Cannot create an inner channel after close().")

    def _install_channel_locked(
        self, new_channel: grpc.Channel, generation: int
    ) -> grpc.Channel:
        old_channel = self._channel
        for callback, try_to_connect in self._subscribers:
            old_channel.unsubscribe(callback)
            new_channel.subscribe(callback, try_to_connect=try_to_connect)
        # Write the channel before its generation. Callers read them without
        # the lock in the opposite order, and the generation never goes down,
        # so they never pair a channel with a newer generation than the one it
        # was built with.
        self._channel = new_channel
        self._channel_generation_id = generation
        return old_channel

    def swap_channel(self, new_channel: Optional[grpc.Channel] = None) -> grpc.Channel:
        """Replace the active inner channel and return the previous channel.

        The previous channel is not closed, so calls running on it can finish.

        Args:
            new_channel (Optional[grpc.Channel]): The channel to install,
                usually one returned by :meth:`create_channel`. If it was
                created before the latest certificate rotation, it is closed
                and a new channel is built instead. A channel that did not
                come from :meth:`create_channel` is assumed to use the current
                certificate. If ``None``, a new channel is built.

        Returns:
            grpc.Channel: The previous inner channel.

        Raises:
            ValueError: If the channel was closed.
        """
        stale_channel: Optional[grpc.Channel] = None
        with self._lock:
            if self._closed:
                raise ValueError("Cannot swap the inner channel after close().")
            current = self._current_generation()
            if new_channel is None:
                new_channel, generation = self._build_channel()
            else:
                generation = self._created_generations.get(new_channel, current)
                if generation < current:
                    stale_channel = new_channel
                    new_channel, generation = self._build_channel()
                    self._created_generations.pop(stale_channel, None)
                else:
                    self._created_generations.pop(new_channel, None)
            old_channel = self._install_channel_locked(new_channel, generation)
        if stale_channel is not None:
            stale_channel.close()
        return old_channel

    def _replace_stale_channel_locked(self) -> bool:
        """Install a channel built with the current certificate if needed.

        Returns ``False`` if the channel was closed.
        """
        if self._closed:
            return False
        if self._current_generation() > self._channel_generation_id:
            self._install_channel_locked(*self._build_channel())
        return True

    def _get_active_channel_and_generation(self) -> Tuple[grpc.Channel, int]:
        gen = self._channel_generation_id
        channel = self._channel
        if self._current_generation() <= gen:
            return channel, gen
        with self._lock:
            self._replace_stale_channel_locked()
            return self._channel, self._channel_generation_id

    def _rotate_on_unauthenticated(
        self, code: Optional[grpc.StatusCode], attempt_gen: int
    ) -> bool:
        """Swap channels if a call failed because the certificate rotated.

        Returns ``True`` if the certificate generation advanced past
        ``attempt_gen`` and the channel is still open, meaning the call can be
        retried on the active channel.
        """
        if (
            code != grpc.StatusCode.UNAUTHENTICATED
            or self._cert_manager is None
            or self._closed
        ):
            return False
        try:
            if self._cert_manager.generation_id <= attempt_gen:
                self._cert_manager.refresh(expected_generation=attempt_gen)
                if self._cert_manager.generation_id <= attempt_gen:
                    return False
            with self._lock:
                return self._replace_stale_channel_locked()
        except Exception:
            _LOGGER.debug(
                "Reactive channel rotation failed; will retry on next RPC.",
                exc_info=True,
            )
            return False

    def unary_unary(
        self,
        method: str,
        request_serializer: Optional[Callable] = None,
        response_deserializer: Optional[Callable] = None,
        _registered_method: Optional[bool] = False,
    ) -> grpc.UnaryUnaryMultiCallable:
        return _RotatingUnaryUnaryMultiCallable(
            self,
            method,
            request_serializer,
            response_deserializer,
            _registered_method,
        )

    def unary_stream(
        self,
        method: str,
        request_serializer: Optional[Callable] = None,
        response_deserializer: Optional[Callable] = None,
        _registered_method: Optional[bool] = False,
    ) -> grpc.UnaryStreamMultiCallable:
        return _RotatingUnaryStreamMultiCallable(
            self,
            method,
            request_serializer,
            response_deserializer,
            _registered_method,
        )

    def stream_unary(
        self,
        method: str,
        request_serializer: Optional[Callable] = None,
        response_deserializer: Optional[Callable] = None,
        _registered_method: Optional[bool] = False,
    ) -> grpc.StreamUnaryMultiCallable:
        return _RotatingStreamUnaryMultiCallable(
            self,
            method,
            request_serializer,
            response_deserializer,
            _registered_method,
        )

    def stream_stream(
        self,
        method: str,
        request_serializer: Optional[Callable] = None,
        response_deserializer: Optional[Callable] = None,
        _registered_method: Optional[bool] = False,
    ) -> grpc.StreamStreamMultiCallable:
        return _RotatingStreamStreamMultiCallable(
            self,
            method,
            request_serializer,
            response_deserializer,
            _registered_method,
        )

    def subscribe(
        self,
        callback: Callable[[grpc.ChannelConnectivity], None],
        try_to_connect: bool = False,
    ) -> None:
        with self._lock:
            if self._closed:
                return
            self._channel.subscribe(callback, try_to_connect=try_to_connect)
            self._subscribers.append((callback, try_to_connect))

    def unsubscribe(self, callback: Callable[[grpc.ChannelConnectivity], None]) -> None:
        with self._lock:
            for index, (subscribed_cb, _) in enumerate(self._subscribers):
                if subscribed_cb == callback:
                    self._subscribers.pop(index)
                    break
            self._channel.unsubscribe(callback)

    def close(self) -> None:
        """Close the active inner channel and stop building new ones.

        Calls still running on channels that were replaced by a swap are not
        cancelled. They finish on their own.
        """
        with self._lock:
            self._closed = True
            self._subscribers.clear()
            self._channel.close()

    def __enter__(self) -> "_RotatingGrpcChannel":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> Literal[False]:
        self.close()
        return False

    def __getattr__(self, name: str) -> Any:
        # Only reached when normal lookup fails. If _channel itself is missing
        # (copy.copy, unpickling, or a failed __init__), stop here instead of
        # recursing.
        if name == "_channel":
            raise AttributeError(name)
        return getattr(self._channel, name)
