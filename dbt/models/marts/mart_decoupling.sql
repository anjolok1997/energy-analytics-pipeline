-- Q2: GDP trend vs CO₂ trend per country, basis (production / consumption) and window.
-- Every universe country gets exactly one of 7 classes per basis and window
-- (see the Methods & caveats page (site/src/methods.md)). Class 7 = n/a, always with a reason.
--   robust = same class from Theil-Sen as from OLS, same class in the 2015 window
--            (same end year), and no trend within boundary_margin of a class boundary.

{% set b = var('flat_band') %}
{% set m = var('boundary_margin') %}

with bases as (
    select 'production' as basis, 'co2' as metric
    union all
    select 'consumption' as basis, 'consumption_co2' as metric
),

windows as (
    select distinct metric, window_start, window_end from {{ ref('int_trend_windows') }}
),

base as (
    select
        c.iso_code, c.country, c.region, c.income_group, c.in_world_bank,
        bs.basis, w.window_start, w.window_end,
        g.trend_pct_yr        as gdp_trend_pct_yr,
        g.theil_sen_pct_yr    as gdp_theil_sen_pct_yr,
        g.coverage            as gdp_coverage,
        e.trend_pct_yr        as co2_trend_pct_yr,
        e.trend_ci_low        as co2_trend_ci_low,
        e.trend_ci_high       as co2_trend_ci_high,
        e.theil_sen_pct_yr    as co2_theil_sen_pct_yr,
        e.coverage            as co2_coverage,
        case when e.last_year = w.window_end then e.last_value end as co2_end_year_mt
    from {{ ref('int_country_conformed') }} c
    cross join bases bs
    join windows w on w.metric = bs.metric
    left join {{ ref('int_trends') }} e
      on e.iso_code = c.iso_code and e.metric = bs.metric
     and e.window_start = w.window_start and e.window_end = w.window_end
    left join {{ ref('int_trends') }} g
      on g.iso_code = c.iso_code and g.metric = 'gdp'
     and g.window_start = w.window_start and g.window_end = w.window_end
    where c.in_universe
),

classified as (
    select
        base.*,
        case
            when not in_world_bank then 'no World Bank GDP (not in the World Bank country list)'
            when gdp_coverage is null then 'no World Bank GDP data'
            when gdp_coverage < {{ var('min_coverage') }} then 'World Bank GDP missing for more than 20% of the years'
            when co2_coverage is null then basis || '-based CO₂ not available'
            when co2_coverage < {{ var('min_coverage') }} then basis || '-based CO₂ missing for more than 20% of the years'
        end as na_reason
    from base
),

with_class as (
    select
        classified.*,
        case when na_reason is not null then 7
             else {{ decoupling_class('gdp_trend_pct_yr', 'co2_trend_pct_yr') }} end            as class_id,
        case when na_reason is not null then 7
             else {{ decoupling_class('gdp_theil_sen_pct_yr', 'co2_theil_sen_pct_yr') }} end    as class_id_theil_sen,
        case when na_reason is null and (
                 abs(co2_trend_pct_yr + {{ b }}) <= {{ m }}
              or abs(co2_trend_pct_yr - {{ b }}) <= {{ m }}
              or abs(gdp_trend_pct_yr - {{ b }}) <= {{ m }}
              or (gdp_trend_pct_yr > {{ b }} and abs(co2_trend_pct_yr - gdp_trend_pct_yr) <= {{ m }})
             ) then true else false end                                                      as near_boundary
    from classified
)

select
    w.iso_code || '-' || w.basis || '-' || cast(w.window_start as varchar) || '-' || cast(w.window_end as varchar)
                                                                    as decoupling_key,
    w.*,
    {{ decoupling_class_name('w.class_id') }}                       as class_name,
    s.class_id                                                      as class_id_sensitivity,
    case
        when w.class_id = 7 then null
        else w.class_id = w.class_id_theil_sen
             and w.class_id = coalesce(s.class_id, -1)
             and not w.near_boundary
    end                                                             as robust
from with_class w
left join with_class s
  on s.iso_code = w.iso_code and s.basis = w.basis and s.window_end = w.window_end
 and s.window_start = {{ var('sensitivity_start') }}
