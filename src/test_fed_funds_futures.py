"""Tests for the Fed funds futures pulls, cleaning and merge. The real-data test is skipped when the cleaned files aren't in DATA_DIR."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from clean_fed_funds_futures import price_at
from merge_fed_funds_futures import build_panel, next_meeting_rule, paper_rule_month
from pull_fed_funds_futures_databento import (
    OUTRIGHT_PATTERN,
    assert_query_is_free,
    clamp_start_date,
    contract_month,
)
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
# One tick is the smallest price step; the two sources match
# exactly on 99.95% of shared contract-days.
TICK = 0.0025
MIN_SHARE_WITHIN_TICK = 0.99
OVERLAP = ("2010-06-07", "2015-07-06")


def test_contract_month_uses_the_date_for_the_decade():
    """Checks that the one-digit year in a symbol is read relative to the date, so ZQH0 at the end of 2029 is March 2030."""
    symbols = pd.Series(["ZQF6", "ZQZ5", "ZQH0"])
    dates = pd.Series(pd.to_datetime(["2026-12-03", "2025-06-15", "2029-12-31"]))
    expected = pd.to_datetime(["2026-01-01", "2025-12-01", "2030-03-01"])
    assert list(contract_month(symbols, dates)) == list(expected)


def test_outright_pattern_rejects_spreads():
    """Checks that the pattern keeps outright contracts and drops calendar spreads."""
    assert pd.Series(["ZQF6"]).str.fullmatch(OUTRIGHT_PATTERN).all()
    assert not pd.Series(["ZQF6-ZQG6"]).str.fullmatch(OUTRIGHT_PATTERN).any()


def test_cost_guard_stops_any_paid_query():
    """Checks that the cost guard lets a free query through and stops any query that costs money."""
    assert_query_is_free(0.0)
    with pytest.raises(SystemExit):
        assert_query_is_free(0.01)


def test_start_date_is_clamped_to_the_dataset_start():
    """Checks that a start date before Databento's data begins is moved up to 2010-06-06."""
    assert pd.Timestamp(clamp_start_date("1960-01-01")) == pd.Timestamp("2010-06-06")
    assert pd.Timestamp(clamp_start_date("2015-01-01")) == pd.Timestamp("2015-01-01")


def test_price_at_takes_the_last_bar_at_or_before_the_cutoff():
    """Checks that the 2pm and 1:45pm prices come from the last bar at or before each cutoff, with the right staleness."""
    day = pd.Timestamp("2016-06-15")
    bars = pd.DataFrame({
        "date": day,
        "contract_month": pd.Timestamp("2016-07-01"),
        "timestamp": pd.to_datetime(["2016-06-15 13:40", "2016-06-15 13:58", "2016-06-15 14:00"]),
        "close": [99.60, 99.61, 99.70],
    })
    at_2pm = price_at(bars, "13:59", "2pm").iloc[0]
    at_145 = price_at(bars, "13:44", "145pm").iloc[0]
    assert at_2pm["price_2pm"] == pytest.approx(99.61) and at_2pm["stale_min_2pm"] == 1
    assert at_145["price_145pm"] == pytest.approx(99.60) and at_145["stale_min_145pm"] == 4


def test_paper_rule_switches_in_the_last_third_of_the_month():
    """Checks that the paper's rule uses the next month's contract in the last third of the month, including in February and December."""
    dates = pd.Series(pd.to_datetime(["2008-01-20", "2008-01-21", "2015-02-19", "2008-12-25"]))
    expected = pd.to_datetime(["2008-01-01", "2008-02-01", "2015-03-01", "2009-01-01"])
    assert list(paper_rule_month(dates)) == list(expected)


def test_next_meeting_rule_counts_the_meeting_day():
    """Checks that a meeting day keeps its own meeting, the next day moves to the following meeting, and dates after the last meeting have none."""
    meetings = pd.Series(pd.to_datetime(["2008-01-30", "2008-03-18"]))
    dates = pd.Series(pd.to_datetime(["2008-01-30", "2008-01-31", "2008-03-19"]))
    meeting, month = next_meeting_rule(dates, meetings)
    assert list(month[:2]) == list(pd.to_datetime(["2008-01-01", "2008-03-01"]))
    assert pd.isna(meeting.iloc[2])


def test_panel_splices_the_sources_at_the_switch_date():
    """Checks that the panel uses WRDS before the switch date and Databento from then on, with rates of 100 minus the price."""
    contract = pd.Timestamp("2010-07-01")
    wrds = pd.DataFrame({"date": pd.to_datetime(["2010-06-04", "2010-06-07"]), "contract_month": contract,
                         "settlement": [99.79, 99.80]})
    databento = pd.DataFrame({"date": pd.to_datetime(["2010-06-04", "2010-06-07"]), "contract_month": contract,
                              "settlement": [99.785, 99.795]})
    for df in (wrds, databento):
        for col in ["open", "price_2pm", "price_145pm"]:
            df[col] = np.nan
    panel = build_panel(wrds, databento, pd.Series(pd.to_datetime(["2010-06-23", "2010-08-10"])))
    assert list(panel["source"]) == ["wrds", "databento"]
    assert panel["rate_settlement"].tolist() == pytest.approx([100 - 99.79, 100 - 99.795])
    assert panel["meeting_in_month"].isna().all()


@pytest.fixture(scope="module")
def overlap():
    """Loads the contract-days that WRDS and Databento both cover during the overlap."""
    paths = [DATA_DIR / "fed_funds_wrds_clean.parquet", DATA_DIR / "fed_funds_databento_clean.parquet"]
    if not all(p.exists() for p in paths):
        pytest.skip("Cleaned WRDS and Databento files not found in DATA_DIR.")
    wrds, databento = (pd.read_parquet(p, columns=["date", "contract_month", "settlement"]) for p in paths)
    both = wrds.merge(databento, on=["date", "contract_month"], suffixes=("_wrds", "_databento")).dropna()
    return both[both["date"].between(*OVERLAP)]


def test_wrds_and_databento_agree_on_the_overlap(overlap):
    """Checks that WRDS and Databento settlements agree within one tick on at least 99% of their shared contract-days."""
    gap = (overlap["settlement_wrds"] - overlap["settlement_databento"]).abs()
    assert len(overlap) > 0
    assert (gap <= TICK + 1e-9).mean() >= MIN_SHARE_WITHIN_TICK
