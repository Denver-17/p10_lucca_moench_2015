"""Write every number quoted in the text of the report to one LaTeX file.

The report (reports/report.tex) never types a result by hand. It writes
\\stat{key}, and this script defines each key from the tables the pipeline has
already saved. If a table has not been built yet, its keys are simply not defined
and the report prints ?? in their place, so a missing input is visible.

Sources of the keys:
  - paper-*      numbers printed in Lucca and Moench (2015), from paper_values.py
  - meetings-*   counts of scheduled meetings in the FOMC calendar
  - intraday-*   first day of the intraday SPY returns
  - ppi-*        first year of the PPI release dates
  - f1-*, t2-*, t4-*, t5-*, t6-*, t7-*, t8-*, t12-*   our estimates, from the saved
    figure_1.parquet and table_N.parquet files
  - u-*, uf1-*, u2-*, u5-*, u6-*, u7-*, u8-*, u12-*   the update, from the saved
    *_update.parquet files

Output: OUTPUT_DIR/report_numbers.tex, one line per key: \\statdef{key}{value}.
"""

from pathlib import Path

import pandas as pd

import paper_values as pv
from settings import config

DATA_DIR = Path(config("DATA_DIR"))
OUTPUT_DIR = Path(config("OUTPUT_DIR"))

EUROPE = ["DAX", "FTSE100", "CAC40", "IBEX", "SMI"]
TREASURIES = ["TSY-3M", "TSY-2Y", "TSY-5Y", "TSY-10Y"]


def fmt(value, decimals=2):
    """Format a number for running text, with a proper minus sign and no negative zero."""
    text = f"{abs(float(value)):.{decimals}f}"
    negative = float(value) < 0 and float(text) != 0
    return f"$-${text}" if negative else text


def fmt_count(value):
    """Format a count with a thousands separator."""
    return f"{round(float(value)):,}"


def paper_numbers():
    """Numbers quoted from the paper itself."""
    t2, t1 = pv.TABLE_2, pv.TABLE_1_POST1980
    return {
        "paper-t2-2pm-coef": fmt(t2["2pm-to-2pm (1)"]["coef"]),
        "paper-t2-2pm-meetings": fmt_count(t2["2pm-to-2pm (1)"]["n_fomc"]),
        "paper-t2-close-coef": fmt(t2["close-to-close"]["coef"]),
        "paper-t2-annual-fomc": fmt(t2["2pm-to-2pm (2)"]["annual_fomc"]),
        "paper-t2-annual-other": fmt(t2["2pm-to-2pm (2)"]["annual_non_fomc"]),
        "paper-post1980-pre-mean": fmt(t1["SPX-pre"]["pre"]["mean"]),
        "paper-t7-post1994-all-coef": fmt(pv.TABLE_7_POST1994["ALL"]["coef"]),
        "paper-t7-post1980-all-coef": fmt(pv.TABLE_7_POST1980["ALL"]["coef"]),
        "paper-t7-min-events": fmt_count(
            min(row["n_events"] for row in pv.TABLE_7_POST1994.values())
        ),
        "paper-t8-post1994-3m-coef": fmt(pv.TABLE_8_POST1994["TSY-3M"]["coef"], 3),
        "paper-t8-post1994-ed4-coef": fmt(pv.TABLE_8_POST1994["ED4"]["coef"], 3),
        "paper-t9-vix": fmt(pv.TABLE_9_VIX),
        "tol-t7-floor": fmt(pv.TOLERANCES["table7_coef_floor"]),
        "tol-t8-coef": fmt(pv.TOLERANCES["table8_coef"]),
        "tol-t2-coef": fmt(pv.TOLERANCES["table2_coef"]),
        "tol-meetings": fmt_count(pv.TOLERANCES["table2_obs"]),
        "paper-t1-2pm-max": fmt(pv.TABLE_1_POST1994["SPX-2pm"]["pre"]["max"], 1),
        "tol-t4-coef": fmt(pv.TOLERANCES["table4_coef"]),
        "tol-t4-obs": fmt_count(pv.TOLERANCES["table4_obs"]),
    }


