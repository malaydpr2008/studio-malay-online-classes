"""Universe slugs (research R10; spec US2-2, FR-012, Edge Cases)."""

import re

import pytest
from django.utils import timezone

from projects.models import SLUG_PATTERN, Project
from projects.services import create_project
from projects.slugs import (
    BASE_MAX_LENGTH,
    FALLBACK_SLUG,
    SLUG_MAX_LENGTH,
    slug_from_title,
    unique_slug,
)


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("Aryavarta", "aryavarta"),
        ("The Brass Compass Cycle", "the-brass-compass-cycle"),
        ("  Night at Port Samudra!  ", "night-at-port-samudra"),
        ("Café Noir", "cafe-noir"),
        ("snake_case title", "snake-case-title"),
        ("Aryavarta आर्यावर्त", "aryavarta"),
        ("आर्यावर्त", FALLBACK_SLUG),
        ("!!!", FALLBACK_SLUG),
        ("2049", "2049"),
    ],
)
def test_slug_from_title(title, slug):
    assert slug_from_title(title) == slug
    assert re.match(SLUG_PATTERN, slug_from_title(title))


def test_long_title_is_cut_at_a_hyphen():
    title = " ".join(["monsoon"] * 20)  # "monsoon-monsoon-…" (7 letters + hyphen)
    slug = slug_from_title(title)
    assert len(slug) <= BASE_MAX_LENGTH < SLUG_MAX_LENGTH
    assert slug.split("-") == ["monsoon"] * (len(slug.split("-")))  # no word cut in half
    assert not slug.endswith("-")


def test_cut_exactly_at_a_word_boundary_keeps_the_last_word():
    title = "abcd " * 12 + "tail"  # 12 x "abcd-" = 60 characters, then "tail"
    assert slug_from_title(title) == "-".join(["abcd"] * 12)


def test_one_very_long_word_is_cut_hard():
    assert slug_from_title("x" * 100) == "x" * BASE_MAX_LENGTH


@pytest.mark.django_db
class TestUniqueSlug:
    def test_first_one_is_the_base(self, user_factory):
        assert unique_slug(user_factory(), "aryavarta") == "aryavarta"

    def test_clash_with_active_and_trashed_gets_suffixes(self, user_factory):
        owner = user_factory()
        first = create_project(owner=owner, title="Aryavarta")
        assert create_project(owner=owner, title="Aryavarta").slug == "aryavarta-2"
        Project.all_objects.filter(pk=first.pk).update(deleted_at=timezone.now())
        assert create_project(owner=owner, title="Aryavarta").slug == "aryavarta-3"

    def test_only_trashed_clash_still_suffixes(self, user_factory):
        owner = user_factory()
        first = create_project(owner=owner, title="Aryavarta")
        Project.all_objects.filter(pk=first.pk).update(deleted_at=timezone.now())
        assert create_project(owner=owner, title="Aryavarta").slug == "aryavarta-2"

    def test_gap_is_reused(self, user_factory):
        owner = user_factory()
        create_project(owner=owner, title="Aryavarta")
        create_project(owner=owner, title="Aryavarta")  # -2
        third = create_project(owner=owner, title="Aryavarta")  # -3
        Project.all_objects.filter(slug="aryavarta-2", owner=owner).delete()
        assert third.slug == "aryavarta-3"
        assert unique_slug(owner, "aryavarta") == "aryavarta-2"

    def test_prefix_lookalikes_do_not_count(self, user_factory):
        owner = user_factory()
        create_project(owner=owner, title="Aryavarta Rising")  # aryavarta-rising
        assert create_project(owner=owner, title="Aryavarta").slug == "aryavarta"

    def test_other_owners_slugs_are_ignored(self, user_factory):
        create_project(owner=user_factory(), title="Aryavarta")
        assert create_project(owner=user_factory(), title="Aryavarta").slug == "aryavarta"

    def test_devanagari_titles_get_universe_then_suffixes(self, user_factory):
        owner = user_factory()
        slugs = [create_project(owner=owner, title="आर्यावर्त").slug for _ in range(3)]
        assert slugs == ["universe", "universe-2", "universe-3"]

    def test_suffixed_long_slug_stays_within_64(self, user_factory):
        owner = user_factory()
        title = "x" * 100
        slugs = [create_project(owner=owner, title=title).slug for _ in range(2)]
        assert slugs == ["x" * 60, "x" * 60 + "-2"]
        assert all(len(s) <= SLUG_MAX_LENGTH for s in slugs)


def test_big_suffix_trims_the_base_to_stay_within_64():
    from projects.slugs import _with_suffix

    assert _with_suffix("x" * 60, 1000) == "x" * 59 + "-1000"
    assert _with_suffix("ab-" + "x" * 57, 10000)[-6:] == "-10000"
    assert all(len(_with_suffix("y" * 60, n)) <= SLUG_MAX_LENGTH for n in (2, 99, 999, 99999))
    assert not _with_suffix("a-" * 30, 10000).replace("-10000", "").endswith("-")
