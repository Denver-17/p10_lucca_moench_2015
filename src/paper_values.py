"""
Numbers transcribed from Lucca and Moench (2015), "The Pre-FOMC Announcement
Drift", Journal of Finance 70(1), 329-371.

Replication targets for Table 1 (summary statistics; rows owned by Part 4 plus
SPX-2pm and VOLUME for reference) and Table 2 (main daily regression).
All returns and rate changes are in percent (percentage points); the VIX is a
level. Values are copied as printed, so they carry the paper's rounding.

The TOLERANCES at the bottom are final. The group confirmed them on December 9, 2026,
with every value as it was first written. The comments next to them give the reason
for each value and the date it entered the repository.
"""


def _stats(mean, sd, max_, min_, n):
    """Package one set of summary statistics."""
    return {"mean": mean, "sd": sd, "max": max_, "min": min_, "n": n}


def _row(pre, other):
    """One Table 1 row: pre-FOMC windows and all other days."""
    return {"pre": _stats(*pre), "other": _stats(*other)}


# ---- Table 1, top panel: September 1994 to March 2011 ----
TABLE_1_POST1994 = {
    "SPX-2pm": _row((0.488, 1.215, 9.531, -2.927, 131), (0.004, 1.218, 12.064, -13.962, 4010)),
    "SPX": _row((0.338, 1.144, 5.006, -2.571, 132), (0.009, 1.261, 10.953, -9.464, 4043)),
    "DAX": _row((0.449, 1.222, 4.418, -3.241, 131), (0.014, 1.571, 10.797, -9.791, 3965)),
    "FTSE100": _row((0.347, 1.204, 7.744, -3.492, 132), (0.004, 1.222, 9.384, -9.266, 3968)),
    "CAC40": _row((0.517, 1.422, 8.833, -2.538, 132), (-0.001, 1.49, 10.595, -9.472, 3970)),
    "IBEX": _row((0.491, 1.369, 9.002, -3.449, 132), (0.013, 1.489, 13.484, -9.586, 3939)),
    "SMI": _row((0.301, 1.141, 5.992, -3.016, 132), (0.012, 1.258, 10.788, -8.108, 3942)),
    "TSX": _row((0.231, 0.981, 3.752, -2.06, 131), (0.022, 1.156, 9.37, -9.788, 3956)),
    "NKY": _row((0.006, 1.806, 7.456, -11.153, 125), (-0.02, 1.579, 13.235, -12.111, 3818)),
    "FF": _row((-0.005, 0.034, 0.125, -0.155, 132), (-0.001, 0.026, 0.355, -0.52, 4032)),
    "ED4": _row((0.006, 0.07, 0.37, -0.26, 132), (-0.001, 0.08, 0.83, -0.435, 4193)),
    "TSY-3M": _row((0.000, 0.043, 0.144, -0.15, 132), (-0.001, 0.06, 0.84, -0.78, 4078)),
    "TSY-2Y": _row((0.005, 0.047, 0.185, -0.192, 132), (-0.002, 0.064, 0.585, -0.607, 4193)),
    "TSY-5Y": _row((-0.001, 0.047, 0.142, -0.166, 132), (-0.001, 0.067, 0.517, -0.382, 4193)),
    "TSY-10Y": _row((-0.003, 0.044, 0.124, -0.175, 132), (-0.001, 0.062, 0.349, -0.37, 4193)),
    "VOLUME": _row((0.825, 0.351, 2.675, 0.294, 120), (1.041, 0.419, 5.283, 0.129, 3686)),
    # Level of the VIX at 2pm on the previous day (not a change).
    "VIX-2pm": _row((23.612, 9.501, 75.52, 11.04, 121), (23.108, 9.092, 80.69, 9.69, 3855)),
}

