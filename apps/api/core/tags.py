"""`tags` fields (docs/domain/00-conventions.md §4): lowercase strings, 1-40 chars, max 30,
deduplicated by the service."""

from collections.abc import Iterable

MAX_TAG_LENGTH = 40
MAX_TAGS = 30


class TagsInvalid(ValueError):
    """Message is shown as a field error (400)."""


def normalise_tags(values: Iterable[object]) -> list[str]:
    """Strip, lowercase, drop empty, dedupe keeping the first occurrence; refuse tags over 40
    characters and lists over 30 tags."""
    if isinstance(values, str | bytes) or values is None:
        raise TagsInvalid("Send a list of tags.")
    out: list[str] = []
    for value in values:
        if not isinstance(value, str):
            raise TagsInvalid("Each tag must be text.")
        tag = value.strip().lower()
        if not tag:
            continue
        if len(tag) > MAX_TAG_LENGTH:
            raise TagsInvalid(f"Each tag can have at most {MAX_TAG_LENGTH} characters.")
        if tag not in out:
            out.append(tag)
    if len(out) > MAX_TAGS:
        raise TagsInvalid(f"Use at most {MAX_TAGS} tags.")
    return out
