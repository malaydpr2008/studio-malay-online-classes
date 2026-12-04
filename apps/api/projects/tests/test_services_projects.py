"""create_project / add_member as needed by the shared fixtures (spec FR-011-FR-015).
US2 (T035-T036) extends these tests."""

import uuid

import pytest
from rest_framework.exceptions import ValidationError

from core.errors import DomainError
from projects.models import Project, ProjectMember
from projects.services import add_member, create_project

pytestmark = pytest.mark.django_db


def test_create_project_makes_project_and_owner_member(user_factory):
    owner = user_factory()
    project = create_project(owner=owner, title="Aryavarta")
    assert project.slug == "aryavarta"
    member = ProjectMember.objects.get(project=project)
    assert (member.user, member.role) == (owner, "owner")
    assert project.owner == member.user


def test_create_project_rolls_back_when_the_member_insert_fails(user_factory, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("member insert failed")

    monkeypatch.setattr(ProjectMember.objects, "create", boom)
    with pytest.raises(RuntimeError):
        create_project(owner=user_factory(), title="Aryavarta")
    assert not Project.all_objects.exists()


def test_create_project_uses_client_id(user_factory):
    project_id = uuid.uuid4()
    assert create_project(owner=user_factory(), title="A", id=project_id).id == project_id


def test_slug_clash_gets_a_suffix_including_trashed(user_factory):
    from django.utils import timezone

    owner = user_factory()
    first = create_project(owner=owner, title="Aryavarta")
    Project.all_objects.filter(pk=first.pk).update(deleted_at=timezone.now())
    assert create_project(owner=owner, title="Aryavarta").slug == "aryavarta-2"
    assert create_project(owner=owner, title="Aryavarta").slug == "aryavarta-3"


def test_devanagari_title_falls_back_to_universe(user_factory):
    project = create_project(owner=user_factory(), title="आर्यावर्त")
    assert (project.title, project.slug) == ("आर्यावर्त", "universe")


def test_film_module_is_not_available(user_factory):
    with pytest.raises(DomainError) as caught:
        create_project(owner=user_factory(), title="A", enabled_modules=["novel", "film"])
    assert (caught.value.code, caught.value.status_code) == ("module_not_available", 422)


@pytest.mark.parametrize("modules", [[], ["poetry"], ["novel", "novel"]])
def test_bad_module_lists_are_field_errors(user_factory, modules):
    with pytest.raises(ValidationError) as caught:
        create_project(owner=user_factory(), title="A", enabled_modules=modules)
    assert "enabled_modules" in caught.value.detail


def test_genres_are_normalised(user_factory):
    project = create_project(
        owner=user_factory(), title="A", genres=["Fantasy", "fantasy ", "Myth"]
    )
    assert project.genres == ["fantasy", "myth"]


@pytest.mark.parametrize("code", ["english", "e", "en_IN", ""])
def test_bad_language_is_a_field_error(user_factory, code):
    with pytest.raises(ValidationError):
        create_project(owner=user_factory(), title="A", default_language=code)


def test_add_member_refuses_a_second_owner(user_factory):
    project = create_project(owner=user_factory(), title="A")
    with pytest.raises(ValidationError):
        add_member(project=project, user=user_factory(), role="owner")


def test_fixtures_build_roles(project_factory, member):
    project = project_factory()
    reader = member(project, "reader")
    assert ProjectMember.objects.get(project=project, user=reader).role == "reader"
    assert member(project, "owner") == project.owner
