# Live-Client Reflection, Checkout Cleanup, and `.ini` Scalar Coercion

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the reflection bugfixes and `.ini` configuration coercion ahead of the lazy connection lifecycle migration.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)

---

## Overview

[`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) has three defects in reflection and configuration loading that affect `1.x` users and will affect additional callers once connection options flow through flat `connect_args` (keyword arguments forwarded directly to `google.cloud.bigquery.dbapi.connect()` in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)):

1. **Unclosed `Engine` reflection checkouts:** Passing an `Engine` directly to dialect reflection entry points calls `connection.connect()` without closing the checked-out connection, leaking pooled connections until garbage collection.
2. **Reflection-vs-execution target mismatch:** Reflection reads URL-parsed `self.project_id` and `self.dataset_id` on `BigQueryDialect`, while query execution uses the live DB-API client (`connection.connection._client`). Callers supplying `connect_args={"client": my_client}` (or later overriding `project` or `default_dataset` via `connect_args`) can reflect a different project or dataset than queries execute against.
3. **Uncoerced `.ini` integer options in `engine_from_config()`:** `BigQueryDialect` does not extend `DefaultDialect.engine_config_types`, so loading `sqlalchemy.arraysize` or `sqlalchemy.list_tables_page_size` from an `.ini` file leaves both attributes as `str` instead of `int`.

This design specifies a non-breaking `1.19.x` PR in `sqlalchemy-bigquery` with no upstream dependency changes, deprecations, or new warnings:

* Consolidate `Engine`-to-`Connection` checkout cleanup, client extraction, and live target resolution into one context manager (`_reflection_context`) on `BigQueryDialect`.
* Resolve reflection targets (`catalog_project`, `default_dataset`) from live `connection.connection._client` via `_resolve_client_project_and_dataset()`, keeping `catalog_project` separate from `default_dataset` to match BigQuery SQL's 1-part and 2-part lookup rules, with a `1.x` URL override gated on `self._user_supplied_client` until `2.0.0` removes `?user_supplied_client=`.
* Unify table/view listing in `_get_table_or_view_names()` so explicit `schema` and `default_dataset` lookups call `client.list_tables()` directly via `DatasetReference.from_string()` without a project-wide `list_datasets()` scan.
* Register `arraysize` and `list_tables_page_size` with `sqlalchemy.util.asint` in `BigQueryDialect.engine_config_types`.

> **Path coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** Order-independent with the `_core/` relocation. If the `_core/` relocation merges first, apply the `base.py` edits under `sqlalchemy_bigquery/_core/base.py` and adjust direct `base` imports in tests and tracked paths in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

---

## The Problem

* **Pooled connection leaks on direct `Engine` reflection:** Calling `BigQueryDialect` reflection methods directly with an `Engine` (`engine.dialect.has_table(engine, ...)`, `get_columns(engine, ...)`, `get_table_comment(engine, ...)`, `get_view_definition(engine, ...)`, `get_schema_names(engine)`, `get_table_names(engine)`, `get_view_names(engine)`, or SQLAlchemy 1.4's `engine.has_table(...)`) executes `connection = connection.connect()` in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) without a `with` block or `close()`. *(SQLAlchemy's `inspect(engine)` is unaffected because `Inspector._operation_context()` checks out and closes its own `Connection` across `sqlalchemy>=1.4.41,<3.0.0`.)* Under `QueuePool` (especially with `pool_size=1, max_overflow=0`) or `NullPool`, leaked checkouts exhaust the pool or leave `BigQueryReadClient` channels open until GC. `get_table_names()` and `get_view_names()` also duplicate `isinstance(connection, Engine)` checks before delegating to `_get_table_or_view_names()`.
* **Catalog divergence between reflection and query execution:** `get_schema_names()` calls `client.list_datasets(self.project_id)`, `_get_table_or_view_names()` reads `self.project_id` and `self.dataset_id` (and always calls `client.list_datasets()` even when a single `schema` is requested, returning `[]` for 2-part `"project.dataset"` schemas), and `_table_reference()` falls back to `self.dataset_id`. Passing `create_engine("bigquery://?user_supplied_client=true", connect_args={"client": my_client})` (where `?user_supplied_client=true` sets `self._user_supplied_client = True` and skips dialect client creation) or `create_engine("bigquery://url-project/url_dataset", connect_args={"client": my_client})` reflects against the URL's `self.project_id` / `self.dataset_id` (`None` or `url-project.url_dataset`) while queries execute against `my_client.project`, `my_client.default_query_job_config.default_dataset`, and `dataset_project_id`.
* **Uncoerced `.ini` integer dialect kwargs:** `sqlalchemy.engine_from_config({"sqlalchemy.url": "bigquery://", "sqlalchemy.arraysize": "1000", "sqlalchemy.list_tables_page_size": "500"})` forwards strings unchanged because `BigQueryDialect` inherits `DefaultDialect.engine_config_types` without registering `arraysize` or `list_tables_page_size`.

---

## Goals

* Close every `Engine`-initiated reflection checkout on normal return or exception, and remove duplicate `isinstance(connection, Engine)` checks from `get_table_names()` and `get_view_names()`.
* Resolve reflection targets (`catalog_project`, `default_dataset`) from live `connection.connection._client`, keeping `catalog_project` separate from `default_dataset.project` so 1-part and 2-part reflection lookups match BigQuery SQL rules.
* Preserve backward compatibility in `1.x` for callers passing an explicit URL host or dataset alongside `?user_supplied_client=true` (matching existing `1.19.0` behavior without split-brain across project and dataset) until `2.0.0` removes `?user_supplied_client=`.
* Unify table and view listing so explicit `schema` (1-part or 2-part `"project.dataset"`) and `default_dataset` lookups call `client.list_tables()` directly without a project-wide `list_datasets()` scan, while preserving `NotFound` suppression and `schema=""` fallback.
* Preserve 3-positional-argument compatibility on `_table_reference(provided_schema_name, provided_table_name, catalog_project, default_dataset=None)` for qualified 2-part and 3-part inputs (1-part table names require passing `default_dataset`).
* Coerce `.ini` string values for `arraysize` and `list_tables_page_size` to `int` in `engine_from_config()`.
* Maintain 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

---

## Non-Goals

* Removing eager client creation in `create_engine()`, hostless `self.project_id` / `self.billing_project_id` backfill from `client.project` (which currently populates dialect attributes during `create_connect_args()` when URL host is omitted), or `create_job_config()` (which builds the dialect-owned client's `QueryJobConfig`) — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` (moving `create_connect_args()` to zero-I/O flat DB-API parameters).
* Changing `create_connect_args()`, `connect()`, `parse_url()`, or upstream `google.cloud.bigquery.dbapi.connect()`.
* Adding JSON or dict coercers to `engine_config_types` for `client_options` or `credentials_info`.
* Removing `?user_supplied_client=` or its `1.x` reflection URL override — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `2` (`2.0.0`).

---

## Critical User Journeys (CUJs)

### CUJ 1: Reflecting Tables Directly With an `Engine` Under Bounded Pool Limits (`pool_size=1, max_overflow=0`)

* **Given:** A developer creates an engine with `pool_size=1, max_overflow=0`.
* **When:** The developer repeatedly invokes dialect reflection methods directly with `engine` (`engine.dialect.has_table(engine, ...)`, `get_columns(engine, ...)`, `get_table_comment(engine, ...)`, `get_view_definition(engine, ...)`, `get_schema_names(engine)`, `get_table_names(engine)`, `get_view_names(engine)`), including calls that raise exceptions such as `NoSuchTableError`.
* **Then:** Each `Engine`-initiated checkout closes before the reflection method returns (`engine.pool.checkedout() == 0`), preventing pool exhaustion and leaked connections; passing an existing `Connection` leaves the caller's connection open.

### CUJ 2: Reflecting Against a Caller-Supplied `bigquery.Client`

* **Given:** A caller constructs a `bigquery.Client` (`my_client`) configured with `project`, `default_query_job_config.default_dataset` (possibly in another project), or `ConnectionProperty(key="dataset_project_id", value=...)`, and creates an engine via `create_engine("bigquery://?user_supplied_client=true", connect_args={"client": my_client})` or `create_engine("bigquery://url-project/url_dataset", connect_args={"client": my_client})` (without `?user_supplied_client=true`).
* **When:** The caller runs `get_schema_names()`, `get_table_names()`, `get_view_names()`, or `Table("my_table", metadata, autoload_with=engine)`.
* **Then:** `get_schema_names()` and explicit 1-part `schema="other_ds"` lookups query `catalog_project` (`dataset_project_id or my_client.project`), explicit 2-part `schema="other_proj.other_ds"` lookups query `other_proj.other_ds` directly, and unqualified references (`schema=None`) use `my_client.default_query_job_config.default_dataset`, matching BigQuery SQL's 1-part and 2-part lookup rules. *(For `1.x` backward compatibility, callers who explicitly supply a URL host or dataset together with `?user_supplied_client=true` continue to use that URL host/dataset until `2.0.0` removes `?user_supplied_client=`.)*

### CUJ 3: Configuring `arraysize` and `list_tables_page_size` in `.ini` Files

* **Given:** An Alembic or `configparser` configuration specifies `sqlalchemy.arraysize = 1000` and `sqlalchemy.list_tables_page_size = 500`.
* **When:** The caller loads the configuration via `sqlalchemy.engine_from_config()`.
* **Then:** SQLAlchemy coerces both values via `BigQueryDialect.engine_config_types` (`util.asint`) into `int` (`1000` and `500`), preventing type mismatches on `cursor.arraysize` or `client.list_tables(..., page_size=...)`.

---

## Technical Plan (Architecture)

### 1. Unified `_reflection_context` Context Manager

Add a `@contextlib.contextmanager` method `_reflection_context(self, connection)` on `BigQueryDialect` in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py):

