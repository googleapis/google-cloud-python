# `ParsedURL` Refactor for `parse_url()`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the `parse_url()` internal refactor ahead of downstream lifecycle and OAuth scope changes.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

---

## Overview

[`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) translates a SQLAlchemy `URL` into connection parameters and an optional BigQuery `QueryJobConfig`. Today, `parse_url(url)` returns an unnamed 9-tuple across three duplicated return paths, reads the 11 recognized `QueryJobConfig` keys in place instead of popping them, and allocates an empty `QueryJobConfig()` whenever `dataset_id` is set or unrecognized query keys remain in `url.query`.

This design specifies a single internal refactor PR in `1.19.x` modifying two source files ([`parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) and [`base.py`](../../sqlalchemy_bigquery/base.py)) and one test file ([`test_parse_url.py`](../../tests/unit/test_parse_url.py)), with **zero dependency lower-bound changes, zero new user-facing URL parameters, zero new warnings, and no change to eager client creation in `create_engine()` or `dbapi.connect()`**. It replaces the 9-tuple with a frozen 9-field `ParsedURL` dataclass (redacting `credentials_base64` in `repr()`), pops all recognized query keys consistently, collects `QueryJobConfig` fields in a local dictionary so `QueryJobConfig` is instantiated only when recognized job-config query keys are parsed, collapses the three return statements into one, and removes the obsolete empty `QueryJobConfig()` return for `dataset_id`-only URLs (which [`BigQueryDialect.create_job_config()`](../../sqlalchemy_bigquery/base.py) already constructs on demand).

Splitting this refactor out of [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) allows it to be reviewed and merged independently before downstream designs add new URL parameters, warnings, or flat `connect_args` keyword dictionaries (`cparams`).

> **Path coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** This design is order-independent with `_core/` relocation. If this PR merges first, `_core/` relocation moves the refactored `parse_url.py` into `sqlalchemy_bigquery/_core/parse_url.py`. If `_core/` relocation merges first, apply the same edits under `sqlalchemy_bigquery/_core/parse_url.py` and `sqlalchemy_bigquery/_core/base.py`.

---

## The Problem

The current `parse_url()` implementation has five limitations that affect downstream URL and connection-lifecycle changes:

