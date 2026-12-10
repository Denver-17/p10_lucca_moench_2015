"""Tests for table_policy_uncertainty.py, on made-up data only: standardization, recovering a known slope, Holm's correction, the dropped Post-2015 term, HC3 errors, the main table's layout, the no-VIX table, the influence check and that every output is written."""

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from calc_policy_uncertainty import POST_START
from table_policy_uncertainty import (
    CALIBRATION_FIGURE,
    DRIFT_FIGURE,
    INFLUENCE_PARQUET,
    MAIN_COLUMNS,
    MEASURES_TEX,
    NOVIX_COLUMNS,
    NOVIX_PARQUET,
    NOVIX_TEX,
    OTHER_COLUMNS_TEX,
    ROBUSTNESS_TEX,
    SAMPLES,
    SUMMARY_PARQUET,
    TABLE_PARQUET,
    TABLE_TEX,
    build_novix_table,
    build_table,
    calibration_fits,
    fit_column,
    fit_ols,
    holm,
    influence_check,
    main_table,
    standardize,
    summary_numbers,
    write_outputs,
)

# Made-up data only: these tests never touch real returns.
TRUE_SLOPE = 0.3
SLOPE_TOLERANCE = 0.03


def synthetic_sample(n=400, seed=0):
    """Builds a made-up per-meeting table in which the return depends on 20-day vol with a known slope."""
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({"meeting": pd.date_range("2003-09-16", periods=n, freq="20D")})
    for col in ["rv5", "rv10", "rv20", "rv_m2m", "gradient", "vix", "expected_move_bp",
                "rv20_contract", "cert_gradient", "cert_vol"]:
        df[col] = rng.normal(size=n)
    df["certainty"] = rng.uniform(size=n)
    df["predicted_miss_bp"] = rng.uniform(0, 12.5, size=n)
    df["abs_kuttner_bp"] = (df["predicted_miss_bp"] + rng.normal(scale=2, size=n)).abs()
    df["post"] = (df["meeting"] >= POST_START).astype(float)
    rv20 = (df["rv20"] - df["rv20"].mean()) / df["rv20"].std()
    df["ret"] = TRUE_SLOPE * rv20 + rng.normal(scale=0.1, size=n)
    df["unscheduled_move"] = False
    df["in_sample"] = True
    return df


def test_standardize_gives_mean_zero_sd_one():
    """Checks that standardizing gives mean 0 and standard deviation 1."""
    out = standardize(synthetic_sample(), ["vix"])
    assert out["vix"].mean() == pytest.approx(0, abs=1e-12)
    assert out["vix"].std() == pytest.approx(1)


def test_regression_recovers_a_known_slope():
    """Checks that the regression recovers the slope built into the made-up data, within 0.03."""
    fit = fit_column(synthetic_sample(), ["rv20", "gradient"])
    assert fit.params["rv20"] == pytest.approx(TRUE_SLOPE, abs=SLOPE_TOLERANCE)


def test_holm_rejects_all_or_none():
    """Checks Holm's step-down: all three claims rejected when every p-value clears its step, none when the first step fails."""
    assert all(r for _, r in holm({"a": 0.01, "b": 0.02, "c": 0.04}).values())
    # 0.02 is above 0.05 / 3, so the first step fails and nothing is rejected.
    assert not any(r for _, r in holm({"a": 0.02, "b": 0.02, "c": 0.04}).values())


def test_constant_post_term_is_dropped_in_a_subperiod():
    """Checks that the Post-2015 dummy is dropped inside a sub-period, where it doesn't vary."""
    sample = synthetic_sample()
    fit = fit_column(sample[sample["meeting"] < POST_START], ["rv20"])
    assert "post" not in fit.params


def test_all_outputs_are_written(tmp_path):
    """Checks that write_outputs writes all seven tables, the four parquets and both figures."""
    write_outputs(synthetic_sample(), output_dir=tmp_path, data_dir=tmp_path)
    expected = [TABLE_TEX, OTHER_COLUMNS_TEX, *ROBUSTNESS_TEX.values(), MEASURES_TEX, NOVIX_TEX,
                TABLE_PARQUET, NOVIX_PARQUET, SUMMARY_PARQUET, INFLUENCE_PARQUET] + [
        f"{stem}.{ext}" for stem in (CALIBRATION_FIGURE, DRIFT_FIGURE) for ext in ("png", "pdf")
    ]
    assert all((tmp_path / name).exists() for name in expected)


