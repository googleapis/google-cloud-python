# User-Agent Telemetry for `sqlalchemy-bigquery`

* **Author:** Tim Sweña
* **Status:** In Review ([`googleapis/google-cloud-python#19802`](https://github.com/googleapis/google-cloud-python/pull/19802))
* **Date:** 2026-12-30
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors adding package-version attribution to BigQuery API user-agent headers.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Scope:** Standalone `1.x` PR ([`googleapis/google-cloud-python#19802`](https://github.com/googleapis/google-cloud-python/pull/19802)) outside the [`2.0-roadmap.md`](./2.0-roadmap.md) milestone sequence.
* **Direct Dependencies:** None (targets `sqlalchemy_bigquery/_helpers.py` directly on `HEAD`).

---

## Overview

`google_client_info()` in [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) constructs the [`google.api_core.client_info.ClientInfo`](../../../google-api-core/google/api_core/client_info.py) attached to dialect-created BigQuery clients. It records only the installed `sqlalchemy` version (`sqlalchemy/<sqlalchemy.__version__>`), omitting `sqlalchemy_bigquery.__version__`.

This standalone `1.x` PR ([`googleapis/google-cloud-python#19802`](https://github.com/googleapis/google-cloud-python/pull/19802), outside the [`2.0-roadmap.md`](./2.0-roadmap.md) milestone sequence) appends `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>` to the default `ClientInfo.user_agent` string when `user_agent is None`, while leaving explicit `user_agent="..."` values unmodified. It introduces no dependency changes, no public signature changes, and no other runtime behavior changes. It targets `HEAD` directly with no dependency on `_core/` relocation ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md); see Gate 1 in [`2.0-roadmap.md`](./2.0-roadmap.md) for `_helpers.py` merge coordination with `SQB-1`) and requires no changes in `SQB-5` or `SQB-6` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), which retains `google_client_info()` in `cparams["client_info"]` through `2.0.0`).

---

## The Problem

* **Omitted `sqlalchemy-bigquery` version in BigQuery telemetry:** `google_client_info()` sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__`. Maintainers cannot observe active `sqlalchemy-bigquery` version distributions or track `1.x` → `2.0.0` migration progress in BigQuery API metrics.

---

## Goals

* Include `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>` after `sqlalchemy/<sqlalchemy.__version__>` in the default `ClientInfo.user_agent` built by `google_client_info()` when `user_agent is None`.
* Leave explicit `user_agent="..."` arguments unmodified.

---

## Non-Goals

* Modifying caller-supplied BigQuery clients passed via `connect_args={"client": ...}` (the dialect does not own or mutate them).
* Propagating `sqlalchemy-bigquery` `client_info` to auto-created `BigQueryReadClient` (BigQuery Storage Read API) instances inside upstream `google-cloud-bigquery` (tracked under Future Improvements in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#future-improvements)).
* Changing public exports, package layout, or end-user Sphinx `docs/` content — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) and [`documentation-and-doctests.md`](./documentation-and-doctests.md).

---

## Critical User Journeys (CUJs)

### CUJ 1: Observing `sqlalchemy-bigquery` Adoption Ahead of `2.0.0`

* **Given:** Users connect through `sqlalchemy.create_engine("bigquery://...")` without supplying a custom `bigquery.Client` (`create_engine()` has no `user_agent` parameter).
* **When:** BigQuery API requests execute using the dialect-created client.
* **Then:** Both the `x-goog-api-client` and `User-Agent` HTTP headers include `sqlalchemy/<sqlalchemy.__version__> sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>`, allowing maintainers to measure `1.x` → `2.0.0` adoption while preserving existing `sqlalchemy/` prefix queries.

### CUJ 2: Preserving Explicit Caller `user_agent` Values

* **Given:** An internal caller or downstream helper invokes private `google_client_info(user_agent="my-user-agent")` (or `create_bigquery_client(..., user_agent="my-user-agent")`).
* **When:** `ClientInfo` is constructed.
* **Then:** `client_info.user_agent` equals `"my-user-agent"` without appending `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>`.

---

## Technical Plan (Architecture)

### Data Flow and Wire Headers

`create_engine("bigquery://...")` → `BigQueryDialect.create_connect_args()` → `helpers.create_bigquery_client()` (or, after `SQB-5`, `cparams["client_info"]` directly) → `google_client_info(user_agent=None)` → `bigquery.Client(client_info=...)` → HTTP `x-goog-api-client` and `User-Agent` headers.

`google_client_info()` constructs a [`google.api_core.client_info.ClientInfo`](../../../google-api-core/google/api_core/client_info.py). When `ClientInfo.user_agent` is set, `ClientInfo.to_user_agent()` prepends `{user_agent} ` before space-delimited runtime metadata tokens (`gl-python/... gax/... gapic/... gccl/...`), and `google-cloud-core` sends that rendered string in both the `x-goog-api-client` and `User-Agent` headers:

* **Before:** `sqlalchemy/2.0.x gl-python/3.12.x gax/2.x gapic/3.x gccl/3.x`
* **After:** `sqlalchemy/2.0.x sqlalchemy-bigquery/1.19.0 gl-python/3.12.x gax/2.x gapic/3.x gccl/3.x`

### Design Decisions

In [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py):

* **Default token format and naming:** When `user_agent is None`, emit `sqlalchemy/<sqlalchemy.__version__> sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>`. Space-separated tokens follow sibling BigQuery library precedent ([`bigquery_magics/core.py`](../../../bigquery-magics/bigquery_magics/core.py) emitting `ipython-<ver> bigquery-magics/<ver>` and [`google/cloud/bigquery/client.py`](../../../google-cloud-bigquery/google/cloud/bigquery/client.py) emitting `legacy-gcb/<ver> pandas-gbq/<ver>`), using the PyPI distribution name `sqlalchemy-bigquery/` alongside `sqlalchemy/`.
* **Explicit pass-through:** Pass non-`None` `user_agent` values through unchanged.
* **Version sourcing:** Read `__version__` via the absolute import `from sqlalchemy_bigquery.version import __version__` from the root zero-import leaf module [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py). Reading directly from `sqlalchemy_bigquery.version` avoids a circular `ImportError` (because [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) imports `.base` → `._helpers` before `.version`) and requires no import change if `SQB-1` later relocates `_helpers.py` under `_core/`.

---

## Alternatives Considered

### Alternative 1: Use `ClientInfo(client_library_version=...)` or Prepend `sqlalchemy-bigquery/` Before `sqlalchemy/`

* **Pros:** Placing `sqlalchemy-bigquery/` first puts the dialect token at the front of `User-Agent`, and `client_library_version` is a dedicated version field on `ClientInfo`.
* **Cons:** [`google.cloud.bigquery._http.Connection.__init__`](../../../google-cloud-bigquery/google/cloud/bigquery/_http.py) unconditionally overwrites both `client_library_version` and `gapic_version` (Generated API Client) with `google-cloud-bigquery.__version__` on every supplied `ClientInfo`, so any dialect value set in `client_library_version` is clobbered before requests reach the wire. Prepending `sqlalchemy-bigquery/` before `sqlalchemy/` breaks existing telemetry prefix queries and tests asserting a leading `sqlalchemy/` token.
* **Reason for Rejection:** Appending `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>` to `sqlalchemy/<sqlalchemy.__version__>` in `ClientInfo(user_agent=...)` survives `Connection.__init__` and preserves backward compatibility with existing `sqlalchemy/` prefix queries.

### Alternative 2: Append `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>` Even When Explicit `user_agent` Is Passed

* **Pros:** Attributes internal callers that supply a custom `user_agent` string.
* **Cons:** Breaks the explicit override contract tested by `test_google_client_info` in [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) and `test_create_bigquery_client_with_user_agent` in [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py), and breaks callers relying on exact pass-through of their custom `user_agent`.
* **Reason for Rejection:** Explicit `user_agent` arguments exist to override the default token; keeping pass-through semantics preserves backward compatibility.

---

## Non-Functional Requirements

* **Backward Compatibility and Rollback:** No dependency changes, no public signature changes, and no runtime behavior change beyond appending `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>` to the default `ClientInfo.user_agent` string. Rollback is a standard `git revert`.
* **Quality and Coverage Gates:** Maintain 100% branch coverage (`nox -s cover`), passing unit tests on SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.15`), and `nox -s lint` with no errors.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Unattributed telemetry paths (caller-supplied clients, Storage Read API)** | Requests sent via caller-supplied clients (`connect_args={"client": my_client}`, custom `creator=`, or `pool=`) or auto-created `BigQueryReadClient` instances (BigQuery Storage Read API) do not emit `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>`, so BigQuery telemetry under-counts total dialect usage. | Account for these unattributed paths when evaluating `2.0.0` migration metrics; Storage Read API `client_info` attribution is tracked as an upstream follow-up in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#future-improvements). |
| **BigQuery telemetry dashboard parsing of multi-token `user_agent`** | If BigQuery's internal telemetry pipeline extracts only the first token or existing `sqlalchemy/` dashboards group by the full substring before `gl-python/`, `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>` may go unparsed or split existing `sqlalchemy/` groupings. | Follow sibling BigQuery multi-token precedent (`bigquery-magics/`, `pandas-gbq/`), keep `sqlalchemy/<sqlalchemy.__version__>` first, and verify both `sqlalchemy/` continuity and `sqlalchemy-bigquery/` version extraction in BigQuery metrics after the release containing [`#19802`](https://github.com/googleapis/google-cloud-python/pull/19802). |
| **Downstream exact-match tests on `user_agent`** | External test suites asserting `client_info.user_agent == "sqlalchemy/<sqlalchemy.__version__>"` will observe the appended `sqlalchemy-bigquery/<sqlalchemy_bigquery.__version__>` token. | Keep `sqlalchemy/<sqlalchemy.__version__>` as the leading token so prefix checks remain compatible, and note the added token in the PR release notes. |

---

## Additional Resources

* **Implementation PR:** [`googleapis/google-cloud-python#19802`](https://github.com/googleapis/google-cloud-python/pull/19802) (standalone `1.x` PR outside [`2.0-roadmap.md`](./2.0-roadmap.md)).
* **Implementation and tests:** [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py), [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py), [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py), [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py).
* **Upstream references:** [`google.api_core.client_info.ClientInfo`](../../../google-api-core/google/api_core/client_info.py), [`google.cloud.bigquery._http.Connection`](../../../google-cloud-bigquery/google/cloud/bigquery/_http.py).

---

## Future Improvements

* **Propagate `sqlalchemy-bigquery` `client_info` to auto-created `BigQueryReadClient` instances:** Tracked in [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md#future-improvements) for upstream `google-cloud-bigquery` `dbapi/connection.py`.

---

## Detailed Implementation Plan

Both items below ship together in standalone PR [`googleapis/google-cloud-python#19802`](https://github.com/googleapis/google-cloud-python/pull/19802) directly on `HEAD`. Use a `feat:` Conventional Commit prefix so Librarian opens a release PR and records the added user-agent token in `CHANGELOG.md`.

### Target Files

#### 1. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (Modify)

* **Type / Scope:** BigQuery `ClientInfo` user-agent construction.
* **Proposed Changes:**
  * Add `from sqlalchemy_bigquery.version import __version__`.
  * Update `USER_AGENT_TEMPLATE = "sqlalchemy/{} sqlalchemy-bigquery/{}"`.
  * In `google_client_info()`, when `user_agent is None`, set:
    ```python
    user_agent = USER_AGENT_TEMPLATE.format(sqlalchemy.__version__, __version__)
    ```
  * Leave `user_agent` unmodified when `user_agent is not None`.

#### 2. [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Unit tests for `google_client_info()`.
* **Proposed Changes:**
  * Add `import sqlalchemy_bigquery` immediately before `from sqlalchemy_bigquery import _helpers` (satisfying `ruff check --select I`).
  * Update parametrized `test_google_client_info`:
    * For `user_agent=None`, expect `f"sqlalchemy/{_helpers.sqlalchemy.__version__} sqlalchemy-bigquery/{sqlalchemy_bigquery.__version__}"`.
    * For `user_agent="my-user-agent"`, expect `"my-user-agent"`.
    * Assert `client_info.user_agent == expected_user_agent` and `client_info.to_user_agent().startswith(f"{expected_user_agent} ")`.

### Untouched Files

* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream client or core changes required.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/` (sessions parameterized per [`noxfile.py`](../../noxfile.py); `unit-3.11` pins SQLAlchemy `1.4.41` via [`testing/constraints-3.11.txt`](../../testing/constraints-3.11.txt), `unit-3.15` runs SQLAlchemy `2.x`, and both append into `.coverage` before `nox -s cover` enforces 100% branch coverage):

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
