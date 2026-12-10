"""
Runs the extension's regressions on the per-meeting table from calc_policy_uncertainty.py
and writes the LaTeX tables and both figures: the main table (columns (0)-(6)), the
robustness panels, the alternative measures, the calibration fits and the drift by thirds.
Every regressor except the Post-2015 dummy is standardized, so a coefficient is the change
in the pre-FOMC return (percentage points) per standard deviation. Standard errors are HC3.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

from calc_policy_uncertainty import MEETINGS_OUT, POST_START  # noqa: E402
from fomc_regression import format_table  # noqa: E402
from settings import config  # noqa: E402

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

# Constants. Every one is listed in ADJUSTABLES.txt with who decided it.
RETURN = "ret"
# HC3 standard errors: the measures are very skewed and the sample is small. On pure-noise
# returns, HC1 rejected 6.5% of the time in a 5% test; HC3 4.8%.
COV_TYPE = "HC3"
# Controls in every column: the VIX and the expected move at t-2, and the Post-2015 dummy.
CONTROLS = ["vix", "expected_move_bp", "post"]
# Dummies are not standardized (Lucca and Moench 2015, Section 3.8: "All explanatory
# variables except for dummy regressors are standardized").
NOT_STANDARDIZED = ["post"]
# Main table: (0) controls only; (1)-(4) one realized-vol window each, with the gradient;
# (5) certainty; (6) 20-day vol, gradient and certainty together.
COLUMNS = {
    "(0)": [],
    "(1)": ["rv5", "gradient"],
    "(2)": ["rv10", "gradient"],
    "(3)": ["rv20", "gradient"],
    "(4)": ["rv_m2m", "gradient"],
    "(5)": ["certainty"],
    "(6)": ["rv20", "gradient", "certainty"],
}
# The three claims fixed before the results, and the column that tests each.
CLAIMS = {
    "20-day vol": ("(3)", "rv20"),
    "Gradient": ("(3)", "gradient"),
    "Certainty": ("(5)", "certainty"),
}
CLAIM_ALPHA = 0.05
# The report's main table: the baseline and the two columns that test the claims ("v3").
# The other columns go to an appendix table.
MAIN_COLUMNS = ["(0)", "(3)", "(5)"]
# Alternative measures, one change each: (A) 20-day vol alone, (B) the paper's contract,
# (C) certainty gradient, (D) certainty and its gradient, (E) certainty vol.
MEASURE_COLUMNS = {
    "(A)": ["rv20"],
    "(B)": ["rv20_contract"],
    "(C)": ["cert_gradient"],
    "(D)": ["certainty", "cert_gradient"],
    "(E)": ["cert_vol"],
}
# Robustness panels: each period alone, and without the meeting whose window had an
# unscheduled move (Jan 30, 2008).
SAMPLES = {
    "2003-2008": lambda s: s["meeting"] < POST_START,
    "2015-2026": lambda s: s["meeting"] >= POST_START,
    "Without unscheduled moves": lambda s: ~s["unscheduled_move"].astype(bool),
}
# Exploratory, after the lock: the claim columns without the VIX. "alone" = the measures and a
# constant only, the way the paper's Table 9 tests each group of variables; "no VIX" = the
# other controls kept. {column: (measures, controls)}
# Only the claim columns and the VIX alone, to match the main table.
NOVIX_COLUMNS = {
    "(3) alone": (["rv20", "gradient"], []),
    "(5) alone": (["certainty"], []),
    "VIX alone": (["vix"], []),
    "(3) no VIX": (["rv20", "gradient"], ["expected_move_bp", "post"]),
    "(5) no VIX": (["certainty"], ["expected_move_bp", "post"]),
}
ROW_LABELS = {
    "rv5": "5-day vol",
    "rv10": "10-day vol",
    "rv20": "20-day vol",
    "rv_m2m": "Meeting-to-meeting vol",
    "gradient": "Gradient",
    "certainty": "Certainty",
    "rv20_contract": "20-day vol, paper's contract",
    "cert_gradient": "Certainty gradient",
    "cert_vol": "Certainty vol",
    "vix": "VIX",
    "expected_move_bp": "Expected move",
    "post": "Post-2015",
    "const": "Const.",
}
CALIBRATION_BINS = 5
DRIFT_GROUPS = ["Low", "Middle", "High"]
CALIBRATION_XLABELS = {
    "predicted_miss_bp": "FedWatch's predicted miss, 50 m (1 - m), bp",
    "rv20": "20-day vol of the expected move, bp",
}
CALIBRATION_YLABEL = "Actual |Kuttner surprise|, bp"
DRIFT_TITLES = {"rv20": "By thirds of 20-day vol", "certainty": "By thirds of certainty"}
DRIFT_YLABEL = "Pre-FOMC return (%), mean and 95% interval"

TABLE_TEX = "table_policy_uncertainty.tex"
OTHER_COLUMNS_TEX = "table_policy_uncertainty_other_columns.tex"
# One robustness table per sample (keys as in SAMPLES), so each fits on a page.
ROBUSTNESS_TEX = {
    "2003-2008": "table_policy_uncertainty_robustness_2003_2008.tex",
    "2015-2026": "table_policy_uncertainty_robustness_2015_2026.tex",
    "Without unscheduled moves": "table_policy_uncertainty_robustness_no_unscheduled.tex",
}
MEASURES_TEX = "table_policy_uncertainty_measures.tex"
NOVIX_TEX = "table_policy_uncertainty_novix.tex"
# Every column of the main regression (the report's main table shows MAIN_COLUMNS of it).
TABLE_PARQUET = "table_policy_uncertainty.parquet"
NOVIX_PARQUET = "table_policy_uncertainty_novix.parquet"
# The other numbers the report quotes (counts, averages, calibration slopes, intervals).
SUMMARY_PARQUET = "table_policy_uncertainty_summary.parquet"
INFLUENCE_PARQUET = "table_policy_uncertainty_influence.parquet"
CALIBRATION_FIGURE = "figure_policy_uncertainty_calibration"
DRIFT_FIGURE = "figure_policy_uncertainty_drift"


def load_sample(data_dir=DATA_DIR):
    """Returns the in-sample meetings from the per-meeting table."""
    df = pd.read_parquet(Path(data_dir) / MEETINGS_OUT)
    return df[df["in_sample"]].reset_index(drop=True)


def standardize(df, columns):
    """Rescales the given columns to mean 0 and standard deviation 1 within the sample."""
    out = df.copy()
    for col in columns:
        out[col] = (out[col] - out[col].mean()) / out[col].std()
    return out


def fit_ols(df, y, regressors):
    """Fits OLS of y on the regressors and a constant, with HC3 standard errors, dropping rows with a gap."""
    # Same steps as run_dummy_regression in fomc_regression.py (Jonas): drop rows with a
    # gap, add a constant, OLS. Only the standard errors differ: HC3 (MacKinnon and White
    # 1985), more cautious than HC1 when a few meetings have extreme values.
    data = df[[y] + list(regressors)].dropna()
    x = sm.add_constant(data[list(regressors)])
    return sm.OLS(data[y], x).fit(cov_type=COV_TYPE)


def fit_column(sample, measures, controls=CONTROLS):
    """Fits one column: the given measures plus every control that varies in the sample, standardized."""
    # A control that doesn't vary in a sample (Post-2015 inside one sub-period) is dropped.
    regressors = list(measures) + [c for c in controls if sample[c].nunique() > 1]
    data = standardize(sample, [r for r in regressors if r not in NOT_STANDARDIZED])
    return fit_ols(data, RETURN, regressors)


def column_rows(fit):
    """Returns one column of a table: each coefficient and its standard error, the adjusted R2 and the number of meetings."""
    rows = {}
    for var, label in ROW_LABELS.items():
        rows[label] = fit.params.get(var, np.nan)
        rows[f"{label} s.e."] = fit.bse.get(var, np.nan)
    rows["Adj. R2"] = fit.rsquared_adj
    rows["Obs."] = int(fit.nobs)
    return rows


def holm(pvalues, alpha=CLAIM_ALPHA):
    """Returns each claim's Holm-adjusted p-value and whether it is rejected at alpha."""
    # Holm (1979) step-down: sort the p-values; the smallest must clear alpha/3, the next
    # alpha/2, the last alpha. statsmodels returns the adjusted p-values (compare to alpha).
    reject, adjusted, _, _ = multipletests(list(pvalues.values()), alpha=alpha, method="holm")
    return {name: (p, bool(r)) for name, p, r in zip(pvalues, adjusted, reject)}


