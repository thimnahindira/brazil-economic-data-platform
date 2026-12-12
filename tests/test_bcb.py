from datetime import date

from econ_platform import bcb


def test_windows_cover_the_period_without_gaps():
    ws = list(bcb.windows(date(2015, 1, 1), date(2026, 6, 30)))
    assert ws[0][0] == date(2015, 1, 1) and ws[-1][1] == date(2026, 6, 30)
    for (_, end), (start, _) in zip(ws, ws[1:], strict=False):
        assert (start - end).days == 1
    assert all((e - s).days < 5 * 366 for s, e in ws)


def test_parse_accepts_comma_and_skips_empty():
    rows = bcb.parse(
        [
            {"data": "02/01/2025", "valor": "6,1925"},
            {"data": "03/01/2025", "valor": "6.20"},
            {"data": "06/01/2025", "valor": ""},
        ]
    )
    assert rows == [(date(2025, 1, 2), 6.1925), (date(2025, 1, 3), 6.20)]


class FakeResponse:
    def __init__(self, status, payload=None):
        self.status_code = status
        self.payload = payload or []

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append((url, params))
        return self.responses.pop(0)


def test_fetch_retries_on_server_error(monkeypatch):
    monkeypatch.setattr(bcb.time, "sleep", lambda s: None)
    session = FakeSession(
        [FakeResponse(503), FakeResponse(200, [{"data": "01/12/2026", "valor": "0.5"}])]
    )
    rows = bcb.fetch(433, date(2026, 12, 1), date(2026, 12, 31), session=session)
    assert rows == [(date(2026, 12, 1), 0.5)]
    assert len(session.calls) == 2
    assert "bcdata.sgs.433" in session.calls[0][0]


def test_fetch_treats_404_as_no_data():
    session = FakeSession([FakeResponse(404)])
    assert bcb.fetch(433, date(2026, 12, 1), date(2026, 12, 31), session=session) == []
