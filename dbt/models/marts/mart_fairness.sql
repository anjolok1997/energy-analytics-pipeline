-- Q4 / F7: who emits more than their share of the world's population?
-- Shares are of the universe countries (>= 1M people) with data, latest year of each basis:
-- production (fossil CO₂, latest OWID year) and consumption (latest consumption year).
-- Population from OWID's CO₂ file, so both shares come from one source per basis.
-- Cumulative CO₂ counts since each country's first year of data (1750 at the earliest).

with ends as (
    select
        max(case when co2_mt is not null then year end)              as prod_year,
        max(case when consumption_co2_mt is not null then year end)  as cons_year
    from {{ ref('stg_owid_co2') }}
),

bases as (
    select 'production' as basis, s.iso_code, s.year, s.population, s.co2_mt as co2,
           s.cumulative_co2_mt
    from {{ ref('stg_owid_co2') }} s, ends e
    where s.year = e.prod_year and s.co2_mt is not null and s.population > 0
    union all
    select 'consumption', s.iso_code, s.year, s.population, s.consumption_co2_mt, null
    from {{ ref('stg_owid_co2') }} s, ends e
    where s.year = e.cons_year and s.consumption_co2_mt is not null and s.population > 0
),

u as (
    select b.*, c.country
    from bases b
    join {{ ref('int_country_conformed') }} c on c.iso_code = b.iso_code and c.in_universe
),

shares as (
    select
        u.*,
        100.0 * population / sum(population) over (partition by basis) as population_share_pct,
        100.0 * co2 / sum(co2) over (partition by basis)                as co2_share_pct,
        100.0 * cumulative_co2_mt / sum(cumulative_co2_mt) over (partition by basis)
                                                                       as cumulative_co2_share_pct,
        co2 * 1e6 / population                                         as co2_per_capita_t,
        count(*) over (partition by basis)                             as n_countries
    from u
)

select
    iso_code || '-' || basis as fairness_key,
    shares.*,
    co2_share_pct > population_share_pct as above_population_share
from shares
