"""Tests for report_numbers: formatting, and that the report only uses keys the code defines."""

import re
from pathlib import Path

import numpy as np
import pandas as pd

import report_numbers as rn
from settings import config

REPORT = Path(config("BASE_DIR")) / "reports" / "report.tex"


def test_numbers_get_a_proper_minus_sign_and_no_negative_zero():
    assert rn.fmt(0.4876) == "0.49"
    assert rn.fmt(-0.081) == "$-$0.08"
    assert rn.fmt(-0.001) == "0.00"
    assert rn.fmt(-0.0209, 3) == "$-$0.021"
    assert rn.fmt_count(4175.0) == "4,175"


def test_latex_file_has_one_sorted_line_per_key():
    latex = rn.format_latex({"b-key": "2", "a-key": "$-$0.10"})
    lines = latex.strip().splitlines()
    assert lines[0].startswith("%")
    assert lines[1:] == ["\\statdef{a-key}{$-$0.10}", "\\statdef{b-key}{2}"]


def test_table_7_numbers_summarize_each_panel():
    table = pd.DataFrame(
        {
            "release": ["NFPAY", "CPI", "ALL"],
            "Pre-news dummy": [-0.08, 0.13, -0.04],
            "s.e.": [0.09, 0.09, 0.04],
            "t-stat": [-0.9, 1.4, -1.0],
            "No. of events": [198.0, 206.0, 1866.0],
            "panel": "post1994",
        }
    )
    numbers = rn.table_7_numbers(table)
    assert numbers["t7-post1994-all-coef"] == "$-$0.04"
    assert numbers["t7-post1994-all-events"] == "1,866"
    assert numbers["t7-post1994-min-coef"] == "$-$0.08" and numbers["t7-post1994-max-coef"] == "0.13"
    assert numbers["t7-post1994-positive"] == "none"
    table.loc[1, "t-stat"] = 2.5
    assert rn.table_7_numbers(table)["t7-post1994-positive"] == "1"


def _write_every_source(data_dir):
    """Small files with the layout each table script saves, so every key can be built."""

    def ones(rows, columns):
        return pd.DataFrame(1.0, index=rows, columns=columns)

    ones(
        ["Obs.", "N. of FOMC", "Sharpe ratio", "coef", "se", "Annual ex-return FOMC",
         "Annual ex-return non-FOMC"],
        ["2pm-to-2pm (1)", "2pm-to-close", "close-to-close"],
    ).to_parquet(data_dir / "table_2.parquet")  # fmt: skip
    ones(
        ["pre-FOMC dummy", "pre-FOMC dummy s.e."],
        ["1960-2011", "1960-1979", "1980-1993", "1980-2011"],
    ).to_parquet(data_dir / "table_4.parquet")
    ones(
        ["t+1", "Sum before", "Sum before p-value", "Sum after", "Sum after p-value"],
        ["Post-1994 coef.", "Post-1980 coef."],
    ).to_parquet(data_dir / "table_5.parquet")
    ones(["pre-FOMC dummy", "pre-FOMC dummy s.e."], [*rn.EUROPE, "TSX", "NKY"]).to_parquet(
        data_dir / "table_6_post1994.parquet"
    )
    panels = ["Five years rolling", "Ten years exponential"]
    rows = pd.MultiIndex.from_product([panels, ["pre-FOMC dummy", "t-stat"]])
    ones(rows, ["1990", "1995", "2000", "2005", "2010"]).to_parquet(data_dir / "table_12.parquet")
    pd.DataFrame({"fomc_mean": np.zeros(3 * 391), "other_mean": np.zeros(3 * 391)}).to_parquet(
        data_dir / "figure_1.parquet"
    )
    pd.DataFrame(
        {"date": pd.to_datetime(["2003-09-10"]), "source": "spy", "rx_2pm2pm": 0.1}
    ).to_parquet(data_dir / "intraday_window_returns.parquet")
    pd.DataFrame({"date": pd.to_datetime(["1982-02-12"]), "event": "PPI"}).to_parquet(
        data_dir / "macro_release_dates.parquet"
    )
    pd.DataFrame({"meeting_date": ["1995-02-01", "2015-03-18"]}).to_csv(
        data_dir / rn.CALENDAR_FILE, index=False
    )
    seven = pd.DataFrame(
        {"release": ["NFPAY", "ALL"], "Pre-news dummy": 0.0, "s.e.": 0.1, "t-stat": 0.0,
         "No. of events": 100.0}
    )  # fmt: skip
    pd.concat([seven.assign(panel=p) for p in ("post1994", "post1980")]).to_parquet(
        data_dir / "table_7.parquet"
    )
    eight = pd.DataFrame(
        {"instrument": ["ED4", *rn.TREASURIES], "pre-FOMC dummy": 0.0,
         "pre-FOMC dummy s.e.": 0.005, "t-stat": 0.0}
    )  # fmt: skip
    pd.concat(
        [
            eight.assign(panel=p, timing=t)
            for p in ("post1994", "post1980")
            for t in ("before_announcement", "announcement_day")
        ]
    ).to_parquet(data_dir / "table_8.parquet")


