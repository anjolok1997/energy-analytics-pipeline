-- Baseline test (04-climate-context.md Part C): after rebasing, the 1880-1900 mean is 0.
select avg(anomaly_vs_1880_1900_c) as mean_1880_1900
from {{ ref('mart_warming_context') }}
where year between 1880 and 1900
having abs(avg(anomaly_vs_1880_1900_c)) > 0.005
