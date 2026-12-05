"""Offline unit test for pull_intl_indices (the WRDS connection is faked, no network)."""

import pandas as pd
import pytest

import pull_intl_indices as pii


class _FakeDb:
    """Stands in for a wrds.Connection: returns two daily levels per index code."""

    def __init__(self, empty_code=None):
        self.empty_code = empty_code
        self.queries = []

    def raw_sql(self, sql, date_cols=None):
        self.queries.append(sql)
        code = next(c for c in pii.INDEX_CODES.values() if f"dsindexcode = {c}" in sql)
        if code == self.empty_code:
            return pd.DataFrame({"date": pd.to_datetime([]), "level": []})
        base = float(code)
        return pd.DataFrame(
            {
                "date": pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-03"]),
                "level": [base, base + 1.0, base + 2.0],  # duplicate date: keep last
            }
        )


def test_pull_returns_one_column_per_index_with_naive_local_dates():
    levels = pii.pull_index_levels("2020-01-01", "2020-01-31", db=_FakeDb())
    assert list(levels.columns) == pii.INDEX_COLUMNS
    assert levels.index.name == "date" and levels.index.tz is None
    assert levels.index[0] == pd.Timestamp("2020-01-02")
    assert levels.loc["2020-01-03", "dax"] == pii.INDEX_CODES["dax"] + 2.0


def test_pull_queries_each_index_once_within_the_date_range():
    db = _FakeDb()
    pii.pull_index_levels("2020-01-01", "2020-01-31", db=db)
    assert len(db.queries) == len(pii.INDEX_CODES)
    assert all("'2020-01-01'" in q and "'2020-01-31'" in q for q in db.queries)


def test_pull_raises_when_an_index_returns_nothing():
    with pytest.raises(RuntimeError):
        pii.pull_index_levels("2020-01-01", "2020-01-31", db=_FakeDb(empty_code=48552))


def test_pull_drops_monthly_rows_before_the_daily_start():
    class _MonthlyThenDaily(_FakeDb):
        def raw_sql(self, sql, date_cols=None):
            if f"dsindexcode = {pii.INDEX_CODES['ftse']}" in sql:
                dates = pd.to_datetime(["1982-12-31", "1983-12-30", "1984-01-03", "1984-01-04"])
                return pd.DataFrame({"date": dates, "level": [1.0, 2.0, 3.0, 4.0]})
            return super().raw_sql(sql, date_cols)

    levels = pii.pull_index_levels("1980-01-01", "2020-01-31", db=_MonthlyThenDaily())
    assert levels["ftse"].first_valid_index() == pd.Timestamp("1984-01-03")
