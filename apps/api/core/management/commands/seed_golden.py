"""Load the golden universe "Aryavarta" for an existing account
(docs/guides/04-testing-and-golden-universe.md §2; `just seed-golden owner=…`).

    python manage.py seed_golden --owner owner@studio.test

Idempotent and never destructive: if the owner already has an active or archived universe with
slug `aryavarta`, it is reused as it is. A trashed one with that slug is refused (restore or
purge it first), because a new one would get another slug.
"""

from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from accounts.models import User
from core.tests.golden import GOLDEN_SLUG, GoldenRefs, build_golden_universe, refs_for_existing
from projects.models import Project


def seed_golden_for(owner: User) -> tuple[GoldenRefs, bool]:
    """(refs, created). Reuses the owner's existing non-trashed "aryavarta"."""
    existing = Project.all_objects.filter(owner=owner, slug=GOLDEN_SLUG).first()
    if existing is not None:
        if existing.deleted_at is not None:
            raise CommandError(
                f"{owner.email} has a universe with slug {GOLDEN_SLUG!r} in Trash. "
                "Restore or delete it forever first."
            )
        return refs_for_existing(owner, existing), False
    return build_golden_universe(owner), True


class Command(BaseCommand):
    help = 'Create the golden universe "Aryavarta" for an existing account (idempotent).'

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--owner", required=True, help="Email of an existing account.")

    def handle(self, *args: Any, **options: Any) -> None:
        email = options["owner"].strip().lower()
        owner = User.objects.filter(email=email).first()
        if owner is None:
            raise CommandError(f"No account with email {email}. Create it first (create_user).")
        refs, created = seed_golden_for(owner)
        verb = "created" if created else "already there, reused"
        self.stdout.write(
            f"seed_golden: {refs.project.title} (/projects/{refs.project.slug}) {verb} "
            f"for {owner.email}"
        )
