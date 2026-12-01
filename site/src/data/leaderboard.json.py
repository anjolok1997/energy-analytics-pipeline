from _lib import emit, rows

emit(rows("""select country, renewables_share_2000, renewables_share_latest, renewables_change_pts,
    latest_year, rank_fastest, countries_ranked from mart_decarbonization_leaderboard order by rank_fastest"""))
