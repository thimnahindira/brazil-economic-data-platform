# Atalhos. Use SOURCE=sample para rodar sem internet (dados sintéticos).
SOURCE ?= api
export ECON_SOURCE := $(SOURCE)
DBT := cd dbt && dbt

.PHONY: install ingest build test dagster benchmark lint clean

install:
	pip install -e ".[dev]"

ingest: ## carrega as séries do BC (incremental)
	econ ingest --source $(SOURCE)

build: ## modelos + testes do dbt
	$(DBT) build --profiles-dir .

pipeline: ingest build

freshness:
	$(DBT) source freshness --profiles-dir .

docs: ## documentação e linhagem do dbt em http://localhost:8080
	$(DBT) docs generate --profiles-dir . && $(DBT) docs serve --profiles-dir . --port 8080

dagster: ## interface do Dagster em http://localhost:3000
	cd dbt && dbt parse --profiles-dir . -q
	dagster dev

test:
	pytest -q

benchmark:
	python benchmarks/benchmark.py --source $(SOURCE)

lint:
	ruff check . && ruff format --check .

clean:
	rm -rf data dbt/target dbt/logs .dagster_home
