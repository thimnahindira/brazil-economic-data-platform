{{
  config(
    materialized='incremental',
    unique_key='observacao_id',
    incremental_strategy='delete+insert'
  )
}}
-- Incremental: em cada execução processa só o que foi (re)carregado desde a última vez.
-- A ingestão relê as últimas semanas, então revisões do BC também entram aqui.
select
    observacao_id, serie_id, serie, frequencia, data,
    date_trunc('month', data)::date as mes,
    valor, carregado_em
from {{ ref('stg_bcb__observacoes') }}
{% if is_incremental() %}
where carregado_em > (select max(carregado_em) from {{ this }})
{% endif %}
