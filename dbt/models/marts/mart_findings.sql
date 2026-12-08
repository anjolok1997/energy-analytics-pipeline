-- Findings F1-F8, one row per finding and
-- window. The claim-guard tests (tests/singular/assert_finding_*.sql) fail the build
-- when a finding stops being true. Values are computed here, never typed in.

with cons_end as (
    select max(window_end) as window_end
    from {{ ref('int_trend_windows') }} where metric = 'consumption_co2'
),

prod_end as (
    select max(window_end) as window_end
    from {{ ref('int_trend_windows') }} where metric = 'co2'
),

-- F1 / F2: same years (window end = latest consumption year), same countries
-- (classified on both bases).
common as (
    select
        p.iso_code, p.window_start, p.window_end,
        p.class_id as prod_class, c.class_id as cons_class,
        p.co2_end_year_mt as prod_mt, c.co2_end_year_mt as cons_mt
    from {{ ref('mart_decoupling') }} p
    join {{ ref('mart_decoupling') }} c
      on c.iso_code = p.iso_code and c.window_start = p.window_start
     and c.window_end = p.window_end and c.basis = 'consumption'
    where p.basis = 'production'
      and p.window_end = (select window_end from cons_end)
      and p.class_id <> 7 and c.class_id <> 7
      and p.co2_end_year_mt is not null and c.co2_end_year_mt is not null
),

universe_size as (
    select count(*) as n_universe from {{ ref('int_country_conformed') }} where in_universe
),

f1 as (
    select
        'F1' as finding_id, window_start, window_end,
        count(*)                                                                         as n_countries,
        sum(case when prod_class = 1 then 1 else 0 end)                                  as k,
        sum(case when cons_class = 1 then 1 else 0 end)                                  as k2,
        cast(100.0 * sum(case when prod_class = 1 then prod_mt else 0 end) / sum(prod_mt) as {{ dbt.type_float() }})     as value_1,
        cast(100.0 * sum(case when cons_class = 1 then cons_mt else 0 end) / sum(cons_mt) as {{ dbt.type_float() }})     as value_2,
        cast(100.0 * sum(case when cons_class = 1 then prod_mt else 0 end) / sum(prod_mt) as {{ dbt.type_float() }})     as value_3
    from common
    group by window_start, window_end
),

f2 as (
    select
        'F2' as finding_id, window_start, window_end,
        sum(case when prod_class = 1 then 1 else 0 end)                                   as n_countries,
        sum(case when prod_class = 1 and cons_class <> 1 then 1 else 0 end)               as k,
        sum(case when cons_class = 1 and prod_class <> 1 then 1 else 0 end)               as k2,
        cast(sum(case when prod_class = 1 and cons_class = 2 then 1 else 0 end) as {{ dbt.type_float() }})          as value_1,
        cast(sum(case when prod_class = 1 and cons_class = 3 then 1 else 0 end) as {{ dbt.type_float() }})          as value_2,
        cast(sum(case when prod_class = 1 and cons_class = 4 then 1 else 0 end) as {{ dbt.type_float() }})          as value_3
    from common
    group by window_start, window_end
),

-- F3: percentage leaders vs tonnage leaders, among countries with a clear fall
-- (95% interval below zero), production basis, window end = latest production year.
clear as (
    select *
    from {{ ref('mart_fastest_cutters') }}
    where ranked and clear_fall and window_end = (select window_end from prod_end)
),

clear_ranked as (
    select
        iso_code, window_start, window_end,
        row_number() over (partition by window_start order by trend_pct_yr)  as pct_pos,
        row_number() over (partition by window_start order by co2_change_mt) as mt_pos
    from clear
),

f3 as (
    select
        'F3' as finding_id, window_start, window_end,
        count(*)                                                                 as n_countries,
        sum(case when pct_pos <= 10 and mt_pos <= 10 then 1 else 0 end)          as k,
        cast(null as bigint)                                                     as k2,
        cast(null as {{ dbt.type_float() }})                                     as value_1,
        cast(null as {{ dbt.type_float() }})                                     as value_2,
        cast(null as {{ dbt.type_float() }})                                     as value_3
    from clear_ranked
    group by window_start, window_end
),

-- F4: countries whose production CO₂ fell at least as fast as the global average 1.5 °C
-- path (pace_1p5c %/yr), among ranked countries. value_1 = the fastest trend.
f4 as (
    select
        'F4' as finding_id, window_start, window_end,
        count(*)                                                                  as n_countries,
        sum(case when trend_pct_yr <= {{ var('pace_1p5c') }} then 1 else 0 end)   as k,
        cast(null as bigint)                                                      as k2,
        cast(min(trend_pct_yr) as {{ dbt.type_float() }})                         as value_1,
        cast({{ var('pace_1p5c') }} as {{ dbt.type_float() }})                    as value_2,
        cast(null as {{ dbt.type_float() }})                                      as value_3
    from {{ ref('mart_fastest_cutters') }}
    where ranked and window_end = (select window_end from prod_end)
    group by window_start, window_end
),

