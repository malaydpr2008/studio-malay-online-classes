"""Scheduled clean-up (research R11; spec FR-017a). Beat runs inside the worker (`-B`); the
schedule is `CELERY_BEAT_SCHEDULE["purge-expired-trash"]` (daily 03:30 Asia/Kolkata)."""

import logging
from datetime import datetime, timedelta
from typing import Any

from celery import shared_task
from django.utils import timezone

from core import trash
from projects.services import DEFAULT_TRASH_DAYS

logger = logging.getLogger(__name__)


def _trash_days(project: Any) -> int:
    return int((project.settings or {}).get("trash_days", DEFAULT_TRASH_DAYS))


def _expired(deleted_at: datetime | None, project: Any, now: datetime) -> bool:
    """Strictly earlier than now minus the universe's `trash_days` (UTC)."""
    return deleted_at is not None and deleted_at < now - timedelta(days=_trash_days(project))


def purge_expired(now: datetime | None = None) -> dict[str, int]:
    """Delete forever everything trashed longer than `settings.trash_days`: universes (same
    path as the owner's purge, without the title check) and the registered trash kinds of
    universes that are still alive. One failure is logged and does not stop the others."""
    from projects.models import Project
    from projects.services import hard_delete_project

    now = now or timezone.now()
    counts = {"projects": 0, "items": 0, "errors": 0}
    for project in Project.all_objects.filter(deleted_at__isnull=False).order_by("deleted_at"):
        if not _expired(project.deleted_at, project, now):
            continue
        try:
            hard_delete_project(project)
            counts["projects"] += 1
        except Exception:
            counts["errors"] += 1
            logger.exception("purge_expired_trash: project %s failed", project.pk)
    for kind in trash.REGISTRY.values():
        rows = kind.model._base_manager.filter(
            deleted_at__isnull=False, project__deleted_at__isnull=True
        ).select_related("project")
        obj: Any
        for obj in rows:
            if not _expired(obj.deleted_at, obj.project, now):
                continue
            try:
                kind.purge(obj, None)
                counts["items"] += 1
            except Exception:
                counts["errors"] += 1
                logger.exception("purge_expired_trash: %s %s failed", kind.key, obj.pk)
    logger.info("purge_expired_trash: %s", counts)
    return counts


@shared_task(name="core.tasks.purge_expired_trash", ignore_result=True)
def purge_expired_trash() -> dict[str, int]:
    return purge_expired()
