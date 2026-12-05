"""Read-only admin for debugging (dev only, ENABLE_ADMIN; docs/domain/00-conventions.md §2)."""

from typing import Any

from django.contrib import admin
from django.http import HttpRequest

from projects.models import Project, ProjectMember


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return False


@admin.register(Project)
class ProjectAdmin(ReadOnlyAdmin):
    list_display = ["title", "slug", "owner", "archived_at", "deleted_at", "updated_at"]
    search_fields = ["title", "slug"]

    def get_queryset(self, request: HttpRequest) -> Any:
        return Project.all_objects.select_related("owner")


@admin.register(ProjectMember)
class ProjectMemberAdmin(ReadOnlyAdmin):
    list_display = ["project", "user", "role", "created_at"]
    list_filter = ["role"]
