"""Write every number quoted in the text of the report to one LaTeX file.

The report (reports/report.tex) never types a result by hand. It writes
\\stat{key}, and this script defines each key from the tables the pipeline has
already saved. If a table has not been built yet, its keys are simply not defined
and the report prints ?? in their place, so a missing input is visible.

Sources of the keys:
  - paper-*      numbers printed in Lucca and Moench (2015), from paper_values.py
  - meetings-*   counts of scheduled meetings in the FOMC calendar
  - intraday-*   first day of the intraday SPY returns
  - ppi-*        first year of the PPI release dates
  - f1-*, t2-*, t4-*, t5-*, t6-*, t7-*, t8-*, t12-*   our estimates, from the saved
    figure_1.parquet and table_N.parquet files

Output: OUTPUT_DIR/report_numbers.tex, one line per key: \\statdef{key}{value}.
"""

from pathlib import Path

import pandas as pd

import paper_values as pv
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

EUROPE = ["DAX", "FTSE100", "CAC40", "IBEX", "SMI"]
TREASURIES = ["TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"]


def fmt(value, decimals=2):
    """Format a number for running text, with a proper minus sign and no negative zero."""
    text = f"{abs(float(value)):.{decimals}f}"
    negative = float(value) < 0 and float(text) != 0
    return f"$-${text}" if negative else text


def fmt_count(value):
    """Format a count with a thousands separator."""
    return f"{round(float(value)):,}"


def paper_numbers():
    """Numbers quoted from the paper itself."""
    t2, t1 = pv.TABLE_2, pv.TABLE_1_POST1980
    return {
        "paper-t2-2pm-coef": fmt(t2["2pm-to-2pm (1)"]["coef"]),
        "paper-t2-2pm-meetings": fmt_count(t2["2pm-to-2pm (1)"]["n_fomc"]),
        "paper-t2-close-coef": fmt(t2["close-to-close"]["coef"]),
        "paper-t2-annual-fomc": fmt(t2["2pm-to-2pm (2)"]["annual_fomc"]),
        "paper-t2-annual-other": fmt(t2["2pm-to-2pm (2)"]["annual_non_fomc"]),
        "paper-post1980-pre-mean": fmt(t1["SPX-pre"]["pre"]["mean"]),
        "paper-t7-post1994-all-coef": fmt(pv.TABLE_7_POST1994["ALL"]["coef"]),
        "paper-t7-post1980-all-coef": fmt(pv.TABLE_7_POST1980["ALL"]["coef"]),
        "paper-t7-min-events": fmt_count(
            min(row["n_events"] for row in pv.TABLE_7_POST1994.values())
        ),
        "paper-t8-post1994-3m-coef": fmt(pv.TABLE_8_POST1994["TSY-3M"]["coef"], 3),
        "paper-t8-post1994-ed4-coef": fmt(pv.TABLE_8_POST1994["ED4"]["coef"], 3),
        "tol-t7-floor": fmt(pv.TOLERANCES["table7_coef_floor"]),
        "tol-t8-coef": fmt(pv.TOLERANCES["table8_coef"]),
        "tol-t2-coef": fmt(pv.TOLERANCES["table2_coef"]),
    }


def calendar_numbers(calendar):
    """Counts of scheduled meetings. calendar: DataFrame with a meeting_date column."""
    dates = calendar["meeting_date"]
    samples = {
        "post1994": ("1994-09-01", "2011-03-31"),
        "post1980": ("1980-01-01", "2011-03-31"),
        "post1960": ("1960-01-01", "2011-03-31"),
        "after-paper": ("2011-04-01", str(pd.Timestamp(config("END_DATE")).date())),
    }
    out = {f"meetings-{name}": fmt_count(dates.between(*span).sum()) for name, span in samples.items()}
    out["update-end"] = pd.Timestamp(config("END_DATE")).strftime("%B %Y")
    return out


def release_numbers(releases):
    """First year with a PPI release date. releases: DataFrame with columns date and event."""
    return {"ppi-first-year": str(releases.loc[releases["event"] == "PPI", "date"].min().year)}


