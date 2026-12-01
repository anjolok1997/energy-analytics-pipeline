-- OWID CO₂ (Global Carbon Budget release), one row per (country, year).
-- Real countries only (3-letter ISO code; Kosovo mapped to XKX, as in stg_energy).
-- Units: Mt CO₂ and t CO₂ per person. Fossil fuels + cement, excluding land use.

with source as (
    select * from {{ source('raw', 'raw_owid_co2') }}
),

cleaned as (
    select
        country,
        {{ owid_iso('country', 'iso_code') }}                       as iso_code,
        cast(year as integer)                                       as year,
        cast(population as {{ dbt.type_float() }})                  as population,
        cast(co2 as {{ dbt.type_float() }})                         as co2_mt,
        cast(co2_per_capita as {{ dbt.type_float() }})              as co2_per_capita_t,
        cast(consumption_co2 as {{ dbt.type_float() }})             as consumption_co2_mt,
        cast(consumption_co2_per_capita as {{ dbt.type_float() }})  as consumption_co2_per_capita_t,
        cast(cumulative_co2 as {{ dbt.type_float() }})              as cumulative_co2_mt,
        _loaded_at,
        _source_sha256
    from source
    where {{ owid_iso('country', 'iso_code') }} is not null
      and length({{ owid_iso('country', 'iso_code') }}) = 3
)

select
    iso_code || '-' || cast(year as varchar) as co2_key,
    *
from cleaned
