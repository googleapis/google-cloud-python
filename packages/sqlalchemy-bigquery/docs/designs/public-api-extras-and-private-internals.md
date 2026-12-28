# Public API, Optional Extras, and Private Internals Separation

* **Author:** swast
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** Maintainers and contributors defining which Python modules and packaging extras are stable, optional, or private in `sqlalchemy-bigquery`.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0`, declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Companion designs:** [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

--------------------------------------------------------------------------------

## Overview

`sqlalchemy-bigquery` exposes its functionality through SQLAlchemy dialect hooks, Alembic DDL hooks, top-level Python exports, and optional extras (`geography`, `alembic`, `bqstorage`). Today, package layout and packaging metadata blur those boundaries: internal modules and compliance test helpers sit unprefixed at the package top level (`base.py`, `parse_url.py`, `provision.py`, `requirements.py`), `third_party/sqlalchemy_bigquery_vendored` installs as an unclassified top-level package, and `setup.py` bundles test-only `"tests"` (pulling `pytz`) inside `extras["all"]`.

This design establishes a three-tier package-visibility and extras contract and delivers the structural package reorganization as a single focused PR in `1.x` (while end-user Sphinx guides, `README.rst` modernization, `docs/conf.py` cleanup, docstring fixes, and standard doctests ship independently in [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md)):

1. **Tier 1 — Core Public APIs:** Always installed. Includes `sqlalchemy_bigquery.__all__` (`__version__`, `BigQueryDialect`, `safe_cast`, `SafeCast`, `STRUCT`, `RECORD`, and 15 upstream BigQuery SQL type aliases—not their implementation modules), planned `sqlalchemy_bigquery.exceptions` (introduced by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`), and non-import SQLAlchemy surfaces (`bigquery://` URLs, `create_engine()` kwargs, `connect_args`, `execution_options`, `Table(..., bigquery_*)` options, `Column(..., comment=...)`, `sqlalchemy.JSON`, and `func.unnest`).
2. **Tier 2 — Optional Extra Features:** Opt-in integrations (`geography`, `alembic`, `bqstorage`, and `all`), keeping runtime behavior unchanged while removing test-only `"tests"` (`pytz`) from `extras["all"]`.
3. **Tier 3 — Private Internals:** Excluded from public Sphinx documentation and top-level imports. Private runtime modules (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`) move into `sqlalchemy_bigquery._core` without compatibility shims. `sqlalchemy_bigquery/version.py` stays at the package root for monorepo release tooling (excluded from public docs). Compliance test helpers (`provision.py`, `requirements.py`) move into `sqlalchemy_bigquery/_core/testing/`. `sqlalchemy_bigquery_vendored` is classified as private, and `extras["tests"]` stays defined through `1.x` for `noxfile.py` and `1.x` SemVer compatibility.

This design is order-independent with the four low-controversy `1.19.x` designs ([`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), and [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md)). Merging it before Lifecycle Stage `1a` avoids rebase churn across larger downstream PRs, while keeping uncontroversial documentation and bugfix PRs unblocked if this design needs extra review for its undocumented-import / cross-version-pickle trade-offs.

## The Problem

* **Ambiguous top-level module visibility:** Unprefixed internal modules (`base.py`, `parse_url.py`, `version.py`, `provision.py`, `requirements.py`) appear public in Python imports, `help()`, and IDE completion alongside public `geography.py`.
* **Runtime-adjacent compliance helpers:** `provision.py` and `requirements.py` live directly at `sqlalchemy_bigquery/` top level even though they exist only for SQLAlchemy's dialect compliance test suite.
* **Test dependencies bundled in `[all]` and packaging typos:** `setup.py` computes `extras["all"]` across all keys including `"tests"`, pulling `pytz` into `pip install "sqlalchemy-bigquery[all]"`, carries an inaccurate `"no-op bqstorage extra"` comment, has a `package_dir` key typo (`"sqlalchemy-bigquery"` instead of `"sqlalchemy_bigquery"`), and retains deprecated `tests_require`.
* **Unclassified vendored package:** `third_party/sqlalchemy_bigquery_vendored` installs as a second top-level package with no documented visibility tier.

## Goals

