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
    # Used only to extend the 3-month yield back before DGS3MO starts (1981-09-01), because
    # the paper's post-1980 panel starts in January 1980. Quoted on a DISCOUNT basis, so
    # clean_other_series.py converts it to a bond-equivalent yield first.
    "DTB3": "3-Month Treasury Bill Secondary Market Rate, discount basis (percent)",
}


# Published MONTHLY series (monthly averages of the daily yields). Used only to
# validate the daily pull, never as an input to the analysis.
# Monthly FRED code -> daily FRED code.
FRED_MONTHLY_CHECK = {"GS3M": "DGS3MO", "GS2": "DGS2", "GS5": "DGS5", "GS10": "DGS10"}


def pull_fred_other_series(start_date=START_DATE, end_date=END_DATE):
    """Download the raw FRED series in FRED_OTHER_SERIES.

    Returns a DataFrame indexed by date with one column per FRED code.
    """
    df = web.DataReader(list(FRED_OTHER_SERIES), "fred", start_date, end_date)
    df.index.name = "date"
    return df


def pull_fred_monthly_check(start_date=START_DATE, end_date=END_DATE):
    """Download the published monthly yield series used for validation."""
    df = web.DataReader(list(FRED_MONTHLY_CHECK), "fred", start_date, end_date)
    df.index.name = "date"
    return df


def load_fred_other_series(data_dir=DATA_DIR):
    """Load the parquet file written by running this module as a script."""
    return pd.read_parquet(Path(data_dir) / "other_series_fred.parquet")


def load_fred_monthly_check(data_dir=DATA_DIR):
    """Load the monthly validation series written by running this module."""
    return pd.read_parquet(Path(data_dir) / "other_series_fred_monthly.parquet")


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in [
        ("other_series_fred", pull_fred_other_series()),
        ("other_series_fred_monthly", pull_fred_monthly_check()),
    ]:
        df.to_parquet(DATA_DIR / f"{name}.parquet")
        print(f"Saved {len(df):,} rows x {df.shape[1]} columns to {name}.parquet")