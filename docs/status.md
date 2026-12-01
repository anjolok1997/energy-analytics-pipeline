# What's real today

[← Back to README](../README.md)

What is tested, what is local only, what is published, and what is planned.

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

## Planned, not built

1. Publish the site on GitHub Pages, after the owner approves a preview.
2. A Scope 1–2 carbon-accounting example on real public site-level data (UK public
   building energy certificates, EU ETS verified emissions), with licences checked.
3. Per-chart CSV downloads.
