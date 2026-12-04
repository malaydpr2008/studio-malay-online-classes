"""Universe reads (docs/13-api.md §2, §7.1; contracts/api.md §3-§4; spec D4, D5).

Every row carries `my_role` (the caller's member role, one subquery) and has `owner` joined, so
list and detail need one query each.
"""

from typing import Any

from django.db.models import Case, IntegerField, OuterRef, QuerySet, Subquery, Value, When

from projects.models import Project, ProjectMember


def visible_projects(user: Any) -> QuerySet[Project]:
    """Universes the user is a member of, **trashed ones included** (callers filter them; see
    `filter_projects`). Annotated with `my_role`."""
    my_role = ProjectMember.objects.filter(project=OuterRef("pk"), user=user).values("role")[:1]
    return (
        Project.all_objects.filter(members__user=user)
        .annotate(my_role=Subquery(my_role))
        .select_related("owner")
    )


def filter_projects(
    queryset: QuerySet[Project],
    *,
    user: Any,
    archived: bool | None = False,
    trashed: bool = False,
    q: str = "",
) -> QuerySet[Project]:
    """The list filters of contracts/api.md §4.

    - `trashed=True`: the universes in Trash that the user **owns** (`archived` is ignored);
    - otherwise trashed universes are left out and `archived` picks archived (`True`), active
      (`False`) or both (`None`, used for detail and by-slug);
    - `q`: title contains the text, ignoring case.
    """
    if trashed:
        queryset = queryset.filter(owner=user, deleted_at__isnull=False)
    else:
        queryset = queryset.filter(deleted_at__isnull=True)
        if archived is not None:
            queryset = queryset.filter(archived_at__isnull=not archived)
    q = q.strip()
    if q:
        queryset = queryset.filter(title__icontains=q)
    return queryset


def projects_for_user(
    user: Any, *, archived: bool | None = False, trashed: bool = False, q: str = ""
) -> QuerySet[Project]:
    return filter_projects(
        visible_projects(user), user=user, archived=archived, trashed=trashed, q=q
    )


def project_for_user(user: Any, project_id: Any) -> Project | None:
    """One universe the user is a member of (active or archived); `None` when it does not
    exist, the user is not a member, or it is in Trash — callers answer 404 for all three."""
    return projects_for_user(user, archived=None).filter(pk=project_id).first()


def project_by_slug(user: Any, slug: str) -> Project | None:
    """Resolve a URL slug among the universes the user is a member of, preferring one they own
    (slugs are unique per owner only; spec D4 — Slice 013 revisits this with invites).
    Trashed universes are never found."""
    owned_first = Case(
        When(owner=user, then=Value(0)), default=Value(1), output_field=IntegerField()
    )
    return (
        projects_for_user(user, archived=None)
        .filter(slug=slug)
        .order_by(owned_first, "-updated_at")
        .first()
    )
