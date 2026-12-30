# Documentation Cleanup, Sphinx User Guides, and Standard Doctests

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-30
* **Audience:** `sqlalchemy-bigquery` maintainers and contributors updating PyPI `README.rst`, Sphinx user guides, `docs/conf.py`, public docstrings, and unit-tested documentation examples
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`
* **Roadmap:** Milestone `SQB-4` (`1.M1+`, parallel enhancements to docs for current features off the `1.M2` critical path; prerequisite of `SQB-6` / `2.0.0`), with feature-tied documentation (`docs/bqstorage.rst`, `README.rst` connection/bqstorage trim, and zero-I/O compilation doctests) co-delivered inside `SQB-5` (`1.M2`) in [`2.0-roadmap.md`](./2.0-roadmap.md).
* **Direct Dependencies:** `SQB-4` depends only on `SQB-1` ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)) for the `_core/` file layout; feature-tied docs co-delivered in `SQB-5` build on [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and PyPI `gcb-3.M1`.

---

## Overview

End-user documentation in `sqlalchemy-bigquery` is out of date, contains broken quickstart code and dead links, and has no automated verification in CI. Following [`2.0-roadmap.md`](./2.0-roadmap.md)'s documentation policy—never merge broken links, include documentation changes in the PRs that add or modify a feature, and isolate enhancements to docs for current features into separate parallel stages—this design splits across two delivery points:

* **`SQB-4` (`1.M1+`, after `SQB-1`; parallel off `SQB-5`'s critical path; prerequisite of `SQB-6` / `2.0.0`):**
  * **Offline SQL compilation default:** Set `BigQueryDialect.default_paramstyle = "pyformat"` so direct `BigQueryDialect()` instantiation and `sqlalchemy.create_mock_engine("bigquery://", ...)` emit typed BigQuery placeholders without requiring `paramstyle="pyformat"`.
  * **Current-feature documentation enhancements:** Repair the broken SQLAlchemy 1.4/2.x quickstart, GCP setup links, and Optional Extras summary in `README.rst` (linking only to already-live `googleapis.dev` URLs so zero broken links merge, and retaining existing `README.rst` connection/bqstorage sections if `SQB-5` has not merged yet); single-source `docs/README.rst` via `.. include:: ../README.rst`; add `docs/types_and_sql.rst` and `docs/geography.rst` alongside an updated `docs/alembic.rst`, explicitly enumerated `docs/reference.rst`, cleaned-up `docs/index.rst` and `docs/conf.py`, and deleted 2019 Python 2 banner; and repair non-connection public docstrings (`__init__`, `geography`, `safe_cast`, `STRUCT`).
  * **Automated example verification:** Add `tests/unit/test_doctests.py` to execute the `README.rst` `Usage` quickstart block against `fauxdbi` and run stdlib `doctest` on zero-mock compilation docstrings across SQLAlchemy `1.4.41` and `2.x` without modifying `noxfile.py` (compiling against `BigQueryDialect()` if `SQB-4` merges first, or zero-I/O `create_engine("bigquery://...")` directly if `SQB-5` has already merged).
* **Feature-tied documentation co-delivered in `SQB-5` (`1.M2`, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md)):**
  * Create `docs/bqstorage.rst` alongside `docs/connection.rst` with concrete `google-cloud-bigquery >= <gcb-3.M1>` lazy fetch-time `BigQueryReadClient` wording and register `bqstorage` in `docs/index.rst`.
  * Delete the superseded legacy connection/bqstorage sections from `README.rst` (and `docs/README.rst` if `SQB-4` has not yet switched it to `.. include:: ../README.rst`), linking `README.rst` only to already-live `googleapis.dev` URLs (zero broken links on `main`).
  * If `SQB-4` has already merged, switch compilation doctests (`safe_cast`, `STRUCT`, `GEOGRAPHY`) to zero-I/O `create_engine("bigquery://...")` with `DefaultCredentialsError` enforcement in `tests/unit/test_doctests.py` and tighten `test_readme_quickstart` to assert a single `README.rst` Python block (filtering `1.x` `DefaultScopesFutureWarning`).

---

## The Problem

* **Broken quickstart and inaccurate instructions:** [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) open with `MetaData(bind=engine)`, `autoload=True`, and `select([...])` (removed in SQLAlchemy 2.0), plus `from_obj=table().scalar()` (which raises `TypeError` on both SQLAlchemy 1.4 and 2.0). Other `README.rst` snippets omit `MetaData()`, call `engine.execute()` on bare strings, pass a project ID as a dataset schema, or instruct users to pass `Column(..., doc=...)`, which `BigQueryDDLCompiler` ignores because it reads `column.comment`.
* **Dead links and sparse class docstrings:** `README.rst` links "Enable the BigQuery Storage API" to `bigquery.googleapis.com` instead of `bigquerystorage.googleapis.com` and links to deprecated `readthedocs.io` and `googlecloudplatform.github.io` URLs. Docstrings in [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py) and `sqlalchemy_bigquery/_core/struct.py` link to nonexistent `geography.html` and `struct.html` pages (`GEOGRAPHY.__doc__` also has a `column(GEOGRAPHY)` typo), and `BigQueryDialect.__doc__` lacks user-facing `create_engine("bigquery://...")` usage guidance.
* **Incomplete API reference and missing feature documentation:** [`docs/reference.rst`](../reference.rst) (12 lines) documents only `sqlalchemy_bigquery.geography` and omits every core export in `sqlalchemy_bigquery.__all__`. Documentation is incomplete or missing for core configuration (`billing_project_id`, `client_options`, `credentials_base64`, `connect_args`, `execution_options(job_config=...)`), DDL/SQL and type rules (`Table(..., bigquery_*)` options, `STRUCT`, `func.unnest`, `BIGNUMERIC` precision/scale rules, `sqlalchemy.JSON`, dialect limitations), and optional extras (`[geography]`, `[alembic]`, `[bqstorage]`, `[all]`, missing-extra behavior, and GCP prerequisites).
* **Broken offline compilation default on `BigQueryDialect()`:** `BigQueryDialect` in `sqlalchemy_bigquery/_core/base.py` omits `default_paramstyle = "pyformat"` and inherits SQLAlchemy's `"named"` default, which does not match the `pyformat` placeholder handling in `BigQueryCompiler.visit_bindparam()`. Direct `BigQueryDialect()` instantiation and `sqlalchemy.create_mock_engine("bigquery://", ...)` emit untyped `:param` placeholders instead of `%(param:TYPE)s`, forcing callers and tests to pass `BigQueryDialect(paramstyle="pyformat")`.
* **Stale Sphinx configuration and unverified examples:** [`docs/index.rst`](../index.rst) lacks an H1 heading. [`docs/conf.py`](../conf.py) sets `__version__ = ""`, points `github_repo` to the archived standalone repository `"python-bigquery-sqlalchemy"` instead of `"google-cloud-python"`, retains unused boilerplate Sphinx extensions and five remote intersphinx inventories configured without reachability checks (causing offline `sphinx-build -W` failures), and enables global `autodoc` defaults (`autoclass_content = "both"`, `members: True`) that trigger `-W` failures from inherited SQLAlchemy docstrings and duplicate conditional exports. [`docs/_templates/layout.html`](../_templates/layout.html) is a 2019 Alabaster fork rendering a 2020 Python 2 EOL banner. Neither `nox -s unit` nor `nox -s docs` runs example tests or guards against `README.rst` / `docs/README.rst` drift.

---

## Goals

* Make direct `BigQueryDialect()` and `create_mock_engine("bigquery://", ...)` offline SQL compilation emit typed BigQuery `pyformat` placeholders by default.
* Give PyPI and GitHub users a working, copy-pasteable quickstart compatible with SQLAlchemy 1.4 and 2.x, accurate GCP setup links, shell-quoted optional extras instructions, and a single source of truth shared between `README.rst` and `docs/README.rst`.
* Provide organized Sphinx user guides and an explicit public API reference covering core exports and optional extras without Sphinx build warnings, private-module source pages, or obsolete templates.
* Verify the `README.rst` quickstart and offline SQL-compilation docstrings automatically in CI across SQLAlchemy `1.4.41` and `2.x` without editing `noxfile.py`.

---

## Non-Goals

* User-agent telemetry (`sqlalchemy-bigquery/<__version__>`) — tracked independently outside the `2.0.0` roadmap in [`googleapis/google-cloud-python#19802`](https://github.com/googleapis/google-cloud-python/pull/19802) ([`user-agent-telemetry.md`](./user-agent-telemetry.md)).
* Relocating private modules into `sqlalchemy_bigquery._core/` or `_core/testing/`, mutating `__module__`, or removing `"tests"` (`pytz`) from `extras["all"]` in `setup.py` — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md).
* Authoring `docs/connection.rst`, `BigQueryDialect.__doc__` connection guidance, connection-lifecycle documentation for flat `connect_args`, scalar URL query keys, `sqlalchemy_bigquery.exceptions`, or OAuth scope guidance — owned by `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)) so `docs/connection.rst` is written once alongside the feature PR without blocking on `SQB-4`.
* Changing runtime behavior of optional extras (`[geography]`, `[alembic]`, `[bqstorage]`) or adding PEP 562 `__getattr__` `ImportError` wrappers.
* Adding `gcp-sphinx-docfx-yaml` (`docfx`, the Sphinx extension generating YAML API metadata for `cloud.google.com`) prose or duplicate pages; this design only keeps `nox -s docfx` exiting `0` and places `[geography]` installation instructions in `sqlalchemy_bigquery/geography.py`'s module docstring.
* Extending [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (the SQLite-backed DB-API unit test harness) into a full BigQuery SQL emulator for `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, or `FROM UNNEST(...)`.
* Changing `create_engine()` eager client initialization, URL parsing, `dbapi.connect()`, or OAuth scopes.

