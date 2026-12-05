"""Production refuses to start with unsafe settings.

Sources: docs/09-ops.md §5; specs/000-foundation/research.md R7;
specs/001-accounts-universe-workspace/research.md R12.

A pure function so tests can check each rule without importing prod.py.
"""

import base64
import binascii
from collections.abc import Sequence

WEAK_KEY_MARKERS = ("insecure", "ci-only", "dev-only", "test-only", "change-me", "changeme")
MIN_KEY_LENGTH = 50
# The fixed dev, ci and test MFA keys are in the repository (compose files, test.py): public.
KNOWN_NON_PROD_MFA_KEYS = (
    "zMmY8AcNqvRV4k_e78__IambUU9zqx-3oaC_A5AS7fQ=",  # infra/docker/compose.dev.yml
    "N7KJHlSmdo6zIH1T3iIHd6n5M6RLizsu83cn6OKLw-A=",  # infra/docker/compose.ci.yml
    "bhs75l_0fyOAYXnfI3t3hSJphaLydVF1PvPLWBC8lTw=",  # config/settings/test.py
)


def is_fernet_key(key: str) -> bool:
    """A Fernet key is 32 bytes in url-safe base64 (44 characters)."""
    try:
        return len(base64.urlsafe_b64decode(key.encode("ascii"))) == 32 and len(key) == 44
    except (binascii.Error, UnicodeEncodeError, ValueError):
        return False


def production_settings_errors(
    *,
    debug: bool,
    secret_key: str,
    allowed_hosts: Sequence[str],
    database_options: dict[str, object],
    email_backend: str,
    enable_admin: bool,
    mfa_encryption_key: str,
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
    if not is_fernet_key(mfa_encryption_key) or mfa_encryption_key in KNOWN_NON_PROD_MFA_KEYS:
        # it encrypts every account's two-step secret (Constitution VI)
        errors.append(
            "MFA_ENCRYPTION_KEY must be a new Fernet key (not the dev/ci/test key); "
            "see specs/001-accounts-universe-workspace/contracts/env.md"
        )
    return errors
