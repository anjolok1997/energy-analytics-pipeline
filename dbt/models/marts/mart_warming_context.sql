-- Q5: global mean surface temperature, rebased by us from NASA's 1951-1980 base to the
-- 1880-1900 average (GISTEMP starts in 1880, so 1850-1900 isn't possible). The offset is
-- recomputed on every run from the data, never hard-coded (04-climate-context.md Part C).
-- Context, not cause: the site does no attribution.

with offset_ as (
    select avg(anomaly_vs_1951_1980_c) as base_1880_1900
    from {{ ref('stg_gistemp_annual') }}
    where year between 1880 and 1900
)

select
    g.year,
    g.anomaly_vs_1951_1980_c,
    g.anomaly_vs_1951_1980_c - o.base_1880_1900                                   as anomaly_vs_1880_1900_c,
    -o.base_1880_1900                                                             as rebase_shift_c,
    rank() over (order by g.anomaly_vs_1951_1980_c desc)                          as warmest_rank,
    avg(g.anomaly_vs_1951_1980_c - o.base_1880_1900) over (
        order by g.year rows between 9 preceding and current row)                 as anomaly_10yr_mean_vs_1880_1900_c
from {{ ref('stg_gistemp_annual') }} g
cross join offset_ o
