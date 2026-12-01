-- Claim guard F7: countries above their population share emit at least 1.5x their share
-- of people (production basis).
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}
select 'F7 no longer true' as problem
from {{ ref('mart_findings') }}
where finding_id = 'F7' and not (value_2 >= 1.5 * value_1)
union all
select 'F7 missing' where not exists (select 1 from {{ ref('mart_findings') }} where finding_id = 'F7')
