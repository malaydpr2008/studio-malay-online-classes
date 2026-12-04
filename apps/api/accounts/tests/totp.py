"""TOTP codes for tests that stay valid for the request."""

import time

import pyotp


def fresh_code(secret: str) -> str:
    """Near the end of a 30 s window, wait for the next one: the server checks codes with no
    tolerance, so a code made just before the window turns can be stale when checked."""
    if 30 - time.time() % 30 < 2:
        time.sleep(30 - time.time() % 30 + 0.1)
    return pyotp.TOTP(secret).now()
