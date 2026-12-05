"""`seed_e2e`: the browser tests' accounts (plan §Delegation 3; tasks T034)."""

import io

import pyotp
import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import Client

from accounts.adapters import MFAAdapter
from accounts.models import User
from accounts.services import activate_totp
from accounts.tests.flows import ME, login, pending_flows, post
from accounts.tests.totp import fresh_code
from core.management.commands import seed_e2e
from core.management.commands._e2e_users import E2E_FRESH, E2E_OWNER, E2E_SECOND, E2E_USERS

pytestmark = pytest.mark.django_db
OWNER_SECRET: str = E2E_OWNER.totp_secret or ""
SECOND_SECRET: str = E2E_SECOND.totp_secret or ""


def run() -> str:
    out = io.StringIO()
    call_command("seed_e2e", stdout=out)
    return out.getvalue()


def types_of(user) -> set[str]:
    return set(Authenticator.objects.filter(user=user).values_list("type", flat=True))


def test_refused_with_production_settings(settings):
    settings.SETTINGS_MODULE = "config.settings.prod"
    with pytest.raises(CommandError, match="production"):
        run()
    assert not User.objects.exists()


def test_constants_are_distinct_valid_test_values():
    assert {u.email for u in E2E_USERS} == {
        "e2e-owner@studio.test",
        "e2e-second@studio.test",
        "e2e-fresh@studio.test",
    }
    assert len({u.password for u in E2E_USERS}) == 3
    for secret in (E2E_OWNER.totp_secret, E2E_SECOND.totp_secret):
        assert secret and len(secret) == 32
        pyotp.TOTP(secret).now()  # valid base32
    assert E2E_OWNER.totp_secret != E2E_SECOND.totp_secret
    assert E2E_FRESH.totp_secret is None


def test_creates_the_three_accounts():
    output = run()
    for spec in E2E_USERS:
        user = User.objects.get(email=spec.email)
        assert user.display_name == spec.display_name
        assert user.check_password(spec.password)
        assert EmailAddress.objects.filter(
            user=user, email=spec.email, verified=True, primary=True
        ).exists()
        assert f"created {spec.email}" in output
    owner = User.objects.get(email=E2E_OWNER.email)
    assert types_of(owner) == {"totp", "recovery_codes"}
    assert types_of(User.objects.get(email=E2E_SECOND.email)) == {"totp", "recovery_codes"}
    assert types_of(User.objects.get(email=E2E_FRESH.email)) == set()
    # the secret is stored encrypted, and the fixed secret's codes are accepted
    stored = Authenticator.objects.get(user=owner, type="totp").data["secret"]
    assert stored != E2E_OWNER.totp_secret
    assert MFAAdapter().decrypt(stored) == E2E_OWNER.totp_secret
    assert "done" in output


@pytest.mark.parametrize("spec", [E2E_OWNER, E2E_SECOND], ids=lambda s: s.email)
def test_seeded_accounts_sign_in_with_password_and_fixed_totp(spec):
    run()
    client = Client()
    response = login(client, spec.email, spec.password)
    assert pending_flows(response) == ["mfa_authenticate"]
    assert (
        post(
            client, "/auth/2fa/authenticate", {"code": fresh_code(spec.totp_secret or "")}
        ).status_code
        == 200
    )
    assert client.get(ME).json()["mfa_enabled"] is True


def test_fresh_account_signs_in_without_code_and_must_set_up():
    run()
    client = Client()
    assert login(client, E2E_FRESH.email, E2E_FRESH.password).status_code == 200
    assert client.get(ME).json()["mfa_enabled"] is False