def calendar_numbers(calendar):
    """Counts of scheduled meetings. calendar: DataFrame with a meeting_date column."""
    dates = calendar["meeting_date"]
    samples = {
        "post1994": ("1994-09-01", "2011-03-31"),
        "post1980": ("1980-01-01", "2011-03-31"),
        "post1960": ("1960-01-01", "2011-03-31"),
        "after-paper": ("2011-04-01", str(pd.Timestamp(config("END_DATE")).date())),
    }
    out = {f"meetings-{name}": fmt_count(dates.between(*span).sum()) for name, span in samples.items()}
    out["update-end"] = pd.Timestamp(config("END_DATE")).strftime("%B %Y")
    return out


def release_numbers(releases):
    """First year with a PPI release date. releases: DataFrame with columns date and event."""
    return {"ppi-first-year": str(releases.loc[releases["event"] == "PPI", "date"].min().year)}


def intraday_numbers(windows):
    """First day with an intraday SPY return."""
    spy = windows.loc[windows["source"] == "spy"].dropna(subset=["rx_2pm2pm"])
    return {"intraday-first-month": spy["date"].min().strftime("%B %Y")}


def table_2_numbers(table):
    """table: one column per return window, as saved by table_2_main_regression.py."""
    pre, close, after = table["2pm-to-2pm (1)"], table["close-to-close"], table["2pm-to-close"]
    return {
        "t2-2pm-coef": fmt(pre["coef"]),
        "t2-2pm-se": fmt(pre["se"]),
        "t2-2pm-meetings": fmt_count(pre["N. of FOMC"]),
        "t2-2pm-sharpe": fmt(pre["Sharpe ratio"]),
        "t2-close-coef": fmt(close["coef"]),
        "t2-close-se": fmt(close["se"]),
        "t2-close-meetings": fmt_count(close["N. of FOMC"]),
        "t2-close-annual-fomc": fmt(close["Annual ex-return FOMC"]),
        "t2-close-annual-other": fmt(close["Annual ex-return non-FOMC"]),
        "t2-after-coef": fmt(after["coef"]),
        "t2-after-se": fmt(after["se"]),
    }


def table_4_numbers(table):
    """table: one column per sample, as saved by table_4_alternative_samples.py."""
    out = {}
    for sample in table.columns:
        out[f"t4-{sample}-coef"] = fmt(table.loc["pre-FOMC dummy", sample])
        out[f"t4-{sample}-se"] = fmt(table.loc["pre-FOMC dummy s.e.", sample])
    return out


def table_5_numbers(table):
    """table: rows t+6 ... t-4 and the sums, as saved by table_5_event_window.py."""
    out = {}
    for sample in ("Post-1994", "Post-1980"):
        column, key = f"{sample} coef.", sample.lower().replace("-", "")
        out[f"t5-{key}-pre-coef"] = fmt(table.loc["t+1", column])
        out[f"t5-{key}-sum-before"] = fmt(table.loc["Sum before", column])
        out[f"t5-{key}-sum-before-p"] = fmt(table.loc["Sum before p-value", column])
        out[f"t5-{key}-sum-after"] = fmt(table.loc["Sum after", column])
        out[f"t5-{key}-sum-after-p"] = fmt(table.loc["Sum after p-value", column])
    return out


def table_6_numbers(table):
    """table: the post-1994 panel, one column per index."""
    coefs = table.loc["pre-FOMC dummy"]
    return {
        "t6-europe-min": fmt(coefs[EUROPE].min()),
        "t6-europe-max": fmt(coefs[EUROPE].max()),
        "t6-tsx-coef": fmt(coefs["TSX"]),
        "t6-nikkei-coef": fmt(coefs["NKY"]),
        "t6-nikkei-se": fmt(table.loc["pre-FOMC dummy s.e.", "NKY"]),
    }


