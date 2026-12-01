from _lib import emit, rows

emit(rows("""select iso_code, country, basis, year, population, co2, population_share_pct, co2_share_pct,
    cumulative_co2_share_pct, co2_per_capita_t, above_population_share, n_countries
    from mart_fairness order by co2 desc"""))
