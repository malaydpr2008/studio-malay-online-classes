from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import (
    ALLOWED_HOSTS,
    DATABASES,
    EMAIL_BACKEND,
    ENABLE_ADMIN,
    MFA_ENCRYPTION_KEY,
    SECRET_KEY,
    env,
)
from .guards import production_settings_errors

DEBUG = env.bool("DJANGO_DEBUG", default=False)
SERVE_API_SCHEMA = False

# Behind Cloudflare Tunnel → Caddy: trust Caddy's X-Forwarded-Proto
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

_errors = production_settings_errors(
    debug=DEBUG,
    secret_key=SECRET_KEY,
    allowed_hosts=ALLOWED_HOSTS,
    database_options=DATABASES["default"].get("OPTIONS", {}),
    email_backend=EMAIL_BACKEND,
    enable_admin=ENABLE_ADMIN,
    mfa_encryption_key=MFA_ENCRYPTION_KEY,
)
if _errors:
    raise ImproperlyConfigured("Unsafe production settings:\n- " + "\n- ".join(_errors))
