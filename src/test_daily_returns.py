"""Tests for the daily returns step, including checks against second sources."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
from clean_daily_returns import (
    MAX_DAYS_CARRIED_FORWARD,
    add_risk_free_rate,
    calc_log_excess_return,
    extend_with,
    returns_from_index_levels,
    returns_from_spy_prices,
)
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
DAILY_FILE = DATA_DIR / "clean_daily_returns.parquet"
RAW_SP500_FILE = DATA_DIR / "crsp_sp500_daily.parquet"
FRENCH_FILE = DATA_DIR / "french_factors_daily.parquet"
SPY_DAILY_FILE = DATA_DIR / "clean_spy_daily.parquet"
PRICES_FILE = DATA_DIR / "clean_intraday_prices.parquet"
CALENDAR_FILE = DATA_DIR / "fomc_scheduled_meetings.csv"
RAW_SPY_FILE = DATA_DIR / "crsp_spy_daily.parquet"
COMP_SP500_FILE = DATA_DIR / "comp_sp500_daily.parquet"
COMP_SPY_FILE = DATA_DIR / "comp_spy_daily.parquet"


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
# CRSP and Compustat on the days both have. The same two thresholds as above are used,
# and they were fixed before the two sources were compared.
MIN_CRSP_COMPUSTAT_CORRELATION = MIN_SP500_INDEX_CORRELATION
MAX_CRSP_COMPUSTAT_GAP_BP = MAX_SP500_INDEX_GAP_BP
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


def test_risk_free_rate_is_carried_forward_only_after_the_file_ends():
    returns = pd.DataFrame(
        {"date": pd.to_datetime(["2026-09-28", "2026-09-29", "2026-09-30", "2026-10-01"]), "ret": 0.0}
    )
    french = pd.DataFrame({"date": pd.to_datetime(["2026-09-28", "2026-09-30"]), "rf": [0.0001, 0.0002]})
    merged = add_risk_free_rate(returns, french)
    # September 29 is inside the file's period and has no rate: dropped, not filled.
    assert list(merged["date"]) == list(pd.to_datetime(["2026-09-28", "2026-09-30", "2026-10-01"]))
    assert list(merged["rf"]) == [0.0001, 0.0002, 0.0002]


def test_a_stale_risk_free_file_stops_the_script():
    days = pd.bdate_range("2026-01-01", periods=MAX_DAYS_CARRIED_FORWARD + 2)
    returns = pd.DataFrame({"date": days, "ret": 0.0})
    french = pd.DataFrame({"date": days[:1], "rf": [0.0001]})
    with pytest.raises(SystemExit):
        add_risk_free_rate(returns, french)


def test_index_returns_come_from_the_two_levels():
    levels = pd.DataFrame(
        {
            "date": pd.to_datetime(["2025-01-02", "2025-01-03", "2025-01-06"]),
            "prccd": [100.0, 101.0, 99.99],
            "prccddiv": [200.0, 202.2, 200.178],
        }
    )
    returns = returns_from_index_levels(levels)
    assert list(returns["date"]) == list(levels["date"][1:])
    np.testing.assert_allclose(returns["retx"], [0.01, -0.01])
    np.testing.assert_allclose(returns["ret"], [0.011, -0.01])


def test_spy_return_includes_the_dividend_on_the_ex_dividend_day():
    prices = pd.DataFrame(
        {
            "date": pd.to_datetime(["2025-03-20", "2025-03-21", "2025-03-24"]),
            "prccd": [500.0, 498.0, 503.0],
            "div": [np.nan, 2.0, np.nan],
            "cshtrd": [1.0, 2.0, 3.0],
        }
    )
    returns = returns_from_spy_prices(prices).set_index("date")
    assert returns.loc["2025-03-21", "retx"] == pytest.approx(-0.004)
    assert returns.loc["2025-03-21", "ret"] == pytest.approx(0.0)
    assert returns.loc["2025-03-24", "ret"] == returns.loc["2025-03-24", "retx"]


def test_second_source_is_used_only_after_the_first_ends():
    first = pd.DataFrame({"date": pd.to_datetime(["2024-12-30", "2024-12-31"]), "ret": [1.0, 2.0]})
    second = pd.DataFrame({"date": pd.to_datetime(["2024-12-31", "2025-01-02"]), "ret": [9.0, 3.0]})
    assert list(extend_with(first, second)["ret"]) == [1.0, 2.0, 3.0]


def _gap_and_correlation(crsp, compustat, column):
    merged = crsp.merge(compustat, on="date", suffixes=("_crsp", "_comp")).dropna()
    gap_bp = 1e4 * (merged[f"{column}_crsp"] - merged[f"{column}_comp"]).abs().mean()
    return len(merged), gap_bp, merged[f"{column}_crsp"].corr(merged[f"{column}_comp"])


@needs(RAW_SP500_FILE, COMP_SP500_FILE)
@pytest.mark.parametrize("column", ["ret", "retx"])
def test_compustat_sp500_agrees_with_crsp_where_they_overlap(column):
    """Validation: the source used after CRSP ends gives CRSP's returns before it ends."""
    compustat = returns_from_index_levels(pd.read_parquet(COMP_SP500_FILE))
    days, gap_bp, correlation = _gap_and_correlation(pd.read_parquet(RAW_SP500_FILE), compustat, column)
    assert days > 250
    assert correlation >= MIN_CRSP_COMPUSTAT_CORRELATION
    assert gap_bp <= MAX_CRSP_COMPUSTAT_GAP_BP


@needs(RAW_SPY_FILE, COMP_SPY_FILE)
@pytest.mark.parametrize("column", ["ret", "retx"])
def test_compustat_spy_agrees_with_crsp_where_they_overlap(column):
    compustat = returns_from_spy_prices(pd.read_parquet(COMP_SPY_FILE))
    days, gap_bp, correlation = _gap_and_correlation(pd.read_parquet(RAW_SPY_FILE), compustat, column)
    assert days > 250
    assert correlation >= MIN_CRSP_COMPUSTAT_CORRELATION
    assert gap_bp <= MAX_CRSP_COMPUSTAT_GAP_BP


@needs(DAILY_FILE, RAW_SP500_FILE, COMP_SP500_FILE)
def test_no_day_is_lost_where_the_two_sources_join():
    """Every Compustat day after CRSP's last day is in the cleaned file, if it has a risk-free rate."""
    daily = pd.read_parquet(DAILY_FILE)
    last_crsp_day = pd.read_parquet(RAW_SP500_FILE)["date"].max()
    compustat = pd.read_parquet(COMP_SP500_FILE)
    expected = compustat.loc[
        (compustat["date"] > last_crsp_day) & (compustat["date"] <= daily["date"].max()), "date"
    ]
    assert len(expected) > 0
    assert not set(expected) - set(daily["date"])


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
