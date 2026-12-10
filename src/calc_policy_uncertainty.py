"""
Builds one row per scheduled FOMC meeting for the extension: the pre-FOMC return, the
policy-uncertainty measures from FedWatch, the controls, the Kuttner surprise and the
sample flags. Every measure is taken two trading days before the meeting (t-2), as the
paper does for the VIX. Reads the FedWatch meetings table, the fed funds futures panel,
the FOMC calendar, SPY and E-mini minute bars, SPY daily returns and the VIX; writes
policy_uncertainty_meetings.parquet. table_policy_uncertainty.py runs the regressions.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

from clean_intraday_prices import (
    CLOSE_CUTOFF,
    MARKET_OPEN,
    get_price_at_time,
    load_spy_bars,
)
from fedwatch_expansion import MEETINGS_PARQUET as FEDWATCH_MEETINGS_PARQUET
from fedwatch_expansion import STEP
from merge_fed_funds_futures import MEETINGS_CSV, PANEL_PARQUET, paper_rule_month
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
END_DATE = config("END_DATE")

# Constants. Every one is listed in ADJUSTABLES.txt with who decided it.
# First day of the TAQ SPY minute bars (2003-09-10).
SAMPLE_START = pd.Timestamp("2003-09-10")
SAMPLE_END = pd.Timestamp(END_DATE)
# Every measure is taken at the close two trading days before the meeting (t-2).
LAG_DAYS = 2
# The return window ends 15 minutes before the statement: 2pm for 2:15 statements, 1:45pm for 2:00 ones.
RELEASE_BUFFER = pd.Timedelta(minutes=15)
# Realized-vol windows, in daily changes; 20 is the main one.
RV_WINDOWS = {"rv5": 5, "rv10": 10, "rv20": 20}
# Gradient = vol of the last 5 changes minus vol of the 15 before them.
GRADIENT_LATE = 5
GRADIENT_EARLY = 15
# Zero lower bound: meetings strictly between these dates. The two end meetings
# (2015-12-16 and 2022-03-16) are the liftoffs and count as normal meetings.
ZLB_PERIODS = [("2008-12-16", "2015-12-16"), ("2020-03-15", "2022-03-16")]
# Post-2015 split: Dec 16, 2015 is liftoff, the first meeting after the zero lower bound, so the
# split separates the sample's two eras outside the ZLB (2003-2008 and 2015-2026).
POST_START = pd.Timestamp("2015-12-16")
# Two meetings are dropped. Oct 29, 2008: the paper leaves it out of its Table 9
# regressions (footnote 26). Dec 16, 2008: the effective rate already traded far below the
# 1% target (the Nov 2008 contract settled at 0.398%, and on 2008-12-12, t-2, the Dec 2008
# contract implied 0.205%), so FedWatch priced -7.8 bp against a 75-100 bp cut to 0-0.25%.
# Checked 2026-12-09: FRED's FEDFUNDS averaged 0.39% in November 2008 and DFF was 0.15% on Dec 12;
# the Dec 16 statement set "a target range for the federal funds rate of 0 to 1/4 percent".
DROPPED_MEETINGS = pd.to_datetime(["2008-10-29", "2008-12-16"])
# SPY and E-mini returns must agree where both exist (tolerances set before the results).
SPLICE_MIN_CORR = 0.98
SPLICE_MAX_GAP_BP = 2.0
# Robustness measures only (none of them are claims).
# Certainty gradient: certainty at t-2 minus certainty 15 trading days earlier.
CERT_GRADIENT_DAYS = 15
# Certainty vol and the paper's-contract vol use 20 daily changes, like the main measure.
ALT_VOL_DAYS = 20

HIKE_BP = STEP * 100
VIX_COLUMN = "VIXCLS"
OTHER_SERIES_PARQUET = "other_series_fred.parquet"
SPY_DAILY_PARQUET = "clean_spy_daily.parquet"
MEETINGS_OUT = "policy_uncertainty_meetings.parquet"


def load_meeting_list(data_dir=DATA_DIR):
    """Returns the scheduled meetings in the sample window with their release time and the previous scheduled meeting."""
    df = pd.read_csv(
        Path(data_dir) / MEETINGS_CSV, parse_dates=["meeting_date", "scheduled_release_time"]
    )
    df = df.rename(columns={"meeting_date": "meeting", "scheduled_release_time": "release_time"})
    df = df.sort_values("meeting").reset_index(drop=True)
    # The previous scheduled meeting in the CSV. The cancelled Mar 17-18, 2020 meeting is
    # not in it, so Apr 29, 2020 looks back to Jan 29, 2020 (a ZLB meeting, left out anyway).
    df["prev_meeting"] = df["meeting"].shift(1)
    in_window = df["meeting"].between(SAMPLE_START, SAMPLE_END)
    return df[in_window].reset_index(drop=True)


def nyse_days(start, end):
    """Returns the NYSE trading days between two dates."""
    # Same as nyse_trading_days in clean_other_series.py (Defne), copied so this file
    # doesn't import her module. FRED's VIXCLS has rows on some NYSE holidays (e.g.
    # Thanksgiving 2026), so days come from the NYSE calendar, not from the series.
    days = mcal.get_calendar("NYSE").valid_days(start, end)
    return pd.DatetimeIndex(days).tz_localize(None).normalize()


def window_cutoff(release_time):
    """Returns the clock time at which the return window ends: 15 minutes before the statement."""
    return (pd.Timestamp(release_time) - RELEASE_BUFFER).time()


def prices_at(bars, cutoff, trading_days):
    """Returns each trading day's price at the cutoff, from regular-hours minute bars."""
    # Regular hours only, as in build_daily_prices (Jonas). get_price_at_time takes the
    # last bar that starts before the cutoff, so a 1:45pm cutoff uses the 1:44pm bar.
    clock = bars["minute"].dt.time
    regular = bars[(clock >= MARKET_OPEN) & (clock < CLOSE_CUTOFF)].sort_values("minute")
    prices = get_price_at_time(regular, cutoff)
    prices.index = pd.to_datetime(prices.index)
    return prices[prices.index.isin(trading_days)]


