"""`/api/v1/projects/` (docs/13-api.md §7.1; contracts/api.md §3-§4; plan Endpoints).

List, create (idempotent by client `id`), retrieve, by-slug (US2); PATCH, members (US3);
DELETE (trash), archive, unarchive, restore, purge (US4).

Order of checks on detail routes: signed in + two-step → member (else 404) → role
(`ROLE_RULES["projects.project"]`, else 403) → archived lock (409 `project_archived`, research
R14) → body. `restore/` and `purge/` instead find the universe among those the caller **owns**,
trashed included (plan "Performance & Security"), else 404.
"""

from typing import Any

from django.db.models import Case, IntegerField, QuerySet, Value, When
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from core.errors import DomainError
from core.permissions import ProjectRolePermission, SignedInWithMFA
from core.revision import require_revision
from core.views import ARCHIVED_DETAIL, IdempotentCreateMixin, ProjectScopedViewSet
from projects import services
from projects.filters import ProjectFilter
from projects.models import Project, ProjectMember
from projects.selectors import (
    project_by_slug,
    project_for_user,
    projects_for_user,
    visible_projects,
)
from projects.serializers import (
    MemberSerializer,
    ProjectCreateSerializer,
    ProjectListItemSerializer,
    ProjectPurgeSerializer,
    ProjectSerializer,
    ProjectUpdateSerializer,
)
from projects.services import create_project

TAGS = ["projects"]
ORDERING_CHOICES = ["title", "-title", "updated_at", "-updated_at"]
ORDERING_PARAMETER = OpenApiParameter(
    "ordering",
    str,
    OpenApiParameter.QUERY,
    enum=ORDERING_CHOICES,
    description="Sort order (default `-updated_at`). Other values are ignored.",
)


