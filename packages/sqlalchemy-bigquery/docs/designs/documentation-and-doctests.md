# Documentation Cleanup, Sphinx User Guides, and Standard Doctests

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors updating PyPI `README.rst`, Sphinx user guides, `docs/conf.py`, public docstrings, and unit-tested doctests.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

---

## Overview

End-user documentation in `sqlalchemy-bigquery` is out of date, contains broken quickstart code and dead links, and has no automated verification in CI. Because documentation and doctests depend only on public `sqlalchemy_bigquery` imports, they can ship independently in `1.19.x` without waiting for breaking package reorganization ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)), lazy connection lifecycle changes ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)), or `google-cloud-bigquery >= 3.48.0`. User-agent telemetry is tracked separately in [`user-agent-telemetry.md`](./user-agent-telemetry.md).

This design delivers a single backward-compatible `1.19.x` PR covering four connected areas:
1. Setting `BigQueryDialect.default_paramstyle = "pyformat"` so offline SQL compilation works cleanly via `BigQueryDialect()` without leaking `paramstyle="pyformat"` into public examples.
2. Trimming `README.rst` into a concise PyPI landing page, replacing duplicated `docs/README.rst` with a symlink (`../README.rst`), and creating dedicated Sphinx guides (`docs/connection.rst`, `docs/types_and_sql.rst`, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`) alongside a complete `docs/reference.rst`.
3. Cleaning up `docs/index.rst`, `docs/conf.py` (removing obsolete GAPIC extensions, unused intersphinx inventories, and global `autodoc` defaults), deleting the 2019 `docs/_templates/layout.html` Python 2 banner, and updating public docstrings.
4. Adding `tests/unit/test_doctests.py` to execute standard-library Python docstring doctests and verify the `docs/README.rst` symlink across SQLAlchemy `1.4.41` and `2.x` without editing `noxfile.py`.

> **Path coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** This design is order-independent with the `_core/` relocation. `tests/unit/test_doctests.py` imports only public `sqlalchemy_bigquery.*` symbols and requires no changes when `_core/` moves occur. If the `_core/` relocation merges first, apply edits to `base.py` and `_struct.py` under `sqlalchemy_bigquery/_core/{base,struct}.py`.

---

## The Problem

* **Broken quickstart, inaccurate instructions, and dead links:** [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) open with `MetaData(bind=engine)`, `autoload=True`, and `select([...])` (all removed in SQLAlchemy 2.0), plus `from_obj=table().scalar()` (which raises `TypeError` on both SQLAlchemy 1.4 and 2.0). `README.rst` instructs users to pass `Column(..., doc=...)`, which `BigQueryDDLCompiler` ignores because it reads `column.comment`. It links "Enable the BigQuery Storage API" to `bigquery.googleapis.com` instead of `bigquerystorage.googleapis.com` and links to deprecated `readthedocs.io` and `googlecloudplatform.github.io` URLs. Docstrings in [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py) and [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py) link to nonexistent `geography.html` and `struct.html` pages (`GEOGRAPHY.__doc__` also has a `column(GEOGRAPHY)` typo), and `BigQueryDialect.__doc__` links end users to an internal `docs/designs/` path excluded from published Sphinx HTML.
* **Incomplete API reference and missing feature documentation:** [`docs/reference.rst`](../reference.rst) (12 lines) documents only `sqlalchemy_bigquery.geography` and omits every core export in `sqlalchemy_bigquery.__all__`. Documentation for core configuration, DDL/SQL features, type rules (`billing_project_id`, `client_options`, `credentials_base64`, `connect_args`, `execution_options(job_config=...)`, `Table(..., bigquery_*)` options, `STRUCT`, `func.unnest`, `BIGNUMERIC` precision/scale rules, `sqlalchemy.JSON`, and dialect limitations), and optional extras (`[geography]`, `[alembic]`, `[bqstorage]`, `[all]`, missing-extra behavior, and GCP prerequisites) is incomplete or missing.
* **Broken offline compilation default on `BigQueryDialect()`:** [`BigQueryDialect`](../../sqlalchemy_bigquery/base.py) omits `default_paramstyle = "pyformat"` and inherits SQLAlchemy's `"named"` default, which does not match `BigQueryCompiler.visit_bindparam()`'s `pyformat` placeholder handling. Direct `BigQueryDialect()` instantiation and `sqlalchemy.create_mock_engine("bigquery://", ...)` emit untyped `:param` placeholders instead of `%(param:TYPE)s`, forcing callers and tests to pass `BigQueryDialect(paramstyle="pyformat")`.
* **Stale Sphinx configuration and unverified examples:** [`docs/index.rst`](../index.rst) lacks an H1 heading. [`docs/conf.py`](../conf.py) sets `__version__ = ""`, points `github_repo` to the archived standalone repository `"python-bigquery-sqlalchemy"` instead of `"google-cloud-python"`, retains unused GAPIC extensions and five unprobed intersphinx inventories that fail offline `sphinx-build -W` runs, and enables global `autodoc` defaults (`autoclass_content = "both"`, `members: True`) that trigger `-W` failures from inherited SQLAlchemy docstrings and duplicate objects. [`docs/_templates/layout.html`](../_templates/layout.html) is a 2019 Alabaster fork rendering a 2020 Python 2 EOL banner. Neither `nox -s unit` nor `nox -s docs` runs doctests or guards `docs/README.rst` against drift.

---

## Goals

* Set `BigQueryDialect.default_paramstyle = "pyformat"` so offline SQL compilation works via `BigQueryDialect()` without passing `paramstyle="pyformat"`.
* Trim `README.rst` into a concise PyPI landing page with a working SQLAlchemy 1.4/2.x copy-pasteable quickstart, a shell-quoted Optional Extras summary, a stability note distinguishing public APIs from private modules (without naming `_core` paths), and published `googleapis.dev` links, while replacing duplicated `docs/README.rst` with a symlink to `../README.rst`.
* Establish dedicated Sphinx user guides (`docs/connection.rst` covering `1.19.x`, `docs/types_and_sql.rst`, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`) and an explicitly enumerated `docs/reference.rst` covering Core Public APIs and Optional Geography.
* Clean up `docs/index.rst`, `docs/conf.py` (version resolution, offline-safe extension and inventory pruning, opt-in class-only autodoc, updated GitHub repository metadata), delete `docs/_templates/layout.html`, and repair public docstrings.
* Add `tests/unit/test_doctests.py` executing Python docstring compilation and execution doctests plus a `docs/README.rst` symlink check across SQLAlchemy `1.4.41` and `2.x` without editing `noxfile.py`.

---

## Non-Goals

