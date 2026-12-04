"""`/api/v1/projects/` list, create, by-slug, detail (docs/13-api.md §1-§2, §7.1;
contracts/api.md §1, §3-§4; spec US2, SC-004, FR-027a, D4, D5; research R15)."""

import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from projects.models import Project, ProjectMember
from projects.services import create_project

pytestmark = pytest.mark.django_db

URL = "/api/v1/projects/"
NOT_FOUND = {"type": "not_found", "code": "not_found", "detail": "Not found.", "fields": {}}
LIST_ITEM_KEYS = {
    "id",
    "slug",
    "title",
    "subtitle",
    "genres",
    "enabled_modules",
    "default_language",
    "archived_at",
    "deleted_at",
    "purge_after",
    "my_role",
    "created_at",
    "updated_at",
    "revision",
}
DETAIL_KEYS = LIST_ITEM_KEYS | {"description_json", "description_text", "settings", "owner"}


def detail_url(project_id):
    return f"{URL}{project_id}/"


def slug_url(slug):
    return f"{URL}by-slug/{slug}/"


def trash(project, when=None):
    Project.all_objects.filter(pk=project.pk).update(deleted_at=when or timezone.now())


def archive(project):
    Project.all_objects.filter(pk=project.pk).update(archived_at=timezone.now())


def titles(response):
    return [row["title"] for row in response.json()["results"]]


@pytest.fixture
def owner(mfa_user):
    return mfa_user


@pytest.fixture
def client(owner, api_client_for):
    return api_client_for(owner)


# ── create ────────────────────────────────────────────────────────────────────────────────


def test_create_returns_201_detail_with_owner_role(client, owner):
    response = client.post(URL, {"title": "Aryavarta"}, format="json")
    assert response.status_code == 201
    body = response.json()
    assert set(body) == DETAIL_KEYS
    assert body["slug"] == "aryavarta"
    assert body["my_role"] == "owner"
    assert body["owner"] == {"id": str(owner.pk), "display_name": owner.display_name}
    assert body["enabled_modules"] == ["novel"]
    assert body["default_language"] == "en"
    assert body["description_json"] == {"type": "doc", "content": []}
    assert body["settings"] == {
        "word_count_mode": "unicode_words",
        "trash_days": 30,
        "continuity": {"state_continuity_gap_minutes": 120},
    }
    assert body["purge_after"] is None and body["revision"] == 1
    project = Project.objects.get(pk=body["id"])
    assert list(ProjectMember.objects.filter(project=project).values_list("user", "role")) == [
        (owner.pk, "owner")
    ]


