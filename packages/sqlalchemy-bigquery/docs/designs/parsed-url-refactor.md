# `ParsedURL` Refactor for `parse_url()`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the `parse_url()` internal refactor ahead of downstream lifecycle and OAuth scope changes.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

---

## Overview

[`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) translates a SQLAlchemy `URL` into connection parameters and an optional BigQuery `QueryJobConfig`. Today, `parse_url(url)` returns an unnamed 9-tuple, leaves recognized `QueryJobConfig` keys in its mutable copy of `url.query` instead of popping them, allocates an empty `QueryJobConfig()` when unrecognized query keys are present, and fails with an `AttributeError` if `?user_supplied_client=...` is repeated.

This design specifies a single, self-contained, low-risk internal refactor PR in `1.19.x` with **zero upstream dependency bumps, zero new user-facing URL parameters, zero new warnings, and no change to `create_engine()` eagerness or `dbapi.connect()`**:

1. Mark `sqlalchemy_bigquery/parse_url.py` explicitly non-public (module docstring and `__all__ = []`) and keep it free of I/O, warnings, and circular imports.
2. Replace the positional 9-tuple return value with a frozen `@dataclass(frozen=True)` named `ParsedURL`, providing defaults on every field so `ParsedURL()` constructs cleanly.
3. Convert all 11 supported `QueryJobConfig` parameter branches from `query[key]` reads to `raw_val = query.pop(key)` (updating invalid-value `except` blocks to format `raw_val`), recording `url_job_config_keys`, `unknown_query_keys`, and `user_supplied_client_present` on `ParsedURL`.
4. Stop allocating an empty `QueryJobConfig()` for unknown-key-only URLs that omit `dataset_id`, while preserving `QueryJobConfig()` allocation when `dataset_id` or any recognized `QueryJobConfig` key is present.
5. Reject repeated non-`str` `user_supplied_client` tuples (`?user_supplied_client=true&user_supplied_client=false`) with `ValueError` instead of an accidental `AttributeError`.
6. Update the sole internal call site in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (`BigQueryDialect.create_connect_args()`) to read named `ParsedURL` attributes, and update [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py).

Splitting this refactor out of [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) lets it review and merge immediately as an uncontroversial foundation before downstream designs add new URL parameters, warnings, or flat `cparams` lowering.

> **Path coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** This design is order-independent with Public API Phase 1a (which relocates `parse_url.py` and `base.py` under `sqlalchemy_bigquery/_core/`). If this PR merges first (recommended), Phase 1a simply moves the refactored `parse_url.py` into `sqlalchemy_bigquery/_core/parse_url.py`. If Phase 1a merges first, apply the same edits under `sqlalchemy_bigquery/_core/parse_url.py` and `sqlalchemy_bigquery/_core/base.py`.

---

## The Problem

Today's `parse_url()` implementation creates five unnecessary points of friction for every downstream URL and connection-lifecycle change:

* **Fragile positional 9-tuple interface:** `parse_url()` returns `(project_id, location, dataset_id, arraysize, credentials_path, credentials_base64, job_config, list_tables_page_size, user_supplied_client)`. It already expanded from 8 to 9 elements in `1.5.0` ([`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474)), and unit tests index into it positionally (`parse_url(url)[6]`). Adding any new parameter or parser metadata requires updating every unpacking site and index.
* **Recognized `QueryJobConfig` keys are never popped:** While non-config parameters (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) are popped from `query`, all 11 `QueryJobConfig` branches read `query[key]` in place. As a result, `parse_url()` cannot report which recognized job-config keys were set or which leftover query keys were unrecognized.
* **Spurious empty `QueryJobConfig()` allocation on unknown keys:** Because `parse_url()` checks `if not query:` before inspecting `QueryJobConfig` keys and then unconditionally constructs `job_config = QueryJobConfig()`, a URL such as `bigquery:///?unknown=1` (with no `dataset_id` and no recognized job-config options) allocates and returns an empty `QueryJobConfig()` instead of `None`.
* **Missing `user_supplied_client` presence tracking and repeated-key crash:** `user_supplied_client` defaults to `False`, so callers cannot distinguish an omitted key from an explicit `?user_supplied_client=false` without re-inspecting `url.query`. In addition, repeating the key (`?user_supplied_client=true&user_supplied_client=false`) makes SQLAlchemy store a `tuple` in `url.query`, causing `query.pop("user_supplied_client").lower()` to raise `AttributeError` instead of `ValueError`.
* **Unclear module boundary:** `sqlalchemy_bigquery/parse_url.py` is absent from `sqlalchemy_bigquery.__all__`, undocumented, and has zero callers outside `packages/sqlalchemy-bigquery`, yet lacks a module docstring or `__all__ = []` declaring it internal.

