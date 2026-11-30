-- F2 detail: countries whose absolute-decoupling status differs between the
-- production and consumption bases, on the common years and common countries
-- (both bases classified, window end = latest consumption year). This table goes
-- under the F2 sentence; the sentence itself names no countries.

with cons_end as (
    select max(window_end) as window_end
    from {{ ref('int_trend_windows') }} where metric = 'consumption_co2'
),

both_bases as (
    select
        p.iso_code, p.country, p.window_start, p.window_end,
        p.class_id as production_class_id, p.class_name as production_class_name,
        c.class_id as consumption_class_id, c.class_name as consumption_class_name,
        p.co2_trend_pct_yr as production_co2_trend_pct_yr,
        c.co2_trend_pct_yr as consumption_co2_trend_pct_yr,
        p.gdp_trend_pct_yr,
        p.co2_end_year_mt as production_co2_end_year_mt,
        p.robust and c.robust as robust_both
    from {{ ref('mart_decoupling') }} p
    join {{ ref('mart_decoupling') }} c
      on c.iso_code = p.iso_code and c.window_start = p.window_start
     and c.window_end = p.window_end and c.basis = 'consumption'
    where p.basis = 'production'
      and p.window_end = (select window_end from cons_end)
      and p.class_id <> 7 and c.class_id <> 7
)

select
    iso_code || '-' || cast(window_start as varchar) as f2_key,
    case when production_class_id = 1 then 'absolute on production only'
         else 'absolute on consumption only' end      as direction,
    both_bases.*
from both_bases
where (production_class_id = 1) <> (consumption_class_id = 1)
