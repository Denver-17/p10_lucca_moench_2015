"""Tests for the FOMC meeting dates pull. The real-data tests are skipped when the saved CSV isn't in DATA_DIR."""

from pathlib import Path

import pandas as pd
import pytest

from pull_fomc_dates import CSV_NAME, schedule_release_times
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
# 245, not Table 4's 244: the paper's own counts disagree
# (113 in Table 4 vs 114 in Figure B.1 for 1980-93).
EXPECTED_COUNTS = {("1960-01-01", "2011-03-31"): 524, ("1994-09-01", "2011-03-31"): 131,
                   ("1980-01-01", "2011-03-31"): 245}
MEETINGS_PER_YEAR = 8
RECENT_YEARS = range(2021, 2027)


def test_release_times_by_era():
    """Checks the scheduled release time in each era: none before September 1994, 2:15pm, 12:30pm on press-conference days, and 2:00pm from March 2013."""
    df = pd.DataFrame({"meeting_date": pd.to_datetime(
        ["1990-02-07", "1995-02-01", "2011-04-27", "2011-08-09", "2013-03-20"])})
    times = schedule_release_times(df)["scheduled_release_time"]
    assert pd.isna(times.iloc[0])
    expected = pd.to_datetime(["1995-02-01 14:15", "2011-04-27 12:30", "2011-08-09 14:15", "2013-03-20 14:00"])
    assert list(times.iloc[1:]) == list(expected)


@pytest.fixture(scope="module")
def meetings():
    """Loads the meeting dates from the saved CSV."""
    path = DATA_DIR / CSV_NAME
    if not path.exists():
        pytest.skip("fomc_scheduled_meetings.csv not found in DATA_DIR; run pull_fomc_dates.py first.")
    return pd.read_csv(path, parse_dates=["meeting_date"])["meeting_date"]


@pytest.mark.parametrize("window, expected", EXPECTED_COUNTS.items())
def test_meeting_counts_match_the_paper(meetings, window, expected):
    """Checks the number of scheduled meetings in the paper's samples."""
    assert meetings.between(*window).sum() == expected


def test_every_recent_year_has_eight_meetings(meetings):
    """Checks that every year from 2021 to 2026 has eight meetings, so no year drops out between the historical and calendar pages."""
    counts = meetings.dt.year.value_counts()
    assert all(counts.get(year, 0) == MEETINGS_PER_YEAR for year in RECENT_YEARS)


def test_dates_are_unique_sorted_weekdays(meetings):
    """Checks that the meeting dates are unique, in order and all on weekdays."""
    assert meetings.is_unique and meetings.is_monotonic_increasing
    assert (meetings.dt.dayofweek < 5).all()


def test_paper_exclusions_are_out_and_october_1965_is_in(meetings):
    """Checks that the meetings the paper excludes are dropped and that October 12, 1965 was added back."""
    dropped = pd.to_datetime(["1979-10-06", "1990-12-18", "1996-03-26", "1998-07-01"])
    assert not meetings.isin(dropped).any()
    assert (meetings == pd.Timestamp("1965-10-12")).any()
