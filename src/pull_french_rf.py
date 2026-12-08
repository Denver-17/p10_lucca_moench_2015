"""Pull the daily risk-free rate from Ken French's data library.

Downloads the daily Fama-French three-factor file and keeps the market excess
return (mkt_rf) and the risk-free rate (rf), converted from percent to decimals.
Saves french_factors_daily.parquet in DATA_DIR.
"""

import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

from settings import config

DATA_DIR = Path(config("DATA_DIR"))

URL = (
    "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    "F-F_Research_Data_Factors_daily_CSV.zip"
)


def pull_french_factors_daily(url=URL):
    """Return the daily Fama-French factors and risk-free rate, in decimals."""
    response = requests.get(url, headers={"User-Agent": "p10-replication"}, timeout=60)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        text = archive.read(archive.namelist()[0]).decode("utf-8")

    rows = [line.split(",") for line in text.splitlines() if line[:8].isdigit()]
    factors = ["mkt_rf", "smb", "hml", "rf"]
    df = pd.DataFrame(rows, columns=["date"] + factors)
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%d")
    df[factors] = df[factors].astype(float)
    # French marks missing values with -99.99 or -999. The daily factor file has
    # none, but they are set to NaN here so they could never pass as returns.
    df[factors] = df[factors].where(df[factors] > -99) / 100
    return df


if __name__ == "__main__":
    df = pull_french_factors_daily()
    df.to_parquet(DATA_DIR / "french_factors_daily.parquet")
    print(len(df), df["date"].min().date(), df["date"].max().date())
    print(df.tail(3))
    