---

## Goals

* Replace `parse_url()`'s 9-tuple return value with a frozen `ParsedURL` dataclass with defaults on all fields.
* Mark `sqlalchemy_bigquery/parse_url.py` internal (`__all__ = []` and internal-only module docstring) while keeping it free of I/O, warnings, and circular imports.
* Pop all 11 supported `QueryJobConfig` keys in `parse_url()` (without breaking invalid-value `ValueError` formatting) and expose `url_job_config_keys`, `unknown_query_keys`, and `user_supplied_client_present` on `ParsedURL`.
* Return `job_config=None` for unknown-key-only URLs that omit `dataset_id`, while preserving `QueryJobConfig()` creation when `dataset_id` or any recognized `QueryJobConfig` key is present.
* Reject repeated non-`str` `user_supplied_client` values with `ValueError` without echoing `url` or raw values.
* Update `BigQueryDialect.create_connect_args()` and `tests/unit/test_parse_url.py`, maintaining 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

---

## Non-Goals

* Adding new URL query parameters (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, `?client_options_*=`, `?default_query_job_config_*=`, `?scopes=`) or replacing `job_config` with flat `cparams` dictionaries — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1c` (and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)).
* Emitting deprecation or unknown-key warnings (`UserSuppliedClientFutureWarning`, `LegacyQueryParameterFutureWarning`, `UnknownQueryParameterFutureWarning`) or rejecting unrecognized URL query keys — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stages `1c`–`1d` and Stage `2`.
* Rejecting repeated query keys (`tuple` values) for legacy parameters other than `user_supplied_client`, or validating/rejecting `url.username`, `url.password`, or `url.port`.
* Relocating `parse_url.py` into `sqlalchemy_bigquery/_core/parse_url.py` — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) Phase 1a (order-independent with this design).
* Changing `BigQueryDialect.create_connect_args()` eagerness, `create_job_config()`, `BigQueryDialect.connect()`, `dbapi.connect()`, or dependency lower bounds (`google-cloud-bigquery`, `google-api-core`).

---

## Critical User Journeys (CUJs)

### CUJ 1: Existing `create_engine()` Callers Experience Zero Breaking Behavior

* **Given:** An existing `sqlalchemy-bigquery` `1.x` user calls `create_engine("bigquery://...")` with any currently valid URL (host, dataset, credentials, `location`, `arraysize`, `list_tables_page_size`, `user_supplied_client`, or any of the 11 `QueryJobConfig` query parameters).
* **When:** The user upgrades to the `1.19.x` release containing this refactor.
* **Then:** Engine creation, `QueryJobConfig` construction, reflection, and query execution behave identically, with no new warnings or dependency upgrades required.

### CUJ 2: Contributors Extend URL Parsing Without Tuple Churn

* **Given:** A contributor implements downstream changes in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Stages `1c`–`1d`, Stage `2`) or [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* **When:** The contributor adds fields to `ParsedURL` or reads `parsed.user_supplied_client_present` / `parsed.unknown_query_keys` in `BigQueryDialect.create_connect_args()`.
* **Then:** Existing callers and unit tests access fields by name without shifting positional indices, `parse_url()` stays pure (zero I/O, zero warnings), and unknown query keys and `user_supplied_client` presence are already surfaced cleanly.

### CUJ 3: Repeated `?user_supplied_client=...` Raises a Clean `ValueError`

* **Given:** A caller accidentally passes `?user_supplied_client=true&user_supplied_client=false` (or `URL.create("bigquery", query={"user_supplied_client": ["true"]})`).
* **When:** `create_engine()` calls `parse_url(url)`.
* **Then:** `parse_url()` raises `ValueError` stating that `user_supplied_client` may be specified at most once, rather than crashing with `AttributeError: 'tuple' object has no attribute 'lower'`, and never leaks `url` or sensitive query values in the error message.

---

## Technical Plan (Architecture)

### 1. Frozen `ParsedURL` Contract

Define `ParsedURL` in [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) using `@dataclass(frozen=True)` with empty defaults on every field:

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

* **Visibility & purity:** Add an internal-only module docstring and `__all__ = []`. Keep `parse_url.py` free of filesystem/network I/O, `warnings.warn()` calls, and circular imports.
* **Immutability:** `frozen=True` prevents accidental field reassignment after parsing (`FrozenInstanceError`) and guarantees named attribute access (attempting positional unpacking raises `TypeError`). Tuple fields (`url_job_config_keys`, `unknown_query_keys`) are immutable and canonically sorted for deterministic tests and downstream warning messages. *(Note: `job_config` remains a `QueryJobConfig | None` instance on `1.19.x`; downstream `engine-and-connection-lifecycle.md` Stage `1c` later replaces `job_config` / `url_job_config_keys` with flat parameter mappings.)*

### 2. Query-Key Popping, `job_config` Allocation, and `user_supplied_client` Validation

* **`user_supplied_client` handling:**
  * Initialize `user_supplied_client = False` and `user_supplied_client_present = False`.
  * When `"user_supplied_client"` is in `query`:
    1. Set `user_supplied_client_present = True`.
    2. Pop `raw_usc = query.pop("user_supplied_client")`.
    3. If `not isinstance(raw_usc, str)`, raise `ValueError("The 'user_supplied_client' URL query parameter must be specified at most once.")` (never including `url` or `raw_usc`, since `create_connect_args()` runs before `_CredentialsHidingURL` wraps `engine.url`).
    4. Compute `user_supplied_client = raw_usc.lower() == "true"` (preserving existing `1.x` boolean coercion semantics for `user_supplied_client`).
  * Pass `user_supplied_client_present=user_supplied_client_present` in **all three** `ParsedURL(...)` return statements (empty remaining query with `dataset_id`, empty remaining query without `dataset_id`, and non-empty remaining query).
* **Popping the 11 `QueryJobConfig` keys:**
  * Maintain `job_config_keys: list[str] = []`.
  * For each of the 11 supported `QueryJobConfig` keys (`clustering_fields`, `create_disposition`, `destination`, `destination_encryption_configuration`, `dry_run`, `labels`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`):
    * Bind `raw_val = query.pop(key)` **before** entering any `try:` block.
    * Update all six `except` blocks that previously re-indexed `query[key]` (`dry_run`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`) to format `raw_val` so invalid values still raise `ValueError` rather than `KeyError`.
    * Append `key` to `job_config_keys`.
  * Compute:
    * `url_job_config_keys = tuple(sorted(job_config_keys))`
    * `unknown_query_keys = tuple(sorted(query))`
    * `job_config = job_config if (url_job_config_keys or dataset_id) else None`
* **Behavior matrix for the three return paths:**

| URL example | `dataset_id` | `url_job_config_keys` | `unknown_query_keys` | `job_config` | `user_supplied_client_present` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `bigquery:///?location=US` | `None` | `()` | `()` | `None` | `False` |
| `bigquery:///ds?user_supplied_client=true` | `"ds"` | `()` | `()` | `QueryJobConfig()` | `True` |
| `bigquery:///?unknown=1` | `None` | `()` | `("unknown",)` | `None` *(fixes empty allocation)* | `False` |
| `bigquery://proj/ds?unknown=1` | `"ds"` | `()` | `("unknown",)` | `QueryJobConfig()` *(preserved)* | `False` |
| `bigquery://proj/ds?user_supplied_client=false&priority=BATCH&foo=1` | `"ds"` | `("priority",)` | `("foo",)` | `QueryJobConfig(priority="BATCH")` | `True` |

### 3. Single Call-Site Update & Downstream Design Integration

* **`BigQueryDialect.create_connect_args()` (`base.py`):** Replace 9-tuple unpacking with `parsed = parse_url(url)` and read `parsed.project_id`, `parsed.location`, `parsed.dataset_id`, `parsed.arraysize`, `parsed.credentials_path`, `parsed.credentials_base64`, `parsed.job_config`, `parsed.list_tables_page_size`, and `parsed.user_supplied_client`.
* **How downstream designs build on `ParsedURL`:**
  * [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) (Phase 1a, order-independent): relocates `parse_url.py` into `sqlalchemy_bigquery/_core/parse_url.py` (inheriting its internal-only docstring and `__all__ = []` if this PR merges first).
  * [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md):
    * Stage `1c` (`1.20.0`) evolves `ParsedURL` from `job_config` / `url_job_config_keys` to flat `client_options_params`, `job_config_params`, `legacy_unprefixed_keys`, and new top-level scalar fields (`billing_project_id`, `default_job_creation_mode`, `prefer_bqstorage_client`), and consumes `parsed.user_supplied_client_present` to emit `UserSuppliedClientFutureWarning` even on `?user_supplied_client=false`.
    * Stage `1d` (`1.20.x`) consumes `parsed.unknown_query_keys` directly to emit `UnknownQueryParameterFutureWarning`.
    * Stage `2` (`2.0.0`) removes the `1.x` transition fields (`user_supplied_client`, `user_supplied_client_present`, `legacy_unprefixed_keys`, `unknown_query_keys`) and rejects unknown keys with `ValueError`.
  * [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md): builds on `ParsedURL` (via Lifecycle Stage `1c`'s `client_options_params` after companion doc reconciliation, or by extending `ParsedURL` directly if sequenced ahead of flat `cparams`).

---

## Alternatives Considered

### Alternative 1: Keep Returning a Positional Tuple (Expand to 10–12 Elements)

* **Pros:** Zero upfront refactor PR; preserves existing `test_parse_url.py` unpacking until each feature changes the tuple length.
* **Cons:** Every downstream design (`unknown_query_keys`, `user_supplied_client_present`, scopes, flat `cparams`) forces positional unpacking churn and brittle integer indexing (`parse_url(url)[6]`).
* **Reason for Rejection:** A named frozen dataclass eliminates positional fragility once for all downstream designs.

### Alternative 2: Use `typing.NamedTuple` So 9-Tuple Unpacking Continues Working

* **Pros:** Allows both named attribute access (`parsed.project_id`) and positional unpacking for any hypothetical undocumented external caller (if new fields were appended at the end).
* **Cons:** Locks field ordering and arity across Lifecycle Stage `1c` (which replaces `job_config` / `url_job_config_keys` with flat dicts) and Stage `2` (which removes `1.x` transition fields), and encourages continued positional indexing. `parse_url` is not in `__all__`, is undocumented, already broke positional compatibility when growing from 8 to 9 elements in `1.5.0` (`#474`), and has zero callers outside `packages/sqlalchemy-bigquery`.
* **Reason for Rejection:** `@dataclass(frozen=True)` makes named access explicit and keeps downstream Stage `1c` and Stage `2` field evolution clean.

### Alternative 3: Fold `ParsedURL` Into `engine-and-connection-lifecycle.md` Stage `1c`

* **Pros:** One fewer PR; avoids introducing `job_config` and `url_job_config_keys` fields that Stage `1c` later replaces with flat `job_config_params` and `legacy_unprefixed_keys`.
* **Cons:** Bundles an uncontroversial, zero-dependency internal refactor into a large breaking/deprecation cutover (`google-cloud-bigquery>=3.48.0`, 49-parameter `dbapi.connect()`, deprecating 11 legacy URL keys and 6 `__init__` kwargs), delaying review and creating a much larger diff in `parse_url.py` and `test_parse_url.py`.
* **Reason for Rejection:** Splitting `ParsedURL` into its own small, self-contained PR lowers review risk and establishes the clean internal interface upfront.

### Alternative 4: Reject Repeated Query Keys (`tuple`) Across All Existing URL Parameters Now

* **Pros:** Replaces accidental `AttributeError` / `TypeError` on repeated query keys uniformly across `location`, `arraysize`, `credentials_path`, etc.
* **Cons:** Expands behavior changes beyond what is needed to introduce `ParsedURL` cleanly; broader repeated-key validation for new keys is already scoped in Lifecycle Stage `1c`, and legacy-key repeated-key hardening is tracked in Lifecycle Future Improvements.
* **Reason for Rejection:** Scoping repeated-key validation strictly to `user_supplied_client` (whose presence tracking touches that branch anyway) keeps this PR minimal and uncontroversial.

---

## Non-Functional Requirements

* **Security & Privacy:** Never include `url` or raw parameter values in the repeated `user_supplied_client` `ValueError` message (`create_connect_args()` runs before `_CredentialsHidingURL` wraps `engine.url`).
* **Performance:** Pure in-memory parsing with zero network or filesystem I/O; eliminates an unnecessary `QueryJobConfig()` allocation on unknown-key-only URLs without `dataset_id`.
* **Compatibility & Rollback:** Compatible with `python_requires=">=3.11"` and `sqlalchemy>=1.4.41,<3.0.0`, with zero dependency lower-bound changes. Rollback is a clean single-PR `git revert`.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`nox -s cover`) across SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and pass `nox -s lint lint_setup_py`.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| Undocumented external callers unpacking `parse_url()` as a 9-tuple | Raises `TypeError` after this PR merges. | `parse_url` is internal (absent from `__all__`, undocumented, zero callers outside `packages/sqlalchemy-bigquery`, and already expanded from 8 to 9 elements in `1.5.0`). Explicitly documented as internal via module docstring, `__all__ = []`, and release notes. |
| Repeated keys on legacy parameters other than `user_supplied_client` | Still raise existing `AttributeError` / `TypeError` (or forward raw `tuple` for string params) until addressed in downstream designs. | Intentionally out of scope to keep this PR minimal; new prefixed keys validate repeated keys in Lifecycle Stage `1c` and remaining legacy keys are tracked in Lifecycle Future Improvements. |
| `job_config` and `url_job_config_keys` are superseded in Lifecycle Stage `1c` | Stage `1c` replaces these two fields on `ParsedURL` with flat `job_config_params` and `legacy_unprefixed_keys`. | Because `ParsedURL` is an internal dataclass with one internal call site (`base.py`), evolving its fields in Stage `1c` is clean and mechanical. |
| Path shift if Public API Phase 1a merges first | File paths move from `sqlalchemy_bigquery/{parse_url,base}.py` to `sqlalchemy_bigquery/_core/{parse_url,base}.py`. | Mechanical path adjustment; zero logic impact. |

---

## Additional Resources

* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — downstream lifecycle roadmap (Stage `1c` evolves `ParsedURL` to flat `cparams`; Stage `1d` consumes `unknown_query_keys`).
* [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) — package visibility separation relocating private modules under `sqlalchemy_bigquery/_core/` (order-independent).
* [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) — downstream OAuth scope rollout building on `ParsedURL` and Lifecycle Stage `1`.
* [`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474) — prior `parse_url()` tuple expansion from 8 to 9 elements in `1.5.0`.
* Current source and tests: [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py).

---

## Future Improvements

* **Flat `cparams` URL expansion & deprecation tracking:** Handled in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1c` (adds `billing_project_id`, `default_job_creation_mode`, `prefer_bqstorage_client`, `client_options_params`, `job_config_params`, `legacy_unprefixed_keys`, and RFC 6749 §3.3 validation for `?client_options_scopes=`).
* **Unknown query key warnings & `2.0.0` rejection:** Handled in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1d` (`UnknownQueryParameterFutureWarning` consuming `unknown_query_keys`) and Stage `2` (`ValueError`).
* **Uniform repeated-key rejection across remaining legacy keys & unsupported URL slots (`username`, `password`, `port`):** Tracked under [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Future Improvements.

---

## Detailed Implementation Plan

### Target Files to Create/Modify

*(If [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) Phase 1a merges before this PR, apply items 1–2 under `sqlalchemy_bigquery/_core/{parse_url,base}.py` and import from `sqlalchemy_bigquery._core.parse_url` in item 3.)*

#### 1. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Internal URL parser (`ParsedURL` and `parse_url()`).
* **Proposed Changes:**
  * Add an internal-only module docstring stating that `parse_url` is not part of the public API (only symbols in `sqlalchemy_bigquery.__all__` and public submodules are public), and define `__all__ = []`.
  * Import `from dataclasses import dataclass` and define frozen `ParsedURL` with defaults on all 12 fields:
    `project_id`, `location`, `dataset_id`, `arraysize`, `credentials_path`, `credentials_base64`, `job_config`, `list_tables_page_size`, `user_supplied_client`, `user_supplied_client_present`, `url_job_config_keys`, `unknown_query_keys`.
  * Keep `parse_url.py` free of I/O, warnings, and circular imports.
  * When `"user_supplied_client"` is in `query`: set `user_supplied_client_present = True`, pop `raw_usc = query.pop("user_supplied_client")`, raise `ValueError("The 'user_supplied_client' URL query parameter must be specified at most once.")` if `not isinstance(raw_usc, str)`, and compute `user_supplied_client = raw_usc.lower() == "true"`.
  * Convert all 11 supported `QueryJobConfig` branches from `query[key]` reads to `raw_val = query.pop(key)` bound **before** `try:`, update all six `except` blocks (`dry_run`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`) to format `raw_val` instead of re-indexing `query[key]`, and append each popped key name to `job_config_keys: list[str]`.
  * Compute `url_job_config_keys = tuple(sorted(job_config_keys))`, `unknown_query_keys = tuple(sorted(query))`, and `job_config = job_config if (url_job_config_keys or dataset_id) else None`.
  * Replace all three tuple `return` statements with `ParsedURL(...)` (passing `user_supplied_client_present=user_supplied_client_present` on all three returns, including both early `if not query:` returns, and preserving `# noqa: C901`).

#### 2. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Single internal call site in `BigQueryDialect.create_connect_args()`.
* **Proposed Changes:**
  * Replace 9-tuple unpacking of `parse_url(url)` with `parsed = parse_url(url)` and read named attributes (`parsed.project_id`, `parsed.location`, `parsed.dataset_id`, `parsed.arraysize`, `parsed.credentials_path`, `parsed.credentials_base64`, `parsed.job_config`, `parsed.list_tables_page_size`, `parsed.user_supplied_client`). No runtime behavior change for valid URLs.

#### 3. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (Modify)

* **Type / Scope:** Unit tests for `ParsedURL`, key popping, and validation (100% branch coverage).
* **Proposed Changes:**
  * Import `URL` alongside `make_url` and import `ParsedURL` alongside `parse_url` (plus `dataclasses.FrozenInstanceError`).
  * Update `test_basic`, `test_all_values`, `test_empty_url`, `test_empty_with_non_config`, and `test_only_dataset` to assert named `ParsedURL` attributes instead of positional unpacking or `[6]` indexing.
  * Verify `ParsedURL()` empty defaults, immutability (`FrozenInstanceError`), `TypeError` on positional unpacking, and `parse_url_module.__all__ == []`.
  * Verify `url_job_config_keys`, `unknown_query_keys`, and `user_supplied_client_present` across all three return paths:
    * Empty remaining query without dataset (`bigquery:///?user_supplied_client=true`).
    * Empty remaining query with dataset (`bigquery:///ds?user_supplied_client=true`).
    * Non-empty remaining query (`bigquery://proj/ds?user_supplied_client=false&priority=BATCH&unknown=1`).
  * Verify repeated `user_supplied_client` tuples (`?user_supplied_client=true&user_supplied_client=false` and `URL.create("bigquery", query={"user_supplied_client": ["true"]})`) raise `ValueError` without echoing `url` or accompanying `credentials_base64`.
  * Verify `job_config is None` for unknown-key-only URLs without `dataset_id` (`bigquery:///?unknown=1`), and `isinstance(job_config, QueryJobConfig)` for both `bigquery://proj/ds` and `bigquery://proj/ds?unknown=1` (covering the `url_job_config_keys == ()` with truthy `dataset_id` branch under 100% branch coverage).
  * Confirm all six popped invalid-value `except` handlers (`dry_run`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`) still raise `ValueError` (not `KeyError`).

#### 4. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) & [`docs/designs/README.md`](./README.md) (Modify when this PR merges)

* **Type / Scope:** Companion design baseline and status update.
* **Proposed Changes:**
  * In `engine-and-connection-lifecycle.md`: update `Phase 2 — Step 4`, the `Unknown keys` row in `URL Query QueryJobConfig and Rejected Keys`, and `Appendix: Tracked Source Files & Maintenance` (`parse_url.py` adding `ParsedURL`) once implemented.
  * In `docs/designs/README.md` and this document's status header: update status from `Draft` to `Implemented` when merged.

### Explicitly Untouched Files

* [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — zero dependency changes.
* [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) and [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) — no public API exports or client-creation changes.
* [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), and [`docs/reference.rst`](../reference.rst) — purely internal refactor with no user-facing API change.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — untouched.

### Verification Plan

Run all commands from `packages/sqlalchemy-bigquery/`:

* **Unit Tests & 100% Branch Coverage (`.coveragerc`: `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting & Packaging Checks:**
  ```bash
  nox -s lint lint_setup_py
  ```
* **Sphinx Docs Check (confirm internal design docs remain excluded):**
  ```bash
  nox -s docs
  find docs/_build/html -iname '*design*'
  ```