def table_7_numbers(table):
    """table: one row per release and panel, as saved by table_7_other_news.py."""
    out = {}
    for panel, rows in table.groupby("panel"):
        rows = rows.set_index("release")
        single = rows.drop(index="ALL")
        positive = int((rows["t-stat"] > 1.96).sum())
        out[f"t7-{panel}-all-coef"] = fmt(rows.loc["ALL", "Pre-news dummy"])
        out[f"t7-{panel}-all-se"] = fmt(rows.loc["ALL", "s.e."])
        out[f"t7-{panel}-all-events"] = fmt_count(rows.loc["ALL", "No. of events"])
        out[f"t7-{panel}-min-coef"] = fmt(single["Pre-news dummy"].min())
        out[f"t7-{panel}-max-coef"] = fmt(single["Pre-news dummy"].max())
        out[f"t7-{panel}-max-t"] = fmt(rows["t-stat"].max())
        out[f"t7-{panel}-positive"] = "none" if positive == 0 else str(positive)
        out[f"t7-{panel}-releases"] = fmt_count(len(single))
        out[f"t7-{panel}-columns"] = fmt_count(len(rows))
    return out


def table_8_numbers(table):
    """table: one row per instrument, panel and timing, as saved by table_8_fixed_income.py."""
    out = {}
    for (timing, panel), rows in table.groupby(["timing", "panel"]):
        rows = rows.set_index("instrument")
        key = f"t8-{timing.replace('_', '-')}-{panel}"
        yields = rows.loc[rows.index.intersection(TREASURIES)]
        out[f"{key}-min-coef"] = fmt(yields["pre-FOMC dummy"].min(), 3)
        out[f"{key}-max-coef"] = fmt(yields["pre-FOMC dummy"].max(), 3)
        out[f"{key}-max-abs-t"] = fmt(yields["t-stat"].abs().max())
        out[f"{key}-3m-coef"] = fmt(rows.loc["TSY-3M", "pre-FOMC dummy"], 3)
        out[f"{key}-3m-t"] = fmt(rows.loc["TSY-3M", "t-stat"])
        if "ED4" in rows.index:
            out[f"{key}-ed4-coef"] = fmt(rows.loc["ED4", "pre-FOMC dummy"], 3)
            out[f"{key}-ed4-se"] = fmt(rows.loc["ED4", "pre-FOMC dummy s.e."], 3)
    return out


def table_12_numbers(table):
    """table: rows (panel, statistic), one column per end year."""
    out = {}
    for panel, key in [("Five years rolling", "roll5"), ("Ten years exponential", "exp10")]:
        for year in ("1990", "2000", "2010"):
            out[f"t12-{key}-{year}-coef"] = fmt(table.loc[(panel, "pre-FOMC dummy"), year])
            out[f"t12-{key}-{year}-t"] = fmt(table.loc[(panel, "t-stat"), year], 1)
    return out


def figure_1_numbers(paths):
    """paths: mean cumulative return per minute of the three-day window (figure_1.parquet)."""
    two_pm = 391 + 269  # the 13:59 bar of the second day, as in figure_1_cumulative_returns.py
    return {
        "f1-fomc-at-2pm": fmt(paths["fomc_mean"].iloc[two_pm]),
        "f1-other-at-2pm": fmt(paths["other_mean"].iloc[two_pm]),
        "f1-fomc-at-end": fmt(paths["fomc_mean"].iloc[-1]),
    }


