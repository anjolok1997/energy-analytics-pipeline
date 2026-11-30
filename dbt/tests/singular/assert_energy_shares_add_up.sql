-- Low-carbon + fossil should cover all primary energy. More than 1 point off
-- means a broken column or a unit change upstream.
select iso_code, year, low_carbon_share_pct, fossil_share_pct,
       low_carbon_share_pct + fossil_share_pct as total_pct
from {{ ref('stg_energy') }}
where low_carbon_share_pct is not null
  and fossil_share_pct is not null
  and abs(low_carbon_share_pct + fossil_share_pct - 100) > 1
