"""
Validate the Part 4 series against independent information.

Checks (tolerances are fixed here, before looking at results):
  1. Monthly reconciliation: the monthly average of our daily Treasury yields
     must match FRED's separately published monthly series (GS3M, GS2, GS5, GS10).
  2. Identity: our daily yield changes must cumulate back to the raw yield levels.
  3. Coverage: after a series starts, it may be missing on at most a few NYSE
     days per year (bond-market holidays such as Columbus Day and Veterans Day).
  4. VIX range: the VIX level must lie in a plausible range.
Running this file as a script also writes one table and one figure that show
what the checks found.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import clean_other_series as cos
import pull_other_series as pos
from settings import config

OUTPUT_DIR = Path(config("OUTPUT_DIR"))

# ---- Tolerances, fixed before looking at results ----
RECON_TOLERANCE_PP = 0.02  # max |monthly mean of daily - published monthly|, in pp
RECON_MIN_SHARE = 0.99  # share of months that must be within the tolerance
IDENTITY_TOLERANCE = 1e-8  # cumulated changes vs raw levels (floating point only)
MAX_MISSING_PER_YEAR = {"yield": 5, "vix": 3}  # NYSE days with no value, per year
VIX_RANGE = (8.0, 90.0)


def monthly_reconciliation(raw_daily, monthly):
    """Absolute gap, by month, between our monthly mean and the published series.

    Returns a DataFrame with one column per daily FRED code.
    """
    gaps = {}
    for monthly_code, daily_code in pos.FRED_MONTHLY_CHECK.items():
        ours = raw_daily[daily_code].dropna().resample("MS").mean()
        theirs = monthly[monthly_code].dropna()
        gaps[daily_code] = (ours - theirs).abs().dropna()
    return pd.DataFrame(gaps)


def cumulated_change_error(clean, raw_daily):
    """Largest gap between cumulated daily changes and raw yield levels.

    Both are compared on NYSE days where the raw level exists, from the first
    such day. Returns a dict keyed by clean column name.
    """
    clean = clean.set_index("date")
    errors = {}
    for code, name in cos.YIELD_COLUMNS.items():
        levels = raw_daily[code].reindex(clean.index).dropna()
        cumulated = clean[name].fillna(0).cumsum().reindex(levels.index)
        cumulated = cumulated - cumulated.iloc[0]
        errors[name] = float((levels - levels.iloc[0] - cumulated).abs().max())
    return errors


def coverage_by_year(clean):
    """Count NYSE days with no value, by year, after each series' first value."""
    clean = clean.set_index("date")
    counts = {}
    for col in clean.columns:
        series = clean.loc[clean[col].first_valid_index() :, col]
        counts[col] = series.isna().groupby(series.index.year).sum()
    return pd.DataFrame(counts).fillna(0).astype(int)


def validation_table(clean, raw_daily, monthly):
    """One row per series summarizing what the checks found."""
    gaps = monthly_reconciliation(raw_daily, monthly)
    coverage = coverage_by_year(clean)
    clean_idx = clean.set_index("date")
    rows = []
    for code, name in {**cos.YIELD_COLUMNS, "VIXCLS": "vix"}.items():
        row = {
            "Series": name,
            "First value": clean_idx[name].first_valid_index().date(),
            "Max missing days/yr": int(coverage[name].max()),
        }
        if code in gaps:
            gap = gaps[code].dropna()
            row["Months compared"] = len(gap)
            row["Max gap (pp)"] = round(float(gap.max()), 4)
            row["Share within tol."] = round(float((gap <= RECON_TOLERANCE_PP).mean()), 4)
        rows.append(row)
    table = pd.DataFrame(rows)
    table["Months compared"] = table["Months compared"].astype("Int64")
    return table


def plot_coverage(coverage, path):
    """Heatmap of missing NYSE days per year and series."""
    fig, ax = plt.subplots(figsize=(7, 8))
    image = ax.imshow(coverage.values, aspect="auto", cmap="Reds", vmin=0)
    ax.set_xticks(range(coverage.shape[1]), coverage.columns)
    step = max(1, len(coverage) // 20)
    ax.set_yticks(range(0, len(coverage), step), coverage.index[::step])
    ax.set_xlabel("Series")
    ax.set_ylabel("Year")
    fig.colorbar(image, label="NYSE days with no value")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    clean = pd.read_parquet(Path(config("DATA_DIR")) / "clean_other_series.parquet")
    raw_daily = pos.load_fred_other_series()
    monthly = pos.load_fred_monthly_check()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table = validation_table(clean, raw_daily, monthly)
    (OUTPUT_DIR / "other_series_validation.tex").write_text(
        table.to_latex(index=False, na_rep="--")
    )
    plot_coverage(coverage_by_year(clean), OUTPUT_DIR / "other_series_coverage.png")
    print(table.to_string(index=False))