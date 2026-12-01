-- F5: the world's power-sector carbon intensity and emissions (Ember's World row), trends
-- over 2010-2015 and 2015 -> latest year: log-linear OLS with a 95% interval, as in
-- int_trends (which only has windows starting 2010/2015 and ending at the latest year).

with series as (
    select metric, cast(year as {{ dbt.type_float() }}) as t, ln(value) as y
    from {{ ref('int_country_year_series') }}
    where iso_code = 'WORLD' and metric in ('power_intensity', 'power_emissions')
),

latest as (select max(t) as last_t from series),

windows as (
    select 'early' as period, 2010.0 as w_start, 2015.0 as w_end
    union all
    select 'late' as period, 2015.0 as w_start, (select last_t from latest) as w_end
),

fit as (
    select
        w.period, s.metric, cast(w.w_start as integer) as window_start, cast(w.w_end as integer) as window_end,
        count(*) as n_years, regr_slope(s.y, s.t) as b,
        regr_sxx(s.y, s.t) as sxx, regr_syy(s.y, s.t) as syy, regr_sxy(s.y, s.t) as sxy
    from windows w
    join series s on s.t between w.w_start and w.w_end
    group by 1, 2, 3, 4
),

with_se as (
    select fit.*,
           sqrt(greatest(syy - sxy * sxy / sxx, 0) / (n_years - 2) / sxx) as se_b,
           tc.t_975
    from fit
    left join {{ ref('t_critical_95') }} tc on tc.df = fit.n_years - 2
)

select
    period || '-' || metric                      as power_world_key,
    period, metric, window_start, window_end, n_years,
    (exp(b) - 1) * 100                           as trend_pct_yr,
    (exp(b - t_975 * se_b) - 1) * 100            as trend_ci_low,
    (exp(b + t_975 * se_b) - 1) * 100            as trend_ci_high
from with_se
