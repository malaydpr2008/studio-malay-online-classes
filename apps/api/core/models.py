"""Abstract base models every app uses (docs/domain/00-conventions.md §3, copied exactly).

Concrete models that inherit `SoftDeleteModel` and declare their own `Meta` MUST inherit
`SoftDeleteModel.Meta` (or set `base_manager_name = "all_objects"`), because Django takes `Meta`
only from the first abstract parent.
"""

import uuid
from typing import Any, ClassVar

from django.db import models

from core.choices import JobKind, JobStatus


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ActiveManager(models.Manager[Any]):
    def get_queryset(self) -> models.QuerySet[Any]:
        return super().get_queryset().filter(deleted_at__isnull=True)


class SoftDeleteModel(models.Model):
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    objects = ActiveManager()  # default: hides trashed rows
    all_objects = models.Manager()  # noqa: DJ012 - with trashed rows (trash, restore, purge)

    class Meta:
        abstract = True
        base_manager_name = "all_objects"  # FK traversal still reaches trashed parents


class RevisionedModel(models.Model):
    revision = models.PositiveIntegerField(default=1)

    class Meta:
        abstract = True


class ProjectScopedModel(UUIDModel, TimestampedModel):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="+")

    class Meta:
        abstract = True


class BackgroundJob(UUIDModel):
    """One table for all long work (docs/domain/08-jobs-exports-imports.md §1; data-model.md §5).

    Helpers: `core/jobs.py`. Output files live in `MEDIA_ROOT/<project_id>/jobs/<id>/<file>`.
    """

    project = models.ForeignKey(
        "projects.Project",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="jobs",
    )  # NULL only for "create a new universe from a folder" (Slice 011)
    requested_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    job_kind = models.CharField(max_length=32, choices=JobKind.choices)
    status = models.CharField(max_length=16, choices=JobStatus.choices, default=JobStatus.QUEUED)
    progress = models.IntegerField(default=0)
    params = models.JSONField(default=dict)
    result = models.JSONField(default=dict)
    error_code = models.CharField(max_length=64, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    output_filename = models.CharField(max_length=255, blank=True, default="")
    output_size_bytes = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    objects: ClassVar[models.Manager["BackgroundJob"]] = models.Manager()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(progress__gte=0, progress__lte=100),
                name="job_progress_range",
            )
        ]
        indexes = [models.Index(fields=["project", "status"], name="job_project_status_idx")]

    def __str__(self) -> str:
        return f"{self.job_kind} {self.status} ({self.pk})"
