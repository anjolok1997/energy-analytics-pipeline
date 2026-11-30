"""
OWID energy: download → load raw → quality gate (dbt source freshness + staging
models and tests). Emits the OWID_ENERGY_STAGED asset only if every test passes,
which triggers the dbt_marts DAG. A failed test stops here: the marts keep the
last good data.

Runs weekly. OWID publishes this dataset about once a year, so most weeks the
extract task finds the same file (ETag / sha256) and the run is skipped.
"""
from __future__ import annotations

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

from pipeline_config import (
    DBT_BIN,
    DBT_COMMON,
    DBT_DIR,
    EXTRACT_RETRY_ARGS,
    GATE_ARGS,
    OWID_ENERGY_STAGED,
    PIPELINE_PYTHON,
    REPO,
    UNCHANGED_EXIT_CODE,
    WAREHOUSE_POOL,
)

with DAG(
    dag_id="owid_energy",
    description="OWID energy: download, load raw, dbt quality gate on staging",
    schedule="@weekly",
    start_date=datetime(2026, 11, 1),
    catchup=False,
    max_active_runs=1,
    tags=["source", "owid", "energy"],
    doc_md=__doc__,
) as dag:
    extract_load = BashOperator(
        task_id="extract_load",
        doc_md=(
            "Download OWID's catalog energy CSV (retries, ETag), land it with a sha256 "
            "manifest and replace `raw_energy`. Exit 99 = warehouse already has this "
            "exact file, so the task and everything after it are skipped."
        ),
        bash_command=f"{PIPELINE_PYTHON} ingest/load_energy_data.py --skip-if-unchanged",
        cwd=str(REPO),
        append_env=True,
        skip_on_exit_code=UNCHANGED_EXIT_CODE,
        pool=WAREHOUSE_POOL,
        **EXTRACT_RETRY_ARGS,
    )

    quality_gate = BashOperator(
        task_id="quality_gate",
        doc_md=(
            "dbt source freshness, then build the staging models with all their tests "
            "(value ranges, shares add up, row-count floors, data-year freshness). Any "
            "failure fails this task, so no asset event is emitted and the marts don't run."
        ),
        bash_command=(
            f"{DBT_BIN} source freshness {DBT_COMMON} && "
            f"{DBT_BIN} build --select staging {DBT_COMMON}"
        ),
        cwd=str(DBT_DIR),
        append_env=True,
        pool=WAREHOUSE_POOL,
        outlets=[OWID_ENERGY_STAGED],
        **GATE_ARGS,
    )

    extract_load >> quality_gate
