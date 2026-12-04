"""Production refusal for test-data commands is an allow-list (core/environment.py)."""

import pytest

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
