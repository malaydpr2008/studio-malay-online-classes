"""Background jobs: model, helpers and endpoints (docs/domain/08-jobs-exports-imports.md §1;
data-model.md §5; docs/13-api.md §7.1; spec US6-4, D9)."""

import uuid
from datetime import timedelta
from urllib.parse import unquote

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from core import jobs
from core.choices import JobKind, JobStatus
from core.models import BackgroundJob
from core.tests.factories import BackgroundJobFactory
from core.views import content_disposition
from projects.models import Project

pytestmark = pytest.mark.django_db

NOT_FOUND = {"type": "not_found", "code": "not_found", "detail": "Not found.", "fields": {}}


# ── model and helpers ─────────────────────────────────────────────────────────────────────


def test_eleven_kinds_and_five_statuses():
    assert JobKind.values == [
        "search_replace",
        "export",
        "manuscript_import",
        "folder_export",
        "folder_import_analyze",
        "folder_import_apply",
        "entity_merge",
        "entity_purge_mentions",
        "continuity_full",
        "label_recompute",
        "comic_render",
    ]
    assert JobStatus.values == ["queued", "running", "succeeded", "failed", "cancelled"]


def test_create_job_defaults(project_factory):
    project = project_factory()
    job = jobs.create_job(project, project.owner, "export", {"export_kind": "work_pdf"})
    job.refresh_from_db()
    assert (job.status, job.progress, job.params, job.result) == (
        "queued",
        0,
        {"export_kind": "work_pdf"},
        {},
    )
    assert job.requested_by == project.owner and job.started_at is None
    assert (job.error_code, job.error_message, job.output_filename) == ("", "", "")
    assert job.output_size_bytes is None and job.expires_at is None


def test_unknown_kind_is_refused(project_factory):
    with pytest.raises(ValueError):
        jobs.create_job(project_factory(), None, "video_render")


@pytest.mark.parametrize("progress", [-1, 101])
def test_progress_range_is_checked_by_the_database(progress):
    with pytest.raises(IntegrityError), transaction.atomic():
        BackgroundJob.objects.create(job_kind="export", progress=progress)


def test_project_may_be_null_and_requester_is_set_null(user_factory):
    user = user_factory()
    job = jobs.create_job(None, user, "folder_import_apply")
    user.delete()
    job.refresh_from_db()
    assert job.project is None and job.requested_by is None


def test_jobs_cascade_with_their_universe(project_factory):
    project = project_factory()
    job = jobs.create_job(project, project.owner, "export")
    Project.all_objects.filter(pk=project.pk).delete()
    assert not BackgroundJob.objects.filter(pk=job.pk).exists()


def test_lifecycle_success_with_output(project_factory):
    project = project_factory()
    job = jobs.create_job(project, project.owner, "export")
    jobs.start(job)
    assert job.status == "running" and job.started_at is not None
    jobs.set_progress(job, 40)
    jobs.set_progress(job, 140)
    assert job.progress == 100
    jobs.succeed(job, {"pages": 3}, output_filename="Aryavarta.pdf", size=1234)
    job.refresh_from_db()
    assert (job.status, job.progress, job.result) == ("succeeded", 100, {"pages": 3})
    assert (job.output_filename, job.output_size_bytes) == ("Aryavarta.pdf", 1234)
    assert job.expires_at is not None and job.finished_at is not None
    assert job.expires_at - job.finished_at == timedelta(days=7)
    assert jobs.is_downloadable(job)
    assert jobs.output_relative_path(job) == f"{project.pk}/jobs/{job.pk}/Aryavarta.pdf"


def test_failure_keeps_code_and_message(project_factory):
    job = jobs.create_job(project_factory(), None, "export")
    jobs.start(job)
    jobs.fail(job, "export_failed", "The PDF could not be made.")
    job.refresh_from_db()
    assert (job.status, job.error_code, job.error_message) == (
        "failed",
        "export_failed",
        "The PDF could not be made.",
    )
    assert job.finished_at is not None and not jobs.is_downloadable(job)


def test_cancel_queued_and_running_but_not_finished(project_factory):
    project = project_factory()
    queued = jobs.create_job(project, None, "export")
    running = jobs.start(jobs.create_job(project, None, "export"))
    done = jobs.succeed(jobs.start(jobs.create_job(project, None, "export")))
    assert jobs.cancel(queued, None).status == "cancelled"
    assert jobs.cancel(running, None).status == "cancelled"
    assert jobs.cancel(done, None).status == "succeeded"
    # a cancelled job never starts, succeeds or moves on
    assert jobs.start(queued).status == "cancelled"
    assert jobs.succeed(queued).status == "cancelled"
    assert jobs.set_progress(queued, 50).progress == 0


@pytest.mark.parametrize("name", ["..", ".", "a/b.pdf", "../x.pdf", "a\\b.pdf", "x" * 256])
def test_unsafe_output_names_are_refused(project_factory, name):
    job = jobs.start(jobs.create_job(project_factory(), None, "export"))
    with pytest.raises(ValueError):
        jobs.succeed(job, output_filename=name)


def test_expired_output_is_not_downloadable(project_factory):
    job = jobs.succeed(
        jobs.start(jobs.create_job(project_factory(), None, "export")), output_filename="a.pdf"
    )
    job.expires_at = timezone.now() - timedelta(seconds=1)
    assert not jobs.is_downloadable(job)
    assert jobs.MAX_RUNNING_PER_PROJECT == 2


