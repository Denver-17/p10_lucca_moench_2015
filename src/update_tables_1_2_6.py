"""Update of Tables 1, 2 and 6 through END_DATE (settings.py).

The same functions as the replication, run on the years after the paper's sample
(April 2011 to END_DATE). Nothing here changes the replication tables.

  - Table 2 (update): the six return-window regressions. Our intraday prices cover
    this whole sample, so all six columns are on the same days, which the
    replication could not do before September 2003.
  - Table 6 (update): the pre-FOMC dummy regression for the seven international
    stock indexes.
  - Table 1 (update): summary statistics on pre-FOMC days and on all other days.

What differs from the replication, besides the dates
  - The pre-FOMC window ends 15 minutes before the release time in force, so the
    columns named "2pm" end at 1:45pm from March 2013 (see clean_intraday_prices.py).
  - ED4 is the fourth Eurodollar futures contract until it stops trading in 2023 and
    the fifth SOFR contract after that (see clean_other_series.py).
  - No day is excluded: the days the paper drops are all before 2011.
  - The interest rate rows are close-to-close changes on the announcement day, as in
    the replication. They contain the announcement itself, so they are not
    pre-announcement changes.

The Nikkei has no pre-FOMC return in the paper and a large one in the update. Because
that is unexpected, nikkei_checks reports three things about it: the mean without the
largest and smallest returns, the share of meetings with a positive return, and the
mean in each quarter of the sample.

Saves table_1_update, table_2_update and table_6_update (.tex in OUTPUT_DIR,
.parquet in DATA_DIR) and table_6_update_nikkei.parquet.
"""

from pathlib import Path

import pandas as pd

import table_1_summary_stats as table_1
import table_2_main_regression as table_2
import table_6_international as table_6
from fomc_dates import load_announcement_dates
from settings import config
from update_equity_exhibits import END_DATE, UPDATE_START, save_table

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))


def build_table_2(returns, fomc_dates, start=UPDATE_START, end=END_DATE):
    """The six columns of Table 2, every one on the sample from start to end."""
    columns = {
        name: table_2.estimate_column(returns, fomc_dates, y, dummy, all_days, (start, end), False)
        for name, (y, dummy, all_days, _, _) in table_2.COLUMNS.items()
    }
    return pd.DataFrame(columns).astype(float)


def build_table_6(clean, fomc_dates, start=UPDATE_START, end=END_DATE):
    """The pre-FOMC dummy regression for each international index from start to end."""
    columns = {
        name: table_6.estimate_index(clean, fomc_dates, column, start, end)
        for name, column in table_6.INDEX_COLUMNS.items()
    }
    return pd.DataFrame(columns)


TRIMMED_EACH_SIDE = 5
NIKKEI_BLOCKS = 4


def nikkei_checks(clean, fomc_dates, start=UPDATE_START, end=END_DATE):
    """Is the Nikkei's mean return on meeting days driven by a few meetings or one period?

    Returns a one-row DataFrame: the mean, the mean without the TRIMMED_EACH_SIDE largest
    and smallest returns, the share of meetings with a positive return, and how many of
    NIKKEI_BLOCKS equal-sized consecutive groups of meetings have a positive mean.
    """
    sample = clean.loc[clean["date"].between(start, end), ["date", "nikkei"]].dropna()
    returns = sample.loc[sample["date"].isin(fomc_dates), "nikkei"].reset_index(drop=True)
    trimmed = returns.sort_values().iloc[TRIMMED_EACH_SIDE:-TRIMMED_EACH_SIDE]
    block = returns.index * NIKKEI_BLOCKS // len(returns)
    return pd.DataFrame(
        {
            "meetings": [float(len(returns))],
            "mean": [returns.mean()],
            "trimmed mean": [trimmed.mean()],
            "share positive": [(returns > 0).mean()],
            "blocks": [float(NIKKEI_BLOCKS)],
            "blocks with positive mean": [float((returns.groupby(block).mean() > 0).sum())],
        }
    )


def build_table_1(panel, fomc_dates, start=UPDATE_START, end=END_DATE):
    """Summary statistics of every series of Table 1 from start to end, one row per series."""
    result = {}
    for row, (column, _) in table_1.POST1994_ROWS.items():
        stats = table_1.summarize_row(panel, fomc_dates, column, start, exclude=False, end=end)
        result[row] = {
            f"{group} {stat}": stats[group][stat] for group in ("pre", "other") for stat in stats[group]
        }
    return pd.DataFrame(result).T


def save_table_1(table, name="table_1_update"):
    """Save Table 1 (one row per series), with the two counts as whole numbers."""
    table.to_parquet(DATA_DIR / f"{name}.parquet")
    printed = table.astype({"pre n": int, "other n": int})
    (OUTPUT_DIR / f"{name}.tex").write_text(printed.to_latex(float_format="%.3f"))
    print(f"\n{name}")
    print(printed.round(3).to_string())


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fomc_dates = load_announcement_dates(start=UPDATE_START, end=END_DATE)
    print(f"Update sample: {UPDATE_START.date()} to {END_DATE.date()}, {len(fomc_dates)} meetings")

    save_table(build_table_2(table_2.build_return_table(), fomc_dates), "table_2_update")
    clean = pd.read_parquet(DATA_DIR / "clean_other_series.parquet")
    save_table(build_table_6(clean, fomc_dates), "table_6_update")
    checks = nikkei_checks(clean, fomc_dates)
    checks.to_parquet(DATA_DIR / "table_6_update_nikkei.parquet")
    print("\nNikkei checks")
    print(checks.round(3).T.to_string(header=False))
    save_table_1(build_table_1(table_1.build_panel(), fomc_dates))
