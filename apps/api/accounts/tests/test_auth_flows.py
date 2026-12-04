"""Sign-in flows through allauth's headless browser endpoints (spec US1, FR-002-FR-005c;
research R5-R7). Driven with Django's test client and a real cookie session, like the web app.

Also covered elsewhere (not repeated here): sign-up refused and six wrong two-step codes → 429
in `test_adapters.py`.
"""

import re

import pytest
from allauth.mfa.models import Authenticator
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from allauth.socialaccount.models import SocialAccount
from django.core import mail
from django.test import Client

from accounts.models import User
from accounts.tests.flows import (
    BROWSER,
    ME,
    login,
    pending_flows,
    post,
    signed_in,
    start_login,
)
from accounts.tests.totp import fresh_code

pytestmark = pytest.mark.django_db
NEW_PASSWORD = "Lotus-granite-orbit-3318"


def session(client):
    return client.get(f"{BROWSER}/auth/session")


def unused_recovery_codes(user) -> list[str]:
    return RecoveryCodes(
        Authenticator.objects.get(user=user, type=Authenticator.Type.RECOVERY_CODES)
    ).get_unused_codes()


# ── password + TOTP (US1 scenario 1) ──────────────────────────────────────────────────────


def test_password_then_code_gives_a_session(mfa_user):
    client = Client()
    response = login(client, mfa_user.email, mfa_user.raw_password)
    assert response.status_code == 401
    assert pending_flows(response) == ["mfa_authenticate"]
    # half signed in: the API does not know the user yet
    assert session(client).status_code == 401
    assert client.get(ME).status_code == 401

    done = post(client, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)})
    assert done.status_code == 200
    data = done.json()["data"]
    assert data["user"]["email"] == mfa_user.email
    assert {m["method"] for m in data["methods"]} == {"password", "mfa"}
    assert session(client).status_code == 200
    me = client.get(ME)
    assert me.status_code == 200
    assert me.json()["email"] == mfa_user.email
    assert me.json()["mfa_enabled"] is True


def test_email_is_matched_case_insensitively(mfa_user):
    client = Client()
    response = login(client, mfa_user.email.upper(), mfa_user.raw_password)
    assert response.status_code == 401
    assert pending_flows(response) == ["mfa_authenticate"]


def test_wrong_password_is_refused_without_saying_which_part(mfa_user):
    response = login(Client(), mfa_user.email, "Not-the-password-1")
    assert response.status_code == 400
    assert response.json()["errors"][0]["code"] == "email_password_mismatch"
    unknown = login(Client(), "nobody@studio.test", "Not-the-password-1")
    assert unknown.status_code == 400
    assert unknown.json()["errors"][0]["code"] == "email_password_mismatch"


def test_wrong_code_keeps_the_code_step(mfa_user):
    client = start_login(mfa_user)
    response = post(client, "/auth/2fa/authenticate", {"code": "000000"})
    assert response.status_code == 400
    assert response.json()["errors"][0]["param"] == "code"
    assert pending_flows(session(client)) == ["mfa_authenticate"]


# ── recovery codes (US1 scenario 3; FR-005b) ──────────────────────────────────────────────


def test_recovery_code_works_once(mfa_user):
    codes = unused_recovery_codes(mfa_user)
    assert len(codes) == 10
    code = codes[0]

    first = start_login(mfa_user)
    assert post(first, "/auth/2fa/authenticate", {"code": code}).status_code == 200
    assert first.get(ME).status_code == 200
    assert code not in unused_recovery_codes(mfa_user)
    assert len(unused_recovery_codes(mfa_user)) == 9

    second = start_login(mfa_user)
    assert post(second, "/auth/2fa/authenticate", {"code": code}).status_code == 400
    assert second.get(ME).status_code == 401


def test_recovery_codes_left_are_reported(mfa_user):
    """The profile page shows "{n} of 10 recovery codes left" from this endpoint (FR-005b).
    allauth asks for the password again first (MFA_REAUTHENTICATION_REQUIRED, default on)."""
    client = signed_in(mfa_user)
    url = f"{BROWSER}/account/authenticators/recovery-codes"
    assert client.get(url).status_code == 401  # reauthentication required
    assert (
        post(client, "/auth/reauthenticate", {"password": mfa_user.raw_password}).status_code == 200
    )
    response = client.get(url)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["total_code_count"] == 10
    assert data["unused_code_count"] == 10


# ── password reset (US1 scenario 5; FR-004, FR-005b) ─────────────────────────────────────


def request_reset(client, email):
    return post(client, "/auth/password/request", {"email": email})


def reset_key_from_last_mail() -> str:
    match = re.search(r"/auth/reset\?key=(\S+)", str(mail.outbox[-1].body))
    assert match, mail.outbox[-1].body
    return match.group(1)


def test_reset_request_mails_known_email_only_with_the_same_answer(mfa_user, settings):
    known = request_reset(Client(), mfa_user.email)
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [mfa_user.email]
    assert f"{settings.SITE_URL}/auth/reset?key=" in mail.outbox[0].body

    unknown = request_reset(Client(), "nobody@studio.test")
    assert len(mail.outbox) == 1  # nothing sent for an unknown address
    assert (unknown.status_code, unknown.json()) == (known.status_code, known.json())
    assert known.status_code == 200


