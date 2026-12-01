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
import shlex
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

# Exit code ingest/load_sources.py --skip-if-unchanged returns when the
# warehouse already holds the exact same source file.
UNCHANGED_EXIT_CODE = 99

# One entry per source. Each gets its own DAG (source_dags.py) with the same
# candidate -> gate -> promote -> publish pattern, its own staging folder (so its
# gate tests only its own models) and its own asset.
SOURCES = {
    "owid_energy": {"schedule": "@weekly", "raw_table": "raw_energy"},
    "owid_co2": {"schedule": "@weekly", "raw_table": "raw_owid_co2"},
    "worldbank": {"schedule": "@monthly", "raw_table": "raw_worldbank"},
    "ember": {"schedule": "@weekly", "raw_table": "raw_ember"},
    "gistemp": {"schedule": "@monthly", "raw_table": "raw_gistemp"},
    "noaa_roni": {"schedule": "@monthly", "raw_table": "raw_noaa_roni"},
}

# Emitted only when a source's staging models AND their tests pass on promoted
# data. The marts DAG is scheduled on any of these, so failed tests never reach
# the marts.
STAGED_ASSETS = {name: Asset(f"warehouse_staging_{name}") for name in SOURCES}
OWID_ENERGY_STAGED = STAGED_ASSETS["owid_energy"]



def dbt_args(**extra_vars: str) -> str:
    """Common dbt CLI args, with DBT_VARS plus any extra vars merged into one --vars."""
    parts = [DBT_VARS.strip()[1:-1].strip()] if DBT_VARS.strip() not in ("", "{}") else []
    parts += [f"{k}: {v}" for k, v in extra_vars.items()]
    return f"--profiles-dir . --target {DBT_TARGET} --vars '{{{', '.join(parts)}}}'"


DBT_COMMON = dbt_args()

# The quality gate tests each new file in its own schema, reading the candidate
# table, so the production staging view and marts never see an unchecked file.
GATE_SCHEMA = "gate_owid_energy"


def gate_schema(source: str) -> str:
    return f"gate_{source}"


def step_command(source: str, step: str, *cmds: str, cwd: str = ".", dbt: bool = False) -> str:
    """Wrap commands in ingest/run_step.py, which records the step for run triage
    (ops_run_steps / ops_dbt_results) and passes the exit code through."""
    parts = [PIPELINE_PYTHON, "ingest/run_step.py", "--source", source, "--step", step, "--cwd", cwd]
    if dbt:
        parts += ["--dbt-target", "dbt/target"]
    for cmd in cmds:
        parts += ["--cmd", shlex.quote(cmd)]
    return " ".join(parts)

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
