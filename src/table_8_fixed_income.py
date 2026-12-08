"""Table 8 of Lucca and Moench (2015): fixed income instruments around FOMC meetings.

The paper's point: the pre-FOMC drift is in stocks only. Interest rates, which react most
directly to monetary policy news, do not move on average ahead of the announcement.
For each instrument we regress the daily change in its yield or implied rate (percentage
points) on a constant and a pre-FOMC dummy, with Huber-White standard errors.

Columns (names as in the paper):
  - FF: rate implied by fed funds futures; the front-month contract in the first
    two-thirds of the month and the next month's contract in the last third.
  - ED4: rate implied by the fourth quarterly Eurodollar futures contract.
  - TSY-3M, TSY-2Y, TSY-5Y, TSY-10Y: Treasury yields.

Samples, as printed on the paper's table:
  - post-1994: September 1, 1994 to March 30, 2011, every column;
  - post-1980: to March 30, 2011, from January 1980 for the Treasury yields, April 1986
    for ED4 and December 1988 for FF.

Where we differ from the paper, and why:
  - Window. From 1994 the paper measures changes from 2pm on the day before the
    announcement to 2pm on the announcement day. That needs intraday yields, which we do
    not have. We only have daily closing values, so we must choose which daily change
    stands in for the paper's window. We report both choices (TIMINGS below):
      * "before_announcement" (main table). Before 1994 the dummy is on the scheduled
        meeting date, exactly as in the paper: the decision was not announced, so the
        whole day is before the news. From 1994 the dummy is on the trading day before the
        announcement. That change ends at the previous close, about 22 hours before the
        2:15pm statement, so it cannot contain the reaction to it.
      * "announcement_day" (second table). The dummy is on the scheduled meeting date in
        every year. From 1994 this change runs from the previous close to the close after
        the statement, so it overlaps the paper's window for 22 of its 24 hours but also
        contains the reaction to the statement itself.
    Order of events, stated plainly. The tolerance (one basis point) was fixed first. The
    first specification we ran was "announcement_day". Its 3-month coefficient in the
    post-1994 sample was about -0.02, two basis points below the paper's and outside the
    tolerance: bill yields fell on average on announcement days in this sample, which is a
    reaction to the statements, not a drift ahead of them. The tolerance was not changed.
    The tests compare the paper with "before_announcement", the window that, like the
    paper's, ends before the statement; "announcement_day" is reported next to it.
  - Treasury yields are FRED constant-maturity yields, not the on-the-run issues.
  - Observation counts. Our changes exist on NYSE trading days on which the instrument
    also traded; the paper's counts include every weekday. The counts are shown but are
    not a replication target.
  - Days the paper removes from its sample (fomc_dates.EXCLUDED_DATES) are dropped, as in
    Table 4.
  - FF needs the fed funds futures panel (fed_funds_futures_panel.parquet). The column is
    estimated when that file exists and left out otherwise. The paper's own FF column
    disagrees with its Table 1 (see paper_values.py), so FF is shown but not compared.

Inputs:  DATA_DIR/clean_other_series.parquet, DATA_DIR/fomc_scheduled_meetings.csv and,
         when present, DATA_DIR/fed_funds_futures_panel.parquet.
Outputs: DATA_DIR/table_8.parquet, OUTPUT_DIR/table_8.tex (main table),
         OUTPUT_DIR/table_8_announcement_day.tex and OUTPUT_DIR/table_8_vs_paper.tex.
"""

from pathlib import Path

import pandas as pd

import paper_values as pv
from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from fomc_regression import run_dummy_regression
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

FED_FUNDS_PANEL = "fed_funds_futures_panel.parquet"
# Paper's column name -> column of the table of daily changes
COLUMNS = {
    "FF": "ff", "ED4": "ed4", "TSY-3M": "tsy_3m",
    "TSY-2Y": "tsy_2y", "TSY-5Y": "tsy_5y", "TSY-10Y": "tsy_10y",
}  # fmt: skip
# Columns whose coefficient is compared with the paper's in the tests.
COMPARABLE = ["ED4", "TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"]
# Compared, and found outside the one-basis-point tolerance. The tolerance was fixed
# first and is not changed; the column stays in the tables and the report says it misses.
OUTSIDE_TOLERANCE = ["ED4"]
END = "2011-03-30"
POST1994_START = "1994-09-01"
# Panel name -> (paper's numbers, label for the printed table)
PANELS = {
    "post1994": (pv.TABLE_8_POST1994, "Post-1994 sample"),
    "post1980": (pv.TABLE_8_POST1980, "Post-1980 sample"),
}
ROWS = ["pre-FOMC dummy", "pre-FOMC dummy s.e.", "t-stat", "Const.", "Const. s.e.", "Obs.", "N. of FOMC"]
LAST_THIRD_STARTS_AFTER = 2 / 3  # share of the month after which the next contract is used
# First scheduled meeting whose decision was announced on the day (February 4, 1994).
FIRST_ANNOUNCEMENT = pd.Timestamp("1994-02-04")
# Timing name -> heading used in the printed tables (see the module docstring).
TIMINGS = {
    "before_announcement": "dummy on the last full trading day before the news",
    "announcement_day": "dummy on the scheduled meeting date",
}


