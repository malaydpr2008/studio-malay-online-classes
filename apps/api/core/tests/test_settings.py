"""Production refuses unsafe settings (research R7; docs/09-ops.md §5)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from config.settings.guards import production_settings_errors

GOOD = {
    "debug": False,
    "secret_key": "k" * 20 + "Zx9!q" * 8,
    "allowed_hosts": ["studio.malayonlineclasses.in"],
    "database_options": {"sslmode": "require"},
    "email_backend": "django.core.mail.backends.smtp.EmailBackend",
    "enable_admin": False,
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
