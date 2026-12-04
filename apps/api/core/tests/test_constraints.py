"""exactly_one() (docs/domain/00-conventions.md §9; spec US6-2)."""

import pytest
from django.db import IntegrityError, transaction

from core.constraints import exactly_one
from core.tests.models import ExactlyOneThing

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("test_model_tables")]


@pytest.mark.parametrize("target", [{"a": 1}, {"b": 1}, {"c": 1}])
def test_exactly_one_accepts_one_target(target):
    ExactlyOneThing.objects.create(**target)


@pytest.mark.parametrize(
    "targets", [{}, {"a": 1, "b": 1}, {"b": 1, "c": 1}, {"a": 1, "b": 1, "c": 1}]
)
def test_exactly_one_rejects_zero_or_several_targets(targets):
    with pytest.raises(IntegrityError), transaction.atomic():
        ExactlyOneThing.objects.create(**targets)


@pytest.mark.parametrize("names", [("a",), ("a", "a")])
def test_exactly_one_needs_two_different_fields(names):
    with pytest.raises(ValueError):
        exactly_one(*names)
