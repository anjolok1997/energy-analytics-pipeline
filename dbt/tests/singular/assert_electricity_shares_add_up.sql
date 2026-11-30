-- Same check for electricity generation. OWID's electricity shares can be a few
-- points off 100 (about 100 country-years are 1-4 points off in the Sept 2026
-- file), so this warns above 5 points rather than failing the build.
{{ config(severity='warn') }}

select iso_code, year, low_carbon_electricity_share_pct, fossil_electricity_share_pct
from {{ ref('stg_energy') }}
where low_carbon_electricity_share_pct is not null
  and fossil_electricity_share_pct is not null
  and abs(low_carbon_electricity_share_pct + fossil_electricity_share_pct - 100) > 5
