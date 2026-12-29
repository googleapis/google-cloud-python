# Live-Client Reflection, Checkout Cleanup, and `.ini` Scalar Coercion

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the reflection bugfixes and `.ini` configuration coercion ahead of the lazy connection lifecycle migration.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)

---

## Overview

[`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) has three defects in reflection and configuration loading that affect `1.x` users and will affect additional callers once connection options flow through flat `connect_args` (keyword arguments forwarded to `google.cloud.bigquery.dbapi.connect()` in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)):

1. **Unclosed `Engine` reflection checkouts:** Passing an `Engine` directly to dialect reflection entry points calls `connection.connect()` without closing the checked-out connection, leaking pooled connections until garbage collection.
2. **Reflection-vs-execution target mismatch:** Reflection reads URL-parsed `self.project_id` and `self.dataset_id` on `BigQueryDialect`, while query execution uses the live DB-API client (`connection.connection._client`). Callers supplying `connect_args={"client": my_client}` (or later overriding `project` or `default_dataset` via `connect_args`) can reflect a different project or dataset than queries execute against.
3. **Uncoerced `.ini` integer options in `engine_from_config()`:** `BigQueryDialect` does not extend `DefaultDialect.engine_config_types`, so loading `sqlalchemy.arraysize` or `sqlalchemy.list_tables_page_size` from an `.ini` file leaves both attributes as `str` instead of `int`.

This design specifies a non-breaking `1.19.x` PR in `sqlalchemy-bigquery` with no upstream dependency changes, deprecations, or new warnings:

* Centralize `Engine`-to-`Connection` checkout cleanup, client extraction, and reflection target resolution into one context manager (`BigQueryDialect._reflection_context()`), backed by a static client-extraction helper (`BigQueryDialect._resolve_client_project_and_dataset()`).
* Resolve reflection targets from `connection.connection._client`—keeping the catalog project separate from `default_dataset.project`—while preserving an atomic `1.x` URL override when `?user_supplied_client=true` is combined with an explicit URL host or dataset.
* Register `arraysize` and `list_tables_page_size` with `sqlalchemy.util.asint` in `BigQueryDialect.engine_config_types`.

> **Path coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** This PR can merge in either order relative to the `_core/` relocation. If the `_core/` relocation merges first, apply the `base.py` edits under `sqlalchemy_bigquery/_core/base.py` and adjust direct `base` imports in tests and tracked paths in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

---

## The Problem

* **Pooled connection leaks on direct `Engine` reflection:** Calling `BigQueryDialect` reflection methods directly with an `Engine` (`has_table()`, `get_columns()`, `get_table_comment()`, `get_view_definition()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`, or SQLAlchemy 1.4's `engine.has_table()`) executes `connection = connection.connect()` in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) without a `with` block or `close()`. SQLAlchemy's `inspect(engine)` is unaffected because `Inspector._operation_context()` checks out and closes its own `Connection` across `sqlalchemy>=1.4.41,<3.0.0`. Under `QueuePool` (especially with `pool_size=1, max_overflow=0`) or `NullPool`, leaked checkouts exhaust the pool or leave `BigQueryReadClient` channels open until garbage collection. `get_table_names()` and `get_view_names()` also duplicate `isinstance(connection, Engine)` checks before delegating to `_get_table_or_view_names()`.
* **Reflection-vs-execution target mismatch:** In `1.19.0`, standard engines eagerly construct a dialect-owned `bigquery.Client` during `create_connect_args()` and populate its `project` and `default_query_job_config` (`default_dataset` and `ConnectionProperty(key="dataset_project_id", ...)` via `create_job_config()`) from the URL. When a caller supplies `connect_args={"client": my_client}`—either with hostless `bigquery:///?user_supplied_client=true` (setting `self._user_supplied_client = True` to skip dialect client creation) or overriding the dialect client via SQLAlchemy's `connect_args` merge—query execution runs against `my_client`. Reflection diverges because `get_schema_names()` and `_get_table_or_view_names()` read `self.project_id` and `self.dataset_id` directly (lacking even `_get_table()`'s existing fallback to `client.project`), and `_table_reference()` falls back to `self.dataset_id` instead of `my_client.default_query_job_config.default_dataset`.
* **Uncoerced `.ini` integer dialect kwargs:** `sqlalchemy.engine_from_config({"sqlalchemy.url": "bigquery://", "sqlalchemy.arraysize": "1000", "sqlalchemy.list_tables_page_size": "500"})` forwards strings unchanged because `BigQueryDialect` inherits `DefaultDialect.engine_config_types` without registering `arraysize` or `list_tables_page_size`.

---

## Goals

* Close every `Engine`-initiated reflection checkout on normal return or exception while leaving caller-owned `Connection` instances open, and remove duplicate `isinstance(connection, Engine)` checks.
* Resolve reflection targets (`catalog_project`, `default_dataset`) from `connection.connection._client` so 1-part and 2-part lookups match BigQuery SQL rules, including cross-project `default_dataset` configurations.
* Preserve `1.19.0` backward compatibility when `?user_supplied_client=true` specifies a URL host or dataset, without mixing URL and client targets across project and dataset.
* Coerce `.ini` string values for `arraysize` and `list_tables_page_size` to `int` in `engine_from_config()`.
* Maintain 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

---

## Non-Goals

* Removing eager client creation in `create_engine()` or removing backfilling of `self.project_id` and `self.billing_project_id` from `client.project` when the URL omits a host — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` (which also stops `create_connect_args()` from calling `create_job_config()`, while retaining `create_job_config()` until Stage `2`).
* Changing `create_connect_args()`, `connect()`, `parse_url()`, or upstream `google.cloud.bigquery.dbapi.connect()`.
* Adding direct `list_tables()` lookup or 2-part `"project.dataset"` `schema` support to `get_table_names()` / `get_view_names()` — deferred to [Future Work](#future-work).
* Adding JSON or dict coercers to `engine_config_types` for `client_options` or `credentials_info`.
* Removing `?user_supplied_client=` or its `1.x` reflection URL override — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `2` (`2.0.0`).

---

## Critical User Journeys (CUJs)

### CUJ 1: Reflecting Directly With an `Engine` Under Bounded Pool Limits (`pool_size=1, max_overflow=0`)

* **Given:** A developer creates an engine with `pool_size=1, max_overflow=0`.
* **When:** The developer repeatedly invokes `BigQueryDialect` reflection methods directly with `engine` (both succeeding calls and calls that raise exceptions such as `NoSuchTableError` or `ValueError`).
* **Then:** Each `Engine`-initiated checkout closes before the reflection method returns (`engine.pool.checkedout() == 0`), preventing pool exhaustion; passing an existing `Connection` leaves the caller's connection open.

### CUJ 2: Reflecting Against a Caller-Supplied `bigquery.Client`

* **Given:** A caller constructs a `bigquery.Client` (`my_client`) configured with `project`, `default_query_job_config.default_dataset` (possibly in another project), or `ConnectionProperty(key="dataset_project_id", value=...)`, and creates an engine via `create_engine("bigquery:///?user_supplied_client=true", connect_args={"client": my_client})`.
* **When:** The caller runs `get_schema_names()`, `get_table_names()`, `get_view_names()`, or `Table("my_table", metadata, autoload_with=engine)`.
* **Then:** `get_schema_names()` and explicit 1-part `schema="other_ds"` lookups query `dataset_project_id` (or `my_client.project`), while unqualified references (`schema=None`) use `my_client.default_query_job_config.default_dataset`, matching BigQuery SQL's 1-part and 2-part lookup rules. *(The same live-client resolution also fixes reflection-vs-execution mismatches if a caller overrides a dialect client with `connect_args={"client": my_client}` without `?user_supplied_client=true`.)*

### CUJ 3: Configuring `arraysize` and `list_tables_page_size` in `.ini` Files

* **Given:** An Alembic or `configparser` configuration specifies `sqlalchemy.arraysize = 1000` and `sqlalchemy.list_tables_page_size = 500`.
* **When:** The caller loads the configuration via `sqlalchemy.engine_from_config()`.
* **Then:** SQLAlchemy coerces both values via `BigQueryDialect.engine_config_types` (`util.asint`) into `int` (`1000` and `500`), preventing type mismatches on `cursor.arraysize` or `client.list_tables(..., page_size=...)`.

---

## Technical Plan (Architecture)

### 1. Unified `_reflection_context` Context Manager

Add a context-manager method `_reflection_context(self, connection)` on `BigQueryDialect` in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py):

* When `connection` is an `Engine`, check out a `Connection` for the duration of the block and close it on normal return or exception. When `connection` is already a `Connection`, pass it through without closing it.
* Extract `client = conn.connection._client`, call `self._resolve_client_project_and_dataset(client)`, apply the temporary `1.x` URL override (when applicable), and yield `(client, catalog_project, default_dataset)`.
* Use `_reflection_context()` in the three shared reflection entry points:
  1. `_get_table()` (backing `has_table()`, `get_columns()`, `get_table_comment()`, and `get_view_definition()`)
  2. `get_schema_names()`
  3. `_get_table_or_view_names()` (backing `get_table_names()` and `get_view_names()`)
* Remove all existing `isinstance(connection, Engine)` checkout blocks from `_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`.

`_reflection_context()` centralizes checkout cleanup, client extraction, and target resolution in one helper method while isolating the temporary `self._user_supplied_client` override block for removal in `2.0.0`.

### 2. Live-Client Reflection Resolution (`BigQueryDialect._resolve_client_project_and_dataset`)

Add a 1-argument `@staticmethod` `BigQueryDialect._resolve_client_project_and_dataset(client)` returning `(catalog_project, default_dataset)`:

* Read `client.default_query_job_config` (`QueryJobConfig | None`).
* When `default_query_job_config` is present, extract `dataset_project_id` from its `connection_properties` (BigQuery REST v2 rejects duplicate `connectionProperties` keys remotely) and read `default_dataset` (`DatasetReference | None`).
* Resolve `catalog_project` as `dataset_project_id or client.project`—never deriving `catalog_project` from `default_dataset.project`, because BigQuery resolves 2-part references (`other_ds.tbl`) and dataset listings against `dataset_project_id or client.project` even when `default_dataset` resides in another project.

Standard URL engines without `?user_supplied_client=true` continue working unchanged because `create_connect_args()` and `create_job_config()` already populate `client.project`, `default_dataset`, and `dataset_project_id` on the dialect-owned client.

#### `1.x` `?user_supplied_client=true` Atomic URL Override Policy

Inside `_reflection_context()`, when `self._user_supplied_client` is `True` and the URL specified either a host (`self.project_id`) or a dataset (`self.dataset_id`), apply an atomic `1.19.0`-compatible override:

* Set `catalog_project` to `self.project_id` when set, otherwise keep the client-resolved `catalog_project` (preserving `_get_table()`'s existing `client.project` fallback on hostless dataset URLs such as `bigquery:///mydataset?user_supplied_client=true`).
* Set `default_dataset` to `DatasetReference(catalog_project, self.dataset_id)` when both `self.dataset_id` and `catalog_project` are non-empty, otherwise `None` (clearing any client `default_dataset` so host-only URLs or unresolved-project dataset URLs never mix URL and client targets).

Hostless, dataset-less `bigquery:///?user_supplied_client=true` and engines without `?user_supplied_client=true` skip this override block completely and resolve strictly from `client`. The override stays gated on `self._user_supplied_client` through Lifecycle Stage `1a` (`1.20.0`) and is deleted with `?user_supplied_client=` in Stage `2` (`2.0.0`).

#### Per-Method Reflection Mapping

* **`get_schema_names(connection, **kw)`:** Enters `_reflection_context()` and calls `client.list_datasets(catalog_project)`.
* **`_get_table(connection, table_name, schema=None)`:** Enters `_reflection_context()`, resolves `table_ref = self._table_reference(schema, table_name, catalog_project, default_dataset)`, and calls `client.get_table(table_ref)`, translating `NotFound` to `NoSuchTableError`.
* **`_table_reference(provided_schema_name, provided_table_name, catalog_project, default_dataset=None)`:**
  * Retains `default_dataset=None` for 3-positional-argument compatibility with direct qualified callers in [`tests/system/test_sqlalchemy_bigquery.py`](../../tests/system/test_sqlalchemy_bigquery.py) (`test_table_reference`, `test_invalid_table_reference`).
  * **Precedence:**
    * If `schema` or `table_name` specifies a project, use that project and only the explicitly provided dataset (never falling back to `default_dataset.dataset_id`).
    * Else if `schema` or `table_name` specifies a dataset (2-part reference), use `catalog_project` and that dataset.
    * Else (unqualified 1-part table name): if `default_dataset` is present, use `default_dataset.project` and `default_dataset.dataset_id`; if `default_dataset` is `None`, fall back `project_id` to `catalog_project` and leave `dataset_id` unset (never reading `self.dataset_id`).
  * Raises `ValueError` locally if the resolved `project_id` or `dataset_id` is empty or `None` (preserving the existing error messages, including catching a manually constructed `DatasetReference("", "ds")` via the `project_id` check).
* **`_get_table_or_view_names(connection, item_types, schema=None)`:**
  * Enters `_reflection_context()` and selects dataset targets before a single `list_tables()` / `except NotFound` loop:
    1. When `schema` is unset (`None` or `""`, preserving `1.19.0` falsy-schema fallback) and `default_dataset` is present: list tables directly in `[default_dataset]` without calling `client.list_datasets()`, supporting cross-project `default_dataset` values.
    2. Otherwise: stream datasets from `client.list_datasets(catalog_project)`, filtering by `schema == dataset.dataset_id` when `schema` is truthy.
  * Preserves the existing output-name formatting contract, switching its condition from `self.dataset_id is None` to `default_dataset is None`: `dataset_id.table_id` via the existing static helper `_build_formatted_table_id()` when `default_dataset is None`, and bare `table_id` when `default_dataset` is present.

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
* **Cons:** `BigQueryDialect` has only three reflection entry points, and all three also extract `conn.connection._client`, call `_resolve_client_project_and_dataset()`, and apply the temporary `1.x` `self._user_supplied_client` override. A checkout-only decorator leaves those three preludes duplicated across all three methods unless paired with a second helper.
* **Reason for Rejection:** A single context manager (`_reflection_context`) consolidates checkout cleanup, client extraction, target resolution, and the `1.x` override in one helper method.

### Alternative 3: Remove `1.x` URL Override Immediately (Live-Client-Only in `1.19.x`)

* **Pros:** Eliminates the temporary `self._user_supplied_client` branch immediately with no `2.0.0` cleanup needed.
* **Cons:** Breaks existing `1.x` callers passing `bigquery://data-project/mydataset?user_supplied_client=true` with a billing-project client (including `test_view_definition_user_supplied_client_project_resolution[prefers_url_project_over_client_project]` in [`tests/unit/test_view.py`](../../tests/unit/test_view.py)), violating `1.19.x` backward compatibility.
* **Reason for Rejection:** Keeping an atomic `1.x` override block gated strictly on `self._user_supplied_client` preserves `1.19.0` compatibility without affecting hostless `?user_supplied_client=true` or non-flag callers, and deletes cleanly in `2.0.0`.

### Alternative 4: Direct `DatasetReference.from_string()` Lookup for Explicit `schema` in `_get_table_or_view_names()`

* **Pros:** Avoids a project-wide `client.list_datasets()` scan when `schema` is specified, removes the project-level `bigquery.datasets.list` IAM requirement for explicit-schema listing, and enables 2-part `schema="other_proj.other_ds"` listing.
* **Cons:** Introduces a new public return-format contract for 2-part `schema` when `default_dataset is None` with no clear winner yet (3-part `"other_proj.other_ds.tbl"` breaks `MetaData.reflect(schema=...)`, bare `"tbl"` breaks consistency with 1-part `"ds.tbl"`, and `"other_ds.tbl"` drops the project), and exposes cross-version `DatasetReference.from_string()` parsing differences between `google-cloud-bigquery==3.20.1` and `3.x` HEAD (BigLake/Iceberg namespaces).
* **Reason for Rejection:** Deferred to [Future Work](#future-work) until a concrete user request clarifies the expected output-name format.

### Alternative 5: Coerce String `arraysize` / `list_tables_page_size` Inside `BigQueryDialect.__init__()`

* **Pros:** Would also coerce string values passed directly to `create_engine(..., arraysize="1000")`.
* **Cons:** Bypasses `DefaultDialect.engine_config_types` and adds string-to-integer coercion to `BigQueryDialect.__init__()`.
* **Reason for Rejection:** Registering both options in `BigQueryDialect.engine_config_types` with `util.asint` uses SQLAlchemy's declarative `.ini` coercion hook directly.

---

## Future Work

* **Direct `list_tables()` lookup and 2-part `"project.dataset"` `schema` support in `get_table_names()` / `get_view_names()`:** When a user requests cross-project `get_table_names(schema="other_proj.other_ds")` or dataset-scoped listing without `bigquery.datasets.list` IAM permissions, resolve the output-name contract when `default_dataset is None`—specifically choosing between `MetaData.reflect(schema=...)`-compatible bare `table_id` vs. 3-part `project.dataset.table`—and evaluate `DatasetReference.from_string()` behavior across supported `google-cloud-bigquery` versions.

---

## Non-Functional Requirements

* **Compatibility & Rollback:** Compatible with Python `>=3.11` and `sqlalchemy>=1.4.41,<3.0.0`, with no dependency changes and `1.x` backward compatibility for `?user_supplied_client=true` URLs. Rollback is a single-PR `git revert`.
* **Resource Management:** Closes every `Engine`-initiated reflection checkout before returning, even when BigQuery raises `NotFound` or another exception; never closes caller-owned `Connection` instances.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`nox -s cover`) across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and pass `nox -s lint lint_setup_py`.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| `.ini` coercion failure modes (`util.asint`) | Empty (`""`) or non-numeric strings in `.ini` files raise `ValueError`; direct Python `create_engine(..., arraysize="1000")` is not coerced; `"0"` coerces to `0` (`arraysize=0` skips `cursor.arraysize` per [`test_engine.py`](../../tests/unit/test_engine.py), while `list_tables_page_size <= 0` is forwarded and rejected remotely by BigQuery REST v2). | Matches SQLAlchemy's `util.asint` and existing `BigQueryDialect` behavior. No custom runtime validators added. |
| `catalog_project is None` behavior across reflection methods | `_table_reference()` raises `ValueError` locally, whereas `get_schema_names()` and `_get_table_or_view_names()` pass `None` to `bigquery.Client.list_datasets(None)`, which uses client defaults or fails remotely. | Documented as a residual limit rather than adding client-side guards that alter pre-existing `bigquery.Client.list_datasets(None)` behavior. |
| Client attribute requirements (`._client`, `.default_query_job_config`) | Reflection assumes `connection.connection._client` exists (pre-existing) and now reads `client.default_query_job_config` directly; lightweight custom `creator=` clients or test doubles omitting `.default_query_job_config` raise `AttributeError`. | Intentional contract matching real `google.cloud.bigquery.Client` without adding untestable `getattr` branches under 100% branch coverage. |
| `1.x` `?user_supplied_client=true` URL host/dataset precedence | Callers passing an explicit URL host or dataset alongside `?user_supplied_client=true` continue reflecting that URL host/dataset (matching `1.19.0`) until `2.0.0`. | Callers requiring live-client reflection in `1.19.x` should use hostless `bigquery:///?user_supplied_client=true` (and migrate to bare `bigquery://` in `1.20.0+`; omitting `?user_supplied_client=true` on a host/dataset URL triggers eager Application Default Credentials in `1.19.x`, `ClientOptionConflictFutureWarning` in `1.20.0`, and `ValueError` in `2.0.0`). |
| Explicit `schema` listing RPC, IAM, and 2-part limit | Passing `schema="other_ds"` to `get_table_names()` or `get_view_names()` still calls `client.list_datasets(catalog_project)` (requiring `bigquery.datasets.list` IAM) and returns `[]` for 2-part `"other_proj.other_ds"`. | Preserves `1.19.0` behavior; tracked in [Future Work](#future-work). |
| Security and IAM boundaries | No new credential, authentication, or secret-handling surface is introduced; reflection uses the caller's existing client credentials. | Direct `list_tables()` when `schema` is unset and `default_dataset` is configured drops the unnecessary project-level `bigquery.datasets.list` call on that path. |
| Scalability and RPC limits | Listing tables or views when both `schema` and `default_dataset` are unset performs `1 + N` RPCs (`list_datasets` + one `list_tables` per dataset); passing an `Engine` directly incurs a pool checkout per call. | Configuring `default_dataset` reduces unqualified listing to 1 RPC; callers issuing multiple reflection calls should reuse a `Connection` or `Inspector`. |
| Path shift if `_core/` relocation merges first | `sqlalchemy_bigquery/base.py` moves to `sqlalchemy_bigquery/_core/base.py`. | Mechanical path adjustment across `base.py`, test imports, and design doc path references; no logic changes. |

---

## Additional Resources

* **Lifecycle roadmap:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — Stage `2` (`2.0.0`) removes `?user_supplied_client=` and the `1.x` URL override in `_reflection_context()`.
* **Sibling dialect comparison:** [`sqlalchemy-spanner`](../../../sqlalchemy-spanner/google/cloud/sqlalchemy_spanner/sqlalchemy_spanner.py) (`@engine_to_connection`).
* **Current source and tests:** [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`tests/unit/conftest.py`](../../tests/unit/conftest.py), [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`tests/unit/test_catalog_functions.py`](../../tests/unit/test_catalog_functions.py), [`tests/unit/test_view.py`](../../tests/unit/test_view.py), [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py), [`tests/system/test_sqlalchemy_bigquery.py`](../../tests/system/test_sqlalchemy_bigquery.py), [`noxfile.py`](../../noxfile.py).

---

## Detailed Implementation Plan

### Execution Phases & Checkpoints

* **Phase 1 (Code & Unit Tests — Items 1 and 2 together):** Apply `base.py` edits alongside the test double and unit-test updates (existing `mock_bigquery_client` tests fail until `default_query_job_config` is initialized to `None` because unset `autospec` attributes return truthy `MagicMock`s, and `test_catalog_functions.py` / `test_view.py` clear only `dialect.dataset_id`). **Checkpoint:** Run the unit, 100% branch-coverage, and lint commands in [Verification Plan](#verification-plan).
* **Phase 2 (Design Baseline & Status Docs — Item 3 in this PR at merge time):** Update baseline references in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and set status to `Implemented` in this document and [`docs/designs/README.md`](./README.md). **Checkpoint:** Run `nox -s docs` and confirm `find docs/_build/html -iname '*design*'` produces no output.

### Target Files to Modify

*(If the `_core/` relocation merges first, adjust paths per the coordination note in [Overview](#overview).)*

#### 1. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Scope:** Reflection checkout cleanup, live-client resolution, unified `default_dataset` listing, and `.ini` scalar coercion.
* **Proposed Changes:**
  * **Imports:** Add `import contextlib` and `from google.cloud.bigquery.dataset import DatasetReference`.
  * **`BigQueryDialect._resolve_client_project_and_dataset(client)` (`@staticmethod`):**
    ```python
    @staticmethod
    def _resolve_client_project_and_dataset(client):
        job_config = client.default_query_job_config
        dataset_project_id = None
        default_dataset = None
        if job_config is not None:
            for prop in job_config.connection_properties:
                if prop.key == "dataset_project_id":
                    dataset_project_id = prop.value
            default_dataset = job_config.default_dataset
        return dataset_project_id or client.project, default_dataset
    ```
  * **`BigQueryDialect._reflection_context(self, connection)` (`@contextlib.contextmanager`):**
    ```python
    @contextlib.contextmanager
    def _reflection_context(self, connection):
        cm = (
            connection.connect()
            if isinstance(connection, Engine)
            else contextlib.nullcontext(connection)
        )
        with cm as conn:
            client = conn.connection._client
            catalog_project, default_dataset = (
                self._resolve_client_project_and_dataset(client)
            )
            if self._user_supplied_client and (self.project_id or self.dataset_id):
                catalog_project = self.project_id or catalog_project
                default_dataset = (
                    DatasetReference(catalog_project, self.dataset_id)
                    if self.dataset_id and catalog_project
                    else None
                )
            yield client, catalog_project, default_dataset
    ```
  * **Reflection entry points (`_get_table()`, `get_schema_names()`, `get_table_names()`, `get_view_names()`, `_get_table_or_view_names()`):**
    * Remove all four existing `if isinstance(connection, Engine): connection = connection.connect()` blocks (in `_get_table()`, `get_schema_names()`, `get_table_names()`, and `get_view_names()`).
    * Wrap `_get_table()`, `get_schema_names()`, and `_get_table_or_view_names()` in `with self._reflection_context(connection) as (client, catalog_project, default_dataset):`.
    * In `_get_table_or_view_names()`, switch the formatter check from `self.dataset_id is None` to `default_dataset is None`, and build `dataset_refs` once before the shared `try: client.list_tables(dataset_ref, page_size=self.list_tables_page_size) ... except google.api_core.exceptions.NotFound: pass` loop:
      ```python
      if not schema and default_dataset is not None:
          dataset_refs = [default_dataset]
      else:
          dataset_refs = (
              dataset.reference
              for dataset in client.list_datasets(catalog_project)
              if not schema or schema == dataset.dataset_id
          )
      ```
  * **`_table_reference(self, provided_schema_name, provided_table_name, catalog_project, default_dataset=None)`:**
    Replace the `project_id` / `dataset_id` assignment lines with:
    ```python
    project_id = project_id_from_schema or project_id_from_table
    dataset_id = dataset_id_from_schema or dataset_id_from_table
    if not project_id and not dataset_id and default_dataset is not None:
        project_id = default_dataset.project
        dataset_id = default_dataset.dataset_id
    else:
        project_id = project_id or catalog_project
    ```
  * **`.ini` coercion:** Add `BigQueryDialect.engine_config_types` per [§3](#3-ini-scalar-coercion-bigquerydialectengine_config_types).

#### 2. [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), [`tests/unit/test_catalog_functions.py`](../../tests/unit/test_catalog_functions.py), [`tests/unit/test_view.py`](../../tests/unit/test_view.py), and [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Scope:** Test double fix and unit tests at 100% branch coverage.
* **Proposed Changes:**
  * **`tests/unit/fauxdbi.py`:**
    * Store `self.default_query_job_config = default_query_job_config` in `FauxClient.__init__()` (which already accepts `default_query_job_config=None` in its signature). Because `fauxdbi.Connection` does not implement `.close()`, `NullPool` checkout-cleanup tests use `mock_connection` from [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), which wraps a real `dbapi.Connection`.
  * **`tests/unit/test_sqlalchemy_bigquery.py`:**
    * **Fixture setup:** On `mock_bigquery_client`, initialize `default_query_job_config = None` and `project = "some-project-id"` (matching `dataset_item()` and `table_item()`).
    * **Checkout cleanup:** Use `mock_connection` (not `engine_under_test`, which creates a fixed default `QueuePool` engine) to test both `sqlalchemy.create_engine("bigquery://", pool_size=1, max_overflow=0)` and `sqlalchemy.create_engine("bigquery://", poolclass=sqlalchemy.pool.NullPool)` across all seven direct dialect reflection calls (`has_table`, `get_columns`, `get_table_comment`, `get_view_definition`, `get_schema_names`, `get_table_names`, `get_view_names`, including keyword `connection=engine`):
      * On `QueuePool(pool_size=1, max_overflow=0)`: assert `engine.pool.checkedout() == 0` across sequential normal calls (passing `"ds.tbl"` or `schema="ds"` to `_get_table()` wrappers) and raised exceptions (`NotFound` → `NoSuchTableError` for `get_columns`/`get_table_comment`/`get_view_definition`; invalid schema `"a.b.c"` → `ValueError` for `has_table`; `NotFound`/error on `list_datasets()` for `get_schema_names`/`get_table_names`/`get_view_names`).
      * On `NullPool`: attach SQLAlchemy `"checkout"` and `"close"` pool event listeners (or spy on `google.cloud.bigquery.dbapi.Connection.close`) and assert one close per reflection call on both normal returns and raised exceptions.
      * Passing an open `Connection` to those reflection methods leaves `not conn.closed`.
    * **Live-client and `1.x` override precedence (omitting `mock_connection` and `faux_conn`):** Pass `connect_args={"client": my_client, "prefer_bqstorage_client": False}` using `mock.create_autospec(bigquery.Client, instance=True)` (monkeypatching `sqlalchemy_bigquery._helpers.create_bigquery_client` for the non-`?user_supplied_client=true` engine so real `create_connect_args()` populates `dialect.project_id` and `dialect.dataset_id` without Application Default Credentials):
      * `create_engine("bigquery://url-project/url_dataset", connect_args={"client": my_client, ...})` (without `?user_supplied_client=true`) resolves solely from `my_client`.
      * Hostless `bigquery:///?user_supplied_client=true` with a cross-project `default_dataset` (`catalog_project != default_dataset.project`): `get_schema_names()` and `get_table_names(schema="other_ds")` query `catalog_project` (returning both `dataset_item("other_ds")` and `dataset_item("ignored_ds")` from `list_datasets()` to cover the filter-skip branch); `get_table_names()` lists `default_dataset` directly without calling `list_datasets()`; and `has_table()` / `_table_reference()` resolve 1-part names against `default_dataset.project`, 2-part names against `catalog_project`, and 3-part names against the explicit project.
      * `bigquery://url-project/url_dataset?user_supplied_client=true` overrides both `my_client.project` (including `dataset_project_id`) and `my_client.default_query_job_config.default_dataset`; host-only `bigquery://url-project?user_supplied_client=true` overrides `catalog_project` and clears `default_dataset` to `None`.
      * `connection_properties` containing both a non-`dataset_project_id` entry (`ConnectionProperty(key="time_zone", value="UTC")`) and `ConnectionProperty(key="dataset_project_id", value="prop-project")` extracts `"prop-project"`, and an empty `value=""` falls back to `client.project`.
    * **Table/view listing edge cases:** Verify `schema=""` falls back to `default_dataset`, `NotFound` raised by `list_tables()` on `default_dataset` returns `[]`, and explicit `schema="other_ds"` formats results as `"other_ds.tbl"` when `default_dataset is None` and `"tbl"` when `default_dataset` is set.
    * **`_table_reference()` edge cases:** Verify 3-positional-argument compatibility for qualified 2-part and 3-part inputs, verify an explicit project with empty dataset (`schema="proj."`, `table="t"`) does not fall back to `default_dataset.dataset_id`, and verify a 1-part table name with `default_dataset=None` raises `ValueError("Could not determine dataset_id")` even when `dialect.dataset_id` is set.
  * **`tests/unit/test_catalog_functions.py`:**
    * Update `test__table_reference` to pass `default_dataset=faux_conn.connection._client.default_query_job_config.default_dataset` for the 1-part `(table, schema, expect)` case `("t", None, "myproject.mydataset.t")` (leaving qualified cases as 3-positional-argument calls).
    * Update `test_has_table_without_default_dataset_raises_locally` to clear `client.default_query_job_config.default_dataset = None` alongside `faux_conn.dialect.dataset_id = None`.
  * **`tests/unit/test_view.py`:**
    * Update `test_view_definition` and `test_view_definition_without_default_dataset_raises_locally` to clear `client.default_query_job_config.default_dataset = None` alongside `faux_conn.dialect.dataset_id = None`.
    * Regression verification: confirm `test_view_definition_user_supplied_client_project_resolution` (`falls_back_to_client_project` and `prefers_url_project_over_client_project`) and `test_view_definition_without_project_raises_locally` pass without modification.
  * **`tests/unit/test_engine.py`:**
    * Using [`faux_conn`](../../tests/unit/conftest.py) (which patches client creation to avoid implicit Application Default Credentials lookup under eager `create_engine()`), call `sqlalchemy.engine_from_config({"sqlalchemy.url": "bigquery://", "sqlalchemy.arraysize": "1000", "sqlalchemy.list_tables_page_size": "500"})` and assert:
      * `engine.dialect.arraysize == 1000` with `type(engine.dialect.arraysize) is int`, and `engine.dialect.list_tables_page_size == 500` with `type(engine.dialect.list_tables_page_size) is int`.
      * `"0"` coerces to `0` (`int`).
      * `DefaultDialect.engine_config_types.items() <= BigQueryDialect.engine_config_types.items()`.
      * Empty (`""`) and non-integer strings for either option raise `ValueError`.

#### 3. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`docs/designs/live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), and [`docs/designs/README.md`](./README.md) (Modify)

* **Scope:** Baseline reference and design status updates (Phase 2).
* **Proposed Changes:**
  * In [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md):
    1. `Public SQLAlchemy API Surface` → `engine_from_config` row: update to document `BigQueryDialect.engine_config_types` (`util.asint`) coercion for `arraysize` and `list_tables_page_size`.
    2. `Public SQLAlchemy API Surface` → `creator` row: remove the outdated clause stating `_get_table_or_view_names()` and `get_schema_names()` lack `_get_table()`'s `client.project` fallback.
    3. `Parameter & Precedence Reference` → `Connection and Client Parameters` table: update `arraysize` and `list_tables_page_size` to include `.ini` coercion via `engine_config_types`, and note on `project_id` / `dataset_id` that reflection reads them only under `?user_supplied_client=true`.
    4. `Phase 3: First Checkout (Lazy)` → Step 9 final bullet: update to document live-client reflection via `_reflection_context()` and `_resolve_client_project_and_dataset()` (with the atomic `1.x` `self._user_supplied_client` URL override).
    5. `Known Quirks, Silent Drops, and Telemetry`: delete the resolved `Unclosed reflection connections when passed an Engine` bullet.
    6. `Appendix: Tracked Source Files & Maintenance`: add `BigQueryDialect._reflection_context`, `BigQueryDialect._resolve_client_project_and_dataset`, and `BigQueryDialect.engine_config_types` to the `base.py` row and remove them from the introductory list of not-yet-implemented symbols.
  * Update `Status` from `Draft` to `Implemented` in `docs/designs/live-client-reflection-and-config-coercion.md` and `docs/designs/README.md`.

### Untouched Files

* [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — no dependency changes.
* [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) and [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) — URL parsing and client factory logic unchanged.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream package changes.

### Verification Plan

**Prerequisites:** Sessions are defined in [`noxfile.py`](../../noxfile.py). `protobuf_implementation='upb'` selects the default protobuf backend; `unit-3.11` pins SQLAlchemy `1.4.41` via [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) while `unit-3.15` tests SQLAlchemy `2.x`, so removing `.coverage` first and running both sessions accumulates combined branch coverage before `nox -s cover` (`branch = True`, `fail_under = 100`). `system-3.12` and `compliance` require `GOOGLE_APPLICATION_CREDENTIALS` with BigQuery dataset, table, and job permissions in a test project.

Run from `packages/sqlalchemy-bigquery/`:

```bash
rm -f .coverage
nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
nox -s cover
nox -s lint lint_setup_py
```

When `GOOGLE_APPLICATION_CREDENTIALS` is configured, run `nox -s "system-3.12(test_type='system')"` and `nox -s compliance`, and verify both sessions pass.
