"""`Project` (UI: "Universe") and `ProjectMember`.

Sources: docs/domain/01-accounts-projects.md §2-§3;
specs/001-accounts-universe-workspace/data-model.md §3-§4. `cover_asset` arrives in Slice 006.
"""

from typing import Any

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.db import models
from django.db.models import Q

from core.models import RevisionedModel, SoftDeleteModel, TimestampedModel, UUIDModel
from core.richtext import empty_doc
from projects.choices import ProjectRole

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


def default_modules() -> list[str]:
    return ["novel"]


def default_project_settings() -> dict[str, Any]:
    return {
        "word_count_mode": "unicode_words",
        "trash_days": 30,
        "continuity": {"state_continuity_gap_minutes": 120},
    }


class Project(UUIDModel, TimestampedModel, SoftDeleteModel, RevisionedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_projects"
    )
    slug = models.CharField(max_length=64)
    title = models.CharField(max_length=300)
    subtitle = models.CharField(max_length=300, blank=True, default="")
    description_json = models.JSONField(default=empty_doc)
    description_text = models.TextField(blank=True, default="")
    genres = models.JSONField(default=list)
    enabled_modules = models.JSONField(default=default_modules)
    default_language = models.CharField(max_length=16, default="en")
    settings = models.JSONField(default=default_project_settings)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta(SoftDeleteModel.Meta):
        constraints = [
            models.UniqueConstraint(fields=["owner", "slug"], name="project_owner_slug_uniq"),
            models.CheckConstraint(
                condition=Q(slug__regex=SLUG_PATTERN), name="project_slug_format"
            ),
        ]
        indexes = [
            models.Index(fields=["owner", "deleted_at"], name="project_owner_deleted_idx"),
            GinIndex(fields=["title"], opclasses=["gin_trgm_ops"], name="project_title_trgm"),
        ]

    def __str__(self) -> str:
        return self.title


class ProjectMember(UUIDModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.CharField(max_length=32, choices=ProjectRole.choices, default=ProjectRole.READER)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "user"], name="member_project_user_uniq"),
            models.UniqueConstraint(
                fields=["project"], condition=Q(role="owner"), name="member_one_owner"
            ),
        ]
        indexes = [models.Index(fields=["user", "project"], name="member_user_project_idx")]

    def __str__(self) -> str:
        return f"{self.user_id} {self.role} of {self.project_id}"
