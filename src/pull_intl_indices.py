"""
Pull raw daily closing levels of seven international stock indices (Part 4).

The paper (Lucca and Moench 2015) takes these from Bloomberg: DAX, FTSE 100,
CAC 40, IBEX 35, SMI, TSX and Nikkei 225, close-to-close, ex-dividend (price
indices), in local currency. Bloomberg is not available to people who clone this
repository, so we use Yahoo Finance through the yfinance package, which needs no
credentials. These are also price indices, so they are ex-dividend like the paper's.

This module only downloads. No cleaning: levels are kept as downloaded, with each
market's own holidays left as gaps. Returns are computed in clean_other_series.py.

Run as a script to pull and save the data:
    python ./src/pull_intl_indices.py
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")

# Yahoo Finance ticker -> column name used throughout the project.
INDEX_TICKERS = {
    "^GDAXI": "dax",
    "^FTSE": "ftse",
    "^FCHI": "cac",
    "^IBEX": "ibex",
    "^SSMI": "smi",
    "^GSPTSE": "tsx",
    "^N225": "nikkei",
}


def pull_index_levels(start_date=START_DATE, end_date=END_DATE):
    """Download daily closing levels, one column per index in INDEX_TICKERS.

    The index is the date in the market's own local calendar. Yahoo's end date is
    exclusive, so one day is added to include end_date.
    """
    import yfinance as yf  # imported here so the rest of the project does not need it

    start = pd.Timestamp(start_date).strftime("%Y-%m-%d")
    end = (pd.Timestamp(end_date) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    closes = {}
    yf.config.debug.hide_exceptions = False  # raise on download errors
    for ticker, name in INDEX_TICKERS.items():
        history = yf.Ticker(ticker).history(
            start=start, end=end, interval="1d", auto_adjust=False, 
        )
        if history.empty:
            raise RuntimeError(f"No data returned for {ticker}")
        close = history["Close"].copy()
        close.index = pd.DatetimeIndex(close.index).tz_localize(None).normalize()
        closes[name] = close[~close.index.duplicated(keep="last")]
    levels = pd.DataFrame(closes).sort_index()
    levels.index.name = "date"
    return levels


def load_index_levels(data_dir=DATA_DIR):
    """Load the parquet file written by running this module as a script."""
    return pd.read_parquet(Path(data_dir) / "other_series_indices.parquet")


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    levels = pull_index_levels()
    path = DATA_DIR / "other_series_indices.parquet"
    levels.to_parquet(path)
    print(f"Saved {len(levels):,} rows x {levels.shape[1]} columns to {path}")
    print(levels.apply(lambda s: s.first_valid_index()).to_string())
