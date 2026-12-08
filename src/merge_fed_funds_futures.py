"""[More documentation coming soon]

What this does:
- Splices the cleaned WRDS family 331 data (before SWITCH_DATE) and Databento data
  (from SWITCH_DATE on) into one long panel: every contract on every trading day,
  with implied rates (100 - price, as implied_rate in fedwatch.py).
  FedWatch uses this panel.
- Builds a daily series with the contract each roll rule picks and its rates.
  Table 8 uses this series.
- Window changes are NOT computed here. To keep a change within one contract, the
  table code should look up the previous day's rate for the SAME contract_month in
  the panel, not take the previous row of the daily series (the contract can roll
  between the two days).
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))

SWITCH_DATE = pd.Timestamp("2010-06-07")

LAST_THIRD = 2 / 3

# Price column -> implied-rate column.
RATE_COLUMNS = {
    "settlement": "rate_settlement",
    "open": "rate_open",
    "price_2pm": "rate_2pm",
    "price_145pm": "rate_145pm",
}

MEETINGS_CSV = "fomc_scheduled_meetings.csv"
WRDS_CLEAN_PARQUET = "fed_funds_wrds_clean.parquet"
DATABENTO_CLEAN_PARQUET = "fed_funds_databento_clean.parquet"
PANEL_PARQUET = "fed_funds_futures_panel.parquet"
SELECTED_PARQUET = "fed_funds_futures_selected.parquet"


def load_meetings(data_dir=DATA_DIR):
    """Loads the FOMC meeting dates.""" #NOTE: I MIGHT SWITCH THIS TO pull_fomc_dates.py
    meetings = pd.read_csv(Path(data_dir) / MEETINGS_CSV, parse_dates=["meeting_date"])
    return meetings["meeting_date"].sort_values().reset_index(drop=True)


def build_panel(wrds_clean, databento_clean, meetings):
    """
    Splices WRDS family 331 data before the switch date with 
    Databento data from then on into one panel of every contract on
    every trading day, with implied rates (100 − price) and each contract
    month's scheduled FOMC meeting.
    """
    before = wrds_clean[wrds_clean["date"] < SWITCH_DATE].assign(source="wrds")
    after = databento_clean[databento_clean["date"] >= SWITCH_DATE].assign(source="databento")
    # Columns one source lacks are left empty.
    panel = pd.concat([before, after], ignore_index=True)

    for price_column, rate_column in RATE_COLUMNS.items():
        panel[rate_column] = 100 - panel[price_column]

    # The scheduled meeting in each contract's month, if any. FedWatch needs this;
    # empty means a no-meeting month. Months with two scheduled meetings only occur
    # before 1988 in our CSV, before Fed funds futures existed, so keeping the last
    # meeting of such a month changes nothing in the panel.
    meeting_month = pd.Series(meetings.values, index=meetings.dt.to_period("M").dt.to_timestamp())
    meeting_month = meeting_month[~meeting_month.index.duplicated(keep="last")]
    panel["meeting_in_month"] = panel["contract_month"].map(meeting_month)

    return panel.sort_values(["date", "contract_month"]).reset_index(drop=True)


def paper_rule_month(dates):
    """Applies the rule from Lucca and Moench (2015) to pick the contract month used on each date."""
    # "the front month fed funds futures contract (or the second-month contract
    # if the FOMC falls in the last third of the month to address data-noise issues)"
    front = dates.dt.to_period("M").dt.to_timestamp()
    late = dates.dt.day > LAST_THIRD * dates.dt.days_in_month
    return front.where(~late, front + pd.DateOffset(months=1))


def next_meeting_rule(dates, meetings):
    """Returns the next scheduled meeting and its month."""
    position = meetings.searchsorted(dates, side="left")
    next_meeting = pd.Series(pd.NaT, index=dates.index, dtype="datetime64[ns]")
    found = position < len(meetings)
    next_meeting[found] = meetings.iloc[position[found]].values
    return next_meeting, next_meeting.dt.to_period("M").dt.to_timestamp()


def build_selected(panel, meetings):
    """"Builds one row per trading day with the contract each roll rule picks (the paper's and next-meeting) and that contract's implied rates."""
    selected = pd.DataFrame({"date": pd.Series(panel["date"].unique()).sort_values().reset_index(drop=True)})
    selected["paper_contract"] = paper_rule_month(selected["date"])
    selected["next_meeting"], selected["next_meeting_contract"] = next_meeting_rule(selected["date"], meetings)

    rate_columns = [c for c in panel.columns if c.startswith("rate_")]
    rates = panel[["date", "contract_month", "source"] + rate_columns]
    for prefix, contract_column in [("paper", "paper_contract"), ("next_meeting", "next_meeting_contract")]:
        picked = rates.rename(
            columns={"contract_month": contract_column, **{c: f"{prefix}_{c}" for c in rate_columns}, "source": f"{prefix}_source"}
        )
        selected = selected.merge(picked, on=["date", contract_column], how="left")
    return selected


if __name__ == "__main__":
    meetings = load_meetings()
    wrds_clean = pd.read_parquet(DATA_DIR / WRDS_CLEAN_PARQUET)
    databento_clean = pd.read_parquet(DATA_DIR / DATABENTO_CLEAN_PARQUET)

    panel = build_panel(wrds_clean, databento_clean, meetings)
    panel.to_parquet(DATA_DIR / PANEL_PARQUET)
    print(f"Saved panel: {len(panel):,} rows, {panel['date'].nunique():,} days to {DATA_DIR / PANEL_PARQUET}")

    selected = build_selected(panel, meetings)
    selected.to_parquet(DATA_DIR / SELECTED_PARQUET)
    missing = selected["paper_rate_settlement"].isna().sum()
    print(f"Saved selected series: {len(selected):,} days ({missing} without a paper-rule settlement) "
          f"to {DATA_DIR / SELECTED_PARQUET}")
