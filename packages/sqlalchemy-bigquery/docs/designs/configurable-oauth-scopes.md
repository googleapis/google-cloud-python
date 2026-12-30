# Configurable OAuth Scopes for `sqlalchemy-bigquery`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-30
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors implementing or reviewing `DefaultScopesFutureWarning`, OAuth scope documentation, and the `2.0.0` default-scope narrowing.
* **Tracking:** Google-internal secondary context `b/581920240`; prerequisite `google-api-core >= 2.46.2` upgrade completed in [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781) (closing [`googleapis/google-cloud-python#19297`](https://github.com/googleapis/google-cloud-python/issues/19297)).
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-api-core>=2.46.2,<3.0.0` (via [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781)), `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`. *(Sibling-package notes reflect `googleapis/google-cloud-python` monorepo `HEAD` unless stated otherwise.)*
* **Roadmap:** Co-delivered inside Milestone `SQB-5` (`1.M2`, combined with [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) into a single PR) and narrowed in `SQB-6` (`2.0.0`) in [`2.0-roadmap.md`](./2.0-roadmap.md).
* **Direct Dependencies:** Lifecycle mechanics in `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)) and [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781).

---

## Overview

`sqlalchemy-bigquery` requests three hardcoded OAuth scopes—`bigquery`, `cloud-platform`, and `drive`—for every dialect-created BigQuery client, and `1.19.0` ignores `client_options.scopes` passed to `create_engine()`. *(Throughout this document, shorthand scope names omit the `https://www.googleapis.com/auth/` prefix; `bigquery` is covered by `cloud-platform`.)*

This design specifies the OAuth scopes contract **co-delivered inside `SQB-5` (`1.M2`)** ahead of **`SQB-6` (`2.0.0`, public soak criteria in [`2.0-roadmap.md`](./2.0-roadmap.md) Gate 3; Google-internal secondary context `b/581920240`)**, when the default narrows to `https://www.googleapis.com/auth/cloud-platform` (matching `google.cloud.bigquery.Client.SCOPE`):

* **Co-delivered in `SQB-5` (`1.M2`):** Add `DefaultScopesFutureWarning` to `sqlalchemy_bigquery.exceptions`, add `used_default_scopes` tracking in `BigQueryDialect.connect()` across Shim 2 (temporary legacy `Credentials` cache) and Shim 3 (`helpers.SCOPES` fallback) and emit `DefaultScopesFutureWarning` after `super().connect()` succeeds (closing the opened connection if emitting the warning raises), and publish the **OAuth Scopes** guide inside `docs/connection.rst`.

**Prerequisite infrastructure (owned by other designs/PRs):**

* **`google-api-core >= 2.46.2` ([`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781)):** Raises `google-api-core` to `>=2.46.2,<3.0.0`, pins its transitive lower bounds (`opentelemetry-api`, `googleapis-common-protos`, `proto-plus`, `grpcio-status`), and adopts `google.api_core.client_options.normalize_client_options()`.
* **Lifecycle mechanics in `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), `1.M2`, building on `SQB-1`–`SQB-3`, `#19781`, and PyPI `google-cloud-bigquery >= gcb-3.M1`):** Delivers flat `?client_options_scopes=...` URL parsing, `connect_args={"client_options_scopes": (...)}`, upstream RFC 6749 §3.3 scope validation in `google.cloud.bigquery.dbapi.connect()`, `sqlalchemy_bigquery.exceptions`, `helpers._find_caller_stacklevel()`, `docs/connection.rst`, and the 3-shim `1.x` `BigQueryDialect.connect()` override.

Shipping `DefaultScopesFutureWarning` and the OAuth scopes section of `docs/connection.rst` inside the same `SQB-5` (`1.M2`) PR allows `1.M2` to release in a single automated Librarian PR without a manual hold, introducing opt-in scope configuration and its advance warning together.

## The Problem

Callers at `1.19.0` cannot drop the Google Drive OAuth scope or prepare for a narrower default without building their own `bigquery.Client`, bypassing `sqlalchemy-bigquery`'s URL parameters, `default_dataset`, `billing_project_id`, and `sqlalchemy/` user-agent header:

* **Unconditional Google Drive scope by default:** Every dialect-created client requests `drive` alongside `bigquery` and `cloud-platform`—even for workloads that do not query Drive-backed external tables—whereas `google.cloud.bigquery.Client.SCOPE` requests only `cloud-platform`.
* **`client_options.scopes` is ignored in `1.19.0`:** Because `1.19.0`'s `create_bigquery_client()` pre-scopes credentials with hardcoded `SCOPES` before forwarding `client_options`, `bigquery.Client.__init__` leaves those credentials unchanged and discards the caller's scopes.
* **No gradual migration path to `2.0.0`:** Dropping `drive` in a single release without an opt-in override and advance warning breaks existing workloads using Drive-backed external tables, causing `403` errors at query time. URL-only CLIs and UI connectors that cannot pass Python `connect_args` also need a way to set scopes before `2.0.0`.
* **Undocumented credential-type scope limits:** Several Application Default Credentials (ADC) types in `google-auth`—including authorized-user credentials from `gcloud auth application-default login` and Compute Engine (GCE) VM metadata credentials—silently ignore requested scopes. Without documentation, callers may assume passing scopes narrowed or widened those tokens.

## Goals

