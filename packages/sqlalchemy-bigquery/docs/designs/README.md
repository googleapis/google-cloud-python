# Design Documents

These Markdown documents are hosted on GitHub for contributors. They are
excluded from Sphinx/`googleapis.dev` builds and PyPI distributions.

> **Start here:** For the unifying motivation, cross-package dependency graph,
> release gates, and milestone sequencing for the configurable OAuth scopes,
> SQLAlchemy conformance, and `2.0.0` initiative, read the
> [2.0.0 Roadmap](./2.0-roadmap.md).

## Component Design Documents

| Document | Target Package | Summary |
| :--- | :--- | :--- |
| [Configurable OAuth Scopes](./configurable-oauth-scopes.md) | `sqlalchemy-bigquery` | Adds advance deprecation warnings and user guidance for configuring OAuth scopes ahead of narrowing the default scopes in `2.0.0`. |
| [Documentation Cleanup, Sphinx User Guides, and Standard Doctests](./documentation-and-doctests.md) | `sqlalchemy-bigquery` | Modernizes the PyPI quickstart, adds Sphinx user guides and an explicit API reference, aligns offline SQL compilation defaults, and adds automated example tests. |
| [Engine and Connection Lifecycle](./engine-and-connection-lifecycle.md) | `google-cloud-bigquery`, `sqlalchemy-bigquery` | Documents the `1.19.0` baseline connection lifecycle and specifies the migration to flat DB-API connection parameters, lazy engine creation, and standard SQLAlchemy pooling through `2.0.0`. |
| [Live-Client Reflection, Checkout Cleanup, and `.ini` Scalar Coercion](./live-client-reflection-and-config-coercion.md) | `sqlalchemy-bigquery` | Fixes unclosed direct-engine reflection checkouts, aligns metadata reflection with the active BigQuery client, and coerces integer dialect options loaded from configuration files. |
| [URL Parser Refactor](./parsed-url-refactor.md) | `sqlalchemy-bigquery` | Refactors internal URL parsing from a positional tuple into an immutable structured result that reads query parameters without mutation and avoids empty job configurations. |
| [Public API, Optional Extras, and Private Internals Separation](./public-api-extras-and-private-internals.md) | `sqlalchemy-bigquery` | Defines a three-tier visibility model separating public APIs, optional extras, and private internals, and removes test-only dependencies from the all-extras installation target. |
| [Upstream `google-cloud-bigquery` Teardown Isolation and Lazy Storage Client](./dbapi-teardown-and-lazy-bqstorage.md) | `google-cloud-bigquery` | Defers BigQuery Storage Read API client creation until needed by multi-page fetches and isolates resource teardown across DB-API connections and clients. |
| [User-Agent Telemetry for `sqlalchemy-bigquery`](./user-agent-telemetry.md) | `sqlalchemy-bigquery` | Adds package version attribution to the default BigQuery API user-agent header while preserving explicit caller overrides. |
