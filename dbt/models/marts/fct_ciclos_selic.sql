-- Cada mudança da meta Selic: quando, de quanto para quanto e quanto durou o patamar anterior.
with mudancas as (
    select
        data,
        valor as selic_nova,
        lag(valor) over (order by data) as selic_anterior
    from {{ ref('int_observacoes') }}
    where serie = 'selic_meta'
    qualify selic_anterior is null or valor <> selic_anterior
)
select
    data                                                    as data_mudanca,
    selic_anterior,
    selic_nova,
    round(selic_nova - selic_anterior, 2)                   as variacao_pp,
    case when selic_nova > selic_anterior then 'alta'
         when selic_nova < selic_anterior then 'corte' end  as direcao,
    data - lag(data) over (order by data)                   as dias_no_patamar_anterior
from mudancas
where selic_anterior is not null
order by data
