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

Usage, from ``packages/google-cloud-storage``. Fresh-bucket mode:

RUN_RCU_SYSTEM_TESTS=True RCU_CACHE_ZONE=<zone> pytest tests/system/test_rapid_cache.py

Static-bucket mode adds these variables to the same command:

RCU_CACHE_BUCKET=<bucket> RCU_NO_CACHE_BUCKET=<bucket>

Fresh-bucket mode runs all nine tests. It creates two buckets in the region
of ``RCU_CACHE_ZONE``. One bucket gets a Rapid Cache Ultra cache that most
tests share. The other bucket never gets a cache and is used by the negative
tests. A bucket cannot be deleted while a Rapid Cache is attached, even a
disabled one, and the service removes a disabled cache only hours later. So
this mode leaves the first bucket behind. Teardown logs it as LEFT BEHIND,
and the bucket carries the labels in ``_BUCKET_LABELS``.

Static-bucket mode is on when ``RCU_CACHE_BUCKET`` is not empty. That bucket
must already have a running Rapid Cache Ultra cache in ``RCU_CACHE_ZONE``.
The tests never disable or delete that cache, and never delete or relabel
the bucket. The only create request sent to that bucket is the duplicate
that the service must reject. ``test_create_rapid_cache`` and
``test_disable_rapid_cache`` are skipped, because they need a bucket created
by the run. The update test still changes the TTL of the cache, so runs that
overlap on one bucket can see each other's TTL.

``RCU_NO_CACHE_BUCKET`` is optional and is read in static-bucket mode only.
It names an existing bucket in the same region that has no Rapid Cache, for
the negative tests. That bucket is never deleted either. When it is not set,
the tests create a temporary bucket and delete it at teardown. In
fresh-bucket mode the variable is ignored, and a warning says so.

``RCU_BUCKET`` is not used.