def test_create_with_all_fields(client):
    body = {
        "title": "Aryavarta",
        "subtitle": "The Brass Compass Cycle",
        "genres": ["Fantasy", "fantasy", "Mystery"],
        "default_language": "en-IN",
        "enabled_modules": ["novel", "comic"],
    }
    response = client.post(URL, body, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["genres"] == ["fantasy", "mystery"]
    assert (data["subtitle"], data["default_language"]) == ("The Brass Compass Cycle", "en-IN")
    assert data["enabled_modules"] == ["novel", "comic"]


def test_second_aryavarta_gets_suffix(client):
    client.post(URL, {"title": "Aryavarta"}, format="json")
    assert client.post(URL, {"title": "Aryavarta"}, format="json").json()["slug"] == "aryavarta-2"


def test_devanagari_title_gets_universe_slug(client):
    response = client.post(URL, {"title": "आर्यावर्त"}, format="json")
    assert (response.json()["title"], response.json()["slug"]) == ("आर्यावर्त", "universe")


def test_client_id_is_used(client):
    project_id = str(uuid.uuid4())
    response = client.post(URL, {"id": project_id, "title": "Aryavarta"}, format="json")
    assert (response.status_code, response.json()["id"]) == (201, project_id)


def test_same_id_same_content_returns_200_and_one_universe(client, owner):
    body = {"id": str(uuid.uuid4()), "title": "Aryavarta", "genres": ["Fantasy"]}
    first = client.post(URL, body, format="json")
    again = client.post(URL, body, format="json")
    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json() == first.json()
    assert Project.all_objects.filter(owner=owner).count() == 1


def test_same_id_after_trimming_and_normalising_is_still_the_same(client):
    project_id = str(uuid.uuid4())
    client.post(URL, {"id": project_id, "title": "Aryavarta", "genres": ["fantasy"]}, format="json")
    again = client.post(
        URL, {"id": project_id, "title": " Aryavarta ", "genres": ["Fantasy "]}, format="json"
    )
    assert again.status_code == 200


def test_same_id_other_content_is_409_id_conflict(client):
    project_id = str(uuid.uuid4())
    client.post(URL, {"id": project_id, "title": "Aryavarta"}, format="json")
    response = client.post(URL, {"id": project_id, "title": "Other"}, format="json")
    assert response.status_code == 409
    assert response.json() == {
        "type": "domain_error",
        "code": "id_conflict",
        "detail": "This id is already used for something else.",
        "fields": {"id": ["This id is already used for something else."]},
    }


def test_id_of_someone_elses_universe_is_409_and_reveals_nothing(client, project_factory):
    theirs = project_factory(title="Secret Garden")
    response = client.post(URL, {"id": str(theirs.id), "title": "Secret Garden"}, format="json")
    assert response.status_code == 409
    assert response.json()["code"] == "id_conflict"
    assert "Secret Garden" not in response.content.decode()


def test_id_of_a_universe_where_i_am_only_a_member_is_409(owner, client, project_factory, member):
    shared = project_factory(title="Shared")
    member(shared, "editor", user=owner)
    response = client.post(URL, {"id": str(shared.id), "title": "Shared"}, format="json")
    assert response.status_code == 409


def test_id_of_my_trashed_universe_is_409(client, owner):
    project = create_project(owner=owner, title="Aryavarta")
    trash(project)
    response = client.post(URL, {"id": str(project.id), "title": "Aryavarta"}, format="json")
    assert response.status_code == 409


def test_film_is_422_module_not_available(client):
    response = client.post(URL, {"title": "A", "enabled_modules": ["film"]}, format="json")
    assert response.status_code == 422
    body = response.json()
    assert (body["type"], body["code"]) == ("domain_error", "module_not_available")
    assert list(body["fields"]) == ["enabled_modules"]
    assert not Project.all_objects.exists()


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "title"),
        ({"title": ""}, "title"),
        ({"title": "   "}, "title"),
        ({"title": "x" * 301}, "title"),
        ({"title": "A", "enabled_modules": []}, "enabled_modules"),
        ({"title": "A", "enabled_modules": ["poetry"]}, "enabled_modules"),
        ({"title": "A", "enabled_modules": ["novel", "novel"]}, "enabled_modules"),
        ({"title": "A", "genres": ["x" * 41]}, "genres"),
        ({"title": "A", "genres": [f"g{i}" for i in range(31)]}, "genres"),
        ({"title": "A", "default_language": "english"}, "default_language"),
        ({"title": "A", "id": "not-a-uuid"}, "id"),
    ],
)
def test_bad_input_is_400_with_the_field(client, body, field):
    response = client.post(URL, body, format="json")
    assert response.status_code == 400
    data = response.json()
    assert (data["type"], data["code"]) == ("validation_error", "invalid")
    assert list(data["fields"]) == [field]
    assert all(isinstance(m, str) for m in data["fields"][field])
    assert not Project.all_objects.exists()


def test_anonymous_create_and_list_are_401(api_client):
    assert api_client.post(URL, {"title": "A"}, format="json").status_code == 401
    response = api_client.get(URL)
    assert (response.status_code, response.json()["code"]) == (401, "not_authenticated")


