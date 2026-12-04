"""Universe slugs (research R10): ASCII from the title, unique per owner (trashed included)."""

import re
from typing import Any

from django.utils.text import slugify

SLUG_MAX_LENGTH = 64
BASE_MAX_LENGTH = 60  # room for "-NN" suffixes
FALLBACK_SLUG = "universe"  # titles with no ASCII letters, e.g. "आर्यावर्त"


def slug_from_title(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", slugify(title)).strip("-")  # slugify keeps "_"
    if len(slug) > BASE_MAX_LENGTH:
        cut = slug[:BASE_MAX_LENGTH]
        slug = cut.rsplit("-", 1)[0] if "-" in cut else cut
    slug = slug.strip("-")
    return slug or FALLBACK_SLUG


def unique_slug(owner: Any, base: str) -> str:
    from projects.models import Project

    taken = set(
        Project.all_objects.filter(owner=owner, slug__startswith=base).values_list(
            "slug", flat=True
        )
    )
    if base not in taken:
        return base
    number = 2
    while f"{base}-{number}" in taken:
        number += 1
    return f"{base}-{number}"
