"""
Build the intermediate models, marts (incl. the findings' claim guards) and the
run-triage views, triggered when ANY source passes its gate and is promoted
(asset event). A failing claim guard fails this task: a person rewrites or retires
the finding, and nothing downstream (the future site) updates.
"""
from __future__ import annotations

from datetime import datetime
from functools import reduce
from operator import or_

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

from pipeline_config import DBT_BIN, DBT_COMMON, GATE_ARGS, REPO, STAGED_ASSETS, WAREHOUSE_POOL, step_command

SELECT = "path:seeds path:models/intermediate path:models/marts path:models/ops"

with DAG(
    dag_id="dbt_marts",
    description="Build intermediate + marts + ops views after any source passes its quality gate",
    schedule=reduce(or_, STAGED_ASSETS.values()),
    start_date=datetime(2026, 11, 1),
    catchup=False,
    max_active_runs=1,
    tags=["dbt", "marts"],
    doc_md=__doc__,
) as dag:
    BashOperator(
        task_id="build_marts",
        bash_command=step_command("marts", "build_marts",
                                  f"{DBT_BIN} build --select {SELECT} {DBT_COMMON}",
                                  cwd="dbt", dbt=True),
        cwd=str(REPO),
        append_env=True,
        pool=WAREHOUSE_POOL,
        **GATE_ARGS,
    )
