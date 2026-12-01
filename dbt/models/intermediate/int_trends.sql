-- Trend fits per (country, metric, window), as on the Methods & caveats page (site/src/methods.md):
--   primary:    log-linear OLS slope over all years in the window, reported as
--               (e^b - 1) * 100 %/yr, with a 95% interval (t distribution, n - 2 df)
--   robustness: Theil-Sen slope on ln(x) (median of pairwise slopes), and the
--               CAGR between the 3-year averages at each end of the window.
-- coverage = years with data / years in the window.

with obs as (
    select
        s.iso_code, w.metric, w.window_start, w.window_end,
        cast(s.year as {{ dbt.type_float() }}) as t,
        s.value,
        ln(s.value) as y
    from {{ ref('int_country_year_series') }} s
    join {{ ref('int_trend_windows') }} w
      on s.metric = w.metric
     and s.year between w.window_start and w.window_end
),

ols as (
    select
        iso_code, metric, window_start, window_end,
        count(*)               as n_years,
        regr_slope(y, t)       as b,
        regr_sxx(y, t)         as sxx,
        regr_syy(y, t)         as syy,
        regr_sxy(y, t)         as sxy
    from obs
    group by iso_code, metric, window_start, window_end
),

pairs as (
    select
        a.iso_code, a.metric, a.window_start, a.window_end,
        (b.y - a.y) / (b.t - a.t) as pair_slope
    from obs a
    join obs b
      on a.iso_code = b.iso_code and a.metric = b.metric
     and a.window_start = b.window_start and a.window_end = b.window_end
     and a.t < b.t
),

theil_sen as (
    select iso_code, metric, window_start, window_end, {{ median('pair_slope') }} as ts_b
    from pairs
    group by iso_code, metric, window_start, window_end
),

ranked as (
    select
        obs.*,
        row_number() over (partition by iso_code, metric, window_start, window_end order by t)      as rn_asc,
        row_number() over (partition by iso_code, metric, window_start, window_end order by t desc) as rn_desc
    from obs
),

end_avgs as (
    select
        iso_code, metric, window_start, window_end,
        avg(case when rn_asc  <= 3 then value end) as first3_avg,
        avg(case when rn_asc  <= 3 then t end)     as first3_year,
        avg(case when rn_desc <= 3 then value end) as last3_avg,
        avg(case when rn_desc <= 3 then t end)     as last3_year,
        max(case when rn_desc = 1 then t end)      as last_year,
        max(case when rn_desc = 1 then value end)  as last_value
    from ranked
    group by iso_code, metric, window_start, window_end
),

fit as (
    select
        o.*,
        case when o.n_years > 2 and o.sxx > 0
             then sqrt(greatest(o.syy - o.sxy * o.sxy / o.sxx, 0) / (o.n_years - 2) / o.sxx)
        end                                         as se_b,
        tc.t_975
    from ols o
    left join {{ ref('t_critical_95') }} tc on tc.df = o.n_years - 2
)

select
    f.iso_code || '-' || f.metric || '-' || cast(f.window_start as varchar) || '-' || cast(f.window_end as varchar)
                                                            as trend_key,
    f.iso_code, f.metric, f.window_start, f.window_end,
    f.n_years,
    f.n_years * 1.0 / (f.window_end - f.window_start + 1)  as coverage,
    (exp(f.b) - 1) * 100                                    as trend_pct_yr,
    (exp(f.b - f.t_975 * f.se_b) - 1) * 100                 as trend_ci_low,
    (exp(f.b + f.t_975 * f.se_b) - 1) * 100                 as trend_ci_high,
    (exp(ts.ts_b) - 1) * 100                                as theil_sen_pct_yr,
    case when e.first3_avg > 0 and e.last3_year > e.first3_year
         then (power(e.last3_avg / e.first3_avg, 1.0 / (e.last3_year - e.first3_year)) - 1) * 100
    end                                                     as end_avg_cagr_pct_yr,
    e.first3_avg,
    e.last3_avg,
    e.last3_avg - e.first3_avg                              as change_end_avgs,
    cast(e.last_year as integer)                            as last_year,
    e.last_value
from fit f
left join theil_sen ts using (iso_code, metric, window_start, window_end)
left join end_avgs e using (iso_code, metric, window_start, window_end)
