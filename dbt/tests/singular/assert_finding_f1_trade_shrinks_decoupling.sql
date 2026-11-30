-- Claim guard F1: on the same years and countries, the consumption-based share of
-- absolute decouplers is smaller than the production-based one (both windows).
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}

select 'F1 missing' as problem
where not exists (select 1 from {{ ref('mart_findings') }} where finding_id = 'F1')
union all
select 'F1 no longer true: ' || cast(window_start as varchar)
from {{ ref('mart_findings') }}
where finding_id = 'F1' and not (value_2 < value_1)
