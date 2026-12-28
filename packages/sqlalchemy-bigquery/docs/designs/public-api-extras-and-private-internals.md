# Public API, Optional Extras, and Private Internals Separation

* **Author:** swast
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** Maintainers and contributors defining which Python modules and packaging extras are stable, optional, or private in `sqlalchemy-bigquery`.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0`, declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Companion designs:** [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md) *(upstream `google-cloud-bigquery`)*, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

--------------------------------------------------------------------------------

## Overview

`sqlalchemy-bigquery` exposes its functionality through SQLAlchemy dialect hooks, Alembic DDL hooks, top-level Python exports, and optional extras (`geography`, `alembic`, `bqstorage`). Today, package layout and packaging metadata blur those boundaries: unprefixed internal modules (`base.py`, `parse_url.py`, `version.py`, `provision.py`, `requirements.py`) sit at the package top level alongside public `geography.py`, `third_party/sqlalchemy_bigquery_vendored` installs as an undocumented top-level package with an empty `__init__.py`, and `setup.py` bundles test-only `"tests"` (installing `pytz` and redundant `packaging`) inside `extras["all"]`.

This design establishes a three-tier package visibility and extras contract and delivers the structural package reorganization as a single PR in `1.x` (while end-user Sphinx guides, `README.rst` revisions, `docs/conf.py` cleanup, and standard doctests ship independently in [`documentation-and-doctests.md`](./documentation-and-doctests.md)):

1. **Tier 1 — Core Public APIs:** Always installed. Includes the 22 always-present entries of `sqlalchemy_bigquery.__all__` (`__version__`, `BigQueryDialect`, legacy `dialect` alias for `BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD` alias for `STRUCT`, and 15 upstream SQLAlchemy type aliases — not their implementation modules), planned `sqlalchemy_bigquery.exceptions` (introduced by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`), and SQLAlchemy dialect surfaces configured without importing `sqlalchemy_bigquery` directly (`bigquery://` URLs, `create_engine()` kwargs, `connect_args`, `execution_options`, `Table(..., bigquery_*)` options, `Column(..., comment=...)`, `sqlalchemy.JSON` for DDL/queries, and `func.unnest`).
2. **Tier 2 — Optional Extra Features:** Opt-in integrations (`geography`, `alembic`, `bqstorage`, and `all`), keeping runtime behavior unchanged while removing test-only `"tests"` (`pytz` and redundant `packaging`) from `extras["all"]`. When `[geography]` is installed, `sqlalchemy_bigquery` also conditionally re-exports `GEOGRAPHY`, `WKB`, and `WKT` in `sqlalchemy_bigquery.__all__`.
3. **Tier 3 — Private Internals:** Excluded from public Sphinx documentation and top-level imports. Private runtime modules (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`) move into `sqlalchemy_bigquery._core` without compatibility shims, while docstrings on dialect-defined public exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) explicitly state their supported `sqlalchemy_bigquery` import path (without mutating `__module__`). `sqlalchemy_bigquery/version.py` stays at the package root for monorepo release tooling (marked internal-only and excluded from public docs). Compliance test helpers (`provision.py`, `requirements.py`) move into `sqlalchemy_bigquery/_core/testing/`. `sqlalchemy_bigquery_vendored` is marked Tier 3 private via its `__init__.py` docstring, and `extras["tests"]` stays defined through `1.x` for `noxfile.py` and SemVer compatibility.

This design is order-independent with the five non-breaking `1.19.x` designs ([`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), and upstream [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md)). Merging it before Lifecycle Stage `1a` avoids rebase churn across larger downstream PRs while keeping non-breaking documentation and bugfix PRs unblocked.

## The Problem

* **Ambiguous top-level module visibility:** Unprefixed internal runtime modules (`base.py`, `parse_url.py`, `version.py`) and compliance test helpers (`provision.py`, `requirements.py`) appear public in Python imports, `help()`, and IDE completion alongside public `geography.py`.
* **Compliance test helpers exposed at the package root:** `provision.py` and `requirements.py` sit directly at the top level of `sqlalchemy_bigquery/` even though they exist only for SQLAlchemy's dialect compliance test suite.
* **`setup.py` extras and metadata defects:** `setup.py` computes `extras["all"]` as an unordered `set` across all keys including `"tests"` (installing test-only `pytz` and redundant `packaging` with `pip install "sqlalchemy-bigquery[all]"`), carries an inaccurate `"no-op bqstorage extra"` comment with an obsolete `#757` link, has a dead `"sqlalchemy-bigquery"` key in `package_dir`, and retains deprecated `tests_require`.
* **Undocumented vendored top-level package:** `third_party/sqlalchemy_bigquery_vendored` (containing a vendored MIT-licensed `PGCompiler.update_from_clause` helper for `BigQueryCompiler`) installs as a second top-level package with an empty `__init__.py` and no documented visibility tier.

## Goals

* Define the three-tier package visibility contract (Tier 1 Core Public APIs, Tier 2 Optional Extra Features, Tier 3 Private Internals).
* Relocate private runtime modules into `sqlalchemy_bigquery._core` without compatibility shims (`base.py` retaining the conditional Alembic block, `parse_url.py`, and dropping leading underscores on `_helpers.py` → `helpers.py`, `_struct.py` → `struct.py`, `_types.py` → `types.py`), and state the intended `sqlalchemy_bigquery` public import path in docstrings of dialect-defined public exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) without mutating `__module__`.
* Keep `sqlalchemy_bigquery/version.py` at the package root (marked internal-only and omitted from public docs, while classifying `sqlalchemy_bigquery.__version__` as Tier 1) so `setup.py` and monorepo `librarian.yaml` release automation continue working unchanged.
* Relocate SQLAlchemy compliance test helpers (`provision.py`, `requirements.py`) into `sqlalchemy_bigquery/_core/testing/` without importing `_core.testing` at runtime, updating `setup.cfg` and `.coveragerc` while maintaining 100% branch coverage in `nox -s cover`.
* Mark `third_party/sqlalchemy_bigquery_vendored` Tier 3 private via its `__init__.py` docstring and `__all__ = []`, exclude `"tests"` from `extras["all"]` in `setup.py` (retaining `extras["tests"]` through `1.x` for `noxfile.py` and SemVer compatibility), remove the dead `package_dir` key and deprecated `tests_require`, and update the inaccurate `bqstorage` comment.
* Add `tests/unit/test_public_api.py` verifying `sqlalchemy_bigquery.__all__` completeness and docstrings, absence of removed top-level private module paths, `_core.testing` non-import in a fresh subprocess, and `extras["all"]` / `extras["tests"]` metadata, and update all unit, system, and compliance test imports.
* Reconcile unmerged companion draft designs by updating referenced module paths to `sqlalchemy_bigquery/_core/*` and adjusting affected relative imports (`..version`, `..exceptions`, `.helpers`).

