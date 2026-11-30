#!/usr/bin/env bash
# Run the Airflow DAGs locally without Docker.
#
#   scripts/airflow_local.sh setup       # create .venv-pipeline and .venv-airflow
#   scripts/airflow_local.sh init        # Airflow metadata DB + the warehouse_writer pool
#   scripts/airflow_local.sh smoke       # 4 checks on the sample file (also run in CI)
#   scripts/airflow_local.sh standalone  # Airflow UI on http://localhost:8080
#
# Airflow and the pipeline live in separate virtualenvs (Airflow 3.4 pins
# SQLAlchemy 2.0, the pipeline uses 2.1). Override AIRFLOW_VENV / PIPELINE_VENV to
# reuse existing ones.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
AIRFLOW_VERSION="3.4.0"
AIRFLOW_VENV="${AIRFLOW_VENV:-$REPO/.venv-airflow}"
PIPELINE_VENV="${PIPELINE_VENV:-$REPO/.venv-pipeline}"

export AIRFLOW_HOME="${AIRFLOW_HOME:-$REPO/.airflow}"
export AIRFLOW__CORE__DAGS_FOLDER="$REPO/orchestration/airflow/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export PIPELINE_REPO="$REPO"
export PIPELINE_PYTHON="$PIPELINE_VENV/bin/python"
export DBT_BIN="$PIPELINE_VENV/bin/dbt"
AF="$AIRFLOW_VENV/bin/airflow"

setup() {
  local pyver
  pyver=$(python3 -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')
  python3 -m venv "$PIPELINE_VENV"
  "$PIPELINE_VENV/bin/pip" install -q -r "$REPO/requirements-ci.txt"
  python3 -m venv "$AIRFLOW_VENV"
  "$AIRFLOW_VENV/bin/pip" install -q "apache-airflow==$AIRFLOW_VERSION" pytest \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-$AIRFLOW_VERSION/constraints-$pyver.txt"
  echo "setup done: $PIPELINE_VENV, $AIRFLOW_VENV"
}

init() {
  mkdir -p "$AIRFLOW_HOME"
  "$AF" db migrate >/dev/null
  "$AF" pools set warehouse_writer 1 "DuckDB allows one writer: loads and dbt builds take turns" >/dev/null
  "$AF" dags reserialize >/dev/null 2>&1
  echo "Airflow initialised in $AIRFLOW_HOME (pool warehouse_writer = 1 slot)"
}

asset_events() {
  "$AIRFLOW_VENV/bin/python" - <<'PY' 2>/dev/null | tail -1
from airflow.models.asset import AssetEvent
from airflow.utils.session import create_session
with create_session() as s:
    print(s.query(AssetEvent).count())
PY
}

run_dag() {  # run_dag <dag_id> <log>; prints the exit code, never fails the script
  set +e
  "$AF" dags test "$1" >"$2" 2>&1
  local rc=$?
  set -e
  echo "$rc"
}

fail() { echo "SMOKE FAILED: $*"; exit 1; }

smoke() {
  local work
  work=$(mktemp -d)
  export DUCKDB_PATH="$work/smoke.duckdb"
  export WAREHOUSE_URL="duckdb:///$DUCKDB_PATH"
  export DBT_VARS="{min_countries: 10, min_countries_ranked: 5}"
  export OWID_ENERGY_FILE="$REPO/tests/fixtures/owid_energy_sample.csv"
  rm -rf "$REPO/data/raw/owid_energy"

  echo "1/4 owid_energy on the sample file: expect load + quality gate to pass"
  [ "$(run_dag owid_energy "$work/1.log")" = 0 ] || { tail -40 "$work/1.log"; fail "owid_energy run 1"; }
  grep -q "loaded 367 rows" "$work/1.log" || fail "expected 367 rows loaded"
  local events
  events=$(asset_events)
  echo "    ok (asset events: $events)"

  echo "2/4 dbt_marts: expect marts + tests to pass"
  [ "$(run_dag dbt_marts "$work/2.log")" = 0 ] || { tail -40 "$work/2.log"; fail "dbt_marts"; }
  grep -qE "Done\. PASS=[0-9]+ WARN=0 ERROR=0" "$work/2.log" || fail "dbt_marts tests"
  echo "    ok"

  echo "3/4 owid_energy again, same file: expect 'nothing to load' and a skipped run"
  [ "$(run_dag owid_energy "$work/3.log")" = 0 ] || fail "owid_energy run 2"
  grep -q "nothing to load" "$work/3.log" || fail "expected skip-if-unchanged"
  [ "$(asset_events)" = "$events" ] || fail "a skipped run must not emit an asset event"
  echo "    ok"

  echo "4/4 owid_energy on bad data: expect the quality gate to fail and the marts untouched"
  "$PIPELINE_PYTHON" - "$work/bad.csv" <<'PY'
import sys
import pandas as pd
d = pd.read_csv("tests/fixtures/owid_energy_sample.csv")
d.loc[(d.iso_code == "DEU") & (d.year == 2020), "renewables_energy_share_pct"] = 140
d.loc[(d.iso_code == "FRA") & (d.year == 2020), "electricity_carbon_intensity_gco2eq_per_kwh"] = -5
d.to_csv(sys.argv[1], index=False)
PY
  export OWID_ENERGY_FILE="$work/bad.csv"
  [ "$(run_dag owid_energy "$work/4.log")" != 0 ] || fail "owid_energy should fail on bad data"
  grep -q "FAIL 1 value_between_stg_energy_renewables_share_pct" "$work/4.log" || fail "range test didn't fire"
  [ "$(asset_events)" = "$events" ] || fail "failed gate must not emit an asset event"
  local mart_max
  mart_max=$("$PIPELINE_PYTHON" -c "
import duckdb
c = duckdb.connect('$DUCKDB_PATH', read_only=True)
print(c.execute('select max(renewables_share_latest) from mart_decarbonization_leaderboard').fetchone()[0])")
  python3 -c "import sys; sys.exit(0 if float('$mart_max') <= 100 else 1)" || fail "marts changed: $mart_max"
  echo "    ok (gate failed, no asset event, marts max share still $mart_max%)"
  echo "SMOKE OK"
}

cd "$REPO"
case "${1:-}" in
  setup) setup ;;
  init) init ;;
  smoke) smoke ;;
  standalone) "$AF" standalone ;;
  *) sed -n '2,12p' "$0"; exit 1 ;;
esac
