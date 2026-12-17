# Engine and Connection Lifecycle

* **Author:** Tim Sweña
* **Status:** Draft (Living Design Document)
* **Date:** 2026-12-17
* **Audience:** Contributors and reviewers working on `sqlalchemy-bigquery` who may not be familiar with SQLAlchemy internals.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0`, declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Owners:** `@googleapis/bigquery-team`, `@googleapis/bigquery-dataframe-team` (per repository [`CODEOWNERS`](../../../../.github/CODEOWNERS)).
* **Maintenance:** Periodically revisited and checked for drift alongside PRs that touch tracked connection files or the declared SQLAlchemy version range.

---

## Overview

This GitHub-only living document maps the path from SQLAlchemy's public engine and connection APIs to `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer. It is excluded from Sphinx and `googleapis.dev` builds and is not bundled in PyPI distributions. It answers two questions for contributors:

1. Which public SQLAlchemy APIs are users expected to call to construct an engine and connect to BigQuery?
2. How does that public surface map through `sqlalchemy-bigquery`, including parameter precedence, client ownership, and known quirks?

It lives at `packages/sqlalchemy-bigquery/docs/designs/engine-and-connection-lifecycle.md` (indexed by [./README.md](./README.md)). Cite relative repository paths and symbol names rather than line numbers, and keep proposed changes inside the future-work tables instead of mixing them into current-behavior sections.

---

## The Problem

