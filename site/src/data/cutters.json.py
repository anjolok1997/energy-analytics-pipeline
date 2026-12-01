from _lib import emit, rows

emit(rows("""select iso_code, country, region, income_group, window_start, window_end,
    trend_pct_yr, trend_ci_low, trend_ci_high, pc_trend_pct_yr, pc_trend_ci_low, pc_trend_ci_high,
    co2_change_mt, ranked, excluded_reason, clear_fall, clear_fall_per_capita, not_robust,
    decoupling_class_id, decoupling_class_name, rank_total_pct, rank_per_capita_pct, rank_change_mt
    from mart_fastest_cutters order by trend_pct_yr"""))
