"""Interactive charts for the ChartBook site.

Two charts, both built from files the pipeline has already saved:

  - figure_1_interactive.html: the paper's Figure 1. The average cumulative return on
    SPY, minute by minute, over the three days centered on a scheduled FOMC
    announcement, next to the same average over all other three-day windows.
    Input: DATA_DIR/figure_1.parquet.

  - cumulative_fomc_day_return.html: what the result looks like through time. The sum
    of S&P 500 close-to-close excess returns earned on scheduled FOMC announcement days
    only, next to the sum earned on all other days, from September 1994 to END_DATE.
    The first line uses about eight days a year and the second about 244.
    Inputs: DATA_DIR/clean_daily_returns.parquet and the FOMC calendar.
    This chart uses the close-to-close return on the announcement day, which is
    available in every year. It is not the 2pm-to-2pm window of the paper's main
    result: it also contains the two hours after the announcement.

The numbers behind the second chart are saved to DATA_DIR/cumulative_fomc_day_return.parquet.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from fomc_dates import EXCLUDED_DATES, load_announcement_dates
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))
END_DATE = config("END_DATE")
REPLICATION_END_DATE = config("REPLICATION_END_DATE")

START = "1994-09-01"  # first month of the paper's main sample
MINUTES_PER_DAY = 391  # 9:30 to 16:00 inclusive, as in figure_1_cumulative_returns.py
ANNOUNCEMENT_MINUTE = MINUTES_PER_DAY + 285  # 14:15 on the second day


def split_cumulative_returns(returns, fomc_dates, start=START, end=None):
    """Cumulative log excess return earned on FOMC days and on all other days.

    returns: DataFrame with date and rx_close (percent), one row per trading day.
    fomc_dates: the scheduled announcement dates.
    Returns one row per trading day with columns date, fomc_days and other_days: the sum
    so far of rx_close over the days of each kind. The two columns add up to the
    cumulative return of holding the index on every day.
    """
    data = returns.loc[returns["rx_close"].notna(), ["date", "rx_close"]].sort_values("date")
    data = data[data["date"] >= start]
    if end is not None:
        data = data[data["date"] <= end]
    data = data[~data["date"].isin(EXCLUDED_DATES)]
    is_fomc = data["date"].isin(pd.DatetimeIndex(fomc_dates))
    out = pd.DataFrame({"date": data["date"]})
    out["fomc_days"] = data["rx_close"].where(is_fomc, 0.0).cumsum()
    out["other_days"] = data["rx_close"].where(~is_fomc, 0.0).cumsum()
    return out.reset_index(drop=True)


def build_cumulative_chart(cumulative, paper_end=REPLICATION_END_DATE):
    """Line chart of the two cumulative sums, with a line at the end of the paper's sample."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=cumulative["date"], y=cumulative["fomc_days"], name="Scheduled FOMC announcement days"
        )
    )
    fig.add_trace(go.Scatter(x=cumulative["date"], y=cumulative["other_days"], name="All other days"))
    fig.add_vline(x=pd.Timestamp(paper_end), line_dash="dash", line_color="gray")
    fig.add_annotation(
        x=pd.Timestamp(paper_end), y=1, yref="paper", text="end of the paper's sample",
        showarrow=False, xanchor="right", yanchor="top",
    )  # fmt: skip
    fig.update_layout(
        title="S&P 500: cumulative excess return on FOMC announcement days and on all other days",
        xaxis_title="",
        yaxis_title="Cumulative log excess return, percent",
        legend={"orientation": "h", "y": -0.15},
    )
    return fig


def build_figure_1_chart(paths):
    """Interactive version of Figure 1. paths: the table saved by figure_1_cumulative_returns.py."""
    minutes = list(range(len(paths)))
    fig = go.Figure()
    for prefix, label in [("fomc", "FOMC windows"), ("other", "All other windows")]:
        fig.add_trace(go.Scatter(x=minutes, y=paths[f"{prefix}_mean"], name=label))
        for bound in ("low", "high"):
            fig.add_trace(
                go.Scatter(
                    x=minutes, y=paths[f"{prefix}_{bound}"], name=f"{label}, {bound}er band",
                    line={"width": 0.5, "dash": "dot"}, showlegend=False,
                )
            )  # fmt: skip
    fig.add_vline(x=ANNOUNCEMENT_MINUTE, line_dash="dash", line_color="gray")
    fig.add_annotation(
        x=ANNOUNCEMENT_MINUTE, y=1, yref="paper", text="2:15pm announcement",
        showarrow=False, xanchor="left", yanchor="top",
    )  # fmt: skip
    day_starts = [day * MINUTES_PER_DAY for day in range(3)]
    fig.update_layout(
        title="Average cumulative return on SPY over three days around an FOMC announcement",
        xaxis={
            "tickvals": day_starts,
            "ticktext": ["Day before, 9:30", "Announcement day, 9:30", "Day after, 9:30"],
        },
        yaxis_title="Cumulative log return, percent",
        legend={"orientation": "h", "y": -0.15},
    )
    return fig


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    paths = pd.read_parquet(DATA_DIR / "figure_1.parquet")
    build_figure_1_chart(paths).write_html(
        OUTPUT_DIR / "figure_1_interactive.html", include_plotlyjs="cdn"
    )

    returns = pd.read_parquet(DATA_DIR / "clean_daily_returns.parquet")
    fomc_dates = load_announcement_dates(start=START, end=str(pd.Timestamp(END_DATE).date()))
    cumulative = split_cumulative_returns(returns, fomc_dates, end=END_DATE)
    cumulative.to_parquet(DATA_DIR / "cumulative_fomc_day_return.parquet")
    build_cumulative_chart(cumulative).write_html(
        OUTPUT_DIR / "cumulative_fomc_day_return.html", include_plotlyjs="cdn"
    )
    last = cumulative.iloc[-1]
    print(
        f"Through {last['date'].date()}: {last['fomc_days']:.1f}% on FOMC days, "
        f"{last['other_days']:.1f}% on all other days"
    )
