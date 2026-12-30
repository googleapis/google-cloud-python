# `ParsedURL` Refactor for `parse_url()`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the `parse_url()` internal refactor ahead of downstream lifecycle and OAuth scope changes.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Roadmap:** Milestone `SQB-2` (`1.M1`) in [`2.0-roadmap.md`](./2.0-roadmap.md).
* **Direct Dependencies:** `SQB-1` ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)).

---

## Overview

`sqlalchemy_bigquery/_core/parse_url.py` translates a SQLAlchemy `URL` into connection parameters and an optional BigQuery `QueryJobConfig`. Currently, `parse_url(url)` returns an unnamed 9-tuple across three duplicated return paths, copies `url.query` into a mutable `dict` and mutates the copy via `.pop()`, and returns an empty `QueryJobConfig()` when `dataset_id` is set or when unrecognized query keys remain in the copy.

This design specifies a standalone internal refactor PR (`SQB-2`, `1.M1`) with no dependency lower-bound changes, no new user-facing URL parameters, no new warnings, and no change to eager client creation in `create_engine()` or `dbapi.connect()`. It replaces the 9-tuple with a keyword-only, frozen 9-field `ParsedURL` dataclass (excluding `credentials_base64` from `repr()`), reads `url.query` directly without copying or mutating it, and constructs `QueryJobConfig` only when recognized job-config query keys are parsed.

This refactor is split out of `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)) primarily to reduce PR review size: migrating `parse_url()` and its test suite off positional 9-tuple unpacking and indexing can be reviewed independently while upstream `google-cloud-bigquery` `gcb-3.M1` gates `SQB-5`'s migration to `cparams`, the flat keyword dictionary returned by `create_connect_args()` for `dbapi.connect()`. It builds directly on the `_core/` package layout introduced by `SQB-1` ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)).

---

## The Problem

The current `parse_url()` implementation has four issues:

* **Positional 9-tuple interface:** `parse_url()` returns `(project_id, location, dataset_id, arraysize, credentials_path, credentials_base64, job_config, list_tables_page_size, user_supplied_client)`. It already expanded from 8 to 9 elements in `1.5.0` ([`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474)), and unit tests unpack it positionally or index into it (`parse_url(url)[6]`). Adding or removing fields breaks fixed-length tuple unpacking, and inserting or reordering fields breaks positional indices.
* **Duplicated three-return control flow and unnecessary query-dict copying:** `parse_url()` copies `url.query` into a mutable `dict` and pops its six non-config keys only to support a two-branch early-return check on whether the copy is empty, plus a third tuple return at the bottom.
* **Obsolete and empty `QueryJobConfig()` returns:** `parse_url()` instantiates and returns an empty `QueryJobConfig()` in two cases where no `QueryJobConfig` query options were specified:
  1. When `dataset_id` is set and no `QueryJobConfig` query keys are present — a legacy behavior no longer required by `BigQueryDialect.create_job_config()` in `sqlalchemy_bigquery/_core/base.py`.
  2. When unrecognized query keys remain in the copied query dict (for example, `bigquery:///?unknown=1` or `bigquery://proj?location=US&unknown=1`), because `parse_url()` constructs `QueryJobConfig()` whenever the copy is still non-empty.
* **Internal-only module boundary to preserve:** `SQB-1` ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)) relocates `parse_url.py` under `sqlalchemy_bigquery/_core/parse_url.py` with a one-line internal-only module docstring; `SQB-2` must preserve that docstring and internal boundary (absent from `sqlalchemy_bigquery.__all__`, excluded from public documentation, and with no callers elsewhere in the `googleapis/google-cloud-python` monorepo).

---

## Goals

* Replace `parse_url()`'s positional 9-tuple return value with a `@dataclass(frozen=True, kw_only=True)` named `ParsedURL` with default values on all 9 fields, excluding `credentials_base64` from `repr()`.
* Preserve the one-line internal-only module docstring on `sqlalchemy_bigquery/_core/parse_url.py` added by `SQB-1` ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)).
* Keep `sqlalchemy_bigquery/_core/parse_url.py` free of network I/O, filesystem I/O, warnings, circular imports, and copying or mutating `url.query`.
* Construct `QueryJobConfig` only when at least one recognized `QueryJobConfig` query parameter is present, returning `job_config=None` otherwise (including dataset-only URLs and URLs with unrecognized query keys) while preserving existing `ValueError` and `NotImplementedError` messages.
* Update `BigQueryDialect.create_connect_args()` in `sqlalchemy_bigquery/_core/base.py`, [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), and [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), maintaining 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

