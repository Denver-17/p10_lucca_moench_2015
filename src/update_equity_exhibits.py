"""Update of Figure 1 and Tables 4, 5 and 12 through END_DATE (settings.py).

The paper's sample ends in March 2011 (REPLICATION_END_DATE). This script runs the
same code as the replication on the years since then and asks one question: is the
pre-FOMC drift still there after the paper's sample? Nothing here changes the
replication exhibits; it only calls their functions with later dates.

What is estimated
  - Table 4 (update): the pre-FOMC dummy regression on five samples. The two that
    answer the question are measured the same way, on 2pm-to-2pm SPY returns:
    the part of the paper's sample we have intraday data for (September 2003 to
    March 2011) and the years after it (April 2011 to END_DATE).
  - Table 5 (update): returns in the days before and after the pre-FOMC window,
    after the paper's sample and for 1980 to END_DATE.
  - Table 12 (update): the rolling and exponentially weighted regressions, with
    samples ending at the first meeting of 2010, 2015, 2020 and 2025.
  - Figure 1 (update): average cumulative SPY returns around announcements.

Two choices that the paper did not have to make
  - After March 2011 statements are not always released at 2:15pm. The pre-FOMC
    window ends 15 minutes before the release time in force (see
    clean_intraday_prices.py), so "2pm-to-2pm" means 1:45pm-to-1:45pm from March 2013.
  - The figure plots clock time, so it needs one release time. It uses the meetings
    with a 2:00pm release, which is every scheduled meeting from March 2013 on. The
    scheduled meetings of April 2011 to January 2013 (released at 12:30pm or 2:15pm)
    are in the tables but not in the figure.

Changing END_DATE in settings.py changes the last day of every sample here and the
column labels, and nothing in the replication.

Saves table_4_update, table_5_update and table_12_update (.tex in OUTPUT_DIR,
.parquet in DATA_DIR), figure_1_update (.png and .pdf in OUTPUT_DIR, .parquet in
DATA_DIR) and update_meetings.parquet (the meetings of the update sample with their
pre-FOMC return).
"""

from pathlib import Path

import pandas as pd

import figure_1_cumulative_returns as figure_1
import table_5_event_window as table_5
import table_12_out_of_sample as table_12
from clean_intraday_prices import TWO_PM_CUTOFF, load_release_times
from fomc_dates import load_announcement_dates
from fomc_regression import format_table
from settings import config
from table_4_alternative_samples import build_return_series, estimate_sample

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))
PAPER_END = pd.Timestamp(config("REPLICATION_END_DATE"))
END_DATE = pd.Timestamp(config("END_DATE"))
UPDATE_START = PAPER_END + pd.Timedelta(days=1)

TABLE_12_END_YEARS = [2010, 2015, 2020, 2025]


def label(start, end):
    """Column label for a sample, such as 2011-2026."""
    return f"{pd.Timestamp(start).year}-{pd.Timestamp(end).year}"


def table_4_samples(first_intraday_day, paper_end=PAPER_END, end_date=END_DATE):
    """Sample name -> (first day, last day) for the update of Table 4."""
    update_start = paper_end + pd.Timedelta(days=1)
    samples = [
        (first_intraday_day, paper_end),  # the paper's sample, where we have intraday data
        (update_start, end_date),  # after the paper's sample
        (first_intraday_day, end_date),
        ("1980-01-01", end_date),
        ("1960-01-01", end_date),
    ]
    return {label(start, end): (start, end) for start, end in samples}


def build_table_4(returns, fomc_dates, first_intraday_day):
    """The pre-FOMC dummy regression on each update sample, one column per sample."""
    columns = {
        name: estimate_sample(returns, fomc_dates, start, end)
        for name, (start, end) in table_4_samples(first_intraday_day).items()
    }
    return pd.DataFrame(columns)


def build_table_5():
    """The event-window regression after the paper's sample and for 1980 to END_DATE."""
    samples = {
        label(UPDATE_START, END_DATE): (UPDATE_START, END_DATE),
        label("1980-01-01", END_DATE): ("1980-01-01", END_DATE),
    }
    return table_5.build_table(samples=samples, last_day=END_DATE)


