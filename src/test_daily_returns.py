"""Tests for the daily returns step, including checks against second sources."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
from clean_daily_returns import calc_log_excess_return
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
DAILY_FILE = DATA_DIR / "clean_daily_returns.parquet"
RAW_SP500_FILE = DATA_DIR / "crsp_sp500_daily.parquet"
FRENCH_FILE = DATA_DIR / "french_factors_daily.parquet"
SPY_DAILY_FILE = DATA_DIR / "clean_spy_daily.parquet"
PRICES_FILE = DATA_DIR / "clean_intraday_prices.parquet"
CALENDAR_FILE = DATA_DIR / "fomc_scheduled_meetings.csv"


def needs(*files):
    """Skip a test unless every data file it reads has been built."""
    return pytest.mark.skipif(
        not all(f.exists() for f in files), reason="needs downloaded data"
    )


# Tolerances fixed before looking at the results.
# The paper's sample for Table 2.
PAPER_SAMPLE = ("1994-09-01", "2011-03-31")
# Our ex-dividend return and the published S&P 500 index return measure the same
# 500 stocks, so they should be almost identical. The CRSP total-market return,
# which has the same column name in another table, correlates about 0.99 with the
# index and differs by more than 10 basis points on an average day.
MIN_SP500_INDEX_CORRELATION = 0.995
MAX_SP500_INDEX_GAP_BP = 5.0
# A loose sanity check on dates and units: the S&P 500 is most of the US market.
MIN_SP500_MARKET_CORRELATION = 0.95
# Footnote 11 of the paper: the close-to-close return on July 1, 1998 was 1.3%.
JULY_1_1998_RETURN = 1.3
JULY_1_1998_TOLERANCE = 0.1
# The paper drops this scheduled meeting (statement released in the morning) and
# keeps July 1, 1998 in its close-to-close sample (only its intraday data is missing).
DROPPED_MEETING = pd.Timestamp("1996-03-26")
KEPT_MEETING = pd.Timestamp("1998-07-01")
# TAQ volume here covers regular hours only; CRSP reports the full day.
MIN_VOLUME_CORRELATION = 0.95
VOLUME_RATIO_RANGE = (0.80, 1.05)


def test_log_excess_return_known_values():
    """A 1% return with a 0.01% risk-free rate is a 0.985% log excess return."""
    rx = calc_log_excess_return(pd.Series([0.01, 0.0001]), pd.Series([0.0001, 0.0001]))
    assert rx.iloc[0] == pytest.approx(0.98503, abs=1e-4)
    assert rx.iloc[1] == pytest.approx(0.0)


@needs(RAW_SP500_FILE)
def test_returns_are_the_sp500_and_not_the_whole_market():
    """Validation: our ex-dividend return matches the published S&P 500 index return."""
    raw = pd.read_parquet(RAW_SP500_FILE)
    raw = raw[raw["date"].between(*PAPER_SAMPLE)].dropna(subset=["retx", "sprtrn"])
    gap_bp = 1e4 * (raw["retx"] - raw["sprtrn"]).abs().mean()
    assert raw["retx"].corr(raw["sprtrn"]) >= MIN_SP500_INDEX_CORRELATION
    assert gap_bp <= MAX_SP500_INDEX_GAP_BP, gap_bp


@needs(DAILY_FILE, CALENDAR_FILE)
def test_close_to_close_matches_paper_table_2():
    """Validation: rx_close reproduces Table 2, column 4 (September 1994 to March 2011)."""
    paper = pv.TABLE_2["close-to-close"]
    tol = pv.TOLERANCES
    daily = pd.read_parquet(DAILY_FILE)
    daily = daily[daily["date"].between(*PAPER_SAMPLE) & (daily["date"] != DROPPED_MEETING)]
    meetings = pd.read_csv(CALENDAR_FILE, parse_dates=["meeting_date"])["meeting_date"]
    is_fomc = daily["date"].isin(set(meetings) | {KEPT_MEETING})
    fomc, other = daily.loc[is_fomc, "rx_close"], daily.loc[~is_fomc, "rx_close"]

    assert abs(len(daily) - paper["obs"]) <= tol["table2_obs"], len(daily)
    assert len(fomc) == paper["n_fomc"], len(fomc)
    # With a constant, the dummy coefficient is the difference between the two means.
    assert abs((fomc.mean() - other.mean()) - paper["coef"]) <= tol["table2_coef"]
    assert abs(other.mean() - paper["const"]) <= tol["table2_coef"]
    sharpe = np.sqrt(pv.MEETINGS_PER_YEAR) * fomc.mean() / fomc.std()
    assert abs(sharpe - paper["sharpe"]) <= tol["table2_sharpe"], sharpe

    july = 100 * float(daily.loc[daily["date"] == KEPT_MEETING, "ret"].iloc[0])
    assert abs(july - JULY_1_1998_RETURN) <= JULY_1_1998_TOLERANCE, july


@needs(DAILY_FILE, FRENCH_FILE)
def test_sp500_tracks_french_market():
    """Sanity check on dates and units: S&P 500 and market excess returns move together."""
    daily = pd.read_parquet(DAILY_FILE)
    french = pd.read_parquet(FRENCH_FILE)
    merged = daily.merge(french[["date", "mkt_rf"]], on="date")
    merged = merged[merged["date"] >= "1960-01-01"]
    sp500_excess = merged["ret"] - merged["rf"]
    assert sp500_excess.corr(merged["mkt_rf"]) >= MIN_SP500_MARKET_CORRELATION


@needs(DAILY_FILE, RAW_SP500_FILE, FRENCH_FILE)
def test_no_missing_trading_days():
    """Validation: CRSP and Ken French have the same trading days since 1960."""
    daily = pd.read_parquet(DAILY_FILE)
    raw = pd.read_parquet(RAW_SP500_FILE)
    french = pd.read_parquet(FRENCH_FILE)
    last_common_day = min(raw["date"].max(), french["date"].max())

    in_range = (french["date"] >= "1960-01-01") & (french["date"] <= last_common_day)
    assert not set(french.loc[in_range, "date"]) - set(daily["date"])
    # and the other way: merging in the risk-free rate dropped no CRSP day
    in_range = (raw["date"] >= "1960-01-01") & (raw["date"] <= last_common_day)
    assert not set(raw.loc[in_range, "date"]) - set(daily["date"])


@needs(PRICES_FILE, SPY_DAILY_FILE)
def test_taq_volume_matches_crsp():
    """Validation: SPY daily volume summed from TAQ agrees with CRSP."""
    prices = pd.read_parquet(PRICES_FILE)
    taq = prices.loc[prices["source"] == "spy", ["date", "volume"]]
    crsp = pd.read_parquet(SPY_DAILY_FILE)[["date", "vol"]]
    merged = taq.merge(crsp, on="date")
    ratio = merged["volume"] / merged["vol"]
    low, high = VOLUME_RATIO_RANGE
    assert merged["volume"].corr(merged["vol"]) >= MIN_VOLUME_CORRELATION
    assert low <= ratio.median() <= high
