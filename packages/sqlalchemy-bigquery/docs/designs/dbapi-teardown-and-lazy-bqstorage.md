# Upstream `google-cloud-bigquery` Safe Teardown and Lazy `BigQueryReadClient`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `google-cloud-bigquery` and `sqlalchemy-bigquery` maintainers reviewing upstream DB-API and `bigquery.Client` resource-management improvements.
* **Baseline:** `google-cloud-bigquery` monorepo `HEAD`, `python_requires=">=3.11"`.
* **Companion design:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)

---

## Overview

In `google-cloud-bigquery`, the DB-API layer ([`dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py), [`dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py)) and [`bigquery.Client.close()`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) have four resource-lifecycle defects that affect both standalone PEP 249 callers and `sqlalchemy-bigquery` pooled connections:

1. **Eager `BigQueryReadClient` creation on every `dbapi.connect()`:** `Connection.__init__()` calls `client._ensure_bqstorage_client()` unconditionally whenever `prefer_bqstorage_client=True` and `bqstorage_client is None`, opening a gRPC channel even for connections that only run reflection, DDL, `pool_pre_ping` (`SELECT 1`), or small cached queries that never use the BigQuery Storage Read API.
2. **Unisolated `Connection.close()` teardown:** If closing `self._client` raises, `Connection.close()` skips closing an owned `self._bqstorage_client` transport and its `_grpc_channel`; if `transport.close()` raises, `_grpc_channel.close()` is skipped.
3. **Leaked owned `bigquery.Client` on `Connection.__init__()` failure:** If initialization fails after `Connection.__init__()` creates an owned `bigquery.Client` (for example, during eager caller-supplied `bqstorage_client` validation or future post-client config setup), the owned client is never closed.
4. **Unsafe `bigquery.Client.close()` on unused clients and unisolated teardown:** `Client.close()` accesses `self._http._auth_request.session.close()` directly. Accessing the `self._http` property lazily instantiates an `AuthorizedSession` (and mTLS hooks) solely to close it, assumes `_http` always has `_auth_request`, and skips `_http_internal.close()` or `_shared_bqstorage_client._transport.close()` if an earlier step raises.

This design specifies a single, self-contained, zero-API-expansion PR in `packages/google-cloud-bigquery/` with **zero changes to the `dbapi.connect()` / `Connection.__init__()` public parameter list** so these bugfixes and resource savings can review and release independently ahead of the 46-parameter flat DB-API expansion in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

---

## The Problem

* **Wasted gRPC channels and fork hazard:** Every pooled `dbapi.Connection` eagerly opens a `BigQueryReadClient` gRPC channel at `connect()` time whenever `google-cloud-bigquery-storage` is installed, even when no Storage-eligible result set is ever fetched. Under `sqlalchemy-bigquery`'s planned per-connection client ownership (as well as standalone DB-API pools and `os.fork()` workloads), opening gRPC channels unnecessarily wastes sockets, memory, and startup latency and widens the `grpcio` post-fork hazard window.
* **Resource leaks during partial initialization or teardown failures:** Neither `Connection.__init__()` nor `Connection.close()` nor `Client.close()` isolates teardown failures across REST sessions, HTTP transports, and gRPC channels, leaving sockets open on error paths.
* **Side effects when closing an unused `bigquery.Client`:** Calling `client.close()` on a freshly constructed client whose `_http_internal` is still `None` (for example, during init rollback or closing an idle pooled client) triggers `self._http` lazy creation (including `client_cert_source` / mTLS setup) instead of skipping REST cleanup. *(Sibling `google-cloud-core` already guards `self._http_internal is not None`.)*

---

## Goals

