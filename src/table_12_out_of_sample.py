"""Table 12 of Lucca and Moench (2015): could investors have seen the drift in real time?

The pre-FOMC dummy regression of Table 4 is re-estimated on samples that end at
the first FOMC meeting of 1990, 1995, 2000, 2005 and 2010, using only data
available up to that day. Four ways of choosing the data:
  - rolling window of the last five years;
  - rolling window of the last ten years;
  - all data since 1960, with weights that halve every five years of age;
  - all data since 1960, with weights that halve every ten years of age.
The table reports the dummy coefficient, its t-statistic (Huber-White standard
errors), the constant and the number of observations.

The dependent variable is the same as in Table 4: close-to-close excess return
before September 2003 and 2pm-to-2pm afterwards. Samples that end in 1990 use
only daily data, and the five-year window that ends in 2010 uses only intraday
data, so those are directly comparable with the paper.
"""

from pathlib import Path

import pandas as pd
import statsmodels.api as sm

from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from fomc_regression import add_event_dummy, format_table
from settings import config
from table_4_alternative_samples import build_return_series

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

FIRST_DAY = "1960-01-01"
LAST_DAY = "2011-03-31"
END_YEARS = [1990, 1995, 2000, 2005, 2010]
# The pre-FOMC return on this day is 9.5 percent, the largest in the sample.
# The paper drops it from its later analysis (footnote 26). Table 12 does not
# say so explicitly, but without this day we match both the observation count
# (1257) and the five-year estimate for 2010 (0.65), so we drop it here too.
OUTLIER_DATE = "2008-10-29"
# Panel name -> (kind, years): window length for "rolling", half-life for "exponential"
PANELS = {
    "Five years rolling": ("rolling", 5),
    "Ten years rolling": ("rolling", 10),
    "Five years exponential": ("exponential", 5),
    "Ten years exponential": ("exponential", 10),
}


def build_regression_data(last_day=LAST_DAY):
    """Daily excess returns with the pre-FOMC dummy, from 1960 to last_day."""
    returns = build_return_series()
    returns = returns[returns["date"].between(FIRST_DAY, last_day)]
    returns = returns[~returns["date"].isin(EXCLUDED_DATES)].dropna(subset=["rx"])
    returns = returns[returns["date"] != OUTLIER_DATE]
    fomc_dates = load_announcement_dates(start=FIRST_DAY, end=last_day)
    data = add_event_dummy(returns, fomc_dates, name="pre_fomc")
    return data, fomc_dates


def first_meeting_of_year(fomc_dates, year):
    """Date of the first scheduled FOMC meeting in a year."""
    return fomc_dates[fomc_dates.year == year].min()


def estimate(data, end, kind, years):
    """Estimate the dummy regression on data up to `end` for one panel."""
    sample = data[data["date"] <= end]
    if kind == "rolling":
        sample = sample[sample["date"] > end - pd.DateOffset(years=years)]
        weights = 1.0
    else:
        age_in_years = (end - sample["date"]).dt.days / 365.25
        weights = 0.5 ** (age_in_years / years)
    x = sm.add_constant(sample[["pre_fomc"]])
    fit = sm.WLS(sample["rx"], x, weights=weights).fit(cov_type="HC1")
    return {
        "pre-FOMC dummy": fit.params["pre_fomc"],
        "t-stat": fit.tvalues["pre_fomc"],
        "Const.": fit.params["const"],
        "Obs.": int(fit.nobs),
    }


def build_table(end_years=END_YEARS, last_day=LAST_DAY):
    """One block of four rows per panel, one column per end year."""
    data, fomc_dates = build_regression_data(last_day)
    blocks = {}
    for panel, (kind, years) in PANELS.items():
        columns = {
            str(year): estimate(data, first_meeting_of_year(fomc_dates, year), kind, years)
            for year in end_years
        }
        blocks[panel] = pd.DataFrame(columns)
    return pd.concat(blocks)


if __name__ == "__main__":
    table = build_table()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table.to_parquet(DATA_DIR / "table_12.parquet")
    printed = format_table(table, decimals=2)
    (OUTPUT_DIR / "table_12.tex").write_text(printed.to_latex())
    print(printed.to_string())
