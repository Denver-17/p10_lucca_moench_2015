"""Table 6 of Lucca and Moench (2015): pre-FOMC returns on international stock indexes.

For each of the DAX, FTSE 100, CAC 40, IBEX 35, SMI, S&P/TSX and Nikkei 225 we regress the
daily close-to-close log return (percent, local currency) on a constant and a pre-FOMC
dummy, with Huber-White standard errors, in two samples:
  - post-1994: September 1, 1994 to March 31, 2011 for every index;
  - post-1980: from January 1980 (or the first date each index is available, as in the
    paper's bottom row) to March 31, 2011.

Dating. The dummy is one on the local date of a scheduled FOMC announcement for every
index. The announcement is at about 2:15pm New York time. The European and Japanese
close-to-close returns on that date end before it (about 13 hours earlier for the
Nikkei, under three hours earlier for Europe), so they are pre-announcement returns.
The TSX return on that date contains the announcement. We use the same date for all seven
because the paper's caption does not say otherwise; the paper's smaller TSX coefficient is
consistent with this.
The FOMC Sharpe ratio is sqrt(8) x mean / sd of the returns on announcement dates.
Saves OUTPUT_DIR/table_6_post1994.tex, table_6_post1980.tex and table_6_vs_paper.tex.
"""

from pathlib import Path

import pandas as pd

import paper_values as pv
from fomc_dates import load_announcement_dates
from fomc_regression import add_event_dummy, annualized_sharpe, run_dummy_regression
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

# paper's name -> column of clean_other_series
INDEX_COLUMNS = {
    "DAX": "dax", "FTSE100": "ftse", "CAC40": "cac", "IBEX": "ibex",
    "SMI": "smi", "TSX": "tsx", "NKY": "nikkei",
}  # fmt: skip
END = "2011-03-31"
POST1994_START = "1994-09-01"
MEETINGS_PER_YEAR = 8


def estimate_index(clean, fomc_dates, column, start, end=END):
    """One column of Table 6: the dummy regression for one index in one sample."""
    data = clean.loc[clean["date"].between(start, end), ["date", column]].dropna()
    data = add_event_dummy(data, fomc_dates, name="pre_fomc")
    fit = run_dummy_regression(data, column, ["pre_fomc"])
    announcement = data.loc[data["pre_fomc"] == 1, column]
    return {
        "pre-FOMC dummy": float(fit.params["pre_fomc"]),
        "pre-FOMC dummy s.e.": float(fit.bse["pre_fomc"]),
        "Const.": float(fit.params["const"]),
        "Const. s.e.": float(fit.bse["const"]),
        "FOMC Sharpe ratio": annualized_sharpe(announcement, events_per_year=MEETINGS_PER_YEAR),
        "Obs.": float(fit.nobs),
        "N. of FOMC": float(len(announcement)),
    }


def build_table(clean, fomc_dates, panel):
    """Estimate every index in one panel ('post1994' or 'post1980'); one column per index."""
    columns = {}
    for name, column in INDEX_COLUMNS.items():
        start = POST1994_START if panel == "post1994" else pv.TABLE_6_POST1980_START[name]
        columns[name] = estimate_index(clean, fomc_dates, column, start)
    return pd.DataFrame(columns)


def compare_with_paper(table, paper):
    """Our coefficient, Sharpe ratio and counts next to the paper's, one row per index."""
    rows = []
    for name in table.columns:
        ours, theirs = table[name], paper[name]
        rows.append(
            {
                "Index": name,
                "Coef (ours)": ours["pre-FOMC dummy"], "Coef (paper)": theirs["coef"],
                "Sharpe (ours)": ours["FOMC Sharpe ratio"], "Sharpe (paper)": theirs["sharpe"],
                "Obs (ours)": ours["Obs."], "Obs (paper)": theirs["obs"],
                "N FOMC (ours)": ours["N. of FOMC"], "N FOMC (paper)": theirs["n_fomc"],
            }
        )  # fmt: skip
    return pd.DataFrame(rows)


if __name__ == "__main__":
    clean = pd.read_parquet(DATA_DIR / "clean_other_series.parquet")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    comparisons = []
    for panel, paper in [("post1994", pv.TABLE_6_POST1994), ("post1980", pv.TABLE_6_POST1980)]:
        start = POST1994_START if panel == "post1994" else "1980-01-01"
        table = build_table(clean, load_announcement_dates(start=start, end=END), panel)
        (OUTPUT_DIR / f"table_6_{panel}.tex").write_text(table.to_latex(float_format="%.3f"))
        table.to_parquet(DATA_DIR / f"table_6_{panel}.parquet")
        comparison = compare_with_paper(table, paper)
        comparison.insert(0, "Panel", panel)
        comparisons.append(comparison)
        print(table.round(3).to_string())
    comparison = pd.concat(comparisons)
    (OUTPUT_DIR / "table_6_vs_paper.tex").write_text(
        comparison.to_latex(index=False, float_format="%.3f")
    )
    print(comparison.to_string(index=False))
