"""Replicate Figure 1 of Lucca and Moench (2015): cumulative returns around FOMC days.

For every three-day window (the day before, the day of, and the day after),
computes the cumulative SPY return minute by minute from the 9:30 open of the
first day. Plots the average path for windows centered on scheduled FOMC
announcements against the average for windows that contain no announcement,
with pointwise 95% confidence bands. As in the paper's figure, returns exclude
dividends and are not in excess of the risk-free rate.
Our intraday data starts in September 2003, so the sample is September 2003 to
March 2011 rather than from 1994.
Saves OUTPUT_DIR/figure_1.png, figure_1.pdf and DATA_DIR/figure_1.parquet.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from fomc_dates import load_announcement_dates
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

SAMPLE_START = "2003-09-01"
SAMPLE_END = "2011-03-31"
MINUTES_PER_DAY = 391  # 9:30 through 16:00, one bar per minute
ANNOUNCEMENT_MINUTE = MINUTES_PER_DAY + 285  # 2:15pm on the middle day
TWO_PM_MINUTE = MINUTES_PER_DAY + 269  # the 13:59 bar on the middle day

FOMC_COLOR = "#257de0"
OTHER_COLOR = "#f47230"


def load_log_price_grid(data_dir=DATA_DIR, start=SAMPLE_START, end=SAMPLE_END):
    """Return log SPY prices with one row per day and one column per minute."""
    files = sorted((data_dir / "taq_spy_minute").glob("*.parquet"))
    bars = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    bars["date"] = bars["minute"].dt.normalize()
    bars = bars[(bars["date"] >= start) & (bars["date"] <= end)].copy()
    clock = bars["minute"].dt.hour * 60 + bars["minute"].dt.minute
    bars["minute_of_day"] = clock - (9 * 60 + 30)
    bars["last_price"] = bars["last_price"].astype(float)
    grid = bars.pivot(index="date", columns="minute_of_day", values="last_price")
    grid = grid.reindex(columns=range(MINUTES_PER_DAY)).ffill(axis=1).bfill(axis=1)
    return np.log(grid)


def build_three_day_paths(log_prices):
    """Return cumulative returns (percent) over each three-day window.

    Each row is one window, indexed by its middle day. Returns are measured
    from the first bar of the first day.
    """
    values = log_prices.to_numpy()
    paths = np.hstack([values[:-2], values[1:-1], values[2:]])
    paths = 100 * (paths - values[:-2, [0]])
    return pd.DataFrame(paths, index=log_prices.index[1:-1])


def mean_and_band(paths, overlap_lags=0):
    """Return the pointwise mean and 95% band, Newey-West if windows overlap."""
    x = paths.to_numpy()
    n = len(x)
    mean = x.mean(axis=0)
    demeaned = x - mean
    variance = (demeaned**2).sum(axis=0) / n
    for lag in range(1, overlap_lags + 1):
        weight = 1 - lag / (overlap_lags + 1)
        covariance = (demeaned[lag:] * demeaned[:-lag]).sum(axis=0) / n
        variance = variance + 2 * weight * covariance
    half_width = 1.96 * np.sqrt(variance / n)
    return mean, mean - half_width, mean + half_width


PAPER_TITLE = "SPY cumulative returns around FOMC announcements, Sep 2003 to Mar 2011"


def plot_figure(
    fomc, other, n_fomc, n_other, path_stem,
    announcement_minute=ANNOUNCEMENT_MINUTE, announcement_label="2:15pm", title=PAPER_TITLE,
):  # fmt: skip
    """Draw the two average paths with their confidence bands and save the figure."""
    x = np.arange(3 * MINUTES_PER_DAY)
    fig, ax = plt.subplots(figsize=(10, 5))

    for (mean, low, high), color, style, label in [
        (other, OTHER_COLOR, "--", f"Windows with no announcement (n = {n_other:,})"),
        (fomc, FOMC_COLOR, "-", f"Scheduled FOMC announcements (n = {n_fomc})"),
    ]:
        ax.fill_between(x, low, high, color=color, alpha=0.15, linewidth=0)
        ax.plot(x, mean, color=color, linestyle=style, linewidth=2, label=label)

    ax.axhline(0, color="#888888", linewidth=0.8)
    for boundary in (MINUTES_PER_DAY, 2 * MINUTES_PER_DAY):
        ax.axvline(boundary, color="#cccccc", linewidth=0.8)
    ax.axvline(announcement_minute, color="#444444", linestyle=":", linewidth=1.2)
    ax.annotate(
        f"{announcement_label}\nannouncement",
        xy=(announcement_minute, ax.get_ylim()[1]),
        xytext=(6, -4),
        textcoords="offset points",
        va="top",
        fontsize=9,
        color="#444444",
    )

    ticks, labels = [], []
    for day in range(3):
        for offset, text in [(0, "9:30"), (150, "12:00"), (270, "14:00")]:
            ticks.append(day * MINUTES_PER_DAY + offset)
            labels.append(text)
    ax.set_xticks(ticks, labels, fontsize=9)
    for day, name in enumerate(["Day before", "Announcement day", "Day after"]):
        ax.text(
            (day + 0.5) * MINUTES_PER_DAY, -0.14, name,
            transform=ax.get_xaxis_transform(), ha="center", fontsize=10,
        )

    ax.set_xlim(0, 3 * MINUTES_PER_DAY - 1)
    ax.set_ylabel("Cumulative return (%)")
    ax.set_title(title)
    ax.grid(axis="y", color="#eeeeee", linewidth=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(path_stem.with_suffix(".png"), dpi=200)
    fig.savefig(path_stem.with_suffix(".pdf"))
    plt.close(fig)


def average_paths(start, end, fomc_dates, all_fomc_dates=None):
    """Average three-day paths for windows centered on fomc_dates and for windows with no meeting.

    all_fomc_dates: every scheduled meeting in the period, if fomc_dates is only some of
    them, so that a window around any meeting is kept out of the comparison group.
    Returns (fomc, other, number of FOMC windows, number of other windows); fomc and
    other are (mean, low, high) from mean_and_band.
    """
    log_prices = load_log_price_grid(start=start, end=end)
    paths = build_three_day_paths(log_prices)
    is_event = log_prices.index.isin(fomc_dates)
    is_meeting = log_prices.index.isin(fomc_dates if all_fomc_dates is None else all_fomc_dates)
    contains_meeting = is_meeting[:-2] | is_meeting[1:-1] | is_meeting[2:]

    fomc_paths = paths[is_event[1:-1]]
    other_paths = paths[~contains_meeting]
    fomc = mean_and_band(fomc_paths)
    other = mean_and_band(other_paths, overlap_lags=2)
    return fomc, other, len(fomc_paths), len(other_paths)


def save_paths(fomc, other, path):
    """Save the two average paths and their bands, one row per minute."""
    pd.DataFrame(
        {
            "fomc_mean": fomc[0], "fomc_low": fomc[1], "fomc_high": fomc[2],
            "other_mean": other[0], "other_low": other[1], "other_high": other[2],
        }
    ).to_parquet(path)  # fmt: skip


if __name__ == "__main__":
    fomc, other, n_fomc, n_other = average_paths(SAMPLE_START, SAMPLE_END, load_announcement_dates())

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plot_figure(fomc, other, n_fomc, n_other, OUTPUT_DIR / "figure_1")
    save_paths(fomc, other, DATA_DIR / "figure_1.parquet")

    print("FOMC windows:", n_fomc, " other windows:", n_other)
    print("FOMC path at 2pm on announcement day:", round(fomc[0][TWO_PM_MINUTE], 3))
    print("FOMC path at final close:", round(fomc[0][-1], 3))
    print("Other path at final close:", round(other[0][-1], 3))