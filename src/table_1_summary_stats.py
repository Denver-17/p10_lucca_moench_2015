"""Table 1 of Lucca and Moench (2015): summary statistics, pre-FOMC days and all other days.

For every series the table reports the mean, standard deviation, maximum, minimum and
number of observations on pre-FOMC days (the scheduled announcement date, the window that
ends at or contains the announcement) and on all other days, in two panels:
  - post-1994: September 1, 1994 to March 31, 2011;
  - post-1980: January 2, 1980 to March 31, 2011 (ED4 from April 1986, as in the paper).

What we can and cannot reproduce:
  - SPX, DAX, FTSE100, CAC40, IBEX, SMI, TSX, NKY: daily close-to-close returns, comparable.
  - ED4, TSY-3M, 2Y, 5Y, 10Y: close-to-close changes. The paper uses 2pm-to-2pm changes from
    1994, which needs intraday Treasury data we do not have. The paper's N counts every
    weekday; ours counts NYSE days.
  - SPX-2pm and VOLUME: need intraday SPY prices, which start in September 2003, so they
    are estimated on September 2003 to March 2011 only (shown, not compared).
  - VIX-2pm: the paper's level at 2pm on the previous day; we use the previous day's close.
  - FF (fed funds futures): not built yet, so the row is left out.
  - SPX-pre (post-1980 panel): close-to-close before September 2003 and 2pm-to-2pm after,
    as in Table 4.
Saves OUTPUT_DIR/table_1_post1994.tex, table_1_post1980.tex and table_1_vs_paper.tex.
"""

from pathlib import Path

import numpy as np
import pandas as pd

import paper_values as pv
from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

END = "2011-03-31"
# Paper row name -> (column of the panel, drop the days the paper excludes from intraday samples)
POST1994_ROWS = {
    "SPX": ("rx_close", False),
    "SPX-2pm": ("rx_2pm2pm", True),
    "DAX": ("dax", False), "FTSE100": ("ftse", False), "CAC40": ("cac", False),
    "IBEX": ("ibex", False), "SMI": ("smi", False), "TSX": ("tsx", False), "NKY": ("nikkei", False),
    "ED4": ("ed4", False),
    "TSY-3M": ("tsy_3m", False), "TSY-2Y": ("tsy_2y", False),
    "TSY-5Y": ("tsy_5y", False), "TSY-10Y": ("tsy_10y", False),
    "VOLUME": ("volume_rel", True),
    "VIX-2pm": ("vix_lag1", False),
}  # fmt: skip
POST1980_ROWS = {
    "SPX-pre": ("rx_mixed", False),
    "ED4": ("ed4", False),
    "TSY-3M": ("tsy_3m", False), "TSY-2Y": ("tsy_2y", False),
    "TSY-5Y": ("tsy_5y", False), "TSY-10Y": ("tsy_10y", False),
}  # fmt: skip
POST1980_START = {"ED4": "1986-04-01"}  # every other row starts on 1980-01-02
PANELS = {
    "post1994": ("1994-09-01", POST1994_ROWS, pv.TABLE_1_POST1994),
    "post1980": ("1980-01-02", POST1980_ROWS, pv.TABLE_1_POST1980),
}
# Rows whose definition matches the paper's closely enough to be compared in tests.
COMPARABLE = {
    "post1994": ["SPX", "DAX", "FTSE100", "CAC40", "IBEX", "SMI", "TSX", "NKY",
                 "ED4", "TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"],
    "post1980": ["SPX-pre", "ED4", "TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"],
}  # fmt: skip
# Compared on counts only. This row uses 2pm-to-2pm returns from September 1994 in the
# paper and from September 2003 in ours, so our mean is below the paper's for the reason
# given in Table 4. It needs intraday data we do not have and cannot be compared.
COUNTS_ONLY = {"post1994": [], "post1980": ["SPX-pre"]}
# Rows whose observation counts are on the same basis as ours (NYSE days, not every weekday).
COMPARABLE_COUNTS = {
    "post1994": ["SPX", "DAX", "FTSE100", "CAC40", "IBEX", "SMI", "TSX", "NKY"],
    "post1980": ["SPX-pre"],
}


