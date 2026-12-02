"""Tests for validate_other_series.

The first group runs offline on synthetic data and always runs (including CI).
The second group checks the real pulled data and skips if it has not been pulled.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import clean_other_series as cos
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


def test_coverage_counts_the_bond_holiday():
    _, _, clean = _synthetic()
    coverage = val.coverage_by_year(clean)
    assert coverage.loc[2019, "tsy_10y"] == 1 and coverage.loc[2019, "vix"] == 1


# ---------- Real-data checks (skip if data has not been pulled) ----------

DATA_DIR = Path(config("DATA_DIR"))
_FILES = ["clean_other_series", "other_series_fred", "other_series_fred_monthly"]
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
        limit = val.MAX_MISSING_PER_YEAR["vix" if col == "vix" else "yield"]
        assert coverage[col].max() <= limit, (col, coverage[col].idxmax())


@needs_data
def test_vix_levels_are_in_plausible_range(real):
    clean, _, _ = real
    vix = clean["vix"].dropna()
    assert vix.between(*val.VIX_RANGE).all()