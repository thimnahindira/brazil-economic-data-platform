{{ config(materialized='table') }}
-- Cada série reduzida a um valor por mês, com a regra que faz sentido para ela.
with por_mes as (
    select
        mes,
        serie,
        arg_max(valor, data)                               as valor_fim_mes,
        avg(valor)                                         as valor_medio,
        {{ acumular_pct('valor') }}                        as valor_acumulado,
        count(*)                                           as observacoes
    from {{ ref('int_observacoes') }}
    group by mes, serie
)
select
    mes,
    max(case when serie = 'selic_meta'  then valor_fim_mes end)   as selic_meta_fim_mes,
    max(case when serie = 'cdi'         then valor_acumulado end) as cdi_mes,
    max(case when serie = 'dolar_venda' then valor_medio end)     as dolar_medio,
    max(case when serie = 'dolar_venda' then valor_fim_mes end)   as dolar_fim_mes,
    max(case when serie = 'ipca'        then valor_fim_mes end)   as ipca_mes,
    max(case when serie = 'desocupacao' then valor_fim_mes end)   as desocupacao,
    max(case when serie = 'cdi'         then observacoes end)     as dias_uteis_cdi
from por_mes
group by mes
