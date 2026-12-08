-- Ember power sector, one row per (area, year): countries (ISO 3 code) and the World
-- row (iso_code 'WORLD'). Lifecycle emissions and intensity, as published by Ember.

with src as (
    select * from {{ source('raw', 'raw_ember') }}
    where area_type = 'Country or economy' or area = 'World'
),

pivoted as (
    select
        case when area = 'World' then 'WORLD' else iso3 end                                as iso_code,
        max(area)                                                                          as area,
        cast(year as integer)                                                              as year,
        max(case when electricity_source = 'Total generation' then generation_twh end)     as generation_twh,
        max(case when electricity_source = 'Demand' then generation_twh end)               as demand_twh,
        max(case when electricity_source = 'Total generation' then emissions_mtco2e end)   as emissions_mtco2e,
        max(case when electricity_source = 'Total generation' then intensity_gco2e_per_kwh end)
                                                                                           as intensity_gco2e_per_kwh,
        -- Ember's shares are rounded per source, so a 100%-clean grid can sum to 100.001%:
        -- cap at 100 so no page shows a share above 100%.
        least(max(case when electricity_source = 'Clean' then share_of_generation_pct end), 100)
                                                                                           as clean_share_pct,
        least(max(case when electricity_source = 'Fossil' then share_of_generation_pct end), 100)
                                                                                           as fossil_share_pct,
        least(max(case when electricity_source = 'Wind and solar' then share_of_generation_pct end), 100)
                                                                                           as wind_solar_share_pct,
        max(_loaded_at)                                                                    as _loaded_at,
        max(_source_sha256)                                                                as _source_sha256
    from src
    group by 1, 3
)

select
    iso_code || '-' || cast(year as varchar) as ember_key,
    pivoted.*
from pivoted
where iso_code is not null
