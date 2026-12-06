"""Tests for table_7_other_news: synthetic data always runs, the real-data check skips."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
import table_7_other_news as t7
from settings import config

# ---------- Synthetic-data tests (always run) ----------


def _synthetic(effect=0.0, seed=0):
    """Random returns on weekdays, and one release of every kind on the 10th weekday of each month."""
    days = pd.bdate_range("1980-01-01", "2011-04-15")
    rng = np.random.default_rng(seed)
    returns = pd.DataFrame({"date": days, "rx_close": rng.normal(0.0, 1.0, len(days))})
    by_month = pd.Series(days).groupby(days.to_period("M"))
    release_days = pd.DatetimeIndex(by_month.nth(9))
    releases = pd.concat(
        [pd.DataFrame({"date": release_days, "event": event}) for event in t7.EVENTS],
        ignore_index=True,
    )
    pre_days = t7.pre_news_days(release_days, days)
    returns.loc[returns["date"].isin(pre_days), "rx_close"] += effect
    return returns, releases, release_days


def test_pre_news_day_is_the_previous_trading_day():
    days = pd.bdate_range("2010-03-01", "2010-04-30").drop(pd.Timestamp("2010-04-02"))
    releases = pd.to_datetime(
        [
            "2010-03-05",  # a Friday: the day before is Thursday
            "2010-03-15",  # a Monday: the day before is the previous Friday
            "2010-04-02",  # Good Friday, market closed (employment report): Thursday
            "2010-03-01",  # first day of the data: there is no earlier trading day
        ]
    )
    assert list(t7.pre_news_days(releases, days)) == [
        pd.Timestamp("2010-03-04"),
        pd.Timestamp("2010-03-12"),
        pd.Timestamp("2010-04-01"),
    ]


def test_two_releases_with_the_same_pre_news_day_count_once():
    days = pd.bdate_range("2010-03-01", "2010-03-31")
    # Saturday and the following Monday both have Friday as the last trading day before them
    pre = t7.pre_news_days(pd.to_datetime(["2010-03-13", "2010-03-15"]), days)
    assert list(pre) == [pd.Timestamp("2010-03-12")]


def test_all_is_the_union_of_the_nine_dummies():
    days = pd.bdate_range("2010-03-01", "2010-03-31")
    returns = pd.DataFrame({"date": days, "rx_close": 0.0})
    releases = pd.DataFrame(
        {
            "date": pd.to_datetime(["2010-03-05", "2010-03-05", "2010-03-18"]),
            "event": ["NFPAY", "ISM", "CPI"],
        }
    )
    out = t7.add_pre_news_dummies(returns, releases)
    assert out["NFPAY"].sum() == 1 and out["ISM"].sum() == 1 and out["CPI"].sum() == 1
    assert out["GDPADV"].sum() == 0
    assert out[t7.ALL].sum() == 2  # March 4 (two releases the next day) and March 17
    assert set(out.loc[out[t7.ALL] == 1, "date"]) == {pd.Timestamp("2010-03-04"), pd.Timestamp("2010-03-17")}


def test_recovers_an_effect_placed_on_the_day_before_the_release():
    returns, releases, _ = _synthetic(effect=3.0)
    table = t7.build_table(returns, releases, "1994-09-01", "2011-03-30")
    assert table.loc["Pre-news dummy", "CPI"] == pytest.approx(3.0, abs=0.3)
    assert table.loc["t-stat", "CPI"] > 10


def test_an_effect_on_the_release_day_itself_is_not_picked_up():
    returns, releases, release_days = _synthetic(effect=0.0)
    returns.loc[returns["date"].isin(release_days), "rx_close"] += 3.0
    table = t7.build_table(returns, releases, "1994-09-01", "2011-03-30")
    assert abs(table.loc["Pre-news dummy", "CPI"]) < 0.5


def test_dummy_plus_constant_is_the_mean_on_pre_news_days():
    returns, releases, release_days = _synthetic(effect=0.4)
    table = t7.build_table(returns, releases, "1994-09-01", "2011-03-30")
    pre_days = t7.pre_news_days(release_days, pd.DatetimeIndex(returns["date"]))
    in_sample = returns[returns["date"].between("1994-09-01", "2011-03-30")]
    mean = in_sample.loc[in_sample["date"].isin(pre_days), "rx_close"].mean()
    assert table.loc["Pre-news dummy", "NFPAY"] + table.loc["Const.", "NFPAY"] == pytest.approx(mean)


def test_event_and_observation_counts():
    returns, releases, _ = _synthetic()
    table = t7.build_table(returns, releases, "1994-09-01", "2011-03-30")
    months = len(pd.period_range("1994-09", "2011-03", freq="M"))
    assert table.loc["No. of events", "IP"] == months
    assert table.loc["No. of events", t7.ALL] == months  # all nine share the same days here
    assert table.loc["Obs.", "IP"] == len(returns[returns["date"].between("1994-09-01", "2011-03-30")])


def test_sample_is_cut_after_the_dummies_are_built():
    """A release on the day after the sample ends still marks the last day of the sample."""
    days = pd.bdate_range("2011-03-01", "2011-04-15")
    returns = pd.DataFrame({"date": days, "rx_close": np.linspace(-1, 1, len(days))})
    releases = pd.DataFrame({"date": pd.to_datetime(["2011-03-31", "2011-03-10"]), "event": "PI"})
    table = t7.build_table(returns, releases, "2011-03-01", "2011-03-30")
    assert table.loc["No. of events", "PI"] == 2


def test_table_has_the_papers_columns_and_rows():
    returns, releases, _ = _synthetic()
    table = t7.build_table(returns, releases, "1980-01-02", "2011-03-30")
    assert list(table.columns) == list(pv.TABLE_7_POST1980) == [*t7.EVENTS, t7.ALL]
    assert list(table.index) == t7.ROWS


def test_comparison_pairs_ours_with_the_paper():
    returns, releases, _ = _synthetic()
    table = t7.build_table(returns, releases, "1994-09-01", "2011-03-30")
    comparison = t7.compare_with_paper(table, pv.TABLE_7_POST1994)
    assert list(comparison["Release"]) == list(pv.TABLE_7_POST1994)
    assert comparison.loc[comparison["Release"] == "GDPADV", "Events (paper)"].item() == 66
    assert comparison.loc[comparison["Release"] == "HS", "Coef (paper)"].item() == 0.13


def test_tolerance_is_the_larger_of_the_floor_and_the_papers_standard_error():
    floor = pv.TOLERANCES["table7_coef_floor"]
    assert t7.coefficient_tolerance({"se": 0.14}) == 0.14
    assert t7.coefficient_tolerance({"se": 0.03}) == floor


def test_stars_follow_the_usual_critical_values():
    assert [t7.significance_stars(t) for t in (0.5, -1.7, 2.0, -3.0)] == ["", "*", "**", "***"]


def test_latex_has_both_panels_in_the_papers_layout():
    returns, releases, _ = _synthetic(effect=3.0)
    tables = {
        name: t7.build_table(returns, releases, start, end)
        for name, (start, end, _, _) in t7.PANELS.items()
    }
    latex = t7.format_latex(tables)
    assert "Post-1994 sample" in latex and "Post-1980 sample" in latex
    assert latex.count("Pre-news dummy") == 2 and latex.count("No. of events") == 2
    assert "***" in latex and "[" in latex
    assert latex.count("&") == 7 * (len(t7.EVENTS) + 1)  # 1 header + 3 rows per panel


def test_not_comparable_columns_are_real_columns():
    for name, events in t7.NOT_COMPARABLE.items():
        assert name in t7.PANELS and set(events) <= set(t7.EVENTS)


# ---------- Real-data check (skips if data has not been pulled) ----------

DATA_DIR = Path(config("DATA_DIR"))
_FILES = ["clean_daily_returns.parquet", "macro_release_dates.parquet"]
needs_data = pytest.mark.skipif(
    not all((DATA_DIR / f).exists() for f in _FILES),
    reason="needs pulled data: run the daily returns and macro release dates tasks first",
)


@pytest.fixture(scope="module")
def tables():
    returns = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")
    releases = pd.read_parquet(DATA_DIR / "macro_release_dates.parquet")
    return {
        name: t7.build_table(returns, releases, start, end)
        for name, (start, end, _, _) in t7.PANELS.items()
    }


@needs_data
@pytest.mark.parametrize("name", list(t7.PANELS))
def test_coefficients_match_the_paper(tables, name):
    """Each coefficient within max(0.05, the paper's standard error) of the paper's."""
    paper = t7.PANELS[name][2]
    for event, theirs in paper.items():
        if event in t7.NOT_COMPARABLE.get(name, []):
            continue
        ours = tables[name].loc["Pre-news dummy", event]
        assert abs(ours - theirs["coef"]) <= t7.coefficient_tolerance(theirs), (event, ours)


@needs_data
@pytest.mark.parametrize("name", list(t7.PANELS))
def test_event_counts_match_the_paper(tables, name):
    paper, tol = t7.PANELS[name][2], pv.TOLERANCES["table7_events_relative"]
    for event, theirs in paper.items():
        if event in t7.NOT_COMPARABLE.get(name, []):
            continue
        ours = tables[name].loc["No. of events", event]
        assert abs(ours - theirs["n_events"]) <= tol * theirs["n_events"], (event, ours)


@needs_data
@pytest.mark.parametrize("name", list(t7.PANELS))
def test_no_release_has_a_significantly_positive_pre_news_return(tables, name):
    """The paper's claim: unlike FOMC announcements, no release is preceded by a drift."""
    assert (tables[name].loc["t-stat"] < 1.96).all(), tables[name].loc["t-stat"].to_dict()
