"""
What this does:
- Tidies each fed funds futures source separately, before anything is spliced:
  WRDS family 331 (daily), Databento settlements, and Databento minute bars.
- Turns the minute bars into one 2pm price and one 1:45pm price per contract per day,
  using the last bar at or before the cutoff (the same idea as
  latest_prices_by_contract in fedwatch.py, applied within each day).
- Writes one cleaned parquet per source; merge_fed_funds_futures.py splices them.
- Keeps every contract; nothing is trimmed here.
"""

from pathlib import Path

import pandas as pd

from pull_fed_funds_futures_databento import (
    load_fed_funds_minute_bars,
    load_fed_funds_settlements,
)
from pull_fed_funds_futures_wrds import load_fed_funds_futures_wrds
from settings import config

DATA_DIR = Path(config("DATA_DIR"))

# Minute bars are stamped at the start of their minute.
CUTOFF_2PM = "13:59"
CUTOFF_145PM = "13:44"
CUTOFF_1215PM = "12:14" # Important for our update

WRDS_CLEAN_PARQUET = "fed_funds_wrds_clean.parquet"
DATABENTO_CLEAN_PARQUET = "fed_funds_databento_clean.parquet"


def clean_wrds(df):
    """Cleans the WRDS data."""
    price_columns = ["open", "high", "low", "settlement"]
    # Drops columns with no price
    df = df.dropna(subset=price_columns, how="all")
    # Drops any row for a duplicate contract day (this should not ever be the case)
    duplicates = df.duplicated(["date", "contract_month"], keep="last")
    print(f"WRDS: dropped {duplicates.sum()} duplicate (date, contract) rows")
    df = df[~duplicates]
    df = df[["date", "contract_month", "open", "high", "low", "settlement", "volume", "openinterest"]]
    return df.sort_values(["date", "contract_month"]).reset_index(drop=True)


def price_at(bars, cutoff, name):
    """Takes the close of the last bar just at/before the cutoff and records how stale it is."""
    # For each (date, contract), takes the latest bar at or before the cutoff time.
    # stale_min is how many minutes before the cutoff that bar started (0 = a trade
    # in the cutoff minute itself), so stale prices can be spotted or dropped later.
    cutoff_time = pd.Timestamp(cutoff).time()
    eligible = bars[bars["timestamp"].dt.time <= cutoff_time]
    last = eligible.sort_values("timestamp").groupby(["date", "contract_month"]).tail(1)
    cutoff_stamp = last["date"] + pd.Timedelta(hours=cutoff_time.hour, minutes=cutoff_time.minute)
    out = last[["date", "contract_month"]].copy()
    out[f"price_{name}"] = last["close"].values
    out[f"stale_min_{name}"] = ((cutoff_stamp - last["timestamp"]).dt.total_seconds() // 60).astype(int).values
    return out


def clean_databento(settlements, bars):
    """Cleans the Fed funds futures data from databento."""
    #Drops contracts without a settlement
    settlements = settlements.dropna(subset=["settlement"])
    # 932 Databento settlements are 0.0, each read as a 100% rate (checked 2026-12-09):
    # 931 for contracts 24-60 months out (2010-06-15 to 2026-11-16) and the record dated
    # 1970-01-01 (a missing timestamp). No positive settlement is touched.
    non_positive = settlements["settlement"] <= 0
    print(f"Databento: dropped {non_positive.sum()} non-positive settlements")
    settlements = settlements[~non_positive]
    settlements = settlements[["date", "contract_month", "settlement"]]

    at_2pm = price_at(bars, CUTOFF_2PM, "2pm")
    at_145pm = price_at(bars, CUTOFF_145PM, "145pm")

    # Outer joins keep a contract-day even if only one of the three prices exists
    # (e.g. a settlement but no trade in the 13:30-13:59 window).
    df = settlements.merge(at_2pm, on=["date", "contract_month"], how="outer")
    df = df.merge(at_145pm, on=["date", "contract_month"], how="outer")
    return df.sort_values(["date", "contract_month"]).reset_index(drop=True)


if __name__ == "__main__":
    wrds_clean = clean_wrds(load_fed_funds_futures_wrds())
    wrds_clean.to_parquet(DATA_DIR / WRDS_CLEAN_PARQUET)
    print(f"Saved {len(wrds_clean):,} WRDS rows to {DATA_DIR / WRDS_CLEAN_PARQUET}")

    databento_clean = clean_databento(load_fed_funds_settlements(), load_fed_funds_minute_bars())
    databento_clean.to_parquet(DATA_DIR / DATABENTO_CLEAN_PARQUET)
    print(f"Saved {len(databento_clean):,} Databento rows to {DATA_DIR / DATABENTO_CLEAN_PARQUET}")
