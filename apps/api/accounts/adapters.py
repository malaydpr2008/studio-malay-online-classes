"""allauth adapters: sign-up closed, TOTP cannot be switched off, wrong-code throttle,
two-step secrets encrypted at rest.

Sources: research R5, R6; spec FR-003, FR-005a; Constitution VI; contracts/env.md
(`MFA_ENCRYPTION_KEY`).
"""

from typing import Any

from allauth.account.adapter import DefaultAccountAdapter
from allauth.core.internal import ratelimit
from allauth.mfa.adapter import DefaultMFAAdapter
from allauth.mfa.models import Authenticator
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from cryptography.fernet import Fernet
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest

# FR-005a: at most 5 wrong two-step codes (authenticator or recovery) per account in 5 minutes,
# then 429 until the window passes. allauth 65.23's own check shares the password `login_failed`
# rate (10/15m per key in R7) and answers 400 `too_many_login_attempts`, so we count separately.
MFA_WRONG_CODE_ACTION = "mfa_wrong_code"
MFA_WRONG_CODE_RATES = {MFA_WRONG_CODE_ACTION: "5/5m/key"}


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request: HttpRequest) -> bool:
        return bool(settings.ALLOW_SIGNUPS)


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request: HttpRequest, sociallogin: Any) -> bool:
        return bool(settings.ALLOW_SIGNUPS)


def mfa_fernet() -> Fernet:
    """The cipher for TOTP secrets and recovery-code seeds (key: `MFA_ENCRYPTION_KEY`)."""
    key = str(getattr(settings, "MFA_ENCRYPTION_KEY", "") or "")
    if not key:
        raise ImproperlyConfigured(
            "MFA_ENCRYPTION_KEY is not set "
            "(specs/001-accounts-universe-workspace/contracts/env.md)."
        )
    try:
        return Fernet(key.encode())
    except ValueError as error:
        raise ImproperlyConfigured("MFA_ENCRYPTION_KEY is not a Fernet key.") from error


class MFAAdapter(DefaultMFAAdapter):
    # allauth stores the TOTP secret and the recovery-code seed through these two hooks, so the
    # database never holds them in the clear (Constitution VI).
    def encrypt(self, text: str) -> str:
        return mfa_fernet().encrypt(text.encode()).decode()

    def decrypt(self, encrypted_text: str) -> str:
        return mfa_fernet().decrypt(encrypted_text.encode()).decode()

    def can_delete_authenticator(self, authenticator: Authenticator) -> bool:
        # Two-step is required for every account (Clarification Q1): TOTP cannot be switched off.
        # Lost device: `manage.py reset_mfa --email …` on the server.
        return bool(authenticator.type != Authenticator.Type.TOTP)

    @staticmethod
    def _wrong_code_key(user: Any) -> str:
        return f"mfa-wrong-code-user-{user.pk}"

    def wrong_code_allowed(self, request: HttpRequest, user: Any) -> bool:
        """False once the account has used up its wrong codes for the window."""
        usage = ratelimit.consume(
            request,
            app="accounts",
            action=MFA_WRONG_CODE_ACTION,
            config=MFA_WRONG_CODE_RATES,
            key=self._wrong_code_key(user),
            dry_run=True,
        )
        return usage is not None

    def record_wrong_code(self, request: HttpRequest, user: Any) -> None:
        ratelimit.consume(
            request,
            app="accounts",
            action=MFA_WRONG_CODE_ACTION,
            config=MFA_WRONG_CODE_RATES,
            key=self._wrong_code_key(user),
        )