def test_without_two_step_is_403_mfa_setup_required(api_client_for, user_factory):
    client = api_client_for(user_factory(), mfa=False)
    for response in (client.get(URL), client.post(URL, {"title": "A"}, format="json")):
        assert (response.status_code, response.json()["code"]) == (403, "mfa_setup_required")
    assert not Project.all_objects.exists()


# ── list ──────────────────────────────────────────────────────────────────────────────────


def test_list_rows_are_list_items_without_long_text(client, owner):
    create_project(owner=owner, title="Aryavarta")
    response = client.get(URL)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"results", "next", "previous"}
    (row,) = body["results"]
    assert set(row) == LIST_ITEM_KEYS
    assert "description_json" not in response.content.decode()
    assert row["my_role"] == "owner" and row["purge_after"] is None


def test_list_shows_only_my_memberships_with_my_role(owner, client, project_factory, member):
    mine = create_project(owner=owner, title="Mine")
    shared = project_factory(title="Shared")
    member(shared, "illustrator", user=owner)
    project_factory(title="Not mine")
    rows = {r["title"]: r["my_role"] for r in client.get(URL).json()["results"]}
    assert rows == {"Mine": "owner", "Shared": "illustrator"}
    assert mine.title in rows


def test_default_list_hides_archived_and_trashed(owner, client):
    create_project(owner=owner, title="Active")
    archive(create_project(owner=owner, title="Archived"))
    trash(create_project(owner=owner, title="Trashed"))
    assert titles(client.get(URL)) == ["Active"]
    assert titles(client.get(URL, {"archived": "false"})) == ["Active"]


def test_archived_true_lists_archived_only(owner, client):
    create_project(owner=owner, title="Active")
    archive(create_project(owner=owner, title="Archived"))
    both = create_project(owner=owner, title="Archived then trashed")
    archive(both)
    trash(both)
    assert titles(client.get(URL, {"archived": "true"})) == ["Archived"]


def test_trashed_true_lists_owned_trashed_with_purge_after(owner, client, project_factory, member):
    create_project(owner=owner, title="Active")
    deleted_at = timezone.now() - timedelta(days=2)
    trashed = create_project(owner=owner, title="Trashed")
    trash(trashed, deleted_at)
    archived_trashed = create_project(owner=owner, title="Archived, trashed")
    archive(archived_trashed)
    trash(archived_trashed)
    theirs = project_factory(title="Theirs, trashed")  # I am an editor there
    member(theirs, "editor", user=owner)
    trash(theirs)

    response = client.get(URL, {"trashed": "true", "archived": "false"})
    rows = {r["title"]: r for r in response.json()["results"]}
    assert set(rows) == {"Trashed", "Archived, trashed"}
    row = rows["Trashed"]
    assert row["my_role"] == "owner"
    expected = deleted_at + timedelta(days=30)
    assert row["purge_after"] == expected.isoformat().replace("+00:00", "Z")
    assert row["deleted_at"] == deleted_at.isoformat().replace("+00:00", "Z")


def test_q_filters_titles_ignoring_case(owner, client):
    for title in ("Aryavarta", "Tales of Aryavarta", "Night at Port Samudra", "आर्यावर्त"):
        create_project(owner=owner, title=title)
    assert sorted(titles(client.get(URL, {"q": "aryaVARTA"}))) == [
        "Aryavarta",
        "Tales of Aryavarta",
    ]
    assert titles(client.get(URL, {"q": "आर्या"})) == ["आर्यावर्त"]
    assert titles(client.get(URL, {"q": "nothing like it"})) == []
    assert len(titles(client.get(URL, {"q": "  "}))) == 4


def test_q_works_with_archived_and_trashed(owner, client):
    archive(create_project(owner=owner, title="Old Aryavarta"))
    trash(create_project(owner=owner, title="Lost Aryavarta"))
    create_project(owner=owner, title="Old Samudra")
    assert titles(client.get(URL, {"q": "aryavarta", "archived": "true"})) == ["Old Aryavarta"]
    assert titles(client.get(URL, {"q": "aryavarta", "trashed": "true"})) == ["Lost Aryavarta"]