* User-agent telemetry (`sqlalchemy-bigquery/<__version__>`) — owned by [`user-agent-telemetry.md`](./user-agent-telemetry.md).
* Relocating private modules into `sqlalchemy_bigquery._core/` or `_core/testing/`, mutating `__module__`, or removing `"tests"` (`pytz`) from `extras["all"]` in `setup.py` — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md).
* Post-Lifecycle documentation updates for flat `connect_args`, 1:1 scalar URL keys, `sqlalchemy_bigquery.exceptions`, lazy `BigQueryReadClient` in `docs/bqstorage.rst`, or zero-I/O `create_engine("bigquery://...")` compilation examples — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`.
* Changing runtime behavior of optional extras (`[geography]`, `[alembic]`, `[bqstorage]`) or adding PEP 562 `__getattr__` `ImportError` wrappers.
* Adding `docfx`-specific prose or duplicate pages; this design only keeps `nox -s docfx` exiting `0` and single-sources `[geography]` installation instructions in `sqlalchemy_bigquery/geography.py`'s module docstring.
* Extending `fauxdbi` into a full BigQuery SQL emulator for `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, or `FROM UNNEST(...)`.
* Changing `create_engine()` eager client initialization, URL parsing, `dbapi.connect()`, or OAuth scopes — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).

---

## Critical User Journeys (CUJs)

### CUJ 1: Following the Quickstart and User Guides on SQLAlchemy 1.4 or 2.x

* **Given:** A Python developer installs `sqlalchemy-bigquery` on SQLAlchemy 1.4.41 or 2.x and reads PyPI (`README.rst`) or the published Sphinx documentation (`googleapis.dev`).
* **When:** They copy the quickstart into a Python script, configure a connection via `docs/connection.rst`, define BigQuery tables and types via `docs/types_and_sql.rst`, or consult `docs/reference.rst`.
* **Then:** The `README.rst` quickstart copies directly without interactive `>>>` prompt syntax errors; SQLAlchemy 1.4/2.x snippets run without version errors (and `2.0.14+`-only `sqlalchemy.try_cast` examples state their version floor); every link resolves (including `geography.html` and `bigquerystorage.googleapis.com`); `Column(..., comment=...)` works as documented; and `docs/reference.rst` documents every core public export without Sphinx warnings or inherited internal hooks.

### CUJ 2: Installing and Troubleshooting Optional Extras

* **Given:** A developer installs or uses `[geography]`, `[alembic]`, `[bqstorage]`, or `[all]`.
* **When:** They consult the Optional Extras summary in `README.rst` or the dedicated Sphinx guides (`geography.rst`, `alembic.rst`, `bqstorage.rst`).
* **Then:** Shell-quoted install commands work in `bash` and `zsh`, GCP API and IAM prerequisites are explicit, and missing-extra behavior is documented for each extra.

### CUJ 3: Automated Verification of Docs and Doctests in CI

* **Given:** A contributor edits docstrings, `README.rst`, Sphinx guides, or `docs/conf.py`.
* **When:** CI runs `nox -s unit`, `nox -s cover`, `nox -s lint`, `nox -s lint_setup_py`, `nox -s docs`, and `nox -s docfx`.
* **Then:** `tests/unit/test_doctests.py` executes compilation and execution doctests (`attempted > 0`, `failed == 0`) and verifies the `docs/README.rst` symlink across SQLAlchemy `1.4.41` and `2.x`; `nox -s docs` (`-W`) builds offline with no `_modules/` directory; `nox -s docfx`, `nox -s lint`, and `nox -s lint_setup_py` pass; and `nox -s cover` passes with 100% branch coverage.

---

## Technical Plan (Architecture)

### 1. Default Offline Parameter Style Fix

When SQLAlchemy constructs a dialect via `create_engine()`, it reads `paramstyle` from `dbapi.paramstyle` (`"pyformat"` in `google.cloud.bigquery.dbapi`). When a user or test instantiates `BigQueryDialect()` directly or uses `sqlalchemy.create_mock_engine("bigquery://", ...)` for offline SQL/DDL generation, no DB-API module is supplied, so SQLAlchemy falls back to `DefaultDialect.default_paramstyle` (`"named"`). Because `BigQueryCompiler.visit_bindparam()` only attaches BigQuery `:TYPE` annotations to `pyformat` placeholders (`%(name)s` → `%(name:TYPE)s`), `"named"` produces invalid untyped `:name` placeholders.

Setting `default_paramstyle = "pyformat"` on `BigQueryDialect` fixes the root cause in one line, allowing offline compilation examples and docstrings (`safe_cast`, `STRUCT`, `GEOGRAPHY`) and `create_mock_engine("bigquery://", ...)` to work via plain `BigQueryDialect()` without exposing internal `paramstyle` plumbing.

### 2. Documentation Information Architecture

#### Multi-Surface Boundary

Two Sphinx-based documentation builds run in CI (both on Ubuntu Linux in `.github/workflows/docs.yml`):
* **`nox -s docs`** runs standard Sphinx (`-W`) and publishes HTML to `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` (matching [`.repo-metadata.json`](../../.repo-metadata.json)), using `docs/index.rst` as its root landing page.
* **`nox -s docfx`** runs `gcp-sphinx-docfx-yaml` (`docfx`), an interim toolchain generating YAML metadata for `cloud.google.com`. Inside `docfx_yaml/markdown_utils.py`, `docfx` ignores `index.md` whenever `readme.md` exists (renaming `readme.md` to `index.md` as its landing page) and ignores `reference.md` (extracting Python module and class docstrings directly into YAML instead of narrative prose from `docs/reference.rst`).

```text
+-----------------------------------+      symlink            +-----------------------------------+
| README.rst (PyPI & GitHub)        |<------------------------| docs/README.rst (-> ../README.rst)|
| - Pure docutils reST only         |   guarded by unit test  | - Landing page for docfx build    |
| - Copy-pasteable python blocks    |   (matches CHANGELOG.md)| - Single source of truth          |
| - Quoted extras summary (+ [all]) |                         +-----------------------------------+
| - Links to googleapis.dev pages   |                                           |
+-----------------------------------+                                           v
                                                              +-----------------------------------+
+-----------------------------------+  explicit directives    | docs/*.rst (Sphinx HTML + docfx)  |
| sqlalchemy_bigquery/ docstrings   |------------------------>| - index.rst (H1 + grouped toctree)|
| - Public classes/functions only   |  (conf.py: class-only   | - User Guide:                     |
| - Single-sourced extra notices    |   doc, opt-in members,  |     Quickstart <README>           |
| - Verified >>> doctest blocks     |   offline-safe,         |     connection.rst (canonical)    |
| - No docs/designs/ links          |   viewcode disabled)    |     types_and_sql.rst (canonical) |
+-----------------------------------+                         | - Optional Extras:                |
                                                              |     geography.rst (fixes 404)     |
+-----------------------------------+   excluded via conf.py  |     alembic.rst                   |
| docs/designs/ (Contributors only) |---X (not in Sphinx)     |     bqstorage.rst                 |
+-----------------------------------+                         | - API Reference:                  |
                                                              |     reference.rst                 |
                                                              | - Release Notes:                  |
                                                              |     CHANGELOG.md                  |
                                                              +-----------------------------------+
```

