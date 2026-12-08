#!/usr/bin/env bash
# Build the Decoupling Watch static site (site/dist) from the warehouse.
#
#   SITE_LOAD=live    scripts/build_site.sh   # download all sources first (default)
#   SITE_LOAD=samples scripts/build_site.sh   # CI: the samples of real data in tests/fixtures
#   SITE_LOAD=none    scripts/build_site.sh   # use the warehouse as it is
#
# Steps, each recorded for run triage (ops_run_steps):
#   1. dbt build (all models and tests; on live data incl. the findings' claim guards).
#      Any failure stops here: no site is built, so nothing can be published.
#   2. the deliberate bad-data check (scripts/gate_demo_build.sh) must FAIL and be labelled
#      data_quality; if it passes, the quality gate is broken and the build stops.
#   3. observable build (site/dist).
# Needs the pipeline's python/dbt on PATH and Node >= 20.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO"
export WAREHOUSE_URL="${WAREHOUSE_URL:-duckdb:///$REPO/warehouse.duckdb}"
DUCKDB_FILE="${WAREHOUSE_URL#duckdb:///}"
VARS="{}"

case "${SITE_LOAD:-live}" in
  live) python ingest/load_sources.py ;;
  samples)
    OWID_ENERGY_FILE=tests/fixtures/owid_energy_sample.csv OWID_CO2_FILE=tests/fixtures/owid_co2_sample.csv \
    WORLDBANK_FILE=tests/fixtures/worldbank_sample.csv EMBER_FILE=tests/fixtures/ember_sample.csv \
    GISTEMP_FILE=tests/fixtures/gistemp_glb.csv NOAA_RONI_FILE=tests/fixtures/noaa_roni.txt \
      python ingest/load_sources.py
    VARS="{min_countries: 10, min_countries_ranked: 5, claim_guards: false}" ;;
  none) ;;
  *) echo "SITE_LOAD must be live, samples or none"; exit 1 ;;
esac

echo "== 1/3 dbt build (recorded)"
python ingest/run_step.py --source site --step dbt_build --cwd dbt --dbt-target dbt/target \
  --cmd "dbt build --profiles-dir . --vars '$VARS'"

echo "== 2/3 deliberate bad-data check (must fail, recorded)"
set +e
python ingest/run_step.py --source demo_bad_data --step quality_gate --dbt-target dbt/target_gate_demo \
  --cmd "bash scripts/gate_demo_build.sh"
rc=$?
set -e
if [ "$rc" -eq 0 ]; then echo "QUALITY GATE BROKEN: bad data passed"; exit 1; fi
python - "$DUCKDB_FILE" <<'PY'
import sys, duckdb
c = duckdb.connect(sys.argv[1], read_only=True)
r = c.execute("""select status, cause from ops_run_steps where source = 'demo_bad_data'
                 order by ended_at desc limit 1""").fetchone()
assert r == ("failed", "data_quality"), f"triage label wrong: {r}"
print("deliberate failure recorded:", r)
PY

echo "== 3/3 site build"
cd site
[ -d node_modules ] || npm ci --no-audit --no-fund
# Framework caches loader output by loader file, not by data: clear it so the site
# always reflects this build's warehouse.
rm -rf src/.observablehq/cache
SITE_PYTHON="${SITE_PYTHON:-$(command -v python)}" SITE_DUCKDB="$DUCKDB_FILE" npx observable build
# Accessibility: declare the page language for screen readers, and allow pinch-zoom
# (Framework 1.13 has no setting for either).
find dist -name "*.html" -exec perl -pi -e 's/^<html>$/<html lang="en">/; s/, maximum-scale=1//' {} +
echo "Site built: site/dist"
