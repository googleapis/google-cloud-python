# User-Agent Telemetry for `sqlalchemy-bigquery`

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors adding package-version attribution to BigQuery API user-agent headers.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`documentation-and-doctests.md`](./documentation-and-doctests.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)

---

## Overview

`google_client_info()` in [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) constructs the `google.api_core.client_info.ClientInfo` attached to dialect-created BigQuery clients. Today it records only the installed `sqlalchemy` version (`sqlalchemy/<sqlalchemy.__version__>`), omitting `sqlalchemy-bigquery`'s own version.

This standalone `1.19.x` design appends `sqlalchemy-bigquery/<__version__>` to the default user-agent string when `user_agent is None`, while preserving explicit `user_agent="..."` values unmodified. It introduces no breaking changes or dependency changes and is order-independent with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) (`_core/` relocation) and [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).

---

## The Problem

* **Invisible `sqlalchemy-bigquery` version in BigQuery telemetry:** `google_client_info()` sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__`. Maintainers cannot observe active `sqlalchemy-bigquery` version distributions or track `1.x` → `2.0.0` migration progress in BigQuery API metrics.
* **Weak explicit-pass-through test assertion:** `test_google_client_info` in [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) currently checks `client_info.to_user_agent().startswith(expected_user_agent)`, which would still pass for an explicit `"my-user-agent"` even if `sqlalchemy-bigquery/<__version__>` were accidentally appended.

---

## Goals

* Include `sqlalchemy-bigquery/<__version__>` after `sqlalchemy/<sqlalchemy.__version__>` in the default `ClientInfo.user_agent` built by `google_client_info()` when `user_agent is None`.
* Leave explicit `user_agent="..."` arguments unmodified.
* Verify exact `ClientInfo.user_agent` output for both default and explicit callers in `tests/unit/test_helpers.py` at 100% branch coverage across SQLAlchemy `1.4.41` and `2.x`.

---

## Non-Goals

* Modifying caller-supplied BigQuery clients passed via `connect_args={"client": ...}` (the dialect does not own or mutate caller-supplied clients).
* Propagating `sqlalchemy-bigquery` `client_info` to auto-created `BigQueryReadClient` instances inside upstream `google-cloud-bigquery` (tracked separately under Future Improvements in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)).
* Changing public exports, package layout, or `docs/` content — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) and [`documentation-and-doctests.md`](./documentation-and-doctests.md).

---

## Critical User Journeys (CUJs)

### CUJ 1: Observing `sqlalchemy-bigquery` Adoption Ahead of `2.0.0`

* **Given:** Users connect through `sqlalchemy.create_engine("bigquery://...")` without supplying a custom `bigquery.Client` or explicit `user_agent`.
* **When:** BigQuery API requests execute using the dialect-created client.
* **Then:** The `x-goog-api-client` / `User-Agent` header includes both `sqlalchemy/<sqlalchemy.__version__>` and `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>`, allowing maintainers to measure `1.19.x`, `1.20.x`, `1.21.x`, and `2.0.0` adoption while preserving existing `sqlalchemy/` prefix queries.

### CUJ 2: Preserving Explicit Caller `user_agent` Values

* **Given:** An internal caller or downstream helper invokes `google_client_info(user_agent="my-user-agent")`.
* **When:** `ClientInfo` is constructed.
* **Then:** `client_info.user_agent` equals `"my-user-agent"` verbatim without appending `sqlalchemy-bigquery/<__version__>`.

---

## Technical Plan (Architecture)

In [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (or `sqlalchemy_bigquery/_core/helpers.py` if [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges first):

* Import `__version__` via the unconditional absolute import `from sqlalchemy_bigquery.version import __version__`. Because [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py) is a zero-import leaf module that remains at the package root even after `_core/` relocation, this import works identically regardless of merge order with `_core/` relocation.
* Update `USER_AGENT_TEMPLATE` to include both tokens (`"sqlalchemy/{} sqlalchemy-bigquery/{}"`) and format `(sqlalchemy.__version__, __version__)` when `user_agent is None`.
* Preserve explicit `user_agent="..."` arguments unchanged when `user_agent is not None`.

---

## Alternatives Considered

### Alternative 1: Use `ClientInfo(client_library_version=...)` or Prefix `sqlalchemy-bigquery/` Ahead of `sqlalchemy/`

* **Pros:** Placing `sqlalchemy-bigquery/` first or setting `client_library_version` highlights the dialect token.
* **Cons:** `google-cloud-bigquery` already sets `client_library_version` internally on its default `ClientInfo` (overwriting or colliding with GAPIC library version tracking), and prefixing `sqlalchemy-bigquery/` ahead of `sqlalchemy/` breaks existing telemetry prefix queries and tests asserting a leading `sqlalchemy/` token.
* **Reason for Rejection:** Appending `sqlalchemy-bigquery/<__version__>` after `sqlalchemy/<sqlalchemy.__version__>` in `ClientInfo(user_agent=...)` preserves backward compatibility with existing `sqlalchemy/` dashboards while adding dialect version attribution.

### Alternative 2: Append `sqlalchemy-bigquery/<__version__>` Even When Explicit `user_agent` Is Passed

* **Pros:** Attributes internal callers that supply a custom `user_agent` string.
* **Cons:** Breaks the explicit override contract tested by `test_google_client_info` and surprises callers expecting exact pass-through of their custom `user_agent`.
* **Reason for Rejection:** Explicit `user_agent` arguments exist to override the default token; keeping pass-through semantics preserves backward compatibility.

### Alternative 3: Keep Private `USER_AGENT_TEMPLATE = "sqlalchemy/{}"` Single-Slot and Wrap It in an Outer f-String

* **Pros:** Preserves single-argument `.format(...)` calls if any external code imported `_helpers.USER_AGENT_TEMPLATE`.
* **Cons:** `_helpers.py` is a private leading-underscore module (classified as Tier 3 Private Internals with no shims in [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)), and `USER_AGENT_TEMPLATE` is unreferenced anywhere else in `sqlalchemy_bigquery/` or `tests/`.
* **Reason for Rejection:** Updating `USER_AGENT_TEMPLATE` directly avoids unnecessary indirection.

---

## Non-Functional Requirements

* **Backward Compatibility and Rollback:** No dependency changes, no public signature changes, and no runtime behavior change beyond appending `sqlalchemy-bigquery/<__version__>` to the default `ClientInfo.user_agent` string. Rollback is a standard `git revert`.
* **Quality and Coverage Gates:** Maintain 100% branch coverage (`nox -s cover`), passing unit tests on SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and clean `nox -s lint`.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Telemetry blind spots (caller-supplied clients, Storage Read API, explicit `user_agent`)** | Requests sent via `connect_args={"client": my_client}`, auto-created `BigQueryReadClient` instances (BigQuery Storage Read API), or explicit `user_agent="..."` do not emit `sqlalchemy-bigquery/<__version__>`, so BigQuery telemetry under-counts total dialect usage. | Document these blind spots when evaluating `2.0.0` migration metrics; Storage Read API `client_info` attribution is tracked as an upstream follow-up in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#future-improvements). |
| **Downstream exact-match tests on `user_agent`** | External test suites asserting `client_info.user_agent == "sqlalchemy/<ver>"` (exact equality rather than prefix match) will observe the appended `sqlalchemy-bigquery/<__version__>` token. | Keep `sqlalchemy/<sqlalchemy.__version__>` as the leading token so prefix checks remain compatible, and note the added token in the PR release notes. |
| **Path shift if `_core/` relocation merges first** | [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) moves to `sqlalchemy_bigquery/_core/helpers.py`. | Use unconditional `from sqlalchemy_bigquery.version import __version__`, which works identically before and after relocation; only the edited file path shifts. |

---

## Additional Resources

* **Implementation and tests:** [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py), [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py), [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py).
* **Companion designs:** [`documentation-and-doctests.md`](./documentation-and-doctests.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md).

---

## Future Improvements

* **Propagate `sqlalchemy-bigquery` user-agent to auto-created `BigQueryReadClient` instances:** Tracked in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#future-improvements) for upstream `google-cloud-bigquery` `dbapi/connection.py`.

---

## Detailed Implementation Plan

### Target Files

*(If the `_core/` relocation from [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges first, apply Item 1's edits to `sqlalchemy_bigquery/_core/helpers.py` and adjust imports in `tests/unit/test_helpers.py` accordingly.)*

#### 1. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** BigQuery `ClientInfo` user-agent construction.
* **Proposed Changes:**
  * Add `from sqlalchemy_bigquery.version import __version__`.
  * Update `USER_AGENT_TEMPLATE = "sqlalchemy/{} sqlalchemy-bigquery/{}"`.
  * In `google_client_info()`, when `user_agent is None`, set:
    ```python
    user_agent = USER_AGENT_TEMPLATE.format(sqlalchemy.__version__, __version__)
    ```
  * Leave explicit `user_agent` arguments unmodified when `user_agent is not None`.

#### 2. [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Unit tests for `google_client_info()`.
* **Proposed Changes:**
  * Import `sqlalchemy_bigquery` (or `from sqlalchemy_bigquery import __version__`).
  * Update the existing parametrized `test_google_client_info` test (`test_helpers.py:250-260`):
    * For `user_agent=None`, expect `f"sqlalchemy/{_helpers.sqlalchemy.__version__} sqlalchemy-bigquery/{sqlalchemy_bigquery.__version__}"`.
    * For `user_agent="my-user-agent"`, expect `"my-user-agent"`.
    * Assert exact `client_info.user_agent == expected_user_agent` (preventing accidental suffix leakage onto explicit `user_agent` values) alongside `client_info.to_user_agent().startswith(f"{expected_user_agent} ")`.

#### 3. [`docs/designs/user-agent-telemetry.md`](./user-agent-telemetry.md) and [`docs/designs/README.md`](./README.md) (Modify on merge)

* **Type / Scope:** Contributor design status synchronization.
* **Proposed Changes:** Update `Status: Draft` to `Status: Implemented` in this document and its row in [`docs/designs/README.md`](./README.md).

### Untouched Files

* [`noxfile.py`](../../noxfile.py), [`setup.py`](../../setup.py), [`.coveragerc`](../../.coveragerc), and [`MANIFEST.in`](../../MANIFEST.in) — no build, packaging, or coverage configuration changes required.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream client or core changes required.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/`:

* **Unit Tests and 100% Branch Coverage:**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting:**
  ```bash
  nox -s lint
  ```
