"""Universe writes (docs/domain/01-accounts-projects.md §2-§3; data-model.md §3-§4).

Slice 001 Phase 2 provides `create_project` (the only way to create a universe) and `add_member`;
update/archive/trash/restore/purge arrive with US3/US4.
"""

import re
from typing import Any
from uuid import UUID

from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from core.errors import DomainError
from core.tags import TagsInvalid, normalise_tags
from projects.choices import ProjectModule, ProjectRole
from projects.models import Project, ProjectMember, default_modules
from projects.slugs import slug_from_title, unique_slug

LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
SLUG_ATTEMPTS = 3  # a concurrent create of the same title may take the slug first


def validate_modules(modules: Any) -> list[str]:
    """Non-empty unique list of `novel|comic|film`; `film` → 422 `module_not_available`."""
    if not isinstance(modules, list) or not modules:
        raise ValidationError({"enabled_modules": ["Choose at least one module."]})
    if len(set(modules)) != len(modules):
        raise ValidationError({"enabled_modules": ["Each module can appear once."]})
    allowed = set(ProjectModule.values)
    for module in modules:
        if module not in allowed:
            raise ValidationError({"enabled_modules": [f"Unknown module {module!r}."]})
    if ProjectModule.FILM in modules:
        raise DomainError(
            "module_not_available",
            "Film is not available yet.",
            field="enabled_modules",
            status=422,
        )
    return list(modules)


def validate_language(code: str) -> str:
    if not isinstance(code, str) or len(code) > 16 or not LANGUAGE_RE.match(code):
        raise ValidationError({"default_language": ["Use a language code such as en or hi."]})
    return code


def validate_genres(values: Any) -> list[str]:
    try:
        return normalise_tags(values)
    except TagsInvalid as error:
        raise ValidationError({"genres": [str(error)]}) from error


@transaction.atomic
def create_project(
    *,
    owner: Any,
    title: str,
    id: UUID | None = None,
    subtitle: str = "",
    genres: list[str] | None = None,
    default_language: str = "en",
    enabled_modules: list[str] | None = None,
) -> Project:
    """Project + its owner `ProjectMember` in one transaction (spec FR-011).

    Later slices add their seeding steps here (docs/domain/01-accounts-projects.md §2).
    """
    title = title.strip()
    if not title:
        raise ValidationError({"title": ["This field may not be blank."]})
    project = Project(
        owner=owner,
        title=title,
        subtitle=subtitle.strip(),
        genres=validate_genres(genres or []),
        default_language=validate_language(default_language),
        enabled_modules=validate_modules(
            enabled_modules if enabled_modules is not None else default_modules()
        ),
    )
    if id is not None:
        project.id = id
    _insert_with_unique_slug(project)
    ProjectMember.objects.create(project=project, user=owner, role=ProjectRole.OWNER)
    return project


def _insert_with_unique_slug(project: Project) -> None:
    """Insert with the first free slug; if another request took it meanwhile (unique
    `(owner, slug)`), pick the next one. Any other integrity error (e.g. the client `id`
    already exists) is raised."""
    base = slug_from_title(project.title)
    for attempt in range(SLUG_ATTEMPTS):
        project.slug = unique_slug(project.owner, base)
        try:
            with transaction.atomic():
                project.save(force_insert=True)
            return
        except IntegrityError:
            slug_taken = Project.all_objects.filter(owner=project.owner, slug=project.slug).exclude(
                pk=project.pk
            )
            if attempt == SLUG_ATTEMPTS - 1 or not slug_taken.exists():
                raise


@transaction.atomic
def add_member(*, project: Project, user: Any, role: str, invited_by: Any = None) -> ProjectMember:
    """Add a non-owner member (the invite flow is Slice 013; used by seeds and tests now)."""
    if role not in ProjectRole.values or role == ProjectRole.OWNER:
        raise ValidationError({"role": ["Choose editor, illustrator or reader."]})
    return ProjectMember.objects.create(
        project=project, user=user, role=role, invited_by=invited_by
    )