* **`SQB-5` (`1.M2`) — advance warning:** Preserve the `1.x` 3-scope default when scopes are omitted on dialect-created clients and emit `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` at the caller's frame (Python 3.11-compatible) once connection setup succeeds whenever `used_default_scopes` is `True` (across both Shim 2's temporary legacy `Credentials` cache and Shim 3's `helpers.SCOPES` fallback), closing the connection if emitting the warning raises (for example, under `-W error`). Skip default-scope injection and the warning when a caller supplies `client`, explicit `client_options_scopes`, `client_options_api_key`, or pre-scoped / non-scoped `credentials`.
* **`SQB-5` (`1.M2`) — documentation & verification:** Publish scope configuration, credential-type enforcement, downgrade pins, and troubleshooting documentation in `docs/connection.rst`, verify `DefaultScopesFutureWarning` renders in the Sphinx API reference, and maintain 100% branch coverage across Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0`.

## Non-Goals

* Narrowing the default scopes (dropping `drive` and `bigquery`) in `1.x`; that happens in `SQB-6` (`2.0.0`, Gate 3 in [`2.0-roadmap.md`](./2.0-roadmap.md)).
* Upgrading `google-api-core` to `>=2.46.2` and adopting `normalize_client_options()` — completed in standalone PR [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781).
* Re-specifying URL `?client_options_scopes=` parsing, `connect_args` merging, or `dbapi.connect()` scope validation here; those contracts are owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#architectural-contracts) (`SQB-5` and upstream `google-cloud-bigquery` `GCB-3` / `gcb-3.M1`).
* Preserving `1.x` external-caller behavior or scope handling in private helper `sqlalchemy_bigquery._core.helpers.create_bigquery_client()` (relocated by `SQB-1` and deleted in `SQB-6` / `2.0.0`).
* Adding an additive `extra_scopes` parameter, an exported `DEFAULT_SCOPES` constant, or proactive `credentials.refresh()`; or raising `ValueError` or warnings when explicit `client_options_scopes` is paired with pre-scoped or non-scoped `connect_args={"credentials": ...}`.

## Critical User Journeys (CUJs)

### CUJ 1: Retaining Google Drive Access Across the `2.0.0` Default Change

* **Given:** A user runs `sqlalchemy-bigquery` with a service account (SA) or Cloud Run / App Engine ADC against BigQuery external tables backed by Google Drive.
* **When:** The user upgrades to `1.M2`, sees `DefaultScopesFutureWarning` on `engine.connect()`, and sets replacement scopes via `connect_args={"client_options_scopes": (...)}` or `?client_options_scopes=...` containing `cloud-platform` (or `bigquery`) and `drive` (or `drive.readonly`).
* **Then:** The warning stops, the dialect-created client requests Drive access without mutating caller objects, and the same configuration continues to work after upgrading to `2.0.0`.

### CUJ 2: Dropping `drive` (or Narrowing to `bigquery`) Before `2.0.0`

* **Given:** A user connects via `create_engine()` with SA credentials or Cloud Run ADC and wants to stop requesting `drive` before `2.0.0`.
* **When:** The user passes `connect_args={"client_options_scopes": ("https://www.googleapis.com/auth/cloud-platform",)}` (or `bigquery` alone, after verifying external data sources do not require extra scopes such as `drive` or `devstorage.*`) and pins `sqlalchemy-bigquery >= 1.M2` and `google-cloud-bigquery >= gcb-3.M1` so a downgrade cannot re-widen scopes.
* **Then:** Each dialect-created `bigquery.Client` and its lazily created `BigQueryReadClient` instances (the optional BigQuery Storage Read API client from `google-cloud-bigquery-storage`) use credentials scoped only to the requested tuple, with no warning.

### CUJ 3: Filtering the Warning Without Permanently Pinning Scopes

* **Given:** A user has no Drive external tables and runs tests or services with warnings treated as errors (`-W error`).
* **When:** The user upgrades to `1.M2` and sees `DefaultScopesFutureWarning` pointing to their `engine.connect()` (or checkout/query) call site.
* **Then:** The user pins `sqlalchemy-bigquery >= 1.M2` and suppresses only `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` via `warnings.filterwarnings` or pytest's `pyproject.toml` `filterwarnings`, leaving unrelated `FutureWarning`s active.

### CUJ 4: Configuring Scopes in URL-Only Connectors and `.ini` Files

* **Given:** A user configures a connector, BI tool, CLI, or `alembic.ini` file that accepts a connection URL string rather than Python keyword arguments or dictionaries.
* **When:** The user appends `?client_options_scopes=...` with unencoded, comma-separated scope URIs (using three slashes, `bigquery:///?client_options_scopes=...`, when omitting project and dataset). If percent-encoding characters inside a `configparser` `.ini` file, the user doubles each `%` to `%%`.
* **Then:** `SQB-5`'s parser strips ASCII spaces around each segment, validates tokens, deduplicates preserving order, forwards the tuple to `dbapi.connect()`, and suppresses `DefaultScopesFutureWarning`.

## Technical Plan (Architecture)

### Lifecycle Integration & Ownership Boundary