* Define the explicit three-tier package visibility contract (Tier 1 Core Public APIs, Tier 2 Optional Extra Features, Tier 3 Private Internals).
* Relocate private runtime modules into `sqlalchemy_bigquery._core` without compatibility shims (`base.py` retaining the 35-line conditional Alembic block, `parse_url.py`, `helpers.py`, `struct.py`, `types.py`), and set `__module__ = "sqlalchemy_bigquery"` on dialect-defined public exports only (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`).
* Keep `sqlalchemy_bigquery/version.py` at the package root (marked internal-only and omitted from public docs, while documenting `sqlalchemy_bigquery.__version__` as Tier 1) so `setup.py` and monorepo `librarian.yaml` release automation continue working unchanged.
* Relocate SQLAlchemy compliance test helpers (`provision.py`, `requirements.py`) into `sqlalchemy_bigquery/_core/testing/` without runtime imports, updating `setup.cfg` and `.coveragerc` while maintaining 100% branch coverage in `nox -s cover`.
* Classify `sqlalchemy_bigquery_vendored` as Tier 3 private, exclude `"tests"` from `extras["all"]` in `setup.py` (retaining `extras["tests"]` through `1.x` for `noxfile.py` and `1.x` SemVer compatibility), fix `setup.py` metadata typos, and remove deprecated `tests_require`.
* Add `tests/unit/test_public_api.py` verifying partitioned `__module__` boundaries, `_core.testing` non-import at runtime, and `extras["all"]` metadata (excluding `pytz`), and update all unit/system/compliance test imports.
* Reconcile companion draft designs (updating tracked `_core/` file paths on any companion design not yet merged, and removing contradictory `1.x` external-caller retention claims for `_helpers.create_bigquery_client()` and `_helpers.SCOPES`).

## Non-Goals

* Authoring end-user Sphinx guides (`docs/connection.rst`, `docs/types_and_sql.rst`, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`), trimming `README.rst`, fixing `docs/conf.py` / `docs/_templates/layout.html`, fixing public docstrings, or adding `tests/unit/test_doctests.py` — owned by [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md).
* Moving `sqlalchemy_bigquery/version.py` out of the package root (read at the package root by `setup.py` and monorepo `librarian.yaml` automation).
* Maintaining `1.x` compatibility shims for private modules moved into `sqlalchemy_bigquery._core`.
* Changing runtime behavior of optional extras (for example, adding PEP 562 `__getattr__` install-hint `ImportError` wrappers for `GEOGRAPHY` or altering `google-cloud-bigquery`'s `bqstorage` fallback warnings).
* Removing `extras["tests"]` from `setup.py` in `1.x` while `noxfile.py` and `1.x` callers depend on `[tests]`.
* Duplicating `ParsedURL`, reflection, connection lifecycle, or OAuth scope implementation owned by companion designs.

## Critical User Journeys (CUJs)

### CUJ 1: Enforcing the Private Boundary for IDE Users and Maintainers (Tier 3)

* **Given:** A developer explores `sqlalchemy_bigquery` in an IDE, runs `help(sqlalchemy_bigquery.BigQueryDialect)`, or inspects the installed package layout.
* **When:** They inspect top-level modules or rendered Sphinx API pages.
* **Then:**
  * Only public entry points (`sqlalchemy_bigquery`, `sqlalchemy_bigquery.geography`, plus internal-marked `version.py` retained for release tooling) appear at package top level; private runtime modules live under `sqlalchemy_bigquery._core` and compliance test helpers live under `sqlalchemy_bigquery/_core/testing/` without being imported at runtime.
  * `help()` and rendered Sphinx HTML show `sqlalchemy_bigquery` (never `sqlalchemy_bigquery._core.*`) for all dialect-defined public exports.

### CUJ 2: Installing `sqlalchemy-bigquery[all]` Without Test-Only Dependencies (Tier 2)

* **Given:** A user installs all optional features via `pip install "sqlalchemy-bigquery[all]"`.
* **When:** Pip resolves `[all]` dependencies from package metadata.
* **Then:** Only Tier 2 user-facing extras (`geography`, `alembic`, `bqstorage`) are installed, without pulling test-only `pytz`.

### CUJ 3: Verifying Package Boundaries Automatically in CI

* **Given:** A contributor modifies exports, internal modules, or `setup.py` extras and runs CI.
* **When:** CI executes `nox -s unit`, `nox -s cover`, `nox -s lint`, `nox -s docs`, and `nox -s compliance`.
* **Then:**
  * `tests/unit/test_public_api.py` passes partitioned `__module__` checks, fresh-subprocess `_core.testing` non-import checks, and `extras["all"]` metadata checks.
  * Non-changelog Sphinx HTML contains zero `"sqlalchemy_bigquery._core"` references, `scripts/check_compiler_safety.py` scans `_core/`, `nox -s compliance` loads `_core.testing.{requirements,provision}` across `pytest -n 4` workers, and `nox -s cover` maintains 100% branch coverage.

## Technical Plan (Architecture)

### 1. Three-Tier Visibility Contract

Every package, module, symbol, extra, and dialect entry point belongs to one visibility tier:

| Tier | Scope | Public Docs Presence | Stability & Import Contract |
| :--- | :--- | :--- | :--- |
| **Tier 1: Core Public APIs** | `sqlalchemy_bigquery.__all__` (`__version__`, `BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`, and 15 upstream SQLAlchemy type aliases; legacy `dialect = BigQueryDialect` kept unpromoted for SQLAlchemy entry-point compatibility), planned `sqlalchemy_bigquery.exceptions` (Lifecycle Stage `1a`), and non-import SQLAlchemy surfaces (`bigquery://` URLs, `create_engine()` kwargs, `connect_args`, `execution_options(job_config=...)`, `Table(..., bigquery_*)`, `Column(..., comment=...)`, `sqlalchemy.JSON`, `func.unnest`). | `README.rst`, User Guide (`connection.rst`, `types_and_sql.rst`), and Core section of `reference.rst` (owned by [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md)). | Supported public API. Dialect-defined public exports imported from `sqlalchemy_bigquery` report `__module__ == "sqlalchemy_bigquery"`. Upstream SQLAlchemy type aliases retain their original `sqlalchemy.*` `__module__`. |
| **Tier 2: Optional Extra Features** | `[geography]` (`sqlalchemy_bigquery.geography` exporting `GEOGRAPHY`, `WKB`, `WKT`; conditional root re-exports retained for compatibility), `[alembic]` (auto-registered Alembic dialect implementation and `alter_column` DDL compilers), `[bqstorage]` (optional Storage Read API dependencies used automatically by `google-cloud-bigquery`), and `[all]` (`geography` + `alembic` + `bqstorage`). | Optional Extras summary in `README.rst`, dedicated topic pages (`geography.rst`, `alembic.rst`, `bqstorage.rst`), and Optional section of `reference.rst` (`sqlalchemy_bigquery.geography`). | Supported opt-in features. Current runtime behavior stays unchanged; `[all]` excludes test-only `pytz`. |
| **Tier 3: Private Internals** | `sqlalchemy_bigquery._core` (`base`, `parse_url`, `helpers`, `struct`, `types`, and `testing/` holding `provision.py` and `requirements.py`), `sqlalchemy_bigquery/version.py` (at package root for release tooling), `sqlalchemy_bigquery_vendored` (vendored third-party helper modules in `third_party/`), and `extras["tests"]` in `setup.py`. | Excluded from Sphinx pages, `reference.rst`, and `README.rst`. Internal modules carry one-line internal-only docstrings. | No backward-compatibility guarantee; subject to change or removal without deprecation shims. |

### 2. Package Layout, Module Relocation, and Packaging Mechanics

#### Package and Test Tree Reorganization

```text
BEFORE (1.19.0)                                AFTER
-----------------------------------------      -----------------------------------------------
sqlalchemy_bigquery/                           sqlalchemy_bigquery/
├── __init__.py       (public root)            ├── __init__.py       (Tier 1 public root)
├── geography.py      (optional public)        ├── geography.py      (Tier 2 public submodule)
├── version.py        (unprefixed)             ├── version.py        (Tier 3, root for librarian)
├── base.py           (unprefixed, +alembic)   └── _core/            (Tier 3 private internals)
├── parse_url.py      (unprefixed)                 ├── __init__.py   (internal docstring only)
├── _helpers.py       (private)                    ├── base.py       (dialect, compilers, SafeCast,
├── _struct.py        (private)                    │                  unnest, conditional alembic)
├── _types.py         (private)                    ├── parse_url.py  (URL parsing)
├── provision.py      (unprefixed test hook)       ├── helpers.py    (client creation & helpers)
└── requirements.py   (unprefixed test hook)       ├── struct.py     (STRUCT type)
                                                   ├── types.py      (type map & reflection helpers)
third_party/                                       └── testing/      (compliance hooks, never imported
└── sqlalchemy_bigquery_vendored/                      ├── __init__.py at runtime)
                                                       ├── provision.py
                                                       └── requirements.py
                                               third_party/
                                               └── sqlalchemy_bigquery_vendored/  (Tier 3 private)
```

#### Key Runtime and Packaging Rules

* **Entry points and optional Alembic hooks:** `setup.py`'s SQLAlchemy entry point (`bigquery = sqlalchemy_bigquery:BigQueryDialect`) stays unchanged. The 35-line conditional Alembic block (`SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`) remains inside `sqlalchemy_bigquery/_core/base.py` rather than a separate `_core/alembic.py` module, avoiding package-name shadowing of third-party `alembic` and avoiding extra conditional-import coverage branches.
* **Normalizing `__module__` without mutating upstream SQLAlchemy classes:** Moving dialect-defined objects into `_core/` sets their default `__module__` to `sqlalchemy_bigquery._core.*`. Setting `__module__ = "sqlalchemy_bigquery"` **only** on dialect-defined public exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) keeps `_core` out of Sphinx output, `help()`, and future `pickle` paths. Never modify `__module__` on the 15 upstream `sqlalchemy.types.*` aliases (`ARRAY`, `BIGNUMERIC`, `BOOL`, `BOOLEAN`, `BYTES`, `DATE`, `DATETIME`, `FLOAT`, `FLOAT64`, `INT64`, `INTEGER`, `NUMERIC`, `STRING`, `TIME`, `TIMESTAMP`), which would mutate SQLAlchemy's own classes globally. Internal classes (`_CredentialsHidingURL`) keep their `_core.base` module path.
* **Keeping `version.py` at the package root:** `setup.py` and monorepo `librarian.yaml` (Google Cloud monorepo release automation for `library_type: INTEGRATION` packages) expect `<pkg>/version.py` at the package root. Keeping it there avoids release-automation skew while documenting only `sqlalchemy_bigquery.__version__`.
* **Isolating compliance test helpers under `_core/testing/`:** Moving `provision.py` and `requirements.py` under `sqlalchemy_bigquery/_core/testing/` removes them from top-level imports and runtime loads while keeping SQLAlchemy's `setup.cfg` `requirement_cls` resolution reliable under `pytest -n 4` (`xdist`), matching `sqlalchemy.testing`. Neither `__init__.py` nor `_core/base.py` imports `_core/testing/` at runtime. [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py) walks `sqlalchemy_bigquery/` recursively and continues scanning `_core/`.
* **`third_party/sqlalchemy_bigquery_vendored`:** Remains a separate top-level vendored package in `third_party/` rather than moving under `_core/` to keep vendored attribution and upstream sync paths intact; classified as Tier 3 private.
* **Packaging extras cleanup:** `extras["all"]` is built as a sorted list from Tier 2 extras only (`geography`, `alembic`, `bqstorage`), dropping transitive `pytz`. `extras["tests"]` remains in `setup.py` through `1.x` for `noxfile.py` and `1.x` SemVer compatibility with callers installing `[tests]`.

