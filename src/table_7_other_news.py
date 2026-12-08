"""Table 7 of Lucca and Moench (2015): S&P 500 returns ahead of other economic news.

The paper's point: stocks rise before FOMC announcements, but not before other major
U.S. data releases. This is the placebo that makes the pre-FOMC result specific to the
Fed. For each of nine releases we regress the daily close-to-close cum-dividend log
excess return on the S&P 500 (percent) on a constant and a pre-news dummy, with
Huber-White standard errors. The dummy is one on the trading day before the release.
A tenth column, ALL, uses one dummy for the day before any of the nine releases.

Releases (names as in the paper): NFPAY employment report, INCLM initial claims,
GDPADV advance GDP, ISM manufacturing index, IP industrial production, HS housing
starts, PPI, CPI, PI personal income.

Samples, as printed on the paper's table:
  - post-1994: September 1, 1994 to March 30, 2011;
  - post-1980: January 2, 1980 to March 30, 2011.

Dating. Every release comes out between 8:30am and 10:00am New York time, before or
just after the stock market opens. The close-to-close return of the previous trading
day therefore ends before the release, so it is a pre-announcement return. When a
release falls on a day the stock market is closed (the employment report on Good
Friday), the dummy is on the last trading day before it.

The number of events is the number of days in the sample on which the dummy is one. Two
releases of the same kind that share a pre-news day count once.

Inputs:  DATA_DIR/clean_daily_returns.parquet (date, rx_close) and
         DATA_DIR/macro_release_dates.parquet (date, event).
Outputs: DATA_DIR/table_7.parquet, OUTPUT_DIR/table_7.tex (the paper's layout) and
         OUTPUT_DIR/table_7_vs_paper.tex (ours next to the paper's).
"""

from pathlib import Path

import pandas as pd

import paper_values as pv
from fomc_regression import run_dummy_regression
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

EVENTS = ["NFPAY", "INCLM", "GDPADV", "ISM", "IP", "HS", "PPI", "CPI", "PI"]
ALL = "ALL"
# Panel name -> (first day, last day, paper's numbers, label for the printed table)
PANELS = {
    "post1994": ("1994-09-01", "2011-03-30", pv.TABLE_7_POST1994, "Post-1994 sample"),
    "post1980": ("1980-01-02", "2011-03-30", pv.TABLE_7_POST1980, "Post-1980 sample"),
}
# The PPI release dates start in February 1982 (see clean_macro_release_dates.py), so
# the post-1980 PPI column has about two years fewer events than the paper's and is not
# compared with it. ALL contains PPI, but its count is of distinct days and other releases
# cover most PPI days, so it stays comparable.
NOT_COMPARABLE = {"post1980": ["PPI"]}
ROWS = ["Pre-news dummy", "s.e.", "t-stat", "Const.", "No. of events", "Obs."]


def pre_news_days(release_dates, trading_days):
    """Return the last trading day strictly before each release date.

    release_dates: the calendar days of the releases (any order, may fall on holidays).
    trading_days: sorted DatetimeIndex of days with a stock return.
    Releases with no earlier trading day in trading_days are dropped. The result has no
    duplicates.
    """
    trading_days = pd.DatetimeIndex(trading_days)
    position = trading_days.searchsorted(pd.DatetimeIndex(release_dates), side="left") - 1
    return trading_days[position[position >= 0]].unique()


def add_pre_news_dummies(returns, releases):
    """Add one 0/1 column per event, and ALL, to a table with one row per trading day.

    returns: DataFrame with a date column, one row per trading day.
    releases: DataFrame with columns date and event, one row per release.
    """
    out = returns.sort_values("date").reset_index(drop=True)
    trading_days = pd.DatetimeIndex(out["date"])
    for event in EVENTS:
        release_dates = releases.loc[releases["event"] == event, "date"]
        out[event] = out["date"].isin(pre_news_days(release_dates, trading_days)).astype(float)
    out[ALL] = out[EVENTS].max(axis=1)
    return out


