# Design Documents

These Markdown documents are hosted on GitHub for contributors. They are
excluded from Sphinx/`googleapis.dev` builds and PyPI distributions.

| Document | Status | Sequencing | Summary |
| :--- | :--- | :--- | :--- |
| [`ParsedURL` Refactor](./parsed-url-refactor.md) | Draft | Prerequisite (`1.19.x`, order-independent with Public API Phase 1a) | Converts internal `parse_url()` from a positional 9-tuple to a frozen `ParsedURL` dataclass, marks `parse_url.py` non-public (`__all__ = []`), pops recognized `QueryJobConfig` keys, tracks `user_supplied_client_present` and `unknown_query_keys`, and rejects repeated `user_supplied_client` tuples with zero `1.x` behavior or dependency changes. |
| [Public API, Optional Extras, and Private Internals Separation](./public-api-extras-and-private-internals.md) | Draft | Phase 1 in `1.x` (order-independent with `ParsedURL`); Phase 2 after Lifecycle Stage `1c` | Defines the three-tier visibility model (Core Public APIs, Optional Extras, Private Internals), relocates private modules under `sqlalchemy_bigquery._core`, rebuilds Sphinx/`README.rst` docs, and adds split unit-tested doctests. |
| [Engine and Connection Lifecycle](./engine-and-connection-lifecycle.md) | Draft | Stages `1a`–`1b` (`1.19.x`), Stage `1c` (`1.20.0`, after `ParsedURL` + `google-cloud-bigquery 3.48.0`), Stage `1d` (`1.20.x`), Stage `2` (`2.0.0`) | Maps SQLAlchemy's engine and connection APIs into `sqlalchemy-bigquery` and BigQuery's DB-API layer, and defines the phased `1.x` → `2.0.0` roadmap for flat `connect_args` / expanded `dbapi.connect()`, lazy `create_engine()`, live-client reflection, and conventional SQLAlchemy pooling. |
| [Configurable OAuth Scopes](./configurable-oauth-scopes.md) | Draft | Phase 1 (`1.21.0`, after `ParsedURL` + Lifecycle Stage `1`); Phase 2 (`2.0.0`) | Adds opt-in OAuth scope overrides and a `FutureWarning` ahead of the `2.0.0` default narrowing. |
