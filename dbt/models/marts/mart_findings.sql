-- Findings F1-F3 (05-methods-notes.md §6, revision 2), one row per finding and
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
)

select f.*, u.n_universe
from (
    select * from f1
    union all select * from f2
    union all select * from f3
) f
cross join universe_size u