### 3. Sequencing and Companion Design Alignment

* **Single PR, order-independent with low-controversy `1.19.x` designs:** This design ships as a single focused PR (Items 1–20 below). Because [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), and [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md) are split out independently, those non-breaking improvements can merge before or after this PR without blocking on private-import review.
* **Interaction with [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md):** `tests/unit/test_doctests.py` imports only public `sqlalchemy_bigquery.*` symbols and requires zero updates when `_core/` moves occur. Once both designs have merged, `docs/conf.py` (with `viewcode` disabled) plus `__module__ = "sqlalchemy_bigquery"` guarantee zero `"sqlalchemy_bigquery._core"` references in non-changelog Sphinx HTML.
* **Interaction with [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md):** Any companion draft design not yet merged when this PR lands has its tracked file paths updated to `sqlalchemy_bigquery/_core/*` in Item 19, and `1.x` external-caller compatibility claims for `_helpers.create_bigquery_client()` / `_helpers.SCOPES` are dropped because `_core/helpers.py` is explicitly Tier 3 private.

## Alternatives Considered

### Alternative A: Move `sqlalchemy_bigquery/version.py` into `sqlalchemy_bigquery/_core/`

* **Pros:** Leaves only `__init__.py` and `geography.py` at the package top level.
* **Cons:** `setup.py` reads `sqlalchemy_bigquery/version.py` by file path, and monorepo `librarian.yaml` (`library_type: INTEGRATION`) expects `<pkg>/version.py` across sibling packages (`pandas-gbq`, `bigquery-magics`, `sqlalchemy-spanner`). Moving it risks breaking automated release PRs or causing silent version skew.
* **Reason for Rejection:** Keeping `version.py` at the package root avoids release-automation risk with minimal user-facing impact.

