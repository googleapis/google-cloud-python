# Documentation Cleanup, Sphinx User Guides, and Standard Doctests

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors updating PyPI `README.rst`, Sphinx user guides, `docs/conf.py`, public docstrings, and unit-tested documentation examples
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`
* **Companion designs:** [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

---

## Overview

End-user documentation in `sqlalchemy-bigquery` is out of date, contains broken quickstart code and dead links, and has no automated verification in CI. Because documentation and tests depend only on public `sqlalchemy_bigquery` imports, they can ship independently in `1.19.x` without waiting for breaking package reorganization ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)) or connection-lifecycle changes ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), which require `google-cloud-bigquery >= 3.48.0` for upstream DB-API teardown and lazy Storage client fixes). User-agent telemetry is tracked separately in [`user-agent-telemetry.md`](./user-agent-telemetry.md).

This design delivers a `1.19.x` PR spanning three pillars:

* **Offline SQL compilation default:** Set `BigQueryDialect.default_paramstyle = "pyformat"` so direct `BigQueryDialect()` instantiation and `sqlalchemy.create_mock_engine("bigquery://", ...)` emit typed BigQuery placeholders without requiring `paramstyle="pyformat"`.
* **Documentation architecture and cleanup:** Trim `README.rst` into a PyPI landing page included by `docs/README.rst`, add Sphinx user guides alongside an updated `docs/alembic.rst` and explicitly enumerated `docs/reference.rst`, clean up `docs/index.rst` and `docs/conf.py`, delete the 2019 Python 2 banner template, and repair public docstrings.
* **Automated example verification:** Add `tests/unit/test_doctests.py` to execute the `README.rst` quickstart against the SQLite-backed unit test harness (`fauxdbi`) and run stdlib `doctest` on zero-mock offline compilation docstrings across SQLAlchemy `1.4.41` and `2.x`, without modifying `noxfile.py`.

> **Coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** This design is order-independent with the `_core/` module relocation. `tests/unit/test_doctests.py` imports only public `sqlalchemy_bigquery.*` symbols. If `_core/` relocation merges first, apply the `base.py` and `_struct.py` edits under `sqlalchemy_bigquery/_core/{base,struct}.py` and preserve any `from sqlalchemy_bigquery import ...` public-import notices added to `BigQueryDialect`, `SafeCast`, `safe_cast`, and `STRUCT` docstrings.

---

## The Problem

* **Broken quickstart and inaccurate instructions:** [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) open with `MetaData(bind=engine)`, `autoload=True`, and `select([...])` (removed in SQLAlchemy 2.0), plus `from_obj=table().scalar()` (which raises `TypeError` on both SQLAlchemy 1.4 and 2.0). Other `README.rst` snippets omit `MetaData()`, call `engine.execute()` on bare strings, pass a project ID as a dataset schema, or instruct users to pass `Column(..., doc=...)`, which `BigQueryDDLCompiler` ignores because it reads `column.comment`.
* **Dead and internal links:** `README.rst` links "Enable the BigQuery Storage API" to `bigquery.googleapis.com` instead of `bigquerystorage.googleapis.com` and links to deprecated `readthedocs.io` and `googlecloudplatform.github.io` URLs. Docstrings in [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py) and [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py) link to nonexistent `geography.html` and `struct.html` pages (`GEOGRAPHY.__doc__` also has a `column(GEOGRAPHY)` typo), and `BigQueryDialect.__doc__` links end users to an internal `docs/designs/` path excluded from published Sphinx HTML.
* **Incomplete API reference and missing feature documentation:** [`docs/reference.rst`](../reference.rst) (12 lines) documents only `sqlalchemy_bigquery.geography` and omits every core export in `sqlalchemy_bigquery.__all__`. Documentation is incomplete or missing for core configuration (`billing_project_id`, `client_options`, `credentials_base64`, `connect_args`, `execution_options(job_config=...)`), DDL/SQL and type rules (`Table(..., bigquery_*)` options, `STRUCT`, `func.unnest`, `BIGNUMERIC` precision/scale rules, `sqlalchemy.JSON`, dialect limitations), and optional extras (`[geography]`, `[alembic]`, `[bqstorage]`, `[all]`, missing-extra behavior, and GCP prerequisites).
* **Broken offline compilation default on `BigQueryDialect()`:** `BigQueryDialect` in [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py) omits `default_paramstyle = "pyformat"` and inherits SQLAlchemy's `"named"` default, which does not match the `pyformat` placeholder handling in `BigQueryCompiler.visit_bindparam()`. Direct `BigQueryDialect()` instantiation and `sqlalchemy.create_mock_engine("bigquery://", ...)` emit untyped `:param` placeholders instead of `%(param:TYPE)s`, forcing callers and tests to pass `BigQueryDialect(paramstyle="pyformat")`.
* **Stale Sphinx configuration and unverified examples:** [`docs/index.rst`](../index.rst) lacks an H1 heading. [`docs/conf.py`](../conf.py) sets `__version__ = ""`, points `github_repo` to the archived standalone repository `"python-bigquery-sqlalchemy"` instead of `"google-cloud-python"`, retains unused boilerplate Sphinx extensions and five remote intersphinx inventories configured without reachability checks (causing offline `sphinx-build -W` failures), and enables global `autodoc` defaults (`autoclass_content = "both"`, `members: True`) that trigger `-W` failures from inherited SQLAlchemy docstrings and duplicate conditional exports. [`docs/_templates/layout.html`](../_templates/layout.html) is a 2019 Alabaster fork rendering a 2020 Python 2 EOL banner. Neither `nox -s unit` nor `nox -s docs` runs example tests or guards against `README.rst` / `docs/README.rst` drift.

---

## Goals

* Make direct `BigQueryDialect()` and `create_mock_engine("bigquery://", ...)` offline SQL compilation emit typed BigQuery `pyformat` placeholders by default.
* Give PyPI and GitHub users a working, copy-pasteable quickstart compatible with SQLAlchemy 1.4 and 2.x, accurate GCP setup links, shell-quoted optional extras instructions, and a single source of truth shared between `README.rst` and `docs/README.rst`.
* Provide organized Sphinx user guides and an explicit public API reference covering core exports and optional extras without Sphinx build warnings, private-module source pages, or obsolete templates.
* Verify the `README.rst` quickstart and offline SQL-compilation docstrings automatically in CI across SQLAlchemy `1.4.41` and `2.x` without editing `noxfile.py`.

---

## Non-Goals

* User-agent telemetry (`sqlalchemy-bigquery/<__version__>`) — owned by [`user-agent-telemetry.md`](./user-agent-telemetry.md).
* Relocating private modules into `sqlalchemy_bigquery._core/` or `_core/testing/`, mutating `__module__`, or removing `"tests"` (`pytz`) from `extras["all"]` in `setup.py` — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md).
* Connection-lifecycle documentation updates for flat `connect_args`, scalar URL query keys, `sqlalchemy_bigquery.exceptions`, lazy `BigQueryReadClient`, or zero-I/O `create_engine("bigquery://...")` compilation examples — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) (Stage `1a`).
* OAuth scope configuration documentation (future OAuth scope docs belong in `docs/connection.rst`, not `README.rst`) — owned by [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* Changing runtime behavior of optional extras (`[geography]`, `[alembic]`, `[bqstorage]`) or adding PEP 562 `__getattr__` `ImportError` wrappers.
* Adding `gcp-sphinx-docfx-yaml` (`docfx`, the Sphinx extension generating YAML API metadata for `cloud.google.com`) prose or duplicate pages; this design only keeps `nox -s docfx` exiting `0` and places `[geography]` installation instructions in `sqlalchemy_bigquery/geography.py`'s module docstring.
* Extending [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (the SQLite-backed DB-API unit test harness) into a full BigQuery SQL emulator for `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, or `FROM UNNEST(...)`.
* Changing `create_engine()` eager client initialization, URL parsing, `dbapi.connect()`, or OAuth scopes.

---

## Critical User Journeys (CUJs)

### CUJ 1: Following the Quickstart and User Guides on SQLAlchemy 1.4 or 2.x

