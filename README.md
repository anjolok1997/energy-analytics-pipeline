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
| Sources | **Six real, public sources, loaded in CI:** OWID energy, OWID CO₂ (Global Carbon Budget release), World Bank population and GDP (PPP, constant 2021 $) Ember yearly electricity data (bulk CSV, no API key), NASA GISS GISTEMP v4 global temperature and NOAA CPC's El Niño index (RONI). Downloads retry, skip unchanged files, record a sha256 per load, and fail loudly if upstream renames columns |
| dbt models | **Built in CI on both DuckDB and Postgres** from small samples of real rows (`tests/fixtures/`), plus a separate CI job on the full live data. Staging per source, then trend fits, Q1 (fastest CO₂ cutters, total and per person), Q2 (7-class decoupling, production and consumption), Q3 (power-sector carbon intensity, ≥ 5 TWh floor), Q4 (fairness: share of CO₂ vs share of people) and Q5 (global temperature, rebased by us to 1880–1900) marts |
| dbt tests | **132 tests (one warning-only) + source freshness, run in CI**: keys, joins, value ranges, shares adding up, row-count floors, data-year freshness, every country in exactly one decoupling class, every n/a with a reason, known country gaps handled. A CI step feeds in deliberately broken values and checks that the build fails and the marts aren't built, on DuckDB and Postgres |
| Findings F1–F8 | **Computed from the data, each guarded by a dbt test** that fails the build if the finding stops being true. The guards run on the full live data (`live-smoke` job and the dbt-docs build on `main`), not on the CI sample. Not shown on any site yet |
| Python tests | **40 pytest tests, run in CI**, no network (downloads, retries, ETag, skip only after a pass, fail-then-re-run, candidate/promote, schema drift, World Bank parsing, run-triage rules and recording) |
| Airflow orchestration | **Local only: nothing runs on a schedule unless you start it on your machine.** Seven DAGs (Airflow 3.4): one per source (`owid_energy`, `owid_co2`, `worldbank`, `ember`, `gistemp`, `noaa_roni`: download → *candidate* table → dbt quality gate → promote only if it passes) and `dbt_marts` (runs after any promotion). **Tested in CI:** 17 DAG integrity tests, plus a smoke run with `airflow dags test` on the samples covering load, marts, skip-if-unchanged, the gate blocking bad data, fail-then-re-run, a fixed file being promoted, and the triage labels |
| Run triage | **Collection built, page not yet.** Every Airflow step records its result, the dbt results and a rule-based cause (e.g. `data_quality`, `source_unavailable`, `skipped_unchanged`) in `ops_run_steps` / `ops_dbt_results`; dbt views `ops_run_history` and `ops_run_triage` add a plain-language explanation and next step. The Data health page that shows them is planned |
| Decoupling Watch site | **Built, not published.** A static site (Observable Framework) with 10 pages: Overview, Findings, Decoupling, Fastest cutters, Power, Fairness, Climate context, Country, Methods & caveats, Data health. Built from the tested tables by `make site`; CI builds it from the samples on every PR. Publishing to GitHub Pages is planned and needs the owner's approval |
| Metabase dashboards | **Local only.** Built by `make dashboard` on your machine via Docker Compose. Nothing is hosted |
| Hero chart in this README | **Static image** from a local run on the current OWID file |
| Metabase screenshots | **Static images** from a local run on OWID's **legacy** file (before Nov 2026); not yet regenerated |
| dbt docs site | **Published** to GitHub Pages from `main` (`dbt-docs.yml`) |
| Site publishing workflow | **Built, switched off.** `site.yml` builds the site and the dbt docs from live data on every PR, merge, weekly run and manual run, uploads them as a downloadable `site-preview` artifact, and deploys to GitHub Pages (site at `/`, dbt docs at `/dbt-docs/`) only when the repository variable `PUBLISH_SITE` is `true`. It isn't set, so nothing is published until the owner approves a preview. Any failed test stops the build and the deploy |
| Country briefings | **Template text, no AI by default.** Optional LLM backends exist but are off. Being replaced (see Roadmap) |
| Refresh in GitHub Actions | **Manual only** (`workflow_dispatch`). It rebuilds inside the CI runner and publishes nothing |
| Data | **Real, public data only; nothing synthetic.** CI's sample files are rows cut from the published files, unchanged. One test copies sample rows and breaks two values on purpose, to prove bad data gets blocked; that copy exists only inside the test (see [Data](#data)) |
| Hosted / "live" deployment | **None** |

