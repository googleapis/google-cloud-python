# Public API, Optional Extras, and Private Internals Separation

* **Author:** swast
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** Maintainers and contributors defining which Python modules and packaging extras are stable, optional, or private in `sqlalchemy-bigquery`.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0`, declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Companion designs:** [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md) *(upstream `google-cloud-bigquery`)*, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

--------------------------------------------------------------------------------

## Overview

In `1.19.0`, `sqlalchemy-bigquery` exposes its functionality through SQLAlchemy dialect hooks, Alembic DDL hooks, top-level Python exports, and optional extras (`geography`, `alembic`, `bqstorage`). However, package layout and packaging metadata do not enforce clear public-versus-private boundaries: unprefixed internal modules (`base.py`, `parse_url.py`, `version.py`, `provision.py`, `requirements.py`) sit at the top level of `sqlalchemy_bigquery/` alongside public `geography.py`, `third_party/sqlalchemy_bigquery_vendored` installs as an undocumented second top-level package with an empty `__init__.py`, and `setup.py` includes test-only `"tests"` (installing `pytz` and redundant `packaging`, which is already in `install_requires`) in `extras["all"]`.

This design defines a three-tier package visibility and extras contract and delivers the structural package reorganization as a single PR in `1.x` (while end-user Sphinx guides, `README.rst` revisions, `docs/conf.py` cleanup, and standard doctests ship independently in [`documentation-and-doctests.md`](./documentation-and-doctests.md)):

1. **Tier 1 — Core Public APIs:** These surfaces are always installed and comprise the 22 always-present symbols in `sqlalchemy_bigquery.__all__`, planned `sqlalchemy_bigquery.exceptions` (introduced by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`), and SQLAlchemy dialect configuration and SQL constructs (see [Three-Tier Visibility Contract](#1-three-tier-visibility-contract)).
2. **Tier 2 — Optional Extra Features:** Opt-in integrations (`geography`, `alembic`, `bqstorage`, and `all`) keep their current runtime behavior while removing test-only `"tests"` from `extras["all"]`. When `[geography]` is installed, `sqlalchemy_bigquery` also conditionally appends `GEOGRAPHY`, `WKB`, and `WKT` to `sqlalchemy_bigquery.__all__`.
3. **Tier 3 — Private Internals:** Internal runtime modules (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`) move into `sqlalchemy_bigquery._core` without compatibility shims, and compliance test helpers (`provision.py`, `requirements.py`) move into `sqlalchemy_bigquery/_core/testing/`. Dialect-defined public exports keep their native `__module__` while stating their supported `sqlalchemy_bigquery` import path in docstrings. Two Tier 3 exceptions remain at top level: `sqlalchemy_bigquery/version.py` stays at the package root for monorepo release tooling ([`librarian.yaml`](../../../../librarian.yaml)), and `third_party/sqlalchemy_bigquery_vendored` stays isolated under `third_party/` (marked internal via its `__init__.py` docstring). `extras["tests"]` stays defined through `1.x` for `noxfile.py` and test environments.

This design is independent of the merge order of the five non-breaking `1.19.x` designs ([`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), and upstream [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md)). Merging it before [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` (which rewrites `base.py`, `parse_url.py`, and `_helpers.py` for lazy `create_engine()`) avoids merge conflicts across downstream refactoring PRs while keeping non-breaking PRs unblocked.

## The Problem

* **Ambiguous top-level runtime module visibility:** Unprefixed internal runtime modules (`base.py`, `parse_url.py`, `version.py`) appear public in Python imports, `help()`, and IDE completion alongside public `geography.py`.
* **Compliance test helpers exposed at the package root:** `provision.py` and `requirements.py` sit at the top level of `sqlalchemy_bigquery/` even though they exist only for SQLAlchemy's dialect compliance test suite.
* **`setup.py` extras and metadata defects:** `setup.py` builds `extras["all"]` as an unordered `set` across all keys including `"tests"` (installing test-only `pytz` and redundant `packaging` with `pip install "sqlalchemy-bigquery[all]"`), carries an inaccurate `"no-op bqstorage extra"` comment linking to obsolete `googleapis/python-bigquery#757` (despite `bqstorage` installing Storage Read API dependencies), keeps an unused `"sqlalchemy-bigquery"` key in `package_dir`, and retains deprecated `tests_require`.
* **Undocumented vendored top-level package:** `third_party/sqlalchemy_bigquery_vendored` (containing a vendored MIT-licensed `PGCompiler.update_from_clause` helper for `BigQueryCompiler`) installs as a second top-level package with an empty `__init__.py` and no documented visibility tier.

## Goals

* Define the three-tier package visibility contract (Tier 1 Core Public APIs, Tier 2 Optional Extra Features, Tier 3 Private Internals).
* Relocate private runtime modules into `sqlalchemy_bigquery._core` without compatibility shims by moving `base.py` (retaining the conditional Alembic block and dropping the legacy `_core.base.dialect` alias) and `parse_url.py`, and renaming `_helpers.py` → `helpers.py`, `_struct.py` → `struct.py`, and `_types.py` → `types.py`.
* State the supported `sqlalchemy_bigquery` import path in docstrings of dialect-defined public exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) without mutating `__module__`, and add one-line internal-only docstrings to all Tier 3 modules.
* Keep `sqlalchemy_bigquery/version.py` at the package root (marked internal only and omitted from public docs, while classifying `sqlalchemy_bigquery.__version__` as Tier 1) so `setup.py` and monorepo [`librarian.yaml`](../../../../librarian.yaml) release automation continue working unchanged.
* Relocate SQLAlchemy compliance test helpers (`provision.py`, `requirements.py`) into `sqlalchemy_bigquery/_core/testing/` without importing `_core.testing` at runtime, updating `setup.cfg` and `.coveragerc` while maintaining 100% branch coverage in `nox -s cover`.
* Mark `third_party/sqlalchemy_bigquery_vendored` Tier 3 private via its `__init__.py` docstring and `__all__ = []` without inlining third-party code.
* Exclude `"tests"` from `extras["all"]` in `setup.py` (retaining `extras["tests"]` through `1.x` for `noxfile.py` and SemVer compatibility), remove the unused `package_dir` key and deprecated `tests_require`, and update the inaccurate `bqstorage` comment.
* Add `tests/unit/test_public_api.py` verifying `sqlalchemy_bigquery.__all__`, top-level module allowlist (`pkgutil.iter_modules`), `GEOGRAPHY` reflection registration, `inspect.getfile()`/`inspect.getsource()`, SQLAlchemy/Alembic registration, non-import of `_core.testing` in a fresh subprocess, and `extras["all"]`/`extras["tests"]` metadata; update all unit, system, and compliance test imports.
* Update companion design documents whose implementation PRs have not yet merged so their referenced module paths point to `sqlalchemy_bigquery/_core/*` and `sqlalchemy_bigquery/_core/testing/*` and their relative imports adjust to `..exceptions` and `.helpers`.

## Non-Goals

* Authoring end-user Sphinx guides (`docs/connection.rst`, `docs/types_and_sql.rst`, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`), revising `README.rst`, fixing `docs/conf.py` / `docs/_templates/layout.html`, or adding `tests/unit/test_doctests.py` — owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md).
* Overwriting `__module__` on re-exported classes and functions (breaks `inspect.getsource()`, IPython `??`, debuggers, and DocFX source metadata; see [Alternative E](#alternative-e-overwrite-__module__-on-relocated-public-exports)).
* Moving `sqlalchemy_bigquery/version.py` out of the package root (read there by `setup.py` and monorepo `librarian.yaml` automation).
* Inlining `third_party/sqlalchemy_bigquery_vendored` into first-party source (kept isolated under `third_party/`).
* Maintaining `1.x` compatibility shims or cross-version `pickle` compatibility for private modules moved into `sqlalchemy_bigquery._core`.
* Promoting internal classes (`SqlalchemyBigqueryImpl`, `BigQueryCompiler`, `BigQueryDDLCompiler`) to Tier 1 or Tier 2 public exports.
* Changing runtime behavior of optional extras (for example, adding a PEP 562 `__getattr__` wrapper that raises `ImportError` with install instructions for `GEOGRAPHY`, tracked under [Future Improvements](#future-improvements), or altering `google-cloud-bigquery`'s `bqstorage` fallback warnings).
* Removing `extras["tests"]` from `setup.py` through `1.x` while `noxfile.py` and test environments depend on `[tests]`.
* Implementing `ParsedURL`, reflection, connection lifecycle, or OAuth scope changes owned by companion designs.

## Critical User Journeys (CUJs)

### CUJ 1: Clear Public Import Paths and Private Boundaries for Developers

* **Given:** A developer installs `sqlalchemy-bigquery` in a Python environment.
* **When:** They inspect the top-level contents of `sqlalchemy_bigquery/` in an IDE or run `help()` on `sqlalchemy_bigquery.BigQueryDialect`, `sqlalchemy_bigquery.SafeCast`, `sqlalchemy_bigquery.safe_cast`, or `sqlalchemy_bigquery.STRUCT`.
* **Then:**
  * Only `sqlalchemy_bigquery/__init__.py`, `sqlalchemy_bigquery/geography.py`, `sqlalchemy_bigquery/version.py` (marked internal only for release tooling), and the private `_core/` subpackage appear at the top level of `sqlalchemy_bigquery/`.
  * Compliance helpers are isolated under `sqlalchemy_bigquery/_core/testing/` and are never imported at runtime.
  * Public export docstrings state the supported `sqlalchemy_bigquery` import path, while `inspect.getfile()` and `inspect.getsource()` continue to work.

### CUJ 2: Installing `sqlalchemy-bigquery[all]` Without Test-Only Dependencies

* **Given:** A Python environment without `pytz` installed.
* **When:** A user runs `pip install "sqlalchemy-bigquery[all]"`.
* **Then:** `pip` installs the core package and Tier 2 optional extras (`geography`, `alembic`, `bqstorage`) without installing test-only `pytz`.

### CUJ 3: Verifying Package Boundaries in CI

* **Given:** A contributor modifies exports, internal modules, or `setup.py` extras.
* **When:** CI executes `nox -s unit`, `nox -s cover`, `nox -s lint`, `nox -s docs`, `nox -s docfx` (Google Cloud's DocFX YAML reference builder), and `nox -s compliance`.
* **Then:**
  * `tests/unit/test_public_api.py` verifies `sqlalchemy_bigquery.__all__`, the top-level module allowlist (`{"geography", "version", "_core"}`), `GEOGRAPHY` reflection mapping, `inspect.getfile()`/`inspect.getsource()`, SQLAlchemy and Alembic registration, non-import of `_core.testing` in a fresh subprocess, and `extras["all"]` / `extras["tests"]` metadata.
  * `nox -s lint` (including `scripts/check_compiler_safety.py`, an AST linter prohibiting unescaped `.value` interpolation in SQLAlchemy compilers), `nox -s docs` (`-W`), `nox -s docfx`, `nox -s compliance` (loading `_core.testing.requirements` and `_core.testing.provision` across `pytest -n 4` workers), and `nox -s cover` (100% branch coverage) all pass.

## Technical Plan (Architecture)

### 1. Three-Tier Visibility Contract

Every package, module, symbol, extra, and dialect entry point belongs to one visibility tier:

| Tier | Scope | Public Docs Presence | Stability and Import Contract |
| :--- | :--- | :--- | :--- |
| **Tier 1: Core Public APIs** | Always-present entries of [`sqlalchemy_bigquery.__all__`](../../sqlalchemy_bigquery/__init__.py) (22 symbols: `__version__`, `BigQueryDialect`, `dialect` alias for `BigQueryDialect` kept for SQLAlchemy's legacy `<module>.dialect` convention, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD = STRUCT`, and 15 upstream SQLAlchemy type aliases: `ARRAY`, `BIGNUMERIC`, `BOOL`, `BOOLEAN`, `BYTES`, `DATE`, `DATETIME`, `FLOAT`, `FLOAT64`, `INT64`, `INTEGER`, `NUMERIC`, `STRING`, `TIME`, `TIMESTAMP`), planned `sqlalchemy_bigquery.exceptions` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`), and SQLAlchemy dialect configuration and SQL constructs (`bigquery://` URLs, `create_engine()` kwargs, `connect_args`, `execution_options(job_config=...)`, `Table(..., bigquery_*)`, `Column(..., comment=...)`, `sqlalchemy.JSON` for DDL/queries, and `func.unnest` once the dialect is loaded). | `README.rst`, User Guide (`connection.rst`, `types_and_sql.rst`), and Core section of `reference.rst` (owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md)). | Supported public API. Callers import public symbols from `sqlalchemy_bigquery` (documented in each dialect-defined export's docstring). `__module__` is left unmodified so `inspect.getsource()` and `docfx_yaml` source metadata keep working, and the 15 upstream SQLAlchemy type aliases retain their original `sqlalchemy.*` `__module__`. |
| **Tier 2: Optional Extra Features** | `[geography]` (`sqlalchemy_bigquery.geography` exporting `GEOGRAPHY`, `WKB`, `WKT`, backed by `GeoAlchemy2` and `shapely`; conditionally appended to `sqlalchemy_bigquery.__all__` when installed), `[alembic]` (auto-registered Alembic dialect implementation and `alter_column` DDL compilers), `[bqstorage]` (optional Storage Read API dependencies used automatically by `google-cloud-bigquery`), and `[all]` (`geography` + `alembic` + `bqstorage`). | Optional Extras summary in `README.rst`, dedicated topic pages (`geography.rst`, `alembic.rst`, `bqstorage.rst`), and Optional section of `reference.rst` (`sqlalchemy_bigquery.geography`) (owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md)). | Supported opt-in features. Runtime behavior is unchanged; `[all]` excludes test-only `"tests"` (`pytz` and redundant `packaging`). |
| **Tier 3: Private Internals** | `sqlalchemy_bigquery._core` (`base`, `parse_url`, `helpers`, `struct`, `types`, and `testing/` holding `provision.py` and `requirements.py`), `sqlalchemy_bigquery/version.py` (at package root for release tooling), `sqlalchemy_bigquery_vendored` (vendored MIT-licensed `PGCompiler.update_from_clause` helper in `third_party/`), and `extras["tests"]` in `setup.py`. | Excluded from Sphinx pages, `reference.rst`, and `README.rst`. Internal modules carry one-line internal-only docstrings. | No backward-compatibility guarantee; subject to change or removal without compatibility shims — except `version.py` (retained at package root for release tooling), `sqlalchemy_bigquery_vendored` (kept isolated under `third_party/`), and `extras["tests"]` (retained through `1.x` for `noxfile.py` and test environments). |

