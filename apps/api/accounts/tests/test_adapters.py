"""allauth adapters and stricter headless views (research R5, R6; spec FR-003, FR-005a).

Sign-up closed, TOTP cannot be switched off, wrong two-step codes throttled per account.
"""

from unittest import mock

import pytest
from allauth.mfa.models import Authenticator
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from django.test import Client, RequestFactory

from accounts.adapters import AccountAdapter, MFAAdapter, SocialAccountAdapter
from accounts.tests.flows import BROWSER, post, signed_in, start_login
from accounts.tests.totp import fresh_code

pytestmark = pytest.mark.django_db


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


def test_attempts_are_counted_before_the_code_is_checked(mfa_user):
    """Five guesses still in flight (counted, not yet answered) leave no room for a sixth:
    a check-then-record gap would let parallel guesses through."""
    client = start_login(mfa_user)
    adapter = MFAAdapter()
    request = RequestFactory().post("/")
    in_flight = [adapter.reserve_code_attempt(request, mfa_user) for _ in range(5)]
    assert all(usage is not None for usage in in_flight)
    assert adapter.reserve_code_attempt(request, mfa_user) is None
    response = post(client, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)})
    assert response.status_code == 429
    for usage in in_flight:  # they were right after all
        adapter.release_code_attempt(usage)
    assert (
        post(
            client, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)}
        ).status_code
        == 200
    )


def test_the_count_is_taken_while_the_code_is_checked(mfa_user):
    """During the check the attempt already uses a slot."""
    from allauth.headless.mfa.views import AuthenticateView

    client = start_login(mfa_user)
    seen: list[bool] = []
    original = AuthenticateView.handle_input

    def spy(self, data):
        adapter = MFAAdapter()
        probe = [adapter.reserve_code_attempt(self.request, mfa_user) for _ in range(5)]
        seen.append(probe[-1] is None)  # only 4 left: this attempt holds the 5th
        for usage in probe:
            adapter.release_code_attempt(usage)
        return original(self, data)

    with mock.patch.object(AuthenticateView, "handle_input", spy):
        post(client, "/auth/2fa/authenticate", {"code": "000000"})
    assert seen == [True]


def test_right_codes_give_their_slot_back(mfa_user):
    client = signed_in(mfa_user)  # one right code at sign-in
    for _ in range(4):
        assert post(client, "/auth/2fa/reauthenticate", {"code": "000000"}).status_code == 400
    # 4 wrong ones counted; the right sign-in code was not
    assert post(client, "/auth/2fa/reauthenticate", {"code": "000000"}).status_code == 400
    assert post(client, "/auth/2fa/reauthenticate", {"code": "000000"}).status_code == 429


# ── undecryptable secret (wrong MFA_ENCRYPTION_KEY): clear 503, user id only in the log ────


def test_undecryptable_secret_at_the_code_step_is_503(mfa_user, settings, caplog):
    from cryptography.fernet import Fernet

    client = start_login(mfa_user)
    stored = Authenticator.objects.get(user=mfa_user, type="totp").data["secret"]
    settings.MFA_ENCRYPTION_KEY = Fernet.generate_key().decode()
    response = post(client, "/auth/2fa/authenticate", {"code": fresh_code(mfa_user.totp_secret)})
    assert response.status_code == 503
    assert response.json()["errors"][0]["code"] == "mfa_unavailable"
    assert str(mfa_user.pk) in caplog.text
    assert stored not in caplog.text and mfa_user.totp_secret not in caplog.text
    assert mfa_user.email not in caplog.text
    assert client.get(f"{BROWSER}/auth/session").status_code == 401  # not signed in


def test_middleware_turns_an_undecryptable_secret_elsewhere_into_503(mfa_user, caplog):
    """Other allauth views (e.g. recovery codes after re-authentication) go through the
    middleware; anything else passes through untouched."""
    import json

    from accounts.adapters import MFASecretUnreadable
    from accounts.headless_views import MFASecretUnreadableMiddleware

    middleware = MFASecretUnreadableMiddleware(lambda request: None)
    request = RequestFactory().get(f"{BROWSER}/account/authenticators/recovery-codes")
    request.user = mfa_user
    response = middleware.process_exception(request, MFASecretUnreadable())
    assert response.status_code == 503
    assert json.loads(response.content)["errors"][0]["code"] == "mfa_unavailable"
    assert str(mfa_user.pk) in caplog.text
    assert middleware.process_exception(request, ValueError("other")) is None


# ── one email address per account ─────────────────────────────────────────────────────────


def test_a_second_email_address_cannot_be_added(mfa_user):
    from allauth.account.models import EmailAddress

    client = signed_in(mfa_user)
    response = post(client, "/account/email", {"email": "second@studio.test"})
    assert response.status_code == 400
    assert list(EmailAddress.objects.filter(user=mfa_user).values_list("email", flat=True)) == [
        mfa_user.email
    ]