#### Single-Source Page and Docstring Ownership

Keeping `.rst` pages flat in `docs/` preserves existing published URLs (`alembic.html`, `reference.html`), resolves the 404 `geography.html` link, and avoids nested-path issues under `nox -s docfx`. All published external links standardize on `https://googleapis.dev/python/sqlalchemy-bigquery/latest/`.

1. **`README.rst` and `docs/README.rst` symlink (PyPI Landing Page):** Trims the current 382-line manual so `docs/connection.rst` and `docs/types_and_sql.rst` become the sole references for detailed connection and DDL/SQL topics. Contains installation, a working SQLAlchemy 1.4/2.x quickstart in copy-pasteable `.. code-block:: python`, a shell-quoted Optional Extras summary, a stability note distinguishing documented public symbols from private modules (without naming `_core` paths so prose stays accurate both before and after `_core/` relocation), links to the published Sphinx guides, and Contributing. `docs/README.rst` becomes a symlink to `../README.rst` (matching `docs/CHANGELOG.md -> ../CHANGELOG.md`, already used by 263 packages in this monorepo), eliminating duplicate file maintenance while avoiding `docfx_yaml/writer.py`'s `confdir` path-slicing bug on `.. include:: ../README.rst`.
2. **`docs/index.rst` (Sphinx Root Page):** Adds an H1 heading, a short introduction, and four caption-grouped `toctree` sections (`User Guide`, `Optional Extras`, `API Reference`, `Release Notes`).
3. **`docs/connection.rst` (`1.19.x` Connection Guide):** Canonical reference for `1.19.x` URL syntax, URL query parameters, `create_engine()` keyword arguments (including the active `1.19.x` `client_options` limitations), `connect_args`, parameter precedence, URL credential masking, `execution_options(job_config=...)`, credential safety, and thread/fork behavior.
4. **`docs/types_and_sql.rst` (Tables, Types, SQL, and Limitations Guide):** Canonical reference for BigQuery `Table` options, `Column(..., comment=...)`, the 17-type BigQuery-to-SQLAlchemy mapping (including `BIGNUMERIC` compilation rules, `sqlalchemy.JSON`, and `GEOGRAPHY`), `STRUCT`/`RECORD`, `safe_cast` and `sqlalchemy.try_cast`, `func.unnest`, and dialect limitations.
5. **Optional Extra Guides (`docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`):** Dedicated topic guides documenting installation, canonical usage, GCP API and IAM prerequisites, and missing-extra behavior for `[geography]`, `[alembic]`, and `[bqstorage]`.
6. **`docs/reference.rst` and `docs/conf.py` (API Reference and Build Config):** `docs/conf.py` deletes the obsolete `docs/_templates/layout.html` Python 2 banner, resolves `__version__` from the package root, updates `github_repo`, prunes dead GAPIC extensions (`sphinx.ext.doctest`, `autosummary`, `coverage`, `todo`) and unused `intersphinx` inventories so `nox -s docs` (`-W`) builds 100% offline, removes `sphinx.ext.viewcode` (preventing `_modules/` and `[source]` leaks in `nox -s docs`; `nox -s docfx` still overrides `extensions` in synthtool-managed `noxfile.py`), and switches `autodoc` to opt-in class-only docstrings. `docs/reference.rst` explicitly lists Core Public API symbols (`__version__`, `BigQueryDialect`, `safe_cast`, `SafeCast`, `STRUCT`, `RECORD` alias note, type-table link, legacy `dialect` footnote) and Optional Geography (`sqlalchemy_bigquery.geography`, `GEOGRAPHY`, `WKB` with `wkt`, `WKT` with `wkb`).
7. **`sqlalchemy_bigquery/` Public Docstrings (`__init__.py`, `geography.py`, `base.py`, `_struct.py`):** Carry verified `>>>` doctests, remove dead HTML and excluded `docs/designs/` links, and single-source the `[geography]` installation requirement in `geography.py`'s module docstring so it survives `docfx`'s omission of `docs/reference.rst` prose.

### 3. Standard Doctest and Symlink Verification Architecture

#### Test Harness and Doctest Categories

Execution doctests reuse the existing `fauxdbi` / `faux_conn` test harness in [`tests/unit/conftest.py`](../../tests/unit/conftest.py) and [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py): `faux_conn` is a pytest fixture that monkeypatches BigQuery DB-API connection creation to route `create_engine("bigquery://my-project/my_dataset")` calls to an in-memory SQLite database. Because SQLite does not parse BigQuery three-part `project.dataset.table` identifiers without attached schemas, execution doctests use a default-dataset URL and an unqualified table name (`my_table`) seeded via `conftest.setup_table()`.

```text
nox -s unit (Python 3.11 [SA 1.4.41] .. Python 3.15 [SA 2.x])
  └── pytest tests/unit/test_doctests.py (standard stdlib doctest, empty globs per object)
        ├── Compilation Doctests (offline, zero mocks, using BigQueryDialect())
        │     - Targets: safe_cast & STRUCT docstrings;
        │       sqlalchemy_bigquery.geography.GEOGRAPHY (skipped if geoalchemy2 absent)
        │
        ├── Execution Doctest (reuses conftest.py faux_conn + setup_table())
        │     - Target: sqlalchemy_bigquery.__doc__
        │
        └── docs/README.rst Symlink Check (skipped if docs/ absent in PyPI sdist)
              - Asserts docs/README.rst is a symlink targeting ../README.rst

nox -s docs (-W)      ──► 100% offline build, zero warnings, no _modules/, no design docs
nox -s docfx          ──► Run separately after docs; exits 0 (no .. doctest:: directives)
nox -s lint           ──► ruff, flake8, and compiler-safety checks across docs/ and tests/
nox -s lint_setup_py  ──► README.rst passes docutils & Pygments checks for PyPI
nox -s cover          ──► 100% branch coverage across sqlalchemy_bigquery/ (SA 1.4.41 + 2.x)
```

#### Format and Compatibility Rules