def build_table(sample):
    """Builds the main table, with each claim's Holm-adjusted p-value under its column; also returns the fits."""
    fits = {col: fit_column(sample, measures) for col, measures in COLUMNS.items()}
    # Rows for measures no column uses are dropped.
    table = pd.DataFrame({col: column_rows(fit) for col, fit in fits.items()}).dropna(how="all")
    raw = {name: fits[col].pvalues[var] for name, (col, var) in CLAIMS.items()}
    for name, (adjusted, _) in holm(raw).items():
        col = CLAIMS[name][0]
        table.loc[f"Holm p: {name}", col] = adjusted
    return table, fits


def main_table(table, fits, columns=MAIN_COLUMNS):
    """Returns the report's main table as text: the chosen columns, each claim's Holm-adjusted p-value, and its 95% interval."""
    printed = format_table(table[columns].dropna(how="all"))
    for name, (col, var) in CLAIMS.items():
        if col in columns:
            lo, hi = fits[col].conf_int().loc[var]
            printed.loc[f"95% CI: {name}", :] = ""
            printed.loc[f"95% CI: {name}", col] = f"[{lo:.3f}, {hi:.3f}]"
    return printed


def build_novix_table(sample):
    """Builds the exploratory no-VIX table: the claim columns with each measure alone, the VIX alone, and the claim columns with the VIX dropped."""
    return pd.DataFrame(
        {col: column_rows(fit_column(sample, measures, controls)) for col, (measures, controls) in NOVIX_COLUMNS.items()}
    ).dropna(how="all")


