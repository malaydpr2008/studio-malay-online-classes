"""ProjectScopedViewSet + IdempotentCreateMixin (docs/13-api.md §1, §6; research R14, R15)."""

import uuid

import pytest
from django.utils import timezone

from core.tests.factories import ScopedNoteFactory
from core.tests.models import ScopedNote

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.usefixtures("test_model_tables"),
    pytest.mark.urls("core.tests.urls"),
]

NOT_FOUND = {"type": "not_found", "code": "not_found", "detail": "Not found.", "fields": {}}


def notes_url(project_id, suffix=""):
    return f"/api/v1/projects/{project_id}/notes/{suffix}"


@pytest.fixture
def project(project_factory):
    return project_factory(title="Aryavarta")


def as_role(project, role, member, api_client_for):
    return api_client_for(member(project, role))


def test_anonymous_gets_401(api_client, project):
    response = api_client.get(notes_url(project.id))
    assert response.status_code == 401
    assert response.json()["code"] == "not_authenticated"


def test_member_without_totp_gets_mfa_setup_required(project, api_client_for, user_factory):
    from projects.services import add_member

    user = user_factory()
    add_member(project=project, user=user, role="editor")
    response = api_client_for(user, mfa=False).get(notes_url(project.id))
    assert response.status_code == 403
    assert response.json()["code"] == "mfa_setup_required"


def test_not_found_is_identical_for_non_member_missing_and_trashed(
    project, project_factory, api_client_for, mfa_user
):
    stranger = api_client_for(mfa_user)
    owner = api_client_for(project.owner)
    trashed = project_factory(owner=project.owner)
    type(trashed).all_objects.filter(pk=trashed.pk).update(deleted_at=timezone.now())
    responses = [
        stranger.get(notes_url(project.id)),
        stranger.get(notes_url(uuid.uuid4())),
        owner.get(notes_url(trashed.id)),
        stranger.post(notes_url(project.id), {"title": "x"}, format="json"),
    ]
    assert [r.status_code for r in responses] == [404, 404, 404, 404]
    assert all(r.json() == NOT_FOUND for r in responses)


def test_list_is_filtered_by_the_project(project, project_factory, api_client_for, member):
    mine = ScopedNoteFactory.create(project=project, title="mine")
    ScopedNoteFactory.create(project=project_factory(), title="other universe")
    response = as_role(project, "reader", member, api_client_for).get(notes_url(project.id))
    assert response.status_code == 200
    assert [n["id"] for n in response.json()["results"]] == [str(mine.id)]


def test_object_of_another_project_is_404(project, project_factory, api_client_for):
    elsewhere = ScopedNoteFactory.create(project=project_factory(owner=project.owner))
    client = api_client_for(project.owner)
    assert client.get(notes_url(project.id, f"{elsewhere.id}/")).json() == NOT_FOUND


@pytest.mark.parametrize(
    ("role", "status"), [("owner", 201), ("editor", 201), ("illustrator", 403), ("reader", 403)]
)
def test_create_follows_the_role_table(project, member, api_client_for, role, status):
    client = as_role(project, role, member, api_client_for)
    response = client.post(notes_url(project.id), {"title": "Beat"}, format="json")
    assert response.status_code == status
    if status == 403:
        assert response.json()["code"] == "permission_denied"


@pytest.mark.parametrize(
    ("role", "status"), [("owner", 204), ("editor", 204), ("illustrator", 403), ("reader", 403)]
)
def test_destroy_follows_the_role_table(project, member, api_client_for, role, status):
    note = ScopedNoteFactory.create(project=project)
    client = as_role(project, role, member, api_client_for)
    assert client.delete(notes_url(project.id, f"{note.id}/")).status_code == status


@pytest.mark.parametrize(("role", "status"), [("owner", 200), ("editor", 403)])
def test_named_action_uses_its_declared_letter(project, member, api_client_for, role, status):
    client = as_role(project, role, member, api_client_for)
    assert client.post(notes_url(project.id, "special/")).status_code == status


@pytest.mark.parametrize(("role", "status"), [("illustrator", 200), ("reader", 404)])
def test_none_rule_hides_the_resource(project, member, api_client_for, role, status):
    client = as_role(project, role, member, api_client_for)
    response = client.get(f"/api/v1/projects/{project.id}/secret-notes/")
    assert response.status_code == status
    if status == 404:
        assert response.json() == NOT_FOUND


