-- The World row drives finding F5; if Ember renames it, fail loudly.
select 'no World row in stg_ember' as problem
where not exists (select 1 from {{ ref('stg_ember') }} where iso_code = 'WORLD')