* When `isinstance(connection, Engine)`, enter `with connection.connect() as conn:`; otherwise enter `with contextlib.nullcontext(connection) as conn:` so caller-owned connections pass through without being closed.
* Extract `client = conn.connection._client` and resolve `(catalog_project, default_dataset)` via `_resolve_client_project_and_dataset()`, applying the `1.x` URL override parameters only when `self._user_supplied_client` is `True`.
* Yield `(client, catalog_project, default_dataset)` to the reflection method.
* Use `with self._reflection_context(connection) as (client, catalog_project, default_dataset):` in the three reflection choke points:
  1. `_get_table()` (covering `has_table()`, `get_columns()`, `get_table_comment()`, and `get_view_definition()`)
  2. `get_schema_names()`
  3. `_get_table_or_view_names()` (covering `get_table_names()` and `get_view_names()`)
* Remove all `if isinstance(connection, Engine): connection = connection.connect()` blocks from `_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`.

This works regardless of whether callers pass `connection` positionally or as a keyword argument (`connection=engine`), and isolates checkout cleanup plus the temporary `1.x` override gate into a single branch removed in one edit in `2.0.0`.

### 2. Live-Client Reflection Resolution (`_resolve_client_project_and_dataset`)

Add a module-level pure function `_resolve_client_project_and_dataset(client, *, url_project_override=None, url_dataset_override=None)` in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) returning `(catalog_project, default_dataset)`:

