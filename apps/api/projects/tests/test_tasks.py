"""`delete_project_media` (research R11; spec FR-017a)."""

import logging
import uuid

import pytest
from celery.exceptions import Retry

from projects import tasks


@pytest.fixture
def media_root(tmp_path, settings):
    settings.MEDIA_ROOT = str(tmp_path)
    return tmp_path


def test_removes_the_universe_folder_only(media_root):
    project_id = str(uuid.uuid4())
    folder = media_root / project_id / "jobs"
    folder.mkdir(parents=True)
    (folder / "x.txt").write_text("x")
    neighbour = media_root / str(uuid.uuid4())
    neighbour.mkdir()
    tasks.delete_project_media.delay(project_id)
    assert not (media_root / project_id).exists()
    assert neighbour.exists()


def test_missing_folder_is_fine(media_root):
    tasks.delete_project_media.delay(str(uuid.uuid4()))


@pytest.mark.parametrize("bad", ["../etc", "..", "", "not-a-uuid", "/"])
def test_path_is_built_from_the_uuid_only(media_root, bad, caplog):
    (media_root / "keep").mkdir()
    with caplog.at_level(logging.ERROR, logger="projects.tasks"):
        tasks.delete_project_media.delay(bad)
    assert (media_root / "keep").exists()
    assert "not a project id" in caplog.text


def test_retries_three_times_then_logs_and_gives_up(media_root, monkeypatch, caplog):
    project_id = str(uuid.uuid4())
    (media_root / project_id).mkdir()
    calls = []

    def broken(path):
        calls.append(path)
        raise PermissionError("read-only disk")

    monkeypatch.setattr(tasks.shutil, "rmtree", broken)
    task = tasks.delete_project_media
    with caplog.at_level(logging.WARNING, logger="projects.tasks"):
        for attempt in range(tasks.MEDIA_DELETE_RETRIES):  # the worker would re-run it later
            with pytest.raises(Retry):
                task.apply(args=[project_id], retries=attempt)
        task.apply(args=[project_id], retries=tasks.MEDIA_DELETE_RETRIES)  # last: no raise
    assert len(calls) == 1 + tasks.MEDIA_DELETE_RETRIES
    assert caplog.text.count("failed (attempt") == tasks.MEDIA_DELETE_RETRIES
    assert "gave up" in caplog.text
    assert (media_root / project_id).exists()  # nothing else happened; the purge stands


def test_media_dir_is_under_media_root(media_root):
    project_id = uuid.uuid4()
    assert tasks.project_media_dir(str(project_id)) == media_root / str(project_id)
