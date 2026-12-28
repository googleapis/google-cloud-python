# Upstream `google-cloud-bigquery` Teardown Isolation and Lazy `BigQueryReadClient`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `google-cloud-bigquery` and `sqlalchemy-bigquery` maintainers reviewing upstream DB-API and `bigquery.Client` resource-lifecycle changes.
* **Baseline:** `google-cloud-bigquery` monorepo `HEAD`, `requires-python = ">=3.11"`, `google-cloud-core >= 2.4.1`, `google-auth >= 2.14.1`, `google-cloud-bigquery-storage >= 2.44.0`, `grpcio >= 1.59.0`.
* **Companion design:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)

---

## Overview

This design specifies a single PR in `packages/google-cloud-bigquery/` that fixes three resource-lifecycle defects in the DB-API layer ([`dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py), [`dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py)), query row iteration ([`table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py)), and [`bigquery.Client.close()`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) without changing the `dbapi.connect()` or `Connection.__init__()` public signatures. Separating these changes allows them to be reviewed and released ahead of the 46-parameter DB-API signature expansion in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

---

## The Problem

1. **Eager `BigQueryReadClient` creation on every `dbapi.connect()`:** `Connection.__init__()` calls `client._ensure_bqstorage_client()` whenever `prefer_bqstorage_client=True` and `bqstorage_client is None`, opening a gRPC channel during `connect()` regardless of whether the connection ever uses the BigQuery Storage Read API. Connections that only run reflection, DDL, `pool_pre_ping` (`SELECT 1`), or small cached queries pay gRPC startup latency and memory overhead and trigger `grpcio` post-fork hazards even before any Storage read occurs. Today, `Cursor._try_fetch()` reads `self.connection._bqstorage_client` directly and passes it to `RowIterator._should_use_bqstorage(bqstorage_client, create_bqstorage_client=False)`, which checks both query-shape eligibility and whether `google-cloud-bigquery-storage` can be imported.
2. **Unisolated `Connection.close()` teardown and redundant gRPC channel handling:** In `Connection.close()`, closing tracked cursors (`self._cursors_created`), closing an owned `self._client`, and closing an owned `self._bqstorage_client` transport run sequentially without isolation. An exception while closing a tracked cursor skips closing owned `self._client` and `self._bqstorage_client`, and an exception in `self._client.close()` skips closing `self._bqstorage_client.transport` while the connection is already marked `_closed = True`. In addition, `Connection.close()` performs a private `getattr(transport, "_grpc_channel", None).close()` call after `transport.close()` even though `BigQueryReadGrpcTransport.close()` in `google-cloud-bigquery-storage >= 2.44.0` already closes `_grpc_channel` synchronously through `_logged_channel.close()`.
3. **Unused-client side effects, private-attribute coupling, and unisolated teardown in `bigquery.Client.close()`:** `bigquery.Client` inherits from [`google.cloud.client.Client`](../../../google-cloud-core/google/cloud/client/__init__.py) (which lazily populates `self._http_internal` on first read of the `self._http` property, invoking `AuthorizedSession.configure_mtls_channel(self._client_cert_source)` when mTLS is configured, and already guards `if self._http_internal is not None: self._http_internal.close()` in its `close()`). However, `bigquery.Client.close()` overrides `close()` without calling `super().close()`, instead executing `self._http._auth_request.session.close()` and `self._http.close()` directly before closing `self._shared_bqstorage_client` (the `Client`-owned Storage client shared across `ARROW` query results). This causes four failures:
   * Closing an unused client (`_http_internal is None`) evaluates `self._http`, instantiating `AuthorizedSession` and invoking `client_cert_source` solely to close it.
   * Accessing `_auth_request.session` assumes every custom `_http` object exposes `_auth_request`, double-closes owned auth sessions already closed by [`AuthorizedSession.close()`](../../../google-auth/google/auth/transport/requests.py) (`google-auth >= 2.14.1`), and closes caller-supplied `auth_request` sessions that `AuthorizedSession.close()` leaves open.
   * An exception during REST teardown skips closing `self._shared_bqstorage_client`.
   * `Client.close()` uses private `bqstorage_client._transport.close()` rather than the public `BigQueryReadClient.transport.close()` property used by `BigQueryReadClient.__exit__()` and `Connection.close()`.

---

## Goals

* **Lazy `BigQueryReadClient` creation:** Defer creating an owned `BigQueryReadClient` in `dbapi.Connection` until `Cursor._try_fetch()` confirms a result set's query shape is Storage-eligible. Initialize and cache the client (or `None` on unavailable Storage / custom endpoint) at most once per `Connection` with thread-safe synchronization, while preserving eager validation for caller-supplied `bqstorage_client` and no-op behavior for `prefer_bqstorage_client=False`.
* **Isolated `dbapi.Connection.close()` teardown:** Guarantee that closing an owned `bigquery.Client` and closing an owned `BigQueryReadClient` transport each run even if tracked-cursor teardown or an earlier close step raises, and coordinate `Connection.close()` with lazy Storage initialization so a closed connection cannot leak a concurrently created gRPC channel.
* **Delegated, isolated `bigquery.Client.close()`:** Delegate REST teardown to `super().close()` (avoiding lazy `self._http` instantiation on unused clients and removing private `_auth_request.session` coupling) and isolate it from `_shared_bqstorage_client.transport.close()`.
* **Uniform `BigQueryReadClient` teardown:** Close `BigQueryReadClient` instances through the public `.transport.close()` API across both `Connection.close()` and `Client.close()`, removing redundant private `_grpc_channel.close()` handling.
* **Unchanged public signatures:** Keep `dbapi.connect(client=None, bqstorage_client=None, prefer_bqstorage_client=True)` and `dbapi.Connection.__init__` signatures unchanged.
* **Quality gates:** Maintain 100% statement and branch coverage across `google/cloud/bigquery` and `tests/unit`, passing `unit` and `unit_noextras`, `mypy`, `lint`, and `docs` (`sphinx-build -W`) in `packages/google-cloud-bigquery/`.

---

## Non-Goals

* Expanding `dbapi.connect()` / `Connection.__init__()` with the 46 flat keyword-only `bigquery.Client`, `ClientOptions`, and `QueryJobConfig` parameters — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).
* Adding an exception-rollback wrapper in `Connection.__init__()` to close an owned `bigquery.Client` on post-client init failure: a newly constructed `bigquery.Client()` has `_http_internal is None` and `_shared_bqstorage_client is None`, and neither eager caller-supplied `bqstorage_client` validation nor planned in-memory `QueryJobConfig` assembly opens any REST or gRPC transport on `client`. Once `Client.close()` delegates to `super().close()`, calling `client.close()` on an unused client is a no-op.
* Modifying `packages/google-cloud-core/` (`Client.close()` already checks `self._http_internal is not None`).
* Propagating custom `client_info` (the `google.api_core.client_info.ClientInfo` user-agent/telemetry metadata object) to auto-created `BigQueryReadClient` instances — tracked under [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Future Improvements.
* Modifying `packages/sqlalchemy-bigquery/`.

---

## Critical User Journeys (CUJs)

### CUJ 1: DDL, Reflection, `pool_pre_ping`, and Small Cached Queries Avoid gRPC Overhead

* **Given:** A caller opens a DB-API connection with `dbapi.connect()` (or via `sqlalchemy-bigquery`) in an environment with `google-cloud-bigquery-storage` installed, and executes `SELECT 1`, DDL, or a single-page cached query.
* **When:** The query completes and `conn.close()` runs.
* **Then:** `client._ensure_bqstorage_client()` is never called, no `BigQueryReadClient` gRPC channel is created, and `conn.close()` skips Storage teardown without error.

### CUJ 2: Multi-Page Result Sets Stream Automatically via Storage Read API

* **Given:** A caller opens a DB-API connection with `prefer_bqstorage_client=True` and `bqstorage_client=None` and fetches a multi-page query result.
* **When:** `cursor.fetchone()`, `fetchmany()`, or `fetchall()` invokes `Cursor._try_fetch()`.
* **Then:** `rows._is_bqstorage_eligible()` returns `True`, `Connection._get_bqstorage_client()` initializes and caches the `BigQueryReadClient` once under a lock, rows stream via `_bqstorage_fetch()`, and `Connection.close()` closes `transport`. If `google-cloud-bigquery-storage` is missing/outdated or blocked by a custom endpoint, `client._ensure_bqstorage_client()` emits its existing `UserWarning` once, `_get_bqstorage_client()` caches `None`, and subsequent fetches on that connection fall back to `iter(rows)` without repeating the warning.

### CUJ 3: Unused-Client Teardown Skips HTTP Initialization and Errors Do Not Block Remaining Teardown

* **Given:** A `bigquery.Client` has never performed an HTTP call (`_http_internal is None`), or a `dbapi.Connection` or `bigquery.Client` raises an exception during one teardown step (cursor close, REST close).
* **When:** `client.close()` or `conn.close()` runs.
* **Then:** Closing the unused client skips `self._http` instantiation and does not invoke `client_cert_source`; a teardown failure in one resource does not prevent attempting to close the remaining owned REST or gRPC resources.

---

## Technical Plan

### 1. Separating Query-Shape Eligibility from Dependency Import in `table.py`

In [`google/cloud/bigquery/table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py):

* `RowIterator._should_use_bqstorage(bqstorage_client, create_bqstorage_client)` currently mixes O(1) in-memory query-shape checks (`_table is not None`, `next_page_token is None`, `not _is_almost_completely_cached()`, `max_results is None`) with `BQ_STORAGE_VERSIONS.try_import(raise_if_error=True)`. Calling `_should_use_bqstorage()` from `Cursor._try_fetch()` before `Connection._get_bqstorage_client()` would short-circuit inside `table.py` when `google-cloud-bigquery-storage` is missing or outdated, preventing `Connection` from caching `None` and repeating `table.py`'s warning on every multi-page fetch.
* Extract the four O(1) in-memory checks into `RowIterator._is_bqstorage_eligible(self) -> bool` and call it from `RowIterator._should_use_bqstorage()`, preserving existing behavior for `to_arrow()`, `to_dataframe()`, and iterable helpers.

### 2. Lazy `BigQueryReadClient` Ownership and Fetch Flow Across `dbapi/connection.py` and `dbapi/cursor.py`

In [`google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py):

* `Client._ensure_bqstorage_client()` is a factory that returns a fresh caller-owned `BigQueryReadClient` (distinct from `Client._shared_bqstorage_client`, which `Client` owns for `ARROW` query results). When passed an existing `bqstorage_client`, `_ensure_bqstorage_client(bqstorage_client)` verifies `google-cloud-bigquery-storage` is importable and up to date, returning `bqstorage_client` or warning and returning `None`.
* `google.cloud.bigquery.dbapi` declares `threadsafety = 2` (threads may share a `Connection`, though not a `Cursor`). `Connection.__init__()` unconditionally initializes `self._bqstorage_lock = threading.Lock()` along with three Storage state attributes (`_bqstorage_client`, `_owns_bqstorage_client`, `_bqstorage_client_initialized`):
  * `not prefer_bqstorage_client`: `_bqstorage_client = None`, `_owns_bqstorage_client = False`, `_bqstorage_client_initialized = True`.
  * Caller-supplied `bqstorage_client is not None`: assign `self._bqstorage_client = client._ensure_bqstorage_client(bqstorage_client)` eagerly, `_owns_bqstorage_client = False`, `_bqstorage_client_initialized = True`.
  * Default lazy mode (`prefer_bqstorage_client=True` and `bqstorage_client is None`): `_bqstorage_client = None`, `_owns_bqstorage_client = False`, `_bqstorage_client_initialized = False`.
* Add `Connection._get_bqstorage_client(self)` using single-checked locking under `self._bqstorage_lock` (matching `Client._get_shared_bqstorage_client()` and avoiding unreachable inner branches under `branch = True` 100% coverage). Under the lock, it rejects a closed connection with `exceptions.ProgrammingError("Operating on a closed connection.")` (because `@_helpers.raise_on_closed` only decorates public methods without a leading underscore), initializes and caches `self._bqstorage_client` via `self._client._ensure_bqstorage_client()` if not yet initialized, sets `_owns_bqstorage_client = self._bqstorage_client is not None`, and marks `_bqstorage_client_initialized = True`. If `_ensure_bqstorage_client()` raises, `_bqstorage_client_initialized` remains `False` so subsequent calls can retry.
* Update `Connection` and `connect()` docstrings to document lazy `BigQueryReadClient` creation.

In [`google/cloud/bigquery/dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py):

* `Cursor._try_fetch()` checks `rows._is_bqstorage_eligible()` (O(1), zero I/O or imports). Only when eligible does it call `bqstorage_client = self.connection._get_bqstorage_client()`, which encapsulates all connection states (`prefer_bqstorage_client=False`, explicit client, lazy-uninitialized, lazy-cached client, and lazy-cached `None`) without exposing private `Connection` attributes to `Cursor`. When `bqstorage_client is not None`, `_try_fetch()` streams via `self._bqstorage_fetch(bqstorage_client)`, converts rows with `_helpers.to_bq_table_rows(...)`, and returns; otherwise it falls through to `self._query_data = iter(rows)`.

### 3. Coordinated, Isolated Teardown in `dbapi/connection.py`

In [`google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py):

* `Connection` tracks open cursors in `self._cursors_created` (a `weakref.WeakSet`) and tracks client ownership in existing `self._owns_client` (`True` when `Connection.__init__()` created `bigquery.Client()`).
* Under `self._bqstorage_lock`, `Connection.close()` sets `self._closed = True`, captures the owned `_bqstorage_client` (if `self._owns_bqstorage_client` is `True`), clears `_bqstorage_client = None` and `_owns_bqstorage_client = False`, and marks `_bqstorage_client_initialized = True`. This prevents a concurrent `_get_bqstorage_client()` call from attaching a new gRPC channel to a closed connection; no redundant inner `if self._closed:` check is added inside `close()` because `@_helpers.raise_on_closed` already guards `close()` before entry.
* Outside the lock, `Connection.close()` isolates three teardown phases with nested `try/finally` blocks:
  1. Close all open tracked cursors in `list(self._cursors_created)`. (Concurrent mutation of a single cursor is outside `threadsafety = 2`, so per-cursor `ProgrammingError` suppression is intentionally omitted.)
  2. Close `self._client` when `self._owns_client and self._client is not None` (preserving the existing defensive `is not None` guard).
  3. Close `bqstorage_client.transport` when `bqstorage_client is not None`.
* Explicit `getattr(transport, "_grpc_channel", None).close()` is removed because [`BigQueryReadGrpcTransport.close()`](../../../google-cloud-bigquery-storage/google/cloud/bigquery_storage_v1/services/big_query_read/transports/grpc.py) (`google-cloud-bigquery-storage >= 2.44.0`, `grpcio >= 1.59.0`) calls `self._logged_channel.close()`, which synchronously forwards `.close()` to `self._grpc_channel`.

### 4. Delegated, Isolated Teardown in `bigquery.Client.close()`

In [`google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py):

* Replace direct `_http._auth_request.session.close()` and `_http.close()` calls in `Client.close()` with `super().close()` (from [`google.cloud.client.Client.close()`](../../../google-cloud-core/google/cloud/client/__init__.py)), which skips REST cleanup when `self._http_internal is None` and delegates to `self._http_internal.close()` when populated. For standard `AuthorizedSession` instances, [`AuthorizedSession.close()`](../../../google-auth/google/auth/transport/requests.py) closes owned `_auth_request_session` while leaving caller-supplied `auth_request` sessions open.
* Wrap `super().close()` in `try/finally` so the `finally` block always acquires `self._shared_bqstorage_client_lock`, captures `self._shared_bqstorage_client`, resets `self._shared_bqstorage_client = None`, and calls `bqstorage_client.transport.close()` when the captured client is not `None` (even if `self._http_internal is None` or `super().close()` raises).

---

## Alternatives Considered

### Alternative 1: Keep Eager `BigQueryReadClient` Creation and Only Fix `close()`

* **Pros:** Avoids modifying `table.py` and `dbapi/cursor.py`, and keeps `BigQueryReadClient` initialization timing and missing-`bqstorage` warnings inside `dbapi.connect()`.
* **Cons:** Every `dbapi.connect()` with `prefer_bqstorage_client=True` and `google-cloud-bigquery-storage` installed opens and closes an unused gRPC channel on connections that never execute a Storage-eligible fetch (such as reflection, DDL, `pool_pre_ping`, or `NullPool` short queries), increasing latency, memory usage, and `os.fork()` exposure.
* **Reason for Rejection:** Lazy creation on the first Storage-eligible fetch avoids unused gRPC channels while preserving eager validation when a caller passes `bqstorage_client` explicitly.

### Alternative 2: Delegate `dbapi.Connection` to `bigquery.Client._get_shared_bqstorage_client()`

* **Pros:** Reuses `Client`'s existing lock-protected lazy `BigQueryReadClient` cache and `Client.close()` teardown, avoiding a second lock and Storage teardown path in `Connection`, and avoids opening two gRPC channels if the same `Client` also executes `ARROW` reads.
* **Cons:** Breaks two existing contracts:
  1. `test_client.py::test_get_shared_bqstorage_client_tries_again_if_unavailable` asserts that `Client._get_shared_bqstorage_client()` retries `_ensure_bqstorage_client()` on every call when `None` was returned, whereas DB-API requires caching `None` and warning at most once per connection.
  2. When a caller passes an explicit `client` (`_owns_client=False`, `bqstorage_client=None`) — as in `sqlalchemy-bigquery` 1.19.0 — `Connection.close()` currently owns and closes the auto-created `BigQueryReadClient`. Delegating to `client._get_shared_bqstorage_client()` would shift gRPC channel lifetime to `client.close()`, leaking channels for callers that close `Connection` without closing a shared `Client`.
* **Reason for Rejection:** Per-`Connection` lazy ownership preserves both `Client._get_shared_bqstorage_client()` retry semantics and `Connection.close()` ownership semantics for caller-supplied clients.

### Alternative 3: Bundle These Fixes With the 46-Parameter Flat `dbapi.connect()` Expansion

* **Pros:** One upstream PR instead of two.
* **Cons:** Blocks resource-lifecycle bugfixes and lazy Storage initialization behind API review of 46 new keyword-only `dbapi.connect()` parameters.
* **Reason for Rejection:** Splitting these changes allows DB-API callers and `bigquery.Client.close()` unused-client/error paths to receive the fixes independently once released, while keeping the follow-up PR focused on the new signature.

---

## Non-Functional Requirements

* **Backward Compatibility:** Public `dbapi.connect()` and `Connection.__init__()` signatures, eager validation of caller-supplied `bqstorage_client`, and `prefer_bqstorage_client=False` behavior are unchanged. When `prefer_bqstorage_client=True` and `bqstorage_client is None`, four observable events shift from `dbapi.connect()` to the first Storage-eligible fetch: (1) `BigQueryReadClient` gRPC channel creation latency, (2) any exception raised by `client._ensure_bqstorage_client()`, (3) population of the private `conn._bqstorage_client` attribute, and (4) the missing/outdated `bqstorage` or custom-endpoint `UserWarning` (omitted for connections that never execute a Storage-eligible query).
* **Thread Safety:** Under `dbapi.threadsafety = 2`, `self._bqstorage_lock` serializes lazy `BigQueryReadClient` creation with `Connection.close()` so `_ensure_bqstorage_client()` runs at most once per `Connection` and cannot populate a closed connection.
* **Quality Gates:** In `packages/google-cloud-bigquery/`, [`noxfile.py`](../../../google-cloud-bigquery/noxfile.py) must pass:
  * `unit-3.11` and `unit-3.15` (each parametrized over `unit` and `unit_noextras`, where `unit_noextras` runs unit tests without optional extras such as `google-cloud-bigquery-storage` installed),
  * `cover` (`branch = True` in `.coveragerc`, `--cov=google/cloud/bigquery --cov=tests/unit`, `--fail-under=100`),
  * `mypy-3.11` and `mypy-3.15` (using monorepo `mypy.ini`),
  * `lint` and `docs` (`sphinx-build -W`).

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| Existing DB-API and `Client.close()` unit tests assert eager `_bqstorage_client` creation, `_auth_request.session.close()`, `_transport.close()`, or `_grpc_channel.close()`. | Existing unit tests fail until updated. | Update the affected tests in `test_client.py`, `test_dbapi_connection.py`, and `test_dbapi_cursor.py` in the same phase as each source edit (detailed below). |
| Callers inspecting private `conn._bqstorage_client` immediately after `dbapi.connect()` | See `None` until the first Storage-eligible fetch. | `_bqstorage_client` is a private attribute; callers requiring an eager Storage client can pass `bqstorage_client=...` explicitly. |
| Deferred `_ensure_bqstorage_client()` failures (`UniverseMismatchError`, `MutualTLSChannelError`, transient gRPC errors, or `UserWarning` under `-W error`) | Errors that previously raised during `dbapi.connect()` now surface during `fetchone()`/`fetchall()` after `cursor.execute()` has executed and billed a BigQuery query job. | `_bqstorage_client_initialized` remains `False` if `_ensure_bqstorage_client()` raises, allowing retry. Callers requiring upfront Storage validation can pass an explicit `bqstorage_client`. |
| Exception replacement during multi-step nested `try/finally` teardown | If an earlier teardown step raises `ExcA` and a subsequent `finally` block raises `ExcB`, `ExcB` propagates with `ExcA` attached as `__context__` (and `Connection._closed` is already `True`, preventing retry). | Nested `try/finally` avoids raising `ExceptionGroup` from `close()`, preserving backward compatibility for callers catching concrete single exception types without `except*`. |
| Custom `_http` object lacking `.close()` passed to `bigquery.Client(_http=...)` | Calling `client.close()` raises `AttributeError` inside `super().close()` (matching `google-cloud-core`). | The outer `try/finally` still pops and closes `_shared_bqstorage_client` before `AttributeError` propagates. |
| Post-fetch `os.fork()` with `grpcio` | Once a Storage-eligible fetch initializes `_bqstorage_client`, that gRPC channel remains fork-unsafe. | Lazy creation avoids creating a `BigQueryReadClient` gRPC channel for connections that only run DDL, reflection, or small cached queries; callers must still avoid forking after Storage fetches (and other gRPC clients in the same process remain independent). |

---

## Additional Resources

* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — follow-up design adding 46 flat `dbapi.connect()` parameters on top of this PR.
* Upstream target files: [`client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py), [`table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py), [`dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py), [`dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py), [`noxfile.py`](../../../google-cloud-bigquery/noxfile.py).

---

## Detailed Implementation Plan

All modified files live under `packages/google-cloud-bigquery/`. Work is partitioned into four incremental phases; each phase leaves the package buildable and its targeted test suite green. Note that `noxfile.py` enforces `branch = True` and `--fail-under=100` across both `google/cloud/bigquery` and `tests/unit`, so new test code must not introduce uncovered branches.

### Phase 1: Delegated, Isolated `bigquery.Client.close()`

#### 1. [`google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) (Modify)

* **Scope:** Delegate REST cleanup to `super().close()` and isolate `_shared_bqstorage_client.transport.close()`.
* **Exact Replacement for `Client.close()`:**

  ```python
  def close(self):
      """Close the underlying transport objects, releasing system resources.

      This also closes the BigQuery Storage client that ``ARROW`` query
      results share.

      .. note::

          The client instance can be used for making additional requests even
          after closing, in which case the underlying connections are
          automatically re-created.
      """
      try:
          super().close()
      finally:
          with self._shared_bqstorage_client_lock:
              bqstorage_client = self._shared_bqstorage_client
              self._shared_bqstorage_client = None
          if bqstorage_client is not None:
              bqstorage_client.transport.close()
  ```

#### 2. [`tests/unit/test_client.py`](../../../google-cloud-bigquery/tests/unit/test_client.py) (Modify)

* **Scope:** Update existing `TestClient.test_close*` tests and cover unused-client, custom-`_http`, and failure-isolation branches.
* **Required Changes:**
  * Update `TestClient.test_close`: pass a mock `_http` without setting `_auth_request.session` (e.g., `http = mock.Mock(spec=["close"])`), call `client.close()`, and assert `http.close.assert_called_once_with()`.
  * Update `TestClient.test_close_closes_shared_bqstorage_client`: remove `http._auth_request.session = mock.Mock()` and assert `first.transport.close.assert_called_once_with()` and `second.transport.close.assert_not_called()`.
  * Add `test_close_unused_client_skips_http_initialization`: construct `client` with `client_options={"client_cert_source": mock_cert_source}` and no `_http`, call `client.close()`, and assert `client._http_internal is None` and `mock_cert_source.assert_not_called()`.
  * Add `test_close_unused_client_still_closes_shared_bqstorage_client`: construct `client` with `client_options={"client_cert_source": mock_cert_source}` and no `_http`, populate `_shared_bqstorage_client` via `_get_shared_bqstorage_client()`, call `client.close()`, and assert `client._http_internal is None`, `mock_cert_source.assert_not_called()`, and `shared_client.transport.close.assert_called_once_with()`.
  * Add `test_close_http_error_still_closes_shared_bqstorage_client`: configure `http.close.side_effect = RuntimeError("http boom")` alongside a populated `_shared_bqstorage_client`, assert `RuntimeError("http boom")` propagates, and assert `shared_client.transport.close.assert_called_once_with()`.

* **Phase 1 Checkpoint (from `packages/google-cloud-bigquery/`):**

  ```bash
  pytest tests/unit/test_client.py -k close
  nox -s mypy-3.15
  ```

---

### Phase 2: Isolated `dbapi.Connection.close()` Teardown

#### 1. [`google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) (Modify)

* **Scope:** Isolate tracked-cursor teardown, owned `self._client.close()`, and owned `bqstorage_client.transport.close()`; remove redundant `_grpc_channel.close()`.
* **Proposed Changes:**
  * Wrap cursor closing, owned `self._client.close()`, and owned `self._bqstorage_client.transport.close()` in nested `try/finally` blocks:

    ```python
    def close(self):
        """Close the connection and any cursors created from it.

        Any BigQuery clients explicitly passed to the constructor are *not*
        closed, only those created by the connection instance itself.
        """
        self._closed = True

        try:
            for cursor_ in list(self._cursors_created):
                if not cursor_._closed:
                    cursor_.close()
        finally:
            try:
                if self._owns_client and self._client is not None:
                    self._client.close()
            finally:
                if self._owns_bqstorage_client and self._bqstorage_client is not None:
                    self._bqstorage_client.transport.close()
    ```

    *(Phase 3 adds `self._bqstorage_lock` synchronization to `Connection.close()` when lazy initialization is introduced.)*

#### 2. [`tests/unit/test_dbapi_connection.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py) (Modify)

* **Scope:** Align existing tests with transport-only Storage teardown and add failure-isolation tests.
* **Required Changes:**
  * Remove `mock_client.transport._grpc_channel = mock.Mock(spec=["close"])` from `_mock_bqstorage_client()` and remove the `_grpc_channel.close` assertion from `test_close_does_not_close_bigquery_clients_passed_to_it`.
  * Collapse `_verify_close_closes_all_created_bigquery_clients`, `test_close_closes_all_created_bigquery_clients`, and `test_close_closes_all_created_bigquery_clients_no_grpc_channel` into a single `test_close_closes_all_created_bigquery_clients` asserting `client.close.assert_called_once_with()` and `bqstorage_client.transport.close.assert_called_once_with()`.
  * Add `test_close_cursor_error_still_closes_owned_clients`: attach a cursor whose `close()` raises `RuntimeError("cursor boom")` to a connection owning both `client` and `bqstorage_client`, assert `RuntimeError("cursor boom")` propagates, and assert both `client.close()` and `bqstorage_client.transport.close()` were called once.
  * Add `test_close_client_error_still_closes_bqstorage_transport`: set `client.close.side_effect = RuntimeError("client boom")` on a connection owning both `client` and `bqstorage_client`, assert `RuntimeError("client boom")` propagates, and assert `bqstorage_client.transport.close()` was called once.

* **Phase 2 Checkpoint (from `packages/google-cloud-bigquery/`):**

  ```bash
  pytest tests/unit/test_dbapi_connection.py
  ```

---

### Phase 3: Lazy `BigQueryReadClient` Across `table.py`, `dbapi/connection.py`, and `dbapi/cursor.py`

#### 1. [`google/cloud/bigquery/table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py) (Modify)

* **Scope:** Extract pure O(1) query-shape eligibility into `RowIterator._is_bqstorage_eligible()`.
* **Exact Addition and Update:**

  ```python
  def _is_bqstorage_eligible(self) -> bool:
      """Return True if this iterator's query shape is eligible for the BigQuery Storage API."""
      if self._table is None:
          return False

      # The developer has already started paging through results if
      # next_page_token is set.
      if hasattr(self, "next_page_token") and self.next_page_token is not None:
          return False

      if self._is_almost_completely_cached():
          return False

      if self.max_results is not None:
          return False

      return True
  ```

  In `RowIterator._should_use_bqstorage()`, replace those four inline checks with `if not self._is_bqstorage_eligible(): return False`, leaving the leading `using_bqstorage_api` guard and trailing `BQ_STORAGE_VERSIONS.try_import(raise_if_error=True)` block unchanged.

#### 2. [`google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) (Modify)

* **Scope:** Lazy `BigQueryReadClient` state, thread-safe `_get_bqstorage_client()`, lock-coordinated `Connection.close()`, and docstring updates.
* **Imports:** Add `import threading` and import `exceptions` from `google.cloud.bigquery.dbapi`.
* **Exact `Connection.__init__()`, `_get_bqstorage_client()`, and `close()`:**

  ```python
  def __init__(
      self,
      client=None,
      bqstorage_client=None,
      prefer_bqstorage_client=True,
  ):
      if client is None:
          client = bigquery.Client()
          self._owns_client = True
      else:
          self._owns_client = False

      self._client = client
      self._closed = False
      self._cursors_created = weakref.WeakSet()
      self._bqstorage_lock = threading.Lock()

      if not prefer_bqstorage_client:
          self._bqstorage_client = None
          self._owns_bqstorage_client = False
          self._bqstorage_client_initialized = True
      elif bqstorage_client is not None:
          # Validate caller-supplied bqstorage_client eagerly.
          self._bqstorage_client = client._ensure_bqstorage_client(bqstorage_client)
          self._owns_bqstorage_client = False
          self._bqstorage_client_initialized = True
      else:
          # Defer creating an owned BigQueryReadClient until a Storage-eligible fetch.
          self._bqstorage_client = None
          self._owns_bqstorage_client = False
          self._bqstorage_client_initialized = False

  def _get_bqstorage_client(self):
      """Return the BigQuery Storage client, initializing it lazily if needed."""
      with self._bqstorage_lock:
          if self._closed:
              raise exceptions.ProgrammingError("Operating on a closed connection.")
          if not self._bqstorage_client_initialized:
              self._bqstorage_client = self._client._ensure_bqstorage_client()
              self._owns_bqstorage_client = self._bqstorage_client is not None
              self._bqstorage_client_initialized = True
          return self._bqstorage_client

  def close(self):
      """Close the connection and any cursors created from it.

      Any BigQuery clients explicitly passed to the constructor are *not*
      closed, only those created by the connection instance itself.
      """
      with self._bqstorage_lock:
          self._closed = True
          bqstorage_client = (
              self._bqstorage_client if self._owns_bqstorage_client else None
          )
          self._bqstorage_client = None
          self._owns_bqstorage_client = False
          self._bqstorage_client_initialized = True

      try:
          for cursor_ in list(self._cursors_created):
              if not cursor_._closed:
                  cursor_.close()
      finally:
          try:
              if self._owns_client and self._client is not None:
                  self._client.close()
          finally:
              if bqstorage_client is not None:
                  bqstorage_client.transport.close()
  ```

* **Exact `bqstorage_client` Docstring Parameter Update (in both `Connection` and `connect()`):**

  ```text
        bqstorage_client(\
            Optional[google.cloud.bigquery_storage_v1.BigQueryReadClient] \
        ):
            A client that uses the faster BigQuery Storage API to fetch rows from
            BigQuery. If not passed and ``prefer_bqstorage_client`` is ``True``,
            it is created lazily on the first Storage-eligible result fetch using
            the same credentials as ``client`` (provided that BigQuery Storage
            dependencies are installed).
  ```

#### 3. [`google/cloud/bigquery/dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py) (Modify)

* **Scope:** Trigger lazy `BigQueryReadClient` creation in `Cursor._try_fetch()` only for Storage-eligible iterators.
* **Exact Update in `Cursor._try_fetch()`:**

  ```python
  if rows._is_bqstorage_eligible():
      bqstorage_client = self.connection._get_bqstorage_client()
      if bqstorage_client is not None:
          rows_iterable = self._bqstorage_fetch(bqstorage_client)
          self._query_data = _helpers.to_bq_table_rows(rows_iterable)
          return

  self._query_data = iter(rows)
  ```

#### 4. [`tests/unit/test_dbapi_connection.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py) and [`tests/unit/test_dbapi_cursor.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_cursor.py) (Modify)

* **Scope:** Update existing eager-init tests and add lazy-init, caching, closed-connection, concurrency, and cursor-fetch tests targeting 100% branch coverage across `unit` and `unit_noextras`.
* **Required Changes in `test_dbapi_connection.py`:**
  * Update `test_connect_wo_client`: assert `connection._bqstorage_client is None` and `mock_client.return_value._ensure_bqstorage_client.assert_not_called()`.
  * Update `test_connect_w_client`: assert `mock_client._ensure_bqstorage_client.assert_not_called()` and `connection._bqstorage_client is None`; call `connection._get_bqstorage_client()` twice and assert `_ensure_bqstorage_client.assert_called_once_with()` and both calls return `mock_bqstorage_client`.
  * Update `test_close_closes_all_created_bigquery_clients`, `test_close_cursor_error_still_closes_owned_clients`, and `test_close_client_error_still_closes_bqstorage_transport`: call `connection._get_bqstorage_client()` while `bqstorage_client_patcher` is active before calling `connection.close()`.
  * Add `test_get_bqstorage_client_caches_none`: verify `_ensure_bqstorage_client` returning `None` is called once across repeated `_get_bqstorage_client()` calls and `connection.close()` skips Storage teardown.
  * Add `test_get_bqstorage_client_retries_after_exception`: verify that if `_ensure_bqstorage_client` raises on the first call, `_bqstorage_client_initialized` remains `False` and a subsequent call retries and caches the returned client.
  * Add `test_get_bqstorage_client_raises_on_closed_connection`: close a lazy connection before initialization, assert `connection._get_bqstorage_client()` raises `ProgrammingError("Operating on a closed connection.")`, and assert `_ensure_bqstorage_client.assert_not_called()`.
  * Add `test_close_skips_uninitialized_bqstorage_client`: verify closing an owned connection without calling `_get_bqstorage_client()` closes `client` and never calls `_ensure_bqstorage_client()`.
  * Add `test_get_bqstorage_client_concurrent_calls_initialize_once`: use two threads synchronized with `threading.Barrier` to call `connection._get_bqstorage_client()` concurrently and assert `_ensure_bqstorage_client.assert_called_once_with()`.
* **Required Changes in `test_dbapi_cursor.py`:**
  * Update `_mock_rows()` to bind `mock_rows._is_bqstorage_eligible = functools.partial(bq_table.RowIterator._is_bqstorage_eligible, mock_rows)` alongside `_should_use_bqstorage` and `_is_almost_completely_cached`.
  * Add `test_fetchall_lazy_bqstorage_fetch` (`pytest.importorskip("google.cloud.bigquery_storage")` and `pytest.importorskip("pyarrow")`): use `_mock_client(rows=row_data, total_rows=1000)` with `mock_client._ensure_bqstorage_client.return_value = mock_bqstorage_client`, open `dbapi.connect(client=mock_client)`, assert `_ensure_bqstorage_client.assert_not_called()` before fetch, run `cursor.fetchall()`, and assert `_ensure_bqstorage_client.assert_called_once_with()` and `mock_bqstorage_client.create_read_session.assert_called_once()`.
  * Add `test_fetchall_lazy_bqstorage_fallback_caches_none` (runs in both `unit` and `unit_noextras`): use `_mock_client(rows=row_data, total_rows=1000)` with `mock_client._ensure_bqstorage_client.return_value = None`, execute and fetch twice on the same connection, and assert `_ensure_bqstorage_client.assert_called_once_with()` and REST rows are returned on both fetches.
  * Add `test_fetchall_small_or_cached_query_skips_bqstorage`: verify zero `_ensure_bqstorage_client()` calls both when `rows._table is None` (inline single-page `query_and_wait` response, `total_rows == len(rows)`) and when `_is_almost_completely_cached()` is `True` (`_first_page_response={"rows": [1, 2]}`, `_items_key="rows"`, `_next_token="pageToken"`, `next_page_token=None`).
  * Add `test_fetchall_prefer_bqstorage_client_false_skips_bqstorage`: open `dbapi.connect(client=mock_client, prefer_bqstorage_client=False)` with `total_rows=1000`, run `cursor.fetchall()`, and assert `_ensure_bqstorage_client.assert_not_called()`.

* **Phase 3 Checkpoint (from `packages/google-cloud-bigquery/`):**

  ```bash
  pytest tests/unit/test_table.py tests/unit/test_dbapi_connection.py tests/unit/test_dbapi_cursor.py
  ```

---

### Phase 4: Full Quality Gates

Run from `packages/google-cloud-bigquery/`:

```bash
rm -f .coverage .coverage.*
nox -s unit-3.11 unit-3.15
nox -s cover
nox -s mypy-3.11 mypy-3.15 lint docs
```

In `noxfile.py`, `unit` is parametrized over `["unit", "unit_noextras"]`, so `unit-3.11 unit-3.15` validates both variants on both Python versions before `cover` enforces `--fail-under=100` with `branch = True`. Because `mypy` is parametrized over Python `3.11`–`3.15`, naming `mypy-3.11 mypy-3.15` matches the local Python versions used for `unit`.

---

### Untouched Packages

* `packages/google-cloud-core/` — `Client.close()` already checks `self._http_internal is not None`.
* `packages/sqlalchemy-bigquery/` — gains lazy `BigQueryReadClient` and isolated teardown upon upgrading `google-cloud-bigquery`.
