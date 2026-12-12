from datetime import date

from econ_platform.load import connect, load, sample_fetcher


def test_incremental_and_idempotent(tmp_path):
    con = connect(str(tmp_path / "t.duckdb"))
    fetch = sample_fetcher()
    first = load(con, fetch, "sample", until=date(2026, 6, 30))
    total = con.execute("SELECT count(*) FROM raw.bcb_observacoes").fetchone()[0]
    assert total == sum(first.values()) > 0

    # Segunda carga com a mesma data final: relê só a janela de revisão e não duplica.
    second = load(con, fetch, "sample", until=date(2026, 6, 30))
    assert sum(second.values()) < sum(first.values()) / 10
    assert con.execute("SELECT count(*) FROM raw.bcb_observacoes").fetchone()[0] == total

    # Avançar a data final acrescenta só os dias novos.
    load(con, fetch, "sample", until=date(2026, 7, 31))
    after = con.execute("SELECT count(*) FROM raw.bcb_observacoes").fetchone()[0]
    assert total < after < total + 100
    assert con.execute("SELECT count(*) FROM raw.cargas").fetchone()[0] == 15