def update_table_4_numbers(table):
    """table: table_4_update. Column 0 is the paper's sample with intraday data, column 1
    the years after the paper's sample; both use 2pm-to-2pm returns."""
    paper, after = table.iloc[:, 0], table.iloc[:, 1]
    gap = paper["pre-FOMC dummy"] - after["pre-FOMC dummy"]
    # The two samples do not overlap, so the variances of the two estimates add.
    gap_se = (paper["pre-FOMC dummy s.e."] ** 2 + after["pre-FOMC dummy s.e."] ** 2) ** 0.5
    out = {
        "u-gap": fmt(gap),
        "u-gap-se": fmt(gap_se),
        "u-gap-t": fmt(gap / gap_se, 1),
        "u-drop-percent": fmt(100 * gap / paper["pre-FOMC dummy"], 0),
        "u-after-const": fmt(after["Const."]),
        "u-after-t": fmt(after["pre-FOMC dummy"] / after["pre-FOMC dummy s.e."], 1),
    }
    for name, column in [("paper", paper), ("after", after)]:
        out[f"u-{name}-coef"] = fmt(column["pre-FOMC dummy"])
        out[f"u-{name}-se"] = fmt(column["pre-FOMC dummy s.e."])
        out[f"u-{name}-meetings"] = fmt_count(column["N. of FOMC"])
        out[f"u-{name}-annual-fomc"] = fmt(column["Annual ex-return FOMC"], 1)
        out[f"u-{name}-annual-other"] = fmt(column["Annual ex-return non-FOMC"], 1)
    return out


def update_table_2_numbers(table):
    """table: table_2_update, one column per return window."""
    pre, after = table["2pm-to-2pm (1)"], table["2pm-to-close"]
    return {
        "u2-pre-mean": fmt(pre["coef"]),
        "u2-pre-mean-se": fmt(pre["se"]),
        "u2-pre-mean-t": fmt(pre["coef"] / pre["se"], 1),
        "u2-sharpe": fmt(pre["Sharpe ratio"]),
        "u2-after-coef": fmt(after["coef"]),
        "u2-after-se": fmt(after["se"]),
    }


def update_table_5_numbers(table):
    """table: table_5_update. The first two columns are the years after the paper's sample."""
    column = table.iloc[:, 0]
    return {
        "u5-sum-before": fmt(column["Sum before"]),
        "u5-sum-before-p": fmt(column["Sum before p-value"]),
        "u5-sum-after": fmt(column["Sum after"]),
        "u5-sum-after-p": fmt(column["Sum after p-value"]),
    }


def update_table_6_numbers(table):
    """table: table_6_update, one column per index."""
    coefs, errors = table.loc["pre-FOMC dummy"], table.loc["pre-FOMC dummy s.e."]
    return {
        "u6-europe-min": fmt(coefs[EUROPE].min()),
        "u6-europe-max": fmt(coefs[EUROPE].max()),
        "u6-europe-significant": str(int(((coefs / errors)[EUROPE] > 1.96).sum())),
        "u6-nikkei-coef": fmt(coefs["NKY"]),
        "u6-nikkei-se": fmt(errors["NKY"]),
    }


def update_nikkei_numbers(checks):
    """checks: the one row saved by update_tables_1_2_6.nikkei_checks."""
    row = checks.iloc[0]
    return {
        "u6-nikkei-trimmed": fmt(row["trimmed mean"]),
        "u6-nikkei-share-positive": fmt(100 * row["share positive"], 0),
        "u6-nikkei-blocks": fmt_count(row["blocks"]),
        "u6-nikkei-blocks-positive": fmt_count(row["blocks with positive mean"]),
    }


def update_table_7_numbers(table):
    """table: table_7_update, one column per release and ALL."""
    single = table.drop(columns="ALL")
    largest = single.loc["Pre-news dummy"].idxmax()
    return {
        "u7-all-coef": fmt(table.loc["Pre-news dummy", "ALL"]),
        "u7-all-se": fmt(table.loc["s.e.", "ALL"]),
        "u7-min-coef": fmt(single.loc["Pre-news dummy"].min()),
        "u7-max-coef": fmt(single.loc["Pre-news dummy"].max()),
        "u7-max-release": str(largest),
        "u7-max-t": fmt(single.loc["t-stat", largest], 1),
        "u7-significant": str(int((single.loc["t-stat"] > 1.96).sum())),
        "u7-releases": str(single.shape[1]),
    }