def influence_check(sample, x="rv20"):
    """Finds the meeting with the most influence on the raw link between the return and 20-day vol: its Cook's distance, the correlation with and without it, and the t-statistic with ordinary, HC1 and HC3 errors."""
    # 20-day vol alone, standardized, by ordinary least squares: Cook's distance needs the
    # model-based fit. HC3 discounts such high-leverage meetings more than HC1 does.
    data = standardize(sample[["meeting", RETURN, x]].dropna().reset_index(drop=True), [x])
    design = sm.add_constant(data[[x]])
    cooks = sm.OLS(data[RETURN], design).fit().get_influence().cooks_distance[0]
    top = int(np.argmax(cooks))
    without = data.drop(index=top)
    t = {cov: sm.OLS(data[RETURN], design).fit(cov_type=cov).tvalues[x] for cov in ["nonrobust", "HC1", "HC3"]}
    return pd.DataFrame([{
        "meeting": data.loc[top, "meeting"],
        "cooks_distance": cooks[top],
        "corr_all": data[RETURN].corr(data[x]),
        "corr_without": without[RETURN].corr(without[x]),
        "t_ols": t["nonrobust"],
        "t_hc1": t["HC1"],
        "t_hc3": t["HC3"],
    }])


def build_robustness_table(sample):
    """Builds the robustness table: the main table's columns re-fit on each sub-sample."""
    panels = {}
    for name, rule in SAMPLES.items():
        part = sample[rule(sample)]
        panels[name] = pd.DataFrame(
            {col: column_rows(fit_column(part, measures)) for col, measures in COLUMNS.items()}
        )
    return pd.concat(panels, names=["sample", "row"]).dropna(how="all")


def build_measures_table(sample):
    """Builds the alternative-measures table, columns (A)-(E)."""
    return pd.DataFrame(
        {col: column_rows(fit_column(sample, measures)) for col, measures in MEASURE_COLUMNS.items()}
    ).dropna(how="all")


def calibration_fits(sample):
    """Fits the validity check: |Kuttner surprise| on FedWatch's predicted miss and on 20-day vol, in raw units."""
    # Raw units, not standardized: a calibrated FedWatch split gives a slope of 1 on the
    # predicted miss (bp on bp).
    return {
        "predicted_miss_bp": fit_ols(sample, "abs_kuttner_bp", ["predicted_miss_bp"]),
        "rv20": fit_ols(sample, "abs_kuttner_bp", ["rv20"]),
    }


def binned_means(sample, x, y, bins):
    """Returns the mean of y and its 95% interval in equal-count bins of x."""
    groups = pd.qcut(sample[x], bins, labels=False, duplicates="drop")
    stats = sample.groupby(groups).agg(x=(x, "mean"), y=(y, "mean"), sd=(y, "std"), n=(y, "size"))
    stats["ci"] = 1.96 * stats["sd"] / np.sqrt(stats["n"])
    return stats


def plot_calibration(sample, fits, path_stem):
    """Plots the binned |Kuttner surprise| against the predicted miss and against 20-day vol, with each slope; the dashed line is a calibrated forecast."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, x in zip(axes, ["predicted_miss_bp", "rv20"]):
        stats = binned_means(sample, x, "abs_kuttner_bp", CALIBRATION_BINS)
        ax.errorbar(stats["x"], stats["y"], yerr=stats["ci"], fmt="o", capsize=3)
        fit = fits[x]
        ax.set_title(f"slope {fit.params[x]:.2f} (s.e. {fit.bse[x]:.2f})")
        ax.set_xlabel(CALIBRATION_XLABELS[x])
        ax.set_ylabel(CALIBRATION_YLABEL)
        if x == "predicted_miss_bp":
            top = max(stats["x"].max(), stats["y"].max())
            ax.plot([0, top], [0, top], linestyle="--", color="gray")
    fig.tight_layout()
    fig.savefig(path_stem.with_suffix(".png"), dpi=200)
    fig.savefig(path_stem.with_suffix(".pdf"))
    plt.close(fig)


def plot_drift(sample, path_stem):
    """Plots the average pre-FOMC return, with 95% intervals, for the low, middle and high thirds of 20-day vol and of certainty."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, x in zip(axes, ["rv20", "certainty"]):
        stats = binned_means(sample, x, RETURN, len(DRIFT_GROUPS))
        ax.errorbar(range(len(stats)), stats["y"], yerr=stats["ci"], fmt="o", capsize=3)
        ax.set_xticks(range(len(stats)), DRIFT_GROUPS[: len(stats)])
        ax.axhline(0, color="gray", linewidth=0.8)
        ax.set_title(DRIFT_TITLES[x])
        ax.set_ylabel(DRIFT_YLABEL)
    fig.tight_layout()
    fig.savefig(path_stem.with_suffix(".png"), dpi=200)
    fig.savefig(path_stem.with_suffix(".pdf"))
    plt.close(fig)


