"""Clean daily returns: S&P 500 and SPY merged with the risk-free rate.

Saves two files in DATA_DIR:
- clean_daily_returns.parquet: S&P 500 ret, retx, rf (decimals) and rx_close,
  the close-to-close log excess return in percent.
- clean_spy_daily.parquet: SPY ret, retx, rf (decimals) and volume, used to add
  dividends to the intraday SPY returns and to check TAQ volume.

The log excess return is 100 * (log(1 + ret) - log(1 + rf)), with ret the simple
return including dividends and rf the daily risk-free rate. The paper does not
print its formula; this is the standard definition of a log excess return.

Days with no risk-free rate are dropped (Ken French's file is updated with a lag,
so the most recent days can be missing). The number of dropped days is printed.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))


def add_risk_free_rate(returns, french):
    """Merge the daily risk-free rate onto a table of daily returns."""
    merged = returns.merge(french[["date", "rf"]], on="date", how="inner")
    dropped = len(returns) - len(merged)
    if dropped:
        print(f"Dropped {dropped:,} of {len(returns):,} days with no risk-free rate")
    return merged.sort_values("date").reset_index(drop=True)


def calc_log_excess_return(ret, rf):
    """Return the log excess return in percent from simple returns in decimals."""
    return 100 * (np.log1p(ret) - np.log1p(rf))


if __name__ == "__main__":
    french = pd.read_parquet(DATA_DIR / "french_factors_daily.parquet")
    sp500 = pd.read_parquet(DATA_DIR / "crsp_sp500_daily.parquet")
    spy = pd.read_parquet(DATA_DIR / "crsp_spy_daily.parquet")

    daily = add_risk_free_rate(sp500[["date", "ret", "retx"]], french)
    daily["rx_close"] = calc_log_excess_return(daily["ret"], daily["rf"])
    daily.to_parquet(DATA_DIR / "clean_daily_returns.parquet")

    spy_daily = add_risk_free_rate(spy[["date", "ret", "retx", "vol"]], french)
    spy_daily = spy_daily.dropna(subset=["ret", "retx"])
    spy_daily.to_parquet(DATA_DIR / "clean_spy_daily.parquet")

    print(daily.tail(3))
    print(len(daily), len(spy_daily))