.DEFAULT_GOAL := help

PYTHON ?= python
DATA_DIR ?= data
RAW_DIR ?= $(DATA_DIR)/raw
DUCKDB_PATH ?= $(DATA_DIR)/warehouse.duckdb
CUSTOMERS ?= 1000
PRODUCTS ?= 300
ORDERS ?= 20000
SEED ?= 42

export DBT_DUCKDB_PATH := $(DUCKDB_PATH)

.PHONY: help install generate ingest dbt-deps dbt-build dbt-test pipeline dashboard lint format test clean

help: ## Show this help
	@awk 'BEGIN { FS = ":.*?## " } /^[a-zA-Z_-]+:.*?## / { printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

install: ## Install Python dependencies and dbt packages
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt
	cd transformations && dbt deps --profiles-dir .

generate: ## Generate synthetic retail CSVs into $(RAW_DIR)
	$(PYTHON) -m pipeline.generate \
		--output-dir $(RAW_DIR) \
		--customers $(CUSTOMERS) \
		--products $(PRODUCTS) \
		--orders $(ORDERS) \
		--seed $(SEED)

ingest: ## Validate CSVs and load into the DuckDB bronze schema
	$(PYTHON) -m pipeline.ingest \
		--input-dir $(RAW_DIR) \
		--database $(DUCKDB_PATH)

dbt-deps: ## Install dbt packages
	cd transformations && dbt deps --profiles-dir .

dbt-build: ## Run dbt build (compile + test + run) against the warehouse
	cd transformations && dbt build --profiles-dir . --target dev

dbt-test: ## Run dbt tests only
	cd transformations && dbt test --profiles-dir . --target dev

pipeline: generate ingest dbt-deps dbt-build ## End-to-end: generate, ingest, build warehouse, run tests

dashboard: ## Launch the Streamlit dashboard
	streamlit run dashboard/app.py

lint: ## Run Ruff lint and format checks
	ruff check .
	ruff format --check .

format: ## Auto-format with Ruff
	ruff format .
	ruff check --fix .

test: ## Run pytest suite
	$(PYTHON) -m pytest

clean: ## Remove generated data, warehouse, and dbt build artifacts
	rm -rf $(DATA_DIR)
	rm -rf transformations/target transformations/dbt_packages transformations/logs
	rm -rf .pytest_cache .coverage htmlcov coverage.xml
