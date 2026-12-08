#!/usr/bin/env bash
# The deliberate failure the site build checks for (kept out of the public site): build the models on a copy of
# the real sample data with two impossible values (a 140% renewables share and a negative
# carbon intensity) in a throwaway DuckDB. dbt is expected to FAIL; this script exits with
# dbt's exit code so run_step.py records it as a failed step with cause data_quality.
set -uo pipefail
work=$(mktemp -d)
python - "$work/bad.csv" <<'PY'
import sys
import pandas as pd
d = pd.read_csv("tests/fixtures/owid_energy_sample.csv")
d.loc[(d.iso_code == "DEU") & (d.year == 2020), "renewables_energy_share_pct"] = 140
d.loc[(d.iso_code == "FRA") & (d.year == 2020), "electricity_carbon_intensity_gco2eq_per_kwh"] = -5
d.to_csv(sys.argv[1], index=False)
PY
export WAREHOUSE_URL="duckdb:///$work/demo.duckdb" DUCKDB_PATH="$work/demo.duckdb" DBT_SCHEMA=main
python ingest/load_sources.py --source owid_energy --source-file "$work/bad.csv" >/dev/null || exit 2
cd dbt && dbt build --profiles-dir . --target dev --select path:models/staging/owid_energy \
  --indirect-selection cautious --target-path target_gate_demo \
  --vars '{min_countries: 10, min_countries_ranked: 5, claim_guards: false}'
