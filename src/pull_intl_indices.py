"""
Pull raw daily closing levels of seven international stock indices (Part 4).

The paper (Lucca and Moench 2015) takes these from Bloomberg: DAX, FTSE 100,
CAC 40, IBEX 35, SMI, TSX and Nikkei 225, close-to-close, in local currency. We
use Refinitiv Datastream through WRDS (library tr_ds_equities, table ds2indexdata),
column pi_ (the index level). Datastream's history is long enough to cover the
paper's post-1980 panel for all seven indices, which Yahoo Finance was not.

Which Datastream series (dsindexcode) is used for each index:
    dax     13095  DAXINDX  DAX PERFORMANCE (dividends reinvested). The paper calls
                            its returns ex-dividend, but its DAX mean (0.028) matches
                            this series (about 0.027 here) and not the 'KURS' price
                            index 13090 (about 0.015), which also only starts in Dec
                            1987. So the performance DAX is used for the whole sample.
                            The other six indices are price indices, as in the paper.
    ftse    36888  FTSE100  FTSE 100. Monthly before 1984, so kept from 1984 (DAILY_FROM).
    cac     35252  FRCAC40  CAC 40
    ibex    37778  IBEX35I  IBEX 35
    smi     47832  SWISSMI  Swiss Market Index
    tsx     48552  TTOCOMP  S&P/TSX Composite. Monthly before 1969, so kept from 1969.
    nikkei  38502  JAPDOWA  Nikkei 225 Stock Average
Index levels are in local currency. The date is the market's own local trading date.

This module only downloads. No cleaning: levels are kept as downloaded, with each
market's own holidays left as gaps. Returns are computed in clean_other_series.py.

Requires WRDS access and WRDS_USERNAME in .env. Run as a script:
    python ./src/pull_intl_indices.py
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
START_DATE = config("START_DATE")
END_DATE = config("END_DATE")

# Column name used throughout the project -> Datastream dsindexcode.
INDEX_CODES = {
    "dax": 13095,
    "ftse": 36888,
    "cac": 35252,
    "ibex": 37778,
    "smi": 47832,
    "tsx": 48552,
    "nikkei": 38502,
}
INDEX_COLUMNS = list(INDEX_CODES)

# Datastream stores some series monthly before a certain date. Monthly rows would
# become month-long "daily" returns downstream, so rows before these dates are dropped.
DAILY_FROM = {"ftse": "1984-01-01", "tsx": "1969-01-01"}


def pull_index_levels(start_date=START_DATE, end_date=END_DATE, db=None):
    """Download daily index levels, one column per index in INDEX_CODES.

    db is an open wrds.Connection. If it is None, one is opened with WRDS_USERNAME
    from the configuration and closed again afterwards. Raises if an index has no data.
    """
    own_connection = db is None
    if own_connection:
        import wrds  # imported here so importing this module needs no WRDS access

        db = wrds.Connection(wrds_username=config("WRDS_USERNAME"))
    start = pd.Timestamp(start_date).strftime("%Y-%m-%d")
    end = pd.Timestamp(end_date).strftime("%Y-%m-%d")
    closes = {}
    try:
        for name, code in INDEX_CODES.items():
            frame = db.raw_sql(
                f"""
                select valuedate as date, pi_ as level
                from tr_ds_equities.ds2indexdata
                where dsindexcode = {int(code)}
                  and valuedate between '{start}' and '{end}'
                  and pi_ is not null
                order by valuedate
                """,
                date_cols=["date"],
            )
            if frame.empty:
                raise RuntimeError(f"No data returned for {name} (dsindexcode {code})")
            level = frame.set_index("date")["level"].astype(float)
            level.index = pd.DatetimeIndex(level.index).normalize()
            if name in DAILY_FROM:
                level = level[level.index >= pd.Timestamp(DAILY_FROM[name])]
            closes[name] = level[~level.index.duplicated(keep="last")]
    finally:
        if own_connection:
            db.close()
    levels = pd.DataFrame(closes).sort_index()[INDEX_COLUMNS]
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
