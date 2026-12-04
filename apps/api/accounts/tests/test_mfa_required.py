"""Two-step sign-in is required for every account (spec FR-003; Clarification Q1; research R5).

Until a user has TOTP, every `/api/v1/` endpoint except `GET /me/` and `health/` answers 403
`mfa_setup_required`; after setup through allauth's endpoints the API opens; TOTP cannot be
turned off again.
"""

import pyotp
import pytest
from allauth.mfa.models import Authenticator
from django.test import Client
from django.urls import URLPattern, URLResolver, get_resolver

from accounts.tests.flows import BROWSER, ME, login, post
from core.permissions import SignedInWithMFA

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("test_model_tables"),
    pytest.mark.urls("core.tests.urls"),  # real routes + a test project API (`notes`)
]
TOTP_URL = f"{BROWSER}/account/authenticators/totp"
# The only /api/v1/ endpoints a user without two-step may call (spec FR-003)
MFA_EXEMPT = {"health_retrieve": "core.views.HealthView", "me_retrieve": "accounts.views.MeView"}


def notes_url(project_id):
    return f"/api/v1/projects/{project_id}/notes/"


@pytest.fixture
def fresh(user_factory):
    """A user without an authenticator, signed in with the password only (a real session)."""
    user = user_factory()
    client = Client()
    response = login(client, user.email, user.raw_password)
    assert response.status_code == 200  # no code step: nothing to ask for yet
    return user, client


@pytest.fixture
def project_of(project_factory):
    def make(user):
        return project_factory(owner=user, title="Aryavarta")

    return make


def reauthenticate(client, user):
    """allauth ≥ 65.20.1: a fresh sign-in does not count; changing two-step needs the password
    again (MFA_REAUTHENTICATION_REQUIRED, default on). Valid for 5 minutes."""
    response = post(client, "/auth/reauthenticate", {"password": user.raw_password})
    assert response.status_code == 200, response.content


def set_up_totp(client, user) -> str:
    """What the setup screen does: confirm the password, read the offered secret, confirm with a
    code."""
    reauthenticate(client, user)
    offer = client.get(TOTP_URL)
    assert offer.status_code == 404  # no authenticator yet; allauth offers a secret
    secret = offer.json()["meta"]["secret"]
    response = post(client, "/account/authenticators/totp", {"code": pyotp.TOTP(secret).now()})
    assert response.status_code == 200, response.content
    return secret


def test_without_totp_me_answers_and_says_setup_is_needed(fresh):
    user, client = fresh
    response = client.get(ME)
    assert response.status_code == 200
    assert response.json()["email"] == user.email
    assert response.json()["mfa_enabled"] is False


def test_without_totp_project_api_is_mfa_setup_required(fresh, project_of):
    user, client = fresh
    project = project_of(user)  # even the owner of the universe
    response = client.get(notes_url(project.id))
    assert response.status_code == 403
    assert response.json() == {
        "type": "permission_denied",
        "code": "mfa_setup_required",
        "detail": "Set up two-step sign-in to continue.",
        "fields": {},
    }
    write = client.post(notes_url(project.id), {"title": "x"}, content_type="application/json")
    assert write.status_code == 403
    assert write.json()["code"] == "mfa_setup_required"


def test_after_totp_setup_the_api_opens(fresh, project_of):
    user, client = fresh
    project = project_of(user)
    set_up_totp(client, user)
    assert Authenticator.objects.filter(user=user, type=Authenticator.Type.TOTP).exists()
    # recovery codes come with the first authenticator (shown once on the setup screen)
    assert Authenticator.objects.filter(user=user, type=Authenticator.Type.RECOVERY_CODES).exists()
    assert client.get(ME).json()["mfa_enabled"] is True
    assert client.get(notes_url(project.id)).status_code == 200


def test_totp_cannot_be_turned_off_after_setup(fresh, project_of):
    user, client = fresh
    project = project_of(user)
    set_up_totp(client, user)
    response = client.delete(TOTP_URL)
    assert response.status_code == 403
    assert response.json()["errors"][0]["code"] == "cannot_delete_authenticator"
    assert client.get(ME).json()["mfa_enabled"] is True
    assert client.get(notes_url(project.id)).status_code == 200


def test_setup_needs_the_password_again(fresh):
    """The web setup screen must ask for the password (POST /auth/reauthenticate) before it
    activates TOTP; without it allauth answers 401 with the `reauthenticate` flow."""
    user, client = fresh
    secret = client.get(TOTP_URL).json()["meta"]["secret"]
    response = post(client, "/account/authenticators/totp", {"code": pyotp.TOTP(secret).now()})
    assert response.status_code == 401
    flows = [f["id"] for f in response.json()["data"]["flows"]]
    assert "reauthenticate" in flows
    assert response.json()["meta"]["is_authenticated"] is True
    assert not Authenticator.objects.filter(user=user).exists()


def test_recovery_codes_can_be_read_right_after_setup(fresh):
    """Step 2 of the setup screen lists the codes; the same password confirmation covers it."""
    user, client = fresh
    set_up_totp(client, user)
    response = client.get(f"{BROWSER}/account/authenticators/recovery-codes")
    assert response.status_code == 200
    assert len(response.json()["data"]["unused_codes"]) == 10


def test_wrong_setup_code_does_not_activate(fresh):
    user, client = fresh
    reauthenticate(client, user)
    client.get(TOTP_URL)
    response = post(client, "/account/authenticators/totp", {"code": "000000"})
    assert response.status_code == 400
    assert not Authenticator.objects.filter(user=user).exists()
    assert client.get(ME).json()["mfa_enabled"] is False


def test_next_sign_in_asks_for_the_code(fresh):
    user, client = fresh
    secret = set_up_totp(client, user)
    assert secret
    response = login(Client(), user.email, user.raw_password)
    assert response.status_code == 401
    pending = [f["id"] for f in response.json()["data"]["flows"] if f.get("is_pending")]
    assert pending == ["mfa_authenticate"]


# ── every /api/v1/ view enforces it, now and in later slices ──────────────────────────────


def api_views():
    """(dotted view class, url) for every route under /api/v1/ in the real URLconf."""
    found = []

    def walk(patterns, prefix):
        for pattern in patterns:
            if isinstance(pattern, URLResolver):
                walk(pattern.url_patterns, prefix + str(pattern.pattern))
            elif isinstance(pattern, URLPattern):
                callback = pattern.callback
                cls = getattr(callback, "cls", None) or getattr(callback, "view_class", None)
                if cls is not None:
                    found.append(
                        (f"{cls.__module__}.{cls.__qualname__}", prefix + str(pattern.pattern), cls)
                    )

    walk(get_resolver("config.urls").url_patterns, "")
    return [(name, url, cls) for name, url, cls in found if url.startswith("api/v1/")]


def test_every_api_view_requires_two_step_except_health_and_me():
    views = api_views()
    names = {name for name, _, _ in views}
    assert set(MFA_EXEMPT.values()) <= names
    for name, url, cls in views:
        if name in MFA_EXEMPT.values():
            continue
        assert SignedInWithMFA in cls.permission_classes, f"{url} ({name}) skips two-step"


def test_me_is_open_to_signed_in_users_only(api_client):
    response = api_client.get(ME)
    assert response.status_code == 401
    assert response.json()["code"] == "not_authenticated"
