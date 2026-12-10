"""
What this pulls:
- The date of every scheduled FOMC meeting from 1960 on, scraped from the Federal
  Reserve's website, since the FOMC calendar isn't available through the FRED API.
  - 1960-2020: one historical-materials page per year (fomchistoricalYYYY.htm).
  - 2021 on: the current calendar page (fomccalendars.htm), including next year's
    tentative dates.
- A meeting's date is its last day, the day the decision is announced.

How a meeting counts as scheduled (following Lucca and Moench 2015):
- Meetings labeled "unscheduled" are left out.
- Before Greenbooks began (June 1964), conference calls are left out.
- June 1964 to April 2010: scheduled if a Greenbook was prepared for it.
- After that: scheduled if a Tealbook (the Greenbook's successor) was prepared.
- On the calendar page, notation votes and unscheduled meetings are left out.

Exceptions (filter_exceptions):
- Dropped, as in the paper: the five 1994 meetings before the sample starts in
  September; four dates with early discount-rate news (footnote 5: 1968-12-17,
  1979-09-18, 1979-10-06, 1990-12-18); 1996-03-26 (statement released in the
  morning); and 1998-07-01 (no intraday data in the paper).
- Added back: 1965-10-12, scheduled but with no Greenbook archived (the Sep 28,
  1965 agenda confirms it).
- Result: 524 meetings in 1960-2011 and 131 in Sep 1994 - Mar 2011, as in the paper
  (1980-2011 gives 245 against the paper's 244).

Release times (schedule_release_times), used to end the pre-FOMC window:
- None before September 1994 (no statements were released).
- 2:15pm ET from September 1994; 12:30pm on the eight press-conference days of
  2011-12; 2:00pm from March 2013.

Checks robots.txt first and waits at least 5 seconds between requests.
Saves DATA_DIR/fomc_scheduled_meetings.csv (meeting_date, scheduled_release_time).
"""

import time
from pathlib import Path
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup

from settings import config

# Path to the data directory to store pull output
DATA_DIR = Path(config("DATA_DIR"))

# URLs for the Federal Reserve Website Pulls
# Because this data isn't in the scope of the FRED API, this pull is done through web requests
BASE_URL = "https://www.federalreserve.gov"
ROBOTS_URL = BASE_URL + "/robots.txt"
HISTORICAL_URL = BASE_URL + "/monetarypolicy/fomchistorical{year}.htm" # {year} is filled in later
CALENDAR_URL = BASE_URL + "/monetarypolicy/fomccalendars.htm"
CSV_NAME = "fomc_scheduled_meetings.csv"

DEFAULT_DELAY = 5.0
delay = DEFAULT_DELAY # Default delay between requests, in seconds
TIMEOUT = 30.0 # Time before connection and read times out, in seconds
session = requests.Session()

# The date when the FOMC started distributing Greenbooks before meetings
GREENBOOK_START = pd.Timestamp("1964-06-17")
# The date when the FOMC stopped using Greenbooks, calling them "Tealbooks" after they merged with Bluebooks
GREENBOOK_END = pd.Timestamp("2010-04-28")

# Initializes dataframe for scheduled FOMC meetings
scheduled_meetings = pd.DataFrame(columns=["meeting_date"])


def robots():
    """
    Read the robots.txt file to implement desired delay time if applicable.
    Note: Not currently applicable. federalreserve.gov answers this with a 404 HTML page.
    The purpose is to catch a robots.txt file in case one is added for webscraping guidance.
    """
    global delay
    response = session.get(ROBOTS_URL, timeout=TIMEOUT)
    content_type = response.headers.get("Content-Type", "")

    # Delay uses the default setting. No guidance found.
    if response.status_code != 200 or not content_type.startswith("text/plain"):
        delay = DEFAULT_DELAY
        return delay

    parser = RobotFileParser()
    parser.parse(response.text.splitlines())

    # Checks to ensure this type of request is permitted.
    for url in (HISTORICAL_URL.format(year=1960), CALENDAR_URL):
        if not parser.can_fetch("*", url):
            raise PermissionError("Fetching the FOMC pages in this manner is disallowed.")

    # Sets the delay to whichever is higher: the program's default delay or the Federal Reserve's preferred delay
    candidates = [DEFAULT_DELAY]
    crawl_delay = parser.crawl_delay("*")
    if crawl_delay is not None:
        candidates.append(float(crawl_delay))
    request_rate = parser.request_rate("*")
    if request_rate is not None:
        candidates.append(request_rate.seconds / request_rate.requests)
    delay = max(candidates)
    return delay


