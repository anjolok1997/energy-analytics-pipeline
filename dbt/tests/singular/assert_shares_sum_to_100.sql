-- Fairness shares are shares of the countries with data, so they add up to 100.
select basis, sum(population_share_pct) as pop, sum(co2_share_pct) as co2
from {{ ref('mart_fairness') }}
group by basis
having abs(sum(population_share_pct) - 100) > 0.01 or abs(sum(co2_share_pct) - 100) > 0.01