* **Positional 9-tuple interface:** `parse_url()` returns `(project_id, location, dataset_id, arraysize, credentials_path, credentials_base64, job_config, list_tables_page_size, user_supplied_client)`. It already expanded from 8 to 9 elements in `1.5.0` ([`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474)), and unit tests index into it positionally (`parse_url(url)[6]`). Adding any new parameter or parser metadata requires updating every unpacking site and index.
* **Duplicated three-return control flow:** After popping six non-config keys, `parse_url()` branches on `if not query:` into two early tuple returns (`if dataset_id:` vs. `else:`) plus a third tuple return at the bottom. Every field addition must be repeated across all three return statements.
* **Obsolete and unintended empty `QueryJobConfig()` returns:** `parse_url()` allocates and returns an empty `QueryJobConfig()` in two cases where zero `QueryJobConfig` query options were specified:
  1. When `dataset_id` is set and no `QueryJobConfig` query keys are present—a 2017 artifact no longer needed because [`BigQueryDialect.create_job_config()`](../../sqlalchemy_bigquery/base.py) already executes `job_config = provided_config or QueryJobConfig()` whenever `self.dataset_id` is truthy.
  2. When unrecognized query keys remain in `query` (for example, `bigquery:///?unknown=1`), because `parse_url()` checks `if not query:` before unconditionally constructing `job_config = QueryJobConfig()`.
* **Inconsistent query-key consumption:** The six non-config parameters (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) are popped from `query`, whereas all 11 `QueryJobConfig` branches read `query[key]` in place (and six `except` blocks re-index `query[key]` to format error messages).
* **Undocumented internal module boundary:** `sqlalchemy_bigquery/parse_url.py` is absent from `sqlalchemy_bigquery.__all__`, excluded from public documentation, and has zero callers elsewhere in the `googleapis/google-cloud-python` monorepo, yet lacks a module docstring stating that it is internal.

---

## Goals

* Replace `parse_url()`'s positional 9-tuple return value with a `@dataclass(frozen=True)` named `ParsedURL` carrying default values on all 9 consumed fields, with `credentials_base64` excluded from `repr()`.
* Add a module docstring marking `sqlalchemy_bigquery/parse_url.py` internal (matching sibling private modules) while keeping it free of I/O, warnings, and circular imports.
* Pop all 11 supported `QueryJobConfig` keys consistently while preserving `ValueError` error messages on invalid values.
* Construct `QueryJobConfig` only when at least one recognized `QueryJobConfig` query parameter is present (returning `job_config=None` for empty URLs, dataset-only URLs, and unknown-key-only URLs), and collapse the three return paths into a single `return ParsedURL(...)`.
* Update [`BigQueryDialect.create_connect_args()`](../../sqlalchemy_bigquery/base.py) and [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), maintaining 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

---

## Non-Goals

* Pre-staging unconsumed `ParsedURL` metadata fields (`user_supplied_client_present`, `unknown_query_keys`, or throwaway `url_job_config_keys`) ahead of their consumers — `user_supplied_client_present` is added when consumed in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`, and `unknown_query_keys` is added when consumed in Stage `1b`.
* Adding new URL query parameters (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, `?client_options_*=`, `?default_query_job_config_*=`, `?scopes=`) or replacing `job_config` with flat `connect_args` keyword dictionaries (`cparams`, the dict returned by `create_connect_args()` for `dbapi.connect()`) — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* Emitting deprecation or unknown-key warnings (`UserSuppliedClientFutureWarning`, `LegacyQueryParameterFutureWarning`, `UnknownQueryParameterFutureWarning`) or rejecting unrecognized URL query keys — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stages `1a`–`1b` and Stage `2`.
* Rejecting repeated query keys (`tuple` values) on any URL parameter (including `user_supplied_client`), or validating/rejecting `url.username`, `url.password`, or `url.port` — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` and Future Improvements.
* Relocating `parse_url.py` into `sqlalchemy_bigquery/_core/parse_url.py` — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) (order-independent with this design).
* Changing eager client/credential construction during `create_engine()` / [`BigQueryDialect.create_connect_args()`](../../sqlalchemy_bigquery/base.py), [`BigQueryDialect.create_job_config()`](../../sqlalchemy_bigquery/base.py) (which applies `default_dataset` and cross-project `dataset_project_id` onto the `QueryJobConfig`), `BigQueryDialect.connect()`, `dbapi.connect()`, or dependency lower bounds (`google-cloud-bigquery`, `google-api-core`).

---

## Critical User Journeys (CUJs)

### CUJ 1: Existing `create_engine()` Callers Observe No Breaking Changes

* **Given:** An existing `sqlalchemy-bigquery` `1.x` user calls `create_engine("bigquery://...")` with any currently valid URL (host, dataset, credentials, `location`, `arraysize`, `list_tables_page_size`, `user_supplied_client`, or any of the 11 `QueryJobConfig` query parameters).
* **When:** The user upgrades to the `1.19.x` release containing this refactor.
* **Then:** Engine creation, `QueryJobConfig` construction (including `default_dataset` populated by `BigQueryDialect.create_job_config()` when `dataset_id` is set), reflection, and query execution behave identically, with no new warnings or dependency upgrades required.

### CUJ 2: Contributors Extend URL Parsing Without Positional Unpacking Updates

* **Given:** A contributor implements downstream changes in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Stages `1a`–`1b`, Stage `2`) or [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* **When:** The contributor adds defaulted fields to `ParsedURL` (such as `user_supplied_client_present` in Stage `1a` or `unknown_query_keys` in Stage `1b`).
* **Then:** Existing callers and unit tests access fields by name without shifting positional indices or breaking existing unpacking sites, and `parse_url()` stays free of I/O and warnings.

---

## Technical Plan (Architecture)

### 1. Frozen `ParsedURL` Contract

Define `ParsedURL` in [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) using `@dataclass(frozen=True)` with default values on all 9 fields:

```python
@dataclass(frozen=True)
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

* **Visibility & side-effect boundary:** Add a module docstring marking `parse_url.py` internal (matching sibling private modules; package-level `__all__ = []` lives on `_core/__init__.py` in [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)). Keep `parse_url.py` free of filesystem/network I/O, `warnings.warn()` calls, and circular imports.
* **Immutability, non-iterability, & secret redaction:** `frozen=True` prevents field reassignment after parsing (`FrozenInstanceError`), and `@dataclass` objects are non-iterable so positional unpacking raises `TypeError`. Setting `repr=False` on `credentials_base64` prevents auto-generated `repr(parsed)` output from printing base64-encoded service account key JSON in tracebacks, logs, or test diffs (matching [`_CredentialsHidingURL`](../../sqlalchemy_bigquery/base.py), which masks `credentials_base64` on `engine.url`). *(Note: `ParsedURL` is shallowly frozen while `job_config` holds a mutable `QueryJobConfig` instance that uses object identity equality—`BigQueryDialect.create_job_config()` mutates it in place, and two `ParsedURL` instances with distinct `QueryJobConfig` objects compare unequal under `==`—until [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` replaces `job_config` with flat parameter mappings.)*

