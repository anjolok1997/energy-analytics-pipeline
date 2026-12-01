-- Baseline test (Part C): every temperature column in the climate models must declare its
-- baseline in its `meta`, so no chart can mix two baselines without saying so.
{% set missing = [] %}
{% if execute %}
  {% for node in graph.nodes.values()
       if node.resource_type == 'model' and node.name in ['mart_warming_context', 'stg_gistemp_annual', 'stg_noaa_roni'] %}
    {% set documented = node.columns.keys() | list %}
    {% for col_name, col in node.columns.items() %}
      {% if ('anomaly' in col_name or col_name.endswith('_c')) and not col.meta.get('baseline') %}
        {% do missing.append(node.name ~ '.' ~ col_name) %}
      {% endif %}
    {% endfor %}
    {% if node.name == 'mart_warming_context' %}
      {% for required in ['anomaly_vs_1951_1980_c', 'anomaly_vs_1880_1900_c', 'rebase_shift_c', 'anomaly_10yr_mean_vs_1880_1900_c'] %}
        {% if required not in documented %}{% do missing.append(node.name ~ '.' ~ required ~ ' (undocumented)') %}{% endif %}
      {% endfor %}
    {% endif %}
  {% endfor %}
{% endif %}
{% for m in missing %}
select '{{ m }}' as column_without_baseline_meta {% if not loop.last %}union all{% endif %}
{% else %}
select 'ok' as column_without_baseline_meta where 1 = 0
{% endfor %}
