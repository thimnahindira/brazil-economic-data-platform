"""Mede o efeito das escolhas de eficiência do projeto e escreve docs/eficiencia.md.

1. Carga incremental x carga completa (linhas buscadas e tempo).
2. dbt incremental x full refresh no modelo `int_observacoes`.
3. Armazenamento: CSV x Parquet (zstd) da camada raw.

Uso: python benchmarks/benchmark.py [--source sample|api]
"""

from __future__ import annotations

import argparse
import os
import platform
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from econ_platform.load import api_fetcher, connect, load, sample_fetcher  # noqa: E402


def timed(fn):
    start = time.perf_counter()
    result = fn()
    return result, time.perf_counter() - start


def dbt(*args: str, env: dict) -> float:
    _, seconds = timed(
        lambda: subprocess.run(
            ["dbt", *args, "--profiles-dir", ".", "-q"], cwd=ROOT / "dbt", env=env, check=True
        )
    )
    return seconds


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["sample", "api"], default="sample")
    args = parser.parse_args()
    fetcher = api_fetcher if args.source == "api" else sample_fetcher()

    tmp = Path(tempfile.mkdtemp())
    db = str(tmp / "bench.duckdb")
    env = {**os.environ, "ECON_DB_PATH": db}
    con = connect(db)

    full, t_full = timed(lambda: load(con, fetcher, args.source, until=date.today()))
    incr, t_incr = timed(lambda: load(con, fetcher, args.source, until=date.today()))

    raw_csv, raw_parquet = tmp / "raw.csv", tmp / "raw.parquet"
    con.execute(f"COPY raw.bcb_observacoes TO '{raw_csv}' (HEADER)")
    con.execute(f"COPY raw.bcb_observacoes TO '{raw_parquet}' (FORMAT parquet, COMPRESSION zstd)")
    con.close()

    dbt("seed", env=env)
    t_dbt_full = dbt("run", "--select", "+int_observacoes", "--full-refresh", env=env)
    # Nova carga incremental (só a janela de revisão muda) e dbt incremental em seguida.
    con = connect(db)
    load(con, fetcher, args.source, until=date.today())
    con.close()
    t_dbt_incr = dbt("run", "--select", "+int_observacoes", env=env)

    kb = lambda p: p.stat().st_size / 1024  # noqa: E731
    lines = [
        "# Eficiência: o que cada escolha economiza",
        "",
        f"Medido com `python benchmarks/benchmark.py --source {args.source}` em "
        f"{platform.system()} / Python {platform.python_version()}, {date.today()}."
        + (" **Dados sintéticos.**" if args.source == "sample" else ""),
        "",
        "| Medida | Completo | Incremental / otimizado | Ganho |",
        "|---|---|---|---|",
        f"| Linhas buscadas na ingestão | {sum(full.values()):,} | {sum(incr.values()):,} | "
        f"{sum(full.values()) / max(sum(incr.values()), 1):.0f}x menos |",
        f"| Tempo de ingestão (s) | {t_full:.2f} | {t_incr:.2f} | "
        f"{t_full / max(t_incr, 0.001):.1f}x |",
        f"| dbt `int_observacoes` (s) | {t_dbt_full:.2f} (full refresh) | {t_dbt_incr:.2f} | "
        f"{t_dbt_full / max(t_dbt_incr, 0.001):.1f}x |",
        f"| Raw em disco (KB) | {kb(raw_csv):,.0f} (CSV) | {kb(raw_parquet):,.0f} (Parquet zstd) | "
        f"{kb(raw_csv) / kb(raw_parquet):.1f}x menor |",
        "",
        "Como ler: a ingestão incremental busca só a janela de revisão, então o ganho cresce",
        "com o histórico. No dbt, com este volume pequeno, o tempo é quase todo inicialização",
        "da ferramenta (~3 s) e incremental e full refresh empatam; a diferença aparece quando",
        "a tabela tem milhões de linhas. Parquet com compressão reduz armazenamento e leitura.",
    ]
    out = ROOT / "docs" / "eficiencia.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
