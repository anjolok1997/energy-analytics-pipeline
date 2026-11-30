"""
Run one pipeline step (one or more shell commands), stream its output, and record
the result for run triage in ops_run_steps / ops_dbt_results.

    python ingest/run_step.py --source owid_co2 --step quality_gate --cwd dbt \
        --dbt-target dbt/target --cmd "dbt source freshness ..." --cmd "dbt build ..."

Commands run in order and stop at the first non-zero exit. The script exits with
that command's code (so 99 still means "skipped" to Airflow). Recording never masks
the real result: if writing to the warehouse fails, it only prints a warning.
Run context comes from Airflow's AIRFLOW_CTX_* variables (or "local-..." outside it).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from collections import deque
from pathlib import Path

import triage
from sqlalchemy import text

from common import ensure_ops_tables, get_engine

REPO = Path(__file__).resolve().parents[1]


def _now():
    return dt.datetime.now(dt.UTC).replace(tzinfo=None)


def _dbt_rows(target: Path) -> list[dict]:
    rows = []
    rr = target / "run_results.json"
    if rr.exists():
        for r in json.loads(rr.read_text()).get("results", []):
            uid = r.get("unique_id", "")
            rows.append({
                "unique_id": uid,
                "resource_type": uid.split(".")[0] if uid else "unknown",
                "status": str(r.get("status")),
                "failures": r.get("failures"),
                "message": (r.get("message") or "")[:1000],
            })
    sj = target / "sources.json"
    if sj.exists():
        for r in json.loads(sj.read_text()).get("results", []):
            rows.append({
                "unique_id": r.get("unique_id", ""),
                "resource_type": "source_freshness",
                "status": str(r.get("status")),
                "failures": None,
                "message": str(r.get("error") or r.get("status"))[:1000],
            })
    return rows


def run(cmds: list[str], cwd: Path, target: Path | None) -> tuple[int, str, list[dict]]:
    tail: deque[str] = deque(maxlen=80)
    rows: list[dict] = []
    code = 0
    for cmd in cmds:
        if target:
            for f in ("run_results.json", "sources.json"):
                (target / f).unlink(missing_ok=True)
        proc = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            sys.stdout.write(line)
            tail.append(line.rstrip())
        code = proc.wait()
        if target:
            rows += _dbt_rows(target)
        if code != 0:
            break
    return code, "\n".join(tail), rows


def record(source, step, started, code, output, rows) -> None:
    cause, severity = triage.classify(step, code, output, rows)
    status = "success" if code == 0 else "skipped" if cause == "skipped_unchanged" else "failed"
    ctx = {
        "run_id": os.environ.get("AIRFLOW_CTX_DAG_RUN_ID") or f"local-{started:%Y%m%dT%H%M%S}",
        "dag_id": os.environ.get("AIRFLOW_CTX_DAG_ID", "local"),
        "try_number": int(os.environ.get("AIRFLOW_CTX_TRY_NUMBER") or 1),
    }
    engine = get_engine()
    ensure_ops_tables(engine)
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO ops_run_steps VALUES (:run_id, :dag_id, :source, :step, :try_number, "
            ":started, :ended, :code, :status, :cause, :severity, :checks, :excerpt)"), {
            **ctx, "source": source, "step": step, "started": started, "ended": _now(),
            "code": code, "status": status, "cause": cause, "severity": severity,
            "checks": ", ".join(triage.failed_checks(rows))[:2000] or None,
            "excerpt": None if code == 0 else output[-2000:],
        })
        for r in rows:
            conn.execute(text(
                "INSERT INTO ops_dbt_results VALUES (:run_id, :step, :uid, :rtype, :status, "
                ":failures, :message, :ts)"), {
                "run_id": ctx["run_id"], "step": step, "uid": r["unique_id"],
                "rtype": r["resource_type"], "status": r["status"], "failures": r["failures"],
                "message": r["message"], "ts": _now(),
            })
    print(f"[triage] {source}.{step}: {status} (cause={cause}, severity={severity})")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run a pipeline step and record it for run triage")
    p.add_argument("--source", required=True)
    p.add_argument("--step", required=True)
    p.add_argument("--cwd", default=".")
    p.add_argument("--dbt-target", help="dbt target dir to read run_results.json / sources.json from")
    p.add_argument("--cmd", action="append", required=True)
    a = p.parse_args(argv)
    started = _now()
    cwd = (REPO / a.cwd).resolve()
    target = (REPO / a.dbt_target).resolve() if a.dbt_target else None
    code, output, rows = run(a.cmd, cwd, target)
    try:
        record(a.source, a.step, started, code, output, rows)
    except Exception as exc:  # never hide the step's own result
        print(f"[triage] WARNING: could not record this step: {exc}")
    return code


if __name__ == "__main__":
    sys.exit(main())
