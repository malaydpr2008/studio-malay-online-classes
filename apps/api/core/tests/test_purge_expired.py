"""Nightly clean-up `core.tasks.purge_expired_trash` (research R11; spec US4-6, FR-017a)."""

from datetime import timedelta

import pytest
from django.conf import settings as django_settings
from django.utils import timezone

from core import tasks, trash
from core.tests.models import ScopedNote
from projects.models import Project
from projects.services import create_project

pytestmark = pytest.mark.django_db

NOW = timezone.now().replace(microsecond=0)


@pytest.fixture(autouse=True)
def frozen_now(monkeypatch):
    monkeypatch.setattr(tasks.timezone, "now", lambda: NOW)


@pytest.fixture(autouse=True)
def no_media_task(monkeypatch):
    from projects import tasks as project_tasks

    monkeypatch.setattr(project_tasks.delete_project_media, "delay", lambda project_id: None)


def trashed(owner, title, ago, **settings_changes):
    project = create_project(owner=owner, title=title)
    changes = {"deleted_at": NOW - ago}
    if settings_changes:
        changes["settings"] = {**project.settings, **settings_changes}
    Project.all_objects.filter(pk=project.pk).update(**changes)
    return project


def alive(project):
    return Project.all_objects.filter(pk=project.pk).exists()


def test_schedule_names_the_task():
    entry = django_settings.CELERY_BEAT_SCHEDULE["purge-expired-trash"]
    assert entry["task"] == "core.tasks.purge_expired_trash"
    assert tasks.purge_expired_trash.name == "core.tasks.purge_expired_trash"


def test_30_days_plus_goes_29_days_stays(mfa_user, django_capture_on_commit_callbacks):
    old = trashed(mfa_user, "Old", timedelta(days=30, seconds=1))
    young = trashed(mfa_user, "Young", timedelta(days=29))
    boundary = trashed(mfa_user, "Boundary", timedelta(days=30))  # not strictly earlier
    active = create_project(owner=mfa_user, title="Active")
    with django_capture_on_commit_callbacks(execute=True):
        counts = tasks.purge_expired_trash.delay().get()
    assert counts == {"projects": 1, "items": 0, "errors": 0}
    assert not alive(old)
    assert alive(young) and alive(boundary) and alive(active)


def test_uses_each_universes_trash_days(mfa_user):
    short = trashed(mfa_user, "Short", timedelta(days=8), trash_days=7)
    long = trashed(mfa_user, "Long", timedelta(days=40), trash_days=60)
    tasks.purge_expired()
    assert not alive(short) and alive(long)


def test_archived_and_trashed_is_purged_too(mfa_user):
    project = trashed(mfa_user, "Old", timedelta(days=31))
    Project.all_objects.filter(pk=project.pk).update(archived_at=NOW - timedelta(days=90))
    tasks.purge_expired()
    assert not alive(project)


def test_queues_media_removal(mfa_user, monkeypatch, django_capture_on_commit_callbacks):
    from projects import tasks as project_tasks

    queued: list[str] = []
    monkeypatch.setattr(project_tasks.delete_project_media, "delay", queued.append)
    project = trashed(mfa_user, "Old", timedelta(days=31))
    with django_capture_on_commit_callbacks(execute=True):
        tasks.purge_expired()
    assert queued == [str(project.pk)]


def test_one_failure_does_not_stop_the_rest(mfa_user, monkeypatch):
    from projects import services

    first = trashed(mfa_user, "First", timedelta(days=40))
    second = trashed(mfa_user, "Second", timedelta(days=35))
    real = services.hard_delete_project

    def flaky(project):
        if project.pk == first.pk:
            raise RuntimeError("disk on fire")
        real(project)

    monkeypatch.setattr(services, "hard_delete_project", flaky)
    counts = tasks.purge_expired()
    assert counts["errors"] == 1 and counts["projects"] == 1
    assert alive(first) and not alive(second)


@pytest.mark.usefixtures("test_model_tables")
def test_registered_kinds_are_purged_by_age(mfa_user):
    purged: list[object] = []

    def purge(obj, user):
        assert user is None
        purged.append(obj.pk)
        obj.delete()

    kind = trash.TrashKind(
        key="test.note",
        model=ScopedNote,
        title_field="title",
        resource="manuscript.structure",
        restore=lambda obj, user: None,
        purge=purge,
    )
    trash.register(kind)
    try:
        project = create_project(owner=mfa_user, title="Alive")
        old = ScopedNote.all_objects.create(
            project=project, title="old", deleted_at=NOW - timedelta(days=31)
        )
        young = ScopedNote.all_objects.create(
            project=project, title="young", deleted_at=NOW - timedelta(days=2)
        )
        ScopedNote.all_objects.create(project=project, title="live")
        counts = tasks.purge_expired()
    finally:
        trash.unregister("test.note")
    assert purged == [old.pk]
    assert counts["items"] == 1
    assert ScopedNote.all_objects.filter(pk=young.pk).exists()