### Alternative B: Keep Private Runtime Modules at Top-Level Paths Until `2.0.0`

* **Pros:** Avoids breaking undocumented downstream imports (`sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`), preserves `1.19.0` cross-version unpickling of `STRUCT` and `_CredentialsHidingURL`, and avoids updating file paths in companion draft designs.
* **Cons:** Leaves unprefixed internal modules (`base.py`, `parse_url.py`, `provision.py`, `requirements.py`) visible at package top level through `1.x` and forces a larger refactor across new code added during Lifecycle Stage `1a`–`1b` and OAuth Scopes Phase 1.
* **Reason for Rejection:** Private internal modules carry no public compatibility contract. Moving them into `_core/` establishes the physical boundary cleanly, while splitting out docs, telemetry, reflection, and `ParsedURL` ensures low-controversy improvements are not blocked if maintainers prefer to defer this PR to `2.0.0`.

### Alternative C: Move Compliance Test Helpers (`provision.py`, `requirements.py`) into `tests/sqlalchemy_dialect_compliance/`

* **Pros:** Excludes test helpers from PyPI wheels and uses `.coveragerc`'s existing `tests/*` omit rule.
* **Cons:** Requires turning `tests/sqlalchemy_dialect_compliance/` into an importable package (`__init__.py`), risking pytest duplicate-module collisions and `sys.path` import failures across `pytest -n 4` (`xdist`) workers when `setup.cfg` loads `requirement_cls`.
* **Reason for Rejection:** Placing `provision.py` and `requirements.py` under `sqlalchemy_bigquery/_core/testing/` hides them from top-level imports, runtime loads, and public docs while keeping `requirement_cls` resolution reliable under `xdist`, matching `sqlalchemy.testing`.

### Alternative D: Add `1.x` Compatibility Re-Export Shims (`DeprecationWarning`) for Moved Private Modules

* **Pros:** Provides a deprecation window for callers importing `sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`, or `sqlalchemy_bigquery._helpers`.
* **Cons:** Leaves every unprefixed internal module visible at the package top level in Python and IDE autocomplete until `2.0.0`, defeating the boundary cleanup while adding temporary code that must maintain 100% branch coverage.
* **Reason for Rejection:** Private internal modules have no backward-compatibility contract; removing old paths and publishing a migration table in the release notes establishes the Tier 3 boundary cleanly.

### Alternative E: Keep Sphinx Docs & Doctests Bundled in This Design

