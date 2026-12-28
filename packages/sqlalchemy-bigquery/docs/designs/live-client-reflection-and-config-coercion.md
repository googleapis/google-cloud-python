# Live-Client Reflection, Checkout Cleanup, and `.ini` Scalar Coercion

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the reflection bugfixes and `.ini` configuration coercion ahead of the lazy connection lifecycle migration.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)

---

## Overview

Today, [`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) has three self-contained defects in reflection and configuration parsing that affect `1.x` users immediately and would worsen once connection options flow through `connect_args`:

1. **Unclosed `Engine` reflection checkouts:** Four reflection entry points (`_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`) call `connection.connect()` when passed an `Engine` without closing the checked-out connection, leaking pooled connections until garbage collection.
2. **Reflection-vs-execution target mismatch:** Reflection reads URL-parsed `self.project_id` and `self.dataset_id` on `BigQueryDialect`, while query execution uses `connection.connection._client` unchanged. When a caller passes `connect_args={"client": my_client}` (or later overrides `project` or `default_dataset` via `connect_args`), reflection inspects the URL's project/dataset instead of `my_client`'s configured catalog project and default dataset.
3. **Uncoerced `.ini` integer options in `engine_from_config()`:** `BigQueryDialect` does not extend `DefaultDialect.engine_config_types`, so loading `sqlalchemy.arraysize = 1000` or `sqlalchemy.list_tables_page_size = 500` via `engine_from_config()` leaves both attributes as `str` instead of `int`.

This design specifies a single, self-contained, zero-breaking-change `1.19.x` PR in `sqlalchemy-bigquery` with **zero upstream dependency bumps, zero deprecations, zero new warnings, and no change to `create_engine()` eagerness or hostless `project_id` backfill**:

* Consolidate `Engine`-to-`Connection` handling into one `_engine_to_connection` context-manager/decorator helper so every reflection checkout closes reliably.
* Resolve reflection targets from live `connection.connection._client` via `_resolve_client_project_and_dataset()`, keeping `catalog_project` (`dataset_project_id or client.project`) strictly separate from `default_dataset` to match BigQuery SQL resolution, with a `1.x` fallback to URL `self.project_id` / `self.dataset_id` gated strictly on caller-supplied clients.
* Add `engine_config_types` coercion (`util.asint`) on `BigQueryDialect` for `arraysize` and `list_tables_page_size`.

> **Path coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** Order-independent with `_core/` relocation. If `_core/` relocation merges first, apply the `base.py` edits under `sqlalchemy_bigquery/_core/base.py`.

---

## The Problem

* **Pooled connection leaks on `Engine` reflection:** Calling `inspect(engine)` or passing an `Engine` directly to `has_table()`, `get_columns()`, `get_table_comment()`, `get_view_definition()`, `get_schema_names()`, `get_table_names()`, or `get_view_names()` calls `connection = connection.connect()` in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) without a `with` block or `close()`. Under `QueuePool` (especially with low `pool_size` / `max_overflow = 0`) or `NullPool`, leaked checkouts exhaust the pool or leave `BigQueryReadClient` channels open until GC. In addition, `get_table_names()` and `get_view_names()` duplicate `isinstance(connection, Engine)` checks before delegating to `_get_table_or_view_names()`.
* **Catalog divergence between reflection and query execution:** `get_schema_names()` calls `client.list_datasets(self.project_id)`, `_get_table_or_view_names()` reads `self.project_id` and `self.dataset_id`, and `_table_reference()` falls back to `self.dataset_id`. Passing `create_engine("bigquery://url-project/url_dataset?user_supplied_client=true", connect_args={"client": my_client})` reflects tables from `url-project.url_dataset` while queries execute against `my_client.default_query_job_config.default_dataset` and `my_client.project`. Similarly, when `my_client` sets a cross-project `default_dataset` without `dataset_project_id`, `catalog_project` must come from `dataset_project_id or client.project` (never `default_dataset.project`) to match BigQuery SQL's 2-part table lookup rules.
* **Broken `.ini` loading for scalar dialect kwargs:** `sqlalchemy.engine_from_config({"sqlalchemy.url": "bigquery://", "sqlalchemy.arraysize": "1000", "sqlalchemy.list_tables_page_size": "500"})` forwards strings unchanged because `BigQueryDialect` inherits `DefaultDialect.engine_config_types` without registering `arraysize` or `list_tables_page_size`.

---

## Goals

* Eliminate all unclosed `Engine` reflection checkouts using one shared `_engine_to_connection` helper applied to `_get_table()`, `get_schema_names()`, and `_get_table_or_view_names()`, removing duplicate `isinstance(connection, Engine)` checks from `get_table_names()` and `get_view_names()`.
* Drive reflection defaults (`catalog_project`, `default_dataset`) from live `connection.connection._client` via `_resolve_client_project_and_dataset()`, keeping `catalog_project` (`dataset_project_id or client.project`) strictly separate from `default_dataset` so reflection matches BigQuery SQL resolution.
* Preserve backward compatibility in `1.x` for caller-supplied clients that omit `dataset_project_id` / `default_dataset` while passing a legacy `bigquery://proj/ds?user_supplied_client=true` URL, gated strictly on caller-supplied clients (`self._user_supplied_client` here; updated to `not getattr(connection.connection, "_owns_client", True)` in Lifecycle Stage `1a` and removed in Stage `2`).
* Preserve 3-positional-argument compatibility on `_table_reference(provided_schema_name, provided_table_name, catalog_project, default_dataset=None)`.
* Register `arraysize` and `list_tables_page_size` with `sqlalchemy.util.asint` in `BigQueryDialect.engine_config_types`.
* Maintain 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

---

## Non-Goals

* Removing hostless `self.project_id` / `self.billing_project_id` backfill from `client.project` or removing `create_job_config()` — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` (lazy flat `cparams` cutover).
* Changing `create_connect_args()`, `connect()`, `parse_url()`, or upstream `google.cloud.bigquery.dbapi.connect()`.
* Adding JSON or dict coercers to `engine_config_types` for `client_options` or `credentials_info`.
* Removing the `1.x` caller-supplied-client reflection URL fallback — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `2` (`2.0.0`).

---

## Critical User Journeys (CUJs)

### CUJ 1: Reflecting Tables With an `Engine` Under Tight Pool Limits

* **Given:** A developer creates an engine with `pool_size=1, max_overflow=0` and repeatedly calls reflection helpers (`has_table()`, `get_columns()`, `get_table_comment()`, `get_view_definition()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`) passing `engine`.
* **When:** Reflection executes multiple times sequentially.
* **Then:** Every `Engine`-initiated checkout closes automatically before the reflection method returns, preventing pool exhaustion and leaked connections.

### CUJ 2: Reflecting Against a Caller-Supplied `bigquery.Client`

* **Given:** A caller creates an engine with `connect_args={"client": my_client}` where `my_client` configures `project`, `default_query_job_config.default_dataset`, or `ConnectionProperty(key="dataset_project_id", value=...)`.
* **When:** The caller runs `get_schema_names()`, `get_table_names()`, `get_view_names()`, or `Table("my_table", metadata, autoload_with=engine)`.
* **Then:** `get_schema_names()` and explicit 2-part references (`schema="other_ds"`) query `catalog_project` (`dataset_project_id or my_client.project`), while unqualified references (`schema=None`) use `my_client.default_query_job_config.default_dataset`, matching BigQuery SQL execution.

### CUJ 3: Configuring `arraysize` and `list_tables_page_size` in `.ini` Files

* **Given:** An Alembic or `configparser` user specifies `sqlalchemy.arraysize = 1000` and `sqlalchemy.list_tables_page_size = 500` in an `.ini` file loaded via `sqlalchemy.engine_from_config()`.
* **When:** `engine_from_config()` instantiates `BigQueryDialect`.
* **Then:** SQLAlchemy coerces both values via `BigQueryDialect.engine_config_types` (`util.asint`) into `int` (`1000` and `500`), preventing type mismatches on `cursor.arraysize` or `client.list_tables(..., page_size=...)`.

---

## Technical Plan (Architecture)

### 1. Shared `_engine_to_connection` Checkout Helper

Add a single helper decorator/context-manager `_engine_to_connection` (matching sibling [`sqlalchemy-spanner`](../../../sqlalchemy-spanner/google/cloud/sqlalchemy_spanner/sqlalchemy_spanner.py)'s `@engine_to_connection` pattern) in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py):

* When the `connection` argument is an `Engine`, enter `with connection.connect() as conn:` and pass `conn` to the wrapped reflection method so the checkout is always closed on normal return or exception.
* When `connection` is already a `Connection`, pass it through unchanged without closing the caller's connection.
* Apply `_engine_to_connection` to the three reflection entry points that access `connection.connection._client`:
  1. `_get_table()` (covering `has_table()`, `get_columns()`, `get_table_comment()`, and `get_view_definition()`)
  2. `get_schema_names()`
  3. `_get_table_or_view_names()` (covering `get_table_names()` and `get_view_names()`)
* Remove the redundant `if isinstance(connection, Engine): connection = connection.connect()` blocks from `get_table_names()` and `get_view_names()`.

### 2. Live-Client Reflection Resolution (`_resolve_client_project_and_dataset`)

Add `_resolve_client_project_and_dataset(client, *, fallback_project=None, fallback_dataset=None)` returning `(catalog_project, default_dataset)`:

1. Read `job_config = getattr(client, "default_query_job_config", None)` (supporting `bigquery.QueryJobConfig` and duck-typed `FauxClient` configs).
2. Extract `dataset_project_id` as the **last** `prop.value` where `prop.key == "dataset_project_id"` on `job_config.connection_properties` (matching BigQuery's last-property-wins behavior).
3. Compute `catalog_project = dataset_project_id or fallback_project or client.project` — **never** pulling `catalog_project` from `default_dataset.project`, because BigQuery resolves 2-part references (`other_ds.tbl`) and `list_datasets()` against `dataset_project_id or client.project` even when `default_dataset` points to a dataset in another project.
4. Read `default_dataset = job_config.default_dataset` (`DatasetReference | None`). If `default_dataset is None` and `fallback_dataset` is truthy (and `catalog_project` is truthy), construct `DatasetReference(catalog_project, fallback_dataset)`.

**Per-method reflection mapping:**

* **`get_schema_names(connection, **kw)`:** Calls `client.list_datasets(catalog_project)`.
* **`_table_reference(provided_schema_name, provided_table_name, catalog_project, default_dataset=None)`:**
  * Preserves 3-positional-argument backward compatibility for direct callers/tests.
  * Explicit project in `schema` or `table_name` wins.
  * Else an explicit dataset in `schema` or `table_name` (2-part reference) uses `catalog_project`.
  * Else (1-part unqualified table name) uses `default_dataset.project or catalog_project` and `default_dataset.dataset_id` (`dataset_id = dataset_id_from_schema or dataset_id_from_table or (default_dataset.dataset_id if default_dataset is not None else None)` — never reading `self.dataset_id` directly when `default_dataset is None`).
* **`_get_table_or_view_names(connection, item_types, schema=None)`:**
  * When `schema is None` and `default_dataset is not None`, lists tables in `default_dataset` (`default_dataset.project or catalog_project`, `default_dataset.dataset_id`, formatting results as bare `table_id`).
  * Otherwise lists datasets/tables in `catalog_project` (filtering by `schema` when provided, formatting as `dataset.table_id` when `default_dataset is None` and bare `table_id` when `default_dataset is not None`).
* **Gated `1.x` caller-supplied-client fallback:**
  * Pass `fallback_project=self.project_id, fallback_dataset=self.dataset_id` **only** when the client is caller-supplied: gated on `self._user_supplied_client` in this PR (because dialect-built clients still have `_owns_client=False` until Lifecycle Stage `1a`), updated to `not getattr(connection.connection, "_owns_client", True)` in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`, and deleted in Stage `2` (`2.0.0`).

### 3. `.ini` Scalar Coercion (`BigQueryDialect.engine_config_types`)

Define on `BigQueryDialect`:

```python
engine_config_types = util.immutabledict(
    {
        **DefaultDialect.engine_config_types,
        "arraysize": util.asint,
        "list_tables_page_size": util.asint,
    }
)
```

Using `sqlalchemy.util.immutabledict` matches SQLAlchemy `2.1+`'s `Mapping[str, Any]` type annotation while working identically on SQLAlchemy `1.4.41` and `2.0.x`.

---

## Alternatives Considered

### Alternative 1: Pull `catalog_project` From `default_dataset.project` When `dataset_project_id` Is Unset

* **Pros:** Simpler single-variable project fallback when `default_dataset` points to a cross-project dataset.
* **Cons:** Diverges from BigQuery SQL semantics: in BigQuery, setting `default_dataset="other_proj.ds"` qualifies unqualified 1-part table names (`my_table`), whereas 2-part names (`other_ds.tbl`) and dataset listings still resolve against `dataset_project_id or client.project`.
* **Reason for Rejection:** Keeping `catalog_project` strictly separate from `default_dataset` guarantees reflection matches BigQuery SQL execution.

### Alternative 2: Branch Production Code for `MagicMock` `default_query_job_config` in Unit Tests

* **Pros:** Avoids editing the `autospec` mock fixture in `tests/unit/test_sqlalchemy_bigquery.py`.
* **Cons:** Pollutes production reflection code with `isinstance` / mock-detection branches that distort coverage and hide real type bugs.
* **Reason for Rejection:** Configuring `mock_bigquery_client.default_query_job_config = None` and `mock_bigquery_client.project` explicitly in the test fixture keeps production code clean and maintains 100% branch coverage.

### Alternative 3: Keep Live-Client Reflection Bundled Inside `engine-and-connection-lifecycle.md`

* **Pros:** One fewer design document in `docs/designs/`.
* **Cons:** Ties pure bugfixes (leaked `Engine` reflection checkouts, reflection-vs-execution divergence, `.ini` integer coercion) to a large multi-package deprecation/breaking-change design document.
* **Reason for Rejection:** Splitting this out allows an immediate, uncontroversial `1.19.x` bugfix PR while establishing the reflection contract needed by downstream flat `connect_args`.

---

## Non-Functional Requirements

* **Compatibility & Rollback:** Compatible with `python_requires=">=3.11"` and `sqlalchemy>=1.4.41,<3.0.0`, with zero dependency changes and full `1.x` compatibility for `?user_supplied_client=true` URLs via the gated fallback. Rollback is a single-PR `git revert`.
* **Resource Management:** Closes every `Engine`-initiated reflection checkout before returning, even when BigQuery raises `NotFound` or another exception.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`nox -s cover`) across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and pass `nox -s lint lint_setup_py`.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| Existing unit-test `MagicMock` / `faux_conn` fixtures assume dialect-attribute reflection | `autospec` mocks with unset `default_query_job_config` return a truthy `MagicMock`, and `test_view.py` clears `dialect.dataset_id` without clearing `client.default_query_job_config.default_dataset`. | Explicitly initialize `mock_bigquery_client.default_query_job_config = None` / `.project` in `test_sqlalchemy_bigquery.py` and clear `client.default_query_job_config.default_dataset` in `test_view.py`. |
| Callers supplying `connect_args={"client": ...}` *without* `?user_supplied_client=true` in `1.19.x` | Until Lifecycle Stage `1a` lands, `self._user_supplied_client` is `False` on that path, so reflection uses the supplied client's live `project`/`default_dataset` rather than the URL's. | Desired behavior (eliminates reflection-vs-execution mismatch); Lifecycle Stage `1a` switches the `1.x` legacy fallback gate to `not getattr(connection.connection, "_owns_client", True)`. |
| Path shift if Public API `_core/` relocation merges first | `sqlalchemy_bigquery/base.py` moves to `sqlalchemy_bigquery/_core/base.py`. | Mechanical path adjustment; zero logic impact. |