def load_es_bars_with_contract(data_dir=DATA_DIR):
    """Loads the E-mini minute bars with the contract (instrument_id) each bar comes from."""
    # Same as load_es_bars in clean_intraday_prices.py (Jonas), but keeps instrument_id.
    # The continuous symbol ES.v.0 switches to the next quarterly contract on roll days
    # (its symbol column always reads ES.v.0), and a window across a switch shows the
    # price gap between contracts (about 1% in 2023-24) as a return.
    files = sorted((Path(data_dir) / "databento_es_minute").glob("*.parquet"))
    columns = ["ts_event", "close", "volume", "instrument_id"]
    df = pd.concat([pd.read_parquet(f, columns=columns) for f in files], ignore_index=True)
    df["minute"] = df["ts_event"].dt.tz_convert("America/New_York").dt.tz_localize(None)
    df = df.rename(columns={"close": "price"})
    df[["price", "volume"]] = df[["price", "volume"]].astype(float)
    return df[["minute", "price", "volume", "instrument_id"]]


def contracts_at(bars, cutoff, trading_days):
    """Returns each trading day's E-mini contract at the cutoff: the contract of the bar prices_at uses."""
    clock = bars["minute"].dt.time
    regular = bars[(clock >= MARKET_OPEN) & (clock < CLOSE_CUTOFF)].sort_values("minute")
    before = regular[regular["minute"].dt.time < cutoff]
    ids = before.groupby(before["minute"].dt.date)["instrument_id"].last()
    ids.index = pd.to_datetime(ids.index)
    return ids[ids.index.isin(trading_days)]


def crosses_switch(contracts, meeting):
    """Checks whether the E-mini contract on the meeting day differs from the one on the trading day before."""
    before = contracts.index[contracts.index < meeting]
    if meeting not in contracts.index or len(before) == 0:
        return False
    return bool(contracts[meeting] != contracts[before[-1]])


def window_log_return(prices, meeting):
    """Returns the log return in percent from the trading day before the meeting to the meeting day, cutoff to cutoff."""
    if meeting not in prices.index:
        return np.nan
    before = prices.index[prices.index < meeting]
    if len(before) == 0:
        return np.nan
    return 100 * (np.log(prices[meeting]) - np.log(prices[before[-1]]))


def add_dividend_and_rf(log_return, ret, retx, rf):
    """Turns SPY's window log return into an excess return: adds the meeting day's dividend and subtracts its risk-free rate."""
    # Same formula as add_dividends_and_rf in calc_intraday_window_returns.py (Jonas): the
    # window crosses the overnight into the meeting day, so that day's dividend is added
    # and that day's risk-free rate subtracted. Inputs in decimals, output in percent.
    div = 100 * (np.log1p(ret) - np.log1p(retx))
    return log_return + div - 100 * np.log1p(rf)


def lagged_day(days, meeting, lag=LAG_DAYS):
    """Returns the trading day `lag` days before the meeting (t-2 by default)."""
    before = days[days < meeting]
    return before[-lag] if len(before) >= lag else pd.NaT


