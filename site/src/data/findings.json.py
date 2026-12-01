"""Findings F1-F8: values from mart_findings, plus the lists that go under F2, F3, F6."""
from _lib import emit, rows

f = {(r["finding_id"], r["window_start"]): r for r in rows("select * from mart_findings")}
moves = rows("""select direction, country, production_class_name, consumption_class_name,
    production_co2_trend_pct_yr, consumption_co2_trend_pct_yr, gdp_trend_pct_yr, robust_both
    from mart_finding_f2_moves where window_start = 2010 order by direction desc, production_co2_end_year_mt desc""")
pend = max(r["window_end"] for k, r in f.items() if k[0] == "F3")
clear = rows(f"""select country, trend_pct_yr, trend_ci_low, trend_ci_high, co2_change_mt, decoupling_class_name
    from mart_fastest_cutters where window_start = 2010 and window_end = {pend} and ranked and clear_fall""")
pct10 = sorted(clear, key=lambda r: r["trend_pct_yr"])[:10]
mt10 = sorted(clear, key=lambda r: r["co2_change_mt"])[:10]
f6_named = rows("""select country, intensity_trend_pct_yr, emissions_trend_pct_yr from mart_power_carbon_intensity
    where window_start = 2010 and ranked and f6_nameable order by latest_emissions_mt desc""")
f4_list = rows(f"""select country, trend_pct_yr, trend_ci_low, trend_ci_high, decoupling_class_name
    from mart_fastest_cutters where window_start = 2010 and window_end = {pend} and ranked and trend_pct_yr <= -5.8""")
world = {(r["period"], r["metric"]): r for r in rows("select * from mart_power_world")}
emit({
    "rows": list(f.values()),
    "f2_moves": moves,
    "f3_pct": pct10, "f3_mt": mt10,
    "f4_list": f4_list,
    "f5": {f"{k[0]}_{k[1]}": v for k, v in world.items()},
    "f6_named": f6_named,
})
