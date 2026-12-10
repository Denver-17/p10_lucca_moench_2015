"""Tests for calc_policy_uncertainty.py. The offline tests check each measure, the timing rule, the return window, the Kuttner surprise and the sample rules on made-up inputs; the real-data tests check the meeting counts and sample rules, and skip unless the per-meeting table is in DATA_DIR."""

from datetime import time

import numpy as np
import pandas as pd
import pytest

from calc_policy_uncertainty import (
    DATA_DIR,
    MEETINGS_OUT,
    POST_START,
    alternative_measures,
    contract_changes,
    crosses_switch,
    gradient,
    in_zlb,
    kuttner_surprise,
    level_change,
    path_measures,
    predicted_miss_bp,
    prices_at,
    realized_vol,
    window_cutoff,
)

# Fixed before running (2026-12-09): the meeting counts the real-data tests expect.
# 2003-08 leaves out Oct 29 and Dec 16, 2008 (DROPPED_MEETINGS).
EXPECTED_2003_2008 = 41
EXPECTED_2015_2024 = 57
# 2025-26: 15 meetings, all with SPY returns once TAQ and Compustat cover them.
EXPECTED_2025_2026 = 15
RV20_CHANGES = 20
MEASURES = ["ret", "rv5", "rv10", "rv20", "rv_m2m", "gradient", "certainty", "vix", "expected_move_bp"]


def test_realized_vol_is_root_mean_square():
    """Checks that realized vol is the root mean square of the changes, not their standard deviation."""
    assert realized_vol(pd.Series([1.0, -1.0, 1.0, -1.0])) == pytest.approx(1.0)
    assert realized_vol(pd.Series([2.0, 0.0, 0.0, 0.0])) == pytest.approx(1.0)


def test_gradient_sign_rising_and_falling():
    """Checks that the gradient is positive when the last 5 changes are larger than the 15 before them, and negative when smaller."""
    # 15 changes of 1 bp, then 5 of 3 bp: 3 - 1 = +2. Reversed: -2.
    quiet, loud = [1.0, -1.0] * 7 + [1.0], [3.0, -3.0, 3.0, -3.0, 3.0]
    assert gradient(pd.Series(quiet + loud)) == pytest.approx(2.0)
    assert gradient(pd.Series([3 * x for x in quiet] + [x / 3 for x in loud])) == pytest.approx(-2.0)


def test_measures_use_nothing_after_two_days_before():
    """Checks that no measure uses anything after t-2: shocking the last two days before the meeting changes nothing."""
    days = pd.bdate_range("2024-01-01", "2024-02-29")
    meeting, previous = pd.Timestamp("2024-02-28"), pd.Timestamp("2024-01-31")
    path = pd.Series(np.cumsum(np.random.default_rng(0).normal(size=len(days))), index=days)
    base = path_measures(path, days, meeting, previous)
    shocked = path.copy()
    shocked[days[days < meeting][-1]] += 50
    shocked[meeting] += 50
    assert path_measures(shocked, days, meeting, previous) == base
    assert base["date_t2"] == pd.Timestamp("2024-02-26")


def test_window_ends_fifteen_minutes_before_the_statement():
    """Checks that the window ends 15 minutes before the statement: 2pm for 2:15 statements, 1:45pm for 2:00 ones."""
    assert window_cutoff("2007-09-18 14:15") == time(14, 0)
    assert window_cutoff("2016-12-14 14:00") == time(13, 45)


def test_cutoff_uses_the_bar_that_starts_at_1_44():
    """Checks that a 1:45pm cutoff uses the bar that starts at 1:44pm."""
    day = pd.Timestamp("2016-12-14")
    minutes = pd.to_datetime([f"2016-12-14 13:{m}" for m in (43, 44, 45, 46)])
    bars = pd.DataFrame({"minute": minutes, "price": [1.0, 2.0, 3.0, 4.0], "volume": 1.0})
    prices = prices_at(bars, window_cutoff("2016-12-14 14:00"), pd.DatetimeIndex([day]))
    assert prices[day] == 2.0


@pytest.mark.parametrize("p_hi", [0.0, 5.0, 25.0, 50.0, 80.0, 100.0])
def test_predicted_miss_matches_certainty(p_hi):
    """Checks the identity 50 m (1 - m) = 12.5 (1 - c^2) between the predicted miss and certainty."""
    certainty = 2 * (max(p_hi, 100 - p_hi) / 100 - 0.5)
    assert predicted_miss_bp(p_hi) == pytest.approx(12.5 * (1 - certainty**2))


def test_fifty_fifty_meeting_misses_by_12_5_bp():
    """Checks that a 50/50 meeting has a predicted miss of 12.5 bp."""
    assert predicted_miss_bp(50.0) == pytest.approx(12.5)


def test_kuttner_scales_the_meeting_month():
    """Checks that a surprise in the first two-thirds of the month is scaled by D / (D - d)."""
    # Sep 18 is day 18 of 30, in the first two-thirds: -0.15 x 30 / 12 = -37.5 bp.
    days = pd.DatetimeIndex(["2007-09-17", "2007-09-18"])
    panel = pd.DataFrame({"date": days, "contract_month": pd.Timestamp("2007-09-01"), "rate_settlement": [5.20, 5.05]})
    assert kuttner_surprise(panel, days, pd.Timestamp("2007-09-18")) == pytest.approx(-37.5)


