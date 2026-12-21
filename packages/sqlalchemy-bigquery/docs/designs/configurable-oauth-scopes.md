# Configurable OAuth Scopes for `sqlalchemy-bigquery` (Rollout Phases 0–1)

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-21
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the Rollout Phases 0–1 changes preparing for `2.0.0`.
* **Tracking:** Internal issue `b/581920240` (link a public GitHub issue if opened); prerequisite helper cleanup in [`googleapis/google-cloud-python#19297`](https://github.com/googleapis/google-cloud-python/issues/19297).
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-api-core>=2.25.0,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`. *(Sibling-package notes reflect `googleapis/google-cloud-python` monorepo `HEAD` unless stated otherwise.)*
* **Companion reference:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)

---

## Overview

`sqlalchemy-bigquery` requests three hardcoded OAuth scopes—`bigquery`, `cloud-platform`, and `drive`—for every BigQuery client it builds, and silently ignores `client_options.scopes` passed to `create_engine()`. *(Throughout this document, shorthand scope names omit the `https://www.googleapis.com/auth/` prefix; `bigquery` is covered by `cloud-platform`.)*

This design delivers three independent pull requests ahead of **Rollout Phase 2 (`2.0.0`, internal issue `b/581920240`)**, when the default narrows to `https://www.googleapis.com/auth/cloud-platform` (matching `google.cloud.bigquery.Client.SCOPE`). Rollout Phase 1 assumes the **Lazy `create_engine()` Lifecycle Migration (Stage 1, `1.x`)**—which moves `bigquery.Client` creation out of `create_connect_args()` into `BigQueryDialect.connect()` and deprecates `?user_supplied_client=...`—lands after Rollout Phase 0b and **before** Rollout Phase 1:

1. **Rollout Phase 0a (prerequisite PR):** Raise `google-api-core` to `>=2.46.0,<3.0.0` (consistent with this package's recent dependency lower bounds) and replace the local `_normalize_client_options()` helper with upstream `google.api_core.client_options.normalize_client_options()`.
2. **Rollout Phase 0b (prerequisite PR):** Change internal `parse_url()` from returning a positional 9-tuple to returning a frozen `ParsedURL` dataclass, keeping `parse_url.py` as the sole owner of URL query parsing. *(Shared prerequisite ahead of both Lazy Lifecycle Stage 1 and Rollout Phase 1; Phase 0a is independent and can merge in any order before Phase 1.)*
3. **External Prerequisite — Lazy `create_engine()` Lifecycle Stage 1 (`1.x`):** Moves `bigquery.Client` creation from `BigQueryDialect.create_connect_args()` into `BigQueryDialect.connect()` (one client per pooled `dbapi.Connection`, closed in `do_close()`), treats `cparams` as opaque (`create_connect_args()` returns `([], {})`), deprecates `?user_supplied_client=...`, and introduces shared `FutureWarning` infrastructure (`sqlalchemy_bigquery.exceptions` and `_helpers._find_caller_stacklevel()`).
4. **Rollout Phase 1 (feature PR):**
   * Honor `client_options.scopes` passed to `create_engine()` (as a `ClientOptions` instance or a `Mapping` with a `"scopes"` key).
   * Add a comma-separated `?scopes=...` URL query parameter for URL-only configurations.
   * Validate scope syntax, types, dual-channel conflicts, and deprecated `?user_supplied_client=true` + `scopes` eagerly at `create_engine()` time, and reject `connect_args={"client": ...}` + `scopes` with `ValueError` in `BigQueryDialect.connect()` before opening a DB-API connection or loading credentials.
   * Keep the 3-scope default when scopes are omitted and emit `DefaultScopesFutureWarning` (a `FutureWarning` subclass in `sqlalchemy_bigquery.exceptions`) when `create_bigquery_client()` constructs a dialect-managed client on checkout.
   * Document replacement semantics, credential-type behavior (including where `google-auth` ignores requested scopes), copy-ready literal scope URI examples, and downgrade caveats.

Rollout Phases 0–2 refer to this scope rollout and are distinct from both the five-phase connection call flow and the Lazy Lifecycle Migration stages in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

## The Problem

Today, callers cannot drop the Google Drive OAuth scope or prepare for a narrower default without building their own `bigquery.Client`. Doing so bypasses `sqlalchemy-bigquery`'s URL `QueryJobConfig`, `default_dataset`, `billing_project_id`, `client_options`, and `sqlalchemy/` user-agent configuration:

* **Unnecessary Google Drive scope by default:** Every client built by [`_helpers.create_bigquery_client()`](../../sqlalchemy_bigquery/_helpers.py) requests `drive` alongside `bigquery` and `cloud-platform`, even though `google.cloud.bigquery.Client.SCOPE` is `cloud-platform` only, including for workloads that do not query Drive-backed external tables.
* **`client_options.scopes` is silently ignored:** Since `1.19.0` ([`googleapis/google-cloud-python#19294`](https://github.com/googleapis/google-cloud-python/pull/19294)), `create_engine()` accepts `client_options`, whose `scopes` field overrides OAuth access-token scopes in `google-api-core`. Because `create_bigquery_client()` normalizes `client_options` *after* scoping credentials with hardcoded `_helpers.SCOPES`, `bigquery.Client.__init__` leaves those credentials unchanged and discards the caller's scopes with no error or warning.
* **No non-breaking migration path for `2.0.0`:** Dropping `drive` in a single release without an opt-in override and advance warning breaks existing workloads querying Drive-backed external tables, surfacing only as a `403` when such a table is queried. Custom URL-only CLIs and declarative UI connectors that do not expose `create_engine()` keyword arguments also need a way to set scopes before `2.0.0`.
* **Hidden credential-type gaps:** Several Application Default Credentials (ADC) types in `google-auth`—including authorized-user credentials from `gcloud auth application-default login` and Google Compute Engine (GCE) VM metadata credentials—ignore requested scopes silently. Without documentation, callers can assume passing `scopes` narrowed or widened those tokens.

## Goals

* **Rollout Phase 0a:** Eliminate the duplicated client-options helper by adopting `google.api_core.client_options.normalize_client_options()` on `google-api-core>=2.46.0,<3.0.0`.
* **Rollout Phase 0b:** Make the internal URL parser return a named, immutable `ParsedURL` record instead of a positional 9-tuple, and document that the module is non-public.
* **Rollout Phase 1 — scope configuration:** Allow callers to replace (not append to) the default OAuth scopes via `client_options.scopes` or URL `?scopes=...` across all credential branches in `create_bigquery_client()`, without mutating caller inputs.
* **Rollout Phase 1 — fail-fast validation:** Reject invalid container or element types with `TypeError`, and reject invalid scope syntax, empty scope values delivered in `url.query`, repeated URL `scopes` keys, simultaneous `?scopes=...` and `client_options.scopes`, and `scopes` alongside deprecated `?user_supplied_client=true` with `ValueError` eagerly in `create_engine()`—and reject `scopes` alongside `connect_args={"client": ...}` with `ValueError` in `BigQueryDialect.connect()`—before credential loading, without including `url` or raw scope strings in error text.
* **Rollout Phase 1 — advance warning:** Preserve the 3-scope default when scopes are omitted and the dialect builds a `bigquery.Client` (automatically skipped when `connect_args={"client": ...}` supplies a client or deprecated `?user_supplied_client=true` skips client creation), emitting a dedicated `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` pointing to the caller's frame (compatible with Python 3.11) so callers can suppress only this warning.
* **Rollout Phase 1 — documentation & verification:** Document the new public warning in the Sphinx API reference, document scope usage, credential-type behavior, SQLAlchemy `make_url()` blank-value handling, downgrade pins, and troubleshooting in [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst), update the companion lifecycle design document in each PR, and keep 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

## Non-Goals

* Narrowing the default scopes (dropping `drive` and `bigquery`) in this release; that happens in Rollout Phase 2 (`2.0.0`, internal issue `b/581920240`).
* Adding a top-level `create_engine(..., scopes=...)` keyword argument, a `scopes=` parameter on `create_bigquery_client()`, a `BigQueryDialect.engine_config_types` JSON parser for `.ini` files, an additive `extra_scopes` parameter, or an exported `DEFAULT_SCOPES` constant.
* Adding `logging.DEBUG` telemetry for client construction or scope resolution.
* Inspecting or narrowing ambient ADC scopes, or calling `credentials.refresh()` proactively when `credentials.scopes is None`.
* Changing `google.api_core.exceptions.DuplicateCredentialArgs` behavior when `client_options` specifies `credentials_file` or `api_key` alongside pre-loaded credentials.
* Modifying `google-cloud-bigquery` or `google-api-core`.
* Rejecting repeated URL query keys for parameters other than `scopes`, or adding `engine_config_types` coercers for scalar dialect keyword arguments such as `arraysize` and `list_tables_page_size`.

## Critical User Journeys (CUJs)

### CUJ 1: Retaining Google Drive Access Across the `2.0.0` Default Change

* **Given:** A user runs `sqlalchemy-bigquery` with a service account (SA) or Cloud Run / App Engine ADC against BigQuery external tables backed by Google Drive.
* **When:** The user upgrades to Rollout Phase 1 (`1.20.0`), sees `DefaultScopesFutureWarning` on first `engine.connect()`, and sets replacement scopes via `client_options={"scopes": (...)}` (or `?scopes=...`) containing `cloud-platform` (or `bigquery`) and `drive` (or `drive.readonly`).
* **Then:** The warning stops, the client requests Drive access without mutating caller objects, and the same configuration keeps working after upgrading to `2.0.0`.

### CUJ 2: Dropping `drive` (or Narrowing to `bigquery`) Before `2.0.0`

* **Given:** A user connects via `create_engine()` with `credentials_path`, `credentials_info`, `credentials_base64`, or Cloud Run ADC and wants to stop requesting `drive` before `2.0.0`.
* **When:** The user passes `client_options={"scopes": ("https://www.googleapis.com/auth/cloud-platform",)}` (or `bigquery` alone, after verifying external data sources do not require extra scopes such as `drive` or `devstorage.*`) and pins `sqlalchemy-bigquery >= 1.20.0` so a downgrade cannot re-widen scopes.
* **Then:** Both each dialect-created `bigquery.Client` and its auto-created `BigQueryReadClient` instances (from `google-cloud-bigquery-storage`) use credentials scoped only to the requested tuple, with no warning.

### CUJ 3: Filtering the Warning Without Permanently Pinning Scopes

* **Given:** A user has no Drive external tables and runs tests or services with warnings treated as errors (`-W error`).
* **When:** The user upgrades to Rollout Phase 1 and sees `DefaultScopesFutureWarning` pointing to their `engine.connect()` (or checkout/query) call site.
* **Then:** The user suppresses only `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` using the snippet shown in the warning (or `-W` / `PYTHONWARNINGS` / `pyproject.toml`), leaving unrelated `FutureWarning`s from SQLAlchemy or pandas active.

### CUJ 4: Configuring Scopes in URL-Only Connectors and `.ini` Files

* **Given:** A user configures a connector, BI tool, CLI, or `alembic.ini` file that passes a connection URL string (optionally alongside `sqlalchemy.credentials_path` or `create_engine(url, credentials_path=...)`) rather than arbitrary Python dictionaries.
* **When:** The user appends unencoded, comma-separated `?scopes=...` to the URL (using three slashes, `bigquery:///?scopes=...`, when omitting project and dataset). If the user must percent-encode characters inside a `configparser` `.ini` file, they double each `%` to `%%`. Alternatively, in Python-backed loaders such as Alembic's `env.py`, they call `engine_from_config(cfg, client_options={"scopes": (...)})`.
* **Then:** `parse_url()` strips leading and trailing whitespace around each segment, builds credentials with those replacement scopes, suppresses `DefaultScopesFutureWarning`, and removes `"scopes"` so it is not treated as a `QueryJobConfig` key.

### CUJ 5: Catching Misconfiguration Early

* **Given:** A developer passes `client_options={"scopes": "https://..."}`, `client_options={"scopes": []}`, `URL.create("bigquery", query={"scopes": ""})`, `?scopes=a,,b`, `?scopes=a&scopes=b`, both `?scopes=...` and `client_options.scopes`, scopes alongside deprecated `?user_supplied_client=true`, or scopes alongside `connect_args={"client": my_client}`.
* **When:** `create_engine()` (or `create_bigquery_client()` directly for `client_options.scopes`) runs for structural/dual-channel/`?user_supplied_client=true` errors, or `engine.connect()` runs when `connect_args={"client": my_client}` is supplied.
* **Then:** The call raises `TypeError` or `ValueError` before loading credentials or emitting `DefaultScopesFutureWarning`, without including `url` or raw scope strings in the error message.

## Technical Plan (Architecture)

### SQLAlchemy Integration Context

Relative to standard SQLAlchemy engine and connection behavior, three `sqlalchemy-bigquery` conventions (incorporating the Lazy `create_engine()` Lifecycle Stage 1 prerequisite; see [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)) govern this design:

* **Lazy client creation with eager zero-I/O validation:** `BigQueryDialect.create_connect_args()` runs inside `create_engine()` with zero I/O—parsing the URL, validating `client_options` and `scopes`, checking dual-channel and deprecated `?user_supplied_client=true` conflicts, snapshotting resolved client options onto the dialect, and returning `([], {})`. Credential loading, `create_bigquery_client()`, `DefaultScopesFutureWarning`, and `connect_args={"client": ...}` + `scopes` conflict checks run lazily inside `BigQueryDialect.connect()` when a pooled DB-API connection is opened (`engine.connect()`). `DialectEvents.do_connect` runs immediately before `BigQueryDialect.connect()`, while `create_mock_engine()` skips both hooks and custom `creator=` / `pool=` bypass `BigQueryDialect.connect()`.
* **Dialect keyword arguments vs. `connect_args`:** SQLAlchemy recommends `connect_args` for non-string DBAPI options, whereas `sqlalchemy-bigquery` takes `client_options` and `credentials_path` / `credentials_info` / `credentials_base64` as top-level `create_engine()` dialect keyword arguments (because the dialect builds `bigquery.Client`), and reserves `connect_args` for `client`, `bqstorage_client`, and `prefer_bqstorage_client`. `BigQueryDialect.__init__` does **not** accept a `credentials` Python object; pre-built credentials enter directly via `connect_args={"client": bq_client}` (without needing the deprecated `?user_supplied_client=true` flag).
* **SQLAlchemy `make_url()` blank-value stripping:** `create_engine()`, `engine_from_config()`, and `create_pool_from_url()` (2.0.10+) call `sqlalchemy.engine.url.make_url(url)` with `keep_blank_values=False` *before* calling `dialect.create_connect_args()`. String URLs containing `?scopes=` or bare `?scopes` have `"scopes"` dropped by SQLAlchemy and never reach `parse_url()` (see [Validation, Conflict & Check Ordering Rules](#validation-conflict--check-ordering-rules)).

### Component Overview & Call Flow

`normalize_client_options()` (from `google.api_core.client_options` after Phase 0a) returns `None` for `None`, returns a shallow copy for a `ClientOptions` instance, converts a `Mapping` via `from_dict()`, and raises `TypeError` on other types or `ValueError` on unknown option names.

| Rollout Phase | Component | Module | Role |
| :--- | :--- | :--- | :--- |
| 0a | Dependency floor | [`setup.py`](../../setup.py), [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) | Raise `google-api-core` to `>=2.46.0,<3.0.0` (and `==2.46.0` in constraints). |
| 0a | `normalize_client_options()` | [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | Delete local `_normalize_client_options()` and call upstream `google.api_core.client_options.normalize_client_options()`. |
| 0b | `ParsedURL`, `parse_url()` | [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) | Mark module non-public; replace the 9-tuple return value with a 9-field frozen `ParsedURL` dataclass; update [`base.py`](../../sqlalchemy_bigquery/base.py) caller. *(Shared prerequisite ahead of Lazy Lifecycle Stage 1 and Rollout Phase 1.)* |
| *(Prereq)* | Lazy `connect()` / `do_close()` & `exceptions` | [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), `sqlalchemy_bigquery/exceptions.py`, [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | Lazy Lifecycle Stage 1: defer `bigquery.Client` creation to `BigQueryDialect.connect()`, close dialect-owned clients in `do_close()`, deprecate `?user_supplied_client=...`, and establish `sqlalchemy_bigquery.exceptions` and `_find_caller_stacklevel()`. |
| 1 | `DefaultScopesFutureWarning` | `sqlalchemy_bigquery/exceptions.py`, [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) | Public `FutureWarning` subclass exported in `exceptions.__all__` and exposed via `sqlalchemy_bigquery.exceptions` (in root `__all__`), documented in [`docs/reference.rst`](../reference.rst). |
| 1 | `ParsedURL.scopes`, `_parse_scopes()` | [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) | Pop optional `"scopes"` before checking for an empty remaining query; reject non-`str` values; split on `","`, strip each segment, and delegate validation to `_helpers._validate_scopes()`. |
| 1 | `_SCOPE_TOKEN_RE`, `_validate_scopes()`, `_find_caller_stacklevel()` | [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | Validate container/element types, non-emptiness, and RFC 6749 §3.3 `scope-token` syntax (excluding `,`); return a deduplicated `tuple[str, ...]`; reuse (or define) Python 3.11-compatible `_find_caller_stacklevel()`. |
| 1 | `BigQueryDialect.create_connect_args()` | [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | Eagerly normalize `self.client_options` and validate `scopes` (zero I/O); reject dual-channel (`?scopes=...` + `client_options.scopes`) and deprecated `?user_supplied_client=true` + `scopes` with `ValueError`; snapshot merged effective `ClientOptions` and explicit-scopes flag without mutating `self.client_options`; return `([], {})`. |
| 1 | `BigQueryDialect.connect()` | [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | When caller supplies a `client` (via `connect_args={"client": ...}`, positional `cargs[0]`, or `DialectEvents.do_connect`), raise `ValueError` immediately if explicit `scopes` were configured (before any legacy compatibility warning or `super().connect()`); otherwise skip dialect client construction (no warning). When building a dialect-owned client, pass the snapshotted effective `ClientOptions` to `create_bigquery_client()`. |
| 1 | `create_bigquery_client()` | [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) | Signature unchanged. Normalize and validate `client_options` *before* credential loading; apply effective scopes across all three credential branches (`credentials_path`, `credentials_info` including decoded `credentials_base64`, and `google.auth.default()`); emit `DefaultScopesFutureWarning` after credential loading when scopes are omitted; construct `bigquery.Client`. |
| 1 | `create_job_config()` | [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | Add a 1-line inline comment noting that `google.auth.default()`'s returned credentials (imported as `auth` in `base.py`) are discarded intentionally when resolving a fallback `project_id` to qualify `default_dataset` on `QueryJobConfig`. |

The Rollout Phase 1 flow runs in four stages: (1) **Entry** calls `create_engine()` (or `engine_from_config()` / `create_pool_from_url()`), (2) **Parse & Validate (`create_connect_args`, eager, zero I/O)** extracts `?scopes=...`, validates `client_options.scopes`, enforces eager conflict checks, snapshots effective `ClientOptions`, and returns `([], {})`, (3) **Checkout & Connect Gate (`BigQueryDialect.connect`, lazy on `engine.connect()`)** checks for a caller-supplied `client` (raising `ValueError` if combined with explicit `scopes`, or skipping dialect client creation with no warning), and (4) **Load, Warn & Build (`create_bigquery_client`)** loads credentials, emits `DefaultScopesFutureWarning` when scopes are omitted, builds `bigquery.Client`, attaches a cloned `QueryJobConfig`, and delegates to `super().connect()`.

```mermaid
flowchart TD
    subgraph Entry["1. Entry (create_engine)"]
        EFC["engine_from_config(cfg, client_options=...)"] --> CE["create_engine(url, **kwargs)"]
        PY["create_engine() / create_pool_from_url()"] --> CE
    end

    subgraph Parse["2. Parse & Validate (create_connect_args — eager, zero I/O)"]
        PU["parse_url(url) -> ParsedURL"]
        NORM["normalize_client_options() & _validate_scopes()"]
        GATE{"Conflict (deprecated user_supplied_client + scopes, or both channels)?"}
        SNAP["Snapshot effective ClientOptions & explicit_scopes flag; return ([], {})"]
        ERR["Raise TypeError / ValueError"]

        PU -->|"invalid ?scopes"| ERR
        PU --> NORM
        NORM -->|"invalid"| ERR
        NORM --> GATE
        GATE -->|"yes"| ERR
        GATE -->|"no"| SNAP
    end

    subgraph Connect["3. Checkout Gate (BigQueryDialect.connect — lazy on engine.connect)"]
        SUP{"Caller supplied client (connect_args / cargs / do_connect)?"}
        SUP_SC{"explicit scopes configured?"}
        SUP_PASS["super().connect(*cargs, **cparams) — no warning, no dialect client"]
        USC{"deprecated user_supplied_client?"}

        SUP -->|"yes"| SUP_SC
        SUP_SC -->|"yes"| ERR
        SUP_SC -->|"no"| SUP_PASS
        SUP -->|"no"| USC
        USC -->|"yes"| SUP_PASS
    end

    subgraph Client["4. Load, Warn & Build (create_bigquery_client)"]
        VAL["normalize_client_options() & _validate_scopes()"]
        CREDS["Load credentials (SA with_scopes / google.auth.default)"]
        DEC{"explicit scopes?"}
        WARN["Emit DefaultScopesFutureWarning"]
        BQC["bigquery.Client(..., client_options=normalized) + cloned QueryJobConfig -> super().connect()"]

        VAL -->|"invalid"| ERR
        VAL --> CREDS
        CREDS --> DEC
        DEC -->|"no"| WARN
        DEC -->|"yes"| BQC
        WARN --> BQC
    end

    DIRECT["Direct create_bigquery_client() caller"] --> VAL
    CE --> PU
    SNAP -.->|"on engine.connect()"| SUP
    USC -->|"no"| VAL
```

### Public API & Internal Parser Contract

* **`sqlalchemy_bigquery.exceptions`:** Public module exporting `DefaultScopesFutureWarning(FutureWarning)` in `exceptions.__all__` (introduced by Lazy Lifecycle Stage 1 if shipped first, or created in Rollout Phase 1 if not yet present). Root [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) exposes `exceptions` in `__all__` so callers can import either `from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning` or `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning`.
  * *Convention note:* SQLAlchemy-ecosystem packages commonly use an `exc` module and `SAWarning(RuntimeWarning)` / `SADeprecationWarning(DeprecationWarning)`. This design places the warning in `exceptions` to follow Google Cloud Python convention—matching sibling package [`pandas_gbq/exceptions.py`](../../../pandas-gbq/pandas_gbq/exceptions.py), which hosts `LargeResultsWarning` and `PerformanceWarning`—and subclasses `FutureWarning` so the warning is visible by default (unlike `DeprecationWarning`) and signals an upcoming breaking default change (unlike `RuntimeWarning`).
  * Ensure [`docs/reference.rst`](../reference.rst) has an `Exceptions` subsection documenting `sqlalchemy_bigquery.exceptions` (already included in [`docs/index.rst`](../index.rst)'s `toctree` and indexed in `docfx` `toc.yml`, the YAML table of contents used for Google Cloud reference docs).
* **`parse_url()` and `ParsedURL` (Phase 0b):** Add a module docstring to `sqlalchemy_bigquery/parse_url.py` stating that `parse_url` is not part of the public API and that only symbols in `sqlalchemy_bigquery.__all__` and the `__all__` of public submodules (such as `sqlalchemy_bigquery.exceptions` and `sqlalchemy_bigquery.geography`) are public. Replace the 9-tuple with a frozen dataclass `ParsedURL` (Phase 1 adds `scopes: tuple[str, ...] | None = None`). Pop `"scopes"` only when present and *before* checking `if not query:` so a URL containing only `?scopes=...` does not allocate an empty `QueryJobConfig()`.

### Validation, Conflict & Check Ordering Rules

`ClientOptions` and `normalize_client_options()` in `google-api-core` do not validate `scopes` at runtime. `_helpers._validate_scopes()` enforces the shared Python-channel rules, and `parse_url._parse_scopes()` handles URL decoding/splitting and delegates to `_validate_scopes()`.

#### Channel-Level Rules

| Input | Result | Notes |
| :--- | :--- | :--- |
| `scopes is None` (or omitted in both channels) | `None` (omitted) | Uses `_helpers.SCOPES` and emits `DefaultScopesFutureWarning`. |
| Raw string URL `?scopes=` or bare `?scopes` passed to `create_engine()` / `make_url()` | `None` (omitted) | SQLAlchemy calls `urllib.parse.parse_qsl(..., keep_blank_values=False)` before `parse_url()` runs, dropping the key (and turning `?scopes=&scopes=a` into `"a"`). Falls back to `_helpers.SCOPES` with a warning and bypasses conflict checks. |
| `URL.create("bigquery", query={"scopes": ""})`, `url.update_query_dict({"scopes": ""})`, or `make_url(..., keep_blank_values=True)` (SQLAlchemy `>=2.1.6`) | `ValueError` | `"scopes": ""` survives in `url.query` and fails validation. Round-tripping through `str(url)` turns it back into a dropped string URL. |
| `client_options.scopes` is `str`, `bytes`, `bytearray`, `memoryview`, `set`, `frozenset`, `Mapping`, iterator, or non-iterable | `TypeError` | Checked *before* element types and emptiness (`scopes=""` raises `TypeError`). Requires `collections.abc.Sequence` excluding `(str, bytes, bytearray, memoryview)`. |
| `client_options.scopes` contains a non-`str` element (for example, `[123]`, `[None]`, `["", 123]`) | `TypeError` | Checked across all elements before emptiness/syntax so mixed `["", 123]` raises `TypeError`. |
| `client_options.scopes` is `[]` or `()` | `ValueError` | Prevents `bigquery.Client.__init__`'s `client_options.scopes or self.SCOPE` from silently falling back to `cloud-platform`. |
| `client_options.scopes` contains an empty string or disallowed character (`""`, `" a "`, `"a b"`, `"a,b"`, `'a"b'`, `"a\\b"`, `"a\nb"`, `"a\n"`, `"\x7f"`, `"café"`) | `ValueError` | Not stripped. Must match [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) `scope-token` excluding `,` (printable ASCII `0x21..0x7E` excluding `,`, `"`, and `\`, rejecting trailing `\n`). Prevents `[""]` bypassing length checks and inconsistent delimiter splitting in `google-auth`. |
| `client_options.scopes` contains valid `scope-token` `str` elements | Deduplicated `tuple[str, ...]` | Preserves insertion order; frozen `tuple` prevents post-call mutation of caller lists. The OAuth server checks whether each scope URI exists. |
| URL `?scopes=a&scopes=b` or `URL.create("bigquery", query={"scopes": seq})` for any sequence `seq` (including `["a"]` and `[]`) | `ValueError` | SQLAlchemy stores any non-`str` sequence passed to `URL.create()` as a `tuple`. Applies only to `scopes`. Error directs callers to pass a single comma-separated string. |
| URL `?scopes=%20`, `?scopes=+`, `?scopes=,a`, `?scopes=a,`, `?scopes=a,,b`, `?scopes=a%20b`, `?scopes=a+b`, `?scopes=a%22b`, `?scopes=caf%C3%A9` | `ValueError` | Split on `","`, strip leading and trailing whitespace around each segment with `str.strip()`, then validate via `_validate_scopes()`. *(Note: `str.strip()` strips ASCII control and Unicode whitespace such as `\r`, `\n`, `\t`, and `\u00a0`, matching existing `parse_url.py` `GROUP_DELIMITER` (`r"\s*\,\s*"`), and `parse_qsl` decodes `+` to space.)* |
| Decoded URL query `scopes=" a , b , a "` (for example, `?scopes=%20a%20,%20b%20,%20a%20`) | `("a", "b")` | Split on `","`, stripped with `str.strip()`, deduplicated preserving order. |

**Error-message redaction:** `create_connect_args()` runs *before* SQLAlchemy's `engine_created()` dialect hook wraps `engine.url` in `_CredentialsHidingURL` (which masks `credentials_base64` on stringification). No new `ValueError`, `TypeError`, or warning message may include `url` or any raw `scopes` string or segment (preventing leaks from double-encoded delimiters such as `%20%26credentials_base64=SECRET`, control-character log injection, or unbounded messages). Report only the violation kind, type name, and optional 0-based index—do not include a truncated preview.

#### Check Ordering Across `create_connect_args(url)` and `connect(*cargs, **cparams)`

**Eager stage (`BigQueryDialect.create_connect_args(url)` — zero I/O, runs at `create_engine()`):**

1. Parse `url` via `parse_url(url)` into `parsed`.
2. Normalize `self.client_options` via `normalize_client_options(self.client_options)` and validate `normalized.scopes` via `_helpers._validate_scopes(...)` eagerly so malformed `client_options` or invalid `scopes` raise `TypeError` / `ValueError` immediately at `create_engine()` time (including when deprecated `?user_supplied_client=true` is set, and without leaving caller dicts/lists exposed to post-`create_engine()` mutation).
3. If `parsed.user_supplied_client` and (`parsed.scopes is not None` or `co_scopes is not None`), raise `ValueError` directing callers to set scopes on their supplied `bigquery.Client`. Other `client_options` fields without `scopes` (such as `universe_domain`) remain governed by Lazy Lifecycle Stage 1's deprecation/warning rules.
4. If `parsed.scopes is not None` and `co_scopes is not None`, raise `ValueError` even when the values are equal, directing callers to pass scopes in only one channel. This is stricter than [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)'s general "unless equal" direction and is recorded there.
5. Build the snapshotted `effective_client_options` (never mutating `self.client_options` or caller `dict`, `MappingProxyType`, `ClientOptions`, or `list` objects) and `has_explicit_scopes = (parsed.scopes is not None or co_scopes is not None)`, compute URL-derived dialect settings into local variables, commit them atomically onto `self` only after all validation succeeds, and return `([], {})`.

**Lazy stage (`BigQueryDialect.connect(*cargs, **cparams)` — runs on `engine.connect()`):**

6. Check whether the caller supplied a `client` (via `connect_args={"client": ...}`, positional `cargs[0]`, or `DialectEvents.do_connect`):
   * If a caller-supplied `client` is present and `has_explicit_scopes` is `True`, raise `ValueError` immediately (before any legacy-option `FutureWarning` or `super().connect()`, with no `url` or raw scope strings in error text), directing callers to set scopes on their supplied `bigquery.Client`.
   * If a caller-supplied `client` is present and `has_explicit_scopes` is `False`, emit any Lazy Lifecycle Stage 1 legacy-option warnings and call `super().connect(*cargs, **cparams)` with no `DefaultScopesFutureWarning` and no dialect-created client.
7. If deprecated `user_supplied_client` skips dialect client creation, delegate to `super().connect(*cargs, **cparams)` with no warning and no dialect-created client.
8. Otherwise, call `_helpers.create_bigquery_client(..., client_options=effective_client_options)`, attach `client.default_query_job_config = self.create_job_config(cloned_job_config, client_project=client.project)`, track dialect ownership for `do_close()`, and delegate to `super().connect(*cargs, client=client, **cparams)` (closing `client` in `except:` if `create_job_config()` or `super().connect()` raises).

Because `self.*` is committed only after step 4 succeeds, any validation failure leaves `self` unchanged. `create_connect_args()` never overwrites or mutates `self.client_options` or caller `dict`, `MappingProxyType`, `ClientOptions`, or `list` objects.

#### Immutability & Forwarding Matrix

`create_bigquery_client()` also normalizes `client_options` and validates `scopes` *before* decoding `credentials_base64` or loading credentials, so direct callers fail before I/O. In `create_connect_args()`, `self.client_options` itself is never mutated; a normalized snapshot (with validated `tuple[str, ...]` scopes) is forwarded to `create_bigquery_client()` on checkout so post-`create_engine()` mutations to caller dicts/lists cannot alter subsequent pooled connections.

| `self.client_options` | URL `?scopes=...` | Passed to `create_bigquery_client()` on `connect()` | Forwarded to `bigquery.Client` | Warning emitted on `connect()`? |
| :--- | :--- | :--- | :--- | :--- |
| `None` | omitted | `None` | `None` | Yes |
| `opts` (no `scopes` or `scopes=None`) | omitted | shallow copy of `opts` (`scopes=None`) | shallow copy of `opts` (`scopes=None`) | Yes |
| `opts` with `scopes=["a"]` | omitted | shallow copy of `opts` with `scopes=("a",)` | shallow copy of `opts` with `scopes=("a",)` | No |
| `None` | `a` | fresh `ClientOptions(scopes=("a",))` | shallow copy with `scopes=("a",)` | No |
| `opts` (no `scopes` or `scopes=None`) | `a` | fresh shallow copy of `opts` with `scopes=("a",)` | shallow copy with `scopes=("a",)` | No |
| `opts` with `scopes=["a"]` | `a` or `b` | Not called (raises `ValueError` at step 4) | Not called | No |

### Warning Emission & `stacklevel`

* **Emission timing:** Emit `DefaultScopesFutureWarning` inside `create_bigquery_client()` (invoked lazily by `BigQueryDialect.connect()` at `engine.connect()` time) when `explicit_scopes is None`, *after* credential loading succeeds and immediately *before* constructing `bigquery.Client(...)`. Under `-W error`, real auth/configuration errors (invalid base64, missing key file, missing ADC) surface instead of being masked by `DefaultScopesFutureWarning`, and no `bigquery.Client` is created when the warning raises. *(Under `-W error` with valid credentials and omitted scopes, credential loading runs before the warning raises.)*
* **Caller-supplied clients & custom pools:**
  * Callers passing `connect_args={"client": my_client}` (without `?user_supplied_client=true`) or injecting `cparams["client"]` in `DialectEvents.do_connect` no longer build an unused dialect client or see `DefaultScopesFutureWarning`; if they also pass explicit `scopes`, `BigQueryDialect.connect()` raises `ValueError` on first `engine.connect()`.
  * Callers passing custom `creator=`, `pool=`, or a `DialectEvents.do_connect` listener returning a connection directly bypass `BigQueryDialect.connect()`: no unused dialect client is built and no `DefaultScopesFutureWarning` is emitted, though connect-time `scopes` conflict checks also cannot fire on those paths.
* **Unknown keyword arguments:** Because `create_connect_args()` no longer performs credential I/O or client construction, passing an unsupported top-level `create_engine(..., scopes=...)` (or `sqlalchemy.scopes` in an `.ini` file) fails directly with SQLAlchemy's `TypeError` without loading ADC or building a discarded client.
* **Python 3.11-compatible `stacklevel`:** Because `python_requires=">=3.11"`, `warnings.warn(..., skip_file_prefixes=...)` (Python 3.12+) is unavailable.
  * `_find_caller_stacklevel()` (shared with Lazy Lifecycle Stage 1) walks frames with `inspect.currentframe()` (deleting `frame` in `finally`), skipping `sqlalchemy_bigquery`, `sqlalchemy` (excluding `sqlalchemy.testing`), and `alembic` frames (matching SQLAlchemy's own warning helper).
  * Python's per-`(message, category, module, lineno)` deduplication therefore lands on the caller's `engine.connect()` / query checkout frame across `create_engine()`, `engine_from_config()`, `create_pool_from_url()` (2.0.10+), Alembic wrappers, and direct `create_bigquery_client()` calls. *(Multiple distinct `engine.connect()` call sites—or `-W always` under `NullPool` / `QueuePool` overflow—can emit the warning at each checkout site unless filtered by category.)*
  * Because `stacklevel` targets the caller's frame, `warnings.filterwarnings("ignore", module="sqlalchemy_bigquery")` will **not** suppress the warning; callers must filter by `category=DefaultScopesFutureWarning` (or their own module). Exact warning text and implementation live in [Detailed Implementation Plan](#detailed-implementation-plan).

### Credential-Type Enforcement & Downstream Clients

`google.auth.default()` calls `with_scopes_if_required()`, which applies `scopes` only when `isinstance(credentials, Scoped) and credentials.requires_scopes`:

| Credential type | Honors explicit `scopes`? | Notes |
| :--- | :--- | :--- |
| Service account (SA) JSON (`credentials_path`, `credentials_info`, `credentials_base64`, or ADC SA key) | **Yes** | Applied via `credentials.with_scopes(effective_scopes)`. |
| Cloud Run / App Engine / App Engine Flex metadata ADC | **Yes** | Metadata server accepts `?scopes=...` (joined with `,`). |
| GCE VM metadata ADC | **No** (bounded by VM access scopes) | Metadata server ignores requested scopes, yet `compute_engine.Credentials` stores the requested list on `_scopes`, `credentials.scopes`, and `credentials.has_scopes(...)` rather than the actual token scopes. |
| Authorized-user ADC (`gcloud auth application-default login`) | **No** (silently ignored) | `requires_scopes` is `False`; scopes are fixed at consent time (re-consent with `--scopes=...`). Local `gcloud` ADC cannot verify SA scope narrowing. |
| Impersonated SA JSON *without* embedded `"scopes"` | **Yes** | `requires_scopes` is `True` (applies to `gcloud auth application-default login --impersonate-service-account=...` when no scopes are embedded). |
| Impersonated SA JSON *with* embedded `"scopes"`, `external_account_authorized_user`, `gdch_credentials` (Google Distributed Cloud Hosted) | **No** (silently ignored) | `requires_scopes` is `False` (or non-`Scoped`). |
| Workload Identity Federation (WIF) / external account | **Yes** | When `GOOGLE_CLOUD_PROJECT` and `GCLOUD_PROJECT` are unset (even when the URL includes a project ID), `google.auth.default()` may call `get_project_id()` eagerly using the requested scopes; verify project discovery succeeds if narrowing to `bigquery`. |

* **Downstream `BigQueryReadClient`:** When `google.cloud.bigquery.dbapi.Connection` creates a `BigQueryReadClient` (BigQuery Storage Read API client from `google-cloud-bigquery-storage`), it calls `client._ensure_bqstorage_client()`. That helper does not forward `client_options.scopes`; custom scopes apply because `self._credentials` is already scoped. `BigQueryReadTransport.AUTH_SCOPES` accepts `bigquery` and `cloud-platform`. A caller-supplied `connect_args={"bqstorage_client": ...}` keeps its own credentials and scopes.
* **Other `ClientOptions` subfields:** `create_bigquery_client()` only modifies credential-related fields (`scopes`, plus `credentials_file` and `api_key` raising `google.api_core.exceptions.DuplicateCredentialArgs`). At monorepo `HEAD`, `universe_domain`, `api_endpoint`, `quota_project_id`, and `client_cert_source` are honored by `bigquery.Client` and `google-cloud-core` (shared client infrastructure package); `client_encrypted_cert_source`, `api_audience`, and `tracer_provider` are unused by `google-cloud-bigquery`. On the lower-bound `google-cloud-bigquery==3.20.1`, `universe_domain` is ignored when `api_endpoint` is set and `BigQueryReadClient` inheritance differs.
* **External data sources & scope delimiters:** `cloud-platform` covers BigQuery and other GCP services (bounded by IAM). Callers choosing `bigquery` alone should verify whether queries need extra scopes (for example, `drive` / `drive.readonly` for Drive external tables, or `devstorage.read_only` / `devstorage.read_write` for access scopes for Cloud Storage external tables on Compute Engine). `google-auth` escapes HTTP, query, and JSON framing (`jwt.encode`, `json.dumps`, and `urllib.parse.urlencode` via `compute_engine._metadata` / `google.auth._helpers.update_query`), but joins scope lists without escaping (`" ".join` in `service_account` / `sts.Client.exchange_token`; `",".join` in `_metadata.get_service_account_token`).
* **Unrecognized scope URIs & self-signed JWTs:** Syntactically valid typos fail with `400 RefreshError: invalid_scope` on first token refresh (or eagerly during WIF `get_project_id()`), except under self-signed JWTs (`BigQueryReadClient` and non-default universe domains enable `always_use_jwt_access=True`), where invalid scopes fail on the RPC (`PERMISSION_DENIED` / `UNAUTHENTICATED`).

### Usage Examples (Documentation Contract)

These four patterns form the public usage contract documented in `README.rst` and `docs/README.rst`:

```python
from sqlalchemy import create_engine, engine_from_config
from sqlalchemy.engine import URL
from google.api_core.client_options import ClientOptions

# 1. Keep Drive access via client_options dict (or ClientOptions(scopes=...))
engine = create_engine(
    "bigquery://my-project/my_dataset",
    client_options={
        "scopes": (
            "https://www.googleapis.com/auth/cloud-platform",
            "https://www.googleapis.com/auth/drive",  # or drive.readonly
        )
    },
)

# 2. Match the 2.0.0 default (cloud-platform only)
engine = create_engine(
    "bigquery://my-project/my_dataset",
    client_options=ClientOptions(
        scopes=("https://www.googleapis.com/auth/cloud-platform",)
    ),
)

# 3. URL-only connectors (unencoded; triple slash when omitting project/dataset)
engine = create_engine(
    "bigquery:///?scopes=https://www.googleapis.com/auth/cloud-platform,"
    "https://www.googleapis.com/auth/drive"
)

# Programmatic URL.create() requires drivername and a single comma-separated string
url = URL.create(
    "bigquery",
    host="my-project",
    query={"scopes": "https://www.googleapis.com/auth/cloud-platform"},
)

# 4. Python-backed config loader (for example, Alembic env.py)
engine = engine_from_config(
    {"sqlalchemy.url": "bigquery://my-project/my_dataset"},
    prefix="sqlalchemy.",
    client_options={"scopes": ("https://www.googleapis.com/auth/cloud-platform",)},
)
```

```ini
# URL-based .ini configuration (also works alongside sqlalchemy.credentials_path)
[alembic]
sqlalchemy.url = bigquery://my-project/my_dataset?scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/drive
```

In `.ini` files parsed by `configparser`, prefer unencoded scope URIs; a `%` in a percent-encoded sequence triggers `configparser.InterpolationSyntaxError` unless doubled to `%%`.

## Alternatives Considered

### Input Channels & Public API

#### Rely solely on `connect_args={"client": ...}`

* **Pros:** Zero new code or API surface; works today for Python callers (without needing deprecated `?user_supplied_client=true` once Lazy Lifecycle Stage 1 lands).
* **Cons:** Forces callers to construct their own `bigquery.Client`, bypassing URL `QueryJobConfig`, `default_dataset`, `billing_project_id`, `client_options`, and `sqlalchemy/` user-agent configuration. Does not work in URL-only connectors or `.ini` files.
* **Reason for Rejection:** Leaves URL-only configurations with no migration path before `2.0.0`.

#### Add a top-level `create_engine(..., scopes=...)` keyword argument

* **Pros:** Mirrors the `?scopes=...` URL query parameter name.
* **Cons:** Duplicates `client_options.scopes` (shipped in `1.19.0`) and introduces a third input channel requiring three-way conflict checks.
* **Reason for Rejection:** `client_options.scopes` already covers Python `create_engine()` callers without expanding the dialect signature.

#### Honor `client_options.scopes` without URL `?scopes=...`

* **Pros:** Smaller surface area; avoids URL splitting rules and blank-value caveats.
* **Cons:** Connectors and CLIs accepting only a connection URL string cannot pass a `client_options` dictionary or `ClientOptions` object.
* **Reason for Rejection:** URL-only connectors need a way to set scopes before `2.0.0`.

#### Add `BigQueryDialect.engine_config_types` to parse JSON `sqlalchemy.client_options` in `.ini` files

* **Pros:** Lets `.ini` files specify `sqlalchemy.client_options = {"scopes": [...]}` without editing Python code.
* **Cons:** Diverges from SQLAlchemy's scalar-only `engine_config_types` convention (`DefaultDialect` uses `asint`, `asbool`, `bool_or_str`; only `mssql` extends it, with one boolean). Introduces a third serialization format for a class containing non-JSON-representable fields (`client_cert_source`, `client_encrypted_cert_source`, `tracer_provider`). Breaks error parity with `create_engine()` (`engine_from_config()` merges `**kwargs` after setting `_coerce_config=True`, raising `JSONDecodeError` instead of `TypeError` on `client_options="invalid"` and accepting JSON `null` as `None`). Exposes `google.api_core.client_options.from_dict()`'s `setattr` surface to `.ini` files.
* **Reason for Rejection:** `.ini` callers can already set `?scopes=...` in `sqlalchemy.url` (including alongside `sqlalchemy.credentials_path`), and Python-backed loaders can pass `client_options=...` to `engine_from_config()`.

#### Use repeated URL query keys (`?scopes=a&scopes=b`) instead of comma-separated values

* **Pros:** Matches SQLAlchemy's native `URL.create("bigquery", query={"scopes": ["a", "b"]})` and `URL.query` tuple convention without choosing an inline delimiter.
* **Cons:** Diverges from existing multi-value parameters in [`parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (`clustering_fields`, `schema_update_options`, which split on commas) and produces longer connection strings.
* **Reason for Rejection:** Comma-separated values match existing `parse_url.py` conventions, and standard Google OAuth scope URIs contain no commas.

#### Export a public `DEFAULT_SCOPES` constant

* **Pros:** Lets callers avoid copying scope URI strings.
* **Cons:** Adds a public constant scheduled to change in `2.0.0`; callers passing `DEFAULT_SCOPES` would still lose `drive` on upgrade unless a separate legacy constant were kept.
* **Reason for Rejection:** Literal scope URI strings make requested scopes explicit and keep working across `2.0.0`.

### Semantics, Validation & Conflict Rules

#### Make `scopes` additive (or add `extra_scopes`) instead of replacing defaults

* **Pros:** Callers keeping `drive` cannot accidentally drop BigQuery access by passing only `drive`.
* **Cons:** Conflicts with `ClientOptions.scopes` replacement semantics in `google-api-core` and cannot remove `drive` or `cloud-platform` from the default set.
* **Reason for Rejection:** Letting callers drop `drive` before `2.0.0` is a primary goal, and matching `ClientOptions.scopes` keeps behavior consistent across Google Cloud Python clients.

#### Allow equal values across `?scopes=...` and `client_options.scopes`

* **Pros:** Aligns with [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)'s general preference to fail on differing values across channels, and tolerates callers duplicating identical scope lists.
* **Cons:** Hides redundant configuration drift and requires choosing ordered (`tuple`) vs. unordered (`frozenset`) equality semantics.
* **Reason for Rejection:** Unconditional `ValueError` enforces a single source of truth (matching `google.api_core.exceptions.DuplicateCredentialArgs`). Relaxing to allow equal sets later is non-breaking; tightening later is breaking.

#### Reject `?scopes=...` when keyword credentials (`credentials_path`, `credentials_info`, `credentials_base64`) are supplied

* **Pros:** Prevents an untrusted URL from adding `?scopes=...` onto caller-supplied service-account keys.
* **Cons:** `BigQueryDialect.__init__` does not accept a pre-built `credentials` Python object (those pass only via `connect_args={"client": ...}`, which rejects explicit `scopes` in `BigQueryDialect.connect()`, or deprecated `?user_supplied_client=true`, which rejects `scopes` eagerly in `create_connect_args()`); `create_bigquery_client()` always constructs a fresh `service_account.Credentials` from those arguments and calls `.with_scopes(...)`. Banning `?scopes=...` breaks `create_engine(os.environ["DATABASE_URL"], credentials_path=...)` and `.ini` pairing of `sqlalchemy.url = ...?scopes=...` with `sqlalchemy.credentials_path`. Moreover, `create_engine()` is not a sandbox for untrusted URLs (it accepts `plugin=` entry points, `?destination=`, and `?scopes=...` under ADC).
* **Reason for Rejection:** Keep the untrusted-URL rule uniform across ADC and keyword credentials (sanitize untrusted URLs or pin `client_options={"scopes": ...}`).

#### Treat `client_options.scopes` strings as fully opaque (or reject only `""`, whitespace, and `,`)

* **Pros:** Avoids syntax checks for characters `google-auth` already escapes.
* **Cons:** Fully opaque strings let `[""]` bypass length checks and let `["a b"]` or `["a,b"]` split silently into multiple scopes on one credential type while failing on another. Rejecting only `""`, whitespace, and `,` still allows quotes, backslashes, and non-printable/non-ASCII characters outside RFC 6749 §3.3 `scope-token`.
* **Reason for Rejection:** A single RFC 6749 §3.3 `scope-token` (excluding `,`) regex prevents both issues while leaving semantic scope validation to the OAuth server.

### Rollout, Default Target & Warnings

#### Drop `drive` immediately in a single release

* **Pros:** Removes the default `drive` scope without a warning window or transitional code.
* **Cons:** Breaks existing Drive external-table workloads on upgrade, surfacing only as `403` errors at query time.
* **Reason for Rejection:** A phased rollout gives callers an opt-in override and advance warning before `2.0.0`.

#### Narrow the `2.0.0` default to `bigquery` only (instead of `cloud-platform`)

* **Pros:** Requests a narrower OAuth scope than `cloud-platform` (`BigQueryReadTransport.AUTH_SCOPES` accepts `bigquery` alone).
* **Cons:** Excludes scopes needed by some external data sources (such as `devstorage.*` for access scopes for Cloud Storage external tables on Compute Engine), can break WIF `get_project_id()` when `GOOGLE_CLOUD_PROJECT`/`GCLOUD_PROJECT` are unset, and keeps `_helpers.SCOPES` diverging from `bigquery.Client.SCOPE`.
* **Reason for Rejection:** Matching `bigquery.Client.SCOPE` (`cloud-platform`) lets Rollout Phase 2 delete `_helpers.SCOPES` and keeps IAM as the primary authorization boundary.

#### Stop pre-scoping ADC in Rollout Phase 1

* **Pros:** Delegates scope application to `bigquery.Client` immediately.
* **Cons:** When scopes are omitted, `bigquery.Client` would fall back to `cloud-platform` only, silently dropping `drive` before `2.0.0` and failing unit tests backed by `AnonymousCredentialsWithProject` (a test helper in [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py)).
* **Reason for Rejection:** Breaks backward compatibility in `sqlalchemy-bigquery` `1.x`.

#### Proactively call `credentials.refresh()` and warn when ADC lacks requested scopes

* **Pros:** Surfaces missing scopes on authorized-user ADC (when `credentials.scopes is None`) before the first query.
* **Cons:** Adds network I/O, latency, and token-endpoint quota usage to `create_engine()`, breaks offline tests (`AnonymousCredentials` lacks `.scopes`), and produces false-positive warnings where the broader `cloud-platform` scope covers `bigquery` server-side.
* **Reason for Rejection:** Avoid adding network side effects at engine creation time; document `google-auth`'s credential-type behavior instead.

#### Emit plain `FutureWarning`, `DeprecationWarning`, `SAWarning`, or export at the package root

* **Pros:** Plain `FutureWarning` avoids a new class; `DeprecationWarning` / `SADeprecationWarning` matches SQLAlchemy deprecation warnings; exporting at `sqlalchemy_bigquery` avoids a new submodule for one transitional warning.
* **Cons:** `DeprecationWarning` is hidden by default outside `__main__`. Plain `FutureWarning` cannot be filtered without silencing unrelated `FutureWarning`s or matching message text. `SAWarning` subclasses `RuntimeWarning` rather than signaling an upcoming breaking default change. Flat root export diverges from the `exceptions` module convention used across Google Cloud Python libraries (including `pandas_gbq.exceptions`).
* **Reason for Rejection:** `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning(FutureWarning)` is visible by default, filterable by category, and matches Google Cloud Python's `exceptions` module convention.

### Internal Contracts & Dependencies

#### Keep `parse_url()` returning a 9-tuple (or split `?scopes` out via `url.difference_update_query`)

* **Pros:** Preserves positional unpacking in existing tests.
* **Cons:** A 10-tuple is error-prone to unpack; stripping `?scopes` outside `parse_url.py` splits URL query parsing across two modules and breaks `MagicMock` tests with plain-`dict` `.query` unless guarded. `parse_url` is not in `__all__`, is undocumented, has zero callers outside `packages/sqlalchemy-bigquery`, and already changed from 8 to 9 elements in `1.5.0` ([`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474)).
* **Reason for Rejection:** Returning a frozen `ParsedURL` dataclass in its own standalone Rollout Phase 0b PR enforces named access while keeping the Phase 1 scopes PR minimal.

#### Keep local `_helpers._normalize_client_options()` on `google-api-core>=2.25.0`

* **Pros:** Avoids raising `google-api-core` by 21 minor versions (`2.25.0` to `2.46.0`, released 2026-12-07) and adding the mandatory `opentelemetry-api>=1.44.0,<2.0.0` dependency (which can block callers pinned to older OpenTelemetry releases).
* **Cons:** Retains a duplicated helper and `#19297`, and keeps older `google-api-core` versions in the supported test and dependency surface.
* **Reason for Rejection:** Keeping callers on recent `google-api-core` reduces testing and maintenance surface and matches `setup.py`'s existing recent lower bounds (`certifi>=2026.10.18`, `cryptography>=50.0.2`, `google-auth>=2.55.2`, `protobuf>=6.33.5`, `requests>=2.33.0`). Shipping it in Rollout Phase 0a keeps it independently reviewable and revertible.

## Non-Functional Requirements

* **Security & Privacy:** `URL` objects (which may contain `credentials_base64`), raw `scopes` strings/segments, credential file paths, and credential payloads must never appear in new exception messages or `DefaultScopesFutureWarning`. Caller `dict`, `MappingProxyType`, `ClientOptions`, and `list` inputs must never be mutated, and merged scopes remain an immutable `tuple[str, ...]`.
* **Performance & Latency:** Validation and conflict checks must perform zero network or filesystem I/O and execute before credential loading. URLs containing only `?scopes=...` must not allocate an empty `QueryJobConfig()`.
* **Compatibility & SemVer:** Rollout Phase 1 retains the 3-scope default, keeps `create_bigquery_client()`'s signature unchanged, and never mutates `self.client_options` or caller inputs. It introduces intentional strictness/bug-fix rejections for previously ignored `1.19.0` inputs (see [Risks & Limits](#risks--limits)). All changes remain compatible with `python_requires=">=3.11"` and `sqlalchemy>=1.4.41,<3.0.0`.
* **Rollout & Rollback:** Rollout Phases 0a, 0b, and 1 ship as separate PRs so each can be validated and reverted independently.
* **Test Coverage & Docs Checks:** All three PRs must maintain 100% branch coverage as enforced by [`.coveragerc`](../../.coveragerc) (`nox -s cover`), and pass `nox -s lint lint_setup_py`, `nox -s docs` (`sphinx-build -W`), and (for Phase 1) `nox -s docfx`.

## Risks & Limits

| Risk or Limit | Impact | Mitigation / Residual Limit |
| :--- | :--- | :--- |
| `google-api-core>=2.46.0` lower-bound increase (Rollout Phase 0a; `2.46.0` released 2026-12-07) | Compared to `2.25.0`, `2.46.2` adds a mandatory runtime dependency `opentelemetry-api>=1.44.0,<2.0.0` and raises `googleapis-common-protos` (`>=1.56.2` → `>=1.69.2`), `proto-plus` (`>=1.22.3` → `>=1.26.1`), and `[grpc]` `grpcio` / `grpcio-status` (`>=1.49.1` → `>=1.59.0` on Python `>=3.11`). Callers pinned to older `opentelemetry-api` (for example, Airflow or dbt providers) cannot upgrade to Phase 1 without upgrading it. | Isolate in Rollout Phase 0a. Existing `testing/constraints-3.11.txt` pins (`protobuf==6.33.5`, `requests==2.33.0`, `grpcio==1.59.0`, `google-auth==2.55.2`, `google-cloud-bigquery-storage==2.29.0`) do not conflict; verify exact `2.46.0` metadata and `unit-3.11` during Phase 0a. |
| SQLAlchemy drops blank `?scopes=` and bare `?scopes` in string URLs | `create_engine("bigquery:///?scopes=")` (including unset template variables such as `?scopes=${BQ_SCOPES}`) and `str(URL.create("bigquery", query={"scopes": ""}))` lose `"scopes"` in `make_url()`, silently falling back to the 3-scope default (with warning) and bypassing conflict checks. `?scopes=&scopes=a` becomes `"a"`. | Reject `""` when present in `url.query` (`URL.create` or `make_url(..., keep_blank_values=True)` on SQLAlchemy `>=2.1.6`). Document the `?scopes=${BQ_SCOPES}` and `?scopes=&scopes=a` caveats in `README.rst`. |
| Downgrade from Rollout Phase 1 (`1.20.0`) to `<=1.19.0` | On `1.19.0`, both `client_options.scopes` and `?scopes=...` are silently ignored, re-widening tokens to include `drive` (and causing `?scopes=...` to allocate an empty `QueryJobConfig()`). On `<1.19.0`, `client_options` raises `TypeError`, while URL-only `?scopes=...` is still silently ignored and re-widens tokens. | Document the minimum-version pin (`sqlalchemy-bigquery >= 1.20.0`) in `README.rst`, `docs/README.rst`, and release notes for callers relying on narrowed scopes. |
| Intentional strictness rejections for previously ignored `1.19.0` inputs | Combining `scopes` with `connect_args={"client": ...}` (at `engine.connect()`) or deprecated `?user_supplied_client=true` (at `create_engine()`), passing malformed `client_options`, passing invalid `client_options.scopes`, or passing previously ignored narrow/typo `client_options.scopes` now raises an error instead of succeeding silently. | Note in release notes as intentional bug-fix/strictness changes; keep client-supplied + `scopes` rejection uniform across both channels (`?scopes=...` and `client_options.scopes`). |
| Full `URL` / `credentials_base64` leakage and raw-scope injection | `create_connect_args()` runs before `_CredentialsHidingURL` wraps `engine.url`; double-encoded delimiters (such as `%20%26credentials_base64=SECRET`) or control characters in invalid `?scopes=...` would leak or forge logs if echoed in errors. | Omit both `url` and raw `scopes` strings/segments from all new `ValueError`, `TypeError`, and warning messages. |
| Untrusted URLs supplying `?scopes=...` | Under both ADC and keyword credentials (`credentials_path`, `credentials_info`, `credentials_base64`), an untrusted connection URL can include `?scopes=...`. | Applications accepting untrusted URLs must strip untrusted query parameters or pin `client_options={"scopes": ...}` (which rejects any injected `?scopes=...` with `ValueError`). |
| Passing only `drive` (without `cloud-platform` or `bigquery`) | Because `scopes` replaces defaults, passing only `drive` drops BigQuery API access. | Document this pitfall with copy-ready examples in `README.rst` and `docs/README.rst`. |
| `DefaultScopesFutureWarning` under `-W error` | Upgrading to Rollout Phase 1 fails callers running with `-W error` on first `engine.connect()` when scopes are omitted and the dialect builds a client. | Emit inside `create_bigquery_client()` after credential loading succeeds so auth errors surface first; callers supplying `connect_args={"client": ...}` no longer receive the warning; export a dedicated subclass with caller-frame `stacklevel` and a copy-ready `warnings.filterwarnings` snippet in the message. |
| RFC 6749 §3.3 `scope-token` (excluding `,`) check & typo scopes | Rejects outer whitespace in `client_options.scopes` and any non-ASCII, quoted, or comma-containing scope; syntactically valid typos fail on token refresh (`400 invalid_scope`) or RPC (self-signed JWTs). | Matches RFC 6749 §3.3 and `google-auth`'s metadata comma delimiter (all standard Google scopes pass). Document the rule and troubleshooting in `README.rst`. |
| Silent no-ops on non-`Scoped` / fixed-scope ADC | Authorized-user ADC, GCE VM metadata ADC, impersonated SA JSON with embedded `"scopes"`, and other non-`Scoped` credential types (`external_account_authorized_user`, `gdch_credentials`) ignore requested scopes without error (and GCE reports requested scopes on `credentials.scopes` / `has_scopes()`). | Publish the credential-type table and warn that local `gcloud` ADC cannot verify SA scope narrowing. |
| Custom `creator=`, `pool=`, or `do_connect` returning a connection directly | SQLAlchemy bypasses `BigQueryDialect.connect()` on these paths, so no dialect client is constructed and connect-time `scopes` conflict checks cannot run. | Document as standard SQLAlchemy behavior; eager syntax/type/dual-channel validation still runs in `create_connect_args()`. `connect_args={"client": ...}` (and `do_connect` mutating `cparams["client"]`) *are* checked in `BigQueryDialect.connect()`. |
| Unknown query key `?scope=` (singular) | Emits Lazy Lifecycle Stage 1's unknown-query-key `FutureWarning` in `1.x` (becoming `ValueError` in `2.0.0`); in `1.x`, the caller still falls back to `_helpers.SCOPES` and sees `DefaultScopesFutureWarning` on `engine.connect()`. | Document the plural `?scopes=` spelling; unknown-key warnings (`1.x`) and rejection (`2.0.0`) are owned by the Lazy Lifecycle migration. |
| Undocumented external callers unpacking `parse_url()` as a 9-tuple | Raises `TypeError` after Rollout Phase 0b. | `parse_url` is internal (not in `__all__`, undocumented, zero callers outside this package). Document non-public status in the module docstring and note in release notes. |
| Unscoped `google.auth.default()` when `client.project == ""` | Occurs only when `client.project` is an empty string, not `None` (`google-cloud-core`'s `_ClientProjectMixin` rejects `None`). Under WIF, `google.auth.default()` skips `get_project_id()` and returns `None`, yielding `default_dataset="None.<dataset_id>"` if `dataset_id` is set. | Document as a known limit. |
| Monorepo `HEAD` vs. declared `google-cloud-bigquery>=3.20.1` | Sibling-package notes reflect monorepo `HEAD`; `3.20.1` differs on `universe_domain` + `api_endpoint` and `BigQueryReadClient` inheritance. | Verify against `testing/constraints-3.11.txt` during `unit-3.11` and limit `bigquery.Client` interaction to standard `credentials` and `client_options`. |

## Additional Resources

* [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) — companion design document covering SQLAlchemy engine creation, dialect registration, credential precedence, and `parse_url()`.
* [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), and [`docs/reference.rst`](../reference.rst) — package user guide (and mirrored Sphinx copy) and Sphinx API reference.
* [`setup.py`](../../setup.py) and [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) — dependency bounds and minimum-version constraints.
* [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py) and [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) — existing `client_options` identity and `BigQueryDialect` unit tests.
* [`googleapis/google-cloud-python#19294`](https://github.com/googleapis/google-cloud-python/pull/19294) — PR that added `client_options` in `1.19.0`.
* [`googleapis/google-cloud-python#19297`](https://github.com/googleapis/google-cloud-python/issues/19297) — issue tracking removal of `_normalize_client_options()`.
* [`googleapis/python-bigquery-sqlalchemy#474`](https://github.com/googleapis/python-bigquery-sqlalchemy/issues/474) — prior `parse_url()` tuple expansion in `1.5.0`.
* [RFC 6749 §3.3 — Access Token Scope](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) — `scope-token` grammar.
* [SQLAlchemy Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) (`create_engine()`, `URL`, `engine_from_config()`, `create_pool_from_url()`) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html) (`Engine` / `Connection` usage, transactions, and raw DBAPI connections).

## Future Improvements

* **Rollout Phase 2 (`2.0.0`, internal issue `b/581920240`):** Warning-window timing is decided in `b/581920240`. Drop `drive` and `bigquery` from the default (keeping only `cloud-platform`), remove `_helpers.SCOPES` and `DefaultScopesFutureWarning` emission (deciding whether to keep or remove the warning class during `2.0.0` release planning), and evaluate delegating ADC creation directly to `bigquery.Client` (which would also stop `DuplicateCredentialArgs` when `client_options` sets `credentials_file` or `api_key` alongside ADC).
* **Scalar `engine_config_types` coverage:** Extend `BigQueryDialect.engine_config_types` with scalar coercers for dialect keyword arguments such as `arraysize` and `list_tables_page_size` (using `util.immutabledict({**DefaultDialect.engine_config_types, ...})` so static typing passes on SQLAlchemy `2.1+`, where `engine_config_types` is typed `Mapping[str, Any]`).
* **Stricter URL query validation:** Reject repeated URL query keys for parameters other than `scopes` (unrecognized query key warnings in `1.x` and rejection in `2.0.0` are tracked under the Lazy Lifecycle migration in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)).
* **Drop EOL SQLAlchemy 1.x:** Tracked independently; because SQLAlchemy 1.x is end-of-life, dropping it can merge in any `sqlalchemy-bigquery` `1.x` release without blocking this design.

---

## Detailed Implementation Plan

### Target Files to Create/Modify

Canonical merge sequence: **Rollout Phase 0a** (independent) and **Rollout Phase 0b (`ParsedURL`)** → **Lazy `create_engine()` Lifecycle Stage 1** (in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)) → **Rollout Phase 1 (Configurable OAuth Scopes)** → **`2.0.0`** (Lazy Lifecycle Stage 2 + Scopes Rollout Phase 2). Relative file links resolve from `docs/designs/configurable-oauth-scopes.md`; files marked *(Create/Modify)* may already exist if introduced by Lazy Lifecycle Stage 1.

#### Rollout Phase 0a PR — Adopt Upstream `normalize_client_options()`

##### 1. [`setup.py`](../../setup.py) (Modify)

* **Type / Scope:** Package dependency configuration.
* **Proposed Changes:** Raise `google-api-core` in `install_requires` (line 115) from `>= 2.25.0, <3.0.0` to `>= 2.46.0, <3.0.0` so `google.api_core.client_options.normalize_client_options()` (added in `2.46.0`, 2026-12-07) is available at the lower bound.

##### 2. [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) (Modify)

* **Type / Scope:** Minimum-version test constraints.
* **Proposed Changes:** Raise `google-api-core==2.25.0` (line 11) to `google-api-core==2.46.0`. Verify exact `2.46.0` `Requires-Dist` metadata (including mandatory `opentelemetry-api>=1.44.0,<2.0.0`) and confirm dependency resolution against the remaining pins (`google-auth`, `google-cloud-bigquery`, `google-cloud-bigquery-storage`, `grpcio`, `protobuf`, `requests`, `sqlalchemy==1.4.41`) during `unit-3.11`.

##### 3. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** Internal client-construction helper.
* **Proposed Changes:** Delete `_normalize_client_options()` and its `TODO` referencing issue `#19297`, remove the unused `copy` import, and replace the call in `create_bigquery_client()` with `client_options_lib.normalize_client_options(client_options)`. *(Zero test files import `_normalize_client_options` directly.)*

##### 4. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Companion design document.
* **Proposed Changes:** Replace references to `_normalize_client_options()` with `google.api_core.client_options.normalize_client_options()` in Phase 2 Step 6, the `Traces of Two Implemented Parameters` introduction and `client_options` trace, the `client_options` row of the `Connection and Client Parameters` table, and the `_helpers.py` row of `Tracked Source Files & Maintenance`.

#### Rollout Phase 0b PR — Return `ParsedURL` Dataclass from `parse_url()`

##### 5. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Internal URL parser.
* **Proposed Changes:**
  * Add a module docstring stating that `parse_url` is not part of the public API and that only symbols listed in `sqlalchemy_bigquery.__all__` and the `__all__` of public submodules (such as `sqlalchemy_bigquery.geography` and, in Phase 1, `sqlalchemy_bigquery.exceptions`) are public.
  * Import `from dataclasses import dataclass`. Define a frozen `dataclass` with the existing 9 fields:
    ```python
    @dataclass(frozen=True)
    class ParsedURL:
        project_id: str | None
        location: str | None
        dataset_id: str | None
        arraysize: int | None
        credentials_path: str | None
        credentials_base64: str | None
        job_config: QueryJobConfig | None
        list_tables_page_size: int | None
        user_supplied_client: bool = False
    ```
  * Replace all three tuple `return` statements (lines 114, 126, 276) with `ParsedURL(...)`. Preserve the existing `# noqa: C901` comment on `parse_url()` (note `.flake8` does not set `max-complexity`).

##### 6. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** SQLAlchemy dialect caller of `parse_url()`.
* **Proposed Changes:** Replace positional tuple unpacking of `parse_url(url)` in `BigQueryDialect.create_connect_args()` with `parsed = parse_url(url)` and read named attributes (`parsed.project_id`, `parsed.location`, `parsed.dataset_id`, `parsed.arraysize`, `parsed.credentials_path`, `parsed.credentials_base64`, `parsed.job_config`, `parsed.list_tables_page_size`, `parsed.user_supplied_client`). No behavior change.

##### 7. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (Modify)

* **Type / Scope:** Unit tests for `parse_url()`.
* **Proposed Changes:** Update the five tests that unpack, index, or slice the 9-tuple (`test_basic`, `test_all_values`, `test_empty_url`, `test_empty_with_non_config`, `test_only_dataset`) to read named `ParsedURL` attributes. Add assertions verifying `ParsedURL` immutability (`FrozenInstanceError`) and `TypeError` on positional unpacking.

##### 8. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Companion design document.
* **Proposed Changes:** Update `9-tuple` references to frozen `ParsedURL` in CUJ 2, Phase 2 Step 4, `Longer-Term Cleanup` (remove the 9-tuple row), and the `parse_url.py` row of `Tracked Source Files & Maintenance` (add `ParsedURL`).

#### Rollout Phase 1 PR — Configurable OAuth Scopes & Warning

*(Merges after Rollout Phases 0a, 0b, and Lazy `create_engine()` Lifecycle Stage 1.)*

##### 9. `sqlalchemy_bigquery/exceptions.py` (Modify — or Create if not yet added by Lazy Lifecycle Stage 1)

* **Type / Scope:** Public Python module (included in wheel/sdist builds via `setuptools.find_namespace_packages()` in `setup.py`).
* **Proposed Changes:** Ensure the MIT license header (matching `_helpers.py`) and one-line module docstring (rendered by `.. automodule::`) are present, add `"DefaultScopesFutureWarning"` to `__all__`, and define:
  ```python
  class DefaultScopesFutureWarning(FutureWarning):
      """Emitted when default OAuth scopes are used instead of explicit scopes.

      In 2.0.0, ``sqlalchemy-bigquery`` will drop the
      ``https://www.googleapis.com/auth/drive`` and
      ``https://www.googleapis.com/auth/bigquery`` default scopes, keeping only
      ``https://www.googleapis.com/auth/cloud-platform``. Dropping ``drive``
      breaks queries against Google Drive-backed external tables unless callers
      supply explicit replacement scopes.
      """
  ```

##### 10. [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify — if not yet updated by Lazy Lifecycle Stage 1)

* **Type / Scope:** Package root exports.
* **Proposed Changes:** Ensure relative import for `exceptions` (ordered per `ruff check --select I`) and `"exceptions"` in `__all__`.

##### 11. [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) (Modify)

* **Type / Scope:** Internal URL parser.
* **Proposed Changes:**
  * Import `from typing import Any` and `from ._helpers import _validate_scopes` (no circular import; `_helpers` does not import `parse_url`).
  * Add `scopes: tuple[str, ...] | None = None` to `ParsedURL`.
  * Add `_parse_scopes(raw_scopes: Any) -> tuple[str, ...]`:
    * If `not isinstance(raw_scopes, str)`, raise `ValueError` advising callers to pass a single comma-separated `scopes` value (without including `url` or `raw_scopes`).
    * Split `raw_scopes` on `","` and strip leading and trailing whitespace around each segment with `segment.strip()`.
    * Return `_validate_scopes(segments)` (reusing the single validator and deduplicator).
  * In `parse_url()`, initialize `scopes = None`. If `"scopes"` is present in `query`, pop it *before* the `if not query:` check and assign `scopes = _parse_scopes(raw_scopes)`.
  * Pass `scopes=scopes` in **all three** `ParsedURL(...)` return statements (lines 114, 126, 276).

##### 12. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** Internal client-construction and scope-validation helpers.
* **Proposed Changes:**
  * Import `inspect`, `warnings`, `Sequence` (from `collections.abc`), and `DefaultScopesFutureWarning` (from `.exceptions`).
  * Define `_SCOPE_TOKEN_RE = re.compile(r"\A[\x21\x23-\x2b\x2d-\x5b\x5d-\x7e]+\Z", re.ASCII)` (anchored with `\A`...`\Z`, not `$`, so trailing `\n` is rejected).
  * Define `_DEFAULT_SCOPES_WARNING_MESSAGE` (single line at runtime):
    ```python
    _DEFAULT_SCOPES_WARNING_MESSAGE = (
        "In 2.0.0, sqlalchemy-bigquery will drop the default "
        "'https://www.googleapis.com/auth/drive' and "
        "'https://www.googleapis.com/auth/bigquery' OAuth scopes, keeping only "
        "'https://www.googleapis.com/auth/cloud-platform'. Dropping 'drive' "
        "breaks queries against Google Drive-backed external tables unless you "
        "pass explicit replacement scopes via client_options={'scopes': (...)} "
        "or ?scopes=.... To suppress this warning: import warnings; "
        "from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning; "
        "warnings.filterwarnings('ignore', category=DefaultScopesFutureWarning)"
    )
    ```
  * Add `_validate_scopes(scopes: Any) -> tuple[str, ...] | None` (never include raw scope strings or segments in error text; report only violation kind, type name, and optional 0-based index):
    * Return `None` when `scopes is None`.
    * Raise `TypeError` when `scopes` is not a `Sequence` or is an instance of `(str, bytes, bytearray, memoryview)` (checked *before* emptiness so `""` raises `TypeError`).
    * Check all elements first; raise `TypeError` if any element is not an instance of `str` (two-pass so `["", 123]` raises `TypeError`).
    * Raise `ValueError` if `len(scopes) == 0`.
    * Do not strip whitespace. Raise `ValueError` if any element fails `_SCOPE_TOKEN_RE.match()` (rejecting `""`, whitespace, `,`, `"`, `\`, control characters, `DEL`, and non-ASCII characters).
    * Return `tuple(dict.fromkeys(scopes))`.
  * Reuse `_find_caller_stacklevel() -> int` (introduced by Lazy Lifecycle Stage 1, or define it here if not yet present; Python 3.11-compatible replacement for `warnings.warn(..., skip_file_prefixes=...)`):
    ```python
    _INTERNAL_WARNING_MODULES = ("sqlalchemy_bigquery", "sqlalchemy", "alembic")
    _INTERNAL_WARNING_PREFIXES = ("sqlalchemy_bigquery.", "sqlalchemy.", "alembic.")

    def _find_caller_stacklevel() -> int:
        frame = inspect.currentframe()
        level = 0
        try:
            while frame is not None:
                name = frame.f_globals.get("__name__") or ""
                is_internal = (
                    name in _INTERNAL_WARNING_MODULES
                    or name.startswith(_INTERNAL_WARNING_PREFIXES)
                ) and name != "sqlalchemy.testing" and not name.startswith(
                    "sqlalchemy.testing."
                )
                if not is_internal:
                    return level
                frame = frame.f_back
                level += 1
        finally:
            del frame
        return 1
    ```
  * Update `create_bigquery_client()` (keep its signature unchanged; do not add a `scopes=` parameter):
    1. `normalized = client_options_lib.normalize_client_options(client_options)`
    2. `explicit_scopes = _validate_scopes(normalized.scopes if normalized is not None else None)`
    3. If `explicit_scopes is not None`, set `normalized.scopes = explicit_scopes` and `effective_scopes = explicit_scopes`; otherwise set `effective_scopes = SCOPES`.
    4. Decode `credentials_base64` (preserving existing behavior).
    5. Load credentials across the three existing branches, updating both `credentials.with_scopes(SCOPES)` calls (lines 120 and 126) to `credentials.with_scopes(effective_scopes)` (keeping both calls in place to avoid introducing an uncovered branch) and updating `google.auth.default(scopes=effective_scopes)`.
    6. Preserve `if project_id is None: project_id = default_project` and `client_info = google_client_info(user_agent=user_agent)` (lines 131–134).
    7. If `explicit_scopes is None`, call `warnings.warn(_DEFAULT_SCOPES_WARNING_MESSAGE, DefaultScopesFutureWarning, stacklevel=_find_caller_stacklevel())`.
    8. Construct and return `bigquery.Client(..., client_options=normalized)`.
  * Update the `client_options` entry in the `create_bigquery_client()` docstring to describe `scopes` validation, replacement semantics, and `DefaultScopesFutureWarning` when `scopes` is omitted.

##### 13. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** SQLAlchemy dialect class, connection-argument validation, and lazy connection setup.
* **Proposed Changes:**
  * Import `from google.api_core import client_options as client_options_lib`.
  * Update `BigQueryDialect.create_connect_args(url)` (eager, zero I/O; returns `([], {})`, leaving `self` unchanged if validation raises, and never including `url` or raw scope strings in error messages):
    ```text
    1. parsed = parse_url(url)
    2. normalized = client_options_lib.normalize_client_options(self.client_options)
       co_scopes = _helpers._validate_scopes(
           normalized.scopes if normalized is not None else None
       )
       if parsed.user_supplied_client and (
           parsed.scopes is not None or co_scopes is not None
       ):
           raise ValueError(...)
       if parsed.scopes is not None and co_scopes is not None:
           raise ValueError(...)
    3. Build effective_client_options snapshot (without mutating self.client_options):
       - if parsed.scopes is not None:
             if normalized is None:
                 effective_client_options = client_options_lib.ClientOptions(scopes=parsed.scopes)
             else:
                 normalized.scopes = parsed.scopes
                 effective_client_options = normalized
       - elif co_scopes is not None:
             normalized.scopes = co_scopes
             effective_client_options = normalized
       - else:
             effective_client_options = normalized
       has_explicit_scopes = (parsed.scopes is not None or co_scopes is not None)
    4. Commit URL-derived settings, effective_client_options, and has_explicit_scopes
       atomically onto self (preserving Lazy Lifecycle Stage 1 state separation).
    5. return ([], {})
    ```
  * Update `BigQueryDialect.connect(*cargs, **cparams)` (lazy, runs on `engine.connect()`):
    ```text
    1. Detect caller-supplied client (positional cargs[0] or cparams.get("client") is not None):
       - If caller-supplied client is present:
             if self._has_explicit_scopes:
                 raise ValueError(...)  # before any legacy FutureWarning or super().connect()
             # Otherwise emit Lazy Lifecycle Stage 1 legacy warnings (if any) and delegate:
             return super().connect(*cargs, **cparams)  # no warning, no dialect client
    2. If deprecated user_supplied_client skips dialect client creation:
           return super().connect(*cargs, **cparams)
    3. Build dialect-owned client via _helpers.create_bigquery_client(
           ..., client_options=self._effective_client_options
       ), attach cloned QueryJobConfig (passing client_project=client.project),
       register ownership for do_close(), and delegate to super().connect(...)
       (closing client in except: on failure).
    ```
  * In `create_job_config()`, add a 1-line inline comment above `_, project_id = auth.default()` (where `auth` aliases `google.auth`) stating that returned credentials are discarded intentionally (only `project_id` is used to qualify `default_dataset`).

##### 14. [`docs/reference.rst`](../reference.rst) (Modify — if not yet updated by Lazy Lifecycle Stage 1)

* **Type / Scope:** Sphinx API reference (included in `docs/index.rst` and indexed by `docfx` `toc.yml`).
* **Proposed Changes:** Ensure an `Exceptions` subsection (using `~~~~~~~~~~` matching `Geography`) documents `.. automodule:: sqlalchemy_bigquery.exceptions` with `:members:` so `DefaultScopesFutureWarning` is rendered and indexed.

##### 15. [`README.rst`](../../README.rst) (Modify)

* **Type / Scope:** Package user documentation (and PyPI `long_description`). Keep the new section concise (~40–60 lines).
* **Proposed Changes:**
  * Update `Connection String Parameters` to include `` ``scopes`` `` alongside the other non-`QueryJobConfig` parameters.
  * Add an `OAuth Scopes` sibling subsection right after `Authentication` (using `^^^^^^^^^^^^`, matching `Authentication`):
    * `client_options` (`dict` and `ClientOptions`) examples with complete, literal scope URI strings and replacement semantics.
    * URL `?scopes=...` examples (including `bigquery:///?scopes=...`, unencoded URIs, and `URL.create("bigquery", query={"scopes": ...})`).
    * `.ini` usage via `sqlalchemy.url` (noting `%` must be doubled to `%%` if percent-encoding under `configparser`) and Python-backed `engine_from_config(cfg, client_options=...)`.
    * Conflict rules (`?scopes=...` + `client_options.scopes` raises `ValueError` at `create_engine()`; either channel + `connect_args={"client": ...}` raises `ValueError` at `engine.connect()`, or eagerly at `create_engine()` if combined with deprecated `?user_supplied_client=true`).
    * The `2.0.0` narrowing notice and `DefaultScopesFutureWarning` suppression examples (`warnings.filterwarnings`, plus CLI `-W` / `PYTHONWARNINGS` / `pyproject.toml`, noting `module="sqlalchemy_bigquery"` will not suppress it).
    * Compact credential-type enforcement table (including `drive.readonly`, impersonated SA JSON without embedded `"scopes"`, GCE `credentials.scopes`/`has_scopes()` behavior, and noting local `gcloud` ADC cannot verify SA narrowing).
    * Validation and blank-value caveats: RFC 6749 §3.3 `scope-token` (excluding `,`), `client_options.scopes` not stripped, URL segments stripped of leading and trailing whitespace around each segment, SQLAlchemy dropping `?scopes=` / bare `?scopes` in string URLs (`?scopes=${BQ_SCOPES}` and `?scopes=&scopes=a`), and plural `?scopes=` vs. ignored `?scope=`.
    * Pitfalls and minimum-version pin: passing only `drive` drops BigQuery access; narrowing to `bigquery` may omit `devstorage.*` for external tables; untrusted URLs (strip query parameters or pin `client_options={"scopes": ...}`); minimum-version pin preventing downgrades (`sqlalchemy-bigquery >= 1.20.0`, verified as the next minor above `sqlalchemy_bigquery/version.py` before merging—do not merge a placeholder).
    * Concise troubleshooting bullets (delayed `403` on Drive external tables, `403 insufficient authentication scopes`, `400 invalid_scope` and self-signed JWT RPC errors, silent no-ops on authorized-user / GCE VM ADC, and `connect_args={"client": ...}` + `scopes` raising `ValueError` on `engine.connect()`—directing callers to set scopes on their own `bigquery.Client`).

##### 16. [`docs/README.rst`](../README.rst) (Modify)

* **Type / Scope:** Sphinx copy of `README.rst` (regular `100644` file, not a symlink).
* **Proposed Changes:** Apply the same edits from `README.rst` so both files remain byte-identical.

##### 17. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Companion design document (cite section/symbol names rather than line numbers).
* **Proposed Changes:**
  * **CUJ 2:** Remove `client_options.scopes being ignored` as a current trap.
  * **Common Misconceptions:** Note that passing `client_options.scopes` or `?scopes=...` alongside `connect_args={"client": ...}` (or deprecated `user_supplied_client=True`) raises `ValueError`.
  * **Phase 2 (`create_connect_args`) and Phase 3 (`BigQueryDialect.connect`):** Document eager `client_options` normalization and scope validation in `create_connect_args()`, connect-time `connect_args={"client": ...}` + `scopes` rejection in `connect()`, and `DefaultScopesFutureWarning` emission after credential loading inside `create_bigquery_client()`.
  * **Traces of Two Implemented Parameters:** Update the introduction and `client_options` trace to cover scope validation, dual-channel conflict rejection, `?scopes=...` snapshot merging, and connect-time client creation.
  * **Connection and Client Parameters table:** Add a `scopes` URL row and update the `client_options` row (including its interaction with `connect_args={"client": ...}` and deprecated `user_supplied_client`).
  * **Known Quirks, Silent Drops, and Telemetry:** Note `client_options.scopes` is now honored (while `credentials_file`/`api_key` still raise `DuplicateCredentialArgs`), `scopes` rejects repeated keys, and `DefaultScopesFutureWarning` is emitted when scopes are omitted on dialect-created clients.
  * **Short-Term Recommendations:** Note the stricter unconditional-reject rule for scopes supplied in both the URL and `client_options`; mark the `create_job_config` audit row resolved; update the `README.rst` documentation row as applicable.
  * **Tracked Source Files & Maintenance:** Ensure `sqlalchemy_bigquery/exceptions.py` lists `DefaultScopesFutureWarning`, add `_parse_scopes` to `parse_url.py`, and add `_SCOPE_TOKEN_RE`, `_DEFAULT_SCOPES_WARNING_MESSAGE`, `_validate_scopes`, and `_find_caller_stacklevel` to `_helpers.py`.
  * **Risks & Limits:** Remove `ignored client_options.scopes` from existing runtime defects.

##### 18. [`docs/designs/README.md`](./README.md) (Modify)

* **Type / Scope:** Contributor design index.
* **Proposed Changes:** Add `configurable-oauth-scopes.md` to the index table if not already present, and update both its table status and `configurable-oauth-scopes.md` line 4 (`* **Status:** Draft`) when Phase 1 merges.

##### 19. `tests/unit/test_exceptions.py` (Create)

* **Type / Scope:** Unit tests (follows the 1:1 `test_<module>.py` convention).
* **Proposed Changes:** Verify `"exceptions"` is in `sqlalchemy_bigquery.__all__`, `"DefaultScopesFutureWarning"` is in `sqlalchemy_bigquery.exceptions.__all__`, `issubclass(DefaultScopesFutureWarning, FutureWarning)`, and both import paths resolve to the same class object.

##### 20. [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (Modify)

* **Type / Scope:** Unit tests for `parse_url()`.
* **Proposed Changes:**
  * Import `URL` alongside `make_url` (line 24).
  * Assert `scopes is None` when omitted in existing tests.
  * Valid `?scopes=...` across all three `parse_url()` return paths:
    * No dataset, no config (`bigquery:///?scopes=a` → `job_config is None`, `scopes == ("a",)`).
    * With dataset (`bigquery:///my_dataset?scopes=a` → `isinstance(job_config, QueryJobConfig)`, `scopes == ("a",)`).
    * With `QueryJobConfig` option (`bigquery:///?scopes=a&dry_run=true` → `job_config.dry_run is True`, `scopes == ("a",)`).
  * Leading and trailing whitespace around each segment and order-preserving deduplication (`?scopes=%20a%20,%20b%20,%20a%20` → `("a", "b")`).
  * Repeated/sequence keys raising `ValueError`: `?scopes=a&scopes=b`, `URL.create("bigquery", query={"scopes": ["a", "b"]})`, `URL.create("bigquery", query={"scopes": ["a"]})`, and `URL.create("bigquery", query={"scopes": []})`.
  * Empty-string and invalid segments raising `ValueError`: `URL.create("bigquery", query={"scopes": ""})`, `make_url("bigquery:///?scopes=", keep_blank_values=True)` (gated with `@pytest.mark.skipif` for SQLAlchemy `>=2.1.6`), `?scopes=%20`, `?scopes=+`, `?scopes=,a`, `?scopes=a,`, `?scopes=a,,b`, `?scopes=a%20b`, `?scopes=a%22b`, and `?scopes=caf%C3%A9`.
  * Default `make_url()` blank-value behavior: confirm `make_url("bigquery:///?scopes=")` and `make_url("bigquery:///?scopes")` yield `scopes is None`.
  * Redaction: confirm `ValueError` text contains neither an accompanying `credentials_base64` value nor the offending raw `scopes` segment.

##### 21. [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Unit tests for `_helpers.py`.
* **Proposed Changes:**
  * In `AnonymousCredentialsWithProject` (lines 22–27), initialize `self.scopes = None` in `__init__` and set `self.scopes = scopes` in `with_scopes(self, scopes)` (keeping its single-argument signature).
  * `_validate_scopes()`: `None` → `None`; `str`, `""`, `bytes`, `bytearray`, `memoryview`, `set`, `frozenset`, `dict`, generator, and `int` → `TypeError`; `[123]`, `[None]`, `[b"a"]`, and `["", 123]` → `TypeError`; `[]` and `()` → `ValueError`; invalid `scope-token` elements (`[""]`, `[" a "]`, `["a b"]`, `["a,b"]`, `['a"b']`, `["a\\b"]`, `["a\nb"]`, `["a\n"]`, `["\x7f"]`, `["café"]`) → `ValueError` (no stripping, no raw scope string in error text); valid strings deduplicated preserving order as `tuple`.
  * `create_bigquery_client()` across `credentials_path`, `credentials_info`, `credentials_base64`, and `google.auth.default`: default `SCOPES` + `DefaultScopesFutureWarning` vs. explicit `scopes` (no warning, `tuple`, post-call mutation of caller's `list` does not alter `credentials.scopes` or forwarded `client_options.scopes`).
  * Validation and warning ordering: invalid `client_options.scopes` fails before `credentials_base64` decoding, `from_service_account_file`, `google.auth.default`, or warning emission; under `warnings.simplefilter("error")`, a credential-loading error (such as missing file or failing `google.auth.default`) raises the credential error rather than `DefaultScopesFutureWarning`.
  * `_find_caller_stacklevel()`: verify the warning points to the direct caller's filename and line, and patch `_helpers.inspect.currentframe` to return `None` to assert `_helpers._find_caller_stacklevel() == 1` (covering both the `while -> del frame` loop-exit branch and `return 1` under 100% branch coverage).

##### 22. [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py) (Modify)

* **Type / Scope:** Unit tests for `client_options` forwarding and non-mutation under lazy `connect()`.
* **Proposed Changes:** In `test_create_bigquery_client_invalid_client_options_raises`, assert `google.auth.default` is not called. Add cases for `client_options.scopes` via `dict`, `types.MappingProxyType`, and `ClientOptions` (with and without `universe_domain`), merging `?scopes=...` onto `client_options` without mutating `self.client_options` or caller objects (including verifying post-`create_engine()` mutation of a caller's dict/list does not affect `engine.connect()`), and repeated `create_connect_args()` calls on the same dialect instance (`?scopes=a`, omitted, `?scopes=b`) confirming no state carryover between calls or false conflict.

##### 23. [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** End-to-end `create_engine()`, `engine_from_config()`, and `create_pool_from_url()` unit tests.
* **Proposed Changes:**
  * Conflict and compatibility rules:
    * `connect_args={"client": my_client}` (without `?user_supplied_client=true`) + URL `?scopes=...` or `client_options.scopes` → `create_engine()` performs no credential I/O, and `engine.connect()` raises `ValueError` before calling `dbapi.connect()` or emitting any legacy `FutureWarning`.
    * `connect_args={"client": my_client}` (without `?user_supplied_client=true`) + omitted scopes (or `client_options={"scopes": None}`) → `engine.connect()` succeeds with no `DefaultScopesFutureWarning` and does not call `create_bigquery_client()`.
    * Deprecated `?user_supplied_client=true` + URL `?scopes=...` or `client_options.scopes` → raises `ValueError` eagerly at `create_engine()`.
    * Malformed `client_options` (with or without deprecated `?user_supplied_client=true`) → raises `TypeError`/`ValueError` eagerly at `create_engine()`.
    * Simultaneous `?scopes=...` and `client_options.scopes` → raises `ValueError` eagerly at `create_engine()`, even when equal.
    * Keyword-supplied `credentials_path` / `credentials_info` / `credentials_base64` + `?scopes=...` → succeeds on `engine.connect()`.
  * Error redaction: confirm error messages contain neither `url` (including `credentials_base64`) nor raw scope strings.
  * Dialect-state isolation: confirm failed `create_connect_args()` calls leave dialect attributes unchanged.
  * `engine_from_config()`: verify `engine_from_config(cfg, client_options={"scopes": (...)})` works, and verify unsupported top-level `sqlalchemy.scopes` raises `TypeError` directly without loading credentials or building a client.
  * Warning `stacklevel` and suppression (do **not** use `faux_conn`, which patches `create_bigquery_client`; patch `google.auth.default` and `bigquery.Client` instead, and wrap filter tests in `warnings.catch_warnings()` with `warnings.simplefilter("error")`):
    * Verify `DefaultScopesFutureWarning` points to the test `engine.connect()` (or pool `.connect()`) call site for `create_engine()`, `engine_from_config()`, and `create_pool_from_url()` (gated locally with `@pytest.mark.skipif(not hasattr(sqlalchemy, "create_pool_from_url"), reason="create_pool_from_url requires SQLAlchemy >= 2.0.10")`, since `conftest.py`'s `sqlalchemy_2_0_or_higher` only checks `>= 2.0`).
    * Verify the warning can be suppressed via `warnings.filterwarnings("ignore", category=DefaultScopesFutureWarning)`.

### Explicitly Untouched Files

* [`docs/index.rst`](../index.rst) — already includes `reference` in its `toctree`.
* [`MANIFEST.in`](../../MANIFEST.in), [`.coveragerc`](../../.coveragerc), and files generated by `synthtool` (the repository's template-sync tool) — do not edit; `setuptools.find_namespace_packages()` includes `sqlalchemy_bigquery/exceptions.py`.
* [`noxfile.py`](../../noxfile.py) — already defines the required sessions and the Python `<3.12` `numpy<2.5` pin in `docs` and `docfx`.
* [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) — `test_create_job_config_falls_back_to_auth_default_when_project_unset` remains unchanged (any `user_supplied_client` test updates belong to Lazy Lifecycle Stage 1).
* [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py) and [`tests/unit/conftest.py`](../../tests/unit/conftest.py) — `create_bigquery_client()` keeps its signature, and `pytest` does not pass `-W error` (the seven direct system-test calls emit `DefaultScopesFutureWarning` without failing).
* Sibling packages `google-cloud-bigquery` and `google-api-core` — no source edits required.

### Verification Plan

Run all commands from `packages/sqlalchemy-bigquery/` with `nox` installed. Run these checks for Rollout Phases 0a, 0b, and 1 (items marked *(Phase 1 only)* apply only to Phase 1):

* **Unit Tests & 100% Branch Coverage (`.coveragerc` `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.14(protobuf_implementation='upb')"
  nox -s cover
  ```
  `unit-3.11` tests lower-bound constraints (`testing/constraints-3.11.txt`, including `sqlalchemy==1.4.41`, `google-api-core==2.46.0`, and `google-cloud-bigquery==3.20.1`); `unit-3.14` (`DEFAULT_PYTHON_VERSION`) tests the latest stable SQLAlchemy `2.x` release (`upb` selects the default fast protobuf backend; run remaining Python versions `3.12`, `3.13`, `3.15` in CI). `cover` aggregates coverage across runs, fails below 100% branch coverage, and erases `.coverage`.
* **Static Analysis, Formatting & Packaging:**
  ```bash
  nox -s lint lint_setup_py
  diff -u README.rst docs/README.rst  # (Phase 1 only)
  git ls-files -s README.rst docs/README.rst  # (Phase 1 only)
  ```
  `lint` runs `ruff check --select I`, `ruff format --check`, `flake8`, and `scripts/check_compiler_safety.py`. `lint_setup_py` runs `python setup.py check --restructuredtext --strict`. For Phase 1, confirm `diff -u` exits `0` and `git ls-files -s` reports mode `100644` for both files (not `120000` symlinks; `diff -u` alone exits `0` on symlinks).
* **Documentation & DocFX:**
  ```bash
  nox -s docs
  nox -s docfx  # (Phase 1 only)
  find docs/_build/html -iname '*design*'  # (Phase 1 only)
  ```
  Both `docs` and `docfx` delete `docs/_build` before building (`noxfile.py:543, 584`). `docs` enforces `sphinx-build -W`; `docfx` builds the Google Cloud reference YAML without `-W` (both exclude `"designs"` via `docs/conf.py:119`). Confirm `find` returns no matches (verifying internal design documents are excluded from published HTML), and inspect `reference.html` and `docfx_yaml/toc.yml` under `docs/_build/html/` to verify `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` is rendered and indexed.
* **Prerelease Dependencies *(Phase 1 only)*:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  ```
  `prerelease_deps` tests against prerelease versions of packages in `noxfile.py`'s `prerel_deps` (such as `sqlalchemy`, `google-api-core`, and `google-auth`); `google-cloud-bigquery` is installed at its latest stable release.
* **System & Compliance Tests (CI with GCP credentials):** Verify `nox -s "system-3.12(test_type='system')"` and `nox -s compliance` (SQLAlchemy's dialect compliance suite) pass; confirm `tests/system/test_helpers.py` passes (emitting `DefaultScopesFutureWarning` is expected).

---

*Drafted with EGM*
