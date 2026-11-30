{#
  Fails for rows where the column is outside [min_value, max_value].
  Nulls pass (completeness is a separate test). Use for ranges like shares
  (0-100), intensities and non-negative quantities.
#}
{% test value_between(model, column_name, min_value=none, max_value=none) %}
select *
from {{ model }}
where {{ column_name }} is not null
  and (
      1 = 0
      {% if min_value is not none %} or {{ column_name }} < {{ min_value }} {% endif %}
      {% if max_value is not none %} or {{ column_name }} > {{ max_value }} {% endif %}
  )
{% endtest %}
