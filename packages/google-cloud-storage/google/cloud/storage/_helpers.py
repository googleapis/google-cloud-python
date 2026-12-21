# Copyright 2014 Google LLC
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

"""Helper functions for Cloud Storage utility classes.

These are *not* part of the API.
"""

import base64
import datetime
import logging
import os
import re
import secrets
import sys
from collections.abc import Mapping
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from hashlib import md5
from typing import Any
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

import google.auth.credentials
from google.api_core import client_options as client_options_lib
from google.api_core import exceptions as api_exceptions
from google.api_core import universe
from google.auth import environment_vars
from google.auth import exceptions as auth_exceptions
from google.cloud.exceptions import NotFound

from google.cloud.storage import _opentelemetry_metrics, _opentelemetry_tracing
from google.cloud.storage.constants import _DEFAULT_TIMEOUT
from google.cloud.storage.retry import (
    DEFAULT_RETRY,
    DEFAULT_RETRY_IF_METAGENERATION_SPECIFIED,
)

# Kept as a patch point for unit tests.
_base_create_trace_span = None

_logger = logging.getLogger(__name__)

_SUPPRESS_INTERNAL_METRICS = ContextVar("_gcs_suppress_internal_metrics", default=False)
_SUPPRESS_BODY_SIZE = ContextVar("_gcs_suppress_body_size", default=False)
_LIST_METRICS_CONTEXT = ContextVar("_gcs_list_metrics_context", default=None)
_CLIENT_METHOD_OVERRIDE = ContextVar("_gcs_client_method_override", default=None)
_ACTIVE_METRICS_RECORDER = ContextVar("_gcs_active_metrics_recorder", default=None)


def _resolve_operation_client(obj, client=None):
    """Best-effort resolution of a client instance without raising if unbound."""
    if client is not None:
        return client
    try:
        return obj.client
    except Exception:
        return getattr(obj, "_client", None)


@contextmanager
def _suppress_internal_metrics():
    """Suppresses all GCS standard metrics within internal background/cleanup calls."""
    token = _SUPPRESS_INTERNAL_METRICS.set(True)
    try:
        yield
    finally:
        _SUPPRESS_INTERNAL_METRICS.reset(token)


@contextmanager
def _suppress_body_size():
    """Suppresses per-chunk body-size emission while keeping TTFB/attempts active."""
    token = _SUPPRESS_BODY_SIZE.set(True)
    try:
        yield
    finally:
        _SUPPRESS_BODY_SIZE.reset(token)


@contextmanager
def _list_metrics_context(client_method, operation):
    """Propagates outermost list Veneer attribution into ``Client._list_resource``."""
    if _LIST_METRICS_CONTEXT.get() is not None:
        yield
        return
    token = _LIST_METRICS_CONTEXT.set((client_method, operation))
    try:
        yield
    finally:
        _LIST_METRICS_CONTEXT.reset(token)


@contextmanager
def _client_method_override(client_method):
    """Overrides ``gcp.client.method`` for outermost composite helpers (e.g. ``transfer_manager``)."""
    if _CLIENT_METHOD_OVERRIDE.get() is not None:
        yield
        return
    token = _CLIENT_METHOD_OVERRIDE.set(client_method)
    try:
        yield
    finally:
        _CLIENT_METHOD_OVERRIDE.reset(token)


_NON_BATCHABLE_OPERATIONS = frozenset(
    {"Batch", "ReadObject", "WriteObject", "StartResumableWrite"}
)


def _record_primary_exception(exc, cleanup_exc):
    """Pins ``exc`` on the active root operation when ``cleanup_exc`` escapes."""
    op = _opentelemetry_metrics.get_current_operation()
    if op is not None:
        prev_cleanup = getattr(op, "_pinned_cleanup_exc", None)
        if prev_cleanup is None or not any(
            item is prev_cleanup
            for item in _opentelemetry_metrics._iter_exception_chain(cleanup_exc)
        ):
            op._pinned_exc = exc
            op._pinned_cleanup_exc = cleanup_exc


@contextmanager
def _start_storage_operation(client, client_method, operation):
    """Starts a logical GCS standard metrics operation if enabled on ``client``."""
    if _SUPPRESS_INTERNAL_METRICS.get():
        yield None
        return

    recorder = _opentelemetry_metrics.get_active_recorder(client)
    if recorder is None:
        yield None
        return

    current_batch = getattr(client, "current_batch", None)
    if (
        operation not in _NON_BATCHABLE_OPERATIONS
        and getattr(current_batch, "_IS_BATCH", False) is True
    ):
        yield None
        return

    effective_method = _CLIENT_METHOD_OVERRIDE.get() or client_method
    is_root = _opentelemetry_metrics.get_current_operation() is None
    op_cm = _opentelemetry_metrics.start_operation(
        recorder=recorder,
        client_method=effective_method,
        operation=operation,
    )
    state = op_cm.__enter__()
    rec_token = _ACTIVE_METRICS_RECORDER.set(recorder)
    exc_info = (None, None, None)
    try:
        yield state
    except BaseException as exc:
        metric_exc = exc
        if is_root:
            pinned = getattr(state, "_pinned_exc", None)
            cleanup_exc = getattr(state, "_pinned_cleanup_exc", None)
            if pinned is not None and any(
                item is cleanup_exc
                for item in _opentelemetry_metrics._iter_exception_chain(exc)
            ):
                metric_exc = pinned
        exc_info = (type(metric_exc), metric_exc, metric_exc.__traceback__)
        raise
    finally:
        try:
            op_cm.__exit__(*exc_info)
        except Exception as exc:
            _logger.debug("Failed to record storage operation metrics: %s", exc)
        finally:
            _ACTIVE_METRICS_RECORDER.reset(rec_token)


