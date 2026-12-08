"""Findings F1-F8: values from mart_findings, plus the lists that go under F1, F2, F3, F6."""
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
f6_years = rows("""select latest_generation_year as year, count(*) as n from mart_power_carbon_intensity
    where window_start = 2010 and ranked and cleaner_but_rising group by 1 order by 1""")
f6_clean_left_out = rows("""select country, latest_clean_share_pct from mart_power_carbon_intensity
    where window_start = 2010 and ranked and nearly_all_clean
      and intensity_trend_pct_yr < -0.5 and emissions_trend_pct_yr > 0.5 order by country""")
# F1: borderline countries that would reverse F1 on their own if put in the other group.
f1_pivots = rows("""select window_start, country, basis, co2_trend, is_absolute,
    production_pct_if_flipped, consumption_pct_if_flipped
    from mart_finding_f1_sensitivity where reverses_f1 order by window_start, mt desc""")
world = {(r["period"], r["metric"]): r for r in rows("select * from mart_power_world")}
emit({
    "rows": list(f.values()),
    "f2_moves": moves,
    "f3_pct": pct10, "f3_mt": mt10,
    "f4_list": f4_list,
    "f5": {f"{k[0]}_{k[1]}": v for k, v in world.items()},
    "f6_named": f6_named,
    "f6_years": f6_years,
    "f6_clean_left_out": f6_clean_left_out,
    "f1_pivots": f1_pivots,
})
