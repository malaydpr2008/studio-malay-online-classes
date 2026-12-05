"""Per role on the universe endpoints (docs/13-api.md §6; contracts/api.md §2 rows
`projects.project`, `projects.member`; spec US3-3, US4-8, SC-003)."""

import pytest
from django.utils import timezone

from projects.models import Project

pytestmark = pytest.mark.django_db

ROLES = ["owner", "editor", "illustrator", "reader"]


def url(project, suffix=""):
    return f"/api/v1/projects/{project.id}/{suffix}"


def do(client, project, action):
    if action == "retrieve":
        return client.get(url(project))
    if action == "patch":
        return client.patch(
            url(project), {"subtitle": "New", "revision": project.revision}, format="json"
        )
    if action == "delete":
        return client.delete(url(project))
    if action in {"archive", "unarchive"}:
        return client.post(url(project, f"{action}/"))
    if action == "members":
        return client.get(url(project, "members/"))
    raise AssertionError(action)


# (action, statuses for owner, editor, illustrator, reader)
TABLE = [
    ("retrieve", (200, 200, 200, 200)),
    ("members", (200, 200, 200, 200)),
    ("patch", (200, 403, 403, 403)),
    ("delete", (204, 403, 403, 403)),
    ("archive", (200, 403, 403, 403)),
    ("unarchive", (200, 403, 403, 403)),
]
CASES = [(action, role, statuses[i]) for action, statuses in TABLE for i, role in enumerate(ROLES)]


@pytest.mark.parametrize(("action", "role", "status"), CASES)
def test_role_table(project_factory, member, api_client_for, action, role, status):
    project = project_factory(title="Aryavarta")
    if action == "unarchive":
        Project.all_objects.filter(pk=project.pk).update(archived_at=timezone.now())
    project.refresh_from_db()
    response = do(api_client_for(member(project, role)), project, action)
    assert response.status_code == status, response.content
    if status == 403:
        body = response.json()
        assert (body["type"], body["code"]) == ("permission_denied", "permission_denied")
        project_after = Project.all_objects.get(pk=project.pk)
        assert project_after.revision == project.revision  # nothing changed
        assert project_after.deleted_at is None


@pytest.mark.parametrize("role", ["editor", "illustrator", "reader"])
@pytest.mark.parametrize("action", ["restore", "purge"])
def test_restore_and_purge_are_404_for_non_owners(
    project_factory, member, api_client_for, role, action
):
    project = project_factory(title="Aryavarta")
    client = api_client_for(member(project, role))
    Project.all_objects.filter(pk=project.pk).update(deleted_at=timezone.now())
    response = client.post(
        url(project, f"{action}/"), {"confirm_title": "Aryavarta"}, format="json"
    )
    assert response.status_code == 404
    assert Project.all_objects.get(pk=project.pk).deleted_at is not None


@pytest.mark.parametrize("role", ["editor", "illustrator", "reader"])
def test_non_owners_cannot_create_inside_but_can_create_their_own(
    project_factory, member, api_client_for, role
):
    project = project_factory()
    client = api_client_for(member(project, role))
    response = client.post("/api/v1/projects/", {"title": "Mine"}, format="json")
    assert (response.status_code, response.json()["my_role"]) == (201, "owner")


@pytest.mark.parametrize("role", ["editor", "illustrator", "reader"])
def test_my_role_is_reported_for_each_role(project_factory, member, api_client_for, role):
    project = project_factory()
    body = api_client_for(member(project, role)).get(url(project)).json()
    assert body["my_role"] == role
