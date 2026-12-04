"""Unit tests for clean_other_series (offline, built on small synthetic inputs)."""

import numpy as np
import pandas as pd

import clean_other_series as cos


def _raw(values_by_day):
    """Build a raw FRED-style frame where every code gets the same values."""
    idx = pd.DatetimeIndex(list(values_by_day), name="date")
    s = pd.Series(list(values_by_day.values()), index=idx, dtype=float)
    return pd.DataFrame({c: s for c in [*cos.YIELD_COLUMNS, "VIXCLS"]})


def test_yield_change_spans_bond_market_holiday():
    """Columbus Day 2019: NYSE open, bond market closed. NaN that day, and the
    next day's change is measured from the last available observation."""
    raw = _raw(
        {
            "2019-10-10": 1.00,
            "2019-10-11": 1.10,
            "2019-10-14": np.nan,  # bond market holiday
            "2019-10-15": 1.50,
        }
    )
    days = pd.DatetimeIndex(["2019-10-10", "2019-10-11", "2019-10-14", "2019-10-15"])
    out = cos.clean_fred_other_series(raw, days).set_index("date")
    assert np.isclose(out.loc["2019-10-11", "tsy_10y"], 0.10)
    assert np.isnan(out.loc["2019-10-14", "tsy_10y"])
    assert np.isclose(out.loc["2019-10-15", "tsy_10y"], 0.40)


def test_yield_change_matches_stock_window_when_stocks_closed():
    """Good Friday 2019: NYSE closed, bonds traded. Monday's change must span
    Thursday to Monday, the same window as the stock close-to-close return."""
    raw = _raw({"2019-04-18": 2.00, "2019-04-19": 2.10, "2019-04-22": 2.30})
    days = pd.DatetimeIndex(["2019-04-18", "2019-04-22"])
    out = cos.clean_fred_other_series(raw, days).set_index("date")
    assert np.isclose(out.loc["2019-04-22", "tsy_10y"], 0.30)


def test_vix_is_a_level_not_a_change():
    raw = _raw({"2019-10-10": 15.0, "2019-10-11": 17.5})
    out = cos.clean_fred_other_series(raw, pd.DatetimeIndex(["2019-10-11"]))
    assert out["vix"].iloc[0] == 17.5


def test_one_row_per_trading_day_sorted_unique():
    days = cos.nyse_trading_days("2019-01-01", "2019-12-31")
    out = cos.clean_fred_other_series(_raw({"2019-01-02": 1.0}), days)
    assert out["date"].is_monotonic_increasing and out["date"].is_unique
    assert len(out) == len(days)


def test_nyse_calendar_has_about_252_days_per_year():
    for year in (2005, 2012, 2019):
        n = len(cos.nyse_trading_days(f"{year}-01-01", f"{year}-12-31"))
        assert 250 <= n <= 253, (year, n)