def update_table_8_numbers(table):
    """table: table_8_update, one column per instrument (dummy on the day before)."""
    coefs = table.loc["pre-FOMC dummy"]
    return {
        "u8-max-abs-bp": fmt(100 * coefs.abs().max(), 1),
        "u8-3m-coef": fmt(coefs["TSY-3M"], 3),
        "u8-3m-t": fmt(table.loc["t-stat", "TSY-3M"], 1),
    }


def update_table_8_day_numbers(table):
    """table: table_8_update_announcement_day (dummy on the announcement day)."""
    yields = table.loc["pre-FOMC dummy", TREASURIES]
    return {
        "u8-day-min-bp": fmt(100 * yields.min(), 1),
        "u8-day-max-bp": fmt(100 * yields.max(), 1),
    }


def update_table_12_numbers(table):
    """table: table_12_update, rows (panel, statistic), one column per end year."""
    out = {}
    for year in table.columns:
        out[f"u12-roll5-{year}-coef"] = fmt(table.loc[("Five years rolling", "pre-FOMC dummy"), year])
        out[f"u12-roll5-{year}-t"] = fmt(table.loc[("Five years rolling", "t-stat"), year], 1)
    return out


def update_figure_1_numbers(paths):
    """paths: figure_1_update.parquet. The window ends at 1:45pm on the second day."""
    window_end = 2 * 391 - 121 - 16  # the 13:44 bar, as in update_equity_exhibits.py
    return {
        "uf1-fomc-at-window-end": fmt(paths["fomc_mean"].iloc[window_end]),
        "uf1-other-at-window-end": fmt(paths["other_mean"].iloc[window_end]),
        "uf1-fomc-at-end": fmt(paths["fomc_mean"].iloc[-1]),
        "uf1-other-at-end": fmt(paths["other_mean"].iloc[-1]),
    }


def roll_check_numbers(check):
    """check: the one row saved by calc_intraday_window_returns.roll_check."""
    row = check.iloc[0]
    return {
        "roll-days": fmt_count(row["roll days"]),
        "roll-gap": fmt(row["mean absolute gap on roll days"]),
        "roll-gap-signed": fmt(row["mean gap on roll days"]),
        "roll-gap-min": fmt(row["min gap on roll days"]),
        "roll-gap-max": fmt(row["max gap on roll days"]),
        "roll-negative": fmt_count(row["roll days with a negative gap"]),
        "roll-gap-other": fmt(row["mean absolute gap on other days"]),
        "roll-meetings": fmt_count(row["meetings on roll days"]),
        "roll-first-year": str(pd.Timestamp(row["first day"]).year),
    }


def update_meeting_numbers(meetings):
    """meetings: update_meetings.parquet, one row per scheduled meeting of the update."""
    return {
        "u-first-meeting": meetings["date"].min().strftime("%B %Y"),
        "u-last-meeting": meetings["date"].max().strftime("%B %Y"),
    }


def extension_meeting_numbers(meetings):
    """meetings: policy_uncertainty_meetings, one row per scheduled meeting, as saved by calc_policy_uncertainty.py."""
    # Roll meetings that left the sample: an E-mini window across a contract switch, with no
    # SPY return to fall back on (2025-26), outside the ZLB and the dropped meetings.
    roll_out = meetings["es_roll"] & meetings["r_spy"].isna() & ~meetings["zlb"] & ~meetings["dropped"]
    return {
        "ext-meetings-all": fmt_count(len(meetings)),
        "ext-zlb-meetings": fmt_count(meetings["zlb"].sum()),
        "ext-dropped-meetings": fmt_count(meetings["dropped"].sum()),
        "ext-roll-meetings": fmt_count(roll_out.sum()),
    }


