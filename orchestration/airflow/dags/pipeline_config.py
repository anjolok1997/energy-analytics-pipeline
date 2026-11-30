"""
Shared settings for the DAGs. Kept free of pipeline imports on purpose: Airflow and
the pipeline run in separate Python environments (Airflow pins SQLAlchemy 2.0, the
pipeline uses 2.1), so every pipeline step runs as a subprocess with PIPELINE_PYTHON.

Environment variables (defaults suit a local checkout):
  PIPELINE_REPO     repo root                       (default: three levels above this file)
  PIPELINE_PYTHON   python of the pipeline env      (default: python)
  DBT_BIN           dbt executable of that env      (default: dbt)
  DBT_TARGET        dbt target: dev=DuckDB, prod=Postgres (default: dev)
  DBT_VARS          extra --vars for dbt, YAML      (default: {})
  OWID_ENERGY_FILE  load this local CSV instead of downloading (CI uses the sample)
  WAREHOUSE_URL     SQLAlchemy URL of the warehouse (default: DuckDB file in the repo)
"""
from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from airflow.sdk import Asset

REPO = Path(os.environ.get("PIPELINE_REPO", Path(__file__).resolve().parents[3]))
DBT_DIR = REPO / "dbt"
PIPELINE_PYTHON = os.environ.get("PIPELINE_PYTHON", "python")
DBT_BIN = os.environ.get("DBT_BIN", "dbt")
DBT_TARGET = os.environ.get("DBT_TARGET", "dev")
DBT_VARS = os.environ.get("DBT_VARS", "{}")

# DuckDB allows one writer at a time. Every task that writes to the warehouse
# (loads and dbt builds) takes a slot in this 1-slot pool, so they never overlap,
# even across DAGs. Created by scripts/airflow_local.sh and the compose init.
WAREHOUSE_POOL = "warehouse_writer"

# Exit code ingest/load_energy_data.py --skip-if-unchanged returns when the
# warehouse already holds the exact same source file.
UNCHANGED_EXIT_CODE = 99

# Emitted only when a source's staging models AND their tests pass. The marts DAG
# is scheduled on these, so failed tests never reach the marts.
OWID_ENERGY_STAGED = Asset("warehouse_staging_owid_energy")



def dbt_args(**extra_vars: str) -> str:
    """Common dbt CLI args, with DBT_VARS plus any extra vars merged into one --vars."""
    parts = [DBT_VARS.strip()[1:-1].strip()] if DBT_VARS.strip() not in ("", "{}") else []
    parts += [f"{k}: {v}" for k, v in extra_vars.items()]
    return f"--profiles-dir . --target {DBT_TARGET} --vars '{{{', '.join(parts)}}}'"


DBT_COMMON = dbt_args()

# The quality gate tests each new file in its own schema, reading the candidate
# table, so the production staging view and marts never see an unchecked file.
GATE_SCHEMA = "gate_owid_energy"

EXTRACT_RETRY_ARGS = {
    # Downloads can fail transiently (timeouts, 429s, 5xx). common.fetch already
    # retries each request 4 times; these are task-level retries on top.
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(minutes=30),
    "execution_timeout": timedelta(minutes=20),
}

# dbt test failures are data problems, not transient ones: retrying won't fix
# them, and a retry would only delay the alert. So quality gates don't retry.
GATE_ARGS = {"retries": 0, "execution_timeout": timedelta(minutes=30)}
