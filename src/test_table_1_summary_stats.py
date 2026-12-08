"""Tests for table_1_summary_stats: synthetic data always runs, the real-data check skips."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
import table_1_summary_stats as t1
from settings import config

# ---------- Synthetic-data tests (always run) ----------


def _panel(seed=0):
    days = pd.bdate_range("1980-01-01", "2011-03-31")
    rng = np.random.default_rng(seed)
    panel = pd.DataFrame({"date": days})
    for row, (column, _) in {**t1.POST1994_ROWS, **t1.POST1980_ROWS}.items():
        if column not in panel:
            panel[column] = rng.normal(0.0, 1.0, len(days))
    panel["vix"] = 20 + rng.normal(0, 1, len(days))
    fomc = pd.DatetimeIndex(days[::31])
    return panel, fomc


def test_group_stats_values_and_nan_handling():
    stats = t1.group_stats(pd.Series([1.0, 2.0, 3.0, np.nan]))
    assert stats == {"mean": 2.0, "sd": 1.0, "max": 3.0, "min": 1.0, "n": 3.0}


def test_summarize_row_splits_pre_fomc_days_from_other_days():
    panel, fomc = _panel()
    panel.loc[panel["date"].isin(fomc), "rx_close"] = 9.0
    stats = t1.summarize_row(panel, fomc, "rx_close", "1994-09-01")
    in_sample = fomc[fomc >= "1994-09-01"]
    assert stats["pre"]["n"] == len(in_sample) and stats["pre"]["mean"] == 9.0
    assert stats["other"]["max"] < 9.0
    total = len(panel[panel["date"] >= "1994-09-01"])
    assert stats["pre"]["n"] + stats["other"]["n"] == total


def test_excluded_days_are_dropped_only_when_asked():
    panel, fomc = _panel()
    kept = t1.summarize_row(panel, fomc, "rx_close", "1994-09-01", exclude=False)
    dropped = t1.summarize_row(panel, fomc, "rx_close", "1994-09-01", exclude=True)
    # 1996-03-26 and 1998-07-01 are in the sample window, so excluding removes two days
    assert kept["pre"]["n"] + kept["other"]["n"] - (dropped["pre"]["n"] + dropped["other"]["n"]) == 2


def test_derived_series_vix_lag_and_mixed_spx_switch_to_intraday():
    days = pd.bdate_range("2003-08-25", "2003-09-19")
    panel = pd.DataFrame(
        {"date": days, "rx_close": 1.0, "vix": np.arange(len(days), dtype=float),
         "rx_2pm2pm": np.where(days >= "2003-09-10", 5.0, np.nan)}
    )  # fmt: skip
    out = t1.add_derived_series(panel)
    assert out["vix_lag1"].iloc[3] == 2.0 and np.isnan(out["vix_lag1"].iloc[0])
    assert (out.loc[out["date"] < "2003-09-10", "rx_mixed"] == 1.0).all()
    assert (out.loc[out["date"] >= "2003-09-10", "rx_mixed"] == 5.0).all()


def test_panel_tables_have_the_papers_rows_and_columns():
    panel, fomc = _panel()
    table = t1.build_panel_table(panel, fomc, "post1994")
    assert list(table.index) == list(t1.POST1994_ROWS) and "FF" not in table.index
    assert list(table.columns)[:5] == ["pre mean", "pre sd", "pre max", "pre min", "pre n"]
    assert list(t1.build_panel_table(panel, fomc, "post1980").index) == list(t1.POST1980_ROWS)


def test_ed4_post1980_starts_in_april_1986():
    panel, fomc = _panel()
    table = t1.build_panel_table(panel, fomc, "post1980")
    start = pd.Timestamp(t1.POST1980_START["ED4"])
    days = len(panel[panel["date"].between(start, t1.END)])
    assert table.loc["ED4", "pre n"] + table.loc["ED4", "other n"] == days
    spx_days = len(panel[panel["date"].between("1980-01-02", t1.END)])
    assert table.loc["TSY-3M", "pre n"] + table.loc["TSY-3M", "other n"] == spx_days


def test_comparison_pairs_ours_with_the_paper_for_both_groups():
    panel, fomc = _panel()
    table = t1.build_panel_table(panel, fomc, "post1994")
    comparison = t1.compare_with_paper(table, pv.TABLE_1_POST1994)
    dax = comparison[comparison["Series"] == "DAX"]
    assert list(dax["Group"]) == ["pre", "other"]
    assert dax.loc[dax["Group"] == "pre", "n (paper)"].item() == 131


def test_comparable_rows_exist_in_the_paper_and_in_our_tables():
    for name, (_, rows, paper) in t1.PANELS.items():
        for row in t1.COMPARABLE[name] + t1.COMPARABLE_COUNTS[name]:
            assert row in rows and row in paper, (name, row)


# ---------- Real-data check (skips if data has not been pulled) ----------

DATA_DIR = Path(config("DATA_DIR"))
_FILES = ["clean_daily_returns.parquet", "intraday_window_returns.parquet",
          "clean_other_series.parquet", "fomc_scheduled_meetings.csv"]  # fmt: skip
needs_data = pytest.mark.skipif(
    not all((DATA_DIR / f).exists() for f in _FILES),
    reason="needs pulled data: run the daily returns, intraday, other series and FOMC calendar tasks",
)


@pytest.fixture(scope="module")
def tables():
    from fomc_dates import load_announcement_dates

    panel = t1.build_panel()
    return {
        name: t1.build_panel_table(panel, load_announcement_dates(start=start, end=t1.END), name)
        for name, (start, _, _) in t1.PANELS.items()
    }


@needs_data
@pytest.mark.parametrize("name", ["post1994", "post1980"])
def test_means_and_standard_deviations_match_the_paper(tables, name):
    """Mean and sd within the proposed Table 1 tolerances, for the comparable rows."""
    paper, tol = t1.PANELS[name][2], pv.TOLERANCES
    for row in t1.COMPARABLE[name]:
        if row in t1.COUNTS_ONLY[name]:
            continue
        for group in ("pre", "other"):
            ours = tables[name].loc[row]
            assert abs(ours[f"{group} mean"] - paper[row][group]["mean"]) <= tol["table1_mean"], (row, group)
            assert abs(ours[f"{group} sd"] - paper[row][group]["sd"]) <= tol["table1_sd"], (row, group)


@needs_data
@pytest.mark.parametrize("name", ["post1994", "post1980"])
def test_announcement_counts_match_the_paper(tables, name):
    """Pre-FOMC counts within 2 of the paper's (the same tolerance as Table 2's counts)."""
    paper, tol = t1.PANELS[name][2], pv.TOLERANCES
    for row in t1.COMPARABLE[name]:
        assert abs(tables[name].loc[row, "pre n"] - paper[row]["pre"]["n"]) <= tol["table2_obs"], row


@needs_data
@pytest.mark.parametrize("name", ["post1994", "post1980"])
def test_all_day_counts_match_the_paper_where_the_basis_is_the_same(tables, name):
    paper, tol = t1.PANELS[name][2], pv.TOLERANCES
    for row in t1.COMPARABLE_COUNTS[name]:
        ours = tables[name].loc[row, "other n"]
        assert abs(ours - paper[row]["other"]["n"]) / paper[row]["other"]["n"] <= tol["table1_n_relative"], row
