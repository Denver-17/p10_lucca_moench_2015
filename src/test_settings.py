"""Tests that the analysis date constants cannot be overridden from .env."""

from datetime import datetime

import settings


def test_dates_ignore_environment(monkeypatch):
    """START_DATE and END_DATE must be the committed values, whatever .env says."""
    monkeypatch.setenv("START_DATE", "2000-01-01")
    monkeypatch.setenv("END_DATE", "2001-01-01")
    assert settings.config("START_DATE") == settings.FIXED_CONSTANTS["START_DATE"]
    assert settings.config("END_DATE") == settings.FIXED_CONSTANTS["END_DATE"]


def test_replication_window_precedes_update_window():
    """The replication sample (through Mar 2011) must sit inside the full sample."""
    start = settings.config("START_DATE")
    rep_end = settings.config("REPLICATION_END_DATE")
    end = settings.config("END_DATE")
    assert isinstance(start, datetime)
    assert start < rep_end < end