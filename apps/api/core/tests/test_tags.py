"""normalise_tags (docs/domain/00-conventions.md §4 `tags`; data-model.md §3)."""

import pytest

from core.tags import TagsInvalid, normalise_tags


def test_strips_lowercases_and_dedupes_keeping_first_order():
    assert normalise_tags([" Fantasy", "mystery", "FANTASY", "  ", "Epic "]) == [
        "fantasy",
        "mystery",
        "epic",
    ]


def test_devanagari_tags_are_kept():
    assert normalise_tags(["पौराणिक"]) == ["पौराणिक"]


def test_forty_characters_is_the_limit():
    assert normalise_tags(["a" * 40]) == ["a" * 40]
    with pytest.raises(TagsInvalid):
        normalise_tags(["a" * 41])


def test_at_most_thirty_tags_after_dedupe():
    assert len(normalise_tags([f"t{i}" for i in range(30)] + ["t0"])) == 30
    with pytest.raises(TagsInvalid):
        normalise_tags([f"t{i}" for i in range(31)])


@pytest.mark.parametrize("value", ["fantasy", None, [1], [["x"]]])
def test_non_lists_and_non_strings_are_refused(value):
    with pytest.raises(TagsInvalid):
        normalise_tags(value)
