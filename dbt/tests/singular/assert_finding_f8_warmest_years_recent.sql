-- Claim guard F8: the n warmest years in GISTEMP are all 2015 or later, where
-- n = latest complete year - 2014.
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}
with n as (select max(year) - 2014 as n from {{ ref('mart_warming_context') }})
select year, warmest_rank
from {{ ref('mart_warming_context') }}, n
where warmest_rank <= n.n and year < 2015
