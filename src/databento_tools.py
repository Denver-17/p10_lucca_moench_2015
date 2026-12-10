"""Two safeguards shared by the Databento pulls.

1. A price check. Every request in this project was quoted at $0 on our accounts.
   Prices and plans can change, so the quote is asked for before each download and
   nothing is pulled if it is not zero.
2. A retry. Databento's servers sometimes answer with a server error such as
   "504 The remote gateway timed out". That is a problem on their side that goes away
   by itself, so the same request is tried again a few times before the run stops.
"""

import time

from databento.common.error import BentoServerError

ATTEMPTS = 4
WAIT_SECONDS = 30


def with_retries(call, *args, attempts=ATTEMPTS, wait=WAIT_SECONDS, sleep=time.sleep, **kwargs):
    """Return call(*args, **kwargs), trying again after a Databento server error.

    Waits `wait` seconds after the first failure, twice that after the second, and so
    on. The last failure is raised. Other errors (a wrong key, a bad request) are
    raised at once: trying again would not help.
    """
    for attempt in range(1, attempts + 1):
        try:
            return call(*args, **kwargs)
        except BentoServerError as error:
            if attempt == attempts:
                raise
            print(f"Databento server error ({error}); attempt {attempt} of {attempts}, trying again")
            sleep(wait * attempt)


def assert_request_is_free(client, what, **request):
    """Stop unless Databento quotes this request at $0. `what` names it in the message."""
    cost = with_retries(client.metadata.get_cost, **request)
    if cost > 0:
        raise SystemExit(
            f"Databento quotes ${cost:.2f} for {what}; expected $0. Nothing was downloaded."
        )