* **Copy-pasteable `.rst` guides vs. `>>>` Python docstrings:** `.rst` guides use `.. code-block:: python` rather than `.. code-block:: pycon` because PyPI, GitHub, and Sphinx (without `sphinx-copybutton`) copy literal `>>> ` prompts into scripts and cause `SyntaxError`. Interactive `>>>` doctests live in Python docstrings, where `>>>` is standard and every docstring runs in an isolated empty globals dictionary.
* **No Sphinx-only `.. doctest::` directives:** `nox -s docfx` and `nox -s lint_setup_py` reject Sphinx-only `.. doctest::` and `.. testsetup::` directives. Removing `sphinx.ext.doctest` from `docs/conf.py` ensures `nox -s docs` (`-W`) also catches any accidental `.. doctest::` block immediately.
* **SQLAlchemy `1.4.41` and `2.x` intersection:** Executed doctests must pass on both SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.12`–`3.15`): use `with engine.connect() as conn:`, `Table(..., MetaData(), autoload_with=engine)`, and `select(func.count()).select_from(table)`. Keep `2.0.14+`-only `sqlalchemy.try_cast` examples in `.. code-block:: python` inside `docs/types_and_sql.rst`, and keep `GEOGRAPHY` doctests minimal (`CreateTable` DDL) under `pytest.importorskip("geoalchemy2")`.

---

## Alternatives Considered

### Alternative 1: Keep Docs and Doctests Coupled to `_core/` Relocation ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md))

* **Pros:** One fewer design document.
* **Cons:** Blocks fixes for broken published documentation (failing quickstart, ignored `Column(..., doc=...)`, 404 `geography.html`, missing extras docs) behind breaking private-import and `extras["all"]` decisions.
* **Reason for Rejection:** Docs, Sphinx config, and doctests use only public imports and have no dependency on `_core/` relocation; shipping them independently repairs published docs ahead of breaking changes.

### Alternative 2: Defer Documentation Fixes Until Lifecycle Stage `1a` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md))

* **Pros:** Writes `docs/connection.rst` once instead of updating it when Lifecycle Stage `1a` lands.
* **Cons:** Leaves broken published docs live until `google-cloud-bigquery 3.48.0` and Lifecycle Stage `1a` ship, while `create_engine()` today performs eager GCP credential resolution and client creation.
* **Reason for Rejection:** Shipping `1.19.x` documentation now repairs live user-facing bugs immediately; Lifecycle Stage `1a` already owns updating `docs/connection.rst`, `docs/bqstorage.rst`, and `docs/reference.rst` when the new APIs land.

### Alternative 3: Keep `BigQueryDialect(paramstyle="pyformat")` in Public Examples Instead of Setting `default_paramstyle = "pyformat"`

* **Pros:** Zero runtime dialect code changes.
* **Cons:** Leaks internal DB-API `paramstyle` plumbing into three public docstrings and user guides, leaves `BigQueryDialect()` and `sqlalchemy.create_mock_engine("bigquery://", ...)` emitting broken untyped `:param` SQL, and requires rewriting those examples later.
* **Reason for Rejection:** Setting `default_paramstyle = "pyformat"` on `BigQueryDialect` is a 1-line root-cause fix that keeps public examples idiomatic (`BigQueryDialect()`) and fixes `create_mock_engine("bigquery://", ...)` at the same time.

### Alternative 4: Duplicate `docs/README.rst` as a Regular File or Use `.. include:: ../README.rst` Instead of a Symlink

* **Pros:** Regular-file duplication matches other monorepo packages and works on Windows without `core.symlinks = true`; `.. include:: ../README.rst` avoids symlinks on Windows while avoiding duplicate prose.
* **Cons:** Duplicate files require manual two-file synchronization and a byte-parity test forever. Meanwhile, `.. include:: ../README.rst` triggers a path-slicing bug in `packages/gcp-sphinx-docfx-yaml/docfx_yaml/writer.py` (`node.attributes["source"][len(confdir) + 1 :]` slices `../README.rst` outside `docs/` to an empty string).
* **Reason for Rejection:** A symlink (`docs/README.rst -> ../README.rst`) matches `docs/CHANGELOG.md -> ../CHANGELOG.md` already in this directory (and 263 monorepo packages), keeps `source` inside `docs/` for `docfx`, passes `sphinx-build -W` identically, and requires only a lightweight symlink guard test so monorepo bulk scripts cannot overwrite it silently.

### Alternative 5: Auto-Document All of `sqlalchemy_bigquery.__all__` via `.. automodule:: sqlalchemy_bigquery :members:`

* **Pros:** Less manual maintenance in `docs/reference.rst`.
* **Cons:** Fails `sphinx-build -W` by pulling upstream SQLAlchemy docstrings containing unregistered Sphinx roles for the 15 `sqlalchemy.types.*` aliases and colliding with `sqlalchemy_bigquery.geography` on conditional exports; exposes ~20 internal SQLAlchemy hooks on `BigQueryDialect`; and obscures the `BIGNUMERIC` precision/scale rule.
* **Reason for Rejection:** Disabling global `members: True` in `docs/conf.py` and enumerating public symbols explicitly in `docs/reference.rst` keeps `nox -s docs` (`-W`) warning-free.

### Alternative 6: Run Doctests via `sphinx-build -b doctest` or Use `.. code-block:: pycon` Prompts Inside `.rst` Guides

* **Pros:** Executes code blocks directly inside `README.rst` and `.rst` guides.
* **Cons:** `nox -s docfx` and `nox -s lint_setup_py` reject `.. doctest::` directives, and `nox -s docs` does not install `pytest`/`mock`. Putting `.. code-block:: pycon` (`>>>` prompts and hardcoded test outputs like `3`) in `README.rst` breaks copy-paste into `.py` scripts on PyPI, GitHub, and Sphinx (none of which strip `>>>` prompts here), and `doctest.testfile()` shares one `globs` dictionary across all blocks in a file.
* **Reason for Rejection:** Running standard Python `doctest` on Python docstrings inside `tests/unit/test_doctests.py` executes automatically in `nox -s unit`, `prerelease_deps`, and `core_deps_from_source` with isolated per-object globals and no `noxfile.py` changes, while `.rst` guides stay copy-pasteable `.. code-block:: python`.

---

## Non-Functional Requirements

* **Backward Compatibility and Rollback:** No dependency changes and no breaking API changes. Setting `BigQueryDialect.default_paramstyle = "pyformat"` aligns direct `BigQueryDialect()` and `create_mock_engine("bigquery://", ...)` compilation with `create_engine("bigquery://...")`. Rollback is a standard `git revert`.
* **Quality, Coverage, and Build Gates:** Maintain 100% branch coverage (`nox -s cover`), zero Sphinx warnings on offline builds (`nox -s docs` with `-W` and no `_modules/`), exit code `0` for `nox -s docfx`, `docutils` PyPI reST validity (`nox -s lint_setup_py`), clean `nox -s lint`, a verified `docs/README.rst -> ../README.rst` symlink, and `tests/unit/test_doctests.py` asserting `attempted > 0 and failed == 0` across SQLAlchemy `1.4.41` and `2.x`.
* **Security and Privacy:** Preserve end-user credential-safety warnings in `README.rst` and `docs/connection.rst` (preferring Application Default Credentials (ADC) over `credentials_base64` or API keys), and never embed real credentials, project secrets, or private keys in documentation examples or doctests.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **PyPI sdist unit test execution (`MANIFEST.in` omits `docs/`)** | Running `pytest tests/unit` from an unpacked sdist lacks `docs/`, because `MANIFEST.in` (managed by `synthtool`, Google Cloud's repository template generator) does not package `docs/`. | Gate `test_docs_readme_symlink` on `(REPO_ROOT / "docs").is_dir()` via `pytest.skip`, leaving `MANIFEST.in` untouched; Python-docstring doctests run identically from an sdist. |
| **Monorepo bulk scripts or Windows checkouts on `docs/README.rst` symlink** | Bulk repo maintenance scripts modifying both `README.rst` and `docs/README.rst` could replace the symlink with a regular file; Windows checkouts without `core.symlinks = true` cannot build local Sphinx HTML from symlinked `docs/README.rst` (Linux CI, PyPI, and `setup.py` are unaffected). | Assert `docs_readme.is_symlink()` and `os.readlink(docs_readme) == "../README.rst"` in `tests/unit/test_doctests.py`; verify `nox -s docfx` passes during implementation. |
| **Sphinx `autodoc` `-W` collisions and `nox -s docfx` `viewcode` override** | Inherited SQLAlchemy `__init__` annotations (e.g., on `SafeCast`) can emit `ref.python` warnings under `-W`; synthtool-managed `noxfile.py` passes `-D extensions=...,sphinx.ext.viewcode,...` during `nox -s docfx`, regenerating `_modules/` if `docfx` runs over `docs/_build/html`. | Set `autoclass_content = "class"`, drop global `members: True`, remove `sphinx.ext.viewcode` and unused extensions/intersphinx in `docs/conf.py`, verify `nox -s docs` before running `nox -s docfx`, and apply the explicit `suppress_warnings` rule in Item 9. |
| **Interim `docfx` prose omission on `cloud.google.com`** | `gcp-sphinx-docfx-yaml` omits `docs/reference.rst` narrative prose when building YAML for `cloud.google.com`. | Single-source the `pip install "sqlalchemy-bigquery[geography]"` requirement inside `sqlalchemy_bigquery/geography.py`'s module docstring (extracted directly into YAML) and confirm `nox -s docfx` exits `0`. |
| **SQLAlchemy `1.4.41`, `2.x`, and unpinned `GeoAlchemy2` doctest drift** | `BigQueryCompiler` emits trailing whitespace before `\nFROM`, `sqlalchemy.try_cast` requires SQLAlchemy 2.0.14+, and `extras["geography"]` does not pin `GeoAlchemy2`. | Run doctests with `optionflags=doctest.NORMALIZE_WHITESPACE`, keep `try_cast` in `.. code-block:: python`, keep `GEOGRAPHY`'s doctest to minimal `CreateTable` DDL, and validate across `unit-3.11`, `unit-3.15`, and `prerelease_deps`. |
| **Path shift if `_core/` relocation merges first** | `base.py` and `_struct.py` move under `sqlalchemy_bigquery/_core/{base,struct}.py`. | Mechanical path adjustment for docstring and `default_paramstyle` edits only; `tests/unit/test_doctests.py` imports only public `sqlalchemy_bigquery.*` symbols. |

---

## Additional Resources

* **Companion designs:** [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md) *(future OAuth scope documentation belongs in `docs/connection.rst`, not `README.rst`)*.
* **End-user docs and Sphinx config:** [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/alembic.rst`](../alembic.rst), [`docs/conf.py`](../conf.py), [`docs/_templates/layout.html`](../_templates/layout.html), and [`.repo-metadata.json`](../../.repo-metadata.json).
* **Source modules and test harnesses:** [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py), [`sqlalchemy_bigquery/_types.py`](../../sqlalchemy_bigquery/_types.py), [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py), [`tests/unit/conftest.py`](../../tests/unit/conftest.py), [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), and [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py).

