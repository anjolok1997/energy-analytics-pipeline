-- Data freshness: fails if the newest year with renewables data is more than
-- max_data_lag_years behind the current year. OWID publishes energy data about
-- once a year, so a lag of 1-2 years is normal. (dbt source freshness separately
-- checks that the pipeline itself ran recently.)
select max(year) as latest_data_year
from {{ ref('stg_energy') }}
where renewables_share_pct is not null
having max(year) < {{ modules.datetime.date.today().year }} - {{ var('max_data_lag_years', 3) }}
