-- Abra o banco com `duckdb data/econ.duckdb` e explore.

-- 1. Os últimos 12 meses do painel
SELECT mes, selic_meta_fim_mes, ipca_12m, cdi_12m, juro_real_12m, dolar_medio, desocupacao
FROM marts.fct_indicadores_mensais ORDER BY mes DESC LIMIT 12;

-- 2. Meses com juro real mais alto e mais baixo
(SELECT 'mais alto' AS tipo, mes, juro_real_12m FROM marts.fct_indicadores_mensais
 WHERE juro_real_12m IS NOT NULL ORDER BY juro_real_12m DESC LIMIT 3)
UNION ALL
(SELECT 'mais baixo', mes, juro_real_12m FROM marts.fct_indicadores_mensais
 WHERE juro_real_12m IS NOT NULL ORDER BY juro_real_12m LIMIT 3);

-- 3. Ciclos do Copom: sequências de altas e cortes
SELECT direcao, count(*) AS decisoes, sum(variacao_pp) AS total_pp,
       min(data_mudanca) AS primeira, max(data_mudanca) AS ultima
FROM marts.fct_ciclos_selic GROUP BY direcao;

-- 4. Saúde da ingestão: últimas cargas por série
SELECT serie_id, max(carregado_em) AS ultima_carga, sum(linhas) AS linhas, avg(segundos) AS seg_medio
FROM raw.cargas GROUP BY serie_id ORDER BY serie_id;