### 2. Package Layout, Module Relocation, and Packaging Mechanics

#### Package Tree Reorganization

```text
BEFORE (1.19.0)                                AFTER
--------------------------------------------   -------------------------------------------------------
sqlalchemy_bigquery/                           sqlalchemy_bigquery/
├── __init__.py       (public root)            ├── __init__.py       (Tier 1 public root)
├── geography.py      (optional public)        ├── geography.py      (Tier 2 public submodule)
├── version.py        (unprefixed)             ├── version.py        (Tier 3, root for librarian.yaml)
├── base.py           (unprefixed, +alembic)   └── _core/            (Tier 3 private internals)
├── parse_url.py      (unprefixed)                 ├── __init__.py   (internal docstring, __all__=[])
├── _helpers.py       (private)                    ├── base.py       (dialect, compilers, SafeCast,
├── _struct.py        (private)                    │                  unnest, conditional alembic)
├── _types.py         (private)                    ├── parse_url.py  (URL parsing)
├── provision.py      (unprefixed test hook)       ├── helpers.py    (client creation & helpers)
└── requirements.py   (unprefixed test hook)       ├── struct.py     (STRUCT type)
                                                   ├── types.py      (type map & reflection helpers)
                                                   └── testing/      (compliance hooks;
                                                       │              never imported at runtime)
                                                       ├── __init__.py
                                                       ├── provision.py
                                                       └── requirements.py

third_party/                                   third_party/
└── sqlalchemy_bigquery_vendored/              └── sqlalchemy_bigquery_vendored/  (Tier 3 private;
                                                                                   docstring + __all__)
```