@contextmanager
def _bind_suboperation_context(client, client_method, operation):
    """Binds parent operation attribution without emitting a nested logical operation.

    Used by streaming file I/O (``BlobReader``/``BlobWriter``) and concurrent
    ``transfer_manager`` chunk workers so physical HTTP attempts and TTFB carry
    the parent ``gcp.storage.operation`` while per-chunk logical operations and
    body sizes are suppressed.
    """
    if _SUPPRESS_INTERNAL_METRICS.get():
        yield None
        return

    recorder = _opentelemetry_metrics.get_active_recorder(client)
    if recorder is None:
        yield None
        return

    resolved_op = _opentelemetry_metrics.normalize_logical_operation(operation)
    resolved_rpc = _opentelemetry_metrics.resolve_rpc_method(
        resolved_op, rpc_method=operation
    )
    op_state = _opentelemetry_metrics._OperationState(
        client_method=client_method,
        operation=resolved_op,
        rpc_method=resolved_rpc,
        suppressed=False,
    )
    op_token = _opentelemetry_metrics._OP_STATE.set(op_state)
    rec_token = _ACTIVE_METRICS_RECORDER.set(recorder)
    body_token = _SUPPRESS_BODY_SIZE.set(True)
    try:
        yield op_state
    finally:
        op_state.finished = True
        _SUPPRESS_BODY_SIZE.reset(body_token)
        _ACTIVE_METRICS_RECORDER.reset(rec_token)
        _opentelemetry_metrics._OP_STATE.reset(op_token)


STORAGE_EMULATOR_ENV_VAR = "STORAGE_EMULATOR_HOST"  # Despite name, includes scheme.
"""Environment variable defining host for Storage emulator."""

_API_ENDPOINT_OVERRIDE_ENV_VAR = "API_ENDPOINT_OVERRIDE"  # Includes scheme.
"""This is an experimental configuration variable. Use api_endpoint instead."""

_API_VERSION_OVERRIDE_ENV_VAR = "API_VERSION_OVERRIDE"
"""This is an experimental configuration variable used for internal testing."""

_DEFAULT_UNIVERSE_DOMAIN = "googleapis.com"

_UNIVERSE_DOMAIN_ENV_VAR = "GOOGLE_CLOUD_UNIVERSE_DOMAIN"
"""Environment variable defining the universe domain."""

_STORAGE_HOST_TEMPLATE = "storage.{universe_domain}"

_TRUE_DEFAULT_STORAGE_HOST = _STORAGE_HOST_TEMPLATE.format(
    universe_domain=_DEFAULT_UNIVERSE_DOMAIN
)

_DEFAULT_SCHEME = "https://"

_API_VERSION = os.getenv(_API_VERSION_OVERRIDE_ENV_VAR, "v1")
"""API version of the default storage host"""

# etag match parameters in snake case and equivalent header
_ETAG_MATCH_PARAMETERS = (
    ("if_etag_match", "If-Match"),
    ("if_etag_not_match", "If-None-Match"),
)

# generation match parameters in camel and snake cases
_GENERATION_MATCH_PARAMETERS = (
    ("if_generation_match", "ifGenerationMatch"),
    ("if_generation_not_match", "ifGenerationNotMatch"),
    ("if_metageneration_match", "ifMetagenerationMatch"),
    ("if_metageneration_not_match", "ifMetagenerationNotMatch"),
    ("if_source_generation_match", "ifSourceGenerationMatch"),
    ("if_source_generation_not_match", "ifSourceGenerationNotMatch"),
    ("if_source_metageneration_match", "ifSourceMetagenerationMatch"),
    ("if_source_metageneration_not_match", "ifSourceMetagenerationNotMatch"),
)

# _NOW() returns the current local date and time.
# It is preferred to use timezone-aware datetimes _NOW(_UTC),
# which returns the current UTC date and time.
_NOW = datetime.datetime.now
_UTC = datetime.timezone.utc


def _get_storage_emulator_override():
    return os.environ.get(STORAGE_EMULATOR_ENV_VAR, None)


