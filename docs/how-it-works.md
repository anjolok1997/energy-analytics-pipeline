# How it works

[← Back to README](../README.md)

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
    GA[GitHub Actions: CI on every PR;<br/>site build, published to GitHub Pages<br/>from main weekly and on merge] -.-> SITE
```

**The reliability story**, each part tested in CI:

- **Nothing unchecked reaches the dashboard.** Every new file lands in a *candidate*
  table and is tested in its own schema. Only a file that passes is promoted.
- **A bad file fails visibly, every run.** "Unchanged" means "the same file as the last
  one that passed". A file that failed is re-tested and fails again; it isn't skipped as
  green.
- **Proven with deliberate failures.** CI feeds in a copy of real data with a 140%
  renewables share and a negative carbon intensity, on DuckDB and Postgres, and checks that
  the build fails and the dashboard tables aren't built. The site build repeats this and checks
  that run triage records the failure as `data_quality`; the result stays in the build log,
  not on the public site.
- **Findings are tested claims.** Each finding sentence is a fixed template filled from
  the data. A dbt test per finding fails the build if the claim stops being true.
- **Numbers can't drift unseen.** The build also compares every finding's numbers with
  the values a person last reviewed (`dbt/seeds/reviewed_findings.csv`) and fails if one
  has moved, until someone re-reads the wording and updates the file.
- **One unreachable source doesn't stop the site.** The site build keeps the source files
  of its last successful run. If a download fails after retries, it uses that last good
  copy, and the Overview and Data health pages show a "stale" flag with the copy's date.
  With no earlier copy, the build fails as before. Airflow runs don't fall back: their
  steps fail and retry.
- **Run triage.** Every pipeline step records its result. Fixed rules label each failure
  (`data_quality`, `source_unavailable`, `source_changed_format`, `stale_data`,
  `finding_broken`, `our_setup`, `skipped_unchanged`, `unknown`) with a next step.
- **Honest freshness.** The Data health page shows, per source, its latest data year and
  the date of the source file, and whether this build passed its data tests. Run history
  and failure details stay in the build log and the warehouse, not on the public site. A weekly run of a yearly dataset doesn't make the data newer.

## CI jobs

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
