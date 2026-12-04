"""Per-universe Trash registry and endpoints (data-model.md §6; docs/13-api.md §6-§7.1;
contracts/api.md §2-§3; spec US4-9, FR-018)."""

from datetime import timedelta

import pytest
from django.utils import timezone

from core import trash
from core.tests.models import ScopedNote
from projects.models import Project

pytestmark = pytest.mark.django_db

NOT_FOUND = {"type": "not_found", "code": "not_found", "detail": "Not found.", "fields": {}}
KIND = "test.note"


def url(project, suffix=""):
    return f"/api/v1/projects/{project.id}/trash/{suffix}"


def _restore(obj, user):
    ScopedNote.all_objects.filter(pk=obj.pk).update(deleted_at=None)


def _purge(obj, user):
    obj.delete()


@pytest.fixture
def note_kind():
    """A test-only kind on `manuscript.structure` (editor: rcud → restore yes, purge no)."""
    trash.register(
        trash.TrashKind(
            key=KIND,
            model=ScopedNote,
            title_field="title",
            resource="manuscript.structure",
            restore=_restore,
            purge=_purge,
        )
    )
    yield
    trash.unregister(KIND)


@pytest.fixture
def project(project_factory):
    return project_factory(title="Aryavarta")


def trashed_note(project, title="Old beat", ago=timedelta(hours=1)):
    return ScopedNote.all_objects.create(
        project=project, title=title, deleted_at=timezone.now() - ago
    )


def test_registry_is_empty_in_this_slice():
    assert trash.REGISTRY == {}


def test_register_checks_the_kind(note_kind):
    with pytest.raises(ValueError, match="already"):
        trash.register(trash.REGISTRY[KIND])
    bad = trash.TrashKind("x.y", ScopedNote, "title", "no.such", _restore, _purge)
    with pytest.raises(ValueError, match="resource"):
        trash.register(bad)
    no_field = trash.TrashKind("x.z", ScopedNote, "name", "manuscript.structure", _restore, _purge)
    with pytest.raises(ValueError, match="name"):
        trash.register(no_field)


@pytest.mark.parametrize("role", ["owner", "editor", "illustrator"])
def test_empty_list_for_roles_with_read(project, member, api_client_for, role):
    response = api_client_for(member(project, role)).get(url(project))
    assert (response.status_code, response.json()) == (200, [])


def test_reader_gets_403(project, member, api_client_for):
    client = api_client_for(member(project, "reader"))
    for response in (
        client.get(url(project)),
        client.post(url(project, "restore/"), {"kind": KIND, "id": str(project.id)}, format="json"),
        client.post(url(project, "purge/"), {"kind": "nope", "id": str(project.id)}, format="json"),
    ):
        assert (response.status_code, response.json()["code"]) == (403, "permission_denied")


def test_unknown_kind_is_400_on_kind(project, api_client_for):
    client = api_client_for(project.owner)
    responses = [
        client.get(url(project), {"kind": "manuscript.work"}),
        client.post(
            url(project, "restore/"), {"kind": "nope", "id": str(project.id)}, format="json"
        ),
        client.post(url(project, "purge/"), {"kind": "nope", "id": str(project.id)}, format="json"),
    ]
    for response in responses:
        assert response.status_code == 400
        assert list(response.json()["fields"]) == ["kind"]


def test_missing_body_fields_are_400(project, api_client_for):
    response = api_client_for(project.owner).post(url(project, "restore/"), {}, format="json")
    assert response.status_code == 400
    assert set(response.json()["fields"]) == {"kind", "id"}


def test_list_shows_trashed_items_newest_first(project, project_factory, api_client_for, note_kind):
    older = trashed_note(project, "Older", timedelta(days=2))
    newer = trashed_note(project, "Newer", timedelta(hours=1))
    ScopedNote.all_objects.create(project=project, title="Alive")
    trashed_note(project_factory(), "Other universe")
    body = api_client_for(project.owner).get(url(project)).json()
    assert [(i["kind"], i["id"], i["title"]) for i in body] == [
        (KIND, str(newer.id), "Newer"),
        (KIND, str(older.id), "Older"),
    ]
    assert set(body[0]) == {"kind", "id", "title", "deleted_at"}
    assert api_client_for(project.owner).get(url(project), {"kind": KIND}).json() == body


@pytest.mark.parametrize(
    ("role", "status"), [("owner", 200), ("editor", 200), ("illustrator", 403)]
)
def test_restore_needs_d_on_the_kind(project, member, api_client_for, note_kind, role, status):
    note = trashed_note(project)
    response = api_client_for(member(project, role)).post(
        url(project, "restore/"), {"kind": KIND, "id": str(note.id)}, format="json"
    )
    assert response.status_code == status
    note.refresh_from_db()
    if status == 200:
        assert response.json() == {
            "kind": KIND,
            "id": str(note.id),
            "title": "Old beat",
            "deleted_at": None,
        }
        assert note.deleted_at is None
    else:
        assert note.deleted_at is not None


@pytest.mark.parametrize(
    ("role", "status"), [("owner", 204), ("editor", 403), ("illustrator", 403)]
)
def test_purge_needs_p_on_the_kind(project, member, api_client_for, note_kind, role, status):
    note = trashed_note(project)
    response = api_client_for(member(project, role)).post(
        url(project, "purge/"), {"kind": KIND, "id": str(note.id)}, format="json"
    )
    assert response.status_code == status
    assert ScopedNote.all_objects.filter(pk=note.pk).exists() is (status != 204)


def test_items_of_other_universes_or_not_trashed_are_404(
    project, project_factory, api_client_for, note_kind
):
    elsewhere = trashed_note(project_factory(owner=project.owner))
    alive = ScopedNote.all_objects.create(project=project, title="Alive")
    client = api_client_for(project.owner)
    for target in (elsewhere, alive):
        for action in ("restore/", "purge/"):
            response = client.post(
                url(project, action), {"kind": KIND, "id": str(target.id)}, format="json"
            )
            assert response.json() == NOT_FOUND
    assert ScopedNote.all_objects.filter(pk=elsewhere.pk, deleted_at__isnull=False).exists()


def test_archived_universe_refuses_trash_actions(project, api_client_for, note_kind):
    note = trashed_note(project)
    Project.all_objects.filter(pk=project.pk).update(archived_at=timezone.now())
    client = api_client_for(project.owner)
    assert client.get(url(project)).status_code == 200
    response = client.post(
        url(project, "restore/"), {"kind": KIND, "id": str(note.id)}, format="json"
    )
    assert (response.status_code, response.json()["code"]) == (409, "project_archived")
