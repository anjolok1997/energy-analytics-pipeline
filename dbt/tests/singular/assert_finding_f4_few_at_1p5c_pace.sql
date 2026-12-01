-- Claim guard F4: at most 5% of ranked countries cut production CO₂ at the global
-- average 1.5 °C pace or faster (default window).
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}
select 'F4 no longer true' as problem
from {{ ref('mart_findings') }}
where finding_id = 'F4' and window_start = {{ var('window_start') }}
  and not (k <= 0.05 * n_countries)
union all
select 'F4 missing' where not exists (select 1 from {{ ref('mart_findings') }} where finding_id = 'F4')
