"""
Dagster version of the same two steps (ingest, then dbt build). Kept as the
previous approach for comparison; the project now uses Apache Airflow
(orchestration/airflow/). Reference only:
not deployed and not tested in CI. The repo has no scheduled runner today; the
refresh is the manual GitHub Actions workflow in
.github/workflows/scheduled_refresh.yml. The weekly schedule below only applies if
you run Dagster yourself:

    pip install dagster dagster-webserver dagster-dbt
    dagster dev -f docs/alternatives/dagster/definitions.py
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from dagster import (
    AssetExecutionContext,
    Definitions,
    ScheduleDefinition,
    asset,
    define_asset_job,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DBT_DIR = PROJECT_ROOT / "dbt"


@asset(compute_kind="python")
def raw_energy(context: AssetExecutionContext) -> None:
    """Run the ingestion script that lands raw_energy."""
    context.log.info("Running OWID energy ingestion")
    subprocess.run(
        ["python", str(PROJECT_ROOT / "ingest" / "load_energy_data.py")],
        check=True,
    )


@asset(deps=[raw_energy], compute_kind="dbt")
def dbt_models(context: AssetExecutionContext) -> None:
    """Build the dbt staging and mart models."""
    context.log.info("Running dbt build")
    subprocess.run(
        ["dbt", "build", "--profiles-dir", "."],
        cwd=str(DBT_DIR),
        check=True,
    )


refresh_job = define_asset_job("weekly_refresh", selection="*")

weekly_schedule = ScheduleDefinition(
    job=refresh_job,
    cron_schedule="0 6 * * 1",  # Mondays 06:00
)

defs = Definitions(
    assets=[raw_energy, dbt_models],
    jobs=[refresh_job],
    schedules=[weekly_schedule],
)
