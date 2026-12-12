# Como rodar

## Instalar

```bash
git clone https://github.com/thimnahindira/brazil-economic-data-platform
cd brazil-economic-data-platform
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## 1. Pipeline pela linha de comando

```bash
make pipeline
```

Faz duas coisas:

1. `econ ingest --source api`: a primeira vez busca desde 2015 (alguns segundos); as
   seguintes buscam só as últimas semanas. O resumo mostra quantas linhas vieram por série.
2. `dbt build`: cria seeds, views e tabelas e roda todos os testes. Ao final deve
   aparecer `Done. PASS=... ERROR=0`.

Rode `make pipeline` de novo e repare que a ingestão traz poucas linhas: é a carga
incremental funcionando.

## 2. Ver os números

```bash
duckdb data/econ.duckdb < sql/analises.sql
```

Ou abra `duckdb data/econ.duckdb` e consulte `marts.fct_indicadores_mensais`. Compare
alguns meses com os valores divulgados pelo Banco Central e pelo IBGE: é um bom exercício
de validação e uma boa história para contar.

## 3. Interface do Dagster

```bash
make dagster
```

Abra http://localhost:3000:

- **Assets > Lineage**: o grafo da ingestão até os marts.
- **Materialize all**: roda tudo; cada asset mostra metadados (linhas carregadas, tempo).
- **Checks**: testes do dbt e a checagem de séries atualizadas.
- **Automation**: o agendamento `pipeline_diario` (dias úteis, 10h). Ligue para ver
  rodando sozinho enquanto o `dagster dev` estiver aberto.

## 4. Documentação do dbt

```bash
make docs
```

Abra http://localhost:8080: descrição de cada modelo e coluna, testes e o grafo de linhagem.

## 5. Medir a eficiência

```bash
make benchmark
```

Reescreve `docs/eficiencia.md` com os números da sua máquina.

## 6. Provocar uma falha (bom para entrevista)

Insira um valor absurdo e rode o dbt:

```sql
-- duckdb data/econ.duckdb
INSERT OR REPLACE INTO raw.bcb_observacoes VALUES (1, DATE '2020-03-02', 55.0, now(), 'manual');
```

```bash
make build
```

O teste `valor_dentro_da_faixa` falha apontando o dólar de R$ 55. Para corrigir, recarregue o período com o valor certo:
`econ ingest --since 2020-03-01`.
