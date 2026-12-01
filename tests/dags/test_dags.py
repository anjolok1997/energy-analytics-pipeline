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
SOURCES = {"owid_energy": "raw_energy", "owid_co2": "raw_owid_co2", "worldbank": "raw_worldbank", "ember": "raw_ember", "gistemp": "raw_gistemp", "noaa_roni": "raw_noaa_roni"}


@pytest.fixture(scope="module")
def dagbag():
    # Airflow puts the DAGs folder on sys.path when it runs (so the DAGs can import
    # pipeline_config); a bare DagBag in a test doesn't, so do the same here.
    sys.path.insert(0, str(DAGS))
    return DagBag(dag_folder=str(DAGS))


def test_no_import_errors(dagbag):
    assert dagbag.import_errors == {}


def test_expected_dags(dagbag):
    assert set(dagbag.dag_ids) == {*SOURCES, "dbt_marts"}


@pytest.mark.parametrize("dag_id", [*SOURCES, "dbt_marts"])
def test_dag_settings(dagbag, dag_id):
    dag = dagbag.get_dag(dag_id)
    assert dag.catchup is False
    assert dag.max_active_runs == 1
    assert dag.tags


def test_every_task_uses_the_single_writer_pool_and_records_triage(dagbag):
    for dag_id in dagbag.dag_ids:
        for task in dagbag.get_dag(dag_id).tasks:
            assert task.pool == "warehouse_writer", f"{dag_id}.{task.task_id}"
            assert "ingest/run_step.py" in task.bash_command, f"{dag_id}.{task.task_id} not recorded"


@pytest.mark.parametrize("source,raw_table", SOURCES.items())
def test_source_dag_is_gated(dagbag, source, raw_table):
    dag = dagbag.get_dag(source)
    order = ["extract_load", "quality_gate", "promote", "publish_staging"]
    for up, down in zip(order, order[1:], strict=False):
        assert dag.get_task(down).upstream_task_ids == {up}

    extract = dag.get_task("extract_load")
    assert extract.retries == 3 and extract.retry_exponential_backoff
    assert 99 in (extract.skip_on_exit_code if isinstance(extract.skip_on_exit_code, list | tuple | set)
                  else [extract.skip_on_exit_code])
    assert f"--source {source} --candidate --skip-if-unchanged" in extract.bash_command

    gate = dag.get_task("quality_gate")
    assert gate.retries == 0  # test failures are data problems, not transient
    assert f"{raw_table}_table: {raw_table}__candidate" in gate.bash_command
    assert f"build --select path:models/staging/{source}" in gate.bash_command
    assert "source freshness" in gate.bash_command
    assert gate.env["DBT_SCHEMA"] == f"gate_{source}"  # isolated from production models
    assert not gate.outlets  # the gate alone never triggers the marts

    assert f"--source {source} --promote" in dag.get_task("promote").bash_command
    publish = dag.get_task("publish_staging")
    assert [a.name for a in publish.outlets] == [f"warehouse_staging_{source}"]


def test_marts_run_on_any_source_asset(dagbag):
    dag = dagbag.get_dag("dbt_marts")
    cond = str(dag.timetable.asset_condition)
    for source in SOURCES:
        assert f"warehouse_staging_{source}" in cond
    cmd = dag.get_task("build_marts").bash_command
    for part in ("path:models/intermediate", "path:models/marts", "path:models/ops", "path:seeds"):
        assert part in cmd
