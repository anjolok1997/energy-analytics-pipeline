-- Aggregates (World, regions, income groups) never enter the ranking universe.
select *
from {{ ref('int_country_conformed') }}
where in_universe and (length(iso_code) <> 3 or country in ('World', 'Europe', 'Asia', 'Africa'))
