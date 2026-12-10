# Decoupling Watch

**Are countries growing their economies while cutting CO₂, and who only looks like it once trade is counted?**

**[Open the live dashboard →](https://anjolok1997.github.io/energy-analytics-pipeline/)** · [data documentation (dbt docs)](https://anjolok1997.github.io/energy-analytics-pipeline/dbt-docs/)

An energy and climate dashboard built on a tested data pipeline: six real, public sources → Airflow (run locally) → dbt → a 10-page static site that GitHub Actions rebuilds. Every chart and finding comes from a table that passed its tests; the few hand-checked climate facts on the Climate context page are labelled as such, with their dates. The public site is rebuilt from the sources every week and on every merge to main; if any test fails, nothing is published and the last good version stays up.

![Demo: the world temperature chart replaying from 1950 to 2025, then the Decoupling page with a group of countries picked, the United Kingdom highlighted, and the start year and CO₂ count changed](docs/screenshots/demo.gif)

_Recorded on the live site (Overview, then Decoupling), December 2026; the temperature replay is shown 1.5× faster. [Try it yourself](https://anjolok1997.github.io/energy-analytics-pipeline/)._

## Three things the data shows

- **Cleaner electricity, yet power emissions rising.** In 21 of 126 countries generating at least 5 TWh (17 statistically clear), each kWh got cleaner from 2010 to the latest year (2024 or 2025) while total power-sector emissions rose: generation grew faster than the grid got cleaner. Worldwide, power got cleaner per kWh after 2015, yet power-sector emissions still rose 1.4% a year.
- **Hardly anyone cuts at the 1.5 °C pace.** Only 1 of 159 countries (Estonia) cut CO₂ as fast as the global average 1.5 °C pathway needs (a global average, not a national fair share).
- **Counting trade may shrink decoupling, but it hinges on one country.** Among 115 countries with both measures, those that cut CO₂ while growing emitted 23.6% of the group's CO₂ on a production basis and 15.7% once emissions in imported goods are counted (2010–2024). This is not robust: US consumption-based CO₂ fell 0.48% a year, just short of the 0.5% line; counted as decoupling, the 15.7% becomes 30.9% and the result reverses.

[All 8 findings, with definitions →](docs/findings.md)

## Why the numbers can be trusted

- **Bad data never reaches the dashboard.** New files are tested before they're used; CI proves it by feeding in broken values on DuckDB and Postgres.
- **Findings are tested claims.** Each finding has a test that fails the build if the data stops supporting it.
- **An unreachable source doesn't take the site down.** If one source can't be downloaded during the weekly or merge rebuild, the build reuses the last good copy of that source, and the site shows a "Stale data" notice naming it and the date of that copy. If there is no earlier copy, the build fails and the last published version stays up. Airflow runs and tests never fall back: a failed download fails the step.
- **Failures are explained.** Run triage labels every failed step with its cause and a next step.

[How it works: architecture, quality gate and CI →](docs/how-it-works.md)

## Try it

```bash
pip install -r requirements.txt
python ingest/load_sources.py && (cd dbt && dbt build --profiles-dir .)
make site && make site-preview        # http://localhost:3000
```

No credentials or Docker needed. [More options, Airflow and Postgres →](docs/run-it.md)

## More

| | |
|---|---|
| [Data and licences](docs/data.md) · [ATTRIBUTION.md](ATTRIBUTION.md) | Sources, credits, known data gaps |

**Stack:** Python · Airflow 3 (local) · dbt · DuckDB / Postgres · Observable Framework · GitHub Actions

Built with help from AI coding agents; every change went through a pull request with tests and CI.

Code: Apache 2.0 ([LICENSE](LICENSE)). Data: each source keeps its own terms ([ATTRIBUTION.md](ATTRIBUTION.md)).