def extension_numbers(table):
    """table: table_policy_uncertainty, one column per regression, as saved by table_policy_uncertainty.py."""
    zero, three, five = table["(0)"], table["(3)"], table["(5)"]
    return {
        "ext-rv20-coef": fmt(three["20-day vol"], 3),
        "ext-rv20-se": fmt(three["20-day vol s.e."], 3),
        "ext-gradient-coef": fmt(three["Gradient"], 3),
        "ext-gradient-se": fmt(three["Gradient s.e."], 3),
        "ext-certainty-coef": fmt(five["Certainty"], 3),
        "ext-certainty-se": fmt(five["Certainty s.e."], 3),
        "ext-holm-rv20": fmt(three["Holm p: 20-day vol"]),
        "ext-holm-gradient": fmt(three["Holm p: Gradient"]),
        "ext-holm-certainty": fmt(five["Holm p: Certainty"]),
        "ext-post-coef": fmt(zero["Post-2015"], 3),
        "ext-post-se": fmt(zero["Post-2015 s.e."], 3),
    }


def extension_summary_numbers(summary):
    """summary: table_policy_uncertainty_summary, one value per row, as saved by table_policy_uncertainty.py."""
    value = summary["value"]
    out = {
        "ext-meetings": fmt_count(value["meetings"]),
        "ext-meetings-early": fmt_count(value["meetings_early"]),
        "ext-meetings-late": fmt_count(value["meetings_late"]),
        "ext-calib-miss-slope": fmt(value["calib_predicted_miss_bp_slope"]),
        "ext-calib-miss-se": fmt(value["calib_predicted_miss_bp_se"]),
        "ext-calib-rv20-slope": fmt(value["calib_rv20_slope"]),
        "ext-calib-rv20-se": fmt(value["calib_rv20_se"]),
        # The VIX coefficient's range across the report's main table.
        "ext-vix-low": fmt(value["vix_main_low"]),
        "ext-vix-high": fmt(value["vix_main_high"]),
    }
    for var in ["rv20", "gradient", "certainty"]:
        out[f"ext-{var}-ci-lo"] = fmt(value[f"ci_{var}_lo"], 3)
        out[f"ext-{var}-ci-hi"] = fmt(value[f"ci_{var}_hi"], 3)
    # Decimals as the briefing quotes them: vol and gradient in bp to 2, certainty to 3, VIX to 1.
    for var, decimals in [("rv20", 2), ("gradient", 2), ("certainty", 3), ("vix", 1)]:
        out[f"ext-{var}-early"] = fmt(value[f"mean_{var}_early"], decimals)
        out[f"ext-{var}-late"] = fmt(value[f"mean_{var}_late"], decimals)
    return out


def extension_novix_numbers(novix):
    """novix: table_policy_uncertainty_novix, the exploratory no-VIX columns, as saved by table_policy_uncertainty.py."""
    return {
        "ext-alone-rv20-coef": fmt(novix.loc["20-day vol", "(3) alone"], 3),
        "ext-alone-rv20-se": fmt(novix.loc["20-day vol s.e.", "(3) alone"], 3),
        "ext-alone-certainty-coef": fmt(novix.loc["Certainty", "(5) alone"], 3),
        "ext-alone-certainty-se": fmt(novix.loc["Certainty s.e.", "(5) alone"], 3),
        "ext-alone-vix-coef": fmt(novix.loc["VIX", "VIX alone"], 3),
        "ext-alone-vix-se": fmt(novix.loc["VIX s.e.", "VIX alone"], 3),
        "ext-novix-rv20-coef": fmt(novix.loc["20-day vol", "(3) no VIX"], 3),
        "ext-novix-rv20-se": fmt(novix.loc["20-day vol s.e.", "(3) no VIX"], 3),
        "ext-novix-certainty-coef": fmt(novix.loc["Certainty", "(5) no VIX"], 3),
        "ext-novix-certainty-se": fmt(novix.loc["Certainty s.e.", "(5) no VIX"], 3),
    }


