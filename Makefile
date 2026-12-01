# Convenience commands. Run `make help` to list them.
# Local dev uses DuckDB (no Docker). `make deploy-*` targets use Postgres.

PHONY_SITE := site site-preview
.PHONY: $(PHONY_SITE) help install ingest transform briefings hero pipeline test gate-check airflow-setup airflow-init airflow-smoke airflow-ui airflow-docker dashboard-up dashboard-down dashboard-build dashboard clean

help:
	@echo "install          Install Python dependencies"
	@echo "pipeline         Run the full local pipeline (ingest -> dbt -> briefings -> hero) on DuckDB"
	@echo "ingest           Load all sources (OWID energy, OWID CO2, World Bank) into the warehouse"
	@echo "transform        Run dbt build (models + tests)"
	@echo "briefings        Write the per-country briefing text"
	@echo "hero             Render the leaderboard hero chart (PNG the README embeds)"
	@echo "dashboard-up     Start Postgres + Metabase (docker compose)"
	@echo "dashboard-down   Stop Postgres + Metabase"
	@echo "dashboard-build  Provision the Metabase dashboard via its API"
	@echo "dashboard        Plug-and-play: containers -> load Postgres -> build dashboard"
	@echo "test             Lint (ruff) and run the Python tests (pytest)"
	@echo "gate-check       Prove that bad data fails dbt build and never reaches the marts"
	@echo "airflow-setup    Create the local Airflow + pipeline virtualenvs (no Docker)"
	@echo "airflow-init     Initialise local Airflow (metadata DB + warehouse_writer pool)"
	@echo "airflow-smoke    Run the DAGs on the sample: load, marts, skip-if-unchanged, gate blocks bad data"
	@echo "airflow-ui       Start local Airflow (UI on http://localhost:8080)"
	@echo "airflow-docker   Start Airflow in Docker instead (docker compose --profile airflow)"
	@echo "site             Build the Decoupling Watch site (site/dist) from live data; needs Node >= 20"
	@echo "site-preview     Serve the built site on http://localhost:3000"
	@echo "clean            Remove the local DuckDB file, landed raw files and dbt artifacts"

install:
	pip install -r requirements.txt

ingest:
	python ingest/load_sources.py

transform:
	cd dbt && dbt build --profiles-dir .

briefings:
	python ingest/briefings.py

hero:
	python dashboard/hero_chart.py

# One command, full local run.
pipeline: ingest transform briefings hero
	@echo "Pipeline complete. Warehouse: warehouse.duckdb"

dashboard-up:
	docker compose up -d
	@echo "Metabase starting at http://localhost:3000 (first boot ~1 min)"

dashboard-down:
	docker compose down

dashboard-build:
	python dashboard/build_dashboard.py

# Plug-and-play: bring up the stack, load the Postgres warehouse, build the dashboard.
# Assumes WAREHOUSE_URL / POSTGRES_* point at the compose Postgres (see .env.example).
dashboard: dashboard-up
	@echo "Waiting for Postgres..."
	@until docker exec energy-postgres pg_isready -U energy >/dev/null 2>&1 || \
	       pg_isready -h localhost -U energy >/dev/null 2>&1; do sleep 2; done
	python ingest/load_sources.py
	cd dbt && dbt build --profiles-dir . --target prod && cd ..
	python ingest/briefings.py
	python dashboard/hero_chart.py
	python dashboard/build_dashboard.py

test:
	ruff check .
	python -m pytest -q

gate-check:
	scripts/check_gate_blocks_bad_data.sh

airflow-setup:
	scripts/airflow_local.sh setup

airflow-init:
	scripts/airflow_local.sh init

airflow-smoke: airflow-init
	scripts/airflow_local.sh smoke

airflow-ui: airflow-init
	scripts/airflow_local.sh standalone

airflow-docker:
	docker compose --profile airflow up -d --build airflow
	@echo "Airflow starting at http://localhost:8080 (about 1-2 min). Login: docker compose logs airflow | grep 'Password for user'"

site:
	scripts/build_site.sh

site-preview:
	python scripts/serve_site.py site/dist 3000

clean:
	rm -f warehouse.duckdb
	rm -rf data/raw
	rm -rf dbt/target dbt/logs
