# Retail Analytics Pipeline

> End-to-end data engineering pipeline that takes synthetic e-commerce transactions through a DuckDB + dbt medallion warehouse and serves live KPIs via a Streamlit dashboard.

This README is currently a stub. A full overview (architecture, data model, run instructions, CI story) will land in a follow-up pull request.

## Status

Actively under construction. See the open pull requests for the incoming pieces:

- Synthetic data generator (Faker-based)
- Ingestion layer (CSV to DuckDB bronze with Pydantic contracts)
- dbt medallion models (bronze -> silver -> gold)
- Streamlit analytics dashboard
- Makefile orchestration
- pytest suite
- GitHub Actions CI
- Comprehensive README

## License

Released under the [MIT License](./LICENSE).
