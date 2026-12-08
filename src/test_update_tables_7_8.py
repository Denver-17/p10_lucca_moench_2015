"""Tests for the update of Tables 7 and 8."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import update_tables_7_8 as update
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
TABLE_2_UPDATE = DATA_DIR / "table_2_update.parquet"
TABLE_7_UPDATE = DATA_DIR / "table_7_update.parquet"
TABLE_8_UPDATE = DATA_DIR / "table_8_update.parquet"

START, END = pd.Timestamp("2011-04-01"), pd.Timestamp("2011-12-30")
DAYS = pd.bdate_range("2011-01-03", "2012-01-31")
# One meeting before the sample, three inside it, one after it.
MEETINGS = pd.to_datetime(["2011-03-15", "2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25"])
NOISE = np.tile([0.001, -0.001], len(DAYS))[: len(DAYS)]

# Events per year in the update against events per year in the replication's post-1994
# sample, whose counts were checked against the paper's (test_table_7_other_news.py).
# History of this check, stated plainly. Its first version, written before the update
# was run, required 170 to 190 events for a monthly release (188 months). Industrial
# production (200), the CPI (198) and the PPI (192) were outside it. The bounds were
# wrong, not the data: a release date is any day on which the series was published, and
# that includes annual revisions, so a monthly series has more release dates than
# months. The same is true in the paper's sample (the paper counts 206 CPI releases in
# 199 months). The check below does not assume one release per month.
TABLE_7 = DATA_DIR / "table_7.parquet"
MAX_CHANGE_IN_EVENTS_PER_YEAR = 0.10


def needs(*files):
    return pytest.mark.skipif(not all(f.exists() for f in files), reason="needs the update to be built")


def changes_with_a_move_on(days):
    """A table of daily changes that is one on the given days and about zero elsewhere."""
    move = np.where(DAYS.isin(days), 1.0, 0.0) + NOISE
    return pd.DataFrame({"date": DAYS} | {c: move for c in update.table_8.COLUMNS.values() if c != "ff"})


def test_table_8_dummy_is_on_the_day_before_or_on_the_announcement_day():
    day_before = DAYS[DAYS.searchsorted(MEETINGS) - 1]
    changes = changes_with_a_move_on(day_before)
    before = update.build_table_8(changes, MEETINGS, "before_announcement", START, END)
    on_the_day = update.build_table_8(changes, MEETINGS, "announcement_day", START, END)
    assert (before.loc["N. of FOMC"] == 3).all()
    assert before.loc["pre-FOMC dummy"].between(0.99, 1.01).all()
    assert on_the_day.loc["pre-FOMC dummy"].abs().max() < 0.02


def test_table_7_dummy_is_on_the_day_before_the_release():
    releases = pd.DataFrame({"date": pd.to_datetime(["2011-03-04", "2011-05-06", "2011-06-03"]), "event": "NFPAY"})
    day_before = DAYS[DAYS.searchsorted(releases["date"]) - 1]
    returns = pd.DataFrame({"date": DAYS, "rx_close": np.where(DAYS.isin(day_before), 1.0, 0.0) + NOISE})
    table = update.build_table_7(returns, releases, START, END)
    assert table.loc["No. of events", "NFPAY"] == 2  # the March release is before the sample
    assert table.loc["Pre-news dummy", "NFPAY"] == pytest.approx(1.0, abs=0.01)
    assert table.loc["No. of events", "CPI"] == 0


@needs(TABLE_2_UPDATE, TABLE_7_UPDATE)
def test_table_7_uses_the_same_days_as_table_2():
    table_7 = pd.read_parquet(TABLE_7_UPDATE)
    assert (table_7.loc["Obs."] == pd.read_parquet(TABLE_2_UPDATE).loc["Obs.", "close-to-close"]).all()


@needs(TABLE_7, TABLE_7_UPDATE)
def test_table_7_has_as_many_events_per_year_as_the_replication():
    replication = pd.read_parquet(TABLE_7)
    replication = replication[replication["panel"] == "post1994"].set_index("release")["No. of events"]
    updated = pd.read_parquet(TABLE_7_UPDATE).loc["No. of events"]
    start, end = update.table_7.PANELS["post1994"][:2]
    years_replication = (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25
    years_update = (update.END_DATE - update.UPDATE_START).days / 365.25
    for release in update.table_7.EVENTS:
        ratio = (updated[release] / years_update) / (replication[release] / years_replication)
        assert abs(ratio - 1) <= MAX_CHANGE_IN_EVENTS_PER_YEAR, (release, updated[release], replication[release])


@needs(TABLE_2_UPDATE, TABLE_8_UPDATE)
def test_table_8_has_no_more_meetings_than_table_2():
    """The bond market can be closed on the day before a meeting, so fewer is possible, never more."""
    meetings = pd.read_parquet(TABLE_2_UPDATE).loc["N. of FOMC", "close-to-close"]
    counts = pd.read_parquet(TABLE_8_UPDATE).loc["N. of FOMC"]
    assert (counts <= meetings).all() and (counts >= 0.9 * meetings).all()