---

## Non-Goals

* Adding unconsumed `ParsedURL` metadata fields — owned by `SQB-5` in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).
* Adding new URL query parameters, replacing `job_config` with flat `cparams` mappings, emitting deprecation or unknown-key warnings, or rejecting unrecognized URL query keys — owned by `SQB-5` and `SQB-6` in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* Rejecting repeated query keys (`tuple` values) on URL parameters, or validating `url.username`, `url.password`, or `url.port` — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).
* Changing eager client and credential construction in `create_engine()` / `BigQueryDialect.create_connect_args()`, or changing `BigQueryDialect.create_job_config()`, `BigQueryDialect.connect()`, or `dbapi.connect()`.
* Changing dependency lower bounds (`google-cloud-bigquery`, `google-api-core`).

---

## Critical User Journeys (CUJs)

### CUJ 1: Existing `create_engine()` Callers Observe No Breaking Changes

* **Given:** An existing `sqlalchemy-bigquery` `1.x` user calls `create_engine("bigquery://...")` with any URL containing recognized parameters (host, dataset, credentials, `location`, `arraysize`, `list_tables_page_size`, `user_supplied_client`, or any of the 11 supported `QueryJobConfig` query parameters).
* **When:** The user upgrades to the `1.M1` release containing this refactor.
* **Then:** Engine creation, `QueryJobConfig` construction, reflection, and query execution behave identically, with no new warnings or dependency upgrades required. *(For the `client.default_query_job_config` behavior change on URLs with unrecognized query keys and no recognized `QueryJobConfig` keys, see [Risks and Limits](#risks-and-limits).)*

### CUJ 2: Contributors Extend `ParsedURL` Without Positional Unpacking Updates

* **Given:** A contributor implements downstream changes in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) or [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* **When:** The contributor adds fields with default values to `ParsedURL` or replaces `job_config`.
* **Then:** Existing callers and `job_config=None` unit tests that rely on named attributes or whole-object equality (`== ParsedURL(...)`) continue to pass without positional unpacking or index updates.

---

## Technical Plan (Architecture)

### 1. Frozen `ParsedURL` Contract

Define `ParsedURL` in `sqlalchemy_bigquery/_core/parse_url.py` using `@dataclass(frozen=True, kw_only=True)` with default values on all 9 fields:

```python
@dataclass(frozen=True, kw_only=True)
class ParsedURL:
    project_id: str | None = None
    location: str | None = None
    dataset_id: str | None = None
    arraysize: int | None = None
    credentials_path: str | None = None
    credentials_base64: str | None = field(default=None, repr=False)
    job_config: QueryJobConfig | None = None
    list_tables_page_size: int | None = None
    user_supplied_client: bool = False
```

* **Visibility and side-effect boundary:** Preserve the one-line internal-only module docstring added by `SQB-1` ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)). Keep `sqlalchemy_bigquery/_core/parse_url.py` free of network I/O, filesystem I/O, `warnings.warn()` calls, and circular imports.
* **Immutability, keyword-only construction, and `repr()` omission:** `frozen=True` prevents field reassignment after parsing (`FrozenInstanceError`), `kw_only=True` prevents positional construction so callers and tests cannot depend on field order, and `@dataclass` objects are non-iterable so positional unpacking raises `TypeError`. Setting `repr=False` on `credentials_base64` omits the base64-encoded service account key JSON from `repr(parsed)` and `str(parsed)` (complementing `_CredentialsHidingURL` in `sqlalchemy_bigquery/_core/base.py`, which masks `credentials_base64` on `engine.url`).
* **Shallow immutability caveat:** While `job_config` holds a `QueryJobConfig` instance, `ParsedURL` is shallowly frozen: `BigQueryDialect.create_job_config()` mutates a non-`None` `job_config` in place to attach `default_dataset` or `connection_properties`, and `QueryJobConfig` uses object identity equality, so two `ParsedURL` instances holding distinct `QueryJobConfig` objects compare unequal under `==`. This limitation is removed when `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)) replaces `job_config` with flat parameter mappings.

### 2. Read-Only Query Parsing and Conditional `QueryJobConfig` Construction

* **Read-only query access:** Read `url.query` directly without copying it or popping keys. Preserve all existing parameter parsing rules, `ValueError` messages (for invalid values and disallowed keys), and `NotImplementedError` messages (for unimplemented keys).
* **Conditional `QueryJobConfig` construction and `create_job_config()` data flow:** Instantiate `QueryJobConfig` only when at least one of the 11 supported `QueryJobConfig` query keys is parsed; otherwise return `job_config=None`.
  * In `BigQueryDialect.create_connect_args()` (`sqlalchemy_bigquery/_core/base.py`), if `parsed.user_supplied_client` is `True`, the method returns `([], {})` early without creating a client or calling `create_job_config()`. Otherwise, it creates the `bigquery.Client`, populates dialect attributes (`dataset_id`, `project_id`, and `billing_project_id`, passed via `create_engine(..., billing_project_id=...)` or defaulting to `project_id` / `client.project`), and assigns `client.default_query_job_config` from `self.create_job_config(parsed.job_config)`.
  * `BigQueryDialect.create_job_config()` (`sqlalchemy_bigquery/_core/base.py`) instantiates a `QueryJobConfig` whenever a default dataset or cross-project billing override (`project_id != billing_project_id`) requires attaching `default_dataset` or `connection_properties`, and passes `parsed.job_config` through unchanged otherwise. Returning `job_config=None` from `parse_url()` for dataset-only URLs therefore leaves `client.default_query_job_config` unchanged for `create_engine()` callers.

#### Behavior Matrix

| URL example | `dataset_id` | `job_config` | `user_supplied_client` |
| :--- | :--- | :--- | :--- |
| `bigquery:///?location=US` | `None` | `None` | `False` |
| `bigquery:///ds` | `"ds"` | `None` | `False` |
| `bigquery:///ds?user_supplied_client=true`[^1] | `"ds"` | `None` | `True` |
| `bigquery:///?unknown=1` | `None` | `None` | `False` |
| `bigquery://proj/ds?unknown=1` | `"ds"` | `None` | `False` |
| `bigquery://proj/ds?priority=BATCH&foo=1` | `"ds"` | `QueryJobConfig(priority="BATCH")` | `False` |