def extension_influence_numbers(influence):
    """influence: table_policy_uncertainty_influence, one row for the most influential meeting, as saved by table_policy_uncertainty.py."""
    row = influence.iloc[0]
    meeting = pd.Timestamp(row["meeting"])
    return {
        "ext-influential-meeting": f"{meeting:%B} {meeting.day}, {meeting.year}",
        "ext-influential-cooks": fmt(row["cooks_distance"]),
        "ext-corr-rv20": fmt(row["corr_all"]),
        "ext-corr-rv20-without": fmt(row["corr_without"]),
        "ext-rv20-t-ols": fmt(row["t_ols"]),
        "ext-rv20-t-hc1": fmt(row["t_hc1"]),
        "ext-rv20-t-hc3": fmt(row["t_hc3"]),
    }



# File in DATA_DIR -> function that turns it into keys. Missing files are skipped.
SOURCES = {
    "macro_release_dates.parquet": release_numbers,
    "intraday_window_returns.parquet": intraday_numbers,
    "figure_1.parquet": figure_1_numbers,
    "table_2.parquet": table_2_numbers,
    "table_4.parquet": table_4_numbers,
    "table_5.parquet": table_5_numbers,
    "table_6_post1994.parquet": table_6_numbers,
    "table_7.parquet": table_7_numbers,
    "table_8.parquet": table_8_numbers,
    "table_12.parquet": table_12_numbers,
    "intraday_roll_check.parquet": roll_check_numbers,
    "update_meetings.parquet": update_meeting_numbers,
    "figure_1_update.parquet": update_figure_1_numbers,
    "table_2_update.parquet": update_table_2_numbers,
    "table_4_update.parquet": update_table_4_numbers,
    "table_5_update.parquet": update_table_5_numbers,
    "table_6_update.parquet": update_table_6_numbers,
    "table_6_update_nikkei.parquet": update_nikkei_numbers,
    "table_7_update.parquet": update_table_7_numbers,
    "table_8_update.parquet": update_table_8_numbers,
    "table_8_update_announcement_day.parquet": update_table_8_day_numbers,
    "table_12_update.parquet": update_table_12_numbers,
    "policy_uncertainty_meetings.parquet": extension_meeting_numbers,
    "table_policy_uncertainty.parquet": extension_numbers,
    "table_policy_uncertainty_summary.parquet": extension_summary_numbers,
    "table_policy_uncertainty_novix.parquet": extension_novix_numbers,
    "table_policy_uncertainty_influence.parquet": extension_influence_numbers,
}
CALENDAR_FILE = "fomc_scheduled_meetings.csv"


def collect_numbers(data_dir=DATA_DIR):
    """Every key that can be computed from the files present in data_dir."""
    data_dir = Path(data_dir)
    numbers = paper_numbers()
    if (data_dir / CALENDAR_FILE).exists():
        calendar = pd.read_csv(data_dir / CALENDAR_FILE, parse_dates=["meeting_date"])
        numbers.update(calendar_numbers(calendar))
    for file, build in SOURCES.items():
        if (data_dir / file).exists():
            numbers.update(build(pd.read_parquet(data_dir / file)))
        else:
            print(f"{file} not found: its numbers are left undefined")
    return numbers


def format_latex(numbers):
    """One \\statdef line per key, sorted so the file is the same on every run."""
    lines = ["% Generated by src/report_numbers.py. Do not edit by hand."]
    lines += [f"\\statdef{{{key}}}{{{value}}}" for key, value in sorted(numbers.items())]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    numbers = collect_numbers()
    (OUTPUT_DIR / "report_numbers.tex").write_text(format_latex(numbers))
    print(f"Wrote {len(numbers)} numbers to {OUTPUT_DIR / 'report_numbers.tex'}")