def _get_default_storage_base_url():
    return os.getenv(
        _API_ENDPOINT_OVERRIDE_ENV_VAR, _DEFAULT_SCHEME + _TRUE_DEFAULT_STORAGE_HOST
    )


def _get_api_endpoint_override():
    """This is an experimental configuration variable. Use api_endpoint instead."""
    if _get_default_storage_base_url() != _DEFAULT_SCHEME + _TRUE_DEFAULT_STORAGE_HOST:
        return _get_default_storage_base_url()
    return None


# TODO(universe-domain): Replace with google.api_core.universe.resolve_client_universe
# once minimum allowed google-api-core version exceeds 2.44.0.
# Tracked in b/592414616 and
# https://github.com/googleapis/google-cloud-python/issues/19297.
def _resolve_client_universe(
    client_options: client_options_lib.ClientOptions | Mapping[str, Any] | None = None,
) -> str:
    """Resolve a client's universe domain from ``client_options`` or the environment.

    Follows AIP-4113 precedence: ``client_options.universe_domain``, then
    ``GOOGLE_CLOUD_UNIVERSE_DOMAIN``, then ``"googleapis.com"``.

    Args:
        client_options: Optional ``ClientOptions`` instance or mapping passed to
            ``Client.__init__``. If ``None``, falls back to
            ``GOOGLE_CLOUD_UNIVERSE_DOMAIN`` and then ``"googleapis.com"``.

    Returns:
        The resolved universe domain string, without surrounding whitespace.

    Raises:
        google.api_core.universe.EmptyUniverseError: If the configured universe
            domain is empty or contains only whitespace.
        TypeError: If ``client_options`` is not a ``ClientOptions`` instance,
            ``Mapping``, or ``None``.
    """
    if client_options is None:
        options_universe = None
    elif isinstance(client_options, Mapping):
        options_universe = client_options.get("universe_domain")
    elif isinstance(client_options, client_options_lib.ClientOptions):
        options_universe = client_options.universe_domain
    else:
        raise TypeError(
            "client_options must be a ClientOptions instance, Mapping, or None; "
            f"got {type(client_options).__name__}"
        )
    # Older google-api-core releases return the value with its surrounding
    # whitespace, so strip it here.
    return universe.determine_domain(
        options_universe,
        os.getenv(_UNIVERSE_DOMAIN_ENV_VAR),
    ).strip()


# TODO(https://github.com/googleapis/google-cloud-python/issues/19297): Replace with
# google.auth._helpers.validate_universe_domain once minimum allowed google-auth
# version exceeds 2.63.1.
_UNIVERSE_DOMAIN_RE = re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*")


def _validate_universe_domain(universe_domain: Any) -> None:
    """Validates that ``universe_domain`` is a valid non-empty domain string.

    The value is not normalized. A value with surrounding whitespace is not
    valid.

    Args:
        universe_domain (Any): The universe domain to validate.

    Raises:
        google.auth.exceptions.InvalidValue: (subclass of ``ValueError``) if
            ``universe_domain`` is not a non-empty ASCII domain string
            (dot-separated labels of letters, digits, hyphens, or underscores).
    """
    if not isinstance(universe_domain, str) or not _UNIVERSE_DOMAIN_RE.fullmatch(
        universe_domain
    ):
        raise auth_exceptions.InvalidValue(
            "Universe domain must be a valid non-empty domain string."
        )


def _validate_signing_credentials_universe_domain(client, credentials, api_endpoint):
    """Checks per-call signing credentials against the client's universe domain.

    The default Storage endpoint of a universe domain accepts a signed URL or
    POST policy only from an identity in that universe domain. This function
    raises when the result targets the default endpoint of the client's
    universe domain and ``credentials`` report a different, non-default
    universe domain.

    It does nothing when the two cannot be compared:

    - ``credentials`` cannot sign, or do not report a universe domain.
    - ``credentials`` report the default universe domain. Credentials also
      report that value when no universe domain was set on them.
    - ``api_endpoint`` is not the default Storage endpoint of the client's
      universe domain, for example a custom endpoint or an emulator.

    :type client: :class:`~google.cloud.storage.client.Client`
    :param client: The client used for the signing call.

    :type credentials: :class:`google.auth.credentials.Signing` or ``NoneType``
    :param credentials: The credentials passed for a single signing call.

    :type api_endpoint: str
    :param api_endpoint: The endpoint used in the signed URL or POST policy.

    :raises ValueError: If ``credentials`` report a non-default universe domain
        that differs from the universe domain of ``client``.
    """
    if not isinstance(credentials, google.auth.credentials.Signing):
        return

    credentials_universe_domain = getattr(credentials, "universe_domain", None)
    if not isinstance(credentials_universe_domain, str):
        return

    if credentials_universe_domain == _DEFAULT_UNIVERSE_DOMAIN:
        return

    client_universe_domain = getattr(client, "universe_domain", None)
    if not isinstance(client_universe_domain, str):
        return

    default_api_endpoint = _DEFAULT_SCHEME + _STORAGE_HOST_TEMPLATE.format(
        universe_domain=client_universe_domain
    )
    if api_endpoint != default_api_endpoint:
        return

    if credentials_universe_domain != client_universe_domain:
        raise ValueError(
            "The universe domain of the signing credentials ({cred_ud}) does "
            "not match the universe domain of the client ({client_ud}). Pass "
            "credentials from the client's universe domain, or configure the "
            "client for the universe domain of the credentials.".format(
                cred_ud=credentials_universe_domain,
                client_ud=client_universe_domain,
            )
        )


