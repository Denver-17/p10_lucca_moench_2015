"""Tests for the FedWatch replication. The offline tests rebuild CME's worked examples and each rule; the real-data tests compare against CME's published history and skip unless the panel and both CME files are in DATA_DIR."""

import csv
import re
from pathlib import Path

import pandas as pd
import pytest

from fedwatch_expansion import (
    build_frame,
    cum_probs,
    load_calendar,
    meetings_frame,
    next_meeting_probs,
    probability_tree,
    tree_frame,
)
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
# CME FedWatch daily history downloads from the FedWatch page. Kept out of the repo
# (CME's data); copy both into _data to run the real-data tests.
# https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html is the main site; find historical downloads under the left tab and download the matching CSVs to verify
CME_FILES = [DATA_DIR / "FedMeeting_20260916.csv", DATA_DIR / "FedMeetingHistory_20261208.csv"]
# Tolerance A: mean gap below 0.5 pt, worst day below 2.5 pts. One price tick is
# about 2.3 pts here. On 2026-12-02/03 settlements the gap was at most 0.0002 pts.
MAX_MEAN_GAP_PTS = 0.5
MAX_DAY_GAP_PTS = 2.5
# Full year: every row of both files, meetings through Jul 28, 2027. Sep and Nov 2027 wait.
# The Fed's page (refreshed CSV) lists Oct 27, 2027; CME's history doesn't.
LAST_TESTED_MEETING = pd.Timestamp("2027-07-28")
# On 2025-12-08 the 2026-12-09 meeting is 9 meetings ahead.
N_TESTED = 9
# The two files hold 1,323 (date, meeting) pairs up to Jul 28, 2027, meeting days excluded; this allows a few panel gaps.
MIN_COMPARISONS = 1250
# Lower end of the target range in bp, by the first date it applies (the day after the
# decision: on a meeting day CME still counts that meeting). 
TARGET_LOWER_BP = pd.Series([375, 350, 375], index=pd.to_datetime(["2025-10-30", "2025-12-11", "2026-09-17"]))


def make_panel(date, rates):
    """Builds a one-day panel of implied rates by contract month, for the offline tests."""
    return pd.DataFrame(
        {
            "date": pd.Timestamp(date),
            "contract_month": pd.to_datetime(list(rates)),
            "rate_settlement": list(rates.values()),
        }
    )


def calendar(*dates):
    """Builds a meeting calendar from the given dates, with the same additions as load_calendar."""
    return load_calendar(pd.Series(pd.to_datetime(list(dates))))


def month(df, contract_month):
    """Returns one contract month's row from a day's table."""
    return df.loc[df["contract_month"] == pd.Timestamp(contract_month)].iloc[0]


CAL_2022 = calendar("2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14")
CAL_2026 = calendar("2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09")
AUG_2026 = {"2026-08-01": 3.6325, "2026-09-01": 3.70, "2026-10-01": 3.78, "2026-11-01": 3.845}
OCTOBER_2026_START = (3.78 * 31 - 3.845 * 3) / 28


def test_cme_september_2022_example():
    """Checks CME's September 2022 worked example: a start of 2.335%, 2.9 hikes, and 10% / 90% for 50 / 75 bp."""
    df = build_frame(make_panel("2022-09-01", {"2022-09-01": 2.5525, "2022-10-01": 3.06}), CAL_2022)
    sep = month(df, "2022-09-01")
    assert sep["r_post"] == pytest.approx(3.06)
    assert sep["r_pre"] == pytest.approx(2.3350, abs=1e-4)
    assert sep["expected_hikes"] == pytest.approx(2.9)
    assert next_meeting_probs(sep) == pytest.approx({50: 10.0, 75: 90.0})


def test_cme_cumulative_example():
    """Checks CME's two-meeting example: 8.1% / 75.1% / 16.7% for 100 / 125 / 150 bp."""
    september = {"characteristic": 2.0, "mantissa": 0.9}
    # The article prints November 2022 as 81.0% / 19.0%, but its cumulative figures use 81.43% / 18.57%.
    november = {"characteristic": 2.0, "mantissa": 0.1857}
    tree = cum_probs(november, cum_probs(september))
    assert {k: round(v, 1) for k, v in tree.items()} == {100: 8.1, 125: 75.1, 150: 16.7}