### 2. Query-Key Consumption, `QueryJobConfig` Construction, and Single Return Contract

* **Consistent key consumption:** Pop all 17 recognized query parameters (the 6 non-config keys and all 11 supported `QueryJobConfig` keys) from the mutable copy of `url.query`, preserving existing `ValueError` and `NotImplementedError` validation and diagnostic messages for invalid, disallowed, or unimplemented keys.
* **On-demand `QueryJobConfig` construction:** Collect parsed `QueryJobConfig` option values and instantiate `QueryJobConfig` only when at least one recognized `QueryJobConfig` key was parsed; otherwise return `job_config=None`.
  * Removing the legacy `dataset_id -> QueryJobConfig()` return does not affect `create_engine()` callers because [`BigQueryDialect.create_job_config()`](../../sqlalchemy_bigquery/base.py) executes `job_config = provided_config or QueryJobConfig()` whenever `self.dataset_id` is set.
  * Unknown-key-only URLs (`bigquery:///?unknown=1` and `bigquery://proj/ds?unknown=1`) return `job_config=None` without instantiating an empty `QueryJobConfig()`.
* **Single return path:** Collapse the legacy three-return structure into a single `return ParsedURL(...)` statement so downstream field additions touch one constructor call.

#### Behavior Matrix

| URL example | `dataset_id` | `job_config` | `user_supplied_client` |
| :--- | :--- | :--- | :--- |
| `bigquery:///?location=US` | `None` | `None` | `False` |
| `bigquery:///ds?user_supplied_client=true` | `"ds"` | `None` *(dataset applied in `create_job_config()`)* | `True` |
| `bigquery:///?unknown=1` | `None` | `None` *(no empty `QueryJobConfig()`)* | `False` |
| `bigquery://proj/ds?unknown=1` | `"ds"` | `None` *(dataset applied in `create_job_config()`)* | `False` |
| `bigquery://proj/ds?priority=BATCH&foo=1` | `"ds"` | `QueryJobConfig(priority="BATCH")` | `False` |

### 3. Single Call-Site Update & Downstream Design Integration

