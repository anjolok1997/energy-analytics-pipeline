-- Clean, typed, one row per (country, year).
-- Filters out non-country aggregates: OWID mixes real countries with roll-ups
-- like 'World' or 'Europe (Ember)', and only real countries carry a 3-letter
-- ISO code. Kosovo has no ISO code in OWID's file, so it's mapped to XKX first. Also builds a surrogate key for uniqueness testing.
--
-- Source: OWID's catalog energy file. Primary-energy shares use OWID's
-- "total energy supply" method (changed in 2026), so they are not comparable with
-- figures from the legacy file. See docs/changes/owid-catalog-migration.md.

with source as (
    select * from {{ source('raw', 'raw_energy') }}
),

cleaned as (
    select
        country,
        {{ owid_iso('country', 'iso_code') }}                                        as iso_code,
        cast(year as integer)                                                     as year,
        -- dbt.type_float() -> DOUBLE on DuckDB, float8 on Postgres
        cast(population as {{ dbt.type_float() }})                                  as population,
        cast(gdp as {{ dbt.type_float() }})                                         as gdp,
        cast(electricity_generation_twh as {{ dbt.type_float() }})                  as electricity_generation_twh,
        cast(electricity_demand_twh as {{ dbt.type_float() }})                      as electricity_demand_twh,
        cast(electricity_demand_per_capita_kwh as {{ dbt.type_float() }})           as electricity_demand_per_capita_kwh,
        cast(total_energy_per_capita_kwh as {{ dbt.type_float() }})                 as energy_per_capita_kwh,
        cast(total_energy_per_gdp_kwh_per_dollar as {{ dbt.type_float() }})         as energy_intensity_kwh_per_dollar,
        cast(electricity_emissions_mtco2eq as {{ dbt.type_float() }})               as electricity_emissions_mtco2e,
        cast(electricity_carbon_intensity_gco2eq_per_kwh as {{ dbt.type_float() }}) as electricity_carbon_intensity_gco2e_per_kwh,
        -- shares of primary energy (total energy supply)
        cast(renewables_energy_share_pct as {{ dbt.type_float() }})                 as renewables_share_pct,
        cast(low_carbon_energy_share_pct as {{ dbt.type_float() }})                 as low_carbon_share_pct,
        cast(fossil_fuels_energy_share_pct as {{ dbt.type_float() }})               as fossil_share_pct,
        cast(solar_energy_share_pct as {{ dbt.type_float() }})                      as solar_share_pct,
        cast(wind_energy_share_pct as {{ dbt.type_float() }})                       as wind_share_pct,
        -- shares of electricity generation
        cast(renewables_electricity_share_pct as {{ dbt.type_float() }})            as renewables_electricity_share_pct,
        cast(low_carbon_electricity_share_pct as {{ dbt.type_float() }})            as low_carbon_electricity_share_pct,
        cast(fossil_fuels_electricity_share_pct as {{ dbt.type_float() }})          as fossil_electricity_share_pct,
        _loaded_at,
        _source_sha256
    from source
    -- keep only real countries (3-letter ISO code), drop aggregates
    where {{ owid_iso('country', 'iso_code') }} is not null
      and length({{ owid_iso('country', 'iso_code') }}) = 3
)

select
    -- surrogate key: unique per country-year, safe to test
    iso_code || '-' || cast(year as varchar) as energy_key,
    *
from cleaned
