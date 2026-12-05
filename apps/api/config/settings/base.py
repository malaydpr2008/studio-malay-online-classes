"""Settings shared by every environment.

Values come from environment variables (specs/000-foundation/contracts/env.md,
specs/001-accounts-universe-workspace/contracts/env.md).
"""

from pathlib import Path

import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # apps/api

env = environ.Env()

SECRET_KEY = env("DJANGO_SECRET_KEY", default="")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
APP_VERSION = env("APP_VERSION", default="dev")
SITE_URL = env("SITE_URL", default="http://localhost:8180")
SERVE_API_SCHEMA = False
# Public sign-up stays closed; turning it on is the owner's decision (research R6)
ALLOW_SIGNUPS = env.bool("ALLOW_SIGNUPS", default=False)
# Django admin is a password-only form that bypasses two-step: dev only (research R12;
# production refuses it in guards.py)
ENABLE_ADMIN = env.bool("ENABLE_ADMIN", default=False)

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.postgres",
    "rest_framework",
    "drf_spectacular",
    "django_filters",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "allauth.mfa",
    "allauth.headless",
    "core",
    "accounts",
    "projects",
]
if ENABLE_ADMIN:
    INSTALLED_APPS += [
        "django.contrib.admin",
        "django.contrib.messages",
        "django.contrib.staticfiles",
    ]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    *(["django.contrib.messages.middleware.MessageMiddleware"] if ENABLE_ADMIN else []),
    "allauth.account.middleware.AccountMiddleware",
    "accounts.headless_views.MFASecretUnreadableMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                *(["django.contrib.messages.context_processors.messages"] if ENABLE_ADMIN else []),
            ]
        },
    },
]

DATABASES = {
    "default": env.db_url(
        "DATABASE_URL", default="postgres://studio:studio@postgres:5432/studio_db"
    )
}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
DATABASES["default"].setdefault("OPTIONS", {})["connect_timeout"] = 2

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("CACHE_URL", default="redis://redis:6379/3"),
        "KEY_PREFIX": "studio",
        "OPTIONS": {"SOCKET_CONNECT_TIMEOUT": 2, "SOCKET_TIMEOUT": 2},
    }
}

_email = env.email_url("EMAIL_URL", default="smtp://mailpit:1025")
EMAIL_BACKEND = _email["EMAIL_BACKEND"]
EMAIL_HOST = _email.get("EMAIL_HOST", "")
EMAIL_PORT = _email.get("EMAIL_PORT", 25)
EMAIL_HOST_USER = _email.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = _email.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = _email.get("EMAIL_USE_TLS", False)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="no-reply@studio.malayonlineclasses.in")

LANGUAGE_CODE = "en"
TIME_ZONE = "UTC"  # docs/domain/01-accounts-projects.md: store UTC, show in the user's timezone
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

MEDIA_ROOT = env("MEDIA_ROOT", default="/data/media")

CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://redis:6379/4")
CELERY_TASK_IGNORE_RESULT = True
CELERY_WORKER_CONCURRENCY = env.int("CELERY_WORKER_CONCURRENCY", default=2)  # RAM budget
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
# Beat runs inside the worker (`celery … worker -B`, research R11)
CELERY_TIMEZONE = "Asia/Kolkata"
CELERY_BEAT_SCHEDULE = {
    "purge-expired-trash": {
        "task": "core.tasks.purge_expired_trash",  # spec FR-017a (task: Slice 001 US4, T053)
        "schedule": crontab(hour=3, minute=30),
    },
}

REST_FRAMEWORK = {
    # allauth browser session only; anonymous → 401 (research R3)
    "DEFAULT_AUTHENTICATION_CLASSES": ["core.authentication.BrowserSessionAuthentication"],
    # signed in AND two-step set up, everywhere unless a view opts out (research R5)
    "DEFAULT_PERMISSION_CLASSES": ["core.permissions.SignedInWithMFA"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StudioCursorPagination",
    "PAGE_SIZE": 50,
    "EXCEPTION_HANDLER": "core.errors.api_exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Story Studio API",
    "DESCRIPTION": "Private API of studio.malayonlineclasses.in. Contract: docs/13-api.md.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],
    # one name for the shared "ok"/"error" choice set (health checks)
    "ENUM_NAME_OVERRIDES": {
        "CheckStatusEnum": ["ok", "error"],
        # one name per choice set, whatever the field is called (`my_role`, `role`, …)
        "ProjectRoleEnum": "projects.choices.ProjectRole",
        "ProjectModuleEnum": "projects.choices.ProjectModule",
    },
}

# ── Accounts & sign-in (Slice 001; research R1-R8, contracts/env.md) ───────────────────────
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14  # 14 days of inactivity (research R8)
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"  # readable by the web app (research R4)

ACCOUNT_ADAPTER = "accounts.adapters.AccountAdapter"
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*"]
ACCOUNT_EMAIL_VERIFICATION = "none"  # accounts are made by the owner (research R6)
ACCOUNT_PASSWORD_RESET_BY_CODE_ENABLED = False  # link-based reset (research R7)
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS = False  # same answer for unknown emails, no mail
ACCOUNT_MAX_EMAIL_ADDRESSES = 1  # one sign-in address per account; no adding a second one
ALLAUTH_TRUSTED_PROXY_COUNT = 1  # Caddy
ACCOUNT_RATE_LIMITS = {
    "login_failed": "10/15m/key,30/15m/ip",
    "reset_password": "5/15m/ip,3/15m/key",
    "reset_password_from_key": "20/15m/ip",
    "reauthenticate": "10/15m/user",
}

SOCIALACCOUNT_ADAPTER = "accounts.adapters.SocialAccountAdapter"
# Google signs in only to an account that already linked Google (no silent auto-link)
SOCIALACCOUNT_EMAIL_AUTHENTICATION = False
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = False
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_PROVIDERS: dict[str, dict[str, object]] = {}
if env("GOOGLE_CLIENT_ID", default=""):  # no id → no Google button (spec Assumptions)
    SOCIALACCOUNT_PROVIDERS["google"] = {
        "APPS": [{"client_id": env("GOOGLE_CLIENT_ID"), "secret": env("GOOGLE_CLIENT_SECRET")}],
        "SCOPE": ["profile", "email"],
    }

MFA_ADAPTER = "accounts.adapters.MFAAdapter"
MFA_SUPPORTED_TYPES = ["totp", "recovery_codes"]
MFA_TOTP_ISSUER = env("MFA_TOTP_ISSUER", default="Story Studio")
MFA_RECOVERY_CODE_COUNT = 10
# Fernet key that encrypts TOTP secrets and recovery-code seeds at rest (MFAAdapter.encrypt).
# Required wherever two-step is used; production refuses an empty, malformed or known key.
MFA_ENCRYPTION_KEY = env("MFA_ENCRYPTION_KEY", default="")

HEADLESS_ONLY = True
HEADLESS_CLIENTS = ("browser",)  # the web app is the only client (cookie session, research R2)
HEADLESS_SERVE_SPECIFICATION = False  # dev/ci only (follows SERVE_API_SCHEMA)
HEADLESS_FRONTEND_URLS = {
    "account_reset_password_from_key": f"{SITE_URL}/auth/reset?key={{key}}",
    "account_reset_password": f"{SITE_URL}/auth/reset",
    "socialaccount_login_error": f"{SITE_URL}/auth/login?error=social",
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
