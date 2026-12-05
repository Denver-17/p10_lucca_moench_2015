"""Tests for table_6_international: synthetic data always runs, the real-data check skips."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
import table_6_international as t6
from settings import config

# ---------- Synthetic-data tests (always run) ----------


def _synthetic(effect=0.4, seed=0):
    days = pd.bdate_range("1980-01-01", "2011-03-31")
    rng = np.random.default_rng(seed)
    fomc = pd.DatetimeIndex(days[::31])
    clean = pd.DataFrame({"date": days})
    is_fomc = clean["date"].isin(fomc).to_numpy()
    for column in t6.INDEX_COLUMNS.values():
        clean[column] = rng.normal(0.0, 1.0, len(days)) + effect * is_fomc
    return clean, fomc


def test_recovers_the_pre_fomc_effect_and_counts():
    clean, fomc = _synthetic(effect=0.4)
    column = t6.estimate_index(clean, fomc, "dax", "1994-09-01")
    in_sample = fomc[(fomc >= "1994-09-01")]
    assert column["pre-FOMC dummy"] == pytest.approx(0.4, abs=0.3)
    assert column["N. of FOMC"] == len(in_sample)
    assert column["Obs."] == len(clean[clean["date"] >= "1994-09-01"])


def test_dummy_is_on_the_announcement_date():
    clean, fomc = _synthetic(effect=0.0)
    clean.loc[clean["date"].isin(fomc), "cac"] += 6.0
    assert t6.estimate_index(clean, fomc, "cac", "1994-09-01")["pre-FOMC dummy"] > 5.0
    shifted = clean.assign(cac=clean["cac"].shift(1)).dropna()
    assert abs(t6.estimate_index(shifted, fomc, "cac", "1994-09-01")["pre-FOMC dummy"]) < 1.0


def test_announcement_dates_without_a_return_are_dropped():
    """A foreign holiday on an announcement date removes that meeting from the count."""
    clean, fomc = _synthetic()
    holiday = fomc[fomc >= "1994-09-01"][0]
    clean.loc[clean["date"] == holiday, "smi"] = np.nan
    column = t6.estimate_index(clean, fomc, "smi", "1994-09-01")
    assert column["N. of FOMC"] == len(fomc[fomc >= "1994-09-01"]) - 1


def test_dummy_plus_constant_is_the_announcement_mean():
    clean, fomc = _synthetic(effect=0.3)
    column = t6.estimate_index(clean, fomc, "ftse", "1994-09-01")
    mean = clean.loc[clean["date"].isin(fomc) & (clean["date"] >= "1994-09-01"), "ftse"].mean()
    assert column["pre-FOMC dummy"] + column["Const."] == pytest.approx(mean)


def test_sharpe_ratio_uses_eight_meetings_a_year():
    clean, fomc = _synthetic(effect=0.3)
    column = t6.estimate_index(clean, fomc, "tsx", "1994-09-01")
    returns = clean.loc[clean["date"].isin(fomc) & (clean["date"] >= "1994-09-01"), "tsx"]
    assert column["FOMC Sharpe ratio"] == pytest.approx(np.sqrt(8) * returns.mean() / returns.std())


def test_post1980_panel_starts_each_index_where_the_paper_does():
    clean, fomc = _synthetic()
    table = t6.build_table(clean, fomc, "post1980")
    assert list(table.columns) == list(pv.TABLE_6_POST1980)
    cac_days = len(clean[clean["date"].between(pv.TABLE_6_POST1980_START["CAC40"], t6.END)])
    assert table.loc["Obs.", "CAC40"] == cac_days
    assert table.loc["Obs.", "DAX"] > table.loc["Obs.", "CAC40"]  # the DAX starts earlier


def test_comparison_has_one_row_per_index_with_paper_values():
    clean, fomc = _synthetic()
    table = t6.build_table(clean, fomc, "post1994")
    comparison = t6.compare_with_paper(table, pv.TABLE_6_POST1994)
    assert list(comparison["Index"]) == list(pv.TABLE_6_POST1994)
    assert comparison.loc[comparison["Index"] == "DAX", "Obs (paper)"].item() == 4096


# ---------- Real-data check (skips if data has not been pulled) ----------

DATA_DIR = Path(config("DATA_DIR"))
needs_data = pytest.mark.skipif(
    not all((DATA_DIR / f).exists() for f in ["clean_other_series.parquet", "fomc_scheduled_meetings.csv"]),
    reason="needs pulled data: run `doit clean_other_series` and the FOMC calendar pull first",
)


@needs_data
@pytest.mark.parametrize("panel,paper", [("post1994", pv.TABLE_6_POST1994), ("post1980", pv.TABLE_6_POST1980)])
def test_estimates_match_the_paper(panel, paper):
    """Tolerances are the ones already fixed for Table 2 (paper_values.TOLERANCES)."""
    from fomc_dates import load_announcement_dates

    clean = pd.read_parquet(DATA_DIR / "clean_other_series.parquet")
    start = t6.POST1994_START if panel == "post1994" else "1980-01-01"
    table = t6.build_table(clean, load_announcement_dates(start=start, end=t6.END), panel)
    tol = pv.TOLERANCES
    for name, theirs in paper.items():
        ours = table[name]
        assert abs(ours["pre-FOMC dummy"] - theirs["coef"]) <= tol["table2_coef"], (name, "coef")
        assert abs(ours["FOMC Sharpe ratio"] - theirs["sharpe"]) <= tol["table2_sharpe"], (name, "sharpe")
        assert abs(ours["Obs."] - theirs["obs"]) / theirs["obs"] <= tol["table1_n_relative"], (name, "obs")
        assert abs(ours["N. of FOMC"] - theirs["n_fomc"]) <= tol["table2_obs"], (name, "n_fomc")
