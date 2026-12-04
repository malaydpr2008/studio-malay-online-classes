"""Golden builder and `seed_golden` (docs/guides/04-testing-and-golden-universe.md §2, §3.1;
spec FR-028)."""

import io

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from core.tests.golden import GoldenRefs, build_golden_universe
from projects.models import Project, ProjectMember

pytestmark = pytest.mark.django_db


def seed(email: str) -> str:
    out = io.StringIO()
    call_command("seed_golden", "--owner", email, stdout=out)
    return out.getvalue()


def test_builder_creates_aryavarta_through_create_project(mfa_user):
    refs = build_golden_universe(mfa_user)
    assert isinstance(refs, GoldenRefs)
    project = Project.objects.get(pk=refs.project.pk)
    assert (project.title, project.slug, project.default_language) == (
        "Aryavarta",
        "aryavarta",
        "en",
    )
    assert project.enabled_modules == ["novel"]
    assert refs.owner == project.owner == mfa_user
    # made by the service: the owner member exists and is the only member
    assert list(ProjectMember.objects.filter(project=project).values_list("user", "role")) == [
        (mfa_user.pk, "owner")
    ]


def test_builder_is_per_owner(user_factory):
    first = build_golden_universe(user_factory())
    second = build_golden_universe(user_factory())
    assert first.project.slug == second.project.slug == "aryavarta"
    assert first.project.pk != second.project.pk


def test_builder_refuses_when_the_slug_is_taken(mfa_user):
    build_golden_universe(mfa_user)
    with pytest.raises(ValueError, match="aryavarta"):
        build_golden_universe(mfa_user)
    assert Project.all_objects.filter(owner=mfa_user).count() == 1  # rolled back


def test_golden_universe_is_visible_to_its_owner_only(mfa_user, api_client_for, user_factory):
    build_golden_universe(mfa_user)
    assert api_client_for(mfa_user).get("/api/v1/projects/by-slug/aryavarta/").status_code == 200
    stranger = api_client_for(user_factory())
    assert stranger.get("/api/v1/projects/by-slug/aryavarta/").status_code == 404


def test_seed_golden_creates_then_reuses(mfa_user):
    output = seed(mfa_user.email)
    assert "created" in output and "/projects/aryavarta" in output
    project = Project.objects.get(owner=mfa_user)
    Project.objects.filter(pk=project.pk).update(subtitle="kept as it is")

    output = seed(mfa_user.email.upper())  # emails are matched lowercased
    assert "reused" in output
    assert list(Project.all_objects.filter(owner=mfa_user)) == [project]
    project.refresh_from_db()
    assert project.subtitle == "kept as it is"  # never reset or rebuilt


def test_seed_golden_reuses_an_archived_one(mfa_user):
    refs = build_golden_universe(mfa_user)
    Project.objects.filter(pk=refs.project.pk).update(archived_at=timezone.now())
    assert "reused" in seed(mfa_user.email)
    assert Project.all_objects.filter(owner=mfa_user).count() == 1


def test_seed_golden_refuses_a_trashed_aryavarta(mfa_user):
    refs = build_golden_universe(mfa_user)
    Project.all_objects.filter(pk=refs.project.pk).update(deleted_at=timezone.now())
    with pytest.raises(CommandError, match="Trash"):
        seed(mfa_user.email)
    assert Project.all_objects.filter(owner=mfa_user).count() == 1


def test_seed_golden_ignores_other_owners(mfa_user, user_factory):
    other = user_factory()
    build_golden_universe(other)
    assert "created" in seed(mfa_user.email)
    assert Project.objects.filter(slug="aryavarta").count() == 2


def test_seed_golden_unknown_owner_is_an_error():
    with pytest.raises(CommandError, match="No account"):
        seed("nobody@studio.test")
    assert not Project.all_objects.exists()


def test_seed_golden_needs_owner():
    with pytest.raises(CommandError):
        call_command("seed_golden", stdout=io.StringIO())