#### Key Runtime and Packaging Rules

* **Entry points, legacy `dialect`, and optional Alembic hooks:** `setup.py`'s SQLAlchemy entry point (`bigquery = sqlalchemy_bigquery:BigQueryDialect`) stays unchanged. `dialect = BigQueryDialect` is defined solely in `sqlalchemy_bigquery/__init__.py` (dropped from private `_core/base.py`, which has no legacy `<module>.dialect` callers). The conditional Alembic block (`SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`) remains inside `sqlalchemy_bigquery/_core/base.py` rather than a separate module, avoiding extra conditional-import coverage branches. Importing `sqlalchemy_bigquery` imports `_core/base.py`, where subclassing Alembic's `DefaultImpl` with `__dialect__ = "bigquery"` registers the dialect via Alembic's metaclass and attaches `@compiles` DDL hooks on import.
* **Preserving `__module__` and documenting public import paths in docstrings:** Dialect-defined public exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) keep their native `sqlalchemy_bigquery._core.*` `__module__` so `inspect.getfile()`, `inspect.getsource()`, IPython `??`, debuggers, and `docfx_yaml` source-location metadata continue working; the 15 upstream SQLAlchemy type aliases keep their `sqlalchemy.*` `__module__`. Each dialect-defined export's docstring states its supported `from sqlalchemy_bigquery import ...` path, and every Tier 3 module carries a one-line internal-only docstring directing callers to `sqlalchemy_bigquery`.
* **Keeping `version.py` at the package root:** `setup.py` and [`librarian.yaml`](../../../../librarian.yaml) (the Google Cloud monorepo release config for `library_type: INTEGRATION` hand-maintained packages) read `<pkg>/version.py` at the package root. Keeping `version.py` at the package root prevents breaking automated release PRs or causing silent version skew; only `sqlalchemy_bigquery.__version__` is classified as Tier 1.
* **Isolating compliance test helpers under `_core/testing/`:** Placing `provision.py` and `requirements.py` together under `sqlalchemy_bigquery/_core/testing/` removes them from top-level imports and runtime loads while keeping SQLAlchemy's `setup.cfg` `requirement_cls` resolution reliable under `pytest -n 4` (`pytest-xdist`). Neither `__init__.py` nor `_core/base.py` imports `_core/testing/` at runtime. `.coveragerc` omits only `sqlalchemy_bigquery/_core/testing/requirements.py` (keeping `provision.py` covered by unit tests); hand-editing `.coveragerc` will not be overwritten by code generation despite its legacy `synthtool` (Google's legacy template generator) header because `librarian.yaml` configures this package as `library_type: INTEGRATION` (hand-maintained) rather than `GAPIC_AUTO` (auto-generated GAPIC client libraries). `scripts/check_compiler_safety.py` walks `sqlalchemy_bigquery/` recursively and will automatically scan `_core/`.
* **Marking `third_party/sqlalchemy_bigquery_vendored` Tier 3 private:** `third_party/sqlalchemy_bigquery_vendored` remains a separate top-level vendored package in `third_party/` (holding a single MIT-licensed `PGCompiler.update_from_clause` helper) to keep third-party code isolated from first-party source, avoid modifying `MANIFEST.in` and `noxfile.py`, and keep vendored code outside `--cov=sqlalchemy_bigquery` 100% branch coverage. A one-line internal-only docstring and `__all__ = []` are added to its `__init__.py`.
* **Packaging extras and metadata cleanup:** `extras["all"]` is built as the deduplicated, sorted union of Tier 2 optional extras only (`geography`, `alembic`, `bqstorage`), dropping test-only `pytz` and redundant `packaging` (already in `install_requires`) and replacing the unordered `set`. `extras["tests"]` remains in `setup.py` through `1.x` for `noxfile.py` and SemVer compatibility; the unused `"sqlalchemy-bigquery"` `package_dir` key and deprecated `tests_require` are removed, and the inaccurate `bqstorage` comment is replaced.

### 3. Sequencing and Companion Design Alignment

