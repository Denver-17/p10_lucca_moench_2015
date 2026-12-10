# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # A tour of the pre-FOMC drift project
#
# Lucca and Moench (2015) report that the S&P 500 earns about half a percent, in excess
# of the risk-free rate, in the 24 hours before each scheduled announcement of the
# Federal Open Market Committee (FOMC), and close to nothing on average on all other
# days. This notebook walks through the cleaned data the project builds and the analysis
# the code runs on it. It reads only files that the pipeline has already saved in the
# data directory, so it has to be run after `doit`.
#
# The order follows the data: the FOMC calendar, daily stock returns, intraday returns,
# the other series (interest rates, foreign stock indexes), the release dates of other
# economic news, and then the regressions.

# %%
"""A notebook that tours the cleaned data and the analysis behind the tables.

Kept as a plain Python file in jupytext's percent format. The doit task run_notebook
turns it into a notebook, runs it and saves it in OUTPUT_DIR. It reads only files that
the pipeline has already saved.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from chart_pre_fomc_drift import split_cumulative_returns
from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from fomc_regression import add_event_dummy, run_dummy_regression
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
END_DATE = pd.Timestamp(config("END_DATE"))
PAPER_END = pd.Timestamp(config("REPLICATION_END_DATE"))
pd.set_option("display.float_format", "{:.3f}".format)

# %% [markdown]
# ## 1. The FOMC calendar
#
# The calendar is scraped from the Federal Reserve Board's website. It has one row per
# scheduled meeting. Since 1994 the decision is announced on the last day of the
# meeting, so that day is the announcement day. The days that the paper removes from its
# sample are already left out of this file.

# %%
calendar = pd.read_csv(DATA_DIR / "fomc_scheduled_meetings.csv", parse_dates=["meeting_date"])
calendar.tail()

# %%
samples = {
    "1960 to March 2011": ("1960-01-01", PAPER_END),
    "1980 to March 2011": ("1980-01-01", PAPER_END),
    "September 1994 to March 2011": ("1994-09-01", PAPER_END),
    "April 2011 to the end of our data": ("2011-04-01", END_DATE),
}
pd.Series(
    {name: calendar["meeting_date"].between(*span).sum() for name, span in samples.items()},
    name="scheduled meetings",
).to_frame()

# %% [markdown]
# The number of scheduled meetings per year fell to eight in the early 1980s. The paper
# links the appearance of the drift to this period.

# %%
per_year = calendar.groupby(calendar["meeting_date"].dt.year).size()
ax = per_year.plot(kind="bar", figsize=(11, 3), width=0.8)
ax.set_xticks(range(0, len(per_year), 5))
ax.set_xticklabels(per_year.index[::5], rotation=0)
ax.set_ylabel("Scheduled meetings")
ax.set_title("Scheduled FOMC meetings per year")
plt.show()

# %% [markdown]
# ## 2. Daily S&P 500 returns
#
# `clean_daily_returns` has one row per trading day: the index return with dividends
# (`ret`), without dividends (`retx`), the daily risk-free rate from Ken French's data
# library (`rf`), and the close-to-close log excess return in percent (`rx_close`),
# which is `100 * (log(1 + ret) - log(1 + rf))`.

# %%
daily = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")
print(f"{len(daily):,} trading days, {daily['date'].min().date()} to {daily['date'].max().date()}")
daily.tail()

# %% [markdown]
# The comparison at the heart of the paper, on daily data: the average return on
# scheduled announcement days against the average on all other days. From 1994 the
# close-to-close return on the announcement day contains the 2:15pm statement, so this
# is not yet the paper's 2pm-to-2pm window; that needs the intraday data of the next
# section.

# %%
fomc_dates = load_announcement_dates(start="1960-01-01", end=str(END_DATE.date()))


def fomc_day_comparison(returns, column, start, end):
    """Mean, standard deviation and count of a return on FOMC days and on other days."""
    sample = returns[returns["date"].between(start, end)].dropna(subset=[column])
    sample = sample[~sample["date"].isin(EXCLUDED_DATES)]
    group = sample["date"].isin(fomc_dates).map({True: "FOMC days", False: "other days"})
    return sample.groupby(group)[column].agg(["mean", "std", "count"])


pd.concat(
    {name: fomc_day_comparison(daily, "rx_close", *span) for name, span in samples.items()}
)

# %% [markdown]
# The same comparison as a regression: the return on a constant and a dummy equal to one
# on announcement days. The coefficient on the dummy is the difference between the two
# means above. Standard errors are robust to heteroskedasticity. This is the regression
# behind every table in the project; only the left-hand variable, the sample and the
# definition of the dummy change.

# %%
sample = daily[daily["date"].between("1980-01-01", PAPER_END)].dropna(subset=["rx_close"])
sample = add_event_dummy(sample[~sample["date"].isin(EXCLUDED_DATES)], fomc_dates)
fit = run_dummy_regression(sample, "rx_close", ["pre_fomc"])
pd.DataFrame({"coefficient": fit.params, "robust s.e.": fit.bse, "t-statistic": fit.tvalues})

# %% [markdown]
# What this looks like through time: the sum of the returns earned on announcement days
# only, about eight days a year, next to the sum earned on all other days.

# %%
cumulative = split_cumulative_returns(daily, fomc_dates, end=END_DATE)
ax = cumulative.plot(x="date", y=["fomc_days", "other_days"], figsize=(11, 4))
ax.axvline(PAPER_END, color="gray", linestyle="--")
ax.legend(["Scheduled FOMC announcement days", "All other days"])
ax.set_xlabel("")
ax.set_ylabel("Cumulative log excess return, percent")
ax.set_title("S&P 500 since September 1994 (dashed line: end of the paper's sample)")
plt.show()

# %% [markdown]
# ## 3. Intraday returns
#
# The paper's main window runs from 2pm on the day before the announcement to 2pm on the
# announcement day, so it ends before the decision is known. We build it from one-minute
# prices of the SPY exchange-traded fund (WRDS Daily TAQ) and of E-mini S&P 500 futures
# (Databento). `intraday_window_returns` has one row per trading day and source.

# %%
windows = pd.read_parquet(DATA_DIR / "intraday_window_returns.parquet")
first_days = windows.dropna(subset=["rx_2pm2pm"]).groupby("source")["date"].agg(["min", "max"])
print(first_days)
windows.tail()

# %% [markdown]
# Our intraday data start later than the paper's (see the first date above), so the
# 2pm-to-2pm result can only be checked on the later part of the paper's sample. Split by
# window: the return before the announcement (`rx_2pm2pm`) and the return from 2pm to the
# close, which contains the announcement itself (`r_2pm_close`).

# %%
spy = windows[windows["source"] == "spy"]
span = (spy["date"].min(), PAPER_END)
pd.concat(
    {column: fomc_day_comparison(spy, column, *span) for column in ["rx_2pm2pm", "r_2pm_close"]}
)

# %% [markdown]
# ## 4. Interest rates, volatility and foreign stock indexes
#
# `clean_other_series` holds, for every NYSE trading day, the daily change in Treasury
# yields and in the Eurodollar futures rate (percentage points), the closing VIX, and the
# daily log return of seven foreign stock indexes (percent). These feed Tables 1, 6
# and 8.

# %%
other = pd.read_parquet(DATA_DIR / "clean_other_series.parquet")
coverage = pd.DataFrame(
    {
        "first day": other.set_index("date").apply(lambda column: column.first_valid_index()),
        "last day": other.set_index("date").apply(lambda column: column.last_valid_index()),
        "days with data": other.set_index("date").notna().sum(),
    }
)
coverage.sort_values("first day")

# %% [markdown]
# ## 5. Release dates of other economic news
#
# For the placebo in Table 7 we need the days on which nine other U.S. data releases came
# out. They come from ALFRED, the archive of data vintages at the Federal Reserve Bank of
# St. Louis, except jobless claims (every Thursday) and the ISM index (first business day
# of the month), which follow a calendar rule.

# %%
releases = pd.read_parquet(DATA_DIR / "macro_release_dates.parquet")
in_sample = releases[releases["date"].between("1994-09-01", PAPER_END)]
pd.DataFrame(
    {
        "first release": releases.groupby("event")["date"].min(),
        "releases, Sep 1994 to Mar 2011": in_sample.groupby("event").size(),
    }
)

# %% [markdown]
# ## 6. The saved results
#
# Every table script saves its estimates next to the LaTeX file it writes, so the
# numbers can be inspected directly. Three of them follow.
#
# Table 2 is the main result: each column is the regression above for one return window.

# %%
pd.read_parquet(DATA_DIR / "table_2.parquet")

# %% [markdown]
# Table 7 is the placebo: the S&P 500 return on the trading day before each of nine other
# releases. If stocks rose before any scheduled news, these coefficients would be
# positive too.

# %%
pd.read_parquet(DATA_DIR / "table_7.parquet")

# %% [markdown]
# Table 8 asks the same question of interest rates. We only have daily closing yields, so
# the dummy is on the last full trading day before the news; the `timing` column marks
# the alternative that uses the announcement day itself, which also contains the
# market's reaction to the statement.

# %%
pd.read_parquet(DATA_DIR / "table_8.parquet")

# %% [markdown]
# The report (`reports/report.pdf`) shows every table and figure next to the paper's
# numbers and says where they match and where they do not.
