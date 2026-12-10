"""Tests for Tables 4, 5 and 12: helpers, and our numbers against the paper's."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import paper_values as pv
import pull_databento_es
from fomc_regression import format_table
from settings import config
from table_4_alternative_samples import meetings_without_return

DATA_DIR = Path(config("DATA_DIR"))
TABLE_4 = DATA_DIR / "table_4.parquet"
TABLE_5 = DATA_DIR / "table_5.parquet"
TABLE_12 = DATA_DIR / "table_12.parquet"


def needs(path):
    return pytest.mark.skipif(not path.exists(), reason="needs the table to be built")


# Tolerances, from paper_values.py with every other tolerance. The first three were
# fixed on December 2, before any of these tables was computed. The observation
# tolerance was added on December 7, after the results were known, so it is a check
# on the sample and not a replication target.
TOLERANCE_COEFFICIENT = pv.TOLERANCES["table4_coef"]
TOLERANCE_STANDARD_ERROR = pv.TOLERANCES["table4_se"]
TOLERANCE_FOMC_COUNT = pv.TOLERANCES["table4_n_fomc"]
TOLERANCE_OBSERVATIONS = pv.TOLERANCES["table4_obs"]

# Paper's Table 4, the two columns that use daily data only and are therefore
# measured on the same basis as ours.
PAPER_TABLE_4 = {
    "1960-1979": {"coef": 0.005, "se": 0.04, "const": 0.006, "obs": 5012, "n_fomc": 280},
    "1980-1993": {"coef": 0.204, "se": 0.09, "const": 0.020, "obs": 3539, "n_fomc": 113},
}
# Paper's Table 12, the cells measured on the same basis as ours: every scheme for
# samples ending in 1990 and 1995 (daily data only, apart from four meetings at the end
# of 1994), and the five-year window ending in 2010 (intraday data only).
# (panel, end year) -> coefficient
PAPER_TABLE_12 = {
    ("Five years rolling", "1990"): 0.26,
    ("Ten years rolling", "1990"): 0.25,
    ("Five years exponential", "1990"): 0.15,
    ("Ten years exponential", "1990"): 0.10,
    ("Five years rolling", "1995"): 0.11,
    ("Ten years rolling", "1995"): 0.19,
    ("Five years exponential", "1995"): 0.14,
    ("Ten years exponential", "1995"): 0.10,
    ("Five years rolling", "2010"): 0.65,
}
SIGNIFICANT = 1.96


# ---------- Helpers (no data needed) ----------


def test_format_table_prints_counts_as_whole_numbers():
    table = pd.DataFrame({"a": [0.1364, 12890.0, np.nan]}, index=["coef", "Obs.", "N. of FOMC"])
    printed = format_table(table)
    assert printed.loc["coef", "a"] == "0.136"
    assert printed.loc["Obs.", "a"] == "12,890"
    assert printed.loc["N. of FOMC", "a"] == ""


def test_format_table_handles_a_panel_index():
    index = pd.MultiIndex.from_tuples([("Five years rolling", "t-stat"), ("Five years rolling", "Obs.")])
    printed = format_table(pd.DataFrame({"1990": [1.623, 1263.0]}, index=index), decimals=2)
    assert list(printed["1990"]) == ["1.62", "1,263"]


def test_a_meeting_on_a_day_with_no_return_is_reported():
    returns = pd.DataFrame(
        {"date": pd.to_datetime(["1965-11-01", "1965-11-03", "1965-11-23"]), "rx": [0.1, 0.2, 0.3]}
    )
    meetings = pd.DatetimeIndex(["1965-11-02", "1965-11-23", "1966-01-11"])
    dropped = meetings_without_return(returns, meetings, "1965-01-01", "1965-12-31")
    assert dropped == [pd.Timestamp("1965-11-02")]


class FakeDatabento:
    def __init__(self, cost):
        self.cost, self.downloads = cost, 0
        self.metadata, self.timeseries = self, self

    def get_cost(self, **kwargs):
        return self.cost

    def get_range(self, **kwargs):
        self.downloads += 1

        class Result:
            def to_df(self):
                return pd.DataFrame({"close": [1.0]}, index=pd.Index([0], name="ts_event"))

        return Result()


def test_databento_pull_stops_when_the_request_is_not_free():
    client = FakeDatabento(cost=12.5)
    with pytest.raises(SystemExit):
        pull_databento_es.pull_es_minute_bars(client, "2020-01-01", "2020-02-01")
    assert client.downloads == 0


def test_databento_pull_runs_when_the_request_is_free():
    client = FakeDatabento(cost=0.0)
    bars = pull_databento_es.pull_es_minute_bars(client, "2020-01-01", "2020-02-01")
    assert client.downloads == 1 and len(bars) == 1


# ---------- Our numbers against the paper's (skip until the tables are built) ----------


@needs(TABLE_4)
@pytest.mark.parametrize("sample", list(PAPER_TABLE_4))
def test_table_4_daily_columns_match_the_paper(sample):
    ours, paper = pd.read_parquet(TABLE_4)[sample], PAPER_TABLE_4[sample]
    assert abs(ours["pre-FOMC dummy"] - paper["coef"]) <= TOLERANCE_COEFFICIENT
    assert abs(ours["pre-FOMC dummy s.e."] - paper["se"]) <= TOLERANCE_STANDARD_ERROR
    assert abs(ours["Const."] - paper["const"]) <= TOLERANCE_COEFFICIENT
    assert abs(ours["Obs."] - paper["obs"]) <= TOLERANCE_OBSERVATIONS
    assert abs(ours["N. of FOMC"] - paper["n_fomc"]) <= TOLERANCE_FOMC_COUNT


@needs(TABLE_4)
def test_table_4_drift_is_absent_before_1980_and_present_after():
    table = pd.read_parquet(TABLE_4)
    t_stat = table.loc["pre-FOMC dummy"] / table.loc["pre-FOMC dummy s.e."]
    assert abs(t_stat["1960-1979"]) < SIGNIFICANT
    assert (t_stat[["1980-1993", "1980-2011", "1960-2011"]] > SIGNIFICANT).all()


@needs(TABLE_5)
@pytest.mark.parametrize("column", ["Post-1994", "Post-1980"])
def test_table_5_the_pre_fomc_window_stands_out(column):
    """The paper's finding: no run-up before the window and no reversal after it."""
    table = pd.read_parquet(TABLE_5)
    rows = [r for r in table.index if r.startswith("t")]
    t_stat = table.loc[rows, f"{column} coef."] / table.loc[rows, f"{column} s.e."]
    assert t_stat["t+1"] > SIGNIFICANT
    assert t_stat.abs().idxmax() == "t+1"
    assert table.loc["Sum before p-value", f"{column} coef."] > 0.10
    assert table.loc["Sum after p-value", f"{column} coef."] > 0.10


@needs(TABLE_12)
@pytest.mark.parametrize("cell", list(PAPER_TABLE_12))
def test_table_12_comparable_cells_match_the_paper(cell):
    panel, year = cell
    table = pd.read_parquet(TABLE_12)
    ours = table.loc[(panel, "pre-FOMC dummy"), year]
    assert abs(ours - PAPER_TABLE_12[cell]) <= TOLERANCE_COEFFICIENT


@needs(TABLE_12)
def test_table_12_every_estimate_is_positive():
    table = pd.read_parquet(TABLE_12)
    coefficients = table.xs("pre-FOMC dummy", level=1)
    assert (coefficients > 0).all().all()
