"""Tests for the daily returns step, including checks against second sources."""

from pathlib import Path

import pandas as pd
import pytest

from clean_daily_returns import calc_log_excess_return
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
DAILY_FILE = DATA_DIR / "clean_daily_returns.parquet"
FRENCH_FILE = DATA_DIR / "french_factors_daily.parquet"
SPY_DAILY_FILE = DATA_DIR / "clean_spy_daily.parquet"
PRICES_FILE = DATA_DIR / "clean_intraday_prices.parquet"

needs_data = pytest.mark.skipif(
    not (DAILY_FILE.exists() and PRICES_FILE.exists()),
    reason="needs downloaded data",
)

# Tolerances fixed before looking at the results.
# The S&P 500 is most of the US market by value, so the two should move together.
MIN_SP500_MARKET_CORRELATION = 0.95
# TAQ volume here covers regular hours only; CRSP reports the full day.
MIN_VOLUME_CORRELATION = 0.95
VOLUME_RATIO_RANGE = (0.80, 1.05)


def test_log_excess_return_known_values():
    """A 1% return with a 0.01% risk-free rate is a 0.985% log excess return."""
    rx = calc_log_excess_return(pd.Series([0.01, 0.0001]), pd.Series([0.0001, 0.0001]))
    assert rx.iloc[0] == pytest.approx(0.98503, abs=1e-4)
    assert rx.iloc[1] == pytest.approx(0.0)


@needs_data
def test_sp500_tracks_french_market():
    """Validation: CRSP S&P 500 excess returns agree with Ken French's market."""
    daily = pd.read_parquet(DAILY_FILE)
    french = pd.read_parquet(FRENCH_FILE)
    merged = daily.merge(french[["date", "mkt_rf"]], on="date")
    merged = merged[merged["date"] >= "1960-01-01"]
    sp500_excess = merged["ret"] - merged["rf"]
    assert sp500_excess.corr(merged["mkt_rf"]) >= MIN_SP500_MARKET_CORRELATION


@needs_data
def test_no_missing_trading_days():
    """Validation: every trading day in Ken French's file since 1960 is in CRSP."""
    daily = pd.read_parquet(DAILY_FILE)
    french = pd.read_parquet(FRENCH_FILE)
    in_range = (french["date"] >= "1960-01-01") & (french["date"] <= daily["date"].max())
    missing = set(french.loc[in_range, "date"]) - set(daily["date"])
    assert not missing


@needs_data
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