def _three(owner):
    projects = [create_project(owner=owner, title=t) for t in ("Beta", "Alpha", "Gamma")]
    base = timezone.now()  # updated_at: Beta oldest, Gamma newest
    for minutes, project in zip((3, 2, 1), projects, strict=True):
        Project.all_objects.filter(pk=project.pk).update(
            updated_at=base - timedelta(minutes=minutes)
        )


NEWEST_FIRST = ["Gamma", "Alpha", "Beta"]


@pytest.mark.parametrize(
    ("ordering", "expected"),
    [
        (None, NEWEST_FIRST),
        ("-updated_at", NEWEST_FIRST),
        ("updated_at", ["Beta", "Alpha", "Gamma"]),
        ("title", ["Alpha", "Beta", "Gamma"]),
        ("-title", ["Gamma", "Beta", "Alpha"]),
        ("slug", NEWEST_FIRST),  # not in the allow-list → default
        ("owner__email", NEWEST_FIRST),  # not in the allow-list → default
    ],
)
def test_ordering_allow_list(owner, client, ordering, expected):
    _three(owner)
    response = client.get(URL, {"ordering": ordering} if ordering else {})
    assert response.status_code == 200
    assert titles(response) == expected


def test_cursor_pagination_walks_all_rows(owner, client):
    for i in range(5):
        create_project(owner=owner, title=f"Universe {i}")
    first = client.get(URL, {"limit": 2}).json()
    assert len(first["results"]) == 2 and first["previous"] is None and first["next"]
    seen = [r["id"] for r in first["results"]]
    cursor = first["next"]
    while cursor:
        page = client.get(URL, {"limit": 2, "cursor": cursor}).json()
        seen += [r["id"] for r in page["results"]]
        cursor = page["next"]
    assert len(seen) == len(set(seen)) == 5


def test_cursor_pagination_with_title_ordering(owner, client):
    for title in ("Delta", "Alpha", "Charlie", "Bravo", "Echo"):
        create_project(owner=owner, title=title)
    first = client.get(URL, {"limit": 2, "ordering": "title"}).json()
    second = client.get(URL, {"limit": 2, "ordering": "title", "cursor": first["next"]}).json()
    third = client.get(URL, {"limit": 2, "ordering": "title", "cursor": second["next"]}).json()
    assert [r["title"] for r in first["results"] + second["results"] + third["results"]] == [
        "Alpha",
        "Bravo",
        "Charlie",
        "Delta",
        "Echo",
    ]
    assert third["next"] is None


def test_limit_is_capped_at_200_and_defaults_to_50(owner, client):
    for i in range(51):
        create_project(owner=owner, title=f"U{i}")
    assert len(client.get(URL).json()["results"]) == 50
    assert len(client.get(URL, {"limit": 500}).json()["results"]) == 51


def test_list_query_count_is_bounded(owner, client, django_assert_max_num_queries):
    """SC-004: 50 universes in ≤ 6 queries (no N+1 for `my_role` or `owner`)."""
    for i in range(50):
        create_project(owner=owner, title=f"Universe {i}")
    with django_assert_max_num_queries(6):
        response = client.get(URL)
    assert len(response.json()["results"]) == 50


def test_unknown_params_are_ignored(owner, client):
    create_project(owner=owner, title="Aryavarta")
    assert titles(client.get(URL, {"colour": "blue", "archived": "maybe"})) == ["Aryavarta"]


# ── detail ────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("role", ["owner", "editor", "illustrator", "reader"])
def test_every_role_reads_the_detail(project_factory, member, api_client_for, role):
    project = project_factory(title="Aryavarta")
    response = api_client_for(member(project, role)).get(detail_url(project.id))
    assert response.status_code == 200
    body = response.json()
    assert set(body) == DETAIL_KEYS
    assert body["my_role"] == role
    assert body["owner"] == {
        "id": str(project.owner.pk),
        "display_name": project.owner.display_name,
    }