# ---- Table 1, bottom panel: January 1980 to March 2011 ----
TABLE_1_POST1980 = {
    "SPX-pre": _row((0.366, 1.124, 9.531, -2.927, 244), (0.011, 1.123, 12.064, -22.911, 7598)),
    "FF": _row((-0.004, 0.031, 0.125, -0.155, 171), (-0.002, 0.03, 0.38, -0.52, 5431)),
    "ED4": _row((0.007, 0.082, 0.46, -0.26, 193), (-0.001, 0.085, 0.83, -1.18, 6261)),
    "TSY-3M": _row((-0.011, 0.106, 0.54, -0.68, 245), (-0.001, 0.109, 1.69, -1.13, 7622)),
    "TSY-2Y": _row((-0.005, 0.08, 0.37, -0.52, 245), (-0.001, 0.092, 0.89, -0.84, 7741)),
    "TSY-5Y": _row((-0.006, 0.074, 0.42, -0.37, 245), (-0.001, 0.086, 0.72, -0.77, 7741)),
    "TSY-10Y": _row((-0.009, 0.07, 0.33, -0.33, 245), (-0.001, 0.08, 0.65, -0.75, 7741)),
}

# ---- Table 6: international stock index regressions (pre-FOMC dummy and a constant) ----
# Transcribed from the paper's Table 6. Daily close-to-close log returns in percent.
# "coef"/"se" are the pre-FOMC dummy and its robust standard error; "sharpe" is the
# FOMC Sharpe ratio; "obs" the number of days; "n_fomc" the number of announcements.
def _t6(coef, se, const, const_se, sharpe, obs, n_fomc):
    return {"coef": coef, "se": se, "const": const, "const_se": const_se,
            "sharpe": sharpe, "obs": obs, "n_fomc": n_fomc}


TABLE_6_POST1994 = {  # September 1, 1994 to March 31, 2011
    "DAX": _t6(0.43, 0.11, 0.01, 0.02, 1.04, 4096, 131),
    "FTSE100": _t6(0.34, 0.11, 0.00, 0.02, 0.81, 4100, 132),
    "CAC40": _t6(0.52, 0.13, -0.00, 0.02, 1.03, 4102, 132),
    "IBEX": _t6(0.48, 0.12, 0.01, 0.02, 1.01, 4071, 132),
    "SMI": _t6(0.29, 0.10, 0.01, 0.02, 0.75, 4074, 132),
    "TSX": _t6(0.21, 0.09, 0.02, 0.02, 0.67, 4087, 131),
    "NKY": _t6(0.03, 0.16, -0.02, 0.03, 0.01, 3943, 125),
}
TABLE_6_POST1980 = {  # each index from the start date below to March 31, 2011
    "DAX": _t6(0.16, 0.08, 0.03, 0.02, 0.44, 7686, 244),
    "FTSE100": _t6(0.21, 0.08, 0.02, 0.01, 0.57, 6753, 211),
    "CAC40": _t6(0.38, 0.10, 0.01, 0.02, 0.78, 5842, 182),
    "IBEX": _t6(0.38, 0.10, 0.01, 0.02, 0.79, 5930, 185),
    "SMI": _t6(0.20, 0.09, 0.02, 0.02, 0.55, 5585, 175),
    "TSX": _t6(0.14, 0.06, 0.02, 0.01, 0.54, 7716, 241),
    "NKY": _t6(0.03, 0.11, 0.00, 0.02, 0.05, 7453, 235),
}
TABLE_6_POST1980_START = {
    "DAX": "1980-01-01", "FTSE100": "1984-01-01", "CAC40": "1987-07-01", "IBEX": "1987-01-01",
    "SMI": "1988-07-01", "TSX": "1980-01-01", "NKY": "1980-01-01",
}

# ---- Table 7: S&P 500 returns ahead of other economic news ----
# Transcribed from the paper's Table 7. The dependent variable is the daily close-to-close
# cum-dividend log excess return on the S&P 500 (percent). "coef"/"se" are the pre-news
# dummy (one on the trading day before the release) and its robust standard error;
# "n_events" is the number of releases. A constant is included but not printed.
# "ALL" is one dummy for the day before any of the nine releases; its event count is the
# number of distinct days, which is why it is below the sum of the nine columns.
def _t7(coef, se, n_events):
    return {"coef": coef, "se": se, "n_events": n_events}