---

## Future Improvements

* **Post-Lifecycle documentation and doctest updates:** Handled by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` (updating `docs/connection.rst`, `docs/bqstorage.rst`, `docs/reference.rst` for `sqlalchemy_bigquery.exceptions`, `BigQueryDialect.__doc__`, and optional zero-I/O `create_engine("bigquery://...")` compilation examples).
* **Enable `[alembic]` in system-test CI (`noxfile.py`):** Add `"alembic"` to `SYSTEM_TEST_EXTRAS_BY_PYTHON` so `tests/system/test_alembic.py` runs in `nox -s system` instead of being skipped.

---

## Detailed Implementation Plan

### Target Files

*(If the `_core/` relocation from [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges first, apply edits to `base.py` and `_struct.py` under `sqlalchemy_bigquery/_core/{base,struct}.py`.)*

#### 1. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) and [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py) (Modify)

* **Type / Scope:** Default offline parameter style fix and unit test.
* **Proposed Changes:**
  * On `BigQueryDialect` in `base.py`, set `default_paramstyle = "pyformat"` alongside existing class attributes (`name`, `driver`, `preparer`, etc.).
  * In `tests/unit/test_compiler.py`, add a unit test verifying `BigQueryDialect().paramstyle == "pyformat"` and that compiling a statement with a typed bind parameter against `BigQueryDialect()` (without passing `paramstyle`) emits `%(...:TYPE)s` placeholders.

#### 2. Public Docstring Updates: [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), and [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py) (Modify)

* **Type / Scope:** Public Python docstrings rendered by `docs/reference.rst` and executed by `tests/unit/test_doctests.py`.
* **Proposed Changes:**
  * `sqlalchemy_bigquery/__init__.py`:
    * Expand the module docstring to state the public API boundary (use `sqlalchemy.create_engine("bigquery://...")`, Alembic, and top-level `sqlalchemy_bigquery` / `sqlalchemy_bigquery.geography` imports; private submodules are unsupported) without naming `_core` paths.
    * Add a `>>>` execution doctest querying the `faux_conn`-seeded `my_table` (`SELECT COUNT(*)` returning `3`) using `bigquery://my-project/my_dataset`, `Table("my_table", MetaData(), autoload_with=engine)`, and `with engine.connect() as conn:`.
  * `sqlalchemy_bigquery/geography.py`:
    * Add a module docstring stating `pip install "sqlalchemy-bigquery[geography]"` and listing `GEOGRAPHY`, `WKB`, and `WKT`.
    * In `GEOGRAPHY.__doc__`: fix `column(GEOGRAPHY)` to `Column(GEOGRAPHY)`, state that SRID is fixed to `4326`, retain `https://googleapis.dev/python/sqlalchemy-bigquery/latest/geography.html`, and replace the incomplete `class Lake(Base):` snippet with a standalone `>>>` offline compilation doctest importing `GEOGRAPHY`, `BigQueryDialect`, `CreateTable`, `Column`, `MetaData`, and `Table` and compiling with `BigQueryDialect()`.
    * In `WKB.__doc__` and `WKT.__doc__`: convert bare `<https://...>` URLs to named reST links and standardize `"GeoAlchemy2"` casing.
  * `sqlalchemy_bigquery/base.py`:
    * Update `BigQueryDialect.__doc__` to replace the excluded `docs/designs/engine-and-connection-lifecycle.md` reference with `sqlalchemy.create_engine("bigquery://...")` usage guidance and a link to `https://googleapis.dev/python/sqlalchemy-bigquery/latest/connection.html`.
    * Extend `safe_cast.__doc__` with a standalone `>>>` offline compilation doctest importing `safe_cast` and `BigQueryDialect` and compiling with `BigQueryDialect()`.
    * Do not add `unnest.__doc__` here (`base.unnest` is not exported in `__all__`, rendered in `docs/reference.rst`, or executed by `test_doctests.py`; `func.unnest` is documented in `docs/types_and_sql.rst`).
  * `sqlalchemy_bigquery/_struct.py`:
    * Rewrite `STRUCT.__doc__` to remove the 404 `struct.html` link, document keyword and positional tuple constructors, document subfield access, note that struct field names used in bind parameters must match `[A-Za-z0-9_]+`, and add a standalone `>>>` offline compilation doctest compiling with `BigQueryDialect()`.