def _virtual_hosted_style_base_url(url, bucket, trailing_slash=False):
    """Returns the scheme and netloc sections of the url, with the bucket
    prepended to the netloc.

    Not intended for use with netlocs which include a username and password.
    """
    parsed_url = urlsplit(url)
    new_netloc = f"{bucket}.{parsed_url.netloc}"
    base_url = urlunsplit(
        (parsed_url.scheme, new_netloc, "/" if trailing_slash else "", "", "")
    )
    return base_url


def _get_environ_project():
    return os.getenv(
        environment_vars.PROJECT,
        os.getenv(environment_vars.LEGACY_PROJECT),
    )


def _validate_name(name):
    """Pre-flight ``Bucket`` name validation.

    :type name: str or :data:`NoneType`
    :param name: Proposed bucket name.

    :rtype: str or :data:`NoneType`
    :returns: ``name`` if valid.
    """
    if name is None:
        return

    # The first and last characters must be alphanumeric.
    if not all([name[0].isalnum(), name[-1].isalnum()]):
        raise ValueError("Bucket names must start and end with a number or letter.")
    return name


_BUCKET_METADATA_FETCH_SPAN_NAMES = frozenset(
    (
        "Storage.Client.getBucket",
        "Storage.Client.lookupBucket",
        "Storage.Bucket.reload",
        "Storage.Bucket.exists",
    )
)


class _TraceSpanHelperContext:
    """Context manager supporting both sync and async tracing span creation with bucket metadata."""

    __slots__ = (
        "client",
        "bucket_name",
        "name",
        "attributes",
        "kwargs",
        "_base_cm",
    )

    def __init__(self, client, bucket_name, name, attributes=None, **kwargs):
        self.client = client
        self.bucket_name = bucket_name
        self.name = name
        self.attributes = attributes
        self.kwargs = kwargs
        self._base_cm = None

    def _prepare_base_cm(self):
        span_attrs = dict(self.attributes) if self.attributes else {}
        client = self.client
        bucket_name = self.bucket_name
        name = self.name

        if (
            _opentelemetry_tracing._is_otel_traces_enabled()
            and not _opentelemetry_tracing._is_bucket_metadata_disabled()
            and bucket_name
            and isinstance(bucket_name, str)
            and client is not None
        ):
            cache = getattr(client, "_bucket_metadata_cache", None)
            if cache is not None:
                try:
                    if name in _BUCKET_METADATA_FETCH_SPAN_NAMES:
                        cached = cache.get(bucket_name)
                    else:
                        cached = cache.get_or_queue_fetch(bucket_name)

                    if cached and isinstance(cached, tuple) and len(cached) == 2:
                        dest_id, loc = cached
                        span_attrs["gcp.resource.destination.id"] = dest_id
                        span_attrs["gcp.resource.destination.location"] = loc
                except Exception as e:
                    _logger.debug(
                        f"Failed cache lookup in create_trace_span_helper: {e}"
                    )

        kwargs = self.kwargs
        if "client" not in kwargs and client is not None:
            kwargs = dict(kwargs)
            kwargs["client"] = client

        create_span_fn = (
            _base_create_trace_span
            if _base_create_trace_span is not None
            else _opentelemetry_tracing.create_trace_span
        )
        self._base_cm = create_span_fn(name, attributes=span_attrs, **kwargs)
        return self._base_cm

    def _handle_not_found(self):
        if (
            _opentelemetry_tracing._is_otel_traces_enabled()
            and self.bucket_name
            and isinstance(self.bucket_name, str)
            and self.client is not None
        ):
            cache = getattr(self.client, "_bucket_metadata_cache", None)
            if cache is not None:
                try:
                    cache.check_and_evict(self.bucket_name)
                except Exception as e:
                    _logger.debug(
                        f"Failed cache eviction on 404 in create_trace_span_helper: {e}"
                    )

    def __enter__(self):
        self._prepare_base_cm()
        return self._base_cm.__enter__()

    def __exit__(self, exc_type, exc_val, exc_tb):
        suppressed = False
        if self._base_cm is not None:
            suppressed = bool(self._base_cm.__exit__(exc_type, exc_val, exc_tb))
        if (
            not suppressed
            and exc_val is not None
            and isinstance(exc_val, (NotFound, api_exceptions.NotFound))
        ):
            self._handle_not_found()
        return suppressed

    async def __aenter__(self):
        return self.__enter__()

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return self.__exit__(exc_type, exc_val, exc_tb)


