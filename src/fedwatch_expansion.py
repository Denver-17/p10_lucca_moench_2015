"""
Method: CME Group, "Understanding the CME Group FedWatch Tool Methodology"
(Arthur Lobao, 24 Jan 2025, cmegroup.com). The functions starting with step1_ to step8_ 
follow its eight numbered steps; "footnote n" is its n-th reference.
Where the article and CME's own daily history differ, this module follows the history.
Sources: CME FedWatch daily history downloads FedMeeting_20260916.csv and
FedMeetingHistory_20261208.csv. Every value in them sits exactly on this module's
formula (89 of 89 days tested). The full year is checked in test_fedwatch_expansion.py. 
On Databento settlements for 2026-12-02 and -03, each meeting from Jan to Jul 2027 matches
CME's history to 0.0002 pts (checked offline at the moment).
"""

from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from merge_fed_funds_futures import MEETINGS_CSV, PANEL_PARQUET
from settings import config

DATA_DIR = Path(config("DATA_DIR"))

STEP = 0.25 # One rate move, 25bp, in percentage points
N_MEETINGS = 2 # Meetings ahead priced on each date
RATE_COL = "rate_settlement" # Panel column: 100 minus the settlement price 

# Scheduled meetings that filter_exceptions (pull_fomc_dates.py) drops from the paper's
# sample. They still took place. Only the ones after ZQ futures began (October 1988).
PAPER_EXCLUDED_MEETINGS = pd.to_datetime(
    [
        "1990-12-18",
        "1994-02-04", "1994-03-22", "1994-05-17", "1994-07-06", "1994-08-16",
        "1996-03-26",
        "1998-07-01",
    ]
)

# The Fed's 2020 page lists "March 17-18 (cancelled) Meeting - 2020"; the unscheduled
# March 15 meeting replaced it. The pull drops it through the Tealbook check.
# {cancelled meeting: date it stopped counting}
CANCELLED_MEETINGS = {pd.Timestamp("2020-03-18"): pd.Timestamp("2020-03-15")}

# Unscheduled (intermeeting) target changes, 1994-2020 (none later), by announcement date.
# Four fall in a month with a scheduled meeting later in it: 2001-01-03, 2008-01-22, 2008-10-08, and 2020-03-03 (the Mar 18 meeting, cancelled on Mar 15).
UNSCHEDULED_MOVES = pd.to_datetime(
    [
        "1994-04-18", "1998-10-15", "2001-01-03", "2001-04-18", "2001-09-17",
        "2008-01-22", "2008-10-08", "2020-03-03", "2020-03-15",
    ]
)

MEETINGS_PARQUET = "fedwatch_meetings.parquet"
TREE_PARQUET = "fedwatch_tree.parquet"
RATE_PATH_PARQUET = "fedwatch_rate_path.parquet"
RATE_PATH_COLUMNS = ["date", "contract_month", "r_avg", "r_pre", "r_post", "meeting", "anchor", "backward"]


def load_calendar(meetings=None, data_dir=DATA_DIR):
    """Returns the calendar FedWatch prices against: the scheduled meetings that load_meetings reads in merge_fed_funds_futures.py, plus the paper's excluded meetings and the cancelled March 2020 meeting."""
    # Reads the same CSV as load_meetings in merge_fed_funds_futures.py.
    # Without the 2027 dates in that CSV, the Dec 9, 2026 odds were off by up to
    # 32.7 points on 2026 closes (checked offline).
    if meetings is None:
        meetings = pd.read_csv(Path(data_dir) / MEETINGS_CSV, parse_dates=["meeting_date"])["meeting_date"]
    scheduled = pd.concat([pd.Series(meetings), pd.Series(PAPER_EXCLUDED_MEETINGS)])
    calendar = pd.DataFrame({"meeting": scheduled.values, "valid_until": pd.NaT})
    cancelled = pd.DataFrame({"meeting": list(CANCELLED_MEETINGS), "valid_until": list(CANCELLED_MEETINGS.values())})
    calendar = pd.concat([calendar, cancelled]).drop_duplicates("meeting")
    return calendar.sort_values("meeting").reset_index(drop=True)