* **Pros:** One combined PR sequence for both package layout and documentation.
* **Cons:** Couples urgently needed, non-breaking documentation repairs (broken quickstart, ignored `Column(..., doc=...)`, 404 `geography.html`, missing extras guides) to breaking private-module moves and `extras["all"]` dependency changes.
* **Reason for Rejection:** Splitting documentation and doctests into [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md) lets uncontroversial docs land immediately while this design focuses strictly on the package-boundary refactor.

### Alternative F: Change Optional-Extra Runtime Behavior (PEP 562 `__getattr__` Install-Hint `ImportError` for `GEOGRAPHY`)

* **Pros:** Gives users missing `[geography]` an actionable `ImportError` with the install command.
* **Cons:** Alters runtime import behavior and expands test/coverage scope beyond module relocation and packaging cleanup.
* **Reason for Rejection:** Out of scope for this design; tracked under Future Improvements.

## Risks & Limits

| Risk / Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Private-import & cross-version `pickle` breakage in `1.x`** | Callers importing `sqlalchemy_bigquery.base`, `parse_url`, `_helpers`, `_struct`, `_types`, `provision`, `requirements`, or `SqlalchemyBigqueryImpl`, or unpickling `1.19.0` `STRUCT` / `_CredentialsHidingURL` objects after upgrade, raise `ModuleNotFoundError`. | Accepted trade-off for Tier 3 internals (or deferrable to `2.0.0` without blocking low-controversy designs); publish an explicit migration mapping table (including `SqlalchemyBigqueryImpl`, `_struct`, `_types`) in release notes and update companion design docs to remove contradictory `1.x` `_helpers` retention claims. |
| **Removing `"tests"` (`pytz`) from `extras["all"]`** | Callers relying on `pip install "sqlalchemy-bigquery[all]"` to pull `pytz` transitively will no longer receive it. | Retain `extras["tests"]` through `1.x` for `noxfile.py` and explicit `[tests]` installers, and document the change in release notes. |
| **Live `nox -s compliance` (`xdist`) verification of `_core.testing`** | Moving `provision.py` and `requirements.py` under `_core/testing/` changes `setup.cfg`'s `requirement_cls`; `pytest -n 4` worker resolution requires live execution. | Run `nox -s compliance` with `GOOGLE_APPLICATION_CREDENTIALS` before merge. |

## Non-Functional Requirements

* **Backward Compatibility, Rollout, and Rollback:**
  * All documented Tier 1 and Tier 2 public APIs (`sqlalchemy_bigquery.__all__`, `sqlalchemy_bigquery.geography`, SQLAlchemy `bigquery` entry point, Alembic auto-registration, and optional extra runtime behavior) remain backward-compatible.
  * Removing `"tests"` from `extras["all"]` in `setup.py` removes transitive `pytz` from `pip install "sqlalchemy-bigquery[all]"` (noted in release notes). `extras["tests"]` remains defined in `setup.py` through `1.x`.
  * Rollback is a single-PR `git revert`.
* **Quality, Coverage, and Build Gates:**
  * Maintain 100% branch coverage across `sqlalchemy_bigquery/` (`nox -s cover`, `.coveragerc`: `branch = True`, `fail_under = 100`) across combined Python 3.11 (`sqlalchemy==1.4.41`) and Python 3.15 (`sqlalchemy 2.x`) runs.
  * Maintain zero Sphinx warnings (`nox -s docs` with `-W`), zero `docfx` build errors (`nox -s docfx`), passing `scripts/check_compiler_safety.py`, passing `tests/unit/test_public_api.py`, and zero `"sqlalchemy_bigquery._core"` references in non-changelog Sphinx HTML.

## Additional Resources