1. Read `job_config = client.default_query_job_config` (`QueryJobConfig | None`).
2. Initialize `dataset_project_id = None` and `default_dataset = None`. If `job_config is not None`:
   * Iterate `job_config.connection_properties` and record the **last** `prop.value` where `prop.key == "dataset_project_id"` (matching BigQuery's last-property-wins behavior; a trailing empty string falls through `or` in step 3 with no extra branch).
   * Set `default_dataset = job_config.default_dataset` (`DatasetReference | None`).
3. Compute `catalog_project = dataset_project_id or url_project_override or client.project` — never deriving `catalog_project` from `default_dataset.project`, because BigQuery resolves 2-part references (`other_ds.tbl`) and dataset listings against `dataset_project_id or client.project` even when `default_dataset` points to a dataset in another project.
4. If both `url_dataset_override` and `catalog_project` are non-empty, set `default_dataset = DatasetReference(catalog_project, url_dataset_override)`.

#### `1.x` `?user_supplied_client=true` URL Override Policy

Inside `_reflection_context()`, pass `url_project_override=self.project_id, url_dataset_override=self.dataset_id` **only** when `self._user_supplied_client` is `True`.

* Applying URL override symmetrically to both project and dataset on `?user_supplied_client=true` preserves existing `1.x` behavior (including `bigquery://data-project/mydataset?user_supplied_client=true` with a billing-project client) and avoids split-brain resolution across two projects when `my_client` also configures `default_dataset`.
* Hostless `bigquery://?user_supplied_client=true` (`self.project_id=None`, `self.dataset_id=None`) and `connect_args={"client": my_client}` without `?user_supplied_client=true` (`self._user_supplied_client=False`) pass `None` overrides and resolve purely from live `my_client`.
* This gate stays on `self._user_supplied_client` through [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` (`1.20.0`) and is deleted together with `?user_supplied_client=` in Stage `2` (`2.0.0`). Keeping the gate on `self._user_supplied_client` avoids oscillating non-`?user_supplied_client=true` callers between live-client (`1.19.x`), URL-override (`1.20.0`), and live-client (`2.0.0`).

#### Per-Method Reflection Mapping

* **`get_schema_names(connection, **kw)`:** Enters `_reflection_context()` and calls `client.list_datasets(catalog_project)`.
* **`_get_table(connection, table_name, schema=None)`:** Enters `_reflection_context()`, resolves `table_ref = self._table_reference(schema, table_name, catalog_project, default_dataset)`, and calls `client.get_table(table_ref)` (translating `NotFound` to `NoSuchTableError`).
* **`_table_reference(provided_schema_name, provided_table_name, catalog_project, default_dataset=None)`:**
  * Preserves 3-positional-argument compatibility for qualified 2-part and 3-part inputs.
  * Explicit project in `schema` or `table_name` takes precedence.
  * Else an explicit dataset in `schema` or `table_name` (2-part reference) uses `catalog_project`.
  * Else (unqualified 1-part table name) uses `default_dataset.project` and `default_dataset.dataset_id` when `default_dataset is not None` (because `DatasetReference.__init__` guarantees a string `project`, no `default_dataset.project or catalog_project` fallback is needed); when `default_dataset is None`, never reads `self.dataset_id`.
  * Raises `ValueError` locally if the resolved `project_id` or `dataset_id` is empty/`None` (matching existing error messages).
* **`_get_table_or_view_names(connection, item_types, schema=None)`:**
  * Enters `_reflection_context()` and resolves `dataset_refs` once before a single shared `try: client.list_tables(dataset_ref, page_size=self.list_tables_page_size) ... except google.api_core.exceptions.NotFound: pass` loop:
    1. If `schema` is truthy (`if schema:`, preserving `1.19.0`'s `schema=""` fallback to `default_dataset`): target `[DatasetReference.from_string(schema, default_project=catalog_project)]` (supporting both 1-part `"other_ds"` and 2-part `"other_proj.other_ds"` without calling `client.list_datasets()`, and raising `ValueError` locally on a 1-part `schema` when `catalog_project is None`).
    2. Else if `default_dataset is not None`: target `[default_dataset]` directly (without calling `client.list_datasets()`).
    3. Else: target `[dataset.reference for dataset in client.list_datasets(catalog_project)]`.
  * Preserves the existing output-name formatting contract: `dataset_id.table_id` (`_build_formatted_table_id`) when `default_dataset is None`, and bare `table_id` when `default_dataset is not None`.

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

Using `sqlalchemy.util.immutabledict` matches the `Mapping[str, Any]` type annotation in SQLAlchemy `2.1+` while working identically on SQLAlchemy `1.4.41` and `2.0.x`.

---

## Alternatives Considered

### Alternative 1: Derive `catalog_project` From `default_dataset.project` When `dataset_project_id` Is Unset

* **Pros:** Single-variable project fallback when `default_dataset` points to a cross-project dataset.
* **Cons:** Diverges from BigQuery SQL semantics: setting `default_dataset="other_proj.ds"` qualifies 1-part table names (`my_table`), whereas 2-part names (`other_ds.tbl`) and dataset listings still resolve against `dataset_project_id or client.project`.
* **Reason for Rejection:** Separating `catalog_project` from `default_dataset` matches BigQuery SQL's 1-part and 2-part table lookup rules.

### Alternative 2: Separate `@_engine_to_connection` Decorator (Matching `sqlalchemy-spanner`)

* **Pros:** Matches sibling [`sqlalchemy-spanner`](../../../sqlalchemy-spanner/google/cloud/sqlalchemy_spanner/sqlalchemy_spanner.py)'s `@engine_to_connection` pattern and keeps checkout wrapping out of method bodies.
* **Cons:** `BigQueryDialect` has only three reflection choke points and all three repeat `connection.connection._client` extraction plus the `1.x` `self._user_supplied_client` override gate; a positional-only decorator wrapper (`wrapper(self, connection, *args, **kwargs)`) also breaks keyword `connection=engine` calls unless extra signature binding is added.
* **Reason for Rejection:** A single `@contextlib.contextmanager` method (`_reflection_context`) uses stdlib `contextlib.nullcontext`, handles positional and keyword `connection` calls identically, and consolidates checkout cleanup and the temporary `1.x` gate into one branch.

### Alternative 3: Keep `client.list_datasets()` Scan for Explicit `schema` in `_get_table_or_view_names()`

* **Pros:** Zero change to `list_datasets()` call patterns when an explicit `schema` is supplied.
* **Cons:** Issues an O(N datasets) `client.list_datasets(catalog_project)` RPC even when a single dataset is named, requires project-level `bigquery.datasets.list` IAM permission, and silently returns `[]` for 2-part `schema="other_proj.other_ds"` (inconsistent with `get_columns()` and `has_table()`).
* **Reason for Rejection:** Resolving explicit `schema` via `DatasetReference.from_string(schema, default_project=catalog_project)` before a single `list_tables()` / `except NotFound` loop unifies the data flow, eliminates the extra RPC and IAM requirement, and adds 2-part `schema` parity.

### Alternative 4: Coerce String `arraysize` / `list_tables_page_size` Inside `BigQueryDialect.__init__()`

* **Pros:** Would also coerce string values passed directly to `create_engine(..., arraysize="1000")`.
* **Cons:** Bypasses SQLAlchemy's standard `DefaultDialect.engine_config_types` hook and adds non-standard string parsing to the Python constructor.
* **Reason for Rejection:** Registering both options in `BigQueryDialect.engine_config_types` with `util.asint` follows SQLAlchemy's declarative `.ini` coercion mechanism.

---

## Non-Functional Requirements

* **Compatibility & Rollback:** Compatible with `python_requires=">=3.11"` and `sqlalchemy>=1.4.41,<3.0.0`, with no dependency changes and `1.x` backward compatibility for `?user_supplied_client=true` URLs. Rollback is a single-PR `git revert`.
* **Resource Management:** Closes every `Engine`-initiated reflection checkout before returning, even when BigQuery raises `NotFound` or another exception; never closes caller-owned `Connection` instances.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`nox -s cover`) across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and pass `nox -s lint lint_setup_py`.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| `.ini` coercion failure modes (`util.asint`) | Empty (`""`) or non-numeric strings in `.ini` files raise `ValueError`; direct Python `create_engine(..., arraysize="1000")` is not coerced; `"0"` coerces to `0`. | Matches SQLAlchemy's standard `util.asint` contract; `arraysize=0` is an existing tested opt-out skipping `cursor.arraysize` assignment ([`test_engine.py`](../../tests/unit/test_engine.py)). No custom runtime validators added. |
| `catalog_project is None` behavior across reflection methods | `_table_reference()` and 1-part `schema` via `DatasetReference.from_string()` raise `ValueError` locally, whereas `get_schema_names()` and unqualified `list_datasets(None)` pass `None` to `bigquery.Client.list_datasets()`, which delegates to client defaults or fails remotely. | Pre-existing `bigquery.Client` contract; documented as a residual limit rather than adding speculative guards. |
| Custom DB-API connections lacking `._client` | Reflection assumes `connection.connection._client` exists and raises `AttributeError` on custom `creator=`/`module=` connections without it. | Pre-existing dialect contract; no defensive `getattr` branch added. |
| `1.x` `?user_supplied_client=true` URL host/dataset precedence | Callers passing an explicit URL host/dataset alongside `?user_supplied_client=true` continue reflecting that URL host/dataset (unless `dataset_project_id` is set) until `2.0.0`. | Preserves `1.x` backward compatibility without split-brain; callers wanting pure live-client reflection use hostless `bigquery://?user_supplied_client=true` or omit `?user_supplied_client=true`. Removed in Lifecycle Stage `2` (`2.0.0`). |
| Security and IAM boundaries | No new credential, authentication, or secret-handling surface is introduced; reflection uses the caller's existing client credentials. | Direct `list_tables()` when `schema` or `default_dataset` is provided reduces required IAM scope by dropping the project-level `bigquery.datasets.list` call. |
| Scalability and RPC limits | Listing tables/views when both `schema` and `default_dataset` are unset performs `1 + N` RPCs (`list_datasets` + one `list_tables` per dataset); passing an `Engine` directly incurs a pool checkout per call. | Passing `schema` or configuring `default_dataset` reduces listing to 1 RPC; callers issuing multiple reflection calls should reuse a `Connection` or `Inspector`. |
| Path shift if `_core/` relocation merges first | `sqlalchemy_bigquery/base.py` moves to `sqlalchemy_bigquery/_core/base.py`. | Mechanical path adjustment across Items 1–3; zero logic impact. |

---

## Additional Resources

* **Lifecycle roadmap:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — Stage `2` (`2.0.0`) removes `?user_supplied_client=` and the `1.x` URL override in `_reflection_context()`.
* **Sibling dialect comparison:** [`sqlalchemy-spanner`](../../../sqlalchemy-spanner/google/cloud/sqlalchemy_spanner/sqlalchemy_spanner.py) (`@engine_to_connection`).
* **Current source and tests:** [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`tests/unit/test_catalog_functions.py`](../../tests/unit/test_catalog_functions.py), [`tests/unit/test_view.py`](../../tests/unit/test_view.py), [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`noxfile.py`](../../noxfile.py).

---

## Detailed Implementation Plan

### Execution Phases & Checkpoints

* **Phase 1 (Code & Unit Tests — Items 1 and 2 together):** Apply `base.py` edits alongside the test fixture and unit-test updates (existing `mock_bigquery_client`, `test_catalog_functions.py`, and `test_view.py` tests fail until Item 2's fixture updates are applied). **Checkpoint:** Run the unit, 100% branch-coverage, and lint commands in [Verification Plan](#verification-plan) before proceeding.
* **Phase 2 (Design Baseline & Status Docs — Item 3 in the same PR at merge time):** Update baseline references in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and set status to `Implemented` in this document and [`docs/designs/README.md`](./README.md).

### Target Files to Modify

*(If the `_core/` relocation in [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges before this PR, apply Item 1 under `sqlalchemy_bigquery/_core/base.py` and adjust direct `base` imports in Item 2 and the tracked `base.py` path in Item 3.)*

#### 1. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Scope:** Reflection checkout cleanup, live-client resolution, unified table/view listing, and `.ini` scalar coercion (leaves eager `create_engine()`, hostless `project_id` / `billing_project_id` backfill, and `create_job_config()` untouched until Lifecycle Stage `1a`).
* **Proposed Changes:**
  * **Imports:** Add `import contextlib` and import `DatasetReference` from `google.cloud.bigquery.dataset` (or `google.cloud.bigquery`).
  * **Module-level pure helper:** Add `_resolve_client_project_and_dataset(client, *, url_project_override=None, url_dataset_override=None)` implementing the four-step algorithm in [§2](#2-live-client-reflection-resolution-_resolve_client_project_and_dataset) (direct `client.default_query_job_config` read, `if job_config is not None:` guard, unconditional `dataset_project_id = prop.value` for `prop.key == "dataset_project_id"`, and symmetric `url_dataset_override` construction when both `url_dataset_override` and `catalog_project` are non-empty).
  * **Dialect context manager:** Add `@contextlib.contextmanager def _reflection_context(self, connection):` on `BigQueryDialect` per [§1](#1-unified-_reflection_context-context-manager), centralizing `Engine` vs. `contextlib.nullcontext(connection)` checkout handling, `conn.connection._client` extraction, and the `if self._user_supplied_client:` URL override gate.
  * **Reflection methods:** Update `get_schema_names()`, `_get_table()`, `_table_reference(provided_schema_name, provided_table_name, catalog_project, default_dataset=None)`, and `_get_table_or_view_names()` per [§2](#per-method-reflection-mapping) (removing all four existing `if isinstance(connection, Engine): connection = connection.connect()` blocks, using `if schema:` with `DatasetReference.from_string(schema, default_project=catalog_project)` and `elif default_dataset is not None:` with `[default_dataset]` before one shared `list_tables()` / `except google.api_core.exceptions.NotFound: pass` loop, and dropping `self.dataset_id` reads from `_table_reference()`).
  * **`.ini` coercion:** Add `BigQueryDialect.engine_config_types` per [§3](#3-ini-scalar-coercion-bigquerydialectengine_config_types).

#### 2. [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`tests/unit/test_catalog_functions.py`](../../tests/unit/test_catalog_functions.py), [`tests/unit/test_view.py`](../../tests/unit/test_view.py), and [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Scope:** Test double fix and unit tests covering checkout cleanup, live-client precedence, unified table/view listing, `_table_reference()`, and `.ini` coercion at 100% branch coverage.
* **Proposed Changes:**
  * **`tests/unit/fauxdbi.py`:**
    * Store `self.default_query_job_config = default_query_job_config` in `FauxClient.__init__()` so `FauxClient` matches `bigquery.Client`'s attribute contract without duck-typing branches in production code. *(Note: `fauxdbi.Connection` has no `.close()` method and `FauxClient.list_datasets(project=None)` does not fall back to `self.project`; `NullPool` checkout-cleanup tests therefore use `engine_under_test`, which wraps real `dbapi.Connection`.)*
  * **`tests/unit/test_sqlalchemy_bigquery.py`:**
    * **Fixture initialization:** Set `mock_bigquery_client.default_query_job_config = None` and `mock_bigquery_client.project = "some-project-id"` (matching `dataset_item()` and `table_item()`) on the `autospec` fixture.
    * **Checkout cleanup (direct dialect calls, not `inspect(engine)`):** On an engine with `pool_size=1, max_overflow=0` (and `NullPool` via `engine_under_test`), invoke `engine.dialect.has_table(engine, ...)`, `get_columns(engine, ...)`, `get_table_comment(engine, ...)`, `get_view_definition(engine, ...)`, `get_schema_names(engine)`, `get_table_names(engine)`, and `get_view_names(engine)` (including keyword `connection=engine`), asserting `engine.pool.checkedout() == 0` after both normal returns and raised exceptions (`NotFound` / `ValueError`), and asserting an open `Connection` passed to those methods remains open (`not conn.closed`).
    * **Live-client & `1.x` override precedence matrix:**
      * `connect_args={"client": my_client}` without `?user_supplied_client=true` on `bigquery://url-project/url_dataset` resolves purely from `my_client` (`dataset_project_id or my_client.project` and `my_client.default_query_job_config.default_dataset`).
      * Hostless `bigquery://?user_supplied_client=true` with `connect_args={"client": my_client}` and a cross-project `default_dataset` resolves `get_schema_names()` and explicit 1-part `schema="other_ds"` against `catalog_project` (not `default_dataset.project`), while `schema=None` lists `default_dataset` directly.
      * `bigquery://url-project/url_dataset?user_supplied_client=true` applies symmetric `1.x` URL override over both `my_client.project` and `my_client.default_query_job_config.default_dataset`, while `ConnectionProperty(key="dataset_project_id", ...)` takes precedence over `url-project`.
      * Repeated `dataset_project_id` entries alongside a non-`dataset_project_id` `ConnectionProperty` (e.g., `ConnectionProperty(key="time_zone", value="UTC")`) confirm last-wins and cover the `False` branch of `if prop.key == "dataset_project_id":` (plus a trailing empty `value=""` falling through to `url_project_override` / `client.project`).
    * **Unified `_get_table_or_view_names()` behavior:**
      * Explicit 1-part `schema="other_ds"` calls `client.list_tables(DatasetReference(catalog_project, "other_ds"), ...)` directly without calling `client.list_datasets()`, formatting results as `other_ds.tbl` when `default_dataset is None` and bare `tbl` when `default_dataset is not None`.
      * Explicit 2-part `schema="other_proj.other_ds"` calls `client.list_tables(DatasetReference("other_proj", "other_ds"), ...)` directly without calling `client.list_datasets()`.
      * Empty string `schema=""` falls back to `default_dataset`.
      * `NotFound` raised during direct `default_dataset` or explicit `schema` `list_tables()` iteration returns `[]`.
      * Explicit 1-part `schema="other_ds"` with `catalog_project=None` raises `ValueError` locally.
    * **`_table_reference()` compatibility & isolation:** Confirm 3-positional-argument compatibility for qualified 2-part and 3-part inputs, and verify a 1-part table name with `default_dataset=None` raises `ValueError("Could not determine dataset_id")` even when `dialect.dataset_id` is set.
  * **`tests/unit/test_catalog_functions.py`:**
    * Update `test__table_reference` to pass `default_dataset=faux_conn.connection._client.default_query_job_config.default_dataset` for the 1-part case `("t", None, "myproject.mydataset.t")` (keeping qualified cases exercising 3-positional-argument calls).
    * Update `test_has_table_without_default_dataset_raises_locally` to clear `client.default_query_job_config.default_dataset = None` alongside `faux_conn.dialect.dataset_id = None`.
  * **`tests/unit/test_view.py`:**
    * Update `test_view_definition` and `test_view_definition_without_default_dataset_raises_locally` to clear `client.default_query_job_config.default_dataset = None` alongside `faux_conn.dialect.dataset_id = None`.
    * Ensure `test_view_definition_user_supplied_client_project_resolution` (`falls_back_to_client_project` and `prefers_url_project_over_client_project`) and `test_view_definition_without_project_raises_locally` continue to pass unchanged.
  * **`tests/unit/test_engine.py`:**
    * Using `faux_conn` (avoiding ambient ADC under eager `create_engine()`), test `sqlalchemy.engine_from_config({"sqlalchemy.url": "bigquery://", "sqlalchemy.arraysize": "1000", "sqlalchemy.list_tables_page_size": "500"})`, asserting `type(engine.dialect.arraysize) is int` (`1000`), `type(engine.dialect.list_tables_page_size) is int` (`500`), `"0"` coerces to `0`, `DefaultDialect.engine_config_types` entries are preserved, and non-integer strings raise `ValueError`.

#### 3. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`docs/designs/live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), and [`docs/designs/README.md`](./README.md) (Modify in this PR at merge time)

* **Scope:** Baseline reference and design status updates.
* **Proposed Changes:**
  * In [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md):
    1. `Public SQLAlchemy API Surface` → `engine_from_config` row: replace the caveat stating `arraysize="1000"` stays `str` with `BigQueryDialect.engine_config_types` (`util.asint`) coercion for `arraysize` and `list_tables_page_size`.
    2. `Public SQLAlchemy API Surface` → `creator` row: remove the outdated clause claiming `_get_table_or_view_names()` and `get_schema_names()` lack `_get_table()`'s `client.project` fallback.
    3. `Phase 3: First Checkout (Lazy)` → Step 9 final bullet: update reflection description to live-client resolution via `_reflection_context()` / `_resolve_client_project_and_dataset()` (with the `1.x` `self._user_supplied_client` URL override).
    4. `Known Quirks, Silent Drops, and Telemetry`: delete the resolved `Unclosed reflection connections when passed an Engine` bullet.
    5. `Appendix: Tracked Source Files & Maintenance`: add `_reflection_context`, `_resolve_client_project_and_dataset`, and `BigQueryDialect.engine_config_types` to the `base.py` row and remove them from the introductory list of not-yet-implemented symbols.
  * Update `Status` from `Draft` to `Implemented` in `docs/designs/live-client-reflection-and-config-coercion.md` and `docs/designs/README.md`.

### Untouched Files

* [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — zero dependency changes.
* [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) and [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) — URL parsing and client factory logic unchanged.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream package changes.

### Verification Plan

**Prerequisites:** Sessions are defined in [`noxfile.py`](../../noxfile.py). `protobuf_implementation='upb'` selects the default `upb` protobuf backend; `unit-3.11` pins SQLAlchemy `1.4.41` via [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) while `unit-3.15` tests SQLAlchemy `2.x`, so removing `.coverage` first and running both sessions accumulates full branch coverage before `nox -s cover` (`branch = True`, `fail_under = 100`). `system-3.12` and `compliance` require `GOOGLE_APPLICATION_CREDENTIALS` with BigQuery dataset/table/job permissions in a test project.

Run from `packages/sqlalchemy-bigquery/`:

```bash
rm -f .coverage
nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
nox -s cover
nox -s lint lint_setup_py
```

When GCP credentials are available, also run `nox -s "system-3.12(test_type='system')"` and `nox -s compliance` and confirm passing.
