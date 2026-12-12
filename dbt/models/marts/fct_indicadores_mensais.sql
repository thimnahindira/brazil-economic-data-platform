-- Painel mensal da economia: juros, inflação, câmbio e emprego, com acumulados em 12 meses.
with base as (
    select * from {{ ref('int_indicadores_mensais') }}
    -- Mês corrente ainda incompleto fica de fora para não distorcer médias.
    where mes < date_trunc('month', current_date)
),

acumulados as (
    select
        *,
        {{ acumular_pct('ipca_mes', 'w12') }} as ipca_12m,
        {{ acumular_pct('cdi_mes', 'w12') }}  as cdi_12m,
        count(ipca_mes) over w12                as meses_ipca_na_janela,
        lag(dolar_fim_mes) over (order by mes)  as dolar_fim_mes_anterior
    from base
    window w12 as (order by mes rows between 11 preceding and current row)
)

select
    mes,
    round(selic_meta_fim_mes, 2)                                         as selic_meta_fim_mes,
    round(cdi_mes, 4)                                                    as cdi_mes,
    round(ipca_mes, 2)                                                   as ipca_mes,
    round(case when meses_ipca_na_janela = 12 then ipca_12m end, 2)      as ipca_12m,
    round(case when meses_ipca_na_janela = 12 then cdi_12m end, 2)       as cdi_12m,
    round(case when meses_ipca_na_janela = 12
               then ((1 + cdi_12m / 100) / (1 + ipca_12m / 100) - 1) * 100 end, 2)
                                                                          as juro_real_12m,
    round(dolar_medio, 4)                                                as dolar_medio,
    round((dolar_fim_mes / dolar_fim_mes_anterior - 1) * 100, 2)         as dolar_variacao_mes,
    round(desocupacao, 1)                                                as desocupacao,
    dias_uteis_cdi
from acumulados
order by mes