def test_archived_detail_is_readable(owner, client):
    project = create_project(owner=owner, title="Aryavarta")
    archive(project)
    response = client.get(detail_url(project.id))
    assert response.status_code == 200 and response.json()["archived_at"] is not None


def test_detail_not_found_is_identical_for_missing_stranger_and_trashed(
    owner, client, project_factory, api_client_for, mfa_user
):
    theirs = project_factory()
    trashed = create_project(owner=owner, title="Trashed")
    trash(trashed)
    responses = [
        client.get(detail_url(uuid.uuid4())),
        client.get(detail_url(theirs.id)),
        client.get(detail_url(trashed.id)),
    ]
    assert [r.status_code for r in responses] == [404, 404, 404]
    assert all(r.json() == NOT_FOUND for r in responses)


def test_detail_anonymous_is_401(api_client, project_factory):
    response = api_client.get(detail_url(project_factory().id))
    assert (response.status_code, response.json()["code"]) == (401, "not_authenticated")


def test_detail_query_count(owner, client, django_assert_max_num_queries):
    project = create_project(owner=owner, title="Aryavarta")
    with django_assert_max_num_queries(6):
        assert client.get(detail_url(project.id)).status_code == 200


# ── by-slug ───────────────────────────────────────────────────────────────────────────────


def test_by_slug_returns_the_detail(owner, client):
    project = create_project(owner=owner, title="Aryavarta")
    response = client.get(slug_url("aryavarta"))
    assert response.status_code == 200
    body = response.json()
    assert set(body) == DETAIL_KEYS
    assert (body["id"], body["my_role"]) == (str(project.id), "owner")


def test_by_slug_finds_archived(owner, client):
    archive(create_project(owner=owner, title="Aryavarta"))
    assert client.get(slug_url("aryavarta")).status_code == 200


def test_by_slug_prefers_the_universe_i_own(owner, client, project_factory, member):
    theirs = project_factory(title="Aryavarta")  # their slug is also "aryavarta"
    member(theirs, "editor", user=owner)
    assert client.get(slug_url("aryavarta")).json()["id"] == str(theirs.id)  # only match
    mine = create_project(owner=owner, title="Aryavarta")
    assert mine.slug == "aryavarta"
    body = client.get(slug_url("aryavarta")).json()
    assert (body["id"], body["my_role"]) == (str(mine.id), "owner")


def test_by_slug_member_role_is_reported(project_factory, member, api_client_for):
    project = project_factory(title="Aryavarta")
    reader = member(project, "reader")
    body = api_client_for(reader).get(slug_url(project.slug)).json()
    assert body["my_role"] == "reader"


def test_by_slug_not_found_is_identical_for_stranger_trashed_and_missing(
    owner, client, project_factory
):
    theirs = project_factory(title="Their World")
    trashed = create_project(owner=owner, title="Old World")
    trash(trashed)
    responses = [
        client.get(slug_url(theirs.slug)),
        client.get(slug_url("old-world")),
        client.get(slug_url("no-such-universe")),
        client.get(slug_url("UPPER_case")),
    ]
    assert [r.status_code for r in responses] == [404, 404, 404, 404]
    assert all(r.json() == NOT_FOUND for r in responses)


def test_by_slug_trashed_mine_does_not_fall_back_to_theirs_unless_member(
    owner, client, project_factory
):
    """My trashed "aryavarta" is hidden; someone else's "aryavarta" stays invisible too."""
    project_factory(title="Aryavarta")
    trash(create_project(owner=owner, title="Aryavarta"))
    assert client.get(slug_url("aryavarta")).json() == NOT_FOUND


def test_by_slug_anonymous_is_401(api_client):
    assert api_client.get(slug_url("aryavarta")).status_code == 401
