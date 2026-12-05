"""Production refusal for test-data commands is an allow-list (core/environment.py)."""

import pytest
from django.conf import settings as django_settings

from core.environment import running_prod_settings


@pytest.mark.parametrize(
    "module", ["config.settings.dev", "config.settings.ci", "config.settings.test"]
)
def test_dev_ci_and_test_are_allowed(settings, module):
    settings.SETTINGS_MODULE = module
    settings.SESSION_COOKIE_SECURE = False
    assert running_prod_settings() is False


@pytest.mark.parametrize(
    "module",
    ["config.settings.prod", "config.settings.production", "config.settings.staging", "x"],
)
def test_every_other_module_counts_as_production(settings, module):
    settings.SETTINGS_MODULE = module
    settings.SESSION_COOKIE_SECURE = False
    assert running_prod_settings() is True


def test_secure_session_cookie_counts_as_production_even_with_dev_settings(settings):
    settings.SETTINGS_MODULE = "config.settings.dev"
    settings.SESSION_COOKIE_SECURE = True
    assert running_prod_settings() is True


def test_later_overrides_do_not_hide_the_module(settings):
    settings.SETTINGS_MODULE = "config.settings.ci"
    settings.SESSION_COOKIE_SECURE = False
    settings.ALLOW_SIGNUPS = False  # any later override
    assert running_prod_settings() is False


def test_the_real_test_settings_are_allowed():
    assert running_prod_settings() is False


@pytest.mark.django_db
def test_seed_e2e_refuses_unknown_settings(settings):
    from django.core.management import CommandError, call_command

    settings.SETTINGS_MODULE = "config.settings.staging"
    with pytest.raises(CommandError, match="production"):
        call_command("seed_e2e")


@pytest.mark.parametrize("mode", ["require", "verify-full", "REQUIRE"])
def test_database_with_ssl_counts_as_production(settings, monkeypatch, mode):
    settings.SETTINGS_MODULE = "config.settings.ci"
    settings.SESSION_COOKIE_SECURE = False
    # patched in place and undone by monkeypatch (no database access in these tests)
    monkeypatch.setitem(django_settings.DATABASES["default"]["OPTIONS"], "sslmode", mode)
    assert running_prod_settings() is True


@pytest.mark.parametrize("mode", ["disable", "prefer"])
def test_database_without_required_ssl_is_fine(settings, monkeypatch, mode):
    settings.SETTINGS_MODULE = "config.settings.ci"
    settings.SESSION_COOKIE_SECURE = False
    # patched in place and undone by monkeypatch (no database access in these tests)
    monkeypatch.setitem(django_settings.DATABASES["default"]["OPTIONS"], "sslmode", mode)
    assert running_prod_settings() is False


def test_database_url_with_sslmode_require_counts_as_production(settings, monkeypatch):
    settings.SETTINGS_MODULE = "config.settings.ci"
    settings.SESSION_COOKIE_SECURE = False
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@db:5432/studio_db?sslmode=require")
    assert running_prod_settings() is True
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@db:5432/studio_db")
    assert running_prod_settings() is False
