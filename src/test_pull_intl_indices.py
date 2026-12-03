"""Offline unit test for pull_intl_indices (yfinance is mocked, no network)."""

import pandas as pd
import pytest

import pull_intl_indices as pii


class _FakeTicker:
    """Stands in for yfinance.Ticker, returning a tz-aware daily history."""

    def __init__(self, ticker):
        self.ticker = ticker

    def history(self, **kwargs):
        idx = pd.DatetimeIndex(["2020-01-02", "2020-01-03"], tz="Europe/Berlin")
        return pd.DataFrame({"Close": [100.0, 101.0]}, index=idx)


def test_pull_returns_one_column_per_index_with_naive_local_dates(monkeypatch):
    import yfinance

    monkeypatch.setattr(yfinance, "Ticker", _FakeTicker)
    levels = pii.pull_index_levels("2020-01-01", "2020-01-31")
    assert list(levels.columns) == list(pii.INDEX_TICKERS.values())
    assert levels.index.name == "date" and levels.index.tz is None
    assert levels.index[0] == pd.Timestamp("2020-01-02")


def test_pull_raises_when_a_ticker_returns_nothing(monkeypatch):
    import yfinance

    class _Empty(_FakeTicker):
        def history(self, **kwargs):
            return pd.DataFrame({"Close": []}, index=pd.DatetimeIndex([], tz="UTC"))

    monkeypatch.setattr(yfinance, "Ticker", _Empty)
    with pytest.raises(RuntimeError):
        pii.pull_index_levels("2020-01-01", "2020-01-31")