"""`/api/v1/projects/` (docs/13-api.md §7.1; contracts/api.md §3-§4; plan Endpoints).

US2: list, create (idempotent by client `id`), retrieve, by-slug. Later stories add PATCH,
DELETE, archive/unarchive/restore/purge and members.
"""

from typing import Any

from django.db.models import QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from core.permissions import ProjectRolePermission, SignedInWithMFA
from core.views import IdempotentCreateMixin
from projects.filters import ProjectFilter
from projects.models import Project
from projects.selectors import (
    project_by_slug,
    project_for_user,
    projects_for_user,
    visible_projects,
)
from projects.serializers import (
    ProjectCreateSerializer,
    ProjectListItemSerializer,
    ProjectSerializer,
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
    lookup_url_kwarg = "project_id"
    lookup_value_converter = "uuid"
    serializer_class = ProjectSerializer
    create_serializer_class = ProjectCreateSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_class = ProjectFilter
    ordering_fields = ["title", "updated_at"]
    ordering = ["-updated_at"]

    def get_permissions(self) -> list[BasePermission]:
        if self.detail:
            return [SignedInWithMFA(), ProjectRolePermission()]
        return [SignedInWithMFA()]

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
