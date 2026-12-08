"""Update of Tables 7 and 8 through END_DATE (settings.py).

The same functions as the replication, run on the years after the paper's sample
(April 2011 to END_DATE). Nothing here changes the replication tables.

  - Table 7 (update): S&P 500 close-to-close excess returns on the day before each of
    nine U.S. data releases. In the paper this is the placebo: stocks rise before FOMC
    announcements and not before other news.
  - Table 8 (update): daily changes in interest rates around scheduled FOMC meetings,
    for both ways of placing the dummy used in the replication (the day before the
    announcement, and the announcement day).

What differs from the replication, besides the dates
  - ED4 is the fourth Eurodollar futures contract until it stops trading in 2023 and
    the fifth SOFR contract after that (see clean_other_series.py).
  - PPI release dates are those of the finished goods index until it was discontinued
    in January 2016 and those of the all commodities index after that (see
    clean_macro_release_dates.py).
  - The weekly claims and ISM dates follow the usual calendar rule. A release that was
    postponed, for example during a government shutdown, is still dated by the rule.
  - The FF column appears when the fed funds futures panel has been built, as in the
    replication.

Saves table_7_update, table_8_update and table_8_update_announcement_day (.tex in
OUTPUT_DIR, .parquet in DATA_DIR).
"""

from pathlib import Path

import pandas as pd

import table_7_other_news as table_7
import table_8_fixed_income as table_8
from fomc_dates import load_announcement_dates
from settings import config
from update_equity_exhibits import END_DATE, UPDATE_START, save_table

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))


def build_table_7(returns, releases, start=UPDATE_START, end=END_DATE):
    """The pre-news dummy regression for each release and for ALL, from start to end."""
    return table_7.build_table(returns, releases, start, end)


def build_table_8(changes, fomc_dates, timing, start=UPDATE_START, end=END_DATE):
    """The pre-FOMC dummy regression for each instrument we have, from start to end."""
    columns = {
        name: table_8.estimate_column(changes, fomc_dates, table_8.COLUMNS[name], start, end, timing)
        for name in table_8.available_columns(changes)
    }
    return pd.DataFrame(columns).loc[table_8.ROWS]


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Update sample: {UPDATE_START.date()} to {END_DATE.date()}")

    returns = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")
    releases = pd.read_parquet(DATA_DIR / "macro_release_dates.parquet")
    print("Last release date of each kind:")
    print(releases.groupby("event")["date"].max().dt.date.to_string())
    save_table(build_table_7(returns, releases), "table_7_update")

    clean = pd.read_parquet(DATA_DIR / "clean_other_series.parquet")
    changes = table_8.build_changes(clean, table_8.load_fed_funds_panel())
    fomc_dates = load_announcement_dates(start="1960-01-01", end=END_DATE)
    save_table(build_table_8(changes, fomc_dates, "before_announcement"), "table_8_update")
    save_table(
        build_table_8(changes, fomc_dates, "announcement_day"), "table_8_update_announcement_day"
    )
