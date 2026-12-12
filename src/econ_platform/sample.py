"""Dados SINTÉTICOS no formato das séries do BC, para testes e CI sem internet.

Os valores seguem faixas plausíveis, mas **não são dados reais**. Para análises, rode a
ingestão com `--source api`.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

from econ_platform.config import SERIES


def generate(start: date, end: date, seed: int = 5) -> dict[int, list[tuple[date, float]]]:
    rng = random.Random(seed)
    out: dict[int, list[tuple[date, float]]] = {s.codigo: [] for s in SERIES}
    selic, dolar, desoc = 13.75, 5.20, 9.0
    day = start
    while day <= end:
        if day.weekday() < 5:  # séries diárias só em dias úteis
            if day.day == 1 and rng.random() < 0.3:
                selic = round(min(15.0, max(2.0, selic + rng.choice([-0.5, -0.25, 0.25, 0.5]))), 2)
            dolar = round(max(3.5, dolar * (1 + rng.gauss(0, 0.007))), 4)
            out[432].append((day, selic))
            out[12].append((day, round(((1 + (selic - 0.1) / 100) ** (1 / 252) - 1) * 100, 6)))
            out[1].append((day, dolar))
        if day.day == 1:
            out[433].append((day, round(rng.gauss(0.38, 0.25), 2)))
            desoc = round(min(15.0, max(5.0, desoc + rng.gauss(-0.05, 0.2))), 1)
            out[24369].append((day, desoc))
        day += timedelta(days=1)
    return out
