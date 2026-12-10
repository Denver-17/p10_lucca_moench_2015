"""Tests for the cleaning step of the Fed funds futures data."""

import pandas as pd
import pytest

from clean_fed_funds_futures import clean_databento


def test_clean_databento_drops_zero_settlements():
    """Checks that settlements of 0.0 are dropped while the real settlements and the minute-bar prices are kept."""
    day = pd.Timestamp("2016-06-15")
    settlements = pd.DataFrame({
        "date": [day] * 3,
        "contract_month": pd.to_datetime(["2016-07-01", "2016-08-01", "2019-06-01"]),
        "settlement": [99.62, 99.60, 0.0],
    })
    bars = pd.DataFrame({
        "date": [day],
        "contract_month": pd.to_datetime(["2019-06-01"]),
        "timestamp": pd.to_datetime(["2016-06-15 13:50"]),
        "close": [98.90],
    })
    out = clean_databento(settlements, bars).set_index("contract_month")
    assert not (out["settlement"] <= 0).any()
    assert out.loc["2016-07-01", "settlement"] == pytest.approx(99.62)
    assert out.loc["2016-08-01", "settlement"] == pytest.approx(99.60)
    assert pd.isna(out.loc["2019-06-01", "settlement"])
    assert out.loc["2019-06-01", "price_2pm"] == pytest.approx(98.90)
