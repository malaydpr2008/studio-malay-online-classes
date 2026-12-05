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


# ── T036: the full create_project list (docs/domain/01 §2-§3; spec FR-011, FR-012, FR-015) ──


def test_owner_fk_always_matches_the_single_owner_member(user_factory, member):
    owner = user_factory()
    project = create_project(owner=owner, title="Aryavarta")
    member(project, "editor")
    owners = ProjectMember.objects.filter(project=project, role="owner")
    assert [m.user_id for m in owners] == [project.owner_id] == [owner.pk]
    assert ProjectMember.objects.filter(project=project).count() == 2


def test_create_defaults(user_factory):
    project = create_project(owner=user_factory(), title="  Aryavarta  ")
    assert project.title == "Aryavarta"
    assert project.subtitle == ""
    assert project.enabled_modules == ["novel"]
    assert project.default_language == "en"
    assert project.genres == []
    assert project.revision == 1
    assert project.archived_at is None and project.deleted_at is None


def test_blank_title_is_a_field_error(user_factory):
    with pytest.raises(ValidationError) as caught:
        create_project(owner=user_factory(), title="   ")
    assert "title" in caught.value.detail
    assert not Project.all_objects.exists()


def test_failed_validation_creates_nothing(user_factory):
    with pytest.raises(DomainError):
        create_project(owner=user_factory(), title="A", enabled_modules=["film"])
    assert not Project.all_objects.exists()
    assert not ProjectMember.objects.exists()


@pytest.mark.parametrize("modules", [["film"], ["comic", "film"]])
def test_film_alone_or_with_others_is_422(user_factory, modules):
    with pytest.raises(DomainError) as caught:
        create_project(owner=user_factory(), title="A", enabled_modules=modules)
    assert caught.value.code == "module_not_available"
    assert caught.value.field == "enabled_modules"


@pytest.mark.parametrize("modules", [["novel"], ["comic"], ["novel", "comic"]])
def test_allowed_module_lists(user_factory, modules):
    assert (
        create_project(owner=user_factory(), title="A", enabled_modules=modules).enabled_modules
        == modules
    )


@pytest.mark.parametrize("modules", ["novel", None, [""], [1]])
def test_non_list_or_bad_values_are_field_errors(user_factory, modules):
    if modules is None:  # None means "default", not an error
        assert create_project(
            owner=user_factory(), title="A", enabled_modules=None
        ).enabled_modules == ["novel"]
        return
    with pytest.raises(ValidationError) as caught:
        create_project(owner=user_factory(), title="A", enabled_modules=modules)
    assert "enabled_modules" in caught.value.detail


def test_genres_drop_blanks_and_keep_first_order(user_factory):
    project = create_project(
        owner=user_factory(), title="A", genres=[" Mystery", "", "FANTASY", "mystery"]
    )
    assert project.genres == ["mystery", "fantasy"]


@pytest.mark.parametrize("genres", [["x" * 41], [f"g{i}" for i in range(31)], "fantasy", [3]])
def test_bad_genres_are_field_errors(user_factory, genres):
    with pytest.raises(ValidationError) as caught:
        create_project(owner=user_factory(), title="A", genres=genres)
    assert "genres" in caught.value.detail


def test_genre_limits_are_inclusive(user_factory):
    genres = ["x" * 40] + [f"g{i}" for i in range(29)]
    assert len(create_project(owner=user_factory(), title="A", genres=genres).genres) == 30


@pytest.mark.parametrize("code", ["en", "hi", "en-IN", "hi-Latn", "zh-Hant-TW", "fil"])
def test_good_language_codes(user_factory, code):
    assert (
        create_project(owner=user_factory(), title="A", default_language=code).default_language
        == code
    )


@pytest.mark.parametrize("code", ["en-", "-en", "en-I", "abcd", "en-INDIAN-REGION1", "हि"])
def test_more_bad_language_codes(user_factory, code):
    with pytest.raises(ValidationError) as caught:
        create_project(owner=user_factory(), title="A", default_language=code)
    assert "default_language" in caught.value.detail


def test_devanagari_title_and_subtitle_are_kept(user_factory):
    project = create_project(owner=user_factory(), title="आर्यावर्त", subtitle="बंदरगाह की रात")
    project.refresh_from_db()
    assert (project.title, project.subtitle) == ("आर्यावर्त", "बंदरगाह की रात")


