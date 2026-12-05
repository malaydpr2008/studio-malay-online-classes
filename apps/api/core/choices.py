"""Shared choice sets (docs/domain/08-jobs-exports-imports.md §1; data-model.md §5)."""

from django.db import models


class JobKind(models.TextChoices):
    SEARCH_REPLACE = "search_replace", "Search and replace"
    EXPORT = "export", "Export"
    MANUSCRIPT_IMPORT = "manuscript_import", "Manuscript import"
    FOLDER_EXPORT = "folder_export", "Folder export"
    FOLDER_IMPORT_ANALYZE = "folder_import_analyze", "Folder import (analyse)"
    FOLDER_IMPORT_APPLY = "folder_import_apply", "Folder import (apply)"
    ENTITY_MERGE = "entity_merge", "Entity merge"
    ENTITY_PURGE_MENTIONS = "entity_purge_mentions", "Entity mention clean-up"
    CONTINUITY_FULL = "continuity_full", "Full continuity check"
    LABEL_RECOMPUTE = "label_recompute", "Time label recompute"
    COMIC_RENDER = "comic_render", "Comic render"


class JobStatus(models.TextChoices):
    QUEUED = "queued", "Queued"
    RUNNING = "running", "Running"
    SUCCEEDED = "succeeded", "Succeeded"
    FAILED = "failed", "Failed"
    CANCELLED = "cancelled", "Cancelled"


FINISHED_JOB_STATUSES = frozenset({JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED})