def carry_last_price(panel, rate_col=RATE_COL, months_back=1):
    """Returns, for each date, the last price on or before it of the contract month months_back months earlier (1 = last month, 0 = this month), so expired or missing months still have a price."""
    days = pd.DataFrame({"date": np.sort(panel["date"].unique())})
    days["contract_month"] = (days["date"].dt.to_period("M") - months_back).dt.to_timestamp()
    prices = panel.loc[panel[rate_col].notna(), ["date", "contract_month", rate_col]].sort_values("date")
    days = pd.merge_asof(days, prices, on="date", by="contract_month") # Matches each date to the last price at or before it, within the same contract month.
    return days.set_index("date")[rate_col]


def day_table(g, calendar, date, rate_col=RATE_COL, n_meetings=N_MEETINGS, carried_prev=np.nan, carried_now=np.nan):
    """Builds one day's table: one row per contract month, from the current month to the anchor the meetings ahead need, with each month's price and meeting."""
    date = pd.Timestamp(date)
    this_month = date.to_period("M").to_timestamp()
    # A cancelled meeting still counts on dates before the meeting that replaced it.
    known = calendar[calendar["valid_until"].isna() | (date < calendar["valid_until"])]
    by_month = known.set_index(known["meeting"].dt.to_period("M").dt.to_timestamp())["meeting"]
    by_month = by_month[~by_month.index.duplicated(keep="last")]
    ahead = known.loc[known["meeting"] > date, "meeting"].head(n_meetings)
    if ahead.empty:
        return None
    # Extends the table to the first month without a meeting after the last meeting ahead; that month is the anchor the steps need.
    last_month = ahead.iloc[-1].to_period("M").to_timestamp() + pd.DateOffset(months=1)
    while last_month in by_month.index:
        last_month += pd.DateOffset(months=1)
    # Stops at December of the calendar's last year, since later months can't be classified as meeting or no-meeting months.
    calendar_end = pd.Timestamp(year=known["meeting"].max().year, month=12, day=1)
    months = pd.date_range(this_month, min(last_month, calendar_end), freq="MS")
    prices = g.set_index("contract_month")[rate_col]
    # A missing price is filled with its last carried price from missing last-trading-day WRDS settlements (25 days in 1994-2015, filled 
    # with prices 1-3 days old)
    if pd.notna(carried_now) and pd.isna(prices.get(this_month)):
        prices = prices.copy()
        prices.loc[this_month] = carried_now
    # CME starts a meeting later this month from last month's price when last month had no meeting,
    # even after that contract expired (e.g. November's 96.1175 on Dec 1-7, 2026).
    prev_month = this_month - pd.DateOffset(months=1)
    meeting_ahead = this_month in by_month.index and by_month[this_month] > date
    if meeting_ahead and prev_month not in by_month.index and pd.notna(carried_prev):
        months = months.insert(0, prev_month)
        prices = prices.copy()
        prices.loc[prev_month] = carried_prev
    df = pd.DataFrame({"date": date, "contract_month": months})
    df["r_avg"] = df["contract_month"].map(prices)
    df["meeting"] = df["contract_month"].map(by_month)
    # r_pre and r_post are CME's EFFR(Start) and EFFR(End) for the month.
    df["r_pre"] = np.nan
    df["r_post"] = np.nan
    df["anchor"] = False
    # backward: r_pre was solved from the month's own price.
    df["backward"] = False
    return df


def step1_anchors(df):
    """Marks each month without a meeting as an anchor and copies its price into its own start and end, the end of the meeting month before it, and the start of the meeting month after it."""
    # CME step 1: "for a month T without a FOMC meeting, one can assume that EFFR(End)_T-1 = EFFR(Avg)_T = EFFR(Start)_T+1."
    # Unlike footnote 1, the current month can be an anchor, as in CME's daily history (21 of 21 days in Aug 2026; the footnote's reading fit 1 of 21).
    df["anchor"] = df["meeting"].isna() & df["r_avg"].notna()
    for i in df.index[df["anchor"]]:
        df.at[i, "r_pre"] = df.at[i, "r_post"] = df.at[i, "r_avg"]
        if i - 1 in df.index and pd.notna(df.at[i - 1, "meeting"]):
            df.at[i - 1, "r_post"] = df.at[i, "r_avg"]
        if i + 1 in df.index and pd.notna(df.at[i + 1, "meeting"]):
            df.at[i + 1, "r_pre"] = df.at[i, "r_avg"]
    return df