* **Given:** A Python developer installs `sqlalchemy-bigquery` on SQLAlchemy 1.4.41 or 2.x and reads PyPI (`README.rst`) or the published Sphinx documentation (`googleapis.dev`).
* **When:** They copy the quickstart into a Python script, configure a connection, define BigQuery tables and types, or consult the API reference.
* **Then:** The `README.rst` quickstart pastes into a script without `SyntaxError` from interactive `>>>` prompts; SQLAlchemy 1.4/2.x snippets run without version errors (and `sqlalchemy.try_cast` examples state their SQLAlchemy `>= 2.0.14` minimum); documented links resolve (including `geography.html` and `bigquerystorage.googleapis.com`); `Column(..., comment=...)` works as documented; and the API reference covers every core public export without Sphinx warnings or inherited internal hooks.

### CUJ 2: Installing and Troubleshooting Optional Extras

* **Given:** A developer installs or uses `[geography]`, `[alembic]`, `[bqstorage]`, or `[all]`.
* **When:** They consult the Optional Extras summary in `README.rst` or the Sphinx topic guides (`geography.rst`, `alembic.rst`, `bqstorage.rst`).
* **Then:** Shell-quoted install commands work in `bash` and `zsh`, GCP API and IAM prerequisites are stated, and missing-extra behavior is documented for each extra.

### CUJ 3: Automated Verification of Docs and Examples in CI

* **Given:** A contributor edits docstrings, `README.rst`, Sphinx guides, or `docs/conf.py`.
* **When:** CI runs the unit, coverage, lint, PyPI metadata, Sphinx HTML, and DocFX sessions.
* **Then:** Automated tests verify both the `README.rst` quickstart and offline SQL-compilation docstrings across SQLAlchemy `1.4.41` and `2.x`; `nox -s docs` (`-W`) builds offline with zero warnings and no generated `_modules/` source pages; `nox -s docfx`, `nox -s lint`, and `nox -s lint_setup_py` pass; and `nox -s cover` maintains 100% branch coverage.

---

## Technical Plan (Architecture)

### 1. Default Offline Parameter Style Fix

When SQLAlchemy constructs a dialect via `create_engine()`, it reads `paramstyle` from `dbapi.paramstyle` (`"pyformat"` in `google.cloud.bigquery.dbapi`). When a caller instantiates `BigQueryDialect()` directly or uses `sqlalchemy.create_mock_engine("bigquery://", ...)` for offline SQL/DDL generation, no DB-API module is supplied, so SQLAlchemy falls back to `DefaultDialect.default_paramstyle` (`"named"`). Because `BigQueryCompiler.visit_bindparam()` only attaches BigQuery `:TYPE` annotations to `pyformat` placeholders (`%(name)s` → `%(name:TYPE)s`), `"named"` produces untyped `:name` placeholders.

Setting `default_paramstyle = "pyformat"` on `BigQueryDialect` aligns offline compilation with `create_engine("bigquery://...")`, so offline examples, docstrings (`safe_cast`, `STRUCT`, `GEOGRAPHY`), and `create_mock_engine("bigquery://", ...)` emit typed placeholders via `BigQueryDialect()` without requiring `paramstyle="pyformat"` workarounds.

### 2. Documentation Information Architecture

#### Documentation Build Targets (Sphinx vs. `docfx`)

Two Sphinx-based documentation builds run in CI (both on Ubuntu Linux in `.github/workflows/docs.yml`):

* **`nox -s docs`** runs standard Sphinx (`-W`) and publishes HTML to `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` (matching [`.repo-metadata.json`](../../.repo-metadata.json)), using `docs/index.rst` as its root landing page.
* **`nox -s docfx`** runs `gcp-sphinx-docfx-yaml` (`docfx`) to generate YAML metadata for `cloud.google.com`. It converts `.rst` pages to Markdown, treats `docs/README.rst` as its landing page (ignoring `docs/index.rst`), extracts API docs from Python docstrings while ignoring narrative prose in `docs/reference.rst`, and replaces `sqlalchemy_bigquery.__init__.__doc__` with a generic package summary.

```text
+-----------------------------------+    .. include::     +-------------------------------------+
| README.rst (PyPI & GitHub)        |<--------------------| docs/README.rst                     |
| - Docutils reST only              |   single source     | - 1-line include of ../README.rst   |
| - Copy-pasteable python block     |   (cross-platform)  | - Landing page for docfx build      |
| - Quoted extras summary (+ [all]) |                     +-------------------------------------+
| - Public API stability note       |                                        |
| - Links to googleapis.dev pages   |                                        v
+-----------------------------------+                     +-------------------------------------+
                                                          | docs/*.rst (Sphinx HTML + docfx)    |
+-----------------------------------+  explicit directives| - index.rst (H1 + grouped toctree)  |
| sqlalchemy_bigquery/ docstrings   |-------------------->| - User Guide:                       |
| - Public classes/functions only   |  (conf.py: class    |     Quickstart <README>             |
| - [geography] install notice      |   docstrings only,  |     connection.rst (1.19.x)         |
| - Verified >>> compilation tests  |   opt-in members,   |     types_and_sql.rst               |
| - No docs/designs/ links          |   offline build,    | - Optional Extras:                  |
+-----------------------------------+   no viewcode)      |     geography.rst (fixes 404)       |
                                                          |     alembic.rst                     |
+-----------------------------------+  excluded via conf  |     bqstorage.rst                   |
| docs/designs/ (Contributors only) |---X (not in Sphinx) | - API Reference:                    |
+-----------------------------------+                     |     reference.rst                   |
                                                          | - Release Notes:                    |
                                                          |     CHANGELOG.md                    |
                                                          +-------------------------------------+
```

#### Single-Source Page and Docstring Ownership

Keeping `.rst` pages flat in `docs/` preserves published URLs (`alembic.html`, `reference.html`), creates the missing `geography.html` page, and avoids nested-path issues under `nox -s docfx`. Cross-page links inside `docs/*.rst` use Sphinx `:doc:` roles (validated offline by `sphinx-build -W`); external links from `README.rst` and Python docstrings standardize on `https://googleapis.dev/python/sqlalchemy-bigquery/latest/`.

1. **`README.rst` and `docs/README.rst` (PyPI and `docfx` Landing Page):** Trim `README.rst` into a concise landing page containing GCP setup (with a brief Application Default Credentials preference note), installation, a copy-pasteable SQLAlchemy 1.4/2.x quickstart, a shell-quoted Optional Extras summary, a stability note distinguishing documented public exports from private submodules (without naming `_core` paths), links to the published Sphinx guides, and a Contributing section. Replace the duplicated `docs/README.rst` regular file with a 1-line `.. include:: ../README.rst` file so both PyPI and `docfx` share one source without symlinks.
2. **`docs/index.rst` (Sphinx Root Page):** Add an H1 heading, a brief introduction, and four caption-grouped `toctree` sections (`User Guide`, `Optional Extras`, `API Reference`, `Release Notes`).
3. **`docs/connection.rst` (`1.19.x` Connection Guide):** Document the supported `1.19.x` happy path and active pitfalls: URL syntax, supported URL parameters (summarizing unsupported/legacy keys concisely), `create_engine()` dialect keyword arguments (including active `1.19.x` `client_options` limitations), `connect_args` with `?user_supplied_client=true`, billing vs. dataset project precedence, URL credential masking, `execution_options(job_config=...)` limitations, single-credential guidance and credential safety, and thread/fork behavior.
4. **`docs/types_and_sql.rst` (Tables, Types, SQL, and Limitations Guide):** Document table naming conventions, `Column(..., comment=...)`, BigQuery `Table` options, the BigQuery-to-SQLAlchemy type mapping (including `BIGNUMERIC` compilation rules, `sqlalchemy.JSON`, and optional `GEOGRAPHY`), `STRUCT`/`RECORD`, `safe_cast` and `sqlalchemy.try_cast` (`>= 2.0.14`), `func.unnest`, and dialect limitations.
5. **`docs/geography.rst`, `docs/alembic.rst`, and `docs/bqstorage.rst` (Optional Extra Guides):** Document installation, usage examples, GCP API and IAM prerequisites, and missing-extra behavior for `[geography]`, `[alembic]`, and `[bqstorage]`.
6. **`docs/reference.rst`, `docs/conf.py`, and `docs/_templates/layout.html` (API Reference and Build Config):** Delete the obsolete 2019 Python 2 banner template (`docs/_templates/layout.html`). Update `docs/conf.py` to resolve `__version__`, update `github_repo`, drop unused or excluded built-in Sphinx extensions inherited from the GAPIC (Google Cloud API Client) template (including `sphinx.ext.viewcode`, preventing publication of private module source pages under `_modules/` on `googleapis.dev`), drop remote intersphinx inventories so `nox -s docs` (`-W`) builds offline, switch `autodoc` to opt-in class-only docstrings, and remove `suppress_warnings = ["ref.python"]` so `-W` enforces valid cross-references. Explicitly enumerate Core Public API and Optional Geography symbols in `docs/reference.rst`.
7. **`sqlalchemy_bigquery/{__init__,geography,base,_struct}.py` (Public Docstrings):** Document the public API stability boundary in `__init__.py` (rendered once via `.. automodule:: sqlalchemy_bigquery` in `docs/reference.rst`, with `README.rst` also carrying it because `docfx` overwrites `__init__.__doc__`), place `[geography]` installation instructions in `geography.py`'s module docstring (so they remain visible when `docfx` omits `docs/reference.rst` prose), remove broken HTML and internal `docs/designs/` links, and add zero-mock `>>>` offline compilation doctests to `safe_cast`, `STRUCT`, and `GEOGRAPHY`.

