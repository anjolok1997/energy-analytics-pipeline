# Decoupling Watch

**Are countries growing their economies while cutting CO₂? Who is cutting fastest, how
clean is their power, and who emits more than their share?**

An energy, carbon and climate dashboard built on a tested data pipeline. It uses six real,
public sources (Our World in Data, the Global Carbon Project, the World Bank, Ember, NASA,
NOAA), runs them through Airflow and dbt, and builds a 10-page static site. Every number
comes from a table that passed its tests. Every headline finding has a test that fails the
build if the data stops supporting it.

![Decoupling Watch, Overview page](docs/screenshots/index.png)

_Screenshot of the site built locally from the live data on 1 Dec 2026. The site isn't
published yet; see [What's real today](#whats-real-today)._

## What the data shows

Eight findings, computed from the full live data (built 1 Dec 2026). Fossil CO₂ (fossil
fuels + cement), excluding land use; GDP is World Bank PPP, constant 2021 $. Trends are
log-linear fits over all years in the window, with a ±0.5 %/yr "flat" band.

| # | Finding | Value |
|---|---|---|
| F1 | **Counting trade shrinks decoupling.** Among the 115 countries with both production- and consumption-based CO₂ data, those that decoupled absolutely over 2010–2024 emitted 23.6% of the group's production-based CO₂; on a consumption basis, 15.7% | 23.6% → 15.7% |
| F2 | **Trade changes who counts as decoupled.** 11 of the 32 countries that decoupled absolutely on a production basis didn't on a consumption basis (6 moved to *flat emissions*, 2 to *relative*, 3 to *coupled*); 6 went the other way | 11 of 32 |
| F3 | **% leaders aren't tonnage leaders.** The 10 fastest CO₂ cutters in %/yr and the 10 biggest cutters in tonnes (2010–2025) share only 4 countries | 4 of 10 |
| F4 | **Hardly anyone cuts at the 1.5 °C pace.** Only 1 of 159 countries (Estonia, −6.4 %/yr) cut CO₂ as fast as the global average 1.5 °C pathway (about −5.8 %/yr; our arithmetic from the IPCC's 48% cut). A global average, not a national fair share | 1 of 159 |
| F5 | **The world's power got cleaner, but emitted more.** Power-sector carbon intensity barely changed in 2010–2015 (−0.4 %/yr), then fell 1.4 %/yr in 2015–2025, while power-sector emissions still rose 1.4 %/yr | −1.4 %/yr |
| F6 | **Cleaner grids, rising emissions.** In 23 of 126 countries generating ≥ 5 TWh (19 statistically clear), electricity got cleaner per kWh over 2010–2025 while power-sector emissions rose | 23 of 126 |
| F7 | **Above-share emitters.** Countries whose share of world CO₂ exceeds their share of people hold 36% of people and emit 75% of fossil CO₂ (production, 2025) | 36% → 75% |
| F8 | **The warmest years are all recent.** In NASA GISTEMP, the 11 warmest years since 1880 are all 2015 or later; 2025 was 1.41 °C above the 1880–1900 average (our rebasing). Context, not cause | 11 of 11 |

Methods, definitions and caveats are on the site's Methods page and in
[docs/changes/](docs/changes/).

## How it works

```mermaid
flowchart LR
    subgraph SRC["Public sources"]
        S1[OWID energy]; S2[OWID CO₂ / GCB]; S3[World Bank API]; S4[Ember]; S5[NASA GISTEMP]; S6[NOAA RONI]
    end
    subgraph AF["Airflow 3 (local only): one DAG per source"]
        X[extract_load<br/>retries, sha256,<br/>skip if already passed] --> C[(candidate table)]
        C --> G[quality_gate<br/>dbt freshness + staging tests<br/>in its own schema]
        G -->|pass| P[promote → raw table]
        P --> PS[publish_staging<br/>→ asset event]
    end
    SRC --> X
    PS --> M[dbt_marts DAG<br/>trends, Q1–Q5 marts,<br/>findings + claim guards]
    M --> W[(DuckDB / Postgres)]
    X & G & P & PS & M -.->|every step| T[run triage:<br/>ops_run_steps]
    W --> SITE[Decoupling Watch site<br/>Observable Framework]
    T --> SITE
    GA[GitHub Actions: CI on every PR,<br/>site build + preview artifact] -.-> SITE
```

**The reliability story**, each part tested in CI:

- **Nothing unchecked reaches the dashboard.** Every new file lands in a *candidate*
  table and is tested in its own schema. Only a file that passes is promoted.
- **A bad file fails visibly, every run.** "Unchanged" means "the same file as the last
  one that passed". A file that failed is re-tested and fails again; it isn't skipped as
  green. (A mock hiring-manager review found the earlier version skipped it; the fix came
  with a "fail, then re-run" test.)
- **Proven with deliberate failures.** CI feeds in a copy of real data with a 140%
  renewables share and a negative carbon intensity, on DuckDB and Postgres, and checks that
  the build fails and the dashboard tables aren't built. The site build repeats this, and
  the Data health page shows the failed check in plain words.
- **Findings are tested claims.** Each finding sentence is a fixed template filled from
  the data. A dbt test per finding fails the build if the claim stops being true.
- **Run triage.** Every pipeline step records its result. Fixed rules label each failure
  (`data_quality`, `source_unavailable`, `source_changed_format`, `stale_data`,
  `finding_broken`, `our_setup`, `skipped_unchanged`, `unknown`) with a next step.
- **Honest freshness.** Per source: when we last checked it, when the source last changed,
  and its latest data year. A weekly run of a yearly dataset doesn't make the data newer.

## What's real today

| Part | Status |
|---|---|
| Sources | **Six real, public sources, loaded in CI:** OWID energy, OWID CO₂ (Global Carbon Budget release), World Bank population and GDP, Ember yearly electricity data, NASA GISS GISTEMP v4, NOAA CPC RONI. Downloads retry, skip unchanged files, record a sha256 per load, and fail loudly if upstream renames columns. Nothing synthetic |
| dbt models | **25 models, built in CI on DuckDB and Postgres** from samples cut from the real files (`tests/fixtures/`), plus a CI job on the full live data. Staging per source → trend fits → Q1–Q5 marts → findings → run-triage views |
| dbt tests | **132 tests (one warning-only) + source freshness, run in CI**: keys, joins, value ranges, shares adding up, row-count floors, data freshness, one decoupling group per country, every n/a with a reason, known country gaps (Kosovo, Taiwan, Venezuela), the 1880–1900 temperature baseline, and 9 claim guards for the 8 findings |
| Claim guards | **Run on the full live data**: in CI's `live-smoke` job (non-blocking, so an upstream outage doesn't block PRs) and in the site build, where a failure stops publishing. Switched off on the small CI samples, where the findings mean nothing |
| Python tests | **40 pytest tests, run in CI**, no network: downloads, retries, skip-only-after-a-pass, fail-then-re-run, candidate/promote, schema drift, each source's parser, run-triage rules and recording |
| Airflow | **Local only: nothing runs on a schedule unless you start it on your machine.** Seven DAGs (one per source + `dbt_marts`). **Tested in CI:** 17 DAG integrity tests, plus a smoke run of every DAG with `airflow dags test` on the samples (load, marts, skip, bad data blocked, fail-then-re-run, fixed file promoted, triage labels) |
| Decoupling Watch site | **Built, not published.** 10 pages (Overview, Findings, Decoupling, Fastest cutters, Power, Fairness, Climate context, Country, Methods & caveats, Data health). `make site` builds it from live data; CI builds it from the samples on every PR |
| Site publishing | **Workflow ready, switched off.** `site.yml` builds the site and dbt docs on every PR, merge and weekly run and uploads a `site-preview` artifact. It deploys to GitHub Pages only when the repo variable `PUBLISH_SITE` is `true`, which the owner sets after approving a preview |
| dbt docs | **Published** to GitHub Pages from `main` (`dbt-docs.yml`), until site publishing is switched on; then they move to `/dbt-docs/` |
| Climate context page | **Hand-checked facts**, not pipeline data, checked by hand against primary sources on 30 Nov 2026, in a visibly separate box. They go out of date and are re-checked monthly |
| Metabase | **Local only** (`make dashboard`, Docker). An earlier dashboard, kept for local exploration; the site replaces it. Its old screenshots were removed because they showed figures from OWID's retired file |
| Country briefings (`ingest/briefings.py`) | **Being retired.** Template text, no AI by default; not used on the site |
| Hosted / "live" deployment | **None.** Rebuilt when sources update, not live |

## Run it

No credentials, no Docker needed for the core path.

```bash
pip install -r requirements.txt
python ingest/load_sources.py                     # all six sources -> warehouse.duckdb
cd dbt && dbt build --profiles-dir . && cd ..     # 25 models + 132 tests, incl. claim guards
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

## CI

`.github/workflows/ci.yml` on every pull request and push to `main`:

| Job | What it does |
|---|---|
| `lint-and-unit` | ruff + pytest |
| `dbt-duckdb` | load the six samples → `dbt build` → source freshness → bad-data gate check |
| `dbt-postgres` | the same on a Postgres 16 service container, incl. the gate check |
| `airflow` | both virtualenvs, DAG integrity tests, smoke run of every DAG |
| `site` | builds the whole site from the samples, incl. the deliberate failed check |
| `live-smoke` | all six live sources with the claim guards (non-blocking) |

`site.yml` builds the site from live data (see above). CI installs exact versions from
`requirements-ci.txt`; actions are pinned to commit SHAs.

## Data and licences

All data is real and public; credits and licences are in [ATTRIBUTION.md](ATTRIBUTION.md).
The Apache-2.0 licence covers this repository's code, not the data.

CI runs on small samples cut from the published files, unchanged
([tests/fixtures/README.md](tests/fixtures/README.md)). One test copies sample rows and
breaks two values on purpose to prove the quality gate blocks bad data; that copy exists
only inside the test and the build's deliberate check.

**Known data notes**
- OWID's 2026 energy method change lowers renewables shares; before/after numbers in
  [docs/changes/owid-catalog-migration.md](docs/changes/owid-catalog-migration.md).
- Ember revised recent years in its 17 Nov 2026 release (e.g. Pakistan's 2024 power
  intensity 374 → 334 g/kWh), which raised F6 from 15 to 23 countries versus the
  September data.
- Kosovo has no ISO code in OWID's files; it's mapped to the World Bank's `XKX`. Taiwan
  (not in the World Bank list) and Venezuela (no World Bank PPP GDP) show as n/a, with
  the reason, wherever GDP is needed.

## How I built this with AI

This project was built with AI coding agents (OpenBot, running Claude) working as a small
team: a product manager, a data engineer, a climate researcher, an analyst reviewer and a
mock hiring manager. Every change came in as a pull request with CI. These are real
catches from the process, each now covered by a test, a rule or a note:

- **An AI-written sentence mixed two measures.** A generated briefing said China used
  10,564 TWh of electricity "(88% still fossil)", but 88% was the fossil share of *all
  energy*; for electricity it's 58%. Briefings were dropped from the site, and finding
  sentences now quote only figures from the tested tables.
- **A plausible explanation was wrong.** The first note on OWID's method change said
  "hydro countries move up". The researcher's review recomputed it per fuel: falling hydro
  simply costs fewer points, and geothermal and biomass weigh relatively more. The
  data-engineer agent also caught its own wrong footnote by checking that the fuel columns
  add up exactly.
- **A green run that hid a failure.** A mock hiring-manager review, reading the code,
  suspected that a file which failed the quality gate would be skipped as "unchanged" the
  next week. Reproduced: yes, and the raw table still held the bad rows. Fixed with
  candidate → gate → promote and a fail-then-re-run test.
- **A new check found an old bug.** Adding the bad-data check to Postgres showed that
  reloading a raw table failed once dbt had built a view on it. It had been on `main` since
  the start and had never been reloaded in CI.
- **Silent gaps.** Kosovo was dropped because OWID gives it no ISO code. A tiny all-hydro
  grid shows 100.28% clean power from rounding. Kuwait's 1991 oil-well fires broke a
  "CO₂ per person ≤ 100 t" test that looked safe. Each is now handled and documented.
- **Revisions change findings.** Ember's November release moved F6 from 15 to 23
  countries; the claim still holds, and the difference is recorded rather than hidden.
- **Process.** A pull request was merged while its CI was still running; the follow-up
  fix came as its own PR. Auto-merge stays off.

## Layout

```
ingest/            load_sources.py, one module per source, common.py (download/load/promote),
                   run_step.py + triage.py (run triage), briefings.py (being retired)
dbt/models/        staging/<source>/, intermediate/ (country list, series, trend fits),
                   marts/ (Q1–Q5, findings), ops/ (run-triage views)
dbt/tests/         generic/value_between.sql + singular tests incl. claim guards
dbt/seeds/         t_critical_95.csv (t critical values for the 95% intervals)
orchestration/     airflow/dags/ (source_dags.py, dbt_marts.py, pipeline_config.py) + Dockerfile
site/              Observable Framework site: src/*.md pages, src/data/*.json.py loaders
scripts/           build_site.sh, serve_site.py, airflow_local.sh, gate checks
tests/             pytest, fixtures/ (samples of real data), dags/ (Airflow DAG tests)
docs/              changes/ (upstream changes), screenshots/, alternatives/dagster/ (earlier approach)
dashboard/         Metabase provisioning (local), hero chart
```

## Roadmap

Planned, not built:
1. Publish the site on GitHub Pages, after the owner approves a preview.
2. A Scope 1–2 carbon-accounting example on real public site-level data (UK public
   building energy certificates, EU ETS verified emissions), with licences checked.
3. Per-chart CSV downloads.

## License

Code: Apache License 2.0. Copyright 2026 Angelina Lok. See [LICENSE](LICENSE).
Data: each source keeps its own terms; see [ATTRIBUTION.md](ATTRIBUTION.md).
