"""Teste de integração: ingestão sintética + `dbt build` completo (modelos e testes)."""

import os
import shutil
import subprocess
from datetime import date
from pathlib import Path

import duckdb
import pytest

from econ_platform.load import connect, load, sample_fetcher

DBT_DIR = Path(__file__).resolve().parents[1] / "dbt"


@pytest.mark.skipif(shutil.which("dbt") is None, reason="dbt não instalado")
def test_dbt_build_on_sample(tmp_path):
    db = str(tmp_path / "econ.duckdb")
    con = connect(db)
    load(con, sample_fetcher(), "sample", until=date(2026, 11, 30))
    con.close()

    env = {**os.environ, "ECON_DB_PATH": db}
    subprocess.run(["dbt", "build", "--profiles-dir", ".", "-q"], cwd=DBT_DIR, env=env, check=True)

    con = duckdb.connect(db, read_only=True)
    months, with_12m = con.execute(
        "SELECT count(*), count(ipca_12m) FROM marts.fct_indicadores_mensais"
    ).fetchone()
    assert months > 100 and with_12m == months - 11
    assert con.execute("SELECT count(*) FROM marts.fct_ciclos_selic").fetchone()[0] > 0