---

## Additional Resources

* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — downstream lifecycle design (Stage `1a` switches the `1.x` fallback predicate to `_owns_client`; Stage `2` removes the fallback).
* Sibling pattern: [`sqlalchemy-spanner`](../../../sqlalchemy-spanner/google/cloud/sqlalchemy_spanner/sqlalchemy_spanner.py) (`@engine_to_connection`).
* Current source and tests: [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`tests/unit/test_view.py`](../../tests/unit/test_view.py), [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py).

---

## Detailed Implementation Plan

### Target Files to Create/Modify

*(If [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges before this PR, apply item 1 under `sqlalchemy_bigquery/_core/base.py`.)*

#### 1. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Reflection lifecycle, live-client resolution, and `.ini` scalar coercion (leaves hostless `project_id` / `billing_project_id` backfill and `create_job_config()` untouched until Lifecycle Stage `1a`).
* **Proposed Changes:**
  * Add `_engine_to_connection` and apply it to `_get_table()`, `get_schema_names()`, and `_get_table_or_view_names()`, removing duplicate `isinstance(connection, Engine)` checks from `get_table_names()` and `get_view_names()`.
  * Add `_resolve_client_project_and_dataset(client, *, fallback_project=None, fallback_dataset=None)` returning `(catalog_project, default_dataset)`:
    * Read `job_config = getattr(client, "default_query_job_config", None)`.
    * Extract `dataset_project_id` as the last `prop.value` where `prop.key == "dataset_project_id"` on `job_config.connection_properties`.
    * Set `catalog_project = dataset_project_id or fallback_project or client.project` (never pulling `catalog_project` from `default_dataset.project`).
    * Read `default_dataset = job_config.default_dataset`; if `default_dataset is None` and `fallback_dataset` is truthy (and `catalog_project` is truthy), construct `DatasetReference(catalog_project, fallback_dataset)`.
  * Update `_get_table_or_view_names()`, `_table_reference(provided_schema_name, provided_table_name, catalog_project, default_dataset=None)`, `_get_table()`, and `get_schema_names()` to use `(catalog_project, default_dataset)` as specified in [§2](#2-live-client-reflection-resolution-_resolve_client_project_and_dataset).
  * Gate `fallback_project=self.project_id, fallback_dataset=self.dataset_id` on `self._user_supplied_client`.
  * Add `engine_config_types = util.immutabledict({**DefaultDialect.engine_config_types, "arraysize": util.asint, "list_tables_page_size": util.asint})` on `BigQueryDialect`.

#### 2. [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`tests/unit/test_view.py`](../../tests/unit/test_view.py), & [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Unit tests for reflection, checkout cleanup, and `.ini` coercion (100% branch coverage).
* **Proposed Changes:**
  * In `test_sqlalchemy_bigquery.py`: set `mock_bigquery_client.default_query_job_config = None` and `mock_bigquery_client.project = "test-project"` (or `None`) on the `autospec` mock fixture; verify `Engine` reflection checkouts close across all reflection methods (including on exception); verify `get_schema_names()` and explicit `schema="other_ds"` use `catalog_project` (`dataset_project_id or client.project`) rather than `default_dataset.project`; verify last `dataset_project_id` wins when repeated; verify unqualified reflection uses `default_dataset`; verify 3-positional-arg `_table_reference()` compatibility; and verify the `self._user_supplied_client` fallback.
  * In `test_view.py`: update `test_view_definition` and `test_view_definition_without_default_dataset_raises_locally` to clear `client.default_query_job_config.default_dataset` alongside `faux_conn.dialect.dataset_id`, and keep `test_view_definition_user_supplied_client_project_resolution` green.
  * In `test_engine.py`: verify `engine_from_config()` coerces string `arraysize` and `list_tables_page_size` to `int`.

#### 3. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) & [`docs/designs/README.md`](./README.md) (Modify when this PR merges)

* **Type / Scope:** Baseline and status update.
* **Proposed Changes:**
  * Update [Current Lifecycle Architecture (Baseline Reference)](./engine-and-connection-lifecycle.md#current-lifecycle-architecture-baseline-reference) and [Appendix: Tracked Source Files & Maintenance](./engine-and-connection-lifecycle.md#appendix-tracked-source-files--maintenance) in `engine-and-connection-lifecycle.md` (adding `_engine_to_connection`, `_resolve_client_project_and_dataset`, and `BigQueryDialect.engine_config_types`).
  * Update this document's status from `Draft` to `Implemented` here and in `docs/designs/README.md`.

### Explicitly Untouched Files

* [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — zero dependency changes.
* [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) and [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) — untouched.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — untouched.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/`:

```bash
rm -f .coverage
nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
nox -s cover
nox -s lint lint_setup_py
```

When GCP credentials are available, also verify `nox -s "system-3.12(test_type='system')"` and `nox -s compliance`.
