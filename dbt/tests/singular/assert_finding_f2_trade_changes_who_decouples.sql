-- Claim guard F2: at least 20% of production-absolute decouplers are not absolute
-- on a consumption basis (default window).
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}

select 'F2 missing' as problem
where not exists (select 1 from {{ ref('mart_findings') }} where finding_id = 'F2')
union all
select 'F2 no longer true'
from {{ ref('mart_findings') }}
where finding_id = 'F2' and window_start = {{ var('window_start') }}
  and not (n_countries > 0 and k * 1.0 / n_countries >= 0.2)
