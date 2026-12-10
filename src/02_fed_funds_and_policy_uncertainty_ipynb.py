# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Fed funds futures, FedWatch and policy uncertainty
#
# The first notebook tours the stock returns, the Treasury yields, the foreign stock
# indexes and the release dates of other economic news. This one covers the rest of the
# data: fed funds futures, the FedWatch probabilities that the extension builds from
# them, the extension's table with one row per meeting, and the check of E-mini futures
# against SPY. It reads only files that the pipeline has already saved in the data
# directory, so it has to be run after `doit`.

# %%
"""A notebook that tours fed funds futures, FedWatch and the extension's per-meeting table.

Kept as a plain Python file in jupytext's percent format. The doit task
run_notebook_fed_funds turns it into a notebook, runs it and saves it in OUTPUT_DIR. It
reads only files that the pipeline has already saved.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
pd.set_option("display.float_format", "{:.3f}".format)

# %% [markdown]
# ## 1. Fed funds futures: one panel from two sources
#
# A fed funds futures contract settles at 100 minus the average federal funds rate over
# its month, so 100 minus its price is the rate the market expects for that month. The
# panel has every contract on every trading day. Datastream (through WRDS) covers the
# early years and Databento the later ones; the `source` column says which.

# %%
panel = pd.read_parquet(DATA_DIR / "fed_funds_futures_panel.parquet")
panel[["date", "contract_month", "source", "settlement", "rate_settlement"]].tail()

# %% [markdown]
# The two sources do not overlap in the panel: each day comes from one of them.

# %%
coverage = panel.groupby("source")["date"].agg(["min", "max", "nunique"])
coverage.columns = ["first day", "last day", "trading days"]
coverage.sort_values("first day")

# %% [markdown]
# The number of contract months quoted on a trading day, averaged by year. The extension
# needs only the months around the next two meetings.

# %%
per_day = panel.groupby("date")["contract_month"].nunique()
per_year = per_day.groupby(per_day.index.year).mean()
ax = per_year.plot(kind="bar", figsize=(11, 3), width=0.8)
ax.set_xticks(range(0, len(per_year), 5))
ax.set_xticklabels(per_year.index[::5], rotation=0)
ax.set_xlabel("")
ax.set_ylabel("Contracts per day, yearly average")
ax.set_title("Fed funds futures contracts quoted per trading day")
plt.show()

# %% [markdown]
# ## 2. The contract used for Table 8
#
# Table 8 follows the paper's rule: the current month's contract in the first two thirds
# of the month and the next month's contract after that. The implied rate of that
# contract tracks the federal funds rate the market expects over the coming weeks. The
# dashed line marks the first day taken from Databento.

# %%
selected = pd.read_parquet(DATA_DIR / "fed_funds_futures_selected.parquet")
first_databento_day = panel.loc[panel["source"] == "databento", "date"].min()
ax = selected.set_index("date")["paper_rate_settlement"].plot(figsize=(11, 3.5), linewidth=1)
ax.axvline(first_databento_day, color="grey", linestyle="--", linewidth=1)
ax.set_xlabel("")
ax.set_ylabel("Implied rate, percent")
ax.set_title("Rate implied by the fed funds futures contract of the paper's rule")
plt.show()

# %% [markdown]
# ## 3. FedWatch: the market's odds for the next meeting
#
# From the futures prices around a meeting, CME's FedWatch method backs out how many
# 25 basis point moves the market expects at that meeting and the probabilities of the
# two outcomes on either side of that expectation. `certainty` is 0 when the two
# outcomes are equally likely and 1 when one of them is certain. Rank 1 is the next
# meeting.

# %%
fedwatch = pd.read_parquet(DATA_DIR / "fedwatch_meetings.parquet")
next_meeting = fedwatch[fedwatch["rank"] == 1].sort_values("date")
columns = ["date", "meeting", "expected_hikes", "move_lo_bp", "p_lo", "move_hi_bp", "p_hi", "certainty"]
next_meeting[columns].tail()

# %% [markdown]
# The expected move at the next meeting, in basis points, on every day of the sample.
# Positive values are expected increases of the target rate.

# %%
expected_move_bp = next_meeting.set_index("date")["expected_hikes"] * 25
ax = expected_move_bp.plot(figsize=(11, 3.5), linewidth=0.8)
ax.axhline(0, color="black", linewidth=0.5)
ax.set_xlabel("")
ax.set_ylabel("Basis points")
ax.set_title("FedWatch: expected move at the next FOMC meeting")
plt.show()

# %% [markdown]
# For one meeting the path looks like this: the expected move and the certainty on each
# trading day while that meeting was the next one. The extension measures how much the
# expected move changes from day to day over the last 20 trading days.

# %%
past = next_meeting[next_meeting["meeting"] <= next_meeting["date"].max()]
last_meeting = past["meeting"].max()
path = past[past["meeting"] == last_meeting].set_index("date")
fig, axes = plt.subplots(1, 2, figsize=(11, 3.2))
(path["expected_hikes"] * 25).plot(ax=axes[0], marker="o", markersize=3)
axes[0].set_title(f"Expected move before the meeting of {last_meeting:%B %d, %Y}")
axes[0].set_ylabel("Basis points")
path["certainty"].plot(ax=axes[1], marker="o", markersize=3, color="tab:green")
axes[1].set_title("Certainty (0 = coin flip, 1 = certain)")
axes[1].set_ylim(-0.05, 1.05)
for ax in axes:
    ax.set_xlabel("")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## 4. The extension's table: one row per meeting
#
# For every scheduled meeting since our intraday SPY data begin, the table has the
# pre-FOMC return, the three uncertainty measures taken two trading days before the
# meeting, and the controls. `rv20` is the root mean square of the daily changes in the
# expected move over 20 trading days, `gradient` is that volatility in the last five
# days minus the fifteen before, and `certainty` is as above.

# %%
meetings = pd.read_parquet(DATA_DIR / "policy_uncertainty_meetings.parquet")
columns = ["meeting", "ret", "rv20", "gradient", "certainty", "vix", "expected_move_bp", "zlb", "in_sample"]
meetings[columns].tail()

# %% [markdown]
# Meetings at the zero lower bound are left out of the regressions, because the next
# rate decision was not in doubt then, and two more meetings are dropped; the report
# says which and why.

# %%
pd.Series(
    {
        "scheduled meetings in the table": len(meetings),
        "at the zero lower bound": int(meetings["zlb"].sum()),
        "dropped": int(meetings["dropped"].sum()),
        "in the regression sample": int(meetings["in_sample"].sum()),
    },
    name="meetings",
).to_frame()

# %% [markdown]
# The two main measures at each meeting. Grey points are meetings outside the sample.

# %%
sample = meetings[meetings["in_sample"]]
outside = meetings[~meetings["in_sample"]]
fig, axes = plt.subplots(2, 1, figsize=(11, 5), sharex=True)
for ax, column, label in [(axes[0], "rv20", "20-day vol, bp per day"), (axes[1], "certainty", "Certainty")]:
    ax.scatter(outside["meeting"], outside[column], s=12, color="lightgrey", label="not in the sample")
    ax.scatter(sample["meeting"], sample[column], s=14, color="tab:blue", label="in the sample")
    ax.set_ylabel(label)
axes[0].legend(loc="upper right", frameon=False)
axes[0].set_title("Uncertainty about the decision, two trading days before each meeting")
plt.tight_layout()
plt.show()

# %% [markdown]
# The question of the extension in one picture: is the pre-FOMC return larger when the
# market was less sure of the decision? The regressions in the report answer it with
# controls and proper standard errors; this is only the raw scatter.

# %%
fig, axes = plt.subplots(1, 2, figsize=(11, 3.5), sharey=True)
for ax, column, label in [(axes[0], "rv20", "20-day vol, bp per day"), (axes[1], "certainty", "Certainty")]:
    ax.scatter(sample[column], sample["ret"], s=14, alpha=0.7)
    ax.axhline(0, color="black", linewidth=0.5)
    ax.set_xlabel(label)
    ax.set_title(f"Correlation with the return: {sample[column].corr(sample['ret']):.2f}")
axes[0].set_ylabel("Pre-FOMC return, percent")
plt.tight_layout()
plt.show()

# %% [markdown]
# Averages before the zero lower bound and from December 2015 on. The extension's second
# question is whether uncertainty about the decision fell along with the drift; these
# are the raw averages behind the answer in the report.

# %%
period = sample["post"].map({0.0: "2003 to 2008", 1.0: "from December 2015"})
by_period = sample.groupby(period)[["ret", "rv20", "gradient", "certainty", "vix"]].mean()
by_period["meetings"] = sample.groupby(period).size()
by_period

# %% [markdown]
# ## 5. E-mini futures against SPY
#
# The continuous E-mini series changes contract every quarter, and on that day its
# return is the price difference between two contracts. This check, built with the
# intraday returns, is why the project uses SPY for its results and leaves out futures
# returns measured across two contracts.

# %%
pd.read_parquet(DATA_DIR / "intraday_roll_check.parquet").T
