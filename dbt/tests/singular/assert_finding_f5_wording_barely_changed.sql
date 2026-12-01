-- Wording guard for F5: the sentence says 2010-2015 "barely changed". That's only true
-- while that interval includes 0. If this fails, a person rewrites the sentence.
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}
select 'F5 wording: 2010-2015 interval no longer includes 0' as problem
from {{ ref('mart_power_world') }}
where period = 'early' and metric = 'power_intensity'
  and not (trend_ci_low <= 0 and trend_ci_high >= 0)
