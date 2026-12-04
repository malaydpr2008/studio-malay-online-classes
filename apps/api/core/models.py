"""Abstract base models every app uses (docs/domain/00-conventions.md §3, copied exactly).

Concrete models that inherit `SoftDeleteModel` and declare their own `Meta` MUST inherit
`SoftDeleteModel.Meta` (or set `base_manager_name = "all_objects"`), because Django takes `Meta`
only from the first abstract parent.
"""

import uuid
from typing import Any

from django.db import models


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
