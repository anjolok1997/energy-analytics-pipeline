-- Claim guard F3: the top 10 by %/yr and the top 10 by Mt cut share at most 6
-- countries (default window, clear falls only).
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}

select 'F3 missing' as problem
where not exists (select 1 from {{ ref('mart_findings') }} where finding_id = 'F3')
union all
select 'F3 no longer true'
from {{ ref('mart_findings') }}
where finding_id = 'F3' and window_start = {{ var('window_start') }} and not (k <= 6)