def test_current_month_without_a_meeting_is_an_anchor():
    """Checks that a current month without a meeting is an anchor, so its price starts the next meeting, as in CME's history."""
    # On 2026-08-06 August has no meeting, so its own price starts September; September ends at October's start.
    df = build_frame(make_panel("2026-08-06", AUG_2026), CAL_2026)
    aug, sep = month(df, "2026-08-01"), month(df, "2026-09-01")
    assert aug["anchor"]
    assert sep["r_pre"] == pytest.approx(3.6325)
    assert sep["r_post"] == pytest.approx(OCTOBER_2026_START)
    hike = (OCTOBER_2026_START - 3.6325) / 0.25 * 100
    # abs=1e-3: step 5 rounds expected hikes to 5 decimals.
    assert next_meeting_probs(sep) == pytest.approx({0: 100 - hike, 25: hike}, abs=1e-3)


def test_first_meeting_of_a_pair_copies_its_end():
    """Checks that the first meeting of a pair takes its start from the anchor before and its end from the next month's start, without using its own price."""
    # On 2026-07-30 August is a full month ahead with no meeting. September starts at
    # August's price and ends at October's start; its own price is not used.
    rates = {"2026-07-01": 3.63, **AUG_2026}
    df = build_frame(make_panel("2026-07-30", rates), CAL_2026)
    sep, october = month(df, "2026-09-01"), month(df, "2026-10-01")
    assert not sep["backward"] and october["backward"]
    assert sep["r_pre"] == pytest.approx(3.6325)
    assert sep["r_post"] == pytest.approx(october["r_pre"])
    assert october["r_post"] == pytest.approx(3.845)


def test_lone_meeting_month_copies_both_sides():
    """Checks that a meeting month between two anchors takes its start from the anchor before and its end from the anchor after."""
    # No meeting in August or October 2022: September starts at August's price and ends at October's.
    cal = calendar("2022-07-27", "2022-09-21", "2022-11-02")
    rates = {"2022-07-01": 1.60, "2022-08-01": 2.33, "2022-09-01": 2.5525, "2022-10-01": 3.06}
    sep = month(build_frame(make_panel("2022-07-28", rates), cal), "2022-09-01")
    assert not sep["backward"]
    assert sep["r_pre"] == pytest.approx(2.33)
    assert sep["r_post"] == pytest.approx(3.06)
    assert sep["expected_hikes"] == pytest.approx(2.92)


def test_meeting_on_the_last_day_of_its_month():
    """Checks that a meeting on the last day of its month leaves that month at the old rate, so the move shows up in the next month."""
    # A January 31 meeting leaves no January days after it: January's start is its
    # average and the move shows up in February's rate.
    cal = calendar("2023-12-13", "2024-01-31", "2024-03-20")
    jan = month(build_frame(make_panel("2024-01-02", {"2024-01-01": 5.33, "2024-02-01": 5.30}), cal), "2024-01-01")
    assert jan["r_pre"] == pytest.approx(5.33)
    assert next_meeting_probs(jan) == pytest.approx({-25: 12.0, 0: 88.0})


def test_missing_anchor_leaves_meetings_empty():
    """Checks that the meetings stay empty when the anchor they need has no price."""
    # Without a November price there is no anchor after October, so September and October stay empty.
    rates = {k: v for k, v in AUG_2026.items() if k != "2026-11-01"}
    df = build_frame(make_panel("2026-08-06", rates), CAL_2026)
    assert pd.isna(month(df, "2026-09-01")["expected_hikes"])
    assert pd.isna(month(df, "2026-10-01")["expected_hikes"])


def test_table_covers_only_the_needed_months():
    """Checks that a day's table stops at the anchor after the last meeting ahead, even when later contracts are priced."""
    # Horizon 2 on 2026-08-06: September and October are ahead, November is the anchor
    # they need, so the table stops at November even when later months are listed.
    rates = {**AUG_2026, "2026-12-01": 3.90, "2027-01-01": 3.95}
    df = build_frame(make_panel("2026-08-06", rates), CAL_2026)
    assert df["contract_month"].max() == pd.Timestamp("2026-11-01")


