from typing import Any

from django.apps import apps
from django.conf import settings
from django.db import IntegrityError, models
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, viewsets
from rest_framework.exceptions import NotFound
from rest_framework.permissions import SAFE_METHODS, AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.errors import DomainError
from core.health import run_checks
from core.permissions import ProjectRolePermission, SignedInWithMFA
from core.serializers import HealthSerializer

ARCHIVED_DETAIL = "This universe is archived. Unarchive it to make changes."
ID_CONFLICT_DETAIL = "This id is already used for something else."


class HealthView(APIView):
    """Liveness and readiness for hc-watch and the gate (home-cloud Contract "Health checks")."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        operation_id="health_retrieve",
        tags=["core"],
        auth=[],
        responses={200: HealthSerializer, 503: HealthSerializer},
    )
    def get(self, request: Request) -> Response:
        checks = run_checks()
        healthy = all(value == "ok" for value in checks.values())
        body = {
            "status": "ok" if healthy else "error",
            "checks": checks,
            "version": settings.APP_VERSION,
        }
        return Response(body, status=200 if healthy else 503)


class ProjectScopedViewSet(viewsets.GenericViewSet[Any]):
    """Base for every `/api/v1/projects/{project_id}/…` viewset (docs/13-api.md §1, §6).

    - loads the project and the caller's role from the URL in one query; missing, trashed or
      not a member → 404 (identical body);
    - `get_queryset()` is filtered by that project;
    - `ProjectRolePermission` checks `ROLE_RULES[permission_resource]` for the action's letter;
    - archived universe: unsafe methods → 409 `project_archived` unless the action sets
      `allowed_when_archived=True` (`@action(..., allowed_when_archived=True)`), research R14.
    """

    permission_classes = [SignedInWithMFA, ProjectRolePermission]
    permission_resource: str = ""
    project_url_kwarg = "project_id"
    # named actions declare these: @action(..., permission_letter="u", allowed_when_archived=True)
    permission_letter: str | None = None
    allowed_when_archived = False

    def get_membership(self) -> Any:
        cached = getattr(self, "_membership", None)
        if cached is not None:
            return cached
        member_model = apps.get_model("projects", "ProjectMember")
        membership = (
            member_model.objects.select_related("project")
            .filter(
                project_id=str(self.kwargs.get(self.project_url_kwarg)),
                project__deleted_at__isnull=True,
                user_id=str(self.request.user.pk),
            )
            .first()
        )
        if membership is None:
            raise NotFound()
        self._membership = membership
        return membership

    @property
    def project(self) -> Any:
        return self.get_membership().project

    def get_project_role(self) -> str:
        return str(self.get_membership().role)

    def get_queryset(self) -> models.QuerySet[Any]:
        queryset = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):  # schema generation: no request user
            return queryset.none()
        return queryset.filter(project=self.project)

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        super().initial(request, *args, **kwargs)  # authentication, MFA, membership, role
        if (
            request.method not in SAFE_METHODS
            and self.project.archived_at is not None
            and not self.allowed_when_archived
        ):
            raise DomainError("project_archived", ARCHIVED_DETAIL, status=409)


class IdempotentCreateMixin:
    """Create with a client-chosen `id` (docs/13-api.md §1; research R15).

    Same `id` again with the same content → 200 + the stored object; with other content, or an
    `id` used outside this scope → 409 `id_conflict` (never reveals the other row).
    Views set `create_serializer_class` (input) and implement `perform_idempotent_create()`,
    which calls the service. `get_serializer_class()` is the output serializer.
    """

    create_serializer_class: type[serializers.Serializer[Any]] | None = None

    def get_idempotency_scope(self) -> models.QuerySet[Any]:
        return self.get_queryset()  # type: ignore[attr-defined]

    def perform_idempotent_create(self, validated_data: dict[str, Any]) -> models.Model:
        raise NotImplementedError

    def _output(self, obj: models.Model) -> Any:
        return self.get_serializer(obj).data  # type: ignore[attr-defined]

    def _same_content(self, existing: models.Model, incoming: serializers.Serializer[Any]) -> bool:
        stored = self._output(existing)
        sent = incoming.data
        keys = [k for k in incoming.initial_data if k != "id" and k in stored and k in sent]
        return all(stored[k] == sent[k] for k in keys)

    def _replay(self, client_id: Any, incoming: serializers.Serializer[Any]) -> Response | None:
        existing = self.get_idempotency_scope().filter(pk=client_id).first()
        if existing is not None:
            if self._same_content(existing, incoming):
                return Response(self._output(existing), status=200)
            raise DomainError("id_conflict", ID_CONFLICT_DETAIL, field="id", status=409)
        model = self.get_idempotency_scope().model
        if model._base_manager.filter(pk=client_id).exists():
            raise DomainError("id_conflict", ID_CONFLICT_DETAIL, field="id", status=409)
        return None

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        input_class = (
            self.create_serializer_class or self.get_serializer_class()  # type: ignore[attr-defined]
        )
        context = self.get_serializer_context()  # type: ignore[attr-defined]
        incoming = input_class(data=request.data, context=context)
        incoming.is_valid(raise_exception=True)
        client_id = incoming.validated_data.get("id")
        if client_id is not None:
            replay = self._replay(client_id, incoming)
            if replay is not None:
                return replay
        try:
            obj = self.perform_idempotent_create(dict(incoming.validated_data))
        except IntegrityError:
            # a concurrent request with the same id won the race
            if client_id is None:
                raise
            replay = self._replay(client_id, incoming)
            if replay is None:
                raise
            return replay
        return Response(self._output(obj), status=201)