def step2_adjacent(df):
    """Solves the start of each meeting month right before an anchor, unless an anchor before it already supplied it."""
    # CME step 2: a meeting month right before an anchor solves its missing start from its own price and the end copied in step 1.
    # Unlike the article, a month right after an anchor never solves forward from its own price, as in CME's history (the Dec split in CME's Dec 9, 2026 odds: 29 of 29 days; forward fit 4 of 29).
    for i in df.index:
        row = df.loc[i]
        if pd.isna(row['meeting']):
            continue
        before_anchor = i + 1 in df.index and df.at[i + 1, "anchor"]
        m = pd.Timestamp(row['meeting'])
        d, D = m.day, m.days_in_month
        # Only when no anchor before it supplied the start; if last month's price is missing, it is solved backward, as in the article's September 2022 example.
        if before_anchor and pd.isna(row['r_pre']):
            df.at[i,'r_pre'] = (row['r_avg']*D - row['r_post']*(D-d))/d
            df.at[i, "backward"] = True
    return df


def step3_successive(df):
    """Works backward from the last meeting month, setting each end to the next month's start and solving any missing start."""
    # CME step 3 and footnote 2: repeat step 2 backward ("the calculated EFFR(Start)_T-1 is copied to populate the EFFR(End)_T-2") until the chain reaches an anchor.
    for i in df.index[::-1]:
        row = df.loc[i]
        if pd.isna(row['meeting']) or (pd.notna(row['r_pre']) and pd.notna(row['r_post'])):
            continue
        # A meeting month's end is the next meeting month's start: EFFR(End)_T = EFFR(Start)_T+1.
        if pd.isna(row['r_post']) and i + 1 in df.index:
            following = df.loc[i+1]
            if pd.notna(following['meeting']):
                df.at[i,'r_post'] = following['r_pre']
                row = df.loc[i]
        # A start copied from the anchor before stays; only a missing start is solved.
        if pd.isna(row['r_post']) or pd.notna(row['r_pre']):
            continue
        m = pd.Timestamp(row['meeting'])
        d, D = m.day, m.days_in_month
        df.at[i,'r_pre'] = (row['r_avg']*D - row['r_post']*(D-d))/d
        df.at[i, "backward"] = True
    return df


def step4_change(df):
    """Adds each meeting's expected rate change: its end minus its start."""
    # CME step 4: "EFFR(End) - EFFR(Start)".
    df['change'] = df['r_post'] - df['r_pre']
    return df


def step5_hikes(df):
    """Converts the expected rate change to the number of implied hikes."""
    # CME step 5: "(Expected EFFR Change)/0.25".
    df['expected_hikes'] = df['change']/STEP
    # Rounds away float noise so step6 handles this properly
    df['expected_hikes'] = df['expected_hikes'].round(5)
    return df


def step6_split(df):
    """Splits the expected hikes into two components: The integer (characteristic) and the trailing decimal (mantissa)"""
    # CME step 6: "Break down the number of expected 25bp hikes or cuts into its whole integers and remaining decimals (e.g., 2.1103 expected 25bp hikes → 2 hikes + 0.1103 hikes)." np.floor handles cuts as the article does: -1.3 hikes splits into -2 and 0.7.
    df['characteristic'] = np.floor(df['expected_hikes'])
    df['mantissa'] = df['expected_hikes'] - df['characteristic']
    return df


def step7_lower(row):
    """Returns the probability of the lower number of hikes/smaller outcome."""
    # CME step 7: "1 - remaining decimals".
    return 1 - row['mantissa']


def step8_upper(row):
    """Returns the probability of the higher number of hikes/larger outcome: the mantissa."""
    # CME step 8: the probability of a larger hike "is simply equal to the remaining decimals".
    return row['mantissa']


