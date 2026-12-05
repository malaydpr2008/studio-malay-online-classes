"""Background work for universes (research R11; spec FR-017a)."""

import logging
import shutil
import uuid
from pathlib import Path

from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)

MEDIA_DELETE_RETRIES = 3
MEDIA_DELETE_RETRY_SECONDS = 60


def project_media_dir(project_id: str) -> Path:
    """`MEDIA_ROOT/<project_id>/`, built from the UUID only (never from user text)."""
    return Path(settings.MEDIA_ROOT) / str(uuid.UUID(str(project_id)))


def remove_project_media(project_id: str) -> bool:
    """Remove the universe's media folder; True if it existed."""
    folder = project_media_dir(project_id)
    if not folder.exists():
        return False
    shutil.rmtree(folder)
    return True


@shared_task(bind=True, max_retries=MEDIA_DELETE_RETRIES, ignore_result=True)
def delete_project_media(self, project_id: str) -> None:  # type: ignore[no-untyped-def]
    """After a purge commits: delete the media folder. Retries 3 times, then logs and gives up;
    the rows are already gone, so nothing in the folder is reachable any more."""
    try:
        removed = remove_project_media(project_id)
    except ValueError:
        logger.error("delete_project_media: %r is not a project id", project_id)
        return
    except OSError as error:
        if self.request.retries < MEDIA_DELETE_RETRIES:
            logger.warning(
                "delete_project_media %s failed (attempt %s): %s",
                project_id,
                self.request.retries + 1,
                error,
            )
            raise self.retry(exc=error, countdown=MEDIA_DELETE_RETRY_SECONDS) from error
        logger.error("delete_project_media %s gave up after retries: %s", project_id, error)
        return
    logger.info("delete_project_media %s: %s", project_id, "removed" if removed else "no folder")
