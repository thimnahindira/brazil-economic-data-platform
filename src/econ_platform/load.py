"""Carga incremental e idempotente na camada raw do DuckDB.

* Marca d'água por série: busca só a partir do último dia carregado.
* Relê uma janela recente (o BC pode revisar valores) e faz upsert pela chave
  (série, data): rodar duas vezes não duplica nada.
* Toda carga é registrada em `raw.cargas` (quantas linhas, de onde, quanto tempo).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta

import duckdb

from econ_platform import bcb
from econ_platform.config import DEFAULT_START, REVISION_WINDOW_DAYS, SERIES

Fetcher = Callable[[int, date, date], list[tuple[date, float]]]


def connect(path: str) -> duckdb.DuckDBPyConnection:
    import os

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = duckdb.connect(path)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw.bcb_observacoes (
            serie_id INTEGER, data DATE, valor DOUBLE, carregado_em TIMESTAMP, origem VARCHAR,
            PRIMARY KEY (serie_id, data))""")
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw.cargas (
            carregado_em TIMESTAMP, serie_id INTEGER, origem VARCHAR, desde DATE, ate DATE,
            linhas INTEGER, segundos DOUBLE)""")
    return con


def watermark(con: duckdb.DuckDBPyConnection, serie_id: int) -> date | None:
    return con.execute(
        "SELECT max(data) FROM raw.bcb_observacoes WHERE serie_id = ?", [serie_id]
    ).fetchone()[0]


def load(
    con: duckdb.DuckDBPyConnection,
    fetcher: Fetcher,
    origem: str,
    until: date | None = None,
    since: date | None = None,
) -> dict[int, int]:
    until = until or date.today()
    loaded = {}
    for serie in SERIES:
        last = watermark(con, serie.codigo)
        start = since or (last - timedelta(days=REVISION_WINDOW_DAYS) if last else DEFAULT_START)
        started = time.perf_counter()
        rows = fetcher(serie.codigo, start, until)
        now = datetime.now(UTC).replace(tzinfo=None)
        if rows:
            _upsert(con, serie.codigo, rows, now, origem)
        con.execute(
            "INSERT INTO raw.cargas VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                now,
                serie.codigo,
                origem,
                start,
                until,
                len(rows),
                round(time.perf_counter() - started, 3),
            ],
        )
        loaded[serie.codigo] = len(rows)
    return loaded


def _upsert(con, serie_id: int, rows: list[tuple[date, float]], now: datetime, origem: str) -> None:
    """Upsert em lote: grava um CSV temporário e faz um único INSERT OR REPLACE.

    Inserir linha a linha (executemany) é ~100x mais lento no DuckDB para milhares de linhas.
    """
    import csv
    import os
    import tempfile

    fd, path = tempfile.mkstemp(suffix=".csv")
    try:
        with os.fdopen(fd, "w", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerows((d.isoformat(), repr(v)) for d, v in rows)
        con.execute(
            """INSERT OR REPLACE INTO raw.bcb_observacoes
               SELECT ?, column0::DATE, column1::DOUBLE, ?::TIMESTAMP, ?
               FROM read_csv(?, header = false, columns = {'column0': 'VARCHAR',
                                                            'column1': 'VARCHAR'})""",
            [serie_id, now, origem, path],
        )
    finally:
        os.remove(path)


def api_fetcher(codigo: int, start: date, end: date) -> list[tuple[date, float]]:
    return bcb.fetch(codigo, start, end)


def sample_fetcher(seed: int = 5) -> Fetcher:
    from econ_platform import sample

    cache: dict = {}

    def fetch(codigo: int, start: date, end: date) -> list[tuple[date, float]]:
        key = (DEFAULT_START, end)
        if key not in cache:
            cache[key] = sample.generate(DEFAULT_START, end, seed)
        return [(d, v) for d, v in cache[key][codigo] if start <= d <= end]

    return fetch
