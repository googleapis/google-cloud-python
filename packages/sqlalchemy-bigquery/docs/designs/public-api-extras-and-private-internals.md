# Public API, Optional Extras, and Private Internals Separation

* **Author:** swast
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** End users adopting `sqlalchemy-bigquery` through SQLAlchemy and Alembic, plus contributors and maintainers defining which APIs are stable, optional, or private.
* **Baseline:** `sqlalchemy-bigquery` `1.19.0`, declared `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`.
* **Companion designs:** [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

--------------------------------------------------------------------------------

## Overview

`sqlalchemy-bigquery` exposes its functionality through SQLAlchemy dialect hooks, Alembic DDL hooks, top-level Python exports, and optional extras (`geography`, `alembic`, `bqstorage`). Today, package layout and documentation blur those boundaries: internal modules and compliance test helpers lack leading underscores at the package top level, `docs/reference.rst` omits every core export while documenting only the optional `geography` extra, and `README.rst` ships SQLAlchemy 2.x-incompatible examples alongside dead links.

This design establishes a three-tier API and documentation contract ordered by user visibility:

1. **Tier 1 — Core Public APIs:** Always installed and documented first. Includes `sqlalchemy_bigquery.__all__` (`__version__`, `BigQueryDialect`, `safe_cast`, `SafeCast`, `STRUCT`, `RECORD`, and 15 upstream BigQuery SQL type aliases—not their implementation modules), planned `sqlalchemy_bigquery.exceptions` (introduced by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1c`; see [§5](#5-phased-delivery-and-companion-design-alignment)), and non-import SQLAlchemy surfaces (`bigquery://` URLs, `create_engine()` keyword arguments, `connect_args`, `execution_options`, `Table(..., bigquery_*)` options, `Column(..., comment=...)`, `sqlalchemy.JSON`, and `func.unnest`).
2. **Tier 2 — Optional Extra Features:** Opt-in integrations (`geography`, `alembic`, `bqstorage`, and `all`), documented consistently across `README.rst` and dedicated Sphinx guides with shell-quoted install commands, usage examples, GCP API/IAM prerequisites where applicable, and current runtime behavior (unchanged).
3. **Tier 3 — Private Internals:** Excluded from public Sphinx documentation. Private runtime modules (`base.py`, `parse_url.py`, `_helpers.py`, `_struct.py`, `_types.py`) move into `sqlalchemy_bigquery._core` in Phase 1 without compatibility shims. `sqlalchemy_bigquery/version.py` stays at the package root for monorepo release tooling (excluded from public docs). Compliance test helpers (`provision.py`, `requirements.py`) move into `sqlalchemy_bigquery/_core/testing/`. `sqlalchemy_bigquery_vendored` is classified as private, and `"tests"` is removed from `extras["all"]` in `setup.py`.

This design owns the package-wide public API, module visibility, and optional extras policy previously deferred by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md). Because no pull requests have opened for the companion lifecycle or OAuth scope designs, Phase 1 delivers the `_core/` reorganization, packaging cleanup, companion design reconciliation, Sphinx documentation architecture (with `docs/connection.rst` as the single canonical connection guide), and unit-tested standard doctests in `1.x`. Phase 2 follows after Lifecycle Stage `1c` merges to update `docs/connection.rst` and upgrade compilation doctests to zero-I/O `create_engine("bigquery://...")`.

## The Problem

Users and maintainers face six defects in the current package and documentation:

* **Ambiguous module visibility and packaging:** Unprefixed internal modules (`base.py`, `parse_url.py`, `version.py`, `provision.py`, `requirements.py`) appear public in Python imports and IDE completion. `third_party/sqlalchemy_bigquery_vendored` installs as an unclassified second top-level package, and `setup.py` bundles test-only `"tests"` (pulling `pytz`) inside `extras["all"]`.
* **Incomplete API reference and undocumented dialect surfaces:** `docs/reference.rst` (12 lines) documents only `sqlalchemy_bigquery.geography` and omits every core export in `sqlalchemy_bigquery.__all__`. Core non-import dialect surfaces—`create_engine()` kwargs (`billing_project_id`, `client_options`, `credentials_base64`), `connect_args` (`bqstorage_client`, `prefer_bqstorage_client`), `execution_options(job_config=...)`, `Table(..., bigquery_*)` constraints, `STRUCT` constructor and access syntax, `func.unnest` (and its import-order precondition), `BIGNUMERIC`'s precision/scale compilation rule, `sqlalchemy.JSON` behavior, and unsupported SQLAlchemy features (constraints, indexes, transactions, async engines)—are partially documented or undocumented.
* **Outdated quickstart, inaccurate instructions, and dead links:** `README.rst` and its mirror `docs/README.rst` open with a quickstart (`MetaData(bind=engine)`, `autoload=True`, `select([...])`, `from_obj=table().scalar()`) that fails on SQLAlchemy 2.0 and raises `TypeError` even on SQLAlchemy 1.4. `README.rst` instructs users to document columns with `Column(..., doc=...)`, which `BigQueryDDLCompiler` silently ignores (it reads `column.comment`). It links "Enable the BigQuery Storage API" to `bigquery.googleapis.com` instead of `bigquerystorage.googleapis.com`, and points to deprecated `readthedocs.io` and `googlecloudplatform.github.io` URLs. Docstrings in `geography.py` and `_struct.py` link to nonexistent `geography.html` and `struct.html` pages (`GEOGRAPHY.__doc__` also has a `column(GEOGRAPHY)` typo), and `BigQueryDialect.__doc__` points end users to an excluded GitHub-only design doc path.
* **Stale Sphinx configuration and templates:** `docs/index.rst` lacks a top-level heading, `docs/conf.py` sets `__version__ = ""` and `github_repo = "python-bigquery-sqlalchemy"`, `docs/conf.py` uses global `autodoc` defaults (`autoclass_content = "both"`, `members: True`) that force per-directive workarounds, and `docs/_templates/layout.html` is a 2019 Alabaster fork whose sole purpose is rendering a 2020 Python 2 EOL banner.
* **Incomplete optional-extra documentation:** `[geography]` is absent from `README.rst` and has no user guide. `[alembic]` is absent from `README.rst`, lacks install commands and `alembic.ini`/`env.py` setup in `docs/alembic.rst`, omits `new_column_name` support in `alter_column`, and contains typos. `[bqstorage]` uses unquoted `pip install` syntax that fails in `zsh`, carries an inaccurate "no-op" comment in `setup.py`, and omits its automatic runtime behavior (`prefer_bqstorage_client=True`, per-connection `UserWarning` REST fallback, and multi-page streaming rules). Users have no documentation of missing-extra failure or fallback behavior.
* **Unverified documentation examples:** Neither `nox -s unit` nor `nox -s docs` runs doctests, allowing quickstart and docstring examples to break silently across `sqlalchemy>=1.4.41,<3.0.0`.

## Goals

* Define an explicit three-tier API contract (Tier 1 Core Public APIs, Tier 2 Optional Extra Features, Tier 3 Private Internals) across `README.rst` and Sphinx documentation.
* **Phase 1a (Package Reorganization, Packaging Cleanup, & Companion Design Alignment — in `1.x`):**
  * Relocate private runtime modules into `sqlalchemy_bigquery._core` without compatibility shims (`base.py` retaining the 35-line conditional Alembic block, `parse_url.py`, `helpers.py`, `struct.py`, `types.py`), and set `__module__ = "sqlalchemy_bigquery"` on dialect-defined public exports only (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`).
  * Keep `sqlalchemy_bigquery/version.py` at the package root (marked internal-only and omitted from public docs, while documenting `sqlalchemy_bigquery.__version__` as Tier 1) so `setup.py` and monorepo `librarian.yaml` release automation continue working unchanged.
  * Relocate SQLAlchemy compliance test helpers (`provision.py`, `requirements.py`) into `sqlalchemy_bigquery/_core/testing/` without runtime imports, maintaining 100% branch coverage in `nox -s cover`.
  * Classify `sqlalchemy_bigquery_vendored` as Tier 3 private, exclude `"tests"` from `extras["all"]` in `setup.py` (retaining `extras["tests"]` through `1.x` for `noxfile.py` and `1.x` SemVer compatibility), fix `setup.py` metadata typos, and remove deprecated `tests_require`.
  * Reconcile companion draft designs ([`parsed-url-refactor.md`](./parsed-url-refactor.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), and [`README.md`](./README.md)): update all tracked `_core/` file paths, drop contradictory `1.x` external-compatibility retention claims for `_helpers.create_bigquery_client()` and `_helpers.SCOPES`, redirect Lifecycle Stage `1c`'s connection documentation rewrite from `README.rst` to `docs/connection.rst`, remove stale deferred-policy notes, and avoid duplicating `README.rst` parity checks across designs.
* **Phase 1b (Documentation Architecture, Sphinx Configuration, & Standard Doctests — in `1.x`):**
  * Trim `README.rst` and byte-identical `docs/README.rst` into a concise PyPI landing page with a SQLAlchemy 1.4/2.x quickstart, `Column(..., comment=...)` guidance, quoted Optional Extras summary (including `[all]`), a generic public-vs-private note, and canonical `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` links to the Sphinx guides.
  * Establish single-source Sphinx guides (`docs/connection.rst` for `1.19.x` connection configuration, `docs/types_and_sql.rst` for tables/types/SQL/limitations, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`) and an explicitly maintained `docs/reference.rst` backed by clean `docs/conf.py` defaults and deletion of `docs/_templates/layout.html`.
  * Add `tests/unit/test_doctests.py` (running standard Python `doctest` across offline BigQuery SQL compilation snippets and `faux_conn`-backed execution snippets on SQLAlchemy 1.4.41 and 2.x) and `tests/unit/test_public_api.py` (verifying `__module__` boundaries, import isolation, `extras["all"]`, and sdist-safe `README.rst` parity).
* **Phase 2 (Post-Lifecycle Stage `1c` Follow-Up):**
  * Update `docs/connection.rst` for Lifecycle Stage `1c`'s flat `connect_args`, 1:1 scalar URL keys, bare `"bigquery://"` + `connect_args={"client": ...}`, live-client reflection, credential sharing across pooled connections, `client_options_api_key` masking, and `1.x` deprecation notices.
  * Upgrade Tier A compilation doctests from `BigQueryDialect(paramstyle="pyformat")` to zero-I/O `create_engine("bigquery://...")`, and verify `sqlalchemy_bigquery.exceptions` renders under Tier 1 in `docs/reference.rst`.

## Non-Goals

* Moving `sqlalchemy_bigquery/version.py` out of the package root (read at the package root by `setup.py` and monorepo `librarian.yaml` automation).
* Maintaining `1.x` compatibility shims for private modules moved into `sqlalchemy_bigquery._core`.
* Adding `docfx`-specific files or prose duplication beyond keeping `nox -s docfx` (`gcp-sphinx-docfx-yaml`, the retiring Google Cloud reference YAML generator) exiting `0`.
* Changing runtime behavior of optional extras (for example, adding PEP 562 `__getattr__` install-hint `ImportError` wrappers for `GEOGRAPHY` or altering `google-cloud-bigquery`'s `bqstorage` fallback warnings).
* Documenting Tier 3 private modules in public Sphinx pages.
* Extending `fauxdbi` (the SQLite-backed DB-API test double in [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py)) into a full BigQuery SQL emulator for `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, or `FROM UNNEST(...)`.
* Duplicating engine/connection lifecycle implementation owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) or OAuth scope semantics owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* Removing `extras["tests"]` from `setup.py` in `1.x` while `noxfile.py` and `1.x` callers depend on `[tests]`.

## Critical User Journeys (CUJs)

### CUJ 1: Adopting `sqlalchemy-bigquery` via Core SQLAlchemy APIs (Tier 1)

* **Given:** A Python developer installs `pip install sqlalchemy-bigquery` on SQLAlchemy 1.4.41 or 2.x and consults PyPI (`README.rst`) or the Sphinx docs.
* **When:** The developer follows the quickstart to create an engine with `sqlalchemy.create_engine("bigquery://...")`, consults `docs/connection.rst` for URL/auth/`connect_args` configuration, defines tables using `docs/types_and_sql.rst` (`Table(..., bigquery_*)`, `Column(..., comment=...)`, `STRUCT`, `safe_cast`, `func.unnest`, `BIGNUMERIC`), and checks `docs/reference.rst` for supported Python imports.
* **Then:**
  * The quickstart runs without syntax or SQLAlchemy-version errors on both SQLAlchemy 1.4.41 and 2.x.
  * Every `bigquery://` URL parameter, `create_engine()` kwarg, `connect_args` option, `execution_options(job_config=...)` rule, `Table` option, BigQuery type rule (including `BIGNUMERIC` precision/scale and `sqlalchemy.JSON`), and unsupported SQLAlchemy feature has one canonical location in the User Guide.
  * `docs/reference.rst` presents `BigQueryDialect` as a brief entry-point summary redirecting to `create_engine()` (without listing internal SQLAlchemy hooks), displays `sqlalchemy_bigquery` (never `_core`) as the module path, and contains no broken links.

### CUJ 2: Installing and Troubleshooting Optional Extras (Tier 2)

* **Given:** A developer wants BigQuery `GEOGRAPHY` support, Alembic schema migrations, BigQuery Storage Read API throughput, or all optional extras (`[all]`).
* **When:** The developer reads the Optional Extras summary in `README.rst` or the corresponding Sphinx extra page (`geography.rst`, `alembic.rst`, `bqstorage.rst`), installs with a shell-quoted command (`pip install "sqlalchemy-bigquery[<extra>]"`), or hits an error or warning when an extra is absent.
* **Then:**
  * Installing `sqlalchemy-bigquery[all]` installs only user-facing extras (`geography`, `alembic`, `bqstorage`) without pulling test-only `pytz`.
  * Each extra page documents install commands, minimal setup and usage, required GCP APIs and IAM permissions where applicable, and current failure or fallback behavior when the extra is absent.

### CUJ 3: Enforcing the Private Boundary for Maintainers and IDE Users (Tier 3)

* **Given:** A developer explores `sqlalchemy_bigquery` in an IDE, runs `help(sqlalchemy_bigquery.BigQueryDialect)`, or inspects the installed package layout.
* **When:** They inspect top-level modules or public doc pages.
* **Then:**
  * Only public entry points (`sqlalchemy_bigquery`, `sqlalchemy_bigquery.geography`, plus internal-marked `version.py` retained for release tooling) appear at package top level; private runtime modules live under `sqlalchemy_bigquery._core` and compliance test helpers live under `sqlalchemy_bigquery/_core/testing/` without being imported at runtime.
  * `help()` and rendered Sphinx HTML show `sqlalchemy_bigquery` (never `sqlalchemy_bigquery._core.*`) for all dialect-defined public exports.

### CUJ 4: Verifying Docs and Examples Automatically in CI

* **Given:** A contributor modifies dialect behavior, docstrings, `README.rst`, or Sphinx documentation pages and runs the test and doc suites.
* **When:** CI runs `nox -s unit`, `nox -s cover`, `nox -s lint_setup_py`, `nox -s docs`, and `nox -s docfx`.
* **Then:**
  * `tests/unit/test_doctests.py` executes offline BigQuery SQL compilation doctests and `faux_conn`-backed execution doctests across Python 3.11–3.15 (SQLAlchemy 1.4.41 and 2.x), asserting `attempted > 0` and `failed == 0`.
  * `tests/unit/test_public_api.py` enforces `README.rst`/`docs/README.rst` parity (when `docs/` is present), partitioned `__module__` boundaries, `_core.testing` import isolation, and `extras["all"]` contents.
  * `nox -s docs` (`-W`) and `nox -s docfx` pass, `nox -s lint_setup_py` confirms valid `docutils` reST, and `nox -s cover` maintains 100% branch coverage.

## Technical Plan (Architecture)

### 1. Three-Tier Visibility Contract

Every package, module, symbol, extra, and dialect entry point belongs to one visibility tier:

| Tier | Scope | Public Docs Presence | Stability & Import Contract |
| :--- | :--- | :--- | :--- |
| **Tier 1: Core Public APIs** | `sqlalchemy_bigquery.__all__` (`__version__`, `BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`, and 15 upstream SQLAlchemy type aliases; legacy `dialect = BigQueryDialect` kept unpromoted for SQLAlchemy entry-point compatibility), planned `sqlalchemy_bigquery.exceptions` (Lifecycle Stage `1c`), and non-import SQLAlchemy surfaces (`bigquery://` URLs, `create_engine()` kwargs, `connect_args`, `execution_options(job_config=...)`, `Table(..., bigquery_*)`, `Column(..., comment=...)`, `sqlalchemy.JSON`, `func.unnest`). | `README.rst`, User Guide (`connection.rst`, `types_and_sql.rst`), and Core section of `reference.rst`. | Supported public API. Dialect-defined public exports imported from `sqlalchemy_bigquery` report `__module__ == "sqlalchemy_bigquery"`. Upstream SQLAlchemy type aliases retain their original `sqlalchemy.*` `__module__`. |
| **Tier 2: Optional Extra Features** | `[geography]` (`sqlalchemy_bigquery.geography` exporting `GEOGRAPHY`, `WKB`, `WKT`; conditional root re-exports retained for compatibility), `[alembic]` (auto-registered Alembic dialect implementation and `alter_column` DDL compilers), `[bqstorage]` (optional Storage Read API dependencies used automatically by `google-cloud-bigquery`), and `[all]` (`geography` + `alembic` + `bqstorage`). | Optional Extras summary in `README.rst`, dedicated topic pages (`geography.rst`, `alembic.rst`, `bqstorage.rst`), and Optional section of `reference.rst` (`sqlalchemy_bigquery.geography`). | Supported opt-in features. Current runtime behavior stays unchanged; docs state install commands, GCP prerequisites where applicable, and missing-extra behavior. |
| **Tier 3: Private Internals** | `sqlalchemy_bigquery._core` (`base`, `parse_url`, `helpers`, `struct`, `types`, and `testing/` holding `provision.py` and `requirements.py`), `sqlalchemy_bigquery/version.py` (at package root for release tooling), `sqlalchemy_bigquery_vendored` (vendored third-party helper modules in `third_party/`), and `extras["tests"]` in `setup.py`. | Excluded from Sphinx pages, `reference.rst`, and `README.rst`. Internal modules carry one-line internal-only docstrings. | No backward-compatibility guarantee; subject to change or removal without deprecation shims. |

### 2. Package Layout, Module Relocation, and Packaging Mechanics

#### Package and Test Tree Reorganization

```text
BEFORE (1.19.0)                                AFTER (Phase 1a)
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
* **Isolating compliance test helpers under `_core/testing/`:** Moving `provision.py` and `requirements.py` under `sqlalchemy_bigquery/_core/testing/` removes them from top-level imports and runtime loads while keeping SQLAlchemy's `setup.cfg` `requirement_cls` resolution reliable under `pytest -n 4` (`xdist`), matching `sqlalchemy.testing`. Neither `__init__.py` nor `_core/base.py` imports `_core/testing/` at runtime. [scripts/check_compiler_safety.py](../../scripts/check_compiler_safety.py) (which checks compiler SQL quoting safety in `nox -s lint`) walks `sqlalchemy_bigquery/` recursively and continues scanning `_core/`.
* **`third_party/sqlalchemy_bigquery_vendored`:** Remains a separate top-level vendored package in `third_party/` rather than moving under `_core/` to keep vendored attribution and upstream sync paths intact; classified as Tier 3 private.
* **Packaging extras cleanup:** `extras["all"]` is built as a sorted list from Tier 2 extras only (`geography`, `alembic`, `bqstorage`), dropping transitive `pytz`. `extras["tests"]` remains in `setup.py` through `1.x` for `noxfile.py` and `1.x` SemVer compatibility with callers installing `[tests]`.

### 3. Documentation Information Architecture

#### Multi-Surface Boundary

```text
+-----------------------------------+     byte-identical      +-----------------------------------+
| README.rst (PyPI & GitHub)        |<----------------------->| docs/README.rst (Sphinx / docfx)  |
| - Pure docutils reST only         |   checked by unit test  | - Landing page for docfx build    |
| - Canonical googleapis.dev links  |   (skipped in sdist)    | - Kept pure docutils reST         |
| - Concise quickstart (SA 1.4/2.x) |                         +-----------------------------------+
| - Quoted extras summary (+ [all]) |                                           |
| - Links to canonical Sphinx pages |                                           v
+-----------------------------------+                         +-----------------------------------+
                                                              | docs/*.rst (Sphinx HTML + docfx)  |
+-----------------------------------+  explicit directives    | - index.rst (H1 + grouped toctree)|
| sqlalchemy_bigquery/ docstrings   |------------------------>| - User Guide:                     |
| - Public classes/functions only   |  (conf.py: class-only   |     Quickstart <README>           |
| - Single-sourced extra notices    |   doc, opt-in members,  |     connection.rst (canonical)    |
| - Verified >>> doctest blocks     |   viewcode disabled)    |     types_and_sql.rst (canonical) |
| - Zero docs/designs/ links        |                         | - Optional Extras:                |
+-----------------------------------+                         |     geography.rst (fixes 404)     |
                                                              |     alembic.rst                   |
+-----------------------------------+   excluded via conf.py  |     bqstorage.rst                 |
| docs/designs/ (Contributors only) |---X (not in Sphinx)     | - API Reference:                  |
+-----------------------------------+                         |     reference.rst                 |
                                                              | - Release Notes:                  |
                                                              |     CHANGELOG.md                  |
                                                              +-----------------------------------+
```

#### Single-Source Page Ownership (Flat `docs/` Layout)

Keeping `.rst` pages flat in `docs/` preserves existing URLs (`alembic.html`, `reference.html`), makes the previously broken `geography.html` URL live, and avoids nested-path issues while `nox -s docfx` remains active. All published external HTTPS links standardize on `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` (matching [`.repo-metadata.json`](../../.repo-metadata.json)).

1. **`README.rst` and `docs/README.rst` (Concise PyPI Landing Page):** Trimmed from the current 382-line manual to avoid three-way drift with `docs/connection.rst` and `docs/types_and_sql.rst`. Covers installation, a SQLAlchemy 1.4/2.x quickstart (in `.. code-block:: pycon` for `test_doctests.py`), `Column(..., comment=...)`, a shell-quoted Optional Extras summary table (`[geography]`, `[alembic]`, `[bqstorage]`, `[all]`), a brief generic public-vs-private note, and absolute HTTPS links into the Sphinx guides and API reference. Kept as byte-identical regular files in pure `docutils` reST.
2. **`docs/index.rst` (Sphinx Landing Page):** Adds a top-level H1 heading, a short three-tier orientation paragraph, and four caption-grouped `toctree` sections (`User Guide` with `Quickstart <README>` to avoid repeating the H1 in the sidebar, `Optional Extras`, `API Reference`, and `Release Notes`). No separate `docs/extras.rst` hub is created because `index.rst` and `README.rst` already index the three optional extras.
3. **`docs/connection.rst` (Single Canonical Connection Guide):**
   * *Phase 1 (`1.19.x` baseline):* Documents `bigquery://[project]/[dataset]` and three-slash `bigquery:///?...` URL syntax; all 6 non-`QueryJobConfig` URL query parameters (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) plus URL `QueryJobConfig` parameters; all `1.19.x` `create_engine()` dialect kwargs; `connect_args` (`client` paired with required `?user_supplied_client=true` and its `ValueError` when `client` is missing/`None`, plus `bqstorage_client` and `prefer_bqstorage_client`); URL-vs-kwarg precedence rules; `_CredentialsHidingURL` masking of `credentials_base64`; `execution_options(job_config=...)` (applied only in `do_execute()`, not `do_executemany()` or `do_execute_no_params()`); credential-safety warnings; and threading / `os.fork()`.
   * *Phase 2 (post-Lifecycle Stage `1c`):* Updated directly by Lifecycle Stage `1c` / Phase 2 to document flat `connect_args`, 1:1 scalar URL keys (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, `?client_options_<field>=`, `?default_query_job_config_<field>=`), bare `"bigquery://"` + `connect_args={"client": ...}` with live-client reflection, cross-project billing examples, credential sharing across pooled connections, `client_options_api_key` masking, and `1.x` deprecation notices (replacing Stage `1c`'s earlier plan to duplicate this full manual into `README.rst`).
4. **`docs/types_and_sql.rst` (Single Canonical Tables, Types, SQL, & Limitations Guide):**
   * Documents `Table(..., bigquery_*)` options—including `bigquery_time_partitioning` (`DATE` columns accept only `MONTH` or `YEAR` via `DATE_TRUNC` and raise `ValueError` for `TimePartitioning`'s default `DAY`; `TIMESTAMP`/`DATETIME` accept `HOUR`/`DAY`/`MONTH`/`YEAR`; `field=None` compiles to `_PARTITIONDATE`)—and `Column(..., comment=...)`.
   * Provides a hand-authored **BigQuery ↔ SQLAlchemy Type Mapping** table covering all 17 exported BigQuery type names (the 15 upstream `sqlalchemy.types.*` aliases plus `STRUCT` and `RECORD`), explicitly documenting the `BIGNUMERIC` rule (`BIGNUMERIC` aliases `sqlalchemy.types.Numeric` and compiles to `NUMERIC` unless `precision > 38` or `scale > 9`), `sqlalchemy.JSON` DDL/query support and `NullType` reflection caveat, and `GEOGRAPHY` (linking to `geography.rst`).
   * Documents `STRUCT`/`RECORD` constructors, subfield access, and `[A-Za-z0-9_]+` bind-parameter field restriction; `safe_cast` and `sqlalchemy.try_cast` (`SQLAlchemy 2.0.14+`); `func.unnest` and its dialect-load import precondition; and a **Dialect Limitations** table (dropped constraints, no indexes, no multi-statement transactions or `SAVEPOINT`, no autoincrement, no `create_async_engine()`).
5. **Optional Extra Guides (`docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`):**
   * `docs/geography.rst`: `[geography]` install, canonical `sqlalchemy_bigquery.geography` imports (`GEOGRAPHY`, `WKB`, `WKT`), `ST_*` functions, fixed SRID 4326, GCP API note (no APIs beyond BigQuery), and missing-extra behavior (`ModuleNotFoundError` on submodule import, `ImportError` on root import, `SAWarning` → `NullType` on reflection).
   * `docs/alembic.rst`: `[alembic]` install, minimal `alembic.ini` and `env.py`, automatic registration on load, `alter_column(..., new_column_name=...)`, GCP API note (no APIs beyond BigQuery), missing-extra behavior (silent skip of Alembic dialect registration), typo/formatting fixes, and link to DDL limitations.
   * `docs/bqstorage.rst`: `[bqstorage]` install, BigQuery Storage Read API (`bigquerystorage.googleapis.com`) and `bigquery.readsessions.create` IAM permission, `prefer_bqstorage_client=True` default, per-connection `UserWarning` REST fallback, custom `bqstorage_client`, and upstream streaming rules (multi-page results backed by a destination table stream over the Storage Read API; single-page cached responses and custom endpoints use REST).
6. **`docs/reference.rst` and `docs/conf.py`:**
   * Fix `docs/conf.py` root `autodoc` defaults instead of layering per-directive overrides: set `autoclass_content = "class"` (preventing `SafeCast` from pulling `sqlalchemy.sql.elements.Cast.__init__`'s internal Sphinx roles under `-W` and keeping `BigQueryDialect` focused on its class docstring), remove `"members": True` from `autodoc_default_options` (preventing duplicate-object `-W` failures on `.. automodule:: sqlalchemy_bigquery.geography` and eliminating `GEOGRAPHY`'s `:exclude-members:` list), and remove `"sphinx.ext.viewcode"` from `extensions` (so `__module__ = "sqlalchemy_bigquery"` never produces broken `[source]` links or `_modules/sqlalchemy_bigquery/_core/` HTML pages).
   * `docs/reference.rst` states a generic public-API boundary note (without naming literal `_core` paths in rendered prose), documents Core Public API (`.. automodule:: sqlalchemy_bigquery`, `__version__`, `BigQueryDialect`, `safe_cast`, `SafeCast`, `STRUCT`, type-table link, legacy `dialect` footnote), and documents Optional Geography (`.. automodule:: sqlalchemy_bigquery.geography`, `GEOGRAPHY`, `WKB`, `WKT`), with the `[geography]` install requirement single-sourced inside `sqlalchemy_bigquery/geography.py`'s module docstring so it survives `docfx` narrative-prose drops.
   * Delete `docs/_templates/layout.html` outright (a 2019 Alabaster fork whose sole change is the 2020 Python 2 EOL banner) and remove `templates_path` in `docs/conf.py`.

### 4. Split Doctest and CI Verification Architecture

#### CI and Doctest Pipeline

```text
nox -s unit (Python 3.11 [SA 1.4.41] .. Python 3.15 [SA 2.x])
  └── pytest tests/unit/
        ├── test_doctests.py (standard stdlib doctest, optionflags=NORMALIZE_WHITESPACE)
        │     ├── Tier A: Offline SQL/DDL Compilation Doctests (zero mocks)
        │     │     - Targets: safe_cast & STRUCT docstrings (DocTestFinder.find(obj, module=False)),
        │     │       sqlalchemy_bigquery.geography (testmod, importorskip("geoalchemy2")),
        │     │       docs/types_and_sql.rst (testfile, skipped cleanly if docs/ absent in sdist)
        │     │     - Mechanism: stmt.compile(dialect=BigQueryDialect(paramstyle="pyformat"))
        │     │       [Phase 2: create_engine("bigquery://...") once Stage 1c removes eager I/O]
        │     │
        │     └── Tier B: Execution Doctests (reuses conftest.py's faux_conn fixture)
        │           - Targets: sqlalchemy_bigquery.__doc__ (DocTestParser.get_doctest),
        │             README.rst pycon quickstart (testfile, module_relative=False)
        │           - Mechanism: seeds demo table via faux_conn.ex(...); zero duplicate mock patches
        │
        └── test_public_api.py (Python API contract & sdist-safe parity test)
              ├── Partitioned __module__ checks across sqlalchemy_bigquery.__all__ (zero "_core")
              ├── Fresh subprocess check confirming _core.testing* not in sys.modules
              ├── importlib.metadata + packaging.requirements check on extra == "all" (no pytz)
              └── README.rst == docs/README.rst regular-file parity (skipped if docs/ absent in sdist)

nox -s docs (-W)      ──► Zero Sphinx warnings, valid cross-refs, no _core in non-changelog HTML
nox -s docfx          ──► docfx YAML build exits 0 (no .. doctest:: directives)
nox -s lint_setup_py  ──► README.rst passes docutils & Pygments checks for PyPI
nox -s cover          ──► 100% branch coverage across sqlalchemy_bigquery/ (SA 1.4.41 + 2.x combined)
nox -s compliance     ──► Verifies _core.testing.{requirements,provision} under pytest -n 4
```

#### Doctest Authoring Rules

* **Why compilation doctests are split across Phase 1 and Phase 2:** In `1.19.x`, `create_engine("bigquery://...")` eagerly calls `google.auth.default()` and constructs a `bigquery.Client` inside `create_connect_args()`, which fails offline without GCP credentials. Phase 1 therefore compiles Tier A snippets with `BigQueryDialect(paramstyle="pyformat")` (avoiding `DefaultDialect`'s `"qmark"` `?` placeholder default); Phase 2 switches Tier A snippets to zero-I/O `create_engine("bigquery://...")` after Lifecycle Stage `1c`.
* **Standard `>>>` format only:** Never use Sphinx-only `.. doctest::` or `.. testsetup::` directives, which fail `nox -s docfx` and `nox -s lint_setup_py`. Use `.. code-block:: pycon` (or plain indented `>>>`) for executed `.rst` doctests, and keep non-executed snippets in `.. code-block:: python`.
* **SQLAlchemy `1.4.41` + `2.x` intersection:** Executed doctests must pass on both SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.12`–`3.15`): use `with engine.connect() as conn:`, `Table(..., MetaData(), autoload_with=engine)`, `select(col)`, and `sqlalchemy.text(...)`. Keep `SQLAlchemy 2.0.14+`-only `sqlalchemy.try_cast` in `.. code-block:: python`, pin `func.unnest` doctests to a single-table query (multi-table join `FROM` order varies between `1.4` and `2.x`), and keep `GEOGRAPHY` doctests inside `sqlalchemy_bigquery.geography` under `pytest.importorskip("geoalchemy2")`.
* **`fauxdbi` SQLite rules for Tier B:** Because `fauxdbi` executes SQL against an in-memory SQLite database via `conftest.py`'s `faux_conn` fixture (which also initializes SQLite's internal `comments` metadata table), Tier B execution doctests in `README.rst` and `sqlalchemy_bigquery.__doc__` must use a default-dataset URL (`bigquery://my-project/my_dataset`) and an unqualified table name (`Table("my_table", ...)`). BigQuery-specific SQL stays in Tier A compilation doctests rather than adding SQLite regex rewrites to `fauxdbi`.

### 5. Phased Delivery and Companion Design Alignment

#### Design Document Ownership Split (`docs/designs/`)

| Design Document | Primary Ownership |
| :--- | :--- |
| [`parsed-url-refactor.md`](./parsed-url-refactor.md) | Independent `1.19.x` internal refactor replacing `parse_url()`'s 9-tuple with the initial frozen `ParsedURL` dataclass, marking `parse_url.py` non-public (`__all__ = []`), popping legacy `QueryJobConfig` keys, tracking `user_supplied_client_present` and `unknown_query_keys`, and rejecting repeated `user_supplied_client` tuples (order-independent with Phase 1a). |
| **This design** ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)) | Three-tier visibility contract, Phase 1 `_core/` and `_core/testing/` relocation, `__module__` normalization, `setup.py` `extras["all"]` cleanup, single-source Sphinx guides (`connection.rst`, `types_and_sql.rst`, `geography.rst`, `alembic.rst`, `bqstorage.rst`), trimmed `README.rst`, `docs/reference.rst`, `docs/conf.py` / `layout.html` cleanup, `test_doctests.py`, `test_public_api.py`, and companion design path/policy alignment. |
| [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) | Upstream `google-cloud-bigquery` flat `dbapi.connect()`, Stage `1a` live-client reflection, Stage `1b` user-agent telemetry, Stage `1c` flat `ParsedURL` evolution (building on `parsed-url-refactor.md`) / flat `cparams` / `_LegacyInitConfig` / `sqlalchemy_bigquery.exceptions` (`2.x` inert retention, `3.0.0` removal) / `fauxdbi` refactor / `docs/connection.rst` update, Stage `1d` unknown query parameter warnings, and `2.0.0` cleanup. |
| [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) | OAuth scope narrowing (`bigquery.Client.SCOPE`), RFC 6749 §3.3 validation, `?client_options_scopes=` / `connect_args={"client_options_scopes": ...}`, `DefaultScopesFutureWarning`, and Phase 0a `normalize_client_options()`. |

#### Staged Rollout

* **Phase 1a (PR 1 — `_core/` Reorganization, Packaging, & Companion Design Alignment):** Execute Items 1–20 (`_core/` and `_core/testing/` moves, `__module__` normalization, `setup.py`/`setup.cfg`/`.coveragerc`, test import updates, companion design reconciliation, and release-notes migration table). Order-independent with [`parsed-url-refactor.md`](./parsed-url-refactor.md) (if `parsed-url-refactor.md` merges first, Phase 1a simply moves the refactored `parse_url.py` into `_core/parse_url.py`; if Phase 1a merges first, `parsed-url-refactor.md` applies under `_core/`). Leaves the repository buildable and passing 100% branch coverage independently.
* **Phase 1b (PR 2 — Docs Architecture, Sphinx Config, & Standard Doctests):** Execute Items 21–29 (`README.rst` trim, Sphinx guides, `docs/reference.rst`, `docs/conf.py`, `layout.html` deletion, `test_doctests.py`, and `test_public_api.py`). Leaves all unit, doctest, Sphinx `-W`, `docfx`, and `lint_setup_py` gates passing.
* **Phase 2 (Follow-Up PR — Post-Lifecycle Stage `1c`):** Execute Items 30–32 (`docs/connection.rst` flat `connect_args`/URL update if not merged inside Stage `1c`, `sqlalchemy_bigquery.exceptions` verification in `docs/reference.rst`, and Tier A doctest upgrade to zero-I/O `create_engine("bigquery://...")`).

## Alternatives Considered

### Alternative A: Move `sqlalchemy_bigquery/version.py` into `sqlalchemy_bigquery/_core/`

* **Pros:** Leaves only `__init__.py` and `geography.py` at the package top level.
* **Cons:** `setup.py` reads `sqlalchemy_bigquery/version.py` by file path, and monorepo `librarian.yaml` (`library_type: INTEGRATION`) expects `<pkg>/version.py` across sibling packages (`pandas-gbq`, `bigquery-magics`, `sqlalchemy-spanner`). Moving it risks breaking automated release PRs or causing silent version skew.
* **Reason for Rejection:** Keeping `version.py` at the package root avoids release-automation risk with minimal user-facing impact (one internal module remains at the package root, excluded from docs).

### Alternative B: Keep Private Runtime Modules at Top-Level Paths Until `2.0.0`

* **Pros:** Avoids breaking undocumented downstream imports (`sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`), preserves `1.19.0` cross-version unpickling of `STRUCT` and `_CredentialsHidingURL`, and avoids updating file paths in companion draft designs.
* **Cons:** Leaves unprefixed internal modules (`base.py`, `parse_url.py`, `provision.py`, `requirements.py`) visible at package top level through `1.x` and forces a larger refactor across new code added during Lifecycle Stages `1a`–`1d` and OAuth Scopes Phase 1.
* **Reason for Rejection:** Private internal modules carry no public compatibility contract, and no lifecycle or OAuth PRs have opened yet. Moving them into `_core/` in Phase 1a (and reconciling companion design docs in the same PR) establishes the physical boundary before new PRs open and avoids rebase conflicts across concurrent PRs.

### Alternative C: Move Compliance Test Helpers (`provision.py`, `requirements.py`) into `tests/sqlalchemy_dialect_compliance/`

* **Pros:** Excludes test helpers from PyPI wheels and uses `.coveragerc`'s existing `tests/*` omit rule.
* **Cons:** Requires turning `tests/sqlalchemy_dialect_compliance/` into an importable package (`__init__.py`), risking pytest duplicate-module collisions and `sys.path` import failures across `pytest -n 4` (`xdist`) workers when `setup.cfg` loads `requirement_cls`.
* **Reason for Rejection:** Placing `provision.py` and `requirements.py` under `sqlalchemy_bigquery/_core/testing/` hides them from top-level imports, runtime loads, and public docs while keeping `requirement_cls` resolution reliable under `xdist`, matching `sqlalchemy.testing`.

### Alternative D: Add `1.x` Compatibility Re-Export Shims (`DeprecationWarning`) for Moved Private Modules

* **Pros:** Provides a deprecation window for callers importing `sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.parse_url`, or `sqlalchemy_bigquery._helpers`.
* **Cons:** Leaves every unprefixed internal module visible at the package top level in Python and IDE autocomplete until `2.0.0`, defeating the boundary cleanup while adding temporary code that must maintain 100% branch coverage.
* **Reason for Rejection:** Private internal modules have no backward-compatibility contract; removing old paths in Phase 1a and publishing a migration table in the release notes establishes the Tier 3 boundary immediately.

### Alternative E: Optimize Documentation Structure Around `gcp-sphinx-docfx-yaml` (`docfx`) Quirks

* **Pros:** Preserves full prose formatting in current `docfx` YAML output (working around `docfx` dropping narrative prose in `reference.rst` and overwriting `__init__.py`'s docstring).
* **Cons:** Adds `docfx`-specific files and duplicated text for a toolchain the project plans to retire.
* **Reason for Rejection:** Targeting standard Sphinx (`nox -s docs -W`) and PyPI (`nox -s lint_setup_py`), single-sourcing critical notices (such as `[geography]` install instructions) in Python docstrings, and keeping `nox -s docfx` exiting `0` avoids maintenance debt without losing key user warnings.

### Alternative F: Change Optional-Extra Runtime Behavior (PEP 562 `__getattr__` Install-Hint `ImportError` for `GEOGRAPHY`)

* **Pros:** Gives users missing `[geography]` an actionable `ImportError` with the install command.
* **Cons:** Alters runtime import behavior and expands test/coverage scope beyond visibility separation and documentation.
* **Reason for Rejection:** Out of scope for this design, which documents current runtime behavior without modifying it; tracked under Future Improvements.

### Alternative G: Auto-Document All of `sqlalchemy_bigquery.__all__` via `.. automodule:: sqlalchemy_bigquery :members:`

* **Pros:** Minimal manual upkeep in `docs/reference.rst`.
* **Cons:** Fails `sphinx-build -W` by pulling upstream SQLAlchemy docstrings containing unregistered Sphinx roles for the 15 `sqlalchemy.types.*` aliases and colliding with `sqlalchemy_bigquery.geography` on conditional exports; exposes ~20 internal SQLAlchemy hooks on `BigQueryDialect`; and obscures the `BIGNUMERIC` precision/scale compilation rule.
* **Reason for Rejection:** Disabling global `members: True` in `docs/conf.py` and listing public symbols explicitly in `docs/reference.rst` (paired with a hand-authored BigQuery type-mapping table in `docs/types_and_sql.rst`) keeps `nox -s docs` (`-W`) warning-free and directs users to `create_engine()`.

### Alternative H: Run Doctests via `noxfile.py` (`sphinx-build -b doctest`) or Extend `fauxdbi` to Emulate All BigQuery SQL

* **Pros:** Uses built-in Sphinx doctest runner or executes BigQuery-specific SQL end-to-end against `fauxdbi`.
* **Cons:** `nox -s docfx` strips `sphinx.ext.doctest` (breaking `.. doctest::` directives), `nox -s docs` does not install `pytest`/`mock`, and extending SQLite-backed `fauxdbi` to emulate `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, and `FROM UNNEST(...)` adds SQLite regex rewrites that diverge from BigQuery SQL semantics and increase maintenance overhead.
* **Reason for Rejection:** Driving standard Python `doctest` from `tests/unit/test_doctests.py` (Tier A offline compilation + Tier B `faux_conn` execution) runs automatically in `nox -s unit`, `prerelease_deps`, and `core_deps_from_source` without editing `noxfile.py` or `.. doctest::` directives.

### Alternative I: Defer All Documentation Fixes Until Lifecycle Stage `1c` (Zero-I/O Lazy `create_engine()`)

* **Pros:** Writes `docs/connection.rst` and compilation doctests once instead of updating them after Stage `1c`.
* **Cons:** Leaves broken production docs live (quickstart `table().scalar()` crash, ignored `Column(..., doc=...)`, dead `geography.html`/`struct.html` links, missing extras docs) until `google-cloud-bigquery 3.48.0` and Lifecycle Stages `1a`–`1c` ship.
* **Reason for Rejection:** Shipping Phase 1 immediately (with `BigQueryDialect(paramstyle="pyformat")` compilation doctests and a `1.19.x` `docs/connection.rst`) repairs production docs now without blocking on upstream releases.

## Risks & Limits

| Risk / Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Private-import & cross-version `pickle` breakage in `1.x`** | Callers importing `sqlalchemy_bigquery.base`, `parse_url`, `_helpers`, `_struct`, `_types`, `provision`, `requirements`, or `SqlalchemyBigqueryImpl`, or unpickling `1.19.0` `STRUCT` / `_CredentialsHidingURL` objects after upgrade, raise `ModuleNotFoundError`. | Accepted `1.x` trade-off for Tier 3 internals; publish an explicit migration mapping table (including `SqlalchemyBigqueryImpl`, `_struct`, `_types`) in the Phase 1a release notes and update companion design docs to remove contradictory `1.x` `_helpers` retention claims. |
| **Interim `docfx` prose stripping on live docs** | Until `gcp-sphinx-docfx-yaml` is retired, narrative prose in `docs/reference.rst` (and `__init__.py`'s docstring) may not render identically on `cloud.google.com`. | Single-source critical opt-in notices (such as `pip install "sqlalchemy-bigquery[geography]"`) inside preserved module/class docstrings (`sqlalchemy_bigquery/geography.py`) and verify `nox -s docfx` exits `0`. |
| **PyPI sdist unit test execution (`MANIFEST.in` omits `docs/`)** | Running `pytest tests/unit` from an unpacked PyPI sdist tarball lacks `docs/*.rst` and `docs/README.rst`, which would raise `FileNotFoundError`. | Resolve paths via `Path(__file__).resolve().parents[2]` and call `pytest.skip` on `docs/`-backed tests in `test_doctests.py` and `test_public_api.py` when `docs/` is absent, keeping synthtool-managed `MANIFEST.in` untouched. |
| **Sphinx `intersphinx` network timeouts & `autodoc` `-W` failures** | Offline CI builds or unreachable external inventories (`docs.python.org`, `docs.sqlalchemy.org`, `googleapis.dev`) or inherited SQLAlchemy `__init__` roles fail `sphinx-build -W`. | Probe each `intersphinx_mapping` inventory independently with a 2-second timeout; set `autoclass_content = "class"`, drop global `members: True`, and remove `sphinx.ext.viewcode` in `docs/conf.py`. |
| **SQLAlchemy `1.4.41` / `2.x` / prerelease doctest drift** | `sqlalchemy.try_cast` is absent below `2.0.14`, multi-table `func.unnest` SQL differs across 1.4/2.x, and `BigQueryCompiler` emits trailing whitespace before `\nFROM`. | Use `optionflags=doctest.NORMALIZE_WHITESPACE`, `BigQueryDialect(paramstyle="pyformat")`, single-table `func.unnest` doctests, non-doctest `.. code-block:: python` for `try_cast`, and validate under `unit-3.11`, `unit-3.15`, and `prerelease_deps`. |
| **Live `nox -s compliance` (`xdist`) verification of `_core.testing`** | Moving `provision.py` and `requirements.py` under `_core/testing/` changes `setup.cfg`'s `requirement_cls`; `packages/sqlalchemy-bigquery` has no `owlbot.py`/`.owlbot.yaml` (direct `.coveragerc` edits persist), but `pytest -n 4` worker resolution requires live execution. | Run `nox -s compliance` with `GOOGLE_APPLICATION_CREDENTIALS` during Phase 1a verification before merge. |
| **Phase 1 ↔ Lifecycle Stage `1b`/`1c` sequencing** | If Stage `1b` lands before Phase 1b, `README.rst` edits could conflict or duplicate `scripts/check_readme_parity.py`. | Phase 1a updates `engine-and-connection-lifecycle.md` upfront so Stage `1c` targets `docs/connection.rst` and Stage `1b` skips creating a duplicate parity script. |

## Non-Functional Requirements

* **Backward Compatibility, Rollout, and Rollback:**
  * All documented Tier 1 and Tier 2 public APIs (`sqlalchemy_bigquery.__all__`, `sqlalchemy_bigquery.geography`, SQLAlchemy `bigquery` entry point, Alembic auto-registration, and optional extra runtime behavior) remain backward-compatible.
  * Removing `"tests"` from `extras["all"]` in `setup.py` removes transitive `pytz` from `pip install "sqlalchemy-bigquery[all]"` (noted in release notes). `extras["tests"]` remains defined in `setup.py` through `1.x`.
  * Because Phase 1 makes no schema or persistent-state changes, rollback is a standard `git revert` of the Phase 1a/1b PR(s).
* **Quality, Coverage, and Build Gates:**
  * Maintain 100% branch coverage across `sqlalchemy_bigquery/` (`nox -s cover`, `.coveragerc`: `branch = True`, `fail_under = 100`) across combined Python 3.11 (`sqlalchemy==1.4.41`) and Python 3.15 (`sqlalchemy 2.x`) runs.
  * Maintain zero Sphinx warnings (`nox -s docs` with `-W`), zero `docfx` build errors (`nox -s docfx`), `docutils` PyPI reST validity (`nox -s lint_setup_py`), byte-identical regular files for `README.rst` and `docs/README.rst`, `tests/unit/test_doctests.py` asserting `attempted > 0 and failed == 0`, and zero `"sqlalchemy_bigquery._core"` references in non-changelog Sphinx HTML.
* **Security and Privacy:**
  * Preserve credential-safety warnings in `README.rst` and `docs/connection.rst` (recommending Application Default Credentials over embedding private keys in `credentials_base64` or API keys in `client_options_api_key`, and never printing real credentials in examples).

## Additional Resources

* Companion `ParsedURL` refactor design: [`parsed-url-refactor.md`](./parsed-url-refactor.md)
* Companion lifecycle design: [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)
* Companion OAuth scopes design: [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* Contributor design doc index: [`docs/designs/README.md`](./README.md)
* Package entry points, extras, and config: [`setup.py`](../../setup.py), [`setup.cfg`](../../setup.cfg), [`.coveragerc`](../../.coveragerc), [`noxfile.py`](../../noxfile.py), [`.repo-metadata.json`](../../.repo-metadata.json), [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py)
* Current end-user docs and Sphinx config: [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/alembic.rst`](../alembic.rst), [`docs/conf.py`](../conf.py), [`docs/_templates/layout.html`](../_templates/layout.html)
* Test harnesses and compliance config: [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), [`tests/unit/conftest.py`](../../tests/unit/conftest.py), [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py)

## Future Improvements

* **Install-hint `ImportError` for `[geography]` via PEP 562 `__getattr__`:** Replace the silent omission of `GEOGRAPHY`, `WKB`, and `WKT` from `sqlalchemy_bigquery.__all__` with a module-level `__getattr__` raising an `ImportError` instructing users to run `pip install "sqlalchemy-bigquery[geography]"`.
* **Enable `[alembic]` in system-test CI (`noxfile.py`):** Add `"alembic"` to `SYSTEM_TEST_EXTRAS_BY_PYTHON` (the per-Python extras mapping in `noxfile.py`'s `system` session) so `tests/system/test_alembic.py` executes in `nox -s system` rather than skipping via `pytest.importorskip("alembic")`.
* **BigQuery `JSON` column reflection:** Add `"JSON": sqlalchemy.types.JSON` to `sqlalchemy_bigquery._core.types._type_map` (and evaluate exporting `JSON` in `sqlalchemy_bigquery.__all__`) so reflecting a BigQuery `JSON` column stops emitting `SAWarning` and falling back to `NullType`.
* **Retire `docs/README.rst` duplication after `docfx` migration:** Once the repository migrates off `gcp-sphinx-docfx-yaml`, evaluate replacing duplicated `docs/README.rst` with a Sphinx `.. include::` or dedicated Sphinx landing page.
* **Remove `extras["tests"]` from `setup.py` in `2.0.0`:** Move `pytz` directly into `noxfile.py` and delete `extras["tests"]` from `setup.py` so PyPI metadata contains only user-facing extras.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify

#### Phase 1a (PR 1) — Package Reorganization, Packaging, Test Imports, & Companion Design Alignment

##### 1. [`sqlalchemy_bigquery/_core/__init__.py`](../../sqlalchemy_bigquery/_core/__init__.py) (Create)

* **Type / Scope:** Private subpackage marker.
* **Proposed Changes:** Add an internal-only module docstring stating that `sqlalchemy_bigquery._core` is private and not part of the public API, and define `__all__ = []`.

##### 2. [`sqlalchemy_bigquery/_core/base.py`](../../sqlalchemy_bigquery/_core/base.py) (Move from `sqlalchemy_bigquery/base.py` & Modify)

* **Type / Scope:** Private core dialect, compilers, `SafeCast`, `safe_cast`, `unnest`, and conditional Alembic hooks.
* **Proposed Changes:**
  * Add an internal-only module docstring noting that callers should import public symbols (`BigQueryDialect`, `SafeCast`, `safe_cast`) from `sqlalchemy_bigquery`.
  * Update sibling relative imports to `from . import helpers, struct, types` and `from .parse_url import parse_url`, and update internal references (`_helpers.` → `helpers.`, `_struct.` → `struct.`, `_types.` → `types.`).
  * Retain the existing 35-line `try: import alembic # noqa` / `except ImportError: # pragma: NO COVER` block (`SqlalchemyBigqueryImpl`, `visit_column_name`, `visit_column_type`) intact in `_core/base.py`.
  * Update `BigQueryDialect.__doc__` to replace the GitHub-only `docs/designs/engine-and-connection-lifecycle.md` link with instructions directing users to `sqlalchemy.create_engine("bigquery://...")` and `https://googleapis.dev/python/sqlalchemy-bigquery/latest/connection.html`.
  * Preserve and extend `safe_cast`'s existing Google-style docstring with a `>>>` Tier A offline compilation doctest using `BigQueryDialect(paramstyle="pyformat")`.
  * Add a docstring to `unnest` documenting `sqlalchemy.func.unnest` usage and the dialect-load import precondition.

##### 3. [`sqlalchemy_bigquery/_core/parse_url.py`](../../sqlalchemy_bigquery/_core/parse_url.py) (Move from `sqlalchemy_bigquery/parse_url.py` & Modify)

* **Type / Scope:** Private URL parser.
* **Proposed Changes:** Relocate into `_core/`, preserving or adding the internal-only module docstring and `__all__ = []` (already added if [`parsed-url-refactor.md`](./parsed-url-refactor.md) merged first). Keep runtime parsing logic unchanged (the initial 9-tuple-to-`ParsedURL` refactor is owned by [`parsed-url-refactor.md`](./parsed-url-refactor.md), order-independent with Phase 1a; subsequent flat-`cparams` URL expansion is owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1c`).

##### 4. [`sqlalchemy_bigquery/_core/helpers.py`](../../sqlalchemy_bigquery/_core/helpers.py) (Move from `sqlalchemy_bigquery/_helpers.py` & Modify)

* **Type / Scope:** Private client-creation and regex helpers.
* **Proposed Changes:** Relocate and drop the redundant leading underscore; add an internal-only module docstring. Keep helper signatures and runtime behavior unchanged.

##### 5. [`sqlalchemy_bigquery/_core/struct.py`](../../sqlalchemy_bigquery/_core/struct.py) (Move from `sqlalchemy_bigquery/_struct.py` & Modify)

* **Type / Scope:** Private implementation module for public `STRUCT` type.
* **Proposed Changes:**
  * Relocate and drop the redundant leading underscore (`from .base import BigQueryDialect` stays valid inside `_core/`).
  * Rewrite `STRUCT.__doc__`: remove the 404 `https://googleapis.dev/python/sqlalchemy-bigquery/latest/struct.html` link; document keyword (`STRUCT(a=String, b=Integer)`) and positional tuple (`STRUCT(("from", Integer))`) constructor forms, bracket and attribute subfield access, and the `[A-Za-z0-9_]+` bind-parameter field restriction; and add a `>>>` Tier A offline compilation doctest using `BigQueryDialect(paramstyle="pyformat")`.

##### 6. [`sqlalchemy_bigquery/_core/types.py`](../../sqlalchemy_bigquery/_core/types.py) (Move from `sqlalchemy_bigquery/_types.py` & Modify)

* **Type / Scope:** Private type map and reflection helpers.
* **Proposed Changes:**
  * Relocate and drop the redundant leading underscore; add an internal-only module docstring.
  * Update relative imports to `from ..geography import GEOGRAPHY` (preserving `except ImportError:  # pragma: NO COVER`) and `from .struct import STRUCT`, and preserve `# pragma: NO COVER` on the `except NameError:` guard in `_type_map` initialization.

##### 7. [`sqlalchemy_bigquery/_core/testing/__init__.py`](../../sqlalchemy_bigquery/_core/testing/__init__.py) (Create)

* **Type / Scope:** Private compliance test-helper subpackage marker.
* **Proposed Changes:** Add an internal-only module docstring stating that `_core.testing` holds SQLAlchemy compliance test helpers and is never imported at runtime, and define `__all__ = []`.

##### 8. [`sqlalchemy_bigquery/_core/testing/provision.py`](../../sqlalchemy_bigquery/_core/testing/provision.py) (Move from `sqlalchemy_bigquery/provision.py` & Modify)

* **Type / Scope:** Private SQLAlchemy compliance dataset provisioning hooks.
* **Proposed Changes:** Relocate into `_core/testing/` and add an internal-only module docstring. Keep provisioning logic unchanged.

##### 9. [`sqlalchemy_bigquery/_core/testing/requirements.py`](../../sqlalchemy_bigquery/_core/testing/requirements.py) (Move from `sqlalchemy_bigquery/requirements.py` & Modify)

* **Type / Scope:** Private SQLAlchemy compliance capability matrix.
* **Proposed Changes:** Relocate into `_core/testing/` and add an internal-only module docstring noting exclusion from runtime use and public docs. Keep requirement properties unchanged.

##### 10. [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py) (Modify)

* **Type / Scope:** Tier 1 public package root.
* **Proposed Changes:**
  * Update imports to `from ._core.types import (...)` and `from ._core.base import BigQueryDialect, SafeCast, dialect, safe_cast`; keep `from .version import __version__` and the conditional `from .geography import GEOGRAPHY, WKB, WKT` unchanged.
  * Set `__module__ = "sqlalchemy_bigquery"` on dialect-defined public exports only (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`). Do **not** alter `__module__` on the 15 upstream `sqlalchemy.types.*` aliases.
  * Expand the module docstring to state the three-tier public API contract (directing users to `sqlalchemy.create_engine("bigquery://...")` and Alembic) with a `>>>` Tier B execution doctest (using `bigquery://my-project/my_dataset` and unqualified table `my_table`, executed via `DocTestParser` in `tests/unit/test_doctests.py`).

##### 11. [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py) (Modify)

* **Type / Scope:** Tier 2 public optional submodule (`[geography]`).
* **Proposed Changes:**
  * Add a module docstring stating that this submodule requires `pip install "sqlalchemy-bigquery[geography]"` and exports `GEOGRAPHY`, `WKB`, and `WKT` (single-sourcing the install requirement so it renders across `help()`, Sphinx HTML, and `docfx`).
  * Update `GEOGRAPHY.__doc__`: replace `column(GEOGRAPHY)` with `Column(GEOGRAPHY)`, keep the HTTPS link `https://googleapis.dev/python/sqlalchemy-bigquery/latest/geography.html` (generated from `docs/geography.rst`), note fixed SRID 4326, and replace the incomplete `class Lake(Base):` snippet (which lacks a primary key) with a `>>>` Tier A offline compilation doctest compiling a SQLAlchemy Core `Table("lakes", MetaData(), Column("name", String), Column("geog", GEOGRAPHY))` `CreateTable` statement against `BigQueryDialect(paramstyle="pyformat")`.
  * Convert bare `<https://...>` URLs in `WKB.__doc__` and `WKT.__doc__` to named reST hyperlinks and standardize `"Geoalchemy2"` casing to `"GeoAlchemy2"`.

##### 12. [`sqlalchemy_bigquery/version.py`](../../sqlalchemy_bigquery/version.py) (Modify — remains at package root)

* **Type / Scope:** Tier 3 release metadata module.
* **Proposed Changes:** Add a one-line internal-only module docstring directing callers to `sqlalchemy_bigquery.__version__`. Keep `__version__` format and file path untouched for `setup.py` and monorepo `librarian.yaml`.

##### 13. [`setup.py`](../../setup.py) (Modify)

* **Type / Scope:** Python packaging and extras metadata.
* **Proposed Changes:**
  * Keep `extras["tests"]` defined through `1.x` (marked with an internal-only comment noting `noxfile.py` and `1.x` SemVer compatibility).
  * Build `extras["all"]` as `sorted(set(itertools.chain.from_iterable(v for k, v in extras.items() if k != "tests")))` so `[all]` includes only Tier 2 user extras (`geography`, `alembic`, `bqstorage`) and drops transitive `pytz`.
  * Replace the `"Keep the no-op bqstorage extra"` comment with a description of the optional BigQuery Storage Read API dependencies.
  * Fix the `package_dir` key typo (`"sqlalchemy-bigquery"` → `"sqlalchemy_bigquery"`) and remove deprecated `tests_require`.
  * Verify `packages` discovery (`setuptools.find_namespace_packages()` filtered by `startswith("sqlalchemy_bigquery")`) includes `sqlalchemy_bigquery`, `sqlalchemy_bigquery._core`, and `sqlalchemy_bigquery._core.testing` alongside `sqlalchemy_bigquery_vendored`.

##### 14. [`setup.cfg`](../../setup.cfg) (Modify)

* **Type / Scope:** SQLAlchemy compliance runner configuration.
* **Proposed Changes:** Update `[sqla_testing]` `requirement_cls` from `sqlalchemy_bigquery.requirements:Requirements` to `sqlalchemy_bigquery._core.testing.requirements:Requirements`.

##### 15. [`.coveragerc`](../../.coveragerc) (Modify)

* **Type / Scope:** Branch coverage enforcement (`fail_under = 100`).
* **Proposed Changes:** Update both `[run]` and `[report]` `omit` entries from `sqlalchemy_bigquery/requirements.py` to `sqlalchemy_bigquery/_core/testing/requirements.py`. Keep `*/core/*.py` intact (it does not match `_core/`).

##### 16. [`tests/unit/conftest.py`](../../tests/unit/conftest.py) & [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify)

* **Type / Scope:** Shared unit test fixtures and fake DB-API.
* **Proposed Changes:** Update imports and `mock.patch` targets from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery._helpers` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.helpers`.

##### 17. Existing Unit Test Import Updates (Modify)

* **Type / Scope:** Unit test suites importing relocated private modules.
* **Proposed Changes:** Update internal module imports and `mock.patch` targets to `sqlalchemy_bigquery._core.*` in:
  * [`tests/unit/test_alembic.py`](../../tests/unit/test_alembic.py) (`visit_column_name`, `visit_column_type` from `sqlalchemy_bigquery._core.base`)
  * [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py) (`BigQueryTypeCompiler` from `sqlalchemy_bigquery._core.base`)
  * [`tests/unit/test_dialect_types.py`](../../tests/unit/test_dialect_types.py) (`importlib.import_module("sqlalchemy_bigquery._core.types")`)
  * [`tests/unit/test_engine.py`](../../tests/unit/test_engine.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`, `sqlalchemy_bigquery.BigQueryDialect`)
  * [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (`sqlalchemy_bigquery._core.helpers`)
  * [`tests/unit/test_like_reescape.py`](../../tests/unit/test_like_reescape.py) (`sqlalchemy_bigquery._core.base`)
  * [`tests/unit/test_parse_url.py`](../../tests/unit/test_parse_url.py) (`sqlalchemy_bigquery._core.parse_url`)
  * [`tests/unit/test_provision.py`](../../tests/unit/test_provision.py) (`sqlalchemy_bigquery._core.testing.provision`)
  * [`tests/unit/test_sqlalchemy_bigquery.py`](../../tests/unit/test_sqlalchemy_bigquery.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`, updating `test_follow_dialect_attribute_convention` to verify `sqlalchemy_bigquery.dialect` and `sqlalchemy_bigquery._core.base.dialect`)
  * [`tests/unit/test__types.py`](../../tests/unit/test__types.py) (`sqlalchemy_bigquery._core.types`)
  * [`tests/unit/test_universe_domain.py`](../../tests/unit/test_universe_domain.py) (`sqlalchemy_bigquery._core.base`, `sqlalchemy_bigquery._core.helpers`)

##### 18. System and Compliance Test Updates (Modify)

* **Type / Scope:** System and SQLAlchemy dialect compliance suites.
* **Proposed Changes:**
  * [`tests/system/test_alembic.py`](../../tests/system/test_alembic.py): remove the redundant `from sqlalchemy_bigquery.base import SqlalchemyBigqueryImpl` import and no-op `op.implementation_for(SqlalchemyBigqueryImpl)` call so the test exercises automatic Alembic registration without private imports.
  * [`tests/system/test_helpers.py`](../../tests/system/test_helpers.py): update import to `sqlalchemy_bigquery._core.helpers`.
  * [`tests/sqlalchemy_dialect_compliance/conftest.py`](../../tests/sqlalchemy_dialect_compliance/conftest.py): update imports and references from `sqlalchemy_bigquery.base` and `sqlalchemy_bigquery.provision` to `sqlalchemy_bigquery._core.base` and `sqlalchemy_bigquery._core.testing.provision`.

##### 19. Companion Design Reconciliation: [`parsed-url-refactor.md`](./parsed-url-refactor.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md), & [`docs/designs/README.md`](./README.md) (Modify)

* **Type / Scope:** Contributor design documentation alignment (reconciling private module moves and doc ownership in `1.x`).
* **Proposed Changes:**
  * In [`parsed-url-refactor.md`](./parsed-url-refactor.md) *(only if it has not yet merged before Phase 1a)*:
    * Update tracked file paths from `sqlalchemy_bigquery/{parse_url,base}.py` to `sqlalchemy_bigquery/_core/{parse_url,base}.py` and test import paths to `sqlalchemy_bigquery._core.parse_url`.
  * In [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md):
    * Update all tracked file paths from `sqlalchemy_bigquery/{base,parse_url,_helpers,_struct,_types,provision,requirements}.py` to `sqlalchemy_bigquery/_core/{base,parse_url,helpers,struct,types,testing/provision,testing/requirements}.py`.
    * Update Stage `1c` (`_helpers.py`) and Stage `2` deletion notes to drop the `1.x` external backward-compatibility retention rationale for `_helpers.create_bigquery_client()` and `_helpers.SCOPES` (noting `_core/helpers.py` is private Tier 3; Stage `1c` retains internal helpers only if needed by `BigQueryDialect.connect()` or unit tests).
    * Update Stage `1b` (`check_readme_parity.py`) so it does not duplicate `README.rst` parity already enforced in `tests/unit/test_public_api.py` (or cross-reference the single parity check).
    * Update Stage `1c` (`README.rst`) so Stage `1c` updates `docs/connection.rst` as the canonical connection guide (plus a brief `README.rst` quickstart/link update) instead of duplicating a full connection manual into `README.rst`.
    * Update stale deferred-policy notes in `Future Improvements` and `Explicitly Untouched Files` to cross-reference `public-api-extras-and-private-internals.md`.
  * In [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md):
    * Update tracked file paths to `sqlalchemy_bigquery/_core/{base,parse_url,helpers,testing/provision,testing/requirements}.py` and drop stale `1.x` external-caller compatibility claims for `_helpers.create_bigquery_client()`. (Note: `2.x` inert retention / `3.0.0` removal for retired warning classes is already present in `HEAD`; full Stage `1a`–`1d` reconciliation remains owned by `engine-and-connection-lifecycle.md`.)
  * In [`docs/designs/README.md`](./README.md):
    * Update the existing table row for `public-api-extras-and-private-internals.md` to reflect Phase 1a/1b and single-source `docs/connection.rst` ownership.

##### 20. Release Notes Guidance (Included in Phase 1a PR description for release-PR generation; do not hand-edit generated `CHANGELOG.md` / `docs/CHANGELOG.md`)

* **Type / Scope:** End-user upgrade communication.
* **Proposed Changes:** Provide a migration table in the PR release-notes block mapping removed private module paths (`sqlalchemy_bigquery.base`, `sqlalchemy_bigquery.base.SqlalchemyBigqueryImpl`, `sqlalchemy_bigquery.parse_url`, `sqlalchemy_bigquery._helpers`, `sqlalchemy_bigquery._struct`, `sqlalchemy_bigquery._types`, `sqlalchemy_bigquery.provision`, `sqlalchemy_bigquery.requirements`) to public replacements (`sqlalchemy_bigquery.BigQueryDialect`, remove explicit `SqlalchemyBigqueryImpl` import as registration is automatic, `sqlalchemy.create_engine()`, `sqlalchemy_bigquery.STRUCT`, `sqlalchemy_bigquery.<TYPE>`, `sqlalchemy_bigquery.__version__`), noting the cross-version `1.19.0` unpickling caveat for `STRUCT`/`_CredentialsHidingURL` and that `sqlalchemy-bigquery[all]` no longer installs `pytz`.

#### Phase 1b (PR 2) — End-User Docs, Sphinx Configuration, & Verification Tests

##### 21. [`README.rst`](../../README.rst) & [`docs/README.rst`](../README.rst) (Modify — byte-identical `100644` regular files)

* **Type / Scope:** Concise PyPI landing page and `docfx` mirrored README (pure `docutils` reST with canonical `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` links and zero Sphinx-only roles or `.. doctest::` directives).
* **Proposed Changes:**
  * Trim duplicated connection and DDL subsections so `docs/connection.rst` and `docs/types_and_sql.rst` are the single canonical references, keeping `README.rst` focused on installation, quickstart, optional extras, and links to Sphinx guides.
  * Replace the SQLAlchemy 2.x-incompatible quickstart with a single `.. code-block:: pycon` doctest block using a default-dataset URL and unqualified table name so `faux_conn` executes it cleanly on SQLAlchemy `1.4.41` and `2.x`:
    ```rst
    .. code-block:: pycon

        >>> from sqlalchemy import MetaData, Table, create_engine, func, select
        >>> engine = create_engine("bigquery://my-project/my_dataset")
        >>> table = Table("my_table", MetaData(), autoload_with=engine)
        >>> with engine.connect() as conn:
        ...     count = conn.execute(select(func.count()).select_from(table)).scalar()
        >>> count
        3
    ```
    Keep all other `README.rst` code examples in non-executed `.. code-block:: python` blocks (never putting `>>>` inside `.. code-block:: python`, which fails Pygments checks in `lint_setup_py`).
  * Fix stale URLs (`docs.sqlalchemy.org/en/20/dialects/`, `bigquerystorage.googleapis.com` for Storage API enablement vs. `bigquery.googleapis.com` for BigQuery API, current `cloud.google.com` / `googleapis.dev` links), `SQLAlchemy` capitalization, tab indentation, and `Column(..., doc=...)` → `Column(..., comment=...)`.
  * Add a shell-quoted **Optional Extras** install summary covering `"sqlalchemy-bigquery[geography]"`, `"sqlalchemy-bigquery[alembic]"`, `"sqlalchemy-bigquery[bqstorage]"`, and `"sqlalchemy-bigquery[all]"`.
  * Add a **Public API vs. Internal Modules** note (phrased generically without naming literal `_core` paths) and links to `https://googleapis.dev/python/sqlalchemy-bigquery/latest/{connection,types_and_sql,geography,alembic,bqstorage,reference}.html`.

##### 22. [`docs/index.rst`](../index.rst) (Modify)

* **Type / Scope:** Sphinx root landing page.
* **Proposed Changes:** Add an H1 heading (`SQLAlchemy Dialect for BigQuery`), a three-tier orientation paragraph, and four caption-grouped `toctree` blocks:
  * `User Guide`: `Quickstart <README>` (explicit title avoids repeating the root H1 in the sidebar), `connection`, `types_and_sql`
  * `Optional Extras`: `geography`, `alembic`, `bqstorage`
  * `API Reference`: `reference`
  * `Release Notes`: `CHANGELOG.md`

##### 23. [`docs/connection.rst`](../connection.rst) (Create)

* **Type / Scope:** Single canonical Tier 1 connection configuration guide (`1.19.x` baseline in Phase 1b).
* **Proposed Changes:** Create an H1 (`=`) / H2 (`-`) / H3 (`^`) guide covering:
  * `bigquery://[project]/[dataset]` and three-slash `bigquery:///?...` URL syntax.
  * All 6 non-`QueryJobConfig` URL query parameters in `1.19.x` (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) plus URL `QueryJobConfig` query parameters.
  * All `1.19.x` `create_engine()` dialect kwargs (`arraysize`, `list_tables_page_size`, `location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`).
  * `connect_args` (`client`, `bqstorage_client`, `prefer_bqstorage_client`), explicitly documenting that `1.19.x` requires `?user_supplied_client=true` with `connect_args={"client": my_client}` to avoid eager ADC authentication (and raises `ValueError` if `client` is omitted or `None`).
  * `1.19.x` URL-vs-kwarg precedence rules (URL overrides `arraysize`, `list_tables_page_size`, and `location`; kwargs override URL for `credentials_*`) and `_CredentialsHidingURL` masking of `credentials_base64`.
  * `execution_options(job_config=...)` (noting it applies to `do_execute()` only, not `do_executemany()` or `do_execute_no_params()`).
  * Credential-safety guidance (preferring ADC over `credentials_base64`) and threading / `os.fork()` behavior.

##### 24. [`docs/types_and_sql.rst`](../types_and_sql.rst) (Create)

* **Type / Scope:** Single canonical Tier 1 tables, BigQuery types, SQL constructs, and dialect limitations guide.
* **Proposed Changes:**
  * Document all `Table(..., bigquery_*)` options (`bigquery_description` / `comment`, `bigquery_friendly_name`, `bigquery_expiration_timestamp`, `bigquery_require_partition_filter`, `bigquery_default_rounding_mode`, `bigquery_time_partitioning` including the `DATE` `MONTH`/`YEAR`-only granularity constraint, `bigquery_range_partitioning`, `bigquery_clustering_fields`) and `Column(..., comment=...)`.
  * Add a hand-authored **BigQuery ↔ SQLAlchemy Type Mapping** table covering all 17 exported BigQuery type names (15 upstream `sqlalchemy.types.*` aliases plus `STRUCT` and `RECORD`), documenting the `BIGNUMERIC` rule (`precision > 38` or `scale > 9`), `sqlalchemy.JSON` DDL/query support and `NullType` reflection caveat, and `GEOGRAPHY` (linking to `geography.rst`).
  * Document `STRUCT`/`RECORD` constructors, subfield access, and `[A-Za-z0-9_]+` bindparam field restriction; `safe_cast` and `sqlalchemy.try_cast` (`SQLAlchemy 2.0.14+`, in a non-doctest `.. code-block:: python` block so `unit-3.11` passes); and `func.unnest` (`.alias(...).column` / `.column_valued()` and dialect-load precondition). Include `.. code-block:: pycon` Tier A offline compilation doctests using `BigQueryDialect(paramstyle="pyformat")` (pinning `func.unnest` to a single-table query and keeping `GEOGRAPHY` out of `>>>` blocks here).
  * Add a **Dialect Limitations** table (dropped PK/FK/Unique constraints, no indexes, no multi-statement transactions or `SAVEPOINT`, no autoincrement, no `create_async_engine()`).

##### 25. [`docs/geography.rst`](../geography.rst) (Create), [`docs/alembic.rst`](../alembic.rst) (Modify), & [`docs/bqstorage.rst`](../bqstorage.rst) (Create)

* **Type / Scope:** Tier 2 Optional Extra user guides.
* **Proposed Changes:**
  * [`docs/geography.rst`](../geography.rst) (Create — resolves the 404 `geography.html` link): document `pip install "sqlalchemy-bigquery[geography]"`, canonical `from sqlalchemy_bigquery.geography import GEOGRAPHY, WKB, WKT` usage (noting conditional root re-exports remain for compatibility), `ST_*` spatial functions, fixed SRID 4326, GCP API note (no APIs beyond BigQuery), link to `reference.rst`, and missing-extra behavior (`ModuleNotFoundError` for `geoalchemy2` on submodule import, `ImportError` on root import, `SAWarning` → `NullType` on reflection).
  * [`docs/alembic.rst`](../alembic.rst) (Modify): standardize heading adornment (`=` H1, `-` H2), add `pip install "sqlalchemy-bigquery[alembic]"`, add minimal `alembic.ini` (`sqlalchemy.url = bigquery://...`) and `env.py` setup, document automatic dialect registration on load, add `new_column_name` to `alter_column(...)`, note GCP API requirements (none beyond BigQuery) and missing-extra behavior (silent skip of Alembic dialect registration), fix typos (`shemas` → `schemas`, `constrains` → `constraints`) and `` `execute` `` → `` ``execute`` ``, and link to DDL limitations in `types_and_sql.rst`.
  * [`docs/bqstorage.rst`](../bqstorage.rst) (Create): document `pip install "sqlalchemy-bigquery[bqstorage]"`, BigQuery Storage Read API enablement (`bigquerystorage.googleapis.com`) and `bigquery.readsessions.create` IAM permission, `prefer_bqstorage_client=True` default, per-connection `UserWarning` REST fallback when absent, disabling via `connect_args={"prefer_bqstorage_client": False}`, custom `connect_args={"bqstorage_client": ...}`, and multi-page destination-table streaming vs. single-page REST cache and custom endpoint fallback.

##### 26. [`docs/reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Manually maintained Tier 1 and Tier 2 Python API reference.
* **Proposed Changes:**
  * Standardize heading adornment (`=` H1, `-` H2, `^` H3) and add an opening stability note stating that symbols documented on this page (`sqlalchemy_bigquery.__all__` and documented public submodules) form the public Python API and all underscore-prefixed internal modules, `version.py`, unlisted modules, and vendored packages are private (never printing the literal string `sqlalchemy_bigquery._core`).
  * Use the following explicit reST directive structure (backed by `docs/conf.py`'s `autoclass_content = "class"` and opt-in members):
    ```rst
    Core Public API
    ---------------

    .. automodule:: sqlalchemy_bigquery

    .. autodata:: sqlalchemy_bigquery.__version__

    .. autoclass:: sqlalchemy_bigquery.BigQueryDialect()

    .. autofunction:: sqlalchemy_bigquery.safe_cast

    .. autoclass:: sqlalchemy_bigquery.SafeCast

    .. autoclass:: sqlalchemy_bigquery.STRUCT
    ```
    Include a note that `RECORD` aliases `STRUCT`, a `:doc:` cross-reference to the BigQuery SQL type-mapping table in `types_and_sql.rst` (instead of generating autodoc entries for the 15 upstream `sqlalchemy.types.*` aliases), and a footnote that legacy `dialect` is retained as a SQLAlchemy entry-point alias.
  * Under **Optional Extra: Geography (`sqlalchemy_bigquery.geography`)**, place `.. automodule:: sqlalchemy_bigquery.geography` (rendering the module docstring's `pip install "sqlalchemy-bigquery[geography]"` notice across both Sphinx HTML and `docfx`) followed by explicit `.. autoclass::` directives:
    ```rst
    .. automodule:: sqlalchemy_bigquery.geography

    .. autoclass:: sqlalchemy_bigquery.geography.GEOGRAPHY

    .. autoclass:: sqlalchemy_bigquery.geography.WKB
       :members: wkt

    .. autoclass:: sqlalchemy_bigquery.geography.WKT
       :members: wkb
    ```

##### 27. [`docs/conf.py`](../conf.py) (Modify) & [`docs/_templates/layout.html`](../_templates/layout.html) (Delete)

* **Type / Scope:** Sphinx build configuration and obsolete template removal.
* **Proposed Changes:**
  * Delete [`docs/_templates/layout.html`](../_templates/layout.html) outright (sole file in `docs/_templates/`) and remove `templates_path = ["_templates"]` in `docs/conf.py`.
  * Import `__version__` from `sqlalchemy_bigquery.version` (zero dialect-import side effects) to populate `release` and `version` instead of `""`.
  * Set `autoclass_content = "class"`, remove `"members": True` from `autodoc_default_options`, and remove `"sphinx.ext.viewcode"` from `extensions`.
  * Update `html_theme_options["github_repo"]` from `"python-bigquery-sqlalchemy"` to `"google-cloud-python"`.
  * Replace the single `try`/`except` block around `intersphinx_mapping["python"]` with an independent per-inventory probe loop over `("python", "https://docs.python.org/3/")`, `("sqlalchemy", "https://docs.sqlalchemy.org/en/20/")`, and `("google-cloud-bigquery", "https://googleapis.dev/python/bigquery/latest/")` probing `<url>objects.inv` with `timeout=2`, so one unreachable host never drops the others and offline builds pass `-W`.
  * Audit `suppress_warnings = ["ref.python"]` under `nox -s docs` (`-W`); remove it if zero warnings occur or retain it with a justification comment if external monorepo targets collide.

##### 28. [`tests/unit/test_doctests.py`](../../tests/unit/test_doctests.py) (Create)

* **Type / Scope:** Unit-test runner executing standard Python `doctest` across Python 3.11–3.15 (`nox -s unit`, `prerelease_deps`, `core_deps_from_source`) without editing `noxfile.py`.
* **Proposed Changes:**
  * Resolve repo paths via `REPO_ROOT = Path(__file__).resolve().parents[2]` and pass `optionflags=doctest.NORMALIZE_WHITESPACE` on all runners.
  * **Tier A (Offline SQL/DDL compilation doctests — zero mocks):**
    * Run `doctest.DocTestFinder().find(obj, module=False)` + `doctest.DocTestRunner(optionflags=doctest.NORMALIZE_WHITESPACE)` directly on `[sqlalchemy_bigquery.safe_cast, sqlalchemy_bigquery.STRUCT]`, asserting `result.attempted > 0 and result.failed == 0`.
    * Run `doctest.testmod(sqlalchemy_bigquery.geography, optionflags=doctest.NORMALIZE_WHITESPACE)` guarded by `pytest.importorskip("geoalchemy2")`, asserting `result.attempted > 0 and result.failed == 0`.
    * Run `doctest.testfile(str(path), module_relative=False, optionflags=doctest.NORMALIZE_WHITESPACE)` on `REPO_ROOT / "docs" / "types_and_sql.rst"` (calling `pytest.skip` if `path` does not exist in an sdist), asserting `result.attempted > 0 and result.failed == 0`.
  * **Tier B (Execution doctests — reusing `conftest.py`'s `faux_conn` fixture):**
    * Accept the existing `faux_conn` fixture (avoiding duplicate DB-API `mock.patch` setup), seed the quickstart demo table via `faux_conn.ex("CREATE TABLE my_table (id INTEGER)")` and `faux_conn.ex("INSERT INTO my_table VALUES (1), (2), (3)")`.
    * Execute `sqlalchemy_bigquery.__doc__` via `doctest.DocTestParser().get_doctest(sqlalchemy_bigquery.__doc__, globs={}, name="sqlalchemy_bigquery", filename=sqlalchemy_bigquery.__file__, lineno=0)` + `doctest.DocTestRunner(optionflags=doctest.NORMALIZE_WHITESPACE)` (not `doctest.testmod(sqlalchemy_bigquery)`), asserting `result.attempted > 0 and result.failed == 0`.
    * Execute `doctest.testfile(str(REPO_ROOT / "README.rst"), module_relative=False, optionflags=doctest.NORMALIZE_WHITESPACE)`, asserting `result.attempted > 0 and result.failed == 0`.

##### 29. [`tests/unit/test_public_api.py`](../../tests/unit/test_public_api.py) (Create)

* **Type / Scope:** Public API boundary, packaging extras, and `README.rst` parity contract tests.
* **Proposed Changes:**
  * Assert partitioned `__module__` invariants across every name in `sqlalchemy_bigquery.__all__`:
    * Core dialect-defined exports (`BigQueryDialect`, `SafeCast`, `safe_cast`, `STRUCT`, `RECORD`) and `sqlalchemy_bigquery.dialect` report `__module__ == "sqlalchemy_bigquery"`.
    * Optional geography exports (`GEOGRAPHY`, `WKB`, `WKT`, when present in `__all__`) report `__module__ == "sqlalchemy_bigquery.geography"`.
    * The 15 upstream SQLAlchemy type aliases (`ARRAY`, `BIGNUMERIC`, `BOOL`, `BOOLEAN`, `BYTES`, `DATE`, `DATETIME`, `FLOAT`, `FLOAT64`, `INT64`, `INTEGER`, `NUMERIC`, `STRING`, `TIME`, `TIMESTAMP`) retain `__module__ == "sqlalchemy.sql.sqltypes"`.
    * `__version__` is a `str`, and no symbol in `__all__` has `"_core"` in `getattr(obj, "__module__", "")`.
  * Run `subprocess.run([sys.executable, "-c", "import sys, sqlalchemy_bigquery; assert not any(m.startswith('sqlalchemy_bigquery._core.testing') for m in sys.modules)"], check=True)` to verify `_core.testing` is never imported at runtime.
  * Parse `importlib.metadata.requires("sqlalchemy-bigquery")` with `packaging.requirements.Requirement`, filter requirements with `req.marker is not None and req.marker.evaluate({"extra": "all"}) and not req.marker.evaluate({"extra": ""})`, and assert that `GeoAlchemy2`, `shapely`, `alembic`, `mako`, `google-cloud-bigquery-storage`, `grpcio`, and `pyarrow` are present and `pytz` is absent.
  * Resolve `REPO_ROOT / "README.rst"` and `REPO_ROOT / "docs" / "README.rst"`; skip if `docs/README.rst` does not exist (PyPI sdist), otherwise assert both are regular files (not symlinks) and byte-identical.

#### Phase 2 (Follow-Up PR) — Post-Lifecycle Stage `1c` Updates

##### 30. [`docs/connection.rst`](../connection.rst) (Modify)

* **Type / Scope:** Tier 1 connection guide update for Lifecycle Stage `1c` (if not already updated directly inside Stage `1c`).
* **Proposed Changes:**
  * Document flat `connect_args` (including lazy service-account `credentials_path` and `credentials_info`) and matching 1:1 scalar URL parameters (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, `?client_options_<field>=`, `?default_query_job_config_<field>=`).
  * Document bare `"bigquery://"` + `connect_args={"client": ...}` with live-client reflection, cross-project billing examples, credential sharing across pooled connections (`connect_args={"credentials": shared_creds}`), and `client_options_api_key` masking.
  * Add `1.x` deprecation notices for legacy `BigQueryDialect.__init__` kwargs and unprefixed URL query keys.

##### 31. [`docs/reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Tier 1 API reference verification for Stage `1c`/`1d`.
* **Proposed Changes:** Review and update the `sqlalchemy_bigquery.exceptions` section added in Stage `1c`/`1d` to confirm it appears under Tier 1 Core Public API and documents `warnings.filterwarnings(..., category=...)` filtering plus the `2.x` inert retention / `3.0.0` removal contract.

##### 32. [`sqlalchemy_bigquery/_core/base.py`](../../sqlalchemy_bigquery/_core/base.py), [`sqlalchemy_bigquery/_core/struct.py`](../../sqlalchemy_bigquery/_core/struct.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), & [`docs/types_and_sql.rst`](../types_and_sql.rst) (Modify)

* **Type / Scope:** Post-Stage `1c` Tier A doctest upgrade.
* **Proposed Changes:** Upgrade Tier A offline compilation doctests from `BigQueryDialect(paramstyle="pyformat")` to zero-I/O `create_engine("bigquery://...")` (and update `BigQueryDialect.__doc__` if needed). Because Tier B in `tests/unit/test_doctests.py` reuses `conftest.py`'s `faux_conn` fixture (updated directly in Stage `1c`), `test_doctests.py` requires zero Tier B patch edits in Phase 2.

### Explicitly Untouched Files

* [`noxfile.py`](../../noxfile.py) — doctests and public API contract tests execute inside `tests/unit/` automatically across `unit`, `prerelease_deps` (prerelease upstream dependencies), and `core_deps_from_source` (monorepo source dependencies).
* [`MANIFEST.in`](../../MANIFEST.in) — synthtool-generated file; sdist safety is handled by skipping `docs/`-backed tests when `docs/` is absent.
* [`third_party/sqlalchemy_bigquery_vendored/`](../../third_party/sqlalchemy_bigquery_vendored/) — no code changes; classified as Tier 3 private.
* [`scripts/check_compiler_safety.py`](../../scripts/check_compiler_safety.py) — recursively walks `sqlalchemy_bigquery/` and scans `sqlalchemy_bigquery/_core/`.
* Sibling package `packages/google-cloud-bigquery/` — DB-API expansion is owned by `engine-and-connection-lifecycle.md`.

### Verification Plan

* **Phase 1a & 1b — Unit Tests, Doctests, & 100% Branch Coverage (`.coveragerc`: `branch = True`, `fail_under = 100`):**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
  `protobuf_implementation='upb'` selects the default C-extension protobuf runtime parameterized in `noxfile.py`. Running `rm -f .coverage` followed by both `unit-3.11` (`sqlalchemy==1.4.41`) and `unit-3.15` (`sqlalchemy 2.x`) accumulates branch coverage across version-guarded 1.4/2.x branches into one `.coverage` file before `nox -s cover` enforces `100%`. Verify `tests/unit/test_doctests.py` (`attempted > 0` and `failed == 0`) and `tests/unit/test_public_api.py` pass on both versions.
* **Phase 1a & 1b — Linting, Compiler Safety, PyPI reST, & `README.rst` Parity:**
  ```bash
  nox -s lint lint_setup_py
  diff -u README.rst docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
  Confirm `lint` (including `scripts/check_compiler_safety.py` scanning `sqlalchemy_bigquery/_core/`), `lint_setup_py` (valid `docutils` + Pygments reST for PyPI), and `diff -u` exit `0`, and that both README files have mode `100644`.
* **Phase 1b — Sphinx HTML (`-W`), `docfx` Build, & Private Symbol Exposure Audit:**
  ```bash
  nox -s docs
  grep -rn --include="*.html" --exclude="CHANGELOG.html" "sqlalchemy_bigquery\._core" docs/_build/html/ && exit 1 || true
  find docs/_build/html -iname '*design*'
  nox -s docfx
  ```
  Confirm `nox -s docs` passes with `-W`, zero occurrences of `sqlalchemy_bigquery._core` appear in non-changelog Sphinx HTML (and `_modules/` does not exist with `viewcode` disabled), zero design docs appear in built HTML, `geography.html` exists and resolves from `reference.html`, and `nox -s docfx` exits `0`.
* **Phase 1a & 1b — Prerelease Dependencies, System Tests, & Live Compliance Suite:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  nox -s "system-3.12(test_type='system')"
  nox -s compliance
  ```
  `test_type='system'` selects the standard BigQuery system suite; both `system-3.12` and `compliance` require `GOOGLE_APPLICATION_CREDENTIALS` pointing to a GCP test project. Verify `tests/system/test_alembic.py` locally with `[alembic]` installed (since `nox -s system` skips it) and confirm `nox -s compliance` (`pytest -n 4`) loads `sqlalchemy_bigquery._core.testing.requirements:Requirements` and `sqlalchemy_bigquery._core.testing.provision` across xdist workers without import or teardown errors.
* **Phase 2 — Zero-I/O Compilation Doctests & Exceptions Reference Verification:**
  ```bash
  env -u GOOGLE_APPLICATION_CREDENTIALS pytest tests/unit/test_doctests.py -k "not execution"
  nox -s docs
  grep -n "sqlalchemy_bigquery.exceptions" docs/_build/html/reference.html
  ```
  Confirm Tier A compilation doctests pass with zero GCP credentials in the environment and `sqlalchemy_bigquery.exceptions` renders under Tier 1 in `reference.html`.

--------------------------------------------------------------------------------

*Drafted with EGM*
