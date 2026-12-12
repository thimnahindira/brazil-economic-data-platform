{#
  Acumula taxas percentuais por capitalização composta: (1+a)(1+b)... - 1.
  Produto via soma de logaritmos, que funciona como agregação ou, com `janela`,
  como função de janela (ex.: acumulado em 12 meses).
#}
{% macro acumular_pct(coluna, janela=none) -%}
    (exp(sum(ln(1 + {{ coluna }} / 100.0)){% if janela %} over {{ janela }}{% endif %}) - 1) * 100
{%- endmacro %}
