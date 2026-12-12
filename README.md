# Plataforma de dados ponta a ponta: indicadores econômicos do Brasil

> **Projeto de estudos.** Uma plataforma de dados completa, pequena e eficiente, feita só
> com ferramentas abertas que rodam no notebook: ingestão incremental em Python, modelagem
> e testes com **dbt**, armazenamento em **DuckDB** e orquestração com **Dagster**. Os dados
> são **reais e públicos**, da API do Banco Central do Brasil.

Todo dia útil o pipeline busca cinco séries do Banco Central (Selic, CDI, dólar, IPCA e
desocupação), carrega só o que é novo, transforma em camadas com testes em cada etapa e
entrega um **painel mensal da economia** com acumulados em 12 meses e juro real.

## Arquitetura

```mermaid
flowchart LR
    API[(API SGS<br/>Banco Central)] -->|incremental<br/>marca d'água + janela de revisão| RAW[(raw.bcb_observacoes<br/>DuckDB)]
    RAW --> STG[staging<br/>stg_bcb__observacoes]
    SEED[seed<br/>catálogo de séries] --> STG
    STG --> INT[intermediate<br/>int_observacoes<br/>incremental]
    INT --> MES[int_indicadores_mensais]
    MES --> F1[marts<br/>fct_indicadores_mensais<br/>contrato de schema]
    INT --> F2[marts<br/>fct_ciclos_selic]
    subgraph Dagster
      RAW
      STG
      INT
      MES
      F1
      F2
    end
```

O **Dagster** enxerga tudo como um único grafo de assets: a ingestão Python e cada modelo
dbt aparecem ligados, com os testes do dbt como checagens. Um agendamento roda o grafo nos
dias úteis às 10h (horário de Brasília).

## O que o projeto mostra

| Tema | Onde está |
|---|---|
| Cliente de API com janelas de consulta, nova tentativa e tratamento de "sem dados" | [`src/econ_platform/bcb.py`](src/econ_platform/bcb.py) |
| Ingestão incremental, idempotente e com log de cargas | [`src/econ_platform/load.py`](src/econ_platform/load.py) |
| Camadas staging, intermediate e marts no dbt | [`dbt/models/`](dbt/models) |
| Modelo incremental no dbt | [`dbt/models/intermediate/int_observacoes.sql`](dbt/models/intermediate/int_observacoes.sql) |
| Contrato de schema garantido no mart | [`dbt/models/marts/_marts.yml`](dbt/models/marts/_marts.yml) |
| Testes de dados: genéricos, customizados, singulares e freshness da fonte | [`dbt/tests/`](dbt/tests), [`dbt/models/staging/`](dbt/models/staging) |
| Orquestração com assets, checagens e agendamento | [`src/econ_platform/definitions.py`](src/econ_platform/definitions.py) |
| Medição de eficiência | [`benchmarks/benchmark.py`](benchmarks/benchmark.py), [`docs/eficiencia.md`](docs/eficiencia.md) |
| CI com testes e execução semanal contra a API real | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |

## Os dados

| Série (código SGS) | O que é | Frequência | Como vira mensal |
|---|---|---|---|
| Selic meta (432) | Meta da taxa básica definida pelo Copom | diária | valor no fim do mês |
| CDI (12) | Taxa DI diária | dias úteis | acumulado no mês |
| Dólar venda (1) | Dólar comercial | dias úteis | média e fim do mês |
| IPCA (433) | Inflação oficial, variação mensal | mensal | valor do mês |
| Desocupação (24369) | Taxa de desocupação (PNAD Contínua) | mensal | valor do mês |

O mart principal, `fct_indicadores_mensais`, traz por mês: Selic, CDI e IPCA do mês, IPCA e
CDI acumulados em 12 meses, **juro real ex-post** ((1 + CDI 12m) / (1 + IPCA 12m) − 1), dólar
médio e variação, e desocupação. O `fct_ciclos_selic` lista cada decisão do Copom que mudou
a Selic, com a direção e quanto tempo durou o patamar anterior.

## Qualidade em cada camada

| Camada | Teste |
|---|---|
| Fonte | Freshness: avisa se a última carga tem mais de 2 dias, erro com 7 |
| Ingestão | Checagem no Dagster: toda série tem dado recente para a sua frequência |
| Staging | Chave única por série e data, séries conhecidas, valor dentro da faixa plausível da série (teste customizado ligado ao seed) |
| Marts | Contrato de tipos garantido, um registro por mês, dias úteis plausíveis, e um teste que **recalcula o IPCA 12 meses por outro método** e compara |

## Eficiência

| Escolha | Efeito |
|---|---|
| **Marca d'água + janela de revisão** | Depois da primeira carga, cada execução busca só as últimas semanas (91x menos linhas na medição de exemplo). |
| **Upsert em lote** | A primeira versão inseria linha a linha e levava ~30 s; o upsert em lote faz o mesmo em ~0,1 s. |
| **Modelo incremental no dbt** | Só reprocessa o que foi recarregado. Com pouco volume empata com o full refresh (o tempo é a inicialização do dbt); a diferença aparece com milhões de linhas. |
| **DuckDB + Parquet** | Banco analítico em um arquivo, sem servidor. Exportar a raw em Parquet zstd ocupa ~20x menos que CSV. |

Números completos e como medir: [`docs/eficiencia.md`](docs/eficiencia.md).

## Como rodar

```bash
pip install -e ".[dev]"

make pipeline            # ingestão real do BC + dbt build (modelos e testes)
make dagster             # interface do Dagster em http://localhost:3000
make docs                # documentação e linhagem do dbt em http://localhost:8080
duckdb data/econ.duckdb < sql/analises.sql
```

Sem internet? `make pipeline SOURCE=sample` usa dados **sintéticos** no mesmo formato
(servem só para testar o encanamento, não para análise). Passo a passo e prints do que
esperar em [`docs/como-rodar.md`](docs/como-rodar.md).

Com Docker: `docker build -t econ . && docker run -p 3000:3000 econ`.

## Estrutura

```
src/econ_platform/   cliente da API, carga incremental, CLI e definições do Dagster
dbt/                 projeto dbt: seeds, staging, intermediate, marts, testes e macros
benchmarks/          medição de eficiência
sql/                 consultas para explorar o resultado
tests/               testes Python + dbt build de ponta a ponta
```

## Próximos passos de estudo

- [ ] Partições diárias no Dagster para reprocessar um período específico
- [ ] Publicar o painel num dashboard (Evidence ou Streamlit) lendo o DuckDB
- [ ] Mais séries: IBC-Br, expectativas do Focus, reservas internacionais
- [ ] Alertas do Dagster em Slack ou e-mail quando uma checagem falhar

## Diário de estudo

<!-- Anote aqui: o que o painel mostrou com os dados reais, quanto tempo leva cada etapa,
     o que quebrou na primeira execução. Isso vira ótima conversa em entrevista. -->
