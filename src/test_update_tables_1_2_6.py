"""Tests for the update of Tables 1, 2 and 6."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import update_tables_1_2_6 as update
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
TABLE_1_UPDATE = DATA_DIR / "table_1_update.parquet"
TABLE_2_UPDATE = DATA_DIR / "table_2_update.parquet"
TABLE_4_UPDATE = DATA_DIR / "table_4_update.parquet"
TABLE_6_UPDATE = DATA_DIR / "table_6_update.parquet"

START, END = pd.Timestamp("2011-04-01"), pd.Timestamp("2011-12-30")
DAYS = pd.bdate_range("2011-01-03", "2012-01-31")
# One meeting before the sample, three inside it, one after it.
MEETINGS = pd.to_datetime(["2011-03-15", "2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25"])


def needs(*files):
    return pytest.mark.skipif(not all(f.exists() for f in files), reason="needs the update to be built")


def one_on_meeting_days():
    return np.where(DAYS.isin(MEETINGS), 1.0, 0.0) + np.tile([0.01, -0.01], len(DAYS))[: len(DAYS)]


def test_table_6_counts_only_the_meetings_inside_the_sample():
    clean = pd.DataFrame({"date": DAYS} | {c: one_on_meeting_days() for c in update.table_6.INDEX_COLUMNS.values()})
    table = update.build_table_6(clean, MEETINGS, START, END)
    assert (table.loc["N. of FOMC"] == 3).all()
    assert table.loc["pre-FOMC dummy"].between(0.97, 1.03).all()


def test_nikkei_checks_see_through_one_extreme_meeting():
    days = pd.bdate_range("2011-04-01", periods=40)
    returns = np.full(40, 0.1)
    returns[0] = 50.0  # one extreme meeting
    clean = pd.DataFrame({"date": days, "nikkei": returns})
    checks = update.nikkei_checks(clean, days, days[0], days[-1]).iloc[0]
    assert checks["meetings"] == 40
    assert checks["mean"] > 1.0 and checks["trimmed mean"] == pytest.approx(0.1)
    assert checks["share positive"] == 1.0 and checks["blocks with positive mean"] == 4


def test_table_2_puts_every_column_on_the_same_sample():
    columns = ["rx_close", "rx_2pm2pm", "r_2pm_close", "rx_close_2pm", "rx_close2_2pm"]
    returns = pd.DataFrame({"date": DAYS} | {c: one_on_meeting_days() for c in columns})
    table = update.build_table_2(returns, MEETINGS, START, END)
    assert (table.loc["N. of FOMC"] == 3).all()
    in_sample = ((DAYS >= START) & (DAYS <= END)).sum()
    assert table.loc["Obs.", "2pm-to-2pm (2)"] == table.loc["Obs.", "close-to-close"] == in_sample


def test_table_1_splits_meeting_days_from_other_days():
    panel = pd.DataFrame({"date": DAYS} | {c: one_on_meeting_days() for c, _ in update.table_1.POST1994_ROWS.values()})
    table = update.build_table_1(panel, MEETINGS, START, END)
    assert (table["pre n"] == 3).all()
    assert (table["pre mean"] > 0.9).all() and (table["other mean"].abs() < 0.02).all()


@needs(TABLE_2_UPDATE, TABLE_4_UPDATE)
def test_tables_2_and_4_agree_on_the_same_regression():
    """Column (2) of Table 2 and the post-paper column of Table 4 are the same regression."""
    table_2 = pd.read_parquet(TABLE_2_UPDATE)["2pm-to-2pm (2)"]
    table_4 = pd.read_parquet(TABLE_4_UPDATE).iloc[:, 1]
    assert table_2["N. of FOMC"] == table_4["N. of FOMC"]
    assert table_2["coef"] == pytest.approx(table_4["pre-FOMC dummy"], abs=1e-9)
    assert table_2["se"] == pytest.approx(table_4["pre-FOMC dummy s.e."], abs=1e-9)


@needs(TABLE_1_UPDATE, TABLE_2_UPDATE)
def test_tables_1_and_2_agree_on_the_mean_pre_fomc_return():
    table_1 = pd.read_parquet(TABLE_1_UPDATE)
    table_2 = pd.read_parquet(TABLE_2_UPDATE)
    assert table_1.loc["SPX-2pm", "pre mean"] == pytest.approx(table_2.loc["coef", "2pm-to-2pm (1)"], abs=1e-9)
    assert table_1.loc["SPX-2pm", "pre n"] == table_2.loc["N. of FOMC", "2pm-to-2pm (1)"]


@needs(TABLE_2_UPDATE, TABLE_6_UPDATE)
def test_no_index_has_more_meetings_than_the_sp500():
    """A foreign market can be closed on a meeting day, so an index can have fewer, never more."""
    meetings = pd.read_parquet(TABLE_2_UPDATE).loc["N. of FOMC", "close-to-close"]
    counts = pd.read_parquet(TABLE_6_UPDATE).loc["N. of FOMC"]
    assert (counts <= meetings).all() and (counts >= 0.9 * meetings).all()