# ── archived universe: server-side lock (Clarification Q3) ────────────────────────────────


@pytest.fixture
def archived(project):
    type(project).all_objects.filter(pk=project.pk).update(archived_at=timezone.now())
    return project


def test_archived_refuses_writes_with_409(archived, api_client_for):
    note = ScopedNoteFactory.create(project=archived)
    client = api_client_for(archived.owner)
    responses = [
        client.post(notes_url(archived.id), {"title": "x"}, format="json"),
        client.patch(
            notes_url(archived.id, f"{note.id}/"), {"title": "y", "revision": 1}, format="json"
        ),
        client.delete(notes_url(archived.id, f"{note.id}/")),
    ]
    assert [r.status_code for r in responses] == [409, 409, 409]
    assert {r.json()["code"] for r in responses} == {"project_archived"}
    assert responses[0].json()["type"] == "domain_error"


def test_archived_still_allows_reads_and_opted_in_actions(archived, api_client_for):
    client = api_client_for(archived.owner)
    assert client.get(notes_url(archived.id)).status_code == 200
    assert client.post(notes_url(archived.id, "ping/")).status_code == 200


def test_archived_reader_still_gets_403_first(archived, member, api_client_for):
    client = as_role(archived, "reader", member, api_client_for)
    assert client.post(notes_url(archived.id), {"title": "x"}, format="json").status_code == 403


# ── revision through the scoped view ──────────────────────────────────────────────────────


def test_patch_without_revision_is_400_revision_required(project, api_client_for):
    note = ScopedNoteFactory.create(project=project)
    response = api_client_for(project.owner).patch(
        notes_url(project.id, f"{note.id}/"), {"title": "y"}, format="json"
    )
    assert response.status_code == 400
    assert response.json()["code"] == "revision_required"


def test_patch_with_stale_revision_is_409_with_current(project, api_client_for):
    note = ScopedNoteFactory.create(project=project, title="theirs", revision=2)
    response = api_client_for(project.owner).patch(
        notes_url(project.id, f"{note.id}/"), {"title": "mine", "revision": 1}, format="json"
    )
    assert response.status_code == 409
    assert response.json()["current"] == {"id": str(note.id), "title": "theirs", "revision": 2}


# ── idempotent create by client id (research R15) ─────────────────────────────────────────


def test_same_id_same_content_returns_200_and_one_row(project, api_client_for):
    client = api_client_for(project.owner)
    body = {"id": str(uuid.uuid4()), "title": "Beat"}
    first = client.post(notes_url(project.id), body, format="json")
    again = client.post(notes_url(project.id), body, format="json")
    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json() == first.json()
    assert ScopedNote.objects.filter(project=project).count() == 1


def test_same_id_other_content_is_409_id_conflict(project, api_client_for):
    client = api_client_for(project.owner)
    note_id = str(uuid.uuid4())
    client.post(notes_url(project.id), {"id": note_id, "title": "Beat"}, format="json")
    response = client.post(notes_url(project.id), {"id": note_id, "title": "Other"}, format="json")
    assert response.status_code == 409
    assert response.json()["code"] == "id_conflict"


def test_id_used_in_another_project_is_409_never_200(project, project_factory, api_client_for):
    elsewhere = ScopedNoteFactory.create(project=project_factory(), title="Beat")
    response = api_client_for(project.owner).post(
        notes_url(project.id), {"id": str(elsewhere.id), "title": "Beat"}, format="json"
    )
    assert response.status_code == 409
    assert response.json()["code"] == "id_conflict"
    assert "Beat" not in response.content.decode()


def test_shared_archived_helper_on_the_test_viewset(project, api_client_for):
    from core.tests.helpers import assert_archived_blocks_writes

    note = ScopedNoteFactory.create(project=project)
    assert_archived_blocks_writes(
        api_client_for(project.owner),
        project,
        [
            ("post", notes_url(project.id), {"title": "x"}),
            ("patch", notes_url(project.id, f"{note.id}/"), {"title": "y", "revision": 1}),
            ("delete", notes_url(project.id, f"{note.id}/"), None),
        ],
    )
