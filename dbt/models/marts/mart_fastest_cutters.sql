-- Q1: who is cutting production-based fossil CO₂ fastest, in total and per person,
-- side by side (D-16), with the absolute change in Mt and the decoupling class.
-- Windows: 2010 -> latest production year, and the 2015 option.
-- Ranked: universe countries with data in >= min_coverage of the window's years.

with prod_windows as (
    select window_start, window_end
    from {{ ref('int_trend_windows') }}
    where metric = 'co2'
      and window_end = (select max(window_end) from {{ ref('int_trend_windows') }} where metric = 'co2')
),

base as (
    select
        c.iso_code, c.country, c.region, c.income_group,
        w.window_start, w.window_end,
        t.trend_pct_yr, t.trend_ci_low, t.trend_ci_high, t.theil_sen_pct_yr, t.end_avg_cagr_pct_yr,
        t.coverage, t.change_end_avgs as co2_change_mt, t.last_year as co2_last_year,
        pc.trend_pct_yr as pc_trend_pct_yr, pc.trend_ci_low as pc_trend_ci_low,
        pc.trend_ci_high as pc_trend_ci_high,
        d.class_id as decoupling_class_id, d.class_name as decoupling_class_name
    from {{ ref('int_country_conformed') }} c
    cross join prod_windows w
    left join {{ ref('int_trends') }} t
      on t.iso_code = c.iso_code and t.metric = 'co2'
     and t.window_start = w.window_start and t.window_end = w.window_end
    left join {{ ref('int_trends') }} pc
      on pc.iso_code = c.iso_code and pc.metric = 'co2_per_capita'
     and pc.window_start = w.window_start and pc.window_end = w.window_end
    left join {{ ref('mart_decoupling') }} d
      on d.iso_code = c.iso_code and d.basis = 'production'
     and d.window_start = w.window_start and d.window_end = w.window_end
    where c.in_universe
),

flagged as (
    select
        base.*,
        coalesce(coverage, 0) >= {{ var('min_coverage') }}                     as ranked,
        case
            when trend_pct_yr is null then 'no production CO₂ data'
            when coverage < {{ var('min_coverage') }} then 'CO₂ missing for more than 20% of the years'
        end                                                                   as excluded_reason,
        trend_ci_high < 0                                                     as clear_fall,
        pc_trend_ci_high < 0                                                  as clear_fall_per_capita,
        (sign(theil_sen_pct_yr) <> sign(trend_pct_yr)
         or sign(end_avg_cagr_pct_yr) <> sign(trend_pct_yr))                  as not_robust
    from base
)

select
    iso_code || '-' || cast(window_start as varchar) || '-' || cast(window_end as varchar) as cutter_key,
    flagged.*,
    case when ranked then rank() over (partition by window_start, ranked order by trend_pct_yr) end
        as rank_total_pct,
    case when ranked and pc_trend_pct_yr is not null
         then rank() over (partition by window_start, ranked, pc_trend_pct_yr is not null order by pc_trend_pct_yr) end
        as rank_per_capita_pct,
    case when ranked then rank() over (partition by window_start, ranked order by co2_change_mt) end
        as rank_change_mt
from flagged
