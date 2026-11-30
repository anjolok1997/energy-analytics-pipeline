-- Every universe country appears exactly once per basis and window.
with expected as (
    select count(*) as n from {{ ref('int_country_conformed') }} where in_universe
)
select d.basis, d.window_start, d.window_end, count(*) as n_rows, max(e.n) as n_expected
from {{ ref('mart_decoupling') }} d
cross join expected e
group by d.basis, d.window_start, d.window_end
having count(*) <> max(e.n)