def flag_noise(df):
    """Adds how much each meeting month's price noise is multiplied in its expected change: D/d when its start was solved from its own price, 1 when it was copied from an anchor."""
    # A meeting early in its month solved from its own price is the noisy case. On WRDS, 1994-2015, no next-meeting day is above x5 (301 days were at x10 or more under the earlier forward rule).
    d = df["meeting"].dt.day
    D = df["meeting"].dt.days_in_month
    df["noise_multiplier"] = (D / d).where(df["backward"], 1.0).where(df["meeting"].notna())
    return df


def flag_unscheduled(df):
    """Flags meeting months whose price mixes in an unscheduled move made earlier that month, and meetings whose start is copied from a month without a meeting that holds one, on dates from the move onward."""
    # Flagged, not fixed: the move mixes a third rate into that month's price, so the two-rate split no longer holds. The move day counts.
    df["unscheduled_move"] = False
    moved_anchor = pd.Series(False, index=df.index)
    for move in UNSCHEDULED_MOVES:
        in_month = df["contract_month"] == move.to_period("M").to_timestamp()
        df.loc[in_month & (df["date"] >= move) & df["meeting"].notna(), "unscheduled_move"] = True
        moved_anchor |= in_month & (df["date"] >= move) & df["anchor"]
    # A meeting right after an anchor holding a move took its start from that anchor's average (step 1),
    # including the carried price of a month that just ended. The meeting before the anchor is always
    # decided before the move, so only the start is affected. Rows within a date are in contract order,
    # so shifting by one within a date gives the month before.
    # Five episodes: Apr 18 to May 16, 1994; Oct 15 to Nov 16, 1998; Apr 18 to May 14, 2001;
    # Sep 17 to Oct 1, 2001; Mar 16 to Apr 28, 2020 (March is an anchor once its meeting is cancelled).
    after_moved_anchor = moved_anchor.groupby(df["date"]).shift(1, fill_value=False).astype(bool)
    df.loc[after_moved_anchor & df["meeting"].notna(), "unscheduled_move"] = True
    return df


def build_frame(panel, calendar, rate_col=RATE_COL, n_meetings=N_MEETINGS):
    """Builds the rate path for every date in the panel: one row per date and contract month, with each meeting's expected hikes, both flags, and its rank among the meetings ahead."""
    # Other missing prices leave gaps (e.g. no next-meeting odds on 1999-12-31).
    carried_prev = carry_last_price(panel, rate_col, months_back=1)
    carried_now = carry_last_price(panel, rate_col, months_back=0)
    days = []
    for date, g in panel.groupby('date'):
        df = day_table(g, calendar, date, rate_col, n_meetings,
                       carried_prev.get(date, np.nan), carried_now.get(date, np.nan))
        if df is None:
            continue
        df = step1_anchors(df)
        df = step2_adjacent(df)
        df = step3_successive(df)
        days.append(df)
    df = pd.concat(days, ignore_index=True)
    df = step6_split(step5_hikes(step4_change(df)))
    df = flag_noise(flag_unscheduled(df))
    # rank: 1 = the next meeting still ahead on that date; on a meeting day, that meeting counts as decided.
    ahead = df['meeting'] > df['date']
    df['rank'] = ahead.astype(int).groupby(df['date']).cumsum().where(ahead)
    # meetings_frame reads the horizon from here, so its table always stops where this chain does.
    df.attrs["n_meetings"] = n_meetings
    return df


def next_meeting_probs(row, step=STEP):
    """Returns one meeting's two outcomes as {move in bp: probability in percent}."""
    characteristic, mantissa = int(row['characteristic']), row['mantissa']
    # Keys are moves in bp from today's target (+25 = one hike), values are percent.
    return {round(characteristic * step * 100): (1 - mantissa) * 100, round((characteristic + 1) * step * 100): mantissa * 100}


def cum_probs(row, prob_input=None, step=STEP):
    """Calculates probabilities for the meeting after the input."""
    # prob_input: the previous meeting's probability dictionary (None for the first meeting ahead).
    current_probs = next_meeting_probs(row, step=step)
    if prob_input is None:
        return {rate: p for rate, p in current_probs.items() if p > 0}
    probabilities = defaultdict(float)
    for p in prob_input:
        for q in current_probs:
            probabilities[p + q] += prob_input[p] * current_probs[q] / 100
    return {rate: prob for rate, prob in sorted(probabilities.items()) if prob > 0}


def probability_tree(df, n_meetings=N_MEETINGS, step=STEP):
    """{(date, meeting): cumulative probability dictionary} for every undecided meeting."""
    tree = {}
    upcoming = df.loc[df['meeting'].notna()
                      & (pd.to_datetime(df['meeting']) > df['date'])]
    for date, g in upcoming.groupby('date'):
        prob_input = None                          # the "look back": the previous meeting's result
        for _, row in g.head(n_meetings).iterrows():   # already in contract order
            if pd.isna(row['characteristic']):
                break                              # chain broken on this date; skip its later meetings
            prob_input = cum_probs(row, prob_input, step)
            tree[(date, row['meeting'])] = prob_input
    return tree


def tree_frame(df, tree):
    """The probability tree as a tidy, derived-only table: one row per session, meeting, and outcome."""
    rows = []
    for (date, meeting), probs in tree.items():
        for move_bp, prob in probs.items():
            rows.append({'date': date, 'meeting': pd.Timestamp(meeting), 'move_bp': move_bp, 'prob': prob})
    odds = pd.DataFrame(rows, columns=["date", "meeting", "move_bp", "prob"])
    ranks = df.loc[df["rank"].notna(), ["date", "meeting", "rank"]]
    odds = odds.merge(ranks, on=["date", "meeting"], how="left")
    return odds[["date", "meeting", "rank", "move_bp", "prob"]]


def meetings_frame(df):
    """Returns one row for each meeting up to build_frame's horizon for every date, including its expected hikes, the two outcomes in bp with their probabilities in percent, certainty, and both flags."""
    # build_frame also solves meetings past its horizon, since the chain works back from the first month
    # without a meeting. Only the ones the probability tree uses are kept.
    out = df.loc[df["rank"] <= df.attrs.get("n_meetings", N_MEETINGS)].copy()
    out["move_lo_bp"] = out["characteristic"] * STEP * 100
    out["move_hi_bp"] = (out["characteristic"] + 1) * STEP * 100
    out["p_lo"] = out.apply(step7_lower, axis=1) * 100
    out["p_hi"] = out.apply(step8_upper, axis=1) * 100
    # Certainty: 2 x (p_max - 0.5), from 0 (a coin flip) to 1 (one outcome certain).
    out["certainty"] = 2 * (out[["p_lo", "p_hi"]].max(axis=1) / 100 - 0.5)
    columns = ["date", "meeting", "rank", "expected_hikes", "move_lo_bp", "p_lo", "move_hi_bp", "p_hi",
               "certainty", "noise_multiplier", "unscheduled_move"]
    return out[columns].reset_index(drop=True)


if __name__ == "__main__":
    panel = pd.read_parquet(DATA_DIR / PANEL_PARQUET)
    df = build_frame(panel, load_calendar())
    df[RATE_PATH_COLUMNS].to_parquet(DATA_DIR / RATE_PATH_PARQUET)
    print(f"Saved rate path: {len(df):,} rows, {df['date'].nunique():,} days to {DATA_DIR / RATE_PATH_PARQUET}")

    meetings = meetings_frame(df)
    meetings.to_parquet(DATA_DIR / MEETINGS_PARQUET)
    missing = meetings.loc[meetings["rank"] == 1, "p_lo"].isna().sum()
    print(f"Saved meetings: {len(meetings):,} rows ({missing} next-meeting rows empty) to {DATA_DIR / MEETINGS_PARQUET}")

    odds = tree_frame(df, probability_tree(df))
    odds.to_parquet(DATA_DIR / TREE_PARQUET)
    print(f"Saved tree: {len(odds):,} rows, horizon {N_MEETINGS} meetings, to {DATA_DIR / TREE_PARQUET}")
