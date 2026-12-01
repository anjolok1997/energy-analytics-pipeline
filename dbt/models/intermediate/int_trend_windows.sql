-- Trend windows: start = window_start (2010) or sensitivity_start (2015);
-- end = the latest year of production CO₂ (2025 today) or of consumption CO₂ (2024),
-- so production and consumption can be compared on the same years (F1, F2).
-- A window is only used for a metric that has data up to its end year.

with latest as (
    select metric, max(year) as latest_year
    from {{ ref('int_country_year_series') }}
    group by metric
),

ends as (
    select latest_year as window_end from latest where metric = 'co2'
    union
    select latest_year as window_end from latest where metric = 'consumption_co2'
),

starts as (
    select {{ var('window_start') }} as window_start
    union all
    select {{ var('sensitivity_start') }} as window_start
)

select l.metric, s.window_start, e.window_end
from latest l
cross join starts s
cross join ends e
where e.window_end <= l.latest_year
