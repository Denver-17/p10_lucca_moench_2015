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


def test_index_return_is_log_return_in_percent():
    levels = pd.DataFrame(
        {"dax": [100.0, 110.0]}, index=pd.DatetimeIndex(["2019-10-10", "2019-10-11"])
    )
    days = pd.DatetimeIndex(["2019-10-10", "2019-10-11"])
    out = cos.clean_index_returns(levels, days).set_index("date")
    assert np.isnan(out.loc["2019-10-10", "dax"])
    assert np.isclose(out.loc["2019-10-11", "dax"], 100 * np.log(1.1))


def test_index_return_spans_foreign_holiday_and_is_nan_on_it():
    """Foreign market closed on NYSE day 10-14: NaN there, and the next local
    return spans the closure (10-11 to 10-15)."""
    levels = pd.DataFrame(
        {"ftse": [100.0, 102.0, 105.0]},
        index=pd.DatetimeIndex(["2019-10-10", "2019-10-11", "2019-10-15"]),
    )
    days = pd.DatetimeIndex(["2019-10-11", "2019-10-14", "2019-10-15"])
    out = cos.clean_index_returns(levels, days).set_index("date")
    assert np.isnan(out.loc["2019-10-14", "ftse"])
    assert np.isclose(out.loc["2019-10-15", "ftse"], 100 * np.log(105 / 102))


def test_index_return_dropped_on_days_nyse_is_closed():
    """A local trading day that is not an NYSE day produces no row."""
    levels = pd.DataFrame(
        {"smi": [100.0, 101.0, 103.0]},
        index=pd.DatetimeIndex(["2019-11-27", "2019-11-28", "2019-11-29"]),
    )
    days = pd.DatetimeIndex(["2019-11-27", "2019-11-29"])  # NYSE closed 11-28
    out = cos.clean_index_returns(levels, days).set_index("date")
    assert list(out.index) == list(days)
    assert np.isclose(out.loc["2019-11-29", "smi"], 100 * np.log(103 / 101))


def test_index_levels_that_are_not_positive_are_ignored():
    levels = pd.DataFrame(
        {"cac": [100.0, 0.0, 101.0]},
        index=pd.DatetimeIndex(["2019-10-09", "2019-10-10", "2019-10-11"]),
    )
    days = pd.DatetimeIndex(["2019-10-10", "2019-10-11"])
    out = cos.clean_index_returns(levels, days).set_index("date")
    assert np.isclose(out.loc["2019-10-11", "cac"], 100 * np.log(1.01))


def test_bond_equivalent_yield_of_a_discount_rate():
    assert np.isclose(cos.bond_equivalent_yield(10.0), 365 * 10 / (360 - 10 * 91 / 100))
    assert cos.bond_equivalent_yield(10.0) > 10.0  # a bond-equivalent yield is higher


def test_three_month_change_switches_series_without_differencing_across_them():
    days = pd.DatetimeIndex(pd.bdate_range("2000-01-03", "2000-01-10"))
    bills = pd.Series([5.0, 5.1, 5.2, 5.3, 5.4, 5.5], index=days)
    constant_maturity = pd.Series([np.nan, np.nan, 5.9, 6.0, 6.2, 6.1], index=days)
    raw = pd.DataFrame({"DGS3MO": constant_maturity, "DTB3": bills})
    out = cos.three_month_changes(raw, days)
    by = cos.bond_equivalent_yield(bills)
    # up to and including the first DGS3MO day: bill changes
    assert np.isnan(out.iloc[0])
    assert np.isclose(out.iloc[1], by.iloc[1] - by.iloc[0])
    assert np.isclose(out.iloc[2], by.iloc[2] - by.iloc[1])  # not 5.9 minus a bill level
    # afterwards: DGS3MO changes
    assert np.isclose(out.iloc[3], 0.1)
    assert np.isclose(out.iloc[4], 0.2)
    assert np.isclose(out.iloc[5], -0.1)


def test_three_month_change_is_unchanged_without_a_dtb3_column():
    days = pd.DatetimeIndex(pd.bdate_range("2000-01-03", "2000-01-06"))
    raw = pd.DataFrame({"DGS3MO": [5.0, 5.2, np.nan, 5.5]}, index=days)
    out = cos.three_month_changes(raw, days)
    assert np.isnan(out.iloc[0]) and np.isclose(out.iloc[1], 0.2)
    assert np.isnan(out.iloc[2])  # bond holiday stays NaN
    assert np.isclose(out.iloc[3], 0.3)


def test_bond_holiday_after_the_switch_is_not_filled_from_bills():
    days = pd.DatetimeIndex(pd.bdate_range("2000-01-03", "2000-01-07"))
    raw = pd.DataFrame(
        {"DGS3MO": [5.0, 5.2, np.nan, 5.5, 5.6], "DTB3": [4.9, 5.0, 5.1, 5.2, 5.3]}, index=days
    )
    out = cos.three_month_changes(raw, days)
    assert np.isnan(out.iloc[2])
    assert np.isclose(out.iloc[3], 0.3)  # spans the holiday, measured on DGS3MO
