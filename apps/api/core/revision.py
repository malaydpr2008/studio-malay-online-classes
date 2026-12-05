"""Optimistic concurrency for revisioned models (docs/domain/00-conventions.md §7)."""

from typing import Any

from django.db import models
from django.db.models import F
from django.utils import timezone

from core.errors import RevisionConflict, RevisionRequired

__all__ = ["RevisionConflict", "RevisionRequired", "require_revision", "update_with_revision"]


def require_revision(data: Any) -> int:
    """The client's `revision` from a PATCH/PUT body, else 400 `revision_required`."""
    value = data.get("revision") if hasattr(data, "get") else None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RevisionRequired()
    return value


def update_with_revision[M: models.Model](obj: M, expected: int, **changes: Any) -> M:
    """One conditional UPDATE: applies `changes` and bumps `revision` only if it still equals
    `expected`; else raises `RevisionConflict` with the row as stored now. Returns `obj` refreshed.
    """
    model = type(obj)
    values: dict[str, Any] = {**changes, "revision": F("revision") + 1}
    if any(f.name == "updated_at" for f in model._meta.concrete_fields):
        values["updated_at"] = timezone.now()
    updated = model._base_manager.filter(pk=obj.pk, revision=expected).update(**values)
    if updated == 0:
        raise RevisionConflict(current=model._base_manager.get(pk=obj.pk))
    obj.refresh_from_db()
    return obj