* Companion docs & doctests design: [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md)
* Companion `ParsedURL` refactor design: [`parsed-url-refactor.md`](./parsed-url-refactor.md)
* Companion reflection design: [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md)
* Companion lifecycle design: [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)
* Companion OAuth scopes design: [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Contributor design doc index: [`docs/designs/README.md`](./README.md)
* Package entry points, extras, and config: [`setup.py`](../../setup.py), [`setup.cfg`](../../setup.cfg), [`.coveragerc`](../../.coveragerc), [`noxfile.py`](../../noxfile.py), [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py)

## Future Improvements

* **Install-hint `ImportError` for `[geography]` via PEP 562 `__getattr__`:** Replace the silent omission of `GEOGRAPHY`, `WKB`, and `WKT` from `sqlalchemy_bigquery.__all__` with a module-level `__getattr__` raising an `ImportError` instructing users to run `pip install "sqlalchemy-bigquery[geography]"`.
* **BigQuery `JSON` column reflection:** Add `"JSON": sqlalchemy.types.JSON` to `sqlalchemy_bigquery._core.types._type_map` (and evaluate exporting `JSON` in `sqlalchemy_bigquery.__all__`) so reflecting a BigQuery `JSON` column stops emitting `SAWarning` and falling back to `NullType`.
* **Remove `extras["tests"]` from `setup.py` in `2.0.0`:** Move `pytz` directly into `noxfile.py` and delete `extras["tests"]` from `setup.py` so PyPI metadata contains only user-facing extras.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify (Single PR)

#### 1. [`sqlalchemy_bigquery/_core/__init__.py`](../../sqlalchemy_bigquery/_core/__init__.py) (Create)

* **Type / Scope:** Private subpackage marker.
* **Proposed Changes:** Add an internal-only module docstring stating that `sqlalchemy_bigquery._core` is private and not part of the public API, and define `__all__ = []`.

#### 2. [`sqlalchemy_bigquery/_core/base.py`](../../sqlalchemy_bigquery/_core/base.py) (Move from `sqlalchemy_bigquery/base.py` & Modify)

* **Type / Scope:** Private core dialect, compilers, `SafeCast`, `safe_cast`, `unnest`, and conditional Alembic hooks.
* **Proposed Changes:**
  * Add an internal-only module docstring noting that callers should import public symbols (`BigQueryDialect`, `SafeCast`, `safe_cast`) from `sqlalchemy_bigquery`.
  * Update sibling relative imports to `from . import helpers, struct, types` and `from .parse_url import parse_url`, and update internal references (`_helpers.` → `helpers.`, `_struct.` → `struct.`, `_types.` → `types.`).
  * Retain the existing 35-line `try: import alembic # noqa` / `except ImportError: # pragma: NO COVER` block (`SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`) intact in `_core/base.py`.

#### 3. [`sqlalchemy_bigquery/_core/parse_url.py`](../../sqlalchemy_bigquery/_core/parse_url.py) (Move from `sqlalchemy_bigquery/parse_url.py` & Modify)

* **Type / Scope:** Private URL parser.
* **Proposed Changes:** Relocate into `_core/`, preserving or adding the internal-only module docstring and `__all__ = []` (already added if [`parsed-url-refactor.md`](./parsed-url-refactor.md) merged first). Keep runtime parsing logic unchanged.

#### 4. [`sqlalchemy_bigquery/_core/helpers.py`](../../sqlalchemy_bigquery/_core/helpers.py) (Move from `sqlalchemy_bigquery/_helpers.py` & Modify)

* **Type / Scope:** Private client-creation and regex helpers.
* **Proposed Changes:** Relocate and drop the redundant leading underscore; add an internal-only module docstring. Keep helper signatures and runtime behavior unchanged.

#### 5. [`sqlalchemy_bigquery/_core/struct.py`](../../sqlalchemy_bigquery/_core/struct.py) (Move from `sqlalchemy_bigquery/_struct.py` & Modify)

* **Type / Scope:** Private implementation module for public `STRUCT` type.
* **Proposed Changes:** Relocate and drop the redundant leading underscore (`from .base import BigQueryDialect` stays valid inside `_core/`); add an internal-only module docstring.

#### 6. [`sqlalchemy_bigquery/_core/types.py`](../../sqlalchemy_bigquery/_core/types.py) (Move from `sqlalchemy_bigquery/_types.py` & Modify)

* **Type / Scope:** Private type map and reflection helpers.
* **Proposed Changes:**
  * Relocate and drop the redundant leading underscore; add an internal-only module docstring.
  * Update relative imports to `from ..geography import GEOGRAPHY` (preserving `except ImportError:  # pragma: NO COVER`) and `from .struct import STRUCT`, and preserve `# pragma: NO COVER` on the `except NameError:` guard in `_type_map` initialization.

#### 7. [`sqlalchemy_bigquery/_core/testing/__init__.py`](../../sqlalchemy_bigquery/_core/testing/__init__.py) (Create)

* **Type / Scope:** Private compliance test-helper subpackage marker.
* **Proposed Changes:** Add an internal-only module docstring stating that `_core.testing` holds SQLAlchemy compliance test helpers and is never imported at runtime, and define `__all__ = []`.

#### 8. [`sqlalchemy_bigquery/_core/testing/provision.py`](../../sqlalchemy_bigquery/_core/testing/provision.py) (Move from `sqlalchemy_bigquery/provision.py` & Modify)

* **Type / Scope:** Private SQLAlchemy compliance dataset provisioning hooks.
* **Proposed Changes:** Relocate into `_core/testing/` and add an internal-only module docstring. Keep provisioning logic unchanged.

#### 9. [`sqlalchemy_bigquery/_core/testing/requirements.py`](../../sqlalchemy_bigquery/_core/testing/requirements.py) (Move from `sqlalchemy_bigquery/requirements.py` & Modify)

* **Type / Scope:** Private SQLAlchemy compliance capability matrix.
* **Proposed Changes:** Relocate into `_core/testing/` and add an internal-only module docstring noting exclusion from runtime use and public docs. Keep requirement properties unchanged.

#### 10. [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify)

* **Type / Scope:** Tier 1 public package root.
* **Proposed Changes:**
  * Update imports to `from ._core.types import (...)` and `from ._core.base import BigQueryDialect, SafeCast, dialect, safe_cast`; keep `from .version import __version__` and the conditional `from .geography import GEOGRAPHY, WKB, WKT` unchanged.
  * Set `__module__ = "sqlalchemy_bigquery"` on dialect-defined public exports only (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`). Do **not** alter `__module__` on the 15 upstream `sqlalchemy.types.*` aliases.

#### 11. [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py) (Modify — remains at package root)

* **Type / Scope:** Tier 3 release metadata module.
* **Proposed Changes:** Add a one-line internal-only module docstring directing callers to `sqlalchemy_bigquery.__version__`. Keep `__version__` format and file path untouched for `setup.py` and monorepo `librarian.yaml`.

#### 12. [`setup.py`](../../setup.py) (Modify)

* **Type / Scope:** Python packaging and extras metadata.
* **Proposed Changes:**
  * Keep `extras["tests"]` defined through `1.x` (marked with an internal-only comment noting `noxfile.py` and `1.x` SemVer compatibility).
  * Build `extras["all"]` as `sorted(set(itertools.chain.from_iterable(v for k, v in extras.items() if k != "tests")))` so `[all]` includes only Tier 2 user extras (`geography`, `alembic`, `bqstorage`) and drops transitive `pytz`.
  * Replace the `"Keep the no-op bqstorage extra"` comment with a description of the optional BigQuery Storage Read API dependencies.
  * Fix the `package_dir` key typo (`"sqlalchemy-bigquery"` → `"sqlalchemy_bigquery"`) and remove deprecated `tests_require`.
  * Verify `packages` discovery includes `sqlalchemy_bigquery`, `sqlalchemy_bigquery._core`, and `sqlalchemy_bigquery._core.testing` alongside `sqlalchemy_bigquery_vendored`.

#### 13. [`setup.cfg`](../../setup.cfg) (Modify)

* **Type / Scope:** SQLAlchemy compliance runner configuration.
* **Proposed Changes:** Update `[sqla_testing]` `requirement_cls` from `sqlalchemy_bigquery.requirements:Requirements` to `sqlalchemy_bigquery._core.testing.requirements:Requirements`.

#### 14. [`.coveragerc`](../../.coveragerc) (Modify)

* **Type / Scope:** Branch coverage enforcement (`fail_under = 100`).
* **Proposed Changes:** Update both `[run]` and `[report]` `omit` entries from `sqlalchemy_bigquery/requirements.py` to `sqlalchemy_bigquery/_core/testing/requirements.py`. Keep `*/core/*.py` intact (it does not match `_core/`).

#### 15. [`tests/unit/test_public_api.py`](../../tests/unit/test_public_api.py) (Create)

* **Type / Scope:** Public API boundary and packaging extras contract tests.
* **Proposed Changes:**
  * Assert partitioned `__module__` invariants across every name in `sqlalchemy_bigquery.__all__`:
    * Core dialect-defined exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`) and `sqlalchemy_bigquery.dialect` report `__module__ == "sqlalchemy_bigquery"`.
    * Optional geography exports (`GEOGRAPHY`, `WKB`, `WKT`, when present in `__all__`) report `__module__ == "sqlalchemy_bigquery.geography"`.
    * The 15 upstream SQLAlchemy type aliases (`ARRAY`, `BIGNUMERIC`, `BOOL`, `BOOLEAN`, `BYTES`, `DATE`, `DATETIME`, `FLOAT`, `FLOAT64`, `INT64`, `INTEGER`, `NUMERIC`, `STRING`, `TIME`, `TIMESTAMP`) retain `__module__ == "sqlalchemy.sql.sqltypes"`.
    * `__version__` is a `str`, and no symbol in `__all__` has `"_core"` in `getattr(obj, "__module__", "")`.
  * Run `subprocess.run([sys.executable, "-c", "import sys, sqlalchemy_bigquery; assert not any(m.startswith('sqlalchemy_bigquery._core.testing') for m in sys.modules)"], check=True)` to verify `_core.testing` is never imported at runtime.
  * Parse `importlib.metadata.requires("sqlalchemy-bigquery")` with `packaging.requirements.Requirement`, filter requirements with `req.marker is not None and req.marker.evaluate({"extra": "all"}) and not req.marker.evaluate({"extra": ""})`, and assert that `GeoAlchemy2`, `shapely`, `alembic`, `mako`, `google-cloud-bigquery-storage`, `grpcio`, and `pyarrow` are present and `pytz` is absent.

#### 16. [`tests/unit/conftest.py`](../../tests/unit/conftest.py) & [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Shared unit test fixtures and fake DB-API.
* **Proposed Changes:** Update imports and `mock.patch` targets from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery._helpers` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.helpers`.

#### 17. Existing Unit Test Import Updates (Modify)

* **Type / Scope:** Unit test suites importing relocated private modules.
* **Proposed Changes:** Update internal module imports and `mock.patch` targets to `sqlalchemy_bigquery._core.*` in:
  * [`tests/unit/test_alembic.py`](../../tests/unit/test_alembic.py) (`sqlalchemy_bigquery._core.base`)
  * [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py) (`sqlalchemy_bigquery._core.base`)
  * [`tests/unit/test_dialect_types.py`](../../tests/unit/test_dialect_types.py) (`importlib.import_module("sqlalchemy_bigquery._core.types")`)
  * [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`, `sqlalchemy_bigquery.BigQueryDialect`)
  * [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (`sqlalchemy_bigquery._core.helpers`)
  * [`tests/unit/test_like_reescape.py`](../../tests/unit/test_like_reescape.py) (`sqlalchemy_bigquery._core.base`)
  * [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (`sqlalchemy_bigquery._core.parse_url`)
  * [`tests/unit/test_provision.py`](../../tests/unit/test_provision.py) (`sqlalchemy_bigquery._core.testing.provision`)
  * [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`, updating `test_follow_dialect_attribute_convention` to verify `sqlalchemy_bigquery.dialect` and `sqlalchemy_bigquery._core.base.dialect`)
  * [`tests/unit/test__types.py`](../../tests/unit/test__types.py) (`sqlalchemy_bigquery._core.types`)
  * [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`)

#### 18. System and Compliance Test Updates (Modify)

* **Type / Scope:** System and SQLAlchemy dialect compliance suites.
* **Proposed Changes:**
  * [`tests/system/test_alembic.py`](../../tests/system/test_alembic.py): remove the redundant `from sqlalchemy_bigquery.base import SqlalchemyBigqueryImpl` import and no-op `op.implementation_for(SqlalchemyBigqueryImpl)` call so the test exercises automatic Alembic registration without private imports.
  * [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py): update import to `sqlalchemy_bigquery._core.helpers`.
  * [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py): update imports and references from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery.provision` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.testing.provision`.

#### 19. Companion Design Reconciliation (Modify unmerged companion drafts)

* **Type / Scope:** Contributor design documentation alignment.
* **Proposed Changes:**
  * For any companion draft in `docs/designs/` not yet merged when this PR lands ([`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)): update tracked module paths from `sqlalchemy_bigquery/{base,parse_url,_helpers,_struct,_types,provision,requirements}.py` to `sqlalchemy_bigquery/_core/{base,parse_url,helpers,struct,types,testing/provision,testing/requirements}.py`.
  * In [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md): drop contradictory `1.x` external-caller backward-compatibility retention claims for `_helpers.create_bigquery_client()` and `_helpers.SCOPES` (retaining internal helpers in `1.x` only if still called internally or tested).
  * Update this document's status from `Draft` to `Implemented` here and in [`docs/designs/README.md`](./README.md).

#### 20. Release Notes Guidance (Included in PR description for release-PR generation; do not hand-edit generated `CHANGELOG.md`)

* **Type / Scope:** End-user upgrade communication.
* **Proposed Changes:** Provide a migration table in the PR release-notes block mapping removed private module paths (`sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.base.SqlalchemyBigqueryImpl`, `sqlalchemy_bigquery.parse_url`, `sqlalchemy_bigquery._helpers`, `sqlalchemy_bigquery._struct`, `sqlalchemy_bigquery._types`, `sqlalchemy_bigquery.provision`, `sqlalchemy_bigquery.requirements`) to public replacements (`sqlalchemy_bigquery.BigQueryDialect`, remove explicit `SqlalchemyBigqueryImpl` import as registration is automatic, `sqlalchemy.create_engine()`, `sqlalchemy_bigquery.STRUCT`, `sqlalchemy_bigquery.<TYPE>`, `sqlalchemy_bigquery.__version__`), noting the cross-version `1.19.0` unpickling caveat for `STRUCT`/`_CredentialsHidingURL` and that `sqlalchemy-bigquery[all]` no longer installs `pytz`.

### Explicitly Untouched Files

* [`noxfile.py`](../../noxfile.py) and [`MANIFEST.in`](../../MANIFEST.in) — no changes required.
* [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/conf.py`](../conf.py), and [`docs/_templates/layout.html`](../_templates/layout.html) — owned by [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md).
* [`third_party/sqlalchemy_bigquery_vendored/`](../../third_party/sqlalchemy_bigquery_vendored/) — no code changes; classified as Tier 3 private.
* [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py) — recursively walks `sqlalchemy_bigquery/` and scans `sqlalchemy_bigquery/_core/`.
* Sibling package `packages/google-cloud-bigquery/` — untouched.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/`:

* **Unit Tests, Public API Contract, & 100% Branch Coverage:**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting & Compiler Safety:**
  ```bash
  nox -s lint lint_setup_py
  ```
* **Sphinx Private-Symbol Exposure Audit (especially after [`documentation-telemetry-and-doctests.md`](./documentation-telemetry-and-doctests.md) merges):**
  ```bash
  nox -s docs
  grep -rn --include="*.html" --exclude="CHANGELOG.html" "sqlalchemy_bigquery\._core" docs/_build/html/ && exit 1 || true
  nox -s docfx
  ```
* **Prerelease Dependencies, System Tests, & Live Compliance Suite:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
  Confirm `nox -s compliance` (`pytest -n 4`) loads `sqlalchemy_bigquery._core.testing.requirements:Requirements` and `sqlalchemy_bigquery._core.testing.provision` across xdist workers without import or teardown errors.

--------------------------------------------------------------------------------

*Drafted with EGM*
