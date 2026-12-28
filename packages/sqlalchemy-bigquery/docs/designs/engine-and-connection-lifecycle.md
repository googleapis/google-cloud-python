# Engine and Connection Lifecycle

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** Contributors and reviewers working on `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer, plus maintainers implementing the `1.x` → `2.0.0` standardization roadmap.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0` (plus `HEAD` guard in `BigQueryDialect.connect()`), declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Owners:** `@googleapis/bigquery-team`, `@googleapis/bigquery-dataframe-team` (per repository [`CODEOWNERS`](../../../../.github/CODEOWNERS)).
* **Companion design:** [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* **Maintenance:** Revisit alongside PRs that touch tracked connection files, `google.cloud.bigquery.dbapi.connect()`, or the declared SQLAlchemy version range.

---

## Overview

This document maps SQLAlchemy's engine and connection APIs into `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer, and defines the phased `1.x` → `2.0.0` roadmap to align `create_engine()`, connection arguments, reflection, and client pooling with standard SQLAlchemy and Google Cloud conventions:

1. **Current Lifecycle Architecture (Baseline Reference)** describes how `sqlalchemy-bigquery` works today at `HEAD` (`1.19.0`), including parameter precedence, client ownership, and known quirks.
2. **Technical Plan (Architecture & Migration Roadmap)** specifies how upstream `google-cloud-bigquery` (`3.48.0`) will expand `dbapi.connect()` and `dbapi.Connection.__init__()` with explicit, flat, keyword-only typed parameters—including prefixed `client_options_<field>` and `default_query_job_config_<field>` parameters—so `dbapi.Connection` natively creates and owns `bigquery.Client` and SQLAlchemy's shallow `_cparams.union(connect_args)` composes every setting without nested-object clobbering. Across Stage 1 (`1.x`, ahead of OAuth Scopes Phase 1 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)) and Stage 2 (`2.0.0`, with a `3.0.0` backup path for legacy dialect kwargs if `2.0.0` must ship early), `sqlalchemy-bigquery` will:
   * Emit all URL-derived parameters (including `client_info`, `default_query_job_config_default_dataset`, locally loaded `credentials`, `client_options_*`, and `default_query_job_config_*`) from `BigQueryDialect.create_connect_args(url)` into `_cparams` with zero BigQuery API or GCP authentication I/O, eliminating the `BigQueryDialect.connect()` override completely in `2.0.0`.
   * Deprecate nested configuration objects (`BigQueryDialect.__init__(client_options=...)`), the 6 legacy `BigQueryDialect.__init__` client/auth kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`), and the 11 legacy unprefixed URL `QueryJobConfig` keys in `1.x` for `2.0.0` removal, while adding `?billing_project_id=` and prefixed `?client_options_*=` / `?default_query_job_config_*=` URL keys (updating [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) to `?client_options_scopes=` and `connect_args={"client_options_scopes": ...}`).
   * Derive reflection defaults from the live checked-out `connection.connection._client`, align hostless project resolution with upstream `google-cloud-core` precedence, and modernize [`README.rst`](../../README.rst) / [`docs/README.rst`](../README.rst) to SQLAlchemy 2.0 idioms.

When updating this document, cite relative repository paths and symbol names rather than line numbers, keep unimplemented changes outside the Baseline Reference section, and update the Baseline Reference and Tracked Source Files sections in the PR that implements each stage.

---

## The Problem

`sqlalchemy-bigquery` is a third-party SQLAlchemy dialect: callers use `sqlalchemy.create_engine()` (or `engine_from_config()` via Alembic) rather than constructing [`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) directly. Today, its engine and connection interface breaks standard SQLAlchemy and Google Cloud client conventions in five ways that cause connection failures, silent misconfigurations, and integrator friction:

