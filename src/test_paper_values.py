"""Checks that the numbers transcribed in paper_values.py are internally consistent.

These tests do not touch our data. They catch typos in the transcription by
checking identities that the paper's own numbers must satisfy.
"""

import math

import paper_values as pv


def test_table2_sharpe_matches_table1_moments():
    """Sharpe = sqrt(8) x mean / sd, using Table 1 (columns 1, 2 and 4)."""
    spx2 = pv.TABLE_1_POST1994["SPX-2pm"]["pre"]
    spx = pv.TABLE_1_POST1994["SPX"]["pre"]
    s2 = math.sqrt(pv.MEETINGS_PER_YEAR) * spx2["mean"] / spx2["sd"]
    s4 = math.sqrt(pv.MEETINGS_PER_YEAR) * spx["mean"] / spx["sd"]
    assert abs(s2 - pv.TABLE_2["2pm-to-2pm (1)"]["sharpe"]) < 0.01
    assert abs(s4 - pv.TABLE_2["close-to-close"]["sharpe"]) < 0.01


def test_table2_observation_counts_add_up():
    """Obs in the all-days columns = FOMC windows + other days (from Table 1)."""
    t1 = pv.TABLE_1_POST1994
    assert (
        t1["SPX-2pm"]["pre"]["n"] + t1["SPX-2pm"]["other"]["n"]
        == pv.TABLE_2["2pm-to-2pm (2)"]["obs"]
    )
    assert (
        t1["SPX"]["pre"]["n"] + t1["SPX"]["other"]["n"]
        == pv.TABLE_2["close-to-close"]["obs"]
    )


def test_table2_dummy_with_constant_is_the_mean_difference():
    """Column (2) dummy is about the column (1) mean minus the constant."""
    col1 = pv.TABLE_2["2pm-to-2pm (1)"]["coef"]
    col2 = pv.TABLE_2["2pm-to-2pm (2)"]
    assert abs((col1 - col2["const"]) - col2["coef"]) < 0.005


def test_annual_returns_are_eight_times_the_mean():
    for key, mean in [("2pm-to-2pm (2)", 0.488), ("close-to-close", 0.338)]:
        annual = pv.TABLE_2[key]["annual_fomc"]
        assert abs(annual - pv.MEETINGS_PER_YEAR * mean) < 0.05


def test_table1_internal_ordering():
    """Min <= mean <= max and sd > 0 for every row of both panels."""
    for panel in (pv.TABLE_1_POST1994, pv.TABLE_1_POST1980):
        for name, row in panel.items():
            for kind in ("pre", "other"):
                s = row[kind]
                assert s["min"] <= s["mean"] <= s["max"], (name, kind)
                assert s["sd"] > 0 and s["n"] > 0, (name, kind)


def test_rate_rows_have_same_pre_fomc_count_in_post1994():
    """All rate rows other than FF share the 132 scheduled meetings."""
    for name in ("ED4", "TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"):
        assert pv.TABLE_1_POST1994[name]["pre"]["n"] == 132


def test_table6_observation_counts_match_table1():
    """Table 6 post-1994 Obs = pre-FOMC + other-day counts of the same index in Table 1."""
    for name, row in pv.TABLE_6_POST1994.items():
        t1 = pv.TABLE_1_POST1994[name]
        assert row["obs"] == t1["pre"]["n"] + t1["other"]["n"], name
        assert row["n_fomc"] == t1["pre"]["n"], name


def test_table6_sharpe_matches_table1_moments():
    for name, row in pv.TABLE_6_POST1994.items():
        pre = pv.TABLE_1_POST1994[name]["pre"]
        sharpe = math.sqrt(pv.MEETINGS_PER_YEAR) * pre["mean"] / pre["sd"]
        assert abs(sharpe - row["sharpe"]) < 0.02, name


def test_table6_dummy_plus_constant_is_the_table1_pre_fomc_mean():
    for name, row in pv.TABLE_6_POST1994.items():
        pre_mean = pv.TABLE_1_POST1994[name]["pre"]["mean"]
        assert abs(row["coef"] + row["const"] - pre_mean) < 0.03, name


def test_table6_has_one_row_per_index_and_start_date():
    assert set(pv.TABLE_6_POST1994) == set(pv.TABLE_6_POST1980) == set(pv.TABLE_6_POST1980_START)
