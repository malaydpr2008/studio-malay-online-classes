import mimetypes
import unicodedata
from typing import Any
from urllib.parse import quote

from django.apps import apps
from django.conf import settings
from django.db import IntegrityError, models
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import SAFE_METHODS, AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core import jobs, trash
from core.errors import DomainError
from core.health import run_checks
from core.models import BackgroundJob
from core.permissions import ProjectRolePermission, SignedInWithMFA, role_allows, role_hides
from core.serializers import (
    HealthSerializer,
    JobSerializer,
    TrashActionSerializer,
    TrashItemSerializer,
)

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


# ── background jobs (docs/13-api.md §7.1; docs/domain/08-jobs-exports-imports.md §1) ─────


def content_disposition(filename: str) -> str:
    """`attachment` with an ASCII fallback and the exact UTF-8 name (RFC 6266 / RFC 5987)."""
    ascii_name = unicodedata.normalize("NFKD", filename).encode("ascii", "ignore").decode("ascii")
    ascii_name = "".join(c for c in ascii_name if c.isprintable() and c not in '"\\;')
    ascii_name = ascii_name.strip() or "download"
    return f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(filename, safe='')}"


class JobViewSet(mixins.RetrieveModelMixin, ProjectScopedViewSet):
    """`/projects/{project_id}/jobs/{job_id}/…`. A job of another universe → 404."""

    permission_resource = "core.job"
    queryset = BackgroundJob.objects.all()
    serializer_class = JobSerializer
    lookup_url_kwarg = "job_id"
    lookup_value_converter = "uuid"

    @extend_schema(
        operation_id="jobs_retrieve",
        tags=["core"],
        summary="One background job",
        responses={200: JobSerializer},
    )
    def retrieve(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        operation_id="jobs_download",
        tags=["core"],
        summary="Download a job's output file",
        description=(
            "Only while the job has succeeded, has an output file and has not expired; else "
            "404. The file itself is sent by the web server (`X-Accel-Redirect`)."
        ),
        responses={
            (200, "application/octet-stream"): OpenApiResponse(
                response=OpenApiTypes.BINARY, description="The output file."
            )
        },
    )
    @action(detail=True, methods=["get"], permission_letter="r")
    def download(self, request: Request, *args: Any, **kwargs: Any) -> HttpResponse:
        job = self.get_object()
        if not jobs.is_downloadable(job):
            raise NotFound()
        filename = job.output_filename
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        response = HttpResponse(content_type=content_type)
        relative = jobs.output_relative_path(job)
        response["X-Accel-Redirect"] = "/internal-media/" + quote(relative)
        response["Content-Disposition"] = content_disposition(filename)
        response["Cache-Control"] = "private, no-store"
        return response

    @extend_schema(
        operation_id="jobs_cancel",
        tags=["core"],
        summary="Cancel a background job",
        description=(
            "Owner, editor, or the member who started the job (else 403). A finished job is "
            "returned unchanged (200)."
        ),
        request=None,
        responses={200: JobSerializer},
    )
    @action(
        detail=True,
        methods=["post"],
        permission_letter="r",  # `x`, or the requester: checked below (spec D9)
        allowed_when_archived=True,
    )
    def cancel(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        job = self.get_object()
        may_cancel = role_allows(self.get_project_role(), "core.job", "x") or (
            job.requested_by_id is not None and job.requested_by_id == request.user.pk
        )
        if not may_cancel:
            raise PermissionDenied()
        return Response(self.get_serializer(jobs.cancel(job, request.user)).data)


# ── per-universe Trash (data-model.md §6; docs/13-api.md §6-§7.1) ─────────────────────────


def _unknown_kind() -> ValidationError:
    return ValidationError({"kind": ["Unknown kind."]})


class TrashViewSet(ProjectScopedViewSet):
    """`/projects/{project_id}/trash/`: trashed items of the registered kinds (none in 001).

    Every action needs `core.trash` read (readers → 403); restore then needs `d` and purge `p`
    on the kind's own resource."""

    permission_resource = "core.trash"
    serializer_class = TrashItemSerializer
    pagination_class = None
    queryset = BackgroundJob.objects.none()  # unused: items come from the registry

    def _kind_and_object(self, letter: str) -> tuple[trash.TrashKind, Any]:
        body = TrashActionSerializer(data=self.request.data)
        body.is_valid(raise_exception=True)
        kind = trash.get_kind(body.validated_data["kind"])
        if kind is None:
            raise _unknown_kind()
        role = self.get_project_role()
        if role_hides(role, kind.resource):
            raise NotFound()
        if not role_allows(role, kind.resource, letter):
            raise PermissionDenied()
        obj = trash.trashed_rows(kind, self.project).filter(pk=body.validated_data["id"]).first()
        if obj is None:
            raise NotFound()
        return kind, obj

    @extend_schema(
        operation_id="trash_list",
        tags=["core"],
        summary="Trashed items of a universe",
        description="Array, newest first. Empty until later slices register kinds.",
        parameters=[
            OpenApiParameter(
                "kind", str, OpenApiParameter.QUERY, description="Only this kind (e.g. a key)."
            )
        ],
        responses={200: TrashItemSerializer(many=True)},
    )
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        kind = request.query_params.get("kind") or None
        if kind is not None and trash.get_kind(kind) is None:
            raise _unknown_kind()
        role = self.get_project_role()
        items = [
            item
            for item in trash.list_trash(self.project, kind)
            if not role_hides(role, trash.REGISTRY[item.kind].resource)
        ]
        return Response(self.get_serializer(items, many=True).data)

    @extend_schema(
        operation_id="trash_restore",
        tags=["core"],
        summary="Restore a trashed item",
        request=TrashActionSerializer,
        responses={200: TrashItemSerializer},
    )
    @action(detail=False, methods=["post"], permission_letter="r")
    def restore(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        kind, obj = self._kind_and_object("d")
        kind.restore(obj, request.user)
        obj.refresh_from_db()
        return Response(self.get_serializer(trash.entry(kind, obj)).data)

    @extend_schema(
        operation_id="trash_purge",
        tags=["core"],
        summary="Delete a trashed item forever",
        request=TrashActionSerializer,
        responses={204: None},
    )
    @action(detail=False, methods=["post"], permission_letter="r")
    def purge(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        kind, obj = self._kind_and_object("p")
        kind.purge(obj, request.user)
        return Response(status=204)