`sqlalchemy-bigquery` is a third-party SQLAlchemy dialect, so users do not construct [`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) directly to connect to BigQuery. Instead, they call `sqlalchemy.create_engine()` (or a related entry point), and SQLAlchemy discovers, instantiates, and drives the dialect.

Contributors who know Python and Google Cloud but do not know SQLAlchemy can run into friction because:

* **Missing entry-point guidance:** `BigQueryDialect` and its connection hooks carry no docstrings explaining that SQLAlchemy—not end users—instantiates the dialect (while `__all__` exports `BigQueryDialect` directly). Contributors reviewing or adding connection parameters can assume callers instantiate the dialect directly.
* **Frequent connection changes:** Four of the ten commits before `1.19.0` modified connection or credential handling (`credentials_base64` URL redaction, project resolution before job-config creation, `client_options` support, and keyword-over-URL credential precedence). Without a shared reference, reviewers re-explain the same mechanics repeatedly.
* **Non-obvious, inconsistent behavior:** Inputs enter through multiple channels (URL path, URL query string, `create_engine()` keyword arguments, `connect_args`, and `execution_options`) with opposite precedence rules across parameters, eager `bigquery.Client` creation during `create_engine()`, shared-versus-per-connection client ownership, silent drops of unknown query keys, and skipped client and job-config setup when `user_supplied_client=True`.
* **Stale user-facing documentation:** [`README.rst`](../../README.rst) lists `credentials_info` as a connection-string parameter (ignored by [`parse_url()`](../../sqlalchemy_bigquery/parse_url.py)) while omitting `user_supplied_client` in that sentence, and omits newer connection options such as `billing_project_id` and `client_options`.

---

## Goals

* Establish this GitHub-only living document and a minimal [./README.md](./README.md) index for contributors unfamiliar with SQLAlchemy.
* Present a plain-English mental model upfront (cast of characters, common misconceptions, and a call-flow diagram) before walking through package hooks.
* Map SQLAlchemy's public engine and connection APIs to `sqlalchemy-bigquery` and `google-cloud-bigquery`. Isolate non-applicable features under `Out of Scope / Does Not Apply to BigQuery`, and document only SQLAlchemy 1.4/2.0/2.1 version differences that affect how this package or its tests are implemented.
* Provide a canonical reference for parameters, precedence, client ownership, and quirks, tracing `location` and `client_options` as implemented examples.
* Record two separate forward-looking tables: short-term, low-disruption recommendations and design goals (including a general direction to check all supported channels and fail fast on conflicting values for new parameters), and longer-term cleanup plus potentially applicable unsupported features (noting that migrating existing parameters requires a phased rollout, customer notifications, and a separate design).
* Make the directory discoverable and excluded from published builds (detailed in `Detailed Implementation Plan` below), fixing only the stale `credentials_info` / `user_supplied_client` sentence in the README files edited for discoverability.
* Keep the document ready for periodic and PR-triggered drift checks using `Proposed — not implemented yet.` banners on the future-work sections, symbol-based references, and a tracked-source-files list.

---

## Non-Goals

* Changing runtime behavior in `sqlalchemy_bigquery/` (the only Python edits planned are a class docstring on `BigQueryDialect` and updating `exclude_patterns` in [`docs/conf.py`](../conf.py)).
* Publishing this document to `googleapis.dev` or bundling it in PyPI distributions.
* Duplicating upstream SQLAlchemy documentation or documenting `google-cloud-bigquery` internals beyond the DB-API and client-construction boundary.
* Editing generated package files (`CONTRIBUTING.rst`, `MANIFEST.in`, `noxfile.py`, `.flake8`, `.coveragerc`) marked `DO NOT EDIT!` by synthtool (the repository automation that regenerates those files).
* Cleaning up unrelated stale content in `README.rst` or `docs/conf.py` (such as legacy repository names or old SQLAlchemy 1.x usage snippets).
* Designing large refactors inline (lazy client creation, replacing `parse_url()`'s 9-tuple, async engine support, or dropping SQLAlchemy 1.4).
* Adding automated CI drift-detection gates or Markdown link-checking jobs.

---

## Critical User Journeys (CUJs)

### CUJ 1: Contributor Onboarding Without Prior SQLAlchemy Knowledge

* **Given:** A contributor opens `sqlalchemy_bigquery/base.py` or `README.rst` to understand how users connect to BigQuery and assumes users construct `BigQueryDialect` directly.
* **When:** They follow the pointer in `BigQueryDialect`'s docstring (or the `Contributing` section of `README.rst`) to this document and read the overview and walkthrough.
* **Then:** After reading, they can explain why users call `create_engine()` (with direct `BigQueryDialect()` reserved for offline SQL compilation), distinguish the three packages (`sqlalchemy`, `sqlalchemy-bigquery`, `google-cloud-bigquery`), and trace when `bigquery.Client`, `dbapi.Connection`, and cursors are created.

### CUJ 2: Reviewing or Adding a Connection Parameter

* **Given:** A contributor opens a PR adding a connection parameter, and a reviewer needs to check placement, precedence, and interactions with existing options.
* **When:** Both author and reviewer consult the parameter matrix, quirks list, implemented-parameter traces (`location` and `client_options`), and the fail-fast design goal in the short-term recommendations table.
* **Then:** They identify the files and symbols touched, catch traps early (such as `client_options.scopes` being ignored or `parse_url()` returning a 9-tuple), and distinguish current behavior from the target design goal.

### CUJ 3: Periodic and PR-Triggered Drift Maintenance

* **Given:** A maintainer merges a PR modifying a tracked connection file (or triggers a periodic drift check across `docs/designs/`).
* **When:** They run drift detection against this document using its tracked-source-files list and future-work banners.
* **Then:** Discrepancies in current-behavior sections are flagged against live code, proposals in the future-work tables do not produce false positives, and the maintainer updates the affected tables and metadata in place.

---

## Technical Plan (Architecture)

This section documents how `sqlalchemy-bigquery` connects to BigQuery today, using tables and a single high-level diagram rather than duplicating upstream SQLAlchemy prose. Only the two marked future-work subsections (`Short-Term Recommendations & Design Goals` and `Longer-Term Cleanup & Potentially Applicable Unsupported Features`) describe proposed changes; `Tracked Source Files & Maintenance` at the end lists current drift-check targets.

### End-to-End Mental Model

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
| `bigquery.Client` | `google-cloud-bigquery` | One per `Engine` by default; created eagerly during `create_engine()` and shared across pooled connections. |
| `BigQueryReadClient` | `google-cloud-bigquery-storage` | Optional Storage Read API client; created and owned **per `dbapi.Connection`** when enabled and not caller-supplied. |
| `ExecutionContext` | `sqlalchemy-bigquery` | Per-statement execution wrapper (`BigQueryExecutionContext`); sets `cursor.arraysize`. |
| `Cursor` | `google-cloud-bigquery` | Per-statement DB-API cursor created from `dbapi.Connection`. |

*Note:* [`BigQueryDialect.has_table`](../../sqlalchemy_bigquery/base.py)'s docstring mislabels its `connection` parameter as a `bigquery.Client`; it is a SQLAlchemy `Connection` (or `Engine`).

#### Common Misconceptions

* **Users do not instantiate `BigQueryDialect()` to connect.** Users call `create_engine()`. Direct `BigQueryDialect()` (or `sqlalchemy_bigquery.dialect()`) is only for offline SQL compilation (for example, inside [`_get_default_dialect`](../../sqlalchemy_bigquery/_struct.py) and compiler tests).
* **`connect_args` does not go to `BigQueryDialect` or `bigquery.Client`.** SQLAlchemy forwards it strictly to `google.cloud.bigquery.dbapi.connect()`.
* **`create_engine()` is eager here, not lazy.** Unlike most SQLAlchemy dialects, `BigQueryDialect.create_connect_args()` reads credential files or calls `google.auth.default()` and constructs `bigquery.Client` during `create_engine()`, before `engine.connect()`. Deferring client creation is listed under `Longer-Term Cleanup`.
* **`user_supplied_client=True` skips job-config setup.** It does not attach URL `QueryJobConfig` options, `default_dataset`, `billing_project_id` mappings, or `client_options` to the supplied client.

#### Why URL Query Parameters Exist Alongside Python Keyword Arguments

Many SQLAlchemy integrations (such as Flask-SQLAlchemy `SQLALCHEMY_DATABASE_URI`, plain `alembic.ini`, and BI tools) accept only a single connection URL string, so `sqlalchemy-bigquery` exposes a subset of options in the URL query string.

#### Five-Phase Call Flow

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

### Public SQLAlchemy API Surface

This table maps SQLAlchemy's [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) APIs using SQLAlchemy 2.x as baseline. Follow those upstream docs for full signatures; unlisted `create_engine()` and `Connection` APIs use default SQLAlchemy behavior without dialect overrides.

| Entry point / option | Category | `sqlalchemy-bigquery` behavior |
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
| `create_pool_from_url()` | Potentially applicable (caveat) | Builds a standalone pool without an `Engine`; still calls `create_connect_args()` eagerly, and skips `engine_created()` so `_CredentialsHidingURL` (the URL-redacting wrapper) does not run. |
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

* **`dbapi()` alongside `import_dbapi()`:** SQLAlchemy 1.4 calls `dbapi()`; 2.0+ calls `import_dbapi()`. Both are kept on `BigQueryDialect`.
* **`_CredentialsHidingURL.__reduce__()`:** SQLAlchemy 1.4 unpickles `URL` subclasses as plain `URL` objects (exposing `credentials_base64`), so `__reduce__()` preserves the subclass.
* **`str(engine.url)` redaction:** SQLAlchemy 1.4 leaves secrets visible in `str(url)` while 2.0+ masks them; [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) branches on `sqlalchemy_before_2_0` to test both.

Declared support in [`setup.py`](../../setup.py) is `sqlalchemy>=1.4.41,<3.0.0` (Python `>=3.11`). CI pins `sqlalchemy==1.4.41` in [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) for Python 3.11 `unit` and `system_noextras` runs, leaves SQLAlchemy unpinned on Python 3.12–3.15 (pulling latest stable), and runs `system` (Python 3.12) and `compliance` (Python 3.14) without a 1.4 pin. The `nox` `prerelease_deps` session upgrades `sqlalchemy` with `--pre` (unit and system tests, not compliance).

### Connection Walkthrough

The first four subsections follow Phases 1–4 of the diagram above, followed by two traced parameter examples.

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
  * If `user_supplied_client` is true, `create_connect_args()` returns `([], {})` early—skipping client construction, `client.project` backfill, and `create_job_config()`.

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
  * Un-overridden dialect methods include `get_pool_class` (and `get_dialect_pool_class` in SQLAlchemy 2.0+), `do_connect`, `on_connect`, `on_connect_url`, `initialize`, `do_ping`, `is_disconnect`, `do_begin`, `do_commit`, `do_close`, `get_isolation_level`, and `set_isolation_level`. The `is_async` boolean class attribute also stays at its default `False`.

#### Traces of Two Implemented Parameters

Neither `location` nor `client_options` enforces the target fail-fast cross-channel rule yet (`_normalize_client_options()` is the closest precedent for keyword-only client configuration):

* **`location` (URL + keyword argument):** `create_engine("bigquery://p?location=EU", location="US")` -> `BigQueryDialect.__init__` stores `self.location = "US"` -> `parse_url()` returns `"EU"` -> `create_connect_args()` computes `location or self.location` (`"EU"` wins silently; `?location=` falls back to `"US"`) -> passed to `create_bigquery_client(location="EU")` -> `bigquery.Client(location="EU")`.
* **`client_options` (keyword argument only):** `create_engine("bigquery://p", client_options={"universe_domain": "..."})` -> `BigQueryDialect.__init__` stores `self.client_options` -> `parse_url()` ignores `?client_options=...` -> `create_connect_args()` forwards `self.client_options` -> `_normalize_client_options()` validates and copies -> `bigquery.Client(client_options=...)`.

### Parameter & Precedence Reference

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
| `credentials_info` | `create_engine()` keyword argument only (silently ignored in URL; formerly misdocumented in `README.rst`) | `None` | Keyword tier beats URL tier; #3 within tier (`{}` is falsy) | `create_bigquery_client` | Stored on `self`; ignored |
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
* **Telemetry and diagnostics:** `google_client_info()` sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__`. Because `dbapi.Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`, auto-created `BigQueryReadClient` instances do not inherit the parent REST client's `sqlalchemy/` user agent or other `client_options` fields (only `universe_domain` is inherited): `google-cloud-bigquery` supplies its own default Storage `ClientInfo` (amended with its `legacy-gcb/... pandas-gbq/...` user agent), and falls back to REST with a `UserWarning` when a custom `api_endpoint` or `BIGQUERY_EMULATOR_HOST` is configured. None of the silent-drop or precedence-override paths in `sqlalchemy-bigquery` emit logs or warnings.
* **Unclosed reflection connections when passed an `Engine`:** `_get_table()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`, and `get_view_definition()` call `connection.connect()` when given an `Engine` without closing the checked-out connection.
* **In-place `QueryJobConfig` mutation:** `dbapi.Cursor._execute()` assigns `query_parameters` directly onto a truthy `job_config` passed through `execution_options["job_config"]`, mutating shared `QueryJobConfig` instances in place.

*Note on `README.rst` scope:* Only the stale `credentials_info` / `user_supplied_client` sentence is fixed alongside this document. Undocumented `billing_project_id`, `client_options`, `credentials_base64` keyword argument, and `connect_args` storage options—plus legacy `googlecloudplatform.github.io` URLs and SQLAlchemy 1.x usage snippets—are deferred.

### Short-Term Recommendations & Design Goals

> **Proposed — not implemented yet.** Do not treat rows below as current behavior or drift. Scope: small, additive, or non-breaking changes and general design goals for new parameters.

| Recommendation / Goal | Impacted file / symbol | Notes |
| :--- | :--- | :--- |
| Fail fast on conflicting multi-channel values for **new** parameters | `parse_url`, `BigQueryDialect.create_connect_args` | General direction: when a new parameter is accepted across more than one of URL, keyword arguments, and `client_options`, check the other channels and raise `ValueError` unless the values are equal (for comparable types). Collection types must define whether order and sequence type matter; `connect_args={"client": ...}` is not generally equality-checkable. Defer exact sentinel/`None` and post-normalization equality mechanics to a standalone design when implementing. |
| Fix `user_agent` annotation and docstring | `_helpers.create_bigquery_client` | Change `Optional[ClientInfo]` to `Optional[str]` to match `google_client_info()`. |
| Warn on unknown URL query keys | `parse_url` | Emit a warning when leftover unknown keys remain in `url.query` (before any future breaking rejection). |
| Reject repeated URL query keys with `ValueError` | `parse_url` | Replace accidental `AttributeError`/`TypeError` on `tuple` values with a clear `ValueError`. |
| Audit unscoped `google.auth.default()` fallback | `BigQueryDialect.create_job_config` | Check whether the `google.auth.default()` fallback when `project_id` is falsy is reachable and should pass `scopes`. |
| Document missing connection parameters in `README.rst` | `README.rst`, `docs/README.rst` | Add `billing_project_id`, `client_options`, `credentials_base64` keyword argument, and `connect_args` (`bqstorage_client`, `prefer_bqstorage_client`). |
| Fix stale internal doc metadata | `BigQueryDialect.has_table`, `docs/conf.py` | Fix `has_table()`'s `connection` parameter docstring and `docs/conf.py`'s legacy `github_repo` (`python-bigquery-sqlalchemy`). |
| Include dialect version in user agent | `_helpers.google_client_info` | Append `sqlalchemy_bigquery.__version__` alongside `sqlalchemy.__version__` for API-log attribution (covers REST requests via `bigquery.Client`, not auto-created `BigQueryReadClient` instances). |
| Remove test-only `bigquery.bigquery` registration | `tests/conftest.py` | Single line; appears redundant now that `provision._bigquery_generate_driver_url()` maps driver `bigquery` back to `bigquery`. Verify with `nox -s compliance` (SQLAlchemy's upstream dialect compliance suite; requires `GOOGLE_APPLICATION_CREDENTIALS`) before removing, and delete its mention from this document in the same PR. |

### Longer-Term Cleanup & Potentially Applicable Unsupported Features

> **Proposed — not implemented yet.** Do not treat rows below as current behavior or drift. Scope: breaking changes, deprecations, architectural refactors, or potentially applicable unsupported SQLAlchemy features. Move an item to a separate design document or GitHub issue when active, and delete its row in the same PR that ships it.

| Item | Impacted area | Notes |
| :--- | :--- | :--- |
| Migrate **existing** parameters to fail-fast cross-channel checks | `create_connect_args`, `_should_use_credentials_from_url` | General direction only; requires a phased rollout, customer notifications, and a separate design (notably `credentials_*`, where [`googleapis/google-cloud-python#19561`](https://github.com/googleapis/google-cloud-python/pull/19561) explicitly tests keyword arguments overriding URL credentials, and `arraysize`/`location`/`list_tables_page_size`, where URL currently wins). |
| Replace `or` with `is not None` for numeric/string URL overrides | `create_connect_args` | Prevents `?arraysize=0` or `?location=` from silently falling back; breaking for callers relying on empty-string fallback. |
| Align `user_supplied_client` with `parse_boolean()` | `parse_url` | Raises `ValueError` on invalid strings instead of silently treating `"1"`/`"yes"` as `False`. Superseded if `user_supplied_client` is retired by deferring client creation below. |
| Defer `bigquery.Client` creation out of `create_connect_args()` | `BigQueryDialect`, `dbapi.connect` wrapper | Needs a separate design. Restores lazy `create_engine()`, simplifies `do_connect`, avoids reusing pre-fork clients across `os.fork()`/`engine.dispose()`, and lets the package retire `user_supplied_client=True`. Must handle callers relying on eager auth errors, shared-versus-per-connection client ownership, and `project_id` backfill for reflection. |
| Make `create_connect_args()` pure | `BigQueryDialect` | Stop mutating dialect attributes in place across repeated calls. |
| Replace `parse_url()`'s 9-tuple return value | `parse_url`, callers, unit tests | Use a `NamedTuple` or dataclass so adding fields does not break positional unpacking or indexing. |
| Support additional JSON credential types and `Credentials` objects | `_helpers.create_bigquery_client` | Needs a separate design. Switching explicit `credentials_*` parameters from `service_account.Credentials` to `google.auth.load_credentials_from_file()` / `load_credentials_from_dict()` (or accepting arbitrary `google.auth.credentials.Credentials`) would support authorized-user and external-account JSON, but requires security review because external-account JSON can reference arbitrary URLs or local files. |
| Reject unknown URL query keys | `parse_url` | Follow-up after a `DeprecationWarning` period. |
| Fail fast on unsupported URL slots (`username`, `password`, `port`) | `parse_url` | Currently silently ignored with no active defect reported; warn first and consider raising `ValueError` in a future major release (breaking for generic URL builders or callers passing placeholder credentials; `tests/unit/test_engine.py` uses `user:pa55word@` to test masking). |
| `create_pool_from_url()`, `engine_from_config()`, `creator=` / `pool=` support | `BigQueryDialect`, `_CredentialsHidingURL` | Audit URL redaction without `engine_created()`, add `engine_config_types` (SQLAlchemy's dialect attribute for coercing config-file strings) for `.ini` values, and avoid eager throwaway `bigquery.Client` creation (and missing `self.project_id` backfill) under `creator=` / `pool=`. |
| Drop `BigQueryDialect.dbapi()` | `BigQueryDialect` | Remove once SQLAlchemy 1.4 is dropped from `setup.py`. |
| Async engine support (`create_async_engine()`) | `BigQueryDialect`, DB-API | Re-evaluate only if an async BigQuery DB-API exists. |

### Tracked Source Files & Maintenance

Run drift checks periodically and on PRs touching any file below, the `sqlalchemy` version range in `setup.py`, or SQLAlchemy minor/major bumps. Notes in this document referencing `google-cloud-bigquery` or `google-cloud-core` reflect monorepo `HEAD` rather than the declared `google-cloud-bigquery>=3.20.1,<4.0.0` floor, and those sibling packages are excluded from this table to keep drift checks focused on the core modules owned here.

| File (relative to this document) | Tracked symbols |
| :--- | :--- |
| [`../../setup.py`](../../setup.py) | `entry_points`, `install_requires`, `obsoletes` |
| [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) | `__all__`, optional `geography` import, `pybigquery` warning |
| [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | `BigQueryExecutionContext.create_cursor`, `_CredentialsHidingURL`, `BigQueryDialect.__init__`, `supports_statement_cache`, `dbapi`, `import_dbapi`, `create_job_config`, `do_execute`, `_should_use_credentials_from_url`, `create_connect_args`, `engine_created`, `do_rollback`, `dialect`, `SqlalchemyBigqueryImpl` |
| [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) | `parse_boolean`, `parse_url` |
| [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | `USER_AGENT_TEMPLATE`, `SCOPES`, `google_client_info`, `_normalize_client_options`, `create_bigquery_client` |

*Maintenance workflow:* The team uses **EGM** (Elephant-Goldfish Model) review and drift-detection skills (`egm-drift-report` and `egm-resolve`, published at [egm.dev](https://egm.dev) rather than bundled in this repository) for periodic and PR-triggered checks. Contributors without those skills installed can review the affected sections above directly when modifying a tracked file.

---

## Alternatives Considered

This section covers alternative designs for `sqlalchemy-bigquery`'s connection logic (not document-format choices, which are covered in `Non-Goals`).

### Alternative A: Lazy `bigquery.Client` creation inside `dbapi.connect()` (or a thin wrapper)

* **Pros:** Matches SQLAlchemy's standard contract (`create_engine()` performs no network or file I/O until first `engine.connect()`), lets `DialectEvents.do_connect` intercept before client construction, avoids reusing a stale pre-fork client across `os.fork()` and `engine.dispose()`, and allows retiring `user_supplied_client=True`.
* **Cons:** Creates one `bigquery.Client` per pooled connection unless shared separately (adding HTTP-pool and auth overhead), delays credential-error reporting until first checkout (changing behavior for callers expecting `create_engine()` to fail fast), and removes the eager `client.project` backfill that reflection uses when the URL omits a host.
* **Why Not Currently Used:** `sqlalchemy-bigquery` creates one shared `bigquery.Client` eagerly in `create_connect_args()` (`Connection._owns_client = False`) to avoid per-connection client overhead and populate `self.project_id` upfront. Moving to lazy creation is tracked under `Longer-Term Cleanup`.

### Alternative B: Passing client options in `connect_args` instead of `BigQueryDialect.__init__`

* **Pros:** Matches SQLAlchemy's convention that complex, non-string driver options (dicts, objects, sequences) live in `connect_args` instead of `Dialect.__init__`, and works in integrations whose UI exposes only `url` and `connect_args`.
* **Cons:** [`dbapi.connect()`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) accepts only `client`, `bqstorage_client`, and `prefer_bqstorage_client` (requiring either a `google-cloud-bigquery` change or a thin `connect` wrapper in `sqlalchemy-bigquery`). In addition, SQLAlchemy merges `connect_args` onto `cparams` *after* `create_connect_args()` returns, overriding matching keys, so the dialect cannot detect URL-versus-`connect_args` conflicts inside `create_connect_args()` unless a custom `connect` wrapper inspects both sources.
* **Why Not Currently Used:** `BigQueryDialect.__init__` owns `client_options` (shipped in `1.19.0`) and `credentials_*` because the dialect constructs `bigquery.Client` itself, and keeping them there lets `create_connect_args()` inspect both keyword arguments and URL query parameters to enforce fail-fast checks on new parameters.

### Alternative C: Copying `google.cloud.bigquery.dbapi` into `sqlalchemy-bigquery`

* **Pros:** Lets `sqlalchemy-bigquery` evolve `dbapi.connect()` signatures and connection lifecycle without coordinating releases or minimum-version bumps of `google-cloud-bigquery`.
* **Cons:** `google.cloud.bigquery.dbapi` spans six modules (roughly 1,500 lines, plus its test suite to keep 100% branch coverage), is also imported by `bigquery-magics`, accesses internal `google-cloud-bigquery` helpers (such as `_ensure_bqstorage_client` and `_should_use_bqstorage`), and is a public General Availability (GA) module whose exception classes SQLAlchemy exposes via `exc.orig`.
* **Why Not Currently Used:** Duplicating and maintaining all six modules carries higher version-skew and test-maintenance cost than extending `dbapi.connect()` or wrapping connection creation alone.

### Alternative D: Single input channel (URL query string only, or Python keyword arguments only)

* **Pros:** Eliminates cross-channel precedence rules and conflicting-value errors.
* **Cons:** A URL-only interface cannot pass complex Python objects (`ClientOptions`, `dict`, `bigquery.Client`) and pushes secrets like `credentials_base64` into connection strings. A keyword-only interface blocks string-only integrations (such as plain `alembic.ini` or URL-only BI tool configs).
* **Why Not Currently Used:** `sqlalchemy-bigquery` supports both channels for a subset of options, restricting complex objects to keyword arguments and using `_CredentialsHidingURL` where secrets can appear in the URL.

---

## Non-Functional Requirements

* **SQLAlchemy Conventions & Backward Compatibility:** Follow SQLAlchemy conventions (`create_engine()`, URL syntax, `connect_args`, and `Dialect` lifecycle contracts). Do not introduce breaking changes without advance `DeprecationWarning` or `FutureWarning` notices, migration guidance, and a major version bump (Semantic Versioning).
* **Security & Privacy:** Never embed real credentials or base64-encoded service account keys in this document or linked examples. `_CredentialsHidingURL` limits are documented under `Known Quirks, Silent Drops, and Telemetry`.
* **Build, Packaging & Link Durability:** Keep `docs/designs/` excluded from both `nox -s docs` (`sphinx-build -W`) and `nox -s docfx` (`googleapis.dev` publishing build) via `"designs"` in `exclude_patterns` in [`docs/conf.py`](../conf.py). `MANIFEST.in` omits `docs/`, so no files enter PyPI sdists or wheels. Because `README.rst` is published to PyPI (where URLs stay permanent on older releases) and `googleapis.dev`, link it to the `docs/designs` directory via an absolute GitHub `main` URL rather than a relative link or filename. Inside `docs/designs/*.md`, use relative repository paths so links resolve on branches, PRs, and forks.
* **Maintainability & Drift Cost:** Keep the document concise, prefer tables over pasted code, and cite symbol names instead of line numbers so unrelated edits do not trigger false drift.
* **Rollout & Rollback:** No runtime code, schema, or API behavior changes occur. Rollback is a single `git revert` of the documentation PR (the only external artifact is the `README.rst` pointer once a future PyPI release ships).

---

## Risks & Limits

* **Documentation drift and unowned sibling packages:** Automated drift checks are out of scope (`Non-Goals`). Behavior in `google-cloud-core` is owned by `@googleapis/cloud-sdk-python-team` rather than `@googleapis/bigquery-team` in [`CODEOWNERS`](../../../../.github/CODEOWNERS), so changes there do not notify this package's owners. Mitigate with periodic and PR-triggered drift reviews against the tracked files list (cadence intentionally left flexible).
* **Monorepo HEAD versus dependency floor:** Notes describing `google-cloud-bigquery` and `google-cloud-core` reflect the checked-out monorepo revision rather than the declared `google-cloud-bigquery>=3.20.1,<4.0.0` floor in `setup.py`.
* **Existing runtime defects and caveats:** This document introduces no runtime changes. Existing runtime risks and bugs—including unclosed shared `bigquery.Client` instances, over-broad default `SCOPES` (`drive`), ignored `client_options.scopes`, `credentials_base64` redaction limits (including unmasked `str(engine.url)` on SQLAlchemy 1.4), unclosed reflection connections when passed an `Engine`, and in-place `QueryJobConfig` mutation in `dbapi.Cursor._execute()`—are recorded under `Known Quirks, Silent Drops, and Telemetry` and require separate fixes or GitHub issues.

---

## Additional Resources

* SQLAlchemy 2.1 docs: [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) (also [2.0 Engine Configuration](https://docs.sqlalchemy.org/en/20/core/engines.html) and [1.4 Engine Configuration](https://docs.sqlalchemy.org/en/14/core/engines.html))
* Package end-user documentation: [`README.rst`](../../README.rst) and [`docs/alembic.rst`](../alembic.rst)
* Packaging and dependency metadata: [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt)
* BigQuery DB-API implementation (sibling package): [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py)

---

## Detailed Implementation Plan

> Keep this section in PR 1 so reviewers can inspect the implementation steps. Immediately after PR 1 merges, open a small follow-up PR that:
> 1. Deletes this `## Detailed Implementation Plan` section, its surrounding `---` separators, and the `*Drafted with EGM*` footer.
> 2. Updates `Status` in the header from `Draft (Living Design Document)` to `Living Design Document`.
> 3. Updates the two now-resolved statements in `The Problem` (missing `BigQueryDialect` docstrings and the stale `credentials_info` sentence in `README.rst`), turns future-tense PR-1 wording in `Goals`/`Non-Goals` into present tense, removes the `Note on README.rst scope` sentence about PR 1, and trims the single-PR rollback sentence in `Non-Functional Requirements`.

### Target Files to Create/Modify (Ordered by Phase)

#### Phase 1 — Exclude `docs/designs/` Before Adding Markdown Files

##### 1. `packages/sqlalchemy-bigquery/docs/conf.py` (Modify)

* **Type / Scope:** Sphinx build configuration (not generated by synthtool; the repository-root [`librarian.yaml`](../../../../librarian.yaml) sets `library_type: INTEGRATION` for `sqlalchemy-bigquery`, marking it as a handwritten package).
* **Rationale:** [`docs/conf.py`](../conf.py) enables `recommonmark` and includes `.md` in `source_suffix`, and `nox -s docs` runs `sphinx-build -W` (warnings as errors). Updating `exclude_patterns` first prevents Sphinx from failing on GitHub-Flavored Markdown tables, Mermaid blocks, or missing `toctree` entries, and prevents `nox -s docfx` from publishing them to `googleapis.dev`.
* **Proposed Changes:** Append `"designs"` (matching `"_build"`) to `exclude_patterns` with a comment placed above the entry (keeping lines within 88 characters so `nox -s lint` passes `ruff check --select I` and `ruff format --check`):

  ```python
      # GitHub-only Markdown and Mermaid design documents, excluded from
      # Sphinx/recommonmark parsing and googleapis.dev publishing.
      "designs",
  ```

#### Phase 2 — Add Design Documents

##### 2. `packages/sqlalchemy-bigquery/docs/designs/engine-and-connection-lifecycle.md` (Finalize in place; new to git)

* **Type / Scope:** GitHub-Flavored Markdown documentation (living design document; no license header required, matching `README.rst`, `CHANGELOG.md`, and `docs/alembic.rst`).
* **Rationale:** Provides the canonical, GitHub-only reference mapping SQLAlchemy's public engine and connection APIs through `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer.
* **Proposed Changes:** Finalize this draft in place as valid GitHub-Flavored Markdown (tables with matching column counts, valid Mermaid `sequenceDiagram`, resolved relative repository paths, and symbol-based references with no line numbers).

##### 3. `packages/sqlalchemy-bigquery/docs/designs/README.md` (Create)

* **Type / Scope:** GitHub-Flavored Markdown index (no license header required).
* **Rationale:** Renders automatically when browsing `docs/designs` on GitHub and decouples the permanent PyPI link in `README.rst` from individual filenames. Keep it minimal (a two-sentence disclaimer and one-row table) until more documents exist, deferring multi-document governance conventions until needed.
* **Proposed Changes:** Create [`README.md`](./README.md) with:

  ```markdown
  # Design Documents

  These Markdown documents are hosted on GitHub for contributors. They are
  excluded from Sphinx/`googleapis.dev` builds and PyPI distributions.

  | Document | Status | Summary |
  | :--- | :--- | :--- |
  | [Engine and Connection Lifecycle](./engine-and-connection-lifecycle.md) | Living Design Document | Maps SQLAlchemy's engine and connection APIs into `sqlalchemy-bigquery` and BigQuery's DB-API layer. |
  ```

* **Phase 2 checkpoint:** Run `nox -s docs` (followed by its `find` check) and `nox -s docfx`.

#### Phase 3 — Add Discoverability Pointers

##### 4. `packages/sqlalchemy-bigquery/README.rst` (Modify)

* **Type / Scope:** reStructuredText package README (rendered on GitHub and published to PyPI as `long_description` via `setup.py`).
* **Rationale:** `CONTRIBUTING.rst` is generated by synthtool (`DO NOT EDIT!`), making [`README.rst`](../../README.rst) the primary editable package-level entry point for discovering `docs/designs`. Because this file is being edited for discoverability, the PR also fixes the single stale parameter-list sentence in `Connection String Parameters`.
* **Proposed Changes:**
  * Under `Connection String Parameters`, replace the parameter-list sentence with (keeping double backticks, no Oxford comma, no trailing period, and the existing link):

    ```rst
    The ``credentials_path``, ``credentials_base64``, ``location``, ``arraysize``, ``list_tables_page_size`` and ``user_supplied_client`` parameters are used by this library, and the rest are used to create a `QueryJobConfig <https://googlecloudplatform.github.io/google-cloud-python/latest/bigquery/generated/google.cloud.bigquery.job.QueryJobConfig.html#google.cloud.bigquery.job.QueryJobConfig>`_
    ```

  * Append a `Contributing` section (12-hyphen underline matching the heading length and the `Installation` H2 style) with absolute GitHub `main` URLs (relative links break on PyPI and `googleapis.dev`; do not use the legacy `python-bigquery-sqlalchemy` repository name):

    ```rst
    Contributing
    ------------

    See the `Contributing Guide <https://github.com/googleapis/google-cloud-python/blob/main/packages/sqlalchemy-bigquery/CONTRIBUTING.rst>`_
    and the `GitHub-only design documents <https://github.com/googleapis/google-cloud-python/tree/main/packages/sqlalchemy-bigquery/docs/designs>`_
    (hosted on GitHub for contributors).
    ```

  * Leave unrelated stale lines in `README.rst` untouched.

##### 5. `packages/sqlalchemy-bigquery/docs/README.rst` (Modify)

* **Type / Scope:** reStructuredText copy of `README.rst` (regular file, mode `100644`, not a symlink; included by `docs/index.rst` for Sphinx and `docfx`).
* **Rationale:** Keeps the Sphinx/`googleapis.dev` copy byte-identical to root `README.rst` so rendered docs stay consistent and drop the stale `credentials_info` statement.
* **Proposed Changes:** Apply the same two edits made to `packages/sqlalchemy-bigquery/README.rst` to [`docs/README.rst`](../README.rst).

##### 6. `packages/sqlalchemy-bigquery/sqlalchemy_bigquery/base.py` (Modify)

* **Type / Scope:** Python class docstring only (updates `__doc__`; zero executable statements modified).
* **Rationale:** `BigQueryDialect` is exported in `__all__` and has no class docstring explaining that callers connect through `create_engine()`, so contributors reading code directly can assume callers instantiate `BigQueryDialect` directly.
* **Proposed Changes:** Add this class docstring on `BigQueryDialect` in [`base.py`](../../sqlalchemy_bigquery/base.py) (double backticks, within 88 characters per line):

  ```python
      """SQLAlchemy dialect for Google BigQuery.

      Connect through ``sqlalchemy.create_engine()``; direct instantiation is
      only for offline SQL compilation. See
      ``docs/designs/engine-and-connection-lifecycle.md`` for details.
      """
  ```

* **Phase 3 checkpoint:** Run README parity, `nox -s lint`, and `nox -s lint_setup_py`.

### Explicitly Untouched Files

Do not edit:

* `docs/index.rst` (internal documents must not appear in the published toctree)
* `MANIFEST.in` (already omits `docs/`)
* Synthtool-generated files (`CONTRIBUTING.rst`, `noxfile.py`, `.flake8`, `.coveragerc`)
* `tests/conftest.py` (removing the test-only `bigquery.bigquery` line stays in a follow-up PR verified with `nox -s compliance`)
* Executable logic under `sqlalchemy_bigquery/`

### Verification Plan

#### Pre-Merge Checks (Run from `packages/sqlalchemy-bigquery/`)

*Prerequisites:* `nox` plus Python `3.11` and `3.14` installed locally (see `CONTRIBUTING.rst`).

* **README parity:** Run `test ! -L docs/README.rst && diff -u README.rst docs/README.rst` (must produce no output), and after staging confirm `git ls-files -s docs/README.rst` reports mode `100644` (it inspects the staged index).
* **Static analysis and linting (Python 3.14):** Run `nox -s lint` (runs `ruff check --select I`, `ruff format --check`, `flake8`, and `scripts/check_compiler_safety.py`). Check trailing whitespace and trailing newlines on the new Markdown files with `git add -N docs/designs/ && git diff --check`.
* **RST and packaging check (Python 3.14):** Run `nox -s lint_setup_py` (`setup.py check --restructuredtext --strict`). Optionally confirm no design files leak into an sdist (requires `build`, `setuptools`, and `wheel`): run `rm -rf dist && python3 -m build --sdist --no-isolation --outdir dist . && if tar -tzf dist/*.tar.gz | grep -iq designs; then exit 1; fi && rm -rf dist` (and remove any untracked `sqlalchemy_bigquery.egg-info/`).
* **Sphinx HTML build (Python 3.11, `-W`):** Run `nox -s docs`, confirm zero warnings or errors, and run `find docs/_build/html -iname '*design*'` (must produce no output) *before* running `nox -s docfx`, which deletes `docs/_build`.
* **DocFX build (Python 3.11):** Run `nox -s docfx` and inspect its output manually for warnings (it omits `-W`), run `find docs/_build -iname '*design*'` (must produce no output), and confirm `docs/_build/html/docfx_yaml/toc.yml` contains no `designs` entry.
* **Unit tests and coverage:** Because `noxfile.py` sets `error_on_missing_interpreters = True` with `ALL_PYTHON` (`3.10`–`3.15`), bare `nox -s unit` fails unless all six Python versions are installed; each `unit` run also passes `--cov-append --cov-report= --cov-fail-under=0`. Because `base.py` only adds a class docstring (no executable lines), rely on CI or verify locally with `rm -f .coverage && nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.14(protobuf_implementation='upb')" && nox -s cover` (`unit-3.14` alone can miss SQLAlchemy 1.4-gated branches such as `dbapi()`).
* **PR branch spot-check:** Inspect GitHub rendering of the new Markdown files and Mermaid diagram on the PR branch, and confirm every relative link resolves.

#### Post-Merge Check

* Confirm the two absolute GitHub `main` URLs in `README.rst` (`CONTRIBUTING.rst` and `docs/designs`) resolve after merge.

#### Commit Title Convention

* Use `docs(sqlalchemy-bigquery): ...` (Conventional Commits) so release automation does not bump the package version. *Note:* Changing *any* file under `packages/sqlalchemy-bigquery/` triggers the monorepo `docs`, `lint`, and `unittest` workflows automatically (not `base.py` alone).

---

*Drafted with EGM*
