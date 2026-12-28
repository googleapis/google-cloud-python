# Configurable OAuth Scopes for `sqlalchemy-bigquery` (Rollout Phases 0–1)

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing the Rollout Phases 0–1 changes preparing for `2.0.0`.
* **Tracking:** Internal issue `b/581920240`; prerequisite helper cleanup in [`googleapis/google-cloud-python#19297`](https://github.com/googleapis/google-cloud-python/issues/19297).
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-api-core>=2.25.0,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`. *(Sibling-package notes reflect `googleapis/google-cloud-python` monorepo `HEAD` unless stated otherwise.)*
* **Companion references:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)

---

## Overview

`sqlalchemy-bigquery` requests three hardcoded OAuth scopes—`bigquery`, `cloud-platform`, and `drive`—for every dialect-created BigQuery client, and `1.19.0` ignores `client_options.scopes` passed to `create_engine()`. *(Throughout this document, shorthand scope names omit the `https://www.googleapis.com/auth/` prefix; `bigquery` is covered by `cloud-platform`.)*

This design delivers two pull requests ahead of **Rollout Phase 2 (`2.0.0`, internal issue `b/581920240`)**, when the default narrows to `https://www.googleapis.com/auth/cloud-platform` (matching `google.cloud.bigquery.Client.SCOPE`):

1. **Rollout Phase 0 (independent `1.19.x` PR):** Raise `google-api-core` to `>=2.46.2,<3.0.0` (adopting the hardened release with `normalize_client_options()` from `2.46.0`, `is_googleapis_host` guards from `2.46.1`, and `path_template` hardening from `2.46.2`, pinning its transitive lower bounds in `testing/constraints-3.11.txt`) and replace the local `_helpers._normalize_client_options()` helper with `google.api_core.client_options.normalize_client_options()`.
2. **External Prerequisites (land before Rollout Phase 1):**
   * **Documentation Modernization ([`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), `1.19.x`):** Establishes `docs/connection.rst` as the single canonical connection guide, removes global `"members": True` from `docs/conf.py`, and adds `tests/unit/test_doctests.py`.
   * **Lifecycle Stage 1 ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), `1.20.0` Stage 1a / `1.20.x` Stage 1b, building on [`parsed-url-refactor.md`](./parsed-url-refactor.md) and `google-cloud-bigquery>=3.48.0`):** Makes `create_engine()` zero-I/O and lazy, introduces flat `?client_options_scopes=...` URL parsing and `connect_args={"client_options_scopes": (...)}`, enforces RFC 6749 §3.3 scope validation uniformly in `parse_url.py` and upstream `google.cloud.bigquery.dbapi.connect()`, establishes `sqlalchemy_bigquery.exceptions` and `_helpers._find_caller_stacklevel()`, and adds the temporary silent `1.x` 3-scope fallback in `BigQueryDialect.connect()`.
3. **Rollout Phase 1 (`1.21.0` PR, after Lifecycle Stage 1):**
   * Add `DefaultScopesFutureWarning` (a `FutureWarning` subclass) to `sqlalchemy_bigquery.exceptions` and verify it renders in [`docs/reference.rst`](../reference.rst).
   * Emit `DefaultScopesFutureWarning` in `BigQueryDialect.connect()` after `super().connect()` succeeds whenever the `1.x` default 3-scope fallback is applied, closing the opened connection on `BaseException` so `-W error` does not leak connections.
   * Document scope configuration, replacement semantics, credential-type behavior (including where `google-auth` ignores requested scopes), SQLAlchemy `make_url()` blank-value handling, downgrade pins, and troubleshooting in `docs/connection.rst`.

**Why `1.20.0` and `1.21.0` ship separately:** Lifecycle Stage 1a (`1.20.0`) delivers working `?client_options_scopes=` and `connect_args={"client_options_scopes": (...)}` without emitting `DefaultScopesFutureWarning`, giving `-W error` users a quiet minor release to adopt explicit scopes before the warning activates in `1.21.0`.

Rollout Phases 0–2 refer to this scope rollout and are distinct from both the five-phase connection call flow and the Lifecycle Stage 1–2 roadmap in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

## The Problem

Callers at `1.19.0` cannot drop the Google Drive OAuth scope or prepare for a narrower default without building their own `bigquery.Client`, bypassing `sqlalchemy-bigquery`'s URL parameters, `default_dataset`, `billing_project_id`, and `sqlalchemy/` user-agent configuration:

* **Unnecessary Google Drive scope by default:** Every dialect-created client requests `drive` alongside `bigquery` and `cloud-platform`—even for workloads that do not query Drive-backed external tables—whereas `google.cloud.bigquery.Client.SCOPE` requests only `cloud-platform`.
* **`client_options.scopes` is ignored in `1.19.0`:** Because `1.19.0`'s `_helpers.create_bigquery_client()` pre-scopes credentials with hardcoded `_helpers.SCOPES` before forwarding `client_options`, `bigquery.Client.__init__` leaves those credentials unchanged and discards the caller's scopes.
* **No gradual migration path to `2.0.0`:** Dropping `drive` in a single release without an opt-in override and advance warning breaks existing workloads using Drive-backed external tables, failing with `403` only at query time. URL-only CLIs and UI connectors that cannot pass Python `connect_args` also need a way to set scopes before `2.0.0`.
* **Hidden credential-type gaps:** Several Application Default Credentials (ADC) types in `google-auth`—including authorized-user credentials from `gcloud auth application-default login` and Compute Engine VM metadata credentials—ignore requested scopes silently. Without documentation, callers may assume passing scopes narrowed or widened those tokens.

## Goals

* **Rollout Phase 0:** Upgrade `google-api-core` to `>=2.46.2,<3.0.0` (pinning its lower-bound transitive dependencies in `testing/constraints-3.11.txt`) and eliminate the duplicated local `_normalize_client_options()` helper in favor of upstream `google.api_core.client_options.normalize_client_options()`.
* **Rollout Phase 1 — advance warning:** Preserve the `1.x` 3-scope default when scopes are omitted on dialect-created clients and emit `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` at the caller's frame (Python 3.11-compatible) after `super().connect()` succeeds, closing the opened connection if `-W error` raises. Skip default-scope injection and warning when a caller supplies `client`, `client_options_scopes`, `client_options_api_key`, or pre-scoped / non-`Scoped` `credentials`.
* **Rollout Phase 1 — documentation & verification:** Render `DefaultScopesFutureWarning` in the Sphinx API reference (`docs/reference.rst`), document OAuth scope configuration, credential-type behavior, SQLAlchemy `make_url()` blank-value handling, version pins, and troubleshooting in `docs/connection.rst`, and keep 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

## Non-Goals

* Narrowing the default scopes (dropping `drive` and `bigquery`) in `1.x`; that happens in Rollout Phase 2 (`2.0.0`, internal issue `b/581920240`).
* Re-implementing URL `?client_options_scopes=` parsing, `connect_args` merging, or `dbapi.connect()` scope validation in Rollout Phase 1; those are delivered by Lifecycle Stage 1 and upstream `google-cloud-bigquery 3.48.0` (see [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)).
* Preserving `1.x` external-caller behavior or scope plumbing in private helper `_helpers.create_bigquery_client()` (relocated to Tier 3 private `_core/helpers.py` by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) and deleted in `2.0.0`).
* Adding an additive `extra_scopes` parameter, an exported `DEFAULT_SCOPES` constant, `logging.DEBUG` telemetry, proactive `credentials.refresh()`, or raising `ValueError` / warnings when explicit `client_options_scopes` is paired with pre-scoped or non-`Scoped` `connect_args={"credentials": ...}`.

## Critical User Journeys (CUJs)

### CUJ 1: Retaining Google Drive Access Across the `2.0.0` Default Change

* **Given:** A user runs `sqlalchemy-bigquery` with a service account (SA) or Cloud Run / App Engine ADC against BigQuery external tables backed by Google Drive.
* **When:** The user upgrades to `1.21.0` (Rollout Phase 1), sees `DefaultScopesFutureWarning` on `engine.connect()`, and sets replacement scopes via `connect_args={"client_options_scopes": (...)}` or `?client_options_scopes=...` containing `cloud-platform` (or `bigquery`) and `drive` (or `drive.readonly`).
* **Then:** The warning stops, the dialect-created client requests Drive access without mutating caller objects, and the same configuration keeps working after upgrading to `2.0.0`.

### CUJ 2: Dropping `drive` (or Narrowing to `bigquery`) Before `2.0.0`

* **Given:** A user connects via `create_engine()` with service-account credentials or Cloud Run ADC and wants to stop requesting `drive` before `2.0.0`.
* **When:** The user passes `connect_args={"client_options_scopes": ("https://www.googleapis.com/auth/cloud-platform",)}` (or `bigquery` alone, after verifying external data sources do not require extra scopes such as `drive` or `devstorage.*`) and pins `sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0` so a downgrade cannot re-widen scopes.
* **Then:** Each dialect-created `bigquery.Client` and its lazily created `BigQueryReadClient` instances use credentials scoped only to the requested tuple, with no warning.

### CUJ 3: Filtering the Warning Without Permanently Pinning Scopes

* **Given:** A user has no Drive external tables and runs tests or services with warnings treated as errors (`-W error`).
* **When:** The user upgrades to `1.21.0` and sees `DefaultScopesFutureWarning` targeting their `engine.connect()` (or checkout/query) call site.
* **Then:** The user pins `sqlalchemy-bigquery >= 1.21.0` and suppresses only `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` via `warnings.filterwarnings` (or `-W` / `PYTHONWARNINGS` / `pyproject.toml`), leaving unrelated `FutureWarning`s active.

### CUJ 4: Configuring Scopes in URL-Only Connectors and `.ini` Files

* **Given:** A user configures a connector, BI tool, CLI, or `alembic.ini` file that accepts a connection URL string rather than Python keyword arguments or dictionaries.
* **When:** The user appends unencoded, comma-separated `?client_options_scopes=...` to the URL (using three slashes, `bigquery:///?client_options_scopes=...`, when omitting project and dataset). If percent-encoding characters inside a `configparser` `.ini` file, they double each `%` to `%%`. In Python-backed loaders such as Alembic's `env.py`, they can also call `engine_from_config(cfg, connect_args={"client_options_scopes": (...)})`.
* **Then:** Lifecycle Stage 1a's parser strips ASCII spaces around each segment, validates tokens against RFC 6749 §3.3, deduplicates preserving order, passes the tuple to `dbapi.connect()`, and suppresses `DefaultScopesFutureWarning`.

### CUJ 5: Catching Misconfiguration Before Credential Loading

* **Given:** A developer passes a bare string, empty sequence, non-`str` element, invalid scope token (`""`, whitespace, `,`, `"`, `\`, control character, non-ASCII), repeated URL `client_options_scopes` keys, or `connect_args={"client": my_client}` together with explicit `client_options_scopes`.
* **When:** `create_engine()` runs for URL syntax/repeated-key errors, or `engine.connect()` runs for `connect_args` type/syntax/client-conflict errors.
* **Then:** Lifecycle Stage 1a (`parse_url.py`) or upstream `google.cloud.bigquery.dbapi.connect()` raises `TypeError` or `ValueError` before loading credentials or emitting `DefaultScopesFutureWarning`, without echoing `url` or raw scope strings in error messages.

## Technical Plan (Architecture)

### Lifecycle Integration & Ownership Boundary

This design builds directly on the flat-parameter architecture in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md):

* **URL & `connect_args` plumbing (owned by Lifecycle Stage 1a and upstream `google-cloud-bigquery 3.48.0`):** `create_connect_args(url)` emits flat `cparams` (`client_options_scopes`, `credentials_path`, `credentials_info`, `client_options_api_key`, etc.) with zero I/O; SQLAlchemy merges `connect_args` over URL `cparams` via shallow `.union()`; and `google.cloud.bigquery.dbapi.connect()` constructs `bigquery.Client` and applies `client_options_scopes` via `google-cloud-core` (`Client.__init__` → `google.auth.default()` / `with_scopes_if_required()`). See [`engine-and-connection-lifecycle.md` Contracts §1–§4](./engine-and-connection-lifecycle.md#architectural-contracts).
* **Unified cross-channel scope validation:** Both URL `?client_options_scopes=...` (Stage 1a `parse_url.py`, splitting on `,` and stripping ASCII spaces only so control characters like `\r`/`\n` are rejected) and Python `connect_args={"client_options_scopes": ...}` (upstream `dbapi.connect()` `3.48.0`) enforce the same rules: reject non-sequence or string/bytes containers and non-`str` elements with `TypeError`; reject empty sequences and elements failing [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) `scope-token` (printable ASCII `0x21..0x7E` excluding `,`, `"`, and `\`) with `ValueError`; deduplicate preserving order as a `tuple[str, ...]`; and redact `url` and raw scope strings from error messages.
* **SQLAlchemy `make_url()` blank-value stripping:** `create_engine()`, `engine_from_config()`, and `create_pool_from_url()` call `make_url(url)` with `keep_blank_values=False` before `create_connect_args()` runs. String URLs with `?client_options_scopes=` or bare `?client_options_scopes` drop that key before `parse_url()` runs (whereas `URL.create(..., query={"client_options_scopes": ""})` or `make_url(..., keep_blank_values=True)` on SQLAlchemy `>=2.1.6` preserves `""` and raises `ValueError`).
* **Hardened `google-api-core` floor (Rollout Phase 0):** Raising `google-api-core` to `>=2.46.2,<3.0.0` adopts upstream `normalize_client_options()` (replacing the duplicated `_helpers._normalize_client_options()` used by `1.x` legacy `client_options` handling) and pulls `2.46.1`/`2.46.2` host/path-template hardening and `google-api-core`'s transitive lower bounds (`opentelemetry-api >= 1.44.0`, `googleapis-common-protos >= 1.69.2`, `proto-plus >= 1.26.1`).

### Component Overview & Checkout Warning Flow

| Rollout Phase | Component | Module / File | Role |
| :--- | :--- | :--- | :--- |
| 0 | Dependency floor & pins | [`setup.py`](../../setup.py), [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) | Raise `google-api-core` to `>=2.46.2,<3.0.0` and pin its transitive lower bounds (`opentelemetry-api`, `googleapis-common-protos`, `proto-plus`, `grpcio-status`) in `constraints-3.11.txt`. |
| 0 | Upstream `normalize_client_options()` | [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) *(and [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) if after Lifecycle Stage 1a)* | Delete local `_normalize_client_options()` and call `google.api_core.client_options.normalize_client_options()`. |
| 1 | `DefaultScopesFutureWarning` | `sqlalchemy_bigquery/exceptions.py`, [`docs/reference.rst`](../reference.rst) | Public `FutureWarning` subclass exported in `exceptions.__all__` and rendered in the Sphinx API reference under opt-in `autodoc`. |
| 1 | Post-connect warning & rollback | [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) | In `BigQueryDialect.connect()`, guard Stage 1a's `1.x` 3-scope fallback on `Scoped` credentials with `requires_scopes`, emit `DefaultScopesFutureWarning` after `super().connect()` succeeds, and close the connection on `BaseException`. |
| 1 | End-user scope guide | `docs/connection.rst` | Document replacement semantics, `?client_options_scopes=` / `connect_args` / `.ini` usage, credential-type behavior, blank-value caveats, downgrade pins, warning suppression, and troubleshooting. |

The flowchart below traces the Rollout Phase 1 checkout path inside `BigQueryDialect.connect()` (all earlier URL parsing and `connect_args` merging follow [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#target-five-phase-call-flow-after-stage-1-and-stage-2)):

```mermaid
flowchart TD
    IN["BigQueryDialect.connect(*cargs, **cparams)"] --> GATE{"Default 1.x scopes needed? (no client, no client_options_scopes, no client_options_api_key, credentials is None or Scoped with requires_scopes)"}
    GATE -->|"yes"| INJECT["Copy cparams with client_options_scopes=_helpers.SCOPES"]
    GATE -->|"no"| CONN["super().connect(*cargs, **cparams)"]
    INJECT --> CONN
    CONN --> WARN_CHECK{"Default 1.x scopes injected?"}
    WARN_CHECK -->|"no"| RET["Return DB-API connection"]
    WARN_CHECK -->|"yes"| WARN["Emit DefaultScopesFutureWarning at caller stacklevel"]
    WARN -->|"normal"| RET
    WARN -->|"raises (e.g. -W error)"| CLOSE["Close connection (suppress close Exception) and re-raise"]
```

### Public Warning Contract & `stacklevel`

* **Public class & module:** `DefaultScopesFutureWarning(FutureWarning)` is exported in `sqlalchemy_bigquery.exceptions.__all__` (following sibling package [`pandas_gbq/exceptions.py`](../../../pandas-gbq/pandas_gbq/exceptions.py) rather than SQLAlchemy's `exc`/`SAWarning` convention, and subclassing `FutureWarning` so it is visible by default). Lifecycle Stage 1a exposes `exceptions` in [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) `__all__`, so both `from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning` and `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` resolve to the same class.
* **Sphinx rendering under opt-in `autodoc`:** Prerequisite [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md) removes `"members": True` from `autodoc_default_options` in `docs/conf.py`. [`docs/reference.rst`](../reference.rst) must include explicit `:members:` on `.. automodule:: sqlalchemy_bigquery.exceptions` (or explicit `.. autoexception:: DefaultScopesFutureWarning`) so the class renders in `reference.html` and `docfx_yaml/toc.yml`.
* **Post-connect emission and connection-leak safety:** Emitting `DefaultScopesFutureWarning` *after* `super().connect(*cargs, **cparams)` returns ensures real authentication, network, credential, or `client_options` configuration errors (`DuplicateCredentialArgs`, `UniverseMismatchError`, missing key file, missing ADC) always surface first under `-W error`. If emitting the warning raises (for example, under `-W error`), `BigQueryDialect.connect()` closes the newly opened DB-API connection (suppressing any secondary close `Exception`) before re-raising so sessions and sockets are not leaked.
* **Skipped paths (no default-scope injection and no warning):**
  * Caller supplies `client` via `connect_args={"client": ...}`, positional `cargs[0]`, or `DialectEvents.do_connect`.
  * Caller supplies explicit `client_options_scopes` via URL `?client_options_scopes=...` or `connect_args={"client_options_scopes": (...)}` (or legacy `client_options={"scopes": (...)}` in `1.x`).
  * Caller supplies `client_options_api_key`.
  * Caller supplies `connect_args={"credentials": ...}` whose object is non-`Scoped` (such as `AnonymousCredentials` or `api_key.Credentials`) or has `requires_scopes == False` (such as pre-scoped service-account credentials or authorized-user credentials). Guarding on `isinstance(creds, Scoped)` prevents `AttributeError` on non-`Scoped` or invalid objects (allowing `bigquery.Client` to raise its standard error on invalid types).
  * Custom `creator=`, `pool=`, or a `DialectEvents.do_connect` listener returning a connection directly bypass `BigQueryDialect.connect()`.
* **Caller-frame `stacklevel`:** Uses Lifecycle Stage 1a's Python 3.11-compatible stacklevel helper (`_helpers._find_caller_stacklevel()`), which skips `sqlalchemy_bigquery`, `sqlalchemy` (excluding `sqlalchemy.testing`), and `alembic` frames. Python's `(message, category, module, lineno)` deduplication therefore targets the caller's checkout frame; callers must filter by `category=DefaultScopesFutureWarning` rather than `module="sqlalchemy_bigquery"`.

### Credential-Type Enforcement & Downstream Clients

`bigquery.Client.__init__` (via `google-cloud-core`) calls `google.auth.default(scopes=scopes)` when no credentials are provided and `google.auth.credentials.with_scopes_if_required(credentials, scopes=scopes)` when credentials are provided, applying scopes only when `isinstance(credentials, Scoped) and credentials.requires_scopes`:

| Credential / Auth Mode | Honors explicit `client_options_scopes`? | Emits `DefaultScopesFutureWarning` when scopes omitted (`1.21.0`)? | Notes |
| :--- | :--- | :--- | :--- |
| Service account (SA) JSON (`credentials_path`, `credentials_info`, `?credentials_base64=`, or ADC SA key) | **Yes** | **Yes** | Applied via `with_scopes_if_required()` / `google.auth.default(scopes=...)`. |
| Unscoped `connect_args={"credentials": creds}` (`Scoped` with `requires_scopes == True`) | **Yes** | **Yes** | Receives `_helpers.SCOPES` in `1.x` and narrows to `cloud-platform` in `2.0.0`. |
| Pre-scoped or non-`Scoped` `connect_args={"credentials": creds}` (`requires_scopes == False`, `AnonymousCredentials`, `api_key.Credentials`) | **No** (`google-auth` silent no-op) | **No** | `with_scopes_if_required()` leaves credentials unchanged; dialect skips default-scope injection and warning. |
| `client_options_api_key` | **No** (API key auth, no OAuth scopes) | **No** | Dialect skips default-scope injection and warning. |
| Cloud Run / App Engine / App Engine Flex metadata ADC | **Yes** | **Yes** | Metadata server accepts `?scopes=...` (joined with `,`). |
| Compute Engine (GCE) VM metadata ADC | **No** (bounded by VM access scopes) | **Yes** | Metadata server ignores requested scopes, yet `compute_engine.Credentials` records the requested list on `credentials.scopes` and `credentials.has_scopes(...)` rather than the actual token scopes. |
| Authorized-user ADC (`gcloud auth application-default login`) | **No** (silently ignored) | **Yes** | `requires_scopes` is `False`; scopes are fixed at consent time (re-consent with `--scopes=...`). Local `gcloud` ADC cannot verify SA scope narrowing. |
| Impersonated SA JSON *without* embedded `"scopes"` | **Yes** | **Yes** | `requires_scopes` is `True` (applies to `gcloud auth application-default login --impersonate-service-account=...` when no scopes are embedded). |
| Impersonated SA JSON *with* embedded `"scopes"`, `external_account_authorized_user`, `gdch_credentials` (Google Distributed Cloud Hosted) | **No** (silently ignored) | **Yes** | `requires_scopes` is `False` (or non-`Scoped`). |
| Workload Identity Federation (WIF) / external account | **Yes** | **Yes** | When `GOOGLE_CLOUD_PROJECT` and `GCLOUD_PROJECT` are unset (even when the URL includes a project ID), `google.auth.default()` may call `get_project_id()` eagerly using the requested scopes; verify project discovery succeeds if narrowing to `bigquery`. |

* **Downstream `BigQueryReadClient`:** When `google.cloud.bigquery.dbapi.Connection` lazily creates a `BigQueryReadClient` on the first Storage-eligible fetch (`client._ensure_bqstorage_client()`), it forwards only `universe_domain` from `client_options` (not `scopes` or `tracer_provider`); custom scopes apply because `self._credentials` is already scoped. `BigQueryReadTransport.AUTH_SCOPES` accepts `bigquery` and `cloud-platform`. A caller-supplied `connect_args={"bqstorage_client": ...}` keeps its own credentials and scopes. (`bigquery.Client` ignores `client_options.tracer_provider`, whereas a directly constructed `BigQueryReadClient` reads it.)
* **External data sources & delimiters:** `cloud-platform` covers BigQuery and other GCP services (bounded by IAM). Callers choosing `bigquery` alone should verify whether queries need extra scopes (such as `drive` / `drive.readonly` for Drive external tables, or `devstorage.read_only` / `devstorage.read_write` for Compute Engine VM access scopes on Cloud Storage external tables). `google-auth` escapes HTTP, query, and JSON framing, but joins scope lists without escaping (`" ".join` in `service_account` / `sts.Client.exchange_token`; `",".join` in `_metadata.get_service_account_token`), which is why RFC 6749 §3.3 validation excludes whitespace and `,`.
* **Unrecognized scope URIs & self-signed JWTs:** Syntactically valid typos fail with `400 RefreshError: invalid_scope` on first token refresh (or eagerly during WIF `get_project_id()`), except under self-signed JWT access (`always_use_jwt_access=True`, enabled on `BigQueryReadClient` and non-default universe domains for `service_account.Credentials` without a domain-wide delegation `subject`), where invalid scopes fail on the RPC (`PERMISSION_DENIED` / `UNAUTHENTICATED`). Because `BigQueryReadClient` is lazy, Storage-only RPC auth errors surface on the first Storage-eligible fetch rather than `engine.connect()`.

### Usage Examples (Documentation Contract)

These patterns form the public usage contract documented in `docs/connection.rst`:

```python
from sqlalchemy import create_engine, engine_from_config
from sqlalchemy.engine import URL

# 1. Keep Drive access via connect_args (works in 1.20.0+ and 2.0.0+)
engine = create_engine(
    "bigquery://my-project/my_dataset",
    connect_args={
        "client_options_scopes": (
            "https://www.googleapis.com/auth/cloud-platform",
            "https://www.googleapis.com/auth/drive",  # or drive.readonly
        )
    },
)

# 2. Match the 2.0.0 default (cloud-platform only)
engine = create_engine(
    "bigquery://my-project/my_dataset",
    connect_args={
        "client_options_scopes": (
            "https://www.googleapis.com/auth/cloud-platform",
        )
    },
)

# 3. URL-only connectors (unencoded; triple slash when omitting project/dataset)
engine = create_engine(
    "bigquery:///?client_options_scopes="
    "https://www.googleapis.com/auth/cloud-platform,"
    "https://www.googleapis.com/auth/drive"
)

# Programmatic URL.create() requires drivername and a single comma-separated string
url = URL.create(
    "bigquery",
    host="my-project",
    query={
        "client_options_scopes": "https://www.googleapis.com/auth/cloud-platform"
    },
)

# 4. Python-backed config loader (for example, Alembic env.py)
engine = engine_from_config(
    {"sqlalchemy.url": "bigquery://my-project/my_dataset"},
    prefix="sqlalchemy.",
    connect_args={
        "client_options_scopes": (
            "https://www.googleapis.com/auth/cloud-platform",
        )
    },
)
```

```ini
# URL-based .ini configuration
[alembic]
sqlalchemy.url = bigquery://my-project/my_dataset?client_options_scopes=https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/drive
```

In `.ini` files parsed by `configparser`, prefer unencoded scope URIs; a `%` in a percent-encoded sequence triggers `configparser.InterpolationSyntaxError` unless doubled to `%%`.

## Alternatives Considered

### Rely solely on `connect_args={"client": ...}`

* **Pros:** Zero new scope configuration surface; works for Python callers who construct their own `bigquery.Client`.
* **Cons:** Forces callers to manage `bigquery.Client` construction, bypassing URL parameters, `default_dataset`, `billing_project_id`, and `sqlalchemy/` user-agent telemetry. Does not work in URL-only connectors or `.ini` files.
* **Reason for Rejection:** URL-only connectors and declarative configurations need a direct scope-override path before `2.0.0`.

### Keep legacy `create_engine(..., client_options={"scopes": ...})` and `?scopes=...` instead of flat `client_options_scopes`

* **Pros:** Shorter URL key (`?scopes=`) and reuses the `1.19.0` `client_options` dialect keyword argument.
* **Cons:** Contradicts Lifecycle Stage 1a, which deprecates `create_engine(..., client_options=...)` (removed in `2.0.0`) and enforces one uniform prefix boundary (`client_options_*`) across URLs, `connect_args`, and `google.cloud.bigquery.dbapi.connect()`. Teaching `client_options={"scopes": ...}` would guide users onto an already-deprecated API.
* **Reason for Rejection:** Aligning on `connect_args={"client_options_scopes": (...)}` and `?client_options_scopes=...` gives callers one configuration that works across `1.20.0+` and `2.0.0+`.

### Leave Python `connect_args["client_options_scopes"]` validation relaxed in `dbapi.connect()`

* **Pros:** Avoids adding an RFC 6749 §3.3 regex check to upstream `google.cloud.bigquery.dbapi.connect()`.
* **Cons:** Lets `[""]`, `["a b"]`, and `["a,b"]` bypass Python-channel validation in `2.0.0` (after `BigQueryDialect.connect()` is deleted), causing inconsistent delimiter splitting across SA/STS (`" ".join`) vs. Cloud Run metadata (`",".join`) and diverging from URL `?client_options_scopes=` validation.
* **Reason for Rejection:** Enforcing RFC 6749 §3.3 `scope-token` (excluding `,`) and order-preserving deduplication upstream in `dbapi.connect()` (`engine-and-connection-lifecycle.md` Order `1`, `3.48.0`) keeps URL and Python channels identical across `1.x` and `2.0.0` while also protecting direct DB-API callers.

### Warn or raise `ValueError` when explicit `client_options_scopes` meets pre-scoped or non-`Scoped` `connect_args={"credentials": ...}`

* **Pros:** Flags dead scope configuration when a caller passes pre-scoped credentials alongside explicit `client_options_scopes`.
* **Cons:** Contradicts `google-cloud-core`'s `with_scopes_if_required()` no-op behavior across Google Cloud Python clients, breaks shared-URL + pre-scoped `connect_args={"credentials": shared_creds}` setups (and `AnonymousCredentials` tests), cannot catch ambient `gcloud` / GCE ADC (which loads inside `bigquery.Client.__init__`), and would either prevent deleting `BigQueryDialect.connect()` in `2.0.0` or diverge upstream `dbapi.connect()` from `bigquery.Client`.
* **Reason for Rejection:** Follow `google-cloud-core`'s no-op behavior, skip `1.x` default-scope injection and `DefaultScopesFutureWarning` when credentials do not require scopes, and document the behavior clearly.

### Make scopes additive (or add `extra_scopes` / export `DEFAULT_SCOPES`)

* **Pros:** Lets callers add scopes without listing `cloud-platform` or lets callers reference a package constant.
* **Cons:** Additive semantics prevent dropping `drive` (the primary motivation), and exporting `DEFAULT_SCOPES` creates a public constant whose value would change or break in `2.0.0`.
* **Reason for Rejection:** Replacement semantics matching `ClientOptions.scopes` let callers both narrow and widen scopes explicitly with stable literal URIs.

### Drop `drive` in a single release or narrow the `2.0.0` default to `bigquery` only

* **Pros:** Eliminates the `1.x` warning cycle (single release) or further narrows default OAuth scopes (`bigquery` only).
* **Cons:** Dropping `drive` without advance warning breaks Drive-backed external tables at query time with `403`. Narrowing the `2.0.0` default to `bigquery` diverges from `google.cloud.bigquery.Client.SCOPE` (`cloud-platform`) and breaks workloads relying on `cloud-platform` for Compute Engine VM access scopes on Cloud Storage external tables or WIF project discovery.
* **Reason for Rejection:** A `1.x` opt-in warning window followed by aligning `2.0.0` with `bigquery.Client.SCOPE` (`cloud-platform`) gives Drive users a migration window without diverging from `google-cloud-bigquery`.

### Stop injecting `_helpers.SCOPES` in `1.x`

* **Pros:** Deletes the `1.x` fallback shim from `BigQueryDialect.connect()` immediately.
* **Cons:** `bigquery.Client` defaults to `Client.SCOPE` (`cloud-platform` alone), which would immediately drop `drive` in a `1.x` minor release and break Drive-backed external tables without warning.
* **Reason for Rejection:** Retaining the `1.x` `_helpers.SCOPES` fallback with `DefaultScopesFutureWarning` preserves backward compatibility until `2.0.0`.

### Proactively call `credentials.refresh()` during client creation to inspect ADC scopes

* **Pros:** Could detect when authorized-user or GCE VM metadata ADC ignores requested scopes.
* **Cons:** Adds network I/O, latency, and token-endpoint quota usage during client creation, breaks offline/mocked credential tests, and still cannot verify scopes on credentials whose `scopes` attribute is unset or reflects requested rather than granted scopes (GCE metadata).
* **Reason for Rejection:** Documenting credential-type enforcement avoids unnecessary token requests and broken tests.

### Emit plain `FutureWarning` / `DeprecationWarning`, add stateful per-dialect deduplication, or expand the `stacklevel` skip list

* **Pros:** Plain `FutureWarning` avoids adding a class; `DeprecationWarning` is silent by default; per-dialect state suppresses repeat warnings across call sites; extra skip prefixes hide `pandas`/`flask_sqlalchemy`/`superset` wrapper frames.
* **Cons:** Plain `FutureWarning` cannot be filtered without silencing SQLAlchemy/pandas warnings; `DeprecationWarning` is hidden by default and delays migration; stateful dialect flags reinvent Python's `warnings` registry, break `-W always` and repeated `pytest.warns()` tests, and add thread-safety/branch-coverage overhead; maintaining an open-ended third-party library skip list is brittle.
* **Reason for Rejection:** A dedicated `DefaultScopesFutureWarning(FutureWarning)` emitted via Python's standard `warnings` module using Stage 1a's SQLAlchemy-aligned `_find_caller_stacklevel()` gives targeted filtering with zero mutable dialect state.

### Keep local `_helpers._normalize_client_options()` on `google-api-core >= 2.28.0` instead of upgrading in Phase 0

* **Pros:** Avoids pulling `google-api-core >= 2.46.2`'s mandatory `opentelemetry-api >= 1.44.0, < 2.0.0` dependency for environments pinned to older OpenTelemetry releases.
* **Cons:** Leaves duplicated helper code tracked in [`googleapis/google-cloud-python#19297`](https://github.com/googleapis/google-cloud-python/issues/19297) and keeps the `google-api-core` lower bound behind `2.46.1`/`2.46.2` host/path-template hardening and cloud-wide transitive dependency updates.
* **Reason for Rejection:** Upgrading to `google-api-core >= 2.46.2, < 3.0.0` in Phase 0 aligns with cloud-wide transitive security hygiene while retiring `#19297`.

## Non-Functional Requirements

* **Compatibility:** Support Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0` across `1.x` and `2.0.0`; preserve existing `1.x` 3-scope defaults when scopes are omitted on dialect-created clients.
* **Security & Redaction:** Never include `url` (which may carry `credentials_base64` or `client_options_api_key` before `engine_created()` installs `_CredentialsHidingURL`) or raw scope strings/segments in warnings or exceptions. Never mutate caller `connect_args` containers.
* **Resource Safety:** Close any newly opened DB-API connection on `BaseException` if `DefaultScopesFutureWarning` raises (such as under `-W error`), preventing socket/session leaks.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`branch = True`, `fail_under = 100`), pass `nox -s docs` (`sphinx-build -W`), `nox -s docfx`, `nox -s lint`, `nox -s lint_setup_py`, and `tests/unit/test_doctests.py`.

## Risks & Limits

| Risk / Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **`google-api-core >= 2.46.2` requires `opentelemetry-api >= 1.44.0, < 2.0.0`** | Environments pinned to older `opentelemetry-api` (such as some Airflow/dbt setups) must upgrade `opentelemetry-api` before installing Phase 0+. | Pin all raised lower bounds (`google-api-core==2.46.2`, `opentelemetry-api==1.44.0`, `googleapis-common-protos==1.69.2`, `proto-plus==1.26.1`, `grpcio-status==1.59.0`) in `testing/constraints-3.11.txt` and validate resolution in `unit-3.11`. |
| **SQLAlchemy `make_url(keep_blank_values=False)` blank-value stripping** | An unset env var in `?client_options_scopes=${BQ_SCOPES}` is stripped before `parse_url()` runs: in `1.21.0` it falls back to the 3-scope default with `DefaultScopesFutureWarning`; in `2.0.0` (no warning) it **fails open silently** to `cloud-platform` (widening a `bigquery`-only config). | Document the caveat in `docs/connection.rst`; recommend validating non-empty env vars before URL interpolation or preferring `connect_args={"client_options_scopes": (...)}` (where an empty sequence fails closed with `ValueError`). |
| **Downgrade silently re-widens scopes (or breaks warning import)** | Downgrading below `1.20.0` (or `google-cloud-bigquery < 3.48.0`) re-enables hardcoded 3-scope defaults; downgrading below `1.21.0` breaks `from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning`. | Document exact minimum-version pins in `docs/connection.rst`: `sqlalchemy-bigquery >= 1.20.0` + `google-cloud-bigquery >= 3.48.0` for narrowed scopes, and `sqlalchemy-bigquery >= 1.21.0` when importing `DefaultScopesFutureWarning`. |
| **Untrusted URL query injection** | Under Lifecycle Stage 1a, URL `?client_options_scopes=` overrides legacy `create_engine(..., client_options=...)`. | Document in `docs/connection.rst` to pin `connect_args={"client_options_scopes": (...)}` (which overrides URL query params via `.union()`) or strip untrusted URL query parameters before `create_engine()`. |
| **Lazy `-W error`, `QueuePool` attribution, and wrapper frames** | Services running `-W error` pass startup and fail on first pool checkout/recycle; `QueuePool` attributes the warning to whichever call site opens a new connection; frames inside third-party wrappers (`pandas`, `flask_sqlalchemy`, `superset`) are not skipped; custom `creator=`/`pool=`/`do_connect` returning a connection bypass `BigQueryDialect.connect()`. | Document in `docs/connection.rst` that `DefaultScopesFutureWarning` fires on connection checkout, instruct filtering by `category=DefaultScopesFutureWarning`, and verify rollback closes connections on `-W error`. |
| **Local `gcloud` ADC and GCE/pre-scoped silent no-ops** | Local developers on `gcloud auth application-default login` see `DefaultScopesFutureWarning` even though `google-auth` ignores requested scopes on authorized-user ADC—silencing the warning locally does not verify SA scope narrowing in production. Pre-scoped `connect_args={"credentials": ...}` and GCE VM metadata ADC also ignore requested scopes. | Call out all silent no-op credential types prominently in `docs/connection.rst` and warn that local `gcloud` ADC cannot validate narrowed SA scopes. |

## Additional Resources

* [`googleapis/google-cloud-python#19294`](https://github.com/googleapis/google-cloud-python/pull/19294) (`client_options` in `1.19.0`) and [`googleapis/google-cloud-python#19297`](https://github.com/googleapis/google-cloud-python/issues/19297) (upstream `normalize_client_options()`).
* [`google-api-core` `CHANGELOG.md`](../../../google-api-core/CHANGELOG.md) (`2.46.0`–`2.46.2` release notes) and [`google-api-core` `pyproject.toml`](../../../google-api-core/pyproject.toml).
* [RFC 6749 §3.3 — Access Token Scope](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) (`scope-token` grammar).
* [SQLAlchemy Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html).
* Companion designs: [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), and [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md).

## Future Improvements

* **Rollout Phase 2 (`2.0.0`, internal issue `b/581920240`):** Warning-window timing is decided in `b/581920240`. Deleting `BigQueryDialect.connect()` in Lifecycle Stage 2 drops `_helpers.SCOPES` and stops emitting `DefaultScopesFutureWarning`, narrowing the default to `bigquery.Client.SCOPE` (`cloud-platform` only). Retain `DefaultScopesFutureWarning` (alongside retired Lifecycle `1.x` warning subclasses) in `sqlalchemy_bigquery.exceptions` as a documented inert class through `2.x` (removed in `3.0.0`) so cross-version `warnings.filterwarnings` imports continue working.

---

## Detailed Implementation Plan

### Target Files to Create/Modify

*(Path coordination: if [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges before Phase 0 or Phase 1, apply edits to `sqlalchemy_bigquery/_helpers.py` and `sqlalchemy_bigquery/base.py` under `sqlalchemy_bigquery/_core/{helpers,base}.py` and adjust unit-test imports accordingly.)*

Canonical merge sequence: **Rollout Phase 0** (independent, `1.19.x`) + **`ParsedURL` Refactor** ([`parsed-url-refactor.md`](./parsed-url-refactor.md)) + **Docs Modernization** ([`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md)) → **Upstream `google-cloud-bigquery 3.48.0` & Lifecycle Stage 1** ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), `1.20.0` / `1.20.x`) → **Rollout Phase 1 (`1.21.0`)** → **`2.0.0`** (Lifecycle Stage 2 + Rollout Phase 2). Relative file links resolve from `docs/designs/configurable-oauth-scopes.md`.

#### Rollout Phase 0 PR (`1.19.x`, independent) — Upgrade `google-api-core` to `>=2.46.2` & Adopt `normalize_client_options()`

##### 1. [`setup.py`](../../setup.py) (Modify)

* **Type / Scope:** Package dependency configuration.
* **Proposed Changes:** Raise `google-api-core` in `install_requires` from `>= 2.25.0, <3.0.0` to `>= 2.46.2, <3.0.0` (hardened release providing `google.api_core.client_options.normalize_client_options()` from `2.46.0`, `is_googleapis_host` guards from `2.46.1`, and `path_template` hardening from `2.46.2`).

##### 2. [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt) (Modify)

* **Type / Scope:** Minimum-version test constraints.
* **Proposed Changes:** Raise `google-api-core==2.25.0` to `google-api-core==2.46.2` and add pins for the lower bounds required by `google-api-core[grpc]==2.46.2`:
  * `opentelemetry-api==1.44.0`
  * `googleapis-common-protos==1.69.2`
  * `proto-plus==1.26.1`
  * `grpcio-status==1.59.0`
  *(Existing pins `google-auth==2.55.2`, `grpcio==1.59.0`, `protobuf==6.33.5`, and `requests==2.33.0` already satisfy `google-api-core==2.46.2`.)*

##### 3. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) & [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Internal client-options normalization cleanup.
* **Proposed Changes:**
  * In `_helpers.py`: delete `_normalize_client_options()`, its `#19297` `TODO`, and the unused `copy` import; replace the call inside `create_bigquery_client()` with `client_options_lib.normalize_client_options(client_options)`.
  * In `base.py` (only if Lifecycle Stage 1a merges before Phase 0): add `from google.api_core import client_options as client_options_lib` and replace `_helpers._normalize_client_options(...)` in `BigQueryDialect.create_connect_args()` with `client_options_lib.normalize_client_options(...)`. *(No test files import `_normalize_client_options` directly.)*

##### 4. [`docs/designs/engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Modify)

* **Type / Scope:** Companion design baseline sync (historical `1.19.0` description sections).
* **Proposed Changes:** After Phase 0 merges, update baseline references to `_normalize_client_options()` in **Phase 2 — Step 6**, **Traces of Two Implemented Parameters**, the `client_options` row of **Connection and Client Parameters**, and the `_helpers.py` row of **Appendix: Tracked Source Files & Maintenance** to `google.api_core.client_options.normalize_client_options()`.

#### Rollout Phase 1 PR (`1.21.0`) — `DefaultScopesFutureWarning` & OAuth Scopes Documentation

*(Merges after Rollout Phase 0, [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), and Lifecycle Stage 1 in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).)*

##### 5. `sqlalchemy_bigquery/exceptions.py` (Modify)

* **Type / Scope:** Public Python warning module (created by Lifecycle Stage 1a).
* **Proposed Changes:** Add `"DefaultScopesFutureWarning"` to `__all__` and define:
  ```python
  class DefaultScopesFutureWarning(FutureWarning):
      """Emitted when default 1.x OAuth scopes are used instead of explicit scopes.

      In 2.0.0, ``sqlalchemy-bigquery`` will drop the
      ``https://www.googleapis.com/auth/drive`` and
      ``https://www.googleapis.com/auth/bigquery`` default scopes, keeping only
      ``https://www.googleapis.com/auth/cloud-platform``. Dropping ``drive``
      breaks queries against Google Drive-backed external tables unless callers
      supply explicit replacement scopes. Retained as an inert class through 2.x
      (removed in 3.0.0) so cross-version warning filters remain importable.
      """
  ```

##### 6. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) (Modify)

* **Type / Scope:** Temporary `1.x` `BigQueryDialect.connect()` default-scope fallback warning and rollback.
* **Proposed Changes:**
  * Add `import contextlib`, `from google.auth.credentials import Scoped`, and import `DefaultScopesFutureWarning` from `.exceptions` (`warnings` is already imported by Lifecycle Stage 1a).
  * Define `_DEFAULT_SCOPES_WARNING_MESSAGE` (single line at runtime):
    ```python
    _DEFAULT_SCOPES_WARNING_MESSAGE = (
        "In 2.0.0, sqlalchemy-bigquery will drop the default "
        "'https://www.googleapis.com/auth/drive' and "
        "'https://www.googleapis.com/auth/bigquery' OAuth scopes, keeping only "
        "'https://www.googleapis.com/auth/cloud-platform'. Dropping 'drive' "
        "breaks queries against Google Drive-backed external tables unless you "
        "pass explicit replacement scopes via "
        "connect_args={'client_options_scopes': (...)} or "
        "?client_options_scopes=.... To suppress this warning: import warnings; "
        "from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning; "
        "warnings.filterwarnings('ignore', category=DefaultScopesFutureWarning)"
    )
    ```
  * In `BigQueryDialect.connect(*cargs, **cparams)` (building on Lifecycle Stage 1a's Step 3):
    * Guard the `credentials` check on `creds is None or (isinstance(creds, Scoped) and creds.requires_scopes)` so non-`Scoped` objects do not raise `AttributeError` and pre-scoped/non-`Scoped` credentials skip default-scope injection.
    * Track locally whether Step 3 injected `client_options_scopes=_helpers.SCOPES` (no new parameters or attributes).
    * After `conn = super().connect(*cargs, **cparams)` succeeds, if default scopes were injected, emit `warnings.warn(_DEFAULT_SCOPES_WARNING_MESSAGE, DefaultScopesFutureWarning, stacklevel=_helpers._find_caller_stacklevel())` inside `try ... except BaseException:`, calling `conn.close()` inside `contextlib.suppress(Exception)` before re-raising.

##### 7. [`docs/reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Sphinx API reference under opt-in `autodoc` (`docs/conf.py` removes `"members": True` in [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md)).
* **Proposed Changes:** Confirm the **Exceptions** subsection includes explicit `:members:` on `.. automodule:: sqlalchemy_bigquery.exceptions` (or add `.. autoexception:: DefaultScopesFutureWarning`) so `DefaultScopesFutureWarning` renders in `reference.html` and `docfx_yaml/toc.yml`.

##### 8. `docs/connection.rst` (Modify)

* **Type / Scope:** Single canonical connection user guide (created by [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md) and updated for flat parameters by Lifecycle Stage 1a).
* **Proposed Changes:** Add an **OAuth Scopes** section spelling out service account, Compute Engine, and Application Default Credentials on first use, covering:
  * Replacement semantics and examples from [Usage Examples (Documentation Contract)](#usage-examples-documentation-contract) (`connect_args={"client_options_scopes": (...)}`, `?client_options_scopes=...` including triple-slash `bigquery:///?client_options_scopes=...`, `URL.create(...)`, `engine_from_config()`, and `alembic.ini` with the `%%` `configparser` note).
  * The `2.0.0` narrowing notice, `DefaultScopesFutureWarning` suppression snippets (`warnings.filterwarnings`, `-W`, `PYTHONWARNINGS`, `pyproject.toml`), and note that `module="sqlalchemy_bigquery"` does not suppress the warning because it targets the caller's frame.
  * The credential-type enforcement table (including `drive.readonly`, unscoped vs. pre-scoped `connect_args={"credentials": ...}`, `client_options_api_key`, impersonated SA JSON, GCE `credentials.scopes`/`has_scopes()` behavior, and the caveat that local `gcloud` authorized-user ADC cannot verify SA scope narrowing).
  * Validation and blank-value caveats: RFC 6749 §3.3 `scope-token` (excluding `,`) enforced on both URL and `connect_args`, SQLAlchemy `make_url(keep_blank_values=False)` dropping blank `?client_options_scopes=` (including the `2.0.0` silent fail-open risk on unset `${BQ_SCOPES}` templates), and recommending `connect_args={"client_options_scopes": (...)}` for untrusted URLs or blank-env-var safety.
  * Downgrade pins (`sqlalchemy-bigquery >= 1.20.0` and `google-cloud-bigquery >= 3.48.0` to enforce narrowed scopes; `sqlalchemy-bigquery >= 1.21.0` when importing `DefaultScopesFutureWarning`), external-table scope pitfalls (`bigquery` alone vs. `drive` / `devstorage.*`), lazy checkout `-W error` / `QueuePool` attribution notes, and troubleshooting bullets (`403` on Drive external tables, `403 insufficient authentication scopes`, `400 invalid_scope` / self-signed JWT RPC errors, silent no-ops on fixed-scope ADC, and `connect_args={"client": ...}` + `client_options_scopes` `ValueError`).
  * Keep any `>>>` doctests valid under `tests/unit/test_doctests.py` (use `.. code-block:: python` for illustrative non-doctest snippets).

##### 9. [`docs/designs/README.md`](./README.md) & [`docs/designs/configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) (Modify)

* **Type / Scope:** Contributor design index and document status metadata.
* **Proposed Changes:** When Rollout Phase 1 merges, update `configurable-oauth-scopes.md`'s status from `Draft` to `Phase 1 Implemented` in both `docs/designs/README.md` and `configurable-oauth-scopes.md` (`* **Status:** Phase 1 Implemented`).

##### 10. `tests/unit/test_exceptions.py` (Modify)

* **Type / Scope:** Public warning unit tests (created by Lifecycle Stage 1a).
* **Proposed Changes:** Verify `"DefaultScopesFutureWarning"` is in `sqlalchemy_bigquery.exceptions.__all__`, `issubclass(DefaultScopesFutureWarning, FutureWarning)`, and that `from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning` and `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` resolve to the same class object.

##### 11. [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Dialect checkout warning, skip-condition, `stacklevel`, and rollback unit tests (reusing Lifecycle Stage 1a's updated `faux_conn` fixture, targeting 100% branch coverage under `.coveragerc`).
* **Proposed Changes:**
  * **Default warning & `stacklevel`:** Verify `DefaultScopesFutureWarning` is emitted on checkout and targets the test `engine.connect()` (or pool `.connect()`) line for `create_engine()`, `engine_from_config()`, and `create_pool_from_url()` (skipped on SQLAlchemy `<2.0.10` via `@pytest.mark.skipif(not hasattr(sqlalchemy, "create_pool_from_url"), reason="create_pool_from_url requires SQLAlchemy >= 2.0.10")`). Verify suppression via `warnings.filterwarnings("ignore", category=DefaultScopesFutureWarning)` inside `warnings.catch_warnings()` with `warnings.simplefilter("error")`.
  * **Explicit scopes suppress warning:** Verify no `DefaultScopesFutureWarning` when scopes are passed via `?client_options_scopes=...` or `connect_args={"client_options_scopes": (...)}`.
  * **Skipped auth / client modes:** Verify no `DefaultScopesFutureWarning` and no `_helpers.SCOPES` injection when:
    * `client` is supplied via `connect_args={"client": ...}`, positional `cargs[0]`, or `DialectEvents.do_connect` (also verify positional `cargs=(None,)` still triggers default-scope injection and warning).
    * `client_options_api_key` is supplied.
    * `connect_args={"credentials": ...}` is pre-scoped (`requires_scopes == False`) or non-`Scoped` (`AnonymousCredentials()`, `api_key.Credentials`, ensuring no `AttributeError`).
  * **Unscoped `Scoped` credentials emit warning:** Verify `connect_args={"credentials": ...}` with `isinstance(creds, Scoped)` and `requires_scopes == True` receives `_helpers.SCOPES` and emits `DefaultScopesFutureWarning` when `client_options_scopes` is omitted.
  * **Post-connect ordering & `-W error` rollback:** Under `warnings.simplefilter("error")`:
    * Confirm an error raised by `super().connect()` propagates directly without emitting `DefaultScopesFutureWarning`.
    * Confirm that when `super().connect()` succeeds and `DefaultScopesFutureWarning` raises, `conn.close()` is called before re-raising.
    * Confirm that if `conn.close()` raises an `Exception` during rollback, the secondary close error is suppressed and `DefaultScopesFutureWarning` still propagates.

### Explicitly Untouched Files

* [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) — Lifecycle Stage 1a already exports `exceptions` in `__all__`.
* [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) — Lifecycle Stage 1a already parses and validates `?client_options_scopes=...`.
* [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) *(Phase 1)* — Phase 0 removes `_normalize_client_options()`; Lifecycle Stage 1a owns `_find_caller_stacklevel()`; `create_bigquery_client()` is private and scheduled for deletion in `2.0.0`.
* [`README.rst`](../../README.rst) & [`docs/README.rst`](../README.rst) — [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md) makes `docs/connection.rst` the single canonical connection guide (keep `README.rst` concise; if a one-line link is added, mirror it in `docs/README.rst`, verified by `test_doctests.py`).
* [`docs/index.rst`](../index.rst) — already includes `connection` and `reference` in its `toctree`.
* [`MANIFEST.in`](../../MANIFEST.in), [`.coveragerc`](../../.coveragerc), and `synthtool`-generated files — `setuptools.find_namespace_packages()` already includes `sqlalchemy_bigquery/exceptions.py`; coverage thresholds (`branch = True`, `fail_under = 100`) and repo template files need no edits.
* [`noxfile.py`](../../noxfile.py) — already defines `unit`, `cover`, `lint`, `lint_setup_py`, `docs`, `docfx`, `prerelease_deps`, `system`, and `compliance`.
* [`tests/unit/conftest.py`](../../tests/unit/conftest.py), [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py), [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), and [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py) — Lifecycle Stage 1a owns `faux_conn`, URL scope parsing tests, `_find_caller_stacklevel()` tests, and flat `cparams` tests; Phase 1 does not emit warnings inside `create_bigquery_client()`.
* Sibling packages `google-cloud-bigquery` and `google-api-core` — `google-api-core >= 2.46.2` is already published; upstream `dbapi.connect()` RFC 6749 §3.3 `client_options_scopes` validation ships in Lifecycle Order `1` (`google-cloud-bigquery 3.48.0`, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)).

### Verification Plan

Run all commands from `packages/sqlalchemy-bigquery/` with `nox` installed for Rollout Phases 0 and 1, skipping items marked *(Phase 1 only)* during Phase 0:

* **Unit Tests, Doctests & 100% Branch Coverage (`.coveragerc` `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
  `unit-3.11` validates lower-bound dependency resolution (`testing/constraints-3.11.txt`, including `sqlalchemy==1.4.41`, `google-api-core==2.46.2`, `opentelemetry-api==1.44.0`, `googleapis-common-protos==1.69.2`, `proto-plus==1.26.1`, `grpcio-status==1.59.0`, and `google-cloud-bigquery==3.48.0` after Lifecycle Stage 1a); `unit-3.15` (`DEFAULT_PYTHON_VERSION`) tests the latest stable SQLAlchemy `2.x` release (`upb` selects the default protobuf backend; run `3.12`–`3.14` in CI). After [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), `unit` automatically executes `tests/unit/test_doctests.py` (doctests and `README.rst`/`docs/README.rst` parity). `cover` aggregates coverage and fails below 100% branch coverage.
* **Static Analysis, Formatting & Packaging:**
  ```bash
  nox -s lint lint_setup_py
  ```
  `lint` runs `ruff check --select I`, `ruff format --check`, `flake8`, and `scripts/check_compiler_safety.py`; `lint_setup_py` runs `python setup.py check --restructuredtext --strict`.
* **Documentation & DocFX *(Phase 1 only)*:**
  ```bash
  nox -s docs
  nox -s docfx
  find docs/_build/html -iname '*design*'
  ```
  Both `docs` and `docfx` clear `docs/_build` (`noxfile.py` lines `542` and `583`). `docs` enforces `sphinx-build -W`; `docfx` builds the Google Cloud reference YAML (both exclude `"designs"` via `docs/conf.py`). Confirm `find` returns no matches, and verify `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` appears in `docs/_build/html/reference.html` and `docs/_build/html/docfx_yaml/toc.yml`.
* **Prerelease Dependencies *(Phase 1 only)*:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  ```
* **System & Compliance Tests (CI with GCP credentials):** Confirm `nox -s "system-3.12(test_type='system')"` and `nox -s compliance` pass.
