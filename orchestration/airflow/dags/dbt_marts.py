"""
Build the marts and their tests, triggered when a source DAG's quality gate
passes (asset event). Later sources (CO2, World Bank, Ember, GISTEMP) add their
own assets to the schedule, so the marts rebuild once per upstream change.
"""
from __future__ import annotations

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

from pipeline_config import DBT_BIN, DBT_COMMON, DBT_DIR, GATE_ARGS, OWID_ENERGY_STAGED, WAREHOUSE_POOL

with DAG(
    dag_id="dbt_marts",
    description="Build marts + tests after a source passes its quality gate",
    schedule=[OWID_ENERGY_STAGED],
    start_date=datetime(2026, 11, 1),
    catchup=False,
    max_active_runs=1,
    tags=["dbt", "marts"],
    doc_md=__doc__,
) as dag:
    BashOperator(
        task_id="build_marts",
        bash_command=f"{DBT_BIN} build --select marts {DBT_COMMON}",
        cwd=str(DBT_DIR),
        append_env=True,
        pool=WAREHOUSE_POOL,
        **GATE_ARGS,
    )
