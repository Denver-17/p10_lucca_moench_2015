"""Tests for the intraday price cleaning and window-return calculations."""

from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from calc_intraday_window_returns import calc_window_returns
from clean_intraday_prices import build_daily_prices, calc_window_ends, get_price_at_time
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
RETURNS_FILE = DATA_DIR / "intraday_window_returns.parquet"

# Fixed before looking at the result: SPY and E-mini track the same index,
# so their daily 2pm-to-2pm returns should be almost perfectly correlated.
MIN_SPY_ES_CORRELATION = 0.99


def test_price_at_time_is_last_price_before_cutoff():
    """The 2pm price is the 13:59 bar, not the 14:00 bar."""
    bars = pd.DataFrame(
        {
            "minute": pd.to_datetime(
                ["2020-01-02 13:58", "2020-01-02 13:59", "2020-01-02 14:00"]
            ),
            "price": [100.0, 101.0, 102.0],
        }
    )
    assert get_price_at_time(bars, time(14, 0)).iloc[0] == 101.0


def test_window_returns_add_up():
    """2pm-to-2pm equals the prior day's 2pm-to-close plus close-to-2pm."""
    prices = pd.DataFrame(
        {
            "date": pd.date_range("2020-01-01", periods=4),
            "price_pre": [100.0, 102.0, 101.0, 105.0],
            "price_close": [101.0, 101.5, 103.0, 104.0],
        }
    )
    returns = calc_window_returns(prices)
    pieces = returns["r_2pm_close"].shift(1) + returns["r_close_2pm"]
    np.testing.assert_allclose(returns["r_2pm2pm"].iloc[1:], pieces.iloc[1:])


RELEASES = pd.Series(
    pd.to_datetime(["2011-03-15 14:15", "2011-04-27 12:30", "2013-01-30 14:15", "2013-03-20 14:00"]),
    index=pd.to_datetime(["2011-03-15", "2011-04-27", "2013-01-30", "2013-03-20"]),
)


def test_window_ends_15_minutes_before_the_release_in_force():
    days = pd.to_datetime(
        ["2011-03-15", "2011-04-26", "2011-04-27", "2011-04-28", "2013-03-19", "2013-03-20", "2013-03-21"]
    )
    ends = calc_window_ends(days, RELEASES).dt.strftime("%H:%M").tolist()
    assert ends == ["14:00", "14:00", "12:15", "14:00", "14:00", "13:45", "13:45"]


def test_window_end_is_2pm_on_every_day_of_the_papers_sample():
    days = pd.bdate_range("2003-09-10", "2011-03-31")
    paper_releases = pd.Series(
        pd.to_datetime(["2008-10-29 14:15", "2011-03-15 14:15"]),
        index=pd.to_datetime(["2008-10-29", "2011-03-15"]),
    )
    ends = calc_window_ends(days, paper_releases)
    assert (ends.dt.strftime("%H:%M") == "14:00").all()


def test_price_pre_is_the_last_price_before_the_window_ends():
    minutes = pd.to_datetime(
        ["2011-04-27 09:30", "2011-04-27 12:14", "2011-04-27 12:15", "2011-04-27 13:59", "2011-04-27 15:59",
         "2011-04-28 09:30", "2011-04-28 13:59", "2011-04-28 14:00", "2011-04-28 15:59"]
    )  # fmt: skip
    bars = pd.DataFrame({"minute": minutes, "price": [1.0, 2, 3, 4, 5, 6, 7, 8, 9], "volume": 1.0})
    daily = build_daily_prices(bars, RELEASES).set_index("date")
    assert daily.loc["2011-04-27", "price_pre"] == 2.0  # 12:14 bar, before the 12:30 release
    assert daily.loc["2011-04-27", "price_2pm"] == 4.0
    assert daily.loc["2011-04-28", "price_pre"] == daily.loc["2011-04-28", "price_2pm"] == 7.0


@pytest.mark.skipif(not RETURNS_FILE.exists(), reason="needs downloaded data")
def test_spy_and_es_returns_agree():
    """Validation: SPY (TAQ) and E-mini (Databento) give the same daily returns."""
    df = pd.read_parquet(RETURNS_FILE)
    wide = df.pivot(index="date", columns="source", values="r_2pm2pm").dropna()
    assert wide["spy"].corr(wide["es"]) >= MIN_SPY_ES_CORRELATION
    