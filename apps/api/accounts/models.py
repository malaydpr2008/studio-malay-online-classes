"""`User` (docs/domain/01-accounts-projects.md §1;
specs/001-accounts-universe-workspace/data-model.md §2).

Sign-in, Google and TOTP live in django-allauth's own tables; they are not duplicated here.
"""

from typing import Any

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone as dj_timezone

from accounts.choices import Theme
from accounts.managers import UserManager
from accounts.validators import validate_timezone
from core.models import UUIDModel

DEFAULT_TIMEZONE = "Asia/Kolkata"


def default_editor_prefs() -> dict[str, Any]:
    """data-model.md §2 (Doc issue D8)."""
    return {
        "font": "literata",
        "font_size": 18,
        "line_height": 1.8,
        "page_width": "medium",
        "typewriter_scroll": False,
    }


class User(AbstractBaseUser, PermissionsMixin, UUIDModel):
    email = models.EmailField(unique=True)
    display_name = models.CharField(max_length=100)
    timezone = models.CharField(
        max_length=64, default=DEFAULT_TIMEZONE, validators=[validate_timezone]
    )
    preferred_theme = models.CharField(max_length=32, choices=Theme.choices, default=Theme.LIGHT)
    editor_prefs = models.JSONField(default=default_editor_prefs)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=dj_timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["display_name"]

    def __str__(self) -> str:
        return self.email
