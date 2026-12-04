"""Shared assertions for API tests of every slice."""

from collections.abc import Iterable
from typing import Any

from rest_framework.test import APIClient

WriteCall = tuple[str, str, dict[str, Any] | None]  # (method, url, JSON body)


def assert_archived_blocks_writes(
    client: APIClient, project: Any, calls: Iterable[WriteCall]
) -> None:
    """Archive `project`, then prove each write call is refused with 409 `project_archived`
    and the universe stays archived (research R14; spec FR-016). Later slices pass their own
    write routes, e.g. `[("post", f"/api/v1/projects/{p.id}/works/", {"title": "x"})]`.
    `client` must belong to a member whose role is allowed to make these calls, so the lock
    (not the role check) is what refuses them."""
    from projects.services import archive_project

    archive_project(project, project.owner)
    calls = list(calls)
    assert calls, "pass at least one write call"
    for method, url, body in calls:
        assert method.lower() in {"post", "put", "patch", "delete"}, method
        response = getattr(client, method.lower())(url, body or {}, format="json")
        assert response.status_code == 409, (method, url, response.content)
        data = response.json()
        assert (data["type"], data["code"]) == ("domain_error", "project_archived"), (
            method,
            url,
            data,
        )
    project.refresh_from_db()
    assert project.archived_at is not None
