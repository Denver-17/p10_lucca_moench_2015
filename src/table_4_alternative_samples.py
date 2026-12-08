"""Table 4 of Lucca and Moench (2015): pre-FOMC returns in alternative samples.

For each sample we regress the daily S&P 500 excess return (in percent) on a
constant and a pre-FOMC dummy, with Huber-White standard errors.

Dependent variable:
  - before September 1994: close-to-close excess return of the S&P 500 (CRSP),
    and the dummy is one on the day of a scheduled FOMC meeting;
  - from September 2003: 2pm-to-2pm excess return of SPY (TAQ), and the dummy
    is one on the day of a scheduled FOMC announcement.
The paper uses the 2pm-to-2pm return from September 1994. We have no intraday
prices before September 2003, so from September 1994 to September 2003 we use
the close-to-close return instead. The 1960-1979 and 1980-1993 columns are not
affected by this and are directly comparable with the paper.

Why the columns that include 1994 to 2003 come out below the paper's. Relative to
the 2pm-to-2pm window, the close-to-close return on the announcement day
  - leaves out 2pm to 4pm on the day before, which is part of the drift, and
  - adds 2:15pm to 4pm after the statement, the market's reaction to the decision,
    which is close to zero on average but very noisy.

A scheduled meeting only enters the regression if there is a return on that day.
The FOMC met on November 2, 1965, an Election Day on which the NYSE was closed, so
that meeting has no return and drops out (523 meetings in 1960-2011, not 524).
Any meeting that drops out for this reason is printed when the script runs.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from fomc_regression import (
    add_event_dummy,
    annualized_sharpe,
    format_table,
    run_dummy_regression,
)
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

# Sample name -> (first day, last day), as in the bottom row of the paper's table
SAMPLES = {
    "1960-2011": ("1960-01-01", "2011-03-31"),
    "1960-1979": ("1960-01-01", "1979-12-31"),
    "1980-1993": ("1980-01-01", "1993-12-31"),
    "1980-2011": ("1980-01-01", "2011-03-31"),
}


def build_return_series():
    """One row per trading day with the excess return used in Table 4 (column rx)."""
    daily = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")[["date", "rx_close"]]
    windows = pd.read_parquet(DATA_DIR / "intraday_window_returns.parquet")
    spy = windows.loc[windows["source"] == "spy", ["date", "rx_2pm2pm"]].dropna()

    df = daily.merge(spy, on="date", how="left")
    has_intraday = df["date"] >= spy["date"].min()
    df["rx"] = np.where(has_intraday, df["rx_2pm2pm"], df["rx_close"])
    return df[["date", "rx"]]


def estimate_sample(returns, fomc_dates, start, end):
    """Run the dummy regression on one sample and return the rows of the table."""
    sample = returns[returns["date"].between(start, end)]
    sample = sample[~sample["date"].isin(EXCLUDED_DATES)].dropna(subset=["rx"])
    sample = add_event_dummy(sample, fomc_dates, name="pre_fomc")
    fit = run_dummy_regression(sample, "rx", ["pre_fomc"])

    fomc = sample.loc[sample["pre_fomc"] == 1, "rx"]
    other = sample.loc[sample["pre_fomc"] == 0, "rx"]
    years = (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25
    return {
        "pre-FOMC dummy": fit.params["pre_fomc"],
        "pre-FOMC dummy s.e.": fit.bse["pre_fomc"],
        "Const.": fit.params["const"],
        "Const. s.e.": fit.bse["const"],
        "Annual ex-return FOMC": fomc.sum() / years,
        "Annual ex-return non-FOMC": other.sum() / years,
        "Sharpe ratio": annualized_sharpe(fomc, events_per_year=len(fomc) / years),
        "Obs.": int(fit.nobs),
        "N. of FOMC": len(fomc),
    }


def meetings_without_return(returns, fomc_dates, start, end):
    """Scheduled meetings in a sample that have no return (the market was closed)."""
    days_with_return = set(returns.dropna(subset=["rx"])["date"])
    in_sample = fomc_dates[(fomc_dates >= start) & (fomc_dates <= end)]
    return [day for day in in_sample if day not in days_with_return]


def build_table():
    """Estimate every sample and return one column per sample."""
    returns = build_return_series()
    fomc_dates = load_announcement_dates(start="1960-01-01", end="2011-03-31")
    columns = {
        name: estimate_sample(returns, fomc_dates, start, end)
        for name, (start, end) in SAMPLES.items()
    }
    return pd.DataFrame(columns)


if __name__ == "__main__":
    table = build_table()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table.to_parquet(DATA_DIR / "table_4.parquet")
    printed = format_table(table)
    (OUTPUT_DIR / "table_4.tex").write_text(printed.to_latex())
    print(printed.to_string())

    start, end = SAMPLES["1960-2011"]
    all_meetings = load_announcement_dates(start=start, end=end)
    dropped = meetings_without_return(build_return_series(), all_meetings, start, end)
    days = ", ".join(day.strftime("%Y-%m-%d") for day in dropped) or "none"
    print(f"Scheduled meetings with no return (market closed): {days}")