---

## Critical User Journeys (CUJs)

### CUJ 1: Following the Quickstart and User Guides on SQLAlchemy 1.4 or 2.x

* **Given:** A Python developer installs `sqlalchemy-bigquery` on SQLAlchemy 1.4.41 or 2.x and reads PyPI (`README.rst`) or the published Sphinx documentation (`googleapis.dev`).
* **When:** They copy the quickstart into a Python script, configure a connection, define BigQuery tables and types, or consult the API reference.
* **Then:** The `README.rst` quickstart pastes into a script without `SyntaxError` from interactive `>>>` prompts; SQLAlchemy 1.4/2.x snippets run without version errors (and `sqlalchemy.try_cast` examples state their SQLAlchemy `>= 2.0.14` minimum); documented links resolve with zero 404s (including `bigquerystorage.googleapis.com`, live `googleapis.dev` links, and Sphinx `:doc:` cross-references); `Column(..., comment=...)` works as documented; and the API reference covers every core public export without Sphinx warnings or inherited internal hooks.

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
| - [geography] install notice      |   docstrings only,  |     types_and_sql.rst               |
| - Verified >>> compilation tests  |   opt-in members,   |     (connection.rst added by SQB-5) |
| - No docs/designs/ links          |   offline build,    | - Optional Extras:                  |
+-----------------------------------+   no viewcode)      |     geography.rst                   |
                                                          |     alembic.rst                     |
+-----------------------------------+  excluded via conf  |     (bqstorage.rst added by SQB-5)  |
| docs/designs/ (Contributors only) |---X (not in Sphinx) | - API Reference:                    |
+-----------------------------------+                     |     reference.rst                   |
                                                          | - Release Notes:                    |
                                                          |     CHANGELOG.md                    |
                                                          +-------------------------------------+