def build_table_12():
    """The real-time regressions with samples ending in 2010, 2015, 2020 and 2025."""
    end_years = [year for year in TABLE_12_END_YEARS if year <= END_DATE.year]
    return table_12.build_table(end_years=end_years, last_day=END_DATE)


def meetings_at_2pm(release_times, start=UPDATE_START, end=END_DATE):
    """Scheduled meetings between start and end whose statement is released at 2:00pm."""
    at_2pm = release_times[release_times.dt.time == TWO_PM_CUTOFF]
    return at_2pm.index[(at_2pm.index >= start) & (at_2pm.index <= end)]


def build_figure_1(all_meetings):
    """Draw the update of Figure 1 and return the numbers printed below."""
    meetings = meetings_at_2pm(load_release_times())
    start, end = meetings.min() - pd.Timedelta(days=7), END_DATE
    fomc, other, n_fomc, n_other = figure_1.average_paths(start, end, meetings, all_meetings)
    title = (
        "SPY cumulative returns around FOMC announcements, "
        f"{meetings.min():%b %Y} to {meetings.max():%b %Y}"
    )
    announcement_minute = 2 * figure_1.MINUTES_PER_DAY - 121  # 2:00pm on the middle day
    figure_1.plot_figure(
        fomc, other, n_fomc, n_other, OUTPUT_DIR / "figure_1_update",
        announcement_minute=announcement_minute, announcement_label="2:00pm", title=title,
    )  # fmt: skip
    figure_1.save_paths(fomc, other, DATA_DIR / "figure_1_update.parquet")
    window_end = announcement_minute - 16  # the 13:44 bar, the last one before 1:45pm
    return n_fomc, n_other, fomc[0][window_end], fomc[0][-1], other[0][-1]


COUNT_ROWS = ("Obs.", "N. of FOMC", "No. of events")


def save_table(table, name, decimals=3):
    """Save a table as .parquet and .tex and print it."""
    table.to_parquet(DATA_DIR / f"{name}.parquet")
    printed = format_table(table, decimals=decimals, count_rows=COUNT_ROWS)
    (OUTPUT_DIR / f"{name}.tex").write_text(printed.to_latex())
    print(f"\n{name}")
    print(printed.to_string())


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    returns = build_return_series()
    fomc_dates = load_announcement_dates(start="1960-01-01", end=END_DATE)
    first_intraday_day = table_5.first_intraday_day()

    update_meetings = fomc_dates[fomc_dates >= UPDATE_START]
    meeting_returns = returns[returns["date"].isin(update_meetings)]
    meeting_returns.to_parquet(DATA_DIR / "update_meetings.parquet")
    print(f"Update sample: {UPDATE_START.date()} to {END_DATE.date()}")
    print("Scheduled meetings per year:")
    print(pd.Series(update_meetings.year).value_counts().sort_index().to_string())
    missing = sorted(set(update_meetings) - set(meeting_returns.dropna()["date"]))
    print("Meetings with no return:", [day.strftime("%Y-%m-%d") for day in missing] or "none")
    print("Largest and smallest pre-FOMC returns:")
    print(meeting_returns.set_index("date")["rx"].sort_values().iloc[[0, 1, -2, -1]].round(2).to_string())

    save_table(build_table_4(returns, fomc_dates, first_intraday_day), "table_4_update")
    save_table(build_table_5(), "table_5_update")
    save_table(build_table_12(), "table_12_update", decimals=2)

    n_fomc, n_other, at_window_end, fomc_close, other_close = build_figure_1(fomc_dates)
    print("\nfigure_1_update")
    print("FOMC windows:", n_fomc, " other windows:", n_other)
    print("FOMC path at 1:45pm on announcement day:", round(at_window_end, 3))
    print("FOMC path at final close:", round(fomc_close, 3))
    print("Other path at final close:", round(other_close, 3))