def test_content_disposition_is_rfc6266():
    header = content_disposition("आर्यावर्त — Book 1.pdf")
    assert header.startswith('attachment; filename="')
    ascii_part = header.split('filename="')[1].split('"')[0]
    assert ascii_part.isascii() and ascii_part.endswith("Book 1.pdf")
    encoded = header.split("filename*=UTF-8''")[1]
    assert unquote(encoded) == "आर्यावर्त — Book 1.pdf"
    assert content_disposition("आर्य.pdf").startswith('attachment; filename=".pdf";')
    assert 'filename="download"' in content_disposition("आर्य")
    assert '"' not in content_disposition('a"b;c.pdf').split('filename="')[1].split('"; ')[0]


# ── endpoints ────────────────────────────────────────────────────────────────────────────


def job_url(job, suffix="", project=None):
    return f"/api/v1/projects/{(project or job.project).id}/jobs/{job.id}/{suffix}"


JOB_KEYS = {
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
}


@pytest.fixture
def project(project_factory):
    return project_factory(title="Aryavarta")


@pytest.mark.parametrize("role", ["owner", "editor", "illustrator", "reader"])
def test_every_role_reads_a_job(project, member, api_client_for, role):
    job = BackgroundJobFactory.create(project=project, requested_by=project.owner)
    response = api_client_for(member(project, role)).get(job_url(job))
    assert response.status_code == 200
    body = response.json()
    assert set(body) == JOB_KEYS
    assert (body["id"], body["project"], body["requested_by"]) == (
        str(job.id),
        str(project.id),
        str(project.owner.id),
    )
    assert body["download_url"] is None


def test_job_of_another_universe_is_404(project, project_factory, api_client_for):
    elsewhere = BackgroundJobFactory.create(project=project_factory(owner=project.owner))
    client = api_client_for(project.owner)
    for suffix in ("", "download/"):
        assert client.get(job_url(elsewhere, suffix, project=project)).json() == NOT_FOUND
    assert client.post(job_url(elsewhere, "cancel/", project=project)).json() == NOT_FOUND
    assert client.get(job_url(BackgroundJob(id=uuid.uuid4()), project=project)).json() == (
        NOT_FOUND
    )


def succeeded(project, name="Aryavarta.pdf", **fields):
    job = BackgroundJobFactory.create(project=project)
    jobs.succeed(jobs.start(job), output_filename=name, size=10)
    for key, value in fields.items():
        setattr(job, key, value)
    job.save()
    return job


def test_download_uses_x_accel_redirect(project, member, api_client_for):
    job = succeeded(project, name="आर्यावर्त.pdf")
    client = api_client_for(member(project, "reader"))
    body = client.get(job_url(job)).json()
    assert body["download_url"] == f"/api/v1/projects/{project.id}/jobs/{job.id}/download/"
    response = client.get(body["download_url"])
    assert response.status_code == 200
    assert response.content == b""
    accel = response["X-Accel-Redirect"]
    assert accel.startswith(f"/internal-media/{project.id}/jobs/{job.id}/")
    assert unquote(accel).endswith("/आर्यावर्त.pdf")
    assert response["Content-Type"] == "application/pdf"
    assert response["Content-Disposition"].startswith("attachment;")
    assert "filename*=UTF-8''" in response["Content-Disposition"]
    assert "no-store" in response["Cache-Control"]


@pytest.mark.parametrize("state", ["queued", "running", "failed", "no_file", "expired"])
def test_download_404_unless_ready(project, api_client_for, state):
    if state == "no_file":
        job = BackgroundJobFactory.create(project=project)
        jobs.succeed(jobs.start(job))
    elif state == "expired":
        job = succeeded(project, expires_at=timezone.now() - timedelta(minutes=1))
    else:
        job = BackgroundJobFactory.create(project=project, status=state)
    client = api_client_for(project.owner)
    assert client.get(job_url(job, "download/")).json() == NOT_FOUND
    assert client.get(job_url(job)).json()["download_url"] is None


@pytest.mark.parametrize(
    ("role", "own", "status"),
    [
        ("owner", False, 200),
        ("editor", False, 200),
        ("illustrator", False, 403),
        ("reader", False, 403),
        ("illustrator", True, 200),
        ("reader", True, 200),
    ],
)
def test_cancel_rules(project, member, api_client_for, role, own, status):
    user = member(project, role)
    job = BackgroundJobFactory.create(project=project, requested_by=user if own else project.owner)
    response = api_client_for(user).post(job_url(job, "cancel/"))
    assert response.status_code == status
    job.refresh_from_db()
    assert job.status == ("cancelled" if status == 200 else "queued")
    if status == 200:
        assert response.json()["status"] == "cancelled"


def test_cancel_of_a_finished_job_is_200_unchanged(project, api_client_for):
    job = succeeded(project)
    response = api_client_for(project.owner).post(job_url(job, "cancel/"))
    assert (response.status_code, response.json()["status"]) == (200, "succeeded")


def test_cancel_works_in_an_archived_universe(project, api_client_for):
    job = BackgroundJobFactory.create(project=project)
    Project.all_objects.filter(pk=project.pk).update(archived_at=timezone.now())
    assert api_client_for(project.owner).post(job_url(job, "cancel/")).status_code == 200
