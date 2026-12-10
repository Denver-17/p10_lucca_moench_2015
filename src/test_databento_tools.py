"""Tests of the price check and the retry shared by the Databento pulls (no network)."""

import pytest
from databento.common.error import BentoClientError, BentoServerError

import databento_tools as dt


class FlakyCall:
    """Fails with the given errors, one per call, then returns "ok"."""

    def __init__(self, errors):
        self.errors, self.calls = list(errors), 0

    def __call__(self, **kwargs):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return "ok"


def timeout():
    return BentoServerError(504, "The remote gateway timed out.")


def test_a_server_error_is_tried_again():
    call, waits = FlakyCall([timeout(), timeout()]), []
    assert dt.with_retries(call, sleep=waits.append) == "ok"
    assert call.calls == 3
    assert waits == [dt.WAIT_SECONDS, 2 * dt.WAIT_SECONDS]


def test_the_error_is_raised_when_every_attempt_fails():
    call = FlakyCall([timeout() for _ in range(dt.ATTEMPTS)])
    with pytest.raises(BentoServerError):
        dt.with_retries(call, sleep=lambda seconds: None)
    assert call.calls == dt.ATTEMPTS


def test_an_error_that_is_ours_is_not_tried_again():
    call = FlakyCall([BentoClientError(401, "bad key")])
    with pytest.raises(BentoClientError):
        dt.with_retries(call, sleep=lambda seconds: None)
    assert call.calls == 1


class FakeClient:
    def __init__(self, cost):
        self.cost, self.metadata = cost, self

    def get_cost(self, **request):
        return self.cost


def test_a_request_that_is_not_free_stops_the_script():
    with pytest.raises(SystemExit, match="12.50"):
        dt.assert_request_is_free(FakeClient(12.5), "a test request", schema="ohlcv-1m")
    dt.assert_request_is_free(FakeClient(0.0), "a test request", schema="ohlcv-1m")
