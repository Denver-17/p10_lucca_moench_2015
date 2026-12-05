"""Dummy-variable regressions shared by the replication tables.

Every table in Lucca and Moench (2015) regresses a return on one or more 0/1
variables that mark days relative to scheduled FOMC announcements, with
Huber-White standard errors.
"""

import numpy as np
import statsmodels.api as sm


def add_event_dummy(df, event_dates, name="pre_fomc", shift=0):
    """Add a 0/1 column that is 1 on event dates.

    shift moves the dummy by trading days: shift=1 marks the day before each
    event, shift=-1 the day after. df must have one row per trading day.
    """
    df = df.sort_values("date").reset_index(drop=True)
    is_event = df["date"].isin(event_dates).astype(float)
    df[name] = is_event.shift(-shift).fillna(0.0)
    return df


def run_dummy_regression(df, y, dummies, constant=True):
    """Regress df[y] on the given 0/1 columns with Huber-White standard errors."""
    data = df[[y] + list(dummies)].dropna()
    x = data[list(dummies)]
    if constant:
        x = sm.add_constant(x)
    return sm.OLS(data[y], x).fit(cov_type="HC1")


def annualized_sharpe(event_returns, events_per_year=8):
    """Annualized Sharpe ratio of a strategy that holds stocks only on event windows."""
    return np.sqrt(events_per_year) * event_returns.mean() / event_returns.std()