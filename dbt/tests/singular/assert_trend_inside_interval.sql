-- The OLS trend must sit inside its own 95% interval.
select *
from {{ ref('int_trends') }}
where trend_ci_low is not null
  and not (trend_ci_low <= trend_pct_yr + 1e-9 and trend_pct_yr <= trend_ci_high + 1e-9)
