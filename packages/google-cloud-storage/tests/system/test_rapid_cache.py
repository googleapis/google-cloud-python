# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""System tests for Rapid Cache management through the Storage Control API.

Usage, from ``packages/google-cloud-storage``:

RUN_RCU_SYSTEM_TESTS=True RCU_CACHE_ZONE=<zone> pytest tests/system/test_rapid_cache.py

The tests create two buckets in the region of ``RCU_CACHE_ZONE``. One bucket
gets a Rapid Cache Ultra cache that most tests share. The other bucket never
gets a cache and is used by the negative tests. ``RCU_BUCKET`` is not used.

``test_disable_rapid_cache`` must stay the last test that uses the shared
cache. The other shared-cache tests skip once the cache is disabled.
"""

import collections
import datetime
import logging
import os
import re
import time

import pytest
from google.api_core import exceptions

from google.cloud.storage._helpers import _parse_bool_env

from . import _helpers

_LOGGER = logging.getLogger(__name__)

pytestmark = pytest.mark.skipif(
    not _parse_bool_env("RUN_RCU_SYSTEM_TESTS", default=False),
    reason=(
        "Rapid Cache management system tests need to be explicitly enabled "
        "with RUN_RCU_SYSTEM_TESTS=True."
    ),
)

_ZONE_ENV_VAR = "RCU_CACHE_ZONE"

_CACHE_TYPE_RCU = "rapid-cache-ultra"
_STATE_RUNNING = "running"
_STATE_DISABLED = "disabled"

_SHARED_BUCKET_PREFIX = "gcp-systest-rcu-cache"
_NO_CACHE_BUCKET_PREFIX = "gcp-systest-rcu-nocache"
# Set at bucket creation, so that a bucket left behind can always be found.
_BUCKET_LABELS = {
    "created-by": "python-storage-system-tests",
    "test-suite": "rcu-cache-management",
}

# The service accepts a TTL between 1 hour and 7 days and defaults to 24 hours.
_INITIAL_TTL = datetime.timedelta(hours=2)
_UPDATED_TTL = datetime.timedelta(hours=3)
_OUT_OF_RANGE_TTL = datetime.timedelta(days=8)

# The Rapid Cache methods have no default timeout, so every call sets one.
_RPC_TIMEOUT_SECONDS = 60
_BUCKET_DELETE_TIMEOUT_SECONDS = 60
_CREATE_OPERATION_TIMEOUT_SECONDS = 600
_RUNNING_STATE_TIMEOUT_SECONDS = 600
_UPDATE_OPERATION_TIMEOUT_SECONDS = 600
_UPDATE_VISIBLE_TIMEOUT_SECONDS = 300
_DISABLED_STATE_TIMEOUT_SECONDS = 600
# Upper bound for an operation that the service was expected to reject.
_UNEXPECTED_OPERATION_TIMEOUT_SECONDS = 60
_POLL_INTERVAL_SECONDS = 5

_REQUIRED_CLIENT_METHODS = (
    "create_rapid_cache",
    "update_rapid_cache",
    "disable_rapid_cache",
    "get_rapid_cache",
    "list_rapid_caches",
)

_TRANSIENT_POLL_ERRORS = (
    exceptions.InternalServerError,
    exceptions.BadGateway,
    exceptions.ServiceUnavailable,
    exceptions.GatewayTimeout,
    exceptions.DeadlineExceeded,
    exceptions.TooManyRequests,
    exceptions.Aborted,
    exceptions.Unknown,
    exceptions.RetryError,
)

_CACHE_NAME_SUFFIX = re.compile(
    r"buckets/(?P<bucket>[^/]+)/rapidCaches/(?P<cache_id>[^/]+)$"
)

_Location = collections.namedtuple("_Location", ["zone", "region"])


class _SharedCache:
    """What the session knows about the shared Rapid Cache."""

    def __init__(self, bucket_name, zone, ttl):
        self.parent = _bucket_parent(bucket_name)
        self.name = _cache_name(bucket_name, zone)
        self.zone = zone
        # The TTL that a get call is expected to return at this point.
        self.expected_ttl = ttl
        self.create_error = None
        self.create_operation_seconds = None
        self.state_after_create = None


class _CacheTracker:
    """Rapid Caches that may exist and may need a disable request at teardown."""

    def __init__(self):
        self._disable_requested = {}

    def track(self, name):
        self._disable_requested.setdefault(name, False)

    def mark_disable_requested(self, name):
        self._disable_requested[name] = True

    def needs_disable(self, name):
        return not self._disable_requested.get(name, False)

    def names_for_bucket(self, bucket_name):
        marker = f"/buckets/{bucket_name}/rapidCaches/"
        return sorted(name for name in self._disable_requested if marker in name)


def _bucket_parent(bucket_name):
    return f"projects/_/buckets/{bucket_name}"


def _cache_name(bucket_name, zone):
    # The cache ID is currently the zone of the cache.
    return f"{_bucket_parent(bucket_name)}/rapidCaches/{zone}"


def _cache_key(name):
    """Returns (bucket, cache ID), so that ``projects/_`` equals a project number."""
    match = _CACHE_NAME_SUFFIX.search(name)
    if match is None:
        return None
    return match.group("bucket"), match.group("cache_id")


def _normalized_state(cache):
    return cache.state.strip().lower()


def _ttl_seconds(ttl):
    """Returns a TTL in whole seconds for a timedelta or a protobuf Duration."""
    if isinstance(ttl, datetime.timedelta):
        return int(ttl.total_seconds())
    return int(ttl.seconds)


def _to_duration(ttl):
    from google.protobuf import duration_pb2

    return duration_pb2.Duration(seconds=_ttl_seconds(ttl))


def _new_cache(storage_control_v2, zone, ttl):
    return storage_control_v2.RapidCache(
        zone=zone,
        cache_type=_CACHE_TYPE_RCU,
        ttl=_to_duration(ttl),
    )


def _get_cache(control_client, storage_control_v2, name):
    # Every call gets a new request object. The client writes a request ID into
    # the object it is given, so a reused object would look like a retry.
    request = storage_control_v2.GetRapidCacheRequest(name=name)
    return control_client.get_rapid_cache(request=request, timeout=_RPC_TIMEOUT_SECONDS)


def _wait_for_cache(
    control_client,
    storage_control_v2,
    name,
    predicate,
    description,
    timeout_seconds,
    tolerate_not_found=False,
):
    """Polls ``get_rapid_cache`` until ``predicate`` holds or the deadline passes."""
    deadline = time.monotonic() + timeout_seconds
    last_seen = "no successful get_rapid_cache call"
    while True:
        try:
            cache = _get_cache(control_client, storage_control_v2, name)
        except _TRANSIENT_POLL_ERRORS as exc:
            last_seen = f"transient error {exc!r}"
        except exceptions.NotFound as exc:
            if not tolerate_not_found:
                raise
            last_seen = f"not visible yet ({exc!r})"
        else:
            if predicate(cache):
                return cache
            last_seen = (
                f"state={cache.state!r}, ttl={cache.ttl!r}, "
                f"pending_update={cache.pending_update!r}"
            )

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AssertionError(
                f"Timed out after {timeout_seconds}s waiting for Rapid Cache "
                f"{name} to be {description}; last seen: {last_seen}."
            )
        time.sleep(min(_POLL_INTERVAL_SECONDS, remaining))


def _require_running(control_client, storage_control_v2, shared_cache):
    """Returns the shared cache, or stops the test when it cannot be used."""
    if shared_cache.create_error is not None:
        pytest.fail(
            f"The shared Rapid Cache {shared_cache.name} was not created: "
            f"{shared_cache.create_error!r}"
        )

    cache = _get_cache(control_client, storage_control_v2, shared_cache.name)
    state = _normalized_state(cache)
    if state == _STATE_DISABLED:
        pytest.skip(
            f"The shared Rapid Cache {shared_cache.name} is already disabled. "
            "This test must run before test_disable_rapid_cache."
        )
    assert state == _STATE_RUNNING, (
        f"The shared Rapid Cache {shared_cache.name} is in state {cache.state!r}."
    )
    return cache


def _create_bucket(storage_client, prefix, region):
    bucket = storage_client.bucket(_helpers.unique_name(prefix))
    bucket.hierarchical_namespace_enabled = True
    bucket.iam_configuration.uniform_bucket_level_access_enabled = True
    bucket.labels = dict(_BUCKET_LABELS)
    return _helpers.retry_429_503(storage_client.create_bucket)(bucket, location=region)


def _cleanup_bucket(bucket, control_client, storage_control_v2, cache_tracker):
    """Best-effort teardown of a bucket and its tracked caches. Never raises."""
    possibly_attached = []
    for name in cache_tracker.names_for_bucket(bucket.name):
        possibly_attached.append(name)
        if not cache_tracker.needs_disable(name):
            continue
        try:
            request = storage_control_v2.DisableRapidCacheRequest(name=name)
            # The operation is not awaited, because it may never report done.
            control_client.disable_rapid_cache(
                request=request, timeout=_RPC_TIMEOUT_SECONDS
            )
        except exceptions.NotFound:
            possibly_attached.remove(name)
        except Exception as exc:
            _LOGGER.warning(
                "Could not send the disable request for Rapid Cache %s: %r",
                name,
                exc,
            )

    # ``_helpers.delete_bucket`` is not used here. It retries a 409 many times,
    # and a bucket rejects deletion with a 409 while a Rapid Cache is attached.
    try:
        bucket.delete(force=True, timeout=_BUCKET_DELETE_TIMEOUT_SECONDS)
    except Exception as exc:
        _LOGGER.warning(
            "LEFT BEHIND: bucket %s with labels %s was not deleted: %r. "
            "Rapid Caches that may still be attached: %s",
            bucket.name,
            _BUCKET_LABELS,
            exc,
            possibly_attached or "none",
        )


@pytest.fixture(scope="session")
def storage_control_v2():
    """Imports google-cloud-storage-control; fails when it cannot be used."""
    try:
        from google.cloud import storage_control_v2 as module
    except ImportError as exc:
        pytest.fail(
            "RUN_RCU_SYSTEM_TESTS is enabled, but google-cloud-storage-control "
            f"cannot be imported: {exc!r}"
        )

    missing = [
        method
        for method in _REQUIRED_CLIENT_METHODS
        if not hasattr(module.StorageControlClient, method)
    ]
    if missing:
        pytest.fail(
            "The installed google-cloud-storage-control "
            f"{getattr(module, '__version__', 'of unknown version')} has no "
            f"Rapid Cache methods: {', '.join(missing)}"
        )
    return module


# ``storage_control_v2`` is requested first, so that an unusable
# google-cloud-storage-control fails the tests before any skip can hide it.
@pytest.fixture(scope="session")
def rcu_location(storage_control_v2, run_system_tests_on_preprod):
    """Returns the zone under test and the region derived from it."""
    if run_system_tests_on_preprod or _helpers.is_api_endpoint_override:
        pytest.skip(
            "The Storage Control endpoint that matches RUN_SYSTEM_TESTS_ON_PREPROD "
            "or API_ENDPOINT_OVERRIDE is not known. Rapid Cache management tests "
            "run against the default endpoints only."
        )

    zone = os.environ.get(_ZONE_ENV_VAR, "").strip()
    if not zone:
        pytest.skip(
            f"{_ZONE_ENV_VAR} is not set. Set it to the zone in which the tests "
            "create a Rapid Cache."
        )

    region, separator, zone_suffix = zone.rpartition("-")
    if not separator or not zone_suffix or "-" not in region:
        pytest.fail(
            f"{_ZONE_ENV_VAR}={zone!r} does not look like <region>-<zone suffix>, "
            "so the bucket region cannot be derived from it."
        )
    return _Location(zone=zone, region=region)


@pytest.fixture(scope="session")
def control_client(storage_control_v2, rcu_location):
    import google.auth

    # A quota project makes the service reject Rapid Cache calls with "400 This
    # operation does not support custom billing projects at this time."
    credentials, _ = google.auth.default()
    if hasattr(credentials, "with_quota_project"):
        credentials = credentials.with_quota_project(None)

    with storage_control_v2.StorageControlClient(credentials=credentials) as client:
        yield client


@pytest.fixture(scope="session")
def cache_tracker():
    return _CacheTracker()


@pytest.fixture(scope="session")
def rapid_cache_bucket(
    storage_client, storage_control_v2, control_client, rcu_location, cache_tracker
):
    """A bucket for the shared Rapid Cache."""
    bucket = _create_bucket(storage_client, _SHARED_BUCKET_PREFIX, rcu_location.region)

    yield bucket

    _cleanup_bucket(bucket, control_client, storage_control_v2, cache_tracker)


@pytest.fixture(scope="session")
def no_cache_bucket(
    storage_client, storage_control_v2, control_client, rcu_location, cache_tracker
):
    """A bucket with the same configuration that never gets a Rapid Cache."""
    bucket = _create_bucket(
        storage_client, _NO_CACHE_BUCKET_PREFIX, rcu_location.region
    )

    yield bucket

    _cleanup_bucket(bucket, control_client, storage_control_v2, cache_tracker)


@pytest.fixture(scope="session")
def rapid_cache(
    storage_control_v2, control_client, rapid_cache_bucket, rcu_location, cache_tracker
):
    """Creates the shared Rapid Cache and records how the creation went.

    A failure is recorded and not raised, so that ``test_create_rapid_cache``
    reports it. ``rapid_cache_bucket`` sends the disable request at teardown.
    """
    shared_cache = _SharedCache(
        rapid_cache_bucket.name, rcu_location.zone, _INITIAL_TTL
    )
    request = storage_control_v2.CreateRapidCacheRequest(
        parent=shared_cache.parent,
        rapid_cache=_new_cache(storage_control_v2, shared_cache.zone, _INITIAL_TTL),
    )
    # Tracked before the call: the cache may exist even if the call fails.
    cache_tracker.track(shared_cache.name)
    started = time.monotonic()
    try:
        operation = control_client.create_rapid_cache(
            request=request, timeout=_RPC_TIMEOUT_SECONDS
        )
        operation.result(timeout=_CREATE_OPERATION_TIMEOUT_SECONDS)
        shared_cache.create_operation_seconds = time.monotonic() - started

        # The operation can finish while the cache is still being created.
        cache = _wait_for_cache(
            control_client,
            storage_control_v2,
            shared_cache.name,
            lambda cache: _normalized_state(cache) == _STATE_RUNNING,
            "running",
            _RUNNING_STATE_TIMEOUT_SECONDS,
            tolerate_not_found=True,
        )
        shared_cache.state_after_create = cache.state
    except Exception as exc:
        shared_cache.create_error = exc
    return shared_cache


def test_create_rapid_cache(rapid_cache):
    assert rapid_cache.create_error is None, (
        f"Creating Rapid Cache {rapid_cache.name} failed: {rapid_cache.create_error!r}"
    )
    assert rapid_cache.create_operation_seconds is not None
    create_bound_seconds = _RPC_TIMEOUT_SECONDS + _CREATE_OPERATION_TIMEOUT_SECONDS
    assert rapid_cache.create_operation_seconds <= create_bound_seconds
    assert rapid_cache.state_after_create.strip().lower() == _STATE_RUNNING


def test_create_rapid_cache_invalid_ttl(
    storage_control_v2, control_client, no_cache_bucket, rcu_location, cache_tracker
):
    parent = _bucket_parent(no_cache_bucket.name)

    # A valid call on this bucket must succeed first. Otherwise an error caused
    # by the bucket or the credentials could pass as the TTL validation error.
    list_request = storage_control_v2.ListRapidCachesRequest(parent=parent)
    pager = control_client.list_rapid_caches(
        request=list_request, timeout=_RPC_TIMEOUT_SECONDS
    )
    # Iterating also requests the remaining pages, if there are any.
    list(pager)

    request = storage_control_v2.CreateRapidCacheRequest(
        parent=parent,
        rapid_cache=_new_cache(
            storage_control_v2, rcu_location.zone, _OUT_OF_RANGE_TTL
        ),
    )
    # The error may come from the call or from the operation.
    with pytest.raises(exceptions.InvalidArgument):
        operation = control_client.create_rapid_cache(
            request=request, timeout=_RPC_TIMEOUT_SECONDS
        )
        # Reached only if the service accepted the request.
        cache_tracker.track(_cache_name(no_cache_bucket.name, rcu_location.zone))
        operation.result(timeout=_UNEXPECTED_OPERATION_TIMEOUT_SECONDS)


def test_create_rapid_cache_already_exists(
    storage_control_v2, control_client, rapid_cache
):
    _require_running(control_client, storage_control_v2, rapid_cache)

    request = storage_control_v2.CreateRapidCacheRequest(
        parent=rapid_cache.parent,
        rapid_cache=_new_cache(
            storage_control_v2, rapid_cache.zone, rapid_cache.expected_ttl
        ),
    )
    # The error may come from the call or from the operation.
    with pytest.raises(exceptions.AlreadyExists):
        operation = control_client.create_rapid_cache(
            request=request, timeout=_RPC_TIMEOUT_SECONDS
        )
        operation.result(timeout=_UNEXPECTED_OPERATION_TIMEOUT_SECONDS)


def test_get_rapid_cache(storage_control_v2, control_client, rapid_cache):
    cache = _require_running(control_client, storage_control_v2, rapid_cache)

    assert _cache_key(cache.name) == _cache_key(rapid_cache.name)
    assert cache.zone.strip().lower() == rapid_cache.zone.lower()
    assert cache.cache_type == _CACHE_TYPE_RCU
    assert _ttl_seconds(cache.ttl) == _ttl_seconds(rapid_cache.expected_ttl)
    assert _normalized_state(cache) == _STATE_RUNNING


def test_get_rapid_cache_not_found(
    storage_control_v2, control_client, no_cache_bucket, rcu_location
):
    name = _cache_name(no_cache_bucket.name, rcu_location.zone)

    with pytest.raises(exceptions.NotFound):
        _get_cache(control_client, storage_control_v2, name)


def test_list_rapid_caches(storage_control_v2, control_client, rapid_cache):
    _require_running(control_client, storage_control_v2, rapid_cache)

    request = storage_control_v2.ListRapidCachesRequest(parent=rapid_cache.parent)
    pager = control_client.list_rapid_caches(
        request=request, timeout=_RPC_TIMEOUT_SECONDS
    )
    listed_keys = {_cache_key(cache.name) for cache in pager}

    assert _cache_key(rapid_cache.name) in listed_keys


def test_update_rapid_cache(storage_control_v2, control_client, rapid_cache):
    from google.protobuf import field_mask_pb2

    _require_running(control_client, storage_control_v2, rapid_cache)
    # The service rejects an update while another update is pending.
    _wait_for_cache(
        control_client,
        storage_control_v2,
        rapid_cache.name,
        lambda cache: not cache.pending_update,
        "free of pending updates",
        _UPDATE_VISIBLE_TIMEOUT_SECONDS,
    )

    new_ttl = _UPDATED_TTL
    if _ttl_seconds(rapid_cache.expected_ttl) == _ttl_seconds(_UPDATED_TTL):
        new_ttl = _INITIAL_TTL
    new_ttl_seconds = _ttl_seconds(new_ttl)

    def _has_new_ttl(cache):
        return _ttl_seconds(cache.ttl) == new_ttl_seconds and not cache.pending_update

    request = storage_control_v2.UpdateRapidCacheRequest(
        rapid_cache=storage_control_v2.RapidCache(
            name=rapid_cache.name,
            ttl=_to_duration(new_ttl),
        ),
        update_mask=field_mask_pb2.FieldMask(paths=["ttl"]),
    )
    operation = control_client.update_rapid_cache(
        request=request, timeout=_RPC_TIMEOUT_SECONDS
    )
    operation.result(timeout=_UPDATE_OPERATION_TIMEOUT_SECONDS)

    updated = _wait_for_cache(
        control_client,
        storage_control_v2,
        rapid_cache.name,
        _has_new_ttl,
        "updated to the new TTL",
        _UPDATE_VISIBLE_TIMEOUT_SECONDS,
    )
    rapid_cache.expected_ttl = new_ttl

    assert _ttl_seconds(updated.ttl) == new_ttl_seconds


def test_disable_rapid_cache_not_found(
    storage_control_v2, control_client, no_cache_bucket, rcu_location
):
    request = storage_control_v2.DisableRapidCacheRequest(
        name=_cache_name(no_cache_bucket.name, rcu_location.zone)
    )

    # The error may come from the call or from the operation.
    with pytest.raises(exceptions.NotFound):
        operation = control_client.disable_rapid_cache(
            request=request, timeout=_RPC_TIMEOUT_SECONDS
        )
        operation.result(timeout=_UNEXPECTED_OPERATION_TIMEOUT_SECONDS)


# Keep this test last: it disables the cache that the tests above share.
def test_disable_rapid_cache(
    storage_control_v2, control_client, rapid_cache, cache_tracker
):
    _require_running(control_client, storage_control_v2, rapid_cache)

    request = storage_control_v2.DisableRapidCacheRequest(name=rapid_cache.name)
    # The operation is not awaited, because it may never report done.
    control_client.disable_rapid_cache(request=request, timeout=_RPC_TIMEOUT_SECONDS)
    cache_tracker.mark_disable_requested(rapid_cache.name)

    try:
        disabled = _wait_for_cache(
            control_client,
            storage_control_v2,
            rapid_cache.name,
            lambda cache: _normalized_state(cache) == _STATE_DISABLED,
            "disabled",
            _DISABLED_STATE_TIMEOUT_SECONDS,
        )
    except exceptions.NotFound as exc:
        pytest.fail(
            f"Rapid Cache {rapid_cache.name} no longer exists after the disable "
            f"request, and the disabled state was not observed: {exc!r}"
        )

    assert _normalized_state(disabled) == _STATE_DISABLED
