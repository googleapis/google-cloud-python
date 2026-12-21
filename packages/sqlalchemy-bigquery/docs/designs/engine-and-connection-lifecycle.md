# Engine and Connection Lifecycle

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-21
* **Audience:** Contributors and reviewers working on `sqlalchemy-bigquery` who may not be familiar with SQLAlchemy internals, plus maintainers implementing the `1.x` → `2.0.0` lifecycle migration.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0`, declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Owners:** `@googleapis/bigquery-team`, `@googleapis/bigquery-dataframe-team` (per repository [`CODEOWNERS`](../../../../.github/CODEOWNERS)).
* **Companion design:** [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* **Maintenance:** Revisit alongside PRs that touch tracked connection files or the declared SQLAlchemy version range.

---

## Overview

This documents the path from SQLAlchemy's public engine and connection APIs to `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer, and defines the phased migration roadmap to bring `create_engine()` and client pooling into alignment with standard SQLAlchemy conventions:

1. How SQLAlchemy's public engine and connection APIs map through `sqlalchemy-bigquery` today, including parameter precedence, client ownership, and known quirks.
2. How `sqlalchemy-bigquery` will transition in stages (`Migration Stage 1` in `1.x`, ahead of Rollout Phase 1 of [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), and `Migration Stage 2` in `2.0.0`) from eager `bigquery.Client` creation inside `create_engine()` to lazy, per-connection client creation inside `BigQueryDialect.connect()`.

When updating this document, cite relative repository paths and symbol names rather than line numbers, keep proposed changes inside the sections marked `Proposed — not implemented yet.`, and move each shipped stage into the current-behavior sections in the PR that implements it.

---

## The Problem

