"""
[More documentation coming soon]
What this pulls:
- 30-Day Federal Funds futures (CBOT, root ZQ) from CME Globex, Databento dataset
  GLBX.MDP3. The dataset starts 2010-06-06; earlier years come from WRDS family 331
  (pull_fed_funds_futures_wrds.py), and 2010-06 to 2015-07 is in both for validation.
- Daily settlement prices (schema "statistics"): the official price CME marks each
  contract at each day. These matched CME's published settlements on all 12 contracts
  checked for 2026-12-03.
- One-minute bars (schema "ohlcv-1m"), kept only for a short window before 2:00pm ET,
  so pre-FOMC changes can run 2pm-to-2pm as in Table 8 of Lucca and Moench (2015).
  Settlements can't do this: # verify on CME's site that ZQ settles around 2:00pm CT
  (3:00pm ET), which is after the 2:00/2:15pm statement.
- Only outright monthly contracts (e.g. ZQF6). Calendar spreads (ZQF6-ZQG6) are dropped.
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")
# The cast=str avoids a crash when the key is not present in the .env
DATABENTO_API_KEY = config("DATABENTO_API_KEY", default="", cast=str)

DATASET = "GLBX.MDP3"
SYMBOLS = "ZQ.FUT"
STYPE_IN = "parent"
SETTLEMENT_SCHEMA = "statistics"
MINUTE_SCHEMA = "ohlcv-1m"

# Starts the dataset on the first day of GLBX.MDP3.
DATASET_START = pd.Timestamp("2010-06-06")
# stat_type 3 is the settlement price in the statistics schema
SETTLEMENT_STAT_TYPE = 3
# Outright contracts are ZQ + month code + one year digit, e.g. ZQF6.
OUTRIGHT_PATTERN = r"^ZQ([FGHJKMNQUVXZ])(\d)$"
MONTH_CODES = "FGHJKMNQUVXZ"
# These are listed in order of months of the calendar year.

# Minute bars kept each day, US Eastern, inclusive. Each bar is stamped at the START of
# its minute, so the 13:59 bar's close is the last trade before 2:00pm and the 13:44
# bar's close is the last trade before 1:45pm (the window for 2013 on, when the
# statement moved to 2:00pm). Starting at 13:30 leaves earlier bars to fall back on
# when a thin contract doesn't trade in a given minute.
WINDOW_START = "13:30"
WINDOW_END = "13:59"

SETTLEMENTS_PARQUET = "fed_funds_settlements_databento.parquet"
MINUTE_BARS_PARQUET = "fed_funds_minute_bars_databento.parquet"


def build_query(schema, start_date=START_DATE, end_date=END_DATE):
    """Builds the Databento Fed Funds Futures query. Works for both schemas."""
    return dict(
        dataset=DATASET,
        symbols=SYMBOLS,
        stype_in=STYPE_IN,
        schema=schema,
        start=start_date,
        end=end_date,
    )


def clamp_start_date(start_date):
    """Ensures the pull doesn't start before the start date of the actual dataset."""
    start = max(pd.Timestamp(start_date), DATASET_START)
    return start.strftime("%Y-%m-%d")


def clamp_end_date(client, end_date):
    """Ensures the pull doesn't end after the last day available in the dataset."""
    available_end = pd.Timestamp(client.metadata.get_dataset_range(DATASET)["end"])
    if available_end.tzinfo is not None:
        available_end = available_end.tz_convert("UTC").tz_localize(None)
    end = min(pd.Timestamp(end_date), available_end)
    return end.strftime("%Y-%m-%d")


def assert_query_is_free(cost):
    """Ensures that the Databento query is free so that no costs can be incurred."""
    print(f"Databento cost estimate for this query: ${cost:,.2f}")
    if cost > 0:
        print("Databento pull was stopped due to a cost estimate greater than $0.00")
        raise SystemExit(1)


def contract_month(symbol, date):
    """
    Converts the combination of a symbol and a date into the contract month.
    The date is vital as the date in the contract only is one digit and our data pull spans more than one decade.
    """
    parts = symbol.str.extract(OUTRIGHT_PATTERN)
    month = parts[0].map(lambda code: MONTH_CODES.index(code) + 1)
    first_year = date.dt.year - 1
    year = first_year + (parts[1].astype(int) - first_year) % 10
    return pd.to_datetime(pd.DataFrame({"year": year, "month": month, "day": 1}))


