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


def test_table7_panels_have_the_same_releases_and_all_is_a_union():
    assert list(pv.TABLE_7_POST1994) == list(pv.TABLE_7_POST1980)
    for panel in (pv.TABLE_7_POST1994, pv.TABLE_7_POST1980):
        single = [row["n_events"] for name, row in panel.items() if name != "ALL"]
        # ALL counts distinct days: more than any one release, fewer than their sum
        assert max(single) < panel["ALL"]["n_events"] < sum(single)
        assert all(row["se"] > 0 for row in panel.values())


def test_table7_long_sample_has_more_events_than_the_short_one():
    for name, row in pv.TABLE_7_POST1980.items():
        assert row["n_events"] > pv.TABLE_7_POST1994[name]["n_events"], name


def test_table8_rate_columns_agree_with_table1():
    """Obs = pre-FOMC + other days, and the dummy is the difference of the Table 1 means."""
    pairs = [(pv.TABLE_8_POST1994, pv.TABLE_1_POST1994), (pv.TABLE_8_POST1980, pv.TABLE_1_POST1980)]
    for table8, table1 in pairs:
        for name in ("ED4", "TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"):
            row, pre, other = table8[name], table1[name]["pre"], table1[name]["other"]
            assert row["obs"] == pre["n"] + other["n"], name
            assert row["n_fomc"] == pre["n"], name
            # each number is printed to three decimals, so allow for the rounding of three
            assert abs(row["coef"] - (pre["mean"] - other["mean"])) < 0.0016, name


def test_table8_ff_column_does_not_agree_with_table1():
    """Why FF is not a replication target: the paper's two tables disagree on it."""
    for table8, table1 in [
        (pv.TABLE_8_POST1994, pv.TABLE_1_POST1994),
        (pv.TABLE_8_POST1980, pv.TABLE_1_POST1980),
    ]:
        row, pre, other = table8["FF"], table1["FF"]["pre"], table1["FF"]["other"]
        assert row["obs"] != pre["n"] + other["n"]
        assert abs(row["coef"] - (pre["mean"] - other["mean"])) > 0.0016


def test_table8_has_a_start_date_for_every_column():
    assert set(pv.TABLE_8_POST1994) == set(pv.TABLE_8_POST1980) == set(pv.TABLE_8_POST1980_START)
