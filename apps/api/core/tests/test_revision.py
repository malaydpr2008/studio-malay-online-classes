"""update_with_revision() (docs/domain/00-conventions.md §7)."""

import pytest

from core.errors import RevisionConflict, RevisionRequired
from core.revision import require_revision, update_with_revision
from core.tests.models import RevisionedThing

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("test_model_tables")]


def test_matching_revision_applies_changes_and_bumps_revision():
    thing = RevisionedThing.objects.create(title="old")
    before = thing.updated_at
    update_with_revision(thing, 1, title="new")
    assert (thing.title, thing.revision) == ("new", 2)
    assert thing.updated_at > before


def test_stale_revision_raises_conflict_with_current_row():
    thing = RevisionedThing.objects.create(title="old")
    update_with_revision(thing, 1, title="theirs")
    with pytest.raises(RevisionConflict) as caught:
        update_with_revision(thing, 1, title="mine")
    current = caught.value.current
    assert isinstance(current, RevisionedThing)
    assert (current.title, current.revision) == ("theirs", 2)
    thing.refresh_from_db()
    assert thing.title == "theirs"


@pytest.mark.parametrize("body", [{}, {"revision": None}, {"revision": "2"}, {"revision": True}])
def test_require_revision_refuses_missing_or_non_integer(body):
    with pytest.raises(RevisionRequired):
        require_revision(body)


def test_require_revision_returns_the_number():
    assert require_revision({"revision": 3}) == 3