def expectation_path(fedwatch, meeting):
    """Returns FedWatch's expected move for one meeting, in bp, one value per futures trading day."""
    rows = fedwatch[fedwatch["meeting"] == meeting]
    return (rows.set_index("date")["expected_hikes"] * HIKE_BP).sort_index()


def daily_changes(path, days, end, n=None, start=None):
    """Returns the path's daily changes over the n trading days ending at `end`, or from `start` to `end`."""
    # n changes need n + 1 trading days ending at `end`. With `start`, the window runs
    # from `start` (its level is the base) to `end`. A day missing from the path leaves
    # its two changes empty.
    window = days[days <= end]
    if start is not None:
        window = window[window >= start]
    else:
        window = window[-(n + 1):]
    return path.reindex(window).diff().iloc[1:]


def realized_vol(changes):
    """Returns the realized vol of daily changes: their root mean square, in bp per day."""
    # Not demeaned. Per day, so the 5-day and 15-day pieces of the gradient are on the same scale.
    changes = changes.dropna()
    return float(np.sqrt(np.mean(changes**2))) if len(changes) else np.nan


def gradient(changes, late=GRADIENT_LATE, early=GRADIENT_EARLY):
    """Returns the vol of the last `late` changes minus the vol of the `early` changes before them."""
    changes = changes.iloc[-(late + early):]
    return realized_vol(changes.iloc[-late:]) - realized_vol(changes.iloc[:-late])


def path_measures(path, days, meeting, prev_meeting):
    """Returns the measures built from one meeting's expected-move path at t-2: the realized vols and the gradient."""
    t2 = lagged_day(days, meeting)
    out = {"date_t2": t2}
    for name, n in RV_WINDOWS.items():
        changes = daily_changes(path, days, t2, n=n)
        out[name] = realized_vol(changes)
        out[f"n_{name}"] = int(changes.notna().sum())
    # From the previous meeting's own settlement, which already reflects that decision,
    # so the previous surprise is not counted.
    m2m = daily_changes(path, days, t2, start=prev_meeting)
    out["rv_m2m"] = realized_vol(m2m)
    out["n_rv_m2m"] = int(m2m.notna().sum())
    out["gradient"] = gradient(daily_changes(path, days, t2, n=GRADIENT_LATE + GRADIENT_EARLY))
    return out


def certainty_path(fedwatch, meeting):
    """Returns FedWatch's certainty for one meeting, one value per futures trading day."""
    rows = fedwatch[fedwatch["meeting"] == meeting]
    return rows.set_index("date")["certainty"].sort_index()


def level_change(path, days, end, lag):
    """Returns the path's value at `end` minus its value `lag` trading days earlier."""
    window = days[days <= end]
    if len(window) <= lag:
        return np.nan
    return path.get(window[-1], np.nan) - path.get(window[-1 - lag], np.nan)


def contract_changes(rates, days, end, n):
    """Returns the daily changes, in bp, in the implied rate of the paper's contract over the n days ending at `end`."""
    # Each change uses that day's paper-rule contract on both days (as the note in
    # merge_fed_funds_futures.py tells Table 8's code), so a roll is never counted as a
    # change. rates: {(date, contract_month): implied rate in percent}.
    window = days[days <= end][-(n + 1):]
    months = paper_rule_month(pd.Series(window[1:]))
    changes = [rates.get((day, month), np.nan) - rates.get((prev, month), np.nan)
               for prev, day, month in zip(window[:-1], window[1:], months)]
    return 100 * pd.Series(changes, index=window[1:], dtype=float)


def alternative_measures(cert, rates, days, t2):
    """Returns the robustness measures at t-2: the certainty gradient, the certainty vol and the paper's-contract vol."""
    contract = contract_changes(rates, days, t2, ALT_VOL_DAYS)
    return {
        "cert_gradient": level_change(cert, days, t2, CERT_GRADIENT_DAYS),
        "cert_vol": realized_vol(daily_changes(cert, days, t2, n=ALT_VOL_DAYS)),
        "rv20_contract": realized_vol(contract),
        "n_rv20_contract": int(contract.notna().sum()),
    }


def predicted_miss_bp(p_hi):
    """Returns the size of the surprise FedWatch's split predicts, in bp: 50 m (1 - m) for m = the larger move's probability."""
    # Under CME's two-outcome split (steps 7-8), the smaller move has probability 1 - m
    # and the larger move (25 bp more) has probability m. Expected absolute miss:
    # (1 - m) * 25m + m * 25(1 - m) = 50 m (1 - m) bp. Same information as the certainty
    # c = |1 - 2m|: 50 m (1 - m) = 12.5 (1 - c^2).
    m = p_hi / 100
    return 50 * m * (1 - m)