### 3. Automated Example and Doctest Verification Architecture

#### Verification Categories

`tests/unit/test_doctests.py` runs automatically in every `nox` session executing `tests/unit/` (across Python `3.11` with SQLAlchemy `1.4.41` through Python `3.15` with SQLAlchemy `2.x`, plus prerelease and source-dependency sessions) without modifying the `synthtool`-managed (Google Cloud repository template generator) `noxfile.py`:

```text
tests/unit/test_doctests.py (runs in all unit / prerelease / source-deps sessions)
  ├── Offline Compilation Doctests (Python stdlib doctest, zero mocks, isolated globs={})
  │     - Targets: safe_cast and STRUCT docstrings;
  │       sqlalchemy_bigquery.geography.GEOGRAPHY (skipped if [geography] deps absent)
  │
  └── README.rst Quickstart Execution Test (reuses conftest.py faux_conn + setup_table)
        - Extracts the single `.. code-block:: python` block from README.rst
        - Executes in an isolated namespace against seeded `my_table` (3 rows)
        - Asserts stdout == "3\n" (works in git checkouts and unpacked PyPI sdists)
```

#### Format and Compatibility Rules

* **Copy-pasteable `.rst` guides vs. `>>>` compilation docstrings:** `.rst` guides use `.. code-block:: python` rather than `.. code-block:: pycon` because PyPI, GitHub, and Sphinx copy literal `>>> ` prompts into scripts and cause `SyntaxError`. Zero-mock interactive `>>>` doctests live only in Python docstrings whose compiled SQL output is deterministic and reproducible without test fixtures (`safe_cast`, `STRUCT`, `GEOGRAPHY`).
* **Direct `README.rst` quickstart verification:** Testing `README.rst`'s single quickstart block directly against `faux_conn` (which redirects `create_engine()` to an in-memory SQLite database) verifies the exact snippet users copy from PyPI and Sphinx while keeping test-fixture outputs (`3`) out of `sqlalchemy_bigquery.__doc__` and `docs/reference.rst`. Because `README.rst` is packaged in [`MANIFEST.in`](../../MANIFEST.in), the test runs identically from unpacked PyPI sdists with no `docs/` skip logic.
* **No Sphinx-only `.. doctest::` directives:** `nox -s docfx` and `nox -s lint_setup_py` reject Sphinx-only `.. doctest::` and `.. testsetup::` directives. Removing `sphinx.ext.doctest` from `docs/conf.py` ensures `nox -s docs` (`-W`) rejects any accidental `.. doctest::` block.
* **SQLAlchemy `1.4.41` and `2.x` intersection:** Executed examples use syntax supported by both SQLAlchemy `1.4.41` and `2.x` (`with engine.connect() as conn:`, `autoload_with=engine`, and SQLAlchemy 2.0-style `select(...)`). Examples requiring SQLAlchemy `>= 2.0.14` (`sqlalchemy.try_cast`) remain in `docs/types_and_sql.rst` with an explicit version note.

---

## Alternatives Considered

### Alternative 1: Keep Docs and Doctests Coupled to `_core/` Relocation

* **Pros:** One fewer design document ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)).
* **Cons:** Blocks fixes for broken published documentation (failing quickstart, ignored `Column(..., doc=...)`, missing `geography.html`, missing extras docs) behind breaking private-import and `extras["all"]` decisions.
* **Reason for Rejection:** Docs, Sphinx config, and example tests use only public imports and have no dependency on `_core/` relocation; shipping them independently repairs published docs ahead of breaking changes.

### Alternative 2: Defer Documentation Fixes Until Connection-Lifecycle Stage `1a`

