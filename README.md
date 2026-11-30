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
| Ingest of OWID energy CSV → DuckDB or Postgres | **Works and runs in CI** (DuckDB, live download on each run) |
| dbt staging + marts | **Works and runs in CI** on DuckDB. The Postgres target works locally but is **not tested in CI** yet |
| dbt tests | **16 tests, run in CI**: `not_null`, `unique` and one `relationships` test. No value-range, freshness or row-count tests yet |
| Metabase dashboards | **Local only.** Built by `make dashboard` on your machine via Docker Compose. Nothing is hosted |
| Screenshots and hero chart in this README | **Static images** from a local run, committed to the repo |
| dbt docs site | **Published** to GitHub Pages from `main` |
| Country briefings | **Template text, no AI by default.** Optional LLM backends exist but are off. Being replaced (see Roadmap) |
| Refresh | **Manual only** (`workflow_dispatch`). It rebuilds inside the CI runner and publishes nothing |
| Data | **Real** OWID data; nothing synthetic. It is OWID's **legacy** energy file, which OWID no longer updates (see [Data](#data)) |
| Hosted / "live" deployment | **None** |

Data is [Our World in Data's energy dataset](https://github.com/owid/energy-data)
(country × year electricity and energy metrics). The main question it answers is
which countries have moved to renewables the fastest since 2000. A dbt model ranks
them; the chart below, the Metabase dashboards, and the per-country briefings all
read from that model.

Note on the metric: the ranking uses renewables' share of **primary energy** (all
energy use), not of electricity. Some dashboard titles say "electricity"; that
wording is being fixed in the revamp.

![Renewables' share of energy, 2000 vs latest, top 15 countries](dashboard/decarbonization_leaderboard.png)

_This is a matplotlib chart written by `dashboard/hero_chart.py` — not a Metabase
screenshot. It's committed so the result shows on GitHub without running anything.
The interactive Metabase version is described under [Dashboards](#dashboards)._

## Architecture

```mermaid
flowchart LR
    A[OWID energy CSV] -->|python ingest| B[(DuckDB / Postgres)]
    B -->|dbt: staging + marts + tests| C[analytics tables]
    C -->|briefing step| D[country_briefings]
    C --> E[Metabase]
    D --> E
    F[GitHub Actions: CI + on-demand refresh] -.-> A
```

## Stack

- Python (pandas, SQLAlchemy) for ingestion
- DuckDB for local dev; Postgres as the second target, run locally via Docker Compose
  (not hosted)
- dbt for modelling and tests
- a briefing step that turns the numbers into text — templated by default, with an
  optional LLM backend (local flan-t5, HF, or Claude) you can switch on
- GitHub Actions for CI and an on-demand refresh
- Metabase for the dashboards (local)

The dbt models are written to run on both DuckDB and Postgres; only DuckDB is
exercised in CI today. There's also a Dagster version of the pipeline in
`orchestration/` as a reference; it isn't deployed or tested.

## Run it locally

No Docker needed — everything runs against a local DuckDB file.

```bash
pip install -r requirements.txt

python ingest/load_energy_data.py                 # extract + load
cd dbt && dbt build --profiles-dir . && cd ..     # transform + test
python ingest/briefings.py                        # briefings -> warehouse + markdown
```

Or `make pipeline`. That leaves a `warehouse.duckdb` with the full model graph.

By default the briefing step uses no model — it just formats the numbers. To try
the optional local LLM instead, run with `BRIEFING_BACKEND=local` (the first run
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

**Global electricity & the shift to renewables** — who's decarbonising fastest
(the leaderboard), the biggest electricity consumers, renewables share over time,
and the per-country briefings.

![Overview dashboard in Metabase](dashboard/screenshots/overview.png)

**Country deep-dive** — pick a country from a dropdown to see its plain-English
read, its renewables-vs-fossil transition over time, and its leaderboard rank.

![Country deep-dive dashboard in Metabase](dashboard/screenshots/country-deep-dive.png)

_These are screenshots from a local run of the Metabase dashboards this repo
builds. Nothing is hosted: run `make dashboard` to get the interactive version on
your own machine._

## Tests

`dbt build` runs the tests as part of the build (also in CI, on DuckDB only):

- `not_null` + `unique` surrogate keys at staging and fact grain
- `not_null` + `unique` on `dim_country.iso_code`
- `relationships`: every fact row's `iso_code` exists in `dim_country`

That's 16 tests in total. They check keys and joins only: there are no tests yet on
value ranges, data freshness or row counts, no Python unit tests, and the Postgres
target isn't built in CI. Those are the first items on the [Roadmap](#roadmap).

Staging drops OWID's non-country aggregates (World, regions, etc.) by keeping only
rows with a 3-letter ISO code.

## Orchestration

`.github/workflows/scheduled_refresh.yml` re-runs the whole pipeline on demand
(`workflow_dispatch` — the "Run workflow" button in the Actions tab). There's no
cron: the OWID source only publishes a new release roughly once a year, so a
scheduled refresh would almost always be a no-op — you kick it off manually when
upstream actually updates. The refresh builds a DuckDB file inside the CI runner
and checks the tests; it doesn't publish data anywhere. `ci.yml` runs the pipeline
on every push to `main` and on pull requests, and fails if any test fails.
`orchestration/energy_orchestration/definitions.py` is the same pipeline expressed
as Dagster assets, for reference only: it isn't deployed or tested.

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
- `local` — flan-t5 via transformers, offline, no cost
- `hf` — Hugging Face inference API (`HF_TOKEN`)
- `claude` — Anthropic API (`ANTHROPIC_API_KEY`)

## Layout

```
ingest/          load_energy_data.py, briefings.py
dbt/models/      staging/ + marts/ (dim_country, fct_country_energy, 3 marts)
dashboard/       build_dashboard.py (Metabase API), hero_chart.py (PNG)
orchestration/   Dagster reference (not deployed)
.github/         ci + scheduled refresh
docker-compose.yml, requirements.txt, Makefile
```

## Data

Country-year figures come from [Our World in Data's energy dataset](https://github.com/owid/energy-data), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Our World in Data. That license covers the data; the Apache license below covers this repository's code.

The ingest currently downloads OWID's **legacy** energy CSV. OWID has marked that file
"no longer updated" and moved the dataset to new files with a different way of
measuring primary energy, so its figures will differ from what OWID's website shows
today. Switching to the new files is the next pull request on the roadmap.

## Roadmap

Planned, **not built yet**:

1. Switch to OWID's current data files, with shared download/load code, value-range
   and freshness tests, Python unit tests, and CI on both DuckDB and Postgres using
   small sample files.
2. Apache Airflow (run locally) with one DAG per source, retries, and dbt tests as a
   gate before the dashboard tables update.
3. More open sources: OWID CO₂/greenhouse gases, World Bank population and GDP, Ember
   electricity data, NASA GISTEMP temperature.
4. A public static dashboard on GitHub Pages, built only when every test passes,
   including a data-health page.

## License

Apache License 2.0. Copyright 2026 Angelina Lok. See [LICENSE](LICENSE).
