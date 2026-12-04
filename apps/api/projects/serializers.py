"""Universe shapes (contracts/api.md §3): `ProjectListItem`, `Project`, `ProjectCreate`.

Output rows come from `projects.selectors` (annotated with `my_role`). Lists never include long
text (`description_json`, `description_text`; docs/13-api.md §2).
"""

from collections.abc import Callable
from datetime import datetime
from typing import Any

from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from accounts.models import User
from projects import services
from projects.choices import ProjectModule, ProjectRole
from projects.models import Project, ProjectMember


class MyRoleField(serializers.ChoiceField):
    """The caller's member role. Rows from `projects.selectors` carry it as the `my_role`
    annotation; any other row (e.g. `current` of a 409) is looked up for the request's user."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(choices=ProjectRole.choices, read_only=True, source="*", **kwargs)

    def to_representation(self, value: Any) -> Any:
        annotated = getattr(value, "my_role", None)
        if annotated is not None:
            return annotated
        request = self.context.get("request")
        user_id = getattr(getattr(request, "user", None), "pk", None)
        if user_id is None:
            return None
        return (
            ProjectMember.objects.filter(project_id=value.pk, user_id=user_id)
            .values_list("role", flat=True)
            .first()
        )


class ProjectOwnerSerializer(serializers.ModelSerializer[User]):
    class Meta:
        model = User
        fields = ["id", "display_name"]
        read_only_fields = fields


class ProjectContinuitySettingsSerializer(serializers.Serializer[dict[str, Any]]):
    state_continuity_gap_minutes = serializers.IntegerField(read_only=True)


class ProjectSettingsSerializer(serializers.Serializer[dict[str, Any]]):
    """`Project.settings` (docs/domain/01-accounts-projects.md §2). Read-only in Slice 001."""

    word_count_mode = serializers.CharField(read_only=True)
    trash_days = serializers.IntegerField(read_only=True)
    continuity = ProjectContinuitySettingsSerializer(read_only=True)


class ProjectListItemSerializer(serializers.ModelSerializer[Project]):
    """One universe card. `purge_after` is set only for universes in Trash (`trashed=true`)."""

    genres = serializers.ListField(child=serializers.CharField(), read_only=True)
    enabled_modules = serializers.ListField(
        child=serializers.ChoiceField(choices=ProjectModule.choices), read_only=True
    )
    purge_after = serializers.SerializerMethodField()
    my_role = MyRoleField()

    class Meta:
        model = Project
        fields = [
            "id",
            "slug",
            "title",
            "subtitle",
            "genres",
            "enabled_modules",
            "default_language",
            "archived_at",
            "deleted_at",
            "purge_after",
            "my_role",
            "created_at",
            "updated_at",
            "revision",
        ]
        read_only_fields = fields

    def get_purge_after(self, project: Project) -> datetime | None:
        return services.purge_after(project)

    def to_representation(self, instance: Project) -> dict[str, Any]:
        data = super().to_representation(instance)
        if data["purge_after"] is not None:  # same text format as the other timestamps
            data["purge_after"] = serializers.DateTimeField().to_representation(data["purge_after"])
        return data


class ProjectSerializer(ProjectListItemSerializer):
    """Universe detail: the list item plus description, settings and owner."""

    description_json = serializers.DictField(read_only=True)
    settings = ProjectSettingsSerializer(read_only=True)
    owner = ProjectOwnerSerializer(read_only=True)

    class Meta(ProjectListItemSerializer.Meta):
        fields = [
            *ProjectListItemSerializer.Meta.fields,
            "description_json",
            "description_text",
            "settings",
            "owner",
        ]
        read_only_fields = fields


def _field_check[T](check: Callable[[Any], T], name: str, value: Any) -> T:
    """Run a `projects.services` validator inside a serializer field: its
    `{"name": [msg]}` error becomes this field's error (not nested twice)."""
    try:
        return check(value)
    except ValidationError as error:
        detail: Any = error.detail
        raise ValidationError(
            detail.get(name, detail) if isinstance(detail, dict) else detail
        ) from error


class _ProjectFieldsMixin(serializers.Serializer[dict[str, Any]]):
    """Shared input fields of create and update, normalised with the service's own rules."""

    subtitle = serializers.CharField(max_length=300, required=False, allow_blank=True)
    genres = serializers.ListField(child=serializers.CharField(allow_blank=True), required=False)
    default_language = serializers.CharField(max_length=16, required=False)
    enabled_modules = serializers.ListField(
        child=serializers.CharField(), required=False, allow_empty=True
    )

    def validate_genres(self, value: list[str]) -> list[str]:
        return _field_check(services.validate_genres, "genres", value)

    def validate_default_language(self, value: str) -> str:
        return _field_check(services.validate_language, "default_language", value)

    def validate_enabled_modules(self, value: list[str]) -> list[str]:
        # `film` → DomainError 422 `module_not_available` (not a field error)
        return _field_check(services.validate_modules, "enabled_modules", value)


class ProjectCreateSerializer(_ProjectFieldsMixin):
    """POST /projects/. Values are normalised here with the service's own rules, so an
    idempotent repeat compares like with like (research R15); `create_project` checks again."""

    id = serializers.UUIDField(required=False)
    title = serializers.CharField(max_length=300)


class ProjectUpdateSerializer(_ProjectFieldsMixin):
    """PATCH /projects/{project_id}/: `revision` (required; missing → 400
    `revision_required`) plus any of the fields below. `settings` is not writable in 001."""

    revision = serializers.IntegerField(min_value=0)
    title = serializers.CharField(max_length=300, required=False)
    slug = serializers.CharField(max_length=64, required=False)
    description_json = serializers.DictField(required=False)

    def validate_slug(self, value: str) -> str:
        return _field_check(services.validate_slug, "slug", value)


class ProjectPurgeSerializer(serializers.Serializer[dict[str, Any]]):
    """POST /projects/{project_id}/purge/: the exact title, as typed (no trimming)."""

    confirm_title = serializers.CharField(trim_whitespace=False, allow_blank=True)


class MemberUserSerializer(serializers.ModelSerializer[User]):
    class Meta:
        model = User
        fields = ["id", "display_name", "email"]
        read_only_fields = fields


class MemberSerializer(serializers.ModelSerializer[ProjectMember]):
    """One member of a universe. Every member sees the others' names and emails; non-members
    get 404 (spec FR-027a)."""

    user = MemberUserSerializer(read_only=True)
    role = serializers.ChoiceField(choices=ProjectRole.choices, read_only=True)

    class Meta:
        model = ProjectMember
        fields = ["id", "user", "role", "created_at"]
        read_only_fields = fields