-- F5: world power intensity trend 2010-2015 (value_1) vs 2015-latest (value_2), and
-- power-sector emissions trend 2015-latest (value_3). Intervals in mart_power_world.
f5 as (
    select
        'F5' as finding_id,
        max(case when period = 'late' then window_start end)                      as window_start,
        max(case when period = 'late' then window_end end)                        as window_end,
        cast(null as bigint) as n_countries, cast(null as bigint) as k, cast(null as bigint) as k2,
        cast(max(case when period = 'early' and metric = 'power_intensity' then trend_pct_yr end) as {{ dbt.type_float() }}) as value_1,
        cast(max(case when period = 'late'  and metric = 'power_intensity' then trend_pct_yr end) as {{ dbt.type_float() }}) as value_2,
        cast(max(case when period = 'late'  and metric = 'power_emissions' then trend_pct_yr end) as {{ dbt.type_float() }}) as value_3
    from {{ ref('mart_power_world') }}
),

-- F6: among ranked grids, cleaner per kWh but more emissions (grids >= clean_grid_pct clean
-- left out). k = cleaner_but_rising, k2 = of those, both trends statistically clear;
-- value_1 = countries not ranked; value_2 = nameable; value_3 = not ranked for lack of data.
f6 as (
    select
        'F6' as finding_id, window_start, window_end,
        sum(case when ranked then 1 else 0 end)                                              as n_countries,
        sum(case when ranked and cleaner_but_rising then 1 else 0 end)                       as k,
        sum(case when ranked and cleaner_but_rising and both_trends_clear then 1 else 0 end) as k2,
        cast(sum(case when not ranked then 1 else 0 end) as {{ dbt.type_float() }})          as value_1,
        cast(sum(case when ranked and f6_nameable then 1 else 0 end) as {{ dbt.type_float() }}) as value_2,
        cast(sum(case when not_ranked_reason = 'no Ember power data' then 1 else 0 end) as {{ dbt.type_float() }})
                                                                                              as value_3
    from {{ ref('mart_power_carbon_intensity') }}
    group by window_start, window_end
),

-- F7: countries above their population share. value_1 = % of people, value_2 = % of CO₂,
-- k = number of such countries, n = countries with data. One row per basis.
f7 as (
    select
        case when basis = 'production' then 'F7' else 'F7c' end as finding_id,
        max(year) as window_start, max(year) as window_end,
        count(*)                                                                         as n_countries,
        sum(case when above_population_share then 1 else 0 end)                          as k,
        cast(null as bigint)                                                             as k2,
        cast(sum(case when above_population_share then population_share_pct else 0 end) as {{ dbt.type_float() }}) as value_1,
        cast(sum(case when above_population_share then co2_share_pct else 0 end) as {{ dbt.type_float() }})        as value_2,
        cast(null as {{ dbt.type_float() }})                                             as value_3
    from {{ ref('mart_fairness') }}
    group by basis
),

-- F8: n = latest complete GISTEMP year - 2014; k = how many of the n warmest years are
-- 2015 or later (the claim holds when k = n). value_1 = latest year's anomaly vs 1880-1900.
f8 as (
    select
        'F8' as finding_id, 2015 as window_start, max(year) as window_end,
        cast(max(year) - 2014 as bigint)                                                as n_countries,
        cast(sum(case when year >= 2015 and warmest_rank <= (select max(year) - 2014 from {{ ref('mart_warming_context') }})
                 then 1 else 0 end) as bigint)                                          as k,
        cast(null as bigint)                                                            as k2,
        cast(max(case when year = (select max(year) from {{ ref('mart_warming_context') }}) then anomaly_vs_1880_1900_c end) as {{ dbt.type_float() }}) as value_1,
        cast(max(rebase_shift_c) as {{ dbt.type_float() }})                             as value_2,
        cast(max(case when year = (select max(year) from {{ ref('mart_warming_context') }}) then warmest_rank end) as {{ dbt.type_float() }})
                                                                                        as value_3
    from {{ ref('mart_warming_context') }}
),

-- F1s: F1's sensitivity (mart_finding_f1_sensitivity). n_countries = borderline countries;
-- k = how many of them would reverse F1 on their own; value_1 / value_2 = production /
-- consumption share with the largest reversing country classed the other way;
-- value_3 = that country's CO₂ trend (%/yr).
f1s as (
    select
        'F1s' as finding_id, s.window_start, max(s.window_end) as window_end,
        count(*)                                                                        as n_countries,
        sum(case when s.reverses_f1 then 1 else 0 end)                                  as k,
        cast(null as bigint)                                                            as k2,
        cast(max(case when s.reverses_f1 and s.rn = 1 then s.production_pct_if_flipped end) as {{ dbt.type_float() }})  as value_1,
        cast(max(case when s.reverses_f1 and s.rn = 1 then s.consumption_pct_if_flipped end) as {{ dbt.type_float() }}) as value_2,
        cast(max(case when s.reverses_f1 and s.rn = 1 then s.co2_trend end) as {{ dbt.type_float() }})                  as value_3
    from (
        select *, row_number() over (partition by window_start, reverses_f1 order by mt desc) as rn
        from {{ ref('mart_finding_f1_sensitivity') }}
    ) s
    group by s.window_start
)

select f.*, u.n_universe
from (
    select * from f1
    union all select * from f2
    union all select * from f3
    union all select * from f4
    union all select * from f5
    union all select * from f6
    union all select * from f7
    union all select * from f8
    union all select * from f1s
) f
cross join universe_size u
