"""Compute intraday window returns and relative volume from daily intraday prices.

Reads DATA_DIR/clean_intraday_prices.parquet and computes, for SPY and E-mini,
log price returns (in percent) over the windows used in Table 2 of Lucca and
Moench (2015), plus volume relative to its prior 21-day average.

Futures returns across a contract roll are left out. The E-mini series follows the
most traded contract and switches to the next one every quarter. On that day the
price steps to the new contract's price, which is not a return anyone earned. The
step goes down when dividends exceed the interest rate and up when the rate is
higher, so over a long sample the steps partly cancel and their plain average is
small. roll_check therefore reports their average size (absolute value). Every window
that starts on one contract and ends on another is set to missing.

The windows named "2pm" end at price_pre, the end of each day's pre-announcement
window. That is 2pm on every day through March 2011, and 15 minutes before the
release time in force afterwards (see clean_intraday_prices.py).
Saves DATA_DIR/intraday_window_returns.parquet and DATA_DIR/intraday_roll_check.parquet.

Excess returns (rx_ columns): for SPY, the dividend paid on the day (ret minus
retx from CRSP) is added to windows that cross the overnight, and the risk-free
rate is subtracted. For the E-mini future the price return is used as the excess
return: a futures position needs no capital, so its return is already in excess
of the risk-free rate, and the futures price already reflects expected dividends.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from fomc_dates import load_announcement_dates
from settings import config

DATA_DIR = Path(config("DATA_DIR"))


ONE_DAY_WINDOWS = ["r_2pm2pm", "r_close_2pm", "r_close_close"]
TWO_DAY_WINDOWS = ["r_close2_2pm"]


def contract_changed(contract, days_back=1):
    """True on days whose contract differs from the contract `days_back` days earlier.

    Days with no contract on either side (every SPY day) are False.
    """
    earlier = contract.shift(days_back)
    return contract.notna() & earlier.notna() & (contract != earlier)


def calc_window_returns(prices, skip_rolls=True):
    """Return log price returns (percent) over each window, one row per day.

    prices: date, price_pre, price_close and, for futures, contract. With skip_rolls,
    a window that starts on one futures contract and ends on another is missing.
    """
    log_2pm = np.log(prices["price_pre"])
    log_close = np.log(prices["price_close"])
    returns = pd.DataFrame({"date": prices["date"]})
    returns["r_2pm2pm"] = 100 * (log_2pm - log_2pm.shift(1))
    returns["r_2pm_close"] = 100 * (log_close - log_2pm)
    returns["r_close_2pm"] = 100 * (log_2pm - log_close.shift(1))
    returns["r_close2_2pm"] = 100 * (log_2pm - log_close.shift(2))
    returns["r_close_close"] = 100 * (log_close - log_close.shift(1))
    if skip_rolls and "contract" in prices.columns:
        rolled = contract_changed(prices["contract"])
        rolled_in_two_days = rolled | contract_changed(prices["contract"], days_back=2)
        returns.loc[rolled.to_numpy(), ONE_DAY_WINDOWS] = np.nan
        returns.loc[rolled_in_two_days.to_numpy(), TWO_DAY_WINDOWS] = np.nan
    return returns


def roll_check(futures_prices, spy_returns, meeting_dates):
    """How large is the step on roll days, and how many meetings fall on one?

    futures_prices: the futures rows of the daily prices (date, prices, contract).
    spy_returns: date and r_2pm2pm for SPY. meeting_dates: scheduled FOMC meetings.
    Compares the futures return computed straight across the roll with SPY's return
    on the same day. The gap is negative on some roll days and positive on others, so
    its size is the mean absolute gap, not the mean gap. Returns a one-row DataFrame.
    """
    futures_prices = futures_prices.sort_values("date").reset_index(drop=True)
    unadjusted = calc_window_returns(futures_prices, skip_rolls=False)
    roll_days = futures_prices.loc[contract_changed(futures_prices["contract"]), "date"]
    both = unadjusted[["date", "r_2pm2pm"]].merge(
        spy_returns[["date", "r_2pm2pm"]], on="date", suffixes=("_futures", "_spy")
    ).dropna()
    gap = both["r_2pm2pm_futures"] - both["r_2pm2pm_spy"]
    on_roll = both["date"].isin(roll_days)
    return pd.DataFrame(
        {
            "roll days": [float(on_roll.sum())],
            "mean absolute gap on roll days": [gap[on_roll].abs().mean()],
            "mean gap on roll days": [gap[on_roll].mean()],
            "min gap on roll days": [gap[on_roll].min()],
            "max gap on roll days": [gap[on_roll].max()],
            "roll days with a negative gap": [float((gap[on_roll] < 0).sum())],
            "mean absolute gap on other days": [gap[~on_roll].abs().mean()],
            "meetings on roll days": [float(roll_days.isin(meeting_dates).sum())],
            "first day": [both["date"].min()],
        }
    )


def calc_relative_volume(prices):
    """Return each day's volume divided by its average over the prior 21 days."""
    prior_average = prices["volume"].shift(1).rolling(21).mean()
    return prices["volume"] / prior_average


def add_dividends_and_rf(window_returns, daily):
    """Turn raw log price returns into cum-dividend log excess returns (percent).

    daily: one row per day from the daily-returns step, in decimals
    (ret, retx, rf), where ret and retx are SPY's own returns.
    """
    df = window_returns.merge(
        daily[["date", "ret", "retx", "rf"]], on="date", how="left"
    ).sort_values("date")
    div = 100 * (np.log1p(df["ret"]) - np.log1p(df["retx"]))
    rf = 100 * np.log1p(df["rf"])
    df["rx_2pm2pm"] = df["r_2pm2pm"] + div - rf
    df["rx_close_2pm"] = df["r_close_2pm"] + div - rf
    df["rx_close2_2pm"] = df["r_close2_2pm"] + div + div.shift(1) - rf - rf.shift(1)
    return df.drop(columns=["ret", "retx", "rf"])


if __name__ == "__main__":
    prices = pd.read_parquet(DATA_DIR / "clean_intraday_prices.parquet")
    spy_daily = pd.read_parquet(DATA_DIR / "clean_spy_daily.parquet")
    trading_days = prices.loc[prices["source"] == "spy", "date"].sort_values()

    results = []
    for source, group in prices.groupby("source"):
        days = trading_days[trading_days >= group["date"].min()]
        group = group.set_index("date").reindex(days).rename_axis("date").reset_index()
        returns = calc_window_returns(group)
        returns["volume_rel"] = calc_relative_volume(group)
        if source == "spy":
            returns = add_dividends_and_rf(returns, spy_daily)
        else:
            # Futures prices already reflect dividends and financing costs, so
            # futures returns approximate excess returns without adjustment.
            for window in ["2pm2pm", "close_2pm", "close2_2pm"]:
                returns[f"rx_{window}"] = returns[f"r_{window}"]
        returns["source"] = source
        results.append(returns)

    df = pd.concat(results, ignore_index=True)
    df.to_parquet(DATA_DIR / "intraday_window_returns.parquet")

    futures = prices[prices["source"] == "es"]
    meetings = load_announcement_dates(start=futures["date"].min(), end=futures["date"].max())
    check = roll_check(futures, df[df["source"] == "spy"], meetings)
    check.to_parquet(DATA_DIR / "intraday_roll_check.parquet")
    print("E-mini contract rolls (returns across a roll are set to missing):")
    print(check.T.to_string(header=False))
    print(df.groupby("source")[["r_2pm2pm", "rx_2pm2pm", "rx_close_2pm"]].mean())