def test_second_run_resets_instead_of_duplicating():
    run()
    owner = User.objects.get(email=E2E_OWNER.email)
    fresh = User.objects.get(email=E2E_FRESH.email)
    # what an E2E run may leave behind
    owner.set_password("Changed-by-reset-test-77")
    owner.display_name = "Renamed"
    owner.preferred_theme = "dark"
    owner.timezone = "Europe/London"
    owner.editor_prefs = {**owner.editor_prefs, "font_size": 26}
    owner.save()
    Authenticator.objects.filter(user=owner, type="totp").delete()
    activate_totp(fresh, pyotp.random_base32())  # the setup test ran

    output = run()

    assert User.objects.filter(email__endswith="@studio.test").count() == 3
    owner.refresh_from_db()
    assert owner.check_password(E2E_OWNER.password)
    assert owner.display_name == E2E_OWNER.display_name
    assert (owner.preferred_theme, owner.timezone) == ("light", "Asia/Kolkata")
    assert owner.editor_prefs["font_size"] == 18
    assert Authenticator.objects.filter(user=owner).count() == 2
    assert (
        MFAAdapter().decrypt(Authenticator.objects.get(user=owner, type="totp").data["secret"])
        == E2E_OWNER.totp_secret
    )
    assert types_of(fresh) == set()
    assert f"reset {E2E_OWNER.email}" in output


def test_rerun_ends_earlier_sessions_of_the_seeded_accounts():
    run()
    client = Client()
    login(client, E2E_OWNER.email, E2E_OWNER.password)
    post(client, "/auth/2fa/authenticate", {"code": fresh_code(OWNER_SECRET)})
    assert client.get(ME).status_code == 200
    run()
    assert client.get(ME).status_code == 401


def test_rerun_restores_recovery_codes():
    from allauth.mfa.recovery_codes.internal.auth import RecoveryCodes

    run()
    owner = User.objects.get(email=E2E_OWNER.email)
    codes = RecoveryCodes(Authenticator.objects.get(user=owner, type="recovery_codes"))
    codes.validate_code(codes.get_unused_codes()[0])
    assert len(codes.get_unused_codes()) == 9
    run()
    fresh_codes = RecoveryCodes(Authenticator.objects.get(user=owner, type="recovery_codes"))
    assert len(fresh_codes.get_unused_codes()) == 10


def test_rerun_clears_sign_in_rate_limits():
    run()
    for _ in range(10):
        login(Client(), E2E_OWNER.email, "Wrong-pass-0000")
    assert login(Client(), E2E_OWNER.email, E2E_OWNER.password).status_code == 429
    # wrong two-step codes for the second account
    client = Client()
    login(client, E2E_SECOND.email, E2E_SECOND.password)
    for _ in range(5):
        post(client, "/auth/2fa/authenticate", {"code": "000000"})
    assert (
        post(client, "/auth/2fa/authenticate", {"code": fresh_code(SECOND_SECRET)}).status_code
        == 429
    )

    run()

    assert pending_flows(login(Client(), E2E_OWNER.email, E2E_OWNER.password)) == [
        "mfa_authenticate"
    ]
    client = Client()
    login(client, E2E_SECOND.email, E2E_SECOND.password)
    assert (
        post(client, "/auth/2fa/authenticate", {"code": fresh_code(SECOND_SECRET)}).status_code
        == 200
    )


def test_rerun_clears_used_code_markers():
    """A code used in the last run's 30 s window works again in the next run."""
    run()
    owner = User.objects.get(email=E2E_OWNER.email)
    code = fresh_code(OWNER_SECRET)
    assert Authenticator.objects.get(user=owner, type="totp").wrap().validate_code(code)
    assert not Authenticator.objects.get(user=owner, type="totp").wrap().validate_code(code)
    run()
    assert Authenticator.objects.get(user=owner, type="totp").wrap().validate_code(code)


def test_unrelated_cache_keys_survive():
    cache.set("unrelated-key", "kept")
    run()
    assert cache.get("unrelated-key") == "kept"


def test_steps_run_in_order_and_users_come_first():
    assert seed_e2e.SEED_STEPS[0] is seed_e2e.seed_users
    calls: list[str] = []
    context = seed_e2e.SeedContext(log=calls.append)
    for step in seed_e2e.SEED_STEPS:
        step(context)
    assert set(context.users) == {u.email for u in E2E_USERS}


# ── universes (US2): golden "Aryavarta" for e2e-owner ─────────────────────────────────────


def golden_of(owner):
    from projects.models import Project

    return Project.all_objects.filter(owner=owner, title="Aryavarta")


def universes_of(owner):
    from projects.models import Project

    return Project.all_objects.filter(owner=owner)