def create_trace_span_helper(client, bucket_name, name, attributes=None, **kwargs):
    if (
        _base_create_trace_span is None
        and not _opentelemetry_tracing._is_otel_traces_enabled()
    ):
        return _opentelemetry_tracing._NOOP_TRACE_SPAN_CONTEXT
    return _TraceSpanHelperContext(
        client, bucket_name, name, attributes=attributes, **kwargs
    )


class _PropertyMixin(object):
    """Abstract mixin for cloud storage classes with associated properties.

    Non-abstract subclasses should implement:
      - path
      - client
      - user_project

    :type name: str
    :param name: The name of the object. Bucket names must start and end with a
                 number or letter.
    """

    _METRICS_CLASS_NAME = None
    _METRICS_GET_OP = None
    _METRICS_UPDATE_OP = None

    def __init__(self, name=None):
        self.name = name
        self._properties = {}
        self._changes = set()

    @property
    def path(self):
        """Abstract getter for the object path."""
        raise NotImplementedError

    @property
    def client(self):
        """Abstract getter for the object client."""
        raise NotImplementedError

    @property
    def user_project(self):
        """Abstract getter for the object user_project."""
        raise NotImplementedError

    def _require_client(self, client):
        """Check client or verify over-ride.

        :type client: :class:`~google.cloud.storage.client.Client` or
                      ``NoneType``
        :param client: the client to use.  If not passed, falls back to the
                       ``client`` stored on the current object.

        :rtype: :class:`google.cloud.storage.client.Client`
        :returns: The client passed in or the currently bound client.
        """
        if client is None:
            client = self.client
        return client

    @contextmanager
    def _create_trace_span(self, name, attributes=None, **kwargs):
        from google.cloud.storage.blob import Blob
        from google.cloud.storage.bucket import Bucket

        if isinstance(self, Bucket):
            client = self.client
            bucket_name = self.name
        elif isinstance(self, Blob):
            bucket = getattr(self, "bucket", None)
            client = (
                getattr(bucket, "client", None)
                if bucket and hasattr(bucket, "client")
                else None
            )
            bucket_name = getattr(bucket, "name", None) if bucket else None
        else:
            client = None
            bucket_name = None

        if callable(bucket_name):
            try:
                bucket_name = bucket_name()
            except Exception as e:
                _logger.debug(
                    f"Failed callable bucket_name resolution in _create_trace_span: {e}"
                )

        client_override = kwargs.pop("client", None)
        active_client = client_override or client

        with create_trace_span_helper(
            active_client, bucket_name, name, attributes=attributes, **kwargs
        ) as span:
            yield span

    def _encryption_headers(self):
        """Return any encryption headers needed to fetch the object.

        .. note::
           Defined here because :meth:`reload` calls it, but this method is
           really only relevant for :class:`~google.cloud.storage.blob.Blob`.

        :rtype: dict
        :returns: a mapping of encryption-related headers.
        """
        return {}

    @property
    def _query_params(self):
        """Default query parameters."""
        params = {}
        if self.user_project is not None:
            params["userProject"] = self.user_project
        return params

    def reload(
        self,
        client=None,
        projection="noAcl",
        if_etag_match=None,
        if_etag_not_match=None,
        if_generation_match=None,
        if_generation_not_match=None,
        if_metageneration_match=None,
        if_metageneration_not_match=None,
        timeout=_DEFAULT_TIMEOUT,
        retry=DEFAULT_RETRY,
        soft_deleted=None,
    ):
        """Reload properties from Cloud Storage.

        If :attr:`user_project` is set, bills the API request to that project.

        :type client: :class:`~google.cloud.storage.client.Client` or
                      ``NoneType``
        :param client: the client to use. If not passed, falls back to the
                       ``client`` stored on the current object.

        :type projection: str
        :param projection: (Optional) If used, must be 'full' or 'noAcl'.
                           Defaults to ``'noAcl'``. Specifies the set of
                           properties to return.

        :type if_etag_match: Union[str, Set[str]]
        :param if_etag_match: (Optional) See :ref:`using-if-etag-match`

        :type if_etag_not_match: Union[str, Set[str]])
        :param if_etag_not_match: (Optional) See :ref:`using-if-etag-not-match`

        :type if_generation_match: long
        :param if_generation_match:
            (Optional) See :ref:`using-if-generation-match`

        :type if_generation_not_match: long
        :param if_generation_not_match:
            (Optional) See :ref:`using-if-generation-not-match`

        :type if_metageneration_match: long
        :param if_metageneration_match:
            (Optional) See :ref:`using-if-metageneration-match`

        :type if_metageneration_not_match: long
        :param if_metageneration_not_match:
            (Optional) See :ref:`using-if-metageneration-not-match`

        :type timeout: float or tuple
        :param timeout:
            (Optional) The amount of time, in seconds, to wait
            for the server response.  See: :ref:`configuring_timeouts`

        :type retry: google.api_core.retry.Retry or google.cloud.storage.retry.ConditionalRetryPolicy
        :param retry:
            (Optional) How to retry the RPC. See: :ref:`configuring_retries`

        :type soft_deleted: bool
        :param soft_deleted:
            (Optional) If True, looks for a soft-deleted object. Will only return
            the object metadata if the object exists and is in a soft-deleted state.
            :attr:`generation` is required to be set on the blob if ``soft_deleted`` is set to True.
            See: https://cloud.google.com/storage/docs/soft-delete
        """
        client = self._require_client(client)
        op_name = self._METRICS_GET_OP
        if op_name is not None:
            cls_name = self._METRICS_CLASS_NAME or type(self).__name__
            op_ctx = _start_storage_operation(
                client, f"storage.{cls_name}.reload", op_name
            )
        else:
            op_ctx = nullcontext()

        with op_ctx:
            query_params = self._query_params
            # Pass only '?projection=noAcl' here because 'acl' and related
            # are handled via custom endpoints.
            query_params["projection"] = projection
            _add_generation_match_parameters(
                query_params,
                if_generation_match=if_generation_match,
                if_generation_not_match=if_generation_not_match,
                if_metageneration_match=if_metageneration_match,
                if_metageneration_not_match=if_metageneration_not_match,
            )
            if soft_deleted is not None:
                query_params["softDeleted"] = soft_deleted
                # Soft delete reload requires a generation, even for targets
                # that don't include them in default query params (buckets).
                query_params["generation"] = self.generation
            headers = self._encryption_headers()
            _add_etag_match_headers(
                headers,
                if_etag_match=if_etag_match,
                if_etag_not_match=if_etag_not_match,
            )
            api_response = client._get_resource(
                self.path,
                query_params=query_params,
                headers=headers,
                timeout=timeout,
                retry=retry,
                _target_object=self,
            )
            self._set_properties(api_response)

    def _patch_property(self, name, value):
        """Update field of this object's properties.

        This method will only update the field provided and will not
        touch the other fields.

        It **will not** reload the properties from the server. The behavior is
        local only and syncing occurs via :meth:`patch`.

        :type name: str
        :param name: The field name to update.

        :type value: object
        :param value: The value being updated.
        """
        self._changes.add(name)
        self._properties[name] = value

    def _set_properties(self, value):
        """Set the properties for the current object.

        :type value: dict or :class:`google.cloud.storage.batch._FutureDict`
        :param value: The properties to be set.
        """
        self._properties = value
        # If the values are reset, the changes must as well.
        self._changes = set()

    def patch(
        self,
        client=None,
        if_generation_match=None,
        if_generation_not_match=None,
        if_metageneration_match=None,
        if_metageneration_not_match=None,
        timeout=_DEFAULT_TIMEOUT,
        retry=DEFAULT_RETRY,
        override_unlocked_retention=False,
    ):
        """Sends all changed properties in a PATCH request.

        Updates the ``_properties`` with the response from the backend.

        If :attr:`user_project` is set, bills the API request to that project.

        :type client: :class:`~google.cloud.storage.client.Client` or
                      ``NoneType``
        :param client: the client to use. If not passed, falls back to the
                       ``client`` stored on the current object.

        :type if_generation_match: long
        :param if_generation_match:
            (Optional) See :ref:`using-if-generation-match`

        :type if_generation_not_match: long
        :param if_generation_not_match:
            (Optional) See :ref:`using-if-generation-not-match`

        :type if_metageneration_match: long
        :param if_metageneration_match:
            (Optional) See :ref:`using-if-metageneration-match`

        :type if_metageneration_not_match: long
        :param if_metageneration_not_match:
            (Optional) See :ref:`using-if-metageneration-not-match`

        :type timeout: float or tuple
        :param timeout:
            (Optional) The amount of time, in seconds, to wait
            for the server response.  See: :ref:`configuring_timeouts`

        :type retry: google.api_core.retry.Retry or google.cloud.storage.retry.ConditionalRetryPolicy
        :param retry:
            (Optional) How to retry the RPC. See: :ref:`configuring_retries`

        :type override_unlocked_retention: bool
        :param override_unlocked_retention:
            (Optional) override_unlocked_retention must be set to True if the operation includes
            a retention property that changes the mode from Unlocked to Locked, reduces the
            retainUntilTime, or removes the retention configuration from the object. See:
            https://cloud.google.com/storage/docs/json_api/v1/objects/patch
        """
        client = self._require_client(client)
        op_name = self._METRICS_UPDATE_OP
        if op_name is not None:
            cls_name = self._METRICS_CLASS_NAME or type(self).__name__
            op_ctx = _start_storage_operation(
                client, f"storage.{cls_name}.patch", op_name
            )
        else:
            op_ctx = nullcontext()

        with op_ctx:
            query_params = self._query_params
            # Pass '?projection=full' here because 'PATCH' documented not
            # to work properly w/ 'noAcl'.
            query_params["projection"] = "full"
            if override_unlocked_retention:
                query_params["overrideUnlockedRetention"] = override_unlocked_retention
            _add_generation_match_parameters(
                query_params,
                if_generation_match=if_generation_match,
                if_generation_not_match=if_generation_not_match,
                if_metageneration_match=if_metageneration_match,
                if_metageneration_not_match=if_metageneration_not_match,
            )
            update_properties = {key: self._properties[key] for key in self._changes}

            # Make the API call.
            api_response = client._patch_resource(
                self.path,
                update_properties,
                query_params=query_params,
                _target_object=self,
                timeout=timeout,
                retry=retry,
            )
            self._set_properties(api_response)

    def update(
        self,
        client=None,
        if_generation_match=None,
        if_generation_not_match=None,
        if_metageneration_match=None,
        if_metageneration_not_match=None,
        timeout=_DEFAULT_TIMEOUT,
        retry=DEFAULT_RETRY_IF_METAGENERATION_SPECIFIED,
        override_unlocked_retention=False,
    ):
        """Sends all properties in a PUT request.

        Updates the ``_properties`` with the response from the backend.

        If :attr:`user_project` is set, bills the API request to that project.

        :type client: :class:`~google.cloud.storage.client.Client` or
                      ``NoneType``
        :param client: the client to use. If not passed, falls back to the
                       ``client`` stored on the current object.

        :type if_generation_match: long
        :param if_generation_match:
            (Optional) See :ref:`using-if-generation-match`

        :type if_generation_not_match: long
        :param if_generation_not_match:
            (Optional) See :ref:`using-if-generation-not-match`

        :type if_metageneration_match: long
        :param if_metageneration_match:
            (Optional) See :ref:`using-if-metageneration-match`

        :type if_metageneration_not_match: long
        :param if_metageneration_not_match:
            (Optional) See :ref:`using-if-metageneration-not-match`

        :type timeout: float or tuple
        :param timeout:
            (Optional) The amount of time, in seconds, to wait
            for the server response.  See: :ref:`configuring_timeouts`

        :type retry: google.api_core.retry.Retry or google.cloud.storage.retry.ConditionalRetryPolicy
        :param retry:
            (Optional) How to retry the RPC. See: :ref:`configuring_retries`

        :type override_unlocked_retention: bool
        :param override_unlocked_retention:
            (Optional) override_unlocked_retention must be set to True if the operation includes
            a retention property that changes the mode from Unlocked to Locked, reduces the
            retainUntilTime, or removes the retention configuration from the object. See:
            https://cloud.google.com/storage/docs/json_api/v1/objects/patch
        """
        client = self._require_client(client)
        op_name = self._METRICS_UPDATE_OP
        if op_name is not None:
            cls_name = self._METRICS_CLASS_NAME or type(self).__name__
            op_ctx = _start_storage_operation(
                client, f"storage.{cls_name}.update", op_name
            )
        else:
            op_ctx = nullcontext()

        with op_ctx:
            query_params = self._query_params
            query_params["projection"] = "full"
            if override_unlocked_retention:
                query_params["overrideUnlockedRetention"] = override_unlocked_retention
            _add_generation_match_parameters(
                query_params,
                if_generation_match=if_generation_match,
                if_generation_not_match=if_generation_not_match,
                if_metageneration_match=if_metageneration_match,
                if_metageneration_not_match=if_metageneration_not_match,
            )

            api_response = client._put_resource(
                self.path,
                self._properties,
                query_params=query_params,
                timeout=timeout,
                retry=retry,
                _target_object=self,
            )
            self._set_properties(api_response)


