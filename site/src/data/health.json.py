"""Data health: per source last checked / source updated / latest data year, the dbt
results of this build, and run triage (every recorded pipeline step with its cause)."""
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
    meta = rows(f"""select count(*) as n_rows, max(_loaded_at) as last_checked,
        max(_source_last_modified) as source_updated, max(_source_sha256) as sha256, max(_source_url) as url
        from {table}""")[0]
    sources.append({"source": name, **meta, "latest_data_year": one(q)})

target = os.environ.get("SITE_DBT_TARGET", str(REPO / "dbt" / "target"))
results = []
rr = os.path.join(target, "run_results.json")
if os.path.exists(rr):
    data = json.load(open(rr))
    for r in data.get("results", []):
        uid = r.get("unique_id", "")
        results.append({"type": uid.split(".")[0], "name": uid.split(".")[-1] if uid.startswith("model") else uid.split(".")[2],
                        "status": r.get("status"), "failures": r.get("failures")})
    generated = data.get("metadata", {}).get("generated_at")
else:
    generated = None

emit({
    "sources": sources,
    "dbt": {"generated_at": generated, "results": results},
    "runs": rows("select * from ops_run_history order by started_at desc limit 50"),
    "triage": rows("""select run_id, dag_id, source, step, started_at, status, cause, severity,
        what_happened, next_step, failed_checks from ops_run_triage order by started_at desc limit 50"""),
})