def fed_funds_contract_month(dates):
    """First day of the contract month the paper uses on each date.

    The front-month contract in the first two-thirds of the month, the next month's
    contract in the last third (the front contract's rate is then mostly an average of
    days that have already happened, so it barely moves).
    """
    dates = pd.Series(pd.DatetimeIndex(dates))
    front = dates.dt.to_period("M").dt.to_timestamp()
    late = dates.dt.day > LAST_THIRD_STARTS_AFTER * dates.dt.days_in_month
    return front.where(~late, front + pd.DateOffset(months=1))


def fed_funds_changes(panel, rate="rate_settlement"):
    """Daily change in the fed funds futures implied rate, percentage points.

    panel: one row per contract per trading day, with columns date, contract_month (first
    day of the delivery month) and the implied rate (100 - price).
    The change on day t is the rate of day t's contract minus the same contract's rate on
    the previous trading day, so a change never spans two different contracts.
    Returns a DataFrame with columns date and ff, one row per trading day.
    """
    missing = {"date", "contract_month", rate} - set(panel.columns)
    if missing:
        raise ValueError(f"fed funds futures panel is missing columns: {sorted(missing)}")
    rates = panel[["date", "contract_month", rate]].dropna()
    days = pd.DataFrame({"date": pd.DatetimeIndex(rates["date"].unique()).sort_values()})
    days["previous_date"] = days["date"].shift(1)
    days["contract_month"] = fed_funds_contract_month(days["date"]).to_numpy()
    today = days.merge(rates, on=["date", "contract_month"], how="left")
    before = rates.rename(columns={"date": "previous_date", rate: "previous_rate"})
    both = today.merge(before, on=["previous_date", "contract_month"], how="left")
    both["ff"] = both[rate] - both["previous_rate"]
    return both[["date", "ff"]]


def build_changes(clean_other_series, fed_funds_panel=None):
    """One row per trading day with the daily change of every instrument we have."""
    keep = ["date"] + [c for c in COLUMNS.values() if c in clean_other_series.columns]
    changes = clean_other_series[keep]
    if fed_funds_panel is not None:
        changes = changes.merge(fed_funds_changes(fed_funds_panel), on="date", how="left")
    return changes.sort_values("date").reset_index(drop=True)


def pre_fomc_days(fomc_dates, trading_days, timing="before_announcement"):
    """Days on which the pre-FOMC dummy is one, for one instrument.

    trading_days: sorted days on which the instrument has a change.
    "announcement_day": the scheduled meeting dates themselves.
    "before_announcement": the meeting date for meetings before FIRST_ANNOUNCEMENT, and
    the last trading day strictly before the meeting date from then on.
    """
    if timing not in TIMINGS:
        raise ValueError(f"timing must be one of {list(TIMINGS)}")
    fomc_dates = pd.DatetimeIndex(fomc_dates)
    trading_days = pd.DatetimeIndex(trading_days)
    if timing == "announcement_day":
        return fomc_dates
    announced = fomc_dates[fomc_dates >= FIRST_ANNOUNCEMENT]
    position = trading_days.searchsorted(announced, side="left") - 1
    day_before = trading_days[position[position >= 0]]
    return fomc_dates[fomc_dates < FIRST_ANNOUNCEMENT].union(day_before)


def estimate_column(changes, fomc_dates, column, start, end=END, timing="before_announcement"):
    """One column of Table 8: the dummy regression for one instrument in one sample."""
    data = changes.loc[changes[column].notna(), ["date", column]]
    data = data[~data["date"].isin(EXCLUDED_DATES)].sort_values("date")
    # Mark the days on the full history, then cut the sample, so that the first day of
    # the sample can be the day before an announcement.
    marked = pre_fomc_days(fomc_dates, data["date"], timing)
    data = data.assign(pre_fomc=data["date"].isin(marked).astype(float))
    data = data[data["date"].between(start, end)]
    fit = run_dummy_regression(data, column, ["pre_fomc"])
    return {
        "pre-FOMC dummy": float(fit.params["pre_fomc"]),
        "pre-FOMC dummy s.e.": float(fit.bse["pre_fomc"]),
        "t-stat": float(fit.tvalues["pre_fomc"]),
        "Const.": float(fit.params["const"]),
        "Const. s.e.": float(fit.bse["const"]),
        "Obs.": float(fit.nobs),
        "N. of FOMC": float(data["pre_fomc"].sum()),
    }


def available_columns(changes):
    """The paper's column names for which the table of changes has data."""
    return [name for name, column in COLUMNS.items() if column in changes.columns]


def build_table(changes, fomc_dates, panel, timing="before_announcement"):
    """Estimate every available column in one panel ('post1994' or 'post1980')."""
    columns = {}
    for name in available_columns(changes):
        start = POST1994_START if panel == "post1994" else pv.TABLE_8_POST1980_START[name]
        columns[name] = estimate_column(changes, fomc_dates, COLUMNS[name], start, timing=timing)
    return pd.DataFrame(columns).loc[ROWS]