def intraday_numbers(windows):
    """First day with an intraday SPY return."""
    spy = windows.loc[windows["source"] == "spy"].dropna(subset=["rx_2pm2pm"])
    return {"intraday-first-month": spy["date"].min().strftime("%B %Y")}


def table_2_numbers(table):
    """table: one column per return window, as saved by table_2_main_regression.py."""
    pre, close, after = table["2pm-to-2pm (1)"], table["close-to-close"], table["2pm-to-close"]
    return {
        "t2-2pm-coef": fmt(pre["coef"]),
        "t2-2pm-se": fmt(pre["se"]),
        "t2-2pm-meetings": fmt_count(pre["N. of FOMC"]),
        "t2-2pm-sharpe": fmt(pre["Sharpe ratio"]),
        "t2-close-coef": fmt(close["coef"]),
        "t2-close-se": fmt(close["se"]),
        "t2-close-meetings": fmt_count(close["N. of FOMC"]),
        "t2-close-annual-fomc": fmt(close["Annual ex-return FOMC"]),
        "t2-close-annual-other": fmt(close["Annual ex-return non-FOMC"]),
        "t2-after-coef": fmt(after["coef"]),
        "t2-after-se": fmt(after["se"]),
    }


def table_4_numbers(table):
    """table: one column per sample, as saved by table_4_alternative_samples.py."""
    out = {}
    for sample in table.columns:
        out[f"t4-{sample}-coef"] = fmt(table.loc["pre-FOMC dummy", sample])
        out[f"t4-{sample}-se"] = fmt(table.loc["pre-FOMC dummy s.e.", sample])
    return out


def table_5_numbers(table):
    """table: rows t+6 ... t-4 and the sums, as saved by table_5_event_window.py."""
    out = {}
    for sample in ("Post-1994", "Post-1980"):
        column, key = f"{sample} coef.", sample.lower().replace("-", "")
        out[f"t5-{key}-pre-coef"] = fmt(table.loc["t+1", column])
        out[f"t5-{key}-sum-before"] = fmt(table.loc["Sum before", column])
        out[f"t5-{key}-sum-before-p"] = fmt(table.loc["Sum before p-value", column])
        out[f"t5-{key}-sum-after"] = fmt(table.loc["Sum after", column])
        out[f"t5-{key}-sum-after-p"] = fmt(table.loc["Sum after p-value", column])
    return out


def table_6_numbers(table):
    """table: the post-1994 panel, one column per index."""
    coefs = table.loc["pre-FOMC dummy"]
    return {
        "t6-europe-min": fmt(coefs[EUROPE].min()),
        "t6-europe-max": fmt(coefs[EUROPE].max()),
        "t6-tsx-coef": fmt(coefs["TSX"]),
        "t6-nikkei-coef": fmt(coefs["NKY"]),
        "t6-nikkei-se": fmt(table.loc["pre-FOMC dummy s.e.", "NKY"]),
    }


def table_7_numbers(table):
    """table: one row per release and panel, as saved by table_7_other_news.py."""
    out = {}
    for panel, rows in table.groupby("panel"):
        rows = rows.set_index("release")
        single = rows.drop(index="ALL")
        positive = int((rows["t-stat"] > 1.96).sum())
        out[f"t7-{panel}-all-coef"] = fmt(rows.loc["ALL", "Pre-news dummy"])
        out[f"t7-{panel}-all-se"] = fmt(rows.loc["ALL", "s.e."])
        out[f"t7-{panel}-all-events"] = fmt_count(rows.loc["ALL", "No. of events"])
        out[f"t7-{panel}-min-coef"] = fmt(single["Pre-news dummy"].min())
        out[f"t7-{panel}-max-coef"] = fmt(single["Pre-news dummy"].max())
        out[f"t7-{panel}-max-t"] = fmt(rows["t-stat"].max())
        out[f"t7-{panel}-positive"] = "none" if positive == 0 else str(positive)
    return out