## What the data shows so far

Eight findings, computed by the dbt models from the full live data (built
2026-12-01) and each guarded by a test that fails the build if it stops being true.
Fossil CO₂ (fossil fuels + cement), excluding land use; GDP is World Bank PPP,
constant 2021 $. Methods: log-linear trend fits over all years in the window, with a
±0.5 %/yr "flat" band.

- **F1, counting trade shrinks decoupling.** Among the 115 countries (of 159 with
  ≥ 1M people) that have both production- and consumption-based CO₂ data, those that
  decoupled absolutely over 2010–2024 emitted **23.6%** of the group's production-based
  CO₂ in 2024. On a consumption basis, the countries that decoupled absolutely
  emitted **15.7%** of the group's consumption-based CO₂ (13.0% if weighted by
  production CO₂). 2015–2024: 29.0% vs 15.1%.
- **F2, trade changes who counts as decoupled.** Of the 32 countries that decoupled
  absolutely on a production basis over 2010–2024, **11** didn't on a consumption
  basis: 6 moved to *flat emissions*, 2 to *relative decoupling*, 3 to *coupled*.
  6 countries decoupled absolutely only on a consumption basis. The list is in
  `mart_finding_f2_moves`, with robustness flags.
- **F3, % leaders aren't tonnage leaders.** Over 2010–2025, the 10 countries whose
  production-based CO₂ fell fastest in %/yr and the 10 that cut the most tonnes share
  only **4**, among the 42 countries whose fall is statistically clear.
