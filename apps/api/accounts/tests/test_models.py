"""User model (docs/domain/01-accounts-projects.md §1; data-model.md §2)."""

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from accounts.models import User
from accounts.validators import validate_timezone

pytestmark = pytest.mark.django_db


def test_auth_user_model_is_ours():
    assert get_user_model() is User


def test_manager_stores_email_stripped_and_lowercase():
    user = User.objects.create_user("  Owner@Studio.TEST ", "Owner", "x")
    assert user.email == "owner@studio.test"


def test_defaults():
    user = User.objects.create_user("a@studio.test", "A", "x")
    assert user.timezone == "Asia/Kolkata"
    assert user.preferred_theme == "light"
    assert user.editor_prefs == {
        "font": "literata",
        "font_size": 18,
        "line_height": 1.8,
        "page_width": "medium",
        "typewriter_scroll": False,
    }
    assert user.is_active and not user.is_staff and not user.is_superuser
    assert user.date_joined is not None


def test_editor_prefs_default_is_a_fresh_dict():
    first = User.objects.create_user("a@studio.test", "A", "x")
    first.editor_prefs["font_size"] = 28
    second = User.objects.create_user("b@studio.test", "B", "x")
    assert second.editor_prefs["font_size"] == 18


def test_email_is_unique():
    User.objects.create_user("a@studio.test", "A", "x")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("A@studio.test", "Other", "x")


def test_superuser_is_staff():
    admin = User.objects.create_superuser("admin@studio.test", "Admin", "x")
    assert admin.is_staff and admin.is_superuser


@pytest.mark.parametrize("name", ["Asia/Kolkata", "UTC", "America/New_York"])
def test_valid_time_zones(name):
    validate_timezone(name)


@pytest.mark.parametrize("name", ["Mars/Olympus", "", " Asia/Kolkata", "../etc/passwd"])
def test_unknown_time_zone_is_refused(name):
    with pytest.raises(ValidationError, match=r"Unknown time zone\."):
        validate_timezone(name)
