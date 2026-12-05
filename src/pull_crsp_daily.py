"""Pull daily CRSP data from WRDS: the S&P 500 index file and SPY.

- S&P 500 (crsp.dsp500, CRSP's index file for the S&P 500 universe). In this
  table vwretd and vwretx are the value-weighted return on the S&P 500
  constituents, with and without dividends (the table has about 500 stocks a
  day). They are NOT the CRSP total-market returns, which have the same column
  names in a different table (crsp.dsi, about 7,500 stocks). sprtrn is the
  return on the published S&P 500 index, which has no dividends; it is kept so
  that test_daily_returns.py can check vwretx against it.
- SPY (crsp.dsf, permno 84398): returns with and without dividends, and volume.
Saves crsp_sp500_daily.parquet and crsp_spy_daily.parquet in DATA_DIR.
"""

from pathlib import Path

import pandas as pd
import wrds

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = pd.Timestamp(config("START_DATE")).strftime("%Y-%m-%d")
END_DATE = pd.Timestamp(config("END_DATE")).strftime("%Y-%m-%d")
WRDS_USERNAME = config("WRDS_USERNAME")

SPY_PERMNO = 84398


def pull_sp500_daily(db, start_date=START_DATE, end_date=END_DATE):
    """Return daily S&P 500 returns with (ret) and without (retx) dividends."""
    query = f"""
        select caldt as date, vwretd as ret, vwretx as retx, sprtrn, spindx
        from crsp.dsp500
        where caldt between '{start_date}' and '{end_date}'
        order by caldt
    """
    return db.raw_sql(query, date_cols=["date"])


def pull_spy_daily(db, start_date=START_DATE, end_date=END_DATE):
    """Return SPY's daily returns with and without dividends, volume and price."""
    query = f"""
        select date, ret, retx, vol, prc
        from crsp.dsf
        where permno = {SPY_PERMNO}
          and date between '{start_date}' and '{end_date}'
        order by date
    """
    return db.raw_sql(query, date_cols=["date"])


if __name__ == "__main__":
    db = wrds.Connection(wrds_username=WRDS_USERNAME)
    sp500 = pull_sp500_daily(db)
    spy = pull_spy_daily(db)
    db.close()

    sp500.to_parquet(DATA_DIR / "crsp_sp500_daily.parquet")
    spy.to_parquet(DATA_DIR / "crsp_spy_daily.parquet")
    for name, df in [("sp500", sp500), ("spy", spy)]:
        print(name, len(df), df["date"].min().date(), df["date"].max().date())