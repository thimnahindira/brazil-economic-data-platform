-- Teste singular: o IPCA 12 meses do mart precisa bater com um recálculo independente,
-- multiplicando os 12 fatores mensais em Python-style (produto direto, sem logaritmo).
with fatores as (
    select mes, 1 + ipca_mes / 100 as fator
    from {{ ref('fct_indicadores_mensais') }}
),
recalculo as (
    select
        a.mes,
        (product(b.fator) - 1) * 100 as ipca_12m_recalculado,
        count(*) as meses
    from fatores a
    join fatores b on b.mes between a.mes - interval 11 month and a.mes
    group by a.mes
)
select f.mes, f.ipca_12m, r.ipca_12m_recalculado
from {{ ref('fct_indicadores_mensais') }} f
join recalculo r using (mes)
where r.meses = 12
  and abs(f.ipca_12m - r.ipca_12m_recalculado) > 0.01
