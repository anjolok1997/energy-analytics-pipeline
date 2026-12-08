# Run it locally

[← Back to README](../README.md)

No credentials, no Docker needed for the core path.

```bash
pip install -r requirements.txt
python ingest/load_sources.py                     # all six sources -> warehouse.duckdb
cd dbt && dbt build --profiles-dir . && cd ..     # 26 models + 136 tests, incl. claim guards
make site && make site-preview                    # site/dist, then http://localhost:3000 (needs Node >= 20)
```

Other targets:

```bash
make test           # ruff + pytest
make gate-check     # bad data fails the build and never reaches the marts
make airflow-setup  # .venv-airflow + .venv-pipeline (Airflow 3.4 needs SQLAlchemy 2.0; the pipeline uses 2.1)
make airflow-smoke  # every DAG on the samples, incl. fail-then-re-run and triage labels
make airflow-ui     # Airflow on http://localhost:8080 (or: make airflow-docker)
```

Postgres: set `WAREHOUSE_URL` and `POSTGRES_*` (see `.env.example`) and use
`dbt build --target prod`; `docker compose up -d` starts Postgres and Metabase locally.

## Repo layout

```
ingest/            load_sources.py, one module per source, common.py (download/load/promote),
                   run_step.py + triage.py (run triage), briefings.py (being retired)
dbt/models/        staging/<source>/, intermediate/ (country list, series, trend fits),
                   marts/ (Q1–Q5, findings), ops/ (run-triage views)
dbt/tests/         generic/value_between.sql + singular tests incl. claim guards
dbt/seeds/         t_critical_95.csv (t critical values for the 95% ranges),
                   reviewed_findings.csv (finding values last reviewed by a person)
orchestration/     airflow/dags/ (source_dags.py, dbt_marts.py, pipeline_config.py) + Dockerfile
site/              Observable Framework site: src/*.md pages, src/data/*.json.py loaders
scripts/           build_site.sh, serve_site.py, airflow_local.sh, gate checks
tests/             pytest, fixtures/ (samples of real data), dags/ (Airflow DAG tests)
docs/              changes/ (upstream changes), screenshots/, alternatives/dagster/ (earlier approach)
dashboard/         Metabase provisioning (local), hero chart
```

## When a source update moves a finding

The build compares every finding's numbers with `dbt/seeds/reviewed_findings.csv` and fails
(so nothing deploys) when one has moved. That is on purpose: each finding's wording was
checked against those numbers. To accept new numbers:

1. Read the failure: `dbt test --profiles-dir . -s assert_findings_match_reviewed_values`
   lists each finding and window that changed, with its new values.
2. Build the site locally and re-read those findings on the Overview and Findings pages.
   Check that each sentence is still true and fair, especially borderline notes (F1, F2).
3. Update the changed rows in `dbt/seeds/reviewed_findings.csv`, rebuild, and open a pull
   request that says what changed and why the wording still holds.
