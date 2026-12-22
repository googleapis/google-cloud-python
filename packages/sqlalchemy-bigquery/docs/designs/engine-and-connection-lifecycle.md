# Engine and Connection Lifecycle

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-22
* **Audience:** Contributors and reviewers working on `sqlalchemy-bigquery` who may not be familiar with SQLAlchemy internals, plus maintainers implementing the `1.x` → `2.0.0` lifecycle migration.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0` (plus `HEAD` guard in `BigQueryDialect.connect()`), declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Owners:** `@googleapis/bigquery-team`, `@googleapis/bigquery-dataframe-team` (per repository [`CODEOWNERS`](../../../../.github/CODEOWNERS)).
* **Companion design:** [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* **Maintenance:** Revisit alongside PRs that touch tracked connection files or the declared SQLAlchemy version range.

---

## Overview

This document maps SQLAlchemy's public engine and connection APIs into `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer, and defines the phased roadmap to align `create_engine()` and client pooling with standard SQLAlchemy conventions:

1. [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) describes how `sqlalchemy-bigquery` works today, including parameter precedence, client ownership, and known quirks.
2. [Proposed Migration Roadmap](#proposed-migration-roadmap) defines how `sqlalchemy-bigquery` (paired with an upstream `google-cloud-bigquery` `3.48.0` fix) will transition across Migration Stage 1 (`1.x`, ahead of OAuth Scopes Phase 1 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)) and Migration Stage 2 (`2.0.0`) from eager `bigquery.Client` creation inside `create_engine()` to lazy, per-connection client creation inside `BigQueryDialect.connect()`.

When updating this document, cite relative repository paths and symbol names rather than line numbers, keep unimplemented changes inside [Proposed Migration Roadmap](#proposed-migration-roadmap) and [Detailed Implementation Plan](#detailed-implementation-plan), and update [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) and [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance) in the PR that implements each stage.

---

## The Problem

`sqlalchemy-bigquery` is a third-party SQLAlchemy dialect: users call `sqlalchemy.create_engine()` (or a related SQLAlchemy entry point) rather than constructing [`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) directly, and SQLAlchemy invokes dialect hooks (`create_connect_args()`, `connect()`, `engine_created()`, `do_execute()`). Engine and connection configuration is one of the primary public API surfaces the dialect exposes, and it changes frequently (recent commits touched `credentials_base64` URL redaction, project resolution before job-config creation, `client_options` support, keyword-over-URL credential precedence, and raising `ValueError` in `BigQueryDialect.connect()` when `?user_supplied_client=true` is passed without a client).

Today, that connection surface breaks standard SQLAlchemy conventions, causing connection failures and silent configuration conflicts:

* **Inconsistent multi-channel parameter rules:** Inputs enter through URL path, URL query string, `create_engine()` keyword arguments, `connect_args`, and `execution_options` with opposite precedence rules across parameters and silent drops of unrecognized query keys (including typos such as `?scope=` or `?credential_base64=`).
* **Out-of-band `?user_supplied_client=true` flag and silent option conflicts:** `BigQueryDialect.create_connect_args()` eagerly loads credentials and constructs one shared `bigquery.Client` during `create_engine()`, before SQLAlchemy reads `connect_args`, `creator=`, or `pool=`. Users passing `connect_args={"client": my_client}` (or `creator=` / `pool=`) must therefore also append `?user_supplied_client=true` to the URL. Omitting it causes `create_engine()` to load ambient Application Default Credentials (ADC), failing with `DefaultCredentialsError` when no ADC exists, or to construct and discard a throwaway `bigquery.Client`—applying dialect options such as `location`, `credentials_*`, or `client_options={"universe_domain": "..."}` to the discarded client instead of `my_client`.
* **Broken credential-free engine creation (offline SQL generation):** Callers invoking `create_engine("bigquery://...")` only to compile or inspect SQL statements without connecting—a standard pattern across other SQLAlchemy dialects (see [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808))—fail inside `create_engine()` when no GCP credentials exist in the environment.
* **Dialect-owned singleton client overrides SQLAlchemy pooling and teardown:** Holding one shared `bigquery.Client` created inside `create_connect_args()` ignores `NullPool`, `pool_recycle`, and `engine.dispose()`, never closes the client's HTTP session, and reuses pre-fork clients across `os.fork()`.

---

## Goals

* Align engine creation, connection checkout, pooling, and teardown with standard SQLAlchemy conventions across `sqlalchemy>=1.4.41,<3.0.0`.
* **Upstream `google-cloud-bigquery` (`3.48.0`) client ownership and close safety:** Add an explicit `close_client` ownership option to `dbapi.connect()` / `dbapi.Connection`, guard `Connection.close()` so REST teardown errors do not skip closing owned `BigQueryReadClient` channels, and guard `bigquery.Client.close()` so closing an unused client does not lazily build an HTTP session.
* **Migration Stage 1 (`1.x`, split into independently revertible PRs `1a`–`1f`, landing before OAuth Scopes Phase 1 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)):**
  * Replace internal `parse_url()`'s positional 9-tuple with a frozen `ParsedURL` dataclass (moving ownership of `ParsedURL` into this design), pop all recognized `QueryJobConfig` keys, and record explicit URL job-config keys, unknown keys, and `user_supplied_client` presence without side effects.
  * Fix four unclosed `Engine` reflection checkouts, decouple `project_id` / `billing_project_id` fallback from eager client creation, and clone `provided_config` in `create_job_config()` to prevent shared-state mutation across concurrent checkouts.
  * Include `sqlalchemy_bigquery.__version__` in client user-agent telemetry and add a Python 3.11-compatible caller-`stacklevel` helper.
  * Move `bigquery.Client` creation out of `BigQueryDialect.create_connect_args()` (which performs zero I/O and returns `([], {})`, treating `cparams` as opaque) into `BigQueryDialect.connect()`, raising `google-cloud-bigquery>=3.48.0,<4.0.0` so each pooled `dbapi.Connection` owns and closes its dialect-created `bigquery.Client` directly via `dbapi.connect(..., close_client=True)` (eliminating any dialect-side `do_close()` override).
  * Introduce each dedicated, filterable `FutureWarning` subclass in `sqlalchemy_bigquery.exceptions` in the PR that emits it: deprecate `?user_supplied_client=...` (preserving the existing `ValueError` when `?user_supplied_client=true` is passed without a client), warn on unrecognized URL query keys (without echoing URLs or query values), and warn when legacy incompatible options are combined with `connect_args={"client": ...}` (relying on Python's standard `warnings` deduplication).
* **Migration Stage 2 (`2.0.0`):**
  * Remove `user_supplied_client` support (raising `ValueError` with migration guidance), reject unrecognized URL query keys with `ValueError`, promote Stage 1's legacy `connect_args={"client": ...}` incompatibility warnings to `ValueError`, and remove the retired `1.x` transition warning classes from `sqlalchemy_bigquery.exceptions`.

---

## Non-Goals

* Duplicating upstream SQLAlchemy documentation or documenting `google-cloud-bigquery` internals beyond the DB-API and client-construction boundary.
* Designing unrelated features inline: OAuth scope overrides (`?scopes=...`, `client_options.scopes`, `DefaultScopesFutureWarning`, and adopting `google.api_core.client_options.normalize_client_options()` in OAuth Scopes Phase 0a) remain owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md); async engine support and dropping end-of-life (EOL) SQLAlchemy 1.4 (internal tracking ID `b/598317359`) remain separate items.
* Preserving undocumented or non-standard eager behaviors during the lazy migration: inspecting `cparams["client"]` (no lazy client proxy shim), pre-connect `engine.dialect.project_id` backfill on hostless URLs, eager startup credential errors inside `create_engine()`, or temporary `credentials_path` files deleted before `engine.connect()`.
* Adding a dialect-level `bigquery.Client` or `Credentials` cache outside SQLAlchemy's `Pool` (callers who want reuse configure SQLAlchemy's pool or pass `connect_args={"client": shared_client}`).
* Rejecting `url.username`, `url.password`, or `url.port` slots (out of scope to avoid breaking generic URL builders and password-masking tests).
* Enforcing `connect_args` conflict checks on custom `creator=` or `pool=` paths that bypass `BigQueryDialect.connect()`.

---

## Critical User Journeys (CUJs)

### CUJ 1: Supplying a Custom `bigquery.Client` Without `?user_supplied_client=true`

* **Given:** A user constructs their own `bigquery.Client` (for custom credentials, transport, or sharing one client across engines) and passes `create_engine("bigquery://my-project/my_dataset", connect_args={"client": my_client})` without `?user_supplied_client=true`, in an environment with no ambient GCP credentials.
* **When:** After Migration Stage 1, the user creates the engine and opens a connection with `engine.connect()` (or inspects tables via reflection).
* **Then:** `create_engine()` succeeds without reading ambient ADC; `engine.connect()` uses `my_client` directly without constructing a dialect-owned client; and neither `conn.close()` nor `engine.dispose()` closes `my_client`. Reflection uses URL `my-project` / `my_dataset` (or `my_client.project` on hostless URLs). Note that URL `my_dataset` applies to reflection only and is not attached to `my_client.default_query_job_config.default_dataset`—callers executing unqualified table names (including tables reflected via `Table(..., autoload_with=engine)`) must set `default_dataset` on `my_client` or qualify table schemas. If the user also passes legacy client-construction options (such as `location` or `credentials_path`), Stage 1 emits a filterable `FutureWarning` subclass naming those option keys (becoming `ValueError` in Stage 2). Once OAuth Scopes Phase 1 lands in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), combining `scopes` with `connect_args={"client": my_client}` raises `ValueError` immediately on `engine.connect()`.

### CUJ 2: Creating a BigQuery `Engine` Without GCP Credentials (Offline SQL Generation)

* **Given:** A developer runs in a CI, build, or SQL-generation environment with no GCP credentials configured (as raised in [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)).
* **When:** After Migration Stage 1, the developer calls `engine = create_engine("bigquery://my-project/my_dataset")` and compiles SQL statements against `engine.dialect` without calling `engine.connect()`.
* **Then:** `create_engine()` performs zero credential or network I/O (still catching malformed URLs or invalid `client_options` types eagerly), returns an `Engine`, and allows SQL compilation without dummy credentials or `?user_supplied_client=true`.

### CUJ 3: Standard SQLAlchemy Pooling, Disposal, and Pre-Connect `os.fork()`

* **Given:** An application configures SQLAlchemy pooling (`QueuePool`, `NullPool`, `StaticPool`, or `pool_recycle`), calls `engine.dispose()`, or creates an `Engine` in a parent process before calling `os.fork()` (for example, Gunicorn or Celery workers).
* **When:** After Migration Stage 1, connections are checked out, returned, recycled, or disposed through SQLAlchemy's `Pool`.
* **Then:** Each pooled `dbapi.Connection` creates and closes its own dialect-owned `bigquery.Client` according to the configured pool (`QueuePool` reuses pooled clients, `NullPool` closes each client on `conn.close()`, `pool_recycle` reloads rotated `credentials_path` keys, `engine.dispose()` closes checked-in clients without disrupting in-flight connections, and child processes forked before first `engine.connect()` open independent post-fork clients).

---

## Current Lifecycle Architecture (Baseline Reference)

This section documents how `sqlalchemy-bigquery` connects to BigQuery today (at `HEAD` on top of `1.19.0`). All proposed changes are quarantined in [Proposed Migration Roadmap](#proposed-migration-roadmap) and [Detailed Implementation Plan](#detailed-implementation-plan).

### End-to-End Mental Model

#### Components and Roles

| Actor | Package | Lifetime / Role |
| :--- | :--- | :--- |
| `Engine` | `sqlalchemy` | Entry point returned by `create_engine()`; owns one `Dialect` and one `Pool`. |
| `Dialect` (`BigQueryDialect`) | `sqlalchemy-bigquery` | One per `Engine`; translates URLs, SQL, types, and execution hooks for BigQuery. |
| `Pool` | `sqlalchemy` | One per `Engine` (defaults to `QueuePool`); reuses `dbapi.Connection` instances (each of which may hold a `BigQueryReadClient` gRPC channel). |
| DB-API module (`dbapi`) | `google-cloud-bigquery` | Module-level PEP 249 interface exposing `connect()`, `apilevel = "2.0"`, `threadsafety = 2`, `paramstyle = "pyformat"`. |
| `cargs`, `cparams` | `sqlalchemy` | 2-tuple `(args, kwargs)` returned by `create_connect_args()` (`args` is always `[]` in `sqlalchemy-bigquery`); `cparams` is passed as keyword arguments to `dbapi.connect()`. |
| `dbapi.Connection` | `google-cloud-bigquery` | One per pooled checkout slot; holds `_client` and optional `_bqstorage_client`. |
| SQLAlchemy `Connection` | `sqlalchemy` | Checked-out wrapper around `dbapi.Connection`; `connection.connection` is the underlying DB-API connection wrapper (so reflection—inspecting catalog metadata such as datasets, tables, views, and columns—reads `connection.connection._client`). |
| `bigquery.Client` | `google-cloud-bigquery` | One per `Engine` by default today; created eagerly during `create_engine()` and shared across pooled connections. |
| `BigQueryReadClient` | `google-cloud-bigquery-storage` | Optional Storage Read API client; created and owned **per `dbapi.Connection`** when enabled and not caller-supplied. |
| `ExecutionContext` | `sqlalchemy-bigquery` | Per-statement execution wrapper (`BigQueryExecutionContext`); sets `cursor.arraysize`. |
| `Cursor` | `google-cloud-bigquery` | Per-statement DB-API cursor created from `dbapi.Connection`. |

#### Common Misconceptions

* **Users do not instantiate `BigQueryDialect()` directly.** The constructor is an internal SQLAlchemy dialect hook; users call `create_engine()` (or `create_mock_engine()` for offline DDL). Internal helpers (such as [`_get_default_dialect`](../../sqlalchemy_bigquery/_struct.py)) and compiler tests construct `BigQueryDialect()` directly, and callers currently use it as a workaround for offline SQL compilation only because `create_engine()` is eager.
* **`connect_args` is not passed to `BigQueryDialect` or `bigquery.Client`.** SQLAlchemy forwards it strictly to `google.cloud.bigquery.dbapi.connect()` (via `BigQueryDialect.connect()`).
* **`create_engine()` is currently eager in `sqlalchemy-bigquery`, not lazy.** Unlike most SQLAlchemy dialects, `BigQueryDialect.create_connect_args()` reads credential files or calls `google.auth.default()` and constructs `bigquery.Client` during `create_engine()`, before `engine.connect()`.
* **`?user_supplied_client=true` skips job-config setup and requires `connect_args={"client": ...}`.** It does not attach URL `QueryJobConfig` options, `default_dataset`, `billing_project_id` mappings, or `client_options` to the supplied client, and `BigQueryDialect.connect()` raises `ValueError` if `connect_args["client"]` is omitted or `None`.

#### Why URL Query Parameters Exist Alongside Python Keyword Arguments

Many SQLAlchemy integrations (such as Flask-SQLAlchemy `SQLALCHEMY_DATABASE_URI`, plain `alembic.ini`, and BI tools) accept only a single connection URL string, so `sqlalchemy-bigquery` exposes a subset of options in the URL query string.

#### Why `?user_supplied_client=true` Exists Today

Passing `connect_args={"client": my_client}` (or a custom `creator=` / `pool=`) alone does not prevent `sqlalchemy-bigquery` from building a `bigquery.Client`. Two behaviors collide during `create_engine()`:

1. **`BigQueryDialect.create_connect_args(url)` builds `bigquery.Client` eagerly** (rather than waiting for `dbapi.connect()`), so one shared client can be reused across pooled connections and `client.project` is available upfront.
2. **SQLAlchemy merges `connect_args` (and inspects `creator=` / `pool=`) only *after* `create_connect_args(url)` returns**, so the dialect cannot tell from `url` alone that the caller supplied a client.

Without an opt-out flag in the URL, `create_connect_args()` loads ambient ADC (failing with `DefaultCredentialsError` when no ADC exists) and constructs a throwaway `bigquery.Client` that SQLAlchemy immediately overwrites with `connect_args["client"]`. `?user_supplied_client=true` exists only as that out-of-band opt-out signal (see [Proposed Migration Roadmap](#proposed-migration-roadmap) for its deprecation and removal).

#### Five-Phase Call Flow (Current Behavior)

```mermaid
sequenceDiagram
    participant Caller
    participant SA as SQLAlchemy
    participant Dialect as sqlalchemy-bigquery
    participant BQ as google-cloud-bigquery

    Caller->>SA: create_engine(url, **kwargs)
    Note over SA,BQ: Phase 1 - Import (once per process, on first create_engine or explicit import)
    SA->>Dialect: Load entry point bigquery -> BigQueryDialect
    Dialect->>BQ: Import dbapi module

    Note over SA,BQ: Phase 2 - Engine Creation (eager, once per Engine)
    SA->>Dialect: import_dbapi() or dbapi()
    SA->>Dialect: BigQueryDialect(**dialect_kwargs)
    SA->>Dialect: create_connect_args(url)
    Dialect->>Dialect: parse_url(url), merge precedence, create_bigquery_client()
    Dialect->>BQ: bigquery.Client(...)
    Dialect-->>SA: ([], cparams)
    SA->>Dialect: engine_created(engine)

    Note over Caller,BQ: Phase 3 - First Checkout (lazy, per pooled connection)
    Caller->>SA: engine.connect()
    SA->>Dialect: connect(*cargs, **cparams merged with connect_args)
    Dialect->>BQ: dbapi.connect(**cparams)
    BQ->>BQ: Create BigQueryReadClient if enabled

    Note over Caller,BQ: Phase 4 - Execution Time (per statement)
    Caller->>SA: conn.execute(stmt)
    SA->>Dialect: create_cursor() (BigQueryExecutionContext) sets arraysize
    SA->>Dialect: do_execute() forwards job_config
    Dialect->>BQ: cursor.execute(sql, params, job_config)

    Note over Caller,BQ: Phase 5 - Teardown
    Caller->>SA: conn.close() (returns to pool)
    Caller->>SA: engine.dispose()
    SA->>BQ: Closes pooled connections and owned BigQueryReadClient (leaves shared Client open)
```

### Public SQLAlchemy API Surface

This table maps SQLAlchemy's [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) APIs using SQLAlchemy 2.x as baseline. Follow those upstream docs for full signatures; unlisted `create_engine()` and `Connection` APIs use default SQLAlchemy behavior without dialect overrides.

| Entry point / option | Category | `sqlalchemy-bigquery` behavior (current) |
| :--- | :--- | :--- |
| `create_engine(url, **kwargs)` | Implemented here | Primary entry point; routes matching keyword arguments to `BigQueryDialect.__init__` (including inherited `DefaultDialect.__init__` arguments), remaining known arguments to `Engine`/`Pool`, and raises `TypeError` on unknown names. |
| `URL.create()` / `make_url()` | Handled by SQLAlchemy | Produces a `URL` object (not wrapped by `_CredentialsHidingURL`). Repeated query keys become `tuple` values (see [Known Quirks, Silent Drops, and Telemetry](#known-quirks-silent-drops-and-telemetry)). |
| `engine_from_config(cfg, prefix, **kwargs)` | Handled by SQLAlchemy (caveat) | Forwards stripped keys to `create_engine()`, but does not coerce string values from `.ini` files for BigQuery keyword arguments (for example, `arraysize="1000"` stays `str`). |
| `connect_args` | Implemented here (boundary) | Merged onto `cparams` after `create_connect_args()` (overriding matching keys) and passed to `dbapi.connect()` via `BigQueryDialect.connect()`. Only `client`, `bqstorage_client`, and `prefer_bqstorage_client` are accepted. |
| `Engine` / `Pool` pass-through options (`pool`, `poolclass`, `pool_*`, `echo`, `echo_pool`, `hide_parameters`, `query_cache_size`) | Handled by SQLAlchemy (caveat) | Defaults to `QueuePool` around one shared `bigquery.Client`. Passing an existing `pool` still runs `create_connect_args()` first and eagerly builds a throwaway `bigquery.Client` unless `?user_supplied_client=true` is set. `pool_pre_ping=True` runs `SELECT 1` as a real BigQuery query (`is_disconnect()` is not overridden and always returns `False`). `pool_reset_on_return` defaults to rollback (`"rollback"` / `True`), which calls the no-op `do_rollback()`. `query_cache_size` has no effect because `supports_statement_cache = False` (compiled-SQL statement caching is disabled). |
| `plugins` / URL `?plugin=` | Handled by SQLAlchemy | SQLAlchemy strips `?plugin=` before `parse_url()` sees `url.query`. |
| `module` | Handled by SQLAlchemy (caveat) | Overrides `import_dbapi()`/`dbapi()`. Reflection assumes `connection.connection._client` exists. |
| `create_mock_engine()` | Handled by SQLAlchemy | Supported for offline DDL compilation without connecting. |
| `creator` | Potentially applicable (caveat) | Replaces `dbapi.connect()` in the pool, but does **not** bypass `create_connect_args()`: SQLAlchemy still parses the URL into dialect attributes and eagerly builds and discards a `bigquery.Client` unless `?user_supplied_client=true` is set. Reflection fails if `creator` returns a connection without `._client`, or if `?user_supplied_client=true` is combined with a hostless URL in `_get_table_or_view_names()` / `get_schema_names()` (which pass bare `self.project_id`, whereas `_get_table()` already uses `self.project_id or client.project`). |
| `DialectEvents.do_connect` | Potentially applicable (caveat) | Runs per new DB-API connection *after* `create_connect_args()` has built the eager `bigquery.Client` (unless `?user_supplied_client=true` is set). |
| `create_pool_from_url()` | Potentially applicable (caveat) | Builds a standalone pool without an `Engine`; still calls `create_connect_args()` eagerly, and passes `_initialize=False` (skipping `on_connect_url`/`initialize`). |
| `create_async_engine()` | Potentially applicable (unsupported) | Unsupported; `BigQueryDialect.is_async` remains `False`. |
| `Engine.connect()` / `Engine.begin()` | Handled by SQLAlchemy (caveat) | Checks out a pooled `Connection` (calling `BigQueryDialect.connect()` → `dbapi.connect()` when the pool needs a slot). `begin()` enters a transaction block, but `commit()` and `do_rollback()` are no-ops. |
| `Engine.dispose()` | Handled by SQLAlchemy (caveat) | Closes checked-in pooled `dbapi.Connection` instances (and their owned `BigQueryReadClient` channels) and swaps the pool, but never closes the shared `bigquery.Client` (`_owns_client = False`). |
| `Connection.close()` | Handled by SQLAlchemy | Returns the DB-API connection to the pool (running `pool_reset_on_return`). When the pool actually closes a `dbapi.Connection`, its owned `BigQueryReadClient` closes while the shared `bigquery.Client` stays open. |
| `Engine` / `Connection.execution_options()` | Implemented here (partial) | `job_config` (a `google.cloud.bigquery.job.QueryJobConfig` instance) is forwarded by `do_execute()` and merged with `client.default_query_job_config` (see [Phase 4: Execution Time](#phase-4-execution-time) for `do_execute_no_params()` and `do_executemany()` caveats). |

#### Out of Scope / Does Not Apply to BigQuery

* **`url.username`, `url.password`, and `url.port`:** BigQuery uses Google Cloud OAuth credentials over HTTPS; `parse_url()` silently ignores these URL slots (see [Future Improvements](#future-improvements) regarding eventually rejecting them).
* **Transactions, savepoints, two-phase commit, and isolation levels:** This dialect does not support multi-statement transactions. `dbapi.Connection.commit()` is a no-op, `dbapi.Connection` defines no `rollback()` method (SQLAlchemy's upstream dialect compliance tests monkey-patch it in [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py)), and `BigQueryDialect.do_rollback()` is a no-op. `Connection.begin_nested()` emits a `SAVEPOINT` statement (unsupported by BigQuery), and `Connection.begin_twophase()`, `isolation_level`, `get_isolation_level()`, and `set_isolation_level()` raise `NotImplementedError`.

#### Implementation-Relevant SQLAlchemy Version Deltas & CI Matrix

Only version differences that affect how `sqlalchemy-bigquery` (or its tests) is implemented are listed:

* **`dbapi()` alongside `import_dbapi()`:** SQLAlchemy 1.4 calls `dbapi()`; 2.0+ calls `import_dbapi()`. Both are kept on `BigQueryDialect`. Similarly, `DefaultDialect.connect()` reads `self.dbapi` on 1.4 and `self.loaded_dbapi` on 2.0+, so dialect overrides must delegate via `super().connect(*cargs, **cparams)`.
* **`_CredentialsHidingURL.__reduce__()`:** SQLAlchemy 1.4 unpickles `URL` subclasses as plain `URL` objects (exposing `credentials_base64`), so `__reduce__()` preserves the subclass.
* **`str(engine.url)` redaction:** SQLAlchemy 1.4 leaves secrets visible in `str(url)` while 2.0+ masks them; [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) branches on `sqlalchemy_before_2_0` to test both.

Declared support in [`setup.py`](../../setup.py) is `sqlalchemy>=1.4.41,<3.0.0` (Python `>=3.11`). CI pins lower-bound dependencies—including `sqlalchemy==1.4.41`, `google-cloud-bigquery==3.20.1`, `google-cloud-bigquery-storage==2.29.0`, and `google-api-core==2.25.0`—in [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) for Python 3.11 `unit` and `system_noextras` (system tests without optional `bqstorage`/`geography`/`alembic` extras) runs, leaves dependencies unpinned on Python 3.12–3.15 (pulling latest stable), and runs `system` (Python 3.12) and `compliance` (Python 3.15, per [`noxfile.py`](../../noxfile.py) `DEFAULT_PYTHON_VERSION`) without a 1.4 pin. The `nox` `prerelease_deps` session upgrades `sqlalchemy` with `--pre` (unit and system tests, not compliance).

### Connection Walkthrough

The first four subsections follow Phases 1–4 of the current-behavior diagram above, followed by two traced parameter examples.

#### Phase 1: Import

* **Step 1 — Registration and discovery:**
  * Installing the package registers one entry point in [`setup.py`](../../setup.py): `bigquery = sqlalchemy_bigquery:BigQueryDialect` under `sqlalchemy.dialects`, so `create_engine("bigquery://...")` loads the package without an explicit import.
  * Outside pytest, `bigquery+bigquery://...` fails with `sqlalchemy.exc.NoSuchModuleError` because `URL._get_entrypoint()` replaces `+` with `.` and calls `registry.load("bigquery.bigquery")`.
  * *Test-only registration:* [`tests/conftest.py`](../../tests/conftest.py) registers both `bigquery` and `bigquery.bigquery` (the only occurrence in the package, test-only; it predates [`_bigquery_generate_driver_url()`](../../sqlalchemy_bigquery/provision.py), which strips the explicit `+bigquery` driver suffix—mapping `bigquery+bigquery://` back to `bigquery://`—for the compliance tests). `base.py` exposes `dialect = BigQueryDialect` (SQLAlchemy's legacy module-level alias checked by `URL._get_entrypoint()`, re-exported in [`__init__.py`](../../sqlalchemy_bigquery/__init__.py)).
  * *Obsolete-package warning:* [`__init__.py`](../../sqlalchemy_bigquery/__init__.py) emits a `UserWarning` if `pybigquery` is installed (`setup.py` sets `obsoletes=["pybigquery"]`, which pip does not enforce).
  * *Import-time side effects:* Importing `sqlalchemy_bigquery` also registers `unnest`, optionally imports `geography`, and optionally registers Alembic's `SqlalchemyBigqueryImpl` (see [`__init__.py`](../../sqlalchemy_bigquery/__init__.py) and [`docs/alembic.rst`](../alembic.rst)) plus `@compiles` hooks.

#### Phase 2: Engine Creation (Eager)

* **Step 2 — DB-API binding:**
  * `base.py` imports `google.cloud.bigquery.dbapi` at module import time.
  * Both `import_dbapi()` and legacy `dbapi()` return that already-imported module rather than deferring the import.

* **Step 3 — Dialect instantiation:**
  * `create_engine()` inspects explicit parameter names on `BigQueryDialect.__init__` and routes matching keyword arguments there: `arraysize=5000`, `credentials_path=None`, `billing_project_id=None`, `location=None`, `credentials_info=None`, `credentials_base64=None`, `list_tables_page_size=1000`, and `client_options=None`.
  * Remaining `*args, **kwargs` (including inherited `DefaultDialect.__init__` options) are forwarded to `DefaultDialect.__init__`.

* **Step 4 — URL parsing:**
  * [`parse_url()`](../../sqlalchemy_bigquery/parse_url.py) reads `url.host` (`project_id`), `url.database` (`dataset_id`), connection query parameters, and `QueryJobConfig` query keys, returning a 9-tuple (see `parse_url.py` for exact tuple order and delimiter parsing). When no recognized `QueryJobConfig` keys are present, `parse_url()` still returns an empty `QueryJobConfig()` if `dataset_id` is set or if unrecognized keys leave `query` non-empty.
  * Pass three slashes (for example, `bigquery:///?a=b`) when omitting both `project` and `dataset` with query parameters.

* **Step 5 — Argument merging and `?user_supplied_client=true`:**
  * `BigQueryDialect.create_connect_args(url)` calls `parse_url(url)` and mutates dialect attributes in place (repeated calls retain prior merged values instead of resetting to defaults).
  * URL values win over `__init__` via truthy `or` for `arraysize`, `list_tables_page_size`, and `location`.
  * Credential keyword arguments win all-or-nothing over URL credentials via `_should_use_credentials_from_url()`.
  * `billing_project_id` defaults to `project_id`.
  * `self._user_supplied_client` records the parsed boolean flag. If `?user_supplied_client=true`, `create_connect_args()` returns `([], {})` early—skipping client construction, `client.project` backfill, and `create_job_config()` (required because SQLAlchemy has not yet merged `connect_args` or inspected `creator=` / `pool=`; see [Why `?user_supplied_client=true` Exists Today](#why-user_supplied_clienttrue-exists-today)).

* **Step 6 — Eager client and credential creation:**
  * `create_connect_args()` calls [`_helpers.create_bigquery_client()`](../../sqlalchemy_bigquery/_helpers.py) during `create_engine()`, passing `project_id=self.billing_project_id` and `location=self.location` (which forward to `bigquery.Client(project=project_id, location=location, ...)`).
  * Credentials load in order `credentials_path` > `credentials_base64` > `credentials_info` > `google.auth.default(scopes=SCOPES)`. All three explicit options load `service_account.Credentials` only; `credentials_base64` is decoded before checking `credentials_path`, so malformed `credentials_base64` raises an error even when `credentials_path` takes precedence. When `project_id` is omitted, an explicit `credentials.project_id` takes precedence over `GOOGLE_CLOUD_PROJECT`.
  * `SCOPES` hardcodes `bigquery`, `cloud-platform`, and `drive`.
  * `_normalize_client_options()` converts `google.api_core.client_options.ClientOptions | Mapping | None` into a fresh `ClientOptions` copy (raising `TypeError` on other types and `ValueError` on unknown dict keys) *after* credentials are constructed.
  * `google_client_info()` sets `user_agent="sqlalchemy/<sqlalchemy.__version__>"`.
  * `create_bigquery_client()` also accepts two unused internal parameters (`user_agent`, misannotated `Optional[ClientInfo]` though `google_client_info()` expects `Optional[str]`, and `default_query_job_config`); `create_connect_args()` passes neither.

* **Step 7 — Default `QueryJobConfig` assembly:**
  * `create_connect_args()` backfills `self.project_id` and `self.billing_project_id` from `client.project` so explicit credentials beat ambient ADC when the URL omits a host.
  * It then sets `client.default_query_job_config = self.create_job_config(provided_job_config)`, where `provided_job_config` is the `QueryJobConfig` (or `None`) returned by `parse_url()`.
  * `create_job_config()` mutates `provided_job_config` in place, populating `default_dataset` from `project_id` and `dataset_id`. When `project_id != billing_project_id`, it overwrites `job_config.connection_properties` with `[ConnectionProperty(key="dataset_project_id", value=project_id)]`.
  * If `dataset_id` is set and `project_id` is still falsy, it calls `google.auth.default()` without `scopes` to obtain a default project ID for `default_dataset`.
  * Finally, it returns `([], {"client": client})`.

* **Step 8 — Post-creation URL redaction:**
  * After `create_connect_args()` succeeds, `BigQueryDialect.engine_created(engine)` wraps `engine.url` in `_CredentialsHidingURL` when `"credentials_base64"` is in `engine.url.query`, masking that query parameter inside `render_as_string(hide_password=True)`.

#### Phase 3: First Checkout (Lazy)

* **Step 9 — `connect_args` merge, `BigQueryDialect.connect()`, and `dbapi.connect()`:**
  * SQLAlchemy merges `connect_args` onto `cparams` (overriding matching keys) and calls `BigQueryDialect.connect(*cargs, **cparams)`, which validates that `cparams.get("client")` is not `None` when `self._user_supplied_client` is `True` (raising `ValueError` otherwise, without calling `dbapi.connect()`) and then delegates to `super().connect(*cargs, **cparams)` → [`dbapi.connect()`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) with `(client=None, bqstorage_client=None, prefer_bqstorage_client=True)`.
  * Passing `client` sets `Connection._owns_client = False`, so `Connection.close()` and `engine.dispose()` never close the shared `bigquery.Client`. Because `cparams` is captured at engine creation, `engine.dispose()` after `os.fork()` reuses the same client; `create_engine()` must run after `os.fork()`.
  * If `prefer_bqstorage_client=False`, any caller-supplied `bqstorage_client` is silently discarded and no Storage client is created. When `prefer_bqstorage_client=True` and `bqstorage_client` is `None`, each `Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`; if a client is returned, `Connection` owns it and closes its transport and gRPC channel on `Connection.close()` (otherwise, if `google-cloud-bigquery-storage` is missing/outdated or a custom endpoint blocks creation, it emits a `UserWarning` and falls back to REST). When `prefer_bqstorage_client=True` and a caller passes `bqstorage_client`, `Connection` still validates the installed Storage dependency and never closes the caller-supplied client.
  * Reflection reads `connection.connection._client` alongside `self.project_id`, `self.dataset_id`, and `self.list_tables_page_size`.

#### Phase 4: Execution Time

* **Step 10 — Cursor creation and execution:**
  * `BigQueryExecutionContext.create_cursor()` sets `cursor.arraysize = self.dialect.arraysize` only when truthy.
  * `BigQueryDialect.do_execute()` forwards truthy `context.execution_options.get("job_config")` to `cursor.execute()`. Neither `do_execute_no_params()` (used for parameterless execution) nor `do_executemany()` is overridden, and `dbapi.Cursor.executemany()` does not accept `job_config`, so those paths drop `execution_options["job_config"]`.
  * Methods not overridden on `BigQueryDialect` include `get_pool_class` (and `get_dialect_pool_class` in SQLAlchemy 2.0+), `on_connect`, `on_connect_url`, `initialize`, `do_ping`, `is_disconnect`, `do_begin`, `do_commit`, `do_close`, `get_isolation_level`, and `set_isolation_level`. The `is_async` boolean class attribute also stays at its default `False`.

#### Traces of Two Implemented Parameters

Neither `location` nor `client_options` enforces a cross-channel conflict error today (`_normalize_client_options()` is the closest precedent for keyword-only client configuration; see [Future Improvements](#future-improvements) for multi-channel design goals):

* **`location` (URL + keyword argument):** `create_engine("bigquery://p?location=EU", location="US")` -> `BigQueryDialect.__init__` stores `self.location = "US"` -> `parse_url()` returns `"EU"` -> `create_connect_args()` computes `location or self.location` (`"EU"` wins silently; `?location=` falls back to `"US"`) -> passed to `create_bigquery_client(location="EU")` -> `bigquery.Client(location="EU")`.
* **`client_options` (keyword argument only):** `create_engine("bigquery://p", client_options={"universe_domain": "..."})` -> `BigQueryDialect.__init__` stores `self.client_options` -> `parse_url()` ignores `?client_options=...` -> `create_connect_args()` forwards `self.client_options` -> `_normalize_client_options()` validates and copies -> `bigquery.Client(client_options=...)`.

### Parameter & Precedence Reference

#### Connection and Client Parameters

*Note:* Keyword-only parameters and unrecognized keys are silently ignored if passed in the URL query string.

| Parameter | Accepted channel(s) | Default | Precedence / parsing | Consumed by | With `?user_supplied_client=true` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `project_id` | URL host (rejected in query) | `None` (backfilled from `client.project`) | Single channel | `BigQueryDialect`, `create_job_config`, `create_bigquery_client` (via `billing_project_id`) | Stored on `self`; never backfilled from supplied client |
| `dataset_id` | URL database (rejected as `dataset_id`/`default_dataset` in query) | `None` | Single channel (`url.database or None`) | `BigQueryDialect`, `create_job_config` | Stored on `self`; `default_dataset` not applied |
| `billing_project_id` | `create_engine()` keyword argument only | `None` (falls back to `project_id`, then `client.project`) | With a URL host, sets `Client.project` while `self.project_id` keeps the host; if URL host is omitted, `self.project_id` becomes `billing_project_id` | `create_bigquery_client`, `create_job_config` | Stored on `self`; `self.project_id` stays `None` if host omitted; `dataset_project_id` not applied |
| `location` | URL query, `create_engine()` keyword argument | `None` | URL wins via truthy `or` (empty URL string falls back) | `create_bigquery_client` | Stored on `self`; not passed to client |
| `arraysize` | URL query (`int`), `create_engine()` keyword argument | `5000` | URL wins via truthy `or` (`?arraysize=0` falls back to `self.arraysize`, which may be a keyword argument or `5000`; `0`/`None` skipped in `create_cursor()`) | `BigQueryExecutionContext.create_cursor` | Still applied on cursor |
| `list_tables_page_size` | URL query (`int`), `create_engine()` keyword argument | `1000` | URL wins via truthy `or` (`?list_tables_page_size=0` falls back) | Reflection (`_get_table_or_view_names`) | Still used by reflection |
| `credentials_path` | URL query, `create_engine()` keyword argument | `None` | Keyword tier beats URL tier; #1 within tier | `create_bigquery_client` | Stored on `self`; ignored |
| `credentials_base64` | URL query (masked in `engine.url`), `create_engine()` keyword argument | `None` | Keyword tier beats URL tier; #2 within tier (decoded before `credentials_path` check; `"e30="` decodes to `{}` and overwrites `credentials_info`, falling through to ADC) | `create_bigquery_client` | Stored on `self`; ignored |
| `credentials_info` | `create_engine()` keyword argument only (silently ignored in URL) | `None` | Keyword tier beats URL tier; #3 within tier (`{}` is falsy) | `create_bigquery_client` | Stored on `self`; ignored |
| `client_options` | `create_engine()` keyword argument only | `None` | `ClientOptions \| Mapping \| None` via `_normalize_client_options()` | `bigquery.Client` | Stored on `self`; ignored |
| `user_supplied_client` | URL query only | `False` | `.lower() == "true"` (unlike `parse_boolean()`, which accepts only `"true"`/`"false"` case-insensitively and raises `ValueError` on other strings; `"1"`/`"yes"` become `False`) | `create_connect_args`, `connect` | Triggers early `([], {})` return in `create_connect_args()`; `connect()` raises `ValueError` if `connect_args["client"]` is missing or `None` |
| `client` | `connect_args` | `None` | Overwrites `cparams["client"]` | `BigQueryDialect.connect`, `dbapi.connect` | Required by `BigQueryDialect.connect()`; passed to `dbapi.connect()` |
| `bqstorage_client` | `connect_args` | `None` | Discarded when `prefer_bqstorage_client=False`; validated when `True` (falls back to REST with `UserWarning` if Storage extra is missing/outdated); closed by `dbapi.Connection` only when created by it | `dbapi.connect` | Same |
| `prefer_bqstorage_client` | `connect_args` | `True` | Controls whether `bqstorage_client` is used or auto-created | `dbapi.connect` | Same |
| `job_config` | `execution_options` (per-engine/conn/stmt) | `None` | Must be a `QueryJobConfig` instance (`TypeError` otherwise); truthy check in `do_execute()`, then merged with `client.default_query_job_config` (explicit fields override defaults) | `cursor.execute` | Still forwarded |

**Credential precedence (two stages):**

1. If *any* of `credentials_path`, `credentials_info`, or `credentials_base64` is truthy in `create_engine()` keyword arguments, both URL credential parameters are ignored (`_should_use_credentials_from_url()`).
2. Within the winning tier: `credentials_path` > `credentials_base64` > `credentials_info` > `google.auth.default(scopes=SCOPES)`. All three explicit parameters load `service_account.Credentials` only (not authorized-user or external-account/workload identity JSON), whereas `google.auth.default()` supports standard ADC credential types including authorized-user identities.

#### URL Query `QueryJobConfig` and Rejected Keys

See [`parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) as the source of truth for parsing rules and delimiters.

| Handling | Keys |
| :--- | :--- |
| Supported `QueryJobConfig` | `clustering_fields`, `create_disposition`, `destination`, `destination_encryption_configuration`, `dry_run`, `labels`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition` |
| Raises `ValueError` | Legacy/deprecated: `use_legacy_sql`, `allow_large_results`, `flatten_results`, `maximum_billing_tier`. Rejected in query string (pass in the URL host/database as `bigquery://<project>/<dataset>` instead): `default_dataset`, `dataset_id`, `project_id`. |
| Raises `NotImplementedError` | `query_parameters`, `table_definitions`, `time_partitioning`, `udf_resources` |
| Unknown keys | Silently ignored (including typos and `?credentials_info=...`); because `query` remains non-empty, `parse_url()` returns an empty `QueryJobConfig()` instead of `None` (it also returns an empty `QueryJobConfig()` when `dataset_id` is set and `query` is empty). |

#### Known Quirks, Silent Drops, and Telemetry

* **`client_options.scopes` is ignored:** `SCOPES` hardcodes `bigquery`, `cloud-platform`, and `drive` (whereas [`Client.SCOPE`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) is `cloud-platform` only). Because `create_bigquery_client()` always passes pre-scoped `credentials` into `bigquery.Client()`, those scopes remain untouched. Passing `credentials_file` or `api_key` inside `client_options` raises `google.api_core.exceptions.DuplicateCredentialArgs` (even with ADC, because ADC is already resolved); `client_options.quota_project_id` is applied to the credentials.
* **`?user_supplied_client=true` mismatches:** Setting `?user_supplied_client=true` without `connect_args={"client": ...}` (or with `connect_args={"client": None}`) raises `ValueError` inside `BigQueryDialect.connect()` (note the live check inspects only `cparams.get("client")`, not positional `cargs[0]`, and `creator=`/`pool=` bypass `BigQueryDialect.connect()`). Passing `connect_args={"client": ...}`, `creator=`, or `pool=` *without* `?user_supplied_client=true` still eagerly builds and authenticates a throwaway `bigquery.Client`, then drops it without closing.
* **Repeated URL query keys:** SQLAlchemy stores repeated keys (for example, `?k=a&k=b`) as a `tuple`; `parse_url()` expects `str` and raises `AttributeError` or `TypeError` (or forwards a raw `tuple`).
* **`_CredentialsHidingURL` limits:** Runs after `create_connect_args()`, so errors during `create_connect_args()` see an unwrapped `URL`. It does not wrap `make_url()`, a caller's own `URL` object, `create_pool_from_url()`, or `dialect.credentials_base64` (and the raw string stays in `engine.url.query["credentials_base64"]`). Standard `URL` mutators (`set()`, `update_query_*()`, `difference_update_query()`) and `pickle` preserve `_CredentialsHidingURL` without leaking `credentials_base64` in `repr()` (verified live on SQLAlchemy `1.4.41`, `2.0.59`, and `2.1.10`).
* **Telemetry and diagnostics:** `google_client_info()` sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__`. Because `dbapi.Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`, auto-created `BigQueryReadClient` instances do not inherit the parent REST client's `sqlalchemy/` user agent or other `client_options` fields (only `universe_domain` is inherited): `google-cloud-bigquery` supplies its own default Storage `ClientInfo` (amended with its `legacy-gcb/... pandas-gbq/...` user agent), and falls back to REST with a `UserWarning` when a custom `api_endpoint` or `BIGQUERY_EMULATOR_HOST` is configured. None of the silent-drop or precedence-override paths in `sqlalchemy-bigquery` emit logs or warnings.
* **Unclosed reflection connections when passed an `Engine`:** Four reflection methods—`_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`—call `connection.connect()` when given an `Engine` without closing the checked-out connection (`has_table()`, `get_columns()`, `get_table_comment()`, and `get_view_definition()` delegate to `_get_table()`).
* **Two distinct in-place `QueryJobConfig` mutations:** (1) `BigQueryDialect.create_job_config()` mutates `provided_config` in place (becoming a thread race once `connect()` calls it concurrently across pooled connections; fixed in Migration Stage 1b); (2) `dbapi.Cursor._execute()` assigns `query_parameters` directly onto a truthy `job_config` passed through `execution_options["job_config"]`, mutating shared caller instances in place (upstream `google-cloud-bigquery` behavior, unchanged by this migration).

---

## Proposed Migration Roadmap

> **Proposed — not implemented yet.** Do not treat this section as current behavior. As each PR below ships, update [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) and [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance) in the same PR.

### Distinguishing SQLAlchemy's Three `connect` Hooks

The migration relies on the separation between three SQLAlchemy hooks that are easy to conflate:

| Hook | Owner | When SQLAlchemy invokes it | Role in target lazy design |
| :--- | :--- | :--- | :--- |
| `BigQueryDialect.create_connect_args(url)` | `sqlalchemy-bigquery` | Once inside `create_engine()`, **before** `connect_args`, `creator=`, or `pool=` are read. | Zero-I/O URL parsing, eager structural validation, URL warning emission, and immutable config snapshotting; returns `([], {})`. |
| `DialectEvents.do_connect` | User event listener | On each new DB-API connection checkout, **before** `BigQueryDialect.connect()`. | Receives opaque `cargs`/`cparams` (containing user `connect_args`); may inject `cparams["client"]` or return a connection directly. |
| `BigQueryDialect.connect(*cargs, **cparams)` | `sqlalchemy-bigquery` | On each new pooled DB-API connection checkout (unless bypassed by `creator=`, `pool=`, or a `do_connect` listener returning a connection). | Detects caller-supplied `client`, checks option compatibility, lazily builds one dialect-owned `bigquery.Client` per `dbapi.Connection` when absent, and delegates to `super().connect(...)` with `close_client=True` when supported. |

### Target Five-Phase Call Flow (After Migration Stage 1 and Stage 2)

```mermaid
sequenceDiagram
    participant Caller
    participant SA as SQLAlchemy
    participant Dialect as sqlalchemy-bigquery
    participant BQ as google-cloud-bigquery

    Caller->>SA: create_engine(url, **kwargs)
    Note over SA,BQ: Phase 1 - Import (unchanged)
    Note over SA,BQ: Phase 2 - Engine Creation (zero I/O)
    SA->>Dialect: BigQueryDialect(**dialect_kwargs)
    SA->>Dialect: create_connect_args(url)
    Dialect->>Dialect: parse_url(url), validate client_options, emit URL warnings, snapshot config
    Dialect-->>SA: ([], {})
    SA->>Dialect: engine_created(engine)

    Note over Caller,BQ: Phase 3 - Pooled Checkout (lazy, per pooled DB-API connection)
    Caller->>SA: engine.connect()
    SA->>Dialect: connect(*cargs, **cparams merged with connect_args)
    alt Caller supplied client in cargs[0] or cparams["client"]
        Dialect->>Dialect: Check option conflicts (warn in Stage 1f, ValueError in OAuth Scopes Phase 1 or Stage 2)
        Dialect->>BQ: super().connect(*cargs, **cparams)
    else Dialect builds client
        Dialect->>Dialect: create_bigquery_client() and clone QueryJobConfig
        Dialect->>BQ: bigquery.Client(...)
        Dialect->>BQ: super().connect(..., client=client, close_client=True)
    end
    BQ->>BQ: Create BigQueryReadClient if enabled

    Note over Caller,BQ: Phase 4 - Execution Time (unchanged, reflection falls back to client.project)

    Note over Caller,BQ: Phase 5 - Teardown (NullPool return, pool_recycle, overflow, engine.dispose)
    Caller->>SA: conn.close() / engine.dispose()
    SA->>BQ: dbapi_connection.close() closes owned Client and owned BigQueryReadClient (leaves caller-supplied Client open)
```

### Cross-Design Merge Sequence

Migration Stage 1 lands in six small, independently revertible `sqlalchemy-bigquery` PRs (`1a`–`1f`) with one upstream prerequisite PR in sibling package `google-cloud-bigquery` (`3.48.0`). All of Stage 1 lands **before** OAuth Scopes Phase 1 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) so OAuth scopes ships directly on lazy `BigQueryDialect.connect()` without recommending `?user_supplied_client=true`:

| Order | Milestone | Package / Design Owner | Scope Summary |
| :--- | :--- | :--- | :--- |
| 0 *(prerequisite for 1d)* | **Upstream Client Ownership (`3.48.0`)** | `google-cloud-bigquery` (this design) | Add keyword-only `close_client` to `dbapi.connect()` / `dbapi.Connection`, guard `Connection.close()` REST vs. Storage teardown with `try/finally`, and guard `bigquery.Client.close()` on `self._http_internal is not None`. Released to PyPI ahead of Stage 1d. |
| 0 *(parallel)* | OAuth Scopes Phase 0a (`normalize_client_options`) | [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Raise `google-api-core>=2.46.0` and replace local `_helpers._normalize_client_options()` with upstream `google.api_core.client_options.normalize_client_options()`. *(Can merge before or after Stage 1d; if after Stage 1d, also updates `base.py`'s call site.)* |
| 1 | **Migration Stage 1a (`ParsedURL`)** | This design (`1.x`) | Mark `parse_url.py` non-public; replace 9-tuple with frozen `ParsedURL` dataclass; pop all 11 `QueryJobConfig` keys; record explicit URL job-config keys, unknown keys, and `user_supplied_client` presence with zero side effects. |
| 2 | **Migration Stage 1b (Reflection & Job-Config Fixes)** | This design (`1.x`) | Close `Engine` reflection checkouts in all four checkout methods; decouple hostless `project_id` / `billing_project_id` fallback in reflection and `create_job_config()` (cloning `provided_config` up front); stop eager `project_id` backfill in `create_connect_args()`. |
| 3 *(independent)* | **Migration Stage 1c (Telemetry & Stacklevel Helper)** | This design (`1.x`) | Append `sqlalchemy_bigquery/<version>` to `google_client_info()` and add Python 3.11-compatible `_find_caller_stacklevel()`. *(Independent of 1a/1b; can merge first so BigQuery API telemetry identifies active package versions early for pre-`2.0.0` notifications.)* |
| 4 | **Migration Stage 1d (Lazy `connect()`, `google-cloud-bigquery>=3.48.0`, & `user_supplied_client` Deprecation)** | This design (`1.x`) | Raise `google-cloud-bigquery>=3.48.0,<4.0.0`; move `bigquery.Client` creation out of `create_connect_args()` (`([], {})`, frozen config snapshot) into `BigQueryDialect.connect()` passing `close_client=True` directly; preserve existing `ValueError` for `?user_supplied_client=true` without a client; create `sqlalchemy_bigquery.exceptions` with `UserSuppliedClientFutureWarning`. |
| 5 | **Migration Stage 1e (Unknown URL Key Warning)** | This design (`1.x`) | Add `UnknownQueryParameterFutureWarning` to `sqlalchemy_bigquery.exceptions` and emit it in `create_connect_args()` after eager validation succeeds when unknown query keys are present. |
| 6 | **Migration Stage 1f (Legacy Client-Option Conflict Warning)** | This design (`1.x`) | Add `ClientOptionConflictFutureWarning` to `sqlalchemy_bigquery.exceptions` and emit it in `BigQueryDialect.connect()` when legacy incompatible options are combined with a caller-supplied client. |
| 7 | OAuth Scopes Phase 1 | [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Add `DefaultScopesFutureWarning` to `sqlalchemy_bigquery.exceptions`, honor `client_options.scopes` and `?scopes=...`, and raise `ValueError` in `BigQueryDialect.connect()` before Stage 1f's warning check when `scopes` is combined with a caller-supplied client. |
| 8 | **Migration Stage 2** + OAuth Scopes Phase 2 | `2.0.0` (both designs) | Remove `user_supplied_client`, reject unknown URL query keys and legacy client-option conflicts with `ValueError`, remove retired `1.x` warning classes, and narrow default scopes to `cloud-platform`. |

### Architectural Contracts

#### 1. Upstream `google-cloud-bigquery` Client Ownership & Safe Teardown (`3.48.0`)

* **Explicit ownership in `dbapi.connect()` and `dbapi.Connection`:** Add keyword-only `*, close_client: Optional[bool] = None`. When `close_client is None`, preserve current behavior (`self._owns_client = client is None`). When `close_client` is explicitly passed, honor it—except reject `client is None and close_client is False` with `ValueError` so DB-API never leaks a client it created itself. Passing `close_client=True` allows `dbapi.Connection.close()` to own dialect-created client teardown directly, including after `Connection.detach()`.
* **Isolated REST vs. Storage teardown in `Connection.close()`:** Wrap REST `self._client.close()` and owned `BigQueryReadClient` transport/gRPC teardown in `try/finally` so an exception closing the REST session cannot leak the gRPC channel.
* **Lazy-session guard in `bigquery.Client.close()`:** Guard `self._http._auth_request.session.close()` and `self._http.close()` with `if self._http_internal is not None:` (matching [`google-cloud-core`'s `Client.close()`](../../../google-cloud-core/google/cloud/client/__init__.py)), so closing an unused `bigquery.Client` never instantiates `AuthorizedSession`, runs `_validate_universe_domain()`, or invokes mTLS `client_cert_source` callbacks.

#### 2. Pure `ParsedURL` Parsing and Zero-I/O `create_connect_args(url)` (Stages 1a, 1d)

* **Pure `parse_url()` contract (Stage 1a):** `sqlalchemy_bigquery/parse_url.py` is documented as non-public and stays strictly pure (zero internal `sqlalchemy_bigquery` imports and zero warning emissions). `parse_url()` returns a frozen `ParsedURL` dataclass with optional defaults, pops all 11 recognized `QueryJobConfig` keys, records explicit URL job-config keys (`url_job_config_keys`), unrecognized leftover keys (`unknown_query_keys`), and `"user_supplied_client"` presence (`user_supplied_client_present`), and safely treats non-`str` repeated `user_supplied_client` tuples as `False` without raising `AttributeError`. To preserve compatibility with existing tests and reduce `None` branches, `parse_url()` keeps returning an empty `QueryJobConfig()` when `dataset_id` is set, while returning `None` when only unknown keys (and no `dataset_id`) are present.
* **Immutable dialect configuration & zero-I/O `create_connect_args()` (Stage 1d):** `BigQueryDialect` separates immutable constructor options from the per-URL resolved connection snapshot (stored in frozen internal config dataclasses). `create_connect_args(url)` performs zero filesystem or network I/O:
  1. Parses `url` into `ParsedURL`.
  2. Eagerly normalizes constructor `client_options` (failing fast at `create_engine()` on invalid types or unknown keys) and shallow-copies `credentials_info` (if a `Mapping`) so post-`create_engine()` caller mutations cannot affect later connections, while preserving `engine.dialect.client_options` object identity.
  3. Recomputes merged settings strictly from immutable constructor inputs plus `ParsedURL` (zero state carryover across repeated `create_connect_args()` calls, with `_should_use_credentials_from_url()` reading immutable constructor credentials).
  4. Emits URL lifecycle warnings (`UserSuppliedClientFutureWarning` in Stage 1d, `UnknownQueryParameterFutureWarning` in Stage 1e) **only after** all eager URL and `client_options` validation succeeds (preventing warnings under `-W error` from masking real `TypeError`/`ValueError` failures).
  5. Replaces the frozen connect snapshot and updates public dialect attributes only after validation succeeds, then returns `([], {})`. `cparams` is treated as an opaque internal dialect-to-DBAPI contract.

#### 3. Reflection Checkout Fix, Hostless Project Fallback, and Thread-Safe `create_job_config()` (Stage 1b)

* **Reflection checkout leak fix:** All four `Engine`-input checkout sites (`_get_table()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`) close checked-out connections via context management (`get_view_definition()`, `has_table()`, `get_columns()`, and `get_table_comment()` inherit the fix via `_get_table()`).
* **Decoupled hostless project fallback:** `create_connect_args()` stops backfilling `self.project_id` and `self.billing_project_id` from `client.project`. Reflection methods (`_get_table()`, `_get_table_or_view_names()`, and `get_schema_names()`) resolve the target project as `self.project_id or client.project`.
* **Thread-safe `create_job_config(self, provided_config, client_project=None)`:**
  * Keeps `client_project=None` optional for 1-argument compatibility.
  * Clones `provided_config` via `copy.deepcopy()` up front whenever non-`None` (including on early return) so concurrent `QueuePool` checkouts never share a mutable `QueryJobConfig`.
  * Attaches `ConnectionProperty(key="dataset_project_id", value=self.project_id)` **only** when URL `self.project_id` and effective billing project are both truthy and differ (`self.project_id and billing_project and self.project_id != billing_project`), eliminating spurious `dataset_project_id=None` on hostless URLs.
  * Resolves `default_dataset`'s project as `self.project_id or client_project or billing_project`, falling back to `google.auth.default()` only when all three are unset.

#### 4. Lazy `BigQueryDialect.connect()` and Client Ownership Teardown (Stage 1d)

* **Caller-supplied client detection:** `BigQueryDialect.connect(*cargs, **cparams)` treats a client as caller-supplied when positional `cargs[0]` is not `None` or keyword `cparams.get("client")` is not `None`. `connect_args={"client": None}` (or positional `cargs=(None, ...)`) is treated as no caller-supplied client; when injecting a dialect-built client, the dialect replaces positional slot 0 if `cargs` is non-empty, or sets `cparams = {**cparams, "client": client}` otherwise (never mutating caller dicts and avoiding duplicate-argument `TypeError`).
* **Delegating through `super().connect()`:** Always delegates via `super().connect(...)` rather than calling `dbapi.connect()` directly, preserving `create_engine(..., module=...)`, SQLAlchemy 2.x `self.loaded_dbapi`, and SQLAlchemy 1.4 `self.dbapi`.
* **Preserving live `?user_supplied_client=true` guard in `1.x`:** When no caller-supplied client is present and `?user_supplied_client=true` was set, `BigQueryDialect.connect()` continues raising `ValueError` (matching `HEAD` and existing unit tests, extended to recognize positional `cargs[0]`).
* **Per-connection client construction, rollback safety, and ownership teardown:**
  * Builds one `bigquery.Client` per pooled `dbapi.Connection` from the frozen connect snapshot and attaches a cloned `QueryJobConfig` via `create_job_config(..., client_project=client.project)`.
  * On `except BaseException:` during `create_job_config()` or `super().connect()`, closes `client` inside `contextlib.suppress(Exception)` before re-raising so failed checkouts never leak sessions and secondary teardown errors never mask the original exception.
  * Stage 1d raises `google-cloud-bigquery>=3.48.0,<4.0.0` and passes `close_client=True` to `super().connect(...)` whenever the active DB-API `connect` callable accepts `close_client` (always true for `google-cloud-bigquery >= 3.48.0`; guarded via signature inspection only so custom `create_engine(..., module=...)` DB-API doubles without `close_client` do not fail with `TypeError`). `dbapi.Connection.close()` owns REST client teardown directly—including across `create_engine(pool=create_pool_from_url(...))` dialect swaps and `Connection.detach()`—with **no** `BigQueryDialect.do_close()` override, no global registries, no locks, and no `os.register_at_fork` hooks.
* **Pooling and fork boundaries:** Each pooled `dbapi.Connection` owns its own `bigquery.Client` and credentials with no dialect-level cache. `os.fork()` is safe when `create_engine()` runs before fork and `engine.connect()` runs after fork; post-connect `os.fork()` with `google-cloud-bigquery-storage` (`grpcio`) remains fork-unsafe even with `engine.dispose(close=False)`.

#### 5. Dedicated `FutureWarning` Subclasses, Telemetry, and Redaction (Stages 1c–1f)

* **Public `sqlalchemy_bigquery.exceptions` module:** Exported in `sqlalchemy_bigquery.__all__` and documented under `Exceptions` in [`docs/reference.rst`](../reference.rst). Each dedicated `FutureWarning` subclass is added in the PR that first emits it (avoiding unemitted public classes) and relies on Python's standard `warnings` deduplication + `_helpers._find_caller_stacklevel()`:
  * `UserSuppliedClientFutureWarning(FutureWarning)` (Stage 1d) — emitted in `create_connect_args()` after eager validation when `"user_supplied_client"` is present in `url.query` (any value, including `"false"` or repeated keys), advising callers to remove it on `sqlalchemy-bigquery >= <Stage 1d version>` and pass `connect_args={"client": ...}` directly.
  * `UnknownQueryParameterFutureWarning(FutureWarning)` (Stage 1e) — emitted in `create_connect_args()` after eager validation when `unknown_query_keys` is non-empty, formatting only sorted, sanitized, bounded key names (never echoing `url` or query values).
  * `ClientOptionConflictFutureWarning(FutureWarning)` (Stage 1f) — emitted in `BigQueryDialect.connect()` before `super().connect()` when a caller-supplied client is combined with legacy incompatible options, naming only the sorted offending option keys and remediation.
* **Telemetry and `stacklevel` helper (Stage 1c):** `_helpers.google_client_info()` appends `sqlalchemy_bigquery/<__version__>` alongside `sqlalchemy/<sqlalchemy.__version__>` early in `1.x` so BigQuery API telemetry identifies active package versions for pre-`2.0.0` notifications. `_helpers._find_caller_stacklevel()` provides Python 3.11-compatible frame skipping across `sqlalchemy_bigquery`, `sqlalchemy` (excluding `sqlalchemy.testing` so compliance tests act as caller frames), and `alembic`.

#### 6. Parameter Compatibility Matrix with `connect_args={"client": ...}`

| Category | Parameters | Stage 1 (`1.x`) behavior with `connect_args={"client": ...}` | Stage 2 (`2.0.0`) behavior with `connect_args={"client": ...}` |
| :--- | :--- | :--- | :--- |
| **Compatible (honored)** | `project_id` (URL host), `dataset_id` (URL database — **reflection only**, not attached as `client.default_query_job_config.default_dataset`), `arraysize`, `list_tables_page_size`, `bqstorage_client`, `prefer_bqstorage_client`, `execution_options["job_config"]` | Allowed (no warning or error). Reflection falls back to `client.project` when URL host is omitted. | Allowed (no warning or error). |
| **Legacy incompatible** | Truthy `location`, truthy `credentials_path` / `credentials_info` / `credentials_base64`, explicit `__init__` `billing_project_id`, non-empty `client_options` (any non-`None` field), explicit URL `QueryJobConfig` keys (`parsed.url_job_config_keys`) | Emits `ClientOptionConflictFutureWarning` in `BigQueryDialect.connect()` before `super().connect()`, naming the offending option keys. | Raises `ValueError` in `BigQueryDialect.connect()` before `super().connect()`. |
| **New incompatible (OAuth Scopes Phase 1)** | `scopes` (`?scopes=...` or `client_options.scopes` once OAuth Scopes Phase 1 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) lands) | Raises `ValueError` immediately in `BigQueryDialect.connect()` before any `ClientOptionConflictFutureWarning` or `super().connect()`. *(Prior to OAuth Scopes Phase 1, `client_options={"scopes": ...}` is handled uniformly as a non-empty `client_options` field by Stage 1f.)* | Raises `ValueError` in `BigQueryDialect.connect()`. |
| **Falsy / empty values** | `location=""`, `credentials_path=""`, `credentials_info={}`, `credentials_base64=""`, `billing_project_id=""`, `client_options={}`, `ClientOptions()` | Treated as unset (no warning or error). | Treated as unset (no warning or error). |

* **`creator=` and `pool=` boundary:** Custom `creator=` and `pool=` bypass `BigQueryDialect.connect()`, so no dialect client is constructed and connect-time compatibility checks do not fire on those paths.

#### 7. Migration Stage 2 (`2.0.0`) Cutover Contract

* **Remove `user_supplied_client`:** Reject `"user_supplied_client"` in `parse_url()` with a `ValueError` directing callers to remove it and pass `connect_args={"client": ...}` directly, and delete all `user_supplied_client` handling from `ParsedURL` and `BigQueryDialect` (including OAuth Scopes Phase 1's `parsed.user_supplied_client` check).
* **Reject unrecognized URL query keys:** Replace `UnknownQueryParameterFutureWarning` with `ValueError` (reporting sanitized, bounded sorted key names only).
* **Promote legacy `connect_args={"client": ...}` conflicts to errors:** Replace `ClientOptionConflictFutureWarning` in `BigQueryDialect.connect()` with `ValueError` (reporting offending option names only).
* **Remove retired transition warning classes:** Remove `UserSuppliedClientFutureWarning`, `UnknownQueryParameterFutureWarning`, and `ClientOptionConflictFutureWarning` from `sqlalchemy_bigquery.exceptions` in `2.0.0` (and delete `sqlalchemy_bigquery/exceptions.py` and the `Exceptions` doc section once `DefaultScopesFutureWarning` is also retired in OAuth Scopes Phase 2), documenting the breaking removal in the `2.0.0` migration guide.

---

## Alternatives Considered

This section separates existing architecture trade-offs from alternatives evaluated while designing [Proposed Migration Roadmap](#proposed-migration-roadmap).

### Current Architecture Trade-Offs

#### Passing client options in `connect_args` instead of `BigQueryDialect.__init__`

* **Pros:** Matches SQLAlchemy's convention that complex, non-string driver options (dicts, objects, sequences) live in `connect_args` instead of `Dialect.__init__`, and works in integrations whose UI exposes only `url` and `connect_args`.
* **Cons:** [`dbapi.connect()`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) accepts only `client`, `bqstorage_client`, and `prefer_bqstorage_client` (plus `close_client` in `3.48.0`). In addition, SQLAlchemy merges `connect_args` onto `cparams` *after* `create_connect_args()` returns, overriding matching keys, so the dialect cannot detect URL-versus-`connect_args` conflicts inside `create_connect_args()`.
* **Reason for Rejection:** `BigQueryDialect.__init__` owns `client_options` (shipped in `1.19.0`) and `credentials_*` because the dialect constructs `bigquery.Client` itself, and keeping them there lets `create_connect_args()` validate both keyword arguments and URL query parameters eagerly with zero I/O.

#### Copying `google.cloud.bigquery.dbapi` into `sqlalchemy-bigquery`

* **Pros:** Lets `sqlalchemy-bigquery` evolve `dbapi.connect()` signatures and connection lifecycle without coordinating releases or minimum-version bumps of `google-cloud-bigquery`.
* **Cons:** `google.cloud.bigquery.dbapi` spans six modules (roughly 1,500 lines, plus its test suite to keep 100% branch coverage), is also imported by `bigquery-magics`, accesses internal `google-cloud-bigquery` helpers (such as `_ensure_bqstorage_client` and `_should_use_bqstorage`), and is a public General Availability module whose exception classes SQLAlchemy exposes via `exc.orig`.
* **Reason for Rejection:** Duplicating and maintaining all six modules carries higher version-skew and test-maintenance cost than adding `close_client` upstream in `google-cloud-bigquery` and overriding `BigQueryDialect.connect()`.

#### Single input channel (URL query string only, or Python keyword arguments only)

* **Pros:** Eliminates cross-channel precedence rules and conflicting-value errors.
* **Cons:** A URL-only interface cannot pass complex Python objects (`ClientOptions`, `dict`, `bigquery.Client`) and pushes secrets like `credentials_base64` into connection strings. A keyword-only interface blocks string-only integrations (such as plain `alembic.ini` or URL-only BI tool configs).
* **Reason for Rejection:** `sqlalchemy-bigquery` supports both channels for a subset of options, restricting complex objects to keyword arguments and using `_CredentialsHidingURL` where secrets can appear in the URL.

### Phased Migration Alternatives Considered

#### Keep eager client creation in `1.x` with replacement detection in `BigQueryDialect.connect()`, deferring lazy `create_engine()` to `2.0.0`

* **Pros:** Avoids any eager-to-lazy behavioral shift in `1.x` (preserving eager startup credential errors, keeping `DefaultScopesFutureWarning` at `create_engine()`, and avoiding `1.x` unit-test rewrites).
* **Cons:** Leaves `create_engine()` eagerly hitting ambient ADC and discarding a throwaway `bigquery.Client` whenever callers omit `?user_supplied_client=true`, keeps credential-free offline SQL generation ([`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459), [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)) broken until `2.0.0`, and forces OAuth Scopes Phase 1 to recommend `?user_supplied_client=true` inside `DefaultScopesFutureWarning` only to deprecate that flag immediately afterward.
* **Reason for Rejection:** Deferring client creation into `BigQueryDialect.connect()` ahead of OAuth Scopes Phase 1 solves both `connect_args={"client": ...}` conflicts and credential-free engine creation in `1.x` and lets `2.0.0` retire `user_supplied_client` alongside narrowing default scopes.

#### One lazily created shared `bigquery.Client` per `Engine` (or a dialect-level `Credentials` cache) instead of one `bigquery.Client` per pooled `dbapi.Connection`

* **Pros:** Avoids creating multiple `requests.Session` pools under `QueuePool` and avoids per-checkout credential loading and OAuth token exchanges under `NullPool` or `QueuePool` burst overflow.
* **Cons:** Overrides SQLAlchemy's user-configured pooling contract: a shared client cached on `BigQueryDialect` ignores `NullPool`, cannot be closed safely during `engine.dispose()` while another checked-out connection is running queries, prevents `pool_recycle` from reloading rotated `credentials_path` key files, and requires dialect-managed locking and PID/fork invalidation state.
* **Reason for Rejection:** Callers who want connection and token reuse should rely on SQLAlchemy's explicit pooling (`QueuePool` by default, or `StaticPool`) or pass `connect_args={"client": shared_client}`. Matching SQLAlchemy's one-driver-connection-per-pool-slot model keeps pooling predictable and avoids dialect-owned cache state.

#### Lazy client proxy in `cparams["client"]` plus lazy `@property` getters on `project_id`/`billing_project_id` in `1.x`, removed in `2.0.0`

* **Pros:** Preserves compatibility during `1.x` for callers reading attributes off `cparams["client"]` inside `DialectEvents.do_connect` or direct `dialect.create_connect_args()` calls, and for callers reading `engine.dialect.project_id` before `engine.connect()` on hostless URLs.
* **Cons:** `cparams` is an internal dialect-to-DBAPI handoff rather than a public API, and `dialect.project_id` is undocumented in [`README.rst`](../../README.rst) and [`docs/reference.rst`](../reference.rst). A proxy introduces Python transparency quirks (dunder methods such as `with client:` bypass `__getattr__`, `type()` reveals the proxy, and `do_connect` listeners returning connections directly leave `conn.connection._client` wrapped), adds re-entrancy and 100%-branch-coverage overhead for a transitional shim, and still does not preserve eager startup auth errors.
* **Reason for Rejection:** Treating `cparams` as opaque and falling back to `client.project` inside reflection and `create_job_config()` eliminates the proxy and lazy properties.

#### Dialect-side ownership tracking in `BigQueryDialect.do_close()` (module-level `WeakKeyDictionary` or per-connection attribute fallback) instead of raising `google-cloud-bigquery>=3.48.0` in `1.x`

* **Pros:** Avoids raising `google-cloud-bigquery>=3.48.0` in `1.x` for users pinned to older `google-cloud-bigquery` `3.20.1`–`3.47.x` and avoids waiting for `google-cloud-bigquery 3.48.0` to publish before merging Stage 1d.
* **Cons:** Requires implementing, testing (at 100% branch coverage), and later deleting a `BigQueryDialect.do_close()` override (and a global `WeakKeyDictionary` + `_BY_ID` + lock + `os.register_at_fork` registry would add ABA `id()`-reuse and fork hazards). Even a simpler per-connection attribute fallback leaves `Connection.detach()` leaking clients and leaves `< 3.48.0` `bigquery.Client.close()` eagerly constructing `_http` on unused clients.
* **Reason for Rejection:** Raising the `google-cloud-bigquery` minor floor to `>=3.48.0,<4.0.0` in `1.x` is allowed without a major release, fixes `Connection.detach()` and unused-client `Client.close()` at the root component, and eliminates `BigQueryDialect.do_close()` completely.

#### Single shared `BigQueryFutureWarning` class instead of per-change `FutureWarning` subclasses

* **Pros:** Smaller public surface in `sqlalchemy_bigquery.exceptions` and avoids retiring multiple warning classes in `2.0.0`.
* **Cons:** Callers running under `-W error` cannot selectively acknowledge and filter one transition (for example, ignoring `UnknownQueryParameterFutureWarning` from a BI tool's extra query parameters) without also silencing `UserSuppliedClientFutureWarning` or `ClientOptionConflictFutureWarning`.
* **Reason for Rejection:** Per-change `FutureWarning` subclasses let callers acknowledge each migration item explicitly by category; adding each class only in the PR that emits it prevents dead APIs, and removing retired transition classes cleanly in `2.0.0` avoids permanent stub debt.

#### Eager detection inside `create_engine()` via `connect_args=None` on `BigQueryDialect.__init__` or `engine.pool._creator` closure inspection in `engine_created()`

* **Pros:** Detects `connect_args={"client": ...}` conflicts eagerly during `create_engine()` rather than lazily on first `engine.connect()`.
* **Cons:** Accepting `connect_args=None` on `BigQueryDialect.__init__` hijacks a built-in SQLAlchemy `create_engine()` keyword by relying on SQLAlchemy's internal keyword-popping order (altering `CreateEnginePlugin.handle_dialect_kwargs` and `create_mock_engine()`). Inspecting `engine.pool._creator` closures inside `engine_created()` couples directly to private SQLAlchemy internals, breaks on custom `creator=`/`pool=`, and still runs after eager client creation.
* **Reason for Rejection:** Both approaches depend on undocumented SQLAlchemy internals; overriding the public `BigQueryDialect.connect()` hook stays strictly within SQLAlchemy's supported dialect interface across 1.4 and 2.x.

#### Separate companion design document (`docs/designs/lazy-client-lifecycle.md`)

* **Pros:** Keeps `engine-and-connection-lifecycle.md` shorter and limited strictly to current runtime behavior, matching the pattern used by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* **Cons:** Splits the current engine/connection lifecycle map and the target SQLAlchemy-aligned lifecycle across two documents that touch the same methods, hooks, and tables.
* **Reason for Rejection:** Separating [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) and [Proposed Migration Roadmap](#proposed-migration-roadmap) into distinct top-level H2 sections inside one document gives contributors a single map from today's eager lifecycle to the target lazy lifecycle, while preserving drift-check boundaries via explicit banners and current-only tracked symbols.

---

## Non-Functional Requirements

* **SQLAlchemy Conventions & Backward Compatibility:** Follow SQLAlchemy conventions (`create_engine()`, URL syntax, `connect_args`, `Pool`, and `Dialect` lifecycle contracts) across `sqlalchemy>=1.4.41,<3.0.0` (until EOL SQLAlchemy 1.4 is dropped in internal tracking ID `b/598317359`). Ship deprecation notices using filterable `FutureWarning` subclasses in `1.x` before removing `user_supplied_client` or promoting legacy warnings to `ValueError` in `2.0.0`.
* **Security & Privacy:** Never embed real credentials or base64-encoded service account keys in this document or linked examples. Because `create_connect_args()` runs before `engine_created()` wraps `engine.url` in `_CredentialsHidingURL`, all new warnings and `ValueError` messages in `parse_url()`, `create_connect_args()`, and `BigQueryDialect.connect()` must report option/parameter key names only—never `url`, query values, credential paths/payloads, or raw unbounded malformed keys (keys are stripped at `=`, escaped via `repr()`, and capped in length and count). Never mutate caller `dict`, `MappingProxyType`, `ClientOptions`, or `list` inputs.
* **Performance & Resource Management:** `create_connect_args()` performs zero filesystem or network I/O. Dialect-owned `bigquery.Client` instances are closed deterministically by `google-cloud-bigquery >= 3.48.0`'s `dbapi.Connection.close()` on pool teardown (and on `Connection.detach()`) and by `BigQueryDialect.connect()` rollback on connect-time errors; shared `QueryJobConfig` instances are cloned before mutation so concurrent `QueuePool` checkouts are thread-safe.
* **Rollout & Rollback:** Split Migration Stage 1 into small, independently revertible PRs (`1a`–`1f`) ahead of OAuth Scopes Phase 1, introduce each public warning class only when emitted, and document minimum version pins for callers who remove `?user_supplied_client=true`.
* **Quality Gates:** Every PR must maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc), pass linting and RST/Sphinx/DocFX doc checks, and keep [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) byte-identical regular files (exact commands in [Verification Plan](#verification-plan)).

---

## Risks & Limits

* **OAuth2 / STS / IAM token-exchange latency and quota amplification under `NullPool` and `QueuePool` overflow:** Because each newly opened `dbapi.Connection` creates a fresh `bigquery.Client` with uncached `Credentials`, every `NullPool` checkout and `QueuePool` overflow connection performs a cold credential load, TLS handshake, and OAuth2 / STS / IAM `generateAccessToken` exchange (~50–200 ms latency plus token-endpoint quota). Existing `1.x` applications using `NullPool` because `bigquery.Client` was previously shared face latency spikes and potential token rate limits on upgrade. Mitigate with prominent `1.x` release notes and pooling guidance recommending `QueuePool(pool_size=N, max_overflow=0)`, `StaticPool`, or `connect_args={"client": shared_client}` for high-QPS / short-lived connection workloads.
* **1.x behavioral shifts from lazy per-connection creation:** Shifting client construction to `BigQueryDialect.connect()` moves credential/auth errors to first `engine.connect()`, stops populating `engine.dialect.project_id` on hostless URLs before connect, leaves `cparams` empty for `DialectEvents.do_connect` listeners expecting `cparams["client"]`, and breaks callers who delete temporary `credentials_path` files immediately after `create_engine()`. Mitigate with release notes, startup-probe guidance (`with engine.connect(): pass`), and migration notes for temporary key files (switch to `credentials_info=` / `credentials_base64=` or retain the temp file for the engine's lifetime).
* **Strict `-W error` breakage on Stage 1d/1e/1f warnings:** Existing `1.x` callers running under `-W error` who currently follow `README.rst` (`?user_supplied_client=true`), whose BI tools append custom query parameters (such as `?application_name=...`), or who pass legacy client options alongside `connect_args={"client": ...}` will see exceptions on upgrade until they remove the parameter or filter the specific `FutureWarning` subclass. Mitigate with dedicated filterable warning classes, actionable warning messages, and release notes.
* **CUJ 1 reflection-vs-execution `default_dataset` mismatch:** With `create_engine("bigquery://my-project/my_dataset", connect_args={"client": my_client})`, reflection succeeds using URL `my_dataset` (`Table("t", ..., autoload_with=engine)`), but executing `select(table)` fails with BigQuery `400 Table name "t" missing dataset` unless `my_client.default_query_job_config.default_dataset` is also configured. Mitigate by stating this explicitly in `README.rst` under `Supplying Your Own BigQuery Client`.
* **Multi-version span (`<=1.19.0` to `2.0.0`) and downgrade hazard:** Callers who drop `?user_supplied_client=true` after Stage 1d break if downgraded to `<=1.19.0` in environments without ambient ADC; libraries spanning both `<=1.19.0` and `2.0.0` without ADC cannot use a single static URL. Mitigate by documenting minimum version pins (`sqlalchemy-bigquery >= <Stage 1d version>`) in warnings, `README.rst`, and release notes.
* **`google-cloud-bigquery>=3.48.0` lower-bound increase in Stage 1d:** Raising `google-cloud-bigquery` from `>=3.20.1` to `>=3.48.0` in `1.x` (and raising transitive `google-api-core` to `>=2.28.0` if OAuth Scopes Phase 0a's `>=2.46.0` has not merged first) requires applications pinned to older `google-cloud-bigquery` (such as some Airflow or dbt stacks) to upgrade `google-cloud-bigquery` before adopting Stage 1d, and requires `google-cloud-bigquery 3.48.0` to be published to PyPI before Stage 1d CI can resolve `testing/constraints-3.11.txt`. Mitigate by publishing `3.48.0` first and noting the bumped floor in Stage 1d release notes.
* **Custom `module=` without `close_client`:** Callers supplying a custom DB-API `module=` whose `connect()` does not accept `close_client` will connect without `close_client=True` and remain responsible for closing any `bigquery.Client` passed to their custom connection.
* **Documentation drift and unowned sibling packages:** Automated drift checks are out of scope, and `google-cloud-core` is owned by `@googleapis/cloud-sdk-python-team` rather than `@googleapis/bigquery-team` in [`CODEOWNERS`](../../../../.github/CODEOWNERS). Mitigate with periodic and PR-triggered reviews against [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance).
* **`creator=`/`pool=` and post-connect `os.fork()` limits:** Custom `creator=`/`pool=` bypass `BigQueryDialect.connect()` conflict checks, and post-connect `os.fork()` with `bqstorage` (`grpcio`) remains fork-unsafe. Document both boundaries explicitly in `README.rst`.

---

## Additional Resources

* SQLAlchemy 2.1 docs: [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) (also [2.0 Engine Configuration](https://docs.sqlalchemy.org/en/20/core/engines.html) and [1.4 Engine Configuration](https://docs.sqlalchemy.org/en/14/core/engines.html))
* Companion design: [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Offline SQL generation / credential-free `create_engine()` motivation: [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)
* Package end-user documentation: [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/reference.rst`](../reference.rst), and [`docs/alembic.rst`](../alembic.rst)
* Packaging and dependency metadata: [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt)
* BigQuery DB-API and Client implementation (sibling package): [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) and [`client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py)

---

## Future Improvements

> **Proposed — not implemented yet.** Out-of-scope follow-ups outside the active Lazy Lifecycle and OAuth Scopes designs. Move an item to a dedicated design document or GitHub issue when active, and delete its row in the PR that ships it.

### Short-Term Additive Improvements & Parameter Design Goals

| Item | Impacted file / symbol | Notes |
| :--- | :--- | :--- |
| Fail fast on conflicting multi-channel values for **new** parameters | `parse_url`, `BigQueryDialect.create_connect_args`, `BigQueryDialect.connect` | General direction: when a new parameter is accepted across more than one of URL, keyword arguments, and `client_options`, raise `ValueError` on conflict; when incompatible with `connect_args={"client": ...}`, raise `ValueError` in `BigQueryDialect.connect()`. |
| Reject repeated URL query keys with `ValueError` | `parse_url` | Replace accidental `AttributeError`/`TypeError` on `tuple` values across all query parameters with a clear `ValueError` (already planned for `scopes` in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)). |
| Audit unscoped `google.auth.default()` fallback | `BigQueryDialect.create_job_config` | Check whether the `google.auth.default()` fallback when `project_id` is falsy is reachable and document its discarded credentials (noted in OAuth Scopes Phase 1 of [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)). |
| Document missing connection parameters in `README.rst` | [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst) | Add `billing_project_id`, `client_options`, `credentials_base64` keyword argument, and `connect_args` (`bqstorage_client`, `prefer_bqstorage_client`). |
| Optional `DEBUG` lifecycle logging | `BigQueryDialect.connect` | Emit non-secret `logging.DEBUG` records on dialect client creation to correlate with SQLAlchemy's `echo_pool="debug"`. |
| Minor repo housekeeping | `_helpers.create_bigquery_client`, [`docs/conf.py`](../conf.py), [`tests/conftest.py`](../../tests/conftest.py) | Fix `user_agent` annotation (`Optional[ClientInfo]` → `Optional[str]`); update legacy `github_repo` (`python-bigquery-sqlalchemy` → `googleapis/google-cloud-python`) in `docs/conf.py`; verify with `nox -s compliance` and remove redundant test-only `bigquery.bigquery` registration in `tests/conftest.py`. |

### Longer-Term Cleanup & Potentially Applicable Unsupported Features

| Item | Impacted area | Notes |
| :--- | :--- | :--- |
| Migrate **existing** parameters to fail-fast cross-channel checks | `create_connect_args`, `_should_use_credentials_from_url` | General direction only; requires a phased rollout, customer notifications, and a separate design (notably `credentials_*`, where [`googleapis/google-cloud-python#19561`](https://github.com/googleapis/google-cloud-python/pull/19561) tests keyword arguments overriding URL credentials, and `arraysize`/`location`/`list_tables_page_size`, where URL currently wins). |
| Replace `or` with `is not None` for numeric/string URL overrides | `create_connect_args` | Prevents `?arraysize=0` or `?location=` from silently falling back; breaking for callers relying on empty-string fallback. |
| Support additional JSON credential types and `Credentials` objects | `_helpers.create_bigquery_client` | Needs a separate design and security review because external-account JSON can reference arbitrary URLs or local files. |
| Fail fast on unsupported URL slots (`username`, `password`, `port`) | `parse_url` | Warn first and consider raising `ValueError` in a future major release (breaking for generic URL builders or placeholder credentials; [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) uses `user:pa55word@` to test masking). |
| `create_pool_from_url()` URL redaction & `engine_from_config()` scalar coercion | `BigQueryDialect`, `_CredentialsHidingURL` | Audit `engine_config_types` for `.ini` scalar values (`arraysize`, `list_tables_page_size`) and confirm `create_pool_from_url()` URL-redaction expectations. |
| Drop EOL SQLAlchemy 1.4 support | `BigQueryDialect.dbapi()`, [`setup.py`](../../setup.py) | Remove `BigQueryDialect.dbapi()` and SQLAlchemy 1.4 compatibility branches once `setup.py` raises its lower bound to `sqlalchemy>=2.0` (internal tracking ID `b/598317359`). |
| Async engine support (`create_async_engine()`) | `BigQueryDialect`, DB-API | Re-evaluate only if an async BigQuery DB-API exists. |

---

## Appendix: Tracked Source Files & Maintenance

Run maintenance reviews periodically and on PRs touching any file below, the `sqlalchemy` version range in [`setup.py`](../../setup.py), or SQLAlchemy minor/major bumps. Only currently implemented symbols belong in this table; add new symbols (`ParsedURL`, `_InitConfig`, `_ConnectConfig`, `sqlalchemy_bigquery/exceptions.py`, `_find_caller_stacklevel`) in the PRs that implement them. Sibling packages (`google-cloud-bigquery`, `google-cloud-core`) are excluded from this table to keep checks focused on modules owned here.

| File (relative to this document) | Tracked symbols (currently implemented) |
| :--- | :--- |
| [`../../setup.py`](../../setup.py) | `entry_points`, `install_requires`, `obsoletes` |
| [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) | `__all__`, optional `geography` import, `pybigquery` warning |
| [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | `BigQueryExecutionContext.create_cursor`, `_CredentialsHidingURL`, `BigQueryDialect.__init__`, `supports_statement_cache`, `dbapi`, `import_dbapi`, `create_job_config`, `do_execute`, `_should_use_credentials_from_url`, `create_connect_args`, `connect`, `engine_created`, `do_rollback`, `dialect`, `SqlalchemyBigqueryImpl` |
| [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) | `parse_boolean`, `parse_url` |
| [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | `USER_AGENT_TEMPLATE`, `SCOPES`, `google_client_info`, `_normalize_client_options`, `create_bigquery_client` |

---

## Detailed Implementation Plan

> **Proposed — not implemented yet.** This section describes planned changes, not current behavior. Relative paths resolve from `docs/designs/engine-and-connection-lifecycle.md`; files not yet created are rendered in inline code.
> **PR Dependency DAG:** Upstream `google-cloud-bigquery 3.48.0` (published to PyPI), OAuth Scopes Phase 0a, Stage 1a, Stage 1b, and Stage 1c are independent of each other; `Upstream 3.48.0 + 1a + 1b + 1c -> 1d -> 1e, 1f -> OAuth Scopes Phase 1 -> Stage 2 (2.0.0)`.

### Target Files to Create/Modify

#### Upstream PR (`google-cloud-bigquery` `3.48.0`) — DB-API Client Ownership & Lazy `Client.close()` Guard

##### 1. [`packages/google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) (Modify)

* **Type / Scope:** Upstream DB-API `Connection` and `connect()` client ownership and teardown safety.
* **Proposed Changes:**
  * Update `Connection.__init__(self, client=None, bqstorage_client=None, prefer_bqstorage_client=True, *, close_client: Optional[bool] = None)` and `connect(client=None, bqstorage_client=None, prefer_bqstorage_client=True, *, close_client: Optional[bool] = None)`:
    * If `client is None and close_client is False`, raise `ValueError("close_client cannot be False when client is None.")`.
    * Set `self._owns_client = (client is None) if close_client is None else bool(close_client)`.
    * Forward `close_client=close_client` from `connect()` to `Connection(...)`.
  * In `Connection.close()`, wrap REST `self._client.close()` and owned `BigQueryReadClient` transport/gRPC teardown in `try: ... finally:` so an exception closing `self._client` never skips closing an owned `BigQueryReadClient` channel.

##### 2. [`packages/google-cloud-bigquery/google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) (Modify)

* **Type / Scope:** Upstream `bigquery.Client.close()` lazy-HTTP guard.
* **Proposed Changes:**
  * In `Client.close()`, guard lines accessing `self._http` with `if self._http_internal is not None:` (`self._http_internal._auth_request.session.close()` and `self._http_internal.close()`), matching `google-cloud-core`'s `Client.close()` so closing an unused `bigquery.Client` does not lazily construct `AuthorizedSession`, run `_validate_universe_domain()`, or invoke `client_cert_source`. Keep `_shared_bqstorage_client` teardown unchanged.

##### 3. [`packages/google-cloud-bigquery/tests/unit/test_dbapi_connection.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py) & [`packages/google-cloud-bigquery/tests/unit/test_client.py`](../../../google-cloud-bigquery/tests/unit/test_client.py) (Modify)

* **Type / Scope:** Upstream unit tests.
* **Proposed Changes:**
  * In `test_dbapi_connection.py`, verify `connect(client=c, close_client=True)` closes `c` on `connection.close()`, `connect(client=c, close_client=False)` and default `connect(client=c)` leave `c` open, `connect(client=None, close_client=False)` raises `ValueError`, `connect(client=None, close_client=True)` closes the created client, and an exception in `client.close()` still closes an owned `bqstorage_client` transport and gRPC channel.
  * In `test_client.py`, verify `Client.close()` on a freshly constructed client with `_http_internal is None` does not instantiate `_http` or invoke `client_cert_source` and still closes any `_shared_bqstorage_client`.

---

#### Migration Stage 1a PR — Frozen `ParsedURL` Dataclass & Pure `parse_url()` Key Popping

##### 4. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Internal URL parser (`ParsedURL` and `parse_url()`), pulled here from [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* **Proposed Changes:**
  * Add a module docstring stating that `parse_url` is not part of the public API and that only symbols listed in `sqlalchemy_bigquery.__all__` and the `__all__` of public submodules (such as `sqlalchemy_bigquery.geography` and `sqlalchemy_bigquery.exceptions`) are public.
  * Keep `parse_url.py` strictly pure (zero internal `sqlalchemy_bigquery` imports and zero warning emissions).
  * Import `from dataclasses import dataclass` and define frozen `ParsedURL` with defaults on every field so `ParsedURL()` constructs empty defaults:
    ```python
    @dataclass(frozen=True)
    class ParsedURL:
        project_id: str | None = None
        location: str | None = None
        dataset_id: str | None = None
        arraysize: int | None = None
        credentials_path: str | None = None
        credentials_base64: str | None = None
        job_config: QueryJobConfig | None = None
        list_tables_page_size: int | None = None
        user_supplied_client: bool = False
        user_supplied_client_present: bool = False
        url_job_config_keys: tuple[str, ...] = ()
        unknown_query_keys: tuple[str, ...] = ()
    ```
  * When `"user_supplied_client"` is in `query`: set `user_supplied_client_present = True`, pop `raw_usc = query.pop("user_supplied_client")`, and compute `user_supplied_client = isinstance(raw_usc, str) and raw_usc.lower() == "true"` (avoiding `AttributeError` on repeated-key `tuple` values).
  * Convert all 11 supported `QueryJobConfig` branches from `query[key]` reads to `raw_val = query.pop(key)` bound **before** `try:` (preventing `KeyError` in the six `except` blocks—`dry_run`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`—that format invalid values), appending each popped key name to `job_config_keys: list[str]`.
  * Compute `url_job_config_keys = tuple(sorted(job_config_keys))` and `unknown_query_keys = tuple(sorted(query))`.
  * Return `job_config = job_config if (url_job_config_keys or dataset_id) else None`, eliminating empty `QueryJobConfig()` allocation for unknown-key-only URLs without `dataset_id` while preserving `dataset_id`-only `QueryJobConfig()` compatibility.
  * Replace all three tuple `return` statements with `ParsedURL(...)` (preserving `# noqa: C901`).

##### 5. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Update `parse_url()` call site in `BigQueryDialect.create_connect_args()`.
* **Proposed Changes:** Replace 9-tuple unpacking with `parsed = parse_url(url)` and read named attributes (`parsed.project_id`, `parsed.location`, `parsed.dataset_id`, `parsed.arraysize`, `parsed.credentials_path`, `parsed.credentials_base64`, `parsed.job_config`, `parsed.list_tables_page_size`, `parsed.user_supplied_client`). No behavior change.

##### 6. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (Modify)

* **Type / Scope:** Unit tests for `ParsedURL` and key popping.
* **Proposed Changes:**
  * Update `test_basic`, `test_all_values`, `test_empty_url`, `test_empty_with_non_config`, and `test_only_dataset` to assert named `ParsedURL` attributes.
  * Verify `ParsedURL()` empty defaults, immutability (`FrozenInstanceError`), and `TypeError` on positional unpacking.
  * Verify `url_job_config_keys`, `unknown_query_keys`, `user_supplied_client_present` (for `=true`, `=false`, and repeated-key tuples), `job_config is None` for unknown-key-only URLs without `dataset_id`, `isinstance(job_config, QueryJobConfig)` for `dataset_id`-only URLs (`bigquery://proj/ds`), and that all six invalid-value `except` handlers still raise `ValueError` (not `KeyError`) after popping.

##### 7. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc update.
* **Proposed Changes:** Update `Phase 2 — Step 4` and `Tracked Source Files & Maintenance` (`parse_url.py`) for `ParsedURL` and key popping.

---

#### Migration Stage 1b PR — Reflection Checkout Fix, Decoupled Project Fallback, and Thread-Safe `create_job_config()`

##### 8. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Frozen `_InitConfig`, reflection checkout closing, hostless project fallback, and thread-safe `create_job_config()`.
* **Proposed Changes:**
  * Add `import contextlib`, `import copy`, and `from dataclasses import dataclass` (ordered per `ruff check --select I`).
  * Define frozen internal `_InitConfig` storing the eight constructor keyword arguments (`arraysize`, `credentials_path`, `billing_project_id`, `location`, `credentials_info`, `credentials_base64`, `list_tables_page_size`, `client_options`) and assign `self._init_config = _InitConfig(...)` in `BigQueryDialect.__init__` alongside existing public attributes.
  * Add a small helper method `_reflection_connection(self, connection)` returning `connection.connect() if isinstance(connection, Engine) else contextlib.nullcontext(connection)`, and wrap the **four** methods that inspect `isinstance(connection, Engine)` (`_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`) in `with self._reflection_connection(connection) as conn:`. (`get_view_definition()`, `has_table()`, `get_columns()`, and `get_table_comment()` delegate to `_get_table()` and must not add redundant `Engine` checks.)
  * Update `_get_table_or_view_names()` and `get_schema_names()` to pass `self.project_id or client.project` (`_get_table()` already does this).
  * Update `create_job_config(self, provided_config: Optional[QueryJobConfig], client_project: Optional[str] = None)`:
    ```python
    provided_copy = (
        copy.deepcopy(provided_config) if provided_config is not None else None
    )
    billing_project = self._init_config.billing_project_id or self.billing_project_id
    needs_dataset_project = bool(
        self.project_id and billing_project and self.project_id != billing_project
    )
    if self.dataset_id is None and not needs_dataset_project:
        return provided_copy
    job_config = provided_copy or QueryJobConfig()
    if needs_dataset_project:
        job_config.connection_properties = [
            ConnectionProperty(key="dataset_project_id", value=self.project_id)
        ]
    if self.dataset_id:
        dataset_project = self.project_id or client_project or billing_project
        if not dataset_project:
            _, dataset_project = auth.default()
        job_config.default_dataset = f"{dataset_project}.{self.dataset_id}"
    return job_config
    ```
  * In `create_connect_args()`, remove eager `self.project_id = self.project_id or client.project` and `self.billing_project_id = self.billing_project_id or client.project` backfill, and pass `client_project=client.project` into `self.create_job_config(provided_job_config, client_project=client.project)`.

##### 9. [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Unit-test DB-API and client test doubles.
* **Proposed Changes:**
  * Update `FauxClient.list_datasets(self, project=None)` to fall back to `self.project` when `project is None` (matching real `bigquery.Client.list_datasets`).
  * Add `self.closed = False` and `self.close_count = 0` plus `.close()` (setting `self.closed = True` and incrementing `self.close_count += 1`) on both `fauxdbi.FauxClient` and `fauxdbi.Connection`. **Do not** call `self.connection.close()` inside `fauxdbi.Connection.close()`—`tests/unit/conftest.py`'s `faux_conn` fixture shares one in-memory `sqlite3.Connection` across every `fauxdbi.Connection` in a test.
  * Add keyword-only `close_client: Optional[bool] = None` support on `fauxdbi.connect()` and `fauxdbi.Connection.__init__()` mirroring upstream `google-cloud-bigquery 3.48.0` (closing `self._client` in `fauxdbi.Connection.close()` when `_owns_client` is `True`).

##### 10. [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) & [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Unit tests for reflection checkouts, project fallback, and `create_job_config()`.
* **Proposed Changes:**
  * Verify both `Engine`-input and `Connection`-input calls across all four reflection checkout methods (`_get_table`, `get_schema_names`, `get_table_names`, `get_view_names`) plus `get_view_definition()` close checked-out connections and fall back to `client.project` when `self.project_id is None` (while honoring `self.project_id` when `self.project_id != billing_project_id`).
  * Verify `create_job_config()` deep-copies `provided_config` on both early-return and mutation paths, emits no `ConnectionProperty("dataset_project_id", None)` on hostless 1-argument or 2-argument calls (with or without explicit `billing_project_id`), uses `billing_project` before `auth.default()` on `bigquery:///ds` with `billing_project_id`, and preserves `test_create_job_config_falls_back_to_auth_default_when_project_unset`.
  * Update any existing eager-backfill assertion in `test_engine.py` where hostless `engine.dialect.project_id` is now `None`.

##### 11. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc update.
* **Proposed Changes:** Move Stage 1b behavior into [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) (removing the unclosed-reflection-connection and `create_job_config()` in-place mutation quirks) and add `_InitConfig` to [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance).

---

#### Migration Stage 1c PR — User-Agent Telemetry & `_find_caller_stacklevel()` Helper

*(Independent of Stages 1a and 1b; can merge first so BigQuery API telemetry identifies active `sqlalchemy-bigquery` versions ahead of the `2.0.0` release. Introduces zero dead public warning classes.)*

##### 12. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** User-agent telemetry and shared Python 3.11-compatible warning `stacklevel` helper.
* **Proposed Changes:**
  * Import `inspect` and `from .version import __version__` (importing from `.version` avoids circular imports through `__init__.py`).
  * Update `USER_AGENT_TEMPLATE = "sqlalchemy/{} sqlalchemy_bigquery/{}"` and format `USER_AGENT_TEMPLATE.format(sqlalchemy.__version__, __version__)` inside `google_client_info()` when `user_agent is None` (preserving explicit non-`None` `user_agent` arguments and `startswith("sqlalchemy/...")` compatibility).
  * Add `_find_caller_stacklevel() -> int` matching [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md):
    ```python
    _INTERNAL_WARNING_MODULES = ("sqlalchemy_bigquery", "sqlalchemy", "alembic")
    _INTERNAL_WARNING_PREFIXES = ("sqlalchemy_bigquery.", "sqlalchemy.", "alembic.")

    def _find_caller_stacklevel() -> int:
        frame = inspect.currentframe()
        level = 0
        try:
            while frame is not None:
                name = frame.f_globals.get("__name__") or ""
                is_internal = (
                    name in _INTERNAL_WARNING_MODULES
                    or name.startswith(_INTERNAL_WARNING_PREFIXES)
                ) and name != "sqlalchemy.testing" and not name.startswith(
                    "sqlalchemy.testing."
                )
                if not is_internal:
                    return level
                frame = frame.f_back
                level += 1
        finally:
            del frame
        return 1
    ```

##### 13. [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Unit tests for `google_client_info()` and `_find_caller_stacklevel()`.
* **Proposed Changes:**
  * Update `google_client_info()` assertions to verify `f"sqlalchemy/{sqlalchemy.__version__} sqlalchemy_bigquery/{__version__}"` and verify explicit `user_agent` overrides remain unchanged.
  * Verify `_find_caller_stacklevel()` points to the external caller frame (including from a simulated `sqlalchemy.testing` frame) and patch `_helpers.inspect.currentframe` to return `None` to cover the loop-exit `return 1` branch under 100% branch coverage.

##### 14. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc update.
* **Proposed Changes:** Update `Known Quirks, Silent Drops, and Telemetry` (package version now included in user agent) and add `_find_caller_stacklevel` to [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance).

---

#### Migration Stage 1d PR — Lazy `BigQueryDialect.connect()`, `google-cloud-bigquery>=3.48.0`, `sqlalchemy_bigquery.exceptions`, and `UserSuppliedClientFutureWarning`

*(Requires Upstream `google-cloud-bigquery 3.48.0` published to PyPI plus Stages 1a, 1b, and 1c.)*

##### 15. [`setup.py`](../../setup.py) & [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) (Modify)

* **Type / Scope:** Raise `google-cloud-bigquery` minimum dependency floor to `3.48.0`.
* **Proposed Changes:**
  * In `setup.py`, raise `google-cloud-bigquery` in `install_requires` from `>=3.20.1,<4.0.0` to `>=3.48.0,<4.0.0`. If OAuth Scopes Phase 0a (`google-api-core>=2.46.0`) has not merged yet, also raise `google-api-core` from `>=2.25.0,<3.0.0` to `>=2.28.0,<3.0.0` to satisfy `google-cloud-bigquery 3.48.0`'s transitive floor.
  * In `testing/constraints-3.11.txt`, update `google-cloud-bigquery==3.20.1` to `google-cloud-bigquery==3.48.0` (and raise `google-api-core==2.25.0` to `==2.28.0` if Phase 0a has not raised it to `==2.46.0`), verifying clean resolution in `unit-3.11`.

##### 16. `sqlalchemy_bigquery/exceptions.py` (Create)

* **Type / Scope:** New public module (packaged automatically by `setuptools.find_namespace_packages()`).
* **Proposed Changes:** Add MIT license header (matching `_helpers.py`), one-line module docstring, `__all__ = ["UserSuppliedClientFutureWarning"]`, and:
  ```python
  class UserSuppliedClientFutureWarning(FutureWarning):
      """Emitted when the deprecated ``user_supplied_client`` URL query parameter is used.

      Passing ``connect_args={"client": my_client}`` no longer requires
      ``?user_supplied_client=true``. Remove ``user_supplied_client`` from the
      connection URL before upgrading to ``sqlalchemy-bigquery`` 2.0.0.
      """
  ```

##### 17. [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) & [`docs/reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Package root exports and Sphinx/`docfx` API reference.
* **Proposed Changes:**
  * In `sqlalchemy_bigquery/__init__.py`, import `exceptions` (ordered per `ruff check --select I`) and add `"exceptions"` to `__all__`.
  * In `docs/reference.rst`, add an `Exceptions` subsection (`~~~~~~~~~~`, matching `Geography`) with `.. automodule:: sqlalchemy_bigquery.exceptions` and `:members:`.

##### 18. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Frozen `_ConnectConfig`, zero-I/O `create_connect_args()`, lazy `connect()` delegating ownership via `close_client=True`, and `UserSuppliedClientFutureWarning`. *(No `BigQueryDialect.do_close()` override required.)*
* **Proposed Changes:**
  * Import `inspect`, `warnings`, `Mapping` (from `collections.abc`), and `UserSuppliedClientFutureWarning` (from `.exceptions`).
  * Define constant `_USER_SUPPLIED_CLIENT_WARNING_MESSAGE` (pinning the concrete release version—the next minor above [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py), currently `1.19.0`, so `1.20.0`; do not merge a placeholder):
    ```python
    _USER_SUPPLIED_CLIENT_WARNING_MESSAGE = (
        "The 'user_supplied_client' URL query parameter is deprecated and will "
        "be removed in sqlalchemy-bigquery 2.0.0. On sqlalchemy-bigquery >= 1.20.0, "
        "remove 'user_supplied_client' from the URL and pass "
        "connect_args={'client': ...} directly. To suppress this warning: "
        "import warnings; from sqlalchemy_bigquery.exceptions import "
        "UserSuppliedClientFutureWarning; warnings.filterwarnings('ignore', "
        "category=UserSuppliedClientFutureWarning)"
    )
    ```
  * Define frozen internal `_ConnectConfig` dataclass:
    ```python
    @dataclass(frozen=True)
    class _ConnectConfig:
        parsed_url: ParsedURL
        credentials_path: str | None
        credentials_info: dict[str, Any] | None
        credentials_base64: str | None
        billing_project_id: str | None
        location: str | None
        client_options: Any
        job_config: QueryJobConfig | None
        user_supplied_client: bool
    ```
  * In `BigQueryDialect.__init__`, initialize `self._connect_config` from `self._init_config` (with `parsed_url=ParsedURL()`, `credentials_info=dict(credentials_info) if isinstance(credentials_info, Mapping) else credentials_info`, `client_options=client_options`, `job_config=None`, `user_supplied_client=False`) so direct `BigQueryDialect(...).connect()` preserves constructor arguments without `AttributeError`.
  * Update `_should_use_credentials_from_url()` to read immutable `self._init_config.credentials_path`, `self._init_config.credentials_info`, and `self._init_config.credentials_base64`.
  * Add helper `_dbapi_supports_close_client(self) -> bool`: obtain active DB-API module via `getattr(self, "loaded_dbapi", None) or getattr(self, "dbapi", None)` (or `dbapi` fallback) and inspect `inspect.signature(dbapi_mod.connect).parameters` for `"close_client"` or `inspect.Parameter.VAR_KEYWORD` (always `True` on `google-cloud-bigquery >= 3.48.0`; avoids `TypeError` on custom `module=` doubles that omit `close_client`).
  * Refactor `BigQueryDialect.create_connect_args(self, url)` to perform zero I/O:
    ```text
    1. parsed = parse_url(url)
    2. normalized_co = _helpers._normalize_client_options(self._init_config.client_options)
       (or google.api_core.client_options.normalize_client_options once OAuth Scopes Phase 0a is merged;
       if Stage 1d merges before Phase 0a, Phase 0a updates this call site alongside _helpers.py)
    3. creds_info_copy = (
           dict(self._init_config.credentials_info)
           if isinstance(self._init_config.credentials_info, Mapping)
           else self._init_config.credentials_info
       )
    4. Compute merged local values from self._init_config + parsed (zero carryover from prior URLs;
       billing_project_id = self._init_config.billing_project_id or parsed.project_id;
       do not mutate self.client_options or caller dicts).
    5. Build new_config = _ConnectConfig(...).
    6. If parsed.user_supplied_client_present:
           warnings.warn(
               _USER_SUPPLIED_CLIENT_WARNING_MESSAGE,
               UserSuppliedClientFutureWarning,
               stacklevel=_helpers._find_caller_stacklevel(),
           )
    7. Assign self._connect_config = new_config and update public dialect attributes
       (self.project_id, self.dataset_id, self.arraysize, self.list_tables_page_size,
       self.location, self.credentials_path, self.credentials_base64,
       self.billing_project_id = new_config.billing_project_id,
       self._user_supplied_client = parsed.user_supplied_client) only after all validation succeeds.
    8. return ([], {})
    ```
  * Update `BigQueryDialect.connect(self, *cargs: Any, **cparams: Any) -> Any`:
    ```text
    1. caller_supplied = (len(cargs) >= 1 and cargs[0] is not None) or (
           cparams.get("client") is not None
       )
    2. If caller_supplied:
           return super().connect(*cargs, **cparams)
    3. If self._connect_config.user_supplied_client:
           raise ValueError(
               "user_supplied_client=True requires passing a BigQuery client "
               "via connect_args={'client': ...}."
           )
    4. cfg = self._connect_config
       client = _helpers.create_bigquery_client(
           credentials_path=cfg.credentials_path,
           credentials_info=cfg.credentials_info,
           credentials_base64=cfg.credentials_base64,
           project_id=cfg.billing_project_id,
           location=cfg.location,
           client_options=cfg.client_options,
       )
    5. if cargs:
           call_args = (client, *cargs[1:])
           call_kwargs = dict(cparams)
       else:
           call_args = ()
           call_kwargs = {**cparams, "client": client}
       if self._dbapi_supports_close_client() and "close_client" not in call_kwargs:
           call_kwargs["close_client"] = True
    6. try:
           client.default_query_job_config = self.create_job_config(
               cfg.job_config, client_project=client.project
           )
           return super().connect(*call_args, **call_kwargs)
       except BaseException:
           with contextlib.suppress(Exception):
               client.close()
           raise
    ```

##### 19. [`README.rst`](../../README.rst) & [`docs/README.rst`](../README.rst) (Modify — keep byte-identical mode `100644`)

* **Type / Scope:** User-facing connection, pooling, and multiprocessing documentation.
* **Proposed Changes:**
  * Mark `` ``user_supplied_client`` `` as deprecated under `Connection String Parameters`.
  * Update `Supplying Your Own BigQuery Client` to remove `?user_supplied_client=True` from the example, note the minimum version pin (`sqlalchemy-bigquery >= 1.20.0`, next minor above `version.py`) for removing `?user_supplied_client=true`, and state that URL `project_id`/`dataset_id` apply to reflection only (callers executing unqualified tables must configure `default_dataset` on their `bigquery.Client`).
  * Update `Threading and Multiprocessing` to document that `create_engine()` is lazy and safe before `os.fork()` (noting post-connect `os.fork()` with `bqstorage`/`grpcio` remains unsafe).
  * Add concise bullets covering: (a) lazy `create_engine()` (offline SQL compilation without GCP credentials and `with engine.connect(): pass` for eager startup validation), and (b) standard SQLAlchemy pooling behavior (one `bigquery.Client` per pooled `dbapi.Connection`, noting `NullPool` and `QueuePool` overflow re-authenticate per connection and directing callers who want one shared client to `QueuePool(max_overflow=0)`, `StaticPool`, or `connect_args={"client": shared_client}`).

##### 20. `tests/unit/test_exceptions.py` (Create) & [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) (Modify)

* **Type / Scope:** Unit tests covering `exceptions`, lazy `connect()`, upstream `close_client=True` ownership teardown, pooling, and `UserSuppliedClientFutureWarning`.
* **Proposed Changes:**
  * **`tests/unit/test_exceptions.py`:** Verify `"exceptions"` is in `sqlalchemy_bigquery.__all__`, `"UserSuppliedClientFutureWarning"` is in `sqlalchemy_bigquery.exceptions.__all__`, `issubclass(UserSuppliedClientFutureWarning, FutureWarning)`, and both import paths resolve to the same class.
  * **`tests/unit/test_engine.py`:**
    * Update eager-client tests to verify zero I/O during `create_engine()` and client creation on `engine.connect()`.
    * Lazy connect & credential-free compilation: compile SQL with `google.auth.default` raising `DefaultCredentialsError`; connect with `connect_args={"client": my_client}` without `?user_supplied_client=true`; test positional `cargs=(my_client,)`, positional `cargs=(None,)` and `(None, fake_bqstorage)`, and `connect_args={"client": None}`.
    * Preserve and extend `test_user_supplied_client_without_client_raises_on_connect` (confirming `ValueError` still fires when `?user_supplied_client=true` is used without a client, while positional `cargs=(my_client,)` succeeds).
    * Ownership teardown: verify `close_client=True` is passed on `fauxdbi` and real `google-cloud-bigquery >= 3.48.0`, closing dialect-owned clients on `NullPool`, `engine.dispose()`, `Connection.detach()` + `dbapi_conn.close()`, and `create_engine(pool=create_pool_from_url(...))` (gated with `@pytest.mark.skipif(not hasattr(sqlalchemy, "create_pool_from_url"), reason="create_pool_from_url requires SQLAlchemy >= 2.0.10")`, plus a SQLAlchemy 1.4-compatible `QueuePool` test) while leaving caller-supplied and `creator=`/`do_connect` clients open; verify a custom `module=` whose `connect()` does not accept `close_client` still connects cleanly; verify `client.close()` runs on `super().connect()` failure without masking the original error if `client.close()` raises; verify real `bigquery.Client.close()` (with mocked credentials) does not instantiate `_http` on `google-cloud-bigquery==3.48.0` in `unit-3.11`.
    * State isolation & warnings: verify post-`create_engine()` mutation of caller `credentials_info` dicts does not alter `engine.connect()`; verify repeated `create_connect_args()` calls reset credentials cleanly (including URL-1 credentials not blocking URL-2 credentials); verify direct `BigQueryDialect(credentials_info=..., client_options=...).connect()` honors constructor kwargs; verify `UserSuppliedClientFutureWarning` fires with caller `stacklevel` for `=true`, `=false`, and repeated-key tuples, emits after `parse_url()`/`client_options` validation under `-W error`, and is filterable by category.
  * **`tests/unit/test_universe_domain.py`:** Update assertions on `mock_create.call_args.kwargs["client_options"]` from object identity (`is client_options`) to field equality + `is not client_options` (while keeping `assert engine.dialect.client_options is client_options`); verify post-`create_engine()` dict mutation does not alter `engine.connect()`; capture expected `UserSuppliedClientFutureWarning` in `test_create_engine_user_supplied_client_skips_create_bigquery_client`.
  * **`tests/unit/test_sqlalchemy_bigquery.py`:** Update tests asserting eager `create_bigquery_client()` inside `create_connect_args()` and capture expected `UserSuppliedClientFutureWarning` on `?user_supplied_client=true` tests.

##### 21. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) & [`docs/designs/README.md`](./README.md) (Modify)

* **Type / Scope:** Design doc update.
* **Proposed Changes:** Move Stage 1d behavior into [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) (including the `google-cloud-bigquery>=3.48.0` floor), add `_ConnectConfig` and `sqlalchemy_bigquery/exceptions.py` (`UserSuppliedClientFutureWarning`) to [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance), and update `docs/designs/README.md` status if appropriate.

---

#### Migration Stage 1e PR — `UnknownQueryParameterFutureWarning`

*(Requires Stage 1d.)*

##### 22. `sqlalchemy_bigquery/exceptions.py` (Modify)

* **Type / Scope:** Add unknown query parameter warning class.
* **Proposed Changes:** Add `"UnknownQueryParameterFutureWarning"` to `__all__` and define:
  ```python
  class UnknownQueryParameterFutureWarning(FutureWarning):
      """Emitted when unrecognized query parameters are present in a BigQuery URL.

      Unrecognized query parameters will raise ``ValueError`` in
      ``sqlalchemy-bigquery`` 2.0.0. Remove typos or unsupported parameters from
      the connection URL before upgrading.
      """
  ```

##### 23. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Deterministic unknown-key formatting and post-validation warning emission in `create_connect_args()`.
* **Proposed Changes:**
  * Add module-level helper `_format_unknown_query_keys(keys: tuple[str, ...]) -> str` (using stdlib `repr()` to escape all control characters natively without regex complexity, stripping any substring from `=` onward, capping each displayed key at 64 characters + `"..."` when truncated, and capping displayed keys at 10 + `f", ... (+{len(keys) - 10} more)"`):
    ```python
    _MAX_UNKNOWN_KEY_LENGTH = 64
    _MAX_UNKNOWN_KEYS_SHOWN = 10

    def _format_unknown_query_keys(keys: tuple[str, ...]) -> str:
        formatted = []
        for key in keys[:_MAX_UNKNOWN_KEYS_SHOWN]:
            clean_key = key.partition("=")[0]
            if len(clean_key) > _MAX_UNKNOWN_KEY_LENGTH:
                clean_key = clean_key[:_MAX_UNKNOWN_KEY_LENGTH] + "..."
            formatted.append(repr(clean_key))
        summary = ", ".join(formatted)
        remaining = len(keys) - _MAX_UNKNOWN_KEYS_SHOWN
        if remaining > 0:
            summary += f", ... (+{remaining} more)"
        return summary
    ```
  * In `BigQueryDialect.create_connect_args()`, after `parse_url()` and `client_options` validation succeed (alongside `UserSuppliedClientFutureWarning`), when `parsed.unknown_query_keys` is non-empty emit `UnknownQueryParameterFutureWarning` with `stacklevel=_helpers._find_caller_stacklevel()`:
    ```python
    warnings.warn(
        "Unrecognized BigQuery URL query parameter(s): "
        f"{_format_unknown_query_keys(parsed.unknown_query_keys)}. "
        "Unrecognized URL query parameters will raise ValueError in "
        "sqlalchemy-bigquery 2.0.0. To suppress this warning: import warnings; "
        "from sqlalchemy_bigquery.exceptions import "
        "UnknownQueryParameterFutureWarning; warnings.filterwarnings('ignore', "
        "category=UnknownQueryParameterFutureWarning)",
        UnknownQueryParameterFutureWarning,
        stacklevel=_helpers._find_caller_stacklevel(),
    )
    ```

##### 24. `tests/unit/test_exceptions.py` & [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Unit tests for unknown URL query key warnings, sanitization/bounding branches, and redaction.
* **Proposed Changes:**
  * In `test_exceptions.py`, verify `"UnknownQueryParameterFutureWarning"` in `__all__` and `issubclass(..., FutureWarning)`.
  * In `test_engine.py`, verify `UnknownQueryParameterFutureWarning` emits with caller `stacklevel` on typos (such as `?scope=a`, `?credential_base64=SECRET`), is suppressible by category, emits after `client_options` validation under `-W error`, never echoes query values or an accompanying `credentials_base64` payload, and covers every `_format_unknown_query_keys()` branch (keys containing `=`, keys containing control characters like `\n`/`\r`, keys exceeding 64 characters, and URLs with more than 10 unknown keys).

##### 25. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc update.
* **Proposed Changes:** Update `URL Query QueryJobConfig and Rejected Keys`, `Known Quirks, Silent Drops, and Telemetry`, and [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance) (`UnknownQueryParameterFutureWarning`, `_format_unknown_query_keys`).

---

#### Migration Stage 1f PR — `ClientOptionConflictFutureWarning`

*(Requires Stage 1d.)*

##### 26. `sqlalchemy_bigquery/exceptions.py` (Modify)

* **Type / Scope:** Add client-option conflict warning class.
* **Proposed Changes:** Add `"ClientOptionConflictFutureWarning"` to `__all__` and define:
  ```python
  class ClientOptionConflictFutureWarning(FutureWarning):
      """Emitted when a caller-supplied ``bigquery.Client`` is combined with dialect client options.

      Dialect client-construction options are ignored when a custom client is
      supplied via ``connect_args={"client": ...}`` and will raise
      ``ValueError`` in ``sqlalchemy-bigquery`` 2.0.0.
      """
  ```

##### 27. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Connect-time option compatibility checks using standard `warnings` deduplication.
* **Proposed Changes:**
  * Add helper `_incompatible_client_options(self) -> tuple[str, ...]` inspecting `self._init_config` and `self._connect_config` and returning sorted option names from:
    * `"billing_project_id"` when `self._init_config.billing_project_id` is truthy.
    * `"client_options"` when `self._connect_config.client_options is not None` and `any(v is not None for v in vars(self._connect_config.client_options).values())` (inspecting `vars(...)` uniformly across all fields so behavior is independent of `google-api-core` version and leaves zero placeholder branches or silent `scopes` gaps prior to OAuth Scopes Phase 1).
    * `"credentials_base64"` when `self._connect_config.credentials_base64` is truthy.
    * `"credentials_info"` when `self._connect_config.credentials_info` is truthy.
    * `"credentials_path"` when `self._connect_config.credentials_path` is truthy.
    * `"location"` when `self._connect_config.location` is truthy.
    * All key names in `self._connect_config.parsed_url.url_job_config_keys`.
  * In `BigQueryDialect.connect()`, when `caller_supplied` is `True`:
    ```python
    conflicts = self._incompatible_client_options()
    if conflicts:
        warnings.warn(
            "Dialect client option(s) "
            f"{', '.join(repr(k) for k in conflicts)} are ignored when "
            "connect_args={'client': ...} is supplied and will raise "
            "ValueError in sqlalchemy-bigquery 2.0.0. Configure these options "
            "on your bigquery.Client instance instead. To suppress this "
            "warning: import warnings; from sqlalchemy_bigquery.exceptions "
            "import ClientOptionConflictFutureWarning; "
            "warnings.filterwarnings('ignore', "
            "category=ClientOptionConflictFutureWarning)",
            ClientOptionConflictFutureWarning,
            stacklevel=_helpers._find_caller_stacklevel(),
        )
    return super().connect(*cargs, **cparams)
    ```
    *(Relying on Python's stdlib `warnings` deduplication avoids custom mutable warning flags and keeps `-W error` and `-W always` deterministic.)*

##### 28. `tests/unit/test_exceptions.py`, [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py), & [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py) (Modify)

* **Type / Scope:** Unit tests for compatibility matrix, `-W error` behavior, and `do_connect`/`creator`/`pool` boundaries.
* **Proposed Changes:**
  * In `test_exceptions.py`, verify `"ClientOptionConflictFutureWarning"` in `__all__` and `issubclass(..., FutureWarning)`.
  * In `test_engine.py` and `test_universe_domain.py`, verify compatible options (`bigquery://proj/ds` with its empty `dataset_id`-only `QueryJobConfig()`, `arraysize`, `list_tables_page_size`, `bqstorage_client`, `prefer_bqstorage_client`, and falsy/empty inputs `""`, `{}`, `ClientOptions()`) emit no warning; verify every incompatible option emits `ClientOptionConflictFutureWarning` with sorted option names only (never `url` or values), pointing to the `engine.connect()` call site; verify `-W error` raises before calling `super().connect()` on every attempt; verify `DialectEvents.do_connect` injecting `cparams["client"]` triggers the check; and confirm `creator=`/`pool=` do not emit the warning.

##### 29. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc update.
* **Proposed Changes:** Move Stage 1f behavior into [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) and add `ClientOptionConflictFutureWarning` to [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance).

---

#### Migration Stage 2 PR (`2.0.0`) — Strict Cutover

*(Merges with OAuth Scopes Phase 2 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).)*

##### 30. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Remove `user_supplied_client` and reject unknown URL query keys.
* **Proposed Changes:**
  * Raise `ValueError("The 'user_supplied_client' URL query parameter was removed in sqlalchemy-bigquery 2.0.0. Remove it from the URL and pass connect_args={'client': ...} directly.")` when `"user_supplied_client"` is in `query`.
  * Remove `user_supplied_client` and `user_supplied_client_present` fields from `ParsedURL`.

##### 31. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Remove `user_supplied_client` and promote Stage 1e/1f warnings to `ValueError`.
* **Proposed Changes:**
  * Delete `self._user_supplied_client`, `_ConnectConfig.user_supplied_client`, `_USER_SUPPLIED_CLIENT_WARNING_MESSAGE`, OAuth Scopes Phase 1's `parsed.user_supplied_client` check in `create_connect_args()`, and the `user_supplied_client` check in `BigQueryDialect.connect()`.
  * In `create_connect_args()`, raise `ValueError(f"Unrecognized BigQuery URL query parameter(s): {_format_unknown_query_keys(parsed.unknown_query_keys)}.")` when `parsed.unknown_query_keys` is non-empty (after `client_options` validation).
  * In `BigQueryDialect.connect()`, raise `ValueError(f"Dialect client option(s) {', '.join(repr(k) for k in conflicts)} cannot be combined with connect_args={{'client': ...}}. Configure these options on your bigquery.Client instance instead.")` when `conflicts` is non-empty.

##### 32. `sqlalchemy_bigquery/exceptions.py`, [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`docs/reference.rst`](../reference.rst), & `tests/unit/test_exceptions.py` (Modify / Delete)

* **Type / Scope:** Remove retired `1.x` transition warning classes.
* **Proposed Changes:** Remove `UserSuppliedClientFutureWarning`, `UnknownQueryParameterFutureWarning`, and `ClientOptionConflictFutureWarning` from `sqlalchemy_bigquery/exceptions.py` and `test_exceptions.py`. When combined with OAuth Scopes Phase 2 (which also retires `DefaultScopesFutureWarning`), remove the empty `sqlalchemy_bigquery/exceptions.py` module, remove `"exceptions"` from `sqlalchemy_bigquery/__init__.py`, remove the `Exceptions` subsection from `docs/reference.rst`, and delete `tests/unit/test_exceptions.py` (documenting the breaking removal in the `2.0.0` release notes).

##### 33. [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`docs/designs/README.md`](./README.md), [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), & [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) (Modify)

* **Type / Scope:** `2.0.0` user documentation, design-doc cleanup, and unit-test cutover.
* **Proposed Changes:**
  * Remove `user_supplied_client` from `README.rst` and `docs/README.rst` `Connection String Parameters`, document `ValueError` behavior for unknown URL query keys and incompatible `connect_args={"client": ...}` options, and note the removal of `1.x` transition warning classes.
  * In `tests/unit/test_parse_url.py`, remove `&user_supplied_client=true` from `url_with_everything` and `test_basic`, and assert `pytest.raises(ValueError)` on `user_supplied_client`.
  * In `tests/unit/test_engine.py`, `tests/unit/test_universe_domain.py`, and `tests/unit/test_sqlalchemy_bigquery.py` (updating `test_setting_user_supplied_client_skips_creating_client` and `test_setting_user_supplied_client_with_dataset_skips_ambient_adc`), update Stage 1 warning assertions to `pytest.raises(ValueError)`.
  * Remove the implemented [Proposed Migration Roadmap](#proposed-migration-roadmap) and [Detailed Implementation Plan](#detailed-implementation-plan) sections from `engine-and-connection-lifecycle.md`, update [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance), and sync the summary row in `docs/designs/README.md`.

### Explicitly Untouched Files

* [`docs/index.rst`](../index.rst), [`MANIFEST.in`](../../MANIFEST.in), [`.coveragerc`](../../.coveragerc), and [`noxfile.py`](../../noxfile.py) — already include `reference`, package `sqlalchemy_bigquery/exceptions.py`, enforce 100% branch coverage, and define required CI sessions, respectively.
* Sibling package `google-cloud-core` — no source edits required (`Client.close()` already guards `self._http_internal is not None`).

### Verification Plan

#### Upstream PR (`packages/google-cloud-bigquery/`)

```bash
nox -s unit-3.11 unit-3.14
nox -s lint
```

#### `sqlalchemy-bigquery` PRs (`packages/sqlalchemy-bigquery/`, Stages `1a`–`1f` and Stage 2)

* **Unit Tests & 100% Branch Coverage (`.coveragerc` `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting, Packaging & README Parity (run `README.rst` checks on PRs touching README: Stage 1d and Stage 2):**
  ```bash
  nox -s lint lint_setup_py
  diff -u README.rst docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
  Confirm `diff -u` exits `0` and both files retain mode `100644` (not symlinks).
* **Sphinx & DocFX Builds (required on Stages 1d, 1e, 1f, and Stage 2):**
  ```bash
  nox -s docs docfx
  find docs/_build/html -iname '*design*'
  ```
  Confirm `nox -s docs` passes under `-W` (warnings as errors), `find` returns no design documents in published HTML, and `reference.html` / `docfx_yaml/toc.yml` render `sqlalchemy_bigquery.exceptions`.
* **Prerelease Dependencies, System & Compliance Suites (CI with `GOOGLE_APPLICATION_CREDENTIALS` exported so `system` and `compliance` do not silently skip):**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
