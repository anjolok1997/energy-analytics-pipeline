-- Claim guard F5: since 2015 the world's power intensity fell (interval below 0) and
-- faster than in 2010-2015, while power-sector emissions still rose (interval above 0).
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}
with w as (select * from {{ ref('mart_power_world') }})
select 'F5 no longer true' as problem
where not (
    (select trend_ci_high from w where period = 'late' and metric = 'power_intensity') < 0
    and (select trend_pct_yr from w where period = 'late' and metric = 'power_intensity')
      < (select trend_pct_yr from w where period = 'early' and metric = 'power_intensity')
    and (select trend_ci_low from w where period = 'late' and metric = 'power_emissions') > 0
)