def test_cancelled_march_2020_meeting_counts_until_march_15():
    """Checks that the cancelled March 18, 2020 meeting counts as the next meeting until March 15, and April 29 after that."""
    cal = calendar("2020-01-29", "2020-04-29", "2020-06-10")
    rates = {"2020-02-01": 1.58, "2020-03-01": 1.30, "2020-04-01": 1.10, "2020-05-01": 1.05, "2020-06-01": 1.00, "2020-07-01": 0.95}
    before = build_frame(make_panel("2020-02-20", rates), cal)
    after = build_frame(make_panel("2020-03-20", {k: v for k, v in rates.items() if k != "2020-02-01"}), cal)
    assert before.loc[before["rank"] == 1, "meeting"].iloc[0] == pd.Timestamp("2020-03-18")
    assert after.loc[after["rank"] == 1, "meeting"].iloc[0] == pd.Timestamp("2020-04-29")


def test_unscheduled_move_is_flagged_from_the_move_day():
    """Checks that the January 22, 2008 emergency cut flags the January meeting from the move day on."""
    cal = calendar("2007-12-11", "2008-01-30", "2008-03-18")
    rates = {"2008-01-01": 3.90, "2008-02-01": 3.20, "2008-03-01": 2.90, "2008-04-01": 2.60}
    flagged = [month(build_frame(make_panel(d, rates), cal), "2008-01-01")["unscheduled_move"]
               for d in ["2008-01-15", "2008-01-22", "2008-01-25"]]
    assert flagged == [False, True, True]


def flags_on(df, contract_month, dates):
    """Returns one contract month's unscheduled_move flag on each of the given dates."""
    rows = df[df["contract_month"] == pd.Timestamp(contract_month)].set_index("date")
    return [bool(rows.loc[pd.Timestamp(d), "unscheduled_move"]) for d in dates]


def test_move_in_a_month_without_a_meeting_flags_the_next_meeting():
    """Checks that an unscheduled move in a month without a meeting flags the next meeting from the move day on, including after that month's contract ends."""
    # April 18, 2001: a 50 bp intermeeting cut with no April meeting, so April's average, which mixes the
    # two rates, starts the May 15 meeting. On May 2 the April contract has ended and May still starts
    # from April's last price (Apr 30).
    cal = calendar("2001-03-20", "2001-05-15", "2001-06-27")
    april = {"2001-04-01": 4.80, "2001-05-01": 4.40, "2001-06-01": 4.20, "2001-07-01": 4.00}
    may = {k: v for k, v in april.items() if k != "2001-04-01"}
    panel = pd.concat([make_panel("2001-04-17", april), make_panel("2001-04-18", april),
                       make_panel("2001-04-30", april), make_panel("2001-05-02", may)])
    df = build_frame(panel, cal)
    assert flags_on(df, "2001-05-01", ["2001-04-17", "2001-04-18", "2001-05-02"]) == [False, True, True]


def test_cancelled_march_2020_meeting_flags_april_from_march_15():
    """Checks that once the March 18, 2020 meeting is cancelled on March 15, the April 29 meeting is flagged, since it starts from March's price, which mixes in the March 3 and March 15 cuts."""
    # On March 4, after the March 3 cut, the March meeting still counts: March itself is flagged, and
    # April's start comes from the chain, so April is not.
    cal = calendar("2020-01-29", "2020-04-29", "2020-06-10")
    march_4 = {"2020-03-01": 1.30, "2020-04-01": 1.10, "2020-05-01": 1.05}
    march_20 = {"2020-03-01": 0.65, "2020-04-01": 0.10, "2020-05-01": 0.08, "2020-06-01": 0.07, "2020-07-01": 0.07}
    april_15 = {k: v for k, v in march_20.items() if k != "2020-03-01"}
    panel = pd.concat([make_panel("2020-03-04", march_4), make_panel("2020-03-20", march_20),
                       make_panel("2020-04-15", april_15)])
    df = build_frame(panel, cal)
    # From March 15 March has no meeting, so it is an anchor, and the flag moves to April, the meeting it starts.
    assert flags_on(df, "2020-03-01", ["2020-03-04", "2020-03-20", "2020-04-15"]) == [True, False, False]
    assert flags_on(df, "2020-04-01", ["2020-03-04", "2020-03-20", "2020-04-15"]) == [False, True, True]