def _write_every_update_source(data_dir):
    """Small files with the layout each update script saves."""

    def ones(rows, columns):
        return pd.DataFrame(1.0, index=rows, columns=columns)

    ones(
        ["pre-FOMC dummy", "pre-FOMC dummy s.e.", "Const.", "Annual ex-return FOMC",
         "Annual ex-return non-FOMC", "N. of FOMC"],
        ["2003-2011", "2011-2026"],
    ).to_parquet(data_dir / "table_4_update.parquet")  # fmt: skip
    ones(["coef", "se", "Sharpe ratio"], ["2pm-to-2pm (1)", "2pm-to-close"]).to_parquet(
        data_dir / "table_2_update.parquet"
    )
    ones(
        ["Sum before", "Sum before p-value", "Sum after", "Sum after p-value"],
        ["2011-2026 coef.", "2011-2026 s.e."],
    ).to_parquet(data_dir / "table_5_update.parquet")
    ones(["pre-FOMC dummy", "pre-FOMC dummy s.e."], [*rn.EUROPE, "TSX", "NKY"]).to_parquet(
        data_dir / "table_6_update.parquet"
    )
    ones([0], ["trimmed mean", "share positive", "blocks", "blocks with positive mean"]).to_parquet(
        data_dir / "table_6_update_nikkei.parquet"
    )
    ones(["Pre-news dummy", "s.e.", "t-stat"], ["NFPAY", "CPI", "ALL"]).to_parquet(
        data_dir / "table_7_update.parquet"
    )
    for name in ("table_8_update", "table_8_update_announcement_day"):
        ones(["pre-FOMC dummy", "t-stat"], ["ED4", *rn.TREASURIES]).to_parquet(
            data_dir / f"{name}.parquet"
        )
    rows = pd.MultiIndex.from_product([["Five years rolling"], ["pre-FOMC dummy", "t-stat"]])
    ones(rows, ["2010", "2015", "2020", "2025"]).to_parquet(data_dir / "table_12_update.parquet")
    pd.DataFrame({"fomc_mean": np.zeros(3 * 391), "other_mean": np.zeros(3 * 391)}).to_parquet(
        data_dir / "figure_1_update.parquet"
    )
    pd.DataFrame({"date": pd.to_datetime(["2011-04-27", "2026-10-28"]), "rx": 0.1}).to_parquet(
        data_dir / "update_meetings.parquet"
    )
    roll = ones([0], ["roll days", "mean absolute gap on roll days", "mean gap on roll days",
                      "min gap on roll days", "max gap on roll days",
                      "roll days with a negative gap", "mean absolute gap on other days",
                      "meetings on roll days"])  # fmt: skip
    roll.assign(**{"first day": pd.Timestamp("2010-06-08")}).to_parquet(
        data_dir / "intraday_roll_check.parquet"
    )


EXT_MAIN_ROWS = ["20-day vol", "20-day vol s.e.", "Gradient", "Gradient s.e.", "Certainty", "Certainty s.e.",
             "VIX", "Post-2015", "Post-2015 s.e.", "Holm p: 20-day vol", "Holm p: Gradient",
             "Holm p: Certainty"]  # fmt: skip
EXT_SUMMARY_ROWS = ["meetings", "meetings_early", "meetings_late", "calib_predicted_miss_bp_slope",
                "calib_predicted_miss_bp_se", "calib_rv20_slope", "calib_rv20_se", "vix_main_low",
                "vix_main_high"] + [
    f"ci_{v}_{end}" for v in ["rv20", "gradient", "certainty"] for end in ["lo", "hi"]] + [
    f"mean_{v}_{p}" for v in ["rv20", "gradient", "certainty", "vix"] for p in ["early", "late"]]  # fmt: skip
EXT_NOVIX_ROWS = ["20-day vol", "20-day vol s.e.", "Certainty", "Certainty s.e.", "VIX", "VIX s.e."]
EXT_NOVIX_COLUMNS = ["(3) alone", "(5) alone", "VIX alone", "(3) no VIX", "(5) no VIX"]


def made_up_main_table():
    """A made-up main table with the rows extension_numbers reads, in columns (0)-(6)."""
    table = pd.DataFrame(0.5, index=EXT_MAIN_ROWS, columns=[f"({i})" for i in range(7)])
    table.loc["20-day vol", "(3)"] = -0.084
    return table


def made_up_influence():
    """A made-up influence check: one meeting and its statistics."""
    return pd.DataFrame([{"meeting": pd.Timestamp("2008-03-18"), "cooks_distance": 1.708, "corr_all": 0.292,
                          "corr_without": 0.133, "t_ols": 3.124, "t_hc1": 1.545, "t_hc3": 1.225}])  # fmt: skip


