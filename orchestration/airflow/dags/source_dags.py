"""
One DAG per source, all built the same way, so only tested data reaches production:

1. extract_load    download (retries, ETag) and load into <raw table>__candidate.
                   Skipped (exit 99) only if this exact file (sha256) is the last one
                   that PASSED the gate. A file that failed is re-checked, and fails
                   again visibly, on every run until upstream changes it.
2. quality_gate    dbt source freshness + this source's staging models and tests,
                   against the candidate, built in their own schema (gate_<source>).
                   "Cautious" test selection: tests that also need downstream marts
                   run in dbt_marts, not here.
3. promote         only if the gate passed: copy the candidate into the raw table and
                   record its sha256 as passed (one transaction).
4. publish_staging rebuild this source's production staging on the promoted data, then
                   emit its asset, which triggers dbt_marts.

Every step runs through ingest/run_step.py, which records it in ops_run_steps /
ops_dbt_results and labels the cause of any failure (ingest/triage.py).

If the gate fails, the raw table, production staging and the marts all keep the last
data that passed, and the run is red.
"""
from __future__ import annotations

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

from pipeline_config import (
    DBT_BIN,
    DBT_COMMON,
    EXTRACT_RETRY_ARGS,
    GATE_ARGS,
    PIPELINE_PYTHON,
    REPO,
    SOURCES,
    STAGED_ASSETS,
    UNCHANGED_EXIT_CODE,
    WAREHOUSE_POOL,
    dbt_args,
    gate_schema,
    step_command,
)


def make_source_dag(source: str, schedule: str, raw_table: str) -> DAG:
    staging = f"path:models/staging/{source}"
    gate_dbt = dbt_args(**{f"{raw_table}_table": f"{raw_table}__candidate"})
    loader = f"{PIPELINE_PYTHON} ingest/load_sources.py --source {source}"

    with DAG(
        dag_id=source,
        description=f"{source}: download to a candidate table, dbt gate, promote only if it passes",
        schedule=schedule,
        start_date=datetime(2026, 11, 1),
        catchup=False,
        max_active_runs=1,
        tags=["source", source],
        doc_md=__doc__,
    ) as dag:
        extract_load = BashOperator(
            task_id="extract_load",
            doc_md=f"Download and load into `{raw_table}__candidate`. Exit 99 = this file already passed.",
            bash_command=step_command(source, "extract_load",
                                      f"{loader} --candidate --skip-if-unchanged"),
            cwd=str(REPO), append_env=True,
            skip_on_exit_code=UNCHANGED_EXIT_CODE, pool=WAREHOUSE_POOL,
            **EXTRACT_RETRY_ARGS,
        )
        quality_gate = BashOperator(
            task_id="quality_gate",
            doc_md=f"Freshness + `{staging}` models and tests against the candidate, "
                   f"in schema `{gate_schema(source)}`.",
            bash_command=step_command(
                source, "quality_gate",
                f"{DBT_BIN} source freshness --select source:raw.{raw_table} {gate_dbt}",
                f"{DBT_BIN} build --select {staging} --indirect-selection cautious {gate_dbt}",
                cwd="dbt", dbt=True),
            cwd=str(REPO), env={"DBT_SCHEMA": gate_schema(source)}, append_env=True,
            pool=WAREHOUSE_POOL, **GATE_ARGS,
        )
        promote = BashOperator(
            task_id="promote",
            doc_md=f"Copy the tested candidate into `{raw_table}` and record its sha256 as passed.",
            bash_command=step_command(source, "promote", f"{loader} --promote"),
            cwd=str(REPO), append_env=True, pool=WAREHOUSE_POOL, **GATE_ARGS,
        )
        publish_staging = BashOperator(
            task_id="publish_staging",
            doc_md="Rebuild this source's production staging (and tests); emits the asset.",
            bash_command=step_command(source, "publish_staging",
                                      f"{DBT_BIN} build --select {staging} --indirect-selection cautious {DBT_COMMON}",
                                      cwd="dbt", dbt=True),
            cwd=str(REPO), append_env=True, pool=WAREHOUSE_POOL,
            outlets=[STAGED_ASSETS[source]], **GATE_ARGS,
        )
        extract_load >> quality_gate >> promote >> publish_staging
    return dag


for _name, _cfg in SOURCES.items():
    globals()[_name] = make_source_dag(_name, _cfg["schedule"], _cfg["raw_table"])