#### 3. [`README.rst`](../../README.rst) (Modify) and [`docs/README.rst`](../README.rst) (Replace with Symlink `../README.rst`)

* **Type / Scope:** Concise PyPI landing page in pure `docutils` reST (no Sphinx-only roles or `.. doctest::` directives) and `docfx` landing-page symlink (`120000` in Git, matching `docs/CHANGELOG.md`).
* **Proposed Changes:**
  * Standardize reST heading underlines across all `.rst` files in this PR: `===` (H1), `---` (H2), `^^^` (H3).
  * Restructure `README.rst` to the following ordered section outline:
    1. **SQLAlchemy Dialect for BigQuery** (`===`): badges and published `googleapis.dev` / `cloud.google.com` / `docs.sqlalchemy.org/en/20/dialects/` links; normalize capitalization to `SQLAlchemy`.
    2. **Quick Start** (`---`): GCP project/billing/API setup links, replacing the broken Storage API link with `bigquerystorage.googleapis.com` (keeping `bigquery.googleapis.com` for the BigQuery API) and current `cloud.google.com` authentication links.
    3. **Installation** (`---`): `pip install sqlalchemy-bigquery` plus an **Optional Extras** summary table with shell-quoted commands (`"sqlalchemy-bigquery[geography]"`, `"sqlalchemy-bigquery[alembic]"`, `"sqlalchemy-bigquery[bqstorage]"`, `"sqlalchemy-bigquery[all]"`) linking to published `{geography,alembic,bqstorage}.html` pages.
    4. **Usage** (`---`): a single copy-pasteable SQLAlchemy 1.4/2.x quickstart in `.. code-block:: python`:
       ```rst
       .. code-block:: python

           from sqlalchemy import MetaData, Table, create_engine, func, select

           engine = create_engine("bigquery://my-project/my_dataset")
           table = Table("my_table", MetaData(), autoload_with=engine)

           with engine.connect() as conn:
               count = conn.execute(select(func.count()).select_from(table)).scalar()
               print(count)
       ```
       Followed by a short **Documentation** list linking to published `{connection,types_and_sql,geography,alembic,bqstorage,reference}.html` pages and a **Public API vs. Internal Modules** stability note (distinguishing top-level `sqlalchemy_bigquery` / `sqlalchemy_bigquery.geography` exports from private internal modules, without naming `_core` paths).
    5. **Contributing** (`---`): retained from current `README.rst`.
  * Move detailed sections out of `README.rst` into the canonical Sphinx guides:
    * Move `Project`, `Authentication`, `Location`, `Batch size`, `Page size for dataset.list_tables`, `Adding a Default Dataset`, `Connection String Parameters`, `Supplying Your Own BigQuery Client` (replacing its tab indentation with spaces), and `Threading and Multiprocessing` into `docs/connection.rst`.
    * Move `Table names`, `Creating tables` (changing `Column(..., doc=...)` to `Column(..., comment=...)`), and `Casting with SAFE_CAST` into `docs/types_and_sql.rst`.
    * Move `Installations when processing large datasets` into `docs/bqstorage.rst`.
  * Delete the duplicate `docs/README.rst` regular file and replace it with a relative symlink `docs/README.rst -> ../README.rst`.

#### 4. [`docs/index.rst`](../index.rst) (Modify)

* **Type / Scope:** Sphinx root landing page.
* **Proposed Changes:**
  * Add an H1 heading (`SQLAlchemy Dialect for BigQuery`) and a 2-sentence introduction explaining that the package provides a SQLAlchemy dialect and optional Alembic support for Google BigQuery.
  * Add four caption-grouped `toctree` blocks, each with `:maxdepth: 2`:
    * `User Guide`: `Quickstart <README>`, `connection`, `types_and_sql`
    * `Optional Extras`: `geography`, `alembic`, `bqstorage`
    * `API Reference`: `reference`
    * `Release Notes`: `CHANGELOG.md`

#### 5. [`docs/connection.rst`](../connection.rst) (Create)

