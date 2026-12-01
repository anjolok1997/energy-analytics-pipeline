-- World Bank WDI, one row per (country, year). Aggregates (regions, income groups,
-- "World") are dropped using the World Bank's own country list.
-- GDP: PPP, constant 2021 international $ (NY.GDP.MKTP.PP.KD). GDP comes from the
-- World Bank only (one GDP series across the project).

with source as (
    select * from {{ source('raw', 'raw_worldbank') }}
)

select
    iso3 || '-' || cast(cast(year as integer) as varchar)   as wb_key,
    iso3                                                    as iso_code,
    country_name,
    region,
    income_group,
    cast(year as integer)                                   as year,
    cast(population as {{ dbt.type_float() }})              as population,
    cast(gdp_ppp_const2021 as {{ dbt.type_float() }})       as gdp_ppp_const2021,
    _loaded_at,
    _source_sha256
from source
where not cast(is_aggregate as boolean)
