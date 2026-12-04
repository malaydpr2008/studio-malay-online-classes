"""Test-only scoped viewsets (core/tests/urls.py) for `ProjectScopedViewSet`."""

from typing import Any

from django.utils import timezone
from rest_framework import mixins, serializers
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from core.revision import require_revision, update_with_revision
from core.tests.models import ScopedNote
from core.views import IdempotentCreateMixin, ProjectScopedViewSet


class ScopedNoteSerializer(serializers.ModelSerializer[ScopedNote]):
    class Meta:
        model = ScopedNote
        fields = ["id", "title", "revision"]
        read_only_fields = fields


class ScopedNoteCreateSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField(required=False)
    title = serializers.CharField(max_length=100)


class ScopedNoteViewSet(
    IdempotentCreateMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    ProjectScopedViewSet,
):
    queryset = ScopedNote.objects.all()
    serializer_class = ScopedNoteSerializer
    create_serializer_class = ScopedNoteCreateSerializer
    permission_resource = "manuscript.structure"

    def perform_idempotent_create(self, validated_data: dict[str, Any]) -> ScopedNote:
        return ScopedNote.objects.create(project=self.project, **validated_data)

    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        note = self.get_object()
        data: Any = request.data
        expected = require_revision(data)
        note = update_with_revision(note, expected, title=data.get("title", note.title))
        return Response(self.get_serializer(note).data)

    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        note = self.get_object()
        note.deleted_at = timezone.now()
        note.save(update_fields=["deleted_at"])
        return Response(status=204)

    @action(detail=False, methods=["post"], permission_letter="u", allowed_when_archived=True)
    def ping(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return Response({"ok": True})

    @action(detail=False, methods=["post"], permission_letter="p")
    def special(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return Response({"ok": True})


class SecretNoteViewSet(mixins.ListModelMixin, ProjectScopedViewSet):
    queryset = ScopedNote.objects.all()
    serializer_class = ScopedNoteSerializer
    permission_resource = "knowledge.secret"