`sqlalchemy-bigquery` is a third-party SQLAlchemy dialect: users call `sqlalchemy.create_engine()` (or a related SQLAlchemy entry point) rather than constructing [`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) directly, and SQLAlchemy invokes dialect hooks (`create_connect_args()`, `engine_created()`, `do_execute()`). Engine and connection configuration is one of the few and most visible public API surfaces a dialect exposes, and it changes frequently (four of the ten commits before `1.19.0` modified connection or credential handling: `credentials_base64` URL redaction, project resolution before job-config creation, `client_options` support, and keyword-over-URL credential precedence).

Today, that connection surface breaks standard SQLAlchemy conventions and creates recurring friction for users:

* **Inconsistent multi-channel parameter rules:** Inputs enter through URL path, URL query string, `create_engine()` keyword arguments, `connect_args`, and `execution_options` with opposite precedence rules across parameters and silent drops of unrecognized query keys (including typos such as `?scope=` or `?credential_base64=`).
* **Out-of-band `?user_supplied_client=true` flag and silent option conflicts:** Because `BigQueryDialect.create_connect_args()` eagerly loads credentials and constructs one shared `bigquery.Client` during `create_engine()`—before SQLAlchemy reads `connect_args`, `creator=`, or `pool=`—users passing `connect_args={"client": my_client}` (or `creator=` / `pool=`) must also append `?user_supplied_client=true` to the URL. Omitting it causes `create_engine()` to eagerly load ambient Application Default Credentials (failing with `DefaultCredentialsError` in environments without ADC) or construct and silently discard a throwaway `bigquery.Client`—applying dialect options such as `location`, `credentials_*`, or `client_options={"scopes": (...)}` to the discarded client instead of `my_client`.
* **Broken credential-free engine creation (offline SQL generation):** Callers who call `create_engine("bigquery://...")` purely to compile or inspect SQL statements without connecting—a standard pattern across other SQLAlchemy dialects (see [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808))—fail inside `create_engine()` when no GCP credentials exist in the environment.
* **Dialect-owned singleton client overrides SQLAlchemy pooling and teardown:** Holding one shared `bigquery.Client` created inside `create_connect_args()` ignores `NullPool`, `pool_recycle`, and `engine.dispose()` (never closing the client's HTTP session and reusing pre-fork clients across `os.fork()`).

---

## Goals

* Stay consistent with SQLAlchemy's public engine, connection, dialect, and pooling surface (across `sqlalchemy>=1.4.41,<3.0.0`) rather than relying on dialect-specific lifecycle workarounds.
* **Migration Stage 1 (`1.x`, split into small, independently revertible PRs `1a`–`1e`, landing after `ParsedURL` Phase 0b and before OAuth scopes Rollout Phase 1):**
  * Fix the five unclosed `Engine` reflection checkouts and the `create_job_config()` in-place mutation thread race, decouple `project_id` / `billing_project_id` fallback from eager client creation, and update `parse_url()` to pop all recognized `QueryJobConfig` keys so unknown keys and explicit URL job-config keys are tracked accurately.
  * Establish `sqlalchemy_bigquery/exceptions.py` (with dedicated, filterable `FutureWarning` subclasses) and Python 3.11-compatible `_helpers._find_caller_stacklevel()` as shared infrastructure ahead of [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) Rollout Phase 1, and include `sqlalchemy_bigquery.__version__` in `_helpers.google_client_info()`.
  * Move `bigquery.Client` construction out of `BigQueryDialect.create_connect_args()` (which performs zero I/O and returns `([], {})`, treating `cparams` as opaque) into `BigQueryDialect.connect()`, creating one `bigquery.Client` per pooled `dbapi.Connection` and closing dialect-owned clients in `BigQueryDialect.do_close()`.
  * Deprecate `?user_supplied_client=...` (warning on any value while keeping the legacy skip during `1.x` if `?user_supplied_client=true` is passed without `connect_args["client"]`), emit a `FutureWarning` subclass on unrecognized URL query keys (without echoing URLs or query values), and emit a per-dialect deduplicated `FutureWarning` subclass when legacy incompatible options are combined with `connect_args={"client": ...}`.
  * Allow newly introduced incompatible options (such as `scopes` in Rollout Phase 1) to raise `ValueError` immediately in `BigQueryDialect.connect()` when combined with `connect_args={"client": ...}`.
* **Migration Stage 2 (`2.0.0`):**
  * Remove `user_supplied_client` support (raising `ValueError` with migration guidance) and reject unrecognized URL query keys with `ValueError`.
  * Promote Stage 1's legacy `connect_args={"client": ...}` incompatibility warnings to `ValueError`.

---

## Non-Goals

* Duplicating upstream SQLAlchemy documentation or documenting `google-cloud-bigquery` internals beyond the DB-API and client-construction boundary.
* Designing unrelated large refactors inline (replacing `parse_url()`'s 9-tuple is owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) Phase 0b; async engine support and dropping end-of-life SQLAlchemy 1.4 in `b/598317359` remain separate items).
* Preserving undocumented or non-standard eager behaviors during the lazy migration: inspecting `cparams["client"]` (no `_LazyClientProxy` shim), pre-connect `engine.dialect.project_id` backfill on hostless URLs, eager startup credential errors inside `create_engine()`, or temporary `credentials_path` files deleted before `engine.connect()`.
* Adding a dialect-level `bigquery.Client` or `Credentials` cache outside SQLAlchemy's `Pool` (callers who want reuse configure SQLAlchemy's pool or pass `connect_args={"client": shared_client}`).
* Rejecting `url.username`, `url.password`, or `url.port` slots (out of scope to avoid breaking generic URL builders and password-masking tests).
* Enforcing `connect_args` conflict checks on custom `creator=` or `pool=` paths that bypass `BigQueryDialect.connect()`.
* Requiring upstream changes in `google-cloud-bigquery` as a hard prerequisite for Stage 1 (optional upstream improvements to `bigquery.Client.close()` and `dbapi.Connection` client ownership are noted under Future Improvements).

---

## Critical User Journeys (CUJs)

### CUJ 1: Supplying a Custom `bigquery.Client` Without `?user_supplied_client=true`

* **Given:** A user constructs their own `bigquery.Client` (for custom credentials, transport, or sharing one client across engines) and passes `create_engine("bigquery://my-project/my_dataset", connect_args={"client": my_client})` without `?user_supplied_client=true`, in an environment with no ambient GCP credentials.
* **When:** After Migration Stage 1, the user creates the engine and opens a connection with `engine.connect()` (or inspects tables via reflection).
* **Then:** `create_engine()` succeeds without touching ambient ADC, `engine.connect()` uses `my_client` directly with no unused dialect client created and never closes `my_client` on `conn.close()` or `engine.dispose()`. Reflection uses URL `my-project` / `my_dataset` (or `my_client.project` on hostless URLs). If the user accidentally also passes legacy client-construction options (such as `location` or `credentials_path`), Stage 1 emits a filterable `FutureWarning` subclass naming those option keys (becoming `ValueError` in Stage 2); if they pass newly added incompatible options such as `scopes`, `engine.connect()` raises `ValueError` immediately.

### CUJ 2: Creating a BigQuery `Engine` Without GCP Credentials (Offline SQL Generation)

* **Given:** A developer runs in a CI, build, or SQL-generation environment with no GCP credentials configured (as raised in [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)).
* **When:** After Migration Stage 1, the developer calls `engine = create_engine("bigquery://my-project/my_dataset")` and compiles SQL statements against `engine.dialect` without calling `engine.connect()`.
* **Then:** `create_engine()` performs zero credential or network I/O (still catching malformed URLs or invalid `client_options` types eagerly), returns an `Engine`, and allows SQL compilation without requiring dummy credentials or `user_supplied_client=true`.

### CUJ 3: Standard SQLAlchemy Pooling, Disposal, and Pre-Connect `os.fork()`

* **Given:** An application configures SQLAlchemy pooling (`QueuePool`, `NullPool`, `StaticPool`, or `pool_recycle`), calls `engine.dispose()`, or creates an `Engine` in a parent process before calling `os.fork()` (for example, Gunicorn or Celery workers).
* **When:** After Migration Stage 1, connections are checked out, returned, recycled, or disposed through SQLAlchemy's `Pool`.
* **Then:** Each pooled `dbapi.Connection` creates and closes its own dialect-owned `bigquery.Client` according to the configured pool (`QueuePool` reuses pooled clients, `NullPool` closes each client on `conn.close()`, `pool_recycle` reloads rotated `credentials_path` keys, `engine.dispose()` closes checked-in clients without disrupting in-flight connections, and child processes forked before first `engine.connect()` open independent post-fork clients).

---

## Technical Plan (Architecture)

This section documents how `sqlalchemy-bigquery` connects to BigQuery today, followed by the quarantined phased migration roadmap and future-work tables. Only the sections marked `Proposed — not implemented yet.` (`Phased Migration Roadmap`, `Short-Term Recommendations & Design Goals`, and `Longer-Term Cleanup & Potentially Applicable Unsupported Features`) describe unimplemented behavior; `Tracked Source Files & Maintenance` at the end lists current drift-check targets only.

### End-to-End Mental Model (Current Behavior)

#### Cast of Characters

| Actor | Package | Lifetime / Role |
| :--- | :--- | :--- |
| `Engine` | `sqlalchemy` | Entry point returned by `create_engine()`; owns one `Dialect` and one `Pool`. |
| `Dialect` (`BigQueryDialect`) | `sqlalchemy-bigquery` | One per `Engine`; translates URLs, SQL, types, and execution hooks for BigQuery. |
| `Pool` | `sqlalchemy` | One per `Engine` (defaults to `QueuePool`); reuses `dbapi.Connection` instances (each of which may hold a `BigQueryReadClient` gRPC channel). |
| DB-API module (`dbapi`) | `google-cloud-bigquery` | Module-level PEP 249 interface exposing `connect()`, `apilevel = "2.0"`, `threadsafety = 2`, `paramstyle = "pyformat"`. |
| `cargs`, `cparams` | `sqlalchemy` | 2-tuple `(args, kwargs)` returned by `create_connect_args()` (`args` is always `[]` here); `cparams` is passed as keyword arguments to `dbapi.connect()`. |
| `dbapi.Connection` | `google-cloud-bigquery` | One per pooled checkout slot; holds `_client` and optional `_bqstorage_client`. |
| SQLAlchemy `Connection` | `sqlalchemy` | Checked-out wrapper around `dbapi.Connection`; `connection.connection` is the underlying DB-API connection wrapper (so reflection—inspecting catalog metadata such as datasets, tables, views, and columns—reads `connection.connection._client`). |
| `bigquery.Client` | `google-cloud-bigquery` | One per `Engine` by default today; created eagerly during `create_engine()` and shared across pooled connections. |
| `BigQueryReadClient` | `google-cloud-bigquery-storage` | Optional Storage Read API client; created and owned **per `dbapi.Connection`** when enabled and not caller-supplied. |
| `ExecutionContext` | `sqlalchemy-bigquery` | Per-statement execution wrapper (`BigQueryExecutionContext`); sets `cursor.arraysize`. |
| `Cursor` | `google-cloud-bigquery` | Per-statement DB-API cursor created from `dbapi.Connection`. |

#### Common Misconceptions

* **Users do not instantiate `BigQueryDialect()` directly.** The constructor is an internal SQLAlchemy dialect hook; users should call `create_engine()` (or `create_mock_engine()` for offline DDL). Internal helpers (such as [`_get_default_dialect`](../../sqlalchemy_bigquery/_struct.py)) and compiler tests construct `BigQueryDialect()` directly, and callers currently resort to it for offline SQL compilation only because `create_engine()` is eager. Once Migration Stage 1c makes `create_engine()` lazy, offline SQL compilation works directly through `create_engine("bigquery://...")`.
* **`connect_args` does not go to `BigQueryDialect` or `bigquery.Client`.** SQLAlchemy forwards it strictly to `google.cloud.bigquery.dbapi.connect()` (via `BigQueryDialect.connect()`).
* **`create_engine()` is currently eager here, not lazy.** Unlike most SQLAlchemy dialects, `BigQueryDialect.create_connect_args()` reads credential files or calls `google.auth.default()` and constructs `bigquery.Client` during `create_engine()`, before `engine.connect()`. The migration to lazy `create_engine()` is specified under `Phased Migration Roadmap`.
* **`user_supplied_client=True` skips job-config setup.** It does not attach URL `QueryJobConfig` options, `default_dataset`, `billing_project_id` mappings, or `client_options` to the supplied client.

#### Why URL Query Parameters Exist Alongside Python Keyword Arguments

Many SQLAlchemy integrations (such as Flask-SQLAlchemy `SQLALCHEMY_DATABASE_URI`, plain `alembic.ini`, and BI tools) accept only a single connection URL string, so `sqlalchemy-bigquery` exposes a subset of options in the URL query string.

#### Why `user_supplied_client=True` Exists Today

Passing `connect_args={"client": my_client}` (or a custom `creator=` / `pool=`) is not enough on its own to prevent `sqlalchemy-bigquery` from building a `bigquery.Client`. Two behaviors collide during `create_engine()`:

1. **`BigQueryDialect.create_connect_args(url)` builds `bigquery.Client` eagerly** (rather than waiting for `dbapi.connect()`), so one shared client can be reused across pooled connections and `client.project` is available upfront.
2. **SQLAlchemy merges `connect_args` (and inspects `creator=` / `pool=`) only *after* `create_connect_args(url)` returns**, so the dialect cannot tell from `url` alone that the caller supplied a client.

Without an opt-out flag in the URL, `create_connect_args()` eagerly loads ambient credentials (failing with `DefaultCredentialsError` when no Application Default Credentials exist) and constructs a throwaway `bigquery.Client` that SQLAlchemy immediately overwrites with `connect_args["client"]`. `user_supplied_client=True` exists solely as that out-of-band opt-out signal, and is deprecated and removed once client creation moves to `BigQueryDialect.connect()` (see `Phased Migration Roadmap`).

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
    Dialect->>Dialect: parse_url(url) and merge precedence
    Dialect->>BQ: create_bigquery_client() -> Client
    Dialect-->>SA: ([], cparams)
    SA->>Dialect: engine_created(engine)

    Note over Caller,BQ: Phase 3 - First Checkout (lazy, per pooled connection)
    Caller->>SA: engine.connect()
    SA->>BQ: dbapi.connect(**cparams merged with connect_args)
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

### Public SQLAlchemy API Surface (Current Behavior)

This table maps SQLAlchemy's [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) APIs using SQLAlchemy 2.x as baseline. Follow those upstream docs for full signatures; unlisted `create_engine()` and `Connection` APIs use default SQLAlchemy behavior without dialect overrides.

| Entry point / option | Category | `sqlalchemy-bigquery` behavior (current) |
| :--- | :--- | :--- |
| `create_engine(url, **kwargs)` | Implemented here | Primary entry point; routes matching keyword arguments to `BigQueryDialect.__init__` (including inherited `DefaultDialect.__init__` arguments), remaining known arguments to `Engine`/`Pool`, and raises `TypeError` on unknown names. |
| `URL.create()` / `make_url()` | Handled by SQLAlchemy | Produces a `URL` object (not wrapped by `_CredentialsHidingURL`). Repeated query keys become `tuple` values (see quirks). |
| `engine_from_config(cfg, prefix, **kwargs)` | Handled by SQLAlchemy (caveat) | Forwards stripped keys to `create_engine()`, but does not coerce string values from `.ini` files for BigQuery keyword arguments (for example, `arraysize="1000"` stays `str`). |
| `connect_args` | Implemented here (boundary) | Merged onto `cparams` after `create_connect_args()` (overriding matching keys) and passed to `dbapi.connect()`. Only `client`, `bqstorage_client`, and `prefer_bqstorage_client` are accepted. |
| `Engine` / `Pool` pass-through options (`pool`, `poolclass`, `pool_*`, `echo`, `echo_pool`, `hide_parameters`, `query_cache_size`) | Handled by SQLAlchemy (caveat) | Defaults to `QueuePool` around one shared `bigquery.Client`. Passing an existing `pool` still runs `create_connect_args()` first and eagerly builds a throwaway `bigquery.Client` unless `user_supplied_client=True`. `pool_pre_ping=True` runs `SELECT 1` as a real BigQuery query (`is_disconnect()` is un-overridden and always returns `False`). `pool_reset_on_return` defaults to rollback (`"rollback"` / `True`), which calls the no-op `do_rollback()`. `query_cache_size` has no effect because `supports_statement_cache = False` (compiled-SQL statement caching is disabled). |
| `plugins` / URL `?plugin=` | Handled by SQLAlchemy | SQLAlchemy strips `?plugin=` before `parse_url()` sees `url.query`. |
| `module` | Handled by SQLAlchemy (caveat) | Overrides `import_dbapi()`/`dbapi()`. Reflection assumes `connection.connection._client` exists. |
| `create_mock_engine()` | Handled by SQLAlchemy | Supported for offline DDL compilation without connecting. |
| `creator` | Potentially applicable (caveat) | Replaces `dbapi.connect()` in the pool, but does **not** bypass `create_connect_args()`: SQLAlchemy still parses the URL into dialect attributes and eagerly builds and discards a `bigquery.Client` unless `user_supplied_client=True`. Reflection breaks if `creator` returns a connection without `._client`, or if `user_supplied_client=True` is combined with a URL omitting the host (leaving `self.project_id` `None` instead of backfilling from `client.project`, which breaks unqualified table lookups in `_get_table()`). |
| `DialectEvents.do_connect` | Potentially applicable (caveat) | Runs per new DB-API connection *after* `create_connect_args()` has built the eager `bigquery.Client` (unless `user_supplied_client=True`). |
| `create_pool_from_url()` | Potentially applicable (caveat) | Builds a standalone pool without an `Engine`; still calls `create_connect_args()` eagerly, and passes `_initialize=False` (skipping `on_connect_url`/`initialize`). |
| `create_async_engine()` | Potentially applicable (unsupported) | Unsupported; `BigQueryDialect.is_async` remains `False`. |
| `Engine.connect()` / `Engine.begin()` | Handled by SQLAlchemy (caveat) | Checks out a pooled `Connection` (creating a `dbapi.Connection` via `dbapi.connect()` when the pool needs a slot). `begin()` enters a transaction block, but `commit()` and `do_rollback()` are no-ops. |
| `Engine.dispose()` | Handled by SQLAlchemy (caveat) | Closes checked-in pooled `dbapi.Connection` instances (and their owned `BigQueryReadClient` channels) and swaps the pool, but never closes the shared `bigquery.Client` (`_owns_client = False`). |
| `Connection.close()` | Handled by SQLAlchemy | Returns the DB-API connection to the pool (running `pool_reset_on_return`). When the pool actually closes a `dbapi.Connection`, its owned `BigQueryReadClient` closes while the shared `bigquery.Client` stays open. |
| `Engine` / `Connection.execution_options()` | Implemented here (partial) | `job_config` (a `google.cloud.bigquery.job.QueryJobConfig` instance) is forwarded by `do_execute()` and merged with `client.default_query_job_config`. See execution caveats below. |

#### Out of Scope / Does Not Apply to BigQuery

* **`url.username`, `url.password`, and `url.port`:** BigQuery uses Google Cloud OAuth credentials over HTTPS; `parse_url()` silently ignores these URL slots. (See `Longer-Term Cleanup` regarding eventually rejecting them.)
* **Transactions, savepoints, two-phase commit, and isolation levels:** This dialect does not support multi-statement transactions. `dbapi.Connection.commit()` is a no-op, `dbapi.Connection` defines no `rollback()` method (SQLAlchemy's upstream dialect compliance tests monkey-patch it in [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py)), and `BigQueryDialect.do_rollback()` is a no-op. `Connection.begin_nested()` emits a `SAVEPOINT` statement (unsupported by BigQuery), and `Connection.begin_twophase()`, `isolation_level`, `get_isolation_level()`, and `set_isolation_level()` raise `NotImplementedError`.

#### Implementation-Relevant SQLAlchemy Version Deltas & CI Matrix

Only version differences that affect how `sqlalchemy-bigquery` (or its tests) is implemented are listed:

* **`dbapi()` alongside `import_dbapi()`:** SQLAlchemy 1.4 calls `dbapi()`; 2.0+ calls `import_dbapi()`. Both are kept on `BigQueryDialect`. Similarly, `DefaultDialect.connect()` reads `self.dbapi` on 1.4 and `self.loaded_dbapi` on 2.0+, so dialect overrides must delegate via `super().connect(*cargs, **cparams)`.
* **`_CredentialsHidingURL.__reduce__()`:** SQLAlchemy 1.4 unpickles `URL` subclasses as plain `URL` objects (exposing `credentials_base64`), so `__reduce__()` preserves the subclass.
* **`str(engine.url)` redaction:** SQLAlchemy 1.4 leaves secrets visible in `str(url)` while 2.0+ masks them; [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) branches on `sqlalchemy_before_2_0` to test both.

Declared support in [`setup.py`](../../setup.py) is `sqlalchemy>=1.4.41,<3.0.0` (Python `>=3.11`). CI pins `sqlalchemy==1.4.41` in [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) for Python 3.11 `unit` and `system_noextras` runs, leaves SQLAlchemy unpinned on Python 3.12–3.15 (pulling latest stable), and runs `system` (Python 3.12) and `compliance` (Python 3.14) without a 1.4 pin. The `nox` `prerelease_deps` session upgrades `sqlalchemy` with `--pre` (unit and system tests, not compliance).

### Connection Walkthrough (Current Behavior)

The first four subsections follow Phases 1–4 of the current-behavior diagram above, followed by two traced parameter examples.

#### Phase 1: Import

* **Step 1 — Registration and discovery:**
  * Installing the package registers one entry point in [`setup.py`](../../setup.py): `bigquery = sqlalchemy_bigquery:BigQueryDialect` under `sqlalchemy.dialects`, so `create_engine("bigquery://...")` loads the package without an explicit import.
  * Outside pytest, `bigquery+bigquery://...` fails with `sqlalchemy.exc.NoSuchModuleError` because `URL._get_entrypoint()` replaces `+` with `.` and calls `registry.load("bigquery.bigquery")`.
  * *Repo quirks:* [`tests/conftest.py`](../../tests/conftest.py) registers both `bigquery` and `bigquery.bigquery` (the only occurrence in the package, test-only; it predates [`_bigquery_generate_driver_url()`](../../sqlalchemy_bigquery/provision.py), which maps driver `bigquery` back to `bigquery` for the compliance tests). `base.py` exposes `dialect = BigQueryDialect` (SQLAlchemy's legacy module-level alias checked by `URL._get_entrypoint()`, re-exported in [`__init__.py`](../../sqlalchemy_bigquery/__init__.py)).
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
  * [`parse_url()`](../../sqlalchemy_bigquery/parse_url.py) reads `url.host` (`project_id`), `url.database` (`dataset_id`), connection query parameters, and `QueryJobConfig` query keys, returning a 9-tuple (see `parse_url.py` for exact tuple order and delimiter parsing).
  * Pass three slashes (for example, `bigquery:///?a=b`) when omitting both `project` and `dataset` with query parameters.

* **Step 5 — Argument merging and `user_supplied_client`:**
  * `BigQueryDialect.create_connect_args(url)` calls `parse_url(url)` and mutates dialect attributes in place (repeated calls retain prior merged values instead of resetting to defaults).
  * URL values win over `__init__` via truthy `or` for `arraysize`, `list_tables_page_size`, and `location`.
  * Credential keyword arguments win all-or-nothing over URL credentials via `_should_use_credentials_from_url()`.
  * `billing_project_id` defaults to `project_id`.
  * If `user_supplied_client` is true, `create_connect_args()` returns `([], {})` early—skipping client construction, `client.project` backfill, and `create_job_config()` (required because SQLAlchemy has not yet merged `connect_args` or inspected `creator=` / `pool=`; see `Why user_supplied_client=True Exists Today`).

* **Step 6 — Eager client and credential creation:**
  * `create_connect_args()` calls [`_helpers.create_bigquery_client()`](../../sqlalchemy_bigquery/_helpers.py) during `create_engine()`, passing `project_id=self.billing_project_id` and `location=self.location` (which forward to `bigquery.Client(project=project_id, location=location, ...)`).
  * Credentials load in order `credentials_path` > `credentials_base64` > `credentials_info` > `google.auth.default(scopes=SCOPES)`. All three explicit options load `service_account.Credentials` only; `credentials_base64` is decoded before checking `credentials_path`, so malformed `credentials_base64` raises an error even when `credentials_path` takes precedence. When `project_id` is omitted, an explicit `credentials.project_id` takes precedence over `GOOGLE_CLOUD_PROJECT`.
  * `SCOPES` hardcodes `bigquery`, `cloud-platform`, and `drive`.
  * `_normalize_client_options()` converts `google.api_core.client_options.ClientOptions | Mapping | None` into a fresh `ClientOptions` copy (raising `TypeError` on other types and `ValueError` on unknown dict keys) *after* credentials are constructed.
  * `google_client_info()` sets `user_agent="sqlalchemy/<sqlalchemy.__version__>"`.
  * `create_bigquery_client()` also accepts two unwired internal parameters (`user_agent`, misannotated `Optional[ClientInfo]` though `google_client_info()` expects `Optional[str]`, and `default_query_job_config`); `create_connect_args()` passes neither.

* **Step 7 — Default `QueryJobConfig` assembly:**
  * `create_connect_args()` backfills `self.project_id` and `self.billing_project_id` from `client.project` so explicit credentials beat ambient Application Default Credentials (ADC) when the URL omits a host.
  * It then sets `client.default_query_job_config = self.create_job_config(provided_job_config)`, where `provided_job_config` is the `QueryJobConfig` (or `None`) returned by `parse_url()`.
  * `create_job_config()` populates `default_dataset` from `project_id` and `dataset_id`. When `project_id != billing_project_id`, it overwrites `job_config.connection_properties` with `[ConnectionProperty(key="dataset_project_id", value=project_id)]`.
  * If `dataset_id` is set and `project_id` is still falsy, it calls `google.auth.default()` without `scopes` to obtain a default project ID for `default_dataset`.
  * Finally, it returns `([], {"client": client})`.

* **Step 8 — Post-creation URL redaction:**
  * After `create_connect_args()` succeeds, `BigQueryDialect.engine_created(engine)` wraps `engine.url` in `_CredentialsHidingURL` when `"credentials_base64"` is in `engine.url.query`, masking that query parameter inside `render_as_string(hide_password=True)`.

#### Phase 3: First Checkout (Lazy)

* **Step 9 — `connect_args` merge and `dbapi.connect()`:**
  * SQLAlchemy merges `connect_args` onto `cparams` (overriding matching keys) and calls [`dbapi.connect()`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) with `(client=None, bqstorage_client=None, prefer_bqstorage_client=True)`.
  * Passing `client` sets `Connection._owns_client = False`, so `Connection.close()` and `engine.dispose()` never close the shared `bigquery.Client`. Because `cparams` is captured at engine creation, `engine.dispose()` after `os.fork()` reuses the same client; `create_engine()` must run after `os.fork()`.
  * If `prefer_bqstorage_client=False`, any caller-supplied `bqstorage_client` is silently discarded and no Storage client is created. When `prefer_bqstorage_client=True` and `bqstorage_client` is `None`, each `Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`; if a client is returned, `Connection` owns it and closes its transport and gRPC channel on `Connection.close()` (otherwise, if `google-cloud-bigquery-storage` is missing/outdated or a custom endpoint blocks creation, it emits a `UserWarning` and falls back to REST). When `prefer_bqstorage_client=True` and a caller passes `bqstorage_client`, `Connection` still validates the installed Storage dependency and never closes the caller-supplied client.
  * Reflection reads `connection.connection._client` alongside `self.project_id`, `self.dataset_id`, and `self.list_tables_page_size`.

#### Phase 4: Execution Time

* **Step 10 — Cursor creation and execution:**
  * `BigQueryExecutionContext.create_cursor()` sets `cursor.arraysize = self.dialect.arraysize` only when truthy.
  * `BigQueryDialect.do_execute()` forwards truthy `context.execution_options.get("job_config")` to `cursor.execute()`. Neither `do_execute_no_params()` (used for parameterless execution) nor `do_executemany()` is overridden, and `dbapi.Cursor.executemany()` does not accept `job_config`, so those paths drop `execution_options["job_config"]`.
  * Un-overridden dialect methods include `get_pool_class` (and `get_dialect_pool_class` in SQLAlchemy 2.0+), `connect`, `on_connect`, `on_connect_url`, `initialize`, `do_ping`, `is_disconnect`, `do_begin`, `do_commit`, `do_close`, `get_isolation_level`, and `set_isolation_level`. The `is_async` boolean class attribute also stays at its default `False`.

#### Traces of Two Implemented Parameters

Neither `location` nor `client_options` enforces the target fail-fast cross-channel rule yet (`_normalize_client_options()` is the closest precedent for keyword-only client configuration):

* **`location` (URL + keyword argument):** `create_engine("bigquery://p?location=EU", location="US")` -> `BigQueryDialect.__init__` stores `self.location = "US"` -> `parse_url()` returns `"EU"` -> `create_connect_args()` computes `location or self.location` (`"EU"` wins silently; `?location=` falls back to `"US"`) -> passed to `create_bigquery_client(location="EU")` -> `bigquery.Client(location="EU")`.
* **`client_options` (keyword argument only):** `create_engine("bigquery://p", client_options={"universe_domain": "..."})` -> `BigQueryDialect.__init__` stores `self.client_options` -> `parse_url()` ignores `?client_options=...` -> `create_connect_args()` forwards `self.client_options` -> `_normalize_client_options()` validates and copies -> `bigquery.Client(client_options=...)`.

### Parameter & Precedence Reference (Current Behavior)

#### Connection and Client Parameters

*Note:* Keyword-only parameters and unrecognized keys are silently ignored if passed in the URL query string.

| Parameter | Accepted channel(s) | Default | Precedence / parsing | Consumed by | With `user_supplied_client=True` |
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
| `user_supplied_client` | URL query only | `False` | `.lower() == "true"` (unlike `parse_boolean()`, which accepts only `"true"`/`"false"` case-insensitively and raises `ValueError` on other strings; `"1"`/`"yes"` become `False`) | `create_connect_args` | Triggers early `([], {})` return |
| `client` | `connect_args` | `None` | Overwrites `cparams["client"]` | `dbapi.connect` | Passed to `dbapi.connect()` |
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
| Unknown keys | Silently ignored (including typos and `?credentials_info=...`); because `query` remains non-empty, `parse_url()` returns an empty `QueryJobConfig()` instead of `None`. |

#### Known Quirks, Silent Drops, and Telemetry

* **`client_options.scopes` is ignored:** `SCOPES` hardcodes `bigquery`, `cloud-platform`, and `drive` (whereas [`Client.SCOPE`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) is `cloud-platform` only). Because `create_bigquery_client()` always passes pre-scoped `credentials` into `bigquery.Client()`, those scopes remain untouched. Passing `credentials_file` or `api_key` inside `client_options` raises `google.api_core.exceptions.DuplicateCredentialArgs` (even with ADC, because ADC is already resolved); `client_options.quota_project_id` is applied to the credentials.
* **`user_supplied_client` mismatches:** Setting `user_supplied_client=True` without `connect_args={"client": ...}` (and without `creator=` or `pool=`) makes `dbapi.connect()` build a bare `bigquery.Client()` per connection (`_owns_client = True`, `Client.SCOPE`, no `sqlalchemy/` user agent). Passing `connect_args={"client": ...}`, `creator=`, or `pool=` without `user_supplied_client=True` still eagerly builds and authenticates a throwaway `bigquery.Client`, then drops it without closing.
* **Repeated URL query keys:** SQLAlchemy stores repeated keys (for example, `?k=a&k=b`) as a `tuple`; `parse_url()` expects `str` and raises `AttributeError` or `TypeError` (or forwards a raw `tuple`).
* **`_CredentialsHidingURL` limits:** Runs after `create_connect_args()`, so errors during `create_connect_args()` see an unwrapped `URL`. It does not wrap `make_url()`, a caller's own `URL` object, `create_pool_from_url()`, or `dialect.credentials_base64` (and the raw string stays in `engine.url.query["credentials_base64"]`). Standard `URL` mutators (`set()`, `update_query_*()`, `difference_update_query()`) and `pickle` preserve `_CredentialsHidingURL` without leaking `credentials_base64` in `repr()` (verified live on SQLAlchemy `1.4.41`, `2.0.59`, and `2.1.10`).
* **Telemetry and diagnostics:** `google_client_info()` sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__` (scheduled to be added early in `1.x` under `Migration Stage 1b`—independently of `ParsedURL`—so BigQuery API telemetry identifies active `sqlalchemy-bigquery` versions and customers for pre-`2.0.0` notifications). Because `dbapi.Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`, auto-created `BigQueryReadClient` instances do not inherit the parent REST client's `sqlalchemy/` user agent or other `client_options` fields (only `universe_domain` is inherited): `google-cloud-bigquery` supplies its own default Storage `ClientInfo` (amended with its `legacy-gcb/... pandas-gbq/...` user agent), and falls back to REST with a `UserWarning` when a custom `api_endpoint` or `BIGQUERY_EMULATOR_HOST` is configured. None of the silent-drop or precedence-override paths in `sqlalchemy-bigquery` emit logs or warnings.
* **Unclosed reflection connections when passed an `Engine`:** `_get_table()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`, and `get_view_definition()` call `connection.connect()` when given an `Engine` without closing the checked-out connection.
* **In-place `QueryJobConfig` mutation:** `dbapi.Cursor._execute()` assigns `query_parameters` directly onto a truthy `job_config` passed through `execution_options["job_config"]`, mutating shared `QueryJobConfig` instances in place.

---

### Phased Migration Roadmap: Lazy `create_engine()` and Conventional Pooling

> **Proposed — not implemented yet.** Do not treat this section as current behavior or drift. As each PR below ships, update the current-behavior sections and `Tracked Source Files & Maintenance` in the same PR, and remove graduated stage entries.

#### Distinguishing SQLAlchemy's Three `connect` Hooks

The migration relies on the separation between three SQLAlchemy hooks that are easy to conflate:

| Hook | Owner | When SQLAlchemy invokes it | Role in target lazy design |
| :--- | :--- | :--- | :--- |
| `BigQueryDialect.create_connect_args(url)` | `sqlalchemy-bigquery` | Once inside `create_engine()`, **before** `connect_args`, `creator=`, or `pool=` are read. | Pure zero-I/O parsing, structural validation, and config snapshotting; returns `([], {})`. |
| `DialectEvents.do_connect` | User event listener | On each new DB-API connection checkout, **before** `BigQueryDialect.connect()`. | Receives opaque `cargs`/`cparams` (containing user `connect_args`); may inject `cparams["client"]` or return a connection directly. |
| `BigQueryDialect.connect(*cargs, **cparams)` | `sqlalchemy-bigquery` | On each new pooled DB-API connection checkout (unless bypassed by `creator=`, `pool=`, or a `do_connect` listener returning a connection). | Detects caller-supplied `client`, checks option compatibility, lazily builds one dialect-owned `bigquery.Client` per `dbapi.Connection` when absent, and delegates to `super().connect(...)`. |

#### Target Five-Phase Call Flow (After Migration Stage 1c)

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
    Dialect->>Dialect: parse_url(url), eager structural validation, snapshot config
    Dialect-->>SA: ([], {})
    SA->>Dialect: engine_created(engine)

    Note over Caller,BQ: Phase 3 - Pooled Checkout (lazy, per pooled DB-API connection)
    Caller->>SA: engine.connect()
    SA->>Dialect: connect(*cargs, **cparams merged with connect_args)
    alt Caller supplied client in cargs[0] or cparams["client"]
        Dialect->>Dialect: Reject new conflicts (ValueError); warn legacy conflicts (Stage 1) or error (Stage 2)
        Dialect->>BQ: super().connect(*cargs, **cparams)
    else Dialect builds client
        Dialect->>BQ: create_bigquery_client() -> per-connection Client + cloned QueryJobConfig
        Dialect->>BQ: super().connect(*cargs, client=client, **cparams)
        Dialect->>Dialect: Register dbapi_conn -> client in module WeakKeyDictionary
    end
    BQ->>BQ: Create BigQueryReadClient if enabled

    Note over Caller,BQ: Phase 4 - Execution Time (unchanged; reflection falls back to client.project)

    Note over Caller,BQ: Phase 5 - Teardown (NullPool return, pool_recycle, overflow, engine.dispose)
    Caller->>SA: conn.close() / engine.dispose()
    SA->>Dialect: do_close(dbapi_connection)
    Dialect->>BQ: super().do_close(dbapi_connection)
    Dialect->>BQ: Close owned Client in finally (never closes caller-supplied Client)
```

#### Cross-Design Merge Sequence

Migration Stage 1 lands in five small, independently revertible PRs (`1a`–`1e`) **after** Rollout Phase 0b (`ParsedURL`) and **before** Rollout Phase 1 of [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), so OAuth scopes ships directly on lazy `BigQueryDialect.connect()` without recommending `?user_supplied_client=true`:

| Order | Milestone | Repo / Design Owner | Scope Summary |
| :--- | :--- | :--- | :--- |
| 1 | Rollout Phase 0b (`ParsedURL`) | [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Convert `parse_url()` from positional 9-tuple to frozen `ParsedURL` dataclass. *(Rollout Phase 0a is independent and can merge any time before Scopes Phase 1.)* |
| 2 | **Migration Stage 1a** | This design (`1.x`) | Fix the 5 unclosed `Engine` reflection checkouts; decouple `project_id` / `billing_project_id` fallback in reflection and `create_job_config()` (cloning `provided_config`); pop all 11 `QueryJobConfig` keys in `parse_url()` and record explicit URL job-config keys, unknown keys, and `user_supplied_client` presence on `ParsedURL`. |
| 3 | **Migration Stage 1b** | This design (`1.x`) | Create `sqlalchemy_bigquery/exceptions.py` (with dedicated `FutureWarning` subclasses), add Python 3.11-compatible `_helpers._find_caller_stacklevel()`, add `Exceptions` to `docs/reference.rst`, and include `sqlalchemy_bigquery.__version__` in `_helpers.google_client_info()` so BigQuery API telemetry identifies active customers and versions for pre-`2.0.0` notifications. *(Independent of Phase 0b / Stage 1a; can merge first to start version attribution immediately.)* |
| 4 | **Migration Stage 1c** | This design (`1.x`) | Move `bigquery.Client` creation out of `create_connect_args()` (`([], {})`, eager zero-I/O `client_options` normalization and `credentials_info` copy) into `BigQueryDialect.connect()`, add `BigQueryDialect.do_close()` ownership teardown, and emit `UserSuppliedClientFutureWarning` whenever `"user_supplied_client"` is in `url.query`. |
| 5 | **Migration Stage 1d** | This design (`1.x`) | Emit `UnknownQueryParameterFutureWarning` in `parse_url()` when unrecognized query keys remain in `url.query`. |
| 6 | **Migration Stage 1e** | This design (`1.x`) | Emit `ClientOptionConflictFutureWarning` in `BigQueryDialect.connect()` (deduplicated per dialect instance) when legacy incompatible options are combined with a caller-supplied client. |
| 7 | Rollout Phase 1 (OAuth Scopes) | [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Add `DefaultScopesFutureWarning` to `sqlalchemy_bigquery.exceptions`, honor `client_options.scopes` and `?scopes=...`, and raise `ValueError` immediately in `BigQueryDialect.connect()` when `scopes` is combined with a caller-supplied client. |
| 8 | **Migration Stage 2** + Scopes Phase 2 | `2.0.0` (both designs) | Remove `user_supplied_client` (raising `ValueError` with migration guidance), reject unknown URL query keys with `ValueError`, promote Stage 1e warnings to `ValueError`, and narrow default scopes to `cloud-platform`. |

#### Architectural Contracts for Migration Stage 1 (`1.x`)

##### 1. Zero-I/O `create_connect_args(url)` and Dialect State Separation

* **Pure parsing in `parse_url()` (Stage 1a):** Switch all 11 `QueryJobConfig` branches in [`parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) from `query[key]` to `query.pop(key)` so any leftover entries in `query` are strictly unrecognized keys. Extend frozen `ParsedURL` with:
  * `url_job_config_keys: tuple[str, ...] = ()` — sorted names of recognized `QueryJobConfig` query keys actually provided in the URL (distinguishing explicit URL job-config keys from an empty `QueryJobConfig()` created solely because `dataset_id` was set).
  * `unknown_query_keys: tuple[str, ...] = ()` — sorted names of unrecognized query keys left over in `query`.
  * `user_supplied_client_present: bool = False` — `True` whenever `"user_supplied_client"` appeared in `url.query`, regardless of value (including `"false"`, invalid strings, or repeated-key `tuple`s, which must not crash `.lower()`).
* **Eager structural validation and immutable snapshotting (Stage 1c):** `BigQueryDialect.__init__` stores immutable initial keyword values (such as `_init_billing_project_id`, `_init_location`, `_init_arraysize`, `_init_list_tables_page_size`, `_init_credentials_path`, `_init_credentials_info`, `_init_credentials_base64`, `_init_client_options`) and default empty parsed state so direct `BigQueryDialect().connect()` works without `AttributeError`. `create_connect_args(url)` runs with zero filesystem or network I/O:
  1. Calls `parse_url(url)` (which raises on malformed URL syntax and emits Stage 1c/1d warnings).
  2. Calls `normalize_client_options(self._init_client_options)` eagerly (failing fast at `create_engine()` on malformed `client_options` types or unknown keys, and snapshotting a copy so post-`create_engine()` caller dict mutations cannot alter future connections).
  3. Shallow-copies `self._init_credentials_info` (if a `Mapping`) so post-`create_engine()` dict mutations cannot alter future connections.
  4. Recomputes merged settings cleanly from original `_init_*` values plus `parsed` (so repeated `create_connect_args()` calls do not carry stale state from prior URLs), commits them atomically onto `self` only after all validation succeeds, and returns `([], {})`. `cparams` is treated as an opaque internal dialect-to-DBAPI contract.

##### 2. Decoupled `project_id` Fallback, Reflection Checkout Fix, and Thread-Safe `create_job_config()` (Stage 1a)

* **Reflection checkout leak fix:** In `_get_table()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`, and `get_view_definition()`, replace unclosed `connection = connection.connect()` calls when passed an `Engine` with `with connection.connect() as conn:`. Without this fix, per-connection `bigquery.Client` creation leaks a full client, HTTP session, and gRPC channel per `Engine`-based reflection call and exhausts `QueuePool`.
* **Decoupled hostless project fallback:** `self.project_id` holds only the URL host (`None` on hostless URLs); `create_connect_args()` no longer backfills `self.project_id` or `self.billing_project_id` from a `bigquery.Client`.
  * `_get_table()`, `_get_table_or_view_names()`, and `get_schema_names()` pass `self.project_id or client.project` (preserving remote-dataset reflection when `project_id != billing_project_id`, fixing hostless reflection with `connect_args={"client": my_client}`, and avoiding `Dataset("None.mydataset")` in [`fauxdbi.py`](../../tests/unit/fauxdbi.py)).
* **Thread-safe `create_job_config(self, provided_config, client_project=None)`:**
  * Keep `client_project=None` optional so direct 1-argument callers (including `test_create_job_config_falls_back_to_auth_default_when_project_unset`) stay compatible.
  * Resolve `effective_project = self.project_id or client_project` and `effective_billing = self._init_billing_project_id or effective_project` before comparing `effective_project != effective_billing`, preventing spurious `ConnectionProperty("dataset_project_id", None)` on hostless URLs (including `bigquery:///ds` with explicit `billing_project_id`).
  * Clone `provided_config` via `copy.deepcopy(provided_config)` before mutating `connection_properties` or `default_dataset`, preventing concurrent `QueuePool` threads calling `BigQueryDialect.connect()` from racing on a shared parsed `QueryJobConfig`.

##### 3. Lazy `BigQueryDialect.connect()` and Ownership Teardown in `BigQueryDialect.do_close()` (Stage 1c)

* **Caller-supplied client detection:** `google.cloud.bigquery.dbapi.connect(client=None, bqstorage_client=None, prefer_bqstorage_client=True)` accepts `client` positionally or by keyword. `BigQueryDialect.connect(self, *cargs, **cparams)` checks:
  * Positional `client`: `len(cargs) >= 1 and cargs[0] is not None`.
  * Keyword `client`: `cparams.get("client") is not None`.
  * `connect_args={"client": None}` (when no positional `client` is present) is treated as **no caller-supplied client**: copy `cparams` without `"client"` before passing `client=dialect_client` (never mutating caller dicts and avoiding `TypeError: got multiple values for argument 'client'`).
* **Delegating through `super().connect()`:** Always delegate to `super().connect(*cargs, **cparams)` rather than calling `dbapi.connect()` directly, preserving `create_engine(..., module=...)` and `self.loaded_dbapi` (and continuing to work on SQLAlchemy 1.4's `self.dbapi` until end-of-life SQLAlchemy 1.4 support is dropped in `b/598317359`).
* **Legacy `?user_supplied_client=true` skip preserved in `1.x`:** When no caller-supplied client is present and `self._user_supplied_client` is `True`, delegate directly to `super().connect(*cargs, **cparams)` without building a dialect client. This preserves legacy bare `bigquery.Client()` behavior during `1.x` for any caller passing `?user_supplied_client=true` *without* `connect_args={"client": ...}`, while emitting `UserSuppliedClientFutureWarning` in `parse_url()`.
* **Per-connection client construction and error safety:** When the dialect constructs a `bigquery.Client`:
  1. Call `_helpers.create_bigquery_client(...)` using the snapshotted config (with `project_id=self._effective_billing_project_id`).
  2. Inside `try:`, attach `client.default_query_job_config = self.create_job_config(self._provided_job_config, client_project=client.project)` and call `dbapi_conn = super().connect(*cargs, client=client, **connect_kwargs)`.
  3. On `except BaseException:`, call `client.close()` before re-raising so failed checkouts (such as invalid `connect_args` keys, Storage validation errors, or `-W error` exceptions) never leak HTTP sessions.
* **Module-level ownership tracking and `do_close()`:**
  * Because `dbapi.Connection.__init__` sets `_owns_client = False` whenever `client is not None`, track dialect-owned connections in a module-level `_DIALECT_OWNED_CLIENTS: weakref.WeakKeyDictionary[Any, bigquery.Client]` guarded by a narrow `_OWNED_CLIENTS_LOCK = threading.Lock()` (held only during dict lookup/insert/pop, never across I/O).
  * Storing ownership at module level (rather than on `self`) prevents client leaks when `create_engine(..., pool=existing_pool)` reassigns `pool._dialect` on a pool created by `create_pool_from_url()`.
  * Register `os.register_at_fork(after_in_child=...)` (when available on POSIX) to reset `_OWNED_CLIENTS_LOCK` and clear inherited parent entries in child processes, avoiding post-fork lock deadlocks or closing parent sockets in a forked child.
  * If a custom `module=` returns a non-weakrefable connection object (`TypeError` on `WeakKeyDictionary` insert), track by `id(dbapi_conn)` fallback (or skip registration safely without crashing).
  * In `BigQueryDialect.do_close(self, dbapi_connection)` (also invoked by SQLAlchemy 2.x `do_terminate()`): pop `owned_client` idempotently under `_OWNED_CLIENTS_LOCK`, then execute `try: super().do_close(dbapi_connection) finally: if owned_client is not None: owned_client.close()`. This guarantees:
    * Caller-supplied clients (`connect_args={"client": ...}`) and foreign connections (`creator=`, `pool=`, `DialectEvents.do_connect` returning a connection) are never closed by `do_close()`.
    * A failure closing `BigQueryReadClient` in `super().do_close()` cannot skip closing the dialect-owned REST `bigquery.Client`.
    * Double-close is a safe no-op.
* **Pooling and fork boundaries:**
  * Each pooled `dbapi.Connection` owns its own `bigquery.Client` and credentials—there is no dialect-level client or credential cache. Callers using `NullPool` open and close a fresh `bigquery.Client` per checkout; callers wanting token and session reuse use SQLAlchemy's default `QueuePool`, `StaticPool`, or `connect_args={"client": shared_client}`.
  * `os.fork()` is safe when `create_engine()` runs before fork and `engine.connect()` runs after fork. If a parent process connects *before* forking with `google-cloud-bigquery-storage` installed, `grpcio` remains fork-unsafe even with `engine.dispose(close=False)`.
  * Known limit: calling `conn.detach()` followed by raw `dbapi_conn.close()` bypasses `BigQueryDialect.do_close()`, leaving the dialect-owned `bigquery.Client` unclosed until upstream `google-cloud-bigquery` adds an explicit client-ownership option (see `Future Improvements`).

##### 4. Dedicated `FutureWarning` Subclasses, Telemetry, and Secret Redaction (Stages 1b–1e)

* **New public `sqlalchemy_bigquery.exceptions` module (Stage 1b):** Exported in `sqlalchemy_bigquery.__all__` and documented under `Exceptions` in [`docs/reference.rst`](../reference.rst), housing dedicated `FutureWarning` subclasses (visible by default and individually filterable under `-W error`) ahead of `DefaultScopesFutureWarning` in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md):
  * `UserSuppliedClientFutureWarning(FutureWarning)` — emitted in `parse_url()` whenever `"user_supplied_client"` is present in `url.query` (any value, including `"false"` or repeated-key `tuple`), advising callers to remove it on `sqlalchemy-bigquery >= <Stage 1c version>` and pass `connect_args={"client": ...}` directly.
  * `UnknownQueryParameterFutureWarning(FutureWarning)` — emitted in `parse_url()` (Stage 1d) when `unknown_query_keys` is non-empty, listing only sorted key names (bounded/sanitized, never echoing `url` or query values, because `parse_url()` runs before `engine_created()` wraps `engine.url` in `_CredentialsHidingURL`).
  * `ClientOptionConflictFutureWarning(FutureWarning)` — emitted in `BigQueryDialect.connect()` (Stage 1e) when a caller-supplied client is combined with legacy incompatible options, deduplicated to once per `BigQueryDialect` instance (avoiding per-checkout warning spam under `QueuePool` overflow or `NullPool`) and naming only the conflicting option keys and remediation (since `stacklevel` points at `engine.connect()` rather than `create_engine()`).
* **Shared `stacklevel` helper and user agent (Stage 1b):** Add Python 3.11-compatible `_helpers._find_caller_stacklevel()` (skipping `sqlalchemy_bigquery`, `sqlalchemy` except `sqlalchemy.testing`, and `alembic` frames) and append `sqlalchemy_bigquery/<version>` to `_helpers.google_client_info()` early in `1.x` (independently of `ParsedURL` or Stage 1a) so BigQuery API telemetry identifies active `sqlalchemy-bigquery` users and package versions for pre-`2.0.0` customer notifications as well as distinguishing pre-lazy and post-lazy releases.

##### 5. Complete Parameter Compatibility Matrix with `connect_args={"client": ...}`

| Category | Parameters | Stage 1 (`1.x`) behavior with `connect_args={"client": ...}` | Stage 2 (`2.0.0`) behavior with `connect_args={"client": ...}` |
| :--- | :--- | :--- | :--- |
| **Compatible (honored)** | `project_id` (URL host), `dataset_id` (URL database — **reflection only**, not attached as `client.default_query_job_config.default_dataset`), `arraysize`, `list_tables_page_size`, `bqstorage_client`, `prefer_bqstorage_client`, `execution_options["job_config"]` | Allowed (no warning or error). Reflection falls back to `client.project` when URL host is omitted. | Allowed (no warning or error). |
| **Legacy incompatible** | Truthy `location`, truthy `credentials_path` / `credentials_info` / `credentials_base64`, explicit `__init__` `billing_project_id`, non-empty `client_options` (any non-`None` field other than `scopes`), explicit URL `QueryJobConfig` keys (`parsed.url_job_config_keys`) | Emits `ClientOptionConflictFutureWarning` once per `BigQueryDialect` instance in `BigQueryDialect.connect()` before `super().connect()`, naming the offending option keys. | Raises `ValueError` in `BigQueryDialect.connect()` before `super().connect()`. |
| **New incompatible** | `scopes` (`?scopes=...` or `client_options.scopes` from [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)), plus any future client-construction options | Raises `ValueError` immediately in `BigQueryDialect.connect()` before any `ClientOptionConflictFutureWarning` or `super().connect()`. | Raises `ValueError` in `BigQueryDialect.connect()`. |
| **Falsy / empty values** | `location=""`, `credentials_path=""`, `credentials_info={}`, `credentials_base64=""`, `billing_project_id=""`, `client_options={}`, `ClientOptions()`, `client_options={"scopes": None}` | Treated as unset (no warning or error). | Treated as unset (no warning or error). |

* **Check precedence in `BigQueryDialect.connect()`:** When a caller-supplied client is present, check (1) new incompatible options (`ValueError`) first, (2) legacy incompatible options (`ClientOptionConflictFutureWarning` in Stage 1; `ValueError` in Stage 2) second, and (3) `super().connect(*cargs, **cparams)` third—preventing resource leaks under `-W error`.
* **`creator=` and `pool=` boundary:** Custom `creator=` and `pool=` bypass `BigQueryDialect.connect()`, so no dialect client is constructed and connect-time compatibility checks do not fire on those paths.

#### Migration Stage 2 (`2.0.0`) Cutover Contract

* **Remove `user_supplied_client`:** Delete the legacy `if self._user_supplied_client:` skip in `BigQueryDialect.connect()` and reject `"user_supplied_client"` in `parse_url()` with a dedicated `ValueError` instructing callers to remove it and pass `connect_args={"client": ...}` directly.
* **Reject unrecognized URL query keys:** Replace `UnknownQueryParameterFutureWarning` in `parse_url()` with `ValueError` (reporting only sorted unknown key names, never `url` or query values).
* **Promote legacy `connect_args={"client": ...}` conflicts to errors:** Replace `ClientOptionConflictFutureWarning` in `BigQueryDialect.connect()` with `ValueError` (reporting only offending option names).
* **Warning class retention:** Decide during `2.0.0` release planning whether to keep the retired `FutureWarning` subclasses in `sqlalchemy_bigquery.exceptions` as unused compatibility stubs (avoiding `ImportError` in user `warnings.filterwarnings` lines) or remove them in `2.0.0`.

---

### Short-Term Recommendations & Design Goals

> **Proposed — not implemented yet.** Do not treat rows below as current behavior or drift. Scope: small, additive, or non-breaking changes outside the lazy-lifecycle roadmap above, plus general design goals for new parameters.

| Recommendation / Goal | Impacted file / symbol | Notes |
| :--- | :--- | :--- |
| Fail fast on conflicting multi-channel values for **new** parameters | `parse_url`, `BigQueryDialect.create_connect_args`, `BigQueryDialect.connect` | General direction: when a new parameter is accepted across more than one of URL, keyword arguments, and `client_options`, check the other channels and raise `ValueError` on conflict; when incompatible with `connect_args={"client": ...}`, raise `ValueError` in `BigQueryDialect.connect()`. |
| Fix `user_agent` annotation and docstring | `_helpers.create_bigquery_client` | Change `Optional[ClientInfo]` to `Optional[str]` to match `google_client_info()`. |
| Reject repeated URL query keys with `ValueError` | `parse_url` | Replace accidental `AttributeError`/`TypeError` on `tuple` values with a clear `ValueError` (already planned for `scopes` in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) and guarded for `user_supplied_client` in Migration Stage 1a). |
| Audit unscoped `google.auth.default()` fallback | `BigQueryDialect.create_job_config` | Check whether the `google.auth.default()` fallback when `project_id` is falsy is reachable and should pass `scopes` (commented in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) Rollout Phase 1). |
| Document missing connection parameters in `README.rst` | `README.rst`, `docs/README.rst` | Add `billing_project_id`, `client_options`, `credentials_base64` keyword argument, and `connect_args` (`bqstorage_client`, `prefer_bqstorage_client`), alongside Migration Stage 1 pooling and `connect_args={"client": ...}` updates. |
| Fix stale internal doc metadata | `docs/conf.py` | Fix `docs/conf.py`'s legacy `github_repo` (`python-bigquery-sqlalchemy`). |
| Remove test-only `bigquery.bigquery` registration | `tests/conftest.py` | Single line; appears redundant now that `provision._bigquery_generate_driver_url()` maps driver `bigquery` back to `bigquery`. Verify with `nox -s compliance` (SQLAlchemy's upstream dialect compliance suite; requires `GOOGLE_APPLICATION_CREDENTIALS`) before removing, and delete its mention from this document in the same PR. |

*(Items previously listed here—warning on unknown URL query keys and adding `sqlalchemy_bigquery.__version__` to `google_client_info()`—are now scheduled in `Phased Migration Roadmap` Stages 1b and 1d.)*

### Longer-Term Cleanup & Potentially Applicable Unsupported Features

> **Proposed — not implemented yet.** Do not treat rows below as current behavior or drift. Scope: breaking changes, deprecations, architectural refactors, or potentially applicable unsupported SQLAlchemy features outside the active lazy-lifecycle and OAuth-scopes designs. Move an item to a separate design document or GitHub issue when active, and delete its row in the same PR that ships it.

| Item | Impacted area | Notes |
| :--- | :--- | :--- |
| Migrate **existing** parameters to fail-fast cross-channel checks | `create_connect_args`, `_should_use_credentials_from_url` | General direction only; requires a phased rollout, customer notifications, and a separate design (notably `credentials_*`, where [`googleapis/google-cloud-python#19561`](https://github.com/googleapis/google-cloud-python/pull/19561) explicitly tests keyword arguments overriding URL credentials, and `arraysize`/`location`/`list_tables_page_size`, where URL currently wins). |
| Replace `or` with `is not None` for numeric/string URL overrides | `create_connect_args` | Prevents `?arraysize=0` or `?location=` from silently falling back; breaking for callers relying on empty-string fallback. |
| Support additional JSON credential types and `Credentials` objects | `_helpers.create_bigquery_client` | Needs a separate design. Switching explicit `credentials_*` parameters from `service_account.Credentials` to `google.auth.load_credentials_from_file()` / `load_credentials_from_dict()` (or accepting arbitrary `google.auth.credentials.Credentials`) would support authorized-user and external-account JSON, but requires security review because external-account JSON can reference arbitrary URLs or local files. |
| Fail fast on unsupported URL slots (`username`, `password`, `port`) | `parse_url` | Currently silently ignored with no active defect reported; warn first and consider raising `ValueError` in a future major release (breaking for generic URL builders or callers passing placeholder credentials; `tests/unit/test_engine.py` uses `user:pa55word@` to test masking). |
| `create_pool_from_url()` URL redaction & `engine_from_config()` scalar coercion | `BigQueryDialect`, `_CredentialsHidingURL` | Audit `engine_config_types` for `.ini` scalar values (`arraysize`, `list_tables_page_size`) and confirm `create_pool_from_url()` URL-redaction expectations (eager throwaway client creation under `creator=` / `pool=` is resolved by Migration Stage 1c). |
| Upstream `google-cloud-bigquery` client teardown improvements | `google-cloud-bigquery` (`Client.close`, `dbapi.Connection`) | Two optional sibling-package improvements: (1) guard `bigquery.Client.close()` on `self._http_internal is not None` so closing an unused client does not lazily instantiate an `AuthorizedSession`; (2) add an ownership option to `dbapi.connect()` so `Connection.close()` handles dialect-owned client teardown even after `Connection.detach()`. |
| Drop `BigQueryDialect.dbapi()` | `BigQueryDialect` | Remove when end-of-life SQLAlchemy 1.4 support is dropped from `setup.py` (`b/598317359`). |
| Async engine support (`create_async_engine()`) | `BigQueryDialect`, DB-API | Re-evaluate only if an async BigQuery DB-API exists. |

*(Items previously listed here—deferring `bigquery.Client` creation out of `create_connect_args()`, replacing `parse_url()`'s 9-tuple, aligning/retiring `user_supplied_client`, rejecting unknown URL query keys, and resetting `create_connect_args()` state cleanly across repeated calls—are now covered by `Phased Migration Roadmap` and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) Rollout Phase 0b.)*

### Tracked Source Files & Maintenance

Run drift checks periodically and on PRs touching any file below, the `sqlalchemy` version range in `setup.py`, or SQLAlchemy minor/major bumps. Only currently implemented symbols belong in this table; add new symbols (`sqlalchemy_bigquery/exceptions.py`, `ParsedURL`, `BigQueryDialect.connect`, `BigQueryDialect.do_close`) in the PRs that ship them. Notes in this document referencing `google-cloud-bigquery` or `google-cloud-core` reflect monorepo `HEAD` rather than the declared `google-cloud-bigquery>=3.20.1,<4.0.0` floor, and those sibling packages are excluded from this table to keep drift checks focused on the core modules owned here.

| File (relative to this document) | Tracked symbols (currently implemented) |
| :--- | :--- |
| [`../../setup.py`](../../setup.py) | `entry_points`, `install_requires`, `obsoletes` |
| [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) | `__all__`, optional `geography` import, `pybigquery` warning |
| [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | `BigQueryExecutionContext.create_cursor`, `_CredentialsHidingURL`, `BigQueryDialect.__init__`, `supports_statement_cache`, `dbapi`, `import_dbapi`, `create_job_config`, `do_execute`, `_should_use_credentials_from_url`, `create_connect_args`, `engine_created`, `do_rollback`, `dialect`, `SqlalchemyBigqueryImpl` |
| [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) | `parse_boolean`, `parse_url` |
| [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | `USER_AGENT_TEMPLATE`, `SCOPES`, `google_client_info`, `_normalize_client_options`, `create_bigquery_client` |

---

## Alternatives Considered

This section separates existing architecture choices (why `sqlalchemy-bigquery` keeps dialect kwargs and reuses `google.cloud.bigquery.dbapi`) from the alternatives evaluated while designing `Phased Migration Roadmap` (which adopts lazy `bigquery.Client` creation inside `BigQueryDialect.connect()`).

### Current Architecture Tradeoffs

#### Passing client options in `connect_args` instead of `BigQueryDialect.__init__`

* **Pros:** Matches SQLAlchemy's convention that complex, non-string driver options (dicts, objects, sequences) live in `connect_args` instead of `Dialect.__init__`, and works in integrations whose UI exposes only `url` and `connect_args`.
* **Cons:** [`dbapi.connect()`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) accepts only `client`, `bqstorage_client`, and `prefer_bqstorage_client` (requiring either a `google-cloud-bigquery` change or a custom `connect` wrapper in `sqlalchemy-bigquery`). In addition, SQLAlchemy merges `connect_args` onto `cparams` *after* `create_connect_args()` returns, overriding matching keys, so the dialect cannot detect URL-versus-`connect_args` conflicts inside `create_connect_args()`.
* **Reason for Rejection:** `BigQueryDialect.__init__` owns `client_options` (shipped in `1.19.0`) and `credentials_*` because the dialect constructs `bigquery.Client` itself, and keeping them there lets `create_connect_args()` validate both keyword arguments and URL query parameters eagerly with zero I/O.

#### Copying `google.cloud.bigquery.dbapi` into `sqlalchemy-bigquery`

* **Pros:** Lets `sqlalchemy-bigquery` evolve `dbapi.connect()` signatures and connection lifecycle without coordinating releases or minimum-version bumps of `google-cloud-bigquery`.
* **Cons:** `google.cloud.bigquery.dbapi` spans six modules (roughly 1,500 lines, plus its test suite to keep 100% branch coverage), is also imported by `bigquery-magics`, accesses internal `google-cloud-bigquery` helpers (such as `_ensure_bqstorage_client` and `_should_use_bqstorage`), and is a public General Availability (GA) module whose exception classes SQLAlchemy exposes via `exc.orig`.
* **Reason for Rejection:** Duplicating and maintaining all six modules carries higher version-skew and test-maintenance cost than overriding `BigQueryDialect.connect()` and `do_close()`.

#### Single input channel (URL query string only, or Python keyword arguments only)

* **Pros:** Eliminates cross-channel precedence rules and conflicting-value errors.
* **Cons:** A URL-only interface cannot pass complex Python objects (`ClientOptions`, `dict`, `bigquery.Client`) and pushes secrets like `credentials_base64` into connection strings. A keyword-only interface blocks string-only integrations (such as plain `alembic.ini` or URL-only BI tool configs).
* **Reason for Rejection:** `sqlalchemy-bigquery` supports both channels for a subset of options, restricting complex objects to keyword arguments and using `_CredentialsHidingURL` where secrets can appear in the URL.

### Phased Migration Alternatives Considered

#### Keep eager client creation in `1.x` with `weakref.ref(client)` replacement detection in `BigQueryDialect.connect()`, deferring lazy `create_engine()` to `2.0.0`

* **Pros:** Avoids any eager-to-lazy behavioral shift in `1.x` (preserving eager startup credential errors, keeping `DefaultScopesFutureWarning` at `create_engine()`, and avoiding `1.x` unit-test rewrites). Also allows keeping `?user_supplied_client=true` as a deprecated no-op in `2.x` before removing it in `3.0.0`.
* **Cons:** Leaves `create_engine()` eagerly hitting ambient Application Default Credentials and discarding a throwaway `bigquery.Client` whenever callers omit `?user_supplied_client=true`, keeps credential-free offline SQL generation (`sqlalchemy/sqlalchemy#7459`, `googleapis/google-cloud-python#15808`) broken until `2.0.0`, and forces [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) Rollout Phase 1 to recommend `?user_supplied_client=true` inside `DefaultScopesFutureWarning` only to deprecate that flag immediately afterward.
* **Reason for Rejection:** Deferring client creation into `BigQueryDialect.connect()` ahead of OAuth scopes Rollout Phase 1 solves both `connect_args={"client": ...}` conflicts and credential-free engine creation in `1.x` and lets `2.0.0` retire `user_supplied_client` cleanly alongside narrowing default scopes.

#### One lazily created shared `bigquery.Client` per `Engine` (or a dialect-level `Credentials` cache) instead of one `bigquery.Client` per pooled `dbapi.Connection`

* **Pros:** Avoids creating multiple `requests.Session` pools under `QueuePool` and avoids per-checkout credential loading and OAuth token exchanges under `NullPool` or `QueuePool` burst overflow.
* **Cons:** Overrides SQLAlchemy's user-configured pooling contract: a shared client cached on `BigQueryDialect` ignores `NullPool`, cannot be closed safely during `engine.dispose()` while another checked-out connection is running queries, prevents `pool_recycle` from reloading rotated `credentials_path` key files, and requires dialect-managed locking and PID/fork invalidation state.
* **Reason for Rejection:** Callers who want connection and token reuse should rely on SQLAlchemy's explicit pooling (`QueuePool` by default, or `StaticPool`) or pass `connect_args={"client": shared_client}`. Matching SQLAlchemy's one-driver-connection-per-pool-slot model keeps pooling predictable and avoids dialect-owned cache state.

#### Lazy client proxy in `cparams["client"]` plus lazy `@property` getters on `project_id`/`billing_project_id` in `1.x`, removed in `2.0.0`

* **Pros:** Preserves compatibility during `1.x` for callers reading attributes off `cparams["client"]` inside `DialectEvents.do_connect` or direct `dialect.create_connect_args()` calls, and for callers reading `engine.dialect.project_id` before `engine.connect()` on hostless URLs.
* **Cons:** `cparams` is an internal dialect-to-DBAPI handoff rather than a public API, and `dialect.project_id` is undocumented in `README.rst` and `docs/reference.rst`. A proxy introduces Python transparency quirks (dunder methods such as `with client:` bypass `__getattr__`, `type()` reveals the proxy, and `do_connect` listeners returning connections directly leave `conn.connection._client` wrapped), adds re-entrancy and 100%-branch-coverage overhead for a transitional shim, and still does not preserve eager startup auth errors.
* **Reason for Rejection:** Treating `cparams` as opaque and falling back to `client.project` inside reflection and `create_job_config()` eliminates the proxy and lazy properties completely.

#### Eager detection inside `create_engine()` via `connect_args=None` on `BigQueryDialect.__init__` or `engine.pool._creator` closure inspection in `engine_created()`

* **Pros:** Detects `connect_args={"client": ...}` conflicts eagerly during `create_engine()` rather than lazily on first `engine.connect()`.
* **Cons:** Accepting `connect_args=None` on `BigQueryDialect.__init__` hijacks a built-in SQLAlchemy `create_engine()` keyword by relying on SQLAlchemy's internal keyword-popping order (unprecedented in built-in dialects, altering `CreateEnginePlugin.handle_dialect_kwargs` and `create_mock_engine()`). Inspecting `engine.pool._creator` closures inside `engine_created()` couples directly to private SQLAlchemy internals, breaks on custom `creator=`/`pool=`, and still runs after eager client creation.
* **Reason for Rejection:** Both approaches depend on undocumented SQLAlchemy internals; overriding the public `BigQueryDialect.connect()` hook stays strictly within SQLAlchemy's supported dialect interface across 1.4 and 2.x.

#### Separate companion design document (`docs/designs/lazy-client-lifecycle.md`)

* **Pros:** Keeps `engine-and-connection-lifecycle.md` shorter and limited strictly to current runtime behavior, matching the pattern used by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* **Cons:** Splits the current engine/connection lifecycle map and the target SQLAlchemy-aligned lifecycle across two documents that touch the same methods, hooks, and tables.
* **Reason for Rejection:** Keeping the migration roadmap inline under a single quarantined `Proposed — not implemented yet.` section gives contributors one canonical map from today's eager lifecycle to the target lazy lifecycle, while preserving drift-check boundaries via explicit banners and current-only tracked symbols.

#### Coordinate client ownership inside `google.cloud.bigquery.dbapi.Connection` as a Stage 1 prerequisite

* **Pros:** Reuses `dbapi.Connection._owns_client` directly inside `Connection.close()`, avoiding dialect-side ownership tracking in `do_close()` and closing dialect-owned clients even after `Connection.detach()`.
* **Cons:** Requires modifying and releasing `google-cloud-bigquery` first and raising `sqlalchemy-bigquery`'s `google-cloud-bigquery>=3.20.1` minimum dependency floor before Migration Stage 1 can ship.
* **Reason for Rejection:** Module-level `WeakKeyDictionary` tracking in `BigQueryDialect.do_close()` ships immediately within `sqlalchemy-bigquery`'s existing dependency bounds. Upstream `dbapi.Connection` ownership support (and fixing `bigquery.Client.close()`'s eager `_http` instantiation) remains tracked as a non-blocking follow-up in `Longer-Term Cleanup`.

---

## Non-Functional Requirements

* **SQLAlchemy Conventions & Backward Compatibility:** Follow SQLAlchemy conventions (`create_engine()`, URL syntax, `connect_args`, `Pool`, and `Dialect` lifecycle contracts) across `sqlalchemy>=1.4.41,<3.0.0` (until EOL SQLAlchemy 1.4 is dropped in `b/598317359`). Ship deprecation notices using filterable `FutureWarning` subclasses in `1.x` before removing `user_supplied_client` or promoting legacy warnings to `ValueError` in `2.0.0`.
* **Security & Privacy:** Never embed real credentials or base64-encoded service account keys in this document or linked examples. Because `parse_url()` runs before `engine_created()` wraps `engine.url` in `_CredentialsHidingURL`, all new warnings and `ValueError` messages in `parse_url()` and `BigQueryDialect.connect()` must report option/parameter key names only—never `url`, query values, credential paths/payloads, or raw unbounded malformed keys. Never mutate caller `dict`, `MappingProxyType`, `ClientOptions`, or `list` inputs.
* **Performance & Resource Management:** `create_connect_args()` performs zero filesystem or network I/O. Dialect-owned `bigquery.Client` instances are closed deterministically on pool teardown (`BigQueryDialect.do_close()`) and on connect-time errors; shared `QueryJobConfig` instances are cloned before mutation so concurrent `QueuePool` checkouts are thread-safe.
* **Rollout & Rollback:** Split Migration Stage 1 into small, independently revertible PRs (`1a`–`1e`) ahead of [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) Rollout Phase 1, and document minimum version pins for callers who remove `?user_supplied_client=true`.
* **Test Coverage & Docs Checks:** Every PR must maintain 100% branch coverage as enforced by [`.coveragerc`](../../.coveragerc) (`nox -s cover`), pass `nox -s lint lint_setup_py`, pass `nox -s docs` (`sphinx-build -W`) and `nox -s docfx`, and keep `README.rst` and `docs/README.rst` byte-identical regular files (`100644`).

---

## Risks & Limits

* **Documentation drift and unowned sibling packages:** Automated drift checks are out of scope. Behavior in `google-cloud-core` is owned by `@googleapis/cloud-sdk-python-team` rather than `@googleapis/bigquery-team` in [`CODEOWNERS`](../../../../.github/CODEOWNERS), so changes there do not notify this package's owners. Mitigate with periodic and PR-triggered drift reviews against `Tracked Source Files & Maintenance`.
* **Monorepo HEAD versus dependency floor:** Notes describing `google-cloud-bigquery` and `google-cloud-core` reflect the checked-out monorepo revision rather than the declared `google-cloud-bigquery>=3.20.1,<4.0.0` floor in `setup.py`. Verify `bigquery.Client.close()` idempotency against the `3.20.1` constraint in `unit-3.11`.
* **1.x behavioral shifts from lazy per-connection creation:** Moving client creation from `create_connect_args()` to `BigQueryDialect.connect()` shifts credential/auth errors to first `engine.connect()`, stops populating `engine.dialect.project_id` on hostless URLs before connect, leaves `cparams` empty for `DialectEvents.do_connect` listeners expecting `cparams["client"]`, and causes `NullPool` checkouts (and `QueuePool` overflow connections) to build and close a fresh `bigquery.Client` per connection. Mitigate with explicit release notes, startup-probe guidance (`with engine.connect(): pass`), and pooling guidance (`QueuePool`, `StaticPool`, or `connect_args={"client": shared_client}`).
* **Multi-version span (`<=1.19.0` to `2.0.0`) and downgrade hazard:** Callers who drop `?user_supplied_client=true` after Stage 1c break if downgraded to `<=1.19.0` in environments without ambient ADC; libraries spanning both `<=1.19.0` and `2.0.0` without ADC cannot use a single static URL. Mitigate by documenting minimum version pins (`sqlalchemy-bigquery >= <Stage 1c version>`) in warnings, `README.rst`, and release notes.
* **Upstream `bigquery.Client.close()` eager `_http` instantiation:** On current `google-cloud-bigquery`, calling `client.close()` on a client that never sent an HTTP request lazily constructs `_http` (`AuthorizedSession`) just to close it. Mitigate via a follow-up fix in `google-cloud-bigquery`.
* **`Connection.detach()`, `creator=`/`pool=`, and post-connect `os.fork()` limits:** Detached raw connections bypass `BigQueryDialect.do_close()`, custom `creator=`/`pool=` bypass `BigQueryDialect.connect()` conflict checks, and post-connect `os.fork()` with `bqstorage` (`grpcio`) remains fork-unsafe. Document all three boundaries explicitly.
* **Existing runtime defects (prior to Stage 1 landing):** Unclosed shared `bigquery.Client` instances, over-broad default `SCOPES` (`drive`), ignored `client_options.scopes`, `credentials_base64` redaction limits (including unmasked `str(engine.url)` on SQLAlchemy 1.4), unclosed reflection connections when passed an `Engine` (fixed in Stage 1a), and in-place `QueryJobConfig` mutation in `dbapi.Cursor._execute()` are recorded under `Known Quirks, Silent Drops, and Telemetry`.

---

## Additional Resources

* SQLAlchemy 2.1 docs: [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) (also [2.0 Engine Configuration](https://docs.sqlalchemy.org/en/20/core/engines.html) and [1.4 Engine Configuration](https://docs.sqlalchemy.org/en/14/core/engines.html))
* Companion design: [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Offline SQL generation / credential-free `create_engine()` motivation: [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)
* Package end-user documentation: [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/reference.rst`](../reference.rst), and [`docs/alembic.rst`](../alembic.rst)
* Packaging and dependency metadata: [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt)
* BigQuery DB-API implementation (sibling package): [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py)

---

## Future Improvements

* **Upstream `google-cloud-bigquery` client teardown improvements:** Guard `bigquery.Client.close()` on `self._http_internal is not None`, and add an optional client-ownership flag on `dbapi.connect()` so `dbapi.Connection.close()` owns dialect-constructed client teardown even after `Connection.detach()`.
* **Drop EOL SQLAlchemy 1.4 support (`b/598317359`):** Remove `BigQueryDialect.dbapi()` and SQLAlchemy 1.4 compatibility branches once `setup.py` raises its lower bound to `sqlalchemy>=2.0`.
* **Optional `DEBUG` lifecycle logging:** Emit non-secret `logging.DEBUG` records on dialect client creation and close to correlate with SQLAlchemy's `echo_pool="debug"`.

---

## Detailed Implementation Plan

> **Proposed — not implemented yet.** Do not treat this section as current behavior or drift. Prerequisite ahead of Stage 1a: **Rollout Phase 0b (`ParsedURL` dataclass)** from [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md). Relative paths resolve from `docs/designs/engine-and-connection-lifecycle.md`; files not yet created are rendered in inline code.

### Target Files to Create/Modify

#### Migration Stage 1a PR — Reflection Leak Fix, Decoupled Project Fallback, Thread-Safe `create_job_config()`, and `parse_url()` Key Popping

##### 1. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Dialect reflection, job-config assembly, and `__init__` state preservation.
* **Proposed Changes:**
  * Store original `__init__` parameter values (`_init_arraysize`, `_init_credentials_path`, `_init_credentials_info`, `_init_credentials_base64`, `_init_billing_project_id`, `_init_location`, `_init_list_tables_page_size`, `_init_client_options`) alongside existing attributes so `create_connect_args()` can recompute cleanly without losing explicit `__init__` values (in particular keeping explicit `_init_billing_project_id` distinct from URL-derived `project_id`).
  * In `_get_table()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`, and `get_view_definition()`, wrap `Engine`-input checkouts in `with connection.connect() as conn:` so checked-out connections are returned to the pool instead of leaking.
  * In `_get_table()`, `_get_table_or_view_names()`, and `get_schema_names()`, pass `self.project_id or client.project` when resolving project IDs (preserving remote-dataset `project_id != billing_project_id` and enabling hostless reflection without eager `self.project_id` backfill).
  * Update `create_job_config(self, provided_config, client_project=None)` to `copy.deepcopy(provided_config)` before mutating `connection_properties` or `default_dataset`, and resolve `effective_project = self.project_id or client_project` and `effective_billing = self._init_billing_project_id or effective_project` before comparing `effective_project != effective_billing` (keeping the 1-argument signature backward-compatible).

##### 2. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Internal URL parser (`ParsedURL` and `parse_url()`).
* **Proposed Changes:**
  * Extend frozen `ParsedURL` with `url_job_config_keys: tuple[str, ...] = ()`, `unknown_query_keys: tuple[str, ...] = ()`, and `user_supplied_client_present: bool = False`.
  * Record `user_supplied_client_present = True` whenever `"user_supplied_client"` is in `query`, and guard `raw_usc` against repeated-key `tuple` values (raising `ValueError` or handling non-`str` safely instead of `AttributeError` on `.lower()`).
  * Convert all 11 supported `QueryJobConfig` branches from `query[key]` reads to `query.pop(key)` and record each popped key name in `url_job_config_keys` (sorted tuple).
  * Record any leftover keys remaining in `query` as `unknown_query_keys = tuple(sorted(query))` without allocating a phantom `QueryJobConfig()` solely for unknown keys (keep existing `dataset_id`-only behavior compatible until Stage 1c or update `test_parse_url.py` in lockstep).

##### 3. [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Unit-test DB-API and client test doubles.
* **Proposed Changes:**
  * Update `FauxClient.list_datasets(self, project=None)` to fall back to `self.project` when `project is None` (matching real `google.cloud.bigquery.Client.list_datasets`).
  * Add `.close()` methods (recording close counts/flags) to both `fauxdbi.Connection` and `fauxdbi.FauxClient` in preparation for `BigQueryDialect.do_close()`.

##### 4. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) & [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) (Modify)

* **Type / Scope:** Unit tests for `parse_url()`, `create_job_config()`, and reflection.
* **Proposed Changes:**
  * Verify `url_job_config_keys`, `unknown_query_keys`, and `user_supplied_client_present` (including `=false` and repeated keys) on `ParsedURL`.
  * Verify `create_job_config()` does not mutate the caller's `provided_config`, handles hostless URLs with and without explicit `billing_project_id`, and keeps 1-argument `create_job_config(None)` behavior intact.
  * Verify all five `Engine`-input reflection methods close their checked-out connection and fall back to `client.project` when `self.project_id is None` (while honoring `self.project_id` when `self.project_id != billing_project_id`).

##### 5. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc graduation.
* **Proposed Changes:** Fold Stage 1a changes into current-behavior sections (removing the unclosed-reflection-connection quirk and updating `parse_url()` / `create_job_config()` notes) and `Tracked Source Files & Maintenance`.

---

#### Migration Stage 1b PR — Shared Warning Infrastructure (`sqlalchemy_bigquery.exceptions`) & User-Agent Telemetry

*(Independent of Rollout Phase 0b and Stage 1a; can merge immediately so BigQuery API telemetry begins attributing `sqlalchemy_bigquery` versions for pre-`2.0.0` customer notifications ahead of the `2.0.0` release.)*

##### 6. `sqlalchemy_bigquery/exceptions.py` (Create)

* **Type / Scope:** New public module (packaged automatically by `setuptools.find_namespace_packages()`).
* **Proposed Changes:** Add MIT license header, concise module docstring, `__all__`, and three public `FutureWarning` subclasses:
  * `UserSuppliedClientFutureWarning(FutureWarning)`
  * `UnknownQueryParameterFutureWarning(FutureWarning)`
  * `ClientOptionConflictFutureWarning(FutureWarning)`

##### 7. [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify)

* **Type / Scope:** Package root exports.
* **Proposed Changes:** Import `exceptions` (ordered per `ruff check --select I`) and add `"exceptions"` to `__all__`.

##### 8. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** Shared warning `stacklevel` helper and user-agent telemetry.
* **Proposed Changes:**
  * Add Python 3.11-compatible `_find_caller_stacklevel() -> int` walking `inspect.currentframe()` (deleting `frame` in `finally`), skipping `sqlalchemy_bigquery`, `sqlalchemy` (excluding `sqlalchemy.testing`), and `alembic` frames, returning `1` if the frame stack exhausts.
  * Update `google_client_info()` to include `sqlalchemy_bigquery/<__version__>` alongside `sqlalchemy/<sqlalchemy.__version__>`.

##### 9. [`docs/reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Sphinx and `docfx` API reference.
* **Proposed Changes:** Add an `Exceptions` subsection (`~~~~~~~~~~`) with `.. automodule:: sqlalchemy_bigquery.exceptions` and `:members:`.

##### 10. `tests/unit/test_exceptions.py` (Create) & [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Unit tests for `exceptions`, `_find_caller_stacklevel()`, and `google_client_info()`.
* **Proposed Changes:**
  * Verify `exceptions` in `sqlalchemy_bigquery.__all__`, all three classes in `sqlalchemy_bigquery.exceptions.__all__`, and `issubclass(..., FutureWarning)`.
  * Verify `_find_caller_stacklevel()` points to the caller frame and cover the `inspect.currentframe() -> None` exit branch (100% branch coverage).
  * Update `google_client_info()` assertions for the `sqlalchemy_bigquery/<version>` token.

##### 11. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc graduation.
* **Proposed Changes:** Update `Known Quirks, Silent Drops, and Telemetry` (user-agent version now included) and add `sqlalchemy_bigquery/exceptions.py` and `_helpers._find_caller_stacklevel` to `Tracked Source Files & Maintenance`.

---

#### Migration Stage 1c PR — Lazy `BigQueryDialect.connect()`, `BigQueryDialect.do_close()`, and `user_supplied_client` Deprecation

##### 12. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Zero-I/O `create_connect_args()`, lazy `connect()`, and ownership-tracked `do_close()`.
* **Proposed Changes:**
  * Add module-level `_DIALECT_OWNED_CLIENTS: weakref.WeakKeyDictionary[Any, bigquery.Client]`, `_DIALECT_OWNED_CLIENTS_BY_ID: dict[int, bigquery.Client]` (fallback for non-weakrefable custom `module=` connections), and `_OWNED_CLIENTS_LOCK = threading.Lock()`, plus `os.register_at_fork(after_in_child=...)` (guarded with `hasattr(os, "register_at_fork")`) to reset the lock and clear inherited entries in forked children.
  * Initialize default parsed-URL state (`_parsed_url = ParsedURL(...)` empty defaults, `_effective_client_options = None`, `_effective_credentials_info = None`, `_effective_billing_project_id = billing_project_id`, `_user_supplied_client = False`, `_provided_job_config = None`) in `BigQueryDialect.__init__`.
  * Refactor `BigQueryDialect.create_connect_args(url)` to perform zero I/O:
    ```text
    1. parsed = parse_url(url)
    2. normalized_co = _helpers._normalize_client_options(self._init_client_options)
       (or upstream normalize_client_options once Phase 0a lands)
    3. creds_info_copy = dict(self._init_credentials_info) if isinstance(..., Mapping) else self._init_credentials_info
    4. Compute merged locals from self._init_* + parsed (no carryover from prior URLs).
    5. Commit dialect attributes and snapshotted config atomically onto self.
    6. return ([], {})
    ```
  * Implement `BigQueryDialect.connect(self, *cargs, **cparams)`:
    ```text
    1. caller_supplied = (len(cargs) >= 1 and cargs[0] is not None) or (
           cparams.get("client") is not None
       )
    2. If caller_supplied or self._user_supplied_client:
           return super().connect(*cargs, **cparams)
    3. Build client = _helpers.create_bigquery_client(...) from snapshotted config.
    4. Copy cparams without any client=None key (if len(cargs) == 0).
    5. try:
           client.default_query_job_config = self.create_job_config(
               self._provided_job_config, client_project=client.project
           )
           dbapi_conn = super().connect(*cargs, client=client, **connect_kwargs)
       except BaseException:
           client.close()
           raise
    6. Register (dbapi_conn -> client) under _OWNED_CLIENTS_LOCK (WeakKeyDictionary, falling back to id map on TypeError).
    7. return dbapi_conn
    ```
  * Implement `BigQueryDialect.do_close(self, dbapi_connection)`:
    ```text
    1. Pop owned_client idempotently under _OWNED_CLIENTS_LOCK (checking WeakKeyDictionary then id fallback).
    2. try:
           super().do_close(dbapi_connection)
       finally:
           if owned_client is not None:
               owned_client.close()
    ```

##### 13. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** `user_supplied_client` deprecation warning.
* **Proposed Changes:** Emit `UserSuppliedClientFutureWarning` using `stacklevel=_helpers._find_caller_stacklevel()` whenever `"user_supplied_client"` is present in `url.query` (regardless of value, including `"false"`), instructing callers to remove it on `sqlalchemy-bigquery >= <Stage 1c version>` and pass `connect_args={"client": ...}` directly, without echoing `url` or raw values.

##### 14. [`README.rst`](../../README.rst) & [`docs/README.rst`](../README.rst) (Modify — keep byte-identical `100644`)

* **Type / Scope:** User-facing connection, pooling, and multiprocessing documentation.
* **Proposed Changes:**
  * Update `Supplying Your Own BigQuery Client` to drop `?user_supplied_client=True` from the example, explain that URL `project_id`/`dataset_id` apply to reflection only (not `default_dataset`), and note the minimum version pin for removing `?user_supplied_client=true`.
  * Update `Threading and Multiprocessing` to reflect that `create_engine()` is lazy and safe before `os.fork()` (noting post-connect `os.fork()` with `bqstorage` / `grpcio` remains unsafe).
  * Document lazy `create_engine()` (including offline SQL generation without GCP credentials and `with engine.connect(): pass` for eager startup validation) and standard SQLAlchemy pooling behavior (one `bigquery.Client` per pooled `dbapi.Connection`, noting `NullPool` reconnects per checkout and pointing callers wanting one shared client to `QueuePool`, `StaticPool`, or `connect_args={"client": shared_client}`).

##### 15. [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (Modify)

* **Type / Scope:** Unit tests covering lazy `connect()`, `do_close()`, pooling, and `user_supplied_client` deprecation.
* **Proposed Changes:**
  * Update tests that asserted eager `create_bigquery_client()` inside `create_engine()` / `create_connect_args()` to verify zero I/O during `create_engine()` and client creation on `engine.connect()` / `dialect.connect()`.
  * Add tests for: credential-free `create_engine()` (offline SQL compilation with `google.auth.default` raising `DefaultCredentialsError`); `connect_args={"client": my_client}` without `?user_supplied_client=true`; positional `cargs[0]`; `connect_args={"client": None}`; `do_close()` closing dialect-owned clients on `NullPool` / `engine.dispose()` while leaving caller-supplied and `creator=`/`do_connect` clients open; `create_engine(pool=create_pool_from_url(...))` dialect swap closing owned clients; client close on `super().connect()` failure; `try/finally` close when `super().do_close()` raises; double-close idempotency; non-weakrefable custom `module=` connection fallback; `os.register_at_fork` child-reset helper; post-`create_engine()` mutation of caller `client_options` / `credentials_info` dicts; repeated `create_connect_args()` calls; direct `BigQueryDialect().connect()`; `UserSuppliedClientFutureWarning` for `=true`, `=false`, and repeated-key tuples (checking `stacklevel` and category filtering); and legacy `?user_supplied_client=true`-alone skip behavior.

##### 16. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) & [`docs/designs/README.md`](./README.md) (Modify)

* **Type / Scope:** Design doc graduation and index sync.
* **Proposed Changes:** Move Stage 1c behavior into the current-behavior sections, add `BigQueryDialect.connect` and `BigQueryDialect.do_close` to `Tracked Source Files & Maintenance`, and update `docs/designs/README.md` summary if needed.

---

#### Migration Stage 1d PR — Unknown URL Query Key Warning

##### 17. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Unrecognized URL query key warning.
* **Proposed Changes:** When `unknown_query_keys` is non-empty, emit `UnknownQueryParameterFutureWarning` via `stacklevel=_helpers._find_caller_stacklevel()`, listing sorted key names sanitized/bounded (omitting any key substring after `=` or control characters, and never echoing `url` or query values).

##### 18. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) & [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Unit tests for unknown URL query key warnings and redaction.
* **Proposed Changes:** Verify `UnknownQueryParameterFutureWarning` fires with caller `stacklevel` on typos (such as `?scope=a`, `?credential_base64=SECRET`), is suppressible by category, does not fire on `dataset_id`-only URLs (`bigquery://proj/ds`), and never leaks query values or an accompanying `credentials_base64` payload.

##### 19. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc graduation.
* **Proposed Changes:** Graduate Stage 1d into current-behavior `URL Query QueryJobConfig and Rejected Keys` and `Known Quirks` sections.

---

#### Migration Stage 1e PR — Legacy `connect_args={"client": ...}` Incompatibility Warning

##### 20. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Connect-time option compatibility checks.
* **Proposed Changes:**
  * Track `_client_conflict_warned: bool = False` per `BigQueryDialect` instance (reset on `create_connect_args()`).
  * Add helper `_legacy_incompatible_client_options()` returning sorted names of configured legacy incompatible options (truthy `location`, truthy `credentials_path` / `credentials_info` / `credentials_base64`, truthy `_init_billing_project_id`, non-empty `client_options` with any non-`None` field other than `scopes`, and `parsed.url_job_config_keys`).
  * In `BigQueryDialect.connect()`, when a caller-supplied client is present: (1) leave the first check slot for immediate `ValueError` options (used by `scopes` in OAuth Scopes Rollout Phase 1), (2) if legacy incompatible options are present and not yet warned on this dialect, set `_client_conflict_warned = True` and emit `ClientOptionConflictFutureWarning` via `stacklevel=_helpers._find_caller_stacklevel()` naming only the sorted option keys, and (3) delegate to `super().connect(*cargs, **cparams)`.

##### 21. [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) & [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py) (Modify)

* **Type / Scope:** Unit tests for compatibility matrix and deduplication.
* **Proposed Changes:** Verify compatible options (`bigquery://proj/ds`, `arraysize`, `list_tables_page_size`, `bqstorage_client`, `prefer_bqstorage_client`, falsy/empty inputs `""`, `{}`, `ClientOptions()`) emit no warning; verify every legacy incompatible option emits `ClientOptionConflictFutureWarning` once per dialect with option names only (no `url` or values), pointing to the `engine.connect()` call site; update `test_create_engine_user_supplied_client_skips_create_bigquery_client` as needed; confirm `creator=`/`pool=` do not emit the warning.

##### 22. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc graduation.
* **Proposed Changes:** Graduate Stage 1e into current-behavior `Connection and Client Parameters` and `Known Quirks` sections.

---

#### Migration Stage 2 PR (`2.0.0`) — Strict Cutover

##### 23. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Remove `user_supplied_client` and reject unknown URL query keys.
* **Proposed Changes:** Raise a dedicated `ValueError` when `"user_supplied_client"` is in `url.query` (directing callers to remove it and pass `connect_args={"client": ...}` directly); raise `ValueError` when `unknown_query_keys` is non-empty (reporting sanitized sorted key names only, never `url` or values); remove `user_supplied_client` and `user_supplied_client_present` fields from `ParsedURL`.

##### 24. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Remove legacy `user_supplied_client` skip and promote compatibility warnings to errors.
* **Proposed Changes:** Delete `self._user_supplied_client` handling in `create_connect_args()` and `connect()`, and raise `ValueError` (instead of `ClientOptionConflictFutureWarning`) in `BigQueryDialect.connect()` when legacy incompatible options are combined with a caller-supplied client.

##### 25. [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), and unit tests (Modify)

* **Type / Scope:** `2.0.0` documentation, doc cleanup, and test updates.
* **Proposed Changes:** Remove `user_supplied_client` from `README.rst` / `docs/README.rst` `Connection String Parameters`, document `ValueError` behavior for unknown URL keys and incompatible `connect_args={"client": ...}` options, update warning tests in `test_parse_url.py`, `test_engine.py`, and `test_universe_domain.py` to `pytest.raises(ValueError)`, and remove the graduated `Phased Migration Roadmap` and `Detailed Implementation Plan` sections from `engine-and-connection-lifecycle.md`.

### Explicitly Untouched Files

* [`setup.py`](../../setup.py) & [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — no dependency floor changes required for Migration Stages 1a–1e or Stage 2 (`google-api-core>=2.46.0` is owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) Phase 0a; dropping SQLAlchemy 1.4 is tracked in `b/598317359`).
* [`docs/index.rst`](../index.rst), [`MANIFEST.in`](../../MANIFEST.in), [`.coveragerc`](../../.coveragerc), and [`noxfile.py`](../../noxfile.py) — already include `reference`, package `sqlalchemy_bigquery/exceptions.py`, enforce 100% branch coverage, and define required CI sessions.
* Sibling packages `google-cloud-bigquery` and `google-cloud-core` — no source edits required to ship Stage 1 or Stage 2.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/` on every PR (`1a`–`1e` and `Stage 2`):

* **Unit Tests & 100% Branch Coverage (`.coveragerc` `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.14(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting, Packaging & README Parity:**
  ```bash
  nox -s lint lint_setup_py
  diff -u README.rst docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
  Confirm `diff -u` exits `0` and both files retain mode `100644` (not symlinks).
* **Sphinx & Docfx Builds (required on Stage 1b, 1c, and Stage 2):**
  ```bash
  nox -s docs docfx
  find docs/_build/html -iname '*design*'
  ```
  Confirm `docs` passes with `-W`, `find` returns no design documents in published HTML, and `reference.html` / `docfx_yaml/toc.yml` render `sqlalchemy_bigquery.exceptions`.
* **Prerelease Dependencies, System & Compliance Suites (CI with GCP credentials):**
  ```bash
  nox -s prerelease_deps
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```

---

*Drafted with EGM*