def uncertainty_by_period(sample):
    """Returns the average 20-day vol, gradient, certainty and VIX before and after 2015."""
    period = np.where(sample["meeting"] >= POST_START, "2015-2026", "2003-2008")
    return sample.groupby(period)[["rv20", "gradient", "certainty", "vix"]].mean()


def summary_numbers(sample, fits, calibration):
    """Returns the other numbers the report quotes, one row each: meeting counts, the averages before and after 2015, the calibration slopes and the claims' 95% intervals."""
    early = sample["meeting"] < POST_START
    values = {"meetings": len(sample), "meetings_early": early.sum(), "meetings_late": (~early).sum()}
    means = uncertainty_by_period(sample)
    for col in means.columns:
        values[f"mean_{col}_early"] = means.loc["2003-2008", col]
        values[f"mean_{col}_late"] = means.loc["2015-2026", col]
    for x, fit in calibration.items():
        values[f"calib_{x}_slope"] = fit.params[x]
        values[f"calib_{x}_se"] = fit.bse[x]
        values[f"calib_{x}_n"] = fit.nobs
    # Each claim's interval comes from the column that tests it (normal quantiles, as with
    # any robust covariance in statsmodels).
    for col, var in CLAIMS.values():
        lo, hi = fits[col].conf_int().loc[var]
        values[f"ci_{var}_lo"] = lo
        values[f"ci_{var}_hi"] = hi
    # The VIX coefficient's range across the report's main table.
    vix = [fits[col].params["vix"] for col in MAIN_COLUMNS]
    values["vix_main_low"], values["vix_main_high"] = min(vix), max(vix)
    return pd.DataFrame({"value": pd.Series(values, dtype=float)})


def write_latex(table, path):
    """Writes a formatted table to LaTeX, escaping the percent signs in its row labels."""
    path.write_text(table.to_latex().replace("95% CI", r"95\% CI"))


def write_outputs(sample, output_dir=OUTPUT_DIR, data_dir=DATA_DIR):
    """Writes the seven LaTeX tables (robustness split by sample), their parquets and both figures; returns the main regression, robustness, measures and no-VIX tables."""
    output_dir, data_dir = Path(output_dir), Path(data_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    table, fits = build_table(sample)
    table.to_parquet(data_dir / TABLE_PARQUET)
    write_latex(main_table(table, fits), output_dir / TABLE_TEX)
    others = [col for col in table.columns if col not in MAIN_COLUMNS]
    write_latex(format_table(table[others].dropna(how="all")), output_dir / OTHER_COLUMNS_TEX)
    robustness = build_robustness_table(sample)
    for name, file in ROBUSTNESS_TEX.items():
        write_latex(format_table(robustness.loc[name].dropna(how="all")), output_dir / file)
    measures = build_measures_table(sample)
    write_latex(format_table(measures), output_dir / MEASURES_TEX)
    novix = build_novix_table(sample)
    novix.to_parquet(data_dir / NOVIX_PARQUET)
    write_latex(format_table(novix), output_dir / NOVIX_TEX)
    calibration = calibration_fits(sample)
    summary_numbers(sample, fits, calibration).to_parquet(data_dir / SUMMARY_PARQUET)
    influence_check(sample).to_parquet(data_dir / INFLUENCE_PARQUET)
    plot_calibration(sample, calibration, output_dir / CALIBRATION_FIGURE)
    plot_drift(sample, output_dir / DRIFT_FIGURE)
    return table, robustness, measures, novix


if __name__ == "__main__":
    sample = load_sample()
    table, robustness, measures, novix = write_outputs(sample)
    for printed in (table, robustness, measures, novix):
        print(format_table(printed).to_string())
    print(uncertainty_by_period(sample).round(3).to_string())
    print(influence_check(sample).round(3).to_string())
