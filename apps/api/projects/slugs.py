"""Universe slugs (research R10): ASCII from the title, unique per owner (trashed included)."""

import re
from typing import Any

from django.utils.text import slugify

SLUG_MAX_LENGTH = 64
BASE_MAX_LENGTH = 60  # room for "-NN" suffixes
FALLBACK_SLUG = "universe"  # titles with no ASCII letters, e.g. "आर्यावर्त"


def slug_from_title(title: str) -> str:
    """Lowercase `[a-z0-9-]` from the title, at most 60 characters, cut at a hyphen (never in the
    middle of a word unless the first word alone is longer); `universe` when nothing is left."""
    slug = re.sub(r"[^a-z0-9]+", "-", slugify(title)).strip("-")  # slugify keeps "_"
    if len(slug) > BASE_MAX_LENGTH:
        cut = slug[:BASE_MAX_LENGTH]
        if slug[BASE_MAX_LENGTH] != "-" and "-" in cut:  # the cut fell inside a word
            cut = cut.rsplit("-", 1)[0]
        slug = cut
    slug = slug.strip("-")
    return slug or FALLBACK_SLUG


def _with_suffix(base: str, number: int) -> str:
    if number == 1:
        return base
    suffix = f"-{number}"
    return f"{base[: SLUG_MAX_LENGTH - len(suffix)].rstrip('-')}{suffix}"


def unique_slug(owner: Any, base: str) -> str:
    """`base`, else `base-2`, `base-3`, … — the first one none of the owner's universes uses
    (trashed ones included). Other owners' slugs do not count."""
    from projects.models import Project

    stem = base[: SLUG_MAX_LENGTH - 5]  # every candidate up to "-9999" starts with this
    taken = set(
        Project.all_objects.filter(owner=owner, slug__startswith=stem).values_list(
            "slug", flat=True
        )
    )
    number = 1
    while _with_suffix(base, number) in taken:
        number += 1
    return _with_suffix(base, number)
