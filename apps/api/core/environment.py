"""Where test-data commands may run (`create_user --totp-secret`, `seed_e2e`).

An allow-list, not a block-list: only the dev, CI and test settings modules count as
non-production, and never when the session cookie is marked Secure or the database asks for
TLS (`sslmode=require`): signs of the production deployment, whatever the module is called.
Everything else is treated as production.
"""

import os
from typing import Any
from urllib.parse import parse_qs, urlsplit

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


# libpq modes that insist on TLS: only the production database is reached that way
SSL_REQUIRED_MODES = frozenset({"require", "verify-ca", "verify-full"})


def database_requires_ssl() -> bool:
    """Any configured database (or the raw DATABASE_URL) asks for TLS (`sslmode=require`)."""
    for database in getattr(settings, "DATABASES", {}).values():
        if str(database.get("OPTIONS", {}).get("sslmode", "")).lower() in SSL_REQUIRED_MODES:
            return True
    query = parse_qs(urlsplit(os.environ.get("DATABASE_URL", "")).query)
    return any(mode.lower() in SSL_REQUIRED_MODES for mode in query.get("sslmode", []))


def running_prod_settings() -> bool:
    module = settings_module()
    if module not in NON_PROD_SETTINGS_MODULES:
        return True
    if getattr(settings, "SESSION_COOKIE_SECURE", False):
        return True
    return database_requires_ssl()