def pull_dates():
    """
    Pulls the dates for the scheduled FOMC meetings over the relevant sample period.
    """

    # Loops over years in the range that the Federal Reserve stores as "historical materials"
    for y in range(1960, 2021):
        url = HISTORICAL_URL.format(year=y)
        # raise_for_status() stops the run with an error on any 4xx/5xx response.
        response = session.get(url, timeout=TIMEOUT)
        response.raise_for_status()
        time.sleep(delay)

        # Turns the html into a navigable tree
        soup = BeautifulSoup(response.text, "lxml")
        article = soup.find(id="article")

        # Each meeting heading is an <h5>.
        for h5 in article.find_all("h5"):
            heading = " ".join(h5.get_text().split())

            # Splits the date(s) into months and days
            label, year_text = heading.rsplit(" - ", 1)
            words = label.split()
            month_text = words[0]
            day_text = words[1]

            # The meeting_date is the meeting's final day. Headings come in three shapes:
            #   "March 15 Meeting"              -> one day
            #   "January 28-29 Meeting"         -> end day after the hyphen, same month
            #   "June 30-July 1 Meeting"        -> end month and day after the hyphen
            #   "Jan/Feb 31-1 Meeting"          -> end month after the slash
            end_month = month_text.split("/")[-1]
            end_day = day_text
            if "-" in day_text:
                after_hyphen = day_text.split("-")[1]
                if after_hyphen.isdigit():
                    end_day = after_hyphen
                else:
                    end_month = after_hyphen
                    end_day = words[2]

            meeting_date = pd.Timestamp(f"{end_month[:3]} {end_day} {year_text}")

            # Parses the box holding meeting documents
            panel = h5.find_parent("div", class_="panel")
            panel_text = panel.get_text(" ").lower() if panel is not None else ""
            label_text = label.lower()

            # Some unscheduled meetings are marked as "unscheduled"
            if "unscheduled" in label_text:
                scheduled = False
            # Several unscheduled meetings are labeled as "conference call" as outlined in Lucca and Moench (2015)
            elif meeting_date < GREENBOOK_START:
                scheduled = "conference call" not in label_text
            # The absense of a Greenbook document for briefing is used as evidence of a non-scheduled meeting as outlined in Lucca and Moench (2015)
            # There is one notable exception to the rule, added back in later.
            elif meeting_date <= GREENBOOK_END:
                scheduled = "greenbook" in panel_text
            # After GREENBOOK_END, "tealbook" is the relevant flag
            else:
                scheduled = "tealbook" in panel_text

            if scheduled:
                scheduled_meetings.loc[len(scheduled_meetings)] = [meeting_date]

    # Checks the CALENDAR_URL to search meeting information starting from the earliest date listed on this page, probably 5 years ago.
    # Note: 2027 dates are tentative and subject to change, but are currently what the market is pricing in.
    response = session.get(CALENDAR_URL, timeout=TIMEOUT)
    response.raise_for_status()
    time.sleep(delay)
    soup = BeautifulSoup(response.text, "lxml")

    for h4 in soup.find_all("h4"):
        h4_words = h4.get_text().split()
        if len(h4_words) != 3 or h4_words[1:] != ["FOMC", "Meetings"]:
            continue
        year = int(h4_words[0])
        # Years before 2021 are skipped, since those come from the historical pages above.
        if year < 2021:
            continue

        year_box = h4.find_parent("div", class_="panel")
        for row in year_box.find_all("div", class_="fomc-meeting"):
            month_text = " ".join(row.find("div", class_="fomc-meeting__month").get_text().split())
            date_text = " ".join(row.find("div", class_="fomc-meeting__date").get_text().split())

            # Filters out the notation votes listed on the current slate of calendar dates
            if "notation vote" in date_text.lower():
                continue
            # Filters out the unscheduled flagged calendar meetings
            if "unscheduled" in date_text.lower():
                continue

            end_month = month_text.split("/")[-1]
            end_day = date_text.replace("*", "").split()[0].split("-")[-1]
            meeting_date = pd.Timestamp(f"{end_month[:3]} {end_day} {year}")
            scheduled_meetings.loc[len(scheduled_meetings)] = [meeting_date]

    scheduled_meetings["meeting_date"] = pd.to_datetime(scheduled_meetings["meeting_date"])
    scheduled_meetings.sort_values("meeting_date", inplace=True)
    scheduled_meetings.reset_index(drop=True, inplace=True)
    return scheduled_meetings


