# Decoupling Watch

**Are countries growing their economies while cutting CO₂, and who only looks like it once trade is counted?**

An energy and climate dashboard built on a tested data pipeline: six real, public sources → Airflow → dbt → a 10-page static site. Every number comes from a table that passed its tests.

![Decoupling Watch, Overview page](docs/screenshots/index.png)

_Built locally from live data on 1 Dec 2026. Not published yet; see [what's real today](docs/status.md)._

## Three things the data shows

- **Counting trade shrinks decoupling.** Among 115 countries with both measures, those that cut CO₂ while growing emitted 23.6% of the group's CO₂ on a production basis, but only 15.7% once emissions in imported goods are counted (2010–2024).
- **Hardly anyone cuts at the 1.5 °C pace.** Only 1 of 159 countries (Estonia) cut CO₂ as fast as the global average 1.5 °C pathway needs (a global average, not a national fair share).
- **Cleaner power, but more of it.** The world's electricity got cleaner per kWh after 2015, yet power-sector emissions still rose 1.4% a year.

[All 8 findings, with definitions →](docs/findings.md)

## Why the numbers can be trusted

- **Bad data never reaches the dashboard.** New files are tested before they're used; CI proves it by feeding in broken values on DuckDB and Postgres.
- **Findings are tested claims.** Each finding has a test that fails the build if the data stops supporting it.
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
| [What's real today](docs/status.md) | What's tested, local only, published or planned |
| [Data and licences](docs/data.md) · [ATTRIBUTION.md](ATTRIBUTION.md) | Sources, credits, known data gaps |
| [How I built this with AI](docs/built-with-ai.md) | The AI-agent team, and the mistakes it caught |

**Stack:** Python · Airflow 3 (local) · dbt · DuckDB / Postgres · Observable Framework · GitHub Actions

Code: Apache 2.0 ([LICENSE](LICENSE)). Data: each source keeps its own terms ([ATTRIBUTION.md](ATTRIBUTION.md)).
