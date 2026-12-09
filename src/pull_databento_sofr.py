"""
Pull daily settlement prices of 3-month SOFR futures (SR3) from Databento.

Used by pull_futures.py to extend the Datastream SOFR table, which stops in early
April 2026. Same output shape as the Datastream pull: date, expiry, settle (futures
price, 100 minus the implied rate), one row per contract and day.

Databento dataset GLBX.MDP3, parent symbol SR3.FUT:
  - schema "definition" gives each contract's raw_symbol and expiration. Only
    outright contracts are kept (symbols such as SR3H6; spreads are dropped).
  - schema "statistics", stat_type 3 is the settlement price. `ts_ref` is already
    the trade date (midnight UTC). A day's settlement can arrive more than once
    (preliminary and final records carry the same price), so the last record by
    arrival time is kept. Non-positive prices are bad records and are dropped.
  - `expiration` is the last trading day, a business day before the third Wednesday
    that Datastream uses. clean_futures.py treats expiries in the same month as one
    contract, so the two sources stack without any date matching here.

We checked this against Datastream over 2026-03-25 to 2026-04-03: all 352 contract-days
present in both had identical prices.

Before each download the price is checked, and a request that fails with a server
error is tried again (see databento_tools.py).

Requires DATABENTO_API_KEY in .env.
"""

import re

import pandas as pd

from databento_tools import assert_request_is_free, with_retries

DATASET = "GLBX.MDP3"
PARENT_SYMBOL = "SR3.FUT"
SETTLEMENT_STAT_TYPE = 3
OUTRIGHT = re.compile(r"^SR3[FGHJKMNQUVXZ]\d+$")


def _month_ranges(start, end):
    """Split [start, end) into calendar-month pieces to keep each request small."""
    edges = list(pd.date_range(start, end, freq="MS"))
    edges = [pd.Timestamp(start)] + [e for e in edges if e > pd.Timestamp(start)] + [pd.Timestamp(end)]
    return [(a, b) for a, b in zip(edges[:-1], edges[1:]) if a < b]


def pull_sofr_settlements(client, start_date, end_date):
    """Daily SR3 settlements with trade date from start_date through end_date.

    client is a databento.Historical. Returns a DataFrame with columns date, expiry,
    settle, sorted by date and expiry. The request runs two days past end_date so the
    final records for the last day (which arrive the next morning) are included.
    """
    start = pd.Timestamp(start_date).normalize()
    last = pd.Timestamp(end_date).normalize()
    pieces = []
    for a, b in _month_ranges(start, last + pd.Timedelta(days=2)):
        kwargs = dict(
            dataset=DATASET,
            symbols=[PARENT_SYMBOL],
            stype_in="parent",
            start=a.strftime("%Y-%m-%d"),
            end=b.strftime("%Y-%m-%d"),
        )
        month = f"SOFR futures {kwargs['start']} to {kwargs['end']}"
        for schema in ("definition", "statistics"):
            assert_request_is_free(client, f"{month} ({schema})", schema=schema, **kwargs)
        defs = with_retries(client.timeseries.get_range, schema="definition", **kwargs)
        defs = defs.to_df().reset_index()
        defs = defs[defs["raw_symbol"].astype(str).str.match(OUTRIGHT)]
        defs = defs.sort_values("ts_recv").drop_duplicates("instrument_id", keep="last")
        expiry = (
            pd.to_datetime(defs["expiration"])
            .dt.tz_convert("America/Chicago")
            .dt.tz_localize(None)
            .dt.normalize()
        )
        defs = defs.assign(expiry=expiry)[["instrument_id", "expiry"]]

        stats = with_retries(client.timeseries.get_range, schema="statistics", **kwargs)
        stats = stats.to_df().reset_index()
        stats = stats[stats["stat_type"] == SETTLEMENT_STAT_TYPE]
        stats = stats[stats["ts_ref"].notna() & (stats["price"] > 0)]  # drop bad zero prices
        stats = stats.merge(defs, on="instrument_id")
        stats = stats.assign(date=pd.to_datetime(stats["ts_ref"]).dt.tz_localize(None).dt.normalize())
        pieces.append(stats[["date", "expiry", "price", "ts_recv"]])
    if not pieces:
        raise RuntimeError("No SOFR settlement statistics requested")
    out = pd.concat(pieces)
    out = out.sort_values("ts_recv").groupby(["date", "expiry"], as_index=False).tail(1)
    out = out[(out["date"] >= start) & (out["date"] <= last)]
    if out.empty:
        raise RuntimeError(f"No SOFR settlements returned from Databento for {start.date()} to {last.date()}")
    out = out.rename(columns={"price": "settle"})[["date", "expiry", "settle"]]
    out["settle"] = out["settle"].astype(float)
    return out.sort_values(["date", "expiry"]).reset_index(drop=True)
