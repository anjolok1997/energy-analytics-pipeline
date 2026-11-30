"""DAG integrity tests. Run in the Airflow environment (skipped in the pipeline env).

    AIRFLOW_HOME=... python -m pytest tests/dags
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("airflow")

from airflow.dag_processing.dagbag import DagBag  # noqa: E402

DAGS = Path(__file__).resolve().parents[2] / "orchestration" / "airflow" / "dags"


@pytest.fixture(scope="module")
def dagbag():
    # Airflow puts the DAGs folder on sys.path when it runs (so the DAGs can import
    # pipeline_config); a bare DagBag in a test doesn't, so do the same here.
    sys.path.insert(0, str(DAGS))
    return DagBag(dag_folder=str(DAGS))


def test_no_import_errors(dagbag):
    assert dagbag.import_errors == {}


def test_expected_dags(dagbag):
    assert set(dagbag.dag_ids) == {"owid_energy", "dbt_marts"}


@pytest.mark.parametrize("dag_id", ["owid_energy", "dbt_marts"])
def test_dag_settings(dagbag, dag_id):
    dag = dagbag.get_dag(dag_id)
    assert dag.catchup is False
    assert dag.max_active_runs == 1
    assert dag.tags


def test_every_task_uses_the_single_writer_pool(dagbag):
    for dag_id in dagbag.dag_ids:
        for task in dagbag.get_dag(dag_id).tasks:
            assert task.pool == "warehouse_writer", f"{dag_id}.{task.task_id}"


def test_extract_retries_and_skips_unchanged(dagbag):
    task = dagbag.get_dag("owid_energy").get_task("extract_load")
    assert task.retries == 3
    assert task.retry_exponential_backoff
    assert 99 in (task.skip_on_exit_code if isinstance(task.skip_on_exit_code, list | tuple | set)
                  else [task.skip_on_exit_code])
    assert "--skip-if-unchanged" in task.bash_command


def test_quality_gate_blocks_downstream(dagbag):
    dag = dagbag.get_dag("owid_energy")
    order = ["extract_load", "quality_gate", "promote", "publish_staging"]
    for up, down in zip(order, order[1:], strict=False):
        assert dag.get_task(down).upstream_task_ids == {up}
    extract = dag.get_task("extract_load")
    assert "--candidate" in extract.bash_command  # new files never go straight to raw_energy
    gate = dag.get_task("quality_gate")
    assert gate.retries == 0  # test failures are data problems, not transient
    assert "build --select staging" in gate.bash_command
    assert "source freshness" in gate.bash_command
    assert "raw_energy_table: raw_energy__candidate" in gate.bash_command
    assert gate.env["DBT_SCHEMA"] == "gate_owid_energy"  # isolated from production models
    assert not gate.outlets  # the gate alone never triggers the marts
    assert "--promote" in dag.get_task("promote").bash_command
    publish = dag.get_task("publish_staging")
    assert [a.name for a in publish.outlets] == ["warehouse_staging_owid_energy"]


def test_marts_run_only_on_the_gate_asset(dagbag):
    dag = dagbag.get_dag("dbt_marts")
    assets = {a.name for a in dag.timetable.asset_condition.iter_assets().values()} \
        if hasattr(dag.timetable.asset_condition, "iter_assets") else set()
    assert "warehouse_staging_owid_energy" in (assets or str(dag.timetable.asset_condition))
    assert "build --select marts" in dag.get_task("build_marts").bash_command
