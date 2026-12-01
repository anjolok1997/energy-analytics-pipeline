-- NOAA CPC RONI by 3-month season. The latest 2 seasons are provisional: CPC says values
-- may change up to two months after first posting.
with s as (
    select
        cast(year as integer)                      as year,
        season,
        cast(season_index as integer)              as season_index,
        cast(roni_c as {{ dbt.type_float() }})     as roni_c,
        row_number() over (order by cast(year as integer) desc, cast(season_index as integer) desc) as recency,
        _loaded_at,
        _source_sha256
    from {{ source('raw', 'raw_noaa_roni') }}
)
select
    cast(year as varchar) || '-' || season          as roni_key,
    year, season, season_index, roni_c,
    recency <= 2                                    as provisional,
    case when roni_c >= 0.5 then 'El Niño'
         when roni_c <= -0.5 then 'La Niña'
         else 'Neutral' end                         as enso_phase,
    _loaded_at,
    _source_sha256
from s
