"""
What this pulls:
- LSEG Datastream Futures on WRDS (library tr_ds_fut), contract family 331:
  CBOT 30-Day Federal Funds futures, mnemonics CFF + MMYY. Daily values from
  1988-10-03 to 2015-07-06; Datastream has no intraday data.
- Used for the years before Databento's CME data begins (2010-06-06). The two
  sources overlap from 2010-06 to 2015-07, which is used to validate them against
  each other and choose the switch date.
- Why 331 and not the other fed funds families on WRDS: 460 (CZQ) is rounded to
  3 decimals, and 3351 (CAF) is missing the near contracts for all of 2014-2016 and
  is often off the 0.0025 tick grid. 331 is missing 7 of 6,714 days and is 99.85%
  on the grid.
- All contracts on all days; the combine step chooses which contract to use each day.
Tables in tr_ds_fut:
- wrds_contract_info: one row per contract (futcode = Datastream's contract id,
  contrdate = contract month as MMYY, lasttrddate = last trading day).
- dsfutcontrval: one row per contract per trading day, joined on futcode.
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
# Without them, a missing variable crashes the import (no .env in CI); __main__ still stops a real run
WRDS_USERNAME = config("WRDS_USERNAME", default="", cast=str)
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")

CONTRACT_CODE = 331
# The most apt FFF family for our purposes. CZQ is less precise, and CAF is missing several contracts.
UNIT = "US DOLLAR"
# There are some non-usd rows present at first

# Clear the noise out of the price ticks
PRICE_DECIMALS = 4
PRICE_COLUMNS = ["open", "high", "low", "settlement"]

PARQUET_NAME = "fed_funds_futures_wrds.parquet"


def build_query(start_date=START_DATE, end_date=END_DATE):
    """
    Builds the Fed Funds Future WRDS query.
    Daily columns:
    open_       first price of the day (the trailing _ is Datastream's name, since
                "open" is a reserved word in SQL). 
    high, low    the day's range
    settlement   the exchange's official daily price
    volume       contracts traded that day
    openinterest contracts still open at the end of the day
    """
    start = pd.Timestamp(start_date).strftime("%Y-%m-%d")
    end = pd.Timestamp(end_date).strftime("%Y-%m-%d")
    # The WITH ... AS block (a CTE) picks family 331's contracts first, so the join
    # only touches their daily rows.
    return f"""
        WITH contracts AS (
            SELECT futcode, dsmnem, contrdate, lasttrddate
            FROM tr_ds_fut.wrds_contract_info
            WHERE contrcode = {CONTRACT_CODE} AND unitdesc = '{UNIT}'
        )
        SELECT
            c.futcode, c.dsmnem, c.contrdate, c.lasttrddate,
            v.date_, v.open_, v.high, v.low, v.settlement, v.volume, v.openinterest
        FROM contracts AS c
        JOIN tr_ds_fut.dsfutcontrval AS v ON v.futcode = c.futcode
        WHERE v.date_ BETWEEN '{start}' AND '{end}'
    """


def pull_fed_funds_futures_wrds(
    start_date=START_DATE, end_date=END_DATE, wrds_username=WRDS_USERNAME
):
    """
    Pulls the Federal Funds Futures data from WRDS.
    This is necessary before the Databento dataset starts in 2010.
    """
    import wrds

    db = wrds.Connection(wrds_username=wrds_username)
    df = db.raw_sql(build_query(start_date, end_date), date_cols=["date_", "lasttrddate"])
    db.close()

    df = df.rename(columns={"date_": "date", "open_": "open"})
    # Renamed to match the columns in the pull from Databento.
    df[PRICE_COLUMNS] = df[PRICE_COLUMNS].round(PRICE_DECIMALS)

    df["contract_month"] = pd.to_datetime(df["contrdate"], format="%m%y")
    # %y should not cause any problems; it reads 69-99 as 19xx, but Federal Funds Futures weren't traded before 1988.

    df = df[
        [
            "date", "futcode", "dsmnem", "contract_month", "lasttrddate",
            "open", "high", "low", "settlement", "volume", "openinterest",
        ]
    ]
    return df.sort_values(["date", "contract_month"]).reset_index(drop=True)


def load_fed_funds_futures_wrds(data_dir=DATA_DIR):
    """Loads the Fed Funds Futures data from the stored parquet, rather than pulling from scratch."""
    return pd.read_parquet(Path(data_dir) / PARQUET_NAME)


if __name__ == "__main__":
    if not WRDS_USERNAME:
        raise SystemExit("WRDS_USERNAME not found. Add it to .env")
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    df = pull_fed_funds_futures_wrds()
    df.to_parquet(DATA_DIR / PARQUET_NAME)
    print(
        f"Saved {len(df):,} rows for {df['futcode'].nunique()} contracts "
        f"({df['date'].min().date()} to {df['date'].max().date()}) "
        f"to {DATA_DIR / PARQUET_NAME}"
    )
