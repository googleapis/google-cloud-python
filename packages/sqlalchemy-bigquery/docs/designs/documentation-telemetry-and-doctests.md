# User-Agent Telemetry, Documentation Modernization, and Standard Doctests

* **Author:** Tim Sweña
* **Status:** Draft
* **Date:** 2026-12-28
* **Audience:** End users adopting `sqlalchemy-bigquery` through SQLAlchemy and Alembic, plus contributors modernizing telemetry, Sphinx guides, PyPI `README.rst`, and automated doctests without breaking private imports.
* **Baseline:** `sqlalchemy-bigquery==1.19.0`, `sqlalchemy>=1.4.41,<3.0.0`, `google-cloud-bigquery>=3.20.1,<4.0.0`, `python_requires=">=3.11"`.
* **Companion designs:** [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md)

---

## Overview

`sqlalchemy-bigquery` has two high-value, zero-breaking-change improvements that were previously bundled inside larger structural/breaking designs (`engine-and-connection-lifecycle.md` Stage `1b` and `public-api-extras-and-private-internals.md` Phase `1b`):

1. **User-agent telemetry (`sqlalchemy-bigquery/<__version__>`):** Today `google_client_info()` sends only `sqlalchemy/<sqlalchemy.__version__>`, making active `sqlalchemy-bigquery` versions invisible in BigQuery API telemetry ahead of `2.0.0`.
2. **End-user documentation modernization, Sphinx cleanup, and unit-tested doctests:** Today `README.rst` and `docs/README.rst` open with a broken quickstart (`MetaData(bind=engine)`, `autoload=True`, `table().scalar()`), instruct users to use ignored `Column(..., doc=...)`, omit optional extras (`[geography]`, `[alembic]`), and point to dead links (`geography.html`, `struct.html`, wrong Storage API URL); `docs/reference.rst` omits every core export in `sqlalchemy_bigquery.__all__`; `docs/conf.py` sets `__version__ = ""` and keeps an obsolete 2020 Python 2 EOL banner template (`docs/_templates/layout.html`); and CI runs zero doctests.

Neither of these requires moving private modules into `sqlalchemy_bigquery._core/`, breaking undocumented imports, changing `setup.py` extras, or bumping `google-cloud-bigquery` to `3.48.0`. Splitting them into this standalone design lets them ship immediately in `1.19.x` as uncontroversial PRs:

* **Phase 1a (User-Agent Telemetry — `1.19.x`):** Append `sqlalchemy-bigquery/<__version__>` inside `google_client_info()` when `user_agent is None` (preserving explicit `user_agent="..."` pass-through) with unit tests in `tests/unit/test_helpers.py`.
* **Phase 1b (Documentation Architecture, Sphinx Configuration, & Standard Doctests — `1.19.x`):** Trim `README.rst` / byte-identical `docs/README.rst` to a working SQLAlchemy 1.4/2.x quickstart + quoted Optional Extras summary + canonical `googleapis.dev` links; establish single-source Sphinx guides (`docs/connection.rst`, `docs/types_and_sql.rst`, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`); rebuild `docs/index.rst`, `docs/reference.rst`, and `docs/conf.py`; delete `docs/_templates/layout.html`; fix public docstrings; and add `tests/unit/test_doctests.py` (Tier A offline compilation doctests, Tier B `faux_conn` execution doctests, and sdist-safe `README.rst` == `docs/README.rst` parity verification).
* **Phase 2 (Post-Lifecycle Cutover Follow-Up — after [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) Stage `1a`):** Update `docs/connection.rst` for flat `connect_args` / 1:1 scalar URL keys / bare `"bigquery://"` + `connect_args={"client": ...}`, upgrade Tier A compilation doctests from `BigQueryDialect(paramstyle="pyformat")` to zero-I/O `create_engine("bigquery://...")`, and verify `sqlalchemy_bigquery.exceptions` renders under Tier 1 in `docs/reference.rst`.

> **Path coordination with [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md):** Order-independent with `_core/` relocation. `tests/unit/test_doctests.py` imports only public symbols (`sqlalchemy_bigquery.*`) and requires zero updates when `_core/` moves occur. If `_core/` relocation merges first, apply the Phase 1a/1b edits to `_helpers.py`, `base.py`, and `_struct.py` under `sqlalchemy_bigquery/_core/{helpers,base,struct}.py`.

---

## The Problem

* **No `sqlalchemy-bigquery` version telemetry:** `google_client_info()` in [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) sends `sqlalchemy/<sqlalchemy.__version__>` without `sqlalchemy_bigquery.__version__`, preventing maintainers from observing dialect adoption or `1.x` → `2.0.0` migration progress.
* **Broken quickstart, inaccurate instructions, and dead links:** [`README.rst`](../../README.rst) and [`docs/README.rst`](../README.rst) open with `MetaData(bind=engine)`, `autoload=True`, `select([...])`, and `from_obj=table().scalar()`, which fails on SQLAlchemy 2.0 and raises `TypeError` even on SQLAlchemy 1.4. `README.rst` recommends `Column(..., doc=...)`, which `BigQueryDDLCompiler` silently ignores (it reads `column.comment`). It links "Enable the BigQuery Storage API" to `bigquery.googleapis.com` instead of `bigquerystorage.googleapis.com` and links to deprecated `readthedocs.io` and `googlecloudplatform.github.io` URLs. Docstrings in `geography.py` and `_struct.py` link to nonexistent `geography.html` and `struct.html` pages (`GEOGRAPHY.__doc__` also has a `column(GEOGRAPHY)` typo), and `BigQueryDialect.__doc__` points end users to an excluded GitHub-only design doc path.
* **Incomplete API reference and undocumented dialect surfaces:** [`docs/reference.rst`](../reference.rst) (12 lines) documents only `sqlalchemy_bigquery.geography` and omits every core export in `sqlalchemy_bigquery.__all__`. Core non-import surfaces (`billing_project_id`, `client_options`, `credentials_base64`, `connect_args`, `execution_options(job_config=...)`, `Table(..., bigquery_*)` constraints, `STRUCT`, `func.unnest`, `BIGNUMERIC`'s precision/scale rule, `sqlalchemy.JSON`, and dialect limitations) and optional extras (`[geography]`, `[alembic]`, `[bqstorage]`, `[all]`, missing-extra behavior, and GCP prerequisites) are incomplete or missing.
* **Stale Sphinx config and unverified examples:** [`docs/index.rst`](../index.rst) lacks an H1 heading, [`docs/conf.py`](../conf.py) sets `__version__ = ""`, `github_repo = "python-bigquery-sqlalchemy"`, and global `autodoc` defaults (`autoclass_content = "both"`, `members: True`) that cause `-W` collisions, [`docs/_templates/layout.html`](../_templates/layout.html) is a 2019 Alabaster fork rendering a 2020 Python 2 EOL banner, and neither `nox -s unit` nor `nox -s docs` runs doctests or checks `README.rst` / `docs/README.rst` parity.

---

## Goals

* **Phase 1a (User-Agent Telemetry — `1.19.x`):**
  * Update `google_client_info()` to format `f"{USER_AGENT_TEMPLATE.format(sqlalchemy.__version__)} sqlalchemy-bigquery/{__version__}"` when `user_agent is None`, preserving explicit `user_agent="..."` arguments unmodified.
* **Phase 1b (Docs Architecture, Sphinx Config, & Standard Doctests — `1.19.x`):**
  * Trim `README.rst` and byte-identical `docs/README.rst` into a concise PyPI landing page with a working SQLAlchemy 1.4/2.x quickstart (`.. code-block:: pycon`), `Column(..., comment=...)`, shell-quoted Optional Extras summary (`[geography]`, `[alembic]`, `[bqstorage]`, `[all]`), a generic public-vs-private stability note (without naming `_core` paths), and canonical `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` links.
  * Establish single-source Sphinx guides (`docs/connection.rst` for `1.19.x`, `docs/types_and_sql.rst`, `docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`) and an explicitly maintained `docs/reference.rst` covering Tier 1 Core Public APIs and Tier 2 Geography.
  * Clean up `docs/index.rst`, `docs/conf.py` (`__version__`, `autoclass_content = "class"`, opt-in members, remove `sphinx.ext.viewcode`, fix `github_repo`, per-inventory 2s `intersphinx` probe), delete `docs/_templates/layout.html`, and repair docstrings in `__init__.py`, `geography.py`, `base.py`, and `_struct.py`.
  * Add `tests/unit/test_doctests.py` executing Tier A offline compilation doctests, Tier B `faux_conn`-backed execution doctests, and sdist-safe `README.rst` == `docs/README.rst` regular-file parity across SQLAlchemy `1.4.41` and `2.x` without modifying `noxfile.py`.
* **Phase 2 (Post-Lifecycle Stage `1a` Follow-Up):**
  * Update `docs/connection.rst` for flat `connect_args` and 1:1 scalar URL parameters, verify `sqlalchemy_bigquery.exceptions` in `docs/reference.rst`, and upgrade Tier A compilation doctests to zero-I/O `create_engine("bigquery://...")`.

---

## Non-Goals

* Relocating private modules into `sqlalchemy_bigquery._core/` or `_core/testing/`, mutating `__module__`, or removing `"tests"` / `pytz` from `extras["all"]` in `setup.py` — owned by [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md).
* Changing runtime behavior of optional extras (`[geography]`, `[alembic]`, `[bqstorage]`) or adding PEP 562 `__getattr__` `ImportError` wrappers.
* Adding `docfx`-specific prose duplication beyond keeping `nox -s docfx` exiting `0` (and single-sourcing `[geography]` install notes in `geography.py`'s module docstring).
* Extending `fauxdbi` into a full BigQuery SQL emulator for `SAFE_CAST`, `STRUCT<...>`, `GEOGRAPHY` `ST_*`, `PARTITION BY`, `CLUSTER BY`, or `FROM UNNEST(...)`.
* Changing `create_engine()` eagerness, URL parsing, `dbapi.connect()`, or OAuth scopes — owned by [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md) and [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).

---

## Critical User Journeys (CUJs)

### CUJ 1: Following the Quickstart and User Guides on SQLAlchemy 1.4 or 2.x

* **Given:** A Python developer installs `sqlalchemy-bigquery` on SQLAlchemy 1.4.41 or 2.x and reads PyPI (`README.rst`) or the Sphinx docs (`googleapis.dev`).
* **When:** They copy the quickstart, configure a connection via `docs/connection.rst`, define BigQuery tables/types via `docs/types_and_sql.rst`, or check `docs/reference.rst`.
* **Then:** Every snippet runs without SQLAlchemy version errors, every link resolves (including `geography.html` and `bigquerystorage.googleapis.com`), `Column(..., comment=...)` works as documented, and `docs/reference.rst` documents every Tier 1 core export cleanly.

### CUJ 2: Installing and Troubleshooting Optional Extras

* **Given:** A developer wants `[geography]`, `[alembic]`, `[bqstorage]`, or `[all]`.
* **When:** They consult the Optional Extras summary in `README.rst` or the dedicated Sphinx topic guides (`geography.rst`, `alembic.rst`, `bqstorage.rst`).
* **Then:** Shell-quoted install commands work in `bash` and `zsh`, GCP API/IAM prerequisites are explicit, and missing-extra behavior (`ModuleNotFoundError`/`ImportError`/`SAWarning` for geography, silent skip for alembic, `UserWarning` REST fallback for bqstorage) is clearly documented.

### CUJ 3: Automated Verification of Docs and Telemetry in CI

* **Given:** A contributor edits docstrings, `README.rst`, Sphinx guides, or `google_client_info()`.
* **When:** CI runs `nox -s unit`, `nox -s cover`, `nox -s lint_setup_py`, `nox -s docs`, and `nox -s docfx`.
* **Then:** `tests/unit/test_helpers.py` verifies `sqlalchemy-bigquery/<__version__>` telemetry; `tests/unit/test_doctests.py` executes Tier A and Tier B doctests (`attempted > 0`, `failed == 0`) and `README.rst` == `docs/README.rst` parity across SQLAlchemy `1.4.41` and `2.x`; `nox -s docs` (`-W`), `nox -s docfx`, `nox -s lint_setup_py`, and 100% branch coverage all pass.

---

## Technical Plan (Architecture)

### 1. User-Agent Telemetry (Phase 1a)

In [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) (`google_client_info()`):

* Keep `USER_AGENT_TEMPLATE = "sqlalchemy/{}"` unchanged for 1-slot compatibility.
* Import `__version__` from `.version`.
* When `user_agent is None`, set:
  ```python
  user_agent = f"{USER_AGENT_TEMPLATE.format(sqlalchemy.__version__)} sqlalchemy-bigquery/{__version__}"
  ```
* Leave explicit `user_agent="..."` arguments unmodified to preserve existing callers and tests.

### 2. Documentation Information Architecture (Phase 1b)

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

Keeping `.rst` pages flat in `docs/` preserves existing URLs (`alembic.html`, `reference.html`), resolves the 404 `geography.html` link, and avoids nested-path issues under `nox -s docfx`. All external HTTPS links standardize on `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` (matching [`.repo-metadata.json`](../../.repo-metadata.json)).

1. **`README.rst` and `docs/README.rst` (Concise PyPI Landing Page):** Trimmed from the current 382-line manual to avoid three-way drift with `docs/connection.rst` and `docs/types_and_sql.rst`. Covers installation, a SQLAlchemy 1.4/2.x quickstart (in `.. code-block:: pycon` for `test_doctests.py`), `Column(..., comment=...)`, a shell-quoted Optional Extras summary table (`[geography]`, `[alembic]`, `[bqstorage]`, `[all]`), a brief generic public-vs-private note, and absolute HTTPS links into the Sphinx guides and API reference. Kept as byte-identical `100644` regular files in pure `docutils` reST (or first verified whether `docs/README.rst` can use `.. include:: ../README.rst` under `nox -s docs docfx`; if `docfx` rejects parent-relative includes, keep duplicate `100644` copies verified by `tests/unit/test_doctests.py`).
2. **`docs/index.rst` (Sphinx Landing Page):** Adds an H1 heading (`SQLAlchemy Dialect for BigQuery`), a short orientation paragraph, and four caption-grouped `toctree` blocks (`User Guide` with `Quickstart <README>`, `connection`, `types_and_sql`; `Optional Extras` with `geography`, `alembic`, `bqstorage`; `API Reference` with `reference`; `Release Notes` with `CHANGELOG.md`).
3. **`docs/connection.rst` (Single Canonical Connection Guide):**
   * *Phase 1b (`1.19.x` baseline):* Documents `bigquery://[project]/[dataset]` and three-slash `bigquery:///?...` URL syntax; all 6 non-`QueryJobConfig` URL query parameters (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) plus URL `QueryJobConfig` parameters; all `1.19.x` `create_engine()` dialect kwargs (`arraysize`, `list_tables_page_size`, `location`, `billing_project_id`, `client_options`, `credentials_path`, `credentials_info`, `credentials_base64`); `connect_args` (`client` paired with `?user_supplied_client=true`, `bqstorage_client`, `prefer_bqstorage_client`); precedence rules; `_CredentialsHidingURL` masking of `credentials_base64`; `execution_options(job_config=...)` (`do_execute()` only); credential-safety warnings; and threading / `os.fork()`.
   * *Phase 2 (post-Lifecycle Stage `1a`):* Updated directly for flat `connect_args`, 1:1 scalar URL keys (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, `?client_options_<field>=`, `?default_query_job_config_<field>=`), bare `"bigquery://"` + `connect_args={"client": ...}` with live-client reflection, cross-project billing examples, credential sharing across pooled connections (`connect_args={"credentials": shared_creds}`), `client_options_api_key` masking, SQLAlchemy `make_url(keep_blank_values=False)` blank-value stripping, and `1.x` deprecation notices.
4. **`docs/types_and_sql.rst` (Single Canonical Tables, Types, SQL, & Limitations Guide):**
   * Documents `Table(..., bigquery_*)` options—including `bigquery_time_partitioning` (`DATE` accepts `MONTH`/`YEAR` only via `DATE_TRUNC` and raises `ValueError` for `TimePartitioning`'s default `DAY`; `TIMESTAMP`/`DATETIME` accept `HOUR`/`DAY`/`MONTH`/`YEAR`; `field=None` compiles to `_PARTITIONDATE`)—and `Column(..., comment=...)`.
   * Provides a hand-authored **BigQuery ↔ SQLAlchemy Type Mapping** table covering all 17 exported BigQuery type names (15 upstream `sqlalchemy.types.*` aliases plus `STRUCT` and `RECORD`), explicitly documenting the `BIGNUMERIC` rule (`precision > 38` or `scale > 9`), `sqlalchemy.JSON` DDL/query support and `NullType` reflection caveat, and `GEOGRAPHY` (linking to `geography.rst`).
   * Documents `STRUCT`/`RECORD` constructors, subfield access, and `[A-Za-z0-9_]+` bind-parameter field restriction; `safe_cast` and `sqlalchemy.try_cast` (`SQLAlchemy 2.0.14+`); `func.unnest` and its dialect-load import precondition; and a **Dialect Limitations** table (dropped constraints, no indexes, no multi-statement transactions or `SAVEPOINT`, no autoincrement, no `create_async_engine()`).
5. **Optional Extra Guides (`docs/geography.rst`, `docs/alembic.rst`, `docs/bqstorage.rst`):**
   * `docs/geography.rst`: `[geography]` install, canonical `sqlalchemy_bigquery.geography` imports (`GEOGRAPHY`, `WKB`, `WKT`), `ST_*` functions, fixed SRID 4326, GCP API note (none beyond BigQuery), and missing-extra behavior (`ModuleNotFoundError` on submodule import, `ImportError` on root import, `SAWarning` → `NullType` on reflection).
   * `docs/alembic.rst`: `[alembic]` install, minimal `alembic.ini` and `env.py`, automatic registration on load, `alter_column(..., new_column_name=...)`, GCP API note (none beyond BigQuery), missing-extra behavior (silent skip), typo/formatting fixes, and link to DDL limitations.
   * `docs/bqstorage.rst`: `[bqstorage]` install, BigQuery Storage Read API (`bigquerystorage.googleapis.com`) and `bigquery.readsessions.create` IAM permission, `prefer_bqstorage_client=True` default, per-connection `UserWarning` REST fallback, custom `bqstorage_client`, and multi-page destination-table streaming vs. single-page REST cache and custom endpoint fallback.
6. **`docs/reference.rst` and `docs/conf.py`:**
   * Fix `docs/conf.py` root `autodoc` defaults: set `autoclass_content = "class"` (preventing `SafeCast` from pulling `sqlalchemy.sql.elements.Cast.__init__`'s internal Sphinx roles under `-W`), remove `"members": True` from `autodoc_default_options` (preventing duplicate-object `-W` failures on `sqlalchemy_bigquery.geography` and eliminating `GEOGRAPHY`'s `:exclude-members:` list), and remove `"sphinx.ext.viewcode"` from `extensions` (so internal module layouts never leak via `[source]` links or `_modules/` HTML pages).
   * `docs/reference.rst` states a generic public-API boundary note (without naming literal `_core` paths), documents Core Public API (`.. automodule:: sqlalchemy_bigquery`, `__version__`, `BigQueryDialect()`, `safe_cast`, `SafeCast`, `STRUCT`, type-table link, legacy `dialect` footnote), and documents Optional Geography (`.. automodule:: sqlalchemy_bigquery.geography`, `GEOGRAPHY`, `WKB`, `WKT`), with the `[geography]` install requirement single-sourced inside `sqlalchemy_bigquery/geography.py`'s module docstring so it survives `docfx` narrative-prose drops.
   * Delete `docs/_templates/layout.html` outright and remove `templates_path` in `docs/conf.py`.

### 3. Split Doctest and Parity Verification Architecture (Phase 1b)

```text
nox -s unit (Python 3.11 [SA 1.4.41] .. Python 3.15 [SA 2.x])
  └── pytest tests/unit/test_doctests.py (standard stdlib doctest, optionflags=NORMALIZE_WHITESPACE)
        ├── Tier A: Offline SQL/DDL Compilation Doctests (zero mocks)
        │     - Targets: safe_cast & STRUCT docstrings (DocTestFinder.find(obj, module=False)),
        │       sqlalchemy_bigquery.geography (testmod, importorskip("geoalchemy2")),
        │       docs/types_and_sql.rst (testfile, skipped cleanly if docs/ absent in sdist)
        │     - Mechanism: stmt.compile(dialect=BigQueryDialect(paramstyle="pyformat"))
        │       [Phase 2: create_engine("bigquery://...") once Lifecycle Stage 1a removes eager I/O]
        │
        ├── Tier B: Execution Doctests (reuses conftest.py's faux_conn fixture)
        │     - Targets: sqlalchemy_bigquery.__doc__ (DocTestParser.get_doctest),
        │       README.rst pycon quickstart (testfile, module_relative=False)
        │     - Mechanism: seeds demo table via faux_conn.ex(...); zero duplicate mock patches
        │
        └── README Parity Check (skipped cleanly if docs/ absent in sdist)
              - Asserts README.rst and docs/README.rst are regular files (not symlinks) and byte-identical

nox -s docs (-W)      ──► Zero Sphinx warnings, valid cross-refs, no _modules/
nox -s docfx          ──► docfx YAML build exits 0 (no .. doctest:: directives)
nox -s lint_setup_py  ──► README.rst passes docutils & Pygments checks for PyPI
nox -s cover          ──► 100% branch coverage across sqlalchemy_bigquery/ (SA 1.4.41 + 2.x combined)
```

* **Standard `>>>` format only:** Never use Sphinx-only `.. doctest::` or `.. testsetup::` directives, which fail `nox -s docfx` and `nox -s lint_setup_py`. Use `.. code-block:: pycon` (or plain indented `>>>`) for executed `.rst` doctests, and keep non-executed snippets in `.. code-block:: python`.
* **SQLAlchemy `1.4.41` + `2.x` intersection:** Executed doctests must pass on both SQLAlchemy `1.4.41` (`unit-3.11`) and `2.x` (`unit-3.12`–`3.15`): use `with engine.connect() as conn:`, `Table(..., MetaData(), autoload_with=engine)`, `select(col)`, and `sqlalchemy.text(...)`. Keep `SQLAlchemy 2.0.14+`-only `sqlalchemy.try_cast` in `.. code-block:: python`, pin `func.unnest` doctests to a single-table query (multi-table join `FROM` order varies between `1.4` and `2.x`), and keep `GEOGRAPHY` doctests inside `sqlalchemy_bigquery.geography` under `pytest.importorskip("geoalchemy2")`.
* **`fauxdbi` SQLite rules for Tier B:** Tier B execution doctests in `README.rst` and `sqlalchemy_bigquery.__doc__` use a default-dataset URL (`bigquery://my-project/my_dataset`) and an unqualified table name (`Table("my_table", ...)`). BigQuery-specific SQL stays in Tier A compilation doctests.

---

## Alternatives Considered

### Alternative 1: Keep Docs & Doctests Coupled to `_core/` Relocation (`public-api-extras-and-private-internals.md`)

* **Pros:** One fewer design document.
* **Cons:** Blocks urgent fixes for broken production documentation (crashing quickstart, ignored `Column(..., doc=...)`, 404 `geography.html`, missing extras docs) behind breaking private-import and `extras["all"]` decisions.
* **Reason for Rejection:** Docs, Sphinx config, and doctests use only public imports and have zero dependency on `_core/` relocation; shipping them independently fixes production docs immediately.

### Alternative 2: Defer All Documentation Fixes Until Lifecycle Stage `1a` (Zero-I/O Lazy `create_engine()`)

* **Pros:** Writes `docs/connection.rst` and compilation doctests once instead of updating them after Stage `1a`.
* **Cons:** Leaves broken production docs live until `google-cloud-bigquery 3.48.0` and Lifecycle Stage `1a` ship.
* **Reason for Rejection:** Shipping Phase 1b now (with `BigQueryDialect(paramstyle="pyformat")` compilation doctests and a `1.19.x` `docs/connection.rst`) repairs production docs immediately, with a small Phase 2 follow-up after Lifecycle Stage `1a`.

### Alternative 3: Auto-Document All of `sqlalchemy_bigquery.__all__` via `.. automodule:: sqlalchemy_bigquery :members:`

* **Pros:** Minimal manual upkeep in `docs/reference.rst`.
* **Cons:** Fails `sphinx-build -W` by pulling upstream SQLAlchemy docstrings containing unregistered Sphinx roles for the 15 `sqlalchemy.types.*` aliases and colliding with `sqlalchemy_bigquery.geography` on conditional exports; exposes ~20 internal SQLAlchemy hooks on `BigQueryDialect`; and obscures the `BIGNUMERIC` precision/scale compilation rule.
* **Reason for Rejection:** Disabling global `members: True` in `docs/conf.py` and listing public symbols explicitly in `docs/reference.rst` keeps `nox -s docs` (`-W`) warning-free.

### Alternative 4: Run Doctests via `sphinx-build -b doctest` or Add a Separate `scripts/check_readme_parity.py` Lint Script

* **Pros:** Uses Sphinx's doctest builder or isolates parity checking into `nox -s lint`.
* **Cons:** `nox -s docfx` strips `sphinx.ext.doctest` (breaking `.. doctest::`), `nox -s docs` does not install `pytest`/`mock`, and adding `scripts/check_readme_parity.py` edits `noxfile.py` while duplicating unit-test parity enforcement.
* **Reason for Rejection:** Running standard Python `doctest` and sdist-safe `README.rst` parity inside `tests/unit/test_doctests.py` executes automatically in `nox -s unit`, `prerelease_deps`, and `core_deps_from_source` with zero `noxfile.py` changes.

### Alternative 5: Optimize Documentation Structure Around `gcp-sphinx-docfx-yaml` (`docfx`) Quirks

* **Pros:** Preserves narrative prose formatting in current `docfx` YAML output.
* **Cons:** Adds `docfx`-specific files and duplicated text for a toolchain the project plans to retire.
* **Reason for Rejection:** Targeting standard Sphinx (`nox -s docs -W`) and PyPI (`nox -s lint_setup_py`), single-sourcing critical notices (such as `[geography]` install instructions) in Python docstrings, and keeping `nox -s docfx` exiting `0` avoids maintenance debt.

---

## Non-Functional Requirements

* **Backward Compatibility & Rollback:** Zero breaking changes, zero dependency changes, and zero runtime behavioral changes other than appending `sqlalchemy-bigquery/<__version__>` to the default BigQuery client user-agent string. Rollback is a standard `git revert`.
* **Quality, Coverage, and Build Gates:** Maintain 100% branch coverage (`nox -s cover`), zero Sphinx warnings (`nox -s docs` with `-W`), zero `docfx` build errors (`nox -s docfx`), `docutils` PyPI reST validity (`nox -s lint_setup_py`), byte-identical `100644` regular files for `README.rst` and `docs/README.rst`, and `tests/unit/test_doctests.py` asserting `attempted > 0 and failed == 0` across SQLAlchemy `1.4.41` and `2.x`.
* **Security & Privacy:** Preserve credential-safety warnings in `README.rst` and `docs/connection.rst` (preferring ADC over `credentials_base64` or API keys, never printing real secrets in examples).

---

## Risks & Limits

| Risk or Limit | Impact | Mitigation |
| :--- | :--- | :--- |
| **PyPI sdist unit test execution (`MANIFEST.in` omits `docs/`)** | Running `pytest tests/unit` from an unpacked sdist tarball lacks `docs/*.rst` and `docs/README.rst`. | Resolve paths via `Path(__file__).resolve().parents[2]` and call `pytest.skip` on `docs/`-backed tests in `test_doctests.py` when `docs/` is absent, leaving synthtool-managed `MANIFEST.in` untouched. |
| **Sphinx `intersphinx` network timeouts & `autodoc` `-W` failures** | Offline CI builds or unreachable external inventories or inherited SQLAlchemy `__init__` roles fail `sphinx-build -W`. | Probe each `intersphinx_mapping` inventory independently with a 2-second timeout; set `autoclass_content = "class"`, drop global `members: True`, and remove `sphinx.ext.viewcode` in `docs/conf.py`. |
| **Interim `docfx` prose stripping on live docs** | Until `gcp-sphinx-docfx-yaml` is retired, narrative prose in `docs/reference.rst` and `__init__.py`'s docstring may not render identically on `cloud.google.com`. | Single-source critical opt-in notices (`pip install "sqlalchemy-bigquery[geography]"`) inside preserved docstrings (`sqlalchemy_bigquery/geography.py`) and verify `nox -s docfx` exits `0`. |
| **SQLAlchemy `1.4.41` / `2.x` / prerelease doctest drift** | `sqlalchemy.try_cast` is absent below `2.0.14`, multi-table `func.unnest` SQL differs across `1.4`/`2.x`, and `BigQueryCompiler` emits trailing whitespace before `\nFROM`. | Use `optionflags=doctest.NORMALIZE_WHITESPACE`, `BigQueryDialect(paramstyle="pyformat")`, single-table `func.unnest` doctests, non-doctest `.. code-block:: python` for `try_cast`, and validate under `unit-3.11`, `unit-3.15`, and `prerelease_deps`. |
| **Path shift if Public API `_core/` relocation merges first** | `_helpers.py`, `base.py`, and `_struct.py` move under `sqlalchemy_bigquery/_core/`. | Mechanical path shift for docstring/telemetry edits only; `test_doctests.py` imports only public `sqlalchemy_bigquery.*` symbols and needs zero changes. |

---

## Additional Resources

* Companion designs: [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md), [`engine-and-connection-lifecycle.md`](./engine-and-connection-lifecycle.md), [`configurable-oauth-scopes.md`](./configurable-oauth-scopes.md).
* End-user docs & Sphinx config: [`README.rst`](../../README.rst), [`docs/README.rst`](../README.rst), [`docs/index.rst`](../index.rst), [`docs/reference.rst`](../reference.rst), [`docs/alembic.rst`](../alembic.rst), [`docs/conf.py`](../conf.py), [`docs/_templates/layout.html`](../_templates/layout.html), [`.repo-metadata.json`](../../.repo-metadata.json).
* Telemetry & test harnesses: [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py), [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py), [`tests/unit/conftest.py`](../../tests/unit/conftest.py), [`tests/unit/fauxdbi.py`](../../tests/unit/fauxdbi.py).

---

## Future Improvements

* **Retire `docs/README.rst` duplication after `docfx` migration:** Once the repository migrates off `gcp-sphinx-docfx-yaml`, replace duplicated `docs/README.rst` with a Sphinx `.. include:: ../README.rst` or dedicated Sphinx landing page.
* **Enable `[alembic]` in system-test CI (`noxfile.py`):** Add `"alembic"` to `SYSTEM_TEST_EXTRAS_BY_PYTHON` so `tests/system/test_alembic.py` runs in `nox -s system` rather than skipping.

---

## Detailed Implementation Plan

### Target Files to Create/Modify

*(If [`public-api-extras-and-private-internals.md`](./public-api-extras-and-private-internals.md) merges before Phase 1a/1b, apply edits to `_helpers.py`, `base.py`, and `_struct.py` under `sqlalchemy_bigquery/_core/{helpers,base,struct}.py`.)*

#### Phase 1a (PR 1 — `1.19.x`) — User-Agent Telemetry

##### 1. [`sqlalchemy_bigquery/_helpers.py`](../../sqlalchemy_bigquery/_helpers.py) & [`tests/unit/test_helpers.py`](../../tests/unit/test_helpers.py) (Modify)

* **Type / Scope:** Client user-agent telemetry and unit tests.
* **Proposed Changes:**
  * In `google_client_info()`, when `user_agent is None`, format `f"{USER_AGENT_TEMPLATE.format(sqlalchemy.__version__)} sqlalchemy-bigquery/{__version__}"` (single space separator); leave explicit `user_agent="..."` arguments unmodified.
  * Add unit tests in `test_helpers.py` verifying both default version tokens and explicit `user_agent` pass-through.

#### Phase 1b (PR 2 — `1.19.x`) — Documentation Modernization, Sphinx Config, Public Docstrings, & Standard Doctests

##### 2. Public Docstring Updates: [`sqlalchemy_bigquery/__init__.py`](../../sqlalchemy_bigquery/__init__.py), [`sqlalchemy_bigquery/geography.py`](../../sqlalchemy_bigquery/geography.py), [`sqlalchemy_bigquery/base.py`](../../sqlalchemy_bigquery/base.py), & [`sqlalchemy_bigquery/_struct.py`](../../sqlalchemy_bigquery/_struct.py) (Modify)

* **Type / Scope:** Public Python docstrings rendered by `docs/reference.rst` and executed by `test_doctests.py`.
* **Proposed Changes:**
  * `__init__.py`: expand module docstring to explain the public API contract (directing users to `sqlalchemy.create_engine("bigquery://...")` and Alembic) with a `>>>` Tier B execution doctest (`bigquery://my-project/my_dataset` and unqualified `my_table`).
  * `geography.py`: add module docstring stating `pip install "sqlalchemy-bigquery[geography]"` and listing `GEOGRAPHY`, `WKB`, `WKT`; fix `GEOGRAPHY.__doc__` (`column(GEOGRAPHY)` → `Column(GEOGRAPHY)`, fixed SRID 4326, keep `https://googleapis.dev/python/sqlalchemy-bigquery/latest/geography.html`, replace incomplete `class Lake(Base):` snippet with a `>>>` Tier A offline compilation doctest using `CreateTable` + `BigQueryDialect(paramstyle="pyformat")`); convert bare `<https://...>` URLs in `WKB.__doc__` and `WKT.__doc__` to named reST links and standardize `"GeoAlchemy2"` casing.
  * `base.py`: update `BigQueryDialect.__doc__` to replace the excluded `docs/designs/engine-and-connection-lifecycle.md` link with `sqlalchemy.create_engine("bigquery://...")` and `https://googleapis.dev/python/sqlalchemy-bigquery/latest/connection.html`; extend `safe_cast.__doc__` with a `>>>` Tier A offline compilation doctest using `BigQueryDialect(paramstyle="pyformat")`; add `unnest.__doc__` documenting `sqlalchemy.func.unnest` and its dialect-load import precondition.
  * `_struct.py`: rewrite `STRUCT.__doc__` removing the 404 `struct.html` link, documenting keyword and positional tuple constructors, subfield access, and `[A-Za-z0-9_]+` bind-parameter field restriction, plus a `>>>` Tier A offline compilation doctest using `BigQueryDialect(paramstyle="pyformat")`.

##### 3. [`README.rst`](../../README.rst) & [`docs/README.rst`](../README.rst) (Modify — byte-identical `100644` regular files)

* **Type / Scope:** Concise PyPI landing page and `docfx` mirrored README (pure `docutils` reST with canonical `https://googleapis.dev/python/sqlalchemy-bigquery/latest/` links and zero Sphinx-only roles or `.. doctest::` directives).
* **Proposed Changes:**
  * Trim duplicated connection and DDL sections so `docs/connection.rst` and `docs/types_and_sql.rst` are the single canonical references.
  * Replace the broken quickstart with a single `.. code-block:: pycon` doctest block compatible with SQLAlchemy `1.4.41` and `2.x`:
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
    Keep all other examples in `.. code-block:: python` (never placing `>>>` inside `.. code-block:: python`).
  * Fix stale URLs (`docs.sqlalchemy.org/en/20/dialects/`, `bigquerystorage.googleapis.com` for Storage API enablement vs. `bigquery.googleapis.com` for BigQuery API, current `cloud.google.com` / `googleapis.dev` links), `SQLAlchemy` capitalization, tab indentation, and `Column(..., doc=...)` → `Column(..., comment=...)`.
  * Add a shell-quoted **Optional Extras** install summary (`"sqlalchemy-bigquery[geography]"`, `"sqlalchemy-bigquery[alembic]"`, `"sqlalchemy-bigquery[bqstorage]"`, `"sqlalchemy-bigquery[all]"`), a generic **Public API vs. Internal Modules** note (without naming literal `_core` paths), and canonical links to `{connection,types_and_sql,geography,alembic,bqstorage,reference}.html`.

##### 4. [`docs/index.rst`](../index.rst) (Modify)

* **Type / Scope:** Sphinx root landing page.
* **Proposed Changes:** Add an H1 heading (`SQLAlchemy Dialect for BigQuery`), an orientation paragraph, and four caption-grouped `toctree` blocks (`User Guide`: `Quickstart <README>`, `connection`, `types_and_sql`; `Optional Extras`: `geography`, `alembic`, `bqstorage`; `API Reference`: `reference`; `Release Notes`: `CHANGELOG.md`).

##### 5. [`docs/connection.rst`](../connection.rst) (Create)

* **Type / Scope:** Single canonical Tier 1 connection guide (`1.19.x` baseline in Phase 1b).
* **Proposed Changes:** Document `bigquery://[project]/[dataset]` and `bigquery:///?...` URL syntax; all 6 non-`QueryJobConfig` URL query keys (`location`, `credentials_path`, `credentials_base64`, `arraysize`, `list_tables_page_size`, `user_supplied_client`) plus URL `QueryJobConfig` keys; all `1.19.x` `create_engine()` dialect kwargs; `connect_args` (`client` paired with `?user_supplied_client=true`, `bqstorage_client`, `prefer_bqstorage_client`); `1.19.x` precedence rules and `_CredentialsHidingURL` masking of `credentials_base64`; `execution_options(job_config=...)` (`do_execute()` only); credential-safety guidance; and threading / `os.fork()`.

##### 6. [`docs/types_and_sql.rst`](../types_and_sql.rst) (Create)

* **Type / Scope:** Single canonical Tier 1 tables, BigQuery types, SQL constructs, and dialect limitations guide.
* **Proposed Changes:**
  * Document all `Table(..., bigquery_*)` options (including `bigquery_time_partitioning` `DATE` `MONTH`/`YEAR`-only granularity rules) and `Column(..., comment=...)`.
  * Add a hand-authored **BigQuery ↔ SQLAlchemy Type Mapping** table covering all 17 exported BigQuery type names (15 upstream `sqlalchemy.types.*` aliases plus `STRUCT` and `RECORD`), `BIGNUMERIC` (`precision > 38` or `scale > 9`), `sqlalchemy.JSON` DDL/query support and `NullType` reflection caveat, and `GEOGRAPHY` (linking to `geography.rst`).
  * Document `STRUCT`/`RECORD`, `safe_cast` and `sqlalchemy.try_cast` (`2.0.14+`, in `.. code-block:: python`), `func.unnest` (single-table `.. code-block:: pycon` doctest with `BigQueryDialect(paramstyle="pyformat")`), and a **Dialect Limitations** table.

##### 7. [`docs/geography.rst`](../geography.rst) (Create), [`docs/alembic.rst`](../alembic.rst) (Modify), & [`docs/bqstorage.rst`](../bqstorage.rst) (Create)

* **Type / Scope:** Tier 2 Optional Extra user guides.
* **Proposed Changes:**
  * `docs/geography.rst` (fixes 404 `geography.html`): `[geography]` install, canonical `from sqlalchemy_bigquery.geography import GEOGRAPHY, WKB, WKT`, `ST_*` functions, SRID 4326, GCP API note, link to `reference.rst`, and missing-extra behavior.
  * `docs/alembic.rst`: standardize headings, add `[alembic]` install, minimal `alembic.ini`/`env.py`, automatic registration, `alter_column(..., new_column_name=...)`, GCP API note, missing-extra behavior, fix typos (`shemas`, `constrains`, `` `execute` ``), and link to DDL limitations.
  * `docs/bqstorage.rst`: `[bqstorage]` install, `bigquerystorage.googleapis.com` API + `bigquery.readsessions.create` IAM permission, `prefer_bqstorage_client=True` default, `UserWarning` REST fallback, custom `bqstorage_client`, and multi-page streaming rules.

##### 8. [`docs/reference.rst`](../reference.rst) (Modify)

* **Type / Scope:** Manually maintained Tier 1 and Tier 2 Python API reference.
* **Proposed Changes:**
  * Standardize headings and add a generic public-API stability note (without naming literal `_core` paths).
  * Document Core Public API (`.. automodule:: sqlalchemy_bigquery`, `__version__`, `BigQueryDialect()`, `safe_cast`, `SafeCast`, `STRUCT`, `RECORD` alias note, `:doc:` link to the type-mapping table in `types_and_sql.rst`, legacy `dialect` footnote) and Optional Geography (`.. automodule:: sqlalchemy_bigquery.geography`, `GEOGRAPHY`, `WKB` with `:members: wkt`, `WKT` with `:members: wkb`).

##### 9. [`docs/conf.py`](../conf.py) (Modify) & [`docs/_templates/layout.html`](../_templates/layout.html) (Delete)

* **Type / Scope:** Sphinx build configuration and obsolete template removal.
* **Proposed Changes:**
  * Delete `docs/_templates/layout.html` and remove `templates_path = ["_templates"]` in `docs/conf.py`.
  * Import `__version__` from `sqlalchemy_bigquery.version` for `release` and `version`.
  * Set `autoclass_content = "class"`, remove `"members": True` from `autodoc_default_options`, and remove `"sphinx.ext.viewcode"` from `extensions`.
  * Update `html_theme_options["github_repo"]` from `"python-bigquery-sqlalchemy"` to `"google-cloud-python"`.
  * Replace the single `try`/`except` block around `intersphinx_mapping["python"]` with an independent per-inventory `timeout=2` probe loop over `python`, `sqlalchemy`, and `google-cloud-bigquery`.
  * Audit `suppress_warnings = ["ref.python"]` under `nox -s docs` (`-W`).

##### 10. [`tests/unit/test_doctests.py`](../../tests/unit/test_doctests.py) (Create)

* **Type / Scope:** Unit-test runner executing standard Python `doctest` and sdist-safe `README.rst` parity across Python 3.11–3.15 (`nox -s unit`, `prerelease_deps`, `core_deps_from_source`) without editing `noxfile.py`.
* **Proposed Changes:**
  * Resolve repo paths via `REPO_ROOT = Path(__file__).resolve().parents[2]` and pass `optionflags=doctest.NORMALIZE_WHITESPACE`.
  * **Tier A (Offline SQL/DDL compilation doctests — zero mocks):**
    * `DocTestFinder().find(obj, module=False)` + `DocTestRunner` on `[sqlalchemy_bigquery.safe_cast, sqlalchemy_bigquery.STRUCT]`.
    * `doctest.testmod(sqlalchemy_bigquery.geography)` guarded by `pytest.importorskip("geoalchemy2")`.
    * `doctest.testfile(str(REPO_ROOT / "docs" / "types_and_sql.rst"), module_relative=False)` (skipped via `pytest.skip` if `docs/` is absent in an sdist).
  * **Tier B (Execution doctests — reusing `conftest.py`'s `faux_conn` fixture):**
    * Seed demo table via `faux_conn.ex("CREATE TABLE my_table (id INTEGER)")` and `faux_conn.ex("INSERT INTO my_table VALUES (1), (2), (3)")`.
    * Execute `sqlalchemy_bigquery.__doc__` via `DocTestParser().get_doctest(...)` + `DocTestRunner`.
    * Execute `doctest.testfile(str(REPO_ROOT / "README.rst"), module_relative=False)`.
  * **README Parity Test:** Resolve `REPO_ROOT / "README.rst"` and `REPO_ROOT / "docs" / "README.rst"`; skip if `docs/README.rst` does not exist (PyPI sdist), otherwise assert both are regular files (not symlinks) and byte-identical.
  * Assert `result.attempted > 0 and result.failed == 0` on every doctest runner.

#### Phase 2 (Follow-Up PR — Post-Lifecycle Stage `1a`)

##### 11. [`docs/connection.rst`](../connection.rst), [`docs/reference.rst`](../reference.rst), & Tier A Compilation Doctests (Modify)

* **Type / Scope:** Post-Lifecycle Stage `1a` documentation and doctest upgrade (can land inside Lifecycle Stage `1a` or immediately after).
* **Proposed Changes:**
  * Update `docs/connection.rst` for flat `connect_args` (including lazy service-account `credentials_path` and `credentials_info`), 1:1 scalar URL keys (`?billing_project_id=`, `?default_job_creation_mode=`, `?prefer_bqstorage_client=`, `?client_options_<field>=`, `?default_query_job_config_<field>=`), bare `"bigquery://"` + `connect_args={"client": ...}` with live-client reflection, cross-project billing migration examples, `NullPool` credential sharing (`connect_args={"credentials": shared_creds}`), `client_options_api_key` masking, `make_url(keep_blank_values=False)` blank-value stripping, and `1.x` deprecation notices.
  * Verify `sqlalchemy_bigquery.exceptions` renders under Tier 1 in `docs/reference.rst` with `warnings.filterwarnings(..., category=...)` filtering and `2.x` inert retention / `3.0.0` removal guidance.
  * Upgrade Tier A compilation doctests in `base.py`, `_struct.py`, `geography.py`, and `docs/types_and_sql.rst` from `BigQueryDialect(paramstyle="pyformat")` to zero-I/O `create_engine("bigquery://...")`.

### Explicitly Untouched Files

* [`noxfile.py`](../../noxfile.py) — doctests and README parity execute inside `tests/unit/` automatically across `unit`, `prerelease_deps`, and `core_deps_from_source`.
* [`setup.py`](../../setup.py), [`setup.cfg`](../../setup.cfg), [`.coveragerc`](../../.coveragerc), and [`MANIFEST.in`](../../MANIFEST.in) — no packaging or module-relocation changes.
* Sibling packages `packages/google-cloud-bigquery/` and `packages/google-api-core/` — untouched.

### Verification Plan

Run from `packages/sqlalchemy-bigquery/`:

* **Unit Tests, Doctests, Parity, & 100% Branch Coverage:**
  ```bash
  rm -f .coverage
  nox -s "unit-3.11(protobuf_implementation='upb')" "unit-3.15(protobuf_implementation='upb')"
  nox -s cover
  ```
* **Linting, PyPI reST, & `README.rst` Parity:**
  ```bash
  nox -s lint lint_setup_py
  diff -u README.rst docs/README.rst
  git ls-files -s README.rst docs/README.rst
  ```
* **Sphinx HTML (`-W`) & `docfx` Builds:**
  ```bash
  nox -s docs docfx
  find docs/_build/html -iname '*design*'
  ```
  Confirm `nox -s docs` passes under `-W`, `_modules/` does not exist (`viewcode` disabled), zero design docs appear in built HTML, `geography.html` resolves from `reference.html`, and `nox -s docfx` exits `0`.
* **Prerelease Dependencies:**
  ```bash
  nox -s "prerelease_deps(protobuf_implementation='upb')"
  ```
* **Phase 2 — Zero-I/O Compilation Doctests & Exceptions Reference:**
  ```bash
  env -u GOOGLE_APPLICATION_CREDENTIALS pytest tests/unit/test_doctests.py -k "not execution"
  nox -s docs
  grep -n "sqlalchemy_bigquery.exceptions" docs/_build/html/reference.html
  ```