def estimate_event(sample, event, y="rx_close"):
    """One column of Table 7: regress the return on a constant and one pre-news dummy."""
    fit = run_dummy_regression(sample, y, [event])
    return {
        "Pre-news dummy": float(fit.params[event]),
        "s.e.": float(fit.bse[event]),
        "t-stat": float(fit.tvalues[event]),
        "Const.": float(fit.params["const"]),
        "No. of events": float(sample[event].sum()),
        "Obs.": float(fit.nobs),
    }


def build_table(returns, releases, start, end):
    """Estimate every column for one sample; one column per release plus ALL.

    The dummies are built on the full return history first and the sample is cut
    afterwards, so the first day of the sample can be a pre-news day.
    """
    with_dummies = add_pre_news_dummies(returns[["date", "rx_close"]], releases)
    sample = with_dummies[with_dummies["date"].between(start, end)].dropna(subset=["rx_close"])
    columns = {event: estimate_event(sample, event) for event in [*EVENTS, ALL]}
    return pd.DataFrame(columns).loc[ROWS]


def compare_with_paper(table, paper):
    """Our coefficient, standard error and event count next to the paper's."""
    rows = []
    for event in table.columns:
        ours, theirs = table[event], paper[event]
        rows.append(
            {
                "Release": event,
                "Coef (ours)": ours["Pre-news dummy"], "Coef (paper)": theirs["coef"],
                "s.e. (ours)": ours["s.e."], "s.e. (paper)": theirs["se"],
                "Events (ours)": int(ours["No. of events"]), "Events (paper)": theirs["n_events"],
            }
        )  # fmt: skip
    return pd.DataFrame(rows)


def coefficient_tolerance(paper_entry):
    """Allowed gap between our coefficient and the paper's (see paper_values.TOLERANCES)."""
    return max(pv.TOLERANCES["table7_coef_floor"], paper_entry["se"])


def significance_stars(t_stat):
    """Stars as in the paper: *** 1%, ** 5%, * 10% (two-sided, normal critical values)."""
    size = abs(t_stat)
    return "***" if size > 2.576 else "**" if size > 1.960 else "*" if size > 1.645 else ""


def format_latex(tables):
    """Typeset the panels in the paper's layout: coefficient, [standard error], events.

    tables: dict of panel name -> DataFrame from build_table.
    """
    columns = list(next(iter(tables.values())).columns)
    lines = [
        r"\begin{tabular}{l" + "r" * len(columns) + "}",
        r"\toprule",
        " & " + " & ".join(columns) + r" \\",
    ]
    for name, table in tables.items():
        coefs = [
            f"{table.loc['Pre-news dummy', c]:.2f}{significance_stars(table.loc['t-stat', c])}"
            for c in columns
        ]
        errors = [f"[{table.loc['s.e.', c]:.2f}]" for c in columns]
        events = [f"{table.loc['No. of events', c]:,.0f}" for c in columns]
        lines += [
            r"\midrule",
            rf"\multicolumn{{{len(columns) + 1}}}{{c}}{{{PANELS[name][3]}}} \\",
            "Pre-news dummy & " + " & ".join(coefs) + r" \\",
            " & " + " & ".join(errors) + r" \\",
            "No. of events & " + " & ".join(events) + r" \\",
        ]
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    returns = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")
    releases = pd.read_parquet(DATA_DIR / "macro_release_dates.parquet")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    tables, stacked, comparisons = {}, [], []
    for name, (start, end, paper, _) in PANELS.items():
        tables[name] = build_table(returns, releases, start, end)
        stacked.append(tables[name].T.rename_axis("release").reset_index().assign(panel=name))
        comparisons.append(compare_with_paper(tables[name], paper).assign(Panel=name))
        print(name)
        print(tables[name].round(3).to_string())

    pd.concat(stacked, ignore_index=True).to_parquet(DATA_DIR / "table_7.parquet")
    (OUTPUT_DIR / "table_7.tex").write_text(format_latex(tables))
    comparison = pd.concat(comparisons, ignore_index=True)
    comparison = comparison[["Panel", *comparison.columns.drop("Panel")]]
    (OUTPUT_DIR / "table_7_vs_paper.tex").write_text(
        comparison.to_latex(index=False, float_format="%.2f")
    )
    print(comparison.round(3).to_string(index=False))
