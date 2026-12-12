"""Orquestração com Dagster: ingestão Python + modelos dbt como um único grafo de assets.

    bcb/bcb_observacoes  (Python, API do BC)
            │
            ▼
    stg_bcb__observacoes → int_observacoes (incremental) → int_indicadores_mensais
                                         │                          │
                                         ▼                          ▼
                                 fct_ciclos_selic        fct_indicadores_mensais

O Dagster entende a dependência sozinho: a fonte `bcb.bcb_observacoes` do dbt tem a mesma
chave do asset Python. Testes do dbt viram checagens dos assets na interface.

Rodar localmente: `dagster dev` e abrir http://localhost:3000
"""

import os
from datetime import date, timedelta

from dagster import (
    AssetCheckResult,
    AssetCheckSeverity,
    AssetExecutionContext,
    AssetKey,
    Definitions,
    MaterializeResult,
    ScheduleDefinition,
    asset,
    asset_check,
    define_asset_job,
)
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets

from econ_platform.config import DBT_DIR, SERIES, db_path
from econ_platform.load import api_fetcher, connect, load, sample_fetcher

dbt_project = DbtProject(project_dir=DBT_DIR, profiles_dir=DBT_DIR)
dbt_project.prepare_if_dev()

RAW_KEY = AssetKey(["bcb", "bcb_observacoes"])


@asset(
    key=RAW_KEY,
    group_name="ingestao",
    kinds={"python", "duckdb"},
    description="Séries do Banco Central carregadas de forma incremental na camada raw.",
)
def bcb_observacoes(context: AssetExecutionContext) -> MaterializeResult:
    # ECON_SOURCE=sample usa dados sintéticos (sem internet); o padrão é a API real.
    source = os.environ.get("ECON_SOURCE", "api")
    fetcher = api_fetcher if source == "api" else sample_fetcher()
    con = connect(db_path())
    loaded = load(con, fetcher, source)
    total = con.execute("SELECT count(*) FROM raw.bcb_observacoes").fetchone()[0]
    con.close()
    context.log.info(f"linhas lidas por série: {loaded}")
    return MaterializeResult(
        metadata={
            "origem": source,
            "linhas_lidas_nesta_carga": sum(loaded.values()),
            "linhas_na_tabela": total,
            **{f"serie_{k}": v for k, v in loaded.items()},
        }
    )


@asset_check(asset=RAW_KEY, description="Toda série precisa ter dado recente.")
def series_atualizadas() -> AssetCheckResult:
    con = connect(db_path())
    rows = dict(
        con.execute(
            "SELECT serie_id, max(data) FROM raw.bcb_observacoes GROUP BY serie_id"
        ).fetchall()
    )
    con.close()
    # Séries diárias atrasam no máximo alguns dias úteis; mensais saem com ~45 dias.
    limits = {s.codigo: (7 if s.frequencia == "diaria" else 75) for s in SERIES}
    late = {
        s: str(rows.get(s))
        for s, days in limits.items()
        if rows.get(s) is None or rows[s] < date.today() - timedelta(days=days)
    }
    return AssetCheckResult(
        passed=not late,
        severity=AssetCheckSeverity.WARN,
        metadata={"series_atrasadas": str(late) or "nenhuma"},
    )


@dbt_assets(manifest=dbt_project.manifest_path)
def econ_dbt_models(context: AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()


pipeline_diario = define_asset_job("pipeline_diario", selection="*")

defs = Definitions(
    assets=[bcb_observacoes, econ_dbt_models],
    asset_checks=[series_atualizadas],
    jobs=[pipeline_diario],
    schedules=[
        ScheduleDefinition(
            job=pipeline_diario,
            cron_schedule="0 10 * * 1-5",
            execution_timezone="America/Sao_Paulo",
        ),
    ],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)
