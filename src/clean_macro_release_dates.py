"""Clean the macroeconomic release dates into one row per release.

Input:  macro_release_dates_fred.parquet from pull_macro_release_dates.py.
Output: macro_release_dates.parquet with columns
    date   the calendar day of the release
    event  one of NFPAY, INCLM, GDPADV, ISM, IP, HS, PPI, CPI, PI
           (the names used in Table 7 of Lucca and Moench 2015)

How each event is dated:
  - NFPAY, IP, HS, PPI, CPI, PI: every day on which the series was published or
    revised in ALFRED. This includes a few stand-alone revision days (for example
    the annual revision of industrial production), which is why there are slightly
    more dates than months. The paper's event counts are above the number of
    months in the same way.
  - GDPADV: the day each quarter's figure was first published. GNP is used for
    quarters up to 1991Q3 and GDP from 1991Q4, the first quarter whose advance
    estimate was a GDP figure.
  - INCLM (weekly initial claims): every Thursday, moved to the previous trading
    day when the stock market is closed on that Thursday. A rule, not data.
  - ISM: the first trading day of every month. A rule, not data.
The PPI series (finished goods) starts in February 1982, so PPI has no dates
before that. It was discontinued in January 2016; later PPI dates come from the
PPI for all commodities, which is published in the same release.

Dates are kept as published even when the stock market was closed (the employment
report sometimes comes out on Good Friday). Table 7 puts its dummy on the trading
day before the release, which is done in the table's own file.
This file only tidies data. Analysis lives in separate files.
"""

from pathlib import Path

import pandas as pd
import pandas_market_calendars as mcal

import pull_macro_release_dates as pull
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")
CLEAN_FILE = "macro_release_dates.parquet"

EVENTS = ["NFPAY", "INCLM", "GDPADV", "ISM", "IP", "HS", "PPI", "CPI", "PI"]
# First quarter whose advance estimate was GDP and not GNP.
FIRST_GDP_QUARTER = pd.Timestamp("1991-10-01")
# A first release normally comes about 120 days after the quarter starts (145 after
# the 1995-96 government shutdown). Series histories that entered ALFRED in one
# block carry a much longer lag and are not releases, so they are dropped.
MAX_DAYS_FROM_QUARTER_START = 200
THURSDAY = 3


def nyse_trading_days(start_date, end_date):
    """NYSE trading days between two dates as a tz-naive DatetimeIndex."""
    days = mcal.get_calendar("NYSE").valid_days(start_date, end_date)
    return pd.DatetimeIndex(days).tz_localize(None).normalize()


def weekly_claims_dates(trading_days):
    """Every Thursday, or the last trading day before it if the market is closed."""
    trading_days = pd.DatetimeIndex(trading_days)
    all_days = pd.date_range(trading_days[0], trading_days[-1], freq="D")
    thursdays = all_days[all_days.dayofweek == THURSDAY]
    position = trading_days.searchsorted(thursdays, side="right") - 1
    return trading_days[position[position >= 0]].unique()


def ism_dates(trading_days):
    """The first trading day of every month."""
    days = pd.Series(pd.DatetimeIndex(trading_days))
    return pd.DatetimeIndex(days.groupby(days.dt.to_period("M")).min())


def advance_gdp_dates(raw):
    """First publication day of each quarter's output figure (GNP, then GDP)."""
    first = raw[raw["series_id"].isin(["GNP", "GDP"])].copy()
    is_gdp_quarter = first["observation_date"] >= FIRST_GDP_QUARTER
    first = first[(first["series_id"] == "GDP") == is_gdp_quarter]
    lag = (first["release_date"] - first["observation_date"]).dt.days
    first = first[lag.between(0, MAX_DAYS_FROM_QUARTER_START)]
    return pd.DatetimeIndex(first["release_date"].sort_values().unique())


def ppi_dates(raw):
    """PPI release days: finished goods while it exists, all commodities afterwards."""
    main = raw.loc[raw["series_id"] == pull.VINTAGE_SERIES["PPI"], "release_date"]
    later = raw.loc[raw["series_id"] == pull.PPI_AFTER_2016, "release_date"]
    if not main.empty:
        later = later[later > main.max()]
    return pd.DatetimeIndex(pd.concat([main, later]).sort_values().unique())


def build_macro_release_dates(raw, start_date=START_DATE, end_date=END_DATE):
    """Return the tidy table of release dates: one row per (date, event)."""
    trading_days = nyse_trading_days(start_date, end_date)
    dates = {
        event: pd.DatetimeIndex(raw.loc[raw["series_id"] == series_id, "release_date"].unique())
        for event, series_id in pull.VINTAGE_SERIES.items()
    }
    dates["PPI"] = ppi_dates(raw)
    dates["GDPADV"] = advance_gdp_dates(raw)
    dates["INCLM"] = weekly_claims_dates(trading_days)
    dates["ISM"] = ism_dates(trading_days)

    out = pd.concat(
        [pd.DataFrame({"date": dates[event], "event": event}) for event in EVENTS],
        ignore_index=True,
    )
    out = out[out["date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))]
    return out.sort_values(["date", "event"]).reset_index(drop=True)


def load_macro_release_dates(data_dir=DATA_DIR):
    """Load the cleaned table written by running this module as a script."""
    return pd.read_parquet(Path(data_dir) / CLEAN_FILE)


if __name__ == "__main__":
    clean = build_macro_release_dates(pull.load_macro_release_dates_raw())
    clean.to_parquet(DATA_DIR / CLEAN_FILE)
    print(f"Saved {len(clean):,} rows to {DATA_DIR / CLEAN_FILE}")
    print(clean.groupby("event")["date"].agg(["min", "max", "count"]).to_string())
