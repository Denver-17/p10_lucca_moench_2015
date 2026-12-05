"""Unit tests for clean_futures on small synthetic contract tables (offline)."""

import numpy as np
import pandas as pd

import clean_futures as cf

EXPIRIES = pd.to_datetime(
    ["2020-03-16", "2020-06-15", "2020-09-14", "2020-12-14", "2021-03-15", "2021-06-14"]
)


def _settles(prices):
    """prices: {(expiry, date): settle} -> long table."""
    rows = [{"date": d, "expiry": e, "settle": p} for (e, d), p in prices.items()]
    return pd.DataFrame(rows)


def _contracts(days, expiries, base=95.0):
    """Each contract's price rises by a distinct constant per day."""
    out = {}
    for k, e in enumerate(expiries):
        for j, d in enumerate(days):
            out[(e, d)] = base - 0.01 * k + (0.02 + 0.01 * k) * j
    return out


def test_change_uses_the_same_contract_not_the_roll():
    """On the day the 4th contract changes, the change is measured on the contract
    that is 4th that day (its own previous price), not across two contracts."""
    days = pd.bdate_range("2020-03-10", "2020-03-20")  # March contract expires 3/16
    prices = _contracts(days, EXPIRIES)
    out = cf.nth_contract_rate_change(_settles(prices), days, n=4)
    # 3/13: live Mar, Jun, Sep, Dec -> 4th = Dec (k=3); 3/17: Jun, Sep, Dec, Mar21 -> k=4
    assert np.isclose(out["2020-03-13"], -(0.02 + 0.01 * 3))
    assert np.isclose(out["2020-03-17"], -(0.02 + 0.01 * 4))
    naive = prices[(EXPIRIES[4], pd.Timestamp("2020-03-17"))] - prices[
        (EXPIRIES[3], pd.Timestamp("2020-03-16"))
    ]
    assert not np.isclose(-naive, out["2020-03-17"])  # a naive series would jump


def test_contract_is_live_on_its_last_trading_day():
    days = pd.bdate_range("2020-03-12", "2020-03-16")
    prices = _contracts(days, EXPIRIES)
    out = cf.nth_contract_rate_change(_settles(prices), days, n=1)
    assert np.isclose(out["2020-03-16"], -(0.02 + 0.01 * 0))  # March is still 1st


def test_serial_months_are_ignored():
    days = pd.bdate_range("2020-02-03", "2020-02-07")
    expiries = pd.to_datetime(["2020-02-18", "2020-03-16", "2020-04-20", "2020-06-15"])
    prices = _contracts(days, expiries)
    out = cf.nth_contract_rate_change(_settles(prices), days, n=2)
    assert np.isclose(out[days[1]], -(0.02 + 0.01 * 3))  # 2nd quarterly is June


def test_missing_price_spans_the_gap():
    days = pd.DatetimeIndex(["2020-03-11", "2020-03-12", "2020-03-13"])
    prices = _contracts(days, EXPIRIES)
    del prices[(EXPIRIES[3], pd.Timestamp("2020-03-12"))]  # Dec contract, one day missing
    out = cf.nth_contract_rate_change(_settles(prices), days, n=4)
    assert np.isnan(out["2020-03-12"])
    assert np.isclose(out["2020-03-13"], -2 * (0.02 + 0.01 * 3))


def test_nan_when_fewer_than_n_contracts_live():
    days = pd.bdate_range("2021-03-01", "2021-03-03")
    prices = _contracts(days, EXPIRIES)
    out = cf.nth_contract_rate_change(_settles(prices), days, n=4)
    assert out.isna().all()  # only Mar21 and Jun21 are live


def test_prices_on_non_trading_days_are_skipped_and_the_change_spans_them():
    all_days = pd.bdate_range("2020-03-10", "2020-03-12")
    prices = _contracts(all_days, EXPIRIES)
    trading_days = pd.DatetimeIndex(["2020-03-10", "2020-03-12"])  # 3/11 not a trading day
    out = cf.nth_contract_rate_change(_settles(prices), trading_days, n=4)
    assert np.isclose(out["2020-03-12"], -2 * (0.02 + 0.01 * 3))


def test_splice_switches_after_the_last_eurodollar_day_with_no_jump():
    days = pd.bdate_range("2023-04-10", "2023-04-18")
    ed4 = pd.Series([0.01, 0.01, 0.01, np.nan, np.nan, np.nan, np.nan], index=days)
    sofr4 = pd.Series(0.05, index=days)
    out = cf.splice_ed4_sofr(ed4, sofr4)
    assert (out.iloc[:3] == 0.01).all()  # Eurodollar while it exists
    assert (out.iloc[3:] == 0.05).all()  # SOFR afterwards
    assert out.name == "ed4"


