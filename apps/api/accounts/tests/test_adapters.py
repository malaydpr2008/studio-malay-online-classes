"""allauth adapters and stricter headless views (research R5, R6; spec FR-003, FR-005a).

Sign-up closed, TOTP cannot be switched off, wrong two-step codes throttled per account.
"""

from unittest import mock

import pytest
from allauth.mfa.models import Authenticator
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from django.test import Client, RequestFactory

from accounts.adapters import AccountAdapter, MFAAdapter, SocialAccountAdapter
from accounts.tests.totp import fresh_code

pytestmark = pytest.mark.django_db
BROWSER = "/_allauth/browser/v1"


def post(client, path, data):
    return client.post(f"{BROWSER}{path}", data, content_type="application/json")


def start_login(user) -> Client:
    """Password step done; the account now waits for a two-step code."""
    client = Client()
    response = post(client, "/auth/login", {"email": user.email, "password": user.raw_password})
    assert response.status_code == 401
    pending = [f["id"] for f in response.json()["data"]["flows"] if f.get("is_pending")]
    assert pending == ["mfa_authenticate"]
    return client


def signed_in(user) -> Client:
    client = start_login(user)
    assert (
        post(client, "/auth/2fa/authenticate", {"code": fresh_code(user.totp_secret)}).status_code
        == 200
    )
    return client


# ── sign-up closed (R6) ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("allowed", [False, True])
def test_signup_follows_allow_signups(settings, allowed):
    settings.ALLOW_SIGNUPS = allowed
    request = RequestFactory().get("/")
    assert AccountAdapter(request).is_open_for_signup(request) is allowed
    assert SocialAccountAdapter(request).is_open_for_signup(request, None) is allowed


def test_signup_endpoint_is_refused_and_config_says_closed():
    client = Client()
    config = client.get(f"{BROWSER}/config").json()
    assert config["data"]["account"]["is_open_for_signup"] is False
    response = post(
        client, "/auth/signup", {"email": "new@studio.test", "password": "Kite-amber-river-7419"}
    )
    assert response.status_code == 403
    from accounts.models import User

    assert not User.objects.filter(email="new@studio.test").exists()


# ── TOTP cannot be switched off (R5) ──────────────────────────────────────────────────────


def test_adapter_refuses_deleting_totp_only(mfa_user):
    adapter = MFAAdapter()
    totp = Authenticator.objects.get(user=mfa_user, type="totp")
    codes = Authenticator.objects.get(user=mfa_user, type="recovery_codes")
    assert adapter.can_delete_authenticator(totp) is False
    assert adapter.can_delete_authenticator(codes) is True


def test_headless_totp_delete_is_refused(mfa_user):
    client = signed_in(mfa_user)
    response = client.delete(f"{BROWSER}/account/authenticators/totp")
    assert response.status_code == 403
    assert response.json()["errors"][0]["code"] == "cannot_delete_authenticator"
    assert Authenticator.objects.filter(user=mfa_user, type="totp").exists()


def test_headless_totp_status_still_readable(mfa_user):
    client = signed_in(mfa_user)
    response = client.get(f"{BROWSER}/account/authenticators/totp")
    assert response.status_code == 200
    assert response.json()["data"]["type"] == "totp"


# ── wrong-code throttle (FR-005a): 5 wrong codes per account in 5 minutes, then 429 ───────


def test_sixth_code_within_five_minutes_is_429_even_if_right(mfa_user):
    client = start_login(mfa_user)
    statuses = [
        post(client, "/auth/2fa/authenticate", {"code": "000000"}).status_code for _ in range(5)
    ]
    assert statuses == [400] * 5
    response = post(client, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)})
    assert response.status_code == 429
    assert "user" not in (response.json().get("data") or {})


def test_throttle_is_per_account_not_per_browser(mfa_user):
    for _ in range(5):
        post(start_login(mfa_user), "/auth/2fa/authenticate", {"code": "000000"})
    fresh_browser = start_login(mfa_user)
    assert (
        post(
            fresh_browser, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)}
        ).status_code
        == 429
    )


def test_other_accounts_are_not_throttled(user_factory):
    victim, other = user_factory(totp=True), user_factory(totp=True)
    client = start_login(victim)
    for _ in range(5):
        post(client, "/auth/2fa/authenticate", {"code": "000000"})
    assert (
        post(
            start_login(other), "/auth/2fa/authenticate", {"code": fresh_code(other.totp_secret)}
        ).status_code
        == 200
    )


def test_wrong_recovery_codes_count_too(mfa_user):
    client = start_login(mfa_user)
    for _ in range(5):
        assert post(client, "/auth/2fa/authenticate", {"code": "AAAA-BBBB"}).status_code == 400
    valid_recovery = RecoveryCodes(
        Authenticator.objects.get(user=mfa_user, type="recovery_codes")
    ).get_unused_codes()[0]
    assert post(client, "/auth/2fa/authenticate", {"code": valid_recovery}).status_code == 429


def test_window_passes_after_five_minutes(mfa_user):
    client = start_login(mfa_user)
    for _ in range(5):
        post(client, "/auth/2fa/authenticate", {"code": "000000"})
    import time

    later = time.time() + 5 * 60 + 1
    with mock.patch("allauth.core.internal.ratelimit.time.time", return_value=later):
        response = post(client, "/auth/2fa/authenticate", {"code": "000000"})
    assert response.status_code == 400  # counted again, not 429


def test_right_code_within_limit_signs_in(mfa_user):
    client = start_login(mfa_user)
    for _ in range(4):
        post(client, "/auth/2fa/authenticate", {"code": "000000"})
    assert (
        post(
            client, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)}
        ).status_code
        == 200
    )
    assert client.get(f"{BROWSER}/auth/session").status_code == 200


def test_reauthenticate_codes_are_throttled_too(mfa_user):
    client = signed_in(mfa_user)
    for _ in range(5):
        assert post(client, "/auth/2fa/reauthenticate", {"code": "000000"}).status_code == 400
    assert (
        post(
            client, "/auth/2fa/reauthenticate", {"code": fresh_code(mfa_user.totp_secret)}
        ).status_code
        == 429
    )
