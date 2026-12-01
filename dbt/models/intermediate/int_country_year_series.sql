-- Long series for the trend fits: (country, year, metric, value), positive values only
-- (the fits use logs). GDP is World Bank only (D-10).

{% set owid_metrics = {
    'co2': 'co2_mt',
    'co2_per_capita': 'co2_per_capita_t',
    'consumption_co2': 'consumption_co2_mt',
} %}

{% for metric, col in owid_metrics.items() %}
select iso_code, year, '{{ metric }}' as metric, {{ col }} as value
from {{ ref('stg_owid_co2') }}
where {{ col }} > 0
union all
{% endfor %}
select iso_code, year, 'gdp' as metric, gdp_ppp_const2021 as value
from {{ ref('stg_worldbank') }}
where gdp_ppp_const2021 > 0