def test_builds_aryavarta_for_the_owner_only():
    from projects.models import ProjectMember

    output = run()
    owner = User.objects.get(email=E2E_OWNER.email)
    second = User.objects.get(email=E2E_SECOND.email)
    (project,) = golden_of(owner)
    assert (project.title, project.slug, project.default_language) == (
        "Aryavarta",
        "aryavarta",
        "en",
    )
    assert project.deleted_at is None and project.archived_at is None
    assert list(ProjectMember.objects.filter(project=project).values_list("user", flat=True)) == [
        owner.pk
    ]
    assert not ProjectMember.objects.filter(user=second, project=project).exists()
    assert "/projects/aryavarta" in output


def test_rerun_resets_the_e2e_universes():
    from django.utils import timezone

    from projects.models import Project, ProjectMember
    from projects.services import add_member, create_project

    run()
    owner = User.objects.get(email=E2E_OWNER.email)
    second = User.objects.get(email=E2E_SECOND.email)
    golden = golden_of(owner).get()
    # what an E2E run may leave behind
    create_project(owner=owner, title="Aryavarta")  # aryavarta-2
    create_project(owner=second, title="Second's world")
    add_member(project=golden, user=second, role="reader")
    Project.objects.filter(pk=golden.pk).update(title="Renamed", archived_at=timezone.now())

    run()

    (project,) = golden_of(owner)
    assert (project.title, project.slug, project.archived_at) == ("Aryavarta", "aryavarta", None)
    assert not universes_of(second).exists()
    assert sorted(universes_of(owner).values_list("title", flat=True)) == [
        "Aryavarta",
        "Reader Check",
    ]
    assert list(
        ProjectMember.objects.filter(user=second).values_list("project__title", "role")
    ) == [("Reader Check", "reader")]


def test_rerun_rebuilds_a_trashed_golden_universe():
    from django.utils import timezone

    from projects.models import Project

    run()
    owner = User.objects.get(email=E2E_OWNER.email)
    Project.all_objects.filter(owner=owner).update(deleted_at=timezone.now())
    run()
    (project,) = golden_of(owner)
    assert (project.slug, project.deleted_at) == ("aryavarta", None)


def test_reset_leaves_other_accounts_universes_alone(project_factory):
    from projects.models import Project

    keep = project_factory(title="Aryavarta")
    run()
    run()
    assert Project.all_objects.filter(pk=keep.pk).exists()


def test_second_account_cannot_open_the_golden_universe():
    run()
    client = Client()
    login(client, E2E_SECOND.email, E2E_SECOND.password)
    post(client, "/auth/2fa/authenticate", {"code": fresh_code(SECOND_SECRET)})
    response = client.get("/api/v1/projects/by-slug/aryavarta/")
    assert response.status_code == 404


def test_reader_check_has_owner_and_second_as_reader():
    from projects.models import Project, ProjectMember

    output = run()
    owner = User.objects.get(email=E2E_OWNER.email)
    second = User.objects.get(email=E2E_SECOND.email)
    project = Project.objects.get(owner=owner, title="Reader Check")
    assert project.slug == "reader-check"
    members = dict(ProjectMember.objects.filter(project=project).values_list("user", "role"))
    assert members == {owner.pk: "owner", second.pk: "reader"}
    assert "Reader Check" in output
    run()  # a rerun rebuilds it once, never twice
    assert Project.all_objects.filter(owner=owner, title="Reader Check").count() == 1


def test_seed_steps_order_after_users():
    names = [step.__name__ for step in seed_e2e.SEED_STEPS]
    assert names == [
        "seed_users",
        "clear_rate_limits",
        "reset_universes",
        "seed_golden_universe",
        "seed_reader_check",
    ]


def test_rerun_clears_the_throttle_address_counter():
    """US1 E2E throttles `e2e-throttle@studio.test` (no account); a rerun lets it start over."""
    run()
    address = "e2e-throttle@studio.test"
    for _ in range(10):
        login(Client(), address, "wrong-password-1")
    assert login(Client(), address, "wrong-password-1").status_code == 429
    run()
    assert login(Client(), address, "wrong-password-1").status_code == 400
