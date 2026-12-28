# Public API, Optional Extras, and Private Internals Separation

* **Author:** swast
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** End users adopting `sqlalchemy-bigquery` through SQLAlchemy and Alembic, plus contributors and maintainers defining what APIs are stable, optional, or internal.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0`, declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Companion designs:** [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

--------------------------------------------------------------------------------

## Overview

`sqlalchemy-bigquery` exposes its features through SQLAlchemy dialect hooks, Alembic DDL hooks, top-level Python exports, and optional extras (`geography`, `alembic`, `bqstorage`). Today, package layout and documentation blur those boundaries: internal modules and compliance test helpers lack leading underscores at the package top level, `docs/reference.rst` omits every core export while documenting only the optional `geography` extra, and `README.rst` ships broken SQLAlchemy 1.x examples alongside stale links.

This design establishes a three-tier API and documentation model ordered by user visibility in docs:

1. **Tier 1 — Core Public APIs:** Always installed and documented first. Includes `sqlalchemy_bigquery.__all__` (`BigQueryDialect`, `__version__`, `safe_cast`, `SafeCast`, `STRUCT`, `RECORD`, and BigQuery SQL type aliases—not their underlying implementation modules), explicitly documented core public submodules (such as planned `sqlalchemy_bigquery.exceptions`, whose retired `1.x` warning classes remain inert through `2.x` and are removed in `3.0.0` per [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)), and non-import SQLAlchemy dialect surfaces (`bigquery://` URLs, `create_engine()` keyword arguments—converging on SQLAlchemy-layer `arraysize` and `list_tables_page_size` as Stage `1c` moves client/auth options to flat `connect_args` and prefixed URL keys—`connect_args`, `execution_options`, `Table(..., bigquery_*)` options, and `func.unnest`).
2. **Tier 2 — Optional Extra Features:** Opt-in user-facing integrations (`geography` including the public `sqlalchemy_bigquery.geography` submodule, `alembic` including supported Alembic operations, `bqstorage`, and `all`), documented symmetrically across `README.rst` and Sphinx guides with shell-quoted install commands, usage examples, required GCP APIs/permissions, and exact existing runtime behavior (without changing runtime behavior).
3. **Tier 3 — Private Internals:** Excluded entirely from public Sphinx documentation. Undocumented private runtime modules (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`) move upfront into a private `sqlalchemy_bigquery._core` subpackage without compatibility shims; `sqlalchemy_bigquery/version.py` stays at the package root for monorepo release tooling (excluded from public docs); compliance test helpers (`provision.py`, `requirements.py`) move into `sqlalchemy_bigquery/_core/testing/`; `sqlalchemy_bigquery_vendored` is classified as private; and internal `"tests"` is removed from `extras["all"]` in `setup.py`.

This design owns the package-wide public API, module visibility, and optional extras policy explicitly deferred by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md). Because no pull requests have opened yet for the companion lifecycle or OAuth scope designs, Phase 1 lands the `_core/` reorganization, packaging cleanup, Sphinx documentation architecture, and initial split doctests upfront, followed by a targeted Phase 2 update once flat `connect_args` and zero-I/O lazy `create_engine()` land in Lifecycle Stage `1c`.

## The Problem

Users and maintainers face five concrete problems with the current package and documentation surface:

* **Ambiguous module visibility and packaging:** Unprefixed modules (`base.py`, `parse_url.py`, `version.py`, `provision.py`, `requirements.py`) appear public in Python imports and IDE completion even though they are internal implementation files or compliance test harnesses; `third_party/sqlalchemy_bigquery_vendored` installs as an unclassified second top-level package; and `setup.py` bundles test-only `"tests"` (pulling `pytz`) inside `extras["all"]`.
* **Inverted and incomplete API reference:** `docs/reference.rst` (12 lines) documents only `sqlalchemy_bigquery.geography` and omits every core export in `sqlalchemy_bigquery.__all__`. Meanwhile, core non-import dialect surfaces—`create_engine()` kwargs (`billing_project_id`, `client_options`, `credentials_base64`), `connect_args` (`bqstorage_client`, `prefer_bqstorage_client`), `execution_options(job_config=...)`, `Table(..., bigquery_*)` constraints, `STRUCT` constructor/access syntax, `func.unnest` (and its import-order precondition), `BIGNUMERIC`'s precision/scale compilation rule, `sqlalchemy.JSON` behavior, and unsupported SQLAlchemy features (constraints, indexes, transactions, async engines)—are either partially hidden or undocumented.
* **Broken quickstart, inaccurate instructions, and link rot:** `README.rst` and its copy `docs/README.rst` open with a quickstart snippet (`MetaData(bind=engine)`, `autoload=True`, `select([...])`, `from_obj=table().scalar()`) that fails on SQLAlchemy 2.0 and raises `TypeError` even on SQLAlchemy 1.4. `README.rst` also instructs users to document columns with `Column(..., doc=...)`, which `BigQueryDDLCompiler` silently ignores (it reads `column.comment`), links "Enable the BigQuery Storage API" to `bigquery.googleapis.com` instead of `bigquerystorage.googleapis.com`, and points to deprecated `readthedocs.io` and `googlecloudplatform.github.io` URLs. Docstrings in `geography.py` and `_struct.py` point to nonexistent `geography.html` and `struct.html` pages (`GEOGRAPHY.__doc__` also has a `column(GEOGRAPHY)` typo), `BigQueryDialect.__doc__` points end users to an excluded GitHub-only design doc path, `docs/index.rst` lacks a top-level heading, `docs/conf.py` sets `__version__ = ""` and stale `github_repo = "python-bigquery-sqlalchemy"`, and `docs/_templates/layout.html` displays a 2020 Python 2 EOL banner.
* **Inconsistent and incomplete optional-extra documentation:** `[geography]` is absent from `README.rst` and has no user guide; `[alembic]` is absent from `README.rst`, lacks install commands and `alembic.ini`/`env.py` setup in `docs/alembic.rst`, omits `new_column_name` support in `alter_column`, and contains typos (`shemas`, `constrains`); `[bqstorage]` uses unquoted `pip install` syntax that fails in `zsh`, carries a false "no-op" comment in `setup.py`, and omits its automatic runtime behavior (`prefer_bqstorage_client=True`, per-connection `UserWarning` REST fallback, and multi-page destination-table streaming rules). Users also get no warning of what happens when an optional extra is absent (bare `ImportError` / `ModuleNotFoundError` / `NullType` reflection fallback).
* **Unverified documentation examples:** Neither `nox -s unit` nor `nox -s docs` runs doctests, allowing quickstart and docstring examples to break silently across the supported SQLAlchemy range (`sqlalchemy>=1.4.41,<3.0.0`).

## Goals

* Define and document an explicit three-tier API contract ordered by user visibility (Tier 1 Core Public APIs, Tier 2 Optional Extra Features, Tier 3 Private Internals) across `README.rst` and Sphinx documentation.
* **Phase 1 (Immediate, before lifecycle/OAuth PRs open):**
  * Relocate undocumented private runtime modules into `sqlalchemy_bigquery._core` without compatibility shims—dropping redundant leading underscores inside `_core/` (`base.py`, `parse_url.py`, `_helpers.py` → `helpers.py`, `_struct.py` → `struct.py`, `_types.py` → `types.py`, and splitting optional Alembic hooks into `alembic.py`)—and set `__module__ = "sqlalchemy_bigquery"` on all re-exported public classes and functions so `_core` never leaks into Sphinx HTML, `help()`, or future `pickle` paths.
  * Keep `sqlalchemy_bigquery/version.py` at the package root (marked internal-only and omitted from public docs, while exposing `sqlalchemy_bigquery.__version__` as public) so `setup.py` and monorepo `librarian` release tooling remain unaffected.
  * Move compliance test helpers (`provision.py`, `requirements.py`) into `sqlalchemy_bigquery/_core/testing/`, updating `setup.cfg`, `.coveragerc` (`omit = sqlalchemy_bigquery/_core/testing/requirements.py`), and test imports while keeping them unimported at runtime and maintaining 100% branch coverage in `nox -s cover`.
  * Classify `sqlalchemy_bigquery_vendored` as Tier 3 private internal, remove `"tests"` from a deterministic sorted `extras["all"]` in `setup.py` (retaining `extras["tests"]` internally for `noxfile.py`), fix the stale `bqstorage` comment and `package_dir` typo, and remove deprecated `tests_require`.
  * Modernize `README.rst` and `docs/README.rst` (applying the SQLAlchemy 1.4/2.x quickstart and link fixes if Phase 1 lands ahead of Lifecycle Stage `1b`, replacing `Column(..., doc=...)` with `comment=`, adding the quoted Optional Extras install summary including `[all]`, and linking into Sphinx guides) with a unit test enforcing regular-file (`100644`) byte-for-byte parity (complementing Stage `1b`'s `scripts/check_readme_parity.py` lint check) and pure `docutils` compatibility (`nox -s lint_setup_py`).
  * Build modular Sphinx guides (`connection.rst`, `types_and_sql.rst`, `extras.rst`, `geography.rst`, `alembic.rst`, `bqstorage.rst`) and a curated `docs/reference.rst` (`BigQueryDialect` with `:no-members:`, `safe_cast`/`SafeCast`, `STRUCT`, `__version__`, BigQuery type-mapping table covering `BIGNUMERIC` and `sqlalchemy.JSON`, and `sqlalchemy_bigquery.geography` as the single canonical Geography reference), fixing `docs/index.rst`, `docs/conf.py`, `docs/_templates/layout.html`, and broken docstrings.
  * Add `tests/unit/test_doctests.py` executing offline SQL/DDL compilation doctests (using `BigQueryDialect()` initially) and basic `fauxdbi`-backed execution doctests across SQLAlchemy 1.4.41 and 2.x, plus automated verification checks ensuring `nox -s docs` (`-W`), `nox -s docfx` (build passes), `nox -s lint_setup_py`, and zero `_core` references in built Sphinx HTML.
  * Update file path references in draft `docs/designs/engine-and-connection-lifecycle.md` and `docs/designs/configurable-oauth-scopes.md` to match the new `_core/` module locations, register this design in `docs/designs/README.md`, and align `configurable-oauth-scopes.md` with `engine-and-connection-lifecycle.md` §6 / Stage 2 Item 23 so retired `1.x` warning classes in `sqlalchemy_bigquery.exceptions` remain inert through `2.x` and are removed in `3.0.0`.
* **Phase 2 (Follow-up, after Lifecycle Stage `1c` merges):**
  * Update `docs/connection.rst` (complementing Stage `1c`'s `README.rst` rewrite) for curated flat `connect_args` (46 keyword-only / 49 total `dbapi.connect()` parameters including lazy `credentials_path` and `credentials_info`), 1:1 scalar URL parameters (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, 5 `?client_options_<field>=`, and 31 `?default_query_job_config_<field>=`), bare `"bigquery://"` + `connect_args={"client": ...}` with live-client reflection, cross-project billing recipes, pre-scoped `connect_args={"credentials": shared_creds}` pooling guidance, `_CredentialsHidingURL` masking of `client_options_api_key`, and deprecation notes for the 6 legacy `BigQueryDialect.__init__` kwargs and 11 legacy unprefixed URL keys.
  * Upgrade offline compilation doctests to call zero-I/O `create_engine("bigquery://...")` directly, update `tests/unit/test_doctests.py`'s `fauxdbi` fixture to drop the removed `_core.helpers.create_bigquery_client` patch (matching Stage `1c`'s updated 49-parameter `fauxdbi.Connection`), and ensure `sqlalchemy_bigquery.exceptions` (with its `2.x` inert retention / `3.0.0` removal contract) is verified under Tier 1 in `docs/reference.rst`.

## Non-Goals

* Moving `sqlalchemy_bigquery/version.py` out of the package root (required at package root by `setup.py` and monorepo `librarian` automation).
* Maintaining `1.x` backward-compatibility shims for undocumented private modules (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`).
* Designing documentation architecture around `docfx`-specific rendering quirks beyond keeping `nox -s docfx` building without errors (the project plans to migrate away from `docfx`).
* Changing runtime behavior of optional extras (for example, adding PEP 562 `__getattr__` install-hint `ImportError` wrappers for `GEOGRAPHY` or altering `google-cloud-bigquery`'s `bqstorage` fallback warnings).
* Documenting Tier 3 private internals in public Sphinx pages.
* Extending `fauxdbi` into a full BigQuery SQL emulator for `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, or `FROM UNNEST(...)` execution.
* Duplicating engine/connection lifecycle implementation owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (upstream `google-cloud-bigquery 3.48.0` flat `dbapi.connect()`, `ParsedURL`, `_LegacyInitConfig`, live-client reflection, `sqlalchemy_bigquery.exceptions` warning classes, and Stage `1c` `fauxdbi.Connection` expansion) or OAuth scope semantics owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* Removing `extras["tests"]` from `setup.py` while `noxfile.py` depends on it.

## Open Questions

* **Question 1 (Live compliance verification after moving `provision.py` and `requirements.py`):** Inspection confirmed `packages/sqlalchemy-bigquery` has no `owlbot.py`/`.owlbot.yaml` (it is listed as a non-generated package in the monorepo), so `.coveragerc` can be edited directly. Live verification that `setup.cfg`'s `[sqla_testing] requirement_cls=sqlalchemy_bigquery._core.testing.requirements:Requirements` resolves across `pytest -n 4` (`xdist`) workers in `nox -s compliance` must be executed during implementation.

## Critical User Journeys (CUJs)

### CUJ 1: Adopting `sqlalchemy-bigquery` via Core SQLAlchemy APIs (Tier 1)

* **Given:** A Python developer installs `pip install sqlalchemy-bigquery` on SQLAlchemy 1.4.41 or 2.x and consults PyPI (`README.rst`) or the Sphinx docs.
* **When:** The developer follows the quickstart to create an engine with `sqlalchemy.create_engine("bigquery://...")`, defines tables with `Table(..., bigquery_*)` options and `Column(..., comment=...)`, uses `STRUCT`, `safe_cast`, `func.unnest`, or `BIGNUMERIC`, and checks the API reference for supported Python imports.
* **Then:**
  * The quickstart runs without syntax or SQLAlchemy-version errors on both SQLAlchemy 1.4.41 and 2.x.
  * The user finds every `bigquery://` URL parameter, `create_engine()` kwarg, `connect_args` option, `execution_options(job_config=...)`, `Table` option, BigQuery type rule (including `BIGNUMERIC` precision/scale and `sqlalchemy.JSON`), and unsupported SQLAlchemy feature in dedicated guide pages.
  * The API reference presents `BigQueryDialect` as a brief entry-point summary redirecting to `create_engine()` (without dumping ~20 internal SQLAlchemy hooks), shows public `sqlalchemy_bigquery.*` import paths with zero `_core` references, and contains no dead links.

### CUJ 2: Installing and Troubleshooting Optional Extras (Tier 2)

* **Given:** A developer wants BigQuery `GEOGRAPHY` support, Alembic schema migrations, BigQuery Storage Read API throughput, or all optional features (`[all]`).
* **When:** The developer reads the Optional Extras section in `README.rst` or the corresponding Sphinx extra page (`geography.rst`, `alembic.rst`, `bqstorage.rst`, `extras.rst`), installs with a shell-quoted command (`pip install "sqlalchemy-bigquery[<extra>]"`), or hits an error/warning when an extra is not installed.
* **Then:**
  * Installing `sqlalchemy-bigquery[all]` installs only user-facing extras (`geography`, `alembic`, `bqstorage`) without pulling test-only `pytz`.
  * Each extra page documents exact install commands, minimal setup/usage (canonical `sqlalchemy_bigquery.geography` imports, `alembic.ini`/`env.py` and supported operations including `new_column_name`, automatic `bqstorage` activation and `connect_args`), required GCP APIs/permissions, and current failure or fallback behavior when the extra is absent.

### CUJ 3: Enforcing the Private Boundary for Maintainers and IDE Users (Tier 3)

* **Given:** A developer explores `sqlalchemy_bigquery` in an IDE, runs `help(sqlalchemy_bigquery.BigQueryDialect)`, or inspects the installed package layout.
* **When:** They inspect available top-level modules or public doc pages.
* **Then:**
  * Only public entry points (`sqlalchemy_bigquery`, `sqlalchemy_bigquery.geography`, plus internal-marked `version.py` retained for release tooling) appear at package top level; all private runtime modules live under `sqlalchemy_bigquery._core` and compliance test helpers (`provision.py`, `requirements.py`) live under `sqlalchemy_bigquery/_core/testing/` without being imported at runtime.
  * `help()` and rendered Sphinx HTML show `sqlalchemy_bigquery` (never `sqlalchemy_bigquery._core.*`) as the module path for all re-exported public classes and functions.

### CUJ 4: Verifying Docs and Examples Automatically in CI

* **Given:** A contributor modifies dialect behavior, docstrings, `README.rst`, or Sphinx documentation pages and runs the package's test and doc suites.
* **When:** CI runs `nox -s unit`, `nox -s cover`, `nox -s lint_setup_py`, `nox -s docs`, and `nox -s docfx`.
* **Then:**
  * `tests/unit/test_doctests.py` executes offline BigQuery SQL compilation doctests and invisible-`fauxdbi` basic execution doctests across Python 3.11–3.15 (SQLAlchemy 1.4.41 and 2.x), asserting `attempted > 0` and `failed == 0`.
  * A unit test confirms `README.rst` and `docs/README.rst` remain byte-identical, and `nox -s lint_setup_py` confirms valid `docutils` reST for PyPI.
  * `nox -s docs` (`-W`) and `nox -s docfx` succeed, `nox -s cover` maintains 100% branch coverage, and a doc check verifies zero `_core` references leak into built Sphinx HTML.

## Technical Plan (Architecture)

### 1. Three-Tier Visibility Contract

Every package, module, symbol, extra, and dialect entry point belongs to exactly one visibility tier:

| Tier | Scope | Public Docs Presence | Stability & Import Contract |
| :--- | :--- | :--- | :--- |
| **Tier 1: Core Public APIs** | `sqlalchemy_bigquery.__all__` (`__version__`, `BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`, and BigQuery SQL type aliases; legacy `dialect` kept unpromoted for SQLAlchemy loader compatibility), planned `sqlalchemy_bigquery.exceptions` (introduced in Lifecycle Stage `1c`, with retired `1.x` warning classes retained inert through `2.x` and removed in `3.0.0`), and non-import SQLAlchemy surfaces (`bigquery://` URLs, SQLAlchemy-layer `create_engine()` kwargs `arraysize` / `list_tables_page_size` plus legacy `1.x` dialect kwargs until `2.0.0`, flat `connect_args`, `execution_options(job_config=...)`, `Table(..., bigquery_*)` options, `Column(..., comment=...)`, `sqlalchemy.JSON`, `func.unnest`). | Primary landing page (`README.rst`), User Guide (`connection.rst`, `types_and_sql.rst`), and Core section of `reference.rst`. | Supported public API. Public classes and functions imported from `sqlalchemy_bigquery` report `__module__ == "sqlalchemy_bigquery"`. |
| **Tier 2: Optional Extra Features** | `[geography]` (`sqlalchemy_bigquery.geography` exporting `GEOGRAPHY`, `WKB`, `WKT`; conditional top-level re-exports retained for compatibility), `[alembic]` (auto-registered Alembic dialect implementation and `alter_column` DDL compilers), `[bqstorage]` (optional Storage Read API dependencies used automatically by `google-cloud-bigquery`), and `[all]` (`geography` + `alembic` + `bqstorage`). | Optional Extras summary in `README.rst`, hub (`extras.rst`), dedicated topic pages (`geography.rst`, `alembic.rst`, `bqstorage.rst`), and Optional section of `reference.rst` (`sqlalchemy_bigquery.geography`). | Supported opt-in features. Existing runtime behavior stays unchanged; docs state exact install commands, GCP API prerequisites, and missing-extra failure/fallback behavior. |
| **Tier 3: Private Internals** | `sqlalchemy_bigquery._core` (`base`, `parse_url`, `helpers`, `struct`, `types`, `alembic`, and `testing/` holding `provision.py` and `requirements.py`), `sqlalchemy_bigquery/version.py` (kept at package root for release tooling), `sqlalchemy_bigquery_vendored` (`third_party/`), and `extras["tests"]` in `setup.py`. | Excluded from all Sphinx pages, `reference.rst`, and `README.rst`. Internal modules carry one-line internal-only docstrings. | No backward-compatibility guarantee; subject to change or removal without deprecation shims. |

### 2. Package Layout, Module Relocation, and Packaging Mechanics

#### Package and Test Tree Reorganization

```text
BEFORE (1.19.0)                                AFTER (Phase 1)
-----------------------------------------      -----------------------------------------------
sqlalchemy_bigquery/                           sqlalchemy_bigquery/
├── __init__.py       (public root)            ├── __init__.py       (Tier 1 public root)
├── geography.py      (optional public)        ├── geography.py      (Tier 2 public submodule)
├── version.py        (unprefixed)             ├── version.py        (Tier 3, root for librarian)
├── base.py           (unprefixed, +alembic)   └── _core/            (Tier 3 private internals)
├── parse_url.py      (unprefixed)                 ├── __init__.py   (internal docstring only)
├── _helpers.py       (private)                    ├── base.py       (dialect, compilers, SafeCast, unnest)
├── _struct.py        (private)                    ├── alembic.py    (optional Alembic impl & @compiles)
├── _types.py         (private)                    ├── parse_url.py  (URL parsing)
├── provision.py      (unprefixed test hook)       ├── helpers.py    (client creation & helpers)
└── requirements.py   (unprefixed test hook)       ├── struct.py     (STRUCT type)
                                                   ├── types.py      (type map & reflection helpers)
third_party/                                       └── testing/      (compliance hooks, never imported at runtime)
└── sqlalchemy_bigquery_vendored/                      ├── __init__.py
                                                       ├── provision.py
                                                       └── requirements.py
                                               third_party/
                                               └── sqlalchemy_bigquery_vendored/  (Tier 3 private)
```

#### Key Runtime and Packaging Rules

* **Preserving entry points and import-time hooks:**
  * `setup.py`'s SQLAlchemy entry point stays unchanged (`bigquery = sqlalchemy_bigquery:BigQueryDialect`).
  * `sqlalchemy_bigquery/__init__.py` imports `BigQueryDialect`, `SafeCast`, `dialect`, and `safe_cast` from `._core.base`, BigQuery types from `._core.types`, `__version__` from `.version`, and conditionally imports `GEOGRAPHY`, `WKB`, `WKT` from `.geography` (preserving current runtime behavior unchanged).
  * `sqlalchemy_bigquery/_core/types.py` updates its relative imports to `from .struct import STRUCT` and `from ..geography import GEOGRAPHY`.
  * `sqlalchemy_bigquery/_core/alembic.py` holds `SqlalchemyBigqueryImpl`, `visit_column_name`, and `visit_column_type` (using standard Python 3 absolute `import alembic`, which resolves to the third-party `alembic` package rather than the sibling module). `sqlalchemy_bigquery/_core/base.py` conditionally imports `from . import alembic as _alembic` inside `try ... except ImportError` at module load so Alembic registration behaves identically whether loaded via `sqlalchemy_bigquery` or `_core.base`.
* **Normalizing `__module__` without mutating upstream SQLAlchemy classes:**
  * Moving dialect-defined objects into `_core/` sets their default `__module__` to `sqlalchemy_bigquery._core.base` or `sqlalchemy_bigquery._core.struct`, which leaks `_core` into Sphinx `autodoc`, `help()`, and `pickle`.
  * In `sqlalchemy_bigquery/__init__.py` (or on definition), set `__module__ = "sqlalchemy_bigquery"` **only** on dialect-defined public exports: `BigQueryDialect`, `SafeCast`, `safe_cast`, and `STRUCT`.
  * **Guardrail:** Never modify `__module__` on the 15 upstream `sqlalchemy.types.*` aliases (`ARRAY`, `BIGNUMERIC`, `BOOL`, `BOOLEAN`, `BYTES`, `DATE`, `DATETIME`, `FLOAT`, `FLOAT64`, `INT64`, `INTEGER`, `NUMERIC`, `STRING`, `TIME`, `TIMESTAMP`); mutating those class objects would corrupt SQLAlchemy's own types globally.
  * Internal classes not in `__all__` (such as `_CredentialsHidingURL`) keep their `_core.base` module path; `_CredentialsHidingURL.__reduce__` continues to round-trip pickling within the new layout.
* **Keeping `version.py` at the package root:** `setup.py` continues reading `sqlalchemy_bigquery/version.py` directly, matching sibling `INTEGRATION` packages managed by monorepo `librarian.yaml`. `version.py` gets a one-line internal module docstring and stays absent from Sphinx docs; only `sqlalchemy_bigquery.__version__` is documented as Tier 1 public API.
* **Isolating compliance test helpers under `_core/testing/`:** Moving `provision.py` and `requirements.py` into `sqlalchemy_bigquery/_core/testing/` (discovered automatically by `setuptools.find_namespace_packages()`) keeps them out of top-level imports and public docs while avoiding pytest duplicate-module and `sys.path` issues under `pytest -n 4` (`xdist`), matching how SQLAlchemy packages `sqlalchemy.testing`. Neither `__init__.py` nor `_core/base.py` imports `_core/testing/` at runtime. Update `setup.cfg` to `requirement_cls=sqlalchemy_bigquery._core.testing.requirements:Requirements`, update `.coveragerc`'s `[run]` and `[report]` `omit` entries from `sqlalchemy_bigquery/requirements.py` to `sqlalchemy_bigquery/_core/testing/requirements.py` (while `tests/unit/test_provision.py` continues covering `_core/testing/provision.py`), and update imports in `tests/sqlalchemy_dialect_compliance/conftest.py` and `tests/unit/test_provision.py`. `scripts/check_compiler_safety.py` walks `sqlalchemy_bigquery/` recursively and automatically continues scanning `_core/`.
* **`setup.py` extras and metadata hygiene:**
  * Build `extras["all"]` as a deterministic `sorted(set(...))` from only the Tier 2 public extras (`geography`, `alembic`, `bqstorage`), excluding `"tests"`.
  * Keep `extras["tests"]` defined (marked internal via comment) because `noxfile.py` installs `[tests]` across unit, system, compliance, and prerelease sessions.
  * Replace the inaccurate `"no-op bqstorage extra"` comment with an accurate description of the optional Storage Read API dependencies, fix the `package_dir` key typo (`"sqlalchemy-bigquery"` → `"sqlalchemy_bigquery"`), and remove deprecated `tests_require`.

### 3. Documentation Information Architecture

#### Multi-Surface Boundary

```text
+-----------------------------------+     byte-identical      +-----------------------------------+
| README.rst (PyPI & GitHub)        |<----------------------->| docs/README.rst (Sphinx / docfx)  |
| - Pure docutils reST only         |   verified by unit test | - Landing page for docfx build    |
| - Absolute HTTPS links only       |                         | - Kept pure docutils reST         |
| - Modern SQLAlchemy 1.4/2.x start |                         +-----------------------------------+
| - Quoted extras summary (+ [all]) |                                           |
| - Links into Sphinx docs          |                                           v
+-----------------------------------+                         +-----------------------------------+
                                                              | docs/*.rst (Sphinx HTML + docfx)  |
+-----------------------------------+    curated autodoc      | - index.rst (H1 + grouped toctree)|
| sqlalchemy_bigquery/ docstrings   |------------------------>| - User Guide:                     |
| - Public classes/functions only   |   (:no-members: on      |     connection.rst                |
| - Verified >>> doctest blocks     |    dialect & AST types; |     types_and_sql.rst             |
| - Zero docs/designs/ links        |    zero _core paths)    | - Optional Extras:                |
+-----------------------------------+                         |     extras.rst                    |
                                                              |     geography.rst (heals 404!)    |
+-----------------------------------+   excluded via conf.py  |     alembic.rst                   |
| docs/designs/ (Contributors only) |---X (not in Sphinx)     |     bqstorage.rst                 |
+-----------------------------------+                         | - API Reference:                  |
                                                              |     reference.rst                 |
                                                              | - Release Notes:                  |
                                                              |     CHANGELOG.md                  |
                                                              +-----------------------------------+
```

#### Flat `docs/` Page Structure and Content Ownership

Keeping `.rst` pages flat in `docs/` preserves existing URLs (`alembic.html`, `reference.html`), turns the previously broken `geography.html` docstring link into a live page, and avoids nested-path issues while `nox -s docfx` remains active:

1. **`docs/index.rst`:** Add top-level H1 heading (`SQLAlchemy Dialect for BigQuery`), short three-tier orientation paragraph (explaining that end users primarily interact through SQLAlchemy and Alembic, and anything outside the documented public API is private), and four caption-grouped `toctree` blocks (`User Guide`, `Optional Extras`, `API Reference`, `Release Notes`).
2. **`docs/connection.rst` (Tier 1 non-import surface):** Complete connection guide matching the shipped runtime surface at each phase:
   * *Phase 1 (`1.19.x` baseline):* Documents `bigquery://[project]/[dataset]` URL syntax, currently shipped `create_engine()` dialect kwargs (`arraysize`, `list_tables_page_size`, `location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`), `connect_args` (`client`, `bqstorage_client`, `prefer_bqstorage_client`), `execution_options(job_config=...)` (noting it applies to `do_execute()` only), URL `QueryJobConfig` query parameters, and threading/multiprocessing (`os.fork()`).
   * *Phase 2 (post-Lifecycle Stage `1c`):* Aligns with [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md): centers on curated flat `connect_args` (46 keyword-only / 49 total `dbapi.connect()` parameters including lazy service-account `credentials_path` and `credentials_info`) and matching 1:1 scalar URL parameters (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, 5 `?client_options_<field>=`, and 31 `?default_query_job_config_<field>=`), noting `client_options_api_key` masking alongside `credentials_base64`, `arraysize` / `list_tables_page_size` as the permanent dialect kwargs with `.ini` coercion, bare `"bigquery://"` + `connect_args={"client": ...}` with live-client reflection, cross-project billing recipes, pre-scoped `connect_args={"credentials": shared_creds}` pooling economics, pre- vs. post-connect `os.fork()`, and `1.x` deprecation notices for the 6 legacy `__init__` kwargs and 11 unprefixed URL keys ahead of `2.0.0` removal and deletion of `BigQueryDialect.connect()`.
3. **`docs/types_and_sql.rst` (Tier 1 non-import surface + type-mapping table):**
   * `Table(..., bigquery_*)` options (`bigquery_description` / `comment`, `bigquery_friendly_name`, `bigquery_expiration_timestamp`, `bigquery_require_partition_filter`, `bigquery_default_rounding_mode`, `bigquery_time_partitioning` including the `DATE` granularity constraint, `bigquery_range_partitioning`, `bigquery_clustering_fields`) and `Column(..., comment=...)` (correcting `README.rst`'s broken `doc=` instruction).
   * Hand-authored **BigQuery ↔ SQLAlchemy Type Mapping** table covering all 17 exported BigQuery type names, explicitly documenting the `BIGNUMERIC` rule (`BIGNUMERIC` aliases `sqlalchemy.types.Numeric` and compiles to `NUMERIC` unless `precision > 38` or `scale > 9`), `sqlalchemy.JSON` support (plus reflection `NullType` caveat), and `GEOGRAPHY` (linking to `geography.rst`).
   * `STRUCT` / `RECORD` usage (keyword and positional tuple constructors, bracket/attribute subfield access, `[A-Za-z0-9_]+` bind-parameter field restriction), `safe_cast` / `sqlalchemy.try_cast`, and `func.unnest` (`.alias(...).column` / `.column_valued()` usage and the import-order precondition that `sqlalchemy_bigquery` or a `bigquery://` engine must load before calling `func.unnest`).
   * Scannable **Dialect Limitations** table (dropped PK/FK/Unique constraints in DDL and reflection, no indexes, no multi-statement transactions or `SAVEPOINT`, no autoincrement, no `create_async_engine()`).
4. **`docs/extras.rst` (Tier 2 hub):** Summary table of `[geography]`, `[alembic]`, `[bqstorage]`, and `[all]` with shell-quoted install commands (`pip install "sqlalchemy-bigquery[<extra>]"`), installed dependencies, and links to each extra's guide.
5. **`docs/geography.rst` (Tier 2):** Install instructions (`pip install "sqlalchemy-bigquery[geography]"`), canonical `from sqlalchemy_bigquery.geography import GEOGRAPHY, WKB, WKT` usage, `ST_*` spatial functions, fixed SRID 4326 note, and explicit behavior when `[geography]` is not installed (bare `ImportError` on root import, `ModuleNotFoundError` for `geoalchemy2` on submodule import, `SAWarning` → `NullType` on reflection).
6. **`docs/alembic.rst` (Tier 2):** Add `pip install "sqlalchemy-bigquery[alembic]"`, minimal `alembic.ini` (`sqlalchemy.url = bigquery://...`) and `env.py` setup, automatic dialect registration note (no manual `SqlalchemyBigqueryImpl` import needed), add `new_column_name` to `alter_column(...)`, fix typos (`shemas`, `constrains`) and single-backtick `` `execute` ``, and link DDL limitations.
7. **`docs/bqstorage.rst` (Tier 2):** Install instructions (`pip install "sqlalchemy-bigquery[bqstorage]"`), required GCP BigQuery Storage Read API and `bigquery.readsessions.create` permission, exact runtime activation behavior (`prefer_bqstorage_client=True` default, per-connection `UserWarning` REST fallback when absent, suppressible via `connect_args={"prefer_bqstorage_client": False}`, custom `connect_args={"bqstorage_client": ...}`, and multi-page destination-table streaming vs. single-page REST cache behavior).
8. **`docs/reference.rst` (Tier 1 & Tier 2 Python API Reference):**
   * Opening stability note: public Python API consists of symbols documented on this page (`sqlalchemy_bigquery.__all__` and documented public submodules); everything else (including `sqlalchemy_bigquery._core`, `version.py`, and `sqlalchemy_bigquery_vendored`) is private.
   * **Core Public API (`sqlalchemy_bigquery`):**
     * `.. autoclass:: sqlalchemy_bigquery.BigQueryDialect` with `:no-members:` (class docstring directs users to `sqlalchemy.create_engine("bigquery://...")` and links to `connection.rst` instead of `docs/designs/...`).
     * `.. autofunction:: sqlalchemy_bigquery.safe_cast` and `.. autoclass:: sqlalchemy_bigquery.SafeCast` with `:no-members:`.
     * `.. autoclass:: sqlalchemy_bigquery.STRUCT` with `:no-members:` (complete docstring covering both constructor forms, subfield access, and bindparam field-name constraints; note `RECORD` as an alias to `STRUCT`).
     * Concise cross-reference to the BigQuery SQL type-mapping table in `types_and_sql.rst` (instead of autodoc'ing the 15 raw `sqlalchemy.types.*` aliases) and `sqlalchemy_bigquery.__version__`.
     * Legacy `dialect` attribute noted only as a SQLAlchemy entry-point alias (not promoted as an end-user API).
   * **Optional Geography API (`sqlalchemy_bigquery.geography`):** Badged as requiring `sqlalchemy-bigquery[geography]`, with `.. automodule:: sqlalchemy_bigquery.geography` placed *before* member directives (`GEOGRAPHY` with `:exclude-members: bind_expression, ElementType, bind_processor`, plus `WKB` and `WKT`), avoiding duplicate-object errors with conditional root exports and keeping `docfx` module-child attachment valid.
   * **Exceptions (`sqlalchemy_bigquery.exceptions`):** Added by Lifecycle Stage `1c`/`1d` (and verified under Tier 1 in Phase 2), documenting `1.x` transition `FutureWarning` subclasses, `category=` filtering, and `2.x` inert retention / `3.0.0` removal per [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md).
9. **`README.rst` and `docs/README.rst`:**
   * Kept byte-identical regular `100644` files in pure `docutils` reST (no Sphinx roles/directives, absolute HTTPS URLs only) so `nox -s lint_setup_py` and `nox -s docfx` both pass.
   * Coordinates directly with Lifecycle Stages `1b` and `1c` (which own SQLAlchemy 2.0 quickstart/link modernization, `scripts/check_readme_parity.py` in `nox -s lint`, and the Stage `1c` flat `connect_args` / bare `"bigquery://"` / pooling rewrite): Phase 1 applies the SQLAlchemy 1.4/2.x quickstart and link fixes if it lands ahead of Stage `1b`, fixes `Column(..., doc=...)` → `comment=`, adds a concise Optional Extras install summary covering `[geography]`, `[alembic]`, `[bqstorage]`, and `[all]`, and links to the Sphinx user guides and API reference.
10. **Sphinx configuration & template hygiene (`docs/conf.py`, `docs/_templates/layout.html`):**
    * Read `release` / `version` dynamically from `sqlalchemy_bigquery.__version__` instead of `""`.
    * Update `html_theme_options["github_repo"]` from `"python-bigquery-sqlalchemy"` to `"google-cloud-python"`.
    * Extend reachability-guarded `intersphinx_mapping` to include `sqlalchemy` (`https://docs.sqlalchemy.org/en/20/`), `google-cloud-bigquery` (`https://cloud.google.com/python/docs/reference/bigquery/latest/`), and fix Python's inventory URL (`https://docs.python.org/3/`).
    * Remove the obsolete 2020 Python 2 EOL banner block from `docs/_templates/layout.html`.
    * Audit `suppress_warnings = ["ref.python"]` under `nox -s docs` (`-W`); remove it if no external monorepo ambiguity warnings occur, or retain with an accurate comment if needed.

### 4. Split Doctest and CI Verification Architecture

```text
nox -s unit (Python 3.11 [SA 1.4.41] .. Python 3.15 [SA 2.x])
  └── pytest tests/unit/
        ├── test_doctests.py
        │     ├── Tier A: Offline SQL/DDL Compilation Doctests
        │     │     - Targets: safe_cast, STRUCT, geography (importorskip),
        │     │       types_and_sql.rst, connection.rst snippets
        │     │     - Mechanism: stmt.compile(dialect=BigQueryDialect())
        │     │       [Phase 2: create_engine("bigquery://...") after Stage 1c]
        │     │     - Zero mocks; verifies exact BigQuery SQL across SA 1.4 & 2.x
        │     │
        │     └── Tier B: Basic Execution Doctests
        │           - Targets: README.rst quickstart & basic execution snippets
        │           - Mechanism: doctest.testfile / doctest.testmod wrapped in an
        │             invisible fauxdbi context (Phase 1: patches dbapi.Connection,
        │             _core.helpers.create_bigquery_client, and google.auth.default;
        │             Phase 2 post-Stage 1c: drops helpers patch and relies on
        │             Stage 1c's expanded 49-parameter fauxdbi.Connection; seeds
        │             sqlite comments + demo table)
        │           - Zero mock boilerplate visible in docs; asserts attempted > 0
        │
        └── test_public_api.py (new contract test)
              ├── Asserts README.rst == docs/README.rst byte-for-byte (both regular files)
              ├── Asserts every dialect-defined export in __all__ has
              │   __module__ == "sqlalchemy_bigquery" (never "_core")
              └── Asserts upstream sqlalchemy.types.* aliases retain their
                  original sqlalchemy.sql.sqltypes __module__

nox -s docs (-W)  ──► Verifies zero Sphinx warnings, valid cross-refs,
                      and built HTML contains zero "sqlalchemy_bigquery._core" strings
nox -s docfx      ──► Verifies docfx build exits 0 (no .. doctest:: directives)
nox -s lint_setup_py ► Verifies README.rst is strict docutils reST for PyPI
nox -s cover      ──► Verifies 100% branch coverage across sqlalchemy_bigquery/
nox -s compliance ──► Verifies sqlalchemy_bigquery._core.testing
                      (requirements.py + provision.py) under pytest -n 4
```

#### Doctest Authoring Rules

* **Standard `>>>` format only:** Never use Sphinx-only `.. doctest::` or `.. testsetup::` directives, which fail `nox -s docfx` and `nox -s lint_setup_py`. Standard `>>>` blocks inside docstrings or `.rst` files work in `doctest.testmod` / `doctest.testfile`, Sphinx HTML, `docfx`, and PyPI `docutils`.
* **SQLAlchemy 1.4.41 + 2.x intersection:** Every verified snippet must run identically on SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.12`–`3.15`): use `with engine.connect() as conn:`, `Table(..., MetaData(), autoload_with=engine)`, `select(col)`, and `sqlalchemy.text(...)`—never `MetaData(bind=engine)`, `autoload=True`, `engine.execute()`, or `select([...])`.
* **No `fauxdbi` leakage or over-extension:** All `fauxdbi` patching lives solely inside `tests/unit/test_doctests.py`. BigQuery-specific SQL (`SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, `FROM UNNEST(...)`, `JSON`) is verified via Tier A offline SQL compilation rather than adding fragile SQLite regex rewrites to `fauxdbi`.
* **Optional extra guards:** Geography doctests use `pytest.importorskip("geoalchemy2")` inside `tests/unit/test_doctests.py` so unit test runs without `[geography]` skip instead of failing.

### 5. Phased Delivery and Companion Design Alignment

#### Design Document Ownership Split (`docs/designs/`)

| Design Document | Primary Ownership |
| :--- | :--- |
| **This design** (Public API, Optional Extras, and Private Internals Separation) | Three-tier visibility policy, upfront `_core/` (`base`, `parse_url`, `helpers`, `struct`, `types`, `alembic`, `testing/`) relocation, `__module__` normalization, `setup.py` `extras["all"]` cleanup, Sphinx topic guides (`connection.rst`, `types_and_sql.rst`, `extras.rst`, `geography.rst`, `alembic.rst`, `bqstorage.rst`), curated `docs/reference.rst`, `README.rst` `comment=` / Optional Extras / Sphinx links, `docs/conf.py` / `layout.html` / docstring hygiene, and `test_doctests.py` + `test_public_api.py`. |
| [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) | Upstream `google-cloud-bigquery 3.48.0` curated flat `dbapi.connect()` (46 keyword-only / 49 total params), Stage `1a` live-client reflection & `engine_config_types`, Stage `1b` telemetry / SQLAlchemy 2.0 `README.rst` / `scripts/check_readme_parity.py` in `nox -s lint`, Stage `1c` zero-I/O `ParsedURL` & flat `cparams` / `_LegacyInitConfig` / `sqlalchemy_bigquery.exceptions` (`2.x` inert retention, `3.0.0` removal) / `fauxdbi.Connection` 49-param refactor / `README.rst` flat `connect_args` rewrite, Stage `1d` `UnknownQueryParameterFutureWarning`, and deleting `BigQueryDialect.connect()` in `2.0.0`. |
| [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | OAuth scope narrowing (`bigquery.Client.SCOPE`), RFC 6749 §3.3 validation, `?client_options_scopes=` / `connect_args={"client_options_scopes": ...}`, `DefaultScopesFutureWarning`, and Phase 0a `normalize_client_options()`. |

#### Staged Rollout

* **Phase 1 (Immediate — before lifecycle/OAuth PRs open):**
  * Execute the `_core/` relocation (`base.py`, `parse_url.py`, `helpers.py`, `struct.py`, `types.py`, `alembic.py`, and `testing/` for `provision.py` and `requirements.py`), `setup.py` / `setup.cfg` / `.coveragerc` updates, `README.rst` / `docs/README.rst` updates, full Sphinx guides and curated `docs/reference.rst`, `tests/unit/test_doctests.py` (using `BigQueryDialect()` for Tier A compilation doctests), and `tests/unit/test_public_api.py`.
  * Update tracked file paths in draft `docs/designs/engine-and-connection-lifecycle.md` and `docs/designs/configurable-oauth-scopes.md` from `sqlalchemy_bigquery/base.py`, `parse_url.py`, `_helpers.py`, `provision.py`, `requirements.py`, `_struct.py`, `_types.py` to `sqlalchemy_bigquery/_core/` (`base.py`, `parse_url.py`, `helpers.py`, `testing/provision.py`, `testing/requirements.py`, `struct.py`, `types.py`); register this design in `docs/designs/README.md`; and align `configurable-oauth-scopes.md` with `engine-and-connection-lifecycle.md` §6 / Stage 2 Item 23 (retaining retired `1.x` warning classes inert in `sqlalchemy_bigquery.exceptions` through `2.x`, removing them in `3.0.0`).
* **Phase 2 (Follow-up — after Lifecycle Stage `1c` merges):**
  * Update `docs/connection.rst` for curated flat `connect_args` (46 keyword-only / 49 total params including lazy `credentials_path` and `credentials_info`), 1:1 scalar URL keys (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, 5 `?client_options_*=`, 31 `?default_query_job_config_*=`), bare `"bigquery://"` + `connect_args={"client": ...}`, live-client reflection, cross-project billing recipes, pre-scoped `connect_args={"credentials": shared_creds}` pooling guidance, `client_options_api_key` masking, and `1.x` deprecation notices.
  * Upgrade Tier A compilation doctests to construct engines directly with zero-I/O `create_engine("bigquery://...")` instead of `BigQueryDialect()`, and drop the removed `_core.helpers.create_bigquery_client` patch from Tier B in `tests/unit/test_doctests.py` (relying on Stage `1c`'s updated 49-parameter `fauxdbi.Connection`).
  * Verify `sqlalchemy_bigquery.exceptions` (introduced by Stage `1c`/`1d`) renders under Tier 1 in `docs/reference.rst` with its `2.x` inert retention / `3.0.0` removal contract.

## Alternatives Considered

### Alternative A: Move `sqlalchemy_bigquery/version.py` into `sqlalchemy_bigquery/_core/`

* **Pros:** Leaves only `__init__.py` and `geography.py` at the package top level, eliminating the one remaining unprefixed private module at the package root.
* **Cons:** `setup.py` reads `sqlalchemy_bigquery/version.py` directly by file path, and monorepo `librarian.yaml` (`library_type: INTEGRATION`) relies on `<pkg>/version.py` across sibling integration packages (`pandas-gbq`, `bigquery-magics`, `sqlalchemy-spanner`). Moving `version.py` risks breaking automated release PRs or causing silent version skew between `librarian.yaml`, PyPI metadata, and `sqlalchemy_bigquery.__version__`.
* **Reason for Rejection:** Keeping `sqlalchemy_bigquery/version.py` at the package root (with an internal-only module docstring and excluded from public Sphinx docs, while documenting `sqlalchemy_bigquery.__version__` as Tier 1 public API) avoids release-automation risk at zero user-facing cost.

### Alternative B: Keep Private Runtime Modules at Top-Level Paths (Docs-Only Separation) or Defer `_core/` Until `2.0.0`

* **Pros:** Avoids breaking undocumented downstream imports (`sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`) and cross-version `pickle` paths in `1.x`, and avoids updating file path references in draft companion designs.
* **Cons:** Unprefixed top-level modules (`base.py`, `parse_url.py`) continue appearing public in Python imports and IDE completion. Waiting until `2.0.0` (after Stages `1a`–`1d` and OAuth Scopes Phase 1) delays establishing the private package boundary and creates a larger refactoring diff later.
* **Reason for Rejection:** Undocumented internal modules are not supported public APIs, and no PRs have opened yet for the companion lifecycle or OAuth scope designs. Relocating private modules into `_core/` upfront establishes the physical boundary before new PRs open and avoids mid-flight rebase churn across multiple open PRs.

### Alternative C: Move Compliance Test Helpers (`provision.py`, `requirements.py`) into `tests/sqlalchemy_dialect_compliance/` Instead of `sqlalchemy_bigquery/_core/testing/`

* **Pros:** Excludes test-only compliance helpers from distributed PyPI wheels and uses `.coveragerc`'s existing `tests/*` coverage omit rule.
* **Cons:** Requires turning `tests/sqlalchemy_dialect_compliance/` into an importable Python package (`__init__.py`), which can trigger pytest duplicate-module-name collisions and `sys.path` import resolution failures under `pytest -n 4` (`xdist`) workers when `setup.cfg` loads `requirement_cls`.
* **Reason for Rejection:** Placing `provision.py` and `requirements.py` under `sqlalchemy_bigquery/_core/testing/` hides them from top-level imports, runtime imports, and public docs while keeping `requirement_cls` resolution reliable across installed environments and `xdist` workers—matching how SQLAlchemy packages `sqlalchemy.testing`.

### Alternative D: Add `1.x` Compatibility Re-Export Shims (`DeprecationWarning`) for Moved Private Modules

* **Pros:** Softens upgrades for undocumented callers that import `sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`, or `sqlalchemy_bigquery._helpers`.
* **Cons:** Leaves every unprefixed private module (`base.py`, `parse_url.py`) visible at the package top level in Python and IDE autocomplete until `2.0.0`, keeping the original ambiguity intact and adding temporary code that must be maintained at 100% branch coverage.
* **Reason for Rejection:** Private undocumented modules carry no backward-compatibility guarantee; removing the old top-level paths upfront and listing public replacements (`sqlalchemy_bigquery.BigQueryDialect`, `sqlalchemy_bigquery.__version__`, `sqlalchemy.create_engine()`) in `CHANGELOG.md` enforces the Tier 3 boundary immediately.

### Alternative E: Optimize Documentation Structure Around `gcp-sphinx-docfx-yaml` (`docfx`) Quirks

* **Pros:** Maximizes rendering fidelity in current `docfx` YAML output (such as working around `docfx` dropping narrative prose in `reference.md`, overwriting `__init__.py`'s docstring, and emitting a `summary_overview.md` TOC entry).
* **Cons:** Adds `docfx`-specific files and constraints to the repository even though the project plans to migrate away from `docfx`.
* **Reason for Rejection:** Targeting standard Sphinx (`nox -s docs -W`) and PyPI (`nox -s lint_setup_py`) while requiring only that `nox -s docfx` builds without errors (avoiding `.. doctest::` directives and keeping `docs/README.rst` synced) prevents long-term maintenance debt for a toolchain being retired.

### Alternative F: Change Optional-Extra Runtime Behavior (e.g., PEP 562 `__getattr__` Install-Hint `ImportError` for `GEOGRAPHY`)

* **Pros:** Gives users missing `[geography]` an actionable `ImportError` instructing them to run `pip install "sqlalchemy-bigquery[geography]"`.
* **Cons:** Changes runtime import behavior and expands test/coverage scope beyond documentation and module visibility separation.
* **Reason for Rejection:** Out of scope for this design, which documents existing runtime behavior accurately without changing it; tracked under Future Improvements.

### Alternative G: Auto-Document All of `sqlalchemy_bigquery.__all__` via `.. automodule:: sqlalchemy_bigquery :members:` and All `BigQueryDialect` Members

* **Pros:** Requires minimal manual maintenance in `docs/reference.rst`.
* **Cons:** Fails `sphinx-build -W` by pulling upstream SQLAlchemy docstrings with unregistered Sphinx roles for the 15 `sqlalchemy.types.*` aliases and by colliding with `sqlalchemy_bigquery.geography` on conditional `GEOGRAPHY`/`WKB`/`WKT` exports; dumps ~20 internal SQLAlchemy hooks from `BigQueryDialect` onto public pages; and hides the `BIGNUMERIC` precision/scale compilation rule (`BIGNUMERIC` aliases `sqlalchemy.types.Numeric` and compiles to `NUMERIC` unless `precision > 38` or `scale > 9`).
* **Reason for Rejection:** Curated `docs/reference.rst` directives (`:no-members:` on `BigQueryDialect`, `STRUCT`, and `SafeCast`; a hand-authored BigQuery type-mapping table; and `sqlalchemy_bigquery.geography` as the single canonical Geography reference) keep `nox -s docs` (`-W`) green and direct users to `create_engine()` rather than dialect hooks.

### Alternative H: Run Doctests via `noxfile.py` (`--doctest-modules` / `sphinx-build -b doctest`) or Extend `fauxdbi` to Emulate All BigQuery SQL

* **Pros:** Runs doctests directly through built-in pytest or Sphinx doctest runners, or lets BigQuery-specific snippets execute end-to-end against `fauxdbi`.
* **Cons:** `nox -s docfx` strips `sphinx.ext.doctest` (breaking `.. doctest::` directives), `nox -s docs` does not install `pytest`/`mock` or put `tests/` on `sys.path`, and extending SQLite-backed `fauxdbi` to emulate `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, and `FROM UNNEST(...)` turns a lightweight test double into a brittle fake database.
* **Reason for Rejection:** Driving split doctests from `tests/unit/test_doctests.py` (offline BigQuery SQL compilation for dialect-specific SQL + invisible-`fauxdbi` execution for basic quickstart queries) runs automatically across Python 3.11–3.15 (`unit`, `prerelease_deps`, `core_deps_from_source`) without editing `noxfile.py`, without `.. doctest::` directives, and without leaking mock code into user docs.

### Alternative I: Gate All Documentation Fixes Behind Lifecycle Stage `1c` (Zero-I/O Lazy `create_engine()`)

* **Pros:** Rewrites `README.rst`, `docs/connection.rst`, and offline `create_engine()` doctests once instead of in two phases.
* **Cons:** Leaves broken production docs live (quickstart `table().scalar()` crash, `Column(..., doc=...)` instead of `comment=`, dead `geography.html`/`struct.html` links, missing extras install docs) until `google-cloud-bigquery 3.48.0` is published and Lifecycle Stages `1a`–`1c` land.
* **Reason for Rejection:** Splitting delivery into Phase 1 (immediate fixes, `_core/` move, `BigQueryDialect()` compilation doctests) and Phase 2 (post-Stage `1c` `connection.rst` update and zero-I/O `create_engine()` compilation doctests) fixes user-facing docs immediately without blocking on upstream releases.

--------------------------------------------------------------------------------

## Non-Functional Requirements

* **Backward Compatibility, Rollout, and Rollback:**
  * All documented Tier 1 and Tier 2 public APIs (`sqlalchemy_bigquery.__all__`, `sqlalchemy_bigquery.geography`, SQLAlchemy `bigquery` entry point, Alembic auto-registration, and optional extra runtime behavior) remain backward-compatible.
  * Moving undocumented Tier 3 modules into `sqlalchemy_bigquery._core` without shims breaks undocumented callers importing `sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`, `sqlalchemy_bigquery._helpers`, `sqlalchemy_bigquery.provision`, or `sqlalchemy_bigquery.requirements`, and breaks cross-version `pickle` round-trips for `_CredentialsHidingURL` or `STRUCT` instances pickled before the move. Release notes (`CHANGELOG.md`) must include an explicit mapping table from removed internal paths to public replacements (`sqlalchemy_bigquery.BigQueryDialect`, `sqlalchemy_bigquery.__version__`, `sqlalchemy.create_engine()`).
  * Removing `"tests"` from `extras["all"]` in `setup.py` removes transitive `pytz` from `pip install "sqlalchemy-bigquery[all]"` (noted in `CHANGELOG.md`); `extras["tests"]` remains defined in `setup.py` so existing `noxfile.py` sessions continue working without changes.
  * Because Phase 1 contains no schema or persistent-state changes, rollback is a standard git revert of the Phase 1 PR(s).
* **Quality, Coverage, and Build Gates:**
  * Maintain 100% branch coverage across `sqlalchemy_bigquery/` (`nox -s cover`, `.coveragerc`: `branch = True`, `fail_under = 100`), verifying combined Python 3.11 (`sqlalchemy==1.4.41`) and Python 3.15 (`sqlalchemy 2.x`) unit runs.
  * Maintain zero Sphinx warnings (`nox -s docs` with `-W`), zero `docfx` build errors (`nox -s docfx`), strict `docutils` PyPI reST validity (`nox -s lint_setup_py`), byte-identical `100644` regular files for `README.rst` and `docs/README.rst`, `tests/unit/test_doctests.py` asserting `attempted > 0 and failed == 0`, and zero `"sqlalchemy_bigquery._core"` references in built Sphinx HTML.
* **Security and Privacy:**
  * Preserve and clarify credential-safety warnings in `README.rst` and `docs/connection.rst` (recommending Application Default Credentials over embedding private keys in `credentials_base64` or API keys in `client_options_api_key`, and never printing real credential values in doc examples).

--------------------------------------------------------------------------------

### Additional Resources

* Companion lifecycle design: [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)
* Companion OAuth scopes design: [`./configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Contributor design doc index: [`./README.md`](./README.md)
* Package entry points, extras, and config: [`../../setup.py`](../../setup.py), [`../../setup.cfg`](../../setup.cfg), [`../../.coveragerc`](../../.coveragerc), [`../../noxfile.py`](../../noxfile.py)
* Current end-user docs and Sphinx config: [`../../README.rst`](../../README.rst), [`../README.rst`](../README.rst), [`../index.rst`](../index.rst), [`../reference.rst`](../reference.rst), [`../alembic.rst`](../alembic.rst), [`../conf.py`](../conf.py), [`../_templates/layout.html`](../_templates/layout.html)
* Test harnesses and compliance config: [`../../tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`../../tests/unit/conftest.py`](../../tests/unit/conftest.py), [`../../tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py)

### Future Improvements

* **Install-hint `ImportError` for `[geography]` via PEP 562 `__getattr__`:** Replace the silent omission of `GEOGRAPHY`, `WKB`, and `WKT` from `sqlalchemy_bigquery.__all__` with a module-level `__getattr__` that raises an `ImportError` instructing users to run `pip install "sqlalchemy-bigquery[geography]"`.
* **Enable `[alembic]` in system-test CI (`noxfile.py`):** Add `"alembic"` to `SYSTEM_TEST_EXTRAS_BY_PYTHON` in `noxfile.py` so `tests/system/test_alembic.py` executes in `nox -s system` rather than skipping via `pytest.importorskip("alembic")`.
* **BigQuery `JSON` column reflection:** Add `"JSON": sqlalchemy.types.JSON` to `sqlalchemy_bigquery._core.types._type_map` (and evaluate exporting `JSON` in `sqlalchemy_bigquery.__all__`) so reflecting a BigQuery `JSON` column no longer emits `SAWarning` and falls back to `NullType`.
* **Retire `docs/README.rst` duplication after `docfx` migration:** Once the repository finishes migrating off `gcp-sphinx-docfx-yaml`, evaluate replacing duplicated `docs/README.rst` with a Sphinx `.. include::` or dedicated Sphinx landing page.
* **Remove internal `extras["tests"]` from `setup.py`:** Once `noxfile.py` installs test dependencies directly instead of requesting `[tests]`, delete `extras["tests"]` so PyPI metadata contains only user-facing extras.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify

#### Phase 1 — Package Reorganization (`sqlalchemy_bigquery/_core/` and `_core/testing/`)

##### 1. [`../../sqlalchemy_bigquery/_core/__init__.py`](../../sqlalchemy_bigquery/_core/__init__.py) (Create)

* **Type / Scope:** Private subpackage marker.
* **Proposed Changes:** Add an internal-only module docstring stating that `sqlalchemy_bigquery._core` is private and not part of the public API; leave `__all__ = []`.

##### 2. [`../../sqlalchemy_bigquery/_core/base.py`](../../sqlalchemy_bigquery/_core/base.py) (Move from `../../sqlalchemy_bigquery/base.py` & Modify; Delete old path)

* **Type / Scope:** Private core dialect, compilers, `SafeCast`, `safe_cast`, and `unnest`.
* **Proposed Changes:**
  * Add an internal-only module docstring noting that end users should import public symbols (`BigQueryDialect`, `SafeCast`, `safe_cast`) from `sqlalchemy_bigquery`.
  * Update sibling relative imports to `from . import helpers, struct, types` and `from .parse_url import parse_url`, and update internal references (`_helpers.` → `helpers.`, `_struct.` → `struct.`, `_types.` → `types.`).
  * Extract the conditional `alembic` block (`SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`) into `sqlalchemy_bigquery/_core/alembic.py` and replace it with a `try: from . import alembic as _alembic` / `except ImportError: pass` guard at module load so Alembic auto-registration behaves identically without changing runtime behavior.
  * Update `BigQueryDialect.__doc__` to replace the GitHub-only `docs/designs/engine-and-connection-lifecycle.md` reference with user-facing guidance directing callers to `sqlalchemy.create_engine("bigquery://...")` and the Sphinx `connection` guide.
  * Add a concise docstring to `safe_cast` (with a standard `>>>` Tier A offline compilation doctest using `BigQueryDialect()`) and `unnest` (noting `sqlalchemy.func.unnest` usage).

##### 3. [`../../sqlalchemy_bigquery/_core/alembic.py`](../../sqlalchemy_bigquery/_core/alembic.py) (Create)

* **Type / Scope:** Private optional Alembic dialect hooks.
* **Proposed Changes:**
  * Add an internal-only module docstring.
  * Move `SqlalchemyBigqueryImpl`, `visit_column_name`, and `visit_column_type` from `base.py` here using standard Python 3 absolute imports (`import alembic`, `from alembic.ddl import impl`, `from alembic.ddl.base import ...`) and `@compiles(..., "bigquery")`. Because this module is imported conditionally from `_core/base.py` inside `try ... except ImportError`, missing `[alembic]` raises `ImportError` at import time and is caught identically to today.

##### 4. [`../../sqlalchemy_bigquery/_core/parse_url.py`](../../sqlalchemy_bigquery/_core/parse_url.py) (Move from `../../sqlalchemy_bigquery/parse_url.py` & Modify; Delete old path)

* **Type / Scope:** Private URL parser.
* **Proposed Changes:** Relocate into `_core/` and add an internal-only module docstring (`__all__ = []`). Keep runtime parsing logic unchanged (URL contract evolution remains owned by `engine-and-connection-lifecycle.md` Stage `1c`).

##### 5. [`../../sqlalchemy_bigquery/_core/helpers.py`](../../sqlalchemy_bigquery/_core/helpers.py) (Move/Rename from `../../sqlalchemy_bigquery/_helpers.py` & Modify; Delete old path)

* **Type / Scope:** Private client-creation and regex helpers.
* **Proposed Changes:** Relocate and drop the redundant leading underscore; add an internal-only module docstring. Keep helper signatures and runtime behavior unchanged.

##### 6. [`../../sqlalchemy_bigquery/_core/struct.py`](../../sqlalchemy_bigquery/_core/struct.py) (Move/Rename from `../../sqlalchemy_bigquery/_struct.py` & Modify; Delete old path)

* **Type / Scope:** Private implementation module for public `STRUCT` type.
* **Proposed Changes:**
  * Relocate and drop the redundant leading underscore (`from .base import BigQueryDialect` stays valid inside `_core/`).
  * Rewrite `STRUCT.__doc__` to remove the dead `https://googleapis.dev/python/sqlalchemy-bigquery/latest/struct.html` link and document keyword and positional tuple constructor forms (`STRUCT(a=String, b=Integer)` and `STRUCT(("from", Integer))`), bracket and attribute subfield access, the `[A-Za-z0-9_]+` bind-parameter field restriction, and a standard `>>>` Tier A offline compilation doctest using `BigQueryDialect()`.

##### 7. [`../../sqlalchemy_bigquery/_core/types.py`](../../sqlalchemy_bigquery/_core/types.py) (Move/Rename from `../../sqlalchemy_bigquery/_types.py` & Modify; Delete old path)

* **Type / Scope:** Private type map and reflection helpers.
* **Proposed Changes:**
  * Relocate and drop the redundant leading underscore; add an internal-only module docstring.
  * Update relative imports to `from ..geography import GEOGRAPHY` (inside `try ... except ImportError`) and `from .struct import STRUCT`.

##### 8. [`../../sqlalchemy_bigquery/_core/testing/__init__.py`](../../sqlalchemy_bigquery/_core/testing/__init__.py) (Create)

* **Type / Scope:** Private compliance test-helper subpackage marker.
* **Proposed Changes:** Add an internal-only module docstring stating that `_core.testing` holds SQLAlchemy compliance test helpers and is never imported at runtime; leave `__all__ = []`.

##### 9. [`../../sqlalchemy_bigquery/_core/testing/provision.py`](../../sqlalchemy_bigquery/_core/testing/provision.py) (Move from `../../sqlalchemy_bigquery/provision.py` & Modify; Delete old path)

* **Type / Scope:** Private SQLAlchemy compliance dataset provisioning hooks.
* **Proposed Changes:** Relocate into `_core/testing/` and add an internal-only module docstring. Keep provisioning logic unchanged.

##### 10. [`../../sqlalchemy_bigquery/_core/testing/requirements.py`](../../sqlalchemy_bigquery/_core/testing/requirements.py) (Move from `../../sqlalchemy_bigquery/requirements.py` & Modify; Delete old path)

* **Type / Scope:** Private SQLAlchemy compliance capability matrix.
* **Proposed Changes:** Relocate into `_core/testing/` and add an internal-only module docstring noting exclusion from runtime use and public docs. Keep requirement properties unchanged.

##### 11. [`../../sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify)

* **Type / Scope:** Tier 1 public package root.
* **Proposed Changes:**
  * Update imports to `from ._core.types import (...)` and `from ._core.base import BigQueryDialect, SafeCast, dialect, safe_cast`; keep `from .version import __version__` and the conditional `from .geography import GEOGRAPHY, WKB, WKT` unchanged.
  * Set `__module__ = "sqlalchemy_bigquery"` on dialect-defined public exports only (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`). Do **not** alter `__module__` on the 15 upstream `sqlalchemy.types.*` aliases.
  * Expand the module docstring to state the three-tier public surface briefly (directing users to `sqlalchemy.create_engine("bigquery://...")` and Alembic) with a basic standard `>>>` usage doctest verified by `tests/unit/test_doctests.py`.

##### 12. [`../../sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py) (Modify)

* **Type / Scope:** Tier 2 public optional submodule (`[geography]`).
* **Proposed Changes:**
  * Add a module docstring stating that this submodule requires `pip install "sqlalchemy-bigquery[geography]"` and exports `GEOGRAPHY`, `WKB`, and `WKT`.
  * Fix `GEOGRAPHY.__doc__`: replace `column(GEOGRAPHY)` typo with `Column(GEOGRAPHY)`, replace the dead external `geography.html` URL with a Sphinx `:doc:` reference or updated public link (`geography.html` now exists via `docs/geography.rst`), note fixed SRID 4326, and add a standard `>>>` Tier A offline compilation doctest.
  * Clean up raw URL formatting and `"GeoAlchemy2"` capitalization in `WKB` and `WKT` docstrings.

##### 13. [`../../sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py) (Modify — remains at package root)

* **Type / Scope:** Tier 3 release metadata module.
* **Proposed Changes:** Add a one-line internal-only module docstring directing callers to `sqlalchemy_bigquery.__version__`. Keep `__version__` format and file path untouched for `setup.py` and monorepo `librarian.yaml`.

#### Phase 1 — Packaging and Configuration

##### 14. [`../../setup.py`](../../setup.py) (Modify)

* **Type / Scope:** Python packaging and extras metadata.
* **Proposed Changes:**
  * Keep `extras["tests"]` defined (marked with an internal-only comment because `noxfile.py` installs `[tests]`).
  * Build `extras["all"]` as `sorted(set(itertools.chain.from_iterable(v for k, v in extras.items() if k != "tests")))` so `[all]` includes only Tier 2 user extras (`geography`, `alembic`, `bqstorage`) in deterministic order and drops transitive `pytz`.
  * Replace the stale `"Keep the no-op bqstorage extra"` comment with an accurate description of the optional BigQuery Storage Read API dependencies.
  * Fix the `package_dir` key typo (`"sqlalchemy-bigquery"` → `"sqlalchemy_bigquery"`) and remove deprecated `tests_require`.
  * Verify `packages` discovery (`setuptools.find_namespace_packages()` filtered by `startswith("sqlalchemy_bigquery")`) includes `sqlalchemy_bigquery`, `sqlalchemy_bigquery._core`, and `sqlalchemy_bigquery._core.testing` alongside `sqlalchemy_bigquery_vendored`.

##### 15. [`../../setup.cfg`](../../setup.cfg) (Modify)

* **Type / Scope:** SQLAlchemy compliance runner configuration.
* **Proposed Changes:** Update `[sqla_testing]` `requirement_cls` from `sqlalchemy_bigquery.requirements:Requirements` to `sqlalchemy_bigquery._core.testing.requirements:Requirements`.

##### 16. [`../../.coveragerc`](../../.coveragerc) (Modify)

* **Type / Scope:** Branch coverage enforcement (`fail_under = 100`).
* **Proposed Changes:** Update both `[run]` and `[report]` `omit` entries from `sqlalchemy_bigquery/requirements.py` to `sqlalchemy_bigquery/_core/testing/requirements.py`. Keep `*/core/*.py` intact (it does not match `_core/`).

#### Phase 1 — End-User Documentation and Sphinx Configuration

##### 17. [`../../README.rst`](../../README.rst) & [`../README.rst`](../README.rst) (Modify — byte-identical `100644` regular files)

* **Type / Scope:** PyPI landing page and Sphinx/`docfx` mirrored README (strictly pure `docutils` reST with absolute HTTPS URLs and zero Sphinx-only roles or `.. doctest::` directives).
* **Proposed Changes:**
  * If Phase 1 merges ahead of Lifecycle Stage `1b`, replace the broken SQLAlchemy 1.x quickstart (`MetaData(bind=engine)`, `autoload=True`, `table().scalar()`, `engine.execute(...)`) with a verified SQLAlchemy 1.4/2.x quickstart (`with engine.connect() as conn:`, `Table(..., MetaData(), autoload_with=engine)`, `select(func.count()).select_from(table)`, `text(...)`) and fix stale URLs (`docs.sqlalchemy.org/en/20/dialects/`, `bigquerystorage.googleapis.com` for Storage API enablement vs. `bigquery.googleapis.com` for BigQuery API, current `cloud.google.com` / `googleapis.dev` links), `SQLAlchemy` capitalization, missing `MetaData()` args, `import datetime`, and tab indentation.
  * Replace the broken `Column('mycolumn', doc='my column description')` example with `Column('mycolumn', comment='my column description')` (matching `BigQueryDDLCompiler.get_column_specification()`).
  * Add an **Optional Extras** installation summary covering shell-quoted `pip install "sqlalchemy-bigquery[geography]"`, `"sqlalchemy-bigquery[alembic]"`, `"sqlalchemy-bigquery[bqstorage]"`, and `"sqlalchemy-bigquery[all]"` (replacing unquoted `pip install sqlalchemy-bigquery[bqstorage]`).
  * Add a brief **Public API vs. Internal Modules** note and absolute HTTPS links into the Sphinx User Guide, Optional Extras pages, and API Reference.

##### 18. [`../index.rst`](../index.rst) (Modify)

* **Type / Scope:** Sphinx root landing page.
* **Proposed Changes:** Add a top-level H1 heading (`SQLAlchemy Dialect for BigQuery`), short three-tier orientation paragraph (explaining Tier 1 Core Public APIs, Tier 2 Optional Extras, and that anything outside documented public APIs is private), and four caption-grouped `toctree` sections: `User Guide` (`README`, `connection`, `types_and_sql`), `Optional Extras` (`extras`, `geography`, `alembic`, `bqstorage`), `API Reference` (`reference`), and `Release Notes` (`CHANGELOG.md`).

##### 19. [`../connection.rst`](../connection.rst) (Create)

* **Type / Scope:** Tier 1 non-import connection configuration guide (`1.19.x` baseline in Phase 1).
* **Proposed Changes:** Standard H1 (`=`) / H2 (`-`) / H3 (`^`) guide documenting `bigquery://[project]/[dataset]` URL syntax, all currently shipped `create_engine()` kwargs (`arraysize`, `list_tables_page_size`, `location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`), `connect_args` (`client`, `bqstorage_client`, `prefer_bqstorage_client`), `execution_options(job_config=...)` (noting it applies to `do_execute()` only), URL `QueryJobConfig` query parameters, credential-safety guidance, and threading/multiprocessing (`os.fork()`).

##### 20. [`../types_and_sql.rst`](../types_and_sql.rst) (Create)

* **Type / Scope:** Tier 1 tables, BigQuery types, SQL constructs, and dialect limitations guide.
* **Proposed Changes:**
  * Document all `Table(..., bigquery_*)` options (`bigquery_description` / `comment`, `bigquery_friendly_name`, `bigquery_expiration_timestamp`, `bigquery_require_partition_filter`, `bigquery_default_rounding_mode`, `bigquery_time_partitioning` including the `DATE` granularity constraint, `bigquery_range_partitioning`, `bigquery_clustering_fields`) and `Column(..., comment=...)`.
  * Include a hand-authored **BigQuery ↔ SQLAlchemy Type Mapping** table covering all 17 exported BigQuery type names, explicitly documenting the `BIGNUMERIC` precision/scale rule (`BIGNUMERIC` aliases `sqlalchemy.types.Numeric` and compiles to `NUMERIC` unless `precision > 38` or `scale > 9`), `sqlalchemy.JSON` DDL/query support and reflection `NullType` caveat, and `GEOGRAPHY` (linking to `geography.rst`).
  * Document `STRUCT`/`RECORD` (both constructor forms, subfield access, bindparam field-name restriction), `safe_cast` / `sqlalchemy.try_cast`, and `func.unnest` (`.alias(...).column` / `.column_valued()` usage and the import-order precondition that `sqlalchemy_bigquery` or a `bigquery://` engine must load before calling `func.unnest`), with standard `>>>` Tier A compilation doctests.
  * Add a scannable **Dialect Limitations** table (silently dropped PK/FK/Unique constraints in DDL and reflection, no indexes, no multi-statement transactions or `SAVEPOINT`, no autoincrement, no `create_async_engine()`).

##### 21. [`../extras.rst`](../extras.rst) (Create)

* **Type / Scope:** Tier 2 Optional Extras overview hub.
* **Proposed Changes:** Summary table of `[geography]`, `[alembic]`, `[bqstorage]`, and `[all]` listing shell-quoted install commands, installed dependencies, purpose, and `:doc:` links to `geography`, `alembic`, and `bqstorage`.

##### 22. [`../geography.rst`](../geography.rst) (Create)

* **Type / Scope:** Tier 2 Geography extra user guide (heals the dead `geography.html` docstring link).
* **Proposed Changes:** Document `pip install "sqlalchemy-bigquery[geography]"`, canonical `from sqlalchemy_bigquery.geography import GEOGRAPHY, WKB, WKT` usage (noting conditional root re-exports are retained for compatibility), `ST_*` spatial functions, fixed SRID 4326, `:ref:`/`:doc:` link to `reference.rst`, and exact behavior when `[geography]` is not installed (`ModuleNotFoundError` for `geoalchemy2` on submodule import, bare `ImportError` on root import, `SAWarning` → `NullType` on reflection).

##### 23. [`../alembic.rst`](../alembic.rst) (Modify)

* **Type / Scope:** Tier 2 Alembic extra user guide.
* **Proposed Changes:** Standardize heading adornment (`=` H1, `-` H2), add `pip install "sqlalchemy-bigquery[alembic]"`, add minimal `alembic.ini` (`sqlalchemy.url = bigquery://...`) and `env.py` setup, document automatic dialect registration on load (no manual `SqlalchemyBigqueryImpl` import needed), add `new_column_name` to `alter_column(...)`, fix typos (`shemas` → `schemas`, `constrains` → `constraints`) and single-backtick `` `execute` `` → `` ``execute`` ``, and link to BigQuery DDL limitations in `types_and_sql.rst`.

##### 24. [`../bqstorage.rst`](../bqstorage.rst) (Create)

* **Type / Scope:** Tier 2 BigQuery Storage Read API extra user guide.
* **Proposed Changes:** Document `pip install "sqlalchemy-bigquery[bqstorage]"`, required BigQuery Storage Read API enablement (`bigquerystorage.googleapis.com`) and `bigquery.readsessions.create` IAM permission, exact runtime activation behavior (`prefer_bqstorage_client=True` default, per-connection `UserWarning` REST fallback when absent, disabling via `connect_args={"prefer_bqstorage_client": False}`, supplying custom `connect_args={"bqstorage_client": ...}`, and multi-page destination-table streaming vs. single-page REST cache and custom endpoint fallback).

##### 25. [`../reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Tier 1 and Tier 2 curated Python API reference.
* **Proposed Changes:**
  * Standardize heading adornment (`=` H1, `-` H2, `^` H3) and add an opening public-API stability note stating that symbols documented here are public, optional submodules are marked with their extra, and everything else (including `sqlalchemy_bigquery._core`, `version.py`, and `sqlalchemy_bigquery_vendored`) is private.
  * **Core Public API (`sqlalchemy_bigquery`):** `.. autoclass:: sqlalchemy_bigquery.BigQueryDialect` with `:no-members:`, `.. autofunction:: sqlalchemy_bigquery.safe_cast`, `.. autoclass:: sqlalchemy_bigquery.SafeCast` with `:no-members:`, `.. autoclass:: sqlalchemy_bigquery.STRUCT` with `:no-members:` (noting `RECORD` alias), `sqlalchemy_bigquery.__version__`, cross-reference to the BigQuery SQL type-mapping table in `types_and_sql.rst` (instead of autodoc'ing the 15 `sqlalchemy.types.*` aliases), and a brief footnote that legacy `dialect` is retained as a SQLAlchemy entry-point alias.
  * **Optional Extra: Geography (`sqlalchemy_bigquery.geography`):** Badged as requiring `sqlalchemy-bigquery[geography]`, with `.. automodule:: sqlalchemy_bigquery.geography` placed *before* member directives (`GEOGRAPHY` with `:exclude-members: bind_expression, ElementType, bind_processor`, plus `WKB` and `WKT`) to avoid Sphinx `-W` duplicate-object errors and keep `docfx` module attachment valid.

##### 26. [`../conf.py`](../conf.py) (Modify)

* **Type / Scope:** Sphinx build configuration.
* **Proposed Changes:**
  * Populate `__version__` / `release` / `version` dynamically from `sqlalchemy_bigquery.__version__` instead of `""`.
  * Update `html_theme_options["github_repo"]` from `"python-bigquery-sqlalchemy"` to `"google-cloud-python"`.
  * Update reachability-guarded `intersphinx_mapping` to fix Python's inventory URL (`https://docs.python.org/3/`) and add `sqlalchemy` (`https://docs.sqlalchemy.org/en/20/`) and `google-cloud-bigquery` (`https://cloud.google.com/python/docs/reference/bigquery/latest/`) behind the same timeout guard so offline builds do not fail `-W`.
  * Audit `suppress_warnings = ["ref.python"]` under `nox -s docs` (`-W`); remove it if zero warnings occur or retain it with a brief accurate justification if upstream monorepo targets still collide.

##### 27. [`../_templates/layout.html`](../_templates/layout.html) (Modify)

* **Type / Scope:** Sphinx HTML layout template.
* **Proposed Changes:** Remove the obsolete 2020 Python 2 EOL `<div class="admonition" id="python2-eol">` banner block.

#### Phase 1 — Test Suite Updates and New Verification Tests

##### 28. [`../../tests/unit/test_doctests.py`](../../tests/unit/test_doctests.py) (Create)

* **Type / Scope:** Automated unit-test doctest runner (executes automatically in `nox -s unit`, `prerelease_deps`, and `core_deps_from_source` across Python 3.11–3.15 / SQLAlchemy 1.4.41–2.x without editing `noxfile.py`).
* **Proposed Changes:**
  * **Tier A (Offline SQL/DDL compilation doctests):** Run `doctest.testmod` on public dialect docstrings (`sqlalchemy_bigquery._core.base.safe_cast`, `sqlalchemy_bigquery._core.struct.STRUCT`, and `sqlalchemy_bigquery.geography` guarded by `pytest.importorskip("geoalchemy2")`) and `doctest.testfile` on `docs/types_and_sql.rst` compilation blocks using `BigQueryDialect()` (zero mocks), asserting `result.attempted > 0 and result.failed == 0`.
  * **Tier B (Basic execution doctests):** Run `doctest.testmod(sqlalchemy_bigquery)` and `doctest.testfile` on `README.rst` quickstart snippets inside an invisible `fauxdbi` fixture context patching `google.cloud.bigquery.dbapi.connection.Connection`, `sqlalchemy_bigquery._core.helpers.create_bigquery_client`, and `google.auth.default`, seeding SQLite's `comments` table and any demo table referenced by the quickstart, and asserting `result.attempted > 0 and result.failed == 0`.

##### 29. [`../../tests/unit/test_public_api.py`](../../tests/unit/test_public_api.py) (Create)

* **Type / Scope:** Public API boundary and documentation parity contract tests.
* **Proposed Changes:**
  * Assert `README.rst` and `docs/README.rst` are both regular non-symlink files and byte-identical.
  * Assert every dialect-defined export in `sqlalchemy_bigquery.__all__` (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`) reports `__module__ == "sqlalchemy_bigquery"` (zero `_core` leakage), and assert upstream `sqlalchemy.types.*` aliases (`INT64`, `STRING`, `BIGNUMERIC`, etc.) retain their original `sqlalchemy.*` `__module__`.
  * Assert `sqlalchemy_bigquery._core.testing` is not imported in `sys.modules` by a fresh `import sqlalchemy_bigquery` subprocess check (or equivalent import isolation test).
  * Assert `setup.py` `extras["all"]` (via `importlib.metadata.requires("sqlalchemy-bigquery")` or AST/packaging metadata inspection) excludes `pytz` and includes the public optional extras (`GeoAlchemy2`, `alembic`, `google-cloud-bigquery-storage`).

##### 30. [`../../tests/unit/conftest.py`](../../tests/unit/conftest.py) & [`../../tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Shared unit test fixtures and fake DB-API.
* **Proposed Changes:** Update imports and mock patch paths from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery._helpers` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.helpers`.

##### 31. Existing Unit Test Import Updates (Modify)

* **Type / Scope:** Unit test suites importing relocated private modules.
* **Proposed Changes:** Update internal module imports and `mock.patch` targets to `sqlalchemy_bigquery._core.*` in:
  * [`../../tests/unit/test_alembic.py`](../../tests/unit/test_alembic.py) (`visit_column_name`, `visit_column_type` from `sqlalchemy_bigquery._core.alembic`)
  * [`../../tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py) (`BigQueryTypeCompiler` from `sqlalchemy_bigquery._core.base`)
  * [`../../tests/unit/test_dialect_types.py`](../../tests/unit/test_dialect_types.py) (`importlib.import_module("sqlalchemy_bigquery._core.types")`)
  * [`../../tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`, `sqlalchemy_bigquery.BigQueryDialect`)
  * [`../../tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (`sqlalchemy_bigquery._core.helpers`)
  * [`../../tests/unit/test_like_reescape.py`](../../tests/unit/test_like_reescape.py) (`sqlalchemy_bigquery._core.base`)
  * [`../../tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (`sqlalchemy_bigquery._core.parse_url`)
  * [`../../tests/unit/test_provision.py`](../../tests/unit/test_provision.py) (`sqlalchemy_bigquery._core.testing.provision`)
  * [`../../tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`, updating `test_follow_dialect_attribute_convention` to verify `sqlalchemy_bigquery.dialect` and `sqlalchemy_bigquery._core.base.dialect`)
  * [`../../tests/unit/test__types.py`](../../tests/unit/test__types.py) (`sqlalchemy_bigquery._core.types`)
  * [`../../tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`)

##### 32. System and Compliance Test Updates (Modify)

* **Type / Scope:** System and SQLAlchemy dialect compliance suites.
* **Proposed Changes:**
  * [`../../tests/system/test_alembic.py`](../../tests/system/test_alembic.py): remove the dead `from sqlalchemy_bigquery.base import SqlalchemyBigqueryImpl` import and no-op `op.implementation_for(SqlalchemyBigqueryImpl)` call so the test verifies automatic Alembic registration without private imports.
  * [`../../tests/system/test_helpers.py`](../../tests/system/test_helpers.py): update import to `sqlalchemy_bigquery._core.helpers`.
  * [`../../tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py): update imports and references from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery.provision` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.testing.provision`.

#### Phase 1 — Companion Design Documents and Release Notes

##### 33. [`./engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`./configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), & [`./README.md`](./README.md) (Modify)

* **Type / Scope:** Contributor design documentation alignment.
* **Proposed Changes:**
  * Update tracked file paths in `engine-and-connection-lifecycle.md` and `configurable-oauth-scopes.md` from `sqlalchemy_bigquery/{base,parse_url,_helpers,_struct,_types,provision,requirements}.py` to `sqlalchemy_bigquery/_core/{base,parse_url,helpers,struct,types,testing/provision,testing/requirements}.py` (and `alembic.py` for `SqlalchemyBigqueryImpl`).
  * Align `configurable-oauth-scopes.md` with `engine-and-connection-lifecycle.md` §6 / Stage 2 Item 23 so retired `1.x` warning classes in `sqlalchemy_bigquery.exceptions` remain inert through `2.x` and are removed in `3.0.0`.
  * Register this design document in `docs/designs/README.md` alongside `engine-and-connection-lifecycle.md` and `configurable-oauth-scopes.md`, clarifying ownership boundaries across all three designs.

##### 34. Release Notes Guidance (applied in release PR / [`../../CHANGELOG.md`](../../CHANGELOG.md))

* **Type / Scope:** End-user upgrade communication.
* **Proposed Changes:** Include a concise migration table mapping removed undocumented internal module paths (`sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`, `sqlalchemy_bigquery._helpers`, `sqlalchemy_bigquery.provision`, `sqlalchemy_bigquery.requirements`) to public entry points (`sqlalchemy_bigquery.BigQueryDialect`, `sqlalchemy_bigquery.__version__`, `sqlalchemy.create_engine()`), and note that `sqlalchemy-bigquery[all]` no longer installs test-only `pytz`.

#### Phase 2 — Post-Lifecycle Stage `1c` Follow-Up PR

##### 35. [`../connection.rst`](../connection.rst) (Modify)

* **Type / Scope:** Tier 1 connection guide alignment with Stage `1c`.
* **Proposed Changes:** Update `connection.rst` (complementing Stage `1c`'s `README.rst` rewrite) to center on the curated 46 keyword-only (49 total) flat `connect_args` parameters (including lazy service-account `credentials_path` and `credentials_info`), 1:1 scalar URL parameters (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, 5 `?client_options_<field>=`, and 31 `?default_query_job_config_<field>=`), bare `"bigquery://"` + `connect_args={"client": ...}` with live-client reflection, cross-project billing recipes, pre-scoped `connect_args={"credentials": shared_creds}` pooling guidance, `client_options_api_key` masking, and `1.x` deprecation notices for the 6 legacy `BigQueryDialect.__init__` kwargs and 11 unprefixed URL keys.

##### 36. [`../reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Tier 1 API reference alignment with Stage `1c`/`1d`.
* **Proposed Changes:** Verify and refine the `sqlalchemy_bigquery.exceptions` section introduced in Stage `1c`/`1d` under Tier 1 Core Public API, documenting `category=` filtering and the `2.x` inert retention / `3.0.0` removal contract.

##### 37. [`../../tests/unit/test_doctests.py`](../../tests/unit/test_doctests.py), [`../../sqlalchemy_bigquery/_core/base.py`](../../sqlalchemy_bigquery/_core/base.py), [`../../sqlalchemy_bigquery/_core/struct.py`](../../sqlalchemy_bigquery/_core/struct.py), [`../../sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), & [`../types_and_sql.rst`](../types_and_sql.rst) (Modify)

* **Type / Scope:** Post-Stage `1c` doctest upgrade.
* **Proposed Changes:**
  * Upgrade Tier A offline compilation doctests to construct engines directly via zero-I/O `create_engine("bigquery://...")` instead of `BigQueryDialect()`.
  * Update Tier B in `tests/unit/test_doctests.py` to remove the obsolete `sqlalchemy_bigquery._core.helpers.create_bigquery_client` patch and rely on Stage `1c`'s updated 49-parameter `fauxdbi.Connection`.

### Explicitly Untouched Files

* [`../../noxfile.py`](../../noxfile.py) — no edits required by this design (doctests and contract tests execute inside `tests/unit/`, and `README.rst` lint parity is owned by Stage `1b`'s `scripts/check_readme_parity.py`).
* [`../../third_party/sqlalchemy_bigquery_vendored/`](../../third_party/sqlalchemy_bigquery_vendored/) — no code changes; classified as Tier 3 private internal in docs.
* [`../../scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py) — recursively walks `sqlalchemy_bigquery/` and scans `sqlalchemy_bigquery/_core/` automatically.
* Sibling package `packages/google-cloud-bigquery/` — no edits required by this design (DB-API expansion is owned by `engine-and-connection-lifecycle.md`).

### Verification Plan

* **Unit Tests, Doctests, & 100% Branch Coverage (`.coveragerc`: `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
  Verify `tests/unit/test_doctests.py` (both Tier A compilation and Tier B `fauxdbi` execution doctests, `attempted > 0` and `failed == 0`) and `tests/unit/test_public_api.py` pass on both SQLAlchemy `1.4.41` (Python 3.11) and `2.x` (Python 3.15), and `nox -s cover` reports `100%` branch coverage.
* **Linting, Compiler Safety, PyPI reST, & `README.rst` Parity:**
  ```bash
  nox -s lint lint_setup_py
  diff -u README.rst docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
  Confirm `lint` (including `scripts/check_compiler_safety.py` scanning `sqlalchemy_bigquery/_core/`), `lint_setup_py` (strict `docutils` check), `diff -u` exit `0`, and mode `100644` for both README files.
* **Sphinx HTML (`-W`), `docfx` Build, & Zero-`_core` Leak Audit:**
  ```bash
  nox -s docs
  grep -rn "sqlalchemy_bigquery\._core" docs/_build/html/ && exit 1 || true
  find docs/_build/html -iname '*design*'
  nox -s docfx
  ```
  Confirm `nox -s docs` passes with `-W` (warnings as errors), zero occurrences of `sqlalchemy_bigquery._core` appear in built Sphinx HTML, zero design documents appear in published HTML, `geography.html` exists and resolves from `reference.html`, and `nox -s docfx` exits `0`.
* **Prerelease Dependencies, System Tests, & Live Compliance Suite (resolving Open Question 1):**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
  Confirm `nox -s compliance` (`pytest -n 4` with `GOOGLE_APPLICATION_CREDENTIALS`) loads `sqlalchemy_bigquery._core.testing.requirements:Requirements` and `sqlalchemy_bigquery._core.testing.provision` across xdist workers without import or teardown errors.

--------------------------------------------------------------------------------

*Drafted with EGM*