def _scalar_property(fieldname):
    """Create a property descriptor around the :class:`_PropertyMixin` helpers."""

    def _getter(self):
        """Scalar property getter."""
        return self._properties.get(fieldname)

    def _setter(self, value):
        """Scalar property setter."""
        self._patch_property(fieldname, value)

    return property(_getter, _setter)


def _write_buffer_to_hash(buffer_object, hash_obj, digest_block_size=8192):
    """Read blocks from a buffer and update a hash with them.

    :type buffer_object: bytes buffer
    :param buffer_object: Buffer containing bytes used to update a hash object.

    :type hash_obj: object that implements update
    :param hash_obj: A hash object (MD5 or CRC32-C).

    :type digest_block_size: int
    :param digest_block_size: The block size to write to the hash.
                              Defaults to 8192.
    """
    block = buffer_object.read(digest_block_size)

    while len(block) > 0:
        hash_obj.update(block)
        # Update the block for the next iteration.
        block = buffer_object.read(digest_block_size)


def _base64_md5hash(buffer_object):
    """Get MD5 hash of bytes (as base64).

    :type buffer_object: bytes buffer
    :param buffer_object: Buffer containing bytes used to compute an MD5
                          hash (as base64).

    :rtype: str
    :returns: A base64 encoded digest of the MD5 hash.
    """
    if sys.version_info >= (3, 9):
        hash_obj = md5(usedforsecurity=False)
    else:
        hash_obj = md5()
    _write_buffer_to_hash(buffer_object, hash_obj)
    digest_bytes = hash_obj.digest()
    return base64.b64encode(digest_bytes)


