from _lib import emit, rows

emit(rows("""select iso_code, country, region, income_group, basis, window_start, window_end,
    gdp_trend_pct_yr, co2_trend_pct_yr, co2_trend_ci_low, co2_trend_ci_high, co2_end_year_mt,
    class_id, class_name, na_reason, robust, near_boundary
    from mart_decoupling order by country"""))
