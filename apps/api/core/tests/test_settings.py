"""Production refuses unsafe settings (research R7; docs/09-ops.md §5)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from config.settings.guards import (
    KNOWN_NON_PROD_MFA_KEYS,
    is_fernet_key,
    production_settings_errors,
)

GOOD = {
    "debug": False,
    "secret_key": "k" * 20 + "Zx9!q" * 8,
    "allowed_hosts": ["studio.malayonlineclasses.in"],
    "database_options": {"sslmode": "require"},
    "email_backend": "django.core.mail.backends.smtp.EmailBackend",
    "enable_admin": False,
    # a real-looking Fernet key made for this test only
    "mfa_encryption_key": "hX0Yx3w1rD5S2iN8yq0Hc4m7kZ9L3pVtB6uF1eJ2aQo=",
}


def errors(**changes):
    return production_settings_errors(**{**GOOD, **changes})


def test_good_settings_pass():
    assert errors() == []


def test_debug_refused():
    assert any("DEBUG" in e for e in errors(debug=True))


@pytest.mark.parametrize(
    "key",
    [
        "short",
        "ci-only-not-secret-" + "x" * 60,
        "dev-only-" + "y" * 60,
        "django-insecure-" + "z" * 60,
    ],
)
def test_weak_secret_key_refused(key):
    assert any("SECRET_KEY" in e for e in errors(secret_key=key))


@pytest.mark.parametrize("hosts", [[], ["*"], ["studio.malayonlineclasses.in", "*"]])
def test_wildcard_or_missing_hosts_refused(hosts):
    assert any("ALLOWED_HOSTS" in e for e in errors(allowed_hosts=hosts))


@pytest.mark.parametrize("options", [{}, {"sslmode": "prefer"}, {"sslmode": "disable"}])
def test_database_without_ssl_refused(options):
    assert any("sslmode" in e for e in errors(database_options=options))


def test_non_smtp_email_refused():
    assert any(
        "EMAIL_URL" in e
        for e in errors(email_backend="django.core.mail.backends.console.EmailBackend")
    )


def test_admin_refused_in_production():
    """Slice 001 research R12: the admin login would bypass two-step."""
    assert any("ENABLE_ADMIN" in e for e in errors(enable_admin=True))


@pytest.mark.parametrize(
    "key",
    [
        "",
        "not-a-fernet-key",
        "x" * 44,  # right length, not 32 bytes of base64
        "hX0Yx3w1rD5S2iN8yq0Hc4m7kZ9L3pVtB6uF1eJ2aQ",  # padding missing
        *KNOWN_NON_PROD_MFA_KEYS,  # public dev/ci/test keys
    ],
)
def test_missing_malformed_or_known_mfa_key_refused(key):
    assert any("MFA_ENCRYPTION_KEY" in e for e in errors(mfa_encryption_key=key))


def test_is_fernet_key():
    from cryptography.fernet import Fernet

    assert is_fernet_key(Fernet.generate_key().decode())
    assert not is_fernet_key("é" * 44)


def test_importing_prod_settings_with_unsafe_env_fails():
    api_dir = Path(__file__).resolve().parents[2]
    env = {
        "PATH": os.environ.get("PATH", ""),
        "DJANGO_SETTINGS_MODULE": "config.settings.prod",
        "DJANGO_SECRET_KEY": "dev-only-short",
        "DJANGO_ALLOWED_HOSTS": "*",
        "DATABASE_URL": "postgres://u:p@db:5432/x",
        "EMAIL_URL": "consolemail://",
        "ENABLE_ADMIN": "true",
    }
    result = subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        cwd=api_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode != 0
    assert "Unsafe production settings" in result.stderr
    assert "ENABLE_ADMIN" in result.stderr
    assert "MFA_ENCRYPTION_KEY" in result.stderr  # not set at all