[^1]: When `user_supplied_client` is `True`, `BigQueryDialect.create_connect_args()` returns `([], {})` early without calling `create_job_config()`.

### 3. Single Call-Site Update and Integration Verification

* **`BigQueryDialect.create_connect_args()` (`sqlalchemy_bigquery/_core/base.py`):** Replace 9-tuple unpacking with `parsed = parse_url(url)` and read the 9 named attributes on `parsed`.
* **Dialect-level verification ([`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py)):** Because dataset-only URLs now return `job_config=None` and `create_job_config()` uses a short-circuit `or`, add targeted `create_connect_args()` unit tests verifying both forwarding a non-`None` `parsed.job_config` and returning `client.default_query_job_config is None` for unknown-key URLs without `dataset_id`.

---

## Alternatives Considered

### Alternative 1: Keep Returning a Positional Tuple

* **Pros:** No separate refactor PR before `SQB-5`; existing `test_parse_url.py` unpacking stays untouched until `SQB-5`.
* **Cons:** Every field addition or removal in downstream milestones breaks fixed-length tuple unpacking, and inserting or reordering fields breaks positional indices (`parse_url(url)[6]`).
* **Reason for Rejection:** A keyword-only frozen dataclass removes positional unpacking fragility for downstream designs.

### Alternative 2: Use `typing.NamedTuple`

* **Pros:** Supports named attribute access (`parsed.project_id`) while preserving positional indexing (`parsed[6]`) and slicing (`parsed[:9]`) as long as field count stays 9.
* **Cons:** Appending new fields in downstream milestones breaks 9-tuple unpacking (`ValueError: too many values to unpack (expected 9)`). `NamedTuple` also does not support `field(repr=False)`, so excluding `credentials_base64` from `repr()` requires a custom `__repr__` method.
* **Reason for Rejection:** `sqlalchemy_bigquery._core.parse_url` is a private internal module (see [The Problem](#the-problem)), so preserving positional indexing does not justify giving up `field(repr=False)` or constraining how `SQB-5` and `SQB-6` add, remove, or reorder fields.

### Alternative 3: Fold `ParsedURL` Into `SQB-5` (`engine-and-connection-lifecycle.md`)

* **Pros:** Introduces `ParsedURL` once in its `SQB-5` flat-parameter, deeply immutable form; avoids modifying `sqlalchemy_bigquery/_core/parse_url.py`, `sqlalchemy_bigquery/_core/base.py`, and `test_parse_url.py` twice, and avoids shipping a temporary `job_config` field in `1.M1`.
* **Cons:** `SQB-5` is gated on publishing upstream `google-cloud-bigquery` `gcb-3.M1` and already modifies packaging, dialect lifecycle, test fixtures, docs, and multiple test suites. Folding the 9-tuple-to-`ParsedURL` migration into `SQB-5` increases the `SQB-5` PR diff across `sqlalchemy_bigquery/_core/parse_url.py` and `test_parse_url.py`.
* **Reason for Rejection:** Splitting this PR out is a PR-review-size and schedule trade-off: reviewers can approve the return-type and test migration independently while `gcb-3.M1` gates `SQB-5`, accepting a second edit to `sqlalchemy_bigquery/_core/parse_url.py`, `sqlalchemy_bigquery/_core/base.py`, and `test_parse_url.py` in `SQB-5`.

### Alternative 4: Pre-Stage Unconsumed Downstream Metadata Fields in `1.M1`

* **Pros:** Avoids a second `ParsedURL` schema edit when `SQB-5` adds metadata fields.
* **Cons:** Adds unconsumed fields along with dead parsing and test code in `1.M1` before runtime consumers exist.
* **Reason for Rejection:** Because every `ParsedURL` field has a default value, downstream milestones can add metadata fields when consumed without breaking existing callers or `job_config=None` unit tests.

### Alternative 5: Preserve the Legacy `dataset_id -> QueryJobConfig()` Return in `parse_url()`

* **Pros:** Avoids updating the dataset-only `job_config` assertions in `tests/unit/test_parse_url.py`.
* **Cons:** Preserves redundant `dataset_id` handling that `BigQueryDialect.create_job_config()` no longer requires (see [Technical Plan §2](#2-read-only-query-parsing-and-conditional-queryjobconfig-construction)) and requires an extra branch and branch-coverage test inside `parse_url()`.
* **Reason for Rejection:** `tests/unit/test_parse_url.py` is already modified in this PR, and dropping the legacy branch leaves `parse_url()` with one rule: construct `QueryJobConfig` only when a recognized `QueryJobConfig` query key is present.

---

## Non-Functional Requirements

* **Security and Privacy:** Exclude `credentials_base64` from `repr(parsed)` and `str(parsed)` via `field(default=None, repr=False)` so formatting or logging a `ParsedURL` omits the base64-encoded service account key JSON.
* **Side-Effect Boundary:** Keep `parse_url()` in-memory without network I/O, filesystem I/O, `warnings.warn()` calls, or copying or mutating `url.query`.
* **Compatibility and Rollback:** Maintain compatibility with `python_requires=">=3.11"` and `sqlalchemy>=1.4.41,<3.0.0`, with no dependency lower-bound changes. Reversible with a single `git revert`.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`nox -s cover`) across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and pass `nox -s lint lint_setup_py`.

---

## Risks and Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| Undocumented external callers unpacking or indexing `parse_url()` | Raises `TypeError` after this PR merges. | `parse_url` is an undocumented internal module (see [The Problem](#the-problem)) and is marked internal via its module docstring. |
| `client.default_query_job_config` change on URLs with unrecognized query keys and no recognized `QueryJobConfig` keys when `dataset_id is None` and `project_id == billing_project_id` (including `bigquery://proj?unknown=1`, `bigquery:///?unknown=1`, and mixed non-config URLs such as `bigquery://proj?location=US&unknown=1`) | `client.default_query_job_config` changes from an empty `QueryJobConfig()` to `None` (cross-project host URLs where `url.host != billing_project_id` and all dataset URLs still receive a `QueryJobConfig` from `create_job_config()`, per [Technical Plan §2](#2-read-only-query-parsing-and-conditional-queryjobconfig-construction)). | Matches existing behavior for URLs without `dataset_id` or job-config parameters; query execution behavior is unchanged. |
| Secret exposure in `ParsedURL` formatting | Printing or logging a `ParsedURL` would include `credentials_base64` if `repr=True`. | `field(default=None, repr=False)` on `credentials_base64` (verified by unit test) omits the field from `repr()` and `str()`. Residual limit: the value remains accessible via direct attribute access, introspection (`vars()`, `dataclasses.asdict()`), equality diffs, and `url.query`. |
| `job_config` field is superseded in `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)) | Requires a second edit to `sqlalchemy_bigquery/_core/parse_url.py`, `sqlalchemy_bigquery/_core/base.py`, and `job_config`-specific tests when `SQB-5` replaces `job_config` with flat mappings. | `ParsedURL` is an internal dataclass with one production call site (`sqlalchemy_bigquery/_core/base.py`), and `job_config=None` unit tests use whole-object equality so they remain untouched in `SQB-5`. |

`parse_url()` runs once per `create_engine()` in bounded O(1) time without copying `url.query`, so performance and scalability impact is negligible.

---

## Additional Resources

* [`2.0-roadmap.md`](./2.0-roadmap.md) — coordinating roadmap (`SQB-2`, `1.M1`).
* [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) — direct dependency (`SQB-1`) relocating private modules under `sqlalchemy_bigquery/_core/`.
* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — downstream consumer (`SQB-5` replaces `ParsedURL.job_config` with flat `cparams` and adds unknown-key warnings; `SQB-6` removes legacy `1.x` fields and rejects unknown keys).
* [`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474) — prior `parse_url()` tuple expansion from 8 to 9 elements in `1.5.0`.
* **Target source and tests:** `sqlalchemy_bigquery/_core/parse_url.py`, `sqlalchemy_bigquery/_core/base.py`, [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py).

---

## Future Improvements

* **Flat `cparams` fields, `user_supplied_client` presence tracking, and repeated-key validation for newly added keys:** Owned by `SQB-5` in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).
* **Unknown query key tracking, warnings, and `2.0.0` rejection:** Owned by `SQB-5` and `SQB-6` in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).
* **Remaining legacy repeated-key validation and unsupported URL attributes (`username`, `password`, `port`):** Tracked in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Future Improvements.