def _add_etag_match_headers(headers, **match_parameters):
    """Add generation match parameters into the given parameters list.

    :type headers: dict
    :param headers: Headers dict.

    :type match_parameters: dict
    :param match_parameters: if*etag*match parameters to add.
    """
    for snakecase_name, header_name in _ETAG_MATCH_PARAMETERS:
        value = match_parameters.get(snakecase_name)

        if value is not None:
            if isinstance(value, str):
                value = [value]
            headers[header_name] = ", ".join(value)


def _add_generation_match_parameters(parameters, **match_parameters):
    """Add generation match parameters into the given parameters list.

    :type parameters: list or dict
    :param parameters: Parameters list or dict.

    :type match_parameters: dict
    :param match_parameters: if*generation*match parameters to add.

    :raises: :exc:`ValueError` if ``parameters`` is not a ``list()``
             or a ``dict()``.
    """
    for snakecase_name, camelcase_name in _GENERATION_MATCH_PARAMETERS:
        value = match_parameters.get(snakecase_name)

        if value is not None:
            if isinstance(parameters, list):
                parameters.append((camelcase_name, value))

            elif isinstance(parameters, dict):
                parameters[camelcase_name] = value

            else:
                raise ValueError(
                    "`parameters` argument should be a dict() or a list()."
                )


