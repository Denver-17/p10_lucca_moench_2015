"""
Clean the Part 4 "other series" into one row per NYSE trading day.

Input:  raw FRED pull from pull_other_series.py (other_series_fred.parquet).
Output: clean_other_series.parquet with columns
    date, tsy_3m, tsy_2y, tsy_5y, tsy_10y, vix,
    dax, ftse, cac, ibex, smi, tsx, nikkei, ed4
The fed funds futures column will be added when that part is ready.

Conventions:
  - Treasury yields: daily CHANGE in the yield, in percentage points. Levels are
    first aligned to NYSE trading days, then differenced, so each change spans
    the same window as a stock close-to-close return (e.g. the Monday after Good
    Friday is measured from Thursday). On days when stocks trade but the bond
    market is closed (e.g. Columbus Day), the change is NaN, and the next day's
    change spans both days.
  - International indices: close-to-close LOG returns in percent, in
    local currency, as in the paper (Datastream levels; the DAX is the performance index). Each return is measured between the
    index's own consecutive trading days and dated on the later one, then kept
    only on NYSE trading days. So on a day when NYSE is open but the foreign
    market is closed the return is NaN, and the next local day's return spans
    the closure.
  - ED4: daily change in the implied rate of the fourth quarterly Eurodollar futures
    contract, in percentage points, measured on the same contract each day (roll-safe);
    the fifth SOFR (SR3) contract (same horizon) once Eurodollar futures stop. See
    clean_futures.py.
  - VIX: the closing LEVEL (not a return). The paper uses the previous day's
    VIX at 2pm, which needs intraday data. We use the close instead; any lag is
    applied later when the regression is built.
This file only tidies data. Analysis lives in separate files.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

import clean_futures
import pull_futures
import pull_intl_indices
import pull_other_series
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")

YIELD_COLUMNS = {
    "DGS3MO": "tsy_3m",
    "DGS2": "tsy_2y",
    "DGS5": "tsy_5y",
    "DGS10": "tsy_10y",
}


INDEX_COLUMNS = pull_intl_indices.INDEX_COLUMNS


def nyse_trading_days(start_date, end_date):
    """Return the NYSE trading days between two dates as a tz-naive DatetimeIndex."""
    days = mcal.get_calendar("NYSE").valid_days(start_date, end_date)
    return pd.DatetimeIndex(days).tz_localize(None).normalize()


def clean_fred_other_series(raw, trading_days):
    """Turn raw FRED yields and VIX into one row per trading day.

    raw: DataFrame indexed by date with FRED codes as columns.
    trading_days: DatetimeIndex of the days to keep.
    """
    out = pd.DataFrame(index=pd.DatetimeIndex(trading_days, name="date"))
    for code, name in YIELD_COLUMNS.items():
        levels = raw[code].reindex(out.index).dropna()  # align first, then difference
        out[name] = levels.diff().reindex(out.index)
    out["vix"] = raw["VIXCLS"].reindex(out.index)
    return out.reset_index()


def clean_index_returns(levels, trading_days):
    """Daily close-to-close log returns (percent) on the given trading days.

    levels: DataFrame indexed by local date, one column of closing levels per index.
    Returns are taken between each index's own consecutive trading days and dated
    on the later day; only dates in trading_days are kept.
    """
    trading_days = pd.DatetimeIndex(trading_days, name="date")
    out = pd.DataFrame(index=trading_days)
    for column in levels.columns:
        observed = levels[column].dropna()
        observed = observed[observed > 0]
        out[column] = (100 * np.log(observed).diff()).reindex(trading_days)
    return out.reset_index()


def build_clean_other_series(start_date=START_DATE, end_date=END_DATE):
    """Load the raw pulls and return the cleaned daily table."""
    days = nyse_trading_days(start_date, end_date)
    fred = clean_fred_other_series(pull_other_series.load_fred_other_series(), days)
    indices = clean_index_returns(pull_intl_indices.load_index_levels(), days)
    futures = clean_futures.clean_futures_changes(
        pull_futures.load_settlements("ed"),
        pull_futures.load_settlements("sofr"),
        days,
        first_date=config("ED4_FIRST_DATE"),
    )
    return fred.merge(indices, on="date", how="left").merge(futures, on="date", how="left")


if __name__ == "__main__":
    df = build_clean_other_series()
    path = DATA_DIR / "clean_other_series.parquet"
    df.to_parquet(path)
    print(f"Saved {len(df):,} rows to {path}")
