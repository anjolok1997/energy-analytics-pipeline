# Global Energy Analytics Pipeline

An end-to-end analytics pipeline on a public dataset: ingest, warehouse, transform
and test with dbt, add a templated text step, and serve it to a Metabase dashboard.
Runs locally on DuckDB with no setup, or on Postgres + Metabase via Docker Compose
on your own machine.

**dbt docs on GitHub Pages:** [model lineage, columns and tests](https://anjolok1997.github.io/energy-analytics-pipeline/), rebuilt from `main` on every push.

> **Status: being revamped.** This repo is being turned into *Decoupling Watch*, an
> energy, carbon and climate dashboard with more open data sources, Airflow
> orchestration and stronger data-quality gates. Everything below describes what
> exists **today**; planned work is listed under [Roadmap](#roadmap) and is not built yet.

## What's real today

| Part | Status |
|---|---|
| Ingest of OWID energy CSV → DuckDB or Postgres | **Works and runs in CI.** Retries, skips unchanged files (ETag), records a sha256 per load, and fails loudly if upstream renames columns |
| dbt staging + marts | **Built in CI on both DuckDB and Postgres**, using a small sample of real OWID rows (`tests/fixtures/`), plus a separate CI job on the full live file |
| dbt tests | **41 data tests (one is warning-only) + 1 source freshness check, run in CI**: keys, joins, value ranges (shares 0–100, carbon intensity 0–1500 g/kWh), shares adding up to 100, row-count floors, and data-year freshness. A CI step also feeds in deliberately bad data and checks that the build fails and the marts aren't built |
| Python tests | **18 pytest tests, run in CI**, no network (download, retry, ETag, skip only after a pass, fail-then-re-run, candidate/promote, idempotent reload, schema-drift and load logic) |
| Airflow orchestration | **Local only: nothing runs on a schedule unless you start it on your machine.** Two DAGs (Airflow 3.4): `owid_energy` (download with retries → load into a *candidate* table → dbt quality gate → promote only if it passes) and `dbt_marts` (runs only after a promotion). Run it with `make airflow-ui` (no Docker) or `make airflow-docker`. **Tested in CI:** 8 DAG integrity tests, plus a smoke run of both DAGs with `airflow dags test` on the sample file: load, marts, skip-if-unchanged, the gate blocking bad data, the same bad file failing again on a re-run (not skipped), and a fixed file being promoted |
| Metabase dashboards | **Local only.** Built by `make dashboard` on your machine via Docker Compose. Nothing is hosted |
| Hero chart in this README | **Static image** from a local run on the current OWID file |
| Metabase screenshots | **Static images** from a local run on OWID's **legacy** file (before Nov 2026); not yet regenerated |
| dbt docs site | **Published** to GitHub Pages from `main` |
| Country briefings | **Template text, no AI by default.** Optional LLM backends exist but are off. Being replaced (see Roadmap) |
| Refresh in GitHub Actions | **Manual only** (`workflow_dispatch`). It rebuilds inside the CI runner and publishes nothing |
| Data | **Real** OWID data; nothing synthetic. OWID's current catalog energy file (see [Data](#data)) |
| Hosted / "live" deployment | **None** |

Data is [Our World in Data's energy dataset](https://ourworldindata.org/energy)
(country × year electricity and energy metrics). The main question it answers is
which countries have moved to renewables the fastest since 2000. A dbt model ranks
them; the chart below, the Metabase dashboards, and the per-country briefings all
read from that model.

Note on the metric: the ranking uses renewables' share of **primary energy** (total
energy supply, OWID's 2026 method), not of electricity. The Metabase overview was
titled "Global electricity & the shift to renewables"; `build_dashboard.py` now names
it "Renewables' share of total energy" (the screenshots still show the old title).
Electricity-generation shares are now also in `fct_country_energy`.

![Renewables' share of total energy supply, 2000 vs latest, top 15 countries](dashboard/decarbonization_leaderboard.png)

_This is a matplotlib chart written by `dashboard/hero_chart.py` — not a Metabase
screenshot. It's committed so the result shows on GitHub without running anything.
The interactive Metabase version is described under [Dashboards](#dashboards)._

## Architecture

```mermaid
flowchart LR
    subgraph AF["Airflow (local only)"]
        direction LR
        X[owid_energy: extract_load<br/>retries, skip if unchanged] --> G[quality_gate<br/>dbt source freshness +<br/>staging models & tests]
        G -->|asset event,<br/>only if tests pass| M[dbt_marts:<br/>marts + tests]
    end
    A[OWID energy CSV] --> X
    X --> B[(DuckDB / Postgres)]
    G --> B
    M --> C[analytics tables]
    C -->|briefing step| D[country_briefings]
    C --> E[Metabase, local]
    D --> E
    F[GitHub Actions: CI + on-demand refresh] -.-> A
```

Every warehouse write (loads and dbt builds) takes the single slot of the Airflow
pool `warehouse_writer`, because DuckDB allows one writer at a time.

## Stack

- Python (pandas, SQLAlchemy) for ingestion
- DuckDB for local dev; Postgres as the second target, run locally via Docker Compose
  (not hosted)
- dbt for modelling and tests
- a briefing step that turns the numbers into text — templated by default, with an
  optional LLM backend (local flan-t5, HF, or Claude) you can switch on
- GitHub Actions for CI and an on-demand refresh
- Metabase for the dashboards (local)

The dbt models run on both DuckDB and Postgres, and CI builds both. An earlier Dagster
version of the pipeline is kept in `docs/alternatives/dagster/` as the previous approach;
it isn't deployed or tested.

## Run it locally

No Docker needed — everything runs against a local DuckDB file.

```bash
pip install -r requirements.txt

python ingest/load_energy_data.py                 # extract + load
cd dbt && dbt build --profiles-dir . && cd ..     # transform + test
python ingest/briefings.py                        # briefings -> warehouse + markdown
```

Or `make pipeline`. That leaves a `warehouse.duckdb` with the full model graph.

The download lands in `data/raw/owid_energy/` with a `manifest.json` (URL, ETag,
sha256). Re-running skips the download if OWID's file hasn't changed.

Run offline on the bundled sample instead (what CI does), and run the tests:

```bash
python ingest/load_energy_data.py --source-file tests/fixtures/owid_energy_sample.csv
cd dbt && dbt build --profiles-dir . --vars '{min_countries: 10, min_countries_ranked: 5}' && cd ..
make test        # ruff + pytest
make gate-check  # proves bad data fails the build and never reaches the marts
```

By default the briefing step uses no model — it just formats the numbers. To try
the optional local LLM instead, `pip install -r requirements-llm.txt` (torch and
transformers aren't in the core install) and run with `BRIEFING_BACKEND=local` (the first run
downloads a small flan-t5 model, ~250MB, cached after; `LOCAL_MODEL=google/flan-t5-small`
uses less memory).

## Run it with Postgres + Metabase

```bash
docker compose up -d          # Postgres :5432, Metabase :3000
cp .env.example .env
export $(grep -v '^#' .env | xargs)

python ingest/load_energy_data.py
cd dbt && dbt build --profiles-dir . --target prod && cd ..
python ingest/briefings.py
```

Open http://localhost:3000, add the `energy` Postgres database (models are in the
`analytics` schema), and build the dashboard.

Or skip the clicking — `make dashboard` runs all of the above and provisions the
Metabase dashboards automatically via its API. See [`dashboard/README.md`](dashboard/README.md)
for the quick-start.

### Dashboards

`build_dashboard.py` provisions two dashboards through the Metabase API:

**Renewables' share of total energy** (named "Global electricity & the shift to renewables" in the screenshot below) — who's decarbonising fastest
(the leaderboard), the biggest electricity consumers, renewables share over time,
and the per-country briefings.

![Overview dashboard in Metabase](dashboard/screenshots/overview.png)

**Country deep-dive** — pick a country from a dropdown to see its plain-English
read, its renewables-vs-fossil transition over time, and its leaderboard rank.

![Country deep-dive dashboard in Metabase](dashboard/screenshots/country-deep-dive.png)

_These are screenshots from a local run of the Metabase dashboards this repo
builds, taken on OWID's legacy file before the November 2026 switch, so their numbers
are out of date. Nothing is hosted: run `make dashboard` to get the interactive
version on your own machine._

## Tests

`dbt build` runs the tests as part of the build. A failing test stops everything
downstream of it, so bad data never reaches the marts. 41 tests:

- **Keys and joins:** `not_null` + `unique` surrogate keys at staging and fact grain,
  `dim_country.iso_code`, and `relationships` from facts to `dim_country`
- **Value ranges** (custom generic test `value_between`): every share 0–100 (with a
  0.01 tolerance for OWID's rounding), electricity carbon intensity 0–1500 gCO₂e/kWh,
  TWh and population non-negative, years plausible
- **Consistency:** low-carbon + fossil shares of primary energy add up to 100 ± 1
  (error); the same for electricity ± 5 (warning only, since OWID's electricity
  shares can be a few points off)
- **Completeness:** at least 150 countries in staging and 60 in the leaderboard
  (lower limits on the CI sample via `--vars`)
- **Freshness:** the newest data year is at most 3 years old (singular test), and
  `dbt source freshness` checks the load ran in the last 8 days (warn) / 35 days (error)

Python: 18 pytest tests cover the download, retry, ETag, skip-after-pass, candidate/promote, schema-drift and load logic (plus 8 Airflow DAG tests in `tests/dags/`)
with no network.

CI (`.github/workflows/ci.yml`) runs on every pull request and push to `main`:

| Job | What it does |
|---|---|
| `lint-and-unit` | ruff + pytest |
| `dbt-duckdb` | ingest the sample file → `dbt build` → source freshness → briefings, then `scripts/check_gate_blocks_bad_data.sh` |
| `dbt-postgres` | the same on a Postgres 16 service container (`--target prod`), including the bad-data gate check |
| `live-smoke` | the full live OWID file on DuckDB. Allowed to fail without blocking a PR, so an OWID outage doesn't block unrelated work |

CI installs exact versions from `requirements-ci.txt`.

Staging drops OWID's non-country aggregates (World, regions, etc.) by keeping only
rows with a 3-letter ISO code. **Known gap:** OWID gives Kosovo no ISO code, so it's
dropped too, although it has data for 2000–2025. Historical entities (USSR,
Yugoslavia, Czechoslovakia, East and West Germany, Serbia and Montenegro) are also
dropped, which is intended. Mapping Kosovo to the World Bank's code `XKX` is
planned with the World Bank source (PR 3).

## Orchestration

### Airflow (local only)

Apache Airflow 3.4 orchestrates the pipeline **on your own machine**. Nothing is
hosted, and no Airflow schedule runs unless you start Airflow yourself.

| DAG | Schedule | Tasks |
|---|---|---|
| `owid_energy` | weekly (`@weekly`, no catchup, one run at a time) | 1. `extract_load`: download with retries (4 per request, plus 3 task retries with exponential backoff), land with sha256, load into **`raw_energy__candidate`**. Exits 99 → **skipped** only if this exact file is **the last one that passed the gate**. 2. `quality_gate`: `dbt source freshness` + `dbt build --select staging` against the candidate, in its own schema (`gate_owid_energy`). No retries, since a failed test is a data problem. 3. `promote`: copy the candidate into `raw_energy` and record its sha256 as passed (`pipeline_state`), in one transaction. 4. `publish_staging`: rebuild production staging, then emit the asset `warehouse_staging_owid_energy` |
| `dbt_marts` | when that asset updates | `build_marts`: `dbt build --select marts` (marts + their tests) |

So an unchecked file never reaches `raw_energy`, the production staging view or the
marts: if the gate fails, all three keep the last data that passed, and the run is
red. Because "unchanged" means "the same as the last file that *passed*", a file
that failed is re-tested and fails again, visibly, on every run until upstream
changes it. It isn't skipped as green. Every
task that writes to the warehouse uses the 1-slot pool `warehouse_writer` (DuckDB
allows one writer). Airflow and the pipeline run in **separate Python
environments**: Airflow 3.4 pins SQLAlchemy 2.0 and the pipeline uses 2.1, so the
DAGs call the pipeline's `python` and `dbt` as subprocesses.

Run it without Docker:

```bash
make airflow-setup   # .venv-airflow + .venv-pipeline (Airflow 3.4.0 with its constraints file)
make airflow-smoke   # runs both DAGs on the sample file and checks the 6 behaviours below
make airflow-ui      # Airflow on http://localhost:8080 (login printed in the terminal)
```

Or in Docker (Airflow with its own Postgres metadata DB, the repo mounted at
`/opt/pipeline`):

```bash
make airflow-docker  # = docker compose --profile airflow up -d --build airflow
docker compose logs airflow | grep "Password for user"   # the generated admin login
```

The DAGs are created paused. Unpause `owid_energy` and `dbt_marts` in the UI to
let the weekly schedule run.

`make airflow-smoke` (also run in CI) checks six things:
1. `owid_energy` loads the sample into the candidate, the gate passes, and it's promoted.
2. `dbt_marts` builds and its tests pass.
3. Running `owid_energy` again on the same file loads nothing ("nothing to load")
   and emits no asset event.
4. On a copy with a 140% share and a negative carbon intensity, the gate fails,
   nothing is promoted, no asset event is emitted, and `raw_energy` and the marts
   keep their previous values.
5. **Fail, then re-run:** the same bad file on the next run is re-tested and fails
   again. It isn't skipped as "unchanged".
6. A fixed file passes, is promoted, and emits a new asset event.

### GitHub Actions

`.github/workflows/scheduled_refresh.yml` re-runs the whole pipeline on demand
(`workflow_dispatch` — the "Run workflow" button in the Actions tab). There's no
cron: the OWID source only publishes a new release roughly once a year, so a
scheduled refresh would almost always be a no-op — you kick it off manually when
upstream actually updates. The refresh builds a DuckDB file inside the CI runner
and checks the tests; it doesn't publish data anywhere. `ci.yml` runs the pipeline
on every push to `main` and on pull requests, and fails if any test fails.
`docs/alternatives/dagster/definitions.py` is the earlier Dagster version of the
pipeline, kept for comparison only: it isn't deployed or tested.

## Briefing step

> Being replaced. The revamp drops generated text from the dashboard in favour of
> short findings whose every number is checked by a dbt test. Until then, this step
> stays as described below.

`ingest/briefings.py` reads the leaderboard and snapshot marts and writes one short
briefing per country back to the warehouse — its rank and how its renewables share
moved since 2000, in a sentence. The numbers come from the dbt model; this just
turns them into text.

It runs on a plain template by default (no model, deterministic — this is what CI
and the committed sample use). The LLM backends are optional; set `BRIEFING_BACKEND` to
switch:

- `template` — no model, formats the facts (default)
- `local` — flan-t5 via transformers, offline, no cost (needs `requirements-llm.txt`)
- `hf` — Hugging Face inference API (`HF_TOKEN`)
- `claude` — Anthropic API (`ANTHROPIC_API_KEY`)

## Layout

```
ingest/          common.py (download/load helpers), owid_energy.py (source), load_energy_data.py, briefings.py
tests/           pytest + fixtures/ (sample of real OWID rows) + dags/ (Airflow DAG tests)
scripts/         check_gate_blocks_bad_data.sh, airflow_local.sh
docs/changes/    notes on upstream changes (OWID file switch)
dbt/models/      staging/ + marts/ (dim_country, fct_country_energy, 3 marts)
dbt/tests/       generic/value_between.sql + singular/ tests
dashboard/       build_dashboard.py (Metabase API), hero_chart.py (PNG)
orchestration/   airflow/dags/ (owid_energy, dbt_marts, pipeline_config) + airflow/Dockerfile
docs/alternatives/dagster/   earlier Dagster version (not deployed)
.github/         ci + scheduled refresh
docker-compose.yml, requirements.txt, Makefile
```

## Data

Country-year figures come from [Our World in Data's energy dataset](https://github.com/owid/energy-data) (catalog file `https://catalog.ourworldindata.org/energy/owid_energy/owid_energy.csv`), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Our World in Data. That license covers the data; the Apache license below covers this repository's code.

In November 2026 the pipeline switched from OWID's legacy CSV (no longer updated) to
the catalog file. The catalog file measures primary energy differently (physical
energy content instead of the substitution method), so renewables shares are lower
than before and the leaderboard order changed. See
[docs/changes/owid-catalog-migration.md](docs/changes/owid-catalog-migration.md)
for before/after numbers.

## Roadmap

Planned, **not built yet**:

1. More open sources: OWID CO₂/greenhouse gases, World Bank population and GDP, Ember
   electricity data, NASA GISTEMP temperature. Each one gets its own Airflow DAG and
   quality gate, feeding `dbt_marts`.
2. A public static dashboard on GitHub Pages, built only when every test passes,
   including a data-health page.

## License

Apache License 2.0. Copyright 2026 Angelina Lok. See [LICENSE](LICENSE).
