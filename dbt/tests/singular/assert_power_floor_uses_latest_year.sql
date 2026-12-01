-- The 5 TWh floor must use each country's latest available generation year. A country
-- that generated more than 50 TWh in any year since 2020 must never be "not ranked"
-- for being too small (the bug the Researcher found in the prototype).
select p.iso_code, p.window_start, p.not_ranked_reason
from {{ ref('mart_power_carbon_intensity') }} p
where p.not_ranked_reason like 'generates less than%'
  and exists (
      select 1 from {{ ref('stg_ember') }} e
      where e.iso_code = p.iso_code and e.year >= 2020 and e.generation_twh > 50
  )
