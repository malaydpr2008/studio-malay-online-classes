"""Which settings module is running. Test-data commands (`create_user --totp-secret`,
`seed_e2e`) refuse production settings and run everywhere else (dev, ci, test)."""

from django.conf import settings

PROD_SETTINGS_MODULE = "config.settings.prod"


def running_prod_settings() -> bool:
    return str(getattr(settings, "SETTINGS_MODULE", "")) == PROD_SETTINGS_MODULE