TABLE_7_POST1994 = {  # September 1, 1994 to March 30, 2011
    "NFPAY": _t7(-0.08, 0.09, 198),
    "INCLM": _t7(-0.01, 0.05, 861),
    "GDPADV": _t7(0.07, 0.14, 66),
    "ISM": _t7(-0.09, 0.08, 199),
    "IP": _t7(0.01, 0.09, 211),
    "HS": _t7(0.13, 0.09, 197),
    "PPI": _t7(-0.10, 0.08, 204),
    "CPI": _t7(-0.09, 0.10, 206),
    "PI": _t7(-0.01, 0.08, 201),
    "ALL": _t7(-0.04, 0.04, 1866),
}
TABLE_7_POST1980 = {  # January 2, 1980 to March 30, 2011
    "NFPAY": _t7(-0.08, 0.06, 369),
    "INCLM": _t7(0.04, 0.03, 1627),
    "GDPADV": _t7(0.02, 0.10, 125),
    "ISM": _t7(0.04, 0.05, 375),
    "IP": _t7(0.01, 0.06, 386),
    "HS": _t7(-0.02, 0.08, 372),
    "PPI": _t7(-0.11, 0.06, 375),  # the only starred coefficient in the table (10% level)
    "CPI": _t7(-0.08, 0.07, 381),
    "PI": _t7(0.04, 0.05, 374),
    "ALL": _t7(-0.00, 0.03, 3561),
}

# ---- Table 8: fixed income instruments (pre-FOMC dummy and a constant) ----
# Transcribed from the paper's Table 8. Daily changes in yields or implied rates, in
# percentage points. "coef"/"se" are the pre-FOMC dummy and its robust standard error;
# "obs" the number of days; "n_fomc" the number of scheduled meetings.
# The paper's FF column does not agree with its own Table 1: the Table 8 dummy is +0.001
# with a standard error of 0.001, while Table 1 gives a pre-FOMC mean of -0.005 against
# -0.001 on other days with a standard deviation of 0.034 on 132 meetings (so a standard
# error near 0.003), and the observation counts differ too (4,322 against 132 + 4,032).
# The other five columns agree with Table 1 (see test_paper_values.py). FF is therefore
# transcribed as printed but is not used as a replication target.
def _t8(coef, se, const, const_se, obs, n_fomc):
    return {"coef": coef, "se": se, "const": const, "const_se": const_se,
            "obs": obs, "n_fomc": n_fomc}


TABLE_8_POST1994 = {  # September 1, 1994 to March 30, 2011
    "FF": _t8(0.001, 0.001, -0.002, 0.0004, 4322, 131),
    "ED4": _t8(0.007, 0.006, -0.001, 0.001, 4325, 132),
    "TSY-3M": _t8(0.001, 0.004, -0.001, 0.001, 4210, 132),
    "TSY-2Y": _t8(0.006, 0.004, -0.002, 0.001, 4325, 132),
    "TSY-5Y": _t8(0.001, 0.004, -0.001, 0.001, 4325, 132),
    "TSY-10Y": _t8(-0.002, 0.004, -0.001, 0.001, 4325, 132),
}
TABLE_8_POST1980 = {  # each column from the month below to March 30, 2011
    "FF": _t8(0.002, 0.001, -0.002, 0.0004, 5765, 170),
    "ED4": _t8(0.008, 0.006, -0.001, 0.001, 6454, 193),
    "TSY-3M": _t8(-0.010, 0.007, -0.001, 0.001, 7867, 245),
    "TSY-2Y": _t8(-0.004, 0.005, -0.001, 0.001, 7986, 245),
    "TSY-5Y": _t8(-0.006, 0.005, -0.001, 0.001, 7986, 245),
    "TSY-10Y": _t8(-0.009, 0.005, -0.001, 0.001, 7986, 245),  # starred at the 10% level
}
# First day of each column in the post-1980 panel (the bottom row of the paper's table).
TABLE_8_POST1980_START = {
    "FF": "1988-12-01", "ED4": "1986-04-01", "TSY-3M": "1980-01-02",
    "TSY-2Y": "1980-01-02", "TSY-5Y": "1980-01-02", "TSY-10Y": "1980-01-02",
}

