"""create_user, reset_mfa, export_auth_schema (research R2, R5, R6)."""

import io
import json

import pyotp
import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from django.core.management import CommandError, call_command

from accounts.models import User
from accounts.tests.totp import fresh_code

PASSWORD = "Kite-amber-river-7419"


def stdin_command(monkeypatch, password):
    monkeypatch.setattr("sys.stdin", io.StringIO(password + "\n"))


@pytest.mark.django_db
def test_create_user_makes_a_user_with_password_and_verified_email(monkeypatch):
    stdin_command(monkeypatch, PASSWORD)
    call_command(
        "create_user",
        "--email",
        "Owner@Studio.test",
        "--display-name",
        "Owner",
        "--password-from-stdin",
        stdout=io.StringIO(),
    )
    user = User.objects.get(email="owner@studio.test")
    assert user.display_name == "Owner"
    assert user.check_password(PASSWORD)
    assert EmailAddress.objects.filter(
        user=user, email=user.email, verified=True, primary=True
    ).exists()
    assert not Authenticator.objects.filter(user=user).exists()


@pytest.mark.django_db
def test_create_user_with_totp_secret_registers_totp_and_recovery_codes(monkeypatch):
    secret = pyotp.random_base32()
    stdin_command(monkeypatch, PASSWORD)
    call_command(
        "create_user",
        "--email",
        "e2e@studio.test",
        "--display-name",
        "E2E",
        "--password-from-stdin",
        "--totp-secret",
        secret,
        stdout=io.StringIO(),
    )
    user = User.objects.get(email="e2e@studio.test")
    types = set(Authenticator.objects.filter(user=user).values_list("type", flat=True))
    assert types == {"totp", "recovery_codes"}
    totp = Authenticator.objects.get(user=user, type="totp").wrap()
    assert totp.validate_code(fresh_code(secret))


@pytest.mark.django_db
def test_create_user_refuses_totp_secret_with_prod_settings(monkeypatch, settings):
    settings.SETTINGS_MODULE = "config.settings.prod"
    stdin_command(monkeypatch, PASSWORD)
    with pytest.raises(CommandError, match="production"):
        call_command(
            "create_user",
            "--email",
            "x@studio.test",
            "--display-name",
            "X",
            "--password-from-stdin",
            "--totp-secret",
            pyotp.random_base32(),
        )
    assert not User.objects.exists()


@pytest.mark.django_db
def test_create_user_allows_totp_secret_with_ci_settings(monkeypatch, settings):
    settings.SETTINGS_MODULE = "config.settings.ci"
    stdin_command(monkeypatch, PASSWORD)
    call_command(
        "create_user",
        "--email",
        "ci@studio.test",
        "--display-name",
        "CI",
        "--password-from-stdin",
        "--totp-secret",
        pyotp.random_base32(),
        stdout=io.StringIO(),
    )
    assert User.objects.filter(email="ci@studio.test").exists()


@pytest.mark.django_db
def test_create_user_refuses_duplicate_email(monkeypatch, user_factory):
    user_factory(email="taken@studio.test")
    stdin_command(monkeypatch, PASSWORD)
    with pytest.raises(CommandError, match="already exists"):
        call_command(
            "create_user",
            "--email",
            "TAKEN@studio.test",
            "--display-name",
            "X",
            "--password-from-stdin",
        )


@pytest.mark.django_db
@pytest.mark.parametrize("password", ["", "short", "12345678901"])
def test_create_user_refuses_empty_or_weak_password(monkeypatch, password):
    stdin_command(monkeypatch, password)
    with pytest.raises(CommandError):
        call_command(
            "create_user",
            "--email",
            "w@studio.test",
            "--display-name",
            "W",
            "--password-from-stdin",
        )
    assert not User.objects.exists()


@pytest.mark.django_db
def test_create_user_prompts_twice_and_refuses_mismatch(monkeypatch):
    answers = iter(["Kite-amber-river-7419", "different-Value-123"])
    monkeypatch.setattr("getpass.getpass", lambda prompt="": next(answers))
    with pytest.raises(CommandError, match="do not match"):
        call_command("create_user", "--email", "p@studio.test", "--display-name", "P")


@pytest.mark.django_db
def test_reset_mfa_deletes_every_authenticator(mfa_user):
    out = io.StringIO()
    call_command("reset_mfa", "--email", mfa_user.email.upper(), stdout=out)
    assert not Authenticator.objects.filter(user=mfa_user).exists()
    assert "Removed 2" in out.getvalue()


@pytest.mark.django_db
def test_reset_mfa_unknown_email_is_an_error():
    with pytest.raises(CommandError):
        call_command("reset_mfa", "--email", "nobody@studio.test")


def test_export_auth_schema_writes_sorted_json_without_database(tmp_path):
    """No django_db mark: any database access would fail this test (the gate runs it without
    the stack)."""
    target = tmp_path / "auth.json"
    call_command("export_auth_schema", "--file", str(target), stdout=io.StringIO())
    text = target.read_text(encoding="utf-8")
    schema = json.loads(text)
    assert text == json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    assert "openapi" in schema
    paths = schema["paths"]
    assert any(p.endswith("/auth/login") for p in paths)
    assert any(p.endswith("/auth/2fa/authenticate") for p in paths)
