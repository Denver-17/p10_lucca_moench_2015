"""Offline unit test for pull_other_series (no network needed)."""

import pandas as pd

import pull_other_series


def test_pull_requests_expected_codes_and_names_index(monkeypatch):
    """The pull asks FRED for every configured code and names the index 'date'."""
    requested = {}

    def fake_datareader(codes, source, start, end):
        requested["codes"], requested["source"] = list(codes), source
        idx = pd.date_range("2020-01-01", periods=3, name="DATE")
        return pd.DataFrame(1.0, index=idx, columns=list(codes))

    monkeypatch.setattr(pull_other_series.web, "DataReader", fake_datareader)
    df = pull_other_series.pull_fred_other_series("2020-01-01", "2020-01-03")

    assert requested["source"] == "fred"
    assert requested["codes"] == ["DGS3MO", "DGS2", "DGS5", "DGS10", "VIXCLS", "DTB3"]
    assert df.index.name == "date"
    assert list(df.columns) == requested["codes"]