* **`BigQueryDialect.create_connect_args()` (`base.py`):** Replace 9-tuple unpacking with `parsed = parse_url(url)` and read the 9 named attributes on `parsed`.
* **Downstream integration:**
  * [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md): relocates `parse_url.py` under `sqlalchemy_bigquery/_core/parse_url.py` (order-independent).
  * [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md): Stage `1a` replaces `job_config` with flat parameter mappings and adds `user_supplied_client_present` alongside uniform repeated-key validation; Stage `1b` adds `unknown_query_keys` for unknown-key warnings; Stage `2` removes `1.x` transition fields and rejects unknown keys.
  * [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md): consumes Stage `1a`'s flat `client_options_params` on `ParsedURL`.

---

## Alternatives Considered

### Alternative 1: Keep Returning a Positional Tuple (Expand to 10+ Elements Later)

* **Pros:** Zero refactor PR before Stage `1a`; preserves existing `test_parse_url.py` unpacking until downstream stages change the tuple length.
* **Cons:** Every downstream field addition requires positional unpacking updates and breaks integer indexing (`parse_url(url)[6]`).
* **Reason for Rejection:** A named frozen dataclass eliminates positional unpacking updates for all downstream designs.

### Alternative 2: Use `typing.NamedTuple`

* **Pros:** Allows both named attribute access (`parsed.project_id`) and positional indexing (`parsed[6]`) / slicing (`parsed[:9]`) for any hypothetical undocumented external caller while field count stays 9.
* **Cons:** Appending new fields in downstream stages still breaks 9-tuple unpacking (`ValueError: too many values to unpack (expected 9)`), while a fixed 9-field `NamedTuple` cannot expose Stage `1a`/`1b` fields. In addition, `NamedTuple` cannot exclude `credentials_base64` from `repr()` via `field(repr=False)` without writing custom `__repr__` boilerplate. `parse_url` is not in `__all__`, is undocumented, already broke positional compatibility when growing from 8 to 9 elements in `1.5.0` (`#474`), and has zero callers elsewhere in the `googleapis/google-cloud-python` monorepo.
* **Reason for Rejection:** `@dataclass(frozen=True)` makes named access explicit, supports `field(repr=False)` directly, and allows downstream Stage `1a`–`2` field evolution without ordering constraints.

### Alternative 3: Fold `ParsedURL` Into `engine-and-connection-lifecycle.md` Stage `1a`

* **Pros:** One fewer PR; avoids introducing `job_config` on `ParsedURL` before Stage `1a` replaces it with flat `job_config_params`.
* **Cons:** Bundles a two-file, zero-dependency internal refactor into Stage `1a` (`google-cloud-bigquery>=3.48.0`, 49-parameter `dbapi.connect()`, deprecating 11 legacy URL keys and 6 `__init__` kwargs), expanding Stage `1a`'s diff across `parse_url.py` and `test_parse_url.py`.
* **Reason for Rejection:** Splitting `ParsedURL` into its own self-contained PR isolates the return-type migration from Stage `1a`'s dependency and deprecation changes.

### Alternative 4: Pre-Stage Unconsumed Downstream Metadata Fields (`user_supplied_client_present`, `unknown_query_keys`, `url_job_config_keys`) in `1.19.x`

* **Pros:** Exposes parser metadata fields ahead of Stages `1a`–`1b`.
* **Cons:** None of those three fields has a runtime consumer in `1.19.x`; `url_job_config_keys` has zero consumers in any planned design (Stage `1a` deletes it); and pre-staging `user_supplied_client_present` pulls single-key repeated-parameter validation (`user_supplied_client`) into `1.19.x` right before Stage `1a` deprecates that parameter and adds uniform repeated-key validation. Because every `ParsedURL` field has a default, Stages `1a` and `1b` can add their fields when consumed without breaking existing callers or tests.
* **Reason for Rejection:** Avoids dead code and single-key special cases in `1.19.x` while preserving zero-churn extensibility for Stages `1a` and `1b`.

### Alternative 5: Preserve the Legacy `dataset_id -> QueryJobConfig()` Return in `parse_url()`