def table_8_numbers(table):
    """table: one row per instrument, panel and timing, as saved by table_8_fixed_income.py."""
    out = {}
    for (timing, panel), rows in table.groupby(["timing", "panel"]):
        rows = rows.set_index("instrument")
        key = f"t8-{timing.replace('_', '-')}-{panel}"
        yields = rows.loc[rows.index.intersection(TREASURIES)]
        out[f"{key}-min-coef"] = fmt(yields["pre-FOMC dummy"].min(), 3)
        out[f"{key}-max-coef"] = fmt(yields["pre-FOMC dummy"].max(), 3)
        out[f"{key}-max-abs-t"] = fmt(yields["t-stat"].abs().max())
        out[f"{key}-3m-coef"] = fmt(rows.loc["TSY-3M", "pre-FOMC dummy"], 3)
        out[f"{key}-3m-t"] = fmt(rows.loc["TSY-3M", "t-stat"])
        if "ED4" in rows.index:
            out[f"{key}-ed4-coef"] = fmt(rows.loc["ED4", "pre-FOMC dummy"], 3)
            out[f"{key}-ed4-se"] = fmt(rows.loc["ED4", "pre-FOMC dummy s.e."], 3)
    return out


def table_12_numbers(table):
    """table: rows (panel, statistic), one column per end year."""
    out = {}
    for panel, key in [("Five years rolling", "roll5"), ("Ten years exponential", "exp10")]:
        for year in ("1990", "2000", "2010"):
            out[f"t12-{key}-{year}-coef"] = fmt(table.loc[(panel, "pre-FOMC dummy"), year])
            out[f"t12-{key}-{year}-t"] = fmt(table.loc[(panel, "t-stat"), year], 1)
    return out


def figure_1_numbers(paths):
    """paths: mean cumulative return per minute of the three-day window (figure_1.parquet)."""
    two_pm = 391 + 269  # the 13:59 bar of the second day, as in figure_1_cumulative_returns.py
    return {
        "f1-fomc-at-2pm": fmt(paths["fomc_mean"].iloc[two_pm]),
        "f1-other-at-2pm": fmt(paths["other_mean"].iloc[two_pm]),
        "f1-fomc-at-end": fmt(paths["fomc_mean"].iloc[-1]),
    }


# File in DATA_DIR -> function that turns it into keys. Missing files are skipped.
SOURCES = {
    "macro_release_dates.parquet": release_numbers,
    "intraday_window_returns.parquet": intraday_numbers,
    "figure_1.parquet": figure_1_numbers,
    "table_2.parquet": table_2_numbers,
    "table_4.parquet": table_4_numbers,
    "table_5.parquet": table_5_numbers,
    "table_6_post1994.parquet": table_6_numbers,
    "table_7.parquet": table_7_numbers,
    "table_8.parquet": table_8_numbers,
    "table_12.parquet": table_12_numbers,
}
CALENDAR_FILE = "fomc_scheduled_meetings.csv"


def collect_numbers(data_dir=DATA_DIR):
    """Every key that can be computed from the files present in data_dir."""
    data_dir = Path(data_dir)
    numbers = paper_numbers()
    if (data_dir / CALENDAR_FILE).exists():
        calendar = pd.read_csv(data_dir / CALENDAR_FILE, parse_dates=["meeting_date"])
        numbers.update(calendar_numbers(calendar))
    for file, build in SOURCES.items():
        if (data_dir / file).exists():
            numbers.update(build(pd.read_parquet(data_dir / file)))
        else:
            print(f"{file} not found: its numbers are left undefined")
    return numbers


def format_latex(numbers):
    """One \\statdef line per key, sorted so the file is the same on every run."""
    lines = ["% Generated by src/report_numbers.py. Do not edit by hand."]
    lines += [f"\\statdef{{{key}}}{{{value}}}" for key, value in sorted(numbers.items())]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    numbers = collect_numbers()
    (OUTPUT_DIR / "report_numbers.tex").write_text(format_latex(numbers))
    print(f"Wrote {len(numbers)} numbers to {OUTPUT_DIR / 'report_numbers.tex'}")
