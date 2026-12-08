-- F1 sensitivity: which single borderline country could reverse finding F1?
-- Same countries and years as F1 (classified on both bases, window end = latest
-- consumption year). A country is borderline for absolute decoupling on a basis when its
-- CO₂ trend is within boundary_margin of the -flat_band line (or its GDP trend within
-- boundary_margin of +flat_band) while the other condition holds. For each one, F1 is
-- recomputed with that country classed the other way (into or out of absolute
-- decoupling) on that basis; reverses_f1 = the consumption share is then no longer
-- smaller than the production share.

{% set b = var('flat_band') %}
{% set m = var('boundary_margin') %}

with cons_end as (
    select max(window_end) as window_end
    from {{ ref('int_trend_windows') }} where metric = 'consumption_co2'
),

common as (
    select
        p.iso_code, p.country, p.window_start, p.window_end,
        p.gdp_trend_pct_yr                         as gdp_trend,
        p.co2_trend_pct_yr                         as prod_trend,
        c.co2_trend_pct_yr                         as cons_trend,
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

totals as (
    select
        window_start,
        sum(prod_mt)                                              as prod_total,
        sum(case when prod_class = 1 then prod_mt else 0 end)     as prod_abs,
        sum(cons_mt)                                              as cons_total,
        sum(case when cons_class = 1 then cons_mt else 0 end)     as cons_abs
    from common
    group by window_start
),

borderline as (
    select iso_code, country, window_start, window_end, gdp_trend,
           'consumption' as basis, cons_trend as co2_trend, cons_class = 1 as is_absolute, cons_mt as mt
    from common
    where (abs(cons_trend + {{ b }}) <= {{ m }} and gdp_trend > {{ b }})
       or (abs(gdp_trend - {{ b }}) <= {{ m }} and cons_trend < -{{ b }})
    union all
    select iso_code, country, window_start, window_end, gdp_trend,
           'production' as basis, prod_trend as co2_trend, prod_class = 1 as is_absolute, prod_mt as mt
    from common
    where (abs(prod_trend + {{ b }}) <= {{ m }} and gdp_trend > {{ b }})
       or (abs(gdp_trend - {{ b }}) <= {{ m }} and prod_trend < -{{ b }})
),

recomputed as (
    select
        bl.*,
        100.0 * t.prod_abs / t.prod_total                                         as f1_production_pct,
        100.0 * t.cons_abs / t.cons_total                                         as f1_consumption_pct,
        100.0 * (t.prod_abs + case when bl.basis = 'production'
                                   then (case when bl.is_absolute then -bl.mt else bl.mt end) else 0 end)
              / t.prod_total                                                      as production_pct_if_flipped,
        100.0 * (t.cons_abs + case when bl.basis = 'consumption'
                                   then (case when bl.is_absolute then -bl.mt else bl.mt end) else 0 end)
              / t.cons_total                                                      as consumption_pct_if_flipped
    from borderline bl
    join totals t on t.window_start = bl.window_start
)

select
    iso_code || '-' || basis || '-' || cast(window_start as varchar) as f1_sensitivity_key,
    recomputed.*,
    not (consumption_pct_if_flipped < production_pct_if_flipped)      as reverses_f1
from recomputed
