"""Project and ProjectMember constraints (docs/domain/01-accounts-projects.md §2-§3;
data-model.md §3-§4)."""

import pytest
from django.db import IntegrityError, transaction

from projects.models import Project, ProjectMember

pytestmark = pytest.mark.django_db


def raw_project(owner, slug="aryavarta", **fields):
    return Project.objects.create(owner=owner, slug=slug, title="Aryavarta", **fields)


def test_defaults(user_factory):
    project = raw_project(user_factory())
    assert project.enabled_modules == ["novel"]
    assert project.default_language == "en"
    assert project.genres == []
    assert project.description_json == {"type": "doc", "content": []}
    assert project.description_text == ""
    assert project.settings == {
        "word_count_mode": "unicode_words",
        "trash_days": 30,
        "continuity": {"state_continuity_gap_minutes": 120},
    }
    assert project.revision == 1 and project.archived_at is None and project.deleted_at is None


def test_slug_unique_per_owner(user_factory):
    owner = user_factory()
    raw_project(owner)
    with pytest.raises(IntegrityError), transaction.atomic():
        raw_project(owner)


def test_same_slug_for_another_owner_is_fine(user_factory):
    raw_project(user_factory())
    raw_project(user_factory())


@pytest.mark.parametrize("slug", ["Aryavarta", "-a", "a-", "a--b", "a_b", "आर्य", ""])
def test_slug_format_is_checked_by_the_database(user_factory, slug):
    with pytest.raises(IntegrityError), transaction.atomic():
        raw_project(user_factory(), slug=slug)


def test_one_membership_per_user(user_factory):
    owner = user_factory()
    project = raw_project(owner)
    ProjectMember.objects.create(project=project, user=owner, role="owner")
    with pytest.raises(IntegrityError), transaction.atomic():
        ProjectMember.objects.create(project=project, user=owner, role="editor")


def test_at_most_one_owner_member(user_factory):
    project = raw_project(user_factory())
    ProjectMember.objects.create(project=project, user=project.owner, role="owner")
    with pytest.raises(IntegrityError), transaction.atomic():
        ProjectMember.objects.create(project=project, user=user_factory(), role="owner")


def test_owner_cannot_be_deleted_while_owning(user_factory):
    from django.db.models import ProtectedError

    owner = user_factory()
    raw_project(owner)
    with pytest.raises(ProtectedError):
        owner.delete()
