"""`PATCH /api/v1/me/` (contracts/api.md §3 `Me`; data-model.md §2, Doc issue D8;
docs/domain/01-accounts-projects.md §1; spec US5, FR-003)."""

import pytest

from accounts.tests.flows import ME

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(mfa_user, api_client_for):
    return api_client_for(mfa_user)


def patch(client, body):
    return client.patch(ME, body, format="json")


def fields_of(response):
    assert response.status_code == 400, response.content
    body = response.json()
    assert (body["type"], body["code"]) == ("validation_error", "invalid")
    return list(body["fields"])


def test_patch_returns_the_full_me(client, mfa_user):
    response = patch(client, {"display_name": "  देवकी  "})
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "id",
        "email",
        "display_name",
        "timezone",
        "preferred_theme",
        "editor_prefs",
        "mfa_enabled",
    }
    assert body["display_name"] == "देवकी"
    mfa_user.refresh_from_db()
    assert mfa_user.display_name == "देवकी"


@pytest.mark.parametrize("name", ["", "   ", "x" * 101, None])
def test_bad_display_name(client, name):
    assert fields_of(patch(client, {"display_name": name})) == ["display_name"]


def test_display_name_of_100_is_fine(client):
    assert patch(client, {"display_name": "x" * 100}).status_code == 200


@pytest.mark.parametrize("zone", ["Mars/Olympus", "", " Asia/Kolkata", "asia/kolkata", 5])
def test_bad_timezone(client, mfa_user, zone):
    assert fields_of(patch(client, {"timezone": zone})) == ["timezone"]
    mfa_user.refresh_from_db()
    assert mfa_user.timezone == "Asia/Kolkata"


@pytest.mark.parametrize("zone", ["Asia/Kolkata", "Europe/London", "UTC"])
def test_good_timezone(client, zone):
    assert patch(client, {"timezone": zone}).json()["timezone"] == zone


def test_theme_follows_the_user(client, mfa_user, api_client_for):
    assert patch(client, {"preferred_theme": "sepia"}).json()["preferred_theme"] == "sepia"
    other_browser = api_client_for(mfa_user)
    assert other_browser.get(ME).json()["preferred_theme"] == "sepia"


def test_bad_theme(client):
    assert fields_of(patch(client, {"preferred_theme": "neon"})) == ["preferred_theme"]


def test_editor_prefs_are_merged(client, mfa_user):
    response = patch(client, {"editor_prefs": {"font_size": 22}})
    assert response.json()["editor_prefs"] == {
        "font": "literata",
        "font_size": 22,
        "line_height": 1.8,
        "page_width": "medium",
        "typewriter_scroll": False,
    }
    response = patch(
        client, {"editor_prefs": {"font": "noto_serif_devanagari", "typewriter_scroll": True}}
    )
    prefs = response.json()["editor_prefs"]
    assert (prefs["font"], prefs["font_size"], prefs["typewriter_scroll"]) == (
        "noto_serif_devanagari",
        22,
        True,
    )
    mfa_user.refresh_from_db()
    assert mfa_user.editor_prefs == prefs


@pytest.mark.parametrize(
    ("prefs", "field"),
    [
        ({"font_size": 40}, "editor_prefs.font_size"),
        ({"font_size": 13}, "editor_prefs.font_size"),
        ({"line_height": 2.5}, "editor_prefs.line_height"),
        ({"font": "comic_sans"}, "editor_prefs.font"),
        ({"page_width": "huge"}, "editor_prefs.page_width"),
        ({"colour": "red"}, "editor_prefs.colour"),
        ("big", "editor_prefs"),
    ],
)
def test_bad_editor_prefs(client, mfa_user, prefs, field):
    assert fields_of(patch(client, {"editor_prefs": prefs})) == [field]
    mfa_user.refresh_from_db()
    assert mfa_user.editor_prefs["font_size"] == 18


def test_font_size_18_is_accepted(client):
    assert patch(client, {"editor_prefs": {"font_size": 18}}).status_code == 200


def test_one_bad_field_changes_nothing(client, mfa_user):
    response = patch(client, {"display_name": "New", "timezone": "Mars/Olympus"})
    assert response.status_code == 400
    mfa_user.refresh_from_db()
    assert mfa_user.display_name != "New"


def test_email_and_mfa_enabled_are_read_only(client, mfa_user):
    response = patch(client, {"email": "other@studio.test", "mfa_enabled": False, "is_staff": True})
    assert response.status_code == 200
    body = response.json()
    assert (body["email"], body["mfa_enabled"]) == (mfa_user.email, True)
    mfa_user.refresh_from_db()
    assert mfa_user.email != "other@studio.test" and not mfa_user.is_staff


def test_without_two_step_patch_is_403_but_get_works(user_factory, api_client_for):
    client = api_client_for(user_factory(), mfa=False)
    response = patch(client, {"preferred_theme": "dark"})
    assert (response.status_code, response.json()["code"]) == (403, "mfa_setup_required")
    assert client.get(ME).json()["preferred_theme"] == "light"


def test_anonymous_patch_is_401(api_client):
    response = patch(api_client, {"preferred_theme": "dark"})
    assert (response.status_code, response.json()["code"]) == (401, "not_authenticated")


def test_non_object_body_is_400(client):
    response = client.patch(ME, ["x"], format="json")
    assert response.status_code == 400
