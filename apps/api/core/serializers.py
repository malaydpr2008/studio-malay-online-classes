from typing import Any

from rest_framework import serializers

from core.models import BackgroundJob


class HealthChecksSerializer(serializers.Serializer[dict[str, str]]):
    database = serializers.ChoiceField(choices=["ok", "error"])
    redis = serializers.ChoiceField(choices=["ok", "error"])


class HealthSerializer(serializers.Serializer[dict[str, object]]):
    status = serializers.ChoiceField(choices=["ok", "error"])
    checks = HealthChecksSerializer()
    version = serializers.CharField()


class JobSerializer(serializers.ModelSerializer[BackgroundJob]):
    """`Job` (contracts/api.md §3): the stored fields plus `download_url`, set only while the
    output can be downloaded (succeeded, has a file, not expired)."""

    project = serializers.UUIDField(source="project_id", read_only=True, allow_null=True)
    requested_by = serializers.UUIDField(source="requested_by_id", read_only=True, allow_null=True)
    params = serializers.DictField(read_only=True)
    result = serializers.DictField(read_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = BackgroundJob
        fields = [
            "id",
            "project",
            "requested_by",
            "job_kind",
            "status",
            "progress",
            "params",
            "result",
            "error_code",
            "error_message",
            "output_filename",
            "output_size_bytes",
            "created_at",
            "started_at",
            "finished_at",
            "expires_at",
            "download_url",
        ]
        read_only_fields = fields

    def get_download_url(self, job: BackgroundJob) -> str | None:
        from core.jobs import is_downloadable

        if not is_downloadable(job):
            return None
        return f"/api/v1/projects/{job.project_id}/jobs/{job.pk}/download/"


class TrashItemSerializer(serializers.Serializer[dict[str, Any]]):
    """`TrashItem` (contracts/api.md §3)."""

    kind = serializers.CharField(read_only=True)
    id = serializers.UUIDField(read_only=True)
    title = serializers.CharField(read_only=True)
    deleted_at = serializers.DateTimeField(read_only=True, allow_null=True)


class TrashActionSerializer(serializers.Serializer[dict[str, Any]]):
    """`TrashAction` body of `trash/restore/` and `trash/purge/`."""

    kind = serializers.CharField(max_length=64)
    id = serializers.UUIDField()
