-- Kosovo has no ISO code in OWID's CO₂ file; it must be kept as XKX, not dropped.
select 'Kosovo dropped from stg_owid_co2' as problem
where exists (select 1 from {{ source('raw', 'raw_owid_co2') }} where country = 'Kosovo')
  and not exists (select 1 from {{ ref('stg_owid_co2') }} where iso_code = 'XKX')
