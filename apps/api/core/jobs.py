"""Background job helpers (docs/domain/08-jobs-exports-imports.md §1; data-model.md §5).

A Celery task receives only the job id, loads the job, calls `start`, does the work with
`set_progress` at least every 10 %, and ends with `succeed` or `fail` (in a `finally`-safe way).
No job kinds run in Slice 001; exports, imports and renders arrive in later slices.
"""

from datetime import timedelta
from pathlib import Path
from typing import Any

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from core.choices import FINISHED_JOB_STATUSES, JobKind, JobStatus
from core.models import BackgroundJob

MAX_RUNNING_PER_PROJECT = 2  # extra jobs stay queued (RAM budget; used from Slice 003)
DEFAULT_OUTPUT_TTL_DAYS = 7


def create_job(
    project: Any, user: Any, kind: str, params: dict[str, Any] | None = None
) -> BackgroundJob:
    if kind not in JobKind.values:
        raise ValueError(f"unknown job kind {kind!r}")
    return BackgroundJob.objects.create(
        project=project, requested_by=user, job_kind=kind, params=dict(params or {})
    )


def _save(job: BackgroundJob, *fields: str) -> BackgroundJob:
    job.save(update_fields=list(fields))
    return job


def start(job: BackgroundJob) -> BackgroundJob:
    """queued → running. A job cancelled meanwhile stays cancelled (the task should stop)."""
    if job.status != JobStatus.QUEUED:
        return job
    job.status = JobStatus.RUNNING
    job.started_at = timezone.now()
    return _save(job, "status", "started_at")


def set_progress(job: BackgroundJob, pct: int) -> BackgroundJob:
    """0-100, clamped; ignored once the job has finished."""
    if job.status in FINISHED_JOB_STATUSES:
        return job
    job.progress = max(0, min(100, int(pct)))
    return _save(job, "progress")


def safe_output_filename(name: str) -> str:
    """A bare file name (no folders, no `..`), at most 255 characters."""
    if (
        not name
        or len(name) > 255
        or name in {".", ".."}
        or "/" in name
        or "\\" in name
        or "\x00" in name
        or Path(name).name != name
    ):
        raise ValueError(f"unsafe output file name {name!r}")
    return name


def succeed(
    job: BackgroundJob,
    result: dict[str, Any] | None = None,
    output_filename: str | None = None,
    size: int | None = None,
    ttl_days: int = DEFAULT_OUTPUT_TTL_DAYS,
) -> BackgroundJob:
    """running → succeeded; with an output file, it can be downloaded until `expires_at`."""
    if job.status in FINISHED_JOB_STATUSES:
        return job
    now = timezone.now()
    job.status = JobStatus.SUCCEEDED
    job.progress = 100
    job.result = dict(result or {})
    job.finished_at = now
    if output_filename:
        job.output_filename = safe_output_filename(output_filename)
        job.output_size_bytes = size
        job.expires_at = now + timedelta(days=ttl_days)
    return _save(
        job,
        "status",
        "progress",
        "result",
        "finished_at",
        "output_filename",
        "output_size_bytes",
        "expires_at",
    )


def fail(job: BackgroundJob, code: str, message: str) -> BackgroundJob:
    """→ failed, with a stable code and a plain-English message for the owner."""
    if job.status in FINISHED_JOB_STATUSES:
        return job
    job.status = JobStatus.FAILED
    job.error_code = code[:64]
    job.error_message = message
    job.finished_at = timezone.now()
    return _save(job, "status", "error_code", "error_message", "finished_at")


def cancel(job: BackgroundJob, user: Any) -> BackgroundJob:
    """queued/running → cancelled; a finished job is returned unchanged. Who may cancel is
    checked by the view (owner, editor, or the requester; spec D9)."""
    if job.status in FINISHED_JOB_STATUSES:
        return job
    job.status = JobStatus.CANCELLED
    job.finished_at = timezone.now()
    return _save(job, "status", "finished_at")


def is_downloadable(job: BackgroundJob) -> bool:
    return bool(
        job.status == JobStatus.SUCCEEDED
        and job.output_filename
        and (job.expires_at is None or job.expires_at > timezone.now())
    )


def output_relative_path(job: BackgroundJob) -> str:
    """`<project_id>/jobs/<job_id>/<file>` under MEDIA_ROOT (and under /internal-media/)."""
    return f"{job.project_id}/jobs/{job.pk}/{safe_output_filename(job.output_filename)}"


def output_path(job: BackgroundJob) -> Path:
    return Path(settings.MEDIA_ROOT) / output_relative_path(job)


def running_count(project: Any) -> int:
    return BackgroundJob.objects.filter(project=project, status=JobStatus.RUNNING).count()


def expired_outputs() -> Any:
    """Jobs whose output files may be deleted (used by a later clean-up task)."""
    return BackgroundJob.objects.filter(~Q(output_filename=""), expires_at__lt=timezone.now())
