"""`GET /api/v1/me/` (contracts/api.md §3 `Me`; docs/13-api.md §7.1; spec FR-006, FR-003)."""

import pytest
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes

from accounts.tests.flows import ME

pytestmark = pytest.mark.django_db


def test_me_returns_exactly_the_contract_fields(mfa_user, api_client_for):
    response = api_client_for(mfa_user).get(ME)
    assert response.status_code == 200
    assert response.json() == {
        "id": str(mfa_user.id),
        "email": mfa_user.email,
        "display_name": mfa_user.display_name,
        "timezone": "Asia/Kolkata",
        "preferred_theme": "light",
        "editor_prefs": {
            "font": "literata",
            "font_size": 18,
            "line_height": 1.8,
            "page_width": "medium",
            "typewriter_scroll": False,
        },
        "mfa_enabled": True,
    }


def test_me_shows_saved_profile(user_factory, api_client_for):
    user = user_factory(
        display_name="देवकी",
        timezone="Europe/London",
        preferred_theme="sepia",
        editor_prefs={
            "font": "noto_serif_devanagari",
            "font_size": 22,
            "line_height": 2.0,
            "page_width": "wide",
            "typewriter_scroll": True,
        },
    )
    body = api_client_for(user).get(ME).json()
    assert body["display_name"] == "देवकी"
    assert body["timezone"] == "Europe/London"
    assert body["preferred_theme"] == "sepia"
    assert body["editor_prefs"]["font"] == "noto_serif_devanagari"
    assert body["editor_prefs"]["typewriter_scroll"] is True


def test_me_without_totp_says_mfa_disabled(user_factory, api_client_for):
    response = api_client_for(user_factory(), mfa=False).get(ME)
    assert response.status_code == 200
    assert response.json()["mfa_enabled"] is False


def test_recovery_codes_alone_do_not_count_as_mfa(user_factory, api_client_for):
    user = user_factory()
    RecoveryCodes.activate(user)
    assert api_client_for(user, mfa=False).get(ME).json()["mfa_enabled"] is False


def test_me_anonymous_is_401(api_client):
    response = api_client.get(ME)
    assert response.status_code == 401
    assert response.json()["type"] == "not_authenticated"
    assert response.headers["WWW-Authenticate"] == 'Session realm="api"'


def test_me_shows_only_the_caller(user_factory, api_client_for):
    me, other = user_factory(totp=True), user_factory(totp=True)
    body = api_client_for(me).get(ME).json()
    assert body["id"] == str(me.id)
    assert other.email not in str(body)
