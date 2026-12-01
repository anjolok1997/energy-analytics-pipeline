-- One row per country in OWID's CO₂ file, matched to the World Bank country list.
-- The ranking universe is countries with at least min_population people in 2010
-- (World Bank population; OWID's for countries the World Bank doesn't list, e.g. Taiwan).

with owid as (
    select
        iso_code,
        max(country)                                         as country,
        max(case when year = 2010 then population end)       as owid_population_2010
    from {{ ref('stg_owid_co2') }}
    group by iso_code
),

wb as (
    select
        iso_code,
        max(country_name)                                    as wb_name,
        max(region)                                          as region,
        max(income_group)                                    as income_group,
        max(case when year = 2010 then population end)       as wb_population_2010
    from {{ ref('stg_worldbank') }}
    group by iso_code
)

select
    o.iso_code,
    o.country,
    w.region,
    w.income_group,
    w.iso_code is not null                                                    as in_world_bank,
    coalesce(w.wb_population_2010, o.owid_population_2010)                    as population_2010,
    coalesce(w.wb_population_2010, o.owid_population_2010) >= {{ var('min_population') }}
                                                                              as in_universe
from owid o
left join wb w on o.iso_code = w.iso_code
