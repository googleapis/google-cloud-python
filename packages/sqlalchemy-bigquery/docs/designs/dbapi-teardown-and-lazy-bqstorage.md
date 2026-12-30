# Upstream `google-cloud-bigquery` Teardown Isolation and Lazy `BigQueryReadClient`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-29
* **Audience:** `google-cloud-bigquery` and `sqlalchemy-bigquery` maintainers reviewing upstream DB-API and `bigquery.Client` resource-lifecycle changes.
* **Baseline:** `google-cloud-bigquery` monorepo `HEAD`, `requires-python = ">=3.11"`; required package floors `google-cloud-core >= 2.4.1`, `google-auth >= 2.14.1`; optional `[bqstorage]` extra floors `google-cloud-bigquery-storage >= 2.44.0`, `grpcio >= 1.59.0` (runtime `_MIN_BQ_STORAGE_VERSION = 2.0.0`).
* **Roadmap:** Milestone `GCB-1` (`<= gcb-3.M1`) in [`2.0-roadmap.md`](./2.0-roadmap.md).
* **Direct Dependencies:** None (runs in parallel with `sqlalchemy-bigquery` prep PRs).

---

## Overview

This design specifies a single PR in `packages/google-cloud-bigquery/` that fixes three resource-lifecycle defects in the DB-API layer ([`dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py), [`dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py)), query row iteration ([`table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py)), and [`bigquery.Client.close()`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) without changing the `dbapi.connect()` or `Connection.__init__()` public signatures. Separating these changes allows them to be reviewed and released ahead of the 46-parameter DB-API signature expansion in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

---

## The Problem

1. **Eager `BigQueryReadClient` creation on every `dbapi.connect()`:** `Connection.__init__()` calls `client._ensure_bqstorage_client()` whenever `prefer_bqstorage_client=True` and `bqstorage_client is None`, opening a gRPC channel during `connect()` regardless of whether the connection ever uses the BigQuery Storage Read API. Connections that only run reflection, DDL, `pool_pre_ping` (`SELECT 1`), or small cached queries pay gRPC startup latency and memory overhead and incur `grpcio` post-fork hazards despite never performing a Storage read. Currently, `Cursor._try_fetch()` reads `self.connection._bqstorage_client` directly and passes it to `RowIterator._should_use_bqstorage(bqstorage_client, create_bqstorage_client=False)`, which checks both query-shape eligibility and whether `google-cloud-bigquery-storage` can be imported.
2. **Unisolated `Connection.close()` teardown, concurrency races, and redundant gRPC channel handling:** In `Connection.close()`, closing tracked cursors (`self._cursors_created`), closing an owned `self._client`, and closing an owned `self._bqstorage_client` transport run sequentially without isolation. An exception while closing a tracked cursor skips closing owned `self._client` and `self._bqstorage_client`, and an exception in `self._client.close()` skips closing `self._bqstorage_client.transport` while the connection is already marked `_closed = True`. Under `dbapi.threadsafety = 2` (threads may share a `Connection`, though not a `Cursor`), [`@_helpers.raise_on_closed`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/_helpers.py) checks `self._closed` outside any lock, permitting concurrent `close()`/`close()` and `close()`/`cursor()` TOCTOU races (double client teardown, `WeakSet` mutation during iteration, or returning an open cursor on a closed connection). In addition, `Connection.close()` runs a null-guarded private `getattr(transport, "_grpc_channel", None)` close after `transport.close()`, even though `BigQueryReadGrpcTransport.close()` already closes the underlying gRPC channel synchronously across all runtime-supported `google-cloud-bigquery-storage >= 2.0.0` versions.
3. **Unused-client side effects, private-attribute coupling, and unisolated teardown in `bigquery.Client.close()`:** `bigquery.Client` inherits from [`google.cloud.client.Client`](../../../google-cloud-core/google/cloud/client/__init__.py), which lazily populates `self._http_internal` on first read of `self._http` (configuring mTLS via `client_cert_source` when enabled) and guards `if self._http_internal is not None: self._http_internal.close()` in its `close()`. However, `bigquery.Client.close()` overrides `close()` without calling `super().close()`. Instead, it calls `self._http._auth_request.session.close()` and `self._http.close()` directly before closing `self._shared_bqstorage_client` (the `Client`-owned Storage client shared across `to_arrow()` / Arrow-formatted query result downloads). This causes four issues:
   * Closing an unused client (`_http_internal is None`) evaluates `self._http`, instantiating `AuthorizedSession` and invoking `client_cert_source` solely to close it.
   * Accessing `_auth_request.session` assumes every custom `_http` object exposes `_auth_request`, double-closes owned auth sessions already closed by [`AuthorizedSession.close()`](../../../google-auth/google/auth/transport/requests.py) (`google-auth >= 2.14.1`), and closes caller-supplied `auth_request` sessions that `AuthorizedSession.close()` leaves open.
   * An exception during REST teardown skips closing `self._shared_bqstorage_client`.
   * `Client.close()` calls private `bqstorage_client._transport.close()` rather than the public `BigQueryReadClient.transport.close()` property used by `BigQueryReadClient.__exit__()` and `Connection.close()`.

---

## Goals

* **Lazy `BigQueryReadClient` creation:** Defer creating an owned `BigQueryReadClient` in `dbapi.Connection` until a result set's query shape is eligible for the BigQuery Storage API. Initialize and cache the client (or `None` when Storage is unavailable or blocked by a custom BigQuery API endpoint) at most once per `Connection` under a lock, while preserving eager validation for caller-supplied `bqstorage_client` and no-op behavior for `prefer_bqstorage_client=False`.
* **Thread-safe, isolated `dbapi.Connection.close()`:** Eliminate `Connection.close()` / `Connection.cursor()` / lazy Storage init races under `dbapi.threadsafety = 2` without blocking REST-only cursor creation on gRPC startup, and ensure tracked-cursor teardown, owned `bigquery.Client.close()`, and owned `BigQueryReadClient.transport.close()` are each attempted even if an earlier phase raises.
* **Delegated, isolated `bigquery.Client.close()`:** Delegate REST teardown to `super().close()` (skipping HTTP/mTLS initialization on unused clients and removing private `_auth_request.session` coupling) and isolate it from `_shared_bqstorage_client.transport.close()`.
* **Public `.transport.close()` in `Connection.close()` and `Client.close()`:** Close `BigQueryReadClient` instances through the public `.transport.close()` property in both `Connection.close()` and `Client.close()`, removing redundant private `_grpc_channel` teardown from `Connection.close()`.
* **Unchanged public signatures:** Keep `dbapi.connect(client=None, bqstorage_client=None, prefer_bqstorage_client=True)` and `dbapi.Connection.__init__` signatures unchanged.

---

## Non-Goals

* Expanding `dbapi.connect()` / `Connection.__init__()` with flat keyword-only `bigquery.Client`, `ClientOptions`, and `QueryJobConfig` parameters — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).
* Adding an exception-rollback wrapper in `Connection.__init__()` to close an owned `bigquery.Client` on post-client init failure: a newly constructed `bigquery.Client()` has `_http_internal is None` and `_shared_bqstorage_client is None`, and neither eager caller-supplied `bqstorage_client` validation nor the follow-up in-memory `QueryJobConfig` assembly in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) opens any REST or gRPC transport on `client`. Once `Client.close()` delegates to `super().close()`, calling `client.close()` on an unused client is a no-op.
* Refactoring unrelated `_transport.close()` calls in `RowIterator.to_arrow()` (`table.py`) or `magics/magics.py`: both already wrap teardown in `try/finally`, and changing them does not simplify DB-API. (`table.py` is modified only to extract query-shape eligibility for DB-API.)
* Modifying `packages/google-cloud-core/` (`Client.close()` already checks `self._http_internal is not None`).
* Propagating custom `client_info` (the `google.api_core.client_info.ClientInfo` user-agent/telemetry metadata object) to auto-created `BigQueryReadClient` instances — tracked under [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Future Improvements.
* Modifying `packages/sqlalchemy-bigquery/`.

---

## Critical User Journeys (CUJs)

### CUJ 1: DDL, Reflection, `pool_pre_ping`, and Small Cached Queries Avoid gRPC Overhead

* **Given:** A caller opens a DB-API connection with `dbapi.connect()` (or via `sqlalchemy-bigquery`) in an environment with `google-cloud-bigquery-storage` installed, and executes `SELECT 1`, DDL, or a single-page cached query.
* **When:** The query results are fetched and the connection is closed.
* **Then:** No `BigQueryReadClient` or gRPC channel is created during connect or fetch, and closing the connection skips Storage teardown without error.

### CUJ 2: Multi-Page Result Sets Stream Lazily via Storage Read API

* **Given:** A caller opens a DB-API connection with `prefer_bqstorage_client=True` and `bqstorage_client=None` and executes a query returning a multi-page result set.
* **When:** The caller fetches rows (`fetchone()`, `fetchmany()`, or `fetchall()`) and later closes the connection.
* **Then:** The connection creates and caches a `BigQueryReadClient` on the first eligible fetch, streams rows over the Storage Read API, and closes the Storage transport when the connection closes. If `google-cloud-bigquery-storage` is missing/outdated or blocked by a custom BigQuery API endpoint, the connection emits the existing `UserWarning` once, caches the unavailability result, and falls back to REST pagination on that fetch and all subsequent fetches without repeating the warning.

### CUJ 3: Unused-Client Teardown Skips HTTP Initialization and Errors Do Not Block Remaining Teardown

* **Given:** A `bigquery.Client` has never made an HTTP request, or a `dbapi.Connection` or `bigquery.Client` raises an exception during one teardown phase (cursor close or REST close).
* **When:** `client.close()` or `conn.close()` runs.
* **Then:** Closing the unused client does not initialize an HTTP session or invoke `client_cert_source`, and an exception during one teardown phase does not prevent attempting to close remaining owned REST or gRPC resources.

---

## Technical Plan

### 1. Separating Query-Shape Eligibility from Dependency Import in `table.py`

In [`google/cloud/bigquery/table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py):

* `RowIterator._should_use_bqstorage(bqstorage_client, create_bqstorage_client)` currently checks three things in sequence: (1) a leading `using_bqstorage_api` guard (`bqstorage_client or create_bqstorage_client`), (2) four in-memory query-shape checks (`_table is not None`, `next_page_token is None`, not `_is_almost_completely_cached()`, and `max_results is None`), and (3) `BQ_STORAGE_VERSIONS.try_import(raise_if_error=True)` (which catches missing/outdated Storage errors, emits `table.py`'s warning, and returns `False`). Here `_is_almost_completely_cached()` checks whether the first REST response page already holds all (or nearly all) rows—specifically when `max_results` is satisfied, no next-page token exists, or cached rows meet `ALMOST_COMPLETELY_CACHED_RATIO * total_rows`.
* Calling `_should_use_bqstorage()` from `Cursor._try_fetch()` before `Connection._get_bqstorage_client()` would fail inside `table.py`'s `try_import` block when `google-cloud-bigquery-storage` is missing or outdated, preventing `Connection` from caching `None` and causing `table.py` to emit its warning on every multi-page fetch.
* Extract the four in-memory query-shape checks into `RowIterator._is_bqstorage_eligible(self) -> bool` and call it from `RowIterator._should_use_bqstorage()`, keeping existing behavior unchanged for `to_arrow()`, `to_dataframe()`, and iterable helpers.

### 2. Lazy `BigQueryReadClient` Ownership and Fetch Flow Across `dbapi/connection.py` and `dbapi/cursor.py`

In [`google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py):

* `Client._ensure_bqstorage_client()` creates and returns a new caller-owned `BigQueryReadClient` (distinct from `Client._shared_bqstorage_client`). When passed an existing `bqstorage_client`, it verifies `google-cloud-bigquery-storage` is importable and up to date, returning `bqstorage_client` or warning and returning `None`. When called with no arguments, it also returns `None` (with a warning) if a custom BigQuery API endpoint (a non-default `ClientOptions.api_endpoint` or `BIGQUERY_EMULATOR_HOST`) is configured without a matching Storage endpoint.
* `Connection.__init__()` handles three modes:
  * `prefer_bqstorage_client=False`: Storage is disabled (`_bqstorage_client = None`, marked initialized).
  * Explicit `bqstorage_client`: validated eagerly via `client._ensure_bqstorage_client(bqstorage_client)`, storing its return value (`bqstorage_client` or `None`) with `_owns_bqstorage_client = False` and marked initialized.
  * Default lazy mode (`prefer_bqstorage_client=True` and `bqstorage_client is None`): deferred (`_bqstorage_client = None`, `_owns_bqstorage_client = False`, uninitialized).
* `Connection._get_bqstorage_client(self)` uses single-checked locking under `self._bqstorage_lock`. Under the lock, it first verifies the connection is open (acquiring `self._lock` briefly). Only when uninitialized does it call `self._client._ensure_bqstorage_client()`, store the result, set `_owns_bqstorage_client = self._bqstorage_client is not None`, and mark initialization complete. If `_ensure_bqstorage_client()` raises an exception, initialization remains unmarked so subsequent calls can retry.
* Update `Connection` and `connect()` docstrings to describe lazy `BigQueryReadClient` creation in user-facing terms.

In [`google/cloud/bigquery/dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py):

* `Cursor._try_fetch()` inspects `rows` (the query's `RowIterator` returned by `client.query_and_wait()` or `QueryJob.result()`). When `rows._is_bqstorage_eligible()` is `True`, it calls `self.connection._get_bqstorage_client()`. This single-method boundary is behaviorally equivalent to `_should_use_bqstorage()`'s leading `using_bqstorage_api` guard and `try_import` check across all three `Connection` modes: disabled connections return `None` immediately, explicit clients were already validated via `_ensure_bqstorage_client()` at `__init__()` time, and lazy connections invoke `_ensure_bqstorage_client()` once. If a Storage client is returned, `_try_fetch()` streams via `_bqstorage_fetch()`; otherwise it falls back to REST pagination via `iter(rows)`.

### 3. Two-Lock Concurrency Coordination and Nested `try/finally` Teardown in `dbapi/connection.py`

In [`google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py):

* `Connection` holds all live (not-yet-garbage-collected) cursors created from it in `self._cursors_created` (a `weakref.WeakSet`) and tracks client ownership in existing `self._owns_client`.
* To eliminate `threadsafety = 2` races (`close()`/`close()`, `close()`/`cursor()`, and `close()`/`_get_bqstorage_client()`) without blocking REST-only `cursor()` calls behind Storage gRPC initialization, remove the unlocked `@_helpers.raise_on_closed` class decorator from `Connection` (keeping it on `Cursor`) and coordinate lifecycle state with two locks in a strict acyclic hierarchy (**`_bqstorage_lock` -> `_lock`**, preventing deadlock):
  * **`self._lock` (fast in-memory lifecycle lock, never held across I/O):** Protects `_closed`, `_cursors_created`, and `_owns_client`. `commit()`, `cursor()`, `close()`, and `_get_bqstorage_client()` each call `self._check_closed()` while holding `self._lock`. `cursor()` checks closed state and adds the new cursor to `_cursors_created` atomically under `self._lock`, never waiting on `_bqstorage_lock`. `close()` checks closed state, sets `_closed = True`, snapshots and clears `_cursors_created`, and claims/clears `_owns_client` atomically under `self._lock`.
  * **`self._bqstorage_lock` (lazy Storage init lock):** After releasing `self._lock`, `close()` acquires `self._bqstorage_lock` to wait for any in-flight `_ensure_bqstorage_client()` call and atomically claim and clear `_bqstorage_client` / `_owns_bqstorage_client` (marking initialization complete).
* Outside both locks, `Connection.close()` isolates three teardown phases using nested `try/finally` blocks:
  1. Close each open cursor in the snapshotted `cursors` list.
  2. Close the claimed owned `client` if non-`None`.
  3. Close `bqstorage_client.transport` if non-`None`.
* The legacy null-guarded `_grpc_channel` close is removed because [`BigQueryReadGrpcTransport.close()`](../../../google-cloud-bigquery-storage/google/cloud/bigquery_storage_v1/services/big_query_read/transports/grpc.py) closes the underlying channel across all runtime-supported `google-cloud-bigquery-storage >= 2.0.0` versions (pre-2.28 closed `self.grpc_channel` directly; 2.28+ calls `self._logged_channel.close()`, which synchronously forwards to `self._grpc_channel.close()` via `grpc._interceptor._Channel.close()`).

### 4. Delegated, Isolated Teardown in `bigquery.Client.close()`

In [`google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py):

* Replace direct `_http._auth_request.session.close()` and `_http.close()` calls in `Client.close()` with `super().close()` (from [`google.cloud.client.Client.close()`](../../../google-cloud-core/google/cloud/client/__init__.py)), which skips REST cleanup when `self._http_internal is None` and calls `self._http_internal.close()` when populated. For `AuthorizedSession` instances (`google-auth >= 2.14.1`), [`AuthorizedSession.close()`](../../../google-auth/google/auth/transport/requests.py) closes owned `_auth_request_session` while leaving caller-supplied `auth_request` sessions open.
* Wrap `super().close()` in `try/finally` so the `finally` block acquires `self._shared_bqstorage_client_lock`, captures `self._shared_bqstorage_client`, resets `self._shared_bqstorage_client = None`, and calls `bqstorage_client.transport.close()` when non-`None`.

---

## Alternatives Considered

### Alternative 1: Keep Eager `BigQueryReadClient` Creation and Only Fix `close()`

* **Pros:** Avoids modifying `table.py` and `dbapi/cursor.py`, and keeps `BigQueryReadClient` initialization timing and missing-`bqstorage` warnings inside `dbapi.connect()`.
* **Cons:** Every `dbapi.connect()` with `prefer_bqstorage_client=True` and `google-cloud-bigquery-storage` installed opens and closes an unused gRPC channel on connections that never execute a Storage-eligible fetch (reflection, DDL, `pool_pre_ping`, or `NullPool` short queries), increasing latency, memory usage, and `os.fork()` exposure.
* **Reason for Rejection:** Lazy creation on the first Storage-eligible fetch avoids unused gRPC channels while preserving eager validation when a caller passes `bqstorage_client` explicitly.

### Alternative 2: Delegate `dbapi.Connection` to `bigquery.Client._get_shared_bqstorage_client()`

* **Pros:** Reuses `Client`'s existing lock-protected lazy `BigQueryReadClient` cache and `Client.close()` teardown, avoiding a second lock and Storage teardown path in `Connection` and avoiding two gRPC channels when the same `Client` also executes `to_arrow()` reads.
* **Cons:** Breaks two existing contracts:
  1. `test_client.py::test_get_shared_bqstorage_client_tries_again_if_unavailable` asserts that `Client._get_shared_bqstorage_client()` retries `_ensure_bqstorage_client()` on every call when `None` was returned, whereas DB-API requires caching `None` and warning at most once per connection.
  2. When a caller passes an explicit `client` (`_owns_client=False`, `bqstorage_client=None`) — as in `sqlalchemy-bigquery` 1.19.0 — `Connection` owns and closes the auto-created `BigQueryReadClient`. Delegating to `client._get_shared_bqstorage_client()` would shift gRPC channel lifetime to `client.close()`, leaking channels for callers that close `Connection` without closing a shared `Client`.
* **Reason for Rejection:** Per-`Connection` lazy ownership preserves both `Client._get_shared_bqstorage_client()` retry semantics and `Connection` ownership semantics for caller-supplied clients.

### Alternative 3: Use `contextlib.ExitStack` or Python 3.11+ `ExceptionGroup` Instead of Nested `try/finally` in `Connection.close()`

* **Pros:** `contextlib.ExitStack` isolates sibling cursors from one another in addition to isolating `client` and `bqstorage_client.transport`; `ExceptionGroup` surfaces all teardown exceptions rather than replacing an earlier exception.
* **Cons:** `ExitStack` requires registering callbacks in reverse (LIFO) order relative to execution order, which is less idiomatic than `try/finally` for a three-phase teardown; raising `ExceptionGroup` from `close()` would break callers catching concrete single exception types without `except*`.
* **Reason for Rejection:** Nested `try/finally` provides direct top-to-bottom readability and preserves single-exception `__context__` propagation matching existing callers.

### Alternative 4: Bundle These Fixes With the Flat `dbapi.connect()` Expansion

* **Pros:** One upstream PR instead of two.
* **Cons:** Blocks resource-lifecycle bugfixes and lazy Storage initialization behind API review of the DB-API signature expansion.
* **Reason for Rejection:** Splitting these changes delivers the DB-API and `bigquery.Client.close()` fixes independently while keeping the follow-up PR focused on the new signature.

---

## Non-Functional Requirements

* **Backward Compatibility:** Public `dbapi.connect()` and `Connection.__init__()` signatures, eager validation of caller-supplied `bqstorage_client`, and `prefer_bqstorage_client=False` behavior are unchanged. When `prefer_bqstorage_client=True` and `bqstorage_client is None`, four observable behaviors shift from `dbapi.connect()` to the first Storage-eligible fetch: (1) `BigQueryReadClient` gRPC channel creation, (2) any exception raised by `client._ensure_bqstorage_client()`, (3) population of the private `conn._bqstorage_client` attribute, and (4) the missing/outdated `bqstorage` or custom-endpoint `UserWarning` (omitted for connections that never execute a Storage-eligible query).
* **Thread Safety:** Under `dbapi.threadsafety = 2`, `self._lock` serializes `close()`, `cursor()`, and `commit()` without blocking on Storage initialization, while `self._bqstorage_lock` serializes lazy `BigQueryReadClient` creation with `Connection.close()` so `_ensure_bqstorage_client()` completes and caches a result at most once per `Connection` (retrying if it raises) and cannot leak a channel on a closed connection.
* **Quality Gates:** In `packages/google-cloud-bigquery/`, [`noxfile.py`](../../../google-cloud-bigquery/noxfile.py) must pass:
  * `unit-3.11` and `unit-3.15` (the two versions parametrized over both `unit` and `unit_noextras`, where `unit_noextras` runs unit tests without optional extras such as `google-cloud-bigquery-storage` installed),
  * `cover` (`branch = True` in `.coveragerc`, `--cov=google/cloud/bigquery --cov=tests/unit`, `--fail-under=100`),
  * `mypy-3.11` and `mypy-3.15` (using monorepo `mypy.ini`),
  * `lint` and `docs` (`sphinx-build -W`),
  * Pre-merge CI verification: existing `tests/system/test_client.py::test_close_releases_open_sockets` under `nox -s system` when GCP credentials are available (not a blocking local gate).

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| Existing unit tests asserting eager `_bqstorage_client` creation, `_auth_request.session.close()`, `_transport.close()`, or `_grpc_channel.close()` | Existing unit tests fail until updated. | Update the affected tests in `test_client.py`, `test_dbapi_connection.py`, and `test_dbapi_cursor.py` within the same phase as each source edit. |
| Callers inspecting private `conn._bqstorage_client` immediately after `dbapi.connect()` | See `None` until the first Storage-eligible fetch. | `_bqstorage_client` is a private attribute; callers requiring an eager Storage client can pass `bqstorage_client=...` explicitly. |
| Deferred `_ensure_bqstorage_client()` failures (`UniverseMismatchError`, `MutualTLSChannelError`, transient gRPC errors, or `UserWarning` under `-W error`) | Errors that previously raised during `dbapi.connect()` now surface during `fetchone()`/`fetchall()` after `cursor.execute()` has run and billed a BigQuery query job. | `_bqstorage_client_initialized` remains `False` if `_ensure_bqstorage_client()` raises, allowing retry. Callers requiring upfront Storage validation can pass an explicit `bqstorage_client`. |
| Exception replacement and partial cursor loop in nested `try/finally` teardown (`Connection.close()` and `Client.close()`) | If an earlier teardown step raises `ExcA` and a subsequent `finally` block raises `ExcB`, `ExcB` propagates with `ExcA` attached as `__context__`. In `Connection.close()`, if one custom cursor's `close()` raises, later cursors in the snapshot are skipped while owned `client` and `bqstorage_client.transport` still close. | Standard `Cursor.close()` only sets attributes to `None` and does not perform I/O; nested `try/finally` preserves single-exception compatibility. |
| Lock contention while `_bqstorage_lock` is held across `_ensure_bqstorage_client()` | Under `threadsafety = 2`, a concurrent `conn.close()` or sibling cursor Storage fetch waits until `_ensure_bqstorage_client()` returns. | Fast `self._lock` keeps `conn.cursor()` and `conn.commit()` unblocked during Storage initialization. |
| Custom `_http` object lacking `.close()` passed to `bigquery.Client(_http=...)` | Calling `client.close()` raises `AttributeError` inside `super().close()` (matching `google-cloud-core`). | The `finally` block still captures, clears, and closes `_shared_bqstorage_client` before `AttributeError` propagates. |
| Post-fetch `os.fork()` with `grpcio` and 0-row `QueryJob.result()` edge case | Once a Storage-eligible fetch initializes `_bqstorage_client`, that gRPC channel remains fork-unsafe; 0-row queries routed through `QueryJob.result()` (`job_id` set or `jobs.insert` fallback) have `_table is not None` and no cached first page, so `_is_bqstorage_eligible()` still returns `True`. | Lazy creation avoids opening a `BigQueryReadClient` gRPC channel for DDL, reflection, and single-page cached `query_and_wait()` queries; callers must still avoid forking after Storage fetches (other gRPC clients in the same process are unaffected by this change). |

---

## Additional Resources

* [`2.0-roadmap.md`](./2.0-roadmap.md) — coordinating roadmap (`GCB-1`, `<= gcb-3.M1`).
* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — follow-up design (`GCB-3`, `gcb-3.M1`) expanding `dbapi.connect()` parameters on top of this PR.
* Upstream target files: [`client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py), [`table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py), [`dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py), [`dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py), [`noxfile.py`](../../../google-cloud-bigquery/noxfile.py).

---

## Detailed Implementation Plan

All modified files are under `packages/google-cloud-bigquery/` (leaving `packages/google-cloud-core/` and `packages/sqlalchemy-bigquery/` untouched). Work is partitioned into three checkpoints; each checkpoint leaves the package buildable and its targeted test suite passing. Prerequisites: an active Python environment with `pytest` and editable `google-cloud-bigquery` (with extras) for Checkpoints 1–2, plus `nox` and Python `3.11` / `3.15` for Checkpoint 3. Because `noxfile.py` enforces `branch = True` and `--fail-under=100` across both `google/cloud/bigquery` and `tests/unit`, new test code and thread workers must not contain untaken branches.

### Checkpoint 1: Delegated, Isolated `bigquery.Client.close()`

#### 1. [`google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) (Modify)

* **Scope:** Delegate REST cleanup to `super().close()` and isolate `_shared_bqstorage_client.transport.close()`.
* **Changes:** Replace `Client.close()` with:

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

* **Scope:** Update existing `TestClient.test_close*` tests and add unused-client, failure-isolation, and real-`AuthorizedSession` teardown tests (all runnable in both `unit` and `unit_noextras`).
* **Changes:**
  * Update `TestClient.test_close`: pass `http = mock.Mock(spec=["close"])` (no `_auth_request`), call `client.close()`, and verify `http.close` was called once.
  * Update `TestClient.test_close_closes_shared_bqstorage_client`: remove `http._auth_request.session = mock.Mock()` and verify the first mocked shared Storage client (`first`) had `transport.close()` called once while the re-created second mock (`second`) did not.
  * Add `test_close_unused_client_skips_http_initialization`: construct `client` via `self._make_one(project=self.PROJECT, credentials=_make_credentials(), client_options={"client_cert_source": mock_cert_source})` (no `_http`) under `mock.patch.dict(os.environ, {"GOOGLE_API_USE_CLIENT_CERTIFICATE": "true"})`, call `client.close()`, and verify `client._http_internal is None` and `mock_cert_source` was not called.
  * Add `test_close_unused_client_still_closes_shared_bqstorage_client`: construct `client` the same way under `GOOGLE_API_USE_CLIENT_CERTIFICATE="true"`, patch `client._ensure_bqstorage_client` to return `shared_client = mock.Mock()` (so the test runs in `unit_noextras` without importing `bigquery_storage`), call `client._get_shared_bqstorage_client()` then `client.close()`, and verify `client._http_internal is None`, `mock_cert_source` was not called, and `shared_client.transport.close` was called once.
  * Add `test_close_http_error_still_closes_shared_bqstorage_client`: construct `client` with `project=self.PROJECT, credentials=_make_credentials(), _http=http` where `http.close.side_effect = RuntimeError("http close failed")`, patch `client._ensure_bqstorage_client` to return `shared_client = mock.Mock()`, call `client._get_shared_bqstorage_client()`, verify `client.close()` raises `RuntimeError("http close failed")`, and verify `shared_client.transport.close` was called once.
  * Add `test_close_real_authorized_session_ownership`: test `client.close()` with real `google.auth.transport.requests.AuthorizedSession` instances in both modes: (1) default owned `auth_request=None` spying on `session._auth_request_session.close` via `wraps=` to verify it is called once; (2) caller-supplied `auth_request = google.auth.transport.requests.Request(caller_session)` (with `caller_session = requests.Session()`, closed in `try/finally`) spying on `caller_session.close` to verify `client.close()` does not close the caller-owned session.

#### Checkpoint 1 Verification

Run from `packages/google-cloud-bigquery/`:

```bash
pytest tests/unit/test_client.py -k close
nox -s mypy-3.15
```

---

### Checkpoint 2: Lazy `BigQueryReadClient` and Thread-Safe, Isolated `Connection.close()`

#### 1. [`google/cloud/bigquery/table.py`](../../../google-cloud-bigquery/google/cloud/bigquery/table.py) (Modify)

* **Scope:** Extract in-memory, side-effect-free O(1) query-shape eligibility checks into `RowIterator._is_bqstorage_eligible()`.
* **Changes:** Add `_is_bqstorage_eligible()` and call it from `_should_use_bqstorage()`:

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

* **Scope:** Add lazy `BigQueryReadClient` state, two-lock lifecycle synchronization, nested `try/finally` `Connection.close()`, and updated `Connection` / `connect()` docstrings.
* **Changes:**
  * Replace `from google.cloud.bigquery.dbapi import _helpers, cursor` with `import threading` and `from google.cloud.bigquery.dbapi import cursor, exceptions`.
  * Remove `@_helpers.raise_on_closed("Operating on a closed connection.")` from `class Connection` (replaced by lock-guarded `_check_closed()` across all four methods).
  * Update `Connection` methods to:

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
        self._lock = threading.Lock()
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

    def _check_closed(self):
        """Raise ProgrammingError if the connection is closed.

        Caller must hold ``self._lock``.
        """
        if self._closed:
            raise exceptions.ProgrammingError("Operating on a closed connection.")

    def _get_bqstorage_client(self):
        """Return the BigQuery Storage client, initializing it lazily if needed."""
        with self._bqstorage_lock:
            with self._lock:
                self._check_closed()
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
        with self._lock:
            self._check_closed()
            self._closed = True
            cursors = list(self._cursors_created)
            self._cursors_created.clear()
            client = self._client if self._owns_client else None
            self._owns_client = False

        with self._bqstorage_lock:
            bqstorage_client = (
                self._bqstorage_client if self._owns_bqstorage_client else None
            )
            self._bqstorage_client = None
            self._owns_bqstorage_client = False
            self._bqstorage_client_initialized = True

        try:
            for cursor_ in cursors:
                if not cursor_._closed:
                    cursor_.close()
        finally:
            try:
                if client is not None:
                    client.close()
            finally:
                if bqstorage_client is not None:
                    bqstorage_client.transport.close()

    def commit(self):
        """No-op, but for consistency raise an error if connection is closed."""
        with self._lock:
            self._check_closed()

    def cursor(self):
        """Return a new cursor object.

        Returns:
            google.cloud.bigquery.dbapi.Cursor: A DB-API cursor that uses this connection.
        """
        with self._lock:
            self._check_closed()
            new_cursor = cursor.Cursor(self)
            self._cursors_created.add(new_cursor)
            return new_cursor
    ```

  * Update the `bqstorage_client` parameter docstring in `Connection` and `connect()` to:

    ```text
        bqstorage_client(\
            Optional[google.cloud.bigquery_storage_v1.BigQueryReadClient] \
        ):
            A client that uses the BigQuery Storage API to fetch rows from
            BigQuery. If not passed and ``prefer_bqstorage_client`` is ``True``,
            it is created lazily on the first multi-page query result fetch that
            can use the BigQuery Storage API, using the same credentials as
            ``client`` (if BigQuery Storage dependencies are installed).
    ```

#### 3. [`google/cloud/bigquery/dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py) (Modify)

* **Scope:** Trigger lazy `BigQueryReadClient` creation in `Cursor._try_fetch()` only for Storage-eligible iterators.
* **Changes:** Replace the `_should_use_bqstorage()` block in `Cursor._try_fetch()` with:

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

* **Scope:** Update existing tests and add lazy-init, teardown-isolation, real-transport, and branch-free concurrency tests maintaining 100% branch coverage across `unit` and `unit_noextras`. (`tests/unit/test_table.py` needs no changes because existing `_should_use_bqstorage` tests cover all branches of `_is_bqstorage_eligible()`, while `test_dbapi_cursor.py` verifies no-import execution in `unit_noextras`.)
* **Changes in `test_dbapi_connection.py`:**
  * Add `import threading` and `import time`.
  * Remove `mock_client.transport._grpc_channel = mock.Mock(spec=["close"])` from `_mock_bqstorage_client()` and remove the `_grpc_channel.close` assertion from `test_close_does_not_close_bigquery_clients_passed_to_it`.
  * Update `test_connect_wo_client`: verify `connection._bqstorage_client is None` and `mock_client.return_value._ensure_bqstorage_client` was not called.
  * Update `test_connect_w_client`: verify `mock_client._ensure_bqstorage_client` was not called and `connection._bqstorage_client is None`; call `connection._get_bqstorage_client()` twice and verify `_ensure_bqstorage_client` was called once with no arguments and both calls returned `mock_bqstorage_client`.
  * Collapse `_verify_close_closes_all_created_bigquery_clients`, `test_close_closes_all_created_bigquery_clients`, and `test_close_closes_all_created_bigquery_clients_no_grpc_channel` into a single `test_close_closes_all_created_bigquery_clients` that calls `connection._get_bqstorage_client()` while `bqstorage_client_patcher` is active, closes `connection`, and verifies `client.close` and `bqstorage_client.transport.close` were each called once.
  * Add the following `unit_noextras`-safe tests using dependency-free `bqstorage_client = mock.Mock()` with `bqstorage_client.transport = mock.Mock(spec=["close"])` (never calling `self._mock_bqstorage_client()`, which imports `google.cloud.bigquery_storage`):
    * `test_close_cursor_error_still_closes_owned_clients`: hold a strong local reference `cursor_ = connection.cursor()` (required because `_cursors_created` is a `WeakSet`), set `cursor_.close = mock.Mock(side_effect=RuntimeError("cursor close failed"))`, initialize lazy `bqstorage_client`, verify `connection.close()` raises `RuntimeError("cursor close failed")`, and verify both `client.close` and `bqstorage_client.transport.close` were called once.
    * `test_close_client_error_still_closes_bqstorage_transport`: set `client.close.side_effect = RuntimeError("client close failed")`, initialize lazy `bqstorage_client`, verify `connection.close()` raises `RuntimeError("client close failed")`, and verify `bqstorage_client.transport.close` was called once.
    * `test_close_closes_lazy_bqstorage_client_with_caller_supplied_client`: pass caller-supplied `client=mock_client` (no `bqstorage_client`), trigger `_get_bqstorage_client()`, call `connection.close()`, and verify `mock_client.close` was not called while `bqstorage_client.transport.close` was called once.
    * `test_close_skips_uninitialized_bqstorage_client`: close a connection that owns its `bigquery.Client` without calling `_get_bqstorage_client()`, and verify `client.close` was called once while `_ensure_bqstorage_client` was not called.
    * `test_get_bqstorage_client_caches_none`: verify `_ensure_bqstorage_client` returning `None` is called once across repeated `_get_bqstorage_client()` calls and `connection.close()` skips Storage teardown.
    * `test_get_bqstorage_client_retries_after_exception`: verify that if `_ensure_bqstorage_client` raises on the first call, `_bqstorage_client_initialized` remains `False` and a subsequent call retries and caches the returned `bqstorage_client`.
    * `test_get_bqstorage_client_raises_on_closed_connection`: close a lazy connection before initialization, verify `connection._get_bqstorage_client()` raises `ProgrammingError("Operating on a closed connection.")`, and verify `_ensure_bqstorage_client` was not called.
    * `test_get_bqstorage_client_concurrent_calls_initialize_once`: use `barrier = threading.Barrier(2, timeout=5)` and a `side_effect` sleeping `0.05`s before returning `bqstorage_client`, run two branch-free worker threads (`barrier.wait()`, `results.append(connection._get_bqstorage_client())` with no `try/except`), join both, and verify `_ensure_bqstorage_client` was called once and `results == [bqstorage_client, bqstorage_client]`.
    * `test_concurrent_close_only_closes_once`: initialize lazy `bqstorage_client` on an owned connection, run two threads synchronized on `threading.Barrier(2, timeout=5)` calling `connection.close()` and recording `"ok"` (`else:`) vs. `"closed"` (`except ProgrammingError:`) — both branches execute on every run — and verify `sorted(outcomes) == ["closed", "ok"]`, `client.close` called once, and `bqstorage_client.transport.close` called once.
    * `test_close_waits_for_inflight_cursor_and_closes_it`: patch `google.cloud.bigquery.dbapi.connection.cursor.Cursor` with `threading.Event`s (`entered`, `release`, `timeout=5`) so Thread 1 pauses inside `Connection.cursor()` holding `self._lock`; main thread starts Thread 2 calling `connection.close()`, releases Thread 1, joins both, and verifies the created cursor is closed and `len(connection._cursors_created) == 0`.
    * `test_cursor_not_blocked_by_inflight_bqstorage_init`: pause Thread 1 inside `_ensure_bqstorage_client.side_effect` holding `self._bqstorage_lock` via `entered`/`release` events; main thread waits on `entered`, calls `cursor_ = connection.cursor()` (confirming immediate completion without blocking on `_bqstorage_lock`), releases Thread 1, joins it, and verifies `cursor_` is tracked in `connection._cursors_created`.
    * `test_close_waits_for_inflight_bqstorage_init_and_closes_transport`: pause Thread 1 inside `_ensure_bqstorage_client.side_effect` via `entered`/`release` events; main thread starts Thread 2 calling `connection.close()`, releases Thread 1, joins both, and verifies `bqstorage_client.transport.close` was called once, `connection._bqstorage_client is None`, and `connection._closed is True`.
  * Add `test_close_real_bqstorage_grpc_transport_closes_channel` (`pytest.importorskip("google.cloud.bigquery_storage")`): construct `mock_channel = mock.create_autospec(grpc.Channel, instance=True)`, wrap it in a real `BigQueryReadGrpcTransport(channel=mock_channel)` and `BigQueryReadClient(transport=transport)` (zero sockets/credentials, exercising real `grpc.intercept_channel`), return it from `mock_client._ensure_bqstorage_client`, trigger `_get_bqstorage_client()`, call `connection.close()`, and verify `mock_channel.close` was called once.
* **Changes in `test_dbapi_cursor.py`:**
  * In `_mock_rows()`, replace the now-unused `mock_rows._should_use_bqstorage` partial binding with `mock_rows._is_bqstorage_eligible = functools.partial(bq_table.RowIterator._is_bqstorage_eligible, mock_rows)` alongside `_is_almost_completely_cached`.
  * Add `test_fetchall_lazy_bqstorage_fetch` (`pytest.importorskip("google.cloud.bigquery_storage")` and `pytest.importorskip("pyarrow")`, where `pyarrow` is used only for `_to_pyarrow` test fixtures): use `self._mock_client(rows=row_data, total_rows=1000)` and `self._mock_bqstorage_client(stream_count=1, rows=bqstorage_streamed_rows)` (distinct `_to_pyarrow`-wrapped rows), set `mock_client._ensure_bqstorage_client.return_value = mock_bqstorage_client`, open `dbapi.connect(client=mock_client)`, run `cursor.execute(...)`, verify `_ensure_bqstorage_client` was not called yet, run `cursor.fetchall()`, and verify `_ensure_bqstorage_client` and `create_read_session` were each called once and the returned rows match the Storage-streamed rows.
  * Add `test_fetchall_lazy_bqstorage_fallback_caches_none` (runs in both `unit` and `unit_noextras`): use `self._mock_client(rows=row_data, total_rows=1000)` with `mock_client._ensure_bqstorage_client.return_value = None`, execute and fetch twice on the same connection, and verify `_ensure_bqstorage_client` was called once and REST rows were returned on both fetches.
  * Add `test_fetchall_small_or_cached_query_skips_bqstorage`: verify zero `_ensure_bqstorage_client()` calls in two sub-cases: (1) inline single-page `query_and_wait()` response (`rows._table is None` via `total_rows == len(rows)`); (2) cached single-page response with a non-`None` table (`self._mock_client(rows=[(1,), (2,)], total_rows=1000)`, populating `_first_page_response` with no next-page token so `rows._is_almost_completely_cached()` returns `True`, verifying REST rows are returned with zero `_ensure_bqstorage_client()` calls).
  * Add `test_fetchall_prefer_bqstorage_client_false_skips_bqstorage`: construct `self._mock_client(rows=[(1,)], total_rows=1000)` (non-`None` `rows` required so `rows._table` is populated and `iter(rows)` is iterable), open `dbapi.connect(client=mock_client, prefer_bqstorage_client=False)`, run `cursor.execute(...)` and `cursor.fetchall()`, and verify REST rows are returned and `_ensure_bqstorage_client` was not called.

#### Checkpoint 2 Verification

Run from `packages/google-cloud-bigquery/`:

```bash
pytest tests/unit/test_table.py tests/unit/test_dbapi_connection.py tests/unit/test_dbapi_cursor.py
```

---

### Checkpoint 3: Full Quality Gates

Run from `packages/google-cloud-bigquery/`:

```bash
rm -f .coverage .coverage.*
nox -s unit-3.11 unit-3.15
nox -s cover
nox -s mypy-3.11 mypy-3.15 lint docs
```

Removing `.coverage` and `.coverage.*` clears stale shards before `unit-3.11` and `unit-3.15` accumulate parallel coverage files (`--cov-append`) across `unit` and `unit_noextras` for `cover` to combine. Naming `mypy-3.11 mypy-3.15` matches the Python versions run for `unit` because `mypy` in `noxfile.py` is parametrized over `3.11`–`3.15`.
