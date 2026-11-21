"""pytest settings: CI settings with a fixed key and eager Celery. The database and Redis come from
DATABASE_URL / CACHE_URL (dev stack or the gate's throwaway services)."""

from .ci import *  # noqa: F403

SECRET_KEY = "test-only-secret-key-not-used-anywhere-else-0123456789"  # noqa: S105
ALLOWED_HOSTS = ["testserver", "localhost"]
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
