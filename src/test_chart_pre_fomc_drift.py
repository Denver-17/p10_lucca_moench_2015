"""Tests for chart_pre_fomc_drift, on small made-up inputs."""

import numpy as np
import pandas as pd
import pytest

import chart_pre_fomc_drift as charts
from fomc_dates import EXCLUDED_DATES


def _returns():
    days = pd.bdate_range("1994-08-01", "1996-12-31")
    return pd.DataFrame({"date": days, "rx_close": np.linspace(-1.0, 1.0, len(days))})


def test_the_two_lines_add_up_to_holding_the_index_every_day():
    returns = _returns()
    fomc = pd.to_datetime(["1994-09-27", "1994-11-15", "1995-02-01"])
    out = charts.split_cumulative_returns(returns, fomc)
    kept = returns[(returns["date"] >= charts.START) & ~returns["date"].isin(EXCLUDED_DATES)]
    total = out["fomc_days"] + out["other_days"]
    assert total.to_numpy() == pytest.approx(kept["rx_close"].cumsum().to_numpy())


def test_fomc_line_only_moves_on_fomc_days():
    returns = _returns()
    fomc = pd.to_datetime(["1994-09-27", "1995-02-01"])
    out = charts.split_cumulative_returns(returns, fomc).set_index("date")
    steps = out["fomc_days"].diff().fillna(out["fomc_days"].iloc[0])
    assert set(steps[steps != 0].index) == set(fomc)
    by_date = returns.set_index("date")["rx_close"]
    assert out["fomc_days"].iloc[-1] == pytest.approx(by_date[fomc].sum())


def test_sample_starts_in_september_1994_and_drops_the_excluded_days():
    out = charts.split_cumulative_returns(_returns(), pd.to_datetime(["1995-02-01"]))
    assert out["date"].min() == pd.Timestamp("1994-09-01")
    assert pd.Timestamp("1996-03-26") in set(EXCLUDED_DATES)
    assert pd.Timestamp("1996-03-26") not in set(out["date"])


def test_end_date_cuts_the_sample():
    out = charts.split_cumulative_returns(_returns(), [], end="1995-06-30")
    assert out["date"].max() == pd.Timestamp("1995-06-30")
    assert (out["fomc_days"] == 0).all()


def test_cumulative_chart_has_one_line_per_group():
    out = charts.split_cumulative_returns(_returns(), pd.to_datetime(["1995-02-01"]))
    fig = charts.build_cumulative_chart(out)
    assert [trace.name for trace in fig.data] == [
        "Scheduled FOMC announcement days",
        "All other days",
    ]
    assert len(fig.data[0].x) == len(out)


def test_figure_1_chart_has_two_named_lines_and_four_bands():
    n = 3 * charts.MINUTES_PER_DAY
    paths = pd.DataFrame(
        {name: np.zeros(n) for name in
         ["fomc_mean", "fomc_low", "fomc_high", "other_mean", "other_low", "other_high"]}
    )  # fmt: skip
    fig = charts.build_figure_1_chart(paths)
    assert len(fig.data) == 6
    assert [t.name for t in fig.data if t.showlegend is not False] == [
        "FOMC windows",
        "All other windows",
    ]
    assert charts.ANNOUNCEMENT_MINUTE < n
