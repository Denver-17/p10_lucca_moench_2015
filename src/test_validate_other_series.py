"""Tests for validate_other_series.

The first group runs offline on synthetic data and always runs (including CI).
The second group checks the real pulled data and skips if it has not been pulled.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import clean_other_series as cos
import paper_values as pv
import pull_other_series as pos
import validate_other_series as val
from settings import config

# ---------- Synthetic-data tests (always run) ----------


def _synthetic():
    """Random-walk yields on NYSE days (with bond-market holidays), plus a VIX."""
    days = cos.nyse_trading_days("2018-01-01", "2019-12-31")
    rng = np.random.default_rng(0)
    raw = pd.DataFrame(index=days)
    for code in cos.YIELD_COLUMNS:
        raw[code] = 2 + rng.normal(0, 0.03, len(days)).cumsum()
    raw["VIXCLS"] = 15 + rng.normal(0, 0.5, len(days)).cumsum().clip(-5, 5)
    raw.loc[pd.Timestamp("2019-10-14"), :] = np.nan  # Columbus Day
    raw.index.name = "date"
    monthly = pd.DataFrame(
        {m: raw[d].dropna().resample("MS").mean() for m, d in pos.FRED_MONTHLY_CHECK.items()}
    )
    return raw, monthly, cos.clean_fred_other_series(raw, days)


def test_reconciliation_gap_is_zero_when_monthly_is_the_true_average():
    raw, monthly, _ = _synthetic()
    assert val.monthly_reconciliation(raw, monthly).max().max() < 1e-12


def test_reconciliation_detects_a_wrong_month():
    raw, monthly, _ = _synthetic()
    monthly.iloc[3, 0] += 0.5
    assert val.monthly_reconciliation(raw, monthly).max().max() > 0.4


def test_cumulated_changes_reproduce_levels():
    raw, _, clean = _synthetic()
    assert max(val.cumulated_change_error(clean, raw).values()) < 1e-9


def test_paper_all_days_pools_pre_and_other():
    """With equal means and sds the pooled values equal the common values."""
    row = {
        "pre": {"mean": 0.1, "sd": 1.0, "n": 100},
        "other": {"mean": 0.1, "sd": 1.0, "n": 900},
    }
    mean, sd, n = val.paper_all_days(row)
    assert abs(mean - 0.1) < 1e-12 and abs(sd - 1.0) < 1e-3 and n == 1000


def test_paper_all_days_on_a_real_row_is_close_to_the_other_column():
    mean, sd, n = val.paper_all_days(pv.TABLE_1_POST1994["DAX"])
    assert n == 131 + 3965
    assert abs(sd - 1.571) < 0.02  # 'other' sd is 1.571 for the DAX


def test_index_vs_paper_returns_one_row_per_index():
    days = cos.nyse_trading_days("1994-09-01", "2011-03-31")
    rng = np.random.default_rng(1)
    clean = pd.DataFrame({"date": days})
    for column in cos.INDEX_COLUMNS:
        clean[column] = rng.normal(0.0, 1.3, len(days))
    table = val.index_vs_paper(clean)
    assert list(table["Index"]) == list(val.INDEX_TO_PAPER.values())
    assert (table["N (ours)"] == len(days)).all()


def test_missing_limit_depends_on_column_type():
    assert val.missing_limit("vix") == 3
    assert val.missing_limit("dax") == 25
    assert val.missing_limit("tsy_10y") == 5


def test_coverage_counts_the_bond_holiday():
    _, _, clean = _synthetic()
    coverage = val.coverage_by_year(clean)
    assert coverage.loc[2019, "tsy_10y"] == 1 and coverage.loc[2019, "vix"] == 1


def _ed4_frame(seed=0, noise=0.02):
    """Synthetic daily table over the paper's sample: a 2-year yield change and an ED4
    change that tracks it, so the checks have something real to detect."""
    days = cos.nyse_trading_days("1994-09-01", "2011-03-31")
    rng = np.random.default_rng(seed)
    two_year = rng.normal(0, 0.06, len(days))
    ed4 = 1.2 * two_year + rng.normal(0, noise, len(days))
    return pd.DataFrame({"date": days, "tsy_2y": two_year, "ed4": ed4})


def _ed_settles():
    """One quarterly contract per March/June/September/December, 1994 to 2011."""
    expiries = [
        pd.Timestamp(year=y, month=m, day=15) for y in range(1994, 2012) for m in (3, 6, 9, 12)
    ] + [pd.Timestamp("1995-02-15")]  # a serial month, which must be ignored
    return pd.DataFrame({"expiry": expiries, "date": expiries, "settle": 95.0})


def test_ed4_correlation_is_high_when_dates_line_up_and_collapses_when_shifted():
    clean = _ed4_frame()
    corr, n = val.ed4_correlation_with_2y(clean)
    assert corr > 0.9 and n > 4000
    shifted = clean.assign(ed4=clean["ed4"].shift(1))
    assert abs(val.ed4_correlation_with_2y(shifted)[0]) < 0.2  # a one-day date shift
    flipped = clean.assign(ed4=-clean["ed4"])
    assert val.ed4_correlation_with_2y(flipped)[0] < -0.9  # a sign error
    assert val.ED4_MIN_CORR_WITH_2Y > abs(val.ed4_correlation_with_2y(shifted)[0])


def test_roll_days_are_the_first_trading_days_after_quarterly_expiries_only():
    days = cos.nyse_trading_days("1994-09-01", "2011-03-31")
    roll = val.ed4_roll_days(_ed_settles(), days)
    assert pd.Timestamp("1994-09-16") in roll  # 15 Sep 1994 is a Thursday, next day is the 16th
    assert pd.Timestamp("1995-02-16") not in roll  # serial month ignored
    assert (roll > pd.Timestamp("1994-09-15")).all() and roll.is_monotonic_increasing


def test_roll_day_ratio_is_near_one_for_clean_data_and_large_when_rolls_jump():
    clean, settles = _ed4_frame(), _ed_settles()
    clean_ratio, n_roll = val.ed4_roll_day_ratio(clean, settles)
    assert n_roll > 60 and clean_ratio < val.ED4_MAX_ROLL_RATIO
    roll = val.ed4_roll_days(settles, clean["date"])
    jumpy = clean.copy()
    jumpy.loc[jumpy["date"].isin(roll), "ed4"] += 0.3  # a fake jump on every roll day
    assert val.ed4_roll_day_ratio(jumpy, settles)[0] > val.ED4_MAX_ROLL_RATIO


def test_ed4_check_table_lists_each_check_and_marks_untested_rows():
    table = val.ed4_check_table(_ed4_frame(), _ed_settles())
    assert table["Result"].tolist()[:4] == ["pass", "pass", "pass", "pass"]
    assert table["Result"].tolist()[4:] == ["shown only"] * 3
    assert len(table) == 7


def test_ed4_check_table_flags_a_failure():
    broken = _ed4_frame()
    broken["ed4"] = broken["ed4"].shift(1)  # misaligned by a day
    table = val.ed4_check_table(broken, _ed_settles())
    assert "FAIL" in table["Result"].tolist()


# ---------- Real-data checks (skip if data has not been pulled) ----------

DATA_DIR = Path(config("DATA_DIR"))
_FILES = ["clean_other_series", "other_series_fred", "other_series_fred_monthly"]
needs_futures = pytest.mark.skipif(
    not (DATA_DIR / "other_series_futures_ed.parquet").exists(),
    reason="needs pulled futures data: run `doit pull:futures` first",
)
needs_data = pytest.mark.skipif(
    not all((DATA_DIR / f"{f}.parquet").exists() for f in _FILES),
    reason="needs pulled data: run `doit clean_other_series` first",
)


@pytest.fixture(scope="module")
def real():
    clean = pd.read_parquet(DATA_DIR / "clean_other_series.parquet")
    return clean, pos.load_fred_other_series(), pos.load_fred_monthly_check()


@needs_data
def test_monthly_yields_reconcile_with_published_series(real):
    _, raw, monthly = real
    gaps = val.monthly_reconciliation(raw, monthly)
    for code in gaps:
        share = (gaps[code].dropna() <= val.RECON_TOLERANCE_PP).mean()
        assert share >= val.RECON_MIN_SHARE, (code, share)


@needs_data
def test_cleaned_changes_cumulate_to_raw_levels(real):
    clean, raw, _ = real
    errors = val.cumulated_change_error(clean, raw)
    assert max(errors.values()) < val.IDENTITY_TOLERANCE, errors


@needs_data
def test_missing_days_per_year_are_few(real):
    clean, _, _ = real
    coverage = val.coverage_by_year(clean)
    for col in coverage:
        limit = val.missing_limit(col)
        assert coverage[col].max() <= limit, (col, coverage[col].idxmax())


@needs_data
def test_vix_levels_are_in_plausible_range(real):
    clean, _, _ = real
    vix = clean["vix"].dropna()
    assert vix.between(*val.VIX_RANGE).all()


@needs_data
def test_index_statistics_match_the_paper(real):
    """Over Sep 1994 to Mar 2011, our all-days mean, sd and count match Table 1."""
    clean, _, _ = real
    table = val.index_vs_paper(clean)
    tol = pv.TOLERANCES
    for _, row in table.iterrows():
        assert abs(row["Mean (ours)"] - row["Mean (paper)"]) <= tol["table1_mean"], row["Index"]
        assert abs(row["SD (ours)"] - row["SD (paper)"]) <= tol["table1_sd"], row["Index"]
        relative = abs(row["N (ours)"] - row["N (paper)"]) / row["N (paper)"]
        assert relative <= tol["table1_n_relative"], row["Index"]


@needs_data
def test_no_extreme_daily_index_returns(real):
    clean, _, _ = real
    returns = clean[cos.INDEX_COLUMNS].abs().max()
    assert (returns <= val.MAX_ABS_INDEX_RETURN).all(), returns.to_dict()


@needs_data
def test_ed4_mean_and_sd_match_the_paper(real):
    """Over Sep 1994 to Mar 2011, our ED4 mean and sd match Table 1 within the proposed tolerances."""
    clean, _, _ = real
    stats = val.ed4_vs_paper(clean)
    assert abs(stats["mean"][0] - stats["mean"][1]) <= pv.TOLERANCES["table1_mean"], stats["mean"]
    assert abs(stats["sd"][0] - stats["sd"][1]) <= pv.TOLERANCES["table1_sd"], stats["sd"]


@needs_data
def test_ed4_moves_with_the_two_year_yield(real):
    clean, _, _ = real
    corr, _ = val.ed4_correlation_with_2y(clean)
    assert corr >= val.ED4_MIN_CORR_WITH_2Y, corr


@needs_data
@needs_futures
def test_ed4_does_not_jump_on_roll_days(real):
    import pull_futures as pf

    clean, _, _ = real
    ratio, _ = val.ed4_roll_day_ratio(clean, pf.load_settlements("ed"))
    assert ratio <= val.ED4_MAX_ROLL_RATIO, ratio