In fresh-bucket mode ``test_disable_rapid_cache`` must stay the last test that
uses the shared cache, and the other shared-cache tests skip once the cache is
disabled. In static-bucket mode a cache that is missing or not running fails
those tests.
"""

import collections
import datetime
import logging
import os
import re
import time
import warnings

import pytest
from google.api_core import exceptions
from google.api_core import retry as retries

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
_CACHE_BUCKET_ENV_VAR = "RCU_CACHE_BUCKET"
_NO_CACHE_BUCKET_ENV_VAR = "RCU_NO_CACHE_BUCKET"

# Static-bucket mode uses pre-provisioned buckets, which the tests must never
# change. An empty RCU_CACHE_BUCKET counts as unset. A blank value still turns
# the mode on, and the ``static_buckets`` fixture then fails the tests.
_RAW_CACHE_BUCKET = os.environ.get(_CACHE_BUCKET_ENV_VAR, "")
_RAW_NO_CACHE_BUCKET = os.environ.get(_NO_CACHE_BUCKET_ENV_VAR, "")
_STATIC_MODE = bool(_RAW_CACHE_BUCKET)
_STATIC_CACHE_BUCKET = _RAW_CACHE_BUCKET.strip()
_STATIC_NO_CACHE_BUCKET = _RAW_NO_CACHE_BUCKET.strip()
# Bucket names from the environment are never deleted, in either mode.
_PROTECTED_BUCKETS = frozenset({_STATIC_CACHE_BUCKET, _STATIC_NO_CACHE_BUCKET})
# Names of the buckets that this run created. Only these can be deleted.
_RUN_CREATED_BUCKETS = set()

# Decided at import, so a skipped test sets up no fixture and runs no code.
_requires_run_created_bucket = pytest.mark.skipif(
    _STATIC_MODE,
    reason=(
        f"{_CACHE_BUCKET_ENV_VAR} is set, so the tests use a pre-provisioned "
        "bucket. This test needs a bucket created by the run."
    ),
)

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
_MIN_TTL_SECONDS = 60 * 60
_MAX_TTL_SECONDS = 7 * 24 * 60 * 60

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

# The Rapid Cache methods have no default retry. Read calls get a short one,
# so that one transient error at setup does not fail every test that shares
# the fixture.
_READ_RETRY = retries.Retry(
    predicate=retries.if_exception_type(
        exceptions.InternalServerError,
        exceptions.BadGateway,
        exceptions.ServiceUnavailable,
        exceptions.GatewayTimeout,
        exceptions.TooManyRequests,
        exceptions.Aborted,
        exceptions.Unknown,
    ),
    initial=1.0,
    maximum=5.0,
    timeout=30.0,
)

_CACHE_NAME_SUFFIX = re.compile(
    r"buckets/(?P<bucket>[^/]+)/rapidCaches/(?P<cache_id>[^/]+)$"
)

_Location = collections.namedtuple("_Location", ["zone", "region"])
_StaticBuckets = collections.namedtuple("_StaticBuckets", ["cache", "no_cache"])
# A pre-provisioned bucket is known by name only. It has no delete method.
_StaticBucket = collections.namedtuple("_StaticBucket", ["name"])


class _ProtectedResourceError(Exception):
    """An attempt to change a pre-provisioned bucket or its Rapid Cache."""


class _SharedCache:
    """What the session knows about the shared Rapid Cache."""

    def __init__(self, bucket_name, zone, ttl, is_static=False):
        self.bucket_name = bucket_name
        self.parent = _bucket_parent(bucket_name)
        self.name = _cache_name(bucket_name, zone)
        self.zone = zone
        # True for a pre-provisioned cache, which the tests must not disable.
        self.is_static = is_static
        # The TTL that a get call is expected to return at this point.
        self.expected_ttl = ttl
        self.create_error = None
        self.create_operation_seconds = None
        self.state_after_create = None
        # Static-bucket mode: why the cache could not be read at setup.
        self.static_error = None


class _CacheTracker:
    """Rapid Caches that may exist and may need a disable request at teardown."""

    def __init__(self):
        self._disable_requested = {}

    def track(self, name):
        _refuse_static_cache(name, "plan a disable request at teardown")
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


def _refuse_static_cache(cache_name, action):
    """Raises when a Rapid Cache is on the pre-provisioned cache bucket."""
    key = _cache_key(cache_name)
    # A name that cannot be attributed to a bucket counts as protected.
    if key is None or key[0] == _STATIC_CACHE_BUCKET:
        raise _ProtectedResourceError(
            f"Refusing to {action} for Rapid Cache {cache_name!r}. It is on "
            f"the bucket of {_CACHE_BUCKET_ENV_VAR}, or its bucket is unknown. "
            "The tests must never disable a pre-provisioned cache."
        )


def _refuse_unless_run_created(bucket_name, action):
    """Raises unless this run created the bucket."""
    created = bucket_name in _RUN_CREATED_BUCKETS
    if not created or bucket_name in _PROTECTED_BUCKETS:
        raise _ProtectedResourceError(
            f"Refusing to {action} bucket {bucket_name!r}. This run did not "
            f"create it, or {_CACHE_BUCKET_ENV_VAR} or "
            f"{_NO_CACHE_BUCKET_ENV_VAR} names it."
        )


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
    return control_client.get_rapid_cache(
        request=request, retry=_READ_RETRY, timeout=_RPC_TIMEOUT_SECONDS
    )


def _list_caches(control_client, storage_control_v2, parent):
    """Returns every Rapid Cache of a bucket, from all pages."""
    request = storage_control_v2.ListRapidCachesRequest(parent=parent)
    pager = control_client.list_rapid_caches(
        request=request, retry=_READ_RETRY, timeout=_RPC_TIMEOUT_SECONDS
    )
    return list(pager)


def _send_disable_request(control_client, storage_control_v2, name):
    """Sends a disable request. No other code may send one.

    The returned operation may never report done, so a caller must put a bound
    on any wait for it.
    """
    _refuse_static_cache(name, "send a disable request")
    # A new request object for every call, as in ``_get_cache``.
    request = storage_control_v2.DisableRapidCacheRequest(name=name)
    return control_client.disable_rapid_cache(
        request=request, timeout=_RPC_TIMEOUT_SECONDS
    )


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


def _static_message(shared_cache, observed):
    """Explains why the pre-provisioned Rapid Cache cannot be used."""
    return (
        f"Bucket {shared_cache.bucket_name!r} has no usable Rapid Cache in "
        f"zone {shared_cache.zone!r}. Observed: {observed}. "
        f"{_CACHE_BUCKET_ENV_VAR} must name a bucket that was provisioned "
        f"beforehand with a running {_CACHE_TYPE_RCU} cache in the zone of "
        f"{_ZONE_ENV_VAR}. The tests never create that cache."
    )


def _require_static(control_client, storage_control_v2, shared_cache):
    """Returns the pre-provisioned cache, or fails the test. Never skips."""
    if shared_cache.static_error is not None:
        observed = f"{shared_cache.static_error!r} at setup"
        pytest.fail(_static_message(shared_cache, observed))

    try:
        cache = _get_cache(control_client, storage_control_v2, shared_cache.name)
    except exceptions.NotFound:
        pytest.fail(_static_message(shared_cache, "the cache was not found"))

    if _normalized_state(cache) != _STATE_RUNNING:
        pytest.fail(_static_message(shared_cache, f"state {cache.state!r}"))
    return cache


def _read_static_cache(control_client, storage_control_v2, bucket_name, zone):
    """Reads the pre-provisioned Rapid Cache. Creates nothing."""
    shared_cache = _SharedCache(bucket_name, zone, None, is_static=True)
    try:
        cache = _get_cache(control_client, storage_control_v2, shared_cache.name)
        ttl_seconds = _ttl_seconds(cache.ttl)
        shared_cache.expected_ttl = datetime.timedelta(seconds=ttl_seconds)
    except Exception as exc:
        # Recorded and not raised, so that the tests report it.
        shared_cache.static_error = exc
    return shared_cache


def _require_no_cache(control_client, storage_control_v2, bucket_name, zone):
    """Fails unless the pre-provisioned no-cache bucket has no cache in the zone.

    The negative tests send create and disable requests to this bucket. If it
    had a cache, for example because the two bucket variables were swapped,
    a disable request would take down a cache that other runs depend on.
    """
    name = _cache_name(bucket_name, zone)
    try:
        cache = _get_cache(control_client, storage_control_v2, name)
    except exceptions.NotFound:
        return
    pytest.fail(
        f"{_NO_CACHE_BUCKET_ENV_VAR} names bucket {bucket_name!r}, which has a "
        f"Rapid Cache in zone {zone!r} in state {cache.state!r}. It must name "
        "a bucket without a Rapid Cache. No create or disable request was "
        "sent to that bucket."
    )


def _require_running(control_client, storage_control_v2, shared_cache):
    """Returns the shared cache, or stops the test when it cannot be used."""
    if shared_cache.is_static:
        return _require_static(control_client, storage_control_v2, shared_cache)

    if shared_cache.create_error is not None:
        # No traceback: test_create_rapid_cache reports the full error once.
        pytest.fail(
            f"The shared Rapid Cache {shared_cache.name} was not created: "
            f"{shared_cache.create_error!r}. See test_create_rapid_cache "
            "for the full error.",
            pytrace=False,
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
    create_bucket = _helpers.retry_429_503(storage_client.create_bucket)
    created = create_bucket(bucket, location=region)
    _RUN_CREATED_BUCKETS.add(created.name)
    return created


def _delete_bucket(bucket):
    """Deletes a bucket that this run created. No other code may delete one."""
    _refuse_unless_run_created(bucket.name, "delete")
    # ``_helpers.delete_bucket`` is not used here. It retries a 409 many times,
    # and a bucket rejects deletion with a 409 while a Rapid Cache is attached.
    bucket.delete(force=True, timeout=_BUCKET_DELETE_TIMEOUT_SECONDS)


def _disable_tracked_caches(
    bucket_name, control_client, storage_control_v2, cache_tracker
):
    """Best-effort disable of the tracked Rapid Caches of a bucket.

    Returns the names of the caches that may still be attached to the bucket.
    """
    possibly_attached = []
    for name in cache_tracker.names_for_bucket(bucket_name):
        possibly_attached.append(name)
        if not cache_tracker.needs_disable(name):
            continue
        try:
            _send_disable_request(control_client, storage_control_v2, name)
        except _ProtectedResourceError:
            raise
        except exceptions.NotFound:
            possibly_attached.remove(name)
        except Exception as exc:
            _LOGGER.warning(
                "Could not send the disable request for Rapid Cache %s: %r",
                name,
                exc,
            )
    return possibly_attached


def _cleanup_bucket(bucket, control_client, storage_control_v2, cache_tracker):
    """Best-effort teardown of a bucket that this run created."""
    possibly_attached = _disable_tracked_caches(
        bucket.name, control_client, storage_control_v2, cache_tracker
    )
    try:
        _delete_bucket(bucket)
    except _ProtectedResourceError:
        raise
    except Exception as exc:
        _LOGGER.warning(
            "LEFT BEHIND: bucket %s with labels %s was not deleted: %r. "
            "Rapid Caches that may still be attached: %s",
            bucket.name,
            _BUCKET_LABELS,
            exc,
            possibly_attached or "none",
        )


def _disable_accidental_caches(
    bucket_name, control_client, storage_control_v2, cache_tracker
):
    """Teardown of a pre-provisioned no-cache bucket. Deletes no bucket."""
    possibly_attached = _disable_tracked_caches(
        bucket_name, control_client, storage_control_v2, cache_tracker
    )
    if possibly_attached:
        _LOGGER.warning(
            "LEFT BEHIND: pre-provisioned bucket %s may have Rapid Caches now, "
            "which breaks the tests that need a bucket without one: %s",
            bucket_name,
            possibly_attached,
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


# ``rcu_location`` is requested, so that its skips come before a failure that
# the bucket variables cause.
@pytest.fixture(scope="session")
def static_buckets(rcu_location):
    """Returns the static bucket names, or None in fresh-bucket mode."""
    if not _STATIC_MODE:
        return None

    if not _STATIC_CACHE_BUCKET:
        pytest.fail(
            f"{_CACHE_BUCKET_ENV_VAR}={_RAW_CACHE_BUCKET!r} is blank. Set it to "
            "the bucket with the pre-provisioned Rapid Cache, or leave it "
            "empty to run with buckets that the tests create."
        )
    if _RAW_NO_CACHE_BUCKET and not _STATIC_NO_CACHE_BUCKET:
        pytest.fail(
            f"{_NO_CACHE_BUCKET_ENV_VAR}={_RAW_NO_CACHE_BUCKET!r} is blank. Set "
            "it to a bucket without a Rapid Cache, or leave it empty to let "
            "the tests create a temporary bucket."
        )
    if _STATIC_NO_CACHE_BUCKET == _STATIC_CACHE_BUCKET:
        pytest.fail(
            f"{_CACHE_BUCKET_ENV_VAR} and {_NO_CACHE_BUCKET_ENV_VAR} both name "
            f"bucket {_STATIC_CACHE_BUCKET!r}. They must differ: the negative "
            "tests send create and disable requests to the second bucket."
        )
    return _StaticBuckets(_STATIC_CACHE_BUCKET, _STATIC_NO_CACHE_BUCKET)


# ``static_buckets`` is requested, so that bad bucket variables fail every test
# before a client exists.
@pytest.fixture(scope="session")
def control_client(storage_control_v2, rcu_location, static_buckets):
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
    storage_client,
    storage_control_v2,
    control_client,
    rcu_location,
    static_buckets,
    cache_tracker,
):
    """The bucket of the shared Rapid Cache."""
    if static_buckets is not None:
        # Pre-provisioned: known by name only, never created, and no teardown.
        yield _StaticBucket(static_buckets.cache)
        return

    bucket = _create_bucket(storage_client, _SHARED_BUCKET_PREFIX, rcu_location.region)

    yield bucket

    _cleanup_bucket(bucket, control_client, storage_control_v2, cache_tracker)


@pytest.fixture(scope="session")
def no_cache_bucket(
    storage_client,
    storage_control_v2,
    control_client,
    rcu_location,
    static_buckets,
    cache_tracker,
):
    """A bucket with the same configuration that never gets a Rapid Cache."""
    if static_buckets is not None and static_buckets.no_cache:
        # Pre-provisioned: known by name only, never created or deleted.
        bucket = _StaticBucket(static_buckets.no_cache)
        _require_no_cache(
            control_client, storage_control_v2, bucket.name, rcu_location.zone
        )

        yield bucket

        _disable_accidental_caches(
            bucket.name, control_client, storage_control_v2, cache_tracker
        )
        return

    if static_buckets is None and _STATIC_NO_CACHE_BUCKET:
        warnings.warn(
            f"{_NO_CACHE_BUCKET_ENV_VAR} is ignored, because "
            f"{_CACHE_BUCKET_ENV_VAR} is not set. The tests create a temporary "
            "bucket for the negative tests.",
            UserWarning,
        )

    bucket = _create_bucket(
        storage_client, _NO_CACHE_BUCKET_PREFIX, rcu_location.region
    )

    yield bucket

    _cleanup_bucket(bucket, control_client, storage_control_v2, cache_tracker)


@pytest.fixture(scope="session")
def rapid_cache(
    storage_control_v2,
    control_client,
    rapid_cache_bucket,
    rcu_location,
    static_buckets,
    cache_tracker,
):
    """Returns the shared Rapid Cache and records how its setup went.

    Fresh-bucket mode creates the cache. A failure is recorded and not raised,
    so that ``test_create_rapid_cache`` reports it. ``rapid_cache_bucket``
    sends the disable request at teardown.

    Static-bucket mode creates nothing. It reads the pre-provisioned cache and
    takes its current TTL as the expected TTL.
    """
    if static_buckets is not None:
        return _read_static_cache(
            control_client,
            storage_control_v2,
            rapid_cache_bucket.name,
            rcu_location.zone,
        )

    # Fresh-bucket mode: the cache is created only on a bucket of this run.
    _refuse_unless_run_created(rapid_cache_bucket.name, "create a Rapid Cache on")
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


@_requires_run_created_bucket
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
    _list_caches(control_client, storage_control_v2, parent)

    request = storage_control_v2.CreateRapidCacheRequest(
        parent=parent,
        rapid_cache=_new_cache(
            storage_control_v2, rcu_location.zone, _OUT_OF_RANGE_TTL
        ),
    )
    # Tracked before the call: the service may accept the request even if the
    # call fails, for example on a client timeout. Teardown then sends a
    # disable request, which finds no cache in the normal case.
    cache_tracker.track(_cache_name(no_cache_bucket.name, rcu_location.zone))
    # The error may come from the call or from the operation.
    with pytest.raises(exceptions.InvalidArgument):
        operation = control_client.create_rapid_cache(
            request=request, timeout=_RPC_TIMEOUT_SECONDS
        )
        operation.result(timeout=_UNEXPECTED_OPERATION_TIMEOUT_SECONDS)


def test_create_rapid_cache_already_exists(
    storage_control_v2, control_client, rapid_cache
):
    cache = _require_running(control_client, storage_control_v2, rapid_cache)
    # This is the only create request that static-bucket mode sends to the
    # pre-provisioned cache bucket. It is sent only after the get call above
    # found the cache running, so the service has a cache to reject it with.
    assert _normalized_state(cache) == _STATE_RUNNING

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
    ttl_seconds = _ttl_seconds(cache.ttl)
    if rapid_cache.is_static:
        # Another run on the same pre-provisioned cache may have changed the
        # TTL since setup, so only the valid range is checked.
        assert _MIN_TTL_SECONDS <= ttl_seconds <= _MAX_TTL_SECONDS
    else:
        assert ttl_seconds == _ttl_seconds(rapid_cache.expected_ttl)
    assert _normalized_state(cache) == _STATE_RUNNING


def test_get_rapid_cache_not_found(
    storage_control_v2, control_client, no_cache_bucket, rcu_location
):
    name = _cache_name(no_cache_bucket.name, rcu_location.zone)

    with pytest.raises(exceptions.NotFound):
        _get_cache(control_client, storage_control_v2, name)


def test_list_rapid_caches(storage_control_v2, control_client, rapid_cache):
    _require_running(control_client, storage_control_v2, rapid_cache)

    caches = _list_caches(control_client, storage_control_v2, rapid_cache.parent)
    listed_keys = {_cache_key(cache.name) for cache in caches}

    assert _cache_key(rapid_cache.name) in listed_keys


def test_update_rapid_cache(storage_control_v2, control_client, rapid_cache):
    from google.protobuf import field_mask_pb2

    _require_running(control_client, storage_control_v2, rapid_cache)
    # The service rejects an update while another update is pending.
    current = _wait_for_cache(
        control_client,
        storage_control_v2,
        rapid_cache.name,
        lambda cache: not cache.pending_update,
        "free of pending updates",
        _UPDATE_VISIBLE_TIMEOUT_SECONDS,
    )

    # The new TTL is picked from the TTL read just now, not from the one read
    # at setup, because another run may have changed it in between. Two runs
    # that update one pre-provisioned cache within the same few seconds can
    # still interfere.
    new_ttl = _UPDATED_TTL
    if _ttl_seconds(current.ttl) == _ttl_seconds(_UPDATED_TTL):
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
    name = _cache_name(no_cache_bucket.name, rcu_location.zone)

    # The error may come from the call or from the operation.
    with pytest.raises(exceptions.NotFound):
        operation = _send_disable_request(control_client, storage_control_v2, name)
        operation.result(timeout=_UNEXPECTED_OPERATION_TIMEOUT_SECONDS)


# Keep this test last: it disables the cache that the tests above share.
@_requires_run_created_bucket
def test_disable_rapid_cache(
    storage_control_v2, control_client, rapid_cache, cache_tracker
):
    _require_running(control_client, storage_control_v2, rapid_cache)

    # The operation is not awaited, because it may never report done.
    _send_disable_request(control_client, storage_control_v2, rapid_cache.name)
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