* **Non-standard `BigQueryDialect.__init__` kwargs and nested config objects clash with SQLAlchemy's `connect_args` model:** Driver and authentication options (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) live as top-level `create_engine()` dialect kwargs rather than `connect_args`, because [`google.cloud.bigquery.dbapi.connect()`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) accepts only `(client, bqstorage_client, prefer_bqstorage_client)`. Tools exposing only `(url, connect_args)` cannot pass those options; Python callers cannot pass a `google.auth.credentials.Credentials` object without building a full `bigquery.Client`; and nested objects (`client_options`, `default_query_job_config`) get shallowly clobbered whenever SQLAlchemy runs `immutabledict(_cparams).union(connect_args)` across URL and `connect_args` settings.
* **Eager GCP authentication in `create_engine()`, magic `?user_supplied_client=true`, and singleton client break pooling and offline SQL generation:** `BigQueryDialect.create_connect_args()` eagerly authenticates with GCP (`google.auth.default()`) and builds one shared `bigquery.Client` inside `create_engine()`. Callers compiling SQL offline without GCP credentials fail immediately ([`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459), [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)); callers passing `connect_args={"client": my_client}` must append `?user_supplied_client=true` to avoid loading ambient ADC and building a throwaway client; and the shared dialect-owned client ignores `NullPool`, `pool_recycle`, `engine.dispose()`, and pre-connect `os.fork()`, never closing its HTTP session.
* **Reflection-vs-execution split-brain:** Reflection reads `self.project_id` and `self.dataset_id` from URL-parsed attributes on `BigQueryDialect`, while query execution uses `connection.connection._client` unchanged. Passing `create_engine("bigquery://url-project/url_dataset", connect_args={"client": my_client})` reflects tables from `url-project.url_dataset` with `schema=None`, then fails on `select(table)` with `400 Table name "..." missing dataset` or silently queries a different dataset configured on `my_client`. Any `connect_args` override of `project` or `default_query_job_config_default_dataset` creates the same split-brain unless reflection reads from the live client.
* **Inconsistent precedence, silent drops, and project-resolution divergence:** Existing parameters have opposite silent precedence (`credentials_*` kwargs override URL, while URL overrides `location`, `arraysize`, and `list_tables_page_size`); unrecognized URL query keys (such as `?scope=` or `?credential_base64=`) are silently dropped; and on hostless URLs with explicit service-account credentials, `_helpers.create_bigquery_client()` lets `credentials.project_id` override `GOOGLE_CLOUD_PROJECT`, contradicting upstream `google-cloud-core`'s intentional `GOOGLE_CLOUD_PROJECT > credentials.project_id` rule (`python-cloud-core#27`).
* **Outdated end-user documentation:** [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) still show removed SQLAlchemy 1.4 APIs (`MetaData(bind=engine)`, `autoload=True`, `engine.execute(...)`), teach the split-brain `bigquery://some-project/some-dataset?user_supplied_client=True` snippet, link to EOL SQLAlchemy 1.4 docs and the wrong API enablement URL for Storage API, and omit existing connection options (`billing_project_id`, `client_options`, `connect_args`).

---

## Goals

* **Upstream `google-cloud-bigquery` (`3.48.0`) — flat keyword-only DB-API parameters, native client ownership, and safe teardown:**
  * Expand `dbapi.connect()` and `dbapi.Connection.__init__()` with explicit, flat, keyword-only typed parameters recursively flattened down to scalar leaves for all fixed-schema structs (51 keyword-only parameters total, no `**kwargs`, no `close_client`, no nested fixed-schema objects): 5 top-level `bigquery.Client` parameters (`project`, `credentials`, `location`, `client_info`, `default_job_creation_mode`), 10 `client_options_<field>` parameters, 19 direct `default_query_job_config_<field>` parameters (including `default_query_job_config_labels: Optional[dict[str, str]]`), and 17 recursively flattened `QueryJobConfig` sub-struct leaf parameters (`connection_properties_*` for the 5 documented [BigQuery REST v2 `ConnectionProperty`](https://cloud.google.com/bigquery/docs/reference/rest/v2/ConnectionProperty) keys, `destination_encryption_configuration_kms_key_name`, `time_partitioning_*`, `range_partitioning_*`, and `script_options_*`).
  * Construct and own `bigquery.Client` natively whenever `client is None` (`_owns_client = (client is None)`), qualifying an unqualified `default_query_job_config_default_dataset` string against `client.project` inside `Connection.__init__()`, ignoring telemetry-only `client_info` when `client is not None`, and raising `ValueError` when `client is not None` is combined with any other non-`None` client-building keyword argument.
  * Copy `client_info` and mutable config containers per connection, roll back an owned `bigquery.Client` if `_ensure_bqstorage_client()` raises in `Connection.__init__()`, isolate REST vs. Storage teardown errors in `Connection.close()`, and guard `bigquery.Client.close()` on `self._http_internal is not None`.
* **Migration Stage 1 (`1.x`, split into independently revertible PRs landing before OAuth Scopes Phase 1 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)):**
  * Have `BigQueryDialect.create_connect_args(url)` perform zero BigQuery API or GCP authentication I/O (local `?credentials_path=` file reading and `?credentials_base64=` decoding are allowed) and return a fresh mutable `dict` containing **all** URL-derived `dbapi.connect()` kwargs (`client_info`, `project`, `location`, `credentials`, `client_options_*`, and `default_query_job_config_*`, including `default_query_job_config_default_dataset` and `default_query_job_config_connection_properties_dataset_project_id`). SQLAlchemy's standard shallow `.union(connect_args)` merges every individual field cleanly across URL and `connect_args`, and exposes all URL-derived parameters to `DialectEvents.do_connect` with zero sentinel tracking.
  * Add `?billing_project_id=` (keeping `url.host` as the data project) plus prefixed `?client_options_<field>=` and `?default_query_job_config_<field>=` URL parameters (extending `_CredentialsHidingURL` to mask `client_options_api_key` alongside `credentials_base64`), keep SQLAlchemy-layer kwargs (`arraysize`, `list_tables_page_size`, with `engine_config_types` coercion) on `BigQueryDialect.__init__`, and deprecate the 6 legacy `BigQueryDialect.__init__` client/auth kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) plus the 11 legacy unprefixed URL `QueryJobConfig` keys (`?dry_run=`, `?maximum_bytes_billed=`, etc.) for `2.0.0` removal (isolating deprecated `__init__` kwargs in one adapter so `3.0.0` deferral remains a backup plan if `2.0.0` ships early, and tracking an upstream Apache Superset PR migrating `BigQueryEngineSpec` off `credentials_info=` ahead of `2.0.0`).
  * Keep a minimal temporary `1.x` `BigQueryDialect.connect()` override strictly for `1.x` transition behaviors (`?user_supplied_client=true` validation, `1.x` legacy `client`-conflict warning-and-strip shim, `1.x` 3-scope default injection + `DefaultScopesFutureWarning` whenever `client_options_scopes` is unset, and `1.x` hostless `GOOGLE_CLOUD_PROJECT` warning), to be deleted completely in `2.0.0`.
  * Follow upstream `google-cloud-core` project precedence (`explicit project > GOOGLE_CLOUD_PROJECT > credentials.project_id > ADC`) immediately for `connect_args={"credentials": ...}`, warning in `1.x` before switching existing hostless URL/legacy service-account credential callers in `2.0.0`.
  * Drive reflection defaults from the live checked-out `connection.connection._client` (`default_dataset.project`, `dataset_project_id` connection property, `client.project`) and close the four unclosed `Engine` reflection checkouts.
  * Modernize [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) to SQLAlchemy 2.0 idioms with complete flat `connect_args` / URL / pooling documentation and an automated `noxfile.py` byte-identity check, and reconcile [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) (updating `?scopes=` to `?client_options_scopes=` and `client_options={"scopes": ...}` to `connect_args={"client_options_scopes": ...}`) and [`docs/designs/README.md`](./README.md) in place before OAuth Scopes Phase 1 ships.
* **Migration Stage 2 (`2.0.0`):**
  * Delete the `BigQueryDialect.connect()` override completely so `BigQueryDialect` inherits `DefaultDialect.connect()` verbatim.
  * Remove `?user_supplied_client=`, the 11 legacy unprefixed URL `QueryJobConfig` keys, and the 6 deprecated `BigQueryDialect.__init__` client/auth kwargs (including nested `client_options=`, unless deferred to `3.0.0` under the backup plan); reject unknown URL query keys with `ValueError`; rely directly on `dbapi.connect()` for `client`-vs-kwarg `ValueError` enforcement; complete the hostless project-precedence switch to upstream `google-cloud-core`; narrow default scopes to `bigquery.Client.SCOPE` (`cloud-platform`); and retain retired `1.x` warning subclasses in `sqlalchemy_bigquery.exceptions` as documented inert classes through `2.x` (removed in `3.0.0`).

---

## Non-Goals

* Defining a broader package-wide public API policy (module visibility of `base.py`, `parse_url.py`, `provision.py`, `requirements.py`, full `docs/reference.rst` coverage of types/`safe_cast`/`STRUCT`, and the `geography`/`GeoAlchemy2` extra) — deferred to a separate plan.
* Changing per-statement `execution_options(job_config=QueryJobConfig(...))` (this design flattens engine/connection configuration only).
* Owning OAuth scope narrowing details, RFC 6749 scope validation, or `DefaultScopesFutureWarning` semantics (owned by companion [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), reconciled to `?client_options_scopes=` and `connect_args={"client_options_scopes": ...}`).
* Adding `pydata-google-auth` or interactive user-OAuth flows to `sqlalchemy-bigquery`.
* Creating a third design document in `docs/designs/` or a separate `sqlalchemy_bigquery.dbapi` wrapper subpackage.
* Adding `credentials_path`, `credentials_info`, or `credentials_base64` service-account JSON helpers to upstream `google.cloud.bigquery.dbapi.connect()`.
* Preserving undocumented eager behaviors during the lazy migration: inspecting `cparams["client"]` (no lazy client proxy shim), pre-connect `engine.dialect.project_id` backfill on hostless URLs, or eager ADC / BigQuery API errors inside `create_engine()`.
* Adding a dialect-level `bigquery.Client` or `Credentials` cache outside SQLAlchemy's `Pool` (callers wanting shared tokens pass `connect_args={"credentials": shared_creds}` or configure SQLAlchemy's pool).
* Rejecting `url.username`, `url.password`, or `url.port` slots, enforcing `connect_args` checks on custom `creator=` or `pool=` paths, adding async engine support (`create_async_engine()`), or dropping SQLAlchemy 1.4 (`b/598317359`).

---

## Open Questions

None — all architectural questions raised during drafting have been resolved (deprecated `BigQueryDialect.__init__` kwargs and legacy unprefixed URL keys emit `FutureWarning` subclasses in `1.x`, and both `client_options` and `default_query_job_config` are flattened with uniform `client_options_<field>` and `default_query_job_config_<field>` prefixes).

---

## Critical User Journeys (CUJs)

### CUJ 1: Composing Flat URL and `connect_args` Options (Including Shared Credentials & Superset Migration)

* **Given:** A Python developer, Alembic user (`alembic.ini` + `env.py`), BI connector, or Apache Superset (`BigQueryEngineSpec`) wants to configure BigQuery credentials, client options, and default query job settings across URL strings and `connect_args` without nested-object clobbering or manual `bigquery.Client` lifecycle code.
* **When:** After Stage 1 (`sqlalchemy-bigquery >= 1.20.0`, `google-cloud-bigquery >= 3.48.0`), the caller invokes `create_engine("bigquery://my-project/my_dataset?default_query_job_config_dry_run=true&default_query_job_config_labels=env:dev,team:data&client_options_scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/drive", connect_args={"credentials": creds, "location": "EU", "client_options_universe_domain": "example.com", "default_query_job_config_connection_properties_time_zone": "America/New_York"})` and executes queries or reflects tables.
* **Then:** `create_engine()` performs zero BigQuery API or GCP auth I/O and returns flat `_cparams`; SQLAlchemy's shallow `.union(connect_args)` merges every individual option without wiping `dry_run`, `default_dataset`, or `scopes`; on checkout, `google.cloud.bigquery.dbapi.connect()` builds and owns one `bigquery.Client` per pooled connection; shared `creds` reuses cached OAuth tokens across `NullPool` or `QueuePool` overflow checkouts; reflection and execution both target `my-project.my_dataset`; and `conn.close()` / `engine.dispose()` closes each DB-API-owned client cleanly.

### CUJ 2: Supplying a Custom `bigquery.Client` Without `?user_supplied_client=true` or Split-Brain Reflection

* **Given:** A caller constructs a pre-configured `bigquery.Client` (for custom transport, mTLS, or sharing one client across engines) in an environment with no ambient GCP credentials.
* **When:** After Stage 1, the caller invokes `create_engine("bigquery://", connect_args={"client": my_client})` without `?user_supplied_client=true`, reflects tables via `Table("my_table", metadata, autoload_with=engine)`, and executes `select(table)`.
* **Then:** `create_engine()` performs zero GCP auth I/O and returns `([], {"client_info": ...})`; `dbapi.connect()` ignores telemetry-only `client_info` when `client` is supplied and uses `my_client` directly without creating a dialect-owned client; reflection derives its default project and dataset directly from `my_client` (`default_query_job_config.default_dataset` / `dataset_project_id` / `my_client.project`), matching query execution; and neither `conn.close()` nor `engine.dispose()` closes `my_client`. Legacy callers passing URL host/dataset/query options alongside `connect_args={"client": my_client}` receive a filterable warning in Stage 1 and `ValueError` directly from `dbapi.connect()` in Stage 2.

### CUJ 3: Cross-Project Billing via URL `?billing_project_id=` (Python, `alembic.ini`, and URL-Only Tools)

* **Given:** A user queries or reflects datasets in a shared or public data project (`bigquery-public-data`, dataset `samples`) while billing query jobs to their own GCP project (`my-billing-project`), including from `alembic.ini` (`sqlalchemy.url`) or a URL-only BI tool.
* **When:** After Stage 1, the user configures `create_engine("bigquery://bigquery-public-data/samples?billing_project_id=my-billing-project")` (or sets the same `sqlalchemy.url` in `alembic.ini`) and runs both reflection and unqualified queries.
* **Then:** `create_connect_args(url)` emits `project="my-billing-project"`, `default_query_job_config_default_dataset="bigquery-public-data.samples"`, and `default_query_job_config_connection_properties_dataset_project_id="bigquery-public-data"` into `_cparams`. Query jobs bill `my-billing-project`, both unqualified tables (`natality`) and dataset-qualified tables (`samples.natality` or other datasets in `bigquery-public-data`) resolve against `bigquery-public-data` (and callers can also set sibling connection properties such as `default_query_job_config_connection_properties_time_zone` without clobbering `dataset_project_id`), and live-client reflection inspects `bigquery-public-data.samples`.

### CUJ 4: Creating a BigQuery `Engine` Without GCP Credentials (Offline SQL Generation)

* **Given:** A developer runs in a CI, build, or SQL-generation environment with no GCP credentials configured ([`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459), [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)).
* **When:** After Stage 1, the developer calls `engine = create_engine("bigquery://my-project/my_dataset")` and compiles SQL statements against `engine.dialect` without calling `engine.connect()`.
* **Then:** `create_engine()` performs zero GCP authentication or BigQuery API I/O (still catching malformed URLs eagerly), returns an `Engine`, and allows SQL compilation without dummy credentials or `?user_supplied_client=true`.

### CUJ 5: Standard SQLAlchemy Pooling, Disposal, and Pre-Connect `os.fork()`

* **Given:** An application configures SQLAlchemy pooling (`QueuePool`, `NullPool`, `StaticPool`, or `pool_recycle`), calls `engine.dispose()`, or creates an `Engine` in a parent process before `os.fork()` (for example, Gunicorn or Celery workers).
* **When:** After Stage 1, connections are checked out, returned, recycled, or disposed through SQLAlchemy's `Pool`.
* **Then:** Each pooled `dbapi.Connection` natively creates and closes its own `bigquery.Client` and `BigQueryReadClient` according to the configured pool (`QueuePool` reuses pooled clients, `NullPool` closes each client on `conn.close()`, `engine.dispose()` closes checked-in clients without disrupting in-flight connections, and child processes forked before first `engine.connect()` open independent post-fork clients).

---

## Current Lifecycle Architecture (Baseline Reference)

This section documents how `sqlalchemy-bigquery` connects to BigQuery today (at `HEAD` on top of `1.19.0`). All proposed changes are isolated in [Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap), [Future Improvements](#future-improvements), and [Detailed Implementation Plan](#detailed-implementation-plan).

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
* **`connect_args` is not passed to `BigQueryDialect` or `bigquery.Client`.** SQLAlchemy forwards it only to `google.cloud.bigquery.dbapi.connect()` (via `BigQueryDialect.connect()`).
* **`create_engine()` is currently eager in `sqlalchemy-bigquery`, not lazy.** Unlike most SQLAlchemy dialects, `BigQueryDialect.create_connect_args()` reads credential files or calls `google.auth.default()` and constructs `bigquery.Client` during `create_engine()`, before `engine.connect()`.
* **`?user_supplied_client=true` skips job-config setup and requires `connect_args={"client": ...}`.** It does not attach URL `QueryJobConfig` options, `default_dataset`, `billing_project_id` mappings, or `client_options` to the supplied client, and `BigQueryDialect.connect()` raises `ValueError` if `connect_args["client"]` is omitted or `None`.

#### Why URL Query Parameters Exist Alongside Python Keyword Arguments

Many SQLAlchemy integrations (such as Flask-SQLAlchemy `SQLALCHEMY_DATABASE_URI`, plain `alembic.ini`, and BI tools) accept only a single connection URL string, so `sqlalchemy-bigquery` exposes a subset of options in the URL query string.

#### Why `?user_supplied_client=true` Exists Today

Passing `connect_args={"client": my_client}` (or a custom `creator=` / `pool=`) alone does not prevent `sqlalchemy-bigquery` from building a `bigquery.Client`. Two behaviors collide during `create_engine()`:

1. **`BigQueryDialect.create_connect_args(url)` builds `bigquery.Client` eagerly** (rather than waiting for `dbapi.connect()`), so one shared client can be reused across pooled connections and `client.project` is available upfront.
2. **SQLAlchemy merges `connect_args` (and inspects `creator=` / `pool=`) only *after* `create_connect_args(url)` returns**, so the dialect cannot tell from `url` alone that the caller supplied a client.

Without an opt-out flag in the URL, `create_connect_args()` loads ambient ADC (failing with `DefaultCredentialsError` when no ADC exists) and constructs an unused `bigquery.Client` that SQLAlchemy immediately overwrites with `connect_args["client"]`. `?user_supplied_client=true` exists only as that out-of-band opt-out signal (see [Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap) for its deprecation and removal).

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
| `URL.create()` / `make_url()` | Handled by SQLAlchemy | Produces a `URL` object (not wrapped by `_CredentialsHidingURL`, the secret-masking `URL` subclass added in [Step 8](#phase-2-engine-creation-eager)). Repeated query keys become `tuple` values (see [Known Quirks, Silent Drops, and Telemetry](#known-quirks-silent-drops-and-telemetry)). |
| `engine_from_config(cfg, prefix, **kwargs)` | Handled by SQLAlchemy (caveat) | Forwards stripped keys to `create_engine()`, but does not coerce string values from `.ini` files for BigQuery keyword arguments (for example, `arraysize="1000"` stays `str`). |
| `connect_args` | Implemented here (boundary) | Merged onto `cparams` after `create_connect_args()` (overriding matching keys) and passed to `dbapi.connect()` via `BigQueryDialect.connect()`. Only `client`, `bqstorage_client`, and `prefer_bqstorage_client` are accepted (see [Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap) for upstream `google-cloud-bigquery 3.48.0` flat parameter expansion). |
| `Engine` / `Pool` pass-through options (`pool`, `poolclass`, `pool_*`, `echo`, `echo_pool`, `hide_parameters`, `query_cache_size`) | Handled by SQLAlchemy (caveat) | Defaults to `QueuePool` around one shared `bigquery.Client`. Passing an existing `pool` still runs `create_connect_args()` first and eagerly builds and discards an unused `bigquery.Client` unless `?user_supplied_client=true` is set. `pool_pre_ping=True` runs `SELECT 1` as a BigQuery query job (`is_disconnect()` is not overridden and always returns `False`, so a failed ping raises instead of invalidating and reconnecting). `pool_reset_on_return` defaults to rollback (`"rollback"` / `True`), which calls the no-op `do_rollback()`. `query_cache_size` has no effect because `supports_statement_cache = False` (compiled-SQL statement caching is disabled). |
| `plugins` / URL `?plugin=` | Handled by SQLAlchemy | SQLAlchemy strips `?plugin=` before `parse_url()` sees `url.query`. |
| `module` | Handled by SQLAlchemy (caveat) | Overrides `import_dbapi()`/`dbapi()`. Reflection assumes `connection.connection._client` exists. |
| `create_mock_engine()` | Handled by SQLAlchemy | Supported for offline DDL compilation without connecting. |
| `creator` | Potentially applicable (caveat) | Replaces `dbapi.connect()` in the pool, but does **not** bypass `create_connect_args()`: SQLAlchemy still parses the URL into dialect attributes and eagerly builds and discards a `bigquery.Client` unless `?user_supplied_client=true` is set. Reflection fails if `creator` returns a connection without `._client`, or if `?user_supplied_client=true` is combined with a hostless URL in `_get_table_or_view_names()` / `get_schema_names()` (which pass `self.project_id` without a `client.project` fallback, whereas `_get_table()` already uses `self.project_id or client.project`). |
| `DialectEvents.do_connect` | Potentially applicable (caveat) | Runs per new DB-API connection *after* `create_connect_args()` has built the eager `bigquery.Client` (unless `?user_supplied_client=true` is set). |
| `create_pool_from_url()` | Potentially applicable (caveat) | Builds a standalone pool without an `Engine`; still calls `create_connect_args()` eagerly, and passes `_initialize=False` (skipping SQLAlchemy's `on_connect_url`/`initialize` first-connection dialect hooks, neither of which `BigQueryDialect` overrides). |
| `create_async_engine()` | Potentially applicable (unsupported) | Unsupported; `BigQueryDialect.is_async` remains `False`. |
| `Engine.connect()` / `Engine.begin()` | Handled by SQLAlchemy (caveat) | Checks out a pooled `Connection` (calling `BigQueryDialect.connect()` → `dbapi.connect()` when the pool needs a slot). `begin()` enters a transaction block, but `commit()` and `do_rollback()` are no-ops. |
| `Engine.dispose()` | Handled by SQLAlchemy (caveat) | Closes checked-in pooled `dbapi.Connection` instances (and their owned `BigQueryReadClient` channels) and swaps the pool, but never closes the shared `bigquery.Client` (`_owns_client = False`). |
| `Connection.close()` / `Connection.detach()` | Handled by SQLAlchemy | `Connection.close()` returns the DB-API connection to the pool (running `pool_reset_on_return`); when the pool closes a `dbapi.Connection`, its owned `BigQueryReadClient` closes while the shared `bigquery.Client` stays open. `Connection.detach()` removes the underlying DB-API connection from SQLAlchemy pool management so pool teardown hooks (such as `Dialect.do_close()`) do not run on it. |
| `Engine` / `Connection.execution_options()` | Implemented here (partial) | `job_config` (a `google.cloud.bigquery.job.QueryJobConfig` instance) is forwarded by `do_execute()` and merged with `client.default_query_job_config` (see [Phase 4: Execution Time](#phase-4-execution-time) for `do_execute_no_params()` and `do_executemany()` caveats). |

#### Out of Scope / Does Not Apply to BigQuery

* **`url.username`, `url.password`, and `url.port`:** BigQuery uses Google Cloud OAuth credentials over HTTPS; `parse_url()` silently ignores these URL slots (see [Future Improvements](#future-improvements) regarding eventually rejecting them).
* **Transactions, savepoints, two-phase commit, and isolation levels:** This dialect does not support multi-statement transactions. `dbapi.Connection.commit()` is a no-op, `dbapi.Connection` defines no `rollback()` method (SQLAlchemy's upstream dialect compliance tests monkey-patch it in [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py)), and `BigQueryDialect.do_rollback()` is a no-op. `Connection.begin_nested()` emits a `SAVEPOINT` statement (unsupported by BigQuery), and `Connection.begin_twophase()`, `isolation_level`, `get_isolation_level()`, and `set_isolation_level()` raise `NotImplementedError`.

#### Implementation-Relevant SQLAlchemy Version Deltas & CI Matrix

Only version differences that affect how `sqlalchemy-bigquery` (or its tests) is implemented are listed:

* **`dbapi()` alongside `import_dbapi()`:** SQLAlchemy 1.4 calls `dbapi()`; 2.0+ calls `import_dbapi()`. Both are kept on `BigQueryDialect`. Similarly, `DefaultDialect.connect()` reads `self.dbapi` on 1.4 and `self.loaded_dbapi` on 2.0+, so dialect overrides must delegate via `super().connect(*cargs, **cparams)`.
* **`_CredentialsHidingURL.__reduce__()`:** SQLAlchemy 1.4 unpickles `URL` subclasses as plain `URL` objects (exposing `credentials_base64`), so `__reduce__()` preserves the subclass.
* **`str(engine.url)` redaction:** SQLAlchemy 1.4 leaves secrets visible in `str(url)` while 2.0+ masks them; [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) branches on `sqlalchemy_before_2_0` to test both.

Declared support in [`setup.py`](../../setup.py) is `sqlalchemy>=1.4.41,<3.0.0` (Python `>=3.11`). CI pins lower-bound dependencies—including `sqlalchemy==1.4.41`, `google-cloud-bigquery==3.20.1`, `google-cloud-bigquery-storage==2.29.0`, and `google-api-core==2.25.0`—in [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) for Python 3.11 `unit` and `system_noextras` (system tests without optional `bqstorage`/`geography`/`alembic` extras) runs. Python 3.12–3.15 runs leave dependencies unpinned (pulling latest stable), and `system` (Python 3.12) and `compliance` (Python 3.15, per [`noxfile.py`](../../noxfile.py) `DEFAULT_PYTHON_VERSION`) run without a 1.4 pin. The `nox` `prerelease_deps` session upgrades `sqlalchemy` with `--pre` (unit and system tests, not compliance).

### Connection Walkthrough

The first four subsections follow Phases 1–4 of the current-behavior diagram above, followed by two traced parameter examples.

#### Phase 1: Import

* **Step 1 — Registration and discovery:**
  * Installing the package registers one entry point in [`setup.py`](../../setup.py): `bigquery = sqlalchemy_bigquery:BigQueryDialect` under `sqlalchemy.dialects`, so `create_engine("bigquery://...")` loads the package without an explicit import.
  * Outside pytest, `bigquery+bigquery://...` fails with `sqlalchemy.exc.NoSuchModuleError` because `URL._get_entrypoint()` replaces `+` with `.` and calls `registry.load("bigquery.bigquery")`.
  * *Test-only registration:* [`tests/conftest.py`](../../tests/conftest.py) registers both `bigquery` and `bigquery.bigquery` (the only occurrence in the package; it predates [`_bigquery_generate_driver_url()`](../../sqlalchemy_bigquery/provision.py), which strips the explicit `+bigquery` driver suffix—mapping `bigquery+bigquery://` back to `bigquery://`—for the compliance tests). `base.py` exposes `dialect = BigQueryDialect` (SQLAlchemy's legacy module-level alias checked by `URL._get_entrypoint()`, re-exported in [`__init__.py`](../../sqlalchemy_bigquery/__init__.py)).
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
  * If `prefer_bqstorage_client=False`, any caller-supplied `bqstorage_client` is silently discarded and no Storage client is created. When `prefer_bqstorage_client=True` and `bqstorage_client` is `None`, each `Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`. If a Storage client is returned, `Connection` owns it and closes its transport and gRPC channel on `Connection.close()`; otherwise (when `google-cloud-bigquery-storage` is missing/outdated or a custom endpoint blocks creation), it emits a `UserWarning` and falls back to REST. When `prefer_bqstorage_client=True` and a caller passes `bqstorage_client`, `Connection` still validates the installed Storage dependency and never closes the caller-supplied client.
  * Reflection reads `connection.connection._client` alongside `self.project_id`, `self.dataset_id`, and `self.list_tables_page_size`.

#### Phase 4: Execution Time

* **Step 10 — Cursor creation and execution:**
  * `BigQueryExecutionContext.create_cursor()` sets `cursor.arraysize = self.dialect.arraysize` only when truthy.
  * `BigQueryDialect.do_execute()` forwards truthy `context.execution_options.get("job_config")` to `cursor.execute()`. Neither `do_execute_no_params()` (used for parameterless execution) nor `do_executemany()` is overridden, and `dbapi.Cursor.executemany()` does not accept `job_config`, so those paths drop `execution_options["job_config"]`.
  * Methods not overridden on `BigQueryDialect` include `get_pool_class` (and `get_dialect_pool_class` in SQLAlchemy 2.0+), `on_connect`, `on_connect_url`, `initialize`, `do_ping`, `is_disconnect`, `do_begin`, `do_commit`, `do_close`, `get_isolation_level`, and `set_isolation_level`. The `is_async` boolean class attribute also stays at its default `False`.

#### Traces of Two Implemented Parameters

Neither `location` nor `client_options` enforces a cross-channel conflict error today (`_normalize_client_options()` is the closest precedent for keyword-only client configuration; see [Future Improvements](#future-improvements) for multi-channel design goals):

* **`location` (URL + keyword argument):** `create_engine("bigquery://p?location=EU", location="US")` → `BigQueryDialect.__init__` stores `self.location = "US"` → `parse_url()` returns `"EU"` → `create_connect_args()` computes `location or self.location` (`"EU"` wins silently; `?location=` falls back to `"US"`) → passed to `create_bigquery_client(location="EU")` → `bigquery.Client(location="EU")`.
* **`client_options` (keyword argument only):** `create_engine("bigquery://p", client_options={"universe_domain": "..."})` → `BigQueryDialect.__init__` stores `self.client_options` → `parse_url()` ignores `?client_options=...` → `create_connect_args()` forwards `self.client_options` → `_normalize_client_options()` validates and copies → `bigquery.Client(client_options=...)`.

### Parameter & Precedence Reference

#### Connection and Client Parameters

Keyword-only parameters and unrecognized keys are silently ignored if passed in the URL query string.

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
| `user_supplied_client` | URL query only | `False` | `.lower() == "true"` (unlike [`parse_boolean()`](../../sqlalchemy_bigquery/parse_url.py), which parses boolean `QueryJobConfig` query keys and accepts only `"true"`/`"false"` case-insensitively, raising `ValueError` on other strings; `"1"`/`"yes"` become `False`) | `create_connect_args`, `connect` | Triggers early `([], {})` return in `create_connect_args()`; `connect()` raises `ValueError` if `connect_args["client"]` is missing or `None` |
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
* **`?user_supplied_client=true` mismatches:** Setting `?user_supplied_client=true` without `connect_args={"client": ...}` (or with `connect_args={"client": None}`) raises `ValueError` inside `BigQueryDialect.connect()` (the current check inspects only `cparams.get("client")`, not positional `cargs[0]`, and `creator=`/`pool=` bypass `BigQueryDialect.connect()`). Passing `connect_args={"client": ...}`, `creator=`, or `pool=` *without* `?user_supplied_client=true` still eagerly builds and authenticates an unused `bigquery.Client`, then drops it without closing.
* **Repeated URL query keys:** SQLAlchemy stores repeated keys (for example, `?k=a&k=b`) as a `tuple`; `parse_url()` expects `str` and raises `AttributeError` or `TypeError` (or forwards a raw `tuple`).
* **`_CredentialsHidingURL` limits:** Runs after `create_connect_args()`, so errors during `create_connect_args()` see an unwrapped `URL`. It does not wrap `make_url()`, a caller's own `URL` object, `create_pool_from_url()`, or `dialect.credentials_base64` (and the raw string stays in `engine.url.query["credentials_base64"]`). Standard `URL` mutators (`set()`, `update_query_*()`, `difference_update_query()`) and `pickle` preserve `_CredentialsHidingURL` without leaking `credentials_base64` in `repr()` (verified against SQLAlchemy `1.4.41`, `2.0.59`, and `2.1.10`).
* **Telemetry and diagnostics:** `google_client_info()` sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__`. Because `dbapi.Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`, auto-created `BigQueryReadClient` instances inherit only `universe_domain` from the parent REST client. `google-cloud-bigquery` supplies its own default Storage `ClientInfo` (amended with its `legacy-gcb/... pandas-gbq/...` user agent), and falls back to REST with a `UserWarning` when a custom `api_endpoint` or `BIGQUERY_EMULATOR_HOST` is configured. None of the silent-drop or precedence-override paths in `sqlalchemy-bigquery` emit logs or warnings.
* **Unclosed reflection connections when passed an `Engine`:** Four reflection methods—`_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`—call `connection.connect()` when given an `Engine` without closing the checked-out connection (`has_table()`, `get_columns()`, `get_table_comment()`, and `get_view_definition()` delegate to `_get_table()`).
* **Two distinct in-place `QueryJobConfig` mutations:** (1) `BigQueryDialect.create_job_config()` mutates `provided_config` in place (becoming a thread race once `connect()` calls it concurrently across pooled connections; fixed in Migration Stage 1b); (2) `dbapi.Cursor._execute()` assigns `query_parameters` directly onto a truthy `job_config` passed through `execution_options["job_config"]`, mutating shared caller instances in place (upstream `google-cloud-bigquery` behavior, unchanged by this migration).


---

## Technical Plan (Architecture & Migration Roadmap)

> **Proposed — not implemented yet.** Do not treat this section as current behavior.

### Distinguishing SQLAlchemy's Three `connect` Hooks

Three SQLAlchemy hooks participate in connection creation:

| Hook | Owner | When SQLAlchemy invokes it | Role in target design (`1.x` → `2.0.0`) |
| :--- | :--- | :--- | :--- |
| `BigQueryDialect.create_connect_args(url)` | `sqlalchemy-bigquery` | Once inside `create_engine()`, **before** `connect_args`, `creator=`, or `pool=` are read. | Parses `url` into frozen `ParsedURL`, runs eager structural validation and `1.x` warnings, locally loads `?credentials_path=`/`?credentials_base64=` (zero GCP auth / BigQuery API I/O), and returns `([], cparams)` containing **100%** of URL-derived flat `dbapi.connect()` kwargs (`client_info`, `project`, `location`, `credentials`, `client_options_*`, `default_query_job_config_*`). |
| `DialectEvents.do_connect` | User event listener | On each new DB-API connection checkout, **before** `dialect.connect()`. | Receives the full flat `cparams` dict (URL defaults overridden field-by-field by caller `connect_args`); safe to inspect or reassign individual flat keys per checkout without mutating shared nested objects. |
| `BigQueryDialect.connect(*cargs, **cparams)` | `sqlalchemy-bigquery` (`1.x` only; **deleted in `2.0.0`**) | On each new pooled DB-API connection checkout (unless bypassed by `creator=`, `pool=`, or a `do_connect` listener returning a connection). | **Temporary `1.x` bridge only:** enforces `?user_supplied_client=true`, emits `1.x` legacy `client`-conflict warning-and-strip shim, injects `1.x` 3-scope defaults + `DefaultScopesFutureWarning` when `client_options_scopes` is unset, and emits `1.x` hostless `GOOGLE_CLOUD_PROJECT` warning. **Removed in `2.0.0`**, leaving `DefaultDialect.connect()` verbatim. |

### Target Five-Phase Call Flow (After Stage 1 and Stage 2)

```mermaid
sequenceDiagram
    participant Caller
    participant SA as SQLAlchemy
    participant Dialect as sqlalchemy-bigquery
    participant BQ as google-cloud-bigquery

    Caller->>SA: create_engine(url, connect_args=..., **dialect_kwargs)
    Note over SA,BQ: Phase 1 - Import (unchanged)
    Note over SA,BQ: Phase 2 - Engine Creation (zero BigQuery API or GCP auth I/O)
    SA->>Dialect: BigQueryDialect(**dialect_kwargs)
    SA->>Dialect: create_connect_args(url)
    Dialect->>Dialect: parse_url(url), unpack legacy __init__ kwargs, load local SA creds if set, emit eager 1.x warnings
    Dialect-->>SA: ([], flat cparams: client_info, project, location, credentials, client_options_*, default_query_job_config_*)
    SA->>SA: Shallow merge connect_args over cparams (per-field override, no nested clobbering)
    SA->>Dialect: engine_created(engine) (masks credentials_base64 and client_options_api_key)

    Note over Caller,BQ: Phase 3 - Pooled Checkout (lazy, per pooled DB-API connection)
    Caller->>SA: engine.connect()
    SA->>SA: Fire DialectEvents.do_connect(dialect, conn_rec, cargs, cparams)
    SA->>Dialect: connect(*cargs, **cparams) (1.x bridge only; 2.0 inherits DefaultDialect.connect directly)
    Dialect->>BQ: dbapi.connect(*cargs, **cparams)
    alt Caller supplied client
        BQ->>BQ: Ignore client_info; reject any other non-None client-building kwarg with ValueError; _owns_client=False
    else DB-API builds client
        BQ->>BQ: Assemble ClientOptions + QueryJobConfig from flat kwargs, copy client_info, build bigquery.Client (_owns_client=True)
        opt Unqualified default_query_job_config_default_dataset
            BQ->>BQ: Qualify against client.project and attach to client.default_query_job_config
        end
    end
    BQ->>BQ: Create BigQueryReadClient if enabled (roll back owned Client on error)

    Note over Caller,BQ: Phase 4 - Execution & Reflection (live connection.connection._client drives reflection defaults)

    Note over Caller,BQ: Phase 5 - Teardown (NullPool return, pool_recycle, overflow, engine.dispose)
    Caller->>SA: conn.close() / engine.dispose()
    SA->>BQ: dbapi.Connection.close() closes owned Client and owned BigQueryReadClient (leaves caller-supplied Client open)
```

### Cross-Design Merge Sequence

Migration Stage 1 is split into independently revertible PRs across `google-cloud-bigquery` (`3.48.0`) and `sqlalchemy-bigquery` (`1.x`), all landing **before** OAuth Scopes Phase 1 in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) so OAuth Scopes ships directly on `?client_options_scopes=` and `connect_args={"client_options_scopes": (...)}`:

| Order | Milestone | Package / Design Owner | Scope Summary |
| :--- | :--- | :--- | :--- |
| 0 *(prerequisite for 1d)* | **Upstream Flat DB-API Expansion & Safe Teardown (`3.48.0`)** | `google-cloud-bigquery` (this design) | Add explicit flat keyword-only parameters (51 keyword-only params: 5 top-level `Client`, 10 `client_options_*`, 19 direct `default_query_job_config_*`, and 17 recursively flattened `QueryJobConfig` sub-struct leaves for `connection_properties_*`, `destination_encryption_configuration_kms_key_name`, `time_partitioning_*`, `range_partitioning_*`, and `script_options_*`) to `dbapi.connect()` and `dbapi.Connection.__init__()` (no `**kwargs`, no `close_client`, no nested fixed-schema objects); ignore `client_info` when `client` is passed; reject `client` + any other non-`None` client-building kwarg with `ValueError`; qualify unqualified `default_query_job_config_default_dataset` against `client.project`; copy `client_info` and mutable config containers; close owned `Client` on `_ensure_bqstorage_client()` failure; isolate `Connection.close()`; guard `bigquery.Client.close()` on `_http_internal is not None`. Published to PyPI ahead of Stage 1d. |
| 0 *(parallel)* | OAuth Scopes Phase 0a (`normalize_client_options`) | [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Raise `google-api-core>=2.46.0` and replace local `_helpers._normalize_client_options()` with upstream `google.api_core.client_options.normalize_client_options()` (used for validating legacy `1.x` `BigQueryDialect.__init__(client_options=...)` until `2.0.0`). |
| 1 | **Stage 1a (`ParsedURL`, `?billing_project_id=`, Prefixed URL Keys, & Secret Masking)** | This design (`1.x`) | Mark `parse_url.py` non-public; replace 9-tuple with frozen `ParsedURL` dataclass storing flat `client_options` and `default_query_job_config` field dicts; add `?billing_project_id=`, URL-parseable `?client_options_<field>=`, and `?default_query_job_config_<field>=` keys; retain the 11 legacy unprefixed URL keys in `1.x` (recording `legacy_unprefixed_keys` and rejecting simultaneous prefixed + legacy unprefixed spelling of the same key with `ValueError`); extend `_CredentialsHidingURL` to mask `client_options_api_key` alongside `credentials_base64`. |
| 2 | **Stage 1b (Live-Client Reflection SSOT, Checkout Leak Fix, & `engine_config_types`)** | This design (`1.x`) | Close unclosed `Engine` reflection checkouts (consolidated to 3 context-managed sites); add `_resolve_client_project_and_dataset()` reading live `connection.connection._client` (`default_dataset.project`, `dataset_project_id`, `client.project`); remove hostless `project_id`/`billing_project_id` backfill; deep-copy `provided_config` in `create_job_config()`; add `engine_config_types` coercion for `arraysize` and `list_tables_page_size`. |
| 3 *(independent)* | **Stage 1c (User-Agent Telemetry & Docs Modernization)** | This design (`1.x`) | Append `sqlalchemy-bigquery/<__version__>` in `google_client_info()`; modernize `README.rst` / `docs/README.rst` to SQLAlchemy 2.0 idioms (fixing broken snippets and Storage API link); add `noxfile.py` byte-identity check (`README.rst` == `docs/README.rst`, mode `100644`). |
| 4 | **Stage 1d (Standard Flat `_cparams` → Expanded `dbapi.connect()`, `google-cloud-bigquery>=3.48.0`, & Legacy Adapters)** | This design (`1.x`) | Raise `google-cloud-bigquery>=3.48.0,<4.0.0`; add `_helpers._find_caller_stacklevel()`; create `sqlalchemy_bigquery.exceptions` with `UserSuppliedClientFutureWarning`, `DialectKeywordArgumentFutureWarning`, `LegacyQueryParameterFutureWarning`, and `HostlessProjectPrecedenceFutureWarning`; isolate the 6 deprecated `__init__` kwargs in `_LegacyInitConfig` (unpacking legacy `client_options` into `client_options_*`); emit 100% of URL-derived flat kwargs (including `client_info`, local `credentials`, `default_query_job_config_default_dataset`, `client_options_*`, `default_query_job_config_*`) from `create_connect_args(url)`; keep temporary `1.x` `BigQueryDialect.connect()` bridge; update `fauxdbi.py` / `conftest.py` and `README.rst` / `docs/README.rst`. |
| 5 | **Stage 1e (`UnknownQueryParameterFutureWarning`)** | This design (`1.x`) | Add `UnknownQueryParameterFutureWarning` to `sqlalchemy_bigquery.exceptions` and emit it in `create_connect_args()` after eager validation when unrecognized query keys exist (sanitized, bounded key names only). |
| 6 | **Stage 1f (`ClientOptionConflictFutureWarning`)** | This design (`1.x`) | Add `ClientOptionConflictFutureWarning` to `sqlalchemy_bigquery.exceptions` and emit it in `BigQueryDialect.connect()` when legacy URL host/dataset/query options or legacy `__init__` kwargs are combined with `connect_args={"client": ...}` (stripping legacy `_cparams` keys in `1.x`) or when legacy `__init__` kwargs overlap URL params. |
| 7 | OAuth Scopes Phase 1 | [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Add `DefaultScopesFutureWarning` (recommending `?client_options_scopes=...` and `connect_args={"client_options_scopes": (...)}`), emit validated `?client_options_scopes=` into `_cparams["client_options_scopes"]`, inject `1.x` 3-scope default + warn in `BigQueryDialect.connect()` whenever `client` is absent and `cparams.get("client_options_scopes") is None` (preserving `drive` compatibility even when sibling keys like `client_options_universe_domain` are passed), and let `dbapi.connect()` reject `?client_options_scopes=` + `connect_args={"client": ...}` with `ValueError`. |
| 7b *(ecosystem gate)* | **Apache Superset Upstream Upgrade PR** | External (`apache/superset`) | Contribute PR migrating Superset's `BigQueryEngineSpec` off deprecated `credentials_info=` onto `connect_args={"credentials": ...}` and verifying against `sqlalchemy-bigquery` `1.x` before cutting `2.0.0`. |
| 8 | **Stage 2 (`2.0.0`)** + OAuth Scopes Phase 2 | `2.0.0` (both designs) | **Delete `BigQueryDialect.connect()` completely** (inherit `DefaultDialect.connect()` verbatim); remove `?user_supplied_client=`, the 11 legacy unprefixed URL keys, and `_LegacyInitConfig` + the 6 deprecated `__init__` kwargs (including `client_options=`, or defer `_LegacyInitConfig` to `3.0.0` under the backup plan); reject unknown URL query keys with `ValueError`; rely on `bigquery.Client.SCOPE` (`cloud-platform`) natively; retain retired `1.x` warning subclasses in `sqlalchemy_bigquery.exceptions` as documented inert classes through `2.x` (removed in `3.0.0`). |

### Architectural Contracts

#### 1. Upstream `google.cloud.bigquery.dbapi.connect()` and `Connection` (`3.48.0`)

* **Explicit flat keyword-only typed signature (no `**kwargs`, no `close_client`, no nested `client_options`/`default_query_job_config`):** Both `dbapi.connect()` and `dbapi.Connection.__init__()` in [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) preserve the three existing positional arguments and append explicit keyword-only parameters covering:
  * **Top-level `bigquery.Client` parameters (5):** `project: Optional[str] = None`, `credentials: Optional[Credentials] = None`, `location: Optional[str] = None`, `client_info: Optional[ClientInfo] = None`, `default_job_creation_mode: Optional[str] = None`.
  * **Flattened `ClientOptions` parameters (10, prefix `client_options_`):** `client_options_api_endpoint`, `client_options_client_cert_source`, `client_options_client_encrypted_cert_source`, `client_options_quota_project_id`, `client_options_credentials_file`, `client_options_scopes`, `client_options_api_key`, `client_options_api_audience`, `client_options_universe_domain`, `client_options_tracer_provider`.
  * **Flattened Standard-SQL `QueryJobConfig` direct parameters (19, prefix `default_query_job_config_`):** `default_query_job_config_clustering_fields`, `default_query_job_config_create_disposition`, `default_query_job_config_create_session`, `default_query_job_config_default_dataset`, `default_query_job_config_destination`, `default_query_job_config_dry_run`, `default_query_job_config_job_timeout_ms`, `default_query_job_config_labels` (`Optional[dict[str, str]] = None`), `default_query_job_config_max_slots`, `default_query_job_config_maximum_bytes_billed`, `default_query_job_config_priority`, `default_query_job_config_query_parameters`, `default_query_job_config_reservation`, `default_query_job_config_schema_update_options`, `default_query_job_config_table_definitions`, `default_query_job_config_udf_resources`, `default_query_job_config_use_query_cache`, `default_query_job_config_write_disposition`, `default_query_job_config_write_incremental_results`.
  * **Recursively flattened fixed-schema `QueryJobConfig` sub-struct leaves (17):**
    * **`ConnectionProperty` (5, prefix `default_query_job_config_connection_properties_`, per [BigQuery REST v2 `ConnectionProperty`](https://cloud.google.com/bigquery/docs/reference/rest/v2/ConnectionProperty)):** `dataset_project_id`, `time_zone`, `session_id`, `query_label`, `service_account` (`Optional[str] = None`).
    * **`EncryptionConfiguration` (1):** `default_query_job_config_destination_encryption_configuration_kms_key_name` (`Optional[str] = None`).
    * **`TimePartitioning` (4, prefix `default_query_job_config_time_partitioning_`):** `type`, `field`, `expiration_ms`, `require_partition_filter` (omitting Python's trailing `_` escape on `type_`).
    * **`RangePartitioning` / `PartitionRange` (4, prefix `default_query_job_config_range_partitioning_`):** `field`, `range_start`, `range_end`, `range_interval`.
    * **`ScriptOptions` (3, prefix `default_query_job_config_script_options_`):** `statement_timeout_ms`, `statement_byte_budget`, `key_result_statement`.
  * *(Excludes private `_http`, non-query `default_load_job_config`, and legacy-SQL/deprecated `QueryJobConfig` fields `allow_large_results`, `flatten_results`, `maximum_billing_tier`, `use_legacy_sql`.)*
* **Client ownership, telemetry `client_info` exemption, and mutual exclusion:**
  * Explicit `None` values are treated as unset.
  * When `client is not None`: `client_info` is ignored (telemetry-only, matching sibling [`sqlalchemy-spanner`](../../../sqlalchemy-spanner/google/cloud/sqlalchemy_spanner/sqlalchemy_spanner.py) unconditionally emitting `user_agent` from `create_connect_args()` and [`spanner_dbapi.connect()`](../../../google-cloud-spanner/google/cloud/spanner_dbapi/connection.py) ignoring `user_agent` when `client` is passed); if any of the other 50 client-building keyword arguments is not `None`, raise `ValueError` listing the sorted conflicting parameter names; set `self._owns_client = False`.
  * When `client is None`: assemble `ClientOptions(**client_opt_kwargs)` if any `client_options_*` argument is non-`None`; assemble `QueryJobConfig(...)` from non-`None` `default_query_job_config_*` arguments (reconstructing `ConnectionProperty`, `EncryptionConfiguration`, `TimePartitioning`, `RangePartitioning`/`PartitionRange`, and `ScriptOptions` sub-objects whenever any of their leaf kwargs is non-`None`, deep-copying mutable containers such as `labels`, `clustering_fields`, `schema_update_options`, and deferring unqualified `default_dataset` strings); shallow-copy `client_info` via `copy.copy(client_info)` (preventing in-place mutation in [`_http.py`](../../../google-cloud-bigquery/google/cloud/bigquery/_http.py) across pooled checkouts); construct `bigquery.Client(...)`; and set `self._owns_client = True`.
  * **Unqualified `default_query_job_config_default_dataset` resolution:** If `default_query_job_config_default_dataset` is an unqualified `str` (contains no `"."`, such as `"my_dataset"` from hostless `bigquery:///my_dataset`), qualify it via `DatasetReference.from_string(value, default_project=client.project)` immediately after constructing `bigquery.Client(...)` and assign it onto a copy of `client.default_query_job_config` (avoiding any redundant `google.auth.default()` call and honoring upstream `GOOGLE_CLOUD_PROJECT > credentials.project_id > ADC` resolution).
* **Rollback and isolated teardown:**
  * If `Connection.__init__()` builds `bigquery.Client` internally and `_ensure_bqstorage_client()` (or post-build `default_dataset` attachment) raises, close the newly created `bigquery.Client` (suppressing secondary close errors) before re-raising.
  * In `Connection.close()`, isolate REST `self._client.close()` from owned `BigQueryReadClient` transport/gRPC teardown so a failure closing REST does not leak the gRPC channel.
  * In [`bigquery.Client.close()`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py), guard REST session close on `self._http_internal is not None` (matching [`google-cloud-core`'s `Client.close()`](../../../google-cloud-core/google/cloud/client/__init__.py)) and isolate `_auth_request.session.close()` (guarded via `getattr`), `_http_internal.close()`, and `_shared_bqstorage_client._transport.close()`.
* **`default_job_creation_mode` telemetry caveat:** `Cursor._execute()` calls `client.query_and_wait()`, which honors `default_job_creation_mode="JOB_CREATION_OPTIONAL"`. Document that on jobless queries `Cursor.query_job` and `rows.job_id` are `None`.

#### 2. Side-Effect-Free `ParsedURL`, `_CredentialsHidingURL`, and Full-`_cparams` `create_connect_args(url)` (Stages 1a, 1d)

* **Pure `parse_url()` (Stage 1a):** `sqlalchemy_bigquery/parse_url.py` is marked non-public and remains side-effect-free (no warnings, no I/O, no circular imports). `parse_url()` returns a frozen `ParsedURL` dataclass holding:
  * Top-level fields: `project_id`, `dataset_id`, `billing_project_id`, `location`, `arraysize`, `list_tables_page_size`, `credentials_path`, `credentials_base64`, `user_supplied_client`, `user_supplied_client_present`.
  * **Consistent URL serialization rules by type:**
    * *Fixed-schema nested structs:* recursively flattened with `_` prefixes down to scalar leaves (`str`, `int`, `bool`, enum `str`), aligning with SQLAlchemy's flat URL-to-`connect_args` composition model so every leaf works directly in `alembic.ini` (`sqlalchemy.url`) and composes across URL + `connect_args` via SQLAlchemy's shallow `.union()`.
    * *String sequences (`Sequence[str]`):* comma-separated (`a,b,c`) for `client_options_scopes`, `default_query_job_config_clustering_fields`, and `default_query_job_config_schema_update_options` (matching existing `parse_url.py` and SQLAlchemy PostgreSQL's comma-separated list syntax).
    * *Dynamic `dict[str, str]` (`default_query_job_config_labels`):* `k:v,k2:v2` format (`?default_query_job_config_labels=env:dev,team:data`), retained from `sqlalchemy-bigquery`'s existing `parse_url.py` `?labels=` syntax for backward compatibility and `alembic.ini` usability (first-party SQLAlchemy dialects otherwise keep open-ended dicts in `connect_args` only).
    * *Python callables, runtime objects, and variable-length object collections (`client_options_client_cert_source`, `client_options_client_encrypted_cert_source`, `client_options_tracer_provider`, `default_query_job_config_query_parameters`, `default_query_job_config_table_definitions`, `default_query_job_config_udf_resources`):* `connect_args`-only (rejected in URL query strings), aligning with first-party SQLAlchemy dialects (`mysqldb`, `pg8000`, `psycopg`).
  * Flat mapping fields: `client_options_params: tuple[tuple[str, Any], ...]` (URL-parseable `?client_options_<field>=` keys: `scopes`, `universe_domain`, `api_endpoint`, `quota_project_id`, `api_audience`, `api_key`, `credentials_file`) and `job_config_params: tuple[tuple[str, Any], ...]` (URL-parseable `?default_query_job_config_<field>=` keys: all 15 direct scalar/list/dict fields plus all 17 flattened sub-struct leaves for `connection_properties_*`, `destination_encryption_configuration_kms_key_name`, `time_partitioning_*`, `range_partitioning_*`, and `script_options_*`).
  * Transition tracking: `legacy_unprefixed_keys: frozenset[str]` (any of the 11 legacy unprefixed URL `QueryJobConfig` keys parsed in `1.x`, with legacy `?destination_encryption_configuration=` mapping to `default_query_job_config_destination_encryption_configuration_kms_key_name`) and `unknown_query_keys: frozenset[str]`.
  * Validation: reject legacy-SQL keys (`use_legacy_sql`, `allow_large_results`, `flatten_results`, `maximum_billing_tier`), reject `default_dataset`/`dataset_id`/`project_id`/`default_query_job_config_default_dataset` in URL query (use URL host/database instead), reject repeated non-`str` values for `user_supplied_client` / `billing_project_id` / `client_options_*`, and raise `ValueError` if a URL supplies *both* a legacy unprefixed key (e.g., `?dry_run=true`) and its prefixed name (`?default_query_job_config_dry_run=false`).
* **Secret masking in `_CredentialsHidingURL`:** Update `BigQueryDialect.engine_created()` and `_CredentialsHidingURL` to mask **both** `credentials_base64` and `client_options_api_key` wherever SQLAlchemy masks `url.password` (such as `repr(engine)` and `render_as_string(hide_password=True)`).
* **Isolated legacy `__init__` adapter (`_LegacyInitConfig`):** `BigQueryDialect.__init__()` retains `arraysize=5000` and `list_tables_page_size=1000` permanently (paired with `engine_config_types = {**DefaultDialect.engine_config_types, "arraysize": util.asint, "list_tables_page_size": util.asint}` for `.ini` coercion). The six deprecated client/auth kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) are captured in a single frozen `_LegacyInitConfig` dataclass (shallow-copying `credentials_info` if a `Mapping`) so `2.0.0` removes them by deleting one block (or defers that deletion to `3.0.0` under the backup plan).
* **Full-`_cparams` `create_connect_args(url) -> ([], cparams)` (Stage 1d):**
  1. Performs **zero BigQuery API or GCP authentication I/O** (local reading of `?credentials_path=` and in-memory decoding of `?credentials_base64=` are permitted).
  2. Parses `url` into `ParsedURL` and eagerly validates legacy `_LegacyInitConfig.client_options` via `normalize_client_options()` (without mutating caller objects).
  3. Emits eager `1.x` warnings **only after** eager validation succeeds: `DialectKeywordArgumentFutureWarning` (deprecated `__init__` kwargs), `LegacyQueryParameterFutureWarning` (11 legacy unprefixed URL keys), `UserSuppliedClientFutureWarning` (`user_supplied_client` present), and `UnknownQueryParameterFutureWarning` (Stage 1e, sanitized bounded key names only).
  4. Builds and returns a **fresh mutable `dict`** `cparams` (safe for SQLAlchemy 1.4's in-place `cparams.update(connect_args)`) containing **100%** of URL-derived (and `1.x` legacy `__init__`-derived) flat `dbapi.connect()` arguments:
     * `"client_info"`: fresh `_helpers.google_client_info()` (`sqlalchemy/<sa_ver> sqlalchemy-bigquery/<pkg_ver>`).
     * `"project"`: `parsed.billing_project_id or legacy.billing_project_id or parsed.project_id` (when truthy).
     * `"location"`: `parsed.location or legacy.location` (when truthy).
     * `"credentials"`: unscoped `service_account.Credentials` loaded locally from URL/legacy `credentials_path` / `credentials_base64` / `credentials_info` (never loading WIF/external-account JSON from `credentials_path`/`credentials_base64`).
     * `"default_query_job_config_default_dataset"`: `f"{parsed.project_id}.{parsed.dataset_id}"` if both set, or bare `parsed.dataset_id` on hostless `bigquery:///my_dataset`.
     * `"default_query_job_config_connection_properties_dataset_project_id"`: `parsed.project_id` when `parsed.project_id` and effective `billing_project_id` are both truthy and differ (unless explicitly set via `?default_query_job_config_connection_properties_dataset_project_id=`, which raises `ValueError` if combined with a differing URL host + `?billing_project_id=`).
     * Each parsed `"client_options_<field>"` from `ParsedURL.client_options_params` (and unpacked from legacy `_LegacyInitConfig.client_options` in `1.x`).
     * Each parsed `"default_query_job_config_<field>"` from `ParsedURL.job_config_params`.
  5. Records `self._legacy_cparam_keys: frozenset[str]` (the set of legacy `1.x`-warnable keys emitted into `cparams`, excluding `"client_info"` and excluding new `?billing_project_id=` / `?client_options_*=` / `?default_query_job_config_*=` keys) solely for the temporary `1.x` `BigQueryDialect.connect()` bridge, and returns `([], cparams)`.

#### 3. Temporary `1.x` `BigQueryDialect.connect()` Bridge → Deleted Completely in `2.0.0`

* **In `2.0.0` (target steady state):** **`BigQueryDialect` does NOT override `connect()`**—it inherits `DefaultDialect.connect()` verbatim. Every checkout flows directly: `create_connect_args(url)` → SQLAlchemy shallow `.union(connect_args)` → `DialectEvents.do_connect` → `DefaultDialect.connect()` → `google.cloud.bigquery.dbapi.connect()`.
* **In `1.x` (temporary transition bridge only, deleted in `2.0.0`):** `BigQueryDialect.connect(*cargs, **cparams)` handles strictly four `1.x` transition shims before delegating to `super().connect(...)`:
  1. **Caller-supplied `client` (positional `cargs[0]` or `cparams.get("client")`):** If `self._legacy_cparam_keys` is non-empty and no new incompatible keys (`?billing_project_id=`, `?client_options_*=`, `?default_query_job_config_*=`, or client-building keys outside `self._legacy_cparam_keys`) are present, emit `ClientOptionConflictFutureWarning` (Stage 1f) and strip `self._legacy_cparam_keys` from a shallow copy of `cparams` before calling `super().connect(...)`. Otherwise pass straight through so `dbapi.connect()` raises `ValueError` immediately.
  2. **Missing `client` with `?user_supplied_client=true`:** Continue raising `ValueError` requiring `connect_args={"client": ...}`.
  3. **`1.x` legacy 3-scope default fallback:** When `client` is absent and `cparams.get("client_options_scopes") is None`, inject `client_options_scopes=LEGACY_SCOPES` into a shallow copy of `cparams` and emit `DefaultScopesFutureWarning` (owned by `configurable-oauth-scopes.md`, gated on `cparams.get("client_options_api_key") is None` and `(credentials is None or getattr(credentials, "requires_scopes", False))`). Because `client_options_scopes` is its own flat key, callers passing sibling options (such as `connect_args={"client_options_universe_domain": "..."}` or deprecated `create_engine(..., client_options={"universe_domain": "..."})`) keep `1.x` `drive` compatibility and receive `DefaultScopesFutureWarning` until they explicitly pass `client_options_scopes` or upgrade to `2.0.0`.
  4. **`1.x` hostless `GOOGLE_CLOUD_PROJECT` warning:** When `client` is absent, URL was hostless, URL/legacy service-account `credentials` were loaded, `cparams.get("project") is None`, and `os.getenv("GOOGLE_CLOUD_PROJECT") or os.getenv("GCLOUD_PROJECT")` differs from `credentials.project_id`, emit `HostlessProjectPrecedenceFutureWarning` and preserve `project=credentials.project_id` through `1.x` (in `2.0.0`, removing `BigQueryDialect.connect()` switches automatically to upstream `google-cloud-core`'s `GOOGLE_CLOUD_PROJECT > credentials.project_id > ADC`).

#### 4. Cross-Channel Precedence and Conflict Matrix (Flat SQLAlchemy `.union()` + `dbapi.connect()` Mutual Exclusion)

| Combination | Stage 1 (`1.x`) | Stage 2 (`2.0.0`) |
| :--- | :--- | :--- |
| Any URL `_cparams` key (`project`, `location`, `credentials`, `client_info`, `client_options_<field>`, `default_query_job_config_<field>`) + same key in `connect_args` | `connect_args` overrides that exact field via SQLAlchemy's standard shallow `.union()`—other fields (including sibling `client_options_*` and `default_query_job_config_*` fields) are preserved untouched | Same |
| `connect_args["client"]` + `"client_info"` (URL default or explicit) | Allowed—`dbapi.connect()` ignores telemetry-only `client_info` when `client` is supplied | Same |
| `connect_args["client"]` + any non-`None` client-building `connect_args` or new URL `?billing_project_id=` / `?client_options_*=` / `?default_query_job_config_*=` | `ValueError` immediately (enforced natively by `dbapi.connect()`) | `ValueError` (enforced natively by `dbapi.connect()`) |
| `connect_args["client"]` + legacy URL host (`bigquery://proj`), URL `/dataset`, legacy URL `?location=`/`?credentials_*=`/11 unprefixed keys, or legacy `__init__` kwargs | `ClientOptionConflictFutureWarning` (Stage 1f; legacy `_cparams` keys stripped during `1.x`) | `ValueError` (enforced natively by `dbapi.connect()` with no dialect `connect()` override) |
| Legacy unprefixed URL key (`?dry_run=`) alone vs. paired with prefixed key (`?default_query_job_config_dry_run=`) | Alone: `LegacyQueryParameterFutureWarning`; paired in same URL: `ValueError` immediately | Legacy unprefixed key rejected as unknown URL query key (`ValueError`) |
| Deprecated `BigQueryDialect.__init__` kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) | `DialectKeywordArgumentFutureWarning` (Stage 1d; plus `ClientOptionConflictFutureWarning` in Stage 1f if overlapping URL params) | `TypeError` (removed from `__init__`; backup plan: retain `_LegacyInitConfig` through `2.x` to `3.0.0`) |
| Compatible with `connect_args["client"]` | `arraysize`, `list_tables_page_size`, `bqstorage_client`, `prefer_bqstorage_client`, `execution_options["job_config"]` | Same |

#### 5. Live-Client Reflection Single Source of Truth and Checkout Leak Fix (Stage 1b)

* **Checkout leak fix:** Consolidate `Engine`-input checkout handling into three context-managed sites: `_get_table()`, `get_schema_names()`, and `_get_table_or_view_names()` (removing duplicate `Engine` checks from `get_table_names()` and `get_view_names()`; `get_view_definition()`, `has_table()`, `get_columns()`, and `get_table_comment()` delegate to `_get_table()`).
* **Live-client reflection helper (`_resolve_client_project_and_dataset(client)`):**
  1. Inspect `job_config = getattr(client, "default_query_job_config", None)`.
  2. Resolve `default_dataset`: if `job_config` has a non-`None` `default_dataset`, parse it (accepting either `bigquery.DatasetReference` or `"project.dataset"` `str`) to obtain `(ds_project, ds_id)`.
  3. Resolve `dataset_project_id`: inspect `getattr(job_config, "connection_properties", None)` for `prop.key == "dataset_project_id"` → `prop.value`.
  4. Return `(effective_project, effective_dataset)` where `effective_project = ds_project or dataset_project_id or client.project` and `effective_dataset = ds_id`.
* **Eliminating reflection split-brain:** `_get_table_or_view_names()`, `_table_reference()`, `_get_table()`, and `get_schema_names()` derive default `(project_id, dataset_id)` from `_resolve_client_project_and_dataset(connection.connection._client)` (explicit `schema=` arguments still override `effective_dataset`; `get_table_names()` switches between `"table_id"` and `"dataset.table_id"` formatting based on `effective_dataset is None`). During the `1.x` warning period only, if a legacy caller passes `bigquery://proj/ds` + `connect_args={"client": my_client}` where `my_client` has no `default_dataset` or `dataset_project_id`, reflection falls back to `self.project_id` / `self.dataset_id` so existing `1.x` callers receive a warning instead of an immediate break; that fallback is deleted in `2.0.0`.
* **Permanent removal of hostless backfill:** Neither `create_connect_args()` nor `connect()` mutates `self.project_id` or `self.billing_project_id` from `client.project`.

#### 6. Public Warning Taxonomy (`sqlalchemy_bigquery.exceptions`) and Retention Policy

All transition warnings are dedicated, filterable `FutureWarning` subclasses exported in `sqlalchemy_bigquery.exceptions.__all__` (and exposed via `sqlalchemy_bigquery.exceptions` in root `__all__` and [`docs/reference.rst`](../reference.rst)), emitted with `_helpers._find_caller_stacklevel()` (Python 3.11-compatible frame walker skipping `sqlalchemy_bigquery`, `sqlalchemy` excluding `sqlalchemy.testing`, and `alembic`):

| Warning Class | Introduced | Emitted Where | Trigger |
| :--- | :--- | :--- | :--- |
| `UserSuppliedClientFutureWarning` | Stage 1d | `create_connect_args()` | `"user_supplied_client"` present in `url.query` (any value) |
| `DialectKeywordArgumentFutureWarning` | Stage 1d | `create_connect_args()` | Any of the 6 deprecated `BigQueryDialect.__init__` kwargs passed (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) |
| `LegacyQueryParameterFutureWarning` | Stage 1d | `create_connect_args()` | Any of the 11 legacy unprefixed URL `QueryJobConfig` keys present in `url.query` (advising `?default_query_job_config_<field>=`) |
| `HostlessProjectPrecedenceFutureWarning` | Stage 1d | `BigQueryDialect.connect()` | Hostless URL with URL/legacy service-account credentials when `GOOGLE_CLOUD_PROJECT`/`GCLOUD_PROJECT` is set and differs from `credentials.project_id` |
| `UnknownQueryParameterFutureWarning` | Stage 1e | `create_connect_args()` | Unrecognized keys in `url.query` (sanitized, bounded key names only) |
| `ClientOptionConflictFutureWarning` | Stage 1f | `BigQueryDialect.connect()` | Legacy URL host/dataset/query options or legacy `__init__` kwargs combined with `connect_args["client"]`, or legacy `__init__` kwargs overlapping URL params |
| `DefaultScopesFutureWarning` | OAuth Scopes Phase 1 | `BigQueryDialect.connect()` | Owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) |

* **Caller-frame filter caveat & `2.x` inert retention:** Because `_find_caller_stacklevel()` points warnings at the caller's frame, callers must filter by `category=<WarningClass>` (not `module="sqlalchemy_bigquery"`). All retired `1.x` warning classes remain importable as documented inert classes in `sqlalchemy_bigquery.exceptions` through `2.x` and are removed in `3.0.0`, preventing `ImportError` in cross-version `warnings.filterwarnings` snippets.

#### 7. Two-Document SSOT Boundary and `README.rst` Modernization

* **Two-document SSOT in `docs/designs/`:**
  * [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) owns the master cross-design merge sequence, upstream flat `dbapi.connect()`, `ParsedURL`, `BigQueryDialect.create_connect_args()` / `connect()`, reflection SSOT, `sqlalchemy_bigquery.exceptions` retention policy, and `README.rst` structure.
  * [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) is reconciled in place to own only OAuth scope narrowing, RFC 6749 §3.3 validation, `?client_options_scopes=` parsing, credential-type behavior, `DefaultScopesFutureWarning`, and `normalize_client_options()`—updating all examples, parameter names, and warnings from `?scopes=` / `client_options={"scopes": ...}` to `?client_options_scopes=` / `connect_args={"client_options_scopes": (...)}` and referencing this document by anchor instead of duplicating `base.py` flow.
  * [`docs/designs/README.md`](./README.md) documents ownership and dependency order across the two design docs (and notes that broader package-wide public API policy is deferred to a separate design).
* **`README.rst` / `docs/README.rst` modernization & CI parity check:** Update both files (kept byte-identical regular `100644` files, enforced by a new check in [`noxfile.py`](../../noxfile.py)) to SQLAlchemy 2.0 idioms (`autoload_with=engine`, `with engine.connect() as conn:`, `select(func.count()).select_from(table)`, `text(...)`, SQLAlchemy 2.0 doc link, corrected `bigquerystorage.googleapis.com` Quick Start link), reorganize `Usage` around flat `connect_args` and matching URL query keys (`?billing_project_id=`, `?client_options_*=`, `?default_query_job_config_*=`) plus dialect kwargs (`arraysize`, `list_tables_page_size`), show bare `"bigquery://"` for `connect_args={"client": ...}`, and document pooling economics (`connect_args={"credentials": shared_creds}`, `QueuePool` vs. `NullPool`) and pre- vs. post-connect `os.fork()`.

---

## Non-Functional Requirements

* **SQLAlchemy & Google Cloud Conventions:** Align `connect_args` 1:1 with flat `google.cloud.bigquery.dbapi.connect()` parameters (and matching URL query keys), inherit `DefaultDialect.connect()` verbatim in `2.0.0`, align hostless project resolution with `google-cloud-core`, and maintain compatibility across `sqlalchemy>=1.4.41,<3.0.0` and `python_requires=">=3.11"`.
* **Security & Privacy:** Never echo `url`, query values, credential paths/payloads, API keys, or unbounded raw keys in warnings or exceptions (especially before `engine_created()` installs `_CredentialsHidingURL`). Mask both `credentials_base64` and `client_options_api_key` in `_CredentialsHidingURL` wherever SQLAlchemy masks `url.password`. Keep `?credentials_path=` and `?credentials_base64=` restricted to `service_account.Credentials`; document explicitly that `?client_options_credentials_file=` delegates to `google.auth.load_credentials_from_file()` (including external-account/WIF JSON) and should only be used with trusted URLs and filesystems. Never mutate caller `dict`, `Mapping`, `ClientInfo`, or `Credentials` inputs.
* **Performance & Resource Management:** `create_connect_args()` performs zero BigQuery API or GCP authentication I/O (local reading of `?credentials_path=` and in-memory decoding of `?credentials_base64=` are permitted). Each pooled `dbapi.Connection` natively owns and closes its `bigquery.Client` and `BigQueryReadClient`; failed checkouts roll back newly created clients; `ClientInfo` and mutable `QueryJobConfig` containers (`labels`, `clustering_fields`, `schema_update_options`) are copied per connection so concurrent `QueuePool` checkouts are thread-safe.
* **Rollout & Rollback:** Publish `google-cloud-bigquery 3.48.0` to PyPI ahead of Stage 1d (backward-compatible with `sqlalchemy-bigquery <= 1.19.0`, so `sqlalchemy-bigquery` can roll back safely). Stage `1a`–`1f` as independently revertible PRs. Land an upstream Apache Superset PR migrating `BigQueryEngineSpec` off `credentials_info=` ahead of `2.0.0`; keep `_LegacyInitConfig` isolated so `3.0.0` deferral stays available as a backup plan if `2.0.0` ships early.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) in `sqlalchemy-bigquery` (and `>=99%` + `mypy` + `unit_noextras` in `google-cloud-bigquery`), verify across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and enforce `README.rst` == `docs/README.rst` (`100644`) in `noxfile.py`.

---

## Risks & Limits

* **Upstream signature breadth (54 parameters) and drift against `google-api-core` / `QueryJobConfig` / `ConnectionProperty`:** Recursively flattening 10 `ClientOptions` fields, 19 direct Standard-SQL `QueryJobConfig` fields, and 17 sub-struct leaves (`ConnectionProperty`, `EncryptionConfiguration`, `TimePartitioning`, `RangePartitioning`/`PartitionRange`, `ScriptOptions`) onto `google.cloud.bigquery.dbapi.connect()` and `Connection.__init__()` creates a wide GA signature (with long names such as `default_query_job_config_destination_encryption_configuration_kms_key_name`) that requires additive updates whenever `ClientOptions`, `QueryJobConfig`, or BigQuery REST `ConnectionProperty` adds new keys (callers needing an unmapped server-side `ConnectionProperty` before a library release can pass `connect_args={"client": ...}` or `execution_options(job_config=...)`). Note also that `default_query_job_config_labels` remains a `dict[str, str]` (encoded as `k:v,k2:v2` in URLs), so passing `connect_args={"default_query_job_config_labels": ...}` replaces URL-supplied labels shallowly. Mitigate drift by grouping the parameter list cleanly with clear docstrings and adding a unit test in `google-cloud-bigquery` asserting that every non-legacy public property of `ClientOptions`, `QueryJobConfig`, and its flattened sub-structs is either explicitly mapped or explicitly listed as excluded.
* **11 existing unprefixed URL query keys deprecated for `2.0.0`:** Existing connection URLs and `alembic.ini` files using `?dry_run=`, `?maximum_bytes_billed=`, `?labels=`, `?priority=`, `?use_query_cache=`, `?destination=`, `?clustering_fields=`, `?create_disposition=`, `?write_disposition=`, `?schema_update_options=`, or `?destination_encryption_configuration=` will emit `LegacyQueryParameterFutureWarning` in `1.x` and require renaming to `?default_query_job_config_<field>=` before `2.0.0`. Mitigate with an extended `1.x` deprecation window and actionable warning messages naming the exact replacement key.
* **Eager local file/base64 loading in `create_connect_args()`:** Loading `?credentials_path=` and `?credentials_base64=` inside `create_connect_args()` means (1) passing a missing `?credentials_path=` or invalid `?credentials_base64=` fails in `create_engine()` even if `connect_args={"credentials": ...}` or `connect_args={"client": ...}` is also supplied, and (2) `pool_recycle` reuses the `Credentials` object loaded at `create_engine()` rather than re-reading rotated key files from disk (matching `1.19.0`; callers needing dynamic key rotation use ADC / Workload Identity / `DialectEvents.do_connect`).
* **`client_options_credentials_file` hostless-URL ordering gap in `google-cloud-core`:** Passing `client_options_credentials_file` on a hostless URL (`bigquery://`) without `GOOGLE_CLOUD_PROJECT` or ambient ADC fails with `EnvironmentError` because [`_ClientProjectMixin.__init__`](../../../google-cloud-core/google/cloud/client/__init__.py) runs before `Client.__init__` loads `credentials_file`. Document that callers using `client_options_credentials_file` must specify a project in the URL or `connect_args={"project": ...}` (or pass `connect_args={"credentials": google.auth.load_credentials_from_file(...)[0]}`).
* **OAuth2 / STS / IAM token-exchange amplification under `NullPool` and `QueuePool` overflow:** Each newly opened `dbapi.Connection` creates a fresh `bigquery.Client` and eagerly calls `client._ensure_bqstorage_client()` (opening a gRPC channel even for reflection, DDL, or `pool_pre_ping`). Mitigate by documenting **`connect_args={"credentials": shared_creds}`** (reuses cached OAuth tokens across short-lived connections while keeping per-connection client teardown), `connect_args={"prefer_bqstorage_client": False}` for metadata/small-query engines, and `QueuePool` sizing in `README.rst`, and tracking lazy `BigQueryReadClient` creation in `dbapi.Connection` under Future Improvements.
* **`-W error` blast radius on `FutureWarning` subclasses:** `DialectKeywordArgumentFutureWarning` and `LegacyQueryParameterFutureWarning` are visible by default in `1.x` and break `-W error` suites (including applications running older Apache Superset versions) until filtered by category or upgraded. Mitigate with dedicated filterable warning classes, copy-paste migration snippets, and proactive Apache Superset migration ahead of `2.0.0`.
* **Dependency floor bump (`google-cloud-bigquery>=3.48.0`) & downgrade hazard:** Raising `google-cloud-bigquery` from `>=3.20.1` to `>=3.48.0` pulls `google-api-core[grpc]>=2.28.0` (making `grpcio` mandatory even without `[bqstorage]`) and requires PyPI publication of `3.48.0` ahead of Stage 1d CI. Callers adopting flat `connect_args`, `?billing_project_id=`, `?client_options_*=`, or `?default_query_job_config_*=` must pin `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0`.
* **Telemetry `client_info` ignored with `client=`, custom `module=` / `creator=` / `pool=`, and `os.fork()`:** Explicit `dbapi.connect(client=my_client, client_info=custom)` silently ignores `client_info`; `dbapi.Connection.__init__()` currently calls `_ensure_bqstorage_client()` without `client_info` (attributing Storage Read API traffic as `pandas-gbq`); `do_execute_no_params()` / `do_executemany()` still do not forward `execution_options["job_config"]`; custom `creator=`/`pool=` bypass `connect()` warnings; and post-connect `os.fork()` with `bqstorage` (`grpcio`) remains fork-unsafe.

---

## Alternatives Considered

### Connection-Arguments and DB-API Boundary Alternatives

#### 1. Keep client/auth kwargs on `BigQueryDialect.__init__` with `create_connect_args() -> ([], {})` and upstream `close_client` (prior draft of this document)

* **Pros:** Avoids deprecating existing `1.x` top-level `create_engine()` kwargs and flat `alembic.ini` keys (`sqlalchemy.location`, `sqlalchemy.credentials_path`), adds only one parameter (`close_client`) to `google.cloud.bigquery.dbapi.connect()`, and keeps eager validation inside `create_engine()`.
* **Cons:** Violates standard SQLAlchemy dialect conventions (first-party dialects reserve `Dialect.__init__` for SQLAlchemy-layer behavior such as `arraysize`, reflection, and type conversion, routing driver/auth/transport options through `create_connect_args(url)` + `connect_args` → `dbapi.connect()`); prevents tools exposing only `(url, connect_args)` (such as BI connectors and Airflow hooks) from passing client/auth options; hides URL-derived parameters from `DialectEvents.do_connect`; and requires `BigQueryDialect.connect()` to construct `bigquery.Client` and manage an upstream `close_client=True` ownership flag.
* **Reason for Rejection:** Expanding upstream `dbapi.connect()` with flat parameters lets `dbapi.Connection` own `bigquery.Client` natively, exposes all URL parameters to `DialectEvents.do_connect`, and lets `2.0.0` remove `BigQueryDialect.connect()` completely.

#### 2. Return `([], {})` from `create_connect_args(url)` while expanding `dbapi.connect()` (raising `ValueError` on all URL-vs-`connect_args` overlaps)

* **Pros:** Delivers strictly caller `connect_args` to `BigQueryDialect.connect()`, enabling unconditional `ValueError` on any URL-vs-`connect_args` overlap without object-identity sentinel tracking.
* **Cons:** Breaks standard SQLAlchemy `create_connect_args(url) -> _cparams` flow, hides URL parameters from `DialectEvents.do_connect`, and requires maintaining a permanent `BigQueryDialect.connect()` override in `2.0.0`.
* **Reason for Rejection:** Relaxing same-key URL-vs-`connect_args` `ValueError` to SQLAlchemy's standard shallow `.union()` override and flattening nested parameters eliminates composite clobbering while letting `BigQueryDialect` inherit `DefaultDialect.connect()` verbatim in `2.0.0`.

#### 3. Pass nested `client_options` and `default_query_job_config` objects on `dbapi.connect()` (or pack prefixed URL keys into nested objects like `MySQLDialect_mysqldb`)

* **Pros:** Mirrors `bigquery.Client.__init__` and `spanner_dbapi.connect()` with only ~8 keyword-only parameters on `dbapi.connect()`, and automatically tracks future `ClientOptions` and `QueryJobConfig` fields without signature updates.
* **Cons:** SQLAlchemy's shallow `immutabledict(_cparams).union(connect_args)` replaces the entire nested object whenever URL and `connect_args` set sibling subfields—passing `connect_args={"client_options": {"universe_domain": "..."}}` wipes URL `?scopes=`, passing `connect_args={"default_query_job_config": QueryJobConfig(labels=...)}` wipes URL `?dry_run=true` and `/dataset`, and passing `connection_properties` wipes `dataset_project_id`. Additionally, `DialectEvents.do_connect` listeners receive shared references to mutable nested objects and can corrupt state across pooled connections.
* **Reason for Rejection:** Recursively flattening all fixed-schema structs (`ClientOptions`, `QueryJobConfig`, `ConnectionProperty`, `EncryptionConfiguration`, `TimePartitioning`, `RangePartitioning`/`PartitionRange`, `ScriptOptions`) into prefixed leaf parameters makes every subfield compose cleanly under SQLAlchemy's shallow `.union()` and work in `alembic.ini`.

#### 4. Unprefixed `QueryJobConfig` parameter names or permanent unprefixed URL aliases

* **Pros:** Leaving `QueryJobConfig` kwargs unprefixed (`dry_run`, `maximum_bytes_billed`, `labels`) avoids deprecating the 11 existing unprefixed URL keys; keeping the 11 unprefixed keys as permanent URL aliases in `parse_url()` avoids breaking existing URL strings while prefixing `dbapi.connect()`.
* **Cons:** Unprefixed kwargs place ~24 job-config names (including `labels`, `reservation`, `priority`, and `destination`) directly on `dbapi.connect()`, risking collisions with future `bigquery.Client` parameters. Permanent aliases maintain two URL spellings indefinitely (requiring dual-key conflict checks) and break 1:1 URL-to-`connect_args` naming. Mixing prefixed and unprefixed names by collision likelihood creates an unpredictable API where callers must look up each field individually.
* **Reason for Rejection:** Uniform `client_options_<field>` and `default_query_job_config_<field>` prefixing (with `LegacyQueryParameterFutureWarning` in `1.x` ahead of `2.0.0` removal) provides one predictable naming rule across URLs, `connect_args`, `do_connect`, and `dbapi.connect()`.

#### 5. JSON-encoded URL query values or `**kwargs` prefix matching for dynamic `labels` keys

* **Pros:** JSON strings in URL query parameters can represent arbitrary nested structs without flattening; accepting `**kwargs` on `dbapi.connect()` for `default_query_job_config_labels_<user_key>` allows merging individual labels across URL and `connect_args`.
* **Cons:** Percent-encoded JSON is difficult to read and requires `%%` double-escaping in `alembic.ini` (`configparser`); accepting `**kwargs` on `dbapi.connect()` breaks the explicit typed-signature constraint and weakens static type checking for typoed keys.
* **Reason for Rejection:** Keeping `default_query_job_config_labels: Optional[dict[str, str]]` as an explicit typed parameter encoded via `parse_url.py`'s existing `k:v,k2:v2` URL convention (and comma separation for string lists) keeps URLs readable in `alembic.ini` and keeps `dbapi.connect()` strictly typed with no `**kwargs`.

#### 6. Unconstrained `**kwargs` forwarding to `bigquery.Client` on `dbapi.connect()`

* **Pros:** Forwards future `bigquery.Client.__init__` parameters automatically without modifying `dbapi.connect()`.
* **Cons:** Exposes private `_http` and non-query `default_load_job_config` on a GA PEP 249 function, degrades `mypy` and Sphinx documentation, and turns typoed kwargs combined with `client=` into misleading mutual-exclusion `ValueError`s instead of `TypeError`.
* **Reason for Rejection:** Explicit keyword-only typed parameters keep private internals out of the GA API and preserve accurate `TypeError` diagnostics.

#### 7. Intercept client/auth options in `BigQueryDialect.connect()` without changing `google.cloud.bigquery.dbapi.connect()`

* **Pros:** Enables `(url, connect_args)` tools without expanding `google-cloud-bigquery`'s DB-API signature.
* **Cons:** Violates SQLAlchemy's core contract that `connect_args` matches `BigQueryDialect.import_dbapi().connect()` (breaking `creator=lambda: dbapi.connect(...)`), keeps `BigQueryDialect` constructing `bigquery.Client`, and still requires upstream `close_client`.
* **Reason for Rejection:** Expanding `google.cloud.bigquery.dbapi.connect()` upstream aligns `connect_args` 1:1 with `import_dbapi().connect()` and benefits standalone PEP 249 callers too.

#### 8. Thin `sqlalchemy_bigquery.dbapi` (or `_dbapi`) wrapper subpackage or copying `google.cloud.bigquery.dbapi` into `sqlalchemy-bigquery`

* **Pros:** Decouples `sqlalchemy-bigquery`'s `connect()` signature from `google-cloud-bigquery` release cycles.
* **Cons:** Creates a competing BigQuery DB-API surface (or duplicates ~1,500 lines across six modules), breaks `BigQueryDialect.import_dbapi() is google.cloud.bigquery.dbapi` and `create_engine(..., module=google.cloud.bigquery.dbapi)`, and still requires upstream `google-cloud-bigquery` teardown fixes (`bigquery.Client.close()` and `Connection.close()`).
* **Reason for Rejection:** Expanding upstream `google.cloud.bigquery.dbapi.connect()` preserves one canonical BigQuery DB-API module.

### Lifecycle, Compatibility, and Documentation Alternatives

#### 9. Deprecating URL credential parameters (`?credentials_path=`, `?credentials_base64=`) alongside `__init__` kwargs

* **Pros:** Removes service-account loading code and `_CredentialsHidingURL` redaction from `sqlalchemy-bigquery`.
* **Cons:** Breaks `alembic.ini` (`sqlalchemy.url`) and URL-only connectors that cannot pass Python `Credentials` objects in `connect_args`.
* **Reason for Rejection:** Keeping URL credential parameters preserves `alembic.ini` and URL-only workflows while migrating Python callers to `connect_args={"credentials": ...}`.

#### 10. Overriding upstream `google-cloud-core` project precedence (`credentials.project_id > GOOGLE_CLOUD_PROJECT`)

* **Pros:** Avoids any `1.x` → `2.0.0` project-resolution shift on hostless URLs with explicit service-account credentials when `GOOGLE_CLOUD_PROJECT` is set.
* **Cons:** Contradicts `google-cloud-core`'s intentional precedence (`explicit project > GOOGLE_CLOUD_PROJECT > credentials.project_id > ADC`, per `python-cloud-core#27`): an explicitly passed standalone `project` (via URL host, `?billing_project_id=`, or `connect_args["project"]`) always overrides `GOOGLE_CLOUD_PROJECT`, and only when `project` is omitted does `GOOGLE_CLOUD_PROJECT` take precedence over `credentials.project_id`. Overriding that rule causes `sqlalchemy-bigquery` to ignore environment project selection on hostless URLs unlike `google.cloud.bigquery.Client`.
* **Reason for Rejection:** Following upstream `google-cloud-core` precedence (staged with `HostlessProjectPrecedenceFutureWarning` in `1.x` before switching in `2.0.0`) keeps project resolution consistent across Google Cloud Python libraries.

#### 11. Value-matching URL host/dataset against `client.project` / `default_dataset` when `connect_args={"client": ...}` is passed

* **Pros:** Avoids breaking callers whose URL happens to repeat the exact project and dataset already configured on `my_client`.
* **Cons:** Requires fragile equality checks (`DatasetReference` vs. `str`, cross-project `dataset_project_id`), still lets subsequent client mutations diverge from the URL, and prevents deleting `BigQueryDialect.connect()` in `2.0.0`.
* **Reason for Rejection:** Unconditional `1.x` warning → `2.0.0` `ValueError` enforced natively by `dbapi.connect()` is unambiguous and removes `BigQueryDialect.connect()` in `2.0.0`.

#### 12. One lazily created shared `bigquery.Client` per `Engine` (or a dialect-level `Credentials` cache) instead of one `bigquery.Client` per pooled `dbapi.Connection`

* **Pros:** Avoids multiple `requests.Session` pools and per-checkout OAuth token exchanges under `NullPool` or `QueuePool` burst overflow.
* **Cons:** Overrides SQLAlchemy's user-configured pooling contract (`NullPool`, `engine.dispose()` during active checkouts, and `os.fork()` safety) and introduces custom dialect locking and fork-invalidation state.
* **Reason for Rejection:** Matching SQLAlchemy's one-driver-connection-per-pool-slot model keeps pooling predictable; callers who want shared OAuth tokens pass `connect_args={"credentials": shared_creds}` or configure `QueuePool` / `StaticPool`.

#### 13. Using `DeprecationWarning` instead of `FutureWarning` for deprecated `__init__` kwargs, or committing to a mandatory three-version (`1.x` → `2.0.0` → `3.0.0`) schedule

* **Pros:** `DeprecationWarning` avoids breaking `-W error` production runs for users of older Apache Superset versions; a mandatory `3.0.0` schedule guarantees a full `2.x` migration window.
* **Cons:** `DeprecationWarning` is silent by default in production Python runs, delaying migration until `2.0.0` breaks callers; carrying deprecated `__init__` kwargs across both `1.x` and `2.x` increases multi-year maintenance under 100% branch coverage.
* **Reason for Rejection:** `FutureWarning` subclasses maximize migration visibility during an extended `1.x` runway paired with a proactive upstream Apache Superset upgrade PR ahead of `2.0.0`, while isolating `_LegacyInitConfig` keeps `3.0.0` deferral available as a backup plan if `2.0.0` ships early.

#### 14. Creating a third design document in `docs/designs/`

* **Pros:** Preserves the earlier unmerged `close_client` / `([], {})` draft verbatim for comparison.
* **Cons:** Leaves three contradictory unmerged design documents in `docs/designs/` while [`base.py`](../../sqlalchemy_bigquery/base.py) points contributors directly to `engine-and-connection-lifecycle.md`.
* **Reason for Rejection:** Revising `engine-and-connection-lifecycle.md` and reconciling `configurable-oauth-scopes.md` in place maintains a single two-document source of truth.

---

## Additional Resources

* SQLAlchemy 2.1 docs: [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) (also [2.0 Engine Configuration](https://docs.sqlalchemy.org/en/20/core/engines.html) and [1.4 Engine Configuration](https://docs.sqlalchemy.org/en/14/core/engines.html))
* BigQuery REST API v2: [`ConnectionProperty`](https://cloud.google.com/bigquery/docs/reference/rest/v2/ConnectionProperty) and [`JobConfigurationQuery`](https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#jobconfigurationquery)
* Companion design: [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Offline SQL generation / credential-free `create_engine()` motivation: [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)
* Upstream project precedence decision (`GOOGLE_CLOUD_PROJECT > credentials.project_id`): [`googleapis/python-cloud-core#27`](https://github.com/googleapis/python-cloud-core/issues/27)
* Package end-user documentation: [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/reference.rst`](../reference.rst), and [`docs/alembic.rst`](../alembic.rst)
* Packaging and dependency metadata: [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt)
* BigQuery DB-API and Client implementation (sibling package): [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) and [`client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py)

---

## Future Improvements

> **Proposed — not implemented yet.** Out-of-scope follow-ups outside the active Lifecycle and OAuth Scopes designs. Move an item to a dedicated design document or GitHub issue when active, and delete its row in the PR that ships it.

| Item | Impacted area | Notes |
| :--- | :--- | :--- |
| Lazy `BigQueryReadClient` creation in `dbapi.Connection` | `google-cloud-bigquery` `dbapi/connection.py` | Defer `_ensure_bqstorage_client()` until `_bqstorage_fetch()` so reflection, DDL, and `pool_pre_ping` checkouts do not open unused gRPC channels. |
| Storage Read API `client_info` attribution | `google-cloud-bigquery` `dbapi/connection.py` | Propagate `sqlalchemy-bigquery` user-agent token to auto-created `BigQueryReadClient` instances (currently attributed as `pandas-gbq`). |
| Forward `execution_options["job_config"]` in `do_execute_no_params()` & defensive copy in `Cursor._execute()` | `sqlalchemy_bigquery/base.py`, `google-cloud-bigquery` `dbapi/cursor.py` | Ensure parameterless SQL preserves `QueryJobConfig(labels=...)`, avoid in-place `query_parameters` mutation on shared caller `job_config`, and chain `raise exceptions.DatabaseError(exc) from exc`. |
| Package-wide public API and extras policy | `sqlalchemy_bigquery/`, `docs/reference.rst`, `setup.py` | Separate design covering module visibility (`base.py`, `parse_url.py`, `provision.py`, `requirements.py`), full `docs/reference.rst` coverage of types/`safe_cast`/`STRUCT`, and the `geography`/`GeoAlchemy2` extra. |
| Fix `client_options.credentials_file` hostless project resolution | `google-cloud-core` `google/cloud/client/__init__.py` | Coordinate with `@googleapis/cloud-sdk-python-team` so `_ClientProjectMixin` can discover `project_id` from `client_options.credentials_file` when `project=None`. |
| Reject repeated URL query keys uniformly & audit unsupported URL slots (`username`, `password`, `port`) | `sqlalchemy_bigquery/parse_url.py` | Replace accidental `AttributeError`/`TypeError` on `tuple` values across remaining URL keys with `ValueError`; evaluate rejecting placeholder `username`/`password`/`port` in a future major release. |
| Minor repo housekeeping | `sqlalchemy_bigquery/_helpers.py`, `docs/conf.py`, `tests/conftest.py` | Fix `user_agent` annotation (`Optional[ClientInfo]` → `Optional[str]`); update legacy `github_repo` (`python-bigquery-sqlalchemy` → `googleapis/google-cloud-python`) in `docs/conf.py`; remove redundant test-only `bigquery.bigquery` registration in `tests/conftest.py`. |
| Drop EOL SQLAlchemy 1.4 support & evaluate async DB-API | `BigQueryDialect.dbapi()`, `setup.py` | Remove SQLAlchemy 1.4 compatibility branches once `setup.py` raises its lower bound to `sqlalchemy>=2.0` (`b/598317359`); revisit `create_async_engine()` only if an async BigQuery DB-API exists. |

---

## Detailed Implementation Plan

### Target Files to Create/Modify

#### Upstream PR (`packages/google-cloud-bigquery/`, target `3.48.0`) — Flat DB-API Expansion & Safe Teardown

##### 1. [`../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) (Modify)

* **Type / Scope:** Upstream DB-API Python module.
* **Proposed Changes:**
  * Expand `connect()` and `Connection.__init__()` signatures to keep `(client=None, bqstorage_client=None, prefer_bqstorage_client=True)` positional and add the 51 explicit typed keyword-only parameters (5 top-level `bigquery.Client` params, 10 `client_options_*`, 19 direct `default_query_job_config_*`, and 17 recursively flattened sub-struct leaves for `connection_properties_*`, `destination_encryption_configuration_kms_key_name`, `time_partitioning_*`, `range_partitioning_*`, and `script_options_*`). Do not add `close_client`, `**kwargs`, or nested `client_options`/`default_query_job_config` parameters.
  * When `client is not None`: ignore `client_info` (telemetry-only), raise `ValueError` listing sorted conflicting parameter names if any of the other 50 client-building keyword arguments is non-`None`, and set `self._owns_client = False`.
  * When `client is None`: assemble `ClientOptions` (when any `client_options_*` is non-`None`) and `QueryJobConfig` (reconstructing `ConnectionProperty`, `EncryptionConfiguration`, `TimePartitioning`, `RangePartitioning`/`PartitionRange`, and `ScriptOptions` sub-objects, deep-copying mutable containers `labels`, `clustering_fields`, and `schema_update_options`, and deferring unqualified `default_query_job_config_default_dataset` strings); shallow-copy `client_info` via `copy.copy(client_info)`; build `bigquery.Client(...)`; set `self._owns_client = True`.
  * If `default_query_job_config_default_dataset` is an unqualified string (contains no `"."`), qualify it via `DatasetReference.from_string(value, default_project=client.project)` after `bigquery.Client(...)` initializes and assign it onto a deep copy of `client.default_query_job_config`.
  * Guard `_ensure_bqstorage_client()` and post-init `default_dataset` attachment inside `try/except` so an owned `bigquery.Client` is closed (suppressing secondary close errors) before re-raising if initialization fails.
  * In `Connection.close()`, isolate REST `self._client.close()` from owned `BigQueryReadClient` transport and `_grpc_channel` close using `try/finally` so a REST teardown error never skips closing the gRPC channel.
  * Update docstrings for `connect()` and `Connection` documenting every parameter, mutual-exclusion behavior, `client_info` exemption, and the `JOB_CREATION_OPTIONAL` `Cursor.query_job` caveat.

##### 2. [`../../../google-cloud-bigquery/google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) (Modify)

* **Type / Scope:** Upstream BigQuery client teardown bugfix.
* **Proposed Changes:**
  * Update `Client.close()` to check `if self._http_internal is not None:` before closing `_auth_request.session` (guarded via `getattr` for custom `_http` objects lacking `_auth_request`) and `self._http_internal`, isolating REST session close from `_shared_bqstorage_client._transport.close()` via `try/finally` so closing an unused client never instantiates `AuthorizedSession` or runs mTLS hooks.

##### 3. [`../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py) & [`../../../google-cloud-bigquery/tests/unit/test_client.py`](../../../google-cloud-bigquery/tests/unit/test_client.py) (Modify)

* **Type / Scope:** Upstream unit test suites.
* **Proposed Changes:**
  * Add unit tests covering all 51 keyword-only parameters, `ClientOptions` and `QueryJobConfig` sub-struct reconstruction (`ConnectionProperty`, `EncryptionConfiguration`, `TimePartitioning`, `RangePartitioning`/`PartitionRange`, `ScriptOptions`), unqualified `default_query_job_config_default_dataset` qualification against `client.project`, `client_info` copy protection and exemption when `client` is passed, `ValueError` on `client` + conflicting kwargs, `TypeError` on unknown kwargs, `Connection.__init__` rollback on `_ensure_bqstorage_client()` error, isolated `Connection.close()` teardown, and `Client.close()` lazy `_http_internal` guard.
  * Add a drift-guard test inspecting `ClientOptions.__init__`, `QueryJobConfig` properties, and its flattened sub-struct `__init__` signatures to assert every non-legacy public property is either mapped on `dbapi.connect()` or explicitly listed in an exclusion set.

#### Companion Design Doc Reconciliation (in `packages/sqlalchemy-bigquery/`, before OAuth Scopes Phase 1)

##### 4. [`./configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) (Modify)

* **Type / Scope:** Companion contributor design document.
* **Proposed Changes:**
  * Replace `?scopes=` with `?client_options_scopes=` and replace `create_engine(..., client_options={"scopes": (...)})` recommendations/examples/warnings with `connect_args={"client_options_scopes": (...)}` and `?client_options_scopes=...`.
  * Remove duplicated `BigQueryDialect.connect()` / `([], {})` plumbing prose and reference [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) by section anchor for the connection lifecycle, while retaining ownership of OAuth scope narrowing, RFC 6749 §3.3 validation, credential-type behavior, `DefaultScopesFutureWarning`, and Phase 0a `normalize_client_options()`.

##### 5. [`./README.md`](./README.md) (Modify)

* **Type / Scope:** Contributor design doc index.
* **Proposed Changes:**
  * Update the summary table to document strict ownership boundaries and dependency order between [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (foundational DB-API expansion, flat `connect_args`, reflection SSOT, and `README.rst` modernization) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) (OAuth scope narrowing), noting that broader package-wide public API policy is deferred to a separate design.

#### Migration Stage 1a PR — `ParsedURL`, `?billing_project_id=`, Prefixed URL Keys, & Secret Masking

##### 6. [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Internal URL parser.
* **Proposed Changes:**
  * Mark the module non-public and replace the positional 9-tuple return value with a frozen `ParsedURL` dataclass holding top-level fields (`project_id`, `dataset_id`, `billing_project_id`, `location`, `arraysize`, `list_tables_page_size`, `credentials_path`, `credentials_base64`, `user_supplied_client`, `user_supplied_client_present`), flat tuple pairs (`client_options_params`, `job_config_params`), `legacy_unprefixed_keys`, and `unknown_query_keys`.
  * Pop and validate `?billing_project_id=`, the 7 URL-parseable `?client_options_<field>=` keys (`scopes`, `universe_domain`, `api_endpoint`, `quota_project_id`, `api_audience`, `api_key`, `credentials_file`), and all 32 URL-parseable `?default_query_job_config_<field>=` keys (15 direct scalar/list/dict fields + 17 flattened sub-struct leaves using comma separation for string sequences and `k:v,k2:v2` for `labels`).
  * Retain parsing for the 11 legacy unprefixed URL `QueryJobConfig` keys in `1.x` (mapping `?destination_encryption_configuration=` to `default_query_job_config_destination_encryption_configuration_kms_key_name`), recording them in `legacy_unprefixed_keys` and raising `ValueError` if a URL passes both the legacy unprefixed key and its prefixed equivalent.
  * Reject repeated non-`str` values for `user_supplied_client`, `billing_project_id`, and `client_options_*`, reject `default_dataset`/`dataset_id`/`project_id`/`default_query_job_config_default_dataset` in URL query, and reject Python-only object/callable fields (`query_parameters`, `table_definitions`, `udf_resources`, `client_options_client_cert_source`, `client_options_client_encrypted_cert_source`, `client_options_tracer_provider`) in URL query strings. Keep `parse_url()` side-effect-free (no warnings or I/O).

##### 7. [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Dialect URL consumption and secret masking.
* **Proposed Changes:**
  * Update `create_connect_args()` to consume `ParsedURL` fields (preserving temporary `1.x` compatibility until Stage 1d switches to flat `_cparams`).
  * Update `_CredentialsHidingURL` and `BigQueryDialect.engine_created()` to mask both `credentials_base64` and `client_options_api_key` in `render_as_string(hide_password=True)` and `repr(engine)`.

##### 8. [`../../tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) & [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Unit tests for URL parsing and secret redaction.
* **Proposed Changes:**
  * Update existing `parse_url()` assertions to `ParsedURL` fields; add branch-complete coverage for `?billing_project_id=`, all URL-parseable `?client_options_*=` and `?default_query_job_config_*=` keys (including flattened `connection_properties_*`, `time_partitioning_*`, `range_partitioning_*`, `script_options_*`, `destination_encryption_configuration_kms_key_name`, and `labels` `k:v`), legacy-vs-prefixed dual-key `ValueError`, unknown key recording, and `_CredentialsHidingURL` redaction of `client_options_api_key` across SQLAlchemy 1.4 and 2.x.

##### 9. [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Design doc baseline sync (repeated at the end of Stages 1b–1f and Stage 2).
* **Proposed Changes:**
  * Update `Current Lifecycle Architecture (Baseline Reference)` and `Appendix: Tracked Source Files & Maintenance` to reflect landed Stage 1a symbols (`ParsedURL`, extended `_CredentialsHidingURL`).

#### Migration Stage 1b PR — Live-Client Reflection SSOT, Checkout Leak Fix, Thread-Safe `create_job_config()`, & `engine_config_types`

##### 10. [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Reflection lifecycle, live-client resolution, and `.ini` scalar coercion.
* **Proposed Changes:**
  * Consolidate `Engine`-input checkout handling into three context-managed sites (`_get_table()`, `get_schema_names()`, `_get_table_or_view_names()`), removing duplicate `Engine` branches from `get_table_names()` and `get_view_names()`.
  * Add `_resolve_client_project_and_dataset(client)` reading `default_query_job_config.default_dataset` (`.project` / `.dataset_id`), `connection_properties["dataset_project_id"]`, and `client.project`, and update `_get_table_or_view_names()`, `_table_reference()`, `_get_table()`, and `get_schema_names()` to derive defaults from the checked-out `connection.connection._client` (with `1.x`-only legacy URL fallback when `connect_args={"client": my_client}` has no `default_dataset` or `dataset_project_id`).
  * Stop backfilling `self.project_id` and `self.billing_project_id` from `client.project` on hostless URLs; deep-copy `provided_config` in `create_job_config()`; and add `engine_config_types = {**DefaultDialect.engine_config_types, "arraysize": util.asint, "list_tables_page_size": util.asint}` on `BigQueryDialect`.

##### 11. [`../../tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`../../tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`../../tests/unit/test_view.py`](../../tests/unit/test_view.py), & [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Unit tests for reflection, checkout cleanup, and `.ini` coercion.
* **Proposed Changes:**
  * Verify `Engine` reflection checkouts are closed across all reflection methods, verify live-client reflection across `default_dataset.project != client.project` and `dataset_project_id`, verify `create_job_config()` deep-copy thread safety, and test `engine_from_config()` coercing string `arraysize` / `list_tables_page_size` to `int`.

#### Migration Stage 1c PR — User-Agent Telemetry, SQLAlchemy 2.0 `README.rst` Modernization, & CI Parity Check

##### 12. [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) & [`../../tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Telemetry helper and unit test.
* **Proposed Changes:**
  * Append `sqlalchemy-bigquery/<__version__>` after `sqlalchemy/<sqlalchemy.__version__>` inside `google_client_info()` while keeping 1-slot `USER_AGENT_TEMPLATE` compatibility, and add unit tests asserting both version tokens.

##### 13. [`../../noxfile.py`](../../noxfile.py) (Modify)

* **Type / Scope:** CI lint/docs configuration.
* **Proposed Changes:**
  * Add an automated check in the `lint` (or `lint_setup_py` / `docs`) session verifying that `README.rst` and `docs/README.rst` are both regular files (not symlinks) and byte-identical, failing CI on drift.

##### 14. [`../../README.rst`](../../README.rst) & [`../README.rst`](../README.rst) (Modify — byte-identical `100644` regular files)

* **Type / Scope:** PyPI and Sphinx end-user documentation.
* **Proposed Changes:**
  * Replace removed SQLAlchemy 1.4 snippets (`MetaData(bind=engine)`, `autoload=True`, broken `table().scalar()`, `engine.execute(...)`) with runnable SQLAlchemy 2.0 examples (`autoload_with=engine`, `select(func.count()).select_from(table)`, `with engine.connect() as conn:`, `text(...)`).
  * Fix dead/outdated links (`docs.sqlalchemy.org/en/20/dialects/`, `bigquerystorage.googleapis.com` for Storage API enablement, current `googleapis.dev` / `cloud.google.com` links, `SQLAlchemy` capitalization, and tab indentation).

#### Migration Stage 1d PR — Full Flat `_cparams` → Expanded `dbapi.connect()`, `google-cloud-bigquery>=3.48.0`, `_LegacyInitConfig`, & `sqlalchemy_bigquery.exceptions`

##### 15. [`../../setup.py`](../../setup.py) & [`../../testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) (Modify)

* **Type / Scope:** Packaging and lower-bound dependency pins.
* **Proposed Changes:**
  * Raise `google-cloud-bigquery>=3.48.0,<4.0.0` (and align transitive floors such as `google-api-core>=2.28.0,<3.0.0` if OAuth Scopes Phase 0a's `>=2.46.0` has not merged first, plus `packaging>=24.2.0` if required by `3.48.0`) in `setup.py` and pin matching lower bounds in `testing/constraints-3.11.txt`.

##### 16. [`../../sqlalchemy_bigquery/exceptions.py`](../../sqlalchemy_bigquery/exceptions.py) (Create)

* **Type / Scope:** Public exceptions and filterable warning module.
* **Proposed Changes:**
  * Define and export (`__all__`) `UserSuppliedClientFutureWarning(FutureWarning)`, `DialectKeywordArgumentFutureWarning(FutureWarning)`, `LegacyQueryParameterFutureWarning(FutureWarning)`, and `HostlessProjectPrecedenceFutureWarning(FutureWarning)` with clear docstrings documenting `1.x` emission and `2.x` inert retention.

##### 17. [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) & [`../reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Package root exports and Sphinx API reference.
* **Proposed Changes:**
  * Import and expose `exceptions` in `sqlalchemy_bigquery.__all__` and add an `Exceptions` section to `docs/reference.rst` using `.. automodule:: sqlalchemy_bigquery.exceptions`.

##### 18. [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** Internal helpers.
* **Proposed Changes:**
  * Add Python 3.11-compatible `_find_caller_stacklevel()` (skipping `sqlalchemy_bigquery`, `sqlalchemy` excluding `sqlalchemy.testing`, and `alembic`) for warning attribution.
  * Add `_load_service_account_credentials(credentials_path=None, credentials_info=None, credentials_base64=None)` returning an unscoped `service_account.Credentials` (restricted strictly to service-account JSON, zero network I/O) for `create_connect_args(url)`. Keep `create_bigquery_client()` intact as a backward-compatible helper for any direct unit tests/callers during `1.x`.

##### 19. [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Core dialect engine/connection lifecycle.
* **Proposed Changes:**
  * Isolate the 6 deprecated `__init__` client/auth kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) into frozen `_LegacyInitConfig` (shallow-copying `credentials_info` if a `Mapping`).
  * Rewrite `create_connect_args(url)` to perform zero BigQuery API or GCP auth I/O: parse `ParsedURL`, eagerly validate legacy `client_options`, emit `DialectKeywordArgumentFutureWarning`, `LegacyQueryParameterFutureWarning`, and `UserSuppliedClientFutureWarning` after validation succeeds, load local `service_account.Credentials` if URL/legacy credentials are set, unpack legacy `client_options` into `client_options_*`, record `self._legacy_cparam_keys`, and return a fresh mutable `dict` containing 100% of URL/legacy-derived flat `dbapi.connect()` kwargs (`client_info`, `project`, `location`, `credentials`, `client_options_*`, `default_query_job_config_*`).
  * Replace `BigQueryDialect.connect()` with the minimal temporary `1.x` bridge (handling `?user_supplied_client=true` without `client`, `1.x` `client_options_scopes` 3-scope default fallback when `client` is absent and `cparams.get("client_options_scopes") is None`, and `1.x` hostless `GOOGLE_CLOUD_PROJECT` warning + preservation, delegating via `super().connect(...)`).

##### 20. [`../../README.rst`](../../README.rst) & [`../README.rst`](../README.rst) (Modify — byte-identical `100644` regular files)

* **Type / Scope:** End-user connection configuration, pooling, and migration guide.
* **Proposed Changes:**
  * Reorganize `Usage` around flat `connect_args` and matching URL query keys (`?billing_project_id=`, `?client_options_*=`, `?default_query_job_config_*=`, `k:v` `labels`, comma-separated lists) plus SQLAlchemy-layer dialect kwargs (`arraysize`, `list_tables_page_size`).
  * Replace the old `?user_supplied_client=True` + `bigquery://some-project/some-dataset` snippet with bare `"bigquery://"` + `connect_args={"client": custom_bq_client}` (documenting live-client reflection and `connect_args={"credentials": shared_creds}` as the multi-dataset/pooling alternative).
  * Document pooling economics (`QueuePool` vs. `NullPool`, `prefer_bqstorage_client=False`, `connect_args={"credentials": shared_creds}`), pre- vs. post-connect `os.fork()`, `client_options_credentials_file` hostless-URL & trusted-URL caveats, `1.x` deprecation warnings with `warnings.filterwarnings(..., category=...)` examples, and minimum version pins (`sqlalchemy-bigquery >= 1.20.0`, `google-cloud-bigquery >= 3.48.0`).

##### 21. [`../../tests/unit/conftest.py`](../../tests/unit/conftest.py) & [`../../tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Unit test fake DB-API and fixtures.
* **Proposed Changes:**
  * Update `fauxdbi.Connection.__init__()` and `FauxClient` so `Connection` accepts all 51 flat keyword-only parameters, constructs `FauxClient` internally when `client is None` (assembling `default_query_job_config` including qualified `default_dataset` and `connection_properties` for live-client reflection tests), ignores `client_info` when `client` is passed, mirrors `dbapi.Connection`'s `client`-vs-kwarg `ValueError`, and implements `FauxClient.close()` safely without closing the shared in-memory `sqlite3` connection.
  * Update `faux_conn` in `tests/unit/conftest.py` to remove the obsolete `_helpers.create_bigquery_client` patch now that `BigQueryDialect` delegates directly to `dbapi.connect()`.

##### 22. [`../../tests/unit/test_exceptions.py`](../../tests/unit/test_exceptions.py) (Create), [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`../../tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), [`../../tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), & [`../../tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Unit test suites targeting 100% branch coverage across SQLAlchemy 1.4.41 and 2.x.
* **Proposed Changes:**
  * Add `test_exceptions.py` testing warning hierarchy, exports, and caller-frame `stacklevel`.
  * Update `test_engine.py` (including replacing unpadded non-JSON `FAKE_CREDENTIALS_BASE64` with a valid mock/service-account payload or helper mock where eager local loading runs), `test_universe_domain.py`, `test_sqlalchemy_bigquery.py`, and `test_helpers.py` to cover flat `connect_args`, shallow `.union()` per-field composition across URL + `connect_args`, `DialectEvents.do_connect` visibility of flat URL `_cparams`, bare `bigquery://` + `connect_args={"client": ...}`, hostless `bigquery:///my_dataset`, `HostlessProjectPrecedenceFutureWarning`, `DialectKeywordArgumentFutureWarning`, `LegacyQueryParameterFutureWarning`, `UserSuppliedClientFutureWarning`, and `1.x` `client_options_scopes` preservation when sibling `client_options_*` keys are passed.

#### Migration Stage 1e PR — `UnknownQueryParameterFutureWarning`

##### 23. [`../../sqlalchemy_bigquery/exceptions.py`](../../sqlalchemy_bigquery/exceptions.py), [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`../../tests/unit/test_exceptions.py`](../../tests/unit/test_exceptions.py), & [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Unknown URL query parameter warning and unit tests.
* **Proposed Changes:**
  * Add `UnknownQueryParameterFutureWarning(FutureWarning)` to `exceptions.py` and emit it in `create_connect_args()` after eager validation succeeds whenever `parsed.unknown_query_keys` is non-empty, formatting only sorted, sanitized, length- and count-bounded key names (never echoing `url` or values). Add unit tests verifying redaction and filtering.

#### Migration Stage 1f PR — `ClientOptionConflictFutureWarning`

##### 24. [`../../sqlalchemy_bigquery/exceptions.py`](../../sqlalchemy_bigquery/exceptions.py), [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`../../tests/unit/test_exceptions.py`](../../tests/unit/test_exceptions.py), [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`../../tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), & [`../../tests/unit/test_view.py`](../../tests/unit/test_view.py) (Modify)

* **Type / Scope:** Legacy client-option conflict warning and `1.x` stripping shim.
* **Proposed Changes:**
  * Add `ClientOptionConflictFutureWarning(FutureWarning)` to `exceptions.py`.
  * In `BigQueryDialect.connect()`, when a caller-supplied `client` is combined with legacy `_cparams` keys (`self._legacy_cparam_keys`), emit `ClientOptionConflictFutureWarning` naming the offending keys and strip `self._legacy_cparam_keys` before `super().connect(...)` (while letting new `?billing_project_id=`, `?client_options_*=`, `?default_query_job_config_*=`, or explicit `connect_args` client-building keys raise `ValueError` immediately in `dbapi.connect()`). Also warn when deprecated `__init__` kwargs overlap URL parameters. Update unit tests across `test_engine.py`, `test_universe_domain.py`, and `test_view.py`.

#### External Ecosystem Rollout Gate (Ahead of Stage 2 `2.0.0`)

##### 25. External Repository: `apache/superset` (`superset/db_engine_specs/bigquery.py` and BigQuery engine spec tests)

* **Type / Scope:** Downstream open-source integrator upgrade PR.
* **Proposed Changes:**
  * Contribute an upstream PR to Apache Superset migrating `BigQueryEngineSpec` off deprecated `create_engine(..., credentials_info=...)` onto `connect_args={"credentials": service_account.Credentials.from_service_account_info(...)}` (and flat `connect_args` where applicable), verified against `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0`, so Superset users have a clean upgrade path ahead of `sqlalchemy-bigquery 2.0.0`.

#### Migration Stage 2 PR (`2.0.0`) — Delete `BigQueryDialect.connect()` & Strict Cutover

##### 26. [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Strict URL parsing for `2.0.0`.
* **Proposed Changes:**
  * Remove `user_supplied_client` handling (raising `ValueError` directing callers to pass `connect_args={"client": ...}` on bare `"bigquery://"`); remove the 11 legacy unprefixed URL `QueryJobConfig` keys; and raise `ValueError` on any unrecognized URL query key (reporting sanitized, bounded sorted key names only).

##### 27. [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Remove `BigQueryDialect.connect()` override and legacy adapters.
* **Proposed Changes:**
  * **Delete `BigQueryDialect.connect()` completely** so `BigQueryDialect` inherits `DefaultDialect.connect()` verbatim (automatically dropping `1.x` 3-scope injection so `bigquery.Client.SCOPE` applies natively, switching hostless URL project precedence to upstream `google-cloud-core`, and relying directly on `dbapi.connect()` for `client`-vs-kwarg `ValueError`).
  * Delete `_LegacyInitConfig` and remove the 6 deprecated client/auth kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) from `BigQueryDialect.__init__()` *(backup plan: if `2.0.0` must ship before downstream integrators have migrated, retain only `_LegacyInitConfig` through `2.x` and delete it in `3.0.0`)*.
  * Delete the `1.x` reflection URL fallback for `connect_args={"client": ...}` so reflection reads strictly from live `connection.connection._client`.

##### 28. [`../../sqlalchemy_bigquery/exceptions.py`](../../sqlalchemy_bigquery/exceptions.py), [`../reference.rst`](../reference.rst), [`../../README.rst`](../../README.rst), [`../README.rst`](../README.rst), [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`./README.md`](./README.md), & Unit Test Suites (Modify)

* **Type / Scope:** `2.0.0` inert warning retention, migration guide, and tests.
* **Proposed Changes:**
  * Keep retired `1.x` warning classes defined in `sqlalchemy_bigquery/exceptions.py` as documented inert classes through `2.x` (scheduled for removal in `3.0.0`) so cross-version `warnings.filterwarnings` imports do not fail.
  * Update `README.rst`, `docs/README.rst`, `docs/reference.rst`, and design docs to `2.0.0` steady-state behavior and add a `2.0.0` migration guide; update `tests/unit/test_parse_url.py`, `test_engine.py`, `test_universe_domain.py`, `test_sqlalchemy_bigquery.py`, `test_view.py`, and `test_exceptions.py` to assert `2.0.0` strict `ValueError`/`TypeError` behavior and inert warning class imports at 100% branch coverage.

### Explicitly Untouched Files

* Sibling package `google-cloud-core` — no source edits required (`Client.close()` already guards `self._http_internal is not None`; `client_options.credentials_file` hostless project discovery is tracked under Future Improvements).
* `sqlalchemy_bigquery/geography.py`, `sqlalchemy_bigquery/_struct.py`, `sqlalchemy_bigquery/_types.py`, `sqlalchemy_bigquery/provision.py`, `sqlalchemy_bigquery/requirements.py`, and `docs/alembic.rst` — outside engine/connection lifecycle scope (broader package-wide public API and extras policy is deferred to a separate design).

### Verification Plan

**Prerequisites & session notes:**
* `protobuf_implementation='upb'` selects the default fast `upb` protobuf backend parametrized in `noxfile.py`.
* Run `rm -f .coverage` before running **both** `unit-3.11` (pinned to SQLAlchemy `1.4.41` via `testing/constraints-3.11.txt`) and `unit-3.15` (latest SQLAlchemy `2.x`) so both sessions accumulate into `.coverage` before `nox -s cover` verifies 100% branch coverage across SQLAlchemy version-guarded branches.
* Running `system` and `compliance` requires `GOOGLE_APPLICATION_CREDENTIALS` pointing to credentials with BigQuery dataset/table/job permissions in a test project.

#### Upstream PR (`packages/google-cloud-bigquery/`)

```bash
rm -f .coverage
nox -s unit-3.11 unit-3.15 unit_noextras
nox -s cover
nox -s mypy lint docs
```

#### `sqlalchemy-bigquery` PRs (`packages/sqlalchemy-bigquery/`, Stages `1a`–`1f` and Stage 2)

* **Unit Tests & 100% Branch Coverage (`.coveragerc`: `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting, Packaging & Automated `README.rst` Parity (enforced in `noxfile.py` starting Stage 1c):**
  ```bash
  nox -s lint lint_setup_py
  diff -u README.rst docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
  Confirm `diff -u` exits `0` and both files retain mode `100644` (not symlinks).
* **Sphinx & DocFX Builds (required on Stages 1c, 1d, 1e, 1f, and Stage 2):**
  ```bash
  nox -s docs docfx
  find docs/_build/html -iname '*design*'
  ```
  Confirm `nox -s docs` passes under `-W` (warnings as errors), no design documents appear in published HTML, and `reference.html` / `docfx_yaml/toc.yml` render `sqlalchemy_bigquery.exceptions`.
* **Prerelease Dependencies, System & Compliance Suites:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
* **Downstream Integrator Gate (before Stage 2 `2.0.0` release):**
  Verify Apache Superset's BigQuery test suite passes against `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0` with the upgraded `BigQueryEngineSpec` PR and zero `DialectKeywordArgumentFutureWarning` emissions.

---

## Appendix: Tracked Source Files & Maintenance

Run maintenance reviews periodically and on PRs touching any file below, the `sqlalchemy` version range in [`setup.py`](../../setup.py), or SQLAlchemy minor/major bumps. Only currently implemented symbols belong in this table; add new symbols (`ParsedURL`, `_LegacyInitConfig`, `_resolve_client_project_and_dataset`, `sqlalchemy_bigquery/exceptions.py`, `_find_caller_stacklevel`, `_load_service_account_credentials`) in the PRs that implement them. Sibling packages (`google-cloud-bigquery`, `google-cloud-core`) are excluded from this table to keep checks focused on modules owned here.

| File (relative to this document) | Tracked symbols (currently implemented) |
| :--- | :--- |
| [`../../setup.py`](../../setup.py) | `entry_points`, `install_requires`, `obsoletes` |
| [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) | `__all__`, optional `geography` import, `pybigquery` warning |
| [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | `BigQueryExecutionContext.create_cursor`, `_CredentialsHidingURL`, `BigQueryDialect.__init__`, `supports_statement_cache`, `dbapi`, `import_dbapi`, `create_job_config`, `do_execute`, `_should_use_credentials_from_url`, `create_connect_args`, `connect`, `engine_created`, `do_rollback`, `dialect`, `SqlalchemyBigqueryImpl` |
| [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) | `parse_boolean`, `parse_url` |
| [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | `USER_AGENT_TEMPLATE`, `SCOPES`, `google_client_info`, `_normalize_client_options`, `create_bigquery_client` |

---

*Drafted with EGM*
