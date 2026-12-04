"""Account writes. Accounts are made on the server only (sign-up is closed; research R6)."""

from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from rest_framework.exceptions import ValidationError as DRFValidationError

from accounts.choices import Theme
from accounts.managers import normalise_email
from accounts.models import User, default_editor_prefs
from accounts.validators import validate_timezone


def activate_totp(user: User, secret: str) -> None:
    """Register a TOTP authenticator with a known base32 secret plus recovery codes, as allauth
    does after a successful setup. For `create_user --totp-secret` (non-prod) and tests."""
    from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
    from allauth.mfa.totp.internal.auth import TOTP

    TOTP.activate(user, secret)
    RecoveryCodes.activate(user)


@transaction.atomic
def create_user_account(
    *, email: str, display_name: str, password: str, totp_secret: str | None = None
) -> User:
    """A user with a usable password (spec FR-005c) and a verified primary email address
    (allauth requires one before an authenticator can be added)."""
    from allauth.account.models import EmailAddress

    email = normalise_email(email)
    validate_email(email)
    display_name = display_name.strip()
    if not display_name or len(display_name) > 100:
        raise ValidationError("Display name must have 1-100 characters.")
    if User.objects.filter(email__iexact=email).exists():
        raise ValidationError("A user with this email already exists.")
    user = User(email=email, display_name=display_name)
    validate_password(password, user)
    user = User.objects.create_user(email, display_name, password)
    EmailAddress.objects.create(user=user, email=email, verified=True, primary=True)
    if totp_secret:
        activate_totp(user, totp_secret)
    return user


EDITOR_PREF_KEYS = frozenset(default_editor_prefs())


@transaction.atomic
def update_me(user: User, **fields: Any) -> User:
    """PATCH /me/ (contracts/api.md §3; data-model.md §2, Doc issue D8).

    Accepts `display_name`, `timezone`, `preferred_theme`, `editor_prefs`. `editor_prefs` is
    merged key by key into the current dict, then the whole dict is checked (shape and ranges;
    unknown keys refused). Field errors → 400 under the field name (nested keys as
    `editor_prefs.<key>`).
    """
    from accounts.serializers import EditorPrefsSerializer

    changed: list[str] = []
    if "display_name" in fields:
        name = str(fields["display_name"] or "").strip()
        if not name or len(name) > 100:
            raise DRFValidationError({"display_name": ["Use 1-100 characters."]})
        user.display_name = name
        changed.append("display_name")
    if "timezone" in fields:
        try:
            validate_timezone(fields["timezone"])
        except ValidationError as error:
            raise DRFValidationError({"timezone": error.messages}) from error
        user.timezone = fields["timezone"]
        changed.append("timezone")
    if "preferred_theme" in fields:
        if fields["preferred_theme"] not in Theme.values:
            raise DRFValidationError({"preferred_theme": ["Choose light, sepia or dark."]})
        user.preferred_theme = fields["preferred_theme"]
        changed.append("preferred_theme")
    if "editor_prefs" in fields:
        incoming = fields["editor_prefs"]
        if not isinstance(incoming, dict):
            raise DRFValidationError({"editor_prefs": ["Send an object."]})
        unknown = sorted(set(incoming) - EDITOR_PREF_KEYS)
        if unknown:
            raise DRFValidationError(
                {"editor_prefs": {key: ["Unknown preference."] for key in unknown}}
            )
        current = user.editor_prefs if isinstance(user.editor_prefs, dict) else {}
        merged = {**default_editor_prefs(), **current, **incoming}
        checked = EditorPrefsSerializer(data=merged)
        if not checked.is_valid():
            raise DRFValidationError({"editor_prefs": checked.errors})
        user.editor_prefs = {key: checked.validated_data[key] for key in default_editor_prefs()}
        changed.append("editor_prefs")
    if changed:
        user.save(update_fields=changed)
    return user
