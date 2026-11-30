-- Same check for electricity generation, as a warning above 5 points. Why not an
-- error at 1 point like the primary-energy test: in OWID's Sept 2026 catalog
-- file, 103 country-years are more than 1 point off 100, and the largest gap is
-- 3.8 points (the Netherlands in the 1980s). 5 points sits above everything OWID
-- publishes today, so a warning here means something new upstream.
{{ config(severity='warn') }}

select iso_code, year, low_carbon_electricity_share_pct, fossil_electricity_share_pct
from {{ ref('stg_energy') }}
where low_carbon_electricity_share_pct is not null
  and fossil_electricity_share_pct is not null
  and abs(low_carbon_electricity_share_pct + fossil_electricity_share_pct - 100) > 5
