"""Séries do Banco Central usadas no projeto e caminhos locais."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DBT_DIR = ROOT / "dbt"


def db_path() -> str:
    return os.environ.get("ECON_DB_PATH", str(ROOT / "data" / "econ.duckdb"))


@dataclass(frozen=True)
class Serie:
    codigo: int
    nome: str
    frequencia: str  # "diaria" ou "mensal"


# Códigos do SGS (Sistema Gerenciador de Séries Temporais) do Banco Central.
SERIES = (
    Serie(432, "selic_meta", "diaria"),
    Serie(12, "cdi", "diaria"),
    Serie(1, "dolar_venda", "diaria"),
    Serie(433, "ipca", "mensal"),
    Serie(24369, "desocupacao", "mensal"),
)

DEFAULT_START = date(2015, 1, 1)
# Releituras: o BC pode revisar valores recentes, então cada carga relê os últimos dias.
REVISION_WINDOW_DAYS = 45