def test_existing_client_id_raises_integrity_error_not_a_new_slug(user_factory):
    from django.db import IntegrityError

    owner = user_factory()
    project_id = uuid.uuid4()
    create_project(owner=owner, title="Aryavarta", id=project_id)
    with pytest.raises(IntegrityError):
        create_project(owner=owner, title="Other", id=project_id)
    assert Project.all_objects.count() == 1


def test_slug_taken_by_a_concurrent_create_retries_with_the_next(user_factory, monkeypatch):
    """Two requests computed the same free slug; the loser takes the next one."""
    from projects import services

    owner = user_factory()
    calls = {"n": 0}
    real_unique_slug = services.unique_slug

    def racy_unique_slug(owner_, base):
        calls["n"] += 1
        if calls["n"] == 1:  # first look: the other request has not inserted yet
            slug = real_unique_slug(owner_, base)
            Project.all_objects.create(owner=owner_, title="Aryavarta", slug=slug)
            return slug
        return real_unique_slug(owner_, base)

    monkeypatch.setattr(services, "unique_slug", racy_unique_slug)
    project = create_project(owner=owner, title="Aryavarta")
    assert project.slug == "aryavarta-2"
    assert ProjectMember.objects.get(project=project).role == "owner"


# ── T051: archive / unarchive / trash / restore / purge (data-model.md §3; spec US4,
#    FR-016, FR-017, FR-017a) ───────────────────────────────────────────────────────────────

from projects import services as project_services  # noqa: E402


def fresh(project):
    return Project.all_objects.get(pk=project.pk)


def test_state_table(user_factory):
    owner = user_factory()
    project = create_project(owner=owner, title="Aryavarta")

    project = project_services.archive_project(project, owner)
    assert project.archived_at is not None and project.revision == 2
    project = project_services.unarchive_project(project, owner)
    assert project.archived_at is None and project.revision == 3
    project = project_services.trash_project(project, owner)
    assert project.deleted_at is not None and project.revision == 4
    assert not Project.objects.filter(pk=project.pk).exists()  # hidden by the default manager
    project = project_services.restore_project(project, owner)
    assert project.deleted_at is None and project.revision == 5
    assert Project.objects.filter(pk=project.pk).exists()


def test_repeated_actions_change_nothing(user_factory):
    owner = user_factory()
    project = create_project(owner=owner, title="Aryavarta")
    assert project_services.unarchive_project(project, owner).revision == 1
    assert project_services.restore_project(project, owner).revision == 1
    archived = project_services.archive_project(project, owner)
    when = archived.archived_at
    again = project_services.archive_project(archived, owner)
    assert (again.archived_at, again.revision) == (when, 2)


def test_trash_keeps_archived_and_restore_brings_it_back_archived(user_factory):
    owner = user_factory()
    project = project_services.archive_project(create_project(owner=owner, title="A"), owner)
    archived_at = project.archived_at
    project = project_services.trash_project(project, owner)
    assert project.archived_at == archived_at
    project = project_services.restore_project(project, owner)
    assert (project.archived_at, project.deleted_at) == (archived_at, None)


def test_trash_leaves_children_untouched(user_factory, member):
    owner = user_factory()
    project = create_project(owner=owner, title="A")
    member(project, "editor")
    project_services.trash_project(project, owner)
    assert ProjectMember.objects.filter(project=project).count() == 2


def test_restore_keeps_slug_and_data(user_factory):
    owner = user_factory()
    project = create_project(owner=owner, title="Aryavarta", genres=["fantasy"])
    project_services.trash_project(project, owner)
    create_project(owner=owner, title="Aryavarta")  # takes aryavarta-2, not the trashed slug
    restored = project_services.restore_project(fresh(project), owner)
    assert (restored.slug, restored.genres) == ("aryavarta", ["fantasy"])


@pytest.mark.parametrize("typed", ["aryavarta", "Aryavarta ", " Aryavarta", "Arya varta", ""])
def test_purge_needs_the_exact_title(user_factory, typed):
    owner = user_factory()
    project = project_services.trash_project(create_project(owner=owner, title="Aryavarta"), owner)
    with pytest.raises(DomainError) as caught:
        project_services.purge_project(project, owner, typed)
    assert (caught.value.code, caught.value.status_code) == ("purge_confirmation_mismatch", 422)
    assert caught.value.field == "confirm_title"
    assert Project.all_objects.filter(pk=project.pk).exists()