def schedule_release_times(df=scheduled_meetings):
    """
    While Lucca and Moench (2015) does include a table with some literal announcement release
    times, they rarely diverge significantly from the predicted time, and the small derivations
    are accounted for in the methodology (why the window ends at 2 rather than 2:15pm, the 
    scheduled release time for the original paper. This function assigns scheduled release times
    for the post-FOMC announcements, which started in 1994. Announcements excluded from the original paper
    will be excluded here as well.
    """

    # Lucca and Moench (2015) start their analysis in September, 1994.
    # From the start of their sample until April 2011, these are always scheduled for 2:15pm ET.
    first_215 = pd.Timestamp("1994-09-01")
    # On March 13, 2013, the Fed announced that announcements would be released at 2:00pm.
    # Our 24-hour window will reflect this, measuring from 1:45pm-1:45pm.
    first_200 = pd.Timestamp("2013-03-13")

    # Apr 2011-Jan 2013: statements at 12:30 pm on the 8 press-conference days, 2:15 pm otherwise

    # Meetings from Apr 2011-Jan 2013 with a press conference (12:30pm announcement release)
    press_conference_days = pd.to_datetime([
        "2011-04-27",
        "2011-06-22",
        "2011-11-02",
        "2012-01-25",
        "2012-04-25",
        "2012-06-20",
        "2012-09-13",
        "2012-12-12",
    ])

    dates = df["meeting_date"]
    # There is not a time for announcement releases by default; before 1994 there were no announcements.
    df["scheduled_release_time"] = pd.NaT

    # Includes the times in datetime format for the 2:15 release series
    at_215 = (dates >= first_215) & (dates < first_200)
    df.loc[at_215, "scheduled_release_time"] = dates[at_215] + pd.Timedelta(hours=14, minutes=15)

    # Processes the 12:30 release series from the unique 8 dates
    at_1230 = dates.isin(press_conference_days)
    df.loc[at_1230, "scheduled_release_time"] = dates[at_1230] + pd.Timedelta(hours=12, minutes=30)

    # Processes the dates in March 2013 and later with a 2pm announcement release
    at_200 = dates >= first_200
    df.loc[at_200, "scheduled_release_time"] = dates[at_200] + pd.Timedelta(hours=14)

    df["scheduled_release_time"] = pd.to_datetime(df["scheduled_release_time"])
    return df


def filter_exceptions(df=scheduled_meetings):
    """
    Filters the scheduled meeting dates that are excluded from Lucca and Moench (2015) out.
    Also adds the one scheduled meeting that was mishandled by the filters and manually verified.
    """

    # These five dates are excluded by Lucca and Moench (2015); the full intraday analysis begins in September 1994
    exceptions_1994 = pd.to_datetime(
        ["04-02-1994", "22-03-1994", "17-05-1994", "06-07-1994", "16-08-1994"],
        format="%d-%m-%Y",
    )

    # Footnote 5 in Lucca and Moench (2015) lists these four dates to exclude because
    # discount rate decisions were released early, giving markets more information than
    # normal before the FOMC meeting.
    exceptions_paper = pd.to_datetime(
        ["17-12-1968", "18-09-1979", "06-10-1979", "18-12-1990"],
        format="%d-%m-%Y",
    )

    # Lucca and Moench (2015) exclude this date as the announcement was released early
    # to accomodate the Chairman testifying to Congress later that day.
    exception_1996 = pd.to_datetime(["26-03-1996"], format="%d-%m-%Y")

    # Lucca and Moench (2015) exclude this date due to missing intraday data.
    exception_1998 = pd.to_datetime(["01-07-1998"], format="%d-%m-%Y")

    exceptions = (
        exceptions_1994.append(exceptions_paper).append(exception_1996).append(exception_1998)
    )

    # Manually verified: the September 28th, 1965 agenda mentions "confirmation
    # of data for next meeting (October 12, 1965)". It was scheduled but there is no
    # Greenbook archive. There is some Greenbook-related discussion in the Minutes.
    inclusions = pd.to_datetime(["12-10-1965"], format="%d-%m-%Y")

    for meeting_date in inclusions:
        df.loc[len(df), "meeting_date"] = meeting_date

    df.drop(df.index[df["meeting_date"].isin(exceptions)], inplace=True)
    df.sort_values("meeting_date", inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


def schedule_to_csv(df=scheduled_meetings, path=DATA_DIR / CSV_NAME):
    """
    Sends the schedule to a csv file.
    Parameters:
        df: DataFrame containing all scheduled FOMC meetings
        path: str containing the path to the data directory for storage
    Returns:
        path: str with the path where the csv is stored
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


if __name__ == "__main__":
    # Runs the full script for the scheduled FOMC meeting date pull, outputting to a csv
    robots()
    pull_dates()
    schedule_release_times()
    filter_exceptions()
    schedule_to_csv()