def test_every_robustness_sample_gets_its_own_table():
    """Checks that each robustness sample has exactly one table file, so renaming a sample can't drop its table."""
    assert list(ROBUSTNESS_TEX) == list(SAMPLES)


def test_main_table_has_no_rows_for_unused_measures():
    """Checks that the main table has no rows for measures none of its columns use."""
    table, _ = build_table(synthetic_sample())
    assert not {"Certainty vol", "Certainty gradient", "20-day vol, paper's contract"} & set(table.index)


def test_fit_uses_hc3_standard_errors():
    """Checks that fit_ols reports HC3 standard errors, the same as statsmodels' own."""
    sample = synthetic_sample()
    fit = fit_ols(sample, "ret", ["rv20"])
    direct = sm.OLS(sample["ret"], sm.add_constant(sample[["rv20"]])).fit(cov_type="HC3")
    assert fit.cov_type == "HC3"
    assert fit.bse["rv20"] == pytest.approx(direct.bse["rv20"])


def test_summary_numbers_match_the_fits():
    """Checks that the summary's counts add up, its slopes are the calibration fits', and each claim's interval is its estimate plus or minus 1.96 standard errors."""
    sample = synthetic_sample()
    table, fits = build_table(sample)
    calibration = calibration_fits(sample)
    summary = summary_numbers(sample, fits, calibration)["value"]
    assert summary["meetings_early"] + summary["meetings_late"] == summary["meetings"] == len(sample)
    assert summary["calib_predicted_miss_bp_slope"] == pytest.approx(calibration["predicted_miss_bp"].params["predicted_miss_bp"])
    coef, se = table.loc["20-day vol", "(3)"], table.loc["20-day vol s.e.", "(3)"]
    assert summary["ci_rv20_lo"] == pytest.approx(coef - 1.959964 * se)
    assert summary["ci_rv20_hi"] == pytest.approx(coef + 1.959964 * se)
    assert summary["vix_main_low"] == pytest.approx(min(fits[c].params["vix"] for c in MAIN_COLUMNS))


def test_main_table_shows_the_claim_columns_with_holm_and_intervals():
    """Checks that the report's main table has only the baseline and claim columns, with each claim's Holm-adjusted p-value and 95% interval, and no rows for measures it doesn't use."""
    table, fits = build_table(synthetic_sample())
    printed = main_table(table, fits)
    assert list(printed.columns) == MAIN_COLUMNS
    assert {"Holm p: 20-day vol", "Holm p: Certainty", "95% CI: Gradient"} <= set(printed.index)
    assert printed.loc["95% CI: 20-day vol", "(3)"].startswith("[")
    assert "5-day vol" not in printed.index


def test_novix_table_leaves_out_the_vix():
    """Checks that the no-VIX table has a VIX coefficient only in the VIX-alone column, and the other controls only in the no-VIX columns."""
    novix = build_novix_table(synthetic_sample())
    assert list(novix.columns) == list(NOVIX_COLUMNS)
    assert novix.loc["VIX"].dropna().index.tolist() == ["VIX alone"]
    assert novix.loc["Expected move"].dropna().index.tolist() == ["(3) no VIX", "(5) no VIX"]


def test_influence_check_finds_a_planted_outlier():
    """Checks that one extreme meeting is found, has a large Cook's distance, and carries the raw correlation."""
    sample = synthetic_sample()
    sample["ret"] = np.random.default_rng(1).normal(size=len(sample))
    # One meeting far out on both axes; without it there is no link at all.
    sample.loc[50, ["rv20", "ret"]] = [12.0, 25.0]
    result = influence_check(sample).iloc[0]
    assert result["meeting"] == sample.loc[50, "meeting"]
    assert result["cooks_distance"] > 1
    assert result["corr_all"] > result["corr_without"]
