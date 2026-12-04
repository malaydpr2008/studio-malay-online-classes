"""Test-only models (no migrations): tables are created by the `test_model_tables` fixture
(core/tests/conftest.py). They prove the shared building blocks before real models use them."""

from typing import ClassVar

from django.db import models

from core.constraints import exactly_one
from core.models import (
    ProjectScopedModel,
    RevisionedModel,
    SoftDeleteModel,
    TimestampedModel,
    UUIDModel,
)


class ExactlyOneThing(UUIDModel):
    a = models.IntegerField(null=True, blank=True)
    b = models.IntegerField(null=True, blank=True)
    c = models.IntegerField(null=True, blank=True)

    objects: ClassVar[models.Manager["ExactlyOneThing"]] = models.Manager()

    class Meta:
        app_label = "core"
        db_table = "core_test_exactly_one"
        constraints = [
            models.CheckConstraint(condition=exactly_one("a", "b", "c"), name="test_exactly_one")
        ]


class TrashableParent(UUIDModel, TimestampedModel, SoftDeleteModel):
    name = models.CharField(max_length=100)

    class Meta(SoftDeleteModel.Meta):
        app_label = "core"
        db_table = "core_test_trashable_parent"


class TrashableChild(UUIDModel):
    parent = models.ForeignKey(TrashableParent, on_delete=models.CASCADE, related_name="children")

    objects: ClassVar[models.Manager["TrashableChild"]] = models.Manager()

    class Meta:
        app_label = "core"
        db_table = "core_test_trashable_child"


class OrderedItem(UUIDModel):
    group = models.CharField(max_length=20)
    sort_order = models.BigIntegerField(default=0, db_index=True)

    objects: ClassVar[models.Manager["OrderedItem"]] = models.Manager()

    class Meta:
        app_label = "core"
        db_table = "core_test_ordered_item"


class RevisionedThing(UUIDModel, TimestampedModel, RevisionedModel):
    title = models.CharField(max_length=100)

    objects: ClassVar[models.Manager["RevisionedThing"]] = models.Manager()

    class Meta:
        app_label = "core"
        db_table = "core_test_revisioned_thing"


class ScopedNote(ProjectScopedModel, SoftDeleteModel, RevisionedModel):
    title = models.CharField(max_length=100)

    class Meta(SoftDeleteModel.Meta):
        app_label = "core"
        db_table = "core_test_scoped_note"
        indexes = [models.Index(fields=["project", "title"], name="test_scoped_note_idx")]


TEST_MODELS = [
    ExactlyOneThing,
    TrashableParent,
    TrashableChild,
    OrderedItem,
    RevisionedThing,
    ScopedNote,
]
