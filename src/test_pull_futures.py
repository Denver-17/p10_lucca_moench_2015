"""Offline unit test for pull_futures (the WRDS connection is faked, no network)."""

import pandas as pd
import pytest

import pull_futures as pf


class _FakeDb:
    """Stands in for a wrds.Connection."""

    def __init__(self, no_prices=False, no_contracts=False):
        self.no_prices, self.no_contracts = no_prices, no_contracts
        self.queries = []

    def raw_sql(self, sql, date_cols=None):
        self.queries.append(sql)
        if "wrds_contract_info" in sql:
            if self.no_contracts:
                return pd.DataFrame({"futcode": [], "expiry": pd.to_datetime([])})
            return pd.DataFrame(
                {"futcode": [11.0, 12.0], "expiry": pd.to_datetime(["2020-03-16", "2020-06-15"])}
            )
        if self.no_prices:
            return pd.DataFrame({"futcode": [], "date": pd.to_datetime([]), "settle": []})
        return pd.DataFrame(
            {
                "futcode": [12.0, 11.0, 11.0],
                "date": pd.to_datetime(["2020-01-02", "2020-01-02", "2020-01-03"]),
                "settle": [97.5, 97.6, 97.7],
            }
        )


def test_pull_returns_date_expiry_settle_sorted():
    out = pf.pull_contract_settlements(3907, "2020-01-01", "2020-01-31", db=_FakeDb())
    assert list(out.columns) == ["date", "expiry", "settle"]
    assert out.loc[0, "expiry"] == pd.Timestamp("2020-03-16")  # sorted by date, then expiry
    assert len(out) == 3 and out["settle"].dtype == float


def test_pull_restricts_to_the_requested_class_and_dates():
    db = _FakeDb()
    pf.pull_contract_settlements(4368, "2020-01-01", "2020-01-31", db=db)
    assert "clscode = 4368" in db.queries[0]
    assert "'2020-01-01'" in db.queries[1] and "'2020-01-31'" in db.queries[1]
    assert "11,12" in db.queries[1]  # futcodes passed as integers


def test_pull_raises_without_contracts_or_prices():
    with pytest.raises(RuntimeError):
        pf.pull_contract_settlements(3907, "2020-01-01", "2020-01-31", db=_FakeDb(no_contracts=True))
    with pytest.raises(RuntimeError):
        pf.pull_contract_settlements(3907, "2020-01-01", "2020-01-31", db=_FakeDb(no_prices=True))


def test_extend_with_databento_appends_days_after_the_last_datastream_day(monkeypatch):
    import pull_databento_sofr

    calls = []

    def fake_pull(client, start, end):
        calls.append((pd.Timestamp(start), pd.Timestamp(end)))
        return pd.DataFrame(
            {"date": pd.to_datetime(["2026-04-06"]), "expiry": pd.to_datetime(["2026-06-17"]), "settle": [96.5]}
        )

    monkeypatch.setattr(pull_databento_sofr, "pull_sofr_settlements", fake_pull)
    base = pd.DataFrame(
        {"date": pd.to_datetime(["2026-04-03"]), "expiry": pd.to_datetime(["2026-06-17"]), "settle": [96.4]}
    )
    out = pf.extend_with_databento(base, end_date="2026-04-10", client=object())
    assert calls == [(pd.Timestamp("2026-04-04"), pd.Timestamp("2026-04-10"))]
    assert list(out["date"]) == [pd.Timestamp("2026-04-03"), pd.Timestamp("2026-04-06")]


def test_extend_with_databento_does_nothing_when_data_reach_the_end():
    base = pd.DataFrame(
        {"date": pd.to_datetime(["2026-04-10"]), "expiry": pd.to_datetime(["2026-06-17"]), "settle": [96.4]}
    )
    assert pf.extend_with_databento(base, end_date="2026-04-10", client=object()) is base
