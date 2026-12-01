"""GISTEMP rebased to 1880-1900 (one baseline on every chart) and RONI. The 1951-1980
column is deliberately NOT exported, so no chart can show two baselines."""
from _lib import emit, rows

emit({
    "temperature": rows("""select year, anomaly_vs_1880_1900_c, anomaly_10yr_mean_vs_1880_1900_c, rebase_shift_c,
        warmest_rank from mart_warming_context order by year"""),
    "roni": rows("""select year, season, season_index, roni_c, provisional, enso_phase
        from stg_noaa_roni where year >= 1980 order by year, season_index"""),
    "co2_world": rows("""select year, sum(co2_mt) / 1000 as co2_gt from stg_owid_co2
        where year >= 1880 group by year order by year"""),
})
