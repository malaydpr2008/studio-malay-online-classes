"""Where test-data commands may run (`create_user --totp-secret`, `seed_e2e`).

An allow-list, not a block-list: only the dev, CI and test settings modules count as
non-production, and never when the session cookie is marked Secure (a sign of an HTTPS
deployment, whatever the module is called). Everything else is treated as production.
"""

from typing import Any

from django.conf import settings

PROD_SETTINGS_MODULE = "config.settings.prod"
NON_PROD_SETTINGS_MODULES = frozenset(
    {"config.settings.dev", "config.settings.ci", "config.settings.test"}
)


def settings_module() -> str:
    """The settings module in use. Overridden settings (`override_settings`, pytest's
    `settings` fixture) hide `SETTINGS_MODULE` behind a holder whose class attribute is None,
    so walk down to the holder that has it."""
    holder: Any = getattr(settings, "_wrapped", None)
    while holder is not None:
        own = vars(holder)
        if own.get("SETTINGS_MODULE"):
            return str(own["SETTINGS_MODULE"])
        holder = own.get("default_settings")
    return ""


def running_prod_settings() -> bool:
    module = settings_module()
    if module not in NON_PROD_SETTINGS_MODULES:
        return True
    return bool(getattr(settings, "SESSION_COOKIE_SECURE", False))