class ProjectViewSet(
    IdempotentCreateMixin, mixins.ListModelMixin, viewsets.GenericViewSet[Project]
):
    """Universes of the signed-in user.

    - list/create: signed in with two-step; rows are the user's memberships;
    - detail routes (`/projects/{project_id}/…`): member only (else 404, identical body for
      missing, not a member and trashed), then `ROLE_RULES["projects.project"]`.
    """

    permission_resource = "projects.project"
    permission_letter: str | None = None  # named actions: @action(..., permission_letter="u")
    lookup_url_kwarg = "project_id"
    lookup_value_converter = "uuid"
    serializer_class = ProjectSerializer
    create_serializer_class = ProjectCreateSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = ProjectFilter
    ordering_fields = ["title", "updated_at"]
    ordering = ["-updated_at"]

    # owner-only actions on a universe that may be in Trash: looked up by ownership, not role
    OWNER_LOOKUP_ACTIONS = frozenset({"restore", "purge"})
    # unsafe actions still allowed on an archived universe (spec FR-016, T051)
    ALLOWED_WHEN_ARCHIVED = frozenset({"archive", "unarchive", "destroy"})

    def get_permissions(self) -> list[BasePermission]:
        if self.detail and self.action not in self.OWNER_LOOKUP_ACTIONS:
            return [SignedInWithMFA(), ProjectRolePermission()]
        return [SignedInWithMFA()]

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        super().initial(request, *args, **kwargs)  # sign-in, two-step, membership, role
        if (
            self.detail
            and request.method not in SAFE_METHODS
            and self.action not in self.OWNER_LOOKUP_ACTIONS | self.ALLOWED_WHEN_ARCHIVED
            and self.get_object().archived_at is not None
        ):
            raise DomainError("project_archived", ARCHIVED_DETAIL, status=409)

    def get_serializer_class(self) -> type[BaseSerializer[Any]]:
        if self.action == "list":
            return ProjectListItemSerializer
        return ProjectSerializer

    def get_queryset(self) -> QuerySet[Project]:
        if getattr(self, "swagger_fake_view", False):  # schema generation: no request user
            return Project.objects.none()
        # list: the FilterSet applies trashed/archived/q (contracts/api.md §4)
        return visible_projects(self.request.user)

    def get_object(self) -> Project:
        cached: Project | None = getattr(self, "_project", None)
        if cached is not None:
            return cached
        project = project_for_user(self.request.user, self.kwargs[self.lookup_url_kwarg])
        if project is None:
            raise NotFound()
        self._project = project
        return project

    def get_owned_object(self, *, trashed_only: bool) -> Project:
        """restore/purge: a universe the caller owns (trashed included), else 404."""
        queryset = Project.all_objects.filter(
            pk=self.kwargs[self.lookup_url_kwarg], owner_id=self.request.user.pk
        )
        if trashed_only:
            queryset = queryset.filter(deleted_at__isnull=False)
        project = queryset.first()
        if project is None:
            raise NotFound()
        return project

    def _detail(self, project: Project) -> Response:
        fresh = project_for_user(self.request.user, project.pk) or project
        return Response(self.get_serializer(fresh).data)

    def get_project_role(self) -> str:
        """For `ProjectRolePermission` on detail routes."""
        return str(self.get_object().my_role)  # type: ignore[attr-defined]

    # ── idempotent create (research R15): scope = universes the caller owns ──────────────

    def get_idempotency_scope(self) -> QuerySet[Project]:
        user = self.request.user
        return projects_for_user(user, archived=None).filter(owner_id=user.pk)

    def perform_idempotent_create(self, validated_data: dict[str, Any]) -> Project:
        project = create_project(owner=self.request.user, **validated_data)
        return self.get_idempotency_scope().get(pk=project.pk)  # with `my_role`

    @extend_schema(
        operation_id="projects_list",
        tags=TAGS,
        summary="My universes",
        description=(
            "Universes the caller is a member of; cursor-paginated. Default: active ones. "
            "`archived=true`: archived ones. `trashed=true`: universes the caller owns that are "
            "in Trash, with `purge_after`. Rows never include long text."
        ),
        parameters=[ORDERING_PARAMETER],
        responses={200: ProjectListItemSerializer(many=True)},
    )
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().list(request, *args, **kwargs)

    @extend_schema(
        operation_id="projects_create",
        tags=TAGS,
        summary="Create a universe",
        description=(
            "The caller becomes its owner; the slug comes from the title. Sending the same "
            "client `id` again with the same content returns 200 with the universe; other "
            "content (or an id used elsewhere) → 409 `id_conflict`. `film` → 422 "
            "`module_not_available`."
        ),
        request=ProjectCreateSerializer,
        responses={201: ProjectSerializer, 200: ProjectSerializer},
    )
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().create(request, *args, **kwargs)

    @extend_schema(
        operation_id="projects_retrieve",
        tags=TAGS,
        summary="One universe",
        description="Members only; missing, not a member and trashed all answer the same 404.",
        responses={200: ProjectSerializer},
    )
    def retrieve(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return Response(self.get_serializer(self.get_object()).data)

    @extend_schema(
        operation_id="projects_by_slug_retrieve",
        tags=TAGS,
        summary="Resolve a universe from its URL slug",
        description=(
            "Among the universes the caller is a member of, preferring one they own. "
            "Trashed universes and non-members → 404."
        ),
        parameters=[OpenApiParameter("slug", str, OpenApiParameter.PATH)],
        responses={200: ProjectSerializer},
    )
    @action(detail=False, methods=["get"], url_path="by-slug/<slug:slug>", url_name="by-slug")
    def by_slug(self, request: Request, slug: str, *args: Any, **kwargs: Any) -> Response:
        project = project_by_slug(request.user, slug)
        if project is None:
            raise NotFound()
        return Response(self.get_serializer(project).data)

    @extend_schema(
        operation_id="projects_partial_update",
        tags=TAGS,
        summary="Edit a universe",
        description=(
            "Owner only. `revision` is required (missing → 400 `revision_required`; stale → 409 "
            "`revision_conflict` with the stored universe as `current`). Taken slug → 409 "
            "`slug_taken`; bad rich text → 422 `richtext_invalid`; archived → 409 "
            "`project_archived`. `description_text` is computed from `description_json`."
        ),
        request=ProjectUpdateSerializer,
        responses={200: ProjectSerializer},
    )
    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        project = self.get_object()
        revision = require_revision(request.data)
        incoming = ProjectUpdateSerializer(data=request.data, partial=True)
        incoming.is_valid(raise_exception=True)
        fields = {k: v for k, v in incoming.validated_data.items() if k != "revision"}
        updated = services.update_project(project, request.user, revision, **fields)
        return self._detail(updated)

    @extend_schema(
        operation_id="projects_destroy",
        tags=TAGS,
        summary="Move a universe to Trash",
        description="Owner only. Restorable for `settings.trash_days` (30) days.",
        responses={204: None},
    )
    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        services.trash_project(self.get_object(), request.user)
        return Response(status=204)

    @extend_schema(
        operation_id="projects_archive",
        tags=TAGS,
        summary="Archive a universe",
        description="Owner only. Archived universes are read-only until unarchived.",
        request=None,
        responses={200: ProjectSerializer},
    )
    @action(detail=True, methods=["post"], permission_letter="u")
    def archive(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return self._detail(services.archive_project(self.get_object(), request.user))

    @extend_schema(
        operation_id="projects_unarchive",
        tags=TAGS,
        summary="Unarchive a universe",
        description="Owner only.",
        request=None,
        responses={200: ProjectSerializer},
    )
    @action(detail=True, methods=["post"], permission_letter="u")
    def unarchive(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return self._detail(services.unarchive_project(self.get_object(), request.user))

    @extend_schema(
        operation_id="projects_restore",
        tags=TAGS,
        summary="Restore a universe from Trash",
        description=(
            "Owner only (others and unknown ids → 404). Comes back as it was (archived stays "
            "archived). Restoring a universe that is not in Trash changes nothing."
        ),
        request=None,
        responses={200: ProjectSerializer},
    )
    @action(detail=True, methods=["post"])
    def restore(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        project = services.restore_project(self.get_owned_object(trashed_only=False), request.user)
        return self._detail(project)

    @extend_schema(
        operation_id="projects_purge",
        tags=TAGS,
        summary="Delete a universe in Trash forever",
        description=(
            "Owner only, universe must be in Trash (else 404). `confirm_title` must equal the "
            "title exactly (after NFC; case and spaces count), else 422 "
            "`purge_confirmation_mismatch`."
        ),
        request=ProjectPurgeSerializer,
        responses={204: None},
    )
    @action(detail=True, methods=["post"])
    def purge(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        project = self.get_owned_object(trashed_only=True)
        incoming = ProjectPurgeSerializer(data=request.data)
        incoming.is_valid(raise_exception=True)
        services.purge_project(project, request.user, incoming.validated_data["confirm_title"])
        return Response(status=204)


class ProjectMemberViewSet(ProjectScopedViewSet):
    """`GET /projects/{project_id}/members/` — a plain array (docs/13-api.md §2, §7.1).

    The caller's own membership is found in the same query as the list (one query in all)."""

    permission_resource = "projects.member"
    serializer_class = MemberSerializer
    pagination_class = None
    queryset = ProjectMember.objects.none()

    def get_membership(self) -> Any:
        cached = getattr(self, "_membership", None)
        if cached is not None:
            return cached
        owner_first = Case(
            When(role="owner", then=Value(0)), default=Value(1), output_field=IntegerField()
        )
        members = list(
            ProjectMember.objects.select_related("user", "project")
            .filter(
                project_id=str(self.kwargs.get(self.project_url_kwarg)),
                project__deleted_at__isnull=True,
            )
            .order_by(owner_first, "created_at", "id")
        )
        mine = next((m for m in members if m.user_id == self.request.user.pk), None)
        if mine is None:
            raise NotFound()
        self._members = members
        self._membership = mine
        return mine

    @extend_schema(
        operation_id="project_members_list",
        tags=TAGS,
        summary="Members of a universe",
        description="Every member sees each member's name and email. Owner first.",
        responses={200: MemberSerializer(many=True)},
    )
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        self.get_membership()
        return Response(self.get_serializer(self._members, many=True).data)
