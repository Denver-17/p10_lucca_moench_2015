"""Clean daily returns: S&P 500 and SPY merged with the risk-free rate.

Saves two files in DATA_DIR:
- clean_daily_returns.parquet: S&P 500 ret, retx, rf (decimals) and rx_close,
  the close-to-close log excess return in percent.
- clean_spy_daily.parquet: SPY ret, retx, rf (decimals) and volume, used to add
  dividends to the intraday SPY returns and to check TAQ volume.

The log excess return is 100 * (log(1 + ret) - log(1 + rf)), with ret the simple
return including dividends and rf the daily risk-free rate. The paper does not
print its formula; this is the standard definition of a log excess return.

Two sources. CRSP is used for every day it has. CRSP's daily files are updated
once a year, so the days after its last day come from Compustat, which is updated
daily: S&P 500 returns from the index level and the total return index level, SPY
returns from its closing price and cash dividends. The two sources are compared
on the years they share in test_daily_returns.py. The script prints the first
day taken from Compustat.

Risk-free rate. Ken French's file is updated with a lag of a month or two, so it
ends before our sample does. For the days after its last day we carry its last
value forward. His daily rate is the same on every day of a month and moves by
well under 0.001 percentage points a day from one month to the next, against
daily stock returns of about 1 percent, so the error is negligible. The number of
days filled this way is printed, and the script stops if it is more than
MAX_DAYS_CARRIED_FORWARD. A day inside the period his file covers that has no
rate is dropped, and the number of such days is printed.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
# About three months of trading days. More than this means the risk-free file is stale.
MAX_DAYS_CARRIED_FORWARD = 66


def add_risk_free_rate(returns, french):
    """Merge the daily risk-free rate onto a table of daily returns.

    Days after the last day of the risk-free file get its last value.
    """
    french = french.dropna(subset=["rf"]).sort_values("date")
    last_day, last_rate = french["date"].iloc[-1], french["rf"].iloc[-1]
    merged = returns.merge(french[["date", "rf"]], on="date", how="left")
    after = merged["date"] > last_day
    if after.sum() > MAX_DAYS_CARRIED_FORWARD:
        raise SystemExit(
            f"The risk-free file ends {last_day.date()}, {after.sum()} days before the "
            "returns do. Pull it again (doit pull:french_rf)."
        )
    if after.any():
        print(f"Risk-free rate of {last_day.date()} carried forward to {after.sum()} later days")
        merged.loc[after, "rf"] = last_rate
    dropped = merged["rf"].isna().sum()
    if dropped:
        print(f"Dropped {dropped:,} of {len(returns):,} days with no risk-free rate")
    merged = merged.dropna(subset=["rf"])
    return merged.sort_values("date").reset_index(drop=True)


def returns_from_index_levels(levels):
    """Return daily S&P 500 returns from index levels.

    levels: date, prccd (index level) and prccddiv (total return index level).
    """
    levels = levels.sort_values("date")
    return pd.DataFrame(
        {
            "date": levels["date"],
            "ret": levels["prccddiv"].astype(float).pct_change(),
            "retx": levels["prccd"].astype(float).pct_change(),
        }
    ).dropna()


def returns_from_spy_prices(prices):
    """Return SPY's daily returns and volume from prices and cash dividends.

    prices: date, prccd (close), div (cash dividend on the ex-dividend day, else
    missing) and cshtrd (shares traded). SPY has never split, so no adjustment
    for splits is needed.
    """
    prices = prices.sort_values("date")
    close = prices["prccd"].astype(float)
    dividend = prices["div"].astype(float).fillna(0)
    return pd.DataFrame(
        {
            "date": prices["date"],
            "ret": (close + dividend) / close.shift(1) - 1,
            "retx": close / close.shift(1) - 1,
            "vol": prices["cshtrd"].astype(float),
        }
    ).dropna(subset=["ret", "retx"])


def extend_with(first, second):
    """Return first, followed by the rows of second dated after first's last day."""
    later = second[second["date"] > first["date"].max()]
    if len(later):
        print(f"From Compustat: {len(later):,} days from {later['date'].min().date()}")
    return pd.concat([first, later], ignore_index=True)


def calc_log_excess_return(ret, rf):
    """Return the log excess return in percent from simple returns in decimals."""
    return 100 * (np.log1p(ret) - np.log1p(rf))


if __name__ == "__main__":
    french = pd.read_parquet(DATA_DIR / "french_factors_daily.parquet")
    sp500 = pd.read_parquet(DATA_DIR / "crsp_sp500_daily.parquet")
    spy = pd.read_parquet(DATA_DIR / "crsp_spy_daily.parquet")
    comp_sp500 = pd.read_parquet(DATA_DIR / "comp_sp500_daily.parquet")
    comp_spy = pd.read_parquet(DATA_DIR / "comp_spy_daily.parquet")
    sp500 = extend_with(sp500[["date", "ret", "retx"]], returns_from_index_levels(comp_sp500))
    spy = extend_with(spy[["date", "ret", "retx", "vol"]], returns_from_spy_prices(comp_spy))

    daily = add_risk_free_rate(sp500[["date", "ret", "retx"]], french)
    daily["rx_close"] = calc_log_excess_return(daily["ret"], daily["rf"])
    daily.to_parquet(DATA_DIR / "clean_daily_returns.parquet")

    spy_daily = add_risk_free_rate(spy[["date", "ret", "retx", "vol"]], french)
    spy_daily = spy_daily.dropna(subset=["ret", "retx"])
    spy_daily.to_parquet(DATA_DIR / "clean_spy_daily.parquet")

    print(daily.tail(3))
    print(len(daily), len(spy_daily))