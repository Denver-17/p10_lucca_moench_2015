"""
Pull daily settlement prices of 3-month Eurodollar and 3-month SOFR futures (Part 4).

The paper's ED4 is the fourth Eurodollar futures contract. Eurodollar futures were
retired in 2023, so after that the fourth SOFR (SR3) contract is used instead (see
clean_futures.py). Source: Refinitiv Datastream futures through WRDS, library tr_ds_fut.

Datastream classes (clscode) used:
    3907  "3 MTH EURODOLLAR COMP."   CME 3-month Eurodollar, composite of pit and
                                     electronic trading; daily settlements from 1981-12
                                     to June 2023. The separate pit class (1004) ends in
                                     2015 and the electronic class (3971) is incomplete
                                     before the late 1990s.
    4368  CME Three-Month SOFR      daily settlements from 2018-04-23 to 2026-04-03.
          Datastream's table stops there, so the rest of the sample is filled from
          Databento (pull_databento_sofr.py), which matched it exactly where they overlap.

One row per contract and day: date, expiry (the contract's last trading day) and
settle (the futures price, 100 minus the implied rate). From 2015 the Datastream
settlement table repeats each contract-day up to six times with identical prices
(only an unrelated field differs), so duplicates are collapsed here.

This module only downloads. Requires WRDS access and WRDS_USERNAME in .env, and
DATABENTO_API_KEY for the SOFR tail.
    python ./src/pull_futures.py
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")

FUTURES_CLASSES = {"ed": 3907, "sofr": 4368}


def pull_contract_settlements(clscode, start_date=START_DATE, end_date=END_DATE, db=None):
    """Daily settlements, one row per contract and day, for one Datastream class.

    Returns a DataFrame with columns date, expiry, settle. db is an open
    wrds.Connection; if it is None, one is opened and closed here.
    """
    own_connection = db is None
    if own_connection:
        import wrds  # imported here so importing this module needs no WRDS access

        db = wrds.Connection(wrds_username=config("WRDS_USERNAME"))
    start = pd.Timestamp(start_date).strftime("%Y-%m-%d")
    end = pd.Timestamp(end_date).strftime("%Y-%m-%d")
    try:
        contracts = db.raw_sql(
            f"""
            select futcode, lasttrddate as expiry
            from tr_ds_fut.wrds_contract_info
            where clscode = {int(clscode)} and lasttrddate is not null
            """,
            date_cols=["expiry"],
        )
        if contracts.empty:
            raise RuntimeError(f"No contracts found for Datastream class {clscode}")
        contracts["futcode"] = contracts["futcode"].astype(int)
        ids = ",".join(str(i) for i in contracts["futcode"])
        prices = db.raw_sql(
            f"""
            select futcode, date_ as date, max(settlement) as settle
            from tr_ds_fut.wrds_fut_contract
            where futcode in ({ids})
              and date_ between '{start}' and '{end}'
              and settlement is not null
            group by futcode, date_
            order by date_, futcode
            """,
            date_cols=["date"],
        )
    finally:
        if own_connection:
            db.close()
    if prices.empty:
        raise RuntimeError(f"No settlement prices returned for Datastream class {clscode}")
    prices["futcode"] = prices["futcode"].astype(int)
    out = prices.merge(contracts, on="futcode")[["date", "expiry", "settle"]]
    out["settle"] = out["settle"].astype(float)
    return out.sort_values(["date", "expiry"]).reset_index(drop=True)


def load_settlements(name, data_dir=DATA_DIR):
    """Load a parquet file written by running this module as a script (name: ed, sofr)."""
    return pd.read_parquet(Path(data_dir) / f"other_series_futures_{name}.parquet")


def extend_with_databento(settlements, end_date=END_DATE, client=None):
    """Append Databento SOFR settlements after the last date in `settlements`.

    Returns `settlements` unchanged if it already reaches end_date.
    """
    last = pd.Timestamp(settlements["date"].max()).normalize()
    if last >= pd.Timestamp(end_date).normalize():
        return settlements
    import pull_databento_sofr

    if client is None:
        import databento

        client = databento.Historical(config("DATABENTO_API_KEY"))
    tail = pull_databento_sofr.pull_sofr_settlements(
        client, last + pd.Timedelta(days=1), end_date
    )
    out = pd.concat([settlements, tail], ignore_index=True)
    return out.sort_values(["date", "expiry"]).reset_index(drop=True)


if __name__ == "__main__":
    import wrds

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = wrds.Connection(wrds_username=config("WRDS_USERNAME"))
    for name, clscode in FUTURES_CLASSES.items():
        settlements = pull_contract_settlements(clscode, db=connection)
        if name == "sofr":
            settlements = extend_with_databento(settlements)
        path = DATA_DIR / f"other_series_futures_{name}.parquet"
        settlements.to_parquet(path)
        print(
            f"{name}: saved {len(settlements):,} rows to {path} "
            f"({settlements['date'].min().date()} to {settlements['date'].max().date()})"
        )
    connection.close()
