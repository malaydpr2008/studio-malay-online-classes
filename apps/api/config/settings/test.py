"""pytest settings: CI settings with a fixed key and eager Celery. The database and Redis come from
DATABASE_URL / CACHE_URL (dev stack or the gate's throwaway services)."""

from .ci import *  # noqa: F403
from .ci import CACHES, INSTALLED_APPS

SECRET_KEY = "test-only-secret-key-not-used-anywhere-else-0123456789"  # noqa: S105
ALLOWED_HOSTS = ["testserver", "localhost"]
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
# Fixed, public, test-only Fernet key (guards.py refuses it in production)
MFA_ENCRYPTION_KEY = "bhs75l_0fyOAYXnfI3t3hSJphaLydVF1PvPLWBC8lTw="
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # fast tests only
# Own key prefix, so tests can clear their keys (rate limits) without touching the dev stack's
CACHES = {"default": {**CACHES["default"], "KEY_PREFIX": "studio-test"}}
# Tests drive the real social sign-in pipeline through allauth's fake provider (research R1)
INSTALLED_APPS = [*INSTALLED_APPS, "allauth.socialaccount.providers.dummy"]