## Non-Goals

* Authoring end-user Sphinx guides (`docs/connection.rst`, `docs/types_and_sql.rst`, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`), trimming `README.rst`, fixing `docs/conf.py` / `docs/_templates/layout.html`, or adding `tests/unit/test_doctests.py` — owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md).
* Overwriting `__module__` on re-exported classes — mutating `__module__` breaks `inspect.getfile()`/`inspect.getsource()`, IPython `??`, and `sphinx.ext.viewcode` (which `nox -s docfx` hardcodes in `noxfile.py`), while `help(BigQueryDialect)` still displays internal compiler and `colspecs` class references; leaving `__module__` intact matches SQLAlchemy and `google-cloud-bigquery`.
* Moving `sqlalchemy_bigquery/version.py` out of the package root (read there by `setup.py` and monorepo `librarian.yaml` automation).
* Maintaining `1.x` compatibility shims or cross-version `pickle` compatibility for private modules moved into `sqlalchemy_bigquery._core`.
* Promoting internal classes (`SqlalchemyBigqueryImpl`, `BigQueryCompiler`, `BigQueryDDLCompiler`) to Tier 1 or Tier 2 public exports.
* Changing runtime behavior of optional extras (for example, adding a PEP 562 `__getattr__` wrapper that raises `ImportError` with install instructions for `GEOGRAPHY`, or altering `google-cloud-bigquery`'s `bqstorage` fallback warnings).
* Removing `extras["tests"]` from `setup.py` through `1.x` while `noxfile.py` and callers depend on `[tests]`.
* Duplicating `ParsedURL`, reflection, connection lifecycle, or OAuth scope implementation owned by companion designs.

## Critical User Journeys (CUJs)

### CUJ 1: Clear Public Import Paths and Private Boundaries for Developers

* **Given:** A developer installs `sqlalchemy-bigquery` in an IDE or Python REPL.
* **When:** They inspect the top-level contents of `sqlalchemy_bigquery/` or run `help()` on `sqlalchemy_bigquery.BigQueryDialect`, `sqlalchemy_bigquery.SafeCast`, `sqlalchemy_bigquery.safe_cast`, or `sqlalchemy_bigquery.STRUCT`.
* **Then:**
  * Only `sqlalchemy_bigquery/__init__.py`, `sqlalchemy_bigquery/geography.py`, `sqlalchemy_bigquery/version.py` (marked internal-only for release tooling), and the private `_core/` subpackage appear at the top level of `sqlalchemy_bigquery/`.
  * Compliance helpers live under `sqlalchemy_bigquery/_core/testing/` and are never imported at runtime.
  * Public export docstrings explicitly state the supported `sqlalchemy_bigquery` import path, while `inspect.getfile()` and `inspect.getsource()` continue to work.

### CUJ 2: Installing `sqlalchemy-bigquery[all]` Without Test-Only Dependencies

* **Given:** A Python environment without `pytz` installed.
* **When:** A user runs `pip install "sqlalchemy-bigquery[all]"`.
* **Then:** `pip` installs the core package and Tier 2 optional extras (`geography`, `alembic`, `bqstorage`) without installing test-only `pytz`.

### CUJ 3: Verifying Package Boundaries in CI

* **Given:** A contributor modifies exports, internal modules, or `setup.py` extras.
* **When:** CI executes `nox -s unit`, `nox -s cover`, `nox -s lint`, `nox -s docs`, `nox -s docfx`, and `nox -s compliance`.
* **Then:**
  * `tests/unit/test_public_api.py` verifies `sqlalchemy_bigquery.__all__`, public-import docstrings, `ModuleNotFoundError` for removed top-level private paths, fresh-subprocess non-import of `_core.testing`, and `extras["all"]` / `extras["tests"]` metadata.
  * `nox -s lint` (including `scripts/check_compiler_safety.py` scanning `_core/`), `nox -s docs` (`-W`), `nox -s docfx`, `nox -s compliance` (loading `_core.testing.requirements` and `_core.testing.provision` across `pytest -n 4` workers), and `nox -s cover` (100% branch coverage) all pass.

## Technical Plan (Architecture)

### 1. Three-Tier Visibility Contract

Every package, module, symbol, extra, and dialect entry point belongs to one visibility tier:

| Tier | Scope | Public Docs Presence | Stability and Import Contract |
| :--- | :--- | :--- | :--- |
| **Tier 1: Core Public APIs** | Always-present entries of `sqlalchemy_bigquery.__all__` (`__version__`, `BigQueryDialect`, legacy `dialect = BigQueryDialect` kept in `__all__` for SQLAlchemy's legacy `<module>.dialect` convention, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD = STRUCT`, and 15 upstream SQLAlchemy type aliases), planned `sqlalchemy_bigquery.exceptions` (Lifecycle Stage `1a`), and SQLAlchemy dialect surfaces (`bigquery://` URLs, `create_engine()` kwargs, `connect_args`, `execution_options(job_config=...)`, `Table(..., bigquery_*)`, `Column(..., comment=...)`, `sqlalchemy.JSON` for DDL/queries, `func.unnest`). | `README.rst`, User Guide (`connection.rst`, `types_and_sql.rst`), and Core section of `reference.rst` (owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md)). | Supported public API. Callers import public symbols from `sqlalchemy_bigquery` (documented in each dialect-defined export's docstring); `__module__` is left unmodified so `inspect.getsource()` and `sphinx.ext.viewcode` keep working, and the 15 upstream SQLAlchemy type aliases retain their original `sqlalchemy.*` `__module__`. |
| **Tier 2: Optional Extra Features** | `[geography]` (`sqlalchemy_bigquery.geography` exporting `GEOGRAPHY`, `WKB`, `WKT`; conditionally appended to `sqlalchemy_bigquery.__all__` when installed), `[alembic]` (auto-registered Alembic dialect implementation and `alter_column` DDL compilers), `[bqstorage]` (optional Storage Read API dependencies used automatically by `google-cloud-bigquery`), and `[all]` (`geography` + `alembic` + `bqstorage`). | Optional Extras summary in `README.rst`, dedicated topic pages (`geography.rst`, `alembic.rst`, `bqstorage.rst`), and Optional section of `reference.rst` (`sqlalchemy_bigquery.geography`) (owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md)). | Supported opt-in features. Current runtime behavior stays unchanged; `[all]` excludes test-only `"tests"` (`pytz` and redundant `packaging`). |
| **Tier 3: Private Internals** | `sqlalchemy_bigquery._core` (`base`, `parse_url`, `helpers`, `struct`, `types`, and `testing/` holding `provision.py` and `requirements.py`), `sqlalchemy_bigquery/version.py` (at package root for release tooling), `sqlalchemy_bigquery_vendored` (vendored MIT-licensed `PGCompiler.update_from_clause` helper in `third_party/`), and `extras["tests"]` in `setup.py`. | Excluded from Sphinx pages, `reference.rst`, and `README.rst`. Internal modules carry one-line internal-only docstrings. | No backward-compatibility guarantee; subject to change or removal without deprecation shims — except `version.py` (retained at package root for monorepo release tooling) and `extras["tests"]` (retained through `1.x` for `noxfile.py` and SemVer compatibility). |

