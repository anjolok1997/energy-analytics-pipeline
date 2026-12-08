-- Drift check: every finding's numbers must match the values a person last reviewed
-- (seeds/reviewed_findings.csv). Counts must match exactly; shares and trends within
-- 0.05, i.e. the same when rounded for display. When a source update moves a number,
-- this fails the build (so nothing deploys) until a person re-reads the finding's
-- wording against the new data and updates the seed. How: docs/run-it.md.
{{ config(enabled=var('claim_guards'), tags=['claim_guard']) }}

with f as (select * from {{ ref('mart_findings') }}),
r as (select * from {{ ref('reviewed_findings') }}),
joined as (
    select coalesce(f.finding_id, r.finding_id) as finding_id,
           coalesce(f.window_start, r.window_start) as window_start,
           f.finding_id is null as missing_now, r.finding_id is null as not_reviewed,
           f.n_countries as n_now, r.n_countries as n_rev, f.k as k_now, r.k as k_rev,
           f.k2 as k2_now, r.k2 as k2_rev,
           f.value_1 as v1_now, r.value_1 as v1_rev, f.value_2 as v2_now, r.value_2 as v2_rev,
           f.value_3 as v3_now, r.value_3 as v3_rev
    from f
    full outer join r on r.finding_id = f.finding_id and r.window_start = f.window_start
)
select finding_id, window_start,
       case when missing_now then 'finding missing from mart_findings'
            when not_reviewed then 'finding has no reviewed values'
            else 'numbers changed since review: n ' || coalesce(cast(n_now as varchar), 'null')
                 || ', k ' || coalesce(cast(k_now as varchar), 'null')
                 || ', k2 ' || coalesce(cast(k2_now as varchar), 'null')
                 || ', values ' || coalesce(cast(round(cast(v1_now as numeric), 2) as varchar), 'null')
                 || ' / ' || coalesce(cast(round(cast(v2_now as numeric), 2) as varchar), 'null')
                 || ' / ' || coalesce(cast(round(cast(v3_now as numeric), 2) as varchar), 'null') end as problem
from joined
where missing_now or not_reviewed
   or n_now is distinct from n_rev or k_now is distinct from k_rev or k2_now is distinct from k2_rev
   or not (coalesce(abs(v1_now - v1_rev) <= 0.05, v1_now is null and v1_rev is null))
   or not (coalesce(abs(v2_now - v2_rev) <= 0.05, v2_now is null and v2_rev is null))
   or not (coalesce(abs(v3_now - v3_rev) <= 0.05, v3_now is null and v3_rev is null))
