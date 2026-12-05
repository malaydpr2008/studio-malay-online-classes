"""Universe writes (docs/domain/01-accounts-projects.md §2-§3; data-model.md §3-§4).

`create_project` is the only way to create a universe. State changes follow the table in
data-model.md §3: each one bumps `revision`; `purge_project` hard-deletes and queues the media
folder removal after the commit (research R11; spec FR-017, FR-017a).
"""

import logging
import re
import unicodedata
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from core.errors import DomainError
from core.revision import update_with_revision
from core.richtext import to_plain_text, validate_doc
from core.tags import TagsInvalid, normalise_tags
from projects.choices import ProjectModule, ProjectRole
from projects.models import SLUG_PATTERN, Project, ProjectMember, default_modules
from projects.slugs import slug_from_title, unique_slug

LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
SLUG_ATTEMPTS = 3  # a concurrent create of the same title may take the slug first
SLUG_RE = re.compile(SLUG_PATTERN)
DEFAULT_TRASH_DAYS = 30
SLUG_TAKEN_DETAIL = "You already have a universe with this address."
PURGE_MISMATCH_DETAIL = "The title you typed does not match. Type the exact title to confirm."

logger = logging.getLogger(__name__)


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


# ── US3: edit (data-model.md §3; research R10, R13) ───────────────────────────────────────


def validate_title(title: Any) -> str:
    title = title.strip() if isinstance(title, str) else ""
    if not title:
        raise ValidationError({"title": ["This field may not be blank."]})
    if len(title) > 300:
        raise ValidationError({"title": ["Use at most 300 characters."]})
    return title


def validate_slug(slug: Any) -> str:
    if not isinstance(slug, str) or len(slug) > 64 or not SLUG_RE.match(slug):
        raise ValidationError(
            {"slug": ["Use lowercase letters, digits and single hyphens (at most 64)."]}
        )
    return slug


def _slug_taken(project: Project, slug: str) -> bool:
    # trashed universes keep their slug (restore must not clash), so they count too
    return (
        Project.all_objects.filter(owner_id=project.owner_id, slug=slug)
        .exclude(pk=project.pk)
        .exists()
    )


@transaction.atomic
def update_project(project: Project, user: Any, revision: int, **fields: Any) -> Project:
    """PATCH: any of `title`, `subtitle`, `slug`, `description_json`, `genres`,
    `default_language`, `enabled_modules`. Stale `revision` → 409 `revision_conflict`;
    taken slug → 409 `slug_taken` (`fields.slug`); bad rich text → 422 `richtext_invalid`.
    `description_text` is recomputed from `description_json`."""
    changes: dict[str, Any] = {}
    if "title" in fields:
        changes["title"] = validate_title(fields["title"])
    if "subtitle" in fields:
        subtitle = fields["subtitle"] or ""
        changes["subtitle"] = subtitle.strip()
    if "genres" in fields:
        changes["genres"] = validate_genres(fields["genres"])
    if "default_language" in fields:
        changes["default_language"] = validate_language(fields["default_language"])
    if "enabled_modules" in fields:
        changes["enabled_modules"] = validate_modules(fields["enabled_modules"])
    if "description_json" in fields:
        doc = fields["description_json"]
        validate_doc(doc)
        changes["description_json"] = doc
        changes["description_text"] = to_plain_text(doc)
    if "slug" in fields:
        slug = validate_slug(fields["slug"])
        if slug != project.slug and _slug_taken(project, slug):
            raise DomainError("slug_taken", SLUG_TAKEN_DETAIL, field="slug", status=409)
        changes["slug"] = slug
    try:
        with transaction.atomic():
            return update_with_revision(project, revision, **changes)
    except IntegrityError as error:
        if "slug" in changes and _slug_taken(project, changes["slug"]):  # lost a race
            raise DomainError("slug_taken", SLUG_TAKEN_DETAIL, field="slug", status=409) from error
        raise


# ── US4: archive, trash, restore, purge (data-model.md §3; spec FR-016, FR-017, FR-017a) ──


def _set_state(project: Project, **changes: Any) -> Project:
    """Apply a state change and bump `revision` (no client revision: these are idempotent
    actions, data-model.md §3)."""
    updated = Project.all_objects.filter(pk=project.pk).update(
        **changes, revision=F("revision") + 1, updated_at=timezone.now()
    )
    try:
        if updated == 0:
            raise Project.DoesNotExist
        project.refresh_from_db()
    except Project.DoesNotExist:
        # a purge won the row lock first: the universe is gone → the usual 404
        raise NotFound() from None
    return project


def archive_project(project: Project, user: Any) -> Project:
    """active → archived. Already archived: unchanged (no new revision)."""
    if project.archived_at is not None:
        return project
    return _set_state(project, archived_at=timezone.now())


def unarchive_project(project: Project, user: Any) -> Project:
    """archived → active. Already active: unchanged."""
    if project.archived_at is None:
        return project
    return _set_state(project, archived_at=None)


def trash_project(project: Project, user: Any) -> Project:
    """active/archived → trashed (`deleted_at`); `archived_at` is kept; children untouched."""
    if project.deleted_at is not None:
        return project
    return _set_state(project, deleted_at=timezone.now())


def restore_project(project: Project, user: Any) -> Project:
    """trashed → the state before (archived stays archived). Not trashed: unchanged."""
    if project.deleted_at is None:
        return project
    return _set_state(project, deleted_at=None)


def purge_after(project: Project) -> datetime | None:
    """When a trashed universe is deleted forever by the nightly clean-up."""
    if project.deleted_at is None:
        return None
    days = int(project.settings.get("trash_days", DEFAULT_TRASH_DAYS))
    return project.deleted_at + timedelta(days=days)


def titles_match(typed: str, title: str) -> bool:
    """Exact match after NFC on both sides: case- and space-sensitive, no trimming
    (spec FR-017a)."""
    return unicodedata.normalize("NFC", typed) == unicodedata.normalize("NFC", title)


def purge_project(project: Project, user: Any, confirm_title: str) -> None:
    """Delete a trashed universe forever: the owner typed its exact title, else 422
    `purge_confirmation_mismatch` and nothing is deleted."""
    if not isinstance(confirm_title, str) or not titles_match(confirm_title, project.title):
        raise DomainError(
            "purge_confirmation_mismatch",
            PURGE_MISMATCH_DETAIL,
            field="confirm_title",
            status=422,
        )
    hard_delete_project(project)


@transaction.atomic
def hard_delete_project(project: Project) -> None:
    """The purge path shared by the owner's purge and the nightly clean-up (no title check):
    rows cascade now; the media folder is removed by a task after the commit."""
    from projects.tasks import delete_project_media

    if project.deleted_at is None:  # never purge a universe that is not in Trash
        raise DomainError("project_not_trashed", "Move the universe to Trash first.", status=409)
    # Re-read under a row lock: a restore (or another purge) may have won meanwhile.
    locked = (
        Project.all_objects.select_for_update()
        .filter(pk=project.pk, deleted_at__isnull=False)
        .first()
    )
    if locked is None:
        logger.info("purge skipped for project %s: restored or already gone", project.pk)
        return
    project_id = str(locked.pk)
    locked.delete()
    logger.info("purged project %s", project_id)
    transaction.on_commit(lambda: delete_project_media.delay(project_id))
