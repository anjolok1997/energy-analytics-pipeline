-- Taiwan (not in the World Bank list) and Venezuela (no World Bank PPP GDP) must be
-- n/a with a reason in the decoupling mart, never classified or silently dropped.
select iso_code || ' not n/a with a reason' as problem
from {{ ref('mart_decoupling') }}
where iso_code in ('TWN', 'VEN') and (class_id <> 7 or na_reason is null)