def _write_extension_sources(data_dir):
    """Writes made-up versions of the five extension files that report_numbers reads."""
    meetings = pd.DataFrame({"zlb": [True, False, False, False], "dropped": [False, True, False, False],
                             "es_roll": [False, False, True, False], "r_spy": [None, None, None, 0.1]})  # fmt: skip
    meetings.to_parquet(data_dir / "policy_uncertainty_meetings.parquet")
    made_up_main_table().to_parquet(data_dir / "table_policy_uncertainty.parquet")
    pd.DataFrame({"value": 1.0}, index=EXT_SUMMARY_ROWS).to_parquet(data_dir / "table_policy_uncertainty_summary.parquet")
    pd.DataFrame(0.1, index=EXT_NOVIX_ROWS, columns=EXT_NOVIX_COLUMNS).to_parquet(data_dir / "table_policy_uncertainty_novix.parquet")
    made_up_influence().to_parquet(data_dir / "table_policy_uncertainty_influence.parquet")


def test_extension_numbers_read_the_claim_columns():
    """Checks that the claims come from columns (3) and (5), with a proper minus sign."""
    numbers = rn.extension_numbers(made_up_main_table())
    assert numbers["ext-rv20-coef"] == "$-$0.084"
    assert numbers["ext-certainty-coef"] == "0.500"


def test_vix_range_comes_from_the_summary():
    """Checks that the VIX range keys are the summary's main-table minimum and maximum."""
    summary = pd.DataFrame({"value": 1.0}, index=EXT_SUMMARY_ROWS)
    summary.loc[["vix_main_low", "vix_main_high"], "value"] = [0.2249, 0.2571]
    numbers = rn.extension_summary_numbers(summary)
    assert (numbers["ext-vix-low"], numbers["ext-vix-high"]) == ("0.22", "0.26")


def test_roll_meetings_count_only_those_that_left_the_sample():
    """Checks that a roll window counts only when there is no SPY return and the meeting isn't ZLB or dropped."""
    meetings = pd.DataFrame({"zlb": [True, False, False], "dropped": [False, False, False],
                             "es_roll": [True, True, True], "r_spy": [None, 0.2, None]})  # fmt: skip
    assert rn.extension_meeting_numbers(meetings)["ext-roll-meetings"] == "1"


def test_influence_numbers_name_the_meeting_in_words():
    """Checks that the influential meeting is written as a date in words and its statistics are rounded to two decimals."""
    numbers = rn.extension_influence_numbers(made_up_influence())
    assert numbers["ext-influential-meeting"] == "March 18, 2008"
    assert (numbers["ext-influential-cooks"], numbers["ext-rv20-t-hc3"]) == ("1.71", "1.23")


def test_update_gap_uses_both_standard_errors():
    table = pd.DataFrame(
        {"2003-2011": [0.5, 0.3, 0.0, 4.0, -1.0, 61.0], "2011-2026": [0.1, 0.4, 0.04, 1.0, 10.0, 124.0]},
        index=["pre-FOMC dummy", "pre-FOMC dummy s.e.", "Const.", "Annual ex-return FOMC",
               "Annual ex-return non-FOMC", "N. of FOMC"],
    )  # fmt: skip
    numbers = rn.update_table_4_numbers(table)
    assert numbers["u-gap"] == "0.40" and numbers["u-gap-se"] == "0.50"  # sqrt(0.09 + 0.16)
    assert numbers["u-gap-t"] == "0.8" and numbers["u-drop-percent"] == "80"
    assert numbers["u-after-meetings"] == "124"


def test_missing_tables_are_skipped_not_an_error(tmp_path):
    numbers = rn.collect_numbers(tmp_path)
    assert "paper-t2-2pm-coef" in numbers
    assert not any(key.startswith("t7-") for key in numbers)


def test_every_key_used_in_the_report_is_defined_by_the_code(tmp_path):
    """A key the code never defines would print as ?? in the report."""
    _write_every_source(tmp_path)
    _write_every_update_source(tmp_path)
    _write_extension_sources(tmp_path)
    defined = set(rn.collect_numbers(tmp_path))
    used = set(re.findall(r"\\stat\{([^}]+)\}", REPORT.read_text()))
    assert used, "the report quotes no generated numbers"
    assert used <= defined, sorted(used - defined)


def test_report_has_no_code_and_every_exhibit_has_a_caption():
    text = REPORT.read_text()
    assert "\\begin{verbatim}" not in text and "\\begin{lstlisting}" not in text
    floats = len(re.findall(r"\\begin\{(?:table|figure)\}", text))
    assert floats == len(re.findall(r"\\caption\{", text)) > 0


def test_every_exhibit_is_mentioned_in_the_text():
    """A table or figure that the text never refers to leaves the reader to guess why it is there."""
    text = REPORT.read_text()
    labels = set(re.findall(r"\\label\{((?:tab|fig):[^}]+)\}", text))
    referenced = set(re.findall(r"\\ref\{([^}]+)\}", text))
    assert labels, "the report has no labelled exhibits"
    assert labels <= referenced, sorted(labels - referenced)
