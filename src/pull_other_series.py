"""
Pull raw Treasury yield and VIX series from FRED (Part 4: other series).

This module only downloads. It does no cleaning: the FRED codes are kept as
column names and holidays stay as NaN. Aligning to trading days, computing
yield changes and VIX log returns, and renaming columns happens in
clean_other_series.py.

Run as a script to pull and save the data:
    python ./src/pull_other_series.py

No API key is needed (pandas_datareader reads FRED's public CSV endpoint).
FRED series start on different dates, so NaNs before a series' first
observation are expected.
"""

from pathlib import Path

import pandas as pd
import pandas_datareader.data as web

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")

# FRED code -> description. Yields are in percent (annualized), constant maturity.
FRED_OTHER_SERIES = {
    "DGS3MO": "3-Month Treasury Constant Maturity Yield (percent)",
    "DGS2": "2-Year Treasury Constant Maturity Yield (percent)",
    "DGS5": "5-Year Treasury Constant Maturity Yield (percent)",
    "DGS10": "10-Year Treasury Constant Maturity Yield (percent)",
    # Closing level only. The paper uses the VIX at 2pm on the previous day,
    # which needs intraday data; we note this substitution in the report.
    "VIXCLS": "CBOE Volatility Index (VIX), daily close",
}


def pull_fred_other_series(start_date=START_DATE, end_date=END_DATE):
    """Download the raw FRED series in FRED_OTHER_SERIES.

    Returns a DataFrame indexed by date with one column per FRED code.
    """
    df = web.DataReader(list(FRED_OTHER_SERIES), "fred", start_date, end_date)
    df.index.name = "date"
    return df


def load_fred_other_series(data_dir=DATA_DIR):
    """Load the parquet file written by running this module as a script."""
    return pd.read_parquet(Path(data_dir) / "other_series_fred.parquet")


if __name__ == "__main__":
    df = pull_fred_other_series()
    path = DATA_DIR / "other_series_fred.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path)
    print(f"Saved {len(df):,} rows x {df.shape[1]} columns to {path}")