# The five episodes in flag_unscheduled's comment: {episode: (meeting before the move, flagged meeting,
# the meeting after it, the day before the move, the first trading day from the move, the last day
# before the flagged meeting)}. 1998 lists a 1999 meeting so the calendar runs past the anchor it needs;
# markets were shut on Sep 11-14, 2001; the March 15, 2020 move was a Sunday.
FLAG_EPISODES = {
    "1994": ("1994-03-22", "1994-05-17", "1994-07-06", "1994-04-15", "1994-04-18", "1994-05-16"),
    "1998": ("1998-09-29", "1998-11-17", "1999-02-03", "1998-10-14", "1998-10-15", "1998-11-16"),
    "2001-04": ("2001-03-20", "2001-05-15", "2001-06-27", "2001-04-17", "2001-04-18", "2001-05-14"),
    "2001-09": ("2001-08-21", "2001-10-02", "2001-11-06", "2001-09-10", "2001-09-17", "2001-10-01"),
    "2020": ("2020-01-29", "2020-04-29", "2020-06-10", "2020-03-13", "2020-03-16", "2020-04-28"),
}


@pytest.mark.parametrize("episode", FLAG_EPISODES)
def test_each_episode_flags_the_meeting_from_the_move_to_the_meeting(episode):
    """Checks each of the five episodes: the meeting after the month that holds the move is not flagged the day before the move, and is flagged from the move to the day before the meeting."""
    before, flagged, after, day_before, move_day, last_day = FLAG_EPISODES[episode]
    months = pd.date_range(pd.Timestamp(day_before).to_period("M").to_timestamp(), periods=8, freq="MS")
    rates = dict(zip(months, [4.0 - 0.1 * i for i in range(len(months))]))
    # Each date is priced from its own month on; expired months come from their last price.
    panel = pd.concat([
        make_panel(d, {m: r for m, r in rates.items() if m >= pd.Timestamp(d).to_period("M").to_timestamp()})
        for d in (day_before, move_day, last_day)
    ])
    df = build_frame(panel, calendar(before, flagged, after))
    flagged_month = pd.Timestamp(flagged).to_period("M").to_timestamp()
    assert flags_on(df, flagged_month, [day_before, move_day, last_day]) == [False, True, True]


def test_meetings_table_stops_at_the_horizon():
    """Checks that the meetings table stops at n_meetings and matches the tree, even when the chain solves a meeting past it."""
    # On July 1, 2008 at horizon 2, Aug 5 and Sep 16 are ahead, and Oct 29 is solved too, since the chain
    # works back from November, the first month without a meeting.
    cal = calendar("2008-06-25", "2008-08-05", "2008-09-16", "2008-10-29", "2008-12-16")
    rates = {"2008-07-01": 2.00, "2008-08-01": 2.00, "2008-09-01": 2.05, "2008-10-01": 2.10, "2008-11-01": 2.15}
    df = build_frame(make_panel("2008-07-01", rates), cal, n_meetings=2)
    meetings = meetings_frame(df)
    tree = tree_frame(df, probability_tree(df, n_meetings=2))
    assert df["rank"].max() == 3
    assert meetings["rank"].max() == 2
    assert set(zip(meetings["date"], meetings["meeting"])) == set(zip(tree["date"], tree["meeting"]))
    # The table follows the horizon build_frame used, so a longer horizon gives a longer table.
    assert meetings_frame(build_frame(make_panel("2008-07-01", rates), cal, n_meetings=3))["rank"].max() == 3


def test_noise_multiplier_is_one_when_the_start_is_copied():
    """Checks that the noise multiplier is 1 when a meeting's start is copied from an anchor."""
    # The day before a February 1 meeting, January (no meeting) starts February, so
    # February's own price is not used.
    cal = calendar("2022-12-14", "2023-02-01", "2023-03-22", "2023-05-03")
    rates = {"2023-01-01": 4.33, "2023-02-01": 4.5711, "2023-03-01": 4.70, "2023-04-01": 4.83}
    feb = month(build_frame(make_panel("2023-01-31", rates), cal), "2023-02-01")
    assert feb["r_pre"] == pytest.approx(4.33)
    assert feb["noise_multiplier"] == pytest.approx(1.0)


def test_noise_multiplier_when_the_start_uses_its_own_price():
    """Checks that the noise multiplier is D/d when a meeting's start is solved from its own month's price."""
    # September 2026 had a meeting, so on 2026-10-01 October's start is solved from its
    # own price: noise multiplied by 31 / 28.
    rates = {"2026-10-01": 3.88, "2026-11-01": 3.93}
    october = month(build_frame(make_panel("2026-10-01", rates), CAL_2026), "2026-10-01")
    assert october["backward"]
    assert october["noise_multiplier"] == pytest.approx(31 / 28)