### 2. Package Layout, Module Relocation, and Packaging Mechanics

#### Package Tree Reorganization

```text
BEFORE (1.19.0)                                AFTER
--------------------------------------------   -------------------------------------------------------
sqlalchemy_bigquery/                           sqlalchemy_bigquery/
├── __init__.py       (public root)            ├── __init__.py       (Tier 1 public root)
├── geography.py      (optional public)        ├── geography.py      (Tier 2 public submodule)
├── version.py        (unprefixed)             ├── version.py        (Tier 3, root for librarian)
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

* **Entry points and optional Alembic hooks:** `setup.py`'s SQLAlchemy entry point (`bigquery = sqlalchemy_bigquery:BigQueryDialect`) stays unchanged, while `dialect = BigQueryDialect` remains on both `sqlalchemy_bigquery` and `_core.base` for SQLAlchemy's legacy `<module>.dialect` convention. The conditional Alembic block (`SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`) remains inside `sqlalchemy_bigquery/_core/base.py` rather than a separate module, avoiding extra conditional-import coverage branches. Importing `sqlalchemy_bigquery` imports `_core/base.py`, where subclassing Alembic's `DefaultImpl` with `__dialect__ = "bigquery"` auto-registers the dialect via Alembic's metaclass and attaches `@compiles` DDL hooks automatically.
* **Preserving `__module__` and documenting public import paths in docstrings:** Dialect-defined public exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) keep their native `sqlalchemy_bigquery._core.*` `__module__` so `inspect.getfile()`, `inspect.getsource()`, debuggers, and `sphinx.ext.viewcode` (used by `nox -s docfx`) continue working, and the 15 upstream SQLAlchemy type aliases keep their `sqlalchemy.*` `__module__`. Instead, each dialect-defined export's docstring explicitly states its supported `from sqlalchemy_bigquery import ...` path, and every Tier 3 module carries a one-line internal-only docstring directing callers to `sqlalchemy_bigquery`.
* **Keeping `version.py` at the package root:** `setup.py` and monorepo `librarian.yaml` (Google Cloud monorepo release automation for `library_type: INTEGRATION` packages) read `<pkg>/version.py` at the package root. Keeping it there avoids release-automation skew while classifying only `sqlalchemy_bigquery.__version__` as Tier 1.
* **Isolating compliance test helpers under `_core/testing/`:** Moving `provision.py` and `requirements.py` together under `sqlalchemy_bigquery/_core/testing/` removes them from top-level imports and runtime loads while keeping SQLAlchemy's `setup.cfg` `requirement_cls` resolution reliable under `pytest -n 4` (`xdist`). Neither `__init__.py` nor `_core/base.py` imports `_core/testing/` at runtime. `.coveragerc` omits only `sqlalchemy_bigquery/_core/testing/requirements.py` (keeping `provision.py` covered by unit tests); editing `.coveragerc` is safe despite its legacy `synthtool` header because `librarian.yaml` configures this package as `library_type: INTEGRATION` rather than `GAPIC_AUTO`. `scripts/check_compiler_safety.py` walks `sqlalchemy_bigquery/` recursively and continues scanning `_core/`.
* **Marking `third_party/sqlalchemy_bigquery_vendored` Tier 3 private:** Remains a separate top-level vendored package in `third_party/` (holding a single MIT-licensed `PGCompiler.update_from_clause` helper) to keep vendored attribution intact, with a one-line internal-only docstring and `__all__ = []` added to its `__init__.py` (outside `--cov=sqlalchemy_bigquery` coverage).
* **Packaging extras and metadata cleanup:** `extras["all"]` is built as the deduplicated, sorted union of Tier 2 optional extras only (`geography`, `alembic`, `bqstorage`), removing test-only `pytz` and redundant `packaging` (already in `install_requires`) and replacing the unordered `set`. `extras["tests"]` remains in `setup.py` through `1.x` for `noxfile.py` and SemVer compatibility, while the dead `"sqlalchemy-bigquery"` `package_dir` key, obsolete `bqstorage` comment, and deprecated `tests_require` are cleaned up.

### 3. Sequencing and Companion Design Alignment

* **Single PR, order-independent with non-breaking `1.19.x` designs:** This design ships as a single PR covering the [Detailed Implementation Plan](#detailed-implementation-plan). Because [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md), [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`documentation-and-doctests.md`](./documentation-and-doctests.md), and upstream [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md) are split out independently, those non-breaking improvements can merge before or after this PR.
* **Interaction with [`documentation-and-doctests.md`](./documentation-and-doctests.md) and [`user-agent-telemetry.md`](./user-agent-telemetry.md):** `tests/unit/test_doctests.py` imports only public `sqlalchemy_bigquery.*` symbols and requires zero updates when `_core/` moves occur. [`user-agent-telemetry.md`](./user-agent-telemetry.md) uses an unconditional absolute import (`from sqlalchemy_bigquery.version import __version__`) that works identically before and after moving `_helpers.py` into `_core/helpers.py`. Public API presentation on Sphinx (`docs/reference.rst` and `docs/conf.py`) remains owned by `documentation-and-doctests.md`, while both designs keep the public-import-path notes intact in docstrings.
* **Interaction with [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md):** Any companion draft design not yet merged when this PR lands has its referenced `sqlalchemy_bigquery/` file paths and relative imports (`..version`, `..exceptions`, `.helpers`) updated to `sqlalchemy_bigquery/_core/*` as listed in [Detailed Implementation Plan](#detailed-implementation-plan). Both companion designs already restrict `1.x` `_helpers` retention to internal use only.

## Alternatives Considered

### Alternative A: Move `sqlalchemy_bigquery/version.py` into `sqlalchemy_bigquery/_core/`

* **Pros:** Leaves only `__init__.py`, `geography.py`, and `_core/` at the package top level.
* **Cons:** `setup.py` reads `sqlalchemy_bigquery/version.py` by file path, and monorepo `librarian.yaml` (`library_type: INTEGRATION`) expects `<pkg>/version.py` across sibling packages (`pandas-gbq`, `bigquery-magics`, `sqlalchemy-spanner`). Moving it risks breaking automated release PRs or causing silent version skew.
* **Reason for Rejection:** Keeping `version.py` at the package root avoids release-automation risk with minimal user-facing impact.

### Alternative B: Use Flat Leading-Underscore Modules (`_base.py`, `_parse_url.py`) Instead of a `_core/` Subpackage

* **Pros:** Avoids creating a nested subpackage and leaves existing `_helpers.py`, `_struct.py`, and `_types.py` paths unchanged.
* **Cons:** Keeps seven private modules (`_base.py`, `_parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`, plus compliance helpers) directly at the package root alongside public modules, and still breaks undocumented `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery.parse_url` imports.
* **Reason for Rejection:** Grouping private runtime modules under `sqlalchemy_bigquery._core` keeps the package root minimal (`__init__.py`, `geography.py`, `version.py`, `_core/`) and cleanly separates runtime internals from `_core/testing/`.

### Alternative C: Defer Runtime Module Relocation to `2.0.0` (Hybrid `1.x` Packaging Cleanup + `2.0.0` Relocation)

* **Pros:** Avoids breaking undocumented downstream imports (`sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`) and `1.19.0` cross-version unpickling of relocated classes during `1.x`, and avoids updating file paths in companion draft designs before [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `2` (`2.0.0`) deletes dead `_helpers.py` / `base.py` code.
* **Cons:** Leaves unprefixed internal modules (`base.py`, `parse_url.py`, `provision.py`, `requirements.py`) visible at the package top level throughout `1.x` and defers establishing the Tier 3 boundary until `2.0.0`.
* **Reason for Rejection:** Private undocumented modules carry no public backward-compatibility or cross-version `pickle` contract. Moving all private modules into `_core/` in `1.x` establishes the physical boundary immediately while keeping non-breaking docs, telemetry, reflection, `ParsedURL`, and upstream DB-API improvements unblocked in independent PRs.

### Alternative D: Move Compliance Test Helpers (`provision.py`, `requirements.py`) into `tests/`

* **Pros:** Excludes test helpers (and dataset-deletion helpers) from PyPI wheels and uses `.coveragerc`'s existing `tests/*` omit rule without editing `.coveragerc`.
* **Cons:** `setup.cfg`'s `[sqla_testing]` `requirement_cls` must resolve reliably across `pytest -n 4` (`xdist`) workers without `sys.path` or duplicate-module import collisions under `tests/`, and splitting `provision.py` from `requirements.py` across two directory trees would still leave `_core/testing/` and `.coveragerc` edits for `requirements.py`.
* **Reason for Rejection:** Placing both `provision.py` and `requirements.py` together under `sqlalchemy_bigquery/_core/testing/` avoids pytest/`xdist` import problems while hiding them from top-level imports, runtime loads, and public docs.

### Alternative E: Add `1.x` Compatibility Re-Export Shims (`DeprecationWarning`) for Moved Private Modules

* **Pros:** Provides a deprecation window for callers importing `sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`, or `sqlalchemy_bigquery._helpers`.
* **Cons:** Leaves every unprefixed internal module visible at the package top level in Python and IDE autocomplete until `2.0.0`, defeating the boundary cleanup while adding temporary code that must maintain 100% branch coverage.
* **Reason for Rejection:** Private internal modules have no backward-compatibility contract; removing old paths and publishing a migration table in release notes establishes the Tier 3 boundary directly.

### Alternative F: Overwrite `__module__ = "sqlalchemy_bigquery"` on Relocated Public Exports

* **Pros:** Makes `cls.__module__` report `"sqlalchemy_bigquery"` in `help()` class headers and future `pickle` paths.
* **Cons:** Breaks `inspect.getfile()` and `inspect.getsource()` (raising `OSError`), breaks IPython `??` and `sphinx.ext.viewcode` (which `nox -s docfx` forces via `noxfile.py`), and still leaks `_core.base` / `_core.struct` inside `help(BigQueryDialect)` (~18 internal compiler/colspec attributes) and `help(STRUCT)` (`STRUCT.Comparator`).
* **Reason for Rejection:** Leaving `__module__` unmodified preserves standard Python introspection and `viewcode` (matching SQLAlchemy and `google-cloud-bigquery`), while explicit docstrings communicate the supported `sqlalchemy_bigquery` import path.

### Alternative G: Keep Sphinx Docs and Doctests Bundled in This Design

* **Pros:** One combined PR sequence for both package layout and documentation.
* **Cons:** Couples non-breaking documentation repairs (broken quickstart, ignored `Column(..., doc=...)`, 404 `geography.html`, missing extras guides) to private-module relocation and `extras["all"]` dependency changes.
* **Reason for Rejection:** Splitting documentation and doctests into [`documentation-and-doctests.md`](./documentation-and-doctests.md) lets non-breaking docs merge independently while this design addresses package-boundary separation.

### Alternative H: Change Optional-Extra Runtime Behavior (PEP 562 `__getattr__` Install-Hint `ImportError` for `GEOGRAPHY`)

* **Pros:** Gives users missing `[geography]` an `ImportError` containing the install command.
* **Cons:** Alters runtime import behavior and expands test/coverage scope beyond module relocation and packaging cleanup.
* **Reason for Rejection:** Out of scope for this design; tracked under Future Improvements.

## Risks and Limits

| Risk / Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Private-import and cross-version `pickle` breakage in `1.x`** | Callers importing `sqlalchemy_bigquery.{base,parse_url,_helpers,_struct,_types,provision,requirements}` or `SqlalchemyBigqueryImpl`, or unpickling `1.19.0` objects serialized under old private paths (`STRUCT`, `SafeCast`, `safe_cast`, `BigQueryDialect`, `_CredentialsHidingURL` — the `URL` subclass masking `credentials_base64` on `engine.url` — and the 11 `BQ*` `TypeEngine` classes), raise `ModuleNotFoundError`. | Accepted trade-off for Tier 3 undocumented internals in `1.x`. Publish the migration table from [Release Notes Guidance](#release-notes-guidance) in release notes (keeping `SqlalchemyBigqueryImpl` and compilers Tier 3 private, noting automatic Alembic registration and `@compiles(..., "bigquery")`). |
| **Removing `"tests"` (`pytz` and redundant `packaging`) from `extras["all"]`** | Callers relying on `pip install "sqlalchemy-bigquery[all]"` to install `pytz` will no longer receive it. | Retain `extras["tests"]` through `1.x` for `noxfile.py` and callers installing `[tests]`, and document the change in release notes. |
| **Compliance helpers packaged in wheels under `_core/testing/`** | Production PyPI wheels continue to include `sqlalchemy_bigquery/_core/testing/` (which imports `sqlalchemy.testing` and `test_utils.prefixer` and defines compliance dataset-cleanup helpers). | Accepted trade-off to keep `setup.cfg` `requirement_cls` reliable under `pytest -n 4` (`xdist`). Enforce in `tests/unit/test_public_api.py` that importing `sqlalchemy_bigquery` never imports `_core.testing` at runtime. |
| **Live `nox -s compliance` (`xdist`) verification of `_core.testing`** | Moving `provision.py` and `requirements.py` under `_core/testing/` changes `setup.cfg`'s `requirement_cls`; `pytest -n 4` worker resolution requires live execution. | Run `nox -s compliance` with `GOOGLE_APPLICATION_CREDENTIALS` before merge. |

* **Structural constraints and N/A areas:** `sqlalchemy_bigquery/version.py` remains at the package root for `librarian.yaml` release automation, and `third_party/sqlalchemy_bigquery_vendored/` remains a separate top-level vendored package (marked Tier 3 private). Security and runtime scalability impacts are not applicable to this static module-reorganization and packaging metadata change.

## Non-Functional Requirements

* **Backward Compatibility, Rollout, and Rollback:**
  * All documented Tier 1 and Tier 2 public APIs (`sqlalchemy_bigquery.__all__`, `sqlalchemy_bigquery.geography`, SQLAlchemy `bigquery` entry point, Alembic auto-registration, `inspect.getsource()`/`inspect.getfile()`, and optional extra runtime behavior) remain backward-compatible.
  * Removing `"tests"` from `extras["all"]` in `setup.py` removes test-only `pytz` (and redundant `packaging`, which stays in `install_requires`) from `pip install "sqlalchemy-bigquery[all]"` (noted in release notes). `extras["tests"]` remains defined in `setup.py` through `1.x`.
  * Rollback is a single-PR `git revert`.
* **Quality, Coverage, and Build Gates:**
  * Maintain 100% branch coverage for `sqlalchemy_bigquery/` (`nox -s cover`, `.coveragerc`: `branch = True`, `fail_under = 100`) across combined Python 3.11 (`sqlalchemy==1.4.41`) and Python 3.15 (`sqlalchemy 2.x`) runs.
  * Maintain zero Sphinx warnings (`nox -s docs` with `-W`) and zero `docfx` build errors (`nox -s docfx`); pass `nox -s lint` (including `scripts/check_compiler_safety.py`), `nox -s lint_setup_py`, `tests/unit/test_public_api.py`, non-editable wheel inspection, and live `nox -s compliance`.

## Additional Resources

* Companion docs and telemetry designs: [`documentation-and-doctests.md`](./documentation-and-doctests.md), [`user-agent-telemetry.md`](./user-agent-telemetry.md)
* Companion `ParsedURL` refactor design: [`parsed-url-refactor.md`](./parsed-url-refactor.md)
* Companion reflection design: [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md)
* Companion upstream DB-API teardown and lazy `bqstorage` design: [`dbapi-teardown-and-lazy-bqstorage.md`](./dbapi-teardown-and-lazy-bqstorage.md)
* Companion lifecycle design: [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)
* Companion OAuth scopes design: [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Contributor design doc index: [`docs/designs/README.md`](./README.md)
* Package entry points, extras, and config: [`setup.py`](../../setup.py), [`setup.cfg`](../../setup.cfg), [`.coveragerc`](../../.coveragerc), [`noxfile.py`](../../noxfile.py), [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py)

## Future Improvements

* **Install-hint `ImportError` for `[geography]` via PEP 562 `__getattr__`:** Replace the silent omission of `GEOGRAPHY`, `WKB`, and `WKT` from `sqlalchemy_bigquery.__all__` with a module-level `__getattr__` raising an `ImportError` containing `pip install "sqlalchemy-bigquery[geography]"`.
* **BigQuery `JSON` column reflection:** Add `"JSON": sqlalchemy.types.JSON` to `sqlalchemy_bigquery._core.types._type_map` (and evaluate exporting `JSON` in `sqlalchemy_bigquery.__all__`) so reflecting a BigQuery `JSON` column stops emitting `SAWarning` and falling back to `NullType`.
* **Inline vendored `update_from_clause` and drop `sqlalchemy_bigquery_vendored` in `2.0.0`:** Replace the second top-level `third_party/sqlalchemy_bigquery_vendored` package with the 6-line MIT-attributed `update_from_clause` method directly on `BigQueryCompiler`.
* **Remove `extras["tests"]` from `setup.py` in `2.0.0`:** Move `pytz` directly into `noxfile.py` and delete `extras["tests"]` from `setup.py` so PyPI metadata contains only user-facing extras.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify (Single PR)

#### 1. [`sqlalchemy_bigquery/_core/__init__.py`](../../sqlalchemy_bigquery/_core/__init__.py) (Create)

* **Type / Scope:** Tier 3 private subpackage marker.
* **Proposed Changes:** Add a one-line internal-only module docstring stating that `sqlalchemy_bigquery._core` is private and not part of the public API, and define `__all__ = []`.

#### 2. [`sqlalchemy_bigquery/_core/base.py`](../../sqlalchemy_bigquery/_core/base.py) (Move from `sqlalchemy_bigquery/base.py` and Modify)

* **Type / Scope:** Tier 3 private core dialect, compilers, `SafeCast`, `safe_cast`, `unnest`, and conditional Alembic hooks.
* **Proposed Changes:**
  * Replace the existing module docstring (`base.py:21`) with a one-line internal-only docstring noting that callers should import public symbols (`BigQueryDialect`, `SafeCast`, `safe_cast`) from `sqlalchemy_bigquery`.
  * Update docstrings on `BigQueryDialect`, `SafeCast`, and `safe_cast` so each explicitly states its intended public import path (`from sqlalchemy_bigquery import ...`).
  * Update sibling relative imports to `from . import helpers, struct, types` and `from .parse_url import parse_url`, update internal module references (`_helpers.` → `helpers.`, `_struct.` → `struct.`, `_types.` → `types.`), and update the inline `_struct.py` comment (`base.py:261`) to `struct.py`.
  * Keep the 40-line conditional Alembic block (`base.py:1882-1921`, `SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`, with its existing coverage pragma) unchanged in `_core/base.py`.

#### 3. [`sqlalchemy_bigquery/_core/parse_url.py`](../../sqlalchemy_bigquery/_core/parse_url.py) (Move from `sqlalchemy_bigquery/parse_url.py` and Modify)

* **Type / Scope:** Tier 3 private URL parser.
* **Proposed Changes:** Ensure the module includes a one-line internal-only docstring and `__all__ = []` (preserving them if [`parsed-url-refactor.md`](./parsed-url-refactor.md) has already merged). Keep runtime parsing logic unchanged.

#### 4. [`sqlalchemy_bigquery/_core/helpers.py`](../../sqlalchemy_bigquery/_core/helpers.py) (Move from `sqlalchemy_bigquery/_helpers.py` and Modify)

* **Type / Scope:** Tier 3 private client-creation and regex helpers.
* **Proposed Changes:**
  * Add a one-line internal-only module docstring (if [`user-agent-telemetry.md`](./user-agent-telemetry.md) has already merged, its absolute `from sqlalchemy_bigquery.version import __version__` import continues working unchanged).
  * Keep helper signatures and runtime behavior unchanged.

#### 5. [`sqlalchemy_bigquery/_core/struct.py`](../../sqlalchemy_bigquery/_core/struct.py) (Move from `sqlalchemy_bigquery/_struct.py` and Modify)

* **Type / Scope:** Tier 3 private implementation module for public `STRUCT` / `RECORD` type.
* **Proposed Changes:**
  * Add a one-line internal-only module docstring (`from .base import BigQueryDialect` stays valid inside `_core/`).
  * Update `STRUCT.__doc__` so it explicitly states the intended public import path (`from sqlalchemy_bigquery import STRUCT` / `RECORD`).

#### 6. [`sqlalchemy_bigquery/_core/types.py`](../../sqlalchemy_bigquery/_core/types.py) (Move from `sqlalchemy_bigquery/_types.py` and Modify)

* **Type / Scope:** Tier 3 private type map and reflection helpers.
* **Proposed Changes:**
  * Add a one-line internal-only module docstring.
  * Update relative imports to `from ..geography import GEOGRAPHY` and `from .struct import STRUCT`, preserving existing coverage pragmas on the optional `geography` `ImportError` and `NameError` guards.

#### 7. [`sqlalchemy_bigquery/_core/testing/__init__.py`](../../sqlalchemy_bigquery/_core/testing/__init__.py) (Create)

* **Type / Scope:** Tier 3 private compliance test-helper subpackage marker.
* **Proposed Changes:** Add a one-line internal-only module docstring stating that `_core.testing` holds SQLAlchemy compliance test helpers and is never imported at runtime, and define `__all__ = []`.

#### 8. [`sqlalchemy_bigquery/_core/testing/provision.py`](../../sqlalchemy_bigquery/_core/testing/provision.py) (Move from `sqlalchemy_bigquery/provision.py` and Modify)

* **Type / Scope:** Tier 3 private SQLAlchemy compliance dataset provisioning hooks.
* **Proposed Changes:** Add a one-line internal-only module docstring. Keep provisioning logic unchanged.

#### 9. [`sqlalchemy_bigquery/_core/testing/requirements.py`](../../sqlalchemy_bigquery/_core/testing/requirements.py) (Move from `sqlalchemy_bigquery/requirements.py` and Modify)

* **Type / Scope:** Tier 3 private SQLAlchemy compliance capability matrix.
* **Proposed Changes:** Replace the existing module docstring (`requirements.py:19-23`) with a one-line internal-only docstring noting exclusion from runtime use and public docs. Keep requirement properties unchanged.

#### 10. [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify)

* **Type / Scope:** Tier 1 public package root.
* **Proposed Changes:**
  * Update imports (alphabetically ordered for `ruff` `I`) to `from ._core.base import BigQueryDialect, SafeCast, dialect, safe_cast` before `from ._core.types import (...)`; keep `from .version import __version__` and the conditional `from .geography import GEOGRAPHY, WKB, WKT` unchanged.
  * Keep all 22 core names in `__all__` (including `"dialect"` for `1.x` compatibility and `"RECORD"`, which aliases `STRUCT`), plus the conditional `"GEOGRAPHY"`, `"WKB"`, `"WKT"` extension when `[geography]` is installed.
  * Do **not** mutate `__module__` on any exported symbol.

#### 11. [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py) (Modify — remains at package root)

* **Type / Scope:** Tier 3 release metadata module.
* **Proposed Changes:** Add a one-line internal-only module docstring directing callers to `sqlalchemy_bigquery.__version__`. Keep `__version__` format and file path untouched for `setup.py` and monorepo `librarian.yaml`.

#### 12. [`third_party/sqlalchemy_bigquery_vendored/__init__.py`](../../third_party/sqlalchemy_bigquery_vendored/__init__.py) (Modify)

* **Type / Scope:** Tier 3 private vendored package marker.
* **Proposed Changes:** Add a one-line internal-only module docstring stating that `sqlalchemy_bigquery_vendored` is private and not part of the public API, and define `__all__ = []`.

#### 13. [`setup.py`](../../setup.py) (Modify)

* **Type / Scope:** Python packaging and extras metadata.
* **Proposed Changes:**
  * Keep `extras["tests"]` defined through `1.x` (marked with an internal-only comment noting `noxfile.py` and SemVer compatibility).
  * Build `extras["all"]` as a deduplicated, sorted list from Tier 2 optional extras only (`geography`, `alembic`, `bqstorage`), dropping test-only `pytz` and redundant `packaging` (already in `install_requires`) and eliminating unordered `set` metadata.
  * Replace both lines of the obsolete `"Keep the no-op bqstorage extra"` / `#757` comment (`setup.py:52-53`) with a description of the optional BigQuery Storage Read API dependencies.
  * Remove the dead `"sqlalchemy-bigquery": "sqlalchemy_bigquery"` entry from `package_dir` (leaving `"sqlalchemy_bigquery_vendored": "third_party/sqlalchemy_bigquery_vendored"`) and remove deprecated `tests_require`.
  * Keep `packages` discovery (`setuptools.find_namespace_packages()`) unchanged — it automatically discovers `sqlalchemy_bigquery`, `sqlalchemy_bigquery._core`, `sqlalchemy_bigquery._core.testing`, and `sqlalchemy_bigquery_vendored` (verified via non-editable wheel inspection in [Verification Plan](#verification-plan)).

#### 14. [`setup.cfg`](../../setup.cfg) (Modify)

* **Type / Scope:** SQLAlchemy compliance runner configuration.
* **Proposed Changes:** Update `[sqla_testing]` `requirement_cls` from `sqlalchemy_bigquery.requirements:Requirements` to `sqlalchemy_bigquery._core.testing.requirements:Requirements`.

#### 15. [`.coveragerc`](../../.coveragerc) (Modify)

* **Type / Scope:** Branch coverage enforcement (`fail_under = 100`).
* **Proposed Changes:** Update both `[run]` and `[report]` `omit` entries from `sqlalchemy_bigquery/requirements.py` to `sqlalchemy_bigquery/_core/testing/requirements.py` (safe despite the legacy `synthtool` header because `librarian.yaml` marks this package `library_type: INTEGRATION`). Keep `_core/testing/provision.py` covered by `tests/unit/test_provision.py`, and keep `*/core/*.py` intact (it omits standard GAPIC/client `core/` modules and does not match `_core/`).

#### 16. [`tests/unit/test_public_api.py`](../../tests/unit/test_public_api.py) (Create)

* **Type / Scope:** Public API boundary and packaging extras contract tests.
* **Proposed Changes:**
  * Verify `sqlalchemy_bigquery.__all__` equals the exact expected Tier 1 core set (`__version__`, `BigQueryDialect`, `dialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`, and the 15 upstream SQLAlchemy type aliases), plus `GEOGRAPHY`, `WKB`, `WKT` when `[geography]` is installed, and confirm every listed symbol resolves on `sqlalchemy_bigquery`.
  * Assert `__version__` is a `str`, `dialect is BigQueryDialect`, `RECORD is STRUCT`, the 15 upstream SQLAlchemy type aliases retain `__module__.startswith("sqlalchemy.")` (verifying upstream classes were not mutated), and dialect-defined public exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`) have docstrings referencing `sqlalchemy_bigquery`.
  * Assert `importlib.import_module` raises `ModuleNotFoundError` for all 7 removed top-level paths (`sqlalchemy_bigquery.base`, `parse_url`, `_helpers`, `_struct`, `_types`, `provision`, `requirements`).
  * Verify in a fresh Python subprocess that importing `sqlalchemy_bigquery` does not load any `sqlalchemy_bigquery._core.testing` module into `sys.modules`.
  * Parse `importlib.metadata.requires("sqlalchemy-bigquery")` with `packaging.requirements.Requirement` (evaluating markers for each extra and canonicalizing `req.name` via `packaging.utils.canonicalize_name`), asserting dynamically that `extra == "all"` equals the union of `{geography, alembic, bqstorage}` requirements (excluding `pytz` and `packaging`) and that `extra == "tests"` equals `{"packaging", "pytz"}`.

#### 17. [`tests/unit/conftest.py`](../../tests/unit/conftest.py) and [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Shared unit test fixtures and fake DB-API.
* **Proposed Changes:** Update imports and `mock.patch` targets from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery._helpers` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.helpers`.

#### 18. Existing Unit Test Import Updates (Modify)

* **Type / Scope:** Unit test suites importing relocated private modules.
* **Proposed Changes:** Update internal module imports, attribute targets, and `mock.patch` paths in:
  * [`tests/unit/test_alembic.py`](../../tests/unit/test_alembic.py): update `sqlalchemy_bigquery.base` imports to `sqlalchemy_bigquery._core.base`.
  * [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py): update `sqlalchemy_bigquery.base` import to `sqlalchemy_bigquery._core.base`.
  * [`tests/unit/test_dialect_types.py`](../../tests/unit/test_dialect_types.py): update `importlib.import_module("sqlalchemy_bigquery._types")` to `"sqlalchemy_bigquery._core.types"`.
  * [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py): update `from sqlalchemy_bigquery import _helpers, base` (line 26) to `from sqlalchemy_bigquery._core import base, helpers` (updating `_helpers.` references to `helpers.`), and switch line 84's `BigQueryDialect` import to public `from sqlalchemy_bigquery import BigQueryDialect`.
  * [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py): update both `from sqlalchemy_bigquery import _helpers` imports (lines 16 and 32) to `from sqlalchemy_bigquery._core import helpers` (updating `_helpers` references accordingly).
  * [`tests/unit/test_like_reescape.py`](../../tests/unit/test_like_reescape.py): update `import sqlalchemy_bigquery.base` (line 31) to dotted `import sqlalchemy_bigquery._core.base` (preserving the module-global `sqlalchemy_bigquery` binding used by `sqlalchemy_bigquery.BigQueryDialect`, or explicitly adding `import sqlalchemy_bigquery`), and update `sqlalchemy_bigquery.base.` attribute accesses to `sqlalchemy_bigquery._core.base.`.
  * [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py): update both `sqlalchemy_bigquery.parse_url` imports (module-level line 26 and function-local line 270) to `sqlalchemy_bigquery._core.parse_url`.
  * [`tests/unit/test_provision.py`](../../tests/unit/test_provision.py): update `from sqlalchemy_bigquery import provision` to `from sqlalchemy_bigquery._core.testing import provision`.
  * [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py): update `sqlalchemy_bigquery.base` imports and `@mock.patch("sqlalchemy_bigquery._helpers.create_bigquery_client")` to `_core.base` / `_core.helpers`, update `test_follow_dialect_attribute_convention` (lines 190–193) to verify `sqlalchemy_bigquery.dialect` and `sqlalchemy_bigquery._core.base.dialect`, and update `monkeypatch.setattr(sqlalchemy_bigquery._helpers, ...)` (line 381) to target explicitly imported `sqlalchemy_bigquery._core.helpers`.
  * [`tests/unit/test__types.py`](../../tests/unit/test__types.py): update `sqlalchemy_bigquery._types` to `sqlalchemy_bigquery._core.types`.
  * [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py): update `from sqlalchemy_bigquery import _helpers, base` (line 18) to `from sqlalchemy_bigquery._core import base, helpers` (updating `_helpers.` references to `helpers.`).

#### 19. System and Compliance Test Updates (Modify)

* **Type / Scope:** System and SQLAlchemy dialect compliance suites.
* **Proposed Changes:**
  * [`tests/system/test_alembic.py`](../../tests/system/test_alembic.py): remove the redundant import of `SqlalchemyBigqueryImpl` from `sqlalchemy_bigquery.base` and the no-op `op.implementation_for(SqlalchemyBigqueryImpl)` call so the test exercises automatic Alembic registration without private imports.
  * [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py): update `from sqlalchemy_bigquery import _helpers` (line 18) to `from sqlalchemy_bigquery._core import helpers` (updating `_helpers.` references to `helpers.`).
  * [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py): update `import sqlalchemy_bigquery.base` and `import sqlalchemy_bigquery.provision` (lines 34–35) to dotted `import sqlalchemy_bigquery._core.base` and `import sqlalchemy_bigquery._core.testing.provision` (preserving module-global `sqlalchemy_bigquery` for `sqlalchemy_bigquery.BigQueryDialect`), and update attribute references accordingly.

#### 20. Companion Design Reconciliation (Modify unmerged companion drafts, this doc, and `docs/designs/README.md`)

* **Type / Scope:** Contributor design documentation alignment.
* **Proposed Changes:** For each unmerged companion draft in `docs/designs/` when this PR lands:
  * [`parsed-url-refactor.md`](./parsed-url-refactor.md): update `parse_url.py` / `base.py` paths to `sqlalchemy_bigquery/_core/{parse_url,base}.py`, update test import references, and remove pre-merge path-coordination callouts.
  * [`live-client-reflection-and-config-coercion.md`](./live-client-reflection-and-config-coercion.md): update `base.py` paths to `sqlalchemy_bigquery/_core/base.py` and remove pre-merge path-coordination callouts.
  * [`user-agent-telemetry.md`](./user-agent-telemetry.md): update `_helpers.py` path to `sqlalchemy_bigquery/_core/helpers.py` (its absolute `from sqlalchemy_bigquery.version import __version__` import stays valid).
  * [`documentation-and-doctests.md`](./documentation-and-doctests.md): update `base.py` and `_struct.py` paths to `sqlalchemy_bigquery/_core/{base,struct}.py`.
  * [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md): update tracked module paths (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`, `provision.py`, `requirements.py`) to `sqlalchemy_bigquery/_core/*`, update `_helpers.` references to `helpers.`, and update relative imports of Tier 1 `sqlalchemy_bigquery.exceptions` from `_core/` to `from ..exceptions`.
  * [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md): update `_helpers.py`, `base.py`, and `parse_url.py` paths to `sqlalchemy_bigquery/_core/{helpers,base,parse_url}.py`, update `_helpers.` to `helpers.`, update `from .exceptions import DefaultScopesFutureWarning` in `_core/base.py` to `from ..exceptions import DefaultScopesFutureWarning`, and update unit-test import references.
  * Update this document's status from `Draft` to `Implemented` here and in [`docs/designs/README.md`](./README.md).

### Release Notes Guidance

Include the following migration table and notes in the PR description for automated release-PR generation (do not hand-edit generated `CHANGELOG.md`):

| Removed Private Path / Symbol | Public Replacement / Action |
| :--- | :--- |
| `sqlalchemy_bigquery.base` | Import `BigQueryDialect`, `SafeCast`, and `safe_cast` from `sqlalchemy_bigquery`; use `@sqlalchemy.ext.compiler.compiles(..., "bigquery")` for custom SQL compilation. |
| `sqlalchemy_bigquery.base.SqlalchemyBigqueryImpl` | Remove explicit import; Alembic registers the BigQuery implementation automatically when `sqlalchemy_bigquery` is imported. |
| `sqlalchemy_bigquery.parse_url` | Use `sqlalchemy.create_engine("bigquery://...")`. |
| `sqlalchemy_bigquery._helpers` | Internal only (no public replacement); use `sqlalchemy.create_engine(...)` or `google.cloud.bigquery.Client`. |
| `sqlalchemy_bigquery._struct` | Import `STRUCT` (or `RECORD`) from `sqlalchemy_bigquery`. |
| `sqlalchemy_bigquery._types` | Import BigQuery SQL type aliases directly from `sqlalchemy_bigquery`. |
| `sqlalchemy_bigquery.provision` | Internal compliance test helper only (no public replacement). |
| `sqlalchemy_bigquery.requirements` | Internal compliance test helper only (no public replacement). |

* **Additional release notes:**
  * `sqlalchemy_bigquery/version.py` stays at the package root for release tooling but is internal-only; callers should read `sqlalchemy_bigquery.__version__`.
  * Unpickling `1.19.0` objects serialized under removed private module paths (`STRUCT`, `SafeCast`, `safe_cast`, `BigQueryDialect`, `_CredentialsHidingURL`, and internal `BQ*` types) raises `ModuleNotFoundError`.
  * `pip install "sqlalchemy-bigquery[all]"` no longer installs test-only `pytz` (use `sqlalchemy-bigquery[tests]` if needed in `1.x`).

### Explicitly Untouched Files and Packages

* [`noxfile.py`](../../noxfile.py) — `extras["tests"]` stays defined through `1.x`, and existing sessions cover unit, coverage, lint, docs, docfx, system, and compliance checks.
* [`MANIFEST.in`](../../MANIFEST.in) — sdist inclusion rules already cover `sqlalchemy_bigquery/` and `third_party/` recursively.
* [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/conf.py`](../conf.py), and [`docs/_templates/layout.html`](../_templates/layout.html) — owned by [`documentation-and-doctests.md`](./documentation-and-doctests.md).
* [`third_party/sqlalchemy_bigquery_vendored/sqlalchemy/`](../../third_party/sqlalchemy_bigquery_vendored/sqlalchemy/) — vendored upstream code stays unchanged (only `__init__.py` receives an internal-only docstring and `__all__ = []`).
* [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py) — recursively walks `sqlalchemy_bigquery/` and already scans `sqlalchemy_bigquery/_core/`.
* Sibling package `packages/google-cloud-bigquery/` — outside this package-local reorganization.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/` (requires Python 3.11, 3.12, and 3.15 locally or via CI; `protobuf_implementation='upb'` selects the upb protobuf backend parameter defined in `noxfile.py`; live system/compliance sessions require `GOOGLE_APPLICATION_CREDENTIALS` targeting a BigQuery test project):

* **Unit Tests, Public API Contract, and 100% Branch Coverage:**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting and Compiler Safety (`nox -s lint` runs `scripts/check_compiler_safety.py`):**
  ```bash
  nox -s lint lint_setup_py
  ```
* **Non-Editable Wheel Packaging Audit:**
  ```bash
  python -m pip wheel --no-deps --no-build-isolation -w /tmp/wheelhouse .
  python -m zipfile -l /tmp/wheelhouse/sqlalchemy_bigquery-*.whl
  ```
  Confirm the wheel includes `sqlalchemy_bigquery/_core/*.py`, `sqlalchemy_bigquery/_core/testing/*.py`, and `sqlalchemy_bigquery_vendored/`, and excludes removed top-level files (`sqlalchemy_bigquery/{base,parse_url,_helpers,_struct,_types,provision,requirements}.py`).
* **Sphinx (`-W`) and `docfx` (Google Cloud DocFX YAML reference builder) Builds:**
  ```bash
  nox -s docs docfx
  ```
  Confirm both builds exit `0` with zero Sphinx warnings (`-W`) and zero `docfx` errors.
* **Prerelease Dependencies, System Tests, and Live Compliance Suite:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
  * Because `noxfile.py` omits `"alembic"` from `SYSTEM_TEST_EXTRAS_BY_PYTHON["3.12"]`, `system-3.12` skips `tests/system/test_alembic.py` via `pytest.importorskip("alembic")`; explicitly verify `tests/system/test_alembic.py::test_alembic_scenario` passed (not skipped) under `prerelease_deps` with `GOOGLE_APPLICATION_CREDENTIALS` exported (or in a dedicated venv installing `.[alembic,tests]`).
  * Confirm `nox -s compliance` (`pytest -n 4`) loads `sqlalchemy_bigquery._core.testing.requirements:Requirements` and `sqlalchemy_bigquery._core.testing.provision` across `xdist` workers without import or teardown errors.
