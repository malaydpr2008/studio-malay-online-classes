"""The golden universe "Aryavarta" (docs/guides/04-testing-and-golden-universe.md §2-§3).

`build_golden_universe(owner)` creates everything **through services** (never raw ORM), so it
also exercises them. Each slice extends it with the parts its features need (§3 says which);
earlier expectations must keep passing. Slice 001: the universe itself (§3.1, first bullet).
"""

from dataclasses import dataclass

from django.db import transaction

from accounts.models import User
from projects.models import Project
from projects.services import create_project

GOLDEN_TITLE = "Aryavarta"
GOLDEN_SLUG = "aryavarta"
GOLDEN_LANGUAGE = "en"


@dataclass
class GoldenRefs:
    """Named handles to the golden rows. Later slices add fields (`maya`, `ev`, …)."""

    owner: User
    project: Project


@transaction.atomic
def build_golden_universe(owner: User) -> GoldenRefs:
    """Create "Aryavarta" for `owner`. The owner must not already have a universe (active or
    trashed) with slug `aryavarta`; `seed_golden` checks that first."""
    project = create_project(owner=owner, title=GOLDEN_TITLE, default_language=GOLDEN_LANGUAGE)
    if project.slug != GOLDEN_SLUG:
        raise ValueError(f"{owner.email} already has a universe with slug {GOLDEN_SLUG!r}")
    return GoldenRefs(owner=owner, project=project)


def refs_for_existing(owner: User, project: Project) -> GoldenRefs:
    """Handles for a golden universe built earlier (used when `seed_golden` reuses one)."""
    return GoldenRefs(owner=owner, project=project)
