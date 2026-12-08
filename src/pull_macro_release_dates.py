"""Pull the release dates of U.S. macroeconomic data from FRED/ALFRED.

Table 7 of Lucca and Moench (2015) asks whether stocks also rise before other
major data releases, so it needs the days on which those releases came out.
The paper does not name its source for these dates. We take them from ALFRED,
the St. Louis Fed's archive of data vintages, through the FRED API.

Two kinds of request:
  - Monthly releases (employment report, industrial production, housing starts,
    PPI, CPI, personal income): the "vintage dates" of one series from the
    release, which are the days on which that series was published or revised.
  - GDP: the day each quarter's figure was first published, which is the advance
    estimate. GNP is pulled as well, because GNP was the headline figure until
    the end of 1991.
Weekly initial claims and the ISM index are not pulled: ALFRED has claims vintages
only from 2009 and no longer carries ISM data. Their dates are built from a
calendar rule in clean_macro_release_dates.py.

This module only downloads. Requires FRED_API_KEY in .env (free, from
https://fredaccount.stlouisfed.org/apikeys).
    python ./src/pull_macro_release_dates.py
"""

from pathlib import Path

import pandas as pd
import requests

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
FRED_API = "https://api.stlouisfed.org/fred"
RAW_FILE = "macro_release_dates_fred.parquet"

# Event name used in Table 7 -> FRED series whose vintage dates mark the release.
# PPIFGS is the PPI for finished goods, the headline PPI over the paper's sample.
VINTAGE_SERIES = {
    "NFPAY": "PAYEMS",
    "IP": "INDPRO",
    "HS": "HOUST",
    "PPI": "PPIFGS",
    "CPI": "CPIAUCSL",
    "PI": "PI",
}
# PPIFGS was discontinued in January 2016. After that the PPI release is dated with
# the PPI for all commodities, which comes out in the same release.
PPI_AFTER_2016 = "PPIACO"
FIRST_RELEASE_SERIES = ["GNP", "GDP"]
# Asking for "initial release only" over all of real time returns, for every
# observation, the day it was first published.
INITIAL_RELEASE_ONLY = 4
ALL_REAL_TIME = {"realtime_start": "1776-07-04", "realtime_end": "9999-12-31"}


def fred_get(endpoint, series_id, api_key, **params):
    """Call one FRED API endpoint for one series and return the parsed JSON.

    The error message never includes the request URL, because the URL contains
    the API key.
    """
    response = requests.get(
        f"{FRED_API}/{endpoint}",
        params={"series_id": series_id, "api_key": api_key, "file_type": "json", **params},
        timeout=60,
    )
    if response.status_code != 200:
        raise RuntimeError(
            f"FRED request {endpoint} failed for {series_id}: HTTP {response.status_code}"
        )
    return response.json()


def pull_vintage_dates(series_id, api_key):
    """Days on which a series was published or revised, as a sorted Series."""
    data = fred_get("series/vintagedates", series_id, api_key, limit=10000)
    return pd.to_datetime(pd.Series(data["vintage_dates"], dtype="object")).sort_values()


def pull_first_release_dates(series_id, api_key):
    """For each observation of a series, the day it was first published."""
    data = fred_get(
        "series/observations", series_id, api_key,
        output_type=INITIAL_RELEASE_ONLY, **ALL_REAL_TIME,
    )
    frame = pd.DataFrame(data["observations"])
    return pd.DataFrame(
        {
            "observation_date": pd.to_datetime(frame["date"]),
            "release_date": pd.to_datetime(frame["realtime_start"]),
        }
    )


def pull_macro_release_dates(api_key=None):
    """Download every series and stack them into one long table.

    Columns: series_id, release_date, observation_date. observation_date is the
    period the figure refers to; it is only known for the first-release series
    and is NaT for the vintage-date series.
    """
    if api_key is None:
        api_key = config("FRED_API_KEY")
    pieces = []
    for series_id in [*VINTAGE_SERIES.values(), PPI_AFTER_2016]:
        dates = pull_vintage_dates(series_id, api_key)
        pieces.append(
            pd.DataFrame(
                {"series_id": series_id, "release_date": dates.values, "observation_date": pd.NaT}
            )
        )
    for series_id in FIRST_RELEASE_SERIES:
        pieces.append(pull_first_release_dates(series_id, api_key).assign(series_id=series_id))
    out = pd.concat(pieces, ignore_index=True)
    out["observation_date"] = pd.to_datetime(out["observation_date"])
    return out[["series_id", "release_date", "observation_date"]]


def load_macro_release_dates_raw(data_dir=DATA_DIR):
    """Load the parquet file written by running this module as a script."""
    return pd.read_parquet(Path(data_dir) / RAW_FILE)


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw = pull_macro_release_dates()
    raw.to_parquet(DATA_DIR / RAW_FILE)
    print(f"Saved {len(raw):,} rows to {DATA_DIR / RAW_FILE}")
    print(raw.groupby("series_id")["release_date"].agg(["min", "max", "count"]).to_string())
