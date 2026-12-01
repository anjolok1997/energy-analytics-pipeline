#!/usr/bin/env bash
# Quality-gate check: load a copy of the sample file with two impossible values
# (a 140% renewables share and a negative carbon intensity) and confirm that
#   1. dbt build fails, and
#   2. the downstream tables (fct_country_energy) are never built.
# Exits 0 only if the gate blocked the bad data.
#
# DuckDB (default): uses a throwaway DuckDB file.
# Postgres: set GATE_TARGET=prod and WAREHOUSE_URL / POSTGRES_* to the database.
#   The models are built into a throwaway schema (gate_check) so the job's own
#   analytics schema is untouched; note the bad rows replace public.raw_energy.
set -uo pipefail

workdir=$(mktemp -d)
target="${GATE_TARGET:-dev}"
python - "$workdir/bad.csv" <<'PY'
import sys
import pandas as pd
d = pd.read_csv("tests/fixtures/owid_energy_sample.csv")
d.loc[(d.iso_code == "DEU") & (d.year == 2020), "renewables_energy_share_pct"] = 140
d.loc[(d.iso_code == "FRA") & (d.year == 2020), "electricity_carbon_intensity_gco2eq_per_kwh"] = -5
d.to_csv(sys.argv[1], index=False)
PY

if [ "$target" = "dev" ]; then
  export WAREHOUSE_URL="duckdb:///$workdir/bad.duckdb"
  export DUCKDB_PATH="$workdir/bad.duckdb"
  schema=main
else
  : "${WAREHOUSE_URL:?set WAREHOUSE_URL for the Postgres gate check}"
  schema=gate_check
fi
export DBT_SCHEMA="$schema"

# The other sources load their real samples; only the energy file is broken.
python ingest/load_sources.py --source owid_co2 --source-file tests/fixtures/owid_co2_sample.csv >/dev/null || exit 1
python ingest/load_sources.py --source worldbank --source-file tests/fixtures/worldbank_sample.csv >/dev/null || exit 1
python ingest/load_sources.py --source ember --source-file tests/fixtures/ember_sample.csv >/dev/null || exit 1
python ingest/load_sources.py --source gistemp --source-file tests/fixtures/gistemp_glb.csv >/dev/null || exit 1
python ingest/load_sources.py --source noaa_roni --source-file tests/fixtures/noaa_roni.txt >/dev/null || exit 1
python ingest/load_sources.py --source owid_energy --source-file "$workdir/bad.csv" >/dev/null || exit 1

(cd dbt && dbt build --profiles-dir . --target "$target" --target-path "$workdir/target" \
  --vars '{min_countries: 10, min_countries_ranked: 5, claim_guards: false}' > "$workdir/build.log" 2>&1)
status=$?
grep -E "FAIL [0-9]" "$workdir/build.log" || true

if [ "$status" -eq 0 ]; then
  echo "GATE BROKEN ($target): dbt build passed on bad data"; exit 1
fi
# It must fail because the range tests caught the bad values, not for another reason.
grep -q "FAIL 1 value_between_stg_energy_renewables_share_pct" "$workdir/build.log" \
  || { tail -30 "$workdir/build.log"; echo "GATE CHECK INVALID ($target): failed, but not on the range test"; exit 1; }
built=$(python -c "
import os
from sqlalchemy import create_engine, text
e = create_engine(os.environ['WAREHOUSE_URL'])
with e.connect() as c:
    print(c.execute(text(\"select count(*) from information_schema.tables \"
                         \"where table_schema = :s and table_name = 'fct_country_energy'\"),
                    {'s': '$schema'}).scalar())
") || { echo "could not inspect the warehouse"; exit 1; }
if [ "$built" != "0" ]; then
  echo "GATE BROKEN ($target): fct_country_energy was built from bad data"; exit 1
fi
echo "Gate OK ($target): dbt build failed on bad data and the marts were not built."
