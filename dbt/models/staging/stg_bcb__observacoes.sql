-- Limpeza mínima: tipos, nome da série e chave única por observação.
select
    o.serie_id || '-' || strftime(o.data, '%Y-%m-%d') as observacao_id,
    o.serie_id,
    s.nome as serie,
    s.frequencia,
    o.data,
    o.valor,
    o.carregado_em
from {{ source('bcb', 'bcb_observacoes') }} as o
join {{ ref('series') }} as s using (serie_id)
where o.valor is not null