* **Lazy `BigQueryReadClient` creation:** Defer `client._ensure_bqstorage_client()` in `dbapi.Connection.__init__()` when `prefer_bqstorage_client=True` and `bqstorage_client is None` until `Cursor._try_fetch()` confirms `rows._should_use_bqstorage(...)` is `True`, initializing and caching at most once per `Connection` under a `threading.Lock`. Preserve eager validation when the caller passes an explicit `bqstorage_client`, and preserve no-op behavior when `prefer_bqstorage_client=False`.
* **Owned-client rollback on init failure:** Wrap post-client setup in `dbapi.Connection.__init__()` in `try ... except BaseException:` to close an owned `bigquery.Client` (suppressing secondary `Exception`s) before re-raising.
* **Isolated `dbapi.Connection.close()`:** Use nested `try/finally` blocks so owned `self._client.close()`, owned `self._bqstorage_client.transport.close()` (skipped when never initialized), and `getattr(transport, "_grpc_channel", None)` each run even if an earlier step raises.
* **Safe, isolated `bigquery.Client.close()`:** Guard REST cleanup on `if self._http_internal is not None:`, handle custom `_http` objects without `_auth_request`, and isolate `session.close()`, `self._http_internal.close()`, and `_shared_bqstorage_client._transport.close()` via nested `try/finally` blocks.
* **Zero public signature expansion:** Keep `dbapi.connect(client=None, bqstorage_client=None, prefer_bqstorage_client=True)` and `dbapi.Connection.__init__` signatures unchanged.
* Maintain 100% test coverage (`nox -s cover`), `unit_noextras`, strict `mypy`, and `lint` in `packages/google-cloud-bigquery/`.

---

## Non-Goals