def test_splice_leaves_gaps_before_the_switch_unfilled():
    days = pd.bdate_range("2022-01-03", "2022-01-07")
    ed4 = pd.Series([0.01, np.nan, 0.01, 0.01, 0.01], index=days)
    sofr4 = pd.Series(0.05, index=days)
    out = cf.splice_ed4_sofr(ed4, sofr4)
    assert np.isnan(out.iloc[1])  # a missing Eurodollar day is not replaced by SOFR


def test_clean_futures_changes_returns_one_row_per_day():
    days = pd.bdate_range("2020-03-10", "2020-03-13")
    ed = _settles(_contracts(days, EXPIRIES))
    sofr = _settles(_contracts(days, EXPIRIES, base=98.0))
    out = cf.clean_futures_changes(ed, sofr, days)
    assert list(out.columns) == ["date", "ed4"]
    assert len(out) == len(days)


def test_expiries_in_the_same_month_are_one_contract():
    """Two sources dating the same contract's expiry a day apart must not create two
    contracts: the change across the hand-over is measured on one contract."""
    days = pd.bdate_range("2026-03-30", "2026-04-02")
    # three further-out contracts so the 4th live contract is the Mar 2027 one
    expiries = pd.to_datetime(["2026-06-17", "2026-09-16", "2026-12-16", "2027-03-17"])
    rows = []
    for k, e in enumerate(expiries):
        for j, d in enumerate(days):
            # the 4th contract is dated 03-17 by one source (first two days) and 03-18 by the other
            exp = e if not (k == 3 and j >= 2) else e + pd.Timedelta(days=1)
            rows.append({"date": d, "expiry": exp, "settle": 95.0 + 0.1 * k + 0.02 * j})
    out = cf.nth_contract_rate_change(pd.DataFrame(rows), days, n=4)
    assert np.isclose(out[days[2]], -0.02)  # measured against the same contract's earlier price
    assert np.isclose(out[days[3]], -0.02)


def test_contract_that_stopped_trading_does_not_hold_a_slot():
    """SOFR-style: the source dates the expiry on a Wednesday but the last price is the
    Tuesday before. On the Wednesday it must not count as the first live contract."""
    days = pd.bdate_range("2026-04-13", "2026-04-16")  # Mon..Thu; Wed 04-15 is the dated expiry
    expiries = pd.to_datetime(["2026-04-15", "2026-06-17", "2026-09-16"])
    rows = []
    for k, e in enumerate(expiries):
        for d in days:
            if k == 0 and d > pd.Timestamp("2026-04-14"):
                continue  # no prices after the last trading day (Tuesday)
            rows.append({"date": d, "expiry": e, "settle": 95.0 + 0.1 * k + 0.01 * (d - days[0]).days})
    out = cf.nth_contract_rate_change(pd.DataFrame(rows), days, n=1)
    # on Wednesday the first live contract is the June one (k=1), not the expired April one
    assert np.isfinite(out[pd.Timestamp("2026-04-15")])
    assert np.isclose(out[pd.Timestamp("2026-04-15")], -0.01 * 1)


def test_sofr_equivalent_of_ed4_is_the_fifth_contract():
    days = pd.bdate_range("2023-04-10", "2023-04-14")
    exps = pd.to_datetime(["2023-06-15", "2023-09-14", "2023-12-14", "2024-03-14", "2024-06-13", "2024-09-12"])
    sofr = _settles(_contracts(days, exps))
    sofr5 = cf.nth_contract_rate_change(sofr, days, n=cf.SOFR_N)
    assert cf.SOFR_N == 5
    assert np.isclose(sofr5[days[1]], -(0.02 + 0.01 * 4))  # the 5th contract has k=4


def test_first_date_blanks_the_series_before_it():
    days = pd.bdate_range("2020-03-10", "2020-03-13")
    ed = _settles(_contracts(days, EXPIRIES))
    sofr = _settles(_contracts(days, EXPIRIES, base=98.0))
    out = cf.clean_futures_changes(ed, sofr, days, first_date="2020-03-12").set_index("date")
    assert out.loc[:"2020-03-11", "ed4"].isna().all()
    assert out.loc["2020-03-12":, "ed4"].notna().all()
