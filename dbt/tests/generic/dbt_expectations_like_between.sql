{# Teste genérico simples: valores não nulos precisam estar entre min_value e max_value. #}
{% test dbt_expectations_like_between(model, column_name, min_value, max_value) %}
select *
from {{ model }}
where {{ column_name }} is not null
  and ({{ column_name }} < {{ min_value }} or {{ column_name }} > {{ max_value }})
{% endtest %}
