"""Per-universe Trash registry (data-model.md §6; docs/13-api.md §6-§7.1; spec FR-018).

Later slices register their trashable kinds, e.g. Slice 002:

    register(TrashKind(key="manuscript.work", model=Work, title_field="title",
                       resource="manuscript.structure", restore=restore_work, purge=purge_work))

Restoring needs the letter `d` on the kind's `resource`, purging needs `p` (ROLE_RULES).
Universes themselves are not in this registry (`GET /projects/?trashed=true`).
The registry is empty in Slice 001.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from django.db import models

from core.permissions import ROLE_RULES


@dataclass(frozen=True)
class TrashKind:
    key: str  # e.g. "manuscript.work"
    model: type[models.Model]  # a SoftDeleteModel with a `project` FK
    title_field: str
    resource: str  # ROLE_RULES key; restore needs "d", purge needs "p"
    restore: Callable[[Any, Any], None]  # (obj, user)
    purge: Callable[[Any, Any], None]  # (obj, user or None for the nightly clean-up)


@dataclass(frozen=True)
class TrashEntry:
    kind: str
    id: Any
    title: str
    deleted_at: datetime | None


REGISTRY: dict[str, TrashKind] = {}


def register(kind: TrashKind) -> None:
    if kind.key in REGISTRY:
        raise ValueError(f"trash kind {kind.key!r} is already registered")
    if kind.resource not in ROLE_RULES:
        raise ValueError(f"trash kind {kind.key!r}: unknown resource {kind.resource!r}")
    field_names = {f.name for f in kind.model._meta.get_fields()}
    for needed in ("project", "deleted_at", kind.title_field):
        if needed not in field_names:
            raise ValueError(f"trash kind {kind.key!r}: model has no field {needed!r}")
    REGISTRY[kind.key] = kind


def unregister(key: str) -> None:
    """For tests that register a temporary kind."""
    REGISTRY.pop(key, None)


def get_kind(key: str) -> TrashKind | None:
    return REGISTRY.get(key)


def trashed_rows(kind: TrashKind, project: Any) -> models.QuerySet[Any]:
    manager = kind.model._base_manager  # includes trashed rows (SoftDeleteModel.all_objects)
    return manager.filter(project=project, deleted_at__isnull=False)


def entry(kind: TrashKind, obj: Any) -> TrashEntry:
    return TrashEntry(
        kind=kind.key,
        id=obj.pk,
        title=str(getattr(obj, kind.title_field)),
        deleted_at=obj.deleted_at,
    )


def list_trash(project: Any, kind_key: str | None = None) -> list[TrashEntry]:
    """Trashed items of one universe across the registered kinds, newest first."""
    kinds: Iterator[TrashKind] = iter([REGISTRY[kind_key]]) if kind_key else iter(REGISTRY.values())
    items = [entry(kind, obj) for kind in kinds for obj in trashed_rows(kind, project)]
    oldest = datetime.min.replace(tzinfo=UTC)
    return sorted(items, key=lambda item: item.deleted_at or oldest, reverse=True)