```

#### Single-Source Page and Docstring Ownership

Keeping `.rst` pages flat in `docs/` preserves published URLs (`alembic.html`, `reference.html`), creates `geography.html` and `types_and_sql.html`, and avoids nested-path issues under `nox -s docfx`. Cross-page links inside `docs/*.rst` use Sphinx `:doc:` roles (validated offline by `sphinx-build -W`). To obey [`2.0-roadmap.md`](./2.0-roadmap.md)'s **zero-broken-links** invariant, external `googleapis.dev` links in `README.rst` and Python docstrings must target only URLs already live on `googleapis.dev` (such as the top-level `https://googleapis.dev/python/sqlalchemy-bigquery/latest` index, `alembic.html`, and `reference.html`); never merge external deep links to new `.html` pages (`geography.html`, `types_and_sql.html`, `connection.html`, `bqstorage.html`) before a release publishes them. Direct deep links to new pages may be added only in a post-release follow-up once those pages are live on `googleapis.dev`.

1. **`README.rst` and `docs/README.rst` (PyPI and `docfx` Landing Page):**
   * In `SQB-4`: repair GCP setup links (with an Application Default Credentials preference note), installation, the copy-pasteable SQLAlchemy 1.4/2.x quickstart under `Usage`, a shell-quoted Optional Extras summary, a stability note distinguishing documented public exports from private submodules (without naming `_core` paths), and **Documentation** links pointing only to already-live `googleapis.dev` URLs (`https://googleapis.dev/python/sqlalchemy-bigquery/latest`, `alembic.html`, `reference.html`). Move `Table names`, `Creating tables`, and `Casting with SAFE_CAST` into `docs/types_and_sql.rst`, and replace `docs/README.rst` with a 1-line `.. include:: ../README.rst`. If `SQB-5` has not merged yet, **retain** the existing connection/auth/URL and `bqstorage` sections in `README.rst` (repairing broken `readthedocs.io`/`googlecloudplatform.github.io` URLs) so no live connection docs disappear before `SQB-5`; if `SQB-5` has already merged, preserve `SQB-5`'s trimmed `README.rst`.
   * In `SQB-5` (when adding lazy zero-I/O connections, flat `cparams`, and `<gcb-3.M1>` Storage Read API behavior): delete the superseded legacy connection/auth/URL and `bqstorage` sections from `README.rst` (and from `docs/README.rst` if `SQB-4` has not yet replaced it with `.. include:: ../README.rst`), keeping links aimed at already-live `googleapis.dev` URLs so zero 404 links merge.
2. **`docs/index.rst` (Sphinx Root Page):** In `SQB-4`, add an H1 heading, a brief introduction, and four caption-grouped `toctree` sections (`User Guide` with `Quickstart <README>` and `types_and_sql`, preserving `connection` if `SQB-5` has already merged; `Optional Extras` with `geography` and `alembic`, preserving `bqstorage` if `SQB-5` has already merged; `API Reference` with `reference`; `Release Notes` with `CHANGELOG.md`). In `SQB-5`, add `connection` under `User Guide` and `bqstorage` under `Optional Extras`.
3. **`docs/types_and_sql.rst` (Tables, Types, SQL, and Limitations Guide — `SQB-4`):** Document table naming conventions, `Column(..., comment=...)`, BigQuery `Table` options, the BigQuery-to-SQLAlchemy type mapping (including `BIGNUMERIC` compilation rules, `sqlalchemy.JSON`, and optional `GEOGRAPHY`), `STRUCT`/`RECORD`, `safe_cast` and `sqlalchemy.try_cast` (`>= 2.0.14`), `func.unnest`, and dialect limitations.
4. **`docs/geography.rst`, `docs/alembic.rst` (`SQB-4`), and `docs/bqstorage.rst` (`SQB-5`):** Document installation, usage examples, GCP API and IAM prerequisites, and missing-extra behavior for `[geography]` and `[alembic]` in `SQB-4`. Create `docs/bqstorage.rst` once inside `SQB-5` (when `SQB-5` raises `setup.py` to `google-cloud-bigquery >= <gcb-3.M1>`) with fetch-time lazy `BigQueryReadClient` wording and the concrete published `GCB-3` version.
5. **`docs/reference.rst`, `docs/conf.py`, and `docs/_templates/layout.html` (API Reference and Build Config — `SQB-4`):** Delete the obsolete 2019 Python 2 banner template (`docs/_templates/layout.html`). Update `docs/conf.py` to resolve `__version__`, update `github_repo`, drop unused or excluded built-in Sphinx extensions inherited from the GAPIC (Google Cloud API Client) template (including `sphinx.ext.viewcode`, preventing publication of private module source pages under `_modules/` on `googleapis.dev`), drop remote intersphinx inventories so `nox -s docs` (`-W`) builds offline, switch `autodoc` to opt-in class-only docstrings, and remove `suppress_warnings = ["ref.python"]` so `-W` enforces valid cross-references. Explicitly enumerate Core Public API and Optional Geography symbols in `docs/reference.rst` (preserving `SQB-5`'s `Exceptions` section if `SQB-5` has already merged).
6. **`sqlalchemy_bigquery/{__init__,geography}.py` and `sqlalchemy_bigquery/_core/{base,struct}.py` (Public Docstrings):** In `SQB-4`, document the public API stability boundary in `__init__.py` (rendered once via `.. automodule:: sqlalchemy_bigquery` in `docs/reference.rst`, with `README.rst` also carrying it because `docfx` overwrites `__init__.__doc__`), place `[geography]` installation instructions in `geography.py`'s module docstring (so they remain visible when `docfx` omits `docs/reference.rst` prose), preserve `SQB-1`'s `Import from sqlalchemy_bigquery (...)` docstring notices, replace broken `geography.html` / `struct.html` links with live `https://googleapis.dev/python/sqlalchemy-bigquery/latest`, and add zero-mock `>>>` offline compilation doctests (`BigQueryDialect()` if `SQB-4` merges before `SQB-5`, or zero-I/O `create_engine("bigquery://...")` if `SQB-5` has already merged) to `safe_cast`, `STRUCT`, and `GEOGRAPHY` (leaving `BigQueryDialect.__doc__` connection guidance to `SQB-5`). If `SQB-4` merged before `SQB-5`, `SQB-5` switches those three compilation doctests to zero-I/O `create_engine("bigquery://...")` verified against `DefaultCredentialsError`.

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
* **Direct `README.rst` quickstart verification:** Testing `README.rst`'s `Usage` quickstart block directly against `faux_conn` (which redirects `create_engine()` to an in-memory SQLite database) verifies the exact snippet users copy from PyPI and Sphinx while keeping test-fixture outputs (`3`) out of `sqlalchemy_bigquery.__doc__` and `docs/reference.rst`. If `SQB-4` merges ahead of `SQB-5`, the extractor selects the first `.. code-block:: python` block under the `Usage` heading (while legacy connection snippets remain intact); once `SQB-5` trims the legacy connection sections, it asserts `len(blocks) == 1`. Because `README.rst` is packaged in [`MANIFEST.in`](../../MANIFEST.in), the test runs identically from unpacked PyPI sdists with no `docs/` skip logic. During `1.x` after `SQB-5` merges, `test_readme_quickstart` filters `DefaultScopesFutureWarning` so `-W error` suites remain green without adding `client_options_scopes` to the PyPI quickstart.
* **No Sphinx-only `.. doctest::` directives:** `nox -s docfx` and `nox -s lint_setup_py` reject Sphinx-only `.. doctest::` and `.. testsetup::` directives. Removing `sphinx.ext.doctest` from `docs/conf.py` ensures `nox -s docs` (`-W`) rejects any accidental `.. doctest::` block.
* **SQLAlchemy `1.4.41` and `2.x` intersection:** Executed examples use syntax supported by both SQLAlchemy `1.4.41` and `2.x` (`with engine.connect() as conn:`, `autoload_with=engine`, and SQLAlchemy 2.0-style `select(...)`). Examples requiring SQLAlchemy `>= 2.0.14` (`sqlalchemy.try_cast`) remain in `docs/types_and_sql.rst` with an explicit version note.

---

## Alternatives Considered

### Alternative 1: Combine Docs and Doctests Into `SQB-1` (`_core/` Relocation)

* **Pros:** One fewer design document and PR ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)).
* **Cons:** Bundles Sphinx guide authoring, `README.rst` restructuring, `default_paramstyle = "pyformat"`, and doctest verification into `SQB-1`'s module-relocation and packaging PR, enlarging review scope and coupling unrelated review concerns.
* **Reason for Rejection:** Keeping `SQB-1` (`_core/` layout) and `SQB-4` (`1.M1+` pre-`1.M2` docs, Sphinx config, and example tests) as separate PRs keeps both diffs focused while letting `SQB-4` target `_core/` paths directly.

### Alternative 2: Split Feature Docs Into a Separate Post-`1.M2` `docs:` PR or Author `docs/connection.rst` in `SQB-4`

* **Pros:** Authoring `docs/connection.rst` in `SQB-4` documents `1.19.0` eager behavior before `SQB-5`; splitting `docs/bqstorage.rst`, `README.rst` connection-section trimming, and zero-I/O doctests into a separate post-`1.M2` `docs:` PR shrinks `SQB-5`'s diff slightly; deferring all docs until after `SQB-5` avoids retaining temporary connection sections in `README.rst`.
* **Cons:** Authoring `docs/connection.rst` in `SQB-4` forces rewriting the connection guide in `SQB-5` and couples unrelated Sphinx work to `SQB-5`. Splitting feature docs into a separate `docs:`-prefixed post-`1.M2` PR means Librarian will not cut a release on its own—leaving broken `bqstorage.html` links on `main` and keeping deprecated `1.19.0` connection snippets on PyPI and `cloud.google.com` during the 90-day soak window. Deferring *all* docs until after `SQB-5` leaves broken quickstart snippets, dead `geography.html` / `struct.html` links, and the 2019 Python 2 banner live until `gcb-3.M1` and `SQB-5` (`1.M2`) ship.
* **Reason for Rejection:** Co-delivering feature-tied docs (`docs/connection.rst`, `docs/bqstorage.rst`, `README.rst` connection/bqstorage trim, and zero-I/O doctests) inside `SQB-5` while shipping current-feature doc enhancements in parallel `SQB-4` (with zero broken links merged) ensures PyPI and `googleapis.dev` publish updated connection and Storage API docs immediately in `1.M2` while fixing the broken quickstart early after `SQB-1`.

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
* **Security and Privacy:** Include an Application Default Credentials (ADC) preference note in `README.rst`, and never embed real credentials, project secrets, or private keys in documentation examples or tests (`docs/connection.rst` carries the `credentials_base64` security warning under `SQB-5`).

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **Offline compilation output change from `default_paramstyle = "pyformat"`** | Downstream snapshot tests asserting `:param` or single `%`, and `create_mock_engine("bigquery://", dump)` scripts emitting raw SQL for BigQuery Console / `bq query` (without DB-API unescaping), will see `%(param:TYPE)s` and doubled `%%`. | Document `BigQueryDialect(paramstyle="named")` as the escape hatch in `docs/types_and_sql.rst` / release notes and test `BigQueryDialect()` + `create_mock_engine()` in `tests/unit/test_compiler.py`. |
| **`docfx` prose omission and `__init__.__doc__` overwrite on `cloud.google.com`** | `nox -s docfx` ignores narrative prose in `docs/reference.rst` and replaces `sqlalchemy_bigquery.__init__.__doc__` with a generic package summary. | Keep the public-API stability note in `README.rst` (used as `docfx`'s landing page), place `[geography]` install instructions in `sqlalchemy_bigquery/geography.py`'s module docstring, and verify `nox -s docfx` exits `0`. |
| **Accepted limit: Unexecuted narrative snippets in `docs/*.rst` and unchecked external URLs** | Offline `nox -s docs` (`-W`) validates reST syntax, Pygments highlighting, and internal `:doc:` links, but does not execute prose snippets in the four `docs/*.rst` guides authored here or verify external `https://googleapis.dev/...` / `cloud.google.com` URLs in `README.rst` and docstrings. | Use `:doc:` roles for all cross-page links inside `docs/*.rst`; directly execute `README.rst`'s quickstart in `tests/unit/test_doctests.py`; verify all new HTML targets and absence of dead legacy links in the Verification Plan. |
| **Doctest formatting and dependency-version drift** | `BigQueryCompiler` emits trailing whitespace before `\nFROM`, `sqlalchemy.try_cast` requires SQLAlchemy `>= 2.0.14`, and `extras["geography"]` does not pin `GeoAlchemy2`. | Run compilation doctests with normalized whitespace, keep `try_cast` in `docs/types_and_sql.rst`, keep `GEOGRAPHY`'s doctest to minimal `CreateTable` DDL, and validate across SQLAlchemy `1.4.41`, `2.x`, and `prerelease_deps`. |
| **Relative paths in `README.rst` included from `docs/README.rst`** | Sphinx resolves relative file/image references inside an `.. include:: ../README.rst` target relative to `docs/`. | Keep all links and badges in `README.rst` as full external URLs (already required for PyPI) and verify both `nox -s docs` and `nox -s docfx`. |

---

## Additional Resources

* **Coordinating roadmap:** [`2.0-roadmap.md`](./2.0-roadmap.md) (`SQB-4` in `1.M1+`, parallel off the `1.M2` critical path; feature-tied docs co-delivered in `SQB-5` / `1.M2`)
* **Direct dependencies:** `SQB-1` ([`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md)) for `SQB-4` (`_core/` layout and `Import from sqlalchemy_bigquery (...)` docstring notices); [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and PyPI `gcb-3.M1` for the feature-tied doc items co-delivered in `SQB-5`
* **End-user docs and Sphinx config:** [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/alembic.rst`](../alembic.rst), [`docs/conf.py`](../conf.py), [`docs/_templates/layout.html`](../_templates/layout.html), and [`.repo-metadata.json`](../../.repo-metadata.json)
* **Source modules and test harnesses:** [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), `sqlalchemy_bigquery/_core/base.py`, `sqlalchemy_bigquery/_core/struct.py`, `sqlalchemy_bigquery/_core/types.py`, `sqlalchemy_bigquery/_core/parse_url.py`, `sqlalchemy_bigquery/_core/helpers.py`, [`tests/unit/conftest.py`](../../tests/unit/conftest.py), [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py), and [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py)

---

## Future Improvements

* **Connection guide and lifecycle documentation:** Handled by `SQB-5` ([`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)), which creates `docs/connection.rst` (including OAuth scopes) alongside this design's feature-tied `docs/bqstorage.rst` / `README.rst` trim / zero-I/O doctests, adds `sqlalchemy_bigquery.exceptions` to `docs/reference.rst`, and updates `BigQueryDialect.__doc__`.
* **Post-release deep links in `README.rst` and docstrings:** After releases publishing `geography.html`, `types_and_sql.html`, `connection.html`, and `bqstorage.html` are live on `googleapis.dev`, optionally add direct deep links to those pages in `README.rst` and docstrings without ever merging a broken link.
* **Enable `[alembic]` in system-test CI ([`noxfile.py`](../../noxfile.py)):** Add `"alembic"` to `SYSTEM_TEST_EXTRAS_BY_PYTHON` so [`tests/system/test_alembic.py`](../../tests/system/test_alembic.py) runs in `nox -s system` instead of being skipped.

---

## Detailed Implementation Plan

### Conventions and Execution Checkpoints

* **reST heading underlines:** Standardize heading underlines across all modified and added `.rst` files in this design to `===` (H1), `---` (H2), and `^^^` (H3).
* **Cross-page Sphinx links and zero broken links:** Use `:doc:` roles for all links between pages inside `docs/*.rst`. In `README.rst` and Python docstrings, link only to URLs already live on `googleapis.dev` (`https://googleapis.dev/python/sqlalchemy-bigquery/latest`, `alembic.html`, `reference.html`)—never merge external deep links to new `.html` pages before a release publishes them.

Execute the work cleanly across `SQB-4` (parallel enhancements to docs for current features) and `SQB-5` (feature-tied docs co-delivered with the `1.M2` lifecycle cutover) so every merged PR leaves the repository buildable, testable, and free of broken documentation links:

* **Parallel PR — `SQB-4` (`1.M1+`, after `SQB-1`; off the `1.M2` critical path; prerequisite of `SQB-6` / `2.0.0`; use `fix:` commit prefix for the `default_paramstyle` offline SQL output change and PyPI `README.rst` / docstring repairs):**
  1. **Checkpoint 1 — Offline Dialect Default and Test-Double Cleanup:** Item 1 (`sqlalchemy_bigquery/_core/base.py`, `test_compiler.py`, `fauxdbi.py`).
     * *Verification:* `pytest tests/unit/test_compiler.py` and `nox -s lint`.
  2. **Checkpoint 2 — Non-Connection Docstrings, Quickstart/Link Repairs in `README.rst` + `docs/README.rst`, and Initial Verification Tests:** Items 2, 3, and 8.
     * *Verification:* `rm -f .coverage && nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')" && nox -s cover && nox -s lint_setup_py`.
  3. **Checkpoint 3 — Sphinx Configuration, Non-Connection User Guides, API Reference, and Root Index:** Items 7, 5, 6, 4 (update `docs/conf.py` and create guides/reference before wiring `docs/index.rst`).
     * *Verification:* `SQB-4` checks in `### Verification Plan` (`nox -s docs`, HTML assertions, `nox -s docfx`, `nox -s lint`, `prerelease_deps`).
* **Feature-Tied Docs Co-Delivered in `SQB-5` (`1.M2`, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md); `feat:` commit prefix):**
  4. **Checkpoint 4 — Storage Read API Guide, `README.rst` Connection-Section Trim, Zero-I/O Doctests, and Status Update:** Items 9, 10, 11, and 12 (delivered in `SQB-5` alongside `docs/connection.rst`, coordinating via the 5-file parallel contract in [`2.0-roadmap.md`](./2.0-roadmap.md) Section 4).
     * *Verification:* `SQB-5` checks in `### Verification Plan` (unit/doctest/coverage, `nox -s lint lint_setup_py`, `nox -s docs` including `bqstorage.html` and `connection.html`, `nox -s docfx`, and `prerelease_deps`).

### Target Files — `SQB-4` PR (`1.M1+`, Parallel Current-Feature Docs)

#### 1. `sqlalchemy_bigquery/_core/base.py`, [`tests/unit/test_compiler.py`](../../tests/unit/test_compiler.py), and [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py) (Modify — Checkpoint 1)

* **Scope:** Default offline parameter style fix, compiler unit tests, and `fauxdbi.Connection.close()`.
* **Changes:**
  * On `BigQueryDialect` in `sqlalchemy_bigquery/_core/base.py`, set `default_paramstyle = "pyformat"` alongside existing class attributes (`name`, `driver`, `preparer`, etc.).
  * In `tests/unit/test_compiler.py`, add unit tests verifying that `BigQueryDialect().paramstyle == "pyformat"`, that compiling a statement with a typed bind parameter against `BigQueryDialect()` (without passing `paramstyle`) emits `%(...:TYPE)s` placeholders, and that `sqlalchemy.create_mock_engine("bigquery://", ...)` emits `%(...:TYPE)s` placeholders for a parameterized statement.
  * On `Connection` in `tests/unit/fauxdbi.py`, if `SQB-5` has not already added owned-client teardown, add a 2-line `def close(self): pass` method (leaving the shared in-memory SQLite connection managed by `faux_conn` open) so engines created during `test_readme_quickstart` do not log pool-finalization `AttributeError`s on garbage collection or `engine.dispose()`.

#### 2. Public Docstring Updates: [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), `sqlalchemy_bigquery/_core/base.py`, and `sqlalchemy_bigquery/_core/struct.py` (Modify — Checkpoint 2)

* **Scope:** Public Python docstrings rendered by `docs/reference.rst` and verified by `tests/unit/test_doctests.py`. Keep standard Google-style section ordering (`Args:`, `Returns:`, `Examples:`), avoid `...` continuation lines in doctest blocks, and preserve `SQB-1`'s `Import from sqlalchemy_bigquery (...)` public-import notices on `BigQueryDialect`, `SafeCast`, `safe_cast`, and `STRUCT`.
* **Changes:**
  * `sqlalchemy_bigquery/__init__.py`:
    * Expand the module docstring to state the public API boundary (use `sqlalchemy.create_engine("bigquery://...")`, Alembic, and top-level `sqlalchemy_bigquery` / `sqlalchemy_bigquery.geography` imports; private submodules are unsupported) without naming `_core` paths. Do not put a `faux_conn`-dependent `>>>` block here (`README.rst`'s quickstart is tested directly in Item 8).
  * `sqlalchemy_bigquery/geography.py`:
    * Add a module docstring stating `pip install "sqlalchemy-bigquery[geography]"` and listing `GEOGRAPHY`, `WKB`, and `WKT`.
    * In `GEOGRAPHY.__doc__`: state that SRID is fixed to `4326`, replace the unpublished `geography.html` URL with already-live `https://googleapis.dev/python/sqlalchemy-bigquery/latest` (zero broken links on `main`), and replace the incomplete `class Lake(Base):` snippet (which contains the `column(GEOGRAPHY)` typo) with this self-contained offline compilation doctest (note `geoalchemy2.Geography.get_col_spec()` emits lowercase `geography`):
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
  * `sqlalchemy_bigquery/_core/base.py`:
    * Leave `BigQueryDialect.__doc__` connection guidance to `SQB-5`.
    * Extend `safe_cast.__doc__` (preserving `SQB-1`'s `Import from sqlalchemy_bigquery (...)` notice) with this self-contained offline compilation doctest:
      ```python
      >>> from sqlalchemy import Integer, String, column, select
      >>> from sqlalchemy_bigquery import BigQueryDialect, safe_cast
      >>> stmt = select(safe_cast(column("raw", String), Integer))
      >>> print(stmt.compile(dialect=BigQueryDialect()))
      SELECT SAFE_CAST(`raw` AS INT64) AS `raw`
      ```
    * Do not add `unnest.__doc__` here (`base.unnest` is not exported in `__all__`, rendered in `docs/reference.rst`, or executed by `test_doctests.py`; `func.unnest` is documented in `docs/types_and_sql.rst`).
  * `sqlalchemy_bigquery/_core/struct.py`:
    * Rewrite `STRUCT.__doc__` (preserving `SQB-1`'s `Import from sqlalchemy_bigquery (...)` notice) to replace the broken `struct.html` link with already-live `https://googleapis.dev/python/sqlalchemy-bigquery/latest` (zero broken links on `main`), document keyword and positional tuple constructors and subfield access (noting bracket access `col["name"]` is required when a field name collides with a SQLAlchemy `Column` attribute such as `name` or `type`), note that struct field names used in bind parameters must match `[A-Za-z0-9_]+`, and add this self-contained offline compilation doctest:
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

#### 3. [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) (Modify — Checkpoint 2)

* **Scope:** PyPI landing page in docutils-only reST (no Sphinx-only roles, no `.. doctest::` directives, and all links/badges as full external URLs) plus 1-line `docs/README.rst` include file.
* **Changes:**
  * Restructure `README.rst` using this section outline (dropping the 33-line `virtualenv` / `Mac/Linux` / `Windows` subsections in favor of a 1-sentence virtual-environment note):
    1. **SQLAlchemy Dialect for BigQuery** (`===`): badges and published `googleapis.dev`, `cloud.google.com`, and `docs.sqlalchemy.org/en/20/dialects/` links; normalize capitalization to `SQLAlchemy`.
    2. **Quick Start** (`---`): GCP setup links — project (`https://console.cloud.google.com/project`), `[Optional]` billing (`https://cloud.google.com/billing/docs/how-to/modify-project#enable_billing_for_a_project`), BigQuery API (`https://console.cloud.google.com/apis/library/bigquery.googleapis.com`), `[Optional]` BigQuery Storage API (`https://console.cloud.google.com/apis/library/bigquerystorage.googleapis.com`), and authentication (`https://cloud.google.com/docs/authentication/client-libraries`). Include a 1-sentence security note recommending [Application Default Credentials](https://cloud.google.com/docs/authentication/application-default-credentials) over embedded service-account keys.
    3. **Installation** (`---`): `pip install sqlalchemy-bigquery` (with a 1-sentence link to `venv`/`virtualenv`), followed by an **Optional Extras** (`^^^`) table with columns `Extra`, `Install Command`, `Purpose`, and `Documentation` covering shell-quoted commands (`pip install "sqlalchemy-bigquery[geography]"`, `pip install "sqlalchemy-bigquery[alembic]"`, `pip install "sqlalchemy-bigquery[bqstorage]"`, and `pip install "sqlalchemy-bigquery[all]"` described as `"All optional extras"`), linking `[alembic]` to already-live `https://googleapis.dev/python/sqlalchemy-bigquery/latest/alembic.html` and linking `[geography]` and `[bqstorage]` to already-live `https://googleapis.dev/python/sqlalchemy-bigquery/latest` (avoiding unpublished `.html` deep links until a release publishes them).
    4. **Usage** (`---`): open with the copy-pasteable `.. code-block:: python` quickstart snippet verified by `tests/unit/test_doctests.py`:
       ```rst
       .. code-block:: python

           from sqlalchemy import MetaData, Table, create_engine, func, select

           engine = create_engine("bigquery://my-project/my_dataset")
           table = Table("my_table", MetaData(), autoload_with=engine)

           with engine.connect() as conn:
               count = conn.execute(select(func.count()).select_from(table)).scalar()
               print(count)
       ```
    5. **Documentation** (`---`): bulleted links to already-live `googleapis.dev` pages (`https://googleapis.dev/python/sqlalchemy-bigquery/latest`, `alembic.html`, and `reference.html`), avoiding unpublished `.html` deep links until published on `googleapis.dev`.
    6. **Public API vs. Internal Modules** (`---`): stability note distinguishing documented top-level `sqlalchemy_bigquery` / `sqlalchemy_bigquery.geography` exports from private submodules (without naming `_core` paths).
    7. **Contributing** (`---`): retained from current `README.rst`.
  * Migrate non-connection sections out of `README.rst` and coordinate with `SQB-5`:
    * Move `Table names`, `Creating tables`, and `Casting with SAFE_CAST` into `docs/types_and_sql.rst` (applying all repairs listed in Item 5).
    * If `SQB-5` has not merged yet, **retain** the existing `Project`, `Authentication`, `Location`, `Batch size`, `Page size for dataset.list_tables`, `Adding a Default Dataset`, `Connection String Parameters`, `Supplying Your Own BigQuery Client`, `Threading and Multiprocessing`, and `Installations when processing large datasets` sections in `README.rst` temporarily (replacing their broken `readthedocs.io` and `googlecloudplatform.github.io` URLs with current `cloud.google.com` / `googleapis.dev` URLs) so zero live connection docs are lost before `SQB-5`; if `SQB-5` has already merged, preserve `SQB-5`'s trimmed `README.rst`.
  * Replace the entire content of `docs/README.rst` with a single line: `.. include:: ../README.rst`.

#### 4. [`docs/index.rst`](../index.rst) (Modify — `SQB-4` Checkpoint 3, Last)

* **Scope:** Sphinx root landing page.
* **Changes:**
  * Add an H1 heading (`SQLAlchemy Dialect for BigQuery`) and a 2-sentence introduction explaining that the package provides a SQLAlchemy dialect and optional Alembic support for Google BigQuery.
  * Add four caption-grouped `toctree` blocks, each with `:maxdepth: 2`:
    * `User Guide`: `Quickstart <README>`, `types_and_sql` *(plus `connection` if `SQB-5` has already created `docs/connection.rst`; otherwise `SQB-5` adds `connection` when it merges)*
    * `Optional Extras`: `geography`, `alembic` *(plus `bqstorage` if `SQB-5` has already created `docs/bqstorage.rst`; otherwise `SQB-5` adds `bqstorage` when it merges)*
    * `API Reference`: `reference`
    * `Release Notes`: `CHANGELOG.md`

#### 5. `docs/types_and_sql.rst` (Create — Checkpoint 3)

* **Scope:** User guide for tables, BigQuery types, SQL constructs, and dialect limitations (all code snippets in `.. code-block:: python`; implementer source references: `sqlalchemy_bigquery/_core/base.py`, `sqlalchemy_bigquery/_core/types.py`, and `sqlalchemy_bigquery/_core/struct.py`).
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
  * Add a 19-row **BigQuery to SQLAlchemy Type Mapping** table covering all 17 core exported type names in `sqlalchemy_bigquery/_core/types.py` (15 upstream `sqlalchemy.types.*` aliases plus `STRUCT` and `RECORD`), plus `JSON` (`sqlalchemy.JSON`) and optional `GEOGRAPHY` (`sqlalchemy_bigquery.geography.GEOGRAPHY`), stating that:
    * `NUMERIC` and `BIGNUMERIC` are both aliases for `sqlalchemy.types.Numeric`, which compiles to `BIGNUMERIC` when `precision > 38` or `scale > 9` and to `NUMERIC` otherwise.
    * `sqlalchemy.JSON` supports DDL and queries, while reflected `JSON` columns map to `NullType`.
    * `GEOGRAPHY` requires the `[geography]` extra (link via `:doc:` to `geography`).
  * Document `STRUCT` and `RECORD` constructors, subfield access (including bracket access `col["name"]` when a field name collides with a SQLAlchemy `Column` attribute), and the rule that struct field names used in bind parameters must match `[A-Za-z0-9_]+`.
  * Document `safe_cast` and `sqlalchemy.try_cast` (stating its SQLAlchemy `>= 2.0.14` requirement), plus a brief note on offline compilation with `BigQueryDialect()` (and `BigQueryDialect(paramstyle="named")` when unescaped raw SQL dumps are needed).
  * Document `sqlalchemy.func.unnest` (e.g., `func.unnest(table.c.arr).alias("elem").column`), noting that importing `sqlalchemy_bigquery` or calling `create_engine("bigquery://...")` must occur first so the dialect registers `unnest` with SQLAlchemy's `func` registry.
  * Add a **Dialect Limitations** table covering silently omitted `CREATE TABLE` constraints (`PRIMARY KEY`, `FOREIGN KEY`, and `UNIQUE` constraints are omitted from generated DDL), lack of support for indexes, multi-statement transactions or `SAVEPOINT`, autoincrement, and async engines (`create_async_engine()`).

#### 6. `docs/geography.rst` (Create) and [`docs/alembic.rst`](../alembic.rst) (Modify) — `SQB-4` Checkpoint 3

* **Scope:** Non-connection optional-extra user guides (`docs/bqstorage.rst` is created once inside `SQB-5`; all snippets in `.. code-block:: python`; use `:doc:` for cross-page links).
* **Changes:**
  * `docs/geography.rst` (creates the published `geography.html` target):
    * Document `pip install "sqlalchemy-bigquery[geography]"`, the recommended `from sqlalchemy_bigquery.geography import GEOGRAPHY, WKB, WKT` import (preferred over conditional top-level `sqlalchemy_bigquery` re-exports so missing-extra errors fail clearly at the submodule boundary), `ST_*` functions, and fixed SRID `4326`. Link via `:doc:` to `reference` and state that no GCP API is required beyond the BigQuery API.
    * Document missing-extra behavior: importing `sqlalchemy_bigquery.geography` raises `ModuleNotFoundError`, importing `from sqlalchemy_bigquery import GEOGRAPHY` raises `ImportError` (while `import sqlalchemy_bigquery` succeeds), and reflecting a `GEOGRAPHY` column emits `SAWarning` and falls back to `NullType`.
  * `docs/alembic.rst`:
    * Standardize heading underlines, fix typos (`shemas` → `schemas`, `constrains` → `constraints`), and fix reST inline-literal markup (`` `execute` `` → `` ``execute`` ``).
    * Document `pip install "sqlalchemy-bigquery[alembic]"`, minimal `alembic.ini` (`sqlalchemy.url = bigquery://my-project/my_dataset`, noting a default dataset or `version_table_schema` in `env.py` is required so Alembic can create `alembic_version`) and `env.py`, `alter_column(..., new_column_name=...)`, and link via `:doc:` to `types_and_sql` for DDL limitations.
    * State that Alembic dialect support registers automatically when `sqlalchemy_bigquery` is imported or a `bigquery://` URL is loaded (without naming private `SqlalchemyBigqueryImpl` or Alembic metaclass internals), that registration is skipped when `alembic` is not installed, and that no GCP API is required beyond the BigQuery API.

#### 7. [`docs/reference.rst`](../reference.rst) (Modify), [`docs/conf.py`](../conf.py) (Modify), and [`docs/_templates/layout.html`](../_templates/layout.html) (Delete) — `SQB-4` Checkpoint 3

* **Scope:** Explicitly enumerated Core Public API and Optional Geography reference, offline Sphinx build configuration, and obsolete template removal.
* **Changes (`docs/reference.rst`):**
  * Replace the existing `API Reference` (`^^^`) heading with `API Reference` (`===`). Do not add a separate stability note above `.. automodule:: sqlalchemy_bigquery` (the stability note in `sqlalchemy_bigquery.__doc__` is rendered directly by `.. automodule::`).
  * Use these Sphinx directives (note `BigQueryDialect()` uses Sphinx's empty-signature override to omit its 8 `__init__` keyword arguments, which users pass via `create_engine()` while direct `BigQueryDialect()` is for zero-argument offline compilation; include a 1-line description body under `__version__` because `version.py` has no `#:` docstring comment):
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
  * Add the Optional Geography section (and preserve `SQB-5`'s `Exceptions` section if `SQB-5` has already merged):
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
* **Changes (`docs/conf.py` and `docs/_templates/layout.html`):**
  * Delete `docs/_templates/layout.html` and remove `templates_path = ["_templates"]` in `docs/conf.py`.
  * Import `from sqlalchemy_bigquery import __version__` for `release` and `version`.
  * Set `autoclass_content = "class"` and delete `autodoc_default_options`.
  * Prune `extensions` to `["sphinx.ext.autodoc", "sphinx.ext.napoleon", "recommonmark"]`, removing unused or excluded built-in Sphinx extensions inherited from the GAPIC template (`sphinx.ext.autosummary`, `sphinx.ext.coverage`, `sphinx.ext.doctest`, `sphinx.ext.intersphinx`, `sphinx.ext.todo`, `sphinx.ext.viewcode`), `autosummary_generate`, `todo_include_todos`, `intersphinx_mapping`, and the `urllib` probe block.
  * Keep `"designs"` in `exclude_patterns`.
  * Delete `suppress_warnings = ["ref.python"]` unconditionally so `nox -s docs` (`-W`) catches real cross-reference errors.
  * Update `html_theme_options["github_repo"]` from `"python-bigquery-sqlalchemy"` to `"google-cloud-python"`.

#### 8. `tests/unit/test_doctests.py` (Create — `SQB-4` Checkpoint 2)

* **Scope:** Unit-test module running stdlib `doctest` on offline compilation docstrings and executing the `README.rst` `Usage` quickstart block against `faux_conn` across Python `3.11`–`3.15` (`nox -s unit`, `prerelease_deps`, `core_deps_from_source`) without editing `noxfile.py`.
* **Changes:**
  * Resolve `REPO_ROOT = Path(__file__).resolve().parents[2]` (points to package root in both git checkouts and unpacked PyPI sdists, where `MANIFEST.in` packages `README.rst` and `tests/`).
  * Import `from . import conftest` (or `from .conftest import setup_table`).
  * Define `_run_object_doctests(obj)` using `doctest.DocTestFinder(recurse=False).find(obj, globs={})` and `doctest.DocTestRunner(verbose=False, optionflags=doctest.NORMALIZE_WHITESPACE)`:
    * Assert that `find()` returns at least one `DocTest` (preventing silent pass if docstring formatting breaks).
    * Run each discovered `DocTest` into `buf = io.StringIO()` via `runner.run(test, out=buf.write)`, accumulating `total_attempted` and `total_failed`, and assert `total_attempted > 0` and `total_failed == 0, buf.getvalue()`.
  * Define `_extract_python_code_blocks(rst_text: str) -> list[str]` using Python stdlib (`splitlines()` + `textwrap.dedent()`): locate each `.. code-block:: python` directive, skip blank lines and directive option lines (`:...`), collect indented block lines, and return dedented strings.
  * Implement three pytest functions:
    * `test_compilation_doctests`: run `_run_object_doctests` on `sqlalchemy_bigquery.safe_cast` and `sqlalchemy_bigquery.STRUCT` (without mocks).
    * `test_geography_compilation_doctest`: call both `pytest.importorskip("geoalchemy2")` and `pytest.importorskip("shapely")`, import `sqlalchemy_bigquery.geography`, and run `_run_object_doctests(sqlalchemy_bigquery.geography.GEOGRAPHY)` (without mocks).
    * `test_readme_quickstart(faux_conn, capsys)`: read `REPO_ROOT / "README.rst"`, extract Python code blocks with `_extract_python_code_blocks`, take the first block (the `Usage` quickstart, while legacy connection blocks remain until `SQB-5`; if `SQB-5` has already merged, assert `len(blocks) == 1`), seed `my_table` via `conftest.setup_table(faux_conn, "my_table", sqlalchemy.Column("id", sqlalchemy.Integer), initial_data=[{"id": 1}, {"id": 2}, {"id": 3}])`, run `exec(compile(blocks[0], str(readme_path), "exec"), {})` (filtering `DefaultScopesFutureWarning` if `SQB-5` has already merged), and assert `capsys.readouterr().out == "3\n"`.

### Target Files — Feature-Tied Docs Co-Delivered in `SQB-5` (`1.M2`, [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md))

#### 9. `docs/bqstorage.rst` (Create) and [`docs/index.rst`](../index.rst) (Modify) — `SQB-5` Checkpoint 4

* **Scope:** Single-pass BigQuery Storage Read API guide against `google-cloud-bigquery >= <gcb-3.M1>` and index registration, co-delivered in `SQB-5` alongside `docs/connection.rst`.
* **Changes:**
  * Follow the **Symbolic-to-Concrete Version Substitution Protocol** in [`2.0-roadmap.md`](./2.0-roadmap.md) — substitute the published PyPI version of `GCB-3` for `<gcb-3.M1>` (never commit literal `gcb-3.M1`).
  * Create `docs/bqstorage.rst` documenting:
    * `pip install "sqlalchemy-bigquery[bqstorage]"`, enabling `bigquerystorage.googleapis.com`, and granting `bigquery.readsessions.create` IAM permission.
    * The `prefer_bqstorage_client=True` default, the `UserWarning` fallback to REST when `[bqstorage]` is absent (and suppressing it with `prefer_bqstorage_client=False`), passing a custom `bqstorage_client`, fetch-time lazy `BigQueryReadClient` creation (`google-cloud-bigquery >= <gcb-3.M1>` `Cursor._try_fetch()`), and streaming multi-page destination-table results versus falling back to REST for single-page cached results or custom endpoints (`client_options.api_endpoint`).
  * Add `bqstorage` alongside `connection` in `docs/index.rst` (under `Optional Extras` if `SQB-4` has already merged, or in the flat `toctree` if `SQB-4` merges later).

#### 10. [`README.rst`](../../README.rst) (and [`docs/README.rst`](../README.rst) if `SQB-4` has not merged) (Modify — `SQB-5` Checkpoint 4)

* **Scope:** Remove superseded legacy connection/bqstorage sections in `SQB-5` alongside creating `docs/connection.rst` and `docs/bqstorage.rst`, obeying the zero-broken-links rule.
* **Changes:**
  * Delete the superseded `Project`, `Authentication`, `Location`, `Batch size`, `Page size for dataset.list_tables`, `Adding a Default Dataset`, `Connection String Parameters`, `Supplying Your Own BigQuery Client`, `Threading and Multiprocessing`, and `Installations when processing large datasets` sections from `README.rst` (and from `docs/README.rst` if `SQB-4` has not yet replaced it with `.. include:: ../README.rst`).
  * Point users to already-live `https://googleapis.dev/python/sqlalchemy-bigquery/latest` for the connection and Storage Read API guides—do **not** merge external deep links to unpublished `connection.html` or `bqstorage.html` ahead of `1.M2` publishing on `googleapis.dev`.

#### 11. Zero-I/O Compilation Doctests & Quickstart Tightening: `sqlalchemy_bigquery/_core/base.py`, `sqlalchemy_bigquery/_core/struct.py`, [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), and `tests/unit/test_doctests.py` (Modify — `SQB-5` Checkpoint 4 if `SQB-4` has merged; otherwise applied directly in `SQB-4`)

* **Scope:** Switch compilation doctests to zero-I/O `create_engine("bigquery://...")` and tighten `test_readme_quickstart`.
* **Changes:**
  * Update compilation doctests on `safe_cast.__doc__`, `STRUCT.__doc__`, and `GEOGRAPHY.__doc__` (preserving `SQB-1`'s public import notices) to compile against zero-I/O `create_engine("bigquery://...")` (while keeping `BigQueryDialect()` coverage in `tests/unit/test_compiler.py`).
  * In `tests/unit/test_doctests.py`:
    * Monkeypatch `google.auth.default` in `test_compilation_doctests` and `test_geography_compilation_doctest` to raise `DefaultCredentialsError` so offline zero-I/O is verified deterministically.
    * Tighten `test_readme_quickstart` to assert `len(blocks) == 1` (confirming only the quickstart Python block remains in `README.rst`) and filter `sqlalchemy_bigquery.exceptions.DefaultScopesFutureWarning` during `1.x` so `-W error` suites remain green.

#### 12. [`docs/designs/documentation-and-doctests.md`](./documentation-and-doctests.md) (Modify once both `SQB-4` and `SQB-5` have merged)

* **Scope:** Design document status update.
* **Changes:** Update `Status: Draft` to `Status: Implemented` once both `SQB-4` and `SQB-5` have merged.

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
  test -f docs/_build/html/types_and_sql.html
  # In SQB-5: also assert connection.html and bqstorage.html exist
  # test -f docs/_build/html/connection.html
  # test -f docs/_build/html/bqstorage.html
  find docs/_build/html -iname '*design*'
  ! grep -q "python2-eol" docs/_build/html/index.html
  ! grep -rnE "struct\.html|readthedocs\.io|googlecloudplatform\.github\.io" README.rst docs/*.rst sqlalchemy_bigquery/
  ! grep -rnE "googleapis\.dev/python/sqlalchemy-bigquery/latest/(geography|types_and_sql|connection|bqstorage)\.html" README.rst sqlalchemy_bigquery/
  ```
  Confirm `nox -s docs` passes under `-W`, `docs/_build/html/_modules` does not exist, `geography.html` and `types_and_sql.html` exist in `SQB-4` (and `connection.html` + `bqstorage.html` exist in `SQB-5`), `find` produces no output (no design docs in built HTML), the Python 2 banner is gone, no dead legacy links or unpublished `googleapis.dev` deep links were merged into `README.rst` or Python docstrings, and in `SQB-5` no symbolic version labels appear in `setup.py`, `testing/`, `sqlalchemy_bigquery/`, `tests/`, `README.rst`, or `docs/*.rst`.
* **DocFX Build:** Run separately after verifying `docs/_build/html`, because `nox -s docfx` wipes `docs/_build` and emits DocFX YAML without HTML output:
  ```bash
  nox -s docfx
  find docs/_build/html -iname '*design*'
  test -f docs/_build/html/docfx_yaml/toc.yml
  grep -n "sqlalchemy-bigquery\[geography\]" docs/_build/html/docfx_yaml/sqlalchemy_bigquery.geography.yml
  ```
  Confirm `nox -s docfx` exits `0` with `docs/README.rst` using `.. include:: ../README.rst` and preserves `[geography]` installation instructions in `sqlalchemy_bigquery.geography.yml`.
* **Prerelease Dependencies:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  ```
