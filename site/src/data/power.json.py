from _lib import emit, rows

emit({
    "countries": rows("""select iso_code, country, region, income_group, window_start, window_end,
        latest_generation_year, latest_generation_twh, latest_intensity, latest_clean_share_pct,
        latest_fossil_share_pct, latest_emissions_mt, intensity_trend_pct_yr, intensity_trend_ci_low,
        intensity_trend_ci_high, emissions_trend_pct_yr, emissions_trend_ci_low, emissions_trend_ci_high,
        ranked, not_ranked_reason, cleaner_but_rising, both_trends_clear, f6_nameable,
        rank_lowest_intensity, rank_fastest_improving
        from mart_power_carbon_intensity order by latest_intensity"""),
    "world": rows("""select year, intensity_gco2e_per_kwh, emissions_mtco2e, generation_twh, clean_share_pct
        from stg_ember where iso_code = 'WORLD' and year >= 2000 order by year"""),
    "world_trends": rows("select * from mart_power_world"),
})
