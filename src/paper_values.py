"""
Numbers transcribed from Lucca and Moench (2015), "The Pre-FOMC Announcement
Drift", Journal of Finance 70(1), 329-371.

Replication targets for Table 1 (summary statistics; rows owned by Part 4 plus
SPX-2pm and VOLUME for reference) and Table 2 (main daily regression).
All returns and rate changes are in percent (percentage points); the VIX is a
level. Values are copied as printed, so they carry the paper's rounding.

The TOLERANCES at the bottom are PROPOSED. They must be agreed by the group and
committed BEFORE any of our own results are computed.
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

# Meetings per year, used for annualizing (annual return = 8 x mean; Sharpe =
# sqrt(8) x per-meeting Sharpe ratio, footnote 13).
MEETINGS_PER_YEAR = 8

# ---- PROPOSED tolerances (not final until the group agrees and commits them) ----
TOLERANCES = {
    # Table 1 rows (absolute, in the units of the row)
    "table1_mean": 0.03,
    "table1_sd": 0.05,
    "table1_n_relative": 0.01,  # observation counts within 1%
    # Table 2
    "table2_coef": 0.05,
    "table2_sharpe": 0.10,
    "table2_obs": 2,
}