"""Offline unit test for pull_databento_sofr (the Databento client is faked, no network)."""

import pandas as pd
import pytest

import pull_databento_sofr as pds


class _Result:
    def __init__(self, df):
        self.df = df

    def to_df(self):
        return self.df.set_index("ts_recv")  # the real to_df is indexed by ts_recv


class _FakeClient:
    """Stands in for databento.Historical with fixed definition and statistics frames."""

    def __init__(self, definitions, statistics, cost=0.0):
        self.frames = {"definition": definitions, "statistics": statistics}
        self.timeseries, self.metadata = self, self
        self.cost, self.downloads = cost, 0

    def get_cost(self, **kwargs):
        return self.cost

    def get_range(self, schema, **kwargs):
        self.downloads += 1
        return _Result(self.frames[schema].copy())


def _definitions():
    return pd.DataFrame(
        {
            "ts_recv": pd.to_datetime(["2026-04-06", "2026-04-06", "2026-04-06"], utc=True),
            "instrument_id": [1, 2, 3],
            "raw_symbol": ["SR3M6", "SR3H6-SR3M6", "SR3U6"],  # outright, spread, outright
            # 21:00 UTC is 16:00 Chicago, the same calendar day
            "expiration": pd.to_datetime(
                ["2026-09-15 21:00", "2026-09-15 21:00", "2026-12-15 21:00"], utc=True
            ),
        }
    )


def _statistics():
    rows = [
        # ts_recv, ts_ref (trade date at midnight UTC), instrument, stat_type, price
        ("2026-04-07 00:05", "2026-04-06", 1, 3, 96.30),  # preliminary
        ("2026-04-07 00:09", "2026-04-06", 1, 3, 96.31),  # later record wins
        ("2026-04-07 00:05", "2026-04-06", 1, 5, 99.00),  # not a settlement
        ("2026-04-07 00:05", "2026-04-06", 2, 3, 0.50),  # spread, dropped
        ("2026-04-07 00:05", "2026-04-06", 3, 3, 0.0),  # bad zero price, dropped
        ("2026-04-08 00:05", "2026-04-07", 3, 3, 96.10),
        ("2026-04-20 00:05", "2026-04-19", 1, 3, 96.50),  # after the requested end
    ]
    df = pd.DataFrame(rows, columns=["ts_recv", "ts_ref", "instrument_id", "stat_type", "price"])
    df["ts_recv"] = pd.to_datetime(df["ts_recv"], utc=True)
    df["ts_ref"] = pd.to_datetime(df["ts_ref"], utc=True)
    return df


def test_pull_keeps_outright_settlements_with_last_record_and_trade_date():
    client = _FakeClient(_definitions(), _statistics())
    out = pds.pull_sofr_settlements(client, "2026-04-06", "2026-04-08")
    assert list(out.columns) == ["date", "expiry", "settle"]
    assert len(out) == 2  # spread, zero price, other stat types and the late date are gone
    first = out.iloc[0]
    assert first["date"] == pd.Timestamp("2026-04-06")
    assert first["expiry"] == pd.Timestamp("2026-09-15")
    assert first["settle"] == pytest.approx(96.31)
    assert out.iloc[1]["date"] == pd.Timestamp("2026-04-07")


def test_pull_restricts_to_the_requested_dates():
    client = _FakeClient(_definitions(), _statistics())
    out = pds.pull_sofr_settlements(client, "2026-04-07", "2026-04-07")
    assert list(out["date"]) == [pd.Timestamp("2026-04-07")]


def test_pull_stops_before_downloading_when_the_request_is_not_free():
    client = _FakeClient(_definitions(), _statistics(), cost=3.0)
    with pytest.raises(SystemExit):
        pds.pull_sofr_settlements(client, "2026-04-06", "2026-04-08")
    assert client.downloads == 0


def test_pull_raises_when_nothing_comes_back():
    client = _FakeClient(_definitions(), _statistics())
    with pytest.raises(RuntimeError):
        pds.pull_sofr_settlements(client, "2026-05-01", "2026-05-05")


def test_month_ranges_cover_the_period_without_gaps():
    pieces = pds._month_ranges(pd.Timestamp("2026-04-04"), pd.Timestamp("2026-06-03"))
    assert pieces[0][0] == pd.Timestamp("2026-04-04")
    assert pieces[-1][1] == pd.Timestamp("2026-06-03")
    assert all(a[1] == b[0] for a, b in zip(pieces[:-1], pieces[1:]))
