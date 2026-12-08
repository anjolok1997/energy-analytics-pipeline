"""Data health, for readers: each source's latest data year and file date, and whether
this build passed its data tests. Run history is not
exported, because every file a page loads is published with the site."""
import json
import os

from _lib import REPO, emit, one, rows

SOURCES = [
    ("OWID energy", "raw_energy", "select max(year) from stg_energy where renewables_share_pct is not null"),
    ("OWID CO₂ (Global Carbon Budget)", "raw_owid_co2", "select max(year) from stg_owid_co2 where co2_mt is not null"),
    ("World Bank WDI", "raw_worldbank", "select max(year) from stg_worldbank where gdp_ppp_const2021 is not null"),
    ("Ember yearly electricity", "raw_ember", "select max(year) from stg_ember where generation_twh is not null"),
    ("NASA GISS GISTEMP v4", "raw_gistemp", "select max(year) from stg_gistemp_annual"),
    ("NOAA CPC RONI", "raw_noaa_roni", "select max(year) from stg_noaa_roni"),
]
sources = []
for name, table, q in SOURCES:
    updated = rows(f"select max(_source_last_modified) as source_updated from {table}")[0]
    sources.append({"source": name, **updated, "latest_data_year": one(q)})

target = os.environ.get("SITE_DBT_TARGET", str(REPO / "dbt" / "target"))
rr = os.path.join(target, "run_results.json")
statuses = []
if os.path.exists(rr):
    with open(rr) as f:
        statuses = [r.get("status") for r in json.load(f).get("results", []) if r.get("unique_id", "").startswith("test.")]

emit({"sources": sources, "checks_passed": bool(statuses) and not {"fail", "error"} & set(statuses)})
