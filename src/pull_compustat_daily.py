"""Pull daily S&P 500 index levels and SPY prices from Compustat (WRDS).

CRSP's daily files are updated once a year, so they stop before the end of our
sample. Compustat is updated daily. This pull is used only for the days after
CRSP ends (see clean_daily_returns.py); the years that overlap with CRSP are
pulled as well, so that the two sources can be checked against each other.

- S&P 500 (comp.idx_daily, gvkeyx 000003): the index level (prccd) and the
  total return index level, which includes dividends (prccddiv).
- SPY (comp.secd, ticker SPY): closing price (prccd), cash dividend per share on
  its ex-dividend day (div) and shares traded (cshtrd).
Saves comp_sp500_daily.parquet and comp_spy_daily.parquet in DATA_DIR.
"""

from pathlib import Path

import pandas as pd
import wrds

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
END_DATE = pd.Timestamp(config("END_DATE")).strftime("%Y-%m-%d")
WRDS_USERNAME = config("WRDS_USERNAME")

# Ten years of overlap with CRSP, to compare the two sources.
FIRST_DATE = "2015-01-01"
SP500_GVKEYX = "000003"


def pull_sp500_levels(db, start_date=FIRST_DATE, end_date=END_DATE):
    """Return daily S&P 500 index levels without (prccd) and with (prccddiv) dividends."""
    query = f"""
        select datadate as date, prccd, prccddiv
        from comp.idx_daily
        where gvkeyx = '{SP500_GVKEYX}'
          and datadate between '{start_date}' and '{end_date}'
        order by datadate
    """
    return db.raw_sql(query, date_cols=["date"])


def pull_spy_prices(db, start_date=FIRST_DATE, end_date=END_DATE):
    """Return SPY's daily closing price, cash dividend and shares traded."""
    query = f"""
        select datadate as date, prccd, div, cshtrd
        from comp.secd
        where tic = 'SPY'
          and datadate between '{start_date}' and '{end_date}'
        order by datadate
    """
    return db.raw_sql(query, date_cols=["date"])


if __name__ == "__main__":
    db = wrds.Connection(wrds_username=WRDS_USERNAME)
    sp500 = pull_sp500_levels(db)
    spy = pull_spy_prices(db)
    db.close()

    for name, df in [("sp500", sp500), ("spy", spy)]:
        if df["date"].duplicated().any():
            raise SystemExit(f"{name}: more than one row for the same day")
        print(name, len(df), df["date"].min().date(), df["date"].max().date())
    sp500.to_parquet(DATA_DIR / "comp_sp500_daily.parquet")
    spy.to_parquet(DATA_DIR / "comp_spy_daily.parquet")
