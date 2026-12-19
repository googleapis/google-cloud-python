# Design Documents

These Markdown documents are hosted on GitHub for contributors. They are
excluded from Sphinx/`googleapis.dev` builds and PyPI distributions.

| Document | Status | Summary |
| :--- | :--- | :--- |
| [Engine and Connection Lifecycle](./engine-and-connection-lifecycle.md) | Living Design Document | Maps SQLAlchemy's engine and connection APIs into `sqlalchemy-bigquery` and BigQuery's DB-API layer. |
| [Configurable OAuth Scopes](./configurable-oauth-scopes.md) | Draft | Adds opt-in OAuth scope overrides (`client_options.scopes` and `?scopes=...`) and a `FutureWarning` ahead of the `2.0.0` default narrowing. |
