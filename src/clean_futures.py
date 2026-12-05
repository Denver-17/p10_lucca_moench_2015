"""
Roll-safe daily changes in the implied rate of the fourth quarterly futures contract.

The paper's ED4 is the fourth Eurodollar futures contract (March/June/September/
December cycle, about one year ahead). We use the fourth quarterly Eurodollar
contract while Eurodollar futures trade, and the fifth quarterly SOFR (SR3)
contract afterwards (Eurodollar futures were retired in 2023). The fifth, not the
fourth: a Eurodollar contract expires when its three-month reference period starts,
an SR3 contract when it ends, so the SOFR contract covering the same period as the
fourth Eurodollar contract is one place further out in expiry order. The SOFR
roll falls about two business days later than a Eurodollar roll would.

Input is a long table of daily settlements, one row per contract and day:
    date, expiry, settle
where `expiry` is the contract's last trading day and `settle` the futures price
(100 minus the implied rate), as written by pull_futures.py.

Why this file exists: "the 4th contract" is a different contract every quarter. A
series that differences the 4th-contract price from one day to the next would show
a fake jump on every roll day, because it compares two different contracts. Here
the change on each day is measured on the SAME contract that is 4th that day, using
that contract's own previous price. Only quarterly expiry months count; serial
months are ignored. A contract is live on a day if its expiry date has not passed AND
it still has a price on or after that day (different sources date the last trading day
a day apart, and a contract that has stopped trading must not hold a slot). The n-th
contract is the n-th in expiry order, so the data must contain every quarterly contract
(a contract absent from the pull would shift the count). Rows from different sources
whose expiry falls in the same month are one contract: its expiry is taken as the
latest date seen that month (this also handles holiday-shifted expiries).

Conventions:
  - The change is in percentage points of the implied rate (a price change of
    -0.05 is a rate change of +0.05).
  - Prices are aligned to NYSE trading days before differencing, as for the
    Treasury yields, so a change spans the same window as a stock close-to-close
    return. If a contract has no price on a trading day, the next change spans
    the gap.
  - The series starts at first_date (ED4_FIRST_DATE in settings.py): in 1982-83 the
    Eurodollar curve was only four contracts deep, so a fourth contract with a
    previous-day price was often missing.
  - The splice from Eurodollar to SOFR happens after the last day on which the
    fourth quarterly Eurodollar contract has a price change. After it, the fifth SOFR
    contract is used (see SOFR_N). It is read off the data, so
    no switch date has to be set by hand. Each daily change is computed inside one
    contract family, so the splice introduces no artificial jump.
This file only tidies data. Analysis lives in separate files.
"""

import numpy as np
import pandas as pd

QUARTERLY_MONTHS = (3, 6, 9, 12)
SOFR_N = 5  # SOFR contract with the same horizon as the 4th Eurodollar contract


def nth_contract_rate_change(settles, trading_days, n=4):
    """Daily change in the implied rate (percentage points) of the n-th contract.

    settles: long DataFrame with columns date, expiry, settle.
    trading_days: DatetimeIndex of the days to return.
    Returns a Series indexed by trading_days; NaN when fewer than n quarterly
    contracts are live that day, or the n-th has no price today or no earlier price.
    """
    trading_days = pd.DatetimeIndex(trading_days, name="date")
    df = settles.assign(
        date=pd.to_datetime(settles["date"]), expiry=pd.to_datetime(settles["expiry"])
    )
    df = df[df["expiry"].dt.month.isin(QUARTERLY_MONTHS)].copy()
    df["expiry"] = df.groupby(df["expiry"].dt.to_period("M"))["expiry"].transform("max")
    wide = df.pivot_table(
        index="date", columns="expiry", values="settle", aggfunc="last"
    ).reindex(trading_days)
    # change versus the same contract's last available price (futures price -> rate)
    change = -(wide - wide.ffill().shift(1))
    expiries = wide.columns.to_numpy(dtype="datetime64[ns]")
    last_price_day = (
        df.groupby("expiry")["date"].max().reindex(wide.columns).to_numpy(dtype="datetime64[ns]")
    )
    values = np.full(len(wide), np.nan)
    for i, (day, prices, changes) in enumerate(
        zip(wide.index.to_numpy(), wide.to_numpy(), change.to_numpy())
    ):
        # The n-th live contract by expiry order, whether or not it has a price today, so
        # a missing price gives NaN instead of silently measuring a different contract.
        live = np.flatnonzero((expiries >= day) & (last_price_day >= day))
        if len(live) >= n:
            values[i] = changes[live[n - 1]]
    return pd.Series(values, index=trading_days, name="rate_change")


def splice_ed4_sofr(ed4, sofr4):
    """Eurodollar changes up to the last day ED4 exists, SOFR changes after that."""
    last_eurodollar_day = ed4.last_valid_index()
    out = ed4.where(ed4.index <= last_eurodollar_day, sofr4)
    out.name = "ed4"
    return out


def clean_futures_changes(ed_settles, sofr_settles, trading_days, sofr_n=SOFR_N, first_date=None):
    """One row per trading day with the spliced `ed4` rate change.

    first_date: if given, values before it are set to NaN (the series starts there).
    """
    ed4 = nth_contract_rate_change(ed_settles, trading_days, n=4)
    sofr_equivalent = nth_contract_rate_change(sofr_settles, trading_days, n=sofr_n)
    out = splice_ed4_sofr(ed4, sofr_equivalent)
    if first_date is not None:
        out = out.where(out.index >= pd.Timestamp(first_date))
    return out.reset_index()