def kuttner_surprise(panel, days, meeting):
    """Returns the Kuttner (2001) surprise of a meeting, in bp, from the day-before and announcement-day settlements."""
    # Kuttner (2001): the change in the futures-implied rate on the announcement day,
    # scaled by D / (D - d) for the meeting-month contract. The contract follows the
    # paper's roll rule (paper_rule_month): in the last third of the month the next
    # month's contract is used, unscaled.
    # The announcement-day settlement comes after the statement, so the change from the
    # day before contains the surprise.
    # Checked on the panel (2015-2024 meetings): on meeting days the settlement differs from the
    # 1:45pm price by 1.03 bp on average, against 0.19 bp the day before, and the gap moves with
    # the surprise (correlation 0.86), so the settlement comes after the statement.
    before = days[days < meeting]
    if meeting not in days or len(before) == 0:
        return np.nan
    month = paper_rule_month(pd.Series([meeting])).iloc[0]
    rates = panel.loc[panel["contract_month"] == month].set_index("date")["rate_settlement"]
    change = rates.get(meeting, np.nan) - rates.get(before[-1], np.nan)
    if month == meeting.to_period("M").to_timestamp():
        days_in_month, day = meeting.days_in_month, meeting.day
        change = change * days_in_month / (days_in_month - day)
    return 100 * change


def in_zlb(meetings):
    """Flags the meetings that fall strictly inside a zero-lower-bound period."""
    flag = pd.Series(False, index=meetings.index)
    for start, end in ZLB_PERIODS:
        flag |= (meetings > pd.Timestamp(start)) & (meetings < pd.Timestamp(end))
    return flag


def vix_before(vix, nyse, meeting, lag=LAG_DAYS):
    """Returns the VIX at the close `lag` NYSE trading days before the meeting."""
    # Lucca and Moench (2015), Table 9: "the VIX index at the market close two days
    # before the scheduled meeting".
    before = nyse[nyse < meeting]
    return vix.get(before[-lag], np.nan) if len(before) >= lag else np.nan


def build_meetings_table(meetings, fedwatch, panel, spy_bars, es_bars, spy_daily, vix):
    """Builds the extension's table: one row per meeting with its return, measures, controls, surprise and sample flags."""
    # A futures trading day = a date with at least one positive settlement. The panel
    # held 931 Databento rows with settlement 0.0 (contracts 24-60 months out, checked
    # 2026-12-09); on Good Friday 2022 (2022-04-15) such a row was the only one that day.
    # The clean step (PR #22) now drops those rows, so this filter only guards against their return.
    valid = panel[panel["settlement"] > 0]
    days = pd.DatetimeIndex(np.sort(valid["date"].unique()))
    rates = dict(zip(zip(valid["date"], valid["contract_month"]), valid["rate_settlement"]))
    nyse = nyse_days(SAMPLE_START - pd.Timedelta(days=60), SAMPLE_END)
    cutoffs = sorted({window_cutoff(t) for t in meetings["release_time"].dropna()})
    spy_prices = {c: prices_at(spy_bars, c, nyse) for c in cutoffs}
    es_prices = {c: prices_at(es_bars, c, nyse) for c in cutoffs}
    es_contracts = {c: contracts_at(es_bars, c, nyse) for c in cutoffs}
    spy_daily = spy_daily.set_index("date")

    rows = []
    for m in meetings.itertuples(index=False):
        row = {"meeting": m.meeting, "release_time": m.release_time, "prev_meeting": m.prev_meeting}
        path = expectation_path(fedwatch, m.meeting)
        row.update(path_measures(path, days, m.meeting, m.prev_meeting))

        at_t2 = fedwatch[(fedwatch["meeting"] == m.meeting) & (fedwatch["date"] == row["date_t2"])]
        if len(at_t2):
            at_t2 = at_t2.iloc[0]
            row["certainty"] = at_t2["certainty"]
            row["predicted_miss_bp"] = predicted_miss_bp(at_t2["p_hi"])
            row["expected_move_bp"] = at_t2["expected_hikes"] * HIKE_BP
            row["noise_multiplier"] = at_t2["noise_multiplier"]
            row["unscheduled_move"] = bool(at_t2["unscheduled_move"])
        # The largest noise multiplier over the 21 trading days to t-2 (a flag, not a filter).
        window = fedwatch[(fedwatch["meeting"] == m.meeting)
                          & fedwatch["date"].isin(days[days <= row["date_t2"]][-21:])]
        row["noise_max_20"] = window["noise_multiplier"].max()

        cutoff = window_cutoff(m.release_time) if pd.notna(m.release_time) else None
        row["window_end"] = cutoff.strftime("%H:%M") if cutoff is not None else None
        row["r_spy"] = np.nan
        row["r_es"] = np.nan
        row["es_roll"] = False
        if cutoff is not None:
            raw = window_log_return(spy_prices[cutoff], m.meeting)
            if m.meeting in spy_daily.index and pd.notna(raw):
                d = spy_daily.loc[m.meeting]
                row["r_spy"] = add_dividend_and_rf(raw, d["ret"], d["retx"], d["rf"])
            # E-mini needs no dividend or risk-free adjustment (calc_intraday_window_returns.py).
            # A window whose E-mini contract changes between the day before and the meeting
            # day is left empty. Found after the lock (2026-12-09): 7 of the 57 SPY/E-mini
            # overlap windows and 6 of the 15 E-mini-only windows cross a contract switch.
            row["es_roll"] = crosses_switch(es_contracts[cutoff], m.meeting)
            if not row["es_roll"]:
                row["r_es"] = window_log_return(es_prices[cutoff], m.meeting)
        row["vix"] = vix_before(vix, nyse, m.meeting)
        row["kuttner_bp"] = kuttner_surprise(panel, days, m.meeting)
        row.update(alternative_measures(certainty_path(fedwatch, m.meeting), rates, days, row["date_t2"]))
        rows.append(row)

    df = pd.DataFrame(rows)
    # SPY wherever its return exists (CRSP and TAQ end 2024-12-31 on disk), E-mini after.
    df["ret"] = df["r_spy"].where(df["r_spy"].notna(), df["r_es"])
    df["ret_source"] = np.where(df["r_spy"].notna(), "spy", np.where(df["r_es"].notna(), "es", ""))
    df["abs_kuttner_bp"] = df["kuttner_bp"].abs()
    df["zlb"] = in_zlb(df["meeting"])
    df["post"] = (df["meeting"] >= POST_START).astype(float)
    df["dropped"] = df["meeting"].isin(DROPPED_MEETINGS)
    # A meeting is in the sample if it isn't ZLB or dropped and has every field the regressions use.
    needed = ["ret", "rv20", "gradient", "certainty", "vix", "expected_move_bp"]
    df["in_sample"] = ~df["zlb"] & ~df["dropped"] & df[needed].notna().all(axis=1)
    return df