def build_panel():
    """One row per NYSE trading day with every series used in Table 1."""
    daily = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")[["date", "rx_close"]]
    windows = pd.read_parquet(DATA_DIR / "intraday_window_returns.parquet")
    spy = windows.loc[windows["source"] == "spy", ["date", "rx_2pm2pm", "volume_rel"]]
    other = pd.read_parquet(DATA_DIR / "clean_other_series.parquet")
    panel = daily.merge(spy, on="date", how="left").merge(other, on="date", how="left")
    return add_derived_series(panel)


def add_derived_series(panel):
    """Add the mixed SPX return (Table 4's) and the previous day's VIX level."""
    panel = panel.sort_values("date").reset_index(drop=True)
    first_intraday = panel.loc[panel["rx_2pm2pm"].notna(), "date"].min()
    panel["rx_mixed"] = np.where(panel["date"] >= first_intraday, panel["rx_2pm2pm"], panel["rx_close"])
    panel["vix_lag1"] = panel["vix"].shift(1)
    return panel


def group_stats(values):
    """Mean, standard deviation, maximum, minimum and count of a series."""
    values = values.dropna()
    return {
        "mean": float(values.mean()), "sd": float(values.std()),
        "max": float(values.max()), "min": float(values.min()), "n": float(len(values)),
    }  # fmt: skip


def summarize_row(panel, fomc_dates, column, start, exclude=False, end=END):
    """Pre-FOMC and other-day statistics of one series over one sample."""
    sample = panel.loc[panel["date"].between(start, end), ["date", column]].dropna()
    if exclude:
        sample = sample[~sample["date"].isin(EXCLUDED_DATES)]
    is_pre = sample["date"].isin(fomc_dates)
    return {"pre": group_stats(sample.loc[is_pre, column]), "other": group_stats(sample.loc[~is_pre, column])}


def build_panel_table(panel, fomc_dates, name):
    """One Table 1 panel ('post1994' or 'post1980') as a DataFrame, one row per series."""
    start, rows, _ = PANELS[name]
    result = {}
    for row, (column, exclude) in rows.items():
        row_start = POST1980_START.get(row, start) if name == "post1980" else start
        stats = summarize_row(panel, fomc_dates, column, row_start, exclude)
        result[row] = {f"{group} {stat}": stats[group][stat] for group in ("pre", "other") for stat in stats[group]}
    return pd.DataFrame(result).T


def compare_with_paper(table, paper):
    """Ours next to the paper's for every row that is in both, one row per series and group."""
    rows = []
    for row in table.index:
        if row not in paper:
            continue
        for group in ("pre", "other"):
            entry = {"Series": row, "Group": group}
            for stat in ("mean", "sd", "max", "min", "n"):
                entry[f"{stat} (ours)"] = table.loc[row, f"{group} {stat}"]
                entry[f"{stat} (paper)"] = paper[row][group][stat]
            rows.append(entry)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    panel = build_panel()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    comparisons = []
    for name, (start, _, paper) in PANELS.items():
        table = build_panel_table(panel, load_announcement_dates(start=start, end=END), name)
        (OUTPUT_DIR / f"table_1_{name}.tex").write_text(table.to_latex(float_format="%.3f"))
        table.to_parquet(DATA_DIR / f"table_1_{name}.parquet")
        comparison = compare_with_paper(table, paper)
        comparison.insert(0, "Panel", name)
        comparisons.append(comparison)
        print(table.round(3).to_string())
    comparison = pd.concat(comparisons)
    (OUTPUT_DIR / "table_1_vs_paper.tex").write_text(comparison.to_latex(index=False, float_format="%.3f"))
    print(comparison.to_string(index=False))
