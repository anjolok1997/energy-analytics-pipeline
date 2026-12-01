-- Claim guard F6: at least 10 ranked grids got cleaner per kWh while their power-sector
-- emissions rose (default window, >= 5 TWh floor).
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}
select 'F6 no longer true' as problem
from {{ ref('mart_findings') }}
where finding_id = 'F6' and window_start = {{ var('window_start') }} and not (k >= 10)
union all
select 'F6 missing' where not exists (select 1 from {{ ref('mart_findings') }} where finding_id = 'F6')
