-- Kosovo has no ISO code in OWID's energy file; it must be kept as XKX, not dropped.
select 'Kosovo dropped from stg_energy' as problem
where exists (select 1 from {{ source('raw', 'raw_energy') }} where country = 'Kosovo')
  and not exists (select 1 from {{ ref('stg_energy') }} where iso_code = 'XKX')