def test_reset_sets_new_password_and_ends_other_sessions(mfa_user):
    other_device = signed_in(mfa_user)
    assert other_device.get(ME).status_code == 200

    request_reset(Client(), mfa_user.email)
    key = reset_key_from_last_mail()
    browser = Client()
    check = browser.get(f"{BROWSER}/auth/password/reset", HTTP_X_PASSWORD_RESET_KEY=key)
    assert check.status_code == 200
    done = post(browser, "/auth/password/reset", {"key": key, "password": NEW_PASSWORD})
    assert done.status_code == 401  # not signed in by the reset itself

    # FR-005b: the session on the other device is over
    assert other_device.get(ME).status_code == 401
    assert session(other_device).status_code == 401
    # new password works (and still asks for the code); the old one does not
    mfa_user.refresh_from_db()
    assert mfa_user.check_password(NEW_PASSWORD)
    assert login(Client(), mfa_user.email, mfa_user.raw_password).status_code == 400
    response = login(Client(), mfa_user.email, NEW_PASSWORD)
    assert pending_flows(response) == ["mfa_authenticate"]


def test_reset_key_works_once(mfa_user):
    request_reset(Client(), mfa_user.email)
    key = reset_key_from_last_mail()
    assert (
        post(Client(), "/auth/password/reset", {"key": key, "password": NEW_PASSWORD}).status_code
        == 401
    )
    again = post(Client(), "/auth/password/reset", {"key": key, "password": "Other-pass-9921"})
    assert again.status_code == 400


# ── throttles (US1 scenario 6; FR-005) ────────────────────────────────────────────────────


def test_eleventh_failed_password_is_429_even_with_the_right_password(mfa_user):
    client = Client()
    statuses = [login(client, mfa_user.email, "Wrong-pass-0000").status_code for _ in range(10)]
    assert statuses == [400] * 10
    assert login(client, mfa_user.email, "Wrong-pass-0000").status_code == 429
    # a fresh browser does not help: the limit is per account
    assert login(Client(), mfa_user.email, mfa_user.raw_password).status_code == 429


def test_failed_password_limit_is_per_account(user_factory):
    victim, other = user_factory(totp=True), user_factory(totp=True)
    for _ in range(10):
        login(Client(), victim.email, "Wrong-pass-0000")
    response = login(Client(), other.email, other.raw_password)
    assert response.status_code == 401
    assert pending_flows(response) == ["mfa_authenticate"]


def test_reset_requests_are_throttled(mfa_user):
    statuses = [request_reset(Client(), mfa_user.email).status_code for _ in range(4)]
    assert statuses == [200, 200, 200, 429]  # 3 per 15 min per address (research R7)
    assert len(mail.outbox) == 3


# ── sign out (US1 scenario 7) ─────────────────────────────────────────────────────────────


def test_logout_ends_the_session(mfa_user):
    client = signed_in(mfa_user)
    assert client.get(ME).status_code == 200
    response = client.delete(f"{BROWSER}/auth/session")
    assert response.status_code == 401
    assert session(client).status_code == 401
    assert client.get(ME).status_code == 401


# ── Google, through allauth's fake `dummy` provider (research R1, R6) ─────────────────────


def social_login(client: Client, uid: str, email: str) -> None:
    """The browser flow: form post → provider page → callback (the web app's /auth/callback)."""
    redirect = client.post(
        f"{BROWSER}/auth/provider/redirect",
        {"provider": "dummy", "callback_url": "/auth/callback", "process": "login"},
    )
    assert redirect.status_code == 302, redirect.content[:300]
    form_url = redirect["Location"]
    assert client.get(form_url).status_code == 200
    done = client.post(form_url, {"id": uid, "email": email, "email_verified": "on"})
    assert done.status_code == 302, done.content[:300]


def test_google_with_unknown_email_is_refused():
    client = Client()
    social_login(client, "101", "stranger@gmail.test")
    assert session(client).status_code == 401
    assert client.get(ME).status_code == 401
    assert not User.objects.filter(email="stranger@gmail.test").exists()
    assert not SocialAccount.objects.filter(uid="101").exists()


def test_google_with_an_existing_email_is_not_linked_silently(mfa_user):
    client = Client()
    social_login(client, "202", mfa_user.email)
    assert client.get(ME).status_code == 401
    assert pending_flows(session(client)) != ["mfa_authenticate"]
    assert not SocialAccount.objects.filter(uid="202").exists()


def test_google_on_a_linked_account_still_asks_for_the_code(mfa_user):
    SocialAccount.objects.create(user=mfa_user, provider="dummy", uid="303")
    client = Client()
    social_login(client, "303", mfa_user.email)
    assert pending_flows(session(client)) == ["mfa_authenticate"]
    assert client.get(ME).status_code == 401
    assert (
        post(
            client, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)}
        ).status_code
        == 200
    )
    me = client.get(ME)
    assert me.status_code == 200
    assert me.json()["email"] == mfa_user.email