* **Type / Scope:** Canonical `1.19.x` connection user guide (all snippets in `.. code-block:: python`; references [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), and [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py)).
* **Proposed Changes:**
  * Document `bigquery://[project]/[dataset]` and three-slash `bigquery:///?...` URL syntax.
  * Document all 6 non-`QueryJobConfig` URL query parameters (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) and the URL `QueryJobConfig` parameter inventory from `parse_url.py`:
    * 11 supported keys: `clustering_fields`, `create_disposition`, `destination`, `destination_encryption_configuration`, `dry_run`, `labels`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`.
    * 7 rejected keys (`ValueError`): `use_legacy_sql`, `allow_large_results`, `flatten_results`, `maximum_billing_tier`, `default_dataset`, `dataset_id`, `project_id`.
    * 4 unimplemented keys (`NotImplementedError`): `query_parameters`, `table_definitions`, `time_partitioning`, `udf_resources`.
  * Document all `1.19.x` `create_engine()` dialect keyword arguments (`arraysize`, `list_tables_page_size`, `location`, `billing_project_id`, `client_options` accepting `ClientOptions` or a `Mapping`, `credentials_path`, `credentials_info`, `credentials_base64`) and explicitly warn that in `1.19.x`, `client_options.scopes` is silently ignored and `client_options.credentials_file` / `api_key` raise `DuplicateCredentialArgs`.
  * Document `connect_args` (`client` paired with `?user_supplied_client=true`, `bqstorage_client`, `prefer_bqstorage_client`) and note that `?user_supplied_client=true` bypasses URL `QueryJobConfig`, `billing_project_id`, and `client_options` and raises `ValueError` if `connect_args["client"]` is omitted or `None`.
  * Document the exact asymmetric `1.19.x` precedence rules:
    * URL query parameters override `create_engine()` keyword arguments for `location`, `arraysize`, and `list_tables_page_size`.
    * Any truthy credential keyword argument suppresses all URL credential parameters; when multiple credentials are supplied in `_helpers.create_bigquery_client()`, `credentials_base64` decodes eagerly before checking `credentials_path`, and precedence is `credentials_path` > `credentials_info` > ADC.
    * Project precedence is `billing_project_id` kwarg > URL host > credentials/ADC default project.
  * Document that `credentials_base64` is masked in `repr(engine)` and `render_as_string(hide_password=True)` (describing the behavior without naming private `_CredentialsHidingURL`).
  * Document `execution_options(job_config=...)` and explicitly state that it applies only to `do_execute()` (not `do_executemany()` or metadata reflection).
  * Document credential-safety guidance (preferring Application Default Credentials over `credentials_base64`) and thread-safety / `os.fork()` caveats.

#### 6. [`docs/types_and_sql.rst`](../types_and_sql.rst) (Create)

* **Type / Scope:** Canonical tables, BigQuery types, SQL constructs, and dialect limitations guide (all code snippets in `.. code-block:: python`).
* **Proposed Changes:**
  * Document table naming conventions (`dataset.table` and `project.dataset.table`) and `Column(..., comment=...)`.
  * Document all 8 `Table(..., bigquery_*)` options implemented in `BigQueryDDLCompiler.post_create_table()` (noting exact-type validation):
    * `bigquery_time_partitioning` (`TimePartitioning`; for `DATE` columns, only `MONTH` and `YEAR` are accepted via `DATE_TRUNC` and `TimePartitioning`'s default `DAY` raises `ValueError`; `TIMESTAMP` and `DATETIME` accept `HOUR`, `DAY`, `MONTH`, `YEAR`; `field=None` compiles to `_PARTITIONDATE`; `expiration_ms` maps to `partition_expiration_days`).
    * `bigquery_range_partitioning` (`RangePartitioning`; mutually exclusive with time partitioning; requires an `INT` column and `int` `start`/`end`; default `interval=1`).
    * `bigquery_clustering_fields` (`list[str]`).
    * `bigquery_description` (`str`; overrides `Table(..., comment=...)`).
    * `bigquery_friendly_name` (`str`).
    * `bigquery_expiration_timestamp` (`datetime.datetime`).
    * `bigquery_require_partition_filter` (`bool`).
    * `bigquery_default_rounding_mode` (`str`).
  * Add a **BigQuery to SQLAlchemy Type Mapping** table covering all 17 exported BigQuery type names (15 upstream `sqlalchemy.types.*` aliases plus `STRUCT` and `RECORD`), stating explicitly that:
    * `NUMERIC` and `BIGNUMERIC` are both aliases for `sqlalchemy.types.Numeric`, which compiles to `BIGNUMERIC` when `precision > 38` or `scale > 9` and to `NUMERIC` otherwise.
    * `sqlalchemy.JSON` supports DDL and queries, while reflected `JSON` columns map to `NullType`.
    * `GEOGRAPHY` requires the `[geography]` extra (linking to `geography.rst`).
  * Document `STRUCT` and `RECORD` constructors, subfield access, and the rule that struct field names used in bind parameters must match `[A-Za-z0-9_]+`.
  * Document `safe_cast` and note `sqlalchemy.try_cast` (stating its SQLAlchemy 2.0.14+ requirement).
  * Document `sqlalchemy.func.unnest` (e.g., `func.unnest(table.c.arr).alias("elem").column`), noting that the BigQuery dialect must be imported or loaded before calling `func.unnest`.
  * Add a **Dialect Limitations** table covering dropped constraints, no indexes, no multi-statement transactions or `SAVEPOINT`, no autoincrement, and no `create_async_engine()`.

#### 7. [`docs/geography.rst`](../geography.rst) (Create), [`docs/alembic.rst`](../alembic.rst) (Modify), and [`docs/bqstorage.rst`](../bqstorage.rst) (Create)

* **Type / Scope:** Optional-extra user guides (all snippets in `.. code-block:: python`; `===`, `---`, `^^^` heading underlines).
* **Proposed Changes:**
  * `docs/geography.rst` (fixes 404 `geography.html`):
    * Document `pip install "sqlalchemy-bigquery[geography]"`, recommended `from sqlalchemy_bigquery.geography import GEOGRAPHY, WKB, WKT`, `ST_*` functions, fixed SRID `4326`, link to `reference.rst`, and state that no additional GCP API is required beyond the BigQuery API.
    * Document missing-extra behavior: importing `sqlalchemy_bigquery.geography` raises `ModuleNotFoundError`, importing `from sqlalchemy_bigquery import GEOGRAPHY` raises `ImportError` (while `import sqlalchemy_bigquery` succeeds), and reflecting a `GEOGRAPHY` column emits `SAWarning` and falls back to `NullType`.
  * `docs/alembic.rst`:
    * Standardize headings (`===`, `---`, `^^^`), fix typos (`shemas` → `schemas`, `constrains` → `constraints`), and fix reST inline-literal markup (`` `execute` `` → `` ``execute`` ``).
    * Document `pip install "sqlalchemy-bigquery[alembic]"`, minimal `alembic.ini` and `env.py`, `alter_column(..., new_column_name=...)`, and link to DDL limitations in `docs/types_and_sql.rst`.
    * Explain that `SqlalchemyBigqueryImpl` registers automatically with Alembic's `DefaultImpl` metaclass when `sqlalchemy_bigquery` is imported (no manual registration needed), that registration is silently skipped when `alembic` is not installed, and that no additional GCP API is required beyond the BigQuery API.
  * `docs/bqstorage.rst`:
    * Document `pip install "sqlalchemy-bigquery[bqstorage]"`, enabling `bigquerystorage.googleapis.com`, and granting the `bigquery.readsessions.create` IAM permission.
    * Document `prefer_bqstorage_client=True` default, per-connection `UserWarning` REST fallback when `[bqstorage]` is absent, passing a custom `bqstorage_client`, and multi-page destination-table streaming versus REST fallback for single-page cached results or custom endpoints.

#### 8. [`docs/reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Explicitly enumerated Core Public API and Optional Geography reference (`===`, `---`, `^^^` heading underlines).
* **Proposed Changes:**
  * Add a brief stability note stating that documented exports in `sqlalchemy_bigquery` and `sqlalchemy_bigquery.geography` are the public API while private submodules are unsupported (without naming `_core` paths).
  * Use the following explicit Sphinx directive structure (note that `BigQueryDialect()` uses Sphinx's empty-signature override syntax to hide its 8 `__init__` keyword arguments):
    ```rst
    Core Public API
    ---------------

    .. automodule:: sqlalchemy_bigquery

    .. autodata:: sqlalchemy_bigquery.__version__
       :no-value:

    .. autoclass:: sqlalchemy_bigquery.BigQueryDialect()

    .. autofunction:: sqlalchemy_bigquery.safe_cast

    .. autoclass:: sqlalchemy_bigquery.SafeCast

    .. autoclass:: sqlalchemy_bigquery.STRUCT
    ```
    Include a note that `RECORD` aliases `STRUCT`, a `:doc:` link to the 17-type mapping table in `docs/types_and_sql.rst`, and a footnote explaining that `sqlalchemy_bigquery.dialect` is retained as a legacy alias for `BigQueryDialect`.
  * Add the Optional Geography section:
    ```rst
    Optional Geography API
    ----------------------

    .. automodule:: sqlalchemy_bigquery.geography

    .. autoclass:: sqlalchemy_bigquery.geography.GEOGRAPHY

    .. autoclass:: sqlalchemy_bigquery.geography.WKB
       :members: wkt

    .. autoclass:: sqlalchemy_bigquery.geography.WKT
       :members: wkb
    ```

#### 9. [`docs/conf.py`](../conf.py) (Modify) and [`docs/_templates/layout.html`](../_templates/layout.html) (Delete)

* **Type / Scope:** Offline-safe Sphinx build configuration and obsolete template removal.
* **Proposed Changes:**
  * Delete `docs/_templates/layout.html` and remove `templates_path = ["_templates"]` in `docs/conf.py`.
  * Import `from sqlalchemy_bigquery import __version__` for `release` and `version`.
  * Set `autoclass_content = "class"` and remove `"members": True` from `autodoc_default_options` (or remove `autodoc_default_options` entirely).
  * Prune `extensions` to `["sphinx.ext.autodoc", "sphinx.ext.napoleon", "recommonmark"]`, removing dead GAPIC extensions (`sphinx.ext.autosummary`, `sphinx.ext.coverage`, `sphinx.ext.doctest`, `sphinx.ext.intersphinx`, `sphinx.ext.todo`, `sphinx.ext.viewcode`), `autosummary_generate`, `todo_include_todos`, `intersphinx_mapping`, and the `urllib` probe block.
  * Update `html_theme_options["github_repo"]` from `"python-bigquery-sqlalchemy"` to `"google-cloud-python"`.
  * Test removing `suppress_warnings = ["ref.python"]` under `nox -s docs` (`-W`): leave it deleted if the build passes with zero warnings; disambiguate any internal reference warnings; restore it with a comment identifying the exact external SQLAlchemy annotation collision (for example, `SafeCast.__init__`'s inherited annotations) only if warnings originate strictly from external annotations.

#### 10. [`tests/unit/test_doctests.py`](../../tests/unit/test_doctests.py) (Create)

* **Type / Scope:** Unit-test module running standard Python docstring doctests and verifying the `docs/README.rst` symlink across Python `3.11`–`3.15` (`nox -s unit`, `prerelease_deps`, `core_deps_from_source`) without editing `noxfile.py`.
* **Proposed Changes:**
  * Resolve `REPO_ROOT = Path(__file__).resolve().parents[2]`.
  * Define a shared helper `_run_object_doctests(obj)` using `doctest.DocTestFinder(recurse=False).find(obj, globs={})` and `doctest.DocTestRunner(verbose=False, optionflags=doctest.NORMALIZE_WHITESPACE)`:
    * Assert `tests` is non-empty (preventing silent pass if docstring formatting breaks).
    * Run every discovered `DocTest` and assert total `attempted > 0` and `failed == 0`.
  * Implement four explicit pytest functions:
    * `test_compilation_doctests`: run `_run_object_doctests` on `sqlalchemy_bigquery.safe_cast` and `sqlalchemy_bigquery.STRUCT` (zero mocks).
    * `test_geography_compilation_doctest`: call `pytest.importorskip("geoalchemy2")`, import `sqlalchemy_bigquery.geography`, and run `_run_object_doctests(sqlalchemy_bigquery.geography.GEOGRAPHY)` (zero mocks, isolated `globs={}`).
    * `test_execution_doctest_package_docstring(faux_conn)`: seed `my_table` via `conftest.setup_table(faux_conn, "my_table", sqlalchemy.Column("id", sqlalchemy.Integer), initial_data=[(1,), (2,), (3,)])` and run `_run_object_doctests(sqlalchemy_bigquery)`.
    * `test_docs_readme_symlink`: if `not (REPO_ROOT / "docs").is_dir()`, call `pytest.skip("docs/ directory not present in sdist")`; otherwise assert `(REPO_ROOT / "docs" / "README.rst").is_symlink()`, `os.readlink(REPO_ROOT / "docs" / "README.rst") == "../README.rst"`, and `(REPO_ROOT / "docs" / "README.rst").resolve() == (REPO_ROOT / "README.rst").resolve()`.

#### 11. [`docs/designs/documentation-and-doctests.md`](./documentation-and-doctests.md) and [`docs/designs/README.md`](./README.md) (Modify on merge)

* **Type / Scope:** Contributor design status synchronization.
* **Proposed Changes:** Update `Status: Draft` to `Status: Implemented` in this document and its row in [`docs/designs/README.md`](./README.md).

### Untouched Files

* [`noxfile.py`](../../noxfile.py) — doctests and the symlink check run inside `tests/unit/` across `unit`, `prerelease_deps`, and `core_deps_from_source`.
* [`setup.py`](../../setup.py), [`setup.cfg`](../../setup.cfg), [`.coveragerc`](../../.coveragerc), and [`MANIFEST.in`](../../MANIFEST.in) — no packaging, test-runner, or coverage changes required.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream client or core changes required.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/`:

* **Unit Tests, Doctests, Symlink Check, and 100% Branch Coverage:**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting, PyPI reST, and `docs/README.rst` Symlink Mode:**
  ```bash
  nox -s lint lint_setup_py
  readlink docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
  Confirm `readlink docs/README.rst` outputs `../README.rst` and `git ls-files -s` reports mode `100644` for `README.rst` and `120000` for `docs/README.rst`.
* **Sphinx HTML (`-W`, Offline-Safe) Build:**
  ```bash
  nox -s docs
  test ! -d docs/_build/html/_modules
  find docs/_build/html -iname '*design*'
  grep -n "geography.html" docs/_build/html/reference.html
  ```
  Confirm `nox -s docs` passes under `-W`, `docs/_build/html/_modules` does not exist, `find` returns empty (no design docs in built HTML), and `geography.html` exists and is linked from `reference.html`.
* **DocFX Build (run separately after `nox -s docs`, because `noxfile.py` wipes `docs/_build` and passes `-D extensions=...,sphinx.ext.viewcode,...` for `docfx`):**
  ```bash
  nox -s docfx
  ```
  Confirm `nox -s docfx` exits `0` with the `docs/README.rst` symlink and produces `docs/_build/html/docfx_yaml/toc.yml`.
* **Prerelease Dependencies:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  ```
