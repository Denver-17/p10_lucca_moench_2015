"""FOMC dates used by the replication tables and figures.

Reads the calendar of scheduled FOMC meetings built by pull_fomc_dates.py
(one row per scheduled meeting; the date is the last day of the meeting, which
is the announcement day from 1994 on). Also lists the days that Lucca and
Moench (2015) remove from their sample.
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
CALENDAR_FILE = "fomc_scheduled_meetings.csv"

# Days the paper drops from the regression sample altogether (they are not
# treated as ordinary non-FOMC days).
EXCLUDED_DATES = pd.to_datetime(
    [
        # Footnote 5: discount rate decision released on the meeting day
        "1968-12-17",
        "1979-09-18",
        "1979-10-06",
        "1990-12-18",
        # Table B.1: scheduled meetings of 1994 before the sample starts in September
        "1994-02-04",
        "1994-03-22",
        "1994-05-17",
        "1994-07-06",
        "1994-08-16",
        # Footnote 7: statement released in the morning
        "1996-03-26",
        # Section 3: intraday data missing in the paper
        "1998-07-01",
    ]
)


def load_announcement_dates(start="2003-09-01", end="2011-03-31"):
    """Return the scheduled FOMC dates between start and end as a DatetimeIndex.

    The default range is the part of the paper's sample for which we have
    intraday SPY prices (September 2003 to March 2011, 61 meetings).
    """
    calendar = pd.read_csv(DATA_DIR / CALENDAR_FILE, parse_dates=["meeting_date"])
    dates = calendar["meeting_date"]
    return pd.DatetimeIndex(dates[dates.between(start, end)])
