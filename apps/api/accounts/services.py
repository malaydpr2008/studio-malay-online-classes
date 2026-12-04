"""Account writes. Accounts are made on the server only (sign-up is closed; research R6)."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from accounts.managers import normalise_email
from accounts.models import User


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
