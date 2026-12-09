"""Table 5 of Lucca and Moench (2015): returns before, at and after FOMC news.

We regress the daily S&P 500 excess return (in percent) on a constant and
eleven dummies, one for each trading session from five days before the
pre-FOMC window to five days after it. Only the pre-FOMC dummy (row "t+1")
should be significant: the drift is not preceded or followed by a reversal.

Row labels follow the paper: "FOMC news at t+i" is the i-th session before the
news, so "t+1" is the pre-FOMC window itself and "t" is the session in which
the news comes out.

Samples:
  - Post-1994: the paper uses September 1994 to March 2011. We have intraday
    prices only from September 2003, so this column starts there (61 meetings).
  - Post-1980: January 1980 to March 2011, with the same dependent variable as
    Table 4 (close-to-close before September 2003, 2pm-to-2pm afterwards).
"""

from pathlib import Path

import numpy as np
import pandas as pd

from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from fomc_regression import add_event_dummy, format_table, run_dummy_regression
from settings import config
from table_4_alternative_samples import build_return_series

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

SAMPLE_END = "2011-03-31"

# Row label -> how many sessions before the pre-FOMC day the dummy is one
# (0 is the pre-FOMC day itself, negative numbers are sessions after it).
ROW_SHIFTS = {
    "t+6": 5,
    "t+5": 4,
    "t+4": 3,
    "t+3": 2,
    "t+2": 1,
    "t+1": 0,
    "t": -1,
    "t-1": -2,
    "t-2": -3,
    "t-3": -4,
    "t-4": -5,
}
ROWS_BEFORE = ["t+6", "t+5", "t+4", "t+3", "t+2"]
ROWS_AFTER = ["t", "t-1", "t-2", "t-3", "t-4"]


def first_intraday_day():
    """First day for which we have a 2pm-to-2pm SPY excess return."""
    windows = pd.read_parquet(DATA_DIR / "intraday_window_returns.parquet")
    spy = windows.loc[windows["source"] == "spy", ["date", "rx_2pm2pm"]].dropna()
    return spy["date"].min()


def estimate_event_window(returns, fomc_dates, start, end):
    """Regress returns on the eleven event-window dummies for one sample."""
    sample = returns[returns["date"].between(start, end)]
    sample = sample[~sample["date"].isin(EXCLUDED_DATES)].dropna(subset=["rx"])
    for label, shift in ROW_SHIFTS.items():
        sample = add_event_dummy(sample, fomc_dates, name=label, shift=shift)
    fit = run_dummy_regression(sample, "rx", list(ROW_SHIFTS))
    n_fomc = int(sample["t+1"].sum())
    return fit, n_fomc


def sum_of_coefficients(fit, rows):
    """Sum of the coefficients on the given dummies and its p-value."""
    contrast = np.array([1.0 if name in rows else 0.0 for name in fit.params.index])
    test = fit.t_test(contrast)
    return float(np.squeeze(test.effect)), float(np.squeeze(test.pvalue))


def build_table(samples=None, last_day=SAMPLE_END):
    """Estimate each sample and return the table (coefficient and s.e. columns).

    samples: column name -> (first day, last day). The default is the paper's two samples.
    """
    returns = build_return_series()
    fomc_dates = load_announcement_dates(start="1979-01-01", end=last_day)
    if samples is None:
        samples = {
            "Post-1994": (first_intraday_day(), SAMPLE_END),
            "Post-1980": ("1980-01-01", SAMPLE_END),
        }

    table = pd.DataFrame()
    for name, (start, end) in samples.items():
        fit, n_fomc = estimate_event_window(returns, fomc_dates, start, end)
        for row in ROW_SHIFTS:
            table.loc[row, f"{name} coef."] = fit.params[row]
            table.loc[row, f"{name} s.e."] = fit.bse[row]
        for label, rows in [("Sum before", ROWS_BEFORE), ("Sum after", ROWS_AFTER)]:
            total, p_value = sum_of_coefficients(fit, rows)
            table.loc[label, f"{name} coef."] = total
            table.loc[f"{label} p-value", f"{name} coef."] = p_value
        table.loc["Obs.", f"{name} coef."] = int(fit.nobs)
        table.loc["N. of FOMC", f"{name} coef."] = n_fomc
    return table


if __name__ == "__main__":
    table = build_table()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table.to_parquet(DATA_DIR / "table_5.parquet")
    printed = format_table(table)
    (OUTPUT_DIR / "table_5.tex").write_text(printed.to_latex())
    print(printed.to_string())