* **Pros:** Writes `docs/connection.rst` once instead of updating it when [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` lands.
* **Cons:** Leaves broken published docs live until `google-cloud-bigquery >= 3.48.0` and Stage `1a` ship, depriving `1.19.x` users of accurate documentation for current eager credential resolution and client creation in `create_engine()`.
* **Reason for Rejection:** Shipping `1.19.x` documentation now repairs live user-facing defects; Stage `1a` already owns updating `docs/connection.rst`, `docs/bqstorage.rst`, and `docs/reference.rst` when the new APIs land.

### Alternative 3: Keep `BigQueryDialect(paramstyle="pyformat")` in Public Examples Instead of Setting `default_paramstyle = "pyformat"`

* **Pros:** Zero behavioral change for callers using direct `BigQueryDialect()` or `create_mock_engine("bigquery://", ...)` offline SQL dumps.
* **Cons:** Exposes DB-API `paramstyle` configuration in public docstrings and user guides, leaves `BigQueryDialect()` and `sqlalchemy.create_mock_engine("bigquery://", ...)` emitting untyped `:param` SQL by default, and requires rewriting those examples later.
* **Reason for Rejection:** Because `google.cloud.bigquery.dbapi` uses `"pyformat"`, setting `default_paramstyle = "pyformat"` on `BigQueryDialect` aligns offline compilation with `create_engine()` and keeps public examples free of `paramstyle` workarounds.

### Alternative 4: Duplicate `docs/README.rst` or Use a Relative Symlink Instead of `.. include:: ../README.rst`

* **Pros:** Regular-file duplication works on all filesystems; a relative symlink (`docs/README.rst -> ../README.rst`) matches `docs/CHANGELOG.md -> ../CHANGELOG.md` (which requires a symlink because Markdown lacks reST's `.. include::`).
* **Cons:** Duplicate files require manual two-file synchronization and a byte-parity check indefinitely. A symlink breaks local Sphinx HTML builds—and any unit-test symlink check—on default Windows Git checkouts where `core.symlinks` is `false` (despite `setup.py` declaring `Windows`), and introduces monorepo symlink-overwrite risk.
* **Reason for Rejection:** Replacing `docs/README.rst` with a 1-line `.. include:: ../README.rst` keeps one source of truth, works on Windows without `core.symlinks`, requires no unit-test symlink guard or sdist `docs/` skip logic, and works under both `nox -s docs` and `nox -s docfx` (`sphinx_markdown_builder` builds `.rst` pages and `noxfile.py` wipes `docs/_build` before each run).

### Alternative 5: Auto-Document All of `sqlalchemy_bigquery.__all__` via `.. automodule:: sqlalchemy_bigquery :members:`

* **Pros:** Less manual maintenance in `docs/reference.rst`.
* **Cons:** Fails `sphinx-build -W` by pulling upstream SQLAlchemy docstrings containing unregistered Sphinx roles for the 15 `sqlalchemy.types.*` aliases and colliding with `sqlalchemy_bigquery.geography` on conditional re-exports (`GEOGRAPHY`, `WKB`, `WKT`); exposes ~20 internal SQLAlchemy hooks on `BigQueryDialect`; and omits BigQuery-specific `BIGNUMERIC` precision/scale compilation rules absent from upstream SQLAlchemy type docstrings.
* **Reason for Rejection:** Disabling global `members: True` in `docs/conf.py` and enumerating public symbols explicitly in `docs/reference.rst` keeps `nox -s docs` (`-W`) warning-free.

### Alternative 6: Run `sphinx-build -b doctest`, Duplicate Quickstart into `__init__.__doc__`, or `ast.parse()` All `docs/*.rst` Guides

* **Pros:** `sphinx-build -b doctest` executes `.rst` blocks natively; duplicating the quickstart into `sqlalchemy_bigquery.__doc__` avoids extracting code from `README.rst`; scanning `docs/*.rst` with `ast.parse()` catches syntax typos in narrative guides.
* **Cons:** `nox -s docfx` and `nox -s lint_setup_py` reject `.. doctest::` directives, and `.. code-block:: pycon` prompts in `.rst` break copy-paste. Duplicating the quickstart into `__init__.__doc__` leaves `README.rst` untested and exposes a hardcoded `faux_conn` row count (`3`) in public API docs. Scanning all `docs/*.rst` files in `tests/unit/` re-introduces `docs/` sdist skip logic, requires brittle reST parsing (`docutils` is absent from `nox -s unit`), and misses the actual failure mode (every broken snippet in `The Problem` was syntactically valid Python).
* **Reason for Rejection:** Executing `README.rst`'s single quickstart `.. code-block:: python` block directly against `faux_conn` while running stdlib `doctest` on zero-mock compilation docstrings verifies what users copy, runs cleanly from PyPI sdists, and requires no `noxfile.py` or dependency changes.

---

## Non-Functional Requirements

* **Compatibility, Behavioral Change, and Rollback:** No dependency changes and no removed public APIs. Setting `BigQueryDialect.default_paramstyle = "pyformat"` aligns offline `BigQueryDialect()`, `STRUCT.get_col_spec()`, and `create_mock_engine("bigquery://", ...)` output with `create_engine("bigquery://...")`, which changes compiled offline SQL in two ways: bind placeholders switch from `:param` to `%(param:TYPE)s`, and `BigQueryIdentifierPreparer._double_percents` flips from `False` to `True` (doubling `%` to `%%` in identifiers, labels, and literal SQL clauses). Callers requiring unescaped raw SQL dumps or legacy `:param` placeholders can pass `BigQueryDialect(paramstyle="named")`; flag this output change in release notes. Rollback is a standard `git revert`.
* **Quality, Coverage, and Build Gates:** Maintain 100% branch coverage (`nox -s cover`), offline Sphinx HTML builds with zero warnings and no `_modules/` directory (`nox -s docs` with `-W`), exit code `0` for `nox -s docfx`, PyPI reST validity (`nox -s lint_setup_py`), zero lint errors (`nox -s lint`), and passing `README.rst` quickstart plus compilation doctests across SQLAlchemy `1.4.41` and `2.x`.
* **Security and Privacy:** Include an Application Default Credentials (ADC) preference note in `README.rst`, preserve the full `credentials_base64` security warning in `docs/connection.rst`, and never embed real credentials, project secrets, or private keys in documentation examples or tests.

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Offline compilation output change from `default_paramstyle = "pyformat"`** | Downstream snapshot tests asserting `:param` or single `%`, and `create_mock_engine("bigquery://", dump)` scripts emitting raw SQL for BigQuery Console / `bq query` (without DB-API unescaping), will see `%(param:TYPE)s` and doubled `%%`. | Document `BigQueryDialect(paramstyle="named")` as the escape hatch in `docs/types_and_sql.rst` / release notes and test `BigQueryDialect()` + `create_mock_engine()` in `tests/unit/test_compiler.py`. |
| **`docfx` prose omission and `__init__.__doc__` overwrite on `cloud.google.com`** | `nox -s docfx` ignores narrative prose in `docs/reference.rst` and replaces `sqlalchemy_bigquery.__init__.__doc__` with a generic package summary. | Keep the public-API stability note in `README.rst` (used as `docfx`'s landing page), place `[geography]` install instructions in `sqlalchemy_bigquery/geography.py`'s module docstring, and verify `nox -s docfx` exits `0`. |
| **Accepted limit: Unexecuted narrative snippets in `docs/*.rst` and unchecked external URLs** | Offline `nox -s docs` (`-W`) validates reST syntax, Pygments highlighting, and internal `:doc:` links, but does not execute prose snippets in the five `docs/*.rst` guides or verify external `https://googleapis.dev/...` / `cloud.google.com` URLs in `README.rst` and docstrings. | Use `:doc:` roles for all cross-page links inside `docs/*.rst`; directly execute `README.rst`'s quickstart in `tests/unit/test_doctests.py`; verify all new HTML targets and absence of dead legacy links in the Verification Plan. |
| **Doctest formatting and dependency-version drift** | `BigQueryCompiler` emits trailing whitespace before `\nFROM`, `sqlalchemy.try_cast` requires SQLAlchemy `>= 2.0.14`, and `extras["geography"]` does not pin `GeoAlchemy2`. | Run compilation doctests with normalized whitespace, keep `try_cast` in `docs/types_and_sql.rst`, keep `GEOGRAPHY`'s doctest to minimal `CreateTable` DDL, and validate across SQLAlchemy `1.4.41`, `2.x`, and `prerelease_deps`. |
| **Relative paths in `README.rst` included from `docs/README.rst`** | Sphinx resolves relative file/image references inside an `.. include:: ../README.rst` target relative to `docs/`. | Keep all links and badges in `README.rst` as full external URLs (already required for PyPI) and verify both `nox -s docs` and `nox -s docfx`. |

---

## Additional Resources

* **Companion designs:** [`user-agent-telemetry.md`](./user-agent-telemetry.md), [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)
* **End-user docs and Sphinx config:** [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/alembic.rst`](../alembic.rst), [`docs/conf.py`](../conf.py), [`docs/_templates/layout.html`](../_templates/layout.html), and [`.repo-metadata.json`](../../.repo-metadata.json)
* **Source modules and test harnesses:** [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py), [`sqlalchemy_bigquery/_types.py`](../../sqlalchemy_bigquery/_types.py), [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py), [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py), [`tests/unit/conftest.py`](../../tests/unit/conftest.py), [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), and [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py)

---

## Future Improvements

* **Connection-lifecycle documentation and example updates:** Handled by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a` (updating `docs/connection.rst`, `docs/bqstorage.rst`, `docs/reference.rst` for `sqlalchemy_bigquery.exceptions`, and `BigQueryDialect.__doc__`, and adding optional zero-I/O `create_engine("bigquery://...")` compilation examples).
* **Enable `[alembic]` in system-test CI ([`noxfile.py`](../../noxfile.py)):** Add `"alembic"` to `SYSTEM_TEST_EXTRAS_BY_PYTHON` so [`tests/system/test_alembic.py`](../../tests/system/test_alembic.py) runs in `nox -s system` instead of being skipped.

---

## Detailed Implementation Plan

### Conventions and Execution Phases

* **reST heading underlines:** Standardize heading underlines across all modified and added `.rst` files in this design to `===` (H1), `---` (H2), and `^^^` (H3).
* **Cross-page Sphinx links:** Use `:doc:` roles for all links between pages inside `docs/*.rst`; use full `https://googleapis.dev/python/sqlalchemy-bigquery/latest/<page>.html` URLs in `README.rst` and Python docstrings.
* **Path coordination with `_core/` relocation:** If [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges first, apply edits to `base.py` and `_struct.py` under `sqlalchemy_bigquery/_core/{base,struct}.py` and preserve any `from sqlalchemy_bigquery import ...` public-import notices in their docstrings.

Execute the work in four ordered phases so each checkpoint leaves the repository buildable and testable:

1. **Phase 1 — Offline Dialect Default and Test-Double Cleanup:** Item 1 (`base.py`, `test_compiler.py`, `fauxdbi.py`).
   * *Checkpoint:* `pytest tests/unit/test_compiler.py` and `nox -s lint`.
2. **Phase 2 — Public Docstrings, PyPI `README.rst` + `docs/README.rst`, and Verification Tests:** Items 2, 3, and 10.
   * *Checkpoint:* `rm -f .coverage && nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')" && nox -s cover && nox -s lint_setup_py`.
3. **Phase 3 — Sphinx Configuration, User Guides, API Reference, and Root Index:** Items 9, 5, 6, 7, 8, and 4 (update `docs/conf.py` and create all guides/reference before wiring `docs/index.rst`).
   * *Checkpoint:* `nox -s docs`, HTML assertions, `nox -s docfx`, and `nox -s lint`.
4. **Phase 4 — Design Status and Full Verification:** Item 11 and all commands in `### Verification Plan` (including `prerelease_deps`).

### Target Files

#### 1. [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py), and [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify — Phase 1)

* **Scope:** Default offline parameter style fix, compiler unit tests, and `fauxdbi.Connection.close()`.
* **Changes:**
  * On `BigQueryDialect` in `base.py`, set `default_paramstyle = "pyformat"` alongside existing class attributes (`name`, `driver`, `preparer`, etc.).
  * In `tests/unit/test_compiler.py`, add unit tests verifying that `BigQueryDialect().paramstyle == "pyformat"`, that compiling a statement with a typed bind parameter against `BigQueryDialect()` (without passing `paramstyle`) emits `%(...:TYPE)s` placeholders, and that `sqlalchemy.create_mock_engine("bigquery://", ...)` emits `%(...:TYPE)s` placeholders for a parameterized statement.
  * On `Connection` in `tests/unit/fauxdbi.py`, add a 2-line `def close(self): pass` method (leaving the shared in-memory SQLite connection managed by `faux_conn` open) so engines created during `test_readme_quickstart` do not log pool-finalization `AttributeError`s on garbage collection or `engine.dispose()`.

#### 2. Public Docstring Updates: [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), and [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py) (Modify — Phase 2)

* **Scope:** Public Python docstrings rendered by `docs/reference.rst` and verified by `tests/unit/test_doctests.py`. Keep standard Google-style section ordering (`Args:`, `Returns:`, `Examples:`) and avoid `...` continuation lines in doctest blocks.
* **Changes:**
  * `sqlalchemy_bigquery/__init__.py`:
    * Expand the module docstring to state the public API boundary (use `sqlalchemy.create_engine("bigquery://...")`, Alembic, and top-level `sqlalchemy_bigquery` / `sqlalchemy_bigquery.geography` imports; private submodules are unsupported) without naming `_core` paths. Do not put a `faux_conn`-dependent `>>>` block here (`README.rst`'s quickstart is tested directly in Item 10).
  * `sqlalchemy_bigquery/geography.py`:
    * Add a module docstring stating `pip install "sqlalchemy-bigquery[geography]"` and listing `GEOGRAPHY`, `WKB`, and `WKT`.
    * In `GEOGRAPHY.__doc__`: state that SRID is fixed to `4326`, retain `https://googleapis.dev/python/sqlalchemy-bigquery/latest/geography.html`, and replace the incomplete `class Lake(Base):` snippet (which contains the `column(GEOGRAPHY)` typo) with this self-contained offline compilation doctest (note `geoalchemy2.Geography.get_col_spec()` emits lowercase `geography`):
      ```python
      >>> from sqlalchemy import Column, MetaData, String, Table
      >>> from sqlalchemy.schema import CreateTable
      >>> from sqlalchemy_bigquery import BigQueryDialect
      >>> from sqlalchemy_bigquery.geography import GEOGRAPHY
      >>> geog_col = Column("geog", GEOGRAPHY)
      >>> lakes = Table("lakes", MetaData(), Column("name", String), geog_col)
      >>> print(str(CreateTable(lakes).compile(dialect=BigQueryDialect())).strip())
      CREATE TABLE `lakes` (
          `name` STRING,
          `geog` geography
      )
      ```
    * In `WKB.__doc__` and `WKT.__doc__`: convert bare `<https://...>` URLs to named reST links and standardize `"GeoAlchemy2"` casing.
  * `sqlalchemy_bigquery/base.py`:
    * Update `BigQueryDialect.__doc__` to replace the internal `docs/designs/engine-and-connection-lifecycle.md` reference (excluded from published HTML) with `sqlalchemy.create_engine("bigquery://...")` usage guidance and a link to `https://googleapis.dev/python/sqlalchemy-bigquery/latest/connection.html`.
    * Extend `safe_cast.__doc__` with this self-contained offline compilation doctest:
      ```python
      >>> from sqlalchemy import Integer, String, column, select
      >>> from sqlalchemy_bigquery import BigQueryDialect, safe_cast
      >>> stmt = select(safe_cast(column("raw", String), Integer))
      >>> print(stmt.compile(dialect=BigQueryDialect()))
      SELECT SAFE_CAST(`raw` AS INT64) AS `raw`
      ```
    * Do not add `unnest.__doc__` here (`base.unnest` is not exported in `__all__`, rendered in `docs/reference.rst`, or executed by `test_doctests.py`; `func.unnest` is documented in `docs/types_and_sql.rst`).
  * `sqlalchemy_bigquery/_struct.py`:
    * Rewrite `STRUCT.__doc__` to replace the broken `struct.html` link with `https://googleapis.dev/python/sqlalchemy-bigquery/latest/types_and_sql.html`, document keyword and positional tuple constructors and subfield access (noting bracket access `col["name"]` is required when a field name collides with a SQLAlchemy `Column` attribute such as `name` or `type`), note that struct field names used in bind parameters must match `[A-Za-z0-9_]+`, and add this self-contained offline compilation doctest:
      ```python
      >>> from sqlalchemy import Column, Integer, MetaData, String, Table, select
      >>> from sqlalchemy_bigquery import BigQueryDialect, STRUCT
      >>> user = STRUCT(first_name=String, age=Integer)
      >>> events = Table("events", MetaData(), Column("user", user))
      >>> target = {"first_name": "Ada", "age": 36}
      >>> stmt = select(events.c.user.first_name).where(events.c.user == target)
      >>> print(stmt.compile(dialect=BigQueryDialect()))
      SELECT `events`.`user`.`first_name` AS `anon_1`
      FROM `events`
      WHERE `events`.`user` = %(user_1:STRUCT<first_name STRING, age INT64>)s
      ```

#### 3. [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) (Modify — Phase 2)

* **Scope:** PyPI landing page in docutils-only reST (no Sphinx-only roles, no `.. doctest::` directives, and all links/badges as full external URLs) plus 1-line `docs/README.rst` include file.
* **Changes:**
  * Restructure `README.rst` using this section outline (dropping the 33-line `virtualenv` / `Mac/Linux` / `Windows` subsections in favor of a 1-sentence virtual-environment note):
    1. **SQLAlchemy Dialect for BigQuery** (`===`): badges and published `googleapis.dev`, `cloud.google.com`, and `docs.sqlalchemy.org/en/20/dialects/` links; normalize capitalization to `SQLAlchemy`.
    2. **Quick Start** (`---`): GCP setup links — project (`https://console.cloud.google.com/project`), `[Optional]` billing (`https://cloud.google.com/billing/docs/how-to/modify-project#enable_billing_for_a_project`), BigQuery API (`https://console.cloud.google.com/apis/library/bigquery.googleapis.com`), `[Optional]` BigQuery Storage API (`https://console.cloud.google.com/apis/library/bigquerystorage.googleapis.com`), and authentication (`https://cloud.google.com/docs/authentication/client-libraries`). Include a 1-sentence security note recommending [Application Default Credentials](https://cloud.google.com/docs/authentication/application-default-credentials) over embedded service-account keys.
    3. **Installation** (`---`): `pip install sqlalchemy-bigquery` (with a 1-sentence link to `venv`/`virtualenv`), followed by an **Optional Extras** (`^^^`) table with columns `Extra`, `Install Command`, `Purpose`, and `Documentation` covering shell-quoted commands (`pip install "sqlalchemy-bigquery[geography]"`, `pip install "sqlalchemy-bigquery[alembic]"`, `pip install "sqlalchemy-bigquery[bqstorage]"`, and `pip install "sqlalchemy-bigquery[all]"` described as `"All optional extras"`), linking to published `{geography,alembic,bqstorage}.html` pages.
    4. **Usage** (`---`): the single `.. code-block:: python` quickstart snippet verified by `tests/unit/test_doctests.py`:
       ```rst
       .. code-block:: python

           from sqlalchemy import MetaData, Table, create_engine, func, select

           engine = create_engine("bigquery://my-project/my_dataset")
           table = Table("my_table", MetaData(), autoload_with=engine)

           with engine.connect() as conn:
               count = conn.execute(select(func.count()).select_from(table)).scalar()
               print(count)
       ```
    5. **Documentation** (`---`): bulleted links to published `{connection,types_and_sql,geography,alembic,bqstorage,reference}.html` pages.
    6. **Public API vs. Internal Modules** (`---`): stability note distinguishing documented top-level `sqlalchemy_bigquery` / `sqlalchemy_bigquery.geography` exports from private submodules (without naming `_core` paths).
    7. **Contributing** (`---`): retained from current `README.rst`.
  * Move detailed sections out of `README.rst` into the Sphinx guides and fix their live defects during migration:
    * Move `Project`, `Authentication`, `Location`, `Batch size`, `Page size for dataset.list_tables`, `Adding a Default Dataset`, `Connection String Parameters`, `Supplying Your Own BigQuery Client`, and `Threading and Multiprocessing` into `docs/connection.rst` (applying all repairs listed in Item 5).
    * Move `Table names`, `Creating tables`, and `Casting with SAFE_CAST` into `docs/types_and_sql.rst` (applying all repairs listed in Item 6).
    * Move `Installations when processing large datasets` into `docs/bqstorage.rst`.
  * Replace the entire content of `docs/README.rst` with a single line: `.. include:: ../README.rst`.

#### 4. [`docs/index.rst`](../index.rst) (Modify — Phase 3, Last)

* **Scope:** Sphinx root landing page.
* **Changes:**
  * Add an H1 heading (`SQLAlchemy Dialect for BigQuery`) and a 2-sentence introduction explaining that the package provides a SQLAlchemy dialect and optional Alembic support for Google BigQuery.
  * Add four caption-grouped `toctree` blocks, each with `:maxdepth: 2`:
    * `User Guide`: `Quickstart <README>`, `connection`, `types_and_sql`
    * `Optional Extras`: `geography`, `alembic`, `bqstorage`
    * `API Reference`: `reference`
    * `Release Notes`: `CHANGELOG.md`

#### 5. [`docs/connection.rst`](../connection.rst) (Create — Phase 3)

* **Scope:** `1.19.x` connection user guide covering the supported happy path and active pitfalls (all snippets in `.. code-block:: python`; implementer source references: [`sqlalchemy_bigquery/parse_url.py`](../../sqlalchemy_bigquery/parse_url.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), and [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) — do not name private submodules in user-facing prose).
* **Changes:**
  * Document `bigquery://[project]/[dataset]` and three-slash `bigquery:///?...` URL syntax.
  * Document the 6 supported dialect URL query parameters (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) and the 11 supported `QueryJobConfig` URL keys (`clustering_fields`, `create_disposition`, `destination`, `destination_encryption_configuration`, `dry_run`, `labels`, `maximum_bytes_billed`, `priority`, `schema_update_options`, `use_query_cache`, `write_disposition`). Summarize unsupported parameters in one sentence: Legacy SQL and disallowed keys raise `ValueError`, complex job-config keys raise `NotImplementedError`, and unrecognized keys are ignored.
  * Document all 8 `1.19.x` `create_engine()` dialect keyword arguments (`arraysize`, `list_tables_page_size`, `location`, `billing_project_id`, `client_options` accepting `ClientOptions` or a `Mapping`, `credentials_path`, `credentials_info`, `credentials_base64`). Warn that in `1.19.x`, `client_options.scopes` is silently ignored and `client_options.credentials_file` and `client_options.api_key` raise `DuplicateCredentialArgs`.
  * Document `connect_args` (`client` paired with `?user_supplied_client=true`, `bqstorage_client`, `prefer_bqstorage_client`). State the `?user_supplied_client=true` contract accurately:
    * Requires `"true"` (case-insensitive; `"1"` and `"yes"` evaluate to `False`).
    * Bypasses URL `QueryJobConfig`, `default_dataset` (leaving URL project/dataset active for reflection only — recommend `bigquery://?user_supplied_client=true` when the client already defines its project and default dataset), `location`, `billing_project_id`, `client_options`, and all `credentials_*` parameters, while `arraysize` and `list_tables_page_size` still apply.
    * Raises `ValueError` on `engine.connect()` (not `create_engine()`) if `connect_args["client"]` is omitted or `None`.
  * Document `1.19.x` precedence cleanly without turning accidental multi-credential bugs into a documented contract:
    * URL query parameters override `create_engine()` keyword arguments for `location`, `arraysize`, and `list_tables_page_size`.
    * Instruct users to configure only a single credential mechanism (Application Default Credentials (ADC), `credentials_path`, `credentials_info`, or `credentials_base64`), noting that passing any credential keyword argument to `create_engine()` suppresses URL credential parameters.
    * Split project precedence into two rules: **billing/client project** (where query jobs execute and bill) follows `billing_project_id` keyword argument > URL host > explicit service-account credentials / ADC default project; **dataset/catalog project** (metadata reflection, `default_dataset`, and `dataset_project_id`) follows URL host > `billing_project_id` keyword argument > explicit credentials / ADC default project.
  * Document credential masking and safety: `credentials_base64` is masked in `repr(engine)` and `render_as_string(hide_password=True)` (do not name private `_CredentialsHidingURL`), while `str(engine.url)` on SQLAlchemy 1.4 and `make_url()` / `URL.create()` do not mask it. Preserve the `.. warning::` block recommending ADC over `credentials_base64`.
  * Document `execution_options(job_config=...)` and warn that in `1.19.x` it applies only to parameterized single-statement execution (`do_execute()`), **not** parameterless statements (`do_execute_no_params()`, which silently drop `job_config`), multi-row `executemany` batches (`do_executemany()`), or metadata reflection, and warn not to share a single mutable `QueryJobConfig` across concurrent executions because `google-cloud-bigquery`'s DB-API cursor mutates `job_config.query_parameters` in place.
  * Repair migrated `README.rst` defects during migration:
    * In `Adding a Default Dataset`, add `MetaData()` to `Table("table_name", MetaData())` and replace removed `engine.execute("SELECT ...")` with `with engine.connect() as conn: conn.execute(text("SELECT * FROM dataset_b.table")).fetchall()`.
    * In `Supplying Your Own BigQuery Client`, replace tab indentation with spaces and change `'bigquery://some-project/some-dataset?user_supplied_client=True'` to `'bigquery://?user_supplied_client=true'`.
    * In `Authentication` and `Connection String Parameters`, replace deprecated `google-cloud-python.readthedocs.io` and `googlecloudplatform.github.io` URLs with current `cloud.google.com` and `googleapis.dev` links.
    * In `Threading and Multiprocessing`, fix single-backtick italics to `` ``...`` `` inline literals, remove the inaccurate claim that REST `bigquery.Client` uses gRPC (only `BigQueryReadClient` uses gRPC), and state that in `1.19.x` `create_engine()` eagerly instantiates and caches the shared `bigquery.Client`, so `create_engine()` itself must run after `os.fork()`.

#### 6. [`docs/types_and_sql.rst`](../types_and_sql.rst) (Create — Phase 3)

* **Scope:** User guide for tables, BigQuery types, SQL constructs, and dialect limitations (all code snippets in `.. code-block:: python`; implementer source references: [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), [`sqlalchemy_bigquery/_types.py`](../../sqlalchemy_bigquery/_types.py), and [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py)).
* **Changes:**
  * Document table naming conventions covering both `Table("natality", MetaData(), schema="bigquery-public-data.samples")` / `schema="samples"` (fixing the migrated `README.rst` snippets that omit `MetaData()` and pass project ID `bigquery-public-data` where a dataset ID belongs) and dotted names (`dataset.table` and `project.dataset.table`).
  * Document `Column(..., comment=...)` (fixing migrated `Column(..., doc=...)`).
  * Document all 8 `Table(..., bigquery_*)` options implemented in `BigQueryDDLCompiler.post_create_table()`, noting that exact-type (`type(value) is expected_type`, rejecting subclasses) `TypeError` validation applies to the 7 options in `option_datatype_mapping` (all except `bigquery_description`):
    * `bigquery_time_partitioning` (`google.cloud.bigquery.TimePartitioning`; for `DATE` columns, only `MONTH` and `YEAR` are accepted via `DATE_TRUNC` and `TimePartitioning`'s default `DAY` raises `ValueError`; `TIMESTAMP` and `DATETIME` accept `HOUR`, `DAY`, `MONTH`, `YEAR`; `field=None` compiles to `_PARTITIONDATE`; `expiration_ms` maps to `partition_expiration_days`).
    * `bigquery_range_partitioning` (`google.cloud.bigquery.RangePartitioning` with `google.cloud.bigquery.PartitionRange`; mutually exclusive with time partitioning; `field` is required and raises `AttributeError` if omitted; requires a `sqlalchemy.INT` or `sqlalchemy.INTEGER` column — warn that `sqlalchemy.Integer`, `sqlalchemy_bigquery.INT64`, and `sqlalchemy_bigquery.INTEGER` raise `ValueError`; `start` and `end` must be `int`; default `interval=1`).
    * `bigquery_clustering_fields` (`list[str]`).
    * `bigquery_description` (`str`; overrides `Table(..., comment=...)`; not validated by `option_datatype_mapping` — `None` or unsupported types raise `NotImplementedError`).
    * `bigquery_friendly_name` (`str`).
    * `bigquery_expiration_timestamp` (`datetime.datetime`).
    * `bigquery_require_partition_filter` (`bool`).
    * `bigquery_default_rounding_mode` (`str`).
  * Add a 19-row **BigQuery to SQLAlchemy Type Mapping** table covering all 17 core exported type names in `sqlalchemy_bigquery/_types.py` (15 upstream `sqlalchemy.types.*` aliases plus `STRUCT` and `RECORD`), plus `JSON` (`sqlalchemy.JSON`) and optional `GEOGRAPHY` (`sqlalchemy_bigquery.geography.GEOGRAPHY`), stating that:
    * `NUMERIC` and `BIGNUMERIC` are both aliases for `sqlalchemy.types.Numeric`, which compiles to `BIGNUMERIC` when `precision > 38` or `scale > 9` and to `NUMERIC` otherwise.
    * `sqlalchemy.JSON` supports DDL and queries, while reflected `JSON` columns map to `NullType`.
    * `GEOGRAPHY` requires the `[geography]` extra (link via `:doc:` to `geography`).
  * Document `STRUCT` and `RECORD` constructors, subfield access (including bracket access `col["name"]` when a field name collides with a SQLAlchemy `Column` attribute), and the rule that struct field names used in bind parameters must match `[A-Za-z0-9_]+`.
  * Document `safe_cast` and `sqlalchemy.try_cast` (stating its SQLAlchemy `>= 2.0.14` requirement), plus a brief note on offline compilation with `BigQueryDialect()` (and `BigQueryDialect(paramstyle="named")` when unescaped raw SQL dumps are needed).
  * Document `sqlalchemy.func.unnest` (e.g., `func.unnest(table.c.arr).alias("elem").column`), noting that importing `sqlalchemy_bigquery` or calling `create_engine("bigquery://...")` must occur first so the dialect registers `unnest` with SQLAlchemy's `func` registry.
  * Add a **Dialect Limitations** table covering silently omitted `CREATE TABLE` constraints (`PRIMARY KEY`, `FOREIGN KEY`, and `UNIQUE` constraints are omitted from generated DDL), lack of support for indexes, multi-statement transactions or `SAVEPOINT`, autoincrement, and async engines (`create_async_engine()`).

#### 7. [`docs/geography.rst`](../geography.rst) (Create), [`docs/alembic.rst`](../alembic.rst) (Modify), and [`docs/bqstorage.rst`](../bqstorage.rst) (Create) — Phase 3

* **Scope:** Optional-extra user guides (all snippets in `.. code-block:: python`; use `:doc:` for cross-page links).
* **Changes:**
  * `docs/geography.rst` (creates the published `geography.html` target):
    * Document `pip install "sqlalchemy-bigquery[geography]"`, the recommended `from sqlalchemy_bigquery.geography import GEOGRAPHY, WKB, WKT` import (preferred over conditional top-level `sqlalchemy_bigquery` re-exports so missing-extra errors fail clearly at the submodule boundary), `ST_*` functions, and fixed SRID `4326`. Link via `:doc:` to `reference` and state that no GCP API is required beyond the BigQuery API.
    * Document missing-extra behavior: importing `sqlalchemy_bigquery.geography` raises `ModuleNotFoundError`, importing `from sqlalchemy_bigquery import GEOGRAPHY` raises `ImportError` (while `import sqlalchemy_bigquery` succeeds), and reflecting a `GEOGRAPHY` column emits `SAWarning` and falls back to `NullType`.
  * `docs/alembic.rst`:
    * Standardize heading underlines, fix typos (`shemas` → `schemas`, `constrains` → `constraints`), and fix reST inline-literal markup (`` `execute` `` → `` ``execute`` ``).
    * Document `pip install "sqlalchemy-bigquery[alembic]"`, minimal `alembic.ini` (`sqlalchemy.url = bigquery://my-project/my_dataset`, noting a default dataset or `version_table_schema` in `env.py` is required so Alembic can create `alembic_version`) and `env.py`, `alter_column(..., new_column_name=...)`, and link via `:doc:` to `types_and_sql` for DDL limitations.
    * State that Alembic dialect support registers automatically when `sqlalchemy_bigquery` is imported or a `bigquery://` URL is loaded (without naming private `SqlalchemyBigqueryImpl` or Alembic metaclass internals), that registration is skipped when `alembic` is not installed, and that no GCP API is required beyond the BigQuery API.
  * `docs/bqstorage.rst`:
    * Document `pip install "sqlalchemy-bigquery[bqstorage]"`, enabling `bigquerystorage.googleapis.com`, and granting the `bigquery.readsessions.create` IAM permission.
    * Document the `prefer_bqstorage_client=True` default, the per-connection `UserWarning` fallback to REST when `[bqstorage]` is absent (and that `prefer_bqstorage_client=False` suppresses the warning), passing a custom `bqstorage_client`, and streaming multi-page destination-table results versus falling back to REST for single-page cached results or custom endpoints (`client_options.api_endpoint`).

#### 8. [`docs/reference.rst`](../reference.rst) (Modify — Phase 3)

* **Scope:** Explicitly enumerated Core Public API and Optional Geography reference.
* **Changes:**
  * Replace the existing `API Reference` (`^^^`) heading with `API Reference` (`===`). Do not add a separate stability note above `.. automodule:: sqlalchemy_bigquery` (the stability note in `sqlalchemy_bigquery.__doc__` is rendered directly by `.. automodule::`).
  * Use these Sphinx directives (note `BigQueryDialect()` uses Sphinx's empty-signature override to omit its 8 `__init__` keyword arguments, which users pass via `create_engine()` as documented in `docs/connection.rst` while direct `BigQueryDialect()` is for zero-argument offline compilation; include a 1-line description body under `__version__` because `version.py` has no `#:` docstring comment):
    ```rst
    Core Public API
    ---------------

    .. automodule:: sqlalchemy_bigquery

    .. autodata:: sqlalchemy_bigquery.__version__
       :no-value:

       Installed ``sqlalchemy-bigquery`` package version string.

    .. autoclass:: sqlalchemy_bigquery.BigQueryDialect()

    .. autofunction:: sqlalchemy_bigquery.safe_cast

    .. autoclass:: sqlalchemy_bigquery.SafeCast

    .. autoclass:: sqlalchemy_bigquery.STRUCT
    ```
    Include a note that `RECORD` aliases `STRUCT`, a `:doc:` link to the type mapping table in `types_and_sql`, and a footnote stating that `sqlalchemy_bigquery.dialect` is retained as a legacy alias for `BigQueryDialect`. (If `nox -s docs` `-W` flags an inherited annotation on `SafeCast`, override its signature to `.. autoclass:: sqlalchemy_bigquery.SafeCast(expression, type_)`.)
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

#### 9. [`docs/conf.py`](../conf.py) (Modify) and [`docs/_templates/layout.html`](../_templates/layout.html) (Delete) — Phase 3

* **Scope:** Offline Sphinx build configuration and obsolete template removal.
* **Changes:**
  * Delete `docs/_templates/layout.html` and remove `templates_path = ["_templates"]` in `docs/conf.py`.
  * Import `from sqlalchemy_bigquery import __version__` for `release` and `version`.
  * Set `autoclass_content = "class"` and delete `autodoc_default_options`.
  * Prune `extensions` to `["sphinx.ext.autodoc", "sphinx.ext.napoleon", "recommonmark"]`, removing unused or excluded built-in Sphinx extensions inherited from the GAPIC template (`sphinx.ext.autosummary`, `sphinx.ext.coverage`, `sphinx.ext.doctest`, `sphinx.ext.intersphinx`, `sphinx.ext.todo`, `sphinx.ext.viewcode`), `autosummary_generate`, `todo_include_todos`, `intersphinx_mapping`, and the `urllib` probe block.
  * Keep `"designs"` in `exclude_patterns`.
  * Delete `suppress_warnings = ["ref.python"]` unconditionally so `nox -s docs` (`-W`) catches real cross-reference errors.
  * Update `html_theme_options["github_repo"]` from `"python-bigquery-sqlalchemy"` to `"google-cloud-python"`.

#### 10. [`tests/unit/test_doctests.py`](../../tests/unit/test_doctests.py) (Create — Phase 2)

* **Scope:** Unit-test module running stdlib `doctest` on offline compilation docstrings and executing the `README.rst` quickstart against `faux_conn` across Python `3.11`–`3.15` (`nox -s unit`, `prerelease_deps`, `core_deps_from_source`) without editing `noxfile.py`.
* **Changes:**
  * Resolve `REPO_ROOT = Path(__file__).resolve().parents[2]` (points to package root in both git checkouts and unpacked PyPI sdists, where `MANIFEST.in` packages `README.rst` and `tests/`).
  * Import `from . import conftest` (or `from .conftest import setup_table`).
  * Define `_run_object_doctests(obj)` using `doctest.DocTestFinder(recurse=False).find(obj, globs={})` and `doctest.DocTestRunner(verbose=False, optionflags=doctest.NORMALIZE_WHITESPACE)`:
    * Assert that `find()` returns at least one `DocTest` (preventing silent pass if docstring formatting breaks).
    * Run each discovered `DocTest` into `buf = io.StringIO()` via `runner.run(test, out=buf.write)`, accumulating `total_attempted` and `total_failed` (or reading `runner.tries` and `runner.failures`), and assert `total_attempted > 0` and `total_failed == 0, buf.getvalue()`.
  * Define `_extract_python_code_blocks(rst_text: str) -> list[str]` using Python stdlib (`splitlines()` + `textwrap.dedent()`): locate each `.. code-block:: python` directive, skip blank lines and directive option lines (`:...`), collect indented block lines, and return dedented strings.
  * Implement three pytest functions:
    * `test_compilation_doctests`: run `_run_object_doctests` on `sqlalchemy_bigquery.safe_cast` and `sqlalchemy_bigquery.STRUCT` (without mocks).
    * `test_geography_compilation_doctest`: call both `pytest.importorskip("geoalchemy2")` and `pytest.importorskip("shapely")`, import `sqlalchemy_bigquery.geography`, and run `_run_object_doctests(sqlalchemy_bigquery.geography.GEOGRAPHY)` (without mocks).
    * `test_readme_quickstart(faux_conn, capsys)`: read `REPO_ROOT / "README.rst"`, extract Python code blocks with `_extract_python_code_blocks`, assert `len(blocks) == 1`, seed `my_table` via `conftest.setup_table(faux_conn, "my_table", sqlalchemy.Column("id", sqlalchemy.Integer), initial_data=[{"id": 1}, {"id": 2}, {"id": 3}])`, run `exec(compile(blocks[0], str(readme_path), "exec"), {})`, and assert `capsys.readouterr().out == "3\n"`.

#### 11. [`docs/designs/documentation-and-doctests.md`](./documentation-and-doctests.md) and [`docs/designs/README.md`](./README.md) (Modify on merge — Phase 4)

* **Scope:** Design document status update.
* **Changes:** Update `Status: Draft` to `Status: Implemented` in this document and update its status row in [`docs/designs/README.md`](./README.md).

### Untouched Files

* [`noxfile.py`](../../noxfile.py) — `tests/unit/test_doctests.py` runs automatically across all unit, prerelease, and source-dependency sessions.
* [`setup.py`](../../setup.py), [`setup.cfg`](../../setup.cfg), [`.coveragerc`](../../.coveragerc), and [`MANIFEST.in`](../../MANIFEST.in) — no packaging, test-runner, or coverage changes required.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — no upstream client or core changes required.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/`:

* **Unit Tests, Doctests, README Quickstart, and 100% Branch Coverage** (deleting `.coverage` and running both Python `3.11` [SQLAlchemy `1.4.41`] and `3.15` [SQLAlchemy `2.x`] combines coverage across version-branched code before `nox -s cover`):
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  .nox/unit-3-15-protobuf_implementation-upb/bin/pytest -v tests/unit/test_doctests.py
  ```
  Confirm `pytest -v` runs all three tests in `tests/unit/test_doctests.py` with zero unexpected skips (`test_geography_compilation_doctest` runs when `[geography]` is installed in the session).
* **Linting and PyPI reST Validation:**
  ```bash
  nox -s lint lint_setup_py
  ```
* **Sphinx HTML (`-W`, Offline) Build:**
  ```bash
  nox -s docs
  test ! -d docs/_build/html/_modules
  test -f docs/_build/html/geography.html
  test -f docs/_build/html/connection.html
  test -f docs/_build/html/types_and_sql.html
  test -f docs/_build/html/bqstorage.html
  find docs/_build/html -iname '*design*'
  grep -n "geography.html" docs/_build/html/reference.html
  ! grep -q "python2-eol" docs/_build/html/index.html
  ! grep -rnE "struct\.html|readthedocs\.io|googlecloudplatform\.github\.io" README.rst docs/*.rst sqlalchemy_bigquery/
  ```
  Confirm `nox -s docs` passes under `-W`, `docs/_build/html/_modules` does not exist, all four new HTML pages exist, `find` produces no output (no design docs in built HTML), `geography.html` is linked from `reference.html`, the Python 2 banner is gone, and no dead legacy links remain.
* **DocFX Build:** Run separately after verifying `docs/_build/html`, because `nox -s docfx` wipes `docs/_build` and emits DocFX YAML without HTML output:
  ```bash
  nox -s docfx
  test -f docs/_build/html/docfx_yaml/toc.yml
  grep -n "sqlalchemy-bigquery\[geography\]" docs/_build/html/docfx_yaml/sqlalchemy_bigquery.geography.yml
  ```
  Confirm `nox -s docfx` exits `0` with `docs/README.rst` using `.. include:: ../README.rst` and preserves `[geography]` installation instructions in `sqlalchemy_bigquery.geography.yml`.
* **Prerelease Dependencies:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  ```
