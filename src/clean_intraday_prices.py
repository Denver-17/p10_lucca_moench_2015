"""Clean intraday minute bars into one row per trading day.

Reads the SPY (TAQ) and E-mini (Databento) one-minute bars and keeps, for each
trading day, the price at the open (9:30), at 2pm, and at the close (4pm),
plus total volume in regular trading hours. All times are US Eastern.

It also keeps price_pre, the price at the end of the day's pre-announcement
window (window_end). The paper ends that window at 2pm, 15 minutes before the
2:15pm statement. After March 2011 statements are not always released at 2:15pm,
so the window ends 15 minutes before the release time in force:
  - on a scheduled meeting day, 15 minutes before that meeting's own release time
    (12:15pm for a 12:30pm release, 1:45pm for a 2:00pm release);
  - on every other day, 2pm until the first 2:00pm release (March 2013), and
    1:45pm from that day on.
Through March 2011 every release is at 2:15pm, so price_pre equals price_2pm and
the replication is not affected. Consecutive windows never overlap or leave a gap.

The E-mini series is a continuous series: it follows the most traded contract and
switches to the next one every quarter. The two contracts have different prices, so
the day's contract (column contract) is kept, and calc_intraday_window_returns.py
leaves out every return that would be measured across two contracts.

Reads the release times from DATA_DIR/fomc_scheduled_meetings.csv.
Saves DATA_DIR/clean_intraday_prices.parquet.
"""

from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))

MARKET_OPEN = time(9, 30)
OPEN_CUTOFF = time(9, 31)
TWO_PM_CUTOFF = time(14, 0)
CLOSE_CUTOFF = time(16, 1)
# The pre-announcement window ends this long before the scheduled release.
GAP_BEFORE_RELEASE = pd.Timedelta(minutes=15)


def load_spy_bars(data_dir=DATA_DIR):
    """Load SPY one-minute bars (timestamps are already in US Eastern time)."""
    files = sorted((data_dir / "taq_spy_minute").glob("*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.rename(columns={"last_price": "price"})
    df[["price", "volume"]] = df[["price", "volume"]].astype(float)
    return df[["minute", "price", "volume"]]


def load_es_bars(data_dir=DATA_DIR):
    """Load E-mini one-minute bars and convert timestamps from UTC to US Eastern."""
    files = sorted((data_dir / "databento_es_minute").glob("*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    eastern = df["ts_event"].dt.tz_convert("America/New_York")
    df["minute"] = eastern.dt.tz_localize(None)
    df = df.rename(columns={"close": "price", "instrument_id": "contract"})
    df[["price", "volume", "contract"]] = df[["price", "volume", "contract"]].astype(float)
    return df[["minute", "price", "volume", "contract"]]


def get_price_at_time(bars, cutoff):
    """Return each day's last price before a clock time (e.g. the price as of 2pm)."""
    before = bars[bars["minute"].dt.time < cutoff]
    return before.groupby(before["minute"].dt.date)["price"].last()


def load_release_times(data_dir=DATA_DIR):
    """Return the scheduled release time of each announcement, indexed by meeting day."""
    calendar = pd.read_csv(
        data_dir / "fomc_scheduled_meetings.csv",
        parse_dates=["meeting_date", "scheduled_release_time"],
    )
    calendar = calendar.dropna(subset=["scheduled_release_time"])
    return calendar.set_index("meeting_date")["scheduled_release_time"]


def calc_window_ends(days, release_times):
    """Return, for each day, the time at which its pre-announcement window ends.

    days: the trading days. release_times: release timestamps indexed by meeting day.
    """
    days = pd.DatetimeIndex(days)
    at_2pm = release_times[release_times.dt.time == TWO_PM_CUTOFF]
    first_2pm_release = at_2pm.index.min() if len(at_2pm) else pd.Timestamp.max
    usual_release = np.where(days >= first_2pm_release, "14:00:00", "14:15:00")
    release = pd.Series(days + pd.to_timedelta(usual_release), index=days)
    own_release = release_times[release_times.index.isin(days)]
    release.loc[own_release.index] = own_release
    return release - GAP_BEFORE_RELEASE


def get_price_at_window_end(bars, window_ends):
    """Return each day's last price before the end of its pre-announcement window."""
    day = bars["minute"].dt.normalize()
    before = bars[bars["minute"] < day.map(window_ends)]
    return before.groupby(before["minute"].dt.date)["price"].last()


def build_daily_prices(bars, release_times):
    """Return one row per day: open, 2pm, window-end and close prices, and volume."""
    bars = bars.sort_values("minute")
    clock = bars["minute"].dt.time
    bars = bars[(clock >= MARKET_OPEN) & (clock < CLOSE_CUTOFF)]
    daily = pd.DataFrame(
        {
            "price_open": get_price_at_time(bars, OPEN_CUTOFF),
            "price_2pm": get_price_at_time(bars, TWO_PM_CUTOFF),
            "price_close": get_price_at_time(bars, CLOSE_CUTOFF),
            "volume": bars.groupby(bars["minute"].dt.date)["volume"].sum(),
        }
    )
    daily.index = pd.to_datetime(daily.index)
    window_ends = calc_window_ends(daily.index, release_times)
    daily["price_pre"] = get_price_at_window_end(bars, window_ends)
    daily["window_end"] = window_ends
    # The contract the day's prices belong to (futures only; missing for SPY).
    if "contract" in bars.columns:
        daily["contract"] = bars.groupby(bars["minute"].dt.date)["contract"].last()
    else:
        daily["contract"] = np.nan
    return daily.rename_axis("date").reset_index()


if __name__ == "__main__":
    release_times = load_release_times()
    spy = build_daily_prices(load_spy_bars(), release_times).assign(source="spy")
    es = build_daily_prices(load_es_bars(), release_times).assign(source="es")
    es = es[es["date"].isin(spy["date"])]
    df = pd.concat([spy, es], ignore_index=True)
    df.to_parquet(DATA_DIR / "clean_intraday_prices.parquet")
    print(df.groupby("source")["date"].agg(["min", "max", "count"]))
    moved = df[(df["source"] == "spy") & (df["window_end"].dt.time != TWO_PM_CUTOFF)]
    print("Days whose window does not end at 2pm, by end time:")
    print(moved["window_end"].dt.strftime("%H:%M").value_counts().to_string())

    