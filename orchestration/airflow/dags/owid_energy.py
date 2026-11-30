"""
OWID energy, gated so that only tested data reaches production:

1. extract_load   download (retries, ETag) and load into raw_energy__candidate.
                  Skipped (exit 99) only if this exact file (sha256) is the last one
                  that PASSED the gate. A file that failed is re-checked, and fails
                  again visibly, on every run until upstream changes it.
2. quality_gate   dbt source freshness + staging models and tests against the
                  candidate, built in their own schema (gate_owid_energy).
3. promote        only if the gate passed: copy the candidate into raw_energy and
                  record its sha256 as passed (one transaction).
4. publish_staging rebuild production staging on the promoted data, then emit the
                  OWID_ENERGY_STAGED asset, which triggers dbt_marts.

If the gate fails, raw_energy, the production staging view and the marts all keep
the last data that passed, and the run is red.

Runs weekly. OWID publishes this dataset about once a year, so most weeks the
file is the one that already passed and the run is skipped.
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
    GATE_SCHEMA,
    OWID_ENERGY_STAGED,
    PIPELINE_PYTHON,
    REPO,
    UNCHANGED_EXIT_CODE,
    WAREHOUSE_POOL,
    dbt_args,
)

GATE_DBT = dbt_args(raw_energy_table="raw_energy__candidate")

with DAG(
    dag_id="owid_energy",
    description="OWID energy: download to a candidate table, dbt gate, promote only if it passes",
    schedule="@weekly",
    start_date=datetime(2026, 11, 1),
    catchup=False,
    max_active_runs=1,
    tags=["source", "owid", "energy"],
    doc_md=__doc__,
) as dag:
    extract_load = BashOperator(
        task_id="extract_load",
        doc_md="Download and load into `raw_energy__candidate`. Exit 99 = this file already passed.",
        bash_command=f"{PIPELINE_PYTHON} ingest/load_energy_data.py --candidate --skip-if-unchanged",
        cwd=str(REPO),
        append_env=True,
        skip_on_exit_code=UNCHANGED_EXIT_CODE,
        pool=WAREHOUSE_POOL,
        **EXTRACT_RETRY_ARGS,
    )

    quality_gate = BashOperator(
        task_id="quality_gate",
        doc_md=(
            "dbt source freshness + staging models and all their tests against the candidate, "
            f"in schema `{GATE_SCHEMA}`. A failure stops the run before anything is promoted."
        ),
        bash_command=(
            f"{DBT_BIN} source freshness {GATE_DBT} && "
            f"{DBT_BIN} build --select staging {GATE_DBT}"
        ),
        cwd=str(DBT_DIR),
        env={"DBT_SCHEMA": GATE_SCHEMA},
        append_env=True,
        pool=WAREHOUSE_POOL,
        **GATE_ARGS,
    )

    promote = BashOperator(
        task_id="promote",
        doc_md="Copy the tested candidate into `raw_energy` and record its sha256 as passed.",
        bash_command=f"{PIPELINE_PYTHON} ingest/load_energy_data.py --promote",
        cwd=str(REPO),
        append_env=True,
        pool=WAREHOUSE_POOL,
        **GATE_ARGS,
    )

    publish_staging = BashOperator(
        task_id="publish_staging",
        doc_md="Rebuild production staging (and its tests) on the promoted data; emits the asset.",
        bash_command=f"{DBT_BIN} build --select staging {DBT_COMMON}",
        cwd=str(DBT_DIR),
        append_env=True,
        pool=WAREHOUSE_POOL,
        outlets=[OWID_ENERGY_STAGED],
        **GATE_ARGS,
    )

    extract_load >> quality_gate >> promote >> publish_staging