# ---- Table 2: regressions of SPX log excess returns, Sep 1 1994 to Mar 2011 ----
# Column keys: window. "coef" is the dummy coefficient, "se" its robust (Huber-
# White) standard error. "dummy" says which dummy the coefficient belongs to.
# Columns (1), (3), (5) and (6) use only the 131 (132 for close-to-close)
# announcement windows, so the dummy is the mean return; (2) and (4) use all days
# and include a constant.
TABLE_2 = {
    "2pm-to-2pm (1)": {
        "dummy": "pre-FOMC", "coef": 0.488, "se": 0.11, "const": None,
        "sharpe": 1.14, "obs": 131, "n_fomc": 131,
    },
    "2pm-to-2pm (2)": {
        "dummy": "pre-FOMC", "coef": 0.485, "se": 0.11, "const": 0.004, "const_se": 0.02,
        "annual_fomc": 3.89, "annual_non_fomc": 0.88,
        "sharpe": 1.14, "obs": 4141, "n_fomc": 131,
    },
    "2pm-to-close": {
        "dummy": "FOMC", "coef": 0.002, "se": 0.09, "const": None,
        "sharpe": 0.01, "obs": 131, "n_fomc": 131,
    },
    "close-to-close": {
        "dummy": "FOMC", "coef": 0.330, "se": 0.10, "const": 0.009, "const_se": 0.02,
        "annual_fomc": 2.70, "annual_non_fomc": 2.08,
        "sharpe": 0.84, "obs": 4175, "n_fomc": 132,
    },
    "close-to-2pm": {
        "dummy": "pre-FOMC", "coef": 0.335, "se": 0.06, "const": None,
        "sharpe": 1.43, "obs": 131, "n_fomc": 131,
    },
    "close(t-2)-to-2pm": {
        "dummy": "pre-FOMC", "coef": 0.544, "se": 0.14, "const": None,
        "sharpe": 0.98, "obs": 131, "n_fomc": 131,
    },
}

# ---- Table 9, column (5): the coefficient on the VIX two days before the meeting ----
# Regressors are standardized, as in our extension, which quotes this value next to its
# own VIX coefficients. Not a replication target.
TABLE_9_VIX = 0.31

# Meetings per year, used for annualizing (annual return = 8 x mean; Sharpe =
# sqrt(8) x per-meeting Sharpe ratio, footnote 13).
MEETINGS_PER_YEAR = 8

# ---- Tolerances: how far our number may be from the paper's and still be a match ----
# A tolerance applies only to numbers measured on the same basis as the paper's. No
# value was changed after a result was seen. Where a number missed its tolerance, the
# report says so (the ED4 column of Table 8).
TOLERANCES = {
    # Table 1 rows (absolute, in the units of the row). In the repository since
    # December 2, 2026; Tables 1, 2 and 6 were first built on December 5.
    "table1_mean": 0.03,  # about a tenth of the pre-FOMC mean return (0.338)
    "table1_sd": 0.05,  # about 4% of a daily standard deviation of 1.2
    "table1_n_relative": 0.01,  # observation counts within 1%: small calendar differences
    # Tables 2 and 6. Same dates as Table 1.
    "table2_coef": 0.05,  # half of the paper's standard error (0.10)
    "table2_sharpe": 0.10,  # the paper prints Sharpe ratios to two decimals
    "table2_obs": 2,  # one or two meetings or days dated differently
    # Tables 4 and 12. The first three were set on December 2, before these tables were
    # computed, but they entered the repository on December 7, after the table code
    # (December 3), so the Git history does not show that they came first.
    "table4_coef": 0.03,  # a third of the paper's standard error in 1980-1993 (0.09)
    "table4_se": 0.02,
    "table4_n_fomc": 2,  # one or two meetings dated differently
    # Added on December 7, after the results were known. It is a check on the sample
    # and not a replication target.
    "table4_obs": 5,
    # Table 7. Written before any Table 7 result was computed; in the repository since
    # December 5, in the same commit as the table code. A coefficient passes if
    # it is within the larger of this floor (the Table 2 tolerance) and the paper's own
    # standard error for that column: our release dates come from a different source, and
    # with as few as 66 events a handful of differently dated releases moves the estimate
    # by a fraction of a standard error.
    "table7_coef_floor": 0.05,
    "table7_events_relative": 0.03,  # event counts within 3% (as for the release dates)
    # Table 8. Written before any Table 8 result was computed; in the repository since
    # December 5, in the same commit as the table code. Yield changes are in
    # percentage points, so 0.01 is one basis point. The paper's finding is that every
    # coefficient is within about one basis point of zero.
    "table8_coef": 0.01,
}
