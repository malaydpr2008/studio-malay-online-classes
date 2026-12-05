"""Seed the browser (E2E) tests' accounts and data; safe to run before every E2E run.

    python manage.py seed_e2e          # dev stack: `just web-e2e`; gate: GATE_E2E_SEED (ci)

Refuses production settings. Idempotent: each run brings the seeded rows back to the same state,
so repeated E2E runs start alike. Steps run in order (`SEED_STEPS`); later user stories add
theirs to that tuple (plan §Delegation 3: the golden universe "Aryavarta", US2; universe
"Reader Check" owned by `e2e-owner` with `e2e-second` as `reader` through
`projects.services.add_member`, US4).

What every run resets (spec US1; values in `_e2e_users.py`):
- the three accounts (`e2e-owner`, `e2e-second`, `e2e-fresh`): created if missing, otherwise
  display name, password, active flag, time zone, theme and editor preferences go back to the
  seeded values, and the primary email is verified. Setting the password again also ends every
  earlier session of these accounts (Django's session hash).
- two-step: all their authenticators are removed; `e2e-owner` and `e2e-second` get TOTP with
  their fixed secret again plus 10 new recovery codes; `e2e-fresh` stays without, so the setup
  flow can be tested every run. allauth's "code already used" markers for the three accounts
  are cleared (a code from the last run's 30 s window works again).
- sign-in rate limits: every allauth rate-limit counter in the cache is cleared (wrong
  passwords, wrong two-step codes, reset requests, re-authentication), per account and per IP.
  All of them, not only the three accounts', because allauth keys the wrong-password counter
  by request host + email and the per-IP counters by the browser's address, neither of which
  is known here. Non-production stacks only. This includes the counters of addresses without
  an account, such as `e2e-throttle@studio.test` used by the US1 throttle test.
- universes (US2): every universe owned by the three accounts is deleted (with its members), so
  universes an E2E run created or changed are gone; then the golden universe "Aryavarta"
  (`/projects/aryavarta`) is built again for `e2e-owner` with `build_golden_universe` — fresh
  each run, with `e2e-owner` as its only member (`e2e-second` is never a member of it).
- universe "Reader Check" (US4): owned by `e2e-owner`, with `e2e-second` as `reader`.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, cast

from django.core.cache import cache
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from core.environment import running_prod_settings
from core.management.commands._e2e_users import E2E_OWNER, E2E_SECOND, E2E_USERS, E2EUser

ALLAUTH_RATE_LIMIT_PATTERN = "allauth:rl:*"  # allauth.core.internal.ratelimit.get_cache_key


def used_totp_codes_pattern(user: User) -> str:
    # allauth.mfa.totp.internal.auth.TOTP._get_used_cache_key
    return f"allauth.mfa.totp.used?user={user.pk}&code=*"


@dataclass
class SeedContext:
    log: Callable[[str], None]
    users: dict[str, User] = field(default_factory=dict)  # by email, filled by `seed_users`


def _reset_or_create(spec: E2EUser) -> tuple[User, bool]:
    from allauth.account.models import EmailAddress

    from accounts.models import DEFAULT_TIMEZONE, default_editor_prefs
    from accounts.services import create_user_account

    user = User.objects.filter(email=spec.email).first()
    if user is None:
        user = create_user_account(
            email=spec.email, display_name=spec.display_name, password=spec.password
        )
        return user, True
    user.display_name = spec.display_name
    user.is_active = True
    user.timezone = DEFAULT_TIMEZONE
    user.preferred_theme = User._meta.get_field("preferred_theme").get_default()
    user.editor_prefs = default_editor_prefs()
    user.set_password(spec.password)
    user.save()
    EmailAddress.objects.filter(user=user).exclude(email=spec.email).delete()
    EmailAddress.objects.update_or_create(
        user=user, email=spec.email, defaults={"verified": True, "primary": True}
    )
    return user, False


def _reset_two_step(user: User, secret: str | None) -> None:
    from allauth.mfa.models import Authenticator

    from accounts.services import activate_totp

    Authenticator.objects.filter(user=user).delete()
    if secret:
        activate_totp(user, secret)


def _delete_cache_pattern(pattern: str) -> None:
    redis_cache = cast(Any, cache)  # django-redis
    redis_cache.delete_pattern(pattern)


def seed_users(context: SeedContext) -> None:
    """The three E2E accounts with their fixed passwords and two-step state."""
    for spec in E2E_USERS:
        user, created = _reset_or_create(spec)
        _reset_two_step(user, spec.totp_secret)
        _delete_cache_pattern(used_totp_codes_pattern(user))
        context.users[spec.email] = user
        two_step = "with two-step" if spec.totp_secret else "without two-step, for the setup test"
        context.log(f"{'created' if created else 'reset'} {spec.email} ({two_step})")


def clear_rate_limits(context: SeedContext) -> None:
    """Sign-in rate-limit counters (see the module docstring for why all of them)."""
    _delete_cache_pattern(ALLAUTH_RATE_LIMIT_PATTERN)
    context.log("cleared sign-in rate limits")


def reset_universes(context: SeedContext) -> None:
    """Delete every universe owned by the E2E accounts (only theirs; see the docstring)."""
    from projects.models import Project

    owners = [context.users[spec.email] for spec in E2E_USERS]
    count = Project.all_objects.filter(owner__in=owners).count()
    Project.all_objects.filter(owner__in=owners).delete()
    context.log(f"deleted {count} universe(s) of the E2E accounts")


def seed_golden_universe(context: SeedContext) -> None:
    """The golden universe "Aryavarta" for `e2e-owner` (docs/guides/04 §2-§3)."""
    from core.tests.golden import build_golden_universe

    refs = build_golden_universe(context.users[E2E_OWNER.email])
    context.log(f"built {refs.project.title} (/projects/{refs.project.slug}) for {E2E_OWNER.email}")


READER_CHECK_TITLE = "Reader Check"


def seed_reader_check(context: SeedContext) -> None:
    """Universe "Reader Check" owned by `e2e-owner` with `e2e-second` as `reader` (US4 E2E:
    a reader sees no archive/trash/edit controls)."""
    from projects.services import add_member, create_project

    owner = context.users[E2E_OWNER.email]
    second = context.users[E2E_SECOND.email]
    project = create_project(owner=owner, title=READER_CHECK_TITLE)
    add_member(project=project, user=second, role="reader", invited_by=owner)
    context.log(
        f"built {project.title} (/projects/{project.slug}) for {E2E_OWNER.email}, "
        f"{E2E_SECOND.email} as reader"
    )


SeedStep = Callable[[SeedContext], None]
# In order. Later user stories append their steps here (see the module docstring).
SEED_STEPS: tuple[SeedStep, ...] = (
    seed_users,
    clear_rate_limits,
    reset_universes,
    seed_golden_universe,
    seed_reader_check,
)


class Command(BaseCommand):
    help = "Seed the E2E accounts and universes. Refused with production settings."

    def handle(self, *args: Any, **options: Any) -> None:
        if running_prod_settings():
            raise CommandError("seed_e2e is refused with production settings.")
        context = SeedContext(log=lambda line: self.stdout.write(f"seed_e2e: {line}"))
        with transaction.atomic():
            for step in SEED_STEPS:
                step(context)
        self.stdout.write("seed_e2e: done")