* Expanding `dbapi.connect()` / `Connection.__init__()` with the 46 flat keyword-only `bigquery.Client` / `ClientOptions` / `QueryJobConfig` parameters or widening `ScriptOptions.key_result_statement` typing — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Order `1`, building directly on this PR).
* Modifying `packages/google-cloud-core` (`Client.close()` there already checks `self._http_internal is not None`).
* Propagating custom `client_info` to auto-created `BigQueryReadClient` instances — tracked under [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Future Improvements.
* Modifying `packages/sqlalchemy-bigquery/`.

---

## Critical User Journeys (CUJs)

### CUJ 1: DDL, Reflection, `pool_pre_ping`, and Small Cached Queries Avoid gRPC Overhead

* **Given:** A caller opens a DB-API connection with `dbapi.connect()` (or via `sqlalchemy-bigquery`) in an environment with `google-cloud-bigquery-storage` installed, and executes `SELECT 1`, DDL, or a single-page cached query.
* **When:** The query completes and `conn.close()` runs.
* **Then:** `client._ensure_bqstorage_client()` is never called, no `BigQueryReadClient` gRPC channel is created, and `conn.close()` skips Storage teardown cleanly.

### CUJ 2: Multi-Page Result Sets Still Stream Automatically via Storage Read API

* **Given:** A caller opens a DB-API connection with `prefer_bqstorage_client=True` and `bqstorage_client=None` and fetches a large multi-page query result.
* **When:** `cursor.fetchone()` / `fetchmany()` / `fetchall()` invokes `Cursor._try_fetch()`.
* **Then:** `rows._should_use_bqstorage()` returns `True`, `Connection._get_bqstorage_client()` lazily initializes and caches the `BigQueryReadClient` once under a lock, rows stream via `_bqstorage_fetch()`, and `Connection.close()` closes both `transport` and `_grpc_channel`. If `google-cloud-bigquery-storage` is missing/outdated or blocked by a custom endpoint, `_get_bqstorage_client()` caches `None` (emitting the existing upstream `UserWarning` once) and falls back to `iter(rows)`.

### CUJ 3: Closing an Unused `bigquery.Client` or Handling Teardown Errors Never Leaks Sockets

* **Given:** A `bigquery.Client` has never made an HTTP request (`_http_internal is None`), or a `dbapi.Connection` experiences an exception while closing `self._client` or `transport`.
* **When:** `client.close()` or `conn.close()` runs (or `Connection.__init__()` fails after creating an owned client).
* **Then:** Closing the unused client does not instantiate `self._http` or invoke `client_cert_source`; teardown errors in one resource never prevent closing the remaining owned REST or gRPC resources.

---

## Technical Plan (Architecture)

### 1. Lazy `BigQueryReadClient` in `dbapi/connection.py` and `dbapi/cursor.py`

In [`google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py):

* Track four internal Storage attributes plus a `threading.Lock` on `Connection`:
  * If `not prefer_bqstorage_client`: `_prefer_bqstorage_client = False`, `_bqstorage_client = None`, `_owns_bqstorage_client = False`, `_bqstorage_client_initialized = True`.
  * Else if caller passed `bqstorage_client is not None`: validate eagerly via `client._ensure_bqstorage_client(bqstorage_client)`, setting `_prefer_bqstorage_client = True`, `_owns_bqstorage_client = False`, `_bqstorage_client_initialized = True`.
  * Else (`prefer_bqstorage_client=True` and `bqstorage_client is None`): defer creation by setting `_prefer_bqstorage_client = True`, `_bqstorage_client = None`, `_owns_bqstorage_client = False`, `_bqstorage_client_initialized = False`, and `self._bqstorage_lock = threading.Lock()`.
* Add `Connection._get_bqstorage_client(self)` with double-checked locking:
  ```python
  def _get_bqstorage_client(self):
      if not self._bqstorage_client_initialized:
          with self._bqstorage_lock:
              if not self._bqstorage_client_initialized:
                  self._bqstorage_client = self._client._ensure_bqstorage_client()
                  self._owns_bqstorage_client = self._bqstorage_client is not None
                  self._bqstorage_client_initialized = True
      return self._bqstorage_client
  ```
* In [`google/cloud/bigquery/dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py) (`Cursor._try_fetch()`):
  * Evaluate `rows._should_use_bqstorage(self.connection._bqstorage_client, create_bqstorage_client=self.connection._prefer_bqstorage_client and not self.connection._bqstorage_client_initialized)`.
  * Only when `_should_use_bqstorage()` returns `True`, call `bqstorage_client = self.connection._get_bqstorage_client()`. If `bqstorage_client is not None`, fetch via `self._bqstorage_fetch(bqstorage_client)`; otherwise fall through to `self._query_data = iter(rows)`.

### 2. Init Rollback and Three-Step Isolated Teardown in `Connection`

* In `Connection.__init__()`: wrap post-client setup (eager caller-supplied `bqstorage_client` validation now, plus `QueryJobConfig` assembly once [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Order `1` lands) in:
  ```python
  try:
      ...
  except BaseException:
      if self._owns_client:
          with contextlib.suppress(Exception):
              client.close()
      raise
  ```
* In `Connection.close()`: after closing tracked cursors, isolate three teardown steps with nested `try/finally` blocks:
  1. `self._client.close()` when `self._owns_client and self._client is not None`.
  2. `transport = self._bqstorage_client.transport; transport.close()` when `self._owns_bqstorage_client and self._bqstorage_client is not None`.
  3. `channel = getattr(transport, "_grpc_channel", None); if channel is not None: channel.close()`.

### 3. Unused-Client Guard and Isolated Teardown in `bigquery.Client.close()`

In [`google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) (`Client.close()`):

* Guard REST teardown on `if self._http_internal is not None:` so closing a client that never performed an HTTP call does not evaluate `self._http` (avoiding lazy `AuthorizedSession` and `client_cert_source` invocation).
* Isolate three teardown steps using nested `try/finally` blocks:
  1. When `self._http_internal is not None`: inspect `auth_request = getattr(self._http_internal, "_auth_request", None)` and `session = getattr(auth_request, "session", None)`, closing `session.close()` if non-`None`.
  2. When `self._http_internal is not None`: call `self._http_internal.close()`.
  3. Pop `self._shared_bqstorage_client` under `self._shared_bqstorage_client_lock` and call `bqstorage_client._transport.close()` if non-`None`.

---

## Alternatives Considered

### Alternative 1: Keep Eager `BigQueryReadClient` Creation and Only Fix `close()`

* **Pros:** Avoids touching `dbapi/cursor.py` and preserves timing of the missing-`bqstorage` `UserWarning` at `dbapi.connect()`.
* **Cons:** Every `dbapi.connect()` (including reflection, DDL, `pool_pre_ping`, and `NullPool` checkouts) opens and tears down an unused gRPC channel, penalizing latency, memory, and `os.fork()` safety.
* **Reason for Rejection:** Lazy creation on first Storage-eligible fetch removes unused gRPC channels for all callers while still validating caller-supplied `bqstorage_client` eagerly.

### Alternative 2: Bundle These Fixes With the 46-Parameter Flat `dbapi.connect()` Expansion

* **Pros:** One upstream PR instead of two.
* **Cons:** Delays uncontroversial resource-leak and gRPC-efficiency bugfixes behind API review of 46 new keyword-only `dbapi.connect()` parameters.
* **Reason for Rejection:** Shipping teardown safety and lazy `BigQueryReadClient` first delivers immediate benefits to all `google-cloud-bigquery` users and keeps the subsequent flat-parameter PR focused strictly on the new signature.

---

## Non-Functional Requirements

* **Backward Compatibility:** Preserves `dbapi.connect()` and `Connection.__init__()` signatures, eager validation of caller-supplied `bqstorage_client`, and `prefer_bqstorage_client=False` semantics. The only observable timing change is that the missing/outdated `bqstorage` `UserWarning` (when `bqstorage_client is None`) fires on the first Storage-eligible fetch rather than on `connect()` — avoiding noisy warnings for queries that never use Storage.
* **Thread Safety:** Double-checked locking via `self._bqstorage_lock` ensures `_ensure_bqstorage_client()` runs at most once per `Connection`.
* **Quality Gates:** Maintain 100% coverage (`nox -s cover` with `--fail-under=100`), `unit-3.11` and `unit-3.15` (both `unit` and `unit_noextras`), `mypy`, `lint`, and `docs` in `packages/google-cloud-bigquery/`.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| Existing DB-API unit tests assert `client._ensure_bqstorage_client()` is called in `Connection.__init__()` | Those tests expect eager creation when `bqstorage_client is None`. | Update `tests/unit/test_dbapi_connection.py` and `tests/unit/test_dbapi_cursor.py` to test lazy creation, caching (including `None`), and skipping Storage teardown when uninitialized. |
| Callers inspecting private `conn._bqstorage_client` immediately after `dbapi.connect()` | Sees `None` until the first Storage-eligible fetch. | `_bqstorage_client` is a private attribute; callers requiring an eager Storage client can pass `bqstorage_client=...` explicitly. |
| Post-fetch `os.fork()` with `grpcio` | Once a Storage-eligible fetch initializes `_bqstorage_client`, the gRPC channel remains fork-unsafe. | Lazy creation eliminates the hazard for connections that only run DDL, reflection, or small cached queries; callers should still avoid forking after Storage fetches. |

---

## Additional Resources

* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — downstream design building flat `dbapi.connect()` parameters on top of this PR.
* Upstream target files: [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py), [`cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py), [`client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py).

---

## Detailed Implementation Plan

### Target Files to Modify (in `packages/google-cloud-bigquery/`)

#### 1. [`../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) (Modify)

* **Type / Scope:** Lazy `BigQueryReadClient`, init rollback, and isolated `Connection.close()`.
* **Proposed Changes:**
  * Import `contextlib` and `threading`.
  * Wrap post-client initialization in `Connection.__init__()` in `try ... except BaseException:` closing an owned `bigquery.Client` inside `contextlib.suppress(Exception)` before re-raising.
  * Defer `client._ensure_bqstorage_client()` when `prefer_bqstorage_client=True` and `bqstorage_client is None`; initialize `_prefer_bqstorage_client`, `_bqstorage_client`, `_owns_bqstorage_client`, `_bqstorage_client_initialized`, and `_bqstorage_lock`.
  * Add `Connection._get_bqstorage_client(self)` with double-checked locking.
  * Update `Connection.close()` to isolate owned `self._client.close()`, owned `self._bqstorage_client.transport.close()`, and `getattr(transport, "_grpc_channel", None)` via nested `try/finally` blocks.
  * Update `connect()` and `Connection` docstrings to note lazy `BigQueryReadClient` creation.

#### 2. [`../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py) (Modify)

* **Type / Scope:** Lazy `BigQueryReadClient` fetch trigger.
* **Proposed Changes:**
  * In `Cursor._try_fetch()`:
    * Check `rows._should_use_bqstorage(self.connection._bqstorage_client, create_bqstorage_client=self.connection._prefer_bqstorage_client and not self.connection._bqstorage_client_initialized)`.
    * Only when `_should_use_bqstorage()` returns `True`, call `bqstorage_client = self.connection._get_bqstorage_client()`. If `bqstorage_client is not None`, fetch via `self._bqstorage_fetch(bqstorage_client)`; otherwise fall through to `self._query_data = iter(rows)`.

#### 3. [`../../../google-cloud-bigquery/google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) (Modify)

* **Type / Scope:** Safe, isolated `Client.close()`.
* **Proposed Changes:**
  * Guard REST cleanup on `if self._http_internal is not None:` (preventing `self._http` from lazily instantiating `AuthorizedSession` and mTLS hooks on an unused client).
  * Isolate closing `session` (`getattr(getattr(self._http_internal, "_auth_request", None), "session", None)`), `self._http_internal.close()`, and `_shared_bqstorage_client._transport.close()` via nested `try/finally` blocks.

#### 4. [`../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py), [`../../../google-cloud-bigquery/tests/unit/test_dbapi_cursor.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_cursor.py), & [`../../../google-cloud-bigquery/tests/unit/test_client.py`](../../../google-cloud-bigquery/tests/unit/test_client.py) (Modify)

* **Type / Scope:** Unit tests targeting 100% coverage across `unit` and `unit_noextras`.
* **Proposed Changes:**
  * `test_dbapi_connection.py`: verify `Connection.__init__()` does not call `_ensure_bqstorage_client()` when `bqstorage_client is None`; verify `_get_bqstorage_client()` initializes once and caches (including `None` results); verify `Connection.close()` skips Storage teardown when uninitialized and runs three-step isolated teardown (`client.close()`, `transport.close()`, `_grpc_channel.close()`) once initialized; verify `BaseException` rollback closes an owned `Client` if eager caller-supplied `bqstorage_client` validation fails.
  * `test_dbapi_cursor.py`: verify lazy `_get_bqstorage_client()` invocation on Storage-eligible multi-page fetches, fallback to REST when `_get_bqstorage_client()` returns `None`, and zero `_ensure_bqstorage_client()` calls for small cached queries or `prefer_bqstorage_client=False`.
  * `test_client.py`: verify `Client.close()` skips REST cleanup when `_http_internal is None` (without invoking `_http` or `client_cert_source`), handles custom `_http` objects lacking `_auth_request`, and isolates errors across `session.close()`, `_http_internal.close()`, and `_shared_bqstorage_client._transport.close()`.

### Explicitly Untouched Files

* Sibling package `packages/google-cloud-core/` — already guards `self._http_internal is not None`.
* Sibling package `packages/sqlalchemy-bigquery/` — no changes required; gains lazy `BigQueryReadClient` and safe teardown automatically on upgrade.

### Verification Plan

Run from `packages/google-cloud-bigquery/`:

```bash
rm -f .coverage
nox -s unit-3.11 unit-3.15
nox -s cover
nox -s mypy lint docs
```

*(In `packages/google-cloud-bigquery/noxfile.py`, `unit` is parametrized over `["unit", "unit_noextras"]`, so `unit-3.11 unit-3.15` validates both variants on both Python versions before `cover` enforces `--fail-under=100`.)*
