"""Production refuses to start with unsafe settings.

Sources: docs/09-ops.md §5; specs/000-foundation/research.md R7;
specs/001-accounts-universe-workspace/research.md R12.

A pure function so tests can check each rule without importing prod.py.
"""

from collections.abc import Sequence

WEAK_KEY_MARKERS = ("insecure", "ci-only", "dev-only", "test-only", "change-me", "changeme")
MIN_KEY_LENGTH = 50


def production_settings_errors(
    *,
    debug: bool,
    secret_key: str,
    allowed_hosts: Sequence[str],
    database_options: dict[str, object],
    email_backend: str,
    enable_admin: bool,
) -> list[str]:
    errors: list[str] = []
    if debug:
        errors.append("DJANGO_DEBUG must be off in production")
    if len(secret_key) < MIN_KEY_LENGTH or any(m in secret_key.lower() for m in WEAK_KEY_MARKERS):
        errors.append(
            f"DJANGO_SECRET_KEY must be at least {MIN_KEY_LENGTH} random characters, "
            "not a dev/ci/test key"
        )
    if not allowed_hosts or "*" in allowed_hosts:
        errors.append("DJANGO_ALLOWED_HOSTS must list the real host names, never '*'")
    if database_options.get("sslmode") != "require":
        errors.append("DATABASE_URL must end with ?sslmode=require")
    if email_backend != "django.core.mail.backends.smtp.EmailBackend":
        errors.append("EMAIL_URL must be an SMTP URL")
    if enable_admin:
        # the admin login is password-only and would bypass two-step (Slice 001 research R12)
        errors.append("ENABLE_ADMIN must be false in production")
    return errors