def pull_fed_funds_settlements(start_date=START_DATE, end_date=END_DATE):
    """Pulls the settlement prices for federal funds futures contracts."""
    import databento as db

    client = db.Historical(key=DATABENTO_API_KEY)
    start = clamp_start_date(start_date)
    end = clamp_end_date(client, end_date)

    #The statistics schema has 25.9M records for 2010-2026, so this is parsed by year and immediately trimmed.
    years = []
    for year in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        year_start = max(pd.Timestamp(start), pd.Timestamp(year=year, month=1, day=1))
        year_end = min(pd.Timestamp(end), pd.Timestamp(year=year + 1, month=1, day=1))
        query = build_query(
            SETTLEMENT_SCHEMA, year_start.strftime("%Y-%m-%d"), year_end.strftime("%Y-%m-%d")
        )

        cost = client.metadata.get_cost(**query)
        assert_query_is_free(cost)

        df = client.timeseries.get_range(**query).to_df().reset_index()
        #
        df = df[df["symbol"].str.match(OUTRIGHT_PATTERN)]
        df = df[df["stat_type"] == SETTLEMENT_STAT_TYPE]
        years.append(df[["symbol", "ts_ref", "ts_recv", "price"]])
        print(f"{year}: kept {len(df):,} settlement records")

    df = pd.concat(years, ignore_index=True)

    # ts_ref is the trading day a settlement belongs to (not ts_recv, when Databento recieved it)
    df["date"] = pd.to_datetime(df["ts_ref"], utc=True).dt.tz_localize(None).dt.normalize()
    # CME can send several settlement records for one day (preliminary, then final).
    # Sorting by arrival and keeping the last one per (symbol, date) keeps the final one.
    # This runs after the years are joined, so a Friday final that arrives on Sunday in
    # the next year's request (e.g. Dec 31 -> Jan 2) still wins.
    #
    df = df.sort_values("ts_recv").groupby(["symbol", "date"]).tail(1)

    df = df.rename(columns={"price": "settlement"})
    df["contract_month"] = contract_month(df["symbol"], df["date"])
    df = df[["date", "symbol", "contract_month", "settlement"]]
    return df.sort_values(["date", "contract_month"]).reset_index(drop=True)


def pull_fed_funds_minute_bars(start_date=START_DATE, end_date=END_DATE):
    """Pulls the Federal Funds Rate minute bars"""
    import databento as db

    client = db.Historical(key=DATABENTO_API_KEY)
    start = clamp_start_date(start_date)
    end = clamp_end_date(client, end_date)

    # Each year is priced and guarded on its own, then trimmed to ensure the data fits in the memory
    years = []
    for year in range(pd.Timestamp(start).year, pd.Timestamp(end).year + 1):
        year_start = max(pd.Timestamp(start), pd.Timestamp(year=year, month=1, day=1))
        year_end = min(pd.Timestamp(end), pd.Timestamp(year=year + 1, month=1, day=1))
        query = build_query(
            MINUTE_SCHEMA, year_start.strftime("%Y-%m-%d"), year_end.strftime("%Y-%m-%d")
        )

        cost = client.metadata.get_cost(**query)
        assert_query_is_free(cost)

        df = client.timeseries.get_range(**query).to_df().reset_index()
        df = df[df["symbol"].str.match(OUTRIGHT_PATTERN)].copy()

        df["timestamp"] = df["ts_event"].dt.tz_convert("America/New_York").dt.tz_localize(None)
        # This ensures that dates are in US Eastern time like the NYSE. 
        # Otherwise results could be off by an hour for half a year due to DST.
        df = df.set_index("timestamp").between_time(WINDOW_START, WINDOW_END).reset_index()
        years.append(df)
        print(f"{year}: kept {len(df):,} bars")

    df = pd.concat(years, ignore_index=True)
    df["date"] = df["timestamp"].dt.normalize()
    df["contract_month"] = contract_month(df["symbol"], df["date"])
    df = df[["date", "timestamp", "symbol", "contract_month", "open", "high", "low", "close", "volume"]]
    return df.sort_values(["timestamp", "contract_month"]).reset_index(drop=True)


def load_fed_funds_settlements(data_dir=DATA_DIR):
    """Loads the Fed funds futures settlements rather than pulling directly"""
    return pd.read_parquet(Path(data_dir) / SETTLEMENTS_PARQUET)


def load_fed_funds_minute_bars(data_dir=DATA_DIR):
    """Loads the saved Fed Funds minute bars rather than pulling directly"""
    return pd.read_parquet(Path(data_dir) / MINUTE_BARS_PARQUET)


if __name__ == "__main__":
    if not DATABENTO_API_KEY:
        raise SystemExit("DATABENTO_API_KEY not found in .env")
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    settlements = pull_fed_funds_settlements()
    settlements.to_parquet(DATA_DIR / SETTLEMENTS_PARQUET)
    print(
        f"Saved {len(settlements):,} settlements for {settlements['symbol'].nunique()} contracts "
        f"({settlements['date'].min().date()} to {settlements['date'].max().date()}) "
        f"to {DATA_DIR / SETTLEMENTS_PARQUET}"
    )

    minute_bars = pull_fed_funds_minute_bars()
    minute_bars.to_parquet(DATA_DIR / MINUTE_BARS_PARQUET)
    print(
        f"Saved {len(minute_bars):,} minute bars "
        f"({minute_bars['date'].min().date()} to {minute_bars['date'].max().date()}) "
        f"to {DATA_DIR / MINUTE_BARS_PARQUET}"
    )