def test_purge_compares_after_nfc(user_factory):
    import unicodedata

    owner = user_factory()
    title = unicodedata.normalize("NFC", "Café क़िला")
    project = project_services.trash_project(create_project(owner=owner, title=title), owner)
    project_services.purge_project(project, owner, unicodedata.normalize("NFD", title))
    assert not Project.all_objects.filter(pk=project.pk).exists()


def test_purge_cascades_and_queues_media_removal_after_commit(
    user_factory, member, monkeypatch, django_capture_on_commit_callbacks
):
    from projects import tasks

    queued: list[str] = []
    monkeypatch.setattr(tasks.delete_project_media, "delay", queued.append)
    owner = user_factory()
    project = create_project(owner=owner, title="Aryavarta")
    member(project, "reader")
    project_services.trash_project(project, owner)
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        project_services.purge_project(fresh(project), owner, "Aryavarta")
        assert queued == []  # not before the commit
    assert not Project.all_objects.filter(pk=project.pk).exists()
    assert not ProjectMember.objects.filter(project_id=project.pk).exists()
    assert len(callbacks) == 1
    callbacks[0]()
    assert queued == [str(project.pk)]


def test_purge_refuses_a_universe_not_in_trash(user_factory):
    owner = user_factory()
    project = create_project(owner=owner, title="Aryavarta")
    with pytest.raises(DomainError):
        project_services.purge_project(project, owner, "Aryavarta")
    assert Project.objects.filter(pk=project.pk).exists()


def test_purge_after_uses_trash_days(user_factory):
    from datetime import timedelta

    from django.utils import timezone

    owner = user_factory()
    project = create_project(owner=owner, title="A")
    assert project_services.purge_after(project) is None
    project = project_services.trash_project(project, owner)
    deleted_at = project.deleted_at
    assert deleted_at is not None
    assert project_services.purge_after(project) == deleted_at + timedelta(days=30)
    project.settings = {**project.settings, "trash_days": 7}
    after = project_services.purge_after(project)
    assert after == deleted_at + timedelta(days=7)
    assert timezone.is_aware(after)


def test_purge_does_nothing_if_restored_meanwhile(user_factory, monkeypatch):
    """The purge re-reads the row under a lock: a restore that won the race is kept."""
    from projects import tasks

    queued: list[str] = []
    monkeypatch.setattr(tasks.delete_project_media, "delay", queued.append)
    owner = user_factory()
    stale = project_services.trash_project(create_project(owner=owner, title="Aryavarta"), owner)
    project_services.restore_project(fresh(stale), owner)  # another request restores it
    assert stale.deleted_at is not None  # our copy still says "in Trash"
    project_services.purge_project(stale, owner, "Aryavarta")
    assert Project.objects.filter(pk=stale.pk).exists()
    assert ProjectMember.objects.filter(project_id=stale.pk).exists()
    assert queued == []


def test_purge_twice_is_harmless(user_factory, monkeypatch):
    from projects import tasks

    monkeypatch.setattr(tasks.delete_project_media, "delay", lambda project_id: None)
    owner = user_factory()
    project = project_services.trash_project(create_project(owner=owner, title="A"), owner)
    project_services.hard_delete_project(project)
    project_services.hard_delete_project(project)  # the row is gone: nothing to do
    assert not Project.all_objects.filter(pk=project.pk).exists()


def test_purge_locks_the_row(user_factory, monkeypatch):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    from projects import tasks

    monkeypatch.setattr(tasks.delete_project_media, "delay", lambda project_id: None)
    owner = user_factory()
    project = project_services.trash_project(create_project(owner=owner, title="A"), owner)
    with CaptureQueriesContext(connection) as context:
        project_services.hard_delete_project(project)
    assert any("FOR UPDATE" in q["sql"] for q in context.captured_queries)


def test_restore_after_a_purge_won_is_not_found(user_factory, monkeypatch):
    """The restore waited on the purge's row lock and the purge won: 404, not a 500."""
    from rest_framework.exceptions import NotFound

    from projects import tasks

    monkeypatch.setattr(tasks.delete_project_media, "delay", lambda project_id: None)
    owner = user_factory()
    stale = project_services.trash_project(create_project(owner=owner, title="A"), owner)
    project_services.hard_delete_project(fresh(stale))
    with pytest.raises(NotFound):
        project_services.restore_project(stale, owner)
