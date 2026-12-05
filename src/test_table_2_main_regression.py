"""Tests for table_2_main_regression.

The first group runs offline on synthetic data and always runs (including CI). The
last test compares the real close-to-close column with the paper and skips if the data
has not been pulled.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
import table_2_main_regression as t2
from fomc_dates import EXCLUDED_DATES
from settings import config

# ---------- Synthetic-data tests (always run) ----------


def _synthetic(effect=0.5, seed=0):
    """Daily returns over the paper's sample with an extra `effect` on announcement days."""
    days = pd.bdate_range("1994-09-01", "2011-03-31")
    days = days[~days.isin(EXCLUDED_DATES)]
    rng = np.random.default_rng(seed)
    fomc = pd.DatetimeIndex(days[::31])  # about eight a year
    returns = pd.DataFrame({"date": days})
    is_fomc = returns["date"].isin(fomc).to_numpy()
    for column in ["rx_close", "rx_2pm2pm", "r_2pm_close", "rx_close_2pm", "rx_close2_2pm"]:
        returns[column] = rng.normal(0.0, 1.0, len(days)) + effect * is_fomc
    return returns, fomc


def _column(returns, fomc, name):
    return t2.estimate_column(returns, fomc, *t2.COLUMNS[name])


def _in_sample(returns, name):
    """The rows of `returns` that the named column uses (its sample window)."""
    return returns[returns["date"].between(*t2.COLUMNS[name][3])]


def test_all_days_column_recovers_the_announcement_effect():
    returns, fomc = _synthetic(effect=0.5)
    column = _column(returns, fomc, "close-to-close")
    assert column["coef"] == pytest.approx(0.5, abs=0.3)
    assert abs(column["Const."]) < 0.1
    assert column["Obs."] == len(returns) and column["N. of FOMC"] == len(fomc)


def test_dummy_is_dated_on_the_announcement_day_not_shifted():
    returns, fomc = _synthetic(effect=0.0)
    returns.loc[returns["date"].isin(fomc), "rx_close"] += 5.0  # a huge effect on the day itself
    on_the_day = _column(returns, fomc, "close-to-close")["coef"]
    shifted = returns.assign(rx_close=returns["rx_close"].shift(1))  # effect now on the day after
    assert on_the_day > 4.0
    assert abs(_column(shifted.dropna(), fomc, "close-to-close")["coef"]) < 1.0


def test_announcement_only_column_reports_the_mean_and_robust_se_of_the_mean():
    returns, fomc = _synthetic(effect=0.5)
    column = _column(returns, fomc, "close-to-2pm")
    used = _in_sample(returns, "close-to-2pm")
    values = used.loc[used["date"].isin(fomc), "rx_close_2pm"]
    assert column["coef"] == pytest.approx(values.mean())
    assert column["se"] == pytest.approx(values.std() / np.sqrt(len(values)), rel=0.05)
    assert column["Obs."] == column["N. of FOMC"] == len(values)
    assert "Const." not in column  # these columns have no constant


def test_dummy_plus_constant_equals_the_announcement_mean():
    """The all-days regression identity: dummy + constant = mean on announcement days."""
    returns, fomc = _synthetic(effect=0.4)
    column = _column(returns, fomc, "2pm-to-2pm (2)")
    used = _in_sample(returns, "2pm-to-2pm (2)")
    mean = used.loc[used["date"].isin(fomc), "rx_2pm2pm"].mean()
    assert column["coef"] + column["Const."] == pytest.approx(mean)


def test_annualization_follows_the_paper():
    returns, fomc = _synthetic(effect=0.4)
    column = _column(returns, fomc, "close-to-close")
    announcement = returns.loc[returns["date"].isin(fomc), "rx_close"]
    other = returns.loc[~returns["date"].isin(fomc), "rx_close"]
    assert column["Annual ex-return FOMC"] == pytest.approx(8 * announcement.mean())
    assert column["Annual ex-return non-FOMC"] == pytest.approx(252 * other.mean())
    assert column["Sharpe ratio"] == pytest.approx(
        np.sqrt(8) * announcement.mean() / announcement.std()
    )


def test_excluded_dates_are_dropped_from_intraday_columns_only(monkeypatch):
    returns, fomc = _synthetic()
    day = pd.Timestamp("2005-06-15")
    monkeypatch.setattr(t2, "EXCLUDED_DATES", pd.DatetimeIndex([day]))
    intraday = _column(returns, fomc, "2pm-to-2pm (2)")
    assert intraday["Obs."] == len(_in_sample(returns, "2pm-to-2pm (2)")) - 1  # the day is dropped
    daily = _column(returns, fomc, "close-to-close")
    assert daily["Obs."] == len(_in_sample(returns, "close-to-close"))  # daily column keeps it


def test_daily_column_keeps_the_two_days_dropped_from_intraday_samples():
    """1996-03-26 and 1998-07-01 are in the paper's 4175 close-to-close days and 132 meetings."""
    returns, _ = _synthetic()
    fomc = pd.DatetimeIndex([pd.Timestamp("1996-03-26"), pd.Timestamp("1998-07-01")])
    returns = returns.copy()
    extra = pd.DataFrame({"date": fomc})
    extra["rx_close"] = [0.1, 0.3]
    returns = pd.concat([returns, extra]).sort_values("date").drop_duplicates("date")
    column = t2.estimate_column(returns, fomc, *t2.COLUMNS["close-to-close"])
    assert column["N. of FOMC"] == 2


def test_sample_windows_match_the_data_available():
    assert t2.COLUMNS["close-to-close"][3] == t2.PAPER_SAMPLE  # daily data, full sample
    for name in ["2pm-to-2pm (1)", "2pm-to-2pm (2)", "2pm-to-close", "close-to-2pm", "close(t-2)-to-2pm"]:
        assert t2.COLUMNS[name][3] == t2.INTRADAY_SAMPLE  # intraday data start in 2003


def test_comparison_flags_only_the_full_sample_column():
    returns, fomc = _synthetic()
    table = pd.DataFrame(
        {name: t2.estimate_column(returns, fomc, *spec) for name, spec in t2.COLUMNS.items()}
    ).astype(float)
    comparison = t2.compare_with_paper(table, pv.TABLE_2)
    assert list(comparison["Column"]) == list(pv.TABLE_2)
    assert comparison.loc[comparison["Same sample as paper"], "Column"].tolist() == ["close-to-close"]


# ---------- Real-data check (skips if data has not been pulled) ----------

DATA_DIR = Path(config("DATA_DIR"))
_FILES = ["clean_daily_returns.parquet", "intraday_window_returns.parquet", "fomc_scheduled_meetings.csv"]
needs_data = pytest.mark.skipif(
    not all((DATA_DIR / f).exists() for f in _FILES),
    reason="needs pulled data: run the daily returns, intraday and FOMC calendar tasks first",
)


@needs_data
def test_close_to_close_column_matches_the_paper():
    """The only column on the paper's full sample: tolerances fixed in paper_values.TOLERANCES."""
    ours = t2.build_table()["close-to-close"]
    paper, tol = pv.TABLE_2["close-to-close"], pv.TOLERANCES
    assert abs(ours["coef"] - paper["coef"]) <= tol["table2_coef"]
    assert abs(ours["Sharpe ratio"] - paper["sharpe"]) <= tol["table2_sharpe"]
    assert abs(ours["Obs."] - paper["obs"]) <= tol["table2_obs"]
    assert abs(ours["N. of FOMC"] - paper["n_fomc"]) <= tol["table2_obs"]