def check_splice(df):
    """Compares SPY and E-mini returns on the meetings where both exist: correlation, mean gap in bp, and pass or fail."""
    both = df[~df["zlb"] & ~df["dropped"] & df["r_spy"].notna() & df["r_es"].notna()]
    corr = both["r_spy"].corr(both["r_es"])
    gap_bp = 100 * (both["r_spy"] - both["r_es"]).mean()
    passed = bool(corr >= SPLICE_MIN_CORR and abs(gap_bp) <= SPLICE_MAX_GAP_BP)
    return {"n": len(both), "corr": corr, "gap_bp": gap_bp, "passed": passed}


def load_inputs(data_dir=DATA_DIR, fedwatch_dir=None):
    """Loads every input build_meetings_table needs; fedwatch_dir lets the FedWatch output live outside DATA_DIR."""
    data_dir = Path(data_dir)
    fedwatch_dir = Path(fedwatch_dir) if fedwatch_dir is not None else data_dir
    return {
        "meetings": load_meeting_list(data_dir),
        "fedwatch": pd.read_parquet(fedwatch_dir / FEDWATCH_MEETINGS_PARQUET),
        "panel": pd.read_parquet(
            data_dir / PANEL_PARQUET, columns=["date", "contract_month", "settlement", "rate_settlement"]
        ),
        "spy_bars": load_spy_bars(data_dir),
        "es_bars": load_es_bars_with_contract(data_dir),
        "spy_daily": pd.read_parquet(data_dir / SPY_DAILY_PARQUET),
        "vix": pd.read_parquet(data_dir / OTHER_SERIES_PARQUET)[VIX_COLUMN].dropna(),
    }


if __name__ == "__main__":
    df = build_meetings_table(**load_inputs())
    splice = check_splice(df)
    print(f"SPY vs E-mini on {splice['n']} meetings: corr {splice['corr']:.4f}, mean gap {splice['gap_bp']:.2f} bp")
    if not splice["passed"]:
        raise SystemExit("SPY and E-mini returns disagree beyond the tolerance; check for E-mini roll windows.")
    df.to_parquet(DATA_DIR / MEETINGS_OUT)
    sample = df[df["in_sample"]]
    print(f"Saved {len(df)} meetings ({len(sample)} in the sample) to {DATA_DIR / MEETINGS_OUT}")