def compare_with_paper(table, paper):
    """Our coefficient, standard error and meeting count next to the paper's."""
    rows = []
    for name in table.columns:
        ours, theirs = table[name], paper[name]
        rows.append(
            {
                "Instrument": name,
                "Coef (ours)": ours["pre-FOMC dummy"], "Coef (paper)": theirs["coef"],
                "s.e. (ours)": ours["pre-FOMC dummy s.e."], "s.e. (paper)": theirs["se"],
                "N FOMC (ours)": int(ours["N. of FOMC"]), "N FOMC (paper)": theirs["n_fomc"],
                "Obs (ours)": int(ours["Obs."]), "Obs (paper)": theirs["obs"],
            }
        )  # fmt: skip
    return pd.DataFrame(rows)


def significance_stars(t_stat):
    """Stars as in the paper: *** 1%, ** 5%, * 10% (two-sided, normal critical values)."""
    size = abs(t_stat)
    return "***" if size > 2.576 else "**" if size > 1.960 else "*" if size > 1.645 else ""


def format_latex(tables, labels):
    """Typeset panels in the paper's layout: coefficient, [standard error], constant, counts.

    tables: dict of panel key -> DataFrame from build_table; labels: panel key -> heading.
    """
    columns = list(next(iter(tables.values())).columns)
    width = len(columns) + 1
    lines = [
        r"\begin{tabular}{l" + "r" * len(columns) + "}",
        r"\toprule",
        " & " + " & ".join(columns) + r" \\",
    ]
    for key, table in tables.items():
        coefs = [
            f"{table.loc['pre-FOMC dummy', c]:.3f}{significance_stars(table.loc['t-stat', c])}"
            for c in columns
        ]
        lines += [
            r"\midrule",
            rf"\multicolumn{{{width}}}{{c}}{{{labels[key]}}} \\",
            "pre-FOMC dummy & " + " & ".join(coefs) + r" \\",
            " & " + " & ".join(f"[{table.loc['pre-FOMC dummy s.e.', c]:.3f}]" for c in columns) + r" \\",
            "Const. & " + " & ".join(f"{table.loc['Const.', c]:.3f}" for c in columns) + r" \\",
            " & " + " & ".join(f"[{table.loc['Const. s.e.', c]:.3f}]" for c in columns) + r" \\",
            "Obs. & " + " & ".join(f"{table.loc['Obs.', c]:,.0f}" for c in columns) + r" \\",
            "No. of FOMC & " + " & ".join(f"{table.loc['N. of FOMC', c]:,.0f}" for c in columns) + r" \\",
        ]
        if key.startswith("post1980"):
            starts = [pd.Timestamp(pv.TABLE_8_POST1980_START[c]).strftime("%Y:%m") for c in columns]
            lines.append("Sample start & " + " & ".join(starts) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def load_fed_funds_panel(data_dir=DATA_DIR):
    """The fed funds futures panel, or None if that part of the pipeline has not run."""
    path = Path(data_dir) / FED_FUNDS_PANEL
    return pd.read_parquet(path) if path.exists() else None


if __name__ == "__main__":
    fed_funds_panel = load_fed_funds_panel()
    if fed_funds_panel is None:
        print(f"{FED_FUNDS_PANEL} not found: the FF column is left out")
    changes = build_changes(pd.read_parquet(DATA_DIR / "clean_other_series.parquet"), fed_funds_panel)
    fomc_dates = load_announcement_dates(start="1980-01-01", end="2011-03-31")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    stacked, comparisons = [], []
    for timing, heading in TIMINGS.items():
        tables = {name: build_table(changes, fomc_dates, name, timing) for name in PANELS}
        labels = {name: f"{label}, {heading}" for name, (_, label) in PANELS.items()}
        suffix = "" if timing == "before_announcement" else f"_{timing}"
        (OUTPUT_DIR / f"table_8{suffix}.tex").write_text(format_latex(tables, labels))
        for name, table in tables.items():
            tidy = table.T.rename_axis("instrument").reset_index()
            stacked.append(tidy.assign(panel=name, timing=timing))
            comparison = compare_with_paper(table, PANELS[name][0])
            # No underscores in text that goes into a LaTeX table
            comparisons.append(comparison.assign(Panel=name, Timing=timing.replace("_", " ")))
            print(name, timing)
            print(table.round(4).to_string())

    pd.concat(stacked, ignore_index=True).to_parquet(DATA_DIR / "table_8.parquet")
    comparison = pd.concat(comparisons, ignore_index=True)
    first = ["Timing", "Panel"]
    comparison = comparison[[*first, *comparison.columns.drop(first)]]
    (OUTPUT_DIR / "table_8_vs_paper.tex").write_text(
        comparison.to_latex(index=False, float_format="%.3f")
    )
    print(comparison.round(4).to_string(index=False))