This design builds directly on [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#architectural-contracts) (Contracts §1–§4) and [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781):

* **URL and `connect_args` parameter propagation (owned by `SQB-5` and `GCB-3` / `gcb-3.M1`):** `create_connect_args(url)` emits flat `cparams` (such as `client_options_scopes`, `credentials_path`, `credentials_info`, and `client_options_api_key`) with zero I/O; SQLAlchemy merges `connect_args` over URL `cparams` via shallow `.union()`; and `google.cloud.bigquery.dbapi.connect()` builds `bigquery.Client` and applies `client_options_scopes` via `google-cloud-core` (`Client.__init__` → `google.auth.default()` / `with_scopes_if_required()`).
* **Shared URL and `connect_args` scope validation (owned by `SQB-5` and `GCB-3` / `gcb-3.M1`):** Both URL `?client_options_scopes=...` (`SQB-5` `sqlalchemy_bigquery/_core/parse_url.py`) and Python `connect_args={"client_options_scopes": ...}` (upstream `dbapi.connect()`) enforce identical container/element `TypeError`, non-empty `ValueError`, [RFC 6749 §3.3](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) `scope-token` (plus `,` exclusion to prevent delimiter splitting in `google-auth`, which joins scopes with `" "` for SA/STS and `","` for metadata tokens), order-preserving deduplication, and redacted error messages. See [`engine-and-connection-lifecycle.md` Contracts §1–§2](./engine-and-connection-lifecycle.md#architectural-contracts) for exact parsing, ASCII-space trimming, and SQLAlchemy `make_url(keep_blank_values=False)` blank-value rules.
* **3-shim `BigQueryDialect.connect()` integration (co-delivered in `SQB-5`):** `SQB-5` implements the 3-shim temporary `1.x` `BigQueryDialect.connect()` override (Shim 1: `?user_supplied_client=true` `client` check; Shim 2: temporary fork-safe lazy `Credentials` cache for deprecated `_LegacyInitConfig` credentials, retained through `1.x` and deleted with `BigQueryDialect.connect()` in `SQB-6` / `2.0.0`; Shim 3: `1.x` `helpers.SCOPES` fallback), tracking `used_default_scopes` across both Shim 2 and Shim 3 and keying `DefaultScopesFutureWarning` off it so unmigrated callers hitting Shim 2 still receive the warning.

### Component Overview & Checkout Warning Flow

| Milestone | Component | Module / File | Role |
| :--- | :--- | :--- | :--- |
| `SQB-5` (`1.M2`) | `DefaultScopesFutureWarning` | `sqlalchemy_bigquery/exceptions.py` | Public `FutureWarning` subclass exported in `exceptions.__all__` (rendered automatically in [`docs/reference.rst`](../reference.rst) via `:members:`). |
| `SQB-5` (`1.M2`) | Post-connect warning & rollback | `sqlalchemy_bigquery/_core/base.py` | In `BigQueryDialect.connect()`, track `used_default_scopes` across Shim 2 and Shim 3 and emit `DefaultScopesFutureWarning` after `super().connect()` succeeds whenever `used_default_scopes` is `True`, closing the connection if emitting the warning raises. |
| `SQB-5` (`1.M2`) | End-user scope guide | `docs/connection.rst` | Document replacement semantics, `?client_options_scopes=` / `connect_args` / `.ini` usage, credential-type behavior, downgrade pins, warning suppression, and scope troubleshooting. |

The flowchart below traces `BigQueryDialect.connect()` in `1.M2` (all earlier URL parsing and `connect_args` merging follow [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#target-five-step-connection-call-flow-after-sqb-5-and-sqb-6)):

```mermaid
flowchart TD
    IN["BigQueryDialect.connect(*cargs, **cparams)"] --> SHIM1{"Shim 1: ?user_supplied_client=true with no client?"}
    SHIM1 -->|"yes"| ERR["Raise ValueError"]
    SHIM1 -->|"no"| SHIM2{"Shim 2 (removed in SQB-6 / 2.0.0): Unmodified legacy _LegacyInitConfig credentials eligible for temporary cache?"}
    SHIM2 -->|"yes"| CACHE["Track used_default_scopes = (cparams.get('client_options_scopes') is None); substitute cached Credentials"]
    SHIM2 -->|"no"| SHIM3{"Shim 3: Default 1.x scopes needed? (no client, no client_options_scopes, no client_options_api_key, credentials None or Scoped with requires_scopes)"}
    SHIM3 -->|"yes"| INJECT["Set used_default_scopes = True; copy cparams with client_options_scopes=helpers.SCOPES"]
    SHIM3 -->|"no"| CONN["super().connect(*cargs, **cparams)"]
    CACHE --> CONN
    INJECT --> CONN
    CONN --> WARN_CHECK{"used_default_scopes?"}
    WARN_CHECK -->|"no"| RET["Return DB-API connection"]
    WARN_CHECK -->|"yes"| WARN["Emit DefaultScopesFutureWarning at caller stacklevel"]
    WARN -->|"normal"| RET
    WARN -->|"raises (e.g. -W error)"| CLOSE["Close connection (suppress close Exception) and re-raise"]
```

### Public Warning Contract & `stacklevel`

* **Public class & module:** `DefaultScopesFutureWarning(FutureWarning)` is exported in `sqlalchemy_bigquery.exceptions.__all__` (matching sibling package [`pandas_gbq/exceptions.py`](../../../pandas-gbq/pandas_gbq/exceptions.py) and subclassing `FutureWarning` so it is visible by default). `SQB-5` exports `exceptions` in [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) `__all__` and configures `docs/reference.rst` with `:members:`, so `DefaultScopesFutureWarning` is importable via both module and attribute paths and renders in the API reference automatically.
* **User-facing message contract:** The warning message must name the dropped `2.0.0` scopes (`drive`, `bigquery`), the retained default (`cloud-platform`), the risk to Drive-backed external tables, the replacement channels (`connect_args={'client_options_scopes': (...)}` and `?client_options_scopes=...`), and the `warnings.filterwarnings` suppression snippet.
* **Post-connect emission and connection-leak safety:** Emitting `DefaultScopesFutureWarning` *after* `super().connect(*cargs, **cparams)` returns ensures authentication, network, credential, or configuration errors (such as `ValueError` on mutually exclusive credentials or `client` conflicts, `UniverseMismatchError`, `FileNotFoundError`, `DefaultCredentialsError`, or `EnvironmentError`) surface before the warning under `-W error`. If emitting the warning raises (for example, under `-W error`), `BigQueryDialect.connect()` closes the newly opened DB-API connection (suppressing any secondary close `Exception`) before re-raising so sessions and sockets are not leaked.
* **Triggered across both Shim 2 and Shim 3:** In `SQB-5`, `BigQueryDialect.connect()` initializes `used_default_scopes = False`, records `used_default_scopes = (cparams.get("client_options_scopes") is None)` in Shim 2 before substituting pre-scoped `cached_creds`, and sets `used_default_scopes = True` in Shim 3 when injecting `helpers.SCOPES`. Keying `DefaultScopesFutureWarning` off `used_default_scopes` guarantees that unmigrated legacy callers hitting Shim 2 still receive the warning throughout `1.x` until `BigQueryDialect.connect()` is deleted in `SQB-6` (`2.0.0`).
* **Skipped paths (no default-scope injection and no warning):**
  * Caller supplies `client` via `connect_args={"client": ...}`, a positional connect argument, or `DialectEvents.do_connect`.
  * Caller supplies explicit `client_options_scopes` via URL `?client_options_scopes=...` or `connect_args={"client_options_scopes": (...)}` (including legacy `create_engine(..., client_options={"scopes": (...)})`, which `SQB-5` unpacks into flat `cparams["client_options_scopes"]` during `create_connect_args()`).
  * Caller supplies `client_options_api_key`.
  * Caller supplies `connect_args={"credentials": ...}` that is non-scoped (not an instance of `google.auth.credentials.Scoped`, the `google-auth` mixin for scopeable credentials—for example `google.auth.credentials.AnonymousCredentials` or `google.auth.api_key.Credentials`) or already pre-scoped (`requires_scopes == False`, such as pre-scoped SA or authorized-user credentials). `SQB-5`'s Shim 3 checks `isinstance(creds, Scoped)` before reading `requires_scopes`, preventing `AttributeError` on non-scoped or invalid objects so `bigquery.Client` raises its standard error.
  * Custom `creator=`, `pool=`, or a `DialectEvents.do_connect` listener returning a connection directly bypass `BigQueryDialect.connect()`.
* **Caller-frame `stacklevel`:** Uses `SQB-5`'s Python 3.11-compatible caller-frame helper (`helpers._find_caller_stacklevel()`), which skips `sqlalchemy_bigquery`, `sqlalchemy` (excluding `sqlalchemy.testing`), and `alembic` frames. Python's `(message, category, module, lineno)` deduplication therefore targets the caller's checkout frame; callers must filter by `category=DefaultScopesFutureWarning` rather than `module="sqlalchemy_bigquery"`.

### Credential-Type Enforcement & Downstream Clients

`bigquery.Client.__init__` (via `google-cloud-core`) calls `google.auth.default(scopes=scopes)` when no credentials are provided and `google.auth.credentials.with_scopes_if_required(credentials, scopes=scopes)` when credentials are provided, applying scopes only when credentials are `Scoped` with `requires_scopes == True`.

Because `BigQueryDialect.connect()` decides whether to inject `1.x` default scopes *before* `super().connect()` runs, it sees `credentials=None` for all environment-provided ADC modes (which load inside `bigquery.Client.__init__`). Consequently, environment-provided ADC modes emit `DefaultScopesFutureWarning` whenever `client_options_scopes` is omitted—even for ADC types that ignore requested scopes—whereas pre-scoped or non-scoped credentials passed explicitly via `connect_args={"credentials": ...}` are visible pre-connect and skip both injection and the warning:

| Credential / Auth Mode | Honors explicit `client_options_scopes`? | Emits `DefaultScopesFutureWarning` when scopes omitted (`1.M2`)? | Notes |
| :--- | :--- | :--- | :--- |
| Service account (SA) JSON (`credentials_path`, `credentials_info`, `?credentials_base64=`, or ADC SA key) | **Yes** | **Yes** | Applied via `with_scopes_if_required()` / `google.auth.default(scopes=...)` (and Shim 2's temporary legacy `Credentials` cache in `1.x` until `SQB-6` / `2.0.0`). |
| Unscoped `connect_args={"credentials": creds}` (`Scoped` with `requires_scopes == True`) | **Yes** | **Yes** | Receives `helpers.SCOPES` in `1.x` and narrows to `cloud-platform` in `2.0.0`. |
| Pre-scoped or non-scoped `connect_args={"credentials": creds}` (`requires_scopes == False`, `AnonymousCredentials`, `api_key.Credentials`) | **No** (silently ignored) | **No** | `with_scopes_if_required()` leaves credentials unchanged; dialect skips default-scope injection and warning. |
| `client_options_api_key` | **No** (API key auth, no OAuth scopes) | **No** | Dialect skips default-scope injection and warning. |
| Cloud Run / App Engine / App Engine Flex metadata ADC | **Yes** | **Yes** | Metadata server accepts `?scopes=...` (joined with `,`). |
| Compute Engine (GCE) VM metadata ADC | **No** (bounded by VM access scopes) | **Yes** | Metadata server ignores requested scopes, yet `compute_engine.Credentials` records the requested list on `credentials.scopes` and `credentials.has_scopes(...)` rather than the actual token scopes. |
| Authorized-user ADC (`gcloud auth application-default login`) | **No** (silently ignored) | **Yes** | `requires_scopes` is `False`; scopes are fixed at consent time (re-consent with `--scopes=...`). Local `gcloud` ADC cannot verify SA scope narrowing. |
| Impersonated SA JSON *without* embedded `"scopes"` | **Yes** | **Yes** | `requires_scopes` is `True` (applies to `gcloud auth application-default login --impersonate-service-account=...` when no scopes are embedded). |
| Impersonated SA JSON *with* embedded `"scopes"`, `external_account_authorized_user`, `gdch_credentials` (Google Distributed Cloud Hosted) | **No** (silently ignored) | **Yes** | `requires_scopes` is `False` (or non-scoped). |
| Workload Identity Federation (WIF) / external account | **Yes** | **Yes** | Honors requested scopes; invalid scopes fail with `google.auth.exceptions.OAuthError` on direct STS token exchange (or `RefreshError` when impersonating a service account). |

* **Downstream `BigQueryReadClient`:** When `google.cloud.bigquery.dbapi.Connection` lazily creates a `BigQueryReadClient` on the first Storage-eligible multi-page result fetch, it inherits the parent `bigquery.Client`'s already-scoped credentials (forwarding only `universe_domain`—the Google Cloud service domain defaulting to `googleapis.com`—from `client_options`). A caller-supplied `connect_args={"bqstorage_client": ...}` keeps its own credentials and scopes.
* **External data sources:** `cloud-platform` covers BigQuery and other Google Cloud services (bounded by IAM). Callers using scope-honoring credentials who narrow to `bigquery` alone should verify whether queries access external data sources requiring extra scopes (such as `drive` / `drive.readonly` for Drive external tables, or `devstorage.read_only` / `devstorage.read_write` for Cloud Storage external tables).
* **Unrecognized scope URIs & self-signed JWTs:** Syntactically valid but unrecognized scope URIs fail on token exchange with `400 RefreshError: invalid_scope` (or `google.auth.exceptions.OAuthError` for direct WIF STS exchange). For `service_account.Credentials` without domain-wide delegation (`subject`), self-signed JWT access is enabled on `BigQueryReadClient` and non-default service domains (`universe_domain`), causing unrecognized scopes to fail on the RPC (`PERMISSION_DENIED` / `UNAUTHENTICATED`); because `BigQueryReadClient` is lazy, Storage-only RPC auth errors surface on the first Storage-eligible fetch rather than `engine.connect()`.

### Usage Examples (Documentation Contract)

These patterns form the public usage contract documented in `docs/connection.rst`:

```python
from sqlalchemy import create_engine, engine_from_config
from sqlalchemy.engine import URL

# 1. Keep Drive access via connect_args (works from 1.M2 through 2.0.0+)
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

# Programmatic URL.create() requires a single comma-separated string
# (passing a Python list/tuple creates repeated query keys and raises ValueError)
url = URL.create(
    "bigquery",
    host="my-project",
    query={
        "client_options_scopes": (
            "https://www.googleapis.com/auth/cloud-platform,"
            "https://www.googleapis.com/auth/drive"
        )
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

### Rely solely on `connect_args={"client": ...}` (or keep legacy `client_options={"scopes": ...}` and `?scopes=...`)

* **Pros:** Using `connect_args={"client": ...}` adds zero scope API surface; keeping `client_options={"scopes": ...}` and `?scopes=...` uses a shorter URL key.
* **Cons:** `connect_args={"client": ...}` forces callers to build their own `bigquery.Client`, bypassing URL parameters, `default_dataset`, `billing_project_id`, and the `sqlalchemy/` user-agent header, and does not work in URL-only connectors or `.ini` files. Keeping `client_options={"scopes": ...}` and `?scopes=...` contradicts `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#architectural-contracts)), which deprecates `create_engine(..., client_options=...)` for `2.0.0` removal and enforces a single `client_options_*` naming prefix across URLs, `connect_args`, and `dbapi.connect()`.
* **Reason for Rejection:** Aligning on `connect_args={"client_options_scopes": (...)}` and `?client_options_scopes=...` gives Python and URL-only callers one configuration that works from `1.M2` through `2.0.0+`.

### Leave Python `connect_args["client_options_scopes"]` validation relaxed in `dbapi.connect()`

* **Pros:** Avoids adding an RFC 6749 §3.3 regex check to upstream `google.cloud.bigquery.dbapi.connect()`.
* **Cons:** Lets `[""]`, `["a b"]`, and `["a,b"]` bypass Python `connect_args` validation in `2.0.0` (after `BigQueryDialect.connect()` is deleted), causing inconsistent delimiter splitting across SA/STS (`" ".join`) vs. Cloud Run metadata (`",".join`) and diverging from URL `?client_options_scopes=` validation.
* **Reason for Rejection:** Enforcing RFC 6749 §3.3 `scope-token` (excluding `,`) and order-preserving deduplication upstream in `dbapi.connect()` (`GCB-3` / `gcb-3.M1`; see [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#1-upstream-googlecloudbigquerydbapiconnect-and-connection-gcb-3m1)) keeps URL and `connect_args` validation identical across `1.x` and `2.0.0` and protects direct DB-API callers.

### Warn or raise `ValueError` when explicit `client_options_scopes` is paired with pre-scoped or non-scoped `connect_args={"credentials": ...}`

* **Pros:** Flags ignored scope configuration when a caller passes pre-scoped credentials alongside explicit `client_options_scopes`.
* **Cons:** Contradicts `google-cloud-core`'s `with_scopes_if_required()` no-op behavior across Google Cloud Python clients, breaks shared-URL + pre-scoped `connect_args={"credentials": shared_creds}` setups (and `AnonymousCredentials` tests), cannot catch environment-provided `gcloud` / GCE ADC (which loads inside `bigquery.Client.__init__`), and would either prevent deleting `BigQueryDialect.connect()` in `2.0.0` or diverge upstream `dbapi.connect()` from `bigquery.Client`.
* **Reason for Rejection:** Follow `google-cloud-core`'s no-op behavior, skip `1.x` default-scope injection and `DefaultScopesFutureWarning` when credentials do not require scopes, and document the behavior.

### Make scopes additive (or add `extra_scopes` / export `DEFAULT_SCOPES`)

* **Pros:** Lets callers add scopes without listing `cloud-platform` or reference a package constant.
* **Cons:** Additive semantics prevent dropping `drive` (the primary motivation), and exporting `DEFAULT_SCOPES` creates a public constant whose value would change in `2.0.0`, breaking callers.
* **Reason for Rejection:** Replacement semantics matching `ClientOptions.scopes` let callers both narrow and widen scopes explicitly with literal URIs.

### Drop `drive` in `1.x` (stop injecting `helpers.SCOPES`), defer `DefaultScopesFutureWarning` to a later `1.x` release, or narrow the `2.0.0` default to `bigquery` only

* **Pros:** Stopping `helpers.SCOPES` injection in `1.x` removes the `BigQueryDialect.connect()` shim immediately; deferring `DefaultScopesFutureWarning` to a later `1.x` release keeps plain `1.M2` URLs warning-free under `-W error`; narrowing `2.0.0` to `bigquery` drops non-BigQuery scopes further.
* **Cons:** Dropping `drive` in `1.x` breaks Drive-backed external tables at query time with `403` without warning. Deferring `DefaultScopesFutureWarning` to a later `1.x` release splits scope configuration and warning imports across two minor releases and delays the start of the `2.0.0` soak window. Narrowing `2.0.0` to `bigquery` diverges from `google.cloud.bigquery.Client.SCOPE` (`cloud-platform`) and breaks scope-honoring workloads querying Cloud Storage external tables or cross-service resources.
* **Reason for Rejection:** Retaining the `1.x` `helpers.SCOPES` fallback with `DefaultScopesFutureWarning` in `1.M2` and narrowing `2.0.0` to `bigquery.Client.SCOPE` (`cloud-platform`) emits warnings as soon as opt-in scope configuration ships and matches `google-cloud-bigquery`.

### Proactively call `credentials.refresh()` during client creation to inspect ADC scopes

* **Pros:** Could detect when authorized-user or GCE VM metadata ADC ignores requested scopes.
* **Cons:** Adds network I/O, latency, and token-endpoint quota usage during client creation, breaks offline/mocked credential tests, and still cannot verify scopes on credentials whose `scopes` attribute is unset or reflects requested rather than granted scopes (GCE metadata).
* **Reason for Rejection:** Documenting credential-type enforcement avoids unnecessary token requests and broken tests.

### Emit plain `FutureWarning` / `DeprecationWarning`, add stateful per-dialect deduplication, or expand the `stacklevel` skip list

* **Pros:** Plain `FutureWarning` avoids adding a class; `DeprecationWarning` is silent by default; per-dialect state suppresses repeat warnings across call sites; extra skip prefixes hide `pandas`/`flask_sqlalchemy`/`superset` wrapper frames.
* **Cons:** Plain `FutureWarning` cannot be filtered without silencing SQLAlchemy/pandas warnings; `DeprecationWarning` is hidden by default and delays migration; stateful dialect flags reinvent Python's `warnings` registry, break `-W always` and repeated `pytest.warns()` tests, and add thread-safety and branch-coverage overhead; maintaining an open-ended third-party library skip list requires ongoing maintenance as wrappers are added or rename internal modules.
* **Reason for Rejection:** A dedicated `DefaultScopesFutureWarning(FutureWarning)` emitted via Python's standard `warnings` module using `SQB-5`'s SQLAlchemy-aligned caller-frame helper gives targeted filtering with zero mutable dialect state.

## Non-Functional Requirements

* **Compatibility:** Support Python `>=3.11` and SQLAlchemy `>=1.4.41,<3.0.0` across `1.x` and `2.0.0`; preserve existing `1.x` 3-scope defaults when scopes are omitted on dialect-created clients.
* **Security & Redaction:** Never include the connection URL or raw scope strings/segments in warnings or exceptions. Never mutate caller `connect_args` containers.
* **Resource Safety:** Close any newly opened DB-API connection if emitting `DefaultScopesFutureWarning` raises (for example, under `-W error`), preventing socket/session leaks.
* **Quality Gates:** Maintain 100% branch coverage under [`.coveragerc`](../../.coveragerc) (`branch = True`, `fail_under = 100`), pass `nox -s docs` (`sphinx-build -W`), `nox -s docfx`, `nox -s lint`, `nox -s lint_setup_py`, and `tests/unit/test_doctests.py`.

## Risks & Limits

| Risk / Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **`google-api-core >= 2.46.2` requires `opentelemetry-api >= 1.44.0, < 2.0.0`** | Environments pinned to older `opentelemetry-api` (such as some Airflow/dbt providers) cannot resolve releases after [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781) without upgrading `opentelemetry-api`, and `pip` may silently backtrack to `sqlalchemy-bigquery <= 1.19.0` if `sqlalchemy-bigquery` is unpinned. | Extracted `#19781` ahead of `1.M2` to isolate dependency-resolution impact; document the `opentelemetry-api >= 1.44.0` requirement and `sqlalchemy-bigquery` upgrade guidance in `docs/connection.rst`, and validate lower-bound resolution in `unit-3.11`. |
| **SQLAlchemy `make_url(keep_blank_values=False)` blank-value stripping** | An unset environment variable in `?client_options_scopes=${BQ_SCOPES}` is stripped before `parse_url()` runs: in `1.M2` it falls back to the 3-scope default with `DefaultScopesFutureWarning`; in `2.0.0` (no warning) it **fails open silently** to `cloud-platform` (widening a `bigquery`-only configuration). | Document the caveat in `docs/connection.rst`; recommend validating non-empty environment variables before URL interpolation or preferring `connect_args={"client_options_scopes": (...)}` (where an empty sequence fails closed with `ValueError`). |
| **Silent `pip` downgrade re-widens URL scopes** | Environments pinned to `google-cloud-bigquery < gcb-3.M1`, `google-api-core < 2.46.2`, or `opentelemetry-api < 1.44.0` without upgrading `sqlalchemy-bigquery` to `1.M2` can silently resolve `sqlalchemy-bigquery <= 1.M1`. On `<= 1.M1`, URL `?client_options_scopes=` is silently ignored and **fails open** to 3 hardcoded scopes including `drive` (whereas `connect_args={"client_options_scopes": (...)}` fails closed with `TypeError` in `dbapi.connect()`). | Document the published `google-cloud-bigquery >= <gcb-3.M1>` minimum and `sqlalchemy-bigquery` upgrade requirement in `docs/connection.rst`, noting that `connect_args` fails closed on downgrade while URL query parameters fail open (an exact published `1.M2` pin may optionally be backfilled after `1.M2` publishes without complicating the docs build or holding Librarian release PRs). |
| **URL trust boundary & legacy `client_options=` precedence** | SQLAlchemy URLs must remain trusted configuration (untrusted URLs can also inject `?client_options_api_endpoint=` or `?credentials_path=`; see [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#risks--limits)). For trusted URLs paired with deprecated `create_engine(..., client_options=...)`, URL `?client_options_scopes=` overrides legacy `client_options` (emitting `ClientOptionConflictFutureWarning`). | State unequivocally in `docs/connection.rst` that untrusted URLs must never be passed raw to `create_engine()`; for trusted URLs where Python-side scopes should take precedence, use `connect_args={"client_options_scopes": (...)}` (which overrides URL query parameters via `.union()`). |
| **Deferred `-W error` failures, `QueuePool` attribution, and wrapper frames** | Services running `-W error` pass startup and fail on first pool checkout or recycle; `QueuePool` attributes the warning to whichever call site opens a new connection; frames inside third-party wrappers (`pandas`, `flask_sqlalchemy`, `superset`) are not skipped; custom `creator=`/`pool=`/`do_connect` returning a connection bypass `BigQueryDialect.connect()`. | Document in `docs/connection.rst` that `DefaultScopesFutureWarning` fires on connection checkout, recommend `warnings.filterwarnings` or pytest `pyproject.toml` `filterwarnings` by `category=DefaultScopesFutureWarning` (avoiding `-W`/`PYTHONWARNINGS` startup-import overhead), and close connections on rollback. |
| **Local `gcloud` ADC and GCE/pre-scoped silent no-ops** | Local developers on `gcloud auth application-default login` see `DefaultScopesFutureWarning` even though `google-auth` ignores requested scopes on authorized-user ADC—silencing the warning locally does not verify SA scope narrowing in production. Pre-scoped `connect_args={"credentials": ...}` and GCE VM metadata ADC also ignore requested scopes. | Document all credential types that ignore requested scopes in a dedicated table in `docs/connection.rst` and note that local `gcloud` ADC cannot validate narrowed SA scopes. |

## Additional Resources

* Coordinating roadmap: [`2.0-roadmap.md`](./2.0-roadmap.md) (co-delivered in `SQB-5` / `1.M2`, narrowed in `SQB-6` / `2.0.0`).
* Direct dependencies: Lifecycle contracts in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (`SQB-5`) and [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781) (`google-api-core >= 2.46.2`, closing [`#19297`](https://github.com/googleapis/google-cloud-python/issues/19297)).
* [`googleapis/google-cloud-python#19294`](https://github.com/googleapis/google-cloud-python/pull/19294) (`client_options` in `1.19.0`).
* [RFC 6749 §3.3 — Access Token Scope](https://datatracker.ietf.org/doc/html/rfc6749#section-3.3) (`scope-token` grammar).
* [SQLAlchemy Engine Configuration](https://docs.sqlalchemy.org/en/21/core/engines.html) and [Working with Engines and Connections](https://docs.sqlalchemy.org/en/21/core/connections.html).

## Future Improvements

* **`SQB-6` (`2.0.0`):** Deprecation soak criteria are governed by Gate 3 in [`2.0-roadmap.md`](./2.0-roadmap.md) (with Google-internal secondary context `b/581920240`). Deleting `BigQueryDialect.connect()` in `SQB-6` drops `helpers.SCOPES` and stops emitting `DefaultScopesFutureWarning`, narrowing the default to `bigquery.Client.SCOPE` (`cloud-platform` only). `DefaultScopesFutureWarning` (alongside retired Lifecycle `1.x` warning subclasses) will remain in `sqlalchemy_bigquery.exceptions` as a documented inert class through `2.x` (removed in `3.0.0`) so cross-version `warnings.filterwarnings` imports continue to work.

---

## Detailed Implementation Plan

### Target Files to Create/Modify

#### OAuth Scopes Scope Co-Delivered in the `SQB-5` (`1.M2`) PR — `DefaultScopesFutureWarning` & OAuth Scopes Documentation

*(Delivered in the same `SQB-5` PR as [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Items 5–12 so `1.M2` ships opt-in scope configuration and all `1.x` warnings together without a manual Librarian release-PR hold; see [`2.0-roadmap.md`](./2.0-roadmap.md).)*

##### 1. `sqlalchemy_bigquery/exceptions.py` (Modify)

* **Type / Scope:** Public Python warning module (created by `SQB-5`).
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

##### 2. `sqlalchemy_bigquery/_core/base.py` (Modify)

* **Type / Scope:** Temporary `1.x` default-scope warning and connection-close rollback in `BigQueryDialect.connect()`.
* **Proposed Changes:**
  * Add `DefaultScopesFutureWarning` to the existing `from ..exceptions import (...)` import (`contextlib` is already imported by `SQB-3`, and `warnings`, `helpers`, and `google.auth.credentials.Scoped` are already imported by `SQB-5`).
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
        "'?client_options_scopes=...'. To suppress this warning: import warnings; "
        "from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning; "
        "warnings.filterwarnings('ignore', category=DefaultScopesFutureWarning)"
    )
    ```
  * In `BigQueryDialect.connect(*cargs, **cparams)` (building on `SQB-5`'s 3-shim override, where Shim 1 checks `?user_supplied_client=true`, Shim 2 caches legacy `_LegacyInitConfig` credentials, and Shim 3 injects `client_options_scopes=helpers.SCOPES` under `Scoped` / `requires_scopes`):
    * Initialize `used_default_scopes = False`, record `used_default_scopes = (cparams.get("client_options_scopes") is None)` in Shim 2 before substituting `cached_creds`, and set `used_default_scopes = True` in Shim 3 when injecting `helpers.SCOPES`.
    * After `conn = super().connect(*cargs, **cparams)` succeeds, if `used_default_scopes` is `True`, wrap `warnings.warn(_DEFAULT_SCOPES_WARNING_MESSAGE, DefaultScopesFutureWarning, stacklevel=helpers._find_caller_stacklevel())` in `try ... except BaseException:`. On exception, call `conn.close()` under `contextlib.suppress(Exception)` and re-raise.

##### 3. `docs/connection.rst` (Modify)

* **Type / Scope:** Single canonical connection user guide (created by `SQB-5`, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)).
* **Proposed Changes:**
  * Follow the **Symbolic-to-Concrete Version Substitution Protocol** in [`2.0-roadmap.md`](./2.0-roadmap.md) — substitute the published PyPI version of `GCB-3` for `<gcb-3.M1>` in `docs/connection.rst` (never commit symbolic labels into `.rst` guides, and do not predict an unreleased `<1.M2>` version or hold Librarian's release PR).
  * Add an **OAuth Scopes** section spelling out service account (SA), Compute Engine (GCE), and Application Default Credentials (ADC) on first use, focused on scope-specific guidance (cross-referencing `SQB-5`'s general URL-trust, `make_url()` blank-value, and `client=` mutual-exclusion sections) and covering:
    * Replacement semantics and examples from [Usage Examples (Documentation Contract)](#usage-examples-documentation-contract) (`connect_args={"client_options_scopes": (...)}`, `?client_options_scopes=...` including triple-slash `bigquery:///?client_options_scopes=...`, `URL.create(...)`, `engine_from_config()`, and `alembic.ini` with the `%%` `configparser` note).
    * The `2.0.0` narrowing notice, warning suppression snippets via `warnings.filterwarnings("ignore", category=DefaultScopesFutureWarning)` and pytest `[tool.pytest.ini_options]` `filterwarnings = ["ignore::sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning"]`, and a note that `module="sqlalchemy_bigquery"` does not suppress the warning because it targets the caller's frame.
    * The credential-type enforcement table (including `drive.readonly`, unscoped vs. pre-scoped `connect_args={"credentials": ...}`, `client_options_api_key`, impersonated SA JSON, GCE `credentials.scopes`/`has_scopes()` behavior, and the caveat that local `gcloud` authorized-user ADC cannot verify SA scope narrowing).
    * Scope validation and empty-value caveats: RFC 6749 §3.3 `scope-token` (excluding `,`) enforced on both URL and `connect_args`, the `2.0.0` silent fail-open risk when an unset environment variable leaves `?client_options_scopes=${BQ_SCOPES}` blank, and a recommendation to use `connect_args={"client_options_scopes": (...)}` to guard against empty environment-variable expansion and to take precedence over trusted URLs.
    * Minimum-version guidance (`google-cloud-bigquery >= <gcb-3.M1>` and upgrading `sqlalchemy-bigquery` to the release introducing flat `client_options_scopes`, noting that URL `?client_options_scopes=` fails open on older releases whereas `connect_args` fails closed, and noting `opentelemetry-api >= 1.44.0` from `google-api-core >= 2.46.2`) and external-table scope pitfalls (`bigquery` alone vs. `drive` / `devstorage.*` on scope-honoring credentials).
    * Deferred `-W error` and `QueuePool` call-site attribution notes.
    * Scope troubleshooting bullets (`403` on Drive external tables, `403 insufficient authentication scopes`, `400 invalid_scope` / `OAuthError` / self-signed JWT RPC errors, and silent no-ops on fixed-scope ADC).

  Use `.. code-block:: python` (and `ini`/`toml` for non-Python snippets) with zero `>>>` prompts or `.. doctest::` directives (matching `SQB-4`, [`documentation-and-doctests.md`](./documentation-and-doctests.md)).

##### 4. [`tests/unit/conftest.py`](../../tests/unit/conftest.py) (Modify) and (if `SQB-4` has already merged) `tests/unit/test_doctests.py` (Modify)

* **Type / Scope:** Shared unit-test fixture (`faux_conn`, updated in `SQB-5`) and `README.rst` quickstart test compatibility.
* **Proposed Changes:**
  * Update `faux_conn`'s bootstrap `sqlalchemy.create_engine("bigquery://myproject/mydataset")` call to pass `connect_args={"client_options_scopes": ("https://www.googleapis.com/auth/cloud-platform",)}` so unrelated `faux_conn` tests do not emit unfiltered `DefaultScopesFutureWarning` during fixture setup and `@pytest.mark.filterwarnings("error")` works cleanly on tests using `faux_conn`.
  * If `SQB-4` ([`documentation-and-doctests.md`](./documentation-and-doctests.md)) has already merged ahead of `SQB-5`, filter `DefaultScopesFutureWarning` inside `tests/unit/test_doctests.py::test_readme_quickstart` so executing the PyPI quickstart snippet does not fail `-W error` suites during `1.x`.

##### 5. `tests/unit/test_exceptions.py` (Modify)

* **Type / Scope:** Public warning unit tests (created by `SQB-5`).
* **Proposed Changes:** Extend `SQB-5`'s parametrized warning-class checks with `DefaultScopesFutureWarning` to verify that `"DefaultScopesFutureWarning"` is in `sqlalchemy_bigquery.exceptions.__all__`, that `issubclass(DefaultScopesFutureWarning, FutureWarning)` is `True`, and that `from sqlalchemy_bigquery.exceptions import DefaultScopesFutureWarning` and `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` resolve to the same class object.

##### 6. [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (Modify)

* **Type / Scope:** Checkout warning, `stacklevel`, filtering, and rollback unit tests (reusing `faux_conn` from `tests/unit/conftest.py`, maintaining 100% branch coverage).
* **Proposed Changes:**
  * **Extend `SQB-5`'s Shim 2 and Shim 3 tests:** Add `DefaultScopesFutureWarning` emitted / not-emitted assertions across **both** Shim 2 (temporary legacy `_LegacyInitConfig` `Credentials` cache: emits when scopes are omitted, suppressed when explicit `client_options={"scopes": (...)}` or `?client_options_scopes=` is set) and Shim 3 (`helpers.SCOPES` fallback: omitted scopes, explicit `?client_options_scopes=` / `connect_args={"client_options_scopes": (...)}`, caller-supplied `client` via `connect_args` or positional `cargs[0]` / `cargs=(None,)` invoked via `engine.dialect.connect(...)` or a `DialectEvents.do_connect` listener rather than bare `BigQueryDialect().connect(...)` where `loaded_dbapi` is `None` on SQLAlchemy 2.0, `client_options_api_key`, and pre-scoped / non-scoped / unscoped `Scoped` `connect_args={"credentials": ...}`).
  * **Caller-frame `stacklevel` & filtering:** Verify `DefaultScopesFutureWarning` targets the test `engine.connect()` (or pool `.connect()`) line for `create_engine()`, `engine_from_config()`, and `create_pool_from_url()` (skipped on SQLAlchemy `<2.0.10` via `@pytest.mark.skipif(not hasattr(sqlalchemy, "create_pool_from_url"), reason="create_pool_from_url requires SQLAlchemy >= 2.0.10")`). Verify suppression via `warnings.filterwarnings("ignore", category=DefaultScopesFutureWarning)` inside `with warnings.catch_warnings(): warnings.simplefilter("error")`.
  * **Post-connect ordering & `-W error` rollback:** Inside `with warnings.catch_warnings(): warnings.simplefilter("error")`:
    * Monkeypatch `google.cloud.bigquery.dbapi.connect` (or the patched `fauxdbi.Connection` factory) to raise an error and confirm it propagates without emitting `DefaultScopesFutureWarning`.
    * Confirm that when `super().connect()` succeeds and `DefaultScopesFutureWarning` is raised (across both Shim 2 and Shim 3), `conn.close()` is called before re-raising.
    * Monkeypatch `fauxdbi.Connection.close` to raise an `Exception` during rollback and confirm the secondary close error is suppressed while `DefaultScopesFutureWarning` still propagates.

### Explicitly Untouched Files

* [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) — `SQB-5` already exports `exceptions` in `__all__`.
* `sqlalchemy_bigquery/_core/parse_url.py` — `SQB-5` already parses and validates `?client_options_scopes=...`.
* `sqlalchemy_bigquery/_core/helpers.py` — [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781) removed `_normalize_client_options()`, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) owns `_find_caller_stacklevel()`, and `SQB-5` does not emit `DefaultScopesFutureWarning` inside `create_bigquery_client()` (deleted in `SQB-6` / `2.0.0`).
* [`docs/reference.rst`](../reference.rst) — `SQB-5` already configures `.. automodule:: sqlalchemy_bigquery.exceptions` with explicit `:members:`, rendering `DefaultScopesFutureWarning` automatically via `__all__`. Do not add a separate `.. autoexception:: DefaultScopesFutureWarning`, which fails `sphinx-build -W` with a duplicate object description error.
* [`README.rst`](../../README.rst) & [`docs/README.rst`](../README.rst) — `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`documentation-and-doctests.md`](./documentation-and-doctests.md)) trims legacy connection/bqstorage sections from `README.rst` and establishes `docs/connection.rst` as the single canonical connection guide; detailed OAuth scope documentation belongs in `docs/connection.rst`.
* [`docs/index.rst`](../index.rst) — includes `reference` today, plus `connection` and `bqstorage` in `SQB-5`.
* [`MANIFEST.in`](../../MANIFEST.in), [`.coveragerc`](../../.coveragerc), and `synthtool`-generated files — `setuptools.find_namespace_packages()` already includes `sqlalchemy_bigquery/exceptions.py`, coverage thresholds (`branch = True`, `fail_under = 100`) are already enforced, and no `synthtool` template changes are required.
* [`noxfile.py`](../../noxfile.py) — already defines `unit`, `cover`, `lint`, `lint_setup_py`, `docs`, `docfx`, `prerelease_deps`, `system`, and `compliance`.
* [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py), [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py), [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py), [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py), and [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py) — [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) owns `fauxdbi.py`, URL scope parsing tests, `_find_caller_stacklevel()` tests (in `tests/unit/test_exceptions.py`), `_decode_credentials_base64()` tests (in `tests/unit/test_helpers.py`), and flat `cparams` tests; `DefaultScopesFutureWarning` is not emitted inside `create_bigquery_client()`.
* Sibling packages `google-cloud-bigquery` and `google-api-core` — `google-api-core >= 2.46.2` is already published (adopted in [`googleapis/google-cloud-python#19781`](https://github.com/googleapis/google-cloud-python/pull/19781)); upstream `dbapi.connect()` RFC 6749 §3.3 `client_options_scopes` validation ships in `google-cloud-bigquery` `GCB-3` / `gcb-3.M1` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#1-upstream-googlecloudbigquerydbapiconnect-and-connection-gcb-3m1)).

### Verification Plan

As part of `SQB-5`, run these commands from `packages/sqlalchemy-bigquery/` using `nox`:

* **Unit Tests, Doctests & 100% Branch Coverage (`.coveragerc` `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
  `unit-3.11` validates lower-bound dependency resolution in `testing/constraints-3.11.txt` (including `sqlalchemy==1.4.41`, `#19781`'s `google-api-core==2.46.2` pins, and `SQB-5`'s `google-cloud-bigquery==<gcb-3.M1>` pin). `unit-3.15` (`DEFAULT_PYTHON_VERSION`) tests the latest stable SQLAlchemy `2.x` release (`upb` selects the default protobuf backend; run `3.12`–`3.14` in CI). `unit` also runs `tests/unit/test_doctests.py` when present (once off-critical-path `SQB-4` merges). `cover` aggregates results and enforces `.coveragerc`.
* **Static Analysis, Formatting, Packaging, & Concrete-Version Guard:**
  ```bash
  nox -s lint lint_setup_py
  ! grep -rnE '\b(gcb-)?[0-9]+\.M[0-9]+\b' setup.py testing/ sqlalchemy_bigquery/ tests/ README.rst docs/*.rst
  ```
  `lint` runs `ruff check --select I`, `ruff format --check`, `flake8`, and `scripts/check_compiler_safety.py`; `lint_setup_py` runs `python setup.py check --restructuredtext --strict`.
* **Documentation & DocFX (interleaved because `noxfile.py` deletes `docs/_build` between sessions and `DocFXHTMLBuilder` skips HTML rendering):**
  ```bash
  nox -s docs
  find docs/_build/html -iname '*design*'
  grep -n "DefaultScopesFutureWarning" docs/_build/html/reference.html
  nox -s docfx
  find docs/_build/html -iname '*design*'
  grep -n "sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning" docs/_build/html/docfx_yaml/toc.yml
  ```
  `docs` runs `sphinx-build -W` (warnings as errors) and `docfx` builds the Google Cloud reference YAML (both exclude `"designs"` via `docs/conf.py`). Verify that both `find` commands return no matches, that `DefaultScopesFutureWarning` appears in `docs/_build/html/reference.html`, and that `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` appears in `docs/_build/html/docfx_yaml/toc.yml`.
* **Prerelease Dependencies:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  ```
* **System & Compliance Tests (CI with Google Cloud credentials):** Confirm `nox -s "system-3.12(test_type='system')"` and `nox -s compliance` pass.
