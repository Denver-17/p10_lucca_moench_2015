"""Tests for the macroeconomic release dates used in Table 7."""

from pathlib import Path

import pandas as pd
import pytest

import clean_macro_release_dates as clean
import pull_macro_release_dates as pull
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
CLEAN_PATH = DATA_DIR / clean.CLEAN_FILE
needs_data = pytest.mark.skipif(not CLEAN_PATH.exists(), reason="needs downloaded data")

# Number of events in Table 7 of the paper, top panel (Sep 1, 1994 to Mar 30, 2011)
# and bottom panel (Jan 2, 1980 to Mar 30, 2011).
PAPER_COUNTS_POST1994 = {
    "NFPAY": 198, "INCLM": 861, "GDPADV": 66, "ISM": 199, "IP": 211,
    "HS": 197, "PPI": 204, "CPI": 206, "PI": 201,
}  # fmt: skip
PAPER_COUNTS_POST1980 = {
    "NFPAY": 369, "INCLM": 1627, "GDPADV": 125, "ISM": 375, "IP": 386,
    "HS": 372, "PPI": 375, "CPI": 381, "PI": 374,
}  # fmt: skip
# Tolerance fixed before comparing: our source is not the paper's, and a release can
# be dated a day apart or a stand-alone revision counted differently.
COUNT_TOLERANCE = 0.03  # relative
# The PPI series only starts in February 1982, so its long-sample count is not comparable.
NOT_COMPARABLE_POST1980 = {"PPI"}


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


def test_vintage_dates_are_parsed_and_sorted(monkeypatch):
    payload = {"vintage_dates": ["2008-11-07", "2008-10-03"]}
    monkeypatch.setattr(pull.requests, "get", lambda *a, **k: FakeResponse(200, payload))
    dates = pull.pull_vintage_dates("PAYEMS", "secret")
    assert list(dates) == [pd.Timestamp("2008-10-03"), pd.Timestamp("2008-11-07")]


def test_first_release_dates_keep_observation_and_release_day(monkeypatch):
    payload = {"observations": [{"date": "2008-07-01", "realtime_start": "2008-10-30", "value": "1"}]}
    monkeypatch.setattr(pull.requests, "get", lambda *a, **k: FakeResponse(200, payload))
    frame = pull.pull_first_release_dates("GDP", "secret")
    assert frame.loc[0, "observation_date"] == pd.Timestamp("2008-07-01")
    assert frame.loc[0, "release_date"] == pd.Timestamp("2008-10-30")


def test_a_failed_request_does_not_leak_the_api_key(monkeypatch):
    monkeypatch.setattr(pull.requests, "get", lambda *a, **k: FakeResponse(400))
    with pytest.raises(RuntimeError) as error:
        pull.pull_vintage_dates("PAYEMS", "secret-key-123")
    assert "secret-key-123" not in str(error.value)


def test_claims_come_out_on_thursday_or_the_trading_day_before_a_holiday():
    days = clean.nyse_trading_days("2008-11-01", "2008-12-31")
    claims = clean.weekly_claims_dates(days)
    assert pd.Timestamp("2008-11-20") in claims  # an ordinary Thursday
    assert pd.Timestamp("2008-11-26") in claims  # Wednesday before Thanksgiving
    assert pd.Timestamp("2008-11-27") not in claims  # Thanksgiving, market closed
    assert pd.Timestamp("2008-12-24") in claims  # Christmas falls on a Thursday
    assert claims.is_unique


def test_ism_is_the_first_trading_day_of_the_month():
    days = clean.nyse_trading_days("2008-08-01", "2009-01-31")
    ism = clean.ism_dates(days)
    assert pd.Timestamp("2008-09-02") in ism  # September 1, 2008 is Labor Day
    assert pd.Timestamp("2009-01-02") in ism  # January 1 is a holiday
    assert len(ism) == 6


def _raw(rows):
    return pd.DataFrame(rows, columns=["series_id", "release_date", "observation_date"]).apply(
        lambda col: pd.to_datetime(col) if col.name != "series_id" else col
    )


def test_advance_gdp_uses_gnp_before_1991q4_and_gdp_from_then_on():
    raw = _raw(
        [
            ["GNP", "1991-10-29", "1991-07-01"],  # last quarter taken from GNP
            ["GDP", "1991-12-04", "1991-07-01"],  # GDP history loaded in one block: not a release
            ["GDP", "1992-01-29", "1991-10-01"],  # first advance GDP estimate
            ["GNP", "1992-03-26", "1991-10-01"],  # GNP now comes later: ignored
            ["GNP", "1947-07-20", "1946-01-01"],  # old history loaded in one block: dropped
        ]
    )
    assert list(clean.advance_gdp_dates(raw)) == [
        pd.Timestamp("1991-10-29"),
        pd.Timestamp("1992-01-29"),
    ]


def test_ppi_switches_series_when_the_first_one_ends():
    raw = _raw(
        [
            ["PPIFGS", "2015-12-11", None],
            ["PPIFGS", "2016-01-15", None],  # last release of the discontinued series
            ["PPIACO", "2015-12-11", None],  # same release day: must not be counted twice
            ["PPIACO", "2016-02-17", None],
        ]
    )
    assert list(clean.ppi_dates(raw)) == [
        pd.Timestamp("2015-12-11"),
        pd.Timestamp("2016-01-15"),
        pd.Timestamp("2016-02-17"),
    ]


def test_build_returns_every_event_inside_the_date_range():
    rows = [[s, "2008-11-07", None] for s in pull.VINTAGE_SERIES.values()]
    rows += [["GDP", "2008-10-30", "2008-07-01"], ["GDP", "2009-01-30", "2008-10-01"]]
    out = clean.build_macro_release_dates(_raw(rows), "2008-10-01", "2008-12-31")
    assert set(out["event"]) == set(clean.EVENTS)
    assert out["date"].between("2008-10-01", "2008-12-31").all()
    assert list(out.loc[out["event"] == "GDPADV", "date"]) == [pd.Timestamp("2008-10-30")]
    assert not out.duplicated().any()


# ---------- Real-data checks (skip if the data has not been pulled) ----------


def _counts(start, end):
    data = clean.load_macro_release_dates()
    return data[data["date"].between(start, end)].groupby("event").size()


@needs_data
def test_event_counts_match_the_paper_post1994():
    ours = _counts("1994-09-01", "2011-03-30")
    for event, paper in PAPER_COUNTS_POST1994.items():
        assert abs(ours[event] - paper) <= COUNT_TOLERANCE * paper, (event, ours[event], paper)


@needs_data
def test_event_counts_match_the_paper_post1980():
    ours = _counts("1980-01-02", "2011-03-30")
    for event, paper in PAPER_COUNTS_POST1980.items():
        if event in NOT_COMPARABLE_POST1980:
            continue
        assert abs(ours[event] - paper) <= COUNT_TOLERANCE * paper, (event, ours[event], paper)


@needs_data
def test_known_release_days_are_in_the_data():
    data = clean.load_macro_release_dates()
    known = [
        ("GDPADV", "2008-10-30"),  # advance estimate for 2008Q3
        ("GDPADV", "1996-02-23"),  # 1995Q4, delayed by the government shutdown
        ("NFPAY", "2008-11-07"),  # employment report for October 2008
    ]
    for event, day in known:
        assert ((data["event"] == event) & (data["date"] == day)).any(), (event, day)