---

## Detailed Implementation Plan

Items 1–4 merge atomically in a single PR (`SQB-2`, `1.M1`) on top of `SQB-1`'s `sqlalchemy_bigquery/_core/` layout so all tests remain passing.

### Target Files to Modify

#### 1. `sqlalchemy_bigquery/_core/parse_url.py` (Modify)

* **Type / Scope:** Internal URL parser (`ParsedURL` and `parse_url()`).
* **Proposed Changes:**
  * Preserve the one-line internal-only module docstring added by `SQB-1` stating that `parse_url` is internal and not part of the public API.
  * Add `from dataclasses import dataclass, field` and define `@dataclass(frozen=True, kw_only=True)` `ParsedURL` with all 9 defaulted fields per [Technical Plan §1](#1-frozen-parsedurl-contract), including `repr=False` on `credentials_base64`.
  * Keep `sqlalchemy_bigquery/_core/parse_url.py` free of I/O, warnings, and circular imports, and annotate the return type as `def parse_url(url) -> ParsedURL:  # noqa: C901`.
  * Replace `query = dict(url.query)` with `query = url.query`, keep all 6 existing `if "<key>" in query:` guards for non-config keys (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`), and replace `.pop("<key>")` with `query["<key>"]` (preserving `ValueError` on empty strings such as `URL.create("bigquery", query={"arraysize": ""})`).
  * Keep all existing disallowed-key (`ValueError`) and unimplemented-key (`NotImplementedError`) checks unchanged against `url.query`.
  * Delete the two early `return` branches under `if not query:` and the eager `job_config = QueryJobConfig()` instantiation; initialize `job_config_kwargs = {}` instead.
  * In all 11 supported `QueryJobConfig` branches, keep existing `query[key]` reads and `except` blocks unchanged and assign parsed values to `job_config_kwargs[key] = ...` instead of `job_config.<attr> = ...` (all 11 existing URL key names match valid `QueryJobConfig.__init__(**kwargs)` property names).
  * After the query checks, construct `job_config = QueryJobConfig(**job_config_kwargs) if job_config_kwargs else None` and exit via a single `return ParsedURL(...)` statement using keyword arguments for all 9 fields.

#### 2. `sqlalchemy_bigquery/_core/base.py` (Modify)

* **Type / Scope:** Single internal call site in `BigQueryDialect.create_connect_args()`.
* **Proposed Changes:**
  * Replace 9-tuple unpacking of `parse_url(url)` with `parsed = parse_url(url)` and read the 9 named attributes on `parsed`. No behavior change in `create_connect_args()` beyond `parse_url()`'s documented unknown-key `job_config` change.

#### 3. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (Modify)

* **Type / Scope:** Unit tests for `ParsedURL`, `repr()` exclusion, and conditional `QueryJobConfig` construction (100% branch coverage).
* **Proposed Changes:**
  * Import `FrozenInstanceError` from `dataclasses` and import `ParsedURL` alongside `parse_url` from `sqlalchemy_bigquery._core.parse_url`.
  * Update `test_basic` to assert named `ParsedURL` attributes instead of positional unpacking.
  * Update `test_empty_url` and `test_empty_with_non_config` to assert whole-object equality (`assert parse_url(...) == ParsedURL(...)`) instead of positional indexing or unpacking.
  * Update `test_all_values` to read `parse_url(url).job_config` instead of `parse_url(url)[6]`, remove its `url_with_nothing` check (because `bigquery://some-project/some-dataset` now returns `job_config=None`), and drop the resulting unused `default` parameter from the function signature and `@pytest.mark.parametrize` table (leaving `("param, value", ...)`).
  * Update `test_only_dataset` to assert whole-object equality for both `bigquery:///some-dataset` (`== ParsedURL(dataset_id="some-dataset")`, removing the prior `isinstance(job_config, QueryJobConfig)` assertion and comment) and `bigquery://some-project/some-dataset` (`== ParsedURL(project_id="some-project", dataset_id="some-dataset")`, preserving the empty-query project+dataset coverage moved from `test_all_values`).
  * Verify `ParsedURL()` default field values, immutability (`FrozenInstanceError`), keyword-only construction (`TypeError` on positional arguments), non-iterability (`TypeError` on positional unpacking), and exclusion of `credentials_base64` from `repr(parsed)` and `str(parsed)` when set.
  * Assert whole-object equality (`job_config=None`) for URLs with unrecognized keys and no recognized `QueryJobConfig` keys: `bigquery:///?unknown=1`, `bigquery://proj/ds?unknown=1`, and `bigquery:///?location=US&unknown=1`.
  * Verify that `parsed = parse_url(make_url("bigquery://proj/ds?priority=BATCH&unknown=1"))` satisfies `parsed.project_id == "proj"`, `parsed.dataset_id == "ds"`, `isinstance(parsed.job_config, QueryJobConfig)`, and `parsed.job_config.priority == "BATCH"`.

#### 4. [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) (Modify)

* **Type / Scope:** Targeted dialect-level `create_connect_args()` integration tests (reusing `_patch_service_account_credentials`, `_raise_no_ambient_adc`, and `_TENANT_A_CREDENTIALS_INFO`).
* **Proposed Changes:**
  * Add a test verifying `BigQueryDialect(credentials_info=_TENANT_A_CREDENTIALS_INFO).create_connect_args(make_url("bigquery://data-project/tenant_dataset?priority=BATCH"))` forwards `parsed.job_config` through `create_job_config()` so `client.default_query_job_config.default_dataset == bigquery.DatasetReference("data-project", "tenant_dataset")` and `client.default_query_job_config.priority == "BATCH"`.
  * Add a test verifying `BigQueryDialect(credentials_info=_TENANT_A_CREDENTIALS_INFO).create_connect_args(make_url("bigquery://data-project?unknown=1"))` sets `client.default_query_job_config is None`.

### Untouched Files

* [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — no dependency changes.
* [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) and `sqlalchemy_bigquery/_core/helpers.py` — no changes to public API exports or client creation.
* [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), and [`docs/reference.rst`](../reference.rst) — internal refactor; no user-facing API changes.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream client or core library changes.

### Verification Plan

Run all commands from `packages/sqlalchemy-bigquery/` (sessions parameterized per [`noxfile.py`](../../noxfile.py)):

* **Unit Tests and 100% Branch Coverage (`.coveragerc`: `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting and Packaging Checks:**
  ```bash
  nox -s lint lint_setup_py
  ```
* **Sphinx Docs Check:** Confirm internal design docs under `docs/designs/` remain excluded from Sphinx HTML output (`nox -s docs` exits 0 and `find` produces no output):
  ```bash
  nox -s docs
  find docs/_build/html -iname '*design*'
  ```