def _raise_if_more_than_one_set(**kwargs):
    """Raise ``ValueError`` exception if more than one parameter was set.

    :type error: :exc:`ValueError`
    :param error: Description of which fields were set

    :raises: :class:`~ValueError` containing the fields that were set
    """
    if sum(arg is not None for arg in kwargs.values()) > 1:
        escaped_keys = [f"'{name}'" for name in kwargs.keys()]

        keys_but_last = ", ".join(escaped_keys[:-1])
        last_key = escaped_keys[-1]

        msg = f"Pass at most one of {keys_but_last} and {last_key}"

        raise ValueError(msg)


def _bucket_bound_hostname_url(host, scheme=None):
    """Helper to build bucket bound hostname URL.

    :type host: str
    :param host: Host name.

    :type scheme: str
    :param scheme: (Optional) Web scheme. If passed, use it
                   as a scheme in the result URL.

    :rtype: str
    :returns: A bucket bound hostname URL.
    """
    url_parts = urlsplit(host)
    if url_parts.scheme and url_parts.netloc:
        return host

    return f"{scheme}://{host}"


def _get_invocation_id():
    return "gccl-invocation-id/" + str(uuid4())


def _get_default_headers(
    user_agent,
    content_type="application/json; charset=UTF-8",
    x_upload_content_type=None,
    command=None,
):
    """Get the headers for a request.

    :type user_agent: str
    :param user_agent: The user-agent for requests.

    :type command: str
    :param command:
        (Optional) Information about which interface for the operation was
        used, to be included in the X-Goog-API-Client header. Please leave
        as None unless otherwise directed.

    :rtype: dict
    :returns: The headers to be used for the request.
    """
    x_goog_api_client = f"{user_agent} {_get_invocation_id()}"

    if command:
        x_goog_api_client += f" gccl-gcs-cmd/{command}"

    return {
        "Accept": "application/json",
        "Accept-Encoding": "gzip, deflate",
        "User-Agent": user_agent,
        "x-goog-api-client": x_goog_api_client,
        "content-type": content_type,
        "x-upload-content-type": x_upload_content_type or content_type,
    }


def generate_random_56_bit_integer():
    """Generates a secure 56 bit random integer.


    If 64 bit int is used, sometimes the random int generated is greater than
    max positive value of signed 64 bit int which is 2^63 -1 causing overflow
    issues.

    :rtype: int
    :returns: A secure random 56 bit integer.
    """
    # 7 bytes * 8 bits/byte = 56 bits
    random_bytes = secrets.token_bytes(7)
    # Convert bytes to an integer
    return int.from_bytes(random_bytes, "big")


def _parse_bool_env(name, default=False):
    """Parses a boolean environment variable.

    Raises ValueError if the environment variable is set to an invalid, empty,
    or unrecognized boolean value.
    """
    env_val = os.getenv(name)
    if env_val is None:
        return default
    cleaned = env_val.strip().lower()
    if not cleaned:
        raise ValueError(f"{name} cannot be empty or whitespace-only")
    if cleaned in ("true", "1", "yes", "on"):
        return True
    elif cleaned in ("false", "0", "no", "off"):
        return False
    else:
        raise ValueError(f"Invalid value for {name}: {env_val}")
