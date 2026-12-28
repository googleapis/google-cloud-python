# Design Documents

These Markdown documents are hosted on GitHub for contributors. They are
excluded from Sphinx/`googleapis.dev` builds and PyPI distributions.

## Foundational & Low-Controversy Designs

These independent designs carry zero breaking changes and zero upstream
dependency bumps, so each can review and merge ahead of the larger structural
and `2.0.0` roadmap documents below.

| Document | Status | Sequencing | Summary |
| :--- | :--- | :--- | :--- |
| [`ParsedURL` Refactor](./parsed-url-refactor.md) | Draft | `sqlalchemy-bigquery` `1.19.x` (independent; prerequisite for Lifecycle Stage `1a`) | Converts internal `parse_url()` from a positional 9-tuple to a keyword-only frozen 9-field `ParsedURL` dataclass (excluding `credentials_base64` from `repr()`), marks `parse_url.py` internal via module docstring, reads `url.query` without mutating it, collapses its three return paths into one, and constructs `QueryJobConfig` only when recognized job-config query keys are parsed (dropping obsolete empty `QueryJobConfig()` returns for dataset-only and unknown-key-only URLs). |
| [Live-Client Reflection, Checkout Cleanup, and `.ini` Scalar Coercion](./live-client-reflection-and-config-coercion.md) | Draft | `sqlalchemy-bigquery` `1.19.x` (independent; prerequisite for Lifecycle Stage `1a`) | Closes unclosed direct-`Engine` reflection checkouts (`_reflection_context`), resolves reflection targets (`catalog_project`, `default_dataset`) from live `connection.connection._client` matching BigQuery SQL (with direct `DatasetReference.from_string` schema listing and a `1.x` `self._user_supplied_client` URL override), and adds `BigQueryDialect.engine_config_types` coercion for `arraysize` and `list_tables_page_size`. |
| [Upstream `google-cloud-bigquery` Teardown Isolation and Lazy `BigQueryReadClient`](./dbapi-teardown-and-lazy-bqstorage.md) | Draft | `google-cloud-bigquery` (independent; prerequisite for Lifecycle Order `1`) | Extracts `RowIterator._is_bqstorage_eligible()` in `table.py` and defers `BigQueryReadClient` creation until `Cursor._try_fetch()`, coordinates and isolates `Connection.close()` across cursors, owned `client`, and `transport` (removing redundant `_grpc_channel.close()`), and delegates `bigquery.Client.close()` REST teardown to `super().close()` isolated from `_shared_bqstorage_client.transport.close()` with zero public signature expansion. |
| [User-Agent Telemetry for `sqlalchemy-bigquery`](./user-agent-telemetry.md) | Draft | `sqlalchemy-bigquery` `1.19.x` (independent) | Appends `sqlalchemy-bigquery/<__version__>` to `google_client_info()`'s default user-agent string (preserving explicit `user_agent` pass-through) using an unconditional absolute `sqlalchemy_bigquery.version` import and exact `test_google_client_info` assertions. |
| [Documentation Cleanup, Sphinx User Guides, and Standard Doctests](./documentation-and-doctests.md) | Draft | `sqlalchemy-bigquery` `1.19.x` (independent) | Sets `BigQueryDialect.default_paramstyle = "pyformat"`, trims `README.rst` with a copy-pasteable SQLAlchemy 1.4/2.x quickstart and replaces `docs/README.rst` with a `../README.rst` symlink, adds single-source Sphinx guides (`connection.rst`, `types_and_sql.rst`, `geography.rst`, `alembic.rst`, `bqstorage.rst`, `reference.rst`), prunes dead `docs/conf.py` extensions/intersphinx and deletes `layout.html`, and adds unit-tested Python docstring doctests and a symlink guard test. |

## Structural & Breaking Roadmap Designs

| Document | Status | Sequencing | Summary |
| :--- | :--- | :--- | :--- |
| [Public API, Optional Extras, and Private Internals Separation](./public-api-extras-and-private-internals.md) | Draft | `sqlalchemy-bigquery` `1.x` (order-independent with foundational designs) | Defines the three-tier visibility model (Core Public APIs, Optional Extras, Private Internals), relocates private modules under `sqlalchemy_bigquery._core` and `_core/testing/` without shims, documents public import paths in docstrings, removes `"tests"` (`pytz`) from `extras["all"]`, and adds `tests/unit/test_public_api.py`. |
| [Engine and Connection Lifecycle](./engine-and-connection-lifecycle.md) | Draft | Upstream `3.48.0` (after teardown isolation), Stage `1a` (`1.20.0`, after `ParsedURL` + reflection + `3.48.0`), Stage `1b` (`1.20.x`), Stage `2` (`2.0.0`) | Maps SQLAlchemy's engine and connection APIs into `sqlalchemy-bigquery` and BigQuery's DB-API layer, and defines the `1.x` → `2.0.0` roadmap for 46-parameter flat `dbapi.connect()` / `connect_args`, lazy zero-I/O `create_engine()`, `1.x` transition warnings, and conventional SQLAlchemy pooling. |
| [Configurable OAuth Scopes](./configurable-oauth-scopes.md) | Draft | Phase 0 (`1.19.x`, independent `google-api-core>=2.46.2`); Phase 1 (`1.21.0`, after `ParsedURL`, Docs Modernization, & Lifecycle Stage `1`); Phase 2 (`2.0.0`) | Upgrades `google-api-core` to `>=2.46.2` (adopting upstream `normalize_client_options()`), emits `DefaultScopesFutureWarning` ahead of `2.0.0` narrowing to `bigquery.Client.SCOPE`, and documents OAuth scope configuration and credential-type enforcement. |