- **F4, the 1.5 °C pace.** Over 2010–2025, only **1** of 159 countries' production CO₂
  fell as fast as the average 1.5 °C pathway needs from 2019 to 2030 (about −5.8 %/yr,
  our arithmetic from the IPCC's 48% median cut): Estonia, −6.4 %/yr. That's a global
  average pathway, not a national fair share.
- **F5, the world's power barely changed, then got cleaner, while emissions rose.** The
  lifecycle carbon intensity of the world's electricity barely changed in 2010–2015
  (−0.4 %/yr, 95% interval −1.0 to +0.3), then fell −1.4 %/yr in 2015–2025 (−1.6 to
  −1.2), but power-sector emissions still grew +1.4 %/yr (+1.0 to +1.8). Ember, World.
- **F6, cleaner grids, rising emissions.** Among the 126 countries generating at least
  5 TWh, **23** got cleaner per kWh over 2010–2025 while their power-sector emissions
  rose, **19** of them with both trends statistically clear. Ember, lifecycle.
- **F7, above-share emitters.** Countries whose share of world CO₂ is larger than their
  share of population hold **36%** of people and emit **75%** of fossil CO₂ (production,
  2025). On a consumption basis (2024, 117 countries): 42% of people, 79% of CO₂.
- **F8, the warmest years are all recent.** In NASA GISS/GISTEMP, the 11 warmest years
  since 1880 are all 2015 or later (global mean surface temperature, data to 2025;
  2025 was 1.41 °C above the 1880–1900 average, shifted by us). Context, not cause.

The renewables leaderboard below is the original question of this repo: which
countries moved to renewables fastest since 2000, from
[Our World in Data's energy dataset](https://ourworldindata.org/energy).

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
    S1[OWID energy CSV] --> D1
    S2[OWID CO₂ CSV] --> D2
    S3[World Bank API] --> D3
    subgraph AF["Airflow (local only)"]
        D1[owid_energy DAG] & D2[owid_co2 DAG] & D3[worldbank DAG]
        D1 & D2 & D3 -->|"candidate → gate → promote<br/>asset event only if tests pass"| M[dbt_marts DAG:<br/>trends, Q1/Q2 marts,<br/>findings + claim guards]
    end
    D1 & D2 & D3 & M --> B[(DuckDB / Postgres)]
    D1 & D2 & D3 & M -.->|every step| T[ops_run_steps:<br/>run triage]
    B --> E[Metabase, local]
    F[GitHub Actions: CI + on-demand refresh] -.-> S1 & S2 & S3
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
downstream of it, so bad data never reaches the marts. 132 tests, including:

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
- **Trends and classes:** each trend sits inside its own 95% interval; every universe
  country has exactly one decoupling class per basis and window; every n/a has a
  reason; no aggregates in the universe
- **Known gaps:** Kosovo (no ISO code in OWID) is kept as `XKX`; Taiwan (not in the
  World Bank list) and Venezuela (no World Bank PPP GDP) are n/a with their reason
- **Claim guards** (`tests/singular/assert_finding_*`): F1–F3 fail the build if the
  data stops supporting them. Switched off with `--vars '{claim_guards: false}'` on
  the 13-country CI sample, where the findings mean nothing

Python: 40 pytest tests cover downloads, retries, ETag, skip-after-pass, candidate/promote,
schema drift, World Bank parsing and the run-triage rules and recording (plus 11 Airflow
DAG tests in `tests/dags/`), with no network.

CI (`.github/workflows/ci.yml`) runs on every pull request and push to `main`:

| Job | What it does |
|---|---|
| `lint-and-unit` | ruff + pytest |
| `dbt-duckdb` | ingest the three samples → `dbt build` → source freshness → briefings, then `scripts/check_gate_blocks_bad_data.sh` |
| `dbt-postgres` | the same on a Postgres 16 service container (`--target prod`), including the bad-data gate check |
| `airflow` | both virtualenvs, the DAG integrity tests, then the smoke run of all four DAGs |
| `live-smoke` | all three live sources on DuckDB, with the claim guards. Allowed to fail without blocking a PR, so an upstream outage doesn't block unrelated work |

CI installs exact versions from `requirements-ci.txt`.

Staging drops OWID's non-country aggregates (World, regions, etc.) by keeping only
rows with a 3-letter ISO code. OWID gives Kosovo no ISO code, so staging maps it to
the World Bank's code `XKX` first. It's in the CO₂ and decoupling tables (2010–2025:
flat emissions); it isn't on the renewables leaderboard because OWID has no
primary-energy renewables share for it. Historical entities (USSR, Yugoslavia,
Czechoslovakia, East and West Germany, Serbia and Montenegro) are dropped, which is
intended.

## Orchestration

### Airflow (local only)

Apache Airflow 3.4 orchestrates the pipeline **on your own machine**. Nothing is
hosted, and no Airflow schedule runs unless you start Airflow yourself.

| DAG | Schedule | Tasks |
|---|---|---|
| `owid_energy`, `owid_co2` (weekly), `worldbank` (monthly) | no catchup, one run at a time | 1. `extract_load`: download with retries (4 per request, plus 3 task retries with exponential backoff), land with sha256, load into **`<raw table>__candidate`**. Exits 99 → **skipped** only if this exact file is **the last one that passed the gate**. 2. `quality_gate`: `dbt source freshness` + `dbt build` of **that source's** staging folder against the candidate, in its own schema (`gate_<source>`). No retries, since a failed test is a data problem. 3. `promote`: copy the candidate into the raw table and record its sha256 as passed (`pipeline_state`), in one transaction. 4. `publish_staging`: rebuild that source's production staging, then emit its asset `warehouse_staging_<source>` |
| `dbt_marts` | when any source's asset updates | `build_marts`: seeds, intermediate models, marts (incl. the findings' claim guards) and the run-triage views |

Every task runs through `ingest/run_step.py`, which streams the output, records the
step and dbt's results in `ops_run_steps` / `ops_dbt_results`, and labels any failure
with a cause from fixed rules (`ingest/triage.py`): `skipped_unchanged`,
`source_changed_format`, `source_unavailable`, `stale_data`, `finding_broken`,
`data_quality`, `our_setup` or `unknown`.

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

The DAGs are created paused. Unpause them in the UI to let the schedules run.

`make airflow-smoke` (also run in CI) first runs `owid_co2` and `worldbank` on their
samples (gate passes, promoted), then checks six things:
1. `owid_energy` loads the sample into the candidate, the gate passes, and it's promoted.
2. `dbt_marts` builds and its tests pass.
3. Running `owid_energy` again on the same file loads nothing ("nothing to load"),
   emits no asset event, and triage records it as `skipped_unchanged`.
4. On a copy with a 140% share and a negative carbon intensity, the gate fails,
   nothing is promoted, no asset event is emitted, `raw_energy` and the marts keep
   their previous values, and triage labels the step `data_quality`.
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
ingest/          load_sources.py (all sources), common.py (download/load helpers), owid_energy.py,
                 owid_co2.py, worldbank.py, run_step.py + triage.py (run triage), briefings.py
tests/           pytest + fixtures/ (samples of real data) + dags/ (Airflow DAG tests)
scripts/         check_gate_blocks_bad_data.sh, airflow_local.sh
docs/changes/    notes on upstream changes (OWID file switch)
dbt/models/      staging/<source>/, intermediate/ (country list, series, trend fits),
                 marts/ (energy marts, mart_fastest_cutters, mart_decoupling, findings), ops/ (triage views)
dbt/seeds/       t_critical_95.csv (t-distribution critical values for the 95% intervals)
dbt/tests/       generic/value_between.sql + singular/ tests (incl. claim guards)
dashboard/       build_dashboard.py (Metabase API), hero_chart.py (PNG)
orchestration/   airflow/dags/ (source_dags.py: one DAG per source, dbt_marts, pipeline_config) + airflow/Dockerfile
docs/alternatives/dagster/   earlier Dagster version (not deployed)
.github/         ci + scheduled refresh
docker-compose.yml, requirements.txt, Makefile
```

## Data

All data is real and public. Nothing is synthetic. Sources and licences:

| Source | What | Licence |
|---|---|---|
| [OWID energy](https://github.com/owid/energy-data) (catalog file) | energy mix, electricity, carbon intensity | CC BY 4.0 (third-party series keep their licences) |
| [OWID CO₂](https://github.com/owid/co2-data) (catalog file, Global Carbon Budget 2026 release) | fossil CO₂, territorial and consumption-based | CC BY 4.0 (third-party series keep their licences) |
| [World Bank WDI](https://data.worldbank.org) (API: `SP.POP.TOTL`, `NY.GDP.MKTP.PP.KD`) | population, GDP (PPP, constant 2021 international $) | CC BY 4.0 with the [World Bank dataset terms](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets) |
| NASA GISS [GISTEMP v4](https://data.giss.nasa.gov/gistemp/) (`GLB.Ts+dSST.csv`) | global mean surface temperature anomaly | No formal licence found; credited as NASA GISS requests: GISTEMP Team, 2026: GISS Surface Temperature Analysis (GISTEMP), version 4, NASA Goddard Institute for Space Studies, accessed 2026-12-01; Lenssen et al. 2024, doi:10.1029/2023JD040179. Shifted by us from 1951–1980 to the 1880–1900 average |
| NOAA CPC [Relative Oceanic Niño Index (RONI)](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/) | El Niño / La Niña index, 3-month seasons | Public domain ([weather.gov/disclaimer](https://www.weather.gov/disclaimer)); latest 2 seasons provisional |
| [Ember – Yearly Electricity Data](https://ember-energy.org/data/) (bulk CSV, release of 17 Nov 2026) | electricity generation, lifecycle power-sector emissions and intensity (gCO₂e/kWh) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); filtered, aggregated and trend-fitted by this project |

CI runs on small samples cut from these files, unchanged (`tests/fixtures/README.md`).
One test makes a copy of sample rows and breaks two values on purpose (a 140% share,
a negative carbon intensity) to prove the quality gate blocks bad data; that copy
exists only inside the test.

Energy country-year figures come from [Our World in Data's energy dataset](https://github.com/owid/energy-data) (catalog file `https://catalog.ourworldindata.org/energy/owid_energy/owid_energy.csv`), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Our World in Data. That license covers the data; the Apache license below covers this repository's code.

In November 2026 the pipeline switched from OWID's legacy CSV (no longer updated) to
the catalog file. The catalog file measures primary energy differently (physical
energy content instead of the substitution method), so renewables shares are lower
than before and the leaderboard order changed. See
[docs/changes/owid-catalog-migration.md](docs/changes/owid-catalog-migration.md)
for before/after numbers.

## Roadmap

Planned, **not built yet**:

1. A public static dashboard on GitHub Pages, built only when every test passes,
   including the Data health and run-triage page.

## License

Apache License 2.0. Copyright 2026 Angelina Lok. See [LICENSE](LICENSE).
