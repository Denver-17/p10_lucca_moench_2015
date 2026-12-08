"""Table 2 of Lucca and Moench (2015): daily S&P 500 returns around scheduled FOMC announcements.

Six columns, one per return window. Each is a regression with Huber-White standard
errors of a log excess return (percent) on the FOMC dummy for that window:

  (1) 2pm(t-1) to 2pm(t), announcement windows only: the pre-FOMC dummy equals the mean.
  (2) 2pm(t-1) to 2pm(t), all days: pre-FOMC dummy and a constant.
  (3) 2pm(t) to close(t), announcement windows only: the FOMC dummy equals the mean.
  (4) close(t-1) to close(t), all days: FOMC dummy and a constant.
  (5) close(t-1) to 2pm(t), announcement windows only.
  (6) close(t-2) to 2pm(t), announcement windows only.

The announcement is on date t in every column, so both dummies are one on the
announcement date; the pre-FOMC dummy applies to windows that end at 2pm that day,
the FOMC dummy to windows that contain the announcement itself.

Annualization follows the paper (footnote 13 and the numbers in its table): the
annual excess return in announcement windows is 8 x the mean, the annual excess return
on other days is 252 x the mean, and the Sharpe ratio is sqrt(8) x mean / sd.

Our intraday SPY prices start in September 2003, so columns (1), (2), (3), (5) and (6)
are estimated on September 2003 to March 2011 (about 61 announcements), not on the
paper's September 1994 to March 2011 (131). Only column (4), which uses daily CRSP
returns, covers the paper's full sample and can be compared with it. The 2pm-to-close
return is a price return: the risk-free return over two hours is taken as zero.
Saves DATA_DIR/table_2.parquet and OUTPUT_DIR/table_2.tex.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from fomc_regression import add_event_dummy, annualized_sharpe, run_dummy_regression
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

PAPER_SAMPLE = ("1994-09-01", "2011-03-31")
INTRADAY_SAMPLE = ("2003-09-01", "2011-03-31")
MEETINGS_PER_YEAR = 8
TRADING_DAYS_PER_YEAR = 252

# column name -> (return column, dummy name, all days or announcement windows only, sample,
# whether to drop the days the paper excludes from its intraday samples). The close-to-close
# column keeps every day: the paper's N of 4175 days and 132 meetings is every NYSE day.
COLUMNS = {
    "2pm-to-2pm (1)": ("rx_2pm2pm", "pre_fomc", False, INTRADAY_SAMPLE, True),
    "2pm-to-2pm (2)": ("rx_2pm2pm", "pre_fomc", True, INTRADAY_SAMPLE, True),
    "2pm-to-close": ("r_2pm_close", "fomc", False, INTRADAY_SAMPLE, True),
    "close-to-close": ("rx_close", "fomc", True, PAPER_SAMPLE, False),
    "close-to-2pm": ("rx_close_2pm", "pre_fomc", False, INTRADAY_SAMPLE, True),
    "close(t-2)-to-2pm": ("rx_close2_2pm", "pre_fomc", False, INTRADAY_SAMPLE, True),
}


def build_return_table():
    """One row per trading day with every return used in Table 2 (percent)."""
    daily = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")[["date", "rx_close"]]
    windows = pd.read_parquet(DATA_DIR / "intraday_window_returns.parquet")
    spy = windows[windows["source"] == "spy"].drop(columns="source")
    keep = ["date", "rx_2pm2pm", "r_2pm_close", "rx_close_2pm", "rx_close2_2pm"]
    return daily.merge(spy[keep], on="date", how="left")


def mean_with_robust_se(values):
    """Mean of a series and its Huber-White standard error (regression on a constant)."""
    fit = sm.OLS(values.to_numpy(), np.ones(len(values))).fit(cov_type="HC1")
    return float(fit.params[0]), float(fit.bse[0])


def estimate_column(returns, fomc_dates, y, dummy, all_days, sample, exclude):
    """Estimate one column of Table 2 and return its rows as a dict."""
    data = returns[returns["date"].between(*sample)]
    if exclude:
        data = data[~data["date"].isin(EXCLUDED_DATES)]
    data = data.dropna(subset=[y])
    data = add_event_dummy(data, fomc_dates, name=dummy)
    announcement = data.loc[data[dummy] == 1, y]
    other = data.loc[data[dummy] == 0, y]
    column = {
        "Obs.": len(data) if all_days else len(announcement),
        "N. of FOMC": len(announcement),
        "Sharpe ratio": annualized_sharpe(announcement, events_per_year=MEETINGS_PER_YEAR),
    }
    if all_days:
        fit = run_dummy_regression(data, y, [dummy])
        column.update(
            {
                "coef": float(fit.params[dummy]),
                "se": float(fit.bse[dummy]),
                "Const.": float(fit.params["const"]),
                "Const. s.e.": float(fit.bse["const"]),
                "Annual ex-return FOMC": MEETINGS_PER_YEAR * float(announcement.mean()),
                "Annual ex-return non-FOMC": TRADING_DAYS_PER_YEAR * float(other.mean()),
            }
        )
    else:
        column["coef"], column["se"] = mean_with_robust_se(announcement)
    return column


def build_table():
    """Estimate all six columns; returns a DataFrame with one column per window."""
    returns = build_return_table()
    fomc_dates = load_announcement_dates(start=PAPER_SAMPLE[0], end=PAPER_SAMPLE[1])
    return pd.DataFrame(
        {name: estimate_column(returns, fomc_dates, *spec) for name, spec in COLUMNS.items()}
    ).astype(float)


def compare_with_paper(table, paper):
    """Our dummy coefficient, Sharpe ratio and counts next to the paper's, per column."""
    rows = []
    for name in table.columns:
        ours, theirs = table[name], paper[name]
        rows.append(
            {
                "Column": name,
                "Coef (ours)": ours["coef"],
                "Coef (paper)": theirs["coef"],
                "Sharpe (ours)": ours["Sharpe ratio"],
                "Sharpe (paper)": theirs["sharpe"],
                "Obs (ours)": ours["Obs."],
                "Obs (paper)": theirs["obs"],
                "N FOMC (ours)": ours["N. of FOMC"],
                "N FOMC (paper)": theirs["n_fomc"],
                "Same sample as paper": name == "close-to-close",
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import paper_values as pv

    table = build_table()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table.to_parquet(DATA_DIR / "table_2.parquet")
    (OUTPUT_DIR / "table_2.tex").write_text(table.to_latex(float_format="%.3f"))
    comparison = compare_with_paper(table, pv.TABLE_2)
    (OUTPUT_DIR / "table_2_vs_paper.tex").write_text(
        comparison.to_latex(index=False, float_format="%.3f")
    )
    print(table.to_string())
    print(comparison.to_string(index=False))
