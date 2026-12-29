# Engine and Connection Lifecycle

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** Contributors and reviewers working on `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer, plus maintainers implementing the `1.x` → `2.0.0` standardization roadmap.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0` (plus `HEAD` `?user_supplied_client=true` non-`None` `client` check in `BigQueryDialect.connect()`), declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Owners:** `@googleapis/bigquery-team`, `@googleapis/bigquery-dataframe-team` (per repository [`CODEOWNERS`](../../../../.github/CODEOWNERS)).
* **Companion designs:** [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md), [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* **Maintenance:** Revisit alongside PRs that touch tracked connection files, `google.cloud.bigquery.dbapi.connect()`, or the declared SQLAlchemy version range.

---

## Overview

**Design principle:** Compatibility with the SQLAlchemy ecosystem. `sqlalchemy-bigquery` should conform to SQLAlchemy's standard engine and connection contract (listed in [The Problem](#the-problem)) so tools built on SQLAlchemy—Alembic, Apache Superset, Airflow hooks, BI connectors, and user event listeners—work without BigQuery-specific workarounds.

This document maps SQLAlchemy's engine and connection APIs into `sqlalchemy-bigquery` and `google-cloud-bigquery`'s DB-API layer across two parts:

1. **[Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference)** documents how `sqlalchemy-bigquery` works today at `HEAD` (`1.19.0`), including parameter precedence, client ownership, and known quirks.
2. **[Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap)** specifies the structural roadmap in [Cross-Design Merge Sequence](#cross-design-merge-sequence) across upstream `google-cloud-bigquery` (standalone dependency floor bump `Order 0f`, then `3.48.0` assuming prerequisite `Order 0d` lands in `3.47.x` or the same minor release; `Stage 1a` pins the actual PyPI release containing `Order 1`) and `sqlalchemy-bigquery` (`1.x` → `2.0.0`): expanding `dbapi.connect()` with 46 explicit flat keyword-only parameters, moving `create_connect_args(url)` to zero-I/O flat `cparams`, adding `1.x` transition warnings and a temporary `1.20.0` lazy `Credentials` cache for legacy `_LegacyInitConfig` credentials (removed in `Stage 1c` `1.21.0` after Apache Superset migrates), deleting `BigQueryDialect.connect()` in `2.0.0`, and updating the Sphinx guides established by [`documentation-and-doctests.md`](./documentation-and-doctests.md).

When updating this document, cite relative repository paths and symbol names rather than line numbers, keep unimplemented changes outside [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference), and update both that section and [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance) in the PR that implements each stage.

---

## The Problem

`sqlalchemy-bigquery` is a third-party SQLAlchemy dialect. Callers and integrations (Alembic `engine_from_config()`, Flask-SQLAlchemy, Apache Superset, Airflow hooks, BI tools, and `DialectEvents.do_connect` listeners) interact through SQLAlchemy's standard engine and connection contract rather than constructing [`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) directly. That contract assumes four invariants:

1. `create_engine()` parses the URL with zero network or filesystem I/O and returns URL-derived driver arguments in `cparams`.
2. SQLAlchemy merges `connect_args` over `cparams` using a shallow dict `.union()` and exposes the merged dict to `DialectEvents.do_connect`.
3. `connect_args` maps 1:1 to `import_dbapi().connect()`, allowing the dialect to inherit `DefaultDialect.connect()` rather than intercepting driver arguments.
4. SQLAlchemy's `Pool` (`QueuePool`, `NullPool`, `pool_recycle`, `engine.dispose()`) governs driver-connection creation and teardown.

Today, `sqlalchemy-bigquery` breaks this SQLAlchemy contract in four ways, compounded by outdated end-user documentation:

* **Non-standard `BigQueryDialect.__init__` kwargs and nested config objects clash with `connect_args`:** Driver and authentication options (`location`, `billing_project_id`, [`client_options`](https://googleapis.dev/python/google-api-core/latest/client_options.html), `credentials_path`, `credentials_info`, `credentials_base64`) live as top-level `create_engine()` kwargs rather than `connect_args`, because [`google.cloud.bigquery.dbapi.connect()`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) accepts only `(client, bqstorage_client, prefer_bqstorage_client)`. Tools exposing only `(url, connect_args)` cannot pass those options, Python callers cannot pass a `google.auth.credentials.Credentials` object without building a `bigquery.Client`, and nested objects (`ClientOptions`, `QueryJobConfig`) are overwritten wholesale whenever SQLAlchemy merges URL `cparams` with `connect_args`.
* **Eager GCP authentication in `create_engine()`, `?user_supplied_client=true`, and a singleton client break pooling and offline SQL generation:** `BigQueryDialect.create_connect_args()` calls `google.auth.default()` (Application Default Credentials / ADC) and builds one shared `bigquery.Client` inside `create_engine()`. Offline SQL compilation without GCP credentials fails immediately ([`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459), [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)); callers passing `connect_args={"client": my_client}` must append `?user_supplied_client=true` to avoid loading ambient ADC; and the shared dialect-owned client ignores `NullPool`, `pool_recycle`, `engine.dispose()`, and pre-connect `os.fork()`, never closing its HTTP session.
* **Reflection-vs-execution target mismatch:** Reflection reads URL-parsed `self.project_id` and `self.dataset_id` on `BigQueryDialect`, while query execution uses `connection.connection._client` unchanged. Passing `create_engine("bigquery://url-project/url_dataset", connect_args={"client": my_client})` reflects tables from `url-project.url_dataset` with `schema=None`, then fails on `select(table)` with `400 Table name "..." missing dataset` or silently queries a different dataset configured on `my_client`. Any `connect_args` override of `project` or `default_query_job_config_default_dataset` creates the same divergence unless reflection reads from the live client.
* **Inconsistent precedence and silent drops:** Existing parameters have opposite silent precedence (`credentials_*` kwargs override URL, while URL overrides `location`, `arraysize`, and `list_tables_page_size`), and unrecognized URL query keys (such as `?scope=` or `?credential_base64=`) are silently dropped.
* **Outdated end-user documentation:** [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) still show SQLAlchemy 1.4 APIs removed in 2.0 (`MetaData(bind=engine)`, `autoload=True`, `engine.execute(...)`), teach the mismatched `bigquery://some-project/some-dataset?user_supplied_client=True` snippet, link to EOL SQLAlchemy 1.4 docs and the wrong API enablement URL for Storage API, and omit existing connection options (`billing_project_id`, `client_options`, `connect_args`) *(modernization in `1.19.x` is owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md); Stage 1a updates those guides for flat `connect_args` and URL keys)*.

---

## Goals

* **Upstream `google-cloud-bigquery` (`Order 0f` + `3.48.0`) — explicit flat DB-API parameters (building on [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md)):**
  * Raise `google-cloud-bigquery`'s dependency floors in a standalone prerequisite PR (`Order 0f`) to `google-cloud-core >= 2.4.2, < 3.0.0` and `google-auth[pyopenssl] >= 2.15.0, < 3.0.0` so `client_options_api_key` works across lower-bound installs instead of falling back to ambient ADC.
  * Expand `dbapi.connect()` and `dbapi.Connection.__init__()` with explicit, flat, keyword-only typed parameters covering `bigquery.Client`, lazy service-account `credentials_path` / `credentials_info`, supported [`ClientOptions`](https://googleapis.dev/python/google-api-core/latest/client_options.html) fields (including `client_options_api_key` for Google Cloud Express mode, which authenticates BigQuery with an API key rather than IAM/OAuth), and Standard-SQL `QueryJobConfig` fields (omitting deprecated, unread, Legacy-SQL-only, and cursor-overwritten fields; no `**kwargs`, no nested fixed-schema objects). Label Preview/Beta parameters as excluded from GA breaking-change guarantees.
  * Construct and own `bigquery.Client` per connection when `client is None` (reusing `bigquery.Client.from_service_account_json()` / `from_service_account_info()` for `credentials_path` / `credentials_info` to match upstream client factory project precedence without a breaking change), defer `QueryJobConfig` assembly until after `client.project` is discovered so unqualified `default_dataset` resolves against `default_query_job_config_connection_properties_dataset_project_id or client.project` without extra auth calls, ignore telemetry-only `client_info` when `client` is supplied, and fail fast with `ValueError` when `client` is combined with any other non-`None` client-building argument, when mutually exclusive credential arguments are combined, or when `client_options_api_key` is paired with `client_options_quota_project_id` or lacks an explicit `project` (`project` arg, `GOOGLE_CLOUD_PROJECT`, or `GCLOUD_PROJECT`).
* **Migration Stage 1 (`1.x`: `Stage 1a` in `1.20.0` alongside `OAuth Scopes Phase 1` in [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), additive `Stage 1b` in `1.20.x`, and `Stage 1c` in `1.21.0` after Apache Superset migrates):**
  * Make `BigQueryDialect.create_connect_args(url)` perform zero BigQuery API, GCP authentication, or filesystem I/O, emitting URL-derived `dbapi.connect()` parameters into `cparams` (SQLAlchemy's internal `_cparams` dict) for per-field `.union(connect_args)` composition and `DialectEvents.do_connect` visibility.
  * Enforce one prefix boundary with no permanent duplicate URL keys: top-level `bigquery.Client` parameters are unprefixed, while nested `ClientOptions` (`client_options_*`) and `QueryJobConfig` (`default_query_job_config_*`) fields are prefixed. Accept every scalar `dbapi.connect()` parameter 1:1 in URL query strings except the two URL path-slot parameters (`project`, `default_query_job_config_default_dataset`), alongside URL/dialect-only keys (`billing_project_id`, `credentials_base64`, `arraysize`, `list_tables_page_size`). Reject repeated query keys uniformly across all parsed URL keys and single-URL option conflicts eagerly in `parse_url()`, validate `?client_options_scopes=` against [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) (OAuth 2.0 scope syntax), and mask `client_options_api_key` alongside `credentials_base64` in redacted URLs.
  * Emit `UnknownQueryParameterFutureWarning` in additive `Stage 1b` (`1.20.x`) when unrecognized URL query keys are present, ahead of `2.0.0` `ValueError` rejection.
  * Keep SQLAlchemy-layer kwargs (`arraysize`, `list_tables_page_size`) on `BigQueryDialect.__init__`, deprecate the 6 legacy `__init__` client/auth kwargs and 11 legacy unprefixed URL `QueryJobConfig` keys in `1.x` for `2.0.0` removal (with a `3.0.0` fallback path for `__init__` kwargs), and submit an Apache Superset PR migrating `BigQueryEngineSpec` to pre-scoped `connect_args={"credentials": ...}` (credentials constructed with `scopes=...` so `credentials.requires_scopes` is `False`) ahead of `Stage 1c` (`1.21.0`) and `2.0.0`.
  * Keep `?user_supplied_client=true` returning `([], {"client_info": ...})` (plus `prefer_bqstorage_client` when set) early in `1.x` (emitting `UserSuppliedClientFutureWarning` without tracking or value-matching legacy URL parameters in `BigQueryDialect.connect()`), keep [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md)'s `1.x` `?user_supplied_client=true` reflection URL override gated on `self._user_supplied_client` through `1.x`, and restrict `BigQueryDialect.connect()` in `1.x` to three transition shims: (1) `?user_supplied_client=true` non-`None` `client` validation (`2.0.0` removal), (2) a temporary fork-safe lazy `Credentials` cache scoped strictly to deprecated `_LegacyInitConfig` credentials so unmigrated Apache Superset `NullPool` deployments avoid per-checkout RSA/OAuth2 latency on `1.20.0` (deleted in `Stage 1c` `1.21.0` once Superset migrates), and (3) the `1.x` 3-scope default fallback (`2.0.0` removal).
  * Build on explicit prerequisites `Order 0c` ([`documentation-and-doctests.md`](./documentation-and-doctests.md)) and `OAuth Scopes Phase 0` (`google-api-core>=2.46.2`), reconcile [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) and [`docs/designs/README.md`](./README.md) before `OAuth Scopes Phase 1` ships, and update `docs/connection.rst`, `docs/bqstorage.rst`, [`docs/reference.rst`](../reference.rst), and offline compilation docstrings for `Stage 1a`.
* **Migration Stage 2 (`2.0.0`):**
  * Delete the `BigQueryDialect.connect()` override so `BigQueryDialect` inherits `DefaultDialect.connect()`.
  * Remove `?user_supplied_client=`, the `1.x` reflection URL override, the 11 legacy unprefixed URL `QueryJobConfig` keys, the 6 deprecated `BigQueryDialect.__init__` kwargs (unless deferred to `3.0.0`), stale `self.project_id` / `self.dataset_id` attributes (updating dialect compliance teardown in [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py) `pytest_sessionfinish()` to read `db.url.database`), and dead `1.x` code in `base.py`, `parse_url.py`, and `_helpers.py`.
  * Reject unknown URL query keys and simultaneous `?credentials_path=` + `?credentials_base64=` in one URL with `ValueError`, narrow default scopes to `bigquery.Client.SCOPE` (`cloud-platform`), and retain retired `1.x` warning subclasses in `sqlalchemy_bigquery.exceptions` as inert classes through `2.x` (removed in `3.0.0`).

---

## Non-Goals

* Defining a package-wide public API policy (`_core/` module relocation, public-import docstring guidance, and `setup.py` `extras["all"]` cleanup) — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md).
* Independent, non-breaking prerequisites split into separate designs so they can merge independently:
  * Initial 9-tuple-to-`ParsedURL` refactor — owned by [`parsed-url-refactor.md`](./parsed-url-refactor.md).
  * Live-client reflection, `Engine` checkout cleanup, and `engine_config_types` coercion — owned by [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md).
  * Upstream `google-cloud-bigquery` `Client.close()` / `Connection.close()` teardown isolation and lazy `BigQueryReadClient` creation — owned by [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md).
  * User-agent telemetry (`sqlalchemy-bigquery/<__version__>`) — owned by [`user-agent-telemetry.md`](./user-agent-telemetry.md).
  * `1.19.x` `README.rst` / Sphinx guides, `docs/conf.py` cleanup, `BigQueryDialect.default_paramstyle = "pyformat"`, and standard doctests — owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md).
* Changing per-statement `execution_options(job_config=QueryJobConfig(...))` (this design flattens engine/connection configuration only).
* Owning OAuth scope narrowing details, credential-type scope behavior, or `DefaultScopesFutureWarning` semantics — owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) (reconciled to `?client_options_scopes=` and `connect_args={"client_options_scopes": ...}`; syntax validation lives in [Contracts §1–§2](#1-upstream-googlecloudbigquerydbapiconnect-and-connection-3480)).
* Adding [`pydata-google-auth`](https://github.com/pydata/pydata-google-auth) (an interactive user-OAuth helper library), interactive user-OAuth flows, or arbitrary Workload Identity Federation (WIF) / external-account JSON file loading (`google.auth.load_credentials_from_file`) to `dbapi.connect()` or URL parsing (`credentials_path` and `credentials_info` remain service-account JSON only).
* Creating a separate `sqlalchemy_bigquery.dbapi` wrapper subpackage.
* Adding `credentials_base64` decoding to upstream `google.cloud.bigquery.dbapi.connect()` (`sqlalchemy-bigquery` decodes `?credentials_base64=` in memory to `credentials_info` with zero filesystem or network I/O).
* Preserving undocumented eager behaviors during the lazy migration: inspecting `cparams["client"]` (no lazy client proxy shim), pre-connect `engine.dialect.project_id` backfill on hostless URLs, or eager ADC / BigQuery API errors inside `create_engine()`.
* Adding a permanent dialect-level or process-global `bigquery.Client` or `Credentials` cache outside SQLAlchemy's `Pool` (`Stage 1a` adds only a temporary fork-safe lazy `Credentials` cache scoped strictly to deprecated `_LegacyInitConfig` credentials to bridge Apache Superset under `NullPool`, deleted in `Stage 1c` `1.21.0`; migrated callers pass pre-scoped `connect_args={"credentials": shared_creds}` or use `QueuePool`).
* Rejecting `url.username`, `url.password`, or `url.port` slots, enforcing `connect_args` checks on custom `creator=` or `pool=` paths, adding async engine support (`create_async_engine()`), or dropping SQLAlchemy 1.4.

---

## Open Questions

None.

---

## Critical User Journeys (CUJs)

All five journeys below apply after Stage 1a (`sqlalchemy-bigquery >= 1.20.0`, `google-cloud-bigquery >= 3.48.0`).

### CUJ 1: Composing Flat URL and `connect_args` Options (Including Superset Migration)

* **Given:** A Python developer, Alembic user (`alembic.ini` + `env.py`), BI connector, or Apache Superset (`BigQueryEngineSpec`) wants to configure BigQuery credentials, client options (including `universe_domain`, the GCP service domain defaulting to `googleapis.com`), and default query job settings across URL strings and `connect_args` without nested objects overwriting sibling settings or requiring manual `bigquery.Client` lifecycle code.
* **When:** The caller executes queries or reflects tables using an engine configured across both URL query parameters and `connect_args`:

  ```python
  engine = create_engine(
      "bigquery://my-project/my_dataset"
      "?default_query_job_config_dry_run=true"
      "&default_query_job_config_labels=env:dev,team:data"
      "&client_options_scopes=https://www.googleapis.com/auth/cloud-platform,"
      "https://www.googleapis.com/auth/drive",
      connect_args={
          "credentials_info": service_account_dict,  # QueuePool; for NullPool/Superset, pass pre-scoped credentials=creds
          "location": "EU",
          "client_options_universe_domain": "example.com",
          "default_query_job_config_connection_properties_time_zone": "America/New_York",
      },
  )
  ```

* **Then:** `create_engine()` performs zero BigQuery API, GCP auth, or filesystem I/O and returns flat `cparams`. SQLAlchemy's shallow `.union(connect_args)` composes every individual option without discarding `dry_run`, `default_dataset`, or `scopes`. On checkout, `google.cloud.bigquery.dbapi.connect()` builds and owns one `bigquery.Client` per pooled connection (loading `credentials_info` lazily via `bigquery.Client.from_service_account_info()` and applying `client_options_scopes` via `google-auth`), and `BigQueryReadClient` (the BigQuery Storage Read API client) is instantiated lazily only on Storage-eligible row fetches (multi-page query result reads when `prefer_bqstorage_client=True`, skipping DDL, reflection, and small inline results). Reflection and execution both target `my-project.my_dataset`, and `conn.close()` / `engine.dispose()` closes each DB-API-owned client.

### CUJ 2: Supplying a Custom `bigquery.Client` Without `?user_supplied_client=true` or Target Mismatch

* **Given:** A caller constructs a pre-configured `bigquery.Client` (for custom transport, mTLS, or sharing one client across engines) in an environment with no ambient GCP credentials.
* **When:** The caller invokes `create_engine("bigquery://", connect_args={"client": my_client})` without `?user_supplied_client=true`, reflects tables via `Table("my_table", metadata, autoload_with=engine)`, and executes `select(table)`.
* **Then:** `create_engine()` performs zero GCP auth I/O and returns `([], {"client_info": ...})`. `dbapi.connect()` ignores telemetry-only `client_info` when `client` is supplied and uses `my_client` directly without creating a dialect-owned client. Reflection derives its catalog project (from `my_client.default_query_job_config.connection_properties` `dataset_project_id` or `my_client.project`) and `default_dataset` from `my_client`, matching query execution, and neither `conn.close()` nor `engine.dispose()` closes `my_client`. Legacy callers passing `?user_supplied_client=true` with a URL host or dataset continue working through Stage 1 with `UserSuppliedClientFutureWarning` before `2.0.0` removal, while callers combining `connect_args={"client": my_client}` with conflicting URL or dialect options without `?user_supplied_client=true` receive `ValueError` from `dbapi.connect()`.

### CUJ 3: Cross-Project Billing via URL `?billing_project_id=` (Python, `alembic.ini`, and URL-Only Tools)

* **Given:** A user queries or reflects datasets in a shared or public data project (`bigquery-public-data`, dataset `samples`) while billing query jobs to their own GCP project (`my-billing-project`), including from `alembic.ini` (`sqlalchemy.url`) or a URL-only BI tool.
* **When:** The user configures `create_engine("bigquery://bigquery-public-data/samples?billing_project_id=my-billing-project")` (or sets the same `sqlalchemy.url` in `alembic.ini`) and runs both reflection and unqualified queries.
* **Then:** `create_connect_args(url)` emits `project="my-billing-project"`, `default_query_job_config_default_dataset="bigquery-public-data.samples"`, and `default_query_job_config_connection_properties_dataset_project_id="bigquery-public-data"` into `cparams`. Query jobs bill `my-billing-project`, while unqualified tables (`natality`) and dataset-qualified tables (`samples.natality` or other datasets in `bigquery-public-data`) resolve against `bigquery-public-data`; sibling connection properties such as `default_query_job_config_connection_properties_time_zone` compose without overwriting `dataset_project_id`. Live-client reflection inspects `bigquery-public-data.samples`.

### CUJ 4: Creating a BigQuery `Engine` Without GCP Credentials or Key Files (Offline SQL Generation)

* **Given:** A developer runs in a CI, build, or SQL-generation environment with no GCP credentials or key files present ([`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459), [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)).
* **When:** The developer calls `engine = create_engine("bigquery://my-project/my_dataset")` (even if the shared config URL includes `?credentials_path=/run/secrets/sa.json`) and compiles SQL statements against `engine.dialect` without calling `engine.connect()`.
* **Then:** `create_engine()` performs zero GCP authentication, BigQuery API, or filesystem I/O (still catching malformed URL syntax eagerly), returns an `Engine`, and allows SQL compilation without dummy credentials or `?user_supplied_client=true`.

### CUJ 5: Standard SQLAlchemy Pooling, Disposal, Key Rotation, and Pre-Connect `os.fork()`

* **Given:** An application configures SQLAlchemy pooling (`QueuePool`, `NullPool`, `StaticPool`, or `pool_recycle`), rotates a service-account JSON file referenced by `?credentials_path=`, calls `engine.dispose()`, or creates an `Engine` in a parent process before `os.fork()` (for example, Gunicorn or Celery workers).
* **When:** Connections are checked out, returned, recycled, or disposed through SQLAlchemy's `Pool`.
* **Then:** Each pooled `dbapi.Connection` creates and closes its own `bigquery.Client` (and lazily creates/closes `BigQueryReadClient` only when Storage fetching is used) according to the configured pool:
  * `QueuePool` reuses pooled clients across checkouts.
  * `NullPool` closes each client on `conn.close()` (callers wanting cached OAuth2 tokens across `NullPool` checkouts without pre-connect network I/O pass pre-scoped `connect_args={"credentials": shared_creds}` with any `quota_project_id` set directly on `shared_creds`).
  * `pool_recycle` re-reads `credentials_path` on new connections.
  * `engine.dispose()` closes checked-in clients without disrupting in-flight connections.
  * Child processes forked before the first `engine.connect()` open independent post-fork clients.

---

## Current Lifecycle Architecture (Baseline Reference)

This section documents how `sqlalchemy-bigquery` connects to BigQuery today (at `HEAD` on top of `1.19.0`). All proposed changes are isolated in [Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap), [Future Improvements](#future-improvements), and [Detailed Implementation Plan](#detailed-implementation-plan).

### Architecture Overview

#### Components and Roles

| Actor | Package | Lifetime / Role |
| :--- | :--- | :--- |
| `Engine` | `sqlalchemy` | Entry point returned by `create_engine()`; owns one `Dialect` and one `Pool`. |
| `Dialect` (`BigQueryDialect`) | `sqlalchemy-bigquery` | One per `Engine`; translates URLs, SQL, types, and execution hooks for BigQuery. |
| `Pool` | `sqlalchemy` | One per `Engine` (defaults to `QueuePool`); reuses `dbapi.Connection` instances (each of which may hold a `BigQueryReadClient` gRPC channel). |
| DB-API module (`dbapi`) | `google-cloud-bigquery` | Module-level PEP 249 interface exposing `connect()`, `apilevel = "2.0"`, `threadsafety = 2`, `paramstyle = "pyformat"`. |
| `cargs`, `cparams` | `sqlalchemy` | 2-tuple `(args, kwargs)` returned by `create_connect_args()` (`args` is always `[]` in `sqlalchemy-bigquery`); SQLAlchemy stores `cparams` internally as `_cparams` and passes it as keyword arguments to `dbapi.connect()`. |
| `dbapi.Connection` | `google-cloud-bigquery` | One per pooled checkout slot; holds `_client` and optional `_bqstorage_client`. |
| SQLAlchemy `Connection` | `sqlalchemy` | Checked-out connection handle; `connection.connection` is SQLAlchemy's `_ConnectionFairy` proxy to the underlying `dbapi.Connection` (catalog reflection reads `connection.connection._client`). |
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
| `connect_args` | Implemented here (boundary) | Merged onto `cparams` after `create_connect_args()` (overriding matching keys) and passed to `dbapi.connect()` via `BigQueryDialect.connect()`. Only `client`, `bqstorage_client`, and `prefer_bqstorage_client` are accepted today (see [Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap)). |
| `Engine` / `Pool` pass-through options (`pool`, `poolclass`, `pool_*`, `echo`, `echo_pool`, `hide_parameters`, `query_cache_size`) | Handled by SQLAlchemy (caveat) | Defaults to `QueuePool` around one shared `bigquery.Client`. Passing `pool` still runs `create_connect_args()` eagerly unless `?user_supplied_client=true` is set. `pool_pre_ping=True` runs `SELECT 1` as a query job (`is_disconnect()` returns `False`, so failed pings raise instead of reconnecting). `pool_reset_on_return` calls the no-op `do_rollback()`; `query_cache_size` is unused because `supports_statement_cache = False`. |
| `plugins` / URL `?plugin=` | Handled by SQLAlchemy | SQLAlchemy strips `?plugin=` before `parse_url()` sees `url.query`. |
| `module` | Handled by SQLAlchemy (caveat) | Overrides `import_dbapi()`/`dbapi()`. Reflection assumes `connection.connection._client` exists. |
| `create_mock_engine()` | Handled by SQLAlchemy | Supported for offline DDL compilation without connecting. |
| `creator` | Handled by SQLAlchemy (caveat) | Replaces `dbapi.connect()` in the pool, but still runs `create_connect_args()` eagerly unless `?user_supplied_client=true` is set. Reflection fails if the returned connection lacks `._client`, or if `?user_supplied_client=true` is paired with a hostless URL in `_get_table_or_view_names()` / `get_schema_names()` (which lack `_get_table()`'s `client.project` fallback). |
| `DialectEvents.do_connect` | Handled by SQLAlchemy (caveat) | Runs per new DB-API connection *after* `create_connect_args()` has built the eager `bigquery.Client` (unless `?user_supplied_client=true` is set). |
| `create_pool_from_url()` | Handled by SQLAlchemy (caveat) | Builds a standalone pool without an `Engine`; still calls `create_connect_args()` eagerly, and passes `_initialize=False` (skipping SQLAlchemy's `on_connect_url`/`initialize` first-connection dialect hooks, neither of which `BigQueryDialect` overrides). |
| `create_async_engine()` | Unsupported | `BigQueryDialect.is_async` remains `False`. |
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

The first five subsections follow Phases 1–5 of the current-behavior diagram above, followed by two traced parameter examples.

#### Phase 1: Import

* **Step 1 — Registration and discovery:**
  * Installing the package registers one entry point in [`setup.py`](../../setup.py): `bigquery = sqlalchemy_bigquery:BigQueryDialect` under `sqlalchemy.dialects`, so `create_engine("bigquery://...")` loads the package without an explicit import.
  * Outside pytest, `bigquery+bigquery://...` fails with `sqlalchemy.exc.NoSuchModuleError` because `URL._get_entrypoint()` replaces `+` with `.` and calls `registry.load("bigquery.bigquery")`.
  * *Test-only registration:* [`tests/conftest.py`](../../tests/conftest.py) registers both `bigquery` and `bigquery.bigquery` (the only occurrence in the package; it predates [`_bigquery_generate_driver_url()`](../../sqlalchemy_bigquery/provision.py), which maps `bigquery+bigquery://` back to `bigquery://` for the compliance tests). `base.py` exposes `dialect = BigQueryDialect` (SQLAlchemy's legacy module-level alias checked by `URL._get_entrypoint()`, re-exported in [`__init__.py`](../../sqlalchemy_bigquery/__init__.py)).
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
  * URL values override `__init__` via truthy `or` for `arraysize`, `list_tables_page_size`, and `location`.
  * Credential keyword arguments override URL credentials all-or-nothing via `_should_use_credentials_from_url()`.
  * `billing_project_id` defaults to `project_id`.
  * `self._user_supplied_client` records the parsed boolean flag. If `?user_supplied_client=true`, `create_connect_args()` returns `([], {})` early—skipping client construction, `client.project` backfill, and `create_job_config()` (see [Why `?user_supplied_client=true` Exists Today](#why-user_supplied_clienttrue-exists-today)).

* **Step 6 — Eager client and credential creation:**
  * `create_connect_args()` calls [`_helpers.create_bigquery_client()`](../../sqlalchemy_bigquery/_helpers.py) during `create_engine()`, passing `project_id=self.billing_project_id` and `location=self.location` (which forward to `bigquery.Client(project=project_id, location=location, ...)`).
  * Credentials load in order `credentials_path` > `credentials_base64` > `credentials_info` > `google.auth.default(scopes=SCOPES)`. All three explicit options load `service_account.Credentials` only; `credentials_base64` is decoded before checking `credentials_path`, so malformed `credentials_base64` raises an error even when `credentials_path` takes precedence. When `project_id` is omitted, an explicit `credentials.project_id` takes precedence over `GOOGLE_CLOUD_PROJECT`.
  * `SCOPES` hardcodes `bigquery`, `cloud-platform`, and `drive`.
  * `_normalize_client_options()` converts `google.api_core.client_options.ClientOptions | Mapping | None` into a fresh `ClientOptions` copy (raising `TypeError` on other types and `ValueError` on unknown dict keys) *after* credentials are constructed.
  * `google_client_info()` sets `user_agent="sqlalchemy/<sqlalchemy.__version__>"`.
  * `create_bigquery_client()` also accepts two unused internal parameters (`user_agent`, misannotated `Optional[ClientInfo]` though `google_client_info()` expects `Optional[str]`, and `default_query_job_config`); `create_connect_args()` passes neither.

* **Step 7 — Default `QueryJobConfig` assembly:**
  * `create_connect_args()` backfills `self.project_id` and `self.billing_project_id` from `client.project` so explicit credentials take precedence over ambient ADC when the URL omits a host.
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

#### Phase 5: Teardown

* **Step 11 — Connection return and pool disposal:**
  * `Connection.close()` returns the DB-API connection to SQLAlchemy's `Pool` and triggers `pool_reset_on_return` (calling the no-op `do_rollback()`).
  * When `Pool` closes a `dbapi.Connection` (under `NullPool`, `pool_recycle`, overflow eviction, or `Engine.dispose()`), `dbapi.Connection.close()` closes open cursors and any connection-owned `BigQueryReadClient` transport and gRPC channel, but leaves the shared dialect-created `bigquery.Client` open (`_owns_client = False`).

#### Traces of Two Implemented Parameters

Neither `location` nor `client_options` enforces a cross-channel conflict error today (`_normalize_client_options()` is the closest precedent for keyword-only client configuration; see [Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap) for cross-channel precedence rules):

* **`location` (URL + keyword argument):** `create_engine("bigquery://p?location=EU", location="US")` → `BigQueryDialect.__init__` stores `self.location = "US"` → `parse_url()` returns `"EU"` → `create_connect_args()` computes `location or self.location` (`"EU"` takes precedence silently; `?location=` falls back to `"US"`) → passed to `create_bigquery_client(location="EU")` → `bigquery.Client(location="EU")`.
* **`client_options` (keyword argument only):** `create_engine("bigquery://p", client_options={"universe_domain": "..."})` → `BigQueryDialect.__init__` stores `self.client_options` → `parse_url()` ignores `?client_options=...` → `create_connect_args()` forwards `self.client_options` → `_normalize_client_options()` validates and copies → `bigquery.Client(client_options=...)`.

### Parameter & Precedence Reference

#### Connection and Client Parameters

Keyword-only parameters and unrecognized keys are silently ignored if passed in the URL query string.

| Parameter | Accepted channel(s) | Default | Precedence / parsing | Consumed by | With `?user_supplied_client=true` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `project_id` | URL host (rejected in query) | `None` (backfilled from `client.project`) | Single channel | `BigQueryDialect`, `create_job_config`, `create_bigquery_client` (via `billing_project_id`) | Stored on `self`; never backfilled from supplied client |
| `dataset_id` | URL database (rejected as `dataset_id`/`default_dataset` in query) | `None` | Single channel (`url.database or None`) | `BigQueryDialect`, `create_job_config` | Stored on `self`; `default_dataset` not applied |
| `billing_project_id` | `create_engine()` keyword argument only | `None` (falls back to `project_id`, then `client.project`) | With a URL host, sets `Client.project` while `self.project_id` keeps the host; if URL host is omitted, `self.project_id` becomes `billing_project_id` | `create_bigquery_client`, `create_job_config` | Stored on `self`; `self.project_id` stays `None` if host omitted; `dataset_project_id` not applied |
| `location` | URL query, `create_engine()` keyword argument | `None` | URL takes precedence via truthy `or` (empty URL string falls back) | `create_bigquery_client` | Stored on `self`; not passed to client |
| `arraysize` | URL query (`int`), `create_engine()` keyword argument | `5000` | URL takes precedence via truthy `or` (`?arraysize=0` falls back to `self.arraysize`, which may be a keyword argument or `5000`; `0`/`None` skipped in `create_cursor()`) | `BigQueryExecutionContext.create_cursor` | Still applied on cursor |
| `list_tables_page_size` | URL query (`int`), `create_engine()` keyword argument | `1000` | URL takes precedence via truthy `or` (`?list_tables_page_size=0` falls back) | Reflection (`_get_table_or_view_names`) | Still used by reflection |
| `credentials_path` | URL query, `create_engine()` keyword argument | `None` | Keyword tier overrides URL tier; #1 within tier | `create_bigquery_client` | Stored on `self`; ignored |
| `credentials_base64` | URL query (masked in `engine.url`), `create_engine()` keyword argument | `None` | Keyword tier overrides URL tier; #2 within tier (decoded before `credentials_path` check; `"e30="` decodes to `{}` and overwrites `credentials_info`, falling through to ADC) | `create_bigquery_client` | Stored on `self`; ignored |
| `credentials_info` | `create_engine()` keyword argument only (silently ignored in URL) | `None` | Keyword tier overrides URL tier; #3 within tier (`{}` is falsy) | `create_bigquery_client` | Stored on `self`; ignored |
| `client_options` | `create_engine()` keyword argument only | `None` | `ClientOptions \| Mapping \| None` via `_normalize_client_options()` | `bigquery.Client` | Stored on `self`; ignored |
| `user_supplied_client` | URL query only | `False` | `.lower() == "true"` (unlike [`parse_boolean()`](../../sqlalchemy_bigquery/parse_url.py), which parses boolean `QueryJobConfig` query keys and accepts only `"true"`/`"false"` case-insensitively, raising `ValueError` on other strings; `"1"`/`"yes"` become `False`) | `create_connect_args`, `connect` | Triggers early `([], {})` return in `create_connect_args()`; `connect()` raises `ValueError` if `connect_args["client"]` is missing or `None` |
| `client` | `connect_args` | `None` | Overwrites `cparams["client"]` | `BigQueryDialect.connect`, `dbapi.connect` | Required by `BigQueryDialect.connect()`; passed to `dbapi.connect()` |
| `bqstorage_client` | `connect_args` | `None` | Discarded when `prefer_bqstorage_client=False`; validated when `True` (falls back to REST with `UserWarning` if Storage extra is missing/outdated); closed by `dbapi.Connection` only when created by it | `dbapi.connect` | Same |
| `prefer_bqstorage_client` | `connect_args` | `True` | Controls whether `bqstorage_client` is used or auto-created | `dbapi.connect` | Same |
| `job_config` | `execution_options` (per-engine/conn/stmt) | `None` | Must be a `QueryJobConfig` instance (`TypeError` otherwise); truthy check in `do_execute()`, then merged with `client.default_query_job_config` (explicit fields override defaults) | `cursor.execute` | Still forwarded |

**Credential precedence summary:** See [Step 6](#phase-2-engine-creation-eager) — keyword credentials override URL credentials all-or-nothing via `_should_use_credentials_from_url()`, and within the winning tier `credentials_path` > `credentials_base64` > `credentials_info` > `google.auth.default(scopes=SCOPES)`. All three explicit parameters load `service_account.Credentials` only.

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
* **SQLAlchemy `make_url()` blank-value stripping:** `create_engine()`, `engine_from_config()`, and `create_pool_from_url()` call `sqlalchemy.engine.url.make_url()` with `keep_blank_values=False` before `create_connect_args()` runs. String URLs with empty values (for example, `?location=` or `?billing_project_id=`) drop those keys before `parse_url()` sees `url.query`; blank values reach `parse_url()` only via `URL.create(..., query={"k": ""})` or `make_url(..., keep_blank_values=True)` (SQLAlchemy ≥ 2.1.6).
* **Repeated URL query keys:** SQLAlchemy stores repeated keys (for example, `?k=a&k=b`) as a `tuple`; `parse_url()` expects `str` and raises `AttributeError` or `TypeError` (or forwards a raw `tuple`).
* **`_CredentialsHidingURL` limits:** Runs after `create_connect_args()`, so errors during `create_connect_args()` see an unwrapped `URL`. It does not wrap `make_url()`, a caller's own `URL` object, `create_pool_from_url()`, or `dialect.credentials_base64` (and the raw string stays in `engine.url.query["credentials_base64"]`). Standard `URL` mutators (`set()`, `update_query_*()`, `difference_update_query()`) and `pickle` preserve `_CredentialsHidingURL` without leaking `credentials_base64` in `repr()` (verified against SQLAlchemy `1.4.41`, `2.0.59`, and `2.1.10`).
* **Telemetry and diagnostics:** `google_client_info()` sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__`. Because `dbapi.Connection` calls `client._ensure_bqstorage_client()` without `client_info` or `client_options`, auto-created `BigQueryReadClient` instances inherit only `universe_domain` from the parent REST client. `google-cloud-bigquery` supplies its own default Storage `ClientInfo` (amended with its `legacy-gcb/... pandas-gbq/...` user agent), and falls back to REST with a `UserWarning` when a custom `api_endpoint` or `BIGQUERY_EMULATOR_HOST` is configured. None of the silent-drop or precedence-override paths in `sqlalchemy-bigquery` emit logs or warnings.
* **Unclosed reflection connections when passed an `Engine`:** Four reflection methods—`_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`—call `connection.connect()` when given an `Engine` without closing the checked-out connection (`has_table()`, `get_columns()`, `get_table_comment()`, and `get_view_definition()` delegate to `_get_table()`).
* **Two distinct in-place `QueryJobConfig` mutations:** (1) `BigQueryDialect.create_job_config()` mutates `provided_config` in place (see [Technical Plan (Architecture & Migration Roadmap)](#technical-plan-architecture--migration-roadmap)); (2) `dbapi.Cursor._execute()` assigns `query_parameters` directly onto a truthy `job_config` passed through `execution_options["job_config"]`, mutating shared caller instances in place (see [Future Improvements](#future-improvements)).

---

## Technical Plan (Architecture & Migration Roadmap)

> **Proposed — not implemented yet.** Do not treat this section as current behavior.

### Distinguishing SQLAlchemy's Three `connect` Hooks

Three SQLAlchemy hooks participate in connection creation:

| Hook | Owner | When SQLAlchemy invokes it | Role in target design (`1.x` → `2.0.0`) |
| :--- | :--- | :--- | :--- |
| `BigQueryDialect.create_connect_args(url)` | `sqlalchemy-bigquery` | Once inside `create_engine()`, **before** `connect_args`, `creator=`, or `pool=` are read. | Parses `url` into a frozen `ParsedURL`, runs eager structural validation and `1.x` warnings (with zero BigQuery API, GCP auth, or filesystem I/O), and returns `([], cparams)` containing all URL-derived flat `dbapi.connect()` kwargs (`client_info`, `project`, `location`, `credentials_path`, `credentials_info`, `default_job_creation_mode`, `prefer_bqstorage_client`, `client_options_*`, `default_query_job_config_*`). |
| `DialectEvents.do_connect` | User event listener | On each new DB-API connection checkout, **before** `dialect.connect()`. | Receives the flat `cparams` dict (URL defaults overridden per-field by caller `connect_args`); safe to inspect or reassign individual flat keys per checkout (copying mutable values such as `default_query_job_config_labels`, `credentials_info`, or `client_info` before modifying them). |
| `BigQueryDialect.connect(*cargs, **cparams)` | `sqlalchemy-bigquery` (`1.x` only; deleted in `2.0.0`) | On each new pooled DB-API connection checkout (unless bypassed by `creator=`, `pool=`, or a `do_connect` listener returning a connection). | Temporary `1.x` compatibility override for three transition behaviors: `?user_supplied_client=true` non-`None` `client` validation (`2.0.0` removal), a temporary fork-safe lazy `Credentials` cache for deprecated `_LegacyInitConfig` credentials (`Stage 1a` → deleted in `Stage 1c` `1.21.0`), and the `1.x` 3-scope default fallback (`2.0.0` removal). Deleted in `2.0.0` so `BigQueryDialect` inherits `DefaultDialect.connect()`. |

### Target Five-Phase Call Flow (After Stage 1 and Stage 2)

```mermaid
sequenceDiagram
    participant Caller
    participant SA as SQLAlchemy
    participant Dialect as sqlalchemy-bigquery
    participant BQ as google-cloud-bigquery

    Caller->>SA: create_engine(url, connect_args=..., **dialect_kwargs)
    Note over SA,BQ: Phase 1 - Import (unchanged)
    Note over SA,BQ: Phase 2 - Engine Creation (zero BigQuery API, GCP auth, or file I/O)
    SA->>Dialect: BigQueryDialect(**dialect_kwargs)
    SA->>Dialect: create_connect_args(url)
    Dialect->>Dialect: parse_url(url), unpack legacy kwargs, decode base64 JSON, emit 1.x warnings
    Dialect-->>SA: ([], flat cparams: client_info, project, location, creds, client_options_*, job_config_*)
    SA->>SA: Shallow merge connect_args over cparams (per-field override)
    SA->>Dialect: engine_created(engine) (mask credentials_base64 and client_options_api_key)

    Note over Caller,BQ: Phase 3 - Pooled Checkout (lazy, per pooled DB-API connection)
    Caller->>SA: engine.connect()
    SA->>SA: Fire DialectEvents.do_connect(dialect, conn_rec, cargs, cparams)
    SA->>Dialect: connect(*cargs, **cparams) (1.x shims only, deleted in 2.0.0)
    Dialect->>BQ: dbapi.connect(*cargs, **cparams)
    alt Caller supplied client
        BQ->>BQ: Ignore client_info, reject other non-None client kwargs (ValueError), _owns_client=False
    else DB-API builds client
        BQ->>BQ: Build ClientOptions, copy client_info, build Client (_owns_client=True)
        opt Any default_query_job_config_* parameter is non-None
            BQ->>BQ: Build QueryJobConfig once (qualifying default_dataset against client.project)
        end
    end
    BQ->>BQ: Defer BigQueryReadClient until first Storage-eligible fetch

    Note over Caller,BQ: Phase 4 - Execution & Reflection (live _client drives reflection, Cursor._try_fetch lazily creates BigQueryReadClient)

    Note over Caller,BQ: Phase 5 - Teardown (NullPool return, pool_recycle, overflow, engine.dispose)
    Caller->>SA: conn.close() / engine.dispose()
    SA->>BQ: dbapi.Connection.close() closes owned Client and owned BigQueryReadClient (keeps caller Client open)
```

### Cross-Design Merge Sequence

Independent, non-breaking prerequisites (`0a`–`0f`) are split into separate PRs and designs so they can be reviewed and released ahead of the flat DB-API / lazy `create_engine()` cutover. Companion **`OAuth Scopes Phase 0`** ([`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), standalone `1.19.x` PR) raises `sqlalchemy-bigquery`'s `google-api-core` floor to `>=2.46.2,<3.0.0` (adopting `normalize_client_options()` from `2.46.0` and `is_googleapis_host`/`path_template` fixes from `2.46.1`/`2.46.2` while removing `_helpers._normalize_client_options()`). `Order 0c` ([`documentation-and-doctests.md`](./documentation-and-doctests.md)) and `OAuth Scopes Phase 0` are explicit prerequisites of `Stage 1a` (`Order 3`). `Stage 1a` (`Order 3`) lands before `OAuth Scopes Phase 1` (`Order 5`), and both ship together in `1.20.0` (independent of additive `Stage 1b` in `1.20.x`) so callers have one `>= 1.20.0` floor for `?client_options_scopes=`, `connect_args={"client_options_scopes": (...)}`, OAuth scope docs, and `DefaultScopesFutureWarning`. Once `Order 6` (Apache Superset PR) lands, `Stage 1c` (`Order 7`, `1.21.0`) removes `Stage 1a`'s temporary lazy `Credentials` cache for deprecated `_LegacyInitConfig` credentials without waiting for `2.0.0`. [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) (`_core/` relocation) is order-independent with `0a`–`0c`, `0e`, and `Stages 1a`–`1c` (if `_core/` lands first, `sqlalchemy_bigquery/` file paths shift under `sqlalchemy_bigquery/_core/`).

| Order | Milestone | Package / Design Owner | Scope Summary |
| :--- | :--- | :--- | :--- |
| `0a` *(independent, `1.19.x`)* | **`ParsedURL` Refactor** | [`parsed-url-refactor.md`](./parsed-url-refactor.md) | Mark `parse_url.py` internal via module docstring; replace 9-tuple with keyword-only frozen 9-field `ParsedURL` dataclass (`credentials_base64` excluded from `repr()`); read `url.query` without mutating it; collapse the three return paths into one; construct `QueryJobConfig` only when recognized job-config keys are parsed (dropping obsolete empty `QueryJobConfig()` returns for dataset-only and unknown-key-only URLs). |
| `0b` *(independent, `1.19.x`)* | **Live-Client Reflection, Checkout Cleanup, & `engine_config_types`** | [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md) | Close unclosed direct-`Engine` reflection checkouts and centralize target resolution via `BigQueryDialect._reflection_context`; derive reflection defaults from live `connection.connection._client` via `BigQueryDialect._resolve_client_project_and_dataset` (keeping `catalog_project` separate from `default_dataset`, with an atomic `1.x` `self._user_supplied_client` URL override); add `engine_config_types` coercion for `arraysize` and `list_tables_page_size`. |
| `0c` *(independent, `1.19.x`)* | **Documentation Cleanup, Sphinx Guides, & Standard Doctests** | [`documentation-and-doctests.md`](./documentation-and-doctests.md) | Set `BigQueryDialect.default_paramstyle = "pyformat"`; trim `README.rst` to a copy-pasteable SQLAlchemy 1.4/2.x quickstart and replace `docs/README.rst` with a `../README.rst` symlink; establish single-source Sphinx guides (`connection.rst`, `types_and_sql.rst`, `geography.rst`, `alembic.rst`, `bqstorage.rst`, `reference.rst`); prune dead `docs/conf.py` extensions/intersphinx and delete `layout.html`; add `tests/unit/test_doctests.py` (docstring doctests + symlink guard). |
| `0d` *(independent, upstream `google-cloud-bigquery`)* | **Upstream Teardown Isolation & Lazy `BigQueryReadClient`** | [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md) | Extract `RowIterator._is_bqstorage_eligible()` in `table.py` and defer `BigQueryReadClient` creation until `Cursor._try_fetch()`; coordinate and isolate `Connection.close()` across cursors, owned `client`, and `transport` (removing redundant `_grpc_channel.close()`); delegate `bigquery.Client.close()` REST cleanup to `google.cloud.client.Client.close()` isolated from `_shared_bqstorage_client.transport.close()`. Zero public signature expansion. |
| `0e` *(independent, `1.19.x`)* | **User-Agent Telemetry** | [`user-agent-telemetry.md`](./user-agent-telemetry.md) | Append `sqlalchemy-bigquery/<__version__>` inside `google_client_info()` when `user_agent is None` (preserving explicit `user_agent` pass-through) with exact unit test assertions in `tests/unit/test_helpers.py`. |
| `0f` *(independent, upstream `google-cloud-bigquery`)* | **Upstream Dependency Floor Bump for `client_options_api_key`** | `google-cloud-bigquery` (this design) | Standalone PR raising `google-cloud-bigquery`'s floors in `pyproject.toml` and `testing/constraints-3.11.txt` to `google-cloud-core >= 2.4.2, < 3.0.0` and `google-auth[pyopenssl] >= 2.15.0, < 3.0.0` so `google.auth.api_key` and `ClientOptions.api_key` work on lower-bound installs. |
| `1` *(upstream `3.48.0`, after `0d` & `0f`)* | **Upstream Explicit Flat DB-API Expansion (`3.48.0`)** | `google-cloud-bigquery` (this design) | Expand `dbapi.connect()` and `dbapi.Connection.__init__()` to 49 parameters (3 positional-or-keyword + 46 keyword-only, per [Contract §1](#1-upstream-googlecloudbigquerydbapiconnect-and-connection-3480)); add fail-fast validation (including `client_options_api_key` project and `quota_project_id` checks); construct owned clients via `Client.from_service_account_json/info` or `Client(...)`; add post-init `QueryJobConfig` assembly, `ScriptOptions.key_result_statement` typing fix, and drift-guard test. Publish to PyPI ahead of `Stage 1a` (pinning the actual PyPI release containing `Order 1` if `0d`/`0f` release as a minor bump). |
| `2` *(completed in design docs, before `Order 5`)* | **Companion Design Doc Reconciliation** | This design + [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Reconciled [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), and [`docs/designs/README.md`](./README.md) with this roadmap. |
| `3` *(`1.20.0`, after `0a`, `0b`, `0c`, `OAuth Scopes Phase 0`, & `1`)* | **`Stage 1a` (Lazy Connection Lifecycle)** | This design (`1.x`) | Bump dependency floors (`google-cloud-bigquery>=3.48.0`, `packaging>=24.2.0`; pin `google-cloud-core==2.4.2` in `constraints-3.11.txt`); implement flat `ParsedURL`, uniform repeated-key / single-URL conflict rejection, zero-I/O flat `cparams`, `?user_supplied_client=true` early return, `_LegacyInitConfig`, `sqlalchemy_bigquery.exceptions`, and `1.x` `BigQueryDialect.connect()` shims (including the temporary lazy `Credentials` cache for deprecated `_LegacyInitConfig` credentials, per [Contracts §2–§6](#2-flat-parameter-parsedurl-evolution-_credentialshidingurl-and-zero-io-create_connect_argsurl-stage-1a)); keep `0b`'s reflection override gated on `self._user_supplied_client`; update [`fauxdbi.py`](../../tests/unit/fauxdbi.py), unit tests, `docs/connection.rst`, `docs/bqstorage.rst`, `docs/reference.rst`, and offline compilation docstrings. |
| `4` *(additive, `1.20.x`)* | **`Stage 1b` (`UnknownQueryParameterFutureWarning`)** | This design (`1.x`) | Add `unknown_query_keys: tuple[str, ...] = ()` to `ParsedURL` and `UnknownQueryParameterFutureWarning` to `sqlalchemy_bigquery.exceptions`, emitting it in `create_connect_args()` with sanitized, bounded key names whenever `parsed.unknown_query_keys` is non-empty. |
| `5` *(`1.20.0`, after `2` & `3`; independent of `4`)* | **`OAuth Scopes Phase 1`** | [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | Emit `DefaultScopesFutureWarning` after `super().connect()` succeeds when `Stage 1a`'s `1.x` `_helpers.SCOPES` fallback is applied in `BigQueryDialect.connect()`, and publish OAuth scope documentation in `docs/connection.rst`. Ships in `1.20.0` alongside `Stage 1a` under one `>= 1.20.0` floor. |
| `6` *(ecosystem gate)* | **Apache Superset Upgrade PR** | External (`apache/superset`) | Migrate Superset's `BigQueryEngineSpec` from deprecated `create_engine(..., credentials_info=...)` to pre-scoped `connect_args={"credentials": ...}` (`scopes=...`, avoiding per-checkout OAuth2/RSA overhead under `NullPool`, verified against `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0`) ahead of `Stage 1c` (`1.21.0`) and `2.0.0`. |
| `7` *(`1.21.0`, after `6`)* | **`Stage 1c` (Remove Temporary Legacy `Credentials` Cache)** | This design (`1.x`) | Delete `Stage 1a`'s temporary fork-safe lazy `Credentials` cache for deprecated `_LegacyInitConfig` credentials from `BigQueryDialect.connect()` once Apache Superset migrates, aligning all `1.x` credentials with per-connection client ownership ahead of `2.0.0`. |
| `8` *(`2.0.0`)* | **`Stage 2` (`2.0.0`)** + `OAuth Scopes Phase 2` | `2.0.0` (both designs) | Delete `BigQueryDialect.connect()`, `?user_supplied_client=`, the `1.x` reflection URL override, the 11 legacy unprefixed URL keys, `_LegacyInitConfig` + 6 deprecated `__init__` kwargs (unless deferred to `3.0.0`), stale `self.project_id`/`self.dataset_id` (switching compliance teardown to `db.url.database`), and dead `1.x` code (`_helpers.create_bigquery_client()`, `_helpers.SCOPES`, `create_job_config()`); reject unknown URL keys and dual URL credentials with `ValueError`; rely on `bigquery.Client.SCOPE`; retain retired warning subclasses inertly through `2.x`. |

### Architectural Contracts

#### 1. Upstream `google.cloud.bigquery.dbapi.connect()` and `Connection` (`3.48.0`)

* **Explicit flat keyword-only typed signature (49 total parameters: 3 positional-or-keyword + 46 keyword-only; no `**kwargs`, no nested `client_options`/`default_query_job_config`):** Both `dbapi.connect()` and `dbapi.Connection.__init__()` in [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) preserve `(client=None, bqstorage_client=None, prefer_bqstorage_client=True)` and append 46 explicit keyword-only parameters. Parameters labeled **Preview** or **Beta** below are documented accordingly in docstrings and excluded from GA breaking-change guarantees:
  * **Top-level `bigquery.Client` and lazy service-account credential parameters (7):**
    * `project: Optional[str] = None`
    * `credentials: Optional[google.auth.credentials.Credentials] = None`
    * `credentials_path: Optional[str] = None` *(constructs the client lazily via `bigquery.Client.from_service_account_json(credentials_path, ...)` inside `Connection.__init__()`; service-account JSON only)*
    * `credentials_info: Optional[Mapping[str, Any]] = None` *(constructs the client lazily via `bigquery.Client.from_service_account_info(dict(credentials_info), ...)` inside `Connection.__init__()`; service-account JSON only)*
    * `location: Optional[str] = None`
    * `client_info: Optional[google.api_core.client_info.ClientInfo] = None`
    * `default_job_creation_mode: Optional[str] = None`
  * **Flattened `ClientOptions` parameters (6, prefix `client_options_`):**
    * `client_options_api_endpoint: Optional[str] = None`
    * `client_options_client_cert_source: Optional[Callable[[], Tuple[bytes, bytes]]] = None`
    * `client_options_quota_project_id: Optional[str] = None`
    * `client_options_scopes: Optional[Sequence[str]] = None`
    * `client_options_api_key: Optional[str] = None` *(supports Google Cloud Express mode API keys; requires `Order 0f`'s `google-cloud-core >= 2.4.2` and `google-auth >= 2.15.0` floors plus an explicit `project` arg or `GOOGLE_CLOUD_PROJECT`/`GCLOUD_PROJECT` env var, and cannot be combined with `client_options_quota_project_id`)*
    * `client_options_universe_domain: Optional[str] = None`
    * *Excluded:* deprecated `credentials_file` (slated for removal in `google-api-core 3.0`, and a WIF/SSRF risk in untrusted URLs) and unread fields `client_encrypted_cert_source`, `api_audience`, and `tracer_provider`.
  * **Flattened Standard-SQL `QueryJobConfig` direct parameters (17, prefix `default_query_job_config_`):**
    * `default_query_job_config_clustering_fields: Optional[Sequence[str]] = None`
    * `default_query_job_config_create_disposition: Optional[str] = None`
    * `default_query_job_config_create_session: Optional[bool] = None` *(Preview)*
    * `default_query_job_config_default_dataset: Optional[Union[DatasetReference, Dataset, DatasetListItem, str]] = None`
    * `default_query_job_config_destination: Optional[Union[TableReference, Table, TableListItem, str]] = None`
    * `default_query_job_config_dry_run: Optional[bool] = None`
    * `default_query_job_config_job_timeout_ms: Optional[int] = None`
    * `default_query_job_config_labels: Optional[Mapping[str, str]] = None`
    * `default_query_job_config_max_slots: Optional[int] = None` *(Preview)*
    * `default_query_job_config_maximum_bytes_billed: Optional[int] = None`
    * `default_query_job_config_priority: Optional[str] = None`
    * `default_query_job_config_reservation: Optional[str] = None`
    * `default_query_job_config_schema_update_options: Optional[Sequence[str]] = None`
    * `default_query_job_config_table_definitions: Optional[Mapping[str, ExternalConfig]] = None`
    * `default_query_job_config_use_query_cache: Optional[bool] = None`
    * `default_query_job_config_write_disposition: Optional[str] = None`
    * `default_query_job_config_write_incremental_results: Optional[bool] = None` *(Preview)*
    * *Excluded:* Legacy-SQL-only properties (`allow_large_results`, `flatten_results`, `use_legacy_sql`, `udf_resources`), deprecated `maximum_billing_tier`, and `query_parameters` (unconditionally overwritten by [`dbapi/cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py)).
  * **Flattened fixed-schema `QueryJobConfig` sub-struct leaves (16):**
    * **`ConnectionProperty` (5, prefix `default_query_job_config_connection_properties_`, per [BigQuery REST v2 `ConnectionProperty`](https://cloud.google.com/bigquery/docs/reference/rest/v2/ConnectionProperty)):** `dataset_project_id`, `time_zone`, `session_id`, `query_label`, `service_account` (`Optional[str] = None`).
    * **`EncryptionConfiguration` (1):** `default_query_job_config_destination_encryption_configuration_kms_key_name: Optional[str] = None`.
    * **`TimePartitioning` (3, prefix `default_query_job_config_time_partitioning_`):** `type: Optional[str] = None` (omitting Python's trailing `_` escape; passes `None` through so upstream `TimePartitioning` defaults to `TimePartitioningType.DAY`), `field: Optional[str] = None`, `expiration_ms: Optional[int] = None`. *Excluded:* deprecated `require_partition_filter` (`PendingDeprecationWarning`).
    * **`RangePartitioning` / `PartitionRange` (4, Beta, prefix `default_query_job_config_range_partitioning_`):** `field: Optional[str] = None`, `range_start: Optional[int] = None`, `range_end: Optional[int] = None`, `range_interval: Optional[int] = None`.
    * **`ScriptOptions` (3, prefix `default_query_job_config_script_options_`):** `statement_timeout_ms: Optional[int] = None`, `statement_byte_budget: Optional[int] = None`, `key_result_statement: Optional[str] = None` (requiring [`job/query.py`](../../../google-cloud-bigquery/google/cloud/bigquery/job/query.py) to widen `ScriptOptions.__init__` and both the getter and setter of `ScriptOptions.key_result_statement` to `Optional[Union[str, KeyResultStatementKind]]` so `mypy` accepts `Optional[str]` without casts).
  * *(Also excludes private `_http` and non-query `default_load_job_config`. `CreateDisposition`, `WriteDisposition`, `QueryPriority`, `SchemaUpdateOption`, `KeyResultStatementKind`, `JobCreationMode`, and `TimePartitioningType` are plain string-constant classes, not `enum.Enum`, so their parameter annotations are `Optional[str]` or `Optional[Sequence[str]]`.)*
* **Validation order, client ownership, `client_info` exemption, and mutual exclusion:**
  * Explicit `None` values are treated as unset.
  * When `client is not None`: `client_info` is ignored (telemetry-only, matching sibling [`sqlalchemy-spanner`](../../../sqlalchemy-spanner/google/cloud/sqlalchemy_spanner/sqlalchemy_spanner.py) and [`spanner_dbapi.connect()`](../../../google-cloud-spanner/google/cloud/spanner_dbapi/connection.py)); check mutual exclusion first—if any of the other 45 keyword-only parameters is not `None`, raise `ValueError` (taking precedence over parameter type validation); set `self._owns_client = False`.
  * When `client is None`, run all fail-fast parameter validations **before** any file I/O or `bigquery.Client` construction:
    * **Mutual exclusion across auth sources:** If more than one of `(credentials, credentials_path, credentials_info, client_options_api_key)` is non-`None`, raise `ValueError`.
    * **`credentials_path` fail-fast check:** If `credentials_path is not None`, reject non-`str` with `TypeError` and empty or whitespace-only strings (`not credentials_path.strip()`) with `ValueError` before file I/O (never falling open to ADC on `credentials_path=""`).
    * **API key fail-fast checks (`client_options_api_key`):** If `client_options_api_key is not None`:
      * Reject non-`str` with `TypeError` and empty or whitespace-only strings (`not client_options_api_key.strip()`) with a redacted `ValueError` (never echoing key bytes; prevents `google-cloud-core`'s truthiness check `if client_options.api_key:` from treating `""` as falsy and silently falling back to `google.auth.default()`).
      * Reject `client_options_quota_project_id is not None` with `ValueError` (prevents an unhandled `AttributeError` in `google-cloud-core`, because `google.auth.api_key.Credentials` does not implement `with_quota_project()`).
      * Reject missing project (`project is None` and neither `os.environ.get("GOOGLE_CLOUD_PROJECT")` nor `os.environ.get("GCLOUD_PROJECT")` is non-empty) with `ValueError` (prevents `ClientWithProject.__init__` from silently discovering and billing an ambient ADC project).
    * **`Mapping` validation:** For `credentials_info`, `default_query_job_config_labels`, and `default_query_job_config_table_definitions`, verify `isinstance(val, Mapping)` (raising `TypeError` otherwise) before calling `dict(val)`.
    * **`Sequence[str]` validation:** Using a local `_validate_str_sequence()` helper in `dbapi/connection.py` (leaving `dbapi/_helpers.py` untouched), validate `client_options_scopes`, `default_query_job_config_clustering_fields`, and `default_query_job_config_schema_update_options` by rejecting `str`, `bytes`, `bytearray`, `memoryview`, non-`Sequence` containers, and non-`str` elements with `TypeError` (checking all element types before value checks). For `client_options_scopes`, additionally reject an empty sequence (`[]` or `()`) and any element failing [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) `scope-token` (printable ASCII `0x21..0x7E` excluding `,`, `"`, and `\`, anchored with `\A...\Z`, without stripping whitespace) with a redacted `ValueError` (never echoing raw scope strings), and deduplicate preserving insertion order as `tuple(dict.fromkeys(client_options_scopes))`.
    * **Partitioning and `default_dataset` fail-fast checks:** Reject combining any non-`None` `default_query_job_config_time_partitioning_*` parameter with any non-`None` `default_query_job_config_range_partitioning_*` parameter with `ValueError`; if `default_query_job_config_default_dataset` is a `str`, reject empty or whitespace-only strings with `ValueError`.
  * **Client construction when `client is None`:**
    * Assemble `ClientOptions(...)` when any of the 6 `client_options_*` parameters is non-`None`, and shallow-copy `client_info` (preventing cross-checkout mutation in [`_http.py`](../../../google-cloud-bigquery/google/cloud/bigquery/_http.py)).
    * Dispatch credentials using explicit `is not None` checks (never truthiness, so `credentials_path=""` or `credentials_info={}` never fall open to ambient ADC):
      * When `credentials_path is not None`, construct via `bigquery.Client.from_service_account_json(credentials_path, **client_kwargs)` (omitting `"project"` from `client_kwargs` when `project is None`), preserving upstream `google-cloud-core` factory precedence (`explicit project > sa_json["project_id"] > GOOGLE_CLOUD_PROJECT > ADC`, matching `bigquery.Client.from_service_account_json()`, sibling `spanner_dbapi`, and `1.x` `sqlalchemy-bigquery`).
      * When `credentials_info is not None`, construct via `bigquery.Client.from_service_account_info(dict(credentials_info), **client_kwargs)` (omitting `"project"` when `project is None`).
      * Otherwise (`credentials` supplied or ADC), construct `bigquery.Client(project=project, credentials=credentials, **client_kwargs)` (`explicit project > GOOGLE_CLOUD_PROJECT > credentials.project_id > ADC`, per [`googleapis/python-cloud-core#27`](https://github.com/googleapis/python-cloud-core/issues/27)). Always pass `default_query_job_config=None` during client construction and set `self._owns_client = True`.
  * **Post-init `QueryJobConfig` construction (single pass after `client.project` discovery):** Whenever any of the 33 `default_query_job_config_*` parameters is non-`None`, build a single `QueryJobConfig()` after client construction returns (no `BaseException` rollback wrapper is needed because `bigquery.Client()` opens no REST or gRPC transport during `__init__` and its superclass `google.cloud.client.Client.close()` is a no-op when its lazily created HTTP session attribute `_http_internal` is `None`):
    * Skip unset (`None`) attributes rather than assigning `None` to setters (preventing setters such as `QueryJobConfig.maximum_bytes_billed.setter` from coercing `None` to `"None"`).
    * `default_query_job_config_default_dataset`: if `str`, delegate to `DatasetReference.from_string(value, default_project=default_query_job_config_connection_properties_dataset_project_id or client.project)` (supporting unqualified `"my_dataset"`, qualified `"proj.my_dataset"`, and domain-scoped `"example.com:proj.my_dataset"`; Legacy-SQL `"proj:my_dataset"` is not rejected locally by `DatasetReference.from_string` and fails at BigQuery query execution). Pass `DatasetReference`, `Dataset`, or `DatasetListItem` directly.
    * `default_query_job_config_destination`: pass directly to `QueryJobConfig.destination` (which accepts `Table`, `TableReference`, `TableListItem`, or fully qualified `"project.dataset.table"` strings—it does not qualify `"dataset.table"` against `client.project`).
    * Construct fixed-schema sub-objects (`ConnectionProperty` in sorted key order, `EncryptionConfiguration`, `TimePartitioning` with default `DAY` when `type is None`, `RangePartitioning` passing `range_=PartitionRange(start=..., end=..., interval=...)` only when at least one of `range_start`/`range_end`/`range_interval` `is not None`—preserving `0` and passing `range_=None` when only `field` is given—and `ScriptOptions`), convert and copy mutable containers (`dict(labels)` because `QueryJobConfig.labels.setter` requires `dict`, `dict(table_definitions)`, `list(clustering_fields)`, `list(schema_update_options)`), and assign `client.default_query_job_config`.
* **Lazy `BigQueryReadClient` and isolated teardown (prerequisite `Order 0d`):** Delivered independently by [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md) (lazy `_ensure_bqstorage_client()` via `RowIterator._is_bqstorage_eligible()` on first Storage-eligible `Cursor._try_fetch()`, lock-coordinated isolated `Connection.close()`, and `bigquery.Client.close()` delegating REST teardown to `google.cloud.client.Client.close()` isolated from `_shared_bqstorage_client.transport.close()`).
* **`default_job_creation_mode` job-metadata caveat:** `Cursor._execute()` calls `client.query_and_wait()`, which honors `default_job_creation_mode="JOB_CREATION_OPTIONAL"`. Document that on jobless queries `Cursor.query_job` and `rows.job_id` are `None`.

#### 2. Flat-Parameter `ParsedURL` Evolution, `_CredentialsHidingURL`, and Zero-I/O `create_connect_args(url)` (`Stage 1a`)

* **Uniform URL-parseability and prefix-boundary invariant:** Top-level `bigquery.Client` parameters are unprefixed; nested `ClientOptions` (`client_options_*`) and `QueryJobConfig` (`default_query_job_config_*`) parameters are prefixed, with no permanent duplicate URL keys. Every scalar parameter on `dbapi.connect()` (`str`, `int`, `bool`, enum `str`, comma-separated `Sequence[str]`, `k:v` `labels`) is accepted 1:1 in URL query strings **except** the two parameters mapped to URL path slots (`project` and `default_query_job_config_default_dataset`). URL query strings also accept four URL/dialect-only keys (`billing_project_id`, `credentials_base64`, `arraysize`, `list_tables_page_size`). Only Python objects and callables (`client`, `bqstorage_client`, `credentials`, `credentials_info`, `client_info`, `client_options_client_cert_source`, `default_query_job_config_table_definitions`) are `connect_args`-only.
* **Evolving `ParsedURL` in `parse_url()` (`Stage 1a`, building on [`parsed-url-refactor.md`](./parsed-url-refactor.md)):** Prerequisite `Order 0a` ([`parsed-url-refactor.md`](./parsed-url-refactor.md)) marks `parse_url.py` internal, introduces the side-effect-free keyword-only frozen 9-field `ParsedURL` dataclass (with `credentials_base64` excluded from `repr()`), reads `url.query` without mutating it, and collapses `parse_url()` to a single return path. `Stage 1a` evolves `ParsedURL` by replacing `job_config` with flat top-level scalar fields (`billing_project_id: Optional[str] = None`, `default_job_creation_mode: Optional[str] = None`, `prefer_bqstorage_client: Optional[bool] = None`, `client_options_api_key: Optional[str] = field(default=None, repr=False)` so API keys never leak in `repr(parsed)`), `user_supplied_client_present: bool = False`, `client_options_params: Mapping[str, Any] = MappingProxyType({})` (remaining 4 URL-supported `client_options_*` keys, always wrapped in `MappingProxyType(...)` when non-empty), `job_config_params: Mapping[str, Any] = MappingProxyType({})` (31 URL-supported `default_query_job_config_*` keys, wrapped in `MappingProxyType(...)` when non-empty), and `legacy_unprefixed_keys: tuple[str, ...] = ()` (sorted legacy key names for the 11 deprecated unprefixed URL keys), while keeping `parse_url()` free of I/O and warnings.
  * **Parsing rules (every `parse_url()` `ValueError` omits raw query values and `url` so secrets cannot leak before `_CredentialsHidingURL` installs):**
    * **Booleans (`parse_boolean()`):** `prefer_bqstorage_client`, `default_query_job_config_dry_run`, `default_query_job_config_use_query_cache`, `default_query_job_config_create_session`, `default_query_job_config_write_incremental_results`.
    * **Deprecated `1.x` boolean (`user_supplied_client`):** Retains `1.19.0`'s `.lower() == "true"` parsing after rejecting repeated keys (`tuple`) and preserved empty string `""` with `ValueError` (removed in `2.0.0`).
    * **Integers (rejecting non-int/empty strings):** `default_query_job_config_job_timeout_ms`, `default_query_job_config_max_slots`, `default_query_job_config_maximum_bytes_billed`, `default_query_job_config_time_partitioning_expiration_ms`, `default_query_job_config_range_partitioning_range_start`, `default_query_job_config_range_partitioning_range_end`, `default_query_job_config_range_partitioning_range_interval`, `default_query_job_config_script_options_statement_timeout_ms`, `default_query_job_config_script_options_statement_byte_budget`.
    * **Enums (validated against explicit `frozenset`s of public string constants—never raw `getattr()`, which would match dunder attributes):** `default_job_creation_mode` (`JobCreationMode`), `default_query_job_config_create_disposition` (`CreateDisposition`), `default_query_job_config_priority` (`QueryPriority`), `default_query_job_config_write_disposition` (`WriteDisposition`), `default_query_job_config_schema_update_options` (comma-separated, stripping surrounding ASCII spaces, rejecting empty segments, stored as `tuple[str, ...]`, `SchemaUpdateOption`), `default_query_job_config_time_partitioning_type` (`TimePartitioningType`), `default_query_job_config_script_options_key_result_statement` (`KeyResultStatementKind`).
    * **Scopes (`?client_options_scopes=`):** comma-separated; strip only ASCII spaces (`segment.strip(" ")`) around each token so control characters (such as `\r` or `\n`) are rejected rather than stripped, reject empty segments (such as `a,,b`), validate every token against [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) (`\A[\x21\x23-\x2b\x2d-\x5b\x5d-\x7e]+\Z` with `re.ASCII`), deduplicate preserving order, and store as `tuple[str, ...]`.
    * **Strings (rejecting empty string `""` when preserved in `url.query`; whitespace-only also rejected for `client_options_api_key`):** `billing_project_id`, `client_options_api_endpoint`, `client_options_quota_project_id`, `client_options_api_key`, `client_options_universe_domain`, `default_query_job_config_reservation`, all 5 `default_query_job_config_connection_properties_*`, `default_query_job_config_destination_encryption_configuration_kms_key_name`, `default_query_job_config_time_partitioning_field`, `default_query_job_config_range_partitioning_field`.
    * **Structured destination, lists, and dicts:** `default_query_job_config_destination` (parsed via `TableReference.from_string()`, storing the returned `TableReference` and catching/sanitizing `ValueError` without echoing raw values), `default_query_job_config_clustering_fields` (comma-separated, stripping surrounding ASCII spaces, rejecting empty segments, stored as `tuple[str, ...]`), and `default_query_job_config_labels` (comma-separated `k:v` pairs, stripping surrounding ASCII spaces on keys and values, rejecting empty segments, missing `:`, and empty label keys without echoing raw values, stored as `MappingProxyType` / copied to `dict` in `cparams`).
    * **Legacy unprefixed `1.x` keys:** The 11 deprecated unprefixed `QueryJobConfig` keys delegate to the exact same parsers, delimiters, and validation rules as their prefixed equivalents (`TableReference.from_string()`, `frozenset` enums, empty-segment/empty-key rejection, `tuple`/`""` rejection).
  * **Rejection rules:**
    * Reject repeated query keys (`isinstance(val, tuple)`) with `ValueError` uniformly across **all** parsed URL query keys in `Stage 1a` (including the 5 legacy scalar keys `location`, `arraysize`, `list_tables_page_size`, `credentials_path`, `credentials_base64`, deprecated `user_supplied_client`, all 11 legacy unprefixed keys, and all newly added scalar/prefixed keys).
    * Reject empty string `""` values preserved in `url.query` (for example via `URL.create()` or `make_url(..., keep_blank_values=True)`) with `ValueError` for `user_supplied_client`, all 11 legacy unprefixed `QueryJobConfig` keys, and all newly added scalar/prefixed keys (string URLs strip blank values earlier in SQLAlchemy's `make_url(keep_blank_values=False)`).
    * Raise `ValueError` eagerly in `parse_url()` for:
      * Contradictory single-URL options starting in `Stage 1a`: `?client_options_api_key=` combined with `?credentials_path=` or `?credentials_base64=`, and any `?default_query_job_config_time_partitioning_*` combined with any `?default_query_job_config_range_partitioning_*` (plus `?credentials_path=` + `?credentials_base64=` in `Stage 2` `2.0.0`, preserving `1.x` compatibility for `?credentials_path=` taking precedence over `?credentials_base64=`).
      * Legacy-SQL / deprecated / excluded prefixed keys (`use_legacy_sql`, `allow_large_results`, `flatten_results`, `maximum_billing_tier`, `default_query_job_config_use_legacy_sql`, `default_query_job_config_allow_large_results`, `default_query_job_config_flatten_results`, `default_query_job_config_maximum_billing_tier`, `default_query_job_config_udf_resources`, `default_query_job_config_query_parameters`, `default_query_job_config_time_partitioning_require_partition_filter`, `client_options_credentials_file`, `client_options_client_encrypted_cert_source`, `client_options_api_audience`, `client_options_tracer_provider`).
      * Path-slot keys in query strings (`project`, `project_id`, `dataset_id`, `default_dataset`, `default_query_job_config_default_dataset`).
      * Unflattened struct parent keys (`client_options`, `default_query_job_config`, `default_query_job_config_connection_properties`, `default_query_job_config_destination_encryption_configuration`, `default_query_job_config_time_partitioning`, `default_query_job_config_range_partitioning`, `default_query_job_config_script_options`).
      * Simultaneous prefixed and legacy unprefixed spellings of the same key in `1.x`.
      * Python-only parameters in URL query strings (`client_options_client_cert_source`, `default_query_job_config_table_definitions`, `client`, `bqstorage_client`, `credentials`, `credentials_info`, `client_info`).
    * Preserve `NotImplementedError` in `1.x` for the four existing legacy unprefixed keys (`table_definitions`, `query_parameters`, `time_partitioning`, `udf_resources`), switching all four to `ValueError` in `2.0.0`.
    * Run the `default_query_job_config_connection_properties_dataset_project_id` conflict check in `create_connect_args()` so it sees both URL `?billing_project_id=` and legacy `__init__` `billing_project_id=`: when `parsed.project_id` and effective `billing_project_id` are both truthy and differ, raise `ValueError` if `dataset_project_id` was explicitly set to a different value from `parsed.project_id`.
* **Secret masking in `_CredentialsHidingURL`:** Mask both `credentials_base64` and `client_options_api_key` in `BigQueryDialect.engine_created()` and `_CredentialsHidingURL` wherever SQLAlchemy masks `url.password` (`repr(engine)` and `render_as_string(hide_password=True)`).
* **Isolated legacy `__init__` adapter (`_LegacyInitConfig`) and dialect attribute reset contract:** `BigQueryDialect.__init__()` stores `_init_arraysize` (`5000`) and `_init_list_tables_page_size` (`1000`) permanently (with `engine_config_types` for `.ini` coercion), isolates the 6 deprecated client/auth kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) into a frozen `_LegacyInitConfig` dataclass (marking `credentials_base64`, `credentials_info`, and `client_options` with `repr=False` so secrets never appear in `repr()`; rejecting non-`Mapping` non-`None` `credentials_info` eagerly with `TypeError` and shallow-copying `Mapping` inputs via `dict(credentials_info)` rather than `copy.copy()` so `MappingProxyType` works), and initializes `self.arraysize`, `self.list_tables_page_size`, `self.project_id = None`, `self.dataset_id = None`, `self._user_supplied_client = False`, plus the `1.x` legacy attributes (`self.billing_project_id`, `self.location`, `self.credentials_path`, `self.credentials_info`, `self.credentials_base64`, `self.client_options` preserving the caller's original object). On repeated `create_connect_args(url)` calls, dialect attributes reset and recompute from `(parsed, _init_*, _legacy_init)` using exact formulas:
  * `self.arraysize = parsed.arraysize or self._init_arraysize`, `self.list_tables_page_size = parsed.list_tables_page_size or self._init_list_tables_page_size` (preserving `1.19.0` truthy `or` so `?arraysize=0` falls back to `_init_arraysize`).
  * `self.project_id = parsed.project_id`, `self.dataset_id = parsed.dataset_id` (stopping hostless `project_id`/`billing_project_id` backfill).
  * `self.billing_project_id = effective_billing_project_id or parsed.project_id`, `self.location = parsed.location or _legacy_init.location`, `self.client_options = _legacy_init.client_options`.
  * `self.credentials_path`, `self.credentials_info`, `self.credentials_base64`: reflect the winning credential source (`self.credentials_base64` keeps the raw base64 string with `self.credentials_info = None` when URL or legacy `credentials_base64` wins, clearing the other two to `None`; all three `None` when ADC or `api_key` is used).
  * In `2.0.0`, delete stale `self.project_id` and `self.dataset_id` attributes once compliance teardown in `tests/sqlalchemy_dialect_compliance/conftest.py::pytest_sessionfinish()` reads `db.url.database`.
* **Zero-I/O `create_connect_args(url) -> ([], cparams)` (`Stage 1a`):**
  1. Performs **zero BigQuery API, GCP authentication, or filesystem I/O**. Parses `url` into `ParsedURL`.
  2. **Early return for `?user_supplied_client=true` in `1.x`:** When `parsed.user_supplied_client` is `True`, commit `self.project_id = parsed.project_id`, `self.dataset_id = parsed.dataset_id`, `self.arraysize = parsed.arraysize or self._init_arraysize`, `self.list_tables_page_size = parsed.list_tables_page_size or self._init_list_tables_page_size`, `self._user_supplied_client = True`, and reset all `1.x` legacy dialect attributes (`self.billing_project_id`, `self.location`, `self.credentials_path`, `self.credentials_info`, `self.credentials_base64`, `self.client_options`) from `_legacy_init` (preserving the repeated-call reset invariant); emit `UserSuppliedClientFutureWarning` (plus any applicable `DialectKeywordArgumentFutureWarning`, `LegacyQueryParameterFutureWarning`, or `Stage 1b` `UnknownQueryParameterFutureWarning`); and return `([], {"client_info": google_client_info(), ...})` including `"prefer_bqstorage_client": parsed.prefer_bqstorage_client` when non-`None`—avoiding parameter tracking or value-matching in `BigQueryDialect.connect()` and avoiding duplicate conflict warnings on the documented `1.19.0` `?user_supplied_client=True` snippet.
  3. **Eager legacy `client_options` unpacking:** Validate `_LegacyInitConfig.client_options` via `google.api_core.client_options.normalize_client_options()` without mutating caller inputs: reject non-`None` excluded fields (`credentials_file`, `client_encrypted_cert_source`, `api_audience`, `tracer_provider`, checked via `getattr(normalized, field, None) is not None`) with `ValueError` (preventing silent ADC fallback or mTLS downgrade); unpack all 6 supported `ClientOptions` fields into flat `client_options_*` keys; apply full `Sequence[str]` + non-empty + RFC 6749 §3.3 validation on `normalized.scopes` (rejecting `(str, bytes, bytearray, memoryview)`, non-`Sequence` containers, and non-`str` elements with `TypeError`, and empty sequences or invalid tokens with redacted `ValueError`) and deduplicate preserving order via `tuple(dict.fromkeys(normalized.scopes))`; and verify `isinstance(normalized.api_key, str)` (`TypeError` otherwise) before rejecting empty/whitespace `normalized.api_key` with redacted `ValueError`.
  4. **Exact `1.x` legacy-vs-URL precedence and `_decode_credentials_base64()`:** URL overrides legacy `__init__` for `location`, `billing_project_id`, and matching `client_options_*` subfields. For credentials, `DialectKeywordArgumentFutureWarning` triggers whenever any deprecated `__init__` kwarg `is not None`, while `1.x` tier selection checks truthiness (preserving `1.19.0`'s empty `""`/`{}` fallback to URL/ADC for legacy `__init__` `credentials_path=""` / `credentials_info={}`): truthy legacy `__init__` credentials (`credentials_path` > `credentials_base64` > `credentials_info`) take precedence over URL credentials (`credentials_path` > `credentials_base64`). Decode `credentials_base64` in memory only when it is the winning credential source (`_decode_credentials_base64()`, accepting `str | bytes`, validating that decoded JSON is a non-empty `dict`, and raising sanitized `ValueError(...) from None` for malformed base64/JSON, non-`dict` JSON, or empty `{}` / `"e30="` without echoing bytes or chaining tracebacks).
  5. **Commit attributes and emit eager `1.x` warnings only after validation succeeds:** `DialectKeywordArgumentFutureWarning`, `LegacyQueryParameterFutureWarning`, `UserSuppliedClientFutureWarning` (when `user_supplied_client=false` is explicitly present in `url.query`), `ClientOptionConflictFutureWarning`, and `UnknownQueryParameterFutureWarning` (`Stage 1b`). `ClientOptionConflictFutureWarning` fires whenever both URL and non-`None` legacy `__init__` supply the same option or credential tier (including cross-key credential overlaps and equal values; `url.host` + legacy `billing_project_id=` is cross-project billing, not an overlap, and legacy `client_options={"api_key": ...}` vs. URL credentials flows to `dbapi.connect()`'s mutual-exclusion `ValueError` rather than emitting `ClientOptionConflictFutureWarning`). Its message names both what the caller typed and the canonical replacement, citing `2.0.0` `TypeError`:
     * `?location=` + `location=` → URL `?location=` or `connect_args={"location": ...}`
     * `?billing_project_id=` + `billing_project_id=` → URL `?billing_project_id=` or `connect_args={"project": ..., "default_query_job_config_connection_properties_dataset_project_id": ...}`
     * `?client_options_<field>=` + `client_options={"<field>": ...}` → URL `?client_options_<field>=` or `connect_args={"client_options_<field>": ...}`
     * Credential-tier overlaps (e.g., `?credentials_path=` + `credentials_info=` or `?credentials_base64=` + `credentials_path=`) → names both typed keys and directs to a single credential source: URL `?credentials_path=`/`?credentials_base64=` or `connect_args` (`"credentials"`, `"credentials_path"`, or `"credentials_info"`).
  6. **Exact `cparams` emission formula (omitting all unset/`None` keys):** Build and return a fresh `dict` `cparams`:
     * Always emit `client_info` (`google_client_info()`).
     * `project`: emit `effective_billing_project_id or parsed.project_id` if truthy.
     * `default_query_job_config_default_dataset`: if `parsed.dataset_id` is set, emit `f"{parsed.project_id}.{parsed.dataset_id}"` when `parsed.project_id` is set (preserving the data project if `connect_args={"project": ...}` overrides billing project) and bare `parsed.dataset_id` when `parsed.project_id` is unset (so `dbapi.connect()` qualifies it against `dataset_project_id or client.project`).
     * `default_query_job_config_connection_properties_dataset_project_id`: emit `parsed.project_id` when `parsed.project_id` and `effective_billing_project_id` are both truthy and differ.
     * Emit non-`None` `location`, at most one of `credentials_path` / `credentials_info` (fresh `dict`), `default_job_creation_mode`, `prefer_bqstorage_client`, merged `client_options_*` (including `client_options_api_key`), and `default_query_job_config_*` (sequences as immutable `tuple`s; `labels` as a fresh `dict`). Record internal `_legacy_cred_cache_key` metadata (only when deprecated `_LegacyInitConfig` supplied the winning credential source) for `Stage 1a`'s temporary lazy `Credentials` cache below. Return `([], cparams)`.

#### 3. Temporary `1.x` `BigQueryDialect.connect()` Override → `Stage 1c` Cache Removal → Deleted in `2.0.0`

* **In `2.0.0`:** `BigQueryDialect` inherits `DefaultDialect.connect()`. Every checkout flows directly: `create_connect_args(url)` → SQLAlchemy shallow `.union(connect_args)` → `DialectEvents.do_connect` → `DefaultDialect.connect()` → `google.cloud.bigquery.dbapi.connect()`.
* **In `1.x` (temporary compatibility override):** `BigQueryDialect.connect(*cargs, **cparams)` computes `has_client = (len(cargs) > 0 and cargs[0] is not None) or cparams.get("client") is not None` and applies three `1.x` transition shims in `Stage 1a` (`1.20.0`), dropping Shim 2 in `Stage 1c` (`1.21.0`) and deleting `BigQueryDialect.connect()` entirely in `2.0.0`:
  1. **Missing `client` with `?user_supplied_client=true` (`not has_client` and `self._user_supplied_client`, deleted in `2.0.0`):** Raise `ValueError` requiring `connect_args={"client": ...}`.
  2. **Temporary lazy `Credentials` cache for deprecated `_LegacyInitConfig` credentials (`Stage 1a` `1.20.0` → deleted in `Stage 1c` `1.21.0` after `Order 6` Apache Superset migration):** Bridges unmigrated legacy callers (notably Apache Superset passing `create_engine(..., credentials_info=...)` under `NullPool`) so they do not incur per-checkout RSA key parsing and OAuth2 JWT exchange latency immediately on `1.20.0`, while keeping `create_connect_args()` 100% zero-I/O and giving migrated callers immediate per-connection ownership:
     * **Activation gate (bypassed on any caller override):** Runs **only** when `not has_client`, deprecated `_LegacyInitConfig` supplied the winning `credentials_info`/`credentials_path`/`credentials_base64` source, `"credentials"` and `"client_options_api_key"` are absent from `cparams`, the active `credentials_path`/`credentials_info` in `cparams` still matches the value emitted from `_LegacyInitConfig` (untouched by `connect_args` or `DialectEvents.do_connect`), and `cparams.get("client_options_scopes")` and `cparams.get("client_options_quota_project_id")` match `_LegacyInitConfig`'s effective values.
     * **Fork-safe lazy caching:** Under a dialect-level `threading.Lock`, check `(self._legacy_creds_pid == os.getpid())` and `self._legacy_cached_creds is not None`. On cache miss or PID change after `os.fork()`, construct one `service_account.Credentials` via `from_service_account_file` or `from_service_account_info` with `scopes = effective_scopes or _helpers.SCOPES`, apply `.with_quota_project(quota_project_id)` once when `quota_project_id` is set (so `google-cloud-core` does not clone with `token=None` per checkout), and cache `(creds, os.getpid())`.
     * **Forwarding & hostless `project_id` preservation:** On a shallow copy of `cparams`, pop `credentials_path`/`credentials_info`, pass `credentials=cached_creds`, and omit `client_options_quota_project_id` if already applied to `cached_creds`. Because `bigquery.Client(credentials=...)` applies `GOOGLE_CLOUD_PROJECT > creds.project_id` whereas `Client.from_service_account_json/info` applies `sa_json["project_id"] > GOOGLE_CLOUD_PROJECT`, also set `project=cached_creds.project_id` when `cparams.get("project") is None` and `cached_creds.project_id` is truthy so hostless project precedence remains identical to `1.19.0`.
     * **Interaction with Shim 3 / `OAuth Scopes Phase 1`:** Track `used_default_scopes = (cparams.get("client_options_scopes") is None)` before substituting `cached_creds` so `OAuth Scopes Phase 1` (`Order 5`) still emits `DefaultScopesFutureWarning` after `super().connect()` succeeds on unmigrated callers.
  3. **`1.x` legacy 3-scope default fallback (`not has_client`, deleted in `2.0.0`):** When Shim 2 did not substitute pre-scoped `cached_creds` and `cparams.get("client_options_scopes") is None`, `cparams.get("client_options_api_key") is None`, and `creds = cparams.get("credentials")` satisfies `creds is None or (isinstance(creds, google.auth.credentials.Scoped) and creds.requires_scopes)`, inject `client_options_scopes=_helpers.SCOPES` on a shallow copy so callers setting sibling `client_options_*` fields retain `1.x` Drive compatibility without raising `AttributeError` on non-`Scoped` credentials (`AnonymousCredentials`, `api_key.Credentials`, `gdch_credentials` — `google.oauth2.gdch_credentials` for Google Distributed Cloud Hosted). In `Stage 1a` this injection is silent; `OAuth Scopes Phase 1` (`Order 5`) emits `DefaultScopesFutureWarning` **after** `super().connect(*cargs, **cparams)` succeeds (closing the opened connection if `-W error` raises) so the warning never masks auth or configuration errors.

#### 4. Cross-Channel Precedence and Conflict Matrix (Flat SQLAlchemy `.union()` + `dbapi.connect()` Mutual Exclusion)

| Combination | Stage 1 (`1.x`) | Stage 2 (`2.0.0`) |
| :--- | :--- | :--- |
| Any URL `cparams` key (`project`, `location`, `credentials_path`, `credentials_info`, `default_job_creation_mode`, `prefer_bqstorage_client`, `client_info`, `client_options_<field>`, `default_query_job_config_<field>`) + same key in `connect_args` | `connect_args` overrides that exact field via SQLAlchemy's shallow `.union()`—sibling fields are preserved *(URL `?credentials_base64=` maps to `credentials_info`, so `connect_args={"credentials_info": ...}` overrides it)* | Same |
| Contradictory options in one URL (`?client_options_api_key=` + `?credentials_path=`/`?credentials_base64=`, or `time_partitioning_*` + `range_partitioning_*`) | `ValueError` eagerly in `parse_url()` (`?credentials_path=` + `?credentials_base64=` keeps `1.x` precedence) | Same (plus `?credentials_path=` + `?credentials_base64=` raises `ValueError` in `parse_url()`) |
| URL `?credentials_path=` + `connect_args={"credentials": ...}` (or any cross-channel pair of `credentials`, `credentials_path`, `credentials_info`, `client_options_api_key`) | `ValueError` in `dbapi.connect()` (mutually exclusive credential parameters) | Same |
| `connect_args["client"]` + `"client_info"` (URL default or explicit) | Allowed—`dbapi.connect()` ignores telemetry-only `client_info` when `client` is supplied | Same |
| `connect_args["client"]` + `?user_supplied_client=true` (with or without URL host/dataset/options) | `UserSuppliedClientFutureWarning` in `create_connect_args()` (`create_connect_args()` returns `([], {"client_info": ...})` plus `prefer_bqstorage_client` if set, preserving `1.x` compatibility without tracking or value-matching legacy URL parameters) | `ValueError` in `parse_url()` (`user_supplied_client` removed) |
| `connect_args["client"]` + any non-`None` client-building `connect_args`, URL host/dataset, URL query options, or legacy `__init__` kwargs **without** `?user_supplied_client=true` | `ValueError` in `dbapi.connect()` | Same |
| Legacy unprefixed URL key (`?dry_run=`) alone vs. paired with prefixed key (`?default_query_job_config_dry_run=`) | Alone: `LegacyQueryParameterFutureWarning`; paired in same URL: `ValueError` | Legacy unprefixed key rejected as unknown URL query key (`ValueError`) |
| Deprecated `BigQueryDialect.__init__` kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) | `DialectKeywordArgumentFutureWarning` (plus `ClientOptionConflictFutureWarning` in `create_connect_args()` if overlapping URL params) | `TypeError` (removed from `__init__`; fallback path: retain `_LegacyInitConfig` + active `DialectKeywordArgumentFutureWarning` & URL-overlap `ClientOptionConflictFutureWarning` through `2.x` to `3.0.0`) |
| Compatible with `connect_args["client"]` | `arraysize`, `list_tables_page_size`, `bqstorage_client`, `prefer_bqstorage_client`, `execution_options["job_config"]` | Same |

* **Cross-project billing migration note (`billing_project_id=`):** Because `dbapi.connect()` has no `billing_project_id` parameter, migrating `create_engine("bigquery://data-project", billing_project_id="my-billing")` to `connect_args={"project": "my-billing"}` overwrites `"project"` without setting `dataset_project_id`, losing `"data-project"`. Warnings and `docs/connection.rst` direct callers to use URL `?billing_project_id=my-billing` or pass both keys in `connect_args`: `connect_args={"project": "my-billing", "default_query_job_config_connection_properties_dataset_project_id": "data-project"}`.

#### 5. Live-Client Reflection Transition Gate

* **Prerequisite (`Order 0b`):** [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md) closes unclosed direct-`Engine` reflection checkouts (`BigQueryDialect._reflection_context`), switches reflection to live `connection.connection._client` (`BigQueryDialect._resolve_client_project_and_dataset()` keeping `catalog_project` separate from `default_dataset`), and adds `BigQueryDialect.engine_config_types` coercion for `arraysize` and `list_tables_page_size`. For `1.x` backward compatibility, when `self._user_supplied_client` is `True` and URL-parsed `self.project_id` or `self.dataset_id` is set, `_reflection_context()` applies an atomic URL override so legacy `bigquery://proj/ds?user_supplied_client=true` callers retain their `1.19.0` reflection target until `2.0.0`.
* **`Stage 1a` hostless backfill removal:** `Stage 1a` keeps `Order 0b`'s `1.x` reflection URL override gated solely on `self._user_supplied_client` through `1.x`—expanding the override in `Stage 1a` to all `_owns_client=False` connections would cause a `1.19.x` → `1.20.0` → `2.0.0` oscillation for `creator=`/`pool=` and non-flag `connect_args={"client": ...}` callers who already moved to live-client reflection in `Order 0b` (`1.19.x`), only to switch back in `2.0.0`. `Stage 1a` also removes hostless `self.project_id` / `self.billing_project_id` backfill from `client.project` alongside removing `create_job_config()` from `create_connect_args()`.
* **`Stage 2` (`2.0.0`) removal:** `Stage 2` removes the `1.x` reflection URL override (`url_project_override` / `url_dataset_override`) and deletes stale `self.project_id` / `self.dataset_id` attributes on `BigQueryDialect` (updating dialect compliance teardown in `tests/sqlalchemy_dialect_compliance/conftest.py::pytest_sessionfinish()` to read `db.url.database`), so reflection reads exclusively from live `connection.connection._client`.

#### 6. Public Warning Taxonomy (`sqlalchemy_bigquery.exceptions`) and Retention Policy

All transition warnings are filterable `FutureWarning` subclasses exported in `sqlalchemy_bigquery.exceptions.__all__` (exposed via `sqlalchemy_bigquery.exceptions` in root `__all__` and [`docs/reference.rst`](../reference.rst)), attributed to the caller's frame via an internal stacklevel helper skipping `sqlalchemy_bigquery`, `sqlalchemy` (excluding `sqlalchemy.testing`), and `alembic`:

| Warning Class | Introduced | Emitted Where | Trigger & Template Key Details |
| :--- | :--- | :--- | :--- |
| `UserSuppliedClientFutureWarning` | `Stage 1a` | `create_connect_args()` | `"user_supplied_client"` present in `url.query`. Template names removal in `2.0.0` and instructs passing `connect_args={"client": my_client}` on bare `"bigquery://"`. |
| `DialectKeywordArgumentFutureWarning` | `Stage 1a` | `create_connect_args()` | Any of the 6 deprecated `__init__` kwargs passed (`is not None`). Template lists sorted kwarg names, names `connect_args` replacements (plus `alembic.ini` URL-query equivalents `?location=`, `?credentials_path=`, `?billing_project_id=`, and for `billing_project_id` explicitly documents URL `?billing_project_id=` or `project` + `dataset_project_id`), and cites `2.0.0` removal (`TypeError`). |
| `LegacyQueryParameterFutureWarning` | `Stage 1a` | `create_connect_args()` | Any of the 11 legacy unprefixed URL `QueryJobConfig` keys present. Template maps each legacy key to its exact `?default_query_job_config_<field>=` replacement and cites `2.0.0` removal. |
| `ClientOptionConflictFutureWarning` | `Stage 1a` | `create_connect_args()` | Legacy `__init__` kwargs overlapping URL params (including cross-key credential overlaps and equal values; excluding `client_options={"api_key": ...}` vs. URL credentials, which flow to `dbapi.connect()`'s mutual-exclusion `ValueError`). Template names both what the caller typed (URL key + `__init__` kwarg names) and the canonical URL / `connect_args` replacement per [Contract §2 step 5](#2-flat-parameter-parsedurl-evolution-_credentialshidingurl-and-zero-io-create_connect_argsurl-stage-1a), citing `2.0.0` `TypeError`. |
| `UnknownQueryParameterFutureWarning` | `Stage 1b` | `create_connect_args()` | Unrecognized keys in `url.query`. Template lists a bounded, printable-ASCII-sanitized subset of sorted unknown key names without echoing `url` or parameter values. |
| `DefaultScopesFutureWarning` | `OAuth Scopes Phase 1` | `BigQueryDialect.connect()` (after `super().connect()`) | Owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md). |

* **Caller-frame filter caveat & `2.x` inert retention:** Because warnings point at the caller's frame, callers filter by `category=<WarningClass>` (not `module="sqlalchemy_bigquery"`). All retired `1.x` warning classes remain importable as documented inert classes in `sqlalchemy_bigquery.exceptions` through `2.x` (removed in `3.0.0`) so cross-version `warnings.filterwarnings` imports do not fail. If the `2.x` `_LegacyInitConfig` fallback path is exercised, `DialectKeywordArgumentFutureWarning` and `ClientOptionConflictFutureWarning` remain active (not inert) in `2.x`.

#### 7. Multi-Document Ownership Boundary and Documentation Coordination

* **Ownership boundary in `docs/designs/`:** See [Cross-Design Merge Sequence](#cross-design-merge-sequence) above and [`docs/designs/README.md`](./README.md) for ownership and merge sequencing across all eight design documents.
* **Connection and Storage documentation updates:** Prerequisite `Order 0c` ([`documentation-and-doctests.md`](./documentation-and-doctests.md)) establishes `docs/connection.rst` and `docs/bqstorage.rst` as the canonical guides (with a trimmed `README.rst` and `docs/README.rst -> ../README.rst` symlink verified by `test_doctests.py`). `Stage 1a` updates `docs/connection.rst` (flat `connect_args` and 1:1 URL query keys, bare `"bigquery://"` for `connect_args={"client": ...}`, `billing_project_id=` migration examples, `client_options_api_key` masking and fail-fast `project`/`quota_project_id` requirements, pooling `QueuePool` overflow tuning vs. `NullPool`, URL-only `QueuePool`/`StaticPool` guidance, temporary `Stage 1a`–`1c` legacy `Credentials` cache behavior, pre-scoped `credentials` with `scopes=...` for `NullPool`/Superset, `prefer_bqstorage_client=False`, and pre- vs. post-connect `os.fork()`), updates `docs/bqstorage.rst` for `google-cloud-bigquery >= 3.48.0`'s fetch-time `BigQueryReadClient` creation, and updates `BigQueryDialect.__doc__` and offline compilation docstrings for zero-I/O `create_engine("bigquery://...")`.

---

## Non-Functional Requirements

* **Ecosystem & Version Compatibility:** Maintain 1:1 naming across URL scalar parameters (except path-slot `project` / `default_query_job_config_default_dataset` and URL/dialect-only keys), `connect_args`, and `google.cloud.bigquery.dbapi.connect()`, inherit `DefaultDialect.connect()` in `2.0.0`, match upstream `google-cloud-core` client factory and constructor project-precedence semantics, and support `sqlalchemy>=1.4.41,<3.0.0` on Python `>=3.11`.
* **Security & Privacy:** Never echo `url`, sensitive parameter values (`credentials_base64`, `credentials_path`, `credentials_info`, `client_options_api_key`, `client_options_scopes`), unknown query values, or unbounded key names in warnings or exceptions (including before `engine_created()` installs `_CredentialsHidingURL`). Exclude `credentials_base64` and `client_options_api_key` from `ParsedURL.__repr__()`, exclude `credentials_base64`, `credentials_info`, and `client_options` from `_LegacyInitConfig.__repr__()`, and mask `credentials_base64` and `client_options_api_key` in `_CredentialsHidingURL` wherever SQLAlchemy masks `url.password`. Restrict `credentials_path`, `credentials_info`, and `?credentials_base64=` to `service_account.Credentials` only (never calling `google.auth.load_credentials_from_file()`). Never mutate caller `Mapping` (including `dict`), `ClientInfo`, or `Credentials` inputs.
* **Performance & Resource Management:** `create_connect_args()` performs zero BigQuery API, GCP authentication, or filesystem I/O. Each pooled `dbapi.Connection` owns and closes its `bigquery.Client`, lazily creates and closes `BigQueryReadClient` only on Storage-eligible fetches, and copies `ClientInfo` and mutable `QueryJobConfig` containers per connection for thread safety under `QueuePool`.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) in `sqlalchemy-bigquery`, and 100% branch coverage (`nox -s cover`, including `tests/unit` per `packages/google-cloud-bigquery/.coveragerc`), strict `mypy`, and `unit_noextras` (unit tests without optional `[bqstorage]` extras) in `google-cloud-bigquery`; verify across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`); and verify `tests/unit/test_doctests.py` (docstring doctests and `docs/README.rst` symlink guard).

---

## Risks & Limits

* **Security boundaries (secrets in URLs and local file paths):**
  * `_CredentialsHidingURL` runs in `engine_created()` after `create_connect_args()`, does not wrap standalone `make_url()` objects, and leaves raw strings in `engine.url.query`; `ClientOptions.__repr__()` also prints `api_key` in cleartext. Allowing `?client_options_api_key=` in URLs (supporting Google Cloud Express mode) alongside legacy `?credentials_base64=` creates secret-in-URL exposure if URLs or `ClientOptions` are logged outside `repr(engine)`. *Mitigation:* mask both keys in `_CredentialsHidingURL`, exclude secrets from `ParsedURL` and `_LegacyInitConfig` `repr()`, never echo `url`, raw query values, or chained decode tracebacks (`from None`) in exceptions/warnings, and document preferring `connect_args` over URL secrets in `docs/connection.rst`.
  * `client_options_api_key` requires `google-cloud-core >= 2.4.2` and `google-auth >= 2.15.0` (on `google-cloud-bigquery`'s current `2.4.1`/`2.14.1` lower bounds, `google-cloud-core` silently ignores `api_key` and falls back to ADC), cannot be combined with `client_options_quota_project_id` (`google.auth.api_key.Credentials` has no `with_quota_project()`), and requires an explicit `project` (`project` arg, `GOOGLE_CLOUD_PROJECT`, or `GCLOUD_PROJECT`) so `ClientWithProject.__init__` does not silently discover and bill an ambient ADC project. *Mitigation:* raise `google-cloud-bigquery`'s floors in standalone `Order 0f`, fail fast with `ValueError` in `dbapi.Connection.__init__()` on empty/whitespace `api_key`, `client_options_quota_project_id` conflicts, or missing project, and document all constraints in docstrings and `docs/connection.rst`.
  * `?credentials_path=` reads a local JSON path on checkout, so SQLAlchemy URLs must remain trusted configuration. *Mitigation:* restrict loading to `bigquery.Client.from_service_account_json()` / `service_account.Credentials` (never `google.auth.load_credentials_from_file()`, avoiding WIF/external-account SSRF).
* **Upstream signature breadth (49 parameters) and drift against `google-api-core` / `QueryJobConfig` / `ConnectionProperty`:**
  * Flattening `ClientOptions` (6), direct Standard-SQL `QueryJobConfig` (17), and sub-struct leaves (16) creates a wide signature (including long names such as `default_query_job_config_destination_encryption_configuration_kms_key_name`) and leaves `default_query_job_config_labels` shallowly replaced by `.union()`.
  * *Mitigation:* group parameters by config class in docstrings, label Preview/Beta parameters as excluded from GA breaking-change guarantees, direct callers needing unmapped `ConnectionProperty` keys to `connect_args={"client": ...}` or `execution_options(job_config=...)`, and use a subset drift-guard test (`actual - mapped <= excluded`) so older `google-api-core` constraint pins (such as `2.28.0`) pass.
* **11 existing unprefixed URL query keys deprecated for `2.0.0` (and `alembic.ini` `__init__` kwargs):** Existing URLs using `?dry_run=`, `?maximum_bytes_billed=`, `?labels=`, `?priority=`, `?use_query_cache=`, `?destination=`, `?clustering_fields=`, `?create_disposition=`, `?write_disposition=`, `?schema_update_options=`, or `?destination_encryption_configuration=` emit `LegacyQueryParameterFutureWarning` in `1.x` and break in `2.0.0`; `alembic.ini` files setting `sqlalchemy.location`, `sqlalchemy.credentials_path`, or `sqlalchemy.billing_project_id` must move those options into `sqlalchemy.url` because `engine_from_config()` has no `.ini` syntax for `connect_args`. *Mitigation:* extended `1.x` deprecation window with warnings naming exact URL and `connect_args` replacements, plus the `3.0.0` `_LegacyInitConfig` fallback path if `2.0.0` releases early.
* **`1.20.0` minor-release behavior changes (strict validation, custom `module=`, and non-flag `connect_args={"client": ...}`):**
  * Callers combining `connect_args={"client": my_client}` with a URL host, dataset, or options **without** `?user_supplied_client=true` (an undocumented `1.19.0` pattern that built and discarded an eager client) receive `ValueError` from `dbapi.connect()` in `1.20.0`; callers using `?user_supplied_client=true` continue working through `1.x` with `UserSuppliedClientFutureWarning`.
  * Previously ignored misconfigured URL keys (`?project=`, `?client=`, `?credentials=`, `?credentials_info=`, `?client_options=`, etc.), repeated URL query keys (`tuple`), contradictory single-URL options (`?client_options_api_key=` + `?credentials_*`, `time_partitioning_*` + `range_partitioning_*`), and non-`None` excluded legacy `client_options` fields (`credentials_file`, `client_encrypted_cert_source`, `api_audience`, `tracer_provider`) raise `ValueError` in `1.20.0`, and custom `create_engine(..., module=...)` DB-API shims expecting only the `1.19.0` 3-parameter signature will receive `client_info` and `client_options_scopes`. *Mitigation:* document all three `1.20.0` constraints in `docs/connection.rst` and release notes.
* **SQLAlchemy `make_url(keep_blank_values=False)` blank-value stripping:** String URLs with empty values (such as `?billing_project_id=` or `?client_options_api_key=`) have those keys stripped by SQLAlchemy before `parse_url()` runs, falling back silently to defaults/ADC. *Mitigation:* reject empty strings preserved in `url.query` (e.g., `URL.create()`) and document the string-URL caveat in `docs/connection.rst`.
* **In-memory `?credentials_base64=` decoding and mapping asymmetry:** `?credentials_base64=` decodes base64+JSON eagerly in `create_connect_args()` and maps to `cparams["credentials_info"]` (so `connect_args={"credentials_info": ...}` overrides it silently). *Mitigation:* raise sanitized `ValueError(...) from None` for invalid base64, invalid/non-`dict` JSON, or empty `{}` (`"e30="`), keep RSA PEM parsing lazy in `dbapi.Connection.__init__()`, and document the mapping behavior in `docs/connection.rst`.
* **Pooling resource multiplication, overflow churn, OAuth2 token overhead, and pre-scoped `credentials` trade-offs:**
  * Moving from 1 shared `bigquery.Client` per `Engine` to 1 per pooled `dbapi.Connection` means SQLAlchemy's default `QueuePool(pool_size=5, max_overflow=10)` can hold up to **15 independent `bigquery.Client` instances** (`requests.Session` pools and independent OAuth2 token exchanges) per `Engine`, multiplying cold-start token-endpoint / metadata-server QPS and open sockets across multi-worker services. Furthermore, `QueuePool` overflow connections (slots 6–15) are created during traffic bursts and closed immediately on `conn.close()`, causing burst-connection thrashing. Passing `connect_args={"credentials_info": sa_dict}` under `NullPool` (or unmigrated Apache Superset passing `create_engine(..., credentials_info=sa_dict)` under `NullPool`) would re-parse the RSA key and mint a fresh OAuth2 token (~100–300 ms) on every checkout.
  * *Mitigation:*
    * Lazy `BigQueryReadClient` creation (`Order 0d`, [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md)) eliminates unused gRPC channels for reflection/DDL/`pool_pre_ping`.
    * In `Stage 1a` (`1.20.0`), `BigQueryDialect.connect()` includes a temporary, fork-safe lazy `Credentials` cache scoped strictly to deprecated `_LegacyInitConfig` credentials ([Contract §3 Shim 2](#3-temporary-1x-bigquerydialectconnect-override--stage-1c-cache-removal--deleted-in-200)) so unmigrated Apache Superset deployments pulling `sqlalchemy-bigquery<2` do not suffer per-checkout OAuth2 overhead on `1.20.0`. Once `Order 6` (Apache Superset PR) migrates `BigQueryEngineSpec` to pre-scoped `connect_args={"credentials": shared_creds}`, `Stage 1c` (`1.21.0`) deletes this temporary cache ahead of `2.0.0`.
    * Document `QueuePool` sizing (`pool_size` / `max_overflow=0` for bursty workloads to prevent overflow thrashing), recommend `QueuePool` or `StaticPool` for URL-only callers who cannot pass pre-scoped `credentials`, and document pre-scoped `connect_args={"credentials": shared_creds}` (zero pre-connect network I/O; cached tokens reused across `NullPool` checkouts when `scopes=...` is passed at construction so `requires_scopes` is `False` and any `quota_project_id` is set directly on `shared_creds`, since `google-cloud-core` clones credentials with `token=None` otherwise).
  * **Pre-scoped `credentials` caveats (standard `google-cloud-core` behavior):** (1) Because `with_scopes_if_required()` skips scope changes when `requires_scopes` is `False`, any `?client_options_scopes=` or `connect_args["client_options_scopes"]` supplied alongside pre-scoped `credentials` is ignored; (2) on hostless URLs with `GOOGLE_CLOUD_PROJECT` set, migrating from `credentials_info=sa_dict` (`Client.from_service_account_info`: `sa_dict["project_id"] > GOOGLE_CLOUD_PROJECT`) to pre-scoped `credentials=service_account.Credentials.from_service_account_info(sa_dict, scopes=("https://www.googleapis.com/auth/cloud-platform",))` (`Client(credentials=...)`: `GOOGLE_CLOUD_PROJECT > creds.project_id`) shifts project precedence, so hostless callers should set `project` explicitly in the URL host or `connect_args["project"]`.
* **Shared mutable references in `DialectEvents.do_connect`:** While sequences in `cparams` are immutable `tuple`s, `ClientInfo`, `credentials_info`, and `default_query_job_config_labels` remain mutable references shared across checkouts; a `do_connect` listener mutating `cparams["default_query_job_config_labels"]` in place corrupts subsequent checkouts across threads. *Mitigation:* document copying mutable values before modifying them in `do_connect` listeners (and `dbapi.connect()` copies mutable inputs per connection).
* **`-W error` failures from `FutureWarning` subclasses:** Default-visible `FutureWarning`s fail `-W error` suites until filtered or upgraded. *Mitigation:* dedicated filterable subclasses in `sqlalchemy_bigquery.exceptions`, emitting `DefaultScopesFutureWarning` after `super().connect()` succeeds, and landing the Apache Superset PR ahead of `Stage 1c` (`1.21.0`) and `2.0.0`.
* **Dependency floor bump (`google-cloud-bigquery>=3.48.0`, `google-cloud-core>=2.4.2`, `google-auth>=2.15.0`, `google-api-core>=2.46.2`) and pip downgrade hazard:** Raising `google-cloud-bigquery` to `>=3.48.0` requires `google-api-core[grpc]>=2.28.0` (making `grpcio` mandatory even without `[bqstorage]`), `google-cloud-core>=2.4.2`, `google-auth[pyopenssl]>=2.15.0`, and `packaging>=24.2.0`; `sqlalchemy-bigquery`'s `google-api-core>=2.46.2` floor (`OAuth Scopes Phase 0` / `Stage 1a`) additionally requires `opentelemetry-api>=1.44.0,<2.0.0`, `googleapis-common-protos>=1.69.2`, and `proto-plus>=1.26.1`. In environments that pin `google-cloud-bigquery<3.48.0`, `google-cloud-core<2.4.2`, `google-api-core<2.46.2`, or `opentelemetry-api<1.44.0` without pinning `sqlalchemy-bigquery>=1.20.0`, `pip` will silently resolve an older `sqlalchemy-bigquery<=1.19.x` release instead of upgrading. *Mitigation:* publish `3.48.0` ahead of `Stage 1a` (backward-compatible with `sqlalchemy-bigquery <= 1.19.0`), pin all lower bounds in `testing/constraints-3.11.txt`, and document pinning `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0`.
* **`connect_args["client_options_scopes"]` token-syntax validation in `2.0.0`:** Deleting `BigQueryDialect.connect()` in `2.0.0` delegates `connect_args["client_options_scopes"]` directly to `dbapi.connect()`. *Mitigation:* `dbapi.connect()` (`3.48.0`) enforces `TypeError` on `str`/`bytes`/non-`Sequence` containers and non-`str` elements, `ValueError` on empty sequences and elements failing [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) `scope-token` (excluding `,`, redacted error messages), and order-preserving deduplication—matching URL `?client_options_scopes=` validation in `parse_url.py`.
* **Remaining telemetry, execution, custom-pool, and fork limits (with mitigations/tracking):**
  * Explicit `dbapi.connect(client=my_client, client_info=custom)` ignores `client_info` — *mitigation:* documented in `connect()` docstrings; configure `client_info` on `my_client`.
  * Auto-created `BigQueryReadClient` instances omit `sqlalchemy-bigquery` `client_info` (attributed as `pandas-gbq`) — *tracked in [Future Improvements](#future-improvements)*.
  * `do_execute_no_params()` and `do_executemany()` do not forward `execution_options["job_config"]` — *tracked in [Future Improvements](#future-improvements)*.
  * Custom `creator=` and `pool=` bypass `BigQueryDialect.connect()` warnings in `1.x` — *mitigation:* documented limit; eager URL/dialect warnings in `create_connect_args()` still fire.
  * Post-connect `os.fork()` with `bqstorage` (`grpcio`) remains fork-unsafe once a Storage fetch has initialized the gRPC channel — *mitigation:* lazy `BigQueryReadClient` reduces exposure; document creating engines pre-connect or calling `engine.dispose()` before `os.fork()` in `docs/connection.rst`.

---

## Alternatives Considered

### Connection-Arguments and DB-API Boundary Alternatives

#### 1. Keep client/auth kwargs on `BigQueryDialect.__init__` with `create_connect_args() -> ([], {})` and upstream `close_client`

* **Pros:** Avoids deprecating existing `1.x` top-level `create_engine()` kwargs and flat `alembic.ini` keys (`sqlalchemy.location`, `sqlalchemy.credentials_path`), adds only one parameter (`close_client`) to `google.cloud.bigquery.dbapi.connect()`, and keeps eager validation inside `create_engine()`.
* **Cons:** Breaks standard SQLAlchemy dialect conventions (first-party dialects reserve `Dialect.__init__` for SQLAlchemy-layer behavior such as `arraysize`, reflection, and type conversion, routing driver/auth/transport options through `create_connect_args(url)` + `connect_args` → `dbapi.connect()`); prevents tools exposing only `(url, connect_args)` (such as BI connectors and Airflow hooks) from passing client/auth options; hides URL-derived parameters from `DialectEvents.do_connect`; and requires `BigQueryDialect.connect()` to construct `bigquery.Client` and manage an upstream `close_client=True` ownership flag.
* **Reason for Rejection:** Expanding upstream `dbapi.connect()` with flat parameters lets `dbapi.Connection` own `bigquery.Client`, exposes URL parameters to `DialectEvents.do_connect`, and lets `2.0.0` remove `BigQueryDialect.connect()`.

#### 2. Return `([], {})` from `create_connect_args(url)` while expanding `dbapi.connect()` (raising `ValueError` on all URL-vs-`connect_args` overlaps)

* **Pros:** Delivers only caller `connect_args` to `BigQueryDialect.connect()`, enabling unconditional `ValueError` on any URL-vs-`connect_args` overlap without value-tracking state.
* **Cons:** Breaks standard SQLAlchemy `create_connect_args(url) -> cparams` flow, hides URL parameters from `DialectEvents.do_connect`, and requires maintaining a permanent `BigQueryDialect.connect()` override in `2.0.0`.
* **Reason for Rejection:** Using SQLAlchemy's standard shallow `.union()` override on flat parameters eliminates composite field overwrites while letting `BigQueryDialect` inherit `DefaultDialect.connect()` in `2.0.0`.

#### 3. Pass nested `client_options` and `default_query_job_config` objects on `dbapi.connect()` (or pack prefixed URL keys into nested objects like `MySQLDialect_mysqldb`)

* **Pros:** Mirrors `bigquery.Client.__init__` and `spanner_dbapi.connect()` with ~8–10 keyword-only parameters on `dbapi.connect()`, and automatically tracks future `ClientOptions` and `QueryJobConfig` fields without signature updates.
* **Cons:** SQLAlchemy's shallow `immutabledict(cparams).union(connect_args)` replaces the entire nested object whenever URL and `connect_args` set sibling subfields—passing `connect_args={"client_options": {"universe_domain": "..."}}` discards URL `?scopes=`, passing `connect_args={"default_query_job_config": QueryJobConfig(labels=...)}` discards URL `?dry_run=true` and `/dataset`, and passing `connection_properties` discards `dataset_project_id`. Additionally, any dialect-side deep merge in `BigQueryDialect.connect()` would either hide URL options from `DialectEvents.do_connect` or fight SQLAlchemy's `.union()`.
* **Reason for Rejection:** Flattening supported fixed-schema structs into prefixed leaf parameters makes every subfield compose under SQLAlchemy's shallow `.union()` and work in `alembic.ini` without a permanent `BigQueryDialect.connect()` override *(note: under flat `cparams`, `ClientInfo`, `credentials_info`, and `default_query_job_config_labels` remain mutable references in `do_connect`, whereas sequences are emitted as immutable `tuple`s and `dbapi.connect()` copies mutable inputs per connection)*.

#### 4. Exhaustive 57-parameter keyword-only flattening (including deprecated, unread, Legacy-SQL, and cursor-overwritten fields) vs. explicit 46-parameter subset

* **Pros:** Mechanically mirrors every property on `ClientOptions` and `QueryJobConfig` with minimal exclusion logic.
* **Cons:** Promotes already-deprecated fields (`client_options_credentials_file` with WIF/SSRF risk in URLs and `google-api-core 3.0` removal; `time_partitioning_require_partition_filter` emitting `PendingDeprecationWarning`), unread no-op `ClientOptions` fields (`client_encrypted_cert_source`, `api_audience`, `tracer_provider`), Legacy-SQL-only properties (`allow_large_results`, `flatten_results`, `use_legacy_sql`, `udf_resources`, `maximum_billing_tier`), and `query_parameters` (unconditionally overwritten by `dbapi/cursor.py`) into `dbapi.connect()`.
* **Reason for Rejection:** An explicit 46-parameter keyword-only subset (49 total) preserves 1:1 SQLAlchemy ecosystem compatibility—including `client_options_api_key` for Google Cloud Express mode—while omitting those 11 deprecated, unread, Legacy-SQL, and cursor-overwritten fields, and retaining documented Preview/Beta Standard-SQL query options (excluded from GA breaking-change guarantees).

#### 5. Unprefixed `QueryJobConfig` parameter names or permanent unprefixed URL aliases

* **Pros:** Leaving `QueryJobConfig` kwargs unprefixed (`dry_run`, `maximum_bytes_billed`, `labels`) avoids deprecating the 11 existing unprefixed URL keys; keeping the 11 unprefixed keys as permanent URL aliases in `parse_url()` avoids breaking existing URL strings while prefixing `dbapi.connect()`.
* **Cons:** Unprefixed kwargs place 33 job-config names (including `labels`, `reservation`, `priority`, and `destination`) directly on `dbapi.connect()`, risking collisions with future `bigquery.Client` parameters. Permanent aliases maintain duplicate URL spellings indefinitely (requiring dual-key conflict checks) and break 1:1 URL-to-`connect_args` naming. Any heuristic criterion ("omit prefix when unambiguous today") becomes brittle if `bigquery.Client` adds matching parameters later.
* **Reason for Rejection:** One uniform prefix boundary—top-level `bigquery.Client` parameters unprefixed, all `ClientOptions` (`client_options_*`) and `QueryJobConfig` (`default_query_job_config_*`) fields prefixed, with `LegacyQueryParameterFutureWarning` in `1.x` ahead of `2.0.0` removal—eliminates duplicate keys and avoids collisions between `QueryJobConfig` and future `bigquery.Client` parameters across URLs, `connect_args`, `do_connect`, and `dbapi.connect()`.

#### 6. Union-typed `credentials: Union[Credentials, str, Mapping]` vs. separate `credentials_path` / `credentials_info` on `dbapi.connect()` (or eager loading in `sqlalchemy-bigquery`)

* **Pros:** Union-typed `credentials` matches `spanner_dbapi.connect(credentials: Union[Credentials, str])` and lets `connect_args={"credentials": creds}` override URL `?credentials_path=` via `.union()`. Keeping file loading eager in `sqlalchemy-bigquery` avoids adding credential helper kwargs upstream.
* **Cons:** Overloading `str` on `credentials=` breaks 1:1 parity with URL `?credentials_path=` and risks confusing callers who pass a raw string token or base64 blob instead of a file path. Keeping file loading eager in `create_connect_args()` performs filesystem I/O in `create_engine()`, breaks offline SQL generation (CUJ 4) on `?credentials_path=` URLs, and prevents reloading rotated key files on `pool_recycle`.
* **Reason for Rejection:** Separate typed `credentials_path: Optional[str]` and `credentials_info: Optional[Mapping[str, Any]]` (service-account-only, mutually exclusive with `credentials` and `client_options_api_key`) keep `create_engine()` zero-file-I/O, preserve 1:1 URL-to-`connect_args` naming, support `pool_recycle` key rotation, and give `QueuePool` JSON-config callers and `?credentials_base64=` a pure-dict target (while `NullPool` / Superset workloads use pre-scoped `connect_args={"credentials": ...}` to preserve cached OAuth2 tokens).

#### 7. JSON-encoded URL query values or `**kwargs` prefix matching for dynamic `labels` keys

* **Pros:** JSON strings in URL query parameters can represent arbitrary nested structs without flattening; accepting `**kwargs` on `dbapi.connect()` for `default_query_job_config_labels_<user_key>` allows merging individual labels across URL and `connect_args`.
* **Cons:** Percent-encoded JSON expands URL length and requires `%%` double-escaping in `alembic.ini` (`configparser`); accepting `**kwargs` on `dbapi.connect()` breaks the explicit typed-signature constraint and weakens static type checking for typoed keys.
* **Reason for Rejection:** Keeping `default_query_job_config_labels: Optional[Mapping[str, str]]` as an explicit typed parameter encoded via `parse_url.py`'s existing `k:v,k2:v2` URL convention avoids `%%` escaping in `alembic.ini` and keeps `dbapi.connect()` typed with no `**kwargs`.

#### 8. Unconstrained `**kwargs` forwarding to `bigquery.Client` on `dbapi.connect()`

* **Pros:** Forwards future `bigquery.Client.__init__` parameters automatically without modifying `dbapi.connect()`.
* **Cons:** Exposes private `_http` and non-query `default_load_job_config` on a GA PEP 249 function, degrades `mypy` and Sphinx documentation, and turns typoed kwargs combined with `client=` into misleading mutual-exclusion `ValueError`s instead of `TypeError`.
* **Reason for Rejection:** Explicit keyword-only typed parameters keep private internals out of the GA API and preserve accurate `TypeError` diagnostics.

#### 9. Intercept client/auth options in `BigQueryDialect.connect()` without changing `google.cloud.bigquery.dbapi.connect()`

* **Pros:** Enables `(url, connect_args)` tools without expanding `google-cloud-bigquery`'s DB-API signature.
* **Cons:** Violates SQLAlchemy's core contract that `connect_args` matches `BigQueryDialect.import_dbapi().connect()` (breaking `creator=lambda: dbapi.connect(...)`), keeps `BigQueryDialect` constructing `bigquery.Client`, and still requires upstream `close_client`.
* **Reason for Rejection:** Expanding `google.cloud.bigquery.dbapi.connect()` upstream aligns `connect_args` 1:1 with `import_dbapi().connect()` and also benefits standalone PEP 249 callers.

#### 10. Thin `sqlalchemy_bigquery.dbapi` (or `_dbapi`) wrapper subpackage or copying `google.cloud.bigquery.dbapi` into `sqlalchemy-bigquery`

* **Pros:** Decouples `sqlalchemy-bigquery`'s `connect()` signature from `google-cloud-bigquery` release cycles.
* **Cons:** Creates a competing BigQuery DB-API surface (or duplicates ~1,500 lines across six modules), breaks `BigQueryDialect.import_dbapi() is google.cloud.bigquery.dbapi` and `create_engine(..., module=google.cloud.bigquery.dbapi)`, and still requires upstream `google-cloud-bigquery` teardown fixes (`bigquery.Client.close()` and `Connection.close()`).
* **Reason for Rejection:** Expanding upstream `google.cloud.bigquery.dbapi.connect()` preserves one canonical BigQuery DB-API module.

### Lifecycle, Compatibility, and Documentation Alternatives

#### 11. Deprecating URL credential parameters (`?credentials_path=`, `?credentials_base64=`) alongside `__init__` kwargs

* **Pros:** Removes service-account decoding and `_CredentialsHidingURL` redaction from `sqlalchemy-bigquery`.
* **Cons:** Breaks `alembic.ini` (`sqlalchemy.url`) and URL-only connectors that cannot pass Python `Credentials` objects in `connect_args`.
* **Reason for Rejection:** Keeping URL credential parameters preserves `alembic.ini` and URL-only workflows while migrating Python callers to `connect_args={"credentials": ...}` / `{"credentials_path": ...}` / `{"credentials_info": ...}`.

#### 12. Manual `service_account.Credentials` loading with `GOOGLE_CLOUD_PROJECT > credentials.project_id` precedence for `credentials_path` / `credentials_info`

* **Pros:** Gives all three credential parameters (`credentials`, `credentials_path`, `credentials_info`) identical hostless precedence (`explicit project > GOOGLE_CLOUD_PROJECT > credentials.project_id > ADC`), so migrating a hostless URL from `credentials_info=sa_dict` to pre-scoped `credentials=` never shifts which project is billed.
* **Cons:** Diverges from upstream `bigquery.Client.from_service_account_json()` / `from_service_account_info()` (where `google-cloud-core`'s `_ClientFactoryMixin` sets `project = info.get("project_id")` when `project` is omitted) and sibling `spanner_dbapi`; introduces an unforced `2.0.0` breaking change for hostless URL callers using `?credentials_path=` or `?credentials_base64=` when `GOOGLE_CLOUD_PROJECT` is set; and requires maintaining a complex `1.x` pre-loading shim and `HostlessProjectPrecedenceFutureWarning` in `BigQueryDialect.connect()`.
* **Reason for Rejection:** Reusing `bigquery.Client.from_service_account_json()` and `from_service_account_info()` (omitting `"project"` when `project is None`) matches upstream client factory methods and sibling `spanner_dbapi`, preserves `1.x` behavior with zero breaking change, and eliminates the `1.x` hostless precedence shim; `credentials=` continues to follow `bigquery.Client(credentials=...)` (`GOOGLE_CLOUD_PROJECT > credentials.project_id`), with the `credentials_info` → `credentials` migration caveat documented in [Risks & Limits](#risks--limits) and `docs/connection.rst`.

#### 13. Value-matching URL host/dataset against `client.project` / `default_dataset` when `connect_args={"client": ...}` is passed

* **Pros:** Avoids breaking callers whose URL happens to repeat the exact project and dataset already configured on `my_client`.
* **Cons:** Requires type- and project-sensitive equality checks across `DatasetReference` vs. `str` and cross-project `dataset_project_id`, still lets subsequent client mutations diverge from the URL, and prevents deleting `BigQueryDialect.connect()` in `2.0.0`.
* **Reason for Rejection:** Retaining `?user_supplied_client=true` early return in `1.x` (emitting `UserSuppliedClientFutureWarning`) while letting `dbapi.connect()` enforce unconditional `ValueError` on conflicting options without `?user_supplied_client=true` avoids fragile parameter tracking or value-matching and removes `BigQueryDialect.connect()` in `2.0.0`.

#### 14. Permanent shared `bigquery.Client` per `Engine`, permanent dialect-level `Credentials` cache, or `spanner_dbapi`-style global DB-API client cache

* **Pros:** Avoids multiple `requests.Session` pools and per-checkout OAuth token exchanges under `NullPool` or `QueuePool` burst overflow.
* **Cons:** Permanently overrides SQLAlchemy's user-configured pooling contract (`NullPool`, `engine.dispose()` during active checkouts, and `os.fork()` safety) and introduces permanent process-global LRU/locking/fork-invalidation state that BigQuery (unlike Spanner's stateful gRPC session pools) does not need.
* **Reason for Rejection:** Matching SQLAlchemy's one-driver-connection-per-pool-slot model preserves SQLAlchemy's configured pool behavior; callers who want shared OAuth tokens pass pre-scoped `connect_args={"credentials": shared_creds}` or configure `QueuePool` / `StaticPool`. `Stage 1a` (`1.20.0`) limits caching to a narrowly scoped, temporary fork-safe lazy `Credentials` cache for deprecated `_LegacyInitConfig` credentials only (bridging unmigrated Apache Superset `NullPool` workloads) and deletes it in `Stage 1c` (`1.21.0`) once `Order 6` lands—without waiting for `2.0.0`.

#### 15. Using `DeprecationWarning` instead of `FutureWarning` for deprecated `__init__` kwargs, or committing to a mandatory three-version (`1.x` → `2.0.0` → `3.0.0`) schedule

* **Pros:** `DeprecationWarning` avoids failing `-W error` runs for users of older Apache Superset versions; a mandatory `3.0.0` schedule guarantees a full `2.x` migration window.
* **Cons:** `DeprecationWarning` is silent by default in Python, delaying migration until `2.0.0` breaks callers; carrying deprecated `__init__` kwargs across both `1.x` and `2.x` increases multi-year maintenance under 100% branch coverage.
* **Reason for Rejection:** `FutureWarning` subclasses emit default-visible warnings during a `1.x` deprecation window paired with an Apache Superset PR ahead of `Stage 1c` (`1.21.0`) and `2.0.0`, while isolating `_LegacyInitConfig` keeps `3.0.0` deferral available as a fallback if `2.0.0` releases early.

---

## Additional Resources

* SQLAlchemy 2.1 docs: [Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) (also [2.0 Engine Configuration](https://docs.sqlalchemy.org/en/20/core/engines.html) and [1.4 Engine Configuration](https://docs.sqlalchemy.org/en/14/core/engines.html))
* BigQuery REST API v2: [`ConnectionProperty`](https://cloud.google.com/bigquery/docs/reference/rest/v2/ConnectionProperty) and [`JobConfigurationQuery`](https://cloud.google.com/bigquery/docs/reference/rest/v2/Job#jobconfigurationquery)
* Companion designs: [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md), [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Offline SQL generation / credential-free `create_engine()` motivation: [`sqlalchemy/sqlalchemy#7459`](https://github.com/sqlalchemy/sqlalchemy/discussions/7459) and [`googleapis/google-cloud-python#15808`](https://github.com/googleapis/google-cloud-python/issues/15808)
* Upstream project precedence decision (`GOOGLE_CLOUD_PROJECT > credentials.project_id`): [`googleapis/python-cloud-core#27`](https://github.com/googleapis/python-cloud-core/issues/27)
* Package end-user documentation: [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/reference.rst`](../reference.rst), and [`docs/alembic.rst`](../alembic.rst)
* Packaging and dependency metadata: [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt)
* BigQuery DB-API and Client implementation (sibling package): [`connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py), [`cursor.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/cursor.py), and [`client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py)

---

## Future Improvements

> **Proposed — not implemented yet.** Out-of-scope follow-ups outside the active Lifecycle and OAuth Scopes designs. Move an item to a dedicated design document or GitHub issue when active, and delete its row in the PR that ships it.

| Item | Impacted area | Notes |
| :--- | :--- | :--- |
| Storage Read API `client_info` attribution | `google-cloud-bigquery` `dbapi/connection.py` | Propagate `sqlalchemy-bigquery` user-agent token to auto-created `BigQueryReadClient` instances (currently attributed as `pandas-gbq`). |
| Forward `execution_options["job_config"]` in `do_execute_no_params()` & defensive copy in `Cursor._execute()` | `sqlalchemy_bigquery/base.py`, `google-cloud-bigquery` `dbapi/cursor.py` | Ensure parameterless SQL preserves `QueryJobConfig(labels=...)`, avoid in-place `query_parameters` mutation on shared caller `job_config`, and chain `raise exceptions.DatabaseError(exc) from exc` in `Cursor._execute()` (which currently raises `exceptions.DatabaseError(exc)` without `from exc`, dropping the original BigQuery exception chain). |
| Audit unsupported URL slots (`username`, `password`, `port`) | `sqlalchemy_bigquery/parse_url.py` | Evaluate rejecting placeholder `url.username`, `url.password`, and `url.port` slots in a future major release (`Stage 1a` already rejects repeated URL query keys uniformly across all parsed keys). |
| Test-registration cleanup | `tests/conftest.py` | Remove redundant test-only `bigquery.bigquery` registration in `tests/conftest.py` (`docs/conf.py`'s `github_repo` cleanup is owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md), and package-wide public API/extras policy is owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)). |
| Drop EOL SQLAlchemy 1.4 support & evaluate async DB-API | `BigQueryDialect.dbapi()`, `setup.py` | Remove SQLAlchemy 1.4 compatibility branches once `setup.py` raises its lower bound to `sqlalchemy>=2.0`; revisit `create_async_engine()` only if an async BigQuery DB-API exists. |

---

## Detailed Implementation Plan

### Target Files to Create/Modify

#### Upstream Prerequisite PR (`Order 0f`, `packages/google-cloud-bigquery/`) — Dependency Floor Bump for `client_options_api_key`

##### 1. [`../../../google-cloud-bigquery/pyproject.toml`](../../../google-cloud-bigquery/pyproject.toml) & [`../../../google-cloud-bigquery/testing/constraints-3.11.txt`](../../../google-cloud-bigquery/testing/constraints-3.11.txt) (Modify)

* **Type / Scope:** Standalone upstream lower-bound dependency bump ahead of `Order 1`.
* **Proposed Changes:**
  * In `pyproject.toml`: raise dependency floors from `google-cloud-core >= 2.4.1, < 3.0.0` to `google-cloud-core >= 2.4.2, < 3.0.0` and from `google-auth[pyopenssl] >= 2.14.1, < 3.0.0` to `google-auth[pyopenssl] >= 2.15.0, < 3.0.0` so `google.auth.api_key` and `Client.__init__` API-key forwarding work on lower-bound installs instead of falling back to ambient ADC.
  * In `testing/constraints-3.11.txt`: update pins to `google-cloud-core==2.4.2` and `google-auth==2.15.0`.

#### Upstream PR (`Order 1`, `packages/google-cloud-bigquery/`, target `3.48.0`, after `Order 0d` & `Order 0f`) — Explicit Flat DB-API Expansion

##### 2. [`../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py`](../../../google-cloud-bigquery/google/cloud/bigquery/dbapi/connection.py) (Modify)

* **Type / Scope:** Upstream DB-API flat parameter expansion (building on `Order 0d`'s lazy `BigQueryReadClient` and lock-coordinated, isolated `Connection.close()`).
* **Proposed Changes:**
  * Expand `connect()` and `Connection.__init__()` to keep `(client=None, bqstorage_client=None, prefer_bqstorage_client=True)` positional-or-keyword and append the 46 explicit typed keyword-only parameters defined in [Contract §1](#1-upstream-googlecloudbigquerydbapiconnect-and-connection-3480) (no `**kwargs`, no nested `client_options`/`default_query_job_config`). Guard `bigquery_storage.BigQueryReadClient` under `if typing.TYPE_CHECKING:  # pragma: NO COVER` so `unit_noextras` avoids a runtime `ImportError` while `mypy` and `cover` pass.
  * Implement [Contract §1](#1-upstream-googlecloudbigquerydbapiconnect-and-connection-3480)'s fail-fast validations before file I/O or `bigquery.Client` construction:
    * When `client is not None`: ignore `client_info`; raise `ValueError(f"Cannot pass client together with: {', '.join(sorted(conflicting))}")` if any of the other 45 keyword-only parameters is non-`None`; set `self._owns_client = False`.
    * When `client is None`: enforce mutually exclusive credentials (`credentials`, `credentials_path`, `credentials_info`, `client_options_api_key`), `credentials_path` `TypeError`/`ValueError` (non-`str` / empty or whitespace), `client_options_api_key` `TypeError`/`ValueError` (non-`str`, empty/whitespace redacted, combined with `client_options_quota_project_id`, or `project is None` with neither `GOOGLE_CLOUD_PROJECT` nor `GCLOUD_PROJECT` non-empty), `Mapping` validation (`credentials_info`, `labels`, `table_definitions`), local `_validate_str_sequence()` in `dbapi/connection.py` (leaving `dbapi/_helpers.py` untouched) for `Sequence[str]` parameters + RFC 6749 §3.3 validation and order-preserving deduplication for `client_options_scopes`, `time_partitioning_*` vs. `range_partitioning_*` `ValueError`, and non-empty `str` `default_dataset`.
  * Build owned `bigquery.Client` (`self._owns_client = True`) via `ClientOptions`, `copy.copy(client_info)`, and explicit `is not None` dispatch (`Client.from_service_account_json()`, `Client.from_service_account_info(dict(...))`, omitting `"project"` when `project is None`, or `Client(project=project, credentials=credentials, ...)` with `default_query_job_config=None`).
  * Assemble `QueryJobConfig()` in one pass after client construction when any of the 33 `default_query_job_config_*` parameters is non-`None` (skipping unset `None` setters, qualifying `str` `default_dataset` via `DatasetReference.from_string(..., default_project=dataset_project_id or client.project)`, constructing sub-objects with `RangePartitioning` preserving zero-valued `PartitionRange` fields and `range_=None` when only `field` is given, and copying mutable containers). No rollback wrapper is needed because `bigquery.Client.__init__` opens no transport and `google.cloud.client.Client.close()` is a no-op when `_http_internal` is `None`.
  * Update `connect()` and `Connection` docstrings for all 49 parameters grouped by config class, labeling Preview/Beta parameters and documenting mutual-exclusion rules, `client_options_api_key` `project`/`quota_project_id` requirements, `client_info` exemption, and `JOB_CREATION_OPTIONAL` `Cursor.query_job` behavior.

##### 3. [`../../../google-cloud-bigquery/google/cloud/bigquery/job/query.py`](../../../google-cloud-bigquery/google/cloud/bigquery/job/query.py) (Modify)

* **Type / Scope:** Upstream `ScriptOptions` type annotation fix.
* **Proposed Changes:**
  * In `ScriptOptions.__init__` (`Optional[KeyResultStatementKind]`) and both the getter and setter of `ScriptOptions.key_result_statement` (`Union[KeyResultStatementKind, None]`): widen all three annotations to `Optional[Union[str, KeyResultStatementKind]]` so `mypy` accepts `Optional[str]` from `dbapi/connection.py` without casts or property getter/setter mismatches.

##### 4. [`../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py`](../../../google-cloud-bigquery/tests/unit/test_dbapi_connection.py) (Modify)

* **Type / Scope:** Upstream unit test suite (100% branch coverage under `packages/google-cloud-bigquery/.coveragerc`, which enforces branch coverage on `tests/unit` itself).
* **Proposed Changes:**
  * Cover all 46 keyword-only parameters, `ClientOptions` assembly, and single-pass post-init `QueryJobConfig` assembly (including `ConnectionProperty`, `EncryptionConfiguration`, `TimePartitioning` default `type=DAY`, partial `RangePartitioning` with `field`-only `range_=None` and zero-valued `range_start=0`/`range_end=0`/`range_interval=0`, `ScriptOptions`, skipping `None` setters such as `maximum_bytes_billed`, and `Mapping`/mutable container copying).
  * Cover `TypeError`/`ValueError` fail-fast validation: `Sequence[str]` rejections (`str`/`bytes`/`bytearray`/`memoryview`, non-`Sequence`, mixed `["", 123]`), `Mapping` rejections, `time_partitioning_*` + `range_partitioning_*` `ValueError`, `credentials_path` non-`str` / empty / whitespace and `credentials_info={}` `is not None` dispatch, `client_options_api_key` non-`str` / empty / whitespace (redacted) / paired with `client_options_quota_project_id` / missing `project` and unset `GOOGLE_CLOUD_PROJECT` & `GCLOUD_PROJECT` (plus passing with `GOOGLE_CLOUD_PROJECT` or `GCLOUD_PROJECT`), and `client_options_scopes` empty / invalid RFC 6749 §3.3 tokens (`[""]`, whitespace, `,`, `"`, `\`, trailing `\n`, non-ASCII, redacted error text) + deduplication.
  * Cover lazy `credentials_path` and `credentials_info` loading via `Client.from_service_account_json()` / `from_service_account_info()` (omitting `project` when `None` so `sa_json["project_id"] > GOOGLE_CLOUD_PROJECT`, while `credentials=` preserves `GOOGLE_CLOUD_PROJECT > credentials.project_id`) and `ValueError` on mutually exclusive credential combinations (including `client_options_api_key`).
  * Cover `default_query_job_config_default_dataset` resolution (unqualified `"my_dataset"` using `dataset_project_id or client.project`, qualified `"proj.my_dataset"`, domain-scoped `"example.com:proj.my_dataset"`, and empty/whitespace `ValueError`), defensive `client_info` shallow copy and exemption with `client`, `client` mutual-exclusion precedence over mistyped kwargs, and `TypeError` on unknown kwargs.
  * Add a drift-guard test introspecting `ClientOptions.__init__`, `QueryJobConfig` properties, and sub-struct `__init__` signatures using subset checks (`actual - mapped <= excluded`, so `google-api-core==2.28.0` without `tracer_provider` passes `unit-3.11`) against explicit exclusion sets: `ClientOptions` (`{"credentials_file", "client_encrypted_cert_source", "api_audience", "tracer_provider"}`), `QueryJobConfig` (`{"allow_large_results", "flatten_results", "maximum_billing_tier", "use_legacy_sql", "udf_resources", "query_parameters"}`), `TimePartitioning` (`{"require_partition_filter"}`), and `RangePartitioning`/`PartitionRange` (`{"_properties"}`).

#### Companion Design Document Reconciliation (`Order 2`, Completed Ahead of `Order 5`)

##### 5. [`./configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), [`./live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), & [`./README.md`](./README.md) (Completed)

* **Type / Scope:** Companion contributor design document alignment.
* **Completed Changes:**
  * Reconciled `configurable-oauth-scopes.md` to `OAuth Scopes Phase 0` (`google-api-core>=2.46.2,<3.0.0`), `?client_options_scopes=` / `connect_args={"client_options_scopes": (...)}`, upstream RFC 6749 §3.3 validation in `dbapi.connect()`, and post-`super().connect()` `DefaultScopesFutureWarning`.
  * Reconciled `live-client-reflection-and-config-coercion.md` to keep the `1.x` reflection URL override gated on `self._user_supplied_client` through `1.x` (deleted in `Stage 2`).
  * Synchronized `docs/designs/README.md` with ownership boundaries and dependency order across all eight design documents.

#### Migration `Stage 1a` PR (`1.20.0`, `Order 3`) — Lazy Flat `cparams` (Flat `ParsedURL`, `google-cloud-bigquery>=3.48.0`, `_LegacyInitConfig`, Temporary Legacy `Credentials` Cache, & `sqlalchemy_bigquery.exceptions`)

*(Explicit prerequisites: [`parsed-url-refactor.md`](./parsed-url-refactor.md) (`Order 0a`), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md) (`Order 0b`), [`documentation-and-doctests.md`](./documentation-and-doctests.md) (`Order 0c`), `OAuth Scopes Phase 0` (`google-api-core>=2.46.2`), and upstream `google-cloud-bigquery 3.48.0` (`Orders 0d, 0f, & 1`).)*

##### 6. [`../../setup.py`](../../setup.py) & [`../../testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) (Modify)

* **Type / Scope:** Packaging and lower-bound dependency pins.
* **Proposed Changes:**
  * In `setup.py`: bump `google-cloud-bigquery>=3.48.0,<4.0.0` (or the actual PyPI release containing `Order 1`) and `packaging>=24.2.0` (`setup.py` already declares `google-auth>=2.55.2,<3.0.0`, and prerequisite `OAuth Scopes Phase 0` sets `google-api-core>=2.46.2,<3.0.0`).
  * In `testing/constraints-3.11.txt`: pin `google-cloud-bigquery==3.48.0`, `google-cloud-core==2.4.2`, and `packaging==24.2` alongside `OAuth Scopes Phase 0`'s `google-api-core==2.46.2` pins.

##### 7. [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Internal side-effect-free URL parser (building on [`parsed-url-refactor.md`](./parsed-url-refactor.md)).
* **Proposed Changes:**
  * Extend the keyword-only frozen `ParsedURL` dataclass per [Contract §2](#2-flat-parameter-parsedurl-evolution-_credentialshidingurl-and-zero-io-create_connect_argsurl-stage-1a): replace `job_config` with flat top-level scalar fields (`billing_project_id`, `default_job_creation_mode`, `prefer_bqstorage_client`, `client_options_api_key: Optional[str] = field(default=None, repr=False)`), `user_supplied_client_present: bool = False`, `client_options_params: Mapping[str, Any] = MappingProxyType({})` (4 remaining URL-supported `client_options_*` keys), `job_config_params: Mapping[str, Any] = MappingProxyType({})` (31 URL-supported `default_query_job_config_*` keys), and `legacy_unprefixed_keys: tuple[str, ...] = ()`. Explicitly wrap non-empty `client_options_params` and `job_config_params` dicts in `MappingProxyType(...)` before constructing `ParsedURL`.
  * Parse top-level scalar keys (`?billing_project_id=`, `?default_job_creation_mode=` validated against `JobCreationMode` `frozenset`, `?prefer_bqstorage_client=` via `parse_boolean()`, `?client_options_api_key=` rejecting empty/whitespace with redacted `ValueError`, and deprecated `1.x` `?user_supplied_client=` retaining `.lower() == "true"` after `tuple`/`""` rejection).
  * Parse the remaining 4 `?client_options_<field>=` keys (including `?client_options_scopes=` with ASCII-space trimming, empty-segment rejection, RFC 6749 §3.3 regex validation, and order-preserving deduplication) and all 31 `?default_query_job_config_<field>=` keys (6 `job_config_params` enum `frozenset`s on `CreateDisposition`, `QueryPriority`, `WriteDisposition`, `SchemaUpdateOption`, `TimePartitioningType`, and `KeyResultStatementKind`; integers; non-empty strings; `TableReference.from_string()` for `destination` with sanitized `ValueError`; comma-separated lists stripping ASCII spaces and rejecting empty segments; `k:v` `labels` stripping ASCII spaces and rejecting empty keys/segments).
  * Retain the 11 legacy unprefixed URL `QueryJobConfig` keys in `1.x` delegating to the exact same prefixed parsers (recording sorted names in `legacy_unprefixed_keys` and raising `ValueError` when paired with their prefixed equivalent).
  * Enforce all [Contract §2](#2-flat-parameter-parsedurl-evolution-_credentialshidingurl-and-zero-io-create_connect_argsurl-stage-1a) rejection rules: uniform `tuple` `ValueError` across **all** parsed URL query keys, preserved empty-string `ValueError`, eager single-URL mutual exclusion (`?client_options_api_key=` + `?credentials_path=`/`?credentials_base64=`, and `time_partitioning_*` + `range_partitioning_*`), excluded/path-slot/unflattened/Python-only `ValueError`, and `1.x` `NotImplementedError` for the 4 legacy unprefixed keys (`table_definitions`, `query_parameters`, `time_partitioning`, `udf_resources`). Ensure every `parse_url()` `ValueError` omits raw query values and `url`. Remove now-unused imports (`QueryJobConfig`, `DatasetReference`, `EncryptionConfiguration`) and keep `parse_url()` free of I/O and warnings.

##### 8. [`../../sqlalchemy_bigquery/exceptions.py`](../../sqlalchemy_bigquery/exceptions.py) (Create), [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify), & [`../reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Public filterable warning module, root exports, and Sphinx reference.
* **Proposed Changes:**
  * Create `sqlalchemy_bigquery/exceptions.py` exporting (`__all__`) `UserSuppliedClientFutureWarning`, `DialectKeywordArgumentFutureWarning`, `LegacyQueryParameterFutureWarning`, and `ClientOptionConflictFutureWarning` (all subclassing `FutureWarning`), with docstrings describing `1.x` emission and `2.x` inert retention.
  * Expose `exceptions` in `sqlalchemy_bigquery/__init__.py` (`__all__`) and add an `Exceptions` section to `docs/reference.rst` with `.. automodule:: sqlalchemy_bigquery.exceptions` and explicit `:members:` (required after `Order 0c` removes `"members": True` from `docs/conf.py`).

##### 9. [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** Internal helper functions (building on `OAuth Scopes Phase 0`, which already replaced `_normalize_client_options()` with `google.api_core.client_options.normalize_client_options()`).
* **Proposed Changes:**
  * Add `def _find_caller_stacklevel() -> int:` walking frames from the caller (`try ... finally: del frame`), skipping modules matching `mod == pkg or mod.startswith(f"{pkg}.")` for `sqlalchemy_bigquery`, `sqlalchemy` (excluding `sqlalchemy.testing`), and `alembic`, with `# pragma: NO COVER` fallbacks returning `1` if `inspect.currentframe()` is `None` or the stack exhausts without an external frame.
  * Add `def _decode_credentials_base64(credentials_base64: str | bytes) -> dict[str, Any]:` rejecting non-`str`/`bytes` with `TypeError`, performing in-memory tolerant `base64.b64decode()` (accepting embedded newlines from standard `base64` CLI output) and JSON decoding, validating `isinstance(decoded, dict) and bool(decoded)` (rejecting non-`dict` JSON and empty `{}` / `"e30="`), and raising a sanitized `ValueError(...) from None` without echoing payload bytes or chaining tracebacks.
  * Retain `SCOPES` (used by `1.x` `BigQueryDialect.connect()`) and `create_bigquery_client()` (untouched in `Stage 1a` for `1.x` compatibility and `tests/system/test_helpers.py`) until `Stage 2` removal.

##### 10. [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Dialect engine and connection lifecycle.
* **Proposed Changes:**
  * Update `_CredentialsHidingURL` and `BigQueryDialect.engine_created()` to mask both `credentials_base64` and `client_options_api_key` in `render_as_string(hide_password=True)` and `repr(engine)`.
  * In `BigQueryDialect.__init__()`: store non-deprecated `_init_arraysize` and `_init_list_tables_page_size`; isolate the 6 deprecated client/auth kwargs into a frozen `_LegacyInitConfig` dataclass (marking `credentials_base64`, `credentials_info`, and `client_options` with `repr=False`, rejecting non-`Mapping` non-`None` `credentials_info` eagerly with `TypeError`, and copying `Mapping` inputs via `dict(credentials_info)`); initialize `self._legacy_creds_lock = threading.Lock()`, `self._legacy_cached_creds = None`, `self._legacy_creds_pid = None`, and `self._legacy_cred_cache_spec = None` for `Stage 1a`'s temporary legacy `Credentials` cache; and initialize dialect attributes (`self.arraysize`, `self.list_tables_page_size`, `self.project_id = None`, `self.dataset_id = None`, `self._user_supplied_client = False`, plus `1.x` legacy attributes). Delete private `_should_use_credentials_from_url()` (superseded by `_LegacyInitConfig` credential-tier logic).
  * Rewrite `create_connect_args(url)` to perform zero BigQuery API, GCP auth, or filesystem I/O per [Contract §2](#2-flat-parameter-parsedurl-evolution-_credentialshidingurl-and-zero-io-create_connect_argsurl-stage-1a):
    * Handle `?user_supplied_client=true` early return (committing `self.project_id`, `self.dataset_id`, `self.arraysize`, `self.list_tables_page_size`, `self._user_supplied_client = True`, resetting all `1.x` legacy dialect attributes from `_legacy_init`, emitting applicable warnings, and returning `([], {"client_info": google_client_info(), ...})` including `"prefer_bqstorage_client"` when non-`None`).
    * Unpack and validate `_LegacyInitConfig.client_options` via `client_options_lib.normalize_client_options()` (rejecting non-`None` excluded fields, validating and deduplicating `normalized.scopes` via `tuple(dict.fromkeys(...))`, and verifying `isinstance(normalized.api_key, str)` before `.strip()`).
    * Enforce the `dataset_project_id` conflict check, `1.x` legacy-vs-URL precedence, and lazy `_decode_credentials_base64()` when `credentials_base64` wins.
    * Commit reset/updated dialect attributes using [Contract §2](#2-flat-parameter-parsedurl-evolution-_credentialshidingurl-and-zero-io-create_connect_argsurl-stage-1a)'s exact reset formulas (clearing `_legacy_cached_creds` if `create_connect_args()` is called again with a different legacy credential spec), emit eager `1.x` warnings (formatting `ClientOptionConflictFutureWarning` with both typed keys and canonical replacements, excluding `client_options={"api_key": ...}` vs. URL credentials), and return a fresh flat `cparams` `dict` (including `client_options_api_key` when set, sequences as `tuple`s, and fresh `dict` copies for `labels` and `credentials_info`).
  * Keep the `1.x` reflection URL override from `Order 0b` gated on `self._user_supplied_client` through `1.x` (deleted in `Stage 2`).
  * Replace `BigQueryDialect.connect()` with the three-shim temporary `1.x` compatibility override in [Contract §3](#3-temporary-1x-bigquerydialectconnect-override--stage-1c-cache-removal--deleted-in-200) (`has_client` across positional `cargs[0]` and `cparams.get("client")`; Shim 1 `?user_supplied_client=true` check; Shim 2 fork-safe temporary lazy `Credentials` cache for unmodified `_LegacyInitConfig` credentials with hostless `project_id` preservation and `quota_project_id` handling; Shim 3 silent `_helpers.SCOPES` fallback under `Scoped` / `requires_scopes`).
  * Retain `create_job_config()` for `1.x` subclass compatibility with direct unit test coverage across all branches through `1.x` (deleted in `Stage 2`).

##### 11. Documentation & Doctest Updates: `docs/connection.rst`, `docs/bqstorage.rst`, [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`../../sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py), [`../../sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), & `tests/unit/test_doctests.py` (Modify)

* **Type / Scope:** End-user connection, Storage Read API, and migration guides plus zero-I/O compilation docstrings (building on prerequisite `Order 0c`, [`documentation-and-doctests.md`](./documentation-and-doctests.md)).
* **Proposed Changes:**
  * In `docs/connection.rst`:
    * Document flat `connect_args` and 1:1 URL query keys (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, `?client_options_*=`, `?default_query_job_config_*=`, `k:v` `labels`, comma-separated lists) plus dialect kwargs (`arraysize`, `list_tables_page_size`).
    * Replace the deprecated `?user_supplied_client=True` and `bigquery://some-project/some-dataset` example with bare `"bigquery://"` and `connect_args={"client": custom_bq_client}`, and document the `1.20.0` `ValueError` for combining `connect_args={"client": ...}` with URL host/dataset/options without `?user_supplied_client=true`.
    * Document `billing_project_id=` migration examples (URL `?billing_project_id=` or `connect_args={"project": ..., "default_query_job_config_connection_properties_dataset_project_id": ...}`), noting that `connect_args={"project": ...}` replaces `url.host`.
    * Document `client_options_api_key` (Google Cloud Express mode), its fail-fast `project` / `GOOGLE_CLOUD_PROJECT` / `GCLOUD_PROJECT` requirement and `client_options_quota_project_id` incompatibility, its masking alongside `credentials_base64` in `repr(engine)` and `render_as_string(hide_password=True)`, SQLAlchemy's `make_url(keep_blank_values=False)` blank-value stripping, and preferring `connect_args` over URL secrets.
    * Document pooling and `os.fork()` trade-offs: default `QueuePool(pool_size=5, max_overflow=10)` up-to-15 client ceiling and overflow-slot thrashing (`pool_size` / `max_overflow=0` tuning), `QueuePool`/`StaticPool` recommendation for URL-only callers, `NullPool` token overhead, `Stage 1a`–`1c`'s temporary legacy `_LegacyInitConfig` `Credentials` cache bridge, lazy `BigQueryReadClient` creation, `prefer_bqstorage_client=False`, pre-scoped `connect_args={"credentials": shared_creds}` (showing `scopes=(...,)` and setting `quota_project_id` directly on `shared_creds`, noting that pre-scoped credentials ignore `client_options_scopes` and follow `GOOGLE_CLOUD_PROJECT > creds.project_id` on hostless URLs), `DialectEvents.do_connect` copying mutable values before modifying them, and pre- vs. post-connect `os.fork()`.
    * Document `1.x` deprecation warnings with `warnings.filterwarnings(..., category=...)` examples, `2.x` inert retention / `3.0.0` removal, and minimum version pins (`sqlalchemy-bigquery >= 1.20.0`, `google-cloud-bigquery >= 3.48.0`).
  * In `docs/bqstorage.rst`: update `BigQueryReadClient` lifecycle wording from connection-time creation and per-connection `UserWarning` fallback to `google-cloud-bigquery >= 3.48.0`'s lazy fetch-time creation (`Cursor._try_fetch()`) on multi-page destination-table reads.
  * In `sqlalchemy_bigquery/base.py` (`BigQueryDialect.__doc__`, `safe_cast.__doc__`), `sqlalchemy_bigquery/_struct.py` (`STRUCT.__doc__`), `sqlalchemy_bigquery/geography.py` (`GEOGRAPHY.__doc__`), and `tests/unit/test_doctests.py`: update `BigQueryDialect.__doc__` so offline SQL compilation points to zero-I/O `create_engine("bigquery://...")` (as well as `BigQueryDialect()`), upgrade compilation doctests to `stmt.compile(create_engine("bigquery://..."))`, and monkeypatch `google.auth.default` to raise `DefaultCredentialsError` inside compilation doctest tests to prove zero-I/O deterministically regardless of ambient gcloud or GCE credentials.

##### 12. [`../../tests/unit/conftest.py`](../../tests/unit/conftest.py) & [`../../tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Unit test fake DB-API (`fauxdbi.py`, backed by a shared in-memory `sqlite3` connection) and pytest fixtures.
* **Proposed Changes:**
  * In `fauxdbi.py`:
    * Update `Connection.__init__()` to retain its leading `(self, connection, test_data)` positional arguments (prepended by `tests/unit/conftest.py::faux_conn`'s `factory`) followed by `(client=None, bqstorage_client=None, prefer_bqstorage_client=True, *, <46 keyword-only params>)`.
    * Mirror `dbapi.Connection.__init__()`:
      * Set `self._owns_client = (client is None)`, construct `FauxClient` internally when `client is None`, and set `self._client.connection = self` for both owned and caller-supplied `FauxClient` instances.
      * Ignore `client_info` when `client` is passed; mirror all fail-fast `TypeError`/`ValueError` checks (`client` with kwargs, multiple credential parameters including `client_options_api_key`, `credentials_path` type/empty, `client_options_api_key` type/empty/`quota_project_id`/missing `project`, `client_options_scopes` empty/invalid, `Mapping`/`Sequence[str]`, and `time_partitioning_*` vs. `range_partitioning_*`).
      * Assemble `ClientOptions(...)` from the 6 `client_options_*` kwargs (forwarding it to `FauxClient`), build `QueryJobConfig` from flat `default_query_job_config_*` kwargs (qualifying `default_dataset` against `dataset_project_id or FauxClient.project`), and forward `credentials_path` and `credentials_info` to `FauxClient` without invoking `service_account.Credentials.from_service_account_file/info`.
    * Add `fauxdbi.Connection.close()` calling `self._client.close()` only when `self._owns_client` is `True` (without closing the shared in-memory `sqlite3` `self.connection`).
    * Update `FauxClient.__init__()` to accept and store `project`, `location`, `credentials`, `credentials_path`, `credentials_info`, `client_info`, `client_options`, `default_query_job_config`, and `default_job_creation_mode` (resolving `self.project` as `project or (credentials_info.get("project_id") if isinstance(credentials_info, Mapping) else None) or getattr(credentials, "project_id", None) or "authproj"`, keeping `project_id` backward-compatible for direct test callers); fix `FauxClient.list_datasets(self, project=None)` to fall back to `self.project`; and add `FauxClient.close()` tracking closed state without closing the shared `sqlite3` connection.
  * In `tests/unit/conftest.py`: in `faux_conn`, remove the unused `_helpers.create_bigquery_client` patch and replace `mock.patch("google.auth.default", return_value=("authdb", "authproj"))` with `mock.patch("google.auth.default", side_effect=google.auth.exceptions.DefaultCredentialsError("ambient ADC disabled in unit tests"))` so accidental ambient ADC calls fail immediately.

##### 13. Unit Test Suites & Baseline Update: [`../../tests/unit/test_exceptions.py`](../../tests/unit/test_exceptions.py) (Create), [`../../tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`../../tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), [`../../tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`../../tests/unit/test_view.py`](../../tests/unit/test_view.py), [`../../tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py), & [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Unit tests targeting 100% branch coverage across SQLAlchemy 1.4.41 and 2.x, plus baseline document update.
* **Proposed Changes:**
  * `test_exceptions.py`: test warning hierarchy, `__all__` exports, and `_find_caller_stacklevel()` frame attribution (including package-boundary matching).
  * `test_parse_url.py`: extend the `ParsedURL` test suite (migrated from 9-tuple assertions by [`parsed-url-refactor.md`](./parsed-url-refactor.md)):
    * Cover flat `job_config_params` / `client_options_params` (`MappingProxyType` immutability), `client_options_api_key` exclusion from `repr(parsed)`, `user_supplied_client_present`, top-level scalar keys (`billing_project_id`, `default_job_creation_mode`, `prefer_bqstorage_client`), and prefixed keys (4 `client_options_*` + `client_options_api_key`, 31 `default_query_job_config_*`, asserting `TableReference` for `destination` and `tuple` for list keys).
    * Cover `?client_options_scopes=` RFC 6749 §3.3 validation, ASCII-space trimming, and deduplication; `?client_options_api_key=` empty/whitespace rejection; `frozenset` enum rejection of dunder strings (e.g., `__doc__`); whitespace/empty-key rules on `clustering_fields`, `schema_update_options`, and `labels`; legacy unprefixed parser parity; and sanitized `ValueError` messages omitting raw query values (including `TableReference.from_string()` errors).
    * Cover uniform repeated-key (`tuple`) `ValueError` across **all** parsed keys (including legacy `location`, `arraysize`, `list_tables_page_size`, `credentials_path`, `credentials_base64`, `user_supplied_client`, and the 11 legacy unprefixed keys), preserved empty-string `ValueError`, eager single-URL mutual-exclusion `ValueError` (`?client_options_api_key=` + `?credentials_path=`/`?credentials_base64=`, and `time_partitioning_*` + `range_partitioning_*`), excluded/path-slot/unflattened/Python-only rejections, legacy-vs-prefixed dual-key `ValueError`, `NotImplementedError` for the 4 legacy unprefixed keys in `1.x`, and `legacy_unprefixed_keys` recording.
  * `test_engine.py`:
    * Replace non-JSON base64 fixtures (`FAKE_CREDENTIALS_BASE64 = "c2VjcmV0LWtleQ"`, `"dXJsLWtleQ=="`, `"a3dhcmcta2V5"`) with valid base64-encoded JSON fixtures, and replace `create_bigquery_client.assert_called_once()` assertions with lazy `dbapi.connect()` / `connect_args` checks.
    * Cover `_CredentialsHidingURL` redaction of `client_options_api_key` across SQLAlchemy 1.4 and 2.x, `_LegacyInitConfig` `repr()` secret redaction (`credentials_base64`, `credentials_info`, `client_options`), zero-file-I/O `create_engine()` with missing `?credentials_path=`, per-field `.union(connect_args)` composition, fresh-copy mutability checks (`labels`, `credentials_info`), and `DialectEvents.do_connect` visibility.
    * Cover bare `"bigquery://"` with `connect_args={"client": ...}`, `?user_supplied_client=true` early return (including preserving `?prefer_bqstorage_client=false` and resetting legacy dialect attributes) with `UserSuppliedClientFutureWarning`, `?user_supplied_client=false` warning, conflicting `connect_args={"client": ...}` without `?user_supplied_client=true` raising `ValueError`, non-`Mapping` legacy `credentials_info` `TypeError` and `MappingProxyType` `credentials_info` copy, non-`None` excluded legacy `client_options` rejection, legacy `client_options.api_key` non-`str` (`TypeError`) and empty/whitespace (`ValueError`), full eager legacy `client_options.scopes` validation/deduplication, `dataset_project_id` conflict/non-conflict, and falsy legacy credentials falling back to URL credentials or ADC.
    * Cover eager URL-vs-`__init__` overlap `ClientOptionConflictFutureWarning` (asserting both typed keys and canonical replacements, cross-key credentials, equal values, and exclusion of `client_options={"api_key": ...}` vs. URL credentials), `DialectKeywordArgumentFutureWarning`, `LegacyQueryParameterFutureWarning`, and repeated `create_connect_args()` dialect-attribute resets (asserting exact formulas for `billing_project_id`, `location`, and winning `credentials_*`).
    * Cover all 5 `BigQueryDialect.connect()` `_helpers.SCOPES` gate branches (`client_options_scopes` already set, `client_options_api_key` set, `creds is None`, `Scoped` with `requires_scopes=True` vs. `False`, and non-`Scoped` credentials such as `AnonymousCredentials` / `api_key.Credentials` / `gdch_credentials`), plus all temporary lazy `_LegacyInitConfig` `Credentials` cache branches (hit/miss, lock/PID invalidation after mocked `os.getpid()` change, `connect_args`/`do_connect` override bypass for `credentials`/`credentials_path`/`credentials_info`/`client_options_scopes`/`client_options_quota_project_id`/`client_options_api_key`, hostless `project_id` preservation, and `quota_project_id` application).
  * `test_universe_domain.py`, `test_sqlalchemy_bigquery.py`, `test_view.py`, and `test_helpers.py`:
    * Update the three `?user_supplied_client=true` tests (`test_setting_user_supplied_client_skips_creating_client`—replacing its `MagicMock` URL—and `test_setting_user_supplied_client_with_dataset_skips_ambient_adc` in `test_sqlalchemy_bigquery.py`, plus `test_create_engine_user_supplied_client_skips_create_bigquery_client` in `test_universe_domain.py`) to expect `([], {"client_info": ...})` and `UserSuppliedClientFutureWarning`.
    * Update the six existing eager `create_connect_args()` / `create_engine()` tests for zero-I/O flat `cparams`: `test_create_connect_args_uses_explicit_credentials_project_for_default_dataset`, `test_create_connect_args_uses_billing_project_for_unqualified_dataset`, and `test_create_connect_args_sets_dataset_project_for_remote_dataset` in `test_sqlalchemy_bigquery.py`, plus `test_dialect_forwards_client_options_to_create_bigquery_client`, `test_dialect_default_client_options_none`, and `test_create_engine_accepts_and_forwards_client_options` in `test_universe_domain.py`.
    * Add direct unit tests in `test_sqlalchemy_bigquery.py` covering all remaining branches of retained `create_job_config()` (`dataset_id is None and project_id == billing_project_id`, truthy `provided_config`, `project_id != billing_project_id` with/without `dataset_id`, truthy `project_id` with `dataset_id`) so `nox -s cover` stays at 100% branch coverage.
    * Update `test_sqlalchemy_bigquery.py` (asserting positional `cargs[0]` passes `has_client` on `BigQueryDialect.connect(mock_connection)` and keeping `self._user_supplied_client` reflection override tests), `test_view.py` (lazy `dbapi.connect()` / `faux_conn` client setup), and `test_helpers.py` (`_decode_credentials_base64()` for `str`, `bytes`, non-`str`/`bytes`, invalid base64/JSON, non-`dict`, and empty `{}` / `"e30="`, leaving `create_bigquery_client()` and its existing unit test fixtures untouched in `Stage 1a` for removal in `Stage 2`).
  * Update [Current Lifecycle Architecture (Baseline Reference)](#current-lifecycle-architecture-baseline-reference) and [Appendix: Tracked Source Files & Maintenance](#appendix-tracked-source-files--maintenance) in [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

#### Migration `Stage 1b` PR (`1.20.x`, `Order 4`) — `UnknownQueryParameterFutureWarning`

##### 14. [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py), [`../../sqlalchemy_bigquery/exceptions.py`](../../sqlalchemy_bigquery/exceptions.py), [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`../../tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), [`../../tests/unit/test_exceptions.py`](../../tests/unit/test_exceptions.py), [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py), & [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Unknown URL query parameter warning, shared sanitizer helper, unit tests, and baseline document update.
* **Proposed Changes:**
  * Add `unknown_query_keys: tuple[str, ...] = ()` to `ParsedURL` (populated from unrecognized keys remaining in `url.query` sorted lexicographically) and add `_format_unknown_query_keys(keys: Iterable[str]) -> str` in `parse_url.py` (reused directly by `Stage 2` so no dead copy exists in `base.py`): sort keys, take at most `10` keys, sanitize each via `s = ascii(key)[1:-1]` truncated to `s[:64] + "..."` when `len(s) > 64`, join bare with `", ".join(...)`, and append `" (+N more)"` when more than `10` keys exist (never echoing `url` or values).
  * Add `UnknownQueryParameterFutureWarning(FutureWarning)` to `exceptions.py` and export `"UnknownQueryParameterFutureWarning"` in `exceptions.__all__`; emit it in `create_connect_args()` after validation succeeds whenever `parsed.unknown_query_keys` is non-empty.
  * Add unit tests in `test_parse_url.py`, `test_exceptions.py`, and `test_engine.py` verifying `unknown_query_keys`, redaction, truncation bounds, and category filtering, and update [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

#### Migration `Stage 1c` PR (`1.21.0`, `Order 7`, after `Order 6` Apache Superset Upgrade PR) — Remove Temporary Legacy `Credentials` Cache

##### 15. [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), `docs/connection.rst`, [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py), & [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** `1.x` minor-release removal of `Stage 1a`'s temporary lazy `Credentials` cache once Apache Superset migrates (`Order 6`).
* **Proposed Changes:**
  * In `base.py`: delete Shim 2 from `BigQueryDialect.connect()` along with `_legacy_creds_lock`, `_legacy_cached_creds`, `_legacy_creds_pid`, `_legacy_cred_cache_spec`, and unused `os` / `threading` / `service_account` imports, so deprecated `_LegacyInitConfig` credentials create per-connection clients through `dbapi.connect()` without waiting for `2.0.0`.
  * In `docs/connection.rst` and [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md): remove documentation of the temporary cache and update the baseline section.
  * In `tests/unit/test_engine.py`: replace temporary cache tests with assertions that legacy `_LegacyInitConfig` credentials pass through to `dbapi.connect()` per checkout at 100% branch coverage.

#### Migration `Stage 2` PR (`2.0.0`, `Order 8`) — Remove `BigQueryDialect.connect()`, Legacy Parameters, & Dead `1.x` Code

##### 16. [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** `2.0.0` URL parsing cleanup and breaking removals.
* **Proposed Changes:**
  * Remove `user_supplied_client`, `user_supplied_client_present`, `legacy_unprefixed_keys`, and `unknown_query_keys` fields from `ParsedURL`.
  * Reject `user_supplied_client` with `ValueError` directing callers to pass `connect_args={"client": ...}` on bare `"bigquery://"`.
  * Reject simultaneous `?credentials_path=` and `?credentials_base64=` in the same URL with `ValueError` (matching `dbapi.connect()`'s mutually exclusive credential parameters).
  * Remove the 11 legacy unprefixed URL `QueryJobConfig` keys; change the four legacy unprefixed `NotImplementedError` keys (`time_partitioning`, `query_parameters`, `udf_resources`, and `table_definitions`) to raise `ValueError`, directing callers to `default_query_job_config_time_partitioning_*` and `connect_args["default_query_job_config_table_definitions"]` where applicable.
  * Raise `ValueError` on any unrecognized URL query key using `_format_unknown_query_keys()` from `Stage 1b`.

##### 17. [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) & [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** Removal of `BigQueryDialect.connect()` override, legacy adapters, and dead `1.x` code.
* **Proposed Changes:**
  * In `base.py`:
    * Delete `BigQueryDialect.connect()` so `BigQueryDialect` inherits `DefaultDialect.connect()` (dropping `1.x` `_helpers.SCOPES` injection so `bigquery.Client.SCOPE` applies, and relying on `dbapi.connect()` for `client`-vs-kwarg `ValueError`).
    * Delete `_LegacyInitConfig` and remove the 6 deprecated client/auth kwargs (`location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`) from `BigQueryDialect.__init__()` *(fallback: if `2.0.0` releases before downstream integrators migrate, retain `_LegacyInitConfig`, its imports, and active `DialectKeywordArgumentFutureWarning` / `ClientOptionConflictFutureWarning` through `2.x`)*.
    * Remove `url_project_override` and `url_dataset_override` parameters and branch from `_resolve_client_project_and_dataset()` (retaining `DatasetReference` for `_get_table_or_view_names()`), so reflection reads exclusively from live `connection.connection._client`.
    * Delete dead `1.x` code (`create_job_config()`, `_user_supplied_client`, `self.project_id`, `self.dataset_id`, legacy credential/`client_options` attributes) and all now-unused imports (`QueryJobConfig`, `ConnectionProperty`, `from google import auth`, `google.auth.credentials`, `client_options_lib`, `warnings`, `.exceptions`, `_format_unknown_query_keys`, `dataclass` — retaining `client_options_lib`, `warnings`, `.exceptions`, and `dataclass` only under the `_LegacyInitConfig` `2.x` fallback) to maintain 100% branch coverage and `flake8` compliance.
  * In `_helpers.py`:
    * Update `google_client_info(...)`'s return annotation from `-> google.api_core.client_info.ClientInfo` to `-> client_info.ClientInfo` before deleting `import google.auth` (without `from __future__ import annotations`, `import google.auth` is the sole binding of `google` in `_helpers.py` and removing it otherwise causes `NameError` on import).
    * Delete dead `1.x` helpers (`create_bigquery_client()`, `SCOPES`, and `_find_caller_stacklevel()`—retaining `_find_caller_stacklevel()` and `import inspect` only if the `_LegacyInitConfig` `2.x` fallback keeps active warnings) and remove now-unused imports (`copy`, `inspect`, `Mapping`, `google.auth`, `client_options`, `bigquery`, `service_account`).
    * Retain `USER_AGENT_TEMPLATE`, `google_client_info()`, `_decode_credentials_base64()`, `substitute_re_method()`, and `substitute_string_re_method()`.

##### 18. Public Exceptions, Docs, & Test Suites: [`../../sqlalchemy_bigquery/exceptions.py`](../../sqlalchemy_bigquery/exceptions.py), [`../reference.rst`](../reference.rst), `docs/connection.rst`, [`../../README.rst`](../../README.rst), [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`./README.md`](./README.md), [`../../tests/system/test_sqlalchemy_bigquery.py`](../../tests/system/test_sqlalchemy_bigquery.py), [`../../tests/system/test_helpers.py`](../../tests/system/test_helpers.py), [`../../tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py), [`../../tests/unit/test_catalog_functions.py`](../../tests/unit/test_catalog_functions.py), & Unit Test Suites (Modify)

* **Type / Scope:** `2.0.0` inert warning retention, migration guide, compliance teardown update, and system/unit test suite updates.
* **Proposed Changes:**
  * `exceptions.py`: retain retired `1.x` warning classes as documented inert symbols through `2.x` (removed in `3.0.0`) so cross-version `warnings.filterwarnings` imports remain valid.
  * `docs/connection.rst` and `README.rst` (`docs/README.rst` is a `../README.rst` symlink after `Order 0c`): update usage examples to `2.0.0` behavior and add a `2.0.0` migration guide.
  * `docs/reference.rst`, `docs/designs/engine-and-connection-lifecycle.md`, and `docs/designs/README.md`: update API reference notes and design document status to `2.0.0`.
  * `tests/system/test_sqlalchemy_bigquery.py`: update `engine_with_location` from `location="asia-northeast1"` to `connect_args={"location": "asia-northeast1"}`.
  * `tests/system/test_helpers.py`: migrate the 7 `create_bigquery_client(...)` system tests (`test_create_bigquery_client_with_credentials_{path,info,base64}*` and `test_create_bigquery_client_with_user_agent`) to `create_engine(..., connect_args=...)` / `dbapi.connect(...)` alongside `test_engine_with_credentials_base64_in_url` so end-to-end credential and user-agent coverage passes after `_helpers.create_bigquery_client()` is deleted.
  * `tests/sqlalchemy_dialect_compliance/conftest.py`: update `pytest_sessionfinish()` from `if db is not None and hasattr(db.dialect, "dataset_id"):` to `if db is not None and db.url.database:` calling `drop_dataset(db.url.database)` so stale `self.project_id` / `self.dataset_id` attributes can be deleted from `BigQueryDialect`.
  * `tests/unit/test_catalog_functions.py`: remove the dead `faux_conn.dialect.dataset_id = None` line from `test_has_table_without_default_dataset_raises_locally` (already using live `client.default_query_job_config.default_dataset` after `Order 0b`).
  * Unit tests (`test_parse_url.py`, `test_engine.py`, `test_universe_domain.py`, `test_sqlalchemy_bigquery.py`, `test_view.py`, `test_helpers.py`, `test_exceptions.py`): remove tests for deleted `1.x` helpers (`create_bigquery_client()`, `create_job_config()`), assert `2.0.0` `ValueError`/`TypeError` behavior, and verify inert warning imports at 100% branch coverage.

### External Ecosystem Rollout Gate (Ahead of `Stage 1c` `1.21.0` and `Stage 2` `2.0.0`)

* **External Repository (`apache/superset` — `superset/db_engine_specs/bigquery.py` and BigQuery engine spec tests):** Submit a PR migrating `BigQueryEngineSpec` from deprecated `create_engine(..., credentials_info=...)` to pre-scoped `connect_args={"credentials": service_account.Credentials.from_service_account_info(..., scopes=("https://www.googleapis.com/auth/cloud-platform",))}` (passing `scopes=...` so `requires_scopes` is `False` and cached OAuth2 tokens survive across `NullPool` checkouts with zero pre-connect network I/O, plus flat `connect_args` for any other client/job options). Verify the PR against `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0` ahead of `Stage 1c` (`1.21.0`, removing the temporary legacy cache) and `Stage 2` (`2.0.0`, removing `credentials_info` from `__init__`).

### Explicitly Untouched Files

* Sibling package `google-cloud-core` — no source edits required (`Client.close()` already guards `self._http_internal is not None`).
* `packages/google-cloud-bigquery/google/cloud/bigquery/dbapi/_helpers.py` — untouched (`dbapi/connection.py` uses a local `_validate_str_sequence()` helper instead of modifying shared query-parameter `array_like()`).
* Runtime code in `sqlalchemy_bigquery/geography.py` and `sqlalchemy_bigquery/_struct.py` (only compilation docstrings change in `Stage 1a` Item 11), plus `sqlalchemy_bigquery/_types.py`, `sqlalchemy_bigquery/provision.py`, `sqlalchemy_bigquery/requirements.py`, and `docs/alembic.rst` — outside engine/connection lifecycle scope (owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) and [`documentation-and-doctests.md`](./documentation-and-doctests.md)).

### Verification Plan

**Prerequisites & session notes:**
* `protobuf_implementation='upb'` selects the default `upb` protobuf backend parametrized in `noxfile.py`.
* Remove `.coverage`, then run `unit-3.11` (pinned to SQLAlchemy `1.4.41` via `testing/constraints-3.11.txt`) and `unit-3.15` (latest SQLAlchemy `2.x`) so results accumulate into `.coverage` before `nox -s cover` verifies 100% branch coverage across SQLAlchemy version-guarded paths.
* Running `system` and `compliance` requires `GOOGLE_APPLICATION_CREDENTIALS` pointing to credentials with BigQuery dataset/table/job permissions in a test project.

#### Upstream PRs (`packages/google-cloud-bigquery/`, `Order 0f` and `Order 1`)

In `packages/google-cloud-bigquery/noxfile.py`, `unit` is parametrized over `test_type` (`["unit", "unit_noextras"]`, where `unit_noextras` runs `pytest` without optional `[bqstorage]` extras), so `nox -s unit-3.11 unit-3.15` executes both variants on both Python versions, and `nox -s cover` enforces 100% **branch** coverage (`--fail-under=100`, including `tests/unit` per `packages/google-cloud-bigquery/.coveragerc`):

```bash
rm -f .coverage .coverage.*
nox -s unit-3.11 unit-3.15
nox -s cover
nox -s mypy-3.11 mypy-3.15 lint docs
```

#### `sqlalchemy-bigquery` PRs (`packages/sqlalchemy-bigquery/`, `Stages 1a`–`1c` and `Stage 2`)

* **Unit Tests & 100% Branch Coverage (`.coveragerc`: `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting & Packaging:**
  ```bash
  nox -s lint lint_setup_py
  readlink docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
  Confirm `docs/README.rst` remains a `120000` symlink pointing to `../README.rst` (established by prerequisite `Order 0c`).
* **Sphinx (`-W`) & DocFX Builds (run sequentially because `noxfile.py` wipes `docs/_build` between sessions):**
  ```bash
  nox -s docs
  find docs/_build/html -iname '*design*'
  grep -n "UserSuppliedClientFutureWarning" docs/_build/html/reference.html
  grep -n "UnknownQueryParameterFutureWarning" docs/_build/html/reference.html  # Stage 1b+
  nox -s docfx
  ```
  Confirm `nox -s docs` passes under `-W` (warnings as errors), no design documents appear in built HTML, concrete warning classes (`UserSuppliedClientFutureWarning` in `Stage 1a+` and `UnknownQueryParameterFutureWarning` in `Stage 1b+`) render in `docs/_build/html/reference.html`, and `nox -s docfx` (generating Google Cloud Reference API Documentation / Cloud RAD YAML) exits `0` with `sqlalchemy_bigquery.exceptions` in `docfx_yaml/toc.yml`.
* **Prerelease Dependencies, System & Compliance Suites:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
* **Downstream Integrator Gate (before `Stage 1c` `1.21.0` and `Stage 2` `2.0.0` releases):**
  Verify Apache Superset's BigQuery test suite passes against `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0` with the upgraded `BigQueryEngineSpec` PR (using pre-scoped `connect_args={"credentials": ...}`) and zero `DialectKeywordArgumentFutureWarning` emissions.

---

## Appendix: Tracked Source Files & Maintenance

Run maintenance reviews on PRs modifying any file below, changing the `sqlalchemy` version range in [`setup.py`](../../setup.py), or upgrading SQLAlchemy minor/major versions. Only currently implemented modules and symbols belong in this table. Add new modules and symbols in the PRs that implement them: `ParsedURL` ([`parsed-url-refactor.md`](./parsed-url-refactor.md)); `BigQueryDialect._reflection_context`, `BigQueryDialect._resolve_client_project_and_dataset`, and `BigQueryDialect.engine_config_types` ([`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md)); and `sqlalchemy_bigquery/exceptions.py`, `_format_unknown_query_keys`, `_LegacyInitConfig`, `_find_caller_stacklevel`, and `_decode_credentials_base64` (`Stages 1a`–`1b`; remove temporary legacy `Credentials` cache attributes in `Stage 1c`). Sibling packages (`google-cloud-bigquery`, `google-cloud-core`) are excluded from this table to keep checks focused on modules in `sqlalchemy-bigquery`.

| File (relative to this document) | Tracked symbols (currently implemented) |
| :--- | :--- |
| [`../../setup.py`](../../setup.py) | `entry_points`, `install_requires`, `obsoletes` |
| [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) | `__all__`, optional `geography` import, `pybigquery` warning |
| [`../../sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | `BigQueryExecutionContext.create_cursor`, `_CredentialsHidingURL`, `BigQueryDialect.__init__`, `supports_statement_cache`, `dbapi`, `import_dbapi`, `create_job_config`, `do_execute`, `_should_use_credentials_from_url`, `create_connect_args`, `connect`, `engine_created`, `do_rollback`, `_get_table_or_view_names`, `_table_reference`, `_get_table`, `get_schema_names`, `get_table_names`, `get_view_names`, `dialect`, `SqlalchemyBigqueryImpl` |
| [`../../sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) | `parse_boolean`, `parse_url` |
| [`../../sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | `USER_AGENT_TEMPLATE`, `SCOPES`, `google_client_info`, `_normalize_client_options`, `create_bigquery_client` |