def cme_history(path):
    """Reads a CME FedWatch history download into one row per date, meeting and target range."""
    # One block of target-range columns per meeting. A one-meeting file has a single
    # header row (meeting date in the file name); a file with several meetings has a
    # title row above ("History for 9 Dec 2026 Fed meeting").
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    if rows[0][0] == "Date":
        titles, labels, data = [""] * len(rows[0]), rows[0], rows[1:]
        meeting = pd.to_datetime(re.search(r"\d{8}", Path(path).name).group(), format="%Y%m%d")
    else:
        titles, labels, data = rows[0], rows[1], rows[2:]
        meeting = None
    columns = []
    for j, (title, label) in enumerate(zip(titles, labels)):
        if title.startswith("History for"):
            meeting = pd.to_datetime(title.removeprefix("History for ").removesuffix(" Fed meeting"), format="%d %b %Y")
        lower = re.match(r"\((\d+)-\d+\)", label)
        if lower:
            columns.append((j, meeting, int(lower.group(1))))
    records = [(row[0], meeting, lower_bp, float(row[j]))
               for row in data if row and row[0]
               for j, meeting, lower_bp in columns if j < len(row) and row[j]]
    df = pd.DataFrame(records, columns=["date", "meeting", "lower_bp", "prob"])
    df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y")
    return df[df["prob"] > 0]


def gaps_vs_cme(panel, cal, cme):
    """Returns the gap between our probabilities and CME's for each date and meeting, in percentage points."""
    # Gap = half the summed |ours - CME| over outcomes, in pts: the hike-probability gap
    # when a meeting has two outcomes.
    cme = cme[cme["meeting"] <= LAST_TESTED_MEETING].copy()
    cme["move_bp"] = cme["lower_bp"] - TARGET_LOWER_BP.reindex(cme["date"], method="ffill").to_numpy()
    cme["prob"] = cme["prob"] * 100
    df = build_frame(panel[panel["date"].isin(cme["date"])], cal, n_meetings=N_TESTED)
    ours = tree_frame(df, probability_tree(df, n_meetings=N_TESTED))
    # On a meeting day CME still counts that meeting; here it counts as decided.
    pairs = ours[["date", "meeting"]].drop_duplicates().merge(cme[["date", "meeting"]].drop_duplicates())
    pairs = pairs[~pairs["date"].isin(cal["meeting"])]
    both = pd.concat([ours.set_index(["date", "meeting", "move_bp"])["prob"].rename("ours"),
                      cme.set_index(["date", "meeting", "move_bp"])["prob"].rename("cme")], axis=1).fillna(0)
    both = both.reset_index().merge(pairs)
    both["gap"] = (both["ours"] - both["cme"]).abs() / 2
    return both.groupby(["date", "meeting"])["gap"].sum()


@pytest.fixture(scope="module")
def real_gaps():
    """Computes the gaps against both CME files, skipping when the data isn't there."""
    path = DATA_DIR / "fed_funds_futures_panel.parquet"
    if not path.exists() or not all(p.exists() for p in CME_FILES):
        pytest.skip("Fed funds panel or CME history files not found in DATA_DIR.")
    cal = load_calendar()
    if cal["meeting"].max() < LAST_TESTED_MEETING:
        pytest.skip("The FOMC calendar lacks the 2027 meetings; rerun pull_fomc_dates.py.")
    cme = pd.concat([cme_history(p) for p in CME_FILES])
    return gaps_vs_cme(pd.read_parquet(path), cal, cme)


def test_real_data_covers_both_cme_files(real_gaps):
    """Checks that enough date-meeting pairs from both CME files are compared."""
    assert len(real_gaps) >= MIN_COMPARISONS


def test_real_data_mean_gap(real_gaps):
    """Checks that the average gap to CME's history is below 0.5 percentage points."""
    assert real_gaps.mean() < MAX_MEAN_GAP_PTS


def test_real_data_worst_day(real_gaps):
    """Checks that the largest gap on any day is below 2.5 percentage points."""
    assert real_gaps.max() < MAX_DAY_GAP_PTS
