"""Abstract bases (docs/domain/00-conventions.md §3)."""

import uuid

import pytest
from django.utils import timezone

from core.tests.models import RevisionedThing, TrashableChild, TrashableParent
from projects.models import Project

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("test_model_tables")]


def test_uuid_primary_key_and_timestamps_are_set():
    row = TrashableParent.objects.create(name="Devgarh")
    assert isinstance(row.id, uuid.UUID)
    assert row.created_at is not None and row.updated_at is not None


def test_revision_starts_at_one():
    assert RevisionedThing.objects.create(title="x").revision == 1


def test_soft_delete_objects_hides_trashed_rows():
    kept = TrashableParent.objects.create(name="kept")
    TrashableParent.objects.create(name="trashed", deleted_at=timezone.now())
    assert list(TrashableParent.objects.all()) == [kept]


def test_soft_delete_all_objects_shows_trashed_rows():
    TrashableParent.objects.create(name="kept")
    TrashableParent.objects.create(name="trashed", deleted_at=timezone.now())
    assert TrashableParent.all_objects.count() == 2


def test_fk_traversal_reaches_trashed_parent():
    parent = TrashableParent.objects.create(name="trashed", deleted_at=timezone.now())
    child = TrashableChild.objects.create(parent=parent)
    fresh = TrashableChild.objects.get(pk=child.pk)
    assert fresh.parent.name == "trashed"


def test_concrete_models_keep_all_objects_as_base_manager():
    assert TrashableParent._meta.base_manager_name == "all_objects"
    assert Project._meta.base_manager_name == "all_objects"
    assert Project._default_manager.__class__.__name__ == "ActiveManager"
