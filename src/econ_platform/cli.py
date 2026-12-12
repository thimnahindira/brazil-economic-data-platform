"""Linha de comando: `econ ingest --source api` (dados reais) ou `--source sample`."""

from __future__ import annotations

import argparse
from datetime import date

from econ_platform.config import db_path
from econ_platform.load import api_fetcher, connect, load, sample_fetcher


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="econ")
    sub = parser.add_subparsers(dest="command", required=True)
    ingest = sub.add_parser("ingest", help="carrega as séries do BC na camada raw")
    ingest.add_argument(
        "--source",
        choices=["api", "sample"],
        default="api",
        help="api = Banco Central (real); sample = sintético, sem internet",
    )
    ingest.add_argument("--since", type=date.fromisoformat, help="força recarga desde a data")
    ingest.add_argument("--until", type=date.fromisoformat, help="data final (padrão: hoje)")
    args = parser.parse_args(argv)

    con = connect(db_path())
    fetcher = api_fetcher if args.source == "api" else sample_fetcher()
    loaded = load(con, fetcher, args.source, until=args.until, since=args.since)
    con.close()
    for serie, rows in loaded.items():
        print(f"série {serie}: {rows} linhas")


if __name__ == "__main__":
    main()
