"""Tests for table_8_fixed_income: synthetic data always runs, the real-data check skips."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
import table_8_fixed_income as t8
from fomc_dates import EXCLUDED_DATES
from settings import config

# ---------- Synthetic-data tests (always run) ----------

RATE_COLUMNS = ["ed4", "tsy_3m", "tsy_2y", "tsy_5y", "tsy_10y"]


def _synthetic(seed=0):
    """Random daily changes on weekdays and a meeting every 31st weekday (never an excluded day)."""
    days = pd.bdate_range("1980-01-01", "2011-03-31")
    rng = np.random.default_rng(seed)
    changes = pd.DataFrame({"date": days})
    for column in RATE_COLUMNS:
        changes[column] = rng.normal(0.0, 0.05, len(days))
    fomc = pd.DatetimeIndex(days[5::31]).difference(EXCLUDED_DATES)
    return changes, fomc


def test_contract_is_front_month_then_next_month_in_the_last_third():
    dates = pd.to_datetime(["2008-01-10", "2008-01-20", "2008-01-21", "2008-02-19", "2008-12-29"])
    months = t8.fed_funds_contract_month(dates)
    assert list(months) == list(
        pd.to_datetime(["2008-01-01", "2008-01-01", "2008-02-01", "2008-02-01", "2009-01-01"])
    )


def _fed_funds_panel():
    """Two contracts with very different rate levels, so a change across contracts would be huge."""
    days = pd.bdate_range("2008-01-14", "2008-01-25")
    january = pd.DataFrame({"date": days, "contract_month": pd.Timestamp("2008-01-01")})
    january["rate_settlement"] = 4.00 + 0.01 * np.arange(len(days))
    february = pd.DataFrame({"date": days, "contract_month": pd.Timestamp("2008-02-01")})
    february["rate_settlement"] = 3.00 + 0.02 * np.arange(len(days))
    return pd.concat([january, february], ignore_index=True)


def test_fed_funds_change_stays_within_one_contract_across_the_roll():
    out = t8.fed_funds_changes(_fed_funds_panel()).set_index("date")["ff"]
    assert np.isnan(out.iloc[0])  # no previous day
    assert out.loc["2008-01-18"] == pytest.approx(0.01)  # January contract, first two-thirds
    # January 21 is the first day of the last third: February contract on both days,
    # not February today minus January yesterday (which would be about -1).
    assert out.loc["2008-01-21"] == pytest.approx(0.02)
    assert out.loc["2008-01-25"] == pytest.approx(0.02)


def test_fed_funds_panel_without_the_rate_column_is_an_error():
    with pytest.raises(ValueError, match="rate_settlement"):
        t8.fed_funds_changes(_fed_funds_panel().drop(columns="rate_settlement"))


def test_ff_column_appears_only_when_the_panel_is_given():
    changes, _ = _synthetic()
    assert "FF" not in t8.available_columns(t8.build_changes(changes))
    with_ff = t8.build_changes(changes, _fed_funds_panel())
    assert t8.available_columns(with_ff)[0] == "FF"
    assert with_ff["ff"].notna().sum() == len(pd.bdate_range("2008-01-14", "2008-01-25")) - 1


def test_pre_fomc_days_by_timing():
    days = pd.bdate_range("1993-01-01", "1995-12-29")
    fomc = pd.to_datetime(["1993-07-07", "1995-02-01", "1995-03-27"])  # the last one is a Monday
    assert list(t8.pre_fomc_days(fomc, days, "announcement_day")) == list(fomc)
    assert list(t8.pre_fomc_days(fomc, days, "before_announcement")) == list(
        pd.to_datetime(["1993-07-07", "1995-01-31", "1995-03-24"])
    )
    with pytest.raises(ValueError):
        t8.pre_fomc_days(fomc, days, "something_else")


def test_before_announcement_recovers_an_effect_ahead_of_the_news_only():
    changes, fomc = _synthetic()
    marked = t8.pre_fomc_days(fomc, changes["date"], "before_announcement")
    changes.loc[changes["date"].isin(marked), "tsy_2y"] += 1.0
    before = t8.estimate_column(changes, fomc, "tsy_2y", "1994-09-01")
    same_day = t8.estimate_column(changes, fomc, "tsy_2y", "1994-09-01", timing="announcement_day")
    assert before["pre-FOMC dummy"] == pytest.approx(1.0, abs=0.05)
    assert abs(same_day["pre-FOMC dummy"]) < 0.05
    # Before 1994 the two timings mark the same days
    old_a = t8.estimate_column(changes, fomc, "tsy_2y", "1980-01-02", end="1993-12-31")
    old_b = t8.estimate_column(
        changes, fomc, "tsy_2y", "1980-01-02", end="1993-12-31", timing="announcement_day"
    )
    assert old_a == old_b


def test_dummy_plus_constant_is_the_mean_on_marked_days():
    changes, fomc = _synthetic()
    column = t8.estimate_column(changes, fomc, "tsy_10y", "1994-09-01", timing="announcement_day")
    in_sample = changes[changes["date"].between("1994-09-01", t8.END)]
    mean = in_sample.loc[in_sample["date"].isin(fomc), "tsy_10y"].mean()
    assert column["pre-FOMC dummy"] + column["Const."] == pytest.approx(mean)
    assert column["N. of FOMC"] == in_sample["date"].isin(fomc).sum()


def test_days_the_paper_excludes_are_dropped_from_the_sample():
    changes, fomc = _synthetic()
    column = t8.estimate_column(changes, fomc, "tsy_5y", "1994-09-01")
    in_sample = changes[changes["date"].between("1994-09-01", t8.END)]
    excluded = in_sample["date"].isin(EXCLUDED_DATES).sum()
    assert excluded == 2  # 1996-03-26 and 1998-07-01
    assert column["Obs."] == len(in_sample) - excluded


def test_missing_changes_are_dropped_and_the_day_before_skips_them():
    changes, fomc = _synthetic()
    meeting = fomc[fomc >= "1995-01-01"][0]
    day_before = changes.loc[changes["date"] < meeting, "date"].iloc[-1]
    two_before = changes.loc[changes["date"] < day_before, "date"].iloc[-1]
    changes.loc[changes["date"] == day_before, "tsy_3m"] = np.nan  # bond market closed
    marked = t8.pre_fomc_days(fomc, changes.loc[changes["tsy_3m"].notna(), "date"])
    assert two_before in marked and day_before not in marked


def test_post1980_panel_starts_each_column_where_the_paper_does():
    changes, fomc = _synthetic()
    table = t8.build_table(changes, fomc, "post1980")
    assert list(table.columns) == ["ED4", "TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"]
    assert list(table.index) == t8.ROWS
    assert table.loc["Obs.", "ED4"] < table.loc["Obs.", "TSY-3M"]
    ed4_days = changes[changes["date"].between(pv.TABLE_8_POST1980_START["ED4"], t8.END)]
    assert table.loc["Obs.", "ED4"] == len(ed4_days) - ed4_days["date"].isin(EXCLUDED_DATES).sum()


def test_comparison_pairs_ours_with_the_paper():
    changes, fomc = _synthetic()
    comparison = t8.compare_with_paper(t8.build_table(changes, fomc, "post1994"), pv.TABLE_8_POST1994)
    assert list(comparison["Instrument"]) == ["ED4", "TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"]
    assert comparison.loc[comparison["Instrument"] == "TSY-2Y", "Coef (paper)"].item() == 0.006
    assert comparison.loc[comparison["Instrument"] == "TSY-3M", "Obs (paper)"].item() == 4210


def test_latex_has_the_papers_rows_and_the_sample_start_row():
    changes, fomc = _synthetic()
    tables = {name: t8.build_table(changes, fomc, name) for name in t8.PANELS}
    latex = t8.format_latex(tables, {name: label for name, (_, label) in t8.PANELS.items()})
    assert "Post-1994 sample" in latex and "Post-1980 sample" in latex
    assert latex.count("pre-FOMC dummy") == 2 and latex.count("No. of FOMC") == 2
    assert latex.count("Sample start") == 1 and "1986:04" in latex


def test_comparable_columns_are_in_the_paper_and_exclude_ff():
    assert "FF" not in t8.COMPARABLE
    for name in t8.COMPARABLE:
        assert name in t8.COLUMNS and name in pv.TABLE_8_POST1994 and name in pv.TABLE_8_POST1980


# ---------- Real-data check (skips if data has not been pulled) ----------

DATA_DIR = Path(config("DATA_DIR"))
_FILES = ["clean_other_series.parquet", "fomc_scheduled_meetings.csv"]
needs_data = pytest.mark.skipif(
    not all((DATA_DIR / f).exists() for f in _FILES),
    reason="needs pulled data: run `doit clean_other_series` and the FOMC calendar pull first",
)


@pytest.fixture(scope="module")
def tables():
    from fomc_dates import load_announcement_dates

    changes = t8.build_changes(
        pd.read_parquet(DATA_DIR / "clean_other_series.parquet"), t8.load_fed_funds_panel()
    )
    fomc_dates = load_announcement_dates(start="1980-01-01", end="2011-03-31")
    return {name: t8.build_table(changes, fomc_dates, name) for name in t8.PANELS}


@needs_data
@pytest.mark.parametrize("name", list(t8.PANELS))
def test_coefficients_are_within_one_basis_point_of_the_paper(tables, name):
    """The window that ends before the statement, against the paper's 2pm-to-2pm window."""
    paper = t8.PANELS[name][0]
    for instrument in t8.COMPARABLE:
        if instrument in t8.OUTSIDE_TOLERANCE:
            continue
        ours = tables[name].loc["pre-FOMC dummy", instrument]
        gap = abs(ours - paper[instrument]["coef"])
        assert gap <= pv.TOLERANCES["table8_coef"], (instrument, ours)


@needs_data
@pytest.mark.parametrize("instrument", t8.OUTSIDE_TOLERANCE)
def test_a_column_reported_as_a_miss_really_misses(tables, instrument):
    """If this fails the column now matches: take it off the list and out of the report."""
    gaps = [
        abs(tables[name].loc["pre-FOMC dummy", instrument] - t8.PANELS[name][0][instrument]["coef"])
        for name in t8.PANELS
    ]
    assert max(gaps) > pv.TOLERANCES["table8_coef"], (instrument, gaps)


@needs_data
@pytest.mark.parametrize("name", list(t8.PANELS))
def test_meeting_counts_match_the_paper(tables, name):
    """Within 2 of the paper's (the tolerance already fixed for Table 2's counts)."""
    paper = t8.PANELS[name][0]
    for instrument in t8.COMPARABLE:
        ours = tables[name].loc["N. of FOMC", instrument]
        assert abs(ours - paper[instrument]["n_fomc"]) <= pv.TOLERANCES["table2_obs"], (instrument, ours)
