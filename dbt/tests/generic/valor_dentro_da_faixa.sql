{#
  Teste genérico: cada valor precisa estar na faixa plausível da sua série,
  definida no seed `series` (valor_min, valor_max). Pega erro de unidade e lixo da fonte.
#}
{% test valor_dentro_da_faixa(model, column_name) %}
select m.*
from {{ model }} as m
join {{ ref('series') }} as s using (serie_id)
where m.{{ column_name }} < s.valor_min or m.{{ column_name }} > s.valor_max
{% endtest %}
