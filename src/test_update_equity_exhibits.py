"""Tests for the update of Figure 1 and Tables 4, 5 and 12."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import update_equity_exhibits as update
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
TABLE_4_UPDATE = DATA_DIR / "table_4_update.parquet"
TABLE_12 = DATA_DIR / "table_12.parquet"
TABLE_12_UPDATE = DATA_DIR / "table_12_update.parquet"
UPDATE_MEETINGS = DATA_DIR / "update_meetings.parquet"

# Scheduled meetings from September 2003 to March 2011, the same 61 as in Table 5.
MEETINGS_IN_PAPER_SAMPLE_WITH_INTRADAY_DATA = 61
# The FOMC schedules eight meetings a year.
MAX_MEETINGS_PER_YEAR = 8


def needs(*files):
    return pytest.mark.skipif(not all(f.exists() for f in files), reason="needs the update to be built")


def test_label_is_first_and_last_year():
    assert update.label("2011-04-01", "2026-11-30") == "2011-2026"


def test_update_sample_starts_the_day_after_the_papers_sample_ends():
    samples = update.table_4_samples(
        pd.Timestamp("2003-09-10"), pd.Timestamp("2011-03-31"), pd.Timestamp("2026-11-30")
    )
    assert list(samples) == ["2003-2011", "2011-2026", "2003-2026", "1980-2026", "1960-2026"]
    assert samples["2003-2011"][1] == pd.Timestamp("2011-03-31")
    assert samples["2011-2026"][0] == pd.Timestamp("2011-04-01")


def test_changing_the_end_date_moves_every_update_sample_but_not_the_papers():
    samples = update.table_4_samples(
        pd.Timestamp("2003-09-10"), pd.Timestamp("2011-03-31"), pd.Timestamp("2030-06-30")
    )
    assert samples["2003-2011"] == (pd.Timestamp("2003-09-10"), pd.Timestamp("2011-03-31"))
    assert all(end == pd.Timestamp("2030-06-30") for name, (start, end) in samples.items() if name != "2003-2011")


def test_figure_uses_only_meetings_released_at_2pm():
    release_times = pd.Series(
        pd.to_datetime(["2011-04-27 12:30", "2013-01-30 14:15", "2013-03-20 14:00", "2027-01-27 14:00"]),
        index=pd.to_datetime(["2011-04-27", "2013-01-30", "2013-03-20", "2027-01-27"]),
    )
    meetings = update.meetings_at_2pm(release_times, pd.Timestamp("2011-04-01"), pd.Timestamp("2026-11-30"))
    assert list(meetings) == [pd.Timestamp("2013-03-20")]


@needs(TABLE_4_UPDATE)
def test_the_two_halves_add_up_to_the_whole():
    table = pd.read_parquet(TABLE_4_UPDATE)
    paper, after, both = table.columns[:3]
    assert table.loc["N. of FOMC", paper] == MEETINGS_IN_PAPER_SAMPLE_WITH_INTRADAY_DATA
    for row in ("Obs.", "N. of FOMC"):
        assert table.loc[row, paper] + table.loc[row, after] == table.loc[row, both]


@needs(TABLE_12, TABLE_12_UPDATE)
def test_update_of_table_12_reproduces_the_replication_for_2010():
    """Same code, same end year, more data on disk: the 2010 column must not move."""
    replication = pd.read_parquet(TABLE_12)["2010"]
    updated = pd.read_parquet(TABLE_12_UPDATE)["2010"]
    np.testing.assert_allclose(updated, replication, rtol=1e-9)


@needs(UPDATE_MEETINGS)
def test_update_meetings_are_after_the_papers_sample_and_at_most_eight_a_year():
    meetings = pd.read_parquet(UPDATE_MEETINGS)
    assert meetings["date"].min() > update.PAPER_END
    assert meetings["date"].max() <= update.END_DATE
    assert meetings["date"].dt.year.value_counts().max() <= MAX_MEETINGS_PER_YEAR
    assert meetings["rx"].notna().all()
