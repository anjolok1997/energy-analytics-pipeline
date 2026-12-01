"""Run triage: cause rules (ingest/triage.py) and recording (ingest/run_step.py)."""
from __future__ import annotations

import sys

import pytest
import run_step
import triage
from sqlalchemy import create_engine, text

FAILED_TEST = {"unique_id": "test.energy_analytics.value_between_stg_energy_renewables_share_pct__100_01__0.abc",
               "resource_type": "test", "status": "fail", "failures": 1, "message": "Got 1 result"}
FAILED_GUARD = {"unique_id": "test.energy_analytics.assert_finding_f1_trade_shrinks_decoupling",
                "resource_type": "test", "status": "fail", "failures": 1, "message": ""}
STALE = {"unique_id": "source.energy_analytics.raw.raw_owid_co2", "resource_type": "source_freshness",
         "status": "error", "failures": None, "message": "error"}
PASSED = {**FAILED_TEST, "status": "pass", "failures": 0}


@pytest.mark.parametrize("step,code,output,rows,expected", [
    ("extract_load", 0, "", [], "ok"),
    ("extract_load", 99, "nothing to load", [], "skipped_unchanged"),
    ("extract_load", 1, "common.SchemaDriftError: owid_co2: 1 expected column(s) missing", [], "source_changed_format"),
    ("extract_load", 1, "requests.exceptions.ConnectionError: Max retries exceeded", [], "source_unavailable"),
    ("extract_load", 1, "503 Server Error: Service Unavailable", [], "source_unavailable"),
    ("quality_gate", 1, "", [STALE], "stale_data"),
    ("quality_gate", 1, "", [PASSED, FAILED_TEST], "data_quality"),
    ("build_marts", 1, "", [FAILED_GUARD], "finding_broken"),
    ("promote", 1, "IO Error: Could not set lock on file", [], "our_setup"),
    ("promote", 1, "KeyError: something odd", [], "unknown"),
])
def test_classify(step, code, output, rows, expected):
    cause, severity = triage.classify(step, code, output, rows)
    assert cause == expected
    assert severity == ("info" if expected in ("ok", "skipped_unchanged") else "blocking")


def test_failed_checks_names_the_test():
    assert triage.failed_checks([PASSED, FAILED_TEST]) == [
        "value_between_stg_energy_renewables_share_pct__100_01__0"]


def test_run_step_records_a_failed_data_test(tmp_path, monkeypatch):
    """A step whose dbt run reports a failed test is recorded as failed / data_quality,
    with the failing check named, and its exit code passes through."""
    monkeypatch.setenv("WAREHOUSE_URL", f"duckdb:///{tmp_path / 'w.duckdb'}")
    monkeypatch.setenv("AIRFLOW_CTX_DAG_ID", "owid_energy")
    monkeypatch.setenv("AIRFLOW_CTX_DAG_RUN_ID", "manual__test")
    target = tmp_path / "target"
    target.mkdir()
    script = tmp_path / "fake_dbt.py"
    script.write_text(
        "import json, sys\n"
        f"json.dump({{'results': [{FAILED_TEST!r}]}}, open({str(target / 'run_results.json')!r}, 'w'))\n"
        "sys.exit(1)\n"
    )
    fake_dbt = f"{sys.executable} {script}"
    code = run_step.main(["--source", "owid_energy", "--step", "quality_gate",
                          "--dbt-target", str(target), "--cmd", fake_dbt])
    assert code == 1

    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    with engine.connect() as conn:
        row = conn.execute(text("select run_id, status, cause, severity, failed_checks from ops_run_steps")).one()
        n_dbt = conn.execute(text("select count(*) from ops_dbt_results where status = 'fail'")).scalar()
    assert row == ("manual__test", "failed", "data_quality", "blocking",
                   "value_between_stg_energy_renewables_share_pct__100_01__0")
    assert n_dbt == 1


def test_run_step_skip_passes_through(tmp_path, monkeypatch):
    monkeypatch.setenv("WAREHOUSE_URL", f"duckdb:///{tmp_path / 'w.duckdb'}")
    code = run_step.main(["--source", "owid_co2", "--step", "extract_load",
                          "--cmd", f"{sys.executable} -c \"import sys; sys.exit(99)\""])
    assert code == 99
    engine = create_engine(f"duckdb:///{tmp_path / 'w.duckdb'}")
    with engine.connect() as conn:
        assert conn.execute(text("select status, cause from ops_run_steps")).one() == ("skipped", "skipped_unchanged")