* **Pros:** Avoids updating `test_only_dataset` and `url_with_nothing` in `tests/unit/test_parse_url.py`.
* **Cons:** Preserves an obsolete 2017 coupling that [`BigQueryDialect.create_job_config()`](../../sqlalchemy_bigquery/base.py) no longer requires (`job_config = provided_config or QueryJobConfig()`), keeps an artificial `or dataset_id` branch and extra branch-coverage test case, and allocates an empty `QueryJobConfig()` for every dataset-only URL.
* **Reason for Rejection:** `tests/unit/test_parse_url.py` is already updated in this PR, and dropping the obsolete branch leaves `parse_url()` with one rule: return `QueryJobConfig` iff a recognized `QueryJobConfig` query key was parsed.

---

## Non-Functional Requirements

* **Security & Privacy:** Exclude `credentials_base64` from `ParsedURL.__repr__` via `field(default=None, repr=False)` so raw base64 service account key JSON is not printed in pytest diffs, tracebacks, or debuggers (complementing [`_CredentialsHidingURL`](../../sqlalchemy_bigquery/base.py) on `engine.url`).
* **Side-Effect Boundary:** Keep `parse_url()` strictly in-memory with zero network, filesystem, or warning side effects.
* **Compatibility & Rollback:** Compatible with `python_requires=">=3.11"` and `sqlalchemy>=1.4.41,<3.0.0`, with zero dependency lower-bound changes. Reverts via a single `git revert` with no state migration.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`nox -s cover`) across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and pass `nox -s lint lint_setup_py`.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| Undocumented external callers unpacking `parse_url()` as a 9-tuple | Raises `TypeError` after this PR merges. | `parse_url` is internal (absent from `__all__`, undocumented, zero callers elsewhere in the `googleapis/google-cloud-python` monorepo, and already expanded from 8 to 9 elements in `1.5.0`). Marked internal via module docstring and release notes. |
| `client.default_query_job_config` delta on unknown-key-only host URLs without `dataset_id` (e.g., `bigquery://proj?unknown=1`) | `client.default_query_job_config` changes from an empty `QueryJobConfig()` to `None` (matching `bigquery://proj`), because `create_job_config()` returns `provided_config` unchanged when `dataset_id is None` and `project_id == billing_project_id`. | Matches standard behavior for URLs without `dataset_id` or job-config parameters; query execution behavior is unchanged. Dataset URLs (`bigquery://proj/ds`, `bigquery:///ds`) still receive `QueryJobConfig(default_dataset=...)` from `create_job_config()`. |
| Secret exposure in `ParsedURL` string representation | Printing or diffing `ParsedURL` in tracebacks or test failures would leak `credentials_base64` if `repr=True`. | Mitigated by `credentials_base64: str | None = field(default=None, repr=False)` and a dedicated unit test. |
| `job_config` field is superseded in Lifecycle Stage `1a` | Stage `1a` replaces `job_config` with flat `job_config_params` and `legacy_unprefixed_keys`. | `ParsedURL` is an internal dataclass with one call site (`base.py`), so updating its fields in Stage `1a` requires modifying only `parse_url.py`, `base.py`, and unit tests. |
| Path shift if Public API `_core/` relocation merges first | File paths move from `sqlalchemy_bigquery/{parse_url,base}.py` to `sqlalchemy_bigquery/_core/{parse_url,base}.py`. | Mechanical path adjustment in `parse_url.py`, `base.py`, test imports, and the `engine-and-connection-lifecycle.md` appendix; zero logic impact. |

---

## Additional Resources

* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — downstream lifecycle roadmap (Stage `1a` evolves `ParsedURL` to flat `cparams`; Stage `1b` adds `unknown_query_keys` warnings).
* [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) — package visibility separation relocating private modules under `sqlalchemy_bigquery/_core/` (order-independent).
* [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) — downstream OAuth scope rollout building on `ParsedURL` and Lifecycle Stage `1`.
* [`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474) — prior `parse_url()` tuple expansion from 8 to 9 elements in `1.5.0`.
* Current source and tests: [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py).

---

## Future Improvements

* **Flat `cparams` fields, `user_supplied_client_present`, and repeated-key validation:** Owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`.
* **Unknown query key tracking (`unknown_query_keys`), warnings, and `2.0.0` rejection:** Owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1b` and Stage `2`.
* **Remaining legacy repeated-key validation and unsupported URL slots (`username`, `password`, `port`):** Tracked in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Future Improvements.

---

## Detailed Implementation Plan

### Phases & Checkpoints

* **Phase 1 — Code & Unit Tests (Items 1–3, applied atomically in this PR):** Changing `parse_url()` from a 9-tuple to `ParsedURL` breaks `base.py` and `test_parse_url.py` until all three files update together. Checkpoint: `unit-3.11`, `unit-3.15`, `cover` (100% branch coverage), `lint`, and `lint_setup_py` all pass.
* **Phase 2 — Companion Design Baseline & Status (Item 4, included in this PR before merge per [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)):** Keep baseline architecture docs synchronized with merged code. Checkpoint: `nox -s docs` passes and `find docs/_build/html -iname '*design*'` produces empty output.

### Target Files to Modify

*(If [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges before this PR, apply Items 1–2 under `sqlalchemy_bigquery/_core/{parse_url,base}.py`, import from `sqlalchemy_bigquery._core.parse_url` in Item 3, and update the `sqlalchemy_bigquery/_core/parse_url.py` entry in Item 4's appendix.)*

#### 1. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify — Phase 1)

* **Type / Scope:** Internal URL parser (`ParsedURL` and `parse_url()`).
* **Proposed Changes:**
  * Add a module docstring stating that `parse_url` is internal and not part of the public API (only symbols in `sqlalchemy_bigquery.__all__` and public submodules are public). Do not add `__all__ = []` (matching sibling private leaf modules).
  * Add `from dataclasses import dataclass, field` and define frozen `ParsedURL` with default values on all 9 fields:
    `project_id`, `location`, `dataset_id`, `arraysize`, `credentials_path`, `credentials_base64 = field(default=None, repr=False)`, `job_config`, `list_tables_page_size`, `user_supplied_client`.
  * Keep `parse_url.py` free of I/O, warnings, and circular imports, and annotate the return type as `def parse_url(url) -> ParsedURL:  # noqa: C901` (leaving `url` untyped because [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) passes a `MagicMock`).
  * Replace the early `if not query:` two-branch tuple return block and eager `job_config = QueryJobConfig()` with `job_config_kwargs = {}` and an `if query:` block wrapping the `QueryJobConfig` and disallowed/unimplemented key checks.
  * Inside `if query:`, convert all 11 supported `QueryJobConfig` branches from `query[key]` reads and `job_config.<attr> = ...` assignments to `raw_val = query.pop(key)` bound **before** `try:` and `job_config_kwargs[key] = ...`.
  * Update all six `except` blocks that previously re-indexed `query[key]` (`dry_run`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`) to format `raw_val` instead of `query[key]`.
  * After `if query:`, construct `job_config = QueryJobConfig(**job_config_kwargs) if job_config_kwargs else None` and return a single `ParsedURL(...)` with all 9 fields.

#### 2. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify — Phase 1)

* **Type / Scope:** Single internal call site in `BigQueryDialect.create_connect_args()`.
* **Proposed Changes:**
  * Replace 9-tuple unpacking of `parse_url(url)` with `parsed = parse_url(url)` and read named attributes (`parsed.project_id`, `parsed.location`, `parsed.dataset_id`, `parsed.arraysize`, `parsed.credentials_path`, `parsed.credentials_base64`, `parsed.job_config`, `parsed.list_tables_page_size`, `parsed.user_supplied_client`). No runtime behavior change for valid URLs.

#### 3. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (Modify — Phase 1)

* **Type / Scope:** Unit tests for `ParsedURL`, key popping, redaction, and on-demand `QueryJobConfig` construction (100% branch coverage).
* **Proposed Changes:**
  * Import `dataclasses.FrozenInstanceError` and import `ParsedURL` alongside `parse_url`.
  * Update `test_basic`, `test_empty_url`, and `test_empty_with_non_config` to assert named `ParsedURL` attributes instead of positional unpacking.
  * Update `test_all_values` to read `parse_url(url).job_config` instead of `parse_url(url)[6]` and drop the `default` check on `url_with_nothing` (since `bigquery://some-project/some-dataset` now returns `job_config=None`).
  * Update `test_only_dataset` to assert named `ParsedURL` attributes with `parsed.job_config is None` (replacing the obsolete `isinstance(job_config, QueryJobConfig)` assertion and 2017 comment).
  * Verify `ParsedURL()` default field values, immutability (`FrozenInstanceError`), `TypeError` on positional unpacking, and that `repr(parsed)` excludes `credentials_base64` when set.
  * Verify `job_config is None` for unknown-key-only URLs both without `dataset_id` (`bigquery:///?unknown=1`) and with `dataset_id` (`bigquery://proj/ds?unknown=1`), and `isinstance(parsed.job_config, QueryJobConfig)` when a recognized `QueryJobConfig` key is paired with an unknown key (`bigquery://proj/ds?priority=BATCH&unknown=1`).
  * Verify that existing `test_bad_values` continues to cover all six invalid-value `except` handlers (`dry_run`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`), confirming each still raises `ValueError` (not `KeyError`) after popping `query[key]` (leave `test_bad_values` parametrize list intact; do not add a blanket `match=value` because `destination` does not include the raw value in its message).

#### 4. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`docs/designs/README.md`](./README.md), & [`docs/designs/parsed-url-refactor.md`](./parsed-url-refactor.md) (Modify — Phase 2)

* **Type / Scope:** Companion design baseline and status update (included in this PR before merge).
* **Proposed Changes:**
  * In `docs/designs/engine-and-connection-lifecycle.md`:
    * Under `Current Lifecycle Architecture (Baseline Reference)` → `Phase 2 — Step 4`: replace the 9-tuple and empty `QueryJobConfig()` baseline statements with `parse_url()` returning a frozen 9-field `ParsedURL` dataclass (with `credentials_base64` excluded from `repr()`), popping recognized `QueryJobConfig` keys, and returning `job_config=None` unless a recognized `QueryJobConfig` key is present.
    * Under ``URL Query `QueryJobConfig` and Rejected Keys`` → `Unknown keys` row: update to state that unknown keys are silently ignored and `parse_url()` returns `job_config=None` when no recognized `QueryJobConfig` keys are present (including dataset-only URLs).
    * Under `Appendix: Tracked Source Files & Maintenance`: add `ParsedURL` to the `parse_url.py` entry (or `sqlalchemy_bigquery/_core/parse_url.py` if `_core/` relocation merged first).
    * Leave `Cross-Design Merge Sequence` (`Order 0a`) unchanged as roadmap history.
  * In `docs/designs/README.md` and `docs/designs/parsed-url-refactor.md` (status header): change status from `Draft` to `Implemented`.

### Untouched Files

* [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — zero dependency changes.
* [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) and [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) — no public API exports or client-creation changes.
* [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), and [`docs/reference.rst`](../reference.rst) — internal refactor; no user-facing API change.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream client or core library changes.

### Verification Plan

Run all commands from `packages/sqlalchemy-bigquery/`:

* **Phase 1 — Unit Tests & 100% Branch Coverage (`.coveragerc`: `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Phase 1 — Linting & Packaging Checks:**
  ```bash
  nox -s lint lint_setup_py
  ```
* **Phase 2 — Sphinx Docs Check (pass criterion: `nox -s docs` exits 0 and `find` returns empty output):**
  ```bash
  nox -s docs
  find docs/_build/html -iname '*design*'
  ```
