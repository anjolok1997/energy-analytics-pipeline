#!/usr/bin/env bash
# Run the Airflow DAGs locally without Docker.
#
#   scripts/airflow_local.sh setup       # create .venv-pipeline and .venv-airflow
#   scripts/airflow_local.sh init        # Airflow metadata DB + the warehouse_writer pool
#   scripts/airflow_local.sh smoke       # 6 checks on the sample file (also run in CI)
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

raw_check() {  # prints "<max renewables share in raw_energy> <passed sha prefix>"
  "$PIPELINE_PYTHON" -c "
import duckdb
c = duckdb.connect('$DUCKDB_PATH', read_only=True)
m = c.execute('select max(renewables_energy_share_pct) from raw_energy').fetchone()[0]
s = c.execute(\"select sha256 from pipeline_state where source = 'owid_energy'\").fetchone()[0]
print(m, s[:12])"
}

triage_last() {  # triage_last <source> <step> -> "<status> <cause>" of the latest recorded step
  "$PIPELINE_PYTHON" -c "
import duckdb
c = duckdb.connect('$DUCKDB_PATH', read_only=True)
r = c.execute(\"select status, cause from ops_run_steps where source = '$1' and step = '$2' order by ended_at desc limit 1\").fetchone()
print(*r)"
}

mart_max() {
  "$PIPELINE_PYTHON" -c "
import duckdb
c = duckdb.connect('$DUCKDB_PATH', read_only=True)
print(c.execute('select max(renewables_share_latest) from mart_decarbonization_leaderboard').fetchone()[0])"
}

smoke() {
  local work events state
  work=$(mktemp -d)
  export DUCKDB_PATH="$work/smoke.duckdb"
  export WAREHOUSE_URL="duckdb:///$DUCKDB_PATH"
  export DBT_VARS="{min_countries: 10, min_countries_ranked: 5, claim_guards: false}"
  export OWID_ENERGY_FILE="$REPO/tests/fixtures/owid_energy_sample.csv"
  export OWID_CO2_FILE="$REPO/tests/fixtures/owid_co2_sample.csv"
  export WORLDBANK_FILE="$REPO/tests/fixtures/worldbank_sample.csv"
  export EMBER_FILE="$REPO/tests/fixtures/ember_sample.csv"
  export GISTEMP_FILE="$REPO/tests/fixtures/gistemp_glb.csv"
  export NOAA_RONI_FILE="$REPO/tests/fixtures/noaa_roni.txt"
  rm -rf "$REPO/data/raw/owid_energy" "$REPO/data/raw/owid_co2" "$REPO/data/raw/worldbank" "$REPO/data/raw/ember" "$REPO/data/raw/gistemp" "$REPO/data/raw/noaa_roni"

  echo "0/6 owid_co2, worldbank, ember, gistemp and noaa_roni on their samples: expect gate pass and promote"
  for src in owid_co2 worldbank ember gistemp noaa_roni; do
    [ "$(run_dag "$src" "$work/0-$src.log")" = 0 ] || { tail -40 "$work/0-$src.log"; fail "$src run"; }
    grep -q "promoted raw_" "$work/0-$src.log" || fail "$src not promoted"
  done
  echo "    ok"

  echo "1/6 owid_energy on the sample: expect candidate load, gate pass, promote, asset event"
  [ "$(run_dag owid_energy "$work/1.log")" = 0 ] || { tail -40 "$work/1.log"; fail "owid_energy run 1"; }
  grep -q "loaded 367 rows into 'raw_energy__candidate'" "$work/1.log" || fail "expected candidate load"
  grep -q "promoted raw_energy__candidate -> raw_energy" "$work/1.log" || fail "expected promote"
  events=$(asset_events)
  state=$(raw_check)
  echo "    ok (asset events: $events; raw_energy max share / passed sha: $state)"

  echo "2/6 dbt_marts: expect marts + tests to pass"
  [ "$(run_dag dbt_marts "$work/2.log")" = 0 ] || { tail -40 "$work/2.log"; fail "dbt_marts"; }
  grep -qE "Done\. PASS=[0-9]+ WARN=0 ERROR=0" "$work/2.log" || fail "dbt_marts tests"
  local marts
  marts=$(mart_max)
  echo "    ok (marts max share: $marts%)"

  echo "3/6 owid_energy again, same file: expect 'nothing to load' (it already passed) and no asset event"
  [ "$(run_dag owid_energy "$work/3.log")" = 0 ] || fail "owid_energy run 2"
  grep -q "nothing to load" "$work/3.log" || fail "expected skip-if-unchanged"
  [ "$(asset_events)" = "$events" ] || fail "a skipped run must not emit an asset event"
  [ "$(triage_last owid_energy extract_load)" = "skipped skipped_unchanged" ] || fail "triage: $(triage_last owid_energy extract_load)"
  echo "    ok (triage: extract_load = skipped / skipped_unchanged)"

  "$PIPELINE_PYTHON" - "$work/bad.csv" "$work/fixed.csv" <<'PY'
import sys
import pandas as pd
d = pd.read_csv("tests/fixtures/owid_energy_sample.csv")
fixed = d.copy()
fixed.loc[(fixed.iso_code == "DEU") & (fixed.year == 2020), "population"] += 1  # valid change
fixed.to_csv(sys.argv[2], index=False)
d.loc[(d.iso_code == "DEU") & (d.year == 2020), "renewables_energy_share_pct"] = 140
d.loc[(d.iso_code == "FRA") & (d.year == 2020), "electricity_carbon_intensity_gco2eq_per_kwh"] = -5
d.to_csv(sys.argv[1], index=False)
PY

  echo "4/6 owid_energy on bad data: expect the gate to fail, nothing promoted, marts untouched"
  export OWID_ENERGY_FILE="$work/bad.csv"
  [ "$(run_dag owid_energy "$work/4.log")" != 0 ] || fail "owid_energy should fail on bad data"
  grep -q "FAIL 1 value_between_stg_energy_renewables_share_pct" "$work/4.log" || fail "range test didn't fire"
  grep -q "promoted" "$work/4.log" && fail "bad data was promoted"
  [ "$(raw_check)" = "$state" ] || fail "raw_energy or the passed sha changed: $(raw_check)"
  [ "$(asset_events)" = "$events" ] || fail "failed gate must not emit an asset event"
  [ "$(mart_max)" = "$marts" ] || fail "marts changed"
  [ "$(triage_last owid_energy quality_gate)" = "failed data_quality" ] || fail "triage: $(triage_last owid_energy quality_gate)"
  echo "    ok (gate failed; raw_energy still: $state; marts max share still $marts%; triage: data_quality)"

  echo "5/6 fail, then re-run: same bad file next week must be re-checked and fail again, not skip"
  [ "$(run_dag owid_energy "$work/5.log")" != 0 ] || fail "re-run on the failed file passed or was skipped"
  grep -q "nothing to load" "$work/5.log" && fail "the failed file was skipped as 'unchanged'"
  grep -q "FAIL 1 value_between_stg_energy_renewables_share_pct" "$work/5.log" || fail "re-run didn't re-test"
  [ "$(raw_check)" = "$state" ] || fail "raw_energy changed on the re-run"
  echo "    ok (re-checked and failed again, visibly)"

  echo "6/6 upstream fixes the file: expect gate pass, promote, a new asset event"
  export OWID_ENERGY_FILE="$work/fixed.csv"
  [ "$(run_dag owid_energy "$work/6.log")" = 0 ] || { tail -40 "$work/6.log"; fail "fixed file should pass"; }
  grep -q "promoted raw_energy__candidate -> raw_energy" "$work/6.log" || fail "fixed file not promoted"
  [ "$(raw_check)" != "$state" ] || fail "passed sha didn't change"
  [ "$(asset_events)" -gt "$events" ] || fail "no asset event after the fix"
  echo "    ok (promoted; passed sha now: $(raw_check | cut -d' ' -f2))"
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
