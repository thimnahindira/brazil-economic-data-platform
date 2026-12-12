"""Cliente da API de séries temporais (SGS) do Banco Central do Brasil.

A API é pública e não exige chave. Ela limita consultas de séries diárias a uma janela
de até 10 anos, então períodos longos são quebrados em janelas menores.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from datetime import date, datetime, timedelta

import requests

URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
WINDOW_YEARS = 5


def windows(start: date, end: date, years: int = WINDOW_YEARS) -> Iterator[tuple[date, date]]:
    """Quebra [start, end] em janelas consecutivas de no máximo `years` anos."""
    current = start
    while current <= end:
        try:
            limit = current.replace(year=current.year + years) - timedelta(days=1)
        except ValueError:  # 29 de fevereiro
            limit = current.replace(year=current.year + years, day=28) - timedelta(days=1)
        stop = min(limit, end)
        yield current, stop
        current = stop + timedelta(days=1)


def parse(payload: list[dict]) -> list[tuple[date, float]]:
    """Converte [{"data": "dd/MM/yyyy", "valor": "1,23" ou "1.23"}] em (data, valor)."""
    rows = []
    for item in payload:
        raw = str(item.get("valor", "")).strip().replace(",", ".")
        if not raw:
            continue
        rows.append((datetime.strptime(item["data"], "%d/%m/%Y").date(), float(raw)))
    return rows


def fetch(
    codigo: int, start: date, end: date, session: requests.Session | None = None, retries: int = 4
) -> list[tuple[date, float]]:
    session = session or requests.Session()
    rows: list[tuple[date, float]] = []
    for w_start, w_end in windows(start, end):
        params = {
            "formato": "json",
            "dataInicial": w_start.strftime("%d/%m/%Y"),
            "dataFinal": w_end.strftime("%d/%m/%Y"),
        }
        for attempt in range(1, retries + 1):
            response = session.get(URL.format(codigo=codigo), params=params, timeout=30)
            # 404 = nenhum dado na janela (ex.: série mensal ainda sem o mês atual).
            if response.status_code == 404:
                break
            if response.status_code < 500 and response.status_code != 429:
                response.raise_for_status()
                rows.extend(parse(response.json()))
                break
            if attempt == retries:
                response.raise_for_status()
            time.sleep(2**attempt)
    return rows