* **Single PR, independent of non-breaking `1.19.x` merge order:** This design ships as a single PR covering the [Detailed Implementation Plan](#detailed-implementation-plan). Because [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), and upstream [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md) are split out, those non-breaking improvements can merge before or after this PR.
* **Interaction with [`documentation-and-doctests.md`](./documentation-and-doctests.md) and [`user-agent-telemetry.md`](./user-agent-telemetry.md):** `tests/unit/test_doctests.py` imports only public `sqlalchemy_bigquery.*` symbols and requires zero updates when modules move into `_core/`. `user-agent-telemetry.md` uses an unconditional absolute import (`from sqlalchemy_bigquery.version import __version__`) that works identically before and after moving `_helpers.py` into `_core/helpers.py`. Public API presentation in Sphinx (`docs/reference.rst`, `docs/conf.py`) and public docstring prose/doctests remain owned by `documentation-and-doctests.md`; `tests/unit/test_public_api.py` does not assert docstring substrings, avoiding cross-PR test fragility.
* **Interaction with [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md):** For any companion design whose implementation PR has not yet merged when this PR merges, update its referenced `sqlalchemy_bigquery/` file paths to `sqlalchemy_bigquery/_core/*` (runtime modules) and `sqlalchemy_bigquery/_core/testing/*` (compliance helpers) and adjust its relative imports to `..exceptions` and `.helpers`, as listed in [Detailed Implementation Plan](#detailed-implementation-plan). `configurable-oauth-scopes.md` already treats `_helpers` as Tier 3 private; [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` is reconciled to drop its `1.x` external-caller compatibility wording for `_helpers.create_bigquery_client()` (retaining it only for internal and `tests/system/test_helpers.py` use until Stage `2`) and to update `tests/unit/test_public_api.py` when adding `"exceptions"` to `sqlalchemy_bigquery.__all__`.

## Alternatives Considered

### Alternative A: Move `sqlalchemy_bigquery/version.py` into `sqlalchemy_bigquery/_core/`

* **Pros:** Leaves only `__init__.py`, `geography.py`, and `_core/` at the package top level.
* **Cons:** `setup.py` reads `sqlalchemy_bigquery/version.py` by file path, and monorepo `librarian.yaml` (`library_type: INTEGRATION`) expects `<pkg>/version.py` across sibling packages (`pandas-gbq`, `bigquery-magics`, `sqlalchemy-spanner`). Moving it risks breaking automated release PRs or causing silent version skew.
* **Reason for Rejection:** Keeping `version.py` at the package root avoids release-automation risk with minimal user-facing impact.

### Alternative B: Use Flat Leading-Underscore Modules (`_base.py`, `_parse_url.py`) Instead of a `_core/` Subpackage

* **Pros:** Avoids creating a nested subpackage and leaves existing `_helpers.py`, `_struct.py`, and `_types.py` paths unchanged.
* **Cons:** Keeps seven private modules (`_base.py`, `_parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`, plus compliance helpers) at the package root alongside public modules, and still breaks undocumented `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery.parse_url` imports.
* **Reason for Rejection:** Grouping private runtime modules under `sqlalchemy_bigquery._core` keeps the package root minimal (`__init__.py`, `geography.py`, `version.py`, `_core/`) and separates runtime internals from `_core/testing/`.

### Alternative C: `1.x` vs. `2.0.0` Breaking-Change Scope and Compatibility Strategy

Considered four variations on timing and compatibility: (1) deferring runtime module relocation to `2.0.0` alongside [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `2` deletions, (2) adding `1.x` `DeprecationWarning` compatibility shims for moved private modules, (3) deferring removal of `"tests"` (`pytz`) from `extras["all"]` to `2.0.0`, and (4) inlining the 6-line MIT-licensed `PGCompiler.update_from_clause` method from `third_party/sqlalchemy_bigquery_vendored` onto `BigQueryCompiler` now in `1.x`.

* **Pros:** Deferring `_core/` relocation or adding `1.x` shims avoids breaking undocumented imports (`sqlalchemy_bigquery.base`, `parse_url`, `_helpers`) and cross-version unpickling of `<= 1.19.0` objects during `1.x`; deferring `extras["all"]` keeps Tier 2 `[all]` strictly backward-compatible until `2.0.0`; inlining `sqlalchemy_bigquery_vendored` removes the second top-level package now.
* **Cons:** Deferring relocation or keeping shims leaves every unprefixed internal module visible in Python and IDE completion throughout `1.x` (and shims add temporary code under 100% branch coverage); deferring `extras["all"]` continues installing test-only `pytz` for every `[all]` user until `2.0.0`; inlining third-party code mixes vendored upstream code into first-party source, pulls it under `--cov=sqlalchemy_bigquery` 100% branch coverage, and forces edits to `MANIFEST.in` and `noxfile.py`.
* **Reason for Rejection:** Tier 3 undocumented modules carry no `1.x` compatibility or cross-version `pickle` contract, so moving all private modules into `_core/` without shims and removing test-only `pytz` from `extras["all"]` now in `1.x` (while keeping `extras["tests"]` for `noxfile.py` and test environments) establishes the package boundary immediately. Vendored code stays isolated under `third_party/sqlalchemy_bigquery_vendored` rather than being inlined.

### Alternative D: Move Compliance Test Helpers (`provision.py`, `requirements.py`) into `tests/`

* **Pros:** Excludes dev-only `sqlalchemy.testing` imports (`pytest`) and compliance dataset-cleanup helpers from PyPI wheels and uses `.coveragerc`'s existing `tests/*` omit rule without editing `.coveragerc`.
* **Cons:** Relies on `tests/` staying importable on `sys.path` across `pytest -n 4` (`pytest-xdist`) workers when `setup.cfg`'s `[sqla_testing]` loads `requirement_cls`, risks pytest import/collection collisions, and does not work if compliance tests run against an installed wheel outside a source checkout.
* **Reason for Rejection:** Placing `provision.py` and `requirements.py` together under `sqlalchemy_bigquery/_core/testing/` avoids `pytest` / `pytest-xdist` import problems while hiding both helpers from top-level imports, runtime loads, and public docs.

### Alternative E: Overwrite `__module__` on Relocated Public Exports

* **Pros:** Makes `obj.__module__` report `"sqlalchemy_bigquery"` in `help()` headers and future `pickle` paths.
* **Cons:** For relocated classes (`BigQueryDialect`, `SafeCast`, `STRUCT`), mutating `__module__` makes `inspect.getfile(cls)` silently return `sqlalchemy_bigquery/__init__.py`, breaks `inspect.getsource(cls)` (`OSError`), breaks IPython `??`, debuggers, and `docfx_yaml`'s `inspect.getsourcefile()` / `inspect.getsourcelines()` source-location metadata (note `docfx_yaml` disconnects `sphinx.ext.viewcode` listeners; function `safe_cast` is unaffected because `inspect` resolves functions via `__code__.co_filename`), and still displays `_core.base` / `_core.struct` inside `help(BigQueryDialect)` (~18 internal compiler/`colspecs` attributes) and `help(STRUCT)` (`STRUCT.Comparator`).
* **Reason for Rejection:** Leaving `__module__` unmodified preserves standard Python introspection and DocFX source metadata (matching SQLAlchemy, where `sqlalchemy.Engine.__module__ == "sqlalchemy.engine.base"` and `sqlalchemy.String.__module__ == "sqlalchemy.sql.sqltypes"`), while docstrings state the supported `sqlalchemy_bigquery` import path.

## Risks and Limits

| Risk / Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Private-import and cross-version `pickle` breakage in `1.x`** | Callers importing `sqlalchemy_bigquery.{base,parse_url,_helpers,_struct,_types,provision,requirements}` or `SqlalchemyBigqueryImpl`, or unpickling objects serialized in `1.19.0` or earlier under old private paths (`STRUCT`, `SafeCast`, `safe_cast`, `BigQueryDialect`, `_CredentialsHidingURL` — the `URL` subclass masking `credentials_base64` on `engine.url` — and the 11 internal `BQ*` `TypeEngine` adapter classes in `base.py`), encounter `ModuleNotFoundError`. | Accepted trade-off for Tier 3 undocumented internals in `1.x`. Publish the migration table from [Release Notes Guidance](#release-notes-guidance) in release notes (keeping `SqlalchemyBigqueryImpl` and compilers Tier 3 private, noting automatic Alembic registration and `@compiles(..., "bigquery")`). |
| **Removing `"tests"` (`pytz` and redundant `packaging`) from `extras["all"]`** | Callers relying on `pip install "sqlalchemy-bigquery[all]"` to install `pytz` will no longer receive it. | Retain `extras["tests"]` through `1.x` for `noxfile.py` and test environments, and advise users in release notes to install `pytz` if needed. |
| **Compliance helpers packaged in wheels under `_core/testing/`** | Production PyPI wheels continue to include `sqlalchemy_bigquery/_core/testing/`, whose top-level imports pull dev-only `sqlalchemy.testing` (requiring `pytest`) and `test_utils.prefixer` (a test-only dependency absent in production) and define compliance dataset-cleanup helpers. Tools that recursively walk and import installed wheel modules (`pkgutil.walk_packages`, PyInstaller, PEX, Nuitka) fail in production with `ModuleNotFoundError: No module named 'pytest'` unless `_core.testing` is excluded. | Accepted trade-off to keep `setup.cfg` `requirement_cls` reliable under `pytest -n 4` (`pytest-xdist`). Enforce in `tests/unit/test_public_api.py` that importing `sqlalchemy_bigquery` never imports `_core.testing` at runtime. |
| **Broken `pytest -n 4` (`pytest-xdist`) `requirement_cls` resolution in compliance tests** | A misconfigured `requirement_cls` path in `setup.cfg` breaks `nox -s compliance` across `pytest-xdist` workers and is not caught by unit tests. | Run live `nox -s compliance` with `GOOGLE_APPLICATION_CREDENTIALS` before merge. |

* **Structural constraints:** `sqlalchemy_bigquery/version.py` remains at the package root for `librarian.yaml` release automation, and `third_party/sqlalchemy_bigquery_vendored/` remains a separate top-level vendored package (marked Tier 3 private).
* **Out-of-scope risk areas:** Runtime scalability impacts do not apply to this static module-reorganization and packaging metadata change; security implications are limited to keeping compliance dataset-cleanup helpers unimported at runtime (verified in `tests/unit/test_public_api.py`).

## Non-Functional Requirements

* **Backward Compatibility, Rollout, and Rollback:**
  * Documented Tier 1 and Tier 2 runtime APIs (`sqlalchemy_bigquery.__all__`, `sqlalchemy_bigquery.geography`, SQLAlchemy `bigquery` entry point, Alembic auto-registration, `inspect.getfile()`/`inspect.getsource()`, and optional extra runtime behavior) remain backward-compatible, with two intentional `1.x` exceptions documented in release notes:
    1. Unpickling objects serialized in `1.19.0` or earlier under removed private module paths raises `ModuleNotFoundError`.
    2. Excluding `"tests"` from `extras["all"]` in `setup.py` removes test-only `pytz` (and redundant `packaging`, which stays in `install_requires`) from `pip install "sqlalchemy-bigquery[all]"`. `extras["tests"]` remains defined in `setup.py` through `1.x`.
  * Before a PyPI release or downstream `_core/` PR merges, rollback is a single-PR `git revert` (once downstream PRs merge against `_core/` or a `1.x` release ships, rollback requires coordinated conflict resolution).
* **Quality, Coverage, and Build Gates:**
  * Maintain 100% branch coverage for `sqlalchemy_bigquery/` (`nox -s cover`, `.coveragerc`: `branch = True`, `fail_under = 100`) across combined Python 3.11 (`sqlalchemy==1.4.41`) and Python 3.15 (`sqlalchemy 2.x`) runs.
  * Maintain zero Sphinx warnings (`nox -s docs` with `-W`) and zero `docfx` build errors (`nox -s docfx`); pass `nox -s lint` (including `scripts/check_compiler_safety.py`), `nox -s lint_setup_py`, `tests/unit/test_public_api.py`, non-editable wheel inspection, and live `nox -s compliance`.

## Additional Resources

* Companion user-agent telemetry design: [`user-agent-telemetry.md`](./user-agent-telemetry.md)
* Companion docs and doctests design: [`documentation-and-doctests.md`](./documentation-and-doctests.md)
* Companion `ParsedURL` refactor design: [`parsed-url-refactor.md`](./parsed-url-refactor.md)
* Companion reflection design: [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md)
* Companion upstream DB-API teardown and lazy `bqstorage` design: [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md)
* Companion lifecycle design: [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)
* Companion OAuth scopes design: [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Contributor design doc index: [`docs/designs/README.md`](./README.md)
* Release configuration and packaging files: [`librarian.yaml`](../../../../librarian.yaml), [`setup.py`](../../setup.py), [`setup.cfg`](../../setup.cfg), [`.coveragerc`](../../.coveragerc), [`noxfile.py`](../../noxfile.py), [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py)

## Future Improvements

* **Install-hint `ImportError` for `[geography]` via PEP 562 `__getattr__`:** Replace the silent omission of `GEOGRAPHY`, `WKB`, and `WKT` from `sqlalchemy_bigquery.__all__` with a module-level `__getattr__` raising an `ImportError` containing `pip install "sqlalchemy-bigquery[geography]"`.
* **BigQuery `JSON` column reflection:** Add `"JSON": sqlalchemy.types.JSON` to `sqlalchemy_bigquery._core.types._type_map` (and evaluate exporting `JSON` in `sqlalchemy_bigquery.__all__`) so reflecting a BigQuery `JSON` column stops emitting `SAWarning` and falling back to `NullType`.
* **Remove `extras["tests"]` from `setup.py` in `2.0.0`:** Move `pytz` into `noxfile.py` and delete `extras["tests"]` from `setup.py` so PyPI metadata contains only user-facing extras.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Execution Phases and Checkpoints (Single PR)

Implement and verify the PR in three incremental phases so each phase leaves the repository buildable and testable:

1. **Phase 1 — Packaging Metadata and Vendored Marker (Items 12–13):** Update `third_party/sqlalchemy_bigquery_vendored/__init__.py` and `setup.py`.
   * *Checkpoint:* Run `nox -s lint lint_setup_py` and build a clean wheel (`rm -rf build /tmp/wheelhouse && python -m pip wheel --no-deps --no-build-isolation -w /tmp/wheelhouse .`) to inspect `*.dist-info/METADATA`.
2. **Phase 2 — `_core/` and `_core/testing/` Relocation, Config, and Tests (Items 1–11, 14–19):** Relocate private runtime modules and compliance helpers, update docstrings, move `dialect = BigQueryDialect` to `__init__.py`, update `setup.cfg` and `.coveragerc`, update all unit/system/compliance tests, and create `tests/unit/test_public_api.py`.
   * *Checkpoint:* Run all Verification Plan gates (`unit-3.11`, `unit-3.15`, `cover`, `lint`, `lint_setup_py`, clean wheel + CUJ 2 / no-extras virtual environment audit, `docs`, `docfx`, `prerelease_deps` confirming `[alembic]` ran, `system-3.12`, and live `compliance`).
3. **Phase 3 — Companion Design Reconciliation and Status Updates (Item 20):** Update companion designs whose implementation PRs have not yet merged, update this document's status, and update `docs/designs/README.md`.
   * *Checkpoint:* Verify all modified relative Markdown links in `docs/designs/` resolve to existing files and `nox -s docs` stays warning-free.

### Target Files to Create/Modify

*(Use the repository's standard MIT copyright header — matching [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) and `setup.py`'s MIT license classifier — on all newly created Python files: Items 1, 7, and 16.)*

#### 1. `sqlalchemy_bigquery/_core/__init__.py` (Create)

* **Type / Scope:** Tier 3 private subpackage marker.
* **Proposed Changes:** Add a one-line internal-only module docstring stating that `sqlalchemy_bigquery._core` is private and not part of the public API, and define `__all__ = []`.

#### 2. `sqlalchemy_bigquery/_core/base.py` (Move from [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) and Modify)

* **Type / Scope:** Tier 3 private core dialect, compilers, `SafeCast`, `safe_cast`, `unnest`, and conditional Alembic hooks.
* **Proposed Changes:**
  * Replace the existing module docstring with a one-line internal-only module docstring noting that callers should import public symbols (`BigQueryDialect`, `SafeCast`, `safe_cast`) from `sqlalchemy_bigquery`.
  * Update docstrings on `BigQueryDialect`, `SafeCast`, and `safe_cast` by adding ``Import from ``sqlalchemy_bigquery`` (``from sqlalchemy_bigquery import <Name>``).`` to each summary/description paragraph *before* any `Args:`, `Returns:`, or `>>>` doctest blocks (leaving existing links in `BigQueryDialect.__doc__` unchanged for `documentation-and-doctests.md`).
  * Update sibling relative imports to `from . import helpers, struct, types` and `from .parse_url import parse_url`, update internal module references (`_helpers.` → `helpers.`, `_struct.` → `struct.`, `_types.` → `types.`), and update the inline `_struct.py` comment in `BigQueryCompiler.visit_json_getitem_op_binary` to `struct.py`.
  * Remove `dialect = BigQueryDialect` from `_core/base.py` (defined solely in `sqlalchemy_bigquery/__init__.py`).
  * Keep the conditional Alembic block (`SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`, with its existing coverage pragma) unchanged in `_core/base.py`.

#### 3. `sqlalchemy_bigquery/_core/parse_url.py` (Move from [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py) and Modify)

* **Type / Scope:** Tier 3 private URL parser.
* **Proposed Changes:** Ensure the module includes a one-line internal-only module docstring (preserving it if the implementation PR for [`parsed-url-refactor.md`](./parsed-url-refactor.md) has already merged). Do not add `__all__ = []` (reserved for Tier 3 `__init__.py` package markers). Keep runtime parsing logic unchanged.

#### 4. `sqlalchemy_bigquery/_core/helpers.py` (Move from [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) and Modify)

* **Type / Scope:** Tier 3 private client-creation and regex helpers.
* **Proposed Changes:**
  * Add a one-line internal-only module docstring.
  * Keep helper signatures and runtime behavior unchanged (if the implementation PR for [`user-agent-telemetry.md`](./user-agent-telemetry.md) has already merged, its absolute `from sqlalchemy_bigquery.version import __version__` import remains valid).

#### 5. `sqlalchemy_bigquery/_core/struct.py` (Move from [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py) and Modify)

* **Type / Scope:** Tier 3 private implementation module for public `STRUCT` / `RECORD` type.
* **Proposed Changes:**
  * Add a one-line internal-only module docstring (`from .base import BigQueryDialect` inside `_get_default_dialect` remains valid inside `_core/`).
  * Update the docstring on `STRUCT` by adding ``Import from ``sqlalchemy_bigquery`` (``from sqlalchemy_bigquery import STRUCT`` or ``RECORD``).`` to the description paragraph *before* any `>>>` doctest blocks (leaving existing links unchanged for `documentation-and-doctests.md`).

#### 6. `sqlalchemy_bigquery/_core/types.py` (Move from [`sqlalchemy_bigquery/_types.py`](../../sqlalchemy_bigquery/_types.py) and Modify)

* **Type / Scope:** Tier 3 private type map and reflection helpers.
* **Proposed Changes:**
  * Add a one-line internal-only module docstring.
  * Update relative imports to `from ..geography import GEOGRAPHY` and `from .struct import STRUCT`, preserving existing coverage pragmas on the optional `geography` `ImportError` and `NameError` guards.

#### 7. `sqlalchemy_bigquery/_core/testing/__init__.py` (Create)

* **Type / Scope:** Tier 3 private compliance test-helper subpackage marker.
* **Proposed Changes:** Add a one-line internal-only module docstring stating that `sqlalchemy_bigquery._core.testing` holds SQLAlchemy compliance test helpers and is never imported at runtime, and define `__all__ = []`.

#### 8. `sqlalchemy_bigquery/_core/testing/provision.py` (Move from [`sqlalchemy_bigquery/provision.py`](../../sqlalchemy_bigquery/provision.py) and Modify)

* **Type / Scope:** Tier 3 private SQLAlchemy compliance dataset provisioning hooks.
* **Proposed Changes:** Add a one-line internal-only module docstring. Keep provisioning logic unchanged.

#### 9. `sqlalchemy_bigquery/_core/testing/requirements.py` (Move from [`sqlalchemy_bigquery/requirements.py`](../../sqlalchemy_bigquery/requirements.py) and Modify)

* **Type / Scope:** Tier 3 private SQLAlchemy compliance capability matrix.
* **Proposed Changes:** Replace the existing module docstring with a one-line internal-only module docstring noting exclusion from runtime use and public docs. Keep requirement properties unchanged.

#### 10. [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify)

* **Type / Scope:** Tier 1 public package root.
* **Proposed Changes:**
  * Update imports (alphabetically ordered for `ruff` import-sorting rule `I`) to `from ._core.base import BigQueryDialect, SafeCast, safe_cast` before `from ._core.types import (...)`; keep `from .version import __version__` and the optional `from .geography import GEOGRAPHY, WKB, WKT` block unchanged.
  * Define `dialect = BigQueryDialect` in `__init__.py`.
  * Keep all 22 core names in `__all__` (including `"dialect"` for `1.x` compatibility and `"RECORD"`, which aliases `STRUCT`), plus appending `"GEOGRAPHY"`, `"WKB"`, `"WKT"` when `[geography]` is installed.
  * Do **not** mutate `__module__` on any exported symbol.

#### 11. [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py) (Modify — remains at package root)

* **Type / Scope:** Tier 3 private release metadata module.
* **Proposed Changes:** Add a one-line internal-only module docstring directing callers to `sqlalchemy_bigquery.__version__`. Keep `__version__` format and file path unchanged for `setup.py` and monorepo `librarian.yaml`.

#### 12. [`third_party/sqlalchemy_bigquery_vendored/__init__.py`](../../third_party/sqlalchemy_bigquery_vendored/__init__.py) (Modify)

* **Type / Scope:** Tier 3 private vendored package marker.
* **Proposed Changes:** Add a one-line internal-only module docstring stating that `sqlalchemy_bigquery_vendored` is private and not part of the public API, and define `__all__ = []`.

#### 13. [`setup.py`](../../setup.py) (Modify)

* **Type / Scope:** Python packaging and extras metadata.
* **Proposed Changes:**
  * Keep `extras["tests"]` defined through `1.x` (marked with an internal-only comment noting `noxfile.py` and SemVer compatibility).
  * Build `extras["all"]` as a deduplicated, sorted list from Tier 2 optional extras only (`geography`, `alembic`, `bqstorage`) using `itertools.chain.from_iterable(...)` (keeping `import itertools` used), dropping test-only `pytz` and redundant `packaging` (already in `install_requires`) and replacing the unordered `set` construction.
  * Replace both lines of the obsolete `"Keep the no-op bqstorage extra"` / `googleapis/python-bigquery#757` comment above `"bqstorage"` with a description of the optional BigQuery Storage Read API dependencies.
  * Remove the unused `"sqlalchemy-bigquery": "sqlalchemy_bigquery"` entry from `package_dir` (leaving `"sqlalchemy_bigquery_vendored": "third_party/sqlalchemy_bigquery_vendored"`) and remove deprecated `tests_require`.
  * Keep `packages` discovery (`setuptools.find_namespace_packages()` for `sqlalchemy_bigquery*` and `setuptools.find_namespace_packages("third_party")` for `sqlalchemy_bigquery_vendored*`) unchanged — it automatically discovers `sqlalchemy_bigquery`, `sqlalchemy_bigquery._core`, `sqlalchemy_bigquery._core.testing`, and `sqlalchemy_bigquery_vendored` (verified in [Verification Plan](#verification-plan)).

#### 14. [`setup.cfg`](../../setup.cfg) (Modify)

* **Type / Scope:** SQLAlchemy compliance runner configuration.
* **Proposed Changes:** Update `[sqla_testing]` `requirement_cls` from `sqlalchemy_bigquery.requirements:Requirements` to `sqlalchemy_bigquery._core.testing.requirements:Requirements`.

#### 15. [`.coveragerc`](../../.coveragerc) (Modify)

* **Type / Scope:** Branch coverage enforcement (`fail_under = 100`).
* **Proposed Changes:** Update both `[run]` and `[report]` `omit` entries from `sqlalchemy_bigquery/requirements.py` to `sqlalchemy_bigquery/_core/testing/requirements.py` (safe against code-generation overwrites despite the legacy `synthtool` header because `librarian.yaml` marks this package `library_type: INTEGRATION`). Keep `_core/testing/provision.py` covered by `tests/unit/test_provision.py`, and keep `*/core/*.py` intact (it omits auto-generated `GAPIC` client `core/` modules and does not match `_core/`).

#### 16. `tests/unit/test_public_api.py` (Create)

* **Type / Scope:** Public API boundary and packaging extras contract tests.
* **Proposed Changes:**
  * Assert `len(sqlalchemy_bigquery.__all__) == len(set(sqlalchemy_bigquery.__all__))` and that `set(sqlalchemy_bigquery.__all__)` equals the 22 Tier 1 core names (`__version__`, `BigQueryDialect`, `dialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`, `ARRAY`, `BIGNUMERIC`, `BOOL`, `BOOLEAN`, `BYTES`, `DATE`, `DATETIME`, `FLOAT`, `FLOAT64`, `INT64`, `INTEGER`, `NUMERIC`, `STRING`, `TIME`, `TIMESTAMP`), plus `{"GEOGRAPHY", "WKB", "WKT"}` when `[geography]` is installed (detected non-circularly via `importlib.util.find_spec("geoalchemy2") is not None and importlib.util.find_spec("shapely") is not None`), and confirm every listed symbol is accessible as an attribute on `sqlalchemy_bigquery`.
  * Assert `__version__` is a `str`, `RECORD is STRUCT`, each of the 15 upstream SQLAlchemy type aliases retains `obj.__module__.startswith("sqlalchemy.")`, and each dialect-defined export (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) retains `obj.__module__.startswith("sqlalchemy_bigquery._core.")` and succeeds under `inspect.getfile(obj)` and `inspect.getsource(obj)`. *(Do not assert docstring substrings here; public docstring prose and doctests are verified by `documentation-and-doctests.md`.)*
  * Assert the positive top-level module allowlist: `{m.name for m in pkgutil.iter_modules(sqlalchemy_bigquery.__path__)} == {"geography", "version", "_core"}` (proving all 7 removed top-level paths are absent and catching any future accidental unprefixed module).
  * Assert `sqlalchemy.dialects.registry.load("bigquery") is BigQueryDialect`, and when `importlib.util.find_spec("alembic") is not None`, assert `alembic.ddl.impl.DefaultImpl.get_by_dialect(BigQueryDialect()) is sqlalchemy_bigquery._core.base.SqlalchemyBigqueryImpl`.
  * When `[geography]` is installed (`find_spec("geoalchemy2")` and `find_spec("shapely")`), assert `sqlalchemy_bigquery._core.types._type_map["GEOGRAPHY"] is sqlalchemy_bigquery.geography.GEOGRAPHY` and `_get_sqla_column_type(bigquery.SchemaField("g", "GEOGRAPHY"))` returns a `GEOGRAPHY` instance (guarding `_core/types.py`'s relative `..geography` import against silent failure under `# pragma: NO COVER`).
  * Run `subprocess.run([sys.executable, "-c", ...], check=True)` importing `sqlalchemy_bigquery` and asserting `not [m for m in sys.modules if m == "sqlalchemy_bigquery._core.testing" or m.startswith("sqlalchemy_bigquery._core.testing.")]`.
  * Assert `requires = importlib.metadata.requires("sqlalchemy-bigquery")` is not `None`; parse with `packaging.requirements.Requirement`, filter each `extra_name` strictly via `req.marker is not None and not req.marker.evaluate({"extra": ""}) and req.marker.evaluate({"extra": extra_name})`, and canonicalize `req.name` via `packaging.utils.canonicalize_name`. Assert that canonicalized requirement names for `"all"` are non-empty, equal the union of those for `"geography"`, `"alembic"`, and `"bqstorage"`, and contain neither `"pytz"` nor `"packaging"`, and that those for `"tests"` equal `{"packaging", "pytz"}`.

#### 17. [`tests/unit/conftest.py`](../../tests/unit/conftest.py) and [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Shared unit test fixtures and fake DB-API.
* **Proposed Changes:** Update imports and `mock.patch` targets from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery._helpers` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.helpers`.

#### 18. Existing Unit Test Import Updates (Modify)

* **Type / Scope:** Unit test suites importing relocated private modules.
* **Proposed Changes:** Update internal module imports, attribute targets, and `mock.patch` paths in:
  * [`tests/unit/test_alembic.py`](../../tests/unit/test_alembic.py): update `sqlalchemy_bigquery.base` imports (`visit_column_name`, `visit_column_type`) to `sqlalchemy_bigquery._core.base`.
  * [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py): update `sqlalchemy_bigquery.base` import (`BigQueryTypeCompiler`) to `sqlalchemy_bigquery._core.base`.
  * [`tests/unit/test_dialect_types.py`](../../tests/unit/test_dialect_types.py): update `importlib.import_module("sqlalchemy_bigquery._types")` to `"sqlalchemy_bigquery._core.types"`.
  * [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py): update `from sqlalchemy_bigquery import _helpers, base` to `from sqlalchemy_bigquery._core import base, helpers` (updating `_helpers` references — including `monkeypatch.setattr(_helpers, ...)` — to `helpers`), and switch the function-local `BigQueryDialect` import to public `from sqlalchemy_bigquery import BigQueryDialect`.
  * [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py): update both `from sqlalchemy_bigquery import _helpers` imports (top-level and inside `module_under_test`) to `from sqlalchemy_bigquery._core import helpers` (updating `_helpers` references to `helpers`).
  * [`tests/unit/test_like_reescape.py`](../../tests/unit/test_like_reescape.py): update `import sqlalchemy_bigquery.base` to `import sqlalchemy_bigquery._core.base` (preserving the module-global `sqlalchemy_bigquery` binding used by `sqlalchemy_bigquery.BigQueryDialect`), and update `sqlalchemy_bigquery.base.` attribute accesses to `sqlalchemy_bigquery._core.base.`.
  * [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py): update both `sqlalchemy_bigquery.parse_url` imports (module-level `parse_url` and function-local `parse_boolean`) to `sqlalchemy_bigquery._core.parse_url`.
  * [`tests/unit/test_provision.py`](../../tests/unit/test_provision.py): update `from sqlalchemy_bigquery import provision` to `from sqlalchemy_bigquery._core.testing import provision`.
  * [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py): update `sqlalchemy_bigquery.base` imports (`BigQueryExecutionContext`) and `@mock.patch("sqlalchemy_bigquery._helpers.create_bigquery_client")` to `sqlalchemy_bigquery._core.base` / `sqlalchemy_bigquery._core.helpers`; update `test_follow_dialect_attribute_convention` to verify only `sqlalchemy_bigquery.dialect is sqlalchemy_bigquery.BigQueryDialect` (removing the `sqlalchemy_bigquery.base` check); and update `monkeypatch.setattr(sqlalchemy_bigquery._helpers, ...)` in `test_setting_user_supplied_client_with_dataset_skips_ambient_adc` to target an imported `sqlalchemy_bigquery._core.helpers`.
  * [`tests/unit/test__types.py`](../../tests/unit/test__types.py): update `sqlalchemy_bigquery._types` to `sqlalchemy_bigquery._core.types`.
  * [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py): update `from sqlalchemy_bigquery import _helpers, base` to `from sqlalchemy_bigquery._core import base, helpers` (updating `_helpers` references — including `mock.patch.object(_helpers, ...)` — to `helpers`).

#### 19. System and Compliance Test Updates (Modify)

* **Type / Scope:** System and SQLAlchemy dialect compliance suites.
* **Proposed Changes:**
  * [`tests/system/test_alembic.py`](../../tests/system/test_alembic.py): remove the redundant import of `SqlalchemyBigqueryImpl` from `sqlalchemy_bigquery.base` and the no-op `op.implementation_for(SqlalchemyBigqueryImpl)` call (which creates and discards a decorator without calling it, while Alembic already registers `SqlalchemyBigqueryImpl` via `DefaultImpl`'s metaclass on import) so the test exercises automatic Alembic registration without private imports.
  * [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py): update `from sqlalchemy_bigquery import _helpers` to `from sqlalchemy_bigquery._core import helpers` and update `return _helpers` to `return helpers`.
  * [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py): update `import sqlalchemy_bigquery.base` and `import sqlalchemy_bigquery.provision` to `import sqlalchemy_bigquery._core.base` and `import sqlalchemy_bigquery._core.testing.provision` (preserving module-global `sqlalchemy_bigquery` for `sqlalchemy_bigquery.BigQueryDialect`), and update `sqlalchemy_bigquery.base.` → `sqlalchemy_bigquery._core.base.` and `sqlalchemy_bigquery.provision.` → `sqlalchemy_bigquery._core.testing.provision.`.

#### 20. Companion Design Reconciliation (Modify companion design docs, this document, and `docs/designs/README.md`)

* **Type / Scope:** Contributor design documentation alignment.
* **Proposed Changes:**
  * For each companion design document in `docs/designs/` whose implementation PR has not yet merged when this PR merges:
    * [`parsed-url-refactor.md`](./parsed-url-refactor.md): update `parse_url.py`, `base.py`, and untouched `_helpers.py` links/paths to `sqlalchemy_bigquery/_core/{parse_url,base,helpers}.py`, update test import references, and remove temporary pre-reorganization module-path notes.
    * [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md): update `base.py` and untouched `parse_url.py` / `_helpers.py` links/paths to `sqlalchemy_bigquery/_core/{base,parse_url,helpers}.py`, and remove temporary pre-reorganization module-path notes.
    * [`user-agent-telemetry.md`](./user-agent-telemetry.md): update `_helpers.py` paths to `sqlalchemy_bigquery/_core/helpers.py`, update `_helpers.sqlalchemy.__version__` to `helpers.sqlalchemy.__version__` in its `tests/unit/test_helpers.py` plan, and remove temporary pre-reorganization module-path notes.
    * [`documentation-and-doctests.md`](./documentation-and-doctests.md): update `base.py`, `_struct.py`, `parse_url.py`, `_helpers.py`, and `_types.py` links/paths to `sqlalchemy_bigquery/_core/{base,struct,parse_url,helpers,types}.py`, update `_helpers.create_bigquery_client()` to `helpers.create_bigquery_client()`, and remove temporary pre-reorganization module-path notes.
    * [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md): update runtime module paths (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`) to `sqlalchemy_bigquery/_core/{base,parse_url,helpers,struct,types}.py` and compliance helper paths (`provision.py`, `requirements.py`) to `sqlalchemy_bigquery/_core/testing/{provision,requirements}.py`; update `_helpers` references and `conftest.py` patch paths (`sqlalchemy_bigquery._helpers.create_bigquery_client` → `sqlalchemy_bigquery._core.helpers.create_bigquery_client`); update relative imports of Tier 1 `sqlalchemy_bigquery.exceptions` from `_core/` to `from ..exceptions`; remove the `1.x` external-caller compatibility wording for `create_bigquery_client()` in Stage `1a` Item 8 (retaining it only for internal and `tests/system/test_helpers.py` use until Stage `2`); note updating `tests/unit/test_public_api.py` in Stage `1a` when adding `"exceptions"` to `sqlalchemy_bigquery.__all__`; and remove temporary pre-reorganization module-path notes.
    * [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md): update `_helpers.py`, `base.py`, and `parse_url.py` paths to `sqlalchemy_bigquery/_core/{helpers,base,parse_url}.py`, update `_helpers` to `helpers`, update `from .exceptions import DefaultScopesFutureWarning` in `_core/base.py` to `from ..exceptions import DefaultScopesFutureWarning`, update unit test import references, and remove its temporary pre-reorganization module-path note.
  * Update this document's header status from `Draft` to `Implemented` and update its status row in [`docs/designs/README.md`](./README.md).

### Release Notes Guidance

Include the following migration table and notes in the PR description for automated release-PR generation (do not hand-edit generated `CHANGELOG.md`):

| Removed Private Path / Symbol | Public Replacement / Action |
| :--- | :--- |
| `sqlalchemy_bigquery.base` | Import `BigQueryDialect`, `SafeCast`, and `safe_cast` from `sqlalchemy_bigquery`; use `@sqlalchemy.ext.compiler.compiles(..., "bigquery")` for custom SQL compilation. |
| `sqlalchemy_bigquery.base.SqlalchemyBigqueryImpl` | Remove explicit import; Alembic registers the BigQuery implementation automatically when `sqlalchemy_bigquery` is imported. |
| `sqlalchemy_bigquery.parse_url` | Use `sqlalchemy.create_engine("bigquery://...")`. |
| `sqlalchemy_bigquery._helpers` | Internal only (no public replacement); use `sqlalchemy.create_engine(...)` or `google.cloud.bigquery.Client`. |
| `sqlalchemy_bigquery._struct` | Import `STRUCT` (or `RECORD`) from `sqlalchemy_bigquery`. |
| `sqlalchemy_bigquery._types` | Import upstream SQLAlchemy type aliases (`INT64`, `STRING`, `ARRAY`, etc.) from `sqlalchemy_bigquery`. |
| `sqlalchemy_bigquery.provision` | Internal compliance test helper only (no public replacement). |
| `sqlalchemy_bigquery.requirements` | Internal compliance test helper only (no public replacement). |

**Additional release notes:**

* `sqlalchemy_bigquery/version.py` stays at the package root for release tooling but is internal only; callers should read `sqlalchemy_bigquery.__version__`.
* Unpickling objects serialized in `1.19.0` or earlier under removed private module paths (`STRUCT`, `SafeCast`, `safe_cast`, `BigQueryDialect`, `_CredentialsHidingURL`, and internal `BQ*` types) raises `ModuleNotFoundError`.
* `pip install "sqlalchemy-bigquery[all]"` no longer installs test-only `pytz`; install `pytz` directly if your code depends on it (`sqlalchemy-bigquery[tests]` remains defined during `1.x` for test environments).

### Unchanged Files and Packages

* [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py) — public Tier 2 submodule; imports no relocated internal modules.
* [`noxfile.py`](../../noxfile.py) — `extras["tests"]` stays defined through `1.x`, and existing sessions cover unit, coverage, lint, docs, `docfx`, system, and compliance checks.
* [`MANIFEST.in`](../../MANIFEST.in) — `setup.py`'s `packages` (`setuptools.find_namespace_packages()`) automatically includes all `.py` files under `sqlalchemy_bigquery/_core/` and `sqlalchemy_bigquery/_core/testing/` in both source distributions (`sdist`) and wheels, while `MANIFEST.in` already recursively includes `third_party/sqlalchemy_bigquery_vendored *` and non-Python data files (`*.json`, `*.proto`, `py.typed`) under `sqlalchemy_bigquery/`.
* [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/conf.py`](../conf.py), and [`docs/_templates/layout.html`](../_templates/layout.html) — owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md).
* [`third_party/sqlalchemy_bigquery_vendored/sqlalchemy/`](../../third_party/sqlalchemy_bigquery_vendored/sqlalchemy/) — vendored upstream code stays unchanged (only `__init__.py` receives an internal-only docstring and `__all__ = []`).
* [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py) — recursively walks `sqlalchemy_bigquery/` and will automatically scan `sqlalchemy_bigquery/_core/` without modification.
* Sibling package `packages/google-cloud-bigquery/` — out of scope for this reorganization.

### Verification Plan

Run all commands from `packages/sqlalchemy-bigquery/`. Prerequisites:

* Python 3.11, 3.12, and 3.15 interpreters available locally (or run via CI).
* `protobuf_implementation='upb'` selects the `upb` protobuf backend parameter defined in `noxfile.py`.
* Live system, `prerelease_deps` system, and compliance sessions require `GOOGLE_APPLICATION_CREDENTIALS` targeting a BigQuery test project.

* **Unit Tests, Public API Contract, and 100% Branch Coverage:**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
  * Confirm all unit tests (including `tests/unit/test_public_api.py`, running with `[geography]` installed via `nox -s unit`) pass and `nox -s cover` reports 100% branch coverage.
* **Linting and Compiler Safety (`nox -s lint` runs `scripts/check_compiler_safety.py`):**
  ```bash
  nox -s lint lint_setup_py
  ```
  * Confirm zero lint, formatting, compiler-safety, or `setup.py` reST errors.
* **Non-Editable Wheel Packaging, CUJ 2, and No-Extras Audit:**
  ```bash
  rm -rf build /tmp/wheelhouse /tmp/venv-all /tmp/venv-core
  python -m pip wheel --no-deps --no-build-isolation -w /tmp/wheelhouse .
  python -m zipfile -l /tmp/wheelhouse/sqlalchemy_bigquery-*.whl
  python -c 'import glob, zipfile; z=zipfile.ZipFile(glob.glob("/tmp/wheelhouse/sqlalchemy_bigquery-*.whl")[0]); print(z.read([n for n in z.namelist() if n.endswith(".dist-info/METADATA")][0]).decode())'
  ```
  * Confirm the wheel includes `sqlalchemy_bigquery/{__init__,geography,version}.py`, `sqlalchemy_bigquery/_core/*.py`, `sqlalchemy_bigquery/_core/testing/*.py`, and `sqlalchemy_bigquery_vendored/`, and excludes removed top-level files (`sqlalchemy_bigquery/{base,parse_url,_helpers,_struct,_types,provision,requirements}.py`).
  * Confirm `*.dist-info/METADATA` lists sorted, deduplicated `Requires-Dist` entries for `extra == "all"` without `pytz` or `packaging` and retains `packaging` and `pytz` under `extra == "tests"`.
  * In a clean virtual environment (`/tmp/venv-all`), install `"/tmp/wheelhouse/sqlalchemy_bigquery-*.whl[all]"` and confirm `pytz` is not installed (CUJ 2).
  * In a clean virtual environment (`/tmp/venv-core`), install the wheel without extras (plus `pytest`) and run `pytest tests/unit/test_public_api.py` to confirm it passes when `[geography]` and `[alembic]` are absent.
* **Sphinx and `docfx` Builds:**
  ```bash
  nox -s docs docfx
  ```
  * Confirm both builds exit `0` with zero Sphinx warnings (`-W`) and zero `docfx` errors.
* **Prerelease Dependencies, System Tests, and Live Compliance Suite:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
  * Because `noxfile.py` omits `"alembic"` from `SYSTEM_TEST_EXTRAS_BY_PYTHON["3.12"]`, `system-3.12` skips `tests/system/test_alembic.py` via `pytest.importorskip("alembic")`. Verify `tests/system/test_alembic.py::test_alembic_scenario` passed (not skipped) under `prerelease_deps` (which installs `.[all, tests]` and runs system tests when `GOOGLE_APPLICATION_CREDENTIALS` is exported) or in a dedicated virtual environment with `.[alembic,tests]` installed.
  * Confirm `nox -s compliance` (`pytest -n 4`) loads `sqlalchemy_bigquery._core.testing.requirements:Requirements` and `sqlalchemy_bigquery._core.testing.provision` across `pytest-xdist` workers without import or teardown errors.
