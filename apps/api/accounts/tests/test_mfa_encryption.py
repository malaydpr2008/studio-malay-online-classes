"""Two-step secrets are encrypted at rest (`MFAAdapter.encrypt/decrypt`, Fernet with
`MFA_ENCRYPTION_KEY`; Constitution VI; contracts/env.md)."""

import pytest
from allauth.mfa.models import Authenticator
from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes
from cryptography.fernet import Fernet, InvalidToken
from django.core.exceptions import ImproperlyConfigured

from accounts.adapters import MFAAdapter, MFASecretUnreadable
from accounts.tests.flows import ME, signed_in

pytestmark = pytest.mark.django_db


def test_round_trip_and_ciphertext_differs():
    adapter = MFAAdapter()
    secret = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
    stored = adapter.encrypt(secret)
    assert stored != secret
    assert secret not in stored
    assert adapter.decrypt(stored) == secret
    assert adapter.encrypt(secret) != stored  # Fernet adds a random IV


def test_stored_totp_secret_is_not_the_plaintext(mfa_user):
    data = Authenticator.objects.get(user=mfa_user, type=Authenticator.Type.TOTP).data
    assert data["secret"] != mfa_user.totp_secret
    assert mfa_user.totp_secret not in str(data)
    assert MFAAdapter().decrypt(data["secret"]) == mfa_user.totp_secret


def test_recovery_code_seed_is_encrypted(mfa_user):
    authenticator = Authenticator.objects.get(user=mfa_user, type=Authenticator.Type.RECOVERY_CODES)
    seed = authenticator.data["seed"]
    decrypted = MFAAdapter().decrypt(seed)
    assert decrypted != seed
    assert len(RecoveryCodes(authenticator).get_unused_codes()) == 10


def test_sign_in_with_encrypted_secret_works(mfa_user):
    client = signed_in(mfa_user)
    assert client.get(ME).json()["mfa_enabled"] is True


def test_another_key_cannot_read_the_secret(mfa_user, settings):
    stored = Authenticator.objects.get(user=mfa_user, type=Authenticator.Type.TOTP).data["secret"]
    settings.MFA_ENCRYPTION_KEY = Fernet.generate_key().decode()
    with pytest.raises(MFASecretUnreadable) as caught:
        MFAAdapter().decrypt(stored)
    assert isinstance(caught.value.__cause__, InvalidToken)
    assert stored not in str(caught.value)


@pytest.mark.parametrize("key", ["", "not-a-fernet-key"])
def test_missing_or_malformed_key_fails_loudly(settings, key):
    settings.MFA_ENCRYPTION_KEY = key
    with pytest.raises(ImproperlyConfigured, match="MFA_ENCRYPTION_KEY"):
        MFAAdapter().encrypt("JBSWY3DPEHPK3PXP")