def test_kuttner_late_in_the_month_uses_next_month_unscaled():
    """Checks that late in the month the surprise uses next month's contract, unscaled."""
    days = pd.DatetimeIndex(["2007-10-30", "2007-10-31"])
    panel = pd.DataFrame({"date": days, "contract_month": pd.Timestamp("2007-11-01"), "rate_settlement": [4.60, 4.55]})
    assert kuttner_surprise(panel, days, pd.Timestamp("2007-10-31")) == pytest.approx(-5.0)


def test_certainty_gradient_is_the_change_over_15_days():
    """Checks that the certainty gradient is the change in certainty over 15 trading days."""
    days = pd.bdate_range("2024-01-01", periods=30)
    path = pd.Series(np.linspace(0.5, 0.8, 30), index=days)
    assert level_change(path, days, days[-1], 15) == pytest.approx(path.iloc[-1] - path.iloc[-16])


def test_contract_changes_never_jump_at_a_roll():
    """Checks that the paper's-contract changes never count a roll from one contract to the next as a change."""
    # From Jan 21, 2025 (past two-thirds of January) the paper's rule uses February.
    # January sits 20 bp above February, so a naive roll would show a -20 bp change.
    days = pd.bdate_range("2025-01-14", "2025-01-24")
    rates = {(d, pd.Timestamp("2025-01-01")): 4.30 for d in days}
    rates.update({(d, pd.Timestamp("2025-02-01")): 4.10 for d in days})
    changes = contract_changes(rates, days, days[-1], n=len(days) - 1)
    assert len(changes) == len(days) - 1
    assert (changes == 0).all()


def test_alternative_measures_use_nothing_after_two_days_before():
    """Checks that the robustness measures use nothing after t-2 either."""
    days = pd.bdate_range("2024-01-01", "2024-02-29")
    meeting = pd.Timestamp("2024-02-28")
    rng = np.random.default_rng(1)
    cert = pd.Series(rng.uniform(size=len(days)), index=days)
    months = pd.date_range("2024-01-01", "2024-04-01", freq="MS")
    rates = {(d, m): 5.0 + rng.normal() for d in days for m in months}
    t2 = days[days < meeting][-2]
    base = alternative_measures(cert, rates, days, t2)
    shocked_cert = cert.copy()
    shocked_rates = dict(rates)
    for d in days[days >= days[days < meeting][-1]]:
        shocked_cert[d] += 1
        for m in months:
            shocked_rates[(d, m)] += 1
    assert alternative_measures(shocked_cert, shocked_rates, days, t2) == base


def test_window_across_a_contract_switch_is_flagged():
    """Checks that a window is flagged when the E-mini contract changes between the day before and the meeting day."""
    days = pd.to_datetime(["2024-12-17", "2024-12-18"])
    assert crosses_switch(pd.Series([101, 102], index=days), days[1])
    assert not crosses_switch(pd.Series([102, 102], index=days), days[1])


def test_zlb_bounds():
    """Checks that the zero-lower-bound periods include the meetings strictly inside them and leave out the liftoffs."""
    meetings = pd.Series(pd.to_datetime(
        ["2008-12-16", "2009-01-28", "2015-10-28", "2015-12-16", "2020-04-29", "2022-03-16"]
    ))
    assert in_zlb(meetings).tolist() == [False, True, True, False, True, False]


@pytest.fixture(scope="module")
def built():
    """Loads the saved per-meeting table, or skips the real-data tests if it isn't in DATA_DIR."""
    path = DATA_DIR / MEETINGS_OUT
    if not path.exists():
        pytest.skip("Per-meeting table not found in DATA_DIR; run calc_policy_uncertainty.py first.")
    return pd.read_parquet(path)


def test_real_data_counts(built):
    """Checks the sample's meeting counts by period: 41 in 2003-08, 57 in 2015-24 and 15 in 2025-26 (once the TAQ and Compustat data cover them)."""
    sample = built[built["in_sample"]]
    assert (sample["meeting"] < POST_START).sum() == EXPECTED_2003_2008
    assert sample["meeting"].between(POST_START, "2024-12-31").sum() == EXPECTED_2015_2024
    # The 2025-26 meetings are there only once the TAQ and Compustat pulls cover them.
    assert (sample["meeting"] >= "2025-01-01").sum() in (0, EXPECTED_2025_2026)


def test_real_data_sample_rules(built):
    """Checks the sample rules on the real table: no ZLB or dropped meetings, 20 changes in every 20-day vol, no missing measure, and no E-mini return from a roll window."""
    sample = built[built["in_sample"]]
    assert not sample["zlb"].any()
    assert not set(pd.to_datetime(["2008-10-29", "2008-12-16"])) & set(sample["meeting"])
    assert (sample["n_rv20"] == RV20_CHANGES).all()
    assert sample[MEASURES].notna().all().all()
    assert not (sample["es_roll"] & (sample["ret_source"] == "es")).any()
