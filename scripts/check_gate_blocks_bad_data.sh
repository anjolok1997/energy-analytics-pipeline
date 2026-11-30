#!/usr/bin/env bash
# Quality-gate check: load a copy of the sample file with two impossible values
# (a 140% renewables share and a negative carbon intensity) and confirm that
#   1. dbt build fails, and
#   2. the downstream tables (fct_country_energy) are never built.
# Exits 0 only if the gate blocked the bad data.
set -uo pipefail

workdir=$(mktemp -d)
python - "$workdir/bad.csv" <<'PY'
import sys
import pandas as pd
d = pd.read_csv("tests/fixtures/owid_energy_sample.csv")
d.loc[(d.iso_code == "DEU") & (d.year == 2020), "renewables_energy_share_pct"] = 140
d.loc[(d.iso_code == "FRA") & (d.year == 2020), "electricity_carbon_intensity_gco2eq_per_kwh"] = -5
d.to_csv(sys.argv[1], index=False)
PY

cat > "$workdir/profiles.yml" <<YML
energy_analytics:
  target: gate
  outputs:
    gate: {type: duckdb, path: "$workdir/bad.duckdb", threads: 4}
YML

WAREHOUSE_URL="duckdb:///$workdir/bad.duckdb" \
  python ingest/load_energy_data.py --source-file "$workdir/bad.csv" >/dev/null || exit 1

(cd dbt && dbt build --profiles-dir "$workdir" --target-path "$workdir/target" \
  --vars '{min_countries: 10, min_countries_ranked: 5}' > "$workdir/build.log" 2>&1)
status=$?
grep -E "FAIL [0-9]" "$workdir/build.log" || true

if [ "$status" -eq 0 ]; then
  echo "GATE BROKEN: dbt build passed on bad data"; exit 1
fi
built=$(python -c "
import duckdb
c = duckdb.connect('$workdir/bad.duckdb', read_only=True)
print(c.execute(\"select count(*) from information_schema.tables where table_name = 'fct_country_energy'\").fetchone()[0])
") || { echo "could not inspect the warehouse"; exit 1; }
if [ "$built" != "0" ]; then
  echo "GATE BROKEN: fct_country_energy was built from bad data"; exit 1
fi
echo "Gate OK: dbt build failed on bad data and the marts were not built."
