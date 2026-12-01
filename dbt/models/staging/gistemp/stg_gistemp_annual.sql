-- GISTEMP v4 annual global mean (J-D), complete years only, °C vs NASA's 1951-1980 base.
select
    cast(year as integer)                          as year,
    cast(anomaly_c as {{ dbt.type_float() }})      as anomaly_vs_1951_1980_c,
    _loaded_at,
    _source_sha256
from {{ source('raw', 'raw_gistemp') }}
where period = 'J-D'
