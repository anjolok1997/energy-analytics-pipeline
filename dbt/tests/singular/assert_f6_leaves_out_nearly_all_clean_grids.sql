-- F6 rule: grids at least clean_grid_pct clean (latest year) are never counted as
-- "cleaner per kWh but rising emissions"; their lifecycle-emissions rise is new hydro or
-- nuclear, not fossil power. Also: no electricity share above 100%.
select iso_code, window_start, 'clean grid counted in F6' as problem
from {{ ref('mart_power_carbon_intensity') }}
where cleaner_but_rising and latest_clean_share_pct >= {{ var('clean_grid_pct') }}
union all
select iso_code, window_start, 'clean share above 100%'
from {{ ref('mart_power_carbon_intensity') }}
where latest_clean_share_pct > 100 or latest_fossil_share_pct > 100
