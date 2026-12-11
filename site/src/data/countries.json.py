"""One facts card per country: class and rank per question, with each source's data year."""
from _lib import emit, rows

base = rows("""select c.iso_code, c.country, c.region, c.income_group, c.in_world_bank, c.population_2010
    from int_country_conformed c where c.in_universe order by c.country""")
dec = rows("""select iso_code, basis, window_start, window_end, class_name, na_reason, robust,
    gdp_trend_pct_yr, co2_trend_pct_yr from mart_decoupling""")
cut = rows("""select iso_code, window_start, window_end, trend_pct_yr, trend_ci_low, trend_ci_high,
    pc_trend_pct_yr, co2_change_mt, rank_total_pct, rank_per_capita_pct, ranked, excluded_reason
    from mart_fastest_cutters""")
pw = rows("""select iso_code, window_start, window_end, latest_intensity, latest_generation_year,
    latest_generation_twh, latest_clean_share_pct, intensity_trend_pct_yr, emissions_trend_pct_yr,
    rank_lowest_intensity, ranked, not_ranked_reason from mart_power_carbon_intensity""")
fair = rows("""select iso_code, basis, year, population_share_pct, co2_share_pct, co2_per_capita_t,
    cumulative_co2_share_pct from mart_fairness""")
series = rows("""select iso_code, year, co2_mt, consumption_co2_mt, co2_per_capita_t, population
    from stg_owid_co2 where year >= 2000""")
by = {}
for b in base:
    by[b["iso_code"]] = {**b, "decoupling": [], "cutters": [], "power": [], "fairness": [], "series": []}
for name, lst in (("decoupling", dec), ("cutters", cut), ("power", pw), ("fairness", fair), ("series", series)):
    for r in lst:
        if r["iso_code"] in by:
            by[r["iso_code"]][name].append(r)
emit(list(by